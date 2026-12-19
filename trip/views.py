import json
from datetime import datetime, timedelta, timezone

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .services.demo import DemoRouting, DemoWeather, demo_geocode
from .services.geocode import GeocodeError, geocode
from .services.heatmap import build_heatmap
from .services.planner import plan_trip
from .services.routing import OsrmProvider, RoutingError
from .services.weather import OpenMeteoProvider, WeatherUnavailable

MAX_LOAD_LBS = 80_000
MAX_DAYS_AHEAD = 14


class BadRequest(Exception):
    pass


def _providers():
    if settings.DEMO_MODE:
        return demo_geocode, DemoRouting(), DemoWeather()
    return geocode, OsrmProvider(), OpenMeteoProvider()


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": message}, status=status)


def _parse_load(value) -> float:
    try:
        load = float(value)
    except (TypeError, ValueError):
        raise BadRequest("Load must be a number of pounds")
    if not 0 <= load <= MAX_LOAD_LBS:
        raise BadRequest(f"Load must be between 0 and {MAX_LOAD_LBS:,} lb")
    return load


def _parse_departure(value) -> datetime:
    try:
        departure = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise BadRequest("Departure must be an ISO date and time")
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if departure < now - timedelta(hours=1):
        raise BadRequest("Departure is in the past")
    if departure > now + timedelta(days=MAX_DAYS_AHEAD):
        raise BadRequest(f"Forecasts only cover the next {MAX_DAYS_AHEAD} days")
    return departure


@require_GET
def health(request):
    return JsonResponse({"ok": True})


@csrf_exempt
@require_POST
def plan(request):
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return _error("Request body must be JSON")

    try:
        load = _parse_load(body.get("load_lbs", 0))
        departure = _parse_departure(body.get("departure"))
        interval = int(body.get("interval_mi", 50))
        if interval not in settings.ALLOWED_CHECKPOINT_INTERVALS:
            raise BadRequest(f"Checkpoint spacing must be one of {list(settings.ALLOWED_CHECKPOINT_INTERVALS)} miles")
        find_place, routing, weather = _providers()
        origin = find_place(body.get("origin", ""))
        destination = find_place(body.get("destination", ""))
        result = plan_trip(
            (origin.lat, origin.lon),
            (destination.lat, destination.lon),
            departure,
            load,
            interval,
            routing=routing,
            weather=weather,
        )
    except (BadRequest, GeocodeError, RoutingError) as exc:
        return _error(str(exc))
    except WeatherUnavailable as exc:
        return _error(str(exc), 502)

    result["origin"] = origin.as_dict()
    result["destination"] = destination.as_dict()
    return JsonResponse(result)


@require_GET
def heatmap(request):
    try:
        bbox = tuple(float(request.GET[k]) for k in ("south", "west", "north", "east"))
        load = _parse_load(request.GET.get("load_lbs", 0))
    except (KeyError, ValueError):
        return _error("south, west, north and east are required numbers")
    except BadRequest as exc:
        return _error(str(exc))

    try:
        return JsonResponse(build_heatmap(bbox, load, _providers()[2]))
    except WeatherUnavailable as exc:
        return _error(str(exc), 502)
