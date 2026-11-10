#!/usr/bin/env python3
"""Poll official BART arrivals and simulate station LED colors; no GPIO access."""
import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from functools import lru_cache
import math
from pathlib import Path
import sys
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from google.protobuf.message import DecodeError
from google.transit import gtfs_realtime_pb2 as pb
from project_paths import ROOT, DATA_DIR

FEED_URL = "https://api.bart.gov/gtfsrt/tripupdate.aspx"


@dataclass(frozen=True)
class StationState:
    station_id: str
    name: str
    led_index: int | None
    minutes: float | None
    color: str
    status: str
    line: str | None = None
    line_color: str | None = None
    destination: str | None = None
    pulse: str = "off"


@dataclass(frozen=True)
class Prediction:
    time: float
    line: str | None = None
    line_color: str | None = None
    destination: str | None = None


@lru_cache(maxsize=1)
def trip_metadata():
    return json.loads((DATA_DIR / "trip_metadata.json").read_text())


def pulse_for(minutes):
    if minutes is None:
        return "off"
    return "fast" if minutes < 5 else "slow" if minutes <= 10 else "steady"


def arrival_color(minutes):
    if minutes is None:
        return "off"
    if not math.isfinite(minutes) or minutes < 0:
        raise ValueError("Arrival minutes must be nonnegative and finite")
    return "red" if minutes < 5 else "yellow" if minutes <= 10 else "green"


class ArrivalSource(Protocol):
    def fetch(self) -> bytes: ...


class BartRealtimeSource:
    def fetch(self):
        request = Request(FEED_URL, headers={"User-Agent": "BartWallMap/1.0"})
        try:
            with urlopen(request, timeout=15) as response:
                return response.read()
        except HTTPError as error:
            code = error.code
            error.close()
            raise RuntimeError(f"BART HTTP {code}") from None
        except (URLError, TimeoutError, OSError):
            raise RuntimeError("BART feed unavailable; check internet access") from None


class DemoSource:
    """Offline fixture: cycle stations through red/yellow/green/unavailable."""
    def __init__(self, stations):
        self.stations = stations

    def fetch(self):
        now = int(time.time())
        feed = pb.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        feed.header.timestamp = now
        for index, station in enumerate(self.stations):
            minutes = (3, 7, 12, None)[index % 4]
            if minutes is None:
                continue
            entity = feed.entity.add(id=f"demo-{index}")
            entity.trip_update.trip.trip_id = f"demo-{index}"
            entity.trip_update.trip.route_id = ("1", "3", "5", "7", "11")[index % 5]
            stop = entity.trip_update.stop_time_update.add(stop_id=station["id"])
            stop.arrival.time = now + minutes * 60
        return feed.SerializeToString()


def parse_predictions(raw, stop_mapping, now, max_age=120, metadata=None):
    """Return earliest absolute event per station plus unknown stop IDs."""
    feed = pb.FeedMessage()
    try:
        feed.ParseFromString(raw)
    except DecodeError:
        raise ValueError("Invalid BART GTFS-Realtime payload") from None
    if not feed.IsInitialized():
        raise ValueError("Incomplete BART feed")
    if feed.header.incrementality != pb.FeedHeader.FULL_DATASET:
        raise ValueError("Differential feeds need merging; snapshot not accepted")
    stamp = feed.header.timestamp
    if not stamp or now - stamp > max_age or stamp - now > 30:
        raise ValueError("BART feed timestamp is stale, missing, or in the future")
    predictions = {}
    unknown = set()
    metadata = trip_metadata() if metadata is None else metadata
    for entity in feed.entity:
        if entity.is_deleted or not entity.HasField("trip_update"):
            continue
        trip = entity.trip_update
        if trip.trip.schedule_relationship in (pb.TripDescriptor.CANCELED, pb.TripDescriptor.DELETED):
            continue
        if trip.HasField("timestamp") and now - trip.timestamp > max_age:
            continue
        route_id, headsign = metadata["trips"].get(trip.trip.trip_id, [None, None])
        route_id = trip.trip.route_id or route_id
        route = metadata["routes"].get(route_id, {})
        line = route.get("line")
        line_color = route.get("color")
        destination = headsign or route.get("destination")
        for stop in trip.stop_time_update:
            if stop.schedule_relationship in (pb.TripUpdate.StopTimeUpdate.SKIPPED,
                                               pb.TripUpdate.StopTimeUpdate.NO_DATA):
                continue
            station_id = stop_mapping.get(stop.stop_id)
            if station_id is None:
                unknown.add(stop.stop_id)
                continue
            arrival = stop.arrival.time if stop.arrival.HasField("time") else None
            departure = stop.departure.time if stop.departure.HasField("time") else None
            # A train already at the platform with a future departure is due now.
            if arrival is not None:
                event = arrival if arrival >= now else now if departure is not None and departure >= now else None
            else:
                event = departure  # Departure estimate is a proxy when arrival is absent.
            if event is not None and event >= now:
                previous = predictions.get(station_id)
                if previous is None or event < previous.time:
                    predictions[station_id] = Prediction(event, line, line_color, destination)
    return predictions, unknown


