# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The ONE way the studio makes, records, drops and sweeps a temp copy of a YouTube login file (security report 1, M-04).

yt-dlp rewrites its cookie file: a YoutubeDL object given a "cookiefile" writes its cookie jar back into that file when it closes.
So yt-dlp is never handed the member's own cookies.txt (nor a proxy lane's saved login in .lanes/): it gets a copy in the temp folder -
and such a copy opens the Google account without its password or 2FA (291 of them had piled up in the owner's %TEMP% in five weeks:
a new one before nearly every yt-dlp call, under names every tool shared, none ever removed). Every copy is made here, under a name of
its own, and recorded; it goes when the code that made it is done with it - always AFTER its YoutubeDL is closed, so the jar yt-dlp
writes back lands in the copy, which then goes:

  copy(src, tag)        a copy for ONE use -> its path (None: src is no file); the caller drops it once its YoutubeDL is closed
  held(src, tag)        the same as a with-block - open the YoutubeDL INSIDE it, the YoutubeDL closes first, then the copy goes:
                          with cookiecopy.held(ck, "x") as tmp, yt_dlp.YoutubeDL({**o, "cookiefile": tmp}) as y: ...
  mine(src, tag)        this thread's copy for a long session (studio.shorts' helper, scripter's lookups, a proxy lane's own login):
                        one per thread, tag and file, refreshed from the file on every call (a fresh export is used at once),
                        dropped when the thread ends - a run by hand keeps ONE copy until it exits - and at the thread's next
                        call once its login file is gone (the member removed that login: settle)
  shared(src, tag, key) one copy per key in this process (studio.fetch: one per lane for a whole run - yt-dlp's write-back carried
                        from call to call), until drop_tag(tag); the next call after that makes a fresh one
  guarded(opts)         yt-dlp options that name a cookie file this module did not make (the member's own cookies.txt) -> the
                        same options with a copy in its place; options that name one of its copies, or none: as they are
  drop(path)            remove one copy - never a file this module did not make (an unknown path: nothing happens) - also one that
                        went early (drop_src: its login was taken off mid-download) and that its YoutubeDL wrote back on closing
  drop_tag(tag)         every copy of that maker (studio.fetch at the end of its last run)
  drop_src(src)         every copy of that login file (studio.netproxy: a lane's own login was taken off or replaced)
  drop_all()            the atexit hook: whatever is still recorded (and a dropped copy a late YoutubeDL wrote back)
  sweep(folder)         the copies ended / killed runs left: once at the studio's start (app/server.py, then hourly while it
                        runs) and in `python -m studio.preflight` - and this process's own leftovers, tried again (_retry)

Names: rona_cookies_<tag>_<pid>_<start>_<thread>_<8 random hex>.txt (<start>: when the maker started - ms since 1970, base 36,
read once from the kernel: _stamp; a shared copy: thread 0) - every copy a new name, made with O_EXCL (a file or a link someone put
at that name first is never written into). The pid AND that start tell whose copy it is: the sweep keeps one only while the process
with that number started then (START_MATCH_S) - Windows hands a dead process's number to a new one within seconds, and that one
never keeps a crashed run's copy; a number that now belongs to a process this PC will not let us ask about: the copy goes once it
is older than this PC's last start, or was not written for UNASKED_MAX_S. A name without the start (this module's before
2026-12-02; a PC that does not say when a process started - macOS - makes no other) goes by the copy's date: once its number
belongs to a process that started after the copy was written (START_SLACK_S). Besides these, the sweep knows exactly the names the
studio's code made before this module (_OLD: with the maker's pid, the date's rule; _FIXED: one name every tool shared, gone once
older than MAX_AGE_S) - any other file of the temp folder, a link, a junction or a folder is never touched. A copy Windows keeps
open (another program still reads it) is never an error: it stays recorded and is tried again (_retry) before the next copy is
made (at most once a minute), by every sweep - the studio runs one every hour - and at exit; so is a dropped copy that a YoutubeDL
which closed late wrote back, and a thread's copy of a login file that is gone since. A copy that went while its YoutubeDL was still
open (the member took that login off mid-download) is written back when that YoutubeDL closes: its maker's own drop right after the
close removes it at once (drop; a thread's copy: its next call, or its end). A copy is owner-only on macOS / Linux (0600: the temp
folder can be every account's there); on Windows it has the rights of the per-user temp folder it is in. Never read-only.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import atexit
import collections
import contextlib
import os
import re
import secrets
import shutil
import stat
import sys
import threading
import time
import weakref

PREFIX = "rona_cookies_"
MAX_AGE_S = 6 * 3600            # the sweep: an older version's fixed name (_FIXED: no process in it) goes once it is older than this
START_MATCH_S = 2.0             # the sweep, a name with its maker's start: kept only while the process with that number started within
#                                 this of it (the maker itself - Windows gives the very same time; Linux's boot time can move a second)
START_SLACK_S = 120.0           # the sweep, a name WITHOUT its maker's start (_OLD; this module's before 2026-12-02): a copy
#                                 written up to this long before its pid's process started still counts as that process's (a clock
#                                 the PC set back a little never makes a running copy look like a dead run's)
UNASKED_MAX_S = 24 * 3600       # the sweep: a copy whose pid now belongs to a process this PC will not let us ask about (no start
#                                 time to compare) goes once it was not written for this long (_maker_runs)
EXIT_TRIES, EXIT_GAP_S = 3, 0.2  # at exit: a copy Windows keeps open is tried this many times, this far apart (then: the next sweep)
RETRY_GAP_S = 60.0              # a new copy tries this process's own leftovers again (_retry) at most this often; a sweep: always
_REPARSE = 0x400                # FILE_ATTRIBUTE_REPARSE_POINT (Windows: a link, a junction, a cloud placeholder)
_LOCK = threading.RLock()
_COPIES = {}                    # path -> {"tag", "src", "kind": "call" | "thread" | "shared", "live"}: a dropped copy's record goes
#                                 (its name to _GONE) - "live" False: a drop that could not remove it yet (_retry), or the exit's
_GONE = collections.deque(maxlen=2048)   # copies dropped (removed): one a YoutubeDL wrote back after its drop goes with the next
#                                          retry (_retry) and at exit too
_RETRIED = [0.0]                # time.monotonic() of the last _retry
_MINE = threading.local()       # .box: this thread's long-session copies (mine)
_SHARED = {}                    # (tag, key) -> the path of that key's copy (shared)
_TAG = re.compile(r"[a-z][a-z0-9]{0,15}")
_ME = {}                        # pid -> that process's start as its copies' names carry it ("": this PC does not say) - _stamp
_OURS = re.compile(r"^rona_cookies_[a-z][a-z0-9]{0,15}_(\d+)_(?:([0-9a-z]{1,13})_)?\d+_[0-9a-f]{8}\.txt$")   # this module's names:
#                                 the maker's pid and its start (base 36 - none in this module's names before 2026-12-02)
# the names the studio's code made before this module - with the maker's pid (the date's rule, as this module's without a start) ...
_OLD = re.compile(r"^rona_cookies_(?:(?:lane|fetch)_(\d+)(?:_.*|\.txt)?"     # security-1's (2026-11-22: netproxy, studio.fetch)
                  r"|test_(\d+)(?:_\d+_[0-9a-f]{6})?\.txt"                  # netproxy's lane test
                  r"|copy_(?:direct|px-[0-9a-f]{12})_(\d+)\.txt)$")         # studio.rushes' copy of a locked lane (its id)
# ... and the fixed names without one (gone once older than MAX_AGE_S): the one name scripter, shorts, voices, hookdoc and rushes
# shared, headcast's reference download, the Script Reaper's old training read, studio.linkdl's mkstemp names, tools/fetch_sections.py
_FIXED = re.compile(r"^(?:rona_cookies_(?:copy|ref|train)\.txt|rona_cookies_linkdl_[a-z0-9_]{8}\.txt|rona_ck_sec\.txt)$")


def _is_file(p):
    return isinstance(p, (str, os.PathLike)) and os.path.isfile(p)


def _tagged(tag):
    if not isinstance(tag, str) or not _TAG.fullmatch(tag):
        raise ValueError(f"cookiecopy: a tag is one short lowercase word, not {tag!r}")
    return tag


def _b36(n):
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        if not n:
            return s


def _stamp():
    """this process's start as its copies' names carry it: ms since 1970 in base 36, read once (at import; a forked child at its
    first copy) from the kernel - _started: Windows keeps the time it created the process, a later change of the PC's clock never
    moves it. "" when this PC does not say (macOS): the names then carry none, and the sweep goes by the copy's date"""
    pid = os.getpid()
    s = _ME.get(pid)
    if s is None:
        try:
            t = _started(pid)
            s = _b36(int(round(t * 1000))) if t and t > 0 else ""
        except Exception:                                               # noqa: BLE001 - (a name without it: the date's rule)
            s = ""
        _ME[pid] = s
    return s


def _path(tag, tid, hex8):
    import tempfile
    st = _stamp()
    return os.path.join(tempfile.gettempdir(), f"{PREFIX}{_tagged(tag)}_{os.getpid()}_{st + '_' if st else ''}{tid}_{hex8}.txt")


def _linked(p):
    """p is a link / junction / other reparse point (never written through, never swept through)"""
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & _REPARSE) \
        or bool(getattr(os.path, "isjunction", lambda _p: False)(p))


