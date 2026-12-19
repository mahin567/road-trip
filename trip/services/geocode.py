"""Turn "Dallas, TX" (or "32.78,-96.8") into coordinates using Nominatim."""

import re
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

LATLON = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$")


class GeocodeError(Exception):
    pass


@dataclass(frozen=True)
class Place:
    label: str
    lat: float
    lon: float

    def as_dict(self) -> dict:
        return {"label": self.label, "lat": self.lat, "lon": self.lon}


def geocode(query: str) -> Place:
    query = (query or "").strip()
    if not query:
        raise GeocodeError("Enter a start and a destination")

    match = LATLON.match(query)
    if match:
        lat, lon = float(match.group(1)), float(match.group(2))
        if abs(lat) > 90 or abs(lon) > 180:
            raise GeocodeError(f"'{query}' is not a valid coordinate")
        return Place(f"{lat:.4f}, {lon:.4f}", lat, lon)

    key = "geo:" + query.lower()
    hit = cache.get(key)
    if hit:
        return hit

    try:
        resp = requests.get(
            settings.NOMINATIM_URL,
            params={"q": query, "format": "jsonv2", "limit": 1},
            headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise GeocodeError(f"Place search failed: {exc}") from exc

    rows = resp.json()
    if not rows:
        raise GeocodeError(f"Could not find '{query}'. Try adding the state or country.")
    place = Place(rows[0]["display_name"], float(rows[0]["lat"]), float(rows[0]["lon"]))
    cache.set(key, place, 24 * 3600)
    return place
