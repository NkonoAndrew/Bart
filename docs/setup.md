# Setup on Raspberry Pi 5 / Ubuntu 26.10

## Python environment

From the project root:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip python3-pil python3-lgpio i2c-tools
python3 -m venv .venv --system-site-packages
.venv/bin/python -m pip install -r requirements.txt
```

All Python commands use this environment. No global pip installation or `sudo pip` is needed.

## I2C and SPI

Ubuntu uses `/boot/firmware/config.txt`, rather than the Raspberry Pi OS `raspi-config` workflow. The current Pi already enables I2C and SPI. On a fresh installation, confirm these settings are active in an `[all]` section, before overlays:

```ini
dtparam=i2c_arm=on
dtparam=spi=on
```

The existing helper installs I2C tools, loads `i2c-dev`, and sets normal-user device permissions:

```bash
sudo bash setup_oled.sh
```

Log out/in after group changes. Reboot if boot settings changed or the bus is absent. The helper does not reboot automatically.

```bash
i2cdetect -l
i2cdetect -y 1
ls -l /dev/spidev0.0
```

The OLED should appear at `0x3c` on bus 1. If absent, check its breadboard power, ground, SDA, and SCL paths in [wiring.md](wiring.md). The SPI LED test needs access to `/dev/spidev0.0`; check its ownership and permissions if access fails.

## Google API key

Wi-Fi positioning and driving/walking estimates use Google Geolocation and Routes APIs. Enable both APIs and billing in your Google Cloud project, and restrict the key to those APIs. See [Google's setup guide](https://developers.google.com/maps/documentation/geolocation/get-api-key). BART arrivals work without this key.

Store the key in the ignored project-root `.google-geolocation-key` file with permissions `600`, or enter it for the current terminal session:

```bash
read -rsp 'API key: ' GOOGLE_GEOLOCATION_API_KEY
echo
export GOOGLE_GEOLOCATION_API_KEY
```

These are terminal commands, not Python code. Do not put the key into source files or Git.

Wi-Fi positioning sends nearby access-point identifiers to Google, with IP fallback disabled. Accuracy is approximate. For a fixed location, copy `config/location.example.json` to project-root `location.json`, enter numeric coordinates, and run `nearest_bart.py` without `--wifi`.

## Operation and tests

Run `./run.sh` from the project root to start the map and PIR/OLED together; Ctrl+C stops both. `./run.sh --map-only` and `./run.sh --demo` need no attached OLED/PIR or Google API key. Use `./run.sh --check` to verify prerequisites without launching. The launcher refuses duplicate project services; stop standalone instances before starting it. See the [README](../README.md) for all launch options.

Run only one OLED controller; stop the launcher before using `oled_test.py` or `nearest_bart.py` with display output. `--no-display` is available for the latter. The launcher drives station LEDs only with `--leds`; unassigned indices require explicit `--preview-led-order` for provisional first-23-pixel testing. This mode follows the OLED's IR wake/sleep status. Use `--led-test` for the separate steady-green wiring check. Do not run standalone LED tests concurrently with either mode.

```bash
.venv/bin/python -m unittest discover -s tests
```

The OLED driver sends small framebuffer chunks to avoid the observed large-transfer I2C error. The PIR warms up for 60 seconds. Visual confirmation is required for OLED and LED output; automated tests simulate hardware behavior. No automatic boot service is configured.

Official data sources: [BART GTFS](https://www.bart.gov/schedules/developers/gtfs) and [GTFS-Realtime](https://www.bart.gov/schedules/developers/gtfs-realtime). The Oakland Airport Connector has no real-time predictions. Trip IDs that cannot be matched to the static snapshot retain arrival times with unknown line/destination labels.
