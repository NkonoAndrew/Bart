#!/usr/bin/env python3
"""Wake the OLED on PIR motion and fetch BART info when needed."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def positive(value):
    number = float(value)
    if not 0 < number < float("inf"):
        raise argparse.ArgumentTypeError("Use a positive, finite number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sensor-only", action="store_true", help="Log motion without OLED or API calls")
    parser.add_argument("--idle-seconds", type=positive, default=30)
    parser.add_argument("--refresh-seconds", type=positive, default=300)
    parser.add_argument("--warmup-seconds", type=positive, default=60)
    parser.add_argument("--sf-only", action="store_true")
    args = parser.parse_args()
    child = None
    display = None
    bus = None
    sensor = None
    try:
        import board
        import digitalio
        sensor = digitalio.DigitalInOut(board.D17)
        sensor.switch_to_input(pull=digitalio.Pull.DOWN)
        if not args.sensor_only:
            from oled_display import OLED
            bus = board.I2C()
            display = OLED(128, 64, bus, addr=0x3C)
            display.poweroff()
        print(f"PIR on GPIO17 / physical pin 11. Warming up for {args.warmup_seconds:g}s.", flush=True)
        time.sleep(args.warmup_seconds)
        print("Ready. Move in front of the PIR. Ctrl+C to stop.", flush=True)
        visible = False
        previous = False
        last_motion = float("-inf")
        next_fetch = float("-inf")
        while True:
            now = time.monotonic()
            active = sensor.value
            if active:
                last_motion = now
            if active != previous:
                print("Motion detected" if active else "PIR output low", flush=True)
                previous = active
            if child is not None and child.poll() is not None:
                succeeded = child.returncode == 0
                child = None
                next_fetch = now + (args.refresh_seconds if succeeded else 60)
                if not succeeded:
                    message(display, "BART unavailable", "Retry after 60s")
                    print("BART update failed; see error above. Retry allowed after 60 seconds.", flush=True)
            if not args.sensor_only:
                if active and not visible:
                    display.poweron()
                    visible = True
                if active and child is None and now >= next_fetch:
                    message(display, "Motion detected", "Loading BART...")
                    command = [sys.executable, str(ROOT / "nearest_bart.py"), "--wifi"]
                    if args.sf_only:
                        command.append("--sf-only")
                    child = subprocess.Popen(command, cwd=ROOT)
                if visible and child is None and now - last_motion >= args.idle_seconds:
                    display.poweroff()
                    visible = False
                    print("OLED sleeping", flush=True)
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        print(f"Motion display error: {error}", file=sys.stderr)
        return 1
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        if display is not None:
            try:
                display.poweroff()
            except OSError:
                pass
        if sensor is not None:
            sensor.deinit()
        if bus is not None:
            bus.deinit()


def message(display, first, second):
    from PIL import Image, ImageDraw
    image = Image.new("1", (128, 64))
    draw = ImageDraw.Draw(image)
    draw.text((4, 12), first, fill=1)
    draw.text((4, 32), second, fill=1)
    display.image(image)
    display.show()


if __name__ == "__main__":
    sys.exit(main())
