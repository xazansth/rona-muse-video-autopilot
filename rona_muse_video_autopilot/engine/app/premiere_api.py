# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos -> "Download for Premiere Pro" (studio/premiere.py): the first click builds the Premiere project in the background, the page
follows it, then the zip downloads (streamed from the export folder - no second copy on disk).

  POST /api/premiere        {video}  start building (or say it is ready)      -> {state: building | ready | error, pct, detail, error}
  GET  /api/premiere?video=          how far it is                             -> same
  GET  /api/premiere/zip?video=      the zip  (<title> - Premiere Pro.zip)
  POST /api/premiere/show   {video}  open the export folder on this computer (Explorer / Finder)
video = the path My videos plays (relative to projects/, e.g. <slug>/out/short_sd.mp4)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, subprocess, sys, threading, time, traceback
from urllib.parse import quote

from flask import Blueprint, Response, jsonify, request

from studio import premiere as PR

bp = Blueprint("premiere", __name__)
_STATE, _LOCK = {}, threading.Lock()                # video -> {"state": "building" | "error", "pct", "detail", "error"}


def _video():
    v = (request.values.get("video") or (request.get_json(silent=True) or {}).get("video") or "").strip()
    try:
        rel = PR._rel_video(v)
    except (PR.ExportError, ValueError):            # outside projects/, another drive, a network share
        return None
    p = os.path.abspath(os.path.join(PR.PROJ, *rel.split("/")))
    if not p.startswith(os.path.abspath(PR.PROJ) + os.sep) or not os.path.isfile(p):
        return None
    parts = rel.split("/")                          # only a finished video: projects/<slug>/out/<video>.mp4 (never a reference / source)
    if len(parts) != 3 or parts[1] != "out" or PR.blocked(p):
        return None
    return rel


def _bad():
    return jsonify(state="error", error="That video is not in your projects folder any more - refresh the page."), 400


def creator_block(rel):
    """[gta6] an export made before the member took other creators' clips out of the video (or of a video that still holds one it
    may not use) is never offered as ready, downloaded or opened: studio.premiere._creator_guard on the video it was made from ->
    its plain reason, else None. The manifest still matches the unchanged render, so without this the page kept handing out the
    old export with the clip (2026-11-12 verify). The CapCut routes use it too"""
    try:
        PR._creator_guard(rel.split("/")[0], os.path.join(PR.PROJ, *rel.split("/")))
    except PR.ExportError as e:
        return str(e)
    except Exception:                                # noqa: BLE001 - never a stop for any other reason
        return None
    return None


def _status(rel):
    with _LOCK:
        st = dict(_STATE.get(rel) or {})
    if st.get("state") == "building":
        return st
    m = PR.status_of(rel)
    if m:
        cw = creator_block(rel)                      # (an opt-out after the export wins: the old one is never handed out)
        if cw:
            return {"state": "error", "error": f"The Premiere project could not be made: {cw}"}
        return {"state": "ready", "pct": 100, "mb": round(m.get("bytes", 0) / 2**20), "engine": m.get("engine"), "notes": m.get("notes", []),
                "plain": m.get("plain", [])}
    return st if st.get("state") == "error" else {"state": "none"}


def _build(rel):
    def prog(p, words):
        with _LOCK:
            _STATE[rel].update(pct=int(p), detail=words)
    try:
        PR.export(rel, progress=prog, quiet=True)
        with _LOCK:
            _STATE.pop(rel, None)
    except PR.ExportError as e:
        with _LOCK:
            _STATE[rel] = {"state": "error", "error": f"The Premiere project could not be made: {e}"}
    except Exception as e:                           # noqa: BLE001 - shown in plain words, the details go to the console
        traceback.print_exc()
        with _LOCK:
            _STATE[rel] = {"state": "error", "error": "The Premiere project could not be made. Ask Claude in the console: "
                                                      f"\"open my video in Premiere {rel}\" (it shows what went wrong). Details: {str(e)[:160]}"}


@bp.get("/api/premiere")
def status():
    rel = _video()
    return jsonify(_status(rel)) if rel else _bad()


@bp.post("/api/premiere")
def start():
    rel = _video()
    if not rel:
        return _bad()
    st = _status(rel)
    if st["state"] in ("building", "ready"):
        return jsonify(st)
    with _LOCK:
        _STATE[rel] = {"state": "building", "pct": 1, "detail": "starting", "t": time.time()}
    threading.Thread(target=_build, args=(rel,), daemon=True, name="premiere-export").start()
    return jsonify(_STATE[rel])


@bp.get("/api/premiere/zip")
def download():
    rel = _video()
    if not rel:
        return _bad()
    if not PR.status_of(rel) or creator_block(rel):  # (an export made before an opt-out is not ready: never streamed)
        return jsonify(state="none", error="Make the Premiere project first (the button builds it)."), 404
    job = PR.Job(rel)
    folder = PR._folder(job)
    title = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", job.title)).strip()[:70] or job.slug
    name = f"{title} - Premiere Pro.zip"
    ascii_name = re.sub(r"[^A-Za-z0-9 ._()-]+", "", name).strip() or "Premiere Pro project.zip"
    return Response(PR.stream_zip(folder), mimetype="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}",
                             "Cache-Control": "no-store"})


@bp.post("/api/premiere/show")
def show():
    rel = _video()
    if not rel or not PR.status_of(rel) or creator_block(rel):
        return jsonify(ok=False, error="Make the Premiere project first."), 404
    folder = PR._folder(PR.Job(rel))
    try:
        if os.name == "nt":
            os.startfile(folder)                     # noqa: S606 - this PC's own folder, opened for the member
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
    except OSError as e:
        return jsonify(ok=False, error=f"Could not open the folder: {e}", folder=folder)
    return jsonify(ok=True, folder=folder)
