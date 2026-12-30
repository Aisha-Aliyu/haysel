"""The front of the barn, built board by board for the end of the flight. The picture from the air is too small
for that: close to the doors one of its pixels would be as wide as a hand.

    python barn.py wall|left|right out.png [pixels per metre] [samples]

The measures come from the picture from the air: metres, x to the right, z up.
"""

import math
import sys

import bpy

from stage import lamp, plain, put, scene, shoot_flat, sun
from wood import Carpenter, wood

WHAT, OUT = sys.argv[1:3]
PIXELS = float(sys.argv[3]) if len(sys.argv) > 3 else 250
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 64

TOP = (-2.92, 8.06)
EAVES = ((-11.07, 3.46), (5.01, 3.52))
WALL = (-10.80, 4.86)
DOOR = (-4.87, -1.05, 4.16)
LEAVES = {"left": (-7.10, -4.94), "right": (-1.02, 1.14)}
LEAF = 4.27

scene(SAMPLES, sky_power=0.62, view="Standard")
shop = Carpenter()
grey = wood("grey", "#2b2725", "#5a524d", "#8d8178", "#7d5a3f")
batten = wood("batten", "#2f2a28", "#665c56", "#9a8d83", "#855f43")
pink = wood("pink", "#5b4033", "#a37c63", "#cba98d", "#b98a62", grain=0.9)
iron = plain("iron", "#262322", 0.45, 0.6)
sheet = plain("sheet", "#9aa3ac", 0.4, 0.7)
white = plain("white", "#dcd8cd", 0.5)
dark = plain("dark", "#0c0a09", 0.9)


def nail(x, y, z):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0065, segments=10, ring_count=6, location=(x, y, z))
    bpy.context.object.data.materials.append(iron)


def roof(x):
    a = EAVES[0] if x < TOP[0] else EAVES[1]
    return a[1] + (TOP[1] - a[1]) * (x - a[0]) / (TOP[0] - a[0])


def openings(x):
    """Heights that stay open at this place in the wall."""
    if DOOR[0] < x < DOOR[1]:
        yield 0.0, DOOR[2]
    if -3.24 < x < -2.60:
        yield 5.86, 6.84
    if -8.10 < x < -7.42 or 1.42 < x < 2.06:
        yield 1.82, 3.16


def pieces(x, top):
    low = 0.03
    for a, b in openings(x):
        if a > low:
            yield low, a
        low = b
    yield low, top


def wall():
    width = 0.235
    x = WALL[0]
    while x < WALL[1]:
        for low, high in pieces(x + width / 2, min(roof(x), roof(x + width)) + 0.10):
            joint = 3.42
            for a, b in ((low, joint), (joint, high)) if low < 1 < joint < high - 1 else ((low, high),):
                shop.board((x + width / 2, 0, (a + b) / 2), (width - 0.006, 0.026, b - a), grey)
        for low, high in pieces(x, roof(x) + 0.06):
            shop.board((x, -0.028, (low + high) / 2), (0.052, 0.024, high - low), batten, bevel=0.003)
            for i in range(int((high - low) / 0.78) + 1):
                z = low + 0.12 + i * 0.78 + shop.chance.uniform(-0.03, 0.03)
                if z < high - 0.05:
                    nail(x + shop.chance.uniform(-0.004, 0.004), -0.041, z)
        x += width
    for end in EAVES:  # the boards and the metal along the edge of the roof
        wide, high = TOP[0] - end[0], TOP[1] - end[1]
        turn = -math.atan2(high, wide) if wide > 0 else -math.atan2(-high, -wide)
        middle = ((end[0] + TOP[0]) / 2, (end[1] + TOP[1]) / 2)
        long = math.hypot(wide, high)
        shop.board((middle[0], -0.085, middle[1] - 0.02), (long + 0.05, 0.045, 0.24), grey, turn)
        shop.board((middle[0], -0.12, middle[1] + 0.105), (long + 0.12, 0.16, 0.035), sheet, turn)
    doorway = (DOOR[0] + DOOR[1]) / 2
    for x in (DOOR[0] - 0.02, DOOR[1] + 0.02):
        shop.board((x, -0.02, DOOR[2] / 2), (0.16, 0.10, DOOR[2]), grey, bevel=0.008)
    shop.board((doorway, -0.02, DOOR[2] + 0.09), (DOOR[1] - DOOR[0] + 0.30, 0.10, 0.20), grey, bevel=0.008)
    shop.board((doorway, -0.12, 4.44), (DOOR[1] - DOOR[0] + 4.66, 0.05, 0.10), iron)
    shop.board((doorway, -0.16, 4.52), (DOOR[1] - DOOR[0] + 4.80, 0.17, 0.03), iron)
    for left, right in ((-8.06, -7.45), (1.45, 2.04)):
        window(left, right, 1.86, 3.12)
    shop.board((-2.92, 0.08, 6.36), (0.62, 0.02, 1.0), dark)
    for x in (-3.24, -2.60):
        shop.board((x, -0.03, 6.36), (0.07, 0.06, 1.06), grey)
    for z in (5.86, 6.86):
        shop.board((-2.92, -0.03, z), (0.72, 0.06, 0.08), grey)
    shop.board((-2.95, -0.16, 5.56), (0.035, 0.32, 0.035), iron)
    shop.board((-2.95, -0.30, 5.50), (0.26, 0.26, 0.05), iron)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(-2.95, -0.30, 5.36))
    bpy.context.object.data.materials.append(plain("lamp", "#fff0c8", 0.3, glow=2.2))


