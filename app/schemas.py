from pydantic import BaseModel
from typing import Optional


class LookupRequest(BaseModel):
    address: str


class BatchLookupRequest(BaseModel):
    addresses: list[str]


class AddressInfo(BaseModel):
    input: str
    normalized: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class JurisdictionInfo(BaseModel):
    name: str
    type: Optional[str] = None
    state: str
    code_enforced: bool
    irc_edition: Optional[str] = None
    iecc_edition: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    building_official: Optional[str] = None


class CodeItemResult(BaseModel):
    required: bool
    code_section: Optional[str] = None


class RoofingItems(BaseModel):
    ice_water_shield: CodeItemResult
    drip_edge: CodeItemResult
    valley_liner: CodeItemResult
    underlayment: CodeItemResult
    chimney_cricket: CodeItemResult
    slope_requirement: CodeItemResult
    fasteners: CodeItemResult
    attachment: CodeItemResult
    roof_sheathing: CodeItemResult


class EnergyInfo(BaseModel):
    climate_zone: Optional[int] = None
    moisture_regime: Optional[str] = None
    ceiling_r_value: Optional[str] = None
    wall_r_value: Optional[str] = None


class SalesTaxInfo(BaseModel):
    combined_rate: float           # e.g. 0.0918
    combined_rate_pct: str         # e.g. "9.18%"
    state_rate: Optional[float] = None
    county_rate: Optional[float] = None
    city_rate: Optional[float] = None
    special_rate: Optional[float] = None
    source: str                    # "zip_tax_api" | "state_fallback"


class MatchingLawInfo(BaseModel):
    has_matching_law: bool
    statute_ref: Optional[str] = None
    title: Optional[str] = None
    summary: str
    full_text: Optional[str] = None
    caveat: Optional[str] = None
    effective_date: Optional[str] = None


class StateAmendment(BaseModel):
    section: str
    title: str
    text: str
    applies_when: str
    category: str


class LookupResponse(BaseModel):
    address: AddressInfo
    jurisdiction: JurisdictionInfo
    roofing_items: RoofingItems
    energy: EnergyInfo
    elevation_ft: Optional[int] = None
    sales_tax: Optional[SalesTaxInfo] = None
    matching_law: Optional[MatchingLawInfo] = None
    state_amendments: list[StateAmendment] = []
    state_amendment_info: Optional[dict] = None
    metadata: dict


class StatsResponse(BaseModel):
    total_jurisdictions: int
    total_states: int
    total_counties: int
    total_parsed_reports: int
