from datetime import date, datetime, timedelta, timezone

from django.test import SimpleTestCase

from trip.services.heatmap import build_heatmap, grid_for
from trip.services.planner import plan_trip
from trip.services.routing import RawRoute, routes_overlap
from trip.services.weather import HourlySeries, WeatherUnavailable

DEPART = datetime(2026, 12, 20, 6, 0, tzinfo=timezone.utc)


def northbound(lon, miles_deg=3.0, n=31):
    return [(30.0 + i * miles_deg / (n - 1), lon) for i in range(n)]


class FakeRouting:
    """Two routes: A (fast, along lon -97) and B (slower, along lon -95)."""

    def routes(self, origin, destination):
        return [RawRoute(northbound(-97.0), 4 * 3600), RawRoute(northbound(-95.0), 5 * 3600)]


class FakeWeather:
    """Gale on the western route from 08:00 UTC onward, calm everywhere else."""

    def __init__(self):
        self.calls = []

    def fetch(self, points, start, end):
        self.calls.append((len(points), start, end))
        out = []
        base = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
        hours = int(((end - start).days + 1) * 24)
        for lat, lon in points:
            wind = [60.0 if (lon < -96 and h >= 8) else 5.0 for h in range(hours)]
            out.append(HourlySeries(base, wind, [0.0] * hours, [0.0] * hours))
        return out


class PlannerTests(SimpleTestCase):
    def run_plan(self, load=42_000, interval=25):
        return plan_trip((30, -97), (33, -97), DEPART, load, interval, FakeRouting(), FakeWeather())

    def test_weather_is_read_at_the_eta_not_at_departure(self):
        # A leaves 06:00 and drives 4h. The gale starts at 08:00, so only the second half of A is hit.
        # Leaving at 12:00 puts every checkpoint, including the first, inside the gale.
        late = DEPART + timedelta(hours=6)
        result = plan_trip((30, -97), (33, -97), late, 42_000, 25, FakeRouting(), FakeWeather())
        a = next(r for r in result["routes"] if r["id"] == "A")
        winds = [c["weather"]["wind_mph"] for c in a["checkpoints"]]
        self.assertEqual(winds[0], 60.0)  # leaves at 12:00, already in the gale
        early = self.run_plan()
        a_early = next(r for r in early["routes"] if r["id"] == "A")
        self.assertEqual({c["weather"]["wind_mph"] for c in a_early["checkpoints"]}, {5.0, 60.0})
        first_bad = next(c for c in a_early["checkpoints"] if c["weather"]["wind_mph"] == 60.0)
        # forecast hours are matched to the nearest hour, so a 07:30 arrival already reads the 08:00 value
        self.assertGreaterEqual(datetime.fromisoformat(first_bad["eta"]), DEPART + timedelta(hours=1, minutes=30))
        self.assertGreater(first_bad["mile"], 0)

    def test_eta_grows_with_distance(self):
        result = self.run_plan()
        a = result["routes"][0]
        etas = [datetime.fromisoformat(c["eta"]) for c in a["checkpoints"]]
        self.assertEqual(etas, sorted(etas))
        self.assertEqual(etas[0], DEPART)
        self.assertEqual(etas[-1], DEPART + timedelta(hours=4))

    def test_heavy_load_makes_wind_no_travel_and_changes_the_pick(self):
        result = self.run_plan(load=42_000)
        self.assertEqual(result["recommendation"]["route_id"], "B")
        b = next(r for r in result["routes"] if r["id"] == "B")
        self.assertEqual(b["summary"]["severe_miles"], 0)
        a = next(r for r in result["routes"] if r["id"] == "A")
        self.assertGreater(a["summary"]["no_travel_miles"], 0)

    def test_ranks_and_recommended_flag(self):
        result = self.run_plan()
        ranks = {r["id"]: r["rank"] for r in result["routes"]}
        self.assertEqual(sorted(ranks.values()), [1, 2])
        self.assertEqual([r["id"] for r in result["routes"] if r["recommended"]], [result["recommendation"]["route_id"]])

    def test_one_weather_request_covers_all_routes(self):
        weather = FakeWeather()
        plan_trip((30, -97), (33, -97), DEPART, 0, 50, FakeRouting(), weather)
        self.assertEqual(len(weather.calls), 1)

    def test_spacing_changes_checkpoint_count_not_mileage_totals(self):
        coarse = self.run_plan(interval=50)["routes"][0]
        fine = self.run_plan(interval=10)["routes"][0]
        self.assertGreater(len(fine["checkpoints"]), len(coarse["checkpoints"]))
        self.assertAlmostEqual(sum(coarse["summary"]["level_miles"]), sum(fine["summary"]["level_miles"]), delta=1)


class RoutingHelperTests(SimpleTestCase):
    def test_identical_routes_overlap(self):
        self.assertTrue(routes_overlap(northbound(-97), northbound(-97)))

    def test_parallel_routes_two_degrees_apart_do_not(self):
        self.assertFalse(routes_overlap(northbound(-97), northbound(-95)))


class HeatmapTests(SimpleTestCase):
    def test_grid_is_bounded(self):
        centres, dlat, dlon = grid_for((30, -100, 40, -90))
        self.assertLessEqual(len(centres), 100)
        self.assertGreater(dlat, 0)
        self.assertGreater(dlon, 0)

    def test_heatmap_has_49_hours_and_levels(self):
        class Calm:
            def fetch(self, points, start, end):
                base = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
                n = ((end - start).days + 1) * 24
                return [HourlySeries(base, [60.0] * n, [0.0] * n, [0.0] * n) for _ in points]

        now = datetime(2026, 12, 19, 10, 30, tzinfo=timezone.utc)
        data = build_heatmap((30, -100, 40, -90), 0, Calm(), now=now)
        self.assertEqual(len(data["hours"]), 49)
        self.assertTrue(data["hours"][0].startswith("2026-12-19T10:00"))
        cell = data["cells"][0]
        self.assertEqual(len(cell["risk"]), 49)
        self.assertEqual(set(cell["risk"]), {4})


class WeatherSeriesTests(SimpleTestCase):
    def test_out_of_range_raises(self):
        s = HourlySeries(datetime(2026, 12, 20, tzinfo=timezone.utc), [1.0] * 24, [0.0] * 24, [0.0] * 24)
        with self.assertRaises(WeatherUnavailable):
            s.at(datetime(2026, 12, 22, tzinfo=timezone.utc))
