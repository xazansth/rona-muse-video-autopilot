# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Editor window and the Niche window open by themselves when Claude starts (2026-12-01, the owner: "does the editor open
automatically ... it could be opened + the niche app after every new session ... members can keep using claude aswell"). A NEW
Claude Code session in this folder runs this module through the project's hook (.claude/settings.json: SessionStart "startup",
async - the session never waits for it), and the two app windows open while Claude starts: each one only when it is not open already.

  python -m app.autostart            what the hook runs: QUIET - nothing on stdout / stderr (a SessionStart hook's output goes into
                                     Claude's context); what it did goes to projects/.autostart.log
  python -m app.autostart off        the member's setting, ON by default: "stop opening the windows when Claude starts" (the Editor
  python -m app.autostart on         window's Settings has the same tick)
  python -m app.autostart status     on / off, its last run and what that run did

It opens nothing when: the setting is off; the session is a cloud / remote one (CLAUDE_CODE_REMOTE=true), a `claude -p` run
(CLAUDE_CODE_ENTRYPOINT=sdk-cli) or the studio's own night run (RONA_NIGHT_RUN) - nobody sits at that screen; this PC shows no
desktop (an SSH session, Linux without a display, a Windows service); the licence check stops this module (the gate below, as in
every module of the tool - its words go nowhere: the hook throws the output away); a run started less than 10 minutes ago on this
PC (DEBOUNCE_S - several sessions started together open ONE pair).
A window already open is never opened again: each window's page tells the studio that it is open (app/static/appwin.js: GET
/api/windows?beat=<editor|nicheapp> every 30 s, shown or minimised, and a bye when it closes) and this module asks the studio first
(GET /api/windows - windows() below is the studio's side). While Edge / Chrome are on this PC only a page in an app window of its
own counts (a browser tab, or Claude's Browser pane, is not that window); without them a tab counts. A studio that started moments
ago gives the windows that were open before it GRACE_S to say so - unless no window said so since this PC started.
The studio is started when it is not running, the way app.open starts it (running / start: never --restart, never a second studio)
and waited for (START_WAIT_S more while it waits for the GPU install). The windows are app.editor's (Edge / Chrome --app=<url>, else
the default browser) - on macOS started in the background (open -g: Chrome / Edge is not brought to the front, the member's chat
keeps the keyboard). A studio that runs code from before GET /api/windows opens nothing (its log line says: restart it).
Files (projects/, git-ignored): .autostart.json (the setting), .autostart_run.json (the last run: the 10-minute rule), .autostart.log
(what the runs did, its last LOG_KEEP lines), .windows.json (when each window last said it was open - the studio writes it).
Pinning: Windows lets no program pin itself to the taskbar - each window shows a one-time tip (right-click its icon in the taskbar
-> Pin to taskbar), and python -m app.shortcut menu puts both windows in the Start menu (pin from there: a click on those starts the
studio too). macOS: no tip - an app window's Dock icon is Chrome's / Edge's own (Keep in Dock would keep the browser); the desktop
icon (python -m app.shortcut add, add niche) dragged into the Dock, next to the Trash, stays there and starts the studio too.
Check: python tools/autostart_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.environ.get("RONA_AUTOSTART_PROJECTS") or os.path.join(ROOT, "projects")     # (the env var: a selftest's own folder)
SETTING, RUN, LOG, LOCK, SEEN = ".autostart.json", ".autostart_run.json", ".autostart.log", ".autostart.lock", ".windows.json"
WINDOWS = ("editor", "nicheapp")                     # the app windows, in the order they open
NAMES = {"editor": "Editor", "nicheapp": "Niche"}
DEBOUNCE_S = 600                                     # at most one run every 10 minutes on this PC
BEAT_S, ALIVE_S, GRACE_S = 30, 150, 75               # a page says it is open every BEAT_S (a minimised one: as often as its browser lets
#                                                      it, at least once a minute); open = a beat in the last ALIVE_S; a studio younger
#                                                      than GRACE_S has not heard every open window yet
START_WAIT_S = 150                                   # after app.open's own start (85 s): a studio that waits for the GPU install
LOCK_STALE_S = 60                                    # a lock file older than this was left by a run that died
LOG_KEEP, LOG_MAX = 200, 64 * 1024
PAGE_RE = re.compile(r"[a-z0-9]{4,16}")              # a page's own id (appwin.js: random letters and digits)
# the hook's ONE line (.claude/settings.json - tools/autostart_selftest.py holds them equal). POSIX sh, the same on Git Bash (Windows)
# and macOS (/bin/sh): nothing on a cloud session, no .venv (a worktree, a PC not set up) = nothing; this module in the background with
# all its output thrown away; always exit 0. The hook names NO "shell" on purpose: Claude Code then runs it in Git Bash where it finds
# Git Bash and in PowerShell where it does not - with "shell": "bash" it refuses the hook there instead, a red "hook failed" at every
# new session (checked in Claude Code 2.1.330). "$(exit 0);" first: PowerShell (Claude Code's own call: -NoProfile -NonInteractive
# -ExecutionPolicy Bypass -Command, its exit-code line after it) leaves at that very statement with exit 0 and no word, while sh reads
# it as an empty command - the rest is ONE single-quoted string to PowerShell, so nothing of it runs there. What stays on such a PC is
# Claude Code's own yellow notice, once a session ("Git Bash wasn't found, so a SessionStart hook ran in PowerShell ..."): no line can
# stop it - Git for Windows (the updates need it anyway) does
HOOK = ("$(exit 0); eval '[ \"$CLAUDE_CODE_REMOTE\" = true ] && exit 0; cd \"$CLAUDE_PROJECT_DIR\" 2>/dev/null || exit 0; "
        "for p in .venv/Scripts/python.exe .venv/bin/python; do [ -x \"$p\" ] && { \"$p\" -m app.autostart </dev/null >/dev/null 2>&1 & "
        "break; }; done; exit 0'")
WHY = {"off": "the member turned it off (python -m app.autostart on brings it back)",
       "remote": "a cloud / remote session (CLAUDE_CODE_REMOTE)", "print": "a claude -p run (nobody at the screen)",
       "night": "the studio's own night run (nobody at the screen)", "no_desktop": "no desktop here (SSH, no display, a service)",
       "debounce": "a run started less than 10 minutes ago", "busy": "another session's run is taking its turn right now",
       "no_studio": "the studio did not start (studio_server.log says why)",
       "slow_studio": "the studio is still starting (it waits for the GPU install) - the windows open with the next session",
       "old_studio": "the studio runs code from before the windows said they are open - restart it: python -m app.open --restart",
       "no_answer": "the studio did not answer GET /api/windows", "error": "it stopped on an error (its line in the log)"}


def _p(name):
    return os.path.join(PROJ, name)


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None


def _read(name):
    """projects/<name> as a dict | None (missing, being written, not JSON)"""
    from studio import jsonio as JIO
    d = JIO.read_json(_p(name), None)
    return d if isinstance(d, dict) else None


def _write(name, data):
    from studio import jsonio as JIO
    os.makedirs(PROJ, exist_ok=True)
    JIO.write_json(_p(name), data)


# ------------------------------------------------------------------------------------------------ the member's setting
def is_on():
    """the member's setting: ON unless they turned it off (a broken file = ON; one that cannot be read at this moment - another
    program holds it - = no window this time: never against the member's off)"""
    from studio import jsonio as JIO
    try:
        d = JIO.read_json(_p(SETTING), None, strict=True)
    except OSError:
        return False
    return not (isinstance(d, dict) and d.get("on") is False)


def set_on(on):
    """on / off - the console's `on` / `off`, the Editor window's Settings (POST /api/editor/autostart) -> the new value"""
    _write(SETTING, {"on": bool(on), "at": int(time.time())})
    return bool(on)


def can():
    """does this system open app windows at all (the Settings tick shows only then)? Windows, macOS, Linux with a display"""
    return os.name == "nt" or sys.platform == "darwin" or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


# ------------------------------------------------------------------------------------------------ who may open windows
def _win_session():
    """this process's Windows session (0 = the services' one: no desktop) | None"""
    try:
        import ctypes
        sid = ctypes.c_ulong()
        if ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid)):
            return int(sid.value)
    except (ImportError, AttributeError, OSError, ValueError):
        pass
    return None


