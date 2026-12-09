# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""--detach: a long step as its own process - it outlives the console / the Claude session that started it.

  python -m studio.fetch <slug> [ids] [--retry-missing] --detach     its output: projects/<slug>/fetch.log
  python -m studio.review redo <slug> [ids] [--hard] --detach         its output: projects/<slug>/redo.log
  python -m studio.render_parts <slug> [--only 3,7] --detach          its output: projects/<slug>/render_parts.log
  python -m studio.rushes catalog <slug> [names] --detach             its output: projects/<slug>/rushes.log

A Claude background task ends with the Claude session that started it (the Claude app restarting or updating, the chat closed), and
a step whose output goes into that session's pipe dies at its next line - with no error anywhere (member report 2026-11-11: a 402-shot
redo died 3 times). --detach starts the SAME command again without --detach as its own process, the way app/open.py starts the studio:
no window, its own process group (Windows: CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, out of the console's job when that job
allows it; Mac / Linux: nohup + a new session), stdin closed, its output appended to the log - and returns at once, saying how to
watch it: python -m app.status check <slug> (RUNNING / STOPPED + the command that carries on).

2026-11-15 (bug mwfjey50): a detached fetch (once a rushes catalog) wrote its last line and its end mark, then its python.exe never
closed - 1 thread, 0 CPU: a hang after Python's own end (a module's teardown or a DLL's process-detach) - and the `review redo`
waiting on it hung 40 min. The run relaunch() starts carries its module's name (RONA_DETACHED); its __main__ wraps the step's work in
ending(<module>), which ends that run right after it with hard_exit(): the atexit hooks, its threads and its files first, then no
teardown at all. A step another process starts and waits on gets its module's marker too (marked_env, 2026-11-15: the page's
footage step, the assembly line and review redo start studio.fetch so) and ends the same way; a console run, an import or a step
that carries another module's marker never ends there.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import atexit, contextlib, gc, io, os, shutil, subprocess, sys, threading, time

LOG_MAX, LOG_KEEP = 20 * 2 ** 20, 2 * 2 ** 20      # a log past 20 MB keeps its last 2 MB (a 400-shot fetch writes about 1-2 MB)
LOGS = ("redo", "fetch", "render_parts", "cloud", "rushes", "live")   # the steps' logs: app.status check shows the newest
                                                    # one's last line ("live": a Live Clip Watcher watch, studio.livewatch)
MARK = "RONA_DETACHED"                              # relaunch() / marked_env(): the module whose run this is (ending() ends
                                                   # only that run)
JOIN_S = 10.0                                      # s hard_exit waits for the step's threads still running, all together
                                                   # (RONA_EXIT_JOIN_S: the selftest)


def log_path(slug, name, root=""):
    """projects/<slug>/<name>.log (root: the folder that holds projects/ - the current one by default, as the steps read it)"""
    return os.path.join(root, "projects", slug, f"{name}.log")


def _trim(log):
    try:
        if os.path.getsize(log) > LOG_MAX:
            with open(log, "rb") as fh:
                fh.seek(-LOG_KEEP, os.SEEK_END)
                tail = fh.read()
            with open(log, "wb") as fh:
                fh.write(tail)
    except OSError:
        pass


def spawn(args, log, env=None, cwd=None):
    """`args` started as a detached process, stdin closed, stdout + stderr appended to `log` (a line with the time and the command
    first) -> the Popen. Windows: no window, its own process group, out of this console's job when the job allows it (the .venv
    launcher's own job forbids it but lets every child of its Python out by itself); Mac / Linux: nohup + its own session (no
    SIGHUP when the terminal closes)"""
    os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
    _trim(log)
    with open(log, "ab") as fh:
        fh.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} {subprocess.list2cmdline(args[1:])}\n".encode("utf-8", "replace"))
        fh.flush()
        kw = dict(cwd=cwd or os.getcwd(), stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, env=env)
        if os.name == "nt":
            fl = 0x08000000 | 0x00000200                    # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(args, creationflags=fl | 0x01000000, **kw)     # + CREATE_BREAKAWAY_FROM_JOB
            except OSError:                                 # this console's job does not allow a breakaway
                return subprocess.Popen(args, creationflags=fl, **kw)
        nohup = shutil.which("nohup")
        return subprocess.Popen(([nohup] if nohup else []) + list(args), start_new_session=True, **kw)


