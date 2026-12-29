"""Builds stopwatch.blend for stop_timer / stop_levels: BODY, BUTTON, HAND, CAP (see README.md).
Run: python make_stopwatch.py out.blend      (Blender 5.0 as a Python module)

Metres, Z up, the dial faces -Y with its centre at the origin and is 1 m wide. Round parts are profiles of
(radius, y) turned around the Y axis, with every corner filleted."""
import math
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

TAU = math.tau
OUT = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.context.scene.collection


# ---------- materials (Principled BSDF only) ----------
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)


def mat(name, col, rough, metal=0., brushed=0., emit="#000000", **kw):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    for k, v in {"Base Color": lin(col), "Roughness": rough, "Metallic": metal, "Emission Color": lin(emit),
                 "Emission Strength": 0., "Anisotropic": brushed, **{k.replace("_", " "): v for k, v in kw.items()}}.items():
        b.inputs[k].default_value = v
    if brushed:                                    # brushed round and round: the grain follows U
        t = nt.nodes.new("ShaderNodeTangent")
        t.direction_type, t.uv_map = "UV_MAP", "UVMap"
        t.location = (-250, -200)
        nt.links.new(t.outputs[0], b.inputs["Tangent"])
    m.diffuse_color, m.metallic, m.roughness = lin(col), metal, rough
    return m


ACCENT = mat("ACCENT_Ring", "#ff0a6c", .28, emit="#2bff5a", Coat_Weight=.6, Coat_Roughness=.12)
STEEL = mat("Steel_Brushed", "#c9ccd2", .30, 1, .65)
POLISH = mat("Steel_Polished", "#d6d9de", .16, 1)
SLOPE = mat("Slope_Gunmetal", "#34373e", .42, 1, .5)
DARK = mat("Stem_Dark", "#2a2c31", .35, 1)
DIAL = mat("Dial_Black", "#0a0b0e", .55, Specular_IOR_Level=.10)
TICK = mat("Tick_White", "#f4f4f0", .45)
GLASS = mat("Glass", "#ffffff", .10, 1, Alpha=.03)  # a 3% mirror: a soft reflection that never hides the dial
HANDM = mat("HAND_White", "#fbfbf7", .38)
CAPM = mat("CAP_Steel", "#d6d9de", .18, 1)
BUTTONM = mat("BUTTON_Steel", "#cdd0d6", .30, 1)


# ---------- shapes ----------
class Part:
    def __init__(s, *mats):
        s.bm, s.mats = bmesh.new(), list(mats)
        s.uv = s.bm.loops.layers.uv.new("UVMap")

    def add(s, bm, m, M=None):
        """takes over a closed mesh: turns it outside out, moves it by M, gives it material m"""
        if m not in s.mats:
            s.mats.append(m)
        if M is not None:
            bm.transform(M)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        for f in bm.faces:
            f.material_index, f.smooth = s.mats.index(m), True
        me = bpy.data.meshes.new("t")
        bm.to_mesh(me)
        bm.free()
        s.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def done(s, name, origin=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        s.bm.transform(Matrix.Translation(-Vector(origin)))
        s.bm.to_mesh(me)
        s.bm.free()
        for m in s.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        COL.objects.link(ob)
        return ob


def fillet(pts, n=6, eps=.0006):
    """rounds (x, y, radius) corners; a point just past each arc keeps the flats flat when shaded smooth"""
    out, N = [], len(pts)
    for i, (x, y, r) in enumerate(pts):
        p = Vector((x, y))
        if r <= 0:
            out.append(p)
            continue
        a, b = (Vector(pts[i - 1][:2]) - p), (Vector(pts[(i + 1) % N][:2]) - p)
        la, lb = a.length, b.length
        a, b = a / la, b / lb
        half = a.angle(b) / 2
        t = min(r / math.tan(half), .45 * la, .45 * lb)
        r = t * math.tan(half)
        c = p + (a + b).normalized() * (r / math.sin(half))
        va, vb = p + a * t - c, p + b * t - c
        w = va.angle(vb)
        out.append(p + a * (t + eps))
        out += [c + (va * math.sin((1 - k / n) * w) + vb * math.sin(k / n * w)) / math.sin(w) for k in range(n + 1)]
        out.append(p + b * (t + eps))
    return out


def lathe(prof, seg=256, wobble=None):
    """closed profile of (radius, y, corner radius) turned round Y; radius 0 closes on the axis"""
    pts = fillet(prof)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings = []
    for p in pts:
        if p.x < 1e-6:
            rings.append([bm.verts.new((0, p.y, 0))] * seg)
        else:
            rings.append([bm.verts.new(((r := p.x * (wobble(i / seg, p) if wobble else 1)) * math.sin(TAU * i / seg), p.y, r * math.cos(TAU * i / seg))) for i in range(seg)])
    for j in range(len(rings)):
        A, B = rings[j], rings[(j + 1) % len(rings)]
        for i in range(seg):
            k = (i + 1) % seg
            vs = list(dict.fromkeys((A[i], A[k], B[k], B[i])))
            if len(vs) < 3:
                continue
            f = bm.faces.new(vs)
            for l in f.loops:
                u = i if l.vert in (A[i], B[i]) and l.vert not in (A[k], B[k]) else i + 1 if l.vert in (A[k], B[k]) and l.vert not in (A[i], B[i]) else i + .5
                l[uv].uv = (u / seg * 4, l.vert.co.y + Vector((l.vert.co.x, l.vert.co.z)).length)
    return bm


def slab(outline, y0, y1, bevel):
    """(x, z) outline pushed from y0 (back) to y1 (front) with a small rounded front edge"""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in outline]
    f = bm.faces.new(a)
    top = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
    vs = [v for v in top if isinstance(v, bmesh.types.BMVert)]
    for v in vs:
        v.co.y = y1
    ed = [e for e in bm.edges if e.verts[0].co.y == y1 and e.verts[1].co.y == y1]
    bmesh.ops.bevel(bm, geom=ed, offset=bevel, segments=2, profile=.5, affect="EDGES", clamp_overlap=True)
    return bm


