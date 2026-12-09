# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Live Clip Watcher + GTA 6 Stream Farm on the page (V5.1, 2026-11-17): app/static/livewatch.js (Clipping Farm -> Stream -> Watch live,
the GTA 6 Farm's Footage tab). A Clipping Farm watch starts through POST /api/podcast (source_type=stream, source=live) - it is a
stream request from the start; the GTA 6 card starts its watches here. GET never starts work (the watchdog lives in the brain and in
the page server's start).

  GET    /api/live                         every watch (live first) + ready / max / rights / free disk / the clip memory summary
  GET    /api/live/<slug>                  one watch + its last 60 moments
  GET    /api/live/<slug>/m/<file>         a quick clip's file (mNNNN.mp4 | .jpg | .srt; range requests; ?dl=1 = a download)
  POST   /api/live/start                   (GTA 6 card) {channel, rights, game, quality?, keep_all?} -> {slug}
  POST   /api/live/<slug>/stop             Stop: the recording becomes the stream request (answers at once; the page follows it)
  POST   /api/live/<slug>/resume           a watch whose process is gone carries on
  POST   /api/live/<slug>/cut              {mid} | {a, b} - a clip of a listed moment
  DELETE /api/live/<slug>                  an ended watch's recording + quick clips (never a request's podcast.mp4 / chat.json)
  + the clip memory routes (GTA 6 Stream Farm): POST /api/live/memory, GET /api/live/idea/<key>, GET /api/live/idea/<key>/c/<file>,
    POST /api/live/idea/<key>/pin, POST /api/live/idea/<key>/show, DELETE /api/live/idea/<key>
