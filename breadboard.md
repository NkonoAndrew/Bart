# Breadboard wiring: Pi 5, OLED, and PIR

Use one REXQualis 400-point breadboard, one SSD1306 I2C OLED, and one HC-SR501 PIR. Shut down and unplug the Pi before wiring. All Pi pin numbers below are **physical header numbers**, not GPIO numbers.

## Wiring diagram

Solid connections represent wires; labeled rail nodes represent breadboard power distribution. The left positive rail is **3.3 V** and the right positive rail is **5 V**. **Never bridge these positive rails.**

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 5 — physical header pins"]
        P1["Pin 1: 3.3 V"]
        P2["Pin 2: 5 V"]
        P6["Pin 6: GND"]
        P3["Pin 3: GPIO2 / SDA"]
        P5["Pin 5: GPIO3 / SCL"]
        P11["Pin 11: GPIO17 input"]
    end

    subgraph BB["400-point breadboard"]
        LPLUS["Left + rail: 3.3 V"]
        LMINUS["Left − rail: GND"]
        RMINUS["Right − rail: GND"]
        RPLUS["Right + rail: 5 V"]
        ROW10["a10 ↔ e10: SDA"]
        ROW12["a12 ↔ e12: SCL"]
        ROW14["a14 ↔ e14: PIR signal"]
    end

    subgraph OLED["SSD1306 OLED — follow printed labels"]
        OVCC["VCC"]
        OGND["GND"]
        OSDA["SDA"]
        OSCL["SCL"]
    end

    subgraph PIR["HC-SR501 — follow printed labels"]
        PVCC["VCC / +"]
        PGND["GND / −"]
        POUT["OUT: 3.3 V logic"]
    end

    P1 --- LPLUS
    LPLUS --- OVCC
    P2 --- RPLUS
    RPLUS --- PVCC
    P6 --- LMINUS
    LMINUS --- RMINUS
    LMINUS --- OGND
    RMINUS --- PGND
    P3 --- ROW10
    ROW10 --- OSDA
    P5 --- ROW12
    ROW12 --- OSCL
    P11 --- ROW14
    ROW14 --- POUT

    style LPLUS fill:#ffe6b3,stroke:#995c00,color:#000
    style RPLUS fill:#ffd6d6,stroke:#b30000,color:#000
    style LMINUS fill:#d9eaff,stroke:#245a99,color:#000
    style RMINUS fill:#d9eaff,stroke:#245a99,color:#000
```

## Breadboard orientation

Orient the board with numbered rows running down and power rails running vertically. Identify rails by their printed `+` and `−` marks; their physical order can vary.

```text
 Left power rails          Terminal strips             Right power rails
  +          −          a  b  c  d  e   f  g  h  i  j      +          −
 3.3 V      GND                        ↑                 5 V        GND
                                  center gap

 Row 10                 ●──●──●──●──●   ○──○──○──○──○   SDA
 Row 11                 ○──○──○──○──○   ○──○──○──○──○   unused
 Row 12                 ●──●──●──●──●   ○──○──○──○──○   SCL
 Row 13                 ○──○──○──○──○   ○──○──○──○──○   unused
 Row 14                 ●──●──●──●──●   ○──○──○──○──○   PIR OUT

 Each a–e group is connected internally within its numbered row.
 Each f–j group is separate, including from a–e across the center gap.
 Different numbered rows are not connected.
