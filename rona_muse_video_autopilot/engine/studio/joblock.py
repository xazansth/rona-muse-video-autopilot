# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Project lock: only ONE footage download per project at a time, and no re-plan while it runs.

Lesson from a member's log (2026-10-20, found by Mateusz Bartos): the agent re-ran the planner in the middle of the fetch, then
started a second fetch from 0 - finished downloads were thrown away, the video took an hour, and two fetches at once risk a
YouTube block. Now:
  - studio.fetch and studio.rushes download hold projects/<slug>/.fetch.lock (pid, what, started) while they work;
  - a second fetch / download, and every plan.json writer (planner, handplan, review fill, rushes place), refuses to start
    with a clear "WAIT" message while that lock is alive;
  - the lock is removed when the job ends (even on an error); a lock whose process is gone (crash, closed terminal) or older
    than 6 h is stale and ignored.

  python -m studio.joblock status <slug>      who holds the lock (or "free")
  python -m studio.joblock clear <slug>       remove a lock by hand (only when no download is running)
  python -m studio.joblock queue              which video sources footage now, which wait their turn (one at a time per PC)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys, time
from contextlib import contextmanager

STALE_H = 6


def _path(slug):
    return os.path.join("projects", slug, ".fetch.lock")


def _alive(pid):
    """is this process still running? (never os.kill(pid, 0) on Windows: there it TERMINATES the process)"""
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))                   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
        return bool(ok) and code.value == 259                        # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def holder(slug):
    """the live lock of this project ({pid, what, started}) or None (free / stale)"""
    p = _path(slug)
    try:
        info = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if time.time() - info.get("started", 0) > STALE_H * 3600 or not _alive(info.get("pid", -1)):
        return None
    return info


def _busy_msg(slug, info, doing):
    mins = (time.time() - info["started"]) / 60
    return (f"\n[lock] {info.get('what', 'a footage download')} is ALREADY RUNNING for {slug} (pid {info['pid']}, started {mins:.0f} min ago).\n"
            f"       WAIT for it to finish - do not {doing}. Its progress shows on the page / in projects/{slug}/progress.\n"
            f"       Plan once, run ONE fetch; never re-plan or start another fetch while one runs (finished downloads would be lost).\n"
            f"       Only if you are sure nothing is downloading: python -m studio.joblock clear {slug}")


@contextmanager
def hold(slug, what="footage download"):
    """with hold(slug, "fetch"): ...  - refuses (SystemExit) when another live process holds the project"""
    from studio import teamflag as _tf                                # Team mode: a video sent to the other PC (or received and
    _tf.guard(slug, what, os.path.dirname(_path(slug)))               # not started) refuses - one isfile on an unlinked PC
    info = holder(slug)
    if info and info.get("pid") != os.getpid():
        raise SystemExit(_busy_msg(slug, info, "start another fetch / download"))
    mine = not info                                                   # nested hold in the same process: keep the outer lock
    if mine:
        os.makedirs(os.path.dirname(_path(slug)), exist_ok=True)
        json.dump({"pid": os.getpid(), "what": what, "started": time.time()}, open(_path(slug), "w", encoding="utf-8"))
    try:
        yield
    finally:
        if mine:
            try:
                os.remove(_path(slug))
            except OSError:
                pass


def guard_plan(slug, doing="re-plan / overwrite plan.json", allow=()):
    """call before writing plan.json: refuses while ANOTHER process downloads footage for this project. allow = the holders
    ("what") that may go on meanwhile - only the planner agents pass ("rushes download",): a film download writes pool/ only,
    so the plan is written while the films download (the make-video skill: downloads while you write the plan); a fetch is never allowed"""
    from studio import teamflag as _tf                                # Team mode: every plan writer of a sent video refuses
    _tf.guard(slug, doing, os.path.dirname(_path(slug)))
    info = holder(slug)
    if info and info.get("pid") != os.getpid() and info.get("what") not in allow:
        raise SystemExit(_busy_msg(slug, info, doing))


