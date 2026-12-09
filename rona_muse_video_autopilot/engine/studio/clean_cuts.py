# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Make every video shot one continuous camera take: no cut, dissolve or black flash inside its visible window.

python -m studio.clean_cuts <slug> [--apply]

For each video shot the clip's visible window (shot length + transition overlap) is scanned with per-frame scene scores.
A frame scoring > HARD is a cut; DISSOLVE_N consecutive frames > SOFT is a dissolve; luma < 18 is a black frame.
 - shots hand-cut from a whole source video in pool/ (sources.json "from") are re-cut: the source is scanned once and the
   nearest clean window (searching outward from the original start, up to +-SEARCH s) is used;
 - other clips: if the clip file itself has a clean sub-window long enough, it is trimmed to it; otherwise reported.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, os, re, subprocess, sys, tempfile, threading, time
from studio import enc as ENC  # noqa: E402  (NVENC when available)

HARD, SOFT, DISSOLVE_N, SEARCH = 0.28, 0.06, 6, 60.0
POOL_IDS = {}

# ---- one decode per (file version, window): scene scores + luma histograms for drift_times come from the SAME ffmpeg read,
# cached in memory and in %TEMP%/rona_cutscan (shared by every engine / process; keyed on path + size + mtime + window + the
# ffmpeg build, so a re-cut file is scanned again). Only a complete decode is cached: a failed or cut-short ffmpeg run is
# used once and scanned again next time. RONA_NO_CUT_CACHE=1 turns the disk cache off.
_SCAN_V = 2                                    # bump when the scan output changes (invalidates the disk cache)
_DFPS, _DW, _DH = 4, 64, 36                    # drift_times' default sampling (frames compared 1 s apart)
_MEM, _MSZ, _MLOCK, _INFL, _TL = {}, {}, threading.Lock(), {}, threading.local()
_MEM_MAX = 1_000_000                           # in-memory budget: score rows + 8 x histogram rows (~150 MB); oldest out first
_CDIR = os.path.join(tempfile.gettempdir(), "rona_cutscan")
_RX_T, _RX_S, _RX_Y = (re.compile(r"pts_time:([\d.]+)"), re.compile(r"lavfi\.scene_score=([\d.]+)"),
                       re.compile(r"lavfi\.signalstats\.YAVG=([\d.]+)"))
_NOVIDEO = ("matches no streams", "does not contain any stream")           # a real "no picture" answer (cached)
_DECERR = ("error submitting packet to decoder", "error while decoding", "decoding error", "cuda_error",
           "failed to transfer data", "hardware device setup failed")      # a GPU decode that is not to be trusted


def _key(path, t0, dur):
    st = os.stat(path)
    raw = (f"{_SCAN_V}|{ENC.ffmpeg_id()}|{os.path.abspath(path).lower()}|{st.st_size}|{st.st_mtime_ns}|{float(t0):.3f}|"
           f"{(f'{float(dur):.3f}' if dur else '')}")
    return hashlib.sha1(raw.encode()).hexdigest()


class _Scores:
    """(t, scene, yavg) per frame from ffmpeg's metadata=print lines, fed one line at a time while ffmpeg runs"""

    def __init__(self):
        self.out, self.cur = [], {}

    def feed(self, line):
        cur = self.cur
        m = _RX_T.search(line)
        if m:
            if cur: self.out.append((cur.get("t", 0), cur.get("s", 0), cur.get("y", 128)))
            cur = self.cur = {"t": float(m.group(1))}
        m = _RX_S.search(line)
        if m: cur["s"] = float(m.group(1))
        m = _RX_Y.search(line)
        if m: cur["y"] = float(m.group(1))

    def done(self):
        cur = self.cur
        if cur: self.out.append((cur.get("t", 0), cur.get("s", 0), cur.get("y", 128)))
        self.cur = {}
        return self.out


def _parse_scores(o):
    ps = _Scores()
    for line in o.splitlines():
        ps.feed(line)
    return ps.done()


