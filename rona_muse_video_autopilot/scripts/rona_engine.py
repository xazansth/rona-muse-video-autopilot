"""Rona's engine on Muse: set it up, turn a sheet row's job into a Rona project, and run Rona's own commands.

Rona Studio's long-form pipeline (studio/ + a few app/ modules) ships unchanged in ../engine/. It expects one writable
root folder holding studio/, app/, library/, projects/ and node_modules/, and runs with that root as its working
directory (it opens "projects/<slug>/..." relative to it). On Muse that root is $WORK/rona:

  python3 rona_engine.py setup [--work W]        make $WORK/rona: the engine's code linked in (symlinks; a copy where the
                                                 OS has none), library/ (the engine's own text files + the asset pack),
                                                 projects/, user_styles/, script_lab/. Safe to run again (after every update).
  python3 rona_engine.py deps [--gate on|off]    install the engine's Python packages (engine/requirements-muse.txt) into
                                                 $WORK/tools/rona_pylib (kept across restarts); skips what is installed,
                                                 upgrades yt-dlp once a day; --gate on: the picture check too (CPU torch)
  python3 rona_engine.py styles                  every long-form style a video may get (catalog styles + style packs;
                                                 no gta_* / ig_* / stickman / 3D)
  python3 rona_engine.py pick-style --job <dir> [--style <id>] [--fits id,id,...]
                                                 the row's style, or a random one among --fits (the styles whose niche
                                                 fits the video, Muse's judgement) that differs from the channel's last
                                                 videos -> <job>/style.json
  python3 rona_engine.py job --job <dir> [--title T] [--captions on|off] [--sfx on|off] [--licence auto|cc|any]
                                         [--match exact|fast] [--effort full|fast] [--ai-broll off|few|some]
                                         [--rules "<the row's Notes + channel_notes>"]
                                                 the Muse job (voice.mp3 + its transcript + style.json) -> the Rona project
                                                 $WORK/rona/projects/<ID>/ (voice.mp3, words.json, job.json, script.txt)
  python3 rona_engine.py run <module> [args...]  `python -m <module> args` inside the root, e.g.
                                                 run studio.plan_agents split V0001 --subject "Iowa class"

Every command ends with one JSON line, like the other scripts.
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SKILL_DIR, StepError, download, log, main_wrap, read_json, write_json  # noqa: E402

ENGINE = SKILL_DIR / "engine"
DEFAULT_WORK = Path.home() / "workspace" / "rona-video-autopilot"
# the engine's code: linked into the root, never copied by hand (an update replaces ../engine and the links follow it)
CODE = ("studio", "app", "config.py", "rona_license.py", "package.json", "package-lock.json", "LICENSE",
        "THIRD_PARTY_NOTICES.md", "RONA_COMMIT")
WRITABLE = ("projects", "user_styles", "user_voices", "script_lab", "research", "output", "temp")
# styles a video never gets here: GTA 6, the Instagram (9:16) packs, Stickman, 3D
LEFT_OUT = re.compile(r"^(gta_|ig_|stickman|doc3d|threed)|^gamehype$")
RECENT = 3          # a random style differs from the channel's last RECENT videos (when there are enough styles)
# styles Rona builds by hand with their own builder, not the shot planner: listed, but never picked yet (a later phase)
HAND_BUILT = {"hookdoc": "left out on purpose: Viet Documentary is built from other channels' broadcast and interview clips "
                          "played with their own sound (YouTube's reused-content rule; not a free licence)"}
ACCENT = "#F5A524"  # Rona's request default: every built-in style draws its own colours from its theme


def work_of(a):
    return Path(getattr(a, "work", None) or os.environ.get("RONA_WORK") or DEFAULT_WORK).expanduser()


def root_of(a):
    return work_of(a) / "rona"


def _link(src, dst):
    """dst -> src: a symlink where the OS has them (Muse: Linux), else a fresh copy (a Windows test PC)"""
    if dst.is_symlink() or dst.is_file():
        dst.unlink()
    elif dst.is_dir():
        shutil.rmtree(dst)
    try:
        os.symlink(src, dst, target_is_directory=src.is_dir())
    except (OSError, NotImplementedError):
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, dst)


def setup(a):
    if not (ENGINE / "studio").is_dir():
        raise StepError("rona_setup", f"the engine is missing: {ENGINE}/studio", retry=False)
    root = root_of(a)
    root.mkdir(parents=True, exist_ok=True)
    for name in CODE:
        if (ENGINE / name).exists():
            _link(ENGINE / name, root / name)
    for name in WRITABLE:
        (root / name).mkdir(exist_ok=True)
    lib = root / "library"
    lib.mkdir(exist_ok=True)
    n = 0
    for f in (ENGINE / "library").rglob("*"):      # the engine's own library files (style pack code, indexes, licences)
        if f.is_file() and "__pycache__" not in f.parts:
            d = lib / f.relative_to(ENGINE / "library")
            d.parent.mkdir(parents=True, exist_ok=True)
            _link(f, d)
            n += 1
    commit = (ENGINE / "RONA_COMMIT").read_text().strip() if (ENGINE / "RONA_COMMIT").exists() else ""
    got = install_assets(root)
    return {"root": str(root), "engine": str(ENGINE), "rona_commit": commit, "library_files": n,
            "assets_installed": got, "assets": assets_state(root)}


# Rona's media library (fonts, and from phase 5 sfx, light leaks, backdrops, maps, icons): free-licence files that are
# too big for the repo, published as zips on this repo's public GitHub release ASSET_TAG. Each zip unpacks into
# $WORK/rona/library/<folder>/. A new pack = a new tag (assets-v2 ...); installed parts are recorded in
# library/.assets.json, so setup downloads only what changed.
ASSET_URL = "https://github.com/xazansth/rona-muse-video-autopilot/releases/download/{tag}/{name}"
ASSET_TAG = "assets-v1"
ASSET_PARTS = {"fonts": "fonts.zip", "sfx": "sfx.zip", "fx": "fx.zip", "bg": "bg.zip", "icons": "icons.zip",
               "maps": "maps.zip", "emoji": "emoji.zip", "style_pack": "style_pack.zip"}


def install_assets(root):
    import zipfile
    lib = root / "library"
    mark = lib / ".assets.json"
    have = read_json(mark, {}) or {}
    got = []
    for folder, name in ASSET_PARTS.items():
        if have.get(folder) == ASSET_TAG and any(f.is_file() for f in (lib / folder).rglob("*")):
            continue
        tmp = root.parent / "tools" / f"asset_{name}"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        download(ASSET_URL.format(tag=ASSET_TAG, name=name), tmp, "rona_assets", max_mb=600)
        with zipfile.ZipFile(tmp) as z:
            bad = [n for n in z.namelist() if n.startswith(("/", "\\")) or ".." in Path(n).parts]
            if bad:
                raise StepError("rona_assets", f"{name} holds unsafe paths: {bad[:3]}", retry=False)
            for m in z.infolist():                    # never through a link: the engine's own library files are links
                d = lib / folder / m.filename         # into the skill folder (setup), and win over the pack's copy
                if m.is_dir() or d.is_symlink():
                    continue
                d.parent.mkdir(parents=True, exist_ok=True)
                with z.open(m) as src, open(d, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        tmp.unlink(missing_ok=True)
        have[folder] = ASSET_TAG
        write_json(mark, have)
        got.append(folder)
    return got


def assets_state(root):
    """which media folders of the asset pack are there (fonts now; the rest of the pack comes in phase 5 - without it the
    renderer drops effects)"""
    lib = root / "library"
    media = {".ttf", ".otf", ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".geojson"}
    have = {d: any(f.suffix.lower() in media for f in (lib / d).rglob("*") if f.is_file())
            for d in ("fonts", "sfx", "fx", "bg", "icons", "maps")}
    return {"ok": all(have.values()), "folders": have}


def pylib_of(root):
    """one folder per Python version: compiled packages (Pillow, numpy, cv2, torch) only load in the Python they were built
    for (found in testing: a 3.14 Pillow under a 3.12 run -> "cannot import name '_imaging'")"""
    return root.parent / "tools" / "rona_pylib" / f"py{sys.version_info[0]}{sys.version_info[1]}"


# what is different on Muse (Rona's own switches, never an edit of its code):
MUSE_ENV = {
    "FETCH_COOKIES_BROWSER": "",     # no Chrome login on Muse: YouTube without cookies (Muse downloads fine without them)
    "RONA_NO_COMMUNITYLIB": "1",     # the community library needs a Rona membership proof: off
    "RONA_YTDEPS": "0",              # yt-dlp is kept current by `deps` (into rona_pylib), not by Rona's own pip
    "HYPERFRAMES_NO_TELEMETRY": "1",  # HyperFrames' usage analytics (posthog.com): off - found on Muse as an approval card
    "DO_NOT_TRACK": "1",
    # (2026-12-14, the scheduled 21-minute V0002: 14 parts took 19.5 h on Muse's CPU, 2 doctor rounds 4 h more and fixed nothing,
    # the 2.1 GB file failed to upload) 24 fps = a fifth fewer frames to capture; CRF 21 = a smaller file that looks the same
    # after YouTube's own encode; one doctor round (a second one re-rendered the same parts to the same frames)
    "RONA_RENDER_FPS": "24",
    "RONA_RENDER_CRF": "21",
    "RONA_DOCTOR_ROUNDS": "1",
    # (2026-12-14, Muse's approval history: every render part raised timed-out cards for fonts.googleapis.com and
    # raw.githubusercontent.com) no update check, no background self-install of a newer HyperFrames, no skills check
    "HYPERFRAMES_NO_UPDATE_CHECK": "1",
    "HYPERFRAMES_NO_AUTO_INSTALL": "1",
    "HYPERFRAMES_SKIP_SKILLS": "1",
    # (2026-12-16) Openverse photos only from its Flickr and Wikimedia providers (staticflickr.com / wikimedia.org are
    # always-allowed): its other providers' hosts (w.org, sketchfab.com, museumsvictoria.com.au) timed out in scheduled runs
    "RONA_OV_SOURCES": "flickr,wikimedia",
    # (2026-12-20, the owner: "clips 2-4 s max; 6 s or more on one picture or text bores the viewer, the hook must be strong")
    # every style plans shots of at most 4 s and the first minute at most 3 s (plan_gemini.max_shot; a longer stretch is cut into
    # pieces that search what is said over them), and hf_build cuts inside anything still on screen over 4.5 s
    "RONA_MAX_SHOT": "4",
    "RONA_HOOK_SHOT": "3",
}
HF_OFFLINE = Path(__file__).resolve().parent / "rona_shim" / "hf_offline.cjs"   # fonts / skills requests answered 404 in-process


def gate_ready(root):
    """the picture check (SigLIP) can run: its packages import from rona_pylib"""
    r = subprocess.run([sys.executable, "-c", "import torch, transformers"], env=env_of(root, gate=False),
                       capture_output=True, text=True)
    return r.returncode == 0


GATE_MODEL = "google/siglip-base-patch16-224"         # studio/gate.py's MODEL (the picture check)
_MODEL_PY = (
    "import sys\n"
    "from transformers import AutoModel, AutoProcessor\n"
    "m = sys.argv[1]\n"
    "try:\n"
    "    AutoModel.from_pretrained(m, local_files_only=True); AutoProcessor.from_pretrained(m, local_files_only=True); print('cached')\n"
    "except Exception:\n"
    "    AutoModel.from_pretrained(m); AutoProcessor.from_pretrained(m); print('downloaded')\n")


def gate_model(root):
    """the picture check's model in $WORK/tools/hf, downloaded now if it is not there yet -> "cached" / "downloaded" / "not
    downloaded: <why>". Found in the second Muse test: deps only proved torch imports, so the footage step had to download the
    ~800 MB model mid-run, huggingface.co did not answer and the whole fetch ran without the picture check."""
    for attempt in range(3):
        env = env_of(root, gate=False)
        env.pop("HF_HUB_OFFLINE", None)                 # this is the one step that may download it
        r = subprocess.run([sys.executable, "-c", _MODEL_PY, GATE_MODEL], env=env, capture_output=True, text=True)
        if r.returncode == 0:
            return (r.stdout.strip().splitlines() or ["cached"])[-1]
        why = (r.stderr or r.stdout or "").strip().splitlines()
        log(f"picture-check model: try {attempt + 1}/3 failed: {why[-1][:200] if why else r.returncode}")
        time.sleep(10 * (attempt + 1))
    return "not downloaded: " + (why[-1][:200] if why else str(r.returncode))


def container_ram_gb():
    """the memory this process may really use: the container's cgroup limit when it has one (Muse runs in a container), else
    None. Rona's render reads the host's physical RAM (os.sysconf), which a container's limit can be far below - found in the
    first Muse test: part 3 lost frames ("the PC ran short of memory during the capture") and two doctor re-renders kept the
    freeze"""
    for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            v = Path(f).read_text().strip()
        except OSError:
            continue
        if v.isdigit() and int(v) < 1 << 50:           # "max" / a huge number = no limit
            return int(v) / 1e9
    return None


def render_limits():
    """(RONA_RENDER_WORKERS, RONA_PART_VIDEOS) for a container whose memory limit is below what Rona's render plans for, by
    Rona's own numbers (render_parts.py: under 12 GB one Chrome worker and the clips EXTRACT_GB pays for; else 1 worker per
    1.5 GB of half the memory, 2-8, and 30 clips a part), or {} when there is no limit"""
    gb = container_ram_gb()
    if gb is None:
        return {}
    threads = min(os.cpu_count() or 4, 15)
    if gb < 12:
        clips = max(4, min(12, int(3.0 / (0.08 + 0.033 * threads))))
        return {"RONA_RENDER_WORKERS": "1", "RONA_PART_VIDEOS": str(clips)}
    workers = max(2, min(8, (os.cpu_count() or 4) * 2 // 3, int(gb * 1e9 / 2 ** 20 * 0.5 // 1536)))
    return {"RONA_RENDER_WORKERS": str(workers), "RONA_PART_VIDEOS": "30" if gb < 24 else "40"}


def env_of(root, gate=None):
    e = dict(os.environ)
    shim = Path(__file__).resolve().parent / "rona_shim"  # sitecustomize: the YouTube Data API search fallback (rona_ytapi.py)
    e["PYTHONPATH"] = os.pathsep.join([str(shim), str(root), str(pylib_of(root))] + ([e["PYTHONPATH"]] if e.get("PYTHONPATH") else []))
    e.setdefault("HF_HUB_DISABLE_XET", "1")             # found in the live install: Hugging Face's Xet path failed with a ProxyError
    #                                                     behind Muse's proxy on all 3 tries; the plain download works
    e["RONA_SKILL_SCRIPTS"] = str(Path(__file__).resolve().parent)   # its key helper (creds.py, common.py)
    e.setdefault("PYTHONIOENCODING", "utf-8")
    e["RONA_RUNNER"] = "muse"
    for k, v in MUSE_ENV.items():
        e.setdefault(k, v)
    if HF_OFFLINE.exists() and "hf_offline.cjs" not in e.get("NODE_OPTIONS", ""):   # every node the engine starts (HyperFrames)
        e["NODE_OPTIONS"] = (e.get("NODE_OPTIONS", "") + f' --require "{HF_OFFLINE.as_posix()}"').strip()
    e["HF_HOME"] = str(root.parent / "tools" / "hf")      # the picture check's model, kept across restarts
    if (Path(e["HF_HOME"]) / "hub" / ("models--" + GATE_MODEL.replace("/", "--")) / "snapshots").is_dir():
        e.setdefault("HF_HUB_OFFLINE", "1")             # model already here: no check for a newer one at every load (found in the
        #                                                 live install: it raised huggingface.co cards in the night's background work)
    tmp = root.parent / "tools" / "tmp"                 # every engine temp file goes here, not /tmp (found on Muse: /tmp is a 512 MB
    tmp.mkdir(parents=True, exist_ok=True)              # tmpfs; the render's parts stopped with "Low disk space - 0.5 GB free")
    for k in ("TMPDIR", "TEMP", "TMP"):
        e[k] = str(tmp)
    for k, v in render_limits().items():                # the container's real memory, not the host's (a value set by hand wins)
        e.setdefault(k, v)
    if gate is None:
        gate = (root.parent / "tools" / "rona_gate_on").exists()
    if not gate:
        e["RONA_NO_GATE"] = "1"
    return e


def engine_import(root):
    """import the engine's modules in this process (cwd = the root, like Rona's own commands)"""
    if not (root / "studio").exists():
        raise StepError("rona_setup", f"no engine root at {root}: run `rona_engine.py setup` first", retry=False)
    os.chdir(root)
    for p in (str(pylib_of(root)), str(root)):
        if p not in sys.path:
            sys.path.insert(0, p)


def _node_major():
    node = shutil.which("node")
    if not node:
        return 0
    r = subprocess.run([node, "--version"], capture_output=True, text=True)
    m = re.match(r"v(\d+)", (r.stdout or "").strip())
    return int(m.group(1)) if m else 0


def _npx():
    return shutil.which("npx.cmd" if os.name == "nt" else "npx") or shutil.which("npx")


def render_tools(a):
    """what the build and render need besides Python: Node >= 20, HyperFrames (engine/package.json, the version Rona
    pins) in the root's node_modules, and HyperFrames' headless Chrome. Chrome lives in $WORK/tools/hf_cache (kept
    across restarts); ~/.cache/hyperframes points there, where HyperFrames and Rona's fetch look for it."""
    root = root_of(a)
    if not (root / "package.json").exists():
        raise StepError("rona_render_tools", "no engine root: run `rona_engine.py setup` first", retry=False)
    major = _node_major()
    if major < 20:
        raise StepError("rona_render_tools", f"Node.js 20 or newer is needed (found {'none' if not major else major}): "
                        "install Node 22 (NodeSource: `curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - "
                        "&& sudo apt-get install -y nodejs`), then run this again", retry=False)
    cache = root.parent / "tools" / "hf_cache"
    cache.mkdir(parents=True, exist_ok=True)
    home_cache = Path.home() / ".cache" / "hyperframes"
    if not home_cache.exists() and not home_cache.is_symlink():
        home_cache.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.symlink(cache, home_cache, target_is_directory=True)
        except OSError:                                          # Windows without symlink rights: Chrome stays in ~/.cache
            pass
    lock = (root / "package-lock.json").read_bytes() if (root / "package-lock.json").exists() else b""
    want = __import__("hashlib").sha1((root / "package.json").read_bytes() + lock).hexdigest()
    mark = root / "node_modules" / ".rona_installed"
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm") or shutil.which("npm")
    installed = False
    if not (mark.exists() and mark.read_text().strip() == want and (root / "node_modules" / "hyperframes").exists()):
        log("npm install (HyperFrames) into " + str(root / "node_modules"))
        r = subprocess.run([npm, "ci" if lock else "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=root,
                           capture_output=True, text=True, timeout=1800, env=env_of(root))
        if r.returncode:
            raise StepError("rona_render_tools", "npm install failed: " + (r.stderr or r.stdout or "").strip()[-400:],
                            retry=True)
        mark.write_text(want)
        installed = True
    r = subprocess.run([_npx(), "--prefix", str(root), "hyperframes", "browser", "ensure"], cwd=root, capture_output=True,
                       text=True, timeout=1800, env=env_of(root))
    if r.returncode:
        raise StepError("rona_render_tools", "HyperFrames could not get its Chrome: " +
                        (r.stderr or r.stdout or "").strip()[-400:], retry=True)
    ver = json.loads((root / "node_modules" / "hyperframes" / "package.json").read_text(encoding="utf-8"))["version"]
    return {"node": major, "hyperframes": ver, "npm_installed": installed, "chrome": (r.stdout or "").strip()[-200:]}


TORCH_CPU = "https://download.pytorch.org/whl/cpu"    # the picture check runs on Muse's CPU: the small CPU-only torch


def _reqs(name):
    out = []
    for ln in (ENGINE / name).read_text(encoding="utf-8").splitlines():
        p = ln.split("#")[0].strip()
        if p:
            out.append(p)
    return out


def _pins():
    """the pinned lines of both requirement files (a version given, no extras): pip's constraints"""
    return [p for p in _reqs("requirements-muse.txt") + _reqs("requirements-gate.txt") if re.search(r"[<>=]", p) and "[" not in p]


def _norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _missing(lib, lst):
    """the requirement lines that rona_pylib itself does not meet: not installed THERE, or a version outside the line's range
    (found on Muse: the system's own scipy 1.11 counted as installed and broke under rona_pylib's numpy; OpenCV 5 has no face
    finder). Only rona_pylib counts: the OS's packages are never used for the engine's pins."""
    import importlib.metadata as md
    try:
        from packaging.requirements import Requirement
    except ImportError:
        from pip._vendor.packaging.requirements import Requirement
    have = {}
    for d in md.distributions(path=[str(lib)]):
        n = d.metadata["Name"]
        if n:
            have[_norm(n)] = d.version
    miss = []
    for p in lst:
        r = Requirement(p)
        v = have.get(_norm(r.name))
        if v is None or (r.specifier and not r.specifier.contains(v, prereleases=True)):
            miss.append(p)
    return miss


def _pip(lib, pkgs, *extra):
    """pip into lib; its temp files go next to it, not /tmp (found on Muse: torch's ~1 GB unpack filled the small /tmp)"""
    log("installing into " + str(lib) + ": " + " ".join(pkgs))
    tmp = lib.parent.parent / "pip-tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TMPDIR=str(tmp), TEMP=str(tmp), TMP=str(tmp))
    pins = tmp / "pins.txt"          # every pip call keeps the pinned versions (found on Muse: the picture check's install
    pins.write_text(chr(10).join(_pins()) + chr(10), encoding="utf-8")   # pulled numpy 2.5, which the face / gate code cannot use)
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--upgrade", "--no-cache-dir", "--target", str(lib),
                        "-c", str(pins), *extra, *pkgs], capture_output=True, text=True, env=env)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        raise StepError("rona_deps", "pip failed: " + (r.stderr or r.stdout or "").strip()[-400:], retry=True)


