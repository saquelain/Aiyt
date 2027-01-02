"""Every Short format. Each module has make(out_path, seed, **opts) -> meta dict
with length_s, params, title, tags and hashtags."""
import importlib

FORMATS = ["emoji_math", "odd_emoji", "stop_timer", "afterimage", "color_word", "marble_race", "stop_bar", "stop_slots", "stop_ring", "stop_levels", "delulu", "web_makeover", "bounce_fill", "ring_escape", "color_war", "rps_battle", "flag_battle", "zombie_outbreak", "stop_eclipse", "stop_star", "stop_rocket", "stop_year", "stop_midnight", "stop_calendar", "count_it", "ai_learns", "rps_underdog", "bounce_song", "marble_music", "mega_rings", "pause_reveal", "sub_race", "pixel_cut", "soft_drop", "explainer"]


def get(name):
    if name not in FORMATS:
        raise SystemExit(f"unknown format {name}; have {', '.join(FORMATS)}")
    return importlib.import_module(f"{__name__}.{name}")
