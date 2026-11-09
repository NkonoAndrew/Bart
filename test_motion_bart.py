import types
import unittest
from unittest.mock import MagicMock, PropertyMock, patch
import motion_bart


class MotionTests(unittest.TestCase):
    def test_wake_sleep_and_cached_wake(self):
        sensor = MagicMock()
        type(sensor).value = PropertyMock(side_effect=[False, True, False, False, True])
        board = types.SimpleNamespace(D17=17, I2C=MagicMock())
        digitalio = types.SimpleNamespace(DigitalInOut=MagicMock(return_value=sensor),
                                         Pull=types.SimpleNamespace(DOWN=0))
        display = MagicMock()
        child = MagicMock()
        child.poll.return_value = 0
        child.returncode = 0
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 6:  # warm-up followed by five polling iterations
                raise KeyboardInterrupt

        with patch.dict("sys.modules", {"board": board, "digitalio": digitalio}), \
             patch("sys.argv", ["motion_bart.py"]), \
             patch("oled_display.OLED", return_value=display), \
             patch("motion_bart.message"), \
             patch("motion_bart.time.sleep", side_effect=sleep), \
             patch("motion_bart.time.monotonic", side_effect=[0, 1, 2, 40, 41]), \
             patch("motion_bart.subprocess.Popen", return_value=child) as fetch:
            self.assertEqual(motion_bart.main(), 0)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(display.poweron.call_count, 2)
        self.assertEqual(display.poweroff.call_count, 3)  # startup, idle, shutdown
        sensor.deinit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
