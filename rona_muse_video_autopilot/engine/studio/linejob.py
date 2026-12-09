# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The assembly line for the studio page's own videos (video-time item 8, 2026-12-06): a page or Autopilot video whose footage search,
Claude's AI check, its replacements, its build and its render run AT ONCE, part by part (studio/assembly.py) - its parts render while
its footage is still being found - instead of one whole-video step after another (find footage -> AI check -> build -> render -> join).

Where it sits: app/jobs.py pipeline(), its "fetch" stage. The FIRST line of the stage loop asks _assembly_line(j) -> run(j, jobs) before
the loop's done-check: the watch marks the fetch done on disk once the line found all its footage (the Footage card) while its parts
still render, so after a studio restart a seam behind the done-check would be skipped and today's build would empty the part folders
the live line renders. run() -> True: the line made the footage, the review, the build, the render and the join - those stages are
done and the loop goes on to "All done."; False: today's flow from where the video stands (the footage found so far is kept). Nothing
at pipeline()'s top, in s_fetch or in s_join.

LOCKED (the owner's rule "locked until tested"): its one switch RONA_PAGE_LINE is read NOW through studio.netproxy._get (the env file the
studio reads - its last line beats the environment -, then the environment), as the re-plan's is. SHIPPED False: on only for 1 / true /
yes / on; SHIPPED True (the release flips it): off only for 0 / false / no / off; a read error = locked. FORCE ("today" | "line") is
studio.lineab's arms only and wins over the switch. Locked and no record: run() reads, writes and says nothing - the member's path is
today's. UNLOCK says what unlocks it (python -m studio.linejob status).

