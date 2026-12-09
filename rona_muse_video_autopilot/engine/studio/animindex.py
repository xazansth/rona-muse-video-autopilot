# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - the library index: every animation this PC has (the member's videos, their own styles, the public catalog),
each with a still at once and a short moving preview (research/animation_builder/DESIGN.md sections 1.2-1.4 and 2).

Files (DIR = env RONA_ANIMBUILDER_DIR or library/animbuilder; PUBLIC is always the repo file, PROJ = env RONA_ANIMBUILDER_PROJ or projects/):
  public.json        SHIPPED, owner-made (`publish --owner`): every catalog / pack animation, its reel window, poster time, demo args,
                     kind, name; each public style's palette (DESIGN 1.2)
  index.json         this PC (written atomically by the index job only; the API only reads it): public availability + my videos +
                     my styles + progress + fingerprint (DESIGN 1.3)
  mine.json          added / hidden keys + the page's draft (DESIGN 1.4)
  cache.json         the index job's raw per-part data (video instances, style probes) - only the job reads it
  posters/{p,e,v}_<h12>.jpg, posters/neutral.jpg     posters made on demand (480 px), the neutral still
  clips/e_<h12>.mp4  clips cut from the member's renders (640x360, <= 3 s, muted; C6)
  .index.lock {pid, started}, .index.last {fingerprint, t, rc}, index.log    the detached index job

