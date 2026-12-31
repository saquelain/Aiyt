"""Command line for the Shorts loop.

  python run.py make   --format emoji_math --exp D1-1 [--seed 7] [--opt think=4]
  python run.py frames --exp D1-1                     # contact sheet PNG to eyeball before upload
  python run.py upload --exp D1-1 [--title "..."] [--publish-at 2026-10-23T15:00:00Z]
  python run.py stats                                 # snapshot views for everything uploaded
  python run.py report                                # latest numbers per video and per format
  python run.py plan   [--slots 6]                    # which formats to make next (bandit)
  python run.py retention                             # avg % watched per video (YouTube Analytics)
  python run.py channel                               # channel totals + every upload
"""
import argparse
import datetime as dt
import fcntl
import json
import math
import os
import subprocess
import sys

MANIFEST = "manifest.jsonl"
STATS_LOG = "stats.jsonl"
STRATEGY = "strategy.json"


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.isoformat(timespec="seconds").replace("+00:00", "Z")


def parse(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path) if line.strip()]


def save_manifest(rows):
    with open(MANIFEST, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def strategy():
    return json.load(open(STRATEGY)) if os.path.exists(STRATEGY) else {}


def cmd_make(a):
    from shortsgen import formats
    opts = dict(o.split("=", 1) for o in a.opt)
    os.makedirs("out", exist_ok=True)
    path = f"out/{a.exp}.mp4"
    meta = formats.get(a.format).make(path, seed=a.seed, **opts)
    row = {"exp": a.exp, "format": a.format, "seed": a.seed, "opts": opts, "file": path,
           "made_at": iso(now()), **meta}
    with open(MANIFEST + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)      # several makes may run in parallel
        old = next((r for r in load_jsonl(MANIFEST) if r["exp"] == a.exp), {})
        for k in ("planned_title", "prepared"):   # set when a batch was made ahead for a later run
            if k in old:
                row[k] = old[k]
        rows = [r for r in load_jsonl(MANIFEST) if r["exp"] != a.exp] + [row]
        save_manifest(rows)
    print(json.dumps(row, ensure_ascii=False))


def cmd_frames(a):
    row = next(r for r in load_jsonl(MANIFEST) if r["exp"] == a.exp)
    os.makedirs("out/frames", exist_ok=True)
    png = f"out/frames/{a.exp}.png"
    n = a.n
    rate = n / row["length_s"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", row["file"],
                    "-vf", f"fps={rate:.4f},scale=360:-1,tile={n}x1", "-frames:v", "1", png], check=True)
    print(png)


def cmd_upload(a):
    from shortsgen import yt
    rows = load_jsonl(MANIFEST)
    row = next(r for r in rows if r["exp"] == a.exp)
    if row.get("video_id"):
        sys.exit(f"{a.exp} already uploaded as {row['video_id']}")
    title = a.title or row.get("planned_title") or row["title"]
    extra = f"{row['description_extra']}\n\n" if row.get("description_extra") else ""
    follow = "A new challenge every day. Follow so you don't miss tomorrow's.\n\n"
    desc = a.description or f"{title}\n\n{extra}{follow}{row.get('hashtags', '#shorts')}"
    try:
        vid = yt.upload(row["file"], title, desc, ["shorts"] + row.get("tags", []), publish_at=a.publish_at)
    except Exception as e:  # daily API quota or YouTube's per-channel upload limit: keep the row for tomorrow
        reason = getattr(e, "reason", "") or str(e)[:300]
        if any(k in str(e) for k in ("quotaExceeded", "uploadLimitExceeded", "rateLimitExceeded")):
            sys.exit(f"{a.exp}: YouTube refused the upload ({reason}). Not uploaded; it stays in "
                     "manifest.jsonl without a video_id, so re-make and upload it tomorrow.")
        raise
    with open(MANIFEST + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)      # re-read: a make or upload may have written meanwhile
        rows = load_jsonl(MANIFEST)
        row = next(r for r in rows if r["exp"] == a.exp)
        row.update(video_id=vid, title=title, publish_at=a.publish_at or iso(now()), uploaded_at=iso(now()))
        save_manifest(rows)
    print(vid, f"https://youtube.com/shorts/{vid}")


def cmd_stats(a):
    from shortsgen import yt
    rows = [r for r in load_jsonl(MANIFEST) if r.get("video_id") and r.get("publish_at")]  # withdrawn rows have none
    if not rows:
        sys.exit("nothing uploaded yet")
    s = yt.stats([r["video_id"] for r in rows])
    t = now()
    with open(STATS_LOG, "a") as f:
        for r in rows:
            v = s.get(r["video_id"], {})
            age = (t - parse(r["publish_at"])).total_seconds() / 3600
            f.write(json.dumps({"t": iso(t), "exp": r["exp"], "video_id": r["video_id"], "age_h": round(age, 1),
                                "views": v.get("views"), "likes": v.get("likes"), "comments": v.get("comments"),
                                "privacy": v.get("privacy")}) + "\n")
    cmd_report(a)