# ------------------------------------------------------------------ one video sources footage at a time (the whole PC)
# Lesson (2026-10-31): two videos sourcing at once shared the same proxies - both ran slower, a lane got bot-checked and one video
# had to be stopped by hand. Now every studio.fetch run takes a TURN: a ticket in library/sourcing/<slug>.json; the oldest live
# ticket sources, the others wait (first come, first served) and say so. A video keeps its turn for a short grace after its fetch
# ends: the studio's AI check and the redo of bad shots are separate fetch runs, and a second video must not slip in between.
# A grace ends at once when the video's job moved on (review / build / render / done / stopped). RONA_SOURCING_QUEUE=0: off.
QDIR = os.path.join("library", "sourcing")
GRACE_JOB = 20 * 60          # its studio job is still in "Find footage" (AI check, redo of the flagged shots next)
GRACE_CLI = 3 * 60           # no running job (a console / CLI fetch): its redo run comes right after, or never
BEAT = 60.0                  # a sourcing video says "alive" this often; a ticket silent for BEAT_DEAD is a dead one (hung / pid reused)
BEAT_DEAD = 10 * 60
# Every read-decide-write of the line happens under ONE short OS lock (library/sourcing/.lock, held for milliseconds): two
# processes never both see themselves first, and a dead ticket is never removed while its owner rewrites it.


@contextmanager
def _qlock(wait=60.0):
    from studio.fslock import excl_open                    # (Windows: a lock file being deleted right now = held, waited for)
    os.makedirs(QDIR, exist_ok=True)
    lp, t0 = os.path.join(QDIR, ".lock"), time.time()
    while True:
        try:
            fd = excl_open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
            break
        except FileExistsError:
            try:                                   # a lock left by a killed process: older than 30 s (it is held for ms) or its pid gone
                with open(lp) as fh:
                    pid = int(fh.read().strip() or -1)
                if time.time() - os.path.getmtime(lp) > 30 or not _alive(pid) or time.time() - t0 > wait:
                    os.remove(lp); continue
            except (OSError, ValueError):
                pass
            time.sleep(0.05)
    try:
        yield
    finally:
        for i in range(40):                        # Windows: a waiter reading the lock's pid blocks the delete for a moment
            try:
                os.remove(lp)
                break
            except PermissionError:
                time.sleep(0.025)
            except OSError:
                break


def _tickets():
    out = []
    for f in (os.listdir(QDIR) if os.path.isdir(QDIR) else []):
        if f.endswith(".json"):
            try:
                with open(os.path.join(QDIR, f), encoding="utf-8") as fh:
                    t = json.load(fh)
                t["_f"] = os.path.join(QDIR, f)
                out.append(t)
            except (OSError, ValueError):
                pass
    return out


def _put(t):
    os.makedirs(QDIR, exist_ok=True)
    p = os.path.join(QDIR, t["slug"] + ".json")
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({k: v for k, v in t.items() if k != "_f"}, fh)
    for i in range(20):                            # Windows: a reader holding the ticket open blocks the rename briefly
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 19:
                raise
            time.sleep(0.05)


def _drop(t):
    try:
        os.remove(t["_f"])
    except OSError:
        pass


