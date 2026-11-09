import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import bart_routes


class RouteTests(unittest.TestCase):
    station = {"latitude": 38.0, "longitude": -121.8}

    def request(self, payload, mode="WALK"):
        response = io.BytesIO(json.dumps(payload).encode())
        with patch("bart_routes.get_api_key", return_value="test-key"), \
             patch("bart_routes.urlopen", return_value=response) as call:
            result = bart_routes.route(37.8, -121.5, self.station, mode)
        body = json.loads(call.call_args.args[0].data)
        self.assertEqual(body["travelMode"], mode)
        self.assertEqual(body["destination"]["location"]["latLng"]["latitude"], 38.0)
        return result

    def test_units_and_rounding(self):
        result = self.request({"routes": [{"distanceMeters": 1609.344, "duration": "60.5s"}]})
        self.assertAlmostEqual(result["miles"], 1)
        self.assertEqual(result["minutes"], 2)

    def test_no_route(self):
        self.assertIsNone(self.request({"routes": []}, "DRIVE"))
        self.assertEqual(bart_routes.summary("Walk", None), "Walk: no route")

    def test_invalid_duration(self):
        with self.assertRaisesRegex(RuntimeError, "invalid"):
            self.request({"routes": [{"distanceMeters": 500, "duration": "NaNs"}]})

    def test_service_error_is_not_distance(self):
        error = HTTPError("https://routes.googleapis.com", 403, "Denied", {}, None)
        with patch("bart_routes.get_api_key", return_value="test-key"), \
             patch("bart_routes.urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "Routes HTTP 403"):
                bart_routes.route(37.8, -121.5, self.station, "DRIVE")


if __name__ == "__main__":
    unittest.main()
