"""Boards that look like wood: every board gets its own piece of the grain, knots and stains."""

import math
import random

import bpy


def linear(colour):
    """'#2b2725' as the linear values that Blender works with."""
    values = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values)


class Nodes:
    """A few shortcuts, because building a material node by node gets very long."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.surface = self.tree.nodes["Principled BSDF"]

    def new(self, kind, *inputs, out=0, **settings):
        node = self.tree.nodes.new(f"ShaderNode{kind}")
        for key, value in settings.items():
            if key[0].isupper():
                self.join(value, node.inputs[key.replace("_", " ")])
            else:
                setattr(node, key, value)
        for value, socket in zip(inputs, node.inputs):
            self.join(value, socket)
        return node.outputs[out]

    def join(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            if socket.type == "RGBA" and len(value) == 3:
                value = (*value, 1)
            socket.default_value = value

    def maths(self, operation, a, b=0.0):
        return self.new("Math", a, b, operation=operation)

    def ramp(self, value, *stops):
        node = self.tree.nodes.new("ShaderNodeValToRGB")
        points = node.color_ramp.elements
        while len(points) < len(stops):
            points.new(0.5)
        for point, (position, colour) in zip(points, stops):
            point.position, point.color = position, (*colour, 1)
        self.join(value, node.inputs[0])
        return node.outputs[0]

    def blend(self, amount, a, b):
        node = self.tree.nodes.new("ShaderNodeMix")
        node.data_type = "RGBA"
        for value, i in ((amount, 0), (a, 6), (b, 7)):
            self.join(value, node.inputs[i])
        return node.outputs[2]


def wood(name, dark, middle, light, stain, grain=1.0, rough=0.62, scale=1.0, wear=0.55, paint=None):
    """The grain runs along z. `scale` is how many metres one unit is. `paint` is (colour, how much is left)."""
    n = Nodes(name)
    dark, middle, light, stain = map(linear, (dark, middle, light, stain))
    board = n.new("Attribute", out=2, attribute_name="board", attribute_type="OBJECT")
    apart = n.new("VectorMath", (13.7, 31.1, 57.3), operation="SCALE", Scale=board)
    place = n.new("VectorMath", n.new("TexCoord", out=3), (scale,) * 3, operation="MULTIPLY")
    place = n.new("VectorMath", place, apart)

    def noise(across, along, detail, rough, twist=0.0):
        where = n.new("Mapping", place, Scale=(across, across, along))
        return n.new("TexNoise", where, Scale=1.0, Detail=detail, Roughness=rough, Distortion=twist)

    fine = noise(150 * grain, 3.2, 8, 0.62, 0.35)
    wide = noise(34 * grain, 0.9, 5, 0.6, 1.1)
    streaks = noise(46, 0.55, 3, 0.5)
    knots = n.new("TexVoronoi", n.new("Mapping", place, Scale=(6.5, 6.5, 1.35)), Scale=1.0)
    knots = n.new("MapRange", knots, 0.03, 0.16, 1.0, 0.0)

    lines = n.maths("ADD", n.maths("MULTIPLY", fine, 0.55), n.maths("MULTIPLY", wide, 0.45))
    colour = n.ramp(lines, (0.30, dark), (0.47, middle), (0.66, light))
    stains = n.ramp(noise(3, 1.1, 4, 0.6), (0.42, (0, 0, 0)), (0.70, (1, 1, 1)))
    colour = n.blend(n.maths("MULTIPLY", stains, wear), colour, stain)
    chance = n.new("TexWhiteNoise", noise_dimensions="1D", W=board)
    colour = n.new("HueSaturation", Color=colour, Value=n.maths("ADD", n.maths("MULTIPLY", chance, 0.55), 0.72))
    wet = n.ramp(streaks, (0.55, (0, 0, 0)), (0.72, (1, 1, 1)))
    colour = n.blend(n.maths("MULTIPLY", wet, 0.45), colour, tuple(v * 0.35 for v in dark))
    colour = n.blend(n.maths("MULTIPLY", knots, 0.82), colour, tuple(v * 0.42 for v in dark))
    height = n.maths("ADD", fine, n.maths("MULTIPLY", wide, 0.6))
    height = n.maths("SUBTRACT", height, n.maths("MULTIPLY", knots, 0.5))
    depth = 0.006
    if paint:
        tint, left = paint
        tint = linear(tint)
        patches = n.maths("ADD", n.maths("MULTIPLY", noise(9, 1.6, 6, 0.65, 0.4), 0.7), n.maths("MULTIPLY", fine, 0.3))
        bare = n.ramp(patches, (left, (0, 0, 0)), (left + 0.05, (1, 1, 1)))
        shade = n.maths("ADD", n.maths("MULTIPLY", chance, 0.30), 0.85)
        coat = n.new("HueSaturation", Color=tint, Value=n.maths("MULTIPLY", shade, n.maths("ADD", 0.72, n.maths("MULTIPLY", lines, 0.55))))
        colour = n.blend(bare, coat, colour)
        height = n.maths("SUBTRACT", n.maths("MULTIPLY", height, 0.55), n.maths("MULTIPLY", bare, 0.35))
    n.join(colour, n.surface.inputs["Base Color"])
    n.join(rough, n.surface.inputs["Roughness"])
    n.join(0.25, n.surface.inputs["Specular IOR Level"])
    n.join(n.new("Bump", Strength=0.85, Distance=depth / scale, Height=height), n.surface.inputs["Normal"])
    return n.material


CUBE = [(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]
SIDES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


class Carpenter:
    """Cuts boards. The grain always runs along the longest side."""

    def __init__(self, seed=7):
        self.chance = random.Random(seed)
        self.boards = 0

    def board(self, middle, size, material, turn=0.0, bevel=0.004):
        self.boards += 1
        long = max(range(3), key=lambda i: size[i])
        order = {0: (2, 1, 0), 1: (0, 2, 1), 2: (0, 1, 2)}[long]
        mesh = bpy.data.meshes.new("board")
        mesh.from_pydata([tuple(v[i] * size[order[i]] for i in range(3)) for v in CUBE], [], SIDES)
        mesh.materials.append(material)
        thing = bpy.data.objects.new("board", mesh)
        thing["board"] = self.boards * 0.618 % 1 * 9
        lean = {0: (0, math.pi / 2 + turn, 0), 1: (math.pi / 2, turn, 0), 2: (0, turn, 0)}[long]
        thing.rotation_euler = (lean[0] + self.chance.uniform(-0.0015, 0.0015), lean[1], lean[2] + self.chance.uniform(-0.002, 0.002))
        thing.location = middle
        edge = thing.modifiers.new("edge", "BEVEL")
        edge.width, edge.segments = bevel, 2
        bpy.context.scene.collection.objects.link(thing)
        return thing
