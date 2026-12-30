"""Everything that stands on the shelf, as models. One unit is ten centimetres, like in jar.py."""

import math
import os

import bpy
import numpy as np

import jar
import straw
from stage import plain, put
from wood import Nodes, linear

LABELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels")
BUTTER_YELLOW = "#ffb20a"


def surface(name, colour, **settings):
    """A plain material. Settings are the inputs of Blender's Principled BSDF, with _ for a space."""
    n = Nodes(name)
    n.join(linear(colour), n.surface.inputs["Base Color"])
    for key, value in settings.items():
        n.join(value, n.surface.inputs[key.replace("_", " ")])
    return n.material


def glass():
    """Clear glass that lets light through to what stands in it, instead of throwing a black shadow."""
    n = Nodes("glass")
    for socket, value in (("Base Color", (0.95, 0.985, 0.97)), ("Roughness", 0.015), ("Transmission Weight", 1.0), ("IOR", 1.46)):
        n.join(value, n.surface.inputs[socket])
    ray = n.tree.nodes.new("ShaderNodeLightPath")
    through = n.new("BsdfTransparent", Color=(0.96, 0.985, 0.975))
    soft = n.maths("MAXIMUM", ray.outputs["Is Shadow Ray"], ray.outputs["Is Diffuse Ray"])
    n.join(n.new("MixShader", soft, n.surface.outputs[0], through), n.tree.nodes["Material Output"].inputs[0])
    return n.material


def creamy(name, colour, rough=0.2):
    return surface(name, colour, Roughness=rough, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.86, 0.66), Subsurface_Scale=0.05)


def printed(picture, rough=0.55):
    """A picture as paint or paper, with whatever is transparent left out."""
    n = Nodes(picture)
    image = bpy.data.images.load(os.path.join(LABELS, f"{picture}.png"), check_existing=True)
    node = n.tree.nodes.new("ShaderNodeTexImage")
    node.image, node.extension = image, "CLIP"
    n.join(node.outputs[0], n.surface.inputs["Base Color"])
    n.join(node.outputs[1], n.surface.inputs["Alpha"])
    n.join(rough, n.surface.inputs["Roughness"])
    return n.material


