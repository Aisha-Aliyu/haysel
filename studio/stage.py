"""What every set needs: a clean scene, lamps, a camera that looks straight at a wall or down at a table."""

import math
import os

import bpy
from mathutils import Vector

from wood import Nodes, linear


def scene(samples, sky=(0.72, 0.80, 0.95), sky_power=0.6, look="High Contrast", exposure=0.0, view="Filmic"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = bpy.context.scene
    made.render.engine = "CYCLES"
    made.cycles.samples = samples
    made.cycles.use_denoising = True
    made.cycles.max_bounces = 8
    made.cycles.caustics_reflective = made.cycles.caustics_refractive = False
    made.view_settings.view_transform = view
    if view == "Filmic":
        made.view_settings.look = look
    made.view_settings.exposure = exposure
    made.world = bpy.data.worlds.new("sky")
    made.world.use_nodes = True
    light = made.world.node_tree.nodes["Background"].inputs
    light[0].default_value, light[1].default_value = (*sky, 1), sky_power
    return made


def put(name, data):
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def plain(name, colour, rough=0.5, metal=0.0, glow=0.0):
    n = Nodes(name)
    for socket, value in (("Base Color", linear(colour)), ("Roughness", rough), ("Metallic", metal)):
        n.join(value, n.surface.inputs[socket])
    if glow:
        n.join(linear(colour), n.surface.inputs["Emission Color"])
        n.join(glow, n.surface.inputs["Emission Strength"])
    return n.material


def lamp(kind, place, aim, power, colour=(1, 1, 1), **settings):
    data = bpy.data.lights.new(kind, kind)
    data.energy, data.color = power, colour
    for key, value in settings.items():
        setattr(data, key, value)
    thing = put(kind, data)
    thing.location = place
    thing.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    return thing


def sun(way, power, colour=(1, 1, 1), soft=1.0):
    """`way` is the direction the light travels in, `soft` the size of the sun in degrees."""
    way = Vector(way).normalized()
    return lamp("SUN", -way * 10, (0, 0, 0), power, colour, angle=math.radians(soft))


def screen(corners, material):
    """A flat piece that only throws a shadow."""
    data = bpy.data.meshes.new("screen")
    data.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    data.materials.append(material)
    thing = put("screen", data)
    thing.visible_camera = thing.visible_glossy = thing.visible_transmission = False
    return thing


def shoot_flat(path, left, right, low, high, pixels, down=False, clear=False):
    """Photographs a wall from the front, or a table from above, without any perspective."""
    made = bpy.context.scene
    camera = put("camera", bpy.data.cameras.new("camera"))
    made.camera = camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(right - left, high - low)
    middle = ((left + right) / 2, (low + high) / 2)
    if down:
        camera.location, camera.rotation_euler = (*middle, 20), (0, 0, 0)
    else:
        camera.location, camera.rotation_euler = (middle[0], -20, middle[1]), (math.pi / 2, 0, 0)
    made.render.resolution_x = round((right - left) * pixels)
    made.render.resolution_y = round((high - low) * pixels)
    made.render.film_transparent = clear
    made.render.image_settings.file_format = "PNG" if clear else "JPEG"
    made.render.image_settings.color_mode = "RGBA" if clear else "RGB"
    made.render.image_settings.quality = 96
    made.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print("made", path, made.render.resolution_x, "x", made.render.resolution_y, flush=True)
