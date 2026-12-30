"""Loose straw: flat blades with a slight bend, each in its own shade of gold."""

import math

import bpy
import numpy as np

from stage import put
from wood import Nodes, linear

SHADES = ["#e9cf86", "#dcbd68", "#cba850", "#b9983f", "#f0dda6", "#cfae58", "#a98a3c", "#e2c777"]


def material():
    n = Nodes("straw")
    n.join(n.new("VertexColor", layer_name="shade"), n.surface.inputs["Base Color"])
    n.join(0.45, n.surface.inputs["Roughness"])
    n.join(0.35, n.surface.inputs["Specular IOR Level"])
    return n.material


def pile(blades, name="straw", seed=1):
    """`blades` is a list of (middle, direction, length, width, bend). Every blade is a folded strip."""
    chance = np.random.default_rng(seed)
    shades = np.array([linear(c) for c in SHADES])
    verts, faces, colours = [], [], []
    for middle, way, length, width, bend in blades:
        middle, way = np.asarray(middle, float), np.asarray(way, float)
        way = way / np.linalg.norm(way)
        side = np.cross(way, (0.13, 0.21, 0.97))
        side = side / (np.linalg.norm(side) + 1e-9)
        up = np.cross(side, way)
        shade = shades[chance.integers(len(shades))] * chance.uniform(0.7, 1.12)
        start = len(verts)
        steps = 5
        for i in range(steps):
            t = i / (steps - 1) * 2 - 1
            at = middle + way * t * length / 2 + up * bend * (1 - t * t)
            wide = width * (1 - 0.45 * max(0.0, abs(t) - 0.6))
            verts += [at - side * wide / 2, at + up * wide * 0.32, at + side * wide / 2]
        for i in range(steps - 1):
            a = start + i * 3
            faces += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
            colours += [shade] * 8
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    layer = mesh.color_attributes.new("shade", "FLOAT_COLOR", "CORNER")
    layer.data.foreach_set("color", np.c_[np.array(colours), np.ones(len(colours))].astype(np.float32).ravel())
    mesh.materials.append(material())
    return put(name, mesh)


def scattered(count, across, along, height, seed, length=(0.05, 0.22), width=(0.0022, 0.0045)):
    """Straw that has fallen on a flat place: `across` and `along` are ranges, `height` its lift per layer."""
    chance = np.random.default_rng(seed)
    for i in range(count):
        a = chance.uniform(0, math.tau)
        place = (chance.uniform(*across), chance.uniform(*along), 0.002 + height * chance.random())
        way = (math.cos(a), math.sin(a), chance.normal(0, 0.05))
        yield place, way, chance.uniform(*length), chance.uniform(*width), chance.uniform(0, 0.012)