def wrapped(picture, radius, low, high, span, shown=1.0, rough=0.55):
    """A label around a jar. `shown` is how much of it has been rolled on already."""
    steps = 96
    verts, faces = [], []
    for i in range(steps):
        a = -span / 2 + span * shown * i / (steps - 1)
        verts += [(radius * math.sin(a), -radius * math.cos(a), z) for z in (low, high)]
    faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(steps - 1)]
    mesh = bpy.data.meshes.new("label")
    mesh.from_pydata(verts, [], faces)
    where = mesh.uv_layers.new(name="UVMap").data
    for loop in mesh.loops:
        where[loop.index].uv = (loop.vertex_index // 2 / (steps - 1) * shown, loop.vertex_index % 2)
    mesh.shade_smooth()
    mesh.materials.append(printed(picture, rough))
    return put("label", mesh)


def filling(level, material):
    """Milk or yogurt in the jar, up to a level between 0 and 1."""
    radius = jar.RADIUS - jar.WALL + 0.0015
    low, high = jar.FLOOR + 0.0005, jar.FLOOR + jar.FULL * level
    side = [(r, min(z, high - 0.006)) for r, z in jar.arc(radius - 0.06, low + 0.06, 0.06, -88, 0)]
    top = [(radius, high - 0.004), (radius - 0.007, high), (radius - 0.025, high - 0.006), (0.0, high - 0.006)]
    return jar.lathe("filling", [(0.0, low), *side, *top], material=material)


def fruit_layer(material, height=0.09):
    radius = jar.RADIUS - jar.WALL + 0.0025
    low = jar.FLOOR
    side = [(r, min(z, low + height - 0.01)) for r, z in jar.arc(radius - 0.06, low + 0.06, 0.06, -88, 0)]
    layer = jar.lathe("fruit", [(0.0, low), *side, (radius, low + height), (0.0, low + height)], material=material)
    for v in layer.data.vertices:
        if v.co.z > low + height - 0.005:
            a = math.atan2(v.co.y, v.co.x)
            v.co.z += 0.028 * math.sin(5 * a + 1) + 0.018 * math.sin(9 * a)
    return layer


def lid(z=0.905, turned=0.0):
    r = 0.402
    profile = [(r - 0.012, 0.005), (r, 0.012), (r, 0.128), *jar.arc(r - 0.022, 0.128, 0.022, 0, 90)]
    profile += [(0.34, 0.150), (0.33, 0.144), (0.0, 0.144)]
    made = jar.lathe("lid", profile, steps=320, material=surface("lid", BUTTER_YELLOW, Roughness=0.3, Coat_Weight=0.4))
    for v in made.data.vertices:
        if math.hypot(v.co.x, v.co.y) > r - 0.005 and 0.02 < v.co.z < 0.125:
            grip = 1 + 0.010 * max(0.0, math.cos(80 * math.atan2(v.co.y, v.co.x)))
            v.co.x, v.co.y = v.co.x * grip, v.co.y * grip
    made.location.z, made.rotation_euler.z = z, turned
    return made


FLAVOURS = {
    "plain": ("#fdf9ee", None),
    "strawberry": ("#f8dfda", "#c1202f"),
    "blackcurrant": ("#eadbe6", "#3d1040"),
    "honey": ("#fbefd2", "#d8820f"),
}


def yogurt(flavour):
    jar.jar(glass())
    colour, fruit = FLAVOURS[flavour]
    filling(1.0, creamy("yogurt", colour, 0.3))
    if fruit:
        fruit_layer(surface("jam", fruit, Roughness=0.2, Subsurface_Weight=0.6, Subsurface_Radius=(1, 0.25, 0.2), Subsurface_Scale=0.03))
    wrapped(flavour, jar.RADIUS + 0.003, 0.135, 0.80, math.radians(172))
    lid()


def bottle():
    r, wall = 0.445, 0.03
    shoulder = [(r - (r - 0.205) * (0.5 - 0.5 * math.cos(math.pi * t)), 1.35 + 0.62 * t) for t in np.linspace(0.04, 1, 22)]
    outside = [(0.0, 0.0), (0.37, 0.0), *jar.arc(r - 0.07, 0.07, 0.07, -80, 0), (r, 0.2), (r, 1.35), *shoulder]
    outside += [(0.205, 2.22), (0.232, 2.245), (0.232, 2.335), (0.205, 2.36)]
    inside = [(0.175, 2.36), (0.175, 1.99), *[(x - wall, z - 0.01) for x, z in reversed(shoulder)], (r - wall, 1.34), (r - wall, 0.2)]
    inside += [*jar.arc(r - wall - 0.07, 0.115, 0.07, 0, -88), (0.0, 0.045)]
    jar.lathe("bottle", [*outside, *inside], material=glass())
    skin = wall - 0.0015
    milk = [(0.0, 0.046), *jar.arc(r - skin - 0.07, 0.116, 0.07, -88, 0), (r - skin, 1.34), *[(x - skin, z) for x, z in shoulder]]
    jar.lathe("milk", [*milk, (0.205 - skin, 2.05), (0.0, 2.05)], material=creamy("milk", "#fdf9ee"))
    cap = [(0.243, 2.262), (0.243, 2.395), *jar.arc(0.225, 2.395, 0.018, 0, 90), (0.0, 2.413)]
    jar.lathe("cap", cap, material=surface("cap", BUTTER_YELLOW, Roughness=0.35, Coat_Weight=0.3))
    wrapped("milk", r + 0.0035, 0.28, 1.20, math.radians(140), rough=0.3)


def butter():
    wide, deep, high = 1.12, 0.66, 0.40
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, high / 2))
    block = bpy.context.object
    block.scale = (wide, deep, high)
    bpy.ops.object.transform_apply(scale=True)
    edge = block.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments = 0.03, 5
    n = Nodes("paper")
    n.join(linear("#fbf6e8"), n.surface.inputs["Base Color"])
    n.join(0.5, n.surface.inputs["Roughness"])
    creases = n.new("TexNoise", n.new("TexCoord", out=3), Scale=6.0, Detail=3.0)
    n.join(n.new("Bump", Strength=0.3, Distance=0.02, Height=creases), n.surface.inputs["Normal"])
    block.data.materials.append(n.material)
    front = bpy.data.meshes.new("front")
    w, y, a, b = wide / 2 - 0.012, -deep / 2 - 0.001, 0.012, high - 0.012
    front.from_pydata([(-w, y, a), (w, y, a), (w, y, b), (-w, y, b)], [], [(0, 1, 2, 3)])
    where = front.uv_layers.new(name="UVMap").data
    for i, at in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        where[i].uv = at
    front.materials.append(printed("butter"))
    label = put("front", front)
    label.parent = block
    block.rotation_euler.z = math.radians(-8)