An animation's KEY = "<style id>:<fn>" (DESIGN 1.6). The internal record A (index.json "animations"[key], entry(key)) =
  {key, fn, style, style_name, mod, bundle, inline, src (catalog | pack | addon | classic | mystyle), from ([video, style, added]),
   name, desc, kind, layout, tags, params, pics, keep_name, wraps, uses, videos {slug: n}, variants {param: [values]},
   examples [{id, slug, title, shot, a, b, poster_t, file, size, mtime, clip, params, score, older_look}],
   win {file, a, b, poster_t, how (devices | probe | public), poster} | None, sample {..} | None, args {..} | None, hidden, ok, why}
  (file paths are ROOT-relative with "/" - absolute when outside the repo; why = source_gone | not_pickable).

  public() -> dict                       public.json (mtime cached; {} when missing)
  index_data() -> dict                   index.json (mtime cached; {} when missing)
  animations() -> {key: A}               the merged view: index.json, else public.json converted; mine.json "added" / "hidden" applied
  entry(key) -> A | None                 one animation (a copy)
  styles_view() / videos_view()          index.json "styles" / "videos" (public.json styles until the first index)
  fingerprint() -> str                   sha1 of the stat pass (projects, style folders, public.json, studio/motion*.py, styles.py, PROBE_V)
  progress() -> dict                     index.json "progress" (running false once the job's pid is gone)
  running() -> pid | None                the live index job (lock_alive: a pid Windows / macOS gave to a NEWER process after a
                                         crash or a shutdown is no holder - its start time is after the lock's "started")
  lock_alive(pid, started) / proc_started(pid)   the pid-lock test every Animation Builder lock uses (.index.lock, .save.lock,
                                         .reel.lock, anim_reel.pid)
  spawn(force=False, video=None) -> bool start the detached low-priority index job when the index is stale (False = not needed / runs)
  run_index(force=False, video=None, cut=True) -> rc     the job itself (python -m studio.animindex index [--bg])
  video_part(slug) -> dict | None        one project's template instances in finished-video time (E-P section 9, the ceil rule)
  poster_urls(A, sv=None) -> (poster, poster_ph)  the card's poster URL (made on demand) and the style's still for the first paint
                                         (sv = the GET's one styles_view(): never one per card)
  poster_name(A) / url_of(rel)           the poster name a card shows (e_ / p_) / the URL a repo media path is served at
  poster(name) -> path | None            /api/animbuilder/thumb/<name>.jpg: made on demand (2 ffmpeg at a time, low priority, neutral on failure)
  window(eid) -> (path, size) | None     the finished render behind example eid, when it is unchanged and not being rendered
  read_range(path, start, end, cap) -> (data, start, end, size)   one <= 2 MiB slice, the file closed again at once (the chunk route)
  clip(eid) -> path | None               a cut clip
  mine() / mine_update(...) / draft() / set_draft(d)                My animations + the page's draft (C7)
  probe(sid) -> {"calls", "total", "match"}   a member style's demo dry run in its own process (python -m studio.animindex probe)
  publish(owner=False)                   OWNER PC only: the public catalog -> public.json
  main(argv)                             index | list | show | add | hide | unhide | draft | publish | probe

Nothing heavy at import time: studio.motion / studio.styles are imported only inside the functions the index job, Save and publish
use - never on the page's GET path (public / index_data / animations / fingerprint / progress / running / spawn / poster_urls / window /
read_range / clip / mine / draft).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time
from collections import Counter
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("RONA_ANIMBUILDER_DIR") or os.path.join(ROOT, "library", "animbuilder")
PUBLIC = os.environ.get("RONA_ANIMBUILDER_PUBLIC") or os.path.join(ROOT, "library", "animbuilder", "public.json")   # (env: tests only)
PROJ = os.environ.get("RONA_ANIMBUILDER_PROJ") or os.path.join(ROOT, "projects")
DRAFT_SEED = os.environ.get("RONA_ANIMBUILDER_SEED") or os.path.join(ROOT, "research", "animation_builder", "reel_index_draft.json")  # publish's seed
V = 1
PROBE_V = 1
FPS = 30.0
LOCK_STALE = 90                       # s - a render / Fast export lock without a heartbeat is stale (render_parts.LOCK_STALE)
CLIP_MAX, CLIP_MIN = 3.0, 1.2         # an example window: at most 3 s; under 1.2 s = poster only
WIN_MAX = 5.0                         # a reel window: at most 5 s of the call
MATCH_S = 0.6                         # a demo's total must equal the reel length +- this
MAX_EX, MAX_EX_VIDEO = 6, 2
CHUNK = 2 * 2 ** 20
KEY_RX = re.compile(r"^[a-z0-9_]{1,40}:[a-z][a-z0-9_]{1,60}$")
POSTER_RX = re.compile(r"^(p|e|v)_[0-9a-f]{12}$")
EID_RX = re.compile(r"^e_[0-9a-f]{12}$")
VARIANT_KEYS = ("kind", "size", "pos", "layout", "light", "mode", "style", "tag", "color", "side", "stage")
MEDIA_KEYS = {"img", "src", "bg", "imgs", "img_a", "img_b", "photos", "images", "pics", "srcs", "media", "map_img", "clip", "video"}
_MEDIA_RX = re.compile(r"\.(jpe?g|png|webp|gif|mp4|mov|webm|m4v|mkv)$", re.I)
_SKIP_KINDS = {"podcast", "shorts", "short", "stickman", "doc3d", "headcast", "clips", "facecam", "stream", "threed"}
STYLE_NAMES = {"classic": "Classic", "caprae": "Caprae", "auto": "Caprae", "report": "Report", "flightred": "Naval Power"}
_LOCK = threading.Lock()
_SEM = threading.BoundedSemaphore(2)          # posters made on demand: 2 ffmpeg at a time in the server
_RC = {}                                      # path -> ((mtime_ns, size), data): the mtime-cached JSON reads
_STAT = {}                                    # path -> (t, (size, mtime)) a 10 s stat cache (reel signatures for p_ names)
_FAILED = {}                                  # poster name -> t of the last failure (no retry for 10 min)


# ================================================================== small helpers
def _f(*p):
    return os.path.join(DIR, *p)


def _J(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _cached(path):
    """a JSON file read once per change (mtime + size); None when missing / unreadable. The result is SHARED - never mutate it"""
    try:
        st = os.stat(path)
    except OSError:
        return None
    sig = (st.st_mtime_ns, st.st_size)
    c = _RC.get(path)
    if c and c[0] == sig:
        return c[1]
    data = _J(path)
    _RC[path] = (sig, data)
    return data


def _write_json(path, data, indent=None):
    """atomic: temp file + os.replace, with the Windows retry of user_styles.write (a reader holding the file open for a moment)"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
    for k in range(20):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if k == 19:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            time.sleep(0.05)


def _rel(p):
    """a ROOT-relative path with "/" (absolute when outside the repo: a test or the owner's read-only PROJ)"""
    if not p:
        return p
    ap = os.path.abspath(p)
    try:
        r = os.path.relpath(ap, ROOT)
    except ValueError:                                  # another drive
        return ap.replace("\\", "/")
    return ap.replace("\\", "/") if r.startswith("..") else r.replace("\\", "/")


def _abs(p):
    return p if not p else (os.path.normpath(p) if os.path.isabs(p) else os.path.normpath(os.path.join(ROOT, p)))


def _sha(s, n=12):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:n]


def _stat(p):
    try:
        st = os.stat(p)
        return st.st_size, round(st.st_mtime, 3)
    except OSError:
        return None


def _stat_cached(p, ttl=10.0):
    now = time.time()
    c = _STAT.get(p)
    if c and now - c[0] < ttl:
        return c[1]
    s = _stat(p)
    _STAT[p] = (now, s)
    return s


def _alive(pid):
    try:
        from studio.joblock import _alive as al
        return bool(pid) and al(int(pid))
    except Exception:
        return False


LOCK_SLACK = 2.0                               # s: a lock is written AFTER its process started (Python's start-up alone takes longer)
_PST = {}                                      # pid -> (when read, its start time) for a few seconds (the GET path asks several times)
_K32 = []


def _etime(s):
    """ps's elapsed time "[[dd-]hh:]mm:ss" -> seconds"""
    s = s.strip()
    d, _, s = s.rpartition("-")
    parts = [int(x) for x in s.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return (int(d) if d else 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]


def proc_started(pid):
    """the start time (epoch s) of a running process, None when it is unknown (no such process, no access, an error). Windows:
    GetProcessTimes (no psutil); macOS / Linux: ps -o etime= (the time since it started - no time-zone / DST reading)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return None
    now = time.time()
    hit = _PST.get(pid)
    if hit and now - hit[0] < 10:
        return hit[1]
    v = None
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            if not _K32:                               # our own kernel32 handle: its argtypes never touch ctypes.windll's
                k = ctypes.WinDLL("kernel32", use_last_error=True)
                k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
                k.GetProcessTimes.restype = wintypes.BOOL
                k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
                k.CloseHandle.argtypes = (wintypes.HANDLE,)
                _K32.append(k)
            k = _K32[0]
            h = k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
            if h:
                try:
                    ft = [wintypes.FILETIME() for _ in range(4)]
                    if k.GetProcessTimes(h, *[ctypes.byref(f) for f in ft]):
                        v = ((ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime) / 1e7 - 11644473600.0
                finally:
                    k.CloseHandle(h)
        else:
            r = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)], capture_output=True, text=True, timeout=5,
                               env=dict(os.environ, LC_ALL="C", LANG="C"))
            s = (r.stdout or "").strip()
            if r.returncode == 0 and s:
                v = now - _etime(s)
    except Exception:
        v = None
    if v is not None:
        _PST[pid] = (now, v)
    return v


def lock_alive(pid, started=None):
    """is the process that wrote a pid lock ({pid, started}) still the one running under that pid? Alive AND it started before the
    lock was written: after a crash or a shutdown Windows / macOS give old pids to NEW processes - a lock with such a pid counted as
    held forever (the tab spun "Finding the animations..." and no index / reel job ever started again; review ab-locks-pid-reuse).
    No "started" or no readable start time: the pid alone decides (as before)"""
    try:
        pid = int(pid or 0)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or not _alive(pid):
        return False
    if pid == os.getpid():
        return True
    try:
        st = float(started)
    except (TypeError, ValueError):
        return True
    if st <= 0:
        return True
    born = proc_started(pid)
    return born is None or born <= st + LOCK_SLACK


def _jsonable(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return repr(v)


def _is_media(v):
    """a value that names a picture / clip (a path, "media:<shot>", a list of them)"""
    if isinstance(v, str):
        return v.startswith("media:") or bool(_MEDIA_RX.search(v.strip())) or v.strip() in ("<clip>", "<still>")
    if isinstance(v, (list, tuple)):
        return bool(v) and all(_is_media(x) or (isinstance(x, (list, tuple)) and x and _is_media(x[0])) for x in v)
    return False


def _marked(v, depth=0):
    """a recorded arg with every picture / clip INSIDE it replaced by "<clip>" / "<still>" (split_compare's (clip, label) sides, a
    card's {"src": ...}, a timeline event's picture): public.json ships, so no path of this PC ever goes into it - the runtime puts
    its stock media where a marker is (animbuilder_rt._markers)"""
    if isinstance(v, str):
        s = v.strip()
        if s.startswith("media:") or _MEDIA_RX.search(s):
            return "<clip>" if s.lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".mkv")) else "<still>"
        return v
    if depth < 4 and isinstance(v, (list, tuple)):
        return [_marked(x, depth + 1) for x in v]
    if depth < 4 and isinstance(v, dict):
        return {k: _marked(x, depth + 1) for k, x in v.items()}
    return v


_HOME = os.path.expanduser("~")


def _leaks(text):
    """the paths of this PC a JSON text holds (the repo folder, the home folder, a drive path): [] = none"""
    out = []
    for p in {ROOT, _HOME}:
        for s in {p, p.replace("\\", "/"), json.dumps(p)[1:-1]}:
            if len(s) > 3 and s.lower() in text.lower():
                out.append(s)
    out += re.findall(r'"[A-Za-z]:(?:\\\\|/)[^"]{0,60}', text)
    return out


def _clean_params(p):
    """a call's params without media (the live sample / reel fill those with the stock media) and without placeholders"""
    out = {}
    for k, v in (p or {}).items():
        if k in MEDIA_KEYS or k == "type" or _is_media(v):
            continue
        if isinstance(v, str) and re.fullmatch(r"<[^<>]*>", v.strip()):
            continue
        out[k] = _jsonable(_marked(v))            # a picture / clip inside a value (a (clip, label) side) -> its marker
    return out


def _lowkw(cmd):
    """(cmd, Popen kwargs) at low CPU priority: Windows BELOW_NORMAL (every child inherits it) + no window, macOS / Linux nice 10"""
    if os.name == "nt":
        return cmd, {"creationflags": 0x08000000 | 0x00004000}
    return ["nice", "-n", "10", *cmd], {}


def _ff(cmd, timeout=30):
    """one ffmpeg / ffprobe at low priority; True when it ended with rc 0 in time (the selftest wraps this to count them)"""
    cmd, kw = _lowkw(list(cmd))
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, **kw)
    except OSError:
        return False
    try:
        p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        return False
    return p.returncode == 0


def _probe_out(args, timeout=60):
    try:
        cmd, kw = _lowkw(["ffprobe", "-v", "error", *args])
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace", **kw)
        return r.stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


_DUR = {}


def _duration(path):
    """seconds of a media file (ffprobe, cached by size + mtime); None when unreadable"""
    s = _stat(path)
    if not s:
        return None
    k = (os.path.abspath(path), s)
    if k not in _DUR:
        o = _probe_out(["-show_entries", "format=duration", "-of", "csv=p=0", path])
        try:
            _DUR[k] = round(float(o.strip().splitlines()[0]), 3)
        except (ValueError, IndexError):
            _DUR[k] = None
    return _DUR[k]


def _nframes(path):
    """the video frames of a file (the mp4 header's count, else counted packets) - premiere._nframes lifted; None = unreadable"""
    for args in (["-show_entries", "stream=nb_frames"], ["-count_packets", "-show_entries", "stream=nb_read_packets"]):
        o = _probe_out(["-select_streams", "v:0", *args, "-of", "csv=p=0", path], timeout=120)
        m = re.match(r"\s*(\d+)", o or "")
        if m and int(m.group(1)) > 0:
            return int(m.group(1))
    return None


# ================================================================== projects (lifted helpers - never an import of premiere / render_parts)
def _finished(slug):
    """the finished long-form video: <slug>_sd.mp4, then <slug>.mp4, else the newest non-part mp4 in out/ (premiere._pick_video)"""
    o = os.path.join(PROJ, slug, "out")
    for n in (f"{slug}_sd.mp4", f"{slug}.mp4"):
        if os.path.isfile(os.path.join(o, n)):
            return os.path.join(o, n)
    try:
        outs = [os.path.join(o, f) for f in os.listdir(o) if f.endswith(".mp4")
                and not re.search(r"phone|^part|^_|before|_autosfx|joined|first7|^short|^video", f)]
    except OSError:
        return None
    outs.sort(key=lambda f: (not f.endswith("_sd.mp4"), -os.path.getmtime(f)))
    return outs[0] if outs else None


def _rendering(slug):
    """a fresh render lock (projects/<slug>/.render.<pid>.lock) or Fast export lock (out/fast/export.lock) - render_parts.render_locks /
    fast_export_running, read against PROJ"""
    now = time.time()
    for p in glob.glob(os.path.join(PROJ, glob.escape(slug), ".render.*.lock")) + [os.path.join(PROJ, slug, "out", "fast", "export.lock")]:
        try:
            if now - os.path.getmtime(p) < LOCK_STALE:
                return True
        except OSError:
            pass
    return False


def _project_slugs():
    """every project folder that may hold a long-form plan (no _ / . prefix, not a render part <slug>_p<k>, has plan.json)"""
    try:
        names = sorted(os.listdir(PROJ))
    except OSError:
        return []
    return [s for s in names if not s.startswith(("_", ".")) and not re.search(r"_p\d+$", s)
            and os.path.isfile(os.path.join(PROJ, s, "plan.json"))]


# ================================================================== the data files (GET path: files only)
def public():
    """public.json (mtime cached; {} when missing) - shared, never mutate it"""
    return _cached(PUBLIC) or {}


def index_data():
    """index.json (mtime cached; {} when missing) - shared, never mutate it"""
    return _cached(_f("index.json")) or {}


def mine():
    """{"added": {key: t}, "hidden": {key: t}} (mine.json)"""
    m = _cached(_f("mine.json")) or {}
    return {"added": dict(m.get("added") or {}), "hidden": dict(m.get("hidden") or {})}


def _mine_raw():
    m = _J(_f("mine.json")) or {}
    m.setdefault("v", V)
    m["added"] = dict(m.get("added") or {})
    m["hidden"] = dict(m.get("hidden") or {})
    return m


def mine_update(add=(), remove=(), hide=(), unhide=()):
    """My animations: add / remove (catalog keys put in My animations), hide / unhide (keys of my videos / styles) -> mine()"""
    with _LOCK:
        m = _mine_raw()
        now = round(time.time(), 1)
        for k in add or ():
            if KEY_RX.match(str(k)):
                m["added"].setdefault(k, now)
                m["hidden"].pop(k, None)
        for k in remove or ():
            m["added"].pop(k, None)
        for k in hide or ():
            if KEY_RX.match(str(k)):
                m["hidden"].setdefault(k, now)
        for k in unhide or ():
            m["hidden"].pop(k, None)
        _write_json(_f("mine.json"), m, indent=1)
    return mine()


def draft():
    """the page's current draft (ticks, labels, colours ... - DESIGN 1.4) or None (C7)"""
    d = (_cached(_f("mine.json")) or {}).get("draft")
    return dict(d) if isinstance(d, dict) else None


def set_draft(d):
    """save the page's draft (None clears it); refuses anything but a small dict"""
    if d is not None and (not isinstance(d, dict) or len(json.dumps(d)) > 64000):
        raise ValueError("a draft is a dict of the panel state (< 64 KB)")
    with _LOCK:
        m = _mine_raw()
        if d is None:
            m.pop("draft", None)
        else:
            d = dict(d)
            d["keys"] = [k for k in (d.get("keys") or []) if KEY_RX.match(str(k))][:48]
            d["at"] = round(time.time(), 1)
            m["draft"] = d
        _write_json(_f("mine.json"), m, indent=1)
    return draft()


def _from_public(key, a, pub):
    """a public.json record in the internal A shape (the Catalog before the first index)"""
    st = (pub.get("styles") or {}).get(a.get("style")) or {}
    win = None
    if a.get("win") and st.get("reel"):
        win = {"file": st["reel"], "a": a["win"][0], "b": a["win"][1], "poster_t": a.get("poster_t", a["win"][0]), "how": "public"}
    args = a.get("args") or None
    return {"key": key, "fn": a.get("fn"), "style": a.get("style"), "style_name": st.get("name") or a.get("style"), "mod": a.get("mod"),
            "bundle": list(a.get("bundle") or []), "inline": a.get("inline"), "src": st.get("src") or "catalog", "from": [],
            "name": a.get("name") or a.get("fn"), "desc": a.get("desc") or "", "kind": a.get("kind") or "other",
            "layout": a.get("layout") or "over", "tags": list(a.get("tags") or []), "params": list(a.get("params") or []),
            "pics": bool(a.get("pics")), "keep_name": bool(a.get("keep_name")), "wraps": a.get("wraps"), "uses": 0, "videos": {},
            "variants": {}, "examples": [], "win": win, "sample": _clean_params(args) if args else None, "args": args,
            "ok": True, "why": None}


_ANIM = {}


def animations():
    """{key: A}: index.json's animations (it holds the public ones this PC really has), else public.json converted; mine.json applied.
    Cached by the three files' signatures; every call returns fresh dicts"""
    idx, pub, m = index_data(), public(), mine()            # (each refreshes its file's signature first)
    sig = tuple(_RC.get(p, (None,))[0] for p in (_f("index.json"), PUBLIC, _f("mine.json")))
    if _ANIM.get("sig") != sig or "data" not in _ANIM:
        base = idx.get("animations")
        if not base:
            base = {k: _from_public(k, a, pub) for k, a in (pub.get("animations") or {}).items()}
        data = {}
        for k, a in base.items():
            A = dict(a)
            A["key"] = k
            fr = [x for x in (A.get("from") or []) if x != "added"]
            if k in m["added"]:
                fr.append("added")
            A["from"] = fr
            A["hidden"] = k in m["hidden"]
            data[k] = A
        _ANIM.update(sig=sig, data=data)
    return {k: dict(a) for k, a in _ANIM["data"].items()}


def entry(key):
    """one animation (internal A shape, a copy) or None"""
    if not KEY_RX.match(str(key or "")):
        return None
    return animations().get(key)


_SV = {}


def styles_view():
    """{sid: {name, src, user, n, palette, look, poster, how}} - index.json's, else public.json's styles (a member's first open:
    built once per public.json, its animations counted in ONE pass - review: it was rebuilt for every card, 290 times a GET)"""
    idx = index_data()
    if idx.get("styles"):
        return {k: dict(v) for k, v in idx["styles"].items()}
    pub = public()
    sig = _RC.get(PUBLIC, (None,))[0]
    if _SV.get("sig") != sig or "data" not in _SV:
        n = Counter(a.get("style") for a in (pub.get("animations") or {}).values() if isinstance(a, dict))
        data = {}
        for sid, st in (pub.get("styles") or {}).items():
            data[sid] = {"name": st.get("name") or sid, "src": st.get("src"), "user": False, "palette": st.get("palette") or {},
                         "look": bool(st.get("look")), "poster": st.get("poster"), "how": "public", "n": n.get(sid, 0)}
        _SV.update(sig=sig, data=data)
    return {k: dict(v) for k, v in _SV["data"].items()}


def videos_view():
    """{slug: {title, status (done | making), date, file, n, keys, poster_t, poster}} - index.json "videos" ({} before the first index)"""
    return {k: dict(v) for k, v in (index_data().get("videos") or {}).items()}


# ================================================================== URLs + posters
def url_of(rel):
    """a ROOT-relative media path -> the URL the studio serves it at (None when it has none)"""
    if not rel:
        return None
    r = rel.replace("\\", "/")
    if r.startswith("app/static/"):
        return "/" + r[len("app/"):]
    m = re.match(r"^(?:user_styles|library/style_pack|library/addons)/([^/]+)/(preview\.mp4|poster\.jpg)$", r)
    if m:
        return f"/user_styles/{m.group(1)}/{m.group(2)}"
    return None


def _pname(win):
    """the p_ poster name of a reel window: sha1(reel | size | mtime | poster_t)[:12] (content-addressed: a new reel = a new name)"""
    if not win or not win.get("file"):
        return None
    if win.get("poster"):
        return win["poster"]
    s = _stat_cached(_abs(win["file"]))
    if not s:
        return None
    return "p_" + _sha(f"{win['file']}|{s[0]}|{s[1]}|{float(win.get('poster_t') or win.get('a') or 0):.2f}")


def _vname(v):
    if not v or not v.get("file"):
        return None
    return v.get("poster") or "v_" + _sha(f"{v['file']}|{v.get('size')}|{v.get('mtime')}")


def poster_name(A):
    """the poster a card shows: its best own example (e_), else its reel window (p_), else None (the style's still only)"""
    for e in A.get("examples") or []:
        if e.get("id"):
            return e["id"]
    return _pname(A.get("win"))


def style_poster_url(sid, sv=None):
    """sv = a styles_view() the caller already has (the GET builds every card with ONE)"""
    st = (sv if isinstance(sv, dict) else styles_view()).get(sid) or {}
    return url_of(st.get("poster"))


def poster_urls(A, sv=None):
    """(poster, poster_ph): the card's real poster (/api/animbuilder/thumb/<name>.jpg, made on demand) and the still it shows at once
    (its style's poster, else the neutral still); sv = a styles_view() the caller already has"""
    n = poster_name(A)
    ph = style_poster_url(A.get("style"), sv) or "/api/animbuilder/thumb/neutral.jpg"
    return (f"/api/animbuilder/thumb/{n}.jpg" if n else None), ph


_NAMES = {}


def _names():
    """poster name -> (absolute file, t) for every name the current data hands out"""
    index_data(), public()
    sig = tuple(_RC.get(p, (None,))[0] for p in (_f("index.json"), PUBLIC))
    if _NAMES.get("sig") == sig and time.time() - _NAMES.get("t", 0) < 30:
        return _NAMES["data"]
    data = {}
    for A in animations().values():
        for e in A.get("examples") or []:
            if e.get("id") and e.get("file"):
                data[e["id"]] = (_abs(e["file"]), float(e.get("poster_t") or e.get("a") or 0))
        w = A.get("win")
        n = _pname(w)
        if n:
            data[n] = (_abs(w["file"]), float(w.get("poster_t") or w.get("a") or 0))
    for v in videos_view().values():
        n = _vname(v)
        if n:
            data[n] = (_abs(v["file"]), float(v.get("poster_t") or 0))
    _NAMES.update(sig=sig, data=data, t=time.time())
    return data


def _neutral():
    """posters/neutral.jpg - a calm dark still (PIL; ffmpeg's colour source as a fallback): a card is never black"""
    out = _f("posters", "neutral.jpg")
    if os.path.isfile(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + f".{os.getpid()}.{threading.get_ident()}.tmp.jpg"
    try:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (480, 270), (14, 17, 22))
        dr = ImageDraw.Draw(im)
        for y in range(270):
            c = int(14 + 18 * (1 - abs(y - 135) / 135))
            dr.line([(0, y), (480, y)], fill=(c, c + 3, c + 8))
        im.save(tmp, quality=85)
    except Exception:
        _ff(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x12161c:s=480x270", "-frames:v", "1", tmp], 30)
    try:
        os.replace(tmp, out)
    except OSError:
        pass
    return out if os.path.isfile(out) else None


def poster(name):
    """the JPEG behind /api/animbuilder/thumb/<name>.jpg: posters/<name>.jpg, made on demand from the file + time the CURRENT data
    gives that name (2 ffmpeg at a time, low priority, 30 s timeout, temp file + os.replace); any failure -> the neutral still.
    None = a name the data does not hand out (the route answers 404)"""
    if name == "neutral":
        return _neutral()
    if not POSTER_RX.match(str(name or "")):
        return None
    out = _f("posters", name + ".jpg")
    if os.path.isfile(out):
        return out
    src = _names().get(name)
    if not src:
        return None
    if time.time() - _FAILED.get(name, 0) < 600:
        return _neutral()
    file, t = src
    with _SEM:
        if os.path.isfile(out):
            return out
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + f".{os.getpid()}.{threading.get_ident()}.tmp.jpg"
        ok = os.path.isfile(file) and _ff(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t):.3f}", "-i", file, "-frames:v", "1",
                                           "-vf", "scale=480:-2", "-q:v", "5", tmp], 30)
        if ok and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
            try:
                os.replace(tmp, out)
                return out
            except OSError:
                pass
        try:
            os.remove(tmp)
        except OSError:
            pass
        _FAILED[name] = time.time()
    return _neutral()


# ================================================================== the chunk route + clips (files closed again at once - Windows)
def _examples():
    index_data()
    sig = _RC.get(_f("index.json"), (None,))[0]
    if _NAMES.get("exsig") != sig or "ex" not in _NAMES:
        ex = {}
        for A in (index_data().get("animations") or {}).values():
            for e in A.get("examples") or []:
                if e.get("id"):
                    ex[e["id"]] = e
        _NAMES.update(exsig=sig, ex=ex)
    return _NAMES["ex"]


def window(eid):
    """(absolute path, size) of the finished render behind example eid - None for an unknown eid, a file whose size / mtime changed
    since the index (re-rendered: wait for the next index) or a video being rendered / Fast-exported right now"""
    if not EID_RX.match(str(eid or "")):
        return None
    e = _examples().get(eid)
    if not e or not e.get("file"):
        return None
    p = _abs(e["file"])
    s = _stat(p)
    if not s or s[0] != e.get("size") or abs(s[1] - float(e.get("mtime") or 0)) > 0.01:
        return None
    if _rendering(e.get("slug") or ""):
        return None
    return p, s[0]


def read_range(path, start=0, end=None, cap=CHUNK):
    """(bytes, start, end, size) of one slice: end' = min(end, start + cap - 1, size - 1); the file is opened, read and closed here
    (a handle held while the browser buffers would make the sound pass's os.replace on _sd.mp4 fail on Windows)"""
    size = os.path.getsize(path)
    start = max(0, int(start or 0))
    if start >= size:
        return b"", start, start - 1, size
    e = size - 1 if end is None else max(start, min(int(end), size - 1))
    e = min(e, start + int(cap) - 1)
    with open(path, "rb") as fh:
        fh.seek(start)
        data = fh.read(e - start + 1)
    return data, start, start + len(data) - 1, size


def clip(eid):
    """clips/<eid>.mp4 when it was cut (C6), else None"""
    if not EID_RX.match(str(eid or "")):
        return None
    p = _f("clips", eid + ".mp4")
    return p if os.path.isfile(p) else None


# ================================================================== fingerprint (a stat pass: milliseconds)
_ISB = {}
RACY_NS = 2 * 10 ** 9                 # a file younger than 2 s when it was read is never cached (it may change again in the same tick)


def _by_stat(cache, path, read):
    """read(path), cached per change of the file: keyed on (mtime_ns, size), and kept only when the file was at least RACY_NS old
    when it was read. Windows stamps a write's mtime with its clock tick (~1-16 ms): two writes in one tick keep the same mtime, and
    with the same size no stat key tells them apart - a file read that young is read again next time instead (git's "racily
    clean" rule). 2026-11-14: a job.json marked done in the same tick as its last progress write kept the cached "In the making"
    (keyed on the mtime alone: the index could miss that a request finished). OSError: no file."""
    st = os.stat(path)
    sig = (st.st_mtime_ns, st.st_size)
    c = cache.get(path)
    if c and c[0] == sig:
        return c[1]
    v = read(path)
    if time.time_ns() - st.st_mtime_ns >= RACY_NS:
        cache[path] = (sig, v)
    else:
        cache.pop(path, None)
    return v


def _is_builder_dir(d):
    """user_styles/<id>/request.json has "anim_builder" (cached per change, _by_stat): builder styles are never sources - skipped"""
    try:
        return _by_stat(_ISB, os.path.join(d, "request.json"), lambda f: bool((_J(f) or {}).get("anim_builder")))
    except OSError:
        return False


_JOB = {}


def _job_state(slug):
    """"done" | "open" | "nojob" (cached per change, _by_stat - never on the mtime alone: two writes in one clock tick share it): a
    video turns from In the making into a finished one when its request is marked done - the finished file alone appears earlier
    (the sound pass writes it before `app.status done`)"""
    try:
        return _by_stat(_JOB, os.path.join(PROJ, slug, "job.json"),
                        lambda f: "done" if str((_J(f) or {}).get("status") or "") == "done" else "open")
    except OSError:
        return "nojob"


def _line(p):
    s = _stat(p)
    return f"{_rel(p)}|{s[0]}|{s[1]}" if s else f"{_rel(p)}|-"


_STYLE_FILES = ("theme.py", "request.json", "preview.mp4", "reel.mp4", os.path.join("research", "devices.json"))


def _fp_parts():
    """{part: sha1}: "public" (public.json, studio/motion*.py + styles.py, every pack / add-on style, PROBE_V), "style:<sid>" (a member
    style's theme.py / request.json / preview / reel / devices.json), "video:<slug>" (plan.json, the finished video's name + size +
    mtime, parts.json)"""
    from studio import user_styles as U
    parts = {}
    pub = [f"probe_v{PROBE_V}|v{V}", _line(PUBLIC), _line(os.path.join(ROOT, "studio", "styles.py"))]
    pub += [_line(f) for f in sorted(glob.glob(os.path.join(ROOT, "studio", "motion*.py")))]
    dirs = []
    if os.path.isdir(U.PACK):
        dirs += [os.path.join(U.PACK, x) for x in sorted(os.listdir(U.PACK))]
    try:
        dirs += [d for _, d in sorted(U._addon_dirs().items())]
    except Exception:
        pass
    for d in dirs:
        if os.path.isdir(d):
            pub += [_line(os.path.join(d, x)) for x in ("theme.py", "request.json", "preview.mp4")]
    parts["public"] = _sha("\n".join(pub), 40)
    if os.path.isdir(U.DIR):
        for sid in sorted(os.listdir(U.DIR)):
            d = os.path.join(U.DIR, sid)
            if not os.path.isdir(d) or not os.path.isfile(os.path.join(d, "theme.py")) or _is_builder_dir(d):
                continue
            parts[f"style:{sid}"] = _sha("\n".join(_line(os.path.join(d, x)) for x in _STYLE_FILES), 40)
    for slug in _project_slugs():
        d = os.path.join(PROJ, slug)
        fin = _finished(slug)
        lines = [_line(os.path.join(d, "plan.json")), _line(os.path.join(d, "parts.json")), _line(fin) if fin else "nofinal",
                 "job:" + _job_state(slug)]
        parts[f"video:{slug}"] = _sha("\n".join(lines), 40)
    return parts


def _fp_of(parts):
    return _sha(json.dumps(sorted(parts.items())), 40)


def fingerprint():
    """sha1 of the whole stat pass (DESIGN 2.7): a changed project / style / public.json / template module = a new fingerprint"""
    return _fp_of(_fp_parts())


# ================================================================== the detached index job: lock, progress, spawn
def running():
    """the pid of the live index job (console included), else None (a dead pid, or one a newer process got: lock_alive)"""
    j = _J(_f(".index.lock")) or {}
    try:
        pid = int(j.get("pid") or 0)
    except (TypeError, ValueError):
        pid = 0
    return pid if pid and lock_alive(pid, j.get("started")) else None


def progress():
    """index.json "progress" ({running, phase, done, total, what}); running is false once the job's pid is gone (a crash)"""
    p = dict(index_data().get("progress") or {})
    if p.get("running") and not running():
        p["running"] = False
    return p


def _take_lock():
    """.index.lock {pid, started}: one index job at a time; a lock whose pid is dead is taken over -> path | None (another runs)"""
    f = _f(".index.lock")
    os.makedirs(DIR, exist_ok=True)
    for _ in range(3):
        try:
            fd = excl_open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # (Windows delete pending -> FileExistsError: held)
            os.write(fd, json.dumps({"pid": os.getpid(), "started": round(time.time(), 1)}).encode())
            os.close(fd)
            return f
        except FileExistsError:
            j = _J(f) or {}
            try:
                pid = int(j.get("pid") or 0)
            except (TypeError, ValueError):
                pid = 0
            if pid == os.getpid():
                return f
            if pid and lock_alive(pid, j.get("started")):
                return None
            if not pid:
                try:                                       # being written by a job that started a moment ago
                    if time.time() - os.path.getmtime(f) < 5:
                        return None
                except OSError:
                    continue
            try:
                os.remove(f)                               # a dead job's lock: taken over
            except OSError:
                return None
    return None


def _drop_lock(f):
    j = _J(f) or {}
    if j.get("pid") == os.getpid():
        try:
            os.remove(f)
        except OSError:
            pass


def spawn(force=False, video=None):
    """start `python -m studio.animindex index --bg` DETACHED at low priority (it survives a studio restart) when the index is missing
    or stale and no index job runs. No crash loop: the same fingerprint is not started again within 10 min of a failed run.
    True = started"""
    if running():
        return False
    fp = fingerprint()
    if not force and not video and index_data().get("fingerprint") == fp:
        return False
    last = _J(_f(".index.last")) or {}
    if not force and last.get("fingerprint") == fp and last.get("rc") != 0 and time.time() - float(last.get("t") or 0) < 600:
        return False
    os.makedirs(DIR, exist_ok=True)
    cmd = [sys.executable, "-u", "-m", "studio.animindex", "index", "--bg"] + (["--force"] if force else []) + (["--video", video] if video else [])
    try:
        from studio import user_styles as U
        if os.path.abspath(U.DIR) != os.path.abspath(os.path.join(ROOT, "user_styles")):
            cmd += ["--styles", U.DIR]                     # a test's temp user_styles
    except Exception:
        pass
    env = dict(os.environ, PYTHONIOENCODING="utf-8", RONA_ANIMBUILDER_DIR=DIR, RONA_ANIMBUILDER_PROJ=PROJ)
    if os.path.abspath(PUBLIC) != os.path.abspath(os.path.join(ROOT, "library", "animbuilder", "public.json")):
        env["RONA_ANIMBUILDER_PUBLIC"] = PUBLIC              # a test's fixture
    env.pop("_RONA_LICENSE_OK", None)                   # the job checks the licence itself
    if os.name == "nt":
        kw = {"creationflags": 0x08000000 | 0x00004000}  # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS (every child inherits it)
    else:
        cmd = ["nice", "-n", "10", *cmd]
        kw = {"start_new_session": True}
    try:
        with open(_f("index.log"), "w", encoding="utf-8") as log:
            subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **kw)
    except OSError:
        return False
    return True


