# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""EARS worker: runs INSIDE .venv_ears (earshot's own venv) - started by studio/ears.py as
`.venv_ears python -I -X utf8 studio/ears_worker.py [--warm]`, never imported by the studio (-I: no studio folder, no PYTHON* env).

One JSON request per line on stdin, one JSON answer per line on stdout (ASCII only); a loaded model stays warm for the life of the
process. Only earshot's own installed code is used (earshot.api + the onset / sync functions of earshot.timeline, MIT,
github.com/Leonxlnx/earshot at the commit studio/ears.py pins) - no earshot code lives in this repo.
  {"id": 1, "op": "match", "path": "...", "query": ["a wolf growl", "the sound of a wolf growl"]}
        -> {"id": 1, "ok": true, "result": {"z" (the best phrasing), "verdict", "query", "zs": [[query, z], ...], "like", ...}}
  {"id": 2, "op": "cuesync", "path": "stem_fx.wav", "cues": [{"t": 3.5, "id": "c0"}], "start": 240, "end": 480, "ctx": 30}
        -> {"items": [{"t", "id", "status", "offset_ms", ...}], "stats": {...}, "seconds"}
        no AI model: earshot's onset detector + cue sync on [start - ctx, end + ctx] of the file (decoded here, never cached)
  {"id": 3, "op": "ping"} / {"op": "quit"}
The first line it prints is {"ready": true, "version": "0.4.0"} (or {"ready": false, "error": ...} when earshot does not import).
--warm loads the CLAP model right away (on a fresh tiny noise file in EARSHOT_HOME) and then prints {"warmed": true}, so the
first real check does not wait for it (the download of the file runs meanwhile)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json
import os
import subprocess
import sys
import time

SR = 48000


def _match(api, q):
    qs = q["query"] if isinstance(q["query"], list) else [q["query"]]
    r = api.match(q["path"], qs, alts=q.get("alts") or None)
    return {"z": r.get("z"), "verdict": r.get("verdict"), "peak_dbfs": r.get("peak_dbfs"), "query": r.get("query"),
            "zs": [[x.get("query"), x.get("z")] for x in (r.get("results") or [])],
            "like": [[x.get("term"), x.get("z")] for x in (r.get("closest_vocab") or [])[:2]]}


def _decode(path, a, b):
    """float32 (n, 2) at 48 kHz of [a, b) s of the file (ffmpeg; a mono file is duplicated at unity, like earshot.audio)"""
    import numpy as np
    ch = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.strip().split(",")[0]
    mono = ch == "1"
    cmd = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", f"{a:.3f}"] if a else []) + (["-t", f"{b - (a or 0):.3f}"] if b else [])
    p = subprocess.run(cmd + ["-i", path, "-vn", "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1" if mono else "2", "-ar", str(SR), "-"],
                       capture_output=True)
    if p.returncode or not p.stdout:
        raise ValueError(f"cannot decode {os.path.basename(path)}: {p.stderr.decode(errors='replace').strip()[-200:]}")
    x = np.frombuffer(p.stdout, np.float32).copy()
    return np.repeat(x[:, None], 2, axis=1) if mono else x.reshape(-1, 2)


def _cuesync(q):
    """earshot's cue sync (the 'sync' part of earshot timeline) on one window of an effects stem, without its AI models: onsets
    (spectral flux, attack-refined), build-ups and level peaks within +-ctx s around [start, end), then each cue -> the sound
    that answers it. Measured on reaper_v35_promo (17 cues) and stick_long_demo_cozy (34): the same status for every cue as the
    full `earshot timeline` (which also runs CLAP / AST tags), in ~15 s instead of 4-6 min"""
    from earshot import timeline as T
    t0 = time.time()
    start, end, ctx = q.get("start"), q.get("end"), float(q.get("ctx") or T.CONTEXT_S)
    c0 = max(0.0, float(start) - ctx) if start is not None else 0.0
    c1 = float(end) + ctx if end is not None else None
    x = _decode(q["path"], c0, c1)
    dur = len(x) / SR
    lo, hi = (float(start), float(end)) if start is not None else (0.0, float("inf"))
    cues = [dict(c, t=round(float(c["t"]) - c0, 4)) for c in q.get("cues") or [] if lo <= float(c["t"]) < hi]
    ev = T.detect_events(x, lead=c0 == 0)
    sy = T.sync(cues, ev, None, None, T.level_envs(x))
    for it in sy["items"]:
        it["t"] = round(it["t"] + c0, 3)
        if it.get("event_t") is not None:
            it["event_t"] = round(it["event_t"] + c0, 3)
    keep = ("t", "id", "offset_ms", "status", "event_t", "event_prominence_db")
    return {"items": [{k: it.get(k) for k in keep if k in it} for it in sy["items"]],
            "stats": {k: v for k, v in sy["stats"].items() if not isinstance(v, (list, dict))},
            "heard_s": round(dur, 2), "context": [round(c0, 3), round(c0 + dur, 3)], "seconds": round(time.time() - t0, 2)}


def _warm(api):
    """load CLAP now: a fresh 0.5 s noise file (new content every start, so earshot's result cache cannot answer it without the
    model), matched against one word"""
    import numpy as np
    import soundfile as sf
    home = os.environ.get("EARSHOT_HOME") or "."
    os.makedirs(home, exist_ok=True)
    p = os.path.join(home, "warm_noise.wav")
    sf.write(p, (np.random.default_rng(int(time.time() * 1000) % 2 ** 31).standard_normal(24000) * 0.1).astype("float32"), 48000)
    api.match(p, "noise")


def main():
    out = sys.stdout
    sys.stdout = sys.stderr                      # whatever a library prints goes to the log, never into the answers

    def send(d):
        out.write(json.dumps(d, ensure_ascii=True, default=str) + "\n")
        out.flush()
    try:
        import earshot
        from earshot import api
    except Exception as e:                       # noqa: BLE001 - a broken install is an answer, not a crash
        send({"ready": False, "error": f"earshot does not import: {type(e).__name__}: {e}"[:400]})
        return 2
    send({"ready": True, "version": getattr(earshot, "__version__", "?")})
    if "--warm" in sys.argv:
        try:
            _warm(api)
            send({"warmed": True})
        except Exception as e:                   # noqa: BLE001
            print(f"warm-up failed: {e}", file=sys.stderr)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            q = json.loads(line)
        except ValueError:
            continue
        rid, op = q.get("id"), q.get("op")
        if op == "quit":
            send({"id": rid, "ok": True, "result": {}})
            break
        try:
            if op == "match":
                res = _match(api, q)
            elif op == "cuesync":
                res = _cuesync(q)
            elif op == "ping":
                res = {"pong": True}
            else:
                raise ValueError(f"unknown op {op!r}")
            send({"id": rid, "ok": True, "result": res})
        except Exception as e:                   # noqa: BLE001 - one bad file never ends the session
            send({"id": rid, "ok": False, "error": f"{type(e).__name__}: {e}"[:400]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
