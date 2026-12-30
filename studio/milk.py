"""The milk: it falls into the jar, the label goes round and the lid drops on. By then it is yogurt.

    python milk.py plate out.jpg [scale] [samples]
    python milk.py pour poured_folder out_folder first last [step] [scale] [samples]
    python milk.py close out_folder first last [step] [scale] [samples]

The plate is the whole set without the jar, wide enough for a computer. All other frames show only the part around
the jar and fit exactly onto the plate, so the same frames serve phones and computers.
"""

import math
import os
import sys

import bpy
import numpy as np

import dairy
import goods
import jar
from stage import put, scene
from stream import Stream, ease

WHAT = sys.argv[1]
rest = sys.argv[{"plate": 3, "pour": 6, "close": 5}[WHAT] :]
STEP = 1 if WHAT == "plate" else int((rest or ["1"]).pop(0))
SCALE = float(rest[0]) if rest else 1.0
SAMPLES = int(rest[1]) if len(rest) > 1 else 96

# What the camera sees where the jar stands.
LEFT, RIGHT, LOW, HIGH = -3.70, 1.90, -0.45, 2.93
FROM, TO = -1.25, 0.65  # the part that moves
PIXELS = 1920 / (HIGH - LOW)

shot = scene(SAMPLES, sky=(0.55, 0.72, 0.86), sky_power=0.12, exposure=0.30)
shot.cycles.max_bounces = shot.cycles.transmission_bounces = shot.cycles.transparent_max_bounces = 12
render = shot.render
render.resolution_x = round((RIGHT - LEFT) * PIXELS * SCALE)
render.resolution_y = round((HIGH - LOW) * PIXELS * SCALE)
render.image_settings.quality = 96


def camera():
    data = bpy.data.cameras.new("camera")
    thing = put("camera", data)
    shot.camera = thing
    away, height = 11.0, 2.15
    thing.location = (-0.30, -away, height)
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


def around_the_jar():
    render.use_border = render.use_crop_to_border = True
    render.border_min_x, render.border_max_x = (FROM - LEFT) / (RIGHT - LEFT), (TO - LEFT) / (RIGHT - LEFT)
    render.border_min_y, render.border_max_y = 0, 1


def take(folder, frame):
    render.filepath = f"{folder}/{frame:04d}.png"
    bpy.ops.render.render(write_still=True)
    print("frame", frame, flush=True)


LANDS = 9  # the first milk reaches the bottom
FULL = 0.755  # where it stands when it has calmed down


def level(stream, frame):
    """How high the jar is filled: as much milk as has come out of the spout by now, all of it lying still."""
    came = [max(0.0, stream.thickness(f - 6)) ** 2 if f > LANDS else 0.0 for f in range(round(stream.ends) + 8)]
    return jar.FLOOR + (FULL - jar.FLOOR) * sum(came[: max(0, frame + 1)]) / sum(came)


