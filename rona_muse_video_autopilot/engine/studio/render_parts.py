# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Build + render + join a project in ONE command, rendering several parts at the same time.

  python -m studio.render_parts <slug> [--parts N] [--jobs J] [--only 3,7] [--detach]
  (--detach: a long render as its own process - output in projects/<slug>/render_parts.log, watched with app.status check)

- splits the project into parts (studio.slice, about 1 minute each), builds each part (hf_build), renders J parts at once with
  HyperFrames, joins them into projects/<slug>/out/<slug>.mp4 and runs the final QC (codec, black flashes, frozen frames).
  A built part whose page holds more than 30-40 video clips (part_videos: a style that adds its own clips to every shot) is cut
  again at its shots' starts and built again (build_parts) - HyperFrames lost such parts ("captured 0 of expected N frames").
  render.log names every part page's video clips / timed elements, and a failed part's.
- J defaults to what the computer can take (one part per 6 CPU threads and 8 GB RAM, max 3); NVIDIA cards also encode on the GPU.
  Measured on a 12-thread / 24 GB PC: one part 5.3 min -> 4.0 min with GPU encode; 3 parts at once 1.4x faster than one by one.
- a PC with under 12 GB of RAM (2026-11-18, bug mwlc0gxd: a 25-min GTA video never finished on a 7.5 GB PC): parts of at most
  low_ram_videos() video clips (8 on 8 CPU threads), 1 Chrome worker (one plain [render] line says so); a part that still dies of
  memory (its HyperFrames log, or the PC's free memory while it rendered) is cut in two and rendered again by itself (split_part) -
  never "failed twice".
- --only re-renders just those parts (after fixing a few shots; they are rebuilt from the project's current shots) and re-joins:
  everything else is reused.
- the join (join_parts, also the page pipeline's and the render doctor's): the picture copied, the sound sample-accurate (each part's
  sound cut / padded to its picture's length, encoded once - a plain stream copy drifted 20-40 ms per join), the bt709 colour tags
  an NVENC part lacks written into the copy (colour_args, 2026-11-23: a libx264 render's exact tags; libx264 parts stay byte-exact).
  python -m studio.render_parts --join <concat list> <out.mp4> joins rendered parts by themselves.
Progress: projects/<slug>/render.log + studio.progress (build / render % across all parts, updated every 20 s, time left).
Temp files (2026-11-04): each part render gets its own temp folder (HyperFrames' work folder, the clips' extracted frames, Chrome's
profile) that goes when the render ends, and no shared frame cache; leftovers of killed renders are cleared before the next render
(sweep_tmp). The assembly line renders a part at a lower CPU priority while its fetch runs (low=, studio.procprio).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = os.name == "nt"


def _ram_gb():
    try:
        if WIN:
            o = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"],
                               capture_output=True, text=True, errors="replace").stdout.strip()
            return int(o) / 1e9
        if sys.platform == "darwin":
            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, errors="replace").stdout) / 1e9
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except Exception:
        return 8.0


_RAM = {}


def _ram():
    """_ram_gb() read once (_workers asks for every part, and each read starts PowerShell)"""
    if "gb" not in _RAM:
        _RAM["gb"] = _ram_gb()
    return _RAM["gb"]


# ------------------------------------------------------------------ a PC with little RAM (2026-11-18, bug mwlc0gxd)
# A member's 25-min GTA video (gta_dinamico) never finished rendering on a PC with 7.5 GB of RAM: its parts held up to 30 video
# clips (part_videos), HyperFrames extracts the frames of EVERY clip of a part at once (extractAllVideoFrames: one ffmpeg each, all
# started together, no limit) and render_parts gave it 2 Chrome workers (HyperFrames' own low-memory profile, on by itself under
# 8 GB, keeps 1 - a given --workers wins). Measured on 60 s parts of 1080p GTA clips, the render's whole process tree every 0.5 s
# (8 CPU threads, HyperFrames' low-memory profile; private bytes): 30 clips + 2 workers = 4.5 GB while the clips are extracted, 4.7
# GB while it captures; 20 clips 4.3-4.4 GB, 10 clips 3.5 GB in the extraction. One clip's ffmpeg = 0.08 GB + 0.033 GB a CPU thread
# whatever its length (its decoder threads: 4 threads 0.21 GB, 8: 0.34, 12: 0.47); a 2nd Chrome worker = +0.6-1.1 GB of Chrome and
# no faster (30 clips: 8.2 against 5.2 min - the profile streams its encode with 1 worker only). So under LOW_RAM_GB a part holds as
# many clips as EXTRACT_GB pays for at this PC's threads (low_ram_videos: 12 on 4 threads, 8 on 8, 6 on 12) and renders with
# LOW_RAM_WORKERS Chrome worker - measured: the same 30 clips as 4 parts of 8 / 8 / 8 / 6 clips, part 1 peaks at 2.9 GB (2.45 GB
# extracting) against 4.7-4.9 GB, the rest of 7.5 GB left to Windows, the studio and the browser. 12 GB and more keep their numbers.
LOW_RAM_GB, LOW_RAM_WORKERS = 12, 1
CLIP_GB, EXTRACT_GB, PART_VIDEOS_MIN = (0.08, 0.033), 3.0, 4


def low_ram_videos():
    """the most video clips a part's page may hold on a PC with little RAM: what EXTRACT_GB pays for at this PC's CPU threads (ffmpeg
    gives each clip's decoder a thread a CPU thread, at most 16) - 4 to 12"""
    per = CLIP_GB[0] + CLIP_GB[1] * min(os.cpu_count() or 4, 15)
    return max(PART_VIDEOS_MIN, min(12, int(EXTRACT_GB / per)))


def memory_line():
    """the plain [render] line of a PC with little RAM: what its render does about it - "" from 12 GB (nothing changes there)"""
    if _ram() >= LOW_RAM_GB:
        return ""
    w = _workers(1)
    return (f"[render] this PC has {_ram() * 1e9 / 2 ** 30:.1f} GB of memory: smaller render parts - at most {part_videos()} video "
            f"clips a part (30 from 12 GB), {w} Chrome worker{'s' if w > 1 else ''}, one part at a time - so a long video renders "
            "without running out of memory")


def mem_avail():
    """memory free right now -> (GB a new program can get without paging, GB of commit left before Windows grows its page file
    - None on macOS / Linux); (None, None) when it cannot be read. The assembly line starts a 2nd render beside its fetch only with
    enough of both (test 12's first try: browsers + the line used 57.7 of 61.6 GB and Windows grew the page file by 19 GB on C:)"""
    try:
        if WIN:
            import ctypes

            class _MS(ctypes.Structure):                 # MEMORYSTATUSEX
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
                                                      "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]
            m = _MS()
            m.dwLength = ctypes.sizeof(_MS)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return None, None
            return m.ullAvailPhys / 2 ** 30, m.ullAvailPageFile / 2 ** 30
        if sys.platform == "darwin":
            out = subprocess.run(["vm_stat"], capture_output=True, text=True, errors="replace", timeout=10).stdout
            page = int(re.search(r"page size of (\d+)", out).group(1))
            n = sum(int(m.group(1)) for m in (re.search(rf"{k}:\s+(\d+)", out) for k in
                                               ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable")) if m)
            return n * page / 2 ** 30, None
        with open("/proc/meminfo", encoding="utf-8") as f:
            mi = {a: b.split()[0] for a, b in (ln.split(":", 1) for ln in f if ":" in ln)}
        return int(mi["MemAvailable"]) / 2 ** 20, None
    except Exception:
        return None, None


def auto_jobs():
    """HyperFrames already uses several Chrome workers per part, so only big PCs gain from a 2nd/3rd part at once (measured:
    3 parts at once on 12 threads = 1.4x faster). One part per 6 threads and 8 GB of RAM, max 3."""
    return max(1, min(3, (os.cpu_count() or 4) // 6, int(_ram_gb() // 8)))


def _gpu_flag():
    """HyperFrames' --gpu when this PC cuts clips on a graphics card (NVENC: the encode step 66 s -> 21 s per part, measured). For
    AMD / Intel too (member report 2026-11-11: a Radeon PC rendered on the processor): HyperFrames tests NVENC / Quick Sync / AMF
    itself and encodes on the processor when none works) - since 2026-11-12 an AMD / Intel card only after its soak test (overheat
    Ship A: enc.render_gpu - an opted-in AMD card next to an Intel chip without one: no --gpu, HyperFrames would pick the Intel chip)"""
    try:
        from studio import enc
        return ["--gpu"] if enc.render_gpu() else []
    except Exception:
        return []


# the words of a --gpu render that failed BECAUSE of the card's encoder: ffmpeg's own error lines name it (HyperFrames logs their
# tail), or HyperFrames says its encoder exited / stopped taking frames (a stuck card). Only then the render goes again without
# --gpu - a part that failed for another reason (the browser, RAM) goes straight to _run's retry (2026-11-11 review: up to 4 renders
# of one failing part on an AMD / Intel PC)
_GPU_FAIL = re.compile(r"h264_(?:nvenc|amf|qsv)|[Ss]treaming encoder exited|without consuming a frame|exceeding ffmpegEncodeTimeout")


def gpu_failed(log):
    """a HyperFrames render's log (stdout + stderr) says its card encoder failed"""
    return bool(_GPU_FAIL.search(log or ""))


# a part that died of MEMORY (2026-11-18, bug mwlc0gxd) is cut in two for its retry (split_part), never rendered the same again: its
# HyperFrames log says so (V8 / Chrome / ffmpeg out of memory, Windows' no-memory exit codes, a renderer that crashed, a clip whose
# frames were lost) or the PC's free memory fell under MEM_LOW_GB while it rendered (_FLOOR, read by _render every 2 s)
_MEM_FAIL = re.compile(r"out of (?:virtual )?memory|low on virtual memory|heap limit|allocation failed|cannot allocate memory|not enough "
                       r"memory|\bENOMEM\b|insufficient system resources|paging file is too small|commitment limit|page crashed|target "
                       r"closed|browser has disconnected|captured \d+ of expected \d+ frames|(?<!\d)(?:3221225495|3221225773|-1073741801|"
                       r"-1073741523)(?!\d)|0xC0000017|0xC000012D", re.I)
MEM_LOW_GB = 0.5                                         # GB of RAM / of commit left: under it Windows pages hard or refuses memory
_FLOOR = {}                                              # (slug, part) -> the least (free RAM, commit left) in GB seen while it rendered


def died_of_memory(slug, k):
    """part k's failed render died of memory: its HyperFrames log (render.log) says so, or the PC's free memory / commit fell under
    MEM_LOW_GB while it rendered"""
    try:
        with open(os.path.join(ROOT, "projects", f"{slug}_p{k}", "hf", "render.log"), encoding="utf-8", errors="replace") as f:
            log = f.read()[-40000:]
    except OSError:
        log = ""
    return bool(_MEM_FAIL.search(log)) or any(x is not None and x < MEM_LOW_GB for x in _FLOOR.get((slug, k)) or ())


def card_off(log):
    """a --gpu render failed: True when its log says the card's encoder failed (gpu_failed) - and then that card is SWITCHED OFF
    through studio.enc (render_failed: here and in the shared cache, like a failed cut), so the next parts / renders / cuts no
    longer give it the same work. Overheat Ship A, 2026-11-12: only that part went again without --gpu, the card stayed on. Every
    HyperFrames render that gets --gpu calls it on a failure: render_parts, shorts, stickman, textfx"""
    if not gpu_failed(log):
        return False
    try:
        from studio import enc
        enc.render_failed(log)
    except Exception:                                        # noqa: BLE001 - the render goes on without --gpu anyway
        pass
    return True


def _log(slug, msg):
    line = f"{time.strftime('%H:%M')} {msg}"
    print(line, flush=True)
    with open(os.path.join(ROOT, "projects", slug, "render.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


DOCTOR_WORKERS = []          # the render doctor's own count for its re-render (studio.renderdoctor): it beats a member's .env line


def _workers(jobs):
    """Chrome capture workers per part. HyperFrames' "auto" dropped to 1 worker when 3 parts ran at once (measured), so set it:
    about 2/3 of the CPU threads shared by the parts at the same time, 2-8 each (8 workers + GPU: one part 5.3 -> 4.0 min).
    2026-11-04, a 78 s part of test 12 alone on the same 12-thread PC: 4 workers 5.3 min, 6: 5.4, 8: 6.2 - more is not faster now.
    Never more than HyperFrames' own memory rule (half the RAM, 1.5 GB a worker: 5 on a 16 GB PC) - 2026-11-09, a member's parts
    that failed at the forced count passed on the retry, where HyperFrames picks its own."""
    if DOCTOR_WORKERS:                                  # the render doctor: fewer workers after frames were lost (memory)
        return max(1, int(DOCTOR_WORKERS[-1])) if _ram() >= LOW_RAM_GB else LOW_RAM_WORKERS
    try:                                                # a member's RONA_RENDER_WORKERS: .env first, then the environment, read
        from studio import netproxy                     # at every part (overheat Ship A, 2026-11-12: environment-only, so a
        v = netproxy._get("RONA_RENDER_WORKERS")         # .env line never reached it and a studio restart kept the old value)
    except Exception:                                   # noqa: BLE001
        v = (os.environ.get("RONA_RENDER_WORKERS") or "").strip()
    if v:
        try:
            return max(1, int(v))
        except ValueError:                              # (a typo never stops a render: the automatic count)
            pass
    if _ram() < LOW_RAM_GB:                             # 2026-11-18 (bug mwlc0gxd): 1 under 12 GB, as HyperFrames' own low-memory
        return LOW_RAM_WORKERS                          # profile (the forced 2nd worker: more memory AND slower - see LOW_RAM_GB)
    mem = int(_ram() * 1e9 / 2 ** 20 * 0.5 // 1536) // max(jobs, 1)
    return max(2, min(8, (os.cpu_count() or 4) * 2 // 3 // max(jobs, 1), mem))


def _enc_args():
    """(Muse autopilot, 2026-12-14) RONA_RENDER_FPS (e.g. 24: a fifth fewer frames to capture on a slow CPU) and RONA_RENDER_CRF
    (e.g. 21: a smaller file, the same look on YouTube) -> HyperFrames' --fps / --crf; unset or not a number: nothing (as before)"""
    out = []
    for key, flag, lo, hi in (("RONA_RENDER_FPS", "--fps", 12, 60), ("RONA_RENDER_CRF", "--crf", 10, 35)):
        v = (os.environ.get(key) or "").strip()
        if v.isdigit() and lo <= int(v) <= hi:
            out += [flag, v]
    return out


def _part_pct(slug, k):
    """Last 'NN%' HyperFrames printed for a part (its render.log)."""
    try:
        t = open(os.path.join(ROOT, "projects", f"{slug}_p{k}", "hf", "render.log"), encoding="utf-8", errors="replace").read()[-4000:]
        m = re.findall(r"(\d{1,3})%", t)
        return int(m[-1]) if m else 0
    except Exception:
        return 0


def _watch(slug, todo, done, stop):
    from studio import progress
    while not stop.wait(20):
        pc = [100 if k in done else _part_pct(slug, k) for k in todo]
        progress.set(slug, "render", sum(pc) / len(pc) * 0.97, f"{len(done)}/{len(todo)} parts done, " +
                     ", ".join(f"p{k} {p}%" for k, p in zip(todo, pc) if k not in done and p))


# ------------------------------------------------------------------ a part render's temp files (2026-11-04)
# HyperFrames extracts every clip's frames to the temp folder: a work folder per render (hf-render-*, removed when the render ends -
# not when it is killed or a file is still locked then) and a shared frame cache (hyperframes-extract-cache-*, up to 2 GB, kept).
# Test 11 (16 parts, 20 min) filled the disk at +82 min (part 5's render failed) and the cache was cleared by hand 4 times. Now each
# part render gets its OWN temp folder (TEMP / TMP / TMPDIR -> Node's os.tmpdir(): the work folder, Chrome's profile, the frames) and
# no shared cache (HYPERFRAMES_EXTRACT_CACHE_DIR=off: the frames go into the work folder) - the folder goes when the render ends,
# whatever happened, and a render never touches another render's files.
TMP_PREFIX = "rona_render_"
_LIVE, _LIVE_LOCK = set(), threading.Lock()              # this program's render temp folders in use


def _render_tmp(k):
    d = tempfile.mkdtemp(prefix=f"{TMP_PREFIX}{os.getpid()}_p{k}_")
    with _LIVE_LOCK:
        _LIVE.add(d)
    return d


def _render_env(tmp):
    return dict(os.environ, TEMP=tmp, TMP=tmp, TMPDIR=tmp, HYPERFRAMES_EXTRACT_CACHE_DIR="off")


def _rm(d, tries=4):
    """remove a folder; a file a just-ended Chrome / ffmpeg still holds: tried again a few times -> gone?"""
    for i in range(tries):
        shutil.rmtree(d, ignore_errors=True)
        if not os.path.exists(d):
            return True
        time.sleep(1 + i)
    return False


def _mb(d):
    n = 0
    for r, _, fs in os.walk(d):
        for f in fs:
            try:
                n += os.path.getsize(os.path.join(r, f))
            except OSError:
                pass
    return n / 2 ** 20


def _hf_running():
    """True while a HyperFrames render runs on this PC (any project, any copy of the tool) - or when that cannot be told"""
    try:
        if WIN:
            o = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" "
                                "| ForEach-Object { $_.CommandLine }"], capture_output=True, text=True, errors="replace", timeout=60)
        else:
            o = subprocess.run(["ps", "-A", "-o", "args="], capture_output=True, text=True, errors="replace", timeout=30)
        if o.returncode != 0:
            return True
        return any("hyperframes" in ln.lower() and " render" in ln.lower() for ln in o.stdout.splitlines())
    except (OSError, subprocess.SubprocessError):
        return True


def sweep_tmp(shared=False, part=None):
    """free the disk of render temp files nobody uses any more -> (MB freed, what). Before every part render: this program's own
    part-render temp folders whose render has ended (a file was still locked then) and those of a program that is gone (a killed
    render, a crash), + `part`'s own leftover HyperFrames work folders (macOS / Linux put them next to its out file).
    shared=True (the start of a whole render / the assembly line), only while NO HyperFrames render runs on this PC: HyperFrames'
    own leftovers in the temp folder - hf-render-* work folders of killed renders and the shared frame cache"""
    from studio.joblock import _alive
    base, mb, what = tempfile.gettempdir(), 0.0, []
    for d in glob.glob(os.path.join(base, TMP_PREFIX + "*")):
        with _LIVE_LOCK:
            if d in _LIVE:
                continue
        m = re.match(re.escape(TMP_PREFIX) + r"(\d+)_", os.path.basename(d))
        if not m or (int(m.group(1)) != os.getpid() and _alive(int(m.group(1)))):
            continue                                     # (another program's render, still running)
        n = _mb(d)
        if _rm(d, 2):
            mb += n
            what.append(os.path.basename(d))
    if part:
        for d in glob.glob(os.path.join(part, "out", "work-*")):
            n = _mb(d)
            if _rm(d, 2):
                mb += n
                what.append(os.path.relpath(d, ROOT))
    if shared:
        old = glob.glob(os.path.join(base, "hf-render-*")) + glob.glob(os.path.join(base, "hyperframes-extract-cache-*"))
        if old and not _hf_running():
            for d in old:
                n = _mb(d)
                if _rm(d, 2):
                    mb += n
                    what.append(os.path.basename(d))
    return mb, what


def _render(slug, k, workers=None, low=None, say=None):
    """render part k -> (k, ok, seconds). low: a callable - True = render at a lower CPU priority (the assembly line, while its
    fetch runs: studio.procprio), asked again every 10 s; say(bool) is told when it switches"""
    from studio import procprio
    part = os.path.join(ROOT, "projects", f"{slug}_p{k}")
    hf, out = os.path.join(part, "hf"), os.path.join(part, "out")
    os.makedirs(out, exist_ok=True)
    npx = "npx.cmd" if WIN else "npx"
    t0 = time.time()
    from studio import ffmix as FM
    FM.hf_premix(hf, tag=f"[render] part {k}:", quiet=True)    # voice + sound effects -> one premixed track (studio/ffmix.py)
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    sweep_tmp(part=part)
    tmp = _render_tmp(k)
    floor, done = [None, None], threading.Event()       # 2026-11-18 (bug mwlc0gxd): the least free memory while it renders (_FLOOR)

    def _mem():
        while True:
            for i, x in enumerate(mem_avail()):
                if x is not None and (floor[i] is None or x < floor[i]):
                    floor[i] = x
            if done.wait(2):
                return
    threading.Thread(target=_mem, daemon=True, name=f"render-mem-p{k}").start()
    try:
        with open(os.path.join(hf, "render.log"), "w", encoding="utf-8") as lg:
            w = ["--workers", str(workers)] if workers else []
            kw = dict(low=low, say=say, cwd=hf, stdout=lg, stderr=subprocess.STDOUT, env=_render_env(tmp))
            gpu = _gpu_flag()
            enc = _enc_args()
            rc = procprio.run([npx, "--prefix", ROOT, "hyperframes", "render", "-o", "../out/part.mp4", "-q", "standard", "--sdr", *w,
                               *enc, *gpu], **kw)
            if rc != 0 and gpu:                             # GPU encoder busy / old driver / stuck: same render on the CPU -
                lg.flush()                                  # only when its log says so (gpu_failed) - and the card switched
                with open(lg.name, encoding="utf-8", errors="replace") as f:    # OFF (card_off: overheat Ship A, 2026-11-12)
                    cpu = card_off(f.read())
                if cpu:
                    rc = procprio.run([npx, "--prefix", ROOT, "hyperframes", "render", "-o", "../out/part.mp4", "-q", "standard", "--sdr",
                                       *enc], **kw)
    finally:
        done.set()
        _FLOOR[(slug, k)] = tuple(floor)
        with _LIVE_LOCK:
            _LIVE.discard(tmp)
        _rm(tmp)                                             # (a locked file: the next sweep_tmp takes it)
    ok = rc == 0 and os.path.exists(os.path.join(out, "part.mp4"))
    return k, ok, time.time() - t0


def qc(path, footage=None, shots=None):
    """footage = [(start, end, shot id)] of the video shots: a freeze >= 0.5 s inside one is a clip that ran out
    (members saw random frozen frames between b-rolls) - cards / templates / photos are allowed to hold.
    shots = renderdoctor.shot_windows() of the whole video: a >= 2.5 s freeze that lies on drawn shots only (a still and its calm
    still move, a card, a template - one, or a still held on over the next drawn ones: 2026-11-22, bug mwq3d8sq) is that design
    (renderdoctor.design_freeze) -> "held_at", never "frozen_at" (2026-11-14: a cloud render's still_hold / still_settle / slow
    still_creep shots read "issues found")."""
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,pix_fmt:format=duration", "-of", "json", path],
                       capture_output=True, text=True, errors="replace").stdout
    info = json.loads(o or "{}")
    v = next((s for s in info.get("streams", []) if s.get("pix_fmt")), {})
    vf = "blackdetect=d=0.05:pix_th=0.06,freezedetect@long=n=0.003:d=2.5"
    # ONE decode for every check (the footage freeze check decoded the whole video a 2nd time: ~5-10 min on a 20-min video)
    cmd = (["-filter_complex", f"[0:v]split=2[a][b];[a]{vf}[ao];[b]freezedetect@foot=n=0.002:d=0.5[bo]", "-map", "[ao]", "-f", "null", "-",
            "-map", "[bo]", "-f", "null", "-"] if footage else ["-vf", vf, "-f", "null", "-"])
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", *cmd], capture_output=True, text=True, errors="replace").stderr
    bl = [(float(x), float(d)) for x, d in re.findall(r"black_start:([\d.]+) black_end:[\d.]+ black_duration:([\d.]+)", e)]
    short = [x for x, d in bl if d < 0.3]
    black = [round(x, 1) for x, d in bl if d >= 0.3]           # a black SCREEN (was never reported: members saw seconds of black)
    e1 = "\n".join(l for l in e.splitlines() if "freezedetect@long" in l)
    e2 = "\n".join(l for l in e.splitlines() if "freezedetect@foot" in l)
    if "freeze_start" in e and "freezedetect@" not in e:          # an ffmpeg that does not print filter names: the old 2 passes
        e1 = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.003:d=2.5",
                             "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
        e2 = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "freezedetect=n=0.002:d=0.5", "-an", "-f", "null", "-"],
                            capture_output=True, text=True, errors="replace").stderr if footage else ""
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    st_ = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e1)]
    en_ = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", e1)]
    from studio.renderdoctor import design_freeze
    frozen, held = [], []
    for k, a in enumerate(st_):                                    # (a freeze still on at the end prints no freeze_end)
        b = en_[k] if k < len(en_) else dur
        (held if shots and design_freeze(shots, a, b) else frozen).append(round(a, 1))
    ff = []
    if footage:
        for x in re.findall(r"freeze_start: ([\d.]+)", e2):
            t = float(x)
            hit = next((sid for a, b, sid in footage if a - 0.05 <= t < b), None)
            if hit is not None:
                ff.append((round(t, 1), hit))
    return {"frozen_footage": ff,"duration": round(dur, 1), "codec": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
            "short_black_flashes": short, "black_at": black, "frozen_at": frozen, "held_at": held}


# ------------------------------------------------------------------ the join: the picture copied, the sound sample-accurate
# A stream-copy concat (-f concat -c copy) lays every part's AAC packets end to end WITH each part's encoder priming and end padding
# (the mp4 edit list that hides them is lost at the join): the sound slipped ~20-40 ms LATER at every join (measured on a 14-part
# render: +35 ms after the 1st join, +276 ms at the end; a 28-part video ~1 s). The picture joins were right. So the picture is still
# copied (fast, bit-exact), each part's sound is decoded (its edit list applied), cut / padded to exactly its picture's length (frames /
# fps, counted in samples on the whole video's clock, so no rounding adds up) and the whole track is encoded ONCE (the parts' codec,
# rate, channels and bitrate). A part without a sound track gets silence of its length; one part (picture copied) = a plain remux.
AENC = {"aac": "aac", "mp3": "libmp3lame", "opus": "libopus", "ac3": "ac3"}     # the parts' codec -> its ffmpeg encoder (else AAC)
# The bt709 colour tags (2026-11-23, the Cloud render test's finding 4). HyperFrames' libx264 renders carry bt709 primaries, transfer
# and matrix in the H.264 stream (its SPS) and in the mp4 (a 'colr' box); its NVENC renders (an NVIDIA PC's --gpu, every Cloud render
# box) and its Quick Sync ones only the matrix: primaries + transfer "unspecified" (FFmpeg takes those two from the captured frames,
# never from HyperFrames' -color_primaries / -color_trc), so players and YouTube guess. The studio's own copy step writes the missing
# tags WITHOUT a re-encode (colour_args): h264_metadata rewrites every SPS (a join's in-band ones too - the picture decodes bit for bit
# the same), the -color_* options the mp4's box = exactly a libx264 render's tags. A video that has them (libx264) gets nothing: its
# file stays byte for byte as before. Only a video whose matrix SAYS bt709 is completed: one with no matrix (its pixels may have been
# converted with BT.601) or another colour (the 3D engine's BT.601 segments, HDR) is never relabelled.
# Used by the join (local + Cloud render parts, the render doctor's re-join), shorts, stickman and textfx renders.
BT709 = ["-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
         "-color_primaries:v", "bt709", "-color_trc:v", "bt709", "-colorspace:v", "bt709"]
BT709_ENCODE = ["-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"]   # a re-encode: the frames carry them in
_UNSET = (None, "", "unknown", "unspecified", "reserved")


def colour_args(streams, encode=False):
    """ffprobe'd video streams (video_stream: codec_name, color_primaries, color_transfer, color_space) -> the args that complete the
    bt709 tags when every one is an H.264 video with the bt709 matrix and one misses its primaries / transfer (HyperFrames' NVENC /
    Quick Sync encodes): BT709 for a stream copy, BT709_ENCODE (encode=True) for a re-encode. [] when every one has them, or one is
    no H.264, has no matrix or says another colour"""
    keys = ("color_primaries", "color_transfer")
    ss = [s or {} for s in streams or ()]
    if not ss or any(s.get("codec_name") != "h264" or s.get("color_space") != "bt709"
                     or any(s.get(k) not in _UNSET + ("bt709",) for k in keys) for s in ss):
        return []
    if not any(s.get(k) in _UNSET for s in ss for k in keys):
        return []
    return list(BT709_ENCODE if encode else BT709)


def video_stream(path, env=None):
    """a file's first video stream as colour_args reads it ({} when it has none / ffprobe fails)"""
    try:
        o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "stream=codec_name,color_primaries,color_transfer,color_space", "-of", "json", path],
                                      capture_output=True, text=True, errors="replace", env=env).stdout or "{}")
        return (o.get("streams") or [{}])[0]
    except (OSError, ValueError):
        return {}


