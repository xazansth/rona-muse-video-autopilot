# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Local web UI: upload a voice-over, watch every stage, review footage, get the video.   http://localhost:8765"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
_yo.environ.pop("_RONA_LICENSE_OK", None)      # the studio checks its licence itself: an inherited / typed "licence OK" never skips it
if __name__ == "__main__":                    # (the studio itself makes its own update pass for its jobs - only while the 48-hour
    _yo.environ.pop("_RONA_UPD_JOB", None)     #  rule lets it; a test that imports this module keeps its own)
import json, mimetypes, os, re, subprocess, sys, tempfile, threading, time
_ENV0 = dict(os.environ)                                    # the environment this studio started with (a restart starts the next one with it)
from flask import Flask, jsonify, request, send_from_directory, abort, g
from app import jobs

# The types of the files the studio serves, pinned (security report 1, M-02, 2026-11-22): on some Windows PCs the registry maps .js
# to text/plain - with nosniff (_answer_headers) the browser would then refuse every script of the page
_TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml",
          ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".mp4": "video/mp4", ".html": "text/html",
          ".webm": "video/webm", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4"}   # (+ 2026-11-23: a video / sound is
#                                                                         never sandboxed - _MEDIA_PLAYS goes by this type)


def _pin_types():
    for ext, typ in _TYPES.items():
        mimetypes.add_type(typ, ext)                      # (over whatever the registry said: mimetypes reads it first)


_pin_types()

app = Flask(__name__, static_folder="static", static_url_path="/static")
_LOCAL = ("localhost", "127.0.0.1", "::1")
_SITE_OK = ("", "same-origin", "none")   # Sec-Fetch-Site: the page itself / typed, a bookmark, app.open / no header = curl, Python
_NOT_PAGES = ("/api/", "/media/", "/user_styles/", "/addons/")   # never a page: a link from another site gets no door there either


def _hostport(hp):
    """'localhost:8765' / '[::1]:8765' -> ('localhost', 8765)"""
    hp = (hp or "").strip().lower()
    if hp.startswith("["):
        h, _, rest = hp[1:].partition("]")
        port = rest[1:] if rest.startswith(":") else ""
    elif hp.count(":") == 1:
        h, port = hp.split(":")
    else:
        h, port = hp, ""
    return h, int(port) if port.isdigit() else 80


def _is_local(h):
    """exactly localhost / 127.0.0.1 / ::1 - never a *.localhost name (security report 1, L-02: a network's DNS could send one
    to an outside server and back to this PC, past the Host and Origin checks; nothing of the studio uses one)"""
    return h in _LOCAL


@app.before_request
def _this_pc_only():
    """the page answers ONLY to itself: a Host other than localhost / 127.0.0.1 / [::1] (DNS rebinding) and any POST / DELETE
    sent by another web site (a page open in the member's browser could otherwise save a "consented" cloned voice from a file
    it picks, or start the 6 GB setup download) are refused. Scripts on this PC (no Origin header) still work.
    Since 2026-11-22 (security report 1, H-03 + L-01): another web site's GET / HEAD / OPTIONS is refused too (an <img> of
    /api/gta6 started the GTA 6 refreshes; one of a %5C id made Windows open a network share and send it the member's login
    hash) - only its link to a page of the studio opens that page (a top-level navigation, never in a frame, never /api/ or a
    file); and a URL whose id holds a backslash answers 404 before any route looks at the disk (no real id has one)."""
    host, port = _hostport(request.host)
    if not _is_local(host):
        return jsonify(error="This studio only answers on http://localhost:8765"), 403
    if any(isinstance(v, str) and "\\" in v for v in (request.view_args or {}).values()):
        abort(404)
    site = request.headers.get("Sec-Fetch-Site", "")
    if request.method in ("GET", "HEAD", "OPTIONS"):
        if site in _SITE_OK:
            return None
        if (request.method == "GET" and request.headers.get("Sec-Fetch-Mode") == "navigate"
                and request.headers.get("Sec-Fetch-Dest") == "document" and not request.path.startswith(_NOT_PAGES)):
            return None                                     # a link on another site to the studio's page: the page opens
        return jsonify(error="Refused: this request came from another web site"), 403
    if site not in _SITE_OK:
        return jsonify(error="Refused: this request came from another web site"), 403
    src = request.headers.get("Origin") or request.headers.get("Referer")
    if src is not None:
        from urllib.parse import urlparse
        try:
            u = urlparse(src)
            ok = u.scheme in ("http", "https") and _is_local((u.hostname or "").lower()) and (u.port or 80) == port
        except ValueError:
            ok = False
        if not ok:
            return jsonify(error="Refused: this request came from another web site"), 403
    return None


_CSP = "frame-ancestors 'self'; object-src 'none'; base-uri 'self'"
_MEDIA_PAGES = {"text/html", "application/xhtml+xml", "image/svg+xml", "text/xml", "application/xml", "text/javascript",
                "application/javascript", "application/x-javascript", "application/ecmascript", "text/ecmascript"}
_MEDIA_PLAYS = ("video/", "audio/")   # never in the sandbox: the browser's own player page of a video / sound opened in its own tab
#                                       loads the file AGAIN - sandboxed, that page has no origin, its request came "from another
#                                       web site" and was refused: the Autopilot Watch link and a typed /media URL played nothing
#                                       (review of security report 1, 2026-11-23). A video or a sound runs no script (nosniff)


@app.after_request
def _answer_headers(resp):
    """every answer: pages and their scripts always reload after an update (a stale tab kept the old buttons: "New script did
    nothing"). Since 2026-11-22 (security report 1, M-02): the browser never guesses a type (nosniff - the types are pinned at the
    top of this file), no other web site shows the studio in a frame (a hidden frame could make the member click Install or Send:
    SAMEORIGIN, as /ideation and the assistant page frame the studio's own pages), and a project's file (/media) opens in a
    sandbox (no script, no studio origin) - an HTML / SVG / XML / script file there downloads instead of opening as a page; a
    video or a sound (_MEDIA_PLAYS) stays out of the sandbox, or its own tab never plays it (tools/media_tab_selftest.py)"""
    if resp.mimetype in ("text/html", "application/javascript", "text/javascript", "text/css") or request.path.startswith("/static/i18n/"):
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"     # + the interface texts (app/static/i18n/*.json)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    mt = (resp.mimetype or "").lower()                 # (a 206 range and a 304 of a video keep its type: never sandboxed either)
    if not request.path.startswith("/media/") or mt.startswith(_MEDIA_PLAYS):
        resp.headers["Content-Security-Policy"] = _CSP
        return resp
    resp.headers["Content-Security-Policy"] = "sandbox; " + _CSP
    if resp.status_code < 400 and (mt in _MEDIA_PAGES or mt.endswith("+xml")):
        cd = resp.headers.get("Content-Disposition", "")              # send_file's "inline; filename=..." keeps its file name
        resp.headers["Content-Disposition"] = ("attachment" + cd[len("inline"):] if cd.startswith("inline")
                                               else cd if cd.startswith("attachment") else "attachment")
    return resp


# ------------------------------------------------------------------ the 48-hour update rule (rona_license.update_gate, 2026-11-15)
# A copy that could not update for 48 hours (after a day of warning): the studio starts no NEW work (the endpoints in WORK answer
# 423 with the reason) until the update is in. Everything else stays: the member's projects, the Premiere / CapCut exports, the
# settings, the bug report, Restart (OPEN). GET never stops. jobs.UPDATE["g"] is the decision of `rona_license.py gate` run as a
# subprocess (the code on disk decides: a pushed fix applies without a restart); None = unknown = never stopped.
WORK = {  # new work: refused while the rule stops this copy
    "upload", "podcast_new", "shorts_new", "stickman_new", "doc3d_new", "headcast_new", "reaper_new", "style_train", "resume",
    "approve", "replace",
    "scripts.new_request", "scripts.make_voice", "scripts.to_video",
    "niche.search", "niche.analyze", "niche.ideas", "niche.clone", "niche.saturation", "niche.comments", "niche.board_score",
    "niche.board_baseline", "niche.to_scripts",
    "feeds.feed_add", "feeds.feed_refresh",
    "start.start_find", "start.start_save", "start.start_box_feed",
    "gta6.gta6_resolve", "gta6.gta6_write", "gta6.gta6_heat_refresh", "gta6.gta6_lab_search", "gta6.gta6_lab_trend",
    "gta6.gta6_lab_check", "gta6.gta6_lab_write", "gta6.gta6_news_refresh", "gta6.gta6_news_write", "gta6.gta6_pack_download",
    "gta6.gta6_gameplay_add", "gta6.gta6_gameplay_link", "gta6.gta6_capture_find", "gta6.gta6_feed", "gta6.gta6_hunt_refresh",
    "gta6.gta6_pack_rockstar",                                       # (2026-11-16: Get it from Rockstar - a 14 GB download)
    "gta6.gta6_fill",                                                # (V5.1: Fill my shots - Claude's fill = new YouTube work)
    "autopilot.setup", "autopilot.track", "autopilot.channel_add", "autopilot.thumbs_now", "autopilot.retry",
    "autopilot.voice_upload", "autopilot.make_idea",
    "voices.youtube_check", "voices.fish_upload", "voices.add", "voices.preview", "voices.setup_start",
    "thumbnail.reaper",
    "reapchannel.analyze",                                            # (Analyze the channel / again / Analyze first: new YouTube work)
    "animbuilder.index_now", "animbuilder.save", "animbuilder.style_reel",
    "fastexport.start", "cloudexport.cloud_start",                   # (they render new work - Premiere / CapCut stay open)
    "editor.render",                                                  # (the Editor window's Render button: a render on this PC)
    "addons.export", "addons.submit",
    "live.live_start", "live.live_resume", "live.live_cut",          # (V5.1) Live Clip Watcher / GTA 6 Stream Farm: a recording starts
    "hunt.hunt_on", "hunt.hunt_check",                              # (V5.1) Live now (studio/livehunt.py): the hunter starts / checks
    "aplink.link",                                                   # (Link your channel: a YouTube read + the tracker's first step, as autopilot.setup)
    "nichereverse.start", "nichereverse.write",                      # (Niche blueprint: a run reads YouTube; Write the script = a request)
}
OPEN = {  # always allowed (the member's existing work, the update itself, settings, help)
    "editor.note_add", "editor.note_delete", "editor.approval", "editor.own_add", "editor.own_clear",      # (the Editor window: the member's own notes on a shot + their approval of the timeline)
    "editor.open_app", "editor.shortcut_set",                        # (the Editor tab opens its window; the Editor's desktop icon)
    "editor.autostart_set",                                          # (the Editor + Niche windows open when Claude starts: the member's setting)
    "editor.show_set",                                               # (python -m app.editor open <slug>: an open Editor window shows that video)
    "thumbapp.open_app", "thumbapp.version_put", "thumbapp.upload", "thumbapp.import_", "thumbapp.req_new", "thumbapp.export",
    "thumbapp.projects_new", "thumbapp.versions", "thumbapp.version_del",   # (the Thumbnail Studio: the member's own pictures + files on this PC - never new work)
    "nicheapp.open_app",                                             # (the Niche window opens its own window on this PC - never new work)
    "reaperapp.open_reaper", "apps.open_app",                        # (the Channel Reaper window + the app switcher / HOME's launcher row open a window on this PC - never new work)
    "settings_post", "download_proxy", "adspower_proxies", "cancel", "shorts_style_rename", "shorts_style_delete", "style_install",
    "api_restart", "api_update_seen",
    "addons.install", "addons.review",
    "aibroll.pick", "aibroll.upload", "aibroll.skip", "aibroll.clear",
    "animbuilder.mine", "animbuilder.draft", "animbuilder.live", "animbuilder.style_rename", "animbuilder.style_delete",
    "autopilot.on", "autopilot.tracking", "autopilot.channel_remove", "autopilot.channel_tracking", "autopilot.channel_use",
    "autopilot.studio_upload", "autopilot.studio_forget", "autopilot.notes", "autopilot.posted", "autopilot.dismiss",
    "autopilot.alerts_seen", "autopilot.unmake_idea",
    "bugreport.preview", "bugreport.send",
    "reapchannel.remove", "reapchannel.save_format",                  # (a stopped request's Remove; an already written format saved)
    "capcut.start", "capcut.show",
    "cloudexport.cloud_stop", "cloudexport.keys_post",
    "fastexport.show",
    "feeds.feed_remove", "feeds.feed_save", "feeds.feed_unsave", "feeds.feed_hide",
    "gemkeys.gemini_post",
    "gta6.gta6_notes", "gta6.gta6_lab_dismiss", "gta6.gta6_capture_consent", "gta6.gta6_gameplay_remove",
    "gta6.gta6_consent",                                             # (V5.1: the member's switch - its on starts no fill under the rule)
    "niche.auto_check", "niche.comments_forget", "niche.board_create", "niche.board_add", "niche.board_import",
    "niche.board_verdict", "niche.board_status", "niche.board_result", "niche.board_remove", "niche.cancel",
    "premiere.start", "premiere.show",
    "proxy_login.proxy_login",
    "scripts.auto_check", "scripts.cancel_request", "scripts.remove_catalog", "scripts.save_edit", "scripts.remove_script",
    "scripts.upload_voice",
    "start.start_unbox",
    "thumbnail.upload", "thumbnail.frame", "thumbnail.reaper_use",
    "videopost.settings_post", "videopost.mark", "videopost.answers_post", "videopost.want",   # (Post on YouTube: the posting time, "scheduled" / the link, the member's answers, the queue for their own Claude - the studio uploads nothing)
    "voices.fish_account_confirm", "voices.fish_account_forget", "voices.fish_remove", "voices.delete",
    "whatsnew.seen",
    "smartlib.settings", "smartlib.niche",                            # (Smart finder: its settings + a past video's niche)
    "footage.settings",                                               # (Footage: the member's licence + matching choices)
    "switches.save", "switches.job_set",                             # (the image engine's parts: this PC's on / off, a video's own offs)
    "mix.save", "mix.job_set", "mix.told",                            # (Clips and photos: the member's lasting mix, a waiting video's own, the first-video note seen)
    "live.live_stop", "live.live_remove",                            # (V5.1 Live Clip Watcher: Stop = the hand-off; an ended recording)
    "live.live_memory", "live.live_idea_pin", "live.live_idea_show", "live.live_idea_remove",   # (the GTA 6 Stream Farm's clip memory)
    "hunt.hunt_add", "hunt.hunt_remove", "hunt.hunt_unhide", "hunt.hunt_mark", "hunt.hunt_settings",   # (Live now: the member's own list)
    "aplink.later", "aplink.unlink", "aplink.look",                  # (Link your channel: the small line, Unlink, the style + voice saved)
    "aiassist.import_export", "aiassist.forget", "aiassist.lesson",  # (the AI assistant tab: a Studio table read here, its Forget, a hidden lesson)
    "ri.forget", "ri.undo",                                         # (the Reaper Intelligence tab: forget / undo a taste line)
    "nichereverse.skip",                                             # (Niche blueprint: an idea marked Not for me)
}
_UPD = {"head": None, "at": 0.0, "net_at": 0.0, "early_at": 0.0}


def _day(ts):
    try:
        return time.strftime("%Y-%m-%d", time.localtime(float(ts)))
    except (TypeError, ValueError, OverflowError, OSError):
        return "?"


def _update_public(g):
    """what the page's bar needs (GET /api/version "update"): ok / paused (the yellow bar) / stopped (the red bar)"""
    st = g.get("state") if isinstance(g, dict) else None
    if st not in ("paused", "warn", "off", "running", "stopped"):
        return {"state": "ok"}
    num = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else None      # noqa: E731
    files = [f for f in (g.get("files") or []) if isinstance(f, str)][:3]
    if st == "stopped":
        return {"state": "stopped", "since": num(g.get("since")), "reason": g.get("reason"), "files": files, "clock": bool(g.get("clock"))}
    return {"state": "paused", "last_ok": num(g.get("last_ok")), "since": num(g.get("since")), "stop_at": num(g.get("stop_at")),
            "reason": g.get("reason"), "files": files, "clock": bool(g.get("clock"))}


