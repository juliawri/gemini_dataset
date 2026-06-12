import os
import hashlib
from collections import defaultdict
from pathlib import Path

IMAGES_DIR = Path(__file__).parent / "mapillary_images"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def find_and_remove_duplicates(dry_run=False):
    hash_to_files = defaultdict(list)

    all_files = sorted(IMAGES_DIR.rglob("*.jpg"))
    print(f"Scanning {len(all_files)} images...")

    for i, path in enumerate(all_files, 1):
        if i % 1000 == 0:
            print(f"  Hashed {i}/{len(all_files)}...")
        hash_to_files[md5(path)].append(path)

    duplicates = {h: paths for h, paths in hash_to_files.items() if len(paths) > 1}

    if not duplicates:
        print("No duplicate images found.")
        return

    total_dupes = sum(len(p) - 1 for p in duplicates.values())
    print(f"\nFound {len(duplicates)} duplicate groups ({total_dupes} redundant files):\n")

    removed = 0
    for h, paths in sorted(duplicates.items()):
        keeper = paths[0]
        to_remove = paths[1:]
        print(f"  Hash {h[:12]}... — keeping: {keeper.relative_to(IMAGES_DIR)}")
        for p in to_remove:
            print(f"    {'[dry-run] would remove' if dry_run else 'removing'}: {p.relative_to(IMAGES_DIR)}")
            if not dry_run:
                p.unlink()
                removed += 1

    # Remove any coord folders left empty after deletion
    if not dry_run:
        empty_dirs = [d for d in IMAGES_DIR.iterdir() if d.is_dir() and not any(d.iterdir())]
        for d in empty_dirs:
            print(f"  Removing empty folder: {d.name}")
            d.rmdir()
        print(f"\nDone. Removed {removed} duplicate files and {len(empty_dirs)} empty folders.")
    else:
        print(f"\nDry run complete. Would remove {total_dupes} files.")


if __name__ == "__main__":
    import sys
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        print("Running in dry-run mode (no files will be deleted)\n")
    find_and_remove_duplicates(dry_run=dry_run)
