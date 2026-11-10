# BART Wall Map: Motion-Activated Transit Art

**A physical computing project that makes live transit information visible at a glance.**

Prototype: Raspberry Pi 5 · 23 stations · live browser map · PIR-controlled OLED

## 1. Introduction

### Problem and motivation

Checking the next BART train usually requires opening a phone or browser application. For a household or shared space, that information could instead be visible on the wall: easy to notice while leaving, without searching through an app.

This project combines Bay Area geography, public transit data, and interactive art. A two-foot-by-two-foot wooden map has holes at 23 selected BART stations, with individually addressable LEDs intended to communicate approaching trains.

### Objective

Build a motion-activated transit display that:

- Retrieves official BART predictions and identifies the next train at each selected station.
- Communicates the train's line and arrival urgency through color and animation.
- Wakes an OLED when someone approaches, showing local travel information and station arrivals.
- Provides a browser visualization for development and demonstration.

The display represents **predicted arrivals at stations**, rather than exact train positions between stations.

### Significance

The project demonstrates how open transit data can become an ambient interface: useful information embedded in an everyday object. It also provides a practical example of integrating software services, electronics, and a physical design.

## 2. Overview

### What was built

The working prototype consists of a live geographic map and a motion-controlled OLED application running on a Raspberry Pi 5. The browser displays the 23 selected stations with the next train's line, destination, and minutes. The OLED starts with the nearest station and driving estimate, then rotates through random station arrivals.

The wooden map and WS2811 LED string form the intended physical output. Standalone LED tests exist, but reliable station-by-station LED output is still pending.

### Distinctive features

- **Art with a purpose:** a wooden Bay Area map becomes a transit information display.
- **Two visual signals:** color identifies the train line; pulse speed indicates how soon it arrives.
- **Motion-driven interaction:** the OLED wakes when someone is nearby and sleeps after inactivity.
- **Location awareness:** Wi-Fi positioning and a driving route estimate connect the map to the viewer's surroundings.
- **Software-first validation:** the browser preview makes station behavior testable while physical LED signaling is being resolved.

### Visual language

| Visual property | Meaning |
| --- | --- |
| Red, orange, yellow, green, or blue | The next train's BART line |
| Fast pulse | Arrival in less than 5 minutes |
| Slow pulse | Arrival in 5–10 minutes, inclusive |
| Steady illumination | Arrival in more than 10 minutes |
| Gray in the preview | Line unknown or no usable prediction; text explains which |
| Off in the future hardware output | No usable prediction |

At shared stations, the prototype selects the earliest upcoming prediction across platforms and directions. The destination text explains which way that train is going.

## 3. Architecture or Design

### System architecture

Solid arrows represent implemented data flows. The dashed branch represents planned physical station LED integration.

codexcodexco

The OLED reuses the map's cached predictions. If the map service is unavailable, it can fetch the same official BART feed directly. Static GTFS data supplies station coordinates and the metadata needed to interpret platform and trip identifiers.

### Arrival-processing workflow

```mermaid
flowchart LR
    FETCH["Fetch one system-wide update"] --> VALID["Check feed timestamp and format"]
    VALID --> FILTER["Exclude canceled/skipped updates"]
    FILTER --> MAP["Map platform IDs to stations"]
    MAP --> PICK["Select earliest upcoming train"]
    PICK --> META["Attach line and destination"]
    META --> FRAME["Build station states\nColor + pulse + minutes"]
    FRAME --> VIEW["Update browser / OLED data"]
    VALID -->|"Stale or invalid"| ERROR["Unavailable state\nClear old live colors"]
```

One feed request supplies the available predictions for the whole system; it is not necessary to make 23 separate requests. Predictions are filtered to the plywood layout for the map and random OLED pages.

### Motion and OLED workflow

```mermaid
stateDiagram-v2
    [*] --> Warmup
    Warmup: PIR stabilizes for 60 seconds
    Warmup --> Sleeping
    Sleeping: OLED off
    Sleeping --> Nearest: Motion detected; location data ready
    Sleeping --> Loading: Motion detected; location request pending
    Loading --> Nearest: Location result or error available
    Nearest: Nearest station + driving estimate
    Nearest --> Random: After 10 displayed seconds
    Random: Station + line + destination + arrival time
    Random --> Random: Another random station every 10 seconds
    Loading --> Sleeping: No motion for 30 seconds
    Nearest --> Sleeping: No motion for 30 seconds
    Random --> Sleeping: No motion for 30 seconds
```

Motion keeps the display awake. A new wake begins with the nearest-station page again. The sensor's own output hold time affects the actual delay before sleep.

## 4. Implementation Details

### Technologies and tools

| Layer | Technology | Role |
| --- | --- | --- |
| Computer and OS | Raspberry Pi 5, Ubuntu 26.10 | Runs the local services and hardware interfaces |
| Application | Python 3.14 | Data parsing, caching, page selection, and motion handling |
| Transit feed | GTFS-Realtime Protocol Buffers | Official BART predictions; no BART API key required |
| Transit metadata | Static GTFS snapshots | Platform mapping, station coordinates, route colors, and destinations |
| Browser | Leaflet, OpenStreetMap, HTML/CSS/JavaScript | Geographic visualization and animated markers |
| Hardware compatibility | Adafruit Blinka and CircuitPython libraries | I2C OLED, GPIO input, and standalone SPI pixel tests |
| Rendering | Pillow | Text and image frames for the OLED |
| Location and travel | Google Geolocation and Routes APIs | Approximate position and driving estimate |
| Validation | Python `unittest` | Feed handling, boundary conditions, page timing, and failure behavior |

