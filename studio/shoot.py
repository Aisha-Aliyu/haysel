"""Photographs the products.

    python shoot.py yogurt plain|strawberry|blackcurrant|honey out.jpg [scale] [samples]   on the table of the dairy
    python shoot.py cut eggs|milk|butter|hay|plain|... out.png [scale] [samples]           for the shelf, cut out
    python shoot.py tray 3 2 out.png [scale] [samples]                                     an empty egg box from above
    python shoot.py cup tan out.png [scale] [samples]                                      one egg for that box
    python shoot.py egg tan out.png [scale] [samples]                                      one egg on its own
    python shoot.py tumble out_folder [scale] [samples]                                    an egg that turns once
    python shoot.py drip|tag out.png [scale] [samples]                                     milk over an edge, an ear tag
"""

import math
import os
import sys

import bpy
import numpy as np

import dairy
import goods
import jar
from stage import lamp, plain, put, scene, sun
from wood import Nodes, linear

WHAT = sys.argv[1]
given = sys.argv[2:]


def options(count):
    """The arguments of a job, then scale and samples."""
    rest = given[count:]
    return (*given[:count], float(rest[0]) if rest else 1.0, int(rest[1]) if len(rest) > 1 else 96)


def look_at(place, aim, lens, width, height, blur=None):
    data = bpy.data.cameras.new("camera")
    thing = put("camera", data)
    bpy.context.scene.camera = thing
    thing.location = place
    away = [a - b for a, b in zip(aim, place)]
    flat = math.hypot(away[0], away[1])
    thing.rotation_euler = (math.pi / 2 + math.atan2(away[2], flat), 0, -math.atan2(away[0], away[1]))
    data.lens = lens
    if blur:
        data.dof.use_dof, data.dof.aperture_fstop = True, blur
        data.dof.focus_distance = math.dist(place, aim) - 0.3
    size(width, height)


def level(width, height, middle, across, lift):
    """A camera without perspective, `lift` degrees above the table."""
    data = bpy.data.cameras.new("camera")
    thing = put("camera", data)
    bpy.context.scene.camera = thing
    a = math.radians(lift)
    thing.location = (0, -30 * math.cos(a), middle + 30 * math.sin(a))
    thing.rotation_euler = (math.pi / 2 - a, 0, 0)
    data.type, data.ortho_scale = "ORTHO", across * max(1, height / width)
    size(width, height)


def size(width, height):
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = round(width), round(height)


def save(path):
    render = bpy.context.scene.render
    clear = not path.endswith(".jpg")
    render.film_transparent = clear
    render.image_settings.file_format = "PNG" if clear else "JPEG"
    render.image_settings.color_mode = "RGBA" if clear else "RGB"
    render.image_settings.quality = 96
    render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print("made", path, flush=True)


def catch_shadows():
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.is_shadow_catcher = True


def daylight():
    """The light of all cut out pictures: the sun on the left, the sky everywhere, a little rim from behind."""
    sun((0.62, 0.62, -0.62), 3.6, (1.0, 0.90, 0.74), soft=5)
    lamp("AREA", (-7, -7, 9), (0, 0, 0.6), 1500, (1.0, 0.96, 0.90), size=6)
    lamp("AREA", (7, 5, 6), (0, 0, 0.8), 1100, (1.0, 0.95, 0.88), size=4)


WALLS = {"plain": "#2f7196", "strawberry": "#18502c", "blackcurrant": "#dd8410", "honey": "#7d2212"}

if WHAT == "yogurt":
    flavour, path, scale, samples = options(2)
    scene(samples, sky=(0.55, 0.72, 0.86), sky_power=0.14, exposure=0.32)
    dairy.room(WALLS[flavour], milk_churn=False)
    dairy.lights()
    goods.yogurt(flavour)
    if flavour == "strawberry":
        for place, big, tilt in (
            ((-0.72, -0.38, 0.165), 1.0, (1.42, 0.0, 0.7)),
            ((-0.36, -0.72, 0.160), 0.95, (1.38, 0.2, -0.5)),
            ((0.70, -0.46, 0.165), 1.0, (1.45, 0.0, -0.9)),
            ((-1.02, 0.18, 0.165), 1.05, (1.40, 0.0, 1.6)),
        ):
            goods.strawberry(place, big, tilt)
    elif flavour == "blackcurrant":
        goods.currants()
    elif flavour == "honey":
        goods.honey(dairy.oak())
    else:
        goods.oats()
    look_at((-0.55, -9.4, 2.7), (-0.03, 0, 0.66), 140, 1080 * scale, 1350 * scale, blur=0.55)
    save(path)
