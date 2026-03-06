"""Seed the database with states, jurisdictions, code items, and IECC values.

Usage:
    python -m scripts.seed_db
"""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import engine, SessionLocal, Base
from app.models import (
    State, County, Jurisdiction, CodeItem,
    JurisdictionCodeItem, IECCValue, ParsedReport,
)

DATA_DIR = Path(__file__).parent.parent / "data"


def seed_states(db: Session):
    """Seed state-level code adoption data."""
    with open(DATA_DIR / "state_adoptions.json") as f:
        data = json.load(f)

    count = 0
    for s in data["states"]:
        existing = db.query(State).filter(State.code == s["code"]).first()
        if existing:
            continue
        state = State(
            code=s["code"],
            name=s["name"],
            fips_code=s["fips"],
            irc_edition=s.get("irc"),
            iecc_edition=s.get("iecc"),
            code_enforced=s.get("enforced", True),
            notes=s.get("notes"),
        )
        db.add(state)
        count += 1
    db.commit()
    print(f"  Seeded {count} states")


def seed_code_items(db: Session):
    """Seed the roofing code items we track."""
    items = [
        {
            "slug": "ice_water_shield",
            "name": "Ice & Water Shield on Eaves",
            "code_section": "R905.1.2",
            "description": "Ice barrier required in areas with history of ice forming along eaves",
            "default_required": False,
            "climate_dependent": True,
        },
        {
            "slug": "drip_edge",
            "name": "Drip Edge",
            "code_section": "R905.2.8.5",
            "description": "Drip edge at eaves and rake edges of shingle roofs",
            "default_required": True,
            "climate_dependent": False,
        },
        {
            "slug": "valley_liner",
            "name": "Valley Liner",
            "code_section": "R905.2.8.2",
            "description": "Valley linings for roof valleys",
            "default_required": True,
            "climate_dependent": False,
        },
        {
            "slug": "underlayment",
            "name": "Underlayment",
            "code_section": "R905.1.1",
            "description": "Underlayment for roofing materials",
            "default_required": True,
            "climate_dependent": False,
        },
        {
            "slug": "chimney_cricket",
            "name": "Chimney Cricket",
            "code_section": "R1003.20",
            "description": "Cricket required when chimney ridge dimension > 30 inches",
            "default_required": False,
            "climate_dependent": False,
        },
    ]

    count = 0
    for item in items:
        existing = db.query(CodeItem).filter(CodeItem.slug == item["slug"]).first()
        if existing:
            continue
        db.add(CodeItem(**item))
        count += 1
    db.commit()
    print(f"  Seeded {count} code items")


def seed_iecc_values(db: Session):
    """Seed IECC R-values by climate zone and edition."""
    with open(DATA_DIR / "iecc_rvalues.json") as f:
        data = json.load(f)

    count = 0
    for v in data["values"]:
        existing = (
            db.query(IECCValue)
            .filter(
                IECCValue.iecc_edition == v["edition"],
                IECCValue.climate_zone == v["zone"],
            )
            .first()
        )
        if existing:
            continue
        db.add(IECCValue(
            iecc_edition=v["edition"],
            climate_zone=v["zone"],
            ceiling_r_value=v.get("ceiling"),
            wood_frame_wall_r_value=v.get("wall"),
            floor_r_value=v.get("floor"),
            basement_wall_r_value=v.get("basement"),
            slab_r_value=v.get("slab"),
            crawlspace_wall_r_value=v.get("crawlspace"),
        ))
        count += 1
    db.commit()
    print(f"  Seeded {count} IECC R-values")


def seed_jurisdictions(db: Session):
    """Seed jurisdictions from our curated list."""
    with open(DATA_DIR / "jurisdictions_seed.json") as f:
        data = json.load(f)

    count = 0
    for j in data["jurisdictions"]:
        state = db.query(State).filter(State.code == j["state"]).first()
        if not state:
            print(f"  WARNING: State {j['state']} not found for {j['name']}")
            continue

        existing = (
            db.query(Jurisdiction)
            .filter(
                Jurisdiction.name == j["name"],
                Jurisdiction.state_id == state.id,
            )
            .first()
        )
        if existing:
            continue

        db.add(Jurisdiction(
            name=j["name"],
            jurisdiction_type=j.get("type"),
            state_id=state.id,
            irc_edition=j.get("irc"),
            iecc_edition=j.get("iecc"),
            code_enforced=j.get("enforced", True),
            data_source="manual",
        ))
        count += 1
    db.commit()
    print(f"  Seeded {count} jurisdictions")


def seed_parsed_reports(db: Session):
    """Load parsed OneClick Code reports into DB for validation."""
    parsed_file = DATA_DIR / "parsed_reports.json"
    if not parsed_file.exists():
        print("  No parsed_reports.json found — skipping")
        return

    with open(parsed_file) as f:
        reports = json.load(f)

    count = 0
    for r in reports:
        existing = db.query(ParsedReport).filter(ParsedReport.filename == r["filename"]).first()
        if existing:
            continue
        db.add(ParsedReport(
            filename=r["filename"],
            report_number=r.get("report_number"),
            address=r.get("address"),
            jurisdiction_name=r.get("jurisdiction_name"),
            state_code=r.get("state_code"),
            irc_edition=r.get("irc_edition"),
            iecc_edition=r.get("iecc_edition"),
            code_enforced=r.get("code_enforced"),
            ice_water_shield=r.get("ice_water_shield"),
            drip_edge=r.get("drip_edge"),
            valley_liner=r.get("valley_liner"),
            underlayment=r.get("underlayment"),
            chimney_cricket=r.get("chimney_cricket"),
            climate_zone=r.get("climate_zone"),
            moisture_regime=r.get("moisture_regime"),
            elevation_ft=r.get("elevation_ft"),
            ceiling_r_value=r.get("ceiling_r_value"),
            wall_r_value=r.get("wall_r_value"),
            sales_tax=r.get("sales_tax"),
            phone=r.get("phone"),
            website=r.get("website"),
            email=r.get("email"),
            building_official=r.get("building_official"),
            estimated_value=r.get("estimated_value"),
            home_size_sf=r.get("home_size_sf"),
            date_built=r.get("date_built"),
            floors=r.get("floors"),
            parse_errors=r.get("parse_errors"),
        ))
        count += 1
    db.commit()
    print(f"  Seeded {count} parsed reports")


def main():
    print("Creating tables...")
    Base.metadata.create_all(engine)

    db = SessionLocal()
    try:
        print("Seeding data...")
        seed_states(db)
        seed_code_items(db)
        seed_iecc_values(db)
        seed_jurisdictions(db)
        seed_parsed_reports(db)
        print("Done!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
