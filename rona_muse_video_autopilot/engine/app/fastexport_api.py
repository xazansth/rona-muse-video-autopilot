# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos -> a request whose edit is ready (plan + footage + line check, not rendered yet) -> "Fast export to Premiere Pro (skip the
render)" / "Fast export to CapCut" (studio/fastexport.py): the graphics are rendered on their own, the member exports the video in
Premiere / CapCut.

  GET  /api/fastexport?slug=           ready? (and why not), the time estimate, the export's state
                                        -> {ready, why[], estimate{fast_min, normal_min, ...}, state: none | building | ready | error, editor:
                                            premiere | capcut, pct, detail, mb (Premiere), name (the CapCut project), plain[], stale}
  POST /api/fastexport        {slug, editor}   start it (a background process: python -m studio.fastexport <slug> [--capcut])
  GET  /api/fastexport/zip?slug=       the Premiere zip (<title> - Premiere Pro (fast).zip), streamed from the export folder
  POST /api/fastexport/show   {slug}   open the export folder on this computer (CapCut: the project's kit folder)
The state lives in projects/<slug>/out/fast/state.json (the process writes it), so a page reload or a restarted studio still sees it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, subprocess, sys, threading, time
from urllib.parse import quote

from flask import Blueprint, Response, jsonify, request

from studio import fastexport as FE
from studio import premiere as PR

bp = Blueprint("fastexport", __name__)
_EST, _LOCK = {}, threading.Lock()                  # slug -> (time, readiness answer): the check reads the plan, keep it ~20 s


def _slug():
    s = (request.values.get("slug") or (request.get_json(silent=True) or {}).get("slug") or "").strip()
    if not re.fullmatch(r"[\w.-]{1,120}", s) or s.startswith(".") or not os.path.isdir(os.path.join(FE.PROJ, s)):
        return None
    return s


def _bad():
    return jsonify(state="error", error="That request is not in your projects folder any more - refresh the page."), 400


def _ready(slug, fresh=False):
    with _LOCK:
        hit = _EST.get(slug)
    if hit and not fresh and time.time() - hit[0] < 20:
        return hit[1]
    try:
        ok, why, facts = FE.readiness(slug)
    except Exception as e:                           # noqa: BLE001 - never break the page
        ok, why, facts = False, [f"could not check the edit ({str(e)[:100]})"], {}
    ans = {"ready": ok, "why": why, "estimate": facts.get("estimate"), "sfx": facts.get("sfx", True)}
    with _LOCK:
        _EST[slug] = (time.time(), ans)
    return ans


@bp.get("/api/fastexport")
def status():
    slug = _slug()
    if not slug:
        return _bad()
    st = FE.state(slug)
    out = dict(_ready(slug), **st)
    return jsonify(out)


@bp.post("/api/fastexport")
def start():
    slug = _slug()
    if not slug:
        return _bad()
    editor = "capcut" if (request.get_json(silent=True) or {}).get("editor") == "capcut" else "premiere"
    st = FE.state(slug)
    if st.get("state") == "building":
        return jsonify(st)
    r = _ready(slug, fresh=True)
    if not r["ready"]:
        return jsonify(state="error", error="Fast export is not possible yet: " + "; ".join(r["why"]))
    os.makedirs(os.path.join(FE.PROJ, slug, "out", "fast"), exist_ok=True)
    log = open(os.path.join(FE.PROJ, slug, "out", "fast", "fast.log"), "w", encoding="utf-8")
    kw = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {"start_new_session": True}
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.pop("_RONA_LICENSE_OK", None)                   # the export checks the licence itself (never "OK" from the studio's start)
    p = subprocess.Popen([sys.executable, "-u", "-m", "studio.fastexport", slug] + (["--capcut"] if editor == "capcut" else []), cwd=FE.ROOT,
                         stdout=log, stderr=subprocess.STDOUT, env=env, **kw)
    FE.set_state(slug, state="building", pct=1, detail="starting", pid=p.pid, error=None, editor=editor)
    return jsonify(FE.state(slug))


@bp.get("/api/fastexport/zip")
def download():
    slug = _slug()
    if not slug:
        return _bad()
    if not FE._ready_premiere(slug):                 # a Fast export to CapCut has no zip: its project is in CapCut
        return jsonify(state="none", error="Make the fast export first (the button builds it)."), 404
    m = FE._j(os.path.join(FE.folder(slug), "manifest.json")) or {}
    title = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", m.get("title") or slug)).strip()[:70] or slug
    name = f"{title} - Premiere Pro (fast).zip"
    ascii_name = re.sub(r"[^A-Za-z0-9 ._()-]+", "", name).strip() or "Premiere Pro project.zip"
    return Response(PR.stream_zip(FE.folder(slug)), mimetype="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}",
                             "Cache-Control": "no-store"})


@bp.post("/api/fastexport/show")
def show():
    slug = _slug()
    st = FE.state(slug) if slug else {}
    if st.get("state") != "ready":
        return jsonify(ok=False, error="Make the fast export first."), 404
    f = st.get("folder") or FE.folder(slug)           # Premiere: the export folder; CapCut: the project's kit
    try:
        if os.name == "nt":
            os.startfile(f)                          # noqa: S606 - this PC's own folder, opened for the member
        elif sys.platform == "darwin":
            subprocess.Popen(["open", f])
        else:
            subprocess.Popen(["xdg-open", f])
    except OSError as e:
        return jsonify(ok=False, error=f"Could not open the folder: {e}", folder=f)
    return jsonify(ok=True, folder=f)