def _ffscan(cmd):
    """run one scan ffmpeg, parsing its output WHILE it streams -> (scores, hist, returncode, decode errors seen, no video).
    The old way held all of ffmpeg's metadata output (~2 KB per frame) plus a decoded copy and a line list: ~0.7 GB for one
    25-min 60 fps film, times the parallel scans. Now only the parsed rows are kept (~150 bytes per frame); same result."""
    import numpy as np
    fs = _DW * _DH
    hist = []
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def frames():                                      # stdout: the 4 fps 64x36 grey frames -> 32-bin histograms
        buf = b""
        while True:
            b = p.stdout.read(fs * 32)
            if not b:
                break
            buf += b
            n = len(buf) // fs
            if n:
                fr = np.frombuffer(buf[:n * fs], dtype=np.uint8).reshape(n, fs)
                hist.extend(np.histogram(f, bins=32, range=(0, 256))[0].tolist() for f in fr)
                buf = buf[n * fs:]

    th = threading.Thread(target=frames, daemon=True)
    th.start()
    ps, bad, novid = _Scores(), False, False
    try:
        for raw in p.stderr:                           # binary lines (split at \n), then exactly like str.splitlines()
            for line in raw.decode("utf-8", "replace").splitlines():
                ps.feed(line)
                if "lavfi." in line or "pts_time" in line:
                    continue
                low = line.lower()
                bad = bad or any(w in low for w in _DECERR)
                novid = novid or any(w in low for w in _NOVIDEO)
    finally:
        rc = p.wait()
        th.join()
    return ps.done(), hist, rc, bad, novid


def _nvdec_pays(path):
    """NVDEC only for H.264 / HEVC: for AV1 / VP9 ffmpeg switches to a slower decoder when -hwaccel cuda is asked (an AV1
    window took 5-8x longer than on the CPU)"""
    try:
        import av
        with av.open(path) as c:
            return c.streams.video[0].codec_context.name in ("h264", "hevc")
    except Exception:
        return False


def _decode(path, t0, dur):
    """ONE ffmpeg read -> (scores list, per-frame 32-bin luma histogram counts at 4 fps 64x36 for drift_times, complete?).
    complete=False: ffmpeg failed or was stopped - the caller uses the result but does not cache it."""
    win = ["-ss", f"{t0:.3f}"] + (["-t", f"{dur:.3f}"] if dur else [])
    fc = (f"[0:v]split=2[a][b];[a]scale=320:-2,select='gte(scene,0)',signalstats,metadata=print[ao];"
          f"[b]fps={_DFPS},scale={_DW}:{_DH},format=gray[bo]")
    cmd = lambda hw: ["ffmpeg", "-hide_banner", "-nostats", "-v", "info", *hw, *win, "-i", path, "-an", "-filter_complex", fc,
                      "-map", "[ao]", "-f", "null", "-", "-map", "[bo]", "-f", "rawvideo", "pipe:1"]
    # NVDEC (bit-identical frames, less CPU) only where it was measured to win: several scans at once (prefetch) of H.264 /
    # HEVC files. A lone scan - a whole film, a long window, fetch's clip checks - is faster on the CPU (CUDA start-up).
    hw = ENC.hwdec() if (getattr(_TL, "par", False) and _nvdec_pays(path)) else []
    if hw:
        # -max_error_rate 0: a GPU that fails part-way (driver reset, VRAM full) makes ffmpeg exit non-zero instead of 0 with
        # the scores cut short at the failure; any doubt -> the same scan on the CPU
        sc, hist, rc, bad, novid = _ffscan(cmd(hw + ["-max_error_rate", "0"]))
        if rc == 0 and not bad and hist:
            return sc, hist, True
        sc, hist, rc, bad, novid = _ffscan(cmd([]))
        if rc == 0 and hist:
            ENC.hwdec_failed()                         # the CPU managed: is the GPU decoder gone? (re-tested once)
    else:
        sc, hist, rc, bad, novid = _ffscan(cmd([]))
    if rc != 0 and not sc and not hist:                # e.g. no video stream: same empty answer as the old two-pass code
        return [], [], novid
    return sc, hist, rc == 0


def _mem_get(k):
    """under _MLOCK: a cached result, moved to the 'recently used' end"""
    r = _MEM.pop(k, None)
    if r is not None:
        _MEM[k] = r
    return r