IMPORT_OF = {"truststore": "truststore", "google-genai": "google.genai", "Pillow": "PIL", "requests": "requests",
             "yt-dlp": "yt_dlp", "numpy": "numpy", "scipy": "scipy", "opencv-python-headless": "cv2", "soundfile": "soundfile",
             "librosa": "librosa", "torch": "torch", "transformers": "transformers", "sentencepiece": "sentencepiece",
             "protobuf": "google.protobuf"}


def _broken(root, lst):
    """the requirement lines whose module does not import from rona_pylib although pip's record of it is there. Found in the
    second Muse test: pip --target --upgrade replaces a whole top-level folder, and protobuf and google-genai share google/ -
    installing one deleted the other's files, its dist-info stayed ("requires the protobuf library but it was not found")."""
    names = {p: IMPORT_OF.get(re.split(r"[<>=\[ ]", p)[0], re.split(r"[<>=\[ ]", p)[0].replace("-", "_")) for p in lst}
    code = ("import importlib, sys\nbad = []\nfor p, m in %r.items():\n    try:\n        importlib.import_module(m)\n"
            "    except Exception:\n        bad.append(p)\nprint('\\n'.join(bad))") % names
    r = subprocess.run([sys.executable, "-c", code], env=env_of(root, gate=False), capture_output=True, text=True)
    return [x for x in (r.stdout or "").splitlines() if x.strip()] if r.returncode == 0 else list(lst)


