# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - the page's API (the home page's Animation Builder tab #anim, app/static/animbuilder.js; research/animation_builder/
DESIGN.md section 4). Every animation the member has (their videos, their own styles, the public catalog) with a still at once and a
short moving preview -> tick -> colours / theme -> name -> Save = a style of their own (user_styles/ab_<name>/, YOUR STYLE).

  GET    /api/animbuilder                    -> {ok, building, progress, animations: [A], videos: [V], styles: [S], presets: [P],
                                                built: [B], mine: {added, hidden}, draft, limits: {min: 1, max: 24}}
                                                FILES ONLY (public.json, index.json, mine.json, the builder styles' request.json + the
                                                fingerprint stat pass): a missing / stale index starts the detached low-priority index
                                                job (studio.animindex.spawn) and says building: true - the Catalog comes from public.json
                                                meanwhile; also re-queues a preview reel left waiting / "rendering" by a gone job
                                                (studio.animbuilder.reel_requeue: restart-safe)
  GET    /api/animbuilder/status             -> {ok, building, progress, built: [B]}   (the page's poll while the index or a reel runs)
  POST   /api/animbuilder/index   {force?}   -> {ok, running}
  POST   /api/animbuilder/mine    {add?, remove?, hide?, unhide?: [keys]}  -> {ok, mine}            / 400 bad_key
  POST   /api/animbuilder/draft   the build panel's state (DESIGN 1.4)     -> {ok}                  / 400 bad_draft
  POST   /api/animbuilder/live    {keys, labels?, keep?, colors, fonts?, look?}
                                             -> {ok, id, url, slots: [{key, name, t0, dur}], total, failed: [{key, code}]}
                                                / 400 none_ticked | too_many | bad_color | bad_key; 500 {ok: false, error} (no code:
                                                the page says "the live preview could not start here")
  GET    /api/animbuilder/live/<h>/<path>    index.html, play.html, media/<f> (the page's own media/, else the 4 stock files of
                                             library/animbuilder/stock/), fonts/<f> -> library/fonts (no copy), vendor/gsap.min.js ->
                                             library/vendor/gsap-3.14.2/gsap.min.js, vendor/hfrt.js -> node_modules/hyperframes/dist/
                                             hyperframe.runtime.iife.js; anything else 404
  GET    /api/animbuilder/player.js          node_modules/hyperframes/dist/hyperframes-player.global.js (404 when missing)
  GET    /api/animbuilder/thumb/<name>.jpg   a poster made on demand (2 ffmpeg at a time, low priority; the neutral still on a failure),
                                             only names the current data hands out (p_ / e_ / v_ <12 hex>, neutral); a real poster is
                                             content-addressed: max-age one year
  GET    /api/animbuilder/vwin/<eid>         Range: bytes=S-[E] -> 206 + Content-Range, at most 2 MiB a slice, read and closed BEFORE
                                             the answer is made (the finished render behind example eid: a held file would make the
                                             sound pass's os.replace on <slug>_sd.mp4 fail on Windows); 404 for an unknown eid, a file
                                             that changed since the index, a video being rendered / Fast-exported; 416 past the end
  GET    /api/animbuilder/clip/<eid>.mp4     a clip cut from the member's render (conditional, content-addressed: never replaced)
  POST   /api/animbuilder/save    {name, niche?, keys, labels?, keep?, colors, fonts?, look?, pace?, density?, update?: "<id>"}
                                             -> {ok: true, id, name, status: "ready", reel: "waiting", n, version, update, warnings}
                                                / no_name, none_ticked, too_many, twice, bad_color, bad_key, broken (400),
                                                  name_taken, source_gone, busy (409), not_builder, not_found (404)
  GET    /api/animbuilder/style/<id>         -> {ok, id, name, niche, recipe, keys, labels, keep, colors, fonts, look, pace, density, reel,
                                                poster_url, preview_url} (Edit) / 404 not_builder | not_found
  POST   /api/animbuilder/style/<id>/rename  {name} -> {ok, id, name} / no_name (400), name_taken, busy (409), not_builder, not_found (404)
  DELETE /api/animbuilder/style/<id>         -> {ok, moved: true, id} (user_styles/<id> -> library/animbuilder/removed/<id>-<stamp>)
                                                / 404 not_builder (any style not made here: its folder is kept) | not_found,
                                                  409 in_use (why = the videos / "Channel Autopilot" using it) | busy
  POST   /api/animbuilder/style/<id>/reel    -> {ok, id, reel: "waiting"} (Make it again) / 404 not_builder | not_found

Shapes (URLs ready to use):
  A = {key, fn, name, desc, style, style_name, src (catalog | pack | addon | classic | mystyle), from ([video, style, added]), hidden,
       kind, layout, tags, params, pics, keep_name, wraps, variants, uses, videos: [{slug, n}], poster (/api/animbuilder/thumb/<n>.jpg
       | null), poster_ph (the style's still | thumb/neutral.jpg), clip (/api/animbuilder/clip/<eid>.mp4 | null), vwin ({url:
       /api/animbuilder/vwin/<eid>, a, b} | null), win ({url: /static/styles/<id>.mp4 | /user_styles/<id>/preview.mp4, a, b} | null),
       older_look, examples: [{id, slug, title, shot, a, b, poster, clip, vwin, older_look}], ok, why}
       Hover order on a card: clip > vwin > win. A window shorter than 1.2 s is a poster only (vwin null). Left out: functions that are
       no animation (why not_pickable), and catalog animations whose style is gone that are not in My animations. Within one style
       the list follows the style's reel (window start), then A-Z.
  V = {slug, title, date, status (done | making), n (its animations), shots, style, poster}
  S = {id, name, src, user, n, palette {accent, accent2, light, dark}, look, shot_len? / rank? (when the index has them)}
  P = studio.animbuilder.presets()   B = studio.animbuilder.styles()   (shapes in that module's docstring)
Refusals answer CODES, never sentences: {"ok": false, "code": "<code>", "why": [...data...]} with the HTTP status of
studio.animbuilder.HTTP; the page maps codes to idx.anim.why.<code>. A POST body over 256 KB: 413 too_big. An unexpected failure:
500 {ok: false, error: "<its type>"} (no code). POST / DELETE pass server.py's _this_pc_only (no other web site).
Nothing heavy at import time, and the GET routes never import studio.motion / studio.styles / plan_* (tools/animbuilder_api_selftest.py
checks sys.modules in a clean process); live / save import studio.motion inside the call. No thread is started here (the index and
reel jobs are detached processes: they survive a studio restart). Selftest: python tools/animbuilder_api_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, time, traceback

from flask import Blueprint, Response, abort, jsonify, request, send_file, send_from_directory

from studio import animbuilder as AB, animindex as AI

bp = Blueprint("animbuilder", __name__)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/animbuilder"
ID_RX = re.compile(r"^ab_[a-z0-9_]{1,24}$")
SID_RX = re.compile(r"^[A-Za-z0-9_-]{1,64}$")              # any style folder name (a non-builder one answers not_builder)
KEY_RX = re.compile(r"^[a-z0-9_]{1,40}:[a-z][a-z0-9_]{1,60}$")
POSTER_RX = re.compile(r"^(?:[pev]_[0-9a-f]{12}|neutral)$")
EID_RX = re.compile(r"^e_[0-9a-f]{12}$")
LIVE_RX = re.compile(r"^[0-9a-f]{12}$")
FONT_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.+-]{0,120}\.(?:ttf|otf|woff2?)$")
RANGE_RX = re.compile(r"^\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*(?:,.*)?$", re.I)
STOCK_NAMES = ("clip_a.mp4", "clip_b.mp4", "still_a.jpg", "still_b.jpg")
FONTS = os.path.join(ROOT, "library", "fonts")
GSAP = os.path.join(ROOT, "library", "vendor", "gsap-3.14.2", "gsap.min.js")
HFRT = os.path.join(ROOT, "node_modules", "hyperframes", "dist", "hyperframe.runtime.iife.js")
PLAYER = os.path.join(ROOT, "node_modules", "hyperframes", "dist", "hyperframes-player.global.js")
CHUNK = 2 * 2 ** 20                                          # the chunk route's slice (DESIGN 2.6)
CLIP_MIN = 1.2                                               # a window under 1.2 s = a poster only (animindex.CLIP_MIN)
BODY_MAX = 256 * 1024                                        # a JSON body of the page (a draft is < 64 KB)
SPAWN_GRACE = 60.0                                           # s: a job started from here counts as running until its lock shows
RETRY_S = 600.0                                              # s: a job that never wrote an index (died at its start) is not started again before
YEAR = 31536000
_SP = {"t": 0.0}                                             # when this process last started the index job


# ================================================================================================ small helpers
def _thumb(name):
    return f"{API}/thumb/{name}.jpg"


def _safe(fn, default, *a, **k):
    """one part of an answer: a failure is printed and the rest of the answer still goes out"""
    try:
        return fn(*a, **k)
    except Exception as e:                                   # noqa: BLE001 - never a broken tab for one bad file
        print(f"[animbuilder] {getattr(fn, '__name__', fn)}: {type(e).__name__}: {str(e)[:200]}")
        return default


def _err(e, where):
    """an unexpected failure: 500 + the error's type (no code: the page shows its own generic message, never a server sentence)"""
    print(f"[animbuilder] {where} failed: {type(e).__name__}: {str(e)[:300]}")
    traceback.print_exc()
    return jsonify(ok=False, error=type(e).__name__), 500


def _no(code, why=(), status=None):
    return jsonify(ok=False, code=code, why=list(why)), status or AB.HTTP.get(code, 400)


def _answer(res):
    """a studio.animbuilder answer: a refusal goes out with its HTTP status (AB.HTTP), anything else as 200"""
    if not isinstance(res, dict):
        return jsonify(ok=False, error="no answer"), 500
    if res.get("ok") is False:
        return jsonify(res), AB.HTTP.get(res.get("code"), 400)
    return jsonify(res)


def _body():
    """the JSON object a POST sent ({} when none) - None when it is too big"""
    if (request.content_length or 0) > BODY_MAX:
        return None
    d = request.get_json(silent=True, force=True)
    return d if isinstance(d, dict) else {}


def _too_big():
    return jsonify(ok=False, code="too_big", why=[BODY_MAX]), 413


WRITE = 64 * 1024                                            # a big answer goes out in pieces of this size


def _nostore(resp):
    """no-store, and a big body (the GET's ~400 KB of JSON, a 2 MiB video slice) written to the socket in 64 KB pieces: an antivirus
    web shield on this PC cut 1 in 4-10 of those answers when they went out in ONE write (the page then waited ~19 s for the rest
    before its retry); written in pieces - like a static file - none was cut in 50 tries. Same bytes, same Content-Length."""
    resp.headers["Cache-Control"] = "no-store"
    if not resp.is_streamed and not resp.direct_passthrough:
        data = resp.get_data()
        if len(data) > WRITE:
            resp.response = [data[i:i + WRITE] for i in range(0, len(data), WRITE)]
            resp.headers["Content-Length"] = str(len(data))
    return resp


def _js(path):
    if not os.path.isfile(path):
        abort(404)
    return send_file(path, mimetype="application/javascript", conditional=True)


# ================================================================================================ the index job (detached)
def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return None


def _building():
    """the index job runs (its lock) - or this process started it a moment ago and it has not written its first index yet"""
    try:
        if AI.running():
            return True
    except Exception:
        pass
    t = _SP["t"]
    if t and time.time() - t < SPAWN_GRACE:
        mt = _mtime(os.path.join(AI.DIR, "index.json"))
        if mt is not None and mt >= t and not (_safe(AI.progress, {}) or {}).get("running"):
            return False                                     # it ran and finished already
        return True
    return False


def _index_job(force=False):
    """-> building: the job runs, or it is started now when index.json is missing / stale (animindex.spawn: the fingerprint stat
    pass, no crash loop after a failed run, detached at low priority). A job this studio started that never wrote index.json (it
    died at its start) is not started again for RETRY_S - the page shows what the last index (or public.json) has meanwhile"""
    if not force and _building():
        return True
    t = _SP["t"]
    if not force and t and time.time() - t < RETRY_S and (_mtime(os.path.join(AI.DIR, "index.json")) or 0) < t:
        return False
    try:
        if AI.spawn(force=force):
            _SP["t"] = time.time()
            return True
    except Exception as e:                                   # noqa: BLE001 - the page shows what the last index has
        print(f"[animbuilder] the index job could not start: {type(e).__name__}: {str(e)[:200]}")
    return _building()


def _progress(building):
    p = dict(_safe(AI.progress, {}) or {})
    if building and not p.get("running"):                    # started, nothing written yet: "Loading the animations..."
        p = {"running": True, "phase": "start", "done": 0, "total": 0, "what": ""}
    return p


# ================================================================================================ the page's shapes
def _win(w):
    """{url, a, b} of a style / catalog reel window (None: no window, or a file the studio does not serve)"""
    if not isinstance(w, dict) or not w.get("file"):
        return None
    url = AI.url_of(w["file"])
    try:
        a, b = float(w.get("a")), float(w.get("b"))
    except (TypeError, ValueError):
        return None
    return {"url": url, "a": round(a, 2), "b": round(b, 2)} if url and b > a else None


def _vwin(e, memo):
    """{url, a, b} of an example's finished-render window (the chunk route) - None when it is a poster only (< 1.2 s), the file
    changed since the index or the video is being rendered / Fast-exported (memo: one check per file a request)"""
    try:
        a, b = float(e.get("a")), float(e.get("b"))
    except (TypeError, ValueError):
        return None
    if b - a < CLIP_MIN - 1e-6:
        return None
    k = (e.get("file"), e.get("size"), e.get("mtime"), e.get("slug"))
    if k not in memo:
        memo[k] = bool(_safe(AI.window, None, e["id"]))
    return {"url": f"{API}/vwin/{e['id']}", "a": round(a, 3), "b": round(b, 3)} if memo[k] else None


def _card(A, memo, sv=None):
    """an index record (studio.animindex's A) -> the page's A (sv = the GET's one styles_view(): never one per card)"""
    ex_out, clip, vwin = [], None, None
    for e in A.get("examples") or []:
        eid = str((e or {}).get("id") or "")
        if not EID_RX.match(eid):
            continue
        c = f"{API}/clip/{eid}.mp4" if e.get("clip") else None
        vw = _vwin(e, memo)
        ex_out.append({"id": eid, "slug": e.get("slug"), "title": e.get("title") or e.get("slug"), "shot": e.get("shot"), "a": e.get("a"),
                       "b": e.get("b"), "poster": _thumb(eid), "clip": c, "vwin": vw, "older_look": bool(e.get("older_look"))})
        if clip is None and c and AI.clip(eid):              # the card's clip: one that is really on disk
            clip = c
        if vwin is None and vw:
            vwin = vw
    poster, poster_ph = AI.poster_urls(A, sv)
    return {"key": A["key"], "fn": A.get("fn"), "name": A.get("name") or A.get("fn"), "desc": A.get("desc") or "",
            "style": A.get("style"), "style_name": A.get("style_name") or A.get("style"), "src": A.get("src") or "catalog",
            "from": list(A.get("from") or []), "hidden": bool(A.get("hidden")), "kind": A.get("kind") or "other",
            "layout": A.get("layout") or "over", "tags": list(A.get("tags") or []), "params": list(A.get("params") or []),
            "pics": bool(A.get("pics")), "keep_name": bool(A.get("keep_name")), "wraps": A.get("wraps"),
            "variants": dict(A.get("variants") or {}), "uses": int(A.get("uses") or 0),
            "videos": [{"slug": s, "n": n} for s, n in (A.get("videos") or {}).items()], "poster": poster, "poster_ph": poster_ph,
            "clip": clip, "vwin": vwin, "win": _win(A.get("win")), "older_look": bool(ex_out and ex_out[0]["older_look"]),
            "examples": ex_out, "ok": A.get("ok") is not False, "why": A.get("why")}


def _listed(A):
    """an index record the page lists: never a function that is no animation; a gone style's animation only in My animations"""
    if A.get("why") == "not_pickable":
        return False
    return A.get("ok") is not False or bool(A.get("from"))


def _order(A):
    w = A.get("win") if isinstance(A.get("win"), dict) else {}
    try:
        a = float(w.get("a"))
    except (TypeError, ValueError):
        a = 1e9
    return (str(A.get("style") or ""), a, str(A.get("key")))


def _video(slug, v):
    name = v.get("poster") if v.get("file") else None        # the v_ name the index handed out (animindex._names serves it)
    return {"slug": slug, "title": v.get("title") or slug, "date": v.get("date"), "status": "done" if v.get("status") == "done" else "making",
            "n": int(v.get("keys") if v.get("keys") is not None else (v.get("n") or 0)), "shots": int(v.get("n") or 0),
            "style": v.get("style"), "poster": _thumb(name) if name and POSTER_RX.match(name) else None}


def _style(sid, st):
    pal = st.get("palette") if isinstance(st.get("palette"), dict) else {}
    out = {"id": sid, "name": st.get("name") or sid, "src": st.get("src"), "user": bool(st.get("user")), "n": int(st.get("n") or 0),
           "palette": {k: pal.get(k) for k in ("accent", "accent2", "light", "dark")}, "look": bool(st.get("look"))}
    for k in ("shot_len", "rank"):                           # optional: the page's Rhythm "Auto (3-5 s)" / the catalog's order
        if st.get(k) is not None:
            out[k] = st[k]
    return out


def _overview(building):
    memo = {}
    anims = AI.animations()
    sv = _safe(AI.styles_view, {}) or {}                     # ONCE a GET (review: one per card made the first open ~40x slower)
    cards = []
    for A in sorted(anims.values(), key=_order):
        if _listed(A):
            try:
                cards.append(_card(A, memo, sv))
            except Exception as e:                           # noqa: BLE001 - one odd record never empties the tab
                print(f"[animbuilder] {A.get('key')}: left out ({type(e).__name__}: {str(e)[:120]})")
    vids = sorted((_video(s, v) for s, v in (_safe(AI.videos_view, {}) or {}).items()), key=lambda v: -float(v.get("date") or 0))
    styles = [_style(sid, st) for sid, st in sv.items() if isinstance(st, dict)]
    return {"ok": True, "building": building, "progress": _progress(building), "animations": cards, "videos": vids, "styles": styles,
            "presets": _safe(AB.presets, []), "built": _safe(AB.styles, []), "mine": _safe(AI.mine, {"added": {}, "hidden": {}}),
            "draft": _safe(AI.draft, None), "limits": {"min": AB.MIN_PICKS, "max": AB.MAX_PICKS}}


# ================================================================================================ the routes
@bp.get(API)
def overview():
    try:
        building = _index_job()
        _safe(AB.reel_requeue, 0)                            # a reel left waiting / "rendering" by a gone job: started again
        return _nostore(jsonify(_overview(building)))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "GET /api/animbuilder")


