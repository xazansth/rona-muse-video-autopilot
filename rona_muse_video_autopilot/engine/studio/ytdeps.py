# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Keep yt-dlp current on every PC (2026-11-23, the text cards' root cause - handoffs/assets/ytdlp_durable_fix.md, part A).

requirements.txt names yt-dlp without a version, so pip never upgrades it: members stayed on 2026.08.19, whose only HD player cannot
play YouTube's "made for kids" uploads (2026.10.26's TV player gets them in 1080p). This module takes the newest STABLE yt-dlp - with
yt-dlp-ejs, the puzzle-solver package matched to it - once it is MATURE_H old and never below FLOOR: downloaded first, tested in a temp
folder (and on ONE real made-for-kids video), swapped only while nothing downloads from YouTube, rolled back by itself from kept wheels.
studio/autoupdate.py (protected) is never involved: requirements.txt carries no floor, so its `pip install -r` never swaps yt-dlp under a
running fetch. studio.fetch runs `ensure --for-pid` at the start of every footage run when due() says so (hook()).

  python -m studio.ytdeps check                      ONE line: the versions, the solver pairing, Node, Python (offline, no import)
  python -m studio.ytdeps ensure [--for-pid N] [--no-canary] [--force]
                                                     take the newest mature stable (PyPI read at most once a day). Its LAST line is the
                                                     verdict: YT-DLP: UPDATED a -> b / YT-DLP: OK (exit 0), YT-DLP FAILED HERE / YT-DLP:
                                                     OFF (exit 2), YT-DLP: NOT NOW - <what runs> (exit 3: run it again after that)
  python -m studio.ytdeps rollback                   the kept previous version back, offline (that version is then left for 7 days)
  python -m studio.ytdeps lines                      the preflight lines (quiet when everything is current)

The owner bumps FLOOR and BAD below: a release that broke YouTube goes into BAD and the next stable is taken instead."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import calendar, contextlib, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv")

FLOOR = "2026.10.26"         # the oldest yt-dlp the studio takes (the owner bumps it): below it, made-for-kids uploads get 360p or nothing
FLOOR_PY = ">=3.11"          # FLOOR's Requires-Python (PyPI's own answer wins once read)
BAD = ("2026.10.26",)        # releases never taken (one that broke YouTube) - the next stable is taken instead (2026-11-25:
#                              YouTube's player change broke 2026.10.26's puzzle solving - "the player check could not be solved"
#                              on every lane; 2026.11.23 solves it, so a PC on 2026.10.26 takes it at once, no MATURE_H wait)
MATURE_H = 48                # a new stable is taken once it is this many hours old (no such wait while this PC is below FLOOR)
CANARY = "m3Sd8r5Pocc"       # a made-for-kids HD upload: 360p on 2026.08.19, 1080p on 2026.10.26 - swap it if the video disappears
PYPI = "https://pypi.org/pypi/yt-dlp/json"
PYPI_EVERY_S = 24 * 3600     # PyPI is read at most once a day
PYPI_RETRY_S = 3600          # ... and after a failed read not again for an hour (no 20-s wait at every fetch start while offline)
FAIL_RETRY_S = 7 * 24 * 3600  # a version that failed here is tried again after a week (a newer release is tried at once)
LATER_S = 24 * 3600          # (round 2) a try that said nothing - the test video failed on both versions, a download failed - waits a
#                              day (due() and pick()): never 1-3 min of pip and test lookups at every footage run
QUIET_BELOW_S = 3 * 3600     # (round 3) below FLOOR / on a BAD release, a failed download or nothing that fits: the next footage
#                              run's update check waits this long (its preflight line keeps asking; `ensure` by hand runs at once)
WAIT_MAX_S = 1800            # (round 3) hook() waits for its detached ensure at most this long (pip 900 s + the tests + the studio)
NODE_MIN = 22                # yt-dlp's puzzle solver needs Node 22+ (yt_dlp/utils/_jsruntime.py) - below it only the JS-less player
RESTART_WAIT_S = 90          # the studio's restart: how long to wait for the new one before the swap goes on
SWAP_WAIT_S = 120            # the YouTube lock for the swap: NOT NOW when a lookup keeps it longer
INTERNALS = ("from yt_dlp.utils import download_range_func, update_url_query", "from yt_dlp.networking import Request",
             "import yt_dlp; yt_dlp.YoutubeDL.build_format_selector",
             "from yt_dlp.downloader.youtube_live_chat import YoutubeLiveChatFD", "from yt_dlp.downloader.fragment import FragmentFD")
NODE_FIX = ("Windows: winget upgrade --id OpenJS.NodeJS.LTS -e --source winget --accept-package-agreements --accept-source-agreements "
            "(Mac: brew upgrade node), then python -m app.open --restart")
ENSURE = "python -m studio.ytdeps ensure"

# tests (tools/ytdeps_selftest.py): stand-ins, never set in the studio
_PIP = None                  # (args) -> (rc, output)
_CHILD = None                # (kind, path or None) -> (ok, detail): kind "pretest" | "canary" | "post"
_PYPI = None                 # () -> PyPI's JSON
_NOW = None                  # () -> seconds
_BUSY = None                 # (for_pid) -> what runs, or ""
_RESTART = None              # () -> "" (restarted / no studio runs) or why not now
_NODE = None                 # () -> "v24.1.0" or ""
_META = None                 # {"yt-dlp": "2026.8.19", "yt-dlp-ejs": None}: the installed versions
_WANT = None                 # {yt-dlp version: the yt-dlp-ejs version it was built for}
_PYV = None                  # (3, 10): this Python
_LOCKS = None                # (for_pid) -> a context manager around the swap
_STUDIO = None               # () -> {"runs", "ytdlp", "busy"}: the studio page server, asked before anything downloads (round 2, M2)
_SPAWN = None                # (args, log) -> pid: hook()'s ensure, started out of the footage run's process tree (round 2, M2)


def _state_path():
    return os.path.join(VENV, "ytdlp_state.json")


def _wheels(ver):
    return os.path.join(VENV, "ytdlp_wheels", ver)


def _now():
    return _NOW() if _NOW else time.time()


def _say(m):
    try:
        print(m, flush=True)
    except Exception:                                    # noqa: BLE001 - a console that cannot show a character
        print(str(m).encode("ascii", "replace").decode(), flush=True)


def _done(code, line):
    _say(line)
    return code, line


def vkey(v):
    """'2026.10.26' / '2026.8.19' -> (2026, 10, 26) / (2026, 8, 19) - PyPI's spelling and the files' compare the same; junk -> ()"""
    return tuple(int(x) for x in re.findall(r"\d+", str(v or "").split("+")[0])[:4])


def _bad(v):
    return any(vkey(v) == vkey(b) for b in BAD)


def _meta(name):
    if _META is not None:
        return _META.get(name)
    try:
        import importlib.metadata as M
        return M.version(name)
    except Exception:                                    # noqa: BLE001 - not installed
        return None


def installed():
    return _meta("yt-dlp")


def ejs_installed():
    return _meta("yt-dlp-ejs")


def ejs_wanted():
    """the yt-dlp-ejs version the installed yt-dlp was built for (VERSION in yt_dlp/extractor/youtube/jsc/_builtin/vendor/_info.py),
    read from that file - never an import of yt_dlp -> '0.8.0', or None (a yt-dlp without the solver package)"""
    if _WANT is not None:
        return _WANT.get(installed())
    try:
        import importlib.metadata as M
        p = M.distribution("yt-dlp").locate_file(os.path.join("yt_dlp", "extractor", "youtube", "jsc", "_builtin", "vendor", "_info.py"))
        with open(p, encoding="utf-8") as fh:
            m = re.search(r"""VERSION\s*=\s*['"]([^'"]+)['"]""", fh.read())
        return m.group(1) if m else None
    except Exception:                                    # noqa: BLE001
        return None


