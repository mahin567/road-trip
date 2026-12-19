"""Risk scoring for a single checkpoint.

Thresholds follow the assessment brief. A value that sits exactly on a boundary
takes the higher level (lower bound inclusive), except where the brief gives an
inclusive upper bound ("0.50 to 1.00" is Severe, "above 1.00" is No Travel).
"""

from dataclasses import dataclass

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_NAMES = ("Low", "Moderate", "High", "Severe", "No Travel")

# Load overrides (pounds)
HEAVY_LOAD_LBS = 30_000
VERY_HEAVY_LOAD_LBS = 40_000


def wind_level(wind_mph: float, load_lbs: float = 0) -> int:
    """Wind level, including the heavy load overrides."""
    if wind_mph >= 55:
        return NO_TRAVEL
    if wind_mph >= 45:
        return NO_TRAVEL if load_lbs > HEAVY_LOAD_LBS else SEVERE
    if wind_mph >= 35:
        return SEVERE if load_lbs > VERY_HEAVY_LOAD_LBS else HIGH
    if wind_mph >= 25:
        return MODERATE
    return LOW


def rain_level(rain_in_hr: float) -> int:
    if rain_in_hr > 1.00:
        return NO_TRAVEL
    if rain_in_hr >= 0.50:
        return SEVERE
    if rain_in_hr >= 0.25:
        return HIGH
    if rain_in_hr >= 0.10:
        return MODERATE
    return LOW


def snow_level(snow_in_hr: float) -> int:
    if snow_in_hr > 3.0:
        return NO_TRAVEL
    if snow_in_hr >= 2.0:
        return SEVERE
    if snow_in_hr >= 1.0:
        return HIGH
    if snow_in_hr >= 0.5:
        return MODERATE
    return LOW


@dataclass(frozen=True)
class RiskResult:
    level: int
    wind_level: int
    rain_level: int
    snow_level: int
    driver: str | None  # "wind", "rain", "snow" or None when everything is Low
    load_override: bool  # True when the load pushed wind above its unloaded level

    @property
    def name(self) -> str:
        return LEVEL_NAMES[self.level]

    def as_dict(self) -> dict:
        return {
            "level": self.level,
            "name": self.name,
            "wind_level": self.wind_level,
            "rain_level": self.rain_level,
            "snow_level": self.snow_level,
            "driver": self.driver,
            "load_override": self.load_override,
        }


def assess(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float = 0) -> RiskResult:
    """Overall risk is the worst of wind, rain and snow. Rain and snow are not added together."""
    w = wind_level(wind_mph, load_lbs)
    r = rain_level(rain_in_hr)
    s = snow_level(snow_in_hr)
    level = max(w, r, s)
    driver = None
    if level > LOW:
        driver = next(name for name, value in (("wind", w), ("rain", r), ("snow", s)) if value == level)
    return RiskResult(
        level=level,
        wind_level=w,
        rain_level=r,
        snow_level=s,
        driver=driver,
        load_override=w > wind_level(wind_mph, 0),
    )
