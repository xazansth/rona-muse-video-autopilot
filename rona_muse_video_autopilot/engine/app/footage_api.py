# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOME -> Footage (studio/footage.py, 2026-11-30): the member's two lasting footage choices, saved for every next video - the
licence (Automatic / Creative Commons only / Every licence) and the matching (Exact / Faster).

  GET  /api/footage                       -> {licence, match, fast_tries, fast_minutes, changed: {licence?: epoch, match?: epoch}}
  POST /api/footage  JSON {licence?: "auto" | "cc" | "any", match?: "exact" | "fast"}   -> the GET answer | 400
The POST is OPEN in app/server.py (a setting, never new work - the 48-hour update rule leaves it alone) and comes from the studio
page only (an Origin other than this PC refused, the X-Studio header required - app/smartlib_api.py's rule)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json

from flask import Blueprint, abort, jsonify, request

bp = Blueprint("footage", __name__)
MAX_BODY = 1024


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _view():
    from studio import footage as FP
    s = FP.settings()
    return {"licence": s["licence"], "match": s["match"], "fast_tries": FP.FAST_TRIES, "fast_minutes": FP.FAST_BUDGET_S // 60,
            "changed": {k: v for k, v in (s.get("at") or {}).items() if k in ("licence", "match")}}


@bp.get("/api/footage")
def view():
    return jsonify(_view())


@bp.post("/api/footage")
def settings():
    _from_page()
    if (request.content_length or 0) > MAX_BODY:
        return jsonify(error="bad"), 400
    try:
        d = json.loads(request.get_data(cache=False, as_text=False)[:MAX_BODY + 1].decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return jsonify(error="bad"), 400
    if not isinstance(d, dict) or not any(k in d for k in ("licence", "match")):
        return jsonify(error="bad"), 400
    from studio import footage as FP
    try:
        todo = [FP.clean(k, d[k]) for k in ("licence", "match") if k in d]      # (each checked first: a bad one changes nothing)
        if any(not isinstance(d[k], str) for k in ("licence", "match") if k in d):
            raise ValueError("a choice is a word")
        for k, v in todo:
            FP.set_setting(k, v)
    except (ValueError, TypeError) as e:
        return jsonify(error="bad", why=str(e)), 400
    return jsonify(_view())
