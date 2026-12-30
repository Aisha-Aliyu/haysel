"""The yogurt jar, turned on a lathe. One unit is ten centimetres, so the jar is 0.84 wide and 1.04 tall."""

import math

import bpy

RADIUS = 0.42
HEIGHT = 1.04
WALL = 0.026
FLOOR = 0.044
FULL = 0.80


def arc(x, z, r, start, end, steps=8):
    for i in range(steps):
        a = math.radians(start + (end - start) * i / (steps - 1))
        yield x + r * math.cos(a), z + r * math.sin(a)


def outside():
    yield 0.0, 0.0
    yield 0.34, 0.0
    yield from arc(RADIUS - 0.06, 0.06, 0.06, -80, 0)
    yield RADIUS, 0.82
    yield from arc(RADIUS - 0.07, 0.82, 0.07, 0, 62)
    for z in (0.905, 0.965):  # the thread for the lid
        yield 0.368, z
        yield 0.368, z + 0.020
        yield 0.378, z + 0.027
        yield 0.378, z + 0.040
        yield 0.368, z + 0.050
    yield from arc(0.353, HEIGHT - 0.015, 0.015, 0, 90)


def inside():
    yield 0.338, HEIGHT - 0.012
    yield 0.338, 0.905
    for x, z in arc(RADIUS - 0.07, 0.82, 0.07, 62, 0):
        yield x - WALL, z - 0.012
    yield RADIUS - WALL, 0.125
    yield from arc(RADIUS - WALL - 0.06, FLOOR + 0.061, 0.06, 0, -88)
    yield 0.0, FLOOR


def lathe(name, profile, steps=160, material=None):
    """Turns a list of (radius, height) around the upright axis."""
    profile = list(profile)
    verts, rings = [], []
    for r, z in profile:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0, 0, z))
        else:
            rings.append(list(range(len(verts), len(verts) + steps)))
            verts += [(r * math.cos(a), r * math.sin(a), z) for a in (math.tau * i / steps for i in range(steps))]
    faces = []
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            if len(low) == 1:
                faces.append((low[0], high[j], high[i]))
            elif len(high) == 1:
                faces.append((low[i], low[j], high[0]))
            else:
                faces.append((low[i], low[j], high[j], high[i]))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.shade_smooth()
    if material:
        mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def jar(material=None):
    return lathe("jar", [*outside(), *inside()], material=material)
