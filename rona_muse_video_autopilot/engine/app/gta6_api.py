# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GTA 6 Farm page + API (/gta6, studio/gta6.py): the launch calendar, the GTA 6 formats -> Script Reaper requests, the official
footage pack (download in the background), My gameplay (upload -> tag), today's GTA 6 news -> a daily-news script, the GTA 6
feed for My feeds, breakout channels (+ a fresh Niche Finder search), the stream-clipping preset, this week's format numbers (by
themselves once a day + Refresh) and the idea lab (studio/gta6lab.py: the evidence for an idea, Claude's trending ideas and checks of
the member's own idea, idea -> script). Every long job runs in the background; GET /api/gta6 only reads files (no YouTube call - it
starts the daily format refresh in the background when the numbers are 20 h old).
The My gameplay checklist (2026-11-12, other creators' gameplay as the member's choice): Paste a link = POST /api/gta6/gameplay/link
(only the clip's window downloads, in the background - studio.gtalink; GET /api/gta6/gameplay/link/<id> = its state), Let Claude
find it / Find all my missing shots = POST /api/gta6/capture/find (requests on the script's capture data -> "find my GTA shots");
both need the page's script and its consent first (409 "consent" until the member pressed OK on the notice: consent: true records
it); Turn off = POST /api/gta6/capture/consent {on: false}. The page sends its Game picker with every call (X-GTA-Game): the
checklist shows that game's recordings (the GTA 5 rehearsal). The Footage tab's first card (2026-11-17, "Get gameplay from a link",
always there): the same POST with NO cue = a clip for no shot and no script, its consent kept on the clip (GET /api/gta6 "own_ok":
the member's OK is on record - the page asks no notice).
The official pack (2026-11-16): GET /api/gta6 carries "watch" (the new-upload watcher's last answer: Rockstar's newer official uploads,
in this PC's pack) and starts the watcher's look in the background at most once a day; Get it from Rockstar = GET
/api/gta6/pack/rockstar/<name> (the size, the free space, the conversion time - what the page's box shows first) + POST
/api/gta6/pack/rockstar {name, confirm_age: true} (only with the member's own age confirmation - the box they tick themselves).
AI-first gameplay (V5.1, studio/gtafill.py): POST /api/gta6/consent = the member's ONE switch (on only with consent: true - their own
click on the strip; off after the page's ask box); POST /api/gta6/fill = Fill my shots / Fill the other N shots; a page view starts the
fill by itself at most every 10 min when gtafill.due() says so (the switch on - never under the 48-h update stop or a YouTube block;
before the GTA 6 tools' gates open - gtacue.gates_open, 2026-11-17 14:45 UTC - only the GTA 5 rehearsal)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, tempfile, threading, time

from flask import Blueprint, abort, jsonify, request, send_file, send_from_directory

from studio import gta6 as G
from studio import gta6lab as L

bp = Blueprint("gta6", __name__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_NEWS_BG = {"t": 0}
_HEAT_BG = {"t": 0}
_WATCH_BG = {"t": 0}                                    # (2026-11-16) the new-upload watcher's look, started by a page view
_FILL_BG = {"t": 0}                                     # (V5.1) the AI fill's background start, by a page view (at most every 10 min)


@bp.get("/gta6")
def gta6_page():
    return send_from_directory(STATIC, "gta6.html")


FONTS = {"Archivo-900i.ttf", "Lobster-Regular.ttf", "Inter.ttf"}      # OFL fonts of library/fonts the page uses (no other file)


@bp.get("/gta6/font/<name>")
def gta6_font(name):
    if name not in FONTS:
        abort(404)
    r = send_from_directory(os.path.join(G.ROOT, "library", "fonts"), name, mimetype="font/ttf")
    r.headers["Cache-Control"] = "public, max-age=604800"
    return r


def _game_asked():
    """the game of the drop zone's Game picker the page sends with every call (header X-GTA-Game, or ?game=): the checklist shows
    that game's recordings (an older game = the rehearsal) - None for GTA 6 / nothing / an unknown value"""
    try:
        g = G.gp_game((request.headers.get("X-GTA-Game") or request.args.get("game") or "").strip()[:20] or None)
    except (SystemExit, RuntimeError):                  # (an unknown game; outside a request)
        return None
    return None if g == "gta6" else g


def _capture():
    """the newest GTA script's shots to record (My gameplay checklist, for the page's game) - never breaks the page"""
    try:
        return G.capture_view(_game_asked())
    except Exception:                                   # noqa: BLE001
        return None


def _links():
    """the newest Paste-a-link downloads (their row chips) - never breaks the page"""
    try:
        from studio import gtalink as GL
        return GL.jobs(10)
    except Exception:                                   # noqa: BLE001
        return []


def _own_ok():
    """the member's OK for clips pasted with no shot is on record (such a clip is in My gameplay, its OK newer than the switch's last
    off) - or (V5.1) the member's switch is on: the link row asks no notice"""
    try:
        from studio import gtacue as GC
        return GC.member_on() or bool(GC.own_clips())
    except Exception:                                   # noqa: BLE001
        return False


def _ai():
    """(V5.1) the AI fill's block for the page (studio.gtafill.view: the switch, the job, the page's script's counts) - never breaks"""
    try:
        from studio import gtafill as GF
        return GF.view(_game_asked())
    except Exception:                                   # noqa: BLE001
        return None


def _link_own(d, lang, shotless):
    """(V5.1, 3.4) the consent a pasted link carries ON its clip: the member's switch on -> {t, via, member: the switch's t}; else
    the per-clip OK - the page's notice OK'd now (own_ok true; a link with no shot: consent true, as before) or an OK on record after
    the switch's last off ("again") -> the record, else None"""
    from studio import gtacue as GC
    M = GC.member_consent()
    if M["on"] is True:
        return {"t": round(time.time(), 3), "via": "page", "member": M["t"], **({"lang": lang} if lang else {})}
    return GC.own_record(d.get("own_ok") is True or (shotless and d.get("consent") is True), via="page", lang=lang)


def _view():
    # (2026-11-22) one poll_scope: the checklist, the AI fill's block and its due() check My gameplay / the shot list once a view
    with G.poll_scope():
        st = G.status()
        # (2026-11-22 review) state.json read ONCE for the jobs below: it keeps every recording's tag_ entry, and a G.job() each
        # parsed all of it again (N x N a poll); seen = each other process's pid asked once
        S, seen = G._st(), {}
        jobs = {k: G.job_of(S, k, seen) for k in ("download", "news", "hunt", "heat", "rockstar")}
        from app import jobs as _J
        stopped = _J.update_stopped()                   # the 48-hour update rule: no background work started from a page view
        gp = G.gameplay_list()
        for g in gp:
            g["job"] = G.job_of(S, "tag_" + g["id"], seen)
        news = G._j(G.NEWS_P, {}) or {}
        if not stopped and time.time() - news.get("fetched", 0) > 3 * 3600 and jobs["news"].get("status") != "running" and time.time() - _NEWS_BG["t"] > 600:
            _NEWS_BG["t"] = time.time()                 # the headlines refresh by themselves every 3 h while the page is open (RSS, not YouTube)
            G._bg(G.news, 48, True)
            jobs["news"] = {"status": "running"}        # (the page polls fast until they are in)
        if not stopped and time.time() - _HEAT_BG["t"] > 600 and L.heat_due():   # this week's format numbers: by themselves once a day (YouTube, ~20 requests)
            _HEAT_BG["t"] = time.time()
            G._bg(L.heat_refresh)
            jobs["heat"] = {"status": "running", "done": 0, "total": 0}
        if not stopped and time.time() - _WATCH_BG["t"] > 600 and G.watch_due():   # (2026-11-16) Rockstar's channel: its newer official
            _WATCH_BG["t"] = time.time()                                            # uploads, at most once a day (one flat YouTube list)
            G._bg(G.official_watch)
        if not stopped and L._AUTO["ok"] and L.requests("waiting") and not L._AUTO_LOCK.locked():
            L.kick()                                    # an idea request left waiting (a restart) runs on in auto mode
        _fill_bg(stopped)                               # (V5.1) Claude fills the gameplay shots by itself (the member's switch on)
        try:
            fs = G.feed_section()
        except Exception:                               # noqa: BLE001
            fs = None
        f = G.farm()
        H = L.heat()
        return {"status": st, "formats": G.formats(), "styles": G.styles(), "mine": _my_styles(), "myclips": _my_clip_styles(),
                "notes": G.notes(), "notes_max": G.NOTES_MAX,
                "pack": G.pack(), "watch": G.official_new(), "gameplay": gp, "capture": _capture(), "links": _links(), "own_ok": _own_ok(),
                "ai": _ai(),
                "news": news, "hunt": G.hunt(),
                "heat": {"checked": H.get("checked"), "measured": f.get("updated")}, "lab": L.view(),
                "feed": {"id": fs["id"], "name": fs["name"]} if fs else None, "jobs": jobs, "phases": f["phases"], "dates": f["dates"],
                "rules": f.get("rules", []), "money": f.get("money"), "clip": G.CLIP, "now": time.time()}


def _fill_bg(stopped=False):
    """(V5.1, AI-first gameplay) the page's view starts the fill by itself (studio.gtafill.due: the member's switch on, no fill
    running, YouTube not blocking, the day's caps left, a script with work now - before the gates open only the GTA 5 rehearsal) - at
    most once every 10 min, never under the 48-h update stop -> True when it started one. Never breaks the page"""
    if stopped or time.time() - _FILL_BG["t"] <= 600:
        return False
    try:
        from studio import gtafill as GF
        d = GF.due(_game_asked())
        if not d:
            return False
        _FILL_BG["t"] = time.time()
        GF.kick(d[0], how="auto", game=d[1])
        return True
    except Exception:                                   # noqa: BLE001
        return False


def _page_script(d=None):
    """the script the page's list shows (capture_view for its Game picker), or the one it sent"""
    sid = _sid(d or {}) if d else None
    if sid:
        return sid
    cv = _capture()
    return (cv or {}).get("script")


def _my_styles():
    """the member's own GTA styles (the Styles tab's "Add my style" = a Video Reaper channel request, niche "GTA 6"): newest first,
    with where each one is (waiting for "reap my style" / being built / ready) and its preview once built"""
    try:
        from studio import user_styles as U
        rs = U.requests()
    except Exception:                                   # noqa: BLE001
        return []
    out = []
    for r in rs:
        if r.get("pack") or "gta" not in str(r.get("niche") or "").lower() or r.get("format") not in (None, "", "long"):
            continue                                    # (catalog styles only: a clip style shows in the Clips tab's styles)
        fl = r.get("files") or []
        has = lambda n: n in fl or any(str(x).endswith("/" + n) or str(x) == n for x in fl)
        out.append({"id": r.get("id"), "name": r.get("name"), "status": r.get("status"), "stage": r.get("stage"), "pct": r.get("pct"),
                    "created": r.get("created"), "detail": r.get("detail"),
                    "preview": f"/user_styles/{r.get('id')}/preview.mp4" if has("preview.mp4") else None,
                    "poster": f"/user_styles/{r.get('id')}/poster.jpg" if has("poster.jpg") else None})
    return sorted(out, key=lambda x: -(x.get("created") or 0))


def _my_clip_styles():
    """the member's OWN clip styles (a Video Reaper "short" request of theirs, built style packs never): the Clips desk ticks them
    among the GTA styles and marks them YOURS"""
    try:
        from studio import user_styles as U
        return [r.get("id") for r in U.requests() if not r.get("pack") and r.get("format") == "short"]
    except Exception:                                   # noqa: BLE001
        return []


@bp.get("/api/gta6")
def gta6_state():
    return jsonify(_view())


@bp.post("/api/gta6/resolve")
def gta6_resolve():
    """Add my style / Bring your clip style: a PLAYLIST link -> its most-watched video (the Video Reaper takes a video or a channel,
    never a playlist); any other link comes back as it is (playlist false). One flat YouTube read under the shared lock, cached 1 h."""
    link = str((request.get_json(force=True, silent=True) or {}).get("link") or "").strip()[:400]
    m = re.search(r"[?&]list=([A-Za-z0-9_-]{10,64})", link)
    if not m or not re.search(r"(^|[/.])(youtube\.com|youtu\.be)(/|$)", link, re.I):
        return jsonify(link=link, playlist=False)
    try:
        top = G.playlist_top(m.group(1))
    except Exception as e:                              # noqa: BLE001
        return jsonify(error=f"Could not read that playlist ({str(e)[:120]}) - paste one of its videos or the channel instead"), 400
    if not top:
        return jsonify(error="That playlist is empty or private - paste one of its videos or the channel instead"), 400
    v = top[0]
    return jsonify(playlist=True, link=f"https://www.youtube.com/watch?v={v['id']}", title=v.get("title") or "", views=v.get("views"),
                   n=len(top))


@bp.post("/api/gta6/notes")
def gta6_notes():
    """the member's notes for Claude (Today: Your notes for Claude) - every GTA 6 script, idea and video follows them"""
    text = (request.get_json(force=True, silent=True) or {}).get("text")
    if not isinstance(text, str):
        return jsonify(error="notes must be text"), 400
    return jsonify(notes=G.set_notes(text), max=G.NOTES_MAX)


def _auto():
    """the Script Reaper's auto mode (a logged-in `claude` on this PC): start the writer like the Script Reaper page does"""
    try:
        from app import scripts_api as SA
        if SA._auto_available():
            threading.Thread(target=SA._run_auto, daemon=True).start()
            return True
    except Exception:                                   # noqa: BLE001
        pass
    return False


@bp.post("/api/gta6/write")
def gta6_write():
    d = request.get_json(force=True, silent=True) or {}
    try:
        r = G.write(str(d.get("format") or ""), d.get("topic"), d.get("minutes") or None, d.get("seconds") or None,
                    d.get("lang") or None, d.get("notes") or None)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(id=r["id"], auto=_auto())


@bp.post("/api/gta6/heat/refresh")
def gta6_heat_refresh():
    if L.heat_running():
        return jsonify(error="busy"), 409
    G._bg(L.heat_refresh, True)
    time.sleep(0.3)
    return jsonify(_view())


@bp.post("/api/gta6/lab/search")
def gta6_lab_search():
    text = " ".join(str((request.get_json(force=True, silent=True) or {}).get("text") or "").split())
    if len(text) < 3:
        return jsonify(error="short"), 400
    try:
        L.search_bg(text)
    except SystemExit as e:
        return jsonify(error=str(e)), 409
    time.sleep(0.2)
    return jsonify(_view())


@bp.post("/api/gta6/lab/trend")
def gta6_lab_trend():
    d = request.get_json(force=True, silent=True) or {}
    try:
        L.trend(d.get("angle") or None, d.get("lang") or None, bg=True)
    except SystemExit as e:
        return jsonify(error=str(e)), 409
    time.sleep(0.2)
    return jsonify(_view())


@bp.post("/api/gta6/lab/check")
def gta6_lab_check():
    d = request.get_json(force=True, silent=True) or {}
    try:
        L.check(d.get("text"), d.get("title"), d.get("idea") or None, d.get("lang") or None, bg=True)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    time.sleep(0.2)
    return jsonify(_view())


@bp.post("/api/gta6/lab/write")
def gta6_lab_write():
    d = request.get_json(force=True, silent=True) or {}
    try:
        r = L.write_idea(str(d.get("idea") or ""), d.get("lang") or None, d.get("minutes") or None, d.get("seconds") or None)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(id=r["id"], auto=_auto())


@bp.post("/api/gta6/lab/dismiss")
def gta6_lab_dismiss():
    try:
        L.dismiss(str((request.get_json(force=True, silent=True) or {}).get("idea") or ""))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view())


@bp.post("/api/gta6/news/refresh")
def gta6_news_refresh():
    if G.job("news").get("status") == "running":
        return jsonify(_view())
    G._bg(G.news, 48, True)
    time.sleep(0.3)
    return jsonify(_view())


@bp.post("/api/gta6/news/write")
def gta6_news_write():
    d = request.get_json(force=True, silent=True) or {}
    try:
        r = G.news_write(int(d.get("minutes") or 10), d.get("lang") or None)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(id=r["id"], auto=_auto())


@bp.post("/api/gta6/pack/download")
def gta6_pack_download():
    d = request.get_json(force=True, silent=True) or {}
    if G.job("download").get("status") == "running":
        return jsonify(error="busy"), 409
    names = [n for n in (d.get("names") or []) if re.fullmatch(r"[a-z0-9_]{2,30}", str(n))] or None
    G._bg(G.pack_download, names)
    time.sleep(0.3)
    return jsonify(_view())


@bp.get("/api/gta6/pack/rockstar/<name>")
def gta6_pack_rockstar_info(name):
    """(2026-11-16) what the page's Get it from Rockstar box shows BEFORE anything downloads: the size, the free space, what it needs,
    the conversion time and its encoder (studio.gta6.rockstar_info - no network)"""
    if not re.fullmatch(r"[a-z0-9_]{2,30}", name or ""):
        abort(404)
    try:
        return jsonify(G.rockstar_info(name))
    except SystemExit:
        abort(404)


@bp.post("/api/gta6/pack/rockstar")
def gta6_pack_rockstar():
    """(2026-11-16) Get it from Rockstar: {name, confirm_age} - a pack video YouTube refused for age (the Extended Look), from Rockstar's
    own site. Only with the member's OWN age confirmation: confirm_age true = they ticked the box in the page's own box themselves (the
    studio never answers an age check and keeps no date of birth). One at a time, never beside the pack's own download, refused
    without the free space -> the job in the background (job "rockstar": its progress on the pack card)."""
    d = request.get_json(force=True, silent=True) or {}
    name = str(d.get("name") or "")
    if not re.fullmatch(r"[a-z0-9_]{2,30}", name):
        return jsonify(error="name", code="name"), 400
    if d.get("confirm_age") is not True:
        return jsonify(error="Rockstar asks you to confirm your age first: tick the box in the window", code="age"), 400
    try:
        info = G.rockstar_info(name)
    except SystemExit as e:
        return jsonify(error=str(e), code="source"), 400
    if G.job("rockstar").get("status") == "running" or G.job("download").get("status") == "running":
        return jsonify(error="busy", code="busy"), 409
    if not info["space_ok"]:
        return jsonify(error=f"not enough free space: {info['free_gb']} GB free, it needs about {info['need_gb']} GB", code="space",
                       free_gb=info["free_gb"], need_gb=info["need_gb"]), 409
    G._bg(G.pack_rockstar, name, True, thread=f"gta6-rockstar-{name}")   # (2026-11-16 review: a studio restart waits for it -
    time.sleep(0.3)                                                      # app/server.py _busy_now; a restart killed it before)
    return jsonify(_view())


@bp.post("/api/gta6/gameplay")
def gta6_gameplay_add():
    """the member's own recordings (one or more files): saved, then tagged one after another in the background. Form fields (2026-11-11):
    game (gta6 | gta5 | online | sa | iv | rdr2 - an older game's capture only goes on lines about that game), cue (the capture
    list's shot it records - only for ONE file; several files: each file's own name, cue07_...), script (that list's script)"""
    files = [f for f in request.files.getlist("video") if f and f.filename]
    if not files:
        return jsonify(error="no file"), 400
    game = (request.form.get("game") or "").strip() or None
    try:
        game = G.gp_game(game)
    except SystemExit:
        return jsonify(error="game"), 400
    cue = G.cue_id(request.form.get("cue")) if len(files) == 1 else None
    script = (request.form.get("script") or "").strip()[:80] or None
    ids = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in G.GP_EXT:
            return jsonify(error="type", name=f.filename), 400
        os.makedirs(G.GP_D, exist_ok=True)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext, dir=G.GP_D)
        tmp.close()
        f.save(tmp.name)
        ids.append(G.gameplay_add(tmp.name, name=os.path.splitext(os.path.basename(f.filename))[0], move=True,
                                  game=game if game != "gta6" else None, cue=cue, script=script))

    def tag_all():
        for gid in ids:
            try:
                G.gameplay_tag(gid)
            except BaseException as e:                  # noqa: BLE001 - the card shows the error
                print("[gta6] tag failed:", gid, str(e)[:160])
    threading.Thread(target=tag_all, daemon=True, name="gta6-tag-all").start()   # (a studio restart waits for it: _busy_now)
    return jsonify(dict(_view(), added=ids))


def _sid(d):
    """the page's script id (its checklist's) -> the id, or None when none is sent / no such script is on this PC"""
    sid = re.sub(r"[^A-Za-z0-9_.-]", "", str((d or {}).get("script") or ""))[:80] or None
    return sid if sid and G.cap_exists(sid) else None


def _consent_ok(sid, d):
    """the script's consent (other creators' clips in the videos made from it): already given, or given now (the page's OK on the
    notice: consent true - the member pressed it; also after they turned it off) -> None, else the 409 answer that makes the page
    show the notice. sid must be a script of this PC (_sid): no script = nothing to consent to (the caller answers 400)"""
    from studio import gtacue as GC
    if GC.script_mode(sid) in ("member", "script"):     # (V5.1: the member's switch on, or the script's own OK newer than its off)
        return None
    if d.get("consent") is not True:
        return jsonify(error="consent", code="consent"), 409
    lang = re.sub(r"[^A-Za-z-]", "", str(d.get("lang") or ""))[:8] or None
    if not GC.consent(sid, True, via="page", lang=lang, say=lambda *a, **k: None):
        return jsonify(error=f"no script {sid}", code="script"), 400
    return None


@bp.post("/api/gta6/gameplay/link")
def gta6_gameplay_link():
    """Paste a link (a shot of the checklist): {url, cue, from, to, script, game, consent, lang} -> only that clip's window downloads
    in the background in this server (studio.gtalink: the tool's own window download, the YouTube lock + a lane, one page read),
    then it is tagged -> {id, job} at once; the page polls GET /api/gta6/gameplay/link/<id>. Refusals the page can say at once:
    400 {error, code, params} (a playlist, another site, a window over 60 s, no script ...); a GTA 6 link before its release day
    goes like any other (2026-11-17, Rona: "open it fully ... no restriction" - the page shows one plain line instead). The
    script comes first: the clip is for the page's own script and its consent (the member's OK) is checked on THAT id.
    No cue (2026-11-17, the Footage tab's first card "Get gameplay from a link" - with or without a GTA 6 script): a clip for no shot
    and no script, the same rules; its consent is the member's OWN OK kept on the clip (consent: true = they pressed OK on the
    page's notice now; else their OK on record for an earlier such clip - studio.gtacue.own_record - or 409 "consent": the page asks)"""
    from studio import gtacue as GC, gtalink as GL, linkdl
    d = request.get_json(force=True, silent=True) or {}
    shotless = d.get("cue") in (None, "")
    try:
        req = GL.check_request(str(d.get("url") or "")[:700], d.get("cue"), d.get("from"), d.get("to"), d.get("game"), shotless=shotless)
    except GL.Refused as e:
        return jsonify(error=str(e), code=e.why, params=e.params), 400
    lang = re.sub(r"[^A-Za-z-]", "", str(d.get("lang") or ""))[:8] or None
    own = None
    if shotless:                                        # (no script: nothing of a script is read, chosen or recorded)
        sid, own = None, _link_own(d, lang, True)
        if not own:
            return jsonify(error="consent", code="consent"), 409
    else:
        sid = _sid(d)
        if not sid:                                     # (the page always sends its checklist's script; a clip for no script never
            return jsonify(error="script", code="script"), 400      # records a choice nobody saw)
        # (V5.1, 3.4) a shot's link: the member's switch on -> its own OK from the switch; the script's old OK -> as before; the
        # per-clip OK (the notice OK'd now, or one on record after the last off) -> kept on the clip; a page from before V5.1 sending
        # consent true -> the script's consent as before; else 409
        if GC.member_on():
            own = _link_own(d, lang, False)
        elif GC.script_mode(sid) != "script":
            own = _link_own(d, lang, False) if d.get("consent") is not True else None
            if not own:
                bad = _consent_ok(sid, d)
                if bad:
                    return bad
    if req["site"] == "youtube":
        try:
            linkdl._block_check()                       # YouTube blocks this PC right now: nothing is sent
        except linkdl.LinkError as e:
            return jsonify(error=str(e), code="blocked"), 400
    if GL.busy(req["cue"], sid, req["url"] if shotless else None):
        return jsonify(error="busy", code="busy"), 409
    jid = GL.start(req, sid, lang, own=own)
    return jsonify(id=jid, job=GL.job(jid))


@bp.get("/api/gta6/gameplay/link")
def gta6_gameplay_links():
    from studio import gtalink as GL
    return jsonify(links=GL.jobs())


@bp.get("/api/gta6/gameplay/link/<jid>")
def gta6_gameplay_link_state(jid):
    from studio import gtalink as GL
    j = GL.job(jid)
    if not j:
        abort(404)
    return jsonify(j)


@bp.post("/api/gta6/capture/find")
def gta6_capture_find():
    """Let Claude find it (cues: [cueNN]) / Find all my missing shots (all: true) / clear (on: false) - find requests on the script's
    capture data, each with the game of the list the page shows (game: GTA 6, or a GTA 5 rehearsal request - both run at once, a
    GTA 6 one before its release day too), done in the Claude console ("find my GTA shots" = python -m studio.gta6 findshots) ->
    the page's state + say"""
    from studio import gtacue as GC
    d = request.get_json(force=True, silent=True) or {}
    sid = _sid(d)
    if not sid:
        return jsonify(error="script", code="script"), 400
    try:
        game = G.gp_game(str(d.get("game") or "").strip()[:20] or None)
    except SystemExit:
        return jsonify(error="game", code="game"), 400
    on = d.get("on") is not False
    if on:
        bad = _consent_ok(sid, d)
        if bad:
            return bad
    cues = [str(c)[:12] for c in (d.get("cues") or [])][:60] if isinstance(d.get("cues"), list) else []
    try:
        GC.find_request(sid, cues, on=on, missing=bool(d.get("all")), by="page", game=game)
    except SystemExit as e:
        return jsonify(error=str(e), code="cue"), 400
    return jsonify(dict(_view(), say="find my GTA shots"))


@bp.post("/api/gta6/capture/consent")
def gta6_capture_consent():
    """the member's Turn off (on: false) for other creators' clips in the videos made from the checklist's script -> recorded
    (studio.gtacue.consent: its find requests cleared, the clips already placed in its videos taken out again - also of a video that
    opted in itself before: the later choice wins; a link / find never turns it on by itself - only the member's next OK on the
    notice) -> the page's state + "stale": its videos already rendered with those clips [{slug, title}] (render again before posting;
    the sound pass, app.status done and the exports refuse the old render) + "busy": its videos whose clips could not come out yet
    (another job downloads footage for them right now - the page names them instead of "Turned off"; `optin <script id> off` again
    once it is done cleans them). on: true is the notice's OK (consent: true)."""
    from studio import gtacue as GC
    d = request.get_json(force=True, silent=True) or {}
    sid = _sid(d)
    if not sid:
        return jsonify(error="script", code="script"), 400
    if d.get("on") is True:
        bad = _consent_ok(sid, d)
        if bad:
            return bad
        return jsonify(_view())
    busy = []                                           # (its videos another job downloads footage for right now: their clips could
    GC.consent(sid, False, via="page", say=lambda *a, **k: None, busy=busy)   # not come out yet - the page says so, never "Turned off")
    try:                                                # its videos already rendered with those clips: render again before posting
        stale = GC.stale_renders_of(sid)
    except Exception:                                   # noqa: BLE001 - never breaks the Turn off
        stale = []
    busy = [{"slug": s, "title": str((G._j(os.path.join(GC.ROOT, "projects", s, "job.json"), {}) or {}).get("title") or s)[:80]}
            for s in busy]
    return jsonify(dict(_view(), stale=stale, busy=busy))


@bp.post("/api/gta6/consent")
def gta6_consent():
    """(V5.1) the member's ONE switch "Use other creators' clips (credited)": {on: true, consent: true, lang} = their click on the
    strip's button (recorded with the notice exactly as the page showed it, in its language - studio.gtacue.set_member_consent), then
    the fill starts at once for the page's script; {on: false, lang} = their Turn off (after the page's ask box): recorded, their
    clips taken out of the videos again -> the view + "busy" (videos whose clips could not come out yet: a footage download holds
    them) + "stale" (videos already rendered with them: render again). Anything else 400 - nothing recorded"""
    from studio import gtacue as GC
    d = request.get_json(force=True, silent=True) or {}
    lang = re.sub(r"[^A-Za-z-]", "", str(d.get("lang") or ""))[:8] or None
    if d.get("on") is True and d.get("consent") is True:
        GC.set_member_consent(True, via="page", lang=lang, say=lambda *a, **k: None)
        from app import jobs as _J
        if not _J.update_stopped():                     # (the switch is a setting - OPEN, recorded under the 48-hour update rule too;
            try:                                        #  the fill it starts is new YouTube work: never while the rule stops this copy)
                from studio import gtafill as GF
                sid = _page_script()
                if sid:
                    GF.kick(sid, how="page", game=_game_asked())
            except Exception:                           # noqa: BLE001 - the switch is on; the next view starts it
                pass
        return jsonify(_view())
    if d.get("on") is False:
        busy, stale = [], []
        GC.set_member_consent(False, via="page", lang=lang, say=lambda *a, **k: None, busy=busy, stale=stale)
        busy = [{"slug": s, "title": str((G._j(os.path.join(GC.ROOT, "projects", s, "job.json"), {}) or {}).get("title") or s)[:80]}
                for s in busy]
        return jsonify(dict(_view(), busy=busy, stale=stale))
    return jsonify(error="consent", code="consent"), 400


@bp.post("/api/gta6/fill")
def gta6_fill():
    """(V5.1) Fill my shots / Fill the other N shots: {script, cues?, all?, game} -> the shots queued and the fill started at once
    (one detached process: studio.gtafill.kick - or queued for the one running) -> the view. 400 "script" (no such script), 409
    "consent" (the member's switch is off / unchosen and the script has no OK of its own)"""
    d = request.get_json(force=True, silent=True) or {}
    sid = _sid(d)
    if not sid:
        return jsonify(error="script", code="script"), 400
    try:
        game = G.gp_game(str(d.get("game") or "").strip()[:20] or None) or "gta6"
    except SystemExit:
        return jsonify(error="game", code="game"), 400
    from studio import gtafill as GF
    if GF.allowed(sid, game)[1] == "consent":
        return jsonify(error="consent", code="consent"), 409
    cues = [str(c)[:12] for c in (d.get("cues") or [])][:80] if isinstance(d.get("cues"), list) else []
    try:
        GF.request(sid, cues or None, bool(d.get("all")), game, "page")
    except SystemExit as e:
        return jsonify(error=str(e), code="script"), 400
    GF.kick(sid, how="page", game=game)
    return jsonify(_view())


@bp.delete("/api/gta6/gameplay/<gid>")
def gta6_gameplay_remove(gid):
    try:
        G.gameplay_remove(gid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view())


@bp.get("/api/gta6/gameplay/<gid>/sheet.jpg")
def gta6_gameplay_sheet(gid):
    if not re.fullmatch(r"\d{4}-[0-9a-f]{6}", gid):
        abort(404)
    p = os.path.join(G.GP_D, gid, "sheet.jpg")
    if not os.path.exists(p):
        abort(404)
    return send_file(p, mimetype="image/jpeg", max_age=0)


@bp.get("/api/gta6/gameplay/<gid>/look.jpg")
def gta6_gameplay_look(gid):
    """a creator clip's 1-second frame sheet (a pasted link: what Claude looks at before it is used - the chip links it; ?n=1 = its
    2nd sheet), else its tag sheet"""
    if not re.fullmatch(r"\d{4}-[0-9a-f]{6}", gid):
        abort(404)
    try:
        n = max(0, min(20, int(request.args.get("n") or 0)))
    except ValueError:
        n = 0
    d = os.path.join(G.GP_D, gid, "sheets")
    sh = sorted(f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.lower().endswith(".jpg"))
    p = os.path.join(d, sh[n]) if n < len(sh) else os.path.join(G.GP_D, gid, "sheet.jpg")
    if not os.path.exists(p):
        abort(404)
    return send_file(p, mimetype="image/jpeg", max_age=0)


@bp.post("/api/gta6/feed")
def gta6_feed():
    try:
        sec, new = G.feed(str((request.get_json(force=True, silent=True) or {}).get("kind") or "long"))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:                              # noqa: BLE001 - a channel YouTube would not give us
        return jsonify(error=f"Could not read that channel: {str(e)[:160]}"), 400
    return jsonify(dict(_view(), added=new))


@bp.post("/api/gta6/hunt/refresh")
def gta6_hunt_refresh():
    kind = "shorts" if (request.get_json(force=True, silent=True) or {}).get("kind") == "shorts" else "long"
    try:
        G.hunt_refresh(kind)
    except SystemExit as e:
        return jsonify(error=str(e)), 409
    return jsonify(_view())