def _rm(p):
    """remove one file - on Windows a read-only one too (a copy made before this module kept a read-only cookies.txt's flag, and
    Windows refuses to delete such a file); a file another program holds open raises (PermissionError)"""
    try:
        os.remove(p)
    except PermissionError:
        if os.name != "nt" or _linked(p):
            raise
        os.chmod(p, 0o600)                                              # (Windows: clears the read-only flag, nothing else)
        os.remove(p)


def _write(src, path, new):
    """src's bytes -> path: 0600 - owner-only on macOS / Linux; on Windows that only keeps it writable (it has the temp folder's
    rights) - never read-only; new = the name must not exist yet (a file or a link planted there is never written through:
    FileExistsError); an existing copy (new=False) is rewritten only while it is a plain file - a link or a junction put at its
    name raises (FileExistsError). A copy that fails half-way is removed."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    if new:
        flags |= os.O_EXCL
    elif _linked(path):
        raise FileExistsError(f"cookiecopy: {os.path.basename(path)} is a link now - never written through")
    with open(src, "rb") as fi:
        fd = os.open(path, flags, 0o600)
        try:
            with os.fdopen(fd, "wb") as fo:
                shutil.copyfileobj(fi, fo)
        except BaseException:
            with contextlib.suppress(OSError):
                _rm(path)
            raise


def _record(path, src, tag, kind):
    with _LOCK:
        _COPIES[path] = {"tag": tag, "src": os.path.abspath(src), "kind": kind, "live": True}


def _forget(path, ours=True):
    """a copy that could not be made: its record goes when nothing of ours is left there (ours=False: a file this module did not
    make sits at that name - never recorded, never touched)"""
    with _LOCK:
        if not ours or not os.path.lexists(path):
            _COPIES.pop(path, None)
        elif path in _COPIES:
            _COPIES[path]["live"] = False                               # (still there: it goes at exit / with the next sweep)


def _new(src, tag, kind, tid=None):
    """a fresh copy under a new name of its own (recorded before it is written: an exit in between still removes it). First this
    process's own leftovers are tried again (_retry, at most every RETRY_GAP_S: a studio that runs for days never keeps one)"""
    _retry(RETRY_GAP_S)
    for _ in range(3):
        path = _path(tag, threading.get_ident() if tid is None else tid, secrets.token_hex(4))
        _record(path, src, tag, kind)
        try:
            _write(src, path, new=True)
            return path
        except FileExistsError:                                         # (that name is taken - never ours to touch): another one
            _forget(path, ours=False)
        except BaseException:
            _forget(path)
            raise
    raise FileExistsError(f"cookiecopy: no free name for a copy in {os.path.dirname(path)}")


