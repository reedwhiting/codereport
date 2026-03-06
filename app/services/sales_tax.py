"""Sales tax lookup — zip.tax API with DB cache + state-level JSON fallback."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import SalesTaxCache
from app.schemas import SalesTaxInfo

_DATA_DIR = Path(__file__).parent.parent.parent / "data"
_state_rates: dict[str, float] | None = None


def _load_state_rates() -> dict[str, float]:
    global _state_rates
    if _state_rates is None:
        path = _DATA_DIR / "state_sales_tax.json"
        with open(path) as f:
            data = json.load(f)
        data.pop("_note", None)
        _state_rates = data
    return _state_rates


def _pct(rate: float) -> str:
    return f"{rate * 100:.2f}%"


def _row_to_info(row: SalesTaxCache) -> SalesTaxInfo:
    return SalesTaxInfo(
        combined_rate=row.combined_rate,
        combined_rate_pct=_pct(row.combined_rate),
        state_rate=row.state_rate,
        county_rate=row.county_rate,
        city_rate=row.city_rate,
        special_rate=row.special_rate,
        source=row.source,
    )


def _check_db_cache(db: Session, address: str) -> Optional[SalesTaxInfo]:
    row = (
        db.query(SalesTaxCache)
        .filter(SalesTaxCache.normalized_address == address)
        .first()
    )
    if row:
        return _row_to_info(row)
    return None


def _save_to_db(db: Session, address: str, info: SalesTaxInfo) -> None:
    entry = SalesTaxCache(
        normalized_address=address,
        combined_rate=info.combined_rate,
        state_rate=info.state_rate,
        county_rate=info.county_rate,
        city_rate=info.city_rate,
        special_rate=info.special_rate,
        source=info.source,
    )
    db.add(entry)
    db.commit()


async def _fetch_from_api(address: str) -> Optional[SalesTaxInfo]:
    key = settings.ziptax_api_key
    if not key:
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.zip-tax.com/request/v50",
                params={"key": key, "address": address},
            )
            resp.raise_for_status()
            data = resp.json()

        results = data.get("results", [])
        if not results:
            return None

        r = results[0]
        combined = float(r.get("taxSales", 0))

        return SalesTaxInfo(
            combined_rate=combined,
            combined_rate_pct=_pct(combined),
            state_rate=float(r.get("rateState", 0)) or None,
            county_rate=float(r.get("rateCounty", 0)) or None,
            city_rate=float(r.get("rateCity", 0)) or None,
            special_rate=float(r.get("rateSpecial", 0)) or None,
            source="zip_tax_api",
        )
    except Exception:
        return None


def _fallback(state_code: str) -> Optional[SalesTaxInfo]:
    rates = _load_state_rates()
    code = state_code.upper()
    if code not in rates:
        return None

    rate = rates[code]
    return SalesTaxInfo(
        combined_rate=rate,
        combined_rate_pct=_pct(rate),
        state_rate=rate,
        source="state_fallback",
    )


async def get_sales_tax(
    db: Session, address: str, state_code: str,
) -> Optional[SalesTaxInfo]:
    """Get combined sales tax rate. DB cache → zip.tax API → state JSON fallback."""
    # 1. Check DB cache first (free — no API call)
    cached = _check_db_cache(db, address)
    if cached:
        return cached

    # 2. Try zip.tax API
    result = await _fetch_from_api(address)

    # 3. Fall back to state-level JSON
    if result is None:
        result = _fallback(state_code)

    # 4. Persist to DB for next time
    if result is not None:
        _save_to_db(db, address, result)

    return result
