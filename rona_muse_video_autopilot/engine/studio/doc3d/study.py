# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d reference study: one video in -> its cuts, shot lengths, transitions, light, colour and camera speed per shot + contact
sheets to LOOK at (the facts behind research/doc3d/STYLE.md). Learns the LOOK only: the frames stay in research/ (git-ignored),
never in a member's video.

  python -m studio.doc3d.study <video> <out_dir> [--fps 10]

out_dir/ shots.json (every shot: start, end, length, how it starts: cut | dissolve | dip, luma, saturation, warmth, 3 main colours,
camera speed), summary.md (the numbers), sheet_NN.jpg (rows = shots: first / middle / last frame, labelled), cuts.jpg (one frame per
shot, small, the whole film at a glance), audio.png (loudness over time: where the music swells, where it drops out).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, statistics, subprocess, sys

import numpy as np


def probe(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                        "-of", "json", v], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]
    num, den = (s.get("r_frame_rate") or "30/1").split("/")
    return float(d.get("format", {}).get("duration") or 0), s.get("width"), s.get("height"), float(num) / float(den or 1)


def frames(v, fps, w=256):
    """the video at fps, w px wide, as RGB uint8 arrays (streamed: a 20-min film is ~12k small frames)"""
    dur, W, H, _ = probe(v)
    h = int(round(w * H / W / 2) * 2)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()


