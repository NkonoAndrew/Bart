# Plan: Raspberry Pi 5 with 0.96-inch SSD1306 OLED displays

## Goal and assumptions

Connect and test one 128×64 white I2C OLED first, then optionally run all four displays independently. A four-pack is four separate modules, not one four-screen device.

This plan targets Ubuntu 26.10 on your Raspberry Pi 5, as reported by `/etc/os-release`, Python 3, and four-pin modules labeled `GND`, `VCC`, `SCL`, and `SDA`. The product title does not identify an exact board revision: verify the seller's pinout, 3.3 V supply support, and SSD1306 controller before wiring. Follow printed pin labels; connector order varies.

## 1. Gather parts

- Raspberry Pi 5, suitable power supply, microSD card, and your installed Ubuntu 26.10.
- One display from the four-pack for the initial test.
- Jumper wires appropriate for the headers; a breadboard can help distribute power.
- For four independent displays: a TCA9548A I2C multiplexer breakout with headers.
- Optional multimeter to verify supply voltage and wiring.

## 2. Wire one display

Shut down the Pi and disconnect power before connecting or moving wires. Identify physical pin 1 using the Pi's board markings or official header diagram.

| Pi 5 physical header pin | GPIO / signal | OLED label |
| --- | --- | --- |
| 1 | 3.3 V | VCC |
| 6 | Ground | GND |
| 3 | GPIO2 / SDA1 | SDA |
| 5 | GPIO3 / SCL1 | SCL |

Physical pin numbers and GPIO numbers are different numbering systems. Use the physical numbers above when locating header contacts.

Use a module confirmed to work at 3.3 V. Pi GPIO inputs are not 5 V tolerant; powering an unknown breakout from 5 V can also pull its I2C lines to 5 V. Keep initial wires short, around 10–20 cm. See the [official Raspberry Pi hardware documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) for header and electrical details.

## 3. Enable I2C and detect the display

### Files provided in this repository

Initial inspection found `dtparam=i2c_arm=on` already enabled. After you ran `setup_oled.sh`, an unrestricted hardware check detected the OLED on bus 1 at `0x3c`. The restricted agent environment hides device nodes, so a missing device there does not establish a host configuration problem. Python dependencies are installed in `.venv`, including `gpiod` required by Blinka on this Pi 5. Running `oled_test.py --address 0x3c` completed successfully and sent the test image. Visual confirmation is still required.

From this repository on the Pi, run:

```bash
sudo bash setup_oled.sh
```

**Human intervention:** enter your sudo password in your own terminal. After setup, log out and back in for group access. If the script reports a missing bus, save work and reboot. Check `i2cdetect -l` and `i2cdetect -y 1` afterward. No automatic reboot is performed.

Once bus 1 is available, prepare and run the supplied test:

```bash
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
python -m pip install -r requirements-oled.txt
python oled_test.py --address 0x3c
```

Use `--address 0x3d` if that is the detected address. **Human intervention:** confirm the border and three text lines appear. If checking or changing wiring, shut down and disconnect power first. This test covers one directly connected OLED; use the multiplexer instructions below for four screens.

### Manual setup reference

Run these commands **on your Raspberry Pi 5 running Ubuntu**. `raspi-config` is a Raspberry Pi OS utility; this Ubuntu procedure edits the boot configuration directly.

```bash
sudo apt update
sudo apt install -y i2c-tools python3-venv python3-pip python3-pil python3-lgpio
```

Inspect the current settings:

```bash
grep -nE 'i2c|^\[|^include' /boot/firmware/config.txt
```

Ubuntu may already enable I2C in a combined line such as `dtparam=audio=on,i2c_arm=on,spi=on`. If `i2c_arm=on` is already active for your board, preserve it. Otherwise back up and edit the file:

```bash
sudo cp -n /boot/firmware/config.txt /boot/firmware/config.txt.before-oled
sudo nano /boot/firmware/config.txt
```

Ensure the following setting is active under an `[all]` section (add that section at the end if needed). Remove or correct any conflicting `i2c_arm=off` setting that applies to your board:

