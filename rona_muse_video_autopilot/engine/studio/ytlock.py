# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ONE YouTube session on this PC at a time, served FIRST COME FIRST SERVED.

Every YouTube call (search, flat lists, downloads: studio.shorts find / search / source / reverse, studio.scripter, the Niche Finder,
research/ytlock.py) holds research/.yt.lock; two sessions at once (or bursts) get the PC blocked by YouTube ("not a bot").
The lock alone let a waiter that polled at the right moment jump the queue (a `reverse` waited 80 min behind later arrivals), so
waiters now take a numbered ticket in research/.yt.queue/ and only the OLDEST live ticket may take the lock.

  with YtLock():  ...          (re-entrant in one process; touch() on long holds; released 8 s after the block ends)
  with YtLock(what="..."):     a DOWNLOAD (plain words): the Autopilot tracker pauses while it holds the lock (lookups leave it out)
  with downloading("..."):     a download job's whole run, also between its items and when it takes no lock (research/.yt.downloads/)
  python -m studio.ytlock status        who holds the lock + the queue
  python -m studio.ytlock clear         remove a stale lock / dead tickets (only when nothing is downloading)
RONA_NO_YT_LOCK=1 skips it. Same file protocol as before (O_EXCL create with our pid, stale after 300 s), so an old copy of a tool
that does not queue still never runs at the same time as us.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, os, re, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = os.path.join(ROOT, "research", ".yt.lock")
QUEUE = os.path.join(ROOT, "research", ".yt.queue")
DL_DIR = os.path.join(ROOT, "research", ".yt.downloads")    # dl-*.json = a download job running now (downloading()); last.json = the last one ended
DL_STALE = 6 * 3600         # a download mark this old is a crashed job's (its pid may have been reused)
# console commands that DOWNLOAD from YouTube while they hold the lock (their gaps between items: last.json + the tracker's cooldown)
DL_ARGV = re.compile(r"studio[./\\]?(shorts\s+(source|reverse|auto|commons)|rushes\s+download|fetch(\.py)?\s|reapchannel\s+(fetch|all|pick)|"
                     r"linkdl|sounddesign\s+fetch|voices\s+add|nichefinder\s+clone)|app[./\\]?(podcast\s+fetch|reaper\s+(fetch|own|analyze))", re.I)
STALE_LOCK = 300            # s without a touch -> the holder crashed
STALE_TICKET = 3 * 3600     # a ticket this old is abandoned even if its pid was reused
GAP = 8                     # s between two YouTube sessions
_TL = threading.local()                                          # re-entrant per THREAD (another thread in this process queues normally)


def _depth_get():
    return getattr(_TL, "d", 0)


def _depth_add(n):
    _TL.d = _depth_get() + n


def _alive(pid):
    try:
        from studio.joblock import _alive as a                 # Windows-safe (os.kill(pid, 0) would TERMINATE the process there)
        return a(pid)
    except Exception:
        try:
            os.kill(int(pid), 0); return True
        except Exception:
            return False


def _tickets():
    try:
        names = sorted(os.listdir(QUEUE))
    except OSError:
        return []
    live = []
    for n in names:
        p = os.path.join(QUEUE, n)
        try:
            pid = int(n.split("-")[1].split(".")[0])
            if time.time() - os.path.getmtime(p) > STALE_TICKET or not _alive(pid):
                os.remove(p); continue
        except (OSError, ValueError, IndexError):
            continue
        live.append(n)
    return live


def _own_gap():
    """the lock is ours: this process's previous YouTube call, in its GAP-second pause before it lets go - no other job"""
    try:
        return open(LOCK).read().strip() == str(os.getpid())
    except OSError:
        return False


def _lock_stale():
    try:
        if time.time() - os.path.getmtime(LOCK) > STALE_LOCK:
            return True
        pid = open(LOCK).read().strip()
        return bool(pid) and pid.isdigit() and int(pid) != os.getpid() and not _alive(pid)
    except OSError:
        return False