def tag_colour(path, env=None):
    """a finished render HyperFrames wrote by itself (stickman, textfx) gets the bt709 tags IN PLACE when colour_args says it lacks
    them: a stream copy of every stream and its tags, written the way HyperFrames wrote it (+faststart: the index before the
    picture, so a player / an upload starts at once; +use_metadata_tags: its own tags kept) -> True when rewritten. A failed copy
    leaves the file as it was."""
    tag = colour_args([video_stream(path, env)])
    if not tag:
        return False
    tmp = f"{path}.{os.getpid()}.colour.mp4"
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-map", "0", "-c", "copy", *tag,
                        "-movflags", "+faststart+use_metadata_tags", tmp], check=True, capture_output=True, env=env)
        os.replace(tmp, path)
        return True
    except (subprocess.CalledProcessError, OSError):
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


def _list_files(lst):
    """the files of an ffmpeg concat list (file '...' lines; a relative path = next to the list)"""
    out = []
    for line in open(lst, encoding="utf-8-sig"):
        m = re.match(r"\s*file\s+'(.*)'\s*$", line)
        if m:
            p = m.group(1).replace("'\\''", "'")
            out.append(p if os.path.isabs(p) else os.path.join(os.path.dirname(os.path.abspath(lst)), p))
    return out


def _probe_part(path, env=None):
    """one rendered part -> {frames, fps (a Fraction), audio: its first sound stream or None, lead: s its sound starts after its picture,
    video: its picture stream (codec + colour tags, for colour_args)}"""
    from fractions import Fraction
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,nb_frames,r_frame_rate,"
                                   "sample_rate,channels,bit_rate,start_time,color_primaries,color_transfer,color_space", "-of", "json", path],
                                  capture_output=True, text=True, errors="replace", env=env).stdout or "{}").get("streams", [])
    v = next((s for s in o if s.get("codec_type") == "video"), None)
    a = next((s for s in o if s.get("codec_type") == "audio"), None)
    if not v:
        raise RuntimeError(f"[join] {path}: no picture (a part that did not render?)")
    n = int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else 0
    if not n:                                                    # no frame count in the header: count the packets
        n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                                "-of", "csv=p=0", path], capture_output=True, text=True, errors="replace", env=env).stdout.strip().strip(",") or 0)
    if not n:
        raise RuntimeError(f"[join] {path}: no frames")
    fr = str(v.get("r_frame_rate") or "")
    fps = Fraction(fr) if re.fullmatch(r"[1-9]\d*/[1-9]\d*", fr) else Fraction(30)
    t0 = lambda s: float(s["start_time"]) if re.fullmatch(r"-?\d+(\.\d+)?", str(s.get("start_time", ""))) else 0.0
    return {"frames": n, "fps": fps, "audio": a, "vstart": max(0.0, t0(v)), "lead": t0(a) - t0(v) if a else 0.0, "video": v}


