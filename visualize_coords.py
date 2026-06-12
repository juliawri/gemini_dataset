import csv
import numpy as np
import matplotlib.pyplot as plt
from pyproj import Transformer
import contextily as ctx

INPUT_CSV  = "cleaned_coords.csv"
OUTPUT_PNG = "montreal_coords_map.png"
DPI        = 300
FIG_SIZE   = (24, 24)


def load_coords(path):
    lats, lons = [], []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lats.append(float(row["lat"]))
            lons.append(float(row["lon"]))
    return np.array(lats), np.array(lons)


def main():
    print(f"Reading {INPUT_CSV}...")
    lats, lons = load_coords(INPUT_CSV)
    print(f"Loaded {len(lats)} coordinates.")

    # Convert WGS-84 → Web Mercator (EPSG:3857) for contextily basemap
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    xs, ys = transformer.transform(lons, lats)

    fig, ax = plt.subplots(figsize=FIG_SIZE, dpi=DPI)

    ax.scatter(xs, ys, s=8, c="red", alpha=0.7, linewidths=0, zorder=3)

    # Pad the extent slightly so dots near the edge aren't clipped
    margin = 300  # metres in Web Mercator
    ax.set_xlim(xs.min() - margin, xs.max() + margin)
    ax.set_ylim(ys.min() - margin, ys.max() + margin)

    print("Fetching OpenStreetMap basemap tiles...")
    ctx.add_basemap(ax, source=ctx.providers.OpenStreetMap.Mapnik, zoom=14)

    ax.set_axis_off()
    plt.tight_layout(pad=0)

    print(f"Saving {OUTPUT_PNG}  ({DPI} dpi)...")
    plt.savefig(OUTPUT_PNG, dpi=DPI, bbox_inches="tight", pad_inches=0)
    print("Done.")


if __name__ == "__main__":
    main()
