import requests
import polyline
import math
import random
import csv
import sys

from routing import haversine, sample_along_line, OTP_BASE_URL

DOWNTOWN_LAT = 45.5088
DOWNTOWN_LON = -73.5878
STOP_SEARCH_RADIUS = 2500  # metres around downtown
MAX_ORIGIN_DIST = 1000     # metres from destination stop
MIN_ORIGIN_DIST = 100      # avoid trivially short routes
TARGET_COORDS = 5000
SAMPLE_STEP = 20           # metres between sampled points
ROUTE_DATE = "2026-06-04"

OTP_STOPS_URL = "http://localhost:8080/otp/routers/default/index/stops"


def get_downtown_stops(lat=DOWNTOWN_LAT, lon=DOWNTOWN_LON, radius=STOP_SEARCH_RADIUS):
    params = {"lat": lat, "lon": lon, "radius": radius}
    resp = requests.get(OTP_STOPS_URL, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_all_stops():
    """Fetch every stop in the OTP graph (no location filter)."""
    resp = requests.get(OTP_STOPS_URL, timeout=30)
    resp.raise_for_status()
    return resp.json()


def downtown_weights(stops, center_lat=DOWNTOWN_LAT, center_lon=DOWNTOWN_LON):
    """Inverse-distance weights so stops closer to downtown are chosen more often."""
    weights = []
    for s in stops:
        d = haversine(center_lat, center_lon, s["lat"], s["lon"])
        weights.append(1.0 / (d + 1.0))
    return weights


def random_origin(dest_lat, dest_lon, max_dist=MAX_ORIGIN_DIST, min_dist=MIN_ORIGIN_DIST):
    """Random point at a distance in [min_dist, max_dist] metres from (dest_lat, dest_lon)."""
    R = 6371000
    d = random.uniform(min_dist, max_dist)
    theta = math.radians(random.uniform(0, 360))
    phi1 = math.radians(dest_lat)
    lam1 = math.radians(dest_lon)
    delta = d / R
    phi2 = math.asin(
        math.sin(phi1) * math.cos(delta) +
        math.cos(phi1) * math.sin(delta) * math.cos(theta)
    )
    lam2 = lam1 + math.atan2(
        math.sin(theta) * math.sin(delta) * math.cos(phi1),
        math.cos(delta) - math.sin(phi1) * math.sin(phi2)
    )
    return math.degrees(phi2), math.degrees(lam2)


def walk_polyline(from_lat, from_lon, to_lat, to_lon):
    """Return decoded coordinate list for a walk route from OTP."""
    params = {
        "fromPlace":      f"{from_lat},{from_lon}",
        "toPlace":        f"{to_lat},{to_lon}",
        "mode":           "WALK",
        "numItineraries": 1,
        "maxWalkDistance": 2000,
        "date":           ROUTE_DATE,
        "time":           "08:00am",
    }
    resp = requests.get(OTP_BASE_URL, params=params, timeout=15)
    resp.raise_for_status()
    itins = resp.json().get("plan", {}).get("itineraries", [])
    if not itins:
        return []
    coords = []
    for leg in itins[0].get("legs", []):
        geom = leg.get("legGeometry", {}).get("points")
        if geom:
            coords.extend(polyline.decode(geom))
    return coords


def generate_coordinates(output_csv="montreal_coords.csv", target=TARGET_COORDS,
                          append=False, downtown_bias=True):
    if downtown_bias:
        print("Fetching downtown stops from OTP...")
        stops = get_downtown_stops()
        if not stops:
            print("No stops returned — is the OTP server running?")
            sys.exit(1)
        print(f"Got {len(stops)} stops near downtown Montreal.")
        weights = downtown_weights(stops)
    else:
        print("Fetching all stops from OTP (no downtown bias)...")
        stops = get_all_stops()
        if not stops:
            print("No stops returned — is the OTP server running?")
            sys.exit(1)
        print(f"Got {len(stops)} stops across Montreal.")
        weights = None  # uniform

    total_written = 0
    route_num = 0
    file_mode = "a" if append else "w"

    with open(output_csv, file_mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not append:
            writer.writerow(["lat", "lon"])

        while total_written < target:
            dest = random.choices(stops, weights=weights, k=1)[0]
            orig_lat, orig_lon = random_origin(dest["lat"], dest["lon"])

            try:
                coords = walk_polyline(orig_lat, orig_lon, dest["lat"], dest["lon"])
            except requests.RequestException as exc:
                print(f"OTP error: {exc} — skipping")
                continue

            if len(coords) < 2:
                continue

            sampled = sample_along_line(coords, step=SAMPLE_STEP)
            for lat, lon in sampled:
                writer.writerow([f"{lat:.7f}", f"{lon:.7f}"])
                total_written += 1
                if total_written >= target:
                    break

            f.flush()
            route_num += 1
            print(f"Route {route_num}: dest={dest.get('name', '?')!r}  "
                  f"+{len(sampled)} pts → {total_written}/{target}")

    action = "Appended" if append else "Wrote"
    print(f"\n{action} {total_written} coordinates to {output_csv}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", default="montreal_coords.csv")
    parser.add_argument("--target", type=int, default=TARGET_COORDS)
    parser.add_argument("--append", action="store_true")
    parser.add_argument("--no-downtown-bias", dest="downtown_bias",
                        action="store_false", default=True)
    args = parser.parse_args()
    generate_coordinates(args.csv, target=args.target,
                         append=args.append, downtown_bias=args.downtown_bias)