def deps(a):
    """pip install the engine's packages into rona_pylib. Already there = installed in rona_pylib at a version the requirement
    line allows AND importing from it. When anything is missing, EVERY line is installed in one pip call (one call writes each
    shared folder such as google/ once: separate calls deleted each other's files). yt-dlp alone is upgraded once a day
    (YouTube changes often; an old yt-dlp gets 360p or nothing). --gate on: also the picture check (CPU torch + transformers +
    its model, ~1 GB); off: it is switched off (RONA_NO_GATE)"""
    root = root_of(a)
    lib = pylib_of(root)
    lib.mkdir(parents=True, exist_ok=True)
    flag = root.parent / "tools" / "rona_gate_on"
    want_gate = a.gate == "on" or (a.gate != "off" and flag.exists())
    pkgs = _reqs("requirements-muse.txt") + (_reqs("requirements-gate.txt") if want_gate else [])
    miss = _missing(lib, pkgs)
    miss += [p for p in _broken(root, [p for p in pkgs if p not in miss]) if p not in miss]
    installed = []
    if miss:
        extra = ("--index-url", TORCH_CPU, "--extra-index-url", "https://pypi.org/simple") if want_gate else ()
        _pip(lib, pkgs, *extra)                     # all of them, once (torch: the CPU build first, the rest from PyPI)
        installed = miss
        still = _missing(lib, pkgs) + _broken(root, pkgs)
        if still:
            raise StepError("rona_deps", "installed but still missing or not importing: " + ", ".join(sorted(set(still))),
                            retry=True)
    stamp = root.parent / "tools" / "ytdlp_upgraded"
    if miss or not stamp.exists() or time.time() - stamp.stat().st_mtime > 86400:
        if not miss:
            _pip(lib, [p for p in pkgs if p.startswith("yt-dlp")])   # yt_dlp has its own folder: safe alone
            installed.append("yt-dlp (daily upgrade)")
        stamp.write_text(time.strftime("%Y-%m-%d %H:%M"))
    gate = "unchanged"
    if a.gate == "on":
        if not gate_ready(root):
            flag.unlink(missing_ok=True)
            raise StepError("rona_deps", "the picture check's packages installed but do not import (torch / transformers)",
                            retry=True)
        flag.write_text("on")
        gate = "on"
    elif a.gate == "off":
        flag.unlink(missing_ok=True)
        gate = "off"
    model = gate_model(root) if flag.exists() else ""   # on: its model too, before any run needs it (a failure never stops deps:
    return {"pylib": str(lib), "installed": installed, "picture_check": "on" if flag.exists() else "off", "gate": gate,  # the run
            **({"picture_model": model} if model else {})}   # goes on without the picture check, as Rona's own fetch does)


