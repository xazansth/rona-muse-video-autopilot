# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Niche Finder page + API (http://localhost:8765/niche). Searches / channel scans run here in ONE worker thread (YouTube work is
serialised anyway by research/.yt.lock); Claude's judgement (analyze verdicts, idea lists, comment rankings) is written by the member's
Claude ("process my niche requests") or by headless `claude -p --model sonnet` when this PC's claude is logged in (auto mode).
SEARCH: POST /api/niche/search {seed, mode, max_age, channels, ...}: niche words, or ONE YouTube channel / @handle / video / Short link =
"Channels like <name>" (that channel pinned first, its featured channels, a search of its niche words; another site's link -> 400).
The one-box SATURATION check (POST /api/niche/saturation {link, words, mine: {impressions, ctr, views, avd, ctr_channel, length, revenue ...},
mine_text: "tv=50, age55=60", fresh}) runs in the same worker (max 3 queued + running; bad links / misread Studio numbers -> 400 before any
YouTube request; several different links in the box -> 400 {code: "one_link"}: one link per check); its verdict card is
GET /api/niche/saturation/<key>/card (HTML fragment; ?page=1 = the standalone card.html).
COMMENT MINER (studio.nichecomments): POST /api/niche/comments {url, videos?, max?, latest?, fresh?, mode?} -> a job (max 2 queued + running)
  that reads the top comments and opens a niche request of kind "comments" (Claude ranks the wants; skipped when this set of comments already
  has its answer) -> GET /api/niche/comments/<cid> = the ranked wants with people counts + <= 10-word quotes (never raw comments, never
  authors); POST /api/niche/comments/<cid>/forget deletes them from this PC.
IDEA BOARD (studio.nicheideas): GET /api/niche/boards, GET /api/niche/board/<name>, POST /api/niche/board {name, target, baseline},
  POST /api/niche/board/<name>/add {items: [{title, why, from, format}] | text, source, target}, .../import {cid}, .../score {all, offline}
  (a job: one cached search per idea), .../verdict {id, ok, reason}, .../status {id, status}, .../result {id, views, days, url},
  .../baseline {value} (a channel link = a job), .../remove {id}.
Register in app/server.py:
    from app.niche_api import bp as _niche_bp          # Niche Finder page + API (/niche)
    app.register_blueprint(_niche_bp)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, queue, re, threading, time, uuid

from flask import Blueprint, jsonify, request, send_from_directory, abort

from studio import nichefinder as NF
from studio import nichecomments as NC
from studio import nicheideas as NI

bp = Blueprint("niche", __name__)
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS = {}                                   # jid -> {id, kind, args, status, log, result, error, created}
Q = queue.Queue()
STATE = {"worker": None, "auto": None, "auto_busy": False}
_AUTO_LOCK = threading.Lock()


def _worker():
    while True:
        jid = Q.get()
        j = JOBS.get(jid)
        if not j:
            continue
        j["status"] = "running"; j["started"] = time.time()
        log = lambda m: (j["log"].append(m), j.__setitem__("log", j["log"][-60:]))
        try:
            a = j["args"]
            if j["kind"] == "search":
                rep = NF.search(a["seed"], mode=a.get("mode") or None, max_age=float(a.get("max_age") or 0), min_ratio=float(a.get("min_ratio") or 0),
                                channels=int(a.get("channels") or 15), min_subs=int(a.get("min_subs") or 0), max_subs=int(a.get("max_subs") or 0),
                                related=int(a.get("related") if a.get("related") not in (None, "") else 4), fresh=bool(a.get("fresh")),
                                faceless_only=bool(a.get("faceless")), cb=log)
                j["result"] = {"run": rep["id"]}
            elif j["kind"] == "analyze":
                r = NF.analyze(a["url"], fresh=bool(a.get("fresh")), cb=log)
                j["result"] = {"cid": r["id"], "rid": r["rid"]}
                _kick_auto()
            elif j["kind"] == "ideas":
                r = NF.ideas(a["url"], angle=a.get("angle") or None, cb=log)
                j["result"] = {"cid": r["cid"], "rid": r["rid"]}
                _kick_auto()
            elif j["kind"] == "clone":
                r = NF.clone(a["url"], name=a.get("name") or None, cb=log)
                j["result"] = {"style": r["id"], "status": r["status"], "detail": r.get("detail")}
            elif j["kind"] == "saturation":
                r = NF.saturation(a["link"], mine=a.get("mine") or None, fresh=bool(a.get("fresh")), mode=a.get("mode") or None, cb=log,
                                  words=a.get("words") or None)
                j["result"] = {"key": r["key"], "verdict": r["verdict"], "score": r["score"]}
            elif j["kind"] == "comments":
                r = NC.mine(a["url"], videos=int(a.get("videos") or 5), max_n=int(a.get("max") or 300), latest=bool(a.get("latest")),
                            mode=a.get("mode") or None, fresh=bool(a.get("fresh")), cb=log)
                answered = bool((NC.load(r["cid"]) or {}).get("answer"))
                rid = None                     # Claude ranks a set of comments once: a re-read of the same videos from cache keeps its answer
                if not answered:
                    rid = NF._new_request("comments", r["cid"], r["name"], {"prompt": r["prompt"], "handler": "studio.nichecomments"})
                j["result"] = {"cid": r["cid"], "rid": rid, "name": r["name"], "answered": answered}
                if rid:
                    _kick_auto()
            elif j["kind"] == "board_score":
                b, res = NI.board_score(a["board"], ids=a.get("ids") or None, all_=bool(a.get("all")), offline=bool(a.get("offline")),
                                        fresh=bool(a.get("fresh")), cb=log)
                j["result"] = {"board": b["name"], "scored": len(res["ideas"]) if res else 0, "youtube_calls": res["youtube_calls"] if res else 0,
                               "blocked": res.get("blocked") if res else None}
            elif j["kind"] == "board_baseline":
                b = NI.board_baseline(a["board"], a["value"], cb=log)
                j["result"] = {"board": b["name"], "baseline": b.get("baseline")}
            j["status"] = "done"
        except BaseException as e:            # SystemExit from the CLI helpers carries a readable message
            j["status"] = "error"; j["error"] = str(e)[:400] or e.__class__.__name__
            log("[error] " + j["error"])
        j["finished"] = time.time()


def _job(kind, **args):
    if not STATE["worker"] or not STATE["worker"].is_alive():
        STATE["worker"] = threading.Thread(target=_worker, daemon=True); STATE["worker"].start()
    for j in JOBS.values():                   # the same job twice (double click) -> the running one
        if j["kind"] == kind and j["args"] == args and j["status"] in ("queued", "running"):
            return j
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = {"id": jid, "kind": kind, "args": args, "status": "queued", "log": [], "result": None, "error": None, "created": time.time(),
                 "ahead": sum(1 for x in JOBS.values() if x["status"] in ("queued", "running"))}
    Q.put(jid)
    return JOBS[jid]


def _busy(kind, **match):
    return [j for j in JOBS.values() if j["kind"] == kind and j["status"] in ("queued", "running")
            and all(j["args"].get(k) == v for k, v in match.items())]


def _auto_available():
    if STATE["auto"] is None:
        STATE["auto"] = NF.auto_ok()
    return STATE["auto"]


def _kick_auto():
    """auto mode: every waiting request with headless Claude, one at a time. Kind "comments" goes to studio.nichecomments (its own prompt
    and save); a request that fails - or a save that refuses the answer (SystemExit) - is marked error, never retried in a loop."""
    def run():
        if not _auto_available() or not _AUTO_LOCK.acquire(blocking=False):
            return
        STATE["auto_busy"] = True
        tried = set()
        try:
            while True:
                w = [r for r in NF.requests("waiting") if r["id"] not in tried]
                if not w:
                    break
                r = w[0]; tried.add(r["id"])
                try:
                    (NC.auto if r.get("kind") == "comments" else NF.auto)(r["id"])
                except BaseException as e:
                    cur = NF._j(NF.D("requests", r["id"] + ".json")) or {}
                    if cur.get("status") in ("running", "waiting"):
                        NF.set_status(r["id"], "error", (str(e) or e.__class__.__name__)[:300])
        finally:
            STATE["auto_busy"] = False
            _AUTO_LOCK.release()
    threading.Thread(target=run, daemon=True).start()


# ------------------------------------------------------------------ overview helpers
_CIX = {}                                   # cid -> ((mtimes), summary): comments.json is read again only when it changed


def _mt(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0


def _comments_index():
    """every channel whose comments were mined (slim: counts + the top wants, never comment text)"""
    root = NF.D("analyses")
    out = []
    for cid in (os.listdir(root) if os.path.isdir(root) else []):
        d = os.path.join(root, cid)
        key = (_mt(os.path.join(d, "comments.json")), _mt(os.path.join(d, "comments_answer.json")), _mt(os.path.join(d, "comments_answers")))
        if not key[0]:
            _CIX.pop(cid, None)
            continue
        hit = _CIX.get(cid)
        if not hit or hit[0] != key:
            try:
                x = NC.load(cid)
            except Exception:
                x = None
            if not x:
                continue
            dd, a = x["data"], x.get("answer")
            ideas = (a or {}).get("ideas") or dd.get("draft_ideas") or []
            tot = dd.get("totals") or {}
            hit = (key, {"cid": cid, "channel": dd.get("channel"), "created": dd.get("created"), "videos": len(dd.get("videos") or []),
                         "comments": tot.get("comments"), "commenters": tot.get("commenters"), "answer": bool(a), "kind": dd.get("kind"),
                         "mode": dd.get("mode"), "latest": dd.get("latest"),
                         "top": [{"idea": i.get("idea_title") or i.get("idea"), "n": i.get("n_commenters")} for i in ideas[:3]]})
            _CIX[cid] = hit
        out.append(hit[1])
    return sorted(out, key=lambda x: -(x.get("created") or 0))


def _studio_scale():
    """the calibrated Studio reading (nichefinder CTR_SCALE / AVD_SCALE) for the page's 'My Studio numbers' box"""
    try:
        ctr = [{"band": NF.BAND_LABEL[i], "lo": b[1], "hi": b[2], "milked_below": b[3]} for i, b in enumerate(NF.CTR_SCALE)]
        avd = [{"up_to_min": None if b[0] == float("inf") else b[0], "lo": b[1], "hi": b[2], "fine_min": b[4]} for b in NF.AVD_SCALE]
        return {"ctr": ctr, "avd": avd, "strong_views": NF.STRONG_VIEWS, "strong_revenue": NF.STRONG_REVENUE}
    except Exception:
        return None


@bp.get("/niche")
def page():
    return send_from_directory(os.path.join(HERE, "static"), "niche.html")


@bp.get("/api/niche")
def overview():
    jobs = sorted([j for j in JOBS.values() if j["status"] in ("queued", "running") or time.time() - j.get("finished", 0) < 900],
                  key=lambda j: -j["created"])[:12]
    reqs = sorted(NF.requests(), key=lambda r: -r.get("created", 0))[:30]
    return jsonify(runs=NF.runs(), analyses=NF.analyses(), requests=reqs, jobs=jobs, auto=bool(STATE["auto"]),
                   auto_checked=STATE["auto"] is not None, root=NF.ROOT, saturations=NF.saturations(), comments=_comments_index(),
                   studio_scale=_studio_scale(), similar=hasattr(NF, "seed_link"))   # this server can search a channel link


@bp.post("/api/niche/auto-check")
def auto_check():
    STATE["auto"] = None
    return jsonify(auto=_auto_available())


@bp.post("/api/niche/search")
def search():
    d = request.get_json(force=True) or {}
    seed = (d.get("seed") or "").strip()[:300]
    if len(seed) < 2:
        return jsonify(error="Type a niche or keyword, e.g. faceless history"), 400
    if d.get("mode") not in (None, "", "long", "shorts"):
        return jsonify(error="mode must be long or shorts"), 400
    try:                                       # ONE channel / video link = "Channels like <name>"; another site's link -> 400, no request
        if NF.seed_link(seed) and not _yt_ref(seed):
            raise ValueError("Paste a YouTube channel link (youtube.com/@name) or one of its videos, or type a niche")
    except ValueError as e:
        return jsonify(error=str(e)), 400
    keep = ("mode", "max_age", "min_ratio", "channels", "min_subs", "max_subs", "related", "fresh", "faceless")
    return jsonify(_job("search", seed=seed, **{k: d[k] for k in keep if d.get(k) not in (None, "")}))


def _yt_ref(url):
    """a YouTube channel / @handle / channel id / video / Short link whose HOST is youtube.com / *.youtube.com / youtu.be
    ('notyoutube.com/@x', 'evil.example/youtube.com/watch?v=..' -> False, before any request)"""
    if not NC.yt_ref_ok(url):
        return False
    try:
        base, cid = NF.channel_base(url)
    except Exception:
        base = cid = None
    return bool(base or cid or NF._vid(url))


def _url_job(kind):
    d = request.get_json(force=True) or {}
    url = (d.get("url") or "").strip()
    if not _yt_ref(url):
        return jsonify(error="Paste a YouTube channel link (youtube.com/@name) or one of its videos"), 400
    extra = {k: str(d[k]).strip() for k in ("angle", "name") if d.get(k)}
    if d.get("fresh"):
        extra["fresh"] = True
    return jsonify(_job(kind, url=url, **extra))


@bp.post("/api/niche/analyze")
def analyze():
    return _url_job("analyze")


@bp.post("/api/niche/ideas")
def ideas():
    return _url_job("ideas")


@bp.post("/api/niche/clone")
def clone():
    return _url_job("clone")


SAT_MAX_JOBS = 3                            # queued + running saturation checks: 20 pasted links would be 400-600 YouTube requests in a row
MINE_IN = tuple(k for k in getattr(NF, "MINE_FIELDS", ("impressions", "ctr", "views", "avd")) if k != "x")


@bp.post("/api/niche/saturation")
def saturation():
    """the one-box check: a video / Short / channel link (or niche words) + optional niche words + optional Studio numbers
    -> background job -> verdict card. Bad input is refused here (400) before any YouTube request."""
    d = request.get_json(force=True) or {}
    link = (d.get("link") or "").strip()
    if len(link) < 3:
        return jsonify(error="Paste a video, Short or channel link (or type a niche)"), 400
    try:
        NF.sat_input(link)                     # TikTok / Instagram / X links, other sites, '???' -> a readable error
    except NF.ManyLinks as e:                  # several different links in the one box: the check reads ONE (it took the first and
        from app.i18n import T                 # dropped the rest without a word) - the page's own words, in the member's language
        return jsonify(error=T("niche.sat.one_link"), code="one_link", links=e.n), 400
    except ValueError as e:
        return jsonify(error=str(e)), 400
    words = " ".join(str(d.get("words") or "").split())[:80]
    if words and not NF._phrase_ok(words):
        return jsonify(error="Type the niche in a few words next to the link, e.g. reddit stories"), 400
    m = d.get("mine") or {}
    mine = {k: str(m[k]).strip()[:24] for k in MINE_IN if isinstance(m, dict) and str(m.get(k) or "").strip()}
    if isinstance(m, dict) and m.get("x") in (True, "yes", "on", 1, "1"):
        mine["x"] = "yes"
    more = " ".join(str(d.get("mine_text") or "").split())[:400]
    try:
        if more:                               # "tv=50, age55=60, rpm=11.5": the calibration keys the fold-out has no box for
            got = NF.parse_mine(more, strict=True)
            if not got:
                raise ValueError("Could not read your other Studio numbers - type them as name=value, e.g. tv=50, age55=60, rpm=11.5")
            for k, v in got.items():
                if k == "x":
                    mine["x"] = "yes"
                elif k == "rank":
                    mine.setdefault("rank", f"{v} of {got['rank_of']}" if got.get("rank_of") else str(v))
                elif k != "rank_of" and k in MINE_IN:
                    mine.setdefault(k, str(v))  # a box the member filled wins over the same key typed here
        NF.parse_mine(mine, strict=True)       # '45 000' / '45.000' / '2,1' are read right; '2,1,5' or a 45 % CTR are refused, not misread
    except ValueError as e:
        return jsonify(error=str(e)), 400
    extra = {}
    if mine:
        extra["mine"] = mine
    if words:
        extra["words"] = words
    if d.get("fresh"):
        extra["fresh"] = True
    if d.get("mode") in ("long", "shorts"):
        extra["mode"] = d["mode"]
    args = dict(link=link[:300], **extra)
    busy = _busy("saturation")
    if len(busy) >= SAT_MAX_JOBS and not any(j["args"] == args for j in busy):
        return jsonify(error=f"{len(busy)} checks are already waiting - wait for them to finish, then check the next link "
                             "(one YouTube session at a time keeps your account safe)"), 429
    return jsonify(_job("saturation", **args))


def _sat_dir(key):
    d = NF.D("saturation", os.path.basename(key))
    if not os.path.exists(os.path.join(d, "result.json")):
        abort(404)
    return d


@bp.get("/api/niche/saturation/<key>")
def saturation_result(key):
    return jsonify(NF._j(os.path.join(_sat_dir(key), "result.json")))


@bp.get("/api/niche/saturation/<key>/card")
def saturation_card(key):
    """the verdict card: an HTML fragment for the page (?page=1 = the standalone card.html)"""
    d = _sat_dir(key)
    if request.args.get("page"):
        return send_from_directory(d, "card.html")
    return NF.saturation_card(NF._j(os.path.join(d, "result.json"))), 200, {"Content-Type": "text/html; charset=utf-8"}


# ------------------------------------------------------------------ comment miner (what viewers ask for)
COM_MAX_JOBS = 2                            # queued + running: 5 videos x 300 comments = ~85 YouTube requests each


@bp.post("/api/niche/comments")
def comments():
    d = request.get_json(force=True) or {}
    url = (d.get("url") or "").strip()[:300]
    if not _yt_ref(url):
        return jsonify(error="Paste a YouTube video, Short or channel link (youtube.com/@name)"), 400

    def clamp(k, dflt):
        try:
            v = int(float(d.get(k) or dflt))
        except (TypeError, ValueError):
            v = dflt
        lo, hi = NC.LIMITS[k]
        return max(lo, min(hi, v))
    args = {"url": url, "videos": clamp("videos", 5), "max": clamp("max", 300)}
    if NC.run_size(url, args["videos"], args["max"]) > NC.MAX_TOTAL:    # ~1 request per 20 comments: one run stays under ~160 requests
        return jsonify(error=f"{args['videos']} videos x {args['max']} comments is too much for one run (max {NC.MAX_TOTAL:,} comments) - "
                             "read fewer videos or fewer comments"), 400
    if d.get("latest"):
        args["latest"] = True
    if d.get("fresh"):
        args["fresh"] = True
    if d.get("mode") in ("long", "shorts"):
        args["mode"] = d["mode"]
    busy = _busy("comments")
    if len(busy) >= COM_MAX_JOBS and not any(j["args"] == args for j in busy):
        return jsonify(error=f"{len(busy)} comment reads are already waiting - let them finish first "
                             "(one YouTube session at a time keeps your account safe)"), 429
    return jsonify(_job("comments", **args))


def _com_idea(i):
    vids = [v.get("id") if isinstance(v, dict) else v for v in i.get("videos") or []]
    return {"rank": i.get("rank"), "idea": i.get("idea"), "idea_title": i.get("idea_title"), "n_commenters": i.get("n_commenters") or 0,
            "likes": i.get("likes") or 0, "quotes": (i.get("quotes") or [])[:3], "paraphrases": (i.get("paraphrases") or [])[:3],
            "videos": [v for v in vids if v], "why": i.get("why"), "format": i.get("format"), "kind": i.get("kind"),
            "signal": i.get("signal"), "per_100": i.get("per_100")}


def _com_group(xs, field):
    return [{"text": x.get(field), "n_commenters": x.get("n_commenters") or 0, "likes": x.get("likes") or 0} for x in xs or [] if x.get(field)]


@bp.get("/api/niche/comments/<cid>")
def comments_result(cid):
    """the comment panel: ranked wants (Claude's answer for THIS set of comments, else the Python draft) + corrections / complaints /
    praise / audience hints + the videos read. Never raw comments, comment ids or anything about the authors."""
    cid = os.path.basename(cid)
    x = NC.load(cid)
    if not x:
        abort(404)
    d, a = x["data"], x.get("answer")
    vkeys = ("n", "id", "url", "title", "views", "x", "days", "minutes", "short", "read", "est_comments", "comments_per_1k_views", "error",
             "comments_off", "hearts_everything", "hearted_share", "replayed")
    reqs = sorted([r for r in NF.requests() if r.get("kind") == "comments" and r.get("cid") == cid], key=lambda r: r.get("created", 0))
    r = reqs[-1] if reqs else None
    aud = dict(d.get("audience") or {}, **({k: a["audience"].get(k) for k in ("share_55_plus_hint", "young_hint", "notes")
                                            if a["audience"].get(k) not in (None, "")} if a else {}))
    for k in ("share_55_plus_hint", "young_hint"):
        aud[k] = NC._hint(aud.get(k))                  # silence reads "unclear", never "none"
    return jsonify(
        cid=cid, channel=d.get("channel"), input=d.get("input"), kind=d.get("kind"), mode=d.get("mode"), latest=d.get("latest"),
        params=d.get("params"), created=d.get("created"), totals=d.get("totals"), run=d.get("run"),
        audience=aud,
        buckets={k: {"n": b.get("n"), "commenters": b.get("commenters")} for k, b in (d.get("buckets") or {}).items()},
        videos=[{k: v.get(k) for k in vkeys} for v in d.get("videos") or []],
        answer={"ideas": [_com_idea(i) for i in a.get("ideas") or []], "corrections": _com_group(a.get("corrections"), "claim"),
                "complaints": _com_group(a.get("complaints"), "what"), "praise": _com_group(a.get("praise"), "what"),
                "saved": a.get("saved"), "unsupported": len(a.get("unsupported") or [])} if a else None,
        # the draft lists only wants 2+ people share (+ part-2 / "more like this" asks): 1-person sentence pieces are left to Claude
        draft=[_com_idea(i) for i in (d.get("draft_ideas") or []) if (i.get("n_commenters") or 0) >= 2 or i.get("kind") in ("part2", "more")][:25]
        if not a else [],
        draft_single=sum(1 for i in d.get("draft_ideas") or [] if (i.get("n_commenters") or 0) < 2 and i.get("kind") not in ("part2", "more"))
        if not a else 0,
        thin_below=NC.THIN,
        older_answer=x.get("older_answer"), request={k: r.get(k) for k in ("id", "status", "detail")} if r else None,
        has_analysis=os.path.exists(NF.D("analyses", cid, "data.json")), auto=bool(STATE["auto"]))


@bp.post("/api/niche/comments/<cid>/forget")
def comments_forget(cid):
    """privacy: delete this channel's mined comments + the cached comment reads of its videos (this PC only)"""
    cid = os.path.basename(cid)
    if cid.lower() == "all" or not os.path.exists(NF.D("analyses", cid, "comments.json")):
        abort(404)
    if any(j["args"].get("url") for j in _busy("comments")):
        return jsonify(error="A comment read is running - wait for it to finish, then delete"), 409
    for r in NF.requests():
        if r.get("kind") == "comments" and r.get("cid") == cid and r.get("status") != "running":
            for ext in (".json", ".answer.md"):
                p = NF.D("requests", r["id"] + ext)
                if os.path.exists(p):
                    os.remove(p)
    NC.forget(cid)
    _CIX.pop(cid, None)
    return jsonify(ok=True)


# ------------------------------------------------------------------ idea board (score ideas, owner verdicts, results -> feedback)
STATUSES = getattr(NI, "STATUSES", ("proposed", "approved", "rejected", "made", "uploaded"))
SOURCES = {"member": "member", "comments": "viewer comments (comment miner)", "claude ideas": "claude (nichefinder ideas)"}
NUM_RX = r"[\d\s.,]+[kKmM]?"


def _txt(v, n):
    return " ".join(str(v or "").split())[:n]


def _err(e, code=400):
    return jsonify(error=str(e) or e.__class__.__name__), code


def _demand(x):
    """the comment miner's demand behind an idea (people asking, the want in plain words, the videos they asked under) - numbers and
    public video ids / titles only, never comment text or authors"""
    if not isinstance(x, dict):
        return None
    def num(v, cast=int):
        try:
            return cast(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None
    vids = []
    for v in (x.get("videos") or [])[:5]:
        if isinstance(v, dict) and re.fullmatch(r"[A-Za-z0-9_-]{11}", str(v.get("id") or "")):
            vids.append({"id": v["id"], "views": num(v.get("views")), "x": num(v.get("x"), float), "title": _txt(v.get("title"), 120) or None})
    out = {"people": max(0, min(100000, num(x.get("people")) or 0)), "kind": x.get("kind") if x.get("kind") in ("subject", "part2", "format", "more") else "subject",
           "signal": x.get("signal") if x.get("signal") in ("asked", "discussed", "corrected") else None, "idea": _txt(x.get("idea"), 160) or None,
           "videos": vids, "commenters": num(x.get("commenters"))}
    return out if out["people"] or vids else None


def _board_or_404(name):
    b = NI._bload(name, must=False)
    if not b:
        abort(404)
    return b


def _bview(name):
    v = NI.board_view(name)
    v["busy"] = [{"id": j["id"], "kind": j["kind"]} for j in JOBS.values() if j["kind"] in ("board_score", "board_baseline")
                 and j["args"].get("board") == v["name"] and j["status"] in ("queued", "running")]
    return v


@bp.get("/api/niche/boards")
def boards_list():
    imp = []
    for a in NF.analyses():                    # analysed channels with Claude's ideas saved = one-click import
        n = len((NF._j(NF.D("analyses", a["id"], "ideas.json"), {}) or {}).get("claude_ideas") or [])
        if n:
            imp.append({"cid": a["id"], "name": a["name"], "ideas": n})
    return jsonify(boards=NI.boards(), importable=imp, statuses=list(STATUSES))


@bp.get("/api/niche/board/<name>")
def board_get(name):
    _board_or_404(name)
    return jsonify(board=_bview(name))


def _target_ok(t):
    try:
        NF.sat_input(t)
        return None
    except ValueError as e:
        return str(e)


@bp.post("/api/niche/board")
def board_create():
    d = request.get_json(force=True) or {}
    name, target, bl = _txt(d.get("name"), 60), _txt(d.get("target"), 200), _txt(d.get("baseline"), 200)
    if len(name) < 2 or NF._slug(name, 60) == "x":
        return jsonify(error="Name the board, e.g. ancient history ideas"), 400
    if NI._bload(name, must=False):
        return jsonify(error=f'A board called "{NF._slug(name, 60)}" already exists - pick it above, or use another name'), 400
    if not target:
        return jsonify(error="Say what the ideas are judged against: the niche in words (with a saturation check of those words) or a channel link"), 400
    bad = _target_ok(target)
    if bad:
        return jsonify(error=bad), 400
    numeric = bool(re.fullmatch(NUM_RX, bl)) if bl else False
    if bl and not numeric and not _yt_ref(bl):
        return jsonify(error="Baseline = your channel's typical views (e.g. 5000) or your channel link"), 400
    try:
        b = NI.board_new(name, target, bl if numeric else None)
    except SystemExit as e:
        return _err(e)
    job = _job("board_baseline", board=b["name"], value=bl) if bl and not numeric else None
    return jsonify(board=_bview(b["name"]), job=job)


@bp.post("/api/niche/board/<name>/add")
def board_add(name):
    d = request.get_json(force=True) or {}
    items = d.get("items")
    if not isinstance(items, list):
        items = [{"title": t} for t in (d.get("titles") or [])] or [{"title": ln.strip(" -*\t")} for ln in str(d.get("text") or "").splitlines()]
    items = [i for i in items if isinstance(i, dict) and _txt(i.get("title"), 200)][:40]
    if not items:
        return jsonify(error="Type at least one idea title (one per line)"), 400
    target = _txt(d.get("target"), 200) or None
    if not NI._bload(name, must=False):
        if NF._slug(name, 60) == "x":
            return jsonify(error="Name the board"), 400
        if not target:
            return jsonify(error="A new board needs what its ideas are judged against: a channel link or the niche in words"), 400
        bad = _target_ok(target)
        if bad:
            return jsonify(error=bad), 400
    src = SOURCES.get(d.get("source"), "member")
    fmt = lambda f: f if f in ("long", "short") else None
    added, b = [], None
    try:
        for it in items:
            b, a = NI.board_add(name, [_txt(it.get("title"), 200)], why=_txt(it.get("why") or d.get("why"), 300) or None,
                                frm=_txt(it.get("from") or d.get("from"), 200) or None, source=src, target=target, fmt=fmt(it.get("format")),
                                demand=_demand(it.get("demand")) if src == SOURCES["comments"] else None)
            added += a
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(b["name"]), added=len(added), skipped=len(items) - len(added))


@bp.post("/api/niche/board/<name>/import")
def board_import(name):
    d = request.get_json(force=True) or {}
    cid = os.path.basename(str(d.get("cid") or ""))
    if not cid or not os.path.exists(NF.D("analyses", cid, "ideas.json")):
        return jsonify(error="Get Claude's ideas for that channel first (Get ideas)"), 400
    try:
        b, added = NI.board_import(name, cid)
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(b["name"]), added=len(added))


@bp.post("/api/niche/board/<name>/score")
def board_score(name):
    b = _board_or_404(name)
    d = request.get_json(force=True) or {}
    if not b.get("target"):
        return jsonify(error="This board has no target yet - say what its ideas are judged against"), 400
    if not b["ideas"]:
        return jsonify(error="Add ideas first"), 400
    ids = [str(i) for i in (d.get("ids") or []) if re.fullmatch(r"i?\d{1,5}", str(i))][:40]
    if not ids and not d.get("all") and all(i.get("score") for i in b["ideas"]):
        return jsonify(error="Every idea already has a score - press Re-score all to score them again"), 400
    busy = _busy("board_score", board=b["name"])
    if busy:
        return jsonify(busy[0])
    if len(_busy("board_score")) >= 2:
        return jsonify(error="Two boards are being scored already - wait for them (one YouTube session at a time)"), 429
    args = {"board": b["name"]}
    if ids:
        args["ids"] = ids
    for k in ("all", "offline", "fresh"):
        if d.get(k):
            args[k] = True
    return jsonify(_job("board_score", **args))


@bp.post("/api/niche/board/<name>/verdict")
def board_verdict(name):
    _board_or_404(name)
    d = request.get_json(force=True) or {}
    try:
        NI.board_verdict(name, str(d.get("id") or ""), bool(d.get("ok")), _txt(d.get("reason"), 300))
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(name))