def join_parts(lst, final, video=("-c:v", "copy"), env=None):
    """join the parts in an ffmpeg concat list into `final`: the picture as `video` says (copied; the render doctor's re-encode passes its
    x264 options), the sound sample-accurate (see above), the bt709 colour tags a part lacks written (colour_args: an NVENC part).
    Raises CalledProcessError when ffmpeg fails (as the old join's check=True did), RuntimeError for a part with no picture."""
    from fractions import Fraction
    paths = _list_files(lst)
    copy = list(video) == ["-c:v", "copy"]
    if len(paths) == 1 and copy:                                 # one part: nothing to join - a remux keeps both streams bit-exact
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", paths[0], "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",   # (an NVENC
                        *colour_args([video_stream(paths[0], env)]), final], check=True, env=env)       # part: its colour tags written)
        return final
    parts = [_probe_part(p, env) for p in paths]
    video = [*video, *colour_args([p["video"] for p in parts], encode=not copy)]
    fd, vl = tempfile.mkstemp(prefix=".join_", suffix=".txt", dir=os.path.dirname(os.path.abspath(final))); os.close(fd)
    with open(vl, "w", encoding="utf-8") as f:                   # each part exactly its frames long from its first frame on: no gap
        for x, p in zip(paths, parts):                           # (without inpoint the concat reader starts a file at its sound's
            q = os.path.abspath(x).replace(os.sep, "/").replace("'", "'\\''")   # priming: the whole picture came 21.3 ms late)
            f.write(f"file '{q}'\ninpoint {p['vstart']:.6f}\nduration {float(p['frames'] / p['fps']):.6f}\n")
    snd = [p["audio"] for p in parts if p["audio"]]
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", vl]
    if not snd:                                                  # no part has a sound track: the picture only
        try:
            subprocess.run(cmd + ["-map", "0:v:0", *video, "-an", final], check=True, env=env)
        finally:
            os.remove(vl)
        return final
    sr, ch = int(snd[0].get("sample_rate") or 48000), int(snd[0].get("channels") or 2)
    rates = [int(a["bit_rate"]) for a in snd if str(a.get("bit_rate", "")).isdigit()]
    br = min(320000, max(96000, round(max(rates) / 32000) * 32000)) if rates else 192000      # the parts' own (HyperFrames: 192k)
    cmd += ["-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "pipe:0", "-map", "0:v:0", "-map", "1:a:0", *video,
            "-c:a", AENC.get(snd[0].get("codec_name"), "aac"), "-b:a", str(br), final]
    err = tempfile.TemporaryFile()                               # a file, not a pipe: a full pipe would stall ffmpeg
    mux = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err, env=env)

    def failed(rc, what, msg=b""):                               # the joiner's own reason first (a part's decode stops when it stops)
        if mux.poll() is None:
            mux.kill(); mux.wait()
        err.seek(0); m = err.read()
        if mux.returncode and m:
            return subprocess.CalledProcessError(mux.returncode, cmd, stderr=m.decode("utf-8", "replace"))
        return subprocess.CalledProcessError(rc, what, stderr=(msg or m).decode("utf-8", "replace"))
    try:
        t = Fraction(0)
        for x, p in zip(paths, parts):
            d = p["frames"] / p["fps"]
            n, t = round((t + d) * sr) - round(t * sr), t + d    # this part's samples: its picture's length on the whole video's clock
            if not p["audio"]:
                left = n * ch * 4
                while left:                                      # no sound track: silence, exactly as long
                    k = min(left, 1 << 20); mux.stdin.write(bytes(k)); left -= k
                continue
            lead = round(p["lead"] * sr)                         # its sound starts after / before its picture: delayed / cut
            af = ([f"aresample={sr}"] if int(p["audio"].get("sample_rate") or sr) != sr else []) + (
                [f"adelay={lead}S:all=1"] if lead > 0 else [f"atrim=start_sample={-lead}"] if lead < 0 else []) + [
                f"apad=whole_len={n}", f"atrim=end_sample={n}"]  # a BOUNDED pad (ffmix.pad_to: an open apad froze ffmpeg 9), then cut
            dec = ["ffmpeg", "-v", "error", "-i", x, "-map", "0:a:0", "-af", ",".join(af), "-ac", str(ch), "-f", "f32le", "pipe:1"]
            mux.stdin.flush()                                    # (silence written before must reach the pipe first)
            r = subprocess.run(dec, stdout=mux.stdin, stderr=subprocess.PIPE, env=env)
            if r.returncode:
                raise failed(r.returncode, dec, r.stderr)
        mux.stdin.close()
        if mux.wait():
            raise failed(mux.returncode, cmd)
    except OSError as e:                                         # the joiner closed its input: it stopped - say why
        raise failed(1, cmd, str(e).encode()) from e
    finally:
        if mux.poll() is None:
            mux.kill(); mux.wait()
        err.close()
        os.remove(vl)
    return final


