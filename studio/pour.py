"""Pours milk into the jar and writes down the surface of the milk for every frame.

    python pour.py out_folder [cells=160] [frames=104] [grow=1.1] [speed=6 radius=0.095 thin=44 ends=58]

One unit is ten centimetres. Falling at the speed of a one metre world makes the pour look about three
times slower than real life, which is how milk is filmed.
"""

import os
import shutil
import sys

import bpy
import numpy as np

import jar
import liquid  # noqa: F401, the liquid solver doesn't work without it
from stream import ENTERS, FPS, Stream

OUT = os.path.abspath(sys.argv[1])
given = {key: float(value) for key, value in (pair.split("=") for pair in sys.argv[2:])}
CELLS = int(given.pop("cells", 160))
FRAMES = int(given.pop("frames", 104))
GROW = given.pop("grow", 1.1)  # below 1 the solver loses milk on the way, far above 1 it makes more
stream = Stream(**given)

ROOM = (1.40, 1.40, 1.76)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, FRAMES


def liquid_part(thing, kind):
    part = thing.modifiers.new("liquid", "FLUID")
    part.fluid_type = kind
    return getattr(part, {"DOMAIN": "domain_settings", "FLOW": "flow_settings", "EFFECTOR": "effector_settings"}[kind])


def block(size, middle):
    bpy.ops.mesh.primitive_cube_add(size=1, location=middle)
    thing = bpy.context.object
    thing.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return thing


room = block(ROOM, (0, 0, ROOM[2] / 2 - 0.08))
box = liquid_part(room, "DOMAIN")
box.domain_type = "LIQUID"
box.resolution_max = CELLS
box.cache_type = "ALL"
box.cache_directory = os.path.join(OUT, "cache")
box.cache_frame_start, box.cache_frame_end = 1, FRAMES
box.cfl_condition = 4.0
box.timesteps_min, box.timesteps_max = 1, 8
box.surface_tension = 0.06
box.flip_ratio = 0.96
box.particle_number = 2
box.particle_min = 8
box.particle_max = 20
box.particle_radius = GROW
box.particle_band_width = 5.0
box.particle_randomness = 0.12
box.delete_in_obstacle = False
box.use_mesh = True
box.mesh_scale = 2
box.mesh_generator = "IMPROVED"
box.mesh_particle_radius = 1.7
box.mesh_smoothen_pos = 2
box.mesh_smoothen_neg = 2
box.mesh_concave_upper = 3.5
box.mesh_concave_lower = 0.4
for side in ("front", "back", "left", "right", "top", "bottom"):
    setattr(box, f"use_collision_border_{side}", False)

# The jar the milk feels: exact on the inside, thicker on the outside so that nothing leaks through the glass.
shell = [(0.0, -0.02), (0.47, -0.02), (0.47, 0.80), (0.43, 0.90), (0.40, jar.HEIGHT)]
glass = liquid_part(jar.lathe("jar", [*shell, *jar.inside()]), "EFFECTOR")
glass.surface_distance = 0.0
liquid_part(block((3, 3, 0.3), (0, 0, -0.15)), "EFFECTOR")

bpy.ops.mesh.primitive_cylinder_add(radius=stream.radius, depth=0.10, vertices=64, location=(0, 0, ENTERS))
spout = bpy.context.object
flow = liquid_part(spout, "FLOW")
flow.flow_type = "LIQUID"
flow.flow_behavior = "INFLOW"
flow.use_initial_velocity = True
flow.velocity_coord = (0, 0, -stream.speed)
flow.subframes = 3
for frame in range(1, FRAMES + 1):
    size = stream.thickness(frame)
    spout.scale = (max(size, 0.02), max(size, 0.02), 1)
    spout.keyframe_insert("scale", frame=frame)
    spout.location = (*stream.sway(frame), ENTERS)
    spout.keyframe_insert("location", frame=frame)
    flow.use_inflow = size > 0.12
    flow.keyframe_insert("use_inflow", frame=frame)

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
stream.save(os.path.join(OUT, "stream.json"))
with bpy.context.temp_override(object=room, active_object=room, selected_objects=[room]):
    bpy.ops.fluid.bake_all()

for frame in range(1, FRAMES + 1):
    scene.frame_set(frame)
    seen = room.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = seen.to_mesh()
    verts = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", verts)
    mesh.calc_loop_triangles()
    tris = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris)
    verts = verts.reshape(-1, 3) + np.array(room.matrix_world.translation, np.float32)
    np.savez_compressed(f"{OUT}/{frame:04d}.npz", verts=verts, tris=tris.reshape(-1, 3))
    seen.to_mesh_clear()
shutil.rmtree(os.path.join(OUT, "cache"))
print("poured", FRAMES, "frames", flush=True)
# The liquid solver crashes when Python cleans up behind it, and all the milk would be lost.
os._exit(0)
