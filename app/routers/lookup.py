"""Main lookup endpoint: address -> jurisdiction + codes."""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GeocodeCache, State
from app.schemas import (
    LookupRequest, BatchLookupRequest, LookupResponse,
    AddressInfo,
)
from app.services.geocoder import geocode, GeocodingResult
from app.services.jurisdiction import resolve_jurisdiction, get_state_baseline
from app.services.code_engine import (
    determine_roofing_items, get_energy_info, build_jurisdiction_info,
    get_matching_law, get_state_amendments, get_state_amendment_info,
)
from app.services.elevation import get_elevation
from app.services.sales_tax import get_sales_tax

# Import the report generator so we can reuse its HTML template
_project_root = Path(__file__).parent.parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))
from scripts.generate_report import generate_html

router = APIRouter(prefix="/api/v1", tags=["lookup"])


async def _do_lookup(address: str, db: Session) -> LookupResponse:
    """Core lookup logic for a single address."""
    # 1. Check geocode cache
    cached = (
        db.query(GeocodeCache)
        .filter(GeocodeCache.input_address == address)
        .first()
    )

    if cached:
        geo = GeocodingResult(
            normalized_address=cached.normalized_address or "",
            lat=cached.lat or 0,
            lng=cached.lng or 0,
            state_fips=cached.state_fips or "",
            county_fips=cached.county_fips or "",
            place_fips=cached.place_fips or "",
            place_name=cached.place_name or "",
            accuracy=cached.accuracy or "",
            source=cached.source or "",
        )
    else:
        # 2. Geocode the address
        geo = await geocode(address)
        if not geo:
            raise HTTPException(status_code=400, detail="Could not geocode address. Check the spelling and include city, state, and zip.")

        # Reject state-level or low-quality geocode results
        if geo.accuracy in ("state", "place") and not geo.county_fips:
            raise HTTPException(
                status_code=400,
                detail=f"Could not resolve a specific address — got \"{geo.normalized_address}\". Check spelling and include full street address, city, state, and zip.",
            )

        # Cache only good results
        cache_entry = GeocodeCache(
            input_address=address,
            normalized_address=geo.normalized_address,
            lat=geo.lat,
            lng=geo.lng,
            state_fips=geo.state_fips,
            county_fips=geo.county_fips,
            place_fips=geo.place_fips,
            place_name=geo.place_name,
            accuracy=geo.accuracy,
            source=geo.source,
            raw_response=geo.raw,
        )
        db.add(cache_entry)
        db.commit()

    # 3. Resolve jurisdiction
    jurisdiction = resolve_jurisdiction(
        db, geo.state_fips, geo.county_fips, geo.place_fips, geo.place_name,
    )

    # 4. State baseline fallback
    state = get_state_baseline(db, geo.state_fips)
    state_code = state.code if state else ""

    # Determine which editions to use
    irc_edition = None
    iecc_edition = None
    if jurisdiction:
        irc_edition = jurisdiction.irc_edition
        iecc_edition = jurisdiction.iecc_edition
    elif state:
        irc_edition = state.irc_edition
        iecc_edition = state.iecc_edition

    # 5. Determine code items
    energy = get_energy_info(db, iecc_edition, geo.county_fips)
    roofing = determine_roofing_items(db, jurisdiction, energy.climate_zone)

    # 6. Elevation
    elev = None
    if geo.lat and geo.lng:
        try:
            elev = await get_elevation(geo.lat, geo.lng)
        except Exception:
            pass

    # 7. Sales tax
    sales_tax = None
    try:
        sales_tax = await get_sales_tax(
            db, geo.normalized_address or address, state_code,
        )
    except Exception:
        pass

    # 8. Matching law + state amendments
    matching_law = get_matching_law(state_code)
    amendments = get_state_amendments(state_code)
    amendment_info = get_state_amendment_info(state_code)

    # 9. Build response
    confidence = "high" if jurisdiction else ("medium" if state else "low")

    return LookupResponse(
        address=AddressInfo(
            input=address,
            normalized=geo.normalized_address,
            lat=geo.lat,
            lng=geo.lng,
        ),
        jurisdiction=build_jurisdiction_info(jurisdiction, state, state_code),
        roofing_items=roofing,
        energy=energy,
        elevation_ft=elev,
        sales_tax=sales_tax,
        matching_law=matching_law,
        state_amendments=amendments,
        state_amendment_info=amendment_info,
        metadata={
            "confidence": confidence,
            "geocode_source": geo.source,
            "geocode_accuracy": geo.accuracy,
            "place_fips": geo.place_fips,
            "county_fips": geo.county_fips,
        },
    )


@router.post("/lookup", response_model=LookupResponse)
async def lookup(request: LookupRequest, db: Session = Depends(get_db)):
    """Look up building codes for an address."""
    return await _do_lookup(request.address, db)


@router.post("/lookup/batch")
async def batch_lookup(request: BatchLookupRequest, db: Session = Depends(get_db)):
    """Look up building codes for multiple addresses (max 50)."""
    if len(request.addresses) > 50:
        raise HTTPException(status_code=400, detail="Max 50 addresses per batch")

    results = []
    for addr in request.addresses:
        try:
            result = await _do_lookup(addr, db)
            results.append({"address": addr, "result": result, "error": None})
        except HTTPException as e:
            results.append({"address": addr, "result": None, "error": e.detail})
        except Exception as e:
            results.append({"address": addr, "result": None, "error": str(e)})

    return {"results": results, "total": len(results)}


@router.post("/report", response_class=HTMLResponse)
async def report(request: LookupRequest, db: Session = Depends(get_db)):
    """Look up building codes and return the full HTML report."""
    result = await _do_lookup(request.address, db)
    data = result.model_dump()
    html = generate_html(data)
    return HTMLResponse(content=html)
