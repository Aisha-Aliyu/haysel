"""Packs the frames of a film into one file for the website. lib/reel.ts reads it.

    python reel.py frames out_folder quality width frame.png frame.png ...    makes the pictures small
    python reel.py pack out.reel picture.avif picture.avif ...                puts them into one file

The file is the length of a table (4 bytes), the table as JSON, then the pictures as AVIF. Every eighth picture comes
first, then every fourth and so on, so the whole film can play long before it has loaded completely.
"""

import json
import os
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image


def coarse_to_fine(count):
    order = [0, count - 1]
    for step in (8, 4, 2, 1):
        order += [i for i in range(0, count, step) if i not in order]
    return order


def frames(folder, quality, width, *paths):
    os.makedirs(folder, exist_ok=True)

    def small(path):
        with Image.open(path) as picture:
            picture = picture.convert("RGB")
            wide = int(width)
            if picture.width != wide:
                picture = picture.resize((wide, round(picture.height * wide / picture.width / 2) * 2), Image.LANCZOS)
            name = os.path.splitext(os.path.basename(path))[0]
            picture.save(f"{folder}/{name}.avif", quality=int(quality), speed=3, subsampling="4:2:0")

    with ThreadPoolExecutor() as pool:
        list(pool.map(small, paths))


def pack(out, *paths):
    pictures = [open(path, "rb").read() for path in paths]
    with Image.open(paths[0]) as first:
        wide, high = first.size
    order = coarse_to_fine(len(pictures))
    table = {"type": "image/avif", "width": wide, "height": high, "count": len(pictures)}
    table["pictures"] = [[i, len(pictures[i])] for i in order]
    head = json.dumps(table, separators=(",", ":")).encode()
    with open(out, "wb") as file:
        file.write(struct.pack("<I", len(head)) + head)
        for i in order:
            file.write(pictures[i])
    total = sum(map(len, pictures))
    print(f"{out}: {len(pictures)} pictures of {wide} x {high}, {total / 1e6:.2f} MB, {total / len(pictures) / 1000:.0f} kB each")


if __name__ == "__main__":
    {"frames": frames, "pack": pack}[sys.argv[1]](*sys.argv[2:])
