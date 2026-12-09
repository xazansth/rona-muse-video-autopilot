# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx render path: one JOB = a time range of one speaker video + the talkfx beats inside it -> an opaque H.264 clip of the
speaker with the effects burnt in (no audio), dropped into the engine's page like a react / split / b-roll clip.

JOB (dict / json; every time in seconds on the VIDEO's own timeline = the output timeline for face.mp4 / base.mp4):
  video     the speaker video (facecam face.mp4, clipper base.mp4, any clip for demos)
  t0, t1    the range to render (frames round(t0 * fps) .. round(t1 * fps) - 1)
  beats     [{"fx": name, "start": s, "end": s, "look"?, ...params}]  (overlapping beats render in ONE pass, camera kinds first)
  out       the mp4 to write (optional with "cache": then <cache>/<key>.mp4 and re-renders are skipped)
  size      [W, H] output size (default: the video's size); "res": short side instead (720 for tests)
  cam       the engine's zoom schedule [[a, b, s0, s1, ox, oy, ease], ...] (video seconds; ox / oy = transform origin 0-1;
            ease linear | inout | power1.inOut | none) - applied to every frame BEFORE the effects so the clip matches the live
            face layer pixel for pixel (facecam #fz 1.0 / punch around 50 % 36 %, clipper #vw 1.0 / 1.11 + punch_end around 50 % 50 %)
  accent    the style's accent colour (#hex)     words  [{w, s, e}] spoken words (video seconds)     emph  accent words
  root      the project folder (images paths are relative to it)     label  a small name tag (reels)     stills  [t, ...] = PNGs only
Encode: libx264 crf 16 veryfast, yuv420p, the source's colour matrix + tags, -g 15 -bf 0, exact frame count (old FFmpeg, no GPU).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib
import json
import os
import subprocess
import sys
import time

import cv2
import numpy as np

from studio.talkfx import core as C
from studio.talkfx import track as T
from studio import cvsafe as CV                         # OpenCV file calls on a non-English folder path (bug, 2026-11-12)

VERSION = 3                                         # 2: streamed render + the group report next to each clip; 3: frame-exact decode
HERE = os.path.dirname(os.path.abspath(__file__))


def probe(path):
    """-> {w, h, fps, dur, matrix, tags}"""
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate,color_space,color_primaries,color_transfer,color_range:format=duration",
                                   "-of", "json", path], capture_output=True, text=True, check=True).stdout)
    s = j["streams"][0]; num, den = s["r_frame_rate"].split("/"); fps = float(num) / float(den or 1)
    cs = s.get("color_space") or "unknown"
    matrix = cs if cs in ("bt709", "bt470bg", "smpte170m", "bt2020nc", "fcc", "smpte240m") else ("bt709" if s["height"] >= 720 or s["width"] >= 1280 else "smpte170m")
    tags = []
    if cs not in ("unknown", "", None):
        tags += ["-colorspace", cs]
    for k, flag in (("color_primaries", "-color_primaries"), ("color_transfer", "-color_trc")):
        v = s.get(k)
        if v and v not in ("unknown", "reserved"):
            tags += [flag, v]
    return {"w": int(s["width"]), "h": int(s["height"]), "fps": fps, "dur": float(j["format"].get("duration") or 0), "matrix": matrix,
            "tags": tags, "range": s.get("color_range") or "tv"}


_SWS = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601", "bt2020nc": "bt2020", "fcc": "fcc", "smpte240m": "smpte240m"}


