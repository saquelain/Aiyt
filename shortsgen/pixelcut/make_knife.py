"""Model a chef's knife in Blender and render it straight down as a sprite with alpha (our own work, committed).

    /home/user/bvenv/bin/python shortsgen/pixelcut/make_knife.py /abs/path/knife.png

Blade along +X (tip at +X), spine at +Y, handle at -X. Steel with a brighter grind along the edge, a bolster,
a walnut handle with three steel rivets. Lit from the top left, rendered with Cycles, transparent film.
"""
import math
import sys

import bpy
import bmesh
from mathutils import Vector

OUT = sys.argv[-1]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 2400, 560
sc.view_settings.view_transform = "Standard"


def mat(name, base, metal=0.0, rough=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return m, b


def outline_mesh(name, pts, thick, bevel, m):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z += thick
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(m)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, 3, "ANGLE"
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


# blade: straight spine at y = +0.21, edge curving up to the tip at x = 2.0
L, Wd = 2.0, 0.42
top, edge = [], []
for i in range(61):
    u = i / 60
    x = u * L
    edge_y = 0.21 - Wd * (1 - u ** 2.6) ** 0.9 if u < 1 else 0.21
    edge.append((x, edge_y))
spine = [(L * (1 - i / 30), 0.21 - 0.012 * (1 - i / 30) ** 4 * 0) for i in range(31)]
blade_pts = edge + spine[1:-1] + [(0, 0.21)]
steel, sb = mat("steel", (0.62, 0.64, 0.67), metal=1.0, rough=0.26)
blade = outline_mesh("blade", blade_pts, 0.018, 0.006, steel)

# grind: a brighter, smoother band along the edge
grind_pts = [(x, y) for x, y in edge] + [(x, y + 0.075 * (1 - (x / L) ** 3)) for x, y in reversed(edge)]
grind_m, _ = mat("grind", (0.92, 0.93, 0.95), metal=1.0, rough=0.08)
grind = outline_mesh("grind", grind_pts, 0.002, 0, grind_m)
grind.location.z = 0.018

# bolster
bol_m, _ = mat("bolster", (0.7, 0.71, 0.74), metal=1.0, rough=0.3)
bol = outline_mesh("bolster", [(-0.10, 0.215), (0.02, 0.215), (0.06, 0.12), (0.06, -0.21), (-0.10, -0.06)], 0.07, 0.015, bol_m)
bol.location.z = -0.026

# handle: walnut with a procedural grain
wood = bpy.data.materials.new("walnut")
wood.use_nodes = True
nt = wood.node_tree
pb = nt.nodes["Principled BSDF"]
pb.inputs["Roughness"].default_value = 0.42
pb.inputs["Coat Weight"].default_value = 0.35
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (0.5, 9.0, 1.0)
wv = nt.nodes.new("ShaderNodeTexWave")
wv.bands_direction = "Y"
wv.inputs["Scale"].default_value = 1.6
wv.inputs["Distortion"].default_value = 1.8
wv.inputs["Detail"].default_value = 3.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.025, 0.011, 0.006, 1)
ramp.color_ramp.elements[1].color = (0.085, 0.04, 0.02, 1)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], pb.inputs["Base Color"])
hp = []
for i in range(41):
    u = i / 40
    x = -0.10 - u * 1.05
    hp.append((x, 0.13 + 0.025 * math.sin(u * math.pi) - 0.03 * u))
for i in range(41):
    u = 1 - i / 40
    x = -0.10 - u * 1.05
    hp.append((x, -0.11 - 0.035 * math.sin(u * math.pi * 0.9) + 0.02 * u ** 3))
handle = outline_mesh("handle", hp, 0.11, 0.04, wood)
handle.location.z = -0.046

# rivets
for x in (-0.3, -0.62, -0.94):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.028, depth=0.02, location=(x, 0.01, 0.066), vertices=32)
    rv = bpy.context.object
    rv.data.materials.append(steel)
    bv = rv.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments = 0.006, 2

# a slight roll so the steel catches light across its width
for ob in list(sc.objects):
    ob.rotation_euler.x += math.radians(6)

# light and world
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bgn = w.node_tree.nodes["Background"]
grad_tc = w.node_tree.nodes.new("ShaderNodeTexCoord")
grad = w.node_tree.nodes.new("ShaderNodeTexGradient")
gramp = w.node_tree.nodes.new("ShaderNodeValToRGB")
gramp.color_ramp.elements[0].color = (0.08, 0.08, 0.09, 1)
gramp.color_ramp.elements[1].color = (0.85, 0.84, 0.82, 1)
w.node_tree.links.new(grad_tc.outputs["Generated"], grad.inputs["Vector"])
w.node_tree.links.new(grad.outputs["Fac"], gramp.inputs["Fac"])
w.node_tree.links.new(gramp.outputs["Color"], bgn.inputs["Color"])
bgn.inputs["Strength"].default_value = 0.6
bpy.ops.object.light_add(type="AREA", location=(-1.0, 2.2, 3.2))
key = bpy.context.object
key.data.energy, key.data.size = 420, 2.5
key.rotation_euler = (math.radians(-35), math.radians(-15), 0)
bpy.ops.object.light_add(type="AREA", location=(2.0, -1.5, 2.5))
fill = bpy.context.object
fill.data.energy, fill.data.size = 220, 3
fill.rotation_euler = (math.radians(30), math.radians(25), 0)

# camera straight down, orthographic, framing x in [-1.2, 2.05]
bpy.ops.object.camera_add(location=(0.42, 0.0, 6.0), rotation=(0, 0, 0))
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 3.32
sc.camera = cam
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("wrote", OUT)