def long_form_styles(root):
    engine_import(root)
    from studio import styles as S   # noqa: E402 (the engine's own registry: catalog styles + style packs)
    out = []
    for s in S.available():
        sid = s.get("id") or ""
        if not sid or LEFT_OUT.search(sid) or s.get("user") or s.get("engine") or "long" not in (s.get("formats") or ["long"]):
            continue
        out.append({"id": sid, "name": s.get("name", sid), "niche": s.get("niche", ""), "theme": s.get("theme", ""),
                    "ready": sid not in HAND_BUILT, **({"not_yet": HAND_BUILT[sid]} if sid in HAND_BUILT else {})})
    return out


def styles(a):
    st = long_form_styles(root_of(a))
    return {"count": len(st), "styles": st}


def pick_style(a):
    job = Path(a.job).resolve()
    have = {s["id"]: s for s in long_form_styles(root_of(a))}
    if a.style:
        want = a.style.strip()
        sid = next((k for k in have if k == want or have[k]["name"].lower() == want.lower()), None)
        if not sid:
            raise StepError("style", f"unknown style '{want}': use one of {', '.join(sorted(have))}", retry=False)
        if sid in HAND_BUILT:
            raise StepError("style", f"style '{sid}' is not supported yet: {HAND_BUILT[sid]}", retry=False)
        how = "row"
    else:
        hist_p = work_of(a) / "state" / "style_history.json"
        hist = read_json(hist_p, default=[]) or []
        recent = [h["style"] for h in hist[-RECENT:] if isinstance(h, dict)]
        ready = [k for k in have if k not in HAND_BUILT]
        fits = [x.strip() for x in (a.fits or "").split(",") if x.strip()]
        bad = [x for x in fits if x not in ready]
        if bad:
            raise StepError("style", f"--fits names styles that can't be picked: {', '.join(bad)} (ready: "
                                     f"{', '.join(sorted(ready))})", retry=False)
        ready = fits or ready              # Muse's list of the styles whose niche fits this video (Rona: the style must fit)
        pool = [k for k in ready if k not in recent] or ready
        sid = random.SystemRandom().choice(sorted(pool))
        how = "random among fitting" if fits else "random"
        hist.append({"job": job.name, "style": sid, "t": int(time.time())})
        hist_p.parent.mkdir(parents=True, exist_ok=True)
        write_json(hist_p, hist[-200:])
    res = {"style": sid, "name": have[sid]["name"], "niche": have[sid]["niche"], "theme": have[sid]["theme"], "how": how}
    write_json(job / "style.json", res)
    return res


# ---------- the Muse job -> a Rona project ----------

def _script_words(job):
    p = job / "script.txt"
    return p.read_text(encoding="utf-8").split() if p.exists() else []


def _norm_tok(w):
    return re.sub(r"[^a-z0-9]", "", str(w).lower())


def _heard(path):
    """[(token, start, end)] of a word-timed transcript ({"words": [{word, start, end}]}) - [] when it has none"""
    d = read_json(path, default={}) or {}
    items = d.get("words") if isinstance(d, dict) else d
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        w = str(it.get("word") or it.get("text") or "").strip()
        st = it.get("start")
        if not w or st is None or len(w.split()) != 1:
            continue
        st = float(st)
        out.append((w, st, float(it.get("end") or st)))
    return out


def align_words(toks, heard, duration):
    """the script's own words timed by the words heard in the voice-over (local whisper: align.json): matching runs of words
    (difflib, on normalised words) are the anchors, words between anchors spread evenly. -> (ws, share of script words matched)"""
    import difflib
    a = [_norm_tok(t) for t in toks]
    b = [_norm_tok(h[0]) for h in heard]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    st = [None] * len(toks)
    en = [None] * len(toks)
    hit = 0
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            i, j = blk.a + k, blk.b + k
            if a[i]:
                st[i], en[i] = heard[j][1], heard[j][2]
                hit += 1
    known = [i for i in range(len(toks)) if st[i] is not None]
    if not known:
        return [], 0.0
    pts = [(-1, 0.0)] + [(i, st[i]) for i in known] + [(len(toks), float(duration))]
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):      # the words between two anchors share the gap evenly
        if i1 - i0 <= 1:
            continue
        g0 = en[i0] if 0 <= i0 < len(toks) and en[i0] is not None else t0
        step = max(0.0, t1 - g0) / (i1 - i0)
        for n, i in enumerate(range(i0 + 1, i1), start=1):
            st[i] = g0 + step * (n - 1)
            en[i] = g0 + step * n
    ws, last = [], 0.0
    for i, w in enumerate(toks):
        s_ = max(float(st[i]), last)                 # (never backwards: a repeated word matched out of order)
        e_ = max(float(en[i] if en[i] is not None else s_), s_)
        ws.append({"w": w, "s": round(s_, 2), "e": round(e_, 2)})
        last = s_
    return ws, hit / max(1, sum(1 for x in a if x))


def words_json(job, duration):
    """Rona's words.json ({"duration", "audio", "words": [{"w", "s", "e"}]}): the script's own words on the times heard in the
    voice-over (align.json / a word-timed transcript.json, aligned word by word) when at least ALIGN_MIN of them match; else
    a transcript's word timings as they are; else the script's words spread over the transcript's cues (Muse plan.py's
    anchors). 2026-12-14: AI33's cues for a 21-minute voice-over put captions and cuts 4-9 s ahead of the voice"""
    import plan as MP   # Muse's own transcript readers (transcript.srt / transcript.json)
    toks0 = _script_words(job)
    for src in ("align.json", "transcript.json"):
        heard = _heard(job / src) if (job / src).exists() else []
        if toks0 and len(heard) >= 20:
            ws, share = align_words(toks0, heard, duration)
            if ws and share >= ALIGN_MIN:
                return ws, f"script words aligned to {src} ({share:.0%} matched)"
            log(f"words: {src} matched only {share:.0%} of the script's words - not used for timing")
    tj = job / "transcript.json"
    if tj.exists():
        d = read_json(tj, default={}) or {}
        items = d.get("words") if isinstance(d, dict) else d
        ws = []
        for it in items or []:
            if not isinstance(it, dict):
                continue
            w = str(it.get("word") or it.get("text") or it.get("value") or "").strip()
            st = next((it[k] for k in ("start", "start_time", "from", "begin") if k in it), None)
            en = next((it[k] for k in ("end", "end_time", "to", "stop") if k in it), st)
            if not w or st is None:
                continue
            st, en = float(st), float(en)
            if st > 10000:
                st, en = st / 1000, en / 1000
            ws.append({"w": w, "s": round(st, 2), "e": round(max(en, st), 2)})
        if len(ws) >= 5 and all(len(x["w"].split()) == 1 for x in ws[:50]):
            return ws, "transcript.json words"
    toks = _script_words(job)
    if not toks:
        raise StepError("rona_job", "no word timings and no script.txt to time", retry=False)
    pts, src = MP.time_points(job, len(toks), duration)

    def t_at(i):
        for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
            if i0 <= i <= i1:
                return t0 if i1 == i0 else t0 + (t1 - t0) * (i - i0) / (i1 - i0)
        return pts[-1][1]
    ws = [{"w": w, "s": round(t_at(i), 2), "e": round(t_at(i + 1), 2)} for i, w in enumerate(toks)]
    return ws, f"script words over {src}"