def _still_moves(slug, proj, plan, reg, todo, parts):
    """the still moves (studio/stillmotion.py) picked again over the WHOLE video with today's pictures before parts are built again
    (--only, the assembly line's parts): an edit since the last render gets a fresh pick, and a part never picks its stills alone
    (2026-11-13 review: the assembly line sliced before the fetch, each part then picked its own - the same move at part joins, no
    slow pulls, 3x the callout settles). The parts NOT built again keep the moves their pages play (fixed). The picks go into `plan`
    IN MEMORY only: the parts built again copy them into THEIR plan.json (the exports read the parts' plan.json). The project's own
    plan.json is never written here (2nd review 2026-11-13: the assembly line renders a part in a thread while its review steps
    write plan.json - a hard-miss card, a redo's searches + avoid list, a fill split; writing back the plan loaded before the pick
    undid them. The picker's picks there are picked again on every pass anyway)."""
    try:
        from studio import stillmotion as SM
        work = json.loads(json.dumps(plan["shots"]))   # (the built parts' moves only as neighbours: plan.json keeps its own for them)
        wby = {s["id"]: s for s in work}
        fixed = set()
        for j in range(1, parts + 1):
            pj = os.path.join(ROOT, "projects", f"{slug}_p{j}")
            if j in todo or not os.path.isfile(os.path.join(pj, "hf", "index.html")):
                continue
            try:
                pshots = json.load(open(os.path.join(pj, "plan.json"), encoding="utf-8"))["shots"]
            except (OSError, ValueError, KeyError):
                continue
            for ps in pshots:
                s = wby.get(ps.get("id"))
                if s is None:
                    continue
                if ps.get("movement") is not None:
                    s["movement"] = ps["movement"]
                else:
                    s.pop("movement", None)
                if ps.get("photofx") is not None:      # (2026-12-03) its photo treatment too (studio/photofx.py), as its page
                    s["photofx"] = ps["photofx"]       # plays it
                else:
                    s.pop("photofx", None)
                if ps.get("drain") is not None:        # (2026-12-07, the grey drain) its grey drain too (studio/drain.py), as its
                    s["drain"] = ps["drain"]           # page plays it
                else:
                    s.pop("drain", None)
                fixed.add(ps.get("id"))
        SM.assign(work, reg, plan, proj, log=print, fixed=fixed)
        fx_was = {s["id"]: s.get("photofx") for s in work}   # (2026-12-03) the photo treatments, picked again over the WHOLE
        try:                                           # video as the still moves are (the built parts' picks stay: fixed)
            from studio import photofx
            photofx.assign(work, reg, plan, proj, fixed=fixed, log=print)
        except Exception as e:                         # noqa: BLE001 - never stops a render: the picks as they were
            print(f"[render] photo treatments not picked for the whole video ({e.__class__.__name__}: {e})")
            for s in work:                             # (never half a pass: a pick it dropped or wrote is put back)
                if fx_was.get(s["id"]) is not None:
                    s["photofx"] = fx_was[s["id"]]
                else:
                    s.pop("photofx", None)
        dr_was = {s["id"]: s.get("drain") for s in work}   # (2026-12-07, the grey drain) the grey drains, picked again over the
        try:                                           # WHOLE video right after the photo treatments (the built parts' keys stay: fixed)
            from studio import drain
            drain.assign(work, reg, plan, proj, fixed=fixed, log=print)
            dr_was = None                              # (release 2: the pass went through - the camera's calm push follows it)
        except Exception as e:                         # noqa: BLE001 - never stops a render: the keys as they were
            print(f"[render] grey drains not picked for the whole video ({e.__class__.__name__}: {e})")
            for s in work:                             # (never half a pass: a key it dropped or wrote is put back)
                if dr_was.get(s["id"]) is not None:
                    s["drain"] = dr_was[s["id"]]
                else:
                    s.pop("drain", None)
        try:                                           # (image engine release 2) the camera's calm push on the stills a drain asks it
            if dr_was is None:                         # for (the built parts' moves stay: fixed) - never after a failed drain pass:
                SM.calm(work, reg, plan, proj, fixed=fixed, log=print)   # it changes nothing then, the keys put back as they were
        except Exception as e:                         # noqa: BLE001 - never stops a render: those stills keep the camera's move
            print(f"[render] the grey drains' calm push not set ({e.__class__.__name__}: {e})")
        for s in plan["shots"]:
            if s["id"] in fixed:
                continue
            if wby[s["id"]].get("movement") is not None:
                s["movement"] = wby[s["id"]]["movement"]
            else:
                s.pop("movement", None)
            if wby[s["id"]].get("photofx") is not None:   # (2026-12-03) and its photo treatment
                s["photofx"] = wby[s["id"]]["photofx"]
            else:
                s.pop("photofx", None)
            if wby[s["id"]].get("drain") is not None:   # (2026-12-07, the grey drain) and its grey drain
                s["drain"] = wby[s["id"]]["drain"]
            else:
                s.pop("drain", None)
    except Exception as e:                             # noqa: BLE001 - never stops a render: the part picks its own (hf_build)
        print(f"[render] still moves not picked for the whole video ({e.__class__.__name__}: {e}) - the part picks its own")