def _mem_put(k, res):
    """under _MLOCK: keep the result, dropping the oldest ones past ~150 MB / 600 entries (a whole-film scan of a 25-min 60 fps
    film is ~100k rows: a catalog of 86 films used to stay in memory for the whole process)"""
    if k in _MEM:
        _MEM.pop(k); _MSZ.pop(k, None)
    _MEM[k], _MSZ[k] = res, len(res[0]) + 8 * len(res[1])
    total = sum(_MSZ.values())
    for old in list(_MEM):
        if old == k or (total <= _MEM_MAX and len(_MEM) <= 600):
            break
        _MEM.pop(old); total -= _MSZ.pop(old, 0)


def _put_json(f, obj):
    """write a cache file atomically (tmp + replace, retried: on Windows the replace fails while another process reads f);
    the tmp file never stays behind"""
    tmp = f"{f}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(tmp, "w") as fh:
            json.dump(obj, fh, separators=(",", ":"))
        for i in range(5):
            try:
                os.replace(tmp, f)
                return True
            except OSError:
                time.sleep(0.05 * (i + 1))
    except Exception:
        pass
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
    return False


def scan(path, t0=0.0, dur=None):
    """(scores, hist) for a file window, decoded once and cached (memory + disk). Thread-safe: two threads asking for the
    same window share one decode."""
    try:
        k = _key(path, t0, dur)
    except OSError:
        return [], []
    with _MLOCK:
        r = _mem_get(k)
        if r is not None:
            return r
        ev = _INFL.get(k)
        mine = ev is None
        if mine:
            ev = _INFL[k] = threading.Event()
    if not mine:
        ev.wait()
        r = getattr(ev, "res", None)                   # the other thread's answer (also when it was not cacheable)
        return r if r is not None else scan(path, t0, dur)
    res = None
    try:
        ok = False
        f = os.path.join(_CDIR, k + ".json")
        nocache = os.environ.get("RONA_NO_CUT_CACHE")
        if not nocache and os.path.exists(f):
            try:
                with open(f) as fh:
                    d = json.load(fh)
                res, ok = ([tuple(x) for x in d["sc"]], d["h"]), True
                try:
                    os.utime(f)                        # "used": the prune drops entries nobody read for 21 days
                except OSError:
                    pass
            except Exception:
                res = None
        if res is None:
            sc, h, ok = _decode(path, t0, dur)
            res = (sc, h)
            if ok and not nocache and _put_json(f, {"sc": sc, "h": h}):
                _prune()
        if ok:
            with _MLOCK:
                _mem_put(k, res)
        return res
    finally:
        ev.res = res
        with _MLOCK:
            _INFL.pop(k, None)
        ev.set()


_PRUNED = []


def _prune(days=21):
    """once per process: drop disk-cache entries not used for `days` days and tmp files older than 1 h (each file on its own:
    one file held open by another process no longer stops the whole prune)"""
    if _PRUNED:
        return
    _PRUNED.append(1)
    now = time.time()
    try:
        names = os.listdir(_CDIR)
    except OSError:
        return
    for n in names:
        fp = os.path.join(_CDIR, n)
        try:
            age = now - os.path.getmtime(fp)
            if age > days * 86400 or (n.endswith(".tmp") and age > 3600):
                os.remove(fp)
        except OSError:
            pass


def _ram_gb():
    """(total, available) physical memory in GB; available None where it can't be read cheaply (macOS)"""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS(); m.dwLength = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullTotalPhys / 2 ** 30, m.ullAvailPhys / 2 ** 30
        if os.path.exists("/proc/meminfo"):
            v = {l.split(":")[0]: int(l.split()[1]) / 2 ** 20 for l in open("/proc/meminfo") if l.split()[1:2]}
            return v.get("MemTotal"), v.get("MemAvailable")
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, None
    except Exception:
        return None, None