def feats(f):
    a = f.astype(np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    luma = a @ np.array([.2126, .7152, .0722], np.float32)
    hsv_h = np.histogram(luma, 16, (0, 1))[0].astype(np.float32)
    rg = np.histogram2d(a[..., 0].ravel(), a[..., 2].ravel(), 8, [[0, 1], [0, 1]])[0].ravel().astype(np.float32)
    hist = np.concatenate([hsv_h / hsv_h.sum(), rg / rg.sum()])
    return {"luma": float(luma.mean()), "sat": float(sat.mean()), "warm": float((a[..., 0] - a[..., 2]).mean()), "hist": hist, "small": luma[::4, ::4]}


def _soft(a):
    """a small grey frame, blurred a little: the blend test reads the pictures, not their grain or a few pixels of motion"""
    b = np.pad(a, 1, mode="edge")
    return (b[:-2, :-2] + b[:-2, 1:-1] + b[:-2, 2:] + b[1:-1, :-2] + 4 * b[1:-1, 1:-1] + b[1:-1, 2:] + b[2:, :-2] + b[2:, 1:-1] + b[2:, 2:]) / 12.0


# A DISSOLVE (2026-11-16, the Gaming Docs live test: "cuts 79 %, dissolves 21 %" on a channel that only cuts hard - every one of its
# "dissolves" was a camera move inside an animated graphic, a card changing on the same shot or moving footage) is a cross-fade
# between two DIFFERENT shots: the frames before and after differ as scenes (most of the picture changed - a card sliding or
# fading in over a picture that stays is no dissolve, nor a dim or a zoom of the same picture) AND every frame between is a mix of
# those two (fitted A + alpha x (B - A): alpha from ~0 to ~1, a small rest, some frames truly half-way - a hard cut inside moving
# footage jumps from 0 to 1). Calibrated on ffmpeg xfade fades of 0.5 / 1.0 s between different clips (tools/study_transitions_selftest.py)
# and the live test's 44 false dissolves.
DIS_KEPT = 0.35             # the share of the picture's content that stays the same (before vs after) from which it is ONE shot
DIS_CORR = 0.75             # before / after this alike (correlation of the small grey frames) = the same picture moved or dimmed
DIS_REST = 0.30             # median rest of the blend fit (x |B - A|) a real cross-fade stays under (motion inside the shots too)
DIS_MID, DIS_MID_REST = 2, 0.28   # frames truly half-way (alpha 0.15-0.85, rest under 0.28) a cross-fade has - a hard cut inside
                            # moving footage jumps from 0 to 1, a card sliding in over moving footage leaves a big rest (measured
                            # 2026-11-16: real 0.5 / 1 s cross-fades of trailer footage 0.12-0.27, a card fading + sliding in over
                            # moving footage 0.31-0.48)
BLACK = .03                 # a frame this dark (mean luma) is black: a fade to / from it is a dip, never a dissolve


def _is_dissolve(F, i, j):
    """the run [i, j) of steady change: a cross-fade between two DIFFERENT shots? -> (True | False, why) - see the note above"""
    a0, b0 = max(0, i - 2), min(len(F) - 1, j + 1)
    if F[a0]["luma"] < BLACK or F[b0]["luma"] < BLACK:
        return False, "a fade to / from black (a dip)"
    A, B = _soft(F[a0]["small"]), _soft(F[b0]["small"])
    same = np.abs(A - B) <= 0.055
    content = np.abs(A - np.median(A)) > 0.09
    kept = float(same[content].mean()) if content.sum() >= 20 else float(same.mean())
    if kept >= DIS_KEPT and float(same.mean()) >= DIS_KEPT:
        return False, "the picture stays (a graphic over it)"
    if A.std() > 0.02 and B.std() > 0.02 and float(np.corrcoef(A.ravel(), B.ravel())[0, 1]) >= DIS_CORR:
        return False, "the same picture (moved / dimmed)"
    D = B - A
    n2 = float((D * D).sum())
    if n2 < 1e-6:
        return False, "no change"
    al, rs = [], []
    for k in range(i, j):
        M = _soft(F[k]["small"])
        a = float(((M - A) * D).sum()) / n2
        ac = min(1.0, max(0.0, a))
        al.append(a); rs.append(float(np.sqrt(((M - A - ac * D) ** 2).sum() / n2)))
    if statistics.median(rs) > DIS_REST:
        return False, "the frames between are no mix of the two shots"
    if sum(1 for a, r in zip(al, rs) if 0.15 <= a <= 0.85 and r <= DIS_MID_REST) < DIS_MID:
        return False, "no frame half-way (a cut inside moving footage)"
    if al[-1] - al[0] < 0.4 or sum(1 for x, y in zip(al, al[1:]) if y < x - 0.15) > len(al) // 3:
        return False, "the mix does not go from one shot to the other"
    return True, "a cross-fade"


def _fading(F, i, fps):
    """frame i is part of a fade to black (the luma falls frame by frame into black within 1.2 s) or from black (it rises frame by
    frame out of one that ended within 1.2 s): the dip's own frames, never a cut of their own - a hard cut into or out of a black card
    (one jump) is no fade"""
    w = int(1.2 * fps)
    k = i
    while k < len(F) and k - i <= w and F[k]["luma"] >= BLACK and F[k]["luma"] <= F[k - 1]["luma"] + 0.004:
        k += 1
    if k < len(F) and k - i <= w and F[k]["luma"] < BLACK and k > i:
        return True
    k = i
    while k > 0 and i - k <= w and F[k - 1]["luma"] >= BLACK and F[k - 1]["luma"] <= F[k]["luma"] + 0.004:
        k -= 1
    return k > 0 and i - k <= w and F[k - 1]["luma"] < BLACK and k < i   # (k == i: a hard cut OUT of a black card - a cut)


def analyse(v, out, fps=10):
    os.makedirs(out, exist_ok=True)
    dur, W, H, vfps = probe(v)
    F = [feats(f) for f in frames(v, fps)]
    n = len(F)
    dh = [0.0] + [float(np.abs(F[i]["hist"] - F[i - 1]["hist"]).sum()) for i in range(1, n)]           # colour change frame to frame
    dm = [0.0] + [float(np.abs(F[i]["small"] - F[i - 1]["small"]).mean()) for i in range(1, n)]         # picture change (motion)
    med = statistics.median(dh) if dh else 0
    cut_thr = max(.35, med * 6)
    starts, kinds = [0], ["start"]
    i = 1
    while i < n:
        # a dissolve FIRST (a 0.5 s cross-fade passes the cut bar on every frame): 0.4-2 s of steady change whose ends differ like a
        # cut AND whose frames between mix the two shots (_is_dissolve - an animated graphic or moving footage does not)
        if i + 4 < n and all(dh[k] > med * 2.2 for k in range(i, i + 4)):
            j = i
            while j < n and dh[j] > med * 2.2 and j - i < 2.2 * fps:
                j += 1
            if (4 <= j - i <= 2.2 * fps and float(np.abs(F[j - 1]["hist"] - F[i - 1]["hist"]).sum()) > cut_thr * 1.4 and i - starts[-1] >= 3
                    and _is_dissolve(F, i, j)[0]):
                starts.append(i + (j - i) // 2); kinds.append("dissolve")
                i = j + 1; continue
        if dh[i] > cut_thr and dh[i] >= max(dh[max(0, i - 2):i + 3]) and not _fading(F, i, fps):   # a hard cut: one big jump
            if i - starts[-1] >= 3:                                                        # (a cut INTO a black card too - a dip
                starts.append(i); kinds.append("cut")                                      #  fades: its frames are _fading)
            i += 2; continue
        if F[i]["luma"] < BLACK and F[i - 1]["luma"] >= BLACK:                             # into black: a dip
            j = i
            while j < n and F[j]["luma"] < BLACK:
                j += 1
            if j < n and j - starts[-1] >= 3:
                starts.append(j); kinds.append("dip")
            i = j + 1; continue
        i += 1
    shots = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else n
        body = range(s + 1, max(s + 2, e - 1))
        mo = [dm[x] for x in body if x < n] or [0]
        shots.append({"i": k, "start": round(s / fps, 2), "end": round(e / fps, 2), "len": round((e - s) / fps, 2), "in": kinds[k],
                      "luma": round(statistics.median(F[x]["luma"] for x in range(s, e)), 3), "sat": round(statistics.median(F[x]["sat"] for x in range(s, e)), 3),
                      "warm": round(statistics.median(F[x]["warm"] for x in range(s, e)), 3), "motion": round(statistics.median(mo) * 1000, 2)})
    json.dump(shots, open(os.path.join(out, "shots.json"), "w"), indent=1)
    _sheets(v, shots, out, W, H)
    _audio(v, out)
    L = [s["len"] for s in shots[1:-1]] or [s["len"] for s in shots]
    tr = {k: sum(1 for s in shots if s["in"] == k) for k in ("cut", "dissolve", "dip")}
    md = [f"# {os.path.basename(v)}", "", f"- length {dur / 60:.1f} min, {W}x{H} @ {vfps:.2f} fps, {len(shots)} shots",
          f"- shot length: median {statistics.median(L):.1f} s, mean {statistics.mean(L):.1f} s, p10 {np.percentile(L, 10):.1f} s, p90 {np.percentile(L, 90):.1f} s, longest {max(L):.1f} s",
          f"- transitions: {tr['cut']} cuts, {tr['dissolve']} dissolves, {tr['dip']} dips to black",
          f"- light: median luma {statistics.median(s['luma'] for s in shots):.2f} (0 black - 1 white), saturation {statistics.median(s['sat'] for s in shots):.2f}, "
          f"warmth {statistics.median(s['warm'] for s in shots):+.3f} (red - blue)",
          f"- camera / picture speed per shot (x1000 mean change per 1/{fps} s): median {statistics.median(s['motion'] for s in shots):.1f}, "
          f"still shots (< 2) {sum(1 for s in shots if s['motion'] < 2)}, fast (> 15) {sum(1 for s in shots if s['motion'] > 15)}",
          "", "| # | start | len | in | luma | sat | warm | motion |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| {s['i']} | {s['start']:.1f} | {s['len']:.1f} | {s['in']} | {s['luma']:.2f} | {s['sat']:.2f} | {s['warm']:+.2f} | {s['motion']:.1f} |" for s in shots]
    open(os.path.join(out, "summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md[:8]))
    return shots


def _grab(v, t, w=480):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", v, "-frames:v", "1", "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    from PIL import Image
    import io
    try:
        return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception:
        return None


def _sheets(v, shots, out, W, H):
    from PIL import Image, ImageDraw
    tw = 480; th = int(tw * H / W)
    rows_per = 6
    for p0 in range(0, len(shots), rows_per):
        part = shots[p0:p0 + rows_per]
        sh = Image.new("RGB", (tw * 3, th * len(part)), (10, 10, 12)); d = ImageDraw.Draw(sh)
        for r, s in enumerate(part):
            for c, t in enumerate([s["start"] + .15, (s["start"] + s["end"]) / 2, s["end"] - .2]):
                im = _grab(v, t, tw)
                if im:
                    sh.paste(im.resize((tw, th)), (c * tw, r * th))
            d.rectangle([0, r * th, 360, r * th + 22], fill=(0, 0, 0))
            d.text((6, r * th + 5), f"#{s['i']} {s['start']:.1f}s  {s['len']:.1f}s  in:{s['in']}  motion {s['motion']}", fill=(255, 210, 63))
        sh.save(os.path.join(out, f"sheet_{p0 // rows_per:02d}.jpg"), quality=85)
    cols, tw2 = 8, 240; th2 = int(tw2 * H / W); rows = (len(shots) + cols - 1) // cols
    cs = Image.new("RGB", (cols * tw2, rows * th2), (10, 10, 12)); d = ImageDraw.Draw(cs)
    for k, s in enumerate(shots):
        im = _grab(v, (s["start"] + s["end"]) / 2, tw2)
        if im:
            cs.paste(im.resize((tw2, th2)), ((k % cols) * tw2, (k // cols) * th2))
        d.text(((k % cols) * tw2 + 4, (k // cols) * th2 + 3), f"{k} {s['len']:.1f}s", fill=(255, 210, 63))
    cs.save(os.path.join(out, "cuts.jpg"), quality=85)


def _audio(v, out):
    """momentary loudness every 0.5 s -> audio.png (music swells, silences, the voice level)"""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", v, "-af", "ebur128=framelog=verbose", "-f", "null", "-"], capture_output=True, text=True)
    pts = []
    for line in r.stderr.splitlines():
        if "t:" in line and " M:" in line:
            try:
                t = float(line.split("t:")[1].split()[0]); m = float(line.split(" M:")[1].split()[0]); pts.append((t, m))
            except (ValueError, IndexError):
                pass
    if not pts:
        return
    json.dump(pts[::5], open(os.path.join(out, "loudness.json"), "w"))
    from PIL import Image, ImageDraw
    Wd, Hd = 1600, 260; im = Image.new("RGB", (Wd, Hd), (12, 12, 14)); d = ImageDraw.Draw(im)
    T = pts[-1][0] or 1
    for db in (-14, -20, -30, -40):
        y = int((-db - 5) / 50 * Hd); d.line([0, y, Wd, y], fill=(40, 40, 46)); d.text((4, y - 12), f"{db} LUFS", fill=(120, 120, 130))
    d.line([(int(t / T * Wd), int((-max(m, -55) - 5) / 50 * Hd)) for t, m in pts], fill=(58, 215, 255), width=1)
    im.save(os.path.join(out, "audio.png"))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); sys.exit(1)
    analyse(a[0], a[1], int(a[a.index("--fps") + 1]) if "--fps" in a else 10)