def copy(src, tag="copy"):
    """a copy of the login file src for ONE use -> its path, recorded; None when src is no file. The caller drops it once its
    YoutubeDL is closed (drop / held); whatever is left goes at exit. A copy that cannot be made raises (as shutil.copy did)."""
    _tagged(tag)
    if not _is_file(src):
        return None
    return _new(src, tag, "call")


@contextlib.contextmanager
def held(src, tag="copy"):
    """copy() for one with-block: yields the copy's path (None: src is no file) and drops it when the block ends - open the
    YoutubeDL inside the block (`with held(ck, "x") as tmp, yt_dlp.YoutubeDL(...) as y:` closes the YoutubeDL first)"""
    path = copy(src, tag) if src else None
    try:
        yield path
    finally:
        drop(path)


class _Box:
    """one thread's long-session copies {(tag, file): path}: threading.local holds the box, so when the thread ends the box goes
    and its copies are dropped (the thread's YoutubeDL objects were closed in its own with-blocks before it ended)"""
    __slots__ = ("paths", "__weakref__")

    def __init__(self):
        self.paths = {}
        fin = weakref.finalize(self, _drop_paths, self.paths)
        fin.atexit = False                                              # (at exit: drop_all removes them)


def _drop_paths(paths):
    try:
        for p in list(paths.values()):
            drop(p)
    except BaseException:                                               # noqa: BLE001 - (interpreter shutdown: drop_all ran already)
        pass


