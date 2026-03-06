"""Geocoding service: address -> lat/lng + FIPS codes."""
from __future__ import annotations

from typing import Optional
import httpx

from app.config import settings


class GeocodingResult:
    def __init__(
        self,
        normalized_address: str = "",
        lat: float = 0.0,
        lng: float = 0.0,
        state_fips: str = "",
        county_fips: str = "",
        place_fips: str = "",
        place_name: str = "",
        accuracy: str = "",
        source: str = "",
        raw: dict = None,
    ):
        self.normalized_address = normalized_address
        self.lat = lat
        self.lng = lng
        self.state_fips = state_fips
        self.county_fips = county_fips  # full 5-digit
        self.place_fips = place_fips    # full 7-digit (state + place)
        self.place_name = place_name
        self.accuracy = accuracy
        self.source = source
        self.raw = raw or {}


async def geocode_geocodio(address: str) -> Optional[GeocodingResult]:
    """Primary geocoder: Geocodio. Returns FIPS codes."""
    if not settings.geocodio_api_key:
        return None

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.geocod.io/v1.7/geocode",
            params={
                "q": address,
                "api_key": settings.geocodio_api_key,
                "fields": "census",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    results = data.get("results", [])
    if not results:
        return None

    top = results[0]
    location = top.get("location", {})
    components = top.get("address_components", {})
    # Census data may be under different year keys (2020, 2025, etc.)
    census_data = top.get("fields", {}).get("census", {})
    # Get the most recent census year available
    census = {}
    if census_data:
        latest_year = max(census_data.keys())
        census = census_data.get(latest_year, {})

    state_fips = census.get("state_fips", "")
    county_fips = census.get("county_fips", "")  # already full 5-digit from Geocodio
    place_fips = census.get("place", {}).get("fips", "")
    place_name = census.get("place", {}).get("name", "")

    return GeocodingResult(
        normalized_address=top.get("formatted_address", ""),
        lat=location.get("lat", 0),
        lng=location.get("lng", 0),
        state_fips=state_fips,
        county_fips=county_fips,
        place_fips=place_fips,
        place_name=place_name,
        accuracy=top.get("accuracy_type", ""),
        source="geocodio",
        raw=top,
    )


async def geocode_census(address: str) -> Optional[GeocodingResult]:
    """Fallback geocoder: Census Bureau. Free, no key needed, slower."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress",
            params={
                "address": address,
                "benchmark": "Public_AR_Current",
                "vintage": "Current_Current",
                "format": "json",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    matches = data.get("result", {}).get("addressMatches", [])
    if not matches:
        return None

    top = matches[0]
    coords = top.get("coordinates", {})
    geographies = top.get("geographies", {})

    # Extract FIPS from census geographies
    states = geographies.get("States", [{}])
    counties = geographies.get("Counties", [{}])
    places = geographies.get("Incorporated Places", [{}])

    state_fips = states[0].get("STATE", "") if states else ""
    county_code = counties[0].get("COUNTY", "") if counties else ""
    full_county_fips = f"{state_fips}{county_code}" if state_fips and county_code else ""
    place_code = places[0].get("PLACE", "") if places else ""
    place_fips = f"{state_fips}{place_code}" if state_fips and place_code else ""
    place_name = places[0].get("NAME", "") if places else ""

    return GeocodingResult(
        normalized_address=top.get("matchedAddress", ""),
        lat=coords.get("y", 0),
        lng=coords.get("x", 0),
        state_fips=state_fips,
        county_fips=full_county_fips,
        place_fips=place_fips,
        place_name=place_name,
        accuracy="census",
        source="census",
        raw=top,
    )


async def geocode(address: str) -> Optional[GeocodingResult]:
    """Geocode an address. Tries Geocodio first, falls back to Census."""
    try:
        result = await geocode_geocodio(address)
        if result:
            return result
    except Exception:
        pass

    try:
        result = await geocode_census(address)
        if result:
            return result
    except Exception:
        pass

    return None