def _refresh_parts(slug, todo, parts, low=None):
    """--only: copy the project's current shots + sources into those parts and build them again. It used to render the part's
    OLD build (its own plan / sources copy and normalised clips), so a replaced shot never landed - and the FROZEN FOOTAGE
    advice ("re-render with --only") could loop. False when the timings changed (shots or words): then only a full render is right.
    low: as in _render (the build's clip normalising yields the CPU to the assembly line's fetch too)"""
    from studio import procprio
    proj = os.path.join(ROOT, "projects", slug)
    plan = json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(proj, "sources.json"), encoding="utf-8"))
    wd = json.load(open(os.path.join(proj, "words.json"), encoding="utf-8"))
    by = {s["id"]: s for s in plan["shots"]}
    _still_moves(slug, proj, plan, reg, todo, parts)
    try:                                               # (image engine 2a) design on the footage of the parts built again (studio/
        from studio import flags as _FL                # footdesign.py); the parts not built again keep the picks their pages play -
        if _FL.footdesign() and isinstance(plan.get("footdesign"), dict):   # in memory: the parts built again copy it into THEIR
            from studio import footdesign                                    # plan.json below
            footdesign.parts_pass(slug, proj, plan, reg, wd["words"], todo, parts, log=print)
    except Exception as e:                             # noqa: BLE001 - never stops a render
        print(f"[render_parts] design on the footage not picked again ({e.__class__.__name__}: {e}) - those parts keep the video's picks")

    def t0_of(k):                                       # where part k starts in the full video (its first shot)
        try:
            pp = json.load(open(os.path.join(ROOT, "projects", f"{slug}_p{k}", "plan.json"), encoding="utf-8"))
            return by[pp["shots"][0]["id"]]["start"] - pp["shots"][0]["start"], pp
        except (OSError, ValueError, KeyError, IndexError):
            return None, None
    for k in todo:
        pr = os.path.join(ROOT, "projects", f"{slug}_p{k}")
        t0, pp = t0_of(k)
        t1 = t0_of(k + 1)[0] if k < parts else wd["duration"] + 0.4
        if t0 is None or t1 is None:
            return False
        was = {s["id"]: s["start"] for s in pp["shots"]}
        sub = [dict(json.loads(json.dumps(s)), start=round(s["start"] - t0, 3)) for s in plan["shots"] if t0 - 1e-6 <= s["start"] < t1 - 1e-6]
        if any(s["id"] in was and abs(was[s["id"]] - s["start"]) > 0.01 for s in sub) or any(i not in {s["id"] for s in sub} for i in was):
            return False
        pw = json.load(open(os.path.join(pr, "words.json"), encoding="utf-8"))["words"]   # the part's voice slice still matches?
        rw = [(w["w"], w["s"] - t0) for w in wd["words"] if t0 - 1e-6 <= w["s"] < t1 - 1e-6]
        if len(pw) != len(rw) or any(a["w"] != b[0] or abs(a["s"] - b[1]) > 0.02 for a, b in zip(pw, rw)):
            return False
        ids = {str(s["id"]) for s in sub}
        tmp = os.path.join(pr, f"plan.json.{os.getpid()}.{threading.get_ident()}.tmp")   # (whole: the assembly line's other render
        with open(tmp, "w", encoding="utf-8") as f:                                    # reads it as a fixed part's moves)
            json.dump({**plan, "shots": sub}, f, indent=1, ensure_ascii=False)
        os.replace(tmp, os.path.join(pr, "plan.json"))
        json.dump({i: e for i, e in reg.items() if i in ids}, open(os.path.join(pr, "sources.json"), "w", encoding="utf-8"))
        from studio.slice import caption_lines_again   # (2026-12-01) the style's subtitle lines, cut over the whole voice-over again:
        caption_lines_again(pr, wd["words"], plan, t0, t1)   # a "caption_words" changed since the cut reaches this part too
        cmd = [sys.executable, "-m", "studio.hf_build", f"{slug}_p{k}"]
        rc = procprio.run(cmd, low=low, cwd=ROOT, env=_build_env(slug))
        if rc:
            raise subprocess.CalledProcessError(rc, cmd)
        for f in glob.glob(os.path.join(ROOT, "studio", "hf_scaffold", "*")):
            shutil.copy(f, os.path.join(pr, "hf"))
    return True


def default_parts(plan):
    return max(1, round(len(plan["shots"]) / 14))      # ~14 shots (about a minute) per part


# ------------------------------------------------------------------ how heavy a built part is (2026-11-10)
# HyperFrames extracts the frames of EVERY <video> on a page at once (one ffmpeg each, no limit) and stops the whole part when one of
# them comes back without its frames. 14 shots held up to ~20 clips in the built-in styles, but a member's reaped style that adds its
# own clips to every shot (a copy of the footage for its crossfade, light leaks) put 76-83 on 13-shot parts: 6 of 14 parts failed every
# time ("captured 0 of expected N frames" / "drawElement capture stalled"); at ~40 a part they rendered. So build_parts counts the
# built pages and cuts a part that holds too many again, at its shots' starts.
_VTAG = re.compile(r"<video\b[^>]*>", re.I)
_TIMED = re.compile(r"<[a-zA-Z][^>]*?\sdata-start=")
_START = re.compile(r'data-start="(-?\d+(?:\.\d+)?)"')
PART_VIDEOS, PART_VIDEOS_BIG = 30, 40                  # the most <video> clips a part's page may hold: under / from 24 GB of RAM


def part_videos():
    """the most <video> clips one part's page may hold: 40 on a PC with 24 GB of RAM or more, else 30 (the member's PC still lost 2
    of 28 first tries at about 40), under 12 GB low_ram_videos() (2026-11-18, bug mwlc0gxd: HyperFrames extracts every clip of a part
    at once - see LOW_RAM_GB); RONA_PART_VIDEOS=<n> sets it (a PC that still fails: lower) - under 12 GB it can only LOWER the
    low-RAM cap (review of the fix, finding 2: a member following the older "=20" advice on a 7.5 GB PC got 20-clip parts again)"""
    v = os.environ.get("RONA_PART_VIDEOS", "").strip()
    low = _ram() < LOW_RAM_GB
    if v.isdigit() and int(v) > 0:
        return min(int(v), low_ram_videos()) if low else int(v)
    return PART_VIDEOS_BIG if _ram() >= 24 else PART_VIDEOS if not low else low_ram_videos()


def _page(slug, k):
    try:
        with open(os.path.join(ROOT, "projects", f"{slug}_p{k}", "hf", "index.html"), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def page_weight(slug, k):
    """part k's built page -> (its <video> clips, its timed elements = every element with a data-start, what HyperFrames' log calls
    authoredTimedClipCount); (0, 0) without a page"""
    p = _page(slug, k)
    return len(_VTAG.findall(p)), len(_TIMED.findall(p))


def _page_note(slug, k):
    """render.log's note on a part that failed: how heavy its page is (which count HyperFrames chokes on: the next report says)"""
    v, t = page_weight(slug, k)
    return f" (its page: {v} video clips, {t} timed elements)" if v or t else ""


def shot_videos(page, starts):
    """a page's <video> clips per shot (starts = its shots' starts on the page, in order): each goes to the shot its data-start +
    0.45 s falls in (a shot's own clip and a light leak start just before their cut); a <video> inside a clip with no data-start
    of its own goes by the clip around it (the last data-start before it)"""
    import bisect
    n = [0] * len(starts)
    if not starts:
        return n
    at = [(m.start(), float(m.group(1))) for m in _START.finditer(page)]
    pos = [p for p, _ in at]
    for m in _VTAG.finditer(page):
        own = _START.search(m.group(0))
        if own:
            t = float(own.group(1))
        else:
            i = bisect.bisect_left(pos, m.start()) - 1
            t = at[i][1] if i >= 0 else 0.0
        n[max(0, bisect.bisect_right(starts, t + 0.45) - 1)] += 1
    return n


def _runs(counts, limit):
    """where one part's shots are cut so that no run holds more than `limit` clips (counts = clips a shot) -> the indexes the runs
    start at ([0] = as it is): the fewest runs, as even as they can be (a run right at the limit tips over when its rebuilt page
    gains a flash at a new cut); a shot over the limit is a run of its own"""
    def cut(cap):
        out, acc = [0], 0
        for i, c in enumerate(counts):
            if i and acc + c > cap:
                out.append(i); acc = 0
            acc += c
        return out
    best = cut(limit)
    for cap in range(max(counts or [0]), limit):           # the smallest cap that needs no more runs = the most even ones
        r = cut(cap)
        if len(r) <= len(best):
            return r
    return best


def lighter_cuts(slug, parts, limit):
    """the split's cuts with every part whose built page holds more than `limit` <video> clips cut again at its shots' starts (as
    studio.slice cuts) -> (cuts for slice_project - None when no part needs it, {part: clips} of the parts cut again, {shot id: clips}
    of single shots over the limit: they stay a part of their own). None too when a plan cannot be read (the parts stay as they are)"""
    proj = os.path.join(ROOT, "projects", slug)
    try:
        at = {str(s["id"]): float(s["start"]) for s in json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))["shots"]}
        total = float(json.load(open(os.path.join(proj, "words.json"), encoding="utf-8"))["duration"]) + 0.4
        cuts, heavy, alone = [], {}, {}
        for k in range(1, parts + 1):
            sh = sorted(json.load(open(os.path.join(f"{proj}_p{k}", "plan.json"), encoding="utf-8"))["shots"], key=lambda s: float(s["start"]))
            if not sh:
                return None, {}, {}
            per = shot_videos(_page(slug, k), [0.0] + [float(s["start"]) for s in sh[1:]])   # (hf_build starts a page's 1st shot at 0)
            runs = _runs(per, limit) if sum(per) > limit else [0]
            alone.update({str(sh[i]["id"]): c for i, c in enumerate(per) if c > limit})
            if len(runs) > 1:
                heavy[k] = sum(per)
            cuts += [0.0 if k == 1 and i == 0 else at[str(sh[i]["id"])] for i in runs]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None, {}, {}
    return (cuts + [total] if heavy else None), heavy, alone


def _build_env(slug):
    """hf_build's environment: the same rule as the page's own builds (app.jobs.env) - a request the Claude console makes (options.runner
    "claude"), an Autopilot one (options.sound_pass / autopilot) or a "Without sound effects" one (options.sfx false) is ALWAYS built
    with the engines' automatic sounds off (RONA_NO_AUTO_SFX=1): its sound pass adds the designed sounds after the render (or none at
    all), and a part built again without the env (an --only re-render, the render doctor) put the engine's random pops under the mix.
    None = this process's own env."""
    try:
        o = json.load(open(os.path.join(ROOT, "projects", slug, "job.json"), encoding="utf-8")).get("options") or {}
    except (OSError, ValueError, AttributeError):
        return None
    from studio.sounddesign import sfx_value
    off = o.get("runner") == "claude" or o.get("sound_pass") or o.get("autopilot") or sfx_value(o.get("sfx")) is False
    if off and not os.environ.get("RONA_NO_AUTO_SFX"):
        return dict(os.environ, RONA_NO_AUTO_SFX="1")
    return None


def _build_each(slug, parts, env, report, which=None):
    """hf_build + the HyperFrames scaffold for parts 1..parts (which: only those - split_part's halves)"""
    from studio import progress
    proj = os.path.join(ROOT, "projects", slug)
    for k in which or range(1, parts + 1):
        subprocess.run([sys.executable, "-m", "studio.hf_build", f"{slug}_p{k}"], cwd=ROOT, check=True, env=env)
        for f in glob.glob(os.path.join(ROOT, "studio", "hf_scaffold", "*")):
            shutil.copy(f, os.path.join(proj + f"_p{k}", "hf"))
        if report:
            progress.set(slug, "build", 5 + 95 * k / parts, f"{k}/{parts} parts built")