@bp.get(f"{API}/status")
def status():
    try:
        building = _building()
        _safe(AB.reel_requeue, 0)
        return _nostore(jsonify(ok=True, building=building, progress=_progress(building), built=_safe(AB.styles, [])))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "GET /api/animbuilder/status")


@bp.post(f"{API}/index")
def index_now():
    d = _body()
    if d is None:
        return _too_big()
    try:
        return jsonify(ok=True, running=_index_job(force=bool(d.get("force"))))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "POST /api/animbuilder/index")


@bp.post(f"{API}/mine")
def mine():
    """My animations: add / remove (catalog keys), hide / unhide (keys of the member's videos / styles)"""
    d = _body()
    if d is None:
        return _too_big()
    ops, bad = {}, []
    for op in ("add", "remove", "hide", "unhide"):
        v = d.get(op)
        if v is None:
            continue
        v = [v] if isinstance(v, str) else v
        if not isinstance(v, list):
            bad.append(op)
            continue
        ks = list(dict.fromkeys(str(k) for k in v))[:500]
        bad += [k for k in ks if not KEY_RX.match(k)]
        ops[op] = ks
    if not bad:                                              # only animations this PC has can be added / hidden
        known = AI.animations() if (ops.get("add") or ops.get("hide")) else {}
        bad = [k for op in ("add", "hide") for k in ops.get(op, []) if k not in known]
    if bad or not ops:
        return _no("bad_key", bad[:8])
    try:
        return jsonify(ok=True, mine=AI.mine_update(**ops))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "POST /api/animbuilder/mine")


