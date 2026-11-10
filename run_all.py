#!/usr/bin/env python3
"""Launch the BART map and PIR/OLED dashboard together; Ctrl+C stops both."""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

from project_paths import ROOT, DATA_DIR, CONFIG_DIR


def preflight(map_only, led_test=False):
    required = [DATA_DIR / name for name in ('stations.json', 'stop_mapping.json', 'trip_metadata.json')]
    required += [CONFIG_DIR / 'plywood_layout.json', ROOT / 'map_view' / 'index.html']
    for path in required:
        if not path.is_file():
            raise RuntimeError(f'Missing project file: {path.relative_to(ROOT)}')
    modules = ['google.transit.gtfs_realtime_pb2']
    if not map_only:
        modules += ['board', 'digitalio', 'gpiod', 'PIL', 'adafruit_ssd1306']
    if led_test:
        modules += ['board', 'neopixel_spi']
    for name in modules:
        try:
            available = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            available = False
        if not available:
            raise RuntimeError('Dependencies missing. Run: .venv/bin/python -m pip install -r requirements.txt')
    if led_test and not os.access('/dev/spidev0.0', os.R_OK | os.W_OK):
        raise RuntimeError('No SPI access for LED test. Check /dev/spidev0.0; see docs/setup.md.')
    if not map_only:
        if not Path('/dev/i2c-1').exists():
            raise RuntimeError('I2C bus 1 is missing. See docs/setup.md, or use --map-only.')
        if not os.access('/dev/i2c-1', os.R_OK | os.W_OK):
            raise RuntimeError('No I2C access. Check your i2c group and log in again; see docs/setup.md.')
        key_file = ROOT / '.google-geolocation-key'
        if not os.environ.get('GOOGLE_GEOLOCATION_API_KEY', '').strip() and not (key_file.is_file() and key_file.stat().st_size):
            raise RuntimeError('Google API key missing; see docs/setup.md, or use --map-only.')


def running_components():
    """Find standalone copies from this checkout, without touching unrelated apps."""
    found = []
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            args = (entry / 'cmdline').read_bytes().split(b'\0')
            if not args or 'python' not in Path(os.fsdecode(args[0])).name:
                continue
            cwd = (entry / 'cwd').resolve()
            for arg in args[1:]:
                token = os.fsdecode(arg)
                if Path(token).name not in {'map_server.py', 'motion_bart.py', 'led_test.py', 'station_leds.py'}:
                    continue
                script = Path(token)
                if not script.is_absolute():
                    script = cwd / script
                if script.resolve().parent == ROOT:
                    found.append((int(entry.name), script.name))
                    break
        except (OSError, RuntimeError):
            continue
    return found


def wait_for_map(process, url, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError('Map server exited during startup; see its error above.')
        try:
            with urlopen(url + '/api/stations', timeout=1) as response:
                data = json.load(response)
            if data.get('mode') in {'live', 'demo'} and data.get('stations'):
                return
        except (OSError, URLError, ValueError):
            pass
        time.sleep(0.2)
    raise RuntimeError('Map server did not become ready within 20 seconds.')


def stop_children(children):
    # Reverse order releases OLED/GPIO before stopping the shared arrival cache.
    for name, child in reversed(children):
        if child.poll() is not None:
            continue
        print(f'Stopping {name}…', flush=True)
        try:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=3)
        except ProcessLookupError:
            pass


