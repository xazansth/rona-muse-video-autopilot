# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Open the studio page: start the local server if it is not running, then open http://localhost:8765 in the browser.
python -m app.open   (Claude runs this right after an update so the member sees the What's new popup)
python -m app.open --pane   only starts the server: in the Claude desktop app Claude then opens the page in its own Browser pane
                            (Claude on the left, the studio on the right).
Every open first checks the renderer (HyperFrames in node_modules + its headless Chrome): a missing one is put back by itself in
the background (studio.renderer: npm ci from the lock file, a few minutes) and a RENDERER line says so.
python -m app.open --restart [--pane]   restart the studio so it runs the code on disk (after an update GET /api/version says
                            "stale": the server keeps the Python it loaded at start, so new tabs / APIs answer Not Found until then).
                            It asks the studio to restart itself (POST /api/restart; refused while a page job runs - it prints
                            which one, run it again when that finished). A studio started before V3.1 has no /api/restart: it is
                            stopped here (only a python "app.server" process on that port, never while it makes a video) and
                            started again.
--at PLACE  the page at an exact spot (app/places.py names them; focus.js draws a ring there): starts the studio if it is not running, then
            prints "PANE: <url>" and "PLACE: <what it shows>". With --pane nothing is opened (Claude's Browser pane goes to that PANE url);
            without it the member's own browser opens there. Unknown place or a style / video this PC does not have = exit 2, nothing started.
--app       the studio in a window of its own (Microsoft Edge / Google Chrome in app mode, as the Editor window; no such browser =
            the default browser): "open my studio as an app". The desktop icon: python -m app.shortcut add studio
--places    prints every place name and what it shows (exit 0; starts nothing)
--port N    another port (tests; the members' studio is always 8765)
Exit 4 (and "The studio is still starting: it waits for the GPU install ...") = a studio is starting and waits for
tools/gpu_setup.py's install (or is slow to start): it serves by itself - wait 1-3 minutes and run it again, never start another.
The server is started detached: Windows = no console window, Mac / Linux = nohup in its own session (it outlives this shell).
Its output goes to studio_server.log (git-ignored)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import json, os, re, shutil, socket, subprocess, sys, time, webbrowser
import urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "studio_server.log")


def _port_arg():
    a = sys.argv[1:]
    if "--port" in a and a.index("--port") + 1 < len(a) and a[a.index("--port") + 1].isdigit():
        return int(a[a.index("--port") + 1])
    return int(os.environ.get("RONA_PORT") or 8765)


PORT = _port_arg()
URL = f"http://localhost:{PORT}"


def running(port=None):
    try:
        with socket.create_connection(("127.0.0.1", port or PORT), timeout=1):
            return True
    except OSError:
        return False


def python_exe():
    py = os.path.join(ROOT, ".venv", "Scripts", "python.exe") if os.name == "nt" else os.path.join(ROOT, ".venv", "bin", "python")
    return py if os.path.exists(py) else sys.executable


def _log_file():
    """studio_server.log opened for appending. Windows: a FILE_APPEND_DATA handle, so the old and the new studio (both write to it
    during a restart) always add at the end instead of overwriting each other's lines; Mac / Linux: O_APPEND does that already."""
    if os.name == "nt":
        try:
            import ctypes, msvcrt
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            k.CreateFileW.restype = wintypes.HANDLE
            k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                      wintypes.DWORD, wintypes.HANDLE]
            h = k.CreateFileW(LOG, 0x0004, 0x7, None, 4, 0x80, None)     # FILE_APPEND_DATA, share all, OPEN_ALWAYS, normal
            if h and h != wintypes.HANDLE(-1).value:
                return os.fdopen(msvcrt.open_osfhandle(h, os.O_WRONLY | os.O_APPEND), "ab")
        except (OSError, AttributeError, ValueError):
            pass
    return open(LOG, "ab")


def spawn(port=None, extra=(), env=None):
    """`python -m app.server` as its own detached process (used here and by POST /api/restart in app/server.py).
    Windows: CREATE_NO_WINDOW = a hidden console that its ffmpeg / git / node children share, so no window ever shows (the venv's
    python.exe with DETACHED_PROCESS opened a visible console window); + its own process group, out of this shell's job when the
    job allows it. Mac / Linux: nohup + a new session (no SIGHUP when the terminal closes). Returns the Popen."""
    port = port or PORT
    args = [python_exe(), "-m", "app.server"] + (["--port", str(port)] if port != 8765 else []) + [str(x) for x in extra]
    try:                                                    # keep the log small: the last ~200 KB when it passed 2 MB
        if os.path.getsize(LOG) > 2_000_000:
            tail = open(LOG, "rb").read()[-200_000:]
            open(LOG, "wb").write(tail)
    except OSError:
        pass
    lf = _log_file()
    lf.write(f"\n[studio] {time.strftime('%Y-%m-%d %H:%M:%S')} starting the studio on port {port}{' (restart)' if extra else ''}\n".encode())
    lf.flush()
    env = dict(env or os.environ, PYTHONUNBUFFERED="1")
    try:                                                    # (bug mxcc6o42) an antivirus's TLS key-log path that can no longer be
        from studio import tlsenv                           #  opened never goes to the next studio: a restart hands on the
        env = tlsenv.clean(env)                             #  environment the first studio started with, and with that path every
    except Exception:                                       #  HTTPS request of the new studio failed  # noqa: BLE001
        pass
    env.pop("_RONA_LICENSE_OK", None)                        # the new studio checks the licence itself (a restart after an update
    #                                                         must see a renewed / expired / revoked licence, never inherit "OK")
    kw = dict(cwd=ROOT, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, env=env)
    try:
        if os.name == "nt":
            fl = 0x08000000 | 0x00000200                    # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(args, creationflags=fl | 0x01000000, **kw)     # + CREATE_BREAKAWAY_FROM_JOB
            except OSError:                                 # this shell's job does not allow breakaway
                return subprocess.Popen(args, creationflags=fl, **kw)
        nohup = shutil.which("nohup")
        return subprocess.Popen(([nohup] if nohup else []) + args, start_new_session=True, **kw)
    finally:
        lf.close()


def _http(path, data=None, port=None, timeout=5):
    """(status, json) from the studio on this PC (no proxy: a member's proxy settings must never see localhost); status 0 = no answer"""
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"http://127.0.0.1:{port or PORT}{path}", data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"} if data is not None else {},
                                 method="POST" if data is not None else "GET")
    try:
        with op.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read() or b"{}")
        except ValueError:
            body = {}
        return e.code, body
    except (OSError, ValueError):
        return 0, {}


