# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Video encoder choice for clip cutting: the graphics card's own H.264 encoder when this PC has one (much faster, and the processor
stays free for the downloads and the picture checks) - NVIDIA NVENC by default; AMD AMF / Intel Quick Sync (QSV) ONLY when the
member opted in (RONA_HWENC=amf / qsv) AND that encoder passed the soak test on this PC's current graphics driver
(tools/gpu_setup.py soak amf|qsv, kept in .hwenc_soak.json); libx264 on the processor otherwise.
Overheat Ship A, 2026-11-12: two members' PCs ran much hotter after the 11-11 update and one blue-screened 3-4 times; the only new
graphics-driver workload was 11-11's AMD / Intel encoding of every clip cut, subject-film take, render part and 3D capture - never
soak-tested, re-armed by every crash reboot (the probe cache is per boot). So AMF / QSV are off by default again (the pre-11-11
behaviour: NVENC or the processor), NVENC failing falls to the PROCESSOR (never to an Intel chip next to it by itself), a card that
fails inside a render is switched off (render_failed) like a failed cut, and the switches below are read from .env first, then the
environment, at every step (netproxy._get) - they were environment-only, and a studio restart kept its first environment.
ENC.v() -> encoder args;  ENC.run(cmd) -> subprocess.run that falls back to libx264 if the card's encoder fails (busy / old driver)
or gives no answer within the job's time limit (stuck: the caller's timeout=, else one from the job's length - never forever).
ENC.hw() -> "nvenc" | "amf" | "qsv" | None (the processor);  ENC.hw_args(name) -> that encoder's args;  ENC.nvenc() -> NVENC
usable (old callers);  ENC.held(cmd) / ENC.cpu_cmd(cmd) -> which card encoder's args block a command holds / the same command on
libx264 (the fallbacks);  ENC.on(name) -> not switched off in this process;  ENC.named(name, err) -> ffmpeg's errors name it.
ENC.hwdec() -> ["-hwaccel", "cuda"] when NVDEC decoding works (bit-identical frames, far less CPU), else [] - NVIDIA only.
ENC.render_gpu() -> a HyperFrames render may get --gpu;  ENC.render_failed(log) -> a render's card failed: switched off.
ENC.soaked(name) / soak_record(name) / soak_save(name, rec) -> the kept soak test of AMF / QSV;  ENC.switches() -> the set switches.
Set RONA_NO_NVENC=1 to force the CPU encoder (no card encoder at all), RONA_HWENC=qsv (amf / nvenc / cpu, or a list: nvenc,qsv) to try
only those, in that order (each one is still tested first; amf / qsv only with a passed soak test for this driver, else skipped
with one plain line naming the test), RONA_NO_HWDEC=1 to force CPU decoding - in .env or the environment (.env wins).
The test results are cached in %TEMP%/rona_gpu_probe.json (per boot + ffmpeg build + card driver, one entry per encoder), so a loaded PC no
longer falls back to the CPU silently, and a PC without a card encoder does not pay for the tests in every process:
 - a working encoder is trusted for 2 h, and forgotten at once when a real job on it fails and a re-test fails too (laptops
   that switch their NVIDIA GPU off: ASUS Eco / Auto mode on battery, Lenovo hybrid mode), or when a job on it runs past its
   time limit (a stuck driver: no re-test - the tiny test can pass while real jobs hang; tested again after 10 min);
 - "not here" (ffmpeg built without it, no such card or driver, a card without an H.264 encoder, options this FFmpeg refuses)
   is final for the boot, tested once, no retry;
 - "driver there but no GPU" (NVIDIA switched off, an AMD driver that finds no AMD card) is re-tested after 1 h, without the retry;
 - anything else (a timeout, a busy encoder) gets one retry and is re-tested after 10 min.
 - a card that failed inside a render (render_failed) is off for 1 h, without a re-test (like a stuck one) - NVENC's own named
   error excepted: re-tested once like a failed cut (a busy GeForce at its session cap is no broken card).
A PC never tests AMD / Intel unless the member opted in. macOS has none of them (no VideoToolbox here): no test runs there."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, subprocess, sys, tempfile, threading, time