# Eggs --------------------------------------------------------------------------------------------------------------

SHELLS = {
    "blue": ("#9fd0c8", "#7bb3aa", 0.70, 0.35),
    "olive": ("#8f8f57", "#66683a", 0.63, 0.55),
    "white": ("#f8f3e8", "#e8dfcc", 0.75, 0.22),
    "tan": ("#c4773f", "#96532a", 0.62, 0.50),
    "chocolate": ("#642a17", "#3b150b", 0.60, 0.75),
}


def shell(name):
    base, spots, rare, strong = SHELLS[name]
    base, spots = linear(base), linear(spots)
    n = Nodes(name)
    where = n.new("TexCoord", out=3)
    cloud = n.new("TexNoise", where, Scale=4.2, Detail=4.0)
    half = tuple((a + b) / 2 for a, b in zip(base, spots))
    colour = n.ramp(cloud, (0.38, half), (0.66, base))
    dots = n.ramp(n.new("TexNoise", where, Scale=95.0, Detail=3.0, Roughness=0.65), (rare, (0, 0, 0)), (rare + 0.05, (1, 1, 1)))
    colour = n.blend(n.maths("MULTIPLY", dots, strong), colour, tuple(0.62 * v for v in spots))
    pores = n.new("Bump", Strength=0.12, Distance=0.004, Height=n.new("TexNoise", where, Scale=90.0, Detail=3.0))
    settings = {"Base Color": colour, "Normal": pores, "Roughness": 0.4, "Specular IOR Level": 0.45}
    settings |= {"Subsurface Weight": 0.35, "Subsurface Radius": (1.0, 0.75, 0.55), "Subsurface Scale": 0.04}
    for key, value in settings.items():
        n.join(value, n.surface.inputs[key])
    return n.material


def egg(name):
    """5.7 centimetres long and a little heavier at the bottom. The shape is the one of Huegelschaeffer."""
    long, wide, shift = 0.575, 0.438, 0.021
    at = np.cos(np.linspace(0, math.pi, 72)) * long / 2
    thick = wide / 2 * np.sqrt(np.maximum(0, (long**2 - 4 * at**2) / (long**2 + 8 * shift * at + 4 * shift**2)))
    profile = [(0.0 if r < 1e-4 else float(r), float(-z)) for r, z in zip(thick, at)]
    return jar.lathe("egg", profile, material=shell(name))


CUP = 0.49  # from one egg to the next


