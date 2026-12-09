# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The download-lane test when a video starts (the owner's decision, 2026-11-28 - rona-admin handoffs/2026-11-22-video-time.md item 1
and the owner's answer 2: "Proxy lanes: YES, add it - test the lanes before the voice-over and NOTIFY when lanes fail ... The video is
NOT held - it goes on"). Why: all 4 of the owner's proxies failed their test at 16:54 (.lanes/tests.json), and the next video's
footage still started at 18:08 with only warnings - nothing had said so.

A long video starts - Channel Autopilot's new run (studio/autopilot.py _new_run), the page's own pipeline (app/jobs.py pipeline) or
the chat's `python -m app.status start` (the make-video steps, the batch queue, the night shift, Autopilot's console renders) - and
the saved download proxies are tested IN THE BACKGROUND (start(): its own detached `python -m studio.lanecheck run`), one at a time,
with the proxy box's own Test (studio.netproxy test(key=): the same checks, its verdict kept in .lanes/tests.json and shown on the
box). Nothing waits for it: the voice-over starts at once and the video is never held.

THE TEST IS LOCKED (2026-12-02, the owner's rule of 2026-11-13: a feature not run for real lands off, behind ONE switch - THE
BALANCE's way): its YouTube calls through the member's proxies have never run on a real PC, so it runs only with RONA_LANE_TEST on
(locked(): 1 / true / yes / on in the env file the studio reads, else the environment; not set = locked: no background test at a
video's start, `run` refuses). What unlocks it: one real run on the owner's PC with its own proxies (RONA_LANE_TEST=1 in its .env,
one video start: .lanes/pretest.json + pretest.log, the bell and the card, no PC-wide pause, a fetch that starts meanwhile not held)
- then a small commit flips the default and adds its What's new entry. Never flipped for a member. The lines below make no network
call (they read .lanes/tests.json, which the box's own Test writes too) and stay on: a failed box is said, a PC with no proxy gets
its one line.
  - never more often than makes sense: a lane whose last verdict (any test: this one, the page's Test / Test all, `netproxy test`)
    is younger than REUSE_S is not asked again, and nothing starts while a test runs (.lanes/pretest.lock);
  - YouTube's etiquette (studio.nichefinder, studio.ytlock): YouTube resting this PC or that lane (cache/blocked.json) is read
    before the queue AND again once the PC's YouTube queue is ours - a pause written meanwhile: not one request into it; the shared
    YouTube lock is held around the test's YouTube call only (netproxy.yt_gate - its IP checks run outside it, as the page's Test
    runs them), waited for at most LOCK_WAIT_S, else no call and the run ends; never a lane another job holds or rides (one job per
    IP: the lane's own lock is taken once the queue is ours - never while the test waits in it, a fetch starting meanwhile takes the
    lane at once - and held until that lane's test ends: _Gate), and never longer than LANE_HOLD_MAX_S: a call still running then
    (yt-dlp's node step has no time limit, a trickling proxy never trips its socket timeout) ends the background run itself, record
    first (stop "hung"), the processes it started with it - its dead process frees the lane, the queue and the run's lock at once
    (_hung_end); the first bot check rests THAT lane ~1 h in blocked.json - with any lane on the YouTube login its call carried
    (main's rule, nichefinder._kin: one login seen on several IPs is what YouTube flags) - never the PC-wide pause (_rest), and
    ends the run;
  - lanes that fail: the bell names their boxes in the member's language (bell(): studio.autopilot notices -> app/static/bell.js;
    once a run of failures - a lane that newly fails rings again), the card of a video in the making says it in one plain line
    (card(): app.jobs view -> index.html lanesNote; Autopilot's making card), and so do the chat's lines (app.status start / check,
    studio.autopilot status) - all read live from .lanes/tests.json: they clear by themselves once a later test passes, or once the
    proxy is removed. Every proxy failed: their own true line - none passed (_none: the home internet may carry the footage alone
    when it is a lane too, else the footage may wait for a fresh proxy login - the fetch's login wait, RONA_LOGIN_WAIT_MIN - or get
    photos, library clips and cards - "may": the fetch never reads these verdicts and still tries a failed proxy), never "the
    download lanes that still work";
  - no proxy lane at all: ONE plain line for this video (said once - a resume says nothing new) with the time 2 download lanes would
    save on THIS PC (tip(): its measured footage pace x the video's shots - the style's shot length as the ESTIMATE counts it
    (_shot_s: the catalog's own, a typical 6 s for a style not in it) - x the studio's measured 2-lane gain - 2x only where the
    NVIDIA card really works, _gpu; nothing known: no number)
    and the words "set up my proxy lanes" (the proxies-youtube skill). It is the SAME advice as the suggestions' "more_lanes"
    answer (studio/suggest.py, library/suggest.json: the BEFORE YOU PLAN question of a long video - app.status show -, the NEXT
    STEP question after a slow one), so both tell ONE story with one memory, the member's ledger (_quiet): their no to more lanes
    ends this line everywhere (console, log, cards); a video whose own BEFORE YOU PLAN question offered it gets no console line at
    its start - Claude never makes the offer twice for one video - while its log and its card still carry the numbers; and a video
    whose start said the line is not asked more_lanes again at its finish (the map's "told": job.json "lanes_tip").

  python -m studio.lanecheck status          the lock, the last background test, one running now, each proxy's last verdict
  python -m studio.lanecheck run [--why W]   the test itself - what a video's start runs in the background (locked: refused)

RONA_NO_LANE_PRETEST=1 turns it all off (no test, no line). On the tool's own .lanes a selftest process (tools/*selftest*.py) or a
linked git worktree (a builder PC's: its .git is a file) never tests nor says anything. A test's own lane folder (netproxy.LANE_DIR
pointed elsewhere - tools/lanecheck_selftest.py) is on, but no background run is ever started from it (_spawn: only from the tool's
own lane folder, proxy list and blocked.json - the files that run reads). A selftest that runs `python -m app.status start` in a
child sets RONA_NO_LANE_PRETEST=1 (tools/status_selftest.py).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, os, re, sys, threading, time

from studio import netproxy as NP                                       # noqa: E402
from studio.fslock import excl_open                                     # noqa: E402  (O_EXCL: Windows' delete-pending = held)

OFF_ENV = "RONA_NO_LANE_PRETEST"
SWITCH = "RONA_LANE_TEST"              # the background test's one switch (locked): OFF unless 1 / true / yes / on - until its real run
REUSE_S = 3600                        # a lane's verdict younger than this (any test) is used again: no new YouTube call for that lane
LOCK_WAIT_S = NP.LOGIN_LOCK_WAIT_S    # the most a lane's call waits for the PC's YouTube queue (a Podcast link holds it an episode)
LANE_HOLD_MAX_S = 180                 # the most a lane test holds its lane + the PC's YouTube queue (_Gate): a normal one takes seconds
#                                       (a 30 s socket timeout, one retry); still running then = hung - the background run ends itself
RUN_MAX_S = 900                       # a run's lock not refreshed this long is a dead run's (it is refreshed before every lane)
LANES_TIP = 2                         # the no-proxy line's lanes: 2 proxies, or 1 + "use my internet too" (one alone only replaces it)
ADVICE = "more_lanes"                 # the suggestions' answer that gives the no-proxy line's advice (library/suggest.json): one story,
#                                       one memory - the member's answer to it (projects/.suggest.json) decides for the line too (_quiet)
GAIN = {True: 2.0, False: 1.3}        # 2 lanes, measured (the proxies-youtube skill): about 2x where the NVIDIA card really works
#                                       (_gpu: the picture checks + the clip cuts on it); 1.3-1.6x at most without one, with a card
#                                       without its driver or with the processor PyTorch (the CPU is the limit there) - its low end:
#                                       never more than was measured
LIVE = ("running", "queued")          # a request in the making on this PC: the only cards / checks with a lane line (a stopped,
#                                       interrupted, waiting, finished or sent one: none - "the video goes on" would not be true)
LOCK_NAME, RUN_NAME, LOG_NAME, BELL_NAME = "pretest.lock", "pretest.json", "pretest.log", "pretest_bell.json"   # in .lanes/
WHAT = "the lane test before a video"     # what holds a lane while it is tested (its lock file: status, a waiting job's line)
BOT_SAID = "youtube blocks this proxy"    # netproxy._why's own words for a bot check / "sign in to confirm" / 429 through a proxy
STOPS = {"pc_rest": "YouTube rests this PC", "queue": "another YouTube job held this PC's YouTube queue past the wait",
         "bot": "the first bot check - that lane (and any lane on its YouTube login) rests ~1 h",
         "hung": f"its YouTube call still ran after {LANE_HOLD_MAX_S // 60} min - the test ended itself, the lane and the queue given back"}
GOES_ON = {"": "its footage uses the download lanes that still work",      # (_none: some proxy still works / none / the home lane)
           "none": ("but until one passes again, its footage may wait for a fresh proxy login, or get photos, library clips and cards "
                    "instead of YouTube clips"),
           "home": "its footage may go through your own internet alone (one lane - slower) until one works again"}
#            ("may": studio.fetch never reads .lanes/tests.json - it still tries a proxy whose last test failed; only its own
#            checks set one aside. "none": lanes out on their stale logins make it WAIT for a fresh one - RONA_LOGIN_WAIT_MIN, 20 min -
#            and stop before its first shot when none came - fetch.NoLane -, else the stand-ins)
_SELFTEST = re.compile(r"[A-Za-z0-9_]*selftest[A-Za-z0-9_]*[.]py")


class Stop(BaseException):
    """the test stops before a lane's YouTube call (_Gate): "queue" (the PC's YouTube queue still busy after LOCK_WAIT_S), "pc_rest"
    / "rest" (the PC-wide pause / that lane's rest, read once the queue was ours), "busy" (another job took or rides that lane
    meanwhile - it is never waited for under the YouTube lock). A BaseException on purpose: netproxy's test takes every Exception
    for the lane's verdict - this one goes through it, so nothing is noted for a call that was never made"""

    def __init__(self, kind, why=""):
        super().__init__(why or kind)
        self.kind = kind


def _p(name):
    return os.path.join(NP.LANE_DIR, name)


def _alive(pid):
    try:
        from studio.joblock import _alive as alive                      # Windows-safe (never os.kill(pid, 0) there)
        return bool(pid) and bool(alive(int(pid)))
    except Exception:                                                   # noqa: BLE001
        return False


def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _selftest():
    """this process runs a tools/*selftest*.py (by its path, or as runpy's __main__)"""
    main_ = sys.modules.get("__main__")
    names = (sys.argv[0] if sys.argv else "", getattr(main_, "__file__", None) or "")
    return any(_SELFTEST.fullmatch(os.path.basename(str(n))) for n in names if n)


def _off():
    """why nothing is tested nor said here ('' = on): RONA_NO_LANE_PRETEST=1 ("env"); on the tool's own .lanes, a linked git worktree
    ("worktree": a builder PC's - its suites never send a real test out) or a selftest process ("selftest"). A test's own lane
    folder (netproxy.LANE_DIR pointed elsewhere) is on - its background run is never started for real (_own_world)"""
    if os.environ.get(OFF_ENV) == "1":
        return "env"
    if not _same(NP.LANE_DIR, os.path.join(NP.ROOT, ".lanes")):
        return ""
    if os.path.isfile(os.path.join(NP.ROOT, ".git")):
        return "worktree"
    return "selftest" if _selftest() else ""


def locked():
    """the background test is LOCKED (see the module text: never run for real yet) -> True unless its one switch is on, read NOW
    through studio.netproxy._get like the other PC switches (the RONA_NETPROXY_ENV file when the studio runs with one, else .env's
    last line, then the environment): RONA_LANE_TEST = 1 / true / yes / on. Locked: start() starts nothing and run() refuses; the
    lines (a failed box, the no-proxy line) are not part of the lock"""
    try:
        v = NP._get(SWITCH)
    except Exception:                                                   # noqa: BLE001 - a settings read never unlocks it by accident
        v = os.environ.get(SWITCH) or ""
    return str(v or "").strip().lower() not in ("1", "true", "yes", "on")


UNLOCK = (f"locked until its real run on the owner's PC: {SWITCH}=1 in the env file the studio reads turns it on (never for a member)"
          " - each box's own Test / Test all still tests it now")


def _own_world():
    """this process reads the tool's own lane folder, proxy list and blocked.json - the files a background run reads (its own process
    starts on the module defaults): only from there is one started - a test's world never sends a real test of this PC's proxies"""
    from studio import nichefinder as NF
    return (_same(NP.LANE_DIR, os.path.join(NP.ROOT, ".lanes"))
            and _same(NP.ENV_FILE, os.environ.get("RONA_NETPROXY_ENV") or os.path.join(NP.ROOT, ".env"))
            and _same(NF.BLOCK_FILE, os.path.join(NF.ROOT, "library", "nichefinder", "cache", "blocked.json")))


def _proxy_lanes():
    """the download proxies in use (netproxy.lanes(): the first RONA_MAX_LANES saved) - the home internet is never tested here"""
    return [l for l in NP.lanes() if l.get("proxy") and l.get("id")]


def _fresh(t, now=None):
    """a lane's last verdict (tests.json) is young enough to be used again"""
    try:
        return isinstance(t, dict) and (time.time() if now is None else now) - float(t.get("at") or 0) < REUSE_S
    except (TypeError, ValueError):
        return False


def _hhmm(t):
    """'16:54' - with its day when it is older than 20 h"""
    try:
        t = float(t)
    except (TypeError, ValueError):
        return "?"
    return time.strftime("%H:%M" if time.time() - t < 20 * 3600 else "%Y-%m-%d %H:%M", time.localtime(t))


def _words(boxes):
    """[2] -> 'Proxy 2', [2, 3, 5] -> 'Proxies 2, 3 and 5' (the boxes under Download proxies - short enough for Autopilot's run log
    with all 10 lanes in it; the bell and the cards say them in the member's language)"""
    w = [str(b) for b in boxes]
    if not w:
        return "a proxy"
    return f"Proxy {w[0]}" if len(w) == 1 else "Proxies " + ", ".join(w[:-1]) + " and " + w[-1]


def _status():
    """app.status - the running module itself when this is `python -m app.status` (never a 2nd copy of it)"""
    m = sys.modules.get("app.status")
    if m is None:
        mm = sys.modules.get("__main__")
        if getattr(getattr(mm, "__spec__", None), "name", None) == "app.status":
            return mm
        from app import status as m
    return m


def _hm(m):
    """minutes as the member reads them (app.status._hm: "35 min", "2.5 h")"""
    try:
        return _status()._hm(m)
    except Exception:                                                   # noqa: BLE001
        return f"{max(1, int(float(m) + 0.5))} min"


def _skip(j):
    """no lane line for this request: another desk's (podcast, Shorts, head cast, Stickman, 3D doc), one not in the making on this PC
    (finished, stopped, interrupted, waiting for the console, sent to / taken back by the other PC) or one whose footage step is done
    (a Resume past it)"""
    st = j.get("stages") if isinstance(j.get("stages"), dict) else {}
    f = st.get("fetch") if isinstance(st.get("fetch"), dict) else {}
    return bool(j.get("kind")) or j.get("status") not in LIVE or f.get("status") == "done"


def failing(ls=None):
    """the download proxies in use whose LAST test failed (.lanes/tests.json: this background test, the page's Test / Test all,
    `netproxy test`) -> [{"id", "n", "line" (its box: "Proxy N"), "verdict" (masked), "at"}] in lane order. Files only"""
    ls = _proxy_lanes() if ls is None else ls
    if not ls:
        return []
    tests, every, out = NP._tests_read(), NP.lanes(every=True), []
    for l in ls:
        t = tests.get(l.get("id"))
        if isinstance(t, dict) and t.get("ok") is False:
            out.append({"id": l["id"], "n": l["n"], "line": NP.line_of(l["n"], every) or l["n"], "verdict": str(t.get("verdict") or ""),
                        "at": int(t.get("at") or 0)})
    return out


def _none(bad, ls=None):
    """EVERY download proxy in use failed its last test (bad = failing(ls)) -> "home" (the home internet is a download lane too -
    `direct on`: the footage may go through it alone) | "none" (no lane is left that passed: the footage may wait for a fresh proxy
    login, or photos, library clips and cards may stand in for its YouTube clips) | "" (some proxy still works, or one was not
    tested yet) - so no line says "the download lanes that still work" when none does (GOES_ON: "may" - the fetch still tries a
    failed proxy)"""
    ls = _proxy_lanes() if ls is None else ls
    if not bad or not ls or not {l["id"] for l in ls} <= {b["id"] for b in bad}:
        return ""
    return "home" if any(l.get("id") == "direct" for l in NP.lanes()) else "none"


# ------------------------------------------------------------------ the run's lock + records (.lanes/: git-ignored)
def _read(name):
    try:
        with open(_p(name), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(name, d):
    try:
        os.makedirs(NP.LANE_DIR, exist_ok=True)
        tmp = _p(f"{name}.{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, _p(name))
    except OSError:                                                     # a record never breaks a test
        pass


def running():
    """the background test that runs now -> its lock ({pid, at, why}) | None: none, or a dead run's (its process is gone, or the lock
    was not refreshed for RUN_MAX_S)"""
    p = _p(LOCK_NAME)
    try:
        age = time.time() - os.path.getmtime(p)
    except OSError:
        return None
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):                                       # created this instant, not written yet
        return {"pid": None, "at": int(time.time()), "why": ""} if age < 30 else None
    if not isinstance(d, dict) or age > RUN_MAX_S or not _alive(d.get("pid")):
        return None
    return d


def last_run():
    """the last run's record (.lanes/pretest.json: when, why, the boxes tested / fresh / resting / busy, why it stopped) | {}"""
    return _read(RUN_NAME)


def _lock_take(why):
    """this process runs the test (O_EXCL: two runs never both get it; a dead run's lock is removed first) -> True when it got it"""
    p = _p(LOCK_NAME)
    os.makedirs(NP.LANE_DIR, exist_ok=True)
    for _ in range(2):
        try:
            fd = excl_open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            if running() is not None:
                return False
            with contextlib.suppress(OSError):
                os.remove(p)                                            # a dead run's
            continue
        except OSError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "at": int(time.time()), "why": str(why)[:120]}, f)
        return True
    return False


def _lock_beat():
    with contextlib.suppress(OSError):
        os.utime(_p(LOCK_NAME))                                         # "still running": never taken for a dead run's


def _lock_drop():
    p = _p(LOCK_NAME)
    try:
        with open(p, encoding="utf-8") as f:
            if (json.load(f) or {}).get("pid") != os.getpid():
                return                                                  # not ours (any more)
    except (OSError, ValueError, AttributeError):
        return
    with contextlib.suppress(OSError):
        os.remove(p)


# ------------------------------------------------------------------ the test
def _spawn(args, log, env=None, cwd=None):
    """the run's own process (studio.detach.spawn: no window, its own process group, out of the console's job - a console call that
    ends or is stopped never takes it along) - only from the tool's own world (_own_world: a test's temp lane folder, proxy list or
    blocked.json never starts a real test of this PC's proxies); the selftest fakes it"""
    if not _own_world():
        raise RuntimeError("not the tool's own lane folder, proxy list and blocked.json - no background lane test from here")
    from studio import detach
    return detach.spawn(args, log, env=env, cwd=cwd)


def start(why=""):
    """the background test of the saved download proxies -> True when this call started it. False: off here, locked (its switch not
    on - locked()), no proxy lane, one runs already, YouTube rests this PC (the PC-wide pause), no lane is due (each has a fresh
    verdict, or rests after a bot check), or a test's own world (_spawn). Never raises, never waits: the video goes on either way"""
    try:
        if _off() or locked():
            return False
        ls = _proxy_lanes()
        if not ls or running() is not None:
            return False
        from studio import nichefinder as NF
        b = NF._block_read()
        if (b.get("at") or 0) + NF.BLOCK_WAIT > time.time():
            return False
        tests, now = NP._tests_read(), time.time()
        if not any(not _fresh(tests.get(l["id"]), now) and NF.lane_free(l, b) for l in ls):
            return False
        from studio import detach
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **{detach.MARK: "studio.lanecheck"})
        _spawn([sys.executable, "-u", "-m", "studio.lanecheck", "run", "--why", str(why)[:80] or "a video start"], _p(LOG_NAME),
               env=env, cwd=NP.ROOT)
        return True
    except Exception:                                                   # noqa: BLE001 - a test that cannot start never stops a video
        return False


class _Gate:
    """lane l's way into the PC's YouTube queue for its test (netproxy.yt_gate: around its YouTube metadata call - and that call's one
    retry - only, never its IP checks). At its first call: the shared YouTube lock waited for at most LOCK_WAIT_S (still busy: Stop
    "queue" - no call), blocked.json read again (the PC-wide pause or that lane's rest written while it waited: Stop - not one
    request into it), then the lane's own lock (one job per IP), taken only now and never waited for (nothing waits for a lane under
    the YouTube lock: another job took or rides it = Stop "busy"). Both stay held until the lane's test ends (close(): the retry goes
    straight on) - the lane is never held while its test waits in the queue (up to LOCK_WAIT_S): a fetch that starts meanwhile on a
    1-proxy PC takes it at once (the checker's point, 2026-11-28). From the moment its lane is ours a timer runs: held past
    LANE_HOLD_MAX_S (the call hung - netproxy's heartbeat keeps a live holder's lane lock fresh, and a fetch's take() has no
    timeout: on a PC whose only lane is that proxy it would wait as long as this process lives), on_hung() is called (run():
    _hung_end - the detached run ends itself); close() cancels it"""

    def __init__(self, l, on_hung=None):
        self.l, self.held, self.on_hung, self.timer = l, None, on_hung, None
        self._mu, self._closed = threading.Lock(), False

    @contextlib.contextmanager
    def __call__(self):
        if self.held is None:
            self.held = self._open()
        yield

    def _open(self):
        from studio import nichefinder as NF, ytlock
        held = contextlib.ExitStack()
        try:
            try:
                held.enter_context(ytlock.YtLock(wait=LOCK_WAIT_S))
            except ytlock.Busy:                                         # (raised by the wait only: nothing was asked)
                raise Stop("queue") from None
            try:
                NF._check_block(lane=self.l)                            # a pause written while we waited in the queue
            except NF.YtBlocked as e:
                raise Stop("pc_rest" if getattr(e, "lane", None) is None else "rest", str(e)[:200]) from None
            if NP.riders(self.l["id"]) or not NP._take(self.l, WHAT):   # (a fetch took it while this test waited in the queue)
                raise Stop("busy")
            held.callback(NP.release, self.l)                           # (given back first, then the queue)
            if self.on_hung is not None:                                # (the hold's deadline - from the lane taken on)
                t = threading.Timer(LANE_HOLD_MAX_S, self._hung)
                t.daemon = True
                held.callback(t.cancel)                                 # (cancelled first of all at close)
                t.start()
                self.timer = t
        except BaseException:
            held.close()
            raise
        return held

    def _hung(self):
        """the timer: this lane's test still holds its lane + the queue after LANE_HOLD_MAX_S -> on_hung() (never once close() began;
        a close() that comes meanwhile waits for it)"""
        with self._mu:
            if self._closed:
                return
            try:
                self.on_hung()
            except BaseException:                                       # noqa: BLE001 - a timer thread never raises
                pass

    def close(self):
        """the lane's test ended: its timer cancelled, its lane lock given back, then the PC's YouTube queue (safe to call twice, and
        with nothing held)"""
        with self._mu:
            self._closed = True
        held, self.held = self.held, None
        if held is not None:
            held.close()


def _rest(l, why):
    """the first bot check of this test, met through lane l: THAT lane rests ~1 h (cache/blocked.json "lanes" - a lane's own rest, as
    studio.nichefinder writes it: every YouTube job on this PC goes around it, netproxy.light / run_lane(pick=lane_free)) - and with
    it every lane on the YouTube login its call carried: main's own rule for a bot check met through a lane (nichefinder._kin, GitHub
    issue #14: one login seen on several IPs is what YouTube flags - the same spare account on 2 proxies rests on both, or the Niche
    Finder's next read would ride the other one with the flagged login). Its call carried the lane's OWN login only (netproxy._yt_check;
    a lane with the home account is refused before any call - _bot): a lane with no login of its own asked anonymously and rests
    alone. Never the PC-wide pause ("at" is never written), and never through nichefinder._blocked (it writes that pause once no
    other proxy lane is free: on a 1-proxy PC every YouTube job would wait an hour); the page's own Test writes neither -> the lanes
    that rest now (l first; [] when the rest could not be written - never raises)"""
    # OWNER QUESTION (handoffs/2026-11-28-video-time-to-gpu-builder.md 05:05): keep the PC-wide pause on a 1-proxy PC? Default: lanes only
    try:
        from studio import nichefinder as NF
        now, why = time.time(), NP.scrub(str(why or ""))[:300]
        kin = [l] + [x for x in (NF._kin(l) if l.get("cookies") else []) if x.get("id") != l["id"]]

        def note(b):
            if not isinstance(b.get("lanes"), dict):
                b["lanes"] = {}
            for x in kin:
                b["lanes"][x["id"]] = {"at": now, "pid": os.getpid(), "n": x["n"],
                                       "why": why if x["id"] == l["id"] else f"rests with {NF._box(l)} (the same YouTube login)"}
        NF._block_write(note)
        return kin
    except Exception:                                                   # noqa: BLE001 - a rest that cannot be written never stops it
        return []


def _bot(l, verdict):
    """a lane test's verdict is a bot check YouTube gave through that proxy (netproxy._why: "YouTube blocks this proxy too" - a bot
    check, "sign in to confirm", 429). Never the home-login refusal (no YouTube call was made) nor a stale saved login (whose guide
    says "pass the robot check": netproxy._BOT_WORDS alone would take that for one)"""
    ck = l.get("cookies") or ""
    if ck and NP._is_home(ck):
        return False
    return BOT_SAID in str(verdict or "").lower()


def run(why="", say=print):
    """the test itself (what start() runs in the background; by hand it runs here): each download proxy in use, one at a time, with
    its box's own Test (netproxy.test(key=)) - a fresh verdict is used again; a lane that rests, or one another job holds or rides,
    is never asked; the PC-wide pause ends the run before any call; its YouTube call goes through _Gate (the queue waited for at
    most LOCK_WAIT_S, blocked.json read again once it is ours, then the lane's own lock: a busy queue or the pause ends the run, a
    rest or a job that took the lane meanwhile skips it - no call, no verdict noted); the first bot check rests THAT lane in
    blocked.json - with any lane on the login its call carried (_rest - never the PC-wide pause) - and ends it; a lane held past
    LANE_HOLD_MAX_S (a hung call) ends the detached run itself (_hung_end). -> its record (.lanes/pretest.json; "kin": the boxes
    that rest with a bot-checked lane); None: off here, locked (its switch not on), or another run holds it"""
    off = _off()
    if off:
        say(f"the lane test is off here ({off})")
        return None
    if locked():
        say(f"the lane test is {UNLOCK}")
        return None
    if not _lock_take(why):
        say("another lane test runs right now - nothing to do")
        return None
    rec = {"at": int(time.time()), "why": str(why)[:120], "tested": [], "fresh": [], "rest": [], "busy": [], "stop": ""}
    try:
        from studio import nichefinder as NF
        every = NP.lanes(every=True)
        for l in _proxy_lanes():
            box = NP.line_of(l["n"], every) or l["n"]
            _lock_beat()
            if _fresh(NP._tests_read().get(l["id"])):                   # (read again each lane: the page's Test may have run since)
                rec["fresh"].append(box)
                continue
            try:
                NF._check_block(lane=l)                                 # (a pause or a rest: not even the queue)
            except NF.YtBlocked as e:
                if getattr(e, "lane", None) is None:                    # the PC-wide pause: no YouTube call at all now
                    rec["stop"] = "pc_rest"
                    say(f"YouTube rests this PC - no lane is tested now ({str(e)[:160]})")
                    break
                rec["rest"].append(box)
                say(f"Proxy {box}: rests after a YouTube bot check - not asked")
                continue
            if NP.riders(l["id"]) or NP.holder(l["id"]) is not None:    # one job per IP: never a 2nd YouTube session on it now
                rec["busy"].append(box)                                 # (its lock is taken by _Gate, once the queue is ours)
                say(f"Proxy {box}: another job uses it right now - not asked")
                continue
            g, bot, rested = _Gate(l, on_hung=lambda b_=box: _hung_end(rec, b_, say)), False, []
            try:
                with NP.yt_gate(g):                                     # (its YouTube call: the queue, blocked.json again, its lane)
                    r = NP.test(say=None, key=l["id"])
                bot = not r.get("missing") and not r.get("ok") and _bot(l, r.get("verdict"))
                if bot:
                    rested = _rest(l, r.get("verdict"))                 # (before its lane is given back: no job takes it meanwhile)
            except Stop as s:                                           # no YouTube call made: nothing noted on its box
                if s.kind in ("rest", "busy"):
                    rec[s.kind].append(box)
                    say(f"Proxy {box}: " + ("began to rest after a YouTube bot check" if s.kind == "rest" else "another job took it")
                        + " while its test waited for the YouTube queue - not asked")
                    continue
                rec["stop"] = s.kind
                say(f"Proxy {box}: not asked - {STOPS.get(s.kind, s.kind)}; the test stops here (the next video start tries again)")
                break
            except Exception as e:                                      # noqa: BLE001 - one lane's crash never stops the others
                say(f"Proxy {box}: the test could not run ({type(e).__name__}: {NP.scrub(str(e))[:160]})")
                continue
            finally:
                g.close()
            if r.get("missing"):
                continue
            ok, verdict = bool(r.get("ok")), str(r.get("verdict") or "")
            rec["tested"].append({"box": box, "n": l["n"], "ok": ok})
            say(f"Proxy {box}: " + ("works" if ok else "PROBLEM - " + verdict[:400]))
            if bot:
                kin = [NP.line_of(x["n"], every) or x["n"] for x in rested if x.get("id") != l["id"]]
                rec.update(stop="bot", **({"kin": kin} if kin else {}))
                say(f"Proxy {box}: the first bot check - that lane rests ~1 h"
                    + (f", and {_words(kin)} with it (the same YouTube login)" if kin else "")
                    + " - never the whole PC - and the test stops here (no more YouTube calls now)")
                break
    finally:
        rec["ended"] = int(time.time())
        _write(RUN_NAME, rec)
        _lock_drop()
    return rec


def _detached():
    """this process is the background run a video's start launched (studio.detach: its marker + `python -m studio.lanecheck`)"""
    try:
        from studio import detach
        return detach.detached("studio.lanecheck")
    except Exception:                                                   # noqa: BLE001
        return False


def _cookie_copies_gone():
    """this process's temp copies of a YouTube login removed through the studio's one mechanism for them (studio.cookiecopy,
    security report 1, M-04): its own exit hook, drop_all - the lane's login copy netproxy._yt_check holds for the hung call
    (cookiecopy.held, whose with-block never ends once the process is ended from outside the call) and any other this process
    recorded -, which TerminateProcess / os._exit never run. Never raises"""
    with contextlib.suppress(BaseException):
        from studio import cookiecopy
        cookiecopy.drop_all()


def _kids_gone():
    """the processes this run started - yt-dlp's JavaScript step (node / deno: a hung one is what hangs the call) - ended first:
    once this process is gone nothing would end them, and a hung one would run on with nobody waiting for it (studio.procprio.tree:
    this process's own children only, a reused pid never taken for one) -> how many were ended"""
    n = 0
    with contextlib.suppress(BaseException):
        import signal
        from studio import procprio
        for pid in procprio.tree(os.getpid())[1:]:
            with contextlib.suppress(BaseException):
                os.kill(pid, signal.SIGTERM if os.name == "nt" else signal.SIGKILL)   # (Windows: TerminateProcess)
                n += 1
    return n


def _end_now(code=3):
    """the hung background run ends NOW (_hung_end): the processes it started ended (_kids_gone), its lane given back (and its .last
    kept - netproxy's handover spacing), its run lock dropped, its output flushed, then the process itself - Windows
    TerminateProcess (no DLL detach, studio.detach.hard_exit's own end: a hung call's thread never holds it), else os._exit. The
    PC's YouTube queue frees itself: its lock names this pid, gone now (studio.ytlock._lock_stale); netproxy.holder and running()
    read a dead pid as free too"""
    _kids_gone()
    with contextlib.suppress(BaseException):
        for lid in list(NP._HELD):
            NP._free(lid)
    with contextlib.suppress(BaseException):
        _lock_drop()
    for fh in (sys.stdout, sys.stderr):
        with contextlib.suppress(BaseException):
            fh.flush()
    if os.name == "nt":
        with contextlib.suppress(BaseException):
            import ctypes
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            k32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            k32.TerminateProcess(k32.GetCurrentProcess(), code & 0xFFFFFFFF)
    os._exit(code)


def _hung_end(rec, box, say=print):
    """_Gate's timer: lane `box` was held past LANE_HOLD_MAX_S (its YouTube call hung - yt-dlp's node step runs with no time limit, a
    trickling proxy never trips the socket timeout) while a fetch may wait for that very lane and other YouTube jobs for the queue.
    The background run (_detached) ends itself: its record first (stop "hung", that box - nothing noted on the box: its call never
    answered), this process's login copies removed, then _end_now - its dead pid frees the lane, the queue and the run's lock at
    once. By hand (a console run): only a line - the person who started it stops it"""
    if not _detached():
        say(f"Proxy {box}: its YouTube call has held the lane for {LANE_HOLD_MAX_S // 60} min - stop this test (Ctrl+C) if it does not "
            "end soon (a video's own background test ends itself here)")
        return
    rec.update(stop="hung", hung=box, ended=int(time.time()))
    _write(RUN_NAME, rec)
    _cookie_copies_gone()
    say(f"Proxy {box}: not answered - {STOPS['hung']}; the next video start tries again")
    _end_now(3)


def _run_words(rec):
    """a run's record in one line: what it tested, what it left alone, why it stopped"""
    tested = ", ".join(f"Proxy {t.get('box')} " + ("works" if t.get("ok") else "FAILED") for t in rec.get("tested") or [])
    more = "".join(f"; {w}: " + ", ".join(f"Proxy {b}" for b in rec.get(k) or [])
                   for k, w in (("fresh", "tested in the last hour"), ("rest", "resting"), ("busy", "in use")) if rec.get(k))
    stop = (f"; stopped: " + (f"Proxy {rec['hung']} - " if rec.get("stop") == "hung" and rec.get("hung") else "")
            + STOPS.get(rec["stop"], rec["stop"])
            + (f" ({_words(rec['kin'])} with it)" if rec.get("stop") == "bot" and isinstance(rec.get("kin"), list) and rec["kin"]
               else "")) if rec.get("stop") else ""
    return f"tested: {tested or 'none'}{more}{stop}"


# ------------------------------------------------------------------ what a video's start says
def _quiet(job=None):
    """why this video gets NO no-proxy line ('' = it gets one). The line is the advice of the suggestions' "more_lanes" answer
    (ADVICE - studio.suggest: the BEFORE YOU PLAN question of a long video, the NEXT STEP question after a slow one), so the
    member's ledger decides for both and the advice comes once a video:
      "no"     they turned it down themselves - their no to more_lanes (python -m studio.suggest said more_lanes no), a "later"
               that still holds, or all suggestions off: no line, in the chat, the log or a card. (The one-time QUESTION asked
               and not picked - they took the free key instead - is no such no: the owner's answer 2 nudges every member with
               no proxy lane, so the plain line still comes with their next videos, once each)
      "asked"  since this request was made the suggestions put it to them (its own BEFORE YOU PLAN question: app.status show
               comes before start) - Claude never makes the offer a second time for the same video: no console line; its log and
               its card still carry the numbers (a batch queue or the night shift prints that block and asks nothing)
    job None (Autopilot's run, a card with no request): only "no". The ledger is read only when it is this world's own
    (app.status._own_ledger: a test's projects folder never reads the member's); cannot tell = the line is said"""
    try:
        from studio import suggest as SG
        if not _status()._own_ledger(SG):
            return ""
        if SG.refused(ADVICE):
            return "no"
        made = (job or {}).get("created")
        if isinstance(made, (int, float)) and not isinstance(made, bool) and SG.put_since(ADVICE, made):
            return "asked"
    except Exception:                                                   # noqa: BLE001
        pass
    return ""


def _balanced(job, style=None):
    """THE BALANCE decides this video's clips and photos (studio/brain.py, behind its one switch - off until its timed A/B;
    app.status balance_kinds: the ESTIMATE is then its own): the 2-lane gain was measured on today's footage runs, not on that
    mix - the no-proxy line then says no number (never one nobody measured). job None - Autopilot's run start (no request yet:
    THE BALANCE decides its mix at the render, and its request takes this tip with it): its switch decides (brain.balance_on), with
    the run's style's own test (_mixable: a GTA 6 or commentary style keeps its footage - never balanced). Off, an older
    app.status, cannot tell: False"""
    try:
        if job is None:                                                 # (2026-12-04: THE MIX of this PC too - studio/mix.py)
            from studio import mix as MX
            return bool(MX.state(None)["runs"]) and _mixable(style)
        slug, fn = (job or {}).get("slug"), getattr(_status(), "balance_kinds", None)
        return bool(slug and fn and fn(slug, job))
    except Exception:                                                   # noqa: BLE001
        return False


def _mixable(style):
    """may THE BALANCE mix this style's footage - its own style test (brain.balance: studio.styles.image_first_ok - never GTA 6, Viet
    Documentary or a commentary style, whose footage is the work)? Read without loading the style catalog for it (_shot_s's
    reason): loaded already, that test itself; else on the built-in catalog's entry, or - a member's own, a pack's or an add-on's
    style - on its id alone (it may be mixed: no number rather than one nobody measured). No style given: True (the switch alone)"""
    if not style:
        return True
    from studio import styles as S
    if "studio.motion" in sys.modules:
        return bool(S.image_first_ok(style))
    st = next((s for s in S.STYLES if s.get("id") == style), None)
    return bool(S.image_first_ok(style, st or {"id": style}))


def secs_of(folder, j):
    """a video's spoken seconds before its voice-over is made: job.json audio_seconds, else its script.txt (app.status script_secs: 150
    words a minute, characters for a script written without spaces) - None when neither is known"""
    s = (j or {}).get("audio_seconds")
    if isinstance(s, (int, float)) and s > 0:
        return float(s)
    try:
        with open(os.path.join(folder, "script.txt"), encoding="utf-8", errors="replace") as fh:
            s = _status().script_secs(fh.read())
    except Exception:                                                   # noqa: BLE001
        return None
    return float(s) if s and s > 0 else None


def _torch_ver():
    """the PyTorch installed now (its package record - PyTorch is never loaded here), '' when unknown"""
    try:
        from importlib import metadata
        return str(metadata.version("torch") or "")
    except Exception:                                                   # noqa: BLE001
        return ""


def _gpu():
    """the NVIDIA card REALLY works for the footage step - the PC the 2-lane 2x was measured on (the proxies-youtube skill): a card
    with its driver (studio.preflight.nvidia_name: no "(no driver)"), the picture checks on it - not forced onto the processor
    (RONA_GATE_DEVICE=cpu: studio.gate._device), and this process's own PyTorch load check when it ran one (the page's preflight
    before every job: a GPU kernel ran), else the GPU tool's kept verdict ON (tools/gpu_setup.py ensure -> .venv/gpu_state.json: a
    real kernel ran on THAT card, with the PyTorch installed now - the processor build put back since is another version) - and the
    clip cuts on its encoder (studio.enc.order() has NVENC: not off by RONA_NO_NVENC / RONA_HWENC, and its test did not fail this
    boot - not tested yet counts as on, as the cuts take it). Files only: never a card test, never PyTorch loaded -> bool (unknown =
    False: never more than was measured)"""
    try:
        from studio import enc, preflight as PF
        name = str(PF.nvidia_name() or "").strip()
        if not name or name.endswith("(no driver)") or NP._get("RONA_GATE_DEVICE").strip().lower() == "cpu":
            return False
        ti = PF._TORCH_INFO
        if ti:
            cuda = bool(ti[1] and (ti[2] if len(ti) > 2 else ti[1]))
        else:
            st = PF._gpu_state() or {}
            cuda = (st.get("verdict") == "on" and str(st.get("card") or "").replace(" (no driver)", "").strip() == name
                    and bool(st.get("torch")) and st.get("torch") == _torch_ver())
        return bool(cuda) and "nvenc" in enc.order() and enc._cached("nvenc") is not False
    except Exception:                                                   # noqa: BLE001
        return False


_SHOT_LEN = re.compile(r"""["']shot_len["']\s*:\s*["']\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*["']""")
_SIBLING = re.compile(r"""["']([A-Za-z0-9_.-]+)["']\s*,\s*["']theme[.]py["']""")      # os.path.join(<the packs>, "<id>", "theme.py")
_SPREAD = re.compile(r"(?:[*][*]\s*|\bdict[(]\s*)[A-Za-z_]\w*\s*[.]\s*STYLE\b")      # {**AD.STYLE, ...} / dict(AD.STYLE, ...)
_NOT_LISTED = ("headcast", "shortstyle", "stickman", "doc3d")       # looks that live in their own studio, never in the style catalog


def _mid(lo, hi):
    """ST._shot_s's own rule on a shot_len "lo-hi": its middle when 0 < lo <= hi, else None"""
    lo, hi = float(lo), float(hi)
    return (lo + hi) / 2.0 if 0 < lo <= hi else None


def _listed(style):
    """a member's own style / a style pack / an add-on is in the style catalog - the rule of studio.user_styles.entries() (and
    requests()) on its request.json, read as data: finished ("ready"), not hidden (a pack other styles build on: footy_crt,
    footy_narrative, footy_punch), not a niche study, not a Head Cast / Shorts Studio / Stickman / 3D Doc look. Not listed: the
    ESTIMATE and the planner (studio.styles.get) never see it - they count a typical 6 s, and so does the tip"""
    from studio import user_styles as US
    try:
        with open(US.path(str(style), "request.json"), encoding="utf-8") as fh:
            r = json.load(fh)
    except (OSError, ValueError):
        return False
    return (isinstance(r, dict) and r.get("status") == "ready" and not r.get("hidden") and "niche_study" not in r
            and not r.get("headcast") and r.get("format") not in _NOT_LISTED
            and not any(isinstance(r.get(k), dict) for k in ("shortstyle", "stickman", "doc3d")))


def _shot_s(style):
    """the style's shot length for the tip, as app.status's ESTIMATE reads it (ST._shot_s on studio.styles.get: the middle of its
    shot_len, else a typical 6 s) -> (seconds, known) - but never by loading the whole style catalog for it: studio.styles.available()
    imports studio.motion, ~4-30 s in a fresh process (a console start, Autopilot's first run after a studio start), and a video's
    start never waits for a tip. Loaded in this process already: ST._shot_s itself; else the built-in catalog's own entry
    (studio.styles.STYLES, by ST._shot_s's rule), else a member's own (reaped) style, a style pack's or an add-on's when the
    catalog lists it (_listed: its request.json - a hidden pack, an unfinished reap or a Head Cast / Shorts look is a typical 6 s
    there, as the ESTIMATE and the planner count it): its theme.py READ AS TEXT (studio.user_styles.path(id, "theme.py"), never
    imported) - its STYLE's own "shot_len": "lo-hi", else, for a theme that takes a sibling pack's STYLE (Archive Desk+:
    {**AD.STYLE, ...} from "archive_desk", "theme.py"), that theme's - one level. Unreadable (no such entry, any other way of
    building STYLE), or a private house style of this PC (studio/motion_*.py: never read here): a typical 6 s, known False - the
    line then says so, as the ESTIMATE does. The selftest compares every style and pack with the real ESTIMATE (H)"""
    ST = _status()
    if not style or "studio.motion" in sys.modules:
        return tuple(ST._shot_s(style))
    from studio import styles as S
    st = next((s for s in S.STYLES if s.get("id") == style), None)
    if st is not None:
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", str(st.get("shot_len") or ""))
        v = _mid(*m.groups()) if m else None
        return (v, True) if v else (6.0, False)
    try:
        from studio import user_styles as US
        if not _listed(style):
            return 6.0, False
        p = US.path(str(style), "theme.py")
        with open(p, encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
        m = _SHOT_LEN.search(txt)
        sib = None if m else _SIBLING.search(txt)
        if sib and _SPREAD.search(txt):                                 # (its STYLE is a sibling pack's: that theme's own length)
            q = os.path.join(os.path.dirname(os.path.dirname(p)), sib.group(1), "theme.py")
            with open(q if os.path.isfile(q) else US.path(sib.group(1), "theme.py"), encoding="utf-8", errors="replace") as fh:
                m = _SHOT_LEN.search(fh.read())
        v = _mid(*m.groups()) if m else None
        if v:
            return v, True
    except Exception:                                                   # noqa: BLE001 - unreadable: a typical shot, said so
        pass
    return 6.0, False


def tip(secs=None, style=None):
    """the no-proxy line's numbers for one video -> {"lanes": 2, "saves": the minutes 2 download lanes would save | None} + when known
    "secs", "shots" (its length / the style's shot length: app.status's ESTIMATE rule - _shot_s; "shot_s", and "typical" True when
    the style's own length is not known here: a typical 6 s), "pace" (minutes a shot on ONE lane: this PC's last 5 finished footage
    runs; nothing measured on a PC without an NVIDIA card: its 1 minute a shot), "runs" (0 = that rule), "nvidia" (a card named),
    "gpu" (it really works: _gpu), "gain" (2 lanes' measured speed-up: 2x only on such a "gpu" PC, else the low end of 1.3-1.6x - a
    card without its driver or with the processor PyTorch too), "footage" (minutes on one lane); "why" ("length" / "pace") when
    there is no number - an unknown length, or an NVIDIA PC with nothing measured yet ("balance": at_start took the number out -
    _balanced). Never a made-up number"""
    out = {"lanes": LANES_TIP, "saves": None}
    try:
        secs = float(secs or 0)
        if secs <= 0:
            return dict(out, why="length")
        ST = _status()
        shot_s, known = _shot_s(style)
        pace, runs = ST._pace()
        nv = bool(ST._nvidia())
        if pace is None and not nv:
            pace = ST.NO_GPU_MIN
        if pace is None:
            return dict(out, why="pace")
        gpu = nv and _gpu()
        shots = max(1, round(secs / shot_s))
        foot = shots * float(pace)
        out.update(secs=round(secs), shots=shots, shot_s=round(float(shot_s), 2), typical=not known, pace=round(float(pace), 2),
                   runs=int(runs or 0), nvidia=nv, gpu=gpu, gain=GAIN[gpu], footage=round(foot, 1),
                   saves=round(foot * (1 - 1 / GAIN[gpu]), 1))
    except Exception:                                                   # noqa: BLE001 - no number rather than a wrong one
        return {"lanes": LANES_TIP, "saves": None, "why": "error"}
    return out


def tip_line(tp):
    """the console's LANES TIP line for a video on a PC with no download proxy (app.status start): Claude says it in ONE line and goes
    on - the video never waits for it"""
    tp = tp if isinstance(tp, dict) else {}
    n = tp.get("lanes") or LANES_TIP
    if tp.get("saves"):
        src = (f"this PC's last {tp['runs']} video{'s' if tp['runs'] != 1 else ''}" if tp.get("runs") else
               "about 1 minute a shot without an NVIDIA card - nothing measured on this PC yet")
        typ = (f"; a typical {float(tp.get('shot_s') or 6):g} s shot - the style's own length is not known here"
               if tp.get("typical") else "")
        what = (f"this video's footage takes about {_hm(tp['footage'])} here ({tp['shots']} shots x {tp['pace']:.1f} min a shot, "
                f"{src}{typ}); {n} download lanes would save about {_hm(tp['saves'])} of it")
    else:                                                               # (no number: its reason, truly - "error" / none gives no reason)
        how = {"pace": "nothing measured on this PC yet",
               "balance": "its clips and photos are balanced for this PC, and no 2-lane time is measured for that mix yet",
               "length": "this video's length is not known yet"}.get(tp.get("why"))
        what = f"more download lanes make the footage step faster ({how + ' to say how much' if how else 'how much is not known here'})"
    return (f"LANES TIP: no download proxy on this PC - {what}. Tell the member in ONE line, then go on with the video (it never "
            'waits for this): they can say "set up my proxy lanes" (the proxies-youtube skill). This line IS the speed offer of this '
            f"video (the suggestions' {ADVICE}): never make it a second time for it (a blocked home IP is still said when it "
            f"happens), and when they answer, record it - python -m studio.suggest said {ADVICE} yes | no (their no ends this line for "
            "good).")


def tip_log(tp):
    """the same for the member (job.log, Autopilot's run log): what 2 download lanes would save on this video, and the words for Claude"""
    tp = tp if isinstance(tp, dict) else {}
    if tp.get("saves"):
        return (f"no download proxy on this PC: {tp.get('lanes') or LANES_TIP} download lanes would save about {_hm(tp['saves'])} of "
                f"this video's footage (about {_hm(tp['footage'])} here) - tell Claude: set up my proxy lanes")
    return "no download proxy on this PC: more download lanes would make this video's footage faster - tell Claude: set up my proxy lanes"


def _failed_head(bad, nn, test="last lane test"):
    """'Proxy 2 failed its last lane test (16:54' - or, every proxy failed (nn: _none), 'none of your download proxies passed their
    last lane test (Proxies 1 and 2, 16:54' (their own true line: never "the download lanes that still work" then)"""
    boxes, at = [b["line"] for b in bad], max(b["at"] for b in bad)
    if nn:
        return f"none of your download proxies passed their {test} ({_words(boxes)}, {_hhmm(at)}"
    return f"{_words(boxes)} failed {'its' if len(boxes) == 1 else 'their'} {test} ({_hhmm(at)}"


def failed_line(bad, started=False, ls=None):
    """the console's LANE TEST line when a video starts while download proxies failed their last test: not a stop - Claude says it in
    ONE line and goes on. Every proxy failed (_none): what that means for this video's footage, truly (GOES_ON)"""
    nn = _none(bad, ls)
    first = next((b["verdict"] for b in bad if b.get("verdict")), "")
    return (f"LANE TEST: {_failed_head(bad, nn)}" + (f": {first[:140]}" if first else "") + f") - not a stop: the video goes on, "
            f"{GOES_ON[nn]}. Tell the member in ONE line: each failed box under Download proxies (at the top of HOME) says what fixes "
            "it, then Test all - the bell and the card clear by themselves once they pass (the proxies-youtube skill)."
            + (" A new test of the lanes runs in the background now." if started else ""))


def failed_log(bad, ls=None):
    """the same for the member (job.log, Autopilot's run log) -> its TWO lines: what failed and what that means for the video, then
    what fixes it - each under Autopilot's 300-character log line with all 10 lanes named (studio.autopilot _log cuts there)"""
    nn = _none(bad, ls)
    return [f"{_failed_head(bad, nn, 'last test')}) - the video goes on, {GOES_ON[nn]}",
            "each failed box under Download proxies (at the top of HOME) says what fixes it - then press Test all"]


def at_start(why, job=None, secs=None, style=None):
    """a long video starts (its voice-over comes next): the saved download proxies are tested in the background (start - only with
    its switch on: locked()) - or, with none at all, this video's no-proxy tip -> {"lines": [the console's lines], "log": [the
    member's lines: job.log, Autopilot's run log], "tip": the tip | None, "started": a test started now}. The tip is said once a
    video: a request that has one already (a resume, a 2nd start) gets its numbers refreshed quietly, no line - no number once THE
    BALANCE decides its mix, an older one never kept (_balanced: job None = Autopilot's run start, its switch). ONE story with the
    suggestions (_quiet): nothing at all after the member's no to more lanes; a request whose own BEFORE YOU PLAN question offered
    them gets no console line - Claude never makes the offer twice for one video - but its log line and its numbers (+ "asked":
    True, kept in job.json "lanes_tip": its card, and no more_lanes question at its finish either). Never raises, never waits for
    the test: the video is never held. Nothing when off here or for a request not in the making / with no footage step ahead (job:
    _skip)"""
    out = {"lines": [], "log": [], "tip": None, "started": False}
    try:
        if _off() or (job is not None and _skip(job)):
            return out
        ls = _proxy_lanes()
        if not ls:
            old = (job or {}).get("lanes_tip")
            why_not = _quiet(job)
            if why_not == "no":                                         # the member's no to more lanes: nothing, anywhere
                return out
            tp = tip(secs, style)
            if tp.get("saves") and _balanced(job, style):               # THE BALANCE's own mix: no 2-lane number measured for it
                tp = {"lanes": LANES_TIP, "saves": None, "why": "balance"}
            if isinstance(old, dict):                                   # said already: its card keeps the line (numbers refreshed;
                #                                                         an old number never once THE BALANCE decides the mix - a
                #                                                         fresh tip that only lacks the length keeps the old one)
                keep = tp if tp.get("saves") or tp.get("why") == "balance" or not old.get("saves") else old
                out["tip"] = dict(keep, asked=True) if old.get("asked") else keep
                return out
            if why_not == "asked":                                      # its BEFORE YOU PLAN question offered it: no console line
                out.update(tip=dict(tp, asked=True), log=[tip_log(tp)])
                return out
            out.update(tip=tp, lines=[tip_line(tp)], log=[tip_log(tp)])
            return out
        out["started"] = start(why)
        bad = failing(ls)
        if bad:
            out["lines"].append(failed_line(bad, out["started"], ls))
            out["log"].extend(failed_log(bad, ls))
        elif out["started"]:
            out["log"].append("the saved download proxies are tested in the background now - nothing waits for it")
    except Exception:                                                   # noqa: BLE001 - never stops a start
        pass
    return out


# ------------------------------------------------------------------ what the bell, the card and the chat say (files only)
def card(j=None):
    """the video card's one line: {"bad": [boxes], "at": the newest failure} while download proxies in use failed their last test
    (live: gone once they pass) - every one of them: + "none": True and "home" (the home internet is a lane too: _none - the page
    says none passed, idx.vids.lanes_none*) -, else - no proxy lane at all - {"tip": this video's no-proxy numbers} (j["lanes_tip"],
    kept when it started - also for one whose BEFORE YOU PLAN question offered more lanes: a card is no second offer in the chat);
    None: nothing to say, off here, a request not in the making / with no footage step ahead (_skip), or after the member's no to
    more lanes (_quiet - live: a card made before their no loses the line too). j None = Autopilot's making card (its runs carry
    their own tip: tip_off)"""
    try:
        if _off() or (j is not None and _skip(j)):
            return None
        ls = _proxy_lanes()
        if ls:
            bad = failing(ls)
            if not bad:
                return None
            out, nn = {"bad": [b["line"] for b in bad], "at": max(b["at"] for b in bad)}, _none(bad, ls)
            if nn:                                                      # (every proxy failed: the page says none passed)
                out.update(none=True, home=nn == "home")
            return out
        tp = (j or {}).get("lanes_tip")
        if not isinstance(tp, dict) or _quiet() == "no":
            return None
        return {"tip": tp}
    except Exception:                                                   # noqa: BLE001 - never breaks a card
        return None


def tip_off():
    """the no-proxy line is not shown on this PC (any more): off here, or the member's no to more lanes (_quiet). Autopilot's
    making card reads each run's own "lanes_tip" - studio.autopilot view takes it out of what the page gets. Never raises"""
    try:
        return bool(_off()) or _quiet() == "no"
    except Exception:                                                   # noqa: BLE001
        return False


def _bell_since(ids):
    """when this run of failures began - the bell item's id (.lanes/pretest_bell.json {ids, since}): the same lanes failing on, or
    fewer of them, keep it (read once, it stays read - a later failed test of the same lane never rings again); a lane that was not
    failing starts a new run (it rings again); nothing failing ends the run (the next failure rings). Strictly increasing: two runs
    never share an id"""
    rec = _read(BELL_NAME)
    old = set(rec.get("ids") or []) if isinstance(rec.get("ids"), list) else set()
    try:
        last = int(rec.get("since") or 0)
    except (TypeError, ValueError):
        last = 0
    if not ids:
        if old:
            _write(BELL_NAME, {"ids": [], "since": last})
        return None
    if old and ids <= old:
        if ids != old:
            _write(BELL_NAME, {"ids": sorted(ids), "since": last})
        return last
    since = max(int(time.time()), last + 1)
    _write(BELL_NAME, {"ids": sorted(ids), "since": since})
    return since


def bell():
    """the bell's item while download proxies in use failed their last test -> {id, kind "notice", why "failed", proxies (their
    boxes), at (the newest failure), title / text (English - bell.js says it in the member's language: bell.lanes_failed*; every
    proxy failed: + "none": True and "home" - bell.lanes_none*), url "/#proxies", cta} | None. Its id carries the start of this run
    of failures (_bell_since): it rings once, again when a lane newly fails; it goes by itself once they pass"""
    try:
        if _off():
            return None
        ls = _proxy_lanes()
        bad = failing(ls)
        since = _bell_since({b["id"] for b in bad})
        if not bad:
            return None
        boxes, at, nn = [b["line"] for b in bad], max(b["at"] for b in bad), _none(bad, ls)
        it = {"id": f"notice-lanes-failed-{since}", "kind": "notice", "why": "failed", "proxies": boxes, "at": at,
              "title": f"{_words(boxes)} failed {'its' if len(boxes) == 1 else 'their'} download proxy test",
              "text": ("Your videos don't wait for this: the voice-over goes on, and the footage uses the download lanes that still "
                       "work. Each failed box under Download proxies (at the top of HOME) says why and what fixes it - then press "
                       "Test all."),
              "url": "/#proxies", "cta": ""}
        if nn:                                                          # (every proxy failed: their own true words)
            then = (", and the footage may go through your own internet alone (slower) until one works again" if nn == "home" else
                    " - but until one passes again, the footage may wait for a fresh proxy login, or get photos, library clips and "
                    "cards instead of YouTube clips")
            it.update(none=True, home=nn == "home", title="None of your download proxies passed their test",
                      text=f"Your videos don't wait for this: the voice-over goes on{then}. Each failed box under Download proxies "
                           "(at the top of HOME) says why and what fixes it - then press Test all.")
        return it
    except Exception:                                                   # noqa: BLE001 - a broken check rings nothing
        return None


def status_line(j=None):
    """the chat's LANE TEST line ('' = nothing to say): app.status check <slug> (j = its request: nothing for one not in the making or
    with no footage step ahead), studio.autopilot status (a run in the making: its request from the render on)"""
    try:
        if _off() or (j is not None and _skip(j)):
            return ""
        ls = _proxy_lanes()
        if not ls:
            return ""
        bad, rn = failing(ls), running()
        if bad:
            nn = _none(bad, ls)                                         # (every proxy failed: their own true line - GOES_ON)
            first = next((b["verdict"] for b in bad if b.get("verdict")), "")
            more = "; a new test runs in the background now" if rn else ""
            return (f"LANE TEST: {_failed_head(bad, nn, 'last test')}" + (f": {first[:140]}" if first else "")
                    + f") - not a stop: the video goes on, {GOES_ON[nn]}; each failed box under Download proxies (at the top of HOME) "
                    f"says what fixes it, then Test all (the proxies-youtube skill){more}")
        if rn:
            return (f"LANE TEST: the saved download proxies are being tested in the background (since {_hhmm(rn.get('at'))}) - "
                    "nothing waits for it")
        return ""
    except Exception:                                                   # noqa: BLE001
        return ""


def status_lines():
    """`python -m studio.lanecheck status`: off or not, the lock (and what unlocks it), a run now, the last run, each proxy's last
    verdict, the LANE TEST line"""
    off = _off()
    if off:
        return [f"LANE TEST: off here ({off}) - no background test, no line"]
    ls = _proxy_lanes()
    if not ls:
        return ["LANE TEST: no download proxy saved - nothing to test ("
                + ("the member said no to more download lanes: a video's start says nothing about them" if _quiet() == "no" else
                   "a video's start says what 2 download lanes would save") + ")"]
    L, rn, lr = [], running(), last_run()
    if locked():
        L.append(f"LOCKED: the background lane test at a video's start is {UNLOCK}; a failed box is still said (the bell, the "
                 "card, the chat)")
    if rn:
        L.append(f"RUNNING: a lane test runs in the background (since {_hhmm(rn.get('at'))}, pid {rn.get('pid')})")
    if lr:
        L.append(f"LAST RUN: {_hhmm(lr.get('at'))} ({lr.get('why') or '?'}) - {_run_words(lr)}")
    tests, every = NP._tests_read(), NP.lanes(every=True)
    for l in ls:
        t, box = tests.get(l["id"]), NP.line_of(l["n"], every) or l["n"]
        if not isinstance(t, dict):
            L.append(f"Proxy {box}: not tested yet")
            continue
        L.append(f"Proxy {box}: " + ("works" if t.get("ok") else "FAILED") + f" ({_hhmm(t.get('at'))}"
                 + (", fresh - not asked again for now" if _fresh(t) else "") + ")"
                 + ("" if t.get("ok") else " - " + str(t.get("verdict") or "")[:200]))
    L.append(status_line() or "LANE TEST: nothing failing - nothing to say")
    return L


def main(a=None):
    a = list(sys.argv[1:] if a is None else a) or ["status"]
    if a[0] == "run":
        why = a[a.index("--why") + 1] if "--why" in a[:-1] else "by hand"
        rec = run(why, say=lambda s: NP.say("[lanes] " + s))
        if rec is not None:
            NP.say("[lanes] " + _run_words(rec))
            ln = status_line()
            if ln:
                NP.say("[lanes] " + ln)
        return 0
    if a[0] == "status":
        for ln in status_lines():
            print(ln)
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # (a verdict with an emoji never stops it on a cp1252 console)
    from studio import detach
    with detach.ending("studio.lanecheck"):          # its detached run ends right after its work (studio/detach.py, bug mwfjey50)
        sys.exit(main())
