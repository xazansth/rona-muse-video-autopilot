# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The AI assistant tab (BETA - ON for every member since the owner's release, 2026-11-25, opened from the Reaper Intelligence tab's AI
assistant card: studio/flags.py assistant(); RONA_ASSISTANT=0 turns it off on one PC): the pages and the numbers of studio/aiassist.py.
While it is off every route here answers 404.

  GET  /assistant                    the tab: 1 Your channel -> 2 Autopilot -> 3 Posting, each page in one frame (?embed=1)
  GET  /assistant/channel            Your channel (app/static/aichannel.html)
  GET  /assistant/posting            Posting (app/static/aipost.html)
  GET  /api/assistant                -> studio.aiassist.view(): {summary, proposal, lessons, data, insights, ...}
  POST /api/assistant/import         a YouTube Studio export (file / pasted text): the Content table or another table -> {result, view}
  DELETE /api/assistant/table/<kind> one table removed (content = the Content export) -> the view
  POST /api/assistant/lesson         {vid, cp, hidden: true | false} -> the view (the page's x / Undo)
  GET  /api/assistant/posting        -> studio.aiassist.posting(): the answers, the upload queue (read only), the ready / posted videos
An error answers {error (English), code}; the page shows its own words for the code (assist.err.<code>). This PC only (server.py's
before_request refuses other hosts and other web sites). Nothing here uploads, posts or logs in anywhere."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

from flask import Blueprint, abort, jsonify, request, send_from_directory

from studio import aiassist as AIA

bp = Blueprint("aiassist", __name__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
MAX = 20 * 1024 * 1024                                     # studio/studiocsv.py MAX_BYTES
ERR = {"off": "The AI assistant tab is not on for this studio.",
       "busy": "Autopilot's settings were being rewritten - try again in a second.",
       "nothing": "Drop a YouTube Studio export here, pick the file, or paste the table first.",
       "too_big": "That file is too big for a YouTube Studio export (over 20 MB).",
       "bad_table": "That table is not one this page keeps.",
       "unknown_lesson": "That lesson is not there any more - reload the page."}


def _err(code, status=400, msg=None):
    return jsonify(error=msg or ERR.get(code, code), code=code), status


def _on():
    if not AIA.on():
        abort(404)


@bp.get("/assistant")
def page():
    _on()
    return send_from_directory(STATIC, "assistant.html")


@bp.get("/assistant/channel")
def channel_page():
    _on()
    return send_from_directory(STATIC, "aichannel.html")


@bp.get("/assistant/posting")
def posting_page():
    _on()
    return send_from_directory(STATIC, "aipost.html")


def _view():
    v = AIA.view()
    return jsonify(retry=True) if v is None else jsonify(v)


@bp.get("/api/assistant")
def view():
    if not AIA.on():
        return _err("off", 404)
    return _view()


@bp.post("/api/assistant/import")
def import_export():
    if not AIA.on():
        return _err("off", 404)
    f = request.files.get("file")
    text = request.form.get("text") or ((request.get_json(silent=True) or {}).get("text") if request.is_json else None)
    try:
        if f and f.filename:
            data = f.read(MAX + 1)
            if len(data) > MAX:
                return _err("too_big")
            res = AIA.import_table(data, os.path.basename(f.filename))
        elif text and str(text).strip():
            res = AIA.import_table(str(text)[:MAX], "pasted table")
        else:
            return _err("nothing")
    except SystemExit as e:                                # not a Studio export: studiocsv / studiotables say why in plain words
        return _err("not_studio", msg=str(e))
    v = AIA.view()
    return jsonify(result=res, view=v)


@bp.delete("/api/assistant/table/<kind>")
def forget(kind):
    if not AIA.on():
        return _err("off", 404)
    try:
        AIA.forget_table(kind)
    except ValueError as e:
        return _err(str(e))
    return _view()


@bp.post("/api/assistant/lesson")
def lesson():
    if not AIA.on():
        return _err("off", 404)
    b = request.get_json(silent=True) or {}
    try:
        AIA.hide(str(b.get("vid") or ""), str(b.get("cp") or "7d"), undo=b.get("hidden") is False)
    except ValueError as e:
        return _err(str(e))
    return _view()


@bp.get("/api/assistant/posting")
def posting():
    if not AIA.on():
        return _err("off", 404)
    v = AIA.posting()
    return jsonify(retry=True) if v is None else jsonify(v)
