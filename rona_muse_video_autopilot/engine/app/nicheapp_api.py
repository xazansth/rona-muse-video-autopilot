# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Niche window: its page + API (2026-12-01). app/nicheapp.py reads the files, app/static/nicheapp.html (+ nicheapp.js,
nicheboard.js) draws them. The window's how-to: python -m app.nicheapp.

  GET  /nicheapp                         the page - its own window, no tab bar of the main studio (python -m app.nicheapp open);
                                         marks projects/.nicheapp_seen. Before the page's file is installed: a small "Loading..."
                                         page that asks again every 20 s (never a 404)
  POST /api/nicheapp/open                JSON {"step": optional find | watch | study | topic | make | start | niche | feeds |
                                         autopilot | scripts | voices} -> {"window": true | false}: the window of its own on THIS PC
                                         (false = no Edge / Chrome here, or the page is looked at from another device: the page
                                         opens /nicheapp in a tab itself) | 400 {"error": "bad" | "step"}
  GET  /api/nicheapp/videos[?type=long|shorts|unknown]   -> {"rows": [...], "strip": [...], "counts": {...}, "read_at": epoch} -
                                         the All videos board: every video the tools hold, one row per id, the newest uploads first
                                         (at most 1,500 - of that type only with ?type=, so the Long and Shorts tabs never crowd each
                                         other out; counts over every row of that type, + the totals of every type); strip = New
                                         outliers. Row: {id, title, channel, cid, short (true / false / null), secs, views,
                                         views_at, views_late, views_src, age_days, age_lo, age_hi, age_exact, vph, xn, xc, xc_n,
                                         xc_how, xc_at, subs, subs_at, subs_late, vps, ch_age_m, faceless, face, ch_face, lang,
                                         prox, niches [sid], src [{kind feed | run | start | shorts | search | video | script, at,
                                         label, sid | rid | key, niche, late, fallback}], fallback, saved, hidden, tx, sim} - each
                                         number's rule is in app/nicheapp.py's docstring
  GET  /api/nicheapp/channel/<cid>       the channel card from the Niche Finder's cache: {"read": "full", its numbers, checks, the
                                         money estimate, 12 newest uploads, top outliers} | {"read": "light", subscribers, median,
                                         uploads a week, last upload (days before the read), "age_months": null} | {"read": false}
  GET  /api/nicheapp/transcript/<vid>    a transcript the tools read before: {"read": true, lines [{t, text}], text (no timings
                                         kept), chapters, heat, peaks} | {"read": false}
  GET  /api/nicheapp/similar/<vid>       YouTube's up-next list a feed refresh kept: {"kept": true, "at", "items"} | {"kept": false}
An id that is not one (UC + 22 characters / 11 characters) answers 404 {"error": "id"} before any path is built, another ?type=
400 {"error": "type"}. Errors are codes
- the page words them with t(). The GETs read files only (0 YouTube calls, nothing written; a broken file = "read" 500). The POST
is OPEN in app/server.py (it opens a window - never new work) and comes from the studio page only: an Origin other than this PC is
refused and the X-Studio header is required (app/editor_api.py's rule), a body is at most 4 KB of JSON."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import gzip, json, os, sys, traceback

from flask import Blueprint, Response, abort, jsonify, request, send_from_directory

from app import nicheapp as N

bp = Blueprint("nicheapp", __name__)
HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
PAGE = "nicheapp.html"
MAX_BODY = 4096
NO_STORE = {"Cache-Control": "no-store"}
GZIP_MIN = 32 * 1024                                       # (an answer this big goes packed when the browser takes gzip)
WAIT_PAGE = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<script src="/static/i18n.js"></script><meta http-equiv="refresh" content="20"><title>Rona Studio</title>'
             '<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg,#07080c);color:var(--mut,#8f99ad);'
             'font:15px system-ui,sans-serif}</style></head><body><span data-i18n="common.loading">Loading&#8230;</span></body></html>')


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _body():
    if (request.content_length or 0) > MAX_BODY:
        return None
    raw = request.get_data(cache=False, as_text=False)[:MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return None
    try:
        d = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None
    return d if isinstance(d, dict) else None


def _packed(out):
    """a read's JSON, never cached; a big one (the long-video list: 1.1 MB -> 170 KB) goes packed (gzip) when the browser takes it.
    On the owner's PC (2026-12-01) the 1 MB list was cut on its way now and then (the connection reset after ~1 MB: an antivirus
    web shield) and the board showed "No videos yet"; packed it crosses in a few packets (nicheboard.js also reads a cut answer
    again by itself)"""
    resp = jsonify(out)
    resp.headers.update(NO_STORE)
    body = resp.get_data()
    if len(body) >= GZIP_MIN and request.accept_encodings["gzip"]:
        resp.set_data(gzip.compress(body, 5))               # (5: 22 ms for the 1.1 MB list - the same size as 9 within 3 %)
        resp.headers["Content-Encoding"] = "gzip"
        resp.headers["Vary"] = "Accept-Encoding"
    return resp


def _answer(fn):
    """a read -> its JSON (never cached by the browser, packed when big); a file the reader cannot handle -> 500 {"error": "read"}
    (logged)"""
    try:
        out = fn()
    except N.Bad as e:
        return jsonify(error=e.code), 404, NO_STORE
    except Exception:                                       # noqa: BLE001 - one broken file never takes the window down silently
        traceback.print_exc(file=sys.stderr)
        return jsonify(error="read"), 500, NO_STORE
    return _packed(out)


@bp.get("/nicheapp")
def page():
    N.seen()                                                # (once: the suggestions know this member opened the window)
    if os.path.isfile(os.path.join(STATIC, PAGE)):
        return send_from_directory(STATIC, PAGE)
    return Response(WAIT_PAGE, mimetype="text/html")


@bp.post("/api/nicheapp/open")
def open_app():
    """the Ideation link / the tab: the Niche window in a window of its own on THIS PC (Edge / Chrome app mode). {"window": false}
    = none was started (no such browser here, or the page is looked at from another device): the page opens /nicheapp itself."""
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    step = d.get("step")
    if step is not None and not (isinstance(step, str) and step in N.STEPS):
        return jsonify(error="step"), 400
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(window=False)
    from urllib.parse import urlsplit
    try:
        port = urlsplit("//" + (request.host or "")).port or 8765
    except ValueError:
        port = 8765
    return jsonify(window=bool(N.window_here(step, port)))


@bp.get("/api/nicheapp/videos")
def videos():
    kind = request.args.get("type") or None
    if kind not in (None, "all") and kind not in N.TYPES:
        return jsonify(error="type"), 400, NO_STORE
    return _answer(lambda: N.videos(kind=kind))


@bp.get("/api/nicheapp/channel/<cid>")
def channel_card(cid):
    if not N.cid_ok(cid):                                   # (checked before any path is built)
        return jsonify(error="id"), 404, NO_STORE
    return _answer(lambda: N.channel(cid))


@bp.get("/api/nicheapp/transcript/<vid>")
def transcript(vid):
    if not N.vid_ok(vid):
        return jsonify(error="id"), 404, NO_STORE
    return _answer(lambda: N.transcript(vid))


@bp.get("/api/nicheapp/similar/<vid>")
def similar(vid):
    if not N.vid_ok(vid):
        return jsonify(error="id"), 404, NO_STORE
    return _answer(lambda: N.similar(vid))