def settle():
    """this thread's long-session copies (mine) of a login file that is gone - the member removed that login: deleted cookies.txt,
    took a proxy lane's own login off - are dropped now -> their paths. A member who removes a login expects it gone: mine() does
    this on every call, studio.netproxy.apply when the lane a call goes through has no login of its own (any more); the other
    threads' copies of it go with the next retry (_retry). Never raises."""
    out = []
    try:
        box = getattr(_MINE, "box", None)
        for key, path in (list(box.paths.items()) if box is not None else ()):
            with _LOCK:
                r = _COPIES.get(path)
            if not os.path.isfile(r["src"] if r else key[1]):           # (the file as it was named, not its lower-cased key)
                box.paths.pop(key, None)
                if drop(path):
                    out.append(path)
    except Exception:                                                   # noqa: BLE001 - a clean-up never breaks its caller
        pass
    return out


def mine(src, tag="copy"):
    """this thread's copy of src for a long session -> its path (None: src is no file): one per thread, tag and file, refreshed
    from src on every call, dropped when the thread ends (and at exit) - and once its login file is gone (settle: this thread's
    copies of a login the member removed go at its next call, whatever file that call asks for). A copy Windows keeps open
    cannot be refreshed: a new one takes its place (the old one goes with the next retry / at exit / with the next sweep)."""
    _tagged(tag)
    settle()
    if not _is_file(src):
        return None
    box = getattr(_MINE, "box", None)
    if box is None:
        box = _MINE.box = _Box()
    key = (tag, os.path.normcase(os.path.abspath(src)))
    path = box.paths.get(key)
    if path and made(path):
        try:
            _write(src, path, new=False)
            _record(path, src, tag, "thread")
            return path
        except OSError:
            drop(path)                                                  # (half-written: _write removed it; held open: recorded)
    elif path:                                                          # this thread's copy went early (drop_src: the lane's login was
        drop(path)                                                      # replaced while a YoutubeDL of it was open) - what that
    #                                                                     YoutubeDL wrote back on closing goes now, not at the next retry
    path = box.paths[key] = _new(src, tag, "thread")
    return path


