# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CHANNEL ANALYZER (V5, 2026-11-15) - step 1 of every Video Reaper tab request, then the reap is built FROM it.

Rona: "add a channel analyzer before reaping the content style, so the tool first analyses the channel - how the edits are made, the
script, the format, the pacing, everything - and once it is done, the second button unlocks which allows him to reap the content ...
the workflow just needs to be easy for people to use and not dispersed." The Video Reaper tab is ONE path:
  1. Analyze the channel (a channel link / @handle / one of its videos + how many of its best videos, or an uploaded video) - this
     module runs the commands that exist, in order, in its OWN process on this PC (the page starts it; the card shows each step and
     the minutes left; "you can close this page"): pick -> own (the video sent, whole, once) -> fetch (its windows CUT from that
     file, the others as byte ranges) -> their scripts (captions, under the YouTube lock) -> analyze -> study -> the Channel report
     (research/REPORT.json + REPORT.md) -> ANALYZED; then, never holding the unlock back, their sound (studio.soundreap on the
     opening windows) and their script format (the Script Reaper's catalogue: one Sonnet writer, held off the formats list).
  2. The Channel report on the page, in plain words, numbers and contact sheets.
  3. Reap this style (step 2, `python -m app.reaper start` refuses until the report exists - ANALYZE FIRST) + Save their script format.
No analysis of its own: every number comes from reapchannel pick / fetch / analyze, app.reaper own / study, studio.soundreap and the
Script Reaper, each skipped when its result is on disk ("already here / already analysed / already studied") - nothing is downloaded
or analysed twice. A request WITHOUT request.json "analysis" (the train cards, gta6.html, from-style NICHE MATCH, the Niche Finder,
doc3dclone, requests made before V5) keeps today's flow byte for byte.

  python -m app.reaper analyze <link | @handle | id> [--n 3] [--kind long|short] [--name "..."] [--niche "..."] [--here]
                               [--only format|report] [--again]
        a link makes the request (or reuses the open one made for that link - never a 2nd download of the same channel) and starts
        step 1 on its own (--here: in this console); an analysed id prints its report (--again: re-pick, re-rank, re-analyse);
        --only format: their script format again (after a failure). Exit 0 started / done, 1 stopped, 2 refused.
  python -m app.reaper report <id> [--wait]   where it is (step k of n, minutes left), why it stopped (+ the last log lines), or the
        report's CHAT lines + research/REPORT.md + the page link; --wait follows it up to ~8 min (exit 0 analysed / 1 stopped /
        3 still running)
  python -m app.reaper save-format <id>       their script format into the member's Script Reaper formats

States (request.json "analysis" {"v", "state": new|analyzing|stopped|analyzed, "plan", "done", "step", "pct", "eta_min", "error",
"error_code", "error_step", "pid", "run", "picked_for", "timing", ...}; request.json "status" stays in today's set: waiting, or
downloading for a non-YouTube link) - state_of() derives the page's: new / analyzing / stopped / analyzed / reaping (status
running) / done (ready) / error (a step-2 `app.reaper error`); a failed download (status error before the report) is a STOP of
step 1, never a step-2 error. After the report the analyzer never writes request.json again (step 2 writes it from that moment):
their sound, their script format and the process preparing them live in research/analyzer.json ({"pid", "run", "sound",
"script": {"rid"} | {"state"}, "finished"}); a runner that died there is finished by the studio's next start (resume_dead).
One Channel Analyzer runs on this PC at a time (user_styles/.analyzer.lock, first come first served: "Waiting for the other
analysis on this PC"); one run per request (its .fetch.lock, re-entrant); one START per request at a time (.analyzer.start, the
page's server and the console alike: a 2nd click never spawns a 2nd runner). The runner is told it is the one start() spawned by
a run token (RONA_ANALYZER_RUN = analysis.run) - on Windows the pid start() sees is the .venv launcher's, not the runner's.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, json, os, random, re, shutil, statistics, subprocess, sys, threading, time, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import user_styles as U  # noqa: E402
from studio.fslock import excl_open  # noqa: E402

V = 1
PAGE = "http://localhost:8765/#reap:{id}"
PID_STALE_H = 6                 # a runner pid older than this is a reused pid (the request's .fetch.lock rule)
QUEUE_POLL_S = 10               # s between two looks at the PC-wide analyzer lock while another analysis runs
WAIT_S = 480                    # report --wait: the most it follows a run (under the 10-min tool limit)
SCRIPTS_MAX = 4                 # their scripts: the seed + 3 (the format writer reads ~1,400 words of the others - critic of V5)
MIN_WORDS = 30                  # a transcript under this is no script (music, a caption-less video)
RESUMES_MAX = 2                 # the studio's start restarts a runner that died (a PC restart) at most this often
SOUND_PICKS = 2                 # studio.soundreap on the opening window of the top 2 videos
SOUND_S = {"cuda": 0.3, "cpu": 1.2}   # s per second of audio: Demucs two-stem + HPSS + the library match (a CPU ~1-2x realtime)
EST_STUDY_S = 0.42              # s per second of footage studied shot by shot (studio.doc3d.study: a 10 fps decode + 3 frames a shot) -
                                # measured 2026-11-15: 0.40 s a second on a 60-s 1280x720 window while 3 selftests loaded the PC;
                                # 2026-11-16 (the live test): 190.7 s for 6 windows of 75 s = 0.42
EST_STEP = {"pick": 30, "scripts": 20, "report": 5}      # s: a pick (the Niche Finder cache, 3 days); per uncached transcript; the report
EST_OWN_MB_S = 0.2              # MB a second of the video sent, downloaded whole at <= 1080p (app.reaper own) when its rate is unknown -
                                # a 1080p60 one measured 0.39 (the live test: 227 MB for 9:43); its fps known: x fps / 30
EST_OWN_S_PER_MB = 1.5          # s a MB of that whole download (+ 25 s): the live test 355.7 s for 227 MB (byte ranges go faster)
YT_STEPS = ("pick", "own", "fetch", "scripts")           # the YouTube phase (ytlock.downloading: the Autopilot tracker waits)
CHANNEL_PLAN = ["pick", "own", "fetch", "scripts", "analyze", "study", "report"]
UPLOAD_PLAN = ["study", "report"]
LINK_PLAN = ["download", "study", "report"]
STEP_WORDS = {"queue": "waiting for the other analysis on this PC", "download": "downloading the video", "pick": "picking their best videos",
              "own": "downloading the video you sent (whole)", "fetch": "downloading short parts of their videos",
              "scripts": "reading their scripts", "analyze": "finding their graphics, cuts and colours", "study": "studying every shot",
              "report": "writing your report"}
NEEDS = {"logo": ("logo card",), "map": ("map", "route map", "globe"), "photos": ("portrait card", "framed photos", "photo collage"),
         "screens": ("screenshot",)}
ERR_RX = [("blocked", r"not a bot|confirm you.{0,3}re not a robot|HTTP Error 429|Too Many Requests|unusual traffic|rate[- ]?limited|"
                      r"YouTube is blocking|blocking (this PC|your download proxy|download proxy lane)|captcha"),
          ("disk", r"GB free|free disk|disk space|free some space"),
          ("private", r"members[- ]only|private video|video is private|age[- ]restricted|confirm your age"),
          ("not_found", r"Could not find that channel|not a YouTube|does not exist|deleted, private or a mistyped|no Video Reaper request"),
          ("no_videos", r"no usable|no public uploads|nothing fetched|nothing could be fetched|only posts Shorts|posts no Shorts|"
                        r"run again with --kind")]
RETRY_NOT = ("not_found", "no_videos")   # analyzing again never helps: another channel, or an upload
RUN_ENV = "RONA_ANALYZER_RUN"             # the run token start() hands its runner (analysis.run / analyzer.json "run")
START_WAIT_S = 10                        # s a 2nd start waits for the 1st one's spawn (then: its card, never a 2nd runner)
_START_LOCK = threading.Lock()           # the page server's threads: one start at a time (the .analyzer.start file: every process)


class CAError(Exception):
    """a request the Channel Analyzer will not start now: code = unknown | not_reap | finished | blocked | disk | busy | running |
    cannot_help (a stop analyzing again cannot fix) | not_done (the format before the report) | starting (another start of it is
    on its way) | failed (the runner could not be launched)"""
    def __init__(self, code, msg=""):
        super().__init__(msg or code)
        self.code = code


class _Stop(Exception):
    """a step that ends the run with a plain reason (code = ERR_RX's)"""
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


# ------------------------------------------------------------------ small helpers
def _j(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                        # noqa: BLE001
        return default


def _w(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, default=str)
    os.replace(tmp, p)


def _home(sid, *p):
    return os.path.join(U.DIR, sid, *p)


def _read(sid):
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,60}", str(sid or "")) or not os.path.isfile(_home(sid, "request.json")):
        return None
    try:
        return U.read(sid)
    except Exception:                                        # noqa: BLE001
        return None


def _an(r):
    a = (r or {}).get("analysis")
    return a if isinstance(a, dict) else None


def _upd(sid, detail=None, **kv):
    """request.json "analysis".update(kv) (+ the card's detail) - read first: the runner, RC._progress and the page server write it"""
    r = U.read(sid)
    a = dict(_an(r) or {"v": V})
    a.update(kv)
    r["analysis"] = a
    if detail is not None:
        r["detail"] = detail
    U.write(r)
    return r


@contextlib.contextmanager
def _flock(path, wait=3.0):
    """a short O_EXCL lock file around a read-modify-write of a small JSON file (this process's threads and the others); one
    older than 10 s was left by a dead writer and is broken; after `wait` s the write goes on anyway (the file is replaced whole)"""
    lk = path + ".lock"
    os.makedirs(os.path.dirname(lk), exist_ok=True)
    got, t0 = False, time.time()
    while time.time() - t0 < wait:
        try:
            os.close(excl_open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            got = True
            break
        except FileExistsError:
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(lk) > 10:
                    os.remove(lk)
                    continue
            time.sleep(0.02)
        except OSError:
            break
    try:
        yield
    finally:
        if got:
            with contextlib.suppress(OSError):
                os.remove(lk)


def _post_path(sid):
    return _home(sid, "research", "analyzer.json")


def _post(sid):
    """research/analyzer.json: what the analyzer prepares AFTER the report (their sound, their script format, the process doing it)
    - its own file: step 2 rewrites request.json from the moment the report unlocks it (critic of V5: a read-modify-write of
    request.json here could put back a status step 2 just wrote, or step 2's lose this)"""
    d = _j(_post_path(sid))
    return d if isinstance(d, dict) else {}


def _post_upd(sid, **kv):
    p = _post_path(sid)
    with _flock(p):
        d = _post(sid)
        d.update(kv)
        _w(p, d)
    return d


def _alive(pid, started=None):
    if not pid:
        return False
    if started and time.time() - float(started) > PID_STALE_H * 3600:
        return False
    try:
        from studio.joblock import _alive as a
        return bool(a(int(pid)))
    except Exception:                                        # noqa: BLE001
        return False


def _token():
    return uuid.uuid4().hex[:16]


def _me(pid):
    """this process - or, on Windows, the .venv launcher that started it (the pid start() saw: its only child is this Python)"""
    try:
        return int(pid or 0) in (os.getpid(), os.getppid())
    except (TypeError, ValueError):
        return False


def _mine(d):
    """the runner start() spawned for this state ("run" = the token it passed in RONA_ANALYZER_RUN), or a state this process wrote"""
    return bool(d) and ((bool(d.get("run")) and d.get("run") == os.environ.get(RUN_ENV)) or _me(d.get("pid")))


def _post_alive(post):
    """the process preparing their sound / script format after the report is still running"""
    return bool(post.get("pid")) and not post.get("finished") and _alive(post.get("pid"), post.get("started"))


def _sound_cut(post):
    """a sound pass whose process is gone, before a format-only runner takes research/analyzer.json over: {"sound": interrupted}
    (else that runner's pid would make the card say "measuring" while nothing measures)"""
    s = post.get("sound") or {}
    return {"sound": {"state": "off", "why": "interrupted"}} if s.get("state") in ("todo", "running") and not _post_alive(post) else {}


def _lock_info(sid):
    """the request's .fetch.lock while a live process holds it (pick / fetch / analyze / this runner), else None"""
    from studio import reapchannel as RC
    lk = RC._j(RC._lock_path(sid))
    return lk if lk and RC._lock_alive(lk) else None


def _mins(s):
    return max(1, int(round((s or 0) / 60.0)))


def _pc(x):
    return f"{int(round((x or 0) * 100))} %"


def _ytid_ok(v):
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", str(v or "")))


def _is_yt(url):
    try:
        from studio import linkdl
        return linkdl.is_youtube(url if "://" in str(url) else "https://" + str(url))
    except Exception:                                        # noqa: BLE001
        return False


# ------------------------------------------------------------------ state
def state_of(r):
    """the page's state of a Channel Analyzer request (None = no "analysis": today's flow) - pure, plus one pid / lock check"""
    a = _an(r)
    if a is None:
        return None
    st, s = r.get("status"), a.get("state")
    if st == "ready":
        return "done"
    if s == "analyzing" and (_alive(a.get("pid"), a.get("started")) or _lock_info(r["id"])):
        return "analyzing"                                   # (also a retry of a failed download: its status says error until it runs)
    if st == "error":
        return "error" if s == "analyzed" else "stopped"    # (a failed download / stop before the report: step 1 stopped)
    if st == "running":
        return "reaping"
    if s == "analyzed":
        return "analyzed"
    if s in ("analyzing", "stopped"):
        return "stopped"
    return "new"


def _reapable(r):
    from app import reaper as R
    return R._catalog(r) and r.get("format") != "shortstyle" and not isinstance(r.get("shortstyle"), dict)


def gate(r):
    """ANALYZE FIRST (the text start / set / show print) while a Channel Analyzer request has no report yet, else None"""
    s = state_of(r)
    if s not in ("new", "analyzing", "stopped"):
        return None
    from app import reaper as R
    if not _reapable(r) or R._finished(r):
        return None
    return _gate_text(r, s)


def _until(a):
    u = (a or {}).get("until")
    return u if u and u > time.time() else None


def _hm(ts):
    return time.strftime("%H:%M", time.localtime(ts))


def _gate_text(r, s):
    sid, name, a = r["id"], r.get("name") or r["id"], _an(r) or {}
    if s == "analyzing":
        plan, done = a.get("plan") or plan_of(r), a.get("done") or []
        k = min(len(plan), len(done) + 1)
        step = a.get("step") or (plan[k - 1] if plan else "")
        pid = a.get("pid") or (_lock_info(sid) or {}).get("pid")
        return (f"ANALYZE FIRST - the Channel Analyzer is still running for \"{name}\" ({sid}): step {k} of {len(plan)} - "
                f"{STEP_WORDS.get(step, step)}, about {eta_min(sid)} min left (pid {pid}). Wait for it: python -m app.reaper report {sid} "
                f"--wait says where it is - never a 2nd analysis, never pick / fetch / analyze by hand.")
    n = eta_min(sid)
    code, why = a.get("error_code"), a.get("error")
    if s == "stopped" and code in RETRY_NOT:
        return (f"ANALYZE FIRST - \"{name}\" ({sid}) has no Channel Analyzer report: it stopped at {a.get('error_step') or 'the start'}: "
                f"{_one(why)}. Analyzing it again cannot help - ASK the member in one line for another channel (or one of their videos "
                f"as an upload), then python -m app.reaper analyze <that link>; never python -m app.reaper analyze {sid} again in a loop.")
    stop = ""
    if s == "stopped":
        if code == "blocked" and _until(a):
            stop = (f"It stopped at {a.get('error_step')}: YouTube rests this PC until {_hm(_until(a))} - nothing it read is lost. After "
                    f"that, ")
        elif why:
            stop = f"It stopped at {a.get('error_step') or 'a step'}: {_one(why)}. "
        else:
            stop = "It stopped (the PC or the studio restarted while it ran) - what it read is kept. "
    return (f"ANALYZE FIRST - \"{name}\" ({sid}) has no Channel Analyzer report yet. {stop}python -m app.reaper analyze {sid} runs step 1 "
            f"on its own (about {n} min on this PC; what is on disk already is kept - nothing is downloaded twice), then reap it from the "
            f"report. Tell the member in one line: \"I analyze the channel first - about {n} min - then I build your style from it.\"")


def _one(msg):
    return re.sub(r"\s+", " ", str(msg or "")).strip()[:300]


# ------------------------------------------------------------------ the plan, its minutes
def kind_of(r):
    """channel (a channel link / @handle), video (one of its videos), link (a non-YouTube link: that one video), upload"""
    c = r.get("channel")
    if c:
        from studio import reapchannel as RC
        u = (c.get("url") if isinstance(c, dict) else c) or ""
        return "video" if re.search(RC.VID_RX, u) and not re.search(RC.CHAN_RX, u) else "channel"
    if r.get("url") and not _is_yt(r["url"]):
        return "link"
    return "upload"


def _live(ch):
    return [p for p in (ch or {}).get("picks") or [] if not p.get("dead")]


def plan_of(r):
    """the steps to ANALYZED for this request, as far as is known now (recomputed after pick: no video sent / a Shorts channel = no
    own; after analyze: a drawn channel = no shot study - the drawn look is its path)"""
    k = kind_of(r)
    if k == "upload":
        return list(UPLOAD_PLAN)
    if k == "link":
        return list(LINK_PLAN)
    from studio import reapchannel as RC
    from app import reaper as R
    ch = RC._cj(r["id"]) or {}
    plan = list(CHANNEL_PLAN)
    picked = bool(_live(ch))
    if (k == "channel" and not picked) or (picked and (not R._seed(r, ch) or ch.get("kind") == "short")):
        plan.remove("own")
    if RC.route_verdict(RC.drawn_info(r["id"]) or {}) == "drawn":
        plan.remove("study")
    return plan


def _typ_dur(ch):
    ds = [p.get("dur") or (p.get("meta") or {}).get("duration") for p in _live(ch)]
    ds = [d for d in ds if d]
    return statistics.median(ds) if ds else (45 if (ch or {}).get("kind") == "short" else 12 * 60)


def _weights(sid, plan, r=None):
    """{step: estimated seconds} on this PC - the bar's weights and the minutes left (EST_* of studio.reapchannel + EST_STEP)"""
    from studio import reapchannel as RC
    r = r or U.read(sid)
    ch = RC._cj(sid) or {}
    dev = RC.an_device()
    c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
    n = int(c.get("n") or 3)
    kind = ch.get("kind") or c.get("kind") or "long"
    out = {}
    if _live(ch):
        e = RC.estimate(sid, ch)
        fetch_s, an_s, foot = e["fetch_s"], e["analyse_s"], e["footage_s"]
    else:
        s = 45 if kind == "short" else min(RC.PER_VIDEO_MAX, max(RC.PER_VIDEO_MIN, RC.FOOTAGE_BUDGET / max(1, n)))
        foot = n * s
        fetch_s, an_s = n * RC.EST_CALL_S + RC.EST_DL_S * foot, RC.EST_AN_LOAD + RC.EST_AN_S[dev] * foot
    seed_s = _typ_dur(ch)
    for k in plan:
        if k == "pick":
            out[k] = EST_STEP["pick"]
        elif k == "own":
            out[k] = 25 + EST_OWN_S_PER_MB * _own_mb(r, seed_s)
        elif k == "fetch":
            out[k] = fetch_s
        elif k == "analyze":
            out[k] = an_s
        elif k == "scripts":
            ids = [p.get("id") for p in _live(ch)][:SCRIPTS_MAX] or [None] * min(SCRIPTS_MAX, n)
            out[k] = EST_STEP["scripts"] * sum(1 for i in ids if not (i and os.path.exists(_sc_d("sources", i, "transcript.txt"))))
        elif k == "study":
            if kind_of(r) in ("upload", "link"):
                d = _ref_dur(r) or 8 * 60
                studied = d if d <= 480 else 315
            else:
                studied = min(3, max(1, len(_live(ch)) or n)) * 2 * (RC.sampling(n)["cap"] if kind != "short" else 45)
            out[k] = EST_STUDY_S * studied
        elif k == "download":
            out[k] = 25 + RC.EST_DL_S * (_ref_dur(r) or 12 * 60)
        else:
            out[k] = EST_STEP.get(k, 5)
    return {k: round(max(1.0, float(v)), 1) for k, v in out.items()}


def _own_mb(r, seed_s):
    """the MB of the video sent, downloaded whole (app.reaper own) - its own fps when an earlier read gave it"""
    fps = ((r.get("sent_video") or {}).get("info") or {}).get("fps")
    return EST_OWN_MB_S * max(1.0, float(fps) / 30 if fps else 1.0) * float(seed_s or 0)


def step1(sid, r=None):
    """THE estimate of step 1 (2026-11-16, the live test printed three: "about 16 min", pick's "about 9 min", fetch's "~69 MB" - the
    run took 18 min and downloaded 231 + 227 MB): the minutes LEFT (eta_min - the card and the analyzer's first line read them) and
    the MB still to download (their windows not on disk at the channel's own byte rate + the video sent, whole, before `own`) ->
    {"min", "mb", "mb_known", "own"}"""
    from studio import reapchannel as RC
    r = r or U.read(sid)
    ch = RC._cj(sid) or {}
    mb, known, own = 0.0, True, False
    if kind_of(r) in ("channel", "video"):
        plan = (_an(r) or {}).get("plan") or plan_of(r)
        done = (_an(r) or {}).get("done") or []
        if "own" in plan and "own" not in done:
            from app import reaper as R
            seed = R._seed(r, ch) if _live(ch) else None
            if seed or not _live(ch):
                own = True
                mb += _own_mb(r, (seed or {}).get("dur") or _typ_dur(ch))
                known = known and bool(((r.get("sent_video") or {}).get("info") or {}).get("fps"))
        if _live(ch):
            e = RC.estimate(sid, ch)
            mb += e["mb"]
            known = known and bool(e.get("mb_how"))
        else:
            c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
            n = int(c.get("n") or 3)
            per = 45 if (c.get("kind") == "short") else min(RC.PER_VIDEO_MAX, max(RC.PER_VIDEO_MIN, RC.FOOTAGE_BUDGET / max(1, n)))
            mb += n * per * RC.EST_MB_S
            known = False
    return {"min": eta_min(sid), "mb": int(round(mb)), "mb_known": known, "own": own}


def _ref_dur(r):
    from app import reaper as R
    for f in R._drawn_files(r):
        try:
            return R._dur(f)
        except Exception:                                    # noqa: BLE001
            return None
    return (r.get("source") or {}).get("duration")


def _sub_frac(a, k):
    """how far the step k is (0-0.95): reapchannel's own progress inside fetch / analyze, else the time it has run vs its estimate"""
    sub, w = a.get("sub") or {}, (a.get("w") or {}).get(k) or 1
    if sub and (sub.get("at") or 0) >= (a.get("step_started") or 0):
        p = float(sub.get("pct") or 0)
        if k == "fetch":
            return max(0.0, min(0.95, (p - 5) / 10.0))
        if k == "analyze":
            return max(0.0, min(0.95, (p - 15) / 15.0))
    if a.get("step") == k and a.get("step_started"):
        return max(0.0, min(0.9, (time.time() - a["step_started"]) / w))
    return 0.0


def progress(r):
    """(pct 0-100, minutes left) of step 1 right now, from the steps done + the one running"""
    a = _an(r) or {}
    if a.get("state") == "analyzed":
        return 100, 0
    plan = a.get("plan") or plan_of(r)
    w = a.get("w") or _weights(r["id"], plan, r)
    tot = sum(w.get(k, 1) for k in plan) or 1
    done = sum(w.get(k, 1) for k in plan if k in (a.get("done") or []))
    cur = a.get("step")
    part = w.get(cur, 0) * _sub_frac(a, cur) if cur in plan and cur not in (a.get("done") or []) else 0
    left = max(0.0, tot - done - part)
    ran = time.time() - a["step_started"] if cur in plan and cur not in (a.get("done") or []) and a.get("step_started") else 0
    wc = w.get(cur, 0) if cur in plan else 0
    if wc and ran > wc:                                      # (critic of V5: "about 10 min left · 13 min on this step so far") - this
        fr = part / wc                                       # step runs slower than estimated on this PC: what is left of it from its
        cur_left = ran * (1 - fr) / fr if fr >= 0.15 and (a.get("sub") or {}).get("pct") else max(0.2 * ran, 0.1 * wc)   # own progress
        left = cur_left + max(0.0, tot - done - wc) * min(3.0, ran / wc)   # (else ~ a fifth of its time), the steps after it slower too
    return int(round(min(99, (done + part) * 100 / tot))), _mins(left) if left else 0


def eta_min(sid):
    r = _read(sid)
    if not r:
        return 0
    if _an(r) and _an(r).get("state") == "analyzing":
        return max(1, progress(r)[1])
    plan = plan_of(r)
    return _mins(sum(_weights(sid, plan, r).values()))


def nominal_minutes(n, kind="long", video=False):
    """step 1's minutes for N typical videos before anything is picked = reapchannel.nominal_minutes + the pick, their scripts, the
    shot study and the report (+ the video sent downloaded whole, its windows cut instead of downloaded, when `video`) - the page's
    anEst() in app/static/index.html is this same formula (the selftest compares them)"""
    from studio import reapchannel as RC
    n = max(1, min(int(n or 3), RC.N_MAX))
    short = kind == "short"
    base = RC.nominal_minutes(n, kind) * 60
    win = 45 if short else RC.sampling(n)["cap"]
    extra = EST_STEP["pick"] + EST_STEP["scripts"] * min(n, SCRIPTS_MAX) + EST_STEP["report"] + EST_STUDY_S * min(3, n) * 2 * win
    if video and not short:
        per = min(RC.PER_VIDEO_MAX, max(RC.PER_VIDEO_MIN, RC.FOOTAGE_BUDGET / n))
        extra += 25 + EST_OWN_S_PER_MB * EST_OWN_MB_S * 12 * 60 - (RC.EST_CALL_S + RC.EST_DL_S * per) + RC.EST_CUT_S * per
    return max(1, int((base + extra) / 60 + 0.5))


def plan_words(r):
    plan = plan_of(r)
    e = step1(r["id"], r)
    return (f"{' -> '.join(plan)} - about {e['min']} min on this PC, ~{e['mb']} MB to download"
            + ("" if e["mb_known"] else " (up to ~3x for a 60 fps channel)") + " (what is on disk already is kept)")


# ------------------------------------------------------------------ the PC-wide queue (one Channel Analyzer at a time)
@contextlib.contextmanager
def _pc_lock(sid, on_wait=None):
    """the PC-wide analyzer lock (user_styles/.analyzer.lock): one Channel Analyzer or niche study at a time, first come first served.
    on_wait(info) - the niche study's own note (studio/nichestudy.py writes its "niche_study" state, never request.json "analysis":
    that would make the study look like a Channel Analyzer request) - replaces the Channel Analyzer's own queue note; None = it"""
    p = os.path.join(U.DIR, ".analyzer.lock")
    os.makedirs(U.DIR, exist_ok=True)
    mine, said = False, False
    while True:
        try:
            fd = excl_open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "sid": sid, "at": time.time()}).encode())
            os.close(fd)
            mine = True
            break
        except FileExistsError:
            info = _j(p)
            if info is None:
                try:
                    if time.time() - os.path.getmtime(p) < 15:
                        time.sleep(0.5); continue
                except OSError:
                    continue
                info = {}
            if info.get("pid") == os.getpid():
                break                                        # (nested: the outer hold owns it)
            if not _alive(info.get("pid"), info.get("at")):
                with contextlib.suppress(OSError):
                    if (_j(p) or {}) == info:
                        os.remove(p)
                continue
            if not said:
                print(f"[analyzer] another Channel Analyzer runs on this PC ({info.get('sid')}) - waiting for it (one at a time)", flush=True)
                if on_wait is None:
                    _upd(sid, step="queue", step_started=time.time(), wait=f"the other analysis on this PC ({info.get('sid')})")
                else:
                    on_wait(info)
                said = True
            time.sleep(QUEUE_POLL_S)
    try:
        yield
    finally:
        if mine:
            with contextlib.suppress(OSError):
                os.remove(p)


