# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos -> "Open in CapCut" (studio/capcut.py): the click makes a real CapCut desktop project of the video on this computer in the
background (the page follows it), then the member opens CapCut -> Projects. CapCut desktop runs on Windows and Mac only: anywhere else
the button answers in plain words. A second click on a video that is already in CapCut shows that project (again=true makes a copy).

  POST /api/capcut         {video, again?}  start (or say it is already in CapCut) -> {state: building | ready | error, pct, detail, name,
                                            existing, plain, code, error}
  GET  /api/capcut?video=                   how far it is                          -> same
  POST /api/capcut/show    {video}          open the project's kit folder (the clips CapCut reads) in Explorer / Finder
video = the path My videos plays (relative to projects/, e.g. <slug>/out/short_sd.mp4)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, subprocess, sys, threading, time, traceback

from flask import Blueprint, jsonify, request

from app.premiere_api import _bad, _video          # the same checks: only projects/<slug>/out/<video>.mp4, never a reference / source
from app.premiere_api import creator_block         # [gta6] a CapCut project made before an opt-out is never "ready" (2026-11-12 verify)
from studio import capcut as CC
from studio import premiere as PR

bp = Blueprint("capcut", __name__)
_STATE, _LOCK = {}, threading.Lock()                # video -> {"state": "building" | "error", "pct", "detail", "error", "code"}


def _ready(m, existing=False):
    return {"state": "ready", "pct": 100, "name": m.get("name"), "existing": bool(existing), "plain": m.get("plain", []),
            "template": m.get("template"), "engine": m.get("engine")}


def _status(rel):
    with _LOCK:
        st = dict(_STATE.get(rel) or {})
    if st.get("state") == "building":
        return st
    m = CC.latest(rel)
    if m:
        cw = creator_block(rel)                      # (its clips were taken out after it was made: a new render + a new project first)
        if cw:
            return {"state": "error", "error": f"The CapCut project could not be made: {cw}"}
        return _ready(m, existing=st.get("existing", True))
    return st if st.get("state") == "error" else {"state": "none"}


def _error(e):
    return {"state": "error", "code": getattr(e, "code", None), "error": f"The CapCut project could not be made: {e}"}


def _build(rel, again):
    def prog(p, words):
        with _LOCK:
            _STATE[rel].update(pct=int(p), detail=words)
    try:
        m = CC.export(rel, again=again, progress=prog, quiet=True)
        with _LOCK:
            _STATE[rel] = {"state": "done", "existing": bool(m.get("existing"))}
    except PR.ExportError as e:                      # CapCutError included: its words are for the member
        with _LOCK:
            _STATE[rel] = _error(e)
    except Exception as e:                           # noqa: BLE001 - shown in plain words, the details go to the console
        traceback.print_exc()
        with _LOCK:
            _STATE[rel] = {"state": "error", "error": "The CapCut project could not be made. Ask Claude in the console: "
                                                      f"\"open my video in CapCut {rel}\" (it shows what went wrong). Details: {str(e)[:160]}"}


@bp.get("/api/capcut")
def status():
    rel = _video()
    return jsonify(_status(rel)) if rel else _bad()


@bp.post("/api/capcut")
def start():
    rel = _video()
    if not rel:
        return _bad()
    again = bool((request.get_json(silent=True) or {}).get("again") or request.values.get("again") in ("1", "true"))
    st = _status(rel)
    if st["state"] == "building" or (st["state"] == "ready" and not again):
        return jsonify(dict(st, existing=True) if st["state"] == "ready" else st)
    try:                                             # the quick checks answer at once: CapCut there, closed, a template to copy
        root = CC.drafts_root()
        CC._need_capcut(root)
        CC.pick_template(root)
    except CC.CapCutError as e:
        with _LOCK:
            _STATE[rel] = _error(e)
        return jsonify(_STATE[rel])
    with _LOCK:
        _STATE[rel] = {"state": "building", "pct": 1, "detail": "starting", "t": time.time()}
    threading.Thread(target=_build, args=(rel, again), daemon=True, name="capcut-export").start()
    return jsonify(_STATE[rel])


@bp.post("/api/capcut/show")
def show():
    rel = _video()
    m = CC.latest(rel) if rel and not creator_block(rel) else None
    if not m:
        return jsonify(ok=False, error="Make the CapCut project first."), 404
    folder = m["kit"]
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
