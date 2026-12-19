from django.test import SimpleTestCase

from trip.services.checkpoints import build_checkpoints, cumulative_miles, haversine_mi

# A straight line due north, one degree of latitude is about 69 miles.
LINE = [(30.0 + i * 0.1, -97.0) for i in range(0, 31)]  # 3 degrees, about 207 miles


class CheckpointTests(SimpleTestCase):
    def test_haversine_one_degree_of_latitude(self):
        self.assertAlmostEqual(haversine_mi((30, -97), (31, -97)), 69.09, delta=0.2)

    def test_spacing_and_endpoints(self):
        cps, total = build_checkpoints(LINE, 50)
        miles = [c.mile for c in cps]
        self.assertEqual(miles[0], 0)
        self.assertAlmostEqual(miles[-1], total)
        self.assertEqual([round(m) for m in miles[:4]], [0, 50, 100, 150])
        self.assertAlmostEqual(cumulative_miles(LINE)[-1], total)

    def test_every_spacing_gives_the_right_count(self):
        for interval in (10, 25, 50):
            cps, total = build_checkpoints(LINE, interval)
            self.assertEqual(len(cps), int(total // interval) + 1 + (0 if total % interval == 0 else 1))

    def test_weights_add_up_to_route_length(self):
        for interval in (10, 25, 50):
            with self.subTest(interval=interval):
                cps, total = build_checkpoints(LINE, interval)
                self.assertAlmostEqual(sum(c.weight_mi for c in cps), total, places=6)

    def test_points_lie_on_the_line(self):
        cps, _ = build_checkpoints(LINE, 25)
        for c in cps:
            self.assertAlmostEqual(c.lon, -97.0)
        self.assertGreater(cps[1].lat, cps[0].lat)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            build_checkpoints([(0, 0)], 10)
        with self.assertRaises(ValueError):
            build_checkpoints(LINE, 0)