def _scene_maps(slug):
    """(RI3 SC3 unit 6) the place scenes' maps, rendered BEFORE the pages are built (a page build only reads geomap's cache):
    `python -m studio.scenes maps <slug>` in a child process at below-normal priority (its decoded picture is freed when it ends),
    only when the plan holds a place scene; a failure never stops the build - those scenes drop, their shots keep their footage"""
    try:
        from studio import scenes as SCN
        if not SCN.has_place(slug):
            return
        kw = {"creationflags": 0x00004000} if os.name == "nt" else {}   # (BELOW_NORMAL_PRIORITY_CLASS)
        subprocess.run([sys.executable, "-m", "studio.scenes", "maps", slug], cwd=ROOT, timeout=SCN.MAPS_BUDGET_S + 120, **kw)
    except Exception as e:                               # noqa: BLE001
        print(f"[maps] the place scenes' maps were not made ({type(e).__name__}) - those scenes drop, their shots keep their footage")


def build_parts(slug, parts, env=None, report=True, videos=None):
    """split the project into parts (studio.slice) and build each one (hf_build + the HyperFrames scaffold) - the build half of a
    render, shared with Fast export (studio/fastx.py: env RONA_NO_AUTO_SFX=1, the same pages otherwise; report=False: no
    studio.progress lines - Fast export keeps its own progress in out/fast/state.json and never touches the request's job.json)
    -> the number of parts built: more than asked when a built page holds more <video> clips than part_videos() (a style whose
    templates add their own clips to the shots): those parts are cut again at their shots' starts and the split is built again
    (twice at most - a rebuilt page can gain a clip at a new cut; a single shot over the limit stays a part of its own).
    videos = the parts' clip limit when another computer renders them (Cloud render: the rented box, never this PC's RAM - review of
    the low-RAM fix, finding 4); None = part_videos() of this PC"""
    from studio import progress
    from studio.slice import slice_project
    if report:
        progress.set(slug, "build", 5, f"splitting into {parts} parts")
    env = env if env is not None else _build_env(slug)          # a console request: the engines' own sounds off (its sound pass adds them)
    slice_project(slug, parts)
    _scene_maps(slug)                                           # (RI3 SC3: the place scenes' maps before any page is built)
    _build_each(slug, parts, env, report)
    limit, alone = None, {}
    for _ in range(2):
        most = max([page_weight(slug, k)[0] for k in range(1, parts + 1)] or [0])
        if most <= (videos or PART_VIDEOS_MIN) and (videos or not os.environ.get("RONA_PART_VIDEOS")):
            break                                               # (every page under the lowest limit: no need to read the RAM)
        limit = limit or videos or part_videos()
        cuts, heavy, big = lighter_cuts(slug, parts, limit)
        alone.update(big)
        if not cuts:
            break
        n0, parts = parts, len(cuts) - 1
        print(f"[render] {len(heavy)} of {n0} parts held more than {limit} video clips (" + ", ".join(f"part {k}: {n}" for k, n in heavy.items())
              + (" - this PC's memory takes fewer at once" if limit < PART_VIDEOS else " - a style that adds its own clips to the shots")
              + f"): split again into {parts} parts", flush=True)          # (2026-11-18, bug mwlc0gxd: under 12 GB, low_ram_videos)
        if report:
            progress.set(slug, "build", 5, f"a part held more than {limit} video clips - splitting into {parts} parts")
        slice_project(slug, parts, cuts)
        _build_each(slug, parts, env, report)
    over = {k: n for k in range(1, parts + 1) for n in [page_weight(slug, k)[0]] if limit and n > limit}
    if over:
        print("[render] WARNING: " + ", ".join(f"part {k} holds {n} video clips" for k, n in over.items()) + f" (more than {limit}: it "
              "may fail to render)" + (" - a single shot holds more than that: " + ", ".join(f"shot {i}: {n}" for i, n in alone.items())
                                      + " (fewer template clips on it, or RONA_PART_VIDEOS on a PC with more memory)" if alone else ""), flush=True)
    return parts


