# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The home page's "Gemini keys" box (right under Download proxies, /#gemini) - studio/gemkeys.py (bug mwdh701b, 2026-11-12).

A member's long videos needed more Gemini requests than one free key gives in a day: the box lists the keys of .env (GEMINI_API_KEY,
GEMINI_API_KEY_2 ... _9) masked as AQ.A...last4 / AIza...last4 with each one's state (works / busy for a moment / resting until
... / refused by Google), checks one with a tiny call, removes one, and adds another (the member pastes it on the page - never in
a chat).

  GET  /api/gemini   -> {"keys": [{"n", "name", "mask", "state", "kind", "until", "models", "why", "env", "same_as", "last_ok"}],
                         "count", "usable", "all_until"} - never a value, never a fingerprint
  POST /api/gemini   JSON (at most 1 KB): {"add": "<key>"} -> {"added": n, "mask", "check": ok|day|minute|auth|model|error, "why"}
                     + the list | {"error": "bad" | "dup" (+ "n") | "full"}; {"remove": n} -> {"removed": n} + the list |
                     {"error": "none" | "env"}; {"check": n} -> {"checked": {n, mask, check, why}} + the list
Errors are codes - the page words them with t(). No answer ever repeats a key; the key a member pastes is only written to .env.
Only from the studio page (like app/proxy_login_api.py): an Origin other than this PC is refused and the X-Studio header is required
(a form on another web site can send neither); the server itself answers only on localhost and refuses cross-site POSTs."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
from flask import Blueprint, abort, jsonify, request

bp = Blueprint("gemkeys", __name__)
MAX_BODY = 1024


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _list():
    from studio import gemkeys as GK
    s = GK.status()
    return {"keys": s["keys"], "count": s["count"], "usable": s["usable"], "all_until": s["all_until"]}


@bp.get("/api/gemini")
def gemini_list():
    return jsonify(_list())


@bp.post("/api/gemini")
def gemini_post():
    _from_page()
    if (request.content_length or 0) > MAX_BODY:
        return jsonify(error="big"), 413
    raw = request.get_data(cache=False, as_text=False)[:MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return jsonify(error="big"), 413
    try:
        import json
        d = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return jsonify(error="bad"), 400
    if not isinstance(d, dict):
        return jsonify(error="bad"), 400
    from studio import gemkeys as GK
    if "add" in d:
        try:
            n = GK.add(str(d.get("add") or ""))
        except GK.KeyRefused as e:
            return jsonify({**_list(), "error": e.code, **({"n": e.n} if e.n else {})}), (400 if e.code == "bad" else 200)
        row = next(iter(GK.check(n)), {"n": n, "mask": "", "check": "error", "why": ""})
        return jsonify({**_list(), "added": n, "mask": row["mask"], "check": row["check"], "why": row["why"]})
    if "remove" in d:
        try:
            n = GK.remove(int(d.get("remove")))
        except (TypeError, ValueError) as e:
            code = getattr(e, "code", "none")
            return jsonify({**_list(), "error": code}), 200
        return jsonify({**_list(), "removed": n})
    if "check" in d:
        try:
            n = int(d.get("check"))
        except (TypeError, ValueError):
            return jsonify(error="bad"), 400
        row = next(iter(GK.check(n)), None)
        if row is None:
            return jsonify({**_list(), "error": "none"}), 200
        return jsonify({**_list(), "checked": row})
    return jsonify(error="bad"), 400
