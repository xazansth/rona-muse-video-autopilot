# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Thumbnail Studio's page + API (2026-12-08). app/thumbapp.py holds the files and the checks, app/thumbrender.py the renderer.

  GET  /thumbapp                           the page (its own window: python -m app.thumbapp open [<slug>])
  GET  /thumbapp/font/<file>               a font of library/fonts (a safe name only) - the page's @font-face, so the canvas shows the
                                           renderer's own fonts
  POST /api/thumbapp/open                  {"project": optional} -> {"window": true | false} (as the Niche window's)
  GET  /api/thumbapp/fonts                 -> {"fonts": [file names]}
  GET  /api/thumbapp/projects              -> {"videos": [...], "solos": [...]}
  POST /api/thumbapp/projects              {"video": slug} | {"name": "my idea"} -> {"id"}: the project's folder + its first version
  GET  /api/thumbapp/<pid>                 -> {versions, current, project, requests, stamp, pictures, assets: {file: {w,h}}} (pid = a
                                           video's slug, or ~name = a standalone project)
  PUT  /api/thumbapp/<pid>/v/<vid>         {"project", "base_stamp"} (checked and cleaned) -> {"project", "stamp", "pstamp"}; a project
                                           changed since base_stamp (Claude's CLI) = 409 {"error": "changed"}, nothing written
  POST /api/thumbapp/<pid>/versions        {"from": vid, "name"} duplicates | {"new": project, "name"} adds a version of those layers | {"current": vid} switches | {"rename": vid, "name"}
  DELETE /api/thumbapp/<pid>/v/<vid>
  GET  /api/thumbapp/<pid>/stamp           -> {"stamp", "open"}: the page asks every few seconds (Claude's edits show up)
  POST /api/thumbapp/<pid>/upload          the picture's bytes as the body (PNG / JPEG / WebP by its magic bytes, at most 15 MB)
  POST /api/thumbapp/<pid>/import          {"src": a pictures() id} -> the video's own picture copied into assets/
  GET  /api/thumbapp/<pid>/asset/<file>    a picture of assets/
  POST /api/thumbapp/<pid>/requests        {"text", "layer"} -> the Ask Claude box's request (requests.json)
  POST /api/thumbapp/<pid>/export          {"version"} -> {"url", "path", "kb", "w", "h", "where"}
Errors are codes ({"error": "big"}) - the page words them with t(). Every POST / PUT / DELETE comes from the studio page only (an
Origin other than this PC is refused, X-Studio: 1 is required) and every path is built from names this file checked."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, traceback

from flask import Blueprint, Response, abort, jsonify, redirect, request, send_from_directory

from app import thumbapp as T
from app import thumbrender as R

bp = Blueprint("thumbapp", __name__)
HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
NO_STORE = {"Cache-Control": "no-store"}


@bp.before_request
def _off():
    """OFF for members since 2026-12-08 (Rona: it comes back once it is improved with real assets) (app.thumbapp.enabled): the page goes back to
    HOME, the API answers 404 {"error": "off"}"""
    if T.enabled():
        return None
    if request.path.startswith("/api/"):
        return jsonify(error="off"), 404, NO_STORE
    return redirect("/", code=302)
MAX_JSON = 2 * 1024 * 1024
WAIT_PAGE = ('<!doctype html><html><head><meta charset="utf-8"><script src="/static/i18n.js"></script>'
             '<meta http-equiv="refresh" content="20"><title>Rona Studio</title></head><body style="background:#07080c;color:#8f99ad;'
             'font:15px system-ui;display:grid;place-items:center;min-height:100vh;margin:0"><span data-i18n="common.loading">Loading&#8230;</span></body></html>')


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _json(limit=MAX_JSON):
    if (request.content_length or 0) > limit:
        raise T.Bad("big")
    raw = request.get_data(cache=False)[:limit + 1]
    if len(raw) > limit:
        raise T.Bad("big")
    try:
        d = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        raise T.Bad("bad")
    if not isinstance(d, dict):
        raise T.Bad("bad")
    return d


def _api(fn, post=False):
    if post:
        _from_page()
    try:
        out = fn()
    except T.Bad as e:
        body = {"error": e.code}
        if e.code == "glyphs":
            body["chars"] = (e.chars or "")[:20]
        return jsonify(body), ({"changed": 409, "busy": 423}.get(e.code) or (404 if e.code in ("novideo", "noproject", "version", "name", "request") else 400)), NO_STORE
    except Exception:                                           # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
        return jsonify(error="server"), 500, NO_STORE
    resp = jsonify(out)
    resp.headers.update(NO_STORE)
    return resp


@bp.get("/thumbapp")
def page():
    if os.path.isfile(os.path.join(STATIC, "thumbapp.html")):
        return send_from_directory(STATIC, "thumbapp.html")
    return Response(WAIT_PAGE, mimetype="text/html")


@bp.get("/thumbapp/font/<name>")
def font(name):
    p = R.font_path(name) if name in R.font_names() else None
    if not p:
        abort(404)
    resp = send_from_directory(R.FONTS, os.path.basename(p), conditional=True)
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@bp.post("/api/thumbapp/open")
def open_app():
    """the tab / Claude's open: the window of its own on THIS PC. {"window": false} = none started: the page opens /thumbapp itself"""
    _from_page()
    try:
        d = _json(4096)
    except T.Bad:
        return jsonify(error="bad"), 400
    pid = d.get("project")
    if pid is not None and not T.valid_pid(pid):
        return jsonify(error="project"), 400
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(window=False)
    from urllib.parse import urlsplit
    try:
        port = urlsplit("//" + (request.host or "")).port or 8765
    except ValueError:
        port = 8765
    return jsonify(window=bool(T.window_here(pid, port)))


@bp.get("/api/thumbapp/fonts")
def fonts():
    return jsonify(fonts=R.font_names())


@bp.get("/api/thumbapp/projects")
def projects():
    return _api(T.projects)


@bp.post("/api/thumbapp/projects")
def projects_new():
    def go():
        d = _json(4096)
        if d.get("video"):
            pid = str(d["video"])
        else:
            name = re.sub(r"[^\w-]+", "-", str(d.get("name") or "").strip(), flags=re.A).strip("-")[:50] or "thumbnail"
            pid, n = "~" + name, 2
            while os.path.isdir(os.path.join(T.SOLO, pid[1:])) and not d.get("reuse"):
                pid = f"~{name}-{n}"
                n += 1
        T.ensure(pid)
        return {"id": pid}
    return _api(go, True)


def _state(pid):
    st, ps = T.stamp(pid), T.pstamp(pid)       # (read BEFORE the layers: a CLI write in between then shows up as a 409, never as a silent overwrite)
    ix = T.index(pid)
    proj, vid = T.load(pid, ix["current"])
    a, sizes = T.assets_dir(pid), {}
    if os.path.isdir(a):
        from PIL import Image
        for f in sorted(os.listdir(a))[:T.MAX_ASSETS]:
            if T._ASSET.fullmatch(f) and not f.endswith(".tmp"):
                try:
                    with Image.open(os.path.join(a, f)) as im:
                        sizes[f] = {"w": im.width, "h": im.height}
                except Exception:                               # noqa: BLE001
                    pass
    return {"id": pid, "versions": ix["versions"], "current": vid, "project": proj, "requests": T.requests_of(pid),
            "stamp": st, "pstamp": ps, "pictures": T.pictures(pid), "assets": sizes,
            "exported": os.path.isfile(T.export_path(pid, vid))}


@bp.get("/api/thumbapp/<pid>")
def state(pid):
    def go():
        T.ensure(pid)
        return _state(pid)
    return _api(go)


@bp.get("/api/thumbapp/<pid>/stamp")
def stamp(pid):
    return _api(lambda: {"stamp": T.stamp(pid), "open": sum(1 for q in T.requests_of(pid) if not q.get("done"))})


@bp.get("/api/thumbapp/<pid>/v/<vid>")
def version_get(pid, vid):
    def go():
        proj, vid2 = T.load(pid, vid)
        return {"project": proj, "version": vid2}
    return _api(go)


@bp.put("/api/thumbapp/<pid>/v/<vid>")
def version_put(pid, vid):
    def go():
        if not T._VID.fullmatch(vid):
            raise T.Bad("version")
        d = _json()
        c = T.save(pid, d.get("project"), vid, base=d.get("base_stamp"))     # base_stamp: a changed project = 409 {"error": "changed"}
        return {"project": c, "stamp": T.stamp(pid), "pstamp": T.pstamp(pid)}
    return _api(go, True)


@bp.delete("/api/thumbapp/<pid>/v/<vid>")
def version_del(pid, vid):
    def go():
        T.delete_version(pid, vid)
        return _state(pid)
    return _api(go, True)


@bp.post("/api/thumbapp/<pid>/versions")
def versions(pid):
    def go():
        d = _json()
        if "new" in d:                                          # the page's unsaved edits after a conflict: kept as a NEW version
            T.add_version(pid, d.get("new"), str(d.get("name") or ""))
        elif "from" in d:
            T.dup_version(pid, d.get("from") if T._VID.fullmatch(str(d.get("from"))) else None, str(d.get("name") or ""))
        elif "current" in d:
            T.set_current(pid, str(d["current"]))
        elif "rename" in d:
            T.rename_version(pid, str(d["rename"]), str(d.get("name") or ""))
        else:
            raise T.Bad("bad")
        return _state(pid)
    return _api(go, True)


@bp.post("/api/thumbapp/<pid>/upload")
def upload(pid):
    def go():
        n = request.content_length
        if n is not None and n > T.MAX_UPLOAD:
            raise T.Bad("big")
        data = request.stream.read(T.MAX_UPLOAD + 1)
        return T.save_asset(pid, data)
    return _api(go, True)


@bp.post("/api/thumbapp/<pid>/import")
def import_(pid):
    return _api(lambda: T.import_picture(pid, _json(4096).get("src")), True)


@bp.get("/api/thumbapp/<pid>/asset/<name>")
def asset(pid, name):
    try:
        p = T.asset_path(pid, name)
    except T.Bad:
        abort(404)
    return send_from_directory(os.path.dirname(p), os.path.basename(p), conditional=True)


@bp.post("/api/thumbapp/<pid>/requests")
def req_new(pid):
    def go():
        d = _json(8192)
        q = T.add_request(pid, str(d.get("text") or ""), d.get("layer"))
        return {"request": q, "requests": T.requests_of(pid), "stamp": T.stamp(pid)}
    return _api(go, True)


@bp.post("/api/thumbapp/<pid>/export")
def export(pid):
    def go():
        d = _json(4096)
        vid = d.get("version")
        if vid is not None and not T._VID.fullmatch(str(vid)):
            raise T.Bad("version")
        res = T.export_version(pid, vid)
        from urllib.parse import quote
        rel = os.path.relpath(res["path"], T.PROJ).replace(os.sep, "/")
        # (a video's file is under projects/<slug>/out/thumbnail: /media shows it; a standalone one is shown through its own route)
        url = f"/media/{quote(rel)}" if not pid.startswith("~") else f"/api/thumbapp/{quote(pid)}/exported/{res['version']}"
        return {"url": f"{url}?v={int(os.path.getmtime(res['path']))}", "path": res["path"], "kb": res["bytes"] // 1024,
                "w": res["w"], "h": res["h"], "version": res["version"], "video": not pid.startswith("~")}
    return _api(go, True)


@bp.get("/api/thumbapp/<pid>/exported/<vid>")
def exported(pid, vid):
    try:
        T.root(pid)                                             # (the project's name is checked before any path is built)
        if not T._VID.fullmatch(vid):
            raise T.Bad("version")
        p = T.export_path(pid, vid)
        if not os.path.isfile(p):
            raise T.Bad("name")
    except T.Bad:
        abort(404)
    return send_from_directory(os.path.dirname(p), os.path.basename(p), mimetype="image/jpeg")
