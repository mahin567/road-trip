from django.test import SimpleTestCase

from trip.services.recommend import explain, rank_routes, summarise


def route(levels, duration=3600):
    """levels: list of (level, miles)."""
    return summarise(levels, duration)


class SummaryTests(SimpleTestCase):
    def test_severe_miles_include_no_travel(self):
        s = route([(0, 10), (3, 5), (4, 5), (2, 20)])
        self.assertEqual(s.severe_miles, 10)
        self.assertEqual(s.no_travel_miles, 5)
        self.assertEqual(s.high_miles, 20)

    def test_average_risk_is_one_to_five_weighted_by_miles(self):
        self.assertEqual(route([(0, 50), (0, 50)]).avg_risk, 1)
        self.assertEqual(route([(4, 10)]).avg_risk, 5)
        self.assertAlmostEqual(route([(0, 75), (4, 25)]).avg_risk, 2.0)


class RankTests(SimpleTestCase):
    def test_fewest_severe_miles_beats_everything_else(self):
        safe_slow = route([(0, 100)], duration=10_000)
        risky_fast = route([(0, 90), (3, 10)], duration=1_000)
        self.assertEqual(rank_routes([risky_fast, safe_slow]), [1, 0])

    def test_high_miles_break_a_severe_tie(self):
        a = route([(2, 30), (0, 70)])
        b = route([(2, 10), (0, 90)])
        self.assertEqual(rank_routes([a, b]), [1, 0])

    def test_average_risk_breaks_a_high_tie(self):
        a = route([(1, 50), (0, 50)])
        b = route([(0, 100)])
        self.assertEqual(rank_routes([a, b]), [1, 0])

    def test_time_is_only_the_last_tiebreaker(self):
        a = route([(0, 100)], duration=5000)
        b = route([(0, 100)], duration=4000)
        self.assertEqual(rank_routes([a, b]), [1, 0])

    def test_explanation_names_the_deciding_measure(self):
        a = route([(0, 100)], duration=9000)
        b = route([(3, 10), (0, 90)], duration=3000)
        order = rank_routes([a, b])
        reasons = explain([a, b], order, ["Route A", "Route B"])
        self.assertIn("fewest Severe", reasons[0])
        self.assertIn("longer than the fastest", reasons[1])
