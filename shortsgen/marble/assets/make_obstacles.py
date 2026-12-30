"""Builds the moving obstacles for the subscriber race (12-30, the owner: "create similar type of other obstruction
model first in blender ... like a spinning wheel ... detailed like these blender models"), in the style of the
owner's kit: the same helpers and materials as make_kit.py (lathed brass and steel, bevels, screws, wall flanges
with a rosette, a glowing TONE material in slot 0).

Run: /home/user/bvenv/bin/python make_obstacles.py obstacles.blend [obstacles.glb] [preview.png]

Axes, as the race stage uses them (three.js): X across, +Y up, +Z to the camera; the marble rolls in the plane
z = 0 and the wall is at z = -0.47. Each obstacle is two objects: the part that moves (OBS_<name>, origin on its
pivot) and the part that stays (<name>_mount).
  OBS_Wheel     paddle wheel, spins about its hub: 6 paddles from r 0.10 to 0.55, 0.055 half thick
  OBS_Bumper    pop bumper, kicks marbles away: rubber ring r 0.15
  OBS_Spinner   one long bar on a hub: capsule from -0.58 to 0.58, 0.06 half thick
  OBS_Pendulum  swinging hammer, pivot at the origin: rod to a bob of r 0.15 at 0.62 below
Sizes are in metres at the race's scale (marble radius 0.14). sub_race.py uses the same numbers for the physics."""
import math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
# the kit's helpers and materials, exactly as make_kit.py defines them
src = open(os.path.join(HERE, 'make_kit.py')).read()
src = src[:src.index('# ---------- 1 glass tube chime')].replace("args = sys.argv", "_args = sys.argv")
exec(compile(src, 'make_kit.py', 'exec'))
BACK = -0.47                                   # the race stage's wall (flange() reads this)
RT = None

WHEEL_R, WHEEL_IN, PADDLE_H = .55, .10, .055
SPIN_R, SPIN_H = .58, .06
BUMPER_R = .15
PEND_L, BOB_R = .62, .15
Z2Xp = Matrix.Rotation(math.radians(90), 4, 'Y')   # lathe axis Z -> X


def tone(name, col, **kw):
    return mat('TONE ' + name, col, glow=True, **kw)


def wall_post(part, x, y, z_front, r=.03, m=None):
    """a rod from the wall to z_front with a collar, on a flange"""
    m = m or STEEL
    part.add(rod(r, BACK + .03, z_front, .006, 24), m, T((x, y, 0)))
    part.add(band(r - .001, r + .012, .026, .006, 28), DARK, T((x, y, (BACK + z_front) / 2)))
    flange(part, x, y, .095, BRASS, 4)


# ---------- paddle wheel ----------
def hub(p, tn, r=.095, back=-.16, dz=0):
    """stepped brass drum with a lacquered face, an enamel inset in the tone colour and six screws"""
    Z = T((0, 0, dz))
    p.add(lathe([(back, 0), (back, r * .74), (back + .02, r * .95)] + arc(back + .04, r, .02, -90, 0, 3) + arc(.06, r, .02, 0, 90, 3)
                + [(.085, r * .9), (.09, r * .63), (.09, 0)], 48), BRASS, Z)
    p.add(lathe([(.088, 0), (.088, r * .65)] + arc(.098, r * .55, .01, 0, 90, 3) + [(.108, 0)], 40), BLACK, Z)
    p.add(lathe([(.105, 0), (.105, r * .36)] + arc(.111, r * .3, .006, 0, 90, 2) + [(.117, 0)], 32), tn, Z)
    for k in range(6):
        a = math.tau * (k + .5) / 6
        screw(p, T((r * .79 * math.cos(a), r * .79 * math.sin(a), .085 + dz)), .011, STEEL)


