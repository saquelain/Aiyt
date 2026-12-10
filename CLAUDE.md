# Shorts loop playbook

Goal: grow the YouTube channel **delulu content**. The first target (one Short past 1,000 views) was hit on 2026-12-02 by a `stop_timer` Short ("Pause at exactly 17.17"). Now the goal is **monetization** (YouTube Partner Program: 1,000 subscribers plus 10M Shorts views in 90 days; 500 subs plus 3M for the lower tier). Subscribers are the bottleneck (15 on 2026-12-05, 0–3 per Short), so optimise for subs gained, comments and likes, not views alone, while exploiting what works and exploring. The owner gave full freedom over format, topic and language. Everything runs in the cloud; the owner's Mac is not involved. Commit and push straight to `main`.

## Every run

1. Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (ffmpeg, libcairo and Noto Color Emoji are preinstalled).
2. **Read `LEARNINGS.md` first**, especially "Rules". Never repeat a mistake listed there.
3. `.venv/bin/python run.py stats`, then `run.py retention` (avg % watched, shares, subscribers gained per video; skip if it says unavailable). Note the channel's subscriber count (`run.py channel --limit 1`) in the report. If auth fails (`invalid_grant`, missing scope), stop and tell the owner the exact error without printing any secret.
4. Judge a video only once it has been public **24h+** (48h is better). Earlier numbers are noise.
5. Update `LEARNINGS.md`: fill in the results table, and write what each result suggests. Any production mistake you hit goes into "Rules" so it never happens again.
6. Daily run only: `run.py plan` gives the format mix (a UCB bandit over formats on log views). Use it as the starting point and override with judgment (a format with 0 views on 4+ judged videos while others get views should go into `strategy.json` → `retired`). Keep **at least one slot per day for something new**: a new format, or a big variation (new hook, new title style, new length, new language such as Hindi/Hinglish, new topic).
7. Make each Short with `run.py make --format F --exp D<day>-<n> --seed <unique>`, then `run.py frames --exp ...` and **look at the PNG** before uploading: text cut off, overlaps, unreadable colours, broken emoji, things stuck. Fix the code, not just the video.
8. Rows in `manifest.jsonl` with no `video_id` were made but never uploaded. `out/` doesn't survive between sessions, so re-make them with the same `--format/--seed/--opt` (output is deterministic) and include them in today's slots, or drop them. Upload with `run.py upload --exp ... [--title ...] --publish-at <UTC>`. Up to `slots_per_day` (6: each upload costs 1,600 of the 10,000 daily API quota units, which reset at midnight Pacific). Spread publish times across the day and rotate which format gets which slot so time-of-day isn't confused with format.
9. Write `reports/YYYY-MM-DD.md` (daily run): views and subs gained per video, best format so far, what changes tomorrow, progress toward monetization (subscribers, Shorts views in the last 90 days).
10. Commit `manifest.jsonl`, `stats.jsonl`, `LEARNINGS.md`, `strategy.json`, `reports/` and any code changes; push to `main`.

## Formats (`shortsgen/formats/`)

Each module has `make(out_path, seed, **opts) -> meta`. Add new formats there and to `FORMATS` in `__init__.py`.

