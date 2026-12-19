"""A coarse weather grid over the trip for the 0 to 48 hour heatmap slider."""

from datetime import datetime, timedelta, timezone

from .risk import assess
from .weather import WeatherProvider

HOURS = 48
MAX_SIDE = 10
MIN_SIDE = 4


def grid_for(bbox: tuple[float, float, float, float], pad: float = 0.4) -> tuple[list[tuple[float, float]], float, float]:
    """Cell centres covering the box, and the cell height and width in degrees."""
    south, west, north, east = bbox
    south, west, north, east = south - pad, west - pad, north + pad, east + pad
    height, width = north - south, east - west
    if width >= height:
        cols = MAX_SIDE
        rows = max(MIN_SIDE, min(MAX_SIDE, round(MAX_SIDE * height / width)))
    else:
        rows = MAX_SIDE
        cols = max(MIN_SIDE, min(MAX_SIDE, round(MAX_SIDE * width / height)))
    dlat, dlon = height / rows, width / cols
    centres = [(south + (r + 0.5) * dlat, west + (c + 0.5) * dlon) for r in range(rows) for c in range(cols)]
    return centres, dlat, dlon


def build_heatmap(
    bbox: tuple[float, float, float, float], load_lbs: float, weather: WeatherProvider, now: datetime | None = None
) -> dict:
    now = (now or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    centres, dlat, dlon = grid_for(bbox)
    end = now + timedelta(hours=HOURS)
    series = weather.fetch(centres, now.date(), end.date())

    hours = [(now + timedelta(hours=h)).isoformat() for h in range(HOURS + 1)]
    cells = []
    for (lat, lon), s in zip(centres, series):
        start = s.index_at(now)
        wind, rain, snow, risk = [], [], [], []
        for h in range(HOURS + 1):
            i = start + h
            w, r, sn = s.wind[i], s.rain[i], s.snow[i]
            wind.append(round(w, 1))
            rain.append(round(r, 2))
            snow.append(round(sn, 2))
            risk.append(assess(w, r, sn, load_lbs).level)
        cells.append({"lat": round(lat, 4), "lon": round(lon, 4), "wind": wind, "rain": rain, "snow": snow, "risk": risk})

    return {"hours": hours, "cell": {"dlat": round(dlat, 4), "dlon": round(dlon, 4)}, "cells": cells}