def _auto_jobs(items):
    """parallel scans the PC can take: 1 per 3 CPU threads (max 4), and by RAM - each scan is one ffmpeg decoder (~0.15-0.45
    GB for 1080p, more for 4K); whole films one at a time on 8 GB PCs"""
    j = max(1, min(4, (os.cpu_count() or 4) // 3))
    whole = any(not it[2] or it[2] > 600 for it in items)
    tot, av = _ram_gb()
    if tot and tot <= 8.5:
        j = min(j, 1 if whole else 2)
    if av is not None:
        j = min(j, max(1, int((av - 1.0) / (1.0 if whole else 0.5))))
    return j


def prefetch(items, jobs=None):
    """scan many (path, t0, dur) windows in parallel (each decode is one ffmpeg; RONA_CC_JOBS, else sized by CPU threads + RAM)."""
    from concurrent.futures import ThreadPoolExecutor
    items = [it for it in dict.fromkeys(items) if it[0] and os.path.exists(it[0])]
    jobs = int(jobs or os.environ.get("RONA_CC_JOBS") or _auto_jobs(items))
    if jobs <= 1 or len(items) <= 1:
        for it in items:
            scan(*it)
        return
    def one(it):
        _TL.par = True
        return scan(*it)
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(one, items))


def scores(path, t0=0.0, dur=None):
    """[(t, scene, yavg)] for every frame (t relative to t0)."""
    return list(scan(path, t0, dur)[0])


def _scores_uncached(path, t0=0.0, dur=None):
    """the old scene-only pass (kept for A/B checks)"""
    args = ["ffmpeg", "-v", "info", "-ss", f"{t0:.3f}"] + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", path, "-an", "-vf",
            "scale=320:-2,select='gte(scene,0)',signalstats,metadata=print", "-f", "null", "-"]
    return _parse_scores(subprocess.run(args, capture_output=True, text=True, errors="replace").stderr)


def bad_times(sc):
    """Times that must not be visible: hard cuts, dissolve runs, black frames."""
    bad, run = [], 0
    for i, (t, s, y) in enumerate(sc):
        if i == 0:
            continue
        run = run + 1 if s > SOFT else 0
        if s > HARD or run >= DISSOLVE_N or y < 18:
            bad.append(t)
    return bad


def drift_times(path, t0=0.0, dur=None, fps=4, gap=1.0, thr=0.6):
    """Slow cross-dissolves never spike the per-frame scene score. Compare luma histograms of frames `gap` s apart:
    a jump > thr means the picture became a different shot inside that second. Returns the middle times (relative to t0)."""
    import numpy as np
    if fps == _DFPS:                                   # shares the cached single decode with scores()
        hc = scan(path, t0, dur)[1]
        n = len(hc)
        if n < 2:
            return []
        h = np.asarray(hc, dtype=np.float64) / (64 * 36)
    else:
        args = ["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}"] + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", path, "-an", "-vf",
                f"fps={fps},scale=64:36,format=gray", "-f", "rawvideo", "-"]
        raw = subprocess.run(args, capture_output=True).stdout
        n = len(raw) // (64 * 36)
        if n < 2:
            return []
        fr = np.frombuffer(raw[:n * 64 * 36], dtype=np.uint8).reshape(n, 64 * 36)
        h = np.stack([np.histogram(f, bins=32, range=(0, 256))[0] / (64 * 36) for f in fr])
    k = max(1, int(round(gap * fps)))
    out = []
    for i in range(n - k):
        if np.abs(h[i + k] - h[i]).sum() > thr:
            out.append(round((i + k / 2) / fps, 2))
    return out


def clean_window(bad, start, need, lo, hi):
    """Nearest start >= lo with [start, start+need] free of bad times, searching outward from `start`."""
    step = 0.1
    for k in range(int(SEARCH / step) + 1):
        for cand in ((start + k * step), (start - k * step)):
            if cand < lo or cand + need > hi:
                continue
            if not any(cand - 0.05 <= b <= cand + need + 0.05 for b in bad):
                return round(cand, 2)
    return None


def _edges_bad(bad, a, play):
    """a cut / dissolve / black flash within 0.35 s of the seen start a or end a+play, or in the first / last 1.2 s of view"""
    return any(a - 0.35 <= b <= a + 1.2 or a + play - 1.2 <= b <= a + play + 0.35 for b in bad)


def black_times(sc):
    """the black frames (luma < 18) of a scan, the first one too"""
    return [t for t, s, y in sc if y < 18]


def montage_times(sc, drift):
    """a trailer window's cut times - ONE rule for fetch.edge_offset and _montage_edges (they must agree): hard cuts / dissolves /
    black frames + the slow dissolves only drift_times sees; a drift time within 0.8 s of a hard cut is that same cut (drift_times
    marks a cut over +-0.5 s, +-0.25 s more from its 4 fps sampling of a window), counted once at the cut"""
    cuts = bad_times(sc)
    return sorted(cuts + [d for d in drift if not any(abs(d - c) <= 0.8 for c in cuts)])


