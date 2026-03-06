from sqlalchemy import (
    Column, Integer, String, Boolean, Float, ForeignKey, Text,
    UniqueConstraint, DateTime, JSON,
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base


class State(Base):
    __tablename__ = "states"

    id = Column(Integer, primary_key=True)
    code = Column(String(2), unique=True, nullable=False)  # e.g. "TX"
    name = Column(String(100), nullable=False)
    fips_code = Column(String(2), unique=True, nullable=False)  # e.g. "48"
    irc_edition = Column(String(4))  # e.g. "2021" — state-level baseline
    iecc_edition = Column(String(4))
    code_enforced = Column(Boolean, default=True)
    notes = Column(Text)

    counties = relationship("County", back_populates="state")
    jurisdictions = relationship("Jurisdiction", back_populates="state")


class County(Base):
    __tablename__ = "counties"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    state_id = Column(Integer, ForeignKey("states.id"), nullable=False)
    fips_code = Column(String(5), unique=True, nullable=False)  # full 5-digit
    climate_zone = Column(Integer)  # 1-8
    moisture_regime = Column(String(10))  # "Moist", "Dry", "Marine"

    state = relationship("State", back_populates="counties")

    __table_args__ = (
        UniqueConstraint("fips_code", name="uq_county_fips"),
    )


class Jurisdiction(Base):
    __tablename__ = "jurisdictions"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)  # e.g. "Town of Prescott Valley"
    jurisdiction_type = Column(String(20))  # "city", "county", "town", "village"
    state_id = Column(Integer, ForeignKey("states.id"), nullable=False)
    county_fips = Column(String(5))  # county this jurisdiction is in
    place_fips = Column(String(7))  # Census Place FIPS (state+place)
    irc_edition = Column(String(4))
    iecc_edition = Column(String(4))
    code_enforced = Column(Boolean, default=True)
    phone = Column(String(20))
    website = Column(String(200))
    email = Column(String(200))
    building_official = Column(String(200))
    data_source = Column(String(50))  # "manual", "icc", "oneclick_parse"
    verified_date = Column(String(20))

    state = relationship("State", back_populates="jurisdictions")
    code_items = relationship("JurisdictionCodeItem", back_populates="jurisdiction")


class CodeItem(Base):
    """The ~5 roofing code items we track."""
    __tablename__ = "code_items"

    id = Column(Integer, primary_key=True)
    slug = Column(String(50), unique=True, nullable=False)  # e.g. "ice_water_shield"
    name = Column(String(100), nullable=False)  # e.g. "Ice & Water Shield on Eaves"
    code_section = Column(String(20))  # e.g. "R905.1.2"
    description = Column(Text)
    # Default for all IRC editions (most items are YES by default)
    default_required = Column(Boolean, default=True)
    # If this item depends on climate zone (ice barrier does)
    climate_dependent = Column(Boolean, default=False)


class JurisdictionCodeItem(Base):
    """Override for a specific jurisdiction — if different from default."""
    __tablename__ = "jurisdiction_code_items"

    id = Column(Integer, primary_key=True)
    jurisdiction_id = Column(Integer, ForeignKey("jurisdictions.id"), nullable=False)
    code_item_id = Column(Integer, ForeignKey("code_items.id"), nullable=False)
    required = Column(Boolean, nullable=False)
    notes = Column(Text)

    jurisdiction = relationship("Jurisdiction", back_populates="code_items")
    code_item = relationship("CodeItem")

    __table_args__ = (
        UniqueConstraint("jurisdiction_id", "code_item_id", name="uq_jur_code"),
    )


class IECCValue(Base):
    """R-values by climate zone and IECC edition."""
    __tablename__ = "iecc_values"

    id = Column(Integer, primary_key=True)
    iecc_edition = Column(String(4), nullable=False)
    climate_zone = Column(Integer, nullable=False)
    ceiling_r_value = Column(String(50))
    wood_frame_wall_r_value = Column(String(100))
    mass_wall_r_value = Column(String(50))
    floor_r_value = Column(String(50))
    basement_wall_r_value = Column(String(50))
    slab_r_value = Column(String(50))
    crawlspace_wall_r_value = Column(String(50))

    __table_args__ = (
        UniqueConstraint("iecc_edition", "climate_zone", name="uq_iecc_zone"),
    )


class GeocodeCache(Base):
    __tablename__ = "geocode_cache"

    id = Column(Integer, primary_key=True)
    input_address = Column(String(500), nullable=False, index=True)
    normalized_address = Column(String(500))
    lat = Column(Float)
    lng = Column(Float)
    state_fips = Column(String(2))
    county_fips = Column(String(5))
    place_fips = Column(String(7))
    place_name = Column(String(200))
    accuracy = Column(String(50))
    source = Column(String(20))  # "geocodio" or "census"
    raw_response = Column(JSON)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class SalesTaxCache(Base):
    __tablename__ = "sales_tax_cache"

    id = Column(Integer, primary_key=True)
    normalized_address = Column(String(500), nullable=False, index=True)
    combined_rate = Column(Float, nullable=False)
    state_rate = Column(Float)
    county_rate = Column(Float)
    city_rate = Column(Float)
    special_rate = Column(Float)
    source = Column(String(20), nullable=False)  # "zip_tax_api" | "state_fallback"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ParsedReport(Base):
    """Validation data from OneClick Code PDFs."""
    __tablename__ = "parsed_reports"

    id = Column(Integer, primary_key=True)
    filename = Column(String(300), nullable=False)
    report_number = Column(String(20))
    address = Column(String(500))
    jurisdiction_name = Column(String(200))
    state_code = Column(String(2))
    irc_edition = Column(String(4))
    iecc_edition = Column(String(4))
    code_enforced = Column(Boolean)
    ice_water_shield = Column(Boolean)
    drip_edge = Column(Boolean)
    valley_liner = Column(Boolean)
    underlayment = Column(Boolean)
    chimney_cricket = Column(Boolean)
    climate_zone = Column(Integer)
    moisture_regime = Column(String(10))
    elevation_ft = Column(Integer)
    ceiling_r_value = Column(String(50))
    wall_r_value = Column(String(100))
    sales_tax = Column(String(10))
    phone = Column(String(20))
    website = Column(String(200))
    email = Column(String(200))
    building_official = Column(String(200))
    estimated_value = Column(String(50))
    home_size_sf = Column(String(20))
    date_built = Column(String(10))
    floors = Column(String(5))
    parse_errors = Column(JSON)
