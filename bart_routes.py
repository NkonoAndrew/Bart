"""Walking/driving route summaries from Google Routes API."""
import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from wifi_location import get_api_key

WALK_WARNING = "Walking routes may be missing sidewalks or pedestrian paths."


def route(lat, lon, station, mode):
    if mode not in {"WALK", "DRIVE"}:
        raise ValueError("Unsupported route mode")
    body = {
        "origin": {"location": {"latLng": {"latitude": lat, "longitude": lon}}},
        "destination": {"location": {"latLng": {
            "latitude": station["latitude"], "longitude": station["longitude"]}}},
        "travelMode": mode,
    }
    request = Request(
        "https://routes.googleapis.com/directions/v2:computeRoutes",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-Goog-Api-Key": get_api_key(),
                 "X-Goog-FieldMask": "routes.distanceMeters,routes.duration"}, method="POST",
    )
    try:
        with urlopen(request, timeout=25) as response:
            data = json.load(response)
    except HTTPError as error:
        code = error.code
        error.close()
        raise RuntimeError(f"Routes HTTP {code}: check API enablement, key restrictions, billing and quota.") from None
    except (URLError, TimeoutError):
        raise RuntimeError("Routes service unavailable; check internet access.") from None
    if not data.get("routes"):
        return None
    try:
        result = data["routes"][0]
        meters = float(result.get("distanceMeters", 0))
        duration = result.get("duration", "0s")
        if not isinstance(duration, str) or not duration.endswith("s"):
            raise ValueError
        seconds = float(duration[:-1])
        if not all(math.isfinite(x) and x >= 0 for x in (meters, seconds)):
            raise ValueError
    except (TypeError, KeyError, ValueError):
        raise RuntimeError("Routes service returned invalid distance or duration.") from None
    return {"miles": meters / 1609.344, "minutes": math.ceil(seconds / 60)}


def summary(label, result):
    return (f"{label}: {result['miles']:.1f}mi {result['minutes']}min"
            if result is not None else f"{label}: no route")


def map_link(lat, lon, station, mode):
    return "https://www.google.com/maps/dir/?" + urlencode({
        "api": "1", "origin": f"{lat},{lon}",
        "destination": f"{station['latitude']},{station['longitude']}",
        "travelmode": "walking" if mode == "WALK" else "driving"})
