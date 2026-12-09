# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Script Reaper page API (http://localhost:8765/scripts). The page creates requests; the script tab (Claude Code on Sonnet) or auto mode
(headless `claude -p --model sonnet`, when this PC's `claude` is logged in) writes them. Voice-over and "send to video" run here."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import atexit, glob, os, re, tempfile, threading, time

from flask import Blueprint, jsonify, request, send_from_directory, abort

from studio import scripter as SC

bp = Blueprint("scripts", __name__)
STATE = {"auto": None, "busy": False}
HERE = os.path.dirname(os.path.abspath(__file__))
# 2026-11-15 (bug mwi43ab8): a temp upload another program still held (an antivirus scan, WinError 32) made the voice upload answer
# 500 - its copy is now deleted later instead: at the next upload, or when the studio closes
_LATER = []
DROP_TRIES, DROP_WAIT = 6, 0.25                     # the remove of a temp upload: 6 tries, 0.25 s apart (~1.3 s)
# 2026-11-15 review: two uploads at once both deleted one waiting copy and the 2nd answered 500 (list.remove: x not in list) -
# _LATER is read and changed under one lock now; and a studio that ends without its atexit (its window closed, a licence stop's
# os._exit) left its held copies in the temp folder for good (random names nobody looks up) - every rona_upload_* copy older than
# STALE_S that no upload of this studio uses (_LIVE) is deleted at the studio's start and at each upload
_LOCK = threading.Lock()
_LIVE = set()                                       # this studio's temp uploads being saved / converted right now
STALE_S = 3600                                      # an older rona_upload_* copy is a leftover (an upload converts in seconds)
# 2026-11-22 (security report 1, H-03): a script's / a format's id is checked BEFORE any file is looked at - an id that is a
# network share path (a %5C in the URL) made Windows open that share and send it the member's login hash
_SID_RX = re.compile(r"[\w][\w.-]{0,120}")                              # a script (SC._own_script_dir's rule; never "_...")
_CID_RX = re.compile(r"(?:(?:addon|gta6|builtin):)?[\w][\w.-]{0,120}")  # a format: the member's own, an add-on's, GTA 6's, built-in


def _sid_ok(sid):
    return bool(_SID_RX.fullmatch(sid or "")) and not sid.startswith("_")


def _drop_tmp(p):
    """delete a temp upload. Held by another program (Windows: WinError 32 - an antivirus scanning the new file): tried again a few
    times, then one log line and it waits in _LATER for a later delete - never an error of the upload (bug mwi43ab8, 2026-11-15)"""
    for k in range(DROP_TRIES):
        try:
            os.remove(p)
            return True
        except FileNotFoundError:
            return True
        except PermissionError as e:
            if k < DROP_TRIES - 1:
                time.sleep(DROP_WAIT)
                continue
            why = f"WinError {e.winerror}" if getattr(e, "winerror", None) else type(e).__name__
        except OSError as e:
            why = type(e).__name__
            break
    print(f"[scripts] the temp upload {os.path.basename(p)} is still held by another program ({why}) - it is deleted later "
          f"(the upload itself is saved)", flush=True)
    with _LOCK:
        if p not in _LATER:
            _LATER.append(p)
    return False


def _drop_later():
    """the temp uploads an earlier upload had to leave: deleted now when the other program has let go of them (one try each), one
    caller at a time (_LOCK), then the stale copies in the temp folder (_sweep). Never raises: an upload never fails on the clean-up
    of another one (2026-11-15 review)"""
    try:
        if _LOCK.acquire(timeout=10):                # (never an upload or the exit stuck behind it)
            try:
                for p in list(_LATER):
                    try:
                        os.remove(p)
                    except FileNotFoundError:
                        pass
                    except Exception:                # noqa: BLE001 - (still held: the next upload tries again)
                        continue
                    if p in _LATER:
                        _LATER.remove(p)
            finally:
                _LOCK.release()
        _sweep()
    except Exception as e:                           # noqa: BLE001
        print(f"[scripts] the clean-up of earlier temp uploads failed ({type(e).__name__}: {e}) - the upload goes on", flush=True)


def _sweep():
    """the temp folder's stale temp uploads -> the names deleted: a rona_upload_* copy older than STALE_S that no upload of this
    studio uses right now - left by a studio that ended without its atexit (2026-11-15 review: kept for good, hundreds of MB for a
    long voice-over). One try each: one another program still holds waits for the next sweep. At the studio's start (this module's
    import) and at each upload (_drop_later); never raises"""
    gone = []
    try:
        now, key = time.time(), lambda x: os.path.normcase(os.path.abspath(x))
        with _LOCK:
            live = {key(x) for x in _LIVE}           # (a copy that starts after this is new: too young to go)
        for p in glob.glob(os.path.join(tempfile.gettempdir(), "rona_upload_*")):
            try:
                if key(p) in live or not os.path.isfile(p) or now - os.path.getmtime(p) < STALE_S:
                    continue
                os.remove(p)
            except OSError:
                continue
            gone.append(os.path.basename(p))         # (one _LATER held: its next try finds it gone and lets it go)
        if gone:
            print(f"[scripts] {len(gone)} old temp upload(s) deleted from the temp folder ({', '.join(gone[:3])}"
                  f"{' ...' if len(gone) > 3 else ''})", flush=True)
    except Exception as e:                           # noqa: BLE001 - never what stops the studio or an upload
        print(f"[scripts] the old temp uploads could not be checked ({type(e).__name__}: {e})", flush=True)
    return gone


atexit.register(_drop_later)
_sweep()                                             # (the studio's start: an earlier studio's leftovers)


def _auto_available():
    if STATE["auto"] is None:
        STATE["auto"] = SC.auto_ok()
    return STATE["auto"]


def _run_auto():
    """one worker: Sonnet writes the waiting requests one after another"""
    if STATE["busy"]:
        return
    STATE["busy"] = True
    try:
        while True:
            w = [x for x in SC.requests("waiting") if not SC.claimed(x["id"])]     # one a Claude tab took is never written twice
            if not w:
                break
            try:
                SC.auto(w[0]["id"])
            except Exception:
                pass
    finally:
        STATE["busy"] = False


@bp.get("/scripts")
def page():
    return send_from_directory(os.path.join(HERE, "static"), "scripts.html")


@bp.get("/api/scripts")
def overview():
    reqs = sorted((r for r in SC.requests() if not r.get("analyzer")), key=lambda r: -r.get("created", 0))[:30]   # (the Video
    #                                                     Reaper's Channel Analyzer format: shown on its Video Reaper card, not here)
    return jsonify(catalogs=SC.catalogs(), scripts=SC.scripts(), requests=reqs,
                   auto=bool(STATE["auto"]), auto_checked=STATE["auto"] is not None, root=SC.ROOT)


@bp.post("/api/scripts/auto-check")
def auto_check():
    STATE["auto"] = None
    return jsonify(auto=_auto_available())


@bp.post("/api/scripts/request")
def new_request():
    d = request.get_json(force=True) or {}
    kind = d.pop("kind", "")
    if kind not in SC.KINDS:                       # the tool updated itself (git pull) while this page kept running old code
        import importlib
        try:
            importlib.reload(SC)
        except Exception:
            pass
    if kind not in SC.KINDS:
        return jsonify(error="The studio was updated while this page was running - close the studio window, start it again "
                             "(start_app), then try again"), 400
    if kind in ("catalog", "counter") and not SC._vid(d.get("url", "")):
        return jsonify(error="Paste a YouTube video link"), 400
    r = SC.new(kind, **{k: str(v).strip() for k, v in d.items() if str(v).strip()})
    if _auto_available():
        threading.Thread(target=_run_auto, daemon=True).start()
        r["detail"] = "Sonnet is writing (auto mode)"
    return jsonify(r)


@bp.post("/api/scripts/request/<rid>/cancel")
def cancel_request(rid):
    """remove a request that is waiting (or failed) - a running one finishes first"""
    r = SC._j(SC.D("requests", os.path.basename(rid) + ".json"))
    if not r:
        abort(404)
    if r["status"] == "running":
        return jsonify(error="Claude is writing this one right now - it can't be cancelled"), 400
    for ext in (".json", ".prompt.md", ".answer.md"):
        p = SC.D("requests", r["id"] + ext)
        if os.path.exists(p):
            os.remove(p)
    for _k, _what, p in SC.research_files(r["id"]):      # the researchers' prompts + facts (research_<k>.md / facts_<k>.md)
        if os.path.exists(p):
            os.remove(p)
    return jsonify(ok=True)


@bp.get("/api/scripts/catalog/<cid>")
def catalog(cid):
    if not _CID_RX.fullmatch(cid or ""):
        abort(404)
    p = SC._catalog_path(cid)
    if not os.path.exists(p):
        abort(404)
    c = SC._j(p); c["id"] = cid
    c["topic_ideas"] = SC.topic_ideas(cid, c)        # + the batches asked for with "More ideas"
    return jsonify(c)


@bp.get("/api/scripts/catalog/<cid>/usage")
def catalog_usage(cid):
    """before the page's "Remove this format?" box: busy = requests that use it and wait / are being written (it cannot be removed then),
    autopilot = the member's channels whose Channel Autopilot script format it is"""
    if not SC._own_cat_dir(cid):
        abort(404)
    return jsonify(SC.catalog_usage(cid))


@bp.post("/api/scripts/catalog/<cid>/remove")
def remove_catalog(cid):
    """the page's Remove button (after its "are you sure" box): the catalogue moves to script_lab/removed/catalogs/ - nothing is deleted.
    Answers codes, never sentences: the page says them in the member's language (unknown -> 404, busy -> 409 + n)"""
    try:
        r = SC.remove_catalog(cid)
    except SC.CatalogError as e:
        return jsonify(ok=False, code=e.code, n=e.info.get("n", 0)), 404 if e.code == "unknown" else 409
    return jsonify(ok=True, id=r["id"], autopilot=r["autopilot"])


@bp.get("/api/scripts/script/<sid>")
def script(sid):
    if not _sid_ok(sid):
        abort(404)
    p = SC.D("scripts", sid, "script.md")
    if not os.path.exists(p):
        abort(404)
    m = SC._j(SC.D("scripts", sid, "meta.json"), {}); m["id"] = sid
    m["has_voice"] = os.path.exists(SC.D("scripts", sid, "voice.mp3"))
    vw = SC._j(SC.D("scripts", sid, "voice.words.json"), {}) if m["has_voice"] else {}
    if isinstance(vw, dict) and vw.get("duration"):    # the "Sound effects" estimate on the page uses the real length when it exists
        m["voice_seconds"] = vw["duration"]
    return jsonify(meta=m, text=open(p, encoding="utf-8").read())


@bp.post("/api/scripts/script/<sid>/save")
def save_edit(sid):
    p = SC.D("scripts", sid, "script.md")
    if not os.path.exists(p):
        abort(404)
    text = (request.get_json(force=True) or {}).get("text", "")
    if len(text.strip()) < 20:
        return jsonify(error="empty script"), 400
    os.replace(p, p.replace(".md", f".v{len(os.listdir(os.path.dirname(p)))}.md"))     # keep the previous version
    open(p, "w", encoding="utf-8").write(text)
    with SC._edit(SC.D("scripts", sid, "meta.json")) as m:   # (2026-11-17: read strictly under its lock - the voice-over thread rewrites it;
        m["words"] = len(SC.narration(text).split())         # a refused read had saved {"words"} over the script's whole meta.json)
    return jsonify(ok=True, words=m["words"])


@bp.get("/api/scripts/script/<sid>/usage")
def script_usage(sid):
    """before the page's "Remove this script?" box: busy = why it cannot be removed right now (request / voice / video / autopilot, in
    that order, each with its ids), copies = other scripts on the list with the same title (only this one goes)"""
    if not SC._own_script_dir(sid):
        abort(404)
    return jsonify(SC.script_usage(sid))


@bp.post("/api/scripts/script/<sid>/remove")
def remove_script(sid):
    """the Remove button on a script card (after its "are you sure" box): the script's folder - its voice-over too - moves to
    script_lab/removed/scripts/<sid>, nothing is deleted. Answers codes, never sentences (the page says them in the member's
    language): unknown -> 404, busy -> 409 + why (request / voice / video / autopilot), locked -> 409 (a file in it is open)"""
    try:
        r = SC.remove_script(sid)
    except SC.ScriptError as e:
        return jsonify(ok=False, code=e.code, why=e.info.get("why") or [], n=e.info.get("n", 0)), 404 if e.code == "unknown" else 409
    return jsonify(ok=True, id=r["id"])


@bp.post("/api/scripts/script/<sid>/voice")
def make_voice(sid):
    if not os.path.isfile(SC.D("scripts", sid, "script.md")):   # removed meanwhile (a page that was still open): nothing to voice
        abort(404)
    v = (request.get_json(force=True) or {}).get("voice") or None
    threading.Thread(target=SC.voice, args=(sid, v), daemon=True, name=f"scripts-voice-{sid}").start()   # a restart waits for it
    return jsonify(ok=True)


@bp.post("/api/scripts/script/<sid>/upload")
def upload_voice(sid):
    """the member's own voice-over (any audio/video file) -> scripts/<sid>/voice.mp3, used by Send to the editor"""
    import json, subprocess, tempfile
    f = request.files.get("audio")
    if not f or not f.filename:
        return jsonify(error="Choose an audio file"), 400
    d = SC.D("scripts", sid)
    if not os.path.isdir(d):
        return jsonify(error="unknown script"), 404
    _drop_later()                                       # (an earlier upload's copy, let go of since; old ones - never raises)
    # its own temp copy (2026-11-15, bug mwi43ab8): two uploads of one file name shared "rona_upload_<name>" - the 2nd one wrote it
    # while the 1st was converting / deleting it (WinError 32); the file's own extension stays (ffmpeg reads it as before)
    fd, tmp = tempfile.mkstemp(prefix="rona_upload_", suffix=re.sub(r"[^A-Za-z0-9.]", "", os.path.splitext(f.filename)[1])[:12])
    os.close(fd)
    with _LOCK:
        _LIVE.add(tmp)                                  # (in use: no sweep deletes it - 2026-11-15 review)
    try:
        try:
            f.save(tmp)
        finally:
            f.close()                                   # the upload's own handle released before its copy is removed
        # (2026-11-16, bug mwj48xrg: decoded from its start into a new MP3 with ffmpeg's own header - a WAV whose header is not its
        # sound comes out the same MP3 as a clean one, byte for byte: nothing to make clean here - tools/voice_header_selftest.py)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-vn", "-ac", "1", "-ar", "44100", "-b:a", "192k", os.path.join(d, "voice.mp3")],
                           capture_output=True, text=True)
    finally:
        _drop_tmp(tmp)                                  # held by another program: retried, then deleted later - never a 500
        with _LOCK:
            _LIVE.discard(tmp)
    if r.returncode:
        return jsonify(error="Could not read that file: " + r.stderr[-200:]), 400
    mp = os.path.join(d, "meta.json")
    m = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    m["voice"] = "uploaded"; json.dump(m, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return jsonify(ok=True)


@bp.get("/api/scripts/script/<sid>/voice.mp3")
def voice_file(sid):
    if not _sid_ok(sid):
        abort(404)
    return send_from_directory(SC.D("scripts", sid), "voice.mp3", conditional=True)


@bp.post("/api/scripts/script/<sid>/video")
def to_video(sid):
    d = request.get_json(force=True) or {}
    if not d.get("style"):
        return jsonify(error="Pick a style"), 400
    try:
        from studio.sounddesign import sfx_value          # the "Sound effects" choice (absent = with, today's sound pass)
        j = SC.to_video(sid, d["style"], d.get("title") or None, sfx=sfx_value(d.get("sfx")) is not False)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(slug=j["slug"])