@bp.post(f"{API}/draft")
def draft():
    """the build panel's state (C7: Claude reads it - "save what I ticked as GTA Mix"); a JSON null clears it"""
    if (request.content_length or 0) > BODY_MAX:
        return _too_big()
    d = request.get_json(silent=True, force=True)
    clear = d is None and (request.get_data(as_text=True) or "").strip() == "null"
    if not clear and not isinstance(d, dict):
        return _no("bad_draft", status=400)
    try:
        AI.set_draft(None if clear else d)
    except ValueError:
        return _no("bad_draft", status=400)
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "POST /api/animbuilder/draft")
    return jsonify(ok=True)


@bp.post(f"{API}/live")
def live():
    d = _body()
    if d is None:
        return _too_big()
    try:
        res = AB.live(d)
    except Exception as e:                                   # noqa: BLE001 - the page then says the live preview could not start
        return _err(e, "POST /api/animbuilder/live")
    return _answer(res)


@bp.get(f"{API}/live/<h>/<path:p>")
def live_file(h, p):
    """the live preview page and what it loads - only these names, nothing outside its own folder, the stock media, the fonts and
    the two vendor scripts"""
    if not LIVE_RX.match(h):
        abort(404)
    parts = p.replace("\\", "/").split("/")
    if any(x in ("", ".", "..") or x.startswith(".") or ":" in x or "\x00" in x for x in parts):
        abort(404)
    from studio import animbuilder_rt as RT
    folder = os.path.join(RT.LIVE, h)
    if not os.path.isdir(folder):
        abort(404)
    if len(parts) == 1 and parts[0] in ("index.html", "play.html"):
        try:                                                 # read and closed at once: the same recipe previewed again rewrites the
            with open(os.path.join(folder, parts[0]), "rb") as fh:   # page in place (os.replace - a held file would block it on Windows)
                data = fh.read()
        except OSError:
            abort(404)
        return Response(data, mimetype="text/html")
    if len(parts) == 2 and parts[0] == "media":
        name = parts[1]
        if os.path.isfile(os.path.join(folder, "media", name)):
            return send_from_directory(os.path.join(folder, "media"), name, conditional=True)
        if name in STOCK_NAMES and os.path.isfile(os.path.join(RT.STOCK, name)):
            return send_from_directory(RT.STOCK, name, conditional=True)
        abort(404)
    if len(parts) == 2 and parts[0] == "fonts" and FONT_RX.match(parts[1]):
        if os.path.isfile(os.path.join(FONTS, parts[1])):
            return send_from_directory(FONTS, parts[1], conditional=True, max_age=86400)
        abort(404)
    if len(parts) == 2 and parts[0] == "vendor" and parts[1] in ("gsap.min.js", "hfrt.js"):
        return _js(GSAP if parts[1] == "gsap.min.js" else HFRT)
    abort(404)