def _write_index(data):
    _write_json(_f("index.json"), data)


def _set_low():
    """the console job lowers itself (a spawned one already is): BELOW_NORMAL / nice 10"""
    try:
        from studio import procprio
        procprio.set_low([os.getpid()], True)
    except Exception:
        pass


# ================================================================== my videos (E-P section 3 + its section 9 reference code)
def _M():
    from studio import motion as M                    # FIRST: user_styles._load before it loads a theme.py twice (E-P pitfall 3)
    return M


def _first_rule(css):
    """the first top-level rule of a style sheet that proves it is on a page (>= 40 chars, no __A__ / __Y__ placeholder)"""
    css = re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)
    for m in re.finditer(r"[^{}@]+\{[^{}]*\}", css):
        r = m.group(0).strip()
        if len(r) >= 40 and "__A__" not in r and "__Y__" not in r:
            return r
    return None


def _rendered(M, K, tp, shot, sources, page, plan_theme, doctor_shots):
    """(True, "") when the shot's template really drew, else (False, why) - hf_build's own auto-fill + required-params check
    (hf_build.py:342-373), a borrowed template whose style's CSS is missing from the part page (built before borrow_theme,
    2026-11-07: invisible), a render-doctor problem shot"""
    if shot.get("id") in doctor_shots:
        return False, "a problem shot (render doctor)"
    fn = getattr(M, tp.get("type") or "", None)
    if fn is None:
        return True, ""                                    # gone since: judged at merge time (source_gone)
    import inspect
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return True, ""
    r = sources.get(str(shot.get("id"))) or {}
    file = r.get("file")
    have = {k for k in tp if k != "type" and tp.get(k) not in (None, "")}
    if "img" in ps and "img" not in have and file and (file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) or fn.__name__.startswith("cl_")):
        have.add("img")
    if "src" in ps and file:
        have.add("src")
    if "bg" in ps and file:
        have.add("bg")
    need = [n for n, p in list(ps.items())[3:] if p.default is p.empty and n not in have and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    if need:
        return False, "missing " + ", ".join(need)
    mt = K.module_theme(fn)
    if page and mt and plan_theme and not K._same_theme(mt, plan_theme):
        try:
            rule = _first_rule(M.THEMES[mt]["css"])
        except Exception:
            rule = None
        if rule and rule not in page:
            return False, "its style's CSS is not on the page (built before 2026-11-07)"
    return True, ""


def _ends(shots, total):
    for a, b in zip(shots, shots[1:]):
        a["end"] = b["start"]
    if shots:
        shots[-1]["end"] = total
    return shots


def video_part(slug):
    """one project -> {slug, title, status (done | making), date, file, size, mtime, frames, parts, timing, n, poster_t, style, theme,
    rows: [{shot, type, params, a, b, poster_t, moved, overlays, rendered, why}]} (None: no long-form template shots). Instance times are
    FINISHED-video seconds: each part = ceil((duration + 0.4) x 30) frames (ONE ffprobe of the finished video; every part measured
    only when the sum is off by > 1 frame), tplsync.start confirmed on the part page (builds before tplsync = on the cut; a shot with
    no footage of its own = on the cut, unless its page has it on its word: a build of 11-07 .. 11-10), windows never before the shot
    (+1 frame), stopping 0.45 s before the next cut (0.1 s with cuts_only), <= 3 s, under 1.2 s = poster only"""
    proj = os.path.join(PROJ, slug)
    plan = _J(os.path.join(proj, "plan.json"))
    if not isinstance(plan, dict):
        return None
    shots = [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    tshots = [s for s in shots if isinstance(s.get("template"), dict) and s["template"].get("type")]
    if not tshots:
        return None
    job = _J(os.path.join(proj, "job.json")) or {}
    if str(job.get("kind") or "").lower() in _SKIP_KINDS:
        return None
    opts = job.get("options") or {}
    style = plan.get("style") or plan.get("theme") or opts.get("style") or ""
    theme = plan.get("theme") or style
    title = job.get("title") or plan.get("title") or slug
    final = _finished(slug) if (job.get("status") == "done" or not job) else None
    out = {"slug": slug, "title": title, "style": style, "theme": theme, "n": len(tshots), "cuts_only": bool(plan.get("cuts_only")),
           "status": "done" if final else "making", "file": None, "size": None, "mtime": None, "frames": None, "parts": None,
           "timing": None, "poster_t": None, "date": None, "rows": []}
    if not final:
        try:
            out["date"] = round(float(job.get("created") or os.path.getmtime(os.path.join(proj, "plan.json"))), 1)
        except (OSError, ValueError, TypeError):
            out["date"] = 0
        out["rows"] = [{"shot": s.get("id"), "type": s["template"]["type"], "params": {k: v for k, v in s["template"].items() if k != "type"},
                        "a": None, "b": None, "poster_t": None, "moved": False, "overlays": len(s.get("overlays") or []), "rendered": True,
                        "why": ""} for s in tshots]
        return out
    st = _stat(final)
    out.update(file=_rel(final), size=st[0], mtime=st[1], date=st[1])
    M = _M()
    from studio import animkinds as K, tplsync as TS
    doc = _J(os.path.join(proj, "out", "doctor.json")) or {}
    bad = {i.get("shot") for i in doc.get("issues") or [] if isinstance(i, dict) and i.get("shot") is not None}
    pj = _J(os.path.join(proj, "parts.json")) or {}
    try:
        n = int(pj.get("parts") or 0)
    except (TypeError, ValueError):
        n = 0
    parts, timing = [], "ceil"
    for k in range(1, n + 1):
        pd = os.path.join(PROJ, f"{slug}_p{k}")
        pp, wd = _J(os.path.join(pd, "plan.json")), _J(os.path.join(pd, "words.json"))
        if not isinstance(pp, dict) or not isinstance(wd, dict):
            parts = []
            break
        parts.append((pd, pp, wd))
    if not parts:                                          # no part folders left (or an old render): the plan's own time
        wd = _J(os.path.join(proj, "words.json"))
        if not isinstance(wd, dict):
            return out
        parts, timing = [(proj, plan, wd)], ("plan" if n > 1 else "ceil")
    total = _nframes(final)
    frames = [math.ceil((float(wd.get("duration") or 0) + 0.4) * FPS - 1e-6) for _, _, wd in parts]
    if total and len(parts) > 1 and abs(sum(frames) - total) > 1:
        meas = [_nframes(os.path.join(pd, "out", "part.mp4")) for pd, _, _ in parts]
        if all(meas) and abs(sum(meas) - total) <= 1:
            frames, timing = meas, "measured"
        else:
            timing = "plan"
    out.update(frames=total, parts=len(parts), timing=timing)
    dur = (total / FPS) if total else (_duration(final) or sum(frames) / FPS)
    out["poster_t"] = round(dur * 0.10, 2)
    master = {s.get("id"): float(s.get("start") or 0) for s in shots}
    off = 0.0
    for (pd, pp, wd), nf in zip(parts, frames):
        if timing == "plan" and len(parts) > 1:            # the frame counts do not add up: the part's start in PLAN time
            first = next((s.get("id") for s in pp.get("shots") or [] if isinstance(s, dict)), None)
            off = master.get(first, off)
        page = ""
        hp = os.path.join(pd, "hf", "index.html")
        if os.path.isfile(hp):
            try:
                with open(hp, encoding="utf-8", errors="replace") as fh:
                    page = fh.read()
            except OSError:
                page = ""
        srcs = _J(os.path.join(pd, "sources.json")) or {}
        pshots = _ends([dict(s) for s in pp.get("shots") or [] if isinstance(s, dict)], float(wd.get("duration") or 0) + 0.4)
        tail = 0.1 if pp.get("cuts_only") else 0.45
        words = wd.get("words") or []
        for s in pshots:
            tp = s.get("template")
            if not isinstance(tp, dict) or not tp.get("type"):
                continue
            try:
                foot = TS.has_footage(s, srcs.get(str(s.get("id")))) if srcs else None
                t_on, why = TS.start(s, words, footage=foot, lands=pp.get("lands"))   # (+ a style's own timing: stylekeys)
                if page and not why and not foot:                  # no footage of its own: on the cut since 2026-11-10 - a render
                    t_w, why_w = TS.start(s, words, footage=True)  # made 11-07 .. 11-10 put it on its word all the same: its page
                    if why_w and f'data-start="{t_w:.3f}"' in page:    # says so (else the preview opens on the bare card stage)
                        t_on, why = t_w, why_w
            except Exception:
                t_on, why = float(s.get("start") or 0), ""
            if why and page and f'data-start="{t_on:.3f}"' not in page:     # built before tplsync (2026-11-07): on the cut
                t_on, why = float(s["start"]), ""
            ok, rwhy = _rendered(M, K, tp, s, srcs, page, pp.get("theme") or theme, bad)
            a = off + max(float(t_on), float(s["start"]) + 1 / FPS)
            room = off + float(s["end"]) - tail - a
            b = a + min(CLIP_MAX, room) if room >= CLIP_MIN else a
            out["rows"].append({"shot": s.get("id"), "type": tp["type"], "params": {k: v for k, v in tp.items() if k != "type"},
                                "a": round(a, 3), "b": round(b, 3), "poster_t": round(a + min(0.62 * max(room, 0.0), 1.9), 3),
                                "moved": bool(why), "overlays": len(s.get("overlays") or []), "rendered": ok, "why": rwhy})
        off += nf / FPS
    return out


# ================================================================== my styles + the probe (a member style's demo, dry, in its own process)
class _Rec:
    """records every call of the wrapped template functions (tplcatalog _Rec): name, t0, dur, depth, the bound args (JSON-able)"""

    def __init__(self, fns):
        self.fns = {id(f): f for f in fns}
        self.calls, self.depth, self.patched = [], 0, []

    def wrap(self, fn):
        import inspect
        rec, sig = self, inspect.signature(fn)

        def w(*a, **k):
            try:
                b = sig.bind(*a, **k)
                b.apply_defaults()
                args = dict(b.arguments)
            except TypeError:
                args = {}
            c = {"fn": fn.__name__, "depth": rec.depth}
            for key in ("t0", "dur"):
                v = args.get(key)
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    c[key] = float(v)
            c["args"] = {}
            for k_, v in args.items():
                if k_ in ("ctx", "t0", "dur") or k_.startswith("*"):
                    continue
                if isinstance(v, (list, tuple)) and v and (k_ in MEDIA_KEYS or _is_media(v)):
                    c["args"][k_] = _jsonable(_marked(v))    # a list keeps its shape: [(still, caption), ...] -> [["<still>", caption], ...]
                elif k_ in MEDIA_KEYS or _is_media(v):
                    c["args"][k_] = "<clip>" if isinstance(v, str) and v.lower().endswith((".mp4", ".mov", ".webm")) else "<still>"
                else:
                    c["args"][k_] = _jsonable(_marked(v))
            rec.calls.append(c)
            rec.depth += 1
            try:
                return fn(*a, **k)
            finally:
                rec.depth -= 1
        w.__dict__.update({k: v for k, v in getattr(fn, "__dict__", {}).items() if k not in ("__wrapped__", "__signature__")})
        w.__name__, w.__wrapped__, w.__signature__ = fn.__name__, fn, sig   # (its attributes kept: Reveal Radar's demo reads
        return w                                                            # gta_reveal_cards.hold_after - its dry run failed)

    def install(self):
        wrappers = {k: self.wrap(f) for k, f in self.fns.items()}
        for mod in list(sys.modules.values()):
            d = getattr(mod, "__dict__", None)
            if not isinstance(d, dict):
                continue
            for k, v in list(d.items()):
                if callable(v) and id(v) in wrappers:
                    d[k] = wrappers[id(v)]
                    self.patched.append((d, k, v))

    def remove(self):
        for d, k, v in self.patched:
            d[k] = v
        self.patched = []


def _dry_run(run, fns, scratch):
    """run(...) with every fn wrapped, Ctx.media / Ctx.__init__ / M.page / subprocess.run stubbed (no copies, no renders, every hf in
    scratch) -> (calls, total)"""
    M = _M()
    rec, total = _Rec(fns), {}
    o_media, o_page, o_init, o_run = M.Ctx.media, M.page, M.Ctx.__init__, subprocess.run
    n = [0]

    def media(self, src):
        return "media/" + os.path.basename(str(src)).replace(" ", "_")

    def page(ctx, t):
        total["t"] = float(t)
        return "<!-- animindex probe -->"

    def init(self, hf_dir, accent=None, theme=None):
        n[0] += 1
        o_init(self, os.path.join(scratch, f"hf{n[0]}"), accent=accent, theme=theme)

    M.Ctx.media, M.page, M.Ctx.__init__ = media, page, init
    subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a[0] if a else [], 0, "", "")
    rec.install()
    try:
        run()
    finally:
        rec.remove()
        M.Ctx.media, M.page, M.Ctx.__init__, subprocess.run = o_media, o_page, o_init, o_run
    return rec.calls, total.get("t")


def _probe_here(sid):
    """in THIS process (the probe subprocess): the member style's demo(<temp dir>) dry -> {"calls", "total", "reel_s", "match"}"""
    M = _M()
    from studio import user_styles as U
    mod = U._load(sid)
    if mod is None or not callable(getattr(mod, "demo", None)):
        return {"calls": [], "total": None, "reel_s": None, "match": False, "error": "no demo"}
    fns = [f for f in getattr(mod, "TEMPLATES", []) if callable(f)]
    scratch = tempfile.mkdtemp(prefix="abprobe_")
    try:
        calls, total = _dry_run(lambda: mod.demo(os.path.join(scratch, "hf")), fns, scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    reel = U.path(sid, "preview.mp4")
    rl = _duration(reel) if os.path.isfile(reel) else None
    match = bool(total and rl and abs(total - rl) <= MATCH_S)
    return {"calls": calls, "total": total, "reel_s": rl, "match": match}


def probe(sid):
    """a member style's demo windows + args: `python -m studio.animindex probe <sid> --out <f>` in its own low-priority process
    (timeout 90 s; a demo rmtrees the hf it gets - always a temp dir) -> {"calls": [{fn, t0, dur, depth, args}], "total", "match"}"""
    from studio import user_styles as U
    fd, out = tempfile.mkstemp(prefix="abprobe_", suffix=".json")
    os.close(fd)
    cmd = [sys.executable, "-m", "studio.animindex", "probe", sid, "--out", out]
    if os.path.abspath(U.DIR) != os.path.abspath(os.path.join(ROOT, "user_styles")):
        cmd += ["--styles", U.DIR]                         # a test's temp user_styles
    cmd, kw = _lowkw(cmd)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90, env=env, errors="replace", **kw)
        res = _J(out) or {"calls": [], "total": None, "match": False, "error": (r.stderr or r.stdout or "")[-300:]}
    except subprocess.TimeoutExpired:
        res = {"calls": [], "total": None, "match": False, "error": "timeout"}
    except OSError as e:
        res = {"calls": [], "total": None, "match": False, "error": str(e)}
    finally:
        try:
            os.remove(out)
        except OSError:
            pass
    return res


def _pick_calls(calls):
    """fn -> the call that shows it best: a top-level call (depth 0), first one not overlapped by another top-level call, else the first"""
    top = [c for c in calls if c.get("depth", 0) == 0 and "t0" in c]
    out = {}
    for c in top:
        a, b = c["t0"], c["t0"] + (c.get("dur") or 0)
        alone = not any(o is not c and o["fn"] != c["fn"] and o["t0"] < b and o["t0"] + (o.get("dur") or 0) > a for o in top)
        if c["fn"] not in out or (alone and not out[c["fn"]][1]):
            out[c["fn"]] = (c, alone)
    return {k: v[0] for k, v in out.items()}


def _call_win(file, c, reel_s=None):
    a = round(float(c["t0"]), 2)
    b = round(a + min(float(c.get("dur") or 0), WIN_MAX), 2)
    if reel_s:
        b = min(b, round(reel_s, 2))
    return {"file": file, "a": a, "b": b, "poster_t": round(a + min(0.62 * (b - a), 1.9), 2)}


_LOOK = re.compile(r"(?:^|[},])\s*([^{}@]*?(?:\.clip\.media|\.media|\.vig\b|\.full\b|\bbody\b|\bhtml\b|\bvideo\b)[^{}]*)\{([^{}]*)\}")


def _has_look(css):
    """the style has page-global rules beyond custom properties (a footage grade / .vig): a "Footage look" (C2)"""
    try:
        from studio import animcolor as AC                 # WP1 (when present): the real scoper says what it drops
        _, dropped = AC.scope_css(css or "", "abx")
        if dropped:
            return True
    except Exception:
        pass
    for m in _LOOK.finditer(re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)):
        body = [d for d in m.group(2).split(";") if d.strip() and not d.strip().startswith("--")]
        if body:
            return True
    return False


