# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Livestream hunter = "Live now" on the page (V5.1, 2026-11-17): app/static/livewatch.js LiveWatch.mountHunt (the GTA 6 Farm's
"Watch GTA 6 streams live" card + the Clipping Farm's Stream -> Watch live pane). The hunter itself is studio/livehunt.py - ONE per
page server (a round thread + its chat thread), running only while a Live now block is DISPLAYED (its heartbeat). GET never
starts work. No Twitch app, key, token or login anywhere.

  GET    /api/livehunt?ctx=gta6|clip[&list=1]        the view: the live rows ranked + the folded ones + the status (list=1: + the list)
  POST   /api/livehunt/on {ctx}                      the displayed block's heartbeat (every 60 s): starts / keeps the hunter
  POST   /api/livehunt/check {ctx}                   Check now (429 code too_soon within 120 s)
  POST   /api/livehunt/add {channel, lang?, site?}   a streamer on the member's list - a Twitch name / link, a YouTube channel link
                                                     or (site "youtube") a bare @handle, YouTube only while YouTube Live is unlocked
                                                     (400 code empty | vod_link | kick | not_twitch | bad_name | clip | yt_video |
                                                     youtube_locked | bad_lang | full | already)
  DELETE /api/livehunt/s/<key>                       your own -> removed; shared / farmed -> hidden (key: a Twitch login, a YouTube
                                                     "@handle" or "UC..." channel id - LH.norm_key)
  POST   /api/livehunt/s/<key>/show                  hidden -> shown again
  POST   /api/livehunt/s/<key>/mark {stance?, rights?, lang?}   the member's own mark (Clipping: allows | no | unknown)
  POST   /api/livehunt/settings {lang?, gta_only?, my_lang_only?, allows_only?}
  GET    /api/livehunt/prev/<name>.jpg               the picture the hunter saved (a Twitch login, or y-<20 hex> for a YouTube row:
                                                     LH.prev_name - never fetched here)
Farm it = the existing POST /api/live/start (via: "hunt"; a streamer marked "no" -> 400 hunt_no). Every POST / DELETE is in app/server.py
WORK (on, check: new work - the 48-hour rule stops them) or OPEN (the member's own list and settings, always allowed)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re

from flask import Blueprint, jsonify, request

from app import fileserve as FS
from studio import livehunt as LH

bp = Blueprint("hunt", __name__)
LOGIN_RX = re.compile(r"[a-z0-9_]{3,25}")                    # (a Twitch login - a row key: LH.norm_key)


def _err(code, status=400, **kw):
    """an error the page shows in the member's language (lw.hunt.* / live.err.<code>); `error` = the English words"""
    return jsonify(dict(error=kw.pop("msg", None) or LH.WORDS.get(code, code), code=code, **kw)), status


def _ctx(v):
    return v if v in ("gta6", "clip") else "gta6"


@bp.get("/api/livehunt")
def hunt_view():
    try:
        return jsonify(LH.hunter().view(_ctx(request.args.get("ctx")), with_list=request.args.get("list") == "1"))
    except Exception as e:                                # noqa: BLE001 - the page keeps its last rows
        LH.log(f"view failed: {type(e).__name__}: {LH.scrub(e)}")
        return _err("bad", 500, msg="The live list could not be read - try again in a moment.")


@bp.post("/api/livehunt/on")
def hunt_on():
    d = request.get_json(silent=True) or {}
    h = LH.hunter()
    h.beat(_ctx(d.get("ctx")))
    return jsonify(ok=True, running=h.running())


@bp.post("/api/livehunt/check")
def hunt_check():
    d = request.get_json(silent=True) or {}
    h = LH.hunter()
    h.beat(_ctx(d.get("ctx")))
    ok, code = h.check_now()
    if not ok:
        return _err(code, 429)
    return jsonify(ok=True)


@bp.post("/api/livehunt/add")
def hunt_add():
    d = request.get_json(silent=True) or {}
    lang = d.get("lang") or None
    site = d.get("site") if d.get("site") in ("twitch", "youtube") else None
    try:
        login, bad = LH.add(str(d.get("channel") or ""), lang=lang, src="page", site=site)
    except (OSError, ValueError):
        return _err("busy", 409, msg="Busy - try again.")
    if bad:
        name = (LH.add_key(str(d.get("channel") or ""), site)[0] or str(d.get("channel") or "").strip())[:40]
        return _err(bad, max=LH.CAP_MINE, name=name)
    return jsonify(ok=True, login=login)


def _login(login):
    return LH.norm_key(login)                             # (a Twitch login, or a YouTube row's "@handle" / "UC..." - never lower-cased)


@bp.delete("/api/livehunt/s/<login>")
def hunt_remove(login):
    lg = _login(login)
    if not lg:
        return _err("bad_name", 404)
    try:
        r = LH.remove(lg)
    except (OSError, ValueError):
        return _err("busy", 409, msg="Busy - try again.")
    if not r:
        return _err("bad_name", 404, msg="Not on your list.")
    return jsonify(ok=True, done=r)


@bp.post("/api/livehunt/s/<login>/show")
def hunt_unhide(login):
    lg = _login(login)
    if not lg:
        return _err("bad_name", 404)
    try:
        LH.unhide(lg)
    except (OSError, ValueError):
        return _err("busy", 409, msg="Busy - try again.")
    return jsonify(ok=True)


@bp.post("/api/livehunt/s/<login>/mark")
def hunt_mark(login):
    lg = _login(login)
    if not lg:
        return _err("bad_name", 404)
    d = request.get_json(silent=True) or {}
    try:
        m = LH.mark(lg, stance=d.get("stance"), rights=d.get("rights"), lang=d.get("lang"))
    except ValueError:
        return _err("bad", msg="That did not work.")
    except OSError:
        return _err("busy", 409, msg="Busy - try again.")
    return jsonify(ok=True, mark=m)


@bp.post("/api/livehunt/settings")
def hunt_settings():
    d = request.get_json(silent=True) or {}
    ch = {k: d.get(k) for k in ("lang", "gta_only", "my_lang_only", "allows_only") if d.get(k) is not None}
    for k in ("gta_only", "my_lang_only", "allows_only"):
        if k in ch:
            ch[k] = bool(ch[k])
    try:
        s = LH.settings(**ch)
    except ValueError:
        return _err("bad_lang", msg="Not a language of the list.")
    except OSError:
        return _err("busy", 409, msg="Busy - try again.")
    return jsonify(ok=True, settings=s)


@bp.get("/api/livehunt/prev/<name>")
def hunt_prev(name):
    m = re.fullmatch(r"([a-z0-9_]{3,25}|y-[0-9a-f]{20})\.jpg", name or "")
    d = LH.D("prev")
    if not m or not os.path.isfile(os.path.join(d, name)):
        return _err("bad_name", 404, msg="No picture.")
    r = FS.send_from_directory(d, name, conditional=True, max_age=60)   # (projects/.livehunt: opened shared, app/fileserve.py)
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r
