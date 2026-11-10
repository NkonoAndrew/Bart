#!/usr/bin/env python3
"""Render the shared live-map colors/pulses on the WS2811 string."""
import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import re
import threading
import time
from urllib.request import urlopen

from project_paths import CONFIG_DIR


def pixel_mapping(preview=False):
    holes = json.loads((CONFIG_DIR / 'plywood_layout.json').read_text())['stations']
    mapping = {hole['station_id']: index if preview else hole['led_index'] for index, hole in enumerate(holes)}
    indices = list(mapping.values())
    if any(type(i) is not int or not 0 <= i < 50 for i in indices) or len(set(indices)) != len(indices):
        raise ValueError('Assign unique LED indices in config/plywood_layout.json or explicitly use --preview-led-order.')
    return mapping


def motion_visible(path, now):
    if path is None:
        return True
    try:
        state = json.loads(path.read_text())
        return state['visible'] is True and 0 <= now - state['updated_at'] <= 5
    except (OSError, KeyError, TypeError, ValueError):
        return False


def frame(snapshot, mapping, now, visible=True):
    pixels = [(0, 0, 0)] * 50
    if not visible or not snapshot or snapshot.get('error') or snapshot.get('mode') != 'live':
        return pixels
    try:
        age = now - datetime.fromisoformat(snapshot['updated_at']).timestamp()
    except (KeyError, TypeError, ValueError):
        return pixels
    if not -30 <= age <= 45:
        return pixels
    for station in snapshot['stations']:
        index = mapping.get(station['station_id'])
        color = station.get('line_color') or ''
        if index is None or station.get('status') != 'predicted' or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
            continue
        period = {'fast': 1.2, 'slow': 3}.get(station.get('pulse'))
        factor = 1 if period is None else 0.25 + 0.75 * (1 + math.cos(2 * math.pi * now / period)) / 2
        pixels[index] = tuple(int(int(color[i:i + 2], 16) * factor) for i in (1, 3, 5))
    return pixels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map-url', default='http://127.0.0.1:8765')
    parser.add_argument('--preview-led-order', action='store_true')
    parser.add_argument('--motion-state', type=Path)
    args = parser.parse_args()
    mapping = pixel_mapping(args.preview_led_order)
    print('LED PREVIEW: first 23 pixels use station-list order; physical station placement is not verified.'
          if args.preview_led_order else 'Using configured physical LED indices.', flush=True)
    state = {'snapshot': None}
    stop = threading.Event()

    def poll():
        while not stop.is_set():
            try:
                with urlopen(args.map_url.rstrip('/') + '/api/stations', timeout=3) as response:
                    state['snapshot'] = json.load(response)
            except (OSError, ValueError) as error:
                state['snapshot'] = None
                print(f'LED arrival update unavailable: {error}', flush=True)
            stop.wait(15)

    spi = pixels = None
    try:
        import board
        import neopixel_spi
        spi = board.SPI()
        pixels = neopixel_spi.NeoPixel_SPI(spi, 50, brightness=0.05, auto_write=False,
                                         pixel_order='RGB', frequency=3200000)
        threading.Thread(target=poll, daemon=True).start()
        print('Live station LEDs started: 400 kHz, 5% brightness; motion-controlled when dashboard is enabled.', flush=True)
        previous = None
        while True:
            now = time.time()
            colors = frame(state['snapshot'], mapping, now, motion_visible(args.motion_state, now))
            if colors != previous:
                pixels[:] = colors
                pixels.show()
                previous = colors
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        if pixels is not None:
            pixels.fill((0, 0, 0))
            pixels.show()
            print('Station LED off frame sent.', flush=True)
        if spi is not None:
            spi.deinit()


if __name__ == '__main__':
    main()
