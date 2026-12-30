"""The dairy: a painted wall, an oak table and morning light through a window. One unit is ten centimetres."""

import math

import bpy
from mathutils import Vector

import jar
from stage import lamp, plain, put
from wood import Carpenter, wood

BACK = 2.88  # where the wall stands


def oak():
    return wood("oak", "#3f2614", "#8a5a30", "#c08a50", "#a56a34", grain=0.55, rough=0.42, scale=0.32, wear=0.35)


def churn(x, y, size, material):
    """A milk churn, out of focus behind the jar."""
    profile = [(0, 0), (0.95, 0), (1.0, 0.05), (1.0, 0.16), (0.96, 0.2), (0.96, 1.9), (1.0, 1.95), (0.98, 2.02)]
    profile += [(0.96 - 0.42 * (0.5 - 0.5 * math.cos(math.pi * i / 10)), 2.02 + 0.5 * i / 10) for i in range(1, 11)]
    profile += [(0.54, 2.75), (0.66, 2.8), (0.66, 2.9), (0.5, 2.98), (0.2, 3.02), (0, 3.02)]
    thing = jar.lathe("churn", [(r * size, z * size) for r, z in profile], material=material)
    thing.location = (x, y, 0)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.26 * size, minor_radius=0.04 * size, rotation=(math.pi / 2, 0, 0))
        handle = bpy.context.object
        handle.location = (x + side * 0.86 * size, y, 2.35 * size)
        handle.data.materials.append(material)


def room(colour="#1a5230", milk_churn=True):
    shop = Carpenter(3)
    table = oak()
    painted = wood("painted", "#241c14", "#4a3a2a", "#74604a", "#5c4632", grain=0.7, rough=0.40, scale=0.30, paint=(colour, 0.70))
    y = -4.6
    for deep in (1.52, 1.34, 1.6, 1.42, 1.5):
        shop.board((-1, y + deep / 2, -0.16), (22, deep - 0.012, 0.32), table, bevel=0.018)
        y += deep
    back = BACK
    x = -9.0
    while x < 9:
        width = 0.98
        shop.board((x + width / 2, back, 3.2), (width - 0.012, 0.12, 7.4), painted, bevel=0.022)
        x += width
    shop.board((0, back - 0.10, 0.13), (20, 0.10, 0.26), painted, bevel=0.02)
    if milk_churn:
        churn(1.95, back - 1.15, 0.92, plain("tin", "#c9ccc9", 0.28, 1.0))


def lights():
    lamp("AREA", (-5.4, -3.4, 4.8), (0, 0, 0.8), 1450, (1.0, 0.94, 0.84), size=2.6)
    lamp("AREA", (3.6, 0.6, 3.6), (0, 0, 0.7), 620, (1.0, 0.90, 0.74), size=1.3)
    lamp("AREA", (2.4, -7.0, 2.2), (0, 0, 0.8), 130, (0.80, 0.92, 1.0), size=3.5)
    # the low sun comes through a window on the left and draws the panes on the wall
    way = Vector((0.90, 0.36, -0.25)).normalized()
    lamp("SUN", tuple(-way * 12), (0, 0, 0), 9.0, (1.0, 0.80, 0.52), angle=math.radians(1.1))
    middle = Vector((-0.4, 2.8, 1.75)) - way * 7.2
    shade = plain("shade", "#000000")
    beside, above = Vector((-way.y, way.x, 0)).normalized(), Vector((0, 0, 1))

    def slat(across, up, wide, high):
        thing = put("slat", bpy.data.meshes.new("slat"))
        corners = ((-wide, -high), (wide, -high), (wide, high), (-wide, high))
        thing.data.from_pydata([tuple(middle + beside * (across + a / 2) + above * (up + b / 2)) for a, b in corners], [], [(0, 1, 2, 3)])
        thing.data.materials.append(shade)
        thing.visible_camera = thing.visible_glossy = thing.visible_transmission = False

    wide, high = 1.15, 1.9
    slat(-6 - wide / 2, 0, 12, 24)
    slat(6 + wide / 2, 0, 12, 24)
    slat(0, 6 + high / 2, 12, 12)
    slat(0, -6 - high / 2, 12, 12)
    slat(0, 0, 0.07, high)
    for up in (-high / 6, high / 6):
        slat(0, up, wide, 0.07)
