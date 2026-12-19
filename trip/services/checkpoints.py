"""Place checkpoints along a route geometry."""

import math
from dataclasses import dataclass

EARTH_RADIUS_MI = 3958.7613


def haversine_mi(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(h))


def cumulative_miles(geometry: list[tuple[float, float]]) -> list[float]:
    cum = [0.0]
    for prev, cur in zip(geometry, geometry[1:]):
        cum.append(cum[-1] + haversine_mi(prev, cur))
    return cum


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    lat: float
    lon: float
    weight_mi: float  # miles of road this checkpoint speaks for


def point_at(geometry: list[tuple[float, float]], cum: list[float], mile: float) -> tuple[float, float]:
    """Interpolate the lat/lon at a distance along the route."""
    if mile <= 0:
        return geometry[0]
    if mile >= cum[-1]:
        return geometry[-1]
    lo, hi = 0, len(cum) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if cum[mid] <= mile:
            lo = mid
        else:
            hi = mid
    span = cum[hi] - cum[lo] or 1.0
    t = (mile - cum[lo]) / span
    return (
        geometry[lo][0] + (geometry[hi][0] - geometry[lo][0]) * t,
        geometry[lo][1] + (geometry[hi][1] - geometry[lo][1]) * t,
    )


def build_checkpoints(geometry: list[tuple[float, float]], interval_mi: float) -> tuple[list[Checkpoint], float]:
    """Return checkpoints at 0, interval, 2*interval ... plus one at the destination.

    Each checkpoint covers the road halfway to its neighbours, so the weights add up to the route length
    whatever the spacing. That keeps "Severe miles" comparable across 10, 25 and 50 mile spacing.
    """
    if len(geometry) < 2:
        raise ValueError("A route needs at least two points")
    if interval_mi <= 0:
        raise ValueError("Checkpoint interval must be positive")

    cum = cumulative_miles(geometry)
    total = cum[-1]
    miles = []
    m = 0.0
    while m < total - 1e-6:
        miles.append(m)
        m += interval_mi
    miles.append(total)

    out = []
    for i, mile in enumerate(miles):
        left = (mile - miles[i - 1]) / 2 if i > 0 else 0.0
        right = (miles[i + 1] - mile) / 2 if i < len(miles) - 1 else 0.0
        lat, lon = point_at(geometry, cum, mile)
        out.append(Checkpoint(mile=mile, lat=lat, lon=lon, weight_mi=left + right))
    return out, total
