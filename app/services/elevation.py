"""USGS Elevation Point Query Service — free, no key needed."""
from __future__ import annotations

from typing import Optional
import httpx


async def get_elevation(lat: float, lng: float) -> Optional[int]:
    """Get elevation in feet for a lat/lng coordinate."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://epqs.nationalmap.gov/v1/json",
                params={"x": lng, "y": lat, "units": "Feet", "wkid": 4326},
            )
            resp.raise_for_status()
            data = resp.json()
            value = data.get("value")
            if value is not None:
                return int(float(value))
    except Exception:
        pass
    return None