### Key technical decisions

- Poll BART every **15 seconds**; upstream changes may arrive less frequently.
- Keep the browser and OLED on the same arrival data where possible.
- Cache location and driving estimates for **five minutes** rather than requesting them for each displayed station.
- Run network requests in background workers, with only one process writing to the OLED.
- Preserve unknown line/destination labels rather than guessing metadata for unmatched trips.
- Leave physical LED indices unassigned until their positions on the plywood are verified.
- Keep API credentials outside source control.

### Challenges and responses

| Challenge | Response and outcome |
| --- | --- |
| Initial instructions assumed Raspberry Pi OS | Adapted setup to Ubuntu boot configuration and device permissions |
| OLED failed during large image writes | Sent framebuffer data in 32-byte chunks; subsequent image writes succeeded |
| OLED disappeared after breadboard rewiring | Checked I2C detection and documented complete rail/row paths; standalone display was later visually confirmed |
| PIR initially did not detect reliably | Corrected its missing 5 V supply; GPIO HIGH/LOW and motion-triggered updates were observed |
| Arrival time alone did not identify the train | Retained route and destination metadata with each selected prediction |
| Multiple services could contend for the OLED | Replaced subprocess-driven display updates with a single display owner and background data requests |
| WS2811 pixels showed mixed colors and flickering | Added low-brightness tests, checked protocol settings, and documented a buffered 3.3 V-to-5 V interface; reliable LED operation remains unresolved |

The LED design uses an external 5 V supply with shared ground. The proposed SN74AHCT125N interface raises the data signal to 5 V; this hardware change still requires installation/verification. Wiring details are in [the breadboard guide](docs/wiring.md) and [level-shifter guide](docs/level_shifter.md).

## 5. Results

### Demonstrated achievements

| Area | Evidence / current result |
| --- | --- |
| Selected geography | All **23 plywood stations** configured, including Pittsburg Center |
| Live feed | Successful official BART requests and station-state generation |
| Browser visualization | Live and synthetic modes with line colors, pulse states, destination text, and minutes |
| OLED | Standalone text/border test visually confirmed after wiring repair |
| Motion sensor | GPIO HIGH/LOW transitions and motion-triggered OLED writes observed |
| New OLED page sequence | Implemented and covered by timing tests; final visual timing confirmation remains needed |
| Automated checks | **27 tests passed** at the latest project validation |
| Physical station LED map | Standalone SPI writes tested; stable colors and live station integration pending |

These results establish the data pipeline, visual interface, and motion interaction. The physical LED map is the remaining integration milestone; no measured power-saving or end-to-end latency claim is made.

### Visual demonstration: OLED pages

Illustrative content below explains the page layout; these are not screenshots or current live predictions.

```text
NEAREST STATION          WEST OAKLAND
Antioch                  BLUE LINE
Drive: 23.1mi 33min       To Dublin/Pleasanton
Google Maps              Next: 3.0 min
Location +/-24m

First 10 seconds         Random station page
```

### Visual demonstration: one station's signal

```mermaid
flowchart LR
    TRAIN["Example next train\nBlue Line toward Dublin\n3 minutes"] --> COLOR["Blue marker\nIdentifies line"]
    TRAIN --> PULSE["Fast pulse\nUnder 5 minutes"]
    TRAIN --> TEXT["OLED / map text\nDestination + exact predicted minutes"]
```

### Presentation demo sequence

1. Start the live map and show the configured stations:

   ```bash
   .venv/bin/python map_server.py
   ```

   Open **http://127.0.0.1:8765** on the Pi. Select a station to show its line, destination, and prediction.

2. Click **Show demo** to demonstrate all five line colors and the different pulse speeds. The interface labels synthetic data clearly. Return to **Show live** afterward.

3. Run the motion dashboard in another terminal:

   ```bash
   .venv/bin/python motion_bart.py
   ```

   After warm-up, walk past the sensor. Observe the nearest-station page, the transition after 10 seconds, and random station arrivals. Step away to demonstrate sleep.

4. Show the validation command if discussing software reliability:

   ```bash
   .venv/bin/python -m unittest discover -s tests
   ```

The browser map is a software preview and does not drive the physical LED string. Avoid running a second OLED test program during the motion demonstration.

## 6. Conclusion

The prototype turns official transit predictions into an ambient, geographically meaningful interface. Its main achievements are a working 23-station data model, line-aware browser visualization, and motion-controlled OLED display with location-aware travel information.

The development process also showed the importance of separating software validation from electrical validation: a successful data write does not establish that a physical LED displays the intended color.

### Future enhancements

- Complete and verify the buffered LED data connection.
- Assign the 23 physical station positions to pixel indices and connect the hardware output adapter.
- Validate the complete wake → nearest page → random stations → sleep sequence visually.
- Refresh static GTFS metadata when schedules change.
- Add selectable favorite stations or destinations and service alerts.
- Add automatic startup once the hardware and application behavior are stable.

### References and project guides

- [Project overview and launch commands](README.md)
- [Ubuntu setup](docs/setup.md)
- [Breadboard and power wiring](docs/wiring.md)
- [SN74AHCT125N interface](docs/level_shifter.md)
- [Official BART GTFS-Realtime](https://www.bart.gov/schedules/developers/gtfs-realtime)
- [Official BART static GTFS](https://www.bart.gov/schedules/developers/gtfs)