def window(left, right, low, high):
    middle, half = (left + right) / 2, (low + high) / 2
    shop.board((middle, 0.05, half), (right - left + 0.4, 0.01, high - low + 0.2), dark)
    shop.board((middle, 0.03, half), (right - left, 0.01, high - low), plain("pane", "#27323a", 0.06))
    for x, thick in ((left, 0.055), (middle, 0.032), (right, 0.055)):
        shop.board((x, -0.02, half), (thick, 0.05, high - low), white)
    for z, thick in ((low, 0.055), (half, 0.032), (high, 0.055)):
        shop.board((middle, -0.022, z), (right - left + 0.05, 0.05, thick), white)
    shop.board((middle, -0.06, low - 0.05), (right - left + 0.22, 0.12, 0.05), white)


def leaf(side):
    left, right = LEAVES[side]
    boards, rail = 12, 0.19
    width = (right - left) / boards
    shop.board(((left + right) / 2, 0.03, LEAF / 2 + 0.03), (right - left - 0.02, 0.01, LEAF - 0.04), dark)
    for i in range(boards):
        shop.board((left + width * (i + 0.5), 0, LEAF / 2 + 0.03), (width - 0.007, 0.030, LEAF - 0.02), pink, bevel=0.005)
    for x in (left + rail / 2, right - rail / 2):
        shop.board((x, -0.036, LEAF / 2 + 0.03), (rail, 0.036, LEAF), pink, bevel=0.006)
    rails = (0.03 + rail / 2, 2.02, LEAF + 0.03 - rail / 2)
    for z in rails:
        shop.board(((left + right) / 2, -0.036, z), (right - left - 2 * rail - 0.006, 0.036, rail), pink, bevel=0.006)
        for i in range(boards):
            for up in (-0.05, 0.05):
                nail(left + width * (i + 0.5) + shop.chance.uniform(-0.02, 0.02), -0.055, z + up)
    near, far = left + rail + 0.03, right - rail - 0.03
    low, middle, high = rails
    gap = rail / 2 + 0.05
    first = ((near, high - gap), (far, middle + gap)) if side == "left" else ((near, middle + gap), (far, high - gap))
    crossed = ((near, low + gap), (far, middle - gap)), ((near, middle - gap), (far, low + gap))
    for (a, b), deep in zip((first, *crossed), (-0.035, -0.035, -0.046)):
        long, turn = math.dist(a, b), -math.atan2(b[1] - a[1], b[0] - a[0])
        shop.board(((a[0] + b[0]) / 2, deep, (a[1] + b[1]) / 2), (long, 0.034, 0.15), pink, turn, bevel=0.006)
    hinge, inward = (left, 1) if side == "left" else (right, -1)
    for z in (low, high):
        shop.board((hinge + inward * 0.42, -0.062, z), (0.84, 0.012, 0.07), iron, bevel=0.003)
    grip = right - 0.16 if side == "left" else left + 0.16
    bpy.ops.mesh.primitive_torus_add(location=(grip, -0.088, 1.62), rotation=(math.pi / 2, 0, 0), major_radius=0.055, minor_radius=0.009)
    bpy.context.object.data.materials.append(iron)
    shop.board((grip, -0.062, 1.68), (0.05, 0.01, 0.09), iron)


# The front lies in the shade. The low sun comes from the left and only brushes the boards.
sun((14, 2.6, -4), 3.4, (1.0, 0.80, 0.55), soft=2)
lamp("AREA", (-6, -14, 9), (-3, 0, 3), 1500, (1, 0.93, 0.82), size=9)
ground = put("ground", bpy.data.meshes.new("ground"))
ground.data.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 1, 0), (-30, 1, 0)], [], [(0, 1, 2, 3)])
ground.data.materials.append(plain("gravel", "#958c86", 0.9))
ground.visible_camera = False

if WHAT == "wall":
    wall()
    shoot_flat(OUT, -11.4, 5.4, -0.05, 8.45, PIXELS, clear=True)
else:
    leaf(WHAT)
    left, right = LEAVES[WHAT]
    shoot_flat(OUT, left - 0.04, right + 0.04, 0, LEAF + 0.10, PIXELS, clear=True)
