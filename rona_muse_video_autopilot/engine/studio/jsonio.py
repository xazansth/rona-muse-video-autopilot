# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Files the studio page reads while a background thread - or another process - rewrites them (studio/jsonio.py).

The page polls the background jobs' files - library/gta6/state.json every 0.1-2 s: the pack download, the tagging, the news, every
Paste-a-link - while their threads rewrite them several times a second. A write is a temp file + os.replace, and on Windows
os.replace fails with PermissionError [WinError 5] while ANY other handle has the file open (the page's read of that moment); a read
in turn fails with PermissionError while a replace is under way. 2026-11-17, the verifier of 1f77e56: 1,008 failed state.json writes
in 3 s of polling, a link clip that landed ended as "error" on the page, and studio.gta6 read a refused read as "no jobs". The temp
name was <file>.<pid>.tmp - ONE name for every thread of a process (two threads writing at once wrote into one temp file: a broken
JSON, or a replace that found no temp file). And state.json is read-modify-written by the studio server's threads AND by the Claude
console's own jobs (cuefind take tags its clip, gameplay tag, pack download): with no lock between the processes the last writer won.

  write_json(path, obj, indent=1, ensure_ascii=False, **json_kw) -> path   a temp file next to it, unique per process + thread + call
  write_text(path, text, encoding="utf-8") -> path                         (written with `with open`, flushed), then replace(); the
                     folder is made; a write that fails removes its temp file and leaves the old file as it was
  replace(tmp, dst)  os.replace. Windows: a PermissionError (a reader holding dst open for a moment) is tried again after short
                     growing waits (REPLACE_WAITS, ~2 s in all), then the real error is raised - it names both files. Any other error
                     (a full disk, a folder that refuses the file) at once.
  read_json(path, default=None, strict=False)                                  the file's JSON / text, or default (missing, broken)
  read_text(path, default=None, strict=False, encoding="utf-8", errors="strict")   Windows: a refused read (a replace under way) is
                     read again after short waits (READ_WAITS, ~0.4 s in all), a broken one (half visible) HALF_TRIES times more.
                     strict = the read of a read-modify-write: a read that stays refused - or any other error but a missing file - is
                     raised, never the default (the write after it would put almost nothing over a file it could not read); a broken
                     file still gives the default (a broken state is replaced, never a stop)
  locked(path)       with locked(p) as L: one read-modify-write of p at a time - this process's threads queue on a lock per file, the
                     other processes on an OS lock of the file p + ".lock" (Windows msvcrt, elsewhere flock: the OS frees it when its
                     process ends - never a stuck lock, nothing to clean up). Re-entrant in one thread. L.held False = gone on without
                     it (a folder that cannot hold the lock file, or a wait past LOCK_WAIT s): nothing lost but that one write's safety
macOS / Linux: os.replace and every read exactly as before - one try, no waits (a PermissionError there is a real one); locked() and
strict reads work the same on every system. No import of studio.* (tools load this file by its path).
Check: python tools/jsonio_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import errno, itertools, json, os, threading, time

WINDOWS = os.name == "nt"                  # the waits (tests switch it off to check the macOS / Linux path)
_NT = os.name == "nt"                      # the OS lock's kind (always the real system)
REPLACE_WAITS = (0.001, 0.002, 0.003, 0.005, 0.008, 0.012, 0.02, 0.03, 0.05, 0.08, 0.12, 0.18, 0.25, 0.35, 0.45, 0.5)  # 2.06 s
READ_WAITS = (0.001, 0.002, 0.004, 0.008, 0.015, 0.03, 0.05, 0.08, 0.1, 0.12)                                        # 0.41 s
HALF_TRIES = 2
LOCK_WAIT = 10.0                           # s: a holder keeps it for milliseconds (up to ~2.5 s while its replace waits for readers)
_SEQ = itertools.count(1)
_sleep = time.sleep                        # (its own: a test that stubs time.sleep never turns these waits into instant failures)
_NONE = object()
_HELD = {errno.EACCES, errno.EAGAIN, getattr(errno, "EDEADLOCK", errno.EDEADLK), errno.EDEADLK}
if _NT:
    import msvcrt
else:
    import fcntl


def tmp_name(path):
    """the temp file of one write of path: next to it, unique per process, thread and call"""
    return f"{path}.{os.getpid()}.{threading.get_ident():x}.{next(_SEQ)}.tmp"


def replace(tmp, dst):
    """os.replace(tmp, dst); Windows: a PermissionError tried again for ~2 s, then raised as it is (both paths in it)"""
    if WINDOWS:
        for w in REPLACE_WAITS:
            try:
                os.replace(tmp, dst)
                return
            except PermissionError:
                _sleep(w)
    os.replace(tmp, dst)


def write_text(path, text, encoding="utf-8"):
    """text -> path through its own temp file + replace() -> path"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = tmp_name(path)
    try:
        with open(tmp, "w", encoding=encoding) as fh:
            fh.write(text)
            fh.flush()
        replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return path


def write_json(path, obj, indent=1, ensure_ascii=False, **kw):
    """obj as JSON -> path (write_text: the text is made first, so an object that cannot be written leaves no temp file)"""
    return write_text(path, json.dumps(obj, indent=indent, ensure_ascii=ensure_ascii, **kw))


def _read(path, strict, decode):
    """decode(the file's bytes) with the Windows tries -> its value, or _NONE (missing / refused / broken: the default)"""
    waits = READ_WAITS if WINDOWS else ()
    half = 0
    for i in range(len(waits) + 1):
        try:
            with open(path, "rb") as fh:                  # (read whole, closed, then decoded: the shortest hold of the file)
                data = fh.read()
        except FileNotFoundError:
            return _NONE
        except PermissionError:
            if i == len(waits) or os.path.isdir(path):    # (Windows refuses to open a folder: nothing to wait for)
                if strict:
                    raise
                return _NONE
        except OSError:
            if strict:
                raise
            return _NONE
        else:
            try:
                return decode(data)
            except ValueError:                            # (a broken / half-visible file - UnicodeDecodeError too)
                half += 1
                if not waits or half > HALF_TRIES or i == len(waits):
                    return _NONE
        _sleep(waits[i])
    return _NONE


def read_json(path, default=None, strict=False):
    v = _read(path, strict, json.loads)
    return default if v is _NONE else v


def read_text(path, default=None, strict=False, encoding="utf-8", errors="strict"):
    """the text as a text-mode read gives it (\\r\\n and \\r -> \\n)"""
    v = _read(path, strict, lambda b: b.decode(encoding, errors).replace("\r\n", "\n").replace("\r", "\n"))
    return default if v is _NONE else v


# ------------------------------------------------------------------------------------------------ one read-modify-write at a time
_GUARD = threading.Lock()
_FILES = {}                                # the lock file -> {"lock": this process's RLock, "depth", "fd": the OS lock's file}


def _os_lock(lp):
    """the OS lock of lp's byte 0 -> its fd, or None (no lock file can be used here, or still taken after LOCK_WAIT s)"""
    try:
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        fd = os.open(lp, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o666)
    except OSError:
        return None
    t0, k = time.monotonic(), 0
    while True:
        try:
            if _NT:
                os.lseek(fd, 0, 0)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError as e:
            if e.errno not in _HELD or time.monotonic() - t0 >= LOCK_WAIT:   # (no locks on this disk / waited long enough)
                try:
                    os.close(fd)
                except OSError:
                    pass
                return None
        _sleep(min(0.00025 * 2 ** k, 0.002))
        k = min(k + 1, 4)                                 # (capped: 2 ** 1024 overflows a float - an OverflowError after ~2.5 s of waiting)


def _os_unlock(fd):
    try:
        if _NT:
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass
    finally:
        try:
            os.close(fd)                                  # (closing frees it too)
        except OSError:
            pass


class locked:
    """with locked(path) as L: one read-modify-write of path at a time, across threads and processes (the module docstring)"""

    def __init__(self, path):
        self.lp = os.path.abspath(path) + ".lock"
        with _GUARD:
            self.f = _FILES.setdefault(os.path.normcase(self.lp), {"lock": threading.RLock(), "depth": 0, "fd": None})
        self.held = False

    def __enter__(self):
        f = self.f
        f["lock"].acquire()
        try:
            if f["depth"] == 0:
                f["fd"] = _os_lock(self.lp)
            f["depth"] += 1
        except BaseException:
            f["lock"].release()
            raise
        self.held = f["fd"] is not None
        return self

    def __exit__(self, *a):
        f = self.f
        try:
            f["depth"] -= 1
            if f["depth"] == 0 and f["fd"] is not None:
                fd, f["fd"] = f["fd"], None
                _os_unlock(fd)
        finally:
            f["lock"].release()
        return False