def _palette(theme, M, sid=None):
    """{"accent", "accent2", "light", "dark"}: animbuilder_rt.palette (WP1, inside a try: empty until it lands), else the measured
    research/channel_style.json palette of a member style, else the THEME accent alone"""
    out = {}
    try:
        from studio import animbuilder_rt as RT
        p = RT.palette(theme) or {}
        out = {k: p.get(k) for k in ("accent", "accent2", "light", "dark")}
    except Exception:
        out = {}
    if not out.get("accent") and sid:
        try:
            from studio import user_styles as U
            cs = (_J(U.path(sid, "research", "channel_style.json")) or {}).get("palette") or {}
            acc = [a.get("hex") for a in cs.get("accents") or [] if isinstance(a, dict) and a.get("hex")]
            gr = [c[0] for v in (cs.get("graphics") or {}).values() for c in v if isinstance(c, (list, tuple)) and c]
            lum = lambda h: sum(int(h[i:i + 2], 16) for i in (1, 3, 5)) / 765
            out = {"accent": acc[0] if acc else None, "accent2": acc[1] if len(acc) > 1 else None,
                   "light": next((h for h in gr if lum(h) >= 0.86), None), "dark": next((h for h in gr if lum(h) <= 0.16), None)}
        except Exception:
            out = {}
    if not out.get("accent"):
        acc = str((M.THEMES.get(theme) or {}).get("accent") or "")
        out = {"accent": acc if re.fullmatch(r"#[0-9A-Fa-f]{6}", acc) else None, "accent2": None, "light": None, "dark": None}
    return out