# ------------------------------------------------------------------ the steps
def _err_code(msg):
    m = str(msg or "")
    for code, rx in ERR_RX:
        if re.search(rx, m, re.I):
            return code
    return "failed"


def _block_until():
    """when YouTube lets this PC's next run read again: the PC-wide rest's end; a rest of ONE download proxy lane while another lane
    is free = None (the next run takes that other lane at once - the Niche Finder's own rule, GitHub issue #14: the card never waits
    an hour for a lane it does not need); every lane resting = the last lane rest's end"""
    try:
        from studio import nichefinder as NF
        b = NF._block_read()
        now = time.time()
        if (b.get("at") or 0) + NF.BLOCK_WAIT > now:
            return (b.get("at") or 0) + NF.BLOCK_WAIT
        rests = [(x or {}).get("at") or 0 for x in (b.get("lanes") or {}).values() if isinstance(x, dict)]
        rests = [t + NF.BLOCK_WAIT for t in rests if t + NF.BLOCK_WAIT > now]
        if rests and NF._alt(b) is not None:
            return None
        return max(rests) if rests else now + NF.BLOCK_WAIT
    except Exception:                                        # noqa: BLE001
        return time.time() + 3600


def _wait_note(sid, k):
    """before a step: what it may wait for - the PC's YouTube queue (another job holds it), a GPU install (the picture model waits)"""
    note = None
    if k in YT_STEPS:
        try:
            from studio import ytlock
            h = ytlock.holder()
            if h and int(h.get("pid") or 0) != os.getpid():
                note = f"the YouTube queue: {h.get('what') or h.get('argv') or 'another YouTube job'}"
        except Exception:                                    # noqa: BLE001
            pass
    if k in ("analyze", "study"):
        from studio import reapchannel as RC
        if RC._gpu_busy():
            note = "the GPU install to finish"
    return note


def _s_download(sid, again=False):
    """a non-YouTube link (TikTok, Instagram ...): the page server's download (studio.linkdl) - waited for (one that fails while we
    wait stops step 1: never a step-2 error), else run here once (an Analyze again after a failed download)"""
    ref = _home(sid, "ref", "ref.mp4")
    tried = waited = False
    while True:
        r = U.read(sid)
        st = r.get("status")
        if st == "downloading" and U.download_alive(sid):
            waited = True
            time.sleep(3)
            continue
        if os.path.isfile(ref) and st not in ("downloading", "error"):
            print("[download] the video is here (ref/ref.mp4)" + ("" if tried or waited else " already"))
            return
        if (tried or waited) and st == "error":
            raise _Stop(_err_code(r.get("error") or r.get("detail")), r.get("error") or r.get("detail") or "the download failed")
        if tried:
            raise _Stop("failed", r.get("error") or "the download finished but no video file is here")
        tried = True
        print("[download] the video: downloading it now ...", flush=True)
        U.download_ref(sid)


