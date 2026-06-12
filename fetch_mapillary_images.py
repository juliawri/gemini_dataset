import os
import sys
import csv
import requests
from io import BytesIO
from PIL import Image

from mapillary_loading import pano_to_three_views

MAPILLARY_TOKEN = os.environ.get("MAPILLARY_TOKEN", "MLY|26321012380905674|7d34b0e855a44b0e2319f66699c7967e")
MAPILLARY_API   = "https://graph.mapillary.com/images"
SEARCH_RADIUS   = 10   # metres — skip if no image found within this distance
OUTPUT_DIR      = "mapillary_images"


def fetch_image_near(lat, lon, radius=SEARCH_RADIUS):
    """Return a PIL Image for the nearest Mapillary image within radius metres, or None."""
    if not MAPILLARY_TOKEN:
        raise RuntimeError("Set the MAPILLARY_TOKEN environment variable before running.")

    params = {
        "lat":          lat,
        "lng":          lon,
        "radius":       radius,
        "limit":        1,
        "fields":       "id,thumb_2048_url,geometry,is_pano",
        "access_token": MAPILLARY_TOKEN,
    }
    resp = requests.get(MAPILLARY_API, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json().get("data", [])
    if not data:
        return None

    url = data[0].get("thumb_2048_url")
    if not url:
        return None

    img_resp = requests.get(url, timeout=15)
    img_resp.raise_for_status()
    return Image.open(BytesIO(img_resp.content)).convert("RGB")


def find_start_index(rows, start_lat, start_lon):
    """Return the index of the first row matching start_lat/start_lon, or -1 if not found."""
    for i, row in enumerate(rows):
        if float(row["lat"]) == start_lat and float(row["lon"]) == start_lon:
            return i
    return -1


def process_csv(coords_csv="montreal_coords.csv", output_dir=OUTPUT_DIR, start_lat=None, start_lon=None):
    if not os.path.exists(coords_csv):
        print(f"CSV not found: {coords_csv}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    with open(coords_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    start_index = 0
    if start_lat is not None and start_lon is not None:
        start_index = find_start_index(rows, start_lat, start_lon)
        if start_index == -1:
            print(f"Start coordinate ({start_lat}, {start_lon}) not found in {coords_csv}")
            sys.exit(1)
        print(f"Resuming from row {start_index}: ({start_lat}, {start_lon})")

    rows = rows[start_index:]
    print(f"Processing {len(rows)} coordinates  (radius={SEARCH_RADIUS}m, output={output_dir})")
    saved = skipped = errors = 0

    for i, row in enumerate(rows):
        lat, lon = float(row["lat"]), float(row["lon"])

        try:
            img = fetch_image_near(lat, lon)
        except requests.RequestException as exc:
            print(f"[{i}] Mapillary error ({lat:.5f},{lon:.5f}): {exc}")
            errors += 1
            continue

        if img is None:
            skipped += 1
            continue

        views = pano_to_three_views(img)
        coord_dir = os.path.join(output_dir, f"{lat:.6f}_{lon:.6f}")
        os.makedirs(coord_dir, exist_ok=True)

        for name, view in zip(("left", "center", "right"), views):
            view.save(os.path.join(coord_dir, f"{name}.jpg"), "JPEG", quality=90)

        saved += 1
        if saved % 50 == 0 or (i + 1) % 500 == 0:
            print(f"[{i+1}/{len(rows)}] saved={saved}  skipped={skipped}  errors={errors}")

    print(f"\nFinished.  saved={saved}  skipped={skipped}  errors={errors}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", default="montreal_coords.csv")
    parser.add_argument("--start", metavar="LAT,LON",
                        help="Resume from this coordinate, e.g. --start 45.508823,-73.587412")
    args = parser.parse_args()

    start_lat = start_lon = None
    if args.start:
        try:
            start_lat, start_lon = [float(x) for x in args.start.split(",")]
        except ValueError:
            print("--start must be in LAT,LON format, e.g. --start 45.508823,-73.587412")
            sys.exit(1)

    process_csv(args.csv, start_lat=start_lat, start_lon=start_lon)
