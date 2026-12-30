"""Turns the renders into the pictures of the website: the right size, as AVIF and as WebP.

    python pictures.py folder_with_renders ../public/pictures ../lib/pictures.json

Every picture keeps the name of its render. The sizes go into a list, so the website can keep a place free for a
picture before it has loaded.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

# name: (width on the website, quality)
PHOTOS = {
    "flight-wide": (1920, 54),
    "flight-tall": (1080, 54),
    "barn-wide": (2000, 58),
    "barn-tall": (998, 58),
    "dusk-wide": (1920, 54),
    "dusk-tall": (1080, 54),
    "table": (2200, 58),
    "yellow": (1800, 52),
    "green": (1800, 52),
    "cow": (810, 58),
    "dairy": (3180, 55),
    "jar": (810, 60),
    "scene-plain": (800, 60),
    "scene-strawberry": (800, 60),
    "scene-blackcurrant": (800, 60),
    "scene-honey": (800, 60),
}

# Pictures with a transparent background. The last number says over how much of the picture a shadow fades out before
# it would be cut off at the edge.
CUT_OUT = {
    "stable": (2880, 58, 0),
    "fringe": (2600, 56, 0),
    "straw": (2600, 56, 0),
    "beam": (2600, 58, 0),
    "shelf": (2600, 60, 0),
    "drip": (2600, 66, 0),
    "tray-6": (900, 64, 0.06),
    "tray-12": (1100, 64, 0.06),
    "tumble": (1200, 66, 0),
    "bag": (1500, 62, 0.09),
    "tag": (760, 66, 0.06),
    **{f"egg-{hen}": (160, 68, 0) for hen in ("tan", "blue", "olive", "white", "chocolate")},
    **{f"cup-{hen}": (240, 68, 0) for hen in ("tan", "blue", "olive", "white", "chocolate")},
    **{f"cut-{good}": (560, 66, 0.1) for good in ("eggs", "butter", "plain", "strawberry", "blackcurrant", "honey")},
    "cut-milk": (400, 66, 0.1),
    "cut-hay": (560, 60, 0.02),
}


def fade(picture, part):
    """Lets the shadow run out softly at the left, the right and the lower edge."""
    data = np.asarray(picture).astype(np.float32)
    high, wide = data.shape[:2]
    x, y = np.arange(wide) / wide, np.arange(high) / high
    sides = np.clip(np.minimum(x, 1 - x) / part, 0, 1)
    down = np.clip((1 - y) / (part * wide / high), 0, 1)
    soft = lambda t: t * t * (3 - 2 * t)  # noqa: E731
    data[..., 3] *= soft(sides)[None, :] * soft(down)[:, None]
    return Image.fromarray(data.round().astype(np.uint8), "RGBA")


def bare(picture):
    """Only the egg, without its shadow and without the empty space around it."""
    data = np.asarray(picture).astype(np.float32)
    data[..., 3] = np.clip((data[..., 3] - 236) / 18, 0, 1) * 255
    only = Image.fromarray(data.round().astype(np.uint8), "RGBA")
    return only.crop(only.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox())


def lift(picture):
    """An egg in its cup has a shadow as black as coal at its foot. The paper around it would throw some light there."""
    data = np.asarray(picture).astype(np.float32)
    solid = data[data[..., 3] > 250][:, :3]
    usual = np.median(solid, 0)
    part = np.clip((data[..., :3] @ (0.21, 0.72, 0.07)) / (0.85 * (usual @ (0.21, 0.72, 0.07))), 0, 1)[..., None]
    data[..., :3] += (usual * (0.60 + 0.25 * part) - data[..., :3]) * (1 - part)
    return Image.fromarray(data.clip(0, 255).round().astype(np.uint8), "RGBA")


def stand(picture):
    """Cuts the picture off just below the foot of the thing, so that everything stands on the shelf the same way."""
    solid = (np.asarray(picture)[..., 3] > 250).sum(1) > picture.width * 0.04
    foot = int(np.flatnonzero(solid)[-1])
    return picture.crop((0, 0, picture.width, min(picture.height, round(foot + picture.width * 0.012))))


def sheet(folder):
    """The egg that turns: 24 pictures in one, six in a row."""
    frames = [Image.open(f"{folder}/{i:02d}.png").convert("RGBA").resize((200, 200), Image.LANCZOS) for i in range(24)]
    whole = Image.new("RGBA", (1200, 800))
    for i, frame in enumerate(frames):
        whole.paste(frame, (i % 6 * 200, i // 6 * 200))
    return whole


def find(folder, name):
    for kind in ("png", "jpg"):
        if os.path.exists(f"{folder}/{name}.{kind}"):
            return Image.open(f"{folder}/{name}.{kind}")
    return sheet(f"{folder}/{name}") if os.path.isdir(f"{folder}/{name}") else None


def make(job):
    folder, out, name, width, quality, soft = job
    picture = find(folder, name)
    if picture is None:
        return name, None, 0
    picture = picture.convert("RGB" if soft is None else "RGBA")
    if soft:
        picture = fade(picture, soft)
    if name.startswith("egg-"):
        picture = bare(picture)
    if name.startswith("cup-"):
        picture = lift(picture)
    if name.startswith("cut-"):
        picture = stand(picture)
    if picture.width > width:
        picture = picture.resize((width, round(picture.height * width / picture.width)), Image.LANCZOS)
    picture.save(f"{out}/{name}.avif", quality=quality, speed=3)
    picture.save(f"{out}/{name}.webp", quality=quality + 20, method=6)
    return name, picture.size, os.path.getsize(f"{out}/{name}.avif")


def main():
    folder, out, sizes = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    jobs = [(folder, out, name, *how, None) for name, how in PHOTOS.items()]
    jobs += [(folder, out, name, *how) for name, how in CUT_OUT.items()]
    with ThreadPoolExecutor(2) as pool:
        made = list(pool.map(make, jobs))
    missing = [name for name, size, _ in made if size is None]
    if missing:
        print("There is no render of", ", ".join(missing))
    known = {name: list(size) for name, size, _ in made if size}
    with open(sizes, "w") as file:
        file.write("{\n" + ",\n".join(f'  "{name}": [{w}, {h}]' for name, (w, h) in known.items()) + "\n}\n")
    for name, size, weight in made:
        if size:
            print(f"{name:20} {size[0]:5} x {size[1]:<5} {weight / 1000:7.1f} kB")
    print(f"{sum(weight for *_, weight in made) / 1e6:.2f} MB of AVIF in all")


if __name__ == "__main__":
    main()
