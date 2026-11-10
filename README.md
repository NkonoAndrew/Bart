# BART wall map

This project turns a 2-foot-by-2-foot wooden map of the Bay Area into motion-activated wall art that shows when BART trains are approaching. The plywood has holes for 23 stations, where individually controlled LEDs will let someone glance at the map and see the next train's line and arrival urgency.

A Raspberry Pi 5 connects to Wi-Fi and reads official BART predictions every 15 seconds. The software map uses the next train's line color; fast pulses mean under 5 minutes, slow pulses 5–10 minutes, and steady illumination over 10 minutes. These are arrival predictions at stations, rather than exact train positions between stations.

When the PIR motion sensor detects someone nearby, the OLED wakes to show the nearest station and driving estimate for 10 seconds. It then rotates through random stations, showing the next train's line, destination, and arrival time, before sleeping after inactivity.

The live browser map and PIR/OLED dashboard are implemented. Optional live LED output shares the map's colors and pulses, with motion-controlled wake/sleep. Physical pixel positions remain unassigned and electrical signal reliability still needs visual verification.

## Run

Install dependencies in the project virtual environment:

```bash
python3 -m venv .venv --system-site-packages
.venv/bin/python -m pip install -r requirements.txt
```

Start the live map and motion-controlled OLED together:

```bash
./run.sh
```

Open **http://127.0.0.1:8765** on the Pi. **Ctrl+C stops both components.** The launcher checks prerequisites, waits for the map API, and starts the OLED with the same map URL. If a component fails, the other is stopped. Stop any standalone map/OLED processes before launching; existing processes are never killed automatically.

Other launch modes:

```bash
./run.sh --map-only         # Live map without hardware or Google API key
./run.sh --demo             # Synthetic browser preview without GPIO/API requests
./run.sh --check            # Check full-mode prerequisites only
./run.sh --port 8766        # Both components use the selected map port
./run.sh --led-test         # Also keep all 50 LEDs green at 5% for wiring checks
./run.sh --leds --preview-led-order # Whole system; first 23 LEDs follow list order
```

Use **Show demo** in the browser to preview synthetic arrivals. Components can still be started separately for troubleshooting:

```bash
.venv/bin/python map_server.py
.venv/bin/python motion_bart.py
```

`--leds` starts live station output at 5% brightness and 400 kHz. With the full dashboard, the LEDs wake and sleep with the OLED; stale feed/motion state clears them. `--preview-led-order` explicitly assigns pixels 1–23 to the layout's listed station order for testing; it does not establish the physical plywood positions. After assigning all `led_index` values in `config/plywood_layout.json`, use `./run.sh --leds` without preview. Unused pixels remain off. The browser always remains available. No browser is opened automatically.

The separate `--led-test` mode holds all 50 green regardless of motion. Choose that or live `--leds`, not both. Ctrl+C sends off frames and stops the services. Default `./run.sh` still leaves LEDs untouched. The launcher does not change wiring or install packages. If needed, invoke it as `bash run.sh`.

After 60 seconds of sensor warm-up, motion shows the nearest station and driving estimate for 10 seconds, followed by random station pages every 10 seconds. Pages include the next train's line, destination, and minutes. The screen sleeps after 30 seconds without detection. Stop with Ctrl+C; run only one OLED program at a time.

BART arrivals refresh every 15 seconds. The OLED reuses the map's live data and falls back to BART directly if the map is unavailable. Location and driving estimates are cached for five minutes. Google Geolocation and Routes require a key; BART's official feed does not. Stale or missing predictions are labeled unavailable.

## Commands

| Purpose | Command after `.venv/bin/python` |
| --- | --- |
| Live station colors in terminal | `bart_arrivals.py --layout config/plywood_layout.json` |
| Offline arrival demonstration | `bart_arrivals.py --demo --once --layout config/plywood_layout.json` |
| OLED wiring check | `oled_test.py` |
| PIR check without API calls | `motion_bart.py --sensor-only` |
| Nearest station with walking/driving routes | `nearest_bart.py --wifi` |
| Wi-Fi scan without uploading data | `wifi_location.py` |
| Brief 50-pixel color test, then off | `led_test.py` |
| LED 3 simulated arrival-color test | `led_test.py --arrival-demo` |

LED tests use the reported 400 kHz data rate and 5% brightness. Mixed colors/flickering remain unresolved; software writes alone do not establish correct hardware output.

## Files

```text
config/          23 plywood stations and example fixed location
data/            Official station, platform, route, and trip snapshots
docs/            Setup, breadboard/shared-ground wiring, level-shifter wiring
map_view/        Browser map
tests/           Automated tests
*.py             Launch commands and shared application modules
requirements.txt All Python dependencies
run.sh           One-command launcher using the project virtual environment
run_all.py       Component startup, monitoring, and shutdown
setup_oled.sh    Ubuntu I2C setup helper
```

Edit `config/plywood_layout.json` to assign physical LED indices (0–49). They remain unassigned; station list order is not assumed to be wire order. The data snapshots are needed to interpret BART predictions; refresh them when BART changes stations or schedules.

The private `.google-geolocation-key`, optional `location.json`, and `.venv/` stay local and ignored by Git.

See [setup](docs/setup.md), [breadboard and ground wiring](docs/wiring.md), [current LED wiring without a shifter](docs/led_wiring.md), and [SN74AHCT125N wiring](docs/level_shifter.md).

Run checks:

```bash
.venv/bin/python -m unittest discover -s tests
```