def latest_stats():
    last = {}
    for s in load_jsonl(STATS_LOG):
        last[s["exp"]] = s
    return last


def cmd_report(a):
    rows = [r for r in load_jsonl(MANIFEST) if r.get("video_id") and r.get("publish_at")]  # withdrawn rows have none
    last = latest_stats()
    t = now()
    print(f"{'exp':8} {'format':12} {'age_h':>6} {'views':>6} {'likes':>5} {'v/h':>6}  title")
    by_fmt = {}
    for r in sorted(rows, key=lambda r: r["publish_at"]):
        s = last.get(r["exp"], {})
        age = (t - parse(r["publish_at"])).total_seconds() / 3600
        views = s.get("views")
        vph = views / age if views is not None and age > 0 else None
        print(f"{r['exp']:8} {r['format']:12} {age:6.1f} {views if views is not None else '-':>6} "
              f"{s.get('likes', '-'):>5} {('%.1f' % vph) if vph is not None else '-':>6}  {r['title']}")
        if views is not None and age > 0:
            by_fmt.setdefault(r["format"], []).append((age, views))
    print("\nper format: n, total views, best, median views")
    for f, vs in sorted(by_fmt.items(), key=lambda kv: -sum(v for _, v in kv[1])):
        views = sorted(v for _, v in vs)
        print(f"  {f:12} n={len(vs):2} total={sum(views):6} best={views[-1]:6} median={views[len(views) // 2]:6}")


def cmd_plan(a):
    """UCB bandit over formats, on videos at least min_age_h old.
    Reward = log(1 + views) + engagement, where engagement = (likes + 3*comments) per 100 views
    times 0.1. Views alone stopped separating videos (every Short lands at ~1.0-1.7k); likes and
    comments are what YouTube uses to push a Short past its first test audience."""
    from shortsgen import formats
    st = strategy()
    min_age = st.get("min_age_h", 24)
    active = [f for f in formats.FORMATS if f not in st.get("retired", [])]
    last = latest_stats()
    t = now()
    rewards = {f: [] for f in active}
    for r in load_jsonl(MANIFEST):
        s = last.get(r["exp"])
        if r.get("withdrawn") or not r.get("publish_at"):   # never aired: its 0 views say nothing about the format
            continue
        if r.get("video_id") and s and r["format"] in rewards and s.get("views") is not None:
            if (t - parse(r["publish_at"])).total_seconds() / 3600 >= min_age:
                v = s["views"]
                eng = (s.get("likes", 0) + 3 * s.get("comments", 0)) / v * 100 if v else 0.0
                rewards[r["format"]].append(math.log1p(v) + 0.1 * eng)
    total = sum(len(v) for v in rewards.values()) + 1
    counts = {f: len(v) for f, v in rewards.items()}
    means = {f: (sum(v) / len(v) if v else None) for f, v in rewards.items()}
    pick = []
    for _ in range(a.slots):
        def ucb(f):
            if counts[f] == 0:
                return float("inf")
            return means[f] + st.get("explore", 1.5) * math.sqrt(math.log(total) / counts[f])
        best = max(active, key=ucb)
        pick.append(best)
        if means[best] is None:
            means[best] = 0.0
        counts[best] += 1
        total += 1
    for f in active:
        m = sum(rewards[f]) / len(rewards[f]) if rewards[f] else None
        print(f"  {f:12} judged={len(rewards[f]):2} mean_reward={('%.2f' % m) if m is not None else '-'}")
    print("bandit suggests:", " ".join(pick))
    mix = st.get("daily_mix")
    if mix:
        print(f"daily mix ({sum(m['count'] for m in mix)} uploads; this is what the batch makes):")
        for m in mix:
            print(f"  {m['count']} x {m['format']:12} {m.get('what', '')}")
        print("publish times (UTC):", ", ".join(st.get("publish_times_utc", [])))


def cmd_retention(a):
    from shortsgen import yt
    rows = [r for r in load_jsonl(MANIFEST) if r.get("video_id")]
    try:
        ret = yt.retention([r["video_id"] for r in rows], "2026-10-01", now().date().isoformat())
    except Exception as e:      # API not enabled in the Cloud project, or no data yet
        sys.exit(f"analytics unavailable: {str(e)[:300]}")
    for r in rows:
        x = ret.get(r["video_id"])
        print(f"{r['exp']:8} {r['format']:12} len={str(r.get('length_s') or '?'):>5}s  " +
              (f"views={x['views']:5} avg_watched={x['avg_s']:5}s ({x['avg_pct']:3.0f}%) "
               f"shares={x['shares']:3} subs+={x['subs']:3}" if x else "no analytics yet"))