def montage_dirty(cuts, black, a, play):
    """a trailer window seen from a to a+play: a cut near its edges (_edges_bad), or a black frame ANYWHERE in view - its own
    cuts in between are its editing, a black flash is not (the render doctor flags it)"""
    return _edges_bad(cuts, a, play) or any(a - 0.05 <= b <= a + play + 0.05 for b in black)


def _montage_edges(clip, play, sc, drift, apply):
    """a trailer window (sources.json "montage"): None = its seen edges are clean (montage_dirty); else moved inside the clip to
    the nearest start whose window is clean (the offset, re-cut when apply) - False when the clip has none (reported dirty)"""
    if not montage_dirty([t + 0.3 for t in montage_times(sc, drift)], [t + 0.3 for t in black_times(sc)], 0.3, play):
        return None
    fsc = scores(clip)
    full, blk = montage_times(fsc, drift_times(clip)), black_times(fsc)
    dlen = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                                capture_output=True, text=True, errors="replace").stdout or 0)
    k = 0.1
    while k + 0.3 + play + 0.05 <= dlen:
        if not montage_dirty(full, blk, k + 0.3, play):
            if apply:
                tmp = clip + ".tmp.mp4"
                ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{k:.2f}", "-i", clip, "-t", f"{play + 0.6:.2f}", "-an", *ENC.v(), tmp],
                        check=True)
                os.replace(tmp, clip)
            return round(k, 2)
        k += 0.1
    return False


CUT_TAIL = 1.05     # a re-cut clip = the seen part (shot + 0.45 s) + this: rushes place's own length (shot + 1.5 s). 0.05 s shorter, a
#                     re-place of unchanged picks found it "too short" and cut the shot again ("same moment, longer clip", re-review)
HAND_NEAR = 8.0     # a hand pick's re-cut stays this close to its picked moment, as rushes place does (rushes._take_bounds)


def _pair(v):
    return (isinstance(v, (list, tuple)) and len(v) == 2
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v))


def _hand_bounds(slug, e, src, play, lo, hi):
    """where the re-cut of a HAND pick (a "pick" stored, or a hand-cut / hand-picked entry) may lie -> (lo = the earliest clip
    start, hi = the latest end of what is seen, the take's own cuts as extra bad times): its reviewed window as it is (rushes
    place's window rule); else its camera take - sources.json "take" (rushes place writes it since 2026-11-08), for a pick placed
    before that the take place reads (the film's cut list / the catalog: studio.rushes._take, saved into the entry) - inside it and
    at most 8 s from the PICKED moment (pick "from", never the clip's own, maybe drifted, from), the way rushes._take_bounds keeps
    a pick near its moment (a press conference is one long take). So both tools accept the same positions: a re-cut that rushes
    place would cut back never flips between them, and an older pick never lands in another camera take (a podium, a dashcam).
    Any other entry: lo / hi as given"""
    pk = e.get("pick") if isinstance(e.get("pick"), dict) else {}
    if not (pk or e.get("query") in ("hand-cut", "hand-picked")):
        return lo, hi, []
    try:
        pf = float(pk.get("from", e.get("from", 0)))
    except (TypeError, ValueError):
        pf = float(e.get("from") or 0)
    if _pair(pk.get("window")):                            # the window the member reviewed: rushes' window rule (no +-8 s)
        return max(lo, float(pk["window"][0])), min(hi, float(pk["window"][1])), []
    tk = list(e["take"]) if _pair(e.get("take")) else None
    if tk is None:
        ps = e.get("pool_src")
        name = ps if isinstance(ps, str) and ps and not re.search(r"[\\/.]", ps) else os.path.splitext(os.path.basename(src))[0]
        try:
            from studio import rushes as RU
            got = RU._take(slug, name, pf + 0.3, scan=False)   # (the take its first SEEN frame is in, as place looks it up)
        except Exception:                                  # noqa: BLE001 - no take known: the +-8 s rule alone
            got = None
        if got:
            tk = e["take"] = [got[0], got[1]]
    lo, hi = max(lo, pf - HAND_NEAR), min(hi, pf + play + HAND_NEAR)
    if tk is None:
        return lo, hi, []
    return max(lo, float(tk[0]) - 0.3), min(hi, float(tk[1])), [float(tk[0]), float(tk[1])]


