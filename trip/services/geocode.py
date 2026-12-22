"""Turn "Dallas, TX" (or "32.78,-96.8") into coordinates using Nominatim."""

import re
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

LATLON = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$")


class GeocodeError(Exception):
    pass


US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
    "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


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

    # Nominatim understands street addresses. Open-Meteo's geocoder only knows places, but it
    # rarely refuses requests from cloud hosts, so it is the fallback.
    failures = []
    for lookup in (_nominatim, _open_meteo):
        try:
            place = lookup(query)
        except (GeocodeError, ValueError) as exc:
            failures.append(str(exc))
            continue
        cache.set(key, place, 24 * 3600)
        return place

    raise GeocodeError(failures[-1] if failures else f"Could not find '{query}'")


def _nominatim(query: str) -> Place:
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
    return Place(rows[0]["display_name"], float(rows[0]["lat"]), float(rows[0]["lon"]))


def _open_meteo(query: str) -> Place:
    """Look up "Denver, CO" or "Denver, Colorado" with Open-Meteo's free geocoding API."""
    parts = [p.strip() for p in query.split(",") if p.strip()]
    name, hints = parts[0], [h.lower() for h in parts[1:]]
    wanted = set(hints)
    for h in hints:
        if h.upper() in US_STATES:
            wanted.add(US_STATES[h.upper()].lower())

    try:
        resp = requests.get(
            settings.OPEN_METEO_GEOCODING_URL,
            params={"name": name, "count": 10, "language": "en", "format": "json"},
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise GeocodeError(f"Place search failed: {exc}") from exc

    results = resp.json().get("results") or []
    if not results:
        raise GeocodeError(f"Could not find '{query}'. Try adding the state or country.")

    def matches(r: dict) -> bool:
        fields = {str(r.get(k, "")).lower() for k in ("admin1", "admin2", "country", "country_code")}
        return bool(wanted & fields)

    chosen = next((r for r in results if matches(r)), results[0]) if wanted else results[0]
    label = ", ".join(str(chosen[k]) for k in ("name", "admin1", "country") if chosen.get(k))
    return Place(label, float(chosen["latitude"]), float(chosen["longitude"]))
