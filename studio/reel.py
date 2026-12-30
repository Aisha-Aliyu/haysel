"""Packs the frames of a film into one file for the website. lib/reel.ts reads it.

    python reel.py out.reel quality width frame.png frame.png ...

The file is the length of a table (4 bytes), the table as JSON, then the pictures as AVIF. Every eighth picture comes
first, then every fourth and so on, so the whole film can play long before it has loaded completely.
"""

import io
import json
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image


def coarse_to_fine(count):
    order = [0, count - 1]
    for step in (8, 4, 2, 1):
        order += [i for i in range(0, count, step) if i not in order]
    return order


def main():
    out, quality, width, *paths = sys.argv[1:]
    width = int(width)

    def packed(path):
        with Image.open(path) as picture:
            picture = picture.convert("RGB")
            if picture.width != width:
                height = round(picture.height * width / picture.width / 2) * 2
                picture = picture.resize((width, height), Image.LANCZOS)
            file = io.BytesIO()
            picture.save(file, "AVIF", quality=int(quality), speed=3, subsampling="4:2:0")
            return picture.size, file.getvalue()

    with ThreadPoolExecutor(2) as pool:
        pictures = list(pool.map(packed, paths))
    (wide, high), _ = pictures[0]
    order = coarse_to_fine(len(pictures))
    table = {"type": "image/avif", "width": wide, "height": high, "count": len(pictures)}
    table["pictures"] = [[i, len(pictures[i][1])] for i in order]
    head = json.dumps(table, separators=(",", ":")).encode()
    with open(out, "wb") as file:
        file.write(struct.pack("<I", len(head)) + head)
        for i in order:
            file.write(pictures[i][1])
    total = sum(len(data) for _, data in pictures)
    print(f"{out}: {len(pictures)} pictures of {wide} x {high}, {total / 1e6:.2f} MB, {total / len(pictures) / 1000:.0f} kB each")


if __name__ == "__main__":
    main()