def desktop(env=None, plat=None):
    """is somebody at THIS PC's screen? Never over SSH, never on Linux without a display, never as a Windows service (session 0)"""
    env = os.environ if env is None else env
    plat = plat or sys.platform
    if env.get("SSH_CONNECTION") or env.get("SSH_CLIENT") or env.get("SSH_TTY"):
        return False
    if plat.startswith("linux"):
        return bool(env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"))
    if plat == "win32":
        return _win_session() != 0
    return True


def why_not(env=None, plat=None):
    """why this session opens no window - "" = it may. off | remote | print | night | no_desktop (WHY says each in words)"""
    env = os.environ if env is None else env
    if not is_on():
        return "off"
    if str(env.get("CLAUDE_CODE_REMOTE") or "").strip().lower() == "true":
        return "remote"
    if str(env.get("CLAUDE_CODE_ENTRYPOINT") or "").strip() == "sdk-cli":
        return "print"
    if env.get("RONA_NIGHT_RUN"):
        return "night"
    if not desktop(env, plat):
        return "no_desktop"
    return ""


def claim(now=None):
    """this run's turn (the 10-minute rule) -> "" = it is this run's, written down now; "debounce" = a run started less than
    DEBOUNCE_S ago; "busy" = another run takes its turn this very moment. The lock file (made only if it is not there: one at a
    time on this PC) makes sessions that start together take turns: the first writes its time, every other one reads it"""
    now = time.time() if now is None else now
    os.makedirs(PROJ, exist_ok=True)
    fd = None
    for _ in range(2):
        try:
            fd = os.open(_p(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(_p(LOCK)) > LOCK_STALE_S:   # (left by a run that died: taken away, tried again)
                    os.remove(_p(LOCK))
                    continue
            except OSError:
                pass
            return "busy"
        except OSError:
            return "busy"
    if fd is None:
        return "busy"
    try:
        rec = _read(RUN)
        last = _num(rec.get("at")) if rec else None
        if last is None:                                  # (a record that cannot be read right now - another program holds it, or
            try:                                          #  a broken one: its time on disk counts - it blocks 10 minutes at most)
                last = os.path.getmtime(_p(RUN))
            except OSError:
                last = None
        if last is not None and abs(now - last) < DEBOUNCE_S:     # (abs: a time a moment ahead - rounding, the disk's clock - counts too;
            return "debounce"                                 #  one far ahead, a clock set back, never blocks for good)
        _write(RUN, {"at": round(now, 1), "did": "started"})
        return ""
    finally:
        os.close(fd)
        try:
            os.remove(_p(LOCK))
        except OSError:
            pass


def _done(did, why="", opened=(), at=None):
    """the run's own record, written whole (never read and written back: a read refused for a moment would lose its time) - `at` =
    when its turn was taken (the 10-minute rule counts from there); unknown: the record's own"""
    try:
        if at is None:
            at = _num((_read(RUN) or {}).get("at"))
        rec = {"at": round(at, 1)} if at is not None else {}
        rec.update(did=did, why=why, opened=list(opened), ended=round(time.time(), 1))
        _write(RUN, rec)
    except OSError:
        pass


# ------------------------------------------------------------------------------------------------ the log (projects/.autostart.log)
def log(line):
    """one line of what a run did, with its time (the last LOG_KEEP lines are kept) - never on the screen"""
    text = " ".join(str(line).split())
    if not text:
        return
    try:
        os.makedirs(PROJ, exist_ok=True)
        with open(_p(LOG), "a", encoding="utf-8", errors="replace") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{os.getpid()}] {text}\n")
        if os.path.getsize(_p(LOG)) > LOG_MAX:
            with open(_p(LOG), encoding="utf-8", errors="replace") as f:
                keep = f.readlines()[-LOG_KEEP:]
            with open(_p(LOG), "w", encoding="utf-8") as f:
                f.writelines(keep)
    except OSError:
        pass


class _ToLog:
    """stdout / stderr of the hook's run: every line goes to the log, none to the screen (app.open's start prints its waits)"""

    def __init__(self):
        self.buf = ""

    def write(self, s):
        self.buf += str(s)
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            log(line)
        return len(str(s))

    def flush(self):
        if self.buf.strip():
            log(self.buf)
        self.buf = ""

    def isatty(self):
        return False


# ------------------------------------------------------------------------------------------------ the studio's side: GET /api/windows
TRACKED = WINDOWS + ("reaper", "thumbs")           # (2026-12-08) windows that only SAY they are open (so a card / the switcher reuses them): never opened by Claude's start
_PAGES = {w: {} for w in TRACKED}                     # window -> {page id: (its last beat, an app window of its own)}
_WLOCK = threading.Lock()
_SEEN_AT = {}


def windows(beat=None, bye=None, page=None, app=False, here=True, up=None, now=None):
    """GET /api/windows (app/server.py): ?beat=<window>&id=<page>[&app=1] - that page is open (app = in an app window of its own),
    ?bye=<window>&id=<page> - it closes. Only a page of THIS PC counts (here). -> {"open": {window: its pages open now},
    "apps": {window: ... of them in an app window of their own}, "up": seconds this studio runs, "alive": ALIVE_S}"""
    now = time.time() if now is None else now
    wrote = None
    with _WLOCK:
        if here and isinstance(page, str) and PAGE_RE.fullmatch(page):
            if beat in _PAGES:
                pages = _PAGES[beat]
                pages[page] = (now, bool(app))
                while len(pages) > 32:                     # (never more than a few windows: the oldest beat goes)
                    pages.pop(min(pages, key=lambda k: pages[k][0]))
                wrote = beat
            elif bye in _PAGES:
                _PAGES[bye].pop(page, None)
        out, apps, more_o, more_a = {}, {}, {}, {}
        for w, pages in _PAGES.items():
            for k in [k for k, (t, _a) in pages.items() if not 0 <= now - t <= 2 * ALIVE_S]:
                del pages[k]
            live = [a for (t, a) in pages.values() if now - t <= ALIVE_S]
            (out if w in WINDOWS else more_o)[w], (apps if w in WINDOWS else more_a)[w] = len(live), sum(1 for a in live if a)
        if wrote and now - _SEEN_AT.get(wrote, 0) >= 20:    # (projects/.windows.json: at most one write a window every 20 s)
            _SEEN_AT[wrote] = now
            try:
                seen = _read(SEEN) or {}
                seen[wrote] = round(now, 1)
                _write(SEEN, seen)
            except OSError:
                pass
    return {"more": {"open": more_o, "apps": more_a}, "open": out, "apps": apps, "up": None if up is None else round(max(0.0, float(up)), 1), "alive": ALIVE_S}


# ------------------------------------------------------------------------------------------------ the hook's run
def booted():
    """when this PC started (epoch seconds) | None"""
    try:
        if os.name == "nt":
            import ctypes
            tick = ctypes.windll.kernel32.GetTickCount64
            tick.restype = ctypes.c_ulonglong
            return time.time() - tick() / 1000.0
        if sys.platform == "darwin":
            import subprocess
            out = subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL).stdout
            m = re.search(r"\bsec\s*=\s*(\d+)", out or "")
            return float(m.group(1)) if m else None
        with open("/proc/stat", encoding="ascii", errors="replace") as f:
            for ln in f:
                if ln.startswith("btime "):
                    return float(ln.split()[1])
    except Exception:                                     # noqa: BLE001 - unknown = the careful way (the windows get their GRACE_S)
        pass
    return None


def said_since_boot(boot=None):
    """did a window say it was open since this PC started (projects/.windows.json)? Unknown = yes (the careful way)"""
    last = [t for t in ((_read(SEEN) or {}).get(w) for w in WINDOWS) if _num(t) is not None]
    if not last:
        return False
    boot = booted() if boot is None else boot
    return boot is None or max(last) > boot - 60


def _ask(AO, port):
    """(GET /api/windows's answer | None, why not)"""
    code, ans = AO._http("/api/windows", port=port)
    if code == 404:
        return None, "old_studio"
    if code != 200 or not isinstance(ans, dict) or not isinstance(ans.get("open"), dict):
        return None, "no_answer"
    return ans, ""


def which_open(AO, port, app_windows, sleep=time.sleep, boot=None):
    """({window: open now}, why not) - the studio is asked; one that started less than GRACE_S ago first gives the windows open
    before it the rest of that time to say so (only when a window said so since this PC started). app_windows: count only pages in
    an app window of their own (Edge / Chrome are here)"""
    ans, why = _ask(AO, port)
    if ans is None:
        return None, why
    up = _num(ans.get("up"))
    if up is not None and up < GRACE_S and said_since_boot(boot):
        log(f"the studio runs since {up:.0f} s - waiting {GRACE_S - up:.0f} s for the windows that were open before it")
        sleep(GRACE_S - up)
        ans, why = _ask(AO, port)
        if ans is None:
            return None, why
    counts = ans.get("apps") if app_windows and isinstance(ans.get("apps"), dict) else ans["open"]
    return {w: bool(_num(counts.get(w)) or 0) for w in WINDOWS}, ""


def _studio(AO, sleep):
    """the studio answers on its port (started here, the way app.open starts it, when it did not) -> "" | no_studio | slow_studio"""
    if AO.running():
        return ""
    log("the studio is not running - starting it (app.open)")
    st = AO.start()
    if st is True:
        return ""
    if st != AO.WAITING:
        return "no_studio"
    waited = 0
    while waited < START_WAIT_S:                          # (it waits for the GPU install, or is slow to start: it serves by itself)
        sleep(5)
        waited += 5
        if AO.running():
            return ""
    return "slow_studio"


def run(env=None, now=None, AO=None, E=None, N=None, browser=None, launch=None, fallback=None, sleep=time.sleep, boot=None):
    """the hook's run -> what it did, in one word: opened | open (both were open already) | a WHY code. AO (app.open), E (app.editor),
    N (app.nicheapp), browser / launch / fallback (the window's own starters), sleep, boot: a selftest's stand-ins"""
    why = why_not(env)
    if why:
        log(f"no window: {WHY[why]}")
        return why
    at = time.time() if now is None else now
    why = claim(at)
    if why:
        log(f"no window: {WHY[why]}")
        return why
    if AO is None:
        from app import open as AO                        # noqa: N811 - (its PORT reads --port / RONA_PORT too)
    if E is None:
        from app import editor as E                       # noqa: N811
    if N is None:
        from app import nicheapp as N                     # noqa: N811
    browser = browser or (lambda: E.app_browser(background=True))     # (macOS: open -g - the browser is not brought to the front)
    port = AO.PORT
    why = _studio(AO, sleep)
    if not why:
        b = browser()
        state, why = which_open(AO, port, bool(b), sleep=sleep, boot=boot)
    if why:
        log(f"no window: {WHY[why]}")
        _done("nothing", why, at=at)
        return why
    opened = []
    for w in WINDOWS:
        if state[w]:
            log(f"the {NAMES[w]} window is open already - not opened again")
            continue
        url = E.window_url(None, port) if w == "editor" else N.window_url(None, port)
        E._own_window(url, NAMES[w], "", log, lambda: b, launch or E._launch, fallback)
        opened.append(w)
    _done("opened" if opened else "open", "", opened, at=at)
    return "opened" if opened else "open"


def _quiet():
    """the hook's run, QUIET: nothing on stdout / stderr - a SessionStart hook's output goes into Claude's context. Every line (and
    an error) goes to projects/.autostart.log"""
    keep = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = _ToLog()
    try:
        try:
            import signal
            signal.signal(signal.SIGHUP, signal.SIG_IGN)  # (macOS / Linux: the terminal that started Claude may close meanwhile)
        except (AttributeError, ValueError, OSError):
            pass
        try:
            run()
        except Exception as e:                            # noqa: BLE001 - written down, never shown
            log(f"stopped: {type(e).__name__}: {e}")
            _done("nothing", "error")
        sys.stdout.flush()
    finally:
        sys.stdout, sys.stderr = keep
    return 0


# ------------------------------------------------------------------------------------------------ the console
def _when(ts):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(float(ts)))
    except (TypeError, ValueError, OverflowError, OSError):
        return "?"


