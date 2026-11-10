# Add an SN74AHCT125N to the existing breadboard

The chip needs wiring; it is not a plug-in module. Once connected, the existing SPI LED test can use it without code changes. The OLED and PIR keep their current connections.

Disconnect the Pi supply and external LED supply before wiring. Use an **SN74AHCT125N, DIP-14**. Chip pin numbers below are different from Pi physical header numbers.

## Signal and power diagram

Remove the existing **e16 → LED DIN** wire. Replace that path with the buffer:

```mermaid
flowchart LR
    PI["Pi physical pin 19 / GPIO10"] --- ROW["Breadboard a16 ↔ e16"]
    ROW --- A["Chip pin 2: input 1A"]
    subgraph CHIP["SN74AHCT125N"]
        A -->|"Buffered signal: 3.3 V to 5 V"| Y["Chip pin 3: output 1Y"]
        VCC["Chip pin 14: VCC"]
        GND["Chip pin 7: GND"]
        OE["Chip pin 1: enable, active LOW"]
    end
    Y --- R["330 ohm series resistor near LED DIN"]
    R --- DIN["LED DIN at INPUT end"]
    PLUS["External supply +5 V"] --- VCC
    PLUS === LED5["LED +5 V: direct power lead"]
    NEG["External supply GND"] --- GND
    NEG --- OE
    NEG === LEDG["LED GND: direct power lead"]
    NEG --- RAIL["Existing shared breadboard ground"]
    RAIL --- PIG["Pi ground: physical pin 6"]
    style PLUS fill:#ffe0e0,stroke:#b30000,color:#000
    style NEG fill:#dcecff,stroke:#245a99,color:#000
```

The arrow **inside the chip** shows data direction. All outside connections are wires. The 330 ohm resistor is a recommended series resistor; it does not connect to ground.

Power the buffer from the same external 5 V supply as the LEDs. Do not connect this positive supply to the Pi-powered breadboard rails. Keep the LED's high-current power leads direct to its supply.

## Chip orientation on the breadboard

View the chip from above, with its notch at the top. Place it across the center gap, for example with its left legs in **e20–e26** and right legs in **f20–f26**. First confirm those rows are unused. This keeps every leg on a separate terminal strip.

```text
                  NOTCH
               ┌────∪────┐
 e20  pin 1 OE  │         │ pin 14 VCC  f20
 e21  pin 2 A   │         │ pin 13 OE   f21
 e22  pin 3 Y   │         │ pin 12 A    f22
 e23  pin 4 OE  │         │ pin 11 Y    f23
 e24  pin 5 A   │         │ pin 10 OE   f24
 e25  pin 6 Y   │         │ pin  9 A    f25
 e26  pin 7 GND │         │ pin  8 Y    f26
               └─────────┘
                  CENTER GAP
```

## Exact chip connections

| Chip pin | Breadboard position above | Connect to |
| --- | --- | --- |
| **14 — VCC** | f20 | External supply **+5 V** |
| **7 — GND** | e26 | Shared ground |
| **1 — /OE1** | e20 | Shared ground, enabling channel 1 |
| **2 — 1A** | e21 | Existing LED data row **e16**, fed by Pi pin 19 |
| **3 — 1Y** | e22 | 330 ohm resistor → LED **DIN** |
| **4, 10, 13 — unused enables** | e23, f24, f21 | External **+5 V**, disabling unused channels |
| **5, 9, 12 — unused inputs** | e24, f25, f22 | Shared ground |
| **6, 8, 11 — unused outputs** | e25, f26, f23 | Leave unconnected |

Use free holes in each pin's connected strip to attach jumpers: for example, **a21–d21** connect to pin 2 at e21, while **g20–j20** connect to pin 14 at f20. The two sides of the center gap remain separate.

Add a **100 nF / 0.1 µF ceramic capacitor between chip pins 14 and 7**, with short connections close to the chip. It has no polarity.

```mermaid
flowchart LR
    V["Pin 14: external +5 V"] --- C["100 nF ceramic capacitor"]
    C --- G["Pin 7: shared GND"]
```

Pin assignments, active-low enable, unused-input handling, and supply requirements are from the [TI SN74AHCT125 datasheet](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf). See also [pixel wiring practices](https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices).

## What changes in the rest of the system?

- OLED stays on the Pi's 3.3 V rail and I2C signal rows 10 and 12.
- PIR stays on the Pi's 5 V rail and GPIO17 through row 14.
- LED data stays on GPIO10 through row 16, but now passes through the buffer.
- External LED +5 V remains separate from both Pi-powered positive rails.
- All grounds remain connected. The buffer output must never connect back to a Pi GPIO.

## Test after wiring

Check the pin numbers, shared ground, and separate positive supplies before restoring power. Run:

```bash
.venv/bin/python led_test.py
```

The current test uses the reported **400 kHz LED protocol** at 5% brightness and ends with an off frame. The buffer changes voltage levels, not protocol timing or RGB order. Visually confirm stable colors; a level shifter does not by itself rule out wiring, timing, or supply problems.