def out_size(info, job):
    if job.get("size"):
        return int(job["size"][0]) // 2 * 2, int(job["size"][1]) // 2 * 2
    w, h = info["w"], info["h"]
    if job.get("res"):
        r = int(job["res"])
        return (r // 2 * 2, int(round(r * h / w / 2)) * 2) if w <= h else (int(round(r * w / h / 2)) * 2, r // 2 * 2)
    return w // 2 * 2, h // 2 * 2


def decode_iter(path, f0, n, W, H, fps, matrix):
    """frames f0 .. f0 + n - 1 as RGB uint8 (W x H), ONE AT A TIME (a window is never held in memory: 8 s of 1080x1920 is 1.5 GB).
    The video ended early: its last frame is repeated up to n. Close the generator to stop ffmpeg early."""
    sw = _SWS.get(matrix, "bt709")
    # seek half a frame early: ffmpeg drops the frames before -ss, and f0 / fps rounded UP (frame 29 = 0.96667 -> "0.9667") dropped
    # frame f0 itself - every frame of such a window came from the next source frame (its camera one frame behind its picture)
    ss = max(f0 - 0.5, 0.0) / fps
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.6f}", "-i", path, "-frames:v", str(n), "-an",
                          "-vf", f"scale={W}:{H}:flags=bicubic:in_color_matrix={sw}:in_range=tv,format=rgb24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, bufsize=0)
    sz = W * H * 3; got_n = 0; last = None
    try:                                            # readinto on an unbuffered pipe: ~6x faster than read(n) on Windows
        while got_n < n:
            buf = bytearray(sz); mv = memoryview(buf); got = 0
            while got < sz:
                k = p.stdout.readinto(mv[got:])
                if not k:
                    break
                got += k
            if got < sz:
                break
            last = np.frombuffer(buf, np.uint8).reshape(H, W, 3); got_n += 1
            yield last
    finally:
        if p.poll() is None:
            p.kill()
        p.stdout.close(); p.wait()
    while last is not None and got_n < n:           # the video ended early: hold its last frame
        got_n += 1
        yield last


def decode(path, f0, n, W, H, fps, matrix):
    """frames f0 .. f0 + n - 1 as a list of RGB uint8 (W x H) - small ranges / tests only (render() streams)"""
    return list(decode_iter(path, f0, n, W, H, fps, matrix))


def encoder(dst, W, H, fps, info, n):
    sw = _SWS.get(info["matrix"], "bt709")
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{fps:g}", "-i", "-",
                             "-frames:v", str(n), "-vf", f"scale=out_color_matrix={sw}:out_range=tv:flags=bicubic,format=yuv420p", "-c:v", "libx264",
                             "-preset", "veryfast", "-crf", "16", "-g", "15", "-bf", "0", *info["tags"], "-an", "-movflags", "+faststart", dst],
                            stdin=subprocess.PIPE)


# ================================================================ zoom schedule
def _ease(kind, p):
    """GSAP's eases (the page's timeline): none / linear, powerN.in|out|inOut (N+1 = the exponent), sine.*, expo.out"""
    p = C.clamp(p)
    k = str(kind or "none").lower()
    if k in ("linear", "none"):
        return p
    k = {"inout": "power1.inout", "out": "power2.out"}.get(k, k)
    if k.startswith("power"):
        try:
            n = int(k[5]) + 1
        except (IndexError, ValueError):
            n = 2
        mode = k.split(".", 1)[1] if "." in k else "out"
        if mode == "in":
            return p ** n
        if mode == "out":
            return 1 - (1 - p) ** n
        return (2 * p) ** n / 2 if p < 0.5 else 1 - (2 - 2 * p) ** n / 2
    if k == "sine.inout":
        return -(np.cos(np.pi * p) - 1) / 2
    if k == "sine.in":
        return 1 - np.cos(p * np.pi / 2)
    if k == "sine.out":
        return float(np.sin(p * np.pi / 2))
    if k == "expo.out":
        return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)
    return C.ease_inout(p)


def cam_at(cam, t):
    """(scale, ox, oy) of the engine's zoom schedule at video second t (the LAST entry covering t wins, like GSAP's later tweens).
    An entry [a, b, s0, s1, ox, oy, ease, dur] runs a dur-long tween from a and covers a..b (a later move may cut it short)"""
    s, ox, oy = 1.0, 0.5, 0.5
    for a, b, s0, s1, x, y, *e in cam or ():
        if a - 1e-6 <= t < b - 1e-6:
            dur = e[1] if len(e) > 1 and e[1] else (b - a)
            s = s0 + (s1 - s0) * _ease(e[0] if e else "linear", (t - a) / max(dur, 1e-6)); ox, oy = x, y
    return float(s), ox, oy


def apply_cam(img, m, face, s, ox, oy, W, H):
    """the engine's zoom at this frame -> (img, m, face, M | None) (M = the 2x3 affine, for the other people's faces + matte)"""
    if abs(s - 1) < 1e-4:
        return img, m, face, None
    cx, cy = ox * W, oy * H
    M = np.float32([[s, 0, (1 - s) * cx], [0, s, (1 - s) * cy]])
    img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    m = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR)
    fx, fy, fw = face
    return img, m, (cx + (fx - cx) * s, cy + (fy - cy) * s, fw * s), M


