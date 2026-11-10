"""Data and page selection for a single motion-controlled OLED owner."""
from datetime import datetime, timezone
import json
import random
import time
from urllib.request import urlopen

from project_paths import DATA_DIR


def fetch_nearest(sf_only=False):
    from wifi_location import locate
    from nearest_bart import distance_km, SF_STATIONS
    from bart_routes import route
    lat, lon, accuracy = locate()
    stations = json.loads((DATA_DIR / "stations.json").read_text())["stations"]
    if sf_only:
        stations = [s for s in stations if s["id"] in SF_STATIONS]
    station = min(stations, key=lambda s: distance_km(lat, lon, s))
    result = {"station": station, "accuracy": accuracy, "drive": None, "route_error": None}
    try:
        result["drive"] = route(lat, lon, station, "DRIVE")
    except (OSError, RuntimeError, ValueError) as error:
        result["route_error"] = str(error)
    return result


class ArrivalCache:
    def __init__(self, map_url="http://127.0.0.1:8765"):
        self.fallback = None
        self.map_url = map_url.rstrip("/")

    def fetch(self):
        try:
            with urlopen(self.map_url + "/api/stations", timeout=2) as response:
                snapshot = json.load(response)
            if snapshot.get("mode") != "live":
                raise ValueError("Map is in demo mode")
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(snapshot["updated_at"])).total_seconds()
            if not -30 <= age <= 45:
                raise ValueError("Map cache is stale")
            return snapshot
        except (OSError, ValueError, KeyError, TypeError):
            # Standalone operation: same official source/parser as the map.
            from map_server import MapData
            if self.fallback is None:
                self.fallback = MapData()
            self.fallback.refresh()
            return self.fallback.snapshot()


class PageSequence:
    """Nearest page for ten visible seconds, then non-repeating random stations."""
    def __init__(self, hold=10, station_seconds=10):
        self.hold = hold
        self.station_seconds = station_seconds
        self.wake()

    def wake(self):
        self.nearest_since = None
        self.next_station_at = float("-inf")
        self.station_id = None

    def page(self, now, nearest_ready, stations):
        if self.nearest_since is None:
            if not nearest_ready:
                return "loading", None
            self.nearest_since = now
        if now - self.nearest_since < self.hold:
            return "nearest", None
        if not stations:
            return "unavailable", None
        if now >= self.next_station_at or self.station_id not in {s["station_id"] for s in stations}:
            choices = [s for s in stations if s["station_id"] != self.station_id] or stations
            self.station_id = random.choice(choices)["station_id"]
            self.next_station_at = now + self.station_seconds
        return "station", next(s for s in stations if s["station_id"] == self.station_id)


def usable_stations(snapshot, now=None):
    if not snapshot or snapshot.get("error"):
        return []
    try:
        age = (time.time() if now is None else now) - datetime.fromisoformat(snapshot["updated_at"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return []
    if not -30 <= age <= 45:
        return []
    # Prefer stations with useful predictions; show unavailable status if none exist.
    return [s for s in snapshot["stations"] if s.get("status") == "predicted"]


def nearest_lines(info, error=None):
    if info is None:
        return ["NEAREST STATION", "Location unavailable", "Retrying on motion"]
    import textwrap
    from bart_routes import summary
    lines = ["NEAREST STATION"] + textwrap.wrap(info["station"]["name"], 24)[:2]
    if info.get("drive") is not None:
        lines += [summary("Drive", info["drive"]), "Google Maps"]
    else:
        lines += ["Drive unavailable"]
    lines += [f"Location +/-{info['accuracy']:.0f}m"]
    return lines


def station_lines(station):
    import textwrap
    lines = textwrap.wrap(station["name"], 24)[:2]
    lines += [(station.get("line") or "Unknown") + " LINE"]
    lines += textwrap.wrap("To " + (station.get("destination") or "direction unavailable"), 24)[:2]
    minutes = station.get("minutes")
    lines += ["Due now" if minutes is not None and minutes < 1 else
              f"Next: {minutes:.1f} min" if minutes is not None else "No prediction"]
    return lines