def split_part(slug, k, parts, env=None):
    """2026-11-18 (bug mwlc0gxd): part k died of memory - cut it in two at its shots' starts (about half its video clips each: _runs),
    the parts after it move up (their folders renamed: their renders stay), the project sliced again with the new cuts (studio.slice:
    the other parts come out the same) and only the halves built -> the new part count. None when nothing was changed: a part of one
    shot, an old part folder in the way, or a folder that could not be moved (all moved back) - then it gets the plain retry. Raises
    when the new split could not be made after the folders moved (the caller stops: a full render cuts everything again)"""
    from studio.slice import slice_project
    proj = os.path.join(ROOT, "projects", slug)
    try:
        at = {str(s["id"]): float(s["start"]) for s in json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))["shots"]}
        total = float(json.load(open(os.path.join(proj, "words.json"), encoding="utf-8"))["duration"]) + 0.4
        firsts, sh = [], []
        for j in range(1, parts + 1):
            p = sorted(json.load(open(os.path.join(f"{proj}_p{j}", "plan.json"), encoding="utf-8"))["shots"], key=lambda s: float(s["start"]))
            firsts.append(0.0 if j == 1 else at[str(p[0]["id"])])
            sh = p if j == k else sh
        if len(sh) < 2:
            return None
        per = shot_videos(_page(slug, k), [0.0] + [float(s["start"]) for s in sh[1:]])   # (hf_build starts a page's 1st shot at 0)
        runs = _runs(per, max(1, -(-sum(per) // 2)))
        runs = runs if len(runs) > 1 else [0, len(sh) // 2]
        cuts = firsts[:k] + [at[str(sh[i]["id"])] for i in runs[1:]] + firsts[k:] + [total]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None
    d = len(runs) - 1
    if any(os.path.exists(f"{proj}_p{j}") for j in range(parts + 1, parts + d + 1)):
        return None

    def mv(a, b):                                       # (a file OneDrive / a scan holds a moment: tried again for ~2.5 s)
        for i in range(6):
            try:
                return os.rename(a, b)
            except PermissionError:
                if i == 5:
                    raise
                time.sleep(0.5)
    moved = []
    try:
        for j in range(parts, k, -1):                   # from the last one: each folder moves into a free number
            mv(f"{proj}_p{j}", f"{proj}_p{j + d}")
            moved.append(j)
    except OSError:                                     # (a file still held: every folder back where it was)
        for j in reversed(moved):
            mv(f"{proj}_p{j + d}", f"{proj}_p{j}")
        return None
    slice_project(slug, parts + d, cuts)
    _build_each(slug, parts + d, env, False, range(k, k + d + 1))
    return parts + d


# ------------------------------------------------------------------ one render of a video at a time next to Fast export (studio/fastexport.py)
# A render holds projects/<slug>/.render.<pid>.lock (kept fresh by a heartbeat) from its build to its last QC step: Fast export refuses
# while one is fresh, and a render refuses while Fast export holds projects/<slug>/out/fast/export.lock - both rebuild the same
# projects/<slug>_pK part folders.
LOCK_STALE = 90                                          # s without a heartbeat: the holder is gone (crash, PC off)
_HELD = {}                                               # slug -> depth (the render doctor runs a render inside a render)


def render_locks(slug):
    """the fresh render locks of this video (another process's or this one's)"""
    out = []
    for p in glob.glob(os.path.join(ROOT, "projects", glob.escape(slug), ".render.*.lock")):
        try:
            if time.time() - os.path.getmtime(p) < LOCK_STALE:
                out.append(p)
        except OSError:
            pass
    return out


def fast_export_running(slug):
    """True while a Fast export of this video holds its lock (fresh heartbeat)"""
    p = os.path.join(ROOT, "projects", slug, "out", "fast", "export.lock")
    try:
        return time.time() - os.path.getmtime(p) < LOCK_STALE
    except OSError:
        return False


class _RenderLock:
    def __init__(self, slug):
        self.slug, self.path, self.stop = slug, os.path.join(ROOT, "projects", slug, f".render.{os.getpid()}.lock"), threading.Event()

    def __enter__(self):
        _HELD[self.slug] = _HELD.get(self.slug, 0) + 1
        if _HELD[self.slug] > 1:
            return self
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(f"{os.getpid()} {time.time():.0f}")
        except OSError:
            return self

        def beat():
            while not self.stop.wait(15):
                try:
                    os.utime(self.path)
                except OSError:
                    return
        threading.Thread(target=beat, daemon=True, name="render-lock").start()
        return self

    def __exit__(self, *a):
        _HELD[self.slug] -= 1
        if _HELD[self.slug] > 0:
            return
        _HELD.pop(self.slug, None)
        self.stop.set()
        try:
            os.remove(self.path)
        except OSError:
            pass


def other_render(slug):
    """why a render of this video must wait (None: free): ANOTHER live process holds a fresh render lock of it - two renders at once
    rebuild the same part folders and the 2nd empties the 1st one's render.log (the fix-up review 2026-11-11: a render started with
    --detach outlives the Claude session, so starting it again is easy). This process's own lock never counts (the render doctor
    renders inside a render, the assembly line around its parts)"""
    from studio.joblock import _alive
    for p in render_locks(slug):
        pid = os.path.basename(p)[len(".render."):-len(".lock")]
        if pid.isdigit() and int(pid) != os.getpid() and _alive(int(pid)):
            return (f"a render of this video runs right now (pid {pid}) - two at once rebuild the same part folders: wait for it "
                    f"(python -m app.status check {slug} says how far it is)")
    return None


def renderer_gate(slug):
    """(2026-11-27, the renderer review) the console's render waits for studio.renderer's repair of HyperFrames / its headless Chrome
    and is a point of need (a failed repair is tried once more, RETRY_S after it ended) - as the page's s_render and Autopilot's
    gate do -> None = go on, else the one line why not. "ok" / "off" (RONA_NO_RENDERER_REPAIR, a builder's worktree: HyperFrames'
    own error says what is missing) go on at once; a check that cannot run never stops a render"""
    try:
        from studio import renderer as RR
        if RR.status()["state"] in ("ok", "off"):
            return None
        return RR.wait(say=lambda m: _log(slug, f"[render] {m}"), why=f"render_parts {slug}")
    except Exception:                                    # noqa: BLE001
        return None


def run(slug, parts=None, jobs=None, only=None, doctor=True):
    """the whole render (_run) under this video's render lock; refused while a Fast export or another render of this video runs"""
    from studio import teamflag as _tf                                  # Team mode: a video sent to the other PC is rendered there
    _tf.guard(slug, "render it", os.path.join("projects", slug))
    if fast_export_running(slug) and not _HELD.get(slug):           # (printed only: render.log is a running render's sign for Fast export)
        print(f"{time.strftime('%H:%M')} STOPPED: a Fast export of this video is running (it rebuilds the same part folders) - wait for it to "
              f"finish, then render again: python -m studio.render_parts {slug}", flush=True)
        return False
    busy = None if _HELD.get(slug) else other_render(slug)
    if busy:                                                        # (printed only: render.log stays the running render's)
        print(f"{time.strftime('%H:%M')} STOPPED: {busy}", flush=True)
        return False
    outer = not _HELD.get(slug)                                     # (the render doctor's render inside a render: one row)
    with _RenderLock(slug):
        if outer:
            _tt(slug, "start", what=f"--only {','.join(map(str, only))}" if only else None)
        how = "failed"
        try:
            ok = _run(slug, parts, jobs, only, doctor)
            how = "done" if ok else "stopped (render.log says why)"
            return ok
        except BaseException as e:
            how = _tt_how(e)
            raise
        finally:
            if outer:
                _tt(slug, "end", how=how)


def _tt(slug, ev, **kw):
    """(video-time item 13) the render's start / end in the video's time table (studio/timetable.py) - never what stops a render"""
    try:
        from studio import timetable as TT
        TT.mark(slug, "render", ev, pdir=os.path.join(ROOT, "projects", slug), **kw)
    except Exception:                                               # noqa: BLE001
        pass


def _tt_how(e):
    try:
        from studio import timetable as TT
        return TT.how_of(e)
    except Exception:                                               # noqa: BLE001
        return "failed"


def _run(slug, parts=None, jobs=None, only=None, doctor=True):
    from studio import progress
    proj = os.path.join(ROOT, "projects", slug)
    plan = json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))
    parts = parts or default_parts(plan)
    jobs = jobs or auto_jobs()
    if not only:
        open(os.path.join(proj, "render.log"), "w").close()
        note = memory_line()                            # 2026-11-18 (bug mwlc0gxd): a PC with little RAM says what its render does
        if note:
            _log(slug, note)
        from studio.voicecheck import VoiceSliceError
        try:
            asked, parts = parts, build_parts(slug, parts)   # (more parts than asked: a page held too many video clips)
        except VoiceSliceError as e:                     # 2026-11-16 (bug mwj48xrg): a part's voice slice is not its piece of the
            _log(slug, f"STOPPED: {e}")                  # voice-over - said before any page is built (never a silent wrong-voice part)
            progress.set(slug, "build", 95, f"STOPPED: {e}")
            return False
        plan = json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))   # (as sliced: its card shots timed again on the
        todo = list(range(1, parts + 1))                                            # final footage - the QC's shot windows, 2026-11-15)
        _log(slug, f"built {parts} parts - rendering {jobs} at a time"
             + (" (the engine's own sounds off: the sound pass adds them)" if _build_env(slug) else ""))
        _log(slug, f"part pages (video clips / timed elements, at most {part_videos()} clips a part): "
             + ", ".join(f"p{k} {v}/{t}" for k in todo for v, t in [page_weight(slug, k)])
             + (f" - {parts} parts, not {asked}: a part held more video clips" if parts != asked else ""))
    else:
        todo = sorted(only)
        pj = os.path.join(proj, "parts.json")              # the last split's part count (old leftover _pK folders are not parts)
        if os.path.exists(pj):
            parts = json.load(open(pj, encoding="utf-8"))["parts"]
        else:
            parts = 0
            while os.path.isdir(f"{proj}_p{parts + 1}"):
                parts += 1
        bad = voice_problems(slug, parts, "nothing was rendered", rebuilt=todo)   # 2026-11-16 (bug mwj48xrg): --only renders the voice
        if bad:                                                      # slices cut by an earlier split - one from another moment (cut before the fix)
            _log(slug, f"STOPPED: {bad}")                            # is said BEFORE HyperFrames, not after the render at the join
            progress.set(slug, "render", 0, f"STOPPED: {bad}")
            return False
        if not _refresh_parts(slug, todo, parts):
            _log(slug, f"STOPPED: the shot timings changed since the last full render - run python -m studio.render_parts {slug} (no --only)")
            return False
        _log(slug, f"re-rendering parts {todo} ({jobs} at a time)")
    if not _cards_ok(slug, parts, todo, "build" if not only else "render", only):   # (2026-11-23) never a dark text card where
        return False                                                                 # footage should be - before any HyperFrames call
    why = renderer_gate(slug)                           # (2026-11-27) a repair of the renderer that runs is waited for first
    if why:
        _log(slug, f"STOPPED: {why}")
        progress.set(slug, "render", 95, f"STOPPED: {why}")
        return False
    mb, _ = sweep_tmp(shared=True)
    if mb >= 50:
        _log(slug, f"cleared {mb / 1024:.1f} GB of old render temp files (killed renders' work folders, the shared frame cache)")
    failed, done, stop = [], set(), threading.Event()
    progress.set(slug, "render", 0, f"0/{len(todo)} parts, {jobs} at a time")
    threading.Thread(target=_watch, args=(slug, todo, done, stop), daemon=True).start()
    live = max(1, min(jobs, len(todo)))                 # 1 part to render -> it gets ALL the Chrome workers (was sized for `jobs`)
    with ThreadPoolExecutor(live) as ex:
        for fut in as_completed([ex.submit(_render, slug, k, _workers(live)) for k in todo]):
            k, ok, sec = fut.result()
            _log(slug, f"part {k}/{parts} {'ok' if ok else 'FAILED'} in {sec / 60:.1f} min" + ("" if ok else _page_note(slug, k)))
            if ok:
                done.add(k)
            else:
                failed.append(k)
    stop.set()
    progress.set(slug, "render", 100 if not failed else 95, f"{len(done)}/{len(todo)} parts rendered" + (f", retrying {failed}" if failed else ""))
    if failed:                                                   # one retry, alone (a part can fail when RAM is tight)
        # review of the low-RAM fix (2026-11-18): under 12 GB the retry and the halves keep LOW_RAM_WORKERS (finding 1 - with no
        # --workers HyperFrames picks 2-3 on an 8-12 GB PC, after a 1-worker try that died of memory); a part is cut in two only on
        # such a PC (finding 5 - on a big PC the log's "target closed" / "page crashed" are as often a passing browser hiccup: the
        # plain retry as before) and only in a full render (finding 3 - an --only run, the render doctor's too, keeps its part
        # numbers: the doctor re-checks / re-renders the numbers it chose before the run)
        low = _ram() < LOW_RAM_GB
        rw = LOW_RAM_WORKERS if low else None
        for k in sorted(failed, reverse=True):                   # (from the last one: a part cut in two moves the parts after it up)
            v0 = page_weight(slug, k)[0]
            try:                                                 # 2026-11-18 (bug mwlc0gxd): one that died of memory is cut in two -
                n = split_part(slug, k, parts, _build_env(slug)) if low and not only and died_of_memory(slug, k) else None
            except Exception as e:                               # noqa: BLE001 - its folders moved, the new split failed: all again
                _log(slug, f"STOPPED: part {k} ran out of memory and could not be cut in two ({e.__class__.__name__}: {e}) - render "
                     f"the video again in full: python -m studio.render_parts {slug}")
                progress.set(slug, "render", 95, f"STOPPED: part {k} ran out of memory - render the video again in full")
                return False
            if n:
                d, parts = n - parts, n
                failed = [j + d if j > k else j for j in failed if j != k]
                _log(slug, f"part {k} ran out of memory (its page: {v0} video clips) - cut in " + ("two" if d == 1 else f"{d + 1}") + " ("
                     + " + ".join(str(page_weight(slug, j)[0]) for j in range(k, k + d + 1)) + f" clips) and rendered again as parts "
                     f"{k}-{k + d}; the parts after it moved up {d} with their renders")
                for j in range(k, k + d + 1):
                    j, ok, sec = _render(slug, j, rw)
                    _log(slug, f"part {j}/{parts} {'ok' if ok else 'FAILED'} in {sec / 60:.1f} min" + ("" if ok else _page_note(slug, j)))
                    if not ok:
                        failed.append(j)
                continue
            k, ok, sec = _render(slug, k, rw)
            _log(slug, f"part {k} retry {'ok' if ok else 'FAILED'}" + ("" if ok else _page_note(slug, k)))
            if ok:
                failed.remove(k)
    if failed:
        _log(slug, f"STOPPED: parts {failed} failed - see projects/{slug}_pK/hf/render.log")
        progress.set(slug, "render", 95, f"STOPPED: part{'s' if len(failed) > 1 else ''} {', '.join(map(str, failed))} failed twice - "
                     "Claude has to fix it (render.log), then render again")       # the card said "retrying" for ever (2026-11-09)
        return False
    return join_and_qc(slug, parts, plan, doctor)


def _voice_of(slug):
    """the video's voice-over (words.json "audio") and its length + 0.4 s"""
    wd = json.load(open(os.path.join(ROOT, "projects", slug, "words.json"), encoding="utf-8"))
    return (wd["audio"] if os.path.isabs(wd["audio"]) else os.path.join(ROOT, wd["audio"])), float(wd["duration"]) + 0.4


def voice_bad(slug, parts, rebuilt=()):
    """{part: [plain sentences]} - the render parts whose voice is not their piece of the voice-over (studio/voicecheck.py
    part_problems, at the part's own time: its words.json "voice_cut" - a part cut before 2026-11-16 starts where its first shot
    does, as --only finds it). Checked: each part's voice slice, and - a part with a render - the voice its RENDER played
    (voicecheck.played: its page's copy, or the one kept when the page was built again) where that is not its slice byte for byte:
    the slices can be cut again after the renders (a resumed assembly line, a Fast export / Cloud build, studio.slice by hand), and a
    render made before the fix holds another moment of the voice-over while its new slice is right (2026-11-17 review). rebuilt =
    parts whose page is built again from their slice before they render (--only's own): their slice only. {} = all right; None =
    nothing to compare (no voice-over file, a part that cannot be read) - the check itself never stops anything"""
    from studio import voicecheck as VC
    proj = os.path.join(ROOT, "projects", slug)
    try:
        voice, total = _voice_of(slug)
        if not os.path.isfile(voice):
            return None
        at = {str(s["id"]): float(s["start"]) for s in json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))["shots"]}
        cut, piece = {}, {}
        for k in range(1, parts + 1):
            pw = json.load(open(os.path.join(f"{proj}_p{k}", "words.json"), encoding="utf-8"))
            c, piece[k] = pw.get("voice_cut"), pw.get("audio")
            if isinstance(c, list) and len(c) == 2:
                cut[k] = (float(c[0]), float(c[1]))
            else:                                        # (cut before 2026-11-16: no voice_cut)
                s = json.load(open(os.path.join(f"{proj}_p{k}", "plan.json"), encoding="utf-8"))["shots"][0]
                cut[k] = (round(at[str(s["id"])] - float(s["start"]), 3), None)
        rows, heard = [], []
        for k in range(1, parts + 1):
            t0, t1 = cut[k][0], cut[k][1] if cut[k][1] is not None else cut[k + 1][0] if k < parts else total
            rows.append((k, t0, t1, piece[k]))
            pv = None if k in rebuilt or not os.path.isfile(os.path.join(f"{proj}_p{k}", "out", "part.mp4")) else VC.played(f"{proj}_p{k}")
            if pv and not (piece[k] and VC.same_file(pv, piece[k])):
                heard.append((k, t0, t1, pv))
        bad = {}
        for s in VC.part_problems(voice, rows):
            bad.setdefault(int(re.match(r"part (\d+)", s).group(1)), []).append(s)
        for s in VC.part_problems(voice, heard):         # (what a render played: "part 3's render (...) holds another moment ...")
            k = int(re.match(r"part (\d+)", s).group(1))
            bad.setdefault(k, []).append(re.sub(r"^part (\d+) ", r"part \1's render ", s))
        return bad
    except Exception as e:                               # noqa: BLE001
        print(f"[qc] the parts' voice slices were not compared ({e.__class__.__name__}: {e})", flush=True)
        return None