Every POST / DELETE is listed in app/server.py WORK (new work) or OPEN (the member's own work, always allowed)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, subprocess, sys, threading, time

from flask import Blueprint, jsonify, request

from app import fileserve as FS
from studio import livewatch as LW

bp = Blueprint("live", __name__)
FILE_RX = re.compile(r"m\d{4}(?:_g)?\.(?:mp4|jpg|srt)")
_STOPPING = {}


def _slug_ok(slug):
    return bool(LW.SLUG_RX.fullmatch(slug or "")) and os.path.isfile(os.path.join(LW.PROJ, slug, "live", "watch.json"))


def _err(code, status=400, **kw):
    """an error the page shows in the member's language (live.err.<code>); `error` = the English words for the console / logs"""
    words = {"not_twitch": "Only Twitch channels can be watched live.", "vod_link": "That is a past broadcast or a clip - use Paste a link.",
             "kick": "Kick cannot be watched live.", "youtube": "YouTube live is not watched here - paste the VOD link instead.",
             "youtube_locked": "YouTube lives: coming soon - Twitch channels can be watched now.",
             "clip": "That is a YouTube clip, not a live - use Paste a link.",
             "bad_name": "That is not a Twitch channel name.", "empty": "Type a Twitch channel.",
             "need_rights": "Say whose stream it is.", "max_watches": f"{LW.MAX_WATCHES} streams are watched already - stop one first.",
             "disk": "Not enough free disk space to start a recording.", "setup": "The live watcher needs an update.",
             "no_watch": "No such watch.", "running": "It is still running.", "ended": "It has ended.", "busy": "Busy - try again.",
             "launch": "GTA 6 is not out yet.", "bad": "That did not work.",
             "hunt_no": "This streamer does not allow clipping."}.get(code, code)
    return jsonify(dict(error=kw.pop("msg", None) or words, code=code, **kw)), status


def _job_status(slug):
    try:
        with open(os.path.join(LW.PROJ, slug, "job.json"), encoding="utf-8") as fh:
            return (json.load(fh) or {}).get("status")
    except (OSError, ValueError):
        return None


def _said(slug):
    try:
        return json.load(open(os.path.join(LW.PROJ, slug, "brain", "said.json"), encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}


def view(w, moments=0):
    slug = w["slug"]
    b = LW.beat(slug)
    code, words = LW.verdict(slug, w, b)
    meta = (w.get("meta") or [{}])[-1] if w.get("meta") else {}
    c = b.get("chat") or {}
    gaps = (w.get("handoff") or {}).get("gaps")           # (the hand-off's, else the heartbeat's: this page asks every 3 s - it
    if gaps is None:                                      #  never re-reads rec/index.jsonl - 21,600 lines at 12 h - for them)
        gaps = b.get("gaps") or []
    d = {"slug": slug, "site": w.get("site") or "twitch", "login": w.get("login"), "display": w.get("display") or w.get("login"),
         "url": w.get("url"),
         "context": w.get("context"), "game": w.get("game"), "rights": w.get("rights"), "state": w.get("state"), "code": code,
         "verdict": words, "why": w.get("why"), "rec_s": b.get("rec_s") or (w.get("handoff") or {}).get("rec_s") or 0,
         "mb": b.get("mb") or (w.get("handoff") or {}).get("mb") or 0, "kbps": b.get("kbps"), "quality": w.get("quality"),
         "q_got": w.get("q_px") or w.get("q_got"),        # (the variant's own size: Twitch's source is named "chunked")
         "chat": {"state": c.get("state"), "n": c.get("n") or 0, "per_min": c.get("per_min") or 0,
                  "tls": c.get("tls"), "gone": c.get("gone")},
         "moments_n": b.get("moments") or 0, "clips_n": b.get("clips") or 0, "title": meta.get("title"), "category": meta.get("category"),
         "created": w.get("created"), "started": w.get("started"), "ended": w.get("ended"), "request": w.get("request"),
         "offline_until": w.get("offline_until"), "max_h": w.get("max_h"), "ad": bool(b.get("ad")), "seg_age": b.get("seg_age"),
         "reconnects": b.get("reconnects") or 0, "free_gb": b.get("free_gb"), "handoff": w.get("handoff"), "gaps": gaps or [],
         "brain": b.get("brain"), "removed": bool(w.get("removed")), "keep": w.get("keep"), "ideas": w.get("ideas_note")}
    if d["request"]:
        try:
            j = json.load(open(os.path.join(LW.PROJ, slug, "job.json"), encoding="utf-8"))
            d["request_status"] = j.get("status")
        except (OSError, ValueError):
            d["request_status"] = None
    if moments:
        ms = (LW._rj(os.path.join(LW.PROJ, slug, "moments_live.json"), {}) or {}).get("moments") or []
        said = _said(slug)
        out = []
        for m in ms[-moments:]:
            x = {k: m.get(k) for k in ("id", "kind", "t", "a", "b", "wall", "score", "chips", "state", "clip", "poster", "made", "manual")}
            x["said"] = said.get(m.get("id")) or m.get("said")
            x["srt"] = bool(m.get("srt")) or os.path.exists(os.path.join(LW.PROJ, slug, "live_clips", f"{m.get('id')}.srt"))
            out.append(x)
        d["moments"] = out[::-1]
    return d


def _gb_hour():
    from studio import livesrc as S
    return S.GB_HOUR


def _ready():
    from studio import livesrc as S
    ok, why = S.ready()
    return {"ok": ok, "why": why}


@bp.get("/api/live")
def live_list():
    ws = [w for w in LW.watches() if not w.get("removed")]
    ctx = request.args.get("ctx")
    if ctx in ("clip", "gta6"):
        ws = [w for w in ws if (w.get("context") or "clip") == ctx]
    try:
        nm = max(0, min(60, int(request.args.get("m") or 0)))
    except ValueError:
        nm = 0
    views = [view(w, moments=nm) for w in ws[:40]]
    views.sort(key=lambda v: (0 if v["code"] in ("live", "waiting", "finishing") else 1, -(v.get("created") or 0)))
    from studio import livesrc as S
    d = {"watches": views, "max": LW.MAX_WATCHES, "live_n": len(LW.live_watches()), "ready": _ready(), "rights": LW.RIGHTS,
         "read_only": LW.READ_ONLY, "free_gb": round(LW.free_gb(), 1), "floor_gb": LW.FLOOR_GB,
         "gb_hour": _gb_hour(), "yt": S.yt_unlocked()}   # (yt false: YouTube Live is locked - the cards say "YouTube - coming soon")
    if ctx == "gta6":
        from studio import livememory as LM
        d["memory"] = LM.summary()
        d["launch"] = _launch()
        for v in views:                                   # the brain's record: the idea moments + why a stream is not GTA 6 now
            il = LW._rj(os.path.join(LW.PROJ, v["slug"], "ideas_live.json"), {}) or {}
            v["ideas_note"] = il.get("note")
            v["idea_moments"] = [{k: m.get(k) for k in ("id", "t", "keys", "state", "reason", "score", "filed")}
                                 for m in (il.get("moments") or [])[-6:]][::-1]
    return jsonify(d)


@bp.get("/api/live/<slug>")
def live_one(slug):
    if not _slug_ok(slug):
        return _err("no_watch", 404)
    return jsonify(view(LW.wjson(slug), moments=60))


@bp.get("/api/live/<slug>/m/<name>")
def live_file(slug, name):
    if not _slug_ok(slug) or not FILE_RX.fullmatch(name or ""):
        return _err("no_watch", 404)
    d = os.path.join(LW.PROJ, slug, "live_clips")
    if not os.path.isfile(os.path.join(d, name)):
        return _err("no_watch", 404)
    dl = request.args.get("dl") == "1"
    # (a project's clip, opened shared - app/fileserve.py: a clip the page plays never blocks its rename / delete on Windows)
    return FS.send_from_directory(d, name, conditional=True, as_attachment=dl,
                                  download_name=f"{LW.wjson(slug).get('login') or 'live'}_{name}" if dl else None)


def _stop_bg(slug):
    try:
        LW.stop(slug, say=lambda x: print("[live] " + x, flush=True))
    except BaseException as e:                            # noqa: BLE001 - SystemExit too: shown on the page as the state
        print(f"[live] stop {slug}: {e}", flush=True)
    finally:
        _STOPPING.pop(slug, None)


@bp.post("/api/live/<slug>/stop")
def live_stop(slug):
    if not _slug_ok(slug):
        return _err("no_watch", 404)
    w = LW.wjson(slug)
    if w.get("state") == "ended":
        return jsonify(ok=True, state="ended")
    if slug not in _STOPPING:
        _STOPPING[slug] = time.time()
        threading.Thread(target=_stop_bg, args=(slug,), daemon=True, name=f"live-stop-{slug}").start()
    return jsonify(ok=True, state="finishing")


@bp.post("/api/live/<slug>/resume")
def live_resume(slug):
    if not _slug_ok(slug):
        return _err("no_watch", 404)
    w = LW.wjson(slug)
    if LW.is_alive(slug, w):
        return _err("running", 409)
    if w.get("state") == "ended":
        return _err("ended", 409)
    from studio import livesrc as S
    ok, why = S.ready()
    if not ok:
        return _err("setup", 400, msg=why)
    msgs = []
    pid = LW.resume(slug, say=msgs.append)
    return jsonify(ok=bool(pid), pid=pid, msg=" ".join(msgs))


@bp.post("/api/live/<slug>/cut")
def live_cut(slug):
    if not _slug_ok(slug):
        return _err("no_watch", 404)
    d = request.get_json(silent=True) or {}
    mid = d.get("mid")
    try:
        if mid:
            if not LW.MID_RX.fullmatch(str(mid)):
                return _err("bad")
            r = LW.cut_request(slug, mid=mid, background=True)
        else:
            a, b = float(d.get("a")), float(d.get("b"))
            if not (0 <= a < b and b - a <= 120):
                return _err("bad")
            r = LW.cut_request(slug, a=a, b=b, background=True)
    except (TypeError, ValueError, SystemExit):
        return _err("bad")
    if r == "busy":                                       # (the watch makes its stream request right now: try in a minute)
        return _err("busy", 409)
    return jsonify(ok=True, state=r)


@bp.delete("/api/live/<slug>")
def live_remove(slug):
    if not _slug_ok(slug):
        return _err("no_watch", 404)
    w = LW.wjson(slug)
    if LW.is_alive(slug, w) or w.get("state") != "ended":  # (an "error" watch keeps rec/: its hand-off can still be tried again)
        return _err("running", 409)
    if w.get("request") and _job_status(slug) != "done":   # (a request still needs rec/ - fetch --window cuts from it - until its
        return _err("running", 409)                         #  clips are made: the page shows Remove only then, this route too)
    pd = os.path.join(LW.PROJ, slug)
    for sub in ("rec", "live_clips", os.path.join("live", "tmp")):
        shutil.rmtree(os.path.join(pd, sub), ignore_errors=True)
    if not w.get("request") and not os.path.exists(os.path.join(pd, "job.json")):
        shutil.rmtree(pd, ignore_errors=True)             # (a GTA watch: its moments are filed in the clip memory already)
        return jsonify(ok=True, removed="all")
    LW.wupd(slug, removed=True)
    return jsonify(ok=True, removed="recording")


# ------------------------------------------------------------------------------------------------ GTA 6 Stream Farm (the GTA 6 Farm card)
CLIPF_RX = re.compile(r"[a-z0-9_-]{3,90}_i\d{4}(?:\.mp4|\.jpg|_sheet\.jpg)")


def _launch():
    """the GTA 6 card's gate: launched = gtacue.gates_open(), the tools' gates (2026-11-17 14:45 UTC, the owner: "unlock it now that
    way we can catch bugs instead of waiting the next day" - the card's Start, Live now and the clip memory open together, before
    the game is out; never launched(), the member's LOCAL date) + out = gtacue.unlocked(), the release clock (the official unlock,
    2026-11-18 10:00 UTC) + the release day - the page's "comes out" line"""
    try:
        from studio import gtacue as GC
        return {"launched": bool(GC.gates_open()), "out": bool(GC.unlocked()), "date": GC.launch_day().isoformat()}
    except Exception:                                     # noqa: BLE001
        return {"launched": False, "out": False, "date": None}


@bp.post("/api/live/start")
def live_start():
    """the GTA 6 card's Start: {channel, rights, game: gta6 | gta5, keep_all?, via?} -> {slug}. keep_all: the whole stream is kept and
    becomes a Clipping Farm stream request (the GTA Clips desk's preset) - else only a rolling 45-min buffer + the moments. via "hunt" =
    Live now's Farm it (watch.json "via"); a streamer the member marked "not allowed" (or the shared list cites as forbidding it) is
    refused: hunt_no; game gta6 before the tools' gates open (_launch: gtacue.gates_open, 2026-11-17 14:45 UTC): launch"""
    from studio import livesrc as S
    d = request.get_json(silent=True) or {}
    site, login, bad = S.parse_source(d.get("channel"))   # (a Twitch channel, or a YouTube live while YouTube Live is unlocked)
    if bad:
        return _err(bad)
    try:
        from studio import livehunt as LH
        if LH.stance_of(login) == "no":
            return _err("hunt_no")
    except Exception:                                     # noqa: BLE001 - the hunter's list is a help here, never a blocker
        pass
    ok, why = S.ready(site)
    if not ok:
        return _err("setup", msg=why)
    rights = d.get("rights")
    if rights not in LW.RIGHTS_KEYS:
        return _err("need_rights")
    game = d.get("game") if d.get("game") in ("gta6", "gta5") else "gta6"
    if game == "gta6" and not _launch()["launched"]:
        return _err("launch")
    if len(LW.live_watches()) >= LW.MAX_WATCHES:
        return _err("max_watches", 409)
    if LW.free_gb() < LW.FLOOR_GB + 4:
        return _err("disk")
    q = d.get("quality") if d.get("quality") in ("1080p60", "720p60", "480p", "best") else "1080p60"
    keep_all = bool(d.get("keep_all"))
    slug = None
    if keep_all:
        from app import podcast as PC
        from studio import gta6 as G
        c = G.CLIP
        opts = {"clip_styles": list(c["styles"]), "clip_style": c["styles"][0], "per_style": 3, "shorts": 3 * len(c["styles"]),
                "intro": False, "intro_style": "pop", "instructions": c["instructions"], "notes": "\n".join(c["rules"]),
                "rules": PC.LIVE_RULES, "sfx": "with", "podcast": "", "guest": "", "stream_type": c["stream_type"],
                "strip_music": True, "live_rights": rights}
        name = login if site == "twitch" else ("YouTube" if str(login).startswith("v:") else login)
        j = PC.new_live_request(f"{name} (GTA 6 live)" if game == "gta6" else f"{name} (GTA 5 live)", login, opts, site=site)
        slug = j["slug"]
    w = LW.create(login, context="gta6", rights=rights, slug=slug, quality=q, game=game, keep="all" if keep_all else "moments",
                  request=slug, stream_type="gaming_cam", extra={"via": "hunt"} if d.get("via") == "hunt" else None, site=site)
    try:
        LW.start(w["slug"], say=lambda x: print("[live] " + x, flush=True))
    except BaseException as e:                            # noqa: BLE001
        LW.wupd(w["slug"], state="error", why="error:start")
        return _err("bad", 500, msg=f"The watcher did not start: {e}")
    return jsonify(ok=True, slug=w["slug"])


@bp.post("/api/live/memory")
def live_memory():
    """the member's number: {cap_ideas, clips_per_idea, confirm?} - a lower cap that would remove ideas now answers {ask: [titles]}
    first (the page asks the member, then sends confirm)"""
    from studio import livememory as LM
    d = request.get_json(silent=True) or {}
    try:
        cap = int(d["cap_ideas"]) if d.get("cap_ideas") is not None else None
        per = int(d["clips_per_idea"]) if d.get("clips_per_idea") is not None else None
    except (TypeError, ValueError):
        return _err("bad")
    if cap is not None and not d.get("confirm"):
        go = LM.would_go(cap)
        if go:
            titles = [(LM.idea_view(k) or {}).get("title") or k for k in go]
            return jsonify(ok=False, ask=titles)
    try:
        LM.set_settings(cap=cap, per=per)
        LM.prune()
    except TimeoutError:
        return _err("busy", 409)
    return jsonify(ok=True, memory=LM.summary())


@bp.get("/api/live/idea/<key>")
def live_idea(key):
    from studio import livememory as LM
    if not LM.KEY_RX.fullmatch(key or ""):
        return _err("no_watch", 404)
    v = LM.idea_view(key)
    return jsonify(v) if v else _err("no_watch", 404)


@bp.get("/api/live/idea/<key>/c/<name>")
def live_idea_file(key, name):
    from studio import livememory as LM
    if not LM.KEY_RX.fullmatch(key or "") or not CLIPF_RX.fullmatch(name or ""):
        return _err("no_watch", 404)
    d = LM.mem_d("ideas", key, "clips")
    if not os.path.isfile(os.path.join(d, name)):
        return _err("no_watch", 404)
    dl = request.args.get("dl") == "1"                    # (an idea's clip is a hard link of a project's live clip: opened shared)
    return FS.send_from_directory(d, name, conditional=True, as_attachment=dl, download_name=name if dl else None)


@bp.post("/api/live/idea/<key>/pin")
def live_idea_pin(key):
    from studio import livememory as LM
    if not LM.KEY_RX.fullmatch(key or ""):
        return _err("no_watch", 404)
    on = bool((request.get_json(silent=True) or {}).get("on"))
    try:
        LM.set_settings(pin=key if on else None, unpin=None if on else key)
    except TimeoutError:
        return _err("busy", 409)
    return jsonify(ok=True, pinned=on)


@bp.post("/api/live/idea/<key>/show")
def live_idea_show(key):
    from studio import livememory as LM
    if not LM.KEY_RX.fullmatch(key or "") or not os.path.isdir(LM.mem_d("ideas", key)):
        return _err("no_watch", 404)
    folder = LM.mem_d("ideas", key)
    try:
        if os.name == "nt":
            os.startfile(folder)                          # noqa: S606 - this PC's own folder, opened for the member
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
    except OSError as e:
        return _err("bad", msg=f"Could not open the folder: {e}")
    return jsonify(ok=True, folder=folder)


@bp.delete("/api/live/idea/<key>")
def live_idea_remove(key):
    from studio import livememory as LM
    if not LM.KEY_RX.fullmatch(key or ""):
        return _err("no_watch", 404)
    try:
        LM.remove(key)
    except TimeoutError:
        return _err("busy", 409)
    return jsonify(ok=True)
