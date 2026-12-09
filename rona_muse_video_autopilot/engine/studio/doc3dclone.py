# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""DOC3D CLONE - turn a 3D documentary channel's LOOK into a 3D Doc Studio look (3D Doc Studio "Clone a 3D channel's style", BETA).

The request is a Video Reaper request with "format": "doc3d" (user_styles/<id>/request.json + "doc3d": {"aspect": "16:9"}); the
reference comes in as WINDOWS of the video(s) through studio.reapchannel (pick -> fetch: the YouTube lock, byte ranges, never the
whole video), or from a file already on this PC (an upload in ref/, or `windows --from <file>`: no download at all). This module reads
those windows and writes the look the doc3d engine loads by id ("theme": "<id>" in a doc.json, studio/doc3d/looks.py):

  python -m studio.doc3dclone new "<name>" [--niche "..."] [--from <video on this PC> | --link <YouTube video / channel> [--n 1-30]]
                                                     a doc3d request from the console (the page's train card makes the same);
                                                     --from cuts the windows at once (no download), --link = reapchannel pick / fetch
  python -m studio.doc3dclone windows <id> --from <video> [--windows "0-75s,40-50%,85-95%"] [--cap 75]
                                                     cut reapchannel-style windows from a local video -> refs/v1_w<K>.mp4 (720p)
  python -m studio.doc3dclone features <id>         per window: contact sheet research/sheet_<win>.jpg (one frame / 3 s) + the shot study
                                                     (research/study_<win>/: every shot first / middle / last frame, cut | dissolve |
                                                     dip, motion) + the MEASURED look -> research/doc3dfeatures.json + DOC3D_NOTES.md:
                                                     brightness (mean / p05 / p95 luma) + contrast, saturation, shadow / mid /
                                                     highlight tint (the grade), key / fill / practical light colours, haze (black
                                                     floor), vignette, depth of field (sharp-tile ratio), camera moves (push / pull /
                                                     pan / still per shot) + shot length + transitions, palette, 2D devices (terminal
                                                     text, paper / clippings, accent pills, flat dark boards, monochrome CCTV-like
                                                     frames: research/dev_<kind>.jpg montages), the nearest built-in look.
                                                     LOOK at every sheet + montage after it: set types, people style (faceless?
                                                     clothes era), the 2D devices' fonts and colours are judged BY EYE.
  python -m studio.doc3dclone zoom <id> <win> <t> [<t> ...]   full-size frames (research/f_<win>_<t>.jpg): type, devices, faces, light
  python -m studio.doc3dclone scaffold <id>         user_styles/<id>/theme.json {"DOC3D": the nearest built-in look + the measured grade,
                                                     light, depth of field, 2D palette, camera, pacing, set templates} (never
                                                     overwrites) - then edit it BY EYE against the sheets (studio/doc3d/looks.py = keys)
  python -m studio.doc3dclone compare <id | ref video | refs dir> <our video> [--out out/compare.jpg] [--pairs 6]
                                                     reference frame | our frame, 6 rows (each of our frames beside the most alike
                                                     reference frame) - the side-by-side check of the sample
  python -m studio.doc3dclone preview <id> [--from <sample.mp4>] [--at 4]   preview.mp4 (14 s, 720p, muted) + poster.jpg in
                                                     user_styles/<id>/ from the rendered sample; without --from a ~12 s demo of the
                                                     look's set templates is rendered (--workers 2)

Rules: rebuild the LOOK only (light, palette, grade, camera, pacing, the kinds of sets, the graphic devices) from our own CC0 assets -
never the reference's footage, characters, logos, channel name, text, maps / photos or audio. Members' looks stay in user_styles/<id>/
(git-ignored).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import colorsys, glob, json, os, re, shutil, statistics, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VID = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
WINDOWS, CAP = "0-75s,40-50%,85-95%", 75
# the CASE FILE look's own numbers (the same measurement on a reference it was built from, 3 windows of a 26-min true-crime 3D doc):
# a reaped look's grade / exposure are set RELATIVE to these (studio/doc3d/__init__.py LOOK_PRESETS["casefile"] matches them)
# (measured 2026-10-25 with this module: luma .19, p05 .005, p95 .58, saturation .40, vignette .83 = lamp-lit centres, sharp 3.7)
CASEFILE_REF = {"luma": .19, "p05": .005, "p95": .58, "sat": .40, "contrast": .58, "vignette": .83, "shot_s": 4.8, "sharp": 3.7}


def _u():
    from studio import user_styles as U
    return U


def refs(sid):
    """the reference windows (refs/v<N>_w<K>.mp4 from reapchannel fetch / windows --from), else the uploads in ref/"""
    U = _u()
    out = sorted(glob.glob(os.path.join(U.path(sid, "refs"), "v*_*.mp4")))
    if not out:
        out = [f for f in sorted(glob.glob(os.path.join(U.path(sid, "ref"), "*"))) if f.lower().endswith(VID)]
    return out


def _dur(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                    capture_output=True, text=True).stdout.strip() or 0)
    except ValueError:
        return 0.0


def _frames(src, fps=1.0, w=320):
    import numpy as np
    h = int(w * 9 / 16) // 2 * 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, dtype=np.uint8)
    n = a.size // (w * h * 3)
    return a[:n * w * h * 3].reshape(n, h, w, 3)


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(v)))) for v in c)


