#!/usr/bin/env python3
"""Find a nearby BART station and display walking/driving route summaries."""
import argparse
import json
import math
from pathlib import Path
import sys
import textwrap
from urllib.parse import urlencode
from project_paths import ROOT, DATA_DIR

SF_STATIONS = {"EMBR", "MONT", "POWL", "CIVC", "16TH", "24TH", "GLEN", "BALB"}


def distance_km(lat, lon, station):
    a, b = math.radians(lat), math.radians(station["latitude"])
    dlat = b - a
    dlon = math.radians(station["longitude"] - lon)
    h = math.sin(dlat / 2)**2 + math.cos(a) * math.cos(b) * math.sin(dlon / 2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def show_station(station, km, address, accuracy=None, routes=None):
    import board
    from oled_display import OLED
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=10)
    lines = ["BART (Wi-Fi approx)" if accuracy is not None else "Nearest BART"]
    lines += textwrap.wrap(station["name"], width=21)[:2]
    lines += [f"{km / 1.609344:.2f} mi straight-line",
              f"Loc radius {accuracy:.0f}m" if accuracy is not None else station["id"]]
    if routes is not None:
        from bart_routes import summary
        font = ImageFont.load_default(size=9)
        lines = textwrap.wrap(station["name"], width=24)[:2]
        lines += [summary("Walk", routes["WALK"]), summary("Drive", routes["DRIVE"]),
                  f"Wi-Fi radius {accuracy:.0f}m" if accuracy is not None else "Configured location",
                  "Google Maps"]
    with board.I2C() as bus:
        display = OLED(128, 64, bus, addr=address)
        image = Image.new("1", (128, 64))
        draw = ImageDraw.Draw(image)
        if routes is not None:
            from bart_routes import WALK_WARNING
            import time
            for index, line in enumerate(textwrap.wrap(WALK_WARNING, width=24)):
                draw.text((0, index * 10), line, font=font, fill=1)
            display.image(image)
            display.show()
            time.sleep(2)
            draw.rectangle((0, 0, 127, 63), fill=0)
        for index, line in enumerate(lines):
            draw.text((0, index * (10 if routes is not None else 12)), line, font=font, fill=1)
        display.image(image)
        display.show()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latitude", type=float)
    parser.add_argument("--longitude", type=float)
    parser.add_argument("--wifi", action="store_true", help="Locate using nearby Wi-Fi and Google Geolocation")
    parser.add_argument("--config", type=Path, default=ROOT / "location.json")
    parser.add_argument("--sf-only", action="store_true", help="Only stations within San Francisco")
    parser.add_argument("--no-display", action="store_true", help="Print results without using OLED")
    parser.add_argument("--no-routes", action="store_true", help="Skip Routes API; show straight-line distance")
    parser.add_argument("--address", type=lambda value: int(value, 0), default=0x3C,
                        choices=(0x3C, 0x3D))
    args = parser.parse_args()
    try:
        accuracy = None
        if args.wifi and (args.latitude is not None or args.longitude is not None):
            raise ValueError("Use --wifi or explicit coordinates, not both.")
        if (args.latitude is None) != (args.longitude is None):
            raise ValueError("Supply both --latitude and --longitude.")
        if args.wifi:
            from wifi_location import locate
            lat, lon, accuracy = locate()
            print(f"Wi-Fi position: {lat:.6f}, {lon:.6f}; estimated radius {accuracy:.0f} m")
        elif args.latitude is None:
            if not args.config.exists():
                raise ValueError("HUMAN ACTION: provide the Pi's latitude/longitude "
                                 "or copy config/location.example.json to location.json and edit it.")
            location = json.loads(args.config.read_text())
            if location.get("latitude") is None or location.get("longitude") is None:
                raise ValueError("HUMAN ACTION: replace null values in location.json with your latitude/longitude.")
            lat, lon = float(location["latitude"]), float(location["longitude"])
        else:
            lat, lon = args.latitude, args.longitude
        if not (math.isfinite(lat) and -90 <= lat <= 90 and
                math.isfinite(lon) and -180 <= lon <= 180):
            raise ValueError("Latitude must be -90..90 and longitude -180..180.")
        stations = json.loads((DATA_DIR / "stations.json").read_text())["stations"]
        if args.sf_only:
            stations = [s for s in stations if s["id"] in SF_STATIONS]
        stations.sort(key=lambda s: distance_km(lat, lon, s))
        station = stations[0]
        km = distance_km(lat, lon, station)
        if accuracy is not None and len(stations) > 1:
            gap = distance_km(lat, lon, stations[1]) - km
            if gap <= 2 * accuracy / 1000:
                print("Location uncertainty may change the nearest station. "
                      f"Another candidate: {stations[1]['name']}.")
        print(f"{station['name']} ({station['id']})")
        print(f"Station coordinates: {station['latitude']}, {station['longitude']}")
        print(f"Distance: {km / 1.609344:.2f} miles / {km:.2f} km straight-line; not a walking route.")
        print("Map: https://www.google.com/maps/search/?" + urlencode({
            "api": "1", "query": f"{station['latitude']},{station['longitude']}"}))
        if km > 100:
            print("WARNING: location is over 100 km from this station; verify the configured location.")
        routes = None
        if not args.no_routes:
            from bart_routes import route, summary, map_link, WALK_WARNING
            print("Station selected by straight-line distance; route distances follow (Google Maps).")
            routes = {}
            for mode, label in (("WALK", "Walk"), ("DRIVE", "Drive")):
                routes[mode] = route(lat, lon, station, mode)
                print(summary(label, routes[mode]))
                print(map_link(lat, lon, station, mode))
            print(WALK_WARNING)
        if not args.no_display:
            show_station(station, km, args.address, accuracy, routes)
            print("Sent to OLED. HUMAN CHECK: confirm the station name is visible.")
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