def _s_pick(sid, again=False):
    from studio import reapchannel as RC
    r = U.read(sid)
    a, c = _an(r) or {}, r.get("channel") if isinstance(r.get("channel"), dict) else {}
    ch = RC._cj(sid) or {}
    if _live(ch) and a.get("picked_for") == [c.get("n"), c.get("kind")] and not again:
        print(f"[pick] already picked: {len(_live(ch))} of {(ch.get('channel') or {}).get('name')}'s best videos "
              f"(python -m studio.reapchannel show {sid})")
        return
    RC.pick(sid, again=True)
    r = U.read(sid)
    c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
    ch = RC._cj(sid) or {}
    a = _an(r) or {}
    a["picked_for"] = [c.get("n"), c.get("kind")]
    if a.get("auto_name"):                                   # the channel's own name, the id stays
        nm = f"{(ch.get('channel') or {}).get('name') or 'Channel'} style"[:40]
        names = {(x.get("name") or "").lower() for x in U.requests() if x.get("id") != sid}
        k = 2
        base = nm
        while nm.lower() in names:
            nm = f"{base[:37]} {k}"; k += 1
        r["name"] = nm
    r["analysis"] = a
    U.write(r)


def _disk_ok(what):
    from studio import reapchannel as RC
    free = RC._free_gb()
    if free < RC.MIN_FREE_GB:
        raise _Stop("disk", f"only {free:.1f} GB free on this disk ({RC.MIN_FREE_GB} GB must stay free) - free some space, then "
                            f"analyze again ({what} waits)")


def _s_own(sid, again=False):
    from app import reaper as R
    from studio import reapchannel as RC
    r = U.read(sid)
    ch = RC._cj(sid) or {}
    if not R._seed(r, ch) or ch.get("kind") == "short":
        print("[own] no video sent to download whole (a channel link / a Shorts channel) - nothing to do")
        return
    _own, miss = R._own_videos(r, ch)
    if miss is None:
        print("[own] the video the member sent is already here whole")
        return
    _disk_ok("the video you sent")
    try:
        R.own(r)                                             # (<= 1080p as before V5: zoom / sheets measure type sizes on it - its
    except SystemExit as e:                                  #  windows are cut and scaled to 720p by fetch anyway)
        msg = str(e.code if e.code is not None else "")
        code = _err_code(msg)
        if code in ("blocked", "disk"):
            raise _Stop(code, msg)
        print(f"[own] WARNING: {_one(msg)} - going on: fetch takes its windows (a dead pick is replaced)", flush=True)
        _upd(sid, own_warn=_one(msg))


def _plan_wins(ch, p, plan):
    """(want, wins) of a pick under the sampling plan - exactly reapchannel fetch's"""
    from studio import reapchannel as RC
    wins = None if ch.get("kind") == "short" and (p.get("dur") or 0) <= 180 else RC._windows(p.get("dur"), RC._spec_of(plan, p["n"], None), plan["cap"])
    return (["full"] if wins is None else [f"w{k}" for k in range(1, len(wins) + 1)]), wins


def _has_files(sid, p):
    return any(os.path.exists(_home(sid, x["file"])) for x in p.get("refs") or [] if x.get("file"))


def _borrow_windows(sid):
    """a pick whose windows ANOTHER request on this PC already holds (the same video: the channel pasted as @handle once and as
    a link of one of its videos later, a finished style of the same channel) gets them by a hard link (a copy where the disk
    cannot link) when they fit this plan (reapchannel._have) - 0 YouTube calls, never a 2nd download; request.json "files" follows
    as after a fetch (reapchannel.sync_files: the study step and step 2's sheets / clips read it). -> how many"""
    from studio import reapchannel as RC
    ch = RC._cj(sid) or {}
    plan = RC.sampling(len(ch.get("picks") or []) or ch.get("n"))
    need = {}
    for p in _live(ch):
        if not p.get("id"):
            continue
        want, wins = _plan_wins(ch, p, plan)
        if RC._have(sid, p, want, wins, True) or (wins is not None and RC._whole_here(sid, p)):
            continue
        need[p["id"]] = (p, want, wins)
    got = 0
    for other in sorted(os.listdir(U.DIR)) if need and os.path.isdir(U.DIR) else []:
        if other == sid or not need or not os.path.isfile(_home(other, "channel.json")) or _lock_info(other):
            continue
        for q in (RC._cj(other) or {}).get("picks") or []:
            hit = need.get(q.get("id"))
            if not hit or q.get("dead"):
                continue
            p, want, wins = hit
            have = RC._have(other, q, want, wins, True)
            if not have:
                continue
            refs, ok_ = [], True
            for x in have:
                rel = f"refs/v{p['n']}_{x['w']}{os.path.splitext(x['file'])[1] or '.mp4'}"
                dst = _home(sid, *rel.split("/"))
                try:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if os.path.exists(dst):
                        os.remove(dst)
                    try:
                        os.link(_home(other, x["file"]), dst)
                    except OSError:
                        shutil.copy2(_home(other, x["file"]), dst)
                except OSError as e:
                    print(f"[fetch] v{p['n']}: could not take its windows from {other} ({e}) - fetched as usual", flush=True)
                    ok_ = False
                    break
                refs.append(dict(x, file=rel))
            if not ok_:
                continue
            p.update(refs=refs, fetched_by=f"from {other} on this PC (no download)", meta=q.get("meta") or p.get("meta"))
            for k_ in ("dur", "ts", "date"):
                if not p.get(k_) and q.get(k_):
                    p[k_] = q[k_]
            p.pop("error", None)
            print(f"[fetch] v{p['n']}: its {len(refs)} window(s) are on this PC already ({other}) - linked, 0 YouTube calls", flush=True)
            del need[q["id"]]
            got += 1
    if got:
        RC._save_cj(sid, ch)
        RC.sync_files(sid, ch)
    return got


def _s_fetch(sid, again=False):
    """their windows: the ones another request on this PC holds are linked (_borrow_windows), the rest fetched (one lane, the YouTube
    lock per video); a pick that still has no file is fetched ONCE more, then left out - "could not be fetched in step 1" (critic
    of V5: else step 2's show printed fetch + analyze again for it, and the report counted a video it never studied). Every pick
    on disk without a fetch (all linked, an earlier run): request.json "files" synced the way a fetch ends (2026-11-16: it stayed
    [] and the study step stopped every time)"""
    from studio import reapchannel as RC
    _borrow_windows(sid)
    ch = RC._cj(sid) or {}
    e = RC.estimate(sid, ch)
    if not e["to_fetch"]:
        RC.sync_files(sid, ch)
        print(f"[fetch] already here: {e['fetched']} video(s) - 0 YouTube calls")
        return
    if e.get("mb"):
        _disk_ok("the windows of their videos")
    RC.fetch(sid)
    miss = [p["n"] for p in _live(RC._cj(sid)) if not _has_files(sid, p)]
    if miss:
        print(f"[fetch] {len(miss)} video(s) came back without a file - trying once more: v{', v'.join(map(str, miss))}", flush=True)
        try:
            RC.fetch(sid, only=miss)
        except SystemExit as x:                              # a block / a full disk stops step 1 as usual; anything else: left out below
            if _err_code(str(x.code or "")) in ("blocked", "disk"):
                raise
            print(f"[fetch] the 2nd try stopped: {_one(x.code)[:160]}", flush=True)
        ch = RC._cj(sid) or {}
        out = []
        for p in ch.get("picks") or []:
            if p.get("n") in miss and not p.get("dead") and not _has_files(sid, p):
                p["dead"] = f"could not be fetched in step 1: {_one(p.get('error') or 'no file came back')[:150]}"
                out.append(f"v{p['n']}")
        if out:
            RC._save_cj(sid, ch)
            print(f"[fetch] left out of the analysis (could not be fetched twice): {', '.join(out)}", flush=True)
    if not [p for p in _live(RC._cj(sid)) if _has_files(sid, p)]:
        raise _Stop("no_videos", "nothing could be fetched from this channel")


def _sc():
    from studio import scripter as SC
    return SC


def _sc_d(*p):
    return _sc().D(*p)


def _words(vid):
    try:
        with open(_sc_d("sources", vid, "transcript.txt"), encoding="utf-8") as f:
            return len(f.read().split())
    except OSError:
        return None


def _picks_for_scripts(sid):
    from studio import reapchannel as RC
    live = sorted(_live(RC._cj(sid)), key=lambda p: (not p.get("seed"), p.get("n") or 99))
    return [p for p in live if _ytid_ok(p.get("id"))][:SCRIPTS_MAX]


def _s_scripts(sid, again=False):
    """their scripts: captions + page facts of the seed + 3 (script_lab/sources/<id>/, the Script Reaper's own cache) - ONE lane
    taken outside the YouTube lock (netproxy.light, wait=60: never that lock held while waiting for a lane), then per video the block
    check and the YouTube lock, 4-6 s apart. A block: that step ends (state blocked), the run goes on"""
    SC = _sc()
    from studio import reapchannel as RC
    picks = _picks_for_scripts(sid)
    SC.remember_lengths({p["id"]: (p.get("dur") or (p.get("meta") or {}).get("duration"), p.get("views"))
                         for p in _live(RC._cj(sid)) if p.get("id")})
    todo = [p for p in picks if _words(p["id"]) is None]
    if not todo:
        print(f"[scripts] already read: {len(picks)} video(s) - 0 YouTube calls")
        return
    from studio import netproxy, nichefinder as NF
    from studio.ytlock import YtLock
    print(f"[scripts] reading their scripts: {len(todo)} video(s) (captions, under the YouTube lock) ...", flush=True)
    got = 0
    with netproxy.light("Channel Analyzer: their scripts", wait=60, pick=NF.lane_free):
        for i, p in enumerate(todo):
            if i:
                time.sleep(random.uniform(4.0, 6.0))
            try:
                NF._check_block()
                with YtLock():
                    SC.fetch(p.get("url") or f"https://www.youtube.com/watch?v={p['id']}", with_channel=False)
                got += 1
                print(f"[scripts] v{p.get('n')}: {_words(p['id']) or 0} words", flush=True)
            except NF.YtBlocked as e:
                print(f"[scripts] {e} - their scripts are read when you analyze again", flush=True)
                _post_upd(sid, script_blocked=time.time())
                return
            except (Exception, SystemExit) as e:                     # noqa: BLE001
                msg = str(getattr(e, "code", None) or e)
                if RC._is_block(msg):
                    NF._blocked(msg.split("\n")[0])
                    print("[scripts] YouTube asked to confirm we are not a bot - stopped reading (the analysis goes on)", flush=True)
                    _post_upd(sid, script_blocked=time.time())
                    return
                print(f"[scripts] v{p.get('n')}: not read ({_one(msg)[:120]})", flush=True)
    print(f"[scripts] {got} of {len(todo)} read", flush=True)


def _s_analyze(sid, again=False):
    from studio import reapchannel as RC
    RC.analyze(sid)


def _s_study(sid, again=False):
    from app import reaper as R
    from studio import reapchannel as RC
    R.study(U.read(sid))
    r = U.read(sid)
    d = RC.drawn_info(sid) or {}
    if kind_of(r) in ("upload", "link") and not d.get("verdict") and not d.get("off") and R._catalog(r):
        with contextlib.suppress(Exception):                 # drawn or filmed? (study measures it - this only when it could not)
            RC.drawn_check(sid, R._drawn_files(r))


def _s_report(sid, again=False):
    report(sid)


STEP_FN = {"download": _s_download, "pick": _s_pick, "own": _s_own, "fetch": _s_fetch, "scripts": _s_scripts, "analyze": _s_analyze,
           "study": _s_study, "report": _s_report}


def _stop(sid, k, e):
    if isinstance(e, _Stop):
        code, msg = e.code, str(e)
    else:
        msg = str(e.code if isinstance(e, SystemExit) and e.code is not None else e) or type(e).__name__
        code = _err_code(msg)
    kv = dict(state="stopped", error=_one(msg), error_code=code, error_step=k, step=None, pid=None, finished=time.time(), wait=None)
    if code == "blocked":
        kv["until"] = _block_until()
    _upd(sid, detail=f"The analysis stopped ({STEP_WORDS.get(k, k)}): {_one(msg)[:160]}", **kv)
    print(f"[analyzer] STOPPED at {k}: {_one(msg)}", flush=True)


def _guard(r, only=None, again=False):
    """the refusals every start of step 1 shares - the page's and the console's start(), and `analyze <id> --here` typed by hand
    (critic of V5: --here --again skipped them and re-picked a FINISHED style / one being reaped) -> state_of(r), or CAError"""
    sid, a = r["id"], _an(r) or {}
    from app import reaper as R
    s = state_of(r)
    if only == "format":                                     # their script format: independent of step 2 (a card being reaped or
        if not a or kind_of(r) not in ("channel", "video"):  # finished may write it again)
            raise CAError("not_reap", "their script format comes from a YouTube channel's analysis (an upload has no captions to read)")
        if s not in ("analyzed", "reaping", "error", "done"):
            raise CAError("not_done", "the analysis is not finished yet - their script format comes right after its report")
        return s
    if not _reapable(r):
        raise CAError("not_reap", "the Channel Analyzer reaps catalog styles on the Video Reaper tab (a stickman / 3D / Head Cast look, "
                                  "an Animation Builder or Shorts Studio style has its own studio)")
    if R._finished(r) or s == "done":
        raise CAError("finished", f"{r.get('name')} is a finished style - a new analysis of its channel is a new request (paste its link)")
    if s == "reaping" or r.get("status") == "running":
        raise CAError("running", "Claude is reaping this style now")
    if s == "stopped" and a.get("error_code") in RETRY_NOT and not again:
        raise CAError("cannot_help", f"it stopped at {a.get('error_step') or 'the start'}: {_one(a.get('error'))[:160]} - analyzing "
                                     "it again cannot help: paste another channel (or one of their videos as an upload)")
    lk = _lock_info(sid)
    if lk and not _me(lk.get("pid")):
        raise CAError("busy", f"{lk.get('what') or 'a pick / fetch / analyze'} runs for this request now (pid {lk.get('pid')}) - wait for it")
    return s