def _at_light(rgb, l):
    """a tint colour shown at lightness l (keeps hue + saturation): '#hex'"""
    r, g, b = [max(1e-6, v) / 255 for v in rgb]
    h, _, s = colorsys.rgb_to_hls(r, g, b)
    return _hex([v * 255 for v in colorsys.hls_to_rgb(h, l, min(1, s))])


# ------------------------------------------------------------------ requests + local windows
def new(name, niche="", src=None, link=None, n=1):
    U = _u()
    r = U.new_request(name, niche or "3D documentaries", "", [])
    r.update(format="doc3d", doc3d={"aspect": "16:9"})
    if link:
        r["channel"] = {"url": link, "n": max(1, min(30, int(n or 1))), "kind": "long"}
    U.write(r)
    print(f"doc3d request {r['id']} ({r['name']})")
    if src:
        windows(r["id"], src)
    elif link:
        print(f"next: python -m studio.reapchannel pick {r['id']} -> fetch {r['id']} (windows only, the YouTube lock) -> features {r['id']}")
    return r


def _put(tmp, f):
    """os.replace(tmp, f) - a reader holding f for a moment on Windows (a scanner, the page) is waited for, as user_styles.write"""
    import time
    for k in range(20):
        try:
            os.replace(tmp, f); return
        except PermissionError:
            if k == 19:
                raise
            time.sleep(0.05)


def windows(sid, src, spec=None, cap=CAP):
    """a local video -> refs/v1_w<K>.mp4 windows like a reapchannel fetch (720p h264, its sound kept): no download. Each window is
    encoded into a temp file in refs/ and moved over refs/v1_w<K>.mp4 (os.replace: a NEW file) - never written in place: a drawn look
    copied from a finished style (`python -m app.reaper drawn <finished id> --to doc3d`) HARD-LINKS its windows, and ffmpeg -y
    straight onto refs/v1_w1.mp4 truncated the finished style's own window through the link (2026-11-15 review of 9dba3d3: its
    reference replaced by another video, its analysis keys no longer matching). app.reaper._linkable states the rule for every
    writer of refs/ and ref/"""
    from studio.reapchannel import _windows
    U = _u()
    if not os.path.exists(src):
        sys.exit(f"no such video: {src}")
    d = _dur(src)
    ws = _windows(d, spec or WINDOWS, cap) or [[0.0, d]]
    out = U.path(sid, "refs"); os.makedirs(out, exist_ok=True)
    for k, (a, b) in enumerate(ws, 1):
        f = os.path.join(out, f"v1_w{k}.mp4")
        tmp = os.path.join(out, f".v1_w{k}.{os.getpid()}.part.mp4")   # (a dot name: never one of the refs/v*_*.mp4 refs() reads)
        try:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", src, "-vf", "scale=-2:720", "-c:v",
                            "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", tmp], check=True)
            _put(tmp, f)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        print(f"  {os.path.basename(f)}: {a:.0f}-{b:.0f} s of {os.path.basename(src)}")
    r = U.read(sid)
    r["local_ref"] = {"file": os.path.basename(src), "windows": ws, "seconds": round(d, 1)}
    U.write(r)
    print(f"{len(ws)} window(s) in {out} - next: python -m studio.doc3dclone features {sid}")


# ------------------------------------------------------------------ measuring the look
def _luma(F):
    return F @ __import__("numpy").array([.2126, .7152, .0722], dtype="float32")


