# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOME -> Clips and photos (studio/mix.py, 2026-12-04): how much of a video is moving clips and how much is photos - the member's
lasting choice for every next video, and a waiting video's own one on its card in My videos.

  GET  /api/mix?seconds=&style=           -> studio.mix page_view: every level (Auto, Designed about 25 %, Mixed about 40 %, the
                                             member's own percent, Footage) with its share, clips, photos and about how long its
                                             footage takes on this PC for this script (no seconds: a typical 10-minute video)
  POST /api/mix       JSON {mix, seconds?, style?}  mix: "auto" | "designed" | "mixed" | "footage" | a percent | "default" (no
                                             choice of the member's own) -> the GET answer | 400 | 503 {error: held}: the
                                             saved choice's file is held by another program - nothing saved
  GET  /api/mix/job?slug=                 -> studio.mix card_view: that video's own choice, what it follows, its levels | 400
  POST /api/mix/job   JSON {slug, mix}    -> the card | 400 (a bad value or name) | 409 {error: desk | planned | team | busy | none} |
                                             503 {error: held}
  POST /api/mix/told                      -> {ok: true}: the member saw the first-video note of the studio's automatic mix
The POSTs are OPEN in app/server.py (settings, never new work - the 48-hour update rule leaves them alone) and come from the studio
page only (an Origin other than this PC refused, the X-Studio header required - app/smartlib_api.py's rule)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json
import os

from flask import Blueprint, abort, jsonify, request

bp = Blueprint("mix", __name__)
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
    """a request's folder name whose job.json is in the projects folder - None for anything else (a path, "..", a name with no
    request)"""
    if (not isinstance(s, str) or not s or len(s) > 120 or s.startswith(".") or os.path.basename(s) != s
            or any(c in _NOT_IN_NAME for c in s)):
        return None
    return s if os.path.isfile(os.path.join(_proj(), s, "job.json")) else None


def _job(slug):
    from app import jobs
    j = jobs.load_json(os.path.join(_proj(), slug, "job.json"), {})
    return j if isinstance(j, dict) else {}


def _secs(v):
    """the script's seconds (the page's word count or its voice-over) - None: a typical 10-minute video"""
    if isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if 0 < f <= 36000 else None


def _style(v):
    return v.strip()[:80] if isinstance(v, str) else ""


def _mix(v):
    """the member's value -> studio.mix's (auto, designed, mixed, footage, a percent, "default") - None for anything else (a yes
    or no, a list, a word it does not know, a percent over 100)"""
    from studio import mix as MX
    if isinstance(v, bool) or not isinstance(v, (str, int)):
        return None
    try:
        return MX.parse(v)
    except ValueError:
        return None


@bp.get("/api/mix")
def view():
    from studio import mix as MX
    return jsonify(MX.page_view(_secs(request.args.get("seconds")), _style(request.args.get("style")), _proj()))


@bp.post("/api/mix")
def save():
    _from_page()
    d = _body()
    v = _mix(d.get("mix")) if d is not None else None
    if v is None:
        return jsonify(error="bad"), 400
    from studio import mix as MX
    try:
        MX.save(v, _proj())
    except OSError:                                   # (.mix.json held by another program: nothing saved, the page says so)
        return jsonify(error="held"), 503
    return jsonify(MX.page_view(_secs(d.get("seconds")), _style(d.get("style")), _proj()))


@bp.get("/api/mix/job")
def job_view():
    s = _slug(request.args.get("slug"))
    if s is None:
        return jsonify(error="bad"), 400
    from studio import mix as MX
    return jsonify(MX.card_view(s, _job(s), _proj()))


@bp.post("/api/mix/job")
def job_set():
    _from_page()
    d = _body()
    s = _slug(d.get("slug")) if d is not None else None
    if s is None or _mix(d.get("mix")) is None:
        return jsonify(error="bad"), 400
    from studio import mix as MX
    try:
        MX.set_request(s, d["mix"], _proj())          # (its own lock on job.json: the page's runner and the console take it too)
    except MX.Refused as e:
        return jsonify(error=e.code), (400 if e.code == "bad" else 409)
    except OSError:                                   # (its job.json held by another program: nothing changed)
        return jsonify(error="held"), 503
    return jsonify(MX.card_view(s, _job(s), _proj()))


@bp.post("/api/mix/told")
def told():
    _from_page()
    from studio import mix as MX
    MX.seen(_proj())
    return jsonify(ok=True)