def shared(src, tag, key=""):
    """one copy of src per (tag, key) in this process -> its path (None: src is no file): made once (a new name, thread 0 in it),
    then the same file on every call - yt-dlp's write-back carried from call to call - until drop_tag(tag); the next call after
    that (or once the copy is gone, or src is another file) makes a fresh one. A dropped copy goes like any other (drop): its
    record too - a write-back after the drop (a YoutubeDL that closes late) goes with the next retry (_retry) and at exit."""
    _tagged(tag)
    if not _is_file(src):
        return None
    with _LOCK:                                                         # (one maker: two threads of a run never get two copies)
        path = _SHARED.get((tag, key))
        r = _COPIES.get(path) if path else None
        if r and r["live"] and r["src"] == os.path.abspath(src) and os.path.isfile(path) and not _linked(path):
            return path
        path = _SHARED[(tag, key)] = _new(src, tag, "shared", tid=0)
        return path


@contextlib.contextmanager
def guarded(opts, tag="copy"):
    """yt-dlp options whose "cookiefile" is a file this module did not make (the member's own cookies.txt - a caller that reads
    its options again later keeps the file's own name in them) -> the same options with a copy of it in its place for this
    with-block (no such file any more: no cookie file at all - never a path yt-dlp would write a jar into), dropped when the
    block ends. Options that name one of this module's own live copies (a lane's login, from netproxy.apply) or no cookie file:
    as they are. Open the YoutubeDL inside the block. No caller has to say which file is the member's: whatever is not a copy
    gets one - yt-dlp is never handed an original because a caller left an argument out."""
    ck = opts.get("cookiefile")
    if isinstance(ck, os.PathLike):
        ck = os.fspath(ck)
    if not isinstance(ck, str) or not ck or made(ck):
        yield opts
        return
    with held(ck, tag) as cp:
        o = {k: v for k, v in opts.items() if k != "cookiefile"}
        if cp:
            o["cookiefile"] = cp
        yield o


def made(path):
    """this is a copy this module made in this process and has not dropped"""
    with _LOCK:
        r = _COPIES.get(path) if isinstance(path, str) else None
        return bool(r and r["live"])


def source(path):
    """the login file a live copy was made from (None: not a live copy of this module)"""
    with _LOCK:
        r = _COPIES.get(path) if isinstance(path, str) else None
        return r["src"] if r and r["live"] else None


def drop(path):
    """remove a copy this module made -> True once it is gone. Never a file it did not make (False, nothing touched). A copy
    Windows keeps open (another program still reads it) stays recorded: tried again with the next retry (_retry: before the next
    copy, at most once a minute, and by every sweep) and at exit, else the next sweep takes it. A copy that goes leaves no record
    behind, whatever its kind (a shared one's too: a process that runs for days never keeps one per copy it ever made) - its name
    is noted (_GONE): a write-back after the drop goes with the next retry and at exit. A copy that went EARLY - while a
    YoutubeDL was still open on it (drop_src: the member took that login off mid-download; settle / _retry: its login file is
    gone) - is written back when that YoutubeDL closes: its maker's own drop right after the close removes that file at once (its
    record is gone, the name is in _GONE: this process made it), never a link put there - it waited for the next retry (up to an
    hour in a studio left open). Never raises."""
    if not isinstance(path, str) or not path:
        return False
    with _LOCK:
        r = _COPIES.get(path)
        if r is None:
            if path in _GONE and os.path.lexists(path) and not _linked(path):
                try:                                                    # (dropped early, written back since by its YoutubeDL)
                    _rm(path)
                    return True
                except OSError:                                         # (held open: the next retry)
                    return False
            return False
        if _linked(path):                                               # a link put at a copy's name: never ours to remove (nor
            r["live"] = False                                           # what it points to)
            return False
        try:
            _rm(path)
        except FileNotFoundError:
            pass
        except OSError:
            r["live"] = False
            return False
        del _COPIES[path]                                               # (every kind - shared() makes a fresh copy on its next call)
        _GONE.append(path)
        return True


