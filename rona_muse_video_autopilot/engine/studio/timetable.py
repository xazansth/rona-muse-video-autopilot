# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE VIDEO'S TIME TABLE (video-time item 13, 2026-12-02): how long each step of ONE video took - in one table.

  python -m app.status check <slug> [--times]                prints it above the check's VERDICT (the TIMES block - while the
                                                             video is made only the step running now and the wall time so far,
                                                             --times: the whole table); `check` alone: every video being made
                                                             right now, its step and for how long
  python -m studio.timetable <slug> [--json] [--no-write]    build it now, write it into the video's folder and print it

The owner's timing tests read it (item 14: a clean 20-minute baseline, step by step). A video's times were spread over job.json's
stages, job.log, the Autopilot run's log, the footage runs' own record and the effort ledger - and some steps kept none at all. The
table is BUILT from the records the studio already keeps - never a second clock for a step that has one - and written into the
video's folder, projects/<slug>/timetable.json + timetable.txt, whenever a step ends and when the video is done.

Rows: script, voice-over, transcribe, plan, subject films, footage, AI check, replacement, render, sound (+ "Your approval" when the
page waited for it, "Assembly line" when studio.assembly ran) - each with its start, its end and its WORKING time, or honestly
"not run" / "not yet" / "not reached" / "skipped (nothing to do)" / "running" / "STOPPED" (its process ended with no end written:
stopped from outside, a crash, a restart) / "FAILED" / "no end recorded" / "came with the request" (the request's own script) /
"made by the Shorts engine - not timed here" (an Autopilot Short's steps) / "written by Claude (edit.json) - not timed here" (a Viet
Documentary's plan). A start or an end is its counted runs' (a run that had nothing to do beside real ones - a redo's fetch with its
subject films there already - is not where a row starts or ends). Then the wall time (the first start -> the end, or now)
= the steps' busy time + the time the PC slept inside a step + the gaps (nothing recorded ran: a queue, Claude between two steps,
the member's answer); every gap of GAP_MIN_S or more is listed with what is known about it (the page's stage that ran then, the
wait for the sourcing turn, the PC asleep, the member's approval or Render button in the Editor window, a stage started again, a
run that started there and wrote no end).
EACH SLEEP IS COUNTED ONCE: two records of one step that overlap saw the same sleep (the console's redo: the ledger's redo around
its fetch child's journal line; the page's AI check: auto_qc's marks around the review agents' ledger events; a page stage around
its command's own span), so a stretch of a step's runs reads the awake clock across it (a stretch of footage runs only: the
record's own count, as FOOTAGE SOURCES), else the largest idle of its runs; a wide stage (your approval) never counts the sleep of
the records it holds (a Replace inside it); the WALL line counts the PC asleep per stretch of the busy time (two steps side by side
saw one sleep).
A step that stopped and ran again is its runs, never one span over the wait: a page stage started again (My videos' Resume,
Autopilot's Try again, a studio restart - job.json keeps its FIRST start; app/jobs.py stage() ticks the restart) is split there,
the run before it ending at its own end, the job's stop, or its last sign of life ("no end written"); a run that wrote no end and
left no sign of life (a console render killed, then run again) is counted and said - "+ 1 run STOPPED with no end written (started
HH:MM:SS - its time is not known)", and named in the gap it sits in - never dropped while its start stays in the start column.

Where a step's times come from:
  the footage record   studio.fetch's own journal - fetch_times.jsonl (one line a run: "active" = its WORKING seconds, the PC asleep
                       is not counted) + fetch_run.json (the run going on, or cut off): Footage = the first fetch and the runs that
                       carried it on, Replacement = the redo runs. It is the record FOOTAGE SOURCES adds up (studio.footage.times):
                       the table says so in one line - a table that disagrees with the delivery report would be a bug. A run's
                       own count by planned kind ("kinds": clips / photos / screenshots, their seconds on their lanes) is added up too
  effort.json          the agent steps' ledger (studio.effort), paired the way its own totals pair it: review split -> merge and
                       the 2nd look (AI check), review redo and cards (replacement), sound brief -> merge and gaps -> apply (sound),
                       the assembly line; + the effort in use (the brain's decision and its why)
  job.json             the page pipeline's stages (started / ended): voice-over, transcribe, plan, your approval, build -> join
                       (the page's own render); its fetch stage only when nothing finer is there; "editor": the member's approval
  editor_render.json   the Editor window's Render button: when it was pressed, where its run stands, how it ended
  out/fast/            a Fast export (studio.fastexport, the finish with no full render): its record (<name>_premiere/manifest.json,
                       capcut.json) - its seconds (stats.times.total) up to its last write - as the Render row, its sound pass
                       inside it; export.lock ('<pid> <start>') while one runs; the video ends with it (no app.status done follows:
                       the export writes the table itself as it ends, done or stopped)
  out/cloud/run.json   a Cloud render (studio.cloud): its run started -> ended as the Render row (the page's run delivers the video
                       - app.status done - before it writes its end: it ends there)
  Autopilot            library/autopilot/runs/<run>.json: created, its log (voice-over, sound pass; the script as a fallback),
                       ready_at; the script's own request script_lab/requests/<id>.json (created -> saved); a Short's other steps
                       are the Shorts engine's in the Claude console (not timed here)
  marks                for what nothing records - one short line a start / end in timetable_marks.jsonl, written in the step's
                       own code path (a few sit inside another record of the same step - a page stage around its command's span:
                       its sleep is counted once): the video's start / end (app.status start / done / error), the console's voice-over
                       (studio.voices voiceover), studio.transcribe, the plan (plan_gemini, plan_agents split -> merge), the
                       subject films (studio.rushes; studio.fetch's own, inside its run), the page's AI check (app/jobs.py), the
                       render (studio.render_parts), the sound commands (studio.sounddesign brief / auto / apply), the wait for the
                       sourcing turn, a Viet Documentary's real clips (studio.hookdoc clips: its footage - studio.fetch's runs are
                       its journal's, never a mark) and its build / render (its render: studio.render_parts never runs there).
                       Every line carries the PC's AWAKE clock (it stands still while the PC sleeps), and the
                       steps that keep their own record add a tick of it (tick): a step or a gap the PC slept through is told so
  fallbacks            job.log (HH:MM:SS lines with no date: the day is read back from the file's own time) and progress.json
                       (each step's last update, HH:MM) - approximate, marked ~, only for a step with no record at all
A missing or broken source is skipped: the table never stops a step and never slows one - a mark is one short line, and the table
is written as a step ends (about 0.2 s with a 4 MB job.log, up to 0.5 s on a busy PC - job.log is read only for a step with no
record of its own). RONA_TIMETABLE=0: no marks, no table, no TIMES block (`check` alone: its usage line, as before).
Check: python tools/timetable_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, datetime, glob, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKS, JSON_OUT, TXT_OUT = "timetable_marks.jsonl", "timetable.json", "timetable.txt"
TIMES_FILE, RUN_FILE = "fetch_times.jsonl", "fetch_run.json"      # (studio.fetch: one line a finished run / the last run's heartbeat)
LEDGER, EDITOR_RUN = "effort.json", "editor_render.json"          # (studio.effort / app.editor_render)
STEPS = (("script", "Script"), ("voice", "Voice-over"), ("transcribe", "Transcribe"), ("plan", "Plan"),
         ("assembly", "Assembly line"), ("films", "Subject films"), ("footage", "Footage"), ("check", "AI check"),
         ("replace", "Replacement"), ("approval", "Your approval"), ("render", "Render"), ("sound", "Sound"))
KEYS = [k for k, _ in STEPS]
LABEL = dict(STEPS)
OPTIONAL = {"approval", "assembly"}  # a row only when it has a record (the page waited for the Approve; studio.assembly ran)
MARKED = ("voice", "transcribe", "plan", "films", "footage", "check", "render", "sound")   # the steps whose own code writes marks
#                                (footage: read only from a Viet Documentary's real clips - studio.hookdoc, what 'hookdoc clips';
#                                studio.fetch's runs are its journal's, never a mark)
HOOKDOC = {"footage": "a Viet Documentary's real clips, with their own sound and transcripts (studio.hookdoc clips)",
           "render": "a Viet Documentary's build and render (studio.hookdoc)"}     # (its marks: what = "hookdoc <command>")
HOOK_ORDER = ("script", "voice", "transcribe", "footage", "films", "plan", "render", "sound")   # (a Viet Documentary's steps in its
#                                order - the catalog-styles skill: its real clips first, then the films, edit.json, build + render;
#                                it has no AI check, no replacement)
SKIP_S = 2.0                     # a step whose every run took less had nothing to do (words.json / plan.json there, films off)
GAP_MIN_S = 60.0                 # a gap is listed from here on (every gap counts in the gap time); a sleep is said from here on
CHECK_GAPS = 6                   # app.status check lists this many gaps (the longest); timetable.txt every one
TICK_S = 3.0                     # a record's start / end and the awake clock's tick written beside it are this close at most
NOISE_S = 5.0                    # two clocks read a moment apart: a difference under this is no sleep
BOOT_SLACK = 90                  # s: two marks whose PC start differs by more were written before / after a restart
MARKS_MAX, MARKS_KEEP = 2 * 2 ** 20, 2 ** 20      # a marks file past 2 MB keeps its last 1 MB (a video writes a few KB)
LOG_READ = 4 * 2 ** 20           # job.log: its last 4 MB are read (a 400-shot page fetch writes a few MB there)
TOOLS = ("podcast", "shorts", "headcast", "stickman", "doc3d")    # requests with their own desk (app.status TOOLS): marks, no table
LABELS = {"upload": "Voice-over", "transcribe": "Transcribe voice", "plan": "Plan shots", "fetch": "Find footage",   # = app/jobs STAGES
          "review": "Footage review", "build": "Build scenes", "render": "Render video", "join": "Finish"}


# ------------------------------------------------------------------ marks: what the steps write (never a stop, never a folder)
def _off():
    return os.environ.get("RONA_TIMETABLE", "").strip() == "0"


def _pd(slug, pdir=None):
    return pdir or os.path.join(ROOT, "projects", str(slug))


def _video_dir(d):
    """a video's folder: it holds the request (job.json) or an Autopilot short's link (autopilot.json) - a selftest's bare folder,
    another tool's scratch folder: no marks, no table"""
    return os.path.isfile(os.path.join(d, "job.json")) or os.path.isfile(os.path.join(d, "autopilot.json"))


_K32 = []


def _clock():
    """(the seconds this PC has been AWAKE since it started - a clock that stands still while it sleeps or hibernates -, the moment
    it started) or (None, None). Two marks of one start of the PC tell how long it slept between them (_slept)"""
    try:
        if os.name == "nt":
            import ctypes
            if not _K32:
                k = ctypes.WinDLL("kernel32")               # (its own handle: no other caller's prototypes are touched)
                k.GetTickCount64.restype = ctypes.c_ulonglong
                _K32.append(k)
            v = ctypes.c_ulonglong(0)
            if not _K32[0].QueryUnbiasedInterruptTime(ctypes.byref(v)):
                return None, None
            return v.value / 1e7, time.time() - _K32[0].GetTickCount64() / 1000.0
        awake = time.clock_gettime(getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC))     # (macOS / Linux: not while asleep)
        return awake, time.time() - time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))
    except Exception:                                       # noqa: BLE001 - no such clock here: no sleep is ever claimed
        return None, None


def _trim(p):
    try:
        if os.path.getsize(p) > MARKS_MAX:
            with open(p, "rb") as fh:
                fh.seek(-MARKS_KEEP, os.SEEK_END)
                tail = fh.read()
            tail = tail[tail.find(b"\n") + 1:]              # (from a whole line on)
            with open(p, "wb") as fh:
                fh.write(tail)
    except OSError:
        pass


def mark(slug, step, ev, pdir=None, write=None, **kw):
    """one start / end of a step that keeps no record of its own -> one line of projects/<slug>/timetable_marks.jsonl ({"t", "step",
    "ev", "pid", "u" / "b": the PC's awake clock and its start, ...kw}); an end writes the table too (write=False: not). step
    "video" = the video's own start / end (app.status start / done / error); an end of step "*" ends every run its process left
    open; ev "span" = a wait in one line (since -> t). Never raises, never makes a folder (a deleted project stays deleted)"""
    try:
        if _off() or not slug:
            return
        d = _pd(slug, pdir)
        if not os.path.isdir(d) or not _video_dir(d):
            return
        e = {"t": round(time.time(), 3), "step": str(step), "ev": str(ev), "pid": os.getpid()}
        u, b = _clock()
        if u is not None and b is not None:
            e["u"], e["b"] = round(u, 3), int(b)
        for k, v in kw.items():
            if v is not None and v != "":
                e[k] = v if isinstance(v, (bool, int, float)) else str(v)[:200]
        p = os.path.join(d, MARKS)
        _trim(p)
        with open(p, "a", encoding="utf-8") as fh:          # (one short line, one write: appends of two steps never mix)
            fh.write(json.dumps(e, ensure_ascii=True) + "\n")
        if (ev == "end") if write is None else write:
            write_table(slug, d)
    except Exception:                                       # noqa: BLE001 - the time table never stops a step
        pass


def tick(slug, pdir=None, write=False, **kw):
    """the PC's awake clock at this moment, as one line of the marks - for the steps that keep their OWN record (a footage run's
    end, an agent step's ledger event, a page stage's start / end): the table then tells a PC that slept from a step that worked
    and from a gap between two steps. write = a step just ended: the table is written again. kw = what the tick stands beside
    (app/jobs.py stage(): stage=<key>, edge=running | done | error, again=True - a stage started AGAIN after a stop: Resume,
    Autopilot's Try again, a studio restart; job.json keeps its first start, the table splits its run there). Never raises"""
    mark(slug, "clock", "tick", pdir, write=write, **kw)


def how_of(e):
    """how a step that raised e ended, in the table's words (span; studio.render_parts)"""
    if isinstance(e, KeyboardInterrupt):
        return "stopped by hand"
    if isinstance(e, SystemExit):
        c = e.code
        if c is None or c == 0:
            return "done"
        return f"stopped (exit {c})" if isinstance(c, int) else f"stopped: {str(c)[:160]}"
    if type(e).__name__ == "Cancelled":                     # (app/jobs.py: the member's Cancel)
        return "cancelled"
    return f"failed: {type(e).__name__}: {str(e)[:140]}"


@contextlib.contextmanager
def span(slug, step, pdir=None, **kw):
    """with span(slug, "render"): <the step> -> its start, then its end with how it ended (done / failed: ... / stopped ... /
    cancelled). The step's own errors go on exactly as they were"""
    mark(slug, step, "start", pdir, **kw)
    how = "done"
    try:
        yield
    except BaseException as e:
        how = how_of(e)
        raise
    finally:
        mark(slug, step, "end", pdir, how=how)


# ------------------------------------------------------------------ reading the sources
def _j(p, default=None):
    try:
        from studio import jsonio as JIO
        v = JIO.read_json(p, default)
    except Exception:                                       # noqa: BLE001
        return default
    return default if v is None else v


def _safe(fn, default, *a):
    """one source read by itself: whatever a broken file makes it raise, the table is built without that source"""
    try:
        return fn(*a)
    except Exception:                                       # noqa: BLE001
        return default


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def _run(step, s, e=None, src="", how="", **kw):
    return dict({"step": step, "s": float(s), "e": float(e) if _num(e) and e >= s else None, "src": src, "how": how}, **kw)


def _marks(d):
    out = []
    try:
        with open(os.path.join(d, MARKS), encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                try:
                    e = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(e, dict) and _num(e.get("t")) and e.get("step") and e.get("ev") in ("start", "end", "span", "tick"):
                    out.append(e)
    except OSError:
        pass
    return sorted(out, key=lambda e: e["t"])


def _pt(e, t=None):
    """a mark as a point on both clocks: (the time, the PC's awake seconds then, the PC's start) - t: a moment a little before it
    was written (a start written after its first seconds), the awake clock moved back with it"""
    t0 = float(e["t"])
    t = t0 if t is None else float(t)
    return t, (e["u"] - (t0 - t)) if _num(e.get("u")) else None, e["b"] if _num(e.get("b")) else None


def _slept(p0, p1):
    """the seconds the PC slept (or was off) between two points of ONE start of the PC -> a number (0 = it was awake all along), or
    None: a mark without the clock, or the PC restarted between them"""
    (t0, u0, b0), (t1, u1, b1) = p0, p1
    if None in (u0, u1, b0, b1) or t1 < t0 or abs(b1 - b0) > BOOT_SLACK or u1 < u0 - 1:
        return None
    d = (t1 - t0) - (u1 - u0)
    return d if d >= NOISE_S else 0.0


def _mark_runs(ms):
    """the marks paired -> (runs, the video's own marks, the waits for the sourcing turn [(start, end)]). An end closes the newest
    open run of its step that its own process started; an end from another process closes a start that was handed over
    (plan_agents split: the agents go on, merge ends it - every open split); "*" = every run its process left open"""
    runs, opn, vid, turns = [], [], [], []
    for e in ms:
        st, pid, t = str(e["step"]), e.get("pid"), float(e["t"])
        if st == "video":
            if e["ev"] in ("start", "end"):
                vid.append(e)
        elif e["ev"] == "span":
            if st == "turn" and _num(e.get("since")) and e["since"] <= t:
                turns.append((float(e["since"]), t))
        elif e["ev"] == "start":
            w = str(e.get("what") or "")
            if st in MARKED and (st != "footage" or w.startswith("hookdoc ")):    # (a footage mark: only a Viet Documentary's real
                #                                                                     clips - never a 2nd clock beside the journal)
                t0 = float(e["since"]) if _num(e.get("since")) and e["since"] <= t else t   # (written after its first seconds)
                r = _run(st, t0, None, "marks", "", pid=pid, inner=bool(e.get("inner")), what=w, handoff=bool(e.get("handoff")),
                         p0=_pt(e, t0), **({"note": HOOKDOC[st]} if w.startswith("hookdoc ") and st in HOOKDOC else {}))
                runs.append(r)
                opn.append(r)
        elif e["ev"] == "end":
            if st == "*":
                hit = [r for r in opn if r["pid"] == pid and not r["handoff"]]
            else:
                hit = ([r for r in opn if r["step"] == st and r["pid"] == pid and not r["handoff"]][-1:]
                       or [r for r in opn if r["step"] == st and r["handoff"]] or [r for r in opn if r["step"] == st][-1:])
            for r in hit:
                r["e"], r["how"] = max(t, r["s"]), str(e.get("how") or "done")
                r["idle"] = _slept(r["p0"], _pt(e)) or 0.0
                opn.remove(r)
    return runs, vid, turns


NO_END = "stopped - no end written"      # how a run ended whose process left no end (a studio restart, a crash, a PC turned off)


def _stage_pieces(job, ms=(), lone=None):
    """the page's stages as runs -> {stage: [(start, end | None, how, info)]}. job.json keeps ONE start per stage (its first) and
    its last end: a stage started AGAIN after a stop (Resume, Autopilot's Try again, a studio restart - app/jobs.py stage() ticks
    it: again) is split there - the wait between is a gap, never work. A run ends at its FIRST end after its start: the stage's
    own end tick (done / error), else the job's '*' end (cancelled, failed), else its last sign of life (the last mark written
    before the restart: NO_END, info "last_sign"), else nowhere known (NO_END, no end: its time is not known). A stage reset for
    a later run (Resume put it back to pending) or one left open by a job that stopped ends the same way. Never at a LATER end:
    a Resume that stops before any stage ran (the licence, the preflight check) has app/jobs.py pipeline() write its error on the
    stage that ran last - job.json's 'ended' moves to it and the stage is ticked again; an end written by another process than
    the one that started the run (a new studio, after a restart) is such a stop too, and that run wrote no end. Those stops ran
    nothing: appended to lone as {"t", "how", "stage"} (the wall time reaches them, the gap they end names them) - the job's own
    error stays app.status check's VERDICT. info "again": a run that began as a restart"""
    st = job.get("stages") if isinstance(job.get("stages"), dict) else {}
    tk, stars = {}, []
    for m in ms:
        if m.get("step") == "clock" and isinstance(m.get("stage"), str):
            tk.setdefault(m["stage"], []).append(m)
        elif m.get("step") == "*" and m.get("ev") == "end":
            stars.append(m)
    halted = job.get("status") in ("interrupted", "cancelled", "error")
    lone = [] if lone is None else lone

    def first(xs):
        return min(xs, key=lambda m: m["t"], default=None)

    def how_at(m):                                          # how an end tick / a '*' end says the run ended
        if m.get("step") == "*":
            return str(m.get("how") or "stopped")
        if m.get("edge") == "done":
            return "done"
        s = first([x for x in stars if abs(x["t"] - m["t"]) <= TICK_S])     # (pipeline() writes its '*' end, then the error tick)
        return str(s.get("how") or "failed") if s is not None else "failed"

    def sign_of(a, b, other=None):                          # the last sign of life in (a, b) - never the marks of the process that
        return max((float(m["t"]) for m in ms if a + 0.5 < m["t"] < b - 0.5 and m.get("step") != "video"   # took over after it
                    and (other is None or m.get("pid") != other)), default=None)

    def stop(key, a, b, own):                               # how the run of key that began at a (its process: own) ended, by b ->
        ends = sorted((m for m in tk.get(key, []) if m.get("edge") in ("done", "error") and a <= m["t"] <= b), key=lambda m: m["t"])
        s1 = first([m for m in stars if a <= m["t"] <= b])  # (end, how, info) - or None: nothing in [a, b] ends it
        end = ends[0] if ends and (s1 is None or ends[0]["t"] <= s1["t"] + TICK_S) else s1
        if end is None:
            return None
        if own is None or end.get("pid") is None or end.get("pid") == own:
            lone.extend({"t": float(m["t"]), "how": how_at(m), "stage": key} for m in ends if m["t"] > end["t"] + TICK_S)
            return float(end["t"]), how_at(end), {}
        lone.extend({"t": float(m["t"]), "how": how_at(m), "stage": key} for m in ([end] if end not in ends else []) + ends
                    if m["t"] >= end["t"] - TICK_S)          # (another process wrote it: this run's own process left no end)
        sign = sign_of(a, end["t"], end.get("pid"))
        return sign, NO_END, ({"last_sign": sign} if sign is not None else {})

    def no_end(a, b, other=None):
        sign = sign_of(a, b, other)
        return sign, NO_END, ({"last_sign": sign} if sign is not None else {})

    out = {}
    for key, e in st.items():
        if not isinstance(e, dict) or not _num(e.get("started")):
            continue
        a, ps, info = float(e["started"]), [], {}
        own = first([m for m in tk.get(key, []) if m.get("edge") == "running" and abs(m["t"] - a) <= TICK_S])   # (its start tick)
        own = own.get("pid") if own is not None else None
        for m in sorted((m for m in tk.get(key, []) if m.get("again") and m["t"] > a), key=lambda m: m["t"]):
            r = float(m["t"])
            if r <= a:                                      # (two again ticks at one moment: one restart)
                continue
            en, how, x = stop(key, a, r, own) or no_end(a, r, m.get("pid") if m.get("pid") != own else None)
            ps.append((a, en, how, dict(x, **info)))
            a, info, own = r, {"again": True}, m.get("pid")
        if e.get("status") in ("done", "error") and _num(e.get("ended")) and e["ended"] >= a:
            ended = float(e["ended"])
            job_how = ("failed" + (f": {str(job.get('error'))[:140]}" if job.get("error") else "")) if e["status"] == "error" else "done"
            got = stop(key, a, ended + TICK_S, own)
            if got is None or (got[1] != NO_END and got[0] >= ended - TICK_S):
                got = (ended, job_how, {})                  # (its end is job.json's own - or nothing beside it: a job from before the ticks)
            ps.append((a, got[0], got[1], dict(got[2], **info)))
        elif e.get("status") == "pending" or halted:       # (not running now: put back for a later run, or its job stopped)
            en, how, x = stop(key, a, float("inf"), own) or no_end(a, float("inf"))
            ps.append((a, en, how, dict(x, **info)))
        else:                                               # running now (its end is not written yet)
            ps.append((a, None, "", info))
        out[key] = ps
    return out


def _job_runs(job, ms=(), lone=None):
    """the page pipeline's own record (job.json stages: started / ended, split where a stage was started again - _stage_pieces;
    lone: its stops that ran nothing) -> runs: voice-over, transcribe, plan, your approval (wide: a replacement the member asked for
    inside it is the replacement's time); build -> join = the page's own render (its stages' runs end to end are one run - a piece
    of it that wrote no end and left no sign of life keeps the time before it: the run is counted up to that piece's start, its
    last sign of life); and its fetch stage - the subject films, the footage, the AI check and the replacement together: "fall"
    (only when nothing finer is there). "wide" = a stage that holds other steps: never the time their own records hold. "closed" =
    a run before a restart: never running"""
    st = job.get("stages") if isinstance(job.get("stages"), dict) else {}
    pcs = _stage_pieces(job, ms, lone)
    out = []

    def one(key, step, **kw):
        ps = pcs.get(key) or []
        for i, (s, e, how, info) in enumerate(ps):
            out.append(_run(step, s, e, "job.json", how, stage=key, closed=i < len(ps) - 1, **dict(info, **kw)))
    one("upload", "voice")
    one("transcribe", "transcribe")
    one("plan", "plan")
    one("review", "approval", wide=True)
    one("fetch", "footage", wide=True, fall=True,
        note="with the subject films, the AI check and the replacement (the page's 'Find footage' stage: no finer record)")
    b = sorted(((k, p) for k in ("build", "render", "join") for p in pcs.get(k) or []), key=lambda x: x[1][0])
    chain = []                                              # (build -> render -> join: each starts as the one before ends)
    for k, (s, e, how, info) in b:
        if chain and chain[-1]["e"] is not None and s - chain[-1]["e"] <= TICK_S:
            if e is None and how == NO_END:                 # (a piece with no end and no sign of life - a restart in the render or
                chain[-1].update(how=NO_END, last=k, last_sign=chain[-1]["e"])   # the join: the build / render before it stay known)
            else:
                chain[-1].update(e=e, how=how, last=k, last_sign=info.get("last_sign"))
        else:
            chain.append({"s": s, "e": e, "how": how, "last": k, "last_sign": info.get("last_sign"), "again": info.get("again")})
    if chain:
        bj = [st.get(k) if isinstance(st.get(k), dict) else {} for k in ("build", "render", "join")]
        fail = any(x.get("status") == "error" for x in bj)
        if (not fail and bj[2].get("status") != "done" and job.get("status") in ("running", "queued", "review")
                and chain[-1]["how"] in ("", "done")):
            chain[-1].update(e=None, how="")                # (the render goes on until its join is done)
        for i, c in enumerate(chain):
            out.append(_run("render", c["s"], c["e"], "job.json", c["how"], stage="render", wide=True, closed=i < len(chain) - 1,
                            **{k: c[k] for k in ("last_sign", "again") if c.get(k)}))
    return out


def _stage_spans(job, now, ms=()):
    """every page stage's runs [start, end] (for the gaps' words) - a stage started again: each run, never the wait between"""
    out = []
    st = job.get("stages") if isinstance(job.get("stages"), dict) else {}
    for k, ps in _stage_pieces(job, ms).items():
        e = st.get(k) if isinstance(st.get(k), dict) else {}
        for i, (s, en, how, _) in enumerate(ps):
            if en is None and i == len(ps) - 1 and not how and e.get("status") == "running":
                en = now
            if en and en >= s:
                out.append((s, float(en), e.get("label") or LABELS.get(k) or k))
    return out


def _journal(d):
    """this video's footage runs, oldest first, from studio.fetch's own record: one line a run in fetch_times.jsonl + fetch_run.json's
    run while it has no line yet (it runs now, or it was cut off and no run came after it). "work" = the run's WORKING seconds as
    studio.footage counts them ("active": a heartbeat gap far over the beat is the PC asleep, never footage time; a run from before
    that count: its end minus its start). A redo's run is the replacement step, any other the footage step"""
    rows = []
    try:
        with open(os.path.join(d, TIMES_FILE), encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    rows.append(dict(r, _line=True))
    except OSError:
        pass
    last = _j(os.path.join(d, RUN_FILE), {})
    if isinstance(last, dict) and _num(last.get("started")) and not any(r.get("started") == last["started"] for r in rows):
        rows.append(last)
    out = []
    for r in rows:
        if not _num(r.get("started")):
            continue
        s = float(r["started"])
        e = float(r["ended"]) if _num(r.get("ended")) and r["ended"] >= s else None
        beat = float(r["beat"]) if _num(r.get("beat")) and r["beat"] >= s else None
        end = e if e is not None else beat                  # (a run going on / cut off: up to its last sign of life)
        act = float(r["active"]) if _num(r.get("active")) else None
        w = r.get("waited") if isinstance(r.get("waited"), dict) else {}
        how = str(r.get("how") or "")
        out.append(_run("replace" if str(r.get("what") or "").startswith("redo of shot") else "footage", s, e,
                        TIMES_FILE if r.get("_line") else RUN_FILE, how, pid=r.get("pid"), beat=beat, line=bool(r.get("_line")),
                        work=act if act is not None else ((end - s) if end is not None else 0.0),
                        live=e is None and not r.get("_line") and _alive(r.get("pid"), s), what=str(r.get("what") or ""),
                        waited={k: float(w[k]) for k in ("net", "yt") if _num(w.get(k))}, kinds=_kinds(r.get("kinds"))))
    return sorted(out, key=lambda r: r["s"])


KINDS = (("video", "clips"), ("image", "photos"), ("screenshot", "screenshots"))     # (studio.fetch's planned kinds, in the table's words)


def _kinds(v):
    """a run's "kinds" (studio.fetch, 2026-12-02: its finished shots by their PLANNED kind - how many, their seconds on their own
    lanes, how many ended with nothing found) -> the same, only what is well-formed"""
    out = {}
    for k, _ in KINDS:
        x = v.get(k) if isinstance(v, dict) and isinstance(v.get(k), dict) else {}
        if _num(x.get("n")):
            out[k] = {"n": int(x["n"]), "s": float(x["s"]) if _num(x.get("s")) else 0.0,
                      "empty": int(x["empty"]) if _num(x.get("empty")) else 0, "empty_s": float(x["empty_s"]) if _num(x.get("empty_s")) else 0.0}
    return out


_LEDGER = {"review": "check", "look2": "check", "redo": "replace", "cards": "replace", "sound": "sound", "gaps": "sound",
           "assembly": "assembly"}
_L_START, _L_END = {"split", "start", "prompt", "brief", "gaps"}, {"merge", "done", "apply"}    # (= studio/effort.py)


def _ledger(d):
    """effort.json (studio.effort: the agent steps' ledger) -> (runs, the effort note | None). A step's run = its start event -> its
    end, part by part, paired exactly as studio.effort.totals pairs them (a start again replaces the open one; one sound designer
    has no merge: its span ends where the gap step starts) - the table and the LEDGER lines never disagree. A start with no end
    stays open: its agents work, or its end was never recorded. The note: the effort in use when it is Faster (the brain's
    decision with its why, or the member's own choice)"""
    L = _j(os.path.join(d, LEDGER), {})
    L = L if isinstance(L, dict) else {}
    out, opn = [], {}
    for e in L.get("events") if isinstance(L.get("events"), list) else []:
        if not isinstance(e, dict) or not isinstance(e.get("step"), str) or e["step"] not in _LEDGER or not _num(e.get("at")):
            continue
        st, part, at = e["step"], str(e.get("part") or ""), float(e["at"])
        do = e["do"] if isinstance(e.get("do"), str) else None
        if st == "gaps" and ("sound", part) in opn:
            r = opn.pop(("sound", part))
            r["e"], r["how"] = max(at, r["s"]), "done"
        if do in _L_START:
            old = opn.pop((st, part), None)
            if old is not None:
                out.remove(old)
            opn[(st, part)] = _run(_LEDGER[st], at, None, LEDGER, "", what=st, handoff=True)
            out.append(opn[(st, part)])
        elif do in _L_END and (st, part) in opn:
            r = opn.pop((st, part))
            r["e"], r["how"] = max(at, r["s"]), "done"
    br = L.get("brain") if isinstance(L.get("brain"), dict) else {}
    rec = br.get("effort") if isinstance(br.get("effort"), dict) else {}
    note = None
    if rec.get("effort") == "fast":
        note = {"effort": "fast", "by": "brain", "why": " ".join(str(rec.get("why") or "").split())[:240],
                "at": float(rec["at"]) if _num(rec.get("at")) else None}
    elif L.get("effort") == "fast":
        note = {"effort": "fast", "by": "member"}
    return out, note


def _editor(d, job, now):
    """the Editor window's own records -> {"approved": when the member approved the timeline (job.json "editor") | None, "run":
    its Render button's run (editor_render.json: at = the press, where it stands, how it ended) | None}"""
    e = job.get("editor") if isinstance(job.get("editor"), dict) else {}
    out = {"approved": float(e["approved_at"]) if _num(e.get("approved_at")) else None, "run": None}
    try:                                                    # the Editor window's own reading of its run (app/editor.py: one rule -
        from app import editor as AE                        #  its process lives, or "starting" just now; else stopped, cut_off)
        x = AE._render_state(d, now)
        if x is None:
            return out
        if isinstance(x, dict) and _num(x.get("at")) and isinstance(x.get("step"), str):
            out["run"] = {"at": float(x["at"]), "step": x["step"], "on": bool(x.get("on")), "error": str(x.get("error") or "")[:60],
                          "ended": float(x["ended"]) if _num(x.get("ended")) and x["ended"] >= x["at"] else None,
                          "sound": x.get("sound") if x.get("sound") in ("designed", "auto", "off") else ""}
            return out
    except Exception:                                       # noqa: BLE001 - its own reading failed: the same rule read here
        pass
    rs = _j(os.path.join(d, EDITOR_RUN), None)
    if isinstance(rs, dict) and _num(rs.get("at")):
        step = str(rs.get("step") or "")
        on = False
        if step in ("starting", "render", "sound", "finishing"):
            try:                                            # (as app.editor reads it: its process lives, or it started just now)
                from studio.joblock import _alive as alive
                pid = rs.get("pid")
                on = (isinstance(pid, int) and not isinstance(pid, bool) and bool(alive(pid))) or (
                    step == "starting" and now - float(rs["at"]) < 90)
            except Exception:                               # noqa: BLE001
                on = False
        out["run"] = {"at": float(rs["at"]), "step": step if on or step in ("done", "stopped") else "stopped", "on": on,
                      "error": str(rs.get("error") or ("" if on or step in ("done", "stopped") else "cut_off"))[:60],
                      "ended": float(rs["ended"]) if _num(rs.get("ended")) and rs["ended"] >= rs["at"] else None,
                      "sound": rs.get("sound") if rs.get("sound") in ("designed", "auto", "off") else ""}
    return out


def _editor_runs(ed):
    """the Editor window's render run as ONE render run - only when the render left no record of its own (wide: with its sound and
    its delivery)"""
    r = (ed or {}).get("run")
    if not r:
        return []
    how = "done" if r["step"] == "done" else "" if r["on"] else f"stopped ({r['error'] or 'no end written'})"
    return [_run("render", r["at"], r["ended"], EDITOR_RUN, how, wide=True,
                 note="with its sound and its delivery (the Editor window's render run: no finer record)")]


FAST, CLOUD = "fast export", "cloud render"         # (the Render row's two other finishes: studio.fastexport, studio.cloud)


def _fast_runs(d):
    """Fast export's own records (studio.fastexport, out/fast/) -> (its runs as the Render row - wide: its sound pass runs inside it,
    beside the graphics -, how the last one stopped {"at", "error"} | None). A finished export: its record (<name>_premiere/
    manifest.json, capcut.json - written once more as it ends) holds its seconds (stats.times.total) up to that last write; one
    running now: its lock (export.lock '<pid> <start>', touched every 15 s) while that process lives - a lock whose process is gone
    = a run that wrote no end, counted up to the lock's last touch; one that stopped with an error keeps no start (state.json)"""
    fd = os.path.join(d, "out", "fast")
    if not os.path.isdir(fd):
        return [], None
    out = []
    for p in glob.glob(os.path.join(glob.escape(fd), "*_premiere", "manifest.json")) + [os.path.join(fd, "capcut.json")]:
        m = _j(p, None)
        if not isinstance(m, dict) or m.get("kind") != "fast":
            continue
        tm = (m.get("stats") or {}).get("times") if isinstance(m.get("stats"), dict) else None
        tot = tm.get("total") if isinstance(tm, dict) and _num(tm.get("total")) else m.get("seconds")
        try:
            end = os.path.getmtime(p)
        except OSError:
            continue
        if _num(tot) and tot < end:
            out.append(_run("render", end - float(tot), end, FAST, "done", wide=True, note="the Fast export to "
                            + ("CapCut" if p.endswith("capcut.json") else "Premiere Pro") + ": its graphics, its sound pass and the "
                            "project - no full render"))
    lk = os.path.join(fd, "export.lock")
    try:
        with open(lk, encoding="utf-8", errors="replace") as fh:
            pid, t0 = fh.read().split()[:2]
        pid, t0, mt = int(pid), float(t0), os.path.getmtime(lk)
    except (OSError, ValueError):
        pid = None
    if pid and t0 <= mt + 1 and not any(r["e"] >= t0 for r in out):
        on = _alive(pid, t0)
        out.append(_run("render", t0, None, FAST, "" if on else NO_END, wide=True, live=on, **({} if on else {"beat": mt}),
                        note="the Fast export: its graphics, its sound pass and the project - no full render"))
    st = _j(os.path.join(fd, "state.json"), {})
    stop = None
    if (isinstance(st, dict) and st.get("state") == "error" and _num(st.get("at"))
            and not any((r["e"] or float("inf")) >= st["at"] for r in out)):     # (no run of it after that stop)
        stop = {"at": float(st["at"]), "error": " ".join(str(st.get("error") or "").split())[:160]}
    return out, stop


def _cloud_runs(d, vend):
    """a Cloud render's own record (studio.cloud, out/cloud/run.json: its run 'started' -> 'ended', its state) -> its run as the
    Render row (wide: the parts are built and joined here inside it - and a page run's sound pass and app.status done, which writes
    the table BEFORE the run writes its end: a run the video was delivered in (vend: the video's end mark) ends there). A run with
    no end: running while its process lives (out/cloud/state.json's pid), else it wrote no end (its last sign of life: that card's
    last write)"""
    lg = _j(os.path.join(d, "out", "cloud", "run.json"), {})
    if not isinstance(lg, dict) or not _num(lg.get("started")):
        return []
    s, st = float(lg["started"]), str(lg.get("state") or "")
    cs = _j(os.path.join(d, "out", "cloud", "state.json"), {})
    cs = cs if isinstance(cs, dict) else {}
    e = float(lg["ended"]) if st != "running" and _num(lg.get("ended")) and lg["ended"] >= s else None
    err = " ".join(str(cs.get("error") or "").split())[:140]
    how = ({"done": "done", "stopped": "stopped", "box_left": "failed: a rented box could not be confirmed deleted"}.get(st)
           or ("failed" + (f": {err}" if err else ""))) if e is not None else ""
    kw = {}
    if e is None:
        if vend is not None and vend > s:                   # (the page's run: its app.status done wrote the video's end - it ends there)
            e, how = vend, "done"
        elif cs.get("state") not in ("done", "error", "stopped", "box_left", "none") and _alive(cs.get("pid"), s):
            kw["live"] = True                               # (its card still says it works, and its process lives)
        else:
            how = NO_END
            if _num(cs.get("at")) and cs["at"] >= s:
                kw["beat"] = float(cs["at"])
    return [_run("render", s, e, CLOUD, how, wide=True, note="on a rented GPU (Cloud render): its parts built and joined here", **kw)]


def _ap_dir():
    return os.environ.get("RONA_AUTOPILOT_DIR") or os.path.join(ROOT, "library", "autopilot")


def _ap_run(d, job):
    """the Autopilot run this video belongs to (job.json options.autopilot = its id; a Short: autopilot.json "run"), or None"""
    o = job.get("options") if isinstance(job.get("options"), dict) else {}
    rid = o.get("autopilot")
    if not isinstance(rid, str) or not rid.strip():
        a = _j(os.path.join(d, "autopilot.json"), {})
        rid = a.get("run") if isinstance(a, dict) else None
    if not isinstance(rid, str) or not rid.strip():
        return None
    r = _j(os.path.join(_ap_dir(), "runs", os.path.basename(rid.strip()) + ".json"), None)
    return r if isinstance(r, dict) else None


_AP = (("script", "start", ("script requested", "Short script requested")),
       ("script", "end", ("script ready", "Short script ready")),
       ("voice", "start", ("voice-over started",)),
       ("voice", "end", ("voice-over ready",)),
       ("sound", "start", ("sound pass started", "final mix (no sound effects) started")),
       ("sound", "end", ("sound pass done", "final mix done", "ready WITHOUT the sound pass", "sound pass failed")))


OWN_VOICE = ("own recording", "uploaded", "you upload it")    # (studio.autopilot: the member's own voice-over - nothing is spoken)


def _ap_runs(ap):
    """the Autopilot run's log ([[time, words], ...], its last 40) -> runs of script / voice / sound; ERROR ends the open ones. The
    member's own voice-over: {"step": "voice", "own": True} (+ "upload": when it came in on the run's card - add_voice)"""
    out, opn = [], {}
    for it in (ap or {}).get("log") or []:
        if not (isinstance(it, (list, tuple)) and len(it) >= 2 and _num(it[0])):
            continue
        t, msg = float(it[0]), str(it[1])
        if msg.startswith("ERROR:"):
            for r in opn.values():
                r["e"], r["how"] = max(t, r["s"]), "failed: " + msg[6:].strip()[:140]
            opn.clear()
            continue
        if msg.startswith("your voice-over is in"):         # (add_voice: the member's recording uploaded on the run's card)
            out.append({"step": "voice", "own": True, "upload": t})
            continue
        for step, ev, pre in _AP:
            if not msg.startswith(pre):
                continue
            if ev == "start":
                if step not in opn:
                    opn[step] = _run(step, t, None, "Autopilot", "", **({"note": SCRIPT_WAIT} if step == "script" else {}))
                    out.append(opn[step])
            elif step in opn:
                r = opn.pop(step)
                r["e"], r["how"] = max(t, r["s"]), ("failed: " + msg.split(":", 1)[-1].strip()[:140] if "failed" in msg else "done")
            elif step == "voice" and any(w in msg for w in OWN_VOICE):
                out.append({"step": "voice", "own": True})       # (the member's own recording: nothing was spoken)
            break
    return out


def _lab():
    return os.environ.get("RONA_SCRIPT_LAB") or os.path.join(ROOT, "script_lab")


def _script_request(job, ap, d):
    """the Script Reaper request that wrote this video's script -> (request, its id) or (None, None): an Autopilot run's own
    (script_rid), else the one whose result is the request's script_id (the id kept in timetable.json: never searched twice)"""
    rq_dir = os.path.join(_lab(), "requests")
    rid = (ap or {}).get("script_rid")
    if not rid:
        tj = _j(os.path.join(d, JSON_OUT), {})
        rid = tj.get("script_rid") if isinstance(tj, dict) else None
    if isinstance(rid, str) and rid:
        rq = _j(os.path.join(rq_dir, os.path.basename(rid) + ".json"), None)
        if isinstance(rq, dict):
            return rq, rid
    o = job.get("options") if isinstance(job.get("options"), dict) else {}
    sid = o.get("script_id")
    if ap or not isinstance(sid, str) or not sid:
        return None, None
    for p in glob.glob(os.path.join(rq_dir, "*.json")):
        if os.path.basename(p).count(".") != 1:             # (a request's side files: <id>.creators.json)
            continue
        rq = _j(p, None)
        if isinstance(rq, dict) and isinstance(rq.get("result"), dict) and rq["result"].get("script") == sid:
            return rq, os.path.basename(p)[:-5]
    return None, None


SCRIPT_WAIT = "from the request to its save - its wait for a writer is inside it"   # (the request keeps no time its writing began)


def _script_runs(rq):
    if not isinstance(rq, dict) or not _num(rq.get("created")):
        return []
    s = rq.get("status")
    end = rq.get("updated") if s in ("done", "error") and _num(rq.get("updated")) else None
    return [_run("script", rq["created"], end, "script request", "done" if s == "done" else "failed" if s == "error" else "",
                 live=s in ("waiting", "running"), note=SCRIPT_WAIT)]


_LOG_RX = re.compile(r"(\d\d):(\d\d):(\d\d)  (.*)$")
_FILMS = ("films downloaded", "films scanned", "clean takes", "picking moments", "shots placed")


def _log_lines(p):
    """job.log's 'HH:MM:SS  words' lines -> [(time, words)]: the day of each line read back from the file's own time (its last
    line was written then; a line later in the day than the one after it is a day earlier)"""
    try:
        size, mt = os.path.getsize(p), os.path.getmtime(p)
        with open(p, "rb") as fh:
            fh.seek(max(0, size - LOG_READ))
            raw = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    rows = []
    for ln in raw:
        m = _LOG_RX.match(ln)
        if m:
            rows.append((datetime.time(int(m[1]) % 24, int(m[2]) % 60, int(m[3]) % 60), m[4].strip()))
    out, day, nxt = [], datetime.datetime.fromtimestamp(mt).date(), None
    for hms, msg in reversed(rows):
        t = datetime.datetime.combine(day, hms).timestamp()
        if (nxt is None and t > mt + 120) or (nxt is not None and t > nxt + 1800):
            day -= datetime.timedelta(days=1)
            t = datetime.datetime.combine(day, hms).timestamp()
        out.append((t, msg))
        nxt = t
    return out[::-1]


def _log_step(msg):
    """the step a job.log line belongs to, or None (a line of no step - it never cuts a step's run in two)"""
    if msg.startswith("[fetch] subject films:"):
        return "films"
    if msg.startswith("[fetch] shot "):
        return "footage"
    if msg.startswith("[qc] "):
        return "check"
    if msg.startswith("voice-over:"):
        return "voice"
    for lab, step in (("Voice-over: ", "voice"), ("Transcribe voice: ", "transcribe"), ("Plan shots: ", "plan"),
                      ("Footage review: ", "check"), ("Build scenes: ", "render"), ("Render video: ", "render"), ("Finish: ", "render")):
        if msg.startswith(lab):
            return step
    if msg.startswith("Find footage: "):
        return "films" if any(w in msg for w in _FILMS) else "footage"
    return None


def _log_runs(d):
    """job.log -> (approximate runs per step, its video marks): a step's lines in a row (lines of no step in between) are one run,
    from its first line to its last; "Claude started working on it" / "All done." / "ERROR:" are the video's start / end"""
    lines_ = _log_lines(os.path.join(d, "job.log"))
    runs, vid, cur = [], [], None
    for t, msg in lines_:
        if msg.startswith("Claude started working on it"):
            vid.append({"t": t, "ev": "start", "src": "job.log"})
        elif msg == "All done.":
            vid.append({"t": t, "ev": "end", "how": "done", "src": "job.log"})
        elif msg.startswith("ERROR:"):
            vid.append({"t": t, "ev": "end", "how": "failed: " + msg[6:].strip()[:140], "src": "job.log"})
        st = _log_step(msg)
        if st is None:
            continue
        if cur is not None and cur["step"] == st:
            cur["e"] = max(t, cur["s"])
        else:
            cur = _run(st, t, t, "job.log", "done", approx=True, wide=True)
            runs.append(cur)
    return runs, vid


_PROG = {"transcribe": "transcribe", "plan": "plan", "footage": "footage", "linecheck": "check", "build": "render",
         "render": "render", "qc": "render"}
_PROG_ORDER = ("transcribe", "plan", "footage", "linecheck", "build", "render", "qc")


def _progress_runs(d):
    """progress.json -> approximate runs: it keeps each step's LAST update (HH:MM) and the first update's time - a step at 100 %
    ran from the step before's end (the first: from that first update) to its own last update"""
    pj = _j(os.path.join(d, "progress.json"), {})
    st = pj.get("steps") if isinstance(pj, dict) and isinstance(pj.get("steps"), dict) else {}
    t0 = pj.get("started") if isinstance(pj, dict) else None
    if not _num(t0):
        return []
    out, prev, day = [], float(t0), datetime.datetime.fromtimestamp(t0).date()
    for k in _PROG_ORDER:
        e = st.get(k) if isinstance(st.get(k), dict) else {}
        m = re.match(r"(\d\d):(\d\d)$", str(e.get("at") or ""))
        if not m or not isinstance(e.get("pct"), (int, float)) or e["pct"] < 100:
            continue
        t = datetime.datetime.combine(day, datetime.time(int(m[1]) % 24, int(m[2]) % 60)).timestamp()
        while t < prev - 60:                                # (minutes only: past midnight -> the next day)
            day += datetime.timedelta(days=1)
            t = datetime.datetime.combine(day, datetime.time(int(m[1]) % 24, int(m[2]) % 60)).timestamp()
        out.append(_run(_PROG[k], prev, max(t, prev), "progress.json", "done", approx=True, wide=True))
        prev = max(t, prev)
    return out


# ------------------------------------------------------------------ intervals
def _alive(pid, since):
    """the process that wrote a record still runs (a pid Windows gave to a NEWER process is not it)"""
    try:
        from studio.animindex import lock_alive
        return bool(lock_alive(pid, since))
    except Exception:                                       # noqa: BLE001
        return False


def _render_lock(d):
    """a render holds this video's render lock right now (studio.render_parts: .render.<pid>.lock, a heartbeat every 15 s) - the
    assembly line holds it for its whole run"""
    try:
        return any(time.time() - os.path.getmtime(p) < 90 for p in glob.glob(os.path.join(glob.escape(d), ".render.*.lock")))
    except OSError:
        return False


def _union(iv):
    """[(a, b)] -> the same time as non-overlapping, sorted spans"""
    out = []
    for a, b in sorted((a, b) for a, b in iv if b > a):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def _minus(iv, cut):
    """the spans iv without the time of the spans cut"""
    cut, out = _union(cut), []
    for a, b in _union(iv):
        cur = a
        for c, d in cut:
            if d <= cur or c >= b:
                continue
            if c > cur:
                out.append((cur, c))
            cur = max(cur, d)
        if cur < b:
            out.append((cur, b))
    return out


def _secs(iv):
    return sum(b - a for a, b in iv)


# ------------------------------------------------------------------ the table
def _video_state(job, ap, vm):
    """the video as a whole: done / running / waiting / stopped / failed (the Autopilot run first: its sound pass and ready card
    come after the page's job ended)"""
    if ap:
        s = ap.get("stage")
        if s == "ready":
            return "done"
        if s == "error":
            return "failed"
        if s in ("script", "voice", "render", "sound"):
            return "running"
    s = job.get("status")
    if s == "done":
        return "done"
    if s == "error":
        return "failed"
    if s in ("cancelled", "interrupted"):
        return "stopped"
    if s in ("running", "queued", "review"):
        return "running"
    if s == "waiting":
        return "waiting"
    if s in ("sent", "returned"):                           # (Team mode: this video is made on the member's other PC)
        return "sent"
    if vm:
        last = vm[-1]
        if last.get("ev") == "end":
            return "done" if str(last.get("how") or "done") == "done" else "failed"
        return "running"
    return "?"


def _flow(job, ap, ed):
    o = job.get("options") if isinstance(job.get("options"), dict) else {}
    if ap and ap.get("kind") == "shorts" and not job.get("stages"):
        f = "an Autopilot Short, made by the Shorts engine in the Claude console"
    elif ap:
        f = "Autopilot, " + ("the studio's own pipeline" if ap.get("render") == "page" else "made in the Claude console")
    else:
        st = job.get("stages") if isinstance(job.get("stages"), dict) else {}
        page = o.get("runner") != "claude" and (o.get("runner") == "autopilot" or any(
            isinstance(v, dict) and _num(v.get("started")) for v in st.values()))   # (only the page's pipeline writes start times)
        f = "the studio's own pipeline" if page else "made in the Claude console" if job else "?"
    return f + (", rendered from the Editor window" if (ed or {}).get("run") else "")


def _footage_report(d, journal, inner):
    """the footage record against the delivery report's own sum -> {"runs", "work_s": every recorded run's working seconds,
    "footage_s" / "films_s" / "replace_s": the same seconds by row (the subject films a run fetched inside itself are their own
    row), "report_min" / "report_runs": what FOOTAGE SOURCES says (studio.footage.times; None = it gives this video no time),
    "agrees": the report's minutes = the recorded runs' (None: no report to compare)} or None (no footage run recorded)"""
    if not journal:
        return None
    lines_ = [r for r in journal if r.get("line")]
    counted = lines_ or [r for r in journal if r["how"] == "done"][-1:]     # (= studio.footage.times: no line yet -> the last run)
    end = lambda r, b: r["e"] or r.get("beat") or b         # noqa: E731 - (a run going on: its last heartbeat)
    cut = lambda r: sum(max(0.0, min(b, end(r, b)) - a - i) for a, b, i in inner if r["s"] - 1 <= a <= end(r, b) + 1)   # noqa: E731
    f_s = sum(r["work"] - cut(r) for r in journal if r["step"] == "footage")
    r_s = sum(r["work"] - cut(r) for r in journal if r["step"] == "replace")
    out = {"runs": len(journal), "work_s": round(sum(r["work"] for r in journal), 1), "footage_s": round(f_s, 1),
           "films_s": round(sum(cut(r) for r in journal), 1), "replace_s": round(r_s, 1), "report_min": None, "report_runs": None,
           "agrees": None}
    kd = {}                                                 # the runs' own count by planned kind, added up (the lanes' seconds)
    for r in journal:
        for k, x in (r.get("kinds") or {}).items():
            t = kd.setdefault(k, {"n": 0, "s": 0.0, "empty": 0, "empty_s": 0.0})
            for f in t:
                t[f] = round(t[f] + x[f], 1) if f in ("s", "empty_s") else t[f] + x[f]
    if kd:
        out["kinds"] = kd
    try:
        from studio import footage as FP
        rep = FP.times(os.path.basename(os.path.normpath(d)), proj=os.path.dirname(os.path.normpath(os.path.abspath(d))))
    except Exception:                                       # noqa: BLE001 - the report's own sum could not be read: said as "no time"
        rep = {}
    if rep and rep.get("minutes") is not None:
        mine = sum(r["work"] for r in counted) / 60.0
        out.update(report_min=rep["minutes"], report_runs=rep.get("runs"), agrees=abs(mine - rep["minutes"]) <= 0.11)
    return out


def build(slug, pdir=None, now=None):
    """the video's time table as a dict (see the module docstring) - from what its folder (and its Autopilot run) hold now"""
    d = _pd(slug, pdir)
    now = float(now or time.time())
    job = _j(os.path.join(d, "job.json"), {})
    job = job if isinstance(job, dict) else {}
    ap = _safe(_ap_run, None, d, job)                       # (every source by itself: a broken one is one source less)
    ms = _marks(d)
    mruns, vmarks, turns = _safe(_mark_runs, ([], [], []), ms)
    lone = []                                               # (the page's stops that ran nothing: a Resume stopped before its first stage)
    jruns = _safe(_job_runs, [], job, ms, lone)
    journal = _safe(_journal, [], d)
    lruns, effort = _safe(_ledger, ([], None), d)
    ed = _safe(_editor, {"approved": None, "run": None}, d, job, now)
    rq, rq_id = _safe(_script_request, (None, None), job, ap, d)
    apr = _safe(_ap_runs, [], ap)
    own_voice = any(r.get("own") for r in apr)
    own_up = max((r["upload"] for r in apr if r.get("own") and _num(r.get("upload"))), default=None)   # (it came in on the card)
    apr = [r for r in apr if not r.get("own")]
    o_job = job.get("options") if isinstance(job.get("options"), dict) else {}
    edit_json = os.path.isfile(os.path.join(d, "edit.json"))   # (a Viet Documentary: Claude writes its edit.json - its plan - by hand
    hookdoc = o_job.get("style") == "hookdoc" or (edit_json and not os.path.isfile(os.path.join(d, "plan.json")))   # studio.hookdoc)
    short = bool(ap) and ap.get("kind") == "shorts" and not job.get("stages")     # (an Autopilot Short: the Shorts engine makes it in
    #                                                                               the Claude console - its steps keep no times here)
    fruns, fstop = _safe(_fast_runs, ([], None), d)        # (the other finishes: Fast export, Cloud render - their own records)
    cruns = _safe(_cloud_runs, [], d, max((float(m["t"]) for m in vmarks if m.get("ev") == "end"), default=None))
    exact = {k: [] for k in KEYS}
    for r in mruns + [r for r in jruns if not r.get("fall")] + journal + lruns + _safe(_script_runs, [], rq) \
            + [r for r in apr if r["step"] != "script"] + fruns + cruns:
        exact.setdefault(r["step"], []).append(r)
    lazy = {}

    def log_runs():                                         # (job.log / progress.json: read only when a step needs them)
        if "log" not in lazy:
            lazy["log"] = _safe(_log_runs, ([], []), d)
        return lazy["log"]

    def prog_runs():
        if "prog" not in lazy:
            lazy["prog"] = _safe(_progress_runs, [], d)
        return lazy["prog"]

    def fallbacks(k):                                       # the first fallback that knows the step
        tiers = []
        if k == "script":
            tiers.append(lambda: [r for r in apr if r["step"] == "script"])
        if k == "footage":
            tiers.append(lambda: [r for r in jruns if r.get("fall")])
        if k == "render":
            tiers.append(lambda: _editor_runs(ed))
        if k not in ("script", "replace", "approval", "assembly", "sound") and not (k == "render" and exact.get("assembly")):     # (job.log / progress.json never hold these steps)
            tiers += [lambda: [r for r in log_runs()[0] if r["step"] == k], lambda: [r for r in prog_runs() if r["step"] == k]]
        for t in tiers:
            rs = t()
            if rs:
                return rs
        return []
    vm = vmarks                                             # the video's own start / end: its marks, else (a console video
    if not vm and not ap and not jruns:                     #  from before them) job.log's "Claude started" / "All done." lines
        vm = log_runs()[1]
    vstate = _video_state(job, ap, vm)
    live = vstate in ("running", "waiting")
    vend = max((float(m["t"]) for m in vm if m.get("ev") == "end"), default=None)      # (when the video was last finished)
    chosen, fell = {}, set()
    for k in KEYS:
        rs = exact.get(k) or []
        if not rs:
            rs = fallbacks(k)
            if rs:
                fell.add(k)
        chosen[k] = sorted((dict(r) for r in rs), key=lambda r: r["s"])
    # ---- open runs: running only while what works on them still does
    line_on = live and any(r["e"] is None for r in chosen["assembly"]) and _render_lock(d)
    for k in KEYS:                                          # a start handed to agents (plan_agents split, the ledger's steps) has
        keep = []                                           # no process to ask. When its own step went on after it (a newer start,
        for r in chosen[k]:                                 # an end written after it) that record took over: it is dropped
            if r["e"] is None and r.get("handoff") and k != "assembly" and any(
                    x is not r and not (x["e"] is None and x.get("handoff")) and (x["s"] > r["s"] + 1 or (x["e"] or 0) > r["s"] + 1)
                    for x in chosen[k]):
                continue
            keep.append(r)
        chosen[k] = keep
    for k in KEYS:
        for r in chosen[k]:
            if r["e"] is not None:
                continue
            src = r["src"]
            if src in (TIMES_FILE, RUN_FILE, FAST, CLOUD):
                on = bool(r.get("live"))
            elif k == "assembly":
                on = line_on
            elif r.get("handoff"):                          # ... else it runs while the video is being made and no step that
                later = not line_on and any(x["s"] > r["s"] + 1 for k2 in KEYS[KEYS.index(k) + 1:]     # needs its result started
                                            if k2 not in OPTIONAL and k2 != "films" for x in chosen[k2])   # (films: beside the plan)
                on = live and not later
            elif src == "marks":                            # its process lives - while the video is being made, or in a run
                on = (_alive(r.get("pid"), r["s"])          # that began after the video was finished (it is worked on again);
                      and (live or (vend is not None and r["s"] > vend))      # never a start its own process left behind
                      and not any(x["src"] == "marks" and x.get("pid") == r.get("pid") and x["s"] > r["s"] for x in chosen[k]))
            elif src == "job.json":                         # (a run before a restart, or one that stopped: never running)
                on = live and job.get("status") in ("running", "queued", "review") and not r.get("closed") and not r.get("how")
            elif src == "Autopilot":
                on = bool(ap) and ap.get("stage") == k
            elif src == "script request":
                on = bool(r.get("live"))
            elif src == EDITOR_RUN:
                on = bool((ed.get("run") or {}).get("on"))
            else:
                on = False
            r["state"] = "running" if on else "open" if r.get("handoff") else "stopped"
            if not on and not r.get("how"):
                r["how"] = "no end recorded" if r.get("handoff") else "stopped"
    if chosen["approval"] and all(r["e"] is not None and r["e"] - r["s"] < SKIP_S for r in chosen["approval"]):
        chosen["approval"] = []                             # (an auto-approved video never waited for the member: no row, no time)
    # ---- the awake clock: how long the PC slept inside a run, or inside a gap
    pts = [_pt(e) for e in ms] + [_pt(e, e["since"]) for e in ms if _num(e.get("since")) and e["since"] <= e["t"]]
    nowp = ((now,) + _clock()) if abs(now - time.time()) < TICK_S else (now, None, None)   # (a table built for another moment)
    pts = sorted(p for p in pts + [nowp] if p[1] is not None and p[2] is not None)

    def near(t):
        c = [p for p in pts if abs(p[0] - t) <= TICK_S]
        return min(c, key=lambda p: abs(p[0] - t)) if c else None

    def slept(a, b):                                        # by the ticks written beside a record's start / end; None = not known
        p0, p1 = near(a), near(b)
        return _slept(p0, p1) if p0 and p1 and p1[0] > p0[0] else None

    def end_of(r):                                          # where a run's time ends: its end; going on -> now (a footage run:
        if r["e"] is not None:                              # its last heartbeat); stopped -> its last sign of life, if any
            return r["e"]
        if r.get("state") == "running":
            return r.get("beat") or now
        return r.get("beat")

    def idle_of(r, e):                                      # the seconds of [its start, e] the PC did not work
        if r.get("work") is not None:                       # (the footage record's own count - exact, never rounded away)
            return (e - r["s"]) - r["work"]
        if r["e"] is not None and r.get("idle") is not None:
            return r["idle"]                                # (a mark's start and end)
        if r.get("p0") is not None:
            return (_slept(r["p0"], nowp) or 0.0) if e == now else 0.0
        return slept(r["s"], e) or 0.0
    ivs = {}                                                # each run: (start, end, idle, wide, inner films, a footage record's count)
    for k in KEYS:
        ivs[k] = []
        for r in chosen[k]:
            e = end_of(r)
            if e is not None and e > r["s"]:
                ivs[k].append((r["s"], e, idle_of(r, e), bool(r.get("wide")), bool(r.get("inner")), r.get("work") is not None))
    dead = {}                                               # runs that stopped with no end written and no sign of life after their
    for k in KEYS:                                          # start (a process killed, a PC restart): their time is not known - kept
        cov = [(a, b) for a, b, *_ in ivs[k]]               # in sight (the row, its count of runs, the gap they sit in); one that
        dead[k] = [r for r in chosen[k] if r["e"] is None and r.get("state") == "stopped" and end_of(r) is None   # started inside a
                   and not any(a - TICK_S <= r["s"] <= b + TICK_S for a, b in cov)]                                 # counted run is it
    # a fetch's own subject films sit inside its footage / replacement run: their time is the films' row only
    inner = [(a, b, i) for a, b, i, _, inn, _ in ivs["films"] if inn]
    base = {k: _union([(a, b) for a, b, _, w, *_ in ivs[k] if not w]) for k in KEYS}    # what each step's own record holds

    # ---- the PC asleep inside the steps: EACH SLEEP COUNTED ONCE. Two records of one step often overlap - the console's redo (the
    # ledger's redo around its fetch child's journal line), the page's AI check (auto_qc's marks around the review agents' ledger
    # events), a page stage around its command's own span (transcribe, the planner agents), the sound commands inside the ledger's
    # gaps -> apply - and they saw the SAME sleep; a wide stage holds other steps' records (your approval around a Replace)
    def once(ps):
        """[(a, b, idle)] -> the seconds asleep they hold, each sleep once: pieces end to end add up; pieces that overlap saw the
        same sleep - the awake clock across them, else the largest idle (more only where they overlap too little to share it)"""
        tot, grp = 0.0, []
        for p in sorted(ps) + [None]:
            if p is not None and grp and p[0] < max(x[1] for x in grp) - TICK_S:
                grp.append(p)
                continue
            if grp:
                c, z = grp[0][0], max(x[1] for x in grp)
                x = grp[0][2] if len(grp) == 1 else slept(c, z)
                if x is None:
                    twice = sum(b - a for a, b, _ in grp) - _secs(_union([(a, b) for a, b, _ in grp]))
                    x = max(max(i for _, _, i in grp), sum(i for _, _, i in grp) - twice)
                tot += max(0.0, min(z - c, x))
            grp = [p] if p is not None else []
        return tot

    def stretch(c, z, rs):
        """the seconds asleep in the stretch [c, z] of a step's runs rs [(a, b, idle, a footage record's count?)]: footage runs
        only keep the record's own count (what FOOTAGE SOURCES adds up); else the awake clock across it; else once()"""
        if rs and all(x[3] for x in rs):
            return max(0.0, min(z - c, sum(x[2] for x in rs)))
        x = slept(c, z)
        return max(0.0, min(z - c, x)) if x is not None else once([x_[:3] for x_ in rs])

    def spread(iv, i):                                      # (i seconds asleep over the spans iv, by their length)
        L = _secs(iv)
        return [(a, b, i * (b - a) / L if L > 0 else 0.0) for a, b in iv]

    def clip(p, c, z):                                      # (a piece cut to [c, z]: the clock's reading there, else by its length)
        a, b, i = p
        if a >= c and b <= z:
            return p
        a2, b2 = max(a, c), min(b, z)
        x = slept(a2, b2)
        return a2, b2, min(i, x) if x is not None else i * (b2 - a2) / (b - a)
    own, rec = {}, set()                                    # each step's own record (its runs that are no wide stage): per stretch
    for k in KEYS:
        rs = [x for x in ivs[k] if not x[3]]
        ps = []
        for c, z in _union([(a, b) for a, b, *_ in rs]):
            ins = [(a, b, i, fr) for a, b, i, _, _, fr in rs if a >= c - 0.01 and b <= z + 0.01]
            ps.append((c, z, stretch(c, z, ins)))
            if all(x[3] for x in ins):
                rec.add(ps[-1])
        if k in ("footage", "replace") and inner:           # (the films a run fetched inside itself: their time, their sleep - their row)
            hit = [(a, b, i) for a, b, i in inner if any(x - 1 <= a <= y + 1 for x, y, _ in ps)]     # (they began inside it)
            if hit:
                cut, new = [(a, b) for a, b, _ in hit], []
                for c, z, i in ps:
                    sub = spread(_minus([(c, z)], cut), max(0.0, i - sum(j for a, _, j in hit if c - 1 <= a <= z + 1)))
                    if (c, z, i) in rec:
                        rec.update(sub)
                    new += sub
                ps = new
        own[k] = ps
    spans, secs, idle, nruns, pieces = {}, {}, {}, {}, {}
    for k in KEYS:                                          # + a stage / a fallback that holds other steps too (wide): never the time
        ps = list(own[k])                                   #   nor the sleep their own records hold
        wr = [x for x in ivs[k] if x[3]]
        if wr:
            held = ps + [p for k2 in KEYS if k2 != k for p in own[k2]]
            for c, z in _union([(a, b) for a, b, *_ in wr]):
                rest = _minus([(c, z)], [(a, b) for a, b, _ in held])
                if rest:
                    full = stretch(c, z, [(a, b, i, False) for a, b, i, *_ in wr if a >= c - 0.01 and b <= z + 0.01])
                    ps += spread(rest, max(0.0, min(_secs(rest), full - once([clip(p, c, z) for p in held if p[1] > c and p[0] < z]))))
        pieces[k] = sorted(ps)
        spans[k] = _union([(a, b) for a, b, _ in ps])
        u = _union([(a, b) for a, b, *_ in ivs[k]])         # how often it ran: a run inside a run is one, and a run that had
        nruns[k] = (len([x for x in u if x[1] - x[0] >= SKIP_S]) or len(u)) + len(dead[k])   # nothing to do beside real ones is none
        idle[k] = min(_secs(spans[k]), sum(i for _, _, i in ps))
        secs[k] = max(0.0, _secs(spans[k]) - idle[k])
    # the script written before the video (the Script Reaper page, then Make the video): shown, not in the video's time
    starts = [a for k in KEYS if k != "script" for a, _ in spans[k]] + [float(m["t"]) for m in vm if m.get("ev") == "start"]
    if ap and _num(ap.get("created")):
        starts.append(float(ap["created"]))
    v0 = min(starts) if starts else None
    before = bool(spans["script"]) and not ap and v0 is not None and spans["script"][-1][1] <= v0 + 1
    mine = [k for k in KEYS if not (k == "script" and before)]
    counted = [x for k in mine for x in spans[k]]
    ends = [b for _, b in counted] + [float(m["t"]) for m in vm if m.get("ev") == "end"]
    if ap and _num(ap.get("ready_at")) and vstate == "done":
        ends.append(float(ap["ready_at"]))
    first = [a for a, _ in counted] + ([v0] if v0 is not None else []) + [r["s"] for k in mine if k != "script" for r in dead[k]]
    t0 = min(first) if first else None
    fin = max((r["e"] for r in chosen["render"] if r["src"] == FAST and r["how"] == "done"), default=None)
    if (fin is not None and vstate == "running" and not any(r.get("state") == "running" for k in KEYS for r in chosen[k])
            and not any(x["s"] > fin + TICK_S or (x["e"] or 0) > fin + TICK_S for k in KEYS for x in chosen[k])):
        vstate, live = "done", False                        # (a Fast export finished it - no app.status done follows one - and
    else:                                                   #  nothing ran after it)
        fin = None
    going = live or any(r.get("state") == "running" for k in KEYS for r in chosen[k])
    t1 = now if going and t0 is not None else (max(ends) if ends else None)
    stops = []                                              # (one stop is one, however many lines it wrote a moment apart)
    for x in sorted((x for x in lone if t0 is not None and x["t"] >= t0), key=lambda x: x["t"]):
        if not stops or x["t"] - stops[-1]["t"] > TICK_S:
            stops.append(x)
    if not going and stops and (t1 is None or stops[-1]["t"] > t1 + TICK_S):
        t1 = stops[-1]["t"]                                 # (the video stopped again, before a step ran: the wait up to it is a gap)
    busy_iv = _union(counted)
    wall = (t1 - t0) if t0 is not None and t1 is not None and t1 >= t0 else None
    holes = _minus([(t0, t1)], busy_iv) if wall else []
    asleep, allp = 0.0, [p for k in mine for p in pieces[k]]    # (the PC asleep inside a step: per stretch of the busy time, each
    for c, z in busy_iv:                                        #  sleep once - two steps that ran side by side saw the same one)
        ps_ = [p for p in allp if p[0] >= c - 0.01 and p[1] <= z + 0.01]
        x = None if all(p in rec for p in ps_) else slept(c, z)
        asleep += max(0.0, min(z - c, x if x is not None else once(ps_)))
    stg = _safe(_stage_spans, [], job, now, ms)
    who = sorted(((a, b, k) for k in mine for a, b in spans[k]), key=lambda x: x[0])
    run = ed.get("run") or {}
    gaps = []
    for a, b in holes:
        prv = max((x for x in who if x[1] <= a + 1), key=lambda x: x[1], default=None)
        nxt = min((x for x in who if x[0] >= b - 1), key=lambda x: x[0], default=None)
        g = {"start": round(a, 1), "end": round(b, 1), "secs": round(b - a, 1), "after": prv[2] if prv else None,
             "before": nxt[2] if nxt else None}
        cover = max(stg, key=lambda s_: max(0.0, min(b, s_[1]) - max(a, s_[0])), default=None)
        if cover and min(b, cover[1]) - max(a, cover[0]) >= 0.5 * (b - a):
            g["stage"] = cover[2]
        w = sum(max(0.0, min(b, y) - max(a, x)) for x, y in turns)
        if w >= NOISE_S:
            g["waited_turn"] = round(w, 1)
        sl = slept(a, b)
        if sl is not None and sl >= GAP_MIN_S:
            g["asleep_s"] = round(min(sl, b - a), 1)
        if ed.get("approved") and a - TICK_S <= ed["approved"] <= b + TICK_S:
            g["approved"] = round(ed["approved"], 1)
        if run and a - TICK_S <= run["at"] <= b + TICK_S:
            g["render_pressed"] = round(run["at"], 1)
        dd = [{"step": k, "at": round(r["s"], 1)} for k in mine for r in dead[k] if a - TICK_S <= r["s"] <= b + TICK_S]
        if dd:                                              # (a run that started here and wrote no end: its time is not known)
            g["dead"] = sorted(dd, key=lambda x: x["at"])
        ag = [{"step": k, "at": round(r["s"], 1)} for k in mine for r in chosen[k] if r.get("again") and abs(r["s"] - b) <= TICK_S]
        if ag:                                              # (a page stage started again here: Resume, Try again, a restart)
            g["again"] = ag[0]
        so = [{"at": round(x["t"], 1), "how": str(x.get("how") or "stopped")[:160]} for x in stops if a - TICK_S <= x["t"] <= b + TICK_S]
        if so:                                              # (the video started again here and stopped before a step ran)
            g["stops"] = so
        if short and spans["script"] and a >= spans["script"][-1][1] - 1:
            g["engine"] = True                              # (an Autopilot Short after its script: the Shorts engine made it then)
        if own_up is not None and a - TICK_S <= own_up <= b + TICK_S:
            g["voice_in"] = round(own_up, 1)                # (Autopilot: the wait for the member's own voice-over, uploaded on its card)
        gaps.append(g)
    cur = max(((r["s"], k) for k in KEYS for r in chosen[k] if r.get("state") == "running"), default=None)
    order = HOOK_ORDER if hookdoc else KEYS                 # (the flow's own order of its steps)
    last_k = max(((r["s"], k) for k in order for r in chosen[k]), default=None)    # (the step that started last: the ones before it
    pos = order.index(last_k[1]) if last_k else -1                                 #  with no record were not run, the ones after not yet)
    if last_k and last_k[1] == "sound" and not chosen["render"]:   # (the sound brief comes BEFORE the render - the sound-design skill:
        pos = order.index("render") - 0.5                  #  the render starts while its designers work - the render is not yet)

    def page_mix():                                         # a page video with its sound effects on: app/jobs.py s_render mixes
        o = job.get("options") if isinstance(job.get("options"), dict) else {}   # them into its render (no sound step of its own -
        if ap or o.get("autopilot") or o.get("sound_pass") or not any(r["src"] == "job.json" for r in chosen["render"]):
            return False                                    # Autopilot runs its own pass; "Without sound effects": the join's mix)
        try:
            from studio.sounddesign import sfx_value
            return sfx_value(o.get("sfx")) is not False
        except Exception:                                   # noqa: BLE001
            return False

    def noop(r):                                            # a run that had nothing to do (a redo's fetch whose subject films were
        return r["e"] is not None and r["e"] - r["s"] < SKIP_S and str(r.get("how") or "done") == "done"   # there already)

    def clocked(x):                                         # a record whose own clock reads its sleep: a mark's start / end, a
        if x.get("src") == "marks":                         # ledger event's ticks
            return bool(x.get("p0")) and x["p0"][1] is not None and x["e"] is not None
        return x.get("src") == LEDGER and end_of(x) is not None and slept(x["s"], end_of(x)) is not None
    rows = []
    for k, lab in STEPS:
        rs = chosen[k]
        crs = [r for r in rs if not noop(r)] or rs          # (its counted runs: where its row starts and ends - as nruns counts them)
        row = {"key": k, "label": lab, "runs": max(nruns.get(k) or 0, 1) if rs else 0, "src": sorted({r["src"] for r in rs}),
               "approx": k in fell and any(r.get("approx") for r in rs),
               "start": min((r["s"] for r in crs if (end_of(r) or 0) > r["s"]), default=crs[0]["s"]) if rs else None, "end": None,
               "secs": round(secs[k], 1)}
        if not rs:
            if k in OPTIONAL:
                continue
            fast = k == "sound" and any(r["src"] == FAST for r in chosen["render"])   # (Fast export: its sound pass inside it)
            j = order.index(k) if k in order else None     # (a step this flow never has: a Viet Documentary's AI check - not run)
            row["state"] = ("inside" if (k == "render" and chosen["assembly"]) or (k == "sound" and page_mix()) or fast else
                            "engine" if short and k != "script" else       # (an Autopilot Short: the Shorts engine's own steps)
                            "not run" if j is None else
                            "not yet" if live and j > pos else "not run" if vstate == "done" or j < pos else "not reached")
            if fast:
                row["inside"] = FAST
            o_ = job.get("options") if isinstance(job.get("options"), dict) else {}
            up = (job.get("stages") if isinstance(job.get("stages"), dict) else {}).get("upload")
            if (k == "voice" and job.get("audio") and o_.get("script_id") and o_.get("voice") != "uploaded" and not ap
                    and not o_.get("autopilot") and not (isinstance(up, dict) and _num(up.get("started")))):
                row["state"] = "before"                     # (the Script Reaper's Make the video: studio.scripter.to_video spoke it
            elif k == "voice" and own_voice:                #  first)
                row["note"] = ("your own recording" + (f", uploaded on the Autopilot card at {_clk(own_up)}" if own_up else "")
                               + ": nothing was spoken")
            elif k == "voice" and job.get("audio") and o_.get("voice") in (None, "", "uploaded"):
                row["note"] = "the voice-over came with the request: nothing was spoken"
            elif k == "script" and job and os.path.isfile(os.path.join(d, "script.txt")):
                row["state"] = "given"                      # (the request's own script: app.status new --script, HOME, the chat)
            elif k == "plan" and hookdoc and edit_json:
                row["state"] = "by hand"                    # (a Viet Documentary: Claude writes its edit.json - no record of it)
            elif k == "render" and fstop and row["state"] in ("not run", "not reached", "not yet"):
                row["state"], row["fast_stop"] = "no time", fstop   # (a Fast export that stopped: its start is not recorded)
            row["secs"] = None
            rows.append(row)
            continue
        cov_k = [(a, b) for a, b, *_ in ivs[k]]            # (a start with no end, no sign of life, inside a counted run of the step -
        last = next((r for r in reversed(rs) if not (     #  a stage's planner child cut off with it: that same run, never its last)
            r["e"] is None and r.get("state") == "stopped" and end_of(r) is None
            and any(a - TICK_S <= r["s"] <= b + TICK_S for a, b in cov_k))), rs[-1])
        how = str(last.get("how") or "")
        lost = [round(r["s"], 1) for r in dead[k] if r is not last]
        if lost:                                            # (an earlier run of it that wrote no end: said, its time not known)
            row["dead"] = lost
        cut = len([r for r in rs if r is not last and r["e"] is not None and str(r.get("how") or "").startswith((NO_END, "cut off"))])
        if cut:                                             # (an earlier run with no end written, counted to its last sign of life)
            row["cut"] = cut
        if any(r.get("src") in ("Autopilot", "script request") and end_of(r) is not None and end_of(r) - r["s"] >= GAP_MIN_S
               and slept(r["s"], end_of(r)) is None and not any(
                   x is not r and clocked(x) and r["s"] - TICK_S <= x["s"] and end_of(x) <= end_of(r) + TICK_S for x in rs)
               for r in rs):
            row["sleep_unknown"] = True                     # (no awake-clock reading at its ends - before the video's folder existed -
            #                                                 nor a record inside it that has one: Autopilot's sound pass around its
            #                                                 studio.sounddesign command reads that command's own)
        if any(r.get("state") == "running" for r in rs):
            row["state"] = "running"
            row["since"] = max(r["s"] for r in rs if r.get("state") == "running")
        elif last.get("state") == "stopped" or how.startswith(("stopped", "cancelled", "cut off")):
            row["state"], row["how"] = "stopped", how or "stopped"
            if last["e"] is None and last.get("beat"):
                row["last_sign"] = last["beat"]
        elif how.startswith(("failed", "error")) and k == "approval":   # (your wait did not fail: what failed inside it is FAILED on
            rep = [r for r in chosen["replace"] if str(r.get("how") or "").startswith(("failed", "error"))   #  its own row - a Replace)
                   and last["s"] - TICK_S <= r["s"] <= (last["e"] or now) + TICK_S]
            err = re.sub(r"^(failed|error):?\s*", "", how)[:80].rstrip()   # (80: with its 53-character frame the words stay under
            #                                                                  _row_words' 140 - the closing bracket is never cut off)
            row["state"], row["how"] = "stopped", ("stopped (the Replace inside it failed)" if rep else
                                                    f"stopped (the video stopped with an error during it{': ' + err if err else ''})")
        elif how.startswith(("failed", "error")):
            row["state"], row["how"] = "failed", how
        elif last.get("state") == "open":
            row["state"] = "open"
        elif all(r["e"] is not None and r["e"] - r["s"] < SKIP_S for r in rs):
            row["state"] = "skipped"
        else:
            row["state"] = "done"
        if row["state"] != "running" and not (row["state"] in ("stopped", "open") and last["e"] is None):
            row["end"] = max((r["e"] for r in crs if r["e"] is not None), default=None)     # (its last run wrote no end: none)
        if idle[k] >= GAP_MIN_S:
            row["asleep_s"] = round(idle[k], 1)
        if k == "script" and before:
            row["before"] = True
        notes = [r.get("note") for r in rs if r.get("note")]
        if k in ("footage", "replace") and any(x - 1 <= a <= y + 1 and b - a >= SKIP_S for a, b, _ in inner for x, y in base[k]):
            notes.append("without the subject films inside it (their own row)")
        wt = {w: round(sum((r.get("waited") or {}).get(w, 0.0) for r in rs), 1) for w in ("net", "yt")}
        if any(v >= GAP_MIN_S for v in wt.values()):
            row["waited"] = {w: v for w, v in wt.items() if v >= GAP_MIN_S}
        if k == "sound" and run.get("sound"):
            notes.append({"designed": "the designed sound pass, mixed", "auto": "the automatic sound pass",
                          "off": "voice + music only (the member's choice)"}[run["sound"]])
        if notes:
            row["note"] = notes[0]
        rows.append(row)
    sum_steps = sum(r["secs"] or 0 for r in rows if not r.get("before"))
    kit = (ap or {}).get("kit") if isinstance((ap or {}).get("kit"), dict) else {}
    tab = {"v": 1, "slug": slug, "title": job.get("title") or kit.get("title"),
           "flow": _flow(job, ap, ed) + (", finished by its Fast export" if fin else ""), "video": vstate,
           "built": round(now, 1), "start": round(t0, 1) if t0 else None,
           "end": round(t1, 1) if t1 and not going else None, "going": bool(going),
           "wall_s": round(wall, 1) if wall is not None else None, "busy_s": round(_secs(busy_iv) - asleep, 1),
           "asleep_s": round(asleep, 1), "gap_s": round(_secs(holes), 1), "steps_s": round(sum_steps, 1), "steps": rows,
           "gaps": gaps, "current": cur[1] if cur else None, "marks": bool(ms),
           "unmarked": bool(job) and not short and vstate != "sent" and not any(       # (a video started before the table: its
               m.get("step") == "video" or (m.get("step") == "clock" and m.get("stage")) for m in ms),   # flow writes marks, none here)
           "footage": _safe(_footage_report, None, d, journal, inner)}
    if chosen["approval"]:                                  # (the member's own wait for the Approve - inside the steps' busy time, said
        tab["approval_s"] = round(min(secs["approval"], max(0.0, tab["busy_s"])), 1)   # apart: never read as the studio's work)
    if effort:
        tab["effort"] = effort
    if ed.get("approved") or run:
        tab["editor"] = {"approved": ed.get("approved"), "run": run or None}
    if rq_id:
        tab["script_rid"] = rq_id
    if job.get("created") and _num(job.get("created")):
        tab["requested"] = round(float(job["created"]), 1)
    return tab


# ------------------------------------------------------------------ words
def _hms(t, approx=False):
    if not t:
        return "-"
    return ("~" if approx else "") + time.strftime("%m-%d %H:%M:%S", time.localtime(t))


def _clk(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def dur(s):
    """seconds -> '3 h 14 min' / '18 min 29 s' / '45 s'"""
    if s is None:
        return "?"
    s = int(round(max(0.0, float(s))))
    if s >= 3600:
        return f"{s // 3600} h {s % 3600 // 60:02d} min"
    if s >= 60:
        return f"{s // 60} min {s % 60:02d} s"
    return f"{s} s"


def _row_words(r):
    st = r["state"]
    if st in ("not run", "not yet", "not reached"):
        return st + (f" ({r['note']})" if r.get("note") else "")
    if st == "before":
        return "spoken before this video (the Script Reaper's voice-over) - its time is not in this video's records"
    if st == "engine":
        return "made by the Shorts engine - not timed here"
    if st == "given":
        return "came with the request (not timed here)"
    if st == "by hand":
        return "written by Claude (edit.json) - not timed here"
    if st == "no time":
        x = r.get("fast_stop") or {}
        return (f"no time recorded - a Fast export stopped at {_clk(x['at'])}, its start not recorded"
                + (f" ({x['error']})" if x.get("error") else "")) if x.get("at") else "no time recorded"
    if st == "inside":
        return ("inside the Fast export (its sound pass runs beside its graphics: no time of its own)" if r.get("inside") == FAST else
                "inside the render (the page mixes its sound effects into the render: no time of its own)" if r.get("key") == "sound"
                else "inside the assembly line (its parts render while the footage is found: no time of its own)")
    dead = r.get("dead") or []
    n = r["runs"] - len(dead)                               # (the runs with a time; the ones that wrote no end are said apart)
    many = f" ({n} runs)" if n > 1 else ""
    slept = f" (+ {dur(r['asleep_s'])} the PC was asleep inside it: not counted)" if r.get("asleep_s") else ""
    unk = " (the PC's sleep inside it is not known)" if r.get("sleep_unknown") and not r.get("asleep_s") and not r.get("before") else ""
    lost = (f" + {len(dead)} run{'s' if len(dead) > 1 else ''} STOPPED with no end written (started "
            f"{', '.join(_clk(x) for x in dead)} - {'its' if len(dead) == 1 else 'their'} time is not known)") if dead else ""
    cut = (f" - {r['cut']} run{'s' if r['cut'] > 1 else ''} of it STOPPED with no end written: counted up to "
           f"{'its' if r['cut'] == 1 else 'their'} last sign of life") if r.get("cut") else ""
    if st == "running":
        return f"running {dur(r['secs'])}{many}{slept}{unk}{lost}{cut}"
    if st == "skipped":
        return "skipped (nothing to do)" + lost
    t = dur(r["secs"]) + many + slept + unk + lost + cut
    how = re.sub(r"^(failed|error)(:\s*|$)", "", str(r.get("how") or ""))[:140]     # ("FAILED (error)" -> "FAILED")
    if st == "stopped":
        if r.get("end") and how == NO_END:
            return f"{t} - STOPPED - no end written: counted up to its last sign of life ({_clk(r['end'])})"
        if r.get("end"):
            why = re.sub(r"^stopped\s*[:-]?\s*", "", how)   # ("stopped (check)" -> "STOPPED (check)", never "STOPPED (stopped (check))")
            return f"{t} - STOPPED" + ((f" {why}" if why.startswith("(") and why.endswith(")") else f" ({why})") if why else "")
        sign = f", last sign of life {_clk(r['last_sign'])}" if r.get("last_sign") else ""
        return ((f"{t} recorded, then " if r.get("secs") else "") + "STOPPED - no end written"
                + (f" ({how})" if how and how not in ("stopped", "cut off - no end written", NO_END) else "") + sign
                + ": its process ended (stopped from outside, a crash or a restart)")
    if st == "failed":
        return f"{t} - FAILED" + (f" ({how})" if how else "")
    if st == "open":
        return (f"{t} recorded, then a start with " if r.get("secs") else "started - ") + "no end recorded"
    w = r.get("waited") or {}
    waited = ", ".join(x for x in (f"{dur(w['net'])} waiting for the internet" if w.get("net") else "",
                                   f"{dur(w['yt'])} waiting for YouTube" if w.get("yt") else "") if x)
    return (t + (" - written before this video, not in its time" if r.get("before") else "")
            + (f" - of it {waited}" if waited else "") + (f" - {r['note']}" if r.get("note") else ""))


def _gap_words(g):
    where = (f"between two runs of {LABEL.get(g['after'], g['after'])}" if g.get("after") and g.get("after") == g.get("before") else
             f"between {LABEL.get(g['after'], g['after'])} and {LABEL.get(g['before'], g['before'])}" if g.get("after") and
             g.get("before") else f"before {LABEL.get(g['before'], g['before'])}" if g.get("before") else
             f"after {LABEL.get(g['after'], g['after'])}" if g.get("after") else "no step with a recorded time")
    extra = [f"the PC was asleep for {dur(g['asleep_s'])} of it" if g.get("asleep_s") else "",
             f"the page's '{g['stage']}' stage ran then" if g.get("stage") else "",
             f"{dur(g['waited_turn'])} of it waiting for its turn to source footage" if g.get("waited_turn") else "",
             f"Render pressed in the Editor window at {_clk(g['render_pressed'])}" if g.get("render_pressed") else
             f"the timeline approved in the Editor window at {_clk(g['approved'])}" if g.get("approved") else "",
             "; ".join(f"a run of {LABEL.get(x['step'], x['step'])} started {_clk(x['at'])} and wrote no end (its time is not known)"
                       for x in g.get("dead") or []),
             "; ".join(f"the video was started again and stopped at {_clk(x['at'])} before a step ran ({x['how']})"
                       for x in g.get("stops") or []),
             f"{LABEL.get(g['again']['step'], g['again']['step'])} started again at {_clk(g['again']['at'])} (Resume, Autopilot's "
             f"Try again or a studio restart)" if g.get("again") else "",
             "the Shorts engine made the Short then (its steps are not timed here)" if g.get("engine") else "",
             f"your own voice-over came in at {_clk(g['voice_in'])} (uploaded on the Autopilot card: the wait for it)"
             if g.get("voice_in") else ""]
    extra = "; ".join(x for x in extra if x)
    return f"    {dur(g['secs']):>14}  {where} ({_clk(g['start'])} -> {_clk(g['end'])})" + (f" - {extra}" if extra else "")


COLS = f"  {'step':<14} {'start':<15} {'end':<15} time"


def _head(tab):
    vs = {"done": "done", "running": "still being made", "waiting": "waiting to start", "stopped": "stopped", "failed": "stopped "
          "with an error", "sent": "made on the other PC (Team mode)", "?": "state unknown"}.get(tab["video"], tab["video"])
    return f"{tab['slug']}" + (f" - {tab['title']}" if tab.get("title") else "") + f" ({tab['flow']}): {vs}"


def _row_line(r):
    ap = r.get("approx")
    return (f"  {r['label']:<14} {_hms(r.get('start'), ap):<15} "
            f"{('now' if r['state'] == 'running' else _hms(r.get('end'), ap)):<15} {_row_words(r)}")


def _wall_line(tab):
    going = tab.get("going")
    if tab.get("wall_s") is None:
        return "  WALL TIME      - nothing recorded yet"
    over = tab["steps_s"] - tab["busy_s"]
    return (f"  {'WALL TIME':<14} {_hms(tab['start']):<15} {('now' if going else _hms(tab.get('end'))):<15} {dur(tab['wall_s'])}"
            + (" so far" if going else "") + f" - steps busy {dur(tab['busy_s'])}"
            + (f" (of it your approval {dur(tab['approval_s'])}: your own wait for the Approve)" if tab.get("approval_s", 0) >= GAP_MIN_S
               else "")
            + (f", the PC asleep inside a step {dur(tab['asleep_s'])}" if tab.get("asleep_s", 0) >= GAP_MIN_S else "")
            + f", gaps {dur(tab['gap_s'])}"
            + (f" (steps ran at the same time for {dur(over)})" if over >= GAP_MIN_S else ""))


def lines(tab, max_gaps=None, written=False):
    """the table in plain lines (timetable.txt - written: its header says when it was written, a table read later may be old;
    the TIMES block of app.status check: max_gaps = only its longest gaps)"""
    out = [f"TIME TABLE {_head(tab)}" + (f" (written {_hms(tab['built'])})" if written and tab.get("built") else ""), COLS]
    out += [_row_line(r) for r in tab["steps"]]
    out.append(_wall_line(tab))
    big = [g for g in tab["gaps"] if g["secs"] >= GAP_MIN_S]
    if big:
        show = big if not max_gaps or len(big) <= max_gaps else sorted(sorted(big, key=lambda g: -g["secs"])[:max_gaps],
                                                                         key=lambda g: g["start"])
        out.append(f"  GAPS - {len(big)} of a minute or more, when no step recorded here ran"
                   + (f" (the {len(show)} longest - projects/{tab['slug']}/{TXT_OUT} lists every one)" if len(show) < len(big) else "") + ":")
        out += [_gap_words(g) for g in show]
    f = tab.get("footage")
    if f and f.get("report_min") is not None:
        try:
            from studio.footage import dur as _fdur
            rep = _fdur(f["report_min"])
        except Exception:                                   # noqa: BLE001
            rep = dur(f["report_min"] * 60)
        parts = [f"Footage {dur(f['footage_s'])}"] + ([f"the subject films inside its runs {dur(f['films_s'])}"]
                                                      if f["films_s"] >= SKIP_S else []) + (
            [f"the replacement's own runs {dur(f['replace_s'])}"] if f["replace_s"] > 0 else [])
        out.append(f"  FOOTAGE SOURCES (the delivery report) counts {rep}" + (f" in {f['report_runs']} runs" if (f.get("report_runs") or 0) > 1
                                                                              else "") + " - the same record, the runs' working "
                   "time: " + " + ".join(parts) + ("" if f.get("agrees") else f" - THE TWO DISAGREE (the recorded runs add up to "
                                                   f"{dur(f['work_s'])} here): report it as a bug"))
    elif f and tab["video"] == "done":
        out.append("  FOOTAGE SOURCES (the delivery report) gives this video no time: its recorded runs do not cover all its shots "
                   "(a first fetch from before the record)")
    kd = (f or {}).get("kinds") or {}
    if kd:                                                  # (the runs' own count by PLANNED kind: what a clip / a photo shot costs)
        out.append("  FOOTAGE BY PLANNED KIND (each shot's seconds on its own lane - the lanes run side by side): " + ", ".join(
            f"{nm} {kd[k]['n']} shots in {dur(kd[k]['s'])} ({dur(kd[k]['s'] / kd[k]['n'])} a shot"
            + (f"; {kd[k]['empty']} ended empty: {dur(kd[k]['empty_s'])}" if kd[k]["empty"] else "") + ")" for k, nm in KINDS if k in kd))
    e = tab.get("effort")
    if e:
        out.append("  EFFORT Faster (a lighter review)" + (
            " - by itself" + (f" since {_hms(e['at'])}" if e.get("at") else "") + (f": {e['why']}" if e.get("why") else "")
            if e.get("by") == "brain" else " - the member's choice"))
    r = (tab.get("editor") or {}).get("run")
    if r:
        out.append(f"  EDITOR RENDER started {_hms(r['at'])} by the Render button of the Editor window: "
                   + (f"running ({r['step']})" if r.get("on") else
                      f"finished {_hms(r.get('ended'))} - its render, its sound and its delivery in {dur(r['ended'] - r['at'])}"
                      if r["step"] == "done" and r.get("ended") else
                      f"STOPPED ({r.get('error') or 'no reason written'})" + (f" at {_hms(r['ended'])}" if r.get("ended") else "")
                      + f" - projects/{tab['slug']}/editor_render.log says why"))
    if any(r_.get("approx") for r_ in tab["steps"]):
        out.append("  ~ = approximate (from job.log / progress.json: this step wrote no start / end of its own)")
    if tab.get("unmarked"):                                 # (a flow that writes marks, none here: from before the table)
        out.append("  (this video started before the time table: a step with no record may still have run)")
    return out


def write_table(slug, pdir=None):
    """build the table and write projects/<slug>/timetable.json + timetable.txt -> the table, or None (another desk's request, no
    video folder, RONA_TIMETABLE=0, anything failing - never raised)"""
    try:
        if _off():
            return None
        d = _pd(slug, pdir)
        if not os.path.isdir(d) or not _video_dir(d):
            return None
        job = _j(os.path.join(d, "job.json"), {})
        if isinstance(job, dict) and job.get("kind") in TOOLS:
            return None
        tab = build(slug, d)
        if not os.path.isdir(d):                            # (deleted while the table was built: jsonio would make the folder again)
            return None
        from studio import jsonio as JIO
        JIO.write_json(os.path.join(d, JSON_OUT), tab, indent=1, ensure_ascii=False)
        JIO.write_text(os.path.join(d, TXT_OUT), "\n".join(lines(tab, written=True)) + "\n")
        return tab
    except Exception:                                       # noqa: BLE001 - the time table never stops a step
        return None


def check_lines(slug, pdir=None, full=False):
    """app.status check <slug>: the TIMES block (read only - nothing written; built now) -> lines. While the video is being made
    (a check every few minutes watches a long step - the make-video skill): only the step running now (or the one that ended
    last) and the wall time so far, a few lines; the whole table once the video is done or stopped, or with full=True (`check
    <slug> --times`) - and always in projects/<slug>/timetable.txt. RONA_TIMETABLE=0: no block"""
    try:
        if _off():
            return []
        d = _pd(slug, pdir)
        job = _j(os.path.join(d, "job.json"), {})
        if isinstance(job, dict) and job.get("kind") in TOOLS:
            return []
        tab = build(slug, d)
        if tab.get("wall_s") is None and not any(r.get("runs") for r in tab["steps"]):
            return []                                       # (nothing recorded at all: a watch / reaper folder - no block)
        if tab.get("going") and not full:
            now_ = [r for r in tab["steps"] if r["state"] == "running"] or sorted(
                (r for r in tab["steps"] if r.get("start")), key=lambda r: r.get("end") or r["start"])[-1:]
            return ([f"TIMES ({_head(tab)} - the step running now; every step: python -m app.status check {slug} --times, or "
                     f"projects/{slug}/{TXT_OUT}):", COLS] + [_row_line(r) for r in now_] + [_wall_line(tab)])
        ls = lines(tab, CHECK_GAPS)
        return ["TIMES (" + ls[0][len("TIME TABLE "):] + f" - projects/{slug}/{TXT_OUT}):"] + ls[1:]
    except Exception as e:                                  # noqa: BLE001 - never stops the check
        return [f"TIMES: the time table could not be built ({type(e).__name__})"]


def running_lines(proj=None, now=None):
    """app.status check (no slug): every video being made right now - the step it is on and for how long - one line each
    (RONA_TIMETABLE=0: check's usage line, as before the table)"""
    if _off():
        return ["usage: python -m app.status check <slug> ..."]
    proj = proj or os.path.join(ROOT, "projects")
    now = now or time.time()
    out, seen = [], set()
    try:
        apruns = []
        for p in glob.glob(os.path.join(_ap_dir(), "runs", "*.json")):
            r = _j(p, None)
            if isinstance(r, dict) and r.get("stage") in ("script", "voice", "render", "sound"):
                apruns.append(r)
        for r in sorted(apruns, key=lambda r: r.get("created") if _num(r.get("created")) else 0):
            slug = r.get("slug")
            if slug and isinstance(slug, str) and os.path.isdir(os.path.join(proj, slug)):
                seen.add(slug)
                out.append(_safe(_one_line, f"  {slug}: (its time table could not be read)", slug, os.path.join(proj, slug), now))
                continue
            ln = [x for x in _safe(_ap_runs, [], r) if x.get("e") is None and not x.get("own")]
            title = ((r.get("kit") or {}).get("title") if isinstance(r.get("kit"), dict) else None) or r.get("id")
            step = ln[-1]["step"] if ln else r.get("stage")
            since = ln[-1]["s"] if ln else r.get("created")
            out.append(f"  Autopilot {r.get('id')} ({str(title)[:60]}): {LABEL.get(step, step)} "
                       + (f"running {dur(now - since)} (since {_clk(since)})" if _num(since)
                          else f"({r.get('detail') or 'no time recorded'})") + " - no project folder yet")
        for jp in sorted(glob.glob(os.path.join(proj, "*", "job.json"))):
            slug = os.path.basename(os.path.dirname(jp))
            if slug in seen:
                continue
            j = _j(jp, {})
            if not isinstance(j, dict) or j.get("kind") in TOOLS or j.get("status") not in ("running", "queued", "review"):
                continue
            out.append(_safe(_one_line, f"  {slug}: (its time table could not be read)", slug, os.path.dirname(jp), now))
    except Exception as e:                                  # noqa: BLE001
        out.append(f"  (the list could not be read: {type(e).__name__})")
    return (["VIDEOS BEING MADE (python -m app.status check <slug> for one's whole time table):"] + out) if out else \
        ["VIDEOS BEING MADE: none - no video is being made right now"]


def _one_line(slug, d, now):
    tab = build(slug, d, now)
    so_far = f"the video {dur(tab['wall_s'])} so far" if tab.get("wall_s") is not None else "nothing recorded yet"
    run = [r for r in tab["steps"] if r["state"] == "running"]
    if run:
        r = max(run, key=lambda r: r.get("since") or r.get("start") or 0)
        return f"  {slug}: {r['label']} running {dur(r['secs'])} (since {_clk(r.get('since') or r['start'])}) - {so_far}"
    seen = [r for r in tab["steps"] if r.get("start")]
    if seen:
        r = max(seen, key=lambda r: r.get("end") or r["start"])
        if r["state"] in ("stopped", "failed"):
            return (f"  {slug}: {r['label']} {'STOPPED' if r['state'] == 'stopped' else 'FAILED'}, nothing recorded runs now (python -m "
                    f"app.status check {slug}: its VERDICT says how it carries on) - {so_far}")
        if r.get("end"):
            return f"  {slug}: between steps - {r['label']} ended {dur(now - r['end'])} ago, nothing recorded runs now - {so_far}"
    return f"  {slug}: {tab['video']} - {so_far}"


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    d_ = _pd(a[0])
    if not os.path.isdir(d_):
        sys.exit(f"no project {a[0]}")
    w_ = write_table(a[0], d_) if "--no-write" not in a else None
    t_ = w_ or build(a[0], d_)
    print(json.dumps(t_, indent=1, ensure_ascii=False) if "--json" in a else "\n".join(lines(t_, written=bool(w_))))