def _lifted(head, g):
    """HEAD moved since the stop was decided: lifted only when the new HEAD holds what the stop is about - the floor, or for the
    fetch rule a newer main this PC downloaded (2026-11-15 review: a commit of one's own on top lifted every stop until the next
    decision). Cached per HEAD; git failing = lifted (the hook fails open)"""
    c = _UPD.setdefault("lift", {})
    key = (head, g.get("floor"), g.get("track"))
    if key in c:
        return c[key]
    import rona_license as YL
    root = jobs.ROOT
    if g.get("rule") == "fetch":
        cur = YL._ref_sha(root, str(g.get("track_ref") or "refs/remotes/origin/main"))
        target = cur if cur and cur != g.get("track") else None
    else:
        target = g.get("floor")
    if not head or not isinstance(target, str) or not re.fullmatch(r"[0-9a-f]{40,64}", target):
        res = not target and g.get("rule") != "fetch" and not g.get("floor")
    else:
        a = YL._is_anc(root, target, head)
        res = True if a is None else a
    if len(c) > 50:
        c.clear()
    c[key] = res
    return res


@app.before_request
def _update_gate():
    """registered after _this_pc_only, before _count_in: new work is refused while the 48-hour rule stops this copy (fails open)"""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    g = jobs.UPDATE.get("g")
    if not isinstance(g, dict) or g.get("state") != "stopped":
        return None
    try:
        h = _git_head()
        if h != _UPD.get("head") and _lifted(h, g):             # it updated meanwhile: the old decision no longer holds
            return None
    except Exception:                                           # noqa: BLE001
        return None
    if request.endpoint not in WORK:
        return None
    from app.i18n import T
    msg = T("update.stop", date=_day(g.get("since")))
    return jsonify(error=msg, update=_update_public(g), state={"state": "error", "error": msg, "refused": True}), 423


_INFLIGHT, _INFLIGHT_LOCK = {"n": 0, "up": 0}, threading.Lock()   # POST / DELETE requests being answered now; "up" = file uploads


@app.before_request
def _count_in():
    """registered after _this_pc_only: a refused request is never counted. A restart is refused while a file upload comes in
    (minutes for a podcast) and waits a few seconds for the other requests"""
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.path != "/api/restart":
        up = request.mimetype == "multipart/form-data" or (request.content_length or 0) > 1_000_000
        with _INFLIGHT_LOCK:
            _INFLIGHT["n"] += 1
            _INFLIGHT["up"] += up
        g.rona_counted = (True, up)


@app.teardown_request
def _count_out(exc=None):
    c = g.pop("rona_counted", None)
    if c:
        with _INFLIGHT_LOCK:
            _INFLIGHT["n"] -= 1
            _INFLIGHT["up"] -= c[1]

app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024 * 1024        # podcasts are big (1080p hour = 2-4 GB)
jobs.load_all()
from app.scripts_api import bp as _scripts_bp      # Script Reaper page + API (/scripts)
app.register_blueprint(_scripts_bp)
from app.niche_api import bp as _niche_bp          # Niche Finder page + API (/niche)
app.register_blueprint(_niche_bp)
from app.nichereverse_api import bp as _nichereverse_bp   # Niche Finder -> 3 · Niche blueprint (BETA, locked: flags.reverse())
app.register_blueprint(_nichereverse_bp)
from app.addons_api import bp as _addons_bp        # Add-ons market page + API (/addons)
app.register_blueprint(_addons_bp)
from app.whatsnew_api import bp as _whatsnew_bp    # What's new popup after an update
app.register_blueprint(_whatsnew_bp)
from app.voices_api import bp as _voices_bp        # My voices: cloned voices (consent, upload / record, preview, setup)
app.register_blueprint(_voices_bp)
from app.igstyles_api import bp as _igstyles_bp    # Instagram styles tab: GET /api/igstyles (library/style_pack/ig_*, group "instagram")
app.register_blueprint(_igstyles_bp)
from app.reapchannel_api import bp as _reapch_bp   # Video Reaper - whole channel: the picked videos + device montages
app.register_blueprint(_reapch_bp)
from app.ideation_api import bp as _ideation_bp    # Ideation tab (/ideation: Niche Finder -> Script Reaper -> My voices) + /voices
app.register_blueprint(_ideation_bp)
from app.feeds_api import bp as _feeds_bp          # My feeds (Ideation step 4: /feeds) - up to 5 niche algorithms
app.register_blueprint(_feeds_bp)
from app.start_api import bp as _start_bp          # Don't know where to start (Ideation step 0: /start) - niches breaking out this week
app.register_blueprint(_start_bp)
from app.gta6_api import bp as _gta6_bp            # GTA 6 Farm (/gta6): launch calendar, GTA 6 formats, official footage pack, gameplay, news
app.register_blueprint(_gta6_bp)
from app.autopilot_api import bp as _autopilot_bp  # Channel Autopilot (Ideation: /autopilot) - idea -> script -> voice -> render, 1-2 a day
app.register_blueprint(_autopilot_bp)
from app.aplink_api import bp as _aplink_bp        # HOME -> Link your channel (BETA): the channel + where it is signed in + the posting choices
app.register_blueprint(_aplink_bp)
from app.aiassist_api import bp as _aiassist_bp    # the AI assistant (BETA, released 2026-11-25: studio/flags.py assistant(); 404 where it is off)
app.register_blueprint(_aiassist_bp)
from app.ri_api import bp as _ri_bp                # the Reaper Intelligence tab (/api/ri): what Rona Studio remembers (taste), niche studies, forget / undo a taste line
app.register_blueprint(_ri_bp)
from app.premiere_api import bp as _premiere_bp    # My videos -> Download for Premiere Pro (studio/premiere.py)
app.register_blueprint(_premiere_bp)
from app.capcut_api import bp as _capcut_bp        # My videos -> Open in CapCut (studio/capcut.py: a CapCut desktop project on this PC)
app.register_blueprint(_capcut_bp)
from app.thumbnail_api import bp as _thumb_bp      # My videos / Autopilot ready card -> Thumbnail (studio/thumbnail.py: Arena prompt, frame)
app.register_blueprint(_thumb_bp)
from app.videopost_api import bp as _vpost_bp      # My videos / Autopilot ready card -> Post on YouTube (studio/videopost.py: the checklist + the upload queue)
app.register_blueprint(_vpost_bp)
from app.animbuilder_api import bp as _anim_bp     # Animation Builder tab (#anim): every animation + preview -> tick -> colours -> Save a style
app.register_blueprint(_anim_bp)
from app.proxy_login_api import bp as _pxlogin_bp  # Download proxies -> a proxy's own YouTube login, dropped by the member (never via a chat)
app.register_blueprint(_pxlogin_bp)
from app.gemkeys_api import bp as _gemkeys_bp      # the Gemini keys box under Download proxies: several keys, masked (studio/gemkeys.py)
app.register_blueprint(_gemkeys_bp)
from app.fastexport_api import bp as _fast_bp      # My videos -> an edit that is ready -> Fast export to Premiere (studio/fastexport.py)
app.register_blueprint(_fast_bp)
from app.cloudexport_api import bp as _cloud_bp    # My videos -> an edit that is ready -> Render on a rented GPU (studio/cloud.py) + its keys box
app.register_blueprint(_cloud_bp)
from app.aibroll_api import bp as _aibroll_bp      # My videos -> a request with AI images in some B-roll (beta): prompts + drop zones
app.register_blueprint(_aibroll_bp)
from app.chapters_api import bp as _chap_bp       # My videos -> Copy chapters (studio/chapters.py: YouTube chapters on the real voice)
app.register_blueprint(_chap_bp)
from app.bugreport_api import bp as _bug_bp         # the bug button: a member's bug report -> Rona's private bug inbox
app.register_blueprint(_bug_bp)
from app.smartlib_api import bp as _smartlib_bp    # HOME -> Smart finder: own clip library + the niche line (X/10 if open lib off)
app.register_blueprint(_smartlib_bp)
from app.footage_api import bp as _footage_bp      # HOME -> Footage: the member's lasting licence + matching choices
app.register_blueprint(_footage_bp)
from app.mix_api import bp as _mix_bp              # HOME -> Clips and photos: the member's lasting mix + a waiting video's own (studio/mix.py)
app.register_blueprint(_mix_bp)
from app.switches_api import bp as _switches_bp    # the image engine's parts on / off: this PC's (studio/switches.py) + a video's own offs
app.register_blueprint(_switches_bp)
from app.livewatch_api import bp as _live_bp       # (V5.1) Live Clip Watcher (Stream -> Watch live) + GTA 6 Stream Farm (GTA 6 Farm)
app.register_blueprint(_live_bp)
from app.livehunt_api import bp as _hunt_bp       # (V5.1) Live now = the livestream hunter: which streamers of the list are live (no Twitch app)
app.register_blueprint(_hunt_bp)
from app.membership_api import bp as _member_bp   # (2026-12-01) GET /api/membership: HOME's + the Editor window's MEMBERSHIP ENDING banner
app.register_blueprint(_member_bp)
from app.thumbapp_api import bp as _thumbapp_bp   # (2026-12-08) the Thumbnail Studio (/thumbapp): a layered thumbnail editor, Export = the video's thumbnail
app.register_blueprint(_thumbapp_bp)
from app.nicheapp_api import bp as _nicheapp_bp   # (2026-12-01) the Niche window (/nicheapp): the board's files-only reads + its own window
app.register_blueprint(_nicheapp_bp)
from app.reaperapp_api import bp as _reaperapp_bp, apps_bp as _apps_bp   # (2026-12-08) the Channel Reaper window (/reaperapp) + POST /api/apps/open (the app switcher)
app.register_blueprint(_reaperapp_bp)
app.register_blueprint(_apps_bp)
from app.editor_api import bp as _editor_bp       # the Editor window (/editor): one video's timeline before the render, notes for Claude, Approve
app.register_blueprint(_editor_bp)


def get(jid):
    j = jobs.JOBS.get(jid)
    if not j:
        abort(404)
    return j


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/mode")
def mode():
    try:                                                # the Video Reaper's "about X min to analyse": GPU (CUDA) or CPU rate
        from studio.reapchannel import an_device
        gpu = an_device() == "cuda"
    except Exception:
        gpu = False
    return jsonify(claude=jobs.CLAUDE_MODE, folder=jobs.ROOT, gpu=gpu)


@app.get("/api/settings")
def settings_get():
    """the studio's own settings (studio_settings.json, this PC only): the interface language the member picked (app/i18n.py)"""
    from app import i18n as I18N
    return jsonify(I18N.public())


@app.post("/api/settings")
def settings_post():
    """{"lang": "de" | null, "lang_suggested": true} - the page's language picker (app/static/i18n.js)"""
    from app import i18n as I18N
    out, err = I18N.change(request.get_json(silent=True))
    return (jsonify(error=err), 400) if err else jsonify(out)


@app.get("/api/styles")
def styles():
    from studio import styles as S
    return jsonify(S.public_view())


@app.get("/api/voicebox")
def voicebox():
    profiles = jobs.voicebox_profiles()
    return jsonify(running=profiles is not None, profiles=profiles or [])


def _same_page():
    """POSTs that change the proxies: only this page (no other website, no form post)"""
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or not request.is_json:
        abort(403)
    return request.get_json(silent=True) or {}


@app.route("/api/proxy", methods=["GET", "POST"])
def download_proxy():
    """Download proxies (optional, at the top of HOME): GET = the saved ones, masked, + the lanes; POST {"urls": "<one per line>"} saves the
    list (masked lines keep their saved proxy, "" removes all), {"url": ...} saves the single RONA_PROXY, {"test": true} =
    studio.netproxy.test() (a line per lane), {"test": true, "key": <a proxy's key from GET>} = that one proxy (its box's Test
    button; 409 + the fresh list when it is not saved any more). The password only ever lands in .env, never in an answer."""
    from studio import netproxy as NP
    if request.method == "POST":
        d = _same_page()
        if d.get("test"):
            k = str(d.get("key") or "")[:64]
            if k:
                r = NP.test(say=None, key=k)
                if r.get("missing"):
                    return jsonify({**NP.status(), **NP.lanes_status(), "error": r["verdict"]}), 409
                return jsonify(r)
            return jsonify(NP.test(say=None))
        if "web_only" in d:                               # the tick: the footage step's other web traffic only through the proxies
            NP.set_web(bool(d["web_only"]))
            return jsonify({**NP.status(), **NP.lanes_status()})
        try:
            if "urls" in d:
                NP.save_list(str(d["urls"] or ""))
            elif "url" in d:
                NP.save(str(d["url"] or ""))
            else:
                return jsonify(error="Paste your proxy first"), 400
        except ValueError as e:
            return jsonify(error=str(e)), 400
    return jsonify({**NP.status(), **NP.lanes_status()})


@app.route("/api/proxy/adspower", methods=["GET", "POST"])
def adspower_proxies():
    """Import from AdsPower (the Download proxies box): GET = AdsPower's profiles with their proxy masked (or why AdsPower can't be read);
    POST {"use": [profile ids]} = those proxies become lanes. Proxies only - the page never takes a profile's cookies or logins."""
    from studio import adspower as AP
    if request.method == "POST":
        d = _same_page()
        ids = d.get("use") if isinstance(d.get("use"), list) else []
        return jsonify(AP.use([str(i)[:64] for i in ids][:200]))
    return jsonify(AP.view())


@app.post("/api/upload")
def upload():
    """HOME's Send (the Style catalog request): the options and checks of app/reqopts.py - the very ones `python -m app.status new`
    runs from the chat (chat first, 2026-11-23) - then jobs.new_job"""
    from app import reqopts as RQ
    try:
        req = RQ.catalog(request.form.get)
    except RQ.Refused as e:
        return jsonify(error=e.msg), e.status
    if req["script"]:                                   # voice-over comes from the voice picked, inside the pipeline
        j = jobs.new_job(req["title"] or RQ.title_of(req["script"]), "script.txt", None, req["opts"], script=req["script"])
        return jsonify(jobs.view(j, True))                # (no title typed: the script's own - its '# ' heading or first sentence)
    f = request.files.get("audio")
    if not f:
        return jsonify(error="No audio file"), 400
    j = jobs.new_job(req["title"], f.filename, f.read(), req["opts"])
    return jsonify(jobs.view(j, True))


@app.get("/api/jobs")
def list_jobs():
    jobs.sync_disk()
    return jsonify([jobs.view(j) for j in sorted(jobs.JOBS.values(), key=lambda x: -x["created"])])


@app.get("/api/jobs/<jid>")
def job(jid):
    jobs.sync_disk()
    return jsonify(jobs.view(get(jid), True))


@app.get("/api/jobs/<jid>/shots")
def shots(jid):
    return jsonify(jobs.shots_view(get(jid)))


@app.post("/api/jobs/<jid>/approve")
def approve(jid):
    jobs.RT[jid]["action"] = {"type": "approve"}; jobs.RT[jid]["review"].set()
    return jsonify(ok=True)


@app.post("/api/jobs/<jid>/replace")
def replace(jid):
    ids = request.get_json(force=True).get("ids", [])
    if not ids:
        return jsonify(error="Select clips first"), 400
    jobs.RT[jid]["action"] = {"type": "replace", "ids": ids}; jobs.RT[jid]["review"].set()
    return jsonify(ok=True)


@app.post("/api/jobs/<jid>/cancel")
def cancel(jid):
    j = get(jid); j["cancel"] = True
    jobs.RT[jid]["review"].set()
    return jsonify(ok=True)


