"""The kitchen table from above, with the sun falling through the boards of a barn. Eggs and boxes get laid on it.

    python table.py out.png [pixels per metre] [samples]
"""

import sys

import numpy as np

import straw
from stage import lamp, plain, scene, screen, shoot_flat, sun
from wood import Carpenter, wood

OUT = sys.argv[1]
PIXELS = float(sys.argv[2]) if len(sys.argv) > 2 else 1600
SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 64
SIZE = 0.75  # half of the table that is in the picture

scene(SAMPLES, sky=(0.62, 0.74, 0.95), sky_power=0.55, exposure=0.15)
shop = Carpenter(11)
oak = wood("oak", "#3a2110", "#7d4d29", "#ad7843", "#8d562c", grain=0.8, rough=0.40, wear=0.4)
y = -SIZE - 0.1
while y < SIZE + 0.1:
    deep = shop.chance.uniform(0.135, 0.175)
    shop.board((shop.chance.uniform(-0.2, 0.2), y + deep / 2, -0.02), (2.4, deep - 0.0025, 0.04), oak, bevel=0.0035)
    y += deep

shop.board((0, 0, -0.06), (2.6, 2.0, 0.01), plain("gap", "#120a06", 0.9))

chance = np.random.default_rng(5)
edges = []
for corner, count in (((-0.72, 0.66), 60), ((0.70, 0.62), 40), ((-0.70, -0.70), 46), ((0.72, -0.66), 70)):
    for blade in straw.scattered(count, (-0.5, 0.5), (-0.5, 0.5), 0.012, len(edges), length=(0.05, 0.17), width=(0.0018, 0.0034)):
        spread = chance.normal(0, 0.11, 2)
        edges.append(((corner[0] + spread[0], corner[1] + spread[1], blade[0][2]), *blade[1:]))
edges += list(straw.scattered(16, (-SIZE, SIZE), (-SIZE, SIZE), 0.003, 77, length=(0.04, 0.10), width=(0.0018, 0.0030)))
straw.pile(edges)

way = np.array((0.62, -0.50, -0.60))
sun(way, 5.4, (1.0, 0.82, 0.56), soft=0.9)
lamp("AREA", (-1.5, 1.2, 1.8), (0, 0, 0), 26, (1.0, 0.94, 0.86), size=1.6)

# Boards between the sun and the table, a hand's width apart.
black = plain("black", "#000000")
lift = 1.6
drift = -way[:2] / way[2] * lift  # where the light is before it has travelled to the table
beside = np.array((way[1], -way[0])) / np.hypot(*way[:2])
along = np.array((way[0], way[1])) / np.hypot(*way[:2])
at = -1.6
while at < 1.6:
    wide = chance.uniform(0.15, 0.24)
    gap = chance.uniform(0.035, 0.085)
    corners = []
    for across, far in ((at, -4), (at + wide, -4), (at + wide, 4), (at, 4)):
        flat = beside * across + along * far - drift
        corners.append((flat[0], flat[1], lift))
    screen(corners, black)
    at += wide + gap

shoot_flat(OUT, -SIZE, SIZE, -SIZE, SIZE, PIXELS, down=True)