def supervise(args):
    children = []
    url = f'http://127.0.0.1:{args.port}'
    try:
        map_command = [sys.executable, '-u', str(ROOT / 'map_server.py'), '--host', args.host, '--port', str(args.port)]
        if args.demo:
            map_command.append('--demo')
        child = subprocess.Popen(map_command, cwd=ROOT, start_new_session=True)
        children.append(('map', child))
        wait_for_map(child, url)
        print(f'Open the BART map: {url}', flush=True)
        if not (args.map_only or args.demo):
            command = [sys.executable, '-u', str(ROOT / 'motion_bart.py'), '--map-url', url,
                       '--idle-seconds', str(args.idle_seconds), '--station-seconds', str(args.station_seconds)]
            if args.leds:
                command += ['--state-file', str(ROOT / '.runtime' / 'motion.json')]
            child = subprocess.Popen(command, cwd=ROOT, start_new_session=True)
            children.append(('motion/OLED', child))
            print('PIR warm-up: 60 seconds. Then move in front of the sensor.', flush=True)
        if args.leds:
            command = [sys.executable, '-u', str(ROOT / 'station_leds.py'), '--map-url', url]
            if args.preview_led_order:
                command.append('--preview-led-order')
            if not args.map_only:
                command += ['--motion-state', str(ROOT / '.runtime' / 'motion.json')]
            child = subprocess.Popen(command, cwd=ROOT, start_new_session=True)
            children.append(('station LEDs', child))
        if args.led_test:
            child = subprocess.Popen([sys.executable, '-u', str(ROOT / 'led_test.py'), '--hold-green'],
                                     cwd=ROOT, start_new_session=True)
            children.append(('LED wiring test', child))
            print('LED wiring test enabled: steady green at 5%; no station mapping.', flush=True)
        print('Running. Ctrl+C stops all components started by this launcher.', flush=True)
        while True:
            for name, child in children:
                if child.poll() is not None:
                    raise RuntimeError(f'{name} stopped (exit {child.returncode}); shutting down the remaining components.')
            time.sleep(0.3)
    except KeyboardInterrupt:
        return 0
    finally:
        stop_children(children)


def positive(value):
    number = float(value)
    if not 0 < number < float('inf'):
        raise argparse.ArgumentTypeError('Use a positive finite number')
    return number


def request_shutdown(*_):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map-only', action='store_true', help='Live browser map without OLED/PIR or Google APIs')
    parser.add_argument('--demo', action='store_true', help='Synthetic browser map only; no GPIO or BART/Google calls')
    parser.add_argument('--led-test', action='store_true', help='Keep all 50 LEDs green at 5 percent until shutdown; wiring test only')
    parser.add_argument('--leds', action='store_true', help='Render live station line colors and pulse speeds on LEDs')
    parser.add_argument('--preview-led-order', action='store_true', help='Use list order for the first 23 LEDs; physical station placement is unverified')
    parser.add_argument('--check', action='store_true', help='Check prerequisites without starting components')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--host', choices=('127.0.0.1', '0.0.0.0'), default='127.0.0.1')
    parser.add_argument('--idle-seconds', type=positive, default=30)
    parser.add_argument('--station-seconds', type=positive, default=10)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('--port must be between 1 and 65535')
    if args.demo and (args.led_test or args.leds):
        parser.error('--demo does not drive hardware; omit --demo to use --led-test')
    if args.led_test and args.leds:
        parser.error('Use --leds or --led-test, not both')
    if args.preview_led_order and not args.leds:
        parser.error('--preview-led-order requires --leds')
    try:
        preflight(args.map_only or args.demo, args.led_test or args.leds)
        if args.leds:
            from station_leds import pixel_mapping
            pixel_mapping(args.preview_led_order)
        if args.check:
            print('Prerequisites OK.')
            return 0
        runtime = ROOT / '.runtime'
        runtime.mkdir(exist_ok=True)
        with (runtime / 'launcher.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('The project launcher is already running.') from None
            running = running_components()
            if running:
                details = ', '.join(f'{name} (PID {pid})' for pid, name in running)
                raise RuntimeError(f'Already running: {details}. Stop those standalone processes with Ctrl+C before using this launcher.')
            previous = signal.signal(signal.SIGTERM, request_shutdown)
            try:
                return supervise(args)
            finally:
                signal.signal(signal.SIGTERM, previous)
    except (RuntimeError, OSError) as error:
        print(f'Startup error: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == '__main__':
    sys.exit(main())
