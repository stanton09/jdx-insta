"""Post every due item in queue/*.json to @jdx_group, then record it in state/posted.json.
Item: {"when": "2026-12-21T09:07" (New York time; omit = now), "kind": "IMAGE"|"CAROUSEL"|"REELS"|"STORY",
       "url": "...", "urls": [...], "caption": "...", "story_url": "9:16 image or video also shared to the Story", "first_comment": "optional question posted by us under the post",
       "audio_query": "optional Instagram music search for a Reel"}
Uses the direct Instagram API when it is set up; otherwise falls back to Make (no Stories or music there)."""
import datetime, json, os, pathlib, sys, urllib.request, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import graph

ROOT = pathlib.Path(__file__).resolve().parent.parent
DONE = ROOT / "state" / "posted.json"
done = json.loads(DONE.read_text()) if DONE.exists() else {}
now = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York")).replace(tzinfo=None)
DRY = bool(os.environ.get("DRY_RUN"))


def make(payload):
    url = os.environ.get("MAKE_PUBLISH_URL", "")
    if not url:
        raise RuntimeError("Neither the direct API nor MAKE_PUBLISH_URL is available")
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=180).read().decode()


def post(it):
    kind, cap = it["kind"].upper(), it.get("caption", "")
    if graph.available():
        if kind == "CAROUSEL":
            mid = graph.publish_carousel(it["urls"], cap)
        elif kind == "STORY":
            mid = graph.publish("STORIES", it["url"], "")
        else:
            audio = {"audio_id": it["audio_id"]} if kind == "REELS" and it.get("audio_id") else None
            if audio:  # mix levels: Instagram music vs the video's own sound effects (0-100)
                audio.update({k: it[k] for k in ("audio_volume", "video_volume") if k in it})
            if kind == "REELS" and not audio and it.get("audio_query"):
                try:
                    hits = graph.search_audio(it["audio_query"], limit=1)
                    audio = {"audio_id": hits[0].get("audio_id") or hits[0]["id"]} if hits else None
                except Exception as e:
                    print("Music lookup failed, posting without:", e)
            mid = graph.publish(kind, it["url"], cap, audio=audio, cover_url=it.get("cover_url"))
        if it.get("first_comment") and kind != "STORY":  # a question from us gets the thread started
            try:
                graph.call("POST", f"{mid}/comments", message=it["first_comment"]); print("First comment added")
            except Exception as e:
                print("First comment skipped:", str(e)[:150])
        if it.get("story_url") and kind != "STORY":
            try:
                print("Story:", graph.publish("STORIES", it["story_url"], ""))
            except Exception as e:
                print("Story failed (post is still up):", e)
        return mid
    if kind == "CAROUSEL" and len(it["urls"]) == 5:
        return make({"kind": "JDX_CAROUSEL5", "caption": cap, **{f"url{i+1}": u for i, u in enumerate(it["urls"])}})
    if kind in ("IMAGE", "REELS"):
        return make({"kind": "JDX_" + kind, "caption": cap, "url": it["url"]})
    raise RuntimeError(f"{kind} needs the direct API, which is not set up yet")


fail = 0
for f in sorted((ROOT / "queue").glob("*.json")):
    if f.name in done:
        continue
    it = json.loads(f.read_text())
    when = datetime.datetime.fromisoformat(it["when"]) if it.get("when") else now
    if when > now:
        print(f"Not due yet: {f.name} ({when})"); continue
    if (now - when).days >= 2:
        print(f"Skipping stale item (over 2 days late): {f.name}"); done[f.name] = "skipped-stale"; continue
    print(f"Posting {f.name} [{it['kind']}]" + (" (dry run)" if DRY else ""))
    if DRY:
        continue
    try:
        done[f.name] = str(post(it)); print("Posted:", done[f.name])
    except Exception as e:
        fail = 1; print(f"::error::{f.name} failed: {e}")
    DONE.write_text(json.dumps(done, indent=1))
DONE.write_text(json.dumps(done, indent=1))
sys.exit(fail)
