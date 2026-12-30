"""The flight: from the air, down the track, through the open doors, and it stops in front of the hen.

    python flight.py wide|tall out_folder first last [step] [scale] [samples]
    python flight.py wide|tall out_folder 0 0 1 [scale] [samples] name        only the letters, for dusk.py

The picture from the air gets thrown onto simple shapes from the place its camera had, so it moves like a real
place. The barn front is built board by board, and behind the doors stands the picture of the hen in two layers.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

SHAPE, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
FIRST, LAST = int(sys.argv[3]), int(sys.argv[4])
STEP = int(sys.argv[5]) if len(sys.argv) > 5 else 1
SCALE = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
SAMPLES = int(sys.argv[7]) if len(sys.argv) > 7 else 24
FRAMES = 96

# The camera of the picture from the air: 18 metres up, looking down a little.
WIDTH, HEIGHT, FOCUS = 1536, 864, 1023.0
EYE = Vector((0, 0, 18))
TILT = math.atan((432 - 155) / FOCUS)
RIGHT, AHEAD, UP = Vector((1, 0, 0)), Vector((0, math.cos(TILT), -math.sin(TILT))), Vector((0, math.sin(TILT), math.cos(TILT)))


def ray(u, v):
    return RIGHT * ((u - WIDTH / 2) / FOCUS) + UP * ((HEIGHT / 2 - v) / FOCUS) + AHEAD


def on_ground(u, v):
    r = ray(u, v)
    return EYE - r * (EYE.z / r.z)


def at_distance(u, v, y):
    r = ray(u, v)
    return EYE + r * (y / r.y)


def at_height(u, v, z):
    r = ray(u, v)
    return EYE + r * ((z - EYE.z) / r.z)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
cycles = scene.cycles
cycles.samples, cycles.use_adaptive_sampling, cycles.use_denoising = SAMPLES, False, False
cycles.max_bounces, cycles.transparent_max_bounces, cycles.filter_width = 0, 24, 1.15
scene.render.use_persistent_data = True
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("dark")
scene.world.color = (0, 0, 0)


class Paint:
    """A material that only shows a picture. No lamps: the light is already in the pictures."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        self.place = self.new("NewGeometry", out=0)

    def new(self, kind, *inputs, out=0, **settings):
        node = self.tree.nodes.new(f"ShaderNode{kind}")
        for key, value in settings.items():
            setattr(node, key, value)
        for value, socket in zip(inputs, node.inputs):
            self.join(value, socket)
        return node.outputs[out]

    def join(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            socket.default_value = value

    def maths(self, operation, a, b=0.0):
        return self.new("Math", a, b, operation=operation)

    def scaled(self, colour, amount):
        node = self.tree.nodes.new("ShaderNodeVectorMath")
        node.operation = "SCALE"
        self.join(colour, node.inputs[0])
        self.join(amount, node.inputs["Scale"])
        return node.outputs[0]

    def picture(self, path, where, data=False, repeat="EXTEND", out=0):
        image = bpy.data.images.load(os.path.abspath(path), check_existing=True)
        if data:
            image.colorspace_settings.name = "Non-Color"
        return self.new("TexImage", where, image=image, extension=repeat, interpolation="Cubic", out=out)

    def thrown(self, eye, right, up, ahead, focus, size, middle):
        """Where a point of the world appears in a picture taken from `eye`."""
        away = self.new("VectorMath", self.place, tuple(eye), operation="SUBTRACT")
        along = [self.new("VectorMath", away, tuple(v), operation="DOT_PRODUCT", out=1) for v in (right, up, ahead)]
        at = [
            self.maths("ADD", self.maths("MULTIPLY", self.maths("DIVIDE", along[i], along[2]), focus / size[i]), middle[i])
            for i in (0, 1)
        ]
        return self.new("CombineXYZ", at[0], at[1])

    def finish(self, colour, alpha=None, power=1.0):
        shown = self.tree.nodes.new("ShaderNodeEmission")
        shown.name = "light"
        self.join(colour, shown.inputs[0])
        shown.inputs[1].default_value = power
        out = shown.outputs[0]
        if alpha is not None:
            out = self.new("MixShader", alpha, self.new("BsdfTransparent"), out)
        self.join(out, self.tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        return self.material


def from_air(name, path="air_clean.jpg", mask=None, ground=False):
    p = Paint(name)
    where = p.thrown(EYE, RIGHT, UP, AHEAD, FOCUS, (WIDTH, HEIGHT), (0.5, 0.5))
    colour = p.picture(path, where)
    if ground:
        colour = p.new("VectorMath", colour, close_up(p, colour), operation="MULTIPLY")
    return p.finish(colour, p.picture(mask, where, data=True, repeat="CLIP") if mask else None)


def close_up(p, colour):
    """Gravel and grass for the last metres. The picture gives colour and shade, the tiles give the grain."""
    far = p.new("MapRange", p.new("CameraData", out=2), 5.0, 26.0, 1.0, 0.0, interpolation_type="SMOOTHSTEP")
    strong = p.new("SeparateColor", colour, mode="HSV", out=1)
    green = p.new("MapRange", strong, 0.30, 0.50, 0.0, 1.0, interpolation_type="SMOOTHSTEP")
    tile = [
        p.maths("MULTIPLY", p.picture(path, p.new("VectorMath", p.place, (1 / size,) * 3, operation="MULTIPLY"), data=True, repeat="REPEAT"), 2.4)
        for path, size in (("gravel.png", 1.3), ("grass.png", 1.7))
    ]
    grain = p.maths("ADD", p.maths("MULTIPLY", tile[0], p.maths("SUBTRACT", 1.0, green)), p.maths("MULTIPLY", tile[1], green))
    amount = p.maths("MULTIPLY", far, 0.62)
    return p.maths("ADD", p.maths("MULTIPLY", grain, amount), p.maths("SUBTRACT", 1.0, amount))


def flat(name, corners, material, uv=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(c) for c in corners], [], [tuple(range(len(corners)))])
    if uv:
        layer = mesh.uv_layers.new(name="UVMap").data
        for i, at in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            layer[i].uv = at
    mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(thing)
    return thing


def poster(name, path, left, right, low, high, y, tint=(1, 1, 1), power=1.0):
    p = Paint(name)
    where = p.new("UVMap")
    image = p.new("TexImage", where, image=bpy.data.images.load(os.path.abspath(path)), extension="CLIP", interpolation="Cubic")
    node = image.node
    colour = p.new("VectorMath", image, tint, operation="MULTIPLY")
    return flat(name, ((left, y, low), (right, y, low), (right, y, high), (left, y, high)), p.finish(colour, node.outputs[1], power), uv=True)


def plain(name, colour):
    return Paint(name).finish((*colour, 1))


# Outside -----------------------------------------------------------------------------------------------------------

FAR = 160.0
FRONT = on_ground(718, 463).y
land, hills = from_air("land", "plate.jpg", ground=True), from_air("hills", "plate.jpg")
flat("hills", ((-260, FAR, -0.1), (260, FAR, -0.1), (260, FAR, 110), (-260, FAR, 110)), hills)
left_eave, right_eave = at_distance(582.5, 407.5, FRONT), at_distance(852, 406.5, FRONT)
ridge = at_distance(718, 331, FRONT)
back = at_height(746, 267, ridge.z)
for x0, x1, y0, y1 in (
    (-260, 260, 4, FRONT + 0.02),
    (-260, left_eave.x + 0.1, FRONT, FAR),
    (right_eave.x - 0.1, 260, FRONT, FAR),
    (left_eave.x, right_eave.x, back.y - 1, FAR),
):
    flat("land", ((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)), land)


def standing(name, base, box, mask):
    y = on_ground(700, base).y
    x0, y0, x1, y1 = box
    flat(name, (at_distance(x0, y1, y), at_distance(x1, y1, y), at_distance(x1, y0, y), at_distance(x0, y0, y)), from_air(name, mask=mask))


standing("oak behind", 376, (424, 196, 662, 380), "solid_treeM.png")
standing("oak right", 388, (815, 226, 1010, 396), "solid_treeR.png")
standing("house", 414, (318, 286, 502, 418), "cut_house.png")
standing("bush", 513, (1000, 434, 1134, 516), "cut_bush.png")
with open("cows_cards.json") as file:
    for name, cow in json.load(file).items():
        standing(name, cow["base"], cow["box"], "cut_cows.png")
standing("oak left", 452, (62, 212, 392, 456), "solid_treeL.png")

roof = from_air("roof")
flat("roof left", (left_eave, ridge, back, at_height(660, 313, left_eave.z)), roof)
flat("roof right", (ridge, right_eave, at_height(827.5, 312, right_eave.z), back), roof)
SHADE = (0.80, 0.81, 0.86)
poster("front", "wall.png", -11.4, 5.4, -0.05, 8.45, FRONT, SHADE)
LEAF_Y = FRONT - 0.24
poster("left leaf", "left.png", -7.14, -4.90, 0, 4.37, LEAF_Y, SHADE)
poster("right leaf", "right.png", -1.06, 1.18, 0, 4.37, LEAF_Y, SHADE)
flat("bushes", [at_distance(u, v, FRONT - 0.5) for u, v in ((556, 480), (872, 480), (872, 388), (556, 388))], from_air("bushes", mask="bushes.png"))


def letters():
    """The name of the farm stands in the mist behind the trees."""
    y = 140.0
    curve = bpy.data.curves.new("name", "FONT")
    curve.body = "Haysel"
    curve.font = bpy.data.fonts.load(os.path.abspath("epunda900.ttf"))
    curve.align_x = "CENTER"
    size, base, middle = (352, 262, 742) if SHAPE == "wide" else (172, 238, 764)
    foot = at_distance(middle, base, y)
    tall = (at_distance(middle, base - size, y) - foot).z
    curve.size = tall
    p = Paint("name")
    height = p.new("SeparateXYZ", p.place, out=2)
    cloud = p.new("TexNoise", p.new("VectorMath", p.place, (0.045, 0, 0.12), operation="MULTIPLY"), None, 1.0, 4.0)
    low = p.new("MapRange", height, foot.z - 0.05 * tall, foot.z + 0.58 * tall, 1.0, 0.0, interpolation_type="SMOOTHSTEP")
    mist = p.maths("MINIMUM", 0.85, p.maths("ADD", 0.012, p.maths("MULTIPLY", low, p.maths("ADD", 0.10, p.maths("MULTIPLY", cloud, 0.62)))))
    red, fog = p.new("CombineXYZ", 0.42, 0.030, 0.012), p.new("CombineXYZ", 0.80, 0.62, 0.45)
    colour = p.new("VectorMath", p.scaled(fog, mist), p.scaled(red, p.maths("SUBTRACT", 1.0, mist)))
    seen = p.new("MapRange", height, foot.z - 0.24 * tall, foot.z + 0.06 * tall, 0.0, 1.0, interpolation_type="SMOOTHSTEP")
    curve.materials.append(p.finish(colour, seen))
    thing = bpy.data.objects.new("name", curve)
    thing.location, thing.rotation_euler = foot, (math.pi / 2, 0, 0)
    scene.collection.objects.link(thing)


letters()

# Inside ------------------------------------------------------------------------------------------------------------

DOOR_LEFT, DOOR_RIGHT, DOOR_TOP = -4.87, -1.05, 4.16
MIDDLE = (DOOR_LEFT + DOOR_RIGHT) / 2
LENS = 23.6
INSIDE_W, INSIDE_H, ABOVE = 2576, 1775, 326  # the picture of the hen, with the extra barn above
SIDE = 1000  # the dark barn that was added left and right of it
END = Vector((MIDDLE, FRONT + 0.35, 1.44))
if SHAPE == "wide":  # the last frame is the picture itself, on a phone its middle
    focus, centre = INSIDE_W * LENS / 36, (INSIDE_W / 2, ABOVE + (INSIDE_H - ABOVE) / 2)
else:
    focus, centre = INSIDE_H * LENS / 20.25, (1299, INSIDE_H / 2)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def inside(name, path, mask=None):
    p = Paint(name)
    wide = INSIDE_W + 2 * SIDE
    where = p.thrown(END, X, Z, Y, focus, (wide, INSIDE_H), ((centre[0] + SIDE) / wide, 1 - centre[1] / INSIDE_H))
    return p.finish(p.picture(path, where), p.picture(mask, where, data=True, repeat="CLIP") if mask else None)


def into_room(u, v, away):
    return Vector((END.x + (u - centre[0]) / focus * away, END.y + away, END.z + (centre[1] - v) / focus * away))


near = END.z / ((INSIDE_H - centre[1]) / focus)  # where the floor leaves the picture
wall_away, hen_away = 6.6, 4.05
depth = np.load("depth_henempty.npy")
rows, columns = depth.shape
depth = np.vstack([np.repeat(depth[:1], round(ABOVE / 2), 0), depth])
b = 1 / wall_away
a = 1 / near - b
low, high = np.percentile(depth[round(ABOVE / 2) + 40 : round(ABOVE / 2) + 130, 400:900], 50), np.median(depth[-6:, 300:1000])
away = 1 / np.clip(a * (depth - low) / (high - low) + b, 1 / 9.0, 1 / 2.2)
away = np.hstack([np.repeat(away[:, :1], SIDE // 2, 1), away, np.repeat(away[:, -1:], SIDE // 2, 1)])
columns = away.shape[1]
vs, us = np.unique(np.r_[np.arange(0, depth.shape[0], 7), depth.shape[0] - 1]), np.unique(np.r_[np.arange(0, columns, 7), columns - 1])
grid = np.array([into_room(u * 2 - SIDE, v * 2, away[v, u]) for v in vs for u in us])
n, m = len(vs), len(us)
# the added dark barn must not stick out through the roof
slope = np.where(grid[:, 0] < ridge.x, (grid[:, 0] - left_eave.x) / (ridge.x - left_eave.x), (right_eave.x - grid[:, 0]) / (right_eave.x - ridge.x))
under = grid[:, 2] < left_eave.z + slope * (ridge.z - left_eave.z) - 0.8
quads = [(r * m + c, (r + 1) * m + c, (r + 1) * m + c + 1, r * m + c + 1) for r in range(n - 1) for c in range(m - 1)]
barn_paint = inside("barn", "barn_wide.jpg", "barn_edge.png")


def barn_mesh(name, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(grid.tolist(), [], faces)
    mesh.materials.append(barn_paint)
    thing = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(thing)
    return thing


barn_far = barn_mesh("barn from outside", [q for q in quads if under[list(q)].all()])
barn_near = barn_mesh("barn", quads)
hen_paint = inside("hen", "hen_wide.jpg", "hen_mask_wide.png")
flat("hen", [into_room(u, v, hen_away) for u, v in ((560, 1774), (2010, 1774), (2010, 560), (560, 560))], hen_paint)
whole_paint = inside("whole", "hen_wide.jpg")
whole = flat("whole", [into_room(u, v, 2.0) for u, v in ((-900, 2600), (3500, 2600), (3500, -900), (-900, -900))], whole_paint)

floor = Paint("floor")
grain = floor.picture("straw_floor2.jpg", floor.new("VectorMath", floor.place, (1 / 2.2,) * 3, operation="MULTIPLY"), repeat="REPEAT")
floor_paint = floor.finish(grain, power=0.62)
flat("floor", ((MIDDLE - 7, FRONT + 0.03, 0.0), (MIDDLE + 7, FRONT + 0.03, 0.0), (MIDDLE + 7, FRONT + 9, -0.02), (MIDDLE - 7, FRONT + 9, -0.02)), floor_paint)
dark = plain("dark", (0.013, 0.0095, 0.0065))
l, r, f, e = MIDDLE - 7.2, MIDDLE + 7.2, FRONT + 0.14, FRONT + 12
eave, top = 2.4, 6.2
gable = ((l, 0), (r, 0), (r, eave), (ridge.x, top), (l, eave))
flat("end", [(x, e, z) for x, z in gable], dark)
for (x0, z0), (x1, z1) in zip(gable[1:], (*gable[2:], gable[0])):
    flat("shell", ((x0, f, z0), (x0, e, z0), (x1, e, z1), (x1, f, z1)), dark)
jamb = plain("jamb", (0.075, 0.052, 0.036))
for x in (DOOR_LEFT, DOOR_RIGHT):
    flat("jamb", ((x, FRONT - 0.02, 0), (x, FRONT + 0.14, 0), (x, FRONT + 0.14, DOOR_TOP), (x, FRONT - 0.02, DOOR_TOP)), jamb)

# The camera --------------------------------------------------------------------------------------------------------


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    return a + (b - a) * t


def pose(frame):
    t = min(1.0, max(0.0, frame / FRAMES))
    pace = mix(t, 1 - (1 - t) ** 1.9, 0.55)
    soft = 3.4  # metres; the bigger, the calmer the last steps
    left = math.exp(mix(math.log(END.y + soft), math.log(soft), pace)) - soft
    part = max(0.0, left / END.y)
    z = END.z + (EYE.z - END.z) * part**1.40
    x = mix(0, END.x, smooth(t / 0.55))
    y = END.y - left
    aim_y = END.y + 6
    pitch = math.atan2(z - END.z, aim_y - y)
    yaw = math.atan2(END.x - x, aim_y - y) * smooth(t / 0.5)
    lens = mix(26.0 if SHAPE == "wide" else 25.6, LENS, smooth(t / 0.4))
    return x, y, z, pitch, yaw, lens, left


data = bpy.data.cameras.new("camera")
camera = bpy.data.objects.new("camera", data)
scene.collection.objects.link(camera)
scene.camera = camera
data.clip_start, data.clip_end = 0.05, 2000
if SHAPE == "wide":
    scene.render.resolution_x, scene.render.resolution_y = round(1920 * SCALE), round(1080 * SCALE)
    data.sensor_fit, data.sensor_width = "HORIZONTAL", 36
else:
    scene.render.resolution_x, scene.render.resolution_y = round(1080 * SCALE), round(1920 * SCALE)
    data.sensor_fit, data.sensor_height = "VERTICAL", 20.25

if sys.argv[8:] == ["name"]:
    # Only the letters, white on black, with everything that stands in front of them. dusk.py lights them up.
    for material in bpy.data.materials:
        for node in material.node_tree.nodes:
            if node.type == "EMISSION":
                for link in list(node.inputs["Color"].links):
                    material.node_tree.links.remove(link)
                node.inputs["Color"].default_value = (*([float(material.name == "name")] * 3), 1)

os.makedirs(OUT, exist_ok=True)
for frame in range(FIRST, LAST + 1, STEP):
    x, y, z, pitch, yaw, lens, left = pose(frame)
    camera.location, camera.rotation_euler, data.lens = (x, y, z), (math.pi / 2 - pitch, 0, -yaw), lens
    glow = mix(0.66, 1.0, smooth((14 - left) / 12))
    for paint in (barn_paint, hen_paint, whole_paint):
        paint.node_tree.nodes["light"].inputs[1].default_value = glow
    floor_paint.node_tree.nodes["light"].inputs[1].default_value = 0.6 * glow
    whole.hide_render = left > 0.004
    barn_near.hide_render, barn_far.hide_render = left > 12, left <= 12
    scene.render.filepath = f"{OUT}/{frame:04d}.png"
    bpy.ops.render.render(write_still=True)
print("flew", FIRST, LAST, flush=True)
