# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Automatic updates twice a day (members never have to type "update" again).

  python studio/autoupdate.py install       turn it on (Windows: Task Scheduler, Mac: launchd) + run once now
  python studio/autoupdate.py remove        turn it off
  python studio/autoupdate.py status        on / off, catches up after sleep, on battery, paused since + the last runs
  python studio/autoupdate.py status --json the status file (.autoupdate/status.json)
  python studio/autoupdate.py run           one update now (what the schedule runs: run --by task)
  python studio/autoupdate.py run --gate    the update the licence check / the studio starts (rona_license.update_gate)
  python studio/autoupdate.py hold [min]    Claude's guided update: the automatic runs wait (30 min at most, 3 a day)
  python studio/autoupdate.py release       the automatic runs go on

run = `git pull --ff-only <Rona's GitHub, github.com/xazansth/Rona> main` (no prompts: the repository is public; slow lines
finish: low-speed limits + a 2-hour ceiling), then `pip install -r requirements.txt` only when that file changed, then - when the
pull changed app/ or studio/ and the studio page server is running - it restarts the studio (POST /api/restart; skipped while a
page job runs: the page then shows a Restart banner), since a running server keeps its old code and the new tabs would be blank.

A member's own edits to the tool's files (2026-11-15: ONE line a member's PC appended to library/fonts/LICENSES.md froze it on an
old version for 4 days - every 12-hourly pull refused): each edited file the update also changes is merged in memory first
(3-way, line ends as the copy has them; --union only for the list files in UNION, never code; a merged .py / .json / .js must
still parse). All clean -> a copy of the edits goes to .autoupdate/backup/<time>/, the files are stashed (only them), the tested
commit is fast-forwarded and the tested results are written back - the member's edit is kept, the log says so. An edited file
the update REMOVES (2026-11-21: a release leaves out the dev-only files, e.g. a selftest a member once fixed) goes the same way
minus the write-back: the edit stays in that git stash entry (never dropped) and the backup. Leftovers of an
interrupted update (a file another program held open) are cleared the same way. Anything else (a conflict, a binary / renamed
file, a file of their own in the way, their own commits, an unfinished merge, the licence files) changes NOTHING: the run
is skipped and .autoupdate/status.json says since when and why (after 2 skipped runs the studio page shows a yellow bar; the
licence check prints UPDATES PAUSED). Never reset / checkout / clean / stash -a; git-ignored files (projects/, user_styles/,
.env, the licence) are never touched. Only the official repository counts (git remote get-url: an insteadOf redirect too).
The facts of every attempt also go to <git common dir>/rona-update.json (the 48-hour rule in rona_license.py reads both).
Standalone on purpose (no studio imports), so it runs from the scheduler without a console."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "autoupdate.log")
TASK = "AutoBRollStudioUpdate"
LABEL = "com.rona.studio.update"
PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")
EVERY_H = 12
STUDIO_PORT = 8765                                                     # the studio page server (python -m app.server)
OFFICIAL = re.compile(r"^(?:[a-z+]+://)?(?:[A-Za-z0-9._~%+][A-Za-z0-9._~%+:-]*@)?github\.com[:/](?:xazansth)"
                      r"/rona(?:\.git)?/?$", re.I)       # (a user part never starts with "-": no URL git reads as an option)
UNION = {"library/fonts/LICENSES.md", "library/sfx/CREDITS-cc0.md", "library/3d/CREDITS", "app/static/clipstyles/CREDITS.txt",
         "app/static/headcast/CREDITS.txt", "studio/stickman/LICENSES-third-party.md", "studio/talkfx/LICENSES-third-party.md",
         "library/talkfx/models/NOTICE.md"}                            # line lists only: merged with --union - never code
PROTECTED = ("rona_license.py", "studio/__init__.py", "app/__init__.py", "studio/autoupdate.py", "LICENSE", "licenses/")
MAX_REPAIR_FILES, MAX_REPAIR_BYTES = 20, 5_000_000
CARRIES = ("removed",)                                                 # what a repair carries besides merged edits ("removed":
#                                                                        an edited file the update removes - its edit stays in git
#                                                                        stash + the backup); read from this file before an update
#                                                                        may remove files - never drop a name
GIT_CEILING_S, LS_REMOTE_S, STALE_INDEX_LOCK_S = 7200, 60, 3600
NET = ("-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=300")   # a stalled download stops, a slow one finishes
HOLD_MIN, HOLDS_A_DAY = 30, 3
KEEP_BACKUPS = 10
EXTRA_ENV = {}                                                         # tests only (never read from the environment)
STASH_ID = ("-c", "user.name=Rona Studio", "-c", "user.email=autoupdate@localhost")   # (git stash needs a name: most
NO_WINDOW = 0x08000000 if os.name == "nt" else 0                       #  members never set one) / CREATE_NO_WINDOW
LOCAL_KINDS = {"edits", "untracked", "diverged", "detached", "unmerged", "lock", "locked"}
HINTS = {"locked": "a program has one of the studio's files open ({file}) - close renders or restart the studio / the PC",
         "transfer": "the download from GitHub broke off (an unsteady connection) - it tries again later",
         "corrupt": "this copy's git data is damaged - tell Claude: update (git checks it and downloads it again; your projects stay)",
         "disk": "the disk is full - free some space, then tell Claude: update",
         "rewritten": "the update's history was rewritten on GitHub - tell Claude: update (a one-time move onto it; your changes are kept)",
         "detached": "your copy is not on its main branch - tell Claude: update",
         "ownership": "git does not trust this folder - tell Claude: update",
         "tls": "this computer's security software (or a company network) blocks GitHub's certificate - tell Claude: update",
         "proxy": "the proxy of this network blocks GitHub - tell Claude: update",
         "slow": "the download was too slow - it tries again later",
         "unmerged": "an unfinished merge blocks it - tell Claude: update",
         "lock": "git is busy (index.lock) - it tries again later",
         "noremote": "this folder is not connected to Rona's GitHub (github.com/xazansth/Rona) - tell Claude: connect me to GitHub"}


def _sd(*p):
    """a path in this copy's .autoupdate/ folder (git-ignored)"""
    return os.path.join(ROOT, ".autoupdate", *p)


def _log(msg):
    line = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {msg}"
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        L = open(LOG, encoding="utf-8").read().splitlines()
        if len(L) > 400:
            open(LOG, "w", encoding="utf-8").write("\n".join(L[-300:]) + "\n")
    except OSError:
        pass
    try:
        print(line)
    except (OSError, ValueError):                                      # (pythonw: no console)
        pass


def _py(gui=False):
    v = os.path.join(ROOT, ".venv", "Scripts" if os.name == "nt" else "bin")
    for n in (["pythonw.exe"] if gui and os.name == "nt" else []) + (["python.exe"] if os.name == "nt" else ["python3", "python"]):
        if os.path.exists(os.path.join(v, n)):
            return os.path.join(v, n)
    return sys.executable


# ------------------------------------------------------------------ files
def _jr(p):
    """a JSON file -> its dict, {} on any problem (missing, damaged, a folder where the file should be)"""
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _jw(p, d):
    """write a JSON file atomically (temp + replace; Windows: another process has it open -> written in place)"""
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1)
        try:
            os.replace(tmp, p)
        except PermissionError:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1)
            try:
                os.remove(tmp)
            except OSError:
                pass
        return True
    except OSError:
        return False


