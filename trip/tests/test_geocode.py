from unittest.mock import MagicMock, patch

import requests
from django.core.cache import cache
from django.test import SimpleTestCase

from trip.services.geocode import GeocodeError, geocode


def response(payload, status=200):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = payload
    if status >= 400:
        r.raise_for_status.side_effect = requests.HTTPError(f"{status} Client Error: Forbidden")
    return r


DENVER = {
    "results": [
        {"name": "Denver", "latitude": 39.7392, "longitude": -104.9847, "admin1": "Colorado", "country": "United States", "country_code": "US"},
    ]
}
DALLAS = {
    "results": [
        {"name": "Dallas", "latitude": 44.9, "longitude": -123.3, "admin1": "Oregon", "country": "United States", "country_code": "US"},
        {"name": "Dallas", "latitude": 32.78, "longitude": -96.8, "admin1": "Texas", "country": "United States", "country_code": "US"},
    ]
}


class GeocodeTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_coordinates_need_no_lookup(self):
        with patch("trip.services.geocode.requests.get") as get:
            place = geocode("32.78, -96.8")
        get.assert_not_called()
        self.assertEqual((place.lat, place.lon), (32.78, -96.8))

    def test_falls_back_when_nominatim_refuses(self):
        with patch("trip.services.geocode.requests.get", side_effect=[response({}, 403), response(DENVER)]) as get:
            place = geocode("Denver, CO")
        self.assertEqual(get.call_count, 2)
        self.assertAlmostEqual(place.lat, 39.7392)
        self.assertIn("Colorado", place.label)

    def test_state_abbreviation_picks_the_right_city(self):
        with patch("trip.services.geocode.requests.get", side_effect=[response({}, 403), response(DALLAS)]):
            place = geocode("Dallas, TX")
        self.assertAlmostEqual(place.lon, -96.8)

    def test_nominatim_result_is_used_when_it_works(self):
        row = [{"display_name": "Denver, Colorado, USA", "lat": "39.7", "lon": "-105.0"}]
        with patch("trip.services.geocode.requests.get", return_value=response(row)) as get:
            place = geocode("Denver")
        self.assertEqual(get.call_count, 1)
        self.assertEqual(place.label, "Denver, Colorado, USA")

    def test_both_services_failing_gives_a_clear_error(self):
        with patch("trip.services.geocode.requests.get", return_value=response({}, 403)):
            with self.assertRaises(GeocodeError) as ctx:
                geocode("Nowhere")
        self.assertIn("Place search failed", str(ctx.exception))

    def test_unknown_place(self):
        with patch("trip.services.geocode.requests.get", side_effect=[response([]), response({})]):
            with self.assertRaises(GeocodeError) as ctx:
                geocode("Zzzzzz")
        self.assertIn("Could not find", str(ctx.exception))
