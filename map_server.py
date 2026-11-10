#!/usr/bin/env python3
"""Local, read-only BART arrival map. Does not access LED hardware."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time

from project_paths import ROOT, DATA_DIR, CONFIG_DIR

from bart_arrivals import (BartRealtimeSource, DemoSource, build_states,
                           load_layout, parse_predictions)


class MapData:
    def __init__(self, demo=False):
        all_stations = json.loads((DATA_DIR / "stations.json").read_text())["stations"]
        self.stations, self.mapping = load_layout(CONFIG_DIR / "plywood_layout.json", all_stations)
        self.stops = json.loads((DATA_DIR / "stop_mapping.json").read_text())["stop_to_station"]
        self.source = DemoSource(self.stations) if demo else BartRealtimeSource()
        self.demo = demo
        self.lock = threading.Lock()
        self.current = self.frame({}, "Waiting for the first update", None)

    def frame(self, predictions, error, updated_at):
        now = time.time()
        states = build_states(self.stations, self.mapping, predictions, now, failed=bool(error))
        coordinates = {s["id"]: s for s in self.stations}
        rows = []
        for state in states:
            row = asdict(state)
            station = coordinates[state.station_id]
            row.update(latitude=station["latitude"], longitude=station["longitude"])
            rows.append(row)
        return {"mode": "demo" if self.demo else "live", "updated_at": updated_at,
                "error": error, "refresh_seconds": 15, "stations": rows}

    def refresh(self):
        error = None
        try:
            raw = self.source.fetch()
            predictions, unknown = parse_predictions(raw, self.stops, time.time())
            if unknown:
                print(f"Warning: {len(unknown)} unknown feed stop IDs", flush=True)
        except (RuntimeError, ValueError, OSError) as exc:
            predictions, error = {}, str(exc)
        snapshot = self.frame(predictions, error, datetime.now(timezone.utc).isoformat())
        with self.lock:
            self.current = snapshot

    def snapshot(self):
        with self.lock:
            return self.current


def make_handler(data):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/stations":
                body = json.dumps(data.snapshot()).encode()
                content_type = "application/json; charset=utf-8"
            elif path == "/api/demo":
                predictions, _ = parse_predictions(DemoSource(data.stations).fetch(), data.stops, time.time())
                body = json.dumps({**data.frame(predictions, None, datetime.now(timezone.utc).isoformat()), "mode": "demo"}).encode()
                content_type = "application/json; charset=utf-8"
            elif path in ("/", "/index.html"):
                body = (ROOT / "map_view" / "index.html").read_bytes()
                content_type = "text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Synthetic arrivals instead of live BART")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    data = MapData(args.demo)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(data))
    stop = threading.Event()

    def poll():
        while not stop.is_set():
            started = time.monotonic()
            data.refresh()
            stop.wait(max(1, 15 - (time.monotonic() - started)))

    worker = threading.Thread(target=poll, daemon=True)
    worker.start()
    print(f"BART map: http://{args.host}:{args.port} ({'DEMO' if args.demo else 'LIVE'})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == "__main__":
    main()
