# Bart

Finds the nearest BART station by straight-line distance using Wi-Fi positioning, then shows walking/driving route distances, estimated times, and location accuracy on an OLED. The terminal also prints station coordinates and Google Maps directions links. The selected station is not necessarily closest by walking or driving route.

## Current setup

- Raspberry Pi 5 running Ubuntu 26.10 and Python 3.14.
- 0.96-inch SSD1306 OLED, 128×64, I2C bus 1, address `0x3c`.
- Wiring: VCC → pin 1, GND → pin 6, SDA → pin 3, SCL → pin 5.
- Google Geolocation API uses nearby Wi-Fi access points; IP fallback is disabled. Internet access is required.
- Google Routes API provides walking and driving distances/times using the same key. Both APIs must be enabled and allowed by the key. Each run makes one location request and two route requests; API billing applies. Driving times exclude live traffic.
- API key is stored locally in the Git-ignored `.google-geolocation-key` file.
- Station coordinates come from [BART’s official GTFS feed](https://www.bart.gov/schedules/developers/gtfs), saved in `bart_stations.json`.

The standalone OLED test is visually confirmed. With the PIR connected to 5 V, hardware testing detected motion, fetched walking/driving routes, and successfully sent BART information to the OLED. Visual confirmation of the motion-triggered image and sleep behavior remains pending. Small framebuffer transfers resolve the observed OLED write error.

## Run

### Motion sensor wiring first

Shut down and unplug the Pi before wiring **one HC-SR501**. Follow module labels, not pin order:

| Sensor | Pi physical pin |
| --- | --- |
| VCC / + | 2 (5 V) |
| OUT | 11 (GPIO17) |
| GND / − | 9 (ground) |

A standard HC-SR501 provides 3.3 V logic on OUT; verify the actual board before connecting it. Pi GPIO must not receive 5 V. Leave OLED wiring unchanged. Use repeat-trigger mode (`H`) and a short hardware delay initially; identify these using the module markings. Allow 60 seconds for startup stabilization. The Amazon board revision could not be verified.

### Motion display

“LED” currently means the existing OLED. Once wired, run:

```bash
.venv/bin/python motion_bart.py
```

The screen starts off. After warm-up, motion wakes it and loads BART routes. It sleeps 30 seconds after the PIR output last goes high; the sensor's own hold time adds to this. Repeated motion reuses the displayed info for five minutes before another API update. Failed requests show an error and allow retry after 60 seconds. No automatic startup is configured. Stop with Ctrl+C. Do not run other OLED scripts concurrently.

For breadboard connections, see [breadboard.md](breadboard.md). To check detection separately, run `.venv/bin/python motion_bart.py --sensor-only` (no API calls), stop it, and run the full motion display. Confirm wake, BART info, and sleep. Adjust `--idle-seconds`, `--refresh-seconds`, or `--sf-only` as needed.

### Manual update

Run in the terminal from this project directory:

```bash
.venv/bin/python nearest_bart.py --wifi
```

Add `--sf-only` to search only stations within San Francisco, `--no-display` for terminal output only, or `--no-routes` for straight-line distance without route requests. Each run updates once; automatic refresh and startup are not configured. A walking-path warning appears briefly before the route summary. Routes may be unavailable; API errors are reported in the terminal and leave the previous OLED image unchanged.

Quick checks:

```bash
i2cdetect -y 1
.venv/bin/python oled_test.py
.venv/bin/python wifi_location.py
```

## External LED string test

An added 50-pixel ALITOVE WS2811 string uses SPI MOSI (physical pin 19 / GPIO10) and a separate 5 V / 5 A supply, with shared ground. Keep external +5 V isolated from Pi power rails. See [breadboard.md](breadboard.md) for wiring and level-shifting guidance.

```bash
.venv/bin/python led_test.py
```

This standalone test runs a brief red/green/blue sequence at 5% brightness and a 400 kHz LED data rate, then turns the string off. It uses Adafruit's SPI driver for Pi 5; the string is not yet integrated with PIR/BART behavior. Visual confirmation is required.

SPI writes succeeded, but hardware tests showed mixed colors and flickering, so LED control is not yet reliable. See [the shared-ground diagrams](led_ground_wiring.md) for troubleshooting. If an off command leaves LEDs lit, disconnect the external LED supply.

For wiring and installation details, see [PI5_SSD1306_PLAN.md](PI5_SSD1306_PLAN.md). Python dependencies are listed in `requirements-oled.txt`.
