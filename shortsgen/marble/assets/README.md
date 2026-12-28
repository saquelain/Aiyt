# marble_music model kit (`kit.blend`)

Drop `kit.blend` in this folder and `blender_render.py` uses it instead of the built-in stand-ins.
Blender 4.2+ (renders with Blender 5.0, Cycles). Units: metres, Z up. Only your own work (or CC0) in
here: the repo is public.

## Objects (names matter)

| Name | What | Rules |
|---|---|---|
| `INST_<anything>` | An instrument the marble strikes (glass tube chime, xylophone bar, bell plate, drum pad…). Make 3–6 different ones. | Origin at the **centre of the strike surface**. Long axis along **local X**, strike surface facing **local +Z**. About **1.0 m long**, 0.2–0.3 m thick. Mounts, pegs, rims, clamps: separate objects **parented** to it, reaching back to the wall along **local −Z**, about 0.6 m. |
| `MARBLE` | The ball | Origin at its centre. Any size; it is scaled to the right size. |
| `WALL` | Optional backdrop | Facing −Y (the camera is in front at −Y), big: 60 × 200 m, centred at the origin. Leave it out to use the plain coloured wall. |

## Materials

- Principled BSDF only (no add-on or OSL shaders), so Cycles on a CPU renders it.
- Each instrument's glow is driven by the **Emission Strength** of its Principled BSDF: set
  **Emission Color** to the instrument's colour and leave Strength at 0. It flashes when struck.
- One instrument can carry several colours: the code repaints Base and Emission colour per song
  only on the stand-ins today. Tell me which material slot should take the song colour.
- Keep textures packed into the .blend (File → External Data → Pack Resources).

## Keep it light

- Under ~50k faces in total. Up to ~40 instruments are on screen, and every frame is path-traced on
  a 4-core CPU.
- Bevels and Smooth Shading instead of heavy subdivision. Apply modifiers before saving.
- No lights, cameras, or animation: the renderer adds them.