def pairing_ok(ejs, wanted):
    """the solver package fits this yt-dlp: the same major.minor (wanted None = this yt-dlp needs none)"""
    return not wanted or (bool(ejs) and vkey(ejs)[:2] == vkey(wanted)[:2])


def node_version():
    if _NODE is not None:
        return _NODE() or ""
    try:
        p = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return (p.stdout or "").strip() if p.returncode == 0 else ""
    except Exception:                                    # noqa: BLE001 - (round 2) a console that cannot decode it too: no Node read
        return ""


def node_ok(v):
    return bool(v) and (vkey(v) or (0,))[0] >= NODE_MIN


def _pyv():
    return tuple(_PYV) if _PYV else sys.version_info[:2]


def python_ok(requires):
    """this Python meets a release's Requires-Python ('>=3.11': only the >= floor is read - yt-dlp states no other bound)"""
    m = re.search(r">=\s*(\d+)\.(\d+)", str(requires or ""))
    return not m or _pyv() >= (int(m.group(1)), int(m.group(2)))


def load_state():
    try:
        with open(_state_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(d):
    p = _state_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        for i in range(6):                               # (round 2: Windows - a reader or an antivirus holding the file a moment)
            try:
                os.replace(tmp, p)
                return
            except PermissionError:
                if i == 5:
                    raise
                time.sleep(0.2)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp)                               # (round 4: never a tmp file left behind, whatever stopped the write)
        raise


def _floor_py(st):
    return ((st.get("releases") or {}).get(FLOOR) or {}).get("py") or FLOOR_PY


def _failed_now(st, ver):
    f = (st.get("failed") or {}).get(ver) or {}
    return bool(f) and _now() < float(f.get("retry_at") or 0)


def _later_now(st, ver):
    """(round 2) this version's last try here said nothing (the test video failed on both versions, a download failed): it waits"""
    return _now() < float(((st.get("later") or {}).get(ver) or {}).get("until") or 0)


def _later(st, ver, why):
    lt = {v: x for v, x in (st.get("later") or {}).items() if isinstance(x, dict) and _now() < float(x.get("until") or 0)}
    lt[ver] = {"until": _now() + LATER_S, "why": str(why)[:200]}
    st["later"] = lt


def _why_below(cur):
    return "is a release that broke YouTube" if _bad(cur) else f"is older than the studio's tested {FLOOR}"


def _half(st):
    """(round 2, M2) the swap that stopped half-way - its marker - or None"""
    sw = st.get("swap")
    return sw if isinstance(sw, dict) and sw.get("to") else None


def _shown_fail(st, cur):
    """the FAILED HERE verdict check() and the preflight show: one whose version is marked failed (7 days), or (round 3) the
    installed version's own "nothing can replace it" verdict while it is still installed below FLOOR / BAD"""
    v, vv = str(st.get("verdict") or ""), st.get("verdict_ver")
    if not v.startswith("YT-DLP FAILED HERE"):
        return ""
    if _failed_now(st, vv) or (vv and cur and vkey(vv) == vkey(cur) and (_bad(cur) or vkey(cur) < vkey(FLOOR))):
        return v
    return ""


def _quiet(st, s):
    st["quiet_until"] = _now() + s
    st["quiet_set_at"] = _now()                          # (round 4: below FLOOR / on BAD such a wait is at most QUIET_BELOW_S)


# ---------------------------------------------------------------- what this PC has (offline)
def check():
    """-> (ok, ONE line): the yt-dlp and solver versions, their pairing, Node, Python, the saved verdict - offline, no yt_dlp import"""
    cur, ejs, want, node, st = installed(), ejs_installed(), ejs_wanted(), node_version(), load_state()
    probs = []
    if _half(st):
        probs.append(f"an update stopped half-way ({_half(st).get('from') or '-'} -> {_half(st).get('to')}) - the next ensure makes it "
                     f"whole from the kept files, offline")
    if not cur:
        probs.append("yt-dlp is not installed in this studio's Python - run setup again")
    elif _bad(cur):
        probs.append(f"yt-dlp {cur} is a release that broke YouTube")
    elif vkey(cur) < vkey(FLOOR):
        probs.append(f"yt-dlp {cur} is older than the studio's tested {FLOOR}")
        if not python_ok(_floor_py(st)):
            probs.append(f"this studio's Python {_pyv()[0]}.{_pyv()[1]} cannot take {FLOOR} (it needs {_floor_py(st)}) - run setup again")
    if cur and not pairing_ok(ejs, want):
        probs.append(f"its puzzle solver yt-dlp-ejs is {ejs or 'missing'} - this yt-dlp wants {want}")
    if not node_ok(node):
        probs.append(f"Node {node + ' is below 22' if node else 'is missing'}")
    head = f"yt-dlp {cur or '-'} (ejs {ejs or '-'}, node {node or '-'}, Python {_pyv()[0]}.{_pyv()[1]})"
    fail = _shown_fail(st, cur)
    if probs:
        return False, f"YT-DLP: NOT CURRENT - {head}: " + "; ".join(probs) + f" - {ENSURE}" + (f" (last: {fail})" if fail else "")
    newer = (st.get("newest") or {}).get("ver")
    return True, (f"YT-DLP: OK - {head}" + (f" - newest stable seen: {newer}" if newer and vkey(newer) > vkey(cur) else "")
                  + (f" (last: {fail})" if fail else ""))


def _mature_newer(st, cur):
    """a stable newer than the installed one, already MATURE_H old, not BAD, not failed here, allowed by this Python - answered as
    pick() does (round 3): the newest such one waiting its day (later) = nothing to take now"""
    for ver in sorted(st.get("releases") or {}, key=vkey, reverse=True):
        r = (st.get("releases") or {}).get(ver) or {}
        if vkey(ver) <= vkey(cur or "0"):
            break
        if vkey(ver) < vkey(FLOOR) or _bad(ver) or _failed_now(st, ver) or not python_ok(r.get("py")):
            continue
        if _now() - float(r.get("at") or _now()) < MATURE_H * 3600:
            continue
        return not _later_now(st, ver)
    return False


def due():
    """an ensure is worth its run now (offline, no import): below FLOOR or a BAD release, the solver missing or not matched, a mature
    newer stable already seen, or PyPI not read for 24 h (and not tried in the last hour)"""
    cur, st = installed(), load_state()
    if _half(st):
        return True                                       # (round 2: a swap that stopped half-way - made whole from the kept files)
    if not cur:
        return False                                      # (no yt-dlp at all: setup's job - never a pip run inside a fetch)
    q = float(st.get("quiet_until") or 0)
    if vkey(cur) < vkey(FLOOR) or _bad(cur):             # (round 4: a wait set before FLOOR / BAD changed is at most 3 h here)
        q = min(q, float(st.get("quiet_set_at") or 0) + QUIET_BELOW_S)
    if _now() < q:
        return False                                      # (round 3: its last try failed - never a pip run at every footage run)
    if vkey(cur) < vkey(FLOOR) or _bad(cur) or not pairing_ok(ejs_installed(), ejs_wanted()) or _mature_newer(st, cur):
        return True
    if _now() - float(st.get("pypi_fail_at") or 0) < PYPI_RETRY_S:
        return False
    return _now() - float(st.get("pypi_at") or 0) >= PYPI_EVERY_S


_OLD = {}