def build_states(stations, mapping, predictions, now, failed=False):
    states = []
    for station in stations:
        prediction = predictions.get(station["id"]) if not failed else None
        minutes = max(0, (prediction.time - now) / 60) if prediction is not None else None
        status = "feed_error" if failed else "predicted" if minutes is not None else "unavailable"
        states.append(StationState(station["id"], station["name"], mapping.get(station["id"]),
                                   minutes, prediction.line.lower() if prediction and prediction.line else "unknown" if prediction else "off", status,
                                   prediction.line if prediction else None,
                                   prediction.line_color if prediction else None,
                                   prediction.destination if prediction else None, pulse_for(minutes)))
    return states


def load_led_map(path, stations):
    if path is None:
        return {}
    mapping = json.loads(path.read_text())
    if not isinstance(mapping, dict):
        raise ValueError("LED mapping must be a station-ID-to-index object")
    known = {station["id"] for station in stations}
    used = set()
    for station_id, index in mapping.items():
        if station_id not in known:
            raise ValueError(f"Unknown station in LED map: {station_id}")
        if index is None:
            continue
        if type(index) is not int or not 0 <= index < 50 or index in used:
            raise ValueError("LED indices must be unique integers from 0 to 49, or null")
        used.add(index)
    return mapping


def load_layout(path, stations):
    """Select plywood stations; unresolved names stay documented, not guessed."""
    layout = json.loads(path.read_text())
    if not isinstance(layout, dict) or not isinstance(layout.get("stations"), list):
        raise ValueError("Layout must contain a stations list")
    known = {station["id"]: station for station in stations}
    selected, mapping, used = [], {}, set()
    for hole in layout["stations"]:
        if not isinstance(hole, dict):
            raise ValueError("Each layout entry must be an object")
        station_id = hole.get("station_id")
        if station_id is None:
            print(f"Unresolved plywood station: {hole.get('label', 'unnamed')}; excluded until confirmed", file=sys.stderr)
            continue
        if station_id not in known or station_id in mapping:
            raise ValueError(f"Unknown or duplicate layout station: {station_id}")
        index = hole.get("led_index")
        if index is not None:
            if type(index) is not int or not 0 <= index < 50 or index in used:
                raise ValueError("Layout LED indices must be unique integers 0–49, or null")
            used.add(index)
        mapping[station_id] = index
        selected.append(known[station_id])
    if not selected:
        raise ValueError("Layout contains no confirmed stations")
    return selected, mapping


class LedOutput(Protocol):
    def render(self, states: list[StationState]) -> None: ...


class ConsoleLedOutput:
    def render(self, states):
        print(json.dumps({"updated_at": datetime.now(timezone.utc).isoformat(),
                          "output": "simulation_only", "stations": [asdict(s) for s in states]}), flush=True)


class HardwareLedOutputStub:
    """Future adapter: convert states to RGB and write mapped pixels once per frame."""
    def render(self, states):
        # Implement only after physical station order and signaling are verified.
        # Clear unmapped/unavailable pixels. Never assume list order is wire order.
        raise NotImplementedError("Physical LED output has not been connected")


def poll_once(source: ArrivalSource, output: LedOutput, stations, stops, mapping, max_age):
    try:
        raw = source.fetch()
        now = time.time()
        predictions, unknown = parse_predictions(raw, stops, now, max_age)
        if unknown:
            print(f"Warning: {len(unknown)} unknown stop IDs; refresh data/stop_mapping.json", file=sys.stderr)
        states = build_states(stations, mapping, predictions, now)
        succeeded = True
    except (RuntimeError, ValueError, OSError) as error:
        print(f"Arrival update failed: {error}", file=sys.stderr)
        # Fail closed: do not keep showing last cycle's red/yellow/green as live.
        states = build_states(stations, mapping, {}, time.time(), failed=True)
        succeeded = False
    output.render(states)
    return succeeded


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Use a positive finite number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Synthetic arrivals; no network")
    parser.add_argument("--once", action="store_true", help="Emit one snapshot and exit")
    parser.add_argument("--interval", type=positive, default=15, help="Seconds between fetches (default 15, minimum 5)")
    parser.add_argument("--max-age", type=positive, default=120, help="Maximum feed age in seconds")
    parser.add_argument("--led-map", type=Path, help="Optional station-to-pixel map; no hardware is driven")
    parser.add_argument("--layout", type=Path, help="Select plywood stations and their optional LED indices")
    args = parser.parse_args()
    if args.interval < 5:
        parser.error("--interval must be at least 5 seconds")
    if args.layout and args.led_map:
        parser.error("Use --layout or --led-map, not both")
    try:
        stations = json.loads((DATA_DIR / "stations.json").read_text())["stations"]
        stops = json.loads((DATA_DIR / "stop_mapping.json").read_text())["stop_to_station"]
        mapping = load_led_map(args.led_map, stations)
        if args.layout:
            stations, mapping = load_layout(args.layout, stations)
        source = DemoSource(stations) if args.demo else BartRealtimeSource()
        output = ConsoleLedOutput()
        print("DEMO: synthetic arrivals" if args.demo else "LIVE: official BART GTFS-Realtime", file=sys.stderr)
        while True:
            started = time.monotonic()
            success = poll_once(source, output, stations, stops, mapping, args.max_age)
            if args.once:
                return 0 if success else 1
            time.sleep(max(0, args.interval - (time.monotonic() - started)))
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