def _style_src(sid, entry=None):
    from studio import user_styles as U
    if sid == "classic":
        return "classic"
    if entry and entry.get("user"):
        return "mystyle"
    if os.path.isdir(os.path.join(U.PACK, sid)):
        return "pack"
    try:
        if sid in U._addon_dirs():
            return "addon"
    except Exception:
        pass
    if os.path.isfile(os.path.join(U.DIR, sid, "request.json")):
        return "mystyle"
    return "catalog"


def _style_poster(sid, entry=None):
    from studio import user_styles as U
    if entry and entry.get("poster") and not entry.get("user") and os.path.isfile(os.path.join(ROOT, "app", "static", entry["poster"])):
        return "app/static/" + entry["poster"]
    if os.path.isfile(os.path.join(ROOT, "app", "static", "styles", sid + ".jpg")) and not os.path.isdir(os.path.join(U.DIR, sid)):
        return f"app/static/styles/{sid}.jpg"
    p = U.path(sid, "poster.jpg")
    return _rel(p) if os.path.isfile(p) else None


def _fn_fields(K, fn, style, theme, style_name, src, member=None):
    """the A fields that come from the function itself"""
    return {"fn": fn.__name__, "style": style, "style_name": style_name, "mod": K.mod_of(fn), "bundle": K.bundle(theme, fn),
            "inline": K.inline(theme, fn), "src": src, "name": K.name(fn, member), "desc": K.desc(fn), "kind": K.kind(fn),
            "layout": K.layout(fn), "tags": K.tags(fn), "params": K.params(fn), "pics": K.pics(fn), "keep_name": fn.__name__ in K.KEEP_NAME,
            "wraps": K.wraps(fn)}


def _blank(key, fields):
    A = {"key": key, "from": [], "uses": 0, "videos": {}, "variants": {}, "examples": [], "win": None, "sample": None, "args": None,
         "ok": True, "why": None}
    A.update(fields)
    return A


def _style_fns(M, K, entry, mod=None, extra=()):
    """the pickable functions a style shows: its TEMPLATES + every callable its own planner names (whole words) + extra - each native"""
    tm = [f.__name__ for f in (getattr(mod, "TEMPLATES", None) or []) if callable(f)] if mod else []
    theme = entry.get("theme") or entry.get("id")
    own = sorted(n for n, f in vars(M).items() if callable(f) and (getattr(f, "__module__", "") or "").startswith("studio.motion_")
                 and theme and K.module_theme(f) == theme)          # a built-in style's own module: every template it defines
    pl = (entry.get("planner") or "").split("\n- BORROWED DEVICES")[0]
    names = list(dict.fromkeys(tm + re.findall(r"\b[a-z][a-z0-9_]{2,60}\b", pl) + list(extra) + own))
    st = dict(entry, _templates=tm + list(extra))          # the functions its own demo shows count as named by it
    out = []
    for n in names:
        fn = getattr(M, n, None)
        if fn is None or not K.pickable(fn) or not K.native(fn, st):
            continue
        out.append(fn)
    return out


def _palette_ok(p):
    return {k: (v if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) else None) for k, v in (p or {}).items()
            if k in ("accent", "accent2", "light", "dark")}


def _public_part(M, K, S, av, pub, styles_tbl, keys, log):
    """phase 1: what of the public catalog this PC really has (public.json + styles.available(): installed add-ons, a newer pack)"""
    pst = pub.get("styles") or {}
    by_id = {e["id"]: e for e in av}
    for sid, ps in pst.items():
        theme = (by_id.get(sid) or {}).get("theme") or ("caprae" if sid == "caprae" else sid)
        if sid != "classic" and theme not in M.THEMES:
            continue
        styles_tbl[sid] = {"name": ps.get("name") or sid, "src": ps.get("src") or _style_src(sid), "user": False, "how": "public",
                           "palette": _palette_ok(ps.get("palette")) or _palette(theme, M), "poster": ps.get("poster") or _style_poster(sid, by_id.get(sid)),
                           "look": _has_look((M.THEMES.get(theme) or {}).get("css") if sid != "classic" else ""), "theme": theme, "n": 0}
    for key, a in (pub.get("animations") or {}).items():
        sid, fn = a.get("style"), getattr(M, a.get("fn") or "", None)
        A = _from_public(key, a, pub)
        st = styles_tbl.get(sid)
        if fn is None or st is None:
            A.update(ok=False, why="source_gone")
        else:
            A.update(_fn_fields(K, fn, sid, st["theme"], st["name"], st["src"]))
            A["name"] = a.get("name") or A["name"]
            if not K.pickable(fn):
                A.update(ok=False, why="not_pickable")
            elif any(t not in M.THEMES for t in A["bundle"]):
                A.update(ok=False, why="source_gone")
        A["win"] = dict(A["win"], poster=_pname(A["win"])) if A.get("win") else None
        keys[key] = A
    from studio import user_styles as U
    for e in av:                                           # what public.json does not list: an add-on, a newer pack, a new template
        sid = e["id"]
        if e.get("user") or not K.style_ok(e):
            continue
        try:
            mod = U._load(sid) if os.path.isfile(U.path(sid, "theme.py")) else None
        except Exception:
            mod = None
        fns = _style_fns(M, K, e, mod)
        if not fns:
            continue
        theme = e.get("theme") or sid
        src = _style_src(sid, e)
        if sid not in styles_tbl:
            styles_tbl[sid] = {"name": e.get("name") or sid, "src": src, "user": False, "how": "none", "palette": _palette(theme, M),
                               "poster": _style_poster(sid, e), "look": _has_look((M.THEMES.get(theme) or {}).get("css")), "theme": theme, "n": 0}
        src = styles_tbl[sid]["src"]
        for fn in fns:
            k = f"{sid}:{fn.__name__}"
            if k not in keys:
                keys[k] = _blank(k, _fn_fields(K, fn, sid, theme, styles_tbl[sid]["name"], src))
    if "classic" not in styles_tbl:
        styles_tbl["classic"] = {"name": "Classic", "src": "classic", "user": False, "how": "none", "palette": {}, "poster": None,
                                 "look": False, "theme": "classic", "n": 0}
        for n_, fn in sorted(vars(M).items()):
            if getattr(fn, "__module__", "") == "studio.motion" and K.pickable(fn):
                k = f"classic:{n_}"
                if k not in keys:
                    keys[k] = _blank(k, _fn_fields(K, fn, "classic", "classic", "Classic", "classic"))
    log(f"[animindex] public: {len(styles_tbl)} styles, {len(keys)} animations")


def _member_styles(K):
    """the member's own long-form styles: user_styles/<id>, not a pack, ready, no "format", not an Animation Builder style"""
    from studio import user_styles as U
    out = []
    if not os.path.isdir(U.DIR):
        return out
    for sid in sorted(os.listdir(U.DIR)):
        d = os.path.join(U.DIR, sid)
        r = _J(os.path.join(d, "request.json"))
        if not isinstance(r, dict) or r.get("pack") or not os.path.isfile(os.path.join(d, "theme.py")):
            continue
        if r.get("status") != "ready" or r.get("anim_builder") or r.get("format") not in (None, "", "long") or not K.style_ok(sid):
            continue
        out.append((sid, r))
    return out


def _style_part(M, K, sid, req, cached, log):
    """phase 2: one member style -> {"fns": [names], "wins": {fn: win}, "args": {fn: args}, "how", "probe"} (windows: devices.json
    ours / dur, else the probe when its total matches preview.mp4)"""
    from studio import user_styles as U
    try:
        mod = U._load(sid)
    except Exception as e:
        log(f"[animindex] {sid}: its theme.py does not load ({type(e).__name__}) - left out")
        return None
    if mod is None or not hasattr(mod, "THEME"):
        return None
    entry = dict(getattr(mod, "STYLE", None) or {}, id=sid, theme=sid, user=True)
    fns = _style_fns(M, K, entry, mod)
    preview = U.path(sid, "preview.mp4")
    rel = _rel(preview) if os.path.isfile(preview) else None
    reel_s = _duration(preview) if rel else None
    wins, args, how = {}, {}, "none"
    dev = _J(U.path(sid, "research", "devices.json")) or {}
    for d in dev.get("devices") or []:
        if not isinstance(d, dict) or not rel or d.get("template") in wins:
            continue
        try:
            ours, dd = float(d["ours"]), float(d.get("dur") or 0.6)
        except (KeyError, TypeError, ValueError):
            continue
        a = max(0.0, ours - dd - 0.4)
        b = min(a + CLIP_MAX, reel_s or a + CLIP_MAX)
        if b - a >= CLIP_MIN:
            wins[d["template"]] = {"file": rel, "a": round(a, 2), "b": round(b, 2), "poster_t": round(min(ours, b), 2), "how": "devices"}
            how = "devices"
    pr = cached if (cached and cached.get("calls") is not None) else None
    if fns and pr is None:                                 # once per change of the style (cache.json): windows + the live sample's args
        pr = probe(sid)
        log(f"[animindex] {sid}: probe {len(pr.get('calls') or [])} calls, demo {pr.get('total')} s, preview {pr.get('reel_s')} s"
            + ("" if pr.get("match") else " - no match (style poster only)") + (f" ({pr['error']})" if pr.get("error") else ""))
    if pr:
        for fn, c in _pick_calls(pr.get("calls") or []).items():
            if c.get("args"):
                args.setdefault(fn, c["args"])
            if pr.get("match") and fn not in wins and rel:
                wins[fn] = dict(_call_win(rel, c, reel_s), how="probe")
                how = how if how == "devices" else "probe"
    return {"fns": [f.__name__ for f in fns], "wins": wins, "args": args, "how": how, "probe": pr, "name": entry.get("name") or req.get("name") or sid,
            "poster": _style_poster(sid, entry), "look": _has_look((M.THEMES.get(sid) or {}).get("css")), "theme_mtime": _stat(U.path(sid, "theme.py"))}


