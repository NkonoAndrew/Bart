from datetime import datetime, timezone
import unittest
from station_leds import frame, pixel_mapping


class StationLedTests(unittest.TestCase):
    def snapshot(self):
        return {'mode': 'live', 'error': None,
                'updated_at': datetime.fromtimestamp(1000, timezone.utc).isoformat(),
                'stations': [{'station_id': 'A', 'status': 'predicted',
                              'line_color': '#0099CC', 'pulse': 'steady'}]}

    def test_maps_line_color_and_clears_unused_pixels(self):
        colors = frame(self.snapshot(), {'A': 2}, 1000)
        self.assertEqual(colors[2], (0, 153, 204))
        self.assertEqual(sum(c != (0, 0, 0) for c in colors), 1)

    def test_motion_off_stale_and_demo_clear_string(self):
        snapshot = self.snapshot()
        self.assertTrue(all(c == (0, 0, 0) for c in frame(snapshot, {'A': 2}, 1000, False)))
        self.assertTrue(all(c == (0, 0, 0) for c in frame(snapshot, {'A': 2}, 1050)))
        snapshot['mode'] = 'demo'
        self.assertTrue(all(c == (0, 0, 0) for c in frame(snapshot, {'A': 2}, 1000)))

    def test_preview_order_is_explicit_and_has_23_pixels(self):
        with self.assertRaises(ValueError):
            pixel_mapping()
        mapping = pixel_mapping(preview=True)
        self.assertEqual(len(mapping), 23)
        self.assertEqual(set(mapping.values()), set(range(23)))

    def test_pulse_varies_without_changing_channel_identity(self):
        snapshot = self.snapshot()
        snapshot['stations'][0]['pulse'] = 'fast'
        first = frame(snapshot, {'A': 0}, 1000)[0]
        second = frame(snapshot, {'A': 0}, 1000.2)[0]
        self.assertNotEqual(first, second)
        self.assertEqual(first[0], 0)
        self.assertEqual(second[0], 0)


if __name__ == '__main__':
    unittest.main()
