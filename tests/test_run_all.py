import io
import json
from datetime import datetime, timezone
import signal
import subprocess
import types
import unittest
from unittest.mock import MagicMock, patch

import run_all
from oled_dashboard import ArrivalCache


class LauncherTests(unittest.TestCase):
    def args(self, **changes):
        options = dict(port=8769, host='127.0.0.1', demo=False, map_only=False,
                       idle_seconds=30, station_seconds=10, led_test=False, leds=False, preview_led_order=False)
        options.update(changes)
        return types.SimpleNamespace(**options)

    def test_full_start_and_interrupt_stops_both_owned_components(self):
        map_process, motion_process = MagicMock(), MagicMock()
        for child in (map_process, motion_process):
            child.poll.return_value = None
        with patch('run_all.subprocess.Popen', side_effect=[map_process, motion_process]) as spawn, \
             patch('run_all.wait_for_map'), \
             patch('run_all.time.sleep', side_effect=KeyboardInterrupt):
            self.assertEqual(run_all.supervise(self.args()), 0)
        commands = [call.args[0] for call in spawn.call_args_list]
        self.assertIn('8769', commands[0])
        self.assertIn('--map-url', commands[1])
        self.assertIn('http://127.0.0.1:8769', commands[1])
        for child in (map_process, motion_process):
            child.send_signal.assert_called_once_with(signal.SIGINT)

    def test_demo_never_starts_hardware_dashboard(self):
        child = MagicMock()
        child.poll.return_value = None
        with patch('run_all.subprocess.Popen', return_value=child) as spawn, \
             patch('run_all.wait_for_map'), \
             patch('run_all.time.sleep', side_effect=KeyboardInterrupt):
            self.assertEqual(run_all.supervise(self.args(demo=True)), 0)
        self.assertEqual(spawn.call_count, 1)
        self.assertIn('--demo', spawn.call_args.args[0])

    def test_led_test_starts_and_stops_with_map(self):
        map_process, led_process = MagicMock(), MagicMock()
        for process in (map_process, led_process):
            process.poll.return_value = None
        with patch('run_all.subprocess.Popen', side_effect=[map_process, led_process]) as spawn, \
             patch('run_all.wait_for_map'), \
             patch('run_all.time.sleep', side_effect=KeyboardInterrupt):
            self.assertEqual(run_all.supervise(self.args(map_only=True, led_test=True)), 0)
        self.assertIn('--hold-green', spawn.call_args_list[1].args[0])
        led_process.send_signal.assert_called_once_with(signal.SIGINT)

    def test_startup_failure_stops_started_map(self):
        child = MagicMock()
        child.poll.return_value = None
        with patch('run_all.subprocess.Popen', return_value=child), \
             patch('run_all.wait_for_map', side_effect=RuntimeError('not ready')):
            with self.assertRaisesRegex(RuntimeError, 'not ready'):
                run_all.supervise(self.args())
        child.send_signal.assert_called_once_with(signal.SIGINT)

    def test_station_leds_share_map_and_motion_state(self):
        children = [MagicMock() for _ in range(3)]
        for child in children:
            child.poll.return_value = None
        with patch('run_all.subprocess.Popen', side_effect=children) as spawn, \
             patch('run_all.wait_for_map'), \
             patch('run_all.time.sleep', side_effect=KeyboardInterrupt):
            self.assertEqual(run_all.supervise(self.args(leds=True, preview_led_order=True)), 0)
        motion = spawn.call_args_list[1].args[0]
        leds = spawn.call_args_list[2].args[0]
        self.assertIn('--state-file', motion)
        self.assertIn('--motion-state', leds)
        self.assertIn('--preview-led-order', leds)
        self.assertIn('http://127.0.0.1:8769', leds)

    def test_shutdown_escalates_only_after_child_timeout(self):
        child = MagicMock()
        child.poll.return_value = None
        child.wait.side_effect = [subprocess.TimeoutExpired('motion', 8), 0]
        run_all.stop_children([('motion', child)])
        child.terminate.assert_called_once()
        child.kill.assert_not_called()

    def test_duplicate_standalone_process_is_not_stopped(self):
        with patch('sys.argv', ['run_all.py', '--demo']), \
             patch('run_all.preflight'), \
             patch('run_all.fcntl.flock'), \
             patch('run_all.running_components', return_value=[(123, 'motion_bart.py')]), \
             patch('run_all.supervise') as start:
            self.assertEqual(run_all.main(), 1)
        start.assert_not_called()

    def test_missing_dependency_has_install_instructions(self):
        with patch('run_all.importlib.util.find_spec', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'requirements.txt'):
                run_all.preflight(map_only=True)

    def test_configured_map_port_is_used_by_arrival_cache(self):
        snapshot = {'mode': 'live', 'updated_at': datetime.now(timezone.utc).isoformat(),
                    'error': None, 'stations': []}
        response = io.BytesIO(json.dumps(snapshot).encode())
        with patch('oled_dashboard.urlopen', return_value=response) as get:
            self.assertEqual(ArrivalCache('http://127.0.0.1:8769').fetch(), snapshot)
        get.assert_called_once_with('http://127.0.0.1:8769/api/stations', timeout=2)


if __name__ == '__main__':
    unittest.main()
