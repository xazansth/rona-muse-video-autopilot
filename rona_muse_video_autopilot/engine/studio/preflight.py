# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Fail early, with a clear message, instead of hours into a job. Returns (errors, warnings)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, os, re, shutil, subprocess, sys, time

VCREDIST = ("winget install --id Microsoft.VCRedist.2015+.x64 -e --accept-package-agreements --accept-source-agreements")
_TORCH_OK = False
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TORCH_INFO = None                                      # (version, CUDA on, a GPU kernel runs) from the load check below
_NV = None                                              # the NVIDIA card's name ("" = none), asked once
_NVDRV = ""                                             # its driver version ("" = unknown)


_TORCH_PROBE = ("import torch\nok = torch.cuda.is_available()\nk = False\nif ok:\n    try:\n"
                "        k = float((torch.ones(64, device='cuda') * 2).sum().item()) == 128.0\n    except Exception:\n"
                "        k = False\nprint(torch.__version__, ok, k)")
ENSURE = (".venv\\Scripts\\python.exe tools\\gpu_setup.py ensure" if os.name == "nt" else ".venv/bin/python tools/gpu_setup.py ensure")


_GS = []


def _gs():
    """tools/gpu_setup.py (its install lock, its stash test) - None when it cannot load"""
    if not _GS:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("rona_gpu_setup_pf", os.path.join(_ROOT, "tools", "gpu_setup.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _GS.append(m)
        except Exception:                               # noqa: BLE001
            _GS.append(None)
    return _GS[0]


def _installing():
    """a PyTorch install / repair runs right now (tools/gpu_setup.py's install lock is held)"""
    g = _gs()
    try:
        return bool(g and os.path.exists(g.MARK) and g.install_busy())
    except Exception:                                   # noqa: BLE001
        return False


def _ilock(wait_s):
    """the install lock, held while this check loads PyTorch in its child (a studio binding / a step loading PyTorch holds it for
    seconds: waits up to wait_s) -> the held lock, or None (no GPU tool / not free in time: the check runs anyway)"""
    g = _gs()
    try:
        if g is None or not os.path.isdir(os.path.dirname(g.ILOCK)):
            return None
        L = g.OsLock(g.ILOCK, shared=True)              # (shared: video steps load PyTorch at the same time; never during an install)
        return L if L.acquire(wait_s) else None
    except Exception:                                   # noqa: BLE001
        return None


def _mark():
    try:
        import json
        with open(os.path.join(_ROOT, ".venv", "gpu_swap.json"), encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:                                   # noqa: BLE001
        return {}


def _swap_cut():
    """an install / repair that stopped half way: the GPU tool's marker or "broken" state, or pip's stash of OUR folders"""
    g = _gs()
    try:
        if os.path.exists(os.path.join(_ROOT, ".venv", "gpu_swap.json")) or _gpu_state().get("verdict") == "broken":
            return True
        if g is None:
            return False
        import sysconfig
        sp = sysconfig.get_paths()["purelib"]
        return any(g._stash_of_ours(os.path.basename(x)) for x in glob.glob(os.path.join(sp, "~*")))
    except Exception:                                   # noqa: BLE001
        return False


def torch_problem(timeout=240):
    """PyTorch must LOAD, not only be installed (a member, 2026-11-07: Windows 11 without an NVIDIA card - msvcp140.dll missing, the
    Visual C++ Redistributable was never installed: torch did not load, preflight said "no blocking problems", then the Video Reaper
    ran with "SigLIP unavailable" and found no style devices) -> the problem in plain words with its fix, or None (it loads / the
    check was too slow to judge)"""
    global _TORCH_OK, _TORCH_INFO
    if _TORCH_OK:                                       # (the page runs this before every job: once per studio is enough)
        return None
    if _installing():                                   # a GPU install / repair runs right now: never load a half-written PyTorch
        return ("PyTorch is being swapped for its GPU build right now (tools/gpu_setup.py) - wait 1-3 minutes, then run this check "
                "again; do not start another install")
    L = _ilock(30)                                      # (the check loads PyTorch: under the install lock, like every step)
    try:
        r = subprocess.run([sys.executable, "-c", _TORCH_PROBE], capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None                                     # a slow disk / an antivirus scanning the first import: no verdict
    except Exception as e:                              # noqa: BLE001
        return f"PyTorch could not be checked ({e})"
    finally:
        if L is not None:
            L.release()
    if r.returncode == 0:
        _TORCH_OK = True
        parts = (r.stdout or "").split()
        if len(parts) >= 3:
            _TORCH_INFO = (parts[0], parts[1] == "True", parts[2] == "True")
        return None
    last = (r.stderr.strip().splitlines() or ["?"])[-1][:200]
    if _installing():                                   # a GPU install / repair is running right now: never a second one
        return ("PyTorch is being swapped for its GPU build right now (tools/gpu_setup.py) - wait 1-3 minutes, then run this check "
                "again; do not start another install")
    dll = os.name == "nt" and re.search(r"dll|msvcp|vcruntime|WinError 126|WinError 193", r.stderr, re.I)
    if sys.platform != "darwin" and _swap_cut():        # a GPU swap that was cut off half way (Ctrl+C, a closed window, a power cut;
        g = _gs()                                       #  a Mac never swaps: its repair is the plain reinstall below)
        try:
            if g is not None and g.held():
                return (f"PyTorch does not load ({last}) - it is half-installed and another program still has it loaded (a video "
                        f"step in a terminal?): that step runs without picture checks / transcription - stop it, run {ENSURE} "
                        f"(it repairs PyTorch), then run that step again")
        except Exception:                               # noqa: BLE001
            pass
        m = _mark()
        base = m.get("base") or _gpu_state().get("base")
        try:
            capped = bool(g and int(m.get("repairs") or 0) >= g.MAX_REPAIRS and time.time() - float(m.get("t") or 0) < g.CAP_RESET_S)
            vis = g.vision_for(base) if g and base else None
            kept = bool(vis and g._find_wheels(os.path.join(g.WDIR, "cpu"), base, vis))
            cmd = g.repair_cmd(base) if g else ""
        except Exception:                               # noqa: BLE001
            capped, kept, cmd = False, False, ""
        if capped and cmd:
            return (f"PyTorch does not load ({last}) - the GPU tool repaired it {m.get('repairs')} times and it still does not load. "
                    f"Repair it by hand now: {cmd} - then run this check again"
                    + (f". The same error after that: the Microsoft Visual C++ Redistributable may be missing: {VCREDIST}" if dll else ""))
        return (f"PyTorch does not load ({last}) - a swap to its GPU build stopped half way. Repair it "
                + ("(offline, from the kept processor build)" if kept else "(it downloads the processor build once, ~0.7 GB)")
                + f": {ENSURE}")
    if dll:
        return (f"PyTorch does not load ({last}) - the Microsoft Visual C++ Redistributable is missing on this PC. Fix: {VCREDIST} "
                "- then run this check again (setup.ps1 installs it by itself now). Without it, transcribing, the picture checks "
                "(SigLIP) and the Video Reaper's style analysis do not work.")
    return f"PyTorch does not load ({last}) - reinstall it: .venv's python -m pip install --force-reinstall -r requirements.txt"


def nvidia_name():
    """the NVIDIA card's name, "" = none - asked once a process. nvidia-smi comes with the NVIDIA driver: on PATH, in System32 or
    (older drivers) in NVSMI; without one Windows' own list of display adapters still names the card, then marked "(no driver)"
    (2026-11-09: a card was never found when nvidia-smi was not on PATH, so nothing said its GPU sat idle)"""
    global _NV, _NVDRV
    if _NV is None:
        _NV = ""
        nowin = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        exe = shutil.which("nvidia-smi")
        if not exe and os.name == "nt":
            for c in (os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe"),
                      os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "NVIDIA Corporation", "NVSMI", "nvidia-smi.exe")):
                if os.path.exists(c):
                    exe = c
                    break
        if exe:
            try:
                p = subprocess.run([exe, "--query-gpu=name,driver_version", "--format=csv,noheader"], capture_output=True,
                                   text=True, errors="replace", timeout=20, creationflags=nowin)
                first = ((p.stdout or "").strip().splitlines() or [""])[0] if p.returncode == 0 else ""
                parts = [x.strip() for x in first.split(",")]
                _NV, _NVDRV = parts[0], (parts[1] if len(parts) > 1 else "")
            except Exception:                           # noqa: BLE001
                _NV = ""
        if not _NV and os.name == "nt" and _nv_pci():
            try:
                p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"],
                                   capture_output=True, text=True, errors="replace", timeout=60, creationflags=nowin)
                names = [l.strip() for l in (p.stdout or "").splitlines() if "nvidia" in l.lower()]
                _NV = names[0] + " (no driver)" if names else ""
            except Exception:                           # noqa: BLE001
                _NV = ""
    return _NV


def _nv_pci():
    """Windows has seen an NVIDIA device (PCI vendor 10DE) on this PC - one registry read, no child process (the PowerShell query
    below costs ~1 s in every process on PCs without NVIDIA). Enum keeps removed devices too, so PowerShell still confirms the
    card; unreadable = True (ask PowerShell, as before)"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\PCI") as k:
            return any(winreg.EnumKey(k, i).upper().startswith("VEN_10DE") for i in range(winreg.QueryInfoKey(k)[0]))
    except Exception:                                   # noqa: BLE001
        return True


def _gpu_state():
    try:
        import json
        with open(os.path.join(_ROOT, ".venv", "gpu_state.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                   # noqa: BLE001
        return {}


def gpu_problem():
    """an NVIDIA card that PyTorch does not use, or a GPU build that cannot run on it -> the warning with its fix, else None.
    Reads the GPU tool's kept verdict (.venv/gpu_state.json): a card too old stays quiet, a driver problem says so (and never
    sends Claude back to ensure until the driver changed). Claude acts on "GPU OFF:" / "GPU BROKEN:" by itself (members kept
    turning it on by hand): tools/gpu_setup.py ensure, in the background"""
    if not _TORCH_INFO:
        return None
    if _installing():
        return ("GPU INSTALLING: PyTorch's GPU build is being put in right now - wait for its GPU: line (1-3 minutes); do not start "
                "another install")
    ver, cuda = _TORCH_INFO[0], _TORCH_INFO[1]
    kernel = _TORCH_INFO[2] if len(_TORCH_INFO) > 2 else cuda
    if cuda and kernel:
        return None
    name = nvidia_name()
    st = _gpu_state()
    kept = (st.get("card") or "").replace(" (no driver)", "").strip()
    if kept and kept != (name or "").replace(" (no driver)", "").strip():
        st = {}                                         # (another card since that verdict: it says nothing about this one)
    failed_here = (st.get("verdict") == "off" and st.get("line") and st.get("torch") == ver
                   and (st.get("driver") or "") == (_NVDRV or "") and time.time() < float(st.get("retry_at") or 0))
    if cuda and not kernel and not failed_here:
        return (f"GPU BROKEN: the GPU build of PyTorch ({ver}) sees the NVIDIA card ({name or '?'}) but cannot run code on it - "
                f"transcription and the picture checks fall back to the processor. Fix it now, no need to ask: {ENSURE} (in the "
                f"background, never stop it: a build with no code for this card is replaced by one that runs on it - or, for a card "
                f"too old, the processor build goes back; any other failure: its last line says what stops the card)")
    if not name and not failed_here:
        return None
    if st.get("verdict") in ("too_old", "nocode", "unsupported") and st.get("torch") == ver:
        return None                                     # (ensure found that no GPU build runs on this card: the processor is right)
    if st.get("verdict") in ("driver", "no_driver") and st.get("torch") == ver and (st.get("driver") or "") == (_NVDRV or ""):
        return (f"GPU OFF (needs a driver update): {(st.get('line') or name).replace('GPU OFF (needs a driver update) - ', '')} - tell the member once, in plain words, to update the "
                f"NVIDIA driver (nvidia.com/drivers or the NVIDIA app) and restart the PC. Do NOT run ensure again until the driver "
                f"changed (it would only repeat this).")
    if st.get("verdict") == "off" and st.get("line") and st.get("torch") == ver and (st.get("driver") or "") == (_NVDRV or "") \
            and time.time() < float(st.get("retry_at") or 0):
        return (f"GPU OFF (failed here): {st['line'].replace('GPU OFF (failed here) - ', '')} - tell the member once, in plain "
                f"words, what stops their card and what fixes it (the line says; offer a bug report to Rona when it is nothing they "
                f"can fix). Do NOT run ensure again before that time unless they fixed the cause - then: {ENSURE} --force (a "
                f"check after that time says GPU OFF: and you run ensure as usual)")
    if name.endswith("(no driver)"):
        return (f"GPU OFF (needs a driver update): this PC has an NVIDIA card ({name[:-12]}) but no working NVIDIA driver - the "
                f"footage step's picture checks and the transcription run on the processor, several times slower. Tell the member to "
                f"install the latest driver (nvidia.com/drivers or the NVIDIA app) and restart the PC; then run {ENSURE}")
    if "+cu" in ver:
        return (f"GPU OFF (needs a driver update): the GPU build of PyTorch ({ver}) is installed but does not see the NVIDIA card "
                f"({name}) - tell the member to update the NVIDIA driver (nvidia.com/drivers) and restart the PC; then run {ENSURE}")
    return (f"GPU OFF: this PC has an NVIDIA card ({name}), but PyTorch is the processor build ({ver}) - the footage step's picture "
            f"checks and the transcription run on the processor, several times slower. Turn it on now, no need to ask (one line to "
            f"the member: their card sat idle; a one-time ~3.5 GB download turns it on, the studio restarts for 1-3 minutes): "
            f"{ENSURE} - in the background, never stop it. It refuses while the studio is busy (GPU: NOT NOW: run it after that), "
            f"video steps in the console wait for its 1-3 minute install by themselves, it checks the card and its driver first (a "
            f"card too old says GPU: none) and puts the processor build back if the GPU build does not run.")


def gpu_leftovers():
    """pip's stash of an earlier PyTorch swap still in the venv while PyTorch loads (it could not delete it while a program had
    PyTorch loaded: up to ~4.5 GB) -> the warning, else None. ensure removes it (once nothing has PyTorch loaded)"""
    if not _TORCH_OK or sys.platform == "darwin":
        return None
    g = _gs()
    try:
        import sysconfig
        sp = sysconfig.get_paths()["purelib"]
        if g is not None and any(g._stash_of_ours(os.path.basename(x)) for x in glob.glob(os.path.join(sp, "~*"))):
            return (f"GPU LEFTOVERS: pip left a copy of an earlier PyTorch in the tool's .venv (up to ~4.5 GB) - run {ENSURE} "
                    f"yourself, in the background (it removes it; a part an older program still uses goes at the first check after "
                    f"that program ended - the studio: python -m app.open --restart)")
        if g is not None and glob.glob(os.path.join(g.TMPD, "*")) and not g._held_elsewhere(g.ELOCK):
            return (f"GPU LEFTOVERS: a stopped GPU download left its files in the tool's .venv\\gpu_tmp (up to ~3.5 GB) - run "
                    f"{ENSURE} yourself, in the background (it removes them)")
    except Exception:                                   # noqa: BLE001
        pass
    return None


def switches_set():
    """'SWITCHES SET: ...' when a PC switch (studio.enc.SWITCHES: RONA_HWENC, RONA_NO_NVENC, RONA_GATE_DEVICE ...) is set in .env or the
    environment, with where - else None. Overheat Ship A, 2026-11-12: the switches work from .env now, and a forgotten line keeps a
    path off (the graphics card, the CUDA checks, the subject films) with nothing else to show it"""
    try:
        from studio import enc
        line = enc.switches_line()
    except Exception:                                   # noqa: BLE001
        return None
    if line == "none":
        return None
    return (f"SWITCHES SET: {line} - each changes on purpose what runs where (the graphics card's video encoder, the CUDA checks, "
            "the render workers, the subject films); when the member no longer needs one, remove its line from .env (or the Windows "
            "user variable, then restart the PC). Tell the member once, in plain words, only when it matters for what they ask.")


def gemini_key(root=None):
    """True = .env (or the environment) has at least one real Gemini key - GEMINI_API_KEY or GEMINI_API_KEY_2 ... _9 (studio.gemkeys:
    not empty, not the example's placeholder); never printed"""
    from studio import gemkeys
    return bool(gemkeys.keys())


NO_GEMINI = ("GEMINI KEY: NOT SET - ask the member to add their free Gemini key now (about 1 minute at "
             "https://aistudio.google.com/apikey; they paste it after GEMINI_API_KEY= in .env themselves, or in the Gemini keys box "
             "under Download proxies on the studio page): the tool then plans each video in about 4 minutes instead of 30-45 minutes "
             "of Claude planning (the pc-setup skill, 'Setting up a member's PC').")


def gemini_lines():
    """the Gemini lines of preflight (no network): no key -> GEMINI KEY: NOT SET; keys with something to say (one resting, all
    resting, one refused by Google) -> the ONE `GEMINI KEYS:` line (studio.gemkeys.line); all fine -> none"""
    try:
        from studio import gemkeys
        if not gemkeys.keys():
            return [NO_GEMINI]
        ln = gemkeys.line()
        return [ln] if ln else []
    except Exception:                                   # noqa: BLE001 - a check never breaks preflight
        return []


def proxy_login_lines():
    """one PROXY LOGIN line per download proxy whose CURRENT saved YouTube login was found no longer working (studio.netproxy's
    .lanes/logins.json - a fetch, the lane test or rushes saw it; no network here)"""
    out = []
    try:
        from studio import netproxy
        for r in netproxy.stale_logins():
            seen = time.strftime("%H:%M", time.localtime(r.get("at") or 0)) if r.get("at") else "?"
            out.append(f"PROXY LOGIN: Proxy {r.get('line') or r.get('n')}'s YouTube login stopped working (seen {seen}) - the member "
                       f"exports a fresh one through that proxy the safe way (in that proxy's browser: youtube.com/robots.txt, export, "
                       f"then close the window without logging out - the steps are under Download proxies) and drops it on its box; "
                       f"python -m studio.netproxy test {r.get('n')} checks it (the proxies-youtube skill)")
    except Exception:                                   # noqa: BLE001 - a check never breaks preflight
        pass
    return out


def renderer_lines(root=None):
    """the renderer - HyperFrames in node_modules + its headless Chrome (studio/renderer.py) -> (errors, warnings). 2026-11-23 (the
    owner's channel-workflow test): an EMPTY node_modules said nothing for 6 days, then failed the render after the voice-over. Now
    a missing / empty one is REPAIRED by itself in the background (npm ci from the lock file, a few minutes): a RENDERER warning while
    it runs (renders wait for it by themselves - the job goes on); a repair that failed (its one-line why + the command), a
    node_modules that is a link (never repaired through it) = the error"""
    try:
        from studio import renderer as RR
        st = RR.ensure(root, why="preflight", retry=True)
    except Exception as e:                              # noqa: BLE001 - a check never breaks preflight
        return [f"RENDERER: HyperFrames could not be checked ({type(e).__name__}: {str(e)[:120]})"], []
    if st["state"] == "ok":
        return [], []
    return ([], [st["line"]]) if st["state"] == "running" else ([st["line"]], [])


def python_problem(ver=None):
    """the Python this .venv runs on -> (errors, warnings). The tool needs 3.12: on 3.11 some of its files do not compile (3.12
    f-strings) and each one fails on its own, quietly - a member's Mac, 2026-11-09: Homebrew's Python 3.12 could not run pip on
    macOS 26.1, so the .venv was built on 3.11; the render doctor then crashed after every console render, Clipper 5-8 did not
    load and the Archive Desk packs showed [source_gone]. A Python whose XML module (pyexpat) does not load cannot run pip on a
    Mac: pip reads the macOS version through it ("invalid literal for int()"). This file must stay readable by Python 3.11 (no
    3.12-only f-strings), or this check could never run there - tools/mac_setup_selftest.py checks it."""
    ver = tuple(ver or sys.version_info[:3])
    v = ".".join(map(str, ver))
    fix = ("close the studio, rename the .venv folder to .venv.old (delete that once the new one works), then run  powershell "
           "-ExecutionPolicy Bypass -File setup.ps1  (it builds .venv on Python 3.12)" if os.name == "nt" else
           "bash setup.sh  (it moves the old .venv aside and builds a new one on a Python 3.12 that works on this computer), then "
           "restart the studio: .venv/bin/python -m app.open --restart")
    err, warn = [], []
    if ver[:2] < (3, 12):
        err.append(f"PYTHON {v}: the tool needs Python 3.12 - on {v} parts of it do not load: the render doctor (every console "
                   f"render - studio.render_parts, the assembly line - stops with a SyntaxError right after the join), "
                   f"the Clipper 5, 6, 7 and 8 clip looks and the Archive Desk / Archive Desk+ style packs ([source_gone] in "
                   f"the Animation Builder). Fix: {fix}")
    elif ver[:2] > (3, 12):
        warn.append(f"PYTHON {v}: the tool is made and tested on Python 3.12 (voice cloning needs 3.10-3.12) - if a package fails "
                    f"to install or load: {fix}")
    try:
        import pyexpat  # noqa: F401
    except ImportError as e:
        m = re.search(r"Symbol not found: \S+", str(e))
        what = m.group(0) if m else (str(e).strip().splitlines() or ["?"])[0][:120]
        if sys.platform == "darwin":
            warn.append(f"PYTHON XML MODULE BROKEN ({what}): pip cannot install or update anything with this Python (it reads the "
                        f"macOS version through it: 'invalid literal for int()') and nothing that reads XML works; the videos "
                        f"themselves still render. Fix: update macOS (System Settings > General > Software Update - 26.3 or newer "
                        f"fixes Homebrew's Python), or run  bash setup.sh  (it rebuilds .venv on a Python 3.12 that works here - "
                        f"uv's, which brings its own XML module, when Homebrew's cannot load it)")
        else:
            warn.append(f"PYTHON XML MODULE BROKEN ({what}): nothing that reads XML works with this Python. Fix: {fix}")
    return err, warn


def run():
    err, warn = python_problem()                        # first: on the wrong Python the rest of this list is beside the point -
    if err:                                             # and it never loads PyTorch or the other checks' modules there
        return err, warn
    bad = torch_problem()
    if bad:
        err.append(bad)
    gp = gpu_problem()
    if gp:
        warn.append(gp)
    lo = gpu_leftovers()
    if lo:
        warn.append(lo)
    sw = switches_set()
    if sw:
        warn.append(sw)
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(__file__))).free / 1e9
    if free < 6:
        err.append(f"Only {free:.1f} GB free - renders need >6 GB. Delete old projects/*_p* folders and the hyperframes-extract-cache-u folder in the temp folder.")
    elif free < 12:
        warn.append(f"Low disk space ({free:.1f} GB free).")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ck = os.path.join(root, "cookies.txt")
    if not os.path.exists(ck):
        err.append("cookies.txt missing in the repo root - YouTube will refuse downloads. Export it with the 'Get cookies.txt LOCALLY' Chrome extension.")
    elif time.time() - os.path.getmtime(ck) > 14 * 86400:
        warn.append("cookies.txt is older than 14 days - re-export it if YouTube starts blocking.")
    from studio import enc
    if not os.path.isfile(enc.ffmpeg_exe()) and not shutil.which("ffmpeg"):     # PATH, else the WinGet folder (one resolver)
        err.append("FFmpeg not found.")
    else:
        try:                                             # an FFmpeg without -request_size: non-MP4 YouTube streams download slowly
            from studio import ytrange
            hint = ytrange.old_ffmpeg_hint()
            if hint:
                warn.append(hint)
        except Exception:
            pass
    r_err, r_warn = renderer_lines()                     # HyperFrames + its headless Chrome: missing = repaired in the background
    err += r_err
    warn += r_warn
    for need in ("fx", "sfx", "bg", "icons", "stock"):
        if not glob.glob(os.path.join(root, "library", need, "*")):
            warn.append(f"library/{need} is empty - some effects will be skipped.")
    warn += gemini_lines()                               # no key (it works without one - but every plan then takes 30-45 min of
    #                                                      Claude), a key resting / refused by Google (several keys: studio.gemkeys)
    warn += proxy_login_lines()                          # a download proxy whose saved YouTube login stopped working (bug mwdh701b)
    try:                                                 # (2026-11-23) yt-dlp / its puzzle solver / Node too old for YouTube's HD, or an
        from studio import ytdeps as _yd                 # update that failed here: YT-DLP OLD / YT-DLP SOLVER / NODE TOO OLD /
        warn += _yd.lines()                              # YT-DLP FAILED HERE (studio/ytdeps.py - files and node --version only)
    except Exception:                                    # noqa: BLE001
        pass
    try:                                                 # (V5.1) the Live Clip Watcher needs the pinned streamlink (requirements.txt)
        from studio import livesrc as _ls
        _ok, _why = _ls.ready()
        if not _ok:
            warn.append(f"LIVE WATCHER: {_why} - pip install -r requirements.txt (Watch live / the GTA 6 Stream Farm need it; "
                        f"nothing else does)")
    except Exception:                                    # noqa: BLE001
        pass
    try:
        import cv2  # noqa
        import cv2 as _c
        from studio import cvsafe
        _xml = _c.data.haarcascades + "haarcascade_frontalface_default.xml"
        if not os.path.exists(_xml):
            warn.append("OpenCV has no face model (need opencv-python-headless==4.10.0.84) - talking-head check disabled.")
        # (bug, 2026-11-12: a member's tool folder under OneDrive\<Arabic name>: this model loaded EMPTY - OpenCV cannot open a path
        # with non-English letters on Windows - and the footage step crashed with '!empty()' at shot 3; "it exists" said nothing.)
        # cvsafe.cascade IS cv2.CascadeClassifier(path) + .empty() for a plain path, and the same test on its plain-letter copy (what
        # every face check now uses) for a non-English one - so this warns exactly when the face checks would be skipped
        elif cvsafe.cascade(_xml, warn=False) is None:
            if cvsafe.odd(_xml):
                # (the path itself is not printed: Arabic letters on a cp1252 console / pipe would crash the print)
                warn.append("OPENCV FACE FINDER: NOT LOADED - the tool folder's path has non-English letters, OpenCV cannot open "
                            "files there and no copy in a plain folder worked either, so the talking-head check is skipped. Fix: "
                            "move the tool folder to one with English letters only, outside OneDrive (e.g. C:\\Rona), then run "
                            "setup.ps1 there.")
            else:
                warn.append("OPENCV FACE FINDER: NOT LOADED - its face model file is damaged, so the talking-head check is "
                            f"skipped. Fix: {cvsafe.PIP_FIX}")
    except Exception:
        warn.append("OpenCV missing - talking-head check disabled.")
    return err, warn


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    try:                                             # (2026-12-01, the owner) a member who cancelled their Rona membership on
        from studio import membership as _mb         # Skool: MEMBERSHIP ENDING first - their Claude tells them once (studio/membership.py)
        for _ml in _mb.lines():
            print(_ml)
    except (Exception, SystemExit):                  # noqa: BLE001 - never breaks preflight
        pass
    try:                                             # (security report 1, M-04) the YouTube login copies that ended / killed runs
        from studio import cookiecopy as _ccp        # left in the temp folder go (names only, never read; a running one's stay)
        _ccp.sweep()
    except Exception:                                # noqa: BLE001 - a clean-up never breaks preflight
        pass
    e, w = run()
    print("ERRORS:", *e, sep="\n  ") if e else print("no blocking problems")
    print("WARNINGS:", *w, sep="\n  ") if w else None