def run(sid, only=None, again=False):
    """step 1 in THIS process (the page's spawn and `analyze <id> --here` land here) -> 0 analysed, 1 stopped, 2 refused"""
    r = _read(sid)
    if not r:
        print(f"no Video Reaper request {sid}")
        return 2
    if only == "report":
        report(sid)
        print(f"[analyzer] research/REPORT.json + REPORT.md written for {sid}")
        return 0
    if only == "format":
        post = _post(sid)
        if not _mine(post):                                  # typed by hand: the same refusals as the page's Write it again
            try:
                _guard(r, only="format")
            except CAError as e:
                print(f"[format] not now ({e.code}): {e}")
                return 2
            if _post_alive(post):
                print(f"[format] their sound / script format is being prepared now (pid {post.get('pid')}) - python -m app.reaper report "
                      f"{sid} says when it is done")
                return 0
        _post_upd(sid, pid=os.getpid(), run=post.get("run") if _mine(post) else _token(), started=time.time(), finished=None, error=None,
                  **({} if _mine(post) else _sound_cut(post)))
        try:
            _run_format(sid, again=True)
            report(sid)
        finally:
            _post_upd(sid, pid=None, finished=time.time())
        return 0
    a = _an(r) or {}
    mine = _mine(a)
    if not mine:                                             # (start() checked the spawned runner under its start lock)
        if a.get("state") == "analyzing" and _alive(a.get("pid"), a.get("started")):
            print(f"[analyzer] step 1 already runs for {sid} (pid {a['pid']}) - python -m app.reaper report {sid} --wait (never a 2nd analysis)")
            return 0
        try:
            _guard(r, again=again)
        except CAError as e:
            print(f"[analyzer] not started ({e.code}): {e}")
            return 2
    _upd(sid, state="analyzing", pid=os.getpid(), run=a.get("run") if mine else _token(), starting=None,
         started=a.get("started") if mine and a.get("started") else time.time(),
         error=None, error_code=None, error_step=None, until=None, wait=None, finished=None,
         detail="The Channel Analyzer is studying the channel")
    print(f"[analyzer] {sid}: step 1 - {plan_words(U.read(sid))}", flush=True)
    t0 = time.time()
    try:
        with _pc_lock(sid):
            from studio import reapchannel as RC
            with RC._hold(sid, "python -m app.reaper analyze"):
                if not _steps(sid, again):
                    return 1
            q = _post_first(sid)                             # (their sound inside the PC-wide queue: one Demucs at a time)
    except BaseException as e:                               # (the lock refused, Ctrl+C: said, never a silent "analyzing")
        if not isinstance(e, KeyboardInterrupt) and (_an(U.read(sid)) or {}).get("state") == "analyzing":
            _stop(sid, (_an(U.read(sid)) or {}).get("step") or "start", e)
            return 1
        raise
    _post_last(sid, q)
    print(f"[analyzer] {sid}: ANALYZED in {_mins(time.time() - t0)} min - research/REPORT.md; the page: {PAGE.format(id=sid)}", flush=True)
    return 0


def _steps(sid, again=False):
    from studio import ytlock
    r = U.read(sid)
    plan = plan_of(r)
    _upd(sid, plan=plan, done=[], w=_weights(sid, plan, r), timing={}, sub=None)
    done, timing, yt, in_yt = [], {}, contextlib.ExitStack(), False
    try:
        while True:
            r = U.read(sid)
            plan = plan_of(r)
            k = next((x for x in plan if x not in done), None)
            if k is None:
                break
            if k in YT_STEPS and not in_yt:
                yt.enter_context(ytlock.downloading(f"the Channel Analyzer ({sid})"))
                in_yt = True
            elif k not in YT_STEPS and in_yt:
                yt.close()
                in_yt = False
            _upd(sid, plan=plan, w=_weights(sid, plan, r), step=k, step_started=time.time(), sub=None, wait=_wait_note(sid, k),
                 detail=f"The Channel Analyzer: {STEP_WORDS.get(k, k)}")
            print(f"[analyzer] step {len(done) + 1} of {len(plan)}: {k} - {STEP_WORDS.get(k, k)}", flush=True)
            t = time.time()
            try:
                STEP_FN[k](sid, again)
            except KeyboardInterrupt:
                raise
            except BaseException as e:                       # SystemExit (a command's stop), YtBlocked, any crash: said plainly
                _stop(sid, k, e)
                return False
            done.append(k)
            timing[k] = round(time.time() - t, 1)
            _upd(sid, done=list(done), timing=dict(timing), sub=None, wait=None)
    finally:
        yt.close()
    _post_upd(sid, pid=os.getpid(), run=(_an(U.read(sid)) or {}).get("run"), started=time.time(), finished=None, error=None,
              sound=dict(_post(sid).get("sound") or {}, state="todo"))   # (before the unlock: the card says "preparing" at once)
    r = U.read(sid)
    a = _an(r) or {}
    a.update(state="analyzed", finished=time.time(), step=None, pct=100, eta_min=0, error=None, error_code=None, error_step=None,
             wait=None, pid=os.getpid())
    a.pop("sound", None)
    a.pop("script", None)
    r["analysis"] = a
    if r.get("status") == "error":                           # (an old request opted in after an error, a retried download)
        r.update(status="waiting", stage="waiting")
        r.pop("error", None)
    r["detail"] = f"Channel analyzed - your report is ready: press Reap this style (or say: reap my style {sid})"
    U.write(r)
    return True


# ------------------------------------------------------------------ after ANALYZED: their sound, their script format
def _sound_model_here():
    """Demucs' htdemucs model on this PC (torch hub's checkpoints) - never downloaded by the analyzer"""
    hub = os.environ.get("TORCH_HOME") and os.path.join(os.environ["TORCH_HOME"], "hub")
    hub = hub or os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "torch", "hub")
    return os.path.isfile(os.path.join(hub, "checkpoints", "955717e8-8726e21a.th"))


def _sound_srcs(sid, r):
    """the opening of the top 2 videos (their first window; a Short: the whole one), an upload's first 90 s"""
    from studio import reapchannel as RC
    from app import reaper as R
    out = []
    if kind_of(r) in ("channel", "video"):
        for p in sorted(_live(RC._cj(sid)), key=lambda p: p.get("n") or 99)[:SOUND_PICKS]:
            f = next((x.get("file") for x in p.get("refs") or [] if x.get("file") and os.path.isfile(_home(sid, x["file"]))), None)
            if f:
                out.append((f"v{p.get('n')}", _home(sid, f)))
        return out
    fs = R._drawn_files(r)
    if fs:
        dst = _home(sid, "research", "sound", "ref_open.mp4")
        if not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(fs[0]):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", fs[0], "-t", "90", "-c", "copy", dst], capture_output=True)
        if os.path.isfile(dst):
            out.append(("ref_open", dst))
    return out


def _post_sound(sid):
    """studio.soundreap on the opening windows (after ANALYZED: it never holds the unlock back) -> research/sound/<v>/sound_map.json
    (the stems and wavs are deleted: only the map stays); no Demucs / no model on this PC / any error = research/analyzer.json
    sound off + why (RONA_NO_SOUNDREAP=1: off for this run - a selftest's real runner)"""
    r = U.read(sid)
    srcs = _sound_srcs(sid, r)
    todo = [(nm, src) for nm, src in srcs if not (os.path.isfile(_home(sid, "research", "sound", nm, "sound_map.json"))
                                                  and os.path.getmtime(_home(sid, "research", "sound", nm, "sound_map.json")) >= os.path.getmtime(src))]
    if not srcs:
        _post_upd(sid, sound={"state": "off", "why": "no video to listen to"})
        return
    if not todo:
        print("[sound] already measured", flush=True)
        _post_upd(sid, sound={"state": "done", "at": time.time()})
        return
    if os.environ.get("RONA_NO_SOUNDREAP"):
        _post_upd(sid, sound={"state": "off", "why": "switched off for this run"})
        return
    if not _sound_model_here():
        _post_upd(sid, sound={"state": "off", "why": "the sound model (Demucs) is not on this PC yet"})
        print("[sound] not measured: the sound model (Demucs) is not on this PC yet", flush=True)
        return
    _post_upd(sid, sound={"state": "running", "at": time.time()})
    try:
        from studio import soundreap
        for nm, src in todo:
            out = _home(sid, "research", "sound", nm)
            try:
                print(f"[sound] {nm}: their music and sound effects ...", flush=True)
                soundreap.analyse(src, out)
            finally:
                for f in glob.glob(os.path.join(out, "*.wav")):
                    with contextlib.suppress(OSError):
                        os.remove(f)
                shutil.rmtree(os.path.join(out, "stems"), ignore_errors=True)
        _post_upd(sid, sound={"state": "done", "at": time.time()})
    except (Exception, SystemExit) as e:                      # noqa: BLE001 - no Demucs, torchguard, a decode: said, the run goes on
        _post_upd(sid, sound={"state": "off", "why": _one(str(getattr(e, "code", None) or e))[:160]})
        print(f"[sound] not measured: {_one(str(e))[:160]}", flush=True)


def _post_first(sid):
    """right after ANALYZED, inside the PC-wide queue: their script format's request (local, at once - critic of V5: it was made
    only after the sound pass, and a runner that died in Demucs lost it for good), the report, their sound -> the request (or None)"""
    q = None
    try:
        q = _format_request(sid)
        report(sid)
        _post_sound(sid)
    except Exception as e:                                   # noqa: BLE001 - said; the card shows what is missing (Write it)
        _post_upd(sid, error=_one(f"{type(e).__name__}: {e}")[:200])
        print(f"[analyzer] after the report: {_one(str(e))[:200]}", flush=True)
    return q


def _post_last(sid, q):
    """outside the PC-wide queue: their script format written (one Sonnet call when this PC's claude is logged in), the report
    again, research/analyzer.json finished"""
    try:
        _write_format(sid, q)
        report(sid)
    except Exception as e:                                   # noqa: BLE001
        _post_upd(sid, error=_one(f"{type(e).__name__}: {e}")[:200])
        print(f"[analyzer] their script format: {_one(str(e))[:200]}", flush=True)
    finally:
        _post_upd(sid, pid=None, finished=time.time())


def _nf_channel(ch):
    """the Niche Finder's cached channel (no call, any age) - its uploads for the format's channel list"""
    try:
        from studio import nichefinder as NF
        cid = (ch.get("channel") or {}).get("id")
        return _j(os.path.join(NF.CACHE, "channels", f"{cid}.json")) or {} if cid else {}
    except Exception:                                        # noqa: BLE001
        return {}


def _measured_line(rep_script, ch):
    m = rep_script or {}
    bits = [f"Measured by the Video Reaper's Channel Analyzer on {m.get('videos') or 0} of the channel's best videos"]
    if m.get("wpm"):
        bits.append(f"median {m['wpm']} words a minute")
    if (ch.get("channel") or {}).get("median_minutes"):
        bits.append(f"their videos run ~{ch['channel']['median_minutes']} min")
    return "; ".join(bits) + "."


def _format_request(sid, again=False):
    """their script format's Script Reaper request: ONE catalogue request made from the picks' cached scripts (videos=, no channel
    list, no YouTube call), tagged "analyzer" so its save keeps it held -> the request (research/analyzer.json script.rid), or None
    (an upload; no captions / YouTube resting: script.state says which). Reused on every run - one Sonnet call; again (Write it
    again): a failed request back to waiting, one whose catalogue is gone made anew"""
    SC = _sc()
    from studio import reapchannel as RC
    r = U.read(sid)
    if kind_of(r) not in ("channel", "video"):
        return None
    sc = dict(_post(sid).get("script") or {})
    rid = sc.get("rid")
    q = _j(_sc_d("requests", f"{rid}.json")) if rid else None
    if q and again and q.get("status") == "error":
        with contextlib.suppress(OSError):
            os.remove(_sc_d("requests", f"{rid}.claim"))
        SC.set_status(rid, "waiting", "Waiting - say process my script requests in Claude (written again)")
        q = _j(_sc_d("requests", f"{rid}.json"))
    elif q and again and q.get("status") == "done" and not _catalog_of(q):
        q = None                                             # (its catalogue was removed: Write it again makes a new one)
    if not q:
        if again and [p for p in _picks_for_scripts(sid) if _words(p["id"]) is None]:
            with contextlib.suppress(Exception):
                _s_scripts(sid)                             # (a block ended since: the scripts that were missing)
        ch = RC._cj(sid) or {}
        ok = [p for p in _picks_for_scripts(sid) if (_words(p["id"]) or 0) >= MIN_WORDS]
        if not ok:
            st = "blocked" if _post(sid).get("script_blocked") and any(_words(p["id"]) is None for p in _picks_for_scripts(sid)) \
                else "no_captions"
            _post_upd(sid, script={"state": st})
            print(f"[format] no script format: {'YouTube rested this PC while their scripts were read' if st == 'blocked' else 'no captions on their videos'}")
            return None
        first, rest = ok[0], ok[1:]
        nf = _nf_channel(ch)
        SC.channel_from_cache(first["id"], nf.get("shorts") if ch.get("kind") == "short" else nf.get("videos"))
        if ch.get("kind") == "short":                        # a Shorts format: its length rule reads this, never the Shorts tab
            meta = _j(_sc_d("sources", first["id"], "meta.json")) or {}   # (an empty list is cached too: no lookup either)
            lens = _j(_sc_d("sources", "lengths.json")) or {}
            known = {p.get("id"): p.get("dur") for p in _live(ch)}
            SC.channel_shorts_from_cache(meta.get("channel_url"), [dict(s, s=known.get(s.get("id")) or (lens.get(s.get("id")) or {}).get("s"))
                                                                  for s in nf.get("shorts") or []])
        rep = _j(_home(sid, "research", "REPORT.json")) or {}
        sm = (rep.get("script") or {}).get("measured") or _script_measured(sid, ch)
        q = SC.new_tagged("catalog", {"analyzer": sid}, url=first.get("url") or f"https://www.youtube.com/watch?v={first['id']}",
                          videos=",".join(p["id"] for p in rest), niche=r.get("niche") or "",
                          short="1" if ch.get("kind") == "short" else "0",   # (the channel's kind decides: a 2-min long video is no Short)
                          notes=_measured_line(sm, ch))
        _post_upd(sid, script={"rid": q["id"]})
        print(f"[format] their script format: Script Reaper request {q['id']} (from {1 + len(rest)} of their scripts, read already)", flush=True)
    return q


def _catalog_of(q):
    cid = ((q or {}).get("result") or {}).get("catalog")
    cat = _j(_sc_d("catalogs", cid, "catalog.json")) if cid else None
    return cat if isinstance(cat, dict) else None


def _write_format(sid, q):
    """their script format written by headless Sonnet when this PC's claude is logged in (one call), else by the console
    (`python -m studio.scripter next <rid>` when the member reaps) - a request already written / being written: nothing"""
    if not q or q.get("status") != "waiting":
        return
    SC, rid = _sc(), q["id"]
    try:
        from studio import headless
        auto = headless.available()
    except Exception:                                        # noqa: BLE001
        auto = False
    if not auto:
        print(f"[format] no logged-in claude for the page: the console writes it - python -m studio.scripter next {rid} (when the member "
              "reaps, or says: process my script requests)", flush=True)
        return
    try:
        from studio import nichefinder as NF
        NF._check_block()
    except Exception as e:                                   # noqa: BLE001 - a block right now: written later (Write it again / the console)
        print(f"[format] not now: {_one(str(e))[:120]}", flush=True)
        _post_upd(sid, script={"rid": rid, "blocked_at": time.time()})
        return
    try:
        SC.auto(rid)
    except (Exception, SystemExit) as e:                      # noqa: BLE001 - the request says why (status error): Write it again
        print(f"[format] could not be written: {_one(str(e))[:160]}", flush=True)


def _run_format(sid, again=False):
    """their script format: the request (_format_request) + its writer (_write_format) -> the request id or None"""
    q = _format_request(sid, again=again)
    _write_format(sid, q)
    return (q or {}).get("id")


def script_state(r):
    """(state, the Script Reaper request or None, its catalogue or None) - derived LIVE from research/analyzer.json: none |
    preparing (the process after the report is still on it) | waiting | writing | written | saved | no_captions | blocked |
    failed | upload. "none" with that process gone = it was interrupted: the card offers Write it (start only=format)"""
    if kind_of(r) not in ("channel", "video"):
        return "upload", None, None
    post = _post(r["id"])
    sc = post.get("script") or {}
    rid = sc.get("rid")
    q = _j(_sc_d("requests", f"{rid}.json")) if rid else None
    if not q:
        if sc.get("state") in ("no_captions", "blocked") and not rid:
            return sc["state"], None, None
        return ("preparing" if _post_alive(post) else "none"), None, None
    st = q.get("status")
    if st == "waiting":
        if sc.get("blocked_at") and time.time() - sc["blocked_at"] < 3600:
            return "blocked", q, None
        return ("preparing" if _post_alive(post) and _auto_ok() else "waiting"), q, None
    if st == "running":
        return "writing", q, None
    if st == "done":
        cat = _catalog_of(q)
        if not cat:
            return "failed", q, None
        return ("written" if cat.get("held_by") else "saved"), q, dict(cat, id=(q.get("result") or {}).get("catalog"))
    return "failed", q, None


