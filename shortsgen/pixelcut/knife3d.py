"""The pixel_cut knife in Blender: a real 3D chef's knife, animated per frame and rendered with Cycles over a
transparent film (knife + its shadow only; the board is composited in numpy with the same camera).

    /home/user/bvenv/bin/python shortsgen/pixelcut/knife3d.py job.json            # render frames
    /home/user/bvenv/bin/python shortsgen/pixelcut/knife3d.py --still out.png     # one preview frame

job.json: {"cam": 4x4, "lens": mm, "board": B, "hb": HB, "frames": [[f, 4x4 knife matrix, [x0, y0, x1, y1]], ...],
"all": [4x4 per frame, for motion blur], "out": dir, "samples": n, "threads": n}

Knife local frame (metres): origin at the heel of the edge, +x along the blade to the tip, +y up to the spine,
z across the blade. Blade 24 cm, 5 cm at the heel, 2.6 mm spine with a distal taper, the lower 45 % ground to
an edge; flat for 68 % of its length, then a belly up to the tip. Steel bolster, rounded pakkawood handle with
three rivets. Our own model.
"""
import json
import math
import sys

import bpy
import bmesh

BL, BH, T_SPINE = 0.24, 0.050, 0.0026


def _mat(name, base, metal=0.0, rough=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    return m


def _edge_y(u):
    return 0.0 if u < 0.68 else 0.013 * ((u - 0.68) / 0.32) ** 2


def _spine_y(u):
    return BH if u < 0.55 else BH - (BH - 0.013) * ((u - 0.55) / 0.45) ** 1.5


def _blade(steel, grind):
    NU, NV = 90, 16
    me = bpy.data.meshes.new("blade")
    bm = bmesh.new()
    rows = [0.0, 0.01, 0.025, 0.05, 0.09, 0.14, 0.2, 0.27, 0.35, 0.43, 0.45, 0.55, 0.68, 0.82, 0.94, 1.0]
    NV = len(rows) - 1
    V = {}
    for i in range(NU + 1):
        u = i / NU
        ye, ys = _edge_y(u), _spine_y(u)
        T = T_SPINE * (1 - 0.72 * u)
        for j, s in enumerate(rows):
            y = ye + (ys - ye) * s
            g = 0.03 + 0.97 * s / 0.45 if s < 0.45 else 1.0
            for side in (1, -1):
                V[i, j, side] = bm.verts.new((u * BL, y, side * T * g / 2))
    faces = []
    for i in range(NU):
        for j in range(NV):
            m = 1 if rows[j] < 0.45 else 0
            f = bm.faces.new((V[i, j, 1], V[i + 1, j, 1], V[i + 1, j + 1, 1], V[i, j + 1, 1])); f.material_index = m
            f = bm.faces.new((V[i, j + 1, -1], V[i + 1, j + 1, -1], V[i + 1, j, -1], V[i, j, -1])); f.material_index = m
        bm.faces.new((V[i, 0, -1], V[i + 1, 0, -1], V[i + 1, 0, 1], V[i, 0, 1])).material_index = 1
        bm.faces.new((V[i, NV, 1], V[i + 1, NV, 1], V[i + 1, NV, -1], V[i, NV, -1]))
    for j in range(NV):
        bm.faces.new((V[0, j, -1], V[0, j, 1], V[0, j + 1, 1], V[0, j + 1, -1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("blade", me)
    ob.data.materials.append(steel)
    ob.data.materials.append(grind)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.shade_smooth()
    return ob


def _box(name, x0, x1, y0, y1, hz, mat, bevel, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (x1 - x0, y1 - y0, 2 * hz)
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
    bpy.ops.object.transform_apply(scale=True, location=True)
    bv = ob.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments = bevel, seg
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def build_knife():
    steel = _mat("steel", (0.74, 0.75, 0.78), metal=1.0, rough=0.22)
    grind = _mat("grind", (0.86, 0.87, 0.9), metal=1.0, rough=0.1)
    bolster = _mat("bolster", (0.78, 0.79, 0.82), metal=1.0, rough=0.28)
    wood = bpy.data.materials.new("pakkawood")
    wood.use_nodes = True
    nt = wood.node_tree
    pb = nt.nodes["Principled BSDF"]
    pb.inputs["Roughness"].default_value = 0.45
    pb.inputs["Coat Weight"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 160.0, 160.0)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 1.0
    wv.inputs["Distortion"].default_value = 3.0
    wv.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.018, 0.008, 0.005, 1)
    ramp.color_ramp.elements[1].color = (0.11, 0.045, 0.022, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], pb.inputs["Base Color"])

    parts = [_blade(steel, grind)]
    bpy.context.collection.objects.link(parts[0])
    parts.append(_box("bolster", -0.016, 0.003, 0.006, 0.0495, 0.0058, bolster, 0.0025))
    parts.append(_box("handle", -0.135, -0.015, 0.012, 0.045, 0.0108, wood, 0.0085, 6))
    for x in (-0.042, -0.078, -0.114):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0034, depth=0.0222, location=(x, 0.0285, 0), vertices=32)
        rv = bpy.context.object
        rv.data.materials.append(bolster)
        bv = rv.modifiers.new("bevel", "BEVEL")
        bv.width, bv.segments = 0.0008, 2
        bpy.ops.object.shade_smooth()
        parts.append(rv)
    root = bpy.data.objects.new("knife", None)
    bpy.context.collection.objects.link(root)
    for p in parts:
        p.parent = root
    return root


def build_scene(job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = job.get("samples", 16)
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 0
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = job.get("threads", 2)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45
    B, HB = job["board"], job["hb"]

    knife = build_knife()

    # world: a soft studio gradient (bright above, dark below), so the steel reads as steel
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.06, 0.065, 0.07, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.42, 0.42, 0.44, 1)
    mapr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
    mapr.inputs["From Min"].default_value = -1
    mapr.inputs["From Max"].default_value = 1
    nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.8

    # key light from the front left, above; a softer fill from the right
    bpy.ops.object.light_add(type="AREA", location=(-0.45, -0.35, 0.75))
    key = bpy.context.object
    key.data.energy, key.data.size = 55, 0.45
    key.rotation_euler = (math.atan2(0.35, 0.75), -math.atan2(0.45, 0.75), 0)
    bpy.ops.object.light_add(type="AREA", location=(0.6, -0.2, 0.5))
    fill = bpy.context.object
    fill.data.energy, fill.data.size = 30, 0.8
    fill.rotation_euler = (math.atan2(0.2, 0.5), math.atan2(0.6, 0.5), 0)
    fill.data.use_shadow = False
    # a bright card in front, low, seen only in reflections: the polished flats catch it
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -0.55, 0.05))
    card = bpy.context.object
    card.scale = (0.9, 0.08, 1)
    card.rotation_euler = (math.radians(75), 0, 0)
    em = bpy.data.materials.new("card")
    em.use_nodes = True
    em.node_tree.nodes.remove(em.node_tree.nodes["Principled BSDF"])
    e = em.node_tree.nodes.new("ShaderNodeEmission")
    e.inputs["Strength"].default_value = 1.6
    em.node_tree.links.new(e.outputs["Emission"], em.node_tree.nodes["Material Output"].inputs["Surface"])
    card.data.materials.append(em)
    card.visible_camera = False
    card.visible_shadow = False
    card.visible_diffuse = False

    # the board: a holdout box (hides whatever is below the blocks' tops) with a shadow catcher on top,
    # and the table as a shadow catcher
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, HB / 2))
    box = bpy.context.object
    box.scale = (B, B, HB)
    box.is_holdout = True
    box.visible_shadow = False
    bpy.ops.mesh.primitive_plane_add(size=B, location=(0, 0, HB + 0.0002))
    top = bpy.context.object
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
    table = bpy.context.object
    for ob in (top, table):            # seen only in the steel's reflections; the shadows are drawn in numpy
        ob.visible_camera = False
        ob.visible_shadow = False
    dark = _mat("catcher", job.get("table_rgb", (0.012, 0.02, 0.016)), rough=0.9)   # what the steel reflects
    top.data.materials.append(_mat("boardref", job.get("board_rgb", (0.02, 0.018, 0.015)), rough=0.9))
    table.data.materials.append(dark)

    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.data.lens = job["lens"]
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.01
    from mathutils import Matrix
    cam.matrix_world = Matrix(job["cam"])
    sc.camera = cam
    return sc, knife