ALIGN_MIN = 0.6           # share of the script's words the heard words must match before their times are used


# the sheet's Captions value -> what the video shows (2026-12-16: every value but "none" used to become "on" = the minimal
# one-line subtitles all the time, also for "kinetic" and "keywords")
#   none / off    no subtitles at all
#   keywords      no subtitle line: only the style's key-word graphics
#   kinetic       bold word-by-word subtitles, the spoken word lit (studio/plan_gemini.caption_default: caption_look "pop")
#   full / on     the minimal subtitles: the sentence as written in one quiet line
#   style         Rona's own default for its styles (the minimal subtitles)
CAPTION_MODES = {"none": "none", "off": "none", "keywords": "keywords", "kinetic": "kinetic", "full": "full", "on": "full",
                 "style": "full"}


def align_voice(job, work=None):
    """align.json for a voice-over made from the script (AI33): the heard words' times with Muse's own CPU (faster-whisper
    base, about 1/8 of real time). -> a note for the log; never raises (the old timing stays)"""
    if (job / "align.json").exists() or not (job / "script.txt").exists():
        return "align.json kept" if (job / "align.json").exists() else "no script.txt"
    hj = read_json(job / "transcript.json", default=None) if (job / "transcript.json").exists() else None
    # (2026-12-16) only a transcript HEARD here (transcribe_local: the user's own voice-over, it carries "language") is final.
    # AI33's own transcript.json is word-timed too, but its times are estimates that ran 1-3 s ahead of the voice (V0004:
    # captions and cuts early all through) - this skip meant the voice was never listened to
    if isinstance(hj, dict) and hj.get("language") and len(_heard(job / "transcript.json")) >= 20:
        return "word-timed transcript.json (heard here)"
    try:
        res = transcribe(argparse.Namespace(job=str(job), keep_script=True, model="base", align=True, work=work))
        return f"aligned: {res.get('words')} words heard"
    except Exception as e:                           # noqa: BLE001 - a help, never a stop
        return f"align failed ({str(e)[:160]}) - the transcript's cues time the words"


def duration_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise StepError("rona_job", f"can't read the voice-over's length: {p}", retry=False)


def job(a):
    mjob = Path(a.job).resolve()
    root = root_of(a)
    voice = mjob / "voice.mp3"
    if not voice.exists():
        raise StepError("rona_job", f"no voice.mp3 in {mjob}", retry=False)
    st = read_json(mjob / "style.json", default=None)
    if not st:
        raise StepError("rona_job", "no style.json: run pick-style first", retry=False)
    slug = mjob.name
    pdir = root / "projects" / slug
    pdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(voice, pdir / "voice.mp3")
    if (mjob / "script.txt").exists():
        shutil.copy2(mjob / "script.txt", pdir / "script.txt")
    dur = duration_of(voice)
    log(f"words: {align_voice(mjob, getattr(a, 'work', None))}")
    ws, how = words_json(mjob, dur)
    write_json(pdir / "words.json", {"duration": round(dur, 2), "audio": str(pdir / "voice.mp3"), "words": ws})
    mode = CAPTION_MODES.get(a.captions, "full")
    opts = {"accent": ACCENT, "captions": mode in ("kinetic", "full"), "caption_mode": mode, "auto_approve": True,
            "style": st["style"], "style_name": st.get("name"), "format": "long", "channel": "", "voice": "",
            "rules": (a.rules or "").strip()[:3000], "sfx": a.sfx == "on", "ai_broll": 0 if a.ai_broll == "off" else a.ai_broll, "runner": "claude", "license": a.licence,
            "match": a.match, "effort": a.effort}
    old = read_json(pdir / "job.json", default={}) or {}
    j = {**old, "id": slug, "slug": slug, "title": a.title or old.get("title") or slug, "audio": "voice.mp3",
         "audio_seconds": round(dur, 2), "options": {**(old.get("options") or {}), **opts},
         "created": old.get("created") or time.time(), "status": old.get("status") or "running",
         "stage": old.get("stage") or "plan", "muse_job": str(mjob)}
    write_json(pdir / "job.json", j)
    return {"project": str(pdir), "slug": slug, "style": st["style"], "words": len(ws), "timing": how,
            "duration": round(dur, 2)}


def run(a):
    root = root_of(a)
    if not (root / "studio").exists():
        raise StepError("rona_setup", f"no engine root at {root}: run `rona_engine.py setup` first", retry=False)
    py = os.environ.get("RONA_PYTHON") or sys.executable
    cmd = [py, "-m", a.module, *a.args]
    log("rona: " + " ".join(cmd[2:]))
    t0 = time.time()
    p = subprocess.run(cmd, cwd=root, env=env_of(root))
    if p.returncode:
        raise StepError(a.module.split(".")[-1], f"`{' '.join(cmd[2:])}` exited {p.returncode} (its output is above)",
                        retry=True)
    return {"module": a.module, "seconds": round(time.time() - t0, 1)}


def deliver(a):
    """the finished Rona video -> the Muse job folder, where the upload step takes it: out/video.mp4 (the sound pass's
    <ID>_sd.mp4, else the plain render), CREDITS.md (Rona's footage credits + the music / sound credits), and the final QC"""
    root = root_of(a)
    mjob = Path(a.job).resolve()
    slug = mjob.name
    out = root / "projects" / slug / "out"
    src = out / f"{slug}_sd.mp4"
    if not src.exists():
        if a.need_sound:
            raise StepError("rona_deliver", f"no sound pass yet: {src.name} is missing (run the sound pass first)", retry=False)
        src = out / f"{slug}.mp4"
    if not src.exists():
        raise StepError("rona_deliver", f"no rendered video in {out} (run render_parts first)", retry=False)
    py = os.environ.get("RONA_PYTHON") or sys.executable
    gate = subprocess.run([py, "-m", "studio.cardgate", slug, str(src)], cwd=root, env=env_of(root), capture_output=True,
                          text=True, errors="replace")
    if gate.returncode:
        raise StepError("rona_deliver", "the card gate refused the video: " + (gate.stdout or gate.stderr).strip()[-600:],
                        retry=False)
    qc = subprocess.run([py, "-m", "studio.final_qc", str(src), str(out / "qc_sheet.jpg")], cwd=root, env=env_of(root),
                        capture_output=True, text=True, errors="replace")
    lines = [ln for ln in (qc.stdout or "").splitlines() if ln.strip()]
    (mjob / "out").mkdir(parents=True, exist_ok=True)
    dst = mjob / "out" / "video.mp4"
    shutil.copyfile(src, dst)
    parts = []
    for f in (root / "projects" / slug / "CREDITS.md", root / "projects" / slug / "sound" / "CREDITS.txt"):
        if f.exists():
            parts.append(f.read_text(encoding="utf-8", errors="replace").strip())
    (mjob / "CREDITS.md").write_text(chr(10).join(["", ""]).join(parts) + chr(10), encoding="utf-8")
    if (out / "qc_sheet.jpg").exists():
        shutil.copyfile(out / "qc_sheet.jpg", mjob / "out" / "qc_sheet.jpg")
    # the credits that belong in the video's description: the free-licence sources (Rona's Sources table, every row whose
    # licence is not "NO free licence") + the music / sound credits - never Rona's private checklist of claimable clips
    rows = []
    cred = root / "projects" / slug / "CREDITS.md"
    for ln in (cred.read_text(encoding="utf-8", errors="replace").splitlines() if cred.exists() else []):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 5 and c[0].isdigit() and "no free licence" not in c[-1].lower() and c[-1]:
            rows.append(f'"{c[1]}" by {c[2]} ({c[-1]}) {c[3]}')
    snd = root / "projects" / slug / "sound" / "CREDITS.txt"
    extra = [ln.strip() for ln in snd.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]         if snd.exists() else []
    seen = []
    for r in rows + extra:
        if r not in seen:
            seen.append(r)
    (mjob / "description_credits.txt").write_text(("Credits:" + chr(10) + chr(10).join(seen) + chr(10)) if seen else "",
                                                   encoding="utf-8")
    dur = next((float(x.split("=")[1]) for ln in lines for x in ln.split(" | ") if x.startswith("duration=")), None)
    free = next((ln for ln in parts[0].splitlines() if "carry no free licence" in ln), "") if parts else ""
    return {"video": str(dst), "from": src.name, "mb": round(dst.stat().st_size / 1e6, 1), "duration": dur,
            "qc": lines, "card_gate": "ok", "not_free_licence": free.strip()}