elif WHAT == "cut":
    name, path, scale, samples = options(2)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.45, exposure=0.12)
    daylight()
    catch_shadows()
    make, width, height, middle, across, lift = {
        "eggs": (goods.six, 1080, 640, 0.27, 2.35, 18),
        "milk": (goods.bottle, 760, 1400, 1.19, 1.42, 9),
        "butter": (goods.butter, 900, 520, 0.24, 1.75, 14),
        "hay": (goods.bale, 1300, 800, 0.52, 2.75, 11),
    }.get(name) or (lambda: goods.yogurt(name), 800, 760, 0.53, 1.34, 9)
    make()
    level(width * scale, height * scale, middle, across, lift)
    save(path)
elif WHAT == "tray":
    across, along, path, scale, samples = options(3)
    across, along = int(across), int(along)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.5, exposure=0.3)
    daylight()
    catch_shadows()
    goods.tray(across, along)
    wide = across * goods.CUP + 0.80
    high = along * goods.CUP * math.sin(math.radians(52)) + 0.95
    level(wide * 560 * scale, high * 560 * scale, 0.12, wide, 52)
    if high > wide:
        bpy.context.scene.camera.data.ortho_scale = high
    save(path)
elif WHAT == "cup":
    name, path, scale, samples = options(2)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.5, exposure=0.3)
    daylight()
    goods.tray(3, 3, 0.012).is_holdout = True
    goods.laid(name, 1, 1, 3, 3, 0.4)
    level(0.60 * 560 * scale, 0.66 * 560 * scale, 0.30, 0.60, 52)
    save(path)
elif WHAT == "egg":
    name, path, scale, samples = options(2)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.5, exposure=0.2)
    daylight()
    catch_shadows()
    one = goods.egg(name)
    one.location.z, one.rotation_euler = 0.285, (0, 0.09, 0.4)
    level(520 * scale, 560 * scale, 0.25, 0.80, 8)
    save(path)
elif WHAT == "tumble":
    folder, scale, samples = options(1)
    os.makedirs(folder, exist_ok=True)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.5, exposure=0.3)
    daylight()
    turning = goods.egg("tan")
    level(440 * scale, 440 * scale, 0, 0.66, 0)
    for i in range(24):
        turning.rotation_euler = (0, -math.tau * i / 24, 0.35)
        save(f"{folder}/{i:02d}.png")
