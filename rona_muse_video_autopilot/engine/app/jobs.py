# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Pipeline runner for the web app: audio -> transcript -> plan -> footage -> review -> build -> render -> video.
One heavy job runs at a time. State lives in projects/<slug>/job.json so it survives restarts (resume skips done stages)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, re, shutil, subprocess, sys, threading, time, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
HF_PREFIX = ROOT  # `npm install` in the repo root puts HyperFrames in ./node_modules
PART_CLIPS = 18  # clips per render part (HyperFrames chokes on ~70+ clips in one composition)
STAGES = [("upload", "Voice-over"), ("transcribe", "Transcribe voice"), ("plan", "Plan shots"), ("fetch", "Find footage"),
          ("review", "Footage review"), ("build", "Build scenes"), ("render", "Render video"), ("join", "Finish")]

JOBS = {}                     # id -> job dict
RT = {}                       # id -> runtime (process, events)  (not persisted)
QUEUE = []
LOCK = threading.RLock()
WORKER = {"t": None}


# ------------------------------------------------------------------ helpers
NO_WINDOW = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}   # creationflags is Windows-only (a Mac raised ValueError)


def kill_tree(p):
    """stop a job's process and everything it started (taskkill on Windows, the process group on a Mac / Linux)"""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        return
    import signal
    try:
        os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            p.kill()
        except OSError:
            pass


def licence_problem(confirm=True):
    """None while this PC's licence is valid, else why not (rona_license.check(): genuine, not expired, not revoked - read from disk
    every time, so a studio left running notices the end of its 32 days or a revocation - plus the check-in service's verdict for
    this PC, rona_license.device_gate). confirm: a failure is read once more 2 s
    later, after the renewal step the gate also runs (a licence being installed right now is rewritten in place)."""
    import rona_license as YL
    why = None
    for i in range(2 if confirm else 1):
        if i:
            time.sleep(2)
            YL.renew()
        try:
            # the check-in service's verdict too (2026-11-09): a member removed from the GitHub repository, a revoked licence
            # or a 3rd computer stops a studio left running within a minute of its check-in (offline=False: never for being offline)
            YL.device_check(YL.check(), background=True, offline=False)   # (a bug in it never stops the studio)
            return None
        except YL.LicenseError as e:
            why = str(e)
        except Exception as e:                          # unreadable / locked / not text: not a valid licence either
            why = f"{UNREADABLE} ({type(e).__name__})"
    return why


UNREADABLE = "the licence file could not be read"       # the watch waits for 3 checks in a row on this one (an antivirus lock passes)
UPDATE = {"g": None}            # the 48-hour update rule's decision for this copy (app/server.py keeps it current; None = unknown)


def update_stopped():
    """does the 48-hour update rule stop this copy now? (unknown = never)"""
    g = UPDATE.get("g")
    return isinstance(g, dict) and g.get("state") == "stopped"


def update_message():
    """the member's words for the stop (their language)"""
    from app.i18n import T
    g = UPDATE.get("g") or {}
    try:
        day = time.strftime("%Y-%m-%d", time.localtime(float(g.get("since"))))
    except (TypeError, ValueError, OverflowError, OSError):
        day = "?"
    return T("update.stop", date=day)


def env(j=None):
    e = dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    e.pop("_RONA_LICENSE_OK", None)                     # every python step checks the licence itself (never "OK" from the studio's start)
    #                                                    (_RONA_UPD_JOB, from os.environ: the studio's pass - a random token renewed while
    #                                                    it is not stopped - lets the steps of a job it admitted pass the console's
    #                                                    update check; never a fixed value anyone could type)
    o = (j or {}).get("options") or {}                 # Autopilot (sound_pass, or any of its requests): its sound pass adds the
    if j and (o.get("sound_pass") or o.get("autopilot") or sfx_off(j)):    # sounds after the render - the engines' own on top doubled
        e["RONA_NO_AUTO_SFX"] = "1"                                         # every moment; "Without sound effects": never the random ones
    extra = []
    for exe in ("ffmpeg", "node"):
        if not shutil.which(exe) and os.name == "nt":          # Windows: winget installs may not be on PATH yet
            hits = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg*\bin")) if exe.startswith("ffmpeg") else [r"C:\Program Files\nodejs"]
            extra += hits
    e["PATH"] = os.pathsep.join(extra + [e.get("PATH", "")])
    return e


def sfx_off(j):
    """the member picked "Without sound effects" on the request form (options.sfx false); old requests (no key) = with"""
    from studio.sounddesign import sfx_value
    return sfx_value(((j or {}).get("options") or {}).get("sfx")) is False


def pdir(j):
    return os.path.join(PROJ, j["slug"])


SAVE_RETRY_S, SAVE_RETRIES = 5.0, 3     # a job.json write that failed (held for 2 s+): tried again this many times, this far apart
_SAVES = {}                             # job.json -> {"n": its saves so far, "tries": retries of the failed one}


def save(j):
    """job.json <- the job (write + rename through studio.jsonio: its own temp file, the rename tried again for ~2 s while the page
    or the console holds job.json - Windows). (2026-11-17) A write that still fails is never dropped silently any more (it gave up
    after 1 s, kept no word of it and left its temp file): it is said in job.log and on the console, its temp removed, and the
    job's newest state is written again SAVE_RETRY_S later (up to SAVE_RETRIES times, none once a newer save landed). Under the
    file's lock with the console's read-modify-writes (studio.jsonio.locked). -> True when it landed"""
    from studio import jsonio as JIO
    with LOCK:
        os.makedirs(pdir(j), exist_ok=True)
        dst = os.path.join(pdir(j), "job.json")
        rec = _SAVES.setdefault(dst, {"n": 0, "tries": 0})
        rec["n"] += 1
        n = rec["n"]
        try:
            with JIO.locked(dst):
                JIO.write_json(dst, {k: v for k, v in j.items()}, indent=1, ensure_ascii=True)   # (the bytes as before: ASCII)
        except OSError as e:
            _save_failed(j, dst, n, e)
            return False
        rec["tries"] = 0
        return True


def _save_failed(j, dst, n, e):
    """a job.json write that failed (under LOCK): said loudly, tried again later with the job's newest state"""
    rec = _SAVES[dst]
    again = rec["tries"] < SAVE_RETRIES
    msg = (f"[save] job.json could not be written ({type(e).__name__}: {str(e)[:200]}) - "
           + (f"the page may show an older state; tried again in {SAVE_RETRY_S:g} s" if again else
              f"gave up after {SAVE_RETRIES} tries: the page shows an older state until the next change of this job"))
    print(f"[jobs] {j.get('slug')}: {msg}", file=sys.stderr, flush=True)
    try:
        log(j, msg)
    except Exception:                                     # noqa: BLE001 - (a folder that refuses job.json may refuse job.log too)
        pass
    if not again:
        rec["tries"] = 0
        return
    rec["tries"] += 1

    def retry():
        with LOCK:
            if _SAVES.get(dst, {}).get("n") == n:        # no newer save came meanwhile: this one is still the newest state
                save(j)
    t = threading.Timer(SAVE_RETRY_S, retry)
    t.daemon = True
    t.start()


def log(j, msg):
    try:                                                  # job.log feeds the page and the bug reports: never a saved Gemini key in it
        from studio import gemkeys                        # (by value - the pool itself prints masks only)
        msg = gemkeys.scrub(msg)
    except Exception:                                     # noqa: BLE001
        pass
    try:                                                  # ... nor the member's RunPod / Vast.ai key (Cloud render)
        from studio import cloudkeys
        msg = cloudkeys.scrub(msg)
    except Exception:                                     # noqa: BLE001
        pass
    line = f"{time.strftime('%H:%M:%S')}  {msg.rstrip()}"
    with open(os.path.join(pdir(j), "job.log"), "a", encoding="utf-8", errors="replace") as f:
        f.write(line + "\n")


def _tt(j, step=None, ev=None, write=False, **kw):
    """(video-time item 13) the video's time table (studio/timetable.py) from the page's pipeline - never what stops a job.
    step + ev: a start / end of a step that keeps no record of its own (the AI check; "*" end: every step this job left open),
    one short line. No step: a stage started / ended - the stage itself is the record (job.json "started" / "ended"), this adds
    the PC's awake clock beside it (a stage the PC slept through is told so; kw: which stage, which edge, started again), and
    write = the table is written again"""
    try:
        from studio import timetable as TT
        if step:
            TT.mark(j["slug"], step, ev, pdir=pdir(j), write=write, **kw)
        else:
            TT.tick(j["slug"], pdir(j), write=write, **kw)
    except Exception:                                     # noqa: BLE001
        pass


_TT_MINE = set()   # (video-time item 13) (job id, stage) this studio started: one left "running" by a studio that stopped runs AGAIN


def tail(j, n=60):
    p = os.path.join(pdir(j), "job.log")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()[-n:]


def stage(j, key, status=None, pct=None, detail=None):
    st = j["stages"][key]
    again = False                                        # (video-time item 13) a stage started AGAIN after a stop - Resume, Autopilot's
    if status == "running":                              # Try again (pending again), a studio restart (still "running" in job.json): its
        again = bool(st.get("started")) and (st.get("status") != "running" or (j.get("id"), key) not in _TT_MINE)   # first start
        _TT_MINE.add((j.get("id"), key))                 # stays below - the time table splits its run here (the wait is no work)
    edge = status in ("done", "error") or (status == "running" and (not st.get("started") or again))   # (this call starts / ends it)
    if status:
        st["status"] = status
        if status == "running" and not st.get("started"):
            st["started"] = time.time()
        if status in ("done", "error"):
            st["ended"] = time.time()
    if pct is not None:
        st["pct"] = pct
    if detail is not None:
        st["detail"] = detail
    j["stage"] = key
    save(j)
    if edge and j.get("status") in ("running", "review", "error"):   # (video-time item 13: a stage of a job that runs started /
        _tt(j, write=status != "running", stage=key, edge=status, again=again or None)   # ended - the table written at its end)