def why_old(fresh=False):
    """'' or, in plain words, why this PC gets YouTube's made-for-kids uploads in 360p or not at all whatever the lane (the durable
    YouTube fix, B5 / C2): its yt-dlp below FLOOR (or a BAD release), its Node below 22. Offline; read once per process"""
    if fresh or "v" not in _OLD:
        cur, node = installed(), node_version()
        bits = []
        if cur and (vkey(cur) < vkey(FLOOR) or _bad(cur)):
            bits.append(f"yt-dlp {cur} is a release that broke YouTube" if _bad(cur) else   # (round 2: never "older" for that)
                        f"yt-dlp {cur} is older than the studio's tested {FLOOR}")
        if not node_ok(node):
            bits.append(f"Node {node} is below 22" if node else "Node is missing")
        _OLD.update(v="; ".join(bits), yt=bool(cur and (vkey(cur) < vkey(FLOOR) or _bad(cur))), node=not node_ok(node),
                    versions={"yt_dlp": cur, "ejs": ejs_installed(), "node": node})
    return _OLD["v"]


def lines():
    """the preflight lines (studio/preflight.py, no network): quiet when everything is current"""
    out = []
    cur, ejs, want, node, st = installed(), ejs_installed(), ejs_wanted(), node_version(), load_state()
    if _half(st):
        out.append(f"YT-DLP HALF-WAY: an update stopped half-way ({_half(st).get('from') or '-'} -> {_half(st).get('to')}) - run {ENSURE} "
                   f"yourself, in the background (it makes it whole from the kept files, offline)")
    if cur and _bad(cur):
        out.append(f"YT-DLP OLD: {cur} is a release that broke YouTube - run {ENSURE} yourself, in the background")
    elif cur and vkey(cur) < vkey(FLOOR):
        out.append(f"YT-DLP OLD: {cur} is older than the studio's tested {FLOOR} - YouTube gives this PC 360p or nothing for some "
                   f"videos (made-for-kids uploads) - run {ENSURE} yourself, in the background")
    if cur and not pairing_ok(ejs, want):
        out.append(f"YT-DLP SOLVER: its puzzle solver yt-dlp-ejs is {ejs or 'missing'} - yt-dlp {cur} wants {want} - run {ENSURE} "
                   f"yourself, in the background")
    if not node_ok(node):
        out.append(f"NODE TOO OLD: {node or 'Node is missing'} - yt-dlp needs Node 22+ for YouTube's player puzzle; below that it "
                   f"silently uses only its one JS-less player (visionos), so made-for-kids uploads come in 360p or not at all on ANY "
                   f"yt-dlp - {NODE_FIX}")
    f = _shown_fail(st, cur)
    if f:
        out.append(f)
    return out


# ---------------------------------------------------------------- what runs (the busy guard)
def _mine(for_pid):
    """the footage run that asked (--for-pid): its projects and the words studio.aptrack names them by -> (slugs, words)"""
    slugs, words = set(), set()
    if not for_pid:
        return slugs, words
    proj = os.path.join(ROOT, "projects")
    try:
        names = os.listdir(proj)
    except OSError:
        names = []
    for s in names:
        try:
            with open(os.path.join(proj, s, ".fetch.lock"), encoding="utf-8") as fh:
                if int((json.load(fh) or {}).get("pid") or 0) != int(for_pid):
                    continue
        except (OSError, ValueError, TypeError, AttributeError):
            continue
        slugs.add(s)
        words.add(f'"{s}"')
        try:
            with open(os.path.join(proj, s, "job.json"), encoding="utf-8") as fh:
                t = (json.load(fh) or {}).get("title")
            if t:
                words.add(f'"{t}"')                       # (a page / Autopilot video: aptrack names it by its title)
        except (OSError, ValueError, AttributeError):
            pass
    return slugs, words


def busy(for_pid=None):
    """what downloads from YouTube on this PC right now - a footage run, a link / reference download, a download job, the YouTube lock's
    holder or its queue, a video in the footage line - the --for-pid run (the fetch that asked) never counts -> plain words, or ''"""
    if _BUSY is not None:
        return _BUSY(for_pid) or ""
    me = {int(for_pid or -1), os.getpid()}               # (round 3: the swap guard's own YouTube lock / turn is never "busy")
    slugs, words = _mine(for_pid)
    try:
        from studio import ytlock as YL
        for d in YL.downloads():
            if int(d.get("pid") or 0) in me:
                words.add(str(d.get("what") or "")[:120])
                continue
            return f"{d.get('what') or 'a YouTube download'} is running"
        h = YL.holder()
        if h and int(h.get("pid") or 0) not in me:
            return f"{h.get('what') or 'a YouTube lookup'} holds this PC's YouTube lock ({str(h.get('argv') or '')[:60]})"
        for t in YL._tickets():                          # ("<ns>-<pid>-<thread>.t": a lookup waiting for the YouTube lock)
            p = str(t).split("-")
            if len(p) > 2 and p[1].isdigit() and int(p[1]) not in me:
                return "a YouTube lookup is waiting for this PC's YouTube lock"
    except Exception:                                    # noqa: BLE001 - a guard that cannot read says nothing runs from there
        pass
    try:
        from studio import aptrack as AT
        for x in AT.sourcing(fresh=True):
            w = str(x.get("what") or "")
            if not any(m and m in w for m in words):
                return w or "a YouTube download"
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from studio import joblock as JL                 # (its line: library/sourcing under the tool folder - main() works there)
        for t in JL.queue():
            if t.get("slug") not in slugs and t.get("slug") != "_ytdeps":
                return f'the video "{t.get("slug")}" ' + ("is sourcing its footage" if t.get("turn") else
                                                          "waits for its footage turn" if t.get("state") != "grace" else
                                                          "may redo some of its footage (its footage step is not over)")
    except Exception:                                    # noqa: BLE001
        pass
    return ""


def _restart_studio():
    """the studio page server restarts FIRST (it imports yt_dlp in its own process for link downloads - no process keeps half of the
    old yt_dlp) -> '' (restarted, or none runs, or one that cannot restart itself: its Restart banner then says it), or why NOT NOW"""
    if _RESTART is not None:
        return _RESTART() or ""
    try:
        from app import open as AO
        port = AO.PORT
        if not AO.running(port):
            return ""
        v = AO.version(port) or {}
        if v.get("old"):
            return ""
        before = v.get("boot")
        st, r = AO._http("/api/restart", data={"by": "studio.ytdeps"}, port=port, timeout=15)
        if r.get("busy"):
            return f"the studio is busy with {r['busy']}"
        if st != 200 or not r.get("ok"):
            return ""
        t0 = time.time()
        while time.time() - t0 < RESTART_WAIT_S:
            time.sleep(1.0)
            v2 = AO.version(port)
            if not v2:
                continue
            if v2.get("boot") != before:
                return ""
            x = v2.get("restart") or {}
            if x.get("state") == "busy":
                return f"the studio is busy with {x.get('busy')}"
            if x.get("state") == "failed":
                return f"the studio could not restart ({x.get('error')}) - python -m app.open --restart, then this again"
        return ""
    except Exception:                                    # noqa: BLE001
        return ""


def _studio():
    """(round 2, M2) the studio page server as ensure sees it -> {"runs": False} (none here), {"runs": True, "old": True} (one from
    before V3.1 - it cannot restart itself: its banner says it), else {"runs": True, "ytdlp": its own process imported yt_dlp (None:
    a studio from before this answer - counted as imported), "busy": what it does that its restart would cut off ('' = free)}"""
    if _STUDIO is not None:
        return _STUDIO() or {"runs": False}
    try:
        from app import open as AO
        if not AO.running(AO.PORT):
            return {"runs": False}
        st, v = AO._http("/api/version?busy=1", port=AO.PORT, timeout=10)
        if st == 404:
            return {"runs": True, "old": True}
        v = v if st == 200 and isinstance(v, dict) else {}
        return {"runs": True, "ytdlp": v.get("ytdlp"), "busy": str(v.get("busy") or ""), "ytbusy": str(v.get("ytbusy") or ""),
                "known": "ytbusy" in v}                  # (round 4: a studio running older code never says what it downloads)
    except Exception:                                    # noqa: BLE001 - no answer: as if none runs (the swap's own restart asks again)
        return {"runs": False}