def drop_tag(tag):
    """every copy of that maker goes (drop) -> the paths removed"""
    with _LOCK:
        paths = [p for p, r in list(_COPIES.items()) if r["tag"] == tag]
    return [p for p in paths if drop(p)]


def drop_src(src):
    """a login file was removed or replaced (studio.netproxy: the member took a proxy lane's own login off, or gave the lane
    another one): every live copy of that file this process holds goes at once (drop) -> the paths removed - a member who removes
    a login expects it gone, not kept in the temp folder until a long session ends. The next call copies the new file, or finds
    none; a YoutubeDL still open on one of them writes it back when it closes - that goes with its maker's own drop right after
    the close (drop; a thread's copy: at its next call or its end), else with the next retry (_retry). Never raises."""
    try:
        key = os.path.normcase(os.path.abspath(src))
        with _LOCK:
            paths = [p for p, r in list(_COPIES.items()) if r["live"] and os.path.normcase(r["src"]) == key]
        return [p for p in paths if drop(p)]
    except Exception:                                                   # noqa: BLE001 - a clean-up never breaks its caller
        return []


def _retry(gap=0.0):
    """this process's own leftovers, tried again -> the paths removed now. The sweep never takes a running process's copies, so
    without this a studio that runs for days kept them until it was closed: a copy drop() could not remove (another program held
    it open for a moment - Windows), a dropped copy that a YoutubeDL which closed late wrote back (the login is in it again), and
    another thread's long-session copy of a login file that is gone since (the member removed that login; a thread drops its own
    at its next call - settle). Run by every sweep and - at most every `gap` seconds - before a new copy is made. Never a link put
    at a copy's name; never raises."""
    done = []
    try:
        with _LOCK:
            now = time.monotonic()
            if gap and now - _RETRIED[0] < gap:
                return done
            _RETRIED[0] = now
            stuck = [p for p, r in _COPIES.items() if not r["live"]]
            threads = [(p, r["src"]) for p, r in _COPIES.items() if r["live"] and r["kind"] == "thread"]
            late = [p for p in _GONE if p not in _COPIES]
        stuck += [p for p, src in threads if not os.path.isfile(src)]
        for p in stuck:
            there = os.path.lexists(p)
            if drop(p) and there:                                       # (its record: as drop leaves it)
                done.append(p)
        for p in late:
            try:
                if os.path.lexists(p) and not _linked(p):
                    _rm(p)
                    done.append(p)
            except OSError:                                             # (held open: the next retry)
                pass
    except Exception:                                                   # noqa: BLE001 - a clean-up never breaks its caller
        pass
    return done


def drop_all():
    """the atexit hook: every copy still recorded goes - one dropped before and written back since by a YoutubeDL that closed late
    too; a copy Windows keeps open is tried EXIT_TRIES times, then left to the next sweep (its process is gone by then). The
    records stay (live no more). Never raises."""
    try:
        for k in range(EXIT_TRIES):
            with _LOCK:
                paths = list(_COPIES) + [p for p in _GONE if p not in _COPIES]
                for r in list(_COPIES.values()):
                    r["live"] = False
            held_open = []
            for p in paths:
                try:
                    if _linked(p):                                      # (never a link put at a copy's name, nor what it points to)
                        continue
                    _rm(p)
                except FileNotFoundError:
                    pass
                except OSError:
                    held_open.append(p)
            if not held_open:
                return
            if k + 1 < EXIT_TRIES:
                time.sleep(EXIT_GAP_S)
    except BaseException:                                               # noqa: BLE001 - an exit is never stopped by a clean-up
        pass