def run_proc(j, args, cwd=ROOT, poll=None, interval=3.0, filt=None, step=None):
    """Run a subprocess, stream its output to the job log, call poll() periodically. Returns exit code.
    step (2026-11-15, bug mwfjey50: a member's finished fetch never closed): the module this `python -m` child runs, when the job
    waits on its end - its environment carries that module's marker (studio.detach marked_env), so it ends right after its work
    (its output in the pipe first, its exit code kept); a studio.fetch whose run says it ended but whose process lives on is ended
    after the grace and counts as the exit code its run gives that end (studio.review FetchWatch: "done" 0, no download lane 5 -
    s_fetch's stale-logins message -, an error 1)"""
    e, fw, t0 = env(j), None, time.time()
    if step:
        from studio import detach
        e = detach.marked_env(step, e)
    p = subprocess.Popen(args, cwd=cwd, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", **NO_WINDOW)
    RT[j["id"]]["proc"] = p
    if step == "studio.fetch":                         # (its run file: projects/<slug>/fetch_run.json in the folder it runs in)
        try:
            from studio import review as RV
            fw = RV.FetchWatch(p, j["slug"], root=cwd, say=lambda m: log(j, "[fetch] " + m), t0=t0)
        except Exception:                              # noqa: BLE001 - (the watch never stops the step: without it, as before)
            fw = None

    def pump():
        for line in p.stdout:
            line = line.rstrip()
            if line and (filt is None or filt(line)):   # (2026-12-02 review: the brain's / the planner's one-line decisions -
                log(j, line[:600] if line.startswith(("[brain]", "[plan]")) else line[:300])   # THE BALANCE's - kept whole)
    t = threading.Thread(target=pump, daemon=True); t.start()
    while p.poll() is None:
        if j.get("cancel"):
            kill_tree(p)
            raise Cancelled()
        if poll:
            try:
                poll()
            except Exception:
                pass
        rc = fw.check() if fw else None
        if rc is not None:                             # (ended with its tree: the rest of its output is read first)
            t.join(2)
            return rc
        time.sleep(interval)
    t.join(2)
    return p.returncode


class Cancelled(Exception):
    pass


def py(*a):
    return [sys.executable, "-u", *a]


def load_json(p, default=None):
    """the file's JSON, or default (missing / broken). (2026-11-17) studio.jsonio: on Windows a read that meets a rewrite of job.json
    (the job thread, the console) is read again (~0.4 s) - it read as "no such job" for a poll"""
    from studio import jsonio as JIO
    return JIO.read_json(p, default)


# ------------------------------------------------------------------ stages
def s_transcribe(j):
    words = os.path.join(pdir(j), "words.json")
    if os.path.exists(words):
        return
    t0 = time.time()
    audio = os.path.join(pdir(j), j["audio"])
    dur = j.get("audio_seconds") or 600
    est = max(60, dur * 0.65)                       # CPU WhisperX: roughly 0.65x real time on this PC

    def poll():
        el = time.time() - t0
        stage(j, "transcribe", pct=min(95, int(100 * el / est)), detail=f"{int(el // 60)}m{int(el % 60):02d}s elapsed (CPU, about {int(est // 60)} min expected)")
    rc = run_proc(j, py("-m", "studio.transcribe", audio, j["slug"]), poll=poll,
                  filt=lambda l: "[transcribe]" in l or "rror" in l)
    if rc or not os.path.exists(words):
        raise RuntimeError("Transcription failed (see log)")


def _reaper_on(j):
    """(RI 2b, BETA) the page's tick asked Rona Studio to build this video's style and the feature is on for this PC"""
    if (j.get("options") or {}).get("compose") is not True:
        return False
    try:
        from studio import flags as FL
        return bool(FL.reaper_style())
    except Exception:                                # noqa: BLE001
        return False


def _reaper_refused(j):
    """(RI 2b) the composer's own refusal for this video (a commentary style, rules with no animations, a drawn niche ...) -> its
    line, or "" (it may build: a niche named, or none yet)"""
    try:
        from studio import composer as CP
        g = CP.guard(j["slug"], j)
        return g["line"] if g and g.get("code") != "no_niche" else ""
    except Exception as e:                           # noqa: BLE001
        return f"Rona Studio could not check this video ({type(e).__name__})"


def study_start(j):
    """(RI 2b, BETA) the tick: this video's niche study as its own process, right after preflight (--find: the tick names the
    niche) - never once plan.json exists (a Resume at fetch / render), never for a video the composer refuses; refused quietly (one
    log line in words) while YouTube rests, the disk is low or nothing knows the niche; a fresh study of the niche: nothing runs"""
    if not _reaper_on(j) or os.path.exists(os.path.join(pdir(j), "plan.json")) or _reaper_refused(j):
        return
    try:
        from studio import nichestudy as NS
        NS.start(j["slug"], job=j, find=True)
    except Exception as e:                           # noqa: BLE001 - (NS.NSError or any other: the video goes on, from its script)
        if getattr(e, "code", None) in ("nothing", "no_niche"):   # (2026-11-27 review: no niche known - one plain line, never the
            log(j, "[study] no niche known on this PC - no niche study")   #  console's question or its --niche words)
            return
        log(j, f"[study] the niche study did not start: {str(e)[:200] or type(e).__name__} - the style is built from the script")


def lanes_start(j):
    """(the owner's decision, 2026-11-28 - handoffs/2026-11-22-video-time.md item 1) the video starts: the saved download proxies are
    tested in the background now (studio.lanecheck - locked until its real run: RONA_LANE_TEST; never in the way of the voice-over,
    the video is never held); a lane that failed its last test (any test - the box's own Test too) is said in the log here, on the
    card and in the bell by itself; no proxy at all: the time 2 download lanes would save on this video (j["lanes_tip"]: its card -
    said once a video). Never for another desk's job, nor once the footage step is done (a Resume past it); an Autopilot render (its
    voice-over made already) still has its footage ahead"""
    if j.get("kind") or ((j.get("stages") or {}).get("fetch") or {}).get("status") == "done":
        return
    try:
        from studio import lanecheck as LC
        r = LC.at_start(f"page video {j.get('slug')}", job=j, secs=LC.secs_of(pdir(j), j),
                        style=(j.get("options") or {}).get("style"))
        for ln in r["log"]:
            log(j, "[lanes] " + ln)
        if r["tip"] is not None and r["tip"] != j.get("lanes_tip"):
            j["lanes_tip"] = r["tip"]
            save(j)
    except Exception:                                # noqa: BLE001 - never stops the video
        pass


def compose_style(j):
    """(RI 2b, BETA) the tick, before the plan: wait for this video's niche study (at most nichestudy.ANSWER_MAX_MIN from the job's
    start; the card says "Studying your niche: about N min left"), then composer.ensure -> its change applied to this job and saved
    here. Any failure: one log line, the chosen style is kept"""
    if not _reaper_on(j):
        return
    why = _reaper_refused(j)
    if why:
        log(j, f"[composer] no Reaper style for this video: {why}")
        return
    waited = False
    try:
        from studio import nichestudy as NS, composer as CP
        t0 = min([float(v.get("started")) for v in (j.get("stages") or {}).values()
                  if isinstance(v, dict) and isinstance(v.get("started"), (int, float))] or [time.time()])
        while not j.get("cancel") and time.time() - t0 < NS.ANSWER_MAX_MIN * 60:
            s = NS.state(j["slug"], job=j)
            if s.get("state") != "running":
                break
            stage(j, "plan", detail=f"Studying your niche: about {s.get('eta_min') or 1} min left")   # (stage() saves the job)
            waited = True
            time.sleep(10)
        if j.get("cancel"):
            raise Cancelled()                        # (a cancel never builds a style)
        ch = CP.ensure(j["slug"], job=j, log=lambda m: log(j, m))
        if ch:
            CP.apply_to(j["options"], ch)
            save(j)
    except Cancelled:
        raise
    except Exception as e:                           # noqa: BLE001 - the video goes on in its chosen style
        log(j, f"[composer] no Reaper style ({type(e).__name__}: {str(e)[:160]}) - " +
            ("the chosen style is kept" if (j.get("options") or {}).get("style") else "it is planned with no style"))
    finally:
        if waited:
            stage(j, "plan", detail="")              # (the card never keeps "Studying your niche")


BRAIN_KEYS = ("image_first", "image_first_by", "image_first_why")   # what the brain records in job.json while the planner runs
#                                                                     (+ "balance": THE BALANCE's decision, its switch on - brain_kept)


def brain_kept(j):
    """(2026-12-02, Channel Autopilot's videos get more photos too - studio/brain.py) the planner's own process records the brain's
    decision in job.json (options image_first + image_first_by "brain" + image_first_why); this job's next save writes it from MEMORY
    (save(): the whole dict), which would wipe that record - so it is copied into memory first, never over a choice memory holds (the
    member's own). -> the card's plain words for it ("" = nothing the brain turned on)"""
    try:
        disk = load_json(os.path.join(pdir(j), "job.json"), {}) or {}
    except Exception:                                    # noqa: BLE001 - (unreadable: the card says the shots only)
        return ""
    do = disk.get("options") if isinstance(disk.get("options"), dict) else {}
    o = j.setdefault("options", {})
    if do.get("image_first") is True and do.get("image_first_by") == "brain" and "image_first" not in o:
        o.update({k: do[k] for k in BRAIN_KEYS if k in do})
    if isinstance(do.get("balance"), dict) and not isinstance(o.get("balance"), dict):   # (THE BALANCE, its switch on - studio/brain.py:
        o["balance"] = do["balance"]                                                     #  the decision the planner recorded)
    try:                                                 # (the same words as the console's planners - studio.brain card_words: the
        from studio import brain as _BR                  #  plan's own balance - what its post-pass made - else more photos)
        return _BR.card_words(j, load_json(os.path.join(pdir(j), "plan.json"), {}) or {})
    except Exception:                                    # noqa: BLE001 - (the card says the shots only)
        return ""


def _mix_first(j):
    """(2026-12-04, THE MIX - studio/mix.py) a video this page finished: when the studio's automatic mix made it and it is the
    member's first such video, its one note is claimed (.mix.json "told"; app.status done does the same for the console's videos)
    and its card in My videos shows it until they saw it (app/mix_api.py). Never a reason for a finished video to fail"""
    try:
        from studio import mix as _MX
        _MX.claim_first(j["slug"], (load_json(os.path.join(pdir(j), "plan.json"), {}) or {}).get("balance"),
                        bool((j.get("options") or {}).get("sample")), "page", PROJ)
    except Exception:                                    # noqa: BLE001 - (a note, never an error of the video)
        pass


def s_plan(j):
    pd, o = pdir(j), j["options"]
    from studio import replan as RP                  # (video-time item 9, 2026-12-05) a WEAK Gemini plan planned again by Claude's planner
    RP.restore_if_broken(j, pd, log=lambda m: log(j, m))   # agents - LOCKED (RONA_REPLAN_WEAK). First: a re-plan cut off mid-write left
    had = os.path.exists(os.path.join(pd, "plan.json"))    # a broken plan.json -> Gemini's copy back over it
    due = RP.resume_due(j, pd, log=lambda m: log(j, m)) if had else None   # (a re-plan this studio left "running": "run" = once more,
    if had and not due:                              #  "closed" = its end goes on the card below; None = nothing of this: as today)
        return
    agents_already = False
    if not had:
        j.pop("replan", None)                        # (item 9) a fresh Gemini plan is a fresh decision: an older run's record never counts
        compose_style(j)                             # (RI 2b, BETA: the page's tick only - nothing else changes)
        if o.get("autopilot"):                       # (2026-11-15 check) an Autopilot video in a member's style from a drawn channel nobody
            from studio import reapchannel as RC     # decided: never planned b-roll first here (stock footage in every scene). Autopilot
            why = RC.drawn_page_why(o.get("style"))  # hands such a video to the Claude console; one queued before the style was measured
            if why:                                  # stops here with the reason (Try again goes to the console)
                raise RuntimeError(f"{why} - this video is not planned with stock footage: Try again hands it to the Claude console")
        code = (f"from studio.plan_gemini import make_plan; make_plan({j['slug']!r}, accent={o['accent']!r}, captions={o['captions']!r}, "
                f"style={o.get('style')!r}, channel={o.get('channel') or None!r})")
        rc = run_proc(j, py("-c", code))             # Gemini first: a 10-min video's plan in ~4 min (Claude planner agents: 32-43 min)
        if rc or not os.path.exists(os.path.join(pdir(j), "plan.json")):
            from studio import headless
            if headless.available():                 # no Gemini (no key / quota used up): the member's own Claude plans it instead
                log(j, "[plan] Gemini could not plan it - Claude plans the shots instead: one planner agent per part, all at once (headless claude)")
                rc = run_proc(j, py("-m", "studio.plan_agents", "run", j["slug"]))
                agents_already = True                # (a plan the agents made from scratch is never planned again below)
        if rc or not os.path.exists(os.path.join(pdir(j), "plan.json")):
            raise RuntimeError("Planning failed (Gemini unavailable or quota used up - see log)")
    plan = load_json(os.path.join(pd, "plan.json"))
    if due == "closed" and not (isinstance(plan, dict) and plan.get("shots")):   # (a closed re-plan over a plan.json that does not
        return                                       #  read and no copy to go back to: as today - the fetch says what is wrong)
    look = brain_kept(j)                             # (2026-12-02) the brain's record kept through this save + said on the card
    code, why, said = "ok", "", ""
    if due == "closed":                              # (item 9) a restart closed the re-plan it had cut off (used / cut): the card's
        said = RP.card_closed(j)                     #  detail still says "Claude re-plans it" - its end goes there now
    elif not agents_already:
        code, why = RP.decide(j, plan, pd)           # (item 9) the plan check's verdict: re-plan, or why not
        if due == "run" and code != "run":           # (resume_due said once more, the ladder says no: the record is closed - never
            RP.close(j, code)                        #  left "running" to say "once more" at every later start of this job)
    if code not in ("ok", "run"):
        log(j, "[plan] " + RP.line(code, why))
    if code == "run" and not RP.begin(j, pd, why, plan["quality"], log=lambda m: log(j, m)):   # job.json "replan" running + Gemini's
        code = "no_copy"                             # plan copied to plan_parts/ (never moved) - no copy written: no re-plan either
    if code == "run":
        log(j, "[plan] " + RP.line("run", why))      # (said once the copy is there: never a re-plan announced that does not come)
        stage(j, "plan", detail=RP.card_running(why))   # (saved: the state is on disk before the agents start)
        try:
            rc = run_proc(j, py("-m", "studio.plan_agents", "run", j["slug"], "--keep-subject"))   # Gemini's subject kept: no 2nd call
        except Cancelled:
            RP.cancelled(j, pd, log=lambda m: log(j, m)); raise
        said = RP.settle(j, pd, rc, plan, log=lambda m: log(j, m))   # the agents' plan when it is better, else Gemini's copy back
        plan = load_json(os.path.join(pd, "plan.json")) or plan   # (the card's count from the plan on disk; a broken one: Gemini's)
        look = brain_kept(j) or look                 # (the card's words from the plan that landed)
    elif code == "no_headless":
        said = RP.card_done(code, why)               # (locked / a skip: the card as today - the job.log line above says why)
    stage(j, "plan", detail=f"{len(plan['shots'])} shots" + (f" - {said}" if said else "") + (f" - {look}" if look else ""))
    if (o.get("ai_broll") or 0) and not j.get("kind"):  # AI images in some B-roll (beta): pick the shots + write the Arena prompts
        try:
            from studio import aibroll
            n = len(aibroll.pick(j["slug"])["picked"])
            log(j, f"[plan] AI images (beta): {n} shots picked - the prompts are on the page (My videos -> AI images)")
        except Exception as e:                           # noqa: BLE001 - the video is made with real footage anyway
            log(j, f"[plan] AI images (beta) not picked: {e}")


def n_shots(j):
    plan = load_json(os.path.join(pdir(j), "plan.json"), {"shots": []})
    return len([s for s in plan["shots"] if s["kind"] != "card"])


def redo_done(pd, reg, redo, t0, before=None):
    """how many of a redo's shots are FINISHED: sources.json (written after each shot ends) holds a new entry for them - another
    entry than before the redo (before: their entries then), or a file newer than the redo's start. Counting '[fetch] shot N' lines counted shots STARTED: with several download lanes
    every lane's shot showed at once ('replacing clip 3/3' before one was done)."""
    n = 0
    for i in redo:
        e = reg.get(str(i)) or {}
        f = os.path.join(pd, e["file"]) if e.get("file") else ""
        if (before is not None and e and e != (before.get(str(i)) or {})) or (f and os.path.exists(f) and os.path.getmtime(f) >= t0):
            n += 1
    return min(n, len(redo))


def _gta6_fill(j, base=0):
    """(V5.1, AI-first gameplay) a page / Autopilot GTA 6 video made from a script, the member's switch on (or the script's own old
    OK): Claude fills its gameplay shots BEFORE place - `python -m studio.gta6 fill <slug> --wait 30` only WAITS (the fill itself
    runs as its own detached process: a cancel here ends only the waiter), 30 minutes at most, then place goes on with what is
    there (a pick that comes in later is used the next time place runs). A failure is logged and never stops the fetch"""
    try:
        sid = (j.get("options") or {}).get("script_id")
        if not sid:
            return
        from studio import gtacue as GC
        if GC.script_mode(sid) not in ("member", "script"):
            return
        from studio import gtafill as GF

        def poll():
            jj = GF.job()
            if jj.get("sid") == sid and jj.get("total"):
                stage(j, "fetch", pct=base, detail=f"Claude is filling the gameplay shots ({jj.get('done') or 0} of {jj.get('total')})")
        stage(j, "fetch", pct=base, detail="Claude is filling the gameplay shots")
        rc = run_proc(j, py("-m", "studio.gta6", "fill", j["slug"], "--wait", "30", "--how", "pipeline"), poll=poll, interval=10.0,
                      filt=lambda l: l.startswith(("[fill]", "[gta6]")) or "rror" in l[:30])
        if rc:
            log(j, f"[fill] the gameplay fill's wait ended with exit {rc} - place goes on with what is there")
    except Cancelled:
        raise
    except Exception as e:                             # noqa: BLE001 - the fill never stops the fetch
        log(j, f"[fill] skipped: {str(e)[:160]}")


FETCH_TAIL = 80                                       # the fetch's last lines kept to name its error (fetch_failed)
_LOCK_RX = re.compile(r"WinError 3[23]\b|being used by another process|in use by another program|utilis\w* par un autre processus"
                      r"|^PermissionError:.*WinError 5\b", re.I)
_YT_RX = re.compile(r"YouTubeBlocked|BotCheck|bot check|not a bot|confirm you.?re not|HTTP Error 4(?:03|29)|Too Many Requests"
                    r"|YouTube (?:was )?skipped|YouTube (?:is )?blocking", re.I)
_TB_SEP = ("Traceback (most recent call last)", "During handling of the above exception", "The above exception was the direct cause")
_RUN_RX = re.compile(r"\[(?!lock\]|team\])[a-z][a-z0-9 _-]*\]")   # the run's own lines: [fetch], [lanes], [gate], [library] ... -
#                                                       never a stop's own tag ([lock]: another fetch runs; [team]: Team mode)


def _fetch_error(lines, how=None):
    """the fetch's own error from its last output lines: its traceback's exception line ("PermissionError: [WinError 32] ...": the
    first line after its last "Traceback" header that names an error) when that traceback is the stop's own - never one thread's
    ("Exception in thread ...": threading's report while the run goes on) nor one the run went on past (a line of the run after
    it, _RUN_RX: the media-lock review, 2026-12-01) - only what came after such a one counts below; else how its run file says it
    ended (how: "error: ..." / "stopped: ..." of THIS run - a fetch that wrote its end but never closed, a SystemExit message); else
    its last line that says error / stopped (never one shot's or one lane's own); else the first line of what it printed after its
    run's last line - a stop before its run file began (the project lock's "[lock] ... is ALREADY RUNNING for ...", a GTA 6 video
    without its pack, Team mode); "" when none does (no output, or the run's own lines only)"""
    lines = [str(l).rstrip() for l in lines if str(l).strip()]
    tb = max((i for i, l in enumerate(lines) if l.startswith(_TB_SEP[0])), default=None)
    if tb is not None:
        top = [i for i in range(tb + 1, len(lines))
               if not lines[i][:1].isspace() and not lines[i].startswith(_TB_SEP) and not _RUN_RX.match(lines[i])]
        named = [i for i in top if re.match(r"[A-Za-z_][\w.]*(?::|$)", lines[i])]
        at = (named or top or [None])[0]
        if at is not None:
            thread = tb > 0 and lines[tb - 1].startswith("Exception in thread ")
            if not thread and not any(_RUN_RX.match(l) for l in lines[at + 1:]):
                return lines[at]
            lines = lines[at + 1:]                     # (one thread's error / one the run went on past: never why it stopped)
    if isinstance(how, str) and how.startswith(("error: ", "stopped: ")):
        return how.split(": ", 1)[1]
    said = [l for l in lines if ("rror" in l or "stopped" in l)        # (never one shot's / one lane's own line: a download that
            and not re.match(r"\[fetch\](?: (?:shot|lane) \d+|\s{2,})", l)]   # failed there is the run going on, not its stop)
    if said:
        return said[-1]
    last = max((i for i, l in enumerate(lines) if _RUN_RX.match(l)), default=-1)
    msg = [l for l in lines[last + 1:] if not l[:1].isspace()      # (a message's own indented lines are its details; a library's
           and not re.match(r"\S.*:\d+: \w*Warning\b", l)]          #  warning printed on the way is no stop)
    return msg[0] if msg else ""


def fetch_failed(j, lines, rc=1, how=None):
    """the footage step's error in the member's words, named from the fetch's OWN last lines (2026-12-01: a clip file the Editor
    window held open stopped a fetch with WinError 32, and the page said "YouTube may be blocking"): a file another program held
    -> that, and how the run carries on (resume_words: the card's own button); a real YouTube block -> the YouTube wording as
    before; anything else -> "The footage step stopped: <its last error line>". how = this run's end in its run file
    (fetch_run.json). (rc 5 = no download lane: s_fetch's own message)"""
    err = _fetch_error(lines, how)
    try:
        from studio import netproxy
        err = netproxy.scrub(err)                      # (a proxy's password in an error never reaches the card)
    except Exception:                                  # noqa: BLE001 - the words stay as they are
        pass
    err = " ".join(err.split())[:220]
    if _LOCK_RX.search(err):
        return ("The footage step stopped: a clip file was in use by another program (the Editor window, a player or an antivirus) - "
                f"{resume_words(j)}: the run carries on from its finished shots")
    if _YT_RX.search(err):
        return "Footage search failed (YouTube may be blocking: see log)"
    if not err:
        return f"The footage step stopped (exit code {rc}) - see the log"
    return f"The footage step stopped: {err}"


def _meaning_pass(j, base=0):
    """(2026-12-07, the grey drain) the lines where the story turns bad, read once a script right before the fetch: studio/meaning.py
    writes meaning.json - one model call with its own time limits, 2.5 minutes for the whole pass, about 3 at the very worst. A
    script already read, a video that can take no grey drain or a script not in English asks nobody. A build never asks: it reads
    the file. Never fails the fetch: an error is one log line and no grey drain in this video; only a cancel goes through.
    (repair 2) A pass that asks nobody leaves job.log and the status as they were: the stage line only when meaning.asks() says a
    model will be asked (the form of the GTA block in s_fetch), and --quiet keeps that pass's own lines off job.log.
    (A14.5c) A child that ended with a code other than 0 and said no line of its own (a stop before its code ran, such as an
    import that fails: its traceback does not pass the filter) gets one line here - never a second one for a pass that said its own"""
    try:
        from studio import flags as FL
        if FL.drain():
            from studio import meaning as MN
            if MN.asks(j["slug"]):
                stage(j, "fetch", pct=base, detail="reading the script for the lines where the story turns bad (once a script)")
            said = []                                  # (A14.5c: the child's own lines that reached job.log)

            def ours(line):
                if line.startswith("[meaning]"):
                    said.append(line)
                    return True
                return False
            rc = run_proc(j, py("-m", "studio.meaning", "run", j["slug"], "--quiet"),   # (run also when nobody is asked: a changed
                          filt=ours)                                                    #  script not in English keeps its own rows)
            if rc and not said:
                log(j, f"[meaning] no tags - the pass stopped (exit code {rc}): no grey drain in this video")
    except Cancelled:
        raise
    except Exception as e:                             # noqa: BLE001 - no tags = no grey drain: the fetch goes on
        log(j, f"[meaning] no tags - {type(e).__name__}: no grey drain in this video")


def s_fetch(j, redo=None, qc=True, base=0, span=90):
    """Progress is mapped to [base, base+span]. First pass uses 0-90, the AI swap phase uses 90-100."""
    if not redo:                                       # (2026-12-07, the grey drain) the lines where the story turns bad, read once
        _meaning_pass(j, base)                         # a script before the fetch (never on a redo)
    if not redo:                                       # GTA 6 Farm: a GTA 6 video gets the official pack's exact moments (and the
        try:                                           # member's own gameplay) on its GTA lines first - fetch then skips those shots
            from studio import gta6
            if gta6.needs_pack(j["slug"]):             # no pack on this PC yet: get it first (it was skipped without a word, and
                stage(j, "fetch", pct=base, detail="downloading the official GTA 6 footage pack (about 1-2 GB, once)")   # every GTA
                run_proc(j, py("-m", "studio.gta6", "pack", "download"),                  # line went to YouTube - 2026-11-09)
                         filt=lambda l: l.startswith("[gta6]") or "rror" in l[:30])
            if gta6.wants(j["slug"]) or gta6.is_request(j["slug"], j.get("title") or ""):
                _gta6_fill(j, base)                    # (V5.1) Claude fills the gameplay shots first (the member's switch) - 30 min at most
            if gta6.wants(j["slug"]):
                stage(j, "fetch", pct=base, detail="placing the official GTA 6 footage on its lines")
                run_proc(j, py("-m", "studio.gta6", "place", j["slug"]),
                         filt=lambda l: l.startswith(("[gta6]", "  shot ")) or "rror" in l[:30])
        except Exception as e:                         # noqa: BLE001 - the normal fetch does every shot then
            log(j, f"[gta6] place skipped: {str(e)[:160]}")
    total, t0 = n_shots(j), time.time()
    reg_p = os.path.join(pdir(j), "sources.json")
    before = {str(i): load_json(reg_p, {}).get(str(i)) for i in redo} if redo else {}
    seen = {"n": 0, "ids": set(), "tail": []}         # tail: the fetch's own last lines, every one (its error is named from them)

    def filt(l):
        tl = seen.get("tail")
        if tl is not None:                             # (2026-12-01: every line, the last FETCH_TAIL - fetch_failed reads them)
            tl.append(l)
            del tl[:-FETCH_TAIL]
        m = re.match(r"\[fetch\] shot (\d+)", l)
        if m:
            seen["ids"].add(m.group(1)); seen["n"] = len(seen["ids"])
        if l.startswith("[fetch] queued: "):           # another video sources footage first (one at a time per PC: joblock)
            seen["wait"] = l[len("[fetch] queued: "):].split(" (")[0]
        elif l.startswith("[fetch]"):
            seen.pop("wait", None)
        return l.startswith(("[fetch]", "[lanes]")) or "OK" in l or "rror" in l[:30]   # [lanes]: which lane a fetch got / gave back

    def poll():
        if seen.get("wait"):
            stage(j, "fetch", detail="waiting its turn: " + seen["wait"].replace(" - this video waits its turn", ""))
        elif redo:
            n = redo_done(pdir(j), load_json(reg_p, {}), redo, t0, before)
            stage(j, "fetch", pct=int(base + span * n / max(len(redo), 1)), detail=f"replacing clip {n}/{len(redo)}")
        else:
            reg = load_json(reg_p, {})
            done = len([k for k, v in reg.items() if v.get("file") or v.get("platform") == "none"])
            stage(j, "fetch", pct=int(span * done / max(total, 1)), detail=f"{done}/{total} shots have footage")
    args = py("-m", "studio.fetch", j["slug"]) + ([",".join(map(str, redo))] if redo else [])
    rc = run_proc(j, args, poll=poll, interval=4, filt=filt, step="studio.fetch")   # (it ends right after its work - 2026-11-15)
    if rc == 5:                                        # studio.fetch's NoLane: every proxy's saved login looked stale before the
        raise RuntimeError("No download lane could reach YouTube: the proxies' saved YouTube logins look stale - refresh them "
                           "(each proxy's box under Download proxies says how; Test all should say \"works\"), then " + resume_words(j))
    if rc:                                             # (2026-12-01) the real cause, from the fetch's own lines - never a guess
        run = load_json(os.path.join(pdir(j), "fetch_run.json"), {})   # (+ how THIS run's file says it ended: its own words)
        st = run.get("started") if isinstance(run, dict) else None
        how = run.get("how") if isinstance(st, (int, float)) and st >= t0 - 2 else None   # (review.FetchWatch's own test)
        raise RuntimeError(fetch_failed(j, seen["tail"], rc, how))
    if not redo:
        poll()
    if qc and not redo and not j.get("qc_done"):
        if j["options"].get("ai_check", True):
            auto_qc(j)
        else:
            redo_empty(j)


def redo_empty(j):
    """the member turned the AI check off: the shots with no footage still get their redo, with new searches (2026-11-23,
    channel-test item 7 - the make-video rule: "a shot with no footage goes straight to the redo list")"""
    j["qc_done"] = True; save(j)
    empty = no_footage(j)
    if empty:
        log(j, f"[qc] {len(empty)} shot(s) the footage search found nothing for go to the redo with new searches: "
               + ",".join(map(str, empty)))
        empty_searches(j, empty)
        s_fetch(j, redo=empty, qc=False, base=92, span=8)


def no_footage(j):
    """the shots the footage search found nothing for -> their ids in plan order: a shot of the footage kinds (never a plan card)
    whose sources.json row has no file on disk - a 'nothing found' row, a website page that never came (2026-11-23, channel-test
    item 7: the owner's first Link video rendered 21 of them as cards showing their footage description - the page's AI check
    redoes only the clips it flags, so they never got the redo the make-video rule gives them: "a shot with no footage goes
    straight to the redo list")"""
    pd = pdir(j)
    reg = load_json(os.path.join(pd, "sources.json"), {}) or {}
    out = []
    for s in (load_json(os.path.join(pd, "plan.json"), {}) or {}).get("shots") or []:
        if not isinstance(s, dict) or s.get("kind") == "card" or "id" not in s:
            continue
        f = (reg.get(str(s["id"])) or {}).get("file")
        if not (f and os.path.exists(os.path.join(pd, f))):
            out.append(s["id"])
    return out


def empty_searches(j, ids):
    """new searches for the shots with NO footage before their redo fetch: the ones a reviewer would write (`review redo --plan-only
    --hard`: studio.review's empty-shot rule - never their exhausted searches reworded with stock words, footage round 3 gap 17),
    each marked a hard miss (a clean library clip / a weak clip may fill it). review redo refusing (a console redo that stopped
    waits, another step holds the plan): their old searches reworded instead (rotate_queries)"""
    rc = run_proc(j, py("-m", "studio.review", "redo", j["slug"], ",".join(map(str, ids)), "--hard", "--plan-only"),
                  filt=lambda l: l.startswith("[review]") or "rror" in l[:30])
    if rc:
        log(j, f"[qc] the shots with no footage keep their old searches, reworded (review redo exit {rc})")
        rotate_queries(j, ids, hard=None)


def rotate_queries(j, ids, hard=None):
    """New search terms for clips that were rejected: same subject, but phrased the way clean b-roll is titled (studio.review
    requery - `review redo` uses the same). Each one's current video is avoided for good (plan.json "avoid": a 2nd redo never
    brings it back) and its miss marked: hard = the ids clearly wrong (a talking head, a logo, text ...) - a clean library clip may
    replace those; a soft one keeps its old clip over generic stock when nothing better comes. hard None (the page's Replace: the
    member rejected them) = all hard."""
    from studio import commentary as CM, joblock, review as RV
    try:
        joblock.guard_plan(j["slug"], "change the shots' searches")
    except SystemExit as e:                             # (in the pipeline thread a SystemExit would end it without a word)
        raise RuntimeError(str(e).strip()) from None
    plan_p = os.path.join(pdir(j), "plan.json"); plan = load_json(plan_p)
    reg = load_json(os.path.join(pdir(j), "sources.json"), {})
    com = CM.for_plan(plan, j["slug"])[0]               # (what the plan decided - never a guess from its queries)
    for s in plan["shots"]:
        if s["id"] in ids:
            RV.requery(s, com, bool(plan.get("archive")))
            RV.avoid_old(s, reg.get(str(s["id"])))
            s["miss"] = "hard" if hard is None or s["id"] in hard else "soft"
    json.dump(plan, open(plan_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


SEVERE = ("talking", "person", "presenter", "face", "vlog", "text", "title", "slate", "disclaimer", "subtitle", "logo",
          "watermark", "banner", "black", "blank", "screen", "slide", "diagram", "unrelated")
# whole words only ("surface" is no face, "personnel" no person, "context" no text, "smokescreen" no screen, the Black Sea no black)
_SEVERE_RE = re.compile(r"\b(" + "|".join(w if w != "black" else r"black(?!\s+sea)" for w in SEVERE) + r")\b", re.I)


def _qc_line(out, key):
    """the JSON of an AI check's last `key` line (QCRESULT / QCHARD / QCMISSING) or None"""
    try:
        return json.loads(next(l for l in reversed(out) if l.startswith(key + " ")).split(" ", 1)[1])
    except Exception:
        return None


def _qc_result(out):
    """an AI check's output lines -> ({id: why} from its last QCRESULT line, or None when there is none; the ids of its QCHARD
    line - the Claude agents' clear misses - or None when it printed none: Gemini)"""
    res = _qc_line(out, "QCRESULT")
    if res is None:
        return None, None
    hard = _qc_line(out, "QCHARD")
    try:
        return res, (None if hard is None else {int(i) for i in hard})
    except (TypeError, ValueError):
        return res, None


def _gemini_qc(j, only=None):
    """the Gemini footage check (only = those shot ids) -> {id: why} or None"""
    code = (f"from studio.qc_gemini import check; import json; print('QCRESULT', json.dumps(check({j['slug']!r}"
            + (f", only={sorted(set(map(int, only)))!r}" if only else "") + ")))")
    out = []
    run_proc(j, py("-c", code), filt=lambda l: (out.append(l) or True) and l.startswith("[qc]"))
    return _qc_result(out)[0]


def auto_qc(j):
    """One AI pass - the member's own Claude when this PC's claude is logged in (studio.review agents: one agent per batch of the
    line check, all at once, no Gemini), else Gemini as before. Replace only the worst offenders (capped at 30% of the clips, at
    least 6) - the rest is for the user's review. Hard (a clean library clip / weak clip may replace it): exactly the agents' own
    QCHARD ids; every Gemini flag (its prompt flags only clear rejects - "loose but plausible matches are FINE"), and the shots of
    batches the agents could not check (QCMISSING: Gemini looks at those). The SEVERE words only rank, as whole words. Every shot
    with NO footage goes to the same redo, first and outside the cap, with the searches a reviewer would write (no_footage +
    empty_searches - 2026-11-23, channel-test item 7: the check looks at clips only, so those were never redone and rendered as
    cards), also when the check gives no result or flags nothing."""
    j["qc_done"] = True; save(j)
    stage(j, "fetch", pct=91, detail="AI is checking the footage...")
    _tt(j, "check", "start")                             # (the time table: the AI check has no record of its own - its start
    from studio import headless                          #  here, its end below; an error / a cancel ends it in pipeline())
    res, hard, gem = None, None, set()
    if headless.available():
        out = []
        run_proc(j, py("-m", "studio.review", "agents", j["slug"]),
                 filt=lambda l: (out.append(l) or True) and l.startswith(("[review]", "[agents]")))
        res, hard = _qc_result(out)
        if res is None:
            log(j, "[qc] the Claude agents gave no result - the Gemini check instead")
        else:
            hard = hard or set()
            left = _qc_line(out, "QCMISSING") or []
            if left:                                     # batches the agents could not check: Gemini looks at their shots
                log(j, f"[qc] {len(left)} shot(s) the Claude agents could not check - the Gemini check for those")
                g = _gemini_qc(j, only=left) or {}
                for i, why in g.items():
                    res.setdefault(str(i), why)
                    gem.add(int(i))
    if res is None:
        res = _gemini_qc(j)
        hard = None                                      # (Gemini: every flag is a clear reject)
    if res is None:
        log(j, "[qc] skipped (no result)")
        res = {}
    _tt(j, "check", "end", write=True, how="done", n=len(res))
    empty = no_footage(j)                                # (item 7: never flagged - the check looks at clips; all of them, first)

    def sev(item):
        i, why = int(item[0]), item[1] or ""
        if hard is not None and (i in hard or i in gem):
            return 0
        return 1 if _SEVERE_RE.search(why) else 2
    ranked = sorted(((i, w) for i, w in res.items() if int(i) not in empty), key=sev)
    cap = max(6, int(0.3 * n_shots(j)))
    ids = [int(i) for i, _ in ranked[:cap]]
    if ranked:
        log(j, f"[qc] AI flagged {len(ranked)} clips; replacing the {len(ids)} worst, the rest are left for your review")
        rotate_queries(j, ids, hard=None if hard is None else {i for i in ids if i in hard or i in gem})
    if empty:
        log(j, f"[qc] {len(empty)} shot(s) the footage search found nothing for go to the redo with new searches: "
               + ",".join(map(str, empty)))
        empty_searches(j, empty)
    if ids or empty:
        s_fetch(j, redo=sorted(set(ids) | set(empty)), qc=False, base=92, span=8)


def s_review(j):
    o = j["options"]
    if o.get("auto_approve"):
        return
    ev = RT[j["id"]]["review"]
    while True:
        ev.clear()
        j["status"] = "review"
        stage(j, "review", status="running", pct=0, detail="Waiting for you: approve the footage")   # (My videos: the card's Approve button)
        while not ev.wait(1.0):
            if j.get("cancel"):
                raise Cancelled()
        action = RT[j["id"]].get("action") or {"type": "approve"}
        if action["type"] == "approve":
            j["status"] = "running"
            return
        if action["type"] == "replace":
            ids = [int(i) for i in action["ids"]]
            rotate_queries(j, ids)
            j["status"] = "running"
            stage(j, "review", detail=f"Replacing {len(ids)} clips...")
            log(j, f"[review] replacing shots {ids}")
            s_fetch(j, redo=ids)


def clean_parts(j):
    for d in glob.glob(os.path.join(PROJ, f"{j['slug']}_p*")):
        link = os.path.join(d, "media")
        if os.path.exists(link):
            subprocess.run(["cmd", "/c", "rmdir", link], capture_output=True)      # junction only, never the target
        shutil.rmtree(d, ignore_errors=True)


def fill_empty(j):
    """(2026-11-23, the owner's yacht video - the hold's first rung, offline) the shots that still have no footage when the page
    builds get a clip of THIS video that shows their line before anything is sliced: `studio.review fill <slug> <ids>` - the rung
    the console runs first too (review hardmiss, the assembly line): the subject's own photo that shows the line (POOL_FILL_MIN),
    else an on-topic clip of this job the picture check scores at FILL_MIN or more for that line - at most 2 uses of one clip
    window, 4 shots per source video, never the shot before's clip; a shot nothing fits keeps no file and hf_build holds the
    picture next to it. A GTA 6 video: none (the gap tier runs at the build). Fill failing is logged - the build goes on"""
    ids = no_footage(j)
    if not ids:
        return
    try:
        from studio import gta6
        if gta6.wants(j["slug"]) or gta6.is_request(j["slug"], j.get("title") or ""):
            return
    except Exception:                                    # noqa: BLE001 - not a GTA 6 video then
        pass
    stage(j, "build", status="running", pct=0, detail=f"giving {len(ids)} shot{'s' if len(ids) != 1 else ''} with no footage a clip of "
                                                      f"this video that shows their line")
    rc = run_proc(j, py("-m", "studio.review", "fill", j["slug"], ",".join(map(str, ids))),
                  filt=lambda l: l.startswith("[fill]") or "rror" in l[:30])
    if rc:
        log(j, f"[fill] the shots with no footage were not given a clip (review fill exit {rc}) - the build goes on: each holds "
               f"the picture next to it")


def s_build(j):
    fill_empty(j)
    clips = n_shots(j)
    parts = max(1, math.ceil(clips / PART_CLIPS))
    j["parts"] = parts
    clean_parts(j)
    stage(j, "build", status="running", pct=0, detail=f"splitting into {parts} part(s)")
    said = []

    def filt(l):                                         # 2026-11-16 (bug mwj48xrg): a voice-over that does not fit its parts is
        if l.startswith("[slice] STOPPED:"):             # refused before any scene is built - its reason goes on the card
            said.append(l[len("[slice] STOPPED:"):].strip())
        return l.startswith("[slice]")
    if run_proc(j, py("-m", "studio.slice", j["slug"], str(parts)), filt=filt):
        raise RuntimeError(said[-1] if said else "Slicing failed")
    try:                                                 # (RI3 SC3 unit 6) the place scenes' maps before any page is built - never
        from studio import scenes as SCN                 # a stop: a scene with no map drops at the page build, its shot keeps its
        place = SCN.has_place(j["slug"])                 # footage (its exit code is not read)
    except Exception:                                    # noqa: BLE001
        place = False
    if place:
        stage(j, "build", pct=0, detail="drawing the place scenes' maps")
        dl = time.time() + SCN.MAPS_BUDGET_S + 120       # (round 3: one stuck render never holds the build - render_parts' bound)

        def _maps_deadline():
            if time.time() > dl:
                kill_tree(RT[j["id"]]["proc"])
        try:
            run_proc(j, py("-m", "studio.scenes", "maps", j["slug"]), poll=_maps_deadline, filt=lambda l: l.startswith("[maps]"))
        except Cancelled:
            raise
        except Exception as e:                           # noqa: BLE001 - (never a stop of the build)
            log(j, f"[maps] the place scenes' maps were not made ({type(e).__name__}) - those scenes drop, their shots keep their footage")
    for k in range(1, parts + 1):
        name = f"{j['slug']}_p{k}"
        stage(j, "build", pct=int(100 * (k - 1) / parts), detail=f"composing scene {k}/{parts} (re-encoding clips, animations)")
        # ("[gta6]": hf_build's creator-clip guard says why it stops - an opt-out after place - else the job said only "Composition
        #  failed for part k", 2026-11-12 review)
        # ("[build] WARNING": every shot with no footage it holds - 2026-11-23 - reaches job.log on the page and Autopilot path)
        if run_proc(j, py("-m", "studio.hf_build", name),
                    filt=lambda l: "[hf_build]" in l or "[gta6]" in l or "rror" in l or l.startswith("[build] WARNING")):
            raise RuntimeError(f"Composition failed for part {k}")
        for f in glob.glob(os.path.join(ROOT, "studio", "hf_scaffold", "*")):
            shutil.copy(f, os.path.join(PROJ, name, "hf"))
    try:                                                 # (2026-11-23) the card gate on the pages just built: never one rendered with
        from studio import cardgate as CG                # a dark text card where footage should be
        v = CG.scan(j["slug"])
    except Exception as e:                               # noqa: BLE001 - the check itself never stops the job; said in ITS log
        log(j, f"[cards] the text-card check did not run ({type(e).__name__}: {str(e)[:160]}) - the pages were NOT checked")
        v = None                                         # (2026-11-24 review: the line reached studio_server.log only)
    if v and v["hard"]:
        raise RuntimeError(CG.message(j["slug"], v))
    stage(j, "build", pct=100)


def resume_words(j):
    """how THIS request carries on after a stop, in words its card keeps true (2026-11-27, the owner's fix: the stops named a Resume
    button no page had - app/server.py resume, index.html vidAgain): a request the studio page makes itself has the Resume button on
    its card; an Autopilot video has Autopilot's own Try again (its card in Autopilot knows whether to keep the plan and footage or
    start over - the page never resumes it behind Autopilot's back); a request made in the chat, or another desk's, has no button:
    Claude carries it on"""
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if o.get("autopilot") or o.get("runner") == "autopilot":
        return "press Try again on its card in Autopilot"
    if o.get("runner") == "claude" or j.get("kind"):
        return "ask Claude to carry on with your video"
    return "press Resume"


def _voice_stop(j, parts, done="nothing was rendered"):
    """2026-11-16 (bug mwj48xrg): the parts' voice slices against the voice-over (studio.render_parts voice_problems) BEFORE any
    HyperFrames render - a job resumed at its render stage renders the slices an earlier build cut (one cut before the fix: another
    moment of the voice-over) - and before the join (s_join, 2026-11-17 review: a job resumed at its Finish stage joined parts
    rendered before the fix unchecked; done = what that step did not do). A wrong one: the build + render stages go back to pending
    (Resume cuts the parts again) and the job stops with the plain reason. The check itself failing never stops the job"""
    try:
        from studio import render_parts as RP
        why = RP.voice_problems(j["slug"], parts, done)
    except Exception:                                            # noqa: BLE001
        why = None
    if why:
        for k in ("build", "render"):
            if k in j.get("stages", {}):
                j["stages"][k].update(status="pending", pct=0, detail="")
        raise RuntimeError(why.replace(f"python -m studio.render_parts {j['slug']}", resume_words(j)))


def _renderer_wait(j):
    """2026-11-23 (the owner's channel-workflow test, item 6): HyperFrames (node_modules) or its headless Chrome is missing - a render
    never fails on it any more: studio.renderer puts it back in the background (npm ci from the lock file, a few minutes - started at
    the latest here, usually by the request's start check before its voice-over) and the render WAITS for it ("waiting: installing
    the renderer"), then goes on by itself. A repair that fails stops the job with its one line (why + the command), never a loop"""
    from studio import renderer as RR
    said = []

    def say(line):
        if not said:
            said.append(line)
            stage(j, "render", status="running", detail=line)
            log(j, "[render] the renderer is missing - " + line)
    why = RR.wait(say=say, cancel=lambda: bool(j.get("cancel")), why=f"render {j.get('slug')}")
    if j.get("cancel"):
        raise Cancelled()
    if why:
        raise RuntimeError(why)
    if said:
        log(j, "[render] the renderer is back - the render goes on")


def s_render(j):
    parts = j["parts"]
    _voice_stop(j, parts)
    if any(not os.path.exists(os.path.join(PROJ, f"{j['slug']}_p{k}", "out", "part.mp4")) for k in range(1, parts + 1)):
        _renderer_wait(j)                                        # (before any HyperFrames render: waits for a running repair)
    npx = (shutil.which("npx.cmd") or "npx.cmd") if os.name == "nt" else (shutil.which("npx") or "npx")
    for k in range(1, parts + 1):
        name = f"{j['slug']}_p{k}"
        out = os.path.join(PROJ, name, "out"); os.makedirs(out, exist_ok=True)
        if os.path.exists(os.path.join(out, "part.mp4")):
            continue
        hf = os.path.join(PROJ, name, "hf"); rlog = os.path.join(hf, "render.log")
        if os.path.exists(rlog):
            os.remove(rlog)

        def poll(k=k, rlog=rlog):
            try:
                t = open(rlog, encoding="utf-8", errors="replace").read()[-4000:].replace("\r", "\n")
            except Exception:
                return
            m = re.findall(r"(\d+)%\s+([A-Za-z ]+?)\s*(\d+/\d+)?\s*$", t, re.M)
            if m:
                pct, what, fr = m[-1]
                stage(j, "render", pct=int(100 * ((k - 1) + int(pct) / 100) / parts),
                      detail=f"part {k}/{parts}: {what.strip()} {fr}".strip())
        stage(j, "render", status="running", detail=f"part {k}/{parts}: starting")
        try:                                                     # voice + sound effects -> one premixed track (studio/ffmix.py)
            from studio import ffmix as FM
            FM.hf_premix(hf, quiet=True)
        except Exception:                                        # noqa: BLE001
            pass
        from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
        with open(rlog, "w", encoding="utf-8") as lf:
            p = subprocess.Popen([npx, "--prefix", HF_PREFIX, "hyperframes", "render", "-o", os.path.join(out, "part.mp4"), "-q", "draft", "--sdr"],
                                 cwd=hf, env=env(), stdout=lf, stderr=subprocess.STDOUT, **NO_WINDOW)
        RT[j["id"]]["proc"] = p
        while p.poll() is None:
            if j.get("cancel"):
                kill_tree(p); raise Cancelled()
            poll(); time.sleep(4)
        if not os.path.exists(os.path.join(out, "part.mp4")):
            raise RuntimeError(f"Render failed for part {k} (see {name}/hf/render.log)")
        log(j, f"[render] part {k}/{parts} done")
    stage(j, "render", pct=100)


def _creator_join_stop(j, final=None):
    """[gta6] the parts must not be joined: the video still holds another creator's clip it may not use, or its parts were built
    before the member took those clips out (an opt-out while s_render ran - studio.gtacue.join_problem) -> RuntimeError, after the
    build + render stages go back to pending so the page's Resume cuts the parts again from the cleaned plan (and a final the join
    just wrote goes: it shows them). Never a stop for any other reason (2026-11-12 verify: the render finished after the opt-out
    shipped the clip, uncredited, and every later check passed)"""
    try:
        from studio import gtacue as GC
        why = GC.join_problem(j["slug"])
    except Exception:                                            # noqa: BLE001
        why = None
    if not why:
        return
    for k in ("build", "render"):
        if k in j.get("stages", {}):
            j["stages"][k].update(status="pending", pct=0, detail="")
    if final:
        try:
            os.remove(final)
        except OSError:
            pass
    raise RuntimeError("[gta6] " + why)


def _cards_stop(j, parts):
    """2026-11-23 (the owner's yacht video): the final card gate on the parts AS RENDERED, before the join (studio/cardgate.py). A part
    rendered before the update with a dark text card where footage should be: the build + render stages go back to pending (Resume
    builds and renders it again - those shots then hold the picture next to them) and the job stops with the plain reason, as
    _voice_stop does; 10 s or more with no picture at all: the console fix (new footage first). The check itself failing never
    stops the job"""
    try:
        from studio import cardgate as CG
        v = CG.check_parts(j["slug"], parts) if CG.applies(j["slug"]) else None
    except Exception as e:                                       # noqa: BLE001 - said in the job's log (2026-11-24 review)
        log(j, f"[cards] the text-card check did not run ({type(e).__name__}: {str(e)[:160]}) - the parts were NOT checked")
        v = None
    if not v or not v["hard"]:
        return
    cards = [r for r in v["hard"] if r["why"] != "backdrop"]
    if not cards:
        raise RuntimeError(CG.message(j["slug"], v))
    for k in ("build", "render"):
        if k in j.get("stages", {}):
            j["stages"][k].update(status="pending", pct=0, detail="")
    ps = sorted({r["part"] for r in cards if r.get("part")})
    raise RuntimeError(f"{len(cards)} shot{'s' if len(cards) != 1 else ''} of this video still show{'s' if len(cards) == 1 else ''} "
                       f"a dark text card where footage "
                       f"should be (part{'s' if len(ps) != 1 else ''} {', '.join(map(str, ps))}, rendered before the update) - nothing "
                       f"was joined: {resume_words(j)} - it is built and rendered again, and those shots show the picture next to them")


def s_join(j):
    parts = j["parts"]
    _creator_join_stop(j)                                        # (before: never join parts built with clips taken out since)
    _voice_stop(j, parts, "nothing was joined")                  # (never parts whose voice is another moment - rendered before the fix)
    _cards_stop(j, parts)                                        # (never a part with a dark text card where footage should be)
    out_dir = os.path.join(pdir(j), "out"); os.makedirs(out_dir, exist_ok=True)
    lst = os.path.join(out_dir, "concat.txt")
    open(lst, "w", encoding="ascii").write("\n".join(
        "file '" + os.path.join(PROJ, f"{j['slug']}_p{k}", "out", "part.mp4").replace("\\", "/") + "'" for k in range(1, parts + 1)))
    final = os.path.join(out_dir, f"{j['slug']}.mp4")
    # every part must share codec/bit depth for the stream-copy join; re-encode any odd one out (e.g. an HDR part)
    for k in range(1, parts + 1):
        pp = os.path.join(PROJ, f"{j['slug']}_p{k}", "out", "part.mp4")
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt",
                               "-of", "csv=p=0", pp], capture_output=True, text=True, errors="replace", env=env()).stdout.strip().strip(",")   # NVENC parts print a trailing
        if info and info != "h264,yuv420p":                                                                # "," (side data): never "HDR"
            log(j, f"[join] part {k} is {info}; converting to 8-bit H.264")
            tmp = pp[:-4] + "_sdr.mp4"
            code = run_proc(j, ["ffmpeg", "-y", "-v", "error", "-i", pp, "-vf",
                         "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p",
                         "-c:v", "libx264", "-profile:v", "baseline", "-crf", "18", "-preset", "fast", "-r", "30",
                         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", tmp])
            if code == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:          # a failed conversion keeps the part (never a 0-byte part)
                os.replace(tmp, pp)
            else:
                log(j, f"[join] part {k}: the conversion failed - joining it as it is")
    # the picture copied, the sound sample-accurate (studio/render_parts.py join_parts: a stream copy drifted 20-40 ms per join)
    if run_proc(j, py("-m", "studio.render_parts", "--join", lst, final)) or not os.path.exists(final):
        raise RuntimeError("Joining parts failed")
    _creator_join_stop(j, final)                                 # (after: an opt-out that landed while the join ran)
    try:                                                         # (2026-11-23) the card gate's stamp: this final as checked (the Post
        from studio import cardgate as CG                        # box and app.status done know it once the part folders are cleared);
        st_ = CG.stamp(j["slug"], final)                         # the shots held (no footage: the picture next to them stays on)
        for w_ in st_["warn"]:
            log(j, f"[cards] WARN {w_}")
        if st_.get("unchecked"):                                 # (parts whose pages were gone: the Post box and done read them)
            log(j, f"[cards] WARN parts {', '.join(map(str, st_['unchecked']))} were not checked at the join (their pages were gone)")
    except Exception as e:                                       # noqa: BLE001 - never what fails a join; said in its log (2026-11-24)
        log(j, f"[cards] the text-card check did not run ({type(e).__name__}: {str(e)[:160]}) - the final was NOT stamped")
    j["video"] = f"{j['slug']}/out/{j['slug']}.mp4"
    if sfx_off(j) and not (j.get("options") or {}).get("sound_pass"):   # "Without sound effects": voice + music, -14 LUFS (Autopilot
        stage(j, "join", detail="final mix: voice + music at -14 LUFS (no sound effects)")   # runs its own pass after the render)
        code = run_proc(j, [sys.executable, "-m", "studio.sounddesign", "auto", j["slug"], final, "--no-sfx"])
        if code == 0 and os.path.exists(final[:-4] + "_sd.mp4"):
            j["video"] = f"{j['slug']}/out/{j['slug']}_sd.mp4"
        else:
            log(j, "[join] the final mix did not finish - the video is delivered as rendered")
    credits(j)
    try:                                                         # Smart finder: the shots the review kept go into the member's
        from studio import smartlib                              # library - its own process (projects/<slug>/smartlib.log)
        smartlib.after_join(j["slug"], pdir(j))
    except Exception:                                            # noqa: BLE001 - never what fails a join
        pass


def credits(j):
    """CREDITS.md (studio/footage.py write_credits): every source with its licence, the ones with no free licence first with their
    shots and times; a file written by hand is kept - never what fails a join"""
    try:
        from studio import footage as FP
        ln = FP.write_credits(j["slug"], PROJ)["line"]          # (PROJ read now: self-tests point it at their own folder)
        if ln:
            log(j, ln)
    except Exception as e:                                       # noqa: BLE001
        try:
            log(j, f"[credits] CREDITS.md was not written ({e.__class__.__name__}: {str(e)[:160]}) - the video is joined as usual")
        except Exception:                                        # noqa: BLE001
            pass


def _assembly_line(j):
    """(video-time item 8, LOCKED: RONA_PAGE_LINE) the assembly line - the footage found, its parts built and rendered while the
    search goes on, the finish - for this video (studio/linejob.py) -> True: it made the video (every later stage is done);
    False: today's flow (its fetch goes on from where the footage stands)"""
    try:
        from studio import linejob as LJ
    except Exception:                                    # noqa: BLE001 - never what stops a video: today's flow
        return False
    return LJ.run(j, sys.modules[__name__])


RUN = {"transcribe": s_transcribe, "plan": s_plan, "fetch": s_fetch, "review": s_review,
       "build": s_build, "render": s_render, "join": s_join}


VOICEBOX = "http://127.0.0.1:17493"


def voicebox_profiles():
    """Voice profiles of a locally running Voicebox app (https://github.com/jamiepine/voicebox), or None if it isn't running."""
    import urllib.request
    try:
        with urllib.request.urlopen(VOICEBOX + "/profiles", timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        items = data if isinstance(data, list) else data.get("profiles", data.get("items", []))
        return [{"id": p.get("id"), "name": p.get("name"), "language": p.get("language")} for p in items]
    except Exception:
        return None


def s_voice(j):
    """Script -> voice-over. options.voice "clone:<id>" = the member's cloned voice (studio.voices: Voicebox profile or the
    local Chatterbox engine; writes words.json with the script's own words, forced-aligned), "voicebox:<id>" of one of My
    voices = the same (tagged), an edge-tts name = that free neural voice, any other "voicebox:<id>" / profile name =
    Voicebox's OpenAI-compatible endpoint (long scripts are chunked by Voicebox itself). Every result is -16 LUFS and carries
    the metadata tag "AI voice: <voice>"; the voice engine's GPU memory is freed when the voice-over is done."""
    import urllib.request
    o = j["options"]; script = open(os.path.join(pdir(j), "script.txt"), encoding="utf-8").read()
    v = str(o.get("voice") or "")
    from studio import voices as V
    vb_pid = v[len("voicebox:"):] if v.startswith("voicebox:") else None
    if v.startswith(("clone:", "fish:", "ai33:")) or V.EDGE_RE.match(v) or (vb_pid and V.voice_for_profile(vb_pid)):
        mine = not V.EDGE_RE.match(v)                    # fish:<model id> = Fish Audio, online (studio/voice_fish.py)
        who = "Fish Audio (online)" if v.startswith("fish:") else "ai33 (online)" if v.startswith("ai33:") else "Your cloned voice" if mine else "Free neural voice " + v
        stage(j, "upload", detail=f"{who} is speaking {len(script.split())} words")
        out = os.path.join(pdir(j), "voice.mp3")
        try:
            r = V.speak(script, v, out, progress=lambda pct, msg: stage(j, "upload", detail=msg, **({} if pct is None else {"pct": int(pct)})))
        except V.VoiceError as e:                        # (2026-11-22 review F7) a video request has no Resume button: the free
            raise RuntimeError(f"{e} - then {resume_words(j)}." if mine else   # voice's spoken parts are kept for the next try
                               f"{e} - ask Claude to carry on with your video: only the missing parts are spoken.")
        finally:
            if not v.startswith(("fish:", "ai33:")):     # online engines: never stop a local voice job's engine
                V.release_engine()                       # the next steps (transcribe / picture check) may need the GPU
        j["audio"] = "voice.mp3"; j["audio_seconds"] = _dur(out); j["voice_engine"] = r["engine"]
        if r.get("words"):                               # exact script words + times: the transcribe stage reuses them
            lw = V.words_lang(r["words"], r.get("language"))   # + the language of its words (2026-11-16: studio.vlang; its review:
            json.dump({"audio": out, "duration": r["duration"], "words": r["words"], "engine": r["engine"],   # never the voice's
                       **({"language": lw} if lw else {})},                                                 # own tag against them)
                      open(os.path.join(pdir(j), "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
        for n in r.get("notes") or []:
            log(j, f"voice-over note: {n}")
        log(j, f"voice-over: {r['engine']}, {j['audio_seconds'] or 0:.0f} s")
        stage(j, "upload", detail=f"voice-over {j['audio_seconds'] or 0:.0f} s ({r['engine']})")
        return
    want = vb_pid if vb_pid is not None else v           # Voicebox resolves a profile NAME or a bare id, never "voicebox:<id>"
    prof = voicebox_profiles() or []
    pname = next((p.get("name") for p in prof if str(p.get("id")) == want or p.get("name") == want), None) or want or "default voice"
    stage(j, "upload", detail=f"Voicebox is speaking {len(script.split())} words (voice: {pname})")
    body = json.dumps({"model": "tts-1", "input": script, "voice": want, "response_format": "mp3"}).encode("utf-8")
    req = urllib.request.Request(VOICEBOX + "/v1/audio/speech", data=body, headers={"Content-Type": "application/json",
                                                                                  "X-Voicebox-Client-Id": "auto-broll-studio"})
    try:
        with urllib.request.urlopen(req, timeout=3 * 3600) as r:
            audio = r.read()
    except Exception as e:
        raise RuntimeError(f"Voicebox did not answer ({e}). Open the Voicebox app, then {resume_words(j)}.")
    j["audio"] = "voice.mp3"
    raw = os.path.join(pdir(j), "voice.voicebox.mp3")
    open(raw, "wb").write(audio)
    V.finish_audio(raw, os.path.join(pdir(j), j["audio"]), f"AI voice: {pname} (Voicebox)")      # -16 LUFS + the AI-voice tag
    os.remove(raw)
    j["audio_seconds"] = _dur(os.path.join(pdir(j), j["audio"]))
    j["voice_engine"] = f"Voicebox ({pname})"
    stage(j, "upload", detail=f"Voicebox voice-over {j['audio_seconds'] or 0:.0f} s")


def _dur(path):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                    capture_output=True, text=True, errors="replace", env=env()).stdout.strip())
    except Exception:
        return None


def pipeline(j):
    try:
        j["status"] = "running"; j.pop("error", None); j["cancel"] = False
        why = licence_problem()
        if why:                                         # the studio may have started weeks ago: no video on an ended licence
            raise RuntimeError(f"Licence: {why}")
        if update_stopped():                            # the 48-hour update rule: it waits (resumes after the update)
            j["status"] = "interrupted"
            log(j, "[update] " + update_message())
            save(j)
            return
        from studio.preflight import run as _preflight
        _errs, _warns = _preflight()
        for w in _warns:
            log(j, f"[preflight] warning: {w}")
        if _errs:
            raise RuntimeError("Preflight failed: " + " | ".join(_errs))
        study_start(j)                                  # (RI 2b, BETA: the page's tick only) the niche study, while the voice is made
        lanes_start(j)                                  # (2026-11-28) the download proxies' test in the background, while the voice is made
        if j["stages"]["upload"]["status"] != "done":       # voice-over generated locally with Voicebox
            stage(j, "upload", status="running", pct=0)
            s_voice(j)
            stage(j, "upload", status="done", pct=100)
        for key, _ in STAGES[1:]:
            if key == "fetch" and _assembly_line(j):     # (video-time item 8, LOCKED) before the done-check: a restart adopts the line
                continue
            if j["stages"][key]["status"] == "done":
                continue
            stage(j, key, status="running", pct=0)
            RUN[key](j)
            stage(j, key, status="done", pct=100)
        j["status"] = "done"; j["stage"] = "join"
        log(j, "All done.")
        _mix_first(j)                                    # (THE MIX: the first video the studio's automatic mix made - its one note)
    except Cancelled:
        j["status"] = "cancelled"; log(j, "Cancelled by user")
        _tt(j, "*", "end", how="cancelled")              # (the time table: a step this job left open ends here)
    except Exception as e:
        j["status"] = "error"; j["error"] = str(e)
        _tt(j, "*", "end", how=f"failed: {str(e)[:140]}")
        stage(j, j["stage"], status="error", detail=str(e)); log(j, f"ERROR: {e}")
    save(j)
    _tt(j, write=True)                                  # (the time table, as the job ended)
    if (j.get("options") or {}).get("autopilot"):      # an Autopilot render ended: its sound pass / ready card now, not at the next step
        ap = sys.modules.get("studio.autopilot")
        if ap is not None:
            try:
                ap.wake("render finished")
            except Exception:
                pass


def worker():
    while True:
        with LOCK:
            jid = QUEUE.pop(0) if QUEUE else None
        if jid is None:
            WORKER["t"] = None
            return
        pipeline(JOBS[jid])


def enqueue(jid):
    with LOCK:
        j = JOBS[jid]
        j["status"] = "queued"; save(j)
        if jid not in QUEUE:
            QUEUE.append(jid)
        if WORKER["t"] is None or not WORKER["t"].is_alive():
            WORKER["t"] = threading.Thread(target=worker, daemon=True); WORKER["t"].start()


# ------------------------------------------------------------------ public API
CLAUDE_MODE = os.environ.get("RONA_APP_RUNS_PIPELINE", "0") != "1"   # default: the Claude console makes the video


def _start(j):
    """claude mode: leave the request waiting for the Claude console; local mode: run the pipeline here"""
    if CLAUDE_MODE:
        j["status"] = "waiting"; j["options"]["runner"] = "claude"
        stage(j, j["stage"])
        log(j, "Waiting for the Claude console - open Claude Code in this folder and say: make my video " + j["slug"])
    else:
        enqueue(j["id"])


def _cloud_crashed(p, d):
    """a request a cloud render (studio/cloud.py) was running for: when that run's process is gone (a crash, taskkill /F, the PC
    restarted) studio.cloud.state() writes it down - the request "interrupted", its stage "STOPPED: cloud render - ..." and the card's
    cloud box offers Resume - and the request is read again. A crashed console run read "running 70%" for hours (2026-11-14)."""
    sp = os.path.join(os.path.dirname(p), "out", "cloud", "state.json")
    if d.get("status") != "running" or d.get("kind") or not os.path.isfile(sp):
        return d
    try:
        from studio import cloud as C
        if C.state(os.path.basename(os.path.dirname(p))).get("crashed"):
            return load_json(p) or d
    except Exception:                                   # noqa: BLE001 - never breaks the page's list
        pass
    return d


def _created(p, d):
    """a request written from the console without "created" (app/status.py fills it the same way for its list): its file's time -
    GET /api/jobs sorts on it (2026-11-21: a KeyError there emptied HOME's whole list)"""
    if isinstance(d, dict) and not isinstance(d.get("created"), (int, float)):
        try:
            d["created"] = os.path.getmtime(p)
        except OSError:
            d["created"] = 0.0
    return d


def sync_disk():
    """jobs made by the Claude console update job.json from another process: reload them on every poll"""
    for p in glob.glob(os.path.join(PROJ, "*", "job.json")):
        d = load_json(p)
        if not isinstance(d, dict) or "id" not in d:
            continue
        cur = JOBS.get(d["id"])
        if cur and cur.get("options", {}).get("runner") != "claude" and cur["status"] in ("running", "queued", "review"):
            continue                                   # this server is running it: memory is the truth
        d = _created(p, _cloud_crashed(p, d))
        JOBS[d["id"]] = d; RT.setdefault(d["id"], {"review": threading.Event()})
    for jid, j in list(JOBS.items()):                  # a request deleted on disk leaves the list too
        if j.get("slug") and not os.path.isdir(os.path.join(PROJ, j["slug"])):
            JOBS.pop(jid, None)


def new_job(title, filename, data, options, script=None):
    try:                                                # (2026-12-08, the Balance on) this PC's first sight of the auto default,
        from studio import mix as _MX                   #  written BEFORE this request exists: every older request keeps its
        _MX.first_sight(PROJ, make=True)                #  clips and photos as before (studio/mix.py first_sight)
    except Exception:                                   # noqa: BLE001 - never stops a request
        pass
    jid = uuid.uuid4().hex[:8]
    base = re.sub(r"[^a-z0-9]+", "-", (title or os.path.splitext(filename)[0]).lower()).strip("-")[:28] or "video"
    slug = f"{base}-{jid[:4]}"
    j = {"id": jid, "slug": slug, "title": title or os.path.splitext(filename)[0], "created": time.time(),
         "status": "queued", "stage": "upload", "options": options,
         "stages": {k: {"label": l, "status": "pending", "pct": 0, "detail": ""} for k, l in STAGES}}
    os.makedirs(pdir(j), exist_ok=True)
    if script:                                          # voice-over comes from Voicebox inside the pipeline
        open(os.path.join(pdir(j), "script.txt"), "w", encoding="utf-8").write(script)
        j["audio"] = None; j["audio_seconds"] = None
        JOBS[jid] = j; RT[jid] = {"review": threading.Event()}
        _start(j)
        return j
    ext = os.path.splitext(filename)[1].lower() or ".mp3"
    j["audio"] = f"voice{ext}"
    open(os.path.join(pdir(j), j["audio"]), "wb").write(data)
    from studio import voicecheck                       # 2026-11-16 (bug mwj48xrg): a WAV whose header is not its sound is made clean
    voicecheck.make_clean(os.path.join(pdir(j), j["audio"]), say=lambda m: log(j, m))   # once, here (the original: voice.orig.wav)
    try:
        j["audio_seconds"] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                   os.path.join(pdir(j), j["audio"])], capture_output=True, text=True, errors="replace", env=env()).stdout.strip())
    except Exception:
        j["audio_seconds"] = None
    stage(j, "upload", status="done", pct=100, detail=f"{(len(data)/1e6):.1f} MB")
    JOBS[jid] = j; RT[jid] = {"review": threading.Event()}
    _start(j)
    return j


INTERRUPTED = set()           # ids load_all() marked "interrupted" (written to their job.json once this studio serves)


def load_all():
    for p in glob.glob(os.path.join(PROJ, "*", "job.json")):
        j = load_json(p)
        if not isinstance(j, dict) or not j.get("id") or "status" not in j:   # a selftest's leftover / a broken job.json never stops
            continue                                                         # the studio from starting
        _created(p, j)
        if j["status"] in ("running", "queued", "review") and j.get("options", {}).get("runner") != "claude":
            j["status"] = "interrupted"; INTERRUPTED.add(j["id"])
        JOBS[j["id"]] = j; RT[j["id"]] = {"review": threading.Event()}


def persist_interrupted():
    """the studio serves now (its port is bound; after a restart the old studio has exited): the requests a stop cut off are saved as
    "interrupted" in their job.json too. Left on "running" there, sync_disk() put "running" back in memory (an Autopilot render then
    showed 0 % forever, never resumed) and the Autopilot heavy-jobs count saw a job nothing runs, for 12 h. Never before the port is
    bound: a second studio that fails to start must not touch the running one's requests. -> how many were saved"""
    n = 0
    for jid in list(INTERRUPTED):
        INTERRUPTED.discard(jid)
        j = JOBS.get(jid)
        if not j or j.get("status") != "interrupted":
            continue                                   # resumed meanwhile
        d = load_json(os.path.join(pdir(j), "job.json"), None)
        if not d or d.get("status") not in ("running", "queued", "review"):
            continue
        d["status"] = "interrupted"
        save(d)
        JOBS[jid] = d; n += 1
    return n


def view(j, full=False):
    d = {k: j.get(k) for k in ("id", "slug", "title", "created", "status", "stage", "stages", "options", "video", "videos", "kind", "error", "parts", "audio_seconds", "team")}
    d["order"] = [k for k in j["stages"]] if j.get("kind") else [k for k, _ in STAGES]   # podcast / shorts / headcast keep their own stages
    o = j.get("options") or {}
    if j.get("kind") in ("shorts", "stickman") and (o.get("saved_style") or o.get("short_style")):
        try:                                           # My short styles: the CURRENT name (a rename shows at once), a deleted one says so
            from app import short_saved as SV
            ln = SV.live_names(o)
            o = d["options"] = dict(o)                 # a copy: never the job held in memory
            if ln.get("saved"):
                o["saved_style_name"] = ln["saved"]
            elif ln.get("saved") is False:
                o["saved_style_gone"] = True
            if ln.get("made_from"):
                o["short_style_name"] = ln["made_from"]
                o["style_name"] = "My style · " + ln["made_from"]
        except Exception:
            pass
    if j.get("kind") == "shorts" and o.get("save_style") and not o.get("saved_style") and j.get("status") == "done" and not o.get("short_style") \
            and o.get("format") == "competitor":
        d["format_not_saved"] = True                   # the ticked "Save this format" did not become a style (page: ask Claude: save-style)
    if full:
        d["log"] = tail(j)
        try:                                           # (2026-11-28) one plain line: download proxies that failed their last lane
            from studio import lanecheck as LC         # test (live - gone once they pass), or with no proxy at all the time 2
            ln = LC.card(j)                            # download lanes would save on this video (index.html lanesNote); only on
            if ln:                                     # the card of a video in the making whose footage is still to come
                d["lanes"] = ln
        except Exception:                              # noqa: BLE001 - never breaks the card
            pass
    return d


def shots_view(j):
    plan = load_json(os.path.join(pdir(j), "plan.json"), {"shots": []})
    reg = load_json(os.path.join(pdir(j), "sources.json"), {})
    out = []
    for s in plan["shots"]:
        r = reg.get(str(s["id"]), {})
        out.append({"id": s["id"], "start": s["start"], "must_show": s.get("must_show"), "query": r.get("query") or (s.get("queries") or [""])[0],
                    "title": r.get("title"), "url": r.get("url"), "ok": bool(r.get("file")),
                    "thumb": f"{j['slug']}/_thumbs/{s['id']}.jpg" if r.get("file") else None,
                    "overlays": [(o.get("text") or o.get("label") or o.get("kicker") or "") for o in s.get("overlays", [])]})
    return out
