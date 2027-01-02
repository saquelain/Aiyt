"""Blender shots for the explainer "What if you stacked every smartphone sold in one year?".

    /home/user/bvenv/bin/python phones_scene.py job.json
job: {shot, n (frames), fps, res: [w, h], samples, threads, out, tex, first, last, h0, h1, grow: [u0, u1]}
Renders {out}/{shot}_{i:04d}.png for frames first..last (0-based) and writes {out}/{shot}_h.json with the
stack height (m) on every frame, which the counter overlay reads. The stack grows as h0 * (h1/h0)^ease(u)
between grow[0] and grow[1] (fractions of the shot), so it speeds up like the numbers do.
All models are our own (procedural): phone, desk, person, Qutub Minar, Burj Khalifa, city, mountains,
Space Station, globe. The Earth map is NASA's public-domain "Land ocean ice" (out/explain/tex).
Units: metres, except the orbit shot (km) and the globe shots (Earth radius = 1).
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

job = json.load(open(sys.argv[-1]))
OUT = job["out"]
os.makedirs(OUT, exist_ok=True)
PHONE = (0.0735, 0.160, 0.008)          # width, length, thickness (m)
ER = 6371.0                              # Earth radius (km)


# ---------- helpers ----------
def lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def mat(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


def node(m, kind, **kw):
    n = m.node_tree.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def link(m, a, b):
    m.node_tree.links.new(a, b)


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def put(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


def bevel(ob, w, seg=3):
    md = ob.modifiers.new("bev", "BEVEL")
    md.width, md.segments, md.limit_method = w, seg, "ANGLE"
    return md


def box(loc, size, m=None, name="box"):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # (5.0 applies all by default)
    if m:
        put(ob, m)
    return ob


def cyl(loc, r, d, m=None, v=48, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d, location=loc)
    ob = bpy.context.object
    if m:
        put(ob, m)
    return ob


def sphere(loc, r, m=None, seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    ob = bpy.context.object
    smooth(ob)
    if m:
        put(ob, m)
    return ob


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def height(u):
    g0, g1 = job.get("grow", [0.1, 0.9])
    e = ease((u - g0) / max(1e-6, g1 - g0))
    h0, h1 = job["h0"], job["h1"]
    return h0 * (h1 / h0) ** e if h0 > 0 else h1 * e


def stage(world="studio"):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = job.get("samples", 8)
    sc.cycles.use_denoising = True
    sc.cycles.denoising_quality = "FAST"       # 01-02: 10 s -> 4 s a frame on 4 cores, same look at 8 samples
    sc.cycles.denoising_prefilter = "NONE"
    sc.cycles.max_bounces = 4
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.diffuse_bounces = 2
    sc.render.threads_mode = "FIXED"
    sc.render.threads = job.get("threads", 1)
    sc.render.resolution_x, sc.render.resolution_y = job.get("res", [720, 1280])
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = job.get("exposure", 0.0)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    return sc, w


def world_color(w, top, bottom=None, strength=1.0):
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    if bottom is None:
        bg.inputs["Color"].default_value = (*lin(top), 1)
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*lin(bottom), 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*lin(top), 1)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1
    mr.inputs["From Max"].default_value = 1
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])


def world_sky(w, sun_el=35, strength=0.6):
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_el)
        sky.sun_rotation = math.radians(200)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def world_stars(w, base=(0.0, 0.0, 0.01), density=1.0):
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 420 * density
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.03
    ramp.color_ramp.elements[1].color = (*lin(base), 1)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


def sun(rot, energy=3.0, ang=2.0, col=(1, 0.97, 0.92)):
    bpy.ops.object.light_add(type="SUN", rotation=rot)
    L = bpy.context.object
    L.data.energy = energy
    L.data.angle = math.radians(ang)
    L.data.color = col
    return L


def area(loc, rot, size, energy):
    bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot)
    L = bpy.context.object
    L.data.size = size
    L.data.energy = energy
    return L


def camera(lens=35, clip=(0.01, 1000)):
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    cam.data.clip_start, cam.data.clip_end = clip
    bpy.context.scene.camera = cam
    return cam


def aim(cam, loc, target, roll=0.0):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", roll)


def lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


# ---------- models ----------
PHONE_COLS = [(0.12, 0.12, 0.13), (0.78, 0.78, 0.8), (0.18, 0.3, 0.55), (0.55, 0.45, 0.7), (0.22, 0.45, 0.35),
              (0.85, 0.72, 0.55), (0.9, 0.35, 0.3), (0.95, 0.95, 0.95)]


def phone_mats():
    ms = []
    for i, c in enumerate(PHONE_COLS):
        ms.append(mat(f"frame{i}", c, rough=0.28, metal=0.6, coat=0.5))
    glass = mat("screen", (0.02, 0.02, 0.025), rough=0.05, coat=1.0)
    lit = mat("lit", (0.02, 0.02, 0.03), rough=0.05, coat=1.0)
    # a lock-screen glow: a soft gradient, our own
    tc = node(lit, "ShaderNodeTexCoord")
    grad = node(lit, "ShaderNodeTexGradient", gradient_type="LINEAR")
    ramp = node(lit, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*lin((0.35, 0.2, 0.9)), 1)
    ramp.color_ramp.elements[1].color = (*lin((0.95, 0.45, 0.55)), 1)
    link(lit, tc.outputs["Generated"], grad.inputs["Vector"])
    link(lit, grad.outputs["Fac"], ramp.inputs["Fac"])
    # black bezel and a pill at the top: the wallpaper only inside the inset
    sepg = node(lit, "ShaderNodeSeparateXYZ")
    link(lit, tc.outputs["Generated"], sepg.inputs[0])
    def band(axis, lo, hi):
        a = node(lit, "ShaderNodeMath", operation="GREATER_THAN"); a.inputs[1].default_value = lo
        b = node(lit, "ShaderNodeMath", operation="LESS_THAN"); b.inputs[1].default_value = hi
        link(lit, sepg.outputs[axis], a.inputs[0]); link(lit, sepg.outputs[axis], b.inputs[0])
        m_ = node(lit, "ShaderNodeMath", operation="MULTIPLY")
        link(lit, a.outputs[0], m_.inputs[0]); link(lit, b.outputs[0], m_.inputs[1])
        return m_
    inx, iny = band("X", 0.05, 0.95), band("Y", 0.025, 0.975)
    pill = node(lit, "ShaderNodeMath", operation="MULTIPLY")
    link(lit, band("X", 0.38, 0.62).outputs[0], pill.inputs[0])
    link(lit, band("Y", 0.925, 0.955).outputs[0], pill.inputs[1])
    inside = node(lit, "ShaderNodeMath", operation="MULTIPLY")
    link(lit, inx.outputs[0], inside.inputs[0]); link(lit, iny.outputs[0], inside.inputs[1])
    nopill = node(lit, "ShaderNodeMath", operation="SUBTRACT")
    link(lit, inside.outputs[0], nopill.inputs[0]); link(lit, pill.outputs[0], nopill.inputs[1])
    strength = node(lit, "ShaderNodeMath", operation="MULTIPLY"); strength.inputs[1].default_value = 1.3
    link(lit, nopill.outputs[0], strength.inputs[0])
    link(lit, ramp.outputs["Color"], bsdf(lit).inputs["Emission Color"])
    link(lit, strength.outputs[0], bsdf(lit).inputs["Emission Strength"])
    return ms, glass, lit


def phone(loc, frame_m, screen_m, rotz=0.0, name="phone"):
    """One phone lying screen up: a bevelled slab, the glass a hair above it."""
    w, l, t = PHONE
    ob = box(loc, (w, l, t), frame_m, name)
    md = bevel(ob, 0.0032, 3)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=md.name)
    smooth(ob)
    g = box((loc[0], loc[1], loc[2] + t / 2 + 0.0002), (w - 0.004, l - 0.004, 0.0004), screen_m, name + "_g")
    md = bevel(g, 0.0012, 2)
    bpy.context.view_layer.objects.active = g
    bpy.ops.object.modifier_apply(modifier=md.name)
    g.parent = ob
    g.location = (0, 0, t / 2 + 0.0002)
    ob.rotation_euler = (0, 0, rotz)
    return ob


def stack_material(band_m, seed=0):
    """A column that reads as many coloured phones: random colour per band of height band_m."""
    m = mat("stack", (0.5, 0.5, 0.5), rough=0.3, metal=0.5, coat=0.4)
    geo = node(m, "ShaderNodeNewGeometry")
    sep = node(m, "ShaderNodeSeparateXYZ")
    div = node(m, "ShaderNodeMath", operation="DIVIDE")
    div.inputs[1].default_value = band_m
    fl = node(m, "ShaderNodeMath", operation="FLOOR")
    wn = node(m, "ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    ramp = node(m, "ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].color = (*lin(PHONE_COLS[0]), 1)
    el[1].position = 1.0
    for i, c in enumerate(PHONE_COLS[1:]):
        e = el.new((i + 1) / len(PHONE_COLS))
        e.color = (*lin(c), 1)
    link(m, geo.outputs["Position"], sep.inputs[0])       # world height: bands stay put as it grows
    link(m, sep.outputs["Z"], div.inputs[0])
    link(m, div.outputs[0], fl.inputs[0])
    link(m, fl.outputs[0], wn.inputs["W"])
    link(m, wn.outputs["Value"], ramp.inputs["Fac"])
    link(m, ramp.outputs["Color"], bsdf(m).inputs["Base Color"])
    return m


def column(base, width, m, glow=None):
    """A unit-height column on base (scaled in z by the caller)."""
    ob = box((0, 0, 0.5), (width * 0.46, width, 1.0), m, "column")
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    ob.location = base
    return ob


def person(loc, h=1.75, col=(0.62, 0.64, 0.68)):
    """A simple grey mannequin, our own: capsules and spheres."""
    m = mat("skin", col, rough=0.55)
    s = h / 1.75
    parts = []

    def cap(a, b, r):
        a, b = Vector(a) * s + Vector(loc), Vector(b) * s + Vector(loc)
        d = b - a
        ob = cyl((a + b) / 2, r * s, d.length, m, v=24)
        ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        parts.append(ob)
        for p in (a, b):
            parts.append(sphere(p, r * s, m, seg=16))
    for x in (-0.09, 0.09):
        cap((x, 0, 0.05), (x, 0, 0.48), 0.055)
        cap((x, 0, 0.5), (x * 0.9, 0, 0.92), 0.068)
    cap((0, 0, 0.95), (0, 0, 1.38), 0.15)
    for x in (-0.22, 0.22):
        cap((x, 0, 1.36), (x * 1.15, 0.02, 1.05), 0.045)
        cap((x * 1.15, 0.02, 1.03), (x * 1.2, -0.03, 0.78), 0.04)
    parts.append(sphere(Vector((0, 0, 1.6)) * s + Vector(loc), 0.11 * s, m, seg=24))
    cap((0, 0, 1.4), (0, 0, 1.5), 0.045)
    return parts


def tree(loc, h, m_leaf, m_trunk):
    cyl((loc[0], loc[1], loc[2] + h * 0.2), h * 0.05, h * 0.4, m_trunk, v=10)
    o = sphere((loc[0], loc[1], loc[2] + h * 0.65), h * 0.33, m_leaf, seg=16)
    o.scale = (1, 1, 1.15)


def qutub(loc, m_red, m_white, m_dark):
    """Qutub Minar, 72.5 m: five fluted storeys tapering from 14.3 m to 2.7 m, a balcony on each (our model)."""
    st = [(28.8, 14.3, 11.1, "mixed", m_red), (15.5, 10.9, 9.2, "round", m_red), (12.6, 9.0, 7.4, "angular", m_red),
          (7.7, 7.2, 6.1, "plain", m_white), (6.9, 6.0, 5.0, "plain", m_white)]
    z = loc[2]
    for i, (hgt, d0, d1, kind, m) in enumerate(st):
        bpy.ops.mesh.primitive_cylinder_add(vertices=192, radius=d0 / 2, depth=hgt,
                                            location=(loc[0], loc[1], z + hgt / 2))
        ob = bpy.context.object
        for v in ob.data.vertices:
            a = math.atan2(v.co.y, v.co.x)
            u = (v.co.z + hgt / 2) / hgt
            r = (d0 + (d1 - d0) * u) / 2
            if kind != "plain":
                k = 24 if kind != "round" else 20
                ph = (a * k / (2 * math.pi)) % 1.0
                if kind == "round":
                    f = math.sin(ph * math.pi)
                elif kind == "angular":
                    f = 1 - abs(ph * 2 - 1)
                else:
                    f = math.sin(ph * math.pi) if int(a * k / (2 * math.pi) + 100) % 2 else 1 - abs(ph * 2 - 1)
                r *= 0.94 + 0.08 * f
            v.co.x, v.co.y = r * math.cos(a), r * math.sin(a)
        put(ob, m)
        smooth(ob)
        z += hgt
        # the balcony: a ring on brackets
        cyl((loc[0], loc[1], z - 0.3), d1 / 2 + 1.0, 0.6, m_dark, v=96)
        cyl((loc[0], loc[1], z + 0.25), d1 / 2 + 1.0, 0.5, m, v=96)
        cyl((loc[0], loc[1], z - 1.3), d1 / 2 + 0.2, 1.4, m_dark, v=96, r2=d1 / 2 + 1.0)
    cyl((loc[0], loc[1], z + 1.2), 2.2, 2.4, m_white, v=48, r2=1.4)
    # plinth
    cyl((loc[0], loc[1], loc[2] - 0.6), 9.5, 1.2, m_red, v=96)


def burj(loc, m_glass, m_steel):
    """Burj Khalifa, 828 m: a Y of three wings stepping down around a core, then the spire (our model)."""
    core_h = 585.0
    cyl((loc[0], loc[1], loc[2] + core_h / 2), 14, core_h, m_glass, v=6)
    for w in range(3):
        a = math.radians(90 + w * 120)
        for k in range(7):
            hgt = core_h * (0.93 - k * 0.11) - (w * 18)
            if hgt < 60:
                continue
            dist = 14 + k * 11
            c = (loc[0] + math.cos(a) * dist, loc[1] + math.sin(a) * dist, loc[2] + hgt / 2)
            ob = box(c, (12, 22, hgt), m_glass)
            ob.rotation_euler = (0, 0, a)
    cyl((loc[0], loc[1], loc[2] + core_h + 60), 10, 120, m_glass, v=6, r2=6)
    cyl((loc[0], loc[1], loc[2] + 705 + 60), 5, 246, m_steel, v=12, r2=0.6)


def glass_mat():
    m = mat("tower", (0.55, 0.62, 0.7), rough=0.12, metal=0.85, coat=0.3)
    tc = node(m, "ShaderNodeTexCoord")
    wave = node(m, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z")
    wave.inputs["Scale"].default_value = 0.08
    ramp = node(m, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (*lin((0.35, 0.42, 0.5)), 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (*lin((0.75, 0.8, 0.86)), 1)
    link(m, tc.outputs["Object"], wave.inputs["Vector"])
    link(m, wave.outputs["Fac"], ramp.inputs["Fac"])
    link(m, ramp.outputs["Color"], bsdf(m).inputs["Base Color"])
    return m


def city(center, radius, rng, m_list, avoid=60, n=260, hmin=20, hmax=180):
    for _ in range(n):
        r = avoid + rng.random() * radius
        a = rng.random() * 2 * math.pi
        x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        h = hmin + (hmax - hmin) * rng.random() ** 2.5
        s = 18 + rng.random() * 26
        box((x, y, h / 2), (s, s * (0.7 + rng.random() * 0.6), h), rng.choice(m_list))


def terrain(size, res, peak, rng, m, base=0.0):
    """A mountain range: a main peak at the centre (exactly `peak` high), ridges and noise around it."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=size, location=(0, 0, base))
    ob = bpy.context.object
    offs = [(rng.uniform(-1, 1) * size * 0.35, rng.uniform(0.05, 0.5) * size, rng.uniform(0.45, 0.75),
             rng.uniform(0.06, 0.12) * size) for _ in range(9)]

    def f(x, y):
        h = math.exp(-((x * x + y * y) ** 0.5) / (size * 0.11))
        for ox, oy, a, w in offs:
            d = ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5
            h = max(h, a * math.exp(-d / w))
        n = (math.sin(x * 0.0021 + 1.3) * math.cos(y * 0.0017) + math.sin(x * 0.0073 + y * 0.0051) * 0.35
             + math.sin(x * 0.019 - y * 0.023) * 0.12)
        return h * (1 + 0.12 * n) + 0.02 * n
    top = f(0, 0)
    for v in ob.data.vertices:
        v.co.z = f(v.co.x, v.co.y) / top * peak
    tx = bpy.data.textures.new("ridges", "MUSGRAVE") if hasattr(bpy.types, "MusgraveTexture") else None
    if tx is None:
        tx = bpy.data.textures.new("ridges", "CLOUDS")
        tx.noise_scale = 0.35
        tx.noise_depth = 6
        tx.noise_basis = "VORONOI_F2"
    else:
        tx.musgrave_type = "RIDGED_MULTIFRACTAL"
        tx.noise_scale = 0.3
        tx.octaves = 7
    dm = ob.modifiers.new("ridges", "DISPLACE")
    dm.texture = tx
    bpy.ops.object.empty_add(location=(0, 0, 0))
    emp = bpy.context.object
    emp.scale = (size * 0.2,) * 3             # ridges several km apart
    dm.texture_coords = "OBJECT"
    dm.texture_coords_object = emp
    dm.strength = peak * 0.035
    dm.mid_level = 0.5
    smooth(ob)
    put(ob, m)
    return ob


