# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
r"""A TLS key-log path this process can no longer open is set aside at the next look, so its HTTPS works again (bug mxcc6o42,
2026-12-07).

Avast / AVG's Web Shield puts SSLKEYLOGFILE=\\.\aswMonFltProxy\<id> (AVG: \\.\avgMonFltProxy\<id>) into the environment of a
browser-like app, and every process started under it inherits the value: the Claude desktop app -> its console -> every Python.
Python opens that path for every TLS context made the usual way (ssl.create_default_context(); yt-dlp's make_ssl_context():
context.keylog_filename = os.environ.get('SSLKEYLOGFILE') or None). While the id is live nothing is wrong. With an id that is
refused (the member's report: the running studio's path was refused while a console opened later worked; what ends an id is
not known - the app it came from closing or the antivirus restarting are guesses) every new TLS context that process makes the
usual way fails -
    PermissionError: [Errno 13] Permission denied: '\\\\.\\avgMonFltProxy\\<id>'
- (connections through a context made before: not known) and yt-dlp has no handler left for https (Unable to handle request:
Unsupported url scheme: "https" (websockets) + 2 unexpected error(s)): the page's proxy test said none of the proxies work while
the console's passed, and footage and Gemini of that process failed the same way (the licence check-in and the update check make
their TLS context with truststore, which never opens that path: they kept working).
python -m app.open --restart could not repair it: a studio starts the next one with the environment it started with itself.

The rule: a key-log path this process cannot open is set aside in THIS process's environment - the variable is EMPTIED, which
Python's ssl, yt-dlp, urllib3, httpx, aiohttp, websockets and pip read as "no key-log file" (websocket-client does not: it fails on
"" as it did on the dead path - only streamlink plugins the tool never uses reach it), and what the process starts later inherits
that - with one plain line. Emptied, never removed: a thread that copies os.environ at that very moment (the page server starting
a job) lists the keys first and reads each value after, and a key that went away in between fails that copy with KeyError (25
times in 32,000 removals under a copy loop, never with an emptied one - measured 2026-12-07). A path that opens is left exactly as
it is: nothing changes on a PC whose antivirus works, and nothing of the antivirus is switched off - the program only stops
handing a path that no longer works to its own HTTPS client. A PC with no such path (most) is not touched at all: no thread, one
dictionary read. Between the moment an id stops working and the next look (at most EVERY seconds in a watched run; at the next
progress update after EVERY seconds otherwise) requests still fail: the places that would SAVE such a failure - the proxy test,
the plan step, yt-dlp's update checks, the Script Reaper's and the Niche Finder's reads (the comment miner's too), the niche
blueprint's thumbnails, the GPU install's pip - look first themselves; a footage shot searched in those seconds is searched again
(below), and a failed Openverse search or community library download in them is not held against that source (no 15-min skip,
no try spent).

  usable(path)   True when this process can open the path the way Python's ssl does (for append) - nothing is written to it. A
                 FIFO (Mac / Linux: a named pipe) is never opened - that waits for its reader: True, left as it is. Not a
                 string: False
  ensure()       the rule for this process. It looks at most once every EVERY seconds (a long run asks at every progress update:
                 the id can stop working in the middle); ensure(every=0) looks now. -> the line it said when it set the path
                 aside, else None
  guard()        the rule for a whole run, called where a run starts: a look now and, only when a path is still there after it,
                 watch(). -> the watch thread or None
  watch()        a look every EVERY seconds for as long as this process runs (the studio lives for days; a detached fetch runs
                 for hours): one daemon thread, started once (again only when the one before is no longer alive)
  clean(env)     the rule for an environment handed to a NEW process (the studio's restart keeps the environment it started
                 with) -> a copy, without the path when it cannot be opened (its own line: CLEAN_LINE)
  state()        {"dropped", "watching"} - for tests and status

Called from studio.progress (live_output(), the first line of most console runs and of the page server: guard(); every progress
update of a long step: ensure()), app.open's spawn() (the next studio's environment: clean()) and app.server's start (guard()) -
and a look now (ensure(every=0)) where a TLS context is made before live_output() can run, or where a failure in the seconds
before the next look would be SAVED: studio.plan_gemini / studio.qc_gemini as they are imported (google.genai -> aiohttp makes
its TLS contexts at import: the plan step died before its first line), netproxy.test() (each lane's verdict is kept), ytdeps'
check children, pip and PyPI read (a good yt-dlp would be marked failed for 7 days), the Script Reaper's reads (fetch() and the
yt-dlp base of its channel / Shorts reads: an error channel.json was kept for good; a channel read that fails in those seconds
saves none), the Niche Finder's reads (nichefinder._wait(), before every request - a channel read was kept empty for 3 days; the
comment miner, the feeds and the Video Reaper's channel picks wait there too - and its thumbnail sheet), the niche blueprint's
thumbnails (nichereverse._thumb), fetch's _shot() after a shot (one searched in those seconds is searched again, never kept as a
card - what it took is given back first), fetch's Openverse search and the community library's downloads (after a failure: a
look whether the path was set aside meanwhile) and tools/gpu_setup.py's pip (its own copy of the look: the studio's import runs
the licence check). Never raises. Plain on purpose:
os, stat, sys, threading, time - nothing heavy at import. tools/tlsenv_selftest.py proves the failure without the rule and its
cases with it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, stat, sys, threading, time

VAR = "SSLKEYLOGFILE"
EVERY = 15.0                                              # seconds between two looks (one open of the path: ~0.02 ms)
MIN_EVERY, MAX_EVERY = 0.05, 86400.0                      # a watch's pace stays within these: it never loops without a pause
LINE = ("the key-log path in this program's environment can no longer be opened (SSLKEYLOGFILE - often set by an antivirus web "
        "shield such as Avast / AVG) - set aside for this run so downloads and Gemini keep working; nothing of the antivirus is "
        "changed")
CLEAN_LINE = ("the key-log path handed to the program started next can no longer be opened (SSLKEYLOGFILE - often set by an "
              "antivirus web shield such as Avast / AVG) - left out of that program's environment; nothing of the antivirus is "
              "changed")
_LOCK = threading.Lock()
_ST = {"next": 0.0, "dropped": 0, "watch": None, "busy": 0}   # busy: looks running now
_PAUSE = threading.Event()                                # never set: the watch's pause is its wait(), never time.sleep - a process
                                                          # that stubs time.sleep, then runs a studio module as __main__ (the
                                                          # children of hookdoc_title's suite do), must never get a watch that
                                                          # looks without a pause


def state():
    """{"dropped": how often this process set a path aside, "watching": its watch thread is alive} - for tests and status"""
    t = _ST["watch"]
    return {"dropped": _ST["dropped"], "watching": bool(t is not None and t.is_alive())}


def _say(line):
    """'[net] <line>' on stderr, written straight to its file descriptor: no lock of the stream is taken, so a line the watch
    thread writes while the run ends never stops that end (a buffered stderr whose lock a daemon thread holds at exit = "Fatal
    Python error: _enter_buffered_busy", measured 2026-12-07). A stderr without a descriptor (a StringIO) gets a print; no stderr
    at all (a windowless run): no line - print(file=None) would write to stdout"""
    try:
        err = sys.stderr
        if err is None:
            return
        text = f"[net] {line}\n"
        try:
            fd = err.fileno()
        except Exception:                                 # noqa: BLE001 - io.UnsupportedOperation: no descriptor
            fd = -1
        if isinstance(fd, int) and fd >= 0:
            os.write(fd, text.encode("utf-8", "replace"))
        else:
            print(text, end="", file=err, flush=True)
    except Exception:                                     # noqa: BLE001 - a closed stream never matters here
        pass


def usable(path):
    """this process can open `path` the way Python's ssl opens a key-log file (for append) - nothing is written to it (a file
    that is not there yet is made empty, as ssl itself makes it a moment later). A FIFO (Mac / Linux: a named pipe someone reads
    the keys from) is never opened: open() waits there until a reader has it, and every open is an event for that reader ->
    True, left as it is (Windows has none: the path is only ever opened there, no os.stat()). Not a string -> False (an int
    would be opened as a file descriptor, and closed again)"""
    if not isinstance(path, str):
        return False
    try:
        if os.name != "nt" and stat.S_ISFIFO(os.stat(path).st_mode):
            return True
    except (OSError, ValueError):                         # (not there yet, or not to be looked at: the open below says which)
        pass
    try:
        with open(path, "ab"):
            return True
    except (OSError, ValueError):                         # (ValueError: a path with a NUL in it)
        return False


def ensure(every=EVERY, say=_say):
    """SSLKEYLOGFILE set and this process cannot open it -> emptied in os.environ (= no key-log file; never removed: the module's
    words say why), `say(LINE)` once, -> LINE; else None. every: the seconds a look stays good (callers on a hot path - a progress
    update - then cost one clock read); 0 = look now. The next look's time is set BEFORE the look, and the look runs OUTSIDE the
    lock: a slow path (a network share that is gone) holds up no other thread - for EVERY seconds the others start no look of
    their own, and a hot-path call starts none either while a look still runs (a look slower than that holds only the thread
    that started it, and a look now, every=0, asked for meanwhile). Never raises"""
    try:
        now, busy = time.monotonic(), False
        try:
            with _LOCK:
                if every and (now < _ST["next"] or _ST["busy"]):
                    return None
                _ST["next"] = now + (every or EVERY)
                v = os.environ.get(VAR)
                if not v:
                    return None
                _ST["busy"] += 1                          # (a look runs: no hot-path call starts another meanwhile)
                busy = True
            ok = usable(v)
        finally:
            if busy:
                with _LOCK:
                    _ST["busy"] -= 1
        if ok:
            return None
        with _LOCK:
            if os.environ.get(VAR) != v:                  # (set aside by another thread, or changed, while this one looked)
                return None
            os.environ[VAR] = ""                          # (emptied, never removed: a copy of os.environ another thread is
            _ST["dropped"] += 1                           #  making at this moment must still find the key)
    except Exception:                                     # noqa: BLE001 - a look never stops the run it protects
        return None
    try:
        if say:
            say(LINE)
    except Exception:                                     # noqa: BLE001 - a line that cannot be said never undoes the repair
        pass
    return LINE


def clean(env=None, say=_say):
    """a copy of `env` (this process's environment when None) for a NEW process: without its key-log path when this process cannot
    open it (the new one could not either), with ONE CLEAN_LINE. Only names and values that are strings count (an environment
    holds strings); `env` itself is never changed - a copy every time, also when nothing is left out. An `env` that cannot be
    copied (not a mapping) is handed back as it came. Never raises"""
    try:
        e = dict(os.environ if env is None else env)
    except Exception:                                     # noqa: BLE001
        return env
    try:
        gone = False
        for k in [k for k in e if isinstance(k, str) and (k.upper() if os.name == "nt" else k) == VAR]:   # (Windows: any case)
            v = e[k]
            if isinstance(v, str) and v and not usable(v):
                del e[k]
                gone = True
        if gone and say:
            say(CLEAN_LINE)
    except Exception:                                     # noqa: BLE001
        pass
    return e


def _loop(every):
    while True:
        _PAUSE.wait(every)                                # (never time.sleep: _PAUSE says why)
        ensure(every=0)


def watch(every=EVERY):
    """a look every `every` seconds (not a positive number: EVERY; kept within MIN_EVERY .. MAX_EVERY) for as long as this process
    runs: one daemon thread per process, started again only when the one before is no longer alive -> the thread, None when no
    thread can be started. Never raises"""
    try:
        every = float(every)
        if not every > 0:                                 # (0, a negative number, NaN)
            every = EVERY
    except Exception:                                     # noqa: BLE001 - not a number
        every = EVERY
    every = min(max(every, MIN_EVERY), MAX_EVERY)
    try:
        with _LOCK:
            t = _ST["watch"]
            if t is None or not t.is_alive():
                t = threading.Thread(target=_loop, args=(every,), daemon=True, name="tls-keylog-watch")
                t.start()
                _ST["watch"] = t
        return t
    except Exception:                                     # noqa: BLE001 - no thread: the run goes on without the watch
        return None


def guard(every=EVERY):
    """the rule for a whole run, called where a run starts: a look now and, only when a key-log path is still there after it, the
    watch (every = its pace, as watch() takes it) - a PC with no such path starts no thread. -> the watch thread or None. Never
    raises"""
    try:
        ensure(every=0)
        return watch(every) if os.environ.get(VAR) else None
    except Exception:                                     # noqa: BLE001
        return None


def _after_fork():
    """in a forked child (a worker process on Mac / Linux): the parent's lock may be held by a thread that is not there, and
    neither is its watch thread, nor its looks - a new lock and pause, no watch, no look running (the child's own progress updates look
    for it)"""
    global _LOCK, _PAUSE
    _LOCK = threading.Lock()
    _ST["watch"] = None
    _ST["busy"] = 0
    _PAUSE = threading.Event()                            # (its own lock too may be held by a thread of the parent's)


if hasattr(os, "register_at_fork"):                       # (not on Windows: no fork there)
    os.register_at_fork(after_in_child=_after_fork)
