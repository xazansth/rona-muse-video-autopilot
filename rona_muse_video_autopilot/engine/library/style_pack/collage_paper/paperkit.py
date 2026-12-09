"""Paper Collage kit: halftone / duotone cut-outs, torn paper pieces with a white fibre rim, paper textures, rubber stamps.
All generated with PIL from our own (public domain) images.  python user_styles/collage_paper/paperkit.py  -> builds tex/"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
ROOT = os.path.dirname(os.path.dirname(HERE))
FONTS = os.path.join(ROOT, "library", "fonts")

CREAM, SALMON, NAVY, MUSTARD, INK, SKY = (239, 230, 210), (224, 122, 95), (61, 74, 140), (232, 176, 74), (24, 22, 20), (150, 186, 214)


def _hex(c):
    if isinstance(c, str):
        c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return c


# ------------------------------------------------------------------ halftone
def coverage(gray, cell=8, angle=45, ss=3):
    """dot-screen coverage mask (L, 255 = ink) of a grayscale image, rotated screen, supersampled"""
    w, h = gray.size
    big = gray.resize((w * ss, h * ss), Image.BICUBIC)
    rot = big.rotate(angle, expand=True, fillcolor=255)
    rw, rh = rot.size
    c = cell * ss
    small = rot.resize((max(1, rw // c), max(1, rh // c)), Image.BOX)
    px = small.load()
    m = Image.new("L", (rw, rh), 0); d = ImageDraw.Draw(m)
    for j in range(small.size[1]):
        for i in range(small.size[0]):
            dark = 1 - px[i, j] / 255.0
            if dark < .04:
                continue
            r = c * .5 * math.sqrt(dark) * 1.38
            cx, cy = i * c + c / 2, j * c + c / 2
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    back = m.rotate(-angle, expand=True)
    bw, bh = back.size
    left, top = (bw - w * ss) // 2, (bh - h * ss) // 2
    return back.crop((left, top, left + w * ss, top + h * ss)).resize((w, h), Image.LANCZOS)


def halftone(src, out, width=1400, cell=7, ink=INK, paper=CREAM, tone=.28, contrast=1.35, gamma=.9, alpha=None, crop=None):
    """photo -> duotone halftone (ink dots on paper colour + a faint continuous tone so detail survives).
    paper=None keeps transparency (for cut-outs). alpha: optional L mask."""
    im = Image.open(src)
    if crop:
        im = im.crop(crop)
    a = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    im = im.convert("L")
    if im.width != width:
        hh = round(im.height * width / im.width)
        im = im.resize((width, hh), Image.LANCZOS); a = a.resize((width, hh), Image.LANCZOS) if a else None
    im = ImageOps.autocontrast(im, cutoff=1)
    im = im.point(lambda v: max(0, min(255, int(((v / 255) ** gamma - .5) * contrast * 255 + 128))))
    cov = coverage(im, cell)
    tonem = ImageOps.invert(im).point(lambda v: int(v * tone))
    m = ImageChops.lighter(cov, tonem)
    ink, pap = _hex(ink), _hex(paper or (255, 255, 255))
    base = Image.new("RGB", im.size, pap)
    res = Image.composite(Image.new("RGB", im.size, ink), base, m).convert("RGBA")
    if paper is None:
        res.putalpha(ImageChops.multiply(m, a) if a else m)
    elif a:
        res.putalpha(a)
    if alpha is not None:
        res.putalpha(ImageChops.multiply(res.getchannel("A"), alpha.resize(res.size)))
    if out:
        res.save(out)
    return res


# ------------------------------------------------------------------ torn paper
def _edge(n, amp, rnd):
    v, out = 0.0, []
    for _ in range(n):
        v += rnd.uniform(-amp * .22, amp * .22); v *= .94
        out.append(abs(v) * 1.2 + rnd.uniform(0, amp * .18))
    return out


def torn_mask(w, h, amp=12, inset=0, seed=1, step=5, sides="tblr"):
    """irregular torn outline mask (L). sides = which edges are torn (others straight)"""
    rnd = random.Random(seed)
    pts = []
    def side(name, n):
        return _edge(n, amp, rnd) if name in sides else [0] * n
    nx, ny = max(2, w // step), max(2, h // step)
    t, r, b, l = side("t", nx), side("r", ny), side("b", nx), side("l", ny)
    for i in range(nx):
        pts.append((i * w / (nx - 1), inset + t[i]))
    for i in range(ny):
        pts.append((w - inset - r[i], i * h / (ny - 1)))
    for i in range(nx):
        pts.append((w - i * w / (nx - 1), h - inset - b[i]))
    for i in range(ny):
        pts.append((inset + l[i], h - i * h / (ny - 1)))
    ss = 2
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return m.resize((w, h), Image.LANCZOS)


def grain(size, strength=22, base=128, seed=0):
    random.seed(seed)
    n = Image.effect_noise(size, strength).convert("L")
    blot = Image.effect_noise((max(1, size[0] // 40), max(1, size[1] // 40)), 60).convert("L").resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(20))
    return ImageChops.blend(n, blot, .35)


def paperize(img, amount=.10, seed=0):
    """multiply a fibre/grain texture over an RGB(A) image"""
    rgb = img.convert("RGB")
    g = grain(rgb.size, 30, seed=seed).point(lambda v: int(255 - amount * (255 - v) * 1.6))
    res = ImageChops.multiply(rgb, Image.merge("RGB", (g, g, g)))
    if img.mode == "RGBA":
        res = res.convert("RGBA"); res.putalpha(img.getchannel("A"))
    return res


def torn_piece(out, w, h, fill, seed=1, amp=20, rim=(250, 246, 238), sides="tblr", shadow=True, dots=None):
    """a torn piece of coloured paper (or an image) with a white fibre rim + baked soft shadow.
    fill: colour or PIL image (cropped/resized to w x h). dots: (colour, cell) for halftone-dotted paper."""
    pad = 40
    if isinstance(fill, Image.Image):
        face = ImageOps.fit(fill.convert("RGB"), (w, h), Image.LANCZOS)
    else:
        face = Image.new("RGB", (w, h), _hex(fill))
        if dots:
            col, cell = dots
            grad = Image.linear_gradient("L").resize((w, h)).rotate(30, expand=False, fillcolor=0)
            cov = coverage(grad.point(lambda v: 255 - int(v * .75)), cell)
            face = Image.composite(Image.new("RGB", (w, h), _hex(col)), face, cov)
        face = paperize(face, .12, seed)
    outer = torn_mask(w, h, amp, 0, seed, sides=sides)
    inner = torn_mask(w, h, amp * 1.1, amp * .45, seed + 77, sides=sides)
    inner = ImageChops.multiply(inner, outer)
    card = Image.composite(face, Image.new("RGB", (w, h), rim), inner).convert("RGBA")
    card.putalpha(outer)
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sm = Image.new("L", canvas.size, 0); sm.paste(outer.point(lambda v: int(v * .45)), (pad + 6, pad + 10))
        sh.putalpha(sm.filter(ImageFilter.GaussianBlur(12)))
        canvas = Image.alpha_composite(canvas, sh)
    canvas.alpha_composite(card, (pad, pad))
    if out:
        canvas.save(out)
    return canvas


def sticker(src_rgba, out, border=10, col=(250, 247, 240), shadow=True):
    """white sticker outline around a transparent cut-out (dilated alpha) + soft shadow"""
    a = src_rgba.getchannel("A")
    pad = border + 40
    w, h = src_rgba.size
    A = Image.new("L", (w + pad * 2, h + pad * 2), 0); A.paste(a.point(lambda v: 255 if v > 90 else 0), (pad, pad))
    dil = A.filter(ImageFilter.MaxFilter(border * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2))
    canvas = Image.new("RGBA", A.size, (0, 0, 0, 0))
    if shadow:
        sm = Image.new("L", A.size, 0); sm.paste(dil.point(lambda v: int(v * .45)), (6, 12))
        sh = Image.new("RGBA", A.size, (0, 0, 0, 0)); sh.putalpha(sm.filter(ImageFilter.GaussianBlur(14)))
        canvas = Image.alpha_composite(canvas, sh)
    wl = Image.new("RGBA", A.size, col + (0,)); wl.putalpha(dil)
    canvas = Image.alpha_composite(canvas, wl)
    canvas.alpha_composite(src_rgba, (pad, pad))
    if out:
        canvas.save(out)
    return canvas


def stamp(text, out, col=(200, 50, 31), size=150, font="Anton-Regular.ttf", seed=3, sub=""):
    """distressed rubber stamp: double border, caps, speckled ink"""
    f = ImageFont.truetype(os.path.join(FONTS, font), size)
    fs = ImageFont.truetype(os.path.join(FONTS, "CourierPrime-Bold.ttf"), int(size * .22)) if sub else None
    tw = int(f.getlength(text)); th = int(size * 1.05)
    W = tw + 120; H = th + 90 + (int(size * .32) if sub else 0)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle((8, 8, W - 8, H - 8), 22, outline=255, width=12)
    d.rounded_rectangle((26, 26, W - 26, H - 26), 14, outline=255, width=4)
    d.text((W / 2, 42), text, font=f, fill=255, anchor="mt")
    if sub:
        d.text((W / 2, H - 42), sub, font=fs, fill=255, anchor="mb")
    random.seed(seed)
    n = Image.effect_noise((W, H), 90).convert("L").filter(ImageFilter.GaussianBlur(1.4)).point(lambda v: 0 if v < 38 else 255)
    blot = Image.effect_noise((W // 30 + 1, H // 30 + 1), 80).convert("L").resize((W, H), Image.BICUBIC).point(lambda v: 0 if v < 35 else 255)
    m = ImageChops.multiply(m, ImageChops.multiply(n, blot)).point(lambda v: int(v * .92))
    res = Image.new("RGBA", (W, H), _hex(col) + (0,)); res.putalpha(m)
    if out:
        res.save(out)
    return res


def build_tex():
    os.makedirs(TEX, exist_ok=True)
    random.seed(7)
    # full-frame paper backgrounds
    for name, col, amt in (("bg_dark", (26, 24, 23), .5), ("bg_cream", CREAM, .10), ("bg_navy", (34, 40, 74), .35)):
        im = paperize(Image.new("RGB", (1920, 1080), col), amt, seed=len(name))
        if name == "bg_dark":
            g = grain((1920, 1080), 30, seed=5).point(lambda v: int(max(0, v - 118) * .35))
            im = ImageChops.add(im, Image.merge("RGB", (g, g, g)))
        im.save(os.path.join(TEX, name + ".jpg"), quality=90)
    # black paper with blue halftone dots (the spotlight/receipt backdrop)
    grad = Image.radial_gradient("L").resize((1920, 1080))
    cov = coverage(grad.point(lambda v: int(70 + v * .7)), 11, angle=30)
    im = Image.composite(Image.new("RGB", (1920, 1080), (72, 98, 178)), Image.new("RGB", (1920, 1080), (16, 17, 24)), cov)
    paperize(im, .3, 9).save(os.path.join(TEX, "bg_dots.jpg"), quality=90)
    # grain overlay (transparent png, tiled 1920x1080 + a bit for jitter)
    g = Image.effect_noise((2000, 1160), 60).convert("L")
    gl = Image.new("RGBA", g.size, (0, 0, 0, 0)); gl.putalpha(g.point(lambda v: int(max(0, v - 150) * .55)))
    wl = Image.new("RGBA", g.size, (255, 250, 240, 0)); wl.putalpha(ImageOps.invert(g).point(lambda v: int(max(0, v - 165) * .45)))
    Image.alpha_composite(gl, wl).save(os.path.join(TEX, "grain.png"))
    # torn pieces
    P = [("t_salmon_big", 1500, 900, SALMON, 1, None), ("t_salmon", 700, 520, SALMON, 2, None), ("t_navy", 900, 640, NAVY, 3, None),
         ("t_mustard", 760, 560, MUSTARD, 4, None), ("t_cream", 1100, 760, CREAM, 5, None), ("t_sky", 620, 420, SKY, 6, None),
         ("t_strip_mustard", 1500, 220, MUSTARD, 7, None), ("t_strip_salmon", 1300, 180, SALMON, 8, None),
         ("t_black_dots", 1000, 700, (18, 18, 22), 9, ((70, 96, 176), 10)), ("t_navy_dots", 820, 600, NAVY, 10, ((24, 26, 40), 9)),
         ("t_mustard_dots", 700, 500, MUSTARD, 11, ((196, 120, 40), 9)), ("t_cream_tall", 640, 1000, CREAM, 12, None),
         ("t_salmon_tall", 560, 980, SALMON, 13, None), ("t_navy_strip", 1700, 260, NAVY, 14, None)]
    for name, w, h, col, seed, dots in P:
        torn_piece(os.path.join(TEX, name + ".png"), w, h, col, seed=seed, dots=dots)
    # tape
    tp = Image.new("RGBA", (260, 80), (244, 236, 205, 175))
    tm = torn_mask(260, 80, 6, 0, 21, step=5, sides="lr")
    tp.putalpha(ImageChops.multiply(tp.getchannel("A"), tm)); tp.save(os.path.join(TEX, "tape.png"))
    stamp("DECLARED", os.path.join(TEX, "stamp_declared.png"), sub="DEC 8 1941  ·  4:10 P.M.")
    stamp("SUNK", os.path.join(TEX, "stamp_sunk.png"), size=110, seed=5)
    print("tex ->", TEX)


if __name__ == "__main__":
    build_tex()
