#!/usr/bin/env python3
"""Brief low-brightness WS2811 test on Pi pin 19 / GPIO10 / SPI MOSI."""
import argparse
import sys
import time


def arrival_color(minutes):
    if minutes < 5:
        return "red", (255, 0, 0)
    if minutes <= 10:
        return "yellow", (255, 255, 0)
    return "green", (0, 255, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--order", choices=("RGB", "GRB"), default="RGB")
    parser.add_argument("--rate", type=int, choices=(400000, 800000), default=400000,
                        help="LED data rate; match your WS2811 variant")
    parser.add_argument("--arrival-demo", action="store_true",
                        help="Blink LED 3 red/yellow/green for simulated 3/7/12-minute arrivals")
    parser.add_argument("--hold-green", action="store_true", help="Keep all 50 pixels green until Ctrl+C")
    args = parser.parse_args()
    if args.arrival_demo and args.hold_green:
        parser.error("Choose --arrival-demo or --hold-green")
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
        if args.hold_green:
            pixels.fill((0, 255, 0))
            pixels.show()
            print("LED WIRING TEST: all 50 commanded green. Ctrl+C turns them off. Not station arrival data.", flush=True)
            while True:
                time.sleep(1)
        elif args.arrival_demo:
            for minutes in (3, 7, 12):
                name, color = arrival_color(minutes)
                print(f"LED 3: {name}, simulated arrival {minutes} minutes (not live data)", flush=True)
                for _ in range(3):
                    pixels.fill((0, 0, 0))
                    pixels[2] = color  # Third LED from DIN; Python index 2.
                    pixels.show()
                    time.sleep(0.5)
                    pixels[2] = (0, 0, 0)
                    pixels.show()
                    time.sleep(0.5)
            print("HUMAN CHECK: only LED 3 should blink red, yellow, then green.", flush=True)
        else:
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