```

The three signal rows above are separate electrical connections. Use jumper leads to the modules rather than assuming their headers will match these row assignments.

## Exact wire list

Use female-to-male jumpers between male Pi/module headers and breadboard holes. Use a male-to-male jumper to bridge ground rails.

| From | To | Purpose |
| --- | --- | --- |
| Pi pin **1** | Left **+** rail | 3.3 V supply |
| Pi pin **2** | Right **+** rail | 5 V supply |
| Pi pin **6** | Left **−** rail | Ground |
| Left **−** rail | Right **−** rail | Shared ground |
| Left **+** rail | OLED **VCC** | OLED power |
| Left **−** rail | OLED **GND** | OLED ground |
| Right **+** rail | PIR **VCC / +** | PIR power |
| Right **−** rail | PIR **GND / −** | PIR ground |
| Pi pin **3** / GPIO2 | **a10** | I2C data |
| **e10** | OLED **SDA** | I2C data |
| Pi pin **5** / GPIO3 | **a12** | I2C clock |
| **e12** | OLED **SCL** | I2C clock |
| Pi pin **11** / GPIO17 | **a14** | Motion input |
| **e14** | PIR **OUT** | Motion signal |

Use a different hole on the same rail for each wire. Keep rail connections within one verified continuous section. If a rail is split, bridge only matching sections of that same rail. Check continuity with power disconnected; printed lines alone do not prove connectivity.

## Before powering up

- Confirm the OLED supports a 3.3 V supply and its VCC connects only to 3.3 V.
- Confirm the actual PIR module has a 3.3 V OUT signal. Standard HC-SR501 modules use 5 V power and 3.3 V logic; the seller's exact board revision has not been verified. Pi GPIO must never receive 5 V.
- Follow printed module labels; do not assume left-to-right pin order.
- Confirm the positive rails are separate and both modules share ground.
- Identify Pi pin 1 from the board markings or [official header documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html).

## Run and check

### Added WS2811 LED string (50 pixels)

The LED string uses its own **5 V / 5 A external supply**. Keep that supply's positive wire separate from the Pi and both breadboard positive rails. Carry LED supply current directly through suitable power leads, not the breadboard or Pi header. Verify `5V`, `GND`, and `DIN` labels on the actual string; colors alone are not sufficient.

```mermaid
flowchart LR
    MOSI["Pi pin 19 / GPIO10: SPI MOSI"] --- ROW16["a16 ↔ e16: data"]
    ROW16 --- DATA["LED DIN at input end"]
    PSU5["External PSU +5 V"] === LED5["LED 5V"]
    PSUG["External PSU GND"] === LEDG["LED GND"]
    PSUG --- RAIL["Breadboard ground rail"]
    RAIL --- PIG["Pi ground: existing pin 6 connection"]
```

This diagram matches the reported direct-data wiring. For reliable 5 V logic, insert a **74AHCT125 or equivalent 3.3-to-5 V buffer** between e16 and DIN, powered by the external 5 V supply with common ground. Direct 3.3 V signaling may work but is not guaranteed. No external 5 V should reach a Pi GPIO. A 300–500 ohm series resistor near DIN and a suitable bulk capacitor across the LED supply follow [Adafruit's pixel wiring recommendations](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).

| From | To |
| --- | --- |
| External PSU +5 V | LED 5V directly |
| External PSU GND | LED GND directly |
| External PSU GND | Existing breadboard ground rail |
| Pi pin 19 / GPIO10 | a16 |
| e16 | LED DIN (through a level buffer for reliable operation) |

Power off both supplies before changing wires. The input-end arrows point away from DIN into the string. This LED string uses SPI; the OLED remains on I2C and the PIR on GPIO17.

```bash
.venv/bin/python led_test.py
```

The finite test lights the first pixel red/green/blue, then all 50 red/green/blue, at 5% brightness, and sends an off frame afterward. Default data rate is 400 kHz, matching the reported string specification; use `--rate 800000` for an 800 kHz variant. The SPI clock runs eight times the LED data rate to encode each protocol bit. Use `--order GRB` if red and green are consistently swapped across all pixels. A successful SPI write does not prove the LEDs lit: visual confirmation is required.

### OLED and PIR

After wiring and powering the Pi, run from the project directory:

```bash
.venv/bin/python motion_bart.py --sensor-only
```

Allow 60 seconds for stabilization, then confirm movement produces `Motion detected`. Stop with Ctrl+C and start the complete display:

```bash
.venv/bin/python motion_bart.py
```

Motion wakes the OLED and loads BART walking/driving information. The display sleeps 30 seconds after the PIR last reports motion; the sensor's hardware hold time adds to that delay. Use `H` repeat-trigger mode and a short hardware delay initially, following the module markings. Do not run another OLED script at the same time.

Human validation is required for the physical wiring, motion detection, displayed BART information, and screen sleep behavior.

References: [breadboard connections](https://learn.adafruit.com/breadboards-for-beginners/breadboards), [power rail checks](https://learn.adafruit.com/breadboards-for-beginners/breadboard-tips-and-tricks), [PIR setup](https://learn.adafruit.com/pir-passive-infrared-proximity-motion-sensor?view=all).