@bp.post("/api/niche/board/<name>/status")
def board_status(name):
    _board_or_404(name)
    d = request.get_json(force=True) or {}
    if d.get("status") not in STATUSES:
        return jsonify(error="status must be one of " + ", ".join(STATUSES)), 400
    try:
        NI.board_status(name, str(d.get("id") or ""), d["status"])
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(name))


@bp.post("/api/niche/board/<name>/result")
def board_result(name):
    _board_or_404(name)
    d = request.get_json(force=True) or {}
    views, days, url = _txt(d.get("views"), 20), _txt(d.get("days"), 6), _txt(d.get("url"), 300)
    if not views:
        return jsonify(error="Type the video's views, e.g. 45000 or 45k"), 400
    if days and not re.fullmatch(r"\d{1,4}", days):
        return jsonify(error="Days since upload = a whole number, e.g. 14"), 400
    if url and not re.match(r"https?://", url):
        return jsonify(error="The video link must start with https://"), 400
    try:
        NI.board_result(name, str(d.get("id") or ""), views, days=days or None, url=url or None)
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(name))


@bp.post("/api/niche/board/<name>/baseline")
def board_baseline(name):
    b = _board_or_404(name)
    d = request.get_json(force=True) or {}
    v = _txt(d.get("value"), 200)
    if not v:
        return jsonify(error="Type your channel's typical views (e.g. 5000) or paste your channel link"), 400
    if re.fullmatch(NUM_RX, v):
        try:
            NI.board_baseline(name, v)
        except SystemExit as e:
            return _err(e)
        return jsonify(board=_bview(name), job=None)
    if not _yt_ref(v):
        return jsonify(error="Baseline = your channel's typical views (e.g. 5000) or your channel link"), 400
    return jsonify(board=_bview(name), job=_job("board_baseline", board=b["name"], value=v))


