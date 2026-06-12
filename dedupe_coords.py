import csv
import sys


def dedupe_coords(input_csv="montreal_coords.csv", output_csv=None):
    if output_csv is None:
        output_csv = input_csv

    with open(input_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    before = len(rows)
    seen = set()
    deduped = []
    for row in rows:
        key = (row["lat"], row["lon"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["lat", "lon"])
        writer.writeheader()
        writer.writerows(deduped)

    print(f"Before: {before}  After: {len(deduped)}  Removed: {before - len(deduped)}")
    print(f"Saved to {output_csv}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 0:
        dedupe_coords()
    elif len(args) == 1:
        dedupe_coords(input_csv=args[0])
    else:
        dedupe_coords(input_csv=args[0], output_csv=args[1])