X264 = ["-c:v", "libx264", "-crf", "18", "-preset", "fast"]
NV = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-pix_fmt", "yuv420p"]
# member report 2026-11-11: a Radeon RX 9000 PC cut every clip on the processor (the card at 1-2 % in Task Manager) - AMD and
# Intel cards cut clips too now, at NVENC's quality: a constant QP 15 (I-frames 13), no B-frames. Measured that day with Quick Sync
# on 3 real YouTube 1080p30 windows of 8 s (fetch's own command; SSIM / PSNR against the window, the average of the 3):
#   NVENC cq 19 (really P-frames at QP ~14, B ~17)   0.99693 / 53.2 dB   10.4 MB   1.6-2.3 s,  4 s of processor time
#   Quick Sync QP 15, no B-frames                     0.99691 / 53.6 dB   16.2 MB   2.7-3.5 s,  6 s
#   libx264 crf 18 veryfast (fetch without a card)    0.99567 / 50.3 dB    5.7 MB   2.7-5.8 s, 27 s
# Quick Sync's B-frames and its own quality mode (ICQ) came out worse. AMF could not run on that PC: the same QPs (a QP is the H.264
# quantizer itself, one scale for every encoder). Only options every FFmpeg since 4.x has, and each card's test runs these exact
# args (_TESTS); many AMD cards have no H.264 B-frames anyway.
AMF = ["-c:v", "h264_amf", "-quality", "balanced", "-rc", "cqp", "-qp_i", "13", "-qp_p", "15", "-bf", "0", "-pix_fmt", "yuv420p"]
# Quick Sync only takes nv12 (the same 4:2:0 picture as yuv420p; a later "-pix_fmt yuv420p" - fetch adds one - becomes nv12)
QSV = ["-c:v", "h264_qsv", "-preset", "medium", "-q:v", "15", "-i_qfactor", "1", "-i_qoffset", "-2", "-bf", "0", "-pix_fmt", "nv12"]
HW = {"nvenc": NV, "amf": AMF, "qsv": QSV}               # the card encoders, in the order they are tried
NAMES = {"nvenc": "NVIDIA NVENC", "amf": "AMD AMF", "qsv": "Intel Quick Sync"}
_ok = None                       # NVENC usable (kept for old callers that read it)
_HW = {}                         # AMD AMF / Intel Quick Sync usable in this process (NVENC: _ok)
_dec = None                      # NVDEC usable
_LOCK, _DLOCK = threading.Lock(), threading.Lock()     # NVENC / NVDEC probes (a hung NVENC test no longer blocks NVDEC callers)
_LOCKS = {"nvenc": _LOCK, "amf": threading.Lock(), "qsv": threading.Lock()}   # one per card encoder: a hung test blocks only its own
_CACHE = os.path.join(tempfile.gettempdir(), "rona_gpu_probe.json")
_POS_TTL = 7200                  # a working GPU is re-tested after 2 h
_NEG_TTL = 600                   # a failed probe for an unknown reason (busy encoder / CPU at 100 %): re-tested after 10 min
_NODEV_TTL = 3600                # the card's driver present but no card answering (switched off / removed): re-tested after 1 h
_NEVER_TTL = 3 * 86400           # "not here" (also bounded by the boot + ffmpeg check of the cache)
_RENDER_TTL = 3600               # a card that failed inside a render (render_failed): re-tested after 1 h (overheat Ship A, 2026-11-12)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the soak tests of AMD AMF / Intel Quick Sync (tools/gpu_setup.py soak): KEPT next to the tool, never in %TEMP% - unlike the per-boot
# probe cache it survives the reboot after a crash (overheat Ship A, 2026-11-12: a crash reboot re-armed the card every time)
SOAK = os.path.join(ROOT, ".hwenc_soak.json")
# the PC switches members set (.env or a Windows user variable): read through netproxy._get at every step, printed where set
SWITCHES = ("RONA_HWENC", "RONA_NO_NVENC", "RONA_NO_HWDEC", "RONA_GATE_DEVICE", "RONA_TRANSCRIBE_DEVICE", "RONA_RENDER_WORKERS",
            "RONA_NO_SUBJECT_FILMS")
_TIMEOUT = float(os.environ.get("RONA_NVENC_PROBE_TIMEOUT", "30"))
_MAC = sys.platform == "darwin"
_RETEST = {}                     # when a GPU re-test after a failed job last PASSED (a job can fail for its own reasons too)
# ffmpeg's own words for "this will not work on this PC / this ffmpeg" (checked first) and "no GPU right now"
_NEVER = ("unknown encoder", "encoder not found", "unrecognized hwaccel", "cannot load nvcuda", "cannot load libcuda",
          "cannot load libnvidia-encode", "cannot load nvencodeapi", "no nvenc capable devices", "unsupported device",
          "driver does not support the required nvenc api")
_NODEV = ("cuda_error_no_device", "no cuda-capable device")     # not "device creation failed": VRAM full says that too
# 2026-10-31: on Rona's PC NVENC was off with no word - FFmpeg 9.0.2 (NVENC API 13.1) on NVIDIA driver 576.52 (API 13.0):
# "Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0" / "The minimum required Nvidia driver for
# nvenc is 610.00 or newer". Still "never" (the CPU cuts, as before) - only said now, once per process, in plain words
_OLD_DRIVER = ("driver does not support the required nvenc api", "minimum required nvidia driver")
# AMD and Intel are tested with the exact args of their real jobs: an option this FFmpeg does not have, or refuses, is "not here" too
_BAD_OPT = ("unrecognized option", "option not found", "error setting option", "unable to parse option value")
# AMD, "not on this PC / in this FFmpeg": no AMD driver (FFmpeg 9.0.2 on the owner's PC without AMD, 2026-11-11: "DLL amfrt64.dll
# failed to open" + "Failed to create  hardware device context (AMF)"), a card without an H.264 encoder ("CreateComponent(
# AMFVideoEncoderVCE_AVC) failed"). The AMD driver there but no AMD card answering = "nodev" (re-tested after 1 h): "AMF failed to
# initialise on D3D11" / "AMF via Vulkan is not supported on the given device", and FFmpeg 7.1+'s device context line
_AMF_NEVER = ("unknown encoder", "encoder not found", "amfrt64.dll failed to open", "amfrt32.dll failed to open",
              "libamfrt64.so.1 failed to open", "createcomponent(amfvideoencoder") + _BAD_OPT
