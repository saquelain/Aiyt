"""Renders stopwatch.blend once into layers/*.png, which shortsgen/stopwatch3d.py puts together. The daily run needs
only those pictures, not Blender. Run again after changing the model or the lights (about six minutes on 4 cores):
    <python with bpy 5.0> shortsgen/assets/stopwatch/render_layers.py

The ring is rendered black, white and glowing white. Light adds up, so the code can mix any ring colour from the three."""
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "layers")
PX = 550                    # pixels per metre in the Short (stopwatch3d.PX)
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "stopwatch.blend"))
sc, O = bpy.context.scene, bpy.data.objects


def area(loc, sx, sy, watts):
    li = bpy.data.lights.new("area", "AREA")
    li.shape, li.size, li.size_y, li.energy = "RECTANGLE", sx, sy, watts
    o = bpy.data.objects.new("area", li)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


area((-2.0, -3.2, 2.4), 2.0, 2.0, 130)
area((2.8, -2.0, .3), .9, 3.0, 60)
area((0, -1.4, 3.2), 3.0, 1.0, 80)
w = sc.world = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .78, .84, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .35
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.location, cam.rotation_euler = (0, -6, 0), (1.5707963, 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
r = sc.render
r.engine, r.film_transparent = "CYCLES", True
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
r.image_settings.compression = 100
sc.cycles.samples, sc.cycles.use_denoising = 64, True
sc.view_settings.view_transform = "Standard"      # plain sRGB, so the layers can be mixed exactly
ring = O["BODY"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs


def shoot(name, show, metres=2.0, px=2 * PX, base=0.0, glow=0.0, press=0.0):
    for n in ("BODY", "BUTTON", "HAND", "CAP"):
        O[n].hide_render = n not in show
    ring["Base Color"].default_value = (base, base, base, 1)
    ring["Emission Color"].default_value = (1, 1, 1, 1)
    ring["Emission Strength"].default_value = glow
    z = O["BUTTON"].location.z
    O["BUTTON"].location.z = z - press
    cam.data.ortho_scale = metres
    r.resolution_x = r.resolution_y = px
    r.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    O["BUTTON"].location.z = z


B = ("BODY", "BUTTON")
shoot("body_black", B)
shoot("body_white", B, base=1.0)
shoot("body_glow", B, glow=1.0)
shoot("press_black", B, press=.03)
shoot("press_white", B, base=1.0, press=.03)
shoot("hand", ("HAND",), metres=1.0)              # twice the size, so it stays sharp when turned
shoot("cap", ("CAP",))