@bp.get(f"{API}/player.js")
def player_js():
    return _js(PLAYER)


@bp.get(f"{API}/thumb/<name>.jpg")
def thumb(name):
    """a card's poster: made on demand from the file + time the CURRENT data gives that name (animindex.poster); the bytes are read
    and the file closed before the answer goes out. A real poster never changes (content-addressed): cached a year; the neutral
    still standing in for a failed one: 10 minutes (the server tries that poster again then)"""
    if not POSTER_RX.match(name):
        abort(404)
    p = _safe(AI.poster, None, name)
    if not p or not os.path.isfile(p):
        abort(404)
    try:
        with open(p, "rb") as fh:
            data = fh.read()
    except OSError:
        abort(404)
    real = os.path.basename(p) == f"{name}.jpg"
    resp = Response(data, mimetype="image/jpeg")
    resp.headers["Cache-Control"] = ("public, max-age=86400" if name == "neutral" else f"public, max-age={YEAR}, immutable") if real \
        else "public, max-age=600"
    return resp


def _range(h, size):
    """the first byte range of a Range header -> (start, end | None); no / an invalid header = (0, None); None = unsatisfiable"""
    m = RANGE_RX.match(h or "")
    if not m or not (m.group(1) or m.group(2)):
        return 0, None
    a, b = m.group(1), m.group(2)
    if not a:                                                # bytes=-N: the last N bytes
        n = int(b)
        return (max(0, size - n), None) if n > 0 and size > 0 else None
    s, e = int(a), (int(b) if b else None)
    if e is not None and e < s:                              # syntactically invalid: the header is ignored (RFC 7233)
        return 0, None
    return (s, e) if s < size else None


