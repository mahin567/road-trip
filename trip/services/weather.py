"""Hourly weather from Open-Meteo (free, no API key)."""

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

import requests
from django.conf import settings
from django.core.cache import cache

BATCH_SIZE = 40  # coordinates per request keeps the URL short
MAX_FORECAST_DAYS = 15
logger = logging.getLogger(__name__)


class WeatherUnavailable(Exception):
    pass


@dataclass
class HourlySeries:
    """Hourly values, UTC. Wind in mph, rain and snow in inches per hour."""

    start: datetime
    wind: list[float]
    rain: list[float]
    snow: list[float]

    def index_at(self, when: datetime) -> int:
        idx = round((when - self.start).total_seconds() / 3600)
        if idx < 0 or idx >= len(self.wind):
            raise WeatherUnavailable(f"No forecast for {when.isoformat()}")
        return idx

    def at(self, when: datetime) -> dict:
        """Conditions for the forecast hour closest to `when`."""
        i = self.index_at(when)
        return {"wind_mph": self.wind[i], "rain_in_hr": self.rain[i], "snow_in_hr": self.snow[i]}


class WeatherProvider(Protocol):
    def fetch(self, points: list[tuple[float, float]], start: date, end: date) -> list[HourlySeries]: ...


def _round_point(p: tuple[float, float]) -> tuple[float, float]:
    # One decimal is about 11 km, close to the forecast grid, so nearby checkpoints and routes share a lookup.
    return (round(p[0], 1), round(p[1], 1))


class OpenMeteoProvider:
    def __init__(self, session: requests.Session | None = None):
        self.session = session or requests.Session()

    def fetch(self, points: list[tuple[float, float]], start: date, end: date) -> list[HourlySeries]:
        horizon = datetime.now(timezone.utc).date() + timedelta(days=MAX_FORECAST_DAYS)
        if end > horizon:
            raise WeatherUnavailable(f"Forecasts only reach {horizon.isoformat()}")

        rounded = [_round_point(p) for p in points]
        unique = list(dict.fromkeys(rounded))
        results: dict[tuple[float, float], HourlySeries] = {}

        missing = []
        for p in unique:
            hit = cache.get(self._key(p, start, end))
            if hit is not None:
                results[p] = hit
            else:
                missing.append(p)

        for i in range(0, len(missing), BATCH_SIZE):
            batch = missing[i : i + BATCH_SIZE]
            for p, series in zip(batch, self._request(batch, start, end)):
                results[p] = series
                cache.set(self._key(p, start, end), series, settings.WEATHER_CACHE_SECONDS)

        return [results[p] for p in rounded]

    @staticmethod
    def _key(p: tuple[float, float], start: date, end: date) -> str:
        raw = json.dumps([p, start.isoformat(), end.isoformat()])
        return "wx:" + hashlib.md5(raw.encode()).hexdigest()

    def _request(self, batch: list[tuple[float, float]], start: date, end: date) -> list[HourlySeries]:
        params = {
            "latitude": ",".join(str(p[0]) for p in batch),
            "longitude": ",".join(str(p[1]) for p in batch),
            "hourly": "wind_speed_10m,rain,showers,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        try:
            resp = self.session.get(settings.OPEN_METEO_URL, params=params, timeout=25)
            if resp.status_code == 429:
                logger.warning("Open-Meteo rate limit: %s", resp.text)
                raise WeatherUnavailable("The weather service is busy. Please try again later.")
            resp.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Open-Meteo request failed: %s", exc)
            raise WeatherUnavailable("Could not reach the weather service. Please try again.") from exc

        payload = resp.json()
        if isinstance(payload, dict):
            payload = [payload]
        if len(payload) != len(batch):
            raise WeatherUnavailable("Weather service returned an unexpected response")

        out = []
        for item in payload:
            hourly = item["hourly"]
            first = datetime.fromisoformat(hourly["time"][0]).replace(tzinfo=timezone.utc)
            clean = lambda values: [float(v or 0.0) for v in values]  # noqa: E731 (null means no data, treat as calm)
            rain = [a + b for a, b in zip(clean(hourly["rain"]), clean(hourly["showers"]))]
            out.append(HourlySeries(first, clean(hourly["wind_speed_10m"]), rain, clean(hourly["snowfall"])))
        return out