def axle_mount(name, root, r=.16, z=-.17):
    m = Part()                                   # axle and bearing on a big flange, four struts
    m.add(rod(.034, BACK + .03, z, .006, 28), STEEL)
    m.add(lathe([(z - .03, .05), (z - .03, .075)] + arc(z - .045, .075, .015, 0, 90, 3) + [(z - .1, .06), (z - .13, .045)], 36), DARK)
    for k in range(4):
        a = math.tau * k / 4 + .4
        m.add(pipe([(.06 * math.cos(a), .06 * math.sin(a), z - .11), (.12 * math.cos(a), .12 * math.sin(a), BACK + .03)], .012, 10), DARK)
    flange(m, 0, 0, r, STEEL, 6, .06)
    return m.obj(name, root)


def wheel(tn):
    p = Part(); p.mi(tn)
    u0, u1 = .28, WHEEL_R
    for k in range(6):
        M = Matrix.Rotation(math.tau * k / 6, 4, 'Z')
        # the paddle: a rounded blade along the radius, 0.08 thick, 0.24 deep
        p.add(slab(stadium(u1 - u0 + .02, 2 * PADDLE_H, 8, PADDLE_H * .9), .24, .012, 3), tn, M @ T(((u0 + u1) / 2 - .01, 0, 0)))
        p.add(pipe([(u1 - PADDLE_H, 0, -.122), (u1 - PADDLE_H, 0, .122)], PADDLE_H * 1.04, 18), BRASS, M)    # brass tip, where the capsule ends
        for z in (-.125, .125):
            p.add(pipe([(u0 + .03, 0, z), (u1 - .07, 0, z)], .007, 8), BRASS, M)                         # inlay lines
        for r in (.37, .45):
            screw(p, M @ T((r, 0, .121)), .014, BRASS)
        p.add(box(.034, 2 * PADDLE_H + .018, .256, .007, 2), BRASS, M @ T((u0 + .02, 0, 0)))          # clamp
        p.add(rod(.022, WHEEL_IN, u0 + .01, .005, 18), STEEL, M @ Z2Xp)                                   # spoke
        p.add(band(.021, .032, .03, .006, 24), BRASS, M @ T((.15, 0, 0)) @ Z2Xp)
    for r, w, mm in ((.29, .012, STEEL), (.43, .009, BRASS)):                                            # rings behind
        p.add(pipe([(r * math.cos(math.tau * i / 80), r * math.sin(math.tau * i / 80), -.17) for i in range(80)], w, 8, closed=True), mm)
    hub(p, tn)
    root = p.obj('OBS_Wheel', angle=35)
    axle_mount('Wheel_mount', root)
    return root


# ---------- spinner: one long bar on a hub ----------
def spinner(tn):
    p = Part(); p.mi(tn); L, Hh = 2 * SPIN_R + 2 * SPIN_H, SPIN_H
    p.add(slab(stadium(L, 2 * Hh, 10, Hh * .95), .24, .014, 3), tn)
    walnut = bump(mat('Dark wood', '#3b2015', .35, coat=.7), (4, 60, 60), .35)
    for s in (-1, 1):                              # inlaid bands near both ends with brass lines, like the xylophone bar
        for x, w, mm in ((.43, .05, walnut), (.4, .008, BRASS), (.462, .008, BRASS)):
            p.add(box(w, 2 * Hh + .004, .244, .0025, 1), mm, T((s * x, 0, 0)))
        p.add(pipe([(s * SPIN_R, 0, -.122), (s * SPIN_R, 0, .122)], Hh * 1.04, 18), BRASS)
        for x in (.2, .3):
            screw(p, T((s * x, 0, .121)), .014, BRASS)
    hub(p, tn, .11, dz=.05)
    root = p.obj('OBS_Spinner', angle=35)
    axle_mount('Spinner_mount', root, .13)
    return root


