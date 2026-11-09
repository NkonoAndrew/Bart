"""Wi-Fi positioning via NetworkManager and Google's Geolocation API."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

KEY_FILE = Path(__file__).resolve().parent / ".google-geolocation-key"


def parse_access_points(output):
    """Keep unique globally administered unicast BSSIDs; never transmit SSIDs."""
    points = {}
    for line in output.splitlines():
        mac = line.strip().upper()
        if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", mac):
            continue
        if int(mac[:2], 16) & 3 or mac == "00:00:00:00:00:00":
            continue
        if mac.startswith("00:00:5E:"):
            continue
        points[mac] = {"macAddress": mac}
    return list(points.values())


def scan_access_points():
    try:
        result = subprocess.run(
            ["nmcli", "--wait", "20", "--terse", "--escape", "no", "--fields",
             "BSSID", "device", "wifi", "list", "--rescan", "yes"],
            capture_output=True, text=True, timeout=30, check=True,
        )
    except FileNotFoundError:
        raise RuntimeError("Install network-manager to provide nmcli.") from None
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise RuntimeError("Wi-Fi scan failed. Check nmcli device status and Wi-Fi scan permissions.") from None
    points = parse_access_points(result.stdout)
    if len(points) < 2:
        raise RuntimeError("Fewer than two usable Wi-Fi access points found. "
                           "Move to better coverage or use configured coordinates.")
    return points


def get_api_key():
    key = os.environ.get("GOOGLE_GEOLOCATION_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
    if not key:
        raise RuntimeError("HUMAN ACTION: configure a Google Geolocation API key; "
                           "see README.md. Do not paste the key into chat.")
    return key


def locate():
    key = get_api_key()
    points = scan_access_points()
    request = Request(
        "https://www.googleapis.com/geolocation/v1/geolocate?" + urlencode({"key": key}),
        data=json.dumps({"considerIp": False, "wifiAccessPoints": points}).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            data = json.load(response)
    except HTTPError as error:
        # Do not print the exception URL: it contains the API key.
        hints = {400: "Invalid request.", 403: "Check API enablement, billing, and key restrictions.",
                 404: "Nearby access points could not be located.", 429: "Quota exceeded."}
        raise RuntimeError(f"Geolocation HTTP {error.code}: " + hints.get(error.code, "Service request failed.")) from None
    except (URLError, TimeoutError):
        raise RuntimeError("Cannot reach Google Geolocation; check internet access.") from None
    try:
        lat = float(data["location"]["lat"])
        lon = float(data["location"]["lng"])
        accuracy = float(data["accuracy"])
        if not (math.isfinite(lat) and -90 <= lat <= 90 and
                math.isfinite(lon) and -180 <= lon <= 180 and
                math.isfinite(accuracy) and accuracy >= 0):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("Geolocation returned an invalid location or accuracy radius.") from None
    return lat, lon, accuracy


if __name__ == "__main__":
    try:
        print(f"Found {len(scan_access_points())} usable access points. No location request sent.")
    except RuntimeError as error:
        raise SystemExit(str(error))