@bp.post("/api/niche/board/<name>/remove")
def board_remove(name):
    _board_or_404(name)
    d = request.get_json(force=True) or {}
    try:
        NI.board_remove(name, str(d.get("id") or ""))
    except SystemExit as e:
        return _err(e)
    return jsonify(board=_bview(name))


# ------------------------------------------------------------------ jobs, runs, analyses, hand-offs
@bp.get("/api/niche/job/<jid>")
def job(jid):
    j = JOBS.get(jid)
    if not j:
        abort(404)
    return jsonify(j)


@bp.get("/api/niche/run/<rid>")
def run(rid):
    p = NF.D("runs", os.path.basename(rid), "report.json")
    if not os.path.exists(p):
        abort(404)
    return jsonify(NF._j(p))


@bp.get("/api/niche/run/<rid>/report.html")
def run_html(rid):
    d = NF.D("runs", os.path.basename(rid))
    if not os.path.exists(os.path.join(d, "report.html")):
        abort(404)
    return send_from_directory(d, "report.html")


@bp.get("/api/niche/analysis/<cid>")
def analysis(cid):
    d = NF.D("analyses", os.path.basename(cid))
    data = NF._j(os.path.join(d, "data.json"))
    if not data:
        abort(404)
    v = os.path.join(d, "verdict.md")
    return jsonify(data=data, verdict=open(v, encoding="utf-8").read() if os.path.exists(v) else None,
                   ideas=NF._j(os.path.join(d, "ideas.json")), has_thumbs=os.path.exists(os.path.join(d, "thumbs.jpg")),
                   has_comments=os.path.exists(os.path.join(d, "comments.json")))