_AMF_NODEV = ("hardware device context (amf)", "amf failed to initialise", "amf via vulkan is not supported")
# Intel: no Intel GPU / driver (FFmpeg 6+ with oneVPL: "Error creating a MFX session: -9." / "No valid implementations"; before:
# "Error initializing an (internal) MFX session: unsupported (-3)"), a GPU that refuses these settings ("Selected ratecontrol mode
# is unsupported", "Current pixel format is unsupported", "some encoding parameters are not supported by the QSV runtime")
_QSV_NEVER = ("unknown encoder", "encoder not found", "error creating a mfx session", "error creating a mfx loader",
              "no valid implementations", "error initializing an internal mfx session", "error initializing an mfx session",
              "ratecontrol mode is unsupported", "codec type is unsupported", "pixel format is unsupported",
              "encoding parameters are not supported") + _BAD_OPT
_WORDS = {"nvenc": (_NEVER, _NODEV), "amf": (_AMF_NEVER, _AMF_NODEV), "qsv": (_QSV_NEVER, ())}


def _hint(err):
    """'' or the member-facing reason NVENC is off, from the probe's stderr - only for a reason the member can fix (an NVIDIA
    driver older than this FFmpeg needs); a PC without an NVIDIA card is never told anything"""
    e = (err or "").lower()
    if not any(w in e for w in _OLD_DRIVER):
        return ""
    m = re.search(r"minimum required nvidia driver for nvenc is ([\d.]+)", e)
    need = f" (it needs driver {m.group(1).split('.')[0]} or newer)" if m else ""
    return ("[enc] the graphics card can't cut clips: its NVIDIA driver is too old for this FFmpeg" + need + " - updating the "
            "NVIDIA driver (or an FFmpeg build made for older drivers) makes every footage cut several seconds faster. "
            "Until then clips are cut without the NVIDIA card, as before")


def _why(err, name="nvenc"):
    """classify a failed probe of card encoder `name` from ffmpeg's stderr: 'never' / 'nodev' / 'other'"""
    e = (err or "").lower()
    never, nodev = _WORDS.get(name, _WORDS["nvenc"])
    if any(w in e for w in never):
        return "never"
    if any(w in e for w in nodev):
        return "nodev"
    return "other"


_BOOT = []


def _boot_id():
    """seconds-since-epoch of the last boot, rounded (same value for every process until a reboot); worked out once per process"""
    if _BOOT:
        return _BOOT[0]
    b = None
    try:
        if sys.platform == "win32":
            import ctypes
            k = ctypes.windll.kernel32; k.GetTickCount64.restype = ctypes.c_ulonglong
            b = int(round((time.time() - k.GetTickCount64() / 1000.0) / 120.0)) * 120
        elif _MAC:
            sc = "/usr/sbin/sysctl" if os.path.exists("/usr/sbin/sysctl") else "sysctl"     # launchers may leave /usr/sbin off PATH
            o = subprocess.run([sc, "-n", "kern.boottime"], capture_output=True, text=True, errors="replace", timeout=5).stdout
            b = int(o.split("sec =")[1].split(",")[0])
        else:
            for line in open("/proc/stat"):
                if line.startswith("btime"):
                    b = int(line.split()[1])
                    break
    except Exception:
        b = None
    _BOOT.append(b)
    return b


_FFID = []


def ffmpeg_exe(name="ffmpeg"):
    """the ffmpeg (or ffprobe) this PC runs: PATH first, else the WinGet folder on Windows (setup.ps1 installs it there; a console
    or a studio started before PATH was refreshed does not see it yet - app.jobs.env() adds the same folder for the page's jobs,
    review._ff() looks there too); the bare name when neither has it"""
    p = shutil.which(name)
    if p:
        return p
    if os.name == "nt":
        import glob
        hits = glob.glob(os.path.expandvars(rf"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg*\bin\{name}.exe"))
        if hits:
            return hits[0]                                   # the first one, like app.jobs.env() puts them on PATH
    return name


def ffmpeg_id():
    """which ffmpeg build this PC runs (path + mtime, ffmpeg_exe()), worked out once per process: a new ffmpeg invalidates the
    probe cache (and clean_cuts' scan cache)"""
    if not _FFID:
        p = ffmpeg_exe()
        try:
            _FFID.append(f"{p}|{os.path.getmtime(p):.0f}")
        except OSError:
            _FFID.append(p)
    return _FFID[0]


_ffmpeg_id = ffmpeg_id           # old name