def _argv():
    """this process's command: python -m studio.shorts source x -> "studio.shorts source x" (the studio page: "app.server ...")"""
    mod = getattr(sys.modules.get("__main__"), "__spec__", None)
    head = mod.name if mod is not None and getattr(mod, "name", None) else os.path.basename(sys.argv[0] if sys.argv else "")
    return " ".join([head] + [str(x) for x in sys.argv[1:3]])[:200]


def _say_who(what=None):
    """research/.yt.lock.json = {pid, argv, since, what}: WHICH command holds the lock and, for a download, what it downloads (the
    Autopilot tracker pauses while it is a download - studio/aptrack.py); the lock file itself stays the pid only (old copies of tools
    read it)"""
    try:
        tmp = LOCK + f".{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "argv": _argv(), "since": time.time(), "what": what or None}, f)
        os.replace(tmp, LOCK + ".json")
    except Exception:
        pass


def holder():
    """who holds the YouTube lock right now: research/.yt.lock.json {pid, argv, since, what} while the lock is held and not stale,
    else None (the Channel Analyzer's card says what it waits for: "Waiting for the YouTube queue: <what>")"""
    try:
        if not os.path.exists(LOCK) or _lock_stale():
            return None
        with open(LOCK + ".json", encoding="utf-8") as f:
            info = json.load(f) or {}
        with open(LOCK, encoding="utf-8") as f:
            pid = f.read().strip()
        return info if str(info.get("pid") or "") == pid else None
    except (OSError, ValueError):
        return None


def is_download(what=None, argv=None):
    """a YouTube DOWNLOAD (the tracker pauses for it): a holder that said what it downloads, or a download command (DL_ARGV)"""
    return bool(what) or bool(DL_ARGV.search(str(argv if argv is not None else _argv())))


