"""Jurisdiction resolution: FIPS codes -> jurisdiction + code data."""
from __future__ import annotations

from typing import Optional
from sqlalchemy.orm import Session

from app.models import Jurisdiction, State, County


def resolve_jurisdiction(
    db: Session,
    state_fips: str,
    county_fips: str,
    place_fips: str,
    place_name: str,
) -> Optional[Jurisdiction]:
    """Resolve jurisdiction from FIPS codes.

    Priority:
    1. Match on place_fips (city/town level — most specific)
    2. Match on county_fips (county level)
    3. Fall back to state baseline
    """
    # 1. Try place FIPS match
    if place_fips:
        j = db.query(Jurisdiction).filter(Jurisdiction.place_fips == place_fips).first()
        if j:
            return j

    # 2. Try place name + state match (fuzzy)
    if place_name:
        state = db.query(State).filter(State.fips_code == state_fips).first()
        if state:
            # Try exact name match
            name_patterns = [
                f"City of {place_name}",
                f"Town of {place_name}",
                f"Village of {place_name}",
                place_name,
            ]
            for name in name_patterns:
                j = (
                    db.query(Jurisdiction)
                    .filter(
                        Jurisdiction.state_id == state.id,
                        Jurisdiction.name.ilike(name),
                    )
                    .first()
                )
                if j:
                    return j

    # 3. Try county FIPS match
    if county_fips:
        j = db.query(Jurisdiction).filter(Jurisdiction.county_fips == county_fips).first()
        if j:
            return j

        # Try county name match
        county = db.query(County).filter(County.fips_code == county_fips).first()
        if county:
            state = db.query(State).filter(State.id == county.state_id).first()
            if state:
                j = (
                    db.query(Jurisdiction)
                    .filter(
                        Jurisdiction.state_id == state.id,
                        Jurisdiction.name.ilike(f"%{county.name}%"),
                    )
                    .first()
                )
                if j:
                    return j

    return None


def get_state_baseline(db: Session, state_fips: str) -> Optional[State]:
    """Get state-level code adoption as fallback."""
    return db.query(State).filter(State.fips_code == state_fips).first()
