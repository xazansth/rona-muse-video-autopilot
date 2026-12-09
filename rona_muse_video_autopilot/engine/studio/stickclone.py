# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""STICKMAN CLONE - turn a stickman channel's LOOK into a new stickman theme (Stickman Studio "Clone a stickman channel's style", V3.5).

The request is a Video Reaper request with "format": "stickman" (user_styles/<id>/request.json, + "stickman": {"aspect"}); the reference
comes in as windows of the video(s) through studio.reapchannel (pick -> fetch: the YouTube lock, one download at a time, byte ranges).
This module reads those windows and writes the theme the stickman engine loads by id ("theme": "<id>" in a scene.json):

  python -m studio.stickclone features <id>         1-fps frames of every reference window -> research/sheet_<win>.jpg (5x5, one per 3 s),
                                                     measured look -> research/stickfeatures.json + research/STICK_NOTES.md:
                                                     white-card share, sky / soil / page colours, horizon height, ink + line weight,
                                                     accent colours, cut rhythm, nearest built-in theme. LOOK at every sheet after it.
  python -m studio.stickclone zoom <id> <win> <t> [<t> ...]   full-size frames (research/f_<win>_<t>.jpg): head shape, eyes, hands, type
  python -m studio.stickclone scaffold <id>         user_styles/<id>/theme.json = {"STICKMAN": nearest theme + the measured colours}
                                                     (never overwrites) - then edit it by eye (fig: head / lw / ol / hands / fstyle;
                                                     scene: bg / palette / caption_style / cam_dy; the sets it uses)
  python -m studio.stickclone preview <id> [--theme <id>] [--out <dir>] [--from <sample.mp4>]   a ~12 s 16:9 demo in the look (white card + a figure on a
                                                     flat_land beat + a painted set) -> user_styles/<id>/preview.mp4 + poster.jpg
                                                     (--theme / --out: a built-in theme -> app/static/styles/stickman_<theme>.mp4/.jpg;
                                                     --from: cut the reel from the rendered sample instead of the demo)
  python -m studio.stickclone compare <id | ref video | refs dir> <our video> [--out out/compare.jpg] [--pairs 6]
                                                     reference frame | our frame, 6 rows: each of our frames (evenly spread) next to the
                                                     reference frame that looks most alike (colour layout) - the side-by-side check

Rules: rebuild the LOOK only (colours, line weight, proportions, face, type, sets, camera, pacing) - never the reference's characters,
names, logos, text, maps / photos or audio. Members' looks stay in user_styles/<id>/ (git-ignored); a built-in look goes into
studio/stickman/themes.py THEMES (owner only).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VID = (".mp4", ".mov", ".mkv", ".webm", ".m4v")


def _u():
    from studio import user_styles as U
    return U


def refs(sid):
    """the reference windows of a stickman request (refs/v<N>_w<K>.mp4 from reapchannel fetch, else ref/<upload>)"""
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
    """decoded RGB frames (numpy, w x w*9/16) at fps"""
    import numpy as np
    h = int(w * 9 / 16) // 2 * 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    a = np.frombuffer(p.stdout, dtype=np.uint8)
    n = a.size // (w * h * 3)
    return a[:n * w * h * 3].reshape(n, h, w, 3)


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in c)


def _cuts(src):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x.split("pts_time:")[1].split()[0]) for x in p.stderr.splitlines() if "pts_time:" in x]