def _ended(what):
    """research/.yt.downloads/last.json = the last download that ended on this PC (the tracker's cooldown starts there)"""
    try:
        os.makedirs(DL_DIR, exist_ok=True)
        tmp = os.path.join(DL_DIR, f"last.{os.getpid()}.{threading.get_ident() % 100000}.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"what": str(what or "a YouTube download")[:120], "at": time.time(), "pid": os.getpid()}, f)
        os.replace(tmp, os.path.join(DL_DIR, "last.json"))
    except Exception:
        pass


def last_download():
    """{what, at} of the last YouTube download that ended on this PC, or {}"""
    try:
        with open(os.path.join(DL_DIR, "last.json"), encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


@contextlib.contextmanager
def downloading(what, team=True):
    """with downloading('the clip download for "x"'): a YouTube download job runs (its WHOLE run: also between its items, and when it
    takes no YouTube lock) -> research/.yt.downloads/dl-<pid>-<n>.json while it runs, last.json when it ends. The Autopilot tracker
    reads no YouTube while one is alive (studio/aptrack.py sourcing()); a crashed job's mark is ignored (dead pid / DL_STALE).
    Team mode: the job holds the team's YouTube turn for its whole run (2 linked PCs never download from YouTube at once - one
    os.path.isfile on an unlinked PC; team=False: a download of another site, no YouTube in it)."""
    p = os.path.join(DL_DIR, f"dl-{os.getpid()}-{threading.get_ident() % 100000}-{time.time_ns() % 10 ** 12}.json")
    try:
        os.makedirs(DL_DIR, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "what": str(what)[:120], "since": time.time()}, f)
    except OSError:
        p = None
    try:
        if team:
            from studio import teamflag
            with teamflag.yt_turn(None, str(what)[:120]):
                yield
        else:
            yield
    finally:
        if p:
            try:
                os.remove(p)
            except OSError:
                pass
        _ended(what)


def downloads():
    """the download marks of live jobs: [{pid, what, since}] (files only; a dead / stale mark is left out and removed)"""
    out = []
    try:
        names = os.listdir(DL_DIR)
    except OSError:
        return out
    for n in names:
        if not (n.startswith("dl-") and n.endswith(".json")):
            continue
        p = os.path.join(DL_DIR, n)
        try:
            with open(p, encoding="utf-8") as f:
                info = json.load(f)
        except (OSError, ValueError):
            continue
        if info.get("pid") and _alive(info["pid"]) and time.time() - (info.get("since") or 0) < DL_STALE:
            out.append(info)
        else:
            try:
                os.remove(p)                                   # left by a job that crashed
            except OSError:
                pass
    return out


class Busy(TimeoutError):
    """YtLock(wait=s): the PC's YouTube queue did not come free within s seconds - nothing was asked, our ticket is gone"""


class YtLock:
    def __init__(self, what=None, wait=None):
        self.what = what                               # a DOWNLOAD in plain words (the tracker pauses); None = a lookup
        self.wait = wait                               # None = wait as long as it takes (every caller of before); s = give up after
        #                                                that long with Busy - a check that may skip itself (studio.netproxy
        #                                                login_check: a Podcast / Stream download holds the lock for a whole episode)

    def __enter__(self):
        self.held = False
        if os.environ.get("RONA_NO_YT_LOCK") or _depth_get():
            _depth_add(1)
            return self
        os.makedirs(QUEUE, exist_ok=True)
        me = f"{time.time_ns():020d}-{os.getpid()}-{threading.get_ident() % 100000}.t"
        mine = os.path.join(QUEUE, me)
        open(mine, "w").close()
        said, last_touch, t0 = -1, time.time(), time.time()
        try:
            while True:
                q = _tickets()
                if me not in q:                                    # our ticket vanished (cleared by hand): take a new place at the end
                    open(mine, "w").close(); q = _tickets()
                if q and q[0] == me:
                    try:
                        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                        os.write(fd, str(os.getpid()).encode()); os.close(fd)
                        break
                    except (FileExistsError, PermissionError):
                        if _lock_stale():
                            try:
                                os.remove(LOCK)
                            except OSError:
                                pass
                            continue
                if self.wait is not None and time.time() - t0 > self.wait:   # (the finally below removes our ticket)
                    raise Busy("another YouTube job holds this PC's YouTube queue")
                ahead = q.index(me) if me in q else 0
                if ahead != said and not (ahead == 0 and _own_gap()):   # (2026-11-16, the live test: 8 x "another YouTube job"
                    print(f"[yt] another YouTube job is running on this PC - waiting ({ahead} ahead of us in the queue)", flush=True)
                    said = ahead                                       # for our OWN 8-s pause between two calls - never said)
                if time.time() - last_touch > 600:                 # keep our ticket fresh on very long waits
                    try:
                        os.utime(mine)
                    except OSError:
                        pass
                    last_touch = time.time()
                time.sleep(2)
        finally:
            try:
                os.remove(mine)
            except OSError:
                pass
        _depth_add(1)
        self.held = True
        _say_who(self.what)
        return self

    def touch(self):
        """long sessions (find ~2 min, big downloads) keep the lock fresh so nobody takes it for stale. Team mode: a download
        that holds the team's YouTube turn checks its fence here too (no IO unless this process holds a turn; fenced / lost: it
        pauses here until the turn is this PC's again)"""
        try:
            os.utime(LOCK)
        except OSError:
            pass
        from studio import teamflag
        if teamflag.HELD:
            teamflag.yt_check()

    def __exit__(self, *a):
        _depth_add(-1)
        if not self.held:
            return
        if is_download(self.what):                        # the tracker's cooldown starts when a download lets go of the lock
            _ended(self.what or _argv())

        def rel():
            time.sleep(GAP)
            try:
                if open(LOCK).read().strip() == str(os.getpid()):
                    os.remove(LOCK)
                    os.remove(LOCK + ".json")
            except OSError:
                pass
        threading.Thread(target=rel, daemon=False).start()     # non-daemon: the process waits for it before exiting (no stale lock)


def status():
    try:
        print(f"lock: held by pid {open(LOCK).read().strip()} for {time.time() - os.path.getmtime(LOCK):.0f} s"
              + (" (STALE)" if _lock_stale() else ""))
    except OSError:
        print("lock: free")
    q = _tickets()
    print(f"queue: {len(q)} waiting" + "".join(f"\n  {n}" for n in q))


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["status"])[0]
    if cmd == "clear":
        if os.path.exists(LOCK) and not _lock_stale():
            sys.exit("the lock is held by a live process - wait for it (python -m studio.ytlock status)")
        for p in (LOCK,):
            try:
                os.remove(p)
            except OSError:
                pass
        _tickets()
    status()
