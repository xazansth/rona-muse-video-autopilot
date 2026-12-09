# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""AI-FIRST GTA 6 GAMEPLAY - the FILL (V5.1, 2026-11-17 - the owner said "yes": Claude fills EVERY shot that needs gameplay by itself
when a GTA video is made; "The shots your script needs" becomes a REVIEW list of what Claude found; consent = ONE switch per member).

  python -m studio.gta6 fill <sid | slug> [--game gta5] [--cue N ...] [--all] [--n 3] [--windows 2] [--fresh] [--no-look]
                                 [--detach] [--wait MIN] [--status] [--how auto|page|console|pipeline]
      the script's shot list (its `capture cueNN` rows) -> per shot, in this order: the member's OWN recording / own stream clip /
      a link they pasted for it (never touched) > the GTA 6 Stream Farm's clip memory (studio.livememory.match: a clip the brain
      filed for THIS shot counts 0.8; >= gtacue.MEM_STRONG = no YouTube search) > the exact moment in other creators' public YouTube
      videos (gtacue.cuefind on the shot's own words: captions / chapters / replay peak -> a <= 28-s window) > nothing (the row stays:
      Paste a link / Use my recording; the video shows the gap tier's closest official moment - never a text card). pack / device
      rows and the filler shots gen01-04 are never filled. Each candidate is LOOKED at before any use (studio.headless Read agents
      on copies of its 1-s sheets; no headless Claude here = it waits for the console's look: picks --look -> pick --take). A pick is
      cue-bound (creator "fill": true - only its shot's lines, never place's free matching or a Short's pool), one moment once per
      script, at most PER_CHANNEL shots per creator per script (soft), 2 picks for a shot on 3+ lines, credited like every creator clip.
      --detach: ONE detached process per PC (library/gta6/.fill.lock; another fill running = the shots are queued for it); --wait N
      never fills in its own process: it makes sure a detached fill runs for the script, then waits up to N minutes for every
      gameplay shot to reach an end state (or the job to pause / stop) - a cancel ends only the waiter; --status: one line.
  python -m studio.gta6 picks <sid | slug> [--game gta5] [--look]      the review list in text (--look: every candidate waiting for
      the console's look with its sheets and the exact pick command)
  python -m studio.gta6 pick <sid | slug> --cue N (--take <cand id> --from s --to s [--box x,y,w,h] | --pass <cand id> --why <code> |
                             --skip | --unskip)                         the console's look and the review list's row actions
Consent: the member's switch (gtacue.member_consent - "member" mode), or a script's own old consent; anything else = the member's own
stream clips only. Load: per shot <= 1 search (cached 24 h) + <= 3 caption reads (cached per video) + <= 2 windows; a request = ONE
yt-dlp call (a new caption read 2, a window 2); caps AUTO_SHOTS a script a day by itself, DAY_SHOTS a PC, REQ_HOUR (REQ_HOUR_HOME
without a proxy lane) / DAY_REQ (+ DAY_CLICK for clicks) in library/gta6/fill_budget.json, REQ_RUN / DL_RUN a run, FREE_GB before each
window; the first YouTube block stops the YouTube part (the memory part goes on); it yields to another video's footage step
(joblock's sourcing line, another process's ytlock download mark); below-normal priority (procprio); no GPU needed.
Two clocks (2026-11-17, the owner: "unlock it now that way we can catch bugs instead of waiting the next day"). The TOOLS' clock
(gtacue.gates_open(): open since 2026-11-17 14:45 UTC): before it a GTA 6 list ran on PRE_READ / PRE_WIN and only on a click, in the
console or in the pipeline; once open it starts by itself (due) and runs on the normal budget (N_READ / N_WIN) - before the game is out
too. The RELEASE clock (gtacue.unlocked() - never launched()): until it a GTA 6 shot with nothing clean is "later" and a shot an
official moment shows is left to the pack (most finds are trailers / fakes), no "this week" search filter, the prelaunch LOOK line;
after it the shots "later" / "none" are done again at +2 / 6 / 12 / 24 h (fresh searches, each PC with its own 0-20 min delay). The
GTA 5 rehearsal runs fully on either side.
Files: script_lab/scripts/<sid>/fill.json (per-shot state, read-modify-written under the capture lock with a STRICT read) + fill.log;
the job "fill" in library/gta6/state.json only through gta6._job."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, datetime as _dt, glob, json, os, random, re, shutil, subprocess, sys, tempfile, threading, time

from studio import gta6 as G, gtacue as GC
from studio import jsonio as JIO
from studio.fslock import drop_stale, excl_open

AUTO_SHOTS, DAY_SHOTS, AUTO_REHEARSAL, RUN_SHOTS = 40, 60, 12, 80
N_READ, N_WIN, PRE_READ, PRE_WIN, REFILL_READ = 3, 2, 2, 1, 2
MEM_MIN = 0.35
REQ_HOUR, REQ_HOUR_HOME, DAY_REQ, DAY_CLICK, REQ_RUN, DL_RUN = 240, 150, 600, 300, 300, 60
FREE_GB, LOW_RAM_GB = 5.0, 3.0
LOOK_BATCH, LOOK_PAR, LOOK_MAX, LOOK_DAY, LOOK_IMG = 4, 3, 12, 30, 24
RUN_MIN, RUN_MAX, LINK_TOL = 4.0, 10.0, 1.5      # the clean seconds a take keeps (4-10 s); a pasted link: its whole length, +- this
REFILL_H, REFRESH_S, REFILL_MAX = (2, 6, 12, 24), 3000, 40
JITTER_MIN, PER_CHANNEL, SPARE_DAYS, FINDS_GB = 20, 4, 3, 3.0
WAIT_DEF, BUSY_WAIT, BUSY_POLL, WAIT_POLL = 30, 1800, 60, 10.0
NONE_EVERY, NONE_DAY = 6 * 3600, 3
LOCK_STALE, LOCK_BEAT, JOB_EVERY = 600, 60.0, 2.0
TAKE_TRIES = 3   # a clean candidate whose take failed for no fault of its own (a full disk, ffmpeg): tried by this many runs, then dropped
FREE_SPAWN = os.name == "nt"     # (Windows: the waiter starts the fill through a short-lived launcher - never as its own child)
END = ("pick", "own", "link", "none", "later", "skip", "look_console", "off")    # a shot in one of these needs nothing from the fill now
WHY = ("ok", "wrong_moment", "trailer", "not_real", "other_game", "facecam", "logo", "captions", "overlay", "menu", "dark", "violence", "cut")
GAME_LABEL = {"gta6": "GTA 6", "gta5": "GTA 5"}


def _quiet(*_a, **_k):
    pass


def after_unlock():
    """the fill's RELEASE clock: GTA 6 can be played somewhere (gtacue.unlocked: now >= the unlock - never the local date) - the re-fill
    passes, the search filters, "later", the prelaunch LOOK line; the automatic start and the budget follow gtacue.gates_open()"""
    return GC.unlocked()


def _alive(pid):
    try:
        from studio.joblock import _alive as a
        return bool(pid) and a(int(pid))
    except Exception:                                     # noqa: BLE001
        return False


def _lib(*a):
    return os.path.join(G.ROOT, "library", "gta6", *a)


def lock_p():
    return _lib(".fill.lock")


def budget_p():
    return _lib("fill_budget.json")


def fill_p(sid):
    """script_lab/scripts/<sid>/fill.json (the script id checked like the capture data's)"""
    return os.path.join(os.path.dirname(G._cap_p(sid)), "fill.json")


def log_p(sid):
    return os.path.join(os.path.dirname(G._cap_p(sid)), "fill.log")


def _norm(d, sid):
    d = d if isinstance(d, dict) else {}
    d["v"], d["sid"] = 1, sid
    if not isinstance(d.get("games"), dict):
        d["games"] = {}
    if not isinstance(d.get("runs"), list):
        d["runs"] = []
    return d


def _g(F, game):
    g = F["games"].setdefault(game, {})
    for k, v in (("shots", {}), ("used", {}), ("auto", {}), ("refill", {"done": []})):
        if not isinstance(g.get(k), type(v)):
            g[k] = v
    return g


def read(sid):
    """the script's fill.json (a plain read: the page / a view) -> its dict"""
    return _norm(JIO.read_json(fill_p(sid), {}) or {}, sid)


def update(sid, fn):
    """read-modify-write fill.json under the capture lock with a STRICT read (a refused read raises - never {} written back over
    every shot): fn(F) changes F in place -> its return value, else F"""
    p = fill_p(sid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with G._CapLock(p):
        F = _norm(JIO.read_json(p, {}, strict=True) or {}, sid)
        r = fn(F)
        G._w(p, F)
    return F if r is None else r


def _shot(F, game, cue):
    return _g(F, game)["shots"].setdefault(cue, {})


def _set(sid, game, cue, **kv):
    def fn(F):
        sh = _shot(F, game, cue)
        for k, v in kv.items():
            if v is None:
                sh.pop(k, None)
            else:
                sh[k] = v
        sh["t"] = round(time.time(), 3)
    update(sid, fn)


# ------------------------------------------------------------------------------------------------ the job (state.json "fill")
_JT = {"t": 0.0, "kv": {}}


def _job(force=False, **kv):
    """the job "fill" through gta6._job only - at most every JOB_EVERY s (force: now); a state.json that stays unreadable is said,
    never a stop"""
    _JT["kv"].update(kv)
    now = time.time()
    if not force and now - _JT["t"] < JOB_EVERY:
        return
    _JT["t"] = now
    kv_, _JT["kv"] = _JT["kv"], {}
    try:
        G._job("fill", **kv_)
    except Exception as e:                                # noqa: BLE001
        print(f"[fill] (the job state could not be written: {str(e)[:100]})", flush=True)


def job():
    """the job "fill" as the page / the waiter reads it: a "running" one with a dead pid (or 2 h silent) = stopped (gta6.job); a
    "starting" one older than 60 s whose pid is gone (or missing) = stopped; "paused" has no process on purpose (a block)"""
    j = G.job("fill")
    if j.get("status") == "starting" and time.time() - float(j.get("t") or 0) > 60 and not _alive(j.get("pid")):
        j["status"] = "stopped"
    return j


def _cancelled():
    try:
        return bool((G._st().get("fill") or {}).get("cancel"))
    except Exception:                                     # noqa: BLE001
        return False


def on_switch_off():
    """the member turned the switch OFF (gtacue.set_member_consent): the running fill stops between two steps; queued shots cleared"""
    try:
        if G.job("fill").get("status") in ("starting", "running", "paused"):
            G._job("fill", cancel=True)
    except Exception as e:                                # noqa: BLE001 - state.json unreadable: the fill checks the switch itself too
        print(f"[fill] (the job could not be told to stop: {str(e)[:100]})", flush=True)
    from studio import scripter as SC
    for p in glob.glob(SC.D("scripts", "*", "fill.json")):
        sid = os.path.basename(os.path.dirname(p))

        def fn(F):
            for g in F["games"].values():
                for sh in (g.get("shots") or {}).values():
                    if sh.get("state") in ("queued", "searching"):
                        sh["state"] = "todo"
                    sh.pop("asked", None)
        try:
            update(sid, fn)
        except (Exception, SystemExit):                   # noqa: BLE001
            pass


# ------------------------------------------------------------------------------------------------ one fill per PC
class _Lock:
    """library/gta6/.fill.lock (O_EXCL, the holder's pid; touched every LOCK_BEAT s by fill()'s heartbeat thread - a look round of
    2 x 600 s or a long take never lets it look stale): stale = its pid gone OR LOCK_STALE s without a touch (a reused Windows pid
    never keeps it)"""

    def __init__(self):
        self.p, self.mine, self.t = lock_p(), False, 0.0

    def holder(self):
        try:
            with open(self.p, encoding="utf-8") as fh:
                pid = int(fh.read().strip() or 0)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            pid = 0
        try:
            age = time.time() - os.path.getmtime(self.p)
        except OSError:
            return None
        if age > LOCK_STALE or (pid and not _alive(pid)) or (not pid and age > 5):
            return None
        return pid or -1

    def acquire(self):
        os.makedirs(os.path.dirname(self.p), exist_ok=True)
        for _ in range(3):
            try:
                fd = excl_open(self.p)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                self.mine, self.t = True, time.time()
                return True
            except FileExistsError:
                if self.holder() is None and drop_stale(self.p):
                    continue
                return False
            except OSError:                               # (a folder that cannot hold it: no lock - runs anyway)
                return True
        return False

    def touch(self, force=False):
        if self.mine and (force or time.time() - self.t > LOCK_BEAT):
            try:
                os.utime(self.p)
            except OSError:
                pass
            self.t = time.time()

    @contextlib.contextmanager
    def beating(self):
        """with lk.beating(): a daemon thread touches the lock every LOCK_BEAT s while the block runs (2026-11-17 review: one look
        round - run_many, up to 2 x 600 s - plus up to 24 takes on a CPU-only PC ran past LOCK_STALE untouched; running() then said
        no fill, a click spawned a second one and its acquire() dropped the live lock: two fills, double the YouTube load)"""
        stop = threading.Event()

        def beat():
            while not stop.wait(LOCK_BEAT):
                self.touch(force=True)
        th = threading.Thread(target=beat, daemon=True, name="gta6-fill-lock")
        th.start()
        try:
            yield
        finally:
            stop.set()
            th.join(5)

    def release(self):
        if self.mine:
            try:
                os.remove(self.p)
            except OSError:
                pass
            self.mine = False


def running():
    """another live fill holds the PC's fill lock -> its pid, else None"""
    return _Lock().holder()


# ------------------------------------------------------------------------------------------------ the request budget
class BudgetOut(Exception):
    """the YouTube part stops: "blocked" (YouTube blocks this PC), "budget" (a cap), "disk" (under FREE_GB)"""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _free_gb(path=None):
    try:
        return shutil.disk_usage(path or G.ROOT).free / 1e9
    except OSError:
        return 999.0


def _ram_gb():
    try:
        from studio import streamclips as SCL
        return float(SCL.free_ram_gb())
    except Exception:                                     # noqa: BLE001
        return 99.0


def _req_hour():
    """REQ_HOUR with a download proxy lane saved, REQ_HOUR_HOME on the home internet alone"""
    try:
        from studio import netproxy as NP
        return REQ_HOUR if any(l.get("proxy") for l in NP.lanes()) else REQ_HOUR_HOME
    except Exception:                                     # noqa: BLE001
        return REQ_HOUR_HOME


def _blocked_until():
    try:
        from studio import nichefinder as NF
        b = NF._block_read() or {}
        t = float(b.get("at") or 0) + float(NF.BLOCK_WAIT)
        return t if t > time.time() else time.time() + 3600
    except Exception:                                     # noqa: BLE001
        return time.time() + 3600


def _budget_use(how, n, kind, now=None):
    """one request (or a refusal) against library/gta6/fill_budget.json - shared by every run of this PC: the last 24 h"""
    now = now or time.time()
    p = budget_p()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with G._CapLock(p):
        B = JIO.read_json(p, {}, strict=True) or {}
        B = B if isinstance(B, dict) else {}
        rq = [x for x in (B.get("req") or []) if isinstance(x, dict) and now - float(x.get("t") or 0) < 86400]
        hour = sum(int(x.get("n") or 0) for x in rq if now - float(x["t"]) < 3600)
        auto = sum(int(x.get("n") or 0) for x in rq if x.get("how") == "auto")
        tot = sum(int(x.get("n") or 0) for x in rq)
        if hour + n > _req_hour() or tot + n > DAY_REQ + DAY_CLICK or (how == "auto" and auto + n > DAY_REQ):
            return False
        rq.append({"t": round(now, 1), "n": n, "how": how, "k": kind})
        B["req"] = rq
        B["shots"] = [x for x in (B.get("shots") or []) if isinstance(x, (int, float)) and now - x < 86400]
        G._w(p, B)
    return True


def _budget_shots(n=None, now=None):
    """the shots this PC filled BY ITSELF in the last 24 h (n = add n now) -> their number"""
    now = now or time.time()
    p = budget_p()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with G._CapLock(p):
        B = JIO.read_json(p, {}, strict=True) or {}
        B = B if isinstance(B, dict) else {}
        sh = [x for x in (B.get("shots") or []) if isinstance(x, (int, float)) and now - x < 86400]
        if n:
            sh += [round(now, 1)] * int(n)
            B["shots"] = sh
            G._w(p, B)
    return len(sh)


class _Budget:
    """a run's YouTube budget: take("search" 1 | "read" 2 | "dl" 2) before each uncached request - BudgetOut when YouTube blocks
    this PC, a cap is reached (REQ_RUN / DL_RUN a run, REQ_HOUR / DAY_REQ / DAY_CLICK on the PC) or the disk is under FREE_GB"""

    def __init__(self, how="console"):
        self.how, self.req, self.dl, self.stopped = how, 0, 0, None

    def take(self, kind):
        if self.stopped:
            raise BudgetOut(self.stopped)
        if G._yt_blocked():
            self.stopped = "blocked"
            raise BudgetOut("blocked")
        n = 1 if kind == "search" else 2
        if kind == "dl" and (self.dl >= DL_RUN or _free_gb() < FREE_GB):
            self.stopped = "disk" if self.dl < DL_RUN else "budget"
            raise BudgetOut(self.stopped)
        if self.req + n > REQ_RUN or not _budget_use(self.how, n, kind):
            self.stopped = "budget"
            raise BudgetOut("budget")
        self.req += n
        self.dl += kind == "dl"


def _busy():
    """another video's footage step runs (a live ticket in studio.joblock's sourcing line) or another process downloads from YouTube
    (a studio.ytlock download mark) -> its words, else \"\" (the fill then yields: its YouTube part waits, the rest goes on)"""
    try:
        from studio import joblock as JL
        q = JL.queue()
        if q:
            return f"the footage of {q[0].get('slug') or 'another video'}"
    except Exception:                                     # noqa: BLE001
        pass
    try:
        from studio import ytlock
        for m in ytlock.downloads():
            if m.get("pid") != os.getpid():
                return str(m.get("what") or "another download")
    except Exception:                                     # noqa: BLE001
        pass
    return ""


# ------------------------------------------------------------------------------------------------ the shots
def target_sid(target):
    """a script id or a project made from one -> the script id (SystemExit for a project with no script id: not filled in v1)"""
    t = str(target or "").strip()
    try:
        _p, _o, sid, _c = G._capture_target(t)
    except SystemExit:
        if G.cap_exists(t):
            return t
        raise
    if not sid:
        raise SystemExit(f"{t}: its script is not a Script Reaper script (no script id) - Claude fills only a GTA script's shot list "
                         f"in v1: record the shots or paste links")
    return sid


def items(sid, game):
    """the script's gameplay shots (its capture rows) -> {cue: capture item} (SystemExit: no shot list)"""
    res = G.capture(sid, game, write_files=False)
    return {i["cue"]: i for i in res["cues"]}, res


def have(sid, game):
    """what My gameplay already holds for each shot of the script -> {cue: {"own": [gid], "link": [gid], "pick": [gid], "wait":
    [gid]}} - own = the member's recording (or own stream clip; with no script too), link = a link they pasted for it (pinned),
    pick = a creator clip taken for it (Claude's fill or a console take; checked), wait = a taken clip not checked yet"""
    out = {}
    for g in G.gameplay_list():
        c = g.get("cue")
        if not c or (G.gp_game(g.get("game")) or "gta6") != game or (g.get("script") and g["script"] != sid):
            continue
        cr = g.get("creator")
        row = out.setdefault(c, {"own": [], "link": [], "pick": [], "wait": []})
        if not cr:
            row["own"].append(g["id"])
        elif g.get("script") != sid or cr.get("retired"):
            continue
        elif cr.get("via") == "link":
            row["link"].append(g["id"])
        elif cr.get("checked") is False:
            row["wait"].append(g["id"])
        else:
            row["pick"].append(g["id"])
    return out


def allowed(sid, game="gta6"):
    """-> (the sources the fill may use, why): the member's switch on (and no newer Turn off of this script) or the script's own
    old consent -> {memory, find, link}; else {own} - the member's own stream clips only - and "consent\""""
    m = GC.script_mode(sid)
    if m in ("member", "script"):
        return {"memory", "find", "link"}, None
    return {"own"}, "consent"


def _num(c):
    return int(re.sub(r"\D", "", str(c)) or 0)


def _today():
    return _dt.datetime.fromtimestamp(GC.now()).date().isoformat()


def _jitter():
    """this PC's own delay for the launch re-fill passes (0-JITTER_MIN min, drawn once: state.json "fill_jitter")"""
    try:
        v = (G._st().get("fill_jitter") or {}).get("min")
        if isinstance(v, (int, float)):
            return float(v)
    except Exception:                                     # noqa: BLE001
        pass
    v = round(random.uniform(0, JITTER_MIN), 2)
    try:
        G._job("fill_jitter", min=v)
    except Exception:                                     # noqa: BLE001
        pass
    return v


def refill_due(F, game):
    """the launch re-fill pass due now (2 / 6 / 12 / 24 h after the unlock + this PC's jitter, not done yet) -> its hour, else None"""
    if game != "gta6" or not after_unlock():
        return None
    done = set((_g(F, game).get("refill") or {}).get("done") or [])
    el = (GC.now() - GC.unlock_ts()) / 3600.0 - _jitter() / 60.0
    due = [h for h in REFILL_H if el >= h and h not in done]
    return max(due) if due else None


def _none_due(sh, now=None):
    """a shot still "none" (the rehearsal, or after the launch passes): once every NONE_EVERY, at most NONE_DAY tries a day"""
    now = now or time.time()
    tr = [float(x) for x in (sh.get("tries") or []) if isinstance(x, (int, float)) and now - x < 86400]
    return len(tr) < NONE_DAY and (not tr or now - max(tr) >= NONE_EVERY)


def plan(sid, game, F, its, hv, how="console", only=None, all_=False, refill=None):
    """the shots to do now, in order: priority 1 (the hook), 2 (3+ lines), 3, then the ones with an official suggest (before the
    unlock a GTA 6 list leaves those to the pack: "later"); skipped: own / own stream / the member's link / a pick taken / skip /
    look_console / an end state with nothing due -> (todo, capped, later) - capped = past the 40-shot auto cap (they stay "todo")"""
    g = _g(F, game)
    pre = game == "gta6" and not after_unlock()
    want = None if only is None else {G.cue_id(c) for c in only}
    order = sorted(its.values(), key=lambda i: (i["priority"], bool(i.get("suggest")), _num(i["cue"])))
    todo, later = [], []
    for it in order:
        c = it["cue"]
        h = hv.get(c) or {}
        if h.get("own") or h.get("link") or h.get("pick") or h.get("wait"):
            continue
        if want is not None and c not in want:
            continue
        sh = g["shots"].get(c) or {}
        st = sh.get("state")
        if st == "skip" or (st == "look_console" and want is None):
            continue
        if pre and it.get("suggest") and want is None:
            later.append(c)                               # (before the unlock: Rockstar's own moment shows it - left to the pack)
            continue
        if st in ("none", "later") and want is None:
            if refill is not None and (refill > 2 or it["priority"] <= 2):
                pass
            elif st == "none" and (game != "gta6" or after_unlock()) and _none_due(sh):
                pass
            else:
                continue
        todo.append(c)
    capped = []
    if how == "auto" and want is None:
        asked = [c for c in todo if (g["shots"].get(c) or {}).get("asked")]
        rest = [c for c in todo if c not in asked]
        day = _today()
        a = g.get("auto") or {}
        used = int(a.get("n") or 0) if a.get("day") == day else 0
        cap = (AUTO_REHEARSAL if game != "gta6" else AUTO_SHOTS) - used
        pc = DAY_SHOTS - _budget_shots()
        n = max(0, min(cap, pc))
        todo, capped = asked + rest[:n], rest[n:]
    elif not all_ and want is None:
        todo, capped = todo[:RUN_SHOTS], todo[RUN_SHOTS:]
    else:
        todo, capped = todo[:RUN_SHOTS], todo[RUN_SHOTS:]
    if refill is not None:
        todo = todo[:REFILL_MAX]
    return todo, capped, later


def request(sid, cues=None, all_=False, game="gta6", how="page"):
    """queue shots for the (next) fill: the given cues, else every open shot of the list (all_: past the auto cap too) -> how many"""
    its, _res = items(sid, game)
    hv = have(sid, game)
    want = {G.cue_id(c) for c in cues} if cues else None

    def fn(F):
        g = _g(F, game)
        n = 0
        for c in its:
            h = hv.get(c) or {}
            if h.get("own") or h.get("link") or h.get("pick") or (want is not None and c not in want):
                continue
            sh = g["shots"].setdefault(c, {})
            if want is None and sh.get("state") in ("pick", "skip", "look_console", "none", "later", "found", "look") and not all_:
                continue
            if want is None and sh.get("state") == "skip":
                continue
            sh.update(state="queued", asked=how, t=round(time.time(), 3))
            n += 1
        return n
    return update(sid, fn)


def next_target(done=()):
    """the next script with queued shots (newest request first), never one in done -> (sid, game) or None"""
    from studio import scripter as SC
    best = None
    for p in glob.glob(SC.D("scripts", "*", "fill.json")):
        sid = os.path.basename(os.path.dirname(p))
        F = _norm(JIO.read_json(p, {}) or {}, sid)
        for gm, g in F["games"].items():
            if (sid, gm) in done:
                continue
            ts = [float(sh.get("t") or 0) for sh in (g.get("shots") or {}).values() if sh.get("state") == "queued"]
            if ts and (best is None or max(ts) > best[0]):
                best = (max(ts), sid, gm)
    return (best[1], best[2]) if best else None


# ------------------------------------------------------------------------------------------------ candidates
def _used_by(g, cue, key, t=None, near=20.0):
    """the moment is used by ANOTHER shot of this script (the "used" map: yt:<vid>:<t // 20>, live:<watch>:<rec // 30>; a
    neighbouring bucket within `near` s counts as the same moment) -> that shot's cue, else None"""
    kind, src, _b = (key.split(":", 2) + ["", ""])[:3]
    for k, v in (g.get("used") or {}).items():
        vc = v.get("cue") if isinstance(v, dict) else v
        if vc == cue:
            continue
        k1, s1, _b1 = (k.split(":", 2) + ["", ""])[:3]
        if k == key:
            return vc
        if k1 == kind and s1 == src and t is not None and isinstance(v, dict) and v.get("t") is not None \
                and abs(float(v["t"]) - float(t)) < near:
            return vc
    return None


def _rejected(sh, cid):
    return any(r.get("id") == cid for r in sh.get("rejected") or [] if isinstance(r, dict))


def _channels(g, sid):
    """the channels this script's picks come from -> {channel: shots}"""
    out = {}
    for sh in (g.get("shots") or {}).values():
        for p in sh.get("picks") or []:
            ch = (p or {}).get("channel")
            if ch:
                out[ch] = out.get(ch, 0) + 1
    return out


def _mem_sheets(sid, cid, clip):
    """1-s frame sheets of a memory clip (what the look reads; its second on each tile) -> their paths"""
    d = os.path.join(os.path.dirname(fill_p(sid)), "fill_sheets", re.sub(r"[^A-Za-z0-9_.-]", "_", cid)[:90])
    have_ = sorted(glob.glob(os.path.join(d, "*.jpg")))
    if have_:
        return have_
    try:
        os.makedirs(d, exist_ok=True)
        return [os.path.join(GC.ROOT, p) if not os.path.isabs(p) else p for p in GC._sheet(clip, d, 1)]
    except (Exception, SystemExit):                       # noqa: BLE001 - a sheet is a help: the look then says it saw none
        return []


def mem_cands(sid, game, it, sh, g, srcs):
    """the clip memory first (studio.livememory.match on the shot's words; a clip the brain filed for THIS shot counts 0.8) ->
    [cand] best first, <= 2: other streamers' clips only with the switch / the script's consent, the member's own stream always"""
    try:
        from studio import livememory as LM
    except Exception:                                     # noqa: BLE001 - no memory on this PC
        return []
    q = GC.cue_query(it)
    if not q:
        return []
    key = "script_" + re.sub(r"[^a-z0-9_]", "", sid.lower())[:40] + "-" + game
    rows = {}
    try:
        for sc, cid, nt in LM.match(q, game, n=3):
            rows[cid] = (float(sc), nt)
    except Exception:                                     # noqa: BLE001 - the memory is a help, never a blocker
        pass
    for p in glob.glob(LM.mem_d("ideas", key, "clips", "*.json")):   # (filed for this very shot by the brain)
        nt = JIO.read_json(p, {}) or {}
        if nt.get("cid") and nt.get("cue") == it["cue"]:
            rows[nt["cid"]] = (max(rows.get(nt["cid"], (0.0, None))[0], 0.8), nt)
    out = []
    for cid, (sc, nt) in rows.items():
        if nt.get("cue") == it["cue"] and nt.get("idea") == key:
            sc = max(sc, 0.8)
        own = nt.get("rights") == "own"
        if sc < MEM_MIN or _rejected(sh, "m:" + cid) or (not own and "memory" not in srcs) or (nt.get("game") or "gta6") != game:
            continue
        rec = nt.get("rec") or [0, 0]
        ukey = f"live:{nt.get('watch')}:{int(float(rec[0]) // 30)}"
        if _used_by(g, it["cue"], ukey, float(rec[0]), near=30.0):
            continue
        clip, _n = LM.find_clip(cid)
        if not clip:
            continue
        out.append({"id": "m:" + cid, "src": "memory", "score": round(sc, 2), "title": str(nt.get("title") or "")[:200],
                    "channel": str(nt.get("streamer") or "")[:80], "site": "twitch", "url": nt.get("url") or "",
                    "t0": float(rec[0]), "secs": round(float(rec[1]) - float(rec[0]), 1), "sheets": [], "wall": nt.get("wall"),
                    "rights": nt.get("rights"), "own": own, "ukey": ukey, "violence": list(nt.get("violence") or [])[:6],
                    "filed": nt.get("cue") == it["cue"], "clip": clip,
                    **({"before_release": True, "note": f"streamed before GTA 6 came out ({GC.launch_day().isoformat()}): most such "
                                                         f"streams show trailers, mods or fakes - LOOK extra carefully"}
                       if nt.get("before_release") else {})})
    out.sort(key=lambda c: -c["score"])
    for c in out[:2]:
        c["sheets"] = _mem_sheets(sid, c["id"][2:], c.pop("clip"))
    for c in out[2:]:
        c.pop("clip", None)
    return out[:2]


_VID_RX = re.compile(r"\[cuefind\]\s+(?:FOUND\s+\S+-)?([A-Za-z0-9_-]{11})\b")


def _sp():
    """the search filter after the unlock: uploads of this week / month / year since it (the release clock)"""
    days = (GC.now() - GC.unlock_ts()) / 86400.0
    return GC.SP_WEEK if days <= 6.5 else GC.SP_MONTH if days <= 30 else GC.SP_YEAR


def yt_cands(sid, game, it, sh, g, ctx):
    """cuefind on the shot's own words in other creators' public videos -> [cand] best first (<= N_WIN; before the tools' gates open
    a GTA 6 list PRE_READ / PRE_WIN - gtacue.gates_open, 2026-11-17 14:45 UTC; a re-fill reads <= REFILL_READ NEW videos, never one
    already read for this shot). The search filter and the prelaunch flag stay on the release clock (ctx "after")"""
    q = GC.cue_query(it)
    if not q:
        return []
    six = game == "gta6"
    pre = six and not ctx["after"]
    refill = bool(sh.get("refill"))
    n_read, n_win = (PRE_READ, PRE_WIN) if six and not ctx["open"] else (ctx.get("n") or N_READ, ctx.get("windows") or N_WIN)
    seen = set(((sh.get("searched") or {}).get("vids")) or [])
    rej = {r.get("vid") for r in sh.get("rejected") or [] if isinstance(r, dict) and r.get("vid")}
    if refill:
        n_read = min(n_read, REFILL_READ)
    excl = rej | (seen if refill else set())
    d = GC.cue_dir(q, game)
    before = {f.get("id") for f in (JIO.read_json(os.path.join(d, "finds.json"), {}) or {}).get("finds", [])}
    read = []

    def say(line):
        m = _VID_RX.search(str(line))
        if m:
            read.append(m.group(1))
        ctx["log"](line)
    fresh = REFRESH_S if (refill or ctx.get("fresh")) else False
    try:
        fs = GC.cuefind(q, game, n_read, say=say, note=False, max_finds=n_win, fresh=fresh, budget=ctx["budget"], exclude=excl,
                        sp=(_sp() if six and ctx["after"] else None), prelaunch=(pre if six else None))
    except SystemExit as e:
        ctx["log"](f"[fill]   {it['cue']}: {e}")
        fs = []
    except Exception as e:                                # noqa: BLE001 - NF.YtBlocked out of the search: the YouTube part stops
        if type(e).__name__ == "YtBlocked" or re.search(r"not a bot|blocked", str(e), re.I):
            ctx["budget"].stopped = "blocked"
        ctx["log"](f"[fill]   {it['cue']}: the search stopped ({str(e)[:120]})")
        fs = []
    if not isinstance(sh.get("searched"), dict):
        sh["searched"] = {}
    sh["searched"].update(q=q, t=round(time.time(), 1), fresh=bool(fresh), launched=bool(ctx["after"]), dir=os.path.relpath(d, GC.ROOT).replace(os.sep, "/"),
                          vids=sorted(set(read) | seen)[:40])
    out = []
    for f in sorted(fs, key=lambda f: (f.get("id") in before, -float(f.get("score") or 0))):
        cid = "y:" + str(f.get("id"))
        if (f.get("game") or game) != game or _rejected(sh, cid) or f.get("vid") in rej:
            continue
        if not os.path.exists(os.path.join(GC.ROOT, str(f.get("file") or ""))):
            continue
        named = float(f.get("named_at") or (f.get("window") or [0])[0])
        ukey = f"yt:{f['vid']}:{int(named // 20)}"
        if _used_by(g, it["cue"], ukey, named):
            continue
        out.append({"id": cid, "src": "find", "score": float(f.get("score") or 0), "title": str(f.get("title") or "")[:200],
                    "channel": str(f.get("channel") or "")[:80], "site": "youtube", "url": f.get("url") or "", "vid": f.get("vid"),
                    "t0": float((f.get("window") or [0])[0]), "named": named, "secs": round(float((f.get("window") or [0, 0])[1]) -
                                                                                            float((f.get("window") or [0, 0])[0]), 1),
                    "sheets": [os.path.join(GC.ROOT, p) for p in (f.get("sheets") or [])], "uploaded": f.get("uploaded"),
                    "note": f.get("note"), "ukey": ukey, "new": f.get("id") not in before})
    out.sort(key=lambda c: (-c["score"], -(int(str(c.get("uploaded") or "0").replace("-", "") or 0))))
    return out[:n_win]


def _rank(cands, g, sid):
    """best first: the look's ok, its fit, the score, the newest upload, a channel this script does not use yet (PER_CHANNEL soft)"""
    ch = _channels(g, sid)

    def key(c):
        lk = c.get("look") or {}
        return (0 if lk.get("ok") else 1, -int(lk.get("fit") or 0), 1 if ch.get(c.get("channel"), 0) >= PER_CHANNEL else 0,
                -float(c.get("score") or 0), -(int(str(c.get("uploaded") or c.get("wall") or "0")[:10].replace("-", "") or 0)),
                1 if ch.get(c.get("channel")) else 0, -(float((lk.get("to") or 0)) - float(lk.get("from") or 0)))
    return sorted(cands, key=key)


# ------------------------------------------------------------------------------------------------ the takes
def _gp_meta(gid):
    return JIO.read_json(os.path.join(G.GP_D, str(gid), "meta.json"), {}) or {}


def take_cand(sid, game, cue, cand, a=None, b=None, box=None, look=None, say=_quiet):
    """one candidate -> a recording in My gameplay for that shot: a find = gtacue.take (box + the fill meta in the SAME write); a
    memory clip = livememory.take (box in pixels) + gameplay_ok with the fill meta (an own stream: the member's own recording);
    both always tagged (cue_recordings reads the moments from tags.json) -> the gid"""
    cid = str(cand.get("id") or "")
    lk = dict(look or {}, **({"from": a, "to": b} if a is not None else {}), **({"box": box} if box else {}))
    extra = {"fill": True, "look": lk}
    if cid.startswith("y:"):
        gid = GC.take(cid[2:], cue, a, b, script=sid, game=game, tag=True, say=say, box=box, extra=extra)
    elif cid.startswith("m:"):
        from studio import livememory as LM
        clip, _n = LM.find_clip(cid[2:])
        if not clip:
            raise SystemExit(f"{cid}: the clip is no longer in the clip memory")
        px = None
        if box:
            wh = GC._wh(clip)
            if not wh:
                raise SystemExit(f"{cid}: its size could not be read - take it without --box")
            px = ",".join(str(v) for v in GC.box_crop(box, *wh))
        gid = LM.take(cid[2:], cue, script=sid, a=a, b=b, box=px, say=say, tag=True)
        if _gp_meta(gid).get("creator"):
            G.gameplay_ok(gid, say=say, extra=extra)
    elif cid.startswith("l:"):                            # (the member's pasted link, looked at: clean - used WHOLE, never cut or cropped)
        gid = cid[2:]
        bad = _link_why(gid, 0.0 if a is None else a, _link_secs(gid) if b is None else b, box)
        if bad:
            raise SystemExit(f"{cid}: a pasted link goes into the video whole - nothing cuts or crops it ({bad}): the member decides "
                             f"(their own recording or another link)")
        G.gameplay_ok(gid, say=say, extra={"look": lk})
    else:
        raise SystemExit(f"no candidate {cid!r}")
    return gid


def _picked(sid, game, cue, cand, gid):
    t_ = cand.get("named") if cand.get("src") == "find" else cand.get("t0")

    def fn(F):
        g = _g(F, game)
        sh = _shot(F, game, cue)
        sh["picks"] = [p for p in sh.get("picks") or [] if isinstance(p, dict)] + [
            {"gid": gid, "cand": cand.get("id"), "channel": cand.get("channel"), "t": round(time.time(), 1)}]
        sh["state"], sh["t"] = "pick", round(time.time(), 3)
        sh.pop("asked", None)
        if cand.get("ukey"):
            g["used"][cand["ukey"]] = {"cue": cue, "t": t_}
    update(sid, fn)


# ------------------------------------------------------------------------------------------------ Claude's look (headless)
LOOK_TIMEOUT = 600


def _headless_available():
    """headless Claude on this PC (asked ONCE a run: the Autopilot's cached 6-h answer, one tiny claude call only when it is older)"""
    try:
        from studio import headless
        return bool(headless.available())
    except Exception:                                     # noqa: BLE001
        return False


def _looks_today(add=0):
    """the look agents this PC ran in the last 24 h (LOOK_DAY: the member's Claude plan) - add = n more now -> the count"""
    now = time.time()
    p = budget_p()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with G._CapLock(p):
        B = JIO.read_json(p, {}, strict=True) or {}
        B = B if isinstance(B, dict) else {}
        lk = [x for x in (B.get("look") or []) if isinstance(x, (int, float)) and now - x < 86400]
        if add:
            lk += [round(now, 1)] * int(add)
            B["look"] = lk
            G._w(p, B)
    return len(lk)


def _sheet_span(k):
    """the seconds a sheet of a 1-s frame sheet set covers (studio.mapping: COLS x ROWS tiles a sheet)"""
    try:
        from studio import mapping as MP
        per = int(MP.COLS) * int(MP.ROWS)
    except Exception:                                     # noqa: BLE001
        per = 20
    return (k - 1) * per, k * per - 1


def _safe(cid):
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(cid))[:80]


def _look_prompt(game, entries, k, n):
    """the look prompt (the design's 6.2a) for one batch: entries = [(it, [cand + its sheet names])]"""
    gl = GAME_LABEL.get(game, game.upper())
    out = [f"# Gameplay clips for a {gl} video - pick the clean seconds (batch {k} of {n})",
           "STOP - everything you need is in THIS message and the pictures it names, all in your current folder. Open no other file.",
           "Reply with ONE ```json block and nothing else.",
           f"Each CANDIDATE is a short clip from another creator's {gl} video or live stream (or the member's own pasted link), shown as "
           "sheets: one frame a second, its second written on each tile. For each candidate decide:",
           "1. RIGHT MOMENT - the frames show exactly what the SHOT names (WHAT / WHERE). A streamer's face, a menu, a loading screen or "
           "another place is not it.",
           f"2. REAL {gl} GAMEPLAY - not a trailer, a mod, a fan-made video, " + ("GTA 5 for a GTA 6 shot, " if game == "gta6" else "GTA 6 for a GTA 5 shot, ") +
           "another game or real life.",
           "3. CLEAN - no facecam / webcam, no channel logo or watermark, no burnt-in captions or big text, no chat overlay, no alert pop-up. "
           "The game's own HUD is fine. One overlay in ONE corner may be cut away: \"box\" = [x, y, w, h] as fractions of the frame (0-1) "
           "of a part that keeps at least 75 % of the width and none of the overlay; otherwise it is not clean.",
           "4. ONE CAMERA TAKE - no cut inside your seconds (two neighbouring tiles of different places = a cut).",
           "5. SECONDS - the longest clean run of 4-10 s that shows it: \"from\" / \"to\" = the tile seconds.",
           "6. VIOLENCE - 0 none, 1 a weapon shown / a fight, 2 a shot at a person, a body, blood. A shot marked OPENS THE VIDEO: 1 or 2 = not clean.",
           "7. THE MEMBER'S PASTED LINK (an l: candidate) goes into the video WHOLE - nothing cuts or crops it: ok only when EVERY second of "
           "it passes 1-3 (cuts between clean takes of the right moment are fine), \"from\" = 0, \"to\" = its last second, \"box\" = null. A "
           "facecam, logo or overlay anywhere in it, or any part that is not clean or not the moment = ok false with that reason.",
           "```json",
           '[{"id": "<candidate id>", "ok": true, "why": "' + "|".join(WHY) + '",',
           '  "from": 3, "to": 11, "box": null, "violence": 0, "fit": 3}]',
           "```",
           "fit = 1-3: how exactly it shows the WHAT / WHERE (3 = exactly). One row per candidate, every candidate id below once."]
    for it, cands in entries:
        cands = [c for c in cands if c.get("_files")]     # (a candidate with no picture here is never asked: nobody answers for an unseen clip)
        if not cands:
            continue
        lines = " / ".join(f"\"{str(x.get('said') or '')[:90]}\"" for x in (it.get("lines") or [])[:3])
        out.append(f"## SHOT {it['cue']}" + (" (OPENS THE VIDEO)" if it.get("priority") == 1 else "") +
                   f" - WHAT: {it.get('what')} | WHERE: {it.get('where')} | its lines: {lines}")
        for c in cands:
            src = {"find": "YouTube", "memory": "Twitch live", "link": "the member's pasted link"}.get(c.get("src"), c.get("src"))
            if c.get("src") == "link":
                src += f", {float(c.get('secs') or 0):.0f} s long - used WHOLE (rule 7)"
            sh = ", ".join(f"{nm} ({a}-{b} s)" for nm, a, b in c["_files"])
            out.append(f"- {c['id']}: \"{str(c.get('title') or '')[:90]}\" ({c.get('channel') or '?'}, {src}" +
                       (f", uploaded {c['uploaded']}" if c.get("uploaded") else "") + (f", {str(c.get('wall'))[:16]}" if c.get("wall") else "") +
                       (f"; {c['note']}" if c.get("note") else "") + ("; filed for this shot" if c.get("filed") else "") + f") - sheets: {sh}")
    return "\n".join(out)


def _look_jobs(game, batches):
    """batches = [[(it, [cands])]] -> (headless jobs, their temp folders): each candidate's sheets copied into the agent's own temp
    folder (outside the repo: claude -p loads every CLAUDE.md from its cwd up), <= LOOK_IMG images an agent (past that a find's 2nd
    sheet is left out; a pasted link - judged WHOLE - goes in with every one of its sheets or not at all). A candidate with no picture
    copied (no sheet made, an empty sheets/ folder, past LOOK_IMG) is LEFT OUT of the prompt - nobody answers for a clip nobody saw:
    it stays unasked (the console's look) (2026-11-17 review). Each job carries "ids" (the candidates asked) and "seen" (per id the
    last second its sheets show); a batch with nothing to ask gets None in its place"""
    jobs, tmps = [], []
    for k, entries in enumerate(batches, 1):
        tmp = tempfile.mkdtemp(prefix="rona_gfill_look_")
        tmps.append(tmp)
        n_img = 0
        for it, cands in entries:
            for c in cands:
                c["_files"] = []
                sheets = [p for p in (c.get("sheets") or []) if os.path.isfile(p)]
                whole = c.get("src") == "link"
                if whole and n_img + len(sheets) > LOOK_IMG:
                    continue                              # (a link is judged on ALL its seconds: not in this agent's pictures)
                if n_img + len(sheets) > LOOK_IMG:
                    sheets = sheets[:1]
                files = []
                for i, p in enumerate(sheets, 1):
                    if n_img + len(files) >= LOOK_IMG:
                        break
                    nm = f"{_safe(c['id'])}_{i}.jpg"
                    try:
                        shutil.copy(p, os.path.join(tmp, nm))
                    except OSError:
                        if whole:
                            files = []
                            break
                        continue
                    a, b = _sheet_span(i)
                    files.append((nm, a, b))
                c["_files"] = files
                n_img += len(files)
        ids = {c["id"]: max(b for _nm, _a, b in c["_files"]) for _it, cs in entries for c in cs if c.get("_files")}
        if not ids:
            jobs.append(None)
            continue
        jobs.append({"name": f"look_{k}", "prompt": _look_prompt(game, entries, k, len(batches)), "cwd": tmp, "tools": "Read",
                     "model": "sonnet", "timeout": LOOK_TIMEOUT, "ids": set(ids), "seen": ids})
    return jobs, tmps


def _parse(text, ids):
    """an agent's answer -> {cand id: verdict} for the ids asked (review._parse_rows: the first JSON list of rows with an "id")"""
    try:
        from studio import review as RV
        rows = RV._parse_rows(text if isinstance(text, str) else "") or []
    except Exception:                                     # noqa: BLE001
        rows = []
    out = {}
    for r in rows:
        cid = str(r.get("id") or "").strip()
        if cid in ids:
            out[cid] = r
    return out


def _look(sid, game, cues, its, ctx):
    """Claude's look at the candidates of a batch of shots (+ the member's pasted links of those shots waiting for a look) -> {cand
    id: verdict} or None: no headless Claude here, LOOK_MAX agents this run / LOOK_DAY today used up, or every agent's answer broken
    after one more try - then those shots wait for the console's look (look_console). LOOK_BATCH shots an agent, LOOK_PAR at once (2
    under 8 GB of free RAM). Only candidates with a picture are asked (_look_jobs); each verdict carries the shot it was asked for
    ("_cue") and the last second its sheets showed ("_seen"); a clean one kept after a failed take keeps its look (no new agent)"""
    if ctx.get("look_ok") is None:
        ctx["look_ok"] = _headless_available()           # (asked ONCE a run)
    if not ctx["look_ok"]:
        return None
    g = _g(read(sid), game)
    entries, verdicts, asked_by = [], {}, {}
    for c in cues:
        cands = [dict(x) for x in (g["shots"].get(c) or {}).get("cands") or []]
        ask = []
        for x in cands:
            if x["id"] in asked_by:                       # (one clip matched by two shots of this round: judged for the FIRST one only -
                continue                                  #  a verdict is for its shot: "_cue")
            asked_by[x["id"]] = c
            lk = x.get("look") or {}                      # (a clean one whose take could not run last time - a full disk, the switch
            if lk.get("by") == "headless" and lk.get("ok") and time.time() - float(lk.get("t") or 0) < 86400:   # off: its look is kept)
                verdicts[x["id"]] = {"ok": True, "why": "ok", **{k: lk.get(k) for k in ("from", "to", "box", "violence", "fit")},
                                     "_seen": lk.get("seen"), "_t": lk.get("t"), "_cue": c}
            else:
                ask.append(x)
        if ask:
            entries.append((its[c], ask))
    for u in ctx.get("links") or []:                     # (the member's pasted links of this list waiting for Claude's look)
        if u.get("cue") in its and not u.get("_asked"):
            u["_asked"] = True
            asked_by["l:" + u["gid"]] = u["cue"]
            entries.append((its[u["cue"]], [{"id": "l:" + u["gid"], "src": "link", "title": u.get("title"), "channel": u.get("channel"),
                                             "sheets": [os.path.join(GC.ROOT, p) for p in u.get("sheets") or []], "note": u.get("note"),
                                             "secs": _link_secs(u["gid"])}]))
    if not entries:
        return verdicts
    batches = [entries[i:i + LOOK_BATCH] for i in range(0, len(entries), LOOK_BATCH)]
    left = batches
    for attempt in (1, 2):
        if not left:
            break
        if ctx.get("agents", 0) + len(left) > LOOK_MAX or _looks_today() + len(left) > LOOK_DAY:
            ctx["log"]("[fill] the look's budget is used up (this run / today) - the rest waits for the console's look")
            break
        jobs, tmps = _look_jobs(game, left)
        run = [j for j in jobs if j]
        try:
            from studio import headless as H
            par = LOOK_PAR if _ram_gb() >= 8 else 2
            _job(stage="look")
            res = H.run_many(run, parallel=par, log=ctx["log"]) if run else {}
            ctx["agents"] = ctx.get("agents", 0) + len(run)
            if run:
                _looks_today(len(run))
        except Exception as e:                            # noqa: BLE001 - the look fails: the console looks instead
            ctx["log"](f"[fill] the look could not run ({str(e)[:120]})")
            res = {}
        finally:
            for t in tmps:
                shutil.rmtree(t, ignore_errors=True)
        again = []
        for j, b in zip(jobs, left):
            if not j:
                continue                                  # (nothing in it had a picture: those wait for the console's look)
            got = _parse(res.get(j["name"]), j["ids"])    # (only the ids ASKED - a candidate left out of the prompt never gets one)
            for cid, v in got.items():
                v["_seen"], v["_cue"] = j["seen"].get(cid), asked_by.get(cid)
            verdicts.update(got)
            if not all(i in verdicts for i in j["ids"]):
                again.append(b)
        if attempt == 1 and again:
            ctx["log"]("[fill] a look answered no usable JSON - asked once more")
        left = again
    ctx["n_look"] = ctx.get("n_look", 0) + len(verdicts)
    return verdicts


def _link_secs(gid):
    """a pasted link clip's length in seconds (its meta's "seconds", else ffprobe) - 0 when unknown"""
    m = _gp_meta(gid)
    try:
        s = float(m.get("seconds") or 0)
        return s if s > 0 else float(G._dur(os.path.join(G.GP_D, str(gid), str(m.get("file") or "clip.mp4"))) or 0)
    except (TypeError, ValueError):
        return 0.0


def _link_why(gid, a, b, box):
    """a member's pasted link goes into the video WHOLE - nothing trims or crops it (place uses every moment of its tags.json): ->
    None when the look's clean run covers ALL of it with no box, else why not - "overlay" (a box: its facecam / logo would stay in
    the video) or "cut" (a part of it is not clean). 2026-11-17 review: a streamer's VOD with a facecam in a corner and a cut at 15 s
    was answered box + 3-11 s, and the whole 20-60 s clip - facecam, the seconds past the cut - was marked clean"""
    if box not in (None, "", []):
        return "overlay"
    secs = _link_secs(gid)
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return "cut"
    if secs <= 0 or a > LINK_TOL or b < secs - LINK_TOL:
        return "cut"
    return None


def _verdict_ok(v, it, cand):
    """the look's verdict -> (ok, why, from, to, box) after the house rules: the clean RUN_MIN-RUN_MAX s (a longer run is cut to
    RUN_MAX, never past the last second the look saw - v["_seen"]; under RUN_MIN = "cut"), a box keeping >= 75 % of the width, no
    violence in a shot that opens the video. A pasted link (cand src "link") is used WHOLE: clean only when its run covers all of it
    with no box (_link_why) - else "overlay" / "cut" and the member decides"""
    if not isinstance(v, dict):
        return False, "wrong_moment", None, None, None
    why = str(v.get("why") or ("ok" if v.get("ok") else "wrong_moment")).strip().lower()
    if not v.get("ok"):
        return False, why if why in WHY else "wrong_moment", None, None, None
    try:
        vio = int(v.get("violence") or 0)
    except (TypeError, ValueError):
        vio = 0
    if it.get("priority") == 1 and vio >= 1:
        return False, "violence", None, None, None
    try:
        a, b = float(v.get("from")), float(v.get("to"))
    except (TypeError, ValueError):
        return False, "cut", None, None, None
    box = v.get("box")
    box = None if box in ("", []) else box
    if (cand or {}).get("src") == "link":
        bad = _link_why(cand.get("gid"), a, b, box)
        if bad:
            return False, bad, None, None, None
        return True, "ok", 0.0, _link_secs(cand.get("gid")), None
    seen = v.get("_seen")
    if isinstance(seen, (int, float)) and not isinstance(seen, bool):
        b = min(b, float(seen) + 1)                       # (never seconds the look's pictures did not show)
    if b - a > RUN_MAX:
        b = a + RUN_MAX
    if b - a < RUN_MIN:
        return False, "cut", None, None, None
    if box is not None:
        try:
            GC.box_crop(box, 1920, 1080)
        except SystemExit:
            return False, "overlay", None, None, None
    return True, "ok", a, b, box


def _violence(gid, v):
    """the look's violence merged into the take's moments (tags.json: the higher of SigLIP's and the look's) - place's 7-second rule"""
    try:
        v = int(v or 0)
    except (TypeError, ValueError):
        v = 0
    if v <= 0:
        return
    p = os.path.join(G.GP_D, str(gid), "tags.json")
    tg = JIO.read_json(p, None)
    if not isinstance(tg, dict) or not tg.get("shots"):
        return
    for s in tg["shots"]:
        s["violence"] = max(int(s.get("violence") or 0), v)
    G._w(p, tg)


def _to_console(sid, game, cues):
    """the shots whose candidates nobody could look at here -> "look_console" (the GTA 6 VIDEO block's 0c: picks --look)"""
    def fn(F):
        for c in cues:
            sh = _shot(F, game, c)
            if sh.get("state") in ("found", "look"):
                sh["state"], sh["t"] = "look_console", round(time.time(), 3)
    update(sid, fn)


# ------------------------------------------------------------------------------------------------ the run
def _cands_line(cands):
    return ", ".join(f"{c['id'][:40]} ({c.get('channel') or '?'}, {c.get('score')})" for c in cands)


def _one(sid, game, it, ctx):
    """one shot: the clip memory, then (no strong memory match, YouTube free, budget left) cuefind -> its candidates (<= 4, best
    first) -> state found | none | later; a shot whose YouTube part could not run (blocked / budget / busy) stays queued"""
    cue = it["cue"]
    F = read(sid)
    g = _g(F, game)
    sh = dict(g["shots"].get(cue) or {})
    _job(cue=cue, what=str(it.get("what") or "")[:90], stage="memory")
    _set(sid, game, cue, state="searching")
    mem = mem_cands(sid, game, it, sh, g, ctx["srcs"])
    strong = any(c["score"] >= GC.MEM_STRONG for c in mem)
    yt, skipped = [], None
    if not strong:
        if "find" not in ctx["srcs"]:
            skipped = "consent"
        elif not ctx["yt_ok"]:
            skipped = "prelaunch_auto"
        elif ctx["budget"].stopped:
            skipped = ctx["budget"].stopped
        else:
            b = _busy()
            if b:
                skipped = "busy"
                ctx["busy"].append(cue)
                ctx["busy_what"] = b
            else:
                _job(stage="search")
                yt = yt_cands(sid, game, it, sh, g, ctx)
                if not yt and ctx["budget"].stopped:
                    skipped = ctx["budget"].stopped
    cands = (mem[:2] + yt[:2])[:4]
    now = round(time.time(), 3)
    pre = game == "gta6" and not ctx["after"]

    def fn(F2):
        s = _shot(F2, game, cue)
        if isinstance(sh.get("searched"), dict) and sh["searched"]:
            s["searched"] = sh["searched"]
        s["mem_t"] = now
        s["cands"] = cands
        s["tries"] = [x for x in (s.get("tries") or []) if isinstance(x, (int, float)) and now - x < 86400] + [now]
        s.pop("refill", None)
        if cands:
            s["state"] = "found"
        elif skipped == "consent":
            s["state"] = "off"                            # (other creators' clips are not allowed for this script: only the member's own)
            s.pop("asked", None)
        elif skipped:
            s["state"] = "queued"                         # (its YouTube part could not run now: the next run does it)
        else:
            s["state"] = "later" if pre else "none"
            s.pop("asked", None)
        s["t"] = now
    update(sid, fn)
    ctx["n_mem"] += bool(mem)
    ctx["n_found"] += bool(cands)
    ctx.setdefault("one", set()).add(cue)                 # (looked for in this run: the auto cap counts it once it reaches an end state)
    ctx["log"](f"[fill] {cue} - {str(it.get('what') or '')[:70]}: " + (
        f"{len(cands)} candidate(s): {_cands_line(cands)}" if cands else
        f"nothing yet ({skipped} - stays queued)" if skipped else ("nothing clean - later (GTA 6 is not out yet)" if pre else "nothing clean")))
    return cands, skipped


def _cleanup(say=_quiet):
    """the start of every run: window files no finds.json names (a run cut mid-download) in the cue folders a fill.json names, the
    fill's untaken windows after SPARE_DAYS, the fill's finds over FINDS_GB (oldest first), temp take folders - only files older than
    30 min, never a find made by hand (cuefind / findshots) -> how many files went"""
    from studio import scripter as SC
    now, gone = time.time(), 0
    dirs, mine, taken = set(), {}, set()
    for p in glob.glob(SC.D("scripts", "*", "fill.json")):
        F = JIO.read_json(p, {}) or {}
        for g in (F.get("games") or {}).values():
            for sh in (g.get("shots") or {}).values():
                d = (sh.get("searched") or {}).get("dir")
                if d:
                    dirs.add(os.path.normpath(os.path.join(GC.ROOT, d)))
                for c in sh.get("cands") or []:
                    if str(c.get("id") or "").startswith("y:"):
                        mine[c["id"][2:]] = d
                for pk in sh.get("picks") or []:
                    if str((pk or {}).get("cand") or "").startswith("y:"):
                        taken.add(pk["cand"][2:])
    fills = []
    for d in dirs:
        fj = JIO.read_json(os.path.join(d, "finds.json"), {}) or {}
        named = {os.path.basename(str(f.get("file") or "")) for f in fj.get("finds") or []}
        for f in glob.glob(os.path.join(d, "*.mp4")) + glob.glob(os.path.join(d, "*.part")):
            try:
                old = now - os.path.getmtime(f) > 1800
            except OSError:
                continue
            if old and os.path.basename(f) not in named:
                try:
                    os.remove(f)
                    gone += 1
                except OSError:
                    pass
        for f in fj.get("finds") or []:
            if f.get("id") in mine and f.get("id") not in taken:
                p = os.path.join(GC.ROOT, str(f.get("file") or ""))
                if os.path.isfile(p):
                    fills.append((float(f.get("found") or os.path.getmtime(p)), p, f))
    fills.sort()
    tot = sum(os.path.getsize(p) for _t, p, _f in fills if os.path.isfile(p))
    for t, p, f in fills:
        if now - t > SPARE_DAYS * 86400 or tot > FINDS_GB * 1e9:
            try:
                sz = os.path.getsize(p)
                os.remove(p)
                tot -= sz
                gone += 1
            except OSError:
                pass
    for d in glob.glob(os.path.join(tempfile.gettempdir(), "rona_take_*")) + glob.glob(os.path.join(tempfile.gettempdir(), "rona_live_take_*")) + \
            glob.glob(os.path.join(tempfile.gettempdir(), "rona_gfill_look_*")):
        try:
            if now - os.path.getmtime(d) > 1800:
                shutil.rmtree(d, ignore_errors=True)
                gone += 1
        except OSError:
            pass
    if gone:
        say(f"[fill] cleaned {gone} leftover file(s)")
    return gone


def _ctx(sid, game, how, n, windows, fresh, say):
    """a run's context: "after" = the release clock (after_unlock), "open" = the tools' gates (gtacue.gates_open: an automatic run's
    YouTube part, the normal budget - 2026-11-17 14:45 UTC, before the game is out)"""
    srcs, why = allowed(sid, game)
    after, opened = after_unlock(), GC.gates_open()
    six = game == "gta6"
    return {"sid": sid, "game": game, "how": how, "after": after, "open": opened, "srcs": srcs, "why": why, "n": n, "windows": windows,
            "fresh": fresh, "budget": _Budget(how), "yt_ok": not (how == "auto" and six and not opened), "busy": [], "busy_what": "",
            "log": say, "n_mem": 0, "n_found": 0, "n_look": 0, "n_take": 0, "t0": time.time()}


def _end_states(sid, game, its, hv=None):
    """every gameplay shot of the list is in an end state (pick / own / link / none / later / skip / look_console) -> True"""
    hv = have(sid, game) if hv is None else hv
    g = _g(read(sid), game)
    for c in its:
        h = hv.get(c) or {}
        if h.get("own") or h.get("link") or h.get("pick"):
            continue
        if (g["shots"].get(c) or {}).get("state") not in END:
            return False
    return True


def counts(sid, game, its=None, hv=None):
    """-> (shots with gameplay now, gameplay shots, open shots)"""
    if its is None:
        its, _r = items(sid, game)
    hv = have(sid, game) if hv is None else hv
    g = _g(read(sid), game)
    done = sum(1 for c in its if (hv.get(c) or {}).get("own") or (hv.get(c) or {}).get("link") or (hv.get(c) or {}).get("pick"))
    open_ = sum(1 for c in its if not ((hv.get(c) or {}).get("own") or (hv.get(c) or {}).get("link") or (hv.get(c) or {}).get("pick"))
                and (g["shots"].get(c) or {}).get("state") not in END)
    return done, len(its), open_


def run_one(sid, game="gta6", only=None, all_=False, n=None, windows=None, look=True, fresh=False, how="console", say=print, lk=None):
    """the fill of ONE script's list (the lock is the caller's) -> its summary"""
    try:
        its, res = items(sid, game)
    except SystemExit as e:
        say(f"[fill] {sid}: no shot list - python -m studio.gta6 cues {sid} ({str(e)[:120]})")
        return {"sid": sid, "game": game, "end": "no_list"}
    ctx = _ctx(sid, game, how, n, windows, fresh, say)
    title = str((JIO.read_json(os.path.join(os.path.dirname(fill_p(sid)), "meta.json"), {}) or {}).get("title") or sid)[:120]
    try:
        retire(sid, game, say)                            # (the member's own recording came in after a pick: their own first)
    except (Exception, SystemExit) as e:                  # noqa: BLE001
        say(f"[fill] (retire: {str(e)[:100]})")
    if look:                                              # the member's pasted links of this list waiting for Claude's look - one the
        try:                                              # look already found not clean waits for the member (never asked again)
            ll = {c: ((s or {}).get("link_look") or {}).get("gid") for c, s in _g(read(sid), game)["shots"].items()}
            ctx["links"] = [u for u in G.unlooked(sid) if u.get("script") == sid and u.get("game") == game and u.get("cue") in its
                            and ll.get(u.get("cue")) != u.get("gid")]
        except Exception:                                 # noqa: BLE001
            ctx["links"] = []
    hv = have(sid, game)
    F = read(sid)
    rf = refill_due(F, game)
    if rf is not None:                                    # the launch re-fill: "later" / "none" shots again, fresh searches

        def mark(F2):
            g = _g(F2, game)
            g["refill"]["done"] = sorted(set(g["refill"].get("done") or []) | {h for h in REFILL_H if h <= rf})
            k = 0
            for c in sorted(its, key=lambda c: (its[c]["priority"], _num(c))):
                sh = g["shots"].get(c) or {}
                if sh.get("state") in ("none", "later") and (rf > 2 or its[c]["priority"] <= 2) and k < REFILL_MAX:
                    sh.update(state="queued", refill=rf)
                    g["shots"][c] = sh
                    k += 1
        update(sid, mark)
        say(f"[fill] {sid}: the launch re-fill (+{rf} h after the unlock) - fresh searches for the shots with nothing clean yet")
        F = read(sid)
    todo, capped, later = plan(sid, game, F, its, hv, how, only, all_, refill=rf)
    if later or capped:

        def fn(F2):
            for c in later:
                s = _shot(F2, game, c)
                if s.get("state") not in ("pick", "skip"):
                    s.update(state="later", why="suggest", t=round(time.time(), 3))
            for c in capped:
                s = _shot(F2, game, c)
                if s.get("state") in (None, "queued", "searching"):
                    s.update(state="todo", t=round(time.time(), 3))
        update(sid, fn)
    done0, total, _o = counts(sid, game, its, hv)
    _job(force=True, status="running", sid=sid, title=title, game=game, how=how, stage="memory", done=done0, total=total, cue=None,
         what="", code=None, next_at=None, cancel=None, pid=os.getpid(), started=ctx["t0"], req=0, dl=0, mb=0)
    if game == "gta6" and not ctx["after"] and how != "auto" and todo:
        say("[fill] " + GC.prelaunch_note())
    if ctx["why"] == "consent":
        say(f"[fill] {sid}: other creators' clips are not allowed for this script (the member's switch is off or not chosen) - only "
            f"the member's own stream clips are used")
    say(f"[fill] {sid} ({GAME_LABEL.get(game, game)}): {len(todo)} shot(s) to fill now" + (f", {len(capped)} past the cap (todo)" if capped else "")
        + (f", {len(later)} left to the official pack until the game is out" if later else ""))
    batch, end = [], None
    shots0 = _g(read(sid), game)["shots"]
    asked0 = {c for c in todo if (shots0.get(c) or {}).get("asked")}   # (the member's clicks: never on the auto cap)
    if look and ctx.get("look_ok") is None and (ctx.get("links") or any((shots0.get(c) or {}).get("state") == "look_console" for c in its)):
        ctx["look_ok"] = _headless_available()           # (asked ONCE a run)
    if look and ctx.get("look_ok"):                       # (headless Claude is here now: the shots that waited for the console's look)
        todo = todo + [c for c in sorted(its, key=lambda c: (its[c]["priority"], _num(c)))
                       if c not in todo and (shots0.get(c) or {}).get("state") == "look_console" and (shots0.get(c) or {}).get("cands")
                       and not any((hv.get(c) or {}).get(k) for k in ("own", "link", "pick", "wait"))]
    for k, c in enumerate(todo):
        if _cancelled():
            end = "cancel"
            break
        if lk:
            lk.touch()
        s0 = shots0.get(c) or {}
        if s0.get("state") in ("found", "look", "look_console") and s0.get("cands"):
            batch.append(c)                               # (resume: its candidates are found already - straight to the look)
        else:
            cands, _sk = _one(sid, game, its[c], ctx)
            if cands:
                batch.append(c)
        if len(batch) >= LOOK_BATCH * LOOK_PAR:           # (LOOK_BATCH shots an agent, LOOK_PAR agents at once)
            _look_and_take(sid, game, batch, its, ctx, look)
            batch = []
        d_, _t, _o2 = counts(sid, game, its)
        _job(done=d_, total=total, req=ctx["budget"].req, dl=ctx["budget"].dl)
    if (batch or ctx.get("links")) and end is None:
        _look_and_take(sid, game, batch, its, ctx, look)
    # the busy yield (another video's footage step / another download): their YouTube part waits up to BUSY_WAIT, then goes on
    if ctx["busy"] and end is None:
        t0 = time.time()
        _job(force=True, status="paused", code="busy", what=ctx["busy_what"][:90])
        say(f"[fill] waiting - {ctx['busy_what']} downloads right now (the fill goes on when it is done, {BUSY_WAIT // 60} min at most)")
        while _busy() and time.time() - t0 < BUSY_WAIT and not _cancelled():
            if lk:
                lk.touch()
            time.sleep(min(BUSY_POLL, max(0.05, BUSY_WAIT - (time.time() - t0))))
        _job(force=True, status="running", code=None)
        rest, ctx["busy"] = list(ctx["busy"]), []
        batch = []
        for c in rest:
            if _cancelled():
                end = "cancel"
                break
            cands, _sk = _one(sid, game, its[c], ctx)
            if cands:
                batch.append(c)
        if batch and end is None:
            _look_and_take(sid, game, batch, its, ctx, look)
    st = ctx["budget"].stopped
    d_, total, open_ = counts(sid, game, its)
    if end == "cancel":
        status, code = "stopped", "cancel"
    elif st == "blocked":
        status, code = "paused", "blocked"
    elif st in ("budget", "disk"):
        status, code = "paused", st
    elif capped and how == "auto":
        status, code = "done", "cap"
    else:
        status, code = "done", None
    if how == "auto" and todo:
        # the day's auto cap counts ONLY the shots this run looked for that reached an end state - never one that stayed queued (the
        # hour cap, REQ_RUN, a block, the disk, the busy yield) and never the member's own click (2026-11-17 review: every PLANNED
        # shot counted - a 31-shot script stopped by the home hour cap after ~15 shots had "n" 31, the next view's 9 skipped shots
        # made it 40, and the script never filled by itself again that day, nor its +2 / 6 / 12 h re-fills)
        sh_end = _g(read(sid), game)["shots"]
        n_auto = sum(1 for c in ctx.get("one") or () if c not in asked0 and (sh_end.get(c) or {}).get("state") in END)

        def fn2(F2):
            g = _g(F2, game)
            day = _today()
            a = g.get("auto") or {}
            g["auto"] = {"day": day, "n": (int(a.get("n") or 0) if a.get("day") == day else 0) + n_auto}
        if n_auto:
            update(sid, fn2)
            _budget_shots(n_auto)
    _job(force=True, status=status, code=code, done=d_, total=total, cue=None, stage=None,
         next_at=_blocked_until() if code == "blocked" else None, req=ctx["budget"].req, dl=ctx["budget"].dl)

    def runs(F2):
        F2["runs"] = (F2.get("runs") or [])[-19:] + [{"t0": round(ctx["t0"], 1), "t1": round(time.time(), 1), "how": how, "pid": os.getpid(),
                                                      "req": ctx["budget"].req, "dl": ctx["budget"].dl, "end": code or status, "game": game}]
    update(sid, runs)
    say(f"[fill] {sid}: {d_} of {total} shots have gameplay" + (f", {open_} open" if open_ else "") + (
        f" - stopped: {code}" if code else "") + f" (YouTube: {ctx['budget'].req} requests, {ctx['budget'].dl} windows)")
    return {"sid": sid, "game": game, "done": d_, "total": total, "open": open_, "end": code or status, "req": ctx["budget"].req,
            "dl": ctx["budget"].dl, "todo": len(todo), "capped": len(capped)}


def _look_and_take(sid, game, cues, its, ctx, look=True):
    """the look for a batch of shots with candidates (+ the member's pasted links waiting for it), then their best clean candidate
    taken; no look here -> look_console"""
    v = _look(sid, game, cues, its, ctx) if look else None
    if v is None:
        _to_console(sid, game, cues)
        return
    _job(stage="take")
    _apply_look(sid, game, cues, its, v, ctx)


def _moment_t(cd):
    return cd.get("named") if cd.get("src") == "find" else cd.get("t0")


def _clash(sid, game, cue, cd, taken=()):
    """the candidate's moment is used by ANOTHER shot of this script right now - the used map read AGAIN right before the take: two
    shots of one batch may want the same moment (2026-11-17 review: candidates are de-duplicated only when they are gathered, so the
    lighthouse pair of section 5 in ONE run took the same seconds twice) - or by a pick this very shot just took -> True"""
    k = str(cd.get("ukey") or "")
    if not k:
        return False
    t = _moment_t(cd)
    near = 30.0 if k.startswith("live:") else 20.0
    if _used_by(_g(read(sid), game), cue, k, t, near=near):
        return True
    for x in taken:
        kx = str(x.get("ukey") or "")
        tx = _moment_t(x)
        if kx == k or (kx.split(":", 2)[:2] == k.split(":", 2)[:2] and t is not None and tx is not None
                       and abs(float(tx) - float(t)) < near):
            return True
    return False


def _take_fault(e):
    """a take that failed -> the candidate's OWN fault - "overlay" (its box keeps under 75 % of the width of the real clip / is no
    box), "other_game" / "not_real" (the game's rules refuse it now), "gone" (its clip is gone) - or None: not the candidate's (the
    switch turned off meanwhile, a full disk, an ffmpeg error ...): it is kept for the next run, never passed on (2026-11-17 review:
    every take error was recorded as the look's "cut" and that clean candidate was out of the shot for good)"""
    m = str(e.code if isinstance(e, SystemExit) and e.code is not None else e)
    if re.search(r"ASK the member first|--member-said-yes|could not be read", m):
        return None
    if re.search(r"75 %|--box", m):
        return "overlay"
    if re.search(r"no longer in the clip memory|its clip is gone|^no find |^no clip \S+ in the clip memory", m):
        return "gone"
    if "never taken as" in m:
        return "other_game"
    if re.search(r"\bis refused - ", m):
        return "not_real"
    return None


def _apply_look(sid, game, cues, its, verdicts, ctx):
    """the look's verdicts -> per shot its best clean candidate taken (the look's seconds and box; the fill meta in the same write;
    always tagged; the look's violence merged), the passed ones rejected with their reason - a shot on 3+ lines gets 2 picks (the
    second from another source when there is one); never a moment another shot of the script took meanwhile (_clash); nothing clean
    = none (before the unlock a GTA 6 shot: later); a candidate the look never answered for waits for the console. A REJECTION only
    ever comes from the look (or the candidate's own fault at its take: its box, its clip gone): a take that fails for any other
    reason - the switch turned off meanwhile, a full disk, ffmpeg - keeps the candidate and its look (state "found": the next run takes
    it). The member's pasted links looked at: clean as a WHOLE = gameplay ok, else the reason on the row (never removed)"""
    pre = game == "gta6" and not ctx["after"]
    for u in [u for u in ctx.get("links") or [] if ("l:" + u["gid"]) in verdicts]:
        v = verdicts["l:" + u["gid"]]
        okv, why, a, b, box = _verdict_ok(v, its.get(u.get("cue")) or {}, {"src": "link", "gid": u["gid"]})
        if okv:
            try:
                G.gameplay_ok(u["gid"], say=_quiet, extra={"look": {"ok": True, "by": "headless", "from": a, "to": b, "box": None, "whole": True,
                                                                     "violence": v.get("violence"), "t": round(time.time(), 1)}})
                _violence(u["gid"], v.get("violence"))
                ctx["log"](f"[fill] {u.get('cue')}: the member's pasted link {u['gid']} looked at - clean (all of it)")
            except (Exception, SystemExit) as e:          # noqa: BLE001
                ctx["log"](f"[fill] {u['gid']}: {str(e)[:100]}")
        else:
            _set(sid, game, u["cue"], link_look={"gid": u["gid"], "ok": False, "why": why, "t": round(time.time(), 1)})
            ctx["log"](f"[fill] {u.get('cue')}: the member's pasted link {u['gid']} is not clean ({why}) - it stays; the member decides")
        ctx["links"] = [x for x in ctx["links"] if x is not u]
    if _cancelled():                                      # (the member stopped it / turned the switch off: no take now - the shots keep
        return                                            #  their candidates for the next run)
    srcs_now = allowed(sid, game)[0]                      # (asked again right before the takes: the switch may be off since the look)
    may = lambda cd: cd.get("own") or cd.get("src") in srcs_now
    kept = set()
    for c in cues:
        it = its[c]
        g = _g(read(sid), game)
        sh = g["shots"].get(c) or {}
        cands = [dict(x) for x in sh.get("cands") or []]
        if not cands:
            continue
        good, passed, unasked = [], [], []
        for cd in cands:
            v = verdicts.get(cd["id"])
            if v is not None and v.get("_cue") not in (None, c):
                v = None                                  # (that verdict was for another shot's WHAT / WHERE: never this shot's)
            if v is None:
                unasked.append(cd)
                continue
            okv, why, a, b, box = _verdict_ok(v, it, cd)
            cd["look"] = {"ok": okv, "why": why, "from": a, "to": b, "box": box, "violence": v.get("violence"), "fit": v.get("fit"),
                          "by": "headless", "seen": v.get("_seen"), "t": v.get("_t") or round(time.time(), 1)}
            (good if okv else passed).append(cd)
        want = 2 if len(it.get("lines") or []) >= 3 else 1
        taken, srcs, held, gone, clash = [], set(), [], [], []
        for cd in _rank(good, g, sid):
            if len(taken) >= want:
                break
            if taken and cd.get("src") in srcs and any(x.get("src") not in srcs for x in good if x not in taken and x is not cd):
                continue                                  # (the 2nd pick from another source when there is one)
            if not may(cd):                               # (other creators' clips are not allowed any more: kept, never taken now)
                held.append(cd)
                continue
            if _clash(sid, game, c, cd, taken):           # (another shot of this script took that moment meanwhile)
                clash.append(cd)
                continue
            lk = cd["look"]
            try:
                gid = take_cand(sid, game, c, cd, lk["from"], lk["to"], box=lk.get("box"), look=lk, say=_quiet)
            except (Exception, SystemExit) as e:          # noqa: BLE001 - a take that fails: the next candidate
                fault = _take_fault(e)
                ctx["log"](f"[fill] {c}: {cd['id']} could not be taken ({str(e)[:100]})" + (
                    f" - passed ({fault})" if fault and fault != "gone" else " - its clip is gone" if fault else " - kept for the next run"))
                if fault == "gone":
                    gone.append(cd)
                elif fault:
                    passed.append(dict(cd, look=dict(cd["look"], ok=False, why=fault)))
                else:
                    n_f = int(cd.get("fails") or 0) + 1
                    (gone if n_f >= TAKE_TRIES else held).append(dict(cd, fails=n_f))
                continue
            _violence(gid, lk.get("violence"))
            _picked(sid, game, c, cd, gid)
            taken.append(cd)
            srcs.add(cd.get("src"))
            ctx["n_take"] = ctx.get("n_take", 0) + 1
        out_ids = {x["id"] for x in taken + held + gone + clash} | {x["id"] for x in passed}
        rest = [x for x in good if x["id"] not in out_ids]
        if held and not taken:
            kept.add(c)

        def fn(F, c=c, taken=taken, passed=passed, unasked=unasked, rest=rest, held=held):
            s = _shot(F, game, c)
            s["rejected"] = (s.get("rejected") or [])[-30:] + [{"id": x["id"], "by": "look", "why": x["look"]["why"],
                                                                 **({"vid": x["vid"]} if x.get("vid") else {})} for x in passed]
            s["passed"] = {"n": len(passed), "why": sorted({x["look"]["why"] for x in passed})}
            if taken:
                s["state"] = "pick"
                s["spare"] = rest[:1]                     # (the second clean one: Find another takes it at once - after launch)
                s["cands"] = []
            elif held:
                s["state"], s["cands"] = "found", held + rest + unasked   # (kept with their look: the next run takes them)
            elif unasked:
                s["state"], s["cands"] = "look_console", unasked
            else:
                s["state"], s["cands"] = ("later" if pre else "none"), []
            s["t"] = round(time.time(), 3)
        update(sid, fn)
        ctx["log"](f"[fill] {c}: " + (f"{len(taken)} pick(s) - " + ", ".join(f"{x['id'][:40]} ({x.get('channel')})" for x in taken) if taken else
                                      "its clean candidate(s) are kept for the next run" if held else
                                      "the console looks at its candidates" if unasked else
                                      f"nothing clean ({', '.join(sorted({x['look']['why'] for x in passed} | ({'used'} if clash else set()))) or '-'})"))
    rest_ = [c for c in cues if c not in kept and (_g(read(sid), game)["shots"].get(c) or {}).get("state") in ("found", "look")]
    if rest_:
        _to_console(sid, game, rest_)


def retire(sid, game="gta6", say=_quiet):
    """the member's own recording of a shot arrived AFTER Claude's pick: the pick is retired (creator "retired": t on its meta -
    cue_recordings, shot_list, the capture list and the fill skip it; place's own-first rule puts their recording on those lines at
    the next place). NEVER drop_creator_shots for it: that writes creator_optout.json, and a render made while the clip was allowed
    would then be refused as stale -> the gids retired"""
    out = []
    for c, h in have(sid, game).items():
        if not h.get("own"):
            continue
        mine = []
        for gid in h.get("pick", []) + h.get("wait", []):
            mp = os.path.join(G.GP_D, gid, "meta.json")
            m = JIO.read_json(mp, {}) or {}
            cr = m.get("creator") or {}
            if not cr.get("fill") or cr.get("retired"):
                continue
            with G._LOCK:
                m["creator"] = dict(cr, retired=round(time.time(), 1))
                G._w(mp, m)
            mine.append(gid)
        if mine:
            out += mine
            _set(sid, game, c, state="own")
    if out:
        say(f"[fill] {sid}: {len(out)} pick(s) retired - the member's own recording of their shot came in (place puts it on those lines)")
    return out


def fill(target, game=None, only=None, all_=False, n=None, windows=None, look=True, fresh=False, how="console", say=print):
    """the module docstring - the fill of a script (and then of every script with queued shots) in THIS process -> [summaries].
    Another fill holding the PC's lock: the shots are queued for it and this one ends"""
    sid = target_sid(target)
    game = G.gp_game(game) or "gta6"
    lk = _Lock()
    if not lk.acquire():
        try:
            request(sid, only, all_, game, how)
        except (Exception, SystemExit):                   # noqa: BLE001
            pass
        say(f"[fill] another fill runs on this PC (pid {lk.holder()}) - your shots are next")
        return [{"sid": sid, "game": game, "end": "queued"}]
    out = []
    try:
        with lk.beating():                                # (the lock touched every LOCK_BEAT s, whatever one step takes)
            try:
                from studio import procprio
                procprio.set_low([os.getpid()], True)     # (below normal: every child inherits it - a render beside it keeps its speed)
            except Exception:                             # noqa: BLE001
                pass
            if _ram_gb() < LOW_RAM_GB:                    # (no SigLIP model: the takes are still tagged with their cut segments)
                os.environ["RONA_NO_GATE"] = "1"
            try:
                _cleanup(say)
            except Exception as e:                        # noqa: BLE001
                say(f"[fill] (cleanup: {str(e)[:100]})")
            done = set()
            cur = (sid, game)
            while cur and len(done) < 20:
                done.add(cur)
                out.append(run_one(cur[0], cur[1], only if cur == (sid, game) else None, all_ if cur == (sid, game) else False, n, windows,
                                   look, fresh, how, say, lk))
                if out[-1].get("end") in ("blocked", "cancel", "budget", "disk"):
                    break
                cur = next_target(done)
    finally:
        lk.release()
    return out


# ------------------------------------------------------------------------------------------------ the page's "ai" block
_VIEW = {"k": None, "v": None}
_VIEW_LOCK = threading.Lock()                             # (2026-11-22: _VIEW / _DUE read and set together - the page server is threaded)


def _headless_ok():
    """the page's view: headless Claude's last answer only (ask=False - never a call from a page view)"""
    try:
        from studio import headless
        return bool(headless.available(ask=False))
    except Exception:                                     # noqa: BLE001
        return False


def view(game=None):
    """(V5.1) GET /api/gta6 "ai": the switch, the job, the page's script's fill counts -> {"consent": {"on", "t", "legacy"},
    "headless", "out" (GTA 6 can be played: the release clock), "launch", "job" | None, "script", "title", "game", "done", "total", "open",
    "todo" (past the day's cap), "cap", "left" (nothing clean yet), "later", "console" (waiting for the console's look), "searching",
    "allowed"} - never raises (cached on the page's list, fill.json and the switch - cheap: the page polls every 4-60 s; one
    studio.gta6 poll_scope, 2026-11-22)"""
    with G.poll_scope():
        return _view(game)


def _view(game=None):
    try:
        g = G.gp_game(game) or "gta6"
    except SystemExit:
        g = "gta6"
    M = GC.member_consent()
    out = {"consent": {"on": M["on"], "t": M["t"], "legacy": False}, "headless": _headless_ok(), "out": after_unlock(),
           "launch": GC.launch_day().isoformat(), "job": None, "script": None}
    try:
        j = job()
        if j.get("status"):
            out["job"] = {k: j.get(k) for k in ("status", "stage", "done", "total", "cue", "what", "code", "next_at", "t", "sid", "game")}
        cv = G.capture_view(None if g == "gta6" else g)
        if not cv or not cv.get("script"):
            return out
        sid, gm = cv["script"], cv.get("game") or g
        try:
            fm = os.path.getmtime(fill_p(sid))
        except OSError:
            fm = 0
        try:
            sw = os.path.getmtime(GC.consent_p())
        except OSError:
            sw = 0
        # (the counts come from the page's own capture list - cached on its key - and fill.json: never a capture() of the script per
        #  poll; the job's "t" changes every 2 s while a fill runs and is NOT part of the key)
        k = (sid, gm, fm, sw, json.dumps([(r.get("cue"), bool(r.get("recorded"))) for r in cv.get("cues") or []]))
        with _VIEW_LOCK:
            hit = _VIEW["v"] if _VIEW["k"] == k else None
        if hit is None:
            rec = {r["cue"]: bool(r.get("recorded")) for r in cv.get("cues") or [] if r.get("cue")}
            sh = _g(read(sid), gm)["shots"]
            st = lambda c: (sh.get(c) or {}).get("state")
            n = lambda s_: sum(1 for c in rec if not rec[c] and st(c) == s_)
            sm = GC.script_mode(sid)
            hit = {"script": sid, "title": cv.get("title"), "game": gm, "done": sum(rec.values()), "total": len(rec),
                   "open": sum(1 for c in rec if not rec[c] and st(c) not in END), "todo": n("todo"),
                   "cap": AUTO_SHOTS if gm == "gta6" else AUTO_REHEARSAL, "left": n("none"), "later": n("later"),
                   "console": n("look_console"), "searching": n("searching") + n("queued"),
                   "allowed": sm in ("member", "script"), "legacy": M["on"] is None and sm == "script"}
            with _VIEW_LOCK:
                _VIEW.update(k=k, v=hit)
        v = dict(hit)
        out["consent"]["legacy"] = v.pop("legacy")
        out.update(v)
    except (Exception, SystemExit) as e:                  # noqa: BLE001 - the page never breaks on it
        out["error"] = str(e)[:120]
    return out


# ------------------------------------------------------------------------------------------------ the page's background start
_DUE = {"t": 0.0, "k": None, "v": None}
DUE_TTL = 30.0


def _auto_left(F, game):
    """this script's shots it may still fill BY ITSELF today (AUTO_SHOTS; the GTA 5 rehearsal AUTO_REHEARSAL)"""
    a = _g(F, game).get("auto") or {}
    used = int(a.get("n") or 0) if a.get("day") == _today() else 0
    return (AUTO_SHOTS if game == "gta6" else AUTO_REHEARSAL) - used


def _day_left():
    """the PC's own day budget is not used up (DAY_SHOTS shots, DAY_REQ requests by itself)"""
    try:
        if _budget_shots() >= DAY_SHOTS:
            return False
        B = JIO.read_json(budget_p(), {}) or {}
        now = time.time()
        auto = sum(int(x.get("n") or 0) for x in (B.get("req") or []) if isinstance(x, dict) and x.get("how") == "auto"
                   and now - float(x.get("t") or 0) < 86400)
        return auto + 11 <= DAY_REQ
    except Exception:                                     # noqa: BLE001
        return True


def _work_now(sid, game, cv=None):
    """this script's list has shots the fill would do BY ITSELF now (plan with how auto, a launch re-fill due) -> True. cv = the
    page's capture list of that script (cached): its rows stand in for the shot list - no capture() of the script per page view"""
    if cv and cv.get("script") == sid and (cv.get("game") or "gta6") == game:
        its = {r["cue"]: {"cue": r["cue"], "priority": r.get("priority") or 3, "what": r.get("what"), "lines": [{}] * int(r.get("lines") or 1)}
               for r in cv.get("cues") or [] if r.get("cue")}
    else:
        try:
            its, _r = items(sid, game)
        except (Exception, SystemExit):                   # noqa: BLE001 - no shot list
            return False
    F = read(sid)
    if _auto_left(F, game) <= 0:
        return False
    rf = refill_due(F, game)
    todo, _c, _l = plan(sid, game, F, its, have(sid, game), "auto", refill=rf)
    return bool(todo)


def due(game=None):
    """(V5.1, the page's view: by itself at most every 10 min - app/gta6_api) a fill to start now -> (sid, game) or None. Only with
    the member's switch on, no fill running, YouTube not blocking this PC, the free-disk floor and the PC's day budget left, and a
    target with work NOW: the script the page shows (its Game picker) or one of the 5 newest scripts with queued shots. Before the
    tools' gates open (gtacue.gates_open: 2026-11-17 14:45 UTC - the owner opened them before the game is out, to catch bugs) a GTA 6
    list never starts by itself (a click, the console or the pipeline do) - the GTA 5 rehearsal does (AUTO_REHEARSAL a day). Reads
    files only; cached DUE_TTL s (the page polls every 4-60 s; one studio.gta6 poll_scope, 2026-11-22)"""
    with G.poll_scope():
        return _due(game)


def _due(game=None):
    g0 = G.gp_game(game) or "gta6"
    now = time.time()
    with _VIEW_LOCK:
        if _DUE["k"] == g0 and now - _DUE["t"] < DUE_TTL:
            return _DUE["v"]
    v = None
    try:
        j = job()
        if GC.member_on() and running() is None and j.get("status") not in ("starting", "running") and not G._yt_blocked() \
                and not (j.get("code") == "blocked" and float(j.get("next_at") or 0) > now) and _free_gb() >= FREE_GB and _day_left():
            # (a fill that stopped at a YouTube block waits for its next_at - a bot check met through a download proxy lane leaves no
            #  PC-wide note in blocked.json, and the next view would otherwise send the next shot's reads into it again)
            cands, cv = [], None
            try:
                cv = G.capture_view(None if g0 == "gta6" else g0)
                if cv and cv.get("script"):
                    cands.append((cv["script"], cv.get("game") or g0))
            except Exception:                             # noqa: BLE001
                cv = None
            from studio import scripter as SC
            qd = []
            for p in glob.glob(SC.D("scripts", "*", "fill.json")):
                sid = os.path.basename(os.path.dirname(p))
                F = _norm(JIO.read_json(p, {}) or {}, sid)
                for gm, gg in F["games"].items():
                    ts = [float(sh.get("t") or 0) for sh in (gg.get("shots") or {}).values() if sh.get("state") == "queued"]
                    if ts:
                        qd.append((max(ts), sid, gm))
            cands += [(s, gm) for _t, s, gm in sorted(qd, reverse=True)[:5]]
            for sid, gm in dict.fromkeys(cands):
                if gm == "gta6" and not GC.gates_open():
                    continue                              # (never by itself before the tools' gates open - the release clock is no gate)
                if GC.script_mode(sid) not in ("member", "script"):
                    continue
                if _work_now(sid, gm, cv):
                    v = (sid, gm)
                    break
    except Exception:                                     # noqa: BLE001 - the page never breaks on it
        v = None
    with _VIEW_LOCK:
        _DUE.update(t=now, k=g0, v=v)
    return v


# ------------------------------------------------------------------------------------------------ the detached run + the waiter
def _spawn(args, log, env=None, cwd=None):
    from studio import detach
    return detach.spawn(args, log, env=env, cwd=cwd)


def _launch(sid, how, game):
    """(Windows) the fill started through a short-lived launcher that exits at once - python -m studio.gta6 fill <sid> --how <how>
    --spawn-only (app.open's spawn_detached pattern): the fill is then NO child of the calling process. 2026-11-17 review: the page
    pipeline's waiter (fill --wait) spawned the fill as its own child - CREATE_NEW_PROCESS_GROUP / BREAKAWAY never change the parent
    pid - and the page job's cancel (app/jobs.py kill_tree: taskkill /F /T on the waiter) killed the fill mid-take -> {"pid"} |
    {"queued": True}, or None (the launcher failed: the caller starts it itself, as before)"""
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    env.pop("RONA_DETACHED", None)                         # (the launcher ends as a plain run: its one line, then its own end)
    try:
        r = subprocess.run([sys.executable, "-m", "studio.gta6", "fill", sid, "--how", how, "--spawn-only"] +
                           (["--game", game] if game != "gta6" else []), cwd=G.ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120, stdin=subprocess.DEVNULL,
                           creationflags=0x08000000 if os.name == "nt" else 0)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    m = re.search(r"^SPAWNED (\d+)\s*$", r.stdout or "", re.M)
    if m:
        return {"pid": int(m.group(1))}
    if re.search(r"^QUEUED\s*$", r.stdout or "", re.M):
        return {"queued": True}
    return None


def kick(sid=None, how="page", game=None, free=False):
    """start the fill as ONE detached process (no window, its own process group, out of the console's job) - or, another fill
    running, queue the shots for it -> {"pid"} | {"queued": True}. free (the waiter: fill --wait, a process its caller may stop as a
    tree): on Windows through _launch - the fill is never the caller's own child"""
    from studio import detach
    game = G.gp_game(game) or "gta6"
    if sid and running():
        try:
            request(sid, None, False, game, how)
        except (Exception, SystemExit):                   # noqa: BLE001
            pass
        return {"queued": True}
    if not sid:
        nt = next_target()
        if not nt:
            return {}
        sid, game = nt
    if free and FREE_SPAWN:
        r = _launch(sid, how, game)
        if r is not None:
            return r
    args = [sys.executable, "-u", "-m", "studio.gta6", "fill", sid, "--how", how] + (["--game", game] if game != "gta6" else [])
    env = dict(detach.marked_env("studio.gta6"), PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    env.pop("RONA_NO_GATE", None)
    p = _spawn(args, log_p(sid), env=env, cwd=G.ROOT)
    _job(force=True, status="starting", sid=sid, game=game, how=how, pid=getattr(p, "pid", None), started=time.time(), cancel=None,
         code=None, done=0, total=0, cue=None, what="", next_at=None)
    return {"pid": getattr(p, "pid", None)}


def status_line(sid, game="gta6"):
    """`fill <slug> --status` (also every 60 s by --wait)"""
    j = job()
    try:
        its, _r = items(sid, game)
        d_, tot, open_ = counts(sid, game, its)
    except SystemExit:
        d_, tot, open_ = 0, 0, 0
    lab = GAME_LABEL.get(game, game)
    mine = j.get("sid") == sid
    st = (j.get("status") or "idle").upper() if mine else ("QUEUED" if open_ else "IDLE")
    age = f" - started {max(0, int((time.time() - float(j.get('started') or time.time())) / 60))} min ago (pid {j.get('pid')})" if mine and j.get("started") else ""
    now = f" - {j.get('cue')} \"{str(j.get('what') or '')[:50]}\"" if mine and j.get("cue") else ""
    yt = f" - YouTube {j.get('req') or 0} requests, {j.get('dl') or 0} windows" if mine else ""
    code = f" ({j.get('code')})" if mine and j.get("code") else ""
    return f"FILL {sid} ({lab}): {st}{code} {d_}/{tot}" + (f", {open_} open" if open_ else "") + now + yt + age


def wait(sid, minutes=WAIT_DEF, game="gta6", how="pipeline", say=print):
    """`fill <slug> --wait N`: never fills in this process - makes sure a detached fill runs for the script (kick: or its shots
    queued for the one running; on Windows through the short-lived launcher, so a cancel of THIS process - the page job's kill_tree,
    Claude's tool timeout - ends only the waiter, never a take), then reads fill.json + the job every 10 s (its status line every
    60 s) and returns after N minutes at most - at once when nothing more would come in while it waits: every gameplay shot is in an
    end state; this script's run paused / stopped / ended since the wait began; the fill it started is gone; the fill that runs waits
    for another video's footage (paused, busy); or no fill runs any more at all (its shots were queued for one that then paused /
    stopped / ended - 2026-11-17 review: that waiter sat out the whole N minutes). First of all the member's own recordings retire
    Claude's picks of their shots (retire - once every shot has gameplay, no fill run would ever come to do it) -> 0"""
    game = G.gp_game(game) or "gta6"
    try:
        its, _r = items(sid, game)
    except SystemExit as e:
        say(f"[fill] {sid}: no shot list ({str(e)[:100]})")
        return 0
    try:
        retire(sid, game, say)
    except (Exception, SystemExit) as e:                  # noqa: BLE001
        say(f"[fill] (retire: {str(e)[:100]})")
    if _end_states(sid, game, its):
        say("[fill] " + status_line(sid, game) + " - nothing to wait for")
        return 0
    srcs, why = allowed(sid, game)
    if why == "consent":
        say(f"[fill] {sid}: other creators' clips are not allowed (the member's switch) - nothing to wait for")
        return 0
    r = kick(sid, how, game, free=True)
    pid, t0, last = r.get("pid"), time.time(), 0.0
    say(f"[fill] {sid}: " + (f"a fill runs for it now (pid {pid})" if pid else "its shots are queued for the fill that runs now") +
        f" - waiting up to {minutes} min")
    while time.time() - t0 < float(minutes) * 60:
        time.sleep(min(WAIT_POLL, max(0.01, float(minutes) * 60 - (time.time() - t0))))
        if time.time() - last >= 60:
            last = time.time()
            say("[fill] " + status_line(sid, game))
        if _end_states(sid, game, its):
            break
        j = job()
        st = j.get("status")
        if j.get("sid") == sid and float(j.get("t") or 0) >= t0 - 1 and st in ("paused", "stopped", "done", "error"):
            break                                         # (this script's run paused / ended since the wait began)
        if pid and j.get("pid") == pid and st in ("stopped", "error"):
            break                                         # (the fill this waiter started is gone)
        if st == "paused" and j.get("code") == "busy":
            break                                         # (the fill waits for another video's footage: nothing comes in meanwhile)
        if st not in ("starting", "running") and running() is None:
            break                                         # (no fill runs any more: nothing comes in for the shots queued)
    say("[fill] " + status_line(sid, game))
    return 0


# ------------------------------------------------------------------------------------------------ the console's review list + look
def _cand_line(c):
    src = {"find": "YouTube", "memory": "Twitch live", "link": "the member's link"}.get(c.get("src"), c.get("src") or "?")
    return (f"{c['id']}: \"{str(c.get('title') or '')[:70]}\" ({c.get('channel') or '?'}, {src}" +
            (f", uploaded {c['uploaded']}" if c.get("uploaded") else "") + (f", {str(c.get('wall'))[:16]}" if c.get("wall") else "") +
            (f"; {c['note']}" if c.get("note") else "") + (f"; filed for this shot" if c.get("filed") else "") + f", match {c.get('score')})")


def picks_lines(sid, game="gta6", look=False):
    """`picks <sid | slug> [--look]`: the review list in text - per shot its state, its pick (credit) or its candidates; --look:
    every candidate waiting for the console's look with its sheets and the exact pick / pass command"""
    its, _r = items(sid, game)
    hv = have(sid, game)
    g = _g(read(sid), game)
    d_, tot, open_ = counts(sid, game, its, hv)
    out = [f"PICKS for script {sid} ({GAME_LABEL.get(game, game)}): {d_} of {tot} shots have gameplay" + (f", {open_} open" if open_ else "")]
    for c in sorted(its, key=lambda c: (its[c]["priority"], _num(c))):
        it, h, sh = its[c], hv.get(c) or {}, g["shots"].get(c) or {}
        head = f"  {c}" + (" (OPENS THE VIDEO)" if it["priority"] == 1 else "") + f" - {str(it.get('what') or '')[:70]}"
        if h.get("own"):
            out.append(f"{head}: the member's own recording ({', '.join(h['own'][:2])})")
            continue
        if h.get("link"):
            out.append(f"{head}: the member's link ({', '.join(h['link'][:2])})")
            continue
        if h.get("pick"):
            ms = [_gp_meta(x) for x in h["pick"]]
            out.append(f"{head}: PICK " + "; ".join(f"{x} - {GC.credit_line(m.get('creator'))}" for x, m in zip(h["pick"], ms)))
            continue
        st = sh.get("state") or "not looked for yet"
        out.append(f"{head}: {st}" + (f" ({len(sh.get('cands') or [])} candidate(s))" if sh.get("cands") else ""))
        if look and st in ("look_console", "found", "look"):
            lines = " / ".join(f"\"{x['said'][:70]}\"" for x in it.get("lines") or [])[:300]
            out.append(f"    WHAT: {it.get('what')} | WHERE: {it.get('where')} | its lines: {lines}")
            for cd in sh.get("cands") or []:
                out.append(f"    - {_cand_line(cd)}")
                out.append(f"      sheets: {', '.join(cd.get('sheets') or []) or '(none)'}")
                out.append(f"      take: python -m studio.gta6 pick {sid} --cue {c} --take {cd['id']} --from <s> --to <s> [--box x,y,w,h]"
                           + (f" --game {game}" if game != "gta6" else ""))
                out.append(f"      pass: python -m studio.gta6 pick {sid} --cue {c} --pass {cd['id']} --why <{'|'.join(WHY[1:])}>"
                           + (f" --game {game}" if game != "gta6" else ""))
    if look:
        out.append("  LOOK at every sheet (one frame a second, its second on each tile): the RIGHT moment (the WHAT / WHERE), real "
                   f"{GAME_LABEL.get(game, game)} gameplay (no trailer, mod or other game), no facecam / logo / captions / overlay (one corner "
                   "overlay may be cut away: --box x,y,w,h fractions keeping >= 75 % of the width), one camera take, the clean 4-10 s; no "
                   "violence in a shot that OPENS THE VIDEO -> take the best one, pass the rest")
    return out


def pick(target, cue, take=None, a=None, b=None, box=None, pass_=None, why=None, skip=False, unskip=False, game=None, say=print):
    """`pick <sid | slug> --cue N ...`: the console's look (take a candidate's clean seconds / pass on one with its reason) and the
    row actions (skip / unskip) -> the gid taken, else None"""
    sid = target_sid(target)
    game = G.gp_game(game) or "gta6"
    c = G.cue_id(cue)
    its, _r = items(sid, game)
    if c not in its:
        raise SystemExit(f"pick: no gameplay shot {cue} in the shot list of {sid} ({', '.join(sorted(its))})")
    sh = _g(read(sid), game)["shots"].get(c) or {}
    if skip or unskip:
        _set(sid, game, c, state="skip" if skip else "queued", asked=None if skip else "console")
        say(f"[fill] {c}: " + ("left to the official footage (skip)" if skip else "back in the fill's list"))
        return None
    cid = take or pass_
    cand = next((x for x in sh.get("cands") or [] if x.get("id") == cid), None)
    if not cand:
        raise SystemExit(f"pick: {c} has no candidate {cid!r} (python -m studio.gta6 picks {sid} --look lists them)")
    if pass_:
        code = str(why or "").strip().lower()
        if code not in WHY[1:]:
            raise SystemExit(f"pick --pass: --why <{'|'.join(WHY[1:])}>")
        pre = game == "gta6" and not after_unlock()

        def fn(F):
            s = _shot(F, game, c)
            s["rejected"] = (s.get("rejected") or [])[-30:] + [{"id": cid, "by": "console", "why": code, **({"vid": cand.get("vid")} if cand.get("vid") else {})}]
            s["cands"] = [x for x in s.get("cands") or [] if x.get("id") != cid]
            if not s["cands"] and s.get("state") in ("look_console", "found", "look"):
                s["state"] = "later" if pre else "none"
            s["t"] = round(time.time(), 3)
        update(sid, fn)
        say(f"[fill] {c}: passed on {cid} ({code})")
        return None
    if a is None or b is None:
        raise SystemExit("pick --take: --from s --to s are needed (the clean seconds you SAW on its sheet)")
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        raise SystemExit("pick --take: --from / --to are seconds (the tile times on its sheet)") from None
    if b - a < RUN_MIN:                                   # (the clean 4-10 s - the look's own rule, _verdict_ok)
        raise SystemExit(f"pick --take: the clean seconds are {RUN_MIN:.0f}-{RUN_MAX:.0f} s (--to minus --from is {b - a:.1f} s)")
    if b - a > RUN_MAX:
        b = a + RUN_MAX
        say(f"[fill] {c}: the take keeps {RUN_MAX:.0f} s at most - {a:.1f}-{b:.1f} s")
    if its[c]["priority"] == 1 and any(v for v in cand.get("violence") or []):
        say(f"[fill] {c} opens the video: {cid} shows violence ({', '.join(cand.get('violence') or [])}) - take it only if its sheet shows none")
    if _clash(sid, game, c, cand):                        # (one moment once per script: another shot took it since it was found)
        raise SystemExit(f"pick --take: {cid} shows a moment another shot of this script uses already - take another candidate "
                         f"(python -m studio.gta6 picks {sid} --look) or pass it")
    look = {"ok": True, "by": "console", "t": round(time.time(), 1), "why": "ok"}
    gid = take_cand(sid, game, c, cand, a, b, box=box, look=look, say=_quiet)
    _picked(sid, game, c, cand, gid)
    m = _gp_meta(gid)
    say(f"[fill] {c} -> My gameplay {gid}" + (f" - {GC.credit_line(m['creator'])}" if m.get("creator") else " (the member's own stream)") +
        " - only this shot's lines take it (place)")
    return gid


def cli(cmd, argv, say=print):
    """python -m studio.gta6 fill | picks | pick (studio.gta6 main hands them here)"""
    VAL = ("--game", "--cue", "--n", "--windows", "--wait", "--how", "--take", "--pass", "--why", "--from", "--to", "--box")
    pos = [x for i, x in enumerate(argv) if not x.startswith("--") and not (i and argv[i - 1] in VAL)]
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    cues = [argv[i + 1] for i, x in enumerate(argv) if x == "--cue" and i + 1 < len(argv)]
    if not pos:
        raise SystemExit(f"usage: python -m studio.gta6 {cmd} <script id | project slug> ... (python -m studio.gta6 help)")
    game = opt("--game")
    if cmd == "picks":
        print("\n".join(picks_lines(target_sid(pos[0]), G.gp_game(game) or "gta6", "--look" in argv)))
        return
    if cmd == "pick":
        if not cues:
            raise SystemExit("usage: python -m studio.gta6 pick <sid | slug> --cue N (--take <id> --from s --to s [--box x,y,w,h] | "
                             "--pass <id> --why <code> | --skip | --unskip)")
        bx = opt("--box")
        pick(pos[0], cues[0], take=opt("--take"), a=opt("--from"), b=opt("--to"), box=[float(v) for v in bx.split(",")] if bx else None,
             pass_=opt("--pass"), why=opt("--why"), skip="--skip" in argv, unskip="--unskip" in argv, game=game, say=say)
        return
    sid = target_sid(pos[0])
    g = G.gp_game(game) or "gta6"
    how = opt("--how") or "console"
    if how not in ("auto", "page", "console", "pipeline"):
        raise SystemExit("fill --how auto | page | console | pipeline")
    if "--status" in argv:
        print(status_line(sid, g))
        return
    if "--spawn-only" in argv:                            # (kick's launcher on Windows - _launch: start the detached fill, say its pid,
        r = kick(sid, how, g)                             #  end at once - the fill is then no child of the waiter that asked for it)
        print(f"SPAWNED {r['pid']}" if r.get("pid") else "QUEUED" if r.get("queued") else "NOTHING", flush=True)
        return
    if "--detach" in argv:
        if cues or "--all" in argv:
            request(sid, cues or None, "--all" in argv, g, how)
        r = kick(sid, how, g)
        print(f"[fill] {sid}: " + (f"runs on its own now (pid {r.get('pid')}) - its log: {log_p(sid)}; watch it: python -m studio.gta6 fill "
                                    f"{pos[0]} --status" if r.get("pid") else "its shots are queued for the fill that runs now"))
        return
    if "--wait" in argv:
        if cues or "--all" in argv:
            request(sid, cues or None, "--all" in argv, g, how)
        wait(sid, float(opt("--wait") or WAIT_DEF), g, how if how != "console" else "console", say=say)
        return
    n = int(opt("--n")) if opt("--n") else None
    w = int(opt("--windows")) if opt("--windows") else None
    fill(sid, g, cues or None, "--all" in argv, n, w, "--no-look" not in argv, "--fresh" in argv, how, say=say)