# ---------- pop bumper ----------
def bumper(tn):
    p = Part(); p.mi(tn)
    # tone dome towards the camera, a brass star on it, a brass crown in the middle
    p.add(lathe([(.04, 0), (.04, .118)] + arc(.05, .118, .01, -90, 0, 2) + [(.075, .105), (.095, .08), (.108, .05), (.114, 0)], 48), tn)
    for k in range(5):
        a = math.tau * k / 5
        p.add(pipe([(.03 * math.cos(a), .03 * math.sin(a), .114), (.1 * math.cos(a), .1 * math.sin(a), .077)], .006, 6), BRASS)
    p.add(lathe([(.11, 0), (.11, .03), (.122, .026)] + arc(.13, 0, .022, 0, 90, 4)[1:], 24), BRASS)
    root = p.obj('OBS_Bumper', angle=40)
    m = Part()
    # chrome skirt, the black rubber ring the marble hits, a steel top ring, lacquered body, a post to the wall
    m.add(lathe([(-.08, .11), (-.08, .17)] + arc(-.07, .17, .01, -90, 0, 2) + [(-.05, .172), (-.045, .165), (-.045, .11)], 48), STEEL)
    m.add(pipe([(BUMPER_R - .012) * Vector((math.cos(math.tau * i / 64), math.sin(math.tau * i / 64), 0)) for i in range(64)], .03, 14, closed=True), RUBBER)
    m.add(lathe([(.025, .1), (.025, .135)] + arc(.03, .135, .005, -90, 0, 2) + [(.045, .132), (.045, .1)], 48), STEEL)
    m.add(lathe([(-.05, 0), (-.05, .12), (.04, .12), (.04, 0)], 40), BLACK)
    for k in range(6):
        a = math.tau * (k + .5) / 6
        screw(m, T((.155 * math.cos(a), .155 * math.sin(a), -.045)), .009, BRASS)
    wall_post(m, 0, 0, -.08, .035)
    m.obj('Bumper_mount', root)
    return root


# ---------- pendulum ----------
def pendulum(tn):
    p = Part(); p.mi(tn); y = -PEND_L
    # the bob: a thick tone lens in a brass rim, engraved rings, a steel boss and a brass dome screw
    p.add(lathe([(-.085, 0), (-.085, .07)] + arc(-.055, BOB_R - .03, .03, -90, 0, 3) + arc(.055, BOB_R - .03, .03, 0, 90, 3) + [(.085, .07), (.085, 0)], 48), tn, T((0, y, 0)))
    p.add(pipe([(BOB_R - .008) * Vector((math.cos(math.tau * i / 72), math.sin(math.tau * i / 72), 0)) + Vector((0, y, 0)) for i in range(72)], .02, 12, closed=True), BRASS)
    for r in (.085, .11):
        p.add(pipe([r * Vector((math.cos(math.tau * i / 60), math.sin(math.tau * i / 60), 0)) + Vector((0, y, .086)) for i in range(60)], .0035, 6, closed=True), BRASS)
    p.add(lathe([(.08, 0), (.08, .045)] + arc(.088, .038, .008, 0, 90, 2) + [(.096, 0)], 32), STEEL, T((0, y, 0)))
    p.add(lathe([(.094, 0), (.094, .022)] + arc(.096, 0, .022, 0, 90, 5)[1:], 20), BRASS, T((0, y, 0)))
    # the rod: two flat steel bars, brass collars at both ends and in the middle
    for s in (-1, 1):
        p.add(box(.02, PEND_L - .1, .018, .005, 2), STEEL, T((s * .02, y / 2 + .02, .03)))
    for yy, hh in ((y + BOB_R + .01, .045), (y / 2, .028)):
        p.add(box(.08, hh, .05, .01), BRASS, T((0, yy, .03)))
    p.add(lathe([(-.03, 0), (-.03, .062)] + arc(-.02, .067, .01, -90, 0, 2) + arc(.04, .067, .01, 0, 90, 2) + [(.05, .057), (.05, 0)], 36), BRASS)
    screw(p, T((0, 0, .05)), .022, STEEL)
    root = p.obj('OBS_Pendulum', angle=35)
    m = Part()                                   # the pivot: an axle from the wall, a bracket with two arms
    m.add(rod(.02, BACK + .03, -.03, .004, 20), STEEL)
    m.add(slab(stadium(.3, .1, 6, .05), .028, .008, 3), DARK, T((0, .02, BACK + .014)))
    for x in (-.11, .11):
        m.add(pipe(round_path([(x, .02, BACK + .03), (x, .02, -.2), (0, .0, -.06)], .05, 6), .016, 12), DARK)
        screw(m, T((x, .02, BACK + .028)), .013, STEEL)
    m.obj('Pendulum_mount', root)
    return root


