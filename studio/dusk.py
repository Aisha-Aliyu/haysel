"""Turns the first frame of the flight into the evening for the foot of the page.

    python dusk.py wide|tall frame.png name.png out.png

Both pictures come from flight/flight.py. The second one shows only the letters, so that they can light up.
"""

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

shape, source, name, out = sys.argv[1:5]
picture = Image.open(source).convert("RGB")
W, H = picture.size

# Where light comes from, as parts of the picture: left, top, right, bottom, how strong.
LIGHTS = {
    "wide": {
        "door": (0.4431, 0.4767, 0.4863, 0.5600),
        "windows": [
            (0.4050, 0.4989, 0.4125, 0.5244),
            (0.5175, 0.4989, 0.5244, 0.5244),
            (0.4619, 0.4222, 0.4681, 0.4411),
            (0.2413, 0.4289, 0.2481, 0.4433),
            (0.2419, 0.4633, 0.2488, 0.4811),
            (0.2738, 0.4578, 0.2769, 0.4767),
            (0.2819, 0.4178, 0.2844, 0.4322),
        ],
        "lamp": (0.4648, 0.4522),
        "horizon": 0.30,
    },
    "tall": {
        "door": (0.3241, 0.4776, 0.4574, 0.5599),
        "windows": [(0.2037, 0.4987, 0.2269, 0.5229), (0.5532, 0.4987, 0.5755, 0.5229), (0.3810, 0.4234, 0.4014, 0.4419)],
        "lamp": (0.3903, 0.4529),
        "horizon": 0.30,
    },
}[shape]


def linear(colour):
    c = np.array([int(colour[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def soft(mask, radius):
    """Blurs a mask by a part of the picture's width."""
    return np.asarray(Image.fromarray((mask * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius * W)), np.float32) / 255


def boxes(places, grow=0.0):
    mask = Image.new("L", (W * 2, H * 2))
    draw = ImageDraw.Draw(mask)
    for left, top, right, bottom in places:
        draw.rectangle([2 * W * left - grow, 2 * H * top - grow, 2 * W * right + grow, 2 * H * bottom + grow], fill=255)
    return np.asarray(mask.resize((W, H), Image.LANCZOS), np.float32) / 255


def smooth(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


day = np.asarray(picture, np.float32) / 255
y = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
x = np.ones((H, 1)) * np.linspace(0, 1, W)[None, :]
light = np.where(day <= 0.04045, day / 12.92, ((day + 0.055) / 1.055) ** 2.4)
grey = light @ (0.2126, 0.7152, 0.0722)
letters = np.asarray(Image.open(name).convert("L"), np.float32) / 255
letters = np.where(letters <= 0.04045, letters / 12.92, ((letters + 0.055) / 1.055) ** 2.4)

# Everything turns blue and dark, and keeps a little of its own colour.
base = 0.55 * light + 0.45 * grey[..., None]
night = base * (0.115, 0.135, 0.300) + 0.0025 * np.array((0.6, 0.8, 1.6))

# The sky keeps its clouds and its mist, but gets the colours of the last ten minutes of the day.
horizon = LIGHTS["horizon"]
steps = [(0.0, "#232a5c"), (0.30, "#57427f"), (0.58, "#b85a72"), (0.82, "#f28a4e"), (1.0, "#ffc562")]
glow = np.stack([np.interp(y / horizon, [s for s, _ in steps], [linear(c)[i] for _, c in steps]) for i in range(3)], -1)
glow *= (0.80 + 0.5 * np.exp(-(((x - 0.30) / 0.34) ** 2)))[..., None]
air = smooth(grey, 0.16, 0.50) * (1 - smooth(y, horizon * 0.98, horizon * 1.35)) * (1 - letters)
air = np.maximum(air, (1 - smooth(y, 0.10, 0.17)) * (1 - letters) * smooth(grey, 0.12, 0.3))
misty = (0.35 + 0.95 * grey / 0.62)[..., None]
night = night * (1 - air[..., None]) + glow * misty * 0.62 * air[..., None]

# The name lights up, like the sign of a fairground.
shade = np.clip(0.75 + 0.5 * (y / horizon), 0.7, 1.3)[..., None]
lit = linear("#ffb52e") * 1.02 * shade
night = night * (1 - letters[..., None]) + lit * letters[..., None]
size = 1 if shape == "wide" else 1.7
halo = soft(letters, 0.012 * size) * 0.12 + soft(letters, 0.045 * size) * 0.14
night = night + halo[..., None] * linear("#ff9a3c")

# Lamps inside the barn and the house.
warm = linear("#ffb347")
door = boxes([LIGHTS["door"]])
windows = boxes(LIGHTS["windows"], 1.0)
inside = light * (2.1, 1.25, 0.55) + 0.05 * warm
night = night * (1 - door[..., None]) + inside * door[..., None]
night = night * (1 - windows[..., None]) + windows[..., None] * warm * 0.95 * (0.35 + 0.65 * smooth(1 - grey, 0.55, 0.9))[..., None]
spill = soft(windows, 0.006) * 0.35 + soft(door, 0.010) * 0.25 + soft(windows, 0.02) * 0.25
night = night + spill[..., None] * warm * (0.12 + 1.2 * light)

# The light falls out of the door onto the gravel.
left, top, right, bottom = LIGHTS["door"]
wide = (right - left) / 2
down = (y - bottom) * H / W
reach = np.clip(down / 0.16, 0, 1)
beam = np.exp(-(((x - (left + right) / 2) / (wide * (1.0 + 2.6 * reach) + 1e-6)) ** 4)) * (down > -0.002) * (1 - reach) ** 1.6
beam = soft(beam, 0.004)
night = night + beam[..., None] * light * warm * 1.9
cx, cy = LIGHTS["lamp"]
lamp = np.exp(-(((x - cx) ** 2 + ((y - cy) * H / W) ** 2) / 0.018**2))
night = night + lamp[..., None] * warm * (0.10 + 0.8 * light)

night = night / (1 + 0.18 * night.max(-1, keepdims=True))
done = np.where(night <= 0.0031308, night * 12.92, 1.055 * np.maximum(night, 0) ** (1 / 2.4) - 0.055)
Image.fromarray((done.clip(0, 1) * 255).round().astype(np.uint8)).save(out)
print("made", out, W, "x", H)