@app.post("/api/jobs/<jid>/resume")
def resume(jid):
    """My videos' Resume (2026-11-27, the owner's fix: the stops told the member to press Resume and no page button did it -
    index.html vidAgain draws it): a STOPPED request the studio page makes itself (error / interrupted / cancelled) - the stages that
    ran or failed go back to pending and the page's pipeline carries on (the stages that are done are skipped). Refused with {error,
    code}, never queued: an Autopilot video ("autopilot": Autopilot's own Try again knows whether to keep the plan and footage or start
    over - studio.autopilot.retry), a request made in the chat or another desk's ("chat": Claude carries it on) and one that has not
    stopped ("not_stopped")"""
    j = get(jid)
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if o.get("autopilot") or o.get("runner") == "autopilot":
        return jsonify(error="This is an Autopilot video: press Try again on its card in Autopilot", code="autopilot"), 409
    if o.get("runner") == "claude" or j.get("kind"):
        return jsonify(error="This video is made in the chat: ask Claude to carry on with it"
                       + ("" if j.get("kind") else f" - say: make my video {j.get('slug')}"), code="chat"), 409
    if j.get("status") not in ("interrupted", "error", "cancelled"):
        return jsonify(error="This video has not stopped - there is nothing to resume", code="not_stopped"), 409
    for k, st in j["stages"].items():
        if st["status"] in ("running", "error"):
            st["status"] = "pending"
    jobs.enqueue(jid)
    return jsonify(ok=True)


@app.get("/api/clipstyles")
def clipstyles():
    """Podcast Reaper: clip styles for shorts / the intro: built-in (group "builtin"), the 16 Clipper styles (group "clipper") and the
    member's reaped clipper styles (group "user", YOUR STYLE) - each {id, name, niche, tagline, user, group, number, preview, poster}"""
    import importlib
    from studio import clipstyles as C
    importlib.reload(C)                                 # the running page sees new / renamed styles without a restart
    return jsonify([{k: s.get(k) for k in ("id", "name", "niche", "tagline", "user", "group", "number", "length", "aspect", "variants", "needs", "when")}
                    | {"user": bool(s.get("user")), "preview": _clip_preview(s), "poster": _clip_preview(s, "jpg")} for s in C.available()
                    if s.get("id") not in PICKER_HIDDEN])


# older built-in podcast looks Rona retired from the picker (2026-10-23); they still build for old requests, and "pop" stays the 16:9 intro fallback
PICKER_HIDDEN = {"pop", "karaoke", "podpro", "reactcut"}


def _clip_preview(s, ext="mp4"):
    if s.get("user"):
        from studio import user_styles as U
        f = U.path(s["id"], "preview.mp4" if ext == "mp4" else "poster.jpg")
        return f"/user_styles/{s['id']}/{os.path.basename(f)}" if os.path.exists(f) else None
    f = os.path.join(app.static_folder, "clipstyles", f"{s['id']}.{ext}")
    return f"/static/clipstyles/{s['id']}.{ext}" if os.path.exists(f) else None


@app.post("/api/podcast")
def podcast_new():
    """Podcast Reaper: save the podcast video + what the member wants; Claude picks the moments and edits them (python -m app.podcast).
    Source = an upload ("video") OR a link ("link": a YouTube video / podcast episode): the request is saved at once with status
    "downloading" and the episode downloads in the background into projects/<slug>/podcast.mp4 (app.podcast.download, studio.linkdl:
    <= 1080p h264, the YouTube lock, disk check first; progress on the request card = stages.upload), then it is a normal request."""
    from app import podcast as PC
    stream = (request.form.get("source_type") or request.form.get("mode") or "").strip().lower() == "stream"   # the "Stream" sub-tab
    live = stream and (request.form.get("source") or "").strip().lower() == "live"     # (V5.1) Watch live: the Live Clip Watcher
    if live:
        bad = _live_check()
        if bad:
            return bad
    vids = [x for x in request.files.getlist("video") if x and x.filename] if not live else []
    f = vids[0] if vids else request.files.get("video")
    links = [x.strip() for x in request.form.getlist("link") if x and x.strip()]
    link = links[0] if links else (request.form.get("link") or "").strip()
    if (not f or not f.filename) and not link and not live:
        return jsonify(error="Upload your stream (or paste its link)" if stream else "Upload your podcast video or paste its link"), 400
    if stream and max(len(vids), len(links)) > 5:      # the page's limit, checked again here (a direct POST could queue any number)
        return jsonify(error="Up to 5 streams per request (Score Ladder: 3-5 streams with the same bit)"), 400
    if (not f or not f.filename) and not live:
        from studio import linkdl
        link, bad = linkdl.check(link)
        if bad:
            return jsonify(error=bad), 400
        extra = []
        for x in links[1:] if stream else []:
            x2, bad = linkdl.check(x)
            if bad:
                return jsonify(error=f"Stream {len(extra) + 2}: {bad}"), 400
            extra.append(x2)
        if any(linkdl.is_youtube(x) for x in [link] + extra):
            try:
                linkdl._block_check()
            except linkdl.LinkError as e:
                return jsonify(error=str(e)), 400
        free = __import__("shutil").disk_usage(jobs.PROJ).free / 1e9
        if free < 3:
            return jsonify(error=f"Only {free:.1f} GB free on this PC - free some disk space before downloading " + ("a stream" if stream else "an episode")), 400
    sopts = {}
    if stream:                                          # research/stream_clips/LESSONS.md section 5
        from studio.streamclips import hms
        wa, wb = (request.form.get("window_from") or "").strip(), (request.form.get("window_to") or "").strip()
        if (request.form.get("window") or "").strip() and not (wa or wb):
            wa, _, wb = request.form.get("window").strip().partition("-")
        win = None
        if live:                                        # (a live watch records everything: no window, the chat is read live)
            wa = wb = ""
        if wa or wb:
            import math, re as _re
            if not all(_re.match(r"^\d+(:\d{1,2}){0,2}(\.\d+)?$", x.strip()) for x in (wa, wb) if x):
                return jsonify(error="Write the part of the stream as hh:mm:ss (for example 1:02:30 to 1:20:00)"), 400
            try:
                win = [hms(wa), hms(wb)]
            except ValueError:
                return jsonify(error="Write the part of the stream as hh:mm:ss (for example 1:02:30 to 1:20:00)"), 400
            if None in win:
                return jsonify(error="Give both the start and the end of the part you want clipped (hh:mm:ss), or leave both empty"), 400
            if not all(math.isfinite(x) for x in win) or win[0] < 0 or win[1] - win[0] < 10:
                return jsonify(error="The part of the stream must end after it starts (at least 10 seconds)"), 400
        stype = (request.form.get("stream_type") or "irl").strip().lower()
        if stype not in ("irl", "chatting", "gaming_cam", "gaming"):
            stype = "irl"
        crew = [c.strip()[:30] for c in (request.form.get("crew") or "").split(",") if c.strip()][:6]
        chat = "" if live else (request.form.get("chat") or "").strip().lower()
        cf0 = None if live else request.files.get("chat_file")
        n_src = len(vids) if (f and f.filename) else len(links)
        if chat == "replay" and ((f and f.filename) or not linkdl_is_youtube(link)):
            return jsonify(error="Chat replay works with a YouTube VOD link only - for Twitch, Kick or an upload, upload your chat file "
                                 "(or pick No chat)"), 400
        if chat == "file" and not (cf0 and cf0.filename):
            return jsonify(error="Choose your chat file, or pick No chat"), 400
        st_ids = list(dict.fromkeys(s_ for s_ in request.form.getlist("clip_styles") if s_))
        if any(s_.split(":")[0] == "stream_ladder" for s_ in st_ids) and n_src < 3:
            return jsonify(error="Score Ladder needs 3-5 streams with the same bit (smallest number first) - add more streams, or untick it"), 400
        sopts = {"source_type": "stream", "mode": "stream", "window": win, "stream_type": stype,
                 "cast": {"you": (request.form.get("you") or "").strip()[:30], "crew": crew},
                 "chat": chat if chat in ("replay", "file") else None, "chat_names": request.form.get("chat_names") == "on",
                 "strip_music": request.form.get("strip_music") == "on"}
        if (not f or not f.filename) and len(links) > 1:
            sopts["extra_links"] = extra
    intro = request.form.get("intro") == "on"
    try:
        shorts = max(0, min(10, int(request.form.get("shorts", "0") or 0)))
    except ValueError:
        shorts = 0
    styles = list(dict.fromkeys(s for s in request.form.getlist("clip_styles") if s)) or [request.form.get("clip_style") or "pop"]
    # no cap on clip styles (Rona 2026-10-23): each style is still edited by its own agent, max 3 at a time - more styles just take longer
    try:
        per_style = max(0, min(10, int(request.form.get("per_style", "") or 0)))
    except ValueError:
        per_style = 0
    if per_style:                                       # V3: several clip styles, N clips in each (parallel agents clip per style)
        shorts = per_style * len(styles)
    if not intro and not shorts:
        return jsonify(error="How many clips? Pick at least one clip per style" if stream else "Ask for an intro, shorts, or both"), 400
    from studio import clipstyles as _CS                # the 16:9 intro needs a style with a wide look (css_wide): the built-in
    ist = request.form.get("intro_style") or ""         # podcast styles. A Clipper / member style ticked first -> the first ticked
    if ist not in _CS.STYLES:                           # built-in one, else Bold Pop (their captions + end card are 9:16 only)
        ist = next((s for s in styles if s in _CS.STYLES), "pop")
    opts = {"intro": intro, "shorts": shorts, "intro_style": ist,
            "clip_style": styles[0], "clip_styles": styles, "per_style": per_style or shorts,
            "podcast": request.form.get("podcast", "").strip()[:60],
            "guest": request.form.get("guest", "").strip()[:60], "notes": request.form.get("notes", "").strip()[:1500],
            "instructions": request.form.get("instructions", "").strip()[:4000], "rules": _rules(), "sfx": _sfx()}
    opts.update(sopts)
    if live:                                            # Watch live: the request exists now (status recording), the watch starts
        return _live_start(opts)
    cf = request.files.get("chat_file")
    cext = (os.path.splitext(cf.filename)[1].lower()[:6] or ".txt") if (stream and cf and cf.filename) else None
    if cext and cext not in (".json", ".jsonl", ".txt", ".csv", ".log"):
        return jsonify(error="The chat file must be a .json, .jsonl, .txt, .csv or .log export"), 400
    if cext:
        opts["chat_file"] = "chat_upload" + cext            # in the request from the start (the download thread never races a later write)
    link_req = not f or not f.filename
    if link_req:                                        # "Paste a link": saved now, downloaded in the background (after the chat file)
        j = PC.new_link_request(request.form.get("title", "").strip()[:80], link, opts, start=False)
    else:
        j = PC.new_request(request.form.get("title", "").strip(), f.filename, f.save, opts,
                           extras=[(x.filename, x.save) for x in vids[1:5]] if stream else None)
    if cext:                                            # the member's chat log (Twitch / Kick have no replay download)
        dst = os.path.join(jobs.PROJ, j["slug"], "chat_upload" + cext); cf.save(dst)
        try:
            from studio import streamclips
            streamclips.import_chat(j["slug"], dst)
        except (SystemExit, Exception) as e:
            print(f"[stream] chat file not read: {e}")
    if link_req:
        PC.start_download(j["slug"])
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


def linkdl_is_youtube(u):
    from studio import linkdl
    return bool(u) and linkdl.is_youtube(u)


def _int(name, lo, hi, default):
    try:
        return max(lo, min(hi, int(request.form.get(name, default) or default)))
    except ValueError:
        return default


def _txt(name, n):
    return (request.form.get(name) or "").strip()[:n]


def _rules():
    """the member's "Your rules" box (every request form) -> options.rules (app/reqopts.py - the chat's `app.status new` the same)"""
    from app.reqopts import rules
    return rules(request.form.get)


def _sfx():
    """the "Sound effects" choice on every request form -> options.sfx (app/reqopts.py: False only for "Without sound effects")"""
    from app.reqopts import sfx
    return sfx(request.form.get)


def _effort():
    """the "Effort" choice on the Style catalog and Video Reaper forms -> options.effort "full" | "fast", or None (no field - HOME's
    box never clicked: nothing saved, a video's effort is decided by itself, a reap's asked once) - app/reqopts.py"""
    from app.reqopts import effort
    return effort(request.form.get)


def _ai_broll():
    """"AI images in some B-roll (beta)" on the Style catalog form -> options.ai_broll: 0 | "few" | "some" (app/reqopts.py)"""
    from app.reqopts import ai_broll
    return ai_broll(request.form.get)


@app.get("/api/sound/estimate")
def sound_estimate():
    """the extra time "With sound effects" costs (studio.sounddesign.estimate): ?kind=long|short|clip|page&seconds=<s or s,s,...>&count=
    &parallel=&guess=1 (the page only assumes that length)&single=1 (one designer whatever the length: a Head Cast / talking-head video,
    as brief makes it) -> {agent, known, about, min, max, text, without, rate, rough}. The request forms show it under the choice."""
    from studio import sounddesign as SDN
    a = request.args
    return jsonify(SDN.estimate(a.get("kind") or "long", (a.get("seconds") or "")[:400] or None, a.get("count") or 1, a.get("parallel") or 1,
                                guess=(a.get("guess") or "") in ("1", "true"), single=(a.get("single") or "") in ("1", "true")))


def _niche_refs(st):
    """the Style catalog's "Make it match your niche" box -> up to 3 YouTube links of the member's niche, a catalog style only
    (app/reqopts.py)"""
    from app.reqopts import niche_refs
    return niche_refs(request.form.get, st)


def _links(name):
    """the http(s) links in a form field - at most 20, each once (app/reqopts.py)"""
    from app.reqopts import links
    return links(request.form.get, name)


VOICES = [("auto", "Clone your voice or choose a built-in voice-over"), ("en-US-AndrewNeural", "Andrew · US male, warm"),
          ("en-US-GuyNeural", "Guy · US male, deep"), ("en-US-ChristopherNeural", "Christopher · US male, news"),
          ("en-US-AriaNeural", "Aria · US female, clear"), ("en-US-JennyNeural", "Jenny · US female, friendly"),
          ("en-GB-RyanNeural", "Ryan · UK male"), ("en-GB-SoniaNeural", "Sonia · UK female"),
          ("fr-FR-HenriNeural", "Henri · French male"), ("fr-FR-DeniseNeural", "Denise · French female"),
          ("es-ES-AlvaroNeural", "Alvaro · Spanish male"), ("de-DE-ConradNeural", "Conrad · German male"),
          ("pt-BR-AntonioNeural", "Antonio · Portuguese (BR) male"), ("own", "My own recording (I upload the audio later)")]


@app.get("/api/voices")
def voices():
    """every voice picker (Shorts Studio, Style catalog script tab, Script Reaper): free edge-tts voices + My voices (the
    member's cloned voices, "clone:<id>", app/voices_api.py) + the member's Voicebox profiles when Voicebox runs. A cloned
    voice is listed ONCE, under My voices: its Voicebox profile (and profiles of deleted voices waiting to be deleted in
    Voicebox) never show under "Voicebox" (that route had no AI-voice tag, and a deleted voice stayed usable).
    "Fish Audio (online, fast)" (studio/voice_fish.py) ONLY when FISH_API_KEY is in .env: My voices' Fish copies + the
    member's OWN Fish account voices (one cached call), "fish:<model id>" - never Fish's public library."""
    from studio import voices as V
    mine = [{"id": "clone:" + v["id"], "name": f"{v['name']} · my voice ({V.LANGS.get(v['language'], v['language'])})", "group": "My voices"}
            for v in V.list_voices()]
    hidden = V.vb_hidden_ids()
    vb = [p for p in ((jobs.voicebox_profiles() if V.vb_status() else None) or [])
          if p.get("name") != "Imported Audio" and str(p.get("id")) not in hidden]   # fast when closed
    try:
        from studio import voice_fish as FISH
        fish = FISH.picker()
    except Exception:                                   # a Fish problem never breaks the voice pickers
        fish = []
    try:
        from studio import voice_ai33 as AI33           # ai33 (online, AI33_API_KEY in .env): its ready-made library voices
        fish += AI33.picker()
    except Exception:                                   # an ai33 problem never breaks the voice pickers
        pass
    return jsonify([{"id": i, "name": n, "group": "Free neural voices" if i not in ("auto", "own") else ""} for i, n in VOICES] + mine
                   + [{"id": "voicebox:" + str(p["id"]), "name": f"{p['name']} · Voicebox", "group": "Voicebox"} for p in vb] + fish)


