# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Background removal for product / object cutouts (rembg, runs on CPU).

  python -m studio.cutout <image-or-video> <out.png> [--at SECONDS] [--crop x,y,w,h]

Video input: the frame at --at is used. The result is a transparent PNG trimmed to the object with a small margin.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, subprocess, sys, tempfile


def cutout(src, dst, at=None, crop=None, margin=24):
    try:
        import truststore; truststore.inject_into_ssl()     # model download goes through the Windows cert store
    except ImportError:
        pass
    from rembg import remove, new_session
    from PIL import Image
    if src.lower().endswith((".mp4", ".mov", ".webm")):
        tmp = os.path.join(tempfile.mkdtemp(), "f.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at or 0), "-i", src, "-frames:v", "1", tmp], check=True)
        src = tmp
    im = Image.open(src).convert("RGBA")
    if crop:
        x, y, w, h = crop; im = im.crop((x, y, x + w, y + h))
    home = os.path.join(os.path.expanduser("~"), ".u2net")
    best = os.path.join(home, "isnet-general-use.onnx")       # best edges (~170 MB, downloaded once)
    model = "isnet-general-use" if os.path.exists(best) and os.path.getsize(best) > 170_000_000 else "u2netp"   # u2netp: 4.6 MB fallback
    out = remove(im, session=new_session(model))
    a = out.getchannel("A").point(lambda v: 0 if v < 110 else min(255, int((v - 110) * 255 / 120)))   # drop the soft halo
    out.putalpha(a)
    bb = a.getbbox()
    if bb:
        out = out.crop((max(bb[0] - margin, 0), max(bb[1] - margin, 0), min(bb[2] + margin, out.width), min(bb[3] + margin, out.height)))
    out.save(dst)
    return dst


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    at = float(a[a.index("--at") + 1]) if "--at" in a else None
    crop = tuple(int(v) for v in a[a.index("--crop") + 1].split(",")) if "--crop" in a else None
    print(cutout(a[0], a[1], at, crop))
