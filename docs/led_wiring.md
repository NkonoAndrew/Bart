# LED string wiring — current setup without a level shifter

This is the intended wiring for the **5 V ALITOVE WS2811 string**, Pi GPIO10, and external **5 V / 5 A** supply. The SN74AHCT125N is **not installed** in this diagram. Direct 3.3 V data may be unreliable; correct wiring does not guarantee stable colors.

**Disconnect both the Pi supply and external LED supply before changing connections.**

## Complete connection diagram

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 5 — powered by its own supply"]
        MOSI["Physical pin 19 / GPIO10: DATA"]
        PIG["Physical pin 6: GND"]
    end

    subgraph BB["Breadboard — signal and ground reference only"]
        A16["Hole a16"]
        E16["Hole e16"]
        LEFTG["Left minus rail"]
        RIGHTG["Right minus rail"]
        A16 ---|"Connected inside row 16"| E16
        LEFTG ---|"Ground bridge jumper"| RIGHTG
    end

    subgraph PSU["External regulated 5 V / 5 A supply"]
        PLUS["+5 V / positive"]
        MINUS["GND / negative"]
    end

    subgraph LED["WS2811 string — INPUT end"]
        DIN["DIN: data input"]
        VCC["5V: power input"]
        GND["GND: power ground"]
    end

    MOSI ---|"Data jumper"| A16
    E16 ---|"Short data wire"| DIN
    PIG --- LEFTG
    RIGHTG ---|"Ground reference wire"| MINUS
    MINUS ===|"Direct power ground lead"| GND
    PLUS ===|"Direct positive power lead"| VCC

    classDef ground fill:#dcecff,stroke:#245a99,color:#000
    classDef data fill:#dcf5dc,stroke:#287028,color:#000
    classDef power fill:#ffe0e0,stroke:#b30000,color:#000
    class PIG,LEFTG,RIGHTG,MINUS,GND ground
    class MOSI,A16,E16,DIN data
    class PLUS,VCC power
```

Thin lines are signal/reference connections. Thick lines are LED power leads connected directly to the supply. Do not route the LED string's supply current through the breadboard or Pi header.

## Exact wire list

| Wire | From | To |
| --- | --- | --- |
| 1 — data | Pi **physical pin 19 / GPIO10** | Breadboard **a16** |
| 2 — data | Breadboard **e16** | LED **DIN** at the input end |
| 3 — ground | Pi **physical pin 6 / GND** | Breadboard **left minus rail** |
| 4 — ground bridge | Breadboard **left minus rail** | Breadboard **right minus rail** |
| 5 — ground reference | Breadboard **right minus rail** | External supply **GND / negative** |
| 6 — LED power ground | External supply **GND / negative** | LED **GND**, directly |
| 7 — LED positive power | External supply **+5 V** | LED **5V**, directly |

Wires 3 and 4 may already exist for the OLED/PIR. Preserve them; no duplicate connection is needed. Use separate rail holes for each jumper and verify they belong to continuous rail sections.

**a16 and e16 are internally connected. e16 and f16 are not connected across the center gap.**

## Which end is the input?

```mermaid
flowchart LR
    PI["Pi data wire"] --> DIN["DIN / input"]
    DIN --> FIRST["LED 1"] --> SECOND["LED 2"] --> REST["... remaining LEDs ..."] --> LAST["LED 50 / output end"]
```

Follow the string's printed arrows and `DIN`/`DOUT` markings. Arrows run from the input end toward the remaining LEDs. The first LED is first in the **data direction**, not necessarily nearest the power connection. Verify the actual labels rather than assuming wire colors.

## Keep the existing OLED/PIR wiring

| Existing connection | Remains connected to |
| --- | --- |
| Pi pin 1 / 3.3 V | Left **positive** rail → OLED VCC |
| Pi pin 2 / 5 V | Right **positive** rail → PIR VCC |
| Shared ground | OLED GND and PIR GND |
| OLED SDA / SCL | Rows 10 / 12 from Pi pins 3 / 5 |
| PIR OUT | Row 14 from Pi pin 11 / GPIO17 |

**External supply +5 V connects only to the LED string in this configuration. Do not connect it to either breadboard positive rail or any Pi pin.** Only ground is shared with the Pi. Data and ground remain separate conductors.

Keep the GPIO10-to-DIN path short and route its ground reference nearby. This may reduce interference, but does not raise the Pi's data voltage from 3.3 V to 5 V.

## Test

After checking connections, restore both supplies. From the project root:

```bash
.venv/bin/python led_test.py
```

The test uses the reported **400 kHz** protocol at **5% brightness**: the first LED cycles red/green/blue, then all 50 cycle those colors, followed by an off frame. Watch during the test; the expected final state is off.

Default `./run.sh` starts the browser map and IR/OLED dashboard without LEDs. Use `./run.sh --leds --preview-led-order` to include live line-color/pulsing LEDs, with provisional list order for pixels 1–23 and IR-controlled wake/sleep. After assigning physical pixel indices, use `--leds` without preview. The separate `--led-test` option holds all 50 green independent of motion. A successful SPI write cannot verify whether LEDs lit.

If no LEDs light, check supply voltage at the LED input, common ground, and DIN orientation. If they flicker or show mixed colors, the direct signal, timing, wiring, or supply may still be at fault. For the planned buffered interface, see [level_shifter.md](level_shifter.md). See [wiring.md](wiring.md) for the combined system.
