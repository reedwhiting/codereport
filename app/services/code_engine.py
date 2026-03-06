"""Code determination engine: jurisdiction -> roofing code items + IECC values."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from app.models import (
    Jurisdiction, State, County, CodeItem,
    JurisdictionCodeItem, IECCValue,
)
from app.schemas import (
    RoofingItems, CodeItemResult, EnergyInfo, JurisdictionInfo,
    MatchingLawInfo, StateAmendment,
)

DATA_DIR = Path(__file__).parent.parent.parent / "data"


# Default code items — required in ALL IRC editions since 2012
# Ice barrier is the only climate-dependent one
DEFAULT_CODE_ITEMS = {
    "ice_water_shield":  {"section": "R905.1.2",  "default": False, "climate_dependent": True},
    "drip_edge":         {"section": "R905.2.8.5", "default": True},
    "valley_liner":      {"section": "R905.2.8.2", "default": True},
    "underlayment":      {"section": "R905.1.1",   "default": True},
    "chimney_cricket":   {"section": "R1003.20",   "default": False},
    "slope_requirement": {"section": "R905.2.2",   "default": True},
    "fasteners":         {"section": "R905.2.5",   "default": True},
    "attachment":        {"section": "R905.2.6",   "default": True},
    "roof_sheathing":    {"section": "R803.2.1",   "default": True},
}

# Climate zones where ice barrier IS required (zones with ice history)
# Generally zones 5+ require it, but some zones 4 jurisdictions do too
ICE_BARRIER_ZONES = {5, 6, 7, 8}


def determine_roofing_items(
    db: Session,
    jurisdiction: Optional[Jurisdiction],
    climate_zone: Optional[int],
) -> RoofingItems:
    """Determine which roofing code items are required."""
    items = {}

    for slug, defaults in DEFAULT_CODE_ITEMS.items():
        required = defaults.get("default", True)

        # Ice barrier depends on climate zone
        if slug == "ice_water_shield" and climate_zone is not None:
            required = climate_zone in ICE_BARRIER_ZONES

        # Check jurisdiction-specific overrides
        if jurisdiction:
            override = (
                db.query(JurisdictionCodeItem)
                .join(CodeItem)
                .filter(
                    JurisdictionCodeItem.jurisdiction_id == jurisdiction.id,
                    CodeItem.slug == slug,
                )
                .first()
            )
            if override is not None:
                required = override.required

        items[slug] = CodeItemResult(
            required=required,
            code_section=defaults.get("section"),
        )

    return RoofingItems(**items)


def get_energy_info(
    db: Session,
    iecc_edition: Optional[str],
    county_fips: Optional[str],
    climate_zone_override: Optional[int] = None,
) -> EnergyInfo:
    """Get IECC R-values for a location."""
    climate_zone = climate_zone_override
    moisture = None

    # Look up county climate zone if not overridden
    if climate_zone is None and county_fips:
        county = db.query(County).filter(County.fips_code == county_fips).first()
        if county:
            climate_zone = county.climate_zone
            moisture = county.moisture_regime

    if climate_zone is None or iecc_edition is None:
        return EnergyInfo(climate_zone=climate_zone, moisture_regime=moisture)

    # Look up R-values
    iecc = (
        db.query(IECCValue)
        .filter(
            IECCValue.iecc_edition == iecc_edition,
            IECCValue.climate_zone == climate_zone,
        )
        .first()
    )

    if iecc:
        return EnergyInfo(
            climate_zone=climate_zone,
            moisture_regime=moisture,
            ceiling_r_value=iecc.ceiling_r_value,
            wall_r_value=iecc.wood_frame_wall_r_value,
        )

    return EnergyInfo(climate_zone=climate_zone, moisture_regime=moisture)


def build_jurisdiction_info(
    jurisdiction: Optional[Jurisdiction],
    state: Optional[State],
    state_code: str,
) -> JurisdictionInfo:
    """Build jurisdiction response from jurisdiction or state fallback."""
    if jurisdiction:
        state_obj = state or (jurisdiction.state if jurisdiction else None)
        return JurisdictionInfo(
            name=jurisdiction.name,
            type=jurisdiction.jurisdiction_type,
            state=state_obj.code if state_obj else state_code,
            code_enforced=jurisdiction.code_enforced or False,
            irc_edition=jurisdiction.irc_edition,
            iecc_edition=jurisdiction.iecc_edition,
            phone=jurisdiction.phone,
            website=jurisdiction.website,
            email=jurisdiction.email,
            building_official=jurisdiction.building_official,
        )

    if state:
        return JurisdictionInfo(
            name=f"{state.name} (State Baseline)",
            type="state",
            state=state.code,
            code_enforced=state.code_enforced or False,
            irc_edition=state.irc_edition,
            iecc_edition=state.iecc_edition,
        )

    return JurisdictionInfo(
        name="Unknown",
        type="unknown",
        state=state_code,
        code_enforced=False,
    )


def get_matching_law(state_code: str) -> Optional[MatchingLawInfo]:
    """Load matching law data for a state from JSON."""
    path = DATA_DIR / "matching_laws.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    state_data = data.get("states", {}).get(state_code)
    if not state_data:
        return None
    return MatchingLawInfo(**state_data)


def get_state_amendments(state_code: str) -> list[StateAmendment]:
    """Load state-specific code amendments from JSON."""
    path = DATA_DIR / "state_amendments.json"
    if not path.exists():
        return []
    with open(path) as f:
        data = json.load(f)
    state_data = data.get(state_code)
    if not state_data:
        return []
    return [StateAmendment(**a) for a in state_data.get("amendments", [])]


def get_state_amendment_info(state_code: str) -> Optional[dict]:
    """Load full state amendment metadata (code name, base code)."""
    path = DATA_DIR / "state_amendments.json"
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    state_data = data.get(state_code)
    if not state_data:
        return None
    return {
        "state_code_name": state_data.get("state_code_name"),
        "base_code": state_data.get("base_code"),
    }
