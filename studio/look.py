"""A quick look at a pour: a contact sheet, and how much milk is in the room.

    python look.py poured_folder sheet.jpg
"""

import glob
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

import jar
from stream import Stream

POURED, SHEET = sys.argv[1:3]
WIDE, HIGH, ACROSS = 300, 480, 10
stream = Stream.load(f"{POURED}/stream.json")
frames = sorted(int(os.path.basename(path)[:4]) for path in glob.glob(f"{POURED}/*.npz"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = WIDE, HIGH
scene.world = bpy.data.worlds.new("sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.09, 0.04, 1)


def put(name, data):
    thing = bpy.data.objects.new(name, data)
    scene.collection.objects.link(thing)
    return thing


def material(colour, rough=0.2, clear=0.0):
    made = bpy.data.materials.new("m")
    made.use_nodes = True
    surface = made.node_tree.nodes["Principled BSDF"].inputs
    surface["Base Color"].default_value = (*colour, 1)
    surface["Roughness"].default_value = rough
    surface["Transmission Weight"].default_value = clear
    surface["IOR"].default_value = 1.2 if clear else 1.4
    return made


camera = put("camera", bpy.data.cameras.new("camera"))
camera.data.type, camera.data.ortho_scale = "ORTHO", 2.6
camera.location, camera.rotation_euler = (0, -6, 1.75), (math.pi / 2 - 0.11, 0, 0)
scene.camera = camera
for place, power in (((-3, -1.5, 3), 300), ((2.5, 2.5, 2), 260)):
    lamp = put("lamp", bpy.data.lights.new("lamp", "AREA"))
    lamp.data.energy, lamp.data.size, lamp.location = power, 1.5, place
    lamp.rotation_euler = (Vector((0, 0, 0.6)) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
jar.jar(material((1, 1, 1), 0, 1))
bpy.ops.mesh.primitive_plane_add(size=20)
bpy.context.object.data.materials.append(material((0.04, 0.10, 0.05), 0.4))
white = material((0.9, 0.88, 0.82))

tiles = []
for frame in frames:
    with np.load(f"{POURED}/{frame:04d}.npz") as surface:
        verts, tris = surface["verts"], surface["tris"]
    if len(tris):
        a, b, c = (verts[tris[:, i]] for i in range(3))
        volume = abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
        within = verts[(np.hypot(verts[:, 0], verts[:, 1]) < 0.3)]
        if frame % 6 == 0 or frame == frames[-1]:
            print(f"frame {frame:3d}  milk {volume:.3f}  top {np.median(within[within[:, 2] > 0.1][:, 2]) if len(within) else 0:.2f}", flush=True)
    if frame > 40 and frame % 3:
        continue
    parts = []
    for shape in ((verts.tolist(), tris.tolist()), stream.tube(frame, 3.4)):
        if shape and shape[1]:
            mesh = bpy.data.meshes.new("milk")
            mesh.from_pydata(shape[0], [], shape[1])
            mesh.shade_smooth()
            mesh.materials.append(white)
            parts.append(put("milk", mesh))
    scene.render.filepath = "/tmp/look.png"
    bpy.ops.render.render(write_still=True)
    tiles.append(Image.open("/tmp/look.png").convert("RGB"))
    for part in parts:
        bpy.data.objects.remove(part)
sheet = Image.new("RGB", (WIDE * ACROSS, HIGH * math.ceil(len(tiles) / ACROSS)))
for i, tile in enumerate(tiles):
    sheet.paste(tile, (i % ACROSS * WIDE, i // ACROSS * HIGH))
sheet.save(SHEET, quality=85)