def _read_text(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ""


def _gitdirs(root=None):
    """(git dir, common git dir) of a copy from its files (worktrees too), (None, None) without .git"""
    root = root or ROOT
    gd = os.path.join(root, ".git")
    if os.path.isfile(gd):
        t = _read_text(gd)
        gd = t[7:].strip() if t.startswith("gitdir:") else ""
        if gd and not os.path.isabs(gd):
            gd = os.path.normpath(os.path.join(root, gd))
    if not gd or not os.path.isdir(gd):
        return None, None
    common, cd = gd, _read_text(os.path.join(gd, "commondir"))
    if cd:
        common = cd if os.path.isabs(cd) else os.path.normpath(os.path.join(gd, cd))
    return gd, common


def _status():
    return _jr(_sd("status.json"))


def _status_put(**kw):
    s = _status()
    s.update(kw, v=2)
    _jw(_sd("status.json"), s)
    return s


def _recp():
    _gd, common = _gitdirs()
    return os.path.join(common, "rona-update.json") if common else None


def _rec():
    p = _recp()
    return _jr(p) if p else {}


def _rec_put(**kw):
    p = _recp()
    if not p:
        return {}
    r = _rec()
    r.update(kw, v=2)
    _jw(p, r)
    return r


# ------------------------------------------------------------------ git
_SSH = {}


def _env():
    """git's environment: no GIT_* the member's shell set (GIT_DIR, GIT_INDEX_FILE ... would point every call elsewhere), no
    prompts, English words (the hints read them), replace refs and grafts off (they fake ancestry), ssh never asks"""
    keep = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_SYSTEM")
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_") or k.upper() in keep
         or k.upper().startswith("GIT_SSL_")}
    e.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C", GIT_NO_REPLACE_OBJECTS="1", GIT_GRAFT_FILE=os.devnull,
             GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="advice.graftFileDeprecated", GIT_CONFIG_VALUE_0="false",   # (its hint, unasked)
             GIT_LITERAL_PATHSPECS="1",                        # (a path is a path: "a[1].md" never also stashes "a1.md")
             GIT_HTTP_LOW_SPEED_LIMIT="1000", GIT_HTTP_LOW_SPEED_TIME="300")   # (these beat any http.<url>.lowSpeed* key in a config)
    if ROOT not in _SSH:
        try:
            r = subprocess.run(["git", "config", "core.sshCommand"], cwd=ROOT, capture_output=True, text=True, timeout=20, env=e,
                               stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
            _SSH[ROOT] = bool((r.stdout or "").strip())
        except Exception:                                              # noqa: BLE001 - unknown: never override theirs
            _SSH[ROOT] = True
    if not _SSH[ROOT]:                                                 # (the variable would override the member's own setting)
        e["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
    e.update(EXTRA_ENV)
    return e


def _git(*a, timeout=120, raw=False, net=False, cfg=()):
    """one git call in this copy -> CompletedProcess (raw: bytes). net: the low-speed limits + the 2-hour ceiling"""
    args = ["git", *cfg, *(NET if net else ()), *a]
    kw = {} if raw else {"text": True, "encoding": "utf-8", "errors": "replace"}
    return subprocess.run(args, cwd=ROOT, capture_output=True, timeout=GIT_CEILING_S if net else timeout, env=_env(),
                          stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, **kw)


def _ok(*a, **k):
    """git's stdout when it worked, else None (never raises)"""
    try:
        r = _git(*a, **k)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _rev(ref):
    s = _ok("rev-parse", "--verify", "-q", ref + "^{commit}")
    return s.strip() if s else None


def _official():
    """(remote, url) of Rona's repository - `git remote get-url` (it applies url.*.insteadOf: a redirect is seen), origin
    first; None when no remote is it"""
    out = _ok("remote")
    names = sorted((x.strip() for x in (out or "").splitlines() if x.strip()), key=lambda n: n != "origin")
    for n in names:
        u = (_ok("remote", "get-url", n) or "").strip()
        if u and OFFICIAL.match(u):
            return n, u
    return None


def _track(r):
    return f"refs/remotes/{r}/main"


def _gitpath(name):
    s = _ok("rev-parse", "--git-path", name)
    p = (s or "").strip()
    return p if not p or os.path.isabs(p) else os.path.normpath(os.path.join(ROOT, p))


def _fetched(t0, track):
    """did the pull's fetch work? FETCH_HEAD written in this run with the official main's line"""
    p = _gitpath("FETCH_HEAD")
    try:
        if not p or os.path.getsize(p) <= 0 or os.path.getmtime(p) < t0 - 2:
            return False
        lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return False
    sha = _rev(track) or "-"
    for ln in lines:
        parts = ln.split("\t")
        if len(parts) >= 3 and parts[0] == sha:
            m = re.match(r"branch 'main' of (.+)$", parts[2].strip())
            if m and OFFICIAL.match(m.group(1).strip()):
                return True
    return False


def _hash(p):
    try:
        return hashlib.sha1(open(os.path.join(ROOT, p), "rb").read()).hexdigest()
    except OSError:
        return ""


# ------------------------------------------------------------------ why a pull was refused
KINDS = (   # (kind, words) - _refusal's order names the refusal (lower-case text, git's own file lists left out)
    ("auth", ("repository not found", "authentication failed", "could not read username", "invalid username or password",
              "permission denied (publickey)", "remote: permission to")),
    ("disk", ("no space left on device", "not enough space on the disk", "there is not enough space", "disk quota exceeded")),
    ("corrupt", ("is corrupt", "index file corrupt", "bad signature 0x", "fatal: bad object", "unable to read tree", "loose object",
                 "object file", "invalid sha1 pointer", "bad index file", "error: inflate", "unable to read sha1 file",
                 "fatal: packfile", "error: packfile", "does not point to a valid object", "did not receive expected object")),
    ("locked", ("unable to unlink", "unable to create", "invalid argument", "deletion of directory")),
    ("unmerged", ("unmerged", "not concluded your merge", "merge_head exists")),
    ("lock", ("index.lock",)),
    ("detached", ("not currently on a branch",)),
    ("edits", ("your local changes to the following files would be overwritten",)),
    ("untracked", ("untracked working tree files would be",)),
    ("diverged", ("not possible to fast-forward", "diverg")),
    ("ownership", ("dubious ownership",)),
    ("git_broken", ("xcrun: error", "invalid active developer path")),
    ("slow", ("operation too slow", "curl 28", "operation timed out after")),
    ("transfer", ("rpc failed", "early eof", "unexpected disconnect", "index-pack failed", "remote end hung up",
                  "transfer closed with outstanding read data", "was not closed cleanly")),   # (a line that broke off mid-download)
    ("tls", ("ssl certificate", "certificate verify", "unable to get local issuer", "schannel", "gnutls", "ssl_error", "ssl routines")),
    ("proxy", ("proxy",)),
    ("network", ("could not resolve host", "failed to connect", "timed out", "connection refused", "network is unreachable",
                 "connection reset", "connection was reset", "couldn't connect")),
    ("noremote", ("does not appear to be a git repository", "no such remote", "couldn't find remote ref")),
)


def _kinds(text):
    """every refusal kind the output names (one pull can name local edits AND files in the way) - git's tab-indented file lists
    are left out (2026-11-15 review: an edit to studio/netproxy.py read as "proxy" and was never repaired)"""
    low = "\n".join(x for x in (text or "").splitlines() if not x.startswith("\t")).lower()
    out = set()
    for kind, words in KINDS:
        if any(w in low for w in words):
            out.add(kind)
    if re.search(r"returned error: (5\d\d|429|408)\b", low):
        out.add("server")
    elif re.search(r"returned error: 4\d\d\b", low):
        out.add("auth")
    if "permission denied" in low and "permission denied (publickey)" not in low:
        out.add("locked")
    if "auth" in out and ("repository not found" in low or "not found" in low and "repository" in low):
        out.add("notfound")
    return out


def _refusal(err, out=""):
    """-> (kind, github_answered): what blocked the pull (the first kind of KINDS that matches)"""
    text = "\n".join(x for x in (err, out) if x)
    ks = _kinds(text)
    order = ["notfound", "auth", "disk", "corrupt", "lock", "locked", "unmerged", "detached", "edits", "untracked", "diverged",
             "ownership", "git_broken", "server", "slow", "transfer", "tls", "proxy", "network", "noremote"]
    for k in order:
        if k in ks:
            return k, k in ("auth", "notfound", "server")
    return "other", False


def _why(err, out="", kind=None, files=None):
    """what a failed pull's log line says: its reason + the hint. git's reason is often not its last line - under the files a
    member's own edits block it, git ends with "Aborting" (2026-11-10: a member's log said only "skipped: Aborting" for days, no
    hint) - so the hints read the whole output, the member's own changes first (a fetch line's commit id may hold "403"), the
    files git lists in the way (its tab-indented lines) are named, and the reason quoted is git's last fatal / error line.
    kind (run's refusal kind): the plain hint of the newer kinds (a file held open, not on a branch, ...)"""
    text = "\n".join(x for x in (err, out) if x)
    low = text.lower()
    lines = [x.strip() for x in (err or out or "").splitlines() if x.strip()]
    last = next((x for x in reversed(lines) if x.lower().startswith(("fatal:", "error:"))), lines[-1] if lines else "unknown error")
    gfiles = list(dict.fromkeys(x.strip() for x in text.splitlines() if x.startswith("\t") and x.strip()))
    if kind in ("rewritten", "disk", "corrupt", "transfer"):          # (their own words: never "your own changes" / "connect")
        return f"{last} - " + HINTS[kind]
    if any(k in low for k in ("overwritten", "would be removed", "diverg", "not possible")):
        if gfiles:
            names = ", ".join(gfiles[:3]) + (f" and {len(gfiles) - 3} more" if len(gfiles) > 3 else "")
            return f"your own changes to the tool's files block it ({names}) - tell Claude: update"
        return f"{last} - your own changes to the tool's files block it: tell Claude: update"
    if any(k in low for k in ("not found", "authentication", "could not read")) or re.search(r"\b403\b", low):
        return f"{last} - tell Claude: connect me to GitHub"
    if kind == "git_broken":
        return f"{last} - " + ("run xcode-select --install" if sys.platform == "darwin" else "git needs a repair - tell Claude: set up my PC")
    if kind in HINTS:
        m = re.search(r"'([^']+)'", last)
        f = (files or [None])[0] or (m.group(1) if m else "a studio file")
        return f"{last} - " + HINTS[kind].format(file=f)
    return last


# ------------------------------------------------------------------ the lock + Claude's hold
class _Lock:
    """this copy's update lock: an OS file lock on .autoupdate/lock (freed when the process ends - no stale takeover, no PID
    reuse problem). ok False = another update runs. A lock FILE that cannot be opened at all (read-only, a folder in its place,
    a read-only disk) is never "another update runs" (2026-11-15 review: that froze every update without a word): the git dir's
    rona-update.lock instead, and with neither the run goes on without one (unusable = the path that failed; git's own index.lock
    still guards git)."""

    def __init__(self, wait=0):
        self.wait, self.fd, self.ok, self.unusable = wait, None, False, None

    def _open(self):
        common = _gitdirs()[1]
        for p in (_sd("lock"), os.path.join(common, "rona-update.lock") if common else None):
            if not p:
                continue
            try:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                return os.open(p, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644), p
            except OSError:
                self.unusable = self.unusable or p
        return None, None

    def __enter__(self):
        t0 = time.time()
        while True:
            fd, _p = self._open()
            if fd is None:                                             # (no lock file can be used: the run goes on without one)
                self.ok = True
                return self
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, 0)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.fd, self.ok = fd, True
                try:                                                   # (for humans only)
                    os.lseek(fd, 1, 0)
                    os.write(fd, json.dumps({"pid": os.getpid(), "at": int(time.time())}).encode() + b"\n")
                except OSError:
                    pass
                return self
            except OSError:
                if fd is not None:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
            if time.time() - t0 >= self.wait:
                return self
            time.sleep(1)

    def __exit__(self, *a):
        if self.fd is not None:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(self.fd, 0, 0)
                    msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None
        return False


def _hold():
    """Claude's hold as this copy keeps it: in the git record (release never resets the day's count - 2026-11-15 review: release +
    hold every 29 minutes kept every update waiting); hold.json only for a folder without git"""
    h = _rec().get("hold") if _recp() else _jr(_sd("hold.json"))
    return h if isinstance(h, dict) else {}


def _held(now=None):
    h = _hold()
    now = time.time() if now is None else now
    try:
        until = float(h.get("until") or 0)
    except (TypeError, ValueError):
        return False
    return now < until <= now + HOLD_MIN * 60 + 5


def hold(minutes=HOLD_MIN):
    """Claude's guided update (stash / pull / pop by hand): the automatic runs wait - at most 30 min, 3 holds a day"""
    minutes = max(1, min(HOLD_MIN, int(minutes)))
    h, today = _hold(), datetime.date.today().isoformat()
    n = int(h.get("n") or 0) if h.get("day") == today else 0
    if n >= HOLDS_A_DAY:
        print(f"refused: already {n} holds today - update now with: python studio/autoupdate.py run")
        return 1
    rec = {"until": time.time() + minutes * 60, "by": "claude", "day": today, "n": n + 1}
    if _recp():
        _rec_put(hold=rec)
    _jw(_sd("hold.json"), rec)                                         # (for people reading the folder; the record decides)
    print(f"held for {minutes} min: the automatic updates wait (python studio/autoupdate.py release when done)")
    return 0


def release():
    h = _hold()
    if _recp() and h:
        _rec_put(hold=dict(h, until=0))                                # (the day's count stays)
    try:
        os.remove(_sd("hold.json"))
    except OSError:
        pass
    print("released: the automatic updates go on")
    return 0


# ------------------------------------------------------------------ run
def run(gate=False, by="run"):
    """one update -> 0 updated / up to date, 1 refused or skipped, 3 another update runs"""
    with _Lock(wait=60 if gate else 0) as lk:
        if not lk.ok:
            _log("skipped: another update is running")
            return 3
        if lk.unusable and lk.fd is None:
            _log(f"the update lock cannot be used ({lk.unusable}) - this run goes on without it")
            _status_put(lock_unusable=str(lk.unusable)[-200:])
        elif lk.fd is not None and _status().get("lock_unusable"):
            _status_put(lock_unusable=None)
        try:
            return _run(gate, by)
        finally:
            try:
                _fix_schedule()
            except Exception:                                          # noqa: BLE001 - the schedule check never fails a run
                pass


def _attempt(by, ok, **kw):
    """the facts of this attempt for the 48-hour rule (rona_license reads them) - an attempt ran, so no update is stuck"""
    _rec_put(last_try=time.time(), last_try_by=by, last_try_ok=ok, busy_since=None, **kw)


def _run(gate, by):
    now = time.time()
    if by in ("task", "studio", "check", "local") and _held(now):
        _log("skipped: Claude is updating this copy by hand")
        _status_put(last_run=now, last_run_by=by, last_result="held")
        if _gitdirs()[1]:                                              # (kind "held": holds in a row count after 2 h - the day's
            r = _rec()                                                 #  3 holds of 30 min never get there)
            hs = (r.get("kind_since") or {}).get("held") if isinstance(r.get("kind_since"), dict) else None
            _attempt(by, False, err="held: Claude is updating this copy by hand", kind="held", kind_since={"held": hs or now},
                     streak_since=r.get("streak_since") or now)
        return 1
    _finish_pending()
    if not os.path.exists(os.path.join(ROOT, ".git")):
        _log("skipped: this folder is not connected to GitHub yet - tell Claude: connect me to GitHub")
        _status_put(last_run=now, last_run_by=by, last_result="no_git")
        return 1
    try:
        off = _official()
    except (OSError, subprocess.SubprocessError) as e:
        return _refused(by, "git_broken", f"git did not run ({e})", fetched=False)
    if not off:
        if _ok("--version") is None:
            return _refused(by, "git_broken", "git did not run (is git installed?)", fetched=False)
        return _refused(by, "noremote", "fatal: no remote of this folder is Rona's GitHub (github.com/xazansth/Rona)",
                        fetched=False)
    remote, url = off
    track = _track(remote)
    if _ok("symbolic-ref", "-q", "HEAD") is None:
        return _refused(by, "detached", "fatal: You are not currently on a branch.", fetched=False)
    if (_ok("rev-parse", "--is-shallow-repository") or "").strip() == "true":
        try:
            r = _git("fetch", "--unshallow", remote, net=True)
            if r.returncode:
                _log(f"the shallow copy could not get its history ({_why(r.stderr, r.stdout)}) - it tries again later")
        except (OSError, subprocess.SubprocessError) as e:
            _log(f"the shallow copy could not get its history ({e})")
    il = _gitpath("index.lock")
    try:
        age = now - os.path.getmtime(il) if il and os.path.exists(il) else -1
        if age > STALE_INDEX_LOCK_S:
            os.remove(il)
            _log(f"removed a stale git lock (index.lock, {age / 3600:.1f} h old)")
    except OSError:
        pass
    t0, before, req = time.time(), _rev("HEAD"), _hash("requirements.txt")
    try:
        r = _git("pull", "--ff-only", remote, "main", net=True)
    except subprocess.TimeoutExpired:
        return _refused(by, "slow", "the download took longer than 2 hours", fetched=False)
    except OSError as e:
        return _refused(by, "git_broken", f"git did not run ({e})", fetched=False)
    if r.returncode == 0:
        return _success(by, before, req, gate)
    err, out = r.stderr or "", r.stdout or ""
    kind, gh = _refusal(err, out)
    kinds = _kinds(err + "\n" + out)
    fetched = _fetched(t0, track)
    fix = None
    if kind == "tls" and os.name == "nt":                              # a.: once each, nothing kept
        fix = (("-c", "http.sslBackend=schannel"), "the update works through the Windows certificate store - tell Claude: update "
               "to keep it")
    elif kind in ("network", "proxy"):
        if _own_proxy(remote, url):                                    # (a dead proxy left in git's settings / the environment:
            fix = (("-c", f"remote.{remote}.proxy="), "the update works without this PC's proxy setting for git (it does not "
                   "answer) - tell Claude: update to remove it")      #  the empty remote proxy is git's own "no proxy")
        else:
            px = _system_proxy()
            if px:
                fix = (("-c", f"http.proxy={px}"), "the update works through the system proxy - tell Claude: update to keep it")
    if fix:
        try:
            r2 = _git("pull", "--ff-only", remote, "main", net=True, cfg=fix[0])
        except (OSError, subprocess.SubprocessError):
            r2 = None
        if r2 is not None and r2.returncode == 0:
            _log(fix[1])
            return _success(by, before, req, gate)
        if r2 is not None and _fetched(t0, track):
            err, out = r2.stderr or "", r2.stdout or ""
            kind, gh = _refusal(err, out)
            kinds, fetched = _kinds(err + "\n" + out), True
    if kind in ("auth", "notfound"):                                   # b.: GitHub itself is failing (5xx / too many requests):
        cs = _canary()                                                 #  not this PC's access - never on no answer or another 4xx
        if cs >= 500 or cs == 429:                                     #  (a hosts line that blocks api.github.com is no outage)
            kind, gh = "server", True
    if kind == "diverged" and fetched and _rewritten(track):           # (no commit of this copy's own: Rona rewrote main)
        kind = "rewritten"
    target, offline = None, False
    if not fetched and kind not in LOCAL_KINDS:                        # c.: GitHub not reached: the update fetched before, if any
        tip = _rev(track)
        if tip and _ok("merge-base", "--is-ancestor", tip, "HEAD") is None and _ok("merge-base", "--is-ancestor", "HEAD", tip) is not None:
            try:
                m = _git("merge", "--ff-only", tip)
            except (OSError, subprocess.SubprocessError):
                m = None
            if m is not None and m.returncode == 0:
                _offline_success(by, before, req, gate, kind, gh, err)
                return 0
            if m is not None:
                mk = _kinds((m.stderr or "") + "\n" + (m.stdout or ""))
                if mk and mk <= {"edits", "untracked"}:
                    target, offline, kinds = tip, True, mk
    detail, kept = "", None
    if (fetched or offline) and kinds and kinds <= {"edits", "untracked"}:   # d.: clean own edits / our own leftovers: repaired
        target = target or _rev(track)
        if target:
            ok, n, why, stamp, files, residue = _repair(target)
            if ok:
                return _repaired(by, before, req, gate, n, files, residue, stamp, offline, kind, gh, err)
            detail = why
            if why.split(":")[0] in ("conflict", "protected", "binary", "deleted", "too_big", "untracked", "diverged", "unmerged",
                                     "lock", "locked", "edits", "git_error"):
                kept = why.split(":")[0]
    return _refused(by, kind, err or out, fetched=fetched, gh=gh, detail=detail, reason=kept, out=out, track=track)


def _own_proxy(remote, url):
    """a proxy of this PC's own for git: the environment's, git's http.proxy for this URL (a URL-specific key too) or the
    remote's proxy"""
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy")):
        return True
    return bool((_ok("config", "--get-urlmatch", "http.proxy", url) or "").strip() or (_ok("config", f"remote.{remote}.proxy") or "").strip())


def _rewritten(track):
    """HEAD has no commit of this copy's own - every one of them was on the official main as this PC fetched it (the tracking
    ref's reflog) - yet it no longer fast-forwards: Rona rewrote main (2026-11-15 review: every member read as "your own
    commits block it")"""
    olds = list(dict.fromkeys(x.strip() for x in (_ok("reflog", "show", "--format=%H", track) or "").splitlines()
                              if re.fullmatch(r"[0-9a-f]{40,64}", x.strip())))[:60]
    if not olds:
        return False
    n = _ok("rev-list", "--count", "HEAD", "--not", track, *olds)
    return (n or "").strip() == "0"


def _system_proxy():
    """the system's HTTPS proxy when git has none of its own (no http.proxy, no HTTPS_PROXY)"""
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")):
        return None
    if (_ok("config", "http.proxy") or "").strip():
        return None
    try:
        import urllib.request
        px = urllib.request.getproxies().get("https") or ""
    except Exception:                                                  # noqa: BLE001
        px = ""
    return px or None


def _canary_get():
    """GET Rona's public repository (xazansth/Rona): 200 = GitHub answers right, so a 403 / 404 is this PC's own access"""
    import ssl, urllib.error, urllib.request
    try:
        try:
            import truststore
            ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception:                                              # noqa: BLE001
            ctx = ssl.create_default_context()
        req = urllib.request.Request("https://api.github.com/repos/xazansth/Rona", headers={"user-agent": "rona-update/2"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:                                                  # noqa: BLE001
        return 0


def _canary():
    """-> GitHub's HTTP status for Rona's repository (0 = no answer), an hour in the record"""
    c = _rec().get("canary") or {}
    now = time.time()
    try:
        if isinstance(c, dict) and 0 <= now - float(c.get("at") or 0) < 3600 and isinstance(c.get("status"), int):
            return c["status"]
    except (TypeError, ValueError):
        pass
    st = _canary_get()
    st = st if isinstance(st, int) else 0
    _rec_put(canary={"at": now, "ok": st == 200, "status": st})
    return st


def _clear(by, result, pip=None, repaired=None):
    """an update that worked (its fetch too): the pause is over"""
    now = time.time()
    head = _rev("HEAD") or ""
    _status_put(last_run=now, last_run_by=by, last_result=result, last_ok=now, last_ok_commit=head[:12], last_fetch_ok=now,
                blocked_since=None, skipped_runs=0, reason=None, files=[], detail="", err="", pip=pip, offline=False,
                head=None, track=None, **({"repaired": repaired} if repaired else {}))
    _attempt(by, True, last_ok=now, last_ok_commit=head[:12], last_fetch_ok=now, fetch_ok=True, fail_since=None, kind=None,
             kind_since={}, streak_since=None, github_answered=True, warned_at=None, warned_base=None, last_try_eff=None, err="")


def _after(before, req, gate, why_line):
    """after HEAD moved: the log line, the member's renewal, the packages, the studio's restart -> (n, "ok" / "failed" / None).
    req None: requirements.txt changed = git says so between before and HEAD"""
    after = _rev("HEAD")
    n = (_ok("rev-list", "--count", f"{before}..{after}") or "?").strip() if before else "?"
    _log(why_line.format(n=n))
    try:
        subprocess.run([_py(), os.path.join(ROOT, "rona_license.py"), "renew"], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=120)   # this member's new licence, if one came
    except (OSError, subprocess.SubprocessError):
        pass
    pip = None
    changed_req = (_ok("diff", "--quiet", before, after, "--", "requirements.txt") is None) if req is None else _hash("requirements.txt") != req
    if changed_req:
        try:
            p = subprocess.run([_py(), "-m", "pip", "install", "-q", "-r", "requirements.txt"], cwd=ROOT, capture_output=True,
                               text=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=3600)
            pip = "ok" if p.returncode == 0 else "failed"
        except (OSError, subprocess.SubprocessError):
            pip = "failed"
        _log("packages updated" if pip == "ok" else "package install failed - tell Claude: update")
    try:
        changed = [p for p in (_ok("diff", "--name-only", before, after) or "?").splitlines() if p.startswith(("app/", "studio/", "?"))]
    except Exception:                                                  # noqa: BLE001
        changed = ["?"]
    if changed:
        restart_studio(updated=True, wait=not gate)
    return n, pip


def _success(by, before, req, gate):
    after = _rev("HEAD")
    now = time.time()
    if after == before:
        _log("up to date")
        _clear(by, "up_to_date")
        restart_studio(updated=False, wait=not gate)                   # a pull made by hand earlier may still wait for its restart
        return 0
    n, pip = _after(before, req, gate, "updated: {n} new change(s) - open the studio page to see What's new")
    _clear(by, "updated", pip=pip)
    return 0


def _offline_success(by, before, req, gate, kind, gh, err):
    """GitHub could not be reached, but the update this PC fetched before is in now (no fetch worked: the 48-hour rule still
    counts the failed fetch)"""
    n, pip = _after(before, req, gate, "updated: {n} new change(s) from the last download - GitHub could not be reached: "
                    + _why(err, "", kind).replace("{", "(").replace("}", ")"))
    now = time.time()
    head = _rev("HEAD") or ""
    _status_put(last_run=now, last_run_by=by, last_result="updated", last_ok=now, last_ok_commit=head[:12], pip=pip, offline=True,
                err=(err or "")[-300:], blocked_since=None, skipped_runs=0, reason=None, files=[], detail="", head=None, track=None)
    r = _rec()
    ks = dict(r.get("kind_since") or {})
    ks.setdefault(kind, now)
    _attempt(by, False, fetch_ok=False, fail_since=r.get("fail_since") or now, kind=kind, kind_since=ks, github_answered=gh,
             streak_since=r.get("streak_since") or now, last_ok=now, last_ok_commit=head[:12], err=(err or "")[-300:])


def _repaired(by, before, req, gate, n0, files, residue, stamp, offline, kind, gh, err):
    files, residue = [f for f in files if f not in _LEFT], residue + [f for f in files if f in _LEFT]
    names = ", ".join(files[:3]) + (f" and {len(files) - 3} more" if len(files) > 3 else "")
    line = "updated: {n} new change(s)" + (f" - your edits to {names} kept (a copy: .autoupdate/backup/{stamp})" if files else "")
    line += (" - leftovers of an interrupted update cleared" if residue else "") + " - open the studio page to see What's new"
    n, pip = _after(before, req, gate, line)
    now = time.time()
    rep = {"at": now, "files": files, "residue": residue, "backup": stamp}
    if offline:
        head = _rev("HEAD") or ""
        _status_put(last_run=now, last_run_by=by, last_result="repaired", last_ok=now, last_ok_commit=head[:12], pip=pip,
                    repaired=rep, offline=True, blocked_since=None, skipped_runs=0, reason=None, files=[], detail="", head=None,
                    track=None)                                        # (the update is in: no "paused since" - the failed
        r = _rec()                                                     #  download still counts in the record)
        ks = dict(r.get("kind_since") or {})
        ks.setdefault(kind, now)
        _attempt(by, False, fetch_ok=False, fail_since=r.get("fail_since") or now, kind=kind, kind_since=ks, github_answered=gh,
                 streak_since=r.get("streak_since") or now, last_ok=now, last_ok_commit=head[:12], err=(err or "")[-300:])
        return 0
    _clear(by, "repaired", pip=pip, repaired=rep)
    return 0


def _refused(by, kind, err, fetched, gh=False, detail="", reason=None, out="", track=None):
    """the run is skipped: nothing changed - since when and why go to the status file (the page's yellow bar after 2; with the
    HEAD it left and the main it fetched: a hand update clears the bar at once) and the record (the 48-hour rule)"""
    now = time.time()
    files = list(dict.fromkeys(x.strip() for x in "\n".join((err, out)).splitlines() if x.startswith("\t") and x.strip()))[:20]
    s = _status()
    try:
        skipped = int(s.get("skipped_runs") or 0)
    except (TypeError, ValueError):
        skipped = 0
    st = {"last_run": now, "last_run_by": by, "last_result": "refused", "reason": reason or kind, "files": files,
          "blocked_since": s.get("blocked_since") or now, "skipped_runs": skipped + 1,
          "detail": detail or "", "err": (err or "")[-300:], "head": _rev("HEAD"), "track": (_rev(track) if fetched and track else None)}
    if fetched:
        st["last_fetch_ok"] = now
    _status_put(**st)
    r = _rec()
    ks = dict(r.get("kind_since") or {})
    ks = {k: v for k, v in ks.items() if k == kind}                    # (one kind in a row; the grace counts from streak_since:
    ks.setdefault(kind, now)                                           #  the first failure since the last update that worked)
    rk = {"fetch_ok": bool(fetched), "kind": kind, "kind_since": ks, "github_answered": bool(gh or fetched),
          "streak_since": r.get("streak_since") or now, "err": (err or "")[-300:]}
    if fetched:
        rk.update(last_fetch_ok=now, fail_since=None)
    else:
        rk["fail_since"] = r.get("fail_since") or now
    _attempt(by, False, **rk)
    line = _why(err, out, kind, files)
    _log(f"skipped: {line}" + (f" (not repaired: {_detail_words(detail)})" if detail else ""))
    return 1


def _detail_words(d):
    return {"conflict": "your change and the update change the same lines", "conflict:parse": "the merged file would not run",
            "protected": "a licence file of the tool",
            "binary": "not a text file", "deleted": "the update removes that file", "too_big": "too many or too big files",
            "untracked": "a file of your own sits where the update puts one", "diverged": "your own commits",
            "unmerged": "an unfinished merge", "lock": "git is busy (index.lock)", "locked": "a file is held open",
            "edits": "a renamed, deleted or added file", "git_error": "git could not test it"}.get(d, d)


# ------------------------------------------------------------------ the repair of clean own edits
def _z(out):
    return [x for x in (out or "").split("\0") if x]


def _lf(b):
    return b.replace(b"\r\n", b"\n")


def _crlf(ours):
    n_crlf = ours.count(b"\r\n")
    n_lf = ours.count(b"\n") - n_crlf
    if n_crlf + n_lf == 0:
        return os.name == "nt" and (_ok("config", "--bool", "core.autocrlf") or "").strip() == "true"
    return n_crlf >= n_lf


def _blob(rev, path):
    try:
        r = _git("cat-file", "blob", f"{rev}:{path}", raw=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _wbytes(path, data):
    """write a working-copy file and read it back (a write that did not land is a failure)"""
    full = os.path.join(ROOT, *path.split("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(data)
    with open(full, "rb") as f:
        if f.read() != data:
            raise OSError(f"{path}: the write did not land")


def _rbytes(path):
    try:
        with open(os.path.join(ROOT, *path.split("/")), "rb") as f:
            return f.read()
    except OSError:
        return None


def _unlink(path):
    os.remove(os.path.join(ROOT, *path.split("/")))


def _parses(path, data):
    """a merged file the tool runs must still parse (.py / .json / .js) - None = fine, else why"""
    low = path.lower()
    try:
        if low.endswith(".py"):
            compile(data, path, "exec")
        elif low.endswith(".json"):
            json.loads(data.decode("utf-8"))
        elif low.endswith((".js", ".mjs")):
            node = shutil.which("node")
            if node:
                d = tempfile.mkdtemp(prefix="rona_parse_")
                try:
                    p = os.path.join(d, "check" + (".mjs" if low.endswith(".mjs") else ".js"))
                    with open(p, "wb") as f:
                        f.write(data)
                    r = subprocess.run([node, "--check", p], capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                                       creationflags=NO_WINDOW)
                    if r.returncode:
                        return "node --check"
                finally:
                    shutil.rmtree(d, ignore_errors=True)
    except (SyntaxError, ValueError, UnicodeDecodeError) as e:
        return f"{type(e).__name__}"
    except (OSError, subprocess.SubprocessError):
        return None                                                    # (no node / it did not run: no check)
    return None


def _stash_list():
    return [x.strip() for x in (_ok("stash", "list", "--format=%H") or "").splitlines() if x.strip()]


def _drop(sha):
    """drop OUR stash entry (by its sha) - never another one"""
    if not sha:
        return False
    for i, s in enumerate(_stash_list()):
        if s == sha:
            return _ok("stash", "drop", f"stash@{{{i}}}") is not None
    return False


def _restore_ours(bdir, files):
    """write the member's own bytes back (from the backup) where the working copy differs - True when all of them are there"""
    good = True
    for f in files:
        try:
            with open(os.path.join(bdir, "files", *f.split("/")), "rb") as fh:
                mine = fh.read()
            if _rbytes(f) != mine:
                _wbytes(f, mine)
        except OSError:
            good = False
    return good


def _restore_residue(bdir, paths):
    for p in paths:
        try:
            if _rbytes(p) is None:
                with open(os.path.join(bdir, "residue", *p.split("/")), "rb") as fh:
                    _wbytes(p, fh.read())
        except OSError:
            pass


def _merge3(f, base, theirs, ours, tmp):
    """one file's 3-way merge in memory, line ends as the member's copy has them -> (None, result) or (why, None): --union only
    for the line lists in UNION (the update's lines first, then the member's own - every line must be there), a merged .py /
    .json / .js must still parse"""
    paths = []
    for nm, data in (("ours", ours), ("base", base), ("theirs", theirs)):
        q = os.path.join(tmp, nm)
        with open(q, "wb") as fh:
            fh.write(_lf(data))
        paths.append(q)
    union = f in UNION
    if union:
        paths = [paths[2], paths[1], paths[0]]
    try:
        r = _git("merge-file", "-p", *(["--union"] if union else []), *paths, raw=True)
    except (OSError, subprocess.SubprocessError):
        return "git_error", None
    if r.returncode >= 128 or r.returncode < 0:
        return "git_error", None
    if r.returncode > 0:
        return "conflict", None
    res = r.stdout
    if union:                                                          # --union never says "conflict": every line must be there
        from collections import Counter
        have = Counter(res.split(b"\n"))
        need = Counter(_lf(ours).split(b"\n")) | Counter(_lf(theirs).split(b"\n"))
        if any(have[k] < v for k, v in need.items() if k):
            return "conflict", None
    if _parses(f, base and _lf(base)) is None and _parses(f, res) is not None:
        return "conflict:parse", None                                  # (the merged file would not run)
    if _crlf(ours):
        res = res.replace(b"\n", b"\r\n")
    return None, res


def _repair(target):
    """the member's own edits the update also changes, merged and tested before anything changes -> (ok, n, reason, stamp, files,
    residue). Nothing is changed until every check passed; every failing step rolls back."""
    fail = lambda why: (False, 0, why, None, [], [])                  # noqa: E731
    for name in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        p = _gitpath(name)
        if p and os.path.exists(p):
            return fail("unmerged")
    if (_ok("ls-files", "-u") or "").strip():
        return fail("unmerged")
    p = _gitpath("index.lock")
    if p and os.path.exists(p):
        return fail("lock")
    if _ok("merge-base", "--is-ancestor", "HEAD", target) is None:
        return fail("diverged")
    C = set(_z(_ok("diff", "--name-only", "-z", "--no-renames", "HEAD", target)))
    E = sorted((set(_z(_ok("diff", "--name-only", "-z", "HEAD"))) | set(_z(_ok("diff", "--cached", "--name-only", "-z")))) & C)
    U = sorted(set(_z(_ok("ls-files", "-z", "--others", "--exclude-standard"))) & C)
    if not E and not U:
        return fail("edits")
    if len(E) + len(U) > MAX_REPAIR_FILES:
        return fail("too_big")
    for p in U:                                                        # a file in the way: only our own leftover (= the update's)
        theirs, mine = _blob(target, p), _rbytes(p)
        if theirs is None or mine is None or _lf(mine) != _lf(theirs):
            return fail("untracked")
    status = {}
    if E:
        st = _z(_ok("status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=no", "--", *E))
        for x in st:
            if len(x) > 3:
                status[x[3:]] = x[:2]
    modes = {}
    for rev in ("HEAD", target):
        for x in _z(_ok("ls-tree", "-z", rev, "--", *E) if E else ""):
            meta, _, path = x.partition("\t")
            modes.setdefault(path, []).append(meta.split(" ")[0])
    results, ours_all, removed = {}, {}, []
    _LEFT.clear()
    tmp = tempfile.mkdtemp(prefix="rona_merge_")
    try:
        for f in E:
            if status.get(f) not in (" M", "M ", "MM"):
                return fail("edits")
            if f.startswith(PROTECTED) or f in PROTECTED:
                return fail("protected")
            if _ok("cat-file", "-e", f"{target}:{f}") is None:        # the update REMOVES a file the member edited (2026-11-21:
                ours = _rbytes(f)                                      # a release leaves out dev-only files): the edit is kept in
                if modes.get(f) not in (["100644"], ["100755"]) or ours is None:  # the stash + the backup, the file goes
                    return fail("deleted")
                if len(ours) > MAX_REPAIR_BYTES:
                    return fail("too_big")
                ours_all[f] = ours
                removed.append(f)
                continue
            if [m for m in modes.get(f, []) if m in ("100644", "100755")] != modes.get(f, []) or len(modes.get(f, [])) != 2:
                return fail("edits")
            base, theirs, ours = _blob("HEAD", f), _blob(target, f), _rbytes(f)
            if base is None or theirs is None or ours is None:
                return fail("git_error")
            if _lf(ours) == _lf(theirs):                               # (the update's own bytes: a leftover, not an edit)
                _LEFT.add(f)
            if any(b"\0" in x for x in (base, theirs, ours)):
                return fail("binary")
            if max(len(base), len(theirs), len(ours)) > MAX_REPAIR_BYTES:
                return fail("too_big")
            why, res = _merge3(f, base, theirs, ours, tmp)
            if why:
                return fail(why)
            results[f], ours_all[f] = res, ours
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # ---- every check passed: apply (each failing step rolls back)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    bdir = os.path.join(_sd("backup"), stamp)
    head0 = _rev("HEAD")
    try:
        os.makedirs(bdir, exist_ok=False)
        d = _git("diff", "--binary", "HEAD", "--", *E, raw=True).stdout if E else b""
        with open(os.path.join(bdir, "edits.diff"), "wb") as fh:
            fh.write(d or b"")
        for f in E:
            for sub, data in (("files", ours_all[f]), ("result", results.get(f))):
                if data is None:                                       # (a removed file has no result)
                    continue
                q = os.path.join(bdir, sub, *f.split("/"))
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(q, "wb") as fh:
                    fh.write(data)
        for p in U:
            q = os.path.join(bdir, "residue", *p.split("/"))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, *p.split("/")), q)
        info = {"head_before": head0, "target": target, "files": E, "removed": removed, "residue": U, "at": time.time()}
        with open(os.path.join(bdir, "info.json"), "w", encoding="utf-8") as fh:
            json.dump(info, fh, indent=1)
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(bdir, ignore_errors=True)
        return fail("git_error")
    _prune_backups()
    marker = {"stamp": stamp, "head_before": head0, "target": target, "files": E, "removed": removed, "residue": U, "step": "residue",
              "stash": None}
    if not _jw(_sd("repair.json"), marker):
        return fail("git_error")
    gone = []
    for p in U:                                                        # 3. our own leftovers
        try:
            _unlink(p)
            gone.append(p)
        except OSError:
            _restore_residue(bdir, gone)
            _pending_done()
            return fail("locked")
    marker["step"] = "stash"
    _jw(_sd("repair.json"), marker)
    stash = None
    if E:                                                              # 4. only these files, never -u / -a
        pre = set(_stash_list())
        marker["pre_top"] = _rev("stash@{0}") if pre else None
        _jw(_sd("repair.json"), marker)
        try:
            s = _git(*STASH_ID, "stash", "push", "-m", f"autoupdate {datetime.date.today().isoformat()}: your edits", "--", *E)
            src = s.returncode
        except (OSError, subprocess.SubprocessError):
            src = -1
        top = _rev("stash@{0}") if src == 0 else None
        clean = top and top not in pre and _ok("diff", "--quiet", "HEAD", "--", *E) is not None
        if not clean:
            _restore_ours(bdir, E)
            if top and top not in pre:
                _drop(top)
            _restore_residue(bdir, U)
            _pending_done()
            return fail("locked" if src == 0 else "git_error")
        stash = top
        marker.update(stash=stash, step="ff")
        _jw(_sd("repair.json"), marker)
    else:
        marker["step"] = "ff"
        _jw(_sd("repair.json"), marker)
    try:                                                               # 5. the tested commit - nothing fetched in between
        m = _git("merge", "--ff-only", target)
        mrc, mtxt = m.returncode, (m.stderr or "") + "\n" + (m.stdout or "")
    except (OSError, subprocess.SubprocessError) as e:
        mrc, mtxt = -1, str(e)
    if mrc != 0 or _rev("HEAD") != target:
        if _rev("HEAD") == head0:
            _restore_ours(bdir, E)
            if stash and _restore_ours(bdir, E):
                _drop(stash)
            _pending_done()
        return fail(_refusal(mtxt)[0] if mrc > 0 else "git_error")
    marker["step"] = "write"
    _jw(_sd("repair.json"), marker)
    bad = []
    for f in E:                                                        # 6. the tested results (never conflict markers)
        if f in removed:                                               # (the update removed it: the edit stays in the stash)
            continue
        try:
            if _rbytes(f) != results[f]:
                _wbytes(f, results[f])
        except OSError:
            bad.append(f)
    if removed:
        _log(f"your edits to {', '.join(removed[:3])} are kept in git stash and in .autoupdate/backup/{stamp} - the update "
             "removed that file")
    if bad:
        _log(f"your edits to {', '.join(bad)} could not be written back: they are in git stash and in .autoupdate/backup/{stamp}")
    else:
        newer = [f for f in E if f not in removed and stash and not _same(_blob(stash, f), ours_all[f])]
        if newer:                                                      # 7a. a file changed between the test and the stash (a program
            tmp2 = tempfile.mkdtemp(prefix="rona_merge_")               #     wrote it meanwhile): the tested result lacks that newer
            try:                                                       #     edit - merged again; the stash entry is never dropped
                for f in newer:
                    sb = _blob(stash, f)
                    mine = _lf(sb or b"")
                    mine = mine.replace(b"\n", b"\r\n") if _crlf(ours_all[f]) else mine
                    why, res = _merge3(f, _blob(head0, f) or b"", _blob(target, f) or b"", mine, tmp2) if sb is not None else ("gone", None)
                    if why is None and res is not None:
                        try:
                            _wbytes(f, res)
                        except OSError:
                            pass
            finally:
                shutil.rmtree(tmp2, ignore_errors=True)
            _log(f"your newest edits to {', '.join(newer[:3])} changed while the update ran: they are kept in git stash and in "
                 f".autoupdate/backup/{stamp}")
        elif stash and not removed and _rev("stash@{0}") == stash:     # 7. only our own entry, only after a verified write
            _ok("stash", "drop", "stash@{0}")                          #    (never when it holds an edit to a removed file)
        _pending_done()
    n = int((_ok("rev-list", "--count", f"{head0}..{target}") or "0").strip() or 0)
    return True, n, "", stamp, E, U


_LEFT = set()                                                          # this repair's "edits" that are the update's own bytes


def _same(blob, wc):
    """a git blob and a working-copy file hold the same text (line ends aside)"""
    return blob is not None and wc is not None and _lf(blob) == _lf(wc)


def _pending_done():
    try:
        os.remove(_sd("repair.json"))
    except OSError:
        pass


def _prune_backups():
    try:
        ds = sorted(d for d in os.listdir(_sd("backup")) if re.fullmatch(r"\d{8}-\d{6}", d))
    except OSError:
        return
    for d in ds[:-KEEP_BACKUPS]:
        shutil.rmtree(_sd("backup", d), ignore_errors=True)


def _finish_pending():
    """a repair the last run could not finish (power cut, task killed): back to the member's edits, or forward to the tested
    results - never anything in between, and only where a file is still what that step left (2026-11-15 review: a file the
    member edited again after the crash was overwritten by the old backup / result and the stash dropped: that edit is theirs -
    it stays, and so do the stash entry and the backup)"""
    p = _sd("repair.json")
    if not os.path.exists(p):
        return
    m = _jr(p)
    stamp = str(m.get("stamp") or "")
    bdir = _sd("backup", stamp) if re.fullmatch(r"\d{8}-\d{6}", stamp) else None
    files = [f for f in (m.get("files") or []) if isinstance(f, str)]
    removed = [f for f in (m.get("removed") or []) if isinstance(f, str)]   # (edited files the update removes: no result)
    residue = [f for f in (m.get("residue") or []) if isinstance(f, str)]
    head = _rev("HEAD")
    ours = m.get("stash")
    if not ours and m.get("step") == "stash":                          # (stopped right after its stash push: the entry on top is
        top = _rev("stash@{0}")                                        #  ours when it is new and carries our message)
        msg = (_ok("log", "-1", "--format=%s", "stash@{0}") or "") if top else ""
        if top and "pre_top" in m and top != m["pre_top"] and "autoupdate " in msg and ": your edits" in msg:
            ours = top
    def settle(sub, rev):
        """each file -> the backup's <sub> version where it still is what <rev> (the commit the step left) has, or already that
        version; -> the files that changed since (left as they are)"""
        kept = []
        for f in files:
            if sub == "result" and f in removed:                       # (gone with the update: its edit is in the stash)
                continue
            try:
                with open(os.path.join(bdir, sub, *f.split("/")), "rb") as fh:
                    want = fh.read()
                cur = _rbytes(f)
                if cur == want:
                    continue
                if _same(_blob(rev, f), cur):
                    _wbytes(f, want)
                else:
                    kept.append(f)
            except OSError:
                kept.append(f)
        return kept
    again = lambda kept: (f" - {', '.join(kept[:3])} changed again since: left as it is (the earlier edit is in git stash and "   # noqa: E731
                          f".autoupdate/backup/{stamp})") if kept else ""
    if bdir and os.path.isdir(bdir) and head and head == m.get("head_before"):
        kept = settle("files", head)                                   # (the stash push left HEAD's version)
        if not kept and ours and _rev("stash@{0}") == ours:
            _ok("stash", "drop", "stash@{0}")
        _restore_residue(bdir, residue)
        _log("an interrupted update repair was rolled back: your edits are as they were" + again(kept))
    elif bdir and os.path.isdir(bdir) and head and head == m.get("target"):
        kept = settle("result", head)                                  # (the fast-forward left the update's version)
        if not kept and not removed and ours and _rev("stash@{0}") == ours:
            _ok("stash", "drop", "stash@{0}")
        _log("an interrupted update repair was finished" + (f": your edits to {', '.join(files[:3])} kept" if files else "")
             + (f" ({', '.join(removed[:3])}: in git stash - the update removed that file)" if removed else "") + again(kept))
        if m.get("head_before"):                                       # (the steps after an update it never reached)
            try:
                _after(m["head_before"], None, False, "updated: {n} new change(s) - open the studio page to see What's new")
            except Exception:                                          # noqa: BLE001
                pass
    else:
        _log(f"an interrupted update repair was left as it was: your edits are in .autoupdate/backup/{stamp or '?'} (and git stash)")
    _pending_done()


# ------------------------------------------------------------------ the studio's restart
def _studio(path, data=None, port=None, timeout=8):
    """(status, json) from the studio page server on this PC; never through a proxy (a member's proxy settings must not see
    localhost); status 0 = no answer"""
    import urllib.error, urllib.request
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"http://127.0.0.1:{port or STUDIO_PORT}{path}", method="POST" if data is not None else "GET",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"} if data is not None else {})
    try:
        with op.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except (OSError, ValueError):
        return 0, {}


def restart_studio(updated=True, port=None, wait=True):
    """the studio page server keeps the code it loaded when it started: after a pull that changed app/ or studio/ it would answer
    the new tabs with Not Found (blank pages). When it runs (the port answers) and GET /api/version says stale, ask it to restart
    (POST /api/restart: it refuses while a page job runs - then its page shows a Restart banner and the member restarts later).
    wait=False (the licence check's update): asked, never waited for.
    Returns "restarted" | "asked" | "busy" | "old" | "not running" | "current" | "failed"."""
    import socket
    port = port or STUDIO_PORT
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return "not running"                                           # it loads the new code when it starts
    st, v = _studio("/api/version", port=port)
    if st == 404:                                                      # a studio started before V3.1: it cannot restart itself
        if updated:
            _log("studio page still runs the code from before this update - its page shows how to restart it "
                 "(or tell Claude: restart my studio)")
        return "old"
    if st != 200:
        if updated:
            _log("studio page did not answer - restart it to use the new tabs (tell Claude: restart my studio)")
        return "failed"
    if not v.get("stale"):
        return "current"
    st, r = _studio("/api/restart", data={"by": "autoupdate"}, port=port, timeout=15)
    if r.get("busy"):
        _log(f"studio not restarted: it is busy with {r['busy']} - its page shows a Restart button for later")
        return "busy"
    if st != 200 or not r.get("ok"):
        _log(f"studio restart refused: {r.get('error') or st or 'no answer'} - tell Claude: restart my studio")
        return "failed"
    if not wait:
        return "asked"
    t0 = time.time()
    while time.time() - t0 < 60:
        time.sleep(1)
        st, v2 = _studio("/api/version", port=port, timeout=3)
        if st == 200 and v2.get("boot") != r.get("boot"):
            _log(f"studio restarted with the new code ({v2.get('loaded')})")
            return "restarted"
        if st == 200 and (v2.get("restart") or {}).get("state") in ("failed", "busy"):
            x = v2["restart"]
            _log(f"studio restart stopped: {x.get('error') or ('busy with ' + str(x.get('busy')))}")
            return "failed" if x.get("state") == "failed" else "busy"
    _log("studio restart started but the studio did not answer in 60 s - tell Claude: restart my studio")
    return "failed"


# ------------------------------------------------------------------ the schedule (twice a day; catches up after sleep, on battery)
def _slot():
    """this PC's time of day (spreads the members' updates over the day): (hour 0-11, minute)"""
    b = hashlib.sha1((__import__("socket").gethostname() + ROOT).encode("utf-8", "replace")).digest()
    return b[0] % 12, b[1] % 60


def _q(s):
    return str(s).replace("'", "''")                                   # a PowerShell '...' string


def _win_task_ps(py, me, root, hh, mm):
    return (f"$a = New-ScheduledTaskAction -Execute '{_q(py)}' -Argument '\"{_q(me)}\" run --by task' -WorkingDirectory '{_q(root)}';"
            f"$t1 = New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours({hh}).AddMinutes({mm}));"
            f"$t2 = New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours({hh + 12}).AddMinutes({mm}));"
            "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
            "-ExecutionTimeLimit (New-TimeSpan -Hours 6) -MultipleInstances IgnoreNew;"
            f"Register-ScheduledTask -TaskName '{TASK}' -Action $a -Trigger $t1,$t2 -Settings $s -Force "
            "-Description 'Rona Studio: updates twice a day' | Out-Null")


TASK_READ_PS = (f"$t = Get-ScheduledTask -TaskName '{TASK}' -ErrorAction SilentlyContinue; if (-not $t) {{ 'null' }} else {{ "
                "[pscustomobject]@{StartWhenAvailable=[bool]$t.Settings.StartWhenAvailable;"
                "DisallowStartIfOnBatteries=[bool]$t.Settings.DisallowStartIfOnBatteries;"
                "StopIfGoingOnBatteries=[bool]$t.Settings.StopIfGoingOnBatteries;ExecutionTimeLimit=[string]$t.Settings.ExecutionTimeLimit;"
                "Triggers=@($t.Triggers).Count;Execute=[string]@($t.Actions)[0].Execute;Arguments=[string]@($t.Actions)[0].Arguments}"
                " | ConvertTo-Json -Compress }")


def _ps(cmd, timeout=60):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True,
                          timeout=timeout, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)


def _task_settings_ok(js):
    """the task's settings (TASK_READ_PS's JSON) are today's: catches up, on battery, 6 h (a run's worst case: 2 + 2 h of git,
    1 h of pip), two daily times, --by task"""
    try:
        d = json.loads(js) if isinstance(js, str) else js
    except ValueError:
        return False
    if not isinstance(d, dict):
        return False
    return (d.get("StartWhenAvailable") is True and d.get("DisallowStartIfOnBatteries") is False
            and d.get("StopIfGoingOnBatteries") is False and str(d.get("ExecutionTimeLimit")) == "PT6H"
            and d.get("Triggers") == 2 and "--by task" in str(d.get("Arguments") or "--by task"))


def _plist_dict(py=None, me=None, hh=None, mm=None):
    if hh is None:
        hh, mm = _slot()
    return {"Label": LABEL, "ProgramArguments": [py or _py(), me or os.path.abspath(__file__), "run", "--by", "task"],
            "WorkingDirectory": ROOT, "StartCalendarInterval": [{"Hour": hh, "Minute": mm}, {"Hour": hh + 12, "Minute": mm}],
            "RunAtLoad": True, "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"}}


def _launchctl_reload():
    """unload + load the launch agent - never from inside it (an unload there would end this very run)"""
    if os.environ.get("XPC_SERVICE_NAME") == LABEL:
        return False
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True, stdin=subprocess.DEVNULL)
    r = subprocess.run(["launchctl", "load", PLIST], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.returncode == 0


def _fix_schedule(force=False):
    """existing installs (the 12-hourly schtasks task / the StartInterval plist): re-registered once with today's settings - at
    most one look a day, never an install for a member who has none, silent when nothing changed"""
    s = _status()
    sched = dict(s.get("sched") or {})
    today = datetime.date.today().isoformat()
    if sys.platform == "darwin" and sched.get("reload"):               # a plist rewritten from inside the agent: loaded now
        if _launchctl_reload():
            sched["reload"] = False
            _status_put(sched=sched)
    if sched.get("checked") == today and not force:
        return None
    sched["checked"] = today
    _status_put(sched=sched)
    me = os.path.abspath(__file__)
    if os.name == "nt":
        try:
            r = _ps(TASK_READ_PS)
        except (OSError, subprocess.SubprocessError):
            return None
        out = (r.stdout or "").strip()
        if r.returncode or not out or out == "null":
            return None                                                # no task: the member did not turn it on
        try:
            d = json.loads(out)
        except ValueError:
            return None
        if os.path.normcase(me) not in os.path.normcase(str(d.get("Arguments") or "")):
            return None                                                # (another copy's task: left as it is)
        if _task_settings_ok(d):
            return None
        hh, mm = _slot()
        try:
            r = _ps(_win_task_ps(_py(gui=True), me, ROOT, hh, mm))
        except (OSError, subprocess.SubprocessError) as e:
            r = None
            err = str(e)
        if r is not None and r.returncode == 0:
            sched["fixed"] = today
            _status_put(sched=sched)
            _log("automatic updates: the task now also runs after sleep / switch-off and on battery (twice a day)")
            return "fixed"
        err = (r.stderr or r.stdout or "").strip()[:160] if r is not None else err
        _log(f"automatic updates: the task's settings could not be renewed ({err}) - tried again tomorrow")
        _status_put(sched=sched)                                       # (checked today stays: the next try is tomorrow)
        return "failed"
    if sys.platform == "darwin" and os.path.exists(PLIST):
        import plistlib
        try:
            with open(PLIST, "rb") as f:
                cur = plistlib.load(f)
        except Exception:                                              # noqa: BLE001
            return None
        args = [str(x) for x in (cur.get("ProgramArguments") or [])]
        if not any(os.path.normcase(a) == os.path.normcase(me) for a in args):
            return None
        if cur.get("StartCalendarInterval") and "--by" in args:
            return None
        try:
            with open(PLIST, "wb") as f:
                plistlib.dump(_plist_dict(), f)
        except OSError:
            return None
        sched.update(fixed=today, reload=not _launchctl_reload())
        _status_put(sched=sched)
        _log("automatic updates: the schedule now catches up after sleep / switch-off (twice a day)")
        return "fixed"
    return None


def install():
    me = os.path.abspath(__file__)
    hh, mm = _slot()
    if os.name == "nt":
        try:
            r = _ps(_win_task_ps(_py(gui=True), me, ROOT, hh, mm))
            ok = r.returncode == 0
            why = (r.stderr or r.stdout or "").strip()
        except (OSError, subprocess.SubprocessError) as e:
            ok, why = False, str(e)
        if not ok:                                                     # (no PowerShell module: the old way, without catch-up)
            tr = f'"{_py(gui=True)}" "{me}" run --by task'
            r = subprocess.run(["schtasks", "/Create", "/F", "/SC", "HOURLY", "/MO", str(EVERY_H), "/TN", TASK, "/TR", tr],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode:
                print("could not create the scheduled task:", (r.stderr or r.stdout or why).strip()); return 1
            _log("the task runs without the catch-up setting (" + why[:120] + ")")
    else:
        import plistlib
        os.makedirs(os.path.dirname(PLIST), exist_ok=True)
        with open(PLIST, "wb") as f:
            plistlib.dump(_plist_dict(hh=hh, mm=mm), f)
        if not _launchctl_reload():
            print("could not load the launch agent (launchctl load failed)"); return 1
    _status_put(sched={"checked": datetime.date.today().isoformat(), "fixed": None, "reload": False})
    _log(f"automatic updates ON (twice a day, at {hh:02d}:{mm:02d} and {hh + 12:02d}:{mm:02d}; after sleep / switch-off it "
         "catches up, also on battery)")
    return run(by="install")


def remove():
    if os.name == "nt":
        subprocess.run(["schtasks", "/Delete", "/F", "/TN", TASK], capture_output=True, stdin=subprocess.DEVNULL)
    elif os.path.exists(PLIST):
        subprocess.run(["launchctl", "unload", PLIST], capture_output=True, stdin=subprocess.DEVNULL); os.remove(PLIST)
    _log("automatic updates OFF")


def _sched_facts():
    """(on, catches up, on battery) of this PC's schedule - None = unknown"""
    if os.name == "nt":
        try:
            r = _ps(TASK_READ_PS)
            out = (r.stdout or "").strip()
            d = json.loads(out) if out and out != "null" else None
        except (OSError, subprocess.SubprocessError, ValueError):
            return None, None, None
        if not d:
            return False, None, None
        return True, d.get("StartWhenAvailable") is True, d.get("DisallowStartIfOnBatteries") is False
    if not os.path.exists(PLIST):
        return False, None, None
    try:
        import plistlib
        with open(PLIST, "rb") as f:
            cur = plistlib.load(f)
        return True, bool(cur.get("StartCalendarInterval")), True
    except Exception:                                                  # noqa: BLE001
        return True, None, True


def status(as_json=False):
    if as_json:
        print(json.dumps(_status(), indent=1))
        return True
    if sys.platform == "darwin":
        try:
            _fix_schedule()
        except Exception:                                              # noqa: BLE001
            pass
    on, catch, batt = _sched_facts()
    yn = lambda v: "yes" if v else ("no - the next update renews the task (or: python studio/autoupdate.py install)" if v is False
                                    else "?")                          # noqa: E731
    print(f"automatic updates: {'ON (twice a day)' if on else 'OFF - turn on: python studio/autoupdate.py install' if on is False else '?'}")
    if on:
        print(f"catches up after sleep: {yn(catch)}")
        print(f"on battery: {yn(batt)}")
    s = _status()
    if s.get("blocked_since"):
        day = datetime.datetime.fromtimestamp(float(s["blocked_since"])).strftime("%Y-%m-%d")
        fs = ", ".join((s.get("files") or [])[:3])
        print(f"paused since {day}: {s.get('reason') or '?'}" + (f" ({fs})" if fs else "")
              + f" - {int(s.get('skipped_runs') or 0)} skipped run(s)" + (f" - not repaired: {_detail_words(s['detail'])}" if s.get("detail") else ""))
    elif s.get("last_ok"):
        print(f"last update: {datetime.datetime.fromtimestamp(float(s['last_ok'])):%Y-%m-%d %H:%M} ({s.get('last_result')})")
    if os.path.exists(LOG):
        print("last runs:\n  " + "\n  ".join(open(LOG, encoding="utf-8").read().splitlines()[-5:]))
    return on


def _arg(a, name, default=None):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    cmd = a[0]
    if cmd == "run":
        by = _arg(a, "--by", "run")
        sys.exit(run(gate="--gate" in a, by=by if re.fullmatch(r"[a-z]{2,10}", by or "") else "run"))
    if cmd == "status":
        sys.exit(0 if status("--json" in a) else 1)
    if cmd == "hold":
        sys.exit(hold(int(a[1]) if len(a) > 1 and a[1].isdigit() else HOLD_MIN))
    sys.exit({"install": install, "remove": remove, "release": release}.get(cmd, lambda: print(__doc__))() or 0)