def bar(w, r0, r1):
    return [(-w / 2, r0), (w / 2, r0), (w / 2, r1), (-w / 2, r1)]


# ---------- BODY ----------
body = Part(ACCENT)                                # slot 0 stays the ring colour
body.add(lathe([(.542, .010, 0), (.648, .010, 0), (.648, -.082, .020), (.624, -.100, .016), (.566, -.100, .016), (.542, -.088, .010)]), ACCENT)
# case: rounded back, straight side, a wide rim round the accent ring
body.add(lathe([(0, .165, 0), (.610, .165, .05), (.735, .110, .05), (.735, -.086, .052), (.651, -.080, .010), (.651, .020, 0), (0, .020, 0)]), STEEL)
# satin slope (a polished one mirrors the ticks) from the glass down to the dial
body.add(lathe([(.540, .010, 0), (.540, -.094, .003), (.527, -.094, .004), (.500, -.001, 0), (.500, .010, 0)]), SLOPE)
body.add(lathe([(0, 0, 0), (.505, 0, 0), (.505, .015, 0), (0, .015, 0)]), DIAL)
# 100 ticks: the hand turns once a second, so one tick is 0.01 s
for k in range(100):
    M = Matrix.Rotation(TAU * k / 100, 4, "Y")
    if k == 0:
        for s in (-1, 1):
            body.add(slab([(x + s * .0225, z) for x, z in bar(.016, .392, .480)], .001, -.005, .0015), TICK, M)
    elif k % 10 == 0:
        body.add(slab(bar(.021, .400, .480), .001, -.005, .0015), TICK, M)
    elif k % 5 == 0:
        body.add(slab(bar(.012, .434, .480), .001, -.004, .0012), TICK, M)
    else:
        body.add(slab(bar(.0075, .452, .480), .001, -.003, .0008), TICK, M)
# thin frame round the digit window: the clear opening inside it is 0.56 x 0.165
rr = lambda w, h, r: [tuple(p) for p in fillet([(-w / 2, -h / 2, r), (w / 2, -h / 2, r), (w / 2, h / 2, r), (-w / 2, h / 2, r)], 8, 0)]
bm = bmesh.new()
loops = [[bm.verts.new((x, y, z - .18)) for x, z in rr(w, h, r)] for w, h, r, y in
         ((.576, .181, .030, .001), (.576, .181, .030, -.0025), (.572, .177, .028, -.004), (.564, .169, .024, -.004), (.560, .165, .022, -.0025), (.560, .165, .022, .001))]