def relaunch(slug, module, argv, name, root=None):
    """this command (python -m <module> <argv>) again without --detach, as a detached process whose output goes to
    projects/<slug>/<name>.log -> its pid; prints where its output goes and how to watch it. root: the folder it runs in and whose
    projects/ holds the log (the current folder by default - the steps read projects/<slug> from there)"""
    rest = [a for a in argv if a != "--detach"]
    log = log_path(slug, name, root or "")
    p = spawn([sys.executable, "-u", "-m", module] + rest, log, cwd=root,
              env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **{MARK: module}))
    print(f"[detach] python -m {module} {' '.join(rest)} runs on its own now (pid {p.pid}) - closing this console or the Claude "
          f"session never stops it", flush=True)
    print(f"  its output: {os.path.abspath(log)}", flush=True)
    print(f"  watch it:   python -m app.status check {slug}   (RUNNING / STOPPED + the command that carries on; never wait on it "
          f"as a Claude background task)", flush=True)
    if module in ("studio.render_parts", "studio.cloud"):    # (a render's progress - never the Live Clip Watcher's or a fetch's:
        print(f"  its end in the chat: python -m app.status watch {slug}   (quiet until DONE / STOPPED / NO CHANGE - the make-video "
              f"skill: the Monitor tool on it; a line every 2 min only on the member's words: --every 120)", flush=True)
        #                                              (the watch shows a render; 2026-11-24 review - quiet since 2026-11-28, S2)
    return p.pid


def marked_env(module, env=None):
    """the environment of `python -m <module>` started as the child of a step that waits on its end (its exit, the end of its
    output): `env` (this process's by default) + that module's marker, so the child ends right after its work as a detached run
    does - ending() -> hard_exit(): its atexit hooks, its output flushed into the pipe / the log, then the end with its own exit
    code. 2026-11-15 (bug mwfjey50 part 2): the page's footage step (app/jobs.py) and the assembly line (studio/assembly.py) waited
    on a fetch that had written its last line and never closed; review redo's fetch takes it too (not the redo's own marker)"""
    return dict(os.environ if env is None else env, **{MARK: module})


# ---------------------------------------------------------------- the end of a detached step (2026-11-15, bug mwfjey50: see above)
def detached(module):
    """True only in a run whose marker names `module` - the run relaunch() started for it, or a child marked_env() gave it to (a
    step another process waits on) - and that runs as python -m <module>; never in a console run, an import from another module,
    the file run as a script or a step that carries another module's marker"""
    spec = getattr(sys.modules.get("__main__"), "__spec__", None)
    return os.environ.get(MARK) == module and getattr(spec, "name", None) == module


@contextlib.contextmanager
def ending(module, files=()):
    """`with ending("studio.fetch"): <the step's work>` at the very end of the step's __main__ (every file it writes closed by then):
    the run marked for that module (relaunch()'s, or a child of marked_env()) ends right after the block with hard_exit() and the
    exit code Python's own end would give - 0; a sys.exit's code (its text printed, then 1); an error: its traceback, then 1.
    Anywhere else (detached() False) the block runs as it always did. files: open files of the step to flush first (fetch's crash
    log)"""
    if not detached(module):
        yield
        return
    code = 0
    try:
        yield
    except SystemExit as e:
        code = e.code
    except Exception:                                  # noqa: BLE001 - printed as Python prints it, then the same end
        sys.excepthook(*sys.exc_info())
        code = 1
    hard_exit(code, files)


def _exit_code(c):
    """a sys.exit() argument -> the exit code Python ends with: None 0, a number itself, anything else printed (stderr), then 1"""
    if c is None:
        return 0
    if isinstance(c, int):
        return c
    with contextlib.suppress(Exception):
        print(c, file=sys.stderr, flush=True)
    return 1


def hard_exit(code=0, files=()):
    """end THIS process now - only at the very end of a detached step, after every file it writes is closed (ending() calls it).
    First what Python's own end does that the step needs: the atexit hooks (netproxy gives its download lanes back, logging
    flushes), its threads still running (JOIN_S at most, all together), garbage collected and every open file flushed - in a
    helper thread, so a hook, a thread or a finalizer that never returns cannot hold the end up -, then `files`, stdout and stderr
    flushed; then the end itself: Windows TerminateProcess (os._exit still runs every DLL's process-detach, where a finished fetch's
    python.exe sat at 1 thread), elsewhere os._exit - no module teardown, no finalizers, no DLL detach. code: as sys.exit takes it"""
    code = _exit_code(code)
    join_s = float(os.environ.get("RONA_EXIT_JOIN_S") or JOIN_S)
    main = threading.current_thread()

    def wind_down():
        with contextlib.suppress(BaseException):
            atexit._run_exitfuncs()
        end = time.monotonic() + join_s
        for t in threading.enumerate():
            if t is not main and t is not threading.current_thread() and not t.daemon:
                with contextlib.suppress(BaseException):
                    t.join(max(0.0, end - time.monotonic()))
        with contextlib.suppress(BaseException):
            gc.collect()                               # (garbage holding an open file closes it, as Python's teardown would)
        with contextlib.suppress(BaseException):
            for o in gc.get_objects():                 # (an open file nobody closed: its last bytes written, as the teardown would)
                if isinstance(o, io.IOBase):
                    with contextlib.suppress(BaseException):
                        if not o.closed:
                            o.flush()

    h = threading.Thread(target=wind_down, name="hard-exit", daemon=True)
    h.start()
    h.join(join_s + 20)
    for fh in (*files, sys.stdout, sys.stderr, sys.__stdout__, sys.__stderr__):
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
