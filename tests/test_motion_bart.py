from concurrent.futures import Future
from datetime import datetime, timezone
import types
import unittest
from unittest.mock import MagicMock, PropertyMock, patch
import motion_bart
from oled_dashboard import PageSequence, nearest_lines, station_lines, usable_stations


class MotionTests(unittest.TestCase):
    def test_nearest_ten_seconds_then_random_without_repeats_and_reset(self):
        sequence = PageSequence()
        stations = [{'station_id': 'A'}, {'station_id': 'B'}]
        self.assertEqual(sequence.page(0, False, stations), ('loading', None))
        self.assertEqual(sequence.page(5, True, stations), ('nearest', None))
        self.assertEqual(sequence.page(14.99, True, stations), ('nearest', None))
        page, first = sequence.page(15, True, stations)
        self.assertEqual(page, 'station')
        self.assertEqual(sequence.page(24, True, stations)[1], first)
        self.assertNotEqual(sequence.page(25, True, stations)[1], first)
        sequence.wake()
        self.assertEqual(sequence.page(40, True, stations), ('nearest', None))

    def test_no_fresh_predictions_are_not_displayed_as_live(self):
        row = {'station_id': 'A', 'status': 'predicted'}
        snapshot = {'error': None, 'updated_at': datetime.fromtimestamp(1000, timezone.utc).isoformat(), 'stations': [row]}
        self.assertEqual(usable_stations(snapshot, 1020), [row])
        self.assertEqual(usable_stations(snapshot, 1046), [])
        snapshot['error'] = 'offline'
        self.assertEqual(usable_stations(snapshot, 1020), [])

    def test_station_page_has_line_destination_and_minutes(self):
        lines = station_lines({'name': 'West Oakland', 'line': 'Blue', 'destination': 'Dublin/Pleasanton', 'minutes': 3.5})
        self.assertIn('Blue LINE', lines)
        self.assertIn('To Dublin/Pleasanton', lines)
        self.assertIn('Next: 3.5 min', lines)

    def test_wake_sleep_and_cached_wake(self):
        sensor = MagicMock()
        type(sensor).value = PropertyMock(side_effect=[False, True, False, False, True])
        board = types.SimpleNamespace(D17=17, I2C=MagicMock())
        digitalio = types.SimpleNamespace(DigitalInOut=MagicMock(return_value=sensor), Pull=types.SimpleNamespace(DOWN=0))
        display = MagicMock()
        nearest = Future()
        nearest.set_result({'station': {'name': 'Antioch'}, 'accuracy': 24, 'drive': {'minutes': 33, 'miles': 23.1}})
        arrivals = Future()
        arrivals.set_result(None)
        executor = MagicMock()
        executor.submit.side_effect = [nearest, arrivals, arrivals]
        sleeps = []
        def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 6:
                raise KeyboardInterrupt
        with patch.dict('sys.modules', {'board': board, 'digitalio': digitalio}), \
             patch('sys.argv', ['motion_bart.py']), \
             patch('oled_display.OLED', return_value=display), \
             patch('motion_bart.render') as render, \
             patch('motion_bart.ThreadPoolExecutor', return_value=executor), \
             patch('motion_bart.time.sleep', side_effect=sleep), \
             patch('motion_bart.time.monotonic', side_effect=[0, 1, 2, 40, 41]):
            self.assertEqual(motion_bart.main(), 0)
        self.assertEqual(display.poweron.call_count, 2)
        self.assertEqual(display.poweroff.call_count, 3)
        self.assertEqual(render.call_count, 2)
        self.assertIn('Antioch', render.call_args.args[1])
        sensor.deinit.assert_called_once()


if __name__ == '__main__':
    unittest.main()