```ini
[all]
dtparam=i2c_arm=on
```

Save with Ctrl+O, Enter, then exit with Ctrl+X. Ubuntu documents this boot configuration path in its [Raspberry Pi configuration guide](https://ubuntu.com/hardware/docs/boards/how-to/special_hardware/rpi-config-txt/); the parameter is described in the [official overlay reference](https://github.com/raspberrypi/firmware/blob/master/boot/overlays/README).

Load the userspace I2C driver and arrange to load it at boot:

```bash
sudo modprobe i2c-dev
echo i2c-dev | sudo tee /etc/modules-load.d/i2c-dev.conf
```

Allow your normal login account to access I2C devices. Create a group and a udev rule if your Ubuntu installation does not already provide access:

```bash
sudo groupadd -f i2c
sudo usermod -aG i2c "$USER"
echo 'KERNEL=="i2c-[0-9]*", GROUP="i2c", MODE="0660"' | sudo tee /etc/udev/rules.d/99-oled-i2c.rules
sudo udevadm control --reload-rules
```

Reboot to apply the boot configuration and group membership:

```bash
sudo reboot
```

After reconnecting:

```bash
ls /dev/i2c-1
i2cdetect -l
i2cdetect -y 1
```

Bus 1 is expected for GPIO2/GPIO3. If it is missing, inspect `i2cdetect -l` and the boot settings before proceeding; other Pi I2C buses can serve internal hardware and should not be scanned indiscriminately. For a permission error, compare `id` and `ls -l /dev/i2c-1`; try `sudo i2cdetect -y 1` once to distinguish access problems from wiring problems.

With only the OLED attached, expect an address such as `3c` or `3d`. Record the detected address for each module by testing them individually. These are the SSD1306's two possible 7-bit addresses; use the scan result rather than assuming one from screen size. See [Adafruit's address reference](https://learn.adafruit.com/i2c-addresses/the-list).

**Checkpoint:** the display consistently appears on bus 1. Stop here and resolve wiring if it does not.

## 4. Prepare Python and show a test image

Create a dedicated project directory and virtual environment on the Pi:

```bash
mkdir -p ~/oled-test
cd ~/oled-test
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install Adafruit-Blinka adafruit-circuitpython-ssd1306 Pillow
```

The virtual environment follows [Adafruit's Raspberry Pi Blinka setup guidance](https://learn.adafruit.com/circuitpython-on-raspberrypi-linux/installing-circuitpython-on-raspberry-pi). That guide primarily targets Raspberry Pi OS; Ubuntu 26.10 compatibility must be verified on your installed Python and kernel. If package installation or Pi 5 detection fails, save the exact error and check the installed OS/library versions before proceeding. Do not run a Raspberry Pi OS setup script blindly on Ubuntu.

Save the following as `oled_test.py` in `~/oled-test`. Set `ADDRESS` to the address found above:

```python
import board
import adafruit_ssd1306
from PIL import Image, ImageDraw

ADDRESS = 0x3C
i2c = board.I2C()
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c, addr=ADDRESS)
oled.fill(0)
oled.show()

image = Image.new("1", (128, 64))
draw = ImageDraw.Draw(image)
draw.rectangle((0, 0, 127, 63), outline=1)
draw.text((8, 10), "Hello, Pi 5!", fill=1)
draw.text((8, 28), "SSD1306 128x64", fill=1)
oled.image(image)
oled.show()
```

Run with the virtual environment active:

```bash
python oled_test.py
```

Driver initialization and drawing follow the [Adafruit SSD1306 guide](https://learn.adafruit.com/monochrome-oled-breakouts?view=all).

**Checkpoint:** text and a border appear without clipping or corruption. Power down and repeat with each of the remaining modules before assembling the four-screen setup.

## 5. Expand to four independent screens

Four SSD1306s cannot each have a unique address on a single shared I2C bus: the controller offers only `0x3C` and `0x3D`. Some modules expose address-selection solder pads, but many do not. Use a TCA9548A to isolate each display on its own channel. Two displays with verified different addresses can share a bus directly.

| Connection | Destination |
| --- | --- |
| Pi pin 1, 3.3 V | Multiplexer VIN/VCC and each OLED VCC |
| Pi pin 6, GND | Multiplexer GND and each OLED GND |
| Pi pin 3, SDA | Multiplexer upstream SDA |
| Pi pin 5, SCL | Multiplexer upstream SCL |
| Multiplexer SD0 / SC0 | Display 1 SDA / SCL |
| Multiplexer SD1 / SC1 | Display 2 SDA / SCL |
| Multiplexer SD2 / SC2 | Display 3 SDA / SCL |
| Multiplexer SD3 / SC3 | Display 4 SDA / SCL |

Verify the breakout's address straps and reset-pin requirements. With A0–A2 low, the usual multiplexer address is `0x70`. Follow its board documentation for pull-ups and unused pins. Check the combined display current against the available 3.3 V supply budget, including other attached peripherals, before powering all four.

```text
Pi I2C bus 1 → TCA9548A → channel 0 → OLED 1
                       → channel 1 → OLED 2
                       → channel 2 → OLED 3
                       → channel 3 → OLED 4
```

Install the additional driver in the same virtual environment:

```bash
python -m pip install adafruit-circuitpython-tca9548a
```

Save as `oled_four_test.py`:

```python
import board
import adafruit_ssd1306
import adafruit_tca9548a
from PIL import Image, ImageDraw

i2c = board.I2C()
mux = adafruit_tca9548a.TCA9548A(i2c, address=0x70)
addresses = [0x3C, 0x3C, 0x3C, 0x3C]  # Replace with individual scan results.
displays = []

for channel, address in enumerate(addresses):
    oled = adafruit_ssd1306.SSD1306_I2C(
        128, 64, mux[channel], addr=address
    )
    image = Image.new("1", (128, 64))
    draw = ImageDraw.Draw(image)
    draw.text((8, 12), f"Display {channel + 1}", fill=1)
    draw.text((8, 30), f"Channel {channel}", fill=1)
    oled.image(image)
    oled.show()
    displays.append(oled)
```

```bash
python oled_four_test.py
```

The library selects channels automatically; pass `mux[channel]` wherever a display driver expects an I2C bus. See [Adafruit's multiplexer Python guide](https://learn.adafruit.com/adafruit-tca9548a-1-to-8-i2c-multiplexer-breakout/circuitpython-python) and [same-address device guide](https://learn.adafruit.com/working-with-multiple-i2c-devices/circuitpython-3). A basic upstream scan may initially show only the multiplexer because downstream channels are disabled.

## 6. Troubleshoot and finish

| Symptom | Next check |
| --- | --- |
| No `/dev/i2c-1` | Check `/boot/firmware/config.txt`, `sudo modprobe i2c-dev`, `i2cdetect -l`, and that reboot completed. |
| No OLED address | Power off; check labels, ground, SDA/SCL, header orientation, and supply voltage. |
| Address detected but blank | Match the scanned address; verify 128×64 dimensions and that `show()` runs. |
| Shifted or corrupted image | Verify the actual controller; an SH1106 module needs its matching driver. |
| Python permission error | Check membership in the `i2c` group; log out/in after changes. |
| Intermittent errors with four screens | Shorten wiring, check connections, supply stability, and breakout pull-ups. |
| Every display shows the same content | Verify each OLED uses a separate mux channel and initialize through `mux[channel]`. |

Completion checklist:

- [ ] Exact board pinout and 3.3 V compatibility verified.
- [ ] Each display detected and tested individually.
- [ ] One display renders the complete border and text.
- [ ] If all four are needed, each displays its own number through the multiplexer.
- [ ] Setup still works after a reboot and rerunning the test.
- [ ] Record OS version, working package versions (`python -m pip freeze`), addresses, and final wiring.

Hardware validation remains to be performed on the actual Pi and modules. Automatic startup and application-specific content can be added after these checks pass.