_AUTO = {}


def _auto_ok():
    """this PC's claude can write their format by itself (studio.headless) - asked once a minute at most (the card polls)"""
    if time.time() - _AUTO.get("t", 0) > 60:
        try:
            from studio import headless
            _AUTO.update(v=bool(headless.available(ask=False)), t=time.time())
        except Exception:                                    # noqa: BLE001
            _AUTO.update(v=False, t=time.time())
    return _AUTO.get("v", False)


def save_format(sid):
    """Save their script format (the page's button, `python -m app.reaper save-format <id>`): the held catalogue joins the member's
    Script Reaper formats -> {"ok", "cid", "name"}; CAError not_written | no_captions | none"""
    r = _read(sid)
    if not r or _an(r) is None:
        raise CAError("unknown", f"no Channel Analyzer request {sid}")
    st, _q, cat = script_state(r)
    if st in ("written", "saved") and cat:
        c = _sc().release(cat["id"]) or cat
        return {"ok": True, "cid": cat["id"], "name": c.get("name") or cat.get("name")}
    if st == "no_captions":
        raise CAError("no_captions", "their videos have no captions to read: there is no script format to save")
    if st == "upload" or st == "none":
        raise CAError("none", "no script format for this analysis (paste one of their YouTube videos to get it)")
    raise CAError("not_written", "their script format is not written yet")


# ------------------------------------------------------------------ the Channel report (deterministic: no model, no network)
def _study_shots(sid):
    out = {}
    for js in sorted(glob.glob(_home(sid, "research", "study", "*", "shots.json"))):
        sh = _j(js) or []
        if isinstance(sh, list) and sh:
            out[os.path.basename(os.path.dirname(js))] = sh
    return out


