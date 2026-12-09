# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""COMMENT MINER - what viewers ASK for, from public YouTube comments (Wiz of YT study: research/wizofyt/LESSONS.md section 3, Build 1).
Numbers here (Python), judgement by Claude (a PROMPT file, like studio.nichefinder analyze / studio.scripter).

  python -m studio.nichecomments mine <video | Short | channel | @handle> [--videos 5] [--max 300] [--replies 0] [--latest]
                                      [--shorts|--long] [--fresh] [--queue]
        a video / Short = that one video; a channel = its top N OUTLIER uploads (x its median >= 2, older than 4 days, last 12 months,
        filled with the next best when there are fewer; a Shorts channel = its outlier Shorts); --latest = its newest uploads instead
        (the member's own channel). yt-dlp reads the TOP comments (no replies unless --replies N) -> cache, a Python pre-pass tags
        REQUEST (incl. "part 2", "X next", "you forgot / no mention of X") / CORRECTION / COMPLAINT / PRAISE / LIFE (age, family, "my
        father served") / AI (viewers noticing AI) / QUESTION, drops word-for-word bot copies of top comments (COPY: one voice, not two),
        ignores hearts when the creator hearts nearly every comment, clusters the requests into a draft idea list (distinct commenters,
        never comment counts) -> library/nichefinder/analyses/<cid>/comments.json + comments.prompt.md (comment ids c1.. + a set id).
        --queue also opens a Niche Finder request of kind "comments" ("process my niche requests": nichefinder next / prompt / save /
        auto send that kind here). Max 3,000 comments per run (videos x --max, ~160 requests): more is refused ("read fewer videos or
        fewer comments"). A run where no video returned comments (private / members-only / age-gated / comments off) is refused: no
        comments.json, no prompt, no request. Only youtube.com / *.youtube.com / youtu.be links (or a bare @handle / UC id) are read.
  python -m studio.nichecomments save <cid | request id> <answer.md>   Claude's answer (one ```json block, layout in the prompt) ->
        comments_answer.json (+ comments_answers/<set>.json): ideas RANKED by distinct commenters, recounted here from the comment ids
        Claude cites (a typed count is never trusted); signal asked | discussed | corrected (an "asked" idea none of whose 3+ cited
        comments is a REQUEST reads "discussed" = a segment viewers reacted to, a spin-off idea); a quote is kept only when it IS in
        one of the idea's cited comments (else it shows as a paraphrase, without quote marks); ties sort asked > discussed, then fit to
        the channel's titles, then likes; a top idea under 3 people = THIN (hints, not a ranking); an answer written for another set
        of comments is refused, and load() never shows an answer next to a different set
  python -m studio.nichecomments show <cid>          the ranked list (Claude's answer when saved, else the Python draft)
  python -m studio.nichecomments prompt <cid>        write the prompt again (after a pre-pass change)
  python -m studio.nichecomments auto <cid | rid>    headless `claude -p --model sonnet` answers the prompt (like nichefinder auto)
  python -m studio.nichecomments forget <video id | cid | all>   delete cached comments + every file holding their text: a video id ->
        its cache, and each channel's mined set holding it is pre-passed again without it (0 calls; its old answers go); a cid -> its
        mined files, its comment requests and EVERY cached read of that channel (earlier sets too)
  python -m studio.nichecomments reprepass <cid | all>   the current pre-pass rules on mined sets, from their cached reads (0 calls;
        same reads = same set id, Claude's answer stays)
  python -m studio.nichecomments clear               remove a stale run lock (refused while a run touches it)

YouTube etiquette (members must never get blocked): ONE run at a time on the PC (library/nichefinder/cache/comments/.mine.lock, touched
every 60 s; stale when its pid is gone or it was not touched for 10 min - a reused pid never blocks forever), every
video read holds the shared fair lock (studio.ytlock.YtLock, one video per hold so other jobs interleave, touched while it runs),
yt-dlp paces its own pages >= 4 s apart (sleep_interval_requests), >= 8 s between two videos, the player is NOT downloaded (web client
from the watch page, no HLS / DASH manifests, no player JS): a video costs 1 watch page + 1 comment-section call + 1 call per ~20
comments (300 comments ~ 17 calls, ~80 s). Cached 7 days in library/nichefinder/cache/comments/<video id>.json (errors 1 day; --fresh
re-reads only what is older than 6 h). The first 429 / "not a bot" stops the run and blocks every YouTube tool on this PC for ~1 h
(nichefinder's cache/blocked.json, read again once the lock is ours: a block recorded while we queued sends 0 requests). Never a retry
loop: a video that fails is skipped. Members-only / private / age-gated videos are skipped (never read behind a login): the watch
page is read first (extract_info process=False) and the comment pages only when yt-dlp says availability is public / unlisted and
the age limit is under 18 - the member's cookies.txt (a temp copy, like the rest of the tool) never opens gated comments.
PRIVACY: comment authors are never stored - no names, handles, avatars, channel links or comment ids. `a` = the first 8 hex of a sha1 of
the author id with a random salt kept on this PC only (cache/comments/_salt.txt) - only to count DISTINCT commenters. @handles,
links and e-mail addresses inside the text become "@user" / "[link]" / "[email]". Quotes in answers are cut to 10 words. Everything
stays in library/nichefinder (git-ignored); `forget` deletes it.

Stored per comment: t (text, <= 600 chars), likes, reply (bool), ts (approximate: YouTube says "2 months ago"), pinned, hearted,
by_uploader, a. Per video: title, views, likes, the comment estimate, length, date, heatmap ("most replayed", free in the same call).

HOOKS (for the page / nichefinder integrator; this module never edits nichefinder):
  mine(ref, videos=5, max_n=300, replies=0, latest=False, mode=None, fresh=False, cb=None, queue=False) -> {cid, name, rid, prompt, ...}
  load(cid) -> {"data": the pre-pass without the raw comments, "answer": the answer for THIS set or None, "older_answer": {saved, videos}|None}
  prompt_for(rid_or_cid) -> prompt path;  save(rid_or_cid, answer_path);  auto(rid_or_cid)
  top_requests(cid, n=10) -> [{"idea", "idea_title", "commenters", "signal"}]  (for `nichefinder ideas --from-comments`)
  audience_block(cid) -> "AUDIENCE SAYS" text (paraphrased clusters, never raw comments) for scripter catalogue prompts
  corrections(cid) -> [{"claim", "commenters"}]  (for SOURCES TO CHECK; nichefinder.to_script_reaper adds both to the request notes)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, os, re, secrets, sys, threading, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from studio import nichefinder as NF                     # channel cache helpers, the block file, request queue (imported, never edited)
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)
from studio import untrusted as UD  # noqa: E402  (the prompt's comments: one BEGIN / END UNTRUSTED DATA pair, security 2026-11-22)

CDIR = os.path.join(NF.CACHE, "comments")
TTL, ERR_TTL = 7 * 86400, 86400
DAY = 86400.0
VIDEO_GAP = 8.0                                          # s between two videos (LESSONS Build 1)
MAX_TEXT, PROMPT_TEXT, PROMPT_LINES = 600, 280, 450
LIMITS = {"videos": (1, 10), "max": (20, 1000), "replies": (0, 100)}
THIN = 3                                                 # a top idea with fewer people than this = hints, not a ranking
MAX_TOTAL = 3000                                         # videos x comments per run (~160 requests); the page offers at most 10 x 300
_LAST_VIDEO = [0.0]
_YT_CALLS = [0]                                          # yt-dlp requests made by this process for comments


# ------------------------------------------------------------------ privacy helpers
def _salt():
    p = os.path.join(CDIR, "_salt.txt")
    try:
        s = open(p, encoding="utf-8").read().strip()
        if len(s) >= 16:
            return s
    except OSError:
        pass
    os.makedirs(CDIR, exist_ok=True)
    s = secrets.token_hex(16)
    open(p, "w", encoding="utf-8").write(s)
    return s


def _ahash(author_id, salt):
    return hashlib.sha1((salt + "|" + author_id).encode("utf-8")).hexdigest()[:8] if author_id else None


def _scrub(t, n=MAX_TEXT):
    t = (t or "").replace("\r", " ")
    t = re.sub(r"https?://\S+|www\.\S+", "[link]", t)
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", t)
    t = re.sub(r"(?<![\w@])@(?!\d+:\d)[\w.\-]{2,}", "@user", t)        # "@12:41" is a timestamp, not a handle
    t = re.sub(r"\s+", " ", t).strip()
    return t[:n]


def _words(t, n=10, keys=None):
    """at most n words of one comment; with keys (subject word stems) the n-word window that holds the most of them - a cut that drops
    the subject ("it would be cool if you made a video about ...") says nothing"""
    w = _scrub(t, 400).split()
    if len(w) <= n:
        return " ".join(w)
    i = 0
    if keys:
        hit = [1 if NF._stem(re.sub(r"[^\w']", "", x.lower()).strip("'")) in keys else 0 for x in w]
        i = max(range(len(w) - n + 1), key=lambda k: (sum(hit[k:k + n]), -k))
    return ("... " if i else "") + " ".join(w[i:i + n]) + (" ..." if i + n < len(w) else "")


def _hint(v):
    """an audience hint for display: silence (no / few people saying their age) reads "unclear", never "none" (old pre-passes said none)"""
    return "unclear" if v in (None, "", "none") else v


def _qnorm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (s or "").lower().replace("’", "'").replace("'", ""))).strip()


def _has_keys(t, keys):
    return any(NF._stem(re.sub(r"[^\w']", "", x.lower()).strip("'")) in keys for x in (t or "").split())


def _verbatim(q, texts):
    """is the quote really in one of the cited comments? (case and punctuation ignored; '...' cut marks allowed)"""
    parts = [_qnorm(p) for p in re.split(r"\.\.\.|…", q or "") if _qnorm(p)]
    if not parts:
        return False
    nt = [f" {_qnorm(t)} " for t in texts]
    return any(all(f" {p} " in t for p in parts) for t in nt)


# ------------------------------------------------------------------ one run at a time + the shared YouTube lock
RUN_LOCK = os.path.join(CDIR, ".mine.lock")
RUN_STALE = 600                                          # s without a touch = the run crashed / was killed (the live run touches it every 60 s)


def _run_lock_state():
    """-> (pid, age in s) of the run lock, or None when there is none"""
    try:
        pid = int(open(RUN_LOCK).read().strip() or 0)
    except (OSError, ValueError):
        pid = 0
    try:
        return pid, time.time() - os.path.getmtime(RUN_LOCK)
    except OSError:
        return None


class _RunLock:
    """ONE comment-miner run per PC. Stale when its pid is gone OR it was not touched for RUN_STALE s (a killed server's pid can be
    reused by any Windows process: the pid alone would block every later run forever); `nichecomments clear` removes a stale one."""

    def __init__(self):
        self.p = RUN_LOCK

    def __enter__(self):
        os.makedirs(CDIR, exist_ok=True)
        from studio.ytlock import _alive
        for _ in range(2):
            try:
                fd = excl_open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # (Windows delete pending -> FileExistsError)
                os.write(fd, str(os.getpid()).encode()); os.close(fd)
                self.stop = threading.Event()

                def keep():                               # touched while the run waits in the YouTube queue or reads
                    while not self.stop.wait(60):
                        try:
                            os.utime(self.p)
                        except OSError:
                            pass
                threading.Thread(target=keep, daemon=True).start()
                return self
            except FileExistsError:
                st = _run_lock_state()
                if st and st[0] and st[0] != os.getpid() and _alive(st[0]) and st[1] < RUN_STALE:
                    raise SystemExit("[lock] the comment miner is ALREADY RUNNING on this PC - WAIT for it to finish (one run at a time)")
                try:
                    os.remove(self.p)                    # a crashed run's lock (dead pid, or untouched for 10 min)
                except OSError:
                    pass
        raise SystemExit("[lock] could not take the comment-miner lock")

    def __exit__(self, *a):
        if getattr(self, "stop", None):
            self.stop.set()
        try:
            os.remove(self.p)
        except OSError:
            pass


def clear_lock():
    st = _run_lock_state()
    if not st:
        print("no comment-miner lock"); return
    from studio.ytlock import _alive
    if st[0] and _alive(st[0]) and st[1] < RUN_STALE:
        raise SystemExit(f"the comment miner is running (pid {st[0]}, touched {st[1]:.0f} s ago) - wait for it")
    os.remove(RUN_LOCK)
    print(f"removed a stale comment-miner lock (pid {st[0]}, untouched for {st[1]:.0f} s)")


class _Hold:
    """studio.ytlock.YtLock for one video, touched every 45 s while yt-dlp pages through the comments (a 1000-comment read can pass
    the 300 s stale limit)"""

    def __enter__(self):
        from studio.ytlock import YtLock
        self.L = YtLock(); self.L.__enter__()
        self.stop = threading.Event()

        def keep():
            while not self.stop.wait(45):
                self.L.touch()
        threading.Thread(target=keep, daemon=True).start()
        return self.L

    def __exit__(self, *a):
        self.stop.set()
        return self.L.__exit__(*a)


# ------------------------------------------------------------------ fetch
def _cache_path(vid):
    return os.path.join(CDIR, vid + ".json")


def _cache_ok(c, max_n, replies):
    if c.get("error"):
        return time.time() - (c.get("fetched") or 0) < ERR_TTL
    return (c.get("max_req", 0) >= max_n or c.get("complete")) and c.get("replies_req", 0) >= replies


GATED = ("private", "premium_only", "subscriber_only", "needs_auth")


def _gated(info):
    """a video only a logged-in account can open (yt-dlp availability / age limit) -> the reason, else None"""
    if not isinstance(info, dict):
        return None
    av = info.get("availability")
    if av in GATED:
        return f"availability {av}"
    if (info.get("age_limit") or 0) >= 18:
        return "age-restricted (18+)"
    return None


def fetch_comments(vid, max_n=300, replies=0, fresh=False, cb=None):
    """top comments of one video -> (cache dict, calls made). Cached 7 days; one YtLock hold; no retry."""
    p = _cache_path(vid)
    ok = lambda c: _cache_ok(c, max_n, replies)
    c = NF._cached(p, TTL, fresh, ok)
    if c:
        return c, 0
    NF._check_block()
    NF._ssl()
    import yt_dlp
    salt = _salt()
    calls, est, errs = [0], [None], []

    class _Log:
        def debug(self, m):
            if "Downloading" in m and not re.search(r"Downloading ~?\d+ (comments|items)", m) and not m.startswith("[download]"):
                calls[0] += 1
            mm = re.search(r"Downloading ~?([\d,]+) comments", m)
            if mm:
                est[0] = int(mm.group(1).replace(",", ""))
        info = debug

        def warning(self, m):
            if re.search(NF.BLOCK_RX, m, re.I):
                errs.append(m)

        def error(self, m):
            errs.append(m)

    o = {"quiet": True, "no_warnings": False, "skip_download": True, "getcomments": True, "ignore_no_formats_error": True,
         "sleep_interval_requests": NF.GAP, "socket_timeout": 40, "logger": _Log(), "noplaylist": True,
         "extractor_args": {"youtube": {"max_comments": [str(max_n), "all", str(replies), str(min(replies, 10)) if replies else "0",
                                                          "2" if replies else "1"],
                                         "comment_sort": ["top"], "player_client": ["web"], "player_skip": ["configs", "js"],
                                         "skip": ["hls", "dash", "translated_subs"]}}}
    from studio import netproxy                                     # the member's download proxy (optional): applied on the lane below
    gated = None
    with _Hold():
        c = NF._cached(p, TTL, fresh, ok)                # another job read it while we waited in the queue
        if c:
            return c, 0
        NF._check_block()                                # a block recorded while we waited: not one request into it
        d = VIDEO_GAP - (time.time() - _LAST_VIDEO[0])
        if d > 0:
            time.sleep(d)
        NF._wait()
        t0 = time.time()
        info, err, used = None, None, None
        try:
            # a free download lane (its own login when it has one) (wait=0: never waits for one under the YouTube lock) - never one
            # that rests after a bot check (GitHub issue #14); `used` = the lane it went through: a block is that lane's
            with netproxy.light(f"comment miner ({vid})", wait=0, pick=NF.lane_free):
                ck = NF._cookiefile()            # a temp copy of cookies.txt (the rest of the tool reads with it too - fewer bot walls),
                if ck:                           # asked ON the lane: none on one with its own login (apply hands yt-dlp that login - a
                    o["cookiefile"] = ck         # copy made before the lane was known stayed unused: security report 1, M-04)
                with yt_dlp.YoutubeDL(netproxy.apply(netproxy.with_lane_login(o))) as y:
                    used = NF._via()
                    # process=False: the watch page only - the comments are a lazy post-extractor, read below ONLY for a public video
                    info = y.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False, process=False)
                    gated = _gated(info)
                    if gated:
                        info.pop("__post_extractor", None)  # members-only / private / age-gated: never read behind the member's login
                    else:
                        yt_dlp.YoutubeDL.post_extract(info)  # the comment pages (~1 per 20 comments, paced by sleep_interval_requests)
        except Exception as e:
            err = str(e).split("\n")[0]
        finally:
            _LAST_VIDEO[0] = NF._LAST[0] = time.time()
            n = max(1, calls[0]); _YT_CALLS[0] += n; NF._CALLS[0] += n
    blob = " ".join([err or ""] + errs)
    if re.search(NF.BLOCK_RX, blob, re.I):                 # (the lane the call went through: only it rests when others are free)
        raise NF._blocked(re.search(NF.BLOCK_RX, blob, re.I).group(0) + ": " + blob[:200], lane=used)
    if gated and not err:
        err = gated
    if err or not info:
        why = err or "no data"
        if gated or re.search(r"members.only|join this channel|private video|sign in to confirm your age|age.restricted|inappropriate", why, re.I):
            why = "skipped (members-only / private / age-gated - never read behind a login): " + why[:120]
        c = {"id": vid, "error": why[:300], "fetched": time.time(), "comments": [], "n": 0}
        NF._w(p, c)
        NF._log(f"  [warn] comments of {vid}: {why[:160]}", cb)
        return c, calls[0]
    out = []
    for x in info.get("comments") or []:
        t = _scrub(x.get("text"))
        if not t:
            continue
        out.append({"t": t, "likes": int(x.get("like_count") or 0), "reply": (x.get("parent") or "root") != "root",
                    "ts": int(x["timestamp"]) if x.get("timestamp") else None, "pinned": bool(x.get("is_pinned")),
                    "hearted": bool(x.get("is_favorited")), "by_uploader": bool(x.get("author_is_uploader")),
                    "a": _ahash(x.get("author_id") or x.get("author"), salt)})
    roots = sum(1 for x in out if not x["reply"])
    hm = info.get("heatmap") or []
    c = {"id": vid, "title": info.get("title"), "views": info.get("view_count"), "likes": info.get("like_count"),
         "est_comments": est[0], "dur": info.get("duration"), "ts": info.get("timestamp"), "cid": info.get("channel_id"),
         "channel": info.get("channel") or info.get("uploader"), "short": "/shorts/" in (info.get("webpage_url") or "") or info.get("media_type") == "short",
         "heatmap": [round(float(h.get("value") or 0), 3) for h in hm][:200], "heatmap_step": round((info.get("duration") or 0) / max(1, len(hm)), 2) if hm else None,
         "comments_off": not out and not est[0], "max_req": max_n, "replies_req": replies, "sort": "top", "complete": roots < max_n,
         "n": len(out), "comments": out, "fetched": time.time(), "calls": calls[0], "seconds": round(time.time() - t0, 1)}
    NF._w(p, c)
    if c["cid"]:                                          # the watch page told us the channel: no resolve call next time
        hmap = NF._j(os.path.join(NF.CACHE, "handles.json"), {}) or {}
        hmap[f"https://youtu.be/{vid}".lower()] = c["cid"]; NF._w(os.path.join(NF.CACHE, "handles.json"), hmap)
    return c, calls[0]


# ------------------------------------------------------------------ which videos
def _long(v):
    return v.get("views") is not None and ((v.get("dur") or 0) >= 61 or v.get("dur") is None) and v.get("live") not in ("is_live", "is_upcoming", "was_live")


def yt_ref_ok(ref):
    """a bare @handle / UC.. channel id, or a link whose HOST is youtube.com / *.youtube.com / youtu.be ('notyoutube.com/@x',
    'evil.example/youtube.com/watch?v=..', a facebook.com/watch/?v=.. link -> False, before any request)"""
    from urllib.parse import urlsplit
    r = (ref or "").strip()
    if NF._is_cid(r) or re.fullmatch(r"@[\w.\-]{2,100}", r):
        return True
    u = r if re.match(r"^[a-z][a-z0-9+.\-]*://", r, re.I) else "https://" + r
    try:
        sp = urlsplit(u)
        host = (sp.hostname or "").lower()
    except ValueError:
        return False
    return sp.scheme in ("http", "https") and (host in ("youtube.com", "youtu.be") or host.endswith(".youtube.com"))


def pick(ref, n=5, latest=False, mode=None, fresh=False, cb=None):
    """-> {"kind": "video"|"channel", "cid", "name", "mode": long|shorts, "videos": [{id, title, views, x, days, short}]}"""
    ref = (ref or "").strip()
    if not yt_ref_ok(ref):
        raise SystemExit("Paste a YouTube video / Short link, a channel link or an @handle (only youtube.com / youtu.be links are read)")
    vid = NF._vid(ref)
    base, cid = NF.channel_base(ref)
    if vid and not base:                                 # what we already know about it (no request)
        known = NF._j(_cache_path(vid)) or NF._vcache(vid) or {}
        return {"kind": "video", "cid": known.get("cid"), "name": known.get("channel"), "mode": "shorts" if "/shorts/" in ref else mode,
                "videos": [{"id": vid, "short": "/shorts/" in ref, "title": known.get("title"), "views": known.get("views")}]}
    if not (base or cid):
        raise SystemExit("Paste a YouTube video / Short link, a channel link or an @handle")
    cid = NF.resolve(ref)                                # cached handle map, else one page
    now = time.time()
    cv = NF.light_channel(cid, "videos", fresh=fresh) if mode != "shorts" else None    # the full channel cache when fresh, else 2 pages
    longs = [v for v in (cv or {}).get("videos") or [] if _long(v)]
    use_shorts = mode == "shorts"
    cs = None
    if mode != "long" and (use_shorts or len(longs) < 8):
        cs = cv if (cv and cv.get("shorts")) else NF.light_channel(cid, "shorts", fresh=fresh)
        if use_shorts or len((cs or {}).get("shorts") or []) > len(longs):
            use_shorts = True
    c = (cs if use_shorts else cv) or {}
    if not c:
        raise SystemExit("could not read that channel's uploads (no public videos?)")
    NF.metrics(c, now)                                   # sets x (views / the channel median) on every listed upload
    name = c.get("name")
    if use_shorts:
        pool = [s for s in c.get("shorts") or [] if s.get("views") is not None]
        if latest:
            chosen = pool[:n]
        else:
            rest = pool[3:] if len(pool) > n + 3 else pool          # the 3 newest Shorts may still be growing
            chosen = sorted([s for s in rest if (s.get("x") or 0) >= 2], key=lambda s: -s["x"])[:n]
            chosen += sorted([s for s in rest if s not in chosen], key=lambda s: -(s.get("x") or 0))[:n - len(chosen)]
        vids = [{"id": s["id"], "title": s.get("title"), "views": s.get("views"), "x": s.get("x"), "days": None, "short": True} for s in chosen]
    else:
        pool = [v for v in c.get("videos") or [] if _long(v)]
        age = lambda v: (now - v["ts"]) / DAY if v.get("ts") else None
        if latest:
            chosen = pool[:n]
        else:
            settled = [v for v in pool if age(v) is None or age(v) >= 4]
            year = [v for v in settled if age(v) is None or age(v) <= 365]
            tiers = [sorted([v for v in year if (v.get("x") or 0) >= 2], key=lambda v: -v["x"]),
                     sorted([v for v in year if 1.2 <= (v.get("x") or 0) < 2], key=lambda v: -v["x"]),
                     sorted([v for v in settled if (v.get("x") or 0) >= 2 and v not in year], key=lambda v: -v["x"]),
                     sorted(settled, key=lambda v: -(v.get("views") or 0))]
            chosen = []
            for tier in tiers:
                for v in tier:
                    if len(chosen) < n and v not in chosen:
                        chosen.append(v)
        vids = [{"id": v["id"], "title": v.get("title"), "views": v.get("views"), "x": v.get("x"),
                 "days": round(age(v)) if age(v) is not None else None, "short": False} for v in chosen]
    if not vids:
        raise SystemExit("no upload to read comments from on that channel")
    return {"kind": "channel", "cid": cid, "name": name, "mode": "shorts" if use_shorts else "long", "videos": vids}


# ------------------------------------------------------------------ Python pre-pass (no LLM): tags, draft clusters, audience
PART_RX = r"\b(part|pt\.?|episode|ep\.?|vol\.?|volume)\s*(2|3|4|5|ii|iii|two|three|four)\b|\bsequel\b|\bsecond part\b|\bfollow.?up\b"
MAKE_MORE = r"\bmake more\b(?!\s+(sense|money|room|time|noise|mistakes?))"     # "starting to make more sense" is no request
NOT_Q = r"^(?!(who|who'?s|whos|what|what'?s|whats|which|is|are|you'?re|youre|ur|i'?m|im|coming|up|see you|watch)\b)"   # "who's next?" is no request
REQ_RX = [
    r"\b(make|made|do|cover|film|upload|post|create|drop)\s+(a\s+|an\s+|another\s+|one\s+more\s+|more\s+)?(video|one|episode|ep|part|series|documentary|doc|short)s?\s+(on|about|of|for|covering|regarding)\b",
    r"\b(would|it'?d|that'?d)\s+be\s+(so\s+|really\s+|very\s+)?(cool|nice|great|awesome|interesting|amazing|fun)\s+(if\s+(you|u)|to\s+(see|hear|learn))\b",
    r"\b(i'?d|i would|would)\s+(really\s+)?(like|love)\s+(to|too)\s+(know|learn|hear|see)\s+more\s+(about|on)\b",
    r"\b(please|pls|plz)\s+(make|do|cover|create|talk about|explain|go over|tell us)\b",
    r"\b(can|could|would|will)\s+(you|u)\s+(please\s+|pls\s+)?(make|do|cover|talk about|explain|go over|look into|tell us about|research)\b",
    r"\b(you|u)\s+(should|could|need to|have to|gotta)\s+(make|do|cover|talk about|look into|tell us about)\b",
    PART_RX,
    r"\b(what|how)\s+about\b",
    r"\b(next|future)\s+(video|episode)\s+(on|about|should|could|idea)\b|\bnext time (do|make|cover|talk about)\b|\bfor (the|your) next (video|episode|one)\b",
    r"\b(i'?d|i would|would)\s+(really\s+)?love\s+((to|too)\s+(see|hear|learn|watch)|a video|one on|an episode|more)\b|\b(love|like) (to|too) (see|watch|hear) more\b",
    r"\bshould (have )?(been|be) (on|in) (this|the|your) list\b|\byou (forgot|missed|left out)\b|\b(isn'?t|wasn'?t|not) (on|in) (the|this|your) list\b|"
    r"^no\s+[a-z][\w' -]{2,30}\s*\?|\b(no|not much|not any|didn'?t|did not|forgot to) mention(ed)?\b",              # a missing item = an idea
    r"\b(waiting|wait|can'?t wait)\s+for\s+(the\s+)?(next|part|video|episode)\b",
    r"\bmore\s+(videos?|episodes?|content)\s+(on|about|like)\b|\bmore of (these|this|them)\b|\bmore like this\b|" + MAKE_MORE,
    r"\b(do|make)\s+[^.!?\n]{2,40}?\s+next\b|\bnext\s+(do|make|cover|should be)\b|" + NOT_Q + r"[^.!?\n]{2,30}\s+next\s*(please|pls|plz)?\s*[!?.]*$",
    # "my suggestion say nope" is no request: a suggestion / request counts only next to a video / episode / topic
    r"\b(request|suggestion|suggest)\w*\b[^.!?\n]{0,30}\b(videos?|episodes?|topics?|subjects?|series|part)\b|"
    r"\b(videos?|episodes?|topic)\s+(request|suggestion|idea)s?\b",
    r"\b(fais|faites|fait)\s+(une|un)\s+(vid[ée]o|[ée]pisode)\b|\bhaz\s+(un|una)\s+(video|vídeo)\b|\bmach\s+(ein|mal ein)\s+video\b",
]
CORR_RX = (r"(^|[.!?]\s*)actually\b|\bactually,|\bactually (it|he|she|they|that|this|the|was|were|is|there|no)\b|that'?s (not|wrong|incorrect)|"
           r"\bincorrect\b|\bnot true\b|\binaccura|\bit (was|is)(n'?t| not)\b|\bmistake\b|\bcorrection\b|\bmispronounc|\bpronounced\b|"
           r"\byou (got|have) (it|that) wrong\b|\bsmall (nit|correction)\b|\bfact.?check|\bwrong (date|year|picture|image|map|photo|footage|name)\b|"
           r"\bnever happened\b|\bdebunked\b|\bmyth\b|^wrong\b|\b(is|was|are|were|that'?s|totally|completely|dead) wrong\b|\bwrong about\b|"
           r"\b(did not|didn'?t|never) (invent|synthesi[sz]e|discover|build|create|write|say|happen|exist|make)\b|\bwasn'?t (invented|discovered|built|the first|until)\b|"
           r"\bisn'?t (true|correct|accurate)\b")
COMPL_RX = (r"clickbait|click bait|\bai (voice|generated|slop|narrat|images?|pictures?|art|content|channel)|\bis (this|it|that) (channel |video |voice |narrator )?ai\b|"
            r"\b(this|the) (channel|video|voice|narrator) (is |sounds |seems )?(ai|robotic|fake)\b|\bvoice (sounds |is |seems )?(robotic|ai|fake|computer)|robot(ic)? voice|text.to.speech|\btts\b|misleading|\bwhere (is|was|are)\b|\bwhere'?s the\b|"
            r"\b(you|they|keeps?|kept) (keep |kept )?repeat(ed|ing|s)?\b|\brepeat(ed|ing|s)? (the )?(same )?(pictures?|images?|clips?|facts?|info|footage|scenes?|photos?|parts?|lines?)\b|"
            r"\b(same|reused?|recycled) (images?|pictures?|clips?|footage|photos?|stock)\b|\bsame video (again|as)\b|\btoo many ads\b|\bboring\b|\bwaste of time\b|\bdisappoint|\bunsubscrib|"
            r"pronunciation|\b(amount of|so many|too many|all the) ads\b|\bonly (covers?|covered|mentions?)\b|music (is )?too loud|\bcan'?t hear\b|\bstolen\b|\breupload|\bcopied\b|"
            r"\b(this|the) (video|story|channel|narrator|whole thing) (is|was|seems|looks) (so |totally |completely )?fake\b|\bfake (video|news|footage|images?|pictures?|story)\b|"
            r"\b(music|soundtrack|background music|organ)\b[^.!?\n]{0,25}?\b(is |was |gets )?(too |so |really |kinda |a bit )?(annoying|distracting|unnecessary|loud|drives me|ruins|overpowering)|"
            r"\b(annoying|distracting|loud|unnecessary) (background )?music\b|\bscript(ed)?\b.*\b(ai|chatgpt)\b|\bchatgpt\b")
NEG_RX = (r"\b(no|not an?|zero|isn'?t an?|wasn'?t an?|never an?)\s+(\w+\s+){0,2}?(ai|robot(ic)?|computer|tts|fake|text.to.speech)\s+"
          r"(voices?|narrat\w*|slop|images?|pictures?|art|content|channel)")    # "No stupid robot voice" is praise
PRAISE_RX = (r"best (video|channel|one|yet|series|narrator|voice|documentar)|thank(s| you) for|\bthank you\b|"
             r"love (this|these|your|the) (channel|videos?|series|content|voice|narrat)|\bmasterpiece\b|\bunderrated\b|\bsubscribed\b|"
             r"well (done|made|researched|told)|\bgreat (video|job|work|content|narrat)|\bamazing (video|work|content|channel)|"
             r"\bfavou?rite (channel|youtuber|series|video)\b|\bfell asleep\b|\bhelps? me (sleep|fall asleep)\b|\bbinge\b|\bkeep (it )?up\b|"
             r"\bwatched (it )?(twice|again)\b|\bso (good|interesting|fascinating)\b|\bfascinating\b|\bgoat\b|\blegend\b")
OLD_RX = (r"\b(i'?m|i am|im)\s*(5[5-9]|[6-9]\d)\b|\b(5[5-9]|[6-9]\d)\s*(years? old|yo|y/o|yrs? old)\b|\bgrand(kids|children|son|daughter)\b|"
          r"\bgreat.?grand|\bretired\b|\bretiree\b|\bmy (late )?(father|dad|grandfather|grandpa|granddad|uncle|mother|mom)\s+(served|fought|was in|flew|told me|survived)\b|"
          r"\bback in the (19)?[4-7]0'?s\b|\bin the (19)?[4-6]0'?s\b|\bwidow(er)?\b|\b(vietnam|korea|nam) vet|\bi served\b|\bwhen i was in the (army|navy|service|military)\b|"
          r"\bin my (late )?([6-9]0|sixties|seventies|eighties|nineties)'?s?\b|\bmy late (hub|hubby|husband|wife)\b|\bin (19)?[4-7]\d,? i was\b|\bas a (retired|veteran|grandparent)\b")
YOUNG_RX = (r"\b(i'?m|i am|im)\s*(1[0-9])\b|\b(1[0-9])\s*(years? old|yo|y/o)\b|\bmy (history )?teacher\b|\bhomework\b|\bin (my )?class\b|\bat school\b|"
            r"\bmiddle school\b|\bhigh school\b|\bmy mom (said|let)\b")
TV_RX = (r"\b(smart ?tv|on (the|my|our) (tv|television|big screen)|on tv\b|television|roku|chromecast|fire ?stick|apple tv|living ?room)|"
         r"\b(bed ?time|before (going to |i go to |we go to )?(bed|sleep)|(fall|falling|fell|drift|drifting) (asleep|off)|to sleep to|in bed)\b|"
         r"\b(my|our) (whole )?(family|wife|husband|kids|children|grandkids|partner) (and i )?(watch|watches|listen|listens|love)|"
         r"\bwe (all )?(watch|listen to) (this|these|your|it)\b|\bwith my (wife|husband|kids|family|grandkids|partner)\b")   # how / where they watch
LIFE_RX = OLD_RX + r"|" + YOUNG_RX + r"|" + TV_RX + r"|\bmy (father|dad|grandfather|grandpa|mother|mom|wife|husband|son|daughter|family)\b|\bwhen i was (a )?(kid|young|boy|girl|child)\b|\bas a (kid|child)\b"
QUEST_RX = r"\b(why|how|what|who|when|where|which|is|are|did|does|do|was|were|can|could|would|has|have)\b[^?]{0,200}\?"
AI_RX = r"\bai\b|\ba\.i\.|artificial intelligence|\bchatgpt\b|\bsora\b|\bveo\b|\bmidjourney\b|\bdeepfake|\bcgi\b"   # viewers noticing AI = a format signal


def _lang(t):
    """rough language of one comment: a non-Latin script by its letters, else the stop words of NF.STOP (en / fr / es / de / pt / it)"""
    import unicodedata
    letters = [ch for ch in t if ch.isalpha()]
    if len(letters) < 3:
        return None
    scripts = Counter(unicodedata.name(ch, "X").split(" ")[0] for ch in letters)
    sc, n = scripts.most_common(1)[0]
    if sc != "LATIN" and n / len(letters) > 0.5:
        return {"ARABIC": "ar", "CYRILLIC": "ru", "DEVANAGARI": "hi", "CJK": "zh", "HIRAGANA": "ja", "KATAKANA": "ja", "HANGUL": "ko",
                "THAI": "th", "HEBREW": "he", "GREEK": "el", "BENGALI": "bn", "TAMIL": "ta"}.get(sc, sc.lower()[:8])
    words = {w for w in re.findall(r"[a-zà-ÿ']+", t.lower()) if len(w) >= 2}
    best = max(NF.STOP, key=lambda k: len(words & set(NF.STOP[k].split())))
    return best if words & set(NF.STOP[best].split()) else None

SUBJ_RX = [
    r"\b(?:videos?|one|episodes?|ep|part|series|documentar(?:y|ies)|doc|shorts?)\s+(?:on|about|of|covering|regarding)\s+(?P<s>[^.!?\n;:()]{3,90})",
    r"\b(?:please|pls|plz|can you|could you|would you|will you|can u|could u|you should|you could|you need to|you have to|you gotta|u should)\s+"
    r"(?:please\s+|pls\s+)?(?:make|do|cover|create|talk about|explain|go over|look into|tell us about|research)\s+(?:a\s+|an\s+|one\s+|another\s+)?"
    r"(?:video\s+|one\s+|episode\s+|part\s+|doc\s+)?(?:on\s+|about\s+|of\s+)?(?P<s>[^.!?\n;:()]{3,90})",
    r"\b(?:what|how)\s+about\s+(?P<s>[^.!?\n;:()]{3,90})",
    r"\byou\s+(?:forgot|missed|left out)(?:\s+to\s+mention)?(?:\s+about)?\s+(?P<s>[^.!?\n;:()]{3,90})",
    r"\b(?:no|not much|not any|didn'?t|did not|forgot to)\s+mention(?:ed)?(?:\s+of)?\s+(?P<s>[^.!?\n;:()]{3,90})",
    r"^no\s+(?P<s>[a-z][\w' -]{2,30})\s*\?",
    r"\b(?:i'?d|i would|would)\s+(?:really\s+)?love\s+(?:too?\s+(?:see|hear|learn|watch)\s+)?(?:a\s+video\s+|one\s+|an\s+episode\s+|more\s+)?(?:on\s+|about\s+|of\s+)?(?P<s>[^.!?\n;:()]{3,90})",
    r"\bmore\s+(?:videos?\s+|content\s+|episodes?\s+)?(?:on|about)\s+(?P<s>[^.!?\n;:()]{3,90})",
    r"\b(?:do|make)\s+(?P<s>[^.!?\n;:()]{2,40}?)\s+next\b",
    r"\bnext\s+(?:do|make|cover|should be|video should be|one should be)\s+(?P<s>[^.!?\n;:()]{2,60})",
    NOT_Q + r"(?P<s>[^.!?\n;:()]{2,30}?)\s+next\s*(?:please|pls|plz)?\s*[!?.]*\s*$",
]
CUT_RX = (r"\s+\b(because|since|so that|and also|that would|it would|it'?d|i think|thanks|thank you|please|pls|plz|lol|haha|as well|too|"
          r"next|again|sometime|someday|soon|in the future|if you can|if possible|or something|you did|you'?ve|great video|love)\b.*$")
CLAUSE_RX = (r"\s+\b(which|who|whom|whose|that|where|while|but|because|so|if|then|was|were|is|are|am|had|has|have|did|does|would|could|"
             r"should|will|can|tend|tends|tended|used to|got|gets)\b.*$")    # a request subject ends at its first verb / clause boundary
PRONOUN = {"it", "this", "that", "them", "these", "those", "one", "more", "something", "anything", "him", "her", "us", "me", "same", "again"}
STOPX = NF.TITLE_STOP | set("""video videos one ones episode episodes ep part parts series doc documentary short shorts please pls plz next more about
also some any all really love see would could should like just make do cover talk explain tell us story stories history thing things
other another time maybe someone something everything much many very lot lots good great new old next some even""".split())


def _norm(t):
    """lowercase, straight quotes, emoji / symbols out (so "Ronaldo next 🔥" still ends on "next")"""
    t = (t or "").lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"[ \t]+", " ", re.sub(r"[^\w\s.,!?'&:;()#@/%$-]", " ", t)).strip()


def tags_of(t, title=None):
    low = _norm(t)
    tg = []
    if any(re.search(rx, low) for rx in REQ_RX):
        tg.append("REQUEST")
    if re.search(CORR_RX, low):
        tg.append("CORRECTION")
    cl = re.sub(NEG_RX, " ", low)                        # "no stupid robot voice" = praise, not a complaint
    if title and re.search(r"\bfake\b", _norm(title)):   # viewers echo a "...Sounds COMPLETELY Fake" title: no complaint
        cl = re.sub(r"\bfake\b", " ", cl)
    if re.search(COMPL_RX, cl):
        tg.append("COMPLAINT")
    if re.search(PRAISE_RX, low):
        tg.append("PRAISE")
    if re.search(LIFE_RX, low):
        tg.append("LIFE")
    if re.search(AI_RX, low):
        tg.append("AI")
    if "REQUEST" not in tg and re.search(QUEST_RX, low):
        tg.append("QUESTION")
    return tg


def _stem(w):
    return NF._stem(re.sub(r"'s$", "", w.strip("'").lower()).strip("'"))


def _keys(s, generic):
    ks = {_stem(w) for w in re.findall(r"[a-z0-9][a-z0-9'&.-]*", (s or "").lower()) if len(w) >= 3 or w.isdigit()}
    ks = {k for k in ks if k not in STOPX and _stem(k) not in STOPX}
    return (ks - generic) or ks


def subject_of(t, vtitle):
    """the subject a REQUEST asks for -> (kind, phrase): kind subject | part2 | more"""
    low = _norm(t)
    if re.search(PART_RX, low):
        return "part2", "Part 2 of: " + (vtitle or "this video")
    for rx in SUBJ_RX:
        m = re.search(rx, low, re.M)
        if m:
            s = re.sub(CUT_RX, "", m.group("s").strip())
            s = re.sub(r"^(a|an|the|some|any|on|about|of)\s+", "", s.strip(" ,-'\""))
            s = re.sub(r"[^\w\s'&.-]", "", s).strip(" .-")
            c2 = re.sub(CLAUSE_RX, "", s).strip(" .-")      # "dancing plague which was also said to be" -> "dancing plague"
            s = c2 if c2 else s
            w = s.split()
            if not w or all(x in PRONOUN for x in w) or re.match(r"more+\b", s) or re.search(r"\blike (this|these|that|those)\b", s):
                return "more", "More like: " + (vtitle or "this video")
            return "subject", " ".join(w[:8])
    if re.search(r"\bmore of (these|this|them)\b|\bmore like this\b|" + MAKE_MORE + r"|\bmore (videos?|episodes?) like\b", low):
        return "more", "More like: " + (vtitle or "this video")
    return None, None


def _channel_generic(titles):
    """words in > 30 % of the mined videos' titles are the channel's own vocabulary ('ancient', 'history'), not a request subject"""
    n = len(titles) or 1
    cnt = Counter(k for t in titles for k in {_stem(w) for w in re.findall(r"[a-z0-9']+", (t or "").lower().replace("’", "'")) if len(w) >= 3})
    return {k for k, c in cnt.items() if n >= 3 and c / n > 0.3}


def draft_clusters(reqs, generic):
    """greedy merge of request subjects that share their specific words (one person = one vote)"""
    cl = []
    for r in sorted(reqs, key=lambda r: -r["likes"]):
        if r["kind"] in ("part2", "more"):
            key = (r["kind"], r["v"])
            hit = next((c for c in cl if c.get("special") == key), None)
            if not hit:
                hit = {"special": key, "label": r["phrase"], "kind": r["kind"], "keys": set(), "members": []}
                cl.append(hit)
            hit["members"].append(r)
            continue
        ks = _keys(r["phrase"], generic)
        if not ks:
            continue
        best, bo = None, 0
        for c in cl:
            if c.get("special"):
                continue
            ov = len(ks & c["keys"])
            need = 1 if (len(ks) == 1 or len(c["label_keys"]) == 1) else 2
            if ov >= need and ov > bo:
                best, bo = c, ov
        if best:
            best["members"].append(r); best["keys"] |= ks
        else:
            cl.append({"label": r["phrase"], "kind": "subject", "keys": set(ks), "label_keys": set(ks), "members": [r]})
    out = []
    for c in cl:
        ms = c["members"]
        authors = {m["a"] or m["ref"] for m in ms}
        out.append({"idea": c["label"], "kind": c["kind"], "n_commenters": len(authors), "likes": sum(m["likes"] for m in ms),
                    "quotes": [_words(m["t"], 10, c.get("keys")) for m in ms[:2]], "videos": sorted({m["v"] for m in ms}),
                    "comments": [m["ref"] for m in ms][:30]})
    return sorted(out, key=lambda c: (-c["n_commenters"], -c["likes"]))


def _peaks(c):
    """the 'most replayed' moments (heatmap), the first 5 % (everyone sees the start) left out"""
    hm, step = c.get("heatmap") or [], c.get("heatmap_step") or 0
    if not hm or not step or (c.get("dur") or 0) < 120:          # a Short loops: its whole length is "most replayed"
        return []
    skip = max(1, len(hm) // 20)
    idx = sorted(range(skip, len(hm)), key=lambda i: -hm[i])
    out = []
    for i in idx:
        if all(abs(i - j) > 3 for j in out):
            out.append(i)
        if len(out) == 3:
            break
    return [{"t": int(i * step), "v": hm[i]} for i in sorted(out)]


def prepass(picked, caches):
    """every number + tag + the draft idea list -> the comments.json body (refs c1.. = the comments the prompt shows)"""
    titles = [c.get("title") or p.get("title") for p, c in zip(picked, caches)]
    generic = _channel_generic(titles)
    refs, vids, reqs = {}, [], []
    buckets = {k: {"n": 0, "authors": set(), "top": []} for k in ("REQUEST", "CORRECTION", "COMPLAINT", "PRAISE", "LIFE", "QUESTION", "AI")}
    authors_all = set()
    old_n = young_n = tv_n = 0
    langs = Counter()
    seen_text, copies = {}, 0
    k = 0
    for vi, (p, c) in enumerate(zip(picked, caches), 1):
        cm = c.get("comments") or []
        title = c.get("title") or p.get("title")
        tagc = Counter()
        h_share = sum(1 for x in cm if x.get("hearted")) / len(cm) if cm else 0
        hearts_ok = not (len(cm) >= 20 and h_share > 0.8)    # a creator who hearts EVERY comment (engagement tactic): a heart says nothing
        for x in cm:
            k += 1
            ref = f"c{k}"
            key = re.sub(r"\W+", "", _norm(x["t"]))[:200]
            orig = seen_text.get(key) if len(key) >= 15 else None
            tg = ["UPLOADER"] if x.get("by_uploader") else ["COPY"] if orig else tags_of(x["t"], title)
            refs[ref] = {"v": c.get("id") or p["id"], "vn": vi, "a": x.get("a"), "likes": x["likes"], "tags": tg, "t": x["t"],
                         "reply": x.get("reply"), "pinned": x.get("pinned"), "hearted": bool(x.get("hearted")) and hearts_ok}
            if orig:                                   # spam bots re-post a top comment word for word: one voice, not two
                refs[ref]["copy_of"] = orig; copies += 1
                continue
            if len(key) >= 15:
                seen_text[key] = ref
            if x.get("by_uploader"):
                continue
            if x.get("a"):
                authors_all.add(x["a"])
            langs[_lang(x["t"]) or "unknown"] += 1
            low = _norm(x["t"])
            if re.search(OLD_RX, low):
                old_n += 1
            if re.search(YOUNG_RX, low):
                young_n += 1
            if re.search(TV_RX, low):
                tv_n += 1
            for t in tg:
                tagc[t] += 1
                b = buckets[t]; b["n"] += 1; b["authors"].add(x.get("a") or ref); b["top"].append(ref)
            if "REQUEST" in tg:
                kind, phrase = subject_of(x["t"], title)
                if kind:
                    reqs.append({"ref": ref, "v": c.get("id") or p["id"], "a": x.get("a"), "likes": x["likes"], "t": x["t"],
                                 "kind": kind, "phrase": phrase})
        views = c.get("views") or p.get("views")
        est = c.get("est_comments")
        top40 = [r for r, d in sorted(((r, d) for r, d in refs.items() if d["vn"] == vi and not {"UPLOADER", "COPY"} & set(d["tags"])),
                                      key=lambda rd: -rd[1]["likes"])[:40]]
        vids.append({"n": vi, "id": c.get("id") or p["id"], "url": ("https://youtube.com/shorts/" if (p.get("short") or c.get("short")) else "https://youtu.be/") + (c.get("id") or p["id"]),
                     "title": title, "views": views, "x": p.get("x"), "days": p.get("days") if p.get("days") is not None else
                     (round((time.time() - c["ts"]) / DAY) if c.get("ts") else None), "minutes": round((c.get("dur") or 0) / 60, 1) if c.get("dur") else None,
                     "short": bool(p.get("short") or c.get("short")), "est_comments": est, "read": len(cm),
                     "comments_per_1k_views": round(est / views * 1000, 2) if est and views else None,
                     "tags": dict(tagc), "replayed": _peaks(c), "top40": top40, "error": c.get("error"), "comments_off": c.get("comments_off"),
                     "pinned_by_uploader": [_words(x["t"], 25) for x in cm if x.get("by_uploader") and x.get("pinned")][:1],
                     "hearted_share": round(h_share, 2), "hearts_everything": not hearts_ok,
                     "fetch": {"calls": c.get("calls"), "seconds": c.get("seconds"), "at": c.get("fetched")}})
    n_people = len(authors_all) or 1
    # people rarely say their age: silence is "unclear", never "none" (0 of 95 commenters stating an age is no proof of a young audience)
    hint = lambda n: "unclear" if n < 3 or n / n_people < 0.02 else "high" if n / n_people >= 0.03 else "some"
    aud = {"age_55_plus_mentions": old_n, "young_mentions": young_n, "tv_mentions": tv_n,
           "share_55_plus_hint": hint(old_n), "young_hint": hint(young_n),
           "languages": {k: round(v / max(1, sum(langs.values())), 2) for k, v in langs.most_common(6)}}
    for b in buckets.values():
        b["commenters"] = len(b.pop("authors"))
        b["top"] = sorted(b["top"], key=lambda r: -refs[r]["likes"])[:8]
    return {"videos": vids, "refs": refs, "buckets": buckets, "draft_ideas": draft_clusters(reqs, generic)[:40], "audience": aud,
            "totals": {"comments": len(refs), "commenters": len(authors_all), "requests": buckets["REQUEST"]["n"], "request_subjects": len(reqs),
                       "copies": copies}, "channel_words": sorted(generic)}


# ------------------------------------------------------------------ mine (the command)
def _clamp(v, key):
    lo, hi = LIMITS[key]
    return max(lo, min(hi, int(v)))


def _adir(cid):
    return NF.D("analyses", cid)


def run_size(ref, videos, max_n):
    """videos actually read x comments each (a video link = 1 video) - the volume cap MAX_TOTAL is checked on this"""
    one = bool(NF._vid(ref or "")) and not NF.channel_base(ref or "")[0]
    return (1 if one else videos) * max_n


def mine(ref, videos=5, max_n=300, replies=0, latest=False, mode=None, fresh=False, cb=None, queue=False):
    videos, max_n, replies = _clamp(videos, "videos"), _clamp(max_n, "max"), _clamp(replies, "replies")
    if run_size(ref, videos, max_n) > MAX_TOTAL:         # ~1 request per 20 comments: 3,000 = ~160 requests, the most one run may send
        raise SystemExit(f"{videos} videos x {max_n} comments is too much for one run (max {MAX_TOTAL:,} comments, ~{MAX_TOTAL // 20 + 2 * videos} "
                         "YouTube requests) - read fewer videos or fewer comments")
    if not yt_ref_ok(ref):
        raise SystemExit("Paste a YouTube video / Short link, a channel link or an @handle (only youtube.com / youtu.be links are read)")
    t0, calls0, yt0 = time.time(), NF._CALLS[0], _YT_CALLS[0]
    with _RunLock():
        pk = pick(ref, videos, latest, mode, fresh)
        NF._log(f"[comments] {pk['kind']} {pk.get('name') or ''}: {len(pk['videos'])} video(s), up to {max_n} top comments each"
                + (f" (+{replies} replies)" if replies else "") + f" - list calls so far {NF._CALLS[0] - calls0}", cb)
        caches, cached = [], 0
        for i, v in enumerate(pk["videos"], 1):
            NF._log(f"  [{i}/{len(pk['videos'])}] {v['id']} {str(v.get('title') or '')[:70]}" + (f" (x{v['x']})" if v.get("x") else ""), cb)
            c, made = fetch_comments(v["id"], max_n, replies, fresh, cb)
            cached += 0 if made else 1
            NF._log(f"      {c.get('n', 0)} comments" + (f" of ~{c['est_comments']}" if c.get("est_comments") else "")
                    + (f", {made} calls, {c.get('seconds')} s" if made else " (cache)") + (f" - {c['error'][:90]}" if c.get("error") else ""), cb)
            caches.append(c)
    if not any(c.get("n") for c in caches):              # private / members-only / comments off / nothing yet: no empty set, no request
        why = "; ".join(dict.fromkeys(("comments are turned off" if c.get("comments_off") else (c.get("error") or "no comments yet"))[:140]
                                      for c in caches))
        one = len(caches) == 1
        raise SystemExit(f"nothing to read: {'this video returned no comments' if one else 'none of the ' + str(len(caches)) + ' videos returned any comments'} "
                         f"({why}) - {'it is private / members-only / age-gated or has comments turned off' if one else 'they are private, gated or have comments off'}"
                         ". Nothing was saved and no request was opened.")
    cid = pk["cid"] or next((c.get("cid") for c in caches if c.get("cid")), None) or "v_" + pk["videos"][0]["id"]
    name = pk.get("name") or next((c.get("channel") for c in caches if c.get("channel")), None) or cid
    if pk["kind"] == "video":                            # x from a channel list we already have (never an extra call)
        lc = NF._cached(os.path.join(NF.CACHE, "channels", cid + ".json"), NF.CH_TTL) or \
            NF._cached(os.path.join(NF.CACHE, "light", f"{cid}-videos.json"), NF.CH_TTL) or \
            NF._cached(os.path.join(NF.CACHE, "light", f"{cid}-shorts.json"), NF.CH_TTL)
        if lc:
            NF.metrics(lc)
            hit = next((v for v in (lc.get("videos") or []) + (lc.get("shorts") or []) if v.get("id") == pk["videos"][0]["id"]), None)
            if hit:
                pk["videos"][0]["x"] = hit.get("x")
        pk["mode"] = pk["mode"] or ("shorts" if caches[0].get("short") or (caches[0].get("dur") or 999) <= 180 else "long")
    body = prepass(pk["videos"], caches)
    secs = round(time.time() - t0, 1)
    data = {"cid": cid, "channel": name, "input": ref, "kind": pk["kind"], "mode": pk["mode"], "latest": latest,
            "params": {"videos": videos, "max": max_n, "replies": replies, "sort": "top"}, **body,
            "run": {"youtube_calls": NF._CALLS[0] - calls0, "comment_calls": _YT_CALLS[0] - yt0, "videos_from_cache": cached, "seconds": secs},
            "created": time.time(),
            # the comment ids c1.. belong to THIS set of reads: an answer is only shown with the same signature (load())
            "sig": hashlib.sha1("|".join(f"{c.get('id')}:{c.get('fetched')}:{c.get('n')}" for c in caches).encode()).hexdigest()[:12]}
    out = _adir(cid)
    NF._w(os.path.join(out, "comments.json"), data)
    p = build_prompt(cid)
    rid = NF._new_request("comments", cid, name, {"prompt": p, "handler": "studio.nichecomments"}) if queue else None
    tot = data["totals"]
    NF._log(f"[comments] {name}: {tot['comments']} comments from {tot['commenters']} people on {len(caches)} video(s), {tot['requests']} requests, "
            f"{len(body['draft_ideas'])} draft clusters | YouTube calls {data['run']['youtube_calls']} "
            f"(comments {data['run']['comment_calls']}, {cached} video(s) from cache) | {secs} s\n  data {os.path.join(out, 'comments.json')}\n  prompt {p}"
            + (f"\n  request {rid} - \"process my niche requests\"" if rid else
               f"\n  Claude: read the prompt, write the answer to {os.path.join(out, 'comments.answer.md')}, then: python -m studio.nichecomments save {cid} <answer.md>"), cb)
    for i, d in enumerate(body["draft_ideas"][:8], 1):
        NF._log(f"    draft {i}. {d['idea'][:70]} - {d['n_commenters']} commenter(s), {d['likes']} likes", cb)
    return {"cid": cid, "name": name, "rid": rid, "prompt": p, "data": os.path.join(out, "comments.json"), "totals": tot, "run": data["run"],
            "draft_ideas": body["draft_ideas"][:15]}


# ------------------------------------------------------------------ prompt + answer
RULES = """COMMENT MINER RULES (Wiz of YT study + our script PLAYBOOK: "read the comments of the outliers - viewers tell you the next video")
1. Count PEOPLE, not comments. Rank ideas by the number of DISTINCT commenters asking (a:xxxxxxxx = one person, a salted hash). Cite EVERY
   comment id (c12...) that asks for the same thing - the save step recounts the people from those ids and re-ranks; a typed count is ignored.
2. An idea is a real, checkable subject a NEW video can cover (a person, event, place, thing, weapon, era; "Part 2 of <video>"; "the same
   format on <subject>"). Merge different wordings of the same want ("do Rome", "what about the Romans?"). Never invent a want nobody wrote.
2b. signal = what the cited comments DO: "asked" = they ask for a new video / more / a part 2 ("please do X", "what about X?", "you forgot
   X"); "discussed" = they react to a segment ALREADY in the video ("the cat one is fair", "we need to bring this back") - a spin-off idea,
   not demand; "corrected" = they say a fact was wrong. Never call reactions "asked": the save step checks it against the REQUEST tags.
3. idea_title = title-ready, in the proven title style of the outliers below, never a commenter's sentence 1:1.
4. Privacy + copyright: paraphrase; a quote is at most 10 words copied EXACTLY from one of the idea's cited comments (the save step checks
   it: anything else is shown as a paraphrase, without quote marks), never a name, @handle or link.
5. Corrections = factual claims viewers say were wrong (they go to SOURCES TO CHECK) - report them, do not judge who is right.
6. Complaints matter for the format (AI voice, repeated pictures, clickbait, too long): name them plainly, with the people count. AI-tagged
   comments = viewers noticing AI (voice, images, video): say how many people and whether they mind.
7. Audience: from LIFE comments (ages, "my father served", grandkids, school) say who watches; 55+ audiences pay more (RPM) and want calm,
   long, factual videos; young audiences want speed. Say "unclear" when the comments do not show it.
8. The uploader's own comments (UPLOADER) are context, not demand. Ignore spam, bots, self-promotion, hate and jokes.
9. TAGS come from a Python regex pre-pass: hints only. A REQUEST tag can be a joke; an untagged comment can be a real request - read them all."""

ANSWER_LAYOUT = """Answer with ONE ```json block, exactly this shape (ideas ranked by distinct commenters, max 20; empty lists are fine):
```json
{"set": "%SET%", "ideas": [{"idea": "the subject viewers want, plain words", "idea_title": "a title-ready version",
            "comments": ["c12", "c40"], "quotes": ["<= 10 words copied exactly from a cited comment"], "why": "one line: why it would work",
            "format": "long|short", "kind": "subject|part2|format", "signal": "asked|discussed|corrected"}],
 "corrections": [{"claim": "what viewers say was wrong", "comments": ["c7"]}],
 "praise": [{"what": "what viewers love (keep it)", "comments": ["c3"]}],
 "complaints": [{"what": "what viewers dislike (fix it)", "comments": ["c9"]}],
 "audience": {"share_55_plus_hint": "unclear|low|some|high", "young_hint": "unclear|low|some|high", "notes": "who watches, from LIFE comments (TV / bedtime / family viewing too)"}}
```"""


def _prompt_lines(data):
    refs = data["refs"]
    keep, seen = [], set()

    def add(r, filler=False):
        if r not in seen and len(keep) < PROMPT_LINES:
            d = refs[r]
            if "COPY" in d["tags"] or len(re.findall(r"[^\W\d_]", d["t"])) < 3:     # bot copies, emoji-only / "first" say nothing
                return
            if filler and not d["tags"] and d["likes"] < 3 and len(d["t"].split()) < 6:  # "nice video" x 50 = no information
                return
            seen.add(r); keep.append(r)
    for t in ("REQUEST", "CORRECTION", "COMPLAINT", "LIFE", "AI", "QUESTION", "UPLOADER"):
        for r in sorted([r for r, d in refs.items() if t in d["tags"]], key=lambda r: -refs[r]["likes"]):
            add(r)
    for v in data["videos"]:
        for r in v["top40"]:
            add(r, True)
    for r in sorted(refs, key=lambda r: -refs[r]["likes"]):
        add(r, True)
    keep.sort(key=lambda r: (refs[r]["vn"], -refs[r]["likes"]))
    copies = sum(1 for d in refs.values() if "COPY" in d["tags"])
    capped = len(keep) >= PROMPT_LINES
    out = []
    for r in keep:
        d = refs[r]
        flags = ",".join(d["tags"] + (["PINNED"] if d.get("pinned") else []) + (["HEARTED"] if d.get("hearted") else []) + (["REPLY"] if d.get("reply") else []))
        out.append(f"{r} | v{d['vn']} | a:{d['a'] or '-'} | {d['likes']} likes | {flags or '-'} | {_scrub(d['t'], PROMPT_TEXT)}")
    return out, {"left": len(refs) - len(keep), "copies": copies, "capped": capped}


def build_prompt(cid):
    data = NF._j(os.path.join(_adir(cid), "comments.json"))
    if not data:
        raise SystemExit(f"no mined comments for {cid} - run: python -m studio.nichecomments mine <link>")
    lines, left = _prompt_lines(data)
    vt = [f"v{v['n']} | {v['title']} | {NF.fmt(v['views'])} views" + (f" | x{v['x']}" if v.get("x") else "")
          + (f" | {v['days']} days" if v.get("days") is not None else "") + (f" | {v['minutes']} min" if v.get("minutes") else "")
          + (" | Short" if v.get("short") else "") + f" | read {v['read']}" + (f" of ~{v['est_comments']}" if v.get("est_comments") else "")
          + (f" ({v['comments_per_1k_views']} per 1k views)" if v.get("comments_per_1k_views") else "")
          + (f" | most replayed at {', '.join(str(p['t']) + ' s' for p in v['replayed'])}" if v.get("replayed") else "")
          + (f" | the creator hearts {round(v['hearted_share'] * 100)} % of comments (engagement tactic: hearts carry no signal here)" if v.get("hearts_everything") else "")
          + (f" | {v['error']}" if v.get("error") else "") for v in data["videos"]]
    b = data["buckets"]
    bt = ", ".join(f"{k} {b[k]['n']} comments / {b[k]['commenters']} people" for k in b)
    drafts = [f"- {d['idea']} | {d['n_commenters']} people | {d['likes']} likes | {', '.join(d['comments'][:12])}" for d in data["draft_ideas"][:25]]
    txt = (f"TASK: mine the comments of the channel in the data below ({'its newest uploads' if data.get('latest') else 'its top outlier videos' if data['kind'] == 'channel' else 'one video'}"
           f", {data['mode'] or 'long'}-form): what do viewers ASK for next, what do they correct, love and dislike, and who are they?\n\n{RULES}\n\n"
           f"PRE-PASS (regex, hints): {data['totals']['comments']} comments from {data['totals']['commenters']} people. {bt}. "
           f"Audience cues: 55+ {data['audience']['age_55_plus_mentions']} mentions ({data['audience']['share_55_plus_hint']}), "
           f"young {data['audience']['young_mentions']} ({data['audience']['young_hint']}), TV / bedtime / family viewing "
           f"{data['audience'].get('tv_mentions', 0)} (people rarely state an age: few mentions = unclear, never 'none'). Comment languages (rough share; unknown = too short to tell): "
           f"{', '.join(f'{k} {v}' for k, v in (data['audience'].get('languages') or {}).items()) or '-'}.\n\n"
           "DRAFT REQUEST CLUSTERS (Python, rough - re-cluster them yourself, split wrong merges, add requests it missed) - in the data "
           "below, after the CHANNEL, its VIDEOS (x = views / the channel's median) and its VOCABULARY (words in most of its titles: "
           "not a subject on its own):\n"
           # the channel, its titles and the commenters' words (the clusters are made from them) between ONE BEGIN / END UNTRUSTED DATA
           # pair (studio/untrusted.py; since the C-02 review of 2026-11-23 the channel's name and its titles too)
           + UD.wrap(f"CHANNEL: {data['channel']}\nVIDEOS:\n" + "\n".join(vt) + "\n"
                     f"VOCABULARY: {', '.join(data.get('channel_words') or []) or '-'}\n\n"
                     "DRAFT REQUEST CLUSTERS:\n" + ("\n".join(drafts) or "- none found") + "\n\n"
                     f"COMMENTS ({len(lines)} shown" + (f", {left['left']} left out: {left['copies']} word-for-word bot copies of other comments, the rest emoji-only, "
                                                         "a few words with no likes" + (f" or past the {PROMPT_LINES}-line cap (lowest likes first)" if left["capped"] else "")
                                                         if left["left"] else "") + "; id | video | author hash | likes | tags | text):\n"
                     + "\n".join(lines))
           + "\n\n" + ANSWER_LAYOUT.replace("%SET%", data.get("sig") or "") + "\n")
    p = os.path.join(_adir(cid), "comments.prompt.md")
    open(p, "w", encoding="utf-8").write(txt)
    return p


def _cid_of(rid_or_cid):
    r = NF._j(NF.D("requests", os.path.basename(rid_or_cid) + ".json"))
    if r and r.get("kind") == "comments":
        return r["cid"], r
    return os.path.basename(rid_or_cid), None


def prompt_for(rid_or_cid):
    cid, _ = _cid_of(rid_or_cid)
    p = os.path.join(_adir(cid), "comments.prompt.md")
    return p if os.path.exists(p) else build_prompt(cid)


def _refs_norm(xs, refs):
    out = []
    for x in xs or []:
        m = re.search(r"(\d+)", str(x))
        if m and f"c{int(m.group(1))}" in refs and f"c{int(m.group(1))}" not in out:
            out.append(f"c{int(m.group(1))}")
    return out


def _count(xs, refs):
    """people (distinct author hashes; a comment without a hash counts as its own person), likes, videos - uploader comments never count"""
    xs = [r for r in xs if not {"UPLOADER", "COPY"} & set(refs[r]["tags"])]
    return len({refs[r]["a"] or r for r in xs}), sum(refs[r]["likes"] for r in xs), sorted({refs[r]["v"] for r in xs}), xs


def save(rid_or_cid, answer_path):
    cid, r = _cid_of(rid_or_cid)
    data = NF._j(os.path.join(_adir(cid), "comments.json"))
    if not data:
        raise SystemExit(f"no mined comments for {cid}")
    text = open(answer_path, encoding="utf-8").read()
    mm = re.search(r"```json\s*(\{.*\})\s*```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
    try:
        ans = json.loads(mm.group(1)) if mm else {}
    except json.JSONDecodeError as e:
        raise SystemExit(f"the answer's json does not parse: {e}")
    if not isinstance(ans.get("ideas"), list):
        raise SystemExit("no ideas in the answer (one ```json block with {\"ideas\": [...], ...} - layout in the prompt)")
    if ans.get("set") and data.get("sig") and ans["set"] != data["sig"]:
        raise SystemExit(f"this answer is about another set of comments (set {ans['set']}, the mined set is now {data['sig']}): "
                         f"write it again from the new prompt (python -m studio.nichecomments prompt {cid})")
    refs = data["refs"]
    vt = {v["id"]: v["title"] for v in data["videos"]}
    people = (data.get("totals") or {}).get("commenters") or 0
    # "fit to the niche" (a tie-break only): the idea shares a word with the mined videos' titles / the channel's vocabulary
    vwords = {_stem(w) for v in data["videos"] for w in re.findall(r"[a-z0-9']+", (v.get("title") or "").lower()) if len(w) >= 3} - STOPX
    vwords |= set(data.get("channel_words") or [])
    ideas, unsupported = [], []
    for it in ans["ideas"]:
        if not isinstance(it, dict) or not (it.get("idea") or it.get("idea_title")):
            continue
        n, likes, vids, xs = _count(_refs_norm(it.get("comments"), refs), refs)
        kind = it.get("kind") if it.get("kind") in ("subject", "part2", "format") else "subject"
        keys = {k for k in _keys(f"{it.get('idea') or ''} {it.get('idea_title') or ''}", set())
                if k not in NF.SAT_STOP and k not in NF.HYPE and k.strip("'") not in NF.SAT_STOP}   # subject words, not "you" / "let"
        texts = [refs[x]["t"] for x in xs]
        quotes, para = [], []
        for q in (it.get("quotes") or [])[:3]:
            if isinstance(q, str) and q.strip():          # a quote is shown as viewers' words only when it IS in a cited comment
                if not _verbatim(q, texts):
                    para.append(_words(q, 14)); continue
                qq = _words(q, 10, keys)
                if keys and not _has_keys(qq, keys):      # "it would be cool if you made a video about ..." drops the subject:
                    src = next((t for t in texts if _verbatim(q, [t]) and _has_keys(t, keys)), None) or \
                        next((t for t in texts if _has_keys(t, keys)), None)
                    qq = _words(src, 10, keys) if src else qq   # the window of a cited comment around the subject words
                if qq not in quotes:
                    quotes.append(qq)
        req = round(sum(1 for x in xs if "REQUEST" in refs[x]["tags"]) / len(xs), 2) if xs else 0.0
        sig = it.get("signal") if it.get("signal") in ("asked", "discussed", "corrected") else ("asked" if req >= 0.1 or kind == "part2" else "discussed")
        down = sig == "asked" and len(xs) >= 3 and req < 0.1       # 17 people reacting to a segment (none asking) are no request
        row = {"idea": _scrub(it.get("idea"), 160), "idea_title": _scrub(it.get("idea_title") or it.get("idea"), 120), "n_commenters": n,
               "likes": likes, "quotes": quotes, "paraphrases": para,
               "videos": [{"id": v, "title": vt.get(v)} for v in vids], "why": _scrub(it.get("why"), 240),
               "format": it.get("format") if it.get("format") in ("long", "short") else ("short" if data.get("mode") == "shorts" else "long"),
               "kind": kind, "signal": "discussed" if down else sig, "signal_claude": sig if down else None, "request_share": req,
               "per_100": round(100 * n / people, 1) if people else None, "fit": bool(keys & vwords), "comments": xs}
        (ideas if n else unsupported).append(row)
    order = {"asked": 0, "discussed": 1, "corrected": 2}
    ideas.sort(key=lambda x: (-x["n_commenters"], order.get(x["signal"], 1), not x["fit"], -x["likes"]))
    for i, x in enumerate(ideas, 1):
        x["rank"] = i

    def group(key, field):
        out = []
        for it in ans.get(key) or []:
            if isinstance(it, dict) and it.get(field):
                n, likes, vids, xs = _count(_refs_norm(it.get("comments"), refs), refs)
                out.append({field: _scrub(it[field], 240), "n_commenters": n, "likes": likes, "videos": vids, "comments": xs})
        return sorted(out, key=lambda x: (-x["n_commenters"], -x["likes"]))
    aud = ans.get("audience") if isinstance(ans.get("audience"), dict) else {}
    # "none" / "low" are never drawn from silence: with < 3 mentions (or < 2 % of commenters) the pre-pass says unclear and that stays
    hint = lambda v, d: _hint(d) if v in (None, "", "none") or (v == "low" and _hint(d) == "unclear") else v
    top_n = ideas[0]["n_commenters"] if ideas else 0
    res = {"cid": cid, "channel": data["channel"], "ideas": ideas, "corrections": group("corrections", "claim"), "praise": group("praise", "what"),
           "complaints": group("complaints", "what"),
           "audience": {"share_55_plus_hint": hint(aud.get("share_55_plus_hint"), data["audience"]["share_55_plus_hint"]),
                        "young_hint": hint(aud.get("young_hint"), data["audience"]["young_hint"]), "notes": _scrub(aud.get("notes"), 800),
                        "age_55_plus_mentions": data["audience"]["age_55_plus_mentions"], "young_mentions": data["audience"]["young_mentions"],
                        "tv_mentions": data["audience"].get("tv_mentions")},
           "thin": top_n < THIN, "commenters": people,
           "unsupported": unsupported, "mined": data["created"], "sig": data.get("sig"), "saved": time.time()}
    NF._w(os.path.join(_adir(cid), "comments_answer.json"), res)
    if data.get("sig"):                                  # kept per comment set: re-mining the same videos from cache brings it back
        NF._w(os.path.join(_adir(cid), "comments_answers", data["sig"] + ".json"), res)
    msg = (f"{len(ideas)} ideas saved (ranked by distinct commenters)" + (f", {len(unsupported)} without a valid comment id left out" if unsupported else "")
           + (f", {sum(1 for x in ideas if x['signal_claude'])} 'asked' read as 'discussed' (no REQUEST among their comments)"
              if any(x["signal_claude"] for x in ideas) else "")
           + (f" - THIN: the top idea has {top_n} {'person' if top_n == 1 else 'people'} (hints only, not a ranking)" if top_n < THIN else ""))
    if r:
        NF.set_status(r["id"], "done", msg)
    print(msg, "->", os.path.join(_adir(cid), "comments_answer.json"))
    show(cid)
    return res


def auto(rid_or_cid):
    """the prompt with headless Claude Sonnet (needs a logged-in `claude`), like nichefinder auto - through studio.headless (the same
    binary auto_ok() checked, npm's claude.cmd too; a temp folder; a timeout stops its whole process tree)"""
    cid, r = _cid_of(rid_or_cid)
    if r:
        NF.set_status(r["id"], "running", "Claude is reading the comments")
    try:
        from studio import headless                      # raises with claude's own words when it fails / says nothing
        prompt = open(prompt_for(cid), encoding="utf-8").read()
        out = headless.run(prompt, tools="", timeout=900, system="You are a sharp, honest YouTube audience analyst. Follow the task layout exactly.")
        ans = os.path.join(_adir(cid), "comments.answer.md"); open(ans, "w", encoding="utf-8").write(out)
        return save(r["id"] if r else cid, ans)
    except BaseException as e:                           # a refused answer (SystemExit) too: marked error, never left "running"
        if r:
            NF.set_status(r["id"], "error", (str(e) or e.__class__.__name__)[:300])
        raise


# ------------------------------------------------------------------ read side (page / hand-offs)
def load(cid):
    d = _adir(os.path.basename(cid))
    data = NF._j(os.path.join(d, "comments.json"))
    if not data:
        return None
    data = {k: v for k, v in data.items() if k != "refs"}
    last = NF._j(os.path.join(d, "comments_answer.json"))
    sig = data.get("sig")
    ans = (NF._j(os.path.join(d, "comments_answers", sig + ".json")) if sig else None) or (last if last and last.get("sig") == sig else None)
    return {"data": data, "answer": ans,                 # an answer about another set of comments is never shown as this one's
            "older_answer": {"saved": last.get("saved"), "videos": sorted({v["id"] for i in last.get("ideas", []) for v in i.get("videos", [])})}
            if last and not ans else None}


def ranked(cid):
    """Claude's ranked ideas when saved, else the Python draft (marked draft)"""
    x = load(cid) or {}
    if x.get("answer"):
        return x["answer"]["ideas"], False
    return (x.get("data") or {}).get("draft_ideas") or [], True


def top_requests(cid, n=10):
    ideas, draft = ranked(cid)
    if draft:                                            # the draft's one-person sentence pieces are no wants
        ideas = [i for i in ideas if i["n_commenters"] >= 2 or i.get("kind") in ("part2", "more")]
    return [{"idea": i["idea"], "idea_title": i.get("idea_title") or i["idea"], "commenters": i["n_commenters"], "draft": draft,
             "signal": i.get("signal")} for i in ideas[:n]]


def corrections(cid):
    a = (load(cid) or {}).get("answer") or {}
    return [{"claim": c["claim"], "commenters": c["n_commenters"]} for c in a.get("corrections") or []]


def audience_block(cid, n=8):
    x = load(cid)
    if not x:
        return ""
    a, d = x.get("answer"), x["data"]
    lines = [f"AUDIENCE SAYS ({d['totals']['commenters']} commenters on {len(d['videos'])} of {d['channel']}'s videos; paraphrased, never raw comments"
             + ("; Python draft, rough" if not a else "") + "):"]
    ideas = (a or {}).get("ideas") or [i for i in d.get("draft_ideas") or [] if i["n_commenters"] >= 2 or i.get("kind") in ("part2", "more")]
    lab = lambda i: {"discussed": "discussed (a segment viewers reacted to - a spin-off idea)", "corrected": "corrected"}.get(i.get("signal"), "asks for")
    lines += [f"- {lab(i)}: {i.get('idea_title') or i['idea']} ({i['n_commenters']} {'person' if i['n_commenters'] == 1 else 'people'})" for i in ideas[:n]]
    for key, field, lb in (("corrections", "claim", "says was wrong (check it)"), ("praise", "what", "loves"), ("complaints", "what", "dislikes")):
        lines += [f"- {lb}: {c[field]} ({c['n_commenters']} people)" for c in ((a or {}).get(key) or [])[:4]]
    au = (a or {}).get("audience") or d["audience"]
    lines.append(f"- audience: 55+ {_hint(au.get('share_55_plus_hint'))}, young {_hint(au.get('young_hint'))}" +
                 (f", TV / bedtime / family viewing mentioned {au['tv_mentions']}x" if au.get("tv_mentions") else "") + (f" - {au['notes']}" if au.get("notes") else ""))
    return "\n".join(lines)


def show(cid):
    x = load(cid)
    if not x:
        raise SystemExit(f"no mined comments for {cid}")
    ideas, draft = ranked(cid)
    d = x["data"]
    people = d["totals"]["commenters"] or 0
    print(f"{d['channel']} - {d['totals']['comments']} comments / {people} people on {len(d['videos'])} video(s)"
          + (" - DRAFT (Python only; Claude's answer not saved yet)" if draft else " - Claude's answer"))
    if draft:
        shown = [i for i in ideas if i["n_commenters"] >= 2 or i.get("kind") in ("part2", "more")]
        if len(shown) < len(ideas):
            print(f"  ({len(ideas) - len(shown)} one-person request(s) not listed - Claude groups them)")
        ideas = shown
    top = ideas[0]["n_commenters"] if ideas else 0
    if ideas and top < THIN:
        print(f"  THIN DATA: the top idea has {top} {'person' if top == 1 else 'people'} - too few people asking to rank; read these as hints only")
    for i, it in enumerate(ideas[:20], 1):
        vids = ", ".join((v["id"] if isinstance(v, dict) else v) for v in it.get("videos") or [])
        sg = it.get("signal")
        p100 = f", {100 * it['n_commenters'] / people:.1f} per 100 commenters" if people else ""
        print(f"{i:2d}. {it.get('idea_title') or it['idea']}  [{it['n_commenters']} people{p100}, {it.get('likes', 0)} likes"
              + (f", {sg}" if sg else "") + f"; {vids}]")
        for q in it.get("quotes") or []:
            print(f"      \"{q}\"")
        for q in it.get("paraphrases") or []:
            print(f"      (paraphrase) {q}")
    a = x.get("answer") or {}
    for key, field in (("corrections", "claim"), ("complaints", "what"), ("praise", "what")):
        if a.get(key):
            print(key.upper() + ": " + "; ".join(f"{c[field]} ({c['n_commenters']})" for c in a[key][:5]))
    if a.get("audience"):
        print("AUDIENCE:", a["audience"])


MINED_FILES = ("comments.json", "comments.prompt.md", "comments_answer.json", "comments.answer.md")


def _mined(cid):
    d = _adir(cid)
    arch = os.path.join(d, "comments_answers")
    return [os.path.join(d, f) for f in MINED_FILES] + ([os.path.join(arch, f) for f in os.listdir(arch)] if os.path.isdir(arch) else [])


def _comment_requests(cid=None):
    """the comment requests' files (requests/<rid>.json + .answer.md: an answer holds quotes) of one channel, or of every channel"""
    out = []
    for r in NF.requests():
        if r.get("kind") == "comments" and (cid is None or r.get("cid") == cid) and r.get("status") != "running":
            out += [NF.D("requests", r["id"] + ext) for ext in (".json", ".answer.md")]
    return out


def _rebuild(cid, without=None):
    """a channel's mined set pre-passed again from its cached reads (0 YouTube calls) - without one video (forget), or with the current
    pre-pass rules (reprepass). Same reads = same set id: Claude's answer stays; a set without a video drops its old answers (their comment
    ids belong to the old set). -> True when a set remains"""
    d = NF._j(os.path.join(_adir(cid), "comments.json")) or {}
    keep = [v for v in d.get("videos") or [] if v.get("id") != without]
    pairs = [(v, NF._j(_cache_path(v["id"]))) for v in keep]
    pairs = [(v, c) for v, c in pairs if c and c.get("n")]
    caches = [c for _, c in pairs]
    sig = hashlib.sha1("|".join(f"{c.get('id')}:{c.get('fetched')}:{c.get('n')}" for c in caches).encode()).hexdigest()[:12] if caches else None
    if without or sig != d.get("sig"):
        for p in _mined(cid):
            if os.path.exists(p):
                os.remove(p)
    if not pairs:
        return False
    picked = [{k: v.get(k) for k in ("id", "title", "views", "x", "days", "short")} for v, _ in pairs]
    body = prepass(picked, caches)
    data = dict({k: d.get(k) for k in ("cid", "channel", "input", "kind", "mode", "latest", "params")}, **body, run=d.get("run"),
                created=d.get("created") if sig == d.get("sig") else time.time(), sig=sig,
                rebuilt_without=sorted(set((d.get("rebuilt_without") or []) + ([without] if without else []))))
    NF._w(os.path.join(_adir(cid), "comments.json"), data)
    build_prompt(cid)
    return True


def _rebuild_without(cid, vid):
    return _rebuild(cid, vid)


def reprepass(what):
    """apply the current pre-pass rules (tags, drafts, audience hints) to mined sets from their cached reads - no YouTube call"""
    ana = NF.D("analyses")
    cids = [c for c in (os.listdir(ana) if os.path.isdir(ana) else []) if os.path.exists(os.path.join(ana, c, "comments.json"))] \
        if what == "all" else [os.path.basename(what)]
    for c in cids:
        print(f"{c}: " + ("pre-passed again (0 YouTube calls)" if _rebuild(c) else "no cached reads left - mine it again"))


def forget(what):
    """privacy: delete cached comments + every mined file that holds their text.
    a video id -> its cache, and every channel's mined set that holds it is rebuilt without it (or deleted when nothing is left);
    a channel id -> its mined files + its comment requests + EVERY cached read of that channel's videos (also videos mined earlier);
    'all' -> everything"""
    n, rebuilt = 0, []
    ana = NF.D("analyses")
    cids = [c for c in (os.listdir(ana) if os.path.isdir(ana) else []) if os.path.exists(os.path.join(ana, c, "comments.json"))]
    if what == "all":
        targets = [os.path.join(CDIR, f) for f in os.listdir(CDIR) if f.endswith(".json")] if os.path.isdir(CDIR) else []
        targets += [p for c in (os.listdir(ana) if os.path.isdir(ana) else []) for p in _mined(c)] + _comment_requests()
    elif re.fullmatch(r"[A-Za-z0-9_-]{11}", what):
        targets = [_cache_path(what)]
        for c in cids:
            d = NF._j(os.path.join(ana, c, "comments.json")) or {}
            if any(v.get("id") == what for v in d.get("videos") or []):
                if os.path.exists(_cache_path(what)):
                    os.remove(_cache_path(what)); n += 1
                if _rebuild_without(c, what):
                    rebuilt.append(c)
                else:
                    targets += _comment_requests(c)
    else:
        what = os.path.basename(what)
        data = NF._j(os.path.join(_adir(what), "comments.json")) or {}
        targets = _mined(what) + [_cache_path(v["id"]) for v in data.get("videos") or []] + _comment_requests(what)
        if os.path.isdir(CDIR):                          # reads of this channel mined in an EARLIER set (no longer in comments.json)
            for f in os.listdir(CDIR):
                if f.endswith(".json") and not f.startswith("_"):
                    c = NF._j(os.path.join(CDIR, f)) or {}
                    if c.get("cid") == what:
                        targets.append(os.path.join(CDIR, f))
    for p in dict.fromkeys(targets):
        if os.path.exists(p):
            os.remove(p); n += 1
    print(f"deleted {n} file(s)" + (f"; rebuilt the mined set of {', '.join(rebuilt)} without that video (0 YouTube calls)" if rebuilt else ""))
    return n


# ------------------------------------------------------------------ CLI
def main(argv):
    a = list(argv)
    if not a:
        sys.exit(__doc__)
    cmd = a.pop(0)
    fresh = "--fresh" in a; latest = "--latest" in a; queue = "--queue" in a
    mode = "shorts" if "--shorts" in a else ("long" if "--long" in a else None)
    a = [x for x in a if x not in ("--fresh", "--latest", "--queue", "--shorts", "--long")]
    if cmd == "mine":
        kw = dict(videos=NF._arg(a, "--videos", 5, int), max_n=NF._arg(a, "--max", 300, int), replies=NF._arg(a, "--replies", 0, int))
        if not a:
            sys.exit("usage: python -m studio.nichecomments mine <video | channel | @handle> [--videos 5] [--max 300] [--latest] [--fresh]")
        mine(" ".join(a), latest=latest, mode=mode, fresh=fresh, queue=queue, **kw)
    elif cmd == "save":
        save(a[0], a[1])
    elif cmd == "show":
        show(_cid_of(a[0])[0])
    elif cmd == "prompt":
        print(build_prompt(_cid_of(a[0])[0]))
    elif cmd == "auto":
        auto(a[0])
    elif cmd == "forget":
        forget(a[0])
    elif cmd == "clear":
        clear_lock()
    elif cmd == "reprepass":
        reprepass(a[0] if a else "all")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    try:
        main(sys.argv[1:])
    except NF.YtBlocked as e:
        sys.exit(str(e))