def cmd_channel(a):
    from shortsgen import yt
    ch, items = yt.channel_uploads(a.limit)
    print(ch["snippet"]["title"], ch["id"], json.dumps(ch["statistics"]))
    s = yt.stats([v for v, _ in items])
    for vid, title in items:
        v = s.get(vid, {})
        print(f"{vid}  {v.get('views', '?'):>7} views {v.get('likes', '?'):>4} likes  "
              f"{v.get('privacy', '?'):8} {(v.get('publishAt') or v.get('published') or '')[:16]}  {title}")


def cmd_submissions(a):
    """Website Makeover: list comments on web_makeover Shorts that name a website, so a
    real site is only redesigned when its owner asked (see CLAUDE.md, web_makeover)."""
    import re
    from shortsgen import yt
    vids = {r["video_id"]: r["exp"] for r in load_jsonl(MANIFEST) if r.get("format") == "web_makeover" and r.get("video_id")}
    dom = re.compile(r"(?:https?://)?(?:www\.)?([a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,})(?:/\S*)?", re.I)
    n = 0
    for vid, exp in vids.items():
        req = yt.api().commentThreads().list(part="snippet", videoId=vid, maxResults=100, textFormat="plainText")
        while req is not None:
            try:
                r = req.execute()
            except Exception as e:  # not public yet (comments closed) or comments off
                print(f"{exp:7} skipped (not public yet, or comments off)")
                break
            for it in r.get("items", []):
                c = it["snippet"]["topLevelComment"]["snippet"]
                text = c["textDisplay"].replace("\n", " ")
                sites = sorted({m.group(1).lower() for m in dom.finditer(text)})
                if sites or a.all:
                    n += 1
                    print(f"{exp:7} {c['publishedAt'][:10]}  {c['authorDisplayName'][:24]:24} {','.join(sites) or '-':30} {text[:120]}")
            req = yt.api().commentThreads().list_next(req, r)
    print(f"{n} comment(s) on {len(vids)} makeover video(s)")


def _norm(t):
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


def reply_for(answer, text, cid):
    import zlib
    """The channel's reply to one comment on a 'Name this song' marble Short, or None to skip it."""
    from shortsgen.formats.marble_music import SONGS, ALIASES
    name, composer = SONGS[answer][0], SONGS[answer][1]
    folk = {"twinkle": "it's a nursery rhyme everyone learns as a kid",      # no known composer
            "auld_lang_syne": "people sing it at midnight on New Year's Eve"}
    hint = folk.get(answer, f"it's by {composer}")
    t = _norm(text)
    named = [k for k, al in ALIASES.items() if any(f" {_norm(x).strip()} " in t for x in al)]
    pick = zlib.crc32(cid.encode()) % 3                    # vary the wording (ids all end alike: hash the whole id)
    full = name if answer in folk or composer in name else f"{name} by {composer}"
    if answer in named and len(named) == 1:
        return [f"✅ Yes! It's {full} 🎹 You got it!", f"✅ Correct! {full} 🎵 Great ear!",
                f"✅ You got it: {full} 🎹"][pick]
    if answer in named:
        return f"One of those is right 😉 It's {full} 🎹"
    if named:
        other = SONGS[named[0]][0]
        if SONGS[named[0]][1] == composer:
            return f"Not {other}, but you're close: it's another piece by {composer} 👀"
        return [f"Not {other} 👀 Listen once more! Hint: {hint}", f"Close, but not {other} 🎵 Hint: {hint}",
                f"Nope, not {other} 😄 Try again! Hint: {hint}"][pick]
    if answer == "twinkle" and " mozart " in t:
        return "Mozart wrote variations on it 😉 but what is the song called?"
    if answer not in folk and f" {composer.lower()} " in t:
        return f"Right composer! 🎹 But which piece by {composer} is it?"
    for k, (_, c, _, _) in SONGS.items():
        if c != composer and c.split()[-1].lower() != "composer" and f" {c.lower()} " in t:
            return f"Not {c} 🎵 Hint: {hint}"
    return [f"Thanks for watching! 🎵 Can you name the song? Hint: {hint}",
            f"Thank you! 🎹 Do you know the song's name? Hint: {hint}",
            f"Thanks! 🎵 Can you guess the song? Hint: {hint}"][pick]


