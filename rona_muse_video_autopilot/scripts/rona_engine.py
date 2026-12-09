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
HAND_BUILT = {"hookdoc": "Viet Documentary is built by hand with studio.hookdoc, not the shot planner"}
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
ASSET_PARTS = {"fonts": "fonts.zip"}


def install_assets(root):
    import zipfile
    lib = root / "library"
    mark = lib / ".assets.json"
    have = read_json(mark, {}) or {}
    got = []
    for folder, name in ASSET_PARTS.items():
        if have.get(folder) == ASSET_TAG and any((lib / folder).glob("*.*")):
            continue
        tmp = root.parent / "tools" / f"asset_{name}"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        download(ASSET_URL.format(tag=ASSET_TAG, name=name), tmp, "rona_assets", max_mb=600)
        with zipfile.ZipFile(tmp) as z:
            bad = [n for n in z.namelist() if n.startswith(("/", "\\")) or ".." in Path(n).parts]
            if bad:
                raise StepError("rona_assets", f"{name} holds unsafe paths: {bad[:3]}", retry=False)
            z.extractall(lib / folder)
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
}


def gate_ready(root):
    """the picture check (SigLIP) can run: its packages import from rona_pylib"""
    r = subprocess.run([sys.executable, "-c", "import torch, transformers"], env=env_of(root, gate=False),
                       capture_output=True, text=True)
    return r.returncode == 0


def env_of(root, gate=None):
    e = dict(os.environ)
    e["PYTHONPATH"] = os.pathsep.join([str(root), str(pylib_of(root))] + ([e["PYTHONPATH"]] if e.get("PYTHONPATH") else []))
    e.setdefault("PYTHONIOENCODING", "utf-8")
    e["RONA_RUNNER"] = "muse"
    for k, v in MUSE_ENV.items():
        e.setdefault(k, v)
    e["HF_HOME"] = str(root.parent / "tools" / "hf")      # the picture check's model, kept across restarts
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


MODULE_OF = {"Pillow": "PIL", "google-genai": "google.genai", "opencv-python-headless": "cv2", "yt-dlp": "yt_dlp",
             "open-clip-torch": "open_clip", "scikit-learn": "sklearn"}
TORCH_CPU = "https://download.pytorch.org/whl/cpu"    # the picture check runs on Muse's CPU: the small CPU-only torch


def _reqs(name):
    out = []
    for ln in (ENGINE / name).read_text(encoding="utf-8").splitlines():
        p = ln.split("#")[0].strip()
        if p:
            out.append(p)
    return out


def _pip(lib, pkgs, *extra):
    log("installing into " + str(lib) + ": " + " ".join(pkgs))
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--upgrade", "--target", str(lib), *extra, *pkgs],
                       capture_output=True, text=True)
    if r.returncode:
        raise StepError("rona_deps", "pip failed: " + (r.stderr or r.stdout or "").strip()[-400:], retry=True)


def deps(a):
    """pip install the engine's packages into rona_pylib; a package that imports already is left alone, except yt-dlp:
    upgraded once a day (YouTube changes often; an old yt-dlp gets 360p or nothing). --gate on: also the picture check
    (CPU torch + transformers, ~1 GB with its model); off: it is switched off (RONA_NO_GATE)"""
    root = root_of(a)
    lib = pylib_of(root)
    lib.mkdir(parents=True, exist_ok=True)
    env = env_of(root, gate=False)
    pkgs = _reqs("requirements-muse.txt")

    def missing_of(lst):
        miss = []
        for p in lst:
            name = re.split(r"[<>=\[ ]", p)[0]
            r = subprocess.run([sys.executable, "-c", f"import {MODULE_OF.get(name, name.replace('-', '_'))}"], env=env,
                               capture_output=True, text=True)
            if r.returncode:
                miss.append(p)
        return miss
    installed = []
    miss = missing_of(pkgs)
    stamp = root.parent / "tools" / "ytdlp_upgraded"
    if not stamp.exists() or time.time() - stamp.stat().st_mtime > 86400:
        miss += [p for p in pkgs if p.startswith("yt-dlp") and p not in miss]
    if miss:
        _pip(lib, miss)
        installed += miss
    if any(p.startswith("yt-dlp") for p in miss) or not stamp.exists():
        stamp.write_text(time.strftime("%Y-%m-%d %H:%M"))
    flag = root.parent / "tools" / "rona_gate_on"
    gate = "unchanged"
    if a.gate == "on":
        gm = missing_of(_reqs("requirements-gate.txt"))
        torch = [p for p in gm if p.startswith("torch")]
        if torch:
            _pip(lib, torch, "--index-url", TORCH_CPU)
        rest = [p for p in gm if not p.startswith("torch")]
        if rest:
            _pip(lib, rest)
        installed += gm
        if not gate_ready(root):
            flag.unlink(missing_ok=True)
            raise StepError("rona_deps", "the picture check's packages installed but do not import (torch / transformers)",
                            retry=True)
        flag.write_text("on")
        gate = "on"
    elif a.gate == "off":
        flag.unlink(missing_ok=True)
        gate = "off"
    return {"pylib": str(lib), "installed": installed, "picture_check": "on" if flag.exists() else "off", "gate": gate}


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
    job = Path(a.job)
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


def words_json(job, duration):
    """Rona's words.json ({"duration", "audio", "words": [{"w", "s", "e"}]}) from what AI33 gave: word timings when the
    transcript has them, else the script's words spread over the transcript's cues (Muse plan.py's anchors)"""
    import plan as MP   # Muse's own transcript readers (transcript.srt / transcript.json)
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
    ws, how = words_json(mjob, dur)
    write_json(pdir / "words.json", {"duration": round(dur, 2), "audio": str(pdir / "voice.mp3"), "words": ws})
    opts = {"accent": ACCENT, "captions": a.captions == "on", "auto_approve": True,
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


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", help="the work folder (default ~/workspace/rona-video-autopilot)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup")
    p = sub.add_parser("deps")
    p.add_argument("--gate", choices=["on", "off", "keep"], default="keep",
                   help="the picture check (SigLIP on CPU): on installs it, off switches it off, keep leaves it as it is")
    sub.add_parser("styles")
    p = sub.add_parser("pick-style")
    p.add_argument("--job", required=True)
    p.add_argument("--style", default="")
    p.add_argument("--fits", default="", help="comma list: the styles whose niche fits this video (the pick is random "
                   "among them, never one of the channel's last 3)")
    p = sub.add_parser("job")
    p.add_argument("--job", required=True)
    p.add_argument("--title", default="")
    p.add_argument("--captions", choices=["on", "off"], default="off")
    p.add_argument("--sfx", choices=["on", "off"], default="on")
    p.add_argument("--licence", choices=["auto", "cc", "any"], default="auto")
    p.add_argument("--match", choices=["exact", "fast"], default="exact")
    p.add_argument("--effort", choices=["full", "fast"], default="full")
    p.add_argument("--ai-broll", choices=["off", "few", "some"], default="off")
    p.add_argument("--rules", default="", help="the row's Notes + Settings.channel_notes: Rona's member rules (they beat the "
                   "style's defaults)")
    p = sub.add_parser("run")
    p.add_argument("module")
    p.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    return {"setup": setup, "deps": deps, "styles": styles, "pick-style": pick_style, "job": job, "run": run}[a.cmd](a)


if __name__ == "__main__":
    main_wrap(cli)
