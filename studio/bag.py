"""The order, packed: a paper bag with milk and yogurt in it, eggs and butter in front, and a tag with the number."""

import math

import bpy
import numpy as np

import goods
import straw
from stage import plain, put
from wood import Nodes, linear

WIDE, DEEP, HIGH = 2.25, 1.30, 2.45
AROUND = 2 * (WIDE + DEEP)


def noise(chance, count, across, along):
    """A few random soft waves, for paper that has been folded and carried."""
    waves = [(chance.uniform(0.6, across), chance.uniform(0.6, along), chance.uniform(0, 7), chance.uniform(0, 7)) for _ in range(count)]
    return lambda s, z: sum(np.sin(a * s + p) * np.sin(b * z + q + 0.6 * s) for a, b, p, q in waves) / count


def paper():
    """Where every point of the bag is. `s` runs around it from the left front edge, `z` goes up."""
    chance = np.random.default_rng(8)
    soft, fine = noise(chance, 5, 3.0, 3.0), noise(chance, 7, 11.0, 8.0)

    def place(s, z):
        s = np.mod(s, AROUND)
        up = z / HIGH
        half_x, half_y = WIDE / 2, DEEP / 2 * (1 + 0.05 * up**2)
        front, right, back = s < WIDE, (s >= WIDE) & (s < WIDE + DEEP), (s >= WIDE + DEEP) & (s < 2 * WIDE + DEEP)
        x = np.where(front, s - half_x, np.where(right, half_x, np.where(back, WIDE + DEEP + half_x - s, -half_x)))
        along = np.where(right, s - WIDE - DEEP / 2, np.where(front | back, 0, 2 * WIDE + DEEP + DEEP / 2 - s))
        y = np.where(front, -half_y, np.where(back, half_y, along / (DEEP / 2) * half_y))
        # The narrow sides fold inwards, more and more towards the top.
        fold = np.clip((up - 0.30) / 0.7, 0, 1) ** 1.3 * 0.12 * (1 - np.abs(along) / (DEEP / 2))
        x = x - np.where(right, fold, 0) + np.where(~(front | right | back), fold, 0)
        # Creases: one across, where the bag was folded flat, and the soft ones that every bag gets.
        crease = 0.020 * np.exp(-np.abs(z - 0.92) / 0.05)
        bulge = 0.045 * np.sin(math.pi * np.clip(up, 0, 1)) * np.where(front | back, np.cos(math.pi * x / WIDE), 0)
        out = bulge - crease + (0.030 * soft(s, z) + 0.013 * fine(s, z)) * np.clip(up * 3, 0, 1)
        x = x + np.where(right, out, np.where(front | back, 0, -out))
        y = y + np.where(front, -out, np.where(back, out, 0))
        return x, y, z

    return place


def sheet(name, s, z, place, material, lift=0.0):
    s, z = np.meshgrid(s, z)
    x, y, up = place(s, z)
    rows, columns = s.shape
    verts = np.stack([x, y - lift, np.broadcast_to(up, x.shape)], -1).reshape(-1, 3)
    i = np.arange((rows - 1) * (columns - 1))
    r, c = i // (columns - 1), i % (columns - 1)
    quads = np.stack([r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1, (r + 1) * columns + c], 1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], quads.tolist())
    uv = mesh.uv_layers.new(name="UVMap").data
    where = np.stack([(s - s.min()) / np.ptp(s), (z - z.min()) / np.ptp(z)], -1).reshape(-1, 2)
    uv.foreach_set("uv", where[quads.reshape(-1)].astype(np.float32).ravel())
    mesh.shade_smooth()
    mesh.materials.append(material)
    return put(name, mesh)


