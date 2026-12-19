"""Put it together: routes, checkpoints, ETAs, weather at each ETA, risk, recommendation."""

from datetime import datetime, timedelta

from .checkpoints import build_checkpoints
from .recommend import explain, rank_routes, summarise
from .risk import assess
from .routing import RoutingProvider, thin
from .weather import WeatherProvider


def plan_trip(
    origin: tuple[float, float],
    destination: tuple[float, float],
    departure: datetime,
    load_lbs: float,
    interval_mi: float,
    routing: RoutingProvider,
    weather: WeatherProvider,
) -> dict:
    raw_routes = routing.routes(origin, destination)

    built = []
    for raw in raw_routes:
        cps, total_mi = build_checkpoints(raw.geometry, interval_mi)
        etas = [departure + timedelta(seconds=raw.duration_s * (cp.mile / total_mi)) for cp in cps]
        built.append((raw, cps, total_mi, etas))

    # One weather call covers every checkpoint on every route.
    all_points = [(cp.lat, cp.lon) for _, cps, _, _ in built for cp in cps]
    all_etas = [eta for _, _, _, etas in built for eta in etas]
    series = weather.fetch(all_points, min(all_etas).date(), max(all_etas).date())

    routes = []
    summaries = []
    cursor = 0
    for index, (raw, cps, total_mi, etas) in enumerate(built):
        out_cps = []
        scored = []
        for cp, eta in zip(cps, etas):
            # The forecast is read for the hour the truck gets there, not for now.
            conditions = series[cursor].at(eta)
            cursor += 1
            risk = assess(conditions["wind_mph"], conditions["rain_in_hr"], conditions["snow_in_hr"], load_lbs)
            scored.append((risk.level, cp.weight_mi))
            out_cps.append(
                {
                    "mile": round(cp.mile, 1),
                    "weight_mi": round(cp.weight_mi, 2),
                    "lat": round(cp.lat, 5),
                    "lon": round(cp.lon, 5),
                    "eta": eta.isoformat(),
                    "weather": {
                        "wind_mph": round(conditions["wind_mph"], 1),
                        "rain_in_hr": round(conditions["rain_in_hr"], 2),
                        "snow_in_hr": round(conditions["snow_in_hr"], 2),
                    },
                    "risk": risk.as_dict(),
                }
            )
        summary = summarise(scored, raw.duration_s)
        summaries.append(summary)
        routes.append(
            {
                "id": "ABC"[index],
                "label": f"Route {'ABC'[index]}",
                "distance_mi": round(total_mi, 1),
                "duration_s": round(raw.duration_s),
                "arrival": (departure + timedelta(seconds=raw.duration_s)).isoformat(),
                "geometry": [[round(lat, 5), round(lon, 5)] for lat, lon in thin(raw.geometry)],
                "checkpoints": out_cps,
                "summary": summary.as_dict(),
            }
        )

    order = rank_routes(summaries)
    labels = [r["label"] for r in routes]
    for rank, i in enumerate(order, start=1):
        routes[i]["rank"] = rank
        routes[i]["recommended"] = rank == 1

    return {
        "departure": departure.isoformat(),
        "load_lbs": load_lbs,
        "interval_mi": interval_mi,
        "routes": routes,
        "recommendation": {"route_id": routes[order[0]]["id"], "reasons": explain(summaries, order, labels)},
    }