The record, job.json "line": {"state": "not" | "starting" | "running" | "stopped" | "fell_back" | "done", "why", "tries", "pid", "born",
"started", "plan_at", "parts", "maps", "off" (how far the watch read each log - it survives a restart), "agent_runs" (each open prompt
file's headless runs that ended, as far as "off" read), "minutes"}.
  no record -> THE LADDER: the first rung that says no is the video's ONE job.log line and "not" for good; else START.
  starting / running / stopped -> switched off since (read twice, SWITCH_AGAIN_S apart): the usual way; the plan changed since it
    started: the usual way; its process alive (studio.animindex lock_alive - never a pid Windows gave to a newer process): ADOPT (the
    studio restarted: it follows it again); its times.log says DONE and out/<slug>.mp4 is newer than its start: FINISH; MAX_TRIES
    tries: the usual way; else RESUME (studio.assembly goes on from its own state.json).
  not / fell_back / done -> False: decided once (a Resume after a stop never asks again).

THE LADDER, in this order, each with its plain why: another desk's request; not a long-form video; a sample; Team mode; footage the
member approves (no auto_approve: the line has no Approve step); the AI check off (the line always checks); AI images before the build;
its footage begun (the fetch stage started, fetch_run.json or assembly/state.json - never sources.json: the early subject films write
it); words.json without its duration; a WEAK plan (the console's line refuses one unless --force: never forced here); a GTA 6 video (its
official gameplay is placed first - s_fetch); a commentary video; THE BALANCE's clip top-up still possible (studio.fetch _topup_ok's own
test of the plan - a plan THE BALANCE made, its mix auto, its top-up not ended: never beside the line - it would swap a photo for a clip
in a part reviewed already); under MIN_PARTS parts
(render_parts.default_parts: too little to overlap); another render of this video; under RAM_GB of memory; under 2 x the line's
RENDER_FREE_GB free on the disk; a renderer that is not "ok"; no headless Claude on this PC (headless.available(ask=True), the LAST rung:
no claude call once an earlier rung said no) - its reviews, 2nd looks and cards need Claude's agents, and no console answers its AGENTS
lines here.

START / RESUME: headless asked again; the fetch stage running; the place scenes' maps (studio.scenes maps with s_build's deadline,
once); app/jobs.py films_wait when it has one; then `python -m studio.assembly <slug>` as a process of its own (studio.detach spawn: it
outlives a studio restart; its output in projects/<slug>/assembly/line.log) with the page steps' environment (jobs.env: "Without sound
effects" and Autopilot's sound pass keep the engines' own sound effects off) - no --parts, no --force, no RONA_ASSEMBLY_* override - and
RONA_PROGRESS_NO_JOB=1 (studio.progress NO_JOB: its steps write progress.json, never job.json - the studio watching it writes the cards;
their "running" put back over a restart's "interrupted" left the video with no worker and no Resume). The line renders at render_parts'
-q standard (the page's own render: -q draft); studio.lineab reports both and each one's render minutes.

THE WATCH (every POLL_S; its waits count the PC's AWAKE seconds - studio.timetable _clock -, never its sleep): the line's new lines
(from the record's offsets) -> job.log: times.log as "[line] <step>" (each step once), the fetch's lines by s_fetch's own filter,
"[brain]"; never AGENTS / STILL WAITING / SOUND / [progress]. The page's cards come from one look at the line (cards(): pure), written
straight into job.json - never a start / end on review / build / render / join (the time table's Render row: "inside the assembly
line"). It goes on the usual way from where it stands on: no line in times.log START_S after the start; a review / 2nd look / cards step
waiting for agents (none can answer here); a footage check whose headless agents ended DEAD_RUNS times without its answer (studio.assembly
runs a request at most twice, then never again - counted from its "[agents] <file>: done in / FAILED after" lines, DEAD_GRACE_S for the
result files to land: today's AI check turns to Gemini at once too); an agent request open AGENT_WAIT_S (the last guard; its clock
stands still while the internet is down); the footage search failed; a part STUCK; a STOPPED line; nothing moved for STALL_S (the parts'
states, the shots found, the fetch / redo / render logs, the agent requests, a NEW step in times.log, the final QC and - while joining -
the render doctor's re-renders: progress.json's render / build steps, the parts' render.log - paused while the fetch waits its turn or
for the internet: its "[fetch] the internet is down" line until "... is back", or fetch_run.json's net_down - only while its journal
beats); an end without DONE; the switch off at SWITCH_OFFS reads in a row (read every minute: one bad read of the env file is no stop).
The sound designers' AGENTS lines never stop it (the page's own sound pass: as today). Cancel: the line stopped, its try given back.
Stopped = its whole process tree (_stop_tree: on a Mac / Linux every process below it too - studio.headless starts each Claude agent
in a session of its own).
FINISH = s_join's own delivery: j["video"], the final mix of a video "Without sound effects" (studio.sounddesign auto --no-sfx, the same
command), CREDITS.md - the join, the final QC, the card gate's stamp and the Smart finder ran inside the line (render_parts.join_and_qc).
FALLBACK: the line stopped, assembly/state.json kept as state.fell_back.json, the build / render / join stages pending again (the page
cuts its own parts), the fetch kept when it was done - one job.log line says why.

  python -m studio.linejob status [<slug>]     PAGE LINE: ON | LOCKED - what unlocks it; a video's record and its line's parts
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, re, shutil, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SWITCH = "RONA_PAGE_LINE"            # the one switch (studio.netproxy._get: the env file the studio reads, then the environment)
SHIPPED = False                     # the release flips it (then the switch turns the line OFF on a PC); a builder never does
FORCE = None                        # "today" | "line": studio.lineab's arms only - it wins over the switch
UNLOCK = ("locked until its A/B: one voice-over made twice on this PC - today's flow, then the assembly line - with the two time "
          "tables side by side (python -m studio.lineab <slug> --yes), and the owner's yes; RONA_PAGE_LINE=1 in the env file the "
          "studio reads turns it on for a test (never for a member)")
KEY = "line"                        # its record in job.json
MIN_PARTS, RAM_GB, MAX_TRIES = 3, 12, 3
POLL_S = 4.0                        # s between two looks at the line (its own POLL)
START_S = 180                       # awake s after the start with no line in times.log: it did not start
AGENT_WAIT_S = STALL_S = 45 * 60    # an agent request still open / nothing moved, awake s
DEAD_RUNS, DEAD_GRACE_S = 2, 20     # a footage check's headless runs that ended without its answer (studio.assembly: at most 2) / awake s
#                                     for its result files to land once they all ended
SWITCH_EVERY_S = SAVE_EVERY_S = EXIT_WAIT_S = 60
SWITCH_OFFS = 2                     # reads of the switch in a row that say OFF before a running line stops (one bad read never does)
SWITCH_AGAIN_S = 2.0                # a record found with the switch read OFF (a studio restart): read again this much later
FETCH_BEAT_S = 90                   # fetch_run.json's heartbeat (every 30 s) older than this: no fetch lives
GAP_S = 60                          # no awake clock: a longer gap between two looks is the PC asleep - it counts as one look
READ_MAX = 2 << 20                  # bytes of a log read at one look
FOOT_OPEN = ("fetching", "review", "reviewed", "redoing")              # a part's states while its footage can still change
REVIEW_OPEN = FOOT_OPEN + ("redone", "look2", "looked", "cards")       # ... while its footage check is not over
PLAN_FINAL = ("final", "rendering", "rendered", "render_failed")       # (studio.assembly PLAN_FINAL: its page can be built)
REVIEW_WORDS = {"fetching": "Claude's AI check", "review": "Claude's AI check", "reviewed": "replacing its missed clips",
                "redoing": "replacing its missed clips", "redone": "2nd look at the changed shots",
                "look2": "2nd look at the changed shots", "looked": "the shots still without footage",
                "cards": "the shots still without footage"}

W_START = ("The assembly line makes this video: its {n} parts render while the footage is still being found (at low priority beside "
           "the search).")
W_RESUME = "The assembly line goes on where it stopped (try {k} of {m})."
W_ADOPT = "The assembly line was still running - the studio follows it again."
W_DONE = "The assembly line finished the video in {m} min."
W_NOT = "This video is made the usual way: {why}."
W_FALL = ("The assembly line stopped: {why} - the video goes on the usual way from where it stands (the footage found so far is "
          "kept).")
WHY_START = "it did not start within 3 minutes"
WHY_AGENTS = "its footage check needs Claude's agents and none could run here"
WHY_AGENT_WAIT = "a footage check waited 45 minutes for Claude's agents"
WHY_AGENT_DEAD = "Claude's agents could not check part {k}'s footage (both tries ended without an answer)"
WHY_OFF = "it was turned off on this PC"
WHY_PLAN = "the plan changed since it started"
WHY_TRIES = "it stopped 3 times"
WHY_HEADLESS = "Claude is no longer signed in for unattended runs on this PC"
JOIN = "\x00join"                   # (a STOPPED at the join: its why is read from the final QC's own words when it is said)


def locked():
    """the line is LOCKED for this video's page / Autopilot flow (see the module text) -> True / False, read NOW. FORCE wins; else the
    switch through studio.netproxy._get (the env file first, then the environment); a read error = locked"""
    if FORCE in ("today", "line"):
        return FORCE == "today"
    try:
        from studio import netproxy as NP
        v = str(NP._get(SWITCH) or "").strip().lower()
    except Exception:                                                   # noqa: BLE001
        return True
    if SHIPPED:
        return v in ("0", "false", "no", "off")
    return v not in ("1", "true", "yes", "on")


# ------------------------------------------------------------------ stand-in points (tools/linejob_selftest.py replaces these)
def _now():
    return time.time()


def _awake():
    """this PC's awake seconds (studio.timetable _clock: a clock that stands still while it sleeps) or None"""
    try:
        from studio import timetable as TT
        return TT._clock()[0]
    except Exception:                                                   # noqa: BLE001
        return None


def _sleep(s):
    time.sleep(s)


def _spawn(args, log, env=None, cwd=None):
    from studio import detach
    return detach.spawn(args, log, env=env, cwd=cwd)


def _alive(pid, born):
    """the line's process still runs - never a pid Windows gave to a newer process (studio.animindex lock_alive). Cannot tell =
    alive: a 2nd line is never started on a video by mistake (the watch's stall rule ends one that is gone)"""
    try:
        from studio.animindex import lock_alive
        return bool(lock_alive(pid, born))
    except Exception:                                                   # noqa: BLE001
        return True


def _posix():
    return os.name != "nt"


def _ps():
    """[(pid, its parent's pid)] of this PC's processes (a Mac / Linux: ps -A -o pid=,ppid=) - [] when ps cannot tell"""
    try:
        import subprocess
        out = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, errors="replace", timeout=20).stdout
    except Exception:                                                   # noqa: BLE001
        return []
    rows = []
    for ln in (out or "").splitlines():
        a = ln.split()
        if len(a) == 2 and a[0].isdigit() and a[1].isdigit():
            rows.append((int(a[0]), int(a[1])))
    return rows


def _signal(pid, name):
    """SIGSTOP / SIGKILL (by its name) to one process - quiet when it is gone"""
    import signal
    sig = getattr(signal, name, None)
    if sig is not None:
        try:
            os.kill(int(pid), sig)
        except (OSError, ValueError):
            pass


# ------------------------------------------------------------------ small helpers
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _read(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _say(j, J, msg):
    J.log(j, "[line] " + msg)


def _plan_at(j):
    return ((j.get("stages") or {}).get("plan") or {}).get("ended")


def _min_words(m):
    return f"{float(m):.1f}"


class _Proc:
    """the line's process as the studio holds it (app/jobs.py RT[id]["proc"]): its pid for kill_tree, poll() for the licence stop -
    the Popen when this studio started it, else its pid and birth (a restart: lock_alive)"""

    def __init__(self, pid, born=None, popen=None):
        self.pid, self.born, self.p = int(pid), born, popen

    def poll(self):
        if self.p is not None:
            return self.p.poll()
        return None if _alive(self.pid, self.born) else -1

    def alive(self):
        return self.poll() is None

    def rc(self):
        """its exit code - None while it runs or when not known (a process this studio did not start)"""
        return self.p.poll() if self.p is not None else None

    def kill(self):
        try:
            if self.p is not None:
                self.p.kill()
            else:
                import signal
                os.kill(self.pid, getattr(signal, "SIGKILL", signal.SIGTERM))
        except (OSError, ValueError):
            pass


class _Clock:
    """the watch's clock in AWAKE seconds since it began (the PC's sleep never counts); no awake clock here: the wall clock, a gap
    longer than GAP_S counting as one look"""

    def __init__(self):
        self.aw, self.wall, self.t = _awake(), _now(), 0.0

    def tick(self):
        aw, wall = _awake(), _now()
        if _num(aw) and _num(self.aw) and aw >= self.aw:
            d = aw - self.aw
        else:
            d = wall - self.wall
            if d < 0 or d > GAP_S:
                d = POLL_S
        self.aw, self.wall = aw, wall
        self.t += d
        return self.t


def _end(path):
    """[file id, size] of a log now, or None (no file)"""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_ino or None, st.st_size]


def _tail(path, mark):
    """the new whole lines of a log from mark ([file id, byte offset]) -> (lines, its new mark). A new file (another id) or a shorter
    one is read from its start; a line still being written waits for its end"""
    try:
        st = os.stat(path)
    except OSError:
        return [], mark
    fid = st.st_ino or None
    ino, pos = (mark[0], mark[1]) if isinstance(mark, (list, tuple)) and len(mark) >= 2 and _num(mark[1]) else (None, 0)
    pos = int(pos)
    if (ino and fid and ino != fid) or st.st_size < pos:
        pos = 0
    if st.st_size <= pos:
        return [], [fid, pos]
    try:
        with open(path, "rb") as fh:
            fh.seek(pos)
            data = fh.read(min(st.st_size - pos, READ_MAX))
    except OSError:
        return [], mark
    cut = data.rfind(b"\n")
    if cut < 0:
        if len(data) < READ_MAX:
            return [], [fid, pos]
        cut = len(data) - 1                                             # (one endless line: dropped, never read for ever)
    chunk = data[:cut + 1]
    return chunk.decode("utf-8", "replace").splitlines(), [fid, pos + len(chunk)]


def _newest_redo(adir):
    best, at = None, -1
    for p in glob.glob(os.path.join(glob.escape(adir), "redo_*.log")):
        m = re.search(r"redo_(\d+)\.log$", p)
        if m and int(m.group(1)) > at:
            best, at = p, int(m.group(1))
    return best


_RENDER_RX = re.compile(r"(\d+)%\s+([A-Za-z ]+?)\s*(\d+/\d+)?\s*$", re.M)      # (s_render's own reading of a part's render.log)


def _render_at(J, slug, k):
    """part k's render.log -> ((pct, what, frames) or None, its size)"""
    p = os.path.join(J.PROJ, f"{slug}_p{k}", "hf", "render.log")
    try:
        size = os.path.getsize(p)
        with open(p, "rb") as fh:
            fh.seek(max(0, size - 8000))
            t = fh.read().decode("utf-8", "replace")[-4000:].replace("\r", "\n")
    except OSError:
        return None, 0
    m = _RENDER_RX.findall(t)
    if not m:
        return None, size
    pct, what, fr = m[-1]
    return (int(pct), what.strip(), fr), size


# ------------------------------------------------------------------ the ladder
def _begun(j, pd):
    """its footage search began: the fetch stage started, a fetch's run file, the line's own state - never sources.json (the early
    subject films write it before any search)"""
    st = (j.get("stages") or {}).get("fetch") or {}
    return (bool(st.get("started")) or os.path.exists(os.path.join(pd, "fetch_run.json"))
            or os.path.exists(os.path.join(pd, "assembly", "state.json")))


def _ai_images(o):
    try:
        from studio import aibroll as AB
        return bool(AB.level_of(o.get("ai_broll")))
    except Exception:                                                   # noqa: BLE001
        return bool(o.get("ai_broll"))


def _weak(q):
    try:
        from studio import replan
        return replan.reason(q)
    except Exception:                                                   # noqa: BLE001
        return "the plan check called it weak"


def _gta(j):
    """a GTA 6 video (studio.gta6's own tests, as s_fetch asks them) - cannot tell = GTA"""
    try:
        from studio import gta6 as G6
        return bool(G6.wants(j["slug"]) or G6.is_request(j["slug"], j.get("title") or ""))
    except Exception:                                                   # noqa: BLE001
        return True


def _commentary(slug):
    """a commentary video (studio.commentary's decision) - cannot tell = yes"""
    try:
        from studio import commentary as CM
        return bool(CM.for_slug(slug)[0])
    except Exception:                                                   # noqa: BLE001
        return True


def _topup(j, pd, plan):
    """THE BALANCE's clip top-up could run at the end of this video's first fetch (studio.fetch _topup_ok's own test of what the
    plan holds: the mix on, a plan THE BALANCE made - its "balance" record: fetch _photo_only -, its level "auto" or none, the top-up
    not ended) - never beside the line. Cannot tell = yes"""
    try:
        from studio import brain
        if not brain.mix_on(j, pd):
            return False
        bal = plan.get("balance")
        if not isinstance(bal, dict):                                   # (a plan made before THE BALANCE or kept out of it: no top-up)
            return False
        m = bal.get("mix")
        if isinstance(m, dict) and m.get("value") != "auto":
            return False
        t = bal.get("topup")
        return not (isinstance(t, dict) and t.get("ended"))
    except Exception:                                                   # noqa: BLE001
        return True


def _ladder(j, J, fresh=False):
    """-> (why the assembly line does not make this video, or None; its parts). fresh: a copy that starts fresh (studio.lineab) -
    the footage-begun rung is not asked"""
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if j.get("kind"):
        return "it is another desk's video", 0
    if o.get("format") != "long":
        return "it is not a long-form video", 0
    if o.get("sample"):
        return "it is a sample", 0
    if j.get("team"):
        return "it is made in Team mode", 0
    if not o.get("auto_approve"):
        return "you approve its footage before the render", 0
    if o.get("ai_check", True) is False:
        return "its AI check is off (the assembly line always checks)", 0
    if _ai_images(o):
        return "it gets AI images before its scenes are built", 0
    pd, slug = J.pdir(j), j["slug"]
    if not fresh and _begun(j, pd):
        return "its footage search had already started", 0
    w = _read(os.path.join(pd, "words.json"))
    if not (isinstance(w, dict) and _num(w.get("duration"))):
        return "its voice-over timing is missing", 0
    plan = _read(os.path.join(pd, "plan.json"))
    if not (isinstance(plan, dict) and isinstance(plan.get("shots"), list) and plan["shots"]):
        return "its plan could not be read", 0
    q = plan.get("quality") if isinstance(plan.get("quality"), dict) else {}
    if q.get("verdict") == "weak":
        return f"its plan was marked weak ({_weak(q)})", 0
    if _gta(j):
        return "GTA 6 videos place their official gameplay first", 0
    if _commentary(slug):
        return "commentary videos find their footage their own way", 0
    if _topup(j, pd, plan):
        return "its Auto mix may add clips after the footage search", 0
    from studio import render_parts as RP
    n = int(RP.default_parts(plan))
    if n < MIN_PARTS:
        return f"it is short ({n} part{'' if n == 1 else 's'}: too little to overlap)", n
    if RP.other_render(slug):
        return "another render of this video is running", n
    ram = RP._ram()
    if ram < RAM_GB:
        return f"this PC has {ram:.1f} GB of memory ({RAM_GB} GB needed)", n
    from studio import assembly as AS
    need = 2 * AS.RENDER_FREE_GB
    free = shutil.disk_usage(J.ROOT).free / 2 ** 30
    if free < need:
        return f"only {free:.1f} GB is free on this disk ({need} GB needed)", n
    from studio import renderer as RR
    st = (RR.status() or {}).get("state")
    if st != "ok":
        return f"the renderer is not ready ({st})", n
    from studio import headless
    if not headless.available(ask=True):
        return "Claude is not signed in for unattended runs on this PC, and the assembly line's footage checks need it", n
    return None, n


def refusal(j, J, fresh=False):
    """why the assembly line would not make this request (the ladder's first no), or None"""
    return _ladder(j, J, fresh)[0]


# ------------------------------------------------------------------ the page's cards (pure)
def cards(s):
    """one look at the line (snapshot: parts, st {part: state}, found, total, fetch_live, wait, net, waits {part: what it waits for},
    render {part: (pct, what, frames)}, joining, qc) -> {stage: its changes} for the page's cards + "stage": the card it shows. Pure:
    the snapshot is never changed"""
    n = max(1, int(s.get("parts") or 1))
    st = dict(s.get("st") or {}) or {k: "fetching" for k in range(1, n + 1)}
    ks = sorted(st)
    rendering = [k for k in ks if st[k] == "rendering"]
    rendered = len([k for k in ks if st[k] == "rendered"])
    found, total = int(s.get("found") or 0), int(s.get("total") or 0)
    out = {}
    if s.get("fetch_live") or any(st[k] in FOOT_OPEN for k in ks):
        if s.get("net"):                                                # (s_fetch's own words: studio.fetch _wait_net's progress line)
            det = "waiting for the internet" + (f" (down since {s['net']})" if isinstance(s.get("net"), str) else "")
        elif s.get("wait"):
            det = "waiting its turn: " + str(s["wait"]).replace(" - this video waits its turn", "")
        else:
            det = f"{found}/{total} shots have footage" + (f" - part {rendering[0]} of {n} rendering, {rendered} rendered"
                                                           if rendering else "")
        out["fetch"] = {"status": "running", "pct": int(90 * min(found, total) / total) if total else 0, "detail": det}
    else:
        out["fetch"] = {"status": "done"}
    past = [k for k in ks if st[k] not in REVIEW_OPEN]
    if len(past) == len(ks):
        out["review"] = {"status": "done", "pct": 100, "detail": ""}
    elif any(st[k] != "fetching" for k in ks):
        lo = min(k for k in ks if st[k] in REVIEW_OPEN)
        out["review"] = {"status": "running", "pct": int(100 * len(past) / n), "detail": f"part {lo} of {n}: {REVIEW_WORDS[st[lo]]}"}
    else:
        out["review"] = {"status": "pending", "pct": 0, "detail": ""}
    built = len(rendering) + rendered
    if any(st[k] in PLAN_FINAL for k in ks):
        out["build"] = {"status": "done" if built >= n else "running", "pct": int(100 * min(built, n) / n),
                        "detail": f"{min(built, n)} of {n} parts built"}
    else:
        out["build"] = {"status": "pending", "pct": 0, "detail": ""}
    rd = s.get("render") or {}
    frac = sum(rd[k][0] / 100 for k in rendering if rd.get(k))
    waits = {k: x for k, x in (s.get("waits") or {}).items() if st.get(k) == "final"}
    if rendering or rendered or waits or any(st[k] == "render_failed" for k in ks):
        if rendering:
            k, r = rendering[0], rd.get(rendering[0])
            det = ((f"part {k}/{n}: {r[1]} {r[2] or ''}".strip() if r else f"part {k}/{n}: starting")
                   + (" - beside the footage search" if s.get("fetch_live") else ""))
        elif waits:
            k = min(waits)
            det = f"part {k}/{n}: waits for {waits[k]}"
        else:
            det = f"{rendered} of {n} parts rendered"
        out["render"] = {"status": "done" if rendered >= n else "running", "pct": int(100 * min(rendered + frac, n) / n), "detail": det}
    else:
        out["render"] = {"status": "pending", "pct": 0, "detail": ""}
    if s.get("joining"):
        qc = s.get("qc") or {}
        out["join"] = {"status": "running", "pct": int(qc["pct"]) if _num(qc.get("pct")) else 0,
                       "detail": str(qc.get("detail") or "joining the parts")}
    out["stage"] = ("fetch" if out["fetch"]["status"] == "running" else
                    next((k for k in ("join", "render", "build", "review") if (out.get(k) or {}).get("status") == "running"), None))
    return out


def _apply(j, J, c):
    """the cards on job.json (in memory): written straight in - never a start / end on review / build / render / join; the footage's
    end through jobs.stage (its own end: the time table's tick), the AI check counted as done (qc_done: the line checked every part).
    A card never goes back from done. -> True when anything changed (the caller saves)"""
    S, ch = j["stages"], False
    f = S["fetch"]
    if f.get("status") != "done":
        if c["fetch"].get("status") == "done":
            j["qc_done"] = True
            J.stage(j, "fetch", status="done", pct=100)
        else:
            for k, v in c["fetch"].items():
                if f.get(k) != v:
                    f[k], ch = v, True
    for key in ("review", "build", "render", "join"):
        u = c.get(key)
        if not u or S[key].get("status") == "done":
            continue
        for k, v in u.items():
            if S[key].get(k) != v:
                S[key][k], ch = v, True
    if c.get("stage") and j.get("stage") != c["stage"]:
        j["stage"], ch = c["stage"], True
    return ch


# ------------------------------------------------------------------ the watch
def _quiet(msg):
    """a times.log step never said in job.log (the sound designers' and the agents' own lines - the console's)"""
    return msg.startswith(("SOUND:", "video: sound", "sound designers")) or "AGENTS" in msg or "STILL WAITING" in msg


def _trigger(msg):
    """a times.log step that sends the video the usual way -> its why (JOIN: the final QC's words, read when it is said), or None"""
    if re.match(r"part \d+: (review|look2|cards) - waiting for ", msg):
        return WHY_AGENTS
    m = re.match(r"fetch done \(exit (-?\d+)", msg)
    if m and int(m.group(1)) != 0:
        return "the footage search failed"
    m = re.match(r"part (\d+): STUCK at (\w+)", msg)
    if m:
        return f"part {m.group(1)} got stuck ({REVIEW_WORDS.get(m.group(2), m.group(2))})"
    if msg.startswith("STOPPED at the join"):
        return JOIN
    if msg.startswith("STOPPED: a part did not render"):
        return "a part did not render"
    if msg.startswith("STOPPED"):
        return "the voice-over could not be cut into its parts"
    return None


class _W:
    """one watch of a running line: what it read, what it said, its clocks"""
    _TL = re.compile(r"^\d\d:\d\d:\d\d \+\d+:\d\d\s+(.*)$")
    _AG = re.compile(r"^\[agents\] (.+?): (?:done in|FAILED after) ")      # (studio.headless run_many: one agent's run ended)

    def __init__(self, j, J, rec, proc, spawned):
        self.j, self.J, self.rec, self.proc = j, J, rec, proc
        self.slug, self.pd = j["slug"], J.pdir(j)
        self.adir = os.path.join(self.pd, "assembly")
        for k in ("off", "agent_runs"):                                 # (both survive a restart with the record: the runs counted
            if not isinstance(rec.get(k), dict):                        #  up to the offsets read)
                rec[k] = {}
        self.off, self.runs = rec["off"], rec["agent_runs"]
        self.said, self.last, self.why, self.done, self.done_min = set(), "", None, False, None
        self.wait, self.waits, self.joining, self.saw, self.net = None, {}, False, False, None
        self.states, self.parts, self.found, self.agents, self.fp = {}, int(rec.get("parts") or 0), 0, {}, None
        self.open, self.ask, self.dead, self.offs = [], {}, {}, 0      # (agents_open.json as last read; its prompt files; dead since)
        self.clock = _Clock()
        self.t_spawn = 0.0 if spawned else None
        self.t_move = self.t_switch = self.t_save = self.t_prev = 0.0

    def fkey(self, p):
        """a prompt file as one key (the line runs from the studio's folder: a relative name is read from there)"""
        return os.path.normcase(os.path.normpath(os.path.join(self.J.ROOT, str(p).strip())))

    # ---- the logs
    def read(self):
        for name, fn in (("times", self.on_times), ("line", self.on_line), ("fetch", self.on_fetch)):
            lines, self.off[name] = _tail(os.path.join(self.adir, name + ".log"), self.off.get(name))
            for ln in lines:
                fn(ln)
        new = _newest_redo(self.adir)
        if not new:
            return
        mk = self.off.get("redo") if isinstance(self.off.get("redo"), list) and self.off.get("redo") else None
        name = os.path.basename(new)
        if mk and mk[0] != name:                                       # (a newer redo fetch: the rest of the one before first)
            for ln in _tail(os.path.join(self.adir, str(mk[0])), mk[1:])[0]:
                self.on_fetch(ln)
            mk = None
        lines, m2 = _tail(new, mk[1:] if mk else None)
        self.off["redo"] = [name] + list(m2 or [None, 0])
        for ln in lines:
            self.on_fetch(ln)

    def on_times(self, ln):
        m = self._TL.match(ln)
        msg = (m.group(1) if m else ln).strip()
        if not msg:
            return
        self.saw = True
        if _quiet(msg):
            return
        if msg not in self.said:                                        # (a step said again and again - "part 3: review waits -
            self.said.add(msg)                                          #  ..." every 4 s - goes into job.log once)
            self.J.log(self.j, "[line] " + msg[:300])
        self.last = msg
        if msg.startswith("DONE in"):
            self.done = True
            mm = re.match(r"DONE in ([\d.]+) min", msg)
            self.done_min = float(mm.group(1)) if mm else None
        elif msg.startswith("every part rendered - joining"):
            self.joining = True
        mw = re.match(r"part (\d+): waits for (.+?) - starts when it can$", msg)
        if mw:
            self.waits[int(mw.group(1))] = mw.group(2)
        if self.why is None:
            self.why = _trigger(msg)

    def on_line(self, ln):
        m = self._AG.match(ln)
        if m:                                                           # (a headless agent's run ended: counted for its prompt file)
            k = self.fkey(m.group(1))
            self.runs[k] = int(self.runs.get(k) or 0) + 1
            return
        if re.search(r"\bAGENTS (review|look2|cards)\b", ln):
            if self.why is None:
                self.why = WHY_AGENTS
            return
        if ln.startswith("[brain]"):
            self.J.log(self.j, ln[:600])

    def on_fetch(self, ln):
        if ln.startswith("[progress]") or "AGENTS" in ln:
            return
        if ln.startswith("[fetch] the internet is down"):              # (studio.fetch _wait_net: silence until "... is back", up
            self.net = time.strftime("%H:%M", time.localtime(_now()))  #  to 5 h - a wait, never "nothing moved")
        elif ln.startswith("[fetch] the internet is back"):
            self.net = None
        if ln.startswith("[fetch] queued: "):                          # (s_fetch's own reading: another video sources first)
            self.wait = ln[len("[fetch] queued: "):].split(" (")[0]
        elif ln.startswith("[fetch]"):
            self.wait = None
        if ln.startswith(("[fetch]", "[lanes]")) or "OK" in ln or "rror" in ln[:30]:
            self.J.log(self.j, ln[:300])
        elif ln.startswith("[brain]"):
            self.J.log(self.j, ln[:600])

    def resolve(self, why):
        if why is not JOIN:
            return why
        pj = _read(os.path.join(self.pd, "progress.json"), {})
        d = str((((pj if isinstance(pj, dict) else {}).get("steps") or {}).get("qc") or {}).get("detail") or "").strip()
        d = re.sub(r"^STOPPED:\s*", "", d)[:200]
        return f"the join stopped ({d or 'its render.log says why'})"

    # ---- one look at the line's files
    def snap(self):
        J, j = self.J, self.j
        st = _read(os.path.join(self.adir, "state.json"))
        if isinstance(st, dict) and isinstance(st.get("state"), dict):  # (a file being rewritten: the last good one)
            states = {}
            for k, v in st["state"].items():
                try:
                    states[int(k)] = str((v or {}).get("state") or "")
                except (TypeError, ValueError, AttributeError):
                    pass
            self.states = states
            if _num(st.get("parts")) and st["parts"] > 0:
                self.parts = int(st["parts"])
        reg = _read(os.path.join(self.pd, "sources.json"))
        if isinstance(reg, dict):
            self.found = len([1 for v in reg.values() if isinstance(v, dict) and (v.get("file") or v.get("platform") == "none")])
        try:
            total = int(J.n_shots(j))
        except Exception:                                               # noqa: BLE001
            total = 0
        run = _read(os.path.join(self.pd, "fetch_run.json"))
        live = bool(isinstance(run, dict) and _num(run.get("started")) and not _num(run.get("ended")) and _num(run.get("beat"))
                    and _now() - float(run["beat"]) < FETCH_BEAT_S)
        render, sizes = {}, []
        for k, s_ in sorted(self.states.items()):
            if s_ == "rendering":
                r, size = _render_at(J, self.slug, k)
                sizes.append((k, size))
                if r:
                    render[k] = r
        ap = os.path.join(self.adir, "agents_open.json")
        rows = _read(ap) if os.path.exists(ap) else []                  # (no file: no request; a file being rewritten: the last good)
        if isinstance(rows, list):
            ask = {}
            for r in rows:
                if isinstance(r, dict) and _num(r.get("part") or 0):
                    ask[(int(r.get("part") or 0), str(r.get("kind") or ""))] = [str(f) for f in (r.get("files") or [])
                                                                                if isinstance(f, str)]
            self.open, self.ask = sorted(ask), ask
            keep = {self.fkey(f) for fs in ask.values() for f in fs}
            for k in [k for k in self.runs if k not in keep]:             # (answered: its count goes - the record stays small)
                del self.runs[k]
        agents = list(self.open)
        if not live:                                                    # (no fetch runs: no wait for the internet - a fetch that
            self.net = None                                             #  stopped in its wait never freezes the stall clock)
        nd = run.get("net_down") if live else None                      # (the fetch's own journal: waiting for the internet - also
        net = (str(nd) if nd else None) or self.net                     #  when its "is down" line was before a restart's offsets)
        pj = _read(os.path.join(self.pd, "progress.json"), {})
        steps = (pj.get("steps") or {}) if isinstance(pj, dict) else {}
        steps = steps if isinstance(steps, dict) else {}
        qc = steps.get("qc") if isinstance(steps.get("qc"), dict) else {}
        joining = self.joining or bool(self.states and all(x == "rendered" for x in self.states.values()))
        sz = lambda p: (os.path.getsize(p) if p and os.path.exists(p) else 0)       # noqa: E731
        at = lambda k: ((steps[k].get("pct"), steps[k].get("detail")) if isinstance(steps.get(k), dict) else None)   # noqa: E731
        fp = (tuple(sorted(self.states.items())), self.found, sz(os.path.join(self.adir, "fetch.log")),
              sz(_newest_redo(self.adir)), tuple(sizes), tuple(agents), len(self.said),
              (qc.get("pct"), qc.get("detail"), at("render"), at("build"),     # (joining: the final QC, and the render doctor's own
               tuple(sz(os.path.join(J.PROJ, f"{self.slug}_p{k}", "hf", "render.log")) for k in sorted(self.states)))  # re-renders:
              if joining else None)                                     # its build / render steps, the parts' render.log)
        return {"parts": self.parts or len(self.states) or 1, "st": dict(self.states), "found": self.found, "total": total,
                "fetch_live": live, "wait": self.wait, "net": net, "waits": dict(self.waits), "render": render, "joining": joining,
                "qc": {"pct": qc.get("pct"), "detail": qc.get("detail")} if joining else {}, "agents": agents,
                "ask": dict(self.ask), "fp": fp}

    # ---- the rules that send the video the usual way (awake seconds)
    def check(self, t, s):
        dt, self.t_prev = t - self.t_prev, t
        net = bool(s.get("net"))
        if self.t_spawn is not None and not self.saw and t - self.t_spawn >= START_S:
            return WHY_START
        open_ = {(p, k) for p, k in s["agents"] if k in ("review", "look2", "cards")}
        for key in [x for x in self.agents if x not in open_]:
            del self.agents[key]
        for key in open_:
            if net and key in self.agents:                              # (the internet is down: no agent can answer - its clock
                self.agents[key] += dt                                  #  stands still, as the stall clock)
            self.agents.setdefault(key, t)
        if any(t - t0 >= AGENT_WAIT_S for t0 in self.agents.values()):
            return WHY_AGENT_WAIT
        why = self.dead_check(t, s, open_)
        if why:
            return why
        if s["fp"] != self.fp:
            self.fp, self.t_move = s["fp"], t
        elif self.wait or net:                                          # (its turn to source footage / the internet: it stands still)
            self.t_move += dt
        elif t - self.t_move >= STALL_S:
            return f"nothing moved for 45 minutes (last step: {self.last or 'its start'})"
        if t - self.t_switch >= SWITCH_EVERY_S:
            self.t_switch = t
            self.offs = self.offs + 1 if locked() else 0
            if self.offs >= SWITCH_OFFS:                                # (read OFF twice in a row, a minute apart: never one bad read)
                return WHY_OFF
        return None

    def dead_check(self, t, s, open_):
        """a footage check whose every prompt file still without its result had DEAD_RUNS headless runs end (studio.assembly never
        runs it again: nothing would ever answer it) for DEAD_GRACE_S -> its why, else None"""
        for key in [x for x in self.dead if x not in open_]:
            del self.dead[key]
        for key in sorted(open_):
            files = (s.get("ask") or {}).get(key) or []
            miss = [f for f in files if not (f.endswith(".prompt.md") and os.path.exists(os.path.join(self.J.ROOT, f[:-len(".prompt.md")]
                                                                                                      + ".result.json")))]
            if miss and all(f.endswith(".prompt.md") and int(self.runs.get(self.fkey(f)) or 0) >= DEAD_RUNS for f in miss):
                if t - self.dead.setdefault(key, t) >= DEAD_GRACE_S:
                    return WHY_AGENT_DEAD.format(k=key[0])
            else:
                self.dead.pop(key, None)
        return None


def _below(pid, rows):
    """every process below pid in rows [(pid, its parent's pid)]: its children, theirs ... (pure)"""
    kids, root = {}, int(pid)
    for p, pp in rows:
        kids.setdefault(int(pp), []).append(int(p))
    out, todo = [], [root]
    while todo:
        for c in kids.get(todo.pop(), ()):
            if c != root and c not in out:
                out.append(c)
                todo.append(c)
    return out


def _stop_tree(J, proc):
    """the line's whole process tree stopped. Windows: J.kill_tree (taskkill /T follows the tree). A Mac / Linux: J.kill_tree stops the
    line's process GROUP - studio.headless starts each Claude agent in a session of its own (start_new_session), which the group
    misses (its claude -p would go on spending the member's usage): so first the line is frozen (SIGSTOP: nothing starts another
    process), every process below it by its parent pid (ps, read again until no new one) frozen too, then killed, then the group -
    only while the line itself still runs (never the children of a process that got its pid later: its birth is checked)"""
    if proc is None:
        return
    if _posix() and proc.alive():
        seen = []
        _signal(proc.pid, "SIGSTOP")
        for _ in range(4):
            new = [p for p in _below(proc.pid, _ps()) if p not in seen]
            if not new:
                break
            for p in new:
                _signal(p, "SIGSTOP")
            seen += new
        for p in seen:
            _signal(p, "SIGKILL")
    J.kill_tree(proc)


def _wait_exit(J, proc):
    """the line said DONE: its end (its last writes) - stopped after EXIT_WAIT_S"""
    c = _Clock()
    while proc.alive():
        if c.tick() >= EXIT_WAIT_S:
            try:
                _stop_tree(J, proc)
            except Exception:                                           # noqa: BLE001
                pass
            return
        _sleep(1.0)


def _watch(j, J, rec, proc, spawned):
    w = _W(j, J, rec, proc, spawned)
    while True:
        if j.get("cancel"):
            try:
                _stop_tree(J, proc)
            except Exception:                                           # noqa: BLE001
                pass
            rec.update(state="stopped", tries=max(0, int(rec.get("tries") or 0) - 1))      # (a Cancel is no try)
            J.save(j)
            raise J.Cancelled()
        alive = proc.alive()                                            # (asked first: the read below holds all it wrote)
        w.read()
        if w.done:
            _wait_exit(J, proc)
            return _finish(j, J, rec, w.done_min)
        if w.why is not None:
            return _fallback(j, J, rec, w.resolve(w.why), proc)
        if not alive:
            rc = proc.rc()
            return _fallback(j, J, rec, "it ended without finishing" + (f" (exit {rc})" if rc is not None else ""), proc)
        t = w.clock.tick()
        s = w.snap()
        if _apply(j, J, cards(s)) or t - w.t_save >= SAVE_EVERY_S:
            J.save(j)
            w.t_save = t
        why = w.check(t, s)
        if why:
            return _fallback(j, J, rec, why, proc)
        _sleep(POLL_S)


# ------------------------------------------------------------------ start / resume / adopt / finish / fall back
def _maps(j, J):
    """the place scenes' maps before the line builds a page (a page build only reads their cache) - s_build's own step and
    deadline; never a stop: those scenes drop, their shots keep their footage"""
    try:
        from studio import scenes as SCN
        place = SCN.has_place(j["slug"])
    except Exception:                                                   # noqa: BLE001
        place = False
    if not place:
        return
    b = j["stages"]["build"]
    b.update(status="running", detail="drawing the place scenes' maps")
    J.save(j)
    dl = _now() + SCN.MAPS_BUDGET_S + 120

    def _maps_deadline():
        if _now() > dl:
            J.kill_tree(J.RT[j["id"]]["proc"])
    try:
        J.run_proc(j, J.py("-m", "studio.scenes", "maps", j["slug"]), poll=_maps_deadline, filt=lambda l: l.startswith("[maps]"))
    except J.Cancelled:
        raise
    except Exception as e:                                              # noqa: BLE001 - (never a stop)
        J.log(j, f"[maps] the place scenes' maps were not made ({type(e).__name__}) - those scenes drop, their shots keep their footage")
    finally:
        b.update(status="pending", detail="")
        J.save(j)


def _launch(j, J, rec, resume):
    """START (resume False) / RESUME: `python -m studio.assembly <slug>` as a process of its own, then the watch"""
    from studio import headless
    if not headless.available(ask=True):
        return _fallback(j, J, rec, WHY_HEADLESS, None)
    slug, pd = j["slug"], J.pdir(j)
    adir = os.path.join(pd, "assembly")
    if (j["stages"].get("fetch") or {}).get("status") != "done":
        J.stage(j, "fetch", status="running", pct=0)
    if not rec.get("maps"):
        _maps(j, J)
        rec["maps"] = True
    fw = getattr(J, "films_wait", None)
    if callable(fw):
        fw(j)
    os.makedirs(adir, exist_ok=True)
    env = J.env(j)
    for k in ("RONA_ASSEMBLY_FORCE", "RONA_ASSEMBLY_FRESH", "RONA_DETACHED"):    # (no override; RONA_DETACHED: studio.detach's MARK)
        env.pop(k, None)
    from studio.progress import NO_JOB
    env[NO_JOB] = "1"                                                   # (its steps never write job.json: this watch writes the cards)
    off = {k: _end(os.path.join(adir, k + ".log")) for k in ("times", "fetch")}   # (the lines before this start are never said)
    redo = _newest_redo(adir)
    if redo:
        off["redo"] = [os.path.basename(redo)] + (_end(redo) or [None, 0])
    log = os.path.join(adir, "line.log")
    p = _spawn([sys.executable, "-u", "-m", "studio.assembly", slug], log, env=env, cwd=J.ROOT)
    born = round(_now(), 2)
    off["line"] = _end(log)
    tries = int(rec.get("tries") or 0) + 1
    rec.update(state="running", pid=int(p.pid), born=born, tries=tries, plan_at=_plan_at(j), off=off, agent_runs={})
    rec.setdefault("started", born)
    proc = _Proc(p.pid, born, p)
    J.RT.setdefault(j["id"], {})["proc"] = proc
    J.save(j)
    _say(j, J, W_RESUME.format(k=tries, m=MAX_TRIES) if resume else W_START.format(n=rec.get("parts") or "its"))
    return _watch(j, J, rec, proc, spawned=True)


def _adopt(j, J, rec, proc):
    """ADOPT: the studio restarted while the line ran - the stage call, then the watch from the record's offsets"""
    if (j["stages"].get("fetch") or {}).get("status") != "done":
        J.stage(j, "fetch", status="running", pct=0)
    rec["state"] = "running"
    J.RT.setdefault(j["id"], {})["proc"] = proc
    J.save(j)
    _say(j, J, W_ADOPT)
    return _watch(j, J, rec, proc, spawned=False)


def _line_done(j, J, rec):
    """the line said DONE and its video is newer than its start -> its minutes, else None"""
    pd = J.pdir(j)
    try:
        with open(os.path.join(pd, "assembly", "times.log"), encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
        newer = os.path.getmtime(os.path.join(pd, "out", f"{j['slug']}.mp4")) > float(rec.get("started") or 0)
    except (OSError, TypeError, ValueError):
        return None
    mins = re.findall(r"^\d\d:\d\d:\d\d \+\d+:\d\d\s+DONE in ([\d.]+) min", txt, re.M)
    return float(mins[-1]) if mins and newer else None


def _finish(j, J, rec, minutes=None):
    """the line made out/<slug>.mp4: the page's stages done, then s_join's own delivery - the same command, in the same order:
    the video, the final mix of a video "Without sound effects", the credits. The join, the final QC, the card gate's stamp and the
    Smart finder ran inside the line (render_parts.join_and_qc) - never twice here"""
    pd, S = J.pdir(j), j["stages"]
    if S["fetch"].get("status") != "done":
        j["qc_done"] = True
        J.stage(j, "fetch", status="done", pct=100)
    for k in ("review", "build", "render"):
        S[k].update(status="done", pct=100)
    S["join"].update(status="running")
    st = _read(os.path.join(pd, "assembly", "state.json"))
    n = st.get("parts") if isinstance(st, dict) else None
    if _num(n) or _num(rec.get("parts")):
        j["parts"] = int(n if _num(n) else rec["parts"])
    j["stage"] = "join"
    J.save(j)
    final = os.path.join(pd, "out", f"{j['slug']}.mp4")
    j["video"] = f"{j['slug']}/out/{j['slug']}.mp4"
    if J.sfx_off(j) and not (j.get("options") or {}).get("sound_pass"):
        J.stage(j, "join", detail="final mix: voice + music at -14 LUFS (no sound effects)")
        code = J.run_proc(j, [sys.executable, "-m", "studio.sounddesign", "auto", j["slug"], final, "--no-sfx"])
        if code == 0 and os.path.exists(final[:-4] + "_sd.mp4"):
            j["video"] = f"{j['slug']}/out/{j['slug']}_sd.mp4"
        else:
            J.log(j, "[join] the final mix did not finish - the video is delivered as rendered")
    J.credits(j)
    S["join"].update(status="done", pct=100)
    m = minutes if _num(minutes) else max(0.0, (_now() - float(rec.get("started") or _now())) / 60)
    rec.update(state="done", minutes=round(m, 1), ended=round(_now(), 1))
    J.save(j)
    _say(j, J, W_DONE.format(m=_min_words(m)))
    return True


def _fallback(j, J, rec, why, proc=None):
    """the line stops here; the video goes on the usual way from where it stands -> False"""
    if proc is not None:
        try:
            if proc.alive():
                _stop_tree(J, proc)
        except Exception:                                               # noqa: BLE001
            pass
    rec = rec if isinstance(rec, dict) else {}
    rec.update(state="fell_back", why=why, ended=round(_now(), 1))
    j[KEY] = rec
    adir = os.path.join(J.pdir(j), "assembly")
    if os.path.exists(os.path.join(adir, "state.json")):               # (kept for the owner's eyes; never resumed by a console run)
        try:
            os.replace(os.path.join(adir, "state.json"), os.path.join(adir, "state.fell_back.json"))
        except OSError:
            pass
    S = j["stages"]
    if S["review"].get("status") != "done":
        S["review"].update(status="pending", pct=0, detail="")
    for k in ("build", "render", "join"):                               # (always: the page cuts its own parts - j["parts"] unset)
        S[k].update(status="pending", pct=0, detail="")
    j.pop("parts", None)
    if S["fetch"].get("status") != "done":
        S["fetch"].update(status="pending", pct=0, detail="")
    J.save(j)
    _say(j, J, W_FALL.format(why=why))
    return False


# ------------------------------------------------------------------ the seam's one call
def _off_again():
    """the switch read OFF for a line's record (a studio restart, a Resume): read once more SWITCH_AGAIN_S later - one bad read
    (an env file caught mid-write, a read error) never stops a line"""
    _sleep(SWITCH_AGAIN_S)
    return locked()


def _run(j, J):
    if FORCE == "today":
        return False
    rec = j.get(KEY) if isinstance(j.get(KEY), dict) else None
    if rec is None:
        if locked():                                                    # (locked: nothing read, written or said)
            return False
        if ((j.get("stages") or {}).get("fetch") or {}).get("status") == "done":
            return False
        why, n = _ladder(j, J)
        if why:
            j[KEY] = {"state": "not", "why": why, "at": round(_now(), 1)}
            J.save(j)
            _say(j, J, W_NOT.format(why=why))
            return False
        rec = j[KEY] = {"state": "starting", "tries": 0, "plan_at": _plan_at(j), "parts": n}
        J.save(j)
        return _launch(j, J, rec, resume=False)
    if rec.get("state") not in ("starting", "running", "stopped"):
        return False
    proc = _Proc(rec["pid"], rec.get("born")) if _num(rec.get("pid")) else None
    if locked() and _off_again():
        return _fallback(j, J, rec, WHY_OFF, proc)
    if _plan_at(j) != rec.get("plan_at"):
        return _fallback(j, J, rec, WHY_PLAN, proc)
    if proc is not None and proc.alive():
        return _adopt(j, J, rec, proc)
    m = _line_done(j, J, rec)
    if m is not None:
        return _finish(j, J, rec, m)
    if int(rec.get("tries") or 0) >= MAX_TRIES:
        return _fallback(j, J, rec, WHY_TRIES, None)
    return _launch(j, J, rec, resume=True)


def run(j, J):
    """app/jobs.py pipeline()'s fetch stage asks this first (J = app.jobs) -> True: the assembly line made the video's footage,
    review, build, render and join (those stages are done); False: today's flow from where the video stands. Raises only
    J.Cancelled (a Cancel while the line ran); anything else that goes wrong sends the video the usual way"""
    try:
        return _run(j, J)
    except J.Cancelled:
        raise
    except Exception as e:                                              # noqa: BLE001 - never what stops a video
        try:
            rec = j.get(KEY) if isinstance(j.get(KEY), dict) else {}
            proc = (getattr(J, "RT", {}).get(j.get("id")) or {}).get("proc")
            return _fallback(j, J, rec, f"the studio could not follow it ({type(e).__name__})",
                             proc if isinstance(proc, _Proc) else None)
        except J.Cancelled:
            raise
        except Exception:                                               # noqa: BLE001
            return False


# ------------------------------------------------------------------ status
def rec_words(rec):
    if not isinstance(rec, dict):
        return "no assembly line record (its footage not reached yet, or made before the line)"
    s = rec.get("state")
    if s == "not":
        return f"made the usual way: {rec.get('why')}"
    if s == "fell_back":
        return f"the assembly line stopped: {rec.get('why')} - the usual way from there"
    if s == "done":
        return f"made by the assembly line in {_min_words(rec.get('minutes') or 0)} min"
    return (f"assembly line {s} (try {int(rec.get('tries') or 0)} of {MAX_TRIES}" + (f", pid {rec['pid']}" if rec.get("pid") else "")
            + ")")


def status_lines(slug=None, proj=None):
    out = ["PAGE LINE: " + ("LOCKED - " + UNLOCK if locked() else "ON")]
    if slug:
        j = _read(os.path.join(proj or os.path.join(ROOT, "projects"), slug, "job.json"), {})
        out.append(f"  {slug}: " + rec_words(j.get(KEY) if isinstance(j, dict) else None))
    return out


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    a = sys.argv[1:]
    if not a or a[0] != "status":
        sys.exit("usage: python -m studio.linejob status [<slug>]")
    for ln in status_lines(a[1] if len(a) > 1 else None):
        print(ln)
    if len(a) > 1:
        os.chdir(ROOT)
        from studio import assembly as AS
        AS.status(a[1])