OBS = [(wheel, 'Wheel', '#ff7a00', dict(rough=.3, coat=1, coat_rough=.06)),
       (spinner, 'Spinner', '#00a2ff', dict(rough=.3, coat=1, coat_rough=.06)),
       (bumper, 'Bumper', '#ff1f57', dict(rough=.22, coat=1)),
       (pendulum, 'Pendulum', '#7a3dff', dict(rough=.28, metal=.55, coat=.8))]
roots = []
PLACE = {'OBS_Wheel': (-.6, .45, 0), 'OBS_Spinner': (.45, -.85, 0), 'OBS_Bumper': (.75, .6, 0), 'OBS_Pendulum': (-.75, -.35, 0)}
for i, (f, n, c, kw) in enumerate(OBS):
    o = f(tone(n, c, **kw)); roots.append(o)
for o in bpy.context.scene.collection.objects:
    if o.parent is None and o.name.startswith('OBS_'):
        o.location = PLACE[o.name]
tot = 0
for o in COL.objects:
    tot += len(o.data.polygons)
    v = [c.co for c in o.data.vertices]
    print(f'{o.name:18} faces {len(o.data.polygons):6}', *(f'{min(c[k] for c in v):.3f}..{max(c[k] for c in v):.3f}' for k in range(3)), [m.name for m in o.data.materials])
print('faces in all', tot)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=args[0], compress=True)

if len(args) > 1 and args[1].endswith('.glb'):
    for o in roots:
        o.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(filepath=args[1], export_format='GLB', export_yup=False, export_apply=True,
                              export_materials='EXPORT', export_cameras=False, export_lights=False)
    print('glb', args[1], os.path.getsize(args[1]))
    for o in roots:
        o.location = PLACE[o.name]

if len(args) > 2:                                # a Cycles picture of the three, like the kit's preview.jpg
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.objects.new('wall', bpy.data.meshes.new('wall'))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6); bm.to_mesh(w.data); bm.free()
    w.location = (0, 0, BACK); w.data.materials.append(mat('Wall', '#4c5a8a', .8)); COL.objects.link(w)
    with bpy.data.libraries.load(os.path.join(HERE, 'kit.blend')) as (src_, dst):
        dst.objects = ['MARBLE']
    for o in dst.objects:
        COL.objects.link(o); o.scale = (.14 / .22,) * 3; o.location = (.25, .05, 0)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); COL.objects.link(cam); sc.camera = cam
    cam.data.lens = 55; cam.location = (.9, 1.3, 5.4)
    f = (Vector((0, 0, 0)) - cam.location).normalized(); r_ = f.cross(Vector((0, 1, 0))).normalized(); u_ = r_.cross(f)
    cam.matrix_world = Matrix((r_.to_4d(), u_.to_4d(), (-f).to_4d(), (0, 0, 0, 1))).transposed() @ Matrix.Identity(4)
    cam.matrix_world.translation = cam.location if False else Vector((.9, 1.3, 5.4))
    for name, loc, en, size in (('key', (-3, 4, 5), 900, 3), ('fill', (4, 1, 4), 300, 4), ('rim', (0, 5, -0.2), 200, 2)):
        L_ = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); L_.data.energy = en; L_.data.size = size
        L_.location = loc; L_.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); COL.objects.link(L_)
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .35
    sc.render.filepath = args[2]
    bpy.ops.render.render(write_still=True)
    print('preview', args[2])