@app.post("/api/shorts")
def shorts_new():
    """Shorts Studio: a format + idea / script / links (+ a competitor reference); Claude makes the shorts (python -m app.shorts_req)"""
    from app import shorts_req as SR
    fmt = request.form.get("format", "")
    from studio.flags import v35
    if fmt == "stickman" and not v35():                 # V3.5: hidden in V3 (a tab opened before the update still had the card);
        return jsonify(error="Stickman arrives in a later update (V3.5) - pick another format."), 400   # old requests still load
    if fmt not in SR.FORMATS:
        return jsonify(error="Pick a format"), 400
    idea, script, links = _txt("idea", 2000), _txt("script", 8000), _links("links")
    own = request.files.get("audio")                  # "Your voice-over": the member's own recording, or a voice reads the script
    own = own if own and own.filename else None       # (clone:<id> = their cloned voice, studio.voices.shorts_voice)
    voice, verr = SR.voice_choice(_txt("voice", 80), own.filename if own else None, _txt("language", 40) or "English")
    if verr:
        return jsonify(error=verr), 400
    ref = request.files.get("ref")
    if fmt in ("3d", "stickman") and not (idea or script or own):
        return jsonify(error="Write your idea, paste a script or upload your voice-over"), 400
    if fmt == "commentary" and not (idea or links):
        return jsonify(error="Give a topic or paste viral clip links"), 400
    sstyle = _txt("short_style", 60) if fmt == "competitor" else ""   # My short styles: a format saved from an earlier competitor request
    srec = None
    if sstyle:
        from app import short_saved as SV
        err = SV.problem(sstyle)
        if err:
            return jsonify(error=err), 400
        sreq, srec = SV.get(sstyle)
        if not (idea or script or own):
            return jsonify(error="Write the topic of this short (your saved style keeps the format)"), 400
    elif fmt == "competitor":
        if not ((ref and ref.filename) or _links("ref_link")):
            return jsonify(error="Upload your competitor's short or paste its link"), 400
        if not idea:
            return jsonify(error="Describe what you want (your topic / niche)"), 400
    opts = {"idea": idea, "script": script, "links": links, "angle": _txt("angle", 1500), "seconds": ("auto" if (request.form.get("seconds") or "auto") == "auto" else _int("seconds", 10, 90, 30)),   # auto = measured from the niche
            "count": _int("count", 1, 10, 1), "language": _txt("language", 40) or "English", "voice": voice,
            "notes": _txt("notes", 4000), "ref_link": None if sstyle else (_links("ref_link") or [None])[0], "rules": _rules(), "sfx": _sfx()}
    if srec:                                          # no upload, no reverse: Claude replays the saved recipe (app.shorts_req show)
        opts.update(short_style=sstyle, short_style_name=sreq.get("name") or sstyle, engine=srec.get("engine"))
    elif fmt == "competitor":                         # "Save this format as my short style" (on by default): saved after delivery
        from app import short_saved as SV
        # a page from before this option (open while autoupdate restarted the studio) sends no field: on by default, as on the page;
        # "" = the member unticked it
        save = "save_style" not in request.form or (request.form.get("save_style") or "").lower() in ("1", "on", "true", "yes")
        opts["save_style"] = (_txt("save_style_name", 40) or SV.guess_name(idea, opts["ref_link"])) if save else ""
    files = [("ref/ref" + (os.path.splitext(ref.filename)[1].lower() or ".mp4"), ref.save)] if fmt == "competitor" and not sstyle and ref and ref.filename else []
    if own:                                           # the engines copy it into each short (studio.shorts voice / threed "audio")
        opts["own_audio"] = "audio/own_voice" + os.path.splitext(own.filename)[1].lower()
        files.append((opts["own_audio"], own.save))
    title = _txt("title", 80) or (idea.split("\n")[0][:60] if idea else SR.FORMATS[fmt][0])
    j = SR.new_request(fmt, title, opts, files)
    if srec:                                          # the recipe goes WITH the request: deleting the style later never breaks it
        SV.keep_copy(j["slug"], sstyle)
    if script:
        open(os.path.join(jobs.PROJ, j["slug"], "script.txt"), "w", encoding="utf-8").write(script)
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


@app.get("/api/shorts/styles")
def shorts_styles():
    """Shorts Studio step 1 "My short styles": the member's saved competitor formats (user_styles/<id>/, format "shortstyle", ready)
    + "learning" cards = competitor requests that will be saved when Claude finishes them (app/short_saved.py)"""
    from app import short_saved as SV
    return jsonify(styles=SV.cards(), learning=SV.learning())


@app.get("/api/shorts/styles/<sid>/users")
def shorts_style_users(sid):
    """who still uses a saved short style (the page names them in the Delete confirm box): requests being made in it (they finish on
    their own copy) and an Autopilot set to it (it pauses after a delete)"""
    SV = _short_style_or_404(sid)
    return jsonify(SV.users(sid))


def _short_style_or_404(sid):
    from app import short_saved as SV
    if not SV._read(sid):
        abort(404)
    return SV


@app.post("/api/shorts/styles/<sid>/rename")
def shorts_style_rename(sid):
    SV = _short_style_or_404(sid)
    name = re.sub(r"\s+", " ", str((request.get_json(silent=True) or {}).get("name") or "")).strip()[:40]
    if not name:
        return jsonify(error="Give the style a name"), 400
    r = SV.rename(sid, name)
    return jsonify(ok=True, id=sid, name=r["name"])


@app.delete("/api/shorts/styles/<sid>")
def shorts_style_delete(sid):
    """deletes user_styles/<id>/ of a saved SHORT style only (the page asks the member to confirm first, naming the requests and the
    Autopilot that use it); requests made with it keep their videos, one still being made finishes on the copy kept with it
    (projects/<slug>/style.json), an Autopilot set to it pauses with the reason"""
    SV = _short_style_or_404(sid)
    u = SV.users(sid)
    r = SV.delete(sid)
    return jsonify(ok=True, id=sid, name=r.get("name"), users=u)


@app.get("/api/stickman/looks")
def stickman_looks():
    """Stickman Studio (V3.5): the built-in looks (studio/stickman/themes.py, preview reels app/static/styles/stickman_<id>.mp4 when made)
    + the member's cloned looks (user_styles/<id>/theme.json STICKMAN, ready) + the formats. 404 while the V3.5 flag is off."""
    from studio.flags import v35
    if not v35():
        abort(404)
    from studio.stickman import themes as T
    from studio import styles as S
    from app import stickman_req as SQ
    from studio import user_styles as U
    st = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "styles")
    out = []
    for k, th in T.ordered():                             # the owner's reference looks 1-4 first, then the base styles
        mp4 = os.path.exists(os.path.join(st, f"stickman_{k}.mp4"))
        out.append({"id": k, "name": th["name"], "niche": th["niche"], "tagline": S.STICKMAN_TAGS.get(k, th["niche"]), "user": False,
                    "group": th.get("group") or "base", "ref_url": th.get("ref_url"), "ref_title": th.get("ref_title"),
                    "preview": f"/static/styles/stickman_{k}.mp4" if mp4 else None,
                    "poster": f"/static/styles/stickman_{k}.jpg" if os.path.exists(os.path.join(st, f"stickman_{k}.jpg")) else None})
    mine = []
    for r in U.requests():
        if r.get("format") != "stickman" or (r.get("stickman") or {}).get("builtin"):
            continue
        th = T.load_user(r["id"]) if r.get("status") == "ready" else None
        mine.append({"id": r["id"], "name": r.get("name") or r["id"], "niche": r.get("niche", ""), "tagline": (th or {}).get("niche") or r.get("niche", ""),
                     "user": True, "ready": bool(th), "status": r.get("status"), "pct": r.get("pct", 0), "detail": r.get("detail", ""),
                     "preview": f"/user_styles/{r['id']}/preview.mp4" if th and os.path.exists(U.path(r["id"], "preview.mp4")) else None,
                     "poster": f"/user_styles/{r['id']}/poster.jpg" if th and os.path.exists(U.path(r["id"], "poster.jpg")) else None})
    return jsonify(looks=out, mine=mine, formats=[{"id": k, "name": v[0], "how": v[1]} for k, v in SQ.FORMATS.items()])


@app.post("/api/stickman")
def stickman_new():
    """Stickman Studio (V3.5): Short (9:16) or Long-form (16:9) + a look + a format + idea / script + the voice-over -> projects/<slug>/
    job.json kind "stickman" (status waiting); Claude builds it in the console (python -m app.stickman_req, the stickman skill)"""
    from studio.flags import v35
    if not v35():
        return jsonify(error="Stickman arrives in a later update (V3.5)."), 400
    from app import stickman_req as SQ, shorts_req as SR
    from studio.stickman import themes as T
    aspect = request.form.get("aspect") if request.form.get("aspect") in SQ.ASPECTS else "16:9"
    look = _txt("look", 60)
    th = T.get(look)
    if not th:
        return jsonify(error="Pick a look"), 400
    fmt = request.form.get("format") if request.form.get("format") in SQ.FORMATS else "explainer"
    flink = _txt("format_link", 300)
    if fmt == "link" and not re.match(r"https?://(www\.|m\.)?(youtube\.com|youtu\.be)/", flink or ""):
        return jsonify(error="Paste the YouTube link of the video whose format you want"), 400
    idea, script = _txt("idea", 2000), _txt("script", 30000)
    own = request.files.get("audio")
    own = own if own and own.filename else None
    lang = _txt("language", 40) or "English"
    voice, verr = SR.voice_choice(_txt("voice", 80), own.filename if own else None, lang)
    if verr:
        return jsonify(error=verr), 400
    if not (idea or script or own):
        return jsonify(error="Write your idea or topic, paste a script or upload your voice-over"), 400
    opts = {"aspect": aspect, "look": look, "look_name": th.get("name", look), "look_user": bool(th.get("user")), "format": fmt,
            **({"format_link": flink} if fmt == "link" else {}), "idea": idea, "script": script, "voice": voice, "language": lang, "notes": _txt("notes", 4000), "rules": _rules(),
            "sfx": _sfx()}
    files = []
    if own:
        opts["own_audio"] = "audio/own_voice" + os.path.splitext(own.filename)[1].lower()
        files.append((opts["own_audio"], own.save))
    title = _txt("title", 80) or (idea.split("\n")[0][:60] if idea else f"Stickman · {th.get('name', look)}")
    j = SQ.new_request(title, opts, files)
    if script:
        open(os.path.join(jobs.PROJ, j["slug"], "script.txt"), "w", encoding="utf-8").write(script)
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


@app.get("/api/doc3d/looks")
def doc3d_looks():
    """3D Doc Studio (BETA): the built-in 3D documentary looks (studio/doc3d/looks.py BUILTIN, preview reels app/static/styles/doc3d_<id>.mp4)
    + the member's reaped 3D looks (user_styles/<id>/theme.json DOC3D: ready ones selectable, the rest show their progress) + the lengths.
    404 while the flag is off (studio/flags.py doc3d(), RONA_DOC3D=0)."""
    from studio.flags import doc3d
    if not doc3d():
        abort(404)
    from studio.doc3d import looks as LK
    from studio import user_styles as U
    from app import doc3d_req as DQ
    st = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "styles")
    out = []
    for th in LK.builtin():
        pv = th.get("preview") or f"doc3d_{th['id']}"
        out.append({"id": th["id"], "name": th["name"], "niche": th["niche"], "tagline": th["tagline"], "user": False, "ready": True,
                    "preview": f"/static/styles/{pv}.mp4" if os.path.exists(os.path.join(st, pv + ".mp4")) else None,
                    "poster": f"/static/styles/{pv}.jpg" if os.path.exists(os.path.join(st, pv + ".jpg")) else None})
    mine = []
    for r, th in LK.user_looks():
        mine.append({"id": r["id"], "name": r.get("name") or r["id"], "niche": r.get("niche", ""), "tagline": (th or {}).get("tagline") or r.get("niche", ""),
                     "user": True, "ready": bool(th), "status": r.get("status"), "pct": r.get("pct", 0), "detail": r.get("detail", ""),
                     "preview": f"/user_styles/{r['id']}/preview.mp4" if th and os.path.exists(U.path(r["id"], "preview.mp4")) else None,
                     "poster": f"/user_styles/{r['id']}/poster.jpg" if th and os.path.exists(U.path(r["id"], "poster.jpg")) else None})
    return jsonify(looks=out, mine=mine, lengths=[{"id": k, "name": v} for k, v in DQ.LENGTHS.items()])


@app.post("/api/doc3d")
def doc3d_new():
    """3D Doc Studio (BETA): a look + idea / script + the voice-over + the "Sound effects" choice -> projects/<slug>/job.json kind "doc3d"
    (status waiting); Claude builds and renders it in the console (python -m app.doc3d_req, the 3d-documentary skill)"""
    from studio.flags import doc3d
    if not doc3d():
        return jsonify(error="3D Doc Studio is switched off on this PC (RONA_DOC3D=0)."), 400
    from app import doc3d_req as DQ, shorts_req as SR
    from studio.doc3d import looks as LK
    look = _txt("look", 60)
    th = LK.get(look)
    if not th:
        return jsonify(error="Pick a look"), 400
    idea, script = _txt("idea", 2000), _txt("script", 40000)
    own = request.files.get("audio")
    own = own if own and own.filename else None
    lang = _txt("language", 40) or "English"
    voice, verr = SR.voice_choice(_txt("voice", 80), own.filename if own else None, lang)
    if verr:
        return jsonify(error=verr), 400
    if not (idea or script or own):
        return jsonify(error="Write your idea or topic, paste a script or upload your voice-over"), 400
    length = request.form.get("length") if request.form.get("length") in DQ.LENGTHS else "test"
    opts = {"aspect": "16:9", "look": look, "look_name": th.get("name", look), "look_user": bool(th.get("user")), "length": length,
            "idea": idea, "script": script, "voice": voice, "language": lang, "notes": _txt("notes", 4000), "rules": _rules(),
            "sfx": _sfx()}                                  # the "Sound effects" choice (Without = false; no field = with)
    files = []
    if own:
        opts["own_audio"] = "audio/own_voice" + os.path.splitext(own.filename)[1].lower()
        files.append((opts["own_audio"], own.save))
    title = _txt("title", 80) or (idea.split("\n")[0][:60] if idea else f"3D documentary · {th.get('name', look)}")
    j = DQ.new_request(title, opts, files)
    if script:
        open(os.path.join(jobs.PROJ, j["slug"], "script.txt"), "w", encoding="utf-8").write(script)
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


@app.get("/api/headcast/styles")
def headcast_styles():
    """Head Cast Studio styles: [{id, name, tagline, engine, group (user | clipper | creator), aspects (["9:16"] = Shorts only), best,
    preview, poster, user}] in page order (the member's trained styles first) + the groups' titles"""
    from app import headcast as HC
    return jsonify(styles=HC.styles(), groups=HC.GROUPS, note=HC.NOTE, long_default=HC.LONG_DEFAULT)


