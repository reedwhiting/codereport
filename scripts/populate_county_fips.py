"""Populate county_fips on county-type jurisdictions and seed County table.

Maps county names to FIPS codes using a known mapping for our jurisdictions.
Also seeds the County table with climate zones.

Usage:
    python -m scripts.populate_county_fips
"""
from __future__ import annotations

from app.database import SessionLocal
from app.models import Jurisdiction, State, County

# FIPS codes for our county-type jurisdictions
# Source: Census Bureau FIPS lookup
COUNTY_FIPS = {
    ("Bristol County", "MA"): {"fips": "25005", "climate_zone": 5, "moisture": "Moist"},
    ("Comanche County", "OK"): {"fips": "40031", "climate_zone": 3, "moisture": "Moist"},
    ("Creek County", "OK"): {"fips": "40037", "climate_zone": 3, "moisture": "Moist"},
    ("Davie County", "NC"): {"fips": "37059", "climate_zone": 4, "moisture": "Moist"},
    ("Denton County", "TX"): {"fips": "48121", "climate_zone": 3, "moisture": "Moist"},
    ("Forsyth County", "NC"): {"fips": "37067", "climate_zone": 4, "moisture": "Moist"},
    ("Grady County", "OK"): {"fips": "40051", "climate_zone": 3, "moisture": "Moist"},
    ("Maricopa County", "AZ"): {"fips": "04013", "climate_zone": 2, "moisture": "Dry"},
    ("Mohave County", "AZ"): {"fips": "04015", "climate_zone": 3, "moisture": "Dry"},
    ("Oklahoma County", "OK"): {"fips": "40109", "climate_zone": 3, "moisture": "Moist"},
    ("Pima County", "AZ"): {"fips": "04019", "climate_zone": 2, "moisture": "Dry"},
    ("Pinal County", "AZ"): {"fips": "04021", "climate_zone": 2, "moisture": "Dry"},
    ("Rogers County", "OK"): {"fips": "40131", "climate_zone": 3, "moisture": "Moist"},
    ("Yavapai County", "AZ"): {"fips": "04025", "climate_zone": 4, "moisture": "Dry"},
}

# Climate zone data for all counties that contain our city jurisdictions
# This helps the energy lookup work for city lookups too
ADDITIONAL_COUNTIES = {
    # AZ counties
    "04005": {"name": "Coconino County", "state": "AZ", "climate_zone": 5, "moisture": "Dry"},  # Flagstaff
    "04007": {"name": "Gila County", "state": "AZ", "climate_zone": 4, "moisture": "Dry"},  # Payson
    "04013": {"name": "Maricopa County", "state": "AZ", "climate_zone": 2, "moisture": "Dry"},
    "04015": {"name": "Mohave County", "state": "AZ", "climate_zone": 3, "moisture": "Dry"},
    "04017": {"name": "Navajo County", "state": "AZ", "climate_zone": 5, "moisture": "Dry"},  # Show Low
    "04019": {"name": "Pima County", "state": "AZ", "climate_zone": 2, "moisture": "Dry"},
    "04021": {"name": "Pinal County", "state": "AZ", "climate_zone": 2, "moisture": "Dry"},
    "04025": {"name": "Yavapai County", "state": "AZ", "climate_zone": 4, "moisture": "Dry"},
    # TX counties
    "48085": {"name": "Collin County", "state": "TX", "climate_zone": 3, "moisture": "Moist"},  # Allen, Wylie, Richardson
    "48121": {"name": "Denton County", "state": "TX", "climate_zone": 3, "moisture": "Moist"},
    "48439": {"name": "Tarrant County", "state": "TX", "climate_zone": 3, "moisture": "Moist"},  # Hurst
    # OK counties
    "40031": {"name": "Comanche County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40037": {"name": "Creek County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40051": {"name": "Grady County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40109": {"name": "Oklahoma County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40131": {"name": "Rogers County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40143": {"name": "Tulsa County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},
    "40027": {"name": "Cleveland County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},  # Norman
    "40119": {"name": "Pottawatomie County", "state": "OK", "climate_zone": 3, "moisture": "Moist"},  # Shawnee
    # NC counties
    "37059": {"name": "Davie County", "state": "NC", "climate_zone": 4, "moisture": "Moist"},
    "37067": {"name": "Forsyth County", "state": "NC", "climate_zone": 4, "moisture": "Moist"},
    "37081": {"name": "Guilford County", "state": "NC", "climate_zone": 4, "moisture": "Moist"},  # Greensboro, High Point
}


def main():
    db = SessionLocal()
    try:
        # 1. Update county_fips on county-type jurisdictions
        updated = 0
        for (name, state_code), info in COUNTY_FIPS.items():
            state = db.query(State).filter(State.code == state_code).first()
            if not state:
                continue
            j = db.query(Jurisdiction).filter(
                Jurisdiction.name == name,
                Jurisdiction.state_id == state.id,
            ).first()
            if j and not j.county_fips:
                j.county_fips = info["fips"]
                updated += 1
        db.commit()
        print(f"Updated {updated} county jurisdictions with FIPS codes")

        # 2. Seed County table
        seeded = 0
        for fips, info in ADDITIONAL_COUNTIES.items():
            existing = db.query(County).filter(County.fips_code == fips).first()
            if existing:
                continue
            state = db.query(State).filter(State.code == info["state"]).first()
            if not state:
                continue
            db.add(County(
                name=info["name"],
                state_id=state.id,
                fips_code=fips,
                climate_zone=info["climate_zone"],
                moisture_regime=info["moisture"],
            ))
            seeded += 1
        db.commit()
        print(f"Seeded {seeded} counties with climate zones")

    finally:
        db.close()


if __name__ == "__main__":
    main()