| format | what it is | options |
|---|---|---|
| `marble_race` | 8 coloured marbles race down zig-zag ramps, "pick your color" | – |
| `emoji_math` | emoji equations, last line mixes + and × | `think` |
| `odd_emoji` | find the odd emoji, 3 levels | `think` |
| `afterimage` | stare at the dot, inverted picture turns into colour | `scene` (india, france, japan, brazil, landscape, rainbow), `stare` |
| `stop_timer` | pause at exactly X.XX stopwatch. **The winning format: give it ~4 of 6 slots** | `target` (e.g. 13.13; speed is nudged so one frame shows it exactly), `speed`, `run`, `lang` (en, hi = Hinglish) |
| `color_word` | Stroop test: say the colour not the word | `words`, `first`, `last` |
| `stop_bar` | needle sweeps a red bar 3×, faster each level; pause in the thin green zone (one frame per level). Added 12-05 | `sweeps` (e.g. 2.4,1.5,0.9; 4 values = 4 levels), `day` (numbered series badge "GREEN ZONE · DAY N" + series title; continue it daily) |
| `stop_slots` | 3-reel slot machine spins; one frame shows 7 7 7 on the payline (turns green, "JACKPOT!"). Added 12-07. Flopped (86 views at 15h): no more slots | `run` (seconds of spinning, default 7), `speed` (reel speed multiplier; keep ≥1 so neighbouring frames are clearly off 777) |
| `stop_ring` | clock hand spins once per level (3 levels, faster each); pause in the thin green notch (one frame per level). Added 12-08 | `spins` (seconds per turn, e.g. 2.4,1.5,0.95) |
| `stop_levels` | stopwatch with 3 targets in a row (default 3.33,6.66,9.99), each counted faster; one frame per target; end card "COMMENT YOUR LEVEL". Added 12-09. **D9-5 got 11.9k views / 152 likes in 21h, channel best: give it 2–3 slots** | `targets` (comma list; speed grows with the target), `level_t` (seconds per level, default 2.6; use ~2.0 for 4 levels to stay ≤12s) |
| `delulu` | **RETIRED 12-10 (the owner disliked it).** Delulu Diaries, an original cartoon series (added 12-10): Lulu the pink blob over-reads one small event, 3 escalating delusional thoughts fill the DELULU METER, then a REALITY CHECK; ends asking for the viewer's most delulu moment. Picks the next episode number and a never-aired script from `SCRIPTS` by itself. **Write 3–5 new original scripts into `SCRIPTS` whenever fewer than 5 are unused**; never reuse one | `script`, `ep`, `beat` |
| `web_makeover` | **Website Makeover series** (added 12-10, the owner's idea; rebuilt 12-10 in **Aceternity UI** at the owner's request): a badly designed, **made-up** website on a phone, issues circled (PointerHighlight) and the score drops, the redesign's real JSX types itself, a sparkle wipe reveals the React redesign, fixes get green rings, score climbs; original music (`sound.song`). Rendered by the React stage in `shortsgen/web/stage/` (Vite + Tailwind + Motion, Aceternity components **fetched from ui.aceternity.com at build time, never committed** (their licence forbids redistribution; the repo is public), Tabler icons, Simple Icons logos, real **Unsplash photos** listed in `stage/src/sites/photos.json` and downloaded at build time, display fonts bundled with @fontsource), captured with Playwright's fake clock (`capture.mjs`). Redesigns must look like premium real sites: full-bleed photo hero, a strong display font, glass pills, photo cards (12-10: the owner called the plain version ugly, then liked the editorial bakery but not a neon-poster gym or a stock dark-SaaS repair page). Aim for an editorial, magazine feel: a refined display face (e.g. Instrument Serif, or a tight grotesk like Inter Tight / Geist with a serif italic accent), calm palette with one accent colour, generous spacing, small uppercase tracked labels; avoid neon, poster fonts and cliché starfield/glow templates. No emoji, canvas text or home-made shapes in it. Picks the next episode number and an unaired site by itself. **When fewer than 2 sites are unaired, build 2 new ones**: `shortsgen/web/sites/<id>/before.html` + `site.json`, and the redesign `stage/src/sites/<id>.tsx` registered in `stage/src/sites/index.ts` (see the module docstring). Never use a real business's site or name | `site`, `ep` |
| `bounce_fill` | Satisfying: a ball grows on every bounce inside a ring, playing a note each time, with coloured strings to every bounce point; "guess how many bounces" hook (added 12-10) | `fill_s` (seconds to fill, default 14) |

## Hard rules

- Never delete videos, never change channel settings, never buy anything.
- No fake engagement, no misleading titles, no reuploads of other people's content, no copyrighted music.
- Every video must be genuinely different (new seed, new content). No near-identical bulk uploads.
- Never commit secrets. Credentials come only from `YT_TOKEN_JSON` (or `YT_CLIENT_ID`/`YT_CLIENT_SECRET`/`YT_REFRESH_TOKEN`). `out/` is git-ignored.
- Keep everything that matters on screen between y=150 and y=1500: YouTube's title, buttons and caption cover the bottom ~400px and the right edge.