@bp.get(f"{API}/vwin/<eid>")
def vwin(eid):
    """the chunk route (DESIGN 2.6, G3): one <= 2 MiB slice of the finished render behind example eid, the file closed again before
    the answer is made"""
    if not EID_RX.match(eid):
        abort(404)
    w = _safe(AI.window, None, eid)
    if not w:
        abort(404)
    path, size = w
    rg = _range(request.headers.get("Range"), size)
    if rg is None:
        resp = Response(b"", status=416)
        resp.headers["Content-Range"] = f"bytes */{size}"
        return _nostore(resp)
    try:
        data, s, e, total = AI.read_range(path, rg[0], rg[1], CHUNK)
    except OSError:
        abort(404)
    if s >= total or not data:
        resp = Response(b"", status=416)
        resp.headers["Content-Range"] = f"bytes */{total}"
        return _nostore(resp)
    resp = Response(data, status=206, mimetype="video/mp4")
    resp.headers["Content-Range"] = f"bytes {s}-{e}/{total}"
    resp.headers["Accept-Ranges"] = "bytes"
    return _nostore(resp)


@bp.get(f"{API}/clip/<eid>.mp4")
def clip(eid):
    if not EID_RX.match(eid):
        abort(404)
    p = _safe(AI.clip, None, eid)
    if not p:
        abort(404)
    from app import fileserve as FS                          # (a clip cut from a project's render, pruned by the index: opened shared)
    return FS.send_from_directory(os.path.dirname(p), os.path.basename(p), mimetype="video/mp4", conditional=True, max_age=YEAR)