@bp.get("/api/niche/analysis/<cid>/thumbs.jpg")
def thumbs(cid):
    d = NF.D("analyses", os.path.basename(cid))
    if not os.path.exists(os.path.join(d, "thumbs.jpg")):
        abort(404)
    return send_from_directory(d, "thumbs.jpg")


@bp.post("/api/niche/to-scripts")
def to_scripts():
    """hand-off: a Script Reaper catalogue request on the channel's best outlier (or the video the member picked) + chosen ideas.
    A channel known only from its mined comments uses its best mined video (the one with the highest x)."""
    d = request.get_json(force=True) or {}
    cid = os.path.basename(d.get("cid") or "")
    url = (d.get("url") or "").strip()[:300] or None
    if url and not NF._vid(url):
        return jsonify(error="Pick a video link for the Script Reaper"), 400
    if cid and not url and not os.path.exists(NF.D("analyses", cid, "data.json")):
        x = NC.load(cid) if os.path.exists(NF.D("analyses", cid, "comments.json")) else None
        vids = [v for v in ((x or {}).get("data") or {}).get("videos") or [] if v.get("url") and not v.get("error")]
        if vids:
            url = max(vids, key=lambda v: (v.get("x") or 0, v.get("views") or 0))["url"]
    if not cid or not (url or os.path.exists(NF.D("analyses", cid, "data.json"))):
        return jsonify(error="Get the ideas (or analyze the channel) first"), 400
    try:
        rid = NF.to_script_reaper(cid, url, [t for t in (d.get("topics") or []) if isinstance(t, str)][:15] or None)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(rid=rid)


@bp.post("/api/niche/request/<rid>/cancel")
def cancel(rid):
    rid = os.path.basename(rid)
    r = NF._j(NF.D("requests", rid + ".json"))
    if not r:
        abort(404)
    if r["status"] == "running":
        return jsonify(error="Claude is working on this one right now"), 400
    for ext in (".json", ".answer.md"):
        p = NF.D("requests", rid + ext)
        if os.path.exists(p):
            os.remove(p)
    return jsonify(ok=True)