def status_lines():
    on = is_on()
    out = [f"Open the Editor and the Niche window when Claude starts: {'ON' if on else 'OFF'} - "
           + ("python -m app.autostart off stops it" if on else "python -m app.autostart on brings it back")]
    rec = _read(RUN) or {}
    if _num(rec.get("at")) is not None:
        did = rec.get("did")
        what = ("opened " + " and ".join(f"the {NAMES.get(w, w)} window" for w in rec.get("opened") or []) if did == "opened"
                else "both windows were open already" if did == "open"
                else WHY.get(rec.get("why"), "nothing") if did == "nothing" else "it did not finish (still running, or it was stopped)")
        out.append(f"Last run: {_when(rec['at'])} - {what}")
    else:
        out.append("Last run: none yet (it runs when a new Claude session starts in this folder)")
    if not can():
        out.append("This system opens no app window (no display): nothing opens here")
    out.append(f"What the runs did: {_p(LOG)}")
    return out


def main(a):
    cmd = a[0] if a else ""
    if cmd == "":
        return _quiet()
    if cmd in ("on", "off"):
        set_on(cmd == "on")
        if cmd == "on":
            print("The Editor and the Niche window open by themselves again when a new Claude session starts (at most once every "
                  "10 minutes; a window that is open is never opened twice). Stop it: python -m app.autostart off")
        else:
            print("The Editor and the Niche window no longer open by themselves when Claude starts. Open them yourself with "
                  "python -m app.editor open / python -m app.nicheapp open - or bring it back: python -m app.autostart on")
        return 0
    if cmd == "status":
        print("\n".join(status_lines()))
        return 0
    print(__doc__)
    return 0 if cmd in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # (console_output_selftest: a window title with an emoji prints as "?", never a crash)
    sys.exit(main(sys.argv[1:]))
