"""The channel's subscribers for `sub_race`: names and profile pictures (12-30, the owner's idea).

Only subscribers who keep their subscriptions public can be listed by the API (18 of 98 on 12-30).
Pictures are cached in out/subs/ (git-ignored): never commit them, the repo is public.
"""
import json
import os
import re
import urllib.request

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "subs")


def fetch(refresh=True):
    """[{id, name, pic}], sorted by channel id so the same list gives the same race."""
    os.makedirs(CACHE, exist_ok=True)
    listing = os.path.join(CACHE, "list.json")
    if not refresh and os.path.exists(listing):
        return json.load(open(listing))
    from . import yt
    api = yt.api()
    out, tok = [], None
    while True:
        r = api.subscriptions().list(part="subscriberSnippet", mySubscribers=True, maxResults=50, pageToken=tok).execute()
        for it in r.get("items", []):
            s = it["subscriberSnippet"]
            cid = s.get("channelId") or it["id"]
            pic = os.path.join(CACHE, cid + ".jpg")
            th = s.get("thumbnails") or {}
            url = (th.get("high") or th.get("medium") or th.get("default") or {}).get("url")
            if url and not os.path.exists(pic):
                try:
                    with open(pic, "wb") as f:
                        f.write(urllib.request.urlopen(url, timeout=30).read())
                except Exception:
                    pic = None
            out.append({"id": cid, "name": s.get("title", "").strip(), "pic": pic if pic and os.path.exists(pic) else None})
        tok = r.get("nextPageToken")
        if not tok:
            break
    out.sort(key=lambda s: s["id"])
    json.dump(out, open(listing, "w"))
    return out


JOIN = r"\b(join|joining|add me|count me in|i'?m in)\b"   # whole words: "him in" is not "im in"


def joiners(days=45, words=JOIN):
    """People who commented "join" (or "add me", "I'm in") on any of our Shorts in the last `days` days:
    [{id, name, pic}]. Every comment carries its author's name and profile picture, so this reaches the
    subscribers whose subscriptions are private (80 of 98 on 12-30), who can never be listed."""
    import datetime
    from . import yt
    api = yt.api()
    me = api.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    root = os.path.dirname(CACHE)
    man = os.path.join(os.path.dirname(root), "manifest.jsonl")
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    vids = [r["video_id"] for r in map(json.loads, open(man)) if r.get("video_id") and not r.get("withdrawn")
            and (r.get("publish_at") or r.get("made_at") or "") >= since]
    seen = {}
    for vid in vids:
        req = api.commentThreads().list(part="snippet", videoId=vid, maxResults=100, textFormat="plainText")
        while req is not None:
            try:
                res = req.execute()
            except Exception:                     # not public yet, or comments off
                break
            for it in res.get("items", []):
                c = it["snippet"]["topLevelComment"]["snippet"]
                cid = (c.get("authorChannelId") or {}).get("value")
                if not cid or cid == me or cid in seen:
                    continue
                if re.search(words, c.get("textDisplay", ""), re.I):
                    seen[cid] = {"id": cid, "name": c.get("authorDisplayName", "").lstrip("@"),
                                 "url": c.get("authorProfileImageUrl", "").replace("s48-", "s240-")}
            req = api.commentThreads().list_next(req, res)
    out = []
    os.makedirs(CACHE, exist_ok=True)
    for cid, s in seen.items():
        pic = os.path.join(CACHE, cid + ".jpg")
        if s["url"] and not os.path.exists(pic):
            try:
                with open(pic, "wb") as f:
                    f.write(urllib.request.urlopen(s["url"], timeout=30).read())
            except Exception:
                pass
        out.append({"id": cid, "name": s["name"], "pic": pic if os.path.exists(pic) else None})
    return sorted(out, key=lambda s: s["id"])


def racers(refresh=True, days=45):
    """Public subscribers plus everyone who asked to join in a comment, once each."""
    a = fetch(refresh)
    ids = {s["id"] for s in a}
    b = [s for s in (joiners(days) if refresh else []) if s["id"] not in ids]
    return sorted(a + b, key=lambda s: s["id"])