def tray(across, along, step=0.009):
    """A box of paper pulp: a sheet that sinks at every egg and rises to a post between four of them."""
    half_x, half_y = across * CUP / 2, along * CUP / 2
    edge_x, edge_y = half_x + 0.06, half_y + 0.06
    x, y = np.meshgrid(np.arange(-edge_x - 0.12, edge_x + 0.12, step), np.arange(-edge_y - 0.12, edge_y + 0.12, step))
    u, v = (x + half_x) / CUP, (y + half_y) / CUP
    middle = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5) * CUP
    within = (np.abs(x) < half_x) & (np.abs(y) < half_y)
    z = np.where(within, 0.04 + 0.205 * np.clip(middle / 0.225, 0, 1.1) ** 2.6, 0.245)
    corner = np.hypot(u - np.round(u), v - np.round(v)) * CUP
    post = 0.425 - 0.205 * np.clip((corner - 0.045) / 0.085, 0, 1) ** 0.9
    z = np.where(corner < 0.135, np.maximum(z, post), z)
    out_x, out_y = np.abs(x) - (edge_x - 0.10), np.abs(y) - (edge_y - 0.10)
    far = np.hypot(np.maximum(out_x, 0), np.maximum(out_y, 0)) + np.minimum(np.maximum(out_x, out_y), 0) - 0.10
    z = z * np.where(far > -0.01, np.clip(1 - np.clip(far + 0.01, 0, 1) / 0.065, 0, 1), 1)
    keep = far < 0.062
    rows, columns = x.shape
    verts = np.stack([x, y, np.maximum(z, 0)], -1).reshape(-1, 3)
    i = np.arange((rows - 1) * (columns - 1))
    r, c = i // (columns - 1), i % (columns - 1)
    quads = np.stack([r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1, (r + 1) * columns + c], 1)
    quads = quads[keep.reshape(-1)[quads].all(1)]
    mesh = bpy.data.meshes.new("tray")
    mesh.from_pydata(verts.tolist(), [], quads.tolist())
    mesh.shade_smooth()
    n = Nodes("pulp")
    where = n.new("TexCoord", out=3)
    fibres = n.new("TexNoise", where, Scale=70.0, Detail=6.0, Roughness=0.7)
    colour = n.ramp(n.new("TexNoise", where, Scale=9.0, Detail=4.0), (0.35, linear("#b6a584")), (0.65, linear("#cbbd9f")))
    colour = n.blend(n.maths("MULTIPLY", fibres, 0.35), colour, linear("#efe4cb"))
    n.join(colour, n.surface.inputs["Base Color"])
    n.join(0.95, n.surface.inputs["Roughness"])
    n.join(n.new("Bump", Strength=0.6, Distance=0.012, Height=fibres), n.surface.inputs["Normal"])
    mesh.materials.append(n.material)
    return put("tray", mesh)


def laid(name, column, row, across, along, turn=0.0):
    """An egg in its cup, never perfectly straight."""
    thing = egg(name)
    thing.location = ((column - (across - 1) / 2) * CUP, (row - (along - 1) / 2) * CUP, 0.335)
    thing.rotation_euler = (0.07 * math.sin(turn * 3 + column), 0.07 * math.cos(turn * 2 + row), turn)
    return thing


def six():
    tray(3, 2)
    for i, name in enumerate(("blue", "tan", "chocolate", "white", "olive", "blue")):
        laid(name, i % 3, i // 3, 3, 2, i * 1.1)


# Straw and fruit ---------------------------------------------------------------------------------------------------


def bale():
    long, deep, high = 2.0, 1.2, 1.08
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, high / 2))
    core = bpy.context.object
    core.scale = (long * 0.96, deep * 0.94, high * 0.95)
    core.data.materials.append(plain("core", "#7b5f22", 0.95))
    chance = np.random.default_rng(11)
    blades = []
    for side, count in (("front", 9000), ("top", 5200), ("left", 1500), ("right", 1500)):
        for _ in range(count):
            x, y, z = (chance.uniform(-0.5, 0.5) * v for v in (long, deep, high))
            z += high / 2
            lift = chance.uniform(-0.02, 0.05) - 0.05 * max(0.0, math.cos(min(1.0, abs(abs(x) - 0.5) / 0.26) * math.pi / 2))
            if side == "front":
                place, way = (x, -deep / 2 - lift, z), (1, chance.normal(0, 0.1), chance.normal(0, 0.42))
            elif side == "top":
                place, way = (x, y, high + lift), (1, chance.normal(0, 0.5), chance.normal(0, 0.1))
            else:
                sign = -1 if side == "left" else 1
                place, way = (sign * (long / 2 + lift), y, z), (chance.normal(0, 0.35), 1, chance.normal(0, 0.7))
            blades.append((place, way, chance.uniform(0.18, 0.7), chance.uniform(0.006, 0.013), chance.uniform(-0.01, 0.03)))
    straw.pile(blades, "bale", seed=2)
    twine = surface("twine", "#c8452a", Roughness=0.7)
    for x in (-0.5, 0.5):
        curve = bpy.data.curves.new("twine", "CURVE")
        curve.dimensions, curve.bevel_depth = "3D", 0.014
        points = [(x, -deep / 2 - 0.012, 0), (x, -deep / 2 - 0.012, high), (x, -deep / 2 + 0.05, high + 0.03), (x, deep / 2, high + 0.03)]
        line = curve.splines.new("POLY")
        line.points.add(len(points) - 1)
        for point, at in zip(line.points, points):
            point.co = (*at, 1)
        curve.materials.append(twine)
        put("twine", curve)