_DRV_LIBS = ("nvEncodeAPI64.dll", "amfrt64.dll")   # NVIDIA's / AMD's encode library in System32: a new driver = another file there
# + Intel's Quick Sync runtime there (overheat Ship A, 2026-11-12): a Quick Sync soak test is kept for the driver it ran on, so an
# Intel driver update must change this id too (it re-tests the probe cache once, as an NVIDIA / AMD update already did)
_DRV_LIBS += ("libmfxhw64.dll",)


def driver_id():
    """the card drivers' encode libraries (name, size, date of each one present): a driver installed WITHOUT a restart (NVIDIA's
    and AMD's installers need none) invalidates the probe cache too - an "NVENC off: driver too old" stayed until the next boot
    after the member updated the driver as the hint says (the builder PC, 2026-11-11: 596.08 -> 621.14, NVENC worked, the studio
    kept cutting on Quick Sync). Read on every cache read (2 stats): a long-running studio sees it too. Windows only ("" else)."""
    if sys.platform != "win32":
        return ""
    d = os.path.join(os.environ.get("SystemRoot") or "C:\\Windows", "System32")
    out = []
    for f in _DRV_LIBS:
        try:
            st = os.stat(os.path.join(d, f))
            out.append(f"{f}:{st.st_size}:{st.st_mtime:.0f}")
        except OSError:
            pass
    return "|".join(out)


def _read_cache():
    try:
        with open(_CACHE) as fh:
            d = json.load(fh)
        if d.get("boot") == _boot_id() and d.get("ffmpeg") == ffmpeg_id() and d.get("drv", "") == driver_id():
            return d
    except Exception:
        pass
    return {}


def _write_cache(**kv):
    d = _read_cache(); d.update(kv); d["boot"] = _boot_id(); d["ffmpeg"] = ffmpeg_id(); d["drv"] = driver_id()
    tmp = f"{_CACHE}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        for i in range(5):                   # Windows: the replace fails while another process is reading the file
            try:
                os.replace(tmp, _CACHE)
                break
            except OSError:
                time.sleep(0.05 * (i + 1))
    except Exception:
        pass
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)               # never leave the tmp file behind
        except OSError:
            pass


def _cached(name):
    """True / False from the probe cache, None = probe again"""
    e = _read_cache().get(name)
    if not isinstance(e, dict):
        return None
    age = time.time() - e.get("t", 0)
    if e.get("ok"):
        return True if age < _POS_TTL else None
    ttl = {"never": _NEVER_TTL, "nodev": _NODEV_TTL, "render": _RENDER_TTL}.get(e.get("why"), _NEG_TTL)
    return False if age < ttl else None


def _probe(cmd, tries=2, err=None):
    """run a tiny GPU test -> (ok, why). A clear "not here" / "no GPU" answer is final at once; a timeout or another error gets
    one more try (the first try on a loaded PC can time out). Worst case ~2 x 30 s. err (a list): gets the last stderr.
    The encoder the test names picks the words that mean "not here" (NVDEC's test names none: NVIDIA's words)"""
    name = next((n for n, a in HW.items() if a[1] in cmd), "nvenc")
    why = "other"
    for attempt in range(tries):
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=_TIMEOUT)
            if p.returncode == 0:
                return True, "ok"
            e = p.stderr.decode("utf-8", "replace")
            if err is not None:
                err[:] = [e]
            why = _why(e, name)
            if why != "other":
                return False, why
        except subprocess.TimeoutExpired:
            why = "timeout"
        except Exception:
            why = "other"
        if attempt + 1 < tries:
            time.sleep(1.5)
    return False, why


_NVENC_TEST = ["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=0.2:s=640x360", "-c:v", "h264_nvenc",
               "-f", "null", "-"]


def _test(args):
    """an AMD / Intel test: the EXACT args the real jobs use, on a tiny picture - an option this FFmpeg or driver refuses fails the
    test (-> the processor), never a real job (NVENC keeps its test from before)"""
    return ["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=0.2:s=640x360", *args, "-f", "null", "-"]


_TESTS = {"nvenc": _NVENC_TEST, "amf": _test(AMF), "qsv": _test(QSV)}


def _sw(name):
    """a PC switch's value, read NOW: the .env line first, then the environment (netproxy._get - stdlib only, no side effect at
    import, no import of enc: no cycle). Overheat Ship A, 2026-11-12: os.environ only - .env never reached these switches, and a
    studio restart starts the new studio with its FIRST environment (app/server.py _ENV0), so a member's RONA_HWENC=nvenc needed a
    Windows user variable and a PC restart"""
    try:
        from studio import netproxy
        return netproxy._get(name)
    except Exception:                                        # noqa: BLE001 - never stop a cut for a settings read
        return (os.environ.get(name) or "").strip()


def flag(name):
    """a yes / no switch (RONA_NO_NVENC, RONA_NO_HWDEC): set, and not 0 / false / no / off"""
    return _sw(name).lower() not in ("", "0", "false", "no", "off")


