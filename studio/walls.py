"""Painted walls and the oak shelf of the shop.

    python walls.py red|stable|yellow|green|shelf|beam|straw|fringe out.png [pixels per metre] [samples]
"""

import math
import sys

import bpy
import numpy as np

import straw
from stage import lamp, plain, put, scene, shoot_flat, sun
from wood import Carpenter, Nodes, wood

WHAT, OUT = sys.argv[1:3]
PIXELS = float(sys.argv[3]) if len(sys.argv) > 3 else 600
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 64
shop = Carpenter(21)


def boards(material, width, left, right, high, thick=0.024, cover=None, joint=0.006):
    x = left
    while x < right:
        shop.board((x + width / 2, 0, high / 2), (width - joint, thick, high + 0.4), material, bevel=0.004)
        if cover:
            shop.board((x, -0.024, high / 2), (0.05, 0.022, high + 0.4), cover, bevel=0.003)
        x += width


def leaves(place, size, seed, thinner):
    """The shadow of a tree: a sheet with holes, in front of the sun. The tree gets thinner to the right."""
    n = Nodes("leaves")
    here = n.new("TexCoord", out=3)
    where = n.new("Mapping", here, Location=(seed, seed * 2.3, 0))
    big = n.new("TexNoise", where, Scale=1.7, Detail=2.0)
    small = n.new("TexVoronoi", where, Scale=9.0)
    dense = n.maths("ADD", n.maths("MULTIPLY", big, 1.5), n.maths("MULTIPLY", small, 0.55))
    dense = n.maths("SUBTRACT", dense, n.maths("MULTIPLY", n.new("SeparateXYZ", here), thinner))
    shadow = n.new("MixShader", n.maths("GREATER_THAN", dense, 0.98), n.new("BsdfTransparent"), n.new("BsdfDiffuse", Color=(0, 0, 0)))
    n.join(shadow, n.tree.nodes["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=size, location=place, rotation=(math.pi / 2, 0, -1.0))
    tree = bpy.context.object
    tree.data.materials.append(n.material)
    tree.visible_camera = tree.visible_glossy = tree.visible_diffuse = False


if WHAT == "red":
    scene(SAMPLES, sky=(0.66, 0.78, 1.0), sky_power=0.42, exposure=0.1)
    red = wood("red", "#3a1f16", "#6d4a38", "#a58468", "#7d5741", grain=0.8, rough=0.55, paint=("#b03a22", 0.63))
    boards(red, 0.235, -2.2, 2.2, 2.4, cover=red)
    sun((0.80, 0.52, -0.52), 4.6, (1.0, 0.83, 0.60), soft=0.8)
    leaves((-4.0, -1.9, 3.7), 3.6, 3.0, thinner=0.34)
    shoot_flat(OUT, -2.0, 2.0, 0.1, 2.35, PIXELS)
elif WHAT == "stable":
    # The same wall with a hole of 9 by 16. The cow looks out of it.
    scene(SAMPLES, sky=(0.66, 0.78, 1.0), sky_power=0.42, exposure=0.1)
    red = wood("red", "#3a1f16", "#6d4a38", "#a58468", "#7d5741", grain=0.8, rough=0.55, paint=("#b03a22", 0.63))
    high, half = 2.25, 2.25 * 9 / 16 / 2
    boards(red, 0.235, -5.2, -half - 0.12, high, cover=red)
    boards(red, 0.235, half + 0.10, 2.5, high, cover=red)
    for x in (-half - 0.055, half + 0.055):
        shop.board((x, -0.03, high / 2), (0.13, 0.09, high + 0.4), red, bevel=0.007)
    inside = put("inside", bpy.data.meshes.new("inside"))
    inside.data.from_pydata([(-half, 0.02, -0.3), (half, 0.02, -0.3), (half, 0.02, 2.6), (-half, 0.02, 2.6)], [], [(0, 1, 2, 3)])
    inside.is_shadow_catcher = True
    sun((0.80, 0.52, -0.52), 4.6, (1.0, 0.83, 0.60), soft=0.8)
    leaves((-6.4, -1.9, 3.7), 4.2, 3.0, thinner=0.30)
    shoot_flat(OUT, -4.9, 2.3, 0, high, PIXELS, clear=True)
elif WHAT == "yellow":
    scene(SAMPLES, sky=(0.95, 0.94, 0.92), sky_power=0.62, exposure=0.2)
    butter = wood("butter", "#6e4a20", "#a5783c", "#cda35e", "#a87c3c", grain=0.8, rough=0.55, paint=("#e58f14", 0.72))
    shop.board((0, 0.03, 0.8), (3.0, 0.01, 2.2), plain("gap", "#7a4a08", 0.9))
    boards(butter, 0.16, -1.4, 1.4, 1.6)
    lamp("AREA", (-2.4, -1.5, 2.2), (0.2, 0, 0.8), 95, (1.0, 0.93, 0.80), size=0.9)
    shoot_flat(OUT, -1.2, 1.2, 0.1, 1.5, PIXELS)
elif WHAT == "green":
    scene(SAMPLES, sky=(0.80, 0.90, 1.0), sky_power=0.36, exposure=0.15)
    green = wood("green", "#241c14", "#4a3a2a", "#74604a", "#5c4632", grain=0.8, rough=0.45, paint=("#1a5230", 0.72))
    boards(green, 0.16, -1.4, 1.4, 1.6)
    shop.board((0, 0.03, 0.8), (3.0, 0.01, 2.2), plain("gap", "#07140c", 0.9))
    lamp("AREA", (-2.4, -1.5, 2.2), (0.2, 0, 0.8), 95, (1.0, 0.93, 0.80), size=0.9)
    shoot_flat(OUT, -1.2, 1.2, 0.1, 1.5, PIXELS)
elif WHAT == "beam":
    scene(SAMPLES, sky=(0.66, 0.78, 1.0), sky_power=0.42, exposure=0.1)
    red = wood("red", "#3a1f16", "#6d4a38", "#a58468", "#7d5741", grain=0.8, rough=0.55, paint=("#b03a22", 0.63))
    shop.board((0, 0, 0), (3.4, 0.10, 0.11), red, bevel=0.008)
    sun((0.55, 0.62, -0.62), 4.6, (1.0, 0.83, 0.60), soft=0.8)
    shoot_flat(OUT, -1.2, 1.2, -0.06, 0.06, PIXELS, clear=True)
elif WHAT == "shelf":
    scene(SAMPLES, sky=(0.86, 0.90, 1.0), sky_power=0.7, exposure=0.2)
    oak = wood("oak", "#3b2210", "#855429", "#b98049", "#9a5f31", grain=0.7, rough=0.45, wear=0.35)
    lean = math.radians(9)  # the products are photographed from nine degrees above, so the shelf is too
    base = bpy.data.objects.new("base", None)
    bpy.context.scene.collection.objects.link(base)
    for i, (y, deep) in enumerate(((0.055, 0.11), (0.165, 0.11))):
        plank = shop.board((i * 0.3, y, -0.019), (3.4, deep - 0.002, 0.038), oak, bevel=0.004)
        plank.parent = base
    base.rotation_euler.x = lean
    lamp("AREA", (-1.6, -1.2, 1.7), (0, 0, 0), 34, (1.0, 0.92, 0.80), size=0.9)
    lamp("AREA", (1.6, -1.6, 0.8), (0, 0, 0), 9, (0.85, 0.93, 1.0), size=1.6)
    shoot_flat(OUT, -1.2, 1.2, -0.045, 0.045, PIXELS, clear=True)
elif WHAT == "straw":
    scene(SAMPLES, sky=(0.80, 0.86, 1.0), sky_power=0.45, exposure=0.2)
    chance = np.random.default_rng(8)
    blades = []
    for i in range(9000):
        x = chance.uniform(-1.3, 1.3)
        heap = 0.105 + 0.030 * math.sin(x * 5.1 + 1) + 0.022 * math.sin(x * 11.3)
        up = heap * chance.random() ** 0.6
        a = chance.normal(0, 0.55) if chance.random() < 0.8 else chance.uniform(-1.5, 1.5)
        way = (math.cos(a), chance.normal(0, 0.35), math.sin(a) * 0.8)
        blades.append(((x, chance.uniform(-0.06, 0.06) - up * 0.2, up - 0.03), way, chance.uniform(0.07, 0.26), chance.uniform(0.0022, 0.0045), chance.uniform(0, 0.02)))
    straw.pile(blades)
    back = put("back", bpy.data.meshes.new("back"))
    back.data.from_pydata([(-2, 0.05, -0.3), (2, 0.05, -0.3), (2, 0.05, 0.035), (-2, 0.05, 0.035)], [], [(0, 1, 2, 3)])
    back.data.materials.append(plain("deep", "#5c4417", 0.9))
    sun((0.70, 0.50, -0.62), 4.2, (1.0, 0.84, 0.60), soft=1.2)
    shoot_flat(OUT, -1.2, 1.2, -0.02, 0.26, PIXELS, clear=True)
elif WHAT == "fringe":
    scene(SAMPLES, sky=(0.62, 0.74, 0.95), sky_power=0.5, exposure=0.15)
    chance = np.random.default_rng(31)
    blades = []
    for i in range(5200):
        x = chance.uniform(-1.35, 1.35)
        thick = 0.052 + 0.020 * math.sin(x * 4.3 + 2) + 0.014 * math.sin(x * 10.7)
        y = chance.normal(0, thick)
        a = chance.normal(0, 0.8)
        lift = 0.004 + 0.05 * math.exp(-((y / thick) ** 2)) * chance.random()
        way = (math.cos(a), math.sin(a), chance.normal(0, 0.06))
        blades.append(((x, y, lift), way, chance.uniform(0.05, 0.20), chance.uniform(0.0020, 0.0040), chance.uniform(0, 0.012)))
    straw.pile(blades)
    bpy.ops.mesh.primitive_plane_add(size=8)
    bpy.context.object.is_shadow_catcher = True
    sun((0.62, -0.50, -0.60), 5.4, (1.0, 0.82, 0.56), soft=0.9)
    shoot_flat(OUT, -1.2, 1.2, -0.22, 0.22, PIXELS, down=True, clear=True)
