# marble_music model kit (`kit.blend`)

The current kit was made by the owner on 12-28 (`make_kit.py` rebuilds it with Blender 5.0: six instruments
and a glass marble, all original). `preview.jpg` shows it.

Drop `kit.blend` in this folder and `blender_render.py` uses it instead of the built-in stand-ins.
Blender 4.2+ (renders with Blender 5.0, Cycles). Units: metres, Z up. Only your own work (or CC0) in
here: the repo is public.

## Objects (names matter)

| Name | What | Rules |
|---|---|---|
| `INST_<anything>` | An instrument the marble strikes (glass tube chime, xylophone bar, bell plate, drum pad…). Make 3–6 different ones. | Origin on the instrument's axis. Long axis along **local X**, the marble lands on **local +Y**, 0.12 m from the origin (`rt`). Mounts reach back to the wall along **local −Z** (about 0.62 m), as separate objects **parented** to it. **1.0 m long**: the renderer sets `scale.x` to each note's length (0.55–1.25 m). |
| `MARBLE` | The ball | Origin at its centre. Any size; it is scaled to the right size. |
| `WALL` | Optional backdrop | Facing −Y (the camera is in front at −Y), big: 60 × 200 m, centred at the origin. Leave it out to use the plain coloured wall. |

## Materials

- Principled BSDF only (no add-on or OSL shaders), so Cycles on a CPU renders it.
- Each instrument's glow is driven by the **Emission Strength** of its Principled BSDF: set
  **Emission Color** to the instrument's colour and leave Strength at 0. It flashes when struck.
- **Material slot 0, named `TONE…`, takes the song colour** (Base and Emission Color are set per note).
  Every other material keeps a black Emission Color, because Emission Strength is driven on all of them.
- Keep textures packed into the .blend (File → External Data → Pack Resources).

## Keep it light

- Under ~50k faces in total. Up to ~40 instruments are on screen, and every frame is path-traced on
  a 4-core CPU.
- Bevels and Smooth Shading instead of heavy subdivision. Apply modifiers before saving.
- No lights, cameras, or animation: the renderer adds them.

## Moving obstacles for the subscriber race (`obstacles.blend`, `obstacles.glb`)

Made on 12-30 by `make_obstacles.py` (Blender 5.0 as a Python module: `/home/user/bvenv/bin/python make_obstacles.py
obstacles.blend obstacles.glb [preview.png]`). It reuses this kit's helpers and materials from `make_kit.py` (lathed
brass and steel, bevelled slabs, screws, wall flanges with a rosette, a `TONE` material in slot 0 that glows when
struck), so they match the instruments. `preview_obstacles.png` is a Cycles picture of them with the kit's marble.

| Object | What | Physics in `sub_race.py` (`OBST`) |
|---|---|---|
| `OBS_Wheel` + `Wheel_mount` | six-paddle wheel on a brass hub, axle and bearing on a flange | turns at a steady speed; 6 capsules r 0.10–0.55, 0.055 half thick |
| `OBS_Spinner` + `Spinner_mount` | one long bar (walnut bands, brass ends) on a hub | turns faster; capsule −0.58..0.58, 0.06 half thick |
| `OBS_Bumper` + `Bumper_mount` | pinball pop bumper: tone dome, rubber ring, chrome skirt | fixed; kicks a marble away with +3.2 m/s |
| `OBS_Pendulum` + `Pendulum_mount` | hammer on two steel bars, pivot bracket | swings θ = A sin(ωt + φ); rod and bob capsules |

Axes are the race stage's (three.js): X across, +Y up, +Z to the camera, wall at z = −0.47. `OBS_*` turns about its
origin; its `*_mount` child stays still (race.js moves it to the obstacle's group). Change a size here and in `OBST`
together.