def switches():
    """[(name, value, where, note)] of the SWITCHES that are set ("where": ".env" / "environment"; note: an environment value the
    .env line hides) - gpu_setup check, preflight and app.status pc print them: a forgotten line keeps a path off, so it must show"""
    out = []
    for n in SWITCHES:
        try:
            from studio import netproxy
            v, w = netproxy._where(n)
        except Exception:                                    # noqa: BLE001
            v, w = (os.environ.get(n) or "").strip(), "environment"
        env = (os.environ.get(n) or "").strip()
        note = f"the environment's {n}={env} is ignored" if w == ".env" and env and env != v else ""
        if v or note:                                        # (an empty .env line hiding an environment value shows too)
            out.append((n, v, w, note))
    return out


def switches_line():
    """the set switches in one line ('none' when none is set)"""
    return ", ".join(f"{n}={v} ({w}" + (f"; {o}" if o else "") + ")" for n, v, w, o in switches()) or "none"


def soak_cmd(name="amf|qsv"):
    """the command that runs the soak test of card encoder `name`"""
    py = ".venv\\Scripts\\python.exe tools\\gpu_setup.py" if os.name == "nt" else ".venv/bin/python tools/gpu_setup.py"
    return f"{py} soak {name}"


def _soaks():
    try:
        with open(SOAK, encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def soak_record(name):
    """the kept soak test of card encoder `name` ({} = never run): ok, drv (driver_id() it ran on), minutes, rounds, cuts, renders,
    cut_s / render_s timings (min, median, max), why (a fail), at / when, resets_checked, qsv_here (an AMD soak: Quick Sync answers
    on this PC too) / amf_here (a Quick Sync soak: AMF answers too - the renderer falls to it)"""
    e = _soaks().get(name)
    return e if isinstance(e, dict) else {}


def soak_save(name, rec):
    """keep the soak test of card encoder `name` (the last one replaces the one before: a fail after a pass voids the opt-in)"""
    d = _soaks()
    d[name] = rec
    tmp = f"{SOAK}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    os.replace(tmp, SOAK)


def soaked(name):
    """card encoder `name` passed its soak test on THIS PC's CURRENT graphics driver (driver_id(): a driver change voids it). NVENC
    needs none (its encoder ran every clip cut since 10-21 without a crash report)"""
    if name == "nvenc":
        return True
    e = soak_record(name)
    return bool(e.get("ok")) and e.get("drv") == driver_id()


_UNSOAKED = set()                # card encoders named by RONA_HWENC without a passed soak test: said once per process


def _say_unsoaked(name):
    if name in _UNSOAKED:
        return
    _UNSOAKED.add(name)
    e = soak_record(name)
    why = ("its soak test passed on an older graphics driver (the driver changed since)" if e.get("ok") else
           f"its soak test failed ({e.get('why') or '?'})" if e else "no soak test has passed for it on this PC")
    print(f"[enc] RONA_HWENC names {NAMES[name]}, but {why} - so it is not used: AMD / Intel video encoding is off unless its soak "
          f"test passed (since 2026-11-12, after blue screens on some PCs). To turn it on, run the test: {soak_cmd(name)}",
          file=sys.stderr, flush=True)                       # stderr: never mixed into a tool's own stdout answer


def order():
    """the card encoders this process may use, in the order they are tried ([] = the processor only): NVENC alone by default (the
    pre-11-11 behaviour - overheat Ship A, 2026-11-12); RONA_NO_NVENC=1 = none; RONA_HWENC=qsv / nvenc,amf / cpu = only those, in that
    order, an AMD / Intel one only with a passed soak test for this driver (soaked; else skipped and said once); a Mac: none.
    Read from .env / the environment at every call (_sw)"""
    if flag("RONA_NO_NVENC") or _MAC:
        return []
    want = [w.strip() for w in _sw("RONA_HWENC").lower().split(",") if w.strip()]
    if not want:
        return ["nvenc"]                                     # S2 too: NVENC failing = the processor, never an Intel chip next to it
    out = []
    for w in want:
        if w == "cpu":
            break
        if w in HW and w not in out:
            if soaked(w):
                out.append(w)
            else:
                _say_unsoaked(w)
    return out


def nvenc():
    global _ok
    if "nvenc" not in order():                               # RONA_NO_NVENC=1, RONA_HWENC without nvenc, a Mac
        return False
    if _ok is None:
        with _LOCK:
            if _ok is None:
                c = _cached("nvenc")
                if c is None:
                    err = []
                    c, why = _probe(_NVENC_TEST, err=err)
                    _write_cache(nvenc={"ok": c, "t": time.time(), "why": why, "hint": "" if c else _hint(err[0] if err else "")})
                elif not c:
                    _old_hint()
                _ok = c
                if not c:
                    _say_hint()
    return _ok


def _old_hint():
    """a cached 'NVENC off' from before the cache kept its reason (2026-10-31): ONE test run, only to learn the reason - the
    answer is not changed (still the CPU), and the reason is kept in the cache, so this runs once per boot + ffmpeg build"""
    e = _read_cache().get("nvenc")
    if not isinstance(e, dict) or "hint" in e or e.get("why") != "never":
        return
    err = []
    _probe(_NVENC_TEST, tries=1, err=err)
    _write_cache(nvenc={**e, "hint": _hint(err[0] if err else "")})


_SAID = []


def _say_hint():
    """why NVENC is off, said once per process - only when the member can fix it (an NVIDIA driver too old for this FFmpeg)"""
    h = (_read_cache().get("nvenc") or {}).get("hint")
    if h and not _SAID:
        _SAID.append(h)
        print(h, file=sys.stderr, flush=True)                # stderr: never mixed into a tool's own stdout answer


def on(name):
    """card encoder `name` not found broken in this process (by its test, a failed job's re-test or a stuck job) - one not tested
    yet counts as on"""
    return (_ok if name == "nvenc" else _HW.get(name)) is not False


def _off(name, why, hint=""):
    """card encoder `name` off from now on: in this process and in the shared cache (other processes: until that entry runs out)"""
    global _ok
    e = {"ok": False, "t": time.time(), "why": why}
    if name == "nvenc":
        _ok, e["hint"] = False, hint
    else:
        _HW[name] = False
    _write_cache(**{name: e})


def _say_off(name, what):
    nxt = hw()                                               # (another card encoder may take over: a laptop's Intel chip)
    print(f"[enc] {NAMES[name]} {what}: cutting on " + (NAMES[nxt] if nxt else "the CPU (libx264)") + " from now on", flush=True)


def _failed(name):
    """a real job on card encoder `name` just failed and its libx264 redo worked (or a stream cut on it got no frame at all): test
    that encoder once more; if that fails too the card is gone (switched off, driver reset) - remember it here and in the shared
    cache, so later cuts no longer try it first"""
    with _LOCKS[name]:
        if not (_ok if name == "nvenc" else _HW.get(name)) or time.time() - _RETEST.get(name, 0) < 300:
            return
        err = []
        c, why = _probe(_TESTS[name], tries=1, err=err)
        _RETEST[name] = time.time() if c else 0
        if c:
            return
        _off(name, why, _hint(err[0] if err else "") if name == "nvenc" else "")
    _say_off(name, "stopped working on this PC")


def _stuck(name, secs):
    """a job on card encoder `name` gave no answer within its time limit (secs): the card's encoder is stuck (a card cuts a clip in
    seconds) - off at once, WITHOUT a re-test: a stuck driver can pass the tiny test while every real job hangs (2026-11-11 review:
    a hung Quick Sync made each later clip wait for the full limit and fail). Cached as a timeout: tested again after 10 min"""
    with _LOCKS[name]:
        if not on(name):
            return                                           # (another job found it first: said once)
        _off(name, "timeout")
    _say_off(name, f"gave no answer for {secs:.0f} s (stuck)")


def render_failed(log=""):
    """a HyperFrames render with --gpu failed BECAUSE of the card's encoder (render_parts.gpu_failed said so): the card it used is
    switched off like a failed cut's - here and in the shared cache - so the later parts, renders and cuts no longer go to it
    (overheat Ship A, 2026-11-12: only that part was rendered again without --gpu, and the next part gave the card the same work).
    Switched off: every card encoder the log names (FFmpeg's error lines carry h264_nvenc / h264_amf / h264_qsv) - or, when it names
    none (a stuck card's log), the one --gpu was given for (hw(): HyperFrames picks its card itself), so a failing Quick Sync part
    never switches off a working NVENC (review 2026-11-12). No re-test: a card that fails a long encode can pass the tiny test (the
    stuck-driver lesson); cached as "render", tested again after 1 h. EXCEPT NVENC's own named error (not stuck): re-tested once like
    a failed cut, off only when that test fails too (overheat Ship A review, 2026-11-12: "OpenEncodeSessionEx failed: out of memory
    (10)" = the GeForce session cap / full VRAM while cuts run beside 3 parts - transient; switching NVENC off for 1 h put every
    NVIDIA PC's cuts and renders on the processor = more heat, where main only redid that part). -> the names switched off here"""
    log = log or ""
    named = [n for n, a in HW.items() if a[1] in log]
    stuck = any(w in log for w in ("without consuming a frame", "exceeding ffmpegEncodeTimeout"))   # HyperFrames' stuck words
    names = list(named)
    try:
        h = hw()
    except Exception:                                        # noqa: BLE001
        h = None
    if h and not names:
        names.append(h)
    done = []
    for n in names:
        if n == "nvenc" and n in named and not stuck:         # (AMF / Quick Sync keep the strict rule: the opt-in crash suspects)
            _failed(n)                                       # re-test once: off (and said) only when the test fails too
            continue
        with _LOCKS[n]:
            if not on(n):
                continue                                     # (already off here: said once)
            _off(n, "render")
        done.append(n)
    if done:
        nxt = hw()
        print(f"[enc] {' + '.join(NAMES[n] for n in done)} failed inside a render: switched off - "
              + (f"cutting on {NAMES[nxt]}" if nxt else "clip cuts and renders use the processor (libx264)")
              + " from now on (tested again after 1 h)", flush=True)
    return done


_HF_ORDER = ("nvenc", "qsv", "amf")   # HyperFrames' own probe order (node_modules/hyperframes/dist/cli.js GPU_ENCODER_CANDIDATES)


def _hf_off(name):
    """card encoder `name` switched off after a REAL failure - inside a render (render_failed) or a stuck job (_stuck / a timeout) -
    and still within that time: HyperFrames' own 1-frame test can still pass on it (the stuck-driver lesson), so --gpu would give it
    the same work again. A card that is simply not here, or failed its own test, does not count: HyperFrames' test fails on it too"""
    e = _read_cache().get(name)
    return isinstance(e, dict) and e.get("why") in ("render", "timeout") and _cached(name) is False


def render_gpu():
    """a HyperFrames render (render_parts, shorts, stickman, textfx) gets --gpu: when the clips are cut on a card (hw()) AND
    HyperFrames cannot fall to a card enc would not use. HyperFrames does NOT take enc's pick: it tests NVENC, Quick Sync, AMF ITSELF
    (2 s each, in every part) and takes the first that answers, in that order (overheat Ship A, 2026-11-12 + its review):
     - a card it tries BEFORE hw()'s pick that was switched off after a real failure (_hf_off) -> no --gpu (it would win again);
     - AMF: only when Quick Sync is opted in too, or AMF's soak found no Quick Sync here (qsv_here False) - else HF picks the Intel chip;
     - Quick Sync: only when AMF is opted in too (and not switched off), or Quick Sync's soak found no AMD card (amf_here False) - a
       busy Quick Sync misses its 2 s (4 of 9 renders on 11-11) and HF falls to the unsoaked AMD card; an older record without
       amf_here = no --gpu (the safe side);
     - NVENC: tested FRESH first (not the cached 'ok', ~0.3 s): a GPU switched off / reset / at its session cap since the cache
       said ok would make HF encode the part on an unsoaked Intel / AMD chip - this render on the processor instead. NVIDIA is
       otherwise as before 11-11: HF's own 2-s test can still, rarely, give a part to the Intel chip when NVENC misses it in
       the seconds after this test (closing that = hiding unsoaked encoders from HF: Ship B)"""
    h = hw()
    if not h:
        return False
    if any(_hf_off(n) for n in _HF_ORDER[:_HF_ORDER.index(h)]):
        return False
    if h == "nvenc":
        if _probe(_NVENC_TEST, tries=1)[0]:
            return True
        print("[enc] NVIDIA NVENC did not answer its test just now: this render encodes on the processor (the renderer would "
              "otherwise pick another graphics chip by itself)", file=sys.stderr, flush=True)
        return False
    if h == "amf":
        return "qsv" in order() or soak_record("amf").get("qsv_here") is False
    return ("amf" in order() and not _hf_off("amf")) or soak_record("qsv").get("amf_here") is False


def _nvenc_failed():                                         # old name
    _failed("nvenc")


def usable(name):
    """card encoder `name` ("nvenc" / "amf" / "qsv") works on this PC: tested once, the answer cached like NVENC's"""
    if name == "nvenc":
        return nvenc()
    if name not in order():
        return False
    if name not in _HW:
        with _LOCKS[name]:
            if name not in _HW:
                c = _cached(name)
                if c is None:
                    c, why = _probe(_TESTS[name])
                    _write_cache(**{name: {"ok": c, "t": time.time(), "why": why}})
                _HW[name] = bool(c)
    return _HW[name]


def hw():
    """the card encoder clip cuts use: "nvenc" | "amf" | "qsv" (the first in order() that works here), None = the processor.
    The others are only tested when the ones before them failed (an NVIDIA PC never tests AMD / Intel)"""
    for name in order():
        if usable(name):
            return name
    return None


def hw_args(name):
    """the encoder args of card encoder `name`, libx264's for None / an unknown name"""
    return list(HW.get(name) or X264)


def codec():
    """the ffmpeg encoder clip cuts use: h264_nvenc / h264_amf / h264_qsv / libx264"""
    return hw_args(hw())[1]


def held(cmd):
    """(card encoder, index) of the card encoder args block (HW) an ffmpeg command holds, (None, -1) when it holds none"""
    cmd = list(cmd)
    for name, args in HW.items():
        for i in range(len(cmd) - len(args) + 1):
            if cmd[i:i + len(args)] == args:
                return name, i
    return None, -1


def cpu_cmd(cmd):
    """the same ffmpeg command on libx264: its card encoder args block swapped for X264 (unchanged when it holds none)"""
    name, i = held(cmd)
    cmd = list(cmd)
    return cmd if name is None else cmd[:i] + X264 + cmd[i + len(HW[name]):]


def named(name, err):
    """ffmpeg's error text (str / bytes) names card encoder `name`: that encoder failed. FFmpeg puts the encoder's name on its error
    lines ("[h264_qsv @ ...]", "[vost#0:0/h264_amf @ ...]"), never on an input error (a refused or stalled stream)"""
    e = err.decode("utf-8", "replace") if isinstance(err, bytes) else str(err or "")
    return name in HW and HW[name][1] in e


def _limit(cmd):
    """the time limit of a card job whose caller gave none, from its length (the -t values it holds): 2 min + 10 s per second of
    video - a card makes a second of 1080p in well under 1 s, the decoding / filters on a busy processor in a few. None without a
    -t (its length unknown: no limit, as before)"""
    secs = []
    for a, b in zip(cmd, cmd[1:]):
        if a == "-t":
            try:
                secs.append(float(b))
            except ValueError:
                pass
    return 120 + 10 * sum(secs) if secs else None


def _hwdec_test(tries=2):
    if not shutil.which("ffmpeg"):
        return False, "never"
    tmp = os.path.join(tempfile.gettempdir(), f"rona_hwdec_probe_{os.getpid()}_{threading.get_ident()}.mp4")
    try:
        if subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=0.4:s=320x240",
                           "-c:v", "libx264", "-preset", "ultrafast", tmp], capture_output=True, timeout=_TIMEOUT).returncode != 0:
            return False, "other"
        return _probe(["ffmpeg", "-hide_banner", "-v", "error", "-hwaccel", "cuda", "-i", tmp, "-f", "null", "-"], tries)
    except Exception:
        return False, "other"
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def hwdec():
    """decoder args for analysis passes (scene scores, histograms): NVDEC output is bit-identical to the CPU decoder, and
    ffmpeg itself falls back to software for codecs the card can't decode. NVIDIA only, on purpose: clean_cuts needs those
    bit-identical frames (no AMD / Intel decoder here)."""
    global _dec
    if flag("RONA_NO_HWDEC") or _MAC:                         # .env or the environment, read at every call (overheat Ship A)
        return []
    if _dec is None:
        with _DLOCK:
            if _dec is None:
                c = _cached("hwdec")
                if c is None:
                    c, why = _hwdec_test()
                    _write_cache(hwdec={"ok": bool(c), "t": time.time(), "why": why})
                _dec = bool(c)
    return ["-hwaccel", "cuda"] if _dec else []


