import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from google.transit import gtfs_realtime_pb2 as pb
from bart_arrivals import (arrival_color, parse_predictions, build_states,
                           poll_once, load_led_map, load_layout, DemoSource, ROOT, Prediction, pulse_for)


class ArrivalTests(unittest.TestCase):
    stations = [{"id": "A", "name": "Alpha"}, {"id": "B", "name": "Beta"}]

    def feed(self):
        feed = pb.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        feed.header.timestamp = 1000
        return feed

    def add_stop(self, feed, stop_id, arrival=None, departure=None, canceled=False, skipped=False):
        entity = feed.entity.add(id=str(len(feed.entity)))
        entity.trip_update.trip.trip_id = entity.id
        if canceled:
            entity.trip_update.trip.schedule_relationship = pb.TripDescriptor.CANCELED
        stop = entity.trip_update.stop_time_update.add(stop_id=stop_id)
        if arrival is not None:
            stop.arrival.time = arrival
        if departure is not None:
            stop.departure.time = departure
        if skipped:
            stop.schedule_relationship = pb.TripUpdate.StopTimeUpdate.SKIPPED
        return entity

    def test_thresholds(self):
        self.assertEqual([arrival_color(n) for n in (0, 4.99, 5, 10, 10.01, None)],
                         ["red", "red", "yellow", "yellow", "green", "off"])
        for value in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                arrival_color(value)
        self.assertEqual([pulse_for(n) for n in (0, 4.99, 5, 10, 10.01, None)],
                         ["fast", "fast", "slow", "slow", "steady", "off"])

    def test_next_train_keeps_line_and_destination(self):
        feed = self.feed()
        later = self.add_stop(feed, "A", 1600)
        later.trip_update.trip.route_id = "1"
        earlier = self.add_stop(feed, "A", 1200)
        earlier.trip_update.trip.trip_id = "blue-trip"
        metadata = {"routes": {"1": {"line": "Yellow", "color": "#FFFF33"},
                               "11": {"line": "Blue", "color": "#0099CC"}},
                    "trips": {"blue-trip": ["11", "Daly City"]}}
        predictions, _ = parse_predictions(feed.SerializeToString(), {"A": "A"}, 1000, metadata=metadata)
        state = build_states(self.stations, {}, predictions, 1000)[0]
        self.assertEqual((state.line, state.line_color, state.destination, state.pulse),
                         ("Blue", "#0099CC", "Daly City", "fast"))

    def test_unknown_trip_does_not_invent_a_line(self):
        feed = self.feed()
        self.add_stop(feed, "A", 1500)
        predictions, _ = parse_predictions(feed.SerializeToString(), {"A": "A"}, 1000,
                                           metadata={"routes": {}, "trips": {}})
        state = build_states(self.stations, {}, predictions, 1000)[0]
        self.assertEqual(state.color, "unknown")
        self.assertIsNone(state.line)
        self.assertIsNone(state.destination)
        self.assertEqual(state.pulse, "slow")

    def test_earliest_platform_and_direction_independent(self):
        feed = self.feed()
        self.add_stop(feed, "A-1", 1600)
        self.add_stop(feed, "A-2", 1200)
        self.add_stop(feed, "A-1", 1100, canceled=True)
        self.add_stop(feed, "A-1", 1050, skipped=True)
        predictions, unknown = parse_predictions(feed.SerializeToString(), {"A-1": "A", "A-2": "A"}, 1000)
        self.assertEqual(predictions["A"].time, 1200)
        self.assertFalse(unknown)

    def test_departure_fallback_at_platform_and_past_train(self):
        feed = self.feed()
        self.add_stop(feed, "A", 900, 1010)
        self.add_stop(feed, "B", departure=1500)
        self.add_stop(feed, "B", 800, 900)
        predictions, _ = parse_predictions(feed.SerializeToString(), {"A": "A", "B": "B"}, 1000)
        self.assertEqual({key: value.time for key, value in predictions.items()}, {"A": 1000, "B": 1500})

    def test_missing_time_no_data_and_unknown_stops(self):
        feed = self.feed()
        self.add_stop(feed, "A")  # Delay-only/missing absolute time cannot predict arrival.
        entity = self.add_stop(feed, "B", 1500)
        entity.trip_update.stop_time_update[0].schedule_relationship = pb.TripUpdate.StopTimeUpdate.NO_DATA
        self.add_stop(feed, "UNKNOWN", 1500)
        predictions, unknown = parse_predictions(feed.SerializeToString(), {"A": "A", "B": "B"}, 1000)
        self.assertEqual(predictions, {})
        self.assertEqual(unknown, {"UNKNOWN"})

    def test_rejects_old_future_malformed_and_differential_feeds(self):
        feed = self.feed()
        for timestamp in (0, 800, 1100):
            feed.header.timestamp = timestamp
            with self.assertRaises(ValueError):
                parse_predictions(feed.SerializeToString(), {}, 1000)
        feed.header.timestamp = 1000
        feed.header.incrementality = pb.FeedHeader.DIFFERENTIAL
        with self.assertRaises(ValueError):
            parse_predictions(feed.SerializeToString(), {}, 1000)
        with self.assertRaises(ValueError):
            parse_predictions(b"not protobuf", {}, 1000)

    def test_unavailable_is_off_not_green(self):
        states = build_states(self.stations, {"A": 2}, {"A": Prediction(1300, "Blue", "#0099CC", "Dublin/Pleasanton")}, 1000)
        self.assertEqual((states[0].color, states[0].led_index), ("blue", 2))
        self.assertEqual((states[1].color, states[1].status), ("off", "unavailable"))

    def test_network_failure_clears_all_station_states(self):
        source, output = Mock(), Mock()
        source.fetch.side_effect = RuntimeError("offline")
        self.assertFalse(poll_once(source, output, self.stations, {}, {}, 120))
        states = output.render.call_args.args[0]
        self.assertEqual(len(states), 2)
        self.assertTrue(all(s.color == "off" and s.status == "feed_error" for s in states))

    def test_mapping_rejects_duplicate_and_invalid_indices(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "map.json"
            for mapping in ({"A": 2, "B": 2}, {"A": -1}, {"A": 50}, {"A": True}, {"UNKNOWN": 0}):
                path.write_text(json.dumps(mapping))
                with self.assertRaises(ValueError):
                    load_led_map(path, self.stations)
            path.write_text('{"A": 2, "B": null}')
            self.assertEqual(load_led_map(path, self.stations), {"A": 2, "B": None})

    def test_demo_covers_every_station_in_console_frame(self):
        stations = [{"id": str(i), "name": str(i)} for i in range(50)]
        source, output = DemoSource(stations), Mock()
        self.assertTrue(poll_once(source, output, stations, {s["id"]: s["id"] for s in stations}, {}, 120))
        states = output.render.call_args.args[0]
        self.assertEqual(len(states), 50)
        self.assertEqual({s.color for s in states}, {"red", "yellow", "green", "blue", "orange", "off"})

    def test_plywood_layout_has_23_stations_without_assumed_wire_order(self):
        stations = json.loads((ROOT / "data" / "stations.json").read_text())["stations"]
        selected, mapping = load_layout(ROOT / "config" / "plywood_layout.json", stations)
        self.assertEqual(len(selected), 23)
        self.assertIn("PCTR", mapping)
        self.assertNotIn("PITT", mapping)
        self.assertTrue(all(index is None for index in mapping.values()))

    def test_layout_rejects_duplicate_indices(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "layout.json"
            path.write_text(json.dumps({"stations": [
                {"station_id": "A", "led_index": 2}, {"station_id": "B", "led_index": 2}]}))
            with self.assertRaises(ValueError):
                load_layout(path, self.stations)


if __name__ == "__main__":
    unittest.main()
