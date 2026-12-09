# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos / the Autopilot ready card -> "Thumbnail" (studio/thumbnail.py): the Arena prompt with the 3 steps, a drop zone for the picture
the member downloaded from Arena (-> 1920x1080 JPG under 2 MB) and "Use a frame of my video instead" (a real frame + the title). The
member logs in to Arena and agrees to its terms there - the studio never does. Files stay in projects/<slug>/out/thumbnail/.

  GET  /api/thumbnail?video=<slug>/out/<video>.mp4    -> {prompt, title, hook, derived, arena, vertical, files}
  POST /api/thumbnail/upload   form: video, file      -> {file: {name, kb, fit, axis, cut}, files}   only JPG / PNG / WEBP, up to 25 MB;
                                                         fit trim / blur = the picture was not 16:9 (the page says what that means)
  POST /api/thumbnail/frame    {video, title?, line?, pick?} -> {file, at, pick, count, captions, title, line, files}   the auto frame (pick = the
                                                         Nth candidate, 0 = the best); title / line = the words in quotes in the
                                                         member's prompt box (else the kit's), checked and capped here
  POST /api/thumbnail/reaper   {video}                -> {reaper: {items, sheet, feed}, checked}   Rona Studio's own thumbnails from the
                                                         video's data (studio/thumbmaker.py: about a minute, on this PC); checked =
                                                         the gun / blood picture check ran (no picture model = the page says LOOK)
  POST /api/thumbnail/reaper/use {video, n}           -> {file, files, feed}   thumbnail n -> out/thumbnail/reaper_<n>.jpg (Your thumbnails)
video = the path My videos plays (relative to projects/). Only a finished video in projects/<slug>/out/ (never a reference / research
file); this PC only (server.py's before_request refuses other hosts and other web sites)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, threading, traceback

from flask import Blueprint, jsonify, request

from studio import premiere as PR, thumbnail as TH, thumbmaker as TM

bp = Blueprint("thumbnail", __name__)
_BUSY, _LOCK = set(), threading.Lock()             # videos whose frame thumbnail is being made now (a double click waits)
TITLE_MAX, LINE_MAX = 40, 60                       # characters: 2-3 words read best, compose() shrinks long ones to fit anyway


def _text(v, cap):
    """the member's words for the picture (one line, no double quotes) cut at a word to `cap` characters; None = not sent"""
    if v is None:
        return None
    s = TH._words(str(v))[:cap + 1]
    return (s if len(s) <= cap else s[:cap].rsplit(" ", 1)[0]).strip(" ,.;:-")


def _video():
    """the finished video named by the request -> its path relative to projects/ (<slug>/out/<video>.mp4), else None"""
    v = (request.values.get("video") or (request.get_json(silent=True) or {}).get("video") or "").strip()
    try:
        rel = PR._rel_video(v)
    except (PR.ExportError, ValueError):            # outside projects/, another drive, a network share
        return None
    parts = rel.split("/")
    if len(parts) != 3 or parts[1] != "out" or not TH._safe_slug(parts[0]) or any(p in ("", ".", "..") for p in parts):
        return None
    p = os.path.abspath(os.path.join(TH.PROJ, *parts))
    if not p.startswith(os.path.abspath(TH.PROJ) + os.sep) or not os.path.isfile(p) or PR.blocked(p):
        return None
    return rel


def _bad():
    return jsonify(error="That video is not in your projects folder any more - refresh the page."), 400


@bp.get("/api/thumbnail")
def info():
    rel = _video()
    if not rel:
        return _bad()
    try:
        return jsonify(TH.page_info(rel))
    except TH.ThumbError as e:
        return jsonify(error=str(e)), 400


@bp.post("/api/thumbnail/upload")
def upload():
    if (request.content_length or 0) > TH.MAX_UPLOAD + 256 * 1024:  # before the form is read
        return jsonify(error="That file is too big (over 25 MB). Use the picture you downloaded from Arena."), 413
    rel = _video()
    if not rel:
        return _bad()
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="Drop the picture you downloaded from Arena (JPG, PNG or WEBP)."), 400
    data = f.read(TH.MAX_UPLOAD + 1)
    slug = rel.split("/")[0]
    try:
        made = TH.save_upload(slug, data, f.filename)
    except TH.ThumbError as e:
        return jsonify(error=str(e)), 400
    return jsonify(file=made, files=TH.files(slug), feed=TH._url(slug, "feed.jpg"))   # feed.jpg: rebuilt by save_upload when the niche winners are there