ENGINE_STEP = re.compile(r"-m\s+studio\.(fetch|review|render_parts|renderdoctor|sounddesign|plan_agents)\b|(archive)_films\.py")


def _engine_procs(slug):
    """[(pid, module)] of the engine steps running for this video (any python -m studio.<step> ... <slug> ...), read from /proc"""
    out = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            args = (d / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        cmd = " ".join(x.decode("utf-8", "replace") for x in args if x)
        m = ENGINE_STEP.search(cmd)
        if m and slug in cmd.split():
            out.append((int(d.name), m.group(1) or m.group(2)))
    return out


def _last_progress(root, slug):
    """the newest [progress] / [review] / [render] line of the video's logs (what the step is doing now)"""
    best, t = "", 0.0
    for f in list((root / "projects" / slug).glob("*.log")) + list((root.parent / "jobs" / slug / "logs").glob("*.log")):
        try:
            if f.stat().st_mtime < t:
                continue
            lines = [ln for ln in f.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
                     if ln.startswith(("[progress]", "[review]", "[render]", "[doctor]")) or "] [archive] " in ln]
        except OSError:
            continue
        if lines:
            best, t = f"{f.name}: {lines[-1][:240]}", f.stat().st_mtime
    return best


def wait(a):
    """blocks until the video's background engine steps (fetch, review redo, render_parts, the doctor, the sound pass) have ended,
    at most --max-min minutes -> {"state": "done" | "running", ...}. Run it as Muse's own background command after starting a
    detached step: its end wakes the run. Found in the second Muse test: a Muse turn ends when it replies, and a detached process
    that finishes wakes nothing (the redo was done at 15:18; the run went on at 16:21, when a person wrote)"""
    if not Path("/proc").exists():
        raise StepError("rona_wait", "wait reads /proc: it runs on Muse (Linux) only", retry=False)
    root = root_of(a)
    start = time.time()
    seen = set()
    last_said = 0.0
    while True:
        procs = _engine_procs(a.slug)
        seen.update(m for _, m in procs)
        if not procs:
            state = "done"
            break
        if time.time() - start > a.max_min * 60:
            state = "running"
            break
        if time.time() - last_said > 300:               # a line every 5 min: the command's own output shows it is alive
            log(f"{a.slug}: {', '.join(sorted(set(m for _, m in procs)))} running ({(time.time() - start) / 60:.0f} min) - "
                + (_last_progress(root, a.slug) or "no progress line yet"))
            last_said = time.time()
        time.sleep(max(5, a.every))
    return {"slug": a.slug, "state": state, "waited_min": round((time.time() - start) / 60, 1),
            "steps_seen": sorted(seen), "last": _last_progress(root, a.slug),
            "next": "the step ended: read its result (app.status check / its log), then go on" if state == "done"
            else "still running: run wait again (as a background command)"}


REDO_MAX = 60          # about 2.5 h on Muse: a redo searches hard shots at ~2.5 min each (V0003: 104 misses = ~4 h + 3.5 h render;
#                        2026-12-16: 40 left V0004 with 102 empty shots - 60 still ends well inside the 12 h between schedule slots)


def redo_pick(a):
    """the review's misses ranked for a capped redo -> {"redo": "3,7,..." (the --max worst), "left": [...]}. Worst first: no
    footage at all, then hard misses, then soft; within each the longest on screen. The left ones keep their clip and go on to
    hardmiss / cards. Found in the third Muse test: a hard topic (1919) gave 104 misses, ~4 h of redo, and the video would
    have run past the next schedule slot."""
    proj = root_of(a) / "projects" / a.slug
    plan = json.loads((proj / "plan.json").read_text(encoding="utf-8"))
    try:
        misses = json.loads((proj / "review" / "misses.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise StepError("rona_redo_pick", f"no review/misses.json for {a.slug}: run the review's merge first", retry=False)
    shots = plan.get("shots") or []
    try:                                                # shots the archive step filled: they go to the 2nd look, not the redo
        filled = set(json.loads((proj / "review" / "archive.json").read_text(encoding="utf-8")).get("filled") or {})
    except (OSError, ValueError, AttributeError):
        filled = set()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from people_photos import person_shots                 # the people step's portraits stay (the reviewer reads the line)
    people = person_shots(proj)
    filled |= people
    try:
        total = float(json.loads((proj / "words.json").read_text(encoding="utf-8"))["duration"]) + 0.4
    except (OSError, ValueError, KeyError):
        total = (shots[-1]["start"] + 4.0) if shots else 0.0
    dur = {str(s["id"]): (shots[i + 1]["start"] if i + 1 < len(shots) else total) - s["start"] for i, s in enumerate(shots)}
    rows = []
    for m in misses if isinstance(misses, list) else []:
        if m.get("ok"):
            continue
        sid = str(m.get("id", "")).lstrip("#")
        if not sid.isdigit() or sid in filled:
            continue
        none = "no footage" in str(m.get("problem", "")).lower()
        rank = 0 if none else 1 if m.get("severity") == "hard" else 2
        rows.append((rank, -dur.get(sid, 0.0), int(sid)))
    rows.sort()
    ids = [r[2] for r in rows]
    take, left = ids[:a.max], ids[a.max:]
    return {"slug": a.slug, "misses": len(ids), "redo": ",".join(map(str, take)), "redo_count": len(take),
            "left": left, "archive_filled": sorted(int(x) for x in filled - people), "person_shots": sorted(int(x) for x in people), "next": (f"rona_engine.py run studio.review redo {a.slug} {','.join(map(str, take))} --detach"
                                   if take else "nothing to redo")}


def archive(a):
    """free archive films for the review's misses (scripts/archive_films.py): Internet Archive, Wikimedia Commons video and NASA,
    picked by the picture check. --detach: its own process (output in projects/<ID>/archive.log), with `wait` behind it"""
    root = root_of(a)
    if not (root / "studio").exists():
        raise StepError("rona_setup", f"no engine root at {root}: run `rona_engine.py setup` first", retry=False)
    py = os.environ.get("RONA_PYTHON") or sys.executable
    cmd = [py, str(Path(__file__).resolve().parent / "archive_films.py"), a.slug, "--root", str(root), "--max", str(a.max),
           "--max-min", str(a.max_min)]
    if a.ids:
        cmd += ["--ids", a.ids]
    cmd += ["--stage", a.stage]
    env = env_of(root, gate=a.stage != "apply")
    if a.detach:
        logf = root / "projects" / a.slug / "archive.log"
        with open(logf, "ab") as fh:
            p = subprocess.Popen(cmd, cwd=root, env=env, stdout=fh, stderr=fh, stdin=subprocess.DEVNULL, start_new_session=True)
        return {"slug": a.slug, "detached": True, "pid": p.pid, "log": str(logf),
                "next": f"rona_engine.py wait {a.slug} as your own background command; then the last line of {logf.name}"}
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, errors="replace")
    sys.stderr.write(p.stderr[-6000:])
    try:
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except ValueError:
        res = {}
    if not res.get("ok"):
        raise StepError("rona_archive", res.get("error") or f"archive_films.py exited {p.returncode}", retry=bool(res.get("retry", True)))
    res.pop("ok", None)
    return res


def people(a):
    """real people's own photos (scripts/people_photos.py): the first shot where the narrator names a real person who belongs in
    this video shows that person's free-licence photo (Rona's photo treatments put the name tag on it); no free photo = a name
    card. About a minute: run it in the foreground, after the footage and before the first review."""
    root = root_of(a)
    if not (root / "studio").exists():
        raise StepError("rona_setup", f"no engine root at {root}: run `rona_engine.py setup` first", retry=False)
    py = os.environ.get("RONA_PYTHON") or sys.executable
    cmd = [py, str(Path(__file__).resolve().parent / "people_photos.py"), a.slug, "--root", str(root), "--max", str(a.max)]
    if a.dry:
        cmd.append("--dry")
    p = subprocess.run(cmd, cwd=root, env=env_of(root), capture_output=True, text=True, errors="replace", timeout=900)
    sys.stderr.write(p.stderr[-6000:])
    try:
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except ValueError:
        res = {}
    if not res.get("ok"):
        raise StepError("rona_people", res.get("error") or f"people_photos.py exited {p.returncode}", retry=bool(res.get("retry", True)))
    res.pop("ok", None)
    return res


def _engine_run(root, args, gate=False, timeout=1800):
    py = os.environ.get("RONA_PYTHON") or sys.executable
    p = subprocess.run([py] + args, cwd=root, env=env_of(root, gate=gate), capture_output=True, text=True, errors="replace",
                       timeout=timeout)
    sys.stderr.write((p.stdout + p.stderr)[-4000:])
    return p


def aibroll(a):
    """AI images in some b-roll shots, made by Muse's own image tool (AI33 is only the voice). pick: Rona's studio.aibroll picks
    the shots (never a real person, a brand or evidence) and writes one prompt each -> the list Muse makes the pictures from,
    each saved as <dir>/<n>.png. add: every picture in <dir> goes into its shot with the credit "AI image (Muse)"."""
    root = root_of(a)
    adir = root / "projects" / a.slug / "ai_broll" / "made"
    if a.stage == "pick":
        p = _engine_run(root, ["-m", "studio.aibroll", "pick", a.slug, "--level", a.level])
        if p.returncode:
            raise StepError("rona_aibroll", f"aibroll pick failed: {(p.stdout + p.stderr).strip()[-300:]}", retry=False)
        rows = (read_json(root / "projects" / a.slug / "ai_broll" / "prompts.json", []) or [])[:max(0, a.max)]
        adir.mkdir(parents=True, exist_ok=True)
        return {"slug": a.slug, "level": a.level, "picked": len(rows), "dir": str(adir),
                "make": [{"n": int(r["n"]), "shot": r["shot"], "save_as": str(adir / f"{int(r['n']):02d}.png"),
                          "prompt": r["prompt"]} for r in rows],
                "next": (f"make each picture with your own image tool (16:9) and save it as its save_as; then rona_engine.py "
                         f"aibroll add {a.slug}") if rows else "nothing to make"}
    rows = {int(r["n"]): r for r in read_json(root / "projects" / a.slug / "ai_broll" / "prompts.json", []) or []}
    made, failed = [], []
    for f in sorted(adir.glob("*")) if adir.exists() else []:
        n = int(f.stem) if f.stem.isdigit() else None
        if n not in rows or f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        q = _engine_run(root, ["-m", "studio.aibroll", "add", a.slug, str(rows[n]["shot"]), str(f), "--via", "muse"])
        if q.returncode:
            failed.append({"shot": rows[n]["shot"], "why": (q.stdout + q.stderr).strip()[-200:]})
        else:
            made.append(rows[n]["shot"])
    return {"slug": a.slug, "added": made, "failed": failed, "missing": sorted(r["shot"] for n, r in rows.items()
                                                                                 if r["shot"] not in made and not any(
                                                                                     x["shot"] == r["shot"] for x in failed))}


def thumbs(a):
    """the video's thumbnails (scripts/thumbs.py make / apply) in the engine's environment (Rona's maker, the picture check)"""
    root = root_of(a)
    args = [str(Path(__file__).resolve().parent / "thumbs.py"), a.stage, a.slug, "--root", str(root), "--job", str(Path(a.job).resolve())]
    if a.stage == "make":
        args += ["--title", a.title, "--words", a.words] + (["--ai-dir", str(Path(a.ai_dir).resolve())] if a.ai_dir else [])
    p = _engine_run(root, args, gate=True)
    try:
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except ValueError:
        res = {}
    if not res.get("ok"):
        raise StepError("rona_thumbs", res.get("error") or f"thumbs.py exited {p.returncode}", retry=bool(res.get("retry", True)))
    res.pop("ok", None)
    return res


_TOOLS_PY = r"""
import sys, json, tempfile, os, requests
from studio import fetch as F
import yt_dlp
out = {}
def _bot(e):                       # YouTube answered with its bot check: the connection (and its card) went through
    return "not a bot" in str(e) or "Sign in to confirm" in str(e)
vid = None
try:
    hits = F._yt_search("public domain film 1920s", 3, True)             # Rona's own search: www.youtube.com
    out["search"] = len(hits)
    vid = next((h.get("id") for h in hits if h.get("id")), None)
except Exception as e:
    out["search"] = "bot-check" if _bot(e) else type(e).__name__
if vid:
    try:
        out["thumbnail"] = requests.get(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", timeout=20).status_code
    except Exception as e:
        out["thumbnail"] = type(e).__name__
    d = tempfile.mkdtemp()
    o = {**F._yt_base(False), "format": "worst[ext=mp4]/worst", "outtmpl": os.path.join(d, "t.%(ext)s"), "sleep_interval": 0,
         "max_sleep_interval": 0, "download_ranges": yt_dlp.utils.download_range_func(None, [(0, 2)])}
    try:
        with yt_dlp.YoutubeDL(o) as y:                                     # the downloader itself: googlevideo.com
            y.download([f"https://www.youtube.com/watch?v={vid}"])
        out["download"] = sum(f.stat().st_size for f in __import__("pathlib").Path(d).iterdir())
    except Exception as e:
        out["download"] = "bot-check" if _bot(e) else type(e).__name__
Q = "Apollo 11 moon landing"                                              # a real topic search on every source a run uses:
H = {"User-Agent": "RonaMuseAutopilot/1.0 (setup check)"}                # Muse cards a real search, not a bare page
for name, url, params in [
        ("commons", "https://commons.wikimedia.org/w/api.php",
         {"action": "query", "list": "search", "srsearch": Q, "srnamespace": 6, "format": "json", "srlimit": 1}),
        ("wikipedia", "https://en.wikipedia.org/w/api.php",
         {"action": "query", "list": "search", "srsearch": "Neil Armstrong", "format": "json", "srlimit": 1}),
        ("wikidata", "https://www.wikidata.org/w/api.php",
         {"action": "wbsearchentities", "search": "Neil Armstrong", "language": "en", "format": "json", "limit": 1}),
        ("openverse", "https://api.openverse.org/v1/images/", {"q": Q, "page_size": 1}),
        ("archive", "https://archive.org/advancedsearch.php",
         {"q": Q + " AND mediatype:movies", "fl[]": "identifier", "rows": 1, "output": "json"}),
        ("nasa", "https://images-api.nasa.gov/search", {"q": Q, "media_type": "video", "page_size": 1})]:
    try:
        out[name] = requests.get(url, params=params, headers=H, timeout=25).status_code
    except Exception as e:
        out[name] = type(e).__name__
print("TOOLS " + json.dumps(out))
"""


def tools_check(a):
    """the cards netcheck cannot raise: Muse asks again, with its own "Access ..." and "HTTPS/TLS connection to ..." cards, when
    the real tools connect (found in the live install: netcheck's plain requests passed at setup, then the first run met two new
    YouTube cards from Rona's search and from yt-dlp, then wikimedia / wikipedia / youtube.com while the footage step searched
    in the background: Muse judges each request, so a bare page passes and a real topic search is asked). So setup runs Rona's own
    YouTube search, a thumbnail, a 2-second yt-dlp download and one real topic search on every footage and people source, and
    keeps trying while a card waits (`--wait` seconds), so every card comes while the user is there."""
    root = root_of(a)
    end = time.time() + a.wait
    tries = 0
    while True:
        tries += 1
        try:
            p = _engine_run(root, ["-c", _TOOLS_PY], timeout=300)
            line = next((l for l in p.stdout.splitlines() if l.startswith("TOOLS ")), "")
            why = (p.stderr or p.stdout).strip().splitlines()[-1:] if p.returncode else []
        except subprocess.TimeoutExpired:
            line, why = "", ["timed out"]
        got = json.loads(line[6:]) if line else {}
        src = ("commons", "wikipedia", "wikidata", "openverse", "archive", "nasa")
        yt = got.get("search") == "bot-check" or (got.get("thumbnail") == 200 and (isinstance(got.get("download"), int)
                                                                            or got.get("download") == "bot-check"))
        if yt and all(got.get(k) == 200 for k in src):           # a bot check still means YouTube answered (no card waiting)
            return {"tries": tries, **got}           # main_wrap adds "ok" (found live: a second "ok" was a TypeError)
        if time.time() + 20 > end:
            raise StepError("tools-check", f"{(why[0] if why else 'no download')[:300]} | {json.dumps(got)} | a card may still be "
                            "waiting: choose Always allow this site, then run tools-check again")
        log(f"tools-check: try {tries} not through yet ({(why[0] if why else got)!s:.120}) - a card may be waiting")
        time.sleep(15)


def transcribe(a):
    """the user's own voice-over -> transcript.json + script.txt with Muse's CPU (scripts/transcribe_local.py): no AI33. The
    first time: faster-whisper into rona_pylib (about 60 MB)"""
    root = root_of(a)
    lib = pylib_of(root)
    lib.mkdir(parents=True, exist_ok=True)
    if _missing(lib, ["faster-whisper>=1.0"]):
        _pip(lib, ["faster-whisper>=1.0"])
    args = [str(Path(__file__).resolve().parent / "transcribe_local.py"), "--job", str(Path(a.job).resolve()), "--model", a.model]
    args += ["--keep-script"] if a.keep_script else []
    args += ["--align"] if getattr(a, "align", False) else []
    p = _engine_run(root, args, timeout=3600)
    try:
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except ValueError:
        res = {}
    if not res.get("ok"):
        raise StepError("rona_transcribe", res.get("error") or f"transcribe_local.py exited {p.returncode}", retry=False)
    res.pop("ok", None)
    return res


def screen(a):
    """the last picture check before the render (scripts/screen_check.py): hotline signs, old films' title cards, gore, guns
    pointed at the camera, logos"""
    root = root_of(a)
    args = [str(Path(__file__).resolve().parent / "screen_check.py"), a.slug, "--root", str(root)]
    args += ["--hardmiss"] if a.hardmiss else []
    args += ["--drop"] if a.drop else []
    args += ["--budget", str(a.budget)]
    p = _engine_run(root, args, gate=True)
    try:
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except ValueError:
        res = {}
    if not res.get("ok"):
        raise StepError("rona_screen", res.get("error") or f"screen_check.py exited {p.returncode}", retry=False)
    res.pop("ok", None)
    return res


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", help="the work folder (default ~/workspace/rona-video-autopilot)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup")
    p = sub.add_parser("deps")
    p.add_argument("--gate", choices=["on", "off", "keep"], default="keep",
                   help="the picture check (SigLIP on CPU): on installs it, off switches it off, keep leaves it as it is")
    sub.add_parser("styles")
    sub.add_parser("render-tools")
    p = sub.add_parser("deliver")
    p.add_argument("--job", required=True, help="the Muse job folder ($WORK/jobs/<ID>)")
    p.add_argument("--need-sound", action="store_true", help="refuse a video without its sound pass")
    p = sub.add_parser("pick-style")
    p.add_argument("--job", required=True)
    p.add_argument("--style", default="")
    p.add_argument("--fits", default="", help="comma list: the styles whose niche fits this video (the pick is random "
                   "among them, never one of the channel's last 3)")
    p = sub.add_parser("job")
    p.add_argument("--job", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--captions", choices=sorted(CAPTION_MODES), default="off")
    p.add_argument("--sfx", choices=["on", "off"], default="on")
    p.add_argument("--licence", choices=["auto", "cc", "any"], default="cc")
    p.add_argument("--match", choices=["exact", "fast"], default="exact")
    p.add_argument("--effort", choices=["full", "fast"], default="full")
    p.add_argument("--ai-broll", choices=["off", "few", "some"], default="off")
    p.add_argument("--rules", default="", help="the row's Notes + Settings.channel_notes: Rona's member rules (they beat the "
                   "style's defaults)")
    p = sub.add_parser("redo-pick")
    p.add_argument("slug")
    p.add_argument("--max", type=int, default=REDO_MAX, help="the most shots one redo searches again")
    p = sub.add_parser("archive")
    p.add_argument("slug")
    p.add_argument("--max", type=int, default=REDO_MAX, help="the most misses tried")
    p.add_argument("--ids", default="", help="only these shots")
    p.add_argument("--max-min", type=float, default=40, help="stop trying new shots after this many minutes")
    p.add_argument("--detach", action="store_true", help="its own process, output in projects/<ID>/archive.log")
    p.add_argument("--stage", choices=["find", "apply", "all"], default="find",
                   help="find: cut up to 3 moments a shot for a worker's pick (review/archive_pick.prompt.md); apply: fill the "
                        "picked ones; all: the picture check alone picks (no look)")
    p = sub.add_parser("aibroll")
    p.add_argument("stage", choices=["pick", "add"])
    p.add_argument("slug")
    p.add_argument("--level", choices=["few", "some"], default="few")
    p.add_argument("--max", type=int, default=10, help="the most pictures (Settings ai_images_max_per_video)")
    p = sub.add_parser("thumbs")
    p.add_argument("stage", choices=["make", "apply"])
    p.add_argument("slug")
    p.add_argument("--job", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--words", default="")
    p.add_argument("--ai-dir", default="", help="pictures Muse made with its own image tool")
    p = sub.add_parser("transcribe")
    p.add_argument("--job", required=True)
    p.add_argument("--keep-script", action="store_true")
    p.add_argument("--align", action="store_true", help="only align.json (an AI33 voice-over's heard word times)")
    p.add_argument("--model", default="base")
    p = sub.add_parser("screen")
    p.add_argument("slug")
    p.add_argument("--hardmiss", action="store_true")
    p.add_argument("--drop", action="store_true")
    p.add_argument("--budget", type=int, default=480, help="seconds of looking a call (then done:false - run it again)")
    p = sub.add_parser("people")
    p.add_argument("slug")
    p.add_argument("--max", type=int, default=8, help="the most people shown")
    p.add_argument("--dry", action="store_true", help="only say who and which photo, change nothing")
    p = sub.add_parser("wait")
    p.add_argument("slug", help="the video's ID (V0002)")
    p.add_argument("--max-min", type=float, default=45, help="return 'running' after this long (then run it again)")
    p.add_argument("--every", type=float, default=20, help="seconds between checks")
    p = sub.add_parser("tools-check")
    p.add_argument("--wait", type=int, default=300)
    p = sub.add_parser("run")
    p.add_argument("module")
    p.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    return {"setup": setup, "deps": deps, "styles": styles, "pick-style": pick_style, "job": job, "run": run,
            "render-tools": render_tools, "deliver": deliver, "wait": wait, "redo-pick": redo_pick, "archive": archive,
            "people": people, "aibroll": aibroll, "thumbs": thumbs, "screen": screen, "transcribe": transcribe,
            "tools-check": tools_check}[a.cmd](a)


if __name__ == "__main__":
    main_wrap(cli)