def run(slug, apply=False):
    R = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(R, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(R, "sources.json"), encoding="utf-8"))
    total = json.load(open(os.path.join(R, "words.json"), encoding="utf-8"))["duration"] + 0.4
    S = plan["shots"]
    pool = os.path.join(R, "pool")
    by_id = {}
    for f in (os.listdir(pool) if os.path.isdir(pool) else []):
        if f.endswith(".mp4"):
            by_id.setdefault(f[:-4], os.path.join(pool, f))
    vid_to_file = {}                     # youtube id -> pool file (from the cut scripts' SRC tables)
    for e in reg.values():
        if e.get("query") == "hand-cut" and e.get("id"):
            for name, path in by_id.items():
                vid_to_file.setdefault(e["id"], None)
    cache, fixed, unfixed = {}, [], []

    def _src_of(e):
        src = e.get("pool_src")
        if src and not os.path.exists(src):
            src = by_id.get(src)
        if not src:
            for name, path in by_id.items():
                if e.get("title") and name in json.dumps(e):
                    src = path
        return src if src and os.path.exists(src) else None

    # scan every clip window (and then the films of the dirty ones) in parallel first; the loop below then reads the cache
    todo = []
    for i, s in enumerate(S):
        e = reg.get(str(s["id"]), {})
        if e.get("kind") != "video" or s.get("template") or s.get("kind") == "card" or not e.get("file") or e.get("query") == "hand-cut-2":
            continue                                          # (a plan card plays no clip: the one it replaced is never re-cut)
        play = (S[i + 1]["start"] if i + 1 < len(S) else total) - s["start"] + 0.45
        todo.append((os.path.join(R, e["file"]), 0.3, play, e))
    try:
        prefetch([(c, a, b) for c, a, b, _ in todo])
        prefetch([(_src_of(e), 0.0, None) for c, a, b, e in todo
                  if (bad_times(scores(c, a, b)) or drift_times(c, a, b)) and _src_of(e)])
    except Exception as ex:                                   # the serial loop still does everything by itself
        print("[clean_cuts] parallel scan skipped:", str(ex)[:100])
    for i, s in enumerate(S):
        e = reg.get(str(s["id"]), {})
        if (e.get("kind") != "video" or s.get("template") or s.get("kind") == "card" or not e.get("file")
                or e.get("query") == "hand-cut-2"):   # 2-take clips cut on purpose
            continue
        play = (S[i + 1]["start"] if i + 1 < len(S) else total) - s["start"] + 0.45
        clip = os.path.join(R, e["file"])
        sc = scores(clip, 0.3, play)                # the renderer starts every clip 0.3 s in (data-media-start)
        drift = drift_times(clip, 0.3, play)
        if e.get("montage"):                        # a trailer window (commentary: fetch.edge_offset): its own cuts inside are its
            fx = _montage_edges(clip, play, sc, drift, apply)   # editing - but its SEEN edges are checked again here, on the
            if fx is None:                                       # shot's length now (a retimed / split shot moves its end)
                continue
            if fx is not False:
                if apply and _pair([e.get("from"), e.get("to")]):   # (2026-11-16 review, bug mwjmxkk5) its entry follows the clip:
                    e["from"] = round(e["from"] + fx, 2)             # it now starts fx s later in its source - gta6 place --recut
                    e["to"] = round(min(e["to"], e["from"] + play + 0.6), 2)   # cuts it again THERE (from "from": the cut came back)
                fixed.append((s["id"], "trailer window moved to clean edges", fx)); continue
            unfixed.append((s["id"], round(s["start"], 1), 0.0, round(play, 1), e.get("title", "")[:40])); continue
        if not bad_times(sc) and not drift:
            continue
        src = e.get("pool_src")
        if src and not os.path.exists(src):
            src = by_id.get(src)                    # pool_src may be the bare film name
        if not src:
            for name, path in by_id.items():
                if e.get("title") and name in json.dumps(e):
                    src = path
        if src and os.path.exists(src):
            if src not in cache:
                cache[src] = sorted(bad_times(scores(src)) + drift_times(src))
            dlen = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True, errors="replace").stdout or 0)
            lo, hi = 0.0, dlen
            alw = os.path.join(R, "allowed.json")                # hand-reviewed windows: never re-pick footage outside them
            if os.path.exists(alw):
                wins = json.load(open(alw)).get(os.path.splitext(os.path.basename(src))[0])
                if wins:
                    a0 = float(e.get("from", 0))
                    lo, hi = next(((w[0], w[1]) for w in wins if w[0] - 0.5 <= a0 <= w[1]), (a0, a0 + play + 1.0))
            lo, hi, edges = _hand_bounds(slug, e, src, play, lo, hi)   # a hand pick: its reviewed window, else its camera take
            # the clip-level check saw problems the coarser film scan can miss (a dissolve): put them on the film's timeline too,
            # or clean_window picks the same dirty start again (it re-cut a shot in place and still said "fixed")
            a0 = float(e.get("from", 0))
            known = sorted(set(cache[src]) | {round(a0 + t, 2) for t in bad_times(sc) + drift} | set(edges))
            st, ok = None, False
            for _try in range(3):
                st = clean_window(known, a0 + 0.3, play + 0.1, lo + 0.3, hi) if dlen else None
                if st is None:
                    break
                if not apply:
                    ok = True; break
                from studio import rushes as RU                  # vertical sources keep the blurred full-height layout (no hard crop)
                crop_, lay_, derived = RU.entry_fit(e)           # (2026-11-16, bug mwjmxkk5) its own framing - an official GTA 6 shot
                vf = RU.entry_vf(dict(e, crop=crop_, layout=lay_), src)   # placed before the fix: its video's (the plain fill here
                ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(st - 0.3, 0):.2f}", "-i", src, "-t", f"{play + CUT_TAIL:.2f}",
                                "-an", "-vf", vf, *ENC.v(), clip], check=True)
                if derived:                                      # brought the trailer's black bars back) - kept on the entry
                    e["crop"] = crop_
                    if lay_:
                        e["layout"] = lay_
                e["from"] = max(st - 0.3, 0)
                e["to"] = round(e["from"] + play + CUT_TAIL, 2)  # the clip just cut, as long as rushes place cuts one (its "keep")
                sc2 = scores(clip, 0.3, play); dr2 = drift_times(clip, 0.3, play)      # verify the new cut before calling it fixed
                if not bad_times(sc2) and not dr2:
                    ok = True; break
                known = sorted(set(known) | {round(e["from"] + t, 2) for t in bad_times(sc2) + dr2})
            if ok:
                fixed.append((s["id"], "re-cut from source", round(st, 1))); continue
        bad = sorted(bad_times(sc) + drift)
        segs, prev = [], 0.0
        for b in bad + [sc[-1][0] if sc else 0]:
            segs.append((prev, b)); prev = b + 0.05
        best = max(segs, key=lambda x: x[1] - x[0]) if segs else (0, 0)
        if best[1] - best[0] >= play + 0.05:
            if apply:
                tmp = clip + ".tmp.mp4"
                ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(best[0] + 0.3 - 0.3, 0):.2f}", "-i", clip, "-t", f"{play + 0.6:.2f}", "-an",
                                *ENC.v(), tmp], check=True)
                os.replace(tmp, clip)
            fixed.append((s["id"], "trimmed inside clip", round(best[0], 1)))
        else:
            unfixed.append((s["id"], round(s["start"], 1), round(best[1] - best[0], 1), round(play, 1), e.get("title", "")[:40]))
    if apply:
        json.dump(reg, open(os.path.join(R, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[clean_cuts] fixed {len(fixed)}, still dirty {len(unfixed)}")
    for u in unfixed:
        _say("   dirty:", u)
    return fixed, unfixed


def _say(*a):
    """print that never crashes on a console that cannot show a character (an emoji in a clip's title on a cp1252 Windows console:
    UnicodeEncodeError - bug mwcu345z): those characters print as '?'"""
    s = " ".join(map(str, a))                               # built first: a failed encode leaves nothing half-printed
    try:
        print(s)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(s.encode(enc, "replace").decode(enc, "replace"))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    run(sys.argv[1], "--apply" in sys.argv)