# ================================================================== the merge: public + my styles + my videos -> index.json
def _builders():
    """every Animation Builder style's wrapper -> its pick record (recipe picks + retired): a video made in a builder style counts as a
    use of the ORIGINAL key (builder styles are never sources)"""
    from studio import user_styles as U
    out = {}
    if not os.path.isdir(U.DIR):
        return out
    for sid in sorted(os.listdir(U.DIR)):
        r = _J(os.path.join(U.DIR, sid, "request.json"))
        rec = r.get("anim_builder") if isinstance(r, dict) else None
        if not isinstance(rec, dict):
            continue
        for p in list(rec.get("picks") or []) + list(rec.get("retired") or []):
            if isinstance(p, dict) and p.get("w") and p.get("key"):
                out[(sid, p["w"])] = p
                out.setdefault(p["w"], p)
    return out


def _style_entries(M, K, av):
    """id -> the style's entry + "_templates" (its TEMPLATES names), for native()"""
    from studio import user_styles as U
    out = {}
    for e in av:
        tm = []
        if e.get("id") and os.path.isfile(U.path(e["id"], "theme.py")):
            try:
                mod = U._load(e["id"])
                tm = [f.__name__ for f in getattr(mod, "TEMPLATES", None) or [] if callable(f)]
            except Exception:
                tm = []
        out[e["id"]] = dict(e, _templates=tm)
    return out


def _key_for(M, K, typ, vp, st_by_id, builders):
    """(key, fn) of one shot template of a video (DESIGN 1.6): a builder wrapper -> its recipe's original key; a function native to
    the video's style -> "<style>:<fn>"; a borrowed one -> "<its owner>:<fn>"; a function gone from studio.motion -> (key, None)"""
    style, theme = vp.get("style") or vp.get("theme") or "classic", vp.get("theme") or vp.get("style") or "classic"
    fn = getattr(M, typ, None)
    p = builders.get((style, typ)) if builders and K.builder_style(style) else None
    if p is None and builders and (fn is None or K.builder_style(K.owner(fn))):
        p = builders.get(typ)                              # a wrapper of a builder style used anywhere
    if p:
        return p["key"], getattr(M, p.get("fn") or "", None)
    if fn is None:
        return f"{style}:{typ}", None
    if (getattr(fn, "__module__", "") or "").startswith("user_style_") and K.builder_style(K.owner(fn)):
        return f"{K.owner(fn)}:{typ}", None                 # a wrapper whose recipe is gone
    if K.builder_style(style):                             # any other template in a builder style's video (a lower_third, a chapter,
        return f"{K.owner(fn)}:{fn.__name__}", fn          # a borrow): keyed under its OWNER - a builder style is never a SOURCE
    st = st_by_id.get(style) or {"id": style, "theme": theme}   # (DESIGN 1.6: "ab_mix:lower_third" restyled a 2nd builder style)
    if K.native(fn, st):
        return f"{style}:{fn.__name__}", fn
    return f"{K.owner(fn)}:{fn.__name__}", fn


def _ensure_style(M, K, sid, styles_tbl, st_by_id):
    if sid in styles_tbl:
        return styles_tbl[sid]
    from studio import user_styles as U
    e = st_by_id.get(sid) or {}
    req = _J(os.path.join(U.DIR, sid, "request.json")) or {}
    theme = e.get("theme") or sid
    styles_tbl[sid] = {"name": e.get("name") or STYLE_NAMES.get(sid) or req.get("name") or sid.replace("_", " ").title(),
                       "src": _style_src(sid, e), "user": bool(e.get("user")), "how": "none",
                       "palette": _palette(theme, M, sid) if theme in M.THEMES else {}, "poster": _style_poster(sid, e),
                       "look": _has_look((M.THEMES.get(theme) or {}).get("css")) if theme in M.THEMES else False, "theme": theme, "n": 0}
    return styles_tbl[sid]


def _scalar(v):
    return isinstance(v, (str, int, float, bool)) and not (isinstance(v, str) and len(v) > 40)


def _merge(M, K, styles_tbl, pub_keys, sparts, vids, st_by_id, builders):
    """-> {"animations", "videos", "styles"} for index.json"""
    import copy
    keys = copy.deepcopy(pub_keys)
    styles_tbl = copy.deepcopy(styles_tbl)
    from studio import user_styles as U
    for sid, sp in sparts.items():                          # my styles: their animations + reel windows (devices / probe)
        st = _ensure_style(M, K, sid, styles_tbl, st_by_id)
        st.update(name=sp["name"], src="mystyle", user=True, how=sp["how"], poster=sp["poster"] or st.get("poster"), look=sp["look"],
                  palette=_palette(sid, M, sid))
        for n in sp["fns"]:
            fn = getattr(M, n, None)
            if fn is None:
                continue
            k = f"{sid}:{n}"
            A = keys.get(k) or _blank(k, _fn_fields(K, fn, sid, sid, st["name"], "mystyle", member=sid))
            if "style" not in A["from"]:
                A["from"].append("style")
            w = sp["wins"].get(n)
            if w:
                A["win"] = dict(w, poster=_pname(w))
            if sp["args"].get(n):
                A["args"] = A.get("args") or sp["args"][n]
            keys[k] = A
    tmt = {sid: (sp.get("theme_mtime") or (0, 0))[1] for sid, sp in sparts.items()}
    cands, vtab = {}, {}
    for slug, vp in vids.items():                           # my videos: uses, examples, variants
        vk = set()
        for r in vp.get("rows") or []:
            if not r.get("rendered", True):
                continue
            k, fn = _key_for(M, K, r["type"], vp, st_by_id, builders)
            if not KEY_RX.match(k):
                continue
            sid = k.split(":", 1)[0]
            st = _ensure_style(M, K, sid, styles_tbl, st_by_id)
            A = keys.get(k)
            if A is None:
                if fn is not None:
                    A = _blank(k, _fn_fields(K, fn, sid, st["theme"], st["name"], st["src"], member=sid if st.get("user") else None))
                    if not K.pickable(fn, private_ok=True):
                        A.update(ok=False, why="not_pickable")
                    elif any(t not in M.THEMES for t in A["bundle"]):
                        A.update(ok=False, why="source_gone")
                else:
                    A = _blank(k, {"fn": r["type"], "style": sid, "style_name": st["name"], "mod": None, "bundle": [], "inline": None,
                                   "src": st["src"], "name": K._humanise(r["type"][len(sid) + 1:] if r["type"].startswith(sid + "_") else r["type"]),
                                   "desc": "", "kind": "other", "layout": "over",
                                   "tags": [], "params": [], "pics": False, "keep_name": False, "wraps": None})
                    A.update(ok=False, why="source_gone")
                keys[k] = A
            if "video" not in A["from"]:
                A["from"].append("video")
            A["uses"] = A.get("uses", 0) + 1
            A["videos"][slug] = A["videos"].get(slug, 0) + 1
            vk.add(k)
            vals = set()
            for pk in VARIANT_KEYS:
                v = (r.get("params") or {}).get(pk)
                if _scalar(v):
                    lst = A["variants"].setdefault(pk, [])
                    if v not in lst and len(lst) < 8:
                        lst.append(v)
                    vals.add((pk, v))
            if vp.get("status") == "done" and r.get("a") is not None and vp.get("file"):
                L = float(r["b"]) - float(r["a"])
                older = bool(sid in tmt and tmt[sid] and float(vp.get("mtime") or 0) < tmt[sid])
                score = (0 if older else 3) + (2 if L >= 2.2 else 0) + (1 if (r.get("moved") or A.get("layout") == "full") else 0) \
                    - (1 if r.get("overlays") else 0) - (3 if L < CLIP_MIN else 0)
                eid = "e_" + _sha(f"{vp['file']}|{vp['size']}|{vp['mtime']}|{r['shot']}|{r['type']}")
                cands.setdefault(k, []).append({"id": eid, "slug": slug, "title": vp.get("title") or slug, "shot": r["shot"], "a": r["a"],
                                                "b": r["b"], "poster_t": r["poster_t"], "file": vp["file"], "size": vp["size"],
                                                "mtime": vp["mtime"], "clip": f"clips/{eid}.mp4" if os.path.isfile(_f("clips", eid + ".mp4")) else None,
                                                "params": _clean_params(r.get("params")), "score": score, "older_look": older,
                                                "_vals": vals, "_date": float(vp.get("date") or 0)})
        v = {k_: vp.get(k_) for k_ in ("title", "status", "date", "file", "size", "mtime", "frames", "parts", "timing", "n", "poster_t", "style")}
        v["keys"] = len(vk)
        v["poster"] = _vname(v) if v.get("file") else None
        vtab[slug] = v
    for k, lst in cands.items():                            # <= 2 per video, <= 6 in all: a new variant value first, then a new video
        A = keys[k]
        ordered = sorted(lst, key=lambda e: (-e["_date"], -e["score"]))
        picked, per, seen = [], {}, set()

        def take(pred):
            for e in ordered:
                if len(picked) >= MAX_EX:
                    return
                if any(e is x for x in picked) or per.get(e["slug"], 0) >= MAX_EX_VIDEO:
                    continue
                if pred(e):
                    picked.append(e)
                    per[e["slug"]] = per.get(e["slug"], 0) + 1
                    seen.update(e["_vals"])
        take(lambda e: bool(e["_vals"] - seen) and e["score"] > 0)
        take(lambda e: per.get(e["slug"], 0) == 0)
        take(lambda e: True)
        picked.sort(key=lambda e: (-e["score"], -e["_date"]))
        A["examples"] = [{x: y for x, y in e.items() if not x.startswith("_")} for e in picked]
    for k, A in keys.items():                               # the live sample's params: own example > public args > the style's probe
        if A.get("examples"):
            A["sample"] = dict(A["examples"][0].get("params") or {}) or A.get("sample")
        elif not A.get("sample") and A.get("args"):
            A["sample"] = _clean_params(A["args"]) or None
        A["videos"] = dict(sorted(A.get("videos", {}).items(), key=lambda kv: -kv[1]))
    for sid, st in styles_tbl.items():
        st["n"] = sum(1 for A in keys.values() if A.get("style") == sid and A.get("ok"))
    return {"animations": dict(sorted(keys.items())), "videos": vtab, "styles": styles_tbl}


# ================================================================== the job
def _cut_one(file, e):
    """one ffmpeg per example (E-P 5.3): clip (640x360, 25 fps, x264 veryfast crf 30, -g 75 +faststart, muted) + its poster (480 px, at
    a + min(0.62 L, 1.9)) from ONE input seek; temp files + os.replace (content-addressed names: a file the page streams is never
    overwritten)"""
    os.makedirs(_f("clips"), exist_ok=True)
    os.makedirs(_f("posters"), exist_ok=True)
    L = max(0.4, min(CLIP_MAX, float(e["b"]) - float(e["a"])))
    out, pout = _f("clips", e["id"] + ".mp4"), _f("posters", e["id"] + ".jpg")
    tag = f"{os.getpid()}.{threading.get_ident()}"
    tmp, ptmp = _f("clips", f"{e['id']}.{tag}.tmp.mp4"), _f("posters", f"{e['id']}.{tag}.tmp.jpg")
    want_p = not os.path.isfile(pout)
    po = max(0.0, min(float(e.get("poster_t") or e["a"]) - float(e["a"]), L - 0.05))
    graph = "[0:v]fps=25,split=2[c0][p0];[c0]scale=640:360:flags=bicubic,format=yuv420p[c];[p0]scale=480:-2[p]" if want_p else \
        "[0:v]fps=25,scale=640:360:flags=bicubic,format=yuv420p[c]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{float(e['a']):.3f}", "-i", file, "-t", f"{L:.3f}", "-an", "-filter_complex", graph,
           "-map", "[c]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-g", "75", "-movflags", "+faststart", tmp]
    if want_p:
        cmd += ["-map", "[p]", "-ss", f"{po:.3f}", "-frames:v", "1", "-q:v", "5", ptmp]
    ok = _ff(cmd, 120) and os.path.isfile(tmp) and os.path.getsize(tmp) > 0
    try:
        if ok:
            os.replace(tmp, out)
            if want_p and os.path.isfile(ptmp) and os.path.getsize(ptmp) > 0:
                os.replace(ptmp, pout)
    except OSError:
        ok = False
    for t in (tmp, ptmp):
        try:
            os.remove(t)
        except OSError:
            pass
    return ok and os.path.isfile(out)


def _clips_phase(index, prog, log, write):
    todo = []
    for k, A in index["animations"].items():
        ex = A.get("examples") or []
        if ex and not ex[0].get("clip") and float(ex[0]["b"]) - float(ex[0]["a"]) >= CLIP_MIN:
            todo.append((A, ex[0]))
    todo.sort(key=lambda x: (x[0].get("src") in ("catalog", "pack", "addon", "classic"), -float(x[1].get("mtime") or 0)))
    prog.update(phase="clips", done=0, total=len(todo), what="")
    write()
    cut = 0
    for i, (A, e) in enumerate(todo):
        prog.update(done=i, what=A.get("name") or A.get("fn"))
        if _rendering(e.get("slug") or ""):
            continue
        f = _abs(e["file"])
        s = _stat(f)
        if not s or s[0] != e.get("size") or abs(s[1] - float(e.get("mtime") or 0)) > 0.01:
            continue
        if _cut_one(f, e):
            e["clip"] = f"clips/{e['id']}.mp4"
            cut += 1
            if cut % 5 == 0:
                write()
    prog.update(done=len(todo))
    return cut