def strawberry(place, size=1.0, tilt=(1.35, 0, 0.4)):
    """A heart of flesh, some 160 seeds that sit in dents, and a green star on top."""
    chance = np.random.default_rng(int(abs(place[0] * 1000)) + 5)
    heights = np.linspace(0, 1, 40)
    radius = 0.175 * np.sqrt(np.clip(1 - (1 - heights) ** 2.3, 0, 1)) * (1 - 0.28 * np.clip((heights - 0.62) / 0.38, 0, 1) ** 2.2)
    radius[-1] = 0.0
    flesh = Nodes("berry")
    settings = {"Base Color": linear("#c4121c"), "Roughness": 0.24, "Subsurface Weight": 0.45, "Coat Weight": 0.5}
    settings |= {"Subsurface Radius": (1.0, 0.22, 0.12), "Subsurface Scale": 0.05}
    for key, value in settings.items():
        flesh.join(value, flesh.surface.inputs[key])
    body = jar.lathe("berry", [(0.0 if r < 1e-3 else float(r), float(h * 0.40)) for r, h in zip(radius, heights)], 72, flesh.material)
    seeds, faces = [], []
    turn = math.pi * (3 - math.sqrt(5))
    for i in range(150):
        h = 0.06 + 0.86 * i / 150
        r = float(np.interp(h, heights, radius))
        a = i * turn
        out = np.array((math.cos(a), math.sin(a), 0.0))
        middle = out * (r - 0.0015) + np.array((0, 0, h * 0.40))
        side = np.array((-math.sin(a), math.cos(a), 0.0))
        up = np.array((0, 0, 1.0))
        k = len(seeds)
        seeds += [middle - side * 0.0065, middle - up * 0.011, middle + side * 0.0065, middle + up * 0.012, middle + out * 0.0055]
        faces += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    for v in body.data.vertices:  # the flesh sinks in a little around every seed
        v.co.x += 0.006 * math.sin(v.co.z * 60) * v.co.x
        v.co.y += 0.006 * math.sin(v.co.z * 60) * v.co.y
    mesh = bpy.data.meshes.new("seeds")
    mesh.from_pydata([tuple(s) for s in seeds], [], faces)
    mesh.materials.append(surface("seed", "#e9c25a", Roughness=0.35))
    leaves, tips = [], []
    for i in range(9):
        a = math.tau * i / 9 + chance.uniform(-0.15, 0.15)
        out, side = np.array((math.cos(a), math.sin(a), 0.0)), np.array((-math.sin(a), math.cos(a), 0.0))
        long = chance.uniform(0.12, 0.17)
        k = len(leaves)
        for t, w in ((0.0, 0.012), (0.35, 0.034), (0.7, 0.024), (1.0, 0.0)):
            rise = 0.405 + 0.045 * math.sin(t * 2.6) - 0.03 * t
            at = out * long * t + np.array((0, 0, rise))
            leaves += [at - side * w, at + np.array((0, 0, -0.006)), at + side * w]
        tips += [f for s in range(3) for f in ((k + 3 * s, k + 3 * s + 3, k + 3 * s + 4, k + 3 * s + 1), (k + 3 * s + 1, k + 3 * s + 4, k + 3 * s + 5, k + 3 * s + 2))]
    star = bpy.data.meshes.new("star")
    star.from_pydata([tuple(p) for p in leaves], [], tips)
    star.shade_smooth()
    star.materials.append(surface("leaf", "#3f8a2a", Roughness=0.45, Subsurface_Weight=0.3, Subsurface_Radius=(0.5, 1, 0.2), Subsurface_Scale=0.02))
    for part in (put("seeds", mesh), put("star", star)):
        part.parent = body
    body.scale = (size,) * 3
    body.rotation_euler, body.location = tilt, place
    return body


