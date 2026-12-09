# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Channel Reaper window's page (2026-12-08) and the apps' shared switch.

  GET  /reaperapp                  the page - its own window, no tab bar of the main studio (python -m app.reaperapp open). Before the
                                   page's file is installed: a small "Loading..." page that asks again every 20 s (never a 404)
  POST /api/reaperapp/open         JSON {"step": optional, one of app.reaperapp.STEPS} -> {"window": true | false} (false = no Edge /
                                   Chrome here, or the page is looked at from another device: the page opens /reaperapp in a tab itself)
                                   | 400 {"error": "bad" | "step"}
  POST /api/apps/open              JSON {"app": "editor" | "niche" | "reaper" | "thumbs", "step": optional (niche / reaper only)} ->
                                   {"window": true | false, "already": true when the Editor window was open already, "url": the path
                                   to open in a tab when window is false}: the app switcher's (app/static/appswitch.js) and HOME's
                                   launcher row's one call - it calls each module's own window function (app.editor, app.nicheapp,
                                   app.reaperapp, app.thumbapp - the last imported only now: a studio without it answers 404
                                   {"error": "missing"}) | 400 {"error": "bad" | "app" | "step"}
Both POSTs are OPEN in app/server.py (they open a window - never new work) and come from the studio page only: an Origin other than
this PC is refused and the X-Studio header is required (app/nicheapp_api.py's rule), a body is at most 4 KB of JSON."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os
import re as _re

from flask import Blueprint, Response, jsonify, request, send_from_directory

from app import reaperapp as R
from app.nicheapp_api import WAIT_PAGE, _body, _from_page

bp = Blueprint("reaperapp", __name__)
apps_bp = Blueprint("apps", __name__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PAGE = "reaperapp.html"
_TRACK = {"niche": "nicheapp", "reaper": "reaper", "thumbs": "thumbs"}   # the app -> the name its window beats under (app/static/appwin.js)


def _open_here(which):
    """is this app's window open now in an app window of its own (app/autostart.py windows(): the pages' own beats)? Only when Edge /
    Chrome are here - a browser tab or Claude's Browser pane is not that window"""
    try:
        from app import autostart as AS, editor as E
        if not E.app_browser():
            return False
        a = AS.windows()
        n = {**(a.get("apps") or {}), **((a.get("more") or {}).get("apps") or {})}
        return (n.get(_TRACK[which]) or 0) > 0
    except Exception:                                       # noqa: BLE001 - unknown = open it
        return False


PATHS = {"editor": "/editor", "niche": "/nicheapp", "reaper": "/reaperapp", "thumbs": "/thumbapp"}


def _port():
    from urllib.parse import urlsplit
    try:
        return urlsplit("//" + (request.host or "")).port or 8765
    except ValueError:
        return 8765


@bp.get("/reaperapp")
def page():
    if os.path.isfile(os.path.join(STATIC, PAGE)):
        return send_from_directory(STATIC, PAGE)
    return Response(WAIT_PAGE, mimetype="text/html")


@bp.post("/api/reaperapp/open")
def open_reaper():
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    step = d.get("step")
    if step is not None and not (isinstance(step, str) and step in R.STEPS):
        return jsonify(error="step"), 400
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(window=False)
    return jsonify(window=bool(R.window_here(step, _port())))


@apps_bp.post("/api/apps/open")
def open_app():
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    which, step = d.get("app"), d.get("step")
    if which not in PATHS:
        return jsonify(error="app"), 400
    if step is not None and not isinstance(step, str):
        return jsonify(error="step"), 400
    mod = None
    if which == "niche":
        from app import nicheapp as mod
    elif which == "reaper":
        mod = R
    elif which == "thumbs":
        try:
            from app import thumbapp as mod                 # (another builder's module: imported only now, never at start)
        except (ImportError, SystemExit):
            return jsonify(error="missing"), 404
        if not getattr(mod, "enabled", lambda: True)():      # OFF for members since 2026-12-08: to the member it is not in this studio
            return jsonify(error="missing"), 404
    steps = getattr(mod, "STEPS", None)
    if which == "thumbs":                                   # (a project id: ~solo slugs start with ~)
        if step is not None and not _re.fullmatch(r"[~\w-]{1,60}", step):
            step = None
    elif step is not None and (which in ("editor",) or (steps is not None and step not in steps)):
        return jsonify(error="step"), 400
    port = _port()
    url = PATHS[which] + (("#" + step) if step else "")
    if which == "thumbs" and hasattr(mod, "window_url"):
        try:
            url = "/" + mod.window_url(step, port).split("/", 3)[3]
        except Exception:                                   # noqa: BLE001 - the path guess stays
            pass
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(window=False, url=url)
    if which == "editor":
        from app import editor as E
        w = E.window_here(None, port)
        if w == "shown":                                    # (one is open already: no second one)
            return jsonify(window=True, already=True, url=url)
        return jsonify(window=bool(w), url=url)
    if which in _TRACK and _open_here(which):                 # (this window is open already: no second one)
        return jsonify(window=True, already=True, url=url)
    if hasattr(mod, "window_here"):
        return jsonify(window=bool(mod.window_here(step, port)), url=url)
    return jsonify(window=mod.open_window(step, say=lambda *_a: None) == 0, url=url)
