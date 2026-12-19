"""Summarise a route's risk and pick the best route."""

from dataclasses import dataclass

from .risk import HIGH, SEVERE


@dataclass(frozen=True)
class RouteSummary:
    severe_miles: float  # Severe and No Travel
    no_travel_miles: float
    high_miles: float
    avg_risk: float  # 1 (Low) to 5 (No Travel), weighted by miles
    duration_s: float
    level_miles: tuple[float, float, float, float, float]

    def sort_key(self) -> tuple:
        # Safety first. Travel time only breaks ties.
        return (round(self.severe_miles, 6), round(self.high_miles, 6), round(self.avg_risk, 6), self.duration_s)

    def as_dict(self) -> dict:
        return {
            "severe_miles": round(self.severe_miles, 1),
            "no_travel_miles": round(self.no_travel_miles, 1),
            "high_miles": round(self.high_miles, 1),
            "avg_risk": round(self.avg_risk, 2),
            "duration_s": round(self.duration_s),
            "level_miles": [round(v, 1) for v in self.level_miles],
        }


def summarise(levels_and_weights: list[tuple[int, float]], duration_s: float) -> RouteSummary:
    by_level = [0.0] * 5
    for level, weight in levels_and_weights:
        by_level[level] += weight
    total = sum(by_level) or 1.0
    avg = sum((level + 1) * miles for level, miles in enumerate(by_level)) / total
    return RouteSummary(
        severe_miles=by_level[SEVERE] + by_level[4],
        no_travel_miles=by_level[4],
        high_miles=by_level[HIGH],
        avg_risk=avg,
        duration_s=duration_s,
        level_miles=tuple(by_level),
    )


def rank_routes(summaries: list[RouteSummary]) -> list[int]:
    """Indexes of the routes, best first."""
    return sorted(range(len(summaries)), key=lambda i: (summaries[i].sort_key(), i))


def explain(summaries: list[RouteSummary], order: list[int], labels: list[str]) -> list[str]:
    """Plain language reasons the winner won, following the comparison order."""
    best = summaries[order[0]]
    if len(order) < 2:
        return ["Only one route was available."]
    runner = summaries[order[1]]
    name = labels[order[0]]
    if best.severe_miles != runner.severe_miles:
        reasons = [f"{name} has the fewest Severe or worse miles ({best.severe_miles:.0f} against {runner.severe_miles:.0f})."]
    elif best.high_miles != runner.high_miles:
        reasons = [
            f"Severe miles are equal, and {name} has fewer High miles ({best.high_miles:.0f} against {runner.high_miles:.0f})."
        ]
    elif best.avg_risk != runner.avg_risk:
        reasons = [f"Severe and High miles are equal, and {name} has the lowest average risk ({best.avg_risk:.2f})."]
    else:
        reasons = [f"Risk is equal on every measure, so {name} wins on travel time."]
    fastest = min(range(len(summaries)), key=lambda i: summaries[i].duration_s)
    if fastest != order[0]:
        extra_min = (best.duration_s - summaries[fastest].duration_s) / 60
        reasons.append(f"It takes {extra_min:.0f} minutes longer than the fastest route, {labels[fastest]}.")
    return reasons
