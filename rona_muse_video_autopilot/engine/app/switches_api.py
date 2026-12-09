# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The image engine's four parts on / off (studio/switches.py, 2026-12-08): this PC's switches and one video's own offs - the
contract the Editor window's page builds on.

  GET  /api/switches                      -> {switches: [{name, word, on, acts, where}]}  name RONA_FOOTDESIGN | RONA_FOOTBED |
                                             RONA_FOOTCROSS | RONA_CAMERA, word labels | bed | cross | camera, on = its own switch,
                                             acts = it acts on this PC (bed / cross need labels), where env_file | environment | default
  POST /api/switches  JSON {name, on}     name = a name or a word of the four, on = true / false -> the GET answer | 400 {error: bad}
                                             (one line of the studio's env file: studio.switches._env_set - no other line read back)
  GET  /api/switches/job?slug=            -> {slug, parts: [{word, say, pc, acts, video_off, state, built}], built} | 400
                                             state on | off_video | off_pc | off_style | off_rules | off_built; built (per part) None before the first page, else what
                                             the video's pages were made with; built (top) = a page of it exists
  POST /api/switches/job  JSON {slug, part, on}  -> the GET answer | 400 {error: bad | none} | 409 {error: team, why | busy (being
                                             made, or a render / a Fast export of it runs)} | 503 {error: held}
The POSTs are OPEN in app/server.py (settings, never new work - the 48-hour update rule leaves them alone) and come from the studio
page only (an Origin other than this PC refused, the X-Studio header required - app/footage_api.py's rule)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json
import os

from flask import Blueprint, abort, jsonify, request

bp = Blueprint("switches", __name__)
MAX_BODY = 1024
_NOT_IN_NAME = '/\\:*?"<>|'


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _body():
    """the POST's JSON object - None when it is over MAX_BODY bytes, not JSON or not an object"""
    if (request.content_length or 0) > MAX_BODY:
        return None
    try:
        d = json.loads(request.get_data(cache=False, as_text=False)[:MAX_BODY + 1].decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None
    return d if isinstance(d, dict) else None


def _proj():
    from app import jobs
    return jobs.PROJ


def _slug(s):
    """a request's folder name whose job.json is in the projects folder - None for anything else"""
    if (not isinstance(s, str) or not s or len(s) > 120 or s.startswith(".") or os.path.basename(s) != s
            or any(c in _NOT_IN_NAME for c in s)):
        return None
    return s if os.path.isfile(os.path.join(_proj(), s, "job.json")) else None


def _view():
    from studio import switches as SW
    return {"switches": SW.rows()}


def _job_view(slug):
    from studio import switches as SW
    parts = SW.video_rows(os.path.join(_proj(), slug))
    return {"slug": slug, "parts": parts, "built": parts[0]["built"] is not None}


@bp.get("/api/switches")
def view():
    return jsonify(_view())


@bp.post("/api/switches")
def save():
    _from_page()
    d = _body()
    from studio import switches as SW
    if d is None or not isinstance(d.get("on"), bool) or SW.word_of(d.get("name") if isinstance(d.get("name"), str) else "") is None:
        return jsonify(error="bad"), 400
    try:
        SW.set_pc(d["name"], d["on"])
    except SW.Refused:
        return jsonify(error="bad"), 400
    except OSError:                                   # (the env file held by another program: nothing changed)
        return jsonify(error="held"), 503
    return jsonify(_view())


@bp.get("/api/switches/job")
def job_view():
    s = _slug(request.args.get("slug"))
    if s is None:
        return jsonify(error="bad"), 400
    return jsonify(_job_view(s))


@bp.post("/api/switches/job")
def job_set():
    _from_page()
    d = _body()
    from studio import switches as SW
    s = _slug(d.get("slug")) if d is not None else None
    if s is None or not isinstance(d.get("on"), bool) or SW.word_of(d.get("part") if isinstance(d.get("part"), str) else "") is None:
        return jsonify(error="bad"), 400
    try:
        SW.set_video(s, d["part"], d["on"], _proj())
    except SW.Refused as e:                           # (Team mode: a video made on the other PC - 409 with the guard's words)
        if e.code == "busy":                          # (a running video: change it when its build is done - studio/mix.py's code)
            return jsonify(error="busy"), 409
        return (jsonify(error="team", why=e.msg), 409) if e.code == "team" else (jsonify(error=e.code), 400)
    except OSError:                                   # (its job.json held by another program: nothing changed)
        return jsonify(error="held"), 503
    return jsonify(_job_view(s))