def main():
    from mathutils import Matrix
    if "--still" in sys.argv:
        out = sys.argv[-1]
        job = json.load(open(sys.argv[sys.argv.index("--still") + 1])) if len(sys.argv) > 3 else None
        sc, knife = build_scene(job)
        f, m, box = job["frames"][0]
        knife.matrix_world = Matrix(m)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        return
    job = json.load(open(sys.argv[-1]))
    sc, knife = build_scene(job)
    allm = job["all"]
    knife.rotation_mode = "QUATERNION"
    prev = None
    for f, m in enumerate(allm):                 # keyframes on every frame, for motion blur
        knife.matrix_world = Matrix(m)
        q = knife.rotation_quaternion.copy()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        knife.rotation_quaternion = q
        prev = q
        knife.keyframe_insert("location", frame=f + 1)
        knife.keyframe_insert("rotation_quaternion", frame=f + 1)
    sc.render.use_border = True
    sc.render.use_crop_to_border = False
    for f, m, (x0, y0, x1, y1) in job["frames"]:
        sc.frame_set(f + 1)
        sc.render.border_min_x, sc.render.border_max_x = max(0, x0 / 1080), min(1, x1 / 1080)
        sc.render.border_min_y, sc.render.border_max_y = max(0, 1 - y1 / 1920), min(1, 1 - y0 / 1920)
        sc.render.filepath = f"{job['out']}/k{f:04d}.png"
        bpy.ops.render.render(write_still=True)
        print("frame", f, flush=True)


main()