def _job_sourcing(slug):
    """is this project's studio job still in its footage stage? (None: no job.json)"""
    try:
        with open(os.path.join("projects", slug, "job.json"), encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        return None
    return j.get("status") in ("running", "queued") and j.get("stage") == "fetch"


def _live(t, now):
    """a ticket that still holds or waits for a turn (a dead one is removed - call under _qlock)"""
    if t.get("state") == "grace":
        js = _job_sourcing(t["slug"])
        ok = now < t.get("until", 0) and js is not False   # a job that moved on gives the turn back at once
        if ok and js is None:
            ok = now < t.get("ended", 0) + GRACE_CLI
    else:
        ok = _alive(t.get("pid", -1)) and now - t.get("beat", t.get("since", 0)) < BEAT_DEAD
    if not ok:
        _drop(t)
    return ok


def _line():
    now = time.time()
    return sorted((t for t in _tickets() if _live(t, now)), key=lambda t: (t.get("since", 0), t["slug"]))


def queue():
    """the live tickets, the one sourcing first"""
    with _qlock():
        return _line()


def _refresh_hold(slug):
    """a long wait in line never makes this fetch's project lock look stale (hold(): 6 h from 'started')"""
    p = _path(slug)
    try:
        with open(p, encoding="utf-8") as fh:
            info = json.load(fh)
        if info.get("pid") == os.getpid():
            info["started"] = time.time()
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(info, fh)
    except (OSError, ValueError):
        pass


def _holding(t):
    return t.get("turn") or t.get("state") == "grace"


@contextmanager
def sourcing_turn(slug, say=print, poll=5.0, every=60.0, grace=True):
    """with sourcing_turn(slug): ...  - waits until no other video sources footage on this PC, then holds the turn. grace=False: no
    redo comes after it (studio.ytdeps' yt-dlp swap) - the line moves on the moment it ends"""
    import threading
    me = {"slug": slug, "pid": os.getpid(), "state": "active", "turn": False}
    with _qlock():
        mine = next((t for t in _line() if t["slug"] == slug), None)
        me["since"] = mine["since"] if mine else time.time()     # its redo keeps its place in the line
        me["beat"] = time.time()
        _put(me)
    told, last_hold = 0.0, time.time()
    try:
        while True:
            with _qlock():
                me["beat"] = time.time()
                _put(me)                                   # alive while it waits (also puts back a ticket removed by hand)
                q = _line()
                others = [t for t in q if t["slug"] != slug]
                if q and q[0]["slug"] == slug and not any(_holding(t) for t in others):
                    me["turn"] = True
                    _put(me)
                    break
                head = next((t for t in others if _holding(t)), others[0] if others else None)
                ahead = len([t for t in others if (t.get("since", 0), t["slug"]) < (me["since"], slug) or _holding(t)])
            if time.time() - last_hold > BEAT:
                _refresh_hold(slug)
                last_hold = time.time()
            if head and time.time() - told >= every:
                say(f"[fetch] queued: {head['slug']} is sourcing footage - this video waits its turn"
                    f" ({max(ahead, 1)} ahead; one video at a time keeps the proxies safe)")
                told = time.time()
            time.sleep(poll)
        if told:
            say("[fetch] its turn: sourcing footage now")
        _refresh_hold(slug)
    except BaseException:
        try:
            with _qlock():
                _drop({"_f": os.path.join(QDIR, slug + ".json")})
        except Exception:
            pass
        raise
    stop = threading.Event()

    def beat():                                        # alive while it sources (a hung / killed fetch goes silent)
        while not stop.wait(BEAT):
            try:
                with _qlock():
                    me["beat"] = time.time()
                    _put(me)
                _refresh_hold(slug)
            except Exception:
                pass
    bt = threading.Thread(target=beat, daemon=True, name=f"sourcing-beat-{slug}")
    bt.start()
    try:
        yield
    finally:
        stop.set()
        bt.join(timeout=70)                            # its last beat never lands after the grace below
        try:                                           # bookkeeping never fails a fetch that worked
            with _qlock():
                now = time.time()
                if grace:
                    _put(dict(me, state="grace", ended=now, until=now + GRACE_JOB, beat=now))
                else:
                    _drop({"_f": os.path.join(QDIR, slug + ".json")})
        except Exception as e:
            say(f"[fetch] note: could not keep this video's turn for its redo ({e})")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "queue":
        q = queue()
        print("\n".join(f"{'sourcing' if i == 0 else f'waiting #{i}'}: {t['slug']} ({t.get('state')}, since "
                        f"{(time.time() - t['since']) / 60:.0f} min in line)" for i, t in enumerate(q)) or "free")
        sys.exit(0)
    if len(sys.argv) < 3 or sys.argv[1] not in ("status", "clear"):
        sys.exit(__doc__)
    if sys.argv[1] == "status":
        h = holder(sys.argv[2])
        print("free" if not h else f"held by pid {h['pid']} ({h.get('what')}), {(time.time() - h['started']) / 60:.0f} min")
    else:
        try:
            os.remove(_path(sys.argv[2])); print("lock removed")
        except OSError:
            print("no lock")