@bp.post(f"{API}/save")
def save():
    d = _body()
    if d is None:
        return _too_big()
    try:
        return _answer(AB.save(d))                           # (save answers a code for every failure itself)
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "POST /api/animbuilder/save")


def _not_here(sid):
    """the code for a style the Animation Builder does not have: not_builder (a style folder of another kind) | not_found"""
    try:
        from studio import user_styles as U
        if SID_RX.match(str(sid or "")) and os.path.isfile(os.path.join(U.DIR, sid, "request.json")):
            return "not_builder"
    except Exception:
        pass
    return "not_found"


@bp.get(f"{API}/style/<sid>")
def style_get(sid):
    try:
        g = AB.get_style(sid)
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "GET /api/animbuilder/style")
    if not g:
        return _no(_not_here(sid), [sid], 404)
    return _nostore(jsonify(g))


@bp.post(f"{API}/style/<sid>/rename")
def style_rename(sid):
    d = _body()
    if d is None:
        return _too_big()
    try:
        return _answer(AB.rename(sid, d.get("name")))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "rename")


@bp.delete(f"{API}/style/<sid>")
def style_delete(sid):
    try:
        res = AB.delete(sid)
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "delete")
    if isinstance(res, dict) and res.get("ok"):
        res = {"ok": True, "moved": True, "id": res.get("id") or sid}   # (never the removed copy's path)
    return _answer(res)


@bp.post(f"{API}/style/<sid>/reel")
def style_reel(sid):
    try:
        return _answer(AB.reel_queue(sid))
    except Exception as e:                                   # noqa: BLE001
        return _err(e, "reel")