@app.post("/api/headcast")
def headcast_new():
    """Head Cast Studio: a talking-head video + a style (or the member's reference); Claude edits it (python -m app.headcast)"""
    from app import headcast as HC
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Upload your talking-head video"), 400
    style = request.form.get("style", "")
    known = {s["id"]: s for s in HC.styles()}
    ref, ref_link = request.files.get("ref"), (_links("ref_link") or [None])[0]
    if style == "reference":
        if not ((ref and ref.filename) or ref_link):
            return jsonify(error="Upload your reference video or paste its link"), 400
    elif style not in known:
        return jsonify(error="Pick a style"), 400
    output = request.form.get("output", "short")
    if output not in ("long", "short", "both"):
        output = "short"
    st = known.get(style) or {}
    long_style = None                                   # a Shorts-only style (Clipper N, 9:16): the 16:9 long video needs another look
    if st and HC.shorts_only(st):
        if output == "long":
            return jsonify(error=f"{st['name']} makes Shorts (9:16) only. Choose Shorts or Both in step 1, or pick a creator-inspired "
                                 "look for a long video."), 400
        if output == "both":
            ls = request.form.get("long_style") or HC.LONG_DEFAULT
            long_style = ls if ls in known and not HC.shorts_only(known[ls]) else HC.LONG_DEFAULT
    script = _txt("script", 20000)
    opts = {"style": style, "style_name": known[style]["name"] if style in known else "My reference",
            "engine_style": known[style].get("engine") if style in known else None, "output": output,
            "script": bool(script), "instructions": _txt("instructions", 4000), "ref_link": ref_link,
            "shorts": _int("shorts", 1, 10, 1) if output in ("short", "both") else 0, "rules": _rules(),
            "style_group": st.get("group"), "user_style": bool(st.get("user")), "sfx": _sfx()}
    if long_style:                                      # output both + a clipper style: it makes the shorts, long_style the 16:9 video
        opts.update(long_style=long_style, long_engine=(known.get(long_style) or {}).get("engine") or long_style,
                    long_style_name=(known.get(long_style) or {}).get("name") or long_style)
    j = HC.new_request(_txt("title", 80), f.filename, f.save, opts,
                       ref=(ref.filename, ref.save) if style == "reference" and ref and ref.filename else None)
    if script:
        open(os.path.join(jobs.PROJ, j["slug"], "script.txt"), "w", encoding="utf-8").write(script)
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


@app.post("/api/reaper")
def reaper_new():
    """Video Reaper: save a reference video + the style name; Claude analyses and rebuilds it (python -m app.reaper).
    The form's slider "How many videos to learn from" = n (1-30): 1 (or no n) = this video only, the upload, exactly as before;
    2-30 = a CHANNEL request: request.json "channel" {"url", "n", "kind"} (studio/reapchannel.py pick -> fetch -> analyze); kind is
    only sent when the member chose it (else null: the link decides - a Short's link, a Shorts-only channel). The link is checked
    with pick's own rule (reapchannel.ref_check, no network), so a playlist / feed / non-YouTube link gets its 400 here.
    analyze=1 (the Video Reaper tab since V5): the Channel Analyzer's request + its step 1 started (_reaper_analyze); the train
    cards and every other caller post without it - this flow, unchanged."""
    from studio import user_styles as U
    name = request.form.get("name", "").strip()
    if request.form.get("analyze") == "1":              # (V5) the Video Reaper tab: the Channel Analyzer first, then the reap from it
        return _reaper_analyze(name)
    if not name:
        return jsonify(error="Give your style a name"), 400
    if request.form.get("format") == "stickman":
        from studio.flags import v35
        if not v35():
            return jsonify(error="Stickman arrives in a later update (V3.5)."), 400
    if request.form.get("format") == "doc3d":
        from studio.flags import doc3d
        if not doc3d():
            return jsonify(error="3D Doc Studio is switched off on this PC (RONA_DOC3D=0)."), 400
    try:
        n = max(1, min(30, int(request.form.get("n") or 1)))
    except ValueError:
        n = 1
    chan = ""
    if n >= 2:                                          # the channel's top N outliers: a channel link, @handle or one of its videos
        from studio.reapchannel import ref_check
        chan = (request.form.get("channel") or request.form.get("link") or "").strip()[:300]
        if not chan:
            return jsonify(error="Paste the channel's link or @handle (or one of its videos) - or move the slider back to 1"), 400
        bad = ref_check(chan)[1]
        if bad:
            return jsonify(error=bad), 400
    files = [(f.filename, f.save) for f in request.files.getlist("video") if f and f.filename]    # streamed to disk (GB-size refs)
    link = ""
    if n == 1 and not files and (request.form.get("link") or request.form.get("channel") or "").strip():
        from studio import linkdl                       # the train cards: upload OR paste a link (slider at 1 = this video only)
        link, bad = linkdl.check(request.form.get("link") or request.form.get("channel"))
        if bad:
            return jsonify(error=bad), 400
        if linkdl.is_youtube(link):
            try:
                linkdl._block_check()
            except linkdl.LinkError as e:
                return jsonify(error=str(e)), 400
    if not files and not chan and not link:
        return jsonify(error="Upload the video whose style you want, or paste its link"), 400
    files += [(f.filename, f.save) for f in request.files.getlist("audio") if f and f.filename]
    r = U.new_request(name, request.form.get("niche", ""), request.form.get("notes", ""), files)
    if chan:                                            # studio/reapchannel.py: pick -> fetch -> analyze in the Claude flow
        kind = request.form.get("kind") if request.form.get("kind") in ("short", "long") else None   # None: the link decides
        r["channel"] = {"url": chan, "n": n, "kind": kind}
        r["detail"] = f"Waiting for Claude - it will study the channel's top {n} outlier videos"
        if kind == "short":
            r["format"] = "short"
    fmt = request.form.get("format")
    if fmt == "short":                                  # a clipper style (shorts / podcast clips) instead of a long-form style
        r["format"] = "short"
    elif fmt == "headcast":                             # a Head Cast Studio style: theme.py HEADCAST preset (python -m app.reaper hcfeatures ...)
        aspect = request.form.get("aspect") if request.form.get("aspect") in ("16:9", "9:16") else "16:9"
        r.update(format="headcast", headcast={"aspect": aspect})
    elif fmt == "stickman":                             # Stickman Studio "Clone a stickman channel's style" (V3.5): a new stickman theme,
        aspect = request.form.get("aspect") if request.form.get("aspect") in ("16:9", "9:16") else "16:9"   # studio.stickclone
        r.update(format="stickman", stickman={"aspect": aspect})
        if link and not chan and linkdl.is_youtube(link):   # one video: only WINDOWS of it (reapchannel pick / fetch under the YouTube
            r["channel"] = {"url": link, "n": 1, "kind": None}   # lock, in the Claude flow), never the whole video here
            link = ""
    elif fmt == "doc3d":                                # 3D Doc Studio "Clone a 3D channel's style" (BETA): a 3D documentary look,
        r.update(format="doc3d", doc3d={"aspect": "16:9"})   # studio.doc3dclone (always 16:9, long videos)
        if chan and isinstance(r.get("channel"), dict):
            r["channel"]["kind"] = "long"
        if link and not chan and linkdl.is_youtube(link):   # one video: only WINDOWS of it (reapchannel pick / fetch), never the whole video
            r["channel"] = {"url": link, "n": 1, "kind": "long"}
            link = ""
    if link:                                            # studio.linkdl in the background -> ref/ref.mp4, then "waiting"
        import threading
        r.update(status="downloading", stage="download", detail="Downloading the reference video", url=link)
    eff = _effort()                                     # the Video Reaper tab's "Full effort (recommended)" / "Faster" (other forms: none)
    r["options"] = dict(r.get("options") or {}, rules=_rules(), **({"effort": eff} if eff else {})); U.write(r)   # the member's rules (beat the style defaults)
    if link:
        threading.Thread(target=U.download_ref, args=(r["id"], link), daemon=True, name=f"reaper-dl-{r['id']}").start()
    return jsonify(r)


def _reaper_analyze(name):
    """POST /api/reaper with analyze=1 (the Video Reaper tab, V5): a request + its Channel Analyzer started as its own process
    (studio/chananalyze.py: python -m app.reaper analyze <id> --here) - a YouTube link (channel, @handle or one of its videos) is a
    channel request (never a whole download here: the video sent is the request's seed), a non-YouTube link downloads that one video
    (user_styles.download_ref, today's thread), an upload is studied as it is. The open request of the same channel / video (one
    key per thing a link names: chananalyze.link_key - another site's link too) is reused by _reaper_reuse (nothing is downloaded
    twice; another number of videos / kind on an analysed one asks first: 409 analyzed_other); the name may be empty (the channel's
    own name after the pick). No YouTube call here."""
    import time as _t
    from studio import user_styles as U, linkdl
    from studio import chananalyze as CA
    from studio.reapchannel import ref_check
    if request.form.get("format") in ("headcast", "stickman", "doc3d"):
        return jsonify(error="The Channel Analyzer reaps catalog styles on the Video Reaper tab"), 400
    try:
        n = min(30, int(request.form.get("n") or 3))
    except ValueError:
        n = 3
    n = n if n >= 2 else 3                              # (a video link sent as "this video only": its channel's top 3, it first)
    files = [(f.filename, f.save) for f in request.files.getlist("video") if f and f.filename]
    raw = (request.form.get("channel") or request.form.get("link") or "").strip()[:300]
    chan = link = ""
    if not files and raw:
        ok, bad = ref_check(raw)
        if ok:
            chan = ok                                    # a channel / @handle / one of its videos: the channel's top N
        else:
            link, bad2 = linkdl.check(raw)
            if bad2 or not link:
                return jsonify(error=bad2 or bad), 400
            if linkdl.is_youtube(link):                  # a YouTube link the channel rule refuses (a playlist, a feed)
                return jsonify(error=bad), 400
    if not files and not chan and not link:
        return jsonify(error="Paste the channel's link (or one of its videos) - or upload a video"), 400
    kind = request.form.get("kind") if request.form.get("kind") in ("short", "long") else None
    if chan or link:
        old = CA.open_request(chan or link)              # (critic of V5: the same channel / video twice = the same request, its card)
        if old:
            return _reaper_reuse(CA, U, old, n if chan else None, kind if chan else None, name)
    if chan:
        try:
            linkdl._block_check()
        except linkdl.LinkError as e:
            return jsonify(error=str(e)), 400
    import re as _re
    handle = _re.search(r"@([\w.\-]+)", chan or "")
    nm = name or (f"{handle.group(1)} style" if handle else "Channel style" if chan else
                  (files[0][0].rsplit(".", 1)[0][:30] + " style") if files else "Video style")
    if files:                                           # (an upload's optional voice-over track)
        files += [(f.filename, f.save) for f in request.files.getlist("audio") if f and f.filename]
    r = U.new_request(nm, request.form.get("niche", ""), request.form.get("notes", ""), files)
    if chan:
        r["channel"] = {"url": chan, "n": n, "kind": kind}
        if kind == "short":
            r["format"] = "short"
    if link:
        r.update(status="downloading", stage="download", detail="Downloading the reference video", url=link)
    eff = _effort()
    r["options"] = dict(r.get("options") or {}, rules=_rules(), **({"effort": eff} if eff else {}))
    r["analysis"] = {"v": CA.V, "state": "new", "created": _t.time(), "auto_name": not name}
    U.write(r)
    if link:
        import threading
        threading.Thread(target=U.download_ref, args=(r["id"], link), daemon=True, name=f"reaper-dl-{r['id']}").start()
    try:
        CA.start(r["id"])
    except (CA.CAError, OSError) as e:                   # state new + why: the card shows it, Analyze again starts it
        CA._upd(r["id"], error=str(e)[:300], error_code=getattr(e, "code", "failed"))
    return jsonify(U.read(r["id"]))


def _reaper_reuse(CA, U, old, n, kind, name):
    """the same channel / video posted again (critic of V5: the new form was dropped and the old card opened without a word):
    - its analysis has not finished: the member's new number of videos / Shorts or long, name, niche, notes, rules and effort go on it
      and step 1 (re)starts - what is on disk is kept (a running one keeps its own: its card, busy=true);
    - analysed with the same number and kind: its card opens (analyzed=true) - nothing runs;
    - analysed with ANOTHER number / kind: 409 code analyzed_other + what it was analysed with - the page asks the member, then posts
      again with again=1 (analysed again, what is on disk kept). An old request (no analysis yet) is opted in only when it starts."""
    sid, again = old["id"], request.form.get("again") == "1"
    s = CA.state_of(old)
    c = old.get("channel") if isinstance(old.get("channel"), dict) else {}
    other = bool(c) and n is not None and (n != c.get("n") or (kind is not None and kind != c.get("kind")))
    if s == "analyzing":
        return jsonify(dict(U.read(sid), reused=True, busy=True))
    if s in ("analyzed", "error") and not other:
        return jsonify(dict(U.read(sid), reused=True, analyzed=True))
    if s in ("analyzed", "error") and not again:
        return jsonify(code="analyzed_other", id=sid, n=c.get("n"), kind=c.get("kind"), n_new=n, kind_new=kind,
                       error=f"This channel is analyzed already with {c.get('n')} video(s) - analyze it again with {n}?"), 409
    before = U.read(sid)
    if not CA._an(before):
        CA.new_analysis(before)                          # (an old waiting request: back as it was below when it does not start)
    r = U.read(sid)
    c = r.get("channel") if isinstance(r.get("channel"), dict) else None
    if c is not None and n is not None:
        c["n"] = n
    if c is not None and kind:
        c["kind"] = kind
    niche, notes, rules, eff = request.form.get("niche", "").strip()[:80], request.form.get("notes", "").strip()[:1500], _rules(), _effort()
    if niche:
        r["niche"] = niche
    if notes and notes not in (r.get("notes") or ""):
        r["notes"] = ((r.get("notes") or "") + "\n" + notes).strip()[:1500]
    if rules or eff:
        r["options"] = dict(r.get("options") or {}, **({"rules": rules} if rules else {}), **({"effort": eff} if eff else {}))
    if name and (r.get("analysis") or {}).get("auto_name"):
        r["name"] = name[:40]
        r["analysis"]["auto_name"] = False
    U.write(r)
    try:
        CA.start(sid, again=again or other)
    except CA.CAError as e:
        if not CA._an(before):
            U.write(before)                              # (an old request that did not start: exactly as it was)
            return jsonify(code=e.code, error=str(e), id=sid), 409
        if e.code not in ("cannot_help", "blocked", "disk"):   # (those: its card says why - start wrote it, or it stopped so)
            return jsonify(code=e.code, error=str(e), id=sid), 409
    return jsonify(dict(U.read(sid), reused=True))


# ------------------------------------------------------------------ a style zip Rona shared (security report 1, H-01 step 1)
# 2026-11-22: the route unpacked ANY zip holding one user_styles/<id>/ folder + a request.json (z.extractall) - over a built-in
# style pack (user_styles/teal_dossier/ wins every lookup of that id: studio/user_styles.py path), a reserved id, the member's own
# style, with any file in it (research/.frames/emb.npz was unpickled by numpy: studio/reapchannel.py + studio/soundreap.py load
# their caches with allow_pickle=False now). It unpacks only the files tools/share_style.py builds, into a NEW style folder or one
# an earlier shared zip installed (its request.json "shared": true), and refuses the rest with the reason. theme.py still runs once
# installed: signing it or removing the zip install is the owner's decision. tools/style_install_selftest.py
STYLE_ZIP_MAX = 500_000_000                    # the whole style unpacked (a shared style is ~10 MB)
_STYLE_TOP = ("request.json", "theme.py", "README.md", "preview.mp4", "poster.jpg")
_STYLE_MAPS = (".jpg", ".png", ".json")
_STYLE_ASSETS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".ttf", ".otf", ".woff", ".woff2")   # pictures + fonts (never .svg: a script)
_STYLE_NEVER = (".npz", ".npy", ".pkl", ".pickle", ".pyc", ".pyo", ".pyd", ".pth", ".dll", ".so", ".dylib", ".exe", ".bat", ".cmd",
                ".ps1", ".sh", ".com", ".scr", ".msi", ".vbs", ".lnk")                         # caches that unpickle + programs
_STYLE_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9 _.+()-]{0,99}")     # one folder / file name: never hidden, no ':' stream, no '<>|?*'
_WIN_NAMES = {"con", "prn", "aux", "nul", "conin$", "conout$"} | {f"{d}{n}" for d in ("com", "lpt") for n in range(10)}


class StyleZipRefused(Exception):
    """why a style zip is not installed (plain English, shown on the page as before)"""


def _zname(parts, n=90):
    s = "".join(ch if ch.isprintable() else "?" for ch in "/".join(parts))
    return s if len(s) <= n else s[:n - 3] + "..."