atexit.register(drop_all)
if hasattr(os, "register_at_fork"):                                     # (macOS / Linux) a forked child never removes its parent's
    os.register_at_fork(after_in_child=lambda: (_COPIES.clear(), _GONE.clear(), _SHARED.clear()))   # copies at its own exit


_K32 = []                       # (Windows) kernel32 with its own argument types - never the shared ctypes.windll one


def _kernel32():
    if not _K32:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        k.GetTickCount64.restype = ctypes.c_ulonglong
        k.GetTickCount64.argtypes = ()
        _K32.append(k)
    return _K32[0]


def _pid(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    return pid if 0 < pid <= 0xFFFFFFFF else None


def _alive(pid):
    """is this process still running? Never os.kill(pid, 0) on Windows (it ENDS the process there). A process this PC will not let
    us ask about (another account's, an elevated one) counts as running (whose copy it is: _maker_runs)."""
    pid = _pid(pid)
    if pid is None:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k = _kernel32()
        h = k.OpenProcess(0x1000, False, pid)                           # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() == 5                         # ERROR_ACCESS_DENIED: it runs, it is just not ours to ask
        try:
            code = wintypes.DWORD()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259     # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OverflowError, OSError):
        return False
    return True


def _started(pid):
    """when the process with this number started (seconds since the epoch) - None when this PC will not say (macOS, a process we
    may not ask about): the sweep then goes by this PC's last start and the copy's age (_maker_runs). Windows: the creation time
    the kernel keeps for the process (a later change of the PC's clock never moves it); Linux: its start after the boot plus the
    boot time (/proc)"""
    pid = _pid(pid)
    if pid is None:
        return None
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k = _kernel32()
            h = k.OpenProcess(0x1000, False, pid)                       # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return None
            try:
                t = [wintypes.FILETIME() for _ in range(4)]             # creation, exit, kernel, user
                if not k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                    return None
                ft = (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime   # 100-ns steps since 1601-01-01
                return ft / 1e7 - 11644473600.0 if ft else None
            finally:
                k.CloseHandle(h)
        if sys.platform.startswith("linux"):
            with open(f"/proc/{pid}/stat", "rb") as fh:                 # (never a file of the temp folder)
                rest = fh.read().rsplit(b")", 1)[1].split()             # (the name in brackets may hold spaces)
            with open("/proc/stat", "rb") as fh:
                boot = next(int(l.split()[1]) for l in fh if l.startswith(b"btime "))
            return boot + int(rest[19]) / os.sysconf("SC_CLK_TCK")      # field 22: the start, in clock ticks after the boot
    except (OSError, ValueError, IndexError, StopIteration, AttributeError):
        return None
    return None


def _boot():
    """when this PC last started (seconds since the epoch) - None when it will not say (macOS). Windows: now minus the tick count,
    which goes on through sleep (so the answer never moves; a shutdown with Fast Startup does not reset it - a copy that run
    left is then UNASKED_MAX_S's); Linux: /proc/stat's btime"""
    try:
        if os.name == "nt":
            return time.time() - _kernel32().GetTickCount64() / 1000.0
        if sys.platform.startswith("linux"):
            with open("/proc/stat", "rb") as fh:                        # (never a file of the temp folder)
                return float(next(int(l.split()[1]) for l in fh if l.startswith(b"btime ")))
    except (OSError, ValueError, IndexError, StopIteration, AttributeError):
        return None
    return None


def _maker_runs(pid, written, now=None, born=None):
    """the process this copy's name names is still running AND made it. born = the maker's start its name carries (this
    module's names since 2026-12-02): only the process with that number that started then (within START_MATCH_S) made it -
    Windows hands a dead process's number to a new one within seconds of a crash, and that one never keeps the dead run's copy
    (a copy's date told them apart only once the new one started START_SLACK_S after the last write). A name without it (_OLD;
    this module's before): a process that started after the copy was last written only got that number again (a dead run's
    copy, then). A number that now belongs to a process this PC will not let us ask about (another account's, a service; every
    process on macOS) has no start time to compare - and a crash followed by a restart often hands a dead run's number to one
    of those, for as long as the PC stays on. Then the copy is a dead run's once it was written before this PC last started
    (_boot: no process of today made it), or was not written for UNASKED_MAX_S - a running maker's copy that goes this way comes
    back by itself (mine() writes its file again on its next call, shared() copies afresh, an open YoutubeDL writes its file
    back when it closes and its maker's drop still removes it)."""
    if not _alive(pid):
        return False
    t = _started(pid)
    if t is not None:
        return abs(t - born) <= START_MATCH_S if born is not None else t <= written + START_SLACK_S
    b = _boot()
    if b is not None and written < b - START_SLACK_S:
        return False
    return (time.time() if now is None else now) - written < UNASKED_MAX_S


def sweep(folder=None, now=None):
    """the login copies ended / killed runs left in the temp folder go - only copies the studio made: a name this module makes
    (rona_cookies_<tag>_<pid>_<start>_<thread>_<hex>.txt; before 2026-12-02 without <start>) or one the studio's code made before
    it with the maker's pid in it (_OLD: rona_cookies_lane_<pid>_* / rona_cookies_fetch_<pid>*, rona_cookies_test_<pid>*,
    rona_cookies_copy_<lane id>_<pid>.txt) once that process is gone (or the number now belongs to another process: one that did
    not start at the <start> in the name - one that started after the copy was written, for a name without it; one this PC will
    not let us ask about: once the copy is older than the PC's last start or was not written for UNASKED_MAX_S - _maker_runs) - a
    running maker's copies stay, whatever their age; one of the older fixed names (_FIXED: rona_cookies_copy.txt, rona_cookies_ref.txt,
    rona_cookies_train.txt, studio.linkdl's rona_cookies_linkdl_<8>.txt, rona_ck_sec.txt) once it is older than MAX_AGE_S. Names and
    dates only - a file is never opened; only plain files of exactly those names in the folder itself go - never a file of any other
    name (one that only looks alike too), a link or a junction (nor what it points to), a folder, nor anything when the folder
    itself is a link / junction; one held open (Windows) waits for the next sweep. First this process's OWN leftovers are tried
    again (_retry: the studio's hourly sweep is what removes a copy its drop could not, or one a late YoutubeDL wrote back - a
    running process's copies are never the scan's). -> the names removed; never raises."""
    gone = []
    try:
        import tempfile
        d = folder or tempfile.gettempdir()
        now = time.time() if now is None else now
        here = os.path.normcase(os.path.normpath(d))
        gone += [os.path.basename(p) for p in _retry() if os.path.normcase(os.path.normpath(os.path.dirname(p))) == here]
        if _linked(d):                                                  # (never swept through a link / junction)
            return gone
        ents = list(os.scandir(d))
    except Exception:                                                   # noqa: BLE001 - a clean-up never breaks its caller
        return gone
    for e in ents:
        try:
            mo = _OURS.match(e.name)
            m = mo or _OLD.match(e.name)
            if not (m or _FIXED.match(e.name)):
                continue                                                # (a name no studio code made: never touched)
            st = e.stat(follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & _REPARSE:
                continue                                                # a link, a junction, a folder: never touched
            if m:
                born = int(mo.group(2), 36) / 1000.0 if mo and mo.group(2) else None   # (its maker's start, from its name)
                if made(e.path) or _maker_runs(next(g for g in m.groups() if g), st.st_mtime, now, born):
                    continue                                            # (a copy this process holds right now: never the scan's)
            elif now - st.st_mtime < MAX_AGE_S:
                continue
            _rm(e.path)
            gone.append(e.name)
        except OSError:                                                 # held open (Windows), gone already: the next sweep
            continue
    return gone


_stamp()                        # this process's start, read once at import (never raises): every name it makes carries it