# ================================================================ cache key
def code_sig():
    h = hashlib.sha1()
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py") and f not in ("__main__.py",):
            h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()[:12]


def job_key(job, info, W, H):
    imgs = []
    for b in job["beats"]:
        try:
            for p in C.image_files(b.get("images"), job.get("root")):
                imgs.append((os.path.basename(p), os.path.getsize(p), int(os.path.getmtime(p))))
        except C.Refuse:
            pass
    key = {"v": VERSION, "code": code_sig(), "video": T.video_hash(job["video"]), "t0": round(job["t0"], 4), "t1": round(job["t1"], 4),
           "W": W, "H": H, "cam": job.get("cam"), "beats": job["beats"], "accent": job.get("accent"), "emph": job.get("emph"),
           "words": [w for w in job.get("words") or [] if w["e"] > job["t0"] and w["s"] < job["t1"]], "imgs": imgs, "label": job.get("label"),
           "matte": os.environ.get("RONA_TALKFX_MATTE", "auto")}
    return hashlib.sha1(json.dumps(key, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ================================================================ render
def prepare(job, registry):
    """beats -> [Fx] (aliases / looks resolved, refusals raised as Refuse before any decoding)"""
    fxs = []
    for d in job["beats"]:
        d = dict(d)
        name, look = registry.resolve(d["fx"])
        if look and not d.get("look"):
            d["look"] = look
        spec = registry.get(name)
        d["fx"] = name
        fxs.append((d, spec))
    return fxs


GROUP_FRAMES, GROUP_AREA = 0.15, 0.08       # another sizeable face in >= 15 % of the frames, or other people over >= 8 % of the frame
HIDDEN_WARN, HIDDEN_SKIP = 0.2, 0.4         # share of an effect's behind-the-speaker content the OTHER people hide: warn / skip


def report(path):
    """the render's report next to its clip (<clip>.json): {"group": {frames, area}, "hidden": {fx: share}, "warn": [...]} or {}"""
    try:
        return json.load(open(path + ".json", encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return {}


def hidden_fx(rep):
    """the effects of a report whose content mostly sits behind OTHER people (nobody can read it) -> [(fx, share)]"""
    return [(k, v) for k, v in (rep.get("hidden") or {}).items() if v >= HIDDEN_SKIP]


def render(job, log=print):
    """render one job -> the mp4 path (or the list of still PNGs). Raises C.Refuse when an effect refuses.
    Two streamed passes, so memory does not grow with the window's length: (1) the analysis frames -> person mattes (uint8) + faces
    (track.analyse), (2) the full-size frames one at a time -> effects -> the encoder. Next to the clip: <clip>.json = the group
    check (other people in frame, how much of each effect's content behind the speaker they hide; render() logs a WARNING)."""
    from studio import talkfx as R
    t_start = time.time()
    info = probe(job["video"]); fps = info["fps"]
    W, H = out_size(info, job)
    aspect = "9:16" if W < H else "16:9"
    f0 = int(round(float(job["t0"]) * fps)); f1 = int(round(float(job["t1"]) * fps)); n = max(1, f1 - f0)
    stills = job.get("stills")
    out = job.get("out")
    if not stills and not out and not job.get("cache"):
        raise ValueError("a talkfx job needs \"out\" or \"cache\"")
    if not stills:
        if job.get("cache"):
            os.makedirs(job["cache"], exist_ok=True)
            cached_mp4 = os.path.join(job["cache"], job_key(job, info, W, H) + ".mp4")
            if os.path.exists(cached_mp4) and os.path.getsize(cached_mp4) > 1000:
                for line in report(cached_mp4).get("warn") or ():
                    log(line)
                if out and os.path.abspath(out) != os.path.abspath(cached_mp4):
                    _copy_with_report(cached_mp4, out)
                    return out
                return cached_mp4
            out = out or cached_mp4
            target = cached_mp4
        else:
            target = out
    pairs = prepare(job, R)
    fxs = []
    for d, spec in pairs:
        prob = R.check(spec, d, aspect=aspect, root=job.get("root"))
        if prob:
            raise C.Refuse(prob)
        e = C.Fx(d, spec, words=job.get("words"), emph=job.get("emph"))
        if "images" in spec.needs:
            e.cards = C.load_images(d.get("images"), job.get("root"))
        fxs.append(e)
    # ---- pass 1: analysis frames (540 short side) -> mattes + faces, streamed
    aw, ah = T.analysis_size(W, H)
    gen = decode_iter(job["video"], f0, n, aw, ah, fps, info["matrix"])
    try:
        an = T.analyse(job["video"], f0, gen, n, fps, log=log)
    finally:
        gen.close()
    mts, fcs, oth, omask, eng = an["mattes"], an["faces"], an["others"], an["omask"], an["eng"]
    sc = W / aw
    accent = C.rgb(job.get("accent"), (255, 214, 10))
    stills_f = sorted({int(round(float(s) * fps)) - f0 for s in stills}) if stills else None
    enc = None if stills else encoder(target + ".part.mp4", W, H, fps, info, n)
    written = []
    order = lambda e: C.KIND_ORDER.get(e.spec.kind_of(e.o), 2)
    gen = decode_iter(job["video"], f0, n, W, H, fps, info["matrix"])
    i = -1
    try:
        for i, frame in enumerate(gen):              # ---- pass 2: full-size frames, one at a time
            t = (f0 + i) / fps
            act = sorted([e for e in fxs if e.start - 1e-6 <= t < e.end - 1e-6], key=order)
            if stills_f is not None and i > stills_f[-1]:
                break
            img = frame
            if act or job.get("cam") or job.get("label"):
                c = C.Ctx(); c.W, c.H, c.fps, c.t = W, H, fps, t
                c.D = min(W, 0.75 * H); c.accent = accent; c.words = job.get("words") or ()
                c.img = frame.astype(np.float32) / 255.0
                c.m = cv2.resize(mts[i], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
                c.others = [(x * sc, y * sc, w * sc) for x, y, w in oth[i]]
                c.mo = None if omask[i] is None else cv2.resize(omask[i], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
                face = (fcs[i][0] * sc, fcs[i][1] * sc, max(fcs[i][2] * sc, W * 0.05))
                s, ox, oy = cam_at(job.get("cam"), t)
                c.img, c.m, face, M = apply_cam(c.img, c.m, face, s, ox, oy, W, H)
                if M is not None:
                    C.moved(c, M)
                c.fx, c.fy, c.fw = face
                for e in act:
                    c.lt = t - e.start
                    c.hid = e.state.setdefault("_hid", [0.0, 0.0])
                    e.spec.fn(c, e)
                c.hid = None
                if job.get("label"):
                    _label(c, job["label"])
                img = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
            if stills_f is not None:
                if i in stills_f:
                    p = (out or "still.png").replace(".png", "") + f"_{t - float(job.get('still_base', job['t0'])):.2f}.png"
                    # CV.imwrite = cv2.imwrite, also in a project folder with non-English letters (bug, 2026-11-12: a tool
                    # folder under OneDrive\<Arabic name> - cv2.imwrite wrote nothing there and the still was listed anyway)
                    CV.imwrite(p, cv2.cvtColor(img, cv2.COLOR_RGB2BGR)); written.append(p)
            else:
                enc.stdin.write(np.ascontiguousarray(img).tobytes())
        if i < 0:
            raise RuntimeError(f"could not decode {job['video']} at {job['t0']:.2f}s")
    except BaseException:
        if enc:
            enc.stdin.close(); enc.kill(); enc.wait()
            try:
                os.remove(target + ".part.mp4")
            except OSError:
                pass
        raise
    finally:
        gen.close()
    rep = _group_report(job, fxs, an["group"], log)
    if stills_f is not None:
        return written
    enc.stdin.close(); rc = enc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed ({rc}) for {target}")
    os.replace(target + ".part.mp4", target)
    json.dump(rep, open(target + ".json", "w", encoding="utf-8"))
    if out and os.path.abspath(out) != os.path.abspath(target):
        _copy_with_report(target, out); target = out
    dt = time.time() - t_start
    log(f"[talkfx] {', '.join(e.name + (':' + e.look if e.look else '') for e in fxs) or 'clip'} {job['t0']:.2f}-{job['t1']:.2f}s "
        f"{W}x{H} {n} frames in {dt:.1f}s ({1000 * dt / n:.0f} ms/frame, matte {eng}) -> {os.path.relpath(target)}")
    return target


def _copy_with_report(src, dst):
    import shutil
    shutil.copy(src, dst)
    if os.path.exists(src + ".json"):
        shutil.copy(src + ".json", dst + ".json")


def _group_report(job, fxs, group, log):
    """other people in frame: how much of each effect's content behind the speaker they hide -> the report (+ WARNING lines)"""
    name = ", ".join(e.name + (":" + e.look if e.look else "") for e in fxs) or "clip"
    tag = f"{name} {float(job['t0']):.2f}-{float(job['t1']):.2f}s"
    sums, warn = {}, []
    for e in fxs:                                    # two beats of one effect in a window count together
        tot, by = e.state.get("_hid", (0.0, 0.0))
        if tot > 0:
            a = sums.setdefault(e.name, [0.0, 0.0]); a[0] += tot; a[1] += by
    hidden = {k: round(by / tot, 3) for k, (tot, by) in sums.items()}
    if group["frames"] >= GROUP_FRAMES or group["area"] >= GROUP_AREA:
        warn.append(f"[talkfx] WARNING {tag}: other people are in frame (a second face in {100 * group['frames']:.0f} % of the frames, "
                    f"people over {100 * group['area']:.0f} % of the picture besides the speaker) - their faces are kept clear, but whatever "
                    f"sits behind the speaker also hides behind them: put talking-head effects on a close-up of ONE speaker")
    for k, v in hidden.items():
        if v >= HIDDEN_WARN:
            warn.append(f"[talkfx] WARNING {tag}: {100 * v:.0f} % of {k}'s content is hidden by OTHER people in frame (behind them, or "
                        f"kept off their faces)"
                        + (" - nobody can read it: the build skips this effect" if v >= HIDDEN_SKIP else " - LOOK at it on the sheet"))
    for line in warn:
        log(line)
    return {"group": {k: round(float(v), 3) for k, v in group.items()}, "hidden": hidden, "warn": warn}


def _label(c, text):
    im = C.text_img(str(text), c.D * 0.03, "mono", C.WHITE)
    pill = C.rrect(im.width + 8, im.height, im.height / 2, (0, 0, 0, 160)); pill.alpha_composite(im, (4, 0))
    C.comp(c, pill, c.D * 0.03, c.D * 0.03)


def render_many(jobs, workers=None, log=print):
    """render several jobs: in this process when one, else up to `workers` (env RONA_WORKERS, max 2) `python -m studio.talkfx job`
    subprocesses at once. -> [path | Exception] in order"""
    if len(jobs) <= 1:
        out = []
        for j in jobs:
            try:
                out.append(render(j, log))
            except Exception as ex:          # noqa: BLE001 - reported per beat by the engine
                out.append(ex)
        return out
    workers = max(1, min(2, int(workers or os.environ.get("RONA_WORKERS", 2))))
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    root = os.path.dirname(os.path.dirname(HERE))

    def one(j):
        fd, jf = tempfile.mkstemp(suffix=".json", prefix="tfxjob_"); os.close(fd)
        with open(jf, "w", encoding="utf-8") as f:
            json.dump(j, f)
        try:
            env = dict(os.environ, OPENBLAS_NUM_THREADS=os.environ.get("OPENBLAS_NUM_THREADS", "2"),   # small BLAS pools: two workers
                       OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "2"))                       # beside a busy render never OOM
            r = subprocess.run([sys.executable, "-m", "studio.talkfx", "job", jf], cwd=root, capture_output=True, text=True, env=env)
            for line in (r.stdout or "").splitlines():
                if line.startswith("[talkfx]"):
                    log(line)
            res = json.load(open(jf + ".out", encoding="utf-8")) if os.path.exists(jf + ".out") else {"error": (r.stderr or "")[-400:]}
        finally:
            for f in (jf, jf + ".out"):
                try:
                    os.remove(f)
                except OSError:
                    pass
        if res.get("refuse"):
            return C.Refuse(res["refuse"])
        if res.get("error"):
            return RuntimeError(res["error"])
        return res["path"]
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(one, jobs))