def kraft():
    n = Nodes("kraft")
    where = n.new("TexCoord", out=3)
    fibres = n.new("TexNoise", n.new("Mapping", where, Scale=(30, 30, 8)), Scale=3.0, Detail=8.0, Roughness=0.75)
    clouds = n.new("TexNoise", where, Scale=2.2, Detail=3.0)
    colour = n.ramp(clouds, (0.30, linear("#9c6530")), (0.70, linear("#b57c42")))
    colour = n.blend(n.maths("MULTIPLY", fibres, 0.5), colour, linear("#d2a06a"))
    n.join(colour, n.surface.inputs["Base Color"])
    n.join(0.82, n.surface.inputs["Roughness"])
    wrinkles = n.new("TexNoise", where, Scale=3.4, Detail=5.0, Roughness=0.55)
    first = n.new("Bump", Strength=0.35, Distance=0.05, Height=wrinkles)
    n.join(n.new("Bump", Strength=0.35, Distance=0.006, Height=fibres, Normal=first), n.surface.inputs["Normal"])
    return n.material


def moved(make, place, turn=0.0):
    """Runs one of the product models and puts all of its parts somewhere else."""
    before = set(bpy.data.objects)
    make()
    middle = put("group", None)
    for thing in set(bpy.data.objects) - before - {middle}:
        if thing.parent is None:
            thing.parent = middle
    middle.location, middle.rotation_euler = place, (0, 0, turn)


def packed():
    """The bag stands at an angle, so that the sun can reach its side."""
    moved(filled, (-0.10, 0.10, 0), 0.30)
    moved(goods.six, (1.30, -1.50, 0.005), 0.24)
    moved(goods.butter, (-1.22, -1.42, 0), 0.10)


def filled():
    place, brown = paper(), kraft()
    s = np.linspace(0, AROUND, 420)
    body = sheet("bag", s, np.linspace(0, HIGH, 150), place, brown)
    # The shop cuts paper bags with a zigzag blade.
    for v in body.data.vertices:
        if v.co.z > HIGH - 0.001:
            v.co.z += 0.022 * abs((v.index % 420) % 6 - 3) / 3
    thick = body.modifiers.new("thick", "SOLIDIFY")
    thick.thickness = 0.012
    sheet("stamp", np.linspace(0.34, 1.46, 90), np.linspace(0.50, 1.90, 110), place, goods.printed("stamp", 0.8), 0.004)

    moved(goods.bottle, (-0.50, 0.10, 1.00), -0.1)
    moved(lambda: goods.yogurt("strawberry"), (0.20, -0.16, 2.00), -0.12)
    moved(lambda: goods.yogurt("honey"), (0.74, 0.20, 2.10), -0.45)
    chance = np.random.default_rng(3)
    blades = []
    for _ in range(150):
        at = (chance.uniform(-0.95, 0.95), chance.uniform(-0.5, 0.5), HIGH + chance.uniform(-0.16, 0.10))
        blades.append((at, (chance.normal(), chance.normal(), chance.uniform(-0.2, 0.9)), chance.uniform(0.3, 0.75), chance.uniform(0.012, 0.022), chance.uniform(0, 0.08)))
    straw.pile(blades, seed=5)

    tag = goods.ear_tag("0412")
    tag.scale = (0.40, 0.40, 0.40)
    tag.location, tag.rotation_euler = (0.80, -DEEP / 2 - 0.075, 1.18), (math.pi / 2 - 0.05, 0.10, 0)
    string = bpy.data.curves.new("string", "CURVE")
    string.dimensions, string.bevel_depth, string.bevel_resolution = "3D", 0.013, 4
    front = -DEEP / 2
    goods.smooth_line(string, [(0.86, front - 0.10, 1.90), (0.80, front - 0.13, 2.15), (0.76, front - 0.09, HIGH + 0.02), (0.74, front + 0.12, HIGH - 0.10)])
    goods.smooth_line(string, [(0.86, front - 0.06, 1.90), (0.92, front - 0.11, 2.15), (0.93, front - 0.08, HIGH + 0.02), (0.90, front + 0.12, HIGH - 0.10)])
    string.materials.append(plain("string", "#b3291b", 0.8))
    put("string", string)