def version(port=None):
    """GET /api/version: {"loaded", "on_disk", "stale", "boot", ...}; {"old": True} = a studio from before V3.1 (no such route);
    None = no answer"""
    st, v = _http("/api/version", port=port)
    if st == 404:
        return {"old": True, "stale": True}
    return v if st == 200 else None


def _wait_up(port, before=None, s=40):
    """the studio answers again (a different boot than `before`)"""
    t0 = time.time()
    while time.time() - t0 < s:
        v = version(port)
        if v and not v.get("old") and (before is None or v.get("boot") != before):
            return v
        time.sleep(0.7)
    return None


_GPU = []


def _gpu():
    """tools/gpu_setup.py (its install lock, the studio-start lock) - None when it cannot load"""
    if not _GPU:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("rona_gpu_setup_open", os.path.join(ROOT, "tools", "gpu_setup.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _GPU.append(m)
        except Exception:
            _GPU.append(None)
    return _GPU[0]


def coming(port=None):
    """True while a studio is starting on the port: it waits for the GPU install (or puts it in) before it serves - never start a
    second one then (2026-11-09: app.open said "did not start" and kept starting studios while one waited for the install)"""
    g = _gpu()
    try:
        return bool(g and g.studio_coming(port or PORT))
    except Exception:
        return False


def _gpu_wait(port):
    """a studio waits for / puts in the GPU install right now (the studio-start lock, or the install lock, is held)"""
    g = _gpu()
    try:
        return bool(g and (g.studio_coming(port) or (g.install_busy() and _gpu_due())))   # (a step's shared import: no wait)
    except Exception:
        return False


def _gpu_due():
    """a GPU install / repair is due or running (tools/gpu_setup.py's marker or pending install is on disk)"""
    g = _gpu()
    try:
        return bool(g and (os.path.exists(g.MARK) or os.path.exists(g.PEND)))
    except Exception:
        return False


WAITING = "waiting"                                        # start(): the studio waits for the GPU install - it starts by itself
START_WAIT_S = 85                                          # (Claude's console call times out after 2 minutes: answer before that)


def _say_wait():
    """the one line while the studio waits for the GPU lock: the install when one is due, else a program loading PyTorch"""
    if _gpu_due():
        print("The studio waits for the GPU install (PyTorch's GPU build) to finish - it starts by itself, usually within "
              "1-3 minutes...", flush=True)
    else:
        print("The studio waits for another program that is loading PyTorch (usually seconds)...", flush=True)


def spawn_detached(port=None):
    """the studio started through a short-lived launcher (python -m app.open --spawn-only) that exits at once: the studio is
    then no child of THIS process, so a console call that is stopped meanwhile (Claude's tool timeout, Esc: a stopped call
    kills its whole process tree) never takes the starting studio with it -> the studio's process id, or None (the caller
    starts it itself, as before)"""
    port = port or PORT
    try:
        r = subprocess.run([python_exe(), "-m", "app.open", "--spawn-only", "--port", str(port)], cwd=ROOT, capture_output=True,
                           text=True, errors="replace", timeout=90, stdin=subprocess.DEVNULL,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        m = re.search(r"^SPAWNED (\d+)\s*$", r.stdout or "", re.M)
        return int(m.group(1)) if m else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def start(port=None):
    """True = the studio answers, WAITING = it waits for the GPU install (or is slow to start) and serves by itself later -
    never start another one then; False = it did not start (studio_server.log says why). Every start holds the GPU locks for
    a moment while it binds: only a hold that lasts (3 checks in a row) or a due install counts as a wait. Answers within
    START_WAIT_S (under Claude's 2-minute call), and the studio it starts is no child of this process"""
    port = port or PORT
    if running(port):
        return True
    p, pid = None, None
    if not coming(port):
        pid = spawn_detached(port)
        if pid is None:
            p = spawn(port)

    def alive():
        return (p.poll() is None) if p is not None else bool(pid and _alive(pid))

    t0, said, hits = time.time(), False, 0
    while True:
        if running(port):
            return True
        busy = _gpu_wait(port)
        hits = hits + 1 if busy else 0
        if not said and busy and (hits >= 3 or _gpu_due()):
            _say_wait()
            said = True
        if (p is not None or pid) and not alive() and not coming(port) and not running(port):
            return False                                   # (the studio it started has exited and none is starting)
        if time.time() - t0 > (START_WAIT_S if (said or alive()) else 30):   # (alive but slow: the full wait - a death is caught above)
            return WAITING if (coming(port) or alive()) else False
        time.sleep(2.5 if said else 0.5)


# ---- a studio from before V3.1 (no /api/restart): find it on the port and stop it ------------------------------------------
def _listener_pid(port):
    try:
        if os.name == "nt":
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=15,
                                 creationflags=0x08000000).stdout
            for line in out.splitlines():
                p = line.split()
                if len(p) >= 5 and p[0].upper() == "TCP" and p[1].endswith(f":{port}") and p[3].upper() == "LISTENING":
                    return int(p[4])
        else:
            out = subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"], capture_output=True, text=True, timeout=15).stdout
            pids = [int(x) for x in out.split() if x.isdigit()]
            return pids[0] if pids else None
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return None


def _cmdline(pid):
    try:
        if os.name == "nt":
            ps = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                  f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"]
            return subprocess.run(ps, capture_output=True, text=True, timeout=30, creationflags=0x08000000).stdout.strip()
        return subprocess.run(["ps", "-o", "command=", "-p", str(int(pid))], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _alive(pid):
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION (never os.kill(pid, 0) on Windows)
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
        return bool(ok) and code.value == 259
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _stop_old(port):
    """True when the old studio on `port` was stopped; prints why not otherwise"""
    st, js = _http("/api/jobs", port=port)
    mine = [j for j in (js if isinstance(js, list) else []) if (j.get("options") or {}).get("runner") != "claude"
            and j.get("status") in ("running", "queued", "review")]
    if mine:
        print(f'The studio is busy: it is making the video "{mine[0].get("title") or mine[0].get("slug")}" - wait for it to finish, '
              "then run this again.")
        return False
    pid = _listener_pid(port)
    cmd = _cmdline(pid) if pid else ""
    if not pid or not re.search(r"app[./\\]server", cmd):
        print("Could not find the studio's own process on this port - close the studio window and start it again (start_app).")
        return False
    print(f"Stopping the old studio (process {pid}) ...")
    try:
        import signal
        os.kill(pid, signal.SIGTERM)                        # Windows: TerminateProcess; Mac / Linux: SIGTERM
    except OSError as e:
        print(f"Could not stop it ({e}) - close the studio window and start it again (start_app).")
        return False
    for _ in range(40):
        if not _alive(pid) and not running(port):
            return True
        time.sleep(0.25)
    print("The old studio did not stop - close the studio window and start it again (start_app).")
    return False


def restart(port=None):
    """0 = the studio runs the code on disk now, 1 = it could not restart (printed why), 2 = busy (printed with what)"""
    port = port or PORT
    if not running(port):
        ok = start(port)
        if ok == WAITING:
            print(_still(port))
            return 4
        print("studio started:" if ok else "studio did not start - the reason is in studio_server.log.", f"http://localhost:{port}")
        return 0 if ok else 1
    v = version(port)
    if v and v.get("old"):                                  # before V3.1: no /api/restart yet
        if not _stop_old(port):
            return 1
        ok = start(port)
        if ok == WAITING:
            print(_still_restarting(port))
            return 4
        ok = ok and _wait_up(port)
        print("studio restarted with the new code:" if ok else "studio did not start again - the reason is in studio_server.log.",
              f"http://localhost:{port}")
        return 0 if ok else 1
    before = (v or {}).get("boot")
    st, r = _http("/api/restart", data={"by": "app.open"}, port=port, timeout=10)
    if r.get("busy"):
        print(f"Not restarted: the studio is busy with {r['busy']} - wait for it to finish, then run this again.")
        return 2
    if st != 200 or not r.get("ok"):
        print(f"Not restarted: {r.get('error') or ('HTTP %s' % st if st else 'the studio did not answer')}")
        return 1
    t0, said, hits = time.time(), False, 0
    while time.time() - t0 < (START_WAIT_S if said else 60):
        time.sleep(2.5 if said else 0.7)
        v2 = version(port)
        if not v2 or v2.get("old"):                         # between the two studios nothing answers for a moment - or the new
            busy = _gpu_wait(port)                          # one waits for / puts in the GPU install before it serves
            hits = hits + 1 if busy else 0
            if not said and busy and (hits >= 3 or _gpu_due()):
                _say_wait()
                said = True
            continue
        hits = 0
        if v2.get("boot") != before:
            print(f"studio restarted with the new code ({v2.get('loaded')}): http://localhost:{port}")
            return 0
        x = v2.get("restart") or {}
        if x.get("state") == "failed":
            print(f"The restart did not work: {x.get('error')} - the studio keeps running the code it had.")
            return 1
        if x.get("state") == "busy":
            print(f"Not restarted: {x.get('busy')} started meanwhile - wait for it to finish, then run this again.")
            return 2
    if coming(port):                                        # (the new studio still waits for the GPU install: it serves by itself)
        print(_still_restarting(port))
        return 4
    print("The restart did not finish: the studio did not answer in time (details: studio_server.log)")
    return 1


STILL_STARTING = ("The studio is still starting: it waits for the GPU install (or is slow to start) and opens by itself - do NOT "
                  "start another one; run this again in 1-3 minutes (details: studio_server.log): http://localhost:{port}")
SLOW_START = ("The studio is still starting (it is slow to start this time) and opens by itself - do NOT start another one; run "
              "this again in a minute (details: studio_server.log): http://localhost:{port}")
STILL_RESTARTING = ("The studio is restarting: the new one is still starting - it waits for the GPU install (or is slow to start) "
                    "and opens by itself with the code on disk - do NOT restart it again or start another one; in 1-3 minutes "
                    "check it with {cmd} (details: studio_server.log): http://localhost:{port}")


def _still(port):
    """exit 4's line: the GPU install when one is due / holds the start, else a slow start"""
    return (STILL_STARTING if (_gpu_due() or _gpu_wait(port)) else SLOW_START).format(port=port)


def _at_arg():
    """the --at part of this command line as typed again (" --at send"), or "" - the hint to run it again keeps it"""
    a = sys.argv[1:]
    eq = next((x for x in a if x.startswith("--at=")), None)
    if eq is not None:
        return " " + eq
    if "--at" in a and a.index("--at") + 1 < len(a):
        return " --at " + a[a.index("--at") + 1]
    return ""


def _still_restarting(port):
    cmd = "python -m app.open" + (" --pane" if "--pane" in sys.argv else "") + (f" --port {port}" if port != 8765 else "") + _at_arg()
    return STILL_RESTARTING.format(cmd=cmd, port=port)


def _at_request():
    """--at <place> on the command line -> (pane url, what it shows); None without --at. An unknown place, an empty --at, or a style /
    video this PC does not have = one plain line and exit 2 (nothing is started or opened)"""
    a = sys.argv[1:]
    eq = next((x for x in a if x.startswith("--at=")), None)   # (--at=NAME too)
    if "--at" not in a and eq is None:
        return None
    from app import places
    if eq is not None:
        spec = eq[len("--at="):]
    else:
        i = a.index("--at") + 1
        spec = a[i] if i < len(a) and not a[i].startswith("--") else ""
    try:
        places.verify(spec)
        return places.pane_url(spec, PORT), places.resolve(spec)["what"]
    except places.PlaceError as e:
        print(e)
        sys.exit(2)


def _say_at(at):
    print("PANE:", at[0])
    print("PLACE:", at[1])


def renderer_line():
    """(2026-11-23, the owner's channel-workflow test: an EMPTY node_modules went unseen for 6 days) the renderer - HyperFrames in
    node_modules + its headless Chrome - checked on every open: a missing one is put back by itself in the background
    (studio.renderer: npm ci from the lock file, a few minutes) -> its one line to print, or None (all there)"""
    try:
        from studio import renderer as RR
        st = RR.ensure(why="app.open", retry=True)
    except Exception:                                       # noqa: BLE001 - never stops the studio from opening
        return None
    return None if st["state"] == "ok" else st["line"]


def main():
    if "--spawn-only" in sys.argv:                          # (spawn_detached's launcher: start the studio, say its pid, exit)
        print(f"SPAWNED {spawn(PORT).pid}", flush=True)
        sys.exit(0)
    if "--places" in sys.argv:                              # (the named places of the page: app/places.py; starts nothing)
        from app import places
        print(places.table_text())
        sys.exit(0)
    at = _at_request()                                      # (None without --at; an unknown place exits 2 here, before any start)
    rl = renderer_line()                                    # (first: its repair runs while the studio starts)
    if rl:
        print(rl, flush=True)
    if "--restart" in sys.argv:
        code = restart()
        if code == 0 and at:
            _say_at(at)
        if code == 0 and "--pane" not in sys.argv:
            webbrowser.open(at[0] if at else URL)
        sys.exit(code)
    if not running() and start() == WAITING:
        print(_still(PORT))
        sys.exit(4)
    v = version() if running() else None
    if v and v.get("stale"):
        print("note: the studio runs older code than this folder (an update came in) - restart it: python -m app.open --restart")
    if at:
        if not running():
            print("studio did not start - the reason is in studio_server.log.")
            sys.exit(1)
        _say_at(at)
        if "--pane" not in sys.argv:
            webbrowser.open(at[0])
        return
    if "--app" in sys.argv and "--pane" not in sys.argv:   # (2026-11-30) the studio in a window of its own, as the Editor window
        from app import editor as _ed
        sys.exit(_ed.open_studio())
    if "--pane" not in sys.argv:
        webbrowser.open(URL)
    print("studio page open:", URL, "(server", "running)" if running() else "did not start - the reason is in studio_server.log)")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