def style_zip_check(z, cap=None):
    """a style zip (zipfile.ZipFile) -> (sid, [(ZipInfo, its path under user_styles/<sid>/ as a list)], its request.json dict),
    or StyleZipRefused. A CHECK only: it reads request.json and nothing else, it writes nothing (tools/style_install_selftest.py
    runs it on the owner's shared zips). Refused: (a) a folder name that is not ^[a-z0-9_]{1,40}$; (b) a reserved id
    (user_styles._reserved); (c) a built-in style pack's id, a catalog look's (user_styles.builtin_looks: documentary, report ...)
    or an Add-ons market add-on's (installed or not); (d) an existing
    user_styles/<sid> whose request.json lacks "shared": true (the member's own style); any file but the shapes
    tools/share_style.py builds - request.json, theme.py, README.md, preview.mp4, poster.jpg, _code/<name>.py,
    maps/<name>.jpg|png|json - and pictures / fonts under assets/; a hidden name; a cache or a program (.npz .npy .pkl .pyc .pth
    .dll .so .exe .bat .cmd .ps1 .sh ...); the same file twice; over `cap` bytes unpacked (STYLE_ZIP_MAX)"""
    from studio import user_styles as U
    from studio.addons import MARKET
    cap = STYLE_ZIP_MAX if cap is None else cap
    not_pkg = "This zip is not a style package (it must contain one user_styles/<style>/ folder)"
    infos, sids, entries = z.infolist(), set(), []
    for zi in infos:
        name = zi.filename.replace("\\", "/")
        isdir = name.endswith("/")
        parts = name.split("/")[:-1] if isdir else name.split("/")
        if parts[:1] != ["user_styles"] or any(p in ("", ".", "..") for p in parts) or (not isdir and len(parts) < 3):
            raise StyleZipRefused(not_pkg)
        sids.update(parts[1:2])
        entries.append((zi, parts[2:], isdir))
    files = [(zi, rel) for zi, rel, isdir in entries if not isdir]
    if len(sids) != 1 or not files:
        raise StyleZipRefused(not_pkg)
    sid = next(iter(sids))
    if not re.fullmatch(r"[a-z0-9_]{1,40}", sid):
        raise StyleZipRefused(f"This zip's style folder name is not allowed (user_styles/{_zname([sid], 50)}/: up to 40 lowercase "
                              "letters, digits and _) - ask Rona for the style package")
    seen = set()
    for zi, rel, isdir in entries:
        if any(p.startswith(".") for p in rel):
            raise StyleZipRefused(f"This zip holds a hidden file or folder ({_zname(rel)}) - a style package never does: "
                                  "it was not installed")
        if isdir:
            continue
        ext = os.path.splitext(rel[-1])[1].lower()
        if ext in _STYLE_NEVER:
            raise StyleZipRefused(f"This zip holds {_zname(rel)}: a style never needs a {ext} file (it can run code) - "
                                  "it was not installed")
        if not all(_STYLE_PART.fullmatch(p) and p[-1] not in ". " and p.split(".")[0].lower() not in _WIN_NAMES for p in rel):
            raise StyleZipRefused(f"This zip holds a file name a style package never has ({_zname(rel)}) - it was not installed")
        if not ((len(rel) == 1 and rel[0] in _STYLE_TOP)
                or (len(rel) == 2 and rel[0] == "_code" and rel[1].endswith(".py"))
                or (len(rel) == 2 and rel[0] == "maps" and ext in _STYLE_MAPS)
                or (len(rel) >= 2 and rel[0] == "assets" and ext in _STYLE_ASSETS)):
            raise StyleZipRefused(f"This zip holds a file a style package never has ({_zname(rel)}: only request.json, theme.py, "
                                  "README.md, preview.mp4, poster.jpg, _code/*.py, maps/ and pictures or fonts under assets/) - "
                                  "it was not installed")
        key = "/".join(rel).lower()                  # (Windows / macOS: one file whatever the case)
        if key in seen:
            raise StyleZipRefused(f"This zip holds {_zname(rel)} twice - it was not installed")
        seen.add(key)
    total = sum(zi.file_size for zi in infos)
    if total > cap:
        raise StyleZipRefused(f"This zip is too big for a style ({total / 1e6:.0f} MB unpacked, at most {cap / 1e6:.0f} MB) - "
                              "it was not installed")
    rj = next((zi for zi, rel in files if rel == ["request.json"]), None)
    if rj is None:
        raise StyleZipRefused("This zip has no style request.json - ask Rona for the style package")
    try:
        r = json.loads(z.read(rj).decode("utf-8-sig")) if rj.file_size <= 1_000_000 else None
    except Exception:                                # noqa: BLE001 - not JSON, damaged, packed in a way Python cannot read
        r = None
    if not isinstance(r, dict):
        raise StyleZipRefused("This zip's request.json is not a style request - ask Rona for the style package")
    if str(r.get("id", sid)) != sid:
        raise StyleZipRefused(f"This zip's request.json names another style ({_zname([str(r.get('id'))], 50)}) - "
                              "it was not installed")
    if sid in U._reserved():
        raise StyleZipRefused(f"'{sid}' is the name of a built-in style - this zip would replace it, so it was not installed")
    if os.path.isdir(os.path.join(U.PACK, sid)) or sid in U.builtin_looks():   # (a pack, or a catalog look: documentary, report ...)
        raise StyleZipRefused(f"'{sid}' is a built-in style of the studio - this zip would replace it, so it was not installed")
    if os.path.isdir(os.path.join(MARKET, sid)):     # (every installed add-on lives there; one installed later would lose to it)
        raise StyleZipRefused(f"'{sid}' is an add-on of the Add-ons market - this zip would replace it, so it was not installed")
    own = os.path.join(U.DIR, sid)
    if os.path.lexists(own):
        try:
            with open(os.path.join(own, "request.json"), encoding="utf-8") as fh:
                old = json.load(fh)
        except Exception:                            # noqa: BLE001 - none / broken: not a style Rona shared
            old = None
        if not (isinstance(old, dict) and old.get("shared") is True):
            raise StyleZipRefused(f"A style called '{sid}' is already on this PC and Rona did not share it (your own style) - "
                                  "this zip was not installed, your style is unchanged")
    return sid, files, r


def _style_zip_write(z, sid, files):
    """the checked files -> user_styles/<sid>/: every file's CRC first (a damaged zip writes nothing), then the pictures, maps and
    preview, the style code, theme.py and request.json LAST (the style never lists or loads half unpacked)"""
    import shutil
    from studio import user_styles as U
    try:
        bad = z.testzip()
    except Exception:                                # noqa: BLE001 - an encrypted file, a compression Python cannot read, cut short
        bad = "?"
    if bad:
        raise StyleZipRefused("This zip is damaged (or packed in a way the studio cannot read) - it was not installed")
    rank = {("request.json",): 3, ("theme.py",): 2}
    base = os.path.join(U.DIR, sid)
    fresh = not os.path.lexists(base)
    try:
        for zi, rel in sorted(files, key=lambda it: rank.get(tuple(it[1]), 1 if it[1][0] == "_code" else 0)):
            dst = os.path.join(base, *rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(zi) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 20)
    except OSError:
        if fresh:                                    # (a full disk / a file held open: no half style left - it has no request.json
            shutil.rmtree(base, ignore_errors=True)  #  yet, so installing it again would be refused as "your own style")
        raise


@app.post("/api/styles/install")
def style_install():
    """a style zip Rona shared (user_styles/<id>/... inside, licence-locked) -> installed into user_styles/: only the files
    tools/share_style.py builds, never over a built-in style or the member's own (style_zip_check - security report 1, H-01)"""
    import zipfile
    if (request.content_length or 0) > STYLE_ZIP_MAX + STYLE_ZIP_MAX // 50 + 1_000_000:   # (never spooled to disk first)
        return jsonify(error=f"This zip is too big for a style (at most {STYLE_ZIP_MAX / 1e6:.0f} MB) - it was not installed"), 400
    f = request.files.get("zip")
    if not f or not (f.filename or "").lower().endswith(".zip"):
        return jsonify(error="Choose the style .zip file"), 400
    try:
        z = zipfile.ZipFile(f.stream)
    except (zipfile.BadZipFile, OSError, ValueError, EOFError):
        return jsonify(error="That file is not a valid zip"), 400
    try:
        sid, files, r = style_zip_check(z)
        _style_zip_write(z, sid, files)
    except StyleZipRefused as e:
        return jsonify(error=str(e)), 400
    except OSError as e:
        return jsonify(error=f"The style could not be written ({e.strerror or e}) - close any program that has its files open, "
                             "check the free disk space, then install it again"), 409
    return jsonify(ok=True, id=sid, name=str(r.get("name") or sid))


@app.post("/api/styles/train")
def style_train():
    """train a new style from a video LINK (the Script Reaper page's "train a style" box): the reference downloads in the background
    with studio.linkdl (the YouTube lock, the shared block file, a temp cookies copy removed after, <= 1080p, disk check) through
    user_styles.download_ref - the same path as the train cards - then it waits for Claude ("reap my style")"""
    import threading
    from studio import user_styles as U, linkdl
    d = request.get_json(force=True) or {}
    url, name = (d.get("url") or "").strip(), (d.get("name") or "").strip()
    if not name:
        return jsonify(error="Give your style a name"), 400
    url, bad = linkdl.check(url)
    if bad:
        return jsonify(error=bad), 400
    if linkdl.is_youtube(url):
        try:
            linkdl._block_check()
        except linkdl.LinkError as e:
            return jsonify(error=str(e)), 400
    r = U.new_request(name, d.get("niche", ""), (d.get("notes", "") + f"\nReference link: {url}").strip(), [])
    r.update(status="downloading", stage="download", detail="Downloading the reference video", url=url); U.write(r)
    threading.Thread(target=U.download_ref, args=(r["id"], url), daemon=True, name=f"reaper-dl-{r['id']}").start()
    return jsonify(r)


@app.get("/api/reaper")
def reaper_list():
    from studio import user_styles as U
    from studio import chananalyze as CA
    out = [r for r in U.requests() if not (r.get("stickman") or {}).get("builtin")]   # owner-only library-look studies stay off the page
    for r in out:                                       # (V5) a Channel Analyzer request: its state for the card + the Clipping Farm list
        if isinstance(r.get("analysis"), dict):
            try:
                r["astate"] = CA.state_of(r)
                if r["astate"] == "analyzing":
                    r["apct"], r["aeta"] = CA.progress(r)
                    pl, dn = r["analysis"].get("plan") or [], r["analysis"].get("done") or []
                    r["astep"] = [min(len(pl), len(dn) + 1), len(pl)]
            except Exception:                           # noqa: BLE001 - a card never breaks the list
                r["astate"] = "new"
        elif not r.get("pack") and not r.get("addon"):
            try:                                        # an old waiting request: its card offers "Analyze first (recommended)"
                r["can_analyze"] = bool(CA.opt_in_ok(r))
            except Exception:                           # noqa: BLE001
                pass
    return jsonify(out)


@app.get("/user_styles/<sid>/<path:p>")
def user_style_file(sid, p):
    from studio import user_styles as U
    if p not in ("preview.mp4", "poster.jpg") or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sid):   # (H-03: the style id is checked
        abort(404)                                                                        #  before U.path looks at the disk)
    return send_from_directory(os.path.dirname(U.path(sid, p)), p, conditional=True)   # user_styles/ or the built-in pack


@app.get("/media/<path:p>")
def media(p):
    from app import fileserve as FS                     # (2026-12-01: opened shared - a clip the page plays never blocks the footage
    return FS.send_from_directory(jobs.PROJ, p, conditional=True)   # step's rename / delete of it on Windows: WinError 32)


# ------------------------------------------------------------------ code version + restart
# This server keeps the Python it loaded when it started. After an update (studio/autoupdate.py every 12 h, or "update" = git pull)
# the pages are new (read from disk) but new routes / APIs are not: new tabs answered Not Found = "Ideation is a blank page".
# GET /api/version says so ("stale"); POST /api/restart starts the code on disk (the page's banner, studio/autoupdate.py,
# python -m app.open --restart). Handover: the new process imports everything, tells this one it is ready (a file), this one
# stops serving and exits, the new one waits for that + a free port and serves. A new version that fails to start never takes
# the studio down: this one keeps serving and /api/version says why.
STARTED = time.time()
BOOT = f"{os.getpid()}-{int(STARTED * 1000)}"               # one id per server process: the page sees the new one answer
SERVE = {"srv": None, "port": 8765}
RESTART = {"state": None, "error": None, "busy": None}      # state: starting | handover | busy (cancelled) | failed
_RESTART_LOCK = threading.Lock()
_SHA = re.compile(r"[0-9a-f]{40,64}")
_DIFF = {}                                                  # (loaded sha, sha on disk) -> changed paths (None = git could not tell)


def _read(p):
    try:
        return open(p, encoding="utf-8").read().strip()
    except OSError:
        return ""


