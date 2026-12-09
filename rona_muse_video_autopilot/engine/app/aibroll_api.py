# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos -> a long-form request with "AI images in some B-roll (beta)" on -> the AI images panel (studio/aibroll.py): each picked
shot with its line, its Arena prompt + Copy + Open Arena, a drop zone, "Skip - keep real footage"; a "drop all" zone (files matched by
their number 01_, 02_ ... or by order). The member logs in to Arena and agrees to its terms there - the studio never does.

  GET  /api/aibroll?slug=<slug>                 -> studio.aibroll.status + each picture's url
  POST /api/aibroll/pick    {slug}              -> picks the shots now (the plan exists, nothing picked yet)
  POST /api/aibroll/upload  form: slug, shot?, file (one or more)  -> {results: [{name, shot, n, fit, axis, error}], info}
                                                   no shot = drop all (matched by number / shotNN, else in order to the shots still
                                                   waiting - only when no shot that takes no AI picture now or is skipped comes
                                                   before one: then each picture without a number is answered, and a skipped shot's
                                                   number is never passed on - studio.aibroll.match_drop); JPG / PNG / WEBP, 25 MB each
  POST /api/aibroll/skip    {slug, shot, undo?} -> "Skip - keep real footage" (undo = wait for a picture again; a held picture:
                                                   400 - it is kept, only clear deletes it)
  POST /api/aibroll/clear   {slug, shot}        -> the picture removed, the real footage back
This PC only (server.py's before_request refuses other hosts and other web sites)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import traceback
from urllib.parse import quote

from flask import Blueprint, jsonify, request

from studio import aibroll as AB

bp = Blueprint("aibroll", __name__)
MAX_FILES = 60


def _slug():
    s = (request.values.get("slug") or (request.get_json(silent=True) or {}).get("slug") or "").strip()
    try:
        AB.pdir(s)
    except AB.AiError:
        return None
    return s


def _bad():
    return jsonify(error="That video is not in your projects folder any more - refresh the page."), 400


def info(slug):
    s = AB.status(slug)
    for r in s["picked"]:
        r["url"] = f"/media/{quote(slug)}/{quote(r['file'])}?v={r['mtime']}" if r.get("file") else None
    return s


@bp.get("/api/aibroll")
def get():
    slug = _slug()
    if not slug:
        return _bad()
    return jsonify(info(slug))


@bp.post("/api/aibroll/pick")
def pick():
    slug = _slug()
    if not slug:
        return _bad()
    try:
        AB.pick(slug)
    except AB.AiError as e:
        return jsonify(error=str(e)), 400
    return jsonify(info(slug))


@bp.post("/api/aibroll/upload")
def upload():
    if (request.content_length or 0) > MAX_FILES * (AB.MAX_UPLOAD + 64 * 1024):
        return jsonify(error="Too many pictures at once - drop them in smaller groups."), 413
    slug = _slug()
    if not slug:
        return _bad()
    files = [f for f in request.files.getlist("file") if f and f.filename][:MAX_FILES]
    if not files:
        return jsonify(error="Drop the pictures you downloaded from Arena (JPG, PNG or WEBP)."), 400
    shot = (request.form.get("shot") or "").strip()
    why = {}
    if shot:
        plan = {files[0].filename: shot}
    else:                                              # drop all: by number (01_...), else in order to the shots still waiting -
        plan, why = AB.match_drop([f.filename for f in files], AB.status(slug)["picked"])   # never past a shot that takes no AI
    out = []                                           # picture now or is skipped (2026-11-23 review: match_drop)
    for f in files:
        sid = plan.get(f.filename)
        if not sid:
            out.append({"name": f.filename, "error": why.get(f.filename) or "no shot left for this picture"})
            continue
        data = f.read(AB.MAX_UPLOAD + 1)
        try:
            r = AB.add(slug, sid, data, filename=f.filename)
            out.append({"name": f.filename, "shot": r["id"], "n": r["n"], "fit": r["fit"], "axis": r["axis"]})
        except AB.AiError as e:
            out.append({"name": f.filename, "shot": sid, "error": str(e)})
        except Exception as e:                         # noqa: BLE001 - said in plain words, the details go to the console
            traceback.print_exc()
            out.append({"name": f.filename, "shot": sid, "error": f"That picture could not be used. Details: {str(e)[:160]}"})
    return jsonify(results=out, info=info(slug))


@bp.post("/api/aibroll/skip")
def skip():
    slug = _slug()
    if not slug:
        return _bad()
    d = request.get_json(silent=True) or {}
    sid = str(d.get("shot") or "").strip()
    if not sid:
        return jsonify(error="Which shot?"), 400
    if d.get("undo"):
        AB.unskip(slug, sid)
    else:
        try:
            AB.clear(slug, sid, skip=True)
        except AB.AiError as e:                        # (2026-11-22 review F4) a held picture is never deleted by a skip
            return jsonify(error=str(e)), 400
    return jsonify(info(slug))


@bp.post("/api/aibroll/clear")
def clear():
    slug = _slug()
    if not slug:
        return _bad()
    sid = str((request.get_json(silent=True) or {}).get("shot") or "").strip()
    if not sid:
        return jsonify(error="Which shot?"), 400
    AB.clear(slug, sid)
    return jsonify(info(slug))