def _median(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def sound_state(sid):
    """their sound right now (research/analyzer.json "sound", LIVE): todo / running while the process after the report is on it =
    "measuring"; that process gone = "off" ("interrupted": the PC or the studio restarted in the sound pass)"""
    post = _post(sid)
    s = dict(post.get("sound") or {})
    if s.get("state") in ("todo", "running"):
        s = {"state": "measuring"} if _post_alive(post) else {"state": "off", "why": "interrupted"}
    return s


SFX_IMPACT = ("explosion", "impact", "hit", "punch", "boom", "thud", "metal", "slam", "crash", "bang")
SFX_SOFT_DB = 12            # an effect this far under the voice (dB) is a soft one
SFX_SHORT_S = 0.35          # an impact this short is a pop / thud / hit, never an "explosion"
SFX_WORDS = {"swoosh": "whoosh", "whoosh": "whoosh", "footstep": "tap / footstep", "crowd": "crowd murmur"}


def _sfx_name(e, voice_db):
    """an effect in plain words, by what it is and how loud (2026-11-16, the Gaming Docs live test: the "112 explosions" of its
    report were the soft UI pop under every graphic - soundreap names an effect by the library family of its closest sample, and a
    short crunchy pop sits closest to Kenney's explosionCrunch)"""
    k = str(e.get("kind") or "effect").lower()
    d, db = float(e.get("dur") or 0), e.get("db")
    soft = voice_db is not None and db is not None and voice_db - db >= SFX_SOFT_DB
    if k in SFX_IMPACT:
        if d <= SFX_SHORT_S:
            return "soft pop / thud" if soft else "hit"
        return "low rumble" if soft else k
    return SFX_WORDS.get(k, k)


def _sound_rep(sid, a=None):
    maps = [m for m in (_j(p) for p in sorted(glob.glob(_home(sid, "research", "sound", "*", "sound_map.json")))) if isinstance(m, dict)]
    if not maps:
        s = sound_state(sid)
        return {"off": "measuring" if s.get("state") == "measuring" else (s.get("why") or "not measured")}
    dur = sum(float(m.get("duration") or 0) for m in maps) or 1
    ev = [(e, m.get("voice_db")) for m in maps for e in m.get("events") or []]
    kinds = {}
    for e, vdb in ev:
        nm = _sfx_name(e, vdb)
        kinds[nm] = kinds.get(nm, 0) + 1
    du = _median([(m.get("music") or {}).get("db_under_voice") for m in maps])   # (soundreap: music - voice, negative = under it)
    under = [m.get("voice_db") - e.get("db") for e, m in ((e, m) for m in maps for e in m.get("events") or [])
             if m.get("voice_db") is not None and e.get("db") is not None]
    return {"per_min": round(len(ev) / dur * 60, 1), "kinds": dict(sorted(kinds.items(), key=lambda kv: -kv[1])[:6]),
            "on_cut": round(sum(1 for e, _ in ev if e.get("on_cut")) / len(ev), 2) if ev else 0.0,
            "bpm": _median([(m.get("music") or {}).get("tempo") or None for m in maps]),
            "db_under": round(-du, 1) if du is not None else None, "videos": len(maps), "seconds": round(dur),
            "fx_under": round(statistics.median(under), 1) if under else None}


def _look_rep(sid):
    from app import reaper as R
    from studio import reapchannel as RC
    d = RC.drawn_info(sid) or {}
    v, why = RC.route_verdict(d), RC.drawn_look_why(d)
    typ = "drawn" if v == "drawn" else "3d" if why == "3d" else "look" if v == "look" else "footage" if v == "footage" else "off"
    kept = (d.get("kept") or {}).get("why")
    route = "catalog" if typ == "footage" or kept else "stickman" if typ == "drawn" else "ask"
    return {"type": typ, "share": d.get("share"), "per": RC.drawn_per(d), "route": route, "kept": kept,
            "tell": R.DRAWN_TELL["stickman"] if typ == "drawn" and not kept else None, "by": d.get("by")}


def _graphics(st):
    """research/channel_style.json's devices -> (graphics: ONE graphic each, in enough videos; sometimes: the dev_k under the bar or
    unverified; mixed: groups of SEVERAL graphics in enough videos - the look check of 2026-11-16, never one graphic). A text device
    whose letters come back in several graphics is a TYPE (REPORT.json edit.text counts it), not a graphic"""
    nv = st.get("videos") or 1
    out, some, mixed = [], [], []
    for d in st.get("devices") or []:
        lab = str(d.get("label") or "")
        lc = d.get("look_check") or {}
        if not d.get("k") or d.get("class") == "base layer" or re.match(r"(?i)(channel bug|watermark)", lab):
            continue
        if d.get("class") == "mixed":
            mixed.append({"k": d["k"], "label": lab, "kind": d.get("kind"), "videos": d.get("n_videos"), "of": nv, "times": d.get("occurrences"),
                          "graphics": lc.get("graphics"), "img": f"dev_{d['k']}.jpg",
                          "needs": next((k for k, labs in NEEDS.items() if lab in labs), None)})
            continue
        if d.get("class") in ("label only", "occasional"):
            some.append(d["k"]); continue
        if d.get("class") not in ("style", "single") or (d.get("kind") == "text" and lc.get("one") is False):
            continue
        need = next((k for k, labs in NEEDS.items() if lab in labs), None)
        out.append({"k": d["k"], "label": lab, "kind": d.get("kind"), "videos": d.get("n_videos"), "of": nv, "times": d.get("occurrences"),
                    "hold_s": d.get("hold_median_s"), "colour": d.get("colour"), "size_pct": d.get("size_pct"), "zone": d.get("zone"),
                    "img": f"dev_{d['k']}.jpg", "needs": need})
    return out, some, mixed


def report(sid):
    """research/REPORT.json + REPORT.md of what step 1 measured (every number from the files on disk) -> the report dict"""
    from studio import reapchannel as RC
    r = U.read(sid)
    a = _an(r) or {}
    k = kind_of(r)
    ch = RC._cj(sid) or {}
    st = RC._j(_home(sid, "research", "channel_style.json")) or {}
    chan = k in ("channel", "video")
    rep = {"v": V, "id": sid, "name": r.get("name"), "made": round(time.time(), 1), "kind": k}
    if chan:
        c = ch.get("channel") or {}
        rq = r.get("channel") if isinstance(r.get("channel"), dict) else {}
        rep["source"] = {"channel": {x: c.get(x) for x in ("name", "url", "subs", "median_views", "median_minutes")}, "kind": ch.get("kind"),
                         "fewer": ch.get("fewer"), "n": len(_live(ch)), "asked": rq.get("n") or ch.get("n"),
                         "left_out": [{"n": p.get("n"), "title": p.get("title"), "why": p.get("dead")} for p in ch.get("picks") or []
                                      if str(p.get("dead") or "").startswith("could not be fetched")],
                         "picks": [{"n": p.get("n"), "id": p.get("id"), "title": p.get("title"), "views": p.get("views"), "x": p.get("x"),
                                    "dur": p.get("dur") or (p.get("meta") or {}).get("duration"), "date": p.get("date"),
                                    "seed": bool(p.get("seed")), "windows": len(p.get("refs") or []),
                                    "url": f"https://www.youtube.com/watch?v={p['id']}" if _ytid_ok(p.get("id")) else None}
                                   for p in _live(ch)]}
    else:
        from app import reaper as R
        fs = R._drawn_files(r)
        rep["source"] = {"file": os.path.relpath(fs[0], _home(sid)).replace("\\", "/") if fs else None, "duration": _ref_dur(r),
                         "title": (r.get("source") or {}).get("title"), "site": (r.get("source") or {}).get("site")}
    rep["look"] = _look_rep(sid)
    shots = _study_shots(sid)
    body = [s for sh in shots.values() for s in sh[1:]]
    tr = {x: sum(1 for s in body if s.get("in") == x) for x in ("cut", "dissolve", "dip")}
    nt = sum(tr.values())
    rh = (st.get("rhythm") or {}).get("combined") or {}
    pal = st.get("palette") or {}
    texts = [d for d in st.get("devices") or [] if d.get("kind") == "text" and d.get("class") in ("style", "single") and d.get("k")]
    bl = sorted((st.get("base_layer") or {}).items(), key=lambda kv: -kv[1])[:3]
    rep["edit"] = {"base_layer": [[x, v] for x, v in bl],
                   "transitions": {"cut": round(tr["cut"] / nt, 2), "dissolve": round(tr["dissolve"] / nt, 2), "dip": round(tr["dip"] / nt, 2),
                                   "shots": len(body)} if nt else None,
                   "pops_per_min": round(max(0.0, (rh.get("changes_per_min") or 0) - (rh.get("cuts_per_min") or 0)), 1) if rh else None,
                   "camera": {"still": round(sum(1 for s in body if (s.get("motion") or 0) < 2) / len(body), 2),
                              "fast": round(sum(1 for s in body if (s.get("motion") or 0) > 15) / len(body), 2)} if body else None,
                   "palette": {"card_bg": [b.get("hex") for b in (pal.get("card_bg") or {}).values() if b.get("hex")],
                               "card_bg_differs": bool(pal.get("card_bg_differs")),
                               "accents": [{"hex": x.get("hex"), "tag": x.get("tag"), "videos": len(x.get("videos") or [])}
                                           for x in (pal.get("accents") or [])[:4] if isinstance(x, dict) and x.get("hex")]} if pal else None,
                   "text": {"n": len(texts), "bottom": sum(1 for d in texts if "bottom" in str(d.get("zone") or "")),
                            "styles": [{"k": d["k"], "size_pct": d.get("size_pct"), "colour": d.get("colour"), "zone": d.get("zone"),
                                        "videos": d.get("n_videos")} for d in texts[:6]]} if st else None,
                   "sound": _sound_rep(sid, a)}
    lens = [s.get("len") for s in body[:-1]] if len(body) > 1 else [s.get("len") for s in body]
    chap = [(p.get("meta") or {}).get("chapters") or [] for p in _live(ch)]
    with_ch = [c_ for c_ in chap if len(c_) >= 2]
    clen = [b_["t"] - a_["t"] for c_ in with_ch for a_, b_ in zip(c_, c_[1:]) if isinstance(a_.get("t"), (int, float)) and isinstance(b_.get("t"), (int, float))]
    bw = (st.get("rhythm") or {}).get("by_window") or {}
    rep["pacing"] = {"median": rh.get("median") if rh else _median(lens), "unit_median": rh.get("unit_median"),
                     "cuts_per_min": rh.get("cuts_per_min"), "under2": rh.get("under2"), "over8": rh.get("over8"), "p10": rh.get("p10"),
                     "p90": rh.get("p90"), "opening": (bw.get("w1") or {}).get("median"),
                     "rest": _median([(v or {}).get("median") for w_, v in bw.items() if w_ != "w1"]),
                     "study_median": _median(lens), "minutes": (ch.get("channel") or {}).get("median_minutes") if chan else
                     (round(_ref_dur(r) / 60, 1) if _ref_dur(r) else None),
                     "chapters": {"videos": len(with_ch), "of": len(chap), "median_n": _median([len(c_) for c_ in with_ch]),
                                  "median_s": _median(clen)} if chan else None}
    rep["script"] = {"measured": _script_measured(sid, ch) if chan else None}
    if chan and st:
        rep["graphics"], rep["sometimes"], rep["mixed"] = _graphics(st)
    else:
        rep["graphics"], rep["sometimes"], rep["mixed"] = None, [], []   # (an upload: analyze never ran - Claude finds them by eye)
    rep["need"] = st.get("need") if chan and st else None   # (the videos a graphic must come back in: CHANNEL_STYLE.md's bar)
    rep["copy"] = _copy(rep)
    rep["needs"] = _needs(rep, st)
    rep["sheets"] = _sheets(sid, r, ch, shots)
    rep["warnings"] = RC.warnings(sid)
    rep["sig"] = {"channel_style": st.get("sig"), "study": sorted(shots)}
    _w(_home(sid, "research", "REPORT.json"), rep)
    with open(_home(sid, "research", "REPORT.md"), "w", encoding="utf-8") as f:
        f.write(report_md(rep, r))
    return rep


def _script_measured(sid, ch):
    picks = _live(ch)
    read = [p for p in picks if _words(p.get("id")) is not None]
    wpm = []
    for p in read:
        w = _words(p["id"]) or 0
        d = (p.get("meta") or {}).get("duration") or p.get("dur")
        meta = _j(_sc_d("sources", p["id"], "meta.json")) or {}
        d = d or meta.get("duration")
        if w >= MIN_WORDS and d:
            wpm.append(w / (float(d) / 60.0))
    pat = None
    with contextlib.suppress(Exception):
        from studio import nichefinder as NF
        nf = _nf_channel(ch)
        pool = (nf.get("shorts") if ch.get("kind") == "short" else nf.get("videos")) or []
        if pool and picks:
            pat = NF.title_patterns(pool, [{"title": p.get("title")} for p in picks])
    return {"videos": len(read), "of": len(picks), "captions": sum(1 for p in read if (_words(p["id"]) or 0) >= MIN_WORDS),
            "wpm": int(round(statistics.median(wpm))) if wpm else None,
            "titles": (pat or {}).get("templates", [])[:4], "phrases": [x.get("phrase") for x in (pat or {}).get("top_phrases", [])[:4]]}


def _copy(rep):
    look, e, p = rep.get("look") or {}, rep.get("edit") or {}, rep.get("pacing") or {}
    out = [{"k": {"catalog": "look_footage", "stickman": "look_drawn"}.get(look.get("route"), "look_ask")}]
    if p.get("median"):
        out.append({"k": "pace", "s": p["median"]})
    if rep.get("graphics"):
        out.append({"k": "graphics", "n": len(rep["graphics"])})
    elif rep.get("graphics") is not None and not rep.get("mixed"):   # (none comes back: never "... video after video: 0")
        out.append({"k": "graphics_none"})
    if rep.get("mixed"):                                     # (2026-11-16) groups of several graphics: Claude sorts them by eye
        out.append({"k": "graphics_mixed", "n": len(rep["mixed"])})
    tr = e.get("transitions") or {}
    if tr:
        out.append({"k": "cuts_hard" if tr.get("cut", 0) >= 0.8 else "cuts_soft" if tr.get("dissolve", 0) >= 0.5 else "cuts_mix"})
    cam = e.get("camera") or {}
    if cam:
        out.append({"k": "camera_still" if cam.get("still", 0) >= 0.5 else "camera_moves"})
    snd = e.get("sound") or {}
    if snd.get("per_min") is not None:
        out.append({"k": "sound", "n": snd["per_min"]})
    out.append({"k": "never"})
    return out


_EN = {}


def _en(key, **kw):
    """the page's English for a key (app/static/i18n/en.json - REPORT.md says what the page says), its {params} filled; the key
    itself when the file cannot be read"""
    if not _EN:
        _EN.update(_j(os.path.join(ROOT, "app", "static", "i18n", "en.json")) or {"": ""})
    t = _EN.get(key)
    if not isinstance(t, str):
        return key.rsplit(".", 1)[-1].replace("_", " ")
    for k, v in kw.items():
        t = t.replace("{" + k + "}", f"{v:g}" if isinstance(v, float) else str(v))
    return re.sub(r"<[^>]+>", "", t)


def _needs(rep, st):
    labs = {g.get("label") for g in (rep.get("graphics") or []) + (rep.get("mixed") or [])}
    out = ["brand"]
    for k, ls in NEEDS.items():
        if labs & set(ls):
            out.append(k)
    if "screens" not in out and ((st.get("base_layer") or {}).get("screen recording") or 0) >= 0.2:
        out.append("screens")
    return out + ["recordings"]


def _sheets(sid, r, ch, shots):
    rel = lambda *p: "/".join(p)
    ex = lambda x: os.path.isfile(_home(sid, "research", *x.split("/")))
    out = [x for x in ("palette.png",) if ex(x)]
    for p in sorted(_live(ch), key=lambda p: p.get("n") or 99):
        for w in ("w1", "w2", "w3"):
            x = rel(f"v{p.get('n')}", f"{w}_sheet_01.jpg")
            if ex(x):
                out.append(x)
    for nm in sorted(shots):
        for x in (rel("study", nm, "cuts.jpg"), rel("study", nm, "sheet_00.jpg"), rel("study", nm, "sheet_01.jpg")):
            if ex(x):
                out.append(x)
    out += [x for x in ("sheet_01.jpg", "drawn_sheet.jpg") if ex(x)]
    return out


# ------------------------------------------------------------------ the words: CHAT lines, REPORT.md, the console blocks
def _labels(gs, n=6):
    return ", ".join(g.get("label") or "" for g in (gs or [])[:n])


def _sound_where(snd):
    """where the sound was measured: the openings of the top videos (SOUND_PICKS) - an effects-a-minute rate is theirs, not the
    whole video's"""
    n, sec = snd.get("videos") or 0, snd.get("seconds")
    return (f"measured on the opening{'s' if n != 1 else ''} of {n} video{'s' if n != 1 else ''}" + (f", {sec} s" if sec else "")
            + " - the densest part, the rest is calmer")


def _db_words(db):
    """the music level in plain words: REPORT.json "db_under" = how far the music sits UNDER the voice (dB, positive)"""
    if db is None:
        return "its level not measured"
    return f"{db:g} dB under the voice" if db > 0 else "about as loud as the voice"


def _script_words(r, member=False):
    """their script format's state in words - member=True (the In short lines the member is told): no console command, those are
    Claude's (REPORT.md's Script format section, `report`, `show`) - the 2026-11-16 live test's member line named one"""
    st, q, cat = script_state(r)
    sid = r["id"]
    if st in ("written", "saved") and cat:
        return (f"Their script format: {cat.get('name')} - " + ("saved in their Script Reaper formats" if st == "saved" else
                "ready to save (the page's Save their script format" + (")" if member else ", or python -m app.reaper save-format " + sid + ")")))
    rid = (q or {}).get("id")
    return {"upload": "Their script format: paste one of their YouTube videos to get it (an upload has no captions to read)",
            "no_captions": "Their script format: their videos have no captions to read - no script format",
            "blocked": "Their script format: YouTube rests this PC for about an hour - read when the channel is analyzed again",
            "preparing": "Their script format is being prepared right now (a few minutes)",
            "writing": "Their script format is being written now (one Claude call, about 2 min)",
            "waiting": ("Their script format: Claude writes it when you reap" if member else
                        f"Their script format: written by Claude when you reap (python -m studio.scripter next {rid})"),
            "failed": "Their script format could not be written this time (Write it again on the page)"}.get(
        st, "Their script format was not prepared (the PC or the studio restarted right after the report) - Write it on the page"
            + ("" if member else f", or python -m app.reaper analyze {sid} --only format"))


def chat_lines(rep, r=None):
    """the report's In short lines (REPORT.md and `report <id>` print the same): <= 8 plain lines for the member"""
    r = r or _read(rep.get("id")) or {"id": rep.get("id")}
    src, look, p = rep.get("source") or {}, rep.get("look") or {}, rep.get("pacing") or {}
    c = src.get("channel") or {}
    if rep.get("kind") in ("channel", "video"):
        lo = len(src.get("left_out") or [])
        L = [f"{c.get('name') or 'Their channel'}: I studied {src.get('n') or 0} of their best videos"
             + (f" ({src['fewer'].split(' - ')[0]})" if src.get("fewer") else "")
             + (f" ({lo} more could not be downloaded)" if lo else "") + "."]
    else:
        L = ["I studied the video you sent, shot by shot."]
    L.append({"footage": "Their look: filmed footage - your style is built for the catalog, over real footage like theirs.",
              "drawn": look.get("tell") or "Their videos are drawn, not filmed: rebuilt as a drawn look in Stickman Studio."}.get(
        look.get("type") if not look.get("kept") else "footage",
        "Drawn or filmed? I check the contact sheets when I reap and take the right path."))
    if p.get("median"):
        tr = (rep.get("edit") or {}).get("transitions") or {}
        how = ("hard cuts" if tr.get("cut", 0) >= 0.8 else "mostly dissolves" if tr.get("dissolve", 0) >= 0.5 else "cuts and dissolves") if tr else ""
        L.append(f"Their pace: a new shot every {p['median']:g} s" + (f" (the opening: every {p['opening']:g} s)" if p.get("opening") else "")
                 + (f", {how}" if how else "") + ".")
    gs, mx = rep.get("graphics"), rep.get("mixed") or []
    if gs is None:
        L.append("Their graphics: I find them shot by shot when I reap.")
    elif gs or mx:                                           # (2026-11-16: exactly as measured - never "in every video" for 3 of 5)
        bits = [f"{g.get('label')} (in {g.get('videos')} of {g.get('of')} videos)" for g in gs[:5]]
        L.append(("Graphics they bring back: " + "; ".join(bits) if bits else "Their graphics")
                 + (f"{'; ' if bits else ': '}{len(mx)} more group{'s' if len(mx) != 1 else ''} of several graphics each, which I sort by eye "
                    "when I reap" if mx else "") + ".")
    else:
        L.append("No graphic comes back in enough of their videos: their style is the footage, the type and the pace.")
    L.append(_script_words(r, member=True) + ".")
    L.append("I copy their look, pace and graphics - never their logo, name, music or footage.")
    extra = [{"logo": "the logos you may use", "map": "a map picture you may use", "photos": "photos of the people your videos name",
              "screens": "screenshots of the apps or sites you talk about"}[k] for k in rep.get("needs") or [] if k in NEEDS]
    L.append("Optional from you: your channel name, avatar and colours" + (", " + ", ".join(extra) if extra else "")
             + " - never required (I find every shot on YouTube).")
    L.append(f"Next: press Reap this style on the page ({PAGE.format(id=rep.get('id'))}) - or say: reap my style {rep.get('id')}")
    return L[:8]


def report_md(rep, r=None):
    r = r or _read(rep.get("id")) or {"id": rep.get("id")}
    sid, src, e, p = rep.get("id"), rep.get("source") or {}, rep.get("edit") or {}, rep.get("pacing") or {}
    L = [f"# Channel report - {rep.get('name')} ({sid})", "", "## In short (tell the member this)", ""]
    L += [f"- {x}" for x in chat_lines(rep, r)]
    look = rep.get("look") or {}
    L += ["", "## The look", "", f"- type: {look.get('type')} (route: {look.get('route')}"
          + (f", kept by the member: {look['kept']}" if look.get("kept") else "") + ")"
          + (f" - drawn {_pc(look.get('share'))} of the studied picture time" if look.get("share") is not None else "")
          + (f" ({look['per']})" if look.get("per") else "")]
    if look.get("type") in ("drawn", "look", "3d", "off"):
        L.append(f"- the DRAWN CHANNEL block of python -m app.reaper show {sid} decides the path (app.reaper drawn)")
    L += ["", "## How they edit", ""]
    if e.get("base_layer"):
        L.append("- base layer: " + ", ".join(f"{x} {_pc(v)}" for x, v in e["base_layer"]))
    tr = e.get("transitions")
    if tr:
        L.append(f"- transitions ({tr['shots']} shots studied): cuts {_pc(tr['cut'])}, dissolves {_pc(tr['dissolve'])}, dips to black {_pc(tr['dip'])}")
    if e.get("pops_per_min") is not None:
        L.append(f"- pop-ins (text, cards or zooms on the same shot): {e['pops_per_min']} a minute")
    if e.get("camera"):
        L.append(f"- camera: still {_pc(e['camera']['still'])} of the shots, fast {_pc(e['camera']['fast'])}")
    pal = e.get("palette") or {}
    if pal:
        L.append("- card background: " + (", ".join(pal.get("card_bg") or []) or "-") + (" (their videos differ - ask the member which)"
                                                                                       if pal.get("card_bg_differs") else ""))
        if pal.get("accents"):
            L.append("- accents: " + ", ".join(f"{x['hex']} ({x.get('tag')}, {x.get('videos')} videos)" for x in pal["accents"]))
    tx = e.get("text") or {}
    if tx:
        L.append(f"- text styles that come back: {tx.get('n')} (at the bottom of the screen: {tx.get('bottom')})")
    snd = e.get("sound") or {}
    L.append(f"- sound ({_sound_where(snd)}): {snd['per_min']} effects a minute ({', '.join(f'{k} {v}' for k, v in (snd.get('kinds') or {}).items())})"
             + (f", typically {snd['fx_under']:g} dB under the voice" if snd.get("fx_under") is not None else "")
             + f", {_pc(snd.get('on_cut'))} on a cut; music ~{snd.get('bpm')} bpm, {_db_words(snd.get('db_under'))} "
             "(research/sound/*/sound_map.json)" if snd.get("per_min") is not None else f"- sound: not measured ({snd.get('off')})")
    L += ["", "## Pacing", ""]
    for kk, lab in (("median", "a new shot every (s, median)"), ("unit_median", "something new on screen every (s)"),
                    ("cuts_per_min", "cuts a minute"), ("opening", "the opening: a new shot every (s)"), ("rest", "after the opening (s)"),
                    ("under2", "shots under 2 s"), ("over8", "shots over 8 s"), ("study_median", "the shot study's median (s)"),
                    ("minutes", "their videos run (min)")):
        if p.get(kk) is not None:
            v = p[kk]
            L.append(f"- {lab}: {_pc(v) if kk in ('under2', 'over8') else v}")
    chp = p.get("chapters") or {}
    if chp and chp.get("videos"):
        L.append(f"- chapters in {chp['videos']} of {chp['of']} videos: ~{chp.get('median_n')} each, ~{chp.get('median_s')} s long")
    sm = (rep.get("script") or {}).get("measured") or {}
    L += ["", "## Script format", "", f"- {_script_words(r)}"]
    if sm:
        L.append(f"- captions read: {sm.get('captions')} of {sm.get('of')} videos" + (f"; median {sm['wpm']} words a minute" if sm.get("wpm") else ""))
        if sm.get("titles"):
            L.append("- title templates that win: " + " | ".join(sm["titles"]))
    gs, mx, need = rep.get("graphics"), rep.get("mixed") or [], rep.get("need")
    L += ["", "## Graphics they bring back" + (f" (one graphic each, in >= {need} of {src.get('n') or 1} videos)" if need else ""), ""]
    if gs is None:
        L.append("- an upload: not measured here - the shot study and the sheets name them (step 2)")
    elif not gs and not mx:
        L.append("- no graphic comes back in enough of their videos: their style is the footage, the type and the pace")
    for g in gs or []:
        L.append(f"- dev_{g['k']} {g['label']} ({g['kind']}): in {g['videos']} of {g['of']} videos, {g['times']} times, held ~{g.get('hold_s')} s"
                 + (f", colour {g['colour']}" if g.get("colour") else "") + f" - research/{g['img']}")
    for g in mx:
        L.append(f"- dev_{g['k']} MIXED - about {g.get('graphics') or '?'} different graphics the detector could not tell apart ('{g['label']}' "
                 f"is its most common label): in {g['videos']} of {g['of']} videos, {g['times']} times - research/{g['img']}; never one "
                 f"template: split it by eye, build each graphic that comes back in >= {need or 'enough'} videos")
    if rep.get("sometimes"):
        L.append(f"- also in fewer videos or unverified (occasional / label only - judge by eye): " + ", ".join(f"dev_{k}" for k in rep["sometimes"]))
    L += ["", "## What we'll copy", ""] + [f"- {_en('idx.reap.copy.' + x['k'], **{kk: v for kk, v in x.items() if kk != 'k'})}"
                                            for x in rep.get("copy") or []]
    L += ["", "## What needs your files (all optional)", ""] + [f"- {_en('idx.reap.need.' + x)}" for x in rep.get("needs") or []]
    if rep.get("kind") in ("channel", "video"):
        L += ["", "## The videos studied", "", "| # | x their usual | views | length | date | title |", "|---|---|---|---|---|---|"]
        for q in src.get("picks") or []:
            L.append(f"| {q['n']}{' (sent)' if q.get('seed') else ''} | x{q.get('x')} | {q.get('views')} | {q.get('dur')} | {q.get('date')} | "
                     f"{str(q.get('title') or '').replace('|', '/')[:80]} |")
    else:
        L += ["", "## The video studied", "", f"- {src.get('file')} ({src.get('duration')} s)"]
    L += ["", "## Contact sheets", ""] + [f"- research/{x}" for x in rep.get("sheets") or []]
    if rep.get("warnings"):
        L += ["", "## Warnings", ""] + [f"- {w}" for w in rep["warnings"]]
    return "\n".join(L) + "\n"


def show_block(r):
    """the CHANNEL ANALYZER block `show` prints before step 2 (an analysed request) - built from analysis.done / plan: what is on disk,
    what step 2 still runs and why (dropped: measured drawn / own failed), the measured numbers for BREAKDOWN.md"""
    if state_of(r) not in ("analyzed", "reaping", "error"):
        return ""
    sid, a = r["id"], _an(r) or {}
    rep = _j(_home(sid, "research", "REPORT.json")) or {}
    done = [k for k in a.get("done") or [] if k not in ("report",)]
    plan = a.get("plan") or []
    left = []
    if "study" not in plan and kind_of(r) in ("channel", "video"):
        left.append("study (dropped: measured drawn - the DRAWN CHANNEL block below decides)")
    if a.get("own_warn"):
        left.append(f"own (failed: {a['own_warn'][:120]})")
    lo = [f"v{x.get('n')}" for x in (rep.get("source") or {}).get("left_out") or []]
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(a.get("finished") or time.time()))
    e, p = rep.get("edit") or {}, rep.get("pacing") or {}
    tr, cam, snd = e.get("transitions") or {}, e.get("camera") or {}, e.get("sound") or {}
    look = rep.get("look") or {}
    st, q, cat = script_state(r)
    from app import reaper as R
    own = bool(R._own_videos(r)[0])                          # (a channel link sent no video of its own: nothing to sheet whole)
    lines = [f"CHANNEL ANALYZER - analyzed {when} (research/REPORT.md, the member saw it on the page): step 1b is DONE - on disk: "
             f"{', '.join(done) or '-'}" + (f"; still to run in step 2: {'; '.join(left)}" if left else "")
             + (f"; left out (could not be fetched twice in step 1 - not part of the analysis): {', '.join(lo)}" if lo else "")
             + " (each says already here / already analysed / already studied); never pick / fetch / own / analyze again (a re-pick "
             "re-ranks the videos and redoes the analysis - pick refuses it) - except after a `swap`: then fetch -> analyze -> app.reaper "
             "study for the new video, as swap prints. Build FROM it: READ research/REPORT.md + CHANNEL_STYLE.md, LOOK at dev_*.jpg, "
             "palette.png, research/study/<ref>/sheet_NN.jpg and the sheets, then steps 2-6 below (study wrote the SHOTLIST.md / "
             "BREAKDOWN.md skeletons" + (f"; the member's own video still needs python -m app.reaper sheets {sid} 2" if own else "")
             + "). Measured for BREAKDOWN.md + STYLE plan:"]
    if tr:
        lines.append(f"  {tr.get('shots')} shots studied: cuts {_pc(tr.get('cut'))}, dissolves {_pc(tr.get('dissolve'))}, dips {_pc(tr.get('dip'))}"
                     + (f"; still shots {_pc(cam.get('still'))}, fast {_pc(cam.get('fast'))}" if cam else "")
                     + (f"; a new shot every {p['median']} s" if p.get("median") else "")
                     + (f" (the opening {p['opening']} s)" if p.get("opening") else ""))
    if snd.get("per_min") is not None:
        lines.append(f"  sound ({_sound_where(snd)}): {snd['per_min']} effects a minute ({', '.join(f'{k} {v}' for k, v in (snd.get('kinds') or {}).items())})"
                     + (f", typically {snd['fx_under']:g} dB under the voice" if snd.get("fx_under") is not None else "")
                     + f", {_pc(snd.get('on_cut'))} on a cut; music ~{snd.get('bpm')} bpm, {_db_words(snd.get('db_under'))} "
                     "(research/sound/*/sound_map.json)")
    else:
        lines.append(f"  sound: not measured ({snd.get('off') or 'no map'}) - measure it in step 3 from the sheets / by ear")
    lines.append("  look: " + {"footage": "footage", "drawn": "DRAWN - the DRAWN CHANNEL block below decides (app.reaper drawn)"}.get(
        look.get("type"), "drawn or filmed? - the block below"))
    if st in ("written", "saved") and cat:
        lines.append(f"  script format: {cat.get('name')} ({cat['id']}, " + ("saved" if st == "saved" else
                     f"held: python -m app.reaper save-format {sid} when the member wants it") + ")")
    elif st in ("waiting", "failed", "blocked") and q:
        lines.append(f"  script format: still to write: python -m studio.scripter next {q['id']} -> ONE background Sonnet writer (never a "
                     "wait for it)")
    elif st == "none":
        lines.append(f"  script format: not prepared (interrupted) - python -m app.reaper analyze {sid} --only format makes it (one "
                     "background Sonnet writer, never a wait for it)")
    else:
        lines.append(f"  script format: {_script_words(r)}")
    return "\n".join(lines)


