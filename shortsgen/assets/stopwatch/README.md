# Stopwatch model (`stopwatch.blend`), for stop_timer and stop_levels

These two formats fill 4 of the 10 daily slots, and today they are a flat neon ring on black.
The plan is a real 3D stopwatch rendered in Blender **once per look** (a fixed, straight-on camera), not
once per frame: the body is one still image, the hand is a separate still image rotated in 2D, and the
digits are drawn by our code. A whole Short then still makes in under a minute.

Blender 5.0, metres, Z up. Only your own work (or CC0); the repo is public.

## Objects (names matter)

| Name | What | Rules |
|---|---|---|
| `BODY` | Case, crown button(s) on top, bezel, glass, the dial face with tick marks | Faces the camera at **−Y**. Dial centre at the origin, dial diameter **1.0 m**. Leave a **blank rectangle** on the dial (about 0.42 × 0.14 m, centred 0.18 m below the middle) where we draw the digits `07.78`. No numbers or brand on the dial. |
| `HAND` | The sweep hand | **Pivot (origin) at the dial centre**, pointing straight **up (+Z)** at rest, sitting just in front of the dial. Its own material, so it can be rendered alone. |
| `CAP` | The little cap over the hand's pivot | Origin at the dial centre, in front of the hand. |
| `BUTTON` | Optional: the top crown button | Separate, so we can show it pressed on the pause frame. |

## Materials

- Principled BSDF only. Chrome or brushed steel for the case; the dial plain (white, black or one colour).
- Material slot 0 of `BODY`, named `ACCENT…`: the ring or bezel colour that we change per video (pink, cyan, gold…).
  Give it an Emission Color, Strength 0: it lights up green on the perfect frame.
- Glass: thin, with a soft reflection, no strong highlight over the digit window (it must stay readable).

## Keep it

- Front-on and readable at phone size: chunky shapes, a wide bezel, a big dial.
- No lights, camera or animation; the renderer adds them.

## Status (12-29)

Made: `stopwatch.blend`, built by `make_stopwatch.py`. `render_layers.py` turns it into `layers/*.png` (needs bpy 5.0), and
`shortsgen/stopwatch3d.py` draws the watch from those as `look=3d`. The blank window on the dial is 0.54 x 0.15 m, larger than asked, so the
digits can be bigger.