def heart(stream, frame, material):
    """The milk that already lies in the jar.

    A fast stream climbs up the glass before it sinks back, so the solver shows a jar that is wet everywhere and hollow
    inside. Here is the milk that belongs in it. The solver's milk splashes on top.
    """
    height = level(stream, frame)
    if height < jar.FLOOR + 0.012:
        return None
    radius, low = jar.RADIUS - jar.WALL + 0.0015, jar.FLOOR + 0.0005
    rings, sides = 14, 90
    wild = 0.030 * ease((stream.ends + 14 - frame) / 16) * min(1.0, (height - jar.FLOOR) / 0.2)

    def top(r, a):
        wave = math.sin(3 * a + frame * 0.9) * math.sin(9 * r + frame * 0.7) + 0.5 * math.sin(7 * a - frame * 1.1)
        return height + wild * wave * (r / radius)

    points, faces = [(0.0, 0.0, height)], []
    for i in range(rings):
        r = radius * (i + 1) / rings
        for j in range(sides):
            a = math.tau * j / sides
            points.append((r * math.cos(a), r * math.sin(a), top(r, a)))
    # The outside follows the round foot of the jar, but never rises above the milk.
    for r, z in reversed(list(jar.arc(radius - 0.06, low + 0.06, 0.06, -88, 0))):
        for j in range(sides):
            a = math.tau * j / sides
            points.append((r * math.cos(a), r * math.sin(a), min(z, top(radius, a) - 0.001)))
    layers = (len(points) - 1) // sides
    faces += [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for i in range(layers - 1):
        a, b = 1 + i * sides, 1 + (i + 1) * sides
        faces += [(a + j, b + j, b + (j + 1) % sides, a + (j + 1) % sides) for j in range(sides)]
    points.append((0.0, 0.0, low))
    last = 1 + (layers - 1) * sides
    faces += [(len(points) - 1, last + (j + 1) % sides, last + j) for j in range(sides)]
    return show(points, faces, material, "heart")


def tidy(verts):
    """Pulls the milk at the glass a hair's breadth inwards. There the heart is what one sees."""
    r = np.hypot(verts[:, 0], verts[:, 1])
    inside = (r < jar.RADIUS - 0.004) & (verts[:, 2] < 0.80)
    verts = verts.copy()
    verts[:, :2] *= np.where(inside, np.minimum(1, (jar.RADIUS - jar.WALL - 0.004) / np.maximum(r, 1e-6)), 1)[:, None]
    return verts


def pour(poured, folder, first, last):
    jar.jar(goods.glass())
    white = goods.creamy("milk", "#fdf9ee", 0.16)
    stream = Stream.load(f"{poured}/stream.json")
    for frame in range(first, last + 1, STEP):
        parts = []
        path = f"{poured}/{frame:04d}.npz"
        if os.path.exists(path):
            with np.load(path) as surface:
                if len(surface["tris"]):
                    parts.append(show(tidy(surface["verts"]).tolist(), surface["tris"].tolist(), white, "milk"))
        lying = heart(stream, frame, white)
        if lying:
            parts.append(lying)
        above = stream.tube(frame, HIGH + 0.5)
        if above:
            parts.append(show(*above, white, "stream"))
        take(folder, frame + 100)
        for part in parts:
            bpy.data.objects.remove(part)


def close(folder, first, last):
    """Twenty frames: the label rolls on during the first ten, then the lid drops and turns shut."""
    jar.jar(goods.glass())
    goods.filling(1.0, goods.creamy("yogurt", "#fdf9ee", 0.3))
    for frame in range(first, last + 1, STEP):
        parts = []
        if frame > 0:
            shown = max(0.03, ease(frame / 10))
            parts.append(goods.wrapped("plain", jar.RADIUS + 0.003, 0.135, 0.80, math.radians(172), shown))
        if frame > 8:
            fall = (frame - 8) / 7
            high = 2.1 * max(0.0, 1 - fall**2) if fall < 1 else 0.05 * math.sin(math.pi * min(1.0, fall - 1) * 1.4) * (2 - fall)
            parts.append(goods.lid(0.905 + max(0.0, high), 1.2 * (1 - ease((frame - 8) / 12))))
        take(folder, frame)
        for part in parts:
            bpy.data.objects.remove(part)


dairy.room()
dairy.lights()
camera()
if WHAT == "plate":
    render.image_settings.file_format = "JPEG"
    render.filepath = os.path.abspath(sys.argv[2])
    bpy.ops.render.render(write_still=True)
else:
    around_the_jar()
    out = os.path.abspath(sys.argv[3 if WHAT == "pour" else 2])
    os.makedirs(out, exist_ok=True)
    if WHAT == "pour":
        pour(os.path.abspath(sys.argv[2]), out, int(sys.argv[4]), int(sys.argv[5]))
    else:
        close(out, int(sys.argv[3]), int(sys.argv[4]))
