"""soft_drop: one soft ball is dropped into a marble shelf through a hole is smaller than the ball, once per
softness level. Real Blender cloth with volume-keeping pressure (a water balloon); Cycles render.

    /home/user/bvenv/bin/python scene.py job.json

job: {levels: [{soft, k, p, damp}], run_frames, fps, samples, threads, theme, ball_rgb, out,
      mode: "sim" | "render", runs: [indices to do], frames: [per run: null or [first, last]]}
sim    writes {out}/sim.json: per run, per frame: centre (x, z), height, width, lowest z, speed
render writes {out}/r{run}_{frame:03d}.png (1080x1920)
All our own models: shelf, gold strip, plinth, wall. Coordinates: x right, z up, camera at -y.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

job = json.load(open(sys.argv[-1]))
OUT = job["out"]
os.makedirs(OUT, exist_ok=True)
R = 0.1                      # ball radius (m)
HOLE = 0.065                 # hole radius, smaller than the ball
PZ = 0.55                    # shelf centre height
PT = 0.04                    # shelf thickness
FRONT = 0.17                 # the shelf's front edge is this far in front of the hole
DROP = 0.74                  # ball start height (clears the caption)
THEMES = {
    "lilac": dict(wall=(0.5, 0.43, 0.64), floor=(0.44, 0.38, 0.57)),
    "teal": dict(wall=(0.33, 0.55, 0.55), floor=(0.28, 0.47, 0.47)),
    "sand": dict(wall=(0.78, 0.68, 0.56), floor=(0.7, 0.6, 0.48)),
    "sky": dict(wall=(0.56, 0.66, 0.78), floor=(0.48, 0.58, 0.7)),
}


def lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def principled(name, col, rough=0.3, metal=0.0, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.05, 0.02, 0.02)
    return m, b


def marble(name="marble"):
    """White marble: grey veins from a warped noise, polished."""
    m, b = principled(name, (0.93, 0.92, 0.9), rough=0.18, coat=0.4)
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.0
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Distortion"].default_value = 4.0
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 2.2
    wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*lin((0.55, 0.55, 0.57)), 1)
    ramp.color_ramp.elements[1].position = 0.22
    ramp.color_ramp.elements[1].color = (*lin((0.94, 0.93, 0.91)), 1)
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Color"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def collide(ob, thick=0.003, fr=2.0):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_add(type="COLLISION")
    ob.collision.thickness_outer = thick
    ob.collision.cloth_friction = fr


def add(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def build(theme, ball_rgb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    th = THEMES[theme]
    gold, _ = principled("gold", (1.0, 0.76, 0.36), rough=0.22, metal=1.0)
    mar = marble()
    wall_m, _ = principled("wall", th["wall"], rough=0.85)
    floor_m, _ = principled("floor", th["floor"], rough=0.7)
    # wall and floor (a soft studio cove)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0.45, 2.5), rotation=(math.pi / 2, 0, 0))
    add(bpy.context.object, wall_m)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, -2.5, 0))
    fl = add(bpy.context.object, floor_m)
    collide(fl)
    # the shelf: a thin marble slab built into the wall, a round hole smaller than the ball, rounded edges,
    # a gold strip along its front edge. Seen from the side, so the squeeze shows above and below it.
    bpy.ops.mesh.primitive_cube_add(location=(0, (0.45 - FRONT) / 2, PZ))
    sl = bpy.context.object
    sl.scale = (0.42, (0.45 + FRONT) / 2, PT / 2)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=HOLE, depth=0.3, location=(0, 0, PZ))
    cut = bpy.context.object
    bo = sl.modifiers.new("hole", "BOOLEAN")
    bo.operation, bo.object, bo.solver = "DIFFERENCE", cut, "EXACT"
    bpy.context.view_layer.objects.active = sl
    bpy.ops.object.modifier_apply(modifier="hole")
    bpy.data.objects.remove(cut)
    bv = sl.modifiers.new("round", "BEVEL")
    bv.width, bv.segments, bv.limit_method = 0.009, 4, "ANGLE"
    bpy.ops.object.modifier_apply(modifier="round")
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    add(sl, mar)
    collide(sl)
    bpy.ops.mesh.primitive_cube_add(location=(0, -FRONT - 0.002, PZ))
    st = bpy.context.object
    st.scale = (0.405, 0.004, PT * 0.18)
    add(st, gold)
    bpy.ops.mesh.primitive_torus_add(major_radius=HOLE + 0.022, minor_radius=0.0045, location=(0, 0, PZ + PT / 2 - 0.002),
                                     major_segments=160, minor_segments=16)
    bpy.ops.object.shade_smooth()
    add(bpy.context.object, gold)                  # an inlaid gold ring shows where the hole is
    # the plinth below: a marble drum with a gold band and a shallow dish on top
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.2, depth=0.26, location=(0, 0, 0.13))
    pl = bpy.context.object
    bpy.ops.object.modifier_add(type="BEVEL")
    pl.modifiers["Bevel"].width = 0.01
    pl.modifiers["Bevel"].segments = 3
    bpy.ops.object.modifier_apply(modifier="Bevel")
    bpy.ops.object.shade_smooth()
    add(pl, mar)
    collide(pl)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.203, depth=0.018, location=(0, 0, 0.2))
    bpy.ops.object.shade_smooth()
    add(bpy.context.object, gold)
    # the ball
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=R, location=(0.012, 0, job.get("ball_z", DROP)))
    ball = bpy.context.object
    bpy.ops.object.shade_smooth()
    bm, _ = principled("ball", ball_rgb, rough=0.14, coat=0.6)
    add(ball, bm)
    return ball


def cloth(ball, lv, n):
    bpy.context.view_layer.objects.active = ball
    bpy.ops.object.modifier_add(type="CLOTH")
    cm = ball.modifiers["Cloth"]
    c = cm.settings
    k = lv["k"]
    c.quality = 12
    c.mass = 0.3
    c.air_damping = 0.4
    c.tension_stiffness = c.compression_stiffness = c.shear_stiffness = k
    c.bending_stiffness = max(0.5, k * 0.2)
    c.tension_damping = c.compression_damping = c.shear_damping = lv.get("damp", 5.0)
    c.use_pressure = True
    c.uniform_pressure_force = 0.0
    c.target_volume = 4 / 3 * math.pi * R ** 3
    c.pressure_factor = lv["p"]
    cm.collision_settings.distance_min = 0.003
    cm.collision_settings.collision_quality = 5
    cm.point_cache.frame_start = 1
    cm.point_cache.frame_end = n + 1
    if lv.get("slow"):            # slow motion through the squeeze: [first frame, time scale, frames of it]
        f0, k, m = lv["slow"]
        for fr, v in ((1, 1.0), (f0, 1.0), (f0 + 1, k), (f0 + m, k), (f0 + m + 1, 1.0)):
            c.time_scale = v
            c.keyframe_insert("time_scale", frame=fr)     # flat keys: each change takes one frame
    # the physics runs on the 642-vertex ball it was tuned on; a subdivision after it smooths the look
    sm = ball.modifiers.new("unwrinkle", "SMOOTH")       # cloth buckles into paper-like folds; jelly doesn't
    sm.factor = 0.7
    sm.iterations = lv.get("smooth", 6)
    sub = ball.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return cm


def stage(job):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = job.get("samples", 24)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 2
    sc.cycles.diffuse_bounces = 2
    sc.render.threads_mode = "FIXED"
    sc.render.threads = job.get("threads", 2)
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.render.fps = job.get("fps", 30)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.55, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.18
    # a big soft key from the top left, a fill from the right, a rim from behind
    for name, loc, rot, size, energy in (("key", (-1.2, -1.6, 2.2), (0.9, 0, -0.55), 1.6, 380),
                                         ("fill", (1.5, -1.4, 1.0), (1.2, 0, 0.8), 1.2, 60),
                                         ("top", (0, -0.2, 2.4), (0.15, 0, 0), 1.0, 90)):
        bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
        L = bpy.context.object
        L.data.size = size
        L.data.energy = energy
    # camera: looking slightly down at the course, the whole course fills the height
    bpy.ops.object.camera_add(location=(0, -2.3, 1.02), rotation=(math.radians(78.5), 0, 0))
    cam = bpy.context.object
    cam.data.lens = 44
    cam.data.shift_y = job.get("shift_y", 0.0)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    sc.camera = cam
    return sc, cam


def static_objects(ball):
    return [o for o in bpy.data.objects if o.type == "MESH" and o != ball]


def ball_box(ball, sc, cam, pad):
    from bpy_extras.object_utils import world_to_camera_view
    e = ball.evaluated_get(bpy.context.evaluated_depsgraph_get())
    xs, ys = [], []
    for v in e.data.vertices:
        p = world_to_camera_view(sc, cam, e.matrix_world @ v.co)
        xs.append(p.x)
        ys.append(p.y)
    # the shadows fall right and down (key light from the top left), reflections below: pad more there
    return (max(0, min(xs) - pad * 0.6), min(1, max(xs) + pad * 1.6),
            max(0, min(ys) - pad * 1.4 * 9 / 16), min(1, max(ys) + pad * 0.5 * 9 / 16))


def main():
    runs = job.get("runs") or list(range(len(job["levels"])))
    n = job["run_frames"]
    sims = {}
    for ri in runs:
        lv = job["levels"][ri]
        ball = build(job.get("theme", "lilac"), tuple(job.get("ball_rgb", (0.86, 0.12, 0.08))))
        sc, cam = stage(job)
        sc.frame_start, sc.frame_end = 1, n + 1
        cloth(ball, lv, n)
        rng = job.get("frames", [None] * len(job["levels"]))[ri] if job["mode"] == "render" else None
        if job["mode"] == "bg":                   # the course alone, once, clean
            ball.hide_render = not job.get("show_ball")
            if job.get("pct"):
                sc.render.resolution_percentage = job["pct"]
            sc.cycles.samples = job.get("bg_samples", 96)
            sc.render.filepath = f"{OUT}/bg.png"
            bpy.ops.render.render(write_still=True)
            return
        if job["mode"] == "render":   # the whole scene, but only inside the ball's box (blended into bg.png)
            sc.render.use_border = True
            sc.render.use_crop_to_border = True
            bp = f"{OUT}/box{ri}.json"
            boxes = json.load(open(bp)) if os.path.exists(bp) else {}
        rec = []
        for f in range(1, n + 1):
            sc.frame_set(f)
            if job["mode"] == "sim":
                e = ball.evaluated_get(bpy.context.evaluated_depsgraph_get())
                vs = [e.matrix_world @ v.co for v in e.data.vertices]   # (subdivided: same shape)
                xs = [v.x for v in vs]
                zs = [v.z for v in vs]
                rec.append([round(sum(xs) / len(xs), 4), round(sum(zs) / len(zs), 4), round(max(zs) - min(zs), 4),
                            round(max(xs) - min(xs), 4), round(min(zs), 4)])
            elif f - 1 in set(rng or []):
                x0, x1, y0, y1 = ball_box(ball, sc, cam, 0.12)
                sc.render.border_min_x, sc.render.border_max_x = x0, x1
                sc.render.border_min_y, sc.render.border_max_y = y0, y1
                sc.render.filepath = f"{OUT}/r{ri}_{f - 1:03d}.png"
                bpy.ops.render.render(write_still=True)
                boxes[str(f - 1)] = [x0, x1, y0, y1]
                json.dump(boxes, open(f"{OUT}/box{ri}.json", "w"))
        sims[ri] = rec
    if job["mode"] == "sim":
        json.dump(sims, open(f"{OUT}/sim.json", "w"))


main()
