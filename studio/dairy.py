"""The dairy: a painted wall, an oak table, the jar, and the milk that falls into it.

    python dairy.py plate out.png [scale] [samples]
    python dairy.py pour poured_folder out_folder first last [step] [scale] [samples]

The plate is the whole set without milk, wide enough for a computer. The pour frames show only the part
around the jar and fit exactly onto the plate, so the same frames serve phones and computers.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

import jar
from stream import Stream
from wood import Carpenter, Nodes, linear, wood

WHAT = sys.argv[1]
rest = sys.argv[3:] if WHAT == "plate" else sys.argv[6:]
STEP = 1 if WHAT == "plate" else int((rest or ["1"]).pop(0))
SCALE = float(rest[0]) if rest else 1.0
SAMPLES = int(rest[1]) if len(rest) > 1 else 96

# What the camera sees where the jar stands, in units of ten centimetres.
LEFT, RIGHT, LOW, HIGH = -3.70, 1.90, -0.45, 2.93
FROM, TO = -1.25, 0.65  # the part that moves
PIXELS = 1920 / (HIGH - LOW)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 12
scene.cycles.transmission_bounces = 12
scene.cycles.transparent_max_bounces = 12
scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
scene.view_settings.view_transform = "Filmic"
scene.view_settings.look = "High Contrast"
scene.view_settings.exposure = 0.35
scene.render.resolution_x = round((RIGHT - LEFT) * PIXELS * SCALE)
scene.render.resolution_y = round((HIGH - LOW) * PIXELS * SCALE)


def put(name, data):
    thing = bpy.data.objects.new(name, data)
    scene.collection.objects.link(thing)
    return thing


def plain(name, colour, rough=0.5, metal=0.0):
    n = Nodes(name)
    for socket, value in (("Base Color", linear(colour)), ("Roughness", rough), ("Metallic", metal)):
        n.join(value, n.surface.inputs[socket])
    return n.material


def glass():
    """Clear glass that lets light through to what stands behind it, instead of throwing a black shadow."""
    n = Nodes("glass")
    for socket, value in (("Base Color", (0.95, 0.985, 0.97)), ("Roughness", 0.015), ("Transmission Weight", 1.0), ("IOR", 1.46)):
        n.join(value, n.surface.inputs[socket])
    ray = n.tree.nodes.new("ShaderNodeLightPath")
    through = n.new("BsdfTransparent", Color=(0.96, 0.985, 0.975))
    soft = n.maths("MAXIMUM", ray.outputs["Is Shadow Ray"], ray.outputs["Is Diffuse Ray"])
    out = n.tree.nodes["Material Output"].inputs[0]
    n.join(n.new("MixShader", soft, n.surface.outputs[0], through), out)
    return n.material


def milk():
    n = Nodes("milk")
    for socket, value in (
        ("Base Color", linear("#fdf9ee")),
        ("Roughness", 0.16),
        ("Specular IOR Level", 0.5),
        ("Subsurface Weight", 1.0),
        ("Subsurface Radius", (1.0, 0.86, 0.66)),
        ("Subsurface Scale", 0.05),
        ("Coat Weight", 0.25),
        ("Coat Roughness", 0.05),
    ):
        n.join(value, n.surface.inputs[socket])
    return n.material


def light(kind, place, aim, power, colour, **settings):
    lamp = bpy.data.lights.new(kind, kind)
    lamp.energy, lamp.color = power, colour
    for key, value in settings.items():
        setattr(lamp, key, value)
    thing = put("light", lamp)
    thing.location = place
    thing.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    return thing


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


def room():
    shop = Carpenter(3)
    oak = wood("oak", "#3f2614", "#8a5a30", "#c08a50", "#a56a34", grain=0.55, rough=0.42, scale=0.32, wear=0.35)
    green = wood("green", "#241c14", "#4a3a2a", "#74604a", "#5c4632", grain=0.7, rough=0.40, scale=0.30, paint=("#1d5a34", 0.70))
    y = -4.6
    for deep in (1.52, 1.34, 1.6, 1.42, 1.5):
        shop.board((-1, y + deep / 2, -0.16), (22, deep - 0.012, 0.32), oak, bevel=0.018)
        y += deep
    back = y + 0.10
    x = -9.0
    while x < 9:
        width = 0.98
        shop.board((x + width / 2, back, 3.2), (width - 0.012, 0.12, 7.4), green, bevel=0.022)
        x += width
    shop.board((0, back - 0.10, 0.13), (20, 0.10, 0.26), green, bevel=0.02)
    churn(1.95, back - 1.15, 0.92, plain("tin", "#c9ccc9", 0.28, 1.0))


def lights():
    scene.world = bpy.data.worlds.new("morning")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value, sky.inputs[1].default_value = (0.55, 0.72, 0.86, 1), 0.20
    light("AREA", (-5.2, -4.2, 4.6), (0, 0, 0.8), 1500, (1.0, 0.95, 0.86), size=3.2)
    light("AREA", (3.6, 0.6, 3.6), (0, 0, 0.7), 620, (1.0, 0.90, 0.74), size=1.3)
    light("AREA", (2.4, -7.0, 2.2), (0, 0, 0.8), 260, (0.80, 0.92, 1.0), size=3.5)
    # the low sun comes through a window on the left and draws the panes on the wall
    way = Vector((0.90, 0.36, -0.25)).normalized()
    light("SUN", tuple(-way * 12), (0, 0, 0), 5.2, (1.0, 0.80, 0.52), angle=math.radians(1.1))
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


def camera():
    data = bpy.data.cameras.new("camera")
    thing = put("camera", data)
    scene.camera = thing
    away, height = 11.0, 2.15
    thing.location = ((LEFT + RIGHT) / 2 * 0 - 0.30, -away, height)
    thing.rotation_euler = (math.pi / 2, 0, 0)
    data.sensor_fit = "HORIZONTAL"
    wide = RIGHT - LEFT
    data.lens = data.sensor_width * away / wide
    data.shift_x = ((LEFT + RIGHT) / 2 + 0.30) / wide
    data.shift_y = ((LOW + HIGH) / 2 - height) / wide
    data.dof.use_dof = True
    data.dof.focus_distance = away - 0.25
    data.dof.aperture_fstop = 0.42


def show(verts, faces, material, name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.shade_smooth()
    mesh.materials.append(material)
    return put(name, mesh)


room()
lights()
camera()
jar.jar(glass())
if WHAT == "plate":
    scene.render.filepath = os.path.abspath(sys.argv[2])
    bpy.ops.render.render(write_still=True)
else:
    poured, out = os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    os.makedirs(out, exist_ok=True)
    white = milk()
    stream = Stream.load(f"{poured}/stream.json")
    render = scene.render
    render.use_border = render.use_crop_to_border = True
    render.border_min_x, render.border_max_x = (FROM - LEFT) / (RIGHT - LEFT), (TO - LEFT) / (RIGHT - LEFT)
    render.border_min_y, render.border_max_y = 0, 1
    for frame in range(int(sys.argv[4]), int(sys.argv[5]) + 1, STEP):
        parts = []
        path = f"{poured}/{frame:04d}.npz"
        if frame > 0 and os.path.exists(path):
            with np.load(path) as surface:
                if len(surface["tris"]):
                    parts.append(show(surface["verts"].tolist(), surface["tris"].tolist(), white, "milk"))
        above = stream.tube(frame, HIGH + 0.5)
        if above:
            parts.append(show(*above, white, "stream"))
        render.filepath = f"{out}/{frame + 100:04d}.png"
        bpy.ops.render.render(write_still=True)
        for part in parts:
            bpy.data.objects.remove(part)
        print("frame", frame, flush=True)
