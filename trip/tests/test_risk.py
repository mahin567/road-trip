from django.test import SimpleTestCase

from trip.services.risk import HIGH, LOW, MODERATE, NO_TRAVEL, SEVERE, assess, rain_level, snow_level, wind_level


class WindTests(SimpleTestCase):
    def test_bands_for_a_light_load(self):
        cases = {10: LOW, 24.9: LOW, 25: MODERATE, 34: MODERATE, 35: HIGH, 44: HIGH, 45: SEVERE, 54: SEVERE, 55: NO_TRAVEL, 80: NO_TRAVEL}
        for wind, expected in cases.items():
            with self.subTest(wind=wind):
                self.assertEqual(wind_level(wind, 10_000), expected)

    def test_no_travel_at_55_for_any_load(self):
        self.assertEqual(wind_level(55, 0), NO_TRAVEL)

    def test_45_to_54_is_no_travel_above_30000_lb(self):
        self.assertEqual(wind_level(50, 30_000), SEVERE)
        self.assertEqual(wind_level(50, 30_001), NO_TRAVEL)

    def test_35_to_44_is_severe_above_40000_lb(self):
        self.assertEqual(wind_level(40, 40_000), HIGH)
        self.assertEqual(wind_level(40, 40_001), SEVERE)

    def test_load_does_not_affect_light_wind(self):
        self.assertEqual(wind_level(20, 80_000), LOW)
        self.assertEqual(wind_level(30, 80_000), MODERATE)


class PrecipitationTests(SimpleTestCase):
    def test_rain_bands(self):
        cases = {0.0: LOW, 0.09: LOW, 0.10: MODERATE, 0.24: MODERATE, 0.25: HIGH, 0.49: HIGH, 0.50: SEVERE, 1.00: SEVERE, 1.01: NO_TRAVEL}
        for rain, expected in cases.items():
            with self.subTest(rain=rain):
                self.assertEqual(rain_level(rain), expected)

    def test_snow_bands(self):
        cases = {0.0: LOW, 0.49: LOW, 0.5: MODERATE, 0.99: MODERATE, 1.0: HIGH, 1.99: HIGH, 2.0: SEVERE, 3.0: SEVERE, 3.01: NO_TRAVEL}
        for snow, expected in cases.items():
            with self.subTest(snow=snow):
                self.assertEqual(snow_level(snow), expected)


class AssessTests(SimpleTestCase):
    def test_worst_factor_wins(self):
        result = assess(wind_mph=10, rain_in_hr=0.3, snow_in_hr=0.6)
        self.assertEqual(result.level, HIGH)
        self.assertEqual(result.driver, "rain")

    def test_all_low_has_no_driver(self):
        result = assess(5, 0, 0)
        self.assertEqual((result.level, result.driver), (LOW, None))

    def test_rain_and_snow_are_not_added(self):
        self.assertEqual(assess(0, 0.2, 0.7).level, MODERATE)

    def test_load_override_is_flagged(self):
        heavy = assess(50, 0, 0, load_lbs=35_000)
        self.assertEqual(heavy.level, NO_TRAVEL)
        self.assertTrue(heavy.load_override)
        light = assess(50, 0, 0, load_lbs=20_000)
        self.assertEqual(light.level, SEVERE)
        self.assertFalse(light.load_override)