def snow_mat(snowline):
    m = mat("rock", (0.22, 0.2, 0.19), rough=0.9)
    tc = node(m, "ShaderNodeTexCoord")
    sep = node(m, "ShaderNodeSeparateXYZ")
    geo = node(m, "ShaderNodeNewGeometry")
    sepn = node(m, "ShaderNodeSeparateXYZ")
    noise = node(m, "ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.004
    add = node(m, "ShaderNodeMath", operation="MULTIPLY_ADD")
    add.inputs[1].default_value = 1400
    add.inputs[2].default_value = -700
    h = node(m, "ShaderNodeMath", operation="ADD")
    mr = node(m, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = snowline - 300
    mr.inputs["From Max"].default_value = snowline + 300
    flat = node(m, "ShaderNodeMapRange")
    flat.inputs["From Min"].default_value = 0.45
    flat.inputs["From Max"].default_value = 0.75
    mul = node(m, "ShaderNodeMath", operation="MULTIPLY")
    mix = node(m, "ShaderNodeMix", data_type="RGBA")
    mix.inputs[6].default_value = (*lin((0.22, 0.2, 0.19)), 1)
    mix.inputs[7].default_value = (*lin((0.96, 0.97, 1.0)), 1)
    link(m, tc.outputs["Object"], sep.inputs[0])
    link(m, tc.outputs["Object"], noise.inputs["Vector"])
    link(m, noise.outputs["Fac"], add.inputs[0])
    link(m, sep.outputs["Z"], h.inputs[0])
    link(m, add.outputs[0], h.inputs[1])
    link(m, h.outputs[0], mr.inputs["Value"])
    link(m, geo.outputs["Normal"], sepn.inputs[0])
    link(m, sepn.outputs["Z"], flat.inputs["Value"])
    link(m, mr.outputs["Result"], mul.inputs[0])
    link(m, flat.outputs["Result"], mul.inputs[1])
    link(m, mul.outputs[0], mix.inputs["Factor"])
    link(m, mix.outputs[2], bsdf(m).inputs["Base Color"])
    return m


def clouds(z, size, m_name="clouds", scale=0.0006, cover=0.5):
    m = bpy.data.materials.new(m_name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    no = nt.nodes.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = scale * size
    no.inputs["Detail"].default_value = 8
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = cover
    mr.inputs["From Max"].default_value = cover + 0.18
    nt.links.new(tc.outputs["Generated"], no.inputs["Vector"])
    nt.links.new(no.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(df.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    return put(bpy.context.object, m)


def earth_mats(tex):
    m = mat("earth", (1, 1, 1), rough=0.6)
    tc = node(m, "ShaderNodeTexCoord")
    im = node(m, "ShaderNodeTexImage")
    im.image = bpy.data.images.load(tex)
    link(m, tc.outputs["UV"], im.inputs["Vector"])
    link(m, im.outputs["Color"], bsdf(m).inputs["Base Color"])
    # oceans shine a little: low roughness where the map is blue
    sep = node(m, "ShaderNodeSeparateColor")
    sub = node(m, "ShaderNodeMath", operation="SUBTRACT")
    mr = node(m, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.12
    mr.inputs["To Min"].default_value = 0.75
    mr.inputs["To Max"].default_value = 0.3
    link(m, im.outputs["Color"], sep.inputs[0])
    link(m, sep.outputs[2], sub.inputs[0])
    link(m, sep.outputs[0], sub.inputs[1])
    link(m, sub.outputs[0], mr.inputs["Value"])
    link(m, mr.outputs["Result"], bsdf(m).inputs["Roughness"])
    # atmosphere: a thin glowing shell, brighter at the rim
    atm = bpy.data.materials.new("atm")
    atm.use_nodes = True
    nt = atm.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*lin((0.35, 0.6, 1.0)), 1)
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    em.inputs["Strength"].default_value = 2.2
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m, atm


def globe(r, tex, rot=None, lat=22.0, lon=79.0, tilt=0.0, spin=180.0):
    """Earth with (lat, lon) turned to the top (+z); tilt leans it towards -y (the camera side)."""
    m, atm = earth_mats(tex)
    e = sphere((0, 0, 0), r, m, seg=128)
    uv = e.data.uv_layers.active.data
    want = ((lon + 180) / 360, (lat + 90) / 180)
    best, bd = None, 9
    for poly in e.data.polygons:
        for li in poly.loop_indices:
            d = (uv[li].uv[0] - want[0]) ** 2 + (uv[li].uv[1] - want[1]) ** 2
            if d < bd:
                bd, best = d, e.data.vertices[e.data.loops[li].vertex_index].co.copy()
    q = best.normalized().rotation_difference(Vector((0, 0, 1)))
    from mathutils import Quaternion
    q = Quaternion((0, 0, 1), math.radians(spin)) @ q      # spin about the vertical: north away from us
    q = Quaternion((1, 0, 0), math.radians(-tilt)) @ q
    e.rotation_mode = "QUATERNION"
    e.rotation_quaternion = q
    a = sphere((0, 0, 0), r * 1.018, atm, seg=96)
    return e, a


def india_up():
    """Rotation that puts India (22 N, 79 E) at the top of a UV sphere (texture u = lon)."""
    lat, lon = math.radians(22), math.radians(79)
    # Blender's UV sphere: u=0.5 at -x? texture lon 0 at u=0.5; sphere longitude angle = lon + 180deg
    from mathutils import Euler, Matrix
    a = lon + math.pi
    p = Vector((math.cos(lat) * math.cos(a), math.cos(lat) * math.sin(a), math.sin(lat)))
    q = p.rotation_difference(Vector((0, 0, 1)))
    return q.to_euler()


def iss(loc, s, m_panel, m_body, m_truss):
    """The Space Station, our simple model: truss, modules, eight solar wings (s = metres per unit)."""
    parts = [box(loc, (108 / s, 2.5 / s, 2.5 / s), m_truss)]
    for x in (-44, -28, 28, 44):
        for y in (-1, 1):
            parts.append(box((loc[0] + x / s, loc[1] + y * 20 / s, loc[2]), (12 / s, 34 / s, 0.2 / s), m_panel))
    for y, l in ((0, 50), (6, 20)):
        c = cyl((loc[0], loc[1] + y / s, loc[2] - 4 / s), 2.2 / s, l / s, m_body, v=24)
        c.rotation_euler = (math.pi / 2, 0, 0)
        parts.append(c)
    for x in (-12, 12):
        parts.append(box((loc[0] + x / s, loc[1], loc[2] + 4 / s), (3 / s, 14 / s, 0.15 / s), m_truss))
    return parts


# ---------- shots ----------
def shot_desk(sc, w, n):
    """A phone drops onto a wooden desk; close, warm, shallow focus. Also the end shot."""
    world_color(w, (0.18, 0.16, 0.15), strength=0.6)
    wood = mat("wood", (0.45, 0.28, 0.16), rough=0.45, coat=0.3)
    tc = node(wood, "ShaderNodeTexCoord")
    mp = node(wood, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 40.0, 2.0)          # noise stretched into long grain
    no = node(wood, "ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 3.0
    no.inputs["Detail"].default_value = 8.0
    no.inputs["Distortion"].default_value = 1.5
    ramp = node(wood, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*lin((0.42, 0.26, 0.14)), 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*lin((0.62, 0.42, 0.25)), 1)
    link(wood, tc.outputs["Object"], mp.inputs["Vector"])
    link(wood, mp.outputs["Vector"], no.inputs["Vector"])
    link(wood, no.outputs["Fac"], ramp.inputs["Fac"])
    link(wood, ramp.outputs["Color"], bsdf(wood).inputs["Base Color"])
    box((0, 0, -0.02), (3, 3, 0.04), wood)
    wall = mat("wall", (0.75, 0.7, 0.66), rough=0.9)
    box((0, 0.9, 0.6), (3, 0.05, 1.6), wall)
    # props: a mug and a notebook, out of focus
    mug = mat("mug", (0.9, 0.9, 0.88), rough=0.3, coat=0.5)
    cyl((0.22, 0.18, 0.05), 0.042, 0.1, mug, v=48)
    book = mat("book", (0.2, 0.32, 0.45), rough=0.7)
    box((-0.24, 0.12, 0.008), (0.16, 0.22, 0.016), book).rotation_euler = (0, 0, 0.3)
    area((-0.6, -0.5, 0.9), (0.8, 0, -0.8), 1.0, 90)
    area((0.7, -0.3, 0.5), (1.1, 0, 0.9), 0.8, 25)
    area((0, 0.6, 1.2), (-0.5, 0, 0), 1.0, 30)
    ms, glass, lit = phone_mats()
    p = phone((0, 0, 0.004), ms[2], lit, rotz=0.25)
    cam = camera(50, (0.005, 20))
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 2.8
    end = job.get("end", False)

    def update(i, u):
        if end:
            aim(cam, lerp((0.05, -0.58, 0.46), (0.0, -0.5, 0.4), u), (0, 0.02, 0.0))
            p.location.z = 0.004
        else:
            t = i / job["fps"]
            drop = 0.55   # seconds of fall
            if t < drop:
                p.location.z = 0.004 + 0.18 * (1 - (t / drop) ** 2)
            else:
                tt = t - drop
                p.location.z = 0.004 + 0.012 * abs(math.sin(tt * 9)) * math.exp(-tt * 7)
            aim(cam, lerp((0.1, -0.62, 0.5), (0.05, -0.5, 0.36), ease(u)), (0, 0.02, 0.01))
        cam.data.dof.focus_distance = (cam.location - p.location).length
        return 0.008
    return update


def shot_person(sc, w, n):
    """The stack grows beside a person, one phone at a time, to 220 phones (1.76 m)."""
    world_color(w, (0.82, 0.86, 0.9), (0.6, 0.62, 0.66), strength=0.8)
    floor = mat("floor", (0.72, 0.74, 0.77), rough=0.8)
    box((0, 0, -0.05), (30, 30, 0.1), floor)
    sun((0.9, 0.2, 0.6), 3.2, 4)
    area((1.5, -2, 2.5), (0.7, 0, 0.6), 3, 250)
    person((0.55, 0.1, 0), 1.75)
    ms, glass, lit = phone_mats()
    rng = random.Random(5)
    phones = []
    N = 220
    for k in range(N):
        ob = phone((0, 0, 0.004 + k * 0.008), rng.choice(ms), glass if k < N - 1 else lit,
                   rotz=rng.uniform(-0.12, 0.12))
        ob.location.x += rng.uniform(-0.004, 0.004)
        ob.location.y += rng.uniform(-0.004, 0.004)
        phones.append(ob)
    cam = camera(32, (0.05, 200))

    def update(i, u):
        h = height(u)
        k = max(1, min(N, int(round(h / 0.008))))
        for j, ob in enumerate(phones):
            ob.hide_render = j >= k
            for c in ob.children:
                c.hide_render = j >= k
                c.data.materials[0] = lit if j == k - 1 else glass
        aim(cam, lerp((0.5, -3.3, 0.95), (1.0, -4.3, 1.2), ease(u)), (0.28, 0.1, lerp((0.85,), (0.92,), ease(u))[0]))
        return k * 0.008
    return update


def shot_column_common(band):
    return stack_material(band)


def shot_qutub(sc, w, n):
    world_sky(w, 28, 0.3)
    sun((math.radians(58), 0, math.radians(215)), 2.6, 1.5)
    grass = mat("grass", (0.28, 0.42, 0.18), rough=0.9)
    box((0, 0, -0.5), (900, 900, 1), grass)
    path = mat("path", (0.75, 0.66, 0.55), rough=0.9)
    box((0, -40, 0.02), (14, 80, 0.05), path)
    red = mat("sandstone", (0.62, 0.3, 0.2), rough=0.75)
    white = mat("marble", (0.9, 0.86, 0.8), rough=0.5)
    dark = mat("sand_dark", (0.45, 0.22, 0.15), rough=0.8)
    qutub((0, 20, 0), red, white, dark)
    rng = random.Random(3)
    leaf = mat("leaf", (0.18, 0.34, 0.14), rough=0.9)
    trunk = mat("trunk", (0.3, 0.2, 0.12), rough=0.9)
    for _ in range(70):
        a, r = rng.random() * 6.28, rng.uniform(30, 160)
        x, y = r * math.cos(a), 20 + r * math.sin(a)
        if abs(x) < 10 and y < 20:
            continue
        tree((x, y, 0), rng.uniform(6, 12), leaf, trunk)
    col = column((-16, 14, 0), 1.6, shot_column_common(0.35))
    cam = camera(24, (0.5, 3000))

    def update(i, u):
        h = height(u)
        col.scale.z = max(0.001, h)
        e = ease(u)
        aim(cam, lerp((-42, -70, 3), (-46, -112, 14), e), (-8, 14, lerp((18,), (40,), e)[0]))
        return h
    return update


def shot_burj(sc, w, n):
    world_sky(w, 22, 0.3)
    sun((math.radians(64), 0, math.radians(240)), 2.6, 1.5)
    sand = mat("sand", (0.66, 0.54, 0.38), rough=0.95)
    box((0, 0, -1), (12000, 12000, 2), sand)
    g = glass_mat()
    steel = mat("steel", (0.8, 0.82, 0.85), rough=0.2, metal=1.0)
    burj((0, 0, 0), g, steel)
    rng = random.Random(8)
    bms = [mat(f"b{i}", c, rough=0.35, metal=0.5) for i, c in
           enumerate([(0.55, 0.52, 0.48), (0.35, 0.42, 0.5), (0.7, 0.64, 0.55), (0.3, 0.34, 0.4), (0.45, 0.5, 0.56)])]
    city((0, 0), 1500, rng, bms, avoid=140, n=320)
    col = column((-170, -40, 0), 14, shot_column_common(4))
    cam = camera(24, (2, 30000))

    def update(i, u):
        h = height(u)
        col.scale.z = max(0.01, h)
        e = ease(u)
        aim(cam, lerp((-520, -1500, 120), (-760, -2300, 380), e), (-80, 0, lerp((330,), (430,), e)[0]))
        return h
    return update


def shot_everest(sc, w, n):
    world_sky(w, 18, 0.3)
    sun((math.radians(68), 0, math.radians(235)), 3.0, 1.0)
    rng = random.Random(11)
    terrain(60000, 300, 8849, rng, snow_mat(6000), base=0)
    clouds(4600, 120000, cover=0.6)
    col = column((-900, -600, 0), 90, shot_column_common(30))
    cam = camera(28, (10, 400000))

    def update(i, u):
        h = height(u)
        col.scale.z = max(0.1, h)
        e = ease(u)
        aim(cam, lerp((-3500, -15000, 5200), (-4500, -19000, 5600), e), (-500, 0, lerp((7800,), (9200,), e)[0]))
        return h
    return update


def shot_orbit(sc, w, n):
    """Low orbit, km units: Earth's curve below, the Space Station beside the top of the stack."""
    world_stars(w)
    sun((math.radians(72), 0, math.radians(-50)), 4.5, 0.6)
    e, a = globe(ER, job["tex"])
    e.location = a.location = (0, 0, -ER)
    mp = mat("panel", (0.12, 0.16, 0.32), rough=0.25, metal=0.6, coat=0.6)
    mb = mat("module", (0.85, 0.85, 0.82), rough=0.4, metal=0.3)
    mt = mat("truss", (0.6, 0.6, 0.6), rough=0.4, metal=0.8)
    iss((0.5, 0.5, 419.6), 1000 / 10, mp, mb, mt)       # enlarged 10x so it reads next to the stack
    col = column((0, 0, 0), 0.12, shot_column_common(0.02))
    cam = camera(30, (0.01, 30000))

    def update(i, u):
        h = height(u) / 1000
        col.scale.z = max(0.001, h)
        e_ = ease(u)
        aim(cam, lerp((-0.9, -2.2, 420.3), (-1.3, -3.2, 420.9), e_), (0.25, 0.4, lerp((419.0,), (419.2,), e_)[0]))
        return h * 1000
    return update


def shot_globe(sc, w, n):
    """The globe with India on top; the stack rises out of it. cut=1: a wedge is cut away and the
    radius line from the centre to India shows the stack is longer than the way to the centre."""
    world_stars(w)
    cut = job.get("cut", 0)
    if cut:     # light from behind the camera's left, so the cut face and the day side face us
        sun((math.radians(62), 0, math.radians(-25)), 4.0, 0.6)
    else:
        sun((math.radians(60), math.radians(-20), math.radians(140)), 4.0, 0.6)
    e, a = globe(1.0, job["tex"])
    col = column((0, 0, 0.999), 0.016, mat("stackglow", (0.95, 0.9, 0.8), rough=0.3, emit=(1, 0.85, 0.5), es=2.0))
    line = None
    if cut:
        # a quarter wedge towards the camera is cut away; the layers inside
        from mathutils import Matrix
        wedge = box((0.6, -0.6, 0), (1.2, 1.2, 2.4))
        wedge.hide_render = True
        layers = [(0.995, (0.85, 0.35, 0.12), 0.0, None), (0.55, (1.0, 0.62, 0.15), 3.0, (1.0, 0.55, 0.1)),
                  (0.19, (1.0, 0.92, 0.6), 6.0, (1.0, 0.85, 0.4))]
        for k, (r, c, es, em) in enumerate(layers):
            m = mat(f"layer{r}", c, rough=0.7, emit=em, es=es)
            s = sphere((0, 0, 0), r, m, seg=96)
            dk = 0.004 * (k + 1)     # each inner cut face sits a hair in front of the one around it (no z-fight)
            wk = box((0.6 + dk, -0.6 - dk, 0), (1.2, 1.2, 2.4))
            wk.hide_render = True
            bo = s.modifiers.new("cut", "BOOLEAN")
            bo.operation, bo.object, bo.solver = "DIFFERENCE", wk, "EXACT"
        for ob in (e, a):
            bo = ob.modifiers.new("cut", "BOOLEAN")
            bo.operation, bo.object, bo.solver = "DIFFERENCE", wedge, "EXACT"
        for ob in [o for o in bpy.data.objects if any(m.type == "BOOLEAN" for m in o.modifiers)]:
            bpy.context.view_layer.objects.active = ob        # applied once, not re-cut on every frame
            ob.select_set(True)
            bpy.ops.object.modifier_apply(modifier="cut")
        lm = mat("radius", (0.3, 0.8, 1.0), emit=(0.3, 0.8, 1.0), es=6.0)
        line = cyl((0.02, -0.02, 0.5), 0.006, 1.0, lm, v=12)    # the radius, just in front of the cut
    cam = camera(35, (0.001, 100))
    wide = job.get("wide", 1.0)

    def update(i, u):
        h = height(u)
        col.scale.z = max(1e-4, h / 1000 / ER)
        e_ = ease(u)
        if cut:
            aim(cam, lerp((2.3, -3.1, 1.2), (4.6, -6.6, 2.0), e_), (0, 0, lerp((0.5,), (1.55,), e_)[0]))
        else:
            aim(cam, lerp((0.4, -1.7, 2.6), (0.6, -2.6, 3.4), e_), (0, 0, lerp((0.95,), (1.02,), e_)[0]))
        return h
    return update


SHOTS = {"desk": shot_desk, "person": shot_person, "qutub": shot_qutub, "burj": shot_burj,
         "everest": shot_everest, "orbit": shot_orbit, "globe": shot_globe}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, w = stage()
    n = job["n"]
    update = SHOTS[job["shot"]](sc, w, n)
    hs = {}
    lo, hi = job.get("first", 0), job.get("last", n - 1)
    name = job.get("name", job["shot"])
    for i in range(n):
        u = i / max(1, n - 1)
        h = update(i, u)
        hs[i] = h
        if lo <= i <= hi and not job.get("dry"):
            sc.render.filepath = f"{OUT}/{name}_{i:04d}.png"
            bpy.ops.render.render(write_still=True)
    json.dump(hs, open(f"{OUT}/{name}_h.json", "w"))


main()
