import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import wifi_location


class WifiLocationTests(unittest.TestCase):
    def test_filters_and_deduplicates_bssids(self):
        points = wifi_location.parse_access_points(
            "00:11:22:33:44:55\n00:11:22:33:44:55\n"
            "02:11:22:33:44:55\n01:11:22:33:44:55\n"
            "00:00:5E:00:00:01\n00:00:00:00:00:00\ninvalid\n"
        )
        self.assertEqual(points, [{"macAddress": "00:11:22:33:44:55"}])

    @patch.dict("os.environ", {"GOOGLE_GEOLOCATION_API_KEY": "test-secret"})
    @patch("wifi_location.scan_access_points", return_value=[
        {"macAddress": "00:11:22:33:44:55"}, {"macAddress": "04:11:22:33:44:55"}])
    def test_request_disables_ip_fallback_and_reads_accuracy(self, scan):
        response = io.BytesIO(json.dumps({
            "location": {"lat": 37.79, "lng": -122.39}, "accuracy": 80}).encode())
        with patch("wifi_location.urlopen", return_value=response) as call:
            self.assertEqual(wifi_location.locate(), (37.79, -122.39, 80))
        body = json.loads(call.call_args.args[0].data)
        self.assertIs(body["considerIp"], False)
        self.assertEqual(body["wifiAccessPoints"], scan.return_value)

    @patch.dict("os.environ", {"GOOGLE_GEOLOCATION_API_KEY": "test-secret"})
    @patch("wifi_location.scan_access_points", return_value=[])
    def test_http_error_does_not_expose_key(self, scan):
        error = HTTPError("https://example.com/?key=test-secret", 403, "Denied", {}, None)
        with patch("wifi_location.urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                wifi_location.locate()
        self.assertNotIn("test-secret", str(caught.exception))
        self.assertIn("403", str(caught.exception))

    @patch("wifi_location.subprocess.run")
    def test_insufficient_access_points_stops_lookup(self, run):
        run.return_value.stdout = "00:11:22:33:44:55\n"
        with self.assertRaisesRegex(RuntimeError, "Fewer than two"):
            wifi_location.scan_access_points()


if __name__ == "__main__":
    unittest.main()