def currants():
    chance = np.random.default_rng(6)
    skin = surface("currant", "#1c0a24", Roughness=0.16, Coat_Weight=0.7, Subsurface_Weight=0.2, Subsurface_Radius=(0.7, 0.1, 0.5), Subsurface_Scale=0.02)
    dry = surface("dry", "#6b5136", Roughness=0.9)
    spots = [(-0.86, -0.36), (-0.72, -0.44), (-0.64, -0.30), (-0.94, -0.52), (-0.80, -0.58), (-0.58, -0.50), (-1.05, -0.40), (0.72, -0.42), (0.86, -0.32), (0.80, -0.55), (0.60, -0.62), (-0.42, -0.74), (0.98, -0.52)]
    heap = [(x, y, 0.0) for x, y in spots] + [(-0.76, -0.42, 0.105), (-0.70, -0.52, 0.10), (-0.86, -0.46, 0.11), (0.79, -0.43, 0.10)]
    for x, y, z in heap:
        r = chance.uniform(0.060, 0.072)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=40, ring_count=24, location=(x, y, z + r))
        berry = bpy.context.object
        berry.data.shade_smooth()
        berry.data.materials.append(skin)
        a, b = chance.uniform(-1.0, 1.0), chance.uniform(0.3, 1.5)
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.016, radius2=0.006, depth=0.022, location=(math.sin(b) * math.sin(a) * r, -math.sin(b) * math.cos(a) * r, math.cos(b) * r))
        tuft = bpy.context.object
        tuft.rotation_euler = (b, 0, a)
        tuft.data.materials.append(dry)
        tuft.parent = berry


def honey(wood):
    """A dipper that lies in what has run off it."""
    amber = surface("honey", "#f09a12", Roughness=0.04, Transmission_Weight=0.75, IOR=1.49, Subsurface_Weight=0.2, Subsurface_Radius=(1, 0.5, 0.05), Subsurface_Scale=0.1)
    grooves = [(0.0, 0.0), (0.06, 0.005)]
    for i in range(8):
        z, r = 0.03 + i * 0.045, 0.10 + 0.035 * math.sin(math.pi * (i + 0.5) / 8)
        grooves += [(r, z), (r, z + 0.024), (0.055, z + 0.027), (0.055, z + 0.043)]
    stick = [(0.03, 0.40), (0.026, 1.25), (0.034, 1.30), (0.0, 1.34)]
    dipper = jar.lathe("dipper", [*grooves, *stick], 96, wood)
    dipper["board"] = 3.3
    dipper.location, dipper.rotation_euler = (-0.56, -0.66, 0.135), (0.0, 1.44, 2.06)
    coat = jar.lathe("coat", [(0.0, -0.012), (0.09, -0.004), (0.128, 0.06), (0.146, 0.20), (0.128, 0.33), (0.05, 0.40), (0.0, 0.40)], 96, amber)
    coat.location, coat.rotation_euler = dipper.location, dipper.rotation_euler
    steps, verts = 90, [(0.0, 0.0, 0.034)]
    for ring, height in ((0.45, 0.034), (0.8, 0.030), (0.95, 0.020), (1.0, 0.0)):
        for i in range(steps):
            a = math.tau * i / steps
            r = ring * (0.27 + 0.05 * math.sin(2 * a + 0.5) + 0.03 * math.sin(3 * a + 2) + 0.016 * math.sin(5 * a))
            verts.append((r * 1.25 * math.cos(a), r * 0.62 * math.sin(a), height))
    faces = [(0, 1 + i, 1 + (i + 1) % steps) for i in range(steps)]
    for ring in range(3):
        a = 1 + ring * steps
        faces += [(a + i, a + steps + i, a + steps + (i + 1) % steps, a + (i + 1) % steps) for i in range(steps)]
    pool = bpy.data.meshes.new("pool")
    pool.from_pydata(verts, [], faces)
    pool.shade_smooth()
    pool.materials.append(amber)
    put("pool", pool).location = (-0.62, -0.60, 0.002)