elif WHAT == "drip":
    path, scale, samples = options(1)
    scene(samples, sky=(0.55, 0.72, 0.86), sky_power=0.30, exposure=0.30)
    chance = np.random.default_rng(12)
    wide = 15.0
    curve = bpy.data.curves.new("milk", "CURVE")
    curve.dimensions, curve.fill_mode, curve.extrude, curve.bevel_depth, curve.bevel_resolution = "2D", "BOTH", 0.03, 0.085, 8
    edge, x = [(-wide, 1.4)], -wide / 2 - 0.4
    edge.append((-wide, 0.42))
    while x < wide / 2 + 0.4:
        half, long, room = chance.uniform(0.10, 0.23), chance.choice((0.25, 0.45, 0.8, 1.25), p=(0.35, 0.3, 0.22, 0.13)), chance.uniform(0.20, 0.55)
        base = 0.42 + chance.uniform(-0.05, 0.05)
        for t in np.linspace(0, 1, 7)[1:]:
            edge.append((x + room * t, base + 0.10 * math.sin(math.pi * t)))
        x += room
        neck = half * 0.78
        for a, b in ((-neck, 0.25), (-neck * 0.92, 0.6), (-half, 0.86)):
            edge.append((x + half + a, base - long * b))
        for a in np.linspace(math.pi, math.tau, 9):
            edge.append((x + half + half * math.cos(a), base - long + half * math.sin(a) * 1.05))
        for a, b in ((half, 0.86), (neck * 0.92, 0.6), (neck, 0.25)):
            edge.append((x + half + a, base - long * b))
        x += 2 * half
    edge += [(wide, 0.42), (wide, 1.4)]
    line = curve.splines.new("BEZIER")
    line.bezier_points.add(len(edge) - 1)
    for point, at in zip(line.bezier_points, edge):
        point.co = (*at, 0)
        point.handle_left_type = point.handle_right_type = "AUTO"
    line.use_cyclic_u = True
    thing = put("milk", curve)
    thing.rotation_euler.x = math.pi / 2
    bpy.context.view_layer.objects.active = thing
    thing.select_set(True)
    bpy.ops.object.convert(target="MESH")
    thing = bpy.context.object
    remesh = thing.modifiers.new("remesh", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", 0.018, True
    soft = thing.modifiers.new("soft", "SMOOTH")
    soft.factor, soft.iterations = 0.6, 14
    thing.data.materials.append(goods.creamy("milk", "#fdf9ee", 0.12))
    lamp("AREA", (-6, -6, 6), (0, 0, 0), 1500, (1.0, 0.95, 0.86), size=3)
    lamp("AREA", (6, -2, 1), (0, 0, 0), 420, (0.85, 0.95, 1.0), size=2)
    level(2880 * scale, 460 * scale, -0.32, 14.0, 0)
    save(path)
elif WHAT == "tag":
    path, scale, samples = options(1)
    scene(samples, sky=(0.80, 0.88, 1.0), sky_power=0.6, exposure=0.4)
    curve = bpy.data.curves.new("tag", "CURVE")
    curve.dimensions, curve.fill_mode, curve.extrude, curve.bevel_depth, curve.bevel_resolution = "2D", "BOTH", 0.02, 0.018, 4
    half = [(0.0, 1.98), (0.17, 1.95), (0.28, 1.82), (0.29, 1.60), (0.34, 1.44), (0.52, 1.30), (0.82, 1.12), (0.93, 0.92), (0.95, 0.60), (0.95, 0.20), (0.92, 0.07), (0.80, 0.02), (0.40, 0.0), (0.0, 0.0)]
    outline = half + [(-x, z) for x, z in reversed(half[1:-1])]
    for points in (outline, [(0.075 * math.cos(math.tau * i / 12), 1.76 + 0.075 * math.sin(math.tau * i / 12)) for i in range(12)]):
        line = curve.splines.new("BEZIER")
        line.bezier_points.add(len(points) - 1)
        for point, at in zip(line.bezier_points, points):
            point.co = (*at, 0)
            point.handle_left_type = point.handle_right_type = "AUTO"
        line.use_cyclic_u = True
    n = Nodes("plastic")
    for socket, value in (("Base Color", linear("#ffc21a")), ("Roughness", 0.32), ("Coat Weight", 0.3), ("Subsurface Weight", 0.35), ("Subsurface Radius", (1, 0.6, 0.1)), ("Subsurface Scale", 0.04)):
        n.join(value, n.surface.inputs[socket])
    dents = n.new("TexNoise", n.new("TexCoord", out=3), Scale=1.6, Detail=2.0)
    n.join(n.new("Bump", Strength=0.25, Distance=0.06, Height=dents), n.surface.inputs["Normal"])
    curve.materials.append(n.material)
    tag = put("tag", curve)
    tag.rotation_euler = (math.pi / 2, 0, 0)
    tag.location.y = -0.10
    wall = bpy.data.meshes.new("wall")
    wall.from_pydata([(-9, 0, -9), (9, 0, -9), (9, 0, 9), (-9, 0, 9)], [], [(0, 1, 2, 3)])
    put("wall", wall).is_shadow_catcher = True
    sun((0.55, 0.65, -0.52), 3.4, (1.0, 0.90, 0.74), soft=4)
    lamp("AREA", (-5, -6, 5), (0, 0, 1), 900, (1.0, 0.96, 0.90), size=2.5)
    level(960 * scale, 1000 * scale, 0.96, 2.35, 0)
    save(path)
