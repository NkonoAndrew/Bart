# Breadboard wiring: Pi 5, OLED, and PIR

Use one REXQualis 400-point breadboard, one SSD1306 I2C OLED, and one HC-SR501 PIR. Shut down and unplug the Pi before wiring. All Pi pin numbers below are **physical header numbers**, not GPIO numbers.

## Hardware inventory

The current setup uses a Pi 5 with its own supply and storage, one OLED, one PIR, a 50-pixel WS2811 string, a separate regulated 5 V / 5 A LED supply, and breadboard/jumper connections. Only 23 station LEDs are planned; unused string pixels should remain off.

The proposed buffered LED interface adds **one SN74AHCT125N DIP-14**, **one 100 nF ceramic capacitor**, **one 330 ohm resistor**, and **one 1000 µF electrolytic capacitor rated 10 V or higher** across the LED supply input. The electrolytic capacitor is polarized. These components and the existing supplies complete the proposed interface; physical installation and stable LED colors still need confirmation. Detailed chip wiring is in [level_shifter.md](level_shifter.md).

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

For the complete **SN74AHCT125N pinout, breadboard placement, and Mermaid wiring diagrams**, see [level_shifter.md](level_shifter.md). That guide replaces the direct e16-to-DIN connection when the buffer is installed.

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

Motion wakes the OLED with the nearest station and driving estimate for 10 seconds, followed by random station pages with the next train's line, destination, and minutes. The display sleeps 30 seconds after the PIR last reports motion; the sensor's hardware hold time adds to that delay. Use `H` repeat-trigger mode and a short hardware delay initially, following the module markings. Do not run another OLED script at the same time.

Human validation is required for the physical wiring, motion detection, displayed BART information, and screen sleep behavior.

References: [breadboard connections](https://learn.adafruit.com/breadboards-for-beginners/breadboards), [power rail checks](https://learn.adafruit.com/breadboards-for-beginners/breadboard-tips-and-tricks), [PIR setup](https://learn.adafruit.com/pir-passive-infrared-proximity-motion-sensor?view=all).

## Shared LED ground and data routing

**Disconnect power from both the Pi and LED supply before changing wires.**

You have three separate things:

1. Raspberry Pi 5.
2. LED string, with `DIN`, `GND`, and `+5V` at its input end.
3. External 5 V power supply, with `+5V` and `GND` outputs.

Use the printed labels to identify connections. Wire colors are not guaranteed.

### What connects to what

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 5"]
        DATA["Physical pin 19 / GPIO10"]
        GROUND["Physical pin 6 / GND"]
    end
    subgraph SUPPLY["External 5 V power supply"]
        PLUS["+5 V output"]
        MINUS["GND / negative output"]
    end
    subgraph STRING["LED string INPUT end"]
        DIN["DIN: data input"]
        LGND["GND: ground"]
        LVCC["+5 V: power"]
    end
    DATA ---|"Data wire"| DIN
    GROUND ---|"Ground reference wire"| MINUS
    MINUS ===|"Direct power ground lead"| LGND
    PLUS ===|"Direct power positive lead"| LVCC
    classDef ground fill:#dcecff,stroke:#245a99,color:#000;
    classDef power fill:#ffe0e0,stroke:#b30000,color:#000;
    classDef data fill:#dcf5dc,stroke:#287028,color:#000;
    class GROUND,MINUS,LGND ground;
    class PLUS,LVCC power;
    class DATA,DIN data;
```

The three blue connections share ground. The Pi's ground wire and the LED's ground lead meet at the supply's negative connection through a suitable secure connection. The LED's power ground connects directly to the supply, not through the Pi.

**DIN and GND never connect to each other.** They are different LED terminals.

### Using your existing breadboard

Keep the LED's power leads connected directly to the external supply. Use the breadboard only to join the Pi's ground reference to that same ground:

```mermaid
flowchart LR
    P6["Pi pin 6: GND"] --- H1["Minus rail: first hole"]
    subgraph RAIL["ONE continuous breadboard minus rail"]
        H1 ---|"Already connected inside breadboard"| H2["Minus rail: another hole"]
    end
    H2 ---|"Ground reference wire"| NEG["External supply GND"]
    NEG ===|"Direct power lead"| LG["LED GND"]
    P19["Pi pin 19: GPIO10"] ---|"Separate data wire"| DIN["LED DIN"]
    POS["External supply +5 V"] ===|"Direct power lead"| LP["LED +5 V"]
    style RAIL fill:#dcecff,stroke:#245a99,color:#000
```

Every hole on the **same continuous section** of the breadboard's minus rail is connected internally. For example, put the Pi ground wire in one hole and the wire to external-supply ground in another hole on that same section. If the rail is split, its two sections are separate until bridged.

Do not send the LED string's power current through a breadboard rail or Pi header. Preserve the existing OLED/PIR ground connections.

### What “run ground alongside data” means

This describes **where the wires lie**, not a new electrical connection:

```mermaid
flowchart LR
    subgraph START["Pi end"]
        D1["GPIO10 / pin 19"]
        G1["GND / pin 6"]
    end
    subgraph PAIR["Physical placement: lay these two insulated wires side by side"]
        DW["DATA wire: separate conductor"]
        GW["GROUND wire: separate conductor"]
    end
    subgraph END["LED input / supply end"]
        D2["LED DIN"]
        G2["Shared LED and supply GND"]
    end
    D1 --- DW --- D2
    G1 --- GW --- G2
    style DW fill:#dcf5dc,stroke:#287028,color:#000
    style GW fill:#dcecff,stroke:#245a99,color:#000
```

The two wires remain separately insulated. Lay them next to each other, or loosely twist them together. Do not strip insulation or join their metal conductors together.

Keep the data path short—around 10–20 cm if practical. If you already have a ground wire between the Pi and LED-supply ground, route that existing wire near the data wire; you do not need to add another just for this instruction. Nearby wires can help reduce interference but do not convert the Pi's 3.3 V signal to 5 V.

### Connection checklist

| Wire | Start | End |
| --- | --- | --- |
| Data | Pi physical **pin 19**, GPIO10 | LED **DIN** |
| Pi ground reference | Pi physical **pin 6**, GND | Same ground as external supply and LED |
| LED power ground | External supply **GND / −** | LED **GND** directly |
| LED power positive | External supply **+5V** | LED **+5V** directly |

**External supply +5V must not connect to a Pi GPIO, the Pi's 5 V header, or the breadboard's Pi-powered positive rail.** The Pi keeps its normal power supply.

After checking the wiring, restore power. Tell the assistant the wiring is ready before another test. Direct 3.3 V data can still be unreliable with a 5 V LED string, even with these connections correct.