def start_line(r):
    a = _an(r) or {}
    done = [k for k in a.get("done") or [] if k != "report"]
    return (f"FROM THE CHANNEL ANALYZER: research/REPORT.md - step 1b is done ({' / '.join(done) or 'nothing'} on disk): go on with step 2's "
            "LOOK + SHOTLIST.md, never download or analyse again.")


def list_suffix(r):
    s = state_of(r)
    if s is None or not _reapable(r):
        return ""
    if s == "analyzing":
        a = _an(r) or {}
        plan = a.get("plan") or plan_of(r)
        return f"  [Channel Analyzer: ANALYZING {min(len(plan), len(a.get('done') or []) + 1)}/{len(plan)}, ~{eta_min(r['id'])} min left]"
    if s in ("new", "stopped"):
        return f"  [Channel Analyzer: ANALYZE FIRST - python -m app.reaper analyze {r['id']}]"
    if s in ("analyzed", "reaping", "error"):
        return "  [Channel Analyzer: ANALYZED - research/REPORT.md]"
    return ""


# ------------------------------------------------------------------ the page's JSON + starting step 1
def view(sid):
    r = _read(sid)
    if not r:
        return None
    a = _an(r) or {}
    s = state_of(r)
    plan = a.get("plan") or (plan_of(r) if a else [])
    done = a.get("done") or []
    pct, left = progress(r) if s == "analyzing" else ((100, 0) if s in ("analyzed", "reaping", "error", "done") else (0, eta_min(sid) if a else 0))
    cur = a.get("step") if s == "analyzing" else None
    stop_at = a.get("error_step") if s == "stopped" else None
    steps = [{"k": k, "state": "done" if (k in done or s in ("analyzed", "reaping", "error", "done")) else "now" if k == cur else
              "stop" if k == stop_at else "todo"} for k in plan]
    rep = _j(_home(sid, "research", "REPORT.json")) if s in ("analyzed", "reaping", "error", "done") else None
    st, q, cat = script_state(r)
    from app import reaper as R
    route = ("stickman" if R.is_stick(r) else "doc3d" if R.is_doc3d(r) else None) if isinstance(r.get("drawn_from"), dict) else None
    can = s in ("analyzed", "error") and (_reapable(r) or bool(route))   # (switched to its drawn look by app.reaper drawn: reaped there)
    post = _post(sid)
    chan = kind_of(r) in ("channel", "video")
    c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
    return {"id": sid, "name": r.get("name"), "state": s, "kind": kind_of(r), "steps": steps, "pct": pct, "eta_min": left,
            "step": cur, "step_min": int((time.time() - a["step_started"]) // 60) if cur and a.get("step_started") else None,
            "wait": _live_wait(a) if s == "analyzing" else None, "detail": r.get("detail"), "error": a.get("error"),
            "error_code": a.get("error_code"), "error_step": a.get("error_step"), "until": _until(a),
            "retry": s in ("stopped", "new") and a.get("error_code") not in RETRY_NOT and not _until(a),
            "running": s == "analyzing", "report": rep, "n": c.get("n"), "kind_asked": c.get("kind"),
            "script": {"state": st, "cid": (cat or {}).get("id"), "name": (cat or {}).get("name"), "why": (q or {}).get("detail") if st == "failed" else None,
                       "catalog": {x: (cat or {}).get(x) for x in ("name", "hook", "structure", "length_min", "words_per_minute", "cta", "voice")}
                       if cat else None},
            "can_format": chan and st in ("none", "failed") and s in ("analyzed", "reaping", "error", "done") and not _post_alive(post),
            "preparing": _post_alive(post),
            "look": (rep or {}).get("look"), "sound": sound_state(sid), "can_reap": can, "route": route,
            "reap_why": None if can else ("running" if s == "analyzing" else "reaping" if s == "reaping" else "finished" if s == "done" else
                                          "stopped" if s == "stopped" else "analyze_first"),
            "reap_error": _one(r.get("error") or r.get("detail"))[:400] if s == "error" else None,
            "removable": s in ("new", "stopped") and not _lock_info(sid),
            "cmd": f"reap my style {sid}", "status": r.get("status"), "pct_reap": r.get("pct") or 0, "stage": r.get("stage"),
            "format": r.get("format"), "finished": R._finished(r),
            "preview": f"/user_styles/{sid}/preview.mp4" if r.get("status") == "ready" and os.path.isfile(_home(sid, "preview.mp4")) else None}


def _live_wait(a):
    """what the running step waits for RIGHT NOW (critic of V5: "waiting for the YouTube queue" stayed on for the whole step once
    set): the YouTube queue only while another process holds the YouTube lock, the GPU install only while it runs"""
    w = a.get("wait")
    if not w:
        return None
    try:
        if str(w).startswith("the YouTube queue"):
            from studio import ytlock
            h = ytlock.holder()
            return w if h and not _alive_pid_is(a, h.get("pid")) else None
        if str(w).startswith("the GPU install"):
            from studio import reapchannel as RC
            return w if RC._gpu_busy() else None
    except Exception:                                        # noqa: BLE001 - (a lock file being rewritten: as it was)
        return w
    return w


def _alive_pid_is(a, pid):
    """the YouTube lock's holder is this request's runner (it got the lock: no more waiting)"""
    try:
        return bool(pid) and int(pid) == int(a.get("pid") or 0)
    except (TypeError, ValueError):
        return False


def _spawn(args, log, cwd, env):
    """the detached runner (studio.detach: no window, its own process group, out of this console's job) - a test fakes it"""
    from studio import detach
    return detach.spawn(args, log, env=env, cwd=cwd)


def _youtube_left(r):
    """the YouTube steps still to do for this request: a set of pick / own / fetch / scripts (critic of V5: the block refusal only
    then - an upload, a re-run that stopped at analyze are local; the disk check only before a download)"""
    k = kind_of(r)
    if k == "link" or k == "upload":
        return set()
    from studio import reapchannel as RC
    from app import reaper as R
    ch = RC._cj(r["id"]) or {}
    a, c = _an(r) or {}, r.get("channel") if isinstance(r.get("channel"), dict) else {}
    out = set()
    if not _live(ch) or a.get("picked_for") != [c.get("n"), c.get("kind")]:
        return {"pick", "fetch", "scripts"}
    if R._seed(r, ch) and ch.get("kind") != "short" and R._own_videos(r, ch)[1] is not None:
        out.add("own")
    if RC.estimate(r["id"], ch).get("mb"):
        out.add("fetch")
    if any(_words(p["id"]) is None for p in _picks_for_scripts(r["id"])):
        out.add("scripts")
    return out


@contextlib.contextmanager
def _start_marker(sid):
    """user_styles/<id>/.analyzer.start (O_EXCL) around one start: read the state -> spawn -> write it. A 2nd start of the same
    request - another click of the page, the console - waits for it (then sees "analyzing": its card, never a 2nd runner); one left
    by a dead process, or older than 60 s, is broken"""
    p = _home(sid, ".analyzer.start")
    t0 = time.time()
    while True:
        try:
            fd = excl_open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "at": time.time()}).encode())
            os.close(fd)
            break
        except FileExistsError:
            info = _j(p) or {}
            with contextlib.suppress(OSError):
                at = info.get("at") or os.path.getmtime(p)
                if (info.get("pid") and not _alive(info["pid"])) or time.time() - at > 60:
                    os.remove(p)
                    continue
            if time.time() - t0 > START_WAIT_S:
                raise CAError("starting", "another start of this analysis is on its way - wait a few seconds")
            time.sleep(0.1)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(p)


def start(sid, only=None, again=False, resume=False):
    """step 1 as its own process -> view(); CAError(code, msg) when it is not started now (a running one: its view, never twice).
    One start of a request at a time (this server's threads: _START_LOCK; every process: .analyzer.start) - the state is written
    "analyzing" with the run token BEFORE the spawn (a 2nd click in between sees it), the runner's pid after it"""
    if not _read(sid):
        raise CAError("unknown", f"no Video Reaper request {sid}")
    with _START_LOCK, _start_marker(sid):
        return _start(sid, only, again, resume)


def _start(sid, only=None, again=False, resume=False):
    r = _read(sid)
    if not r:
        raise CAError("unknown", f"no Video Reaper request {sid}")
    s = state_of(r)
    if only == "format":
        _guard(r, only="format")
        st, q, _c = script_state(r)
        if st in ("writing", "preparing") or _post_alive(_post(sid)):
            return view(sid)
    else:
        if s == "analyzing":
            return view(sid)
        if s in ("analyzed", "error") and not again and only != "report":
            return view(sid)
        if only != "report":
            _guard(r, again=again)
    left = _youtube_left(r) if not only else set()
    if left or (again and not only and kind_of(r) in ("channel", "video")):
        from studio import linkdl
        try:
            linkdl._block_check()
        except linkdl.LinkError as e:
            _upd(sid, error=_one(e), error_code="blocked", until=_block_until(), error_step=sorted(left)[0] if left else "pick")
            raise CAError("blocked", str(e))
    if left & {"pick", "own", "fetch"}:
        from studio import reapchannel as RC
        if RC._free_gb() < RC.MIN_FREE_GB:
            msg = (f"only {RC._free_gb():.1f} GB free on this disk ({RC.MIN_FREE_GB} GB must stay free) - free some space, then press "
                   "Analyze again")
            _upd(sid, error=msg, error_code="disk", error_step="fetch")
            raise CAError("disk", msg)
    args = [sys.executable, "-u", "-m", "app.reaper", "analyze", sid, "--here"] + (["--only", only] if only else []) + (["--again"] if again else [])
    tok = _token()
    env = {k: v for k, v in os.environ.items() if k != "_RONA_LICENSE_OK"}
    env.update(PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **{RUN_ENV: tok})
    log = os.path.join(U.DIR, sid, "research", "analyzer.log")
    a = _an(r) or {}
    if only == "report":                                     # (the report again: no state of its own)
        _spawn(args, log, ROOT, env)
        return view(sid)
    if only == "format":
        post = _post(sid)
        _post_upd(sid, pid=os.getpid(), run=tok, started=time.time(), finished=None, error=None,
                  resumes=int(post.get("resumes") or 0) + (1 if resume else 0), **_sound_cut(post))
        try:
            p = _spawn(args, log, ROOT, env)
        except OSError:
            _post_upd(sid, pid=None, finished=time.time())
            raise
        _post_upd(sid, pid=getattr(p, "pid", None))
        return view(sid)
    keep = {k: a.get(k) for k in ("state", "pid", "run", "started", "finished", "error", "error_code", "error_step", "until", "step",
                                   "plan", "done", "w")}
    plan = plan_of(r)
    _upd(sid, state="analyzing", pid=os.getpid(), run=tok, starting=time.time(), started=time.time(), finished=None, error=None,
         error_code=None, error_step=None, until=None, wait=None, step=None, plan=plan, done=[], w=_weights(sid, plan, r),
         log="research/analyzer.log", resumes=int(a.get("resumes") or 0) + (1 if resume else 0),
         detail="The Channel Analyzer is studying the channel")   # (written BEFORE the spawn: a 2nd click sees it is running)
    try:
        p = _spawn(args, log, ROOT, env)
    except OSError as e:                                     # (nothing runs: the card says why, Analyze again works)
        _upd(sid, **dict(keep, state=keep.get("state") or "new", pid=None, run=None, starting=None,
                         error=_one(f"Step 1 could not start: {e}")[:300], error_code="failed"))
        raise CAError("failed", f"step 1 could not start on this PC ({e})")
    _upd(sid, pid=getattr(p, "pid", None), starting=None)
    return view(sid)