def voice_problems(slug, parts, done="nothing was joined", rebuilt=()):
    """the final QC's voice check (2026-11-16, bug mwj48xrg - a member's parts 2-7 rendered with their voice from twice their time and
    this QC passed them): voice_bad -> the plain STOPPED message, or None (all right, or nothing to compare: no voice-over file; the
    check itself failing never stops the QC). Also BEFORE parts cut earlier render again (done = what that step did not do): --only
    (rebuilt = its own parts), Cloud render's reused parts, the page pipeline's render and its join"""
    from studio import voicecheck as VC
    bad = voice_bad(slug, parts, rebuilt)
    if not bad:
        return None
    voice, total = _voice_of(slug)
    return VC.refusal([s for k in sorted(bad) for s in bad[k]], voice, total - 0.4, done, "Render the video again in full - its parts "
                      f"are cut again: python -m studio.render_parts {slug}")


def _cards_ok(slug, parts, todo=(), step="render", only=None):
    """2026-11-23 (the owner's yacht video: 34 shots rendered as a dark card with the planner's search note on it): the final card gate
    on the render parts AS THEY WILL BE JOINED (studio/cardgate.py) - todo = the parts rebuilt for this render (their pages are what
    renders), the others as rendered. A card where footage should be: STOPPED, nothing rendered or joined; an --only run names the
    parts to add. The gate itself failing never stops a render -> True = go on"""
    try:
        from studio import cardgate as CG
        v = CG.check_parts(slug, parts, rebuilt=tuple(todo)) if CG.applies(slug) else None
        why = CG.message(slug, v) if v and v["hard"] else None
    except Exception as e:                                       # noqa: BLE001
        print(f"[cards] the card gate did not run ({e.__class__.__name__}: {e})", flush=True)
        return True
    if not why:
        return True
    from studio import progress
    more = ""
    if only:
        bad = sorted({r["part"] for r in v["hard"] if r.get("part")} - set(only))
        if bad:
            more = (f" - part{'s' if len(bad) > 1 else ''} {', '.join(map(str, bad))} (not in this --only) still show them: add "
                    f"{'them' if len(bad) > 1 else 'it'}: --only {','.join(map(str, sorted(set(only) | set(bad))))}")
    _log(slug, f"STOPPED: {why}{more}")
    progress.set(slug, step, 95, "STOPPED: dark text cards where footage should be - Claude fixes those shots first "
                                 f"(python -m studio.cardgate {slug})")
    return False


def join_and_qc(slug, parts, plan=None, doctor=True):
    """the rendered parts -> out/<slug>.mp4, then the final QC (+ the render doctor) - the end of every render; the assembly line
    (studio/assembly.py) calls it once its last part is rendered"""
    from studio import progress
    proj = os.path.join(ROOT, "projects", slug)

    def creator_stop(final=None):
        # [gta6] never join parts built with another creator's clip the video does not allow now (an opt-out while the parts
        # rendered, or `--only K` next to parts cut before it - their hf/ re-encoded the clip): checked before the join and after
        # it (an opt-out that landed meanwhile: the new final goes) - 2026-11-12 verify. Never a stop for any other reason
        try:
            from studio import gtacue as GC
            why = GC.join_problem(slug)
        except Exception:                                # noqa: BLE001
            why = None
        if not why:
            return False
        if final:
            try:
                os.remove(final)
            except OSError:
                pass
        _log(slug, f"STOPPED: [gta6] {why}")
        progress.set(slug, "qc", 95, "STOPPED: other creators' clips the member took out are still in the render parts - render the "
                     "video again in full")
        return True
    if creator_stop():
        return False
    bad = voice_problems(slug, parts)                    # 2026-11-16 (bug mwj48xrg): parts rendered with their voice from twice their
    if bad:                                              # time passed this QC - each part's voice slice is now compared with the
        _log(slug, f"STOPPED: {bad}")                    # voice-over at its own time, before anything is joined
        progress.set(slug, "qc", 95, f"STOPPED: {bad}")
        return False
    if not _cards_ok(slug, parts, step="qc"):            # (2026-11-23) the parts as rendered: never a part with a dark text card where
        return False                                     # footage should be (one rendered before the update) - nothing is joined
    plan = plan or json.load(open(os.path.join(proj, "plan.json"), encoding="utf-8"))
    out = os.path.join(proj, "out"); os.makedirs(out, exist_ok=True)
    lst = os.path.join(out, "concat.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for k in range(1, parts + 1):
            f.write(f"file '{os.path.join(proj + f'_p{k}', 'out', 'part.mp4').replace(os.sep, '/')}'\n")
    final = os.path.join(out, f"{slug}.mp4")
    progress.set(slug, "qc", 10, "joining parts")
    join_parts(lst, final)
    if creator_stop(final):
        return False
    progress.set(slug, "qc", 40, "checking black flashes / frozen frames / codec")
    reg = json.load(open(os.path.join(proj, "sources.json"), encoding="utf-8")) if os.path.exists(os.path.join(proj, "sources.json")) else {}
    from studio.renderdoctor import shot_windows                # a plan card over an old clip is drawn, never "frozen footage";
    from studio.renderdoctor import held_map                    # (War Tech round 2: a held shot shows its owner's picture)
    win = shot_windows(plan, reg, held_map(slug))               # a still / card holding in its own shot is design (both: the doctor's rule)
    foot = [(w["start"], w["end"], w["id"]) for w in win if w["video"]]
    q = qc(final, foot, win)
    _log(slug, f"JOINED {final} - {q['duration']} s, {q['codec']} {q['pix_fmt']}, short black flashes at {q['short_black_flashes'] or 'none'}, "
               f"black screens at {q['black_at'] or 'none'}, frozen at {q['frozen_at'] or 'none'}, frozen footage (clip ran out) {q['frozen_footage'] or 'none'}"
               + (f", stills / cards holding in their own shot (the design, not an issue) at {q['held_at']}" if q.get("held_at") else ""))
    if q["frozen_footage"]:
        where = {}
        for k in range(1, parts + 1):
            try:
                where.update({s["id"]: k for s in json.load(open(os.path.join(f"{proj}_p{k}", "plan.json"), encoding="utf-8"))["shots"]})
            except (OSError, ValueError, KeyError):
                pass
        pk = sorted({where[sid] for _, sid in q["frozen_footage"] if sid in where})
        print("[qc] FROZEN FOOTAGE - replace these shots (rushes place / review fill), then render only their parts: "
              f"python -m studio.render_parts {slug}" + (f" --only {','.join(map(str, pk))}" if pk else "") + " -",
              ", ".join(f"shot {sid} at {t}s" for t, sid in q["frozen_footage"]))
    bad = q["short_black_flashes"] or q["black_at"] or q["frozen_at"] or q["frozen_footage"] or q["codec"] != "h264" or q["pix_fmt"] != "yuv420p"
    if bad and doctor and not os.environ.get("RONA_NO_DOCTOR"):   # the render doctor: why (part join / one shot / memory) + the fix
        from studio import renderdoctor
        progress.set(slug, "qc", 60, "render doctor: finding and fixing black / frozen frames")
        rep = renderdoctor.fix(slug)
        _log(slug, renderdoctor.summary(rep))
        bad = bool(rep["issues"])
    progress.set(slug, "qc", 90 if bad else 100, "issues found - see render.log" if bad else f"clean - {q['duration']} s video ready")
    try:                                                # (2026-11-23) the card gate's stamp: this final as checked, so Post on YouTube /
        from studio import cardgate as CG               # app.status done know it once the part folders are cleared; the shots held
        gv = CG.stamp(slug, final)                      # (no footage: the picture next to them stays on) go to render.log
        for w_ in gv["warn"]:
            _log(slug, f"[cards] WARN {w_}")
    except Exception as e:                              # noqa: BLE001 - never what fails a render
        print(f"[cards] the card gate's stamp was not written ({e.__class__.__name__}: {e})", flush=True)
    try:                                                # (2026-12-06) CREDITS.md: every source with its licence, the ones with no free
        from studio import footage as FP                # licence first with their times (studio/footage.py write_credits; the page's
        if FP.console_credits_on() and os.path.isfile(os.path.join(proj, "sources.json")):     # s_join writes the same file); a file
            ln = FP.write_credits(slug, os.path.dirname(proj))["line"]                         # written by hand is kept.
            if ln:                                                                             # Off: RONA_CONSOLE_CREDITS=0
                _log(slug, ln)
    except Exception as e:                              # noqa: BLE001 - never what fails a render
        print(f"[credits] CREDITS.md was not written ({e.__class__.__name__}: {e}) - the video is joined as usual", flush=True)
    try:                                                # Smart finder: the shots the review kept go into the member's library - its
        from studio import smartlib                     # own process (projects/<slug>/smartlib.log): the console render, the
        smartlib.after_join(slug, proj)                 # assembly line and the cloud join all end here
    except Exception:                                   # noqa: BLE001 - never what fails a render
        pass
    return True


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "--join":                                 # the page pipeline's join (app/jobs.py): --join <concat list> <out.mp4>
        try:
            join_parts(a[1], a[2])
        except (subprocess.CalledProcessError, RuntimeError, OSError) as e:
            sys.exit(f"[join] FAILED: {e} {getattr(e, 'stderr', '') or ''}".strip())
        sys.exit(0)
    if "--detach" in a:                                  # (member report 2026-11-11: a Claude background task dies with its session)
        from studio import detach
        busy = other_render(a[0])                        # (as fetch --detach refuses a project another fetch holds)
        if busy:
            sys.exit(f"[render] STOPPED: {busy}")
        detach.relaunch(a[0], "studio.render_parts", a, "render_parts", root=ROOT)
        sys.exit(0)
    get = lambda k: a[a.index(k) + 1] if k in a else None
    from studio import detach
    with detach.ending("studio.render_parts"):           # 2026-11-15 (bug mwfjey50): a --detach render ends right after it
        run(a[0], int(get("--parts")) if get("--parts") else None, int(get("--jobs")) if get("--jobs") else None,
            [int(x) for x in get("--only").split(",")] if get("--only") else None)
