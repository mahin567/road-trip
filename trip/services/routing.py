"""Route alternatives from OSRM (free, no API key)."""

import math
from dataclasses import dataclass
from typing import Protocol

import requests
from django.conf import settings

from .checkpoints import EARTH_RADIUS_MI, cumulative_miles, point_at

MAX_POINTS = 1500  # geometry sent to the browser is thinned to about this many points
WANTED_ROUTES = 3
OVERLAP_MILES = 2.0
OVERLAP_SHARE = 0.85
MAX_DETOUR = 1.7  # drop alternatives longer than this multiple of the shortest


class RoutingError(Exception):
    pass


@dataclass
class RawRoute:
    geometry: list[tuple[float, float]]  # (lat, lon)
    duration_s: float


class RoutingProvider(Protocol):
    def routes(self, origin: tuple[float, float], destination: tuple[float, float]) -> list[RawRoute]: ...


def thin(geometry: list[tuple[float, float]], limit: int = MAX_POINTS) -> list[tuple[float, float]]:
    if len(geometry) <= limit:
        return geometry
    step = math.ceil(len(geometry) / limit)
    out = geometry[::step]
    if out[-1] != geometry[-1]:
        out.append(geometry[-1])
    return out


def _distance_to_polyline_mi(p: tuple[float, float], line: list[tuple[float, float]]) -> float:
    """Shortest distance from a point to a polyline, using a local flat projection (fine at a few miles)."""
    k = math.cos(math.radians(p[0]))
    best = math.inf
    for (alat, alon), (blat, blon) in zip(line, line[1:]):
        ax, ay = (alon - p[1]) * k, alat - p[0]
        bx, by = (blon - p[1]) * k, blat - p[0]
        dx, dy = bx - ax, by - ay
        seg = dx * dx + dy * dy
        t = 0.0 if seg == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg))
        dist = math.hypot(ax + t * dx, ay + t * dy)
        best = min(best, dist)
    return math.radians(best) * EARTH_RADIUS_MI


def routes_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> bool:
    """True when most of route `a` runs along route `b`."""
    cum = cumulative_miles(a)
    if cum[-1] == 0:
        return True
    samples = 24
    close = 0
    for k in range(samples):
        p = point_at(a, cum, cum[-1] * k / (samples - 1))
        if _distance_to_polyline_mi(p, b) <= OVERLAP_MILES:
            close += 1
    return close / samples >= OVERLAP_SHARE


class OsrmProvider:
    def __init__(self, session: requests.Session | None = None):
        self.session = session or requests.Session()

    def routes(self, origin: tuple[float, float], destination: tuple[float, float]) -> list[RawRoute]:
        found = self._fetch([origin, destination], alternatives=True)
        if not found:
            raise RoutingError("No driving route found between those places")

        # OSRM often returns fewer than three alternatives. Ask again through detour points on either side.
        for offset in (0.18, -0.18, 0.32, -0.32):
            if len(found) >= WANTED_ROUTES:
                break
            via = self._via_point(origin, destination, offset)
            try:
                candidates = self._fetch([origin, via, destination], alternatives=False)
            except RoutingError:
                continue
            for cand in candidates:
                if not any(routes_overlap(cand.geometry, f.geometry) and routes_overlap(f.geometry, cand.geometry) for f in found):
                    found.append(cand)

        shortest = min(cumulative_miles(r.geometry)[-1] for r in found)
        found = [r for r in found if cumulative_miles(r.geometry)[-1] <= shortest * MAX_DETOUR]
        return found[:WANTED_ROUTES]

    @staticmethod
    def _via_point(o: tuple[float, float], d: tuple[float, float], offset: float) -> tuple[float, float]:
        mid = ((o[0] + d[0]) / 2, (o[1] + d[1]) / 2)
        dlat, dlon = d[0] - o[0], d[1] - o[1]
        # perpendicular to the straight line, scaled so the detour is `offset` of the trip length
        return (mid[0] - dlon * offset, mid[1] + dlat * offset)

    def _fetch(self, stops: list[tuple[float, float]], alternatives: bool) -> list[RawRoute]:
        coords = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in stops)
        url = f"{settings.OSRM_URL}/route/v1/driving/{coords}"
        params = {"overview": "full", "geometries": "geojson", "steps": "false", "alternatives": "3" if alternatives else "false"}
        try:
            resp = self.session.get(url, params=params, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise RoutingError(f"Routing service failed: {exc}") from exc
        data = resp.json()
        if data.get("code") != "Ok":
            raise RoutingError(data.get("message") or "No driving route found between those places")
        return [
            RawRoute(geometry=[(lat, lon) for lon, lat in r["geometry"]["coordinates"]], duration_s=r["duration"])
            for r in data["routes"]
        ]