def _sweep(index):
    """files no current example / name references (posters, clips) and stale temp files go"""
    ex, names = set(), {"neutral"}
    for A in index["animations"].values():
        for e in A.get("examples") or []:
            ex.add(e["id"])
            names.add(e["id"])
        n = (A.get("win") or {}).get("poster")
        if n:
            names.add(n)
    for v in index["videos"].values():
        if v.get("poster"):
            names.add(v["poster"])
    gone = 0
    now = time.time()
    for folder, keep in (("clips", ex), ("posters", names)):
        for p in glob.glob(_f(folder, "*")):
            b = os.path.basename(p)
            stem = b.split(".", 1)[0]
            try:
                if ".tmp" in b:
                    if now - os.path.getmtime(p) > 3600:
                        os.remove(p)
                        gone += 1
                elif stem not in keep:
                    os.remove(p)
                    gone += 1
            except OSError:
                pass
    return gone


def run_index(force=False, video=None, cut=True, log=print):
    """the index job: (1) public availability, (2) my styles (devices.json / probe), (3) my videos (changed parts only) -> index.json,
    (4) clips (C6), (5) sweep. One at a time (.index.lock; a dead pid's lock is taken over). -> 0 ok, 1 failed, 2 another job runs"""
    lk = _take_lock()
    if not lk:
        log("[animindex] an index job is already running - this one stops")
        return 2
    rc, fp = 1, None
    try:
        parts = _fp_parts()
        fp = _fp_of(parts)
        _write_json(_f(".index.last"), {"fingerprint": fp, "t": round(time.time(), 1), "rc": None})
        rc = _run(parts, fp, force, video, cut, log)
    except Exception as e:                                  # noqa: BLE001 - the page keeps the last good index.json
        import traceback
        traceback.print_exc()
        log(f"[animindex] the index failed: {type(e).__name__}: {e}")
        try:
            old = _J(_f("index.json")) or {}
            old["progress"] = dict(old.get("progress") or {}, running=False, phase="error", what=f"{type(e).__name__}: {str(e)[:160]}")
            _write_index(old)
        except Exception:
            pass
        rc = 1
    finally:
        try:
            _write_json(_f(".index.last"), {"fingerprint": fp, "t": round(time.time(), 1), "rc": rc})
        except Exception:
            pass
        _drop_lock(lk)
    return rc


def _run(parts, fp, force, video, cut, log):
    t0 = time.time()
    old = _J(_f("index.json")) or {}
    cache = _J(_f("cache.json")) or {}
    if force or cache.get("v") != PROBE_V or not isinstance(cache.get("parts"), dict):
        cache = {"v": PROBE_V, "parts": {}}
    cparts = cache["parts"]
    keep = {k: old[k] for k in ("animations", "videos", "styles", "fingerprint", "parts", "built") if k in old}
    prog = {"running": True, "phase": "public", "done": 0, "total": 0, "what": "", "started": round(t0, 1)}
    state = {"index": dict(keep, v=V, probe_v=PROBE_V, progress=prog)}

    def write():
        state["index"]["progress"] = dict(prog)
        _write_index(state["index"])
    write()
    M = _M()
    from studio import styles as S, animkinds as K
    av = S.available()
    st_by_id = _style_entries(M, K, av)
    builders = _builders()
    styles_tbl, pub_keys = {}, {}
    _public_part(M, K, S, av, public(), styles_tbl, pub_keys, log)
    mys = _member_styles(K)
    prog.update(phase="styles", done=0, total=len(mys))
    write()
    sparts = {}
    for i, (sid, req) in enumerate(mys):
        pk = f"style:{sid}"
        c = cparts.get(pk) or {}
        sp = _style_part(M, K, sid, req, c.get("probe") if c.get("sha") == parts.get(pk) else None, log)
        if sp:
            sparts[sid] = sp
            cparts[pk] = {"sha": parts.get(pk), "probe": sp.get("probe")}
        prog.update(done=i + 1, what=(sp or {}).get("name") or sid)
    slugs = _project_slugs()
    pub_sha = parts.get("public")
    vids = {s: cparts[f"video:{s}"]["data"] for s in slugs if (cparts.get(f"video:{s}") or {}).get("data")}
    prog.update(phase="videos", done=0, total=len(slugs))
    write()
    last = 0.0
    for i, slug in enumerate(slugs):
        pk = f"video:{slug}"
        c = cparts.get(pk) or {}
        if force or slug == video or c.get("sha") != parts.get(pk) or c.get("pub") != pub_sha or "data" not in c:
            try:
                vp = video_part(slug)
            except Exception as e:                          # noqa: BLE001 - one odd project never stops the index
                log(f"[animindex] {slug}: left out ({type(e).__name__}: {str(e)[:160]})")
                vp = None
            cparts[pk] = {"sha": parts.get(pk), "pub": pub_sha, "data": vp}
            if vp:
                vids[slug] = vp
            else:
                vids.pop(slug, None)
            prog.update(done=i + 1, what=(vp or {}).get("title") or slug)
            if time.time() - last > 1.5:                    # cards appear while the job runs (the old fingerprint stays until the end)
                state["index"].update(_merge(M, K, styles_tbl, pub_keys, sparts, vids, st_by_id, builders))
                write()
                last = time.time()
        else:
            prog.update(done=i + 1)
    for pk in [k for k in cparts if k not in parts]:        # projects / styles that are gone
        cparts.pop(pk, None)
    data = _merge(M, K, styles_tbl, pub_keys, sparts, vids, st_by_id, builders)
    state["index"] = {"v": V, "probe_v": PROBE_V, "built": round(time.time(), 1), "fingerprint": fp, "parts": parts, "progress": prog, **data}
    prog.update(phase="clips" if cut else "done", done=len(slugs), total=len(slugs), what="")
    write()
    _write_json(_f("cache.json"), cache)
    log(f"[animindex] index: {len(data['animations'])} animations ({sum(1 for a in data['animations'].values() if a.get('from'))} in My "
        f"animations), {len(data['videos'])} videos, {len(data['styles'])} styles in {time.time() - t0:.1f} s")
    if cut:
        n = _clips_phase(state["index"], prog, log, write)
        log(f"[animindex] clips: {n} cut")
    gone = _sweep(state["index"])
    prog.update(running=False, phase="done", what="", t=round(time.time() - t0, 1))
    write()
    if gone:
        log(f"[animindex] swept {gone} old files")
    return 0


# ================================================================== publish (OWNER PC only) -> public.json
CLASSIC_ARGS = {   # sample calls of templates no shipped reel shows (tplcatalog _x_classic / EXTRAS: text only, media = placeholders)
    "chapter": {"num": "1", "title": "THE LAST REFINERY", "sub": "when a country|runs out of fuel"},
    "highlight_box": {"bg": "<clip>", "text": "Why would a refinery shut down?"},
    "price_plate": {"bg": "<clip>", "value": 100000, "label": "One-way delivery"},
    "big_stat_roll": {"bg": "<clip>", "value": 19, "word": "UNITS"},
    "typewriter_highlight": {"bg": "<clip>", "words": "*Speed* is exactly what kills its *range.*", "x": 640, "y": 470, "width": 1100},
    "spaced_title": {"bg": "<clip>", "title": "The Outback Field"},
    "lower_third": {"kicker": "FIELD REPORT", "text": "Roma, Queensland"},
    "list_panel": {"kicker": "WHAT IT NEEDS", "items": ["Crude oil", "Fresh water", "Cheap power"]},
    "pill": {"text": "The fuel problem"},
    "photo_caption": {"img": "<still>", "caption": "THE FIRST OIL FIELD"},
    "bubbles": {"img_a": "<still>", "img_b": "<still>", "label_a": "ELECTRIC", "label_b": "PETROL"},
    "split_tag": {"left": "<clip>", "right": "<clip>", "tag": "300 KM vs 900 KM"},
    "callouts": {"img": "<still>", "labels": [[1060, 450, 1300, 250, "Turbo"], [700, 500, 540, 300, "Intake"], [1180, 520, 1420, 760, "Exhaust"]]},
    "fill_bar": {"title": "Fuel the country imports", "value": 90, "source": "Illustrative figure"},
    "gh_zoom": {"src": "<clip>", "x": 1250, "y": 480, "zoom": 2.2, "label": "Look closer", "source": "Official trailer"},
    "gh_spot": {"items": [["A hidden billboard", "0:42"], ["The new beach town", "1:05"], ["A second hero car", "1:31"]]},
    "gh_source": {"text": "Local news · Miami"}, "fact_box": {"text": "Half a million $"}, "flag_badge": {"country": "sk"},
    "price_pop": {"text": "$1.50", "x": 1500, "y": 560}, "specimen_plaque": {"name": "Carbonatite", "sub": "(Ca, Na, K) CO3-rich igneous rock"},
    "ft_kicker": {"text": "May 17, 2026 · Mojave Desert, California"}, "ft_credit": {"text": "Footage · NASA"},
    "name_lower": {"name": "Maria Lopez", "role": "Chief geologist"}, "top_tag": {"text": "The fuel problem"},
    "quote_type": {"text": "“Flow testing is the moment of truth for any discovery.”"}, "price_type": {"text": "£7,500"},
    "cl_caption": {"text": "The first issue"}, "cl_sfx": {"text": "Kraka-thoom!"}, "stamp": {"text": "A lie"},
    "gh_stamp": {"kind": "confirmed", "sub": "Rockstar Games"},
}


def _bind_args(fn, args):
    """the sample args a template really takes (keyword names checked against its signature)"""
    import inspect
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return {}
    kw = any(p.kind == p.VAR_KEYWORD for p in ps.values())
    return {k: v for k, v in (args or {}).items() if k in ps or kw}


def _demo_runner(M, K, e, mod, hf):
    """the callable that builds a style's shipped reel, dry (None = no demo to probe: navalpower reuses flighttest's, hookdoc is a builder)"""
    sid, theme = e["id"], e.get("theme") or e["id"]
    if sid == "caprae":
        from studio import motion_auto as AU
        return AU.demo_caprae
    if mod is not None:
        return (lambda: mod.demo(hf)) if callable(getattr(mod, "demo", None)) else None
    th = M.THEMES.get(theme)
    name = next((m for m, x in list(sys.modules.items()) if m.startswith("studio.motion_") and getattr(x, "THEME", None) is th), None)
    if not name or sid == "navalpower":
        return None
    dm = getattr(sys.modules[name], "demo", None)
    return dm if callable(dm) else None