def resume_dead():
    """the studio (re)starts: a runner that died mid-run (a PC restart) carries on by itself, at most RESUMES_MAX times; one that
    died AFTER the report (their sound / script format - critic of V5: nothing ever came back) is finished: a sound pass it was in
    is "interrupted", their script format's request made / written (`analyze <id> --here --only format`) -> the ids"""
    out = []
    if os.environ.get("RONA_NO_ANALYZER_RESUME") or not os.path.isdir(U.DIR):
        return out
    for sid in sorted(os.listdir(U.DIR)):
        r = _read(sid)
        a = _an(r)
        if not a:
            continue
        if a.get("state") == "analyzing" and state_of(r) == "stopped" and int(a.get("resumes") or 0) < RESUMES_MAX:
            with contextlib.suppress(CAError, OSError):
                start(sid, resume=True)
                out.append(sid)
            continue
        post = _post(sid)
        if a.get("state") != "analyzed" or not post.get("pid") or post.get("finished") or _post_alive(post):
            continue
        if (post.get("sound") or {}).get("state") in ("todo", "running"):
            _post_upd(sid, sound={"state": "off", "why": "interrupted"})
        st = script_state(r)[0]
        if (st == "none" or (st == "waiting" and _auto_ok())) and kind_of(r) in ("channel", "video") \
                and int(post.get("resumes") or 0) < RESUMES_MAX:
            with contextlib.suppress(CAError, OSError):
                start(sid, only="format", resume=True)
                out.append(sid)
                continue
        _post_upd(sid, pid=None, finished=time.time())
    return out


def new_analysis(r, auto_name=False):
    """request.json "analysis" (state new) on a request - a new one, or an old waiting one opted in (critic of V5: its card's Analyze
    first): an old one-video YouTube link request becomes the channel request of that video (its ref/ref.mp4 is cut, never fetched
    again); an old channel request keeps its picks (picked_for = what it was picked for)"""
    from studio import reapchannel as RC
    r = U.read(r["id"])
    if _an(r):
        return r
    a = {"v": V, "state": "new", "created": time.time(), "auto_name": bool(auto_name)}
    if not r.get("channel") and r.get("url") and _is_yt(r["url"]):
        ok, _msg = RC.ref_check(r["url"])
        if ok:
            r["channel"] = {"url": ok, "n": 3, "kind": None}
            a["migrated"] = True
    c = r.get("channel") if isinstance(r.get("channel"), dict) else None
    if c and _live(RC._cj(r["id"])):
        a["picked_for"] = [c.get("n"), c.get("kind")]
        a["migrated"] = True
    r["analysis"] = a
    U.write(r)
    return r


def _other_flow(r):
    """a request with its own documented flow the analyzer never takes over: NICHE MATCH (app.reaper from-style: a catalog style
    + the member's niche links, a HOME video waits on it), GTA 6 Farm's Add my style (from-style too)"""
    from studio import effort as EF
    return EF.is_niche(r) or bool(r.get("base_style") or r.get("niche_refs") or r.get("for_request"))


def opt_in_ok(r):
    """an old request the card's "Analyze first (recommended)" may opt in: a catalog request, not finished, waiting or error, not
    a NICHE MATCH / GTA 6 one (critic of V5), with no pick / fetch / analyze running for it now"""
    from app import reaper as R
    return bool(r) and not _an(r) and _reapable(r) and not R._finished(r) and r.get("status") in ("waiting", "error") \
        and r.get("format") not in ("headcast", "stickman", "doc3d", "shortstyle") and not _other_flow(r) and not _lock_info(r["id"])


def opt_in_start(sid, only=None):
    """an old request's Analyze first (recommended): opted in (new_analysis) and step 1 started - or, when it does not start (a
    refusal, the runner could not be launched), left EXACTLY as it was (critic of V5: it stayed opted in, gated, with no way to
    start from its card) -> view()"""
    before = U.read(sid)
    new_analysis(before)
    try:
        return start(sid, only=only)
    except BaseException:
        r = U.read(sid)
        if (_an(r) or {}).get("state") in ("new", None, "stopped") and not _lock_info(sid):
            U.write(before)
        raise


def link_key(url):
    """one key per thing a link names (critic of V5: @handle, youtube.com/@handle/videos and youtu.be/ID vs watch?v=ID made a 2nd
    request each, downloaded again): a YouTube video = "v:<id>"; a channel = "c:<@handle | UC id | c/name | user/name>" (lower
    case, /videos /featured /shorts /streams dropped; a bare @handle = youtube.com/@handle); another site = its host + path (no
    query: tracking parameters)"""
    u = str(url or "").strip()
    if not u:
        return ""
    m = re.fullmatch(r"(@[\w.\-]{2,100})|(UC[A-Za-z0-9_-]{22})", u)
    if m:
        return "c:" + (m.group(1).lower() if m.group(1) else m.group(2))
    full = u if "://" in u else "https://" + u
    from urllib.parse import urlparse
    try:
        pu = urlparse(full)
    except ValueError:
        return u.lower()
    host = (pu.hostname or "").lower()
    if _is_yt(full):
        from studio import reapchannel as RC
        v = re.search(RC.VID_RX, full)
        if v and not re.search(RC.CHAN_RX, full):
            return "v:" + v.group(1)
        c = re.search(r"youtube\.com/(?:channel/(UC[A-Za-z0-9_-]{22})|(@[^/?#]+)|c/([^/?#]+)|user/([^/?#]+))", full)
        if c:
            if c.group(1):
                return "c:" + c.group(1)
            if c.group(2):
                return "c:" + c.group(2).lower()
            return ("c:c/" + c.group(3).lower()) if c.group(3) else ("c:user/" + c.group(4).lower())
    return host.removeprefix("www.").removeprefix("m.") + (pu.path or "/").rstrip("/")


def open_request(url):
    """the newest request for this link that the Channel Analyzer should reuse (never a 2nd download of the same channel or video):
    an open analysis (any state but finished), else an old waiting catalog request (opted in by the caller) - a finished style, a
    request being reaped / in error / of another studio, a NICHE MATCH: None (a new request then). Matched by link_key()"""
    want = link_key(url)
    best = None
    if not want or not os.path.isdir(U.DIR):
        return None
    for sid in os.listdir(U.DIR):
        r = _read(sid)
        if not r:
            continue
        c = r.get("channel")
        urls = {c.get("url") if isinstance(c, dict) else c, r.get("url"), (r.get("source") or {}).get("url")}
        if want not in {link_key(x) for x in urls if x}:
            continue
        if not _reapable(r) or _other_flow(r):
            continue
        from app import reaper as R
        if R._finished(r) or (not _an(r) and r.get("status") != "waiting") or state_of(r) in ("done", "reaping"):
            continue
        if best is None or (r.get("created") or 0) > (best.get("created") or 0):
            best = r
    return best


def remove(sid):
    """the card's Remove (a stopped analysis that never got its report - a mistyped channel, a channel with no usable video):
    user_styles/<id>/ deleted -> its name; CAError when it is anything else (analysed, being reaped, finished, running)"""
    r = _read(sid)
    if not r or _an(r) is None:
        raise CAError("unknown", f"no Channel Analyzer request {sid}")
    s = state_of(r)
    if s not in ("new", "stopped") or _lock_info(sid) or r.get("status") in ("running", "ready") or (r.get("status") == "downloading"
                                                                                                   and U.download_alive(sid)):
        raise CAError("running" if s in ("analyzing", "reaping") else "finished" if s == "done" else "not_done",
                      "only an analysis that stopped before its report can be removed")
    shutil.rmtree(_home(sid))
    return r.get("name") or sid


# ------------------------------------------------------------------ the console
def _opt(a, flag, default=None):
    if flag in a:
        i = a.index(flag)
        v = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
        return v
    return default


def _flag(a, flag):
    if flag in a:
        a.remove(flag)
        return True
    return False


def _print_report(sid):
    r = _read(sid)
    s = state_of(r)
    a = _an(r) or {}
    plan, done = a.get("plan") or plan_of(r), a.get("done") or []
    print(f"{sid} \"{r.get('name')}\": {s.upper() if s else 'NOT A CHANNEL ANALYZER REQUEST'}")
    if s == "analyzing":
        k = a.get("step") or (plan[min(len(plan), len(done) + 1) - 1] if plan else "")
        print(f"  step {min(len(plan), len(done) + 1)} of {len(plan)}: {STEP_WORDS.get(k, k)} - about {eta_min(sid)} min left"
              + (f" (waiting for {a['wait']})" if a.get("wait") else ""))
        return 3
    if s in ("stopped", "new"):
        if s == "stopped":
            print(f"  it stopped at {a.get('error_step') or '?'}: {a.get('error') or 'the PC or the studio restarted while it ran'}")
            if a.get("error_code") in RETRY_NOT:
                print("  analyzing it again cannot help: ask the member for another channel (or one of their videos as an upload)")
            elif _until(a):
                print(f"  YouTube rests this PC until {_hm(_until(a))}: python -m app.reaper analyze {sid} carries on after that")
            else:
                print(f"  python -m app.reaper analyze {sid} carries on (what is on disk is kept)")
            log = _home(sid, "research", "analyzer.log")
            with contextlib.suppress(OSError):
                with open(log, encoding="utf-8", errors="replace") as f:
                    tail = [x.rstrip() for x in f.readlines()[-5:]]
                print("  last log lines:\n" + "\n".join(f"    {x}" for x in tail))
        else:
            print(f"  not analyzed yet: python -m app.reaper analyze {sid}")
        return 1
    if s in ("analyzed", "reaping", "error", "done"):
        rep = _j(_home(sid, "research", "REPORT.json")) or report(sid)
        print("CHAT:")
        for x in chat_lines(rep, r):
            print(f"  {x}")
        print(f"report: user_styles/{sid}/research/REPORT.md\npage: {PAGE.format(id=sid)}")
        if s == "analyzed":
            print(f"next: the member presses Reap this style (or says reap my style {sid})")
        return 0
    return 2


def _wait(sid):
    t0, seen = time.time(), None
    while time.time() - t0 < WAIT_S:
        r = _read(sid)
        s = state_of(r)
        a = _an(r) or {}
        d = tuple(a.get("done") or [])
        if d != seen:
            for k in d[len(seen or ()):]:
                print(f"[report] done: {k} ({(a.get('timing') or {}).get(k, '?')} s)", flush=True)
            seen = d
        if s != "analyzing":
            return _print_report(sid)
        time.sleep(5)
    _print_report(sid)
    return 3


def cli(argv):
    """python -m app.reaper analyze | report | save-format ... -> the exit code"""
    a = list(argv)
    cmd = a.pop(0)
    if cmd == "report":
        wait = _flag(a, "--wait")
        if not a or not _read(a[0]):
            print("usage: python -m app.reaper report <id> [--wait]   (ids: python -m app.reaper list)")
            return 2
        return _wait(a[0]) if wait else _print_report(a[0])
    if cmd == "save-format":
        if not a:
            print("usage: python -m app.reaper save-format <id>")
            return 2
        try:
            o = save_format(a[0])
        except CAError as e:
            print(f"[format] not saved: {e}")
            return 2
        print(f"[format] saved: {o['name']} ({o['cid']}) is in the member's Script Reaper formats (/ideation#scripts)")
        return 0
    n = _opt(a, "--n")
    kind = _opt(a, "--kind")
    name = _opt(a, "--name")
    niche = _opt(a, "--niche")
    only = _opt(a, "--only")
    here, again = _flag(a, "--here"), _flag(a, "--again")
    if not a:
        print(__doc__)
        return 2
    if kind and kind not in ("long", "short"):
        print("--kind long|short")
        return 2
    if only and only not in ("format", "report"):
        print("--only format|report")
        return 2
    try:
        n = max(2, min(30, int(n))) if n else None
    except ValueError:
        print("--n needs a number (2-30)")
        return 2
    ref = a[0]
    r = _read(ref)
    if r is None:
        from studio import reapchannel as RC
        ok, msg = RC.ref_check(ref)
        if msg:
            print(f"[analyze] {msg} (a TikTok / Instagram link or a file: the Video Reaper tab)")
            return 2
        r = open_request(ok)
        opt = False
        if r:
            print(f"[analyze] using the request already made for this link: {r['id']}")
            opt = not _an(r)
        else:
            handle = (re.search(r"@([\w.\-]+)", ok) or [None, None])[1]
            nm = name or (f"{handle} style" if handle else "Channel style")
            r = U.new_request(nm, niche or "", f"Channel Analyzer: {ok}", [])
            r["channel"] = {"url": ok, "n": n or 3, "kind": kind}
            r["analysis"] = {"v": V, "state": "new", "created": time.time(), "auto_name": not name}
            U.write(r)
            print(f"[analyze] new Video Reaper request {r['id']}")
    else:
        opt = False
        if not _an(r):
            if here and only:
                pass
            elif opt_in_ok(r):
                opt = True                                   # (opted in only once step 1 really starts: opt_in_start)
            else:
                print(f"[analyze] {ref} is not a request the Channel Analyzer analyzes now ({r.get('status')}"
                      + (", finished" if r.get("status") == "ready" else "") + ") - python -m app.reaper show " + ref)
                return 2
    sid = r["id"]
    r = U.read(sid)
    s = state_of(r)
    c = r.get("channel") if isinstance(r.get("channel"), dict) else None
    other = c is not None and bool((n and n != c.get("n")) or (kind and kind != c.get("kind")))
    was = f"{c.get('n') if c else '?'} video(s), {(c or {}).get('kind') or 'the kind its link says'}"
    if other and s == "analyzing":                           # (critic of V5: --n / --kind were written, the old report printed)
        print(f"[analyze] {sid} is being analysed now ({was}) - wait for it (python -m app.reaper report {sid} --wait), then run "
              f"this again: it analyses it again with the new number")
        return 2
    if other and s in ("reaping", "done"):
        print(f"[analyze] {sid} is {'being reaped by Claude' if s == 'reaping' else 'a finished style'} ({was}) - its videos stay; a new "
              f"analysis of that channel: python -m app.reaper analyze <its link> --name \"<another name>\"")
        return 2
    if other and s in ("analyzed", "error") and not again:
        print(f"[analyze] {sid} was analysed with {was} - analysing it again with {n or (c or {}).get('n')} video(s), "
              f"{kind or (c or {}).get('kind') or 'the kind its link says'} (what is on disk is kept)")
        again = True
    if n or kind or niche or name:
        c = r.get("channel") if isinstance(r.get("channel"), dict) else None
        if c and n:
            c["n"] = n
        if c and kind:
            c["kind"] = kind
        if niche:
            r["niche"] = niche[:80]
        if name and (_an(r) or {}).get("auto_name"):
            r["name"] = name[:40]; r["analysis"]["auto_name"] = False
        U.write(r)
    s = state_of(U.read(sid))
    if s in ("analyzed", "reaping", "error", "done") and not again and not only:
        return _print_report(sid)
    if here:
        before = U.read(sid)
        if opt:
            new_analysis(before)
        rc = run(sid, only=only, again=again)
        if opt and rc == 2:
            U.write(before)                                  # (refused: the old request stays exactly as it was)
        return rc
    try:
        v = opt_in_start(sid, only=only) if opt else start(sid, only=only, again=again)
    except CAError as e:
        print(f"[analyze] not started ({e.code}): {e}")
        return 2
    r = U.read(sid)
    print(f"[analyze] {sid} \"{r.get('name')}\": step 1 runs on its own now ({v['state']}) - {plan_words(r)}")
    print(f"  page:  {PAGE.format(id=sid)}\n  watch: python -m app.reaper report {sid} --wait")
    return 0