def _studio_block():
    """(round 3, M2 - the studio imports yt_dlp at its boot: urlorder.ensure -> prime) -> '' or NOT NOW's words: the studio page server
    downloads with yt-dlp IN ITS OWN PROCESS right now (a podcast / stream, a Video Reaper reference, a GTA 6 link, a Script Reaper
    voice-over, a Niche Finder job) - a swap under that download could break it. A footage run the page or Autopilot started is not
    that (its own process, which imports yt_dlp only after this check). Asked before the downloads and again at the swap"""
    s = _studio()
    if s.get("runs") and not s.get("old") and s.get("ytbusy"):
        return f"the studio is downloading with yt-dlp ({s['ytbusy']}) - run this again once it is done"
    if s.get("runs") and not s.get("old") and s.get("known") is False:   # (round 4: older code cannot say - it restarts into this
        rb = _restart_studio()                                           #  one first, never read as free)
        return f"the studio runs an older version and could not restart now ({rb})" if rb else ""
    return ""


def _restart_after():
    """(round 3, M2: a restart BEFORE the swap only loaded the old yt_dlp again - the studio imports it at its boot) after a swap that
    worked -> the verdict's words: an idle studio restarts now and takes the new yt-dlp; a busy one (the video a page / Autopilot
    footage run belongs to) keeps it for its Restart banner ('yt-dlp a -> b', app/server.py _ytdlp_changed); none / an old one: ''"""
    s = _studio()
    if not s.get("runs") or s.get("old"):
        return ""
    if s.get("busy"):
        return " - the studio takes it at its next restart (its Restart banner says so once the video is done)"
    rb = _restart_studio()
    return " - the studio restarted to take it" if not rb else f" - the studio takes it at its next restart ({rb})"


class NotNow(Exception):
    pass


@contextlib.contextmanager
def _swap_guard(for_pid):
    """the swap runs in the footage line's turn (no video starts sourcing; the fetch that asked holds its own already) and under the
    YouTube lock (no lookup starts meanwhile)"""
    if _LOCKS is not None:
        with _LOCKS(for_pid):
            yield
        return
    from studio import joblock as JL, ytlock as YL
    held = bool(for_pid) and JL._alive(int(for_pid))   # (round 2: a run that is gone - its job cancelled - holds no turn any more)
    with (contextlib.nullcontext() if held else JL.sourcing_turn("_ytdeps", say=lambda m: None, grace=False)):
        try:
            lk = YL.YtLock(None, wait=SWAP_WAIT_S).__enter__()
        except YL.Busy:
            raise NotNow("a YouTube lookup keeps this PC's YouTube lock") from None
        try:
            yield
        finally:
            lk.__exit__(None, None, None)


# ---------------------------------------------------------------- pip, PyPI and the test children
def _keylog():
    """(bug mxcc6o42, 2026-12-07) one look before a check child, pip or the PyPI read: a key-log path this process can no longer
    open (an antivirus web shield's SSLKEYLOGFILE) makes yt-dlp, pip and requests fail before they connect - a good yt-dlp
    would be marked failed for 7 days, a release held back a day. Set aside when it cannot be opened (studio/tlsenv.py)"""
    try:
        from studio import tlsenv
        tlsenv.ensure(every=0)
    except Exception:                                    # noqa: BLE001 - a look never stops the update it protects
        pass


