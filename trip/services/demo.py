"""Offline stand-ins for routing, geocoding and weather.

Switch on with DEMO_MODE=1. This exists so the app can be run and reviewed without internet access.
The weather is synthetic: three moving storms over the Texas to Colorado corridor. Do not use it for real trips.
"""

import math
from datetime import date, datetime, timedelta, timezone

from .checkpoints import haversine_mi
from .geocode import LATLON, GeocodeError, Place
from .routing import RawRoute
from .weather import HourlySeries

CITIES = {
    "dallas": Place("Dallas, Texas, United States", 32.7767, -96.7970),
    "denver": Place("Denver, Colorado, United States", 39.7392, -104.9903),
    "houston": Place("Houston, Texas, United States", 29.7604, -95.3698),
    "oklahoma city": Place("Oklahoma City, Oklahoma, United States", 35.4676, -97.5164),
    "kansas city": Place("Kansas City, Missouri, United States", 39.0997, -94.5786),
    "albuquerque": Place("Albuquerque, New Mexico, United States", 35.0844, -106.6504),
    "chicago": Place("Chicago, Illinois, United States", 41.8781, -87.6298),
}


def demo_geocode(query: str) -> Place:
    q = (query or "").strip()
    match = LATLON.match(q)
    if match:
        lat, lon = float(match.group(1)), float(match.group(2))
        return Place(f"{lat:.4f}, {lon:.4f}", lat, lon)
    key = q.lower().split(",")[0].strip()
    if key in CITIES:
        return CITIES[key]
    raise GeocodeError(f"Demo mode only knows {', '.join(c.title() for c in CITIES)} (or type latitude,longitude)")


class DemoRouting:
    """The straight line plus a direct, a north and a south bow."""

    def routes(self, origin, destination):
        miles = haversine_mi(origin, destination)
        dlat, dlon = destination[0] - origin[0], destination[1] - origin[1]
        out = []
        for bow, slow in ((0.02, 1.0), (-0.16, 1.1), (0.2, 1.3)):
            pts = []
            for i in range(241):
                t = i / 240
                shape = math.sin(math.pi * t) * bow
                pts.append((origin[0] + dlat * t - dlon * shape, origin[1] + dlon * t + dlat * shape))
            out.append(RawRoute(pts, duration_s=miles * 1.18 / 55 * 3600 * slow))
        return out


def _bump(x, y, cx, cy, s):
    return math.exp(-(((x - cx) ** 2) + ((y - cy) ** 2)) / (2 * s * s))


def _time(h, centre, s):
    return math.exp(-((h - centre) ** 2) / (2 * s * s))


class DemoWeather:
    def fetch(self, points, start: date, end: date):
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        base = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
        hours = ((end - start).days + 1) * 24
        out = []
        for lat, lon in points:
            wind, rain, snow = [], [], []
            for k in range(hours):
                h = (base + timedelta(hours=k) - now).total_seconds() / 3600
                w = 9 + 52 * _bump(lat, lon, 35.2, -101.8, 1.7) * _time(h, 20, 9) + 8 * _bump(lat, lon, 37.7, -97.3, 2.2) * _time(h, 14, 10)
                wind.append(round(w, 1))
                rain.append(round(0.78 * _bump(lat, lon, 36.5, -97.5, 1.6) * _time(h, 16, 7), 2))
                snow.append(round(2.9 * _bump(lat, lon, 39.6, -105.3, 1.8) * _time(h, 30, 9), 2))
            out.append(HourlySeries(base, wind, rain, snow))
        return out
