"""Render marble_music in real Blender (Cycles path tracing): soft area-light shadows, real glass and
gloss, bloom via the compositor. Same plan as the three.js stage (shortsgen/formats/marble_music.py).

Run with the bpy venv (Python 3.11 + the `bpy` wheel from PyPI):
    /home/user/bvenv/bin/python blender_render.py plan.json outdir [first last]

Models: if shortsgen/marble/assets/kit.blend exists (made by the owner), its objects are used:
  INST_*   instruments (origin at the middle of the surface the marble strikes, local X along the
           instrument, local +Z out of the strike surface; mounts/pegs parented to it). One is picked per
           note, cycling by song. Its materials' Emission Strength is animated on each hit.
  MARBLE   the marble (origin at its centre, 1 unit diameter is rescaled to the plan's marble size)
  WALL     optional backdrop (otherwise a plaster wall is made)
Otherwise stand-in models are built here: glass tube chimes on steel pegs, a glossy swirl marble.
Coordinates: the plan is y-up with the wall at z=0 and the marble in front (+z); Blender is z-up with
the wall in the XZ plane and the camera at -y, so (x, y, z) -> (x, -z, y).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
plan = json.load(open(argv[0]))
out = argv[1]
first = int(argv[2]) if len(argv) > 2 else 0
last = int(argv[3]) if len(argv) > 3 else len(plan["frames"]) - 1
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "assets", "kit.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS = plan.get("fps", 30)


def P(x, y, z=0.0):
    return Vector((x, -z, y))


def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)   # sRGB -> linear


def principled(name, col, rough=0.3, metal=0.0, trans=0.0, coat=0.0, emit_col=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Coat Weight"].default_value = coat
    if emit_col:
        b.inputs["Emission Color"].default_value = (*emit_col, 1)
        b.inputs["Emission Strength"].default_value = 0.0
    return m


# ---------- wall ----------
wall_col = hexcol(plan["wall"])
wm = bpy.data.materials.new("wall")
wm.use_nodes = True
nt = wm.node_tree
bs = nt.nodes["Principled BSDF"]
bs.inputs["Roughness"].default_value = 0.88
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 60
noise.inputs["Detail"].default_value = 8
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.06
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
if plan.get("tiles"):
    tex = nt.nodes.new("ShaderNodeTexBrick")
    tex.offset = 0.0
    tex.inputs["Scale"].default_value = 1.0
    tex.inputs["Color1"].default_value = (*wall_col, 1)
    tex.inputs["Color2"].default_value = (*wall_col, 1)
    tex.inputs["Mortar"].default_value = (*[min(1, c * 1.6 + 0.08) for c in wall_col], 1)
    tex.inputs["Mortar Size"].default_value = 0.012
    tex.inputs["Brick Width"].default_value = 1.0
    tex.inputs["Row Height"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")              # the plane is 1 x 1 scaled up: tiles in metres again
    mp.inputs["Scale"].default_value = (60, max(f[2] for f in plan["frames"]) - min(f[2] for f in plan["frames"]) + 40, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
else:
    bs.inputs["Base Color"].default_value = (*wall_col, 1)

ys = [f[2] for f in plan["frames"]]
mid_y = (max(ys) + min(ys)) / 2
span = max(ys) - min(ys) + 40
bpy.ops.mesh.primitive_plane_add(size=1, location=P(0, mid_y, 0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wall.scale = (60, span, 1)
wall.data.materials.append(wm)

# ---------- instruments ----------
kit = []
marble_src = None
if os.path.exists(KIT):
    with bpy.data.libraries.load(KIT, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is None:
            continue
        if o.name.startswith("INST_") and o.parent is None:
            kit.append(o)
        elif o.name.startswith("MARBLE"):
            marble_src = o
        elif o.name.startswith("WALL"):
            sc.collection.objects.link(o)
            wall.hide_render = True

steel = principled("steel", (0.78, 0.8, 0.84), rough=0.22, metal=1.0)
tubes = []          # (time, [emission sockets])
for i, b in enumerate(plan["bars"]):
    col = hexcol(b["color"])
    loc = P(b["x"], b["y"], b["z"])
    rot = (0, -b["angle"], 0)
    sockets = []
    if kit:
        src = kit[b.get("kind", i) % len(kit)]         # one instrument per phrase, like a real xylophone
        root = src.copy()
        root.data = src.data.copy() if src.data else None
        sc.collection.objects.link(root)
        for ch in src.children_recursive:
            c2 = ch.copy()
            sc.collection.objects.link(c2)
            c2.parent = root
        root.location = loc
        root.rotation_euler = (math.pi / 2, -b["angle"], 0)
        root.scale.x = b["len"]                         # kit instruments are 1 m long
        for o in [root] + list(root.children_recursive):
            for slot in getattr(o, "material_slots", []):
                if slot.material and slot.material.use_nodes:
                    m = slot.material.copy()
                    slot.material = m
                    if m.name.startswith("TONE"):       # the one material that takes the song colour
                        bsdf = m.node_tree.nodes["Principled BSDF"]
                        top = max(col)
                        bsdf.inputs["Base Color"].default_value = (*col, 1)
                        bsdf.inputs["Emission Color"].default_value = (*[0.9 * (v / top) ** 1.7 for v in col], 1)
                    for n in m.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            sockets.append(n.inputs["Emission Strength"])
    else:
        m = principled(f"tube{i}", col, rough=0.07, trans=0.35, coat=1.0, emit_col=col)
        bpy.ops.mesh.primitive_cylinder_add(radius=b["r"], depth=b["len"], vertices=40,
                                            location=loc, rotation=(0, math.pi / 2 - b["angle"], 0))
        t = bpy.context.object
        bpy.ops.object.shade_smooth()
        t.data.materials.append(m)
        sockets.append(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"])
        rim = principled(f"rim{i}", tuple(c * 0.25 for c in col), rough=0.3, metal=0.3)
        for sx in (-1, 1):
            e = Vector((math.cos(b["angle"]), 0, math.sin(b["angle"]))) * (sx * b["len"] / 2)
            bpy.ops.mesh.primitive_torus_add(major_radius=b["r"] * 0.98, minor_radius=b["r"] * 0.13,
                                             location=loc + e, rotation=(0, math.pi / 2 - b["angle"], 0))
            bpy.ops.object.shade_smooth()
            bpy.context.object.data.materials.append(rim)
        for sx in (-0.3, 0.3):
            e = Vector((math.cos(b["angle"]), 0, math.sin(b["angle"]))) * (sx * b["len"])
            base = loc + e
            bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=b["z"], vertices=16,
                                                location=(base.x, base.y / 2, base.z), rotation=(math.pi / 2, 0, 0))
            bpy.ops.object.shade_smooth()
            bpy.context.object.data.materials.append(steel)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=0.04, vertices=24,
                                                location=(base.x, -0.02, base.z), rotation=(math.pi / 2, 0, 0))
            bpy.context.object.data.materials.append(steel)
    tubes.append((b["t"], sockets))

# ---------- marble ----------
R = plan["r"]
if marble_src is not None:
    marble = marble_src
    sc.collection.objects.link(marble)
    d = max(marble.dimensions) or 1
    marble.scale = [s * 2 * R / d for s in marble.scale]
else:
    mm = bpy.data.materials.new("marble")
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.03
    bs.inputs["Coat Weight"].default_value = 1.0
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 6
    wave.inputs["Detail"].default_value = 2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c0, c1, c2 = (hexcol(c) for c in plan["marble"])
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (*c0, 1)
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=64, ring_count=32)
    marble = bpy.context.object
    bpy.ops.object.shade_smooth()
    marble.data.materials.append(mm)

# ---------- light, world, camera ----------
bpy.ops.object.light_add(type="AREA")
key = bpy.context.object
key.data.energy = 1500 * plan.get("key", 1.6) / 1.6
key.data.size = 5
bpy.ops.object.light_add(type="AREA")
fill = bpy.context.object
fill.data.energy = 300
fill.data.size = 8
world = sc.world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (*[c * 0.6 + 0.1 for c in wall_col], 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

bpy.ops.object.camera_add()
cam = bpy.context.object
sc.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.angle = math.radians(plan["fov"])
bpy.ops.object.empty_add()
aim = bpy.context.object
tr = cam.constraints.new("TRACK_TO")
tr.target = aim
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"
for L, off in ((key, (-6, 9, 9)), (fill, (5, -2, 10))):
    tr2 = L.constraints.new("TRACK_TO")
    tr2.target = aim
    tr2.track_axis = "TRACK_NEGATIVE_Z"
    tr2.up_axis = "UP_Y"

# ---------- render settings ----------
scale = plan.get("blender_scale", 0.5)
sc.render.resolution_x = int(plan["width"] * scale) // 2 * 2
sc.render.resolution_y = int(plan["height"] * scale) // 2 * 2
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = plan.get("samples", 16)
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 1
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 4
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Base Contrast"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 93

# bloom on the lit tubes (compositor glare)
if bpy.app.version >= (5, 0, 0):                        # Blender 5: the compositor is a node group with an output
    ct = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
    ct.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = ct
    rl = ct.nodes.new("CompositorNodeRLayers")
    gl = ct.nodes.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Threshold"].default_value = 1.0
    gl.inputs["Strength"].default_value = 0.5
    gl.inputs["Size"].default_value = 0.5
    ct.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ct.links.new(gl.outputs["Image"], ct.nodes.new("NodeGroupOutput").inputs["Image"])

idle, lit, flash = plan["idle"], plan["lit"] * 0.7, plan["flash"] * 1.6
for i in range(first, last + 1):
    t, mx, my, roll, cx, cy = plan["frames"][i]
    marble.location = P(mx, my, plan["mz"])
    marble.rotation_euler = (0.4, roll, 0.2)
    for tt, socks in tubes:
        age = t - tt
        e = idle if age < 0 else lit + (flash - lit) * math.exp(-age * 7)
        for s in socks:
            s.default_value = e
    aim.location = P(cx, cy + plan["look"], 0.3)
    cam.location = P(cx + plan["cam"][0], cy + plan["cam"][1], plan["cam"][2])
    key.location = P(cx - 6, cy + 9, 9)
    fill.location = P(cx + 5, cy - 2, 10)
    sc.render.filepath = os.path.join(out, f"{i:06d}.jpg")
    bpy.ops.render.render(write_still=True)
    print(f"frame {i}/{last}", flush=True)