def _pip(args, timeout=900):
    if _PIP is not None:
        return _PIP(list(args))
    _keylog()
    try:
        p = subprocess.run([sys.executable, "-m", "pip", *args, "--disable-pip-version-check", "--no-input"], capture_output=True,
                           text=True, errors="replace", timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


def _pypi():
    if _PYPI is not None:
        return _PYPI()
    _keylog()
    import requests
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:                                    # noqa: BLE001
        pass
    r = requests.get(PYPI, timeout=20)
    r.raise_for_status()
    return r.json()


def canary_opts():
    """fetch._lookup's own options for the test lookup: _yt_base() as the lookup has it (no download sleeps), signed out, no proxy, no
    logger - plain values only (they reach the child as JSON) - + _FAST_FMT"""
    from studio import cookiecopy, fetch as F
    base = F._yt_base(own_login=False)
    cookiecopy.drop(base.get("cookiefile"))              # (signed out: the temp copy of a download lane's own login that
    o = {}                                               #  netproxy.apply made for these options is not needed - it goes at once)
    for k, v in base.items():
        if k in ("logger", "proxy", "cookiefile", "cookiesfrombrowser", "sleep_interval", "max_sleep_interval"):
            continue
        try:
            json.dumps(v)
        except (TypeError, ValueError):
            continue
        o[k] = v
    o.update(format=F._FAST_FMT, noplaylist=True)
    return o


CHILD_CODE = r'''
import json, os, re, sys
kind, path = sys.argv[1], sys.argv[2]
if path != "-":
try:                                     # (round 2) an antivirus that scans HTTPS: the PC's own certificates, as the studio's requests
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass
out = {"ok": False}
try:
    import yt_dlp, yt_dlp.version
    out["ver"] = yt_dlp.version.__version__
    for line in json.loads(os.environ["YTDEPS_INTERNALS"]):
        exec(line, {})
    try:
        import yt_dlp_ejs
        out["ejs"] = str(getattr(yt_dlp_ejs, "version", "") or "") or None
    except ImportError:
        out["ejs"] = None
    vf = os.path.join(os.path.dirname(yt_dlp.__file__), "extractor", "youtube", "jsc", "_builtin", "vendor", "_info.py")
    want = None
    if os.path.isfile(vf):
        with open(vf, encoding="utf-8") as fh:
            m = re.search(r"""VERSION\s*=\s*['"]([^'"]+)['"]""", fh.read())
        want = m.group(1) if m else None
    out["ejs_want"] = want
    if want and (not out["ejs"] or out["ejs"].split(".")[:2] != want.split(".")[:2]):
        raise RuntimeError(f"its puzzle solver yt-dlp-ejs is {out['ejs'] or 'missing'} - this yt-dlp wants {want}")
    try:
        from yt_dlp.utils._jsruntime import NodeJsRuntime
        info = NodeJsRuntime().info
        out["node"] = bool(info and info.supported)
    except ImportError:
        out["node"] = None
    if kind == "canary":
        with yt_dlp.YoutubeDL(json.loads(os.environ["YTDEPS_OPTS"])) as y:
            info = y.extract_info("https://www.youtube.com/watch?v=" + os.environ["YTDEPS_CANARY"], download=False)
        h = int(info.get("height") or 0)
        out["height"] = h
        if not info.get("url") or not 720 <= h <= 1080:
            raise RuntimeError(f"the test video came in at {h or 'no '}p, not 720-1080p")
    out["ok"] = True
except BaseException as e:
    out["why"] = f"{type(e).__name__}: {str(e)[:300]}"
print("YTDEPS " + json.dumps(out), flush=True)
'''


def _child(kind, path=None):
    """a child Python imports yt_dlp (from `path` first when given) and checks it: 'pretest' / 'post' = the imports, the solver pairing,
    Node and the internals the studio calls; 'canary' = also ONE lookup of the test video with fetch's lookup options, which must pick
    a 720-1080p stream. This process never imports yt_dlp -> (ok, detail)"""
    if _CHILD is not None:
        return _CHILD(kind, path)
    _keylog()
    env = dict(os.environ, YTDEPS_INTERNALS=json.dumps(list(INTERNALS)), YTDEPS_CANARY=CANARY)
    if kind == "canary":
        env["YTDEPS_OPTS"] = json.dumps(canary_opts())
    try:
        p = subprocess.run([sys.executable, "-I", "-c", CHILD_CODE, kind, path or "-"], capture_output=True, text=True, errors="replace",
                           timeout=240, env=env, cwd=tempfile.gettempdir(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        m = re.search(r"^YTDEPS (\{.*\})\s*$", p.stdout or "", re.M)
        d = json.loads(m.group(1)) if m else {"ok": False, "why": ((p.stderr or p.stdout or "").strip().splitlines() or ["no answer"])[-1][:300]}
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        d = {"ok": False, "why": f"{type(e).__name__}: {str(e)[:200]}"}
    return bool(d.get("ok")), d


# ---------------------------------------------------------------- the target
def read_pypi(st, force=False):
    """PyPI's stable yt-dlp releases (at most once a day; not again for an hour after a failed read) -> st with pypi_at, releases
    {ver: {at, py}}, newest {ver, at}. Raises when PyPI cannot be read and no earlier list is kept"""
    rel = st.get("releases")
    if not force and rel and _now() - float(st.get("pypi_at") or 0) < PYPI_EVERY_S:
        return st
    if not force and _now() - float(st.get("pypi_fail_at") or 0) < PYPI_RETRY_S:
        if rel:
            return st
        raise ConnectionError("PyPI could not be read in the last hour")
    try:
        d = _pypi()
    except Exception:
        st["pypi_fail_at"] = _now()
        if rel and not force:
            return st                                     # (an older list is still a list: its versions are still on PyPI)
        raise
    rel = {}
    for ver, files in (d.get("releases") or {}).items():
        if not re.fullmatch(r"\d{4}\.\d{1,2}\.\d{1,2}(\.\d+)?", str(ver)):
            continue                                      # (stable releases only: never a .dev / rc / nightly tag)
        live = [f for f in files or () if not f.get("yanked")]
        if not live:
            continue
        ups = [calendar.timegm(time.strptime(f["upload_time_iso_8601"][:19], "%Y-%m-%dT%H:%M:%S")) for f in live
               if f.get("upload_time_iso_8601")]
        rel[ver] = {"at": min(ups) if ups else _now(), "py": live[0].get("requires_python") or ""}
    if rel:
        nv = max(rel, key=vkey)
        st.update(releases=rel, newest={"ver": nv, "at": rel[nv]["at"]})
    st["pypi_at"] = _now()
    st.pop("pypi_fail_at", None)
    return st


def pick(st, cur):
    """the version to take: the newest stable >= FLOOR, MATURE_H old (no wait while this PC is below FLOOR), not BAD, not failed here
    (until its retry), allowed by this Python -> (version, None) or (None, why)"""
    below = not cur or vkey(cur) < vkey(FLOOR) or _bad(cur)     # (round 2, M1: a release that broke YouTube waits for nothing)
    young = py = None
    for ver in sorted(st.get("releases") or {}, key=vkey, reverse=True):
        r = st["releases"][ver]
        if vkey(ver) < vkey(FLOOR) or _bad(ver) or _failed_now(st, ver):
            continue
        if not python_ok(r.get("py")):
            py = py or (ver, r.get("py"))
            continue
        if not below and _now() - float(r.get("at") or 0) < MATURE_H * 3600:
            young = young or ver
            continue
        if not below and _later_now(st, ver):              # (round 2: its last try said nothing - a day's wait, no older one meanwhile)
            return None, f"{ver} is tried again within a day (its last try here: {(st['later'][ver] or {}).get('why') or '?'})"
        return ver, None
    if py:
        return None, (f"this studio's Python {_pyv()[0]}.{_pyv()[1]} is too old for yt-dlp {py[0]} (it needs {py[1]}) - run setup "
                      f"again")
    if young:
        return None, f"the newest stable {young} is less than {MATURE_H} h old"
    return None, "no stable release fits"


class _Lock:
    """one ensure at a time on this PC: an OS lock on .venv/ytdlp.lock (freed by the OS when the process ends)"""

    def __init__(self):
        self.f = None

    def acquire(self):
        try:
            os.makedirs(VENV, exist_ok=True)
            self.f = open(os.path.join(VENV, "ytdlp.lock"), "a+b")
            if os.name == "nt":
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            if self.f:
                self.f.close()
            self.f = None
            return False

    def release(self):
        if not self.f:
            return
        try:
            if os.name == "nt":
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        self.f.close()
        self.f = None


def _prune(keep):
    root = os.path.dirname(_wheels("x"))
    try:
        for d in os.listdir(root):
            if d not in keep:
                shutil.rmtree(os.path.join(root, d), ignore_errors=True)
    except OSError:
        pass


def _verdict(st, line, code, ver=None):
    st.update(verdict=line, verdict_at=_now(), verdict_ver=ver)
    save_state(st)
    return _done(code, line)


def _fail(st, ver, why):
    st.setdefault("failed", {})[ver] = {"why": why[:300], "at": _now(), "retry_at": _now() + FAIL_RETRY_S}
    if installed() and vkey(ver) == vkey(installed()):  # (round 4: the solver repair of the installed version - a day's wait, as
        _quiet(st, LATER_S)                              #  due() would ask again at every footage run otherwise)
    return _verdict(st, f"YT-DLP FAILED HERE - {ver}: {why[:220]} - the installed version stays; tried again in 7 days or with a newer "
                        f"release (a bug report to Rona if it repeats)", 2, ver)


def _wheel_ver(d, name):
    try:
        for f in sorted(os.listdir(d)):
            m = re.match(rf"{name}-([0-9][\w.]*?)-py", f)
            if m:
                return m.group(1)
    except OSError:
        pass
    return None


def _tail(out):
    return (str(out or "").strip().splitlines() or ["?"])[-1][:200]


def ensure(for_pid=None, canary=True, force=False):
    """take the newest mature stable yt-dlp (the steps in the module text) -> (exit code, its last line)"""
    lk = _Lock()
    if not lk.acquire():
        return _done(3, "YT-DLP: NOT NOW - another yt-dlp update runs on this PC")
    try:
        return _ensure(for_pid, canary, force)
    except NotNow as e:
        return _done(3, f"YT-DLP: NOT NOW - {e}")
    finally:
        lk.release()


def _kept_from(st, cur):
    """(round 2, M1) the version this PC came from, kept offline (its wheels) - never a BAD one, never the installed one, never
    one below FLOOR (2026-11-25: a PC on the BAD 2026.10.26 never falls back to a kept 2026.8.19)"""
    v = str(st.get("from") or "")
    return (v if v and not _bad(v) and vkey(v) != vkey(cur) and vkey(v) >= vkey(FLOOR) and _wheel_ver(_wheels(v), "yt_dlp")
            else None)


def _ensure(for_pid, canary, force):
    st = load_state()
    if _half(st):                                        # (round 2, M2) a swap that stopped half-way: made whole first, offline
        return _repair(st, _half(st), for_pid)
    cur, ejs = installed(), ejs_installed()
    if not cur:
        return _verdict(st, "YT-DLP: OFF - yt-dlp is not installed in this studio's Python - run setup again", 2)
    below = vkey(cur) < vkey(FLOOR) or _bad(cur)
    try:
        st = read_pypi(st, force=force)
    except Exception as e:                               # noqa: BLE001 - offline: the installed version stays
        save_state(st)
        why = f"PyPI could not be read ({type(e).__name__})"
        if _bad(cur) and _kept_from(st, cur):           # (round 2, M1: a release that broke YouTube - the kept one back, offline)
            return _back(st, cur, ejs, _kept_from(st, cur), for_pid)
        if below:
            return _done(2, f"YT-DLP: OFF - {why} - run {ENSURE} again when this PC is online")
        return _done(0, f"YT-DLP: OK - {cur} kept ({why})")
    pair = pairing_ok(ejs, ejs_wanted())
    ver, why = pick(st, cur)
    if not ver and _bad(cur) and _kept_from(st, cur):   # (round 2, M1) nothing fits: the version this PC came from, offline
        return _back(st, cur, ejs, _kept_from(st, cur), for_pid)
    if not ver:
        if why.startswith("this studio's Python") and below:
            return _verdict(st, f"YT-DLP: OFF - {why}", 2)
        if below:                                        # (round 2) below the tested one / a release that broke YouTube, nothing to take
            _quiet(st, QUIET_BELOW_S)                    # (round 3: not again at every footage run)
            return _verdict(st, f"YT-DLP FAILED HERE - {cur} {_why_below(cur)} and no release can replace it here ({why}) - run "
                                f"{ENSURE} again later (a bug report to Rona if it repeats)", 2, cur)
        if pair:
            save_state(st)
            return _done(0, f"YT-DLP: OK - {cur} ({why})")
        ver = cur
    if vkey(ver) <= vkey(cur) and not _bad(cur):        # never a downgrade - except away from a release that broke YouTube (round 2,
        if pair and not force:                           # M1); an unmatched solver = the installed version again with the solver it
            save_state(st)                               # was built for
            return _done(0, f"YT-DLP: OK - {cur} is current (ejs {ejs or '-'})")
        ver = cur
    what = busy(for_pid)
    if what:
        save_state(st)
        return _done(3, f"YT-DLP: NOT NOW - {what}")
    why_r = _studio_block()                             # (round 3, M2) asked BEFORE the downloads and the test lookups: only the
    if why_r:                                           # studio's own yt-dlp downloads stop it - never the video it is making
        save_state(st)
        return _done(3, f"YT-DLP: NOT NOW - {why_r}")
    # 1. downloads first - the target with its [default] packages (wheels only: the swap installs offline), and the way back
    rc, out = _pip(["download", f"yt-dlp[default]=={ver}", "-d", _wheels(ver), "--only-binary", ":all:"])
    nogo = f"{ver} could not be downloaded"
    if rc == 0 and ver != cur:                           # (no swap without the way back: a failed post-check must have it)
        rc, out = _pip(["download", f"yt-dlp=={cur}", *([f"yt-dlp-ejs=={ejs}"] if ejs else []), "--no-deps", "-d", _wheels(cur),
                        "--only-binary", ":all:"])
        nogo = f"the way back to {cur} could not be downloaded"
    if rc != 0:
        if below:
            _quiet(st, QUIET_BELOW_S)                    # (round 3: below FLOOR too - a few hours, never at every footage run)
            save_state(st)
            return _done(2, f"YT-DLP: OFF - {nogo} ({_tail(out)}) - run {ENSURE} again later (by itself: in "
                            f"{QUIET_BELOW_S // 3600} h)")
        _later(st, ver, f"{nogo}: {_tail(out)}")         # (round 2: a day's wait - never a pip run at every footage run)
        _quiet(st, LATER_S)                              # (round 3: the solver repair of the installed version too)
        save_state(st)
        return _done(0, f"YT-DLP: OK - {cur} kept ({nogo}: {_tail(out)}; tried again in a day)")
    new_ejs = _wheel_ver(_wheels(ver), "yt_dlp_ejs")
    node = node_version()
    test = canary and node_ok(node) and ver != cur
    height = tested_both = None
    # 2. the pretest, outside the studio's own packages: the new pair in a temp folder, imported by a child
    tmp = tempfile.mkdtemp(prefix="ytdeps_")
    try:
        rc, out = _pip(["install", "--no-index", "--find-links", _wheels(ver), "--target", tmp, "--no-deps", f"yt-dlp=={ver}",
                        *([f"yt-dlp-ejs=={new_ejs}"] if new_ejs else [])])
        if rc != 0:
            return _fail(st, ver, f"its wheels did not unpack ({_tail(out)})")
        ok, d = _child("pretest", tmp)
        if not ok:
            return _fail(st, ver, f"its pretest failed ({d.get('why')})")
        if node_ok(node) and d.get("node") is False:
            return _fail(st, ver, f"it does not take this PC's Node {node}")
        if test:                                          # 3. ONE real lookup (made for kids): 720-1080p - or the old one decides
            ok, d = _child("canary", tmp)
            if ok:
                height = d.get("height")
            else:                                         # (round 2, M1: a release that broke YouTube is never the judge)
                ok_old = False if _bad(cur) else _child("canary", None)[0]
                if ok_old:
                    return _fail(st, ver, f"the test video failed on it ({d.get('why')}) and still works on {cur}")
                if not below:
                    _later(st, ver, "the test video failed on it and on the installed one too")
                    save_state(st)
                    return _done(0, f"YT-DLP: OK - {cur} kept (the test video failed on {ver} and on {cur} too - YouTube or this "
                                    f"connection, not the version; tried again in a day)")
                tested_both = True                        # (inconclusive, but the installed one is below FLOOR / BAD: taken)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # 4. the swap
    d = _swap(st, ver, cur, ejs, for_pid)
    if isinstance(d, tuple):                              # (NOT NOW / FAILED HERE: its verdict)
        return d
    st.pop("quiet_until", None)
    if ver == cur:
        save_state(st)                                    # (round 4: saved BEFORE the studio's restart - a kill there never leaves
        return _verdict(st, f"YT-DLP: OK - {cur} now has the puzzle solver it was built for (yt-dlp-ejs {d.get('ejs') or new_ejs or '-'})"
                            + _restart_after(), 0)        #  the swap's marker over a whole install)
    st.update({"from": cur, "from_ejs": ejs, "to": ver, "updated_at": _now()})
    (st.get("later") or {}).pop(ver, None)
    _prune({ver, cur})
    if height:
        tail = f" - the test video came in {height}p"
    elif canary and not node_ok(node):
        tail = f" - no test video: Node {node + ' is below 22' if node else 'is missing'} - {NODE_FIX}"
    elif tested_both:
        tail = (f" - the test video failed on {ver} (not tried on {cur}: a release that broke YouTube); taken anyway" if _bad(cur)
                else " - the test video failed on both versions (YouTube or this connection); taken because the old one is below "
                     "the tested one")
    else:
        tail = ""
    save_state(st)                                        # (round 4: saved before the studio's restart)
    return _verdict(st, f"YT-DLP: UPDATED {cur} -> {ver} (ejs {d.get('ejs') or new_ejs or '-'}){tail}{_restart_after()}", 0)


def _swap(st, ver, cur, ejs, for_pid, args=None):
    """step 4: nothing downloads, the studio restarts first when its process imported yt_dlp (asked again here: it may have started a
    link download meanwhile), then pip installs offline from the tested wheels under the swap guard; the post-check; a failure rolls
    back from the kept wheels. (round 2, M2) The swap's marker is saved right before pip runs and goes with the verdict: a swap killed
    half-way is made whole by the next ensure (_repair) -> the post-check's answer (a dict), or ensure's (code, line)"""
    if _gave_up():                                       # (round 4: hook() stopped waiting - its run goes on downloading: never
        save_state(st)                                   #  swapped under it)
        return _done(3, "YT-DLP: NOT NOW - the footage run that asked went on without waiting (30 min) - the next run updates")
    what = busy(for_pid) or _studio_block()            # (round 3: no restart BEFORE the swap - the studio restarts after it)
    if what:
        save_state(st)
        return _done(3, f"YT-DLP: NOT NOW - {what}")
    with _swap_guard(for_pid):
        what = busy(for_pid) or _studio_block()          # (round 3 / 4: once more under the guard - a download that started
        if what:                                         #  meanwhile, here or in the studio's own process)
            raise NotNow(what)
        st["swap"] = {"to": ver, "from": cur, "from_ejs": ejs, "at": _now()}
        save_state(st)
        rc, out = _pip(args or ["install", "--no-index", "--find-links", _wheels(ver), f"yt-dlp[default]=={ver}"])
        ok, d = (False, {"why": _tail(out)}) if rc != 0 else _child("post", None)
        if ok and vkey(d.get("ver")) != vkey(ver):
            ok, d = False, {"why": f"yt-dlp {d.get('ver')} answered, not {ver}"}
        if not ok:
            if vkey(ver) == vkey(cur):
                st.pop("swap", None)
                _quiet(st, LATER_S)                      # (round 4: a solver repair that failed - a day's wait)
                return _verdict(st, f"YT-DLP FAILED HERE - {cur} with its solver: {str(d.get('why'))[:220]} - a bug report to Rona", 2)
            back = rollback(quiet=True, to=cur, ejs=ejs)
            if back.startswith("YT-DLP: back on"):       # (round 3: a way back that failed keeps the marker - the next ensure's
                st.pop("swap", None)                     #  repair goes back to the version it came from)
            return _fail(st, ver, f"the installed {ver} did not pass its check ({d.get('why')}) - {back}")
    st.pop("swap", None)
    return d


def _reinstall_args(ver):
    """a kept version reinstalled offline: every package when its wheels are a whole set (a target's download), else yt-dlp and its
    solver alone (a way back's set: --no-deps)"""
    d = _wheels(ver)
    try:
        whole = any(not f.startswith(("yt_dlp-", "yt_dlp_ejs-")) for f in os.listdir(d))
    except OSError:
        whole = False
    if whole:
        return ["install", "--no-index", "--find-links", d, "--force-reinstall", f"yt-dlp[default]=={ver}"]
    e = _wheel_ver(d, "yt_dlp_ejs")
    return ["install", "--no-index", "--find-links", d, "--no-deps", "--force-reinstall", f"yt-dlp=={ver}", *([f"yt-dlp-ejs=={e}"] if e else [])]


def _back(st, cur, ejs, to, for_pid, why="back from a release that broke YouTube"):
    """(round 2) a kept version back, OFFLINE from its wheels (no 48 h wait, no test video: it ran on this PC before) - under the swap's
    own checks and guard: M1 (this PC on a BAD release, nothing newer fits), or a half-way swap whose target's files are gone"""
    tejs = _wheel_ver(_wheels(to), "yt_dlp_ejs")
    d = _swap(st, to, cur, ejs, for_pid, args=_reinstall_args(to))
    if isinstance(d, tuple):
        return d
    if not tejs and ejs_installed():                     # (a version built without the solver package: it goes, as rollback does)
        _pip(["uninstall", "-y", "yt-dlp-ejs"])
    if cur and vkey(cur) != vkey(to):
        st.update({"from": cur, "from_ejs": ejs, "to": to, "updated_at": _now()})
    st.pop("quiet_until", None)
    save_state(st)                                        # (round 4: saved before the studio's restart)
    return _verdict(st, f"YT-DLP: UPDATED {cur or '-'} -> {to} - {why} (offline, from its kept files){_restart_after()}", 0)


def _repair(st, sw, for_pid):
    """(round 2, M2) a swap that stopped half-way (its process killed mid-install: a crash, a reboot, an end-task) - checked first: a
    whole install is recorded as it is; else the target's kept wheels again (every package reinstalled, offline), else the version it
    came from - nothing downloads meanwhile, as for any swap"""
    to, frm, fejs = str(sw.get("to") or ""), str(sw.get("from") or ""), sw.get("from_ejs")
    ok, d = _child("post", None)
    if ok and vkey(d.get("ver")) == vkey(to):
        st.pop("swap", None)
        if frm and vkey(frm) != vkey(to):
            st.update({"from": frm, "from_ejs": fejs, "to": to, "updated_at": _now()})
        save_state(st)                                    # (round 4: saved before the studio's restart)
        return _verdict(st, f"YT-DLP: UPDATED {frm or '-'} -> {to} (ejs {d.get('ejs') or '-'}) - the update that stopped half-way was "
                            f"whole{_restart_after()}", 0)
    if _wheel_ver(_wheels(to), "yt_dlp") and not _failed_now(st, to):   # (round 3: a version that failed here is never put back)
        d = _swap(st, to, frm or to, fejs, for_pid, args=_reinstall_args(to))
        if isinstance(d, tuple):
            return d
        if frm and vkey(frm) != vkey(to):
            st.update({"from": frm, "from_ejs": fejs, "to": to, "updated_at": _now()})
        save_state(st)                                    # (round 4: saved before the studio's restart)
        return _verdict(st, f"YT-DLP: UPDATED {frm or '-'} -> {to} (ejs {d.get('ejs') or '-'}) - the update that stopped half-way, "
                            f"made whole from its kept files (offline){_restart_after()}", 0)
    if frm and vkey(frm) != vkey(to) and _wheel_ver(_wheels(frm), "yt_dlp"):
        return _back(st, installed() or to, None, frm, for_pid, why=f"the update to {to} stopped half-way and " +
                     ("failed here" if _failed_now(st, to) else "its files are gone"))
    st.pop("swap", None)
    return _verdict(st, f"YT-DLP FAILED HERE - an update stopped half-way ({frm or '-'} -> {to}) and its kept files are gone - run "
                        f"setup again (a bug report to Rona if it repeats)", 2, to)


def rollback(quiet=False, to=None, ejs=None):
    """the kept previous version back, OFFLINE from its wheels (none of the solver among them: the solver package goes too) -> a line"""
    st = load_state()
    to = to or st.get("from")
    if not to or not _wheel_ver(_wheels(to), "yt_dlp"):
        line = "YT-DLP: no kept version to go back to"
        return line if quiet else _done(2, line)[1]
    ejs = ejs or _wheel_ver(_wheels(to), "yt_dlp_ejs")
    rc, out = _pip(["install", "--no-index", "--find-links", _wheels(to), "--no-deps", "--force-reinstall", f"yt-dlp=={to}",
                    *([f"yt-dlp-ejs=={ejs}"] if ejs else [])])
    if rc == 0 and not ejs and ejs_installed():
        _pip(["uninstall", "-y", "yt-dlp-ejs"])
    line = f"YT-DLP: back on {to}" if rc == 0 else f"YT-DLP: the way back to {to} failed ({_tail(out)})"
    return line if quiet else _done(0 if rc == 0 else 2, line)[1]


def _rollback_cmd():
    """python -m studio.ytdeps rollback: under the ensure lock (round 3), nothing downloads, the swap guard; never back to a release
    that broke YouTube; the version left is not taken again for 7 days; an idle studio restarts after it (round 3)"""
    lk = _Lock()
    if not lk.acquire():
        return _done(3, "YT-DLP: NOT NOW - another yt-dlp update runs on this PC")[0]
    try:
        cur, to = installed(), load_state().get("from")
        if not to or not _wheel_ver(_wheels(to), "yt_dlp"):
            return _done(2, "YT-DLP: no kept version to go back to")[0]
        if _bad(to):
            return _done(2, f"YT-DLP: the kept version {to} is a release that broke YouTube - not taken back")[0]
        if cur and vkey(to) == vkey(cur):                # (round 4: a second rollback by hand - never the installed version
            return _done(2, "YT-DLP: no kept version to go back to (it is the installed one)")[0]   #  marked failed)
        what = busy() or _studio_block()
        if what:
            return _done(3, f"YT-DLP: NOT NOW - {what}")[0]
        try:
            with _swap_guard(None):
                what = busy() or _studio_block()         # (round 4: once more under the guard)
                if what:
                    raise NotNow(what)
                line = rollback(quiet=True)
        except NotNow as e:
            return _done(3, f"YT-DLP: NOT NOW - {e}")[0]
        ok = line.startswith("YT-DLP: back on")
        if ok and cur:
            st = load_state()
            st.setdefault("failed", {})[cur] = {"why": "rolled back by hand", "at": _now(), "retry_at": _now() + FAIL_RETRY_S}
            save_state(st)
        _done(0 if ok else 2, line + (_restart_after() if ok else ""))
        return 0 if ok else 2
    finally:
        lk.release()


# ---------------------------------------------------------------- studio.fetch's start (A3)
def hook(say=None):
    """studio.fetch's start, inside its project lock and footage turn and before its first YouTube call: due() and no yt_dlp imported
    yet -> `ensure --for-pid <this run>` as a child, WAITED for (never killed mid-install: its own timeouts bound it - about 1-3 min,
    once per release); its last line is said. Then one line every run: the versions a bug report needs. NOT NOW / offline / FAILED:
    the run goes on with the installed version. Only a run in the tool folder itself (a real run always works there: its projects/
    paths are relative) - a selftest's fetch in a temp folder never updates the tool's yt-dlp; RONA_YTDEPS=0 switches it off"""
    say = say or (lambda m: print(m, flush=True))
    try:
        here = os.path.normcase(os.path.realpath(os.getcwd())) == os.path.normcase(os.path.realpath(ROOT))
        if here and "yt_dlp" not in sys.modules and os.environ.get("RONA_YTDEPS") != "0" and due():
            say("[fetch] yt-dlp: looking for a newer version (at most once a day - an update takes 1-3 minutes)")
            runs = os.path.join(VENV, "ytdlp_runs")       # (round 2, M2: started OUT of this run's process tree - a job's Cancel ends
            os.makedirs(runs, exist_ok=True)              #  the run, never a pip install half-way; its verdict comes in a file)
            _prune_runs(runs)
            res, log = os.path.join(runs, f"{os.getpid()}.txt"), os.path.join(runs, f"{os.getpid()}.log")
            with contextlib.suppress(OSError):
                os.remove(res)
            pid = _spawn([sys.executable, "-m", "studio.ytdeps", "ensure", "--for-pid", str(os.getpid()), "--result", res], log)
            last = _wait_for(pid, res) if pid else ""
            if last.startswith("YT-DLP: the update still runs after"):   # (round 4: this run goes on downloading - the update must
                _write_result(res + ".gaveup", "1")                        #  never swap under it: it answers NOT NOW)
            say(f"[fetch] {last or 'YT-DLP: the update check ended without a verdict (' + ('its log: ' + log if pid else 'it did not start') + ')'}")
    except Exception as e:                               # noqa: BLE001 - never what stops a fetch
        say(f"[fetch] yt-dlp: the update check was skipped ({type(e).__name__})")
    say(f"[fetch] yt-dlp {installed() or '-'} (ejs {ejs_installed() or '-'}, node {node_version() or '-'})")


LAUNCH = r'''
import subprocess, sys
log, args = sys.argv[1], sys.argv[2:]
with open(log, "ab") as f:
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, close_fds=True,
                         creationflags=0x00000008 | 0x00000200)
print(p.pid, flush=True)
'''


def _spawn(args, log):
    """(round 2, M2) `ensure` started OUT of the asking run's process tree -> its pid (0: not started). A page / Autopilot footage run
    is a job whose Cancel ends it with everything under it (taskkill /T, its process group): pip killed mid-install would leave half a
    yt-dlp. Windows: a launcher starts it detached (DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP) and ends at once - no parent left for
    /T to follow; Mac / Linux: its own session"""
    if _SPAWN is not None:
        return _SPAWN(args, log)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        if os.name == "nt":
            p = subprocess.run([sys.executable, "-c", LAUNCH, log, *args], cwd=ROOT, capture_output=True, text=True, timeout=60,
                               env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return int((p.stdout or "").strip() or 0)
        with open(log, "ab") as fh:
            return subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, env=env,
                                    start_new_session=True).pid
    except (OSError, subprocess.SubprocessError, ValueError):
        return 0


def _result(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _gone(pid):
    """the detached ensure ended - (round 3) Mac / Linux: reaped first (a child that ended is a zombie os.kill still finds)"""
    if os.name != "nt":
        try:
            p, _ = os.waitpid(int(pid), os.WNOHANG)
            if p:
                return True
        except (ChildProcessError, OSError):
            pass
    from studio.joblock import _alive
    return not _alive(int(pid))


def _wait_for(pid, res, poll=1.0, limit=None):
    """the detached ensure's verdict: its --result file (its last act), waited for while its process lives - never killed; at most
    WAIT_MAX_S (round 3): the run then goes on with the installed version and the update finishes by itself"""
    t0, lim = time.time(), (WAIT_MAX_S if limit is None else limit)
    while True:
        line = _result(res)
        if line:
            return line
        if _gone(pid):
            time.sleep(0.3)
            return _result(res)
        if time.time() - t0 > lim:
            return (f"YT-DLP: the update still runs after {round(lim / 60) or 1} min - this run goes on with the installed version "
                    f"(the update finishes by itself)")
        time.sleep(poll)


_RESULT = {"path": None}     # (round 4) this ensure's --result file: hook() leaves "<it>.gaveup" when it stopped waiting


def _gave_up():
    p = _RESULT.get("path")
    return bool(p) and os.path.exists(p + ".gaveup")


def _write_result(path, line):
    try:
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(str(line or "") + "\n")
        os.replace(tmp, path)
    except OSError:
        pass


def _prune_runs(runs, days=7):
    try:
        for f in os.listdir(runs):
            p = os.path.join(runs, f)
            if _now() - os.path.getmtime(p) > days * 86400:
                os.remove(p)
    except OSError:
        pass


def _vpy():
    return os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "check"
    os.chdir(ROOT)                                       # (the footage line and the YouTube lock live under the tool folder)
    vpy = _vpy()                                         # (another Python would install into the wrong place: the tool's own)
    if (cmd in ("ensure", "rollback") and os.path.exists(vpy) and not os.environ.get("RONA_YTDEPS_CHILD")
            and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(os.path.abspath(vpy))):
        return subprocess.run([vpy, "-m", "studio.ytdeps", *a], cwd=ROOT, env=dict(os.environ, RONA_YTDEPS_CHILD="1"),
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode   # (round 3: no console window)
    if cmd == "check":
        ok, line = check()
        _say(line)
        return 0 if ok else 1
    if cmd == "lines":
        for ln in lines():
            _say(ln)
        return 0
    if cmd == "rollback":
        return _rollback_cmd()
    if cmd == "ensure":
        pid = a[a.index("--for-pid") + 1] if "--for-pid" in a and a.index("--for-pid") + 1 < len(a) else None
        rp = a[a.index("--result") + 1] if "--result" in a and a.index("--result") + 1 < len(a) else None
        _RESULT["path"] = rp
        code, line = ensure(for_pid=int(pid) if pid and pid.isdigit() else None, canary="--no-canary" not in a, force="--force" in a)
        if rp:                                            # (round 2: hook()'s detached ensure - its verdict, the file it waits on)
            _write_result(rp, line)
        return code
    _say(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main())