for a, b in zip(loops, loops[1:] + loops[:1]):
    for i in range(len(a)):
        bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
body.add(bm, POLISH)
# glass: thin, a little domed
dome = [(.5235 * math.sin(t) / math.sin(.36), -.080 - .055 * (math.cos(t) - math.cos(.36)) / (1 - math.cos(.36)) * .45) for t in [.36 * k / 14 for k in range(15)]]
body.add(lathe([(r, y, 0) for r, y in dome] + [(r, y + .007, 0) for r, y in reversed(dome)]), GLASS)

YC = .035                                          # the middle of the case, front to back


def pusher(angle):
    """local -Y becomes straight out of the case at `angle` from the top"""
    return Matrix.Translation((0, YC, 0)) @ Matrix.Rotation(angle, 4, "Y") @ Matrix.Rotation(-math.pi / 2, 4, "X")


def flutes(n, depth, y0, y1):
    def f(u, p):
        return 1 - depth * (.5 - .5 * math.cos(TAU * u * n)) ** 2 if y0 < -p.y < y1 else 1
    return f


up = pusher(0)
body.add(lathe([(0, -.68, 0), (.108, -.68, 0), (.108, -.782, .014), (.092, -.806, .008), (0, -.806, 0)], 96), POLISH, up)
body.add(lathe([(0, -.70, 0), (.072, -.70, 0), (.072, -.872, .004), (0, -.872, 0)], 96), DARK, up)
for s in (-1, 1):
    M = pusher(s * math.radians(38))
    body.add(lathe([(0, -.68, 0), (.066, -.68, 0), (.066, -.764, .010), (0, -.764, 0)], 96), POLISH, M)
    body.add(lathe([(0, -.70, 0), (.046, -.70, 0), (.046, -.82, 0), (0, -.82, 0)], 96), DARK, M)
    body.add(lathe([(0, -.784, 0), (.076, -.784, .008), (.076, -.798, 0), (.076, -.834, 0), (.076, -.864, .018), (0, -.872, 0)], 240, flutes(18, .10, .797, .835)), BUTTONM, M)
body.done("BODY")

# ---------- BUTTON: pressed = moved down by 0.03 ----------
b = Part()
b.add(lathe([(0, -.912, 0), (.080, -.912, 0), (.080, -.846, 0), (.130, -.846, .010), (.130, -.864, 0), (.130, -.930, 0), (.130, -.966, .024), (0, -.980, 0)], 336, flutes(26, .085, .863, .931)), BUTTONM, up)
b.done("BUTTON", (0, YC, .846))

# ---------- HAND: a blade with a ridge down the middle, and a short tail ----------
HUB, TAIL, TIP = .050, -.082, .472


def width(z):
    if z >= 0:
        w = .0215 - .0115 * z / TIP
        w *= min(1, max(0, (TIP - z) / .050)) ** .8
    else:
        w = .017 * math.sqrt(max(0, 1 - max(0, (-z - .065) / .017) ** 2))
    return max(w, math.sqrt(max(0, HUB * HUB - z * z)), .0004)


zs = sorted({round(v, 5) for v in [TAIL + (TIP - TAIL) * i / 260 for i in range(261)] + [HUB * math.sin(math.pi / 2 * i / 24) for i in range(-24, 25)] + [TIP - .05 * (i / 16) ** 2 for i in range(17)]})
bm = bmesh.new()
rows = []
for z in zs:
    w = width(z)
    e = min(.0025, w * .4)
    rows.append([bm.verts.new((x, y, z)) for x, y in ((-w, -.020), (-w, -.026), (-w + e, -.0285), (-.0008, -.034), (.0008, -.034), (w - e, -.0285), (w, -.026), (w, -.020))])
for A, B in zip(rows, rows[1:]):
    for i in range(8):
        bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
bm.faces.new(rows[0])
bm.faces.new(rows[-1])
h = Part()
h.add(bm, HANDM)
o = h.done("HAND")
o.data.set_sharp_from_angle(angle=math.radians(24))

# ---------- CAP ----------
c = Part()
c.add(lathe([(0, -.018, 0), (.036, -.018, 0), (.036, -.050, .010), (.022, -.056, .006), (0, -.057, 0)], 128), CAPM)
c.done("CAP")

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