def _git_sha():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def publish(owner=False, out=None, only=None, log=print, seed_file=None):
    """OWNER PC only (`python -m studio.animbuilder publish --owner`): every catalog / pack / add-on style's demo DRY (the tplcatalog
    _Rec technique: every template wrapped, media / page / renders stubbed, each hf in a temp dir) -> each animation's reel window
    (kept only when the demo's total equals the shipped reel +- 0.6 s; else the verified windows of research/animation_builder/
    reel_index_draft.json when that reel has not changed), demo args (media -> "<clip>" / "<still>"), kind, name, palettes ->
    public.json. Module demos rmtree their own projects/_motion_demo/<id>/hf (accepted on the owner PC, E-P 10) - never on a member PC."""
    if not owner:
        raise SystemExit("publish is the OWNER's step: python -m studio.animbuilder publish --owner (it runs every catalog / pack demo "
                         "dry - never on a member PC; members get public.json with git pull)")
    M = _M()
    from studio import styles as S, animkinds as K, user_styles as U
    import inspect
    av = S.available()
    seed = (_J(seed_file or DRAFT_SEED) or {}).get("reels") or {}
    if not seed:
        log(f"[publish] no reel seed at {seed_file or DRAFT_SEED} - only this run's demo probes give windows")
    entries = [e for e in av if not e.get("user") and K.style_ok(e)]
    if "caprae" not in {e["id"] for e in entries} and "caprae" in M.THEMES:
        entries.append({"id": "caprae", "theme": "caprae", "name": "Caprae", "preview": "styles/caprae.mp4", "poster": "styles/caprae.jpg",
                        "planner": ""})                     # the default theme's shipped reel (no catalog card of its own)
    allfns = [f for f in vars(M).values() if callable(f) and K._sig(f) and list(K._sig(f).parameters)[:3] == ["ctx", "t0", "dur"]]
    demo_root = os.path.join(ROOT, "projects", "_motion_demo")
    had = {d for d in (os.path.dirname(demo_root), demo_root) if os.path.isdir(d)} | set(glob.glob(os.path.join(demo_root, "*")))
    before = set(glob.glob(os.path.join(demo_root, "*", "hf")))
    styles_out, anims, probes = {}, {}, {}
    for e in entries:
        sid, theme = e["id"], e.get("theme") or e["id"]
        if only and sid not in only:
            continue
        src = _style_src(sid, e)
        mod = None
        if src in ("pack", "addon"):
            try:
                mod = U._load(sid)
            except Exception as ex:
                log(f"[publish] {sid}: theme.py does not load ({type(ex).__name__}) - skipped")
                continue
        if src in ("pack", "addon"):
            reel = U.path(sid, "preview.mp4")
        else:
            reel = os.path.join(ROOT, "app", "static", e.get("preview") or f"styles/{sid}.mp4")
        reel = reel if os.path.isfile(reel) else None
        reel_s = _duration(reel) if reel else None
        calls, total = [], None
        scratch = tempfile.mkdtemp(prefix="abpublish_")
        try:
            run = _demo_runner(M, K, e, mod, os.path.join(scratch, "hf"))
            if sid == "navalpower" and "flighttest" in probes:
                calls, total = probes["flighttest"]
            elif run and reel:
                calls, total = _dry_run(run, allfns + [f for f in getattr(mod, "TEMPLATES", None) or [] if callable(f)], scratch)
                probes[sid] = (calls, total)
        except BaseException as ex:                         # noqa: BLE001 - a demo that needs the owner's inputs: no windows
            if isinstance(ex, KeyboardInterrupt):
                raise
            log(f"[publish] {sid}: its demo did not run dry ({type(ex).__name__}: {str(ex)[:120]})")
            calls, total = [], None
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        verified = bool(total and reel_s and abs(total - reel_s) <= MATCH_S)
        picked = _pick_calls(calls) if verified else {}
        seedw = {}
        sd = seed.get(sid) or {}
        if not verified and sd.get("verified") and reel_s and abs(float(sd.get("reel_s") or 0) - reel_s) <= MATCH_S:
            for w in sd.get("windows") or []:
                if isinstance(w, list) and len(w) == 3 and w[0] not in seedw:
                    seedw[w[0]] = {"t0": float(w[1]), "dur": float(w[2]), "fn": w[0], "depth": 0}
            verified = bool(seedw)
        first_args = {}
        for c in calls:
            if c.get("depth", 0) == 0 and c.get("args") and c["fn"] not in first_args:
                first_args[c["fn"]] = c["args"]
        fns = _style_fns(M, K, e, mod, extra=[c["fn"] for c in calls if c.get("depth", 0) == 0] + list(seedw))
        n = 0
        for fn in fns:
            if K.PRIVATE.search(fn.__module__ or ""):
                continue
            key = f"{sid}:{fn.__name__}"
            if not KEY_RX.match(key):
                continue
            c = picked.get(fn.__name__) or seedw.get(fn.__name__)
            w = _call_win(None, c, reel_s) if (c and reel) else None
            args = _bind_args(fn, first_args.get(fn.__name__) or CLASSIC_ARGS.get(fn.__name__) or {})
            anims[key] = {"fn": fn.__name__, "style": sid, "mod": K.mod_of(fn), "bundle": K.bundle(theme, fn), "inline": K.inline(theme, fn),
                          "win": [w["a"], w["b"]] if w else None, "poster_t": w["poster_t"] if w else None, "args": args or None,
                          "layout": K.layout(fn), "kind": K.kind(fn), "tags": K.tags(fn), "name": K.name(fn), "desc": K.desc(fn),
                          "params": K.params(fn), "pics": K.pics(fn), "keep_name": fn.__name__ in K.KEEP_NAME, "wraps": K.wraps(fn)}
            n += 1
        if not n:
            continue
        styles_out[sid] = {"name": e.get("name") or STYLE_NAMES.get(sid) or sid, "src": src, "reel": _rel(reel) if reel else None,
                           "reel_s": reel_s, "poster": _style_poster(sid, e), "verified": verified,
                           "palette": _palette(theme, M), "look": _has_look((M.THEMES.get(theme) or {}).get("css"))}
        log(f"[publish] {sid}: {n} animations, demo {total and round(total, 2)} s, reel {reel_s} s"
            + (" - windows" if verified else " - NO windows (style poster only)") + (" (seed)" if seedw else ""))
    for h in set(glob.glob(os.path.join(demo_root, "*", "hf"))) - before:
        shutil.rmtree(h, ignore_errors=True)                # a demo's own new hf dir (the probe wrote into a temp dir)
    for d in sorted(set(glob.glob(os.path.join(demo_root, "*"))) - had) + [demo_root, os.path.dirname(demo_root)]:
        if d not in had and os.path.isdir(d):
            try:
                os.rmdir(d)                                 # only the EMPTY folders this run made (a checkout without projects/)
            except OSError:
                pass
    if not only or "classic" in only:
        styles_out["classic"] = {"name": "Classic", "src": "classic", "reel": None, "reel_s": None, "poster": None, "verified": False,
                                 "palette": {}, "look": False}
        for n_, fn in sorted(vars(M).items()):
            if getattr(fn, "__module__", "") == "studio.motion" and K.pickable(fn):
                anims[f"classic:{n_}"] = {"fn": n_, "style": "classic", "mod": "studio.motion", "bundle": [], "inline": "classic", "win": None,
                                          "poster_t": None, "args": _bind_args(fn, CLASSIC_ARGS.get(n_) or {}) or None, "layout": K.layout(fn),
                                          "kind": K.kind(fn), "tags": K.tags(fn), "name": K.name(fn), "desc": K.desc(fn), "params": K.params(fn),
                                          "pics": K.pics(fn), "keep_name": False, "wraps": None}
    bad = [k for k, a in anims.items() if K.PRIVATE.search(a.get("mod") or "") or K.PRIVATE_THEMES.match(a["style"])]
    if bad:
        raise SystemExit("[publish] refusing to write private animations: " + ", ".join(bad[:8]))
    bad = [f"{k} ({_leaks(json.dumps(a))[0][:60]})" for k, a in list(anims.items()) + list(styles_out.items()) if _leaks(json.dumps(a))]
    if bad:                                                 # public.json ships to every member: never a path of the owner's PC
        raise SystemExit("[publish] refusing to write paths of this PC into public.json: " + "; ".join(bad[:8]))
    data = {"v": V, "probe_v": PROBE_V, "made": time.strftime("%Y-%m-%d"), "app": _git_sha(), "styles": styles_out,
            "animations": dict(sorted(anims.items()))}
    path = out or PUBLIC
    _write_json(path, data, indent=1)
    log(f"[publish] {len(anims)} animations of {len(styles_out)} styles -> {path} ({os.path.getsize(path) // 1024} KB)")
    return data


# ================================================================== console (python -m studio.animbuilder forwards these verbs here)
def _match(A, a):
    if a.get("kind") and A.get("kind") != a["kind"]:
        return False
    if a.get("style") and A.get("style") != a["style"]:
        return False
    if a.get("video") and a["video"] not in (A.get("videos") or {}):
        return False
    if a.get("search"):
        hay = " ".join(str(x) for x in (A.get("name"), A.get("desc"), A.get("style_name"), A.get("fn"), " ".join(A.get("tags") or []))).lower()
        if not all(w in hay for w in a["search"].lower().split()):
            return False
    return True


def _opts(argv, flags=(), values=()):
    out, rest, i = {}, [], 0
    while i < len(argv):
        x = argv[i]
        if x.startswith("--") and x[2:] in flags:
            out[x[2:]] = True
        elif x.startswith("--") and x[2:] in values and i + 1 < len(argv):
            out[x[2:]] = argv[i + 1]
            i += 1
        else:
            rest.append(x)
        i += 1
    return out, rest


def _fmt_t(s):
    s = float(s or 0)
    return f"{int(s // 60)}m{s % 60:04.1f}s"


def _arg(v):
    """a console value as it is typed again: in double quotes when it is more than one plain word (bash and PowerShell read them
    alike; a double quote inside is dropped - the search compares words)"""
    v = str(v).replace('"', "")
    return v if re.fullmatch(r"[\w:./,-]+", v) else f'"{v}"'


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv.pop(0) if argv else "help"
    if cmd in ("index", "probe", "publish"):
        sys.dont_write_bytecode = True                     # never a __pycache__ written into a member's style folder
    if cmd == "index":
        o, _ = _opts(argv, ("force", "no-cut", "bg"), ("video", "styles"))
        if o.get("styles"):
            from studio import user_styles as U
            U.DIR = o["styles"]
        if not o.get("bg"):
            _set_low()
            print("[animindex] indexing this PC's animations at low priority (the page does it by itself when the tab opens) ...")
        rc = run_index(force=bool(o.get("force")), video=o.get("video"), cut=not o.get("no-cut"))
        if not o.get("bg") and rc == 0:
            a = index_data().get("animations") or {}
            print(f"[animindex] done: {sum(1 for x in a.values() if x.get('from'))} in My animations, {len(a)} in all -> {_f('index.json')}")
        return rc
    if cmd == "list":
        o, _ = _opts(argv, ("mine", "public", "all"), ("kind", "style", "video", "search"))
        anims = animations()
        mineset = {k for k, A in anims.items() if A.get("from") and not A.get("hidden")}
        if o.get("all"):
            sel = list(anims)
        elif o.get("public"):
            sel = [k for k, A in anims.items() if A.get("src") in ("catalog", "pack", "addon", "classic")]
        elif o.get("mine") or mineset:
            sel = sorted(mineset, key=lambda k: (-anims[k].get("uses", 0), k))
        else:
            sel = list(anims)
        n = 0
        for k in sel:
            A = anims[k]
            if not _match(A, o):
                continue
            n += 1
            why = "" if A.get("ok") else f"  [{A.get('why')}]"
            fr = ",".join(A.get("from") or []) or A.get("src")
            uses = f"  {A['uses']} use{'' if A['uses'] == 1 else 's'}" if A.get("uses") else ""
            print(f"{k}  {A.get('name')} - {A.get('style_name')} ({A.get('kind')}, {A.get('layout')}; {fr}){uses}{why}")
        # (2026-11-15) once the member has My animations, list shows only those (as --mine does; --public only the studio's own):
        # matches outside them were left out without a word - "no animation matches - ... index builds the index" when none of
        # theirs matched (the index had them), the rest hidden when one did (borrow's refusal sent Claude here for a style pack's
        # keys). Say how many it left out and give the same command with --all
        shown = set(sel)
        more = sum(1 for k, A in anims.items() if k not in shown and _match(A, o))
        if more:
            where = "the catalog, the packs and the add-ons" if o.get("public") else "My animations"
            how = ("--public lists only those" if o.get("public") else "--mine lists only those" if o.get("mine")
                   else "once there are any, list shows only My animations")
            again = "python -m studio.animbuilder list --all" + "".join(f" --{f} {_arg(o[f])}" for f in ("kind", "style", "video", "search")
                                                                         if o.get(f))
            many = f"{more} {'animation matches' if more == 1 else 'animations match'}"
            print(f"(none of {where} matches - {how}; {many.replace(' ', ' other ', 1)}: {again})" if not n else
                  f"({many.replace(' ', ' more ', 1)} outside {where} - {how}: {again} lists every one)")
        elif not n:
            print("(no animation matches - python -m studio.animbuilder index builds the index)")
        return 0
    if cmd == "show":
        if not argv:
            print("show <key>")
            return 1
        A = entry(argv[0])
        if not A:
            print(f"no animation {argv[0]} on this PC (list shows the keys)")
            return 1
        print(f"{A['key']}  {A.get('name')}  -  {A.get('desc')}")
        print(f"  from: {A.get('style_name')} ({A.get('src')}) {A.get('mod')}.{A.get('fn')}" + (f" (wraps {A['wraps']})" if A.get("wraps") else ""))
        print(f"  kind {A.get('kind')}, {A.get('layout')}, tags {', '.join(A.get('tags') or [])}; CSS {' + '.join(A.get('bundle') or []) or 'base'}"
              + ("; console only (needs pictures)" if A.get("pics") else "") + ("; keeps its name" if A.get("keep_name") else ""))
        print("  params: " + ", ".join(p["n"] + ("" if p.get("req") else f"={json.dumps(p.get('d'))}") for p in A.get("params") or []))
        if A.get("variants"):
            print("  variants: " + "; ".join(f"{k}: {', '.join(map(str, v))}" for k, v in A["variants"].items()))
        if A.get("uses"):
            print(f"  {A['uses']} use{'' if A['uses'] == 1 else 's'} in " + ", ".join(f"{s} ({n})" for s, n in (A.get("videos") or {}).items()))
        for e in A.get("examples") or []:
            print(f"  example {e['id']}: {e.get('title')} at {_fmt_t(e['a'])} (shot {e['shot']}){' - clip cut' if e.get('clip') else ''}"
                  + (" - older look" if e.get("older_look") else ""))
        if A.get("win"):
            w = A["win"]
            print(f"  reel window: {w['file']} {w['a']}-{w['b']} s ({w.get('how')})")
        if A.get("sample"):
            print(f"  sample: {json.dumps(A['sample'], ensure_ascii=False)[:300]}")
        if not A.get("ok"):
            print(f"  NOT pickable: {A.get('why')}")
        return 0
    if cmd in ("add", "remove", "hide", "unhide"):
        bad = [k for k in argv if not KEY_RX.match(k)]
        if bad or not argv:
            print(f"{cmd} <key>... (keys look like flighttest:ft_bignum){' - not a key: ' + ', '.join(bad) if bad else ''}")
            return 1
        m = mine_update(**{cmd: argv})
        print(f"My animations: {len(m['added'])} added from the catalog, {len(m['hidden'])} hidden")
        return 0
    if cmd == "draft":
        d = draft()
        if not d:
            print("no draft (nothing ticked on the page yet)")
            return 0
        print(json.dumps(d, indent=1, ensure_ascii=False))
        return 0
    if cmd == "publish":
        o, _ = _opts(argv, ("owner",), ("out", "only", "seed"))
        publish(owner=bool(o.get("owner")), out=o.get("out"), only=set(o["only"].split(",")) if o.get("only") else None,
                seed_file=o.get("seed"))
        return 0
    if cmd == "probe":
        o, rest = _opts(argv, (), ("out", "styles"))
        if not rest:
            print("probe <sid> --out <file>")
            return 1
        if o.get("styles"):
            from studio import user_styles as U
            U.DIR = o["styles"]
        _M()
        res = _probe_here(rest[0])
        if o.get("out"):
            _write_json(o["out"], res)
        else:
            print(json.dumps({k: v for k, v in res.items() if k != "calls"}), len(res.get("calls") or []), "calls")
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
