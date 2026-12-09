# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Final QC of a delivered video: python -m studio.final_qc <video.mp4> [sheet.jpg]
blackdetect (0.05 s flashes), freezedetect, repeated-frame share per 2 s window (slowed / barely-playing footage),
codec + pixel format, integrated loudness, and a 48-frame contact sheet."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, subprocess, sys


def run(args):
    return subprocess.run(args, capture_output=True, text=True, errors="replace").stderr


def main(v, sheet=None):
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate",
                           "-show_entries", "format=duration", "-of", "default=nw=1", v], capture_output=True, text=True, errors="replace").stdout
    print(info.strip().replace("\n", " | "))
    dur = float(re.search(r"duration=([\d.]+)", info).group(1))
    e = run(["ffmpeg", "-hide_banner", "-i", v, "-vf", "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.003:d=2.5", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)
    freezes = re.findall(r"freeze_start: ([\d.]+)", e)
    print("BLACK:", [(float(a), round(float(b) - float(a), 2)) for a, b in blacks] or "none")
    print("FREEZE:", [round(float(x), 1) for x in freezes] or "none")
    # repeated frames: share of near-zero frame differences per 2 s window
    e = run(["ffmpeg", "-hide_banner", "-i", v, "-an", "-vf", "scale=160:-2,format=gray,tblend=all_mode=difference,signalstats,"
             "metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"])
    vals = [float(x) for x in re.findall(r"YAVG=([\d.]+)", e)]
    bad = []
    for k in range(0, len(vals) - 60, 60):
        w = vals[k:k + 60]
        if max(w) > 1.0 and sum(1 for x in w if x < 0.06) / len(w) > 0.35:
            bad.append(round(k / 30, 1))
    print("SLOWED/REPEATED windows (s):", bad or "none")
    e = run(["ffmpeg", "-hide_banner", "-i", v, "-af", "ebur128", "-vn", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    print("LOUDNESS:", m[-1] if m else "?", "LUFS")
    if sheet:
        from PIL import Image, ImageDraw
        td = os.path.dirname(os.path.abspath(sheet)); ims = []
        for i in range(48):
            t = dur * (i + 0.5) / 48; p = os.path.join(td, f"_qc{i}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=320:180", p])
            ims.append((t, Image.open(p).copy())); os.remove(p)
        sh = Image.new("RGB", (8 * 320, 6 * 195)); d = ImageDraw.Draw(sh)
        for n, (t, im) in enumerate(ims):
            x, y = (n % 8) * 320, (n // 8) * 195; sh.paste(im, (x, y + 15)); d.text((x + 3, y + 1), f"{int(t // 60)}:{int(t % 60):02d}", fill=(200, 255, 61))
        sh.save(sheet, quality=82); print("sheet ->", sheet)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
