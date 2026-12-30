"""Packs the frames of a film into two files for the website. lib/reel.ts reads it.

    python reel.py frames out_folder quality width frame.png frame.png ...    makes the pictures small (0 keeps the width)
    python reel.py pack out picture.avif picture.avif ...                     puts them into out.reel and out-rest.reel

The first file starts with the length of a table (4 bytes) and the table as JSON. Then comes every eighth picture, so
the whole film can already play. The second file has all others, again the coarse steps before the fine ones.
"""

import json
import os
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image


def coarse_to_fine(count):
    """Every eighth picture and the last one, then everything in between, coarse things first."""
    first = [*range(0, count, 8), *([count - 1] if (count - 1) % 8 else [])]
    rest = [i for step in (4, 2, 1) for i in range(0, count, step)]
    return first, [i for i in dict.fromkeys(rest) if i not in first]


def frames(folder, quality, width, *paths):
    os.makedirs(folder, exist_ok=True)

    def small(path):
        with Image.open(path) as picture:
            picture = picture.convert("RGB")
            wide = int(width) or picture.width
            if picture.width != wide:
                picture = picture.resize((wide, round(picture.height * wide / picture.width / 2) * 2), Image.LANCZOS)
            name = os.path.splitext(os.path.basename(path))[0]
            picture.save(f"{folder}/{name}.avif", quality=int(quality), speed=3, subsampling="4:2:0")

    with ThreadPoolExecutor() as pool:
        list(pool.map(small, paths))


def pack(out, *paths):
    pictures = [open(path, "rb").read() for path in paths]
    with Image.open(paths[0]) as one:
        wide, high = one.size
    first, rest = coarse_to_fine(len(pictures))
    table = {"type": "image/avif", "width": wide, "height": high, "count": len(pictures)}
    table |= {name: [[i, len(pictures[i])] for i in some] for name, some in (("first", first), ("rest", rest))}
    head = json.dumps(table, separators=(",", ":")).encode()
    with open(f"{out}.reel", "wb") as file:
        file.write(struct.pack("<I", len(head)) + head + b"".join(pictures[i] for i in first))
    with open(f"{out}-rest.reel", "wb") as file:
        file.write(b"".join(pictures[i] for i in rest))
    size = [sum(len(pictures[i]) for i in some) / 1e6 for some in (first, rest)]
    print(f"{out}: {len(first)} + {len(rest)} pictures of {wide} x {high}, {size[0]:.2f} + {size[1]:.2f} MB")


if __name__ == "__main__":
    {"frames": frames, "pack": pack}[sys.argv[1]](*sys.argv[2:])
