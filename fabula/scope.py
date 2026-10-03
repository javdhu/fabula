"""The scope: a page that redraws a score's curves whenever the score (or the engine)
changes on disk. Binds localhost only; scores are Python and run as you."""
from __future__ import annotations

import importlib
import json
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PKG = Path(__file__).parent
SIGNALS = ["suspense_rate", "surprise", "curiosity", "irony", "secret", "dread", "hope", "fortune"]


def stamp(score: Path) -> str:
    files = [score, *PKG.glob("*.py"), *Path("runs", score.stem).glob("*/measure.json")]
    return str(max(f.stat().st_mtime_ns for f in files if f.exists()))


RELOAD = ["fabula.env", "fabula.score", "fabula.reader", "fabula.patterns", "fabula.search", "fabula.spec", "fabula.load", "fabula"]
LOCK = threading.Lock()


def build(score: Path) -> dict:
    with LOCK:
        # Reload the engine so edits to fabula/ show up without restarting the server.
        for name in RELOAD:
            if name in sys.modules:
                importlib.reload(sys.modules[name])
        return _build(score)


def _build(score: Path) -> dict:
    from fabula.load import load
    from fabula.reader import read

    cuts = []
    for cut in load(score):
        r = read(cut)
        end = cut.runtime
        n = max(2, min(1200, int(end * 2) + 1))
        ts = [end * i / (n - 1) for i in range(n)]
        cuts.append({
            "name": cut.name,
            "story": cut.story.title,
            "runtime": end,
            "shots": [{"t0": x.t0, "t1": x.t1, "text": x.text} for x in r.rows],
            "signals": {s: r.series(s) for s in SIGNALS},
            "suspense": [[t, r.suspense_at(min(t, end - 1e-9))] for t in ts],
            "beliefs": [x.beliefs for x in r.rows],
            "questions": [{"id": q.id, "text": q.text, "outcomes": list(q.outcomes), "truth": q.truth,
                           "kind": q.kind} for q in cut.story.questions],
            "targets": {s: env.sample(200) for s, env in cut.targets.items()},
            "target_names": {s: env.name or "target" for s, env in cut.targets.items()},
            "fits": r.fits(),
            "measured": _measured(score, cut.name),
            "summary": r.summary(),
        })
    return {"cuts": cuts}


def _measured(score: Path, cut: str) -> dict | None:
    f = Path("runs", score.stem, cut, "measure.json")
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    return {"signals": d["measured"], "beliefs": d["beliefs"], "agreement": d["agreement"],
            "panel": len(d["answers"][0]), "flags": d["flags"], "new_questions": d["new_questions"]}


def serve(score: Path, port: int) -> None:
    score = score.resolve()
    folder = score.parent

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body: bytes, ctype: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            name = parse_qs(u.query).get("score", [score.name])[0]
            path = folder / Path(name).name
            if u.path == "/":
                self.send((PKG / "scope.html").read_bytes(), "text/html; charset=utf-8")
            elif u.path == "/stamp":
                self.send(stamp(path).encode() if path.exists() else b"missing", "text/plain")
            elif u.path == "/data":
                try:
                    data = build(path)
                except Exception:
                    data = {"error": traceback.format_exc(limit=-4)}
                data["score"] = path.name
                data["scores"] = sorted(p.name for p in folder.glob("*.py"))
                self.send(json.dumps(data).encode(), "application/json")
            else:
                self.send_error(404)

    print(f"scope on http://127.0.0.1:{port}/  ({score})")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