def oats():
    chance = np.random.default_rng(9)
    flake = surface("oat", "#e6cd9c", Roughness=0.8, Subsurface_Weight=0.2, Subsurface_Radius=(1, 0.8, 0.5), Subsurface_Scale=0.01)
    for i in range(110):
        far = abs(chance.normal(0, 0.20))
        a = chance.uniform(0, math.tau)
        left = i % 3 > 0
        place = ((-0.74 if left else 0.76) + far * math.cos(a) * 1.25, -0.46 + far * math.sin(a) * 0.7, 0.012 + 0.05 * max(0, 0.15 - far) / 0.15 * chance.random() * 2)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=18, ring_count=10, location=place)
        piece = bpy.context.object
        piece.scale = (chance.uniform(0.034, 0.05), chance.uniform(0.024, 0.034), 0.007)
        piece.rotation_euler = (chance.normal(0, 0.35), chance.normal(0, 0.35), chance.uniform(0, 3.14))
        piece.data.shade_smooth()
        piece.data.materials.append(flake)


# The tag -----------------------------------------------------------------------------------------------------------


def smooth_line(curve, points):
    line = curve.splines.new("BEZIER")
    line.bezier_points.add(len(points) - 1)
    for point, at in zip(line.bezier_points, points):
        point.co = (*at, 0) if len(at) == 2 else at
        point.handle_left_type = point.handle_right_type = "AUTO"
    return line


def ear_tag(number=None):
    """A yellow ear tag, 19 centimetres wide so that it can fill a screen. It hangs upright and looks to the front."""
    curve = bpy.data.curves.new("tag", "CURVE")
    curve.dimensions, curve.fill_mode, curve.extrude, curve.bevel_depth, curve.bevel_resolution = "2D", "BOTH", 0.02, 0.018, 4
    half = [(0.0, 1.98), (0.17, 1.95), (0.28, 1.82), (0.29, 1.60), (0.34, 1.44), (0.52, 1.30), (0.82, 1.12), (0.93, 0.92)]
    half += [(0.95, 0.60), (0.95, 0.20), (0.92, 0.07), (0.80, 0.02), (0.40, 0.0), (0.0, 0.0)]
    outline = half + [(-x, z) for x, z in reversed(half[1:-1])]
    hole = [(0.075 * math.cos(math.tau * i / 12), 1.76 + 0.075 * math.sin(math.tau * i / 12)) for i in range(12)]
    for points in (outline, hole):
        smooth_line(curve, points).use_cyclic_u = True
    n = Nodes("plastic")
    settings = {"Base Color": linear("#ffc21a"), "Roughness": 0.32, "Coat Weight": 0.3}
    settings |= {"Subsurface Weight": 0.35, "Subsurface Radius": (1, 0.6, 0.1), "Subsurface Scale": 0.04}
    for key, value in settings.items():
        n.join(value, n.surface.inputs[key])
    dents = n.new("TexNoise", n.new("TexCoord", out=3), Scale=1.6, Detail=2.0)
    n.join(n.new("Bump", Strength=0.25, Distance=0.06, Height=dents), n.surface.inputs["Normal"])
    curve.materials.append(n.material)
    tag = put("tag", curve)
    tag.rotation_euler = (math.pi / 2, 0, 0)
    if number:
        letters = bpy.data.curves.new("number", "FONT")
        letters.font = bpy.data.fonts.load(os.path.join(LABELS, "epunda-slab-900.ttf"))
        letters.body, letters.size, letters.align_x, letters.extrude = number, 0.86, "CENTER", 0.004
        letters.materials.append(plain("ink", "#1d140b", 0.45))
        text = put("number", letters)
        text.parent, text.location = tag, (0, 0.30, 0.04)
    return tag
