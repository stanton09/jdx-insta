"""Read-only: look up Instagram music for a few searches and save the results to state/audio_probe.json."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import graph
out = {}
for q in [l.strip() for l in open(pathlib.Path(__file__).parent.parent / "probe" / "queries.txt") if l.strip()]:
    try:
        out[q] = graph.search_audio(q, limit=6)
    except Exception as e:
        out[q] = f"error: {e}"
(pathlib.Path(__file__).parent.parent / "state" / "audio_probe.json").write_text(json.dumps(out, indent=1))
