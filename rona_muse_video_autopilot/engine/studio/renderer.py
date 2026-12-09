# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The renderer - HyperFrames in node_modules + its headless Chrome: checked, and REPAIRED by itself in the background.

2026-11-23 (the owner's channel-workflow test, item 6, and the video-time study, item 2): the main PC's node_modules had been EMPTY for
6 days (package.json and package-lock.json untouched) and nothing said so - no page warning, no preflight line until a render ran.
The owner's Autopilot video reached its render request after its voice-over and stopped at once ("Preflight failed: HyperFrames is
not installed - run 'npm install'"); the run went to error. `npm ci` (the lock file: hyperframes 0.7.111, 39 s) + Try again fixed it.
Now:
  - studio.preflight, app.open, the studio itself (at its start, then every minute) and the start of every request (Autopilot's new
    video, the page pipeline, `app.status start`) check node_modules/hyperframes (its files and its own dependencies) and the headless
    Chrome HyperFrames renders with (`hyperframes browser ensure` puts it in ~/.cache/hyperframes/chrome) - so a missing renderer is
    found when the video STARTS, never after its voice-over - and put back what is missing IN THE BACKGROUND (a detached
    `python -m studio.renderer repair`, a few minutes): `npm ci --no-audit --no-fund` = the lock file's exact versions, never a plain
    `npm install` that could move the pinned version (a Mac: npm the same), then `browser ensure` when the Chrome is missing;
  - a render WAITS for a running repair ("waiting: installing the renderer") and goes on by itself (Autopilot's render step, the
    page pipeline, the console's render - studio.render_parts); the page says "Installing the renderer (a few minutes)";
  - a repair that fails says why in ONE line (no internet / npm missing / disk full / ...) with the one command to run, and the run
    waiting for it stops with that line - the headless Chrome's step with its own (Google's server, `browser ensure`). Never a silent
    loop: a failure is tried again only at a point of need (a new video, a render step, preflight, app.open, the command by hand), at
    most once every RETRY_S - the studio's own check never retries one;
  - a node_modules (or node_modules/hyperframes) that is a junction / symlink is NEVER repaired: npm ci deletes node_modules before it
    installs, and through a link that is the folder it points to (a builder PC's worktrees link the LIVE studio's renderer). One
    line says so; nothing is done. (Members have a plain folder.) Never two npm in one folder either: one repair at a time (its
    lock), and an install already writing node_modules (setup, npm by hand) is let end first - so is a render still running
    from a half-deleted node_modules (npm ci empties the folder before it installs).

  python -m studio.renderer [status]          the renderer's state in one line (exit 1 when it is not ready)
  python -m studio.renderer repair [--wait]   put it back now in the background (--wait: its result - or, after WAIT_BY_HAND s,
                                              "still installing": it goes on by itself, never cut off with a console call)

Tests: ROOT / HOME / NPM / NODE point at a fake root, a fake home and stub tools (start() hands them to the repair process as
--root / --home / --npm / --node). The tool's OWN folder is never repaired by itself with RONA_NO_RENDERER_REPAIR=1, nor - unless
by hand (`repair`) - when it is a linked git worktree (its .git is a file: a builder PC's worktree has no node_modules of its own,
and a suite run there must never start a real npm ci that outlives it); its line still says what is missing. A test's fake root
still is repaired."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import errno, glob, json, os, re, shutil, subprocess, sys, threading, time, types

CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # the tool's code (the repair process runs from here)
_HERE = CODE                        # (the real tool folder: a test may point CODE at a stand-in)
ROOT = CODE                         # the folder whose node_modules is checked and repaired (tests: a fake root)
HOME = None                         # None = this user's home (the headless Chrome: ~/.cache/hyperframes/chrome/...)
NPM = None                          # None = the npm of this PC (PATH, then Node.js' usual folders); tests: a stub that records its call
NODE = None                         # None = the node next to that npm / on PATH
WIN = os.name == "nt"
CMD = "npm ci --no-audit --no-fund"                     # THE repair: exactly the lock file's versions (never a plain npm install)
CHROME_CMD = "npx hyperframes browser ensure"           # the headless Chrome alone (what setup.ps1 / setup.sh run)
NODE_INSTALL = "winget install --id OpenJS.NodeJS.LTS -e" if WIN else "brew install node"
LOCK_CMD = "git checkout -- package.json package-lock.json"   # the tool's own copy of a deleted one (the update never puts it back)
CHOWN_CMD = 'sudo chown -R "$(whoami)" . ~/.npm'        # a Mac: the tool folder + npm's cache back to the member (a `sudo npm`)
CHROME_HOST = "storage.googleapis.com"                  # Google's server: `browser ensure` downloads the headless Chrome from it
HF_FILES = ("package.json", os.path.join("dist", "cli.js"), os.path.join("bin", "hyperframes.mjs"))
HF_BINS = ("hyperframes", "hyperframes.cmd") if WIN else ("hyperframes",)   # node_modules/.bin: what `npx --prefix ROOT hyperframes`
#                                   runs - npm links them after every package is unpacked (a cut-off install can lack them)
NPM_DONE = ".package-lock.json"     # node_modules/.package-lock.json: npm (7+) writes it LAST, and npm ci deletes it FIRST
ABOUT = "a few minutes"             # (npm ci: 39 s on the main PC, 211 s in a fresh folder on a builder PC; a missing Chrome +~150 MB)
WAITING = "waiting: installing the renderer (a few minutes) - it goes on by itself"
WAIT_BY_HAND = 100                  # s: `repair --wait` answers within this (Claude's console call is cut off after 2 minutes)
NPM_TIMEOUT = 15 * 60               # s: npm ci at most (39 s on the main PC; a slow line: minutes)
BROWSER_TIMEOUT = 15 * 60           # s: the headless Chrome's download at most (~150 MB)
GRACE = 120                         # s: a fresh lock counts as held while its process starts (the heartbeat keeps it fresh after that)
LOCK_MAX = 40 * 60                  # s: an older lock is stale whatever its pid says (npm and the Chrome have their own timeouts)
BEAT = 15                           # s between two heartbeats of a running repair (its lock file's time)
RETRY_S = 120                       # s: a failed repair is tried again at a point of need only this long after it ended
NEED_GB = 1.5                       # GB free before a repair starts (node_modules ~0.4 GB + npm's cache + the Chrome ~0.3 GB)
QUIET_S = 20                        # s: a node_modules with files in it written this recently = another install at work (let it end)
QUIET_MAX = 180                     # s: ... waited for at most this long
RENDER_WAIT_MAX = 30 * 60           # s: a render still running from a half-deleted node_modules is let end first, at most this long
RENDER_POLL = 15                    # s between two looks at it
WAIT_S = 30 * 60                    # s: a render waits this long at most for a repair (then its line)
OFF_ENV = "RONA_NO_RENDERER_REPAIR"
BY_HAND = False                     # main()'s `repair`: a linked git worktree's own folder is repaired too (never by itself)

# why a repair failed: code -> (why, the fix around its one command, the command). The page shows its own words for the code
# (renderer.why.<code>) + the command (status()["cmd"]). No line names a folder of this PC (they go to job.log, the run's card and
# bug reports).
PERM_WIN = ("Windows refused npm the renderer's files ({err}) - Windows Security's Controlled folder access (or an antivirus' "
            "ransomware shield) blocks Node.js in the tool folder, or the folder's rights do", "allow Node.js there (Windows "
            "Security > Ransomware protection > Allow an app through Controlled folder access: node.exe), then run in the tool "
            "folder: {cmd}", CMD)
PERM_MAC = ("npm was refused the renderer's files ({err}) - they (or npm's cache) belong to another user: a `sudo npm` made them "
            "root's", "give them back to you, in the tool folder (it asks for your password): {cmd} - the renderer then comes back "
            "by itself with the next video", CHOWN_CMD)
WHY = {
    "net": ("no internet - npm could not reach registry.npmjs.org", "once online, run in the tool folder: {cmd}", CMD),
    "cert": ("the secure connection to registry.npmjs.org was refused - an antivirus' HTTPS scanning (Avast, ...) or a proxy sits "
             "in between", "allow Node.js in it (or pause its HTTPS scanning for a minute), then run in the tool folder: {cmd}", CMD),
    "npm": ("npm is missing - Node.js is not installed on this PC (or not on its PATH)",
            "install it: {cmd} - the renderer then comes back by itself with the next video", NODE_INSTALL),
    "disk": ("the disk is full ({err}) - the renderer needs about 1.5 GB free",
             "free up space (tell Claude: free up disk space), then run in the tool folder: {cmd}", CMD),
    "busy": ("npm was refused the renderer's files ({err}) - a render or a preview that still runs holds them",
             "close it (or restart the PC), then run in the tool folder: {cmd}", CMD),
    "perm": PERM_WIN if WIN else PERM_MAC,             # (the system refused them - _why() picks this PC's at the time)
    "install": ("another install kept writing node_modules (setup, or npm run by hand) - two at once would break it",
                "let it end, then run in the tool folder: {cmd}", CMD),
    "lock": ("the tool folder lacks a file npm ci installs from ({err})", "put it back from the tool's own copy (the update never "
             "does), in the tool folder: {cmd} - the renderer then comes back by itself with the next video", LOCK_CMD),
    "timeout": ("npm did not finish in 15 min - a very slow or blocked connection", "run in the tool folder: {cmd}", CMD),
    "chrome": ("its headless Chrome could not be downloaded ({err})", "run in the tool folder: {cmd}", CHROME_CMD),
    "died": ("the repair stopped before it finished (.renderer/repair.log says why)", "run in the tool folder: {cmd}", CMD),
    "start": ("the repair could not start ({err})", "run in the tool folder: {cmd}", CMD),
    "other": ("npm stopped: {err}", "run in the tool folder: {cmd}", CMD),
}
# ... the same failures in the headless Chrome's step (part "chrome"): `browser ensure` downloads it from Google's server, never from
# npm's - and npm ci never brings it (no package of the lock file has an install script that does), so its command is CHROME_CMD
CHROME_WHY = {
    "net": ("no internet - its headless Chrome could not be downloaded from Google's server (" + CHROME_HOST + ")",
            "once online, run in the tool folder: {cmd}", CHROME_CMD),
    "cert": ("the secure connection to Google's server (" + CHROME_HOST + ") was refused while its headless Chrome downloaded - an "
             "antivirus' HTTPS scanning (Avast, ...) or a proxy sits in between",
             "allow Node.js in it (or pause its HTTPS scanning for a minute), then run in the tool folder: {cmd}", CHROME_CMD),
    "disk": ("the disk is full ({err}) - its headless Chrome needs about 0.5 GB free",
             "free up space (tell Claude: free up disk space), then run in the tool folder: {cmd}", CHROME_CMD),
    "timeout": ("its headless Chrome's download did not finish in 15 min - a very slow or blocked connection",
                "run in the tool folder: {cmd}", CHROME_CMD),
    "npm": ("Node.js is missing - it is not installed on this PC (or not on its PATH)",
            "install it: {cmd} - the renderer then comes back by itself with the next video", NODE_INSTALL),
    "died": (WHY["died"][0], WHY["died"][1], CHROME_CMD),
    "start": (WHY["start"][0], WHY["start"][1], CHROME_CMD),
}
# npm's own words -> the code (the first that matches; cert before net: "request to ... failed, reason: unable to get local issuer
# certificate" is the antivirus, not the internet). Files refused: EBUSY = held by another program; any EACCES / EPERM = the system
# refused them ("perm": a node_modules a `sudo npm` made root's on a Mac, Windows' Controlled folder access) - except a Windows EPERM
# while npm deletes / renames a file: a program holds it (a render that still runs has its .node file open) - classify()
_CLASSES = (
    ("disk", r"ENOSPC|no space left on device|not enough space on the disk|There is not enough space"),
    ("cert", r"UNABLE_TO_GET_ISSUER_CERT|SELF_SIGNED_CERT|CERT_UNTRUSTED|UNABLE_TO_VERIFY_LEAF_SIGNATURE|CERT_HAS_EXPIRED|"
             r"ERR_TLS_CERT|DEPTH_ZERO_SELF_SIGNED|unable to (get|verify) (the )?(local issuer|first) certificate|"
             r"self[- ]signed certificate|certificate (has expired|chain)"),
    ("net", r"ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|ETIMEDOUT|ENETUNREACH|EHOSTUNREACH|ENETDOWN|ESOCKETTIMEDOUT|"
            r"socket hang up|getaddrinfo|network connectivity|request to https?://\S+ failed|ERR_SOCKET|fetch failed"),
    ("busy", r"\bEBUSY\b|resource busy or locked"),
    ("perm", r"\bEACCES\b|\bEPERM\b|permission denied|operation not permitted"),
    ("npm", r"is not recognized as an internal or external command|command not found"),
)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")       # (a console's colours - HyperFrames' CLI colours its lines)
_LOCKINFO = {}                      # package-lock.json -> ((mtime, size), (HyperFrames' version, its own dependencies))


# ------------------------------------------------------------------ what is there
def _root(root=None):
    return os.path.abspath(root or ROOT)


def _sdir(root):
    return os.path.join(root, ".renderer")


def _paths(root):
    d = _sdir(root)
    return os.path.join(d, "repair.json"), os.path.join(d, "repair.lock"), os.path.join(d, "repair.log")


def is_link(p):
    """a junction or a symlink (a name-surrogate reparse point on Windows) - never a OneDrive placeholder, which is a reparse point
    too but no link"""
    try:
        if os.path.islink(p):
            return True
        j = getattr(os.path, "isjunction", None)          # (Python 3.12+)
        if j is not None and j(p):
            return True
        return bool(getattr(os.lstat(p), "st_reparse_tag", 0) & 0x20000000)   # IsReparseTagNameSurrogate
    except (OSError, ValueError):
        return False


def link_problem(root=None):
    """node_modules or node_modules/hyperframes is a link -> its path ('node_modules'), else '' (a plain folder, or none)"""
    root = _root(root)
    for rel in ("node_modules", os.path.join("node_modules", "hyperframes")):
        if is_link(os.path.join(root, rel)):
            return rel.replace(os.sep, "/")
    return ""


def _lock_file(root):
    return os.path.join(root, "package-lock.json")


def _lockinfo(root):
    """(HyperFrames' version in the lock file, the dependencies it needs itself) - ("", ()) when the lock file cannot be read"""
    p = _lock_file(root)
    try:
        s = os.stat(p)
        sig = (s.st_mtime_ns, s.st_size)
    except OSError:
        return "", ()
    hit = _LOCKINFO.get(p)
    if hit and hit[0] == sig:
        return hit[1]
    try:
        with open(p, encoding="utf-8") as f:
            ent = (json.load(f).get("packages") or {}).get("node_modules/hyperframes") or {}
        info = (str(ent.get("version") or ""), tuple(sorted(ent.get("dependencies") or {})))
    except (OSError, ValueError, AttributeError):
        info = ("", ())
    _LOCKINFO[p] = (sig, info)
    return info


def pinned(root=None):
    """HyperFrames' version in the lock file ('' = unknown)"""
    return _lockinfo(_root(root))[0]


def installed(root=None):
    """HyperFrames' version in node_modules/hyperframes/package.json - the one that renders ('' = unknown; studio/fastx.py reads
    the same file). The update never runs npm: a lock file that moves the pin leaves the old one here (the OK line names both)"""
    try:
        with open(os.path.join(_root(root), "node_modules", "hyperframes", "package.json"), encoding="utf-8-sig") as f:
            v = json.load(f)
        return str(v.get("version") or "") if isinstance(v, dict) else ""
    except (OSError, ValueError):
        return ""


def hf_ok(root=None):
    """node_modules/hyperframes is complete: its own files, npm's .bin shim the studio runs it through and every dependency it
    needs (an EMPTY node_modules, a folder half deleted, a cut-off install fail here - with _cut() for an npm ci cut off after
    HyperFrames' own files landed)"""
    root = _root(root)
    nm = os.path.join(root, "node_modules")
    hf = os.path.join(nm, "hyperframes")
    if not all(os.path.isfile(os.path.join(hf, f)) for f in HF_FILES):
        return False
    if not all(os.path.isfile(os.path.join(nm, ".bin", b)) for b in HF_BINS):   # (no shim: `npx --prefix ROOT hyperframes` fails -
        return False                                                         #  or fetches an unpinned HyperFrames from the registry)
    return all(os.path.isfile(os.path.join(nm, d, "package.json")) or os.path.isfile(os.path.join(hf, "node_modules", d, "package.json"))
               for d in _lockinfo(root)[1])


def chrome_ok(home=None):
    """the headless Chrome HyperFrames renders with is on this PC: its own cache (~/.cache/hyperframes/chrome - `browser ensure`),
    puppeteer's (HyperFrames looks there too), or a browser the member set in HYPERFRAMES_BROWSER_PATH / PRODUCER_HEADLESS_SHELL_PATH"""
    h = home or HOME
    if not h:
        for v in ("HYPERFRAMES_BROWSER_PATH", "PRODUCER_HEADLESS_SHELL_PATH"):
            if os.environ.get(v) and os.path.isfile(os.environ[v]):
                return True
        h = os.path.expanduser("~")
    return any(glob.glob(os.path.join(h, ".cache", base, "chrome-headless-shell", "*", "*", "chrome-headless-shell*"))
               for base in (os.path.join("hyperframes", "chrome"), "puppeteer"))


def _pending(root):
    return os.path.join(_sdir(root), "npm-ci.pending")


def _cut(root):
    """the repair's npm ci began and never ended whole (a failure, its timeout, a kill, a shutdown) and no npm finished since: its
    own marker (.renderer/npm-ci.pending: written right before npm ci, removed only when it ends whole - never repair.json's step,
    which the next start() overwrites) + no node_modules/.package-lock.json (npm writes it LAST, npm ci deletes it first).
    HyperFrames' own files may all be there while a package of theirs is not. A whole npm ci by hand writes .package-lock.json:
    the marker no longer counts then"""
    root = _root(root)
    return os.path.isfile(_pending(root)) and not os.path.isfile(os.path.join(root, "node_modules", NPM_DONE))


def missing(root=None, home=None):
    """what the renderer lacks: [] / ["hyperframes"] / ["chrome"] / both"""
    return ([] if hf_ok(root) and not _cut(root) else ["hyperframes"]) + ([] if chrome_ok(home) else ["chrome"])


def _noun(miss):
    """(what is missing, its verb now, its verb before)"""
    if miss == ["chrome"]:
        return "the renderer's headless Chrome", "is", "was"
    if "chrome" in miss:
        return "HyperFrames (node_modules) and its headless Chrome", "are", "were"
    return "HyperFrames (node_modules/hyperframes)", "is", "was"


def _fix_cmd(miss):
    return CMD if "hyperframes" in miss else CHROME_CMD


# ------------------------------------------------------------------ the repair's files
def _read(p):
    try:
        from studio import jsonio as JIO
        v = JIO.read_json(p, None)
    except Exception:                                    # noqa: BLE001
        v = None
    return v if isinstance(v, dict) else {}


def _write_state(root, **d):
    try:
        from studio import jsonio as JIO
        JIO.write_json(_paths(root)[0], d, indent=1, ensure_ascii=True)
    except Exception:                                    # noqa: BLE001 - a state that cannot be written never stops the repair
        pass


def _alive(pid):
    """is this process still running? (never os.kill(pid, 0) on Windows: there it ends the process)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if WIN:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259            # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


_HELD_ERR = {errno.EACCES, errno.EAGAIN, errno.EDEADLK, getattr(errno, "EDEADLOCK", errno.EDEADLK)}


def _held_path(root):
    return os.path.join(_sdir(root), "repair.held")


def _os_lock(fd):
    """the OS lock of fd's byte 0, now or never (Windows msvcrt, elsewhere flock - studio/jsonio.py's way) - raises OSError"""
    if WIN:
        import msvcrt
        os.lseek(fd, 0, 0)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _os_unlock(fd):
    try:
        if WIN:
            import msvcrt
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass


def _hold(root, tries=20):
    """(2026-11-27, the review) the running repair's OS lock on .renderer/repair.held, held for its whole life: the OS frees it when
    the process ends (a crash, a kill, a shutdown, a Mac zombie) - and never while the PC sleeps, as a heartbeat's age would ->
    its fd (freed by _unhold), or None (no lock here: the heartbeat and the pid judge it, as before)"""
    try:
        fd = os.open(_held_path(root), os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o666)
    except OSError:
        return None
    for _ in range(tries):                               # (a status() that looks at it holds it for a moment)
        try:
            _os_lock(fd)
            return fd
        except OSError as e:
            if e.errno not in _HELD_ERR:
                break
        time.sleep(0.05)
    os.close(fd)
    return None


def _unhold(fd):
    if fd is not None:
        _os_unlock(fd)
        try:
            os.close(fd)
        except OSError:
            pass


def _held(root):
    """a running repair holds its OS lock right now (looked at by taking it for a moment when it is free)"""
    try:
        fd = os.open(_held_path(root), os.O_RDWR | getattr(os, "O_BINARY", 0))
    except OSError:
        return False
    try:
        _os_lock(fd)
    except OSError as e:
        return e.errno in _HELD_ERR
    else:
        _os_unlock(fd)
        return False
    finally:
        os.close(fd)


def _lock_live(root):
    """a repair holds this root's lock right now: a fresh lock (its start: GRACE), its process' OS lock (held for its whole life - a
    PC that slept past LOCK_MAX keeps it), or - a lock without one (an older repair's, a disk without locks) - a heartbeat under
    LOCK_MAX whose process still runs"""
    lp = _paths(root)[1]
    try:
        age = time.time() - os.path.getmtime(lp)
    except OSError:
        return False
    if age < GRACE or _held(root):
        return True
    lk = _read(lp)
    return not lk.get("held") and age < LOCK_MAX and _alive(lk.get("pid"))


def _write_lock(lp, pid, held=False):
    """the lock now names pid (write + replace - tried again ~2 s while a reader holds it on Windows); held = its process holds the
    OS lock too: after GRACE only that judges it (a pid used again by another program never keeps a dead repair's lock)"""
    from studio import jsonio as JIO
    JIO.write_json(lp, dict({"pid": int(pid), "t": time.time()}, **({"held": 1} if held else {})), indent=None, ensure_ascii=True)


def _take_lock(root, pid):
    """the repair lock for pid -> True; False = a repair holds it (or the folder refuses the file)"""
    from studio.fslock import excl_open, drop_stale
    lp = _paths(root)[1]
    os.makedirs(os.path.dirname(lp), exist_ok=True)
    for _ in range(2):
        try:
            fd = excl_open(lp)
        except FileExistsError:
            if _lock_live(root) or not drop_stale(lp):
                return False
            continue
        except OSError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": int(pid), "t": time.time()}, f)
        return True
    return False


def _drop_lock(root, pids=None):
    """the lock goes - only when it names one of pids (None: whoever wrote it)"""
    lp = _paths(root)[1]
    try:
        if pids is None or int(_read(lp).get("pid") or 0) in set(pids) | {0}:
            os.remove(lp)
    except (OSError, ValueError, TypeError):
        pass


# ------------------------------------------------------------------ the state, in one line
def _why(code, part=""):
    """a failure's (why, fix, command): the headless Chrome step's own when it has one (part "chrome"), a refusal by the system in
    this PC's words (Windows / a Mac), else WHY's"""
    if part == "chrome" and code in CHROME_WHY:
        return CHROME_WHY[code]
    if code == "perm":
        return PERM_WIN if WIN else PERM_MAC
    return WHY.get(code) or WHY["other"]


def fail_line(code, err="", part=""):
    why, fix, cmd = _why(code, part)
    return ("RENDERER: the renderer could not be installed: " + why.replace("{err}", err or "?") + " - " + fix.replace("{cmd}", cmd))


def _stands(root, s, miss):
    """(2026-11-27, the review) a stored failure still stands: what it was about is still missing and its cause is still there. It is
    over once the member did what its line says (put the files back, installed Node.js, repaired HyperFrames by hand while its
    Chrome is what is left): status() then says "missing" and the studio's own watch starts what is left - whose own failure is
    final again (never a loop: each case needs its cause to have changed)"""
    part = "chrome" if s.get("part") == "chrome" else ""
    if ("chrome" if part else "hyperframes") not in miss:
        return False
    code = s.get("code")
    if code == "lock":
        return not all(os.path.isfile(os.path.join(root, f)) for f in ("package.json", "package-lock.json"))
    if code == "npm":                                    # (npm missing, or npm's own "'node' is not recognized": both npm AND node)
        npm = _which_npm()
        node = _which_node(npm)
        return not (npm and os.path.isfile(npm) and node and os.path.isfile(node))
    return True


def status(root=None, home=None):
    """the renderer's state - only reads, never starts anything:
    {"state": "ok" | "running" | "failed" | "missing" | "link" | "off", "line": one line for the console, "what": [what is missing],
     "code" + "cmd": a failure's code and its command, "since" / "at": when the repair started / ended}"""
    root = _root(root)
    miss = missing(root, home)
    noun, now, was = _noun(miss)
    lk = link_problem(root)
    if lk:                                               # (never a repair here: a working link is simply a working renderer)
        if not miss:
            return {"state": "ok", "what": [], "line": "RENDERER: OK - HyperFrames through the link " + lk + " and its headless Chrome"}
        return {"state": "link", "what": miss, "line": "RENDERER: " + noun + " " + now + " missing, and " + lk + " is a link to another "
                "folder (a builder PC's worktree) - never repaired through a link (npm ci would empty the folder it points to): "
                "repair that folder, or link this one to a working renderer"}
    s = _read(_paths(root)[0])
    if _lock_live(root):                                 # (also while its files look whole: npm may still be finishing)
        how = miss or [w for w in (s.get("what") or []) if w in ("hyperframes", "chrome")]
        src = (("from the lock file (" + CMD + ")" + (", then its headless Chrome from Google's server" if "chrome" in how else ""))
               if not how or "hyperframes" in how else "from Google's server (" + CHROME_CMD + ")")
        return {"state": "running", "what": miss, "since": s.get("started") or time.time(), "step": s.get("step") or "",
                "line": "RENDERER: installing the renderer (" + ABOUT + ") - " + (noun + " " + was + " missing, so it is" if miss else
                        "it is") + " put back by itself in the background " + src + "; the studio's renders (the page, Autopilot, "
                        "python -m studio.render_parts) wait for it and go on by themselves - do not run npm yourself"}
    if not miss:
        v, pin = installed(root), pinned(root)
        return {"state": "ok", "what": [], "line": "RENDERER: OK - HyperFrames" + (" " + v if v else "")
                + (" (the lock file pins " + pin + ")" if v and pin and v != pin else "") + " and its headless Chrome"}
    if s.get("state") == "running":                      # its lock is gone or stale and it never wrote its end: it died (a shutdown)
        s = dict(s, state="failed", code="died", ended=s.get("started") or 0, line="", part="chrome" if miss == ["chrome"] else "")
    if s.get("state") == "failed" and _stands(root, s, miss):
        code = s.get("code") if s.get("code") in WHY else "other"
        part = "chrome" if s.get("part") == "chrome" else ""     # (the headless Chrome's step: its own command)
        return {"state": "failed", "what": miss, "code": code, "cmd": _why(code, part)[2], "at": float(s.get("ended") or 0),
                "line": s.get("line") or fail_line(code, s.get("err") or "", part)}
    off = _off(root)
    if off:
        how = ("a git worktree, a builder PC's): put it back by hand: python -m studio.renderer repair --wait" if off == "worktree"
               else "the 48-hour update rule stops this copy): tell Claude: update - the renderer is put back by itself after it"
               if off == "update" else off + "): run in the tool folder: " + _fix_cmd(miss))
        return {"state": "off", "what": miss, "line": "RENDERER: " + noun + " " + now + " missing - not repaired by itself in this "
                "folder (" + how}
    return {"state": "missing", "what": miss, "line": "RENDERER: " + noun + " " + now + " missing - it is put back by itself in the "
            "background (" + _fix_cmd(miss) + ") at the next check"}


def _off(root):
    """why the tool's OWN folder is not repaired by itself ('' = it is; a test's fake root always is): RONA_NO_RENDERER_REPAIR=1, or -
    unless by hand (BY_HAND: `repair`) - a linked git worktree ("worktree": its .git is a file). A builder PC's worktree has no
    node_modules of its own: a suite run there (preflight, app.status start, app.open, a test studio) must never start a real npm ci
    (~0.4 GB, the network, the CPU) that outlives it. Members' tool folders are plain clones (.git is a folder)"""
    root = _root(root)
    if os.path.normcase(root) != os.path.normcase(os.path.abspath(CODE)):
        return ""
    if os.environ.get(OFF_ENV) == "1":
        return OFF_ENV + "=1"
    if not BY_HAND and os.path.isfile(os.path.join(root, ".git")):
        return "worktree"
    if os.path.normcase(root) == os.path.normcase(os.path.abspath(_HERE)):   # (the real tool folder only - never a test's stand-in)
        try:                                             # the 48-hour update rule stops this copy (and this process holds no pass for
            import rona_license as _yl                    # its children): the repair's own process would be refused at its import
            if _yl.update_stop(root=root):               # and read as "died" - the update bar says what to do, and the renderer is
                return "update"                          # put back by itself after the update
        except Exception:                                # noqa: BLE001
            pass
    return ""


def public(root=None, home=None):
    """what the page's bar needs (GET /api/version "renderer"): the state, a failure's code + its command, when a repair started"""
    try:
        st = status(root, home)
    except Exception:                                    # noqa: BLE001 - the page never breaks on it
        return {"state": "ok"}
    out = {"state": st["state"]}
    for k in ("code", "cmd", "since"):
        if st.get(k):
            out[k] = st[k]
    return out


# ------------------------------------------------------------------ start / ensure / wait
def ensure(root=None, home=None, why="", retry=False):
    """the check every caller makes: a renderer that lacks something is put back in the background - unless a repair runs, it is
    no folder to repair (a link, RONA_NO_RENDERER_REPAIR here), or an earlier repair failed. retry=True (a point of need: a new
    video, a render step, preflight, app.open) tries a failed one again once it ended RETRY_S ago; retry="now" (the member's own
    Try again: a click, never a loop) at once; the studio's own check never does (no loop). -> status() after it"""
    _npm_on_path()
    st = status(root, home)
    s = st["state"]
    if s == "missing" or (s == "failed" and retry and (retry == "now" or time.time() - float(st.get("at") or 0) >= RETRY_S)):
        start(root, home, why)
        st = status(root, home)
    return st


def _npm_on_path():
    """(2026-11-27, the review) npm found only in Node.js' usual folder - Node.js installed after this studio started, which keeps its
    old PATH: that folder goes on THIS process' PATH. The renders start npx by name (on Windows a bare name is looked up in this
    process' own PATH) and their children inherit it - before, the next video still failed at its render after "install it"."""
    if NPM:
        return
    try:
        npm = _which_npm()
        d = os.path.dirname(os.path.abspath(npm)) if npm else ""
        path = os.environ.get("PATH", "")
        if d and os.path.isdir(d) and os.path.normcase(d) not in {os.path.normcase(p.strip('"').rstrip("\\/"))
                                                                  for p in path.split(os.pathsep) if p}:
            os.environ["PATH"] = d + os.pathsep + path
    except Exception:                                    # noqa: BLE001 - never stops a check
        pass


def start(root=None, home=None, why=""):
    """the repair, started in the background (a detached `python -m studio.renderer repair`: it outlives a console call) -> True
    when this call started it; False = one runs already, the folder is a link, or it is off here (RONA_NO_RENDERER_REPAIR)"""
    root = _root(root)
    if _off(root) or link_problem(root):
        return False
    miss = missing(root, home)
    part = "chrome" if miss == ["chrome"] else ""       # (a start that fails: the command of what is missing)
    try:
        os.makedirs(_sdir(root), exist_ok=True)
    except OSError as e:
        err = _scrub(_etext(e), root)[:160]
        _write_state(root, state="failed", code="start", part=part, err=err, ended=time.time(), line=fail_line("start", err, part))
        return False
    if not _take_lock(root, os.getpid()):
        return False
    # (written BEFORE the process starts: its own first write, a moment later, is never overwritten by this one)
    _write_state(root, state="running", step="starting", pid=0, started=time.time(), why=str(why)[:80], what=miss)
    try:
        p = _spawn(root, home, why)
    except Exception as e:                               # noqa: BLE001
        _drop_lock(root)
        err = _scrub(_etext(e), root)[:160]
        _write_state(root, state="failed", code="start", part=part, err=err, ended=time.time(), why=str(why)[:80],
                     line=fail_line("start", err, part))
        return False
    try:
        _write_lock(_paths(root)[1], p.pid)              # (its process from now on: a studio that lives for days never holds it)
    except OSError:
        pass
    return True


_LAUNCHER = r"""
import os, subprocess, sys
log, cwd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
with open(log, "wb") as f:
    kw = dict(cwd=cwd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
    if os.name == "nt":
        fl = 0x08000000 | 0x00000200
        try:
            p = subprocess.Popen(args, creationflags=fl | 0x01000000, **kw)
        except OSError:
            p = subprocess.Popen(args, creationflags=fl, **kw)
    else:
        p = subprocess.Popen(args, start_new_session=True, **kw)
print("SPAWNED %d" % p.pid, flush=True)
"""


def _spawn(root, home, why):
    """the repair's own process, started through a short-lived launcher that exits at once (app.open's spawn_detached way): the
    repair is then no child of the caller, so a console call stopped meanwhile (Claude's 2-minute limit, Esc - a stopped call
    kills its whole process tree) never takes it along. The launcher is plain Python (no studio import, no licence check of its
    own); the direct start is the fallback -> an object with the repair's .pid"""
    args = [sys.executable, "-m", "studio.renderer", "repair", "--locked", "--root", root, "--why", str(why)[:80] or "check"]
    for k, v in (("--home", home or HOME), ("--npm", NPM), ("--node", NODE)):
        if v:
            args += [k, v]
    try:
        r = subprocess.run([sys.executable, "-c", _LAUNCHER, _paths(root)[2], CODE] + args, capture_output=True, text=True,
                           errors="replace", timeout=60, stdin=subprocess.DEVNULL, **({"creationflags": 0x08000000} if WIN else {}))
        m = re.search(r"^SPAWNED (\d+)\s*$", r.stdout or "", re.M)
        if m:
            return types.SimpleNamespace(pid=int(m.group(1)))
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    lf = open(_paths(root)[2], "wb")
    try:
        kw = dict(cwd=CODE, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT)
        if WIN:
            fl = 0x08000000 | 0x00000200                 # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(args, creationflags=fl | 0x01000000, **kw)     # + CREATE_BREAKAWAY_FROM_JOB
            except OSError:                              # (this process' job does not allow a breakaway)
                return subprocess.Popen(args, creationflags=fl, **kw)
        return subprocess.Popen(args, start_new_session=True, **kw)
    finally:
        lf.close()


def wait(root=None, home=None, timeout=WAIT_S, say=None, cancel=None, poll=3.0, why="render"):
    """a render about to start: a missing renderer is put back first (one more try of a failed repair) and a running repair is
    waited for - say(WAITING) once, cancel() asked every poll s -> None = ready (or cancelled: the caller looks at its own flag),
    else the one line why not (the render stops with it: a failure, a link, a repair that did not end in `timeout` s). Never a
    second try inside the wait"""
    st = ensure(root, home, why=why, retry=True)
    said, waited = False, 0.0                            # (the time really waited: a PC that sleeps meanwhile never uses it up)
    while st["state"] == "running":
        if say and not said:
            say(WAITING)
            said = True
        if cancel is not None and cancel():
            return None
        if waited > timeout:
            return ("RENDERER: the renderer's install did not finish in " + str(max(1, int(timeout // 60))) + " min - it may still "
                    "be running (python -m studio.renderer says) - else run in the tool folder: "
                    + _fix_cmd(st.get("what") or ["hyperframes"]))
        time.sleep(poll)
        waited += poll
        st = status(root, home)
    return None if st["state"] == "ok" else st["line"]


# ------------------------------------------------------------------ the repair itself (its own process)
def _scrub(text, root):
    """no folder of this PC in a line (the user name is in it): the tool folder -> <tool folder>, the home -> ~ - each also as an
    error's repr() writes it (an OSError's str(): 'C:\\\\Users\\\\<name>\\\\...') and with forward slashes"""
    t = str(text or "")
    for p, rep in ((root, "<tool folder>"), (CODE, "<tool folder>"), (os.path.expanduser("~"), "~")):
        if p and len(p) > 3:
            for form in dict.fromkeys((p.replace("\\", "\\\\"), p, p.replace("\\", "/"))):
                t = re.sub(re.escape(form), lambda m: rep, t, flags=re.I if WIN else 0)
    return " ".join(t.split())


def _etext(e):
    """an exception in a few words - an OSError as its own words + the file's NAME, never its folder (str() of one writes the whole
    path through repr())"""
    if isinstance(e, OSError) and e.strerror:
        names = [os.path.basename(str(f).rstrip("\\/")) for f in (e.filename, e.filename2) if f]
        return f"{type(e).__name__}: {e.strerror}" + (f" ({', '.join(names)})" if names else "")
    return f"{type(e).__name__}: {e}"


def classify(out):
    """npm's output (or `browser ensure`'s) -> (code, its error in a few words)"""
    out = _ANSI.sub("", out or "")
    for code, pat in _CLASSES:
        if re.search(pat, out, re.I):
            break
    else:
        code = "other"
    if (code == "perm" and WIN and re.search(r"\bEPERM\b", out) and not re.search(r"\bEACCES\b", out)
            and re.search(r"\b(unlink|rename|rmdir)\b", out)):
        code = "busy"                                    # (Windows: a file npm deletes / renames is held - a render still runs)
    errs = [re.sub(r"^\s*npm (ERR!|error)\s+", "", l).strip() for l in out.splitlines() if re.match(r"\s*npm (ERR!|error)\s+\S", l)]
    errs = [e for e in errs if "complete log of this run" not in e and not e.startswith("A complete log")]
    says = [e for e in errs if not re.match(r"(code|syscall|errno|path|dest|signal|command|cwd)\s", e)]
    err = " / ".join((says or errs)[:2]) or (out.strip().splitlines() or ["?"])[-1].strip()
    return code, err[:160]


def _chrome_err(out):
    """`browser ensure`'s own error in a few words: its "Failed to download chrome-headless-shell <version>: <why>" line (the lines
    after it are advice), else its last line"""
    lines = [ln.strip() for ln in _ANSI.sub("", out or "").splitlines() if ln.strip()]
    return (next((ln for ln in lines if "failed to download" in ln.lower()), "") or (lines[-1] if lines else "?"))[:160]


def _ca_env():
    """NODE_OPTIONS with --use-system-ca: node trusts this PC's own certificates (where an antivirus' HTTPS scanning puts its root)"""
    return {"NODE_OPTIONS": (os.environ.get("NODE_OPTIONS", "") + " --use-system-ca").strip()}


def _npm_cache():
    """npm's cache folder: npm_config_cache, else npm's own default (%LOCALAPPDATA%\\npm-cache / ~/.npm)"""
    c = os.environ.get("npm_config_cache") or os.environ.get("NPM_CONFIG_CACHE")
    if c:
        return c
    if WIN and os.environ.get("LOCALAPPDATA"):
        return os.path.join(os.environ["LOCALAPPDATA"], "npm-cache")
    return os.path.join(os.path.expanduser("~"), ".npm")


def _low_disk(root, home, miss):
    """(2026-11-27, the review) the first drive the repair writes to with less than NEED_GB free -> "<n> GB free" (+ whose drive),
    "" = enough. npm ci writes node_modules (the tool folder's drive) AND npm's cache; the Chrome goes to the home's .cache - each
    may be another drive (before: only the tool folder's was looked at, then npm ci emptied node_modules and hit ENOSPC)"""
    where = [(root, "")]
    if "hyperframes" in miss:
        where.append((_npm_cache(), "npm's cache"))
    if "chrome" in miss:
        where.append((os.path.join(home or HOME or os.path.expanduser("~"), ".cache"), "the headless Chrome's cache"))
    seen = set()
    for p, what in where:
        q = os.path.abspath(p)
        while not os.path.exists(q) and os.path.dirname(q) != q:    # (a cache not made yet: its nearest folder's drive)
            q = os.path.dirname(q)
        try:
            dev = os.stat(q).st_dev
            if dev in seen:
                continue
            seen.add(dev)
            free = shutil.disk_usage(q).free / 1e9
        except OSError:
            continue
        if free < NEED_GB:
            return f"{free:.1f} GB free" + (" on the drive of " + what if what else "")
    return ""


def _which_npm():
    """npm of this PC - PATH first, then Node.js' usual folders (a studio started outside a login shell misses Homebrew's)"""
    if NPM:
        return NPM
    for n in (("npm.cmd", "npm") if WIN else ("npm",)):
        p = shutil.which(n)
        if p:
            return p
    cands = ([os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "nodejs", "npm.cmd"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "nodejs", "npm.cmd")] if WIN else
             ["/opt/homebrew/bin/npm", "/usr/local/bin/npm", os.path.expanduser("~/.volta/bin/npm")])
    return next((c for c in cands if c and os.path.isfile(c)), None)


def _which_node(npm):
    if NODE:
        return NODE
    if npm:
        c = os.path.join(os.path.dirname(npm), "node.exe" if WIN else "node")
        if os.path.isfile(c):
            return c
    return shutil.which("node")


def _env(tool, home=None, extra=None):
    e = dict(os.environ)
    if tool:                                             # (npm.cmd / the npm script start the node next to them)
        e["PATH"] = os.path.dirname(os.path.abspath(tool)) + os.pathsep + e.get("PATH", "")
    e.update(npm_config_update_notifier="false", npm_config_fund="false", npm_config_audit="false", npm_config_progress="false")
    h = home or HOME
    if h:                                                # (a test's fake home: the Chrome goes where chrome_ok(home) looks)
        e["USERPROFILE" if WIN else "HOME"] = h
    e.update(extra or {})
    return e


def _kill_tree(p):
    try:
        if WIN:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=30)
        else:
            import signal
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    except Exception:                                    # noqa: BLE001
        try:
            p.kill()
        except OSError:
            pass


def _run(args, cwd, env, timeout, say):
    """args -> (exit code | "timeout" | "missing", its output); every line goes to the repair's log as it comes"""
    try:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace",
                             **({"creationflags": 0x08000000} if WIN else {"start_new_session": True}))
    except FileNotFoundError:
        return "missing", ""
    except OSError as e:
        return 1, str(e)
    out = []

    def pump():
        for ln in p.stdout:
            out.append(ln)
            say("  | " + ln.rstrip())
    t = threading.Thread(target=pump, daemon=True)
    t.start()
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(p)
        t.join(5)
        return "timeout", "".join(out)
    t.join(10)
    return p.returncode, "".join(out)


def _system_ca(node, cwd):
    """this node can read the PC's own certificates (--use-system-ca: Node 22.15+ / 23.8+) - where an antivirus' HTTPS scanning
    puts its root certificate (Avast)"""
    if not node:
        return False
    try:
        r = subprocess.run([node, "--use-system-ca", "-e", "0"], cwd=cwd, capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                           **({"creationflags": 0x08000000} if WIN else {}))
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _other_install(nm, say):
    """another install writes node_modules right now (setup.ps1's npm install, npm ci run by hand): two npm at once in one folder
    would break it - wait until it has been quiet for QUIET_S (QUIET_MAX at most) -> True when it still writes. An EMPTY or missing
    node_modules (the owner's PC) never waits"""
    t0, said = time.time(), False
    while True:
        try:
            names = os.listdir(nm)
            age = time.time() - max([os.path.getmtime(nm)] + [os.path.getmtime(os.path.join(nm, n)) for n in names[:400]])
        except (OSError, ValueError):
            return False
        if not names or age >= QUIET_S:
            return False
        if time.time() - t0 > QUIET_MAX:
            return True
        if not said:
            say("[renderer] node_modules is being written right now (another install?) - its end is waited for first")
            said = True
        time.sleep(3)


def _node_lines():
    """the command line of every node process on this PC (Windows: node.exe's; elsewhere every process') - read as UTF-8, so an
    accented folder name stays as it is -> [] when it cannot be told"""
    try:
        if WIN:
            ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" "
                  "| ForEach-Object { $_.CommandLine }")
            o = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=60, stdin=subprocess.DEVNULL, creationflags=0x08000000)
        else:
            o = subprocess.run(["ps", "-A", "-o", "args="], capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=30, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return []
    return (o.stdout or "").splitlines()


def count_renders(lines, root):
    """(2026-11-27, the review's MUST) how many of these command lines are HyperFrames running from root's node_modules. The studio
    starts every render as `npx --prefix ROOT hyperframes render`: npx's own line carries --prefix ROOT hyperframes, and npm's bin
    shim runs node <ROOT>\\node_modules\\.bin\\\\..\\hyperframes\\bin\\hyperframes.mjs (Windows) or node
    <ROOT>/node_modules/.bin/hyperframes (a Mac) - before, only <ROOT>/node_modules/hyperframes itself was matched, so no real
    render was ever seen and npm ci could empty node_modules under one"""
    r = re.escape(os.path.normcase(os.path.abspath(root)).rstrip("\\/"))
    pat = re.compile(r + r"[\\/]+node_modules[\\/]+(?:\.bin[\\/]+(?:\.\.[\\/]+)?)?hyperframes\b"
                     r"|--prefix\s+[\"']?" + r + r"[\\/]*[\"']?\s+hyperframes\b")
    return sum(1 for ln in lines if pat.search(os.path.normcase(ln)))


def renders_running(root):
    """HyperFrames renders running right now from THIS folder's node_modules -> how many (0 when it cannot be told)"""
    return count_renders(_node_lines(), root)


_NPM_INSTALL = re.compile(r"npm(?:-cli\.js)?[\"']?\s+(?:ci|install|i|add|update)(?:\s|$)", re.I)


def count_npm_installs(lines):
    """how many of these command lines are an npm install at work (npm ci / install / i / add / update: by hand, setup's)"""
    return sum(1 for ln in lines if _NPM_INSTALL.search(ln))


def _npm_busy(say):
    """(2026-11-27, the review) another npm install runs on this PC right now - npm ci by hand from the red bar's line, setup's npm
    install: two npm in one node_modules break it, and a process' folder cannot be read, so any npm install is let end first
    (QUIET_MAX at most) -> True when one still runs"""
    t0, said = time.time(), False
    while count_npm_installs(_node_lines()):
        if time.time() - t0 > QUIET_MAX:
            return True
        if not said:
            say("[renderer] another npm install runs on this PC right now - its end is waited for first")
            said = True
        time.sleep(3)
    return False


def _render_running(root, say):
    """a half-deleted node_modules (HyperFrames' own files there, a dependency gone) may still serve a render that runs: npm ci
    empties the folder first, so that render is let end (RENDER_WAIT_MAX at most) -> True when it still runs. An empty one never
    waits (nothing can render from it)"""
    hf = os.path.join(root, "node_modules", "hyperframes")
    if not all(os.path.isfile(os.path.join(hf, f)) for f in HF_FILES):
        return False
    t0, said = time.time(), False
    while renders_running(root):
        if time.time() - t0 > RENDER_WAIT_MAX:
            return True
        if not said:
            say("[renderer] a render still runs from this node_modules - its end is waited for first")
            said = True
        time.sleep(RENDER_POLL)
    return False


class _Beat(threading.Thread):
    """the running repair's heartbeat: its lock file's time, every BEAT s"""
    def __init__(self, lp):
        super().__init__(daemon=True)
        self.lp, self.halt = lp, threading.Event()

    def run(self):
        while not self.halt.wait(BEAT):
            try:
                os.utime(self.lp, None)
            except OSError:
                pass


def repair(root=None, home=None, why="", locked=False, say=None):
    """put back what the renderer lacks, here and now (the background process start() runs; by hand: `repair`) -> status() after it"""
    root = _root(root)
    say = say or (lambda m: print(m, flush=True))
    lp = _paths(root)[1]
    os.makedirs(_sdir(root), exist_ok=True)
    if not locked and not _take_lock(root, os.getpid()):
        say("[renderer] a repair is running already - it ends by itself")
        return status(root, home)
    held = _hold(root)                                   # (its OS lock for its whole life: liveness a PC's sleep never breaks)
    try:
        _write_lock(lp, os.getpid(), held=held is not None)   # (locked: start() took it for this process)
    except OSError:
        pass
    beat = _Beat(lp)
    beat.start()
    try:
        _repair_steps(root, home, why, say)
    except Exception as e:                               # noqa: BLE001 - never a repair left "running" without its end
        err = _scrub(_etext(e), root)[:160]
        _write_state(root, state="failed", code="other", err=err, ended=time.time(), line=fail_line("other", err))
        say("[renderer] " + fail_line("other", err))
    finally:
        beat.halt.set()
        _drop_lock(root, {os.getpid(), os.getppid()})   # (whichever of its pids the lock names: start() writes the .venv launcher's,
        #                                                  this process its own - never a lock another repair took meanwhile)
        _unhold(held)
    return status(root, home)


def _repair_steps(root, home, why, say):
    t0 = time.time()
    st = {"state": "running", "pid": os.getpid(), "started": t0, "why": str(why)[:80]}

    def put(**kw):
        st.update(kw)
        _write_state(root, **st)

    def fail(code, err="", part=""):
        err = _scrub(err, root)[:160]
        put(state="failed", code=code, part=part, err=err, ended=time.time(), line=fail_line(code, err, part))
        say("[renderer] " + fail_line(code, err, part))

    miss = missing(root, home)
    if not miss:
        put(state="done", ended=time.time(), what=[])
        say("[renderer] nothing to repair: HyperFrames and its headless Chrome are there")
        return
    if link_problem(root):                               # (start() never starts one through a link; a repair by hand neither)
        put(state="link", ended=time.time(), what=miss)
        say("[renderer] " + link_problem(root) + " is a link to another folder: never repaired through a link - nothing done")
        return
    noun, _now, was = _noun(miss)
    put(what=miss, step="checks")
    say("[renderer] repairing: " + noun + " " + was + " missing (" + (str(why)[:80] or "check") + ")")
    npm = _which_npm()
    node = _which_node(npm)
    ca = {}                                              # NODE_OPTIONS once npm ci needed --use-system-ca (the Chrome step too)
    if "hyperframes" in miss:
        gone = [f for f in ("package.json", "package-lock.json") if not os.path.isfile(os.path.join(root, f))]
        if gone:
            return fail("lock", ", ".join(gone))
        low = _low_disk(root, home, miss)
        if low:
            return fail("disk", low)
        if not npm:
            return fail("npm")
        if _other_install(os.path.join(root, "node_modules"), say) or _npm_busy(say):
            return fail("install")
        if _render_running(root, say):
            return fail("busy", "a render from this node_modules ran for 30 min more")
        if hf_ok(root):                                  # (that other install put it back)
            miss = missing(root, home)
            if not miss:
                put(state="done", ended=time.time(), step="", what=[])
                say("[renderer] another install put HyperFrames back - nothing left to do")
                return
    if "hyperframes" in miss:
        put(step="npm ci")
        try:                                             # (its marker: _cut - removed only when npm ci ends whole)
            open(_pending(root), "w").close()
        except OSError:
            pass
        say("[renderer] " + CMD + " (the lock file: HyperFrames " + (pinned(root) or "?") + ")")
        args = [npm, "ci", "--no-audit", "--no-fund"]
        rc, out = _run(args, root, _env(npm, home), NPM_TIMEOUT, say)
        if rc == "missing":
            return fail("npm")
        if rc == "timeout":
            return fail("timeout")
        code, err = classify(out) if rc else ("", "")
        if rc and code == "cert" and _system_ca(node, root):   # an antivirus' HTTPS scan: once more with the PC's own certificates
            say("[renderer] the secure connection was refused - once more with this PC's own certificates (--use-system-ca)")
            ca = _ca_env()
            rc, out = _run(args, root, _env(npm, home, ca), NPM_TIMEOUT, say)
            if rc == "timeout":
                return fail("timeout")
            code, err = classify(out) if rc else ("", "")
        if rc:
            return fail(code, "npm: no space left on the disk" if code == "disk" else err)
        if not hf_ok(root):
            return fail("other", "npm ci ended, but node_modules/hyperframes is still incomplete")
        try:
            os.remove(_pending(root))
        except OSError:
            pass
    if not chrome_ok(home):                              # (its own reasons and command: Google's server, browser ensure - never npm's)
        put(step="the headless Chrome")
        if not node:
            return fail("npm", part="chrome")
        args = [node, os.path.join(root, "node_modules", "hyperframes", "bin", "hyperframes.mjs"), "browser", "ensure"]

        def browser_ensure(extra):
            """-> ("" = the Chrome is there | "missing" | "timeout" | the failure's code, its error in a few words)"""
            say("[renderer] its headless Chrome: hyperframes browser ensure (from Google's server)"
                + (" - with this PC's own certificates" if extra else ""))
            rc_, out_ = _run(args, root, _env(node, home, extra), BROWSER_TIMEOUT, say)
            if rc_ in ("missing", "timeout"):
                return rc_, ""
            if not rc_:
                return ("", "") if chrome_ok(home) else ("chrome", "browser ensure ended, but its Chrome is not in its cache")
            code_ = classify(out_)[0]
            return code_, ("no space left for its download" if code_ == "disk" else _chrome_err(out_))
        code, err = browser_ensure(ca)
        if code == "cert" and not ca and _system_ca(node, root):  # an antivirus' HTTPS scan, as for npm ci: once more with them
            say("[renderer] the secure connection to Google's server was refused - once more with this PC's own certificates "
                "(--use-system-ca)")
            ca = _ca_env()
            code, err = browser_ensure(ca)
        if code == "missing":
            return fail("npm", part="chrome")
        if code == "timeout":
            return fail("timeout", part="chrome")
        if code:
            return fail(code if code in ("net", "cert", "disk") else "chrome", err, part="chrome")
    put(state="done", ended=time.time(), step="", took=round(time.time() - t0, 1))
    say(f"[renderer] done in {time.time() - t0:.0f} s: HyperFrames " + (pinned(root) or "") + " and its headless Chrome are back")


# ------------------------------------------------------------------ the console
def _arg(a, name):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else None


def main(a):
    global HOME, NPM, NODE, BY_HAND
    cmd = a[0] if a and not a[0].startswith("--") else "status"
    root = _arg(a, "--root")
    HOME, NPM, NODE = _arg(a, "--home") or HOME, _arg(a, "--npm") or NPM, _arg(a, "--node") or NODE
    if cmd == "status":
        st = status(root)
        print(st["line"])
        return 0 if st["state"] == "ok" else 1
    if cmd != "repair":
        print(__doc__)
        return 2
    if "--locked" in a:                                  # (the background process start() runs)
        st = repair(root, why=_arg(a, "--why") or "", locked=True)
        return 0 if st["state"] == "ok" else 1
    BY_HAND = True                                       # (by hand: a git worktree's own folder too - never RONA_NO_RENDERER_REPAIR)
    st = status(root)
    if st["state"] in ("ok", "link", "off"):
        print(st["line"])
        return 0 if st["state"] == "ok" else 1
    if st["state"] != "running":
        start(root, why="by hand")                       # (by hand: never held back by an earlier failure)
        st = status(root)
    if "--wait" not in a or st["state"] != "running":
        print(st["line"])
        return 0 if st["state"] in ("ok", "running") else 1
    print("[renderer] " + WAITING, flush=True)
    why = wait(root, why="by hand", timeout=WAIT_BY_HAND)
    st = status(root)
    if st["state"] == "running":                         # (answered inside Claude's 2-minute call - the repair goes on by itself)
        print("RENDERER: still installing (" + ABOUT + ") - it goes on by itself in the background; look again in a minute: "
              "python -m studio.renderer")
        return 0
    print(why or st["line"])
    return 0 if not why else 1


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
