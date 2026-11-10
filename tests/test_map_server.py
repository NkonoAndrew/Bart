import unittest
from unittest.mock import patch

from map_server import MapData


class MapTests(unittest.TestCase):
    def test_demo_has_all_plywood_coordinates_and_times(self):
        data = MapData(demo=True)
        data.refresh()
        snapshot = data.snapshot()
        self.assertEqual(snapshot["mode"], "demo")
        self.assertIsNone(snapshot["error"])
        self.assertEqual(len(snapshot["stations"]), 23)
        self.assertTrue({"CAST", "WDUB", "DUBL", "NBRK"}.issubset(
            {s["station_id"] for s in snapshot["stations"]}))
        self.assertEqual({s["color"] for s in snapshot["stations"]}, {"red", "yellow", "green", "blue", "orange", "off"})
        for station in snapshot["stations"]:
            self.assertTrue(-90 <= station["latitude"] <= 90)
            self.assertTrue(-180 <= station["longitude"] <= 180)
        self.assertIn("PCTR", {s["station_id"] for s in snapshot["stations"]})

    def test_feed_error_replaces_previous_colored_frame(self):
        data = MapData(demo=True)
        data.refresh()
        with patch.object(data.source, "fetch", side_effect=RuntimeError("Offline")):
            data.refresh()
        snapshot = data.snapshot()
        self.assertEqual(snapshot["error"], "Offline")
        self.assertTrue(all(s["minutes"] is None and s["color"] == "off"
                            for s in snapshot["stations"]))


if __name__ == "__main__":
    unittest.main()
