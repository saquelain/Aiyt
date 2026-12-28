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