def cmd_replies(a):
    """Reply to the comments on 'Name this song' marble Shorts (marble_music mode=guess; owner 12-30: if they
    comment, we reply): right / wrong / a hint. One reply per comment thread, never twice (a thread that already
    has a reply from the channel is skipped), no replies to links. --dry prints the replies without posting."""
    from shortsgen import yt
    api = yt.api()
    me = api.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    import datetime
    import re
    from shortsgen.subs import JOIN
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=14)).strftime("%Y-%m-%d")
    # guess Shorts (every comment gets an answer) and, for the subscriber race, every Short of the last
    # 14 days (a comment that says JOIN gets "you're in")
    rows = [r for r in load_jsonl(MANIFEST) if r.get("video_id") and not r.get("withdrawn") and (
        (r.get("format") == "marble_music" and (r.get("params") or {}).get("mode") == "guess")
        or (r.get("publish_at") or r.get("made_at") or "") >= since)]
    if a.exp:
        rows = [r for r in rows if r["exp"] == a.exp]
    sent = seen = 0
    for r in rows:
        guess = r.get("format") == "marble_music" and (r.get("params") or {}).get("mode") == "guess"
        answer = r["params"]["songs"][0] if guess else None
        req = api.commentThreads().list(part="snippet,replies", videoId=r["video_id"], maxResults=100, textFormat="plainText")
        while req is not None and sent < a.max:
            try:
                res = req.execute()
            except Exception:                                 # not public yet, or comments off
                print(f"{r['exp']:7} skipped (not public yet, or comments off)")
                break
            for it in res.get("items", []):
                c = it["snippet"]["topLevelComment"]["snippet"]
                if (c.get("authorChannelId") or {}).get("value") == me:
                    continue
                if any((x["snippet"].get("authorChannelId") or {}).get("value") == me
                       for x in (it.get("replies") or {}).get("comments", [])):
                    continue
                if it["snippet"].get("totalReplyCount", 0) > len((it.get("replies") or {}).get("comments", [])):
                    more = api.comments().list(part="snippet", parentId=it["id"], maxResults=100).execute()
                    if any((x["snippet"].get("authorChannelId") or {}).get("value") == me for x in more.get("items", [])):
                        continue
                text = c["textDisplay"]
                seen += 1
                if "http" in text or "www." in text or len(text) > 400:
                    continue
                if re.search(JOIN, text, re.I):
                    rep = "You're in the next subscriber race! 🏁 Watch for your picture"
                elif guess:
                    rep = reply_for(answer, text, it["id"])
                else:
                    continue
                if not rep:
                    continue
                print(f"{r['exp']:7} {text[:70]!r:74} -> {rep}")
                if not a.dry:
                    api.comments().insert(part="snippet", body={"snippet": {"parentId": it["id"], "textOriginal": rep}}).execute()
                sent += 1
                if sent >= a.max:
                    break
            req = api.commentThreads().list_next(req, res)
    print(f"{'would send' if a.dry else 'sent'} {sent} repl{'y' if sent == 1 else 'ies'} "
          f"({seen} new comment(s) on {len(rows)} Short(s))")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--format", required=True)
    m.add_argument("--exp", required=True)
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--opt", action="append", default=[], help="format option key=value")
    f = sub.add_parser("frames")
    f.add_argument("--exp", required=True)
    f.add_argument("--n", type=int, default=6)
    u = sub.add_parser("upload")
    u.add_argument("--exp", required=True)
    u.add_argument("--title")
    u.add_argument("--description")
    u.add_argument("--publish-at")
    sub.add_parser("stats")
    sub.add_parser("report")
    p = sub.add_parser("plan")
    p.add_argument("--slots", type=int, default=strategy().get("slots_per_day", 6))
    sub.add_parser("retention")
    c = sub.add_parser("channel")
    c.add_argument("--limit", type=int, default=100)
    sm = sub.add_parser("submissions")
    sm.add_argument("--all", action="store_true", help="every comment, not only ones naming a website")
    rp = sub.add_parser("replies")
    rp.add_argument("--dry", action="store_true", help="print the replies, post nothing")
    rp.add_argument("--exp", help="only this Short")
    rp.add_argument("--max", type=int, default=60, help="replies per run (each costs 50 quota units)")
    a = ap.parse_args()
    {"make": cmd_make, "frames": cmd_frames, "upload": cmd_upload, "stats": cmd_stats, "report": cmd_report,
     "plan": cmd_plan, "retention": cmd_retention, "channel": cmd_channel, "submissions": cmd_submissions,
     "replies": cmd_replies}[a.cmd](a)


if __name__ == "__main__":
    main()
