#!/usr/bin/env python3
"""Brief low-brightness WS2811 test on Pi pin 19 / GPIO10 / SPI MOSI."""
import argparse
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--order", choices=("RGB", "GRB"), default="RGB")
    parser.add_argument("--rate", type=int, choices=(400000, 800000), default=400000,
                        help="LED data rate; match your WS2811 variant")
    args = parser.parse_args()
    pixels = None
    spi = None
    try:
        import board
        import neopixel_spi
        spi = board.SPI()
        pixels = neopixel_spi.NeoPixel_SPI(
            spi, 50, brightness=0.05, auto_write=False,
            pixel_order=args.order, frequency=args.rate * 8,
        )
        pixels.fill((0, 0, 0))
        pixels.show()
        print("LED test: 50 pixels, 5% brightness, external 5 V supply.", flush=True)
        for name, color in (("red", (255, 0, 0)), ("green", (0, 255, 0)),
                            ("blue", (0, 0, 255))):
            pixels.fill((0, 0, 0))
            pixels[0] = color
            pixels.show()
            print(f"First pixel: {name}", flush=True)
            time.sleep(2)
        for name, color in (("red", (255, 0, 0)), ("green", (0, 255, 0)),
                            ("blue", (0, 0, 255))):
            pixels.fill(color)
            pixels.show()
            print(f"All pixels: {name}", flush=True)
            time.sleep(2)
        print("Test frames sent. HUMAN CHECK: did the first pixel and then all 50 light up?", flush=True)
    except KeyboardInterrupt:
        print("Stopped.")
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        print(f"LED test failed: {error}", file=sys.stderr)
        return 1
    finally:
        if pixels is not None:
            try:
                pixels.fill((0, 0, 0))
                pixels.show()
                pixels.deinit()
                print("Off frame sent.", flush=True)
            except (OSError, RuntimeError) as error:
                print(f"Could not clear LEDs: {error}. Disconnect external LED power if needed.", file=sys.stderr)
        if spi is not None:
            spi.deinit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
