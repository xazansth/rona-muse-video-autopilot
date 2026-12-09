# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Editor window: its page + API (2026-11-30). app/editor.py does the work, app/static/editor.html + editor.js draw it.

  GET  /editor                               the page - its own window, no tab bar of the main studio (python -m app.editor open)
  GET  /api/editor/projects                  -> {"projects": [{slug, title, style, style_name, status, created, pct, approved, notes,
                                                 auto}]} - the member's b-roll requests of this PC, newest first
  GET  /api/editor/<slug>/timeline[?sig=S]   -> the timeline (app.editor.timeline: shots with start / dur / words / kind / source /
                                                 graphics / notes, voice, sound, progress, notes, approved_at, phase, step, say, sig)
                                                 | {"same": true, "sig": S} when nothing changed since the answer that carried S
  GET  /api/editor/<slug>/thumb/<shot id>    a shot's thumbnail (a cached jpg, made on first request)
  GET  /api/editor/<slug>/clip/<shot id>     a shot's own media file (the preview plays / shows it)
  GET  /api/editor/<slug>/wave               the voice-over's waveform (a cached png, made on first request)
  GET  /api/editor/<slug>/video              the finished video of a request that is done
  POST /api/editor/<slug>/note               JSON {"shot": id | null, "text": "<= 600 chars", "chips": [codes]} -> {"note",
                                                 "took_back": an approval the note took back, "notes"} | 400 / 404 / 409 {"error"}
  POST /api/editor/<slug>/note/delete        JSON {"id": "n3"} -> {"notes"} | 404 {"error": "note"}
  POST /api/editor/<slug>/approve            JSON {"on": true | false} -> {"approved_at": epoch | null} | 409 {"error": "not_ready",
                                                 "why": empty | notes | no_plan | rendering | done | auto | elsewhere}
  POST /api/editor/open                      JSON {"slug": optional} -> {"window": true | false}: the Editor in a window of its own
                                                 on this PC (the tab bar's Editor tab; false = the page opens a tab itself);
                                                 {"window": true, "already": true} = one is open already: no second one (the page says so)
  GET  /api/editor/show                      -> {"seq", "slug", "age"}: the video an open Editor window should show (it looks every
                                                 few seconds - app.editor.show / shown)
  POST /api/editor/show                      JSON {"slug": s} -> {"seq"}: python -m app.editor open <slug> while a window is open (a
                                                 script on this PC, no page header; OPEN)
  GET  /api/editor/shortcut                  {"can", "on"}: the Editor's desktop icon (app/shortcut.py)
  POST /api/editor/shortcut                  JSON {"on": true | false} -> {"on"} | 409 {"error": no_desktop | os | failed}
  GET  /api/editor/autostart                 {"can", "on"}: the Editor + the Niche window open by themselves when Claude starts
                                                 (app/autostart.py - the member's setting, ON by default)
  POST /api/editor/autostart                 JSON {"on": true | false} -> {"on"} | 409 {"error": "failed"}
Errors are codes - the page words them with t(). The 3 POSTs are OPEN in app/server.py (the member's own notes and their approval:
never new work - the 48-hour update rule leaves them alone) and come from the studio page only: an Origin other than this PC is
refused and the X-Studio header is required (app/smartlib_api.py's rule), a body is at most 4 KB of JSON. Every file answer is a
picture / a video that app.editor found INSIDE projects/<slug>/ from the plan's own shot ids - a request never names a path."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os

from flask import Blueprint, abort, jsonify, request, send_from_directory

from app import editor as E, fileserve as FS

bp = Blueprint("editor", __name__)
HERE = os.path.dirname(os.path.abspath(__file__))
MAX_BODY = 4096
TYPES = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mkv": "video/x-matroska",
         ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
         ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac", ".flac": "audio/flac",
         ".ogg": "audio/ogg", ".opus": "audio/ogg"}     # (the voice-over: app/editor.py AUDIO_EXT)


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


def _bad(e):
    return jsonify(error=e.code, **({"why": e.why} if e.why else {})), e.status


def _file(path, age):
    """a picture / a video of the project, by its type (never guessed from its bytes); a link carries its file's version (?v=), so
    the browser may keep it; Range and If-None-Match are answered (a video seeks). Opened shared (app/fileserve.py, 2026-12-01):
    a paused clip in the window never blocks the footage step's rename / delete of that file (WinError 32 stopped a whole fetch)"""
    return FS.send_file(path, mimetype=TYPES[os.path.splitext(path)[1].lower()], conditional=True, max_age=age)


def _mem(slug, at):
    """the studio's own copy of the request follows the file: a request this studio saves from memory keeps (or loses) the block"""
    try:
        from app import jobs
        with jobs.LOCK:
            for j in list(jobs.JOBS.values()):
                if j.get("slug") == slug:
                    if at:
                        j["editor"] = {"approved_at": at}
                    else:
                        j.pop("editor", None)
    except Exception:                                     # noqa: BLE001 - the file is the truth: the next look reads it
        pass


@bp.get("/editor")
def page():
    E.seen()                                             # (once: the suggestions know this member opened the window)
    return send_from_directory(os.path.join(HERE, "static"), "editor.html")


@bp.get("/api/editor/projects")
def projects():
    return jsonify(projects=E.projects())


@bp.get("/api/editor/<slug>/timeline")
def timeline(slug):
    try:
        sig = request.args.get("sig") or ""
        if sig and len(sig) <= 40 and sig == E.signature(slug):
            return jsonify(same=True, sig=sig)
        return jsonify(E.timeline(slug))
    except E.Bad as e:
        return _bad(e)


@bp.get("/api/editor/<slug>/thumb/<sid>")
def thumb(slug, sid):
    try:
        return _file(E.thumb(slug, sid), 86400)
    except E.Bad as e:
        return _bad(e)


@bp.get("/api/editor/<slug>/clip/<sid>")
def clip(slug, sid):
    try:
        return _file(E.clip(slug, sid)[0], 3600)
    except E.Bad as e:
        return _bad(e)


@bp.get("/api/editor/<slug>/wave")
def wave(slug):
    try:
        return _file(E.wave(slug), 86400)
    except E.Bad as e:
        return _bad(e)


@bp.get("/api/editor/<slug>/voice")
def voice(slug):
    try:
        return _file(E.voice(slug), 3600)
    except E.Bad as e:
        return _bad(e)


@bp.get("/api/editor/<slug>/video")
def video(slug):
    try:
        return _file(E.video(slug), 3600)
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/<slug>/note")
def note_add(slug):
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    try:
        note, took = E.note_add(slug, d.get("shot"), d.get("text") if d.get("text") is not None else "", d.get("chips"))
        if took:
            _mem(slug, None)
        return jsonify(note=note, took_back=took, notes=E.notes(slug))
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/<slug>/note/delete")
def note_delete(slug):
    _from_page()
    d = _body()
    if d is None or not isinstance(d.get("id"), str) or len(d["id"]) > 16:
        return jsonify(error="bad"), 400
    try:
        E.note_delete(slug, d["id"])
        return jsonify(notes=E.notes(slug))
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/<slug>/approve")
def approval(slug):
    _from_page()
    d = _body()
    if d is None or not isinstance(d.get("on"), bool):
        return jsonify(error="bad"), 400
    try:
        at = E.approve_checked(slug) if d["on"] else E.approve(slug, False)
        _mem(slug, at)
        return jsonify(approved_at=at)
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/<slug>/shot/<sid>/own")
def own_add(slug, sid):
    """the member's OWN picture or clip on one shot (multipart: file, start). The upload is copied into the project's own cache
    folder under a name of ours, read by its bytes only (studio/ownshot.py: Pillow / ffprobe / ffmpeg), and that copy is removed."""
    _from_page()
    import uuid
    from studio import ownshot as OS
    if (request.content_length or 0) > OS.CLIP_MAX + 2 * 1024 * 1024:
        return jsonify(error="own_big"), 413
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify(error="bad"), 400
    try:
        E.own_check(slug, sid)                            # (before a byte of it is written)
        tdir = os.path.join(E.pdir(slug), "_editor", "own_tmp")
        os.makedirs(tdir, exist_ok=True)
        tmp = os.path.join(tdir, uuid.uuid4().hex + ".upload")
        try:
            f.save(tmp)
            try:
                start = float(request.form.get("start") or 0)
            except ValueError:
                start = 0.0
            r = E.own_add(slug, sid, tmp, filename=os.path.basename(str(f.filename).replace("\\", "/"))[:120], start=start)
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return jsonify(shot=r["id"], kind=r["kind"], applied=r["applied"])
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/<slug>/shot/<sid>/own/clear")
def own_clear(slug, sid):
    """their file off that shot: what the search had found for it is back"""
    _from_page()
    if _body() is None:
        return jsonify(error="bad"), 400
    try:
        return jsonify(cleared=bool(E.own_clear(slug, sid)))
    except E.Bad as e:
        return _bad(e)


@bp.post("/api/editor/open")
def open_app():
    """the tab bar's Editor tab: the Editor in a window of its own on THIS PC (Edge / Chrome app mode). {"window": false} = none
    was started (no such browser here, or the page is looked at from another device): the page opens /editor in a tab itself."""
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    slug = d.get("slug")
    if slug is not None and not (isinstance(slug, str) and E.slug_ok(slug)):
        return jsonify(error="slug"), 404
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(window=False)
    from urllib.parse import urlsplit
    try:
        port = urlsplit("//" + (request.host or "")).port or 8765
    except ValueError:
        port = 8765
    w = E.window_here(slug, port)
    if w == "shown":                                      # (one is open already - the one that opened when Claude started: no second one)
        return jsonify(window=True, already=True)
    return jsonify(window=bool(w))


@bp.get("/api/editor/show")
def show_look():
    """an open Editor window looks every few seconds (app/static/editor.js): which video should it show? -> {"seq", "slug", "age"}
    (app.editor.shown - the page opens a video whose number it has not seen yet)"""
    return jsonify(E.shown()), 200, {"Cache-Control": "no-store"}


@bp.post("/api/editor/show")
def show_set():
    """`python -m app.editor open <slug>` while an Editor window is open: that window shows the video (no second window). JSON
    {"slug": s} -> {"seq"} | 404 {"error": "slug"}. Only this PC (a script on it - app.open's own call: no Origin, JSON); what it
    changes is which video an open window shows - never new work (OPEN in app/server.py)"""
    from urllib.parse import urlsplit
    o, here = request.headers.get("Origin"), ("localhost", "127.0.0.1", "::1")
    if request.remote_addr not in ("127.0.0.1", "::1") or not request.is_json or (o and urlsplit(o).hostname not in here):
        abort(403)
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    slug = d.get("slug")
    if not (isinstance(slug, str) and E.slug_ok(slug)):
        return jsonify(error="slug"), 404
    return jsonify(seq=E.show(slug))


@bp.get("/api/editor/shortcut")
def shortcut_state():
    """the desktop icon of the Editor (app/shortcut.py): {"can": this system has one, "on": it is on the desktop now}"""
    from app import shortcut as SC
    return jsonify(can=SC.can(), on=SC.on("editor")), 200, {"Cache-Control": "no-store"}


@bp.post("/api/editor/shortcut")
def shortcut_set():
    """Settings -> "Put the Editor on my desktop" / "Take it off": JSON {"on": true | false} -> {"on"} | 409 {"error":
    "no_desktop" | "os" | "failed"}. Only the tool's own icon, by its own name, on this member's Desktop - a request names no path."""
    _from_page()
    d = _body()
    if d is None or not isinstance(d.get("on"), bool):
        return jsonify(error="bad"), 400
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(error="os"), 409
    from app import shortcut as SC
    try:
        if d["on"]:
            SC.add("editor")
        else:
            SC.remove("editor")
    except SC.Err as e:
        return jsonify(error=e.code), 409
    return jsonify(on=SC.on("editor"))


@bp.get("/api/editor/autostart")
def autostart_state():
    """the member's setting (app/autostart.py): {"can": this system opens app windows, "on": the Editor and the Niche window open by
    themselves when a new Claude session starts}"""
    from app import autostart as AS
    return jsonify(can=AS.can(), on=AS.is_on()), 200, {"Cache-Control": "no-store"}


@bp.post("/api/editor/autostart")
def autostart_set():
    """Settings -> When Claude starts: "Open this window and the Niche window" ticked / unticked: JSON {"on": true | false} -> {"on"} |
    409 {"error": "failed"} (the setting could not be written). The same setting as python -m app.autostart on / off - a request
    names no file"""
    _from_page()
    d = _body()
    if d is None or not isinstance(d.get("on"), bool):
        return jsonify(error="bad"), 400
    from app import autostart as AS
    try:
        AS.set_on(d["on"])
    except OSError:
        return jsonify(error="failed"), 409
    return jsonify(on=AS.is_on())


@bp.post("/api/editor/<slug>/render")
def render(slug):
    """the window's Render button: the member's approval + the render on THIS PC, started now as its own process (app/editor.py
    render_start -> app/editor_render.py). New work: refused while the 48-hour update rule stops this copy (app/server.py WORK)."""
    _from_page()
    if _body() is None:
        return jsonify(error="bad"), 400
    try:
        r = E.render_start(slug)
        _mem(slug, r["approved_at"])
        return jsonify(approved_at=r["approved_at"], started_at=r["at"])
    except E.Bad as e:
        return _bad(e)
