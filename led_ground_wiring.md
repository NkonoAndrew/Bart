# LED data and ground wiring

**Disconnect power from both the Pi and LED supply before changing wires.**

You have three separate things:

1. Raspberry Pi 5.
2. LED string, with `DIN`, `GND`, and `+5V` at its input end.
3. External 5 V power supply, with `+5V` and `GND` outputs.

Use the printed labels to identify connections. Wire colors are not guaranteed.

## What connects to what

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

## Using your existing breadboard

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

## What “run ground alongside data” means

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

## Connection checklist

| Wire | Start | End |
| --- | --- | --- |
| Data | Pi physical **pin 19**, GPIO10 | LED **DIN** |
| Pi ground reference | Pi physical **pin 6**, GND | Same ground as external supply and LED |
| LED power ground | External supply **GND / −** | LED **GND** directly |
| LED power positive | External supply **+5V** | LED **+5V** directly |

**External supply +5V must not connect to a Pi GPIO, the Pi's 5 V header, or the breadboard's Pi-powered positive rail.** The Pi keeps its normal power supply.

After checking the wiring, restore power. Tell the assistant the wiring is ready before another test. Direct 3.3 V data can still be unreliable with a 5 V LED string, even with these connections correct.
