#!/usr/bin/env python3
"""Motion wakes nearest-station information, then random live station arrivals."""
import argparse
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys
import time

from oled_dashboard import (ArrivalCache, PageSequence, fetch_nearest, nearest_lines,
                            station_lines, usable_stations)


def positive(value):
    number = float(value)
    if not 0 < number < float('inf'):
        raise argparse.ArgumentTypeError('Use a positive, finite number')
    return number


def render(display, lines):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('1', (128, 64))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=9)
    for index, line in enumerate(lines[:6]):
        # Trim by measured width so long names never write off-screen.
        while line and draw.textlength(line, font=font) > 124:
            line = line[:-1]
        draw.text((2, index * 10), line, font=font, fill=1)
    display.image(image)
    display.show()
    print('OLED: ' + ' | '.join(lines), flush=True)


def publish_motion(path, visible):
    if path is None:
        return
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps({'visible': visible, 'updated_at': time.time()}))
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sensor-only', action='store_true')
    parser.add_argument('--idle-seconds', type=positive, default=30)
    parser.add_argument('--refresh-seconds', type=positive, default=300,
                        help='Cache location/driving estimate for this many seconds')
    parser.add_argument('--warmup-seconds', type=positive, default=60)
    parser.add_argument('--station-seconds', type=positive, default=10,
                        help='Seconds per random station after initial 10-second nearest page')
    parser.add_argument('--sf-only', action='store_true', help='Restrict nearest-location search to SF')
    parser.add_argument('--map-url', default='http://127.0.0.1:8765', help='Shared live-map service URL')
    parser.add_argument('--state-file', type=Path, help='Share awake/sleep status with station LEDs')
    args = parser.parse_args()
    display = bus = sensor = executor = None
    nearest_future = arrivals_future = None
    try:
        publish_motion(args.state_file, False)
        import board
        import digitalio
        sensor = digitalio.DigitalInOut(board.D17)
        sensor.switch_to_input(pull=digitalio.Pull.DOWN)
        if not args.sensor_only:
            from oled_display import OLED
            bus = board.I2C()
            display = OLED(128, 64, bus, addr=0x3C)
            display.poweroff()
            executor = ThreadPoolExecutor(max_workers=2)
            cache = ArrivalCache(args.map_url)
            nearest_future = executor.submit(fetch_nearest, args.sf_only)
            arrivals_future = executor.submit(cache.fetch)
        print(f'PIR on GPIO17 / physical pin 11. Warming up for {args.warmup_seconds:g}s.', flush=True)
        time.sleep(args.warmup_seconds)
        print('Ready. Move in front of the PIR. Ctrl+C to stop.', flush=True)
        visible = previous = False
        last_motion = next_nearest = next_arrivals = float('-inf')
        nearest = snapshot = None
        nearest_ready = False
        last_frame = None
        next_heartbeat = float('-inf')
        sequence = PageSequence(station_seconds=args.station_seconds)
        while True:
            now = time.monotonic()
            active = sensor.value
            if active:
                last_motion = now
            if active != previous:
                print('Motion detected' if active else 'PIR output low', flush=True)
                previous = active
            if args.sensor_only:
                time.sleep(0.1)
                continue
            if nearest_future is not None and nearest_future.done():
                try:
                    nearest = nearest_future.result()
                    next_nearest = now + args.refresh_seconds
                except Exception as error:
                    print(f'Nearest location update failed: {error}', file=sys.stderr)
                    nearest = None  # Do not present an old location as a fresh lookup.
                    next_nearest = now + 60
                nearest_ready = True
                nearest_future = None
            if arrivals_future is not None and arrivals_future.done():
                try:
                    snapshot = arrivals_future.result()
                except Exception as error:
                    print(f'Arrival update failed: {error}', file=sys.stderr)
                    snapshot = None
                next_arrivals = now + 15
                arrivals_future = None
            if active and not visible:
                display.poweron()
                visible = True
                sequence.wake()
                last_frame = None
            if visible and now - last_motion >= args.idle_seconds:
                display.poweroff()
                visible = False
                last_frame = None
                print('OLED sleeping', flush=True)
            if visible:
                if now >= next_nearest and nearest_future is None:
                    nearest_future = executor.submit(fetch_nearest, args.sf_only)
                if now >= next_arrivals and arrivals_future is None:
                    arrivals_future = executor.submit(cache.fetch)
                page, station = sequence.page(now, nearest_ready, usable_stations(snapshot))
                if page == 'loading':
                    lines = ['NEAREST STATION', 'Finding location...']
                elif page == 'nearest':
                    lines = nearest_lines(nearest)
                elif page == 'station':
                    lines = station_lines(station)
                else:
                    lines = ['BART ARRIVALS', 'No fresh predictions', 'Retrying...']
                frame = tuple(lines)
                if frame != last_frame:
                    render(display, lines)
                    last_frame = frame
            if now >= next_heartbeat:
                publish_motion(args.state_file, visible)
                next_heartbeat = now + 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        print('\nStopped.')
        return 0
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        print(f'Motion display error: {error}', file=sys.stderr)
        return 1
    finally:
        publish_motion(args.state_file, False)
        if executor is not None:
            executor.shutdown(wait=False, cancel_futures=True)
        if display is not None:
            try:
                display.poweroff()
            except OSError:
                pass
        if sensor is not None:
            sensor.deinit()
        if bus is not None:
            bus.deinit()
    return 0


if __name__ == '__main__':
    sys.exit(main())