def measure(files):
    """the look in numbers from a list of reference windows"""
    import numpy as np
    fps = min(1.0, 600.0 / max(1.0, sum(_dur(f) for f in files)))       # <= ~600 frames whatever the reference length
    F = [fr for f in files for fr in _frames(f, fps=fps)]
    if not F:
        sys.exit("no frames - is the reference downloaded? (python -m studio.reapchannel fetch <id>)")
    F = np.stack(F).astype(np.float32)
    n, H, W, _ = F.shape
    lum = F.mean(axis=3)
    white = [(fr.mean() > 238 and (fr > 235).mean() > .8) for fr in lum]
    scenes = F[[i for i in range(n) if not white[i]]] if not all(white) else F
    top = np.median(scenes[:, :int(H * .25)].reshape(-1, 3), axis=0)
    bot = np.median(scenes[:, int(H * .85):].reshape(-1, 3), axis=0)
    # horizon: the row where the colour changes most between the top and bottom medians (per frame, median over frames)
    hz = []
    for fr in scenes:
        rows = fr.mean(axis=1)
        d = np.abs(np.diff(rows, axis=0)).sum(axis=1)
        k = int(np.argmax(d[int(H * .3):int(H * .9)])) + int(H * .3)
        hz.append(k / H)
    # ink: the darkest common colour; line weight: horizontal run lengths of dark pixels (thin strokes) in 1280-wide frames
    dark = scenes.reshape(-1, 3)[scenes.reshape(-1, 3).mean(axis=1) < 60]
    ink = np.median(dark, axis=0) if len(dark) else np.array([20, 20, 20])
    runs = []
    for f in files[:3]:
        for fr in _frames(f, fps=.5, w=1280)[:40]:
            g = fr.mean(axis=2) < 70
            for y in range(0, g.shape[0], 9):
                r = g[y]; i = 0
                while i < len(r):
                    if r[i]:
                        j = i
                        while j < len(r) and r[j]:
                            j += 1
                        if 1 < j - i < 25:
                            runs.append(j - i)
                        i = j
                    else:
                        i += 1
    lw720 = float(np.median(runs)) if runs else 4.0                       # px at 1280x720 (those frames are 1280 x 720)
    # accents: saturated pixels that are neither sky nor soil, clustered roughly by hue
    px = F.reshape(-1, 3)[::7]
    mx, mn = px.max(axis=1), px.min(axis=1)
    sat = (mx - mn) / np.maximum(mx, 1)
    far = (np.abs(px - top).sum(axis=1) > 90) & (np.abs(px - bot).sum(axis=1) > 90)
    acc = px[(sat > .55) & (mx > 120) & far]
    accents = []
    if len(acc):
        import colorsys
        hues = np.array([colorsys.rgb_to_hsv(*(c / 255))[0] for c in acc[::max(1, len(acc) // 4000)]])
        bins = np.histogram(hues, bins=12, range=(0, 1))[0]
        for b in np.argsort(-bins)[:4]:
            if bins[b] < max(20, .04 * bins.sum()):
                continue
            sel = acc[::max(1, len(acc) // 4000)][(hues >= b / 12) & (hues < (b + 1) / 12)]
            accents.append({"hex": _hex(np.median(sel, axis=0)), "share": round(float(bins[b] / bins.sum()), 2)})
    cuts, span = [], 0.0
    for f in files:
        cuts += _cuts(f); span += _dur(f)
    return {"frames": int(n), "white_cards": round(sum(white) / n, 2), "sky_or_top": _hex(top), "soil_or_bottom": _hex(bot),
            "horizon_from_top": round(float(np.median(hz)), 2), "ink": _hex(ink), "line_px_at_720p": round(lw720, 1),
            "accents": accents, "cuts": len(cuts), "seconds": round(span, 1), "shot_s": round(span / max(1, len(cuts)), 1)}


def nearest(m):
    """the built-in theme closest to the measured look (page / sky colour + line weight + white-card share)"""
    from studio.stickman import themes as T
    import numpy as np
    def rgb(h):
        h = str(h).lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)
    best = None
    for k, th in T.THEMES.items():
        sc, fig = th["scene"], th["fig"]
        d = np.abs(rgb(sc["bg"]) - rgb(m["sky_or_top"] if m["white_cards"] < .5 else "#ffffff")).sum() / 3
        d += abs((fig.get("lw", .034) * 720 * .6) - m["line_px_at_720p"]) * 6
        if best is None or d < best[0]:
            best = (d, k)
    return best[1]


def features(sid):
    U = _u()
    fs = refs(sid)
    if not fs:
        sys.exit(f"{sid}: no reference windows yet - python -m studio.reapchannel pick {sid} -> fetch {sid}")
    out = U.path(sid, "research"); os.makedirs(out, exist_ok=True)
    for f in fs:
        nm = os.path.splitext(os.path.basename(f))[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", "fps=1/3,scale=320:-2,tile=5x5", "-frames:v", "1",
                        os.path.join(out, f"sheet_{nm}.jpg")], check=True)
    m = measure(fs)
    m["nearest_theme"] = nearest(m)
    json.dump(m, open(os.path.join(out, "stickfeatures.json"), "w", encoding="utf-8"), indent=1)
    acc = ", ".join(f"{a['hex']} ({int(a['share'] * 100)} %)" for a in m["accents"]) or "none"
    md = f"""# Stickman look - measured (python -m studio.stickclone features {sid})
Windows: {len(fs)} ({m['seconds']} s, {m['frames']} frames at 1 fps). LOOK at every research/sheet_*.jpg before trusting a number.

- White cards (a plain white frame + one object / word): {int(m['white_cards'] * 100)} % of frames
- Scene colours: top / sky {m['sky_or_top']}, bottom / soil {m['soil_or_bottom']}, horizon at {int(m['horizon_from_top'] * 100)} % from the top
- Ink {m['ink']}, line weight ~{m['line_px_at_720p']} px at 720p (figure lw = px / figure height in px)
- Accent colours: {acc}
- Cut rhythm: {m['cuts']} cuts, a new shot every ~{m['shot_s']} s
- Nearest built-in theme: {m['nearest_theme']} (scaffold starts from it)

Break the look down BY EYE (zoom frames: python -m studio.stickclone zoom {sid} <window> <t>): background colour / texture, line weight,
figure proportions + head shape, face (eyes, mouth, brows), hands / feet, colour accents and what they mean, text / caption style + font,
set style (flat / painted / photo-like -> our own drawn sets), camera moves, pacing. Never copy characters, names, logos, text, maps,
photos or audio - rebuild the look only.
"""
    open(os.path.join(out, "STICK_NOTES.md"), "w", encoding="utf-8").write(md)
    print(md)


def zoom(sid, win, ts):
    U = _u()
    src = next((f for f in refs(sid) if os.path.splitext(os.path.basename(f))[0] == win or os.path.basename(f) == win), None)
    if not src:
        sys.exit(f"no window {win} - windows: {', '.join(os.path.splitext(os.path.basename(f))[0] for f in refs(sid))}")
    for t in ts:
        f = U.path(sid, "research", f"f_{win}_{t}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", "-q:v", "2", f], check=True); print(f)


def scaffold(sid):
    from studio.stickman import themes as T
    U = _u()
    f = U.path(sid, "theme.json")
    if os.path.exists(f):
        sys.exit(f"{f} already exists - edit it")
    fp = U.path(sid, "research", "stickfeatures.json")
    m = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else None
    base = (m or {}).get("nearest_theme") or "classic"
    th = json.loads(json.dumps(T.THEMES[base]))
    r = U.read(sid)
    th.update(name=r.get("name") or sid, spec="clone", example="", based_on=base, niche=r.get("niche") or th["niche"])
    if m:
        sc = th["scene"]
        sc["palette"] = {**(sc.get("palette") or {}), "sky": m["sky_or_top"], "soil": m["soil_or_bottom"]}
        if m["white_cards"] >= .25:
            sc["bg"] = "#ffffff"
        sc["ink"] = m["ink"]
        if m["accents"]:
            sc["accent"] = m["accents"][0]["hex"]
        if m["horizon_from_top"] > .55:                      # a flat-land look (horizon low): the feet line sits near the bottom
            sc["cam_dy"] = 530
    json.dump({"STICKMAN": th}, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"wrote {f} (from the built-in '{base}' + the measured colours) - now edit it BY EYE against the sheets")


DEMO = [  # a ~12 s demo that shows every part of a look: a white card, a figure on the flat land, a figure on a painted set, a text card
    {"t": 0, "set": "void", "bg": "#ffffff", "ground": False, "items": [
        {"type": "fig", "id": "hero", "x": 540, "h": 880, "face": 1, "acts": [{"act": "wave", "mood": "happy"}]}]},
    {"t": 2.6, "set": {"name": "flat_land", "trees": [[-420, 230], [1600, 250]], "clouds": [[-250, 420, 140], [1450, 360, 120]]}, "items": [
        {"type": "fig", "id": "hero", "x": 330, "h": 860, "face": 1, "acts": [{"act": "point", "at": [900, 1300], "mood": "smile"}]},
        {"type": "fire", "x": 900, "y": 1390, "size": 240}]},
    {"t": 5.4, "set": "void", "bg": "#ffffff", "ground": False, "items": [
        {"type": "text", "text": "10,000 years", "x": 540, "y": 900, "size": 220, "color": "accent", "font": "hand"}]},
    {"t": 7.6, "set": {"name": "village"}, "items": [
        {"type": "fig", "id": "hero", "x": 300, "h": 820, "face": 1, "acts": [{"act": "talk", "mood": "smile"}]},
        {"type": "fig", "id": "pal", "x": 760, "h": 800, "face": -1, "acts": [{"act": "shock", "mood": "o"}]}]},
    {"t": 10.2, "set": "void", "bg": "#ffffff", "ground": False, "items": [
        {"type": "clock", "x": 540, "y": 900, "size": 480, "spin": 2},
        {"type": "cross", "style": "brush", "x": 540, "y": 900, "size": 580, "color": "red", "t": 10.8}]},
]


def preview(sid, theme=None, out=None, src=None):
    """render the demo in the look -> preview.mp4 (720p, muted) + poster.jpg; src = cut the reel from a rendered sample instead
    (its first ~14 s: the sample in the look, no extra render)"""
    U = _u()
    theme = theme or sid
    from studio.stickman import themes as T
    if not T.get(theme):
        sys.exit(f"the look '{theme}' does not load (user_styles/{theme}/theme.json?)")
    if src:
        dst = out or U.path(sid); os.makedirs(dst, exist_ok=True); name = "preview" if not out else f"stickman_{theme}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", "14", "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "30", "-preset", "slow",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", os.path.join(dst, name + ".mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "4", "-i", src, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "4",
                        os.path.join(dst, ("poster" if not out else name) + ".jpg")], check=True)
        print("preview:", os.path.join(dst, name + ".mp4")); return
    pd = os.path.join(ROOT, "projects", f"_stickprev_{theme}")
    os.makedirs(pd, exist_ok=True)
    json.dump({"theme": theme, "aspect": "16:9", "duration": 12.4, "captions": False, "beats": DEMO},
              open(os.path.join(pd, "scene.json"), "w", encoding="utf-8"), indent=1)
    env = dict(os.environ, RONA_WORKERS=os.environ.get("RONA_WORKERS", "2"))
    r = subprocess.run([sys.executable, "-m", "studio.stickman", "render", pd], cwd=ROOT, env=env)
    vid = next((os.path.join(pd, "out", f) for f in ("video.mp4", "short.mp4") if os.path.exists(os.path.join(pd, "out", f))), None)
    if r.returncode or not vid:
        sys.exit("the preview render failed - see the output above")
    dst = out or U.path(sid)
    os.makedirs(dst, exist_ok=True)
    name = "preview" if not out else f"stickman_{theme}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "30", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", os.path.join(dst, name + ".mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "3.6", "-i", vid, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "4",
                    os.path.join(dst, ("poster" if not out else name) + ".jpg")], check=True)
    print("preview:", os.path.join(dst, name + ".mp4"))


def _sample(src, n, w=640):
    """n frames evenly spread over a video (or a list of videos), skipping the first / last 4 %"""
    import numpy as np
    srcs = src if isinstance(src, list) else [src]
    durs = [_dur(s) for s in srcs]
    tot = sum(durs); out = []
    for i in range(n):
        t = tot * (.04 + .92 * (i + .5) / n)
        for s, d in zip(srcs, durs):
            if t < d:
                h = int(w * 9 / 16) // 2 * 2
                p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", s, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                                    "-pix_fmt", "rgb24", "-"], capture_output=True)
                out.append(np.frombuffer(p.stdout, dtype=np.uint8)[:w * h * 3].reshape(h, w, 3)); break
            t -= d
    return out


def compare(ref, ours, out=None, pairs=6):
    """reference | ours, `pairs` rows: our frames evenly spread, each beside the most alike reference frame (8x8 colour layout)"""
    import numpy as np
    from PIL import Image, ImageDraw
    if os.path.isdir(ref):
        rs = sorted(f for f in glob.glob(os.path.join(ref, "*")) if f.lower().endswith(VID))
    elif os.path.exists(ref):
        rs = [ref]
    else:
        rs = refs(ref)
    if not rs:
        sys.exit(f"no reference video for {ref}")
    fps = min(1.0, 400.0 / max(1.0, sum(_dur(s) for s in rs)))          # <= ~400 reference frames (a 1-hour reference: one every 9 s)
    R = [fr for s in rs for fr in _frames(s, fps=fps, w=640)]
    sig = lambda a: np.asarray(Image.fromarray(a).resize((8, 5), Image.BILINEAR), dtype=np.float32).ravel()
    RS = [sig(a) for a in R]
    O = _sample(ours, pairs)
    used, rows = set(), []
    for o in O:
        so = sig(o)
        order = sorted(range(len(R)), key=lambda i: float(np.abs(RS[i] - so).mean()))
        k = next((i for i in order if all(abs(i - u) > 4 for u in used)), order[0]); used.add(k)
        rows.append((R[k], o))
    w, h = 640, rows[0][0].shape[0]
    img = Image.new("RGB", (w * 2 + 30, (h + 10) * len(rows) + 40), (24, 24, 24))
    d = ImageDraw.Draw(img); d.text((10, 10), "REFERENCE", fill=(255, 255, 255)); d.text((w + 30, 10), "OURS (clone)", fill=(255, 255, 255))
    for i, (a, b) in enumerate(rows):
        y = 40 + i * (h + 10)
        img.paste(Image.fromarray(a), (0, y)); img.paste(Image.fromarray(b), (w + 30, y))
    out = out or os.path.join(os.path.dirname(os.path.abspath(ours)), "compare.jpg")      # next to our video (out/compare.jpg)
    img.save(out, quality=88); print("compare:", out)


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd = a[0]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if cmd == "features":
        features(a[1])
    elif cmd == "zoom":
        zoom(a[1], a[2], a[3:])
    elif cmd == "scaffold":
        scaffold(a[1])
    elif cmd == "preview":
        preview(a[1], opt("--theme"), opt("--out"), opt("--from"))
    elif cmd == "compare":
        compare(a[1], a[2], opt("--out"), int(opt("--pairs", 6)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