def _git(*a):
    try:
        r = subprocess.run(["git", *a], cwd=jobs.ROOT, capture_output=True, text=True, timeout=10,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _git_head():
    """HEAD's sha read from .git (no git process; worktrees and packed refs too), git rev-parse as the fallback; None = not a git folder"""
    gd = os.path.join(jobs.ROOT, ".git")
    if os.path.isfile(gd):                                  # a worktree: .git is a file "gitdir: <path>"
        t = _read(gd)
        gd = t[7:].strip() if t.startswith("gitdir:") else ""
        gd = gd if not gd or os.path.isabs(gd) else os.path.normpath(os.path.join(jobs.ROOT, gd))
    if not gd or not os.path.isdir(gd):
        return None
    head = _read(os.path.join(gd, "HEAD"))
    if _SHA.fullmatch(head):
        return head
    if head.startswith("ref:"):
        ref, common = head[4:].strip(), gd
        cd = _read(os.path.join(gd, "commondir"))
        if cd:
            common = cd if os.path.isabs(cd) else os.path.normpath(os.path.join(gd, cd))
        for base in (gd, common):
            s = _read(os.path.join(base, *ref.split("/")))
            if _SHA.fullmatch(s):
                return s
        for line in _read(os.path.join(common, "packed-refs")).splitlines():
            p = line.split()
            if len(p) == 2 and p[1] == ref and _SHA.fullmatch(p[0]):
                return p[0]
    s = _git("rev-parse", "HEAD")
    return s if s and _SHA.fullmatch(s) else None


def _files_sig():
    """not a git folder (a ZIP copy): a hash of the code files' modification times"""
    import glob, hashlib
    h = hashlib.sha1()
    fs = sorted(glob.glob(os.path.join(jobs.ROOT, "app", "*.py")) + glob.glob(os.path.join(jobs.ROOT, "studio", "*.py")))
    for f in fs + [os.path.join(jobs.ROOT, "library", "whatsnew.json")]:
        try:
            st = os.stat(f)
            h.update(f"{os.path.relpath(f, jobs.ROOT)}|{st.st_mtime_ns}|{st.st_size}\n".encode())
        except OSError:
            h.update(f"{f}|-\n".encode())
    return "files-" + h.hexdigest()[:10]


def _code_version():
    sha = _git_head()
    if sha:
        return {"kind": "git", "id": sha, "short": sha[:7]}
    sig = _files_sig()
    return {"kind": "files", "id": sig, "short": sig}


LOADED = _code_version()                                    # what this process runs


def _ytdlp_changed():
    """studio/ytdeps.py swapped yt-dlp: the version THIS process imported vs the one installed now -> ['yt-dlp a -> b'] or []. Read from
    the module already loaded and the package's metadata, never an import (2026-11-23, the yt-dlp durable fix A4). A process that never
    imported yt_dlp (podcast / reaper link downloads do, in this process) takes the new one by itself - nothing to restart, so no false
    banner right after ytdeps' own restart-then-swap; an unreadable version counts as unchanged (never stale forever)"""
    try:
        m = sys.modules.get("yt_dlp.version")
        ran = getattr(m, "__version__", None) if m is not None and "yt_dlp" in sys.modules else None
        if not ran:
            return []
        import importlib.metadata as M
        now = M.version("yt-dlp")
    except Exception:                                       # noqa: BLE001
        return []
    key = lambda v: tuple(int(x) for x in re.findall(r"\d+", str(v))[:4])  # noqa: E731 ('2026.08.19' = '2026.8.19')
    return [f"yt-dlp {ran} -> {now}"] if now and key(now) != key(ran) else []


def _restart_worthy(p):
    """a changed file the running server only picks up after a restart (pages under app/static are read from disk on every load)"""
    return p.endswith(".py") or p in ("requirements.txt",) or (p.startswith(("app/", "studio/")) and not p.startswith("app/static/"))


def _stale(now):
    """(stale, the changed code files) - a git pull that only touched pages, docs or the library needs no restart; a yt-dlp swap
    (studio/ytdeps.py) under this process's imported yt_dlp does: 'yt-dlp a -> b' first in the list"""
    yt = _ytdlp_changed()
    if now["id"] == LOADED["id"]:
        return bool(yt), yt
    if LOADED["kind"] != "git" or now["kind"] != "git":
        return True, yt
    key = (LOADED["id"], now["id"])
    if key not in _DIFF:
        out = _git("diff", "--name-only", LOADED["id"], now["id"])
        _DIFF[key] = None if out is None else [p.strip() for p in out.splitlines() if p.strip()]
    paths = _DIFF[key]
    if paths is None:                                       # git missing / that commit unknown: assume it matters
        return True, yt
    code = [p for p in paths if _restart_worthy(p)]
    return bool(code or yt), yt + code


@app.get("/api/flags")
def api_flags():
    """the feature switches as this PC has them (studio/flags.py): {"v35": the Stickman Studio tab (+ Script Reaper stickman formats),
    "doc3d": the 3D Doc Studio tab (BETA), "assistant": the AI assistant (BETA, released 2026-11-25 - the Reaper Intelligence tab's AI
    assistant card; RONA_ASSISTANT=0 turns it off on one PC), "link": HOME's Link your channel card (BETA, released 2026-11-25; RONA_LINK=0
    turns it off on one PC), "reaper_style": Rona Studio builds the style from the niche - the HOME form's tick (BETA, RI 2b)}"""
    from studio.flags import v35, doc3d, assistant, link, reaper_style
    return jsonify(v35=v35(), doc3d=doc3d(), assistant=assistant(), link=link(), reaper_style=reaper_style())


@app.get("/api/version")
def api_version():
    """{"loaded": code this server runs, "on_disk": code in the folder now, "stale": a restart is needed, "changed": [code files],
    "boot": this process, "restart": {state, error, busy} while / after a restart was asked}"""
    now = _code_version()
    stale, code = _stale(now)
    upd = _update_public(jobs.UPDATE.get("g"))
    extra = {}
    if request.args.get("busy") == "1":                     # (studio.ytdeps: busy = what a restart would cut off - it restarts after a
        extra["busy"] = _busy_now() or ""                   #  swap only when free; ytbusy = what THIS process downloads with yt-dlp
        extra["ytbusy"] = _ytdlp_busy()                     #  now - its swap waits for that one alone - round 3)
    try:                                                    # the renderer bar (restart.js): installing / could not be installed - a
        from studio import renderer as RR                   # read only (the studio's own watch starts a repair, never a GET)
        rr = RR.public()
    except Exception:                                       # noqa: BLE001
        rr = {"state": "ok"}
    return jsonify(loaded=LOADED["short"], on_disk=now["short"], stale=stale, kind=LOADED["kind"], changed=code[:8],
                   boot=BOOT, pid=os.getpid(), started=int(STARTED), restart=dict(RESTART) if RESTART["state"] else None,
                   update=upd, ytdlp="yt_dlp" in sys.modules, renderer=rr, **extra)


@app.get("/api/windows")
def api_windows():
    """the Editor / Niche windows open on this PC (2026-12-01): app/autostart.py asks before it opens one when Claude starts.
    ?beat=<editor|nicheapp>&id=<page>[&app=1]: that page is open (app/static/appwin.js, every 30 s; app=1: in an app window of its
    own), ?bye=...: it closes. Only this PC's own pages count; nothing else is written than when a window last said so
    (projects/.windows.json). -> {"open": {window: pages}, "apps": {window: app windows}, "up": seconds this studio runs, "alive"}"""
    from app import autostart as AS
    a = request.args
    return jsonify(AS.windows(a.get("beat"), a.get("bye"), a.get("id"), app=a.get("app") == "1",
                              here=request.remote_addr in ("127.0.0.1", "::1"), up=time.time() - STARTED)), 200, {"Cache-Control": "no-store"}


@app.post("/api/update/seen")
def api_update_seen():
    """the page shows the update bar (restart.js): the day of warning counts from now - a POST, so only the studio's own page can
    send it (2026-11-15 review: GET /api/version?bar=1 stamped it from any web page's <img>); a file write, never git or the
    network in a request"""
    if _update_public(jobs.UPDATE.get("g"))["state"] in ("paused", "stopped"):
        try:
            import rona_license as YL
            YL.update_warned("page")
        except Exception:                                       # noqa: BLE001
            pass
    return jsonify(ok=True)


_NICHE_WORDS = {"search": "a Niche Finder search", "analyze": "a channel analysis (Niche Finder)", "ideas": "an ideas request (Niche Finder)",
                "clone": "a style download (Niche Finder: Clone this style)", "saturation": "a saturation check (Niche Finder)",
                "comments": "a comment read (Niche Finder)", "board_score": "the idea scoring (Idea board)",
                "board_baseline": "an idea board baseline (Idea board)"}


def _ytdlp_busy():
    """(studio.ytdeps round 3) what THIS process downloads with yt-dlp right now - a yt-dlp swap under it could break it ('' = none):
    a podcast / stream, a Video Reaper reference, a GTA 6 link, a Script Reaper voice-over, a Niche Finder or My voices job. A video
    the page makes runs in its own process: never this"""
    names = [t.name for t in threading.enumerate()]
    for pre, what in (("podcast-dl-", "a podcast / stream download"), ("reaper-dl-", "a Video Reaper reference download"),
                      ("gta6-link-", "a GTA 6 gameplay link download"), ("scripts-voice-", "a Script Reaper voice-over")):
        if any(n.startswith(pre) for n in names):
            return what
    m = sys.modules.get("app.niche_api")
    if m is not None:
        for j in list(getattr(m, "JOBS", {}).values()):
            if j.get("status") in ("queued", "running") and j.get("kind") not in ("ideas", "board_score"):   # (round 4: those two
                return _NICHE_WORDS.get(j.get("kind"), "a Niche Finder job")                                  #  never download)
    m = sys.modules.get("app.voices_api")
    if m is not None and any(t.get("status") == "running" for t in list(getattr(m, "TASKS", {}).values())):
        return "a My voices job"
    return ""


def _busy_now():
    """what THIS process is doing that a restart would cut off, in plain words (None = free). Requests made in the Claude console
    run in other processes and never count; the voice cloning set-up is its own process too."""
    try:
        w = jobs.WORKER.get("t")
        if jobs.QUEUE or (w is not None and w.is_alive()):  # RONA_APP_RUNS_PIPELINE=1: this page makes the video itself
            for j in list(jobs.JOBS.values()):
                if (j.get("options") or {}).get("runner") != "claude" and j.get("status") in ("running", "review", "queued"):
                    return f'the video "{j.get("title") or j.get("slug")}"' + (" (it waits for your review in My videos)" if j.get("status") == "review" else "")
            return "the video this page is making"
    except Exception:
        pass
    names = [t.name for t in threading.enumerate()]
    for pre, what in (("podcast-dl-", "a podcast / stream download"), ("reaper-dl-", "a Video Reaper reference download"),
                      ("scripts-voice-", "a Script Reaper voice-over"), ("premiere-export", "a Premiere Pro export"),
                      ("capcut-export", "a CapCut export"), ("gta6-tag-", "GTA 6 gameplay tagging"),
                      ("gta6-link-", "a GTA 6 gameplay link download"),
                      ("gta6-rockstar", "the Extended Look coming from Rockstar (GTA 6 pack)")):   # (2026-11-16 review: its job + conversion)
        if any(n.startswith(pre) for n in names):
            return what
    m = sys.modules.get("app.niche_api")
    if m is not None:
        for j in list(getattr(m, "JOBS", {}).values()):
            if j.get("status") in ("queued", "running"):
                return _NICHE_WORDS.get(j.get("kind"), "a Niche Finder job")
        if getattr(m, "STATE", {}).get("auto_busy"):
            return "the Niche Finder answer Claude is writing"
    m = sys.modules.get("app.scripts_api")
    if m is not None and getattr(m, "STATE", {}).get("busy"):
        return "the script Claude is writing (Script Reaper)"
    m = sys.modules.get("app.autopilot_api")
    if m is not None:
        what = getattr(m, "AP").busy()
        if what:
            return what + " (Autopilot)"
    m = sys.modules.get("app.voices_api")
    if m is not None and any(t.get("status") == "running" for t in list(getattr(m, "TASKS", {}).values())):
        return "a My voices job (saving or testing a voice)"
    m = sys.modules.get("app.thumbnail_api")
    if m is not None and getattr(m, "_BUSY", None):
        return "a thumbnail being made"
    with _INFLIGHT_LOCK:
        if _INFLIGHT["up"] > 0:
            return "a file upload"
    return None


def _rm(p):
    try:
        if p:
            os.remove(p)
    except OSError:
        pass


def _restart_fail(msg):
    with _RESTART_LOCK:
        RESTART.update(state="failed", error=msg, busy=None)
    print(f"[restart] {msg}", flush=True)


# ------------------------------------------------------------------ the licence while the studio runs
# The gate at the top checks the licence when the studio starts. A studio left running would otherwise go on making videos (page jobs,
# Autopilot) after its 32 days, or after a revocation reached this PC: it checks again every LICENCE_EVERY s (and when a restart's new
# studio did not start) and stops itself on a missing / expired / revoked licence - the same message as at the start, exit code 3.
LICENCE_EVERY = 60
_LICENCE, _LICENCE_LOCK = {"stopped": None}, threading.Lock()


def _licence_stop(why):
    """stop this studio: Autopilot's loop, the page jobs' running steps, then the server (the process exits with 3, like the gate)"""
    with _LICENCE_LOCK:
        if _LICENCE["stopped"]:
            return
        _LICENCE["stopped"] = why
    sys.stderr.write("\n[LICENSE] Rona Studio stopped: " + why + ".\n"
                     "[LICENSE] Licensed only to active Rona members (see LICENSE). (c) Rona\n\n")
    sys.stderr.flush()
    ap = sys.modules.get("studio.autopilot")
    if ap is not None:
        try:
            ap.stop_loop(0.1)
        except Exception:
            pass
    for rt in list(jobs.RT.values()):
        p = rt.get("proc")
        try:
            if p is not None and p.poll() is None:
                jobs.kill_tree(p)
        except Exception:
            pass
    threading.Thread(target=lambda: (time.sleep(15), os._exit(3)), daemon=True).start()   # never hang on a stuck thread
    if SERVE["srv"] is not None:
        SERVE["srv"].shutdown()                            # serve_forever() returns in __main__, which exits with 3
    else:
        os._exit(3)


def _licence_watch():
    unread = 0                                             # checks in a row where the file could not be read (a passing antivirus
    while not _LICENCE["stopped"]:                         # lock must not stop a render: 3 in a row = ~3 min, then it counts)
        time.sleep(LICENCE_EVERY)
        try:
            why = jobs.licence_problem()
        except Exception as e:                             # never let the watch end
            why = f"{jobs.UNREADABLE} ({type(e).__name__})"
        unread = unread + 1 if why and why.startswith(jobs.UNREADABLE) else 0
        if why and (not why.startswith(jobs.UNREADABLE) or unread >= 3):
            _licence_stop(why)


def _update_refresh(net=False, busy=False):
    """the update rule's decision for this copy: `rona_license.py gate --json` in its own process (the code on disk decides) ->
    jobs.UPDATE["g"]; a failure keeps the last value"""
    cmd = [sys.executable, os.path.join(jobs.ROOT, "rona_license.py"), "gate", "--json", "--by", "studio"]
    if net:
        cmd += ["--network", "--attempt"] + (["--busy"] if busy else [])
    try:
        r = subprocess.run(cmd, cwd=jobs.ROOT, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        lines = [x for x in (r.stdout or "").splitlines() if x.strip()]
        g = json.loads(lines[-1]) if lines else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    if not isinstance(g, dict) or not g.get("state"):
        return None
    jobs.UPDATE["g"] = g                                    # ("unknown" = a bug in the rule: never a stop - fails open)
    _UPD.update(head=_git_head(), at=time.time())
    if net:
        _UPD["net_at"] = time.time()
    return g


def _update_watch():
    """keeps jobs.UPDATE current: HEAD read every 10 s (a change = a fresh local decision at once), a local decision every 2 min,
    a network decision (it may run the update) every 30 min while the rule is due or stopped, the early one every 6 h while the
    studio is free. Never ends, never touches the licence watch (that one stops the studio)."""
    _UPD.setdefault("local_at", time.time())
    while True:
        time.sleep(10)
        try:
            _update_tick()
        except Exception:                                       # noqa: BLE001 - the watch never ends
            pass


def _update_tick(now=None):
    """one look of the watch -> what it did: "local" / "net" / "early" / None"""
    now = time.time() if now is None else now
    did = None
    g = jobs.UPDATE.get("g")
    if _git_head() != _UPD.get("head") or now - _UPD.get("local_at", 0) >= 120:
        g = _update_refresh(net=False) or g
        _UPD["local_at"], did = now, "local"
    st = (g or {}).get("state")
    due = st == "stopped" or bool((g or {}).get("need_net")) or (g or {}).get("why_not") in ("no attempt yet", "offline")
    if due and now - _UPD.get("net_at", 0) >= 1800:
        _UPD["net_at"] = now
        _update_refresh(net=True, busy=bool(_busy_now()))
        _UPD["local_at"], did = time.time(), "net"
    elif now - _UPD.get("early_at", 0) >= 6 * 3600 and _busy_now() is None:
        _UPD["early_at"] = now
        _update_refresh(net=True)
        _UPD["local_at"], did = time.time(), "early"
    if not jobs.update_stopped() and now - _UPD.get("pass_at", 0) >= 12 * 3600:   # the studio's pass for its job steps: renewed
        _UPD["pass_at"] = now                                   # while it is not stopped (a copied one ends 48 h after a stop)
        try:
            import rona_license as YL
            tok = YL._pass_new("app.server")
            if tok:
                os.environ["_RONA_UPD_JOB"] = tok
        except Exception:                                       # noqa: BLE001
            pass
    return did



RENDERER_EVERY = 60                                        # s between two looks of the studio's renderer check (10 s while it repairs)


def _renderer_watch(once=False):
    """the studio's own renderer check (2026-11-23, the owner's channel-workflow test: an EMPTY node_modules went unseen for 6 days):
    at its start, then every RENDERER_EVERY s - HyperFrames or its headless Chrome missing = put back by itself in the background
    (studio.renderer: npm ci from the lock file, a few minutes; the page's bar says it). A repair that failed is never tried again
    from here (a new video, a render step or the command by hand tries again: no loop). While one runs it looks every 10 s and
    wakes Autopilot when it ends (its render step waits for it). Only the files are looked at: a few stats a minute"""
    from studio import renderer as RR
    was = None
    while True:
        try:
            st = RR.ensure(why="studio")
            s = st.get("state")
            if s != was and (s != "ok" or was is not None):
                print(f"[renderer] {st.get('line')}", flush=True)
            if was == "running" and s != "running":
                ap = sys.modules.get("studio.autopilot")
                if ap is not None:
                    ap.wake("the renderer is installed" if s == "ok" else "the renderer's repair ended")
            was = s
        except Exception as e:                              # noqa: BLE001 - the watch never ends
            print(f"[renderer] the check did not run: {type(e).__name__}: {str(e)[:160]}", flush=True)
        if once:
            return was
        time.sleep(10 if was == "running" else RENDERER_EVERY)


def _restart_worker():
    try:
        _restart_steps()
    except Exception as e:                                 # never leave the state at "starting" (a later restart would be refused)
        _restart_fail(f"the restart stopped ({type(e).__name__}: {str(e)[:160]})")


def _restart_steps():
    port = SERVE["port"]
    ready = os.path.join(tempfile.gettempdir(), f"rona_studio_restart_{port}_{os.getpid()}.json")
    _rm(ready)
    try:
        from app.open import spawn                         # the same start as python -m app.open (no console window / nohup)
        p = spawn(port, extra=["--after", os.getpid(), "--ready", ready], env=_ENV0)
    except Exception as e:
        return _restart_fail(f"the new studio could not be started ({str(e)[:160]})")
    print(f"[restart] the new studio is starting (process {p.pid})", flush=True)
    t0 = time.time()
    while not os.path.exists(ready):                       # it writes the file once ALL its code imported fine
        if p.poll() is not None:
            why = jobs.licence_problem()
            if why:                                        # the new studio stopped on the licence: this one stops too (it never
                _restart_fail("the licence is not valid: " + why)    # keeps serving on a licence that ended)
                return _licence_stop(why)
            return _restart_fail("the new version did not start - the reason is in studio_server.log (tell Claude: restart my studio)")
        if time.time() - t0 > 90:
            try:
                p.kill()
            except OSError:
                pass
            return _restart_fail("the new version took too long to start - tell Claude: restart my studio")
        time.sleep(0.2)
    busy = _busy_now()
    if busy:                                               # something started in these seconds: the new one stops by itself
        _rm(ready)
        with _RESTART_LOCK:
            RESTART.update(state="busy", busy=busy, error=None)
        print(f"[restart] cancelled: {busy} started meanwhile", flush=True)
        return
    RESTART["state"] = "handover"
    print("[restart] the new studio is ready - this one stops now", flush=True)
    for _ in range(25):                                    # a click / save still being answered: up to 5 s to finish
        with _INFLIGHT_LOCK:
            if _INFLIGHT["n"] <= 0:
                break
        time.sleep(0.2)
    time.sleep(0.3)                                        # the last answers leave
    SERVE["srv"].shutdown()                                # serve_forever() returns in __main__, the process exits


@app.post("/api/restart")
def api_restart():
    """restart the studio so it runs the code on disk. Only this PC (Host / Origin checks + JSON + a local client). Answers at once:
    {"ok": true, "boot": <this process>} (the page then waits for another boot on /api/version), or 409 {"busy": "<what>"} while
    this process makes a video / downloads / writes / receives an upload - nothing is cut off."""
    _same_page()
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    if SERVE["srv"] is None:
        return jsonify(error="This studio was not started with start_app, so it cannot restart itself - close it and start it again"), 409
    with _RESTART_LOCK:
        if RESTART["state"] in ("starting", "handover"):
            return jsonify(ok=True, boot=BOOT, already=True)
        busy = _busy_now()
        if busy:
            return jsonify(busy=busy), 409
        RESTART.update(state="starting", error=None, busy=None)
    threading.Thread(target=_restart_worker, daemon=True, name="studio-restart").start()
    return jsonify(ok=True, boot=BOOT)


def _argv(name):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else None


def _port_answers(port):
    import socket
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def _handover(old_pid, port, ready):
    """started by POST /api/restart: tell the old studio this one is ready (all its code imported), then wait until the old one
    has exited and the port is free. False = do not serve (the old one cancelled - a job started - or it never stopped)."""
    from studio.joblock import _alive
    if ready:
        try:
            with open(ready, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "boot": BOOT}, f)
        except OSError:
            ready = None
    t0 = time.time()
    while _alive(old_pid) or _port_answers(port):
        if ready and not os.path.exists(ready):
            print("[restart] cancelled by the running studio - this one does not start", flush=True)
            _gpu_abandon("the studio started a job meanwhile, so it did not restart")
            return False
        if time.time() - t0 > 60:
            print(f"[restart] the old studio did not stop (or another program answers on port {port}) - this one does not start", flush=True)
            _rm(ready)
            _gpu_abandon(f"the studio did not restart: another studio or program still answers on port {port} (two studios "
                         f"running? close the extra studio window)")
            return False
        time.sleep(0.2)
    _rm(ready)
    print(f"[restart] the old studio stopped after {time.time() - t0:.1f} s", flush=True)
    return True


_GPU = []


def _gpu_mod():
    """tools/gpu_setup.py, loaded by path once (it is no package) - None when it cannot load"""
    if not _GPU:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("rona_gpu_setup", os.path.join(jobs.ROOT, "tools", "gpu_setup.py"))
            G = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(G)
            _GPU.append(G)
        except Exception as e:
            print(f"[gpu] tools/gpu_setup.py did not load: {e}", flush=True)
            _GPU.append(None)
    return _GPU[0]


def _gpu_abandon(reason):
    """a restart that does not happen: a GPU install ensure asked it for gets its answer now (not after 45 minutes)"""
    try:
        G = _gpu_mod()
        if G is not None:
            G.abandon_pending(reason)
    except Exception:
        pass


def _gpu_start(port):
    """tools/gpu_setup.py studio_start() (2026-11-09): THE INSTALL LOCK + this port's studio-start lock - while PyTorch is being
    installed / repaired, another studio binds the port or a step loads PyTorch, this start waits (a second studio never serves
    during an install, two installs never overlap, app.open / Autopilot start no second studio meanwhile); then a GPU install
    ensure asked for (or a repair) runs here, before anything is served. -> the held locks (released once the port is bound),
    None = another studio serves or is starting (this one stops), "nolock" = start anyway. Never stops the start by itself"""
    try:
        G = _gpu_mod()
        if G is not None:
            return G.studio_start(port, _port_answers)
    except Exception as e:
        print(f"[gpu] the GPU step at start did not run: {e}", flush=True)
    return None if _port_answers(port) else "nolock"      # (without the GPU tool: never a second studio next to a serving one)


def _live_check():
    """the Watch live form before anything is saved -> an error response (the page shows live.err.<code>) or None"""
    from studio import livesrc as S, livewatch as LW
    site, login, bad = S.parse_source(request.form.get("live_channel"))   # (YouTube: only while YouTube Live is unlocked)
    if bad:
        return jsonify(error={"vod_link": "That is a past broadcast or a clip - use Paste a link", "kick": "Kick cannot be watched live",
                              "youtube": "YouTube live is not watched here - paste the VOD link",
                              "youtube_locked": "YouTube lives: coming soon - Twitch channels can be watched now",
                              "clip": "That is a YouTube clip, not a live - use Paste a link", "not_twitch": "Only Twitch channels "
                              "can be watched live", "empty": "Type a Twitch channel"}.get(bad, "That is not a Twitch channel name"),
                       code=bad), 400
    ok, why = S.ready(site)
    if not ok:
        return jsonify(error=why, code="setup"), 400
    if (request.form.get("live_rights") or "") not in LW.RIGHTS_KEYS:
        return jsonify(error="Say whose stream it is", code="need_rights"), 400
    if len(LW.live_watches()) >= LW.MAX_WATCHES:
        return jsonify(error=f"{LW.MAX_WATCHES} streams are watched already - stop one first", code="max_watches"), 409
    if LW.free_gb() < LW.FLOOR_GB + 4:
        return jsonify(error=f"Only {LW.free_gb():.0f} GB free - the watcher needs at least {LW.FLOOR_GB + 4:.0f} GB", code="disk"), 400
    return None


def _live_start(opts):
    """POST /api/podcast with source=live: the stream request (status recording) + its watch, started detached"""
    from app import podcast as PC
    from studio import livesrc as S, livewatch as LW
    site, login, _ = S.parse_source(request.form.get("live_channel"))

    def num(k, d, lo, hi, cast=float):
        return max(lo, min(hi, cast(request.form.get(k) or d)))
    try:
        q = request.form.get("live_quality") or "720p60"
        q = q if q in ("720p60", "480p", "best") else "720p60"
        mh, mn = num("live_max_h", 8, 1, 12), num("live_min", 5, 2, 200, int)
        b4, af = num("live_before", 20, 5, 60), num("live_after", 10, 5, 30)
    except ValueError:
        return jsonify(error="Check the numbers under Advanced", code="bad"), 400
    o = dict(opts, live_rights=request.form.get("live_rights"))
    j = PC.new_live_request(request.form.get("title", "").strip()[:80], login, o, site=site)
    LW.create(login, context="clip", rights=request.form.get("live_rights"), slug=j["slug"], quality=q, min_=mn, before=b4,
              after=af, max_h=mh, request=j["slug"], stream_type=(j.get("options") or {}).get("stream_type"), site=site)
    try:
        LW.start(j["slug"], say=lambda x: print("[live] " + x, flush=True))
    except BaseException as e:                          # noqa: BLE001 - the request says why (never left "recording" with nothing)
        jp = os.path.join(jobs.PROJ, j["slug"], "job.json")
        jj = json.load(open(jp, encoding="utf-8"))
        jj.update(status="error", error=f"The live watcher did not start: {e}")
        PC._save(jp, jj)
    jobs.sync_disk()
    return jsonify(jobs.view(jobs.JOBS.get(j["id"], j), True))


def _resume_downloads():
    """the page server (re)starts: link downloads it was running when it stopped (Podcast Reaper "Paste a link", Rona Studio train cards)
    continue by themselves - a request never stays at "downloading" forever. A download another process still runs is left alone.
    Not while the 48-hour update rule stops this copy (they resume once the update is in)."""
    import threading
    if jobs.update_stopped():
        print("[resume] skipped: the studio needs its update", flush=True)
        return
    try:
        from app import podcast as PC
        for slug in PC.interrupted():                      # a download that stopped, or Score Ladder streams still to download
            threading.Thread(target=PC.resume, args=(slug,), daemon=True, name=f"podcast-dl-{slug}").start()
            print(f"[resume] podcast download {slug}")
    except Exception as e:
        print(f"[resume] podcast downloads: {e}")
    try:
        from studio import user_styles as U
        for r in U.requests():
            if r.get("status") == "downloading" and r.get("url") and not r.get("addon") and not U.download_alive(r["id"]):
                threading.Thread(target=U.download_ref, args=(r["id"], r["url"]), daemon=True, name=f"reaper-dl-{r['id']}").start()
                print(f"[resume] reference download {r['id']}")
    except Exception as e:
        print(f"[resume] reference downloads: {e}")
    try:                                                   # (V5.1) live watches whose process died (a PC restart) carry on
        from studio import livewatch as LW                 # (at most 5 restarts an hour each; the brain's watchdog does the same)
        for slug in LW.resume_dead(say=lambda x: print("[resume] " + x, flush=True)):
            print(f"[resume] live watch {slug}")
    except Exception as e:
        print(f"[resume] live watches: {e}")
    try:                                                   # (V5) a Channel Analyzer that died mid-run (a PC restart) carries on, at
        from studio import chananalyze as CA               # most twice (studio/chananalyze.py resume_dead)
        for sid in CA.resume_dead():
            print(f"[resume] Channel Analyzer {sid}")
    except Exception as e:
        print(f"[resume] Channel Analyzer: {e}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    from studio import urlorder as _urlorder                  # (V5.1 fix, 2026-11-17) yt-dlp's urllib3 patch BEFORE streamlink's, whichever
    _urlorder.ensure()                                        #  page loads first: streamlink first + a later yt-dlp import broke every
    #                                                           requests call of this server ("no attribute 'sub'"); here, before the
    #                                                           handover, its ~0.5 s never adds to a restart's down time
    PORT = int(_argv("--port") or os.environ.get("RONA_PORT") or 8765)    # --port: a second studio for tests (members: always 8765)
    if _argv("--after") and not _handover(int(_argv("--after")), PORT, _argv("--ready")):
        sys.exit(0)
    _gpu_lock = _gpu_start(PORT)                              # (start_app while the hidden studio runs, a start racing another one:
    if _gpu_lock is None:                                     #  it stops here; the install lock: waits for an install, runs a pending one)
        print(f"The studio is already running (or starting) on port {PORT}: open http://localhost:{PORT} (this window can be "
              f"closed)", flush=True)
        sys.exit(0)
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)     # the page polls every 3 s: no request line per poll
    from werkzeug.serving import BaseWSGIServer, make_server  # = app.run(threaded=True), plus a handle to stop it for a restart
    if os.name == "nt":                                       # (werkzeug sets SO_REUSEADDR: on Windows that lets a 2nd studio bind next
        BaseWSGIServer.allow_reuse_address = False            #  to a listening one - without it the port itself refuses a 2nd studio)
    try:
        _srv = make_server("127.0.0.1", PORT, app, threaded=True)
    except SystemExit:                                        # (werkzeug: "Port ... is in use by another program")
        print(f"Another studio (or program) already serves port {PORT} - this one stops: open http://localhost:{PORT}", flush=True)
        raise
    if hasattr(_gpu_lock, "release"):
        _gpu_lock.release()                                   # (bound: an install may start now - it asks this studio to restart)
    print(f"Open http://localhost:{PORT}", flush=True)
    try:                                                      # the 48-hour update rule: decided once now (local), then watched
        _update_refresh(net=False)
    except Exception:                                         # noqa: BLE001
        pass
    _UPD["early_at"] = time.time() - 6 * 3600 + 300           # (its first early look 5 minutes after the start)
    _UPD["pass_at"] = time.time()                             # (its pass came with the licence check at import)
    threading.Thread(target=_update_watch, daemon=True, name="update-watch").start()

    def _cookie_sweep():                                      # (security report 1, M-04) the YouTube login copies that ended / killed
        while True:                                           #  downloads left in the temp folder go (studio.cookiecopy.sweep) - at
            try:                                              #  the start, in the background, then every hour while the studio runs
                from studio import cookiecopy as _CCP         #  (a run by hand that was killed: its copies never wait for the next
                _CCP.sweep()                                  #  start); a running download's copies stay
            except Exception:                                 # noqa: BLE001 - a clean-up never stops the studio
                pass
            time.sleep(3600)
    threading.Thread(target=_cookie_sweep, daemon=True, name="cookie-sweep").start()
    threading.Thread(target=_renderer_watch, daemon=True, name="renderer-watch").start()   # the start check of the renderer, then
    #                                                           every minute: a missing one is repaired in the background (2026-11-23)
    try:                                                      # (bug mxcc6o42) an antivirus's TLS key-log path that stops working
        from studio import tlsenv as _tlsenv                  #  while this studio runs is set aside within seconds: every HTTPS
        _tlsenv.guard()                                       #  request of the studio failed until it was closed and started anew
    except Exception:                                         #  (live_output() above does it too: this line is the studio's own)  # noqa: BLE001
        pass
    _resume_downloads()                                       # (only the studio that owns the port)
    SERVE.update(srv=_srv, port=PORT)
    try:                                                      # this studio owns the port now: the requests a stop cut off read
        n_ = jobs.persist_interrupted()                       # "interrupted" on disk too (Autopilot resumes its render, the heavy-jobs
        if n_:                                                # count never sees a job nothing runs)
            print(f"[jobs] {n_} request(s) the last stop cut off are marked interrupted", flush=True)
    except Exception as e:
        print(f"[jobs] could not mark the interrupted requests: {e}", flush=True)
    try:
        from studio import autopilot as _AP                   # the Autopilot loop starts now (not during a restart handover)
        _AP.mark_serving()
    except Exception:
        pass
    threading.Thread(target=_licence_watch, daemon=True, name="licence-watch").start()
    try:
        _srv.serve_forever()                                  # Ctrl+C ends it too
    finally:
        _srv.server_close()
    if _LICENCE["stopped"]:
        os._exit(3)
    if RESTART["state"] == "handover":
        print("[restart] stopped: the new version took over", flush=True)
        threading.Thread(target=lambda: (time.sleep(10), os._exit(0)), daemon=True).start()   # never hang on a stuck thread
        sys.exit(0)