@bp.post("/api/thumbnail/frame")
def frame():
    rel = _video()
    if not rel:
        return _bad()
    with _LOCK:
        if rel in _BUSY:
            return jsonify(error="A frame thumbnail of this video is being made right now - it shows up here in a moment."), 409
        _BUSY.add(rel)
    slug = rel.split("/")[0]
    try:
        _d, w, h = TH.probe(os.path.join(TH.PROJ, *rel.split("/")))
        if h > w > 0:
            return jsonify(error="This is a vertical Short: the Shorts feed shows the video itself. Pick a cover frame in the YouTube app."), 400
        body = request.get_json(silent=True) or {}
        title, line = _text(body.get("title"), TITLE_MAX), _text(body.get("line"), LINE_MAX)
        try:
            pick = max(0, min(99, int(body.get("pick") or 0)))
        except (TypeError, ValueError):
            pick = 0
        r = TH.make_frame(rel, "auto", title or None, line, pick=pick)   # an empty title = the kit's
        TH.feed_quiet(slug)                         # the new frame among the niche winners (feed.jpg), when they are there
        return jsonify(file={"name": os.path.basename(r["path"]), "kb": r["bytes"] // 1024}, at=r["at"], pick=r["pick"], count=r["count"],
                       captions=r["keep"] < 1, title=r["title"], line=r["line"], files=TH.files(slug), feed=TH._url(slug, "feed.jpg"))
    except TH.ThumbError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:                          # noqa: BLE001 - shown in plain words, the details go to the console
        traceback.print_exc()
        return jsonify(error="The frame thumbnail could not be made. Ask Claude in the console: \"make my thumbnail from a frame of "
                             f"{slug}\". Details: {str(e)[:160]}"), 500
    finally:
        with _LOCK:
            _BUSY.discard(rel)


@bp.post("/api/thumbnail/reaper")
def reaper():
    rel = _video()
    if not rel:
        return _bad()
    key = "reaper:" + rel
    with _LOCK:
        if key in _BUSY:
            return jsonify(error="Your thumbnails are being made right now - they show up here in a moment."), 409
        _BUSY.add(key)
    slug = rel.split("/")[0]
    try:
        _d, w, h = TH.probe(os.path.join(TH.PROJ, *rel.split("/")))
        if h > w > 0:
            return jsonify(error="This is a vertical Short: the Shorts feed shows the video itself. Pick a cover frame in the YouTube app."), 400
        r = TM.make(slug, say=lambda *a, **k: None)
        return jsonify(reaper=TM.page_items(slug), checked=r.get("checked", True))
    except TM.MakeError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:                          # noqa: BLE001 - shown in plain words, the details go to the console
        traceback.print_exc()
        return jsonify(error="The thumbnails could not be made. Ask Claude in the console: \"make my thumbnails for "
                             f"{slug}\". Details: {str(e)[:160]}"), 500
    finally:
        with _LOCK:
            _BUSY.discard(key)


@bp.post("/api/thumbnail/reaper/use")
def reaper_use():
    rel = _video()
    if not rel:
        return _bad()
    slug = rel.split("/")[0]
    try:
        n = int((request.get_json(silent=True) or {}).get("n") or 0)
    except (TypeError, ValueError):
        n = 0
    try:
        p = TM.use(slug, n)
    except TM.MakeError as e:
        return jsonify(error=str(e)), 400
    return jsonify(file={"name": os.path.basename(p), "kb": os.path.getsize(p) // 1024}, files=TH.files(slug), feed=TH._url(slug, "feed.jpg"))
