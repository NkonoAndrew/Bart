#!/usr/bin/env python3
"""Render a border and text on one SSD1306; run inside the OLED venv."""

import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--address", type=lambda value: int(value, 0), default=0x3C,
                        choices=(0x3C, 0x3D), help="7-bit address: 0x3c or 0x3d")
    args = parser.parse_args()
    if not Path("/dev/i2c-1").exists():
        print("HUMAN ACTION: /dev/i2c-1 is missing. Complete setup, reboot, "
              "then check i2cdetect -l.", file=sys.stderr)
        return 1
    try:
        import board
        from oled_display import OLED
        from PIL import Image, ImageDraw
    except (ImportError, RuntimeError, NotImplementedError) as error:
        print(f"Missing dependency: {error}\nActivate .venv and install requirements-oled.txt.",
              file=sys.stderr)
        return 1
    try:
        with board.I2C() as i2c:
            oled = OLED(128, 64, i2c, addr=args.address)
            image = Image.new("1", (128, 64))
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, 127, 63), outline=1)
            draw.text((8, 10), "Hello, Pi 5!", fill=1)
            draw.text((8, 28), "SSD1306 128x64", fill=1)
            draw.text((8, 46), f"Address: {args.address:#04x}", fill=1)
            oled.image(image)
            oled.show()
    except PermissionError:
        print("HUMAN ACTION: log out and back in for i2c group access; "
              "check id and ls -l /dev/i2c-1.", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError, NotImplementedError) as error:
        print(f"Display initialization failed: {error}\n"
              "Check i2cdetect -y 1 and --address. If wiring needs inspection, "
              "shut down and disconnect power first. Blinka platform errors "
              "need the exact traceback/OS details checked.", file=sys.stderr)
        return 1
    print("Image sent. HUMAN CHECK: confirm the border and three lines are visible. "
          "Sending successfully does not prove the image is visible.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
