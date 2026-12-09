# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Report a bug - the bug button in the studio's top bar (app/static/bugreport.js): the member's words, the area, which video, an
optional screenshot -> studio/bugreport.py -> Rona's PRIVATE bug inbox (his check-in service, never GitHub). Nothing is sent
before the member pressed Send: /preview saves the report on this PC and returns its full text (what Rona receives).
A fix Claude made to the tool's own files can go with it ("Also send the fix", with_fix): GET /api/bug/fix lists those files
(names + line counts, never the diff); /preview then carries the patch (its whole diff in the text) or answers 409
{error: "fix", why, where} - nothing saved - when it cannot go (a key-like line, too big, own commits, an unfinished update,
every change already sent: why "sent"); 500 {error: "read"} when the saved report cannot be read back (the page then never
sends: it asks before a fix goes and needs the fix's file list for that)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, glob, json, os, re, shutil, tempfile

from flask import Blueprint, jsonify, request

from studio import bugreport as B

bp = Blueprint("bugreport", __name__)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_RID = re.compile(r"\d{8}-\d{6}-[a-f0-9]{6}")


@bp.get("/api/bug/projects")
def projects():
    """the member's 20 newest videos (to say which one the bug is about), newest first"""
    rows = []
    for p in glob.glob(os.path.join(ROOT, "projects", "*", "job.json")):
        try:
            rows.append((os.path.getmtime(p), p))
        except OSError:
            pass
    out = []
    for _, p in sorted(rows, reverse=True)[:20]:
        slug = os.path.basename(os.path.dirname(p))
        try:
            j = json.load(open(p, encoding="utf-8"))
        except Exception:
            j = {}
        o = j.get("options") or {}
        out.append({"slug": slug, "title": str(o.get("title") or j.get("title") or slug)[:80], "status": j.get("status", "")})
    return jsonify(out)


@bp.get("/api/bug/fix")
def fix():
    """the tool's own files this PC changed that a fix could carry: {files: [{path, add, del, sent}], new_files} - names and
    line counts only (a GET: another web site cannot read the answer)"""
    return jsonify(B.fix_summary())


_FIX_WHY = ("none", "secret", "too_big", "own_commits", "merging", "no_git", "sent")


def _patch_summary(rid):
    """{files: [{path, add, del}], add, del} of a saved report's fix, None when it carries none - raises when it cannot be read"""
    p = (json.load(open(B._path(rid, "report.json"), encoding="utf-8")) or {}).get("patch")
    if not p:
        return None
    fs = [{"path": f["path"], "add": f["add"], "del": f["del"]} for f in p["files"]]
    return {"files": fs, "add": sum(f["add"] for f in fs), "del": sum(f["del"] for f in fs)}


@bp.post("/api/bug/preview")
def preview():
    b = request.get_json(silent=True) or {}
    what = str(b.get("what") or "").strip()
    if not what:
        return jsonify(error="what"), 400
    with_fix = bool(b.get("with_fix"))
    fix_files = None
    if with_fix:                                                    # the files the box lists: never a change already sent with a
        fs = B.fix_summary()["files"]                               # report - none left = 409 (never all files again: the same
        fix_files = [f["path"] for f in fs if not f["sent"]]        # fix twice from a stale window, a second tab, a direct POST)
        if not fix_files:
            return jsonify(error="fix", why="sent" if fs else "none", where=""), 409
    shot = None
    m = re.match(r"data:image/(png|jpe?g|webp|gif|bmp);base64,(.+)$", str(b.get("shot") or ""), re.S)
    if m:
        try:
            raw = base64.b64decode(m.group(2))
        except Exception:
            raw = b""
        if len(raw) > 15_000_000:
            return jsonify(error="shot_big"), 400
        if raw:
            fd, shot = tempfile.mkstemp(suffix="." + m.group(1).replace("jpeg", "jpg"))
            os.write(fd, raw)
            os.close(fd)
    slug = str(b.get("project") or "")
    if slug and (not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,120}", slug) or not os.path.isdir(os.path.join(ROOT, "projects", slug))):
        slug = ""                                                   # one of the member's own project folders, nothing else
    try:
        rid, text = B.new(what, str(b.get("area") or "misc"), str(b.get("expected") or ""), "", slug or None, "", shot, "",
                          bool(b.get("details", True)), "page", with_fix=with_fix, fix_files=fix_files)
    except B.FixRefused as e:                                       # nothing saved: the page says why, the box is unticked
        return jsonify(error="fix", why=e.code if e.code in _FIX_WHY else "none", where=str(e.where or "")), 409
    finally:
        if shot:
            try:
                os.remove(shot)
            except OSError:
                pass
    B.drop_drafts()
    try:
        fx = _patch_summary(rid)
    except Exception:                                               # never a report the page could send without its fix's files
        fx = False
    if fx is False or (with_fix and not fx):
        shutil.rmtree(B._path(rid), ignore_errors=True)             # (a draft nothing can send: gone, never left for a later Send)
        return jsonify(error="read"), 500
    return jsonify(id=rid, text=text, shot=os.path.exists(B._path(rid, "shot.jpg")), fix=fx)


@bp.post("/api/bug/send")
def send():
    rid = str((request.get_json(silent=True) or {}).get("id") or "")
    if not _RID.fullmatch(rid):
        return jsonify(error="id"), 400
    res, why = B.send(rid)
    return jsonify(result=res, why=why)


@bp.get("/api/bug/mine")
def mine():
    return jsonify(B.mine(refresh=True))