def hwdec_failed():
    """a real NVDEC decode just failed and its CPU redo worked (clean_cuts): test NVDEC once more; if that fails too, decode on
    the CPU from now on (this process and the shared cache)"""
    global _dec
    with _DLOCK:
        if not _dec or time.time() - _RETEST.get("hwdec", 0) < 300:
            return
        c, why = _hwdec_test(tries=1)
        _RETEST["hwdec"] = time.time() if c else 0
        if not c:
            _dec = False
            _write_cache(hwdec={"ok": False, "t": time.time(), "why": why})
            print("[enc] NVDEC stopped working on this PC: decoding on the CPU from now on", flush=True)


def v():
    """the encoder args clip cuts use: the card encoder hw() picked, else libx264"""
    return hw_args(hw())


def run(cmd, **kw):
    """subprocess.run(cmd, **kw) -> CalledProcessError on a failure (check= is ignored). A job on a card encoder (its HW args block
    in cmd) that fails, or gives no answer within its time limit (the caller's timeout=, else _limit's), is redone once on libx264
    - with the caller's own limit (none = none)"""
    kw.pop("check", None)
    name = held(cmd)[0]
    if name and not on(name):                                # switched off since the command was made (a cut queued before a
        cmd, name = cpu_cmd(cmd), None                       # failed or stuck job): the CPU at once, no wait on that card
    try:
        p = subprocess.run(cmd, **dict(kw, timeout=kw.get("timeout") or (_limit(cmd) if name else None)))
    except subprocess.TimeoutExpired as e:
        if not name:
            raise
        _stuck(name, e.timeout or 0)                         # the card's encoder hangs: off now (fetch, rushes, clean_cuts ...)
        p = None
    if name and (p is None or p.returncode != 0):            # the card's encoder busy (session limit), unavailable or stuck: redo
        stuck, cmd = p is None, cpu_cmd(cmd)                 # on the CPU
        p = subprocess.run(cmd, **kw)
        if p.returncode == 0 and not stuck:
            _failed(name)                                    # the card itself gone? then stop trying it first every time
    if p.returncode != 0:                                    # stderr kept when captured (fetch tells a stalled stream apart)
        raise subprocess.CalledProcessError(p.returncode, cmd, p.stdout, p.stderr)
    return p


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    t = time.time(); h = hw()
    print("clip cutter:", NAMES[h] if h else "the CPU (libx264)", "| NVENC:", nvenc(), "| NVDEC:", bool(hwdec()),
          f"({time.time() - t:.2f} s)", "| cache:", _CACHE)
    print("switches set:", switches_line(), "| soak tests:", ", ".join(
        f"{NAMES[n]} {'passed' if soaked(n) else 'passed on another driver' if e.get('ok') else 'FAILED'} ({e.get('when') or '?'})"
        for n, e in ((n, soak_record(n)) for n in ("amf", "qsv")) if e) or "none")
