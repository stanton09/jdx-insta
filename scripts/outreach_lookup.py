"""Read-only: for each handle in outreach/accounts.txt, fetch public profile info and the latest posts
(Instagram business discovery) and save them to state/outreach.json. Posts, likes and comments are never made here."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import graph
ROOT = pathlib.Path(__file__).resolve().parent.parent
out = {}
for h in [l.strip().lstrip("@") for l in open(ROOT / "outreach" / "accounts.txt") if l.strip() and not l.startswith("#")]:
    f = f"business_discovery.username({h}){{username,name,followers_count,media_count,website,biography,media.limit(3){{caption,permalink,timestamp,media_type}}}}"
    try:
        d = graph.call("GET", graph.ig_id(), fields=f).get("business_discovery", {})
        d["media"] = [{**m, "caption": (m.get("caption") or "")[:400]} for m in d.get("media", {}).get("data", [])]
        out[h] = d
    except Exception as e:
        out[h] = {"error": str(e)[:200]}
(ROOT / "state" / "outreach.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print("looked up", len(out))