def _sharp(fr):
    """depth of field: the sharpest 4x4 tile's Laplacian energy / the median tile's (deep focus ~1-2, a shallow-focus shot 3+)"""
    import numpy as np
    g = fr.mean(axis=2)
    lap = np.abs(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    H, W = lap.shape
    tiles = [lap[i * H // 4:(i + 1) * H // 4, j * W // 4:(j + 1) * W // 4].mean() for i in range(4) for j in range(4)]
    med = float(np.median(tiles))
    return float(max(tiles) / max(med, .5)) if max(tiles) > 2 else None


def _move(a, b):
    """camera move between two frames of one shot -> (scale, dx, dy, verdict push | pull | pan | still). The shift is measured first
    (phase correlation) and B is aligned by it: a pan is called when the shift explains the change better than any zoom (before, the
    zoom was judged first and a pure pan came out as "pull" - every reference read "pan / drift 0 %")"""
    import numpy as np
    from PIL import Image
    A, B = a.mean(axis=2).astype(np.float32), b.mean(axis=2).astype(np.float32)
    H, W = A.shape
    cw, ch = int(W * .6), int(H * .6)
    x0c, y0c = (W - cw) // 2, (H - ch) // 2
    Bc = B[y0c:y0c + ch, x0c:x0c + cw]
    err = lambda X: float(np.abs(X - Bc).mean())

    def scaled(s):                                                     # frame B seen as frame A scaled by s around the centre
        w2, h2 = int(round(cw / s)), int(round(ch / s))
        x0, y0 = (W - w2) // 2, (H - h2) // 2
        return np.asarray(Image.fromarray(A[y0:y0 + h2, x0:x0 + w2]).resize((cw, ch), Image.BILINEAR), dtype=np.float32)
    e_still = err(A[y0c:y0c + ch, x0c:x0c + cw])
    best = (e_still, 1.0)
    for s in (.9, .93, .95, .97, .98, .99, 1.01, 1.02, 1.03, 1.05, 1.07, 1.1):
        e = err(scaled(s))
        if e < best[0]:
            best = (e, s)
    f1, f2 = np.fft.fft2(A - A.mean()), np.fft.fft2(B - B.mean())
    r = f1 * np.conj(f2); r /= np.abs(r) + 1e-6
    c = np.abs(np.fft.ifft2(r)); y, x = np.unravel_index(int(np.argmax(c)), c.shape)
    dy, dx = int(y if y < H / 2 else y - H), int(x if x < W / 2 else x - W)
    e_pan = e_still
    if (dx or dy) and abs(dx) < x0c and abs(dy) < y0c:                 # B aligned by the shift (either sign: keep the better one)
        for sx, sy in ((dx, dy), (-dx, -dy)):
            e_pan = min(e_pan, err(A[y0c + sy:y0c + sy + ch, x0c + sx:x0c + sx + cw]))
    shift = abs(dx) + abs(dy)
    if e_still < .6 or (best[1] == 1.0 and shift <= 2):
        mv = "still"
    elif shift > 2 and e_pan < best[0] * .9:
        mv = "pan"
    elif best[1] > 1.0:
        mv = "push"
    elif best[1] < 1.0:
        mv = "pull"
    else:
        mv = "pan" if shift > 2 else "still"
    return best[1], float(dx), float(dy), mv


DEV = {"terminal": "terminal / code text (green or white on black)", "paper": "paper: clippings, documents, web pages, sticky notes (bright, low colour)",
       "accents": "accent graphics: pills, tags, neon icons, map dots, glowing UI (small saturated HARD-EDGED shapes on a dark frame)", "board": "flat dark graphic cards / boards / maps",
       "mono": "near-monochrome frames (CCTV, archive, black and white)"}


def _devices(fr, lum):
    """the 2D devices a frame shows (hints - judge every one by eye on its montage)"""
    import numpy as np
    r, g, b = fr[..., 0], fr[..., 1], fr[..., 2]
    mx, mn = fr.max(axis=2), fr.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    m = float(lum.mean()) / 255
    out = []
    green = (g > 140) & (g > r * 1.6) & (g > b * 1.35)
    if m < .22 and green.mean() > .004:
        out.append("terminal")
    if ((lum > 184) & (sat < .18)).mean() > .3:
        out.append("paper")
    pill = (sat > .55) & (mx > 110)
    if m < .3 and .0015 < pill.mean() < .05:                         # hard edges = a graphic (a lamp's warm glow fades out softly)
        er = pill[1:-1, 1:-1] & pill[:-2, 1:-1] & pill[2:, 1:-1] & pill[1:-1, :-2] & pill[1:-1, 2:]
        bd = pill[1:-1, 1:-1] & ~er
        gr = np.maximum(np.abs(lum[1:-1, 2:] - lum[1:-1, :-2]), np.abs(lum[2:, 1:-1] - lum[:-2, 1:-1]))
        if bd.any() and float(gr[bd].mean()) > 40:
            out.append("accents")
    if m < .25 and float(lum.std()) / 255 < .07 and float((sat > .2).mean()) < .2 and "terminal" not in out:
        out.append("board")
    if float(sat.mean()) < .06 and m > .06 and "paper" not in out:
        out.append("mono")
    return out


def measure(sid, files):
    import numpy as np
    from studio.doc3d import study
    U = _u()
    out = U.path(sid, "research")
    per_win, shots = [], []
    for f in files:
        nm = os.path.splitext(os.path.basename(f))[0]
        sd = os.path.join(out, f"study_{nm}")
        print(f"[features] {nm}: shot study ...", flush=True)
        sh = study.analyse(f, sd, fps=10)
        for s in sh:
            s["win"] = nm
        shots += sh
        per_win.append({"win": nm, "seconds": round(_dur(f), 1), "shots": len(sh)})
    fps = min(2.0, 900.0 / max(1.0, sum(_dur(f) for f in files)))       # <= ~900 frames
    F, T = [], []
    for f in files:
        nm = os.path.splitext(os.path.basename(f))[0]
        fr = _frames(f, fps=fps)
        F += list(fr); T += [(nm, round(i / fps, 1)) for i in range(len(fr))]
    if not F:
        sys.exit("no frames - is the reference there? (refs/ or ref/)")
    F = np.stack(F).astype(np.float32)
    L = _luma(F)
    means = L.mean(axis=(1, 2)) / 255
    dev = [_devices(F[i], L[i]) for i in range(len(F))]
    live = [i for i in range(len(F)) if means[i] > .02]                  # dips to black out
    scene = [i for i in live if not dev[i]] or live                      # the 3D / footage frames (no 2D device)
    S, SL = F[scene], L[scene]
    q = lambda p: float(np.median([np.percentile(SL[k], p) for k in range(len(S))]) / 255)
    mxa, mna = S.max(axis=3), S.min(axis=3)
    sat = float(((mxa - mna) / np.maximum(mxa, 1)).mean())
    def tint(lo, hi):
        m = (SL >= lo * 255) & (SL < hi * 255)
        if m.sum() < 50:
            return None, 0.0
        c = S[m].mean(axis=0)
        return c, float((c.max() - c.min()) / max(c.max(), 1))
    sh, shs = tint(.03, .18); mid, mids = tint(.18, .55); hi, his = tint(.55, .93)
    hot = (SL > .7 * 255) & (((S.max(axis=3) - S.min(axis=3)) / np.maximum(S.max(axis=3), 1)) > .25)
    prac = S[hot].mean(axis=0) if hot.sum() > 50 else None
    H, W = SL.shape[1:]
    cen = float(SL[:, H // 3:2 * H // 3, W // 3:2 * W // 3].mean())
    cor = float(np.mean([SL[:, :H // 5, :W // 6].mean(), SL[:, :H // 5, -W // 6:].mean(), SL[:, -H // 5:, :W // 6].mean(), SL[:, -H // 5:, -W // 6:].mean()]))
    sharp = [x for x in (_sharp(S[k]) for k in range(0, len(S), 2)) if x]
    # palette: a small k-means on the scene frames
    px = S.reshape(-1, 3)[::97]
    rng = np.random.default_rng(3); C = px[rng.choice(len(px), 6, replace=False)]
    for _ in range(12):
        lab = np.argmin(((px[:, None, :] - C[None]) ** 2).sum(axis=2), axis=1)
        C = np.array([px[lab == k].mean(axis=0) if (lab == k).any() else C[k] for k in range(6)])
    share = np.bincount(lab, minlength=6) / len(lab)
    palette = [{"hex": _hex(C[k]), "share": round(float(share[k]), 2)} for k in np.argsort(-share)]
    # accents of the 2D layer: hues of the saturated blocks on device frames
    acc = []
    pf = [i for i in range(len(F)) if {"accents", "terminal"} & set(dev[i])]
    if pf:
        P = F[pf]; mxp = P.max(axis=3); satp = (mxp - P.min(axis=3)) / np.maximum(mxp, 1)
        sel = P[(satp > .55) & (mxp > 110)][::5]
        if len(sel):
            hues = np.array([colorsys.rgb_to_hsv(*(c / 255))[0] for c in sel])
            bins = np.histogram(hues, bins=12, range=(0, 1))[0]
            for bn in np.argsort(-bins)[:4]:
                if bins[bn] < max(15, .06 * bins.sum()):
                    continue
                cs = sel[(hues >= bn / 12) & (hues < (bn + 1) / 12)]
                acc.append({"hex": _hex(np.median(cs, axis=0)), "share": round(float(bins[bn] / bins.sum()), 2)})
    board = None
    bf = [i for i in range(len(F)) if "board" in dev[i] or "terminal" in dev[i]]
    if bf:
        board = _hex(np.median(F[bf].reshape(-1, 3)[::31], axis=0))
    # camera moves: the first / last frame of every shot longer than 1.5 s (study's own cut list)
    moves = {"push": 0, "pull": 0, "pan": 0, "still": 0}
    srcs = {os.path.splitext(os.path.basename(f))[0]: f for f in files}
    for s in [s for s in shots if s["len"] >= 1.5][:80]:
        try:
            a = _grab(srcs[s["win"]], s["start"] + .25); b = _grab(srcs[s["win"]], s["end"] - .25)
            if a is None or b is None:
                continue
            sc, dx, dy, mv = _move(a, b)
            s["move"] = mv; moves[mv] += 1
        except Exception:
            continue
    L2 = [s["len"] for s in shots if s["in"] != "start"] or [s["len"] for s in shots]
    tr = {k: sum(1 for s in shots if s["in"] == k) for k in ("cut", "dissolve", "dip")}
    ntr = max(1, sum(tr.values()))
    dshare = {k: round(sum(1 for d in dev if k in d) / len(dev), 3) for k in DEV}
    secs = sum(_dur(f) for f in files)
    gframes = sum(1 for d in dev if d) / len(dev)
    m = {"windows": per_win, "seconds": round(secs, 1), "frames": len(F), "scene_frames": len(scene),
         "luma": round(float(means[scene].mean()), 3), "p05": round(q(5), 3), "p50": round(q(50), 3), "p95": round(q(95), 3),
         "contrast": round(q(95) - q(5), 3), "sat": round(sat, 3), "warm": round(float((S[..., 0] - S[..., 2]).mean() / 255), 3),
         "shadows": _hex(sh) if sh is not None else None, "shadow_tint": _at_light(sh, .12) if sh is not None else None, "shadow_chroma": round(shs, 2),
         "mids": _hex(mid) if mid is not None else None, "highlights": _hex(hi) if hi is not None else None,
         "highlight_tint": _at_light(hi, .85) if hi is not None else None, "highlight_chroma": round(his, 2),
         "practical": _hex(prac) if prac is not None else None, "vignette": round(1 - cor / max(cen, 1), 2), "haze": round(q(2), 3),
         "sharp": round(statistics.median(sharp), 2) if sharp else None, "shallow_share": round(sum(1 for x in sharp if x > 3) / max(1, len(sharp)), 2),
         "palette": palette, "accents": acc, "board": board,
         "shots": len(shots), "shot_s": round(statistics.median(L2), 2) if L2 else None, "shot_p10": round(float(np.percentile(L2, 10)), 2) if L2 else None,
         "shot_p90": round(float(np.percentile(L2, 90)), 2) if L2 else None,
         "cuts": round(tr["cut"] / ntr, 2), "dissolves": round(tr["dissolve"] / ntr, 2), "dips": round(tr["dip"] / ntr, 2),
         "moves": moves, "devices": dshare, "graphic_share": round(gframes, 2),
         "graphic_every_s": round(secs / max(1, _runs(dev)), 1)}
    _montages(sid, F, T, dev)
    return m


def _runs(dev):
    """how many separate stretches show a 2D device (a run of device frames = one graphic)"""
    n, on = 0, False
    for d in dev:
        if d and not on:
            n += 1
        on = bool(d)
    return n


def _grab(src, t, w=320):
    import numpy as np
    h = int(w * 9 / 16) // 2 * 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", src, "-frames:v", "1", "-vf",
                        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, dtype=np.uint8)
    return a[:w * h * 3].reshape(h, w, 3).astype(np.float32) if a.size >= w * h * 3 else None


def _montages(sid, F, T, dev):
    """research/dev_<kind>.jpg: up to 12 frames of each 2D device kind (labelled window + time) to judge by eye"""
    from PIL import Image, ImageDraw
    U = _u()
    for k in DEV:
        idx = [i for i, d in enumerate(dev) if k in d]
        p = U.path(sid, "research", f"dev_{k}.jpg")
        if not idx:
            if os.path.exists(p):
                os.remove(p)
            continue
        pick = [idx[int(j * (len(idx) - 1) / 11)] for j in range(min(12, len(idx)))] if len(idx) > 12 else idx
        pick = sorted(set(pick))
        h, w = F.shape[1], F.shape[2]
        im = Image.new("RGB", (w * 4, h * ((len(pick) + 3) // 4)), (10, 10, 12)); d = ImageDraw.Draw(im)
        for j, i in enumerate(pick):
            im.paste(Image.fromarray(F[i].astype("uint8")), ((j % 4) * w, (j // 4) * h))
            d.text(((j % 4) * w + 4, (j // 4) * h + 3), f"{T[i][0]} {T[i][1]}s", fill=(255, 210, 63))
        im.save(p, quality=86)


def nearest(m):
    """the built-in look closest to the measurement: Miniature History = brighter, warmer, sunlit dioramas; Case File = dark, lamp-lit"""
    return "diorama" if m["luma"] > .3 and m["p05"] > .06 else "casefile"


def daylight(m):
    """a mostly DAYLIGHT 3D channel (sunlit rooms, golden-hour exteriors: VZION-like) - bright frames or a weak vignette (Case File:
    luma .19, vignette .83). scaffold then writes sun_room + street_day templates instead of the night ones"""
    return bool(m) and (m.get("luma", 0) > .28 or (m.get("vignette", 1) < .45 and m.get("luma", 0) > .2))


def features(sid):
    U = _u()
    fs = refs(sid)
    if not fs:
        sys.exit(f"{sid}: no reference yet - python -m studio.reapchannel pick {sid} -> fetch {sid} (or windows {sid} --from <video on this PC>)")
    out = U.path(sid, "research"); os.makedirs(out, exist_ok=True)
    for f in fs:
        nm = os.path.splitext(os.path.basename(f))[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "fps=1/3,scale=320:-2,tile=5x5", "-frames:v", "1",
                        os.path.join(out, f"sheet_{nm}.jpg")], check=True)
    m = measure(sid, fs)
    m["nearest_look"] = nearest(m)
    m["daylight"] = daylight(m)
    json.dump(m, open(os.path.join(out, "doc3dfeatures.json"), "w", encoding="utf-8"), indent=1)
    R = CASEFILE_REF
    rel = lambda k: f"{m[k]:.2f} (Case File {R[k]:.2f})" if m.get(k) is not None else "n/a"
    dv = "\n".join(f"  - {DEV[k]}: {int(v * 100)} % of frames" + (f" -> research/dev_{k}.jpg" if v else "") for k, v in m["devices"].items())
    mv = m["moves"]; nmv = max(1, sum(mv.values()))
    md = f"""# 3D documentary look - measured (python -m studio.doc3dclone features {sid})
Windows: {len(fs)} ({m['seconds']} s, {m['frames']} frames, {m['scene_frames']} of them 3D / footage frames without a 2D device).
LOOK at every research/sheet_*.jpg, research/study_*/sheet_*.jpg and dev_*.jpg before trusting a number.

## Light + grade (3D / footage frames)
- brightness: mean luma {rel('luma')}, p05 {rel('p05')}, p95 {rel('p95')}, contrast p95-p05 {rel('contrast')}
- haze / black floor (p02): {m['haze']} (higher = lifted blacks, fog, haze)
- saturation {rel('sat')}, warmth (red - blue) {m['warm']:+.3f}
- shadows {m['shadows']} (tint {m['shadow_tint']}, chroma {m['shadow_chroma']}), mids {m['mids']}, highlights {m['highlights']} (tint {m['highlight_tint']}, chroma {m['highlight_chroma']})
- practical lights (bright + coloured pixels): {m['practical'] or 'none measured'}
- vignette (1 - corner / centre): {rel('vignette')}
- depth of field: sharpest tile / median tile {rel('sharp')}; shallow-focus frames {int(m['shallow_share'] * 100)} %
- palette: {', '.join(p['hex'] + ' (' + str(int(p['share'] * 100)) + ' %)' for p in m['palette'])}

## Camera + pacing
- {m['shots']} shots, median {m['shot_s']} s (p10 {m['shot_p10']}, p90 {m['shot_p90']}; Case File {R['shot_s']})
- transitions: {int(m['cuts'] * 100)} % cuts, {int(m['dissolves'] * 100)} % dissolves, {int(m['dips'] * 100)} % dips to black
- camera (first vs last frame of each shot): push-in {int(100 * mv['push'] / nmv)} %, pull-out {int(100 * mv['pull'] / nmv)} %, pan / drift {int(100 * mv['pan'] / nmv)} %, still {int(100 * mv['still'] / nmv)} %

## 2D devices (hints - judge each montage by eye)
{dv}
- a 2D graphic on screen {int(m['graphic_share'] * 100)} % of the time, a new one about every {m['graphic_every_s']} s
- accent colours on the devices: {', '.join(a['hex'] + ' (' + str(int(a['share'] * 100)) + ' %)' for a in m['accents']) or 'none measured'}; board / card background {m['board'] or 'n/a'}

Nearest built-in look: {m['nearest_look']} (scaffold starts from it).{DAYNOTE if m.get('daylight') else ''}

## BY EYE (write it in research/BREAKDOWN.md: sheets + zoom frames: python -m studio.doc3dclone zoom {sid} v1_w1 <t>)
- set types: which places (offices, labs, streets, server rooms, courtrooms, cars, aircraft, maps ...), interior / exterior share
- people: faceless? stylised or realistic? clothes and era; how many per shot
- light: where the key comes from (windows, lamps, screens, moon), colour of the practicals, haze / fog / volumetric cones
- camera: lens (wide / long), height, high-angle CCTV shots, over-the-shoulder, handheld or locked
- 2D devices: each one's layout, colours, font (closest free font in library/fonts), how it enters / leaves
- what to NEVER copy: their characters, names, logos / watermark, text, real footage / photos, maps they drew, audio
"""
    open(os.path.join(out, "DOC3D_NOTES.md"), "w", encoding="utf-8").write(md)
    print(md)


DAYNOTE = """
DAYLIGHT reference (bright frames / a weak vignette): scaffold writes "sun_room" (daylight panes + a warm sun through the window with
hard shadows + light shafts: room keys "sun": {"int", "color", "dir", "shafts", "shaftLen", "softness"}, windows "day": true, "top" /
"bottom" sky colours, "sunAt", "trees" / "roofs": false, "glowInt") and "street_day" (dry golden-hour street: "sun" instead of the moon,
"wet": .85 = dry, warm sky + haze, pines). WARNING: if the reference is mostly daylight EXTERIORS (forests, refineries, open country,
aerials) the kit cannot build those yet - say so in BREAKDOWN.md and lean on the rooms, streets, hero objects and the 2D layer; never
promise the member a forest the engine cannot draw. Daylight grades also need the blacks kept down by eye (lift / p05)."""


def zoom(sid, win, ts):
    U = _u()
    src = next((f for f in refs(sid) if os.path.splitext(os.path.basename(f))[0] == win or os.path.basename(f) == win), None)
    if not src:
        sys.exit(f"no window {win} - windows: {', '.join(os.path.splitext(os.path.basename(f))[0] for f in refs(sid))}")
    for t in ts:
        f = U.path(sid, "research", f"f_{win}_{t}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", "-q:v", "2", f], check=True); print(f)


# ------------------------------------------------------------------ the look
def _cl(v, lo, hi):
    return round(max(lo, min(hi, v)), 3)


def scaffold(sid):
    from studio.doc3d import looks as LK
    U = _u()
    f = U.path(sid, "theme.json")
    if os.path.exists(f):
        sys.exit(f"{f} already exists - edit it")
    fp = U.path(sid, "research", "doc3dfeatures.json")
    m = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else None
    if not m:
        print(f"[scaffold] no research/doc3dfeatures.json yet (python -m studio.doc3dclone features {sid}): Case File defaults for now")
    base = (m or {}).get("nearest_look") or "casefile"
    b = json.loads(json.dumps(LK.BUILTIN[base]))
    r = U.read(sid)
    src = r.get("source") or {}
    th = {"name": r.get("name") or sid, "based_on": base, "tagline": "<one line in plain words: what this look shows>",
          "niche": r.get("niche") or b["niche"], "accept": b["accept"] + " <- REWRITE for this look by eye",
          "ref": {k: v for k, v in {"title": src.get("title"), "channel": src.get("uploader"), "url": (r.get("channel") or {}).get("url") or src.get("url"),
                                    "file": (r.get("local_ref") or {}).get("file")}.items() if v},
          "look": {"preset": "casefile"} if base == "casefile" else {}, "casefile": {}, "fonts": {}, "people": b.get("people") or {},
          "set_types": b.get("set_types") or [], "sets": {}, "camera": b.get("camera") or {}, "pacing": b.get("pacing") or {},
          "devices": b.get("devices") or [], "voice": b.get("voice") or {}}
    if m:
        R = CASEFILE_REF
        lk = th["look"]
        lk["meter"] = {"key": _cl(.042 * (max(.02, m["luma"]) / R["luma"]) ** 2, .012, .14)}
        g = lk["grade"] = {"sat": _cl(.86 * m["sat"] / R["sat"], .3, 1.25), "contrast": _cl(1.18 * m["contrast"] / R["contrast"], .9, 1.5),
                           "vignette": _cl(.36 * max(.05, m["vignette"]) / R["vignette"], .12, .65)}
        if m.get("shadow_tint"):
            g["shadows"] = m["shadow_tint"]
        if m.get("highlight_tint"):
            g["highlights"] = m["highlight_tint"]
        g["split"] = _cl(.12 + .5 * (m.get("shadow_chroma", 0) + m.get("highlight_chroma", 0)) / 2, .08, .38)
        if m["haze"] > R["p05"] + .02:
            g["lift"] = [round(-.025 + (m["haze"] - R["p05"]) * .5, 3)] * 3
        if m.get("sharp"):
            lk["dof"] = {"aperture": _cl(1.2 * m["sharp"] / R["sharp"], .5, 3.0)}
        if m.get("highlight_tint") and m.get("shadow_tint"):
            lk["light"] = {"key": m["highlight_tint"], "fill": m["shadow_tint"]}
        cf = th["casefile"]
        acc = [a["hex"] for a in m.get("accents") or []]
        if acc:
            cf["accent"] = acc[0]
            cf["ink"] = acc[0]
        if m.get("devices", {}).get("terminal") and acc:
            cf["terminal"] = acc[0]
        if m.get("board"):
            bc = LK._rgb(m["board"])
            cf["board"] = [_hex([min(255, v * 1.5 + 6) for v in bc]), m["board"], _hex([v * .45 for v in bc])]
        mv = m.get("moves") or {}; nmv = max(1, sum(mv.values()))
        th["camera"]["moves"] = (f"push-in {int(100 * mv.get('push', 0) / nmv)} %, pull-out {int(100 * mv.get('pull', 0) / nmv)} %, pan / drift "
                                 f"{int(100 * mv.get('pan', 0) / nmv)} %, still {int(100 * mv.get('still', 0) / nmv)} % <- describe by eye")
        th["pacing"] = {"shot_s": m["shot_s"], "dissolves": m["dissolves"], "dips": m["dips"], "graphic_every_s": m["graphic_every_s"],
                        "wps": 2.5, "notes": "<by eye: when they cut, dissolve, dip; how often a 2D device comes>"}
        th["devices"] = [{"type": k, "how": DEV[k] + " <- map it to one of our devices (board / pill / stamp / timeline / clipping / "
                                                     "corkboard / terminal / cctv) by eye"} for k, v in (m.get("devices") or {}).items() if v >= .02]
        prac = m.get("practical") or "#ffd59c"
        cold = m.get("shadow_tint") or "#1b2733"
        if daylight(m):                                                # a sunlit channel: day rooms + a dry golden-hour street
            warm = m.get("highlight_tint") or "#ffd7a0"
            th["sets"] = {
                "sun_room": {"type": "room", "size": [9, 7, 3.2], "haze": .02, "env": .45, "fill": .35, "fillColor": "#c9d6e2", "fillGround": "#6a5642", "ceiling": "#cfc8bb",
                             "floor": {"tex": "herringbone_parquet", "size": 1.6, "color": "#a49a8c"}, "wall": {"tex": "beige_wall_001", "size": 2.5, "color": "#b4aa98"},
                             "windows": [{"wall": "back", "at": 1.6, "w": 1.6, "h": 1.8, "sill": .85, "blinds": .25, "day": True}],
                             "sun": {"int": 3.4, "color": warm, "shafts": .06}, "clutter": {"type": "office", "density": .6}, "items": []},
                "street_day": {"type": "street", "size": [60, 40], "fog": .012, "fogColor": "#d8c6a6", "sky": ["#9fbcd6", "#f2d6a8"], "wet": .85,
                               "fill": .55, "fillColor": "#bcd0e2", "sun": {"int": 2.6, "color": warm, "dir": [-18, 7, -12]},
                               "sidewalks": [{"z": -6, "w": 3, "from": -30, "to": 30}],
                               "buildings": [{"at": [0, -9], "w": 22, "h": 9, "d": 10, "style": "brick", "lit": 0}],
                               "scatter": [{"kind": "pine", "n": 5, "area": [-28, 3, -14, 12]}], "dust": {"n": 300, "alpha": .15}},
                "hero": {"type": "studio", "items": [], "plinth": {"r": 1.2}, "spotFrom": [0, 9, 1], "cone": True},
            }
            print("[scaffold] DAYLIGHT reference: sun_room + street_day templates (no night sets) - see DOC3D_NOTES.md; set the blacks by eye")
        else:
            th["sets"] = {
                "room_night": {"type": "room", "size": [9, 7, 3.2], "night": True, "haze": .03, "env": .16,
                               "floor": {"tex": "herringbone_parquet", "size": 1.6, "color": "#8a8580"}, "wall": {"tex": "beige_wall_001", "size": 2.5, "color": "#8a8478"},
                               "windows": [{"wall": "back", "at": 1.6, "w": 1.4, "h": 1.6, "sill": .9, "blinds": .4, "glowInt": .5, "city": True}],
                               "moon": {"int": .5, "color": _at_light(LK._rgb(cold), .62)},
                               "lamps": [{"kind": "pendant", "at": [0, 0], "drop": 1.0, "int": 14, "color": prac}], "items": []},
                "street_night": {"type": "street", "size": [60, 40], "fog": .04, "fogColor": cold, "sky": [cold, "#05070a"], "wet": .42,
                                 "moon": {"int": .3, "color": _at_light(LK._rgb(cold), .62)}, "sidewalks": [{"z": -6, "w": 3, "from": -30, "to": 30}],
                                 "buildings": [{"at": [0, -9], "w": 22, "h": 9, "d": 10, "style": "brick", "lit": .35}],
                                 "items": [{"kind": "streetlamp", "at": [-6, -4.6], "rot": -90}], "mirror": True},
                "hero": {"type": "studio", "items": [], "plinth": {"r": 1.2}, "spotFrom": [0, 9, 1], "cone": True},
            }
    json.dump({"DOC3D": th}, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"wrote {f} (from the built-in '{base}' + the measured grade / light / palette / pacing) - now edit it BY EYE against the "
          "sheets: tagline, accept, fonts, people, set templates, devices (studio/doc3d/looks.py lists every key)")


# ------------------------------------------------------------------ preview + compare
def compare(ref, ours, out=None, pairs=6):
    from studio import stickclone
    if not (os.path.isdir(ref) or os.path.exists(ref)):
        rs = refs(ref)
        if not rs:
            sys.exit(f"no reference video for {ref}")
        d = _u().path(ref, "refs") if os.path.isdir(_u().path(ref, "refs")) else os.path.dirname(rs[0])
        return stickclone.compare(d, ours, out, pairs)
    return stickclone.compare(ref, ours, out, pairs)


def _demo_doc(sid, th):
    """a ~12 s doc in the look: up to 3 of its set templates (else the built-in sets), slow push-ins, a stamp + a pill"""
    names = list((th.get("sets") or {}))[:3]
    sets, shots, t = {}, [], 0.0
    for k, nm in enumerate(names or ["hero"]):
        sets[f"s{k}"] = {"like": nm} if names else {"type": "studio", "items": [{"kind": "phone"}]}
        shots.append({"t": t, "set": f"s{k}", "in": {"type": "dissolve", "dur": .8} if k else {},
                      "cam": {"from": {"target": [0, 1.2, 0], "dist": 6, "elev": 12, "az": 20 - 15 * k, "fov": 34},
                              "to": {"target": [0, 1.2, 0], "dist": 5.2, "elev": 11, "az": 16 - 15 * k, "fov": 34}}})
        t += 4.0
    return {"title": th.get("name") or sid, "theme": sid, "duration": t, "music": False, "sets": sets, "shots": shots,
            "texts": [{"t": .6, "until": 3.8, "type": "stamp", "text": th.get("name") or sid, "sub": "3D Doc Studio look"},
                      {"t": 4.6, "until": 7.6, "type": "pill", "text": "YOUR LOOK", "color": "green", "x": .5, "y": .82}]}


def preview(sid, src=None, at=4.0, workers=2):
    from studio.doc3d import looks as LK
    U = _u()
    th = LK.get(sid)
    if not th:
        sys.exit(f"the look '{sid}' does not load (user_styles/{sid}/theme.json with a DOC3D dict?)")
    if not src:
        slug = f"_doc3dprev_{sid}"
        pd = os.path.join(ROOT, "projects", slug); os.makedirs(pd, exist_ok=True)
        json.dump(_demo_doc(sid, th), open(os.path.join(pd, "doc.json"), "w", encoding="utf-8"), indent=1)
        import studio.doc3d as D
        src = D.render(slug, workers=workers)
        at = 1.0
    dst = U.path(sid); os.makedirs(dst, exist_ok=True)
    d = _dur(src)
    a = max(0.0, min(float(at), max(0.0, d - 14)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-i", src, "-t", "14", "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "28",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", os.path.join(dst, "preview.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a + 3:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "4",
                    os.path.join(dst, "poster.jpg")], check=True)
    print("preview:", os.path.join(dst, "preview.mp4"))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd = a[0]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if cmd == "new":
        if len(a) < 2:
            sys.exit('usage: python -m studio.doc3dclone new "<name>" [--niche ...] [--from <video> | --link <url> [--n N]]')
        new(a[1], opt("--niche", ""), opt("--from"), opt("--link"), int(opt("--n", 1)))
    elif cmd == "windows":
        if not opt("--from"):
            sys.exit("usage: python -m studio.doc3dclone windows <id> --from <video> [--windows spec] [--cap 75]")
        windows(a[1], opt("--from"), opt("--windows"), float(opt("--cap", CAP)))
    elif cmd == "features":
        features(a[1])
    elif cmd == "zoom":
        zoom(a[1], a[2], a[3:])
    elif cmd == "scaffold":
        scaffold(a[1])
    elif cmd == "preview":
        preview(a[1], opt("--from"), float(opt("--at", 4)), int(opt("--workers", 2)))
    elif cmd == "compare":
        compare(a[1], a[2], opt("--out"), int(opt("--pairs", 6)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
