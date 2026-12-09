# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx drawing kit: the per-frame contract (Ctx, Fx) + every helper an effect draws with.

Ported from scripts/fx.py of claude-video-effects (https://github.com/Vibha-Ramprakash/claude-video-effects, commit d675cff,
MIT, Copyright (c) 2026 Vibha Ramprakash - full notice in studio/talkfx/LICENSES-third-party.md). Changes: fonts come from
library/fonts, sizes have a design width c.D (16:9 aware), the theme accent replaces brand colours, emoji are Twemoji PNGs,
images must be the member's own (no fallback frames), effects can refuse (Refuse) instead of inventing content.

Coordinates are output pixels (0..W, 0..H). c.img is HxWx3 float32 0-1 (draw INTO it), c.m the person matte HxW 0-1.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import os
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "library", "fonts")
# kind -> file in library/fonts (same families as the original pack; Inter / Playfair are variable fonts, see WGHT)
FONT = {
    "bold": "ArchivoBlack-Regular.ttf", "serif": "InstrumentSerif-Italic.ttf", "mono": "SpaceMono-700.ttf",
    "hand": "PermanentMarker-400.ttf", "ui": "Inter.ttf", "uim": "Inter.ttf", "uib": "Inter.ttf", "anton": "Anton-Regular.ttf",
    "mont": "Montserrat-Bold.ttf", "monts": "Montserrat-SemiBold.ttf", "montb": "Montserrat-ExtraBold.ttf",
    "didone": "PlayfairDisplay-VF.ttf", "didoneb": "PlayfairDisplay-VF.ttf", "didonei": "PlayfairDisplay-Italic-VF.ttf",
}
# variable axes: Inter = (optical size, weight); Playfair = (weight,). Montserrat is static here (Bold / SemiBold / ExtraBold files).
WGHT = {"ui": (24, 640), "uim": (24, 540), "uib": (32, 860), "didone": (500,), "didoneb": (800,), "didonei": (500,)}
CREAM, INK, PEACH, YELLOW = (244, 233, 216), (22, 22, 24), (255, 183, 165), (255, 214, 10)
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
KIND_ORDER = {"camera": 0, "grade": 1, "graphic": 2}


class Refuse(Exception):
    """an effect refuses to draw (missing member data: no images, no real number, no text) - the beat is skipped with this message"""


# ================================================================ the per-frame contract
class Ctx:
    """one output frame. W, H = output size; D = design width min(W, 0.75 H) (1080 in 9:16, 810 in 1920x1080): SIZES use D,
    POSITIONS use W / H and the face. t = seconds on the video timeline, lt = seconds into the current beat, fps.
    img HxWx3 float32 0-1, m person matte HxW 0-1, fx / fy = face centre px, fw = face width px (all after the zoom schedule and
    after any camera move an earlier effect made this frame). words = the beat's words [{w, s, e}] (video seconds),
    accent = the style's accent colour (r, g, b). others = the OTHER people's faces [(cx, cy, w)] (the face guard keeps layers
    off them too), mo = their matte HxW 0-1 or None, hid = [content put behind, of it on the other people] (render.py's group check)."""
    W = H = D = 0
    t = lt = 0.0
    fps = 30.0
    img = m = None
    fx = fy = fw = 0.0
    words = ()
    accent = (255, 214, 10)
    others = ()
    mo = hid = None


class Fx:
    """one beat of one effect. name, start / end (video seconds), d = length, o = params, look, state = per-beat cache (cached()),
    cards = loaded images (PIL RGB) when the effect needs "images", words = the beat's words, emph = accent words of the video."""
    RESERVED = ("fx", "start", "end", "type", "at", "until", "dur", "a", "b", "t", "e", "k", "full", "caps", "keep", "_tfx", "_emph")

    def __init__(self, d, spec, words=(), emph=()):
        self.spec = spec
        self.name = spec.name if spec else d.get("fx")
        self.start, self.end = float(d["start"]), float(d["end"])
        self.d = max(0.05, self.end - self.start)
        self.o = {k: v for k, v in d.items() if k not in self.RESERVED}
        self.look = self.o.get("look")
        self.state = {}
        self.cards = []
        self.words = [w for w in (words or ()) if w["e"] > self.start - 0.02 and w["s"] < self.end + 0.02]
        self.emph = [str(x).lower() for x in (emph or d.get("_emph") or ())]

    # ---- params
    def num(self, key, default):
        v = self.o.get(key, default)
        try:
            return float(v)
        except (TypeError, ValueError):
            raise Refuse(f"{self.name}: {key}={v!r} is not a number")

    def key_word(self):
        """the beat's accent word (an emph word said in the beat), else its longest content word; None when no words"""
        clean = [(w, "".join(ch for ch in w["w"] if ch.isalnum() or ch in "'-")) for w in self.words]
        for w, cw in clean:
            if cw.lower() in self.emph:
                return cw
        best = [cw for _, cw in clean if len(cw) >= 3 and cw.lower() not in STOP]
        return max(best, key=len) if best else None

    def text(self, default=None, upper=False):
        """o["text"] -> the beat's key spoken word -> default; Refuse when there is nothing to write"""
        s = self.o.get("text")
        if s is None or str(s).strip() == "":
            s = self.key_word() or default
        if s is None:
            raise Refuse(f"{self.name}: needs text (no spoken word in the beat)")
        s = str(s)
        return s.upper() if upper else s

    def times(self, key, n=None, default=None):
        """a time param (list, "a|b|c" or one value) -> seconds INTO the beat. Values are video seconds (the request parser
        resolved spoken words already) or {"in": s} = seconds into the beat. n = expected count (padded evenly)."""
        v = self.o.get(key)
        if v is None or v == "":
            return list(default) if default is not None else None
        vals = v if isinstance(v, (list, tuple)) else str(v).split("|")
        out = []
        for x in vals:
            if isinstance(x, dict) and "in" in x:
                out.append(float(x["in"]))
            else:
                out.append(float(x) - self.start)
        if n is not None and len(out) < n:
            out += [self.d * (i + 1) / (n + 1) for i in range(len(out), n)]
        return out


STOP = set("the and that this with from have just your you are was were what when then than them they there their about into "
           "would could should will been being because which while really very much more most some like want going gonna".split())


# ================================================================ small helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_inout(x):
    x = clamp(x); return 3 * x * x - 2 * x * x * x


def ease_back(x):
    x = clamp(x); s = 1.7; x -= 1; return x * x * ((s + 1) * x + s) + 1


def ramp(c, e, t_in=0.25, t_out=0.2):
    """0 -> 1 over t_in at the start of the beat, 1 -> 0 over t_out at its end"""
    return clamp(c.lt / t_in) * clamp((e.d - c.lt) / t_out) if t_out else clamp(c.lt / t_in)


def pop(c, t0, dur=0.3):
    return ease_back((c.lt - t0) / dur) if c.lt > t0 else 0.0


def fade(c, e, t=0.2):
    return clamp((e.d - c.lt) / t)


def rgb(v, default):
    """'#ff8800' / 'ff8800' / [r, g, b] / None -> (r, g, b)"""
    if v is None or v == "":
        return tuple(default)
    if isinstance(v, (list, tuple)):
        return tuple(int(x) for x in v[:3])
    v = str(v).strip().lstrip("#")
    if len(v) == 3:
        v = "".join(ch * 2 for ch in v)
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def cached(e, key, fn):
    """per-beat cache: build a layer once (text image, card list...) and reuse it every frame"""
    if key not in e.state:
        e.state[key] = fn()
    return e.state[key]


# ================================================================ text
_fc = {}


def font(kind, size):
    k = (kind, int(size))
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, FONT.get(kind, kind)), max(6, int(size)))
        if kind in WGHT:
            try:
                f.set_variation_by_axes(list(WGHT[kind]))
            except Exception:
                pass
        _fc[k] = f
    return _fc[k]


def text_img(s, size, kind="bold", fill=WHITE, stroke=0, stroke_fill=INK, shadow=0, glow=None):
    """one line of text as an RGBA image with padding; shadow = blur px of a soft drop shadow; glow = (rgb, blur px)"""
    f = font(kind, size)
    bb = f.getbbox(s, stroke_width=stroke)
    pad = int(size * 0.2 + shadow * 2.5 + (glow[1] * 2.5 if glow else 0)) + 4
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    pos = (pad - bb[0], pad - bb[1])
    im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pos[0], pos[1] + shadow * 0.5), s, font=f, fill=(0, 0, 0, 160), stroke_width=stroke)
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow)))
    if glow:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).text(pos, s, font=f, fill=tuple(glow[0]) + (255,), stroke_width=int(size * 0.04))
        g = g.filter(ImageFilter.GaussianBlur(glow[1]))
        im = Image.alpha_composite(Image.alpha_composite(im, g), g)
    ImageDraw.Draw(im).text(pos, s, font=f, fill=tuple(fill) + (255,), stroke_width=stroke, stroke_fill=tuple(stroke_fill) + (255,))
    return im


def fit_size(s, max_w, kind="bold", start=400, max_h=None):
    """the biggest font size (start, x0.92 steps) whose line fits max_w wide (and max_h tall: glyph box)"""
    size = int(start)
    while size > 10:
        f = font(kind, size)
        bb = f.getbbox(s)
        if f.getlength(s) <= max_w and (max_h is None or bb[3] - bb[1] <= max_h):
            break
        size = int(size * 0.92)
    return size


def fit_text(s, max_w, kind="bold", start=400, max_h=None, **kw):
    return text_img(s, fit_size(s, max_w, kind, start, max_h), kind, **kw)


def lines_fit(lines, max_w, kind, start):
    size = int(start)
    while size > 10 and max(font(kind, size).getlength(l) for l in lines) > max_w:
        size = int(size * 0.94)
    return size


def tracked(s, size, kind, fill, spacing, colors=None):
    """letter-spaced text; colors = optional per-character fill list"""
    f = font(kind, size)
    w = sum(f.getlength(ch) for ch in s) + spacing * max(0, len(s) - 1)
    bb = f.getbbox("Ag")
    im = Image.new("RGBA", (int(w) + 8, int(bb[3] - bb[1] + size * 0.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for i, ch in enumerate(s):
        d.text((x, -bb[1] + size * 0.2), ch, font=f, fill=tuple(colors[i] if colors else fill) + (255,)); x += f.getlength(ch) + spacing
    return im


def rich(parts, size, kind, base, accent, accent_kind=None, shadow=0):
    """one line where *starred* words take the accent colour (and optionally another font)"""
    segs = []
    for j, p in enumerate(parts.split("*")):
        if p:
            segs.append(text_img(p, size, accent_kind if (j % 2 and accent_kind) else kind, accent if j % 2 else base, shadow=shadow))
    if not segs:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    pad = int(size * 0.2 + shadow * 2.5) + 4
    w = sum(s.width - 2 * pad for s in segs) + 2 * pad; h = max(s.height for s in segs)
    im = Image.new("RGBA", (max(1, w), h), (0, 0, 0, 0)); x = 0
    for s in segs:
        im.alpha_composite(s, (x, (h - s.height) // 2)); x += s.width - 2 * pad
    return im


def gradient_text(s, size, kind, top, bot, glow=None):
    """text filled with a vertical colour gradient (gold, chrome...), optional glow (rgb, blur)"""
    f = font(kind, size); bb = f.getbbox(s); pad = int(size * 0.25 + (glow[1] * 2.5 if glow else 0))
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), s, font=f, fill=255)
    g = np.linspace(0, 1, h)[:, None, None]; col = np.float32(top) * (1 - g) + np.float32(bot) * g
    im = Image.fromarray(np.dstack([np.broadcast_to(col, (h, w, 3)).astype(np.uint8), np.asarray(m)]), "RGBA")
    if glow:
        gl = Image.new("RGBA", (w, h), tuple(glow[0]) + (0,)); gl.putalpha(m.filter(ImageFilter.GaussianBlur(glow[1])))
        im = Image.alpha_composite(Image.alpha_composite(gl, gl), im)
    return im


def num_parts(s):
    """'197K' -> (197.0, 'K', 0 decimals); '59%' -> (59.0, '%', 0); '4.8' -> (4.8, '', 1); '$1,200' -> (1200.0, '', 0) + prefix via str"""
    s = str(s).strip(); i = len(s)
    while i and not s[i - 1].isdigit():
        i -= 1
    j = 0
    while j < i and not (s[j].isdigit() or s[j] in ".-"):
        j += 1
    n = s[j:i].replace(",", "") or "0"
    try:
        v = float(n)
    except ValueError:
        raise Refuse(f"{s!r} is not a number")
    return v, s[i:], (len(n.split(".")[1]) if "." in n else 0)


# ================================================================ shapes + layers (PIL RGBA)
def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new("RGBA", (max(1, int(w)), max(1, int(h))), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], int(r), fill=fill, outline=outline, width=width)
    return im


def shadowed(im, blur=18, dy=10, alpha=120):
    """the layer with a soft drop shadow (adds padding: place() centres it the same)"""
    pad = int(blur * 2 + abs(dy))
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 255)); sh.putalpha(a)
    out.paste(sh, (pad, pad + int(dy)), sh)
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad))
    return out


def heart(size, color=(255, 48, 64)):
    s = max(4, int(size)); im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(s / 2 + s * 0.48 * (16 * math.sin(t) ** 3) / 16,
            s * 0.46 - s * 0.46 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
           for t in np.linspace(0, 2 * math.pi, 60)]
    d.polygon(pts, fill=tuple(color) + (255,)); return im


def star(size, color=(255, 244, 222)):
    """a 4-point sparkle with a soft glow"""
    s = max(8, int(size)); h = s / 2; t = s * 0.075
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(h, s * 0.02), (h + t, h - t), (s * 0.98, h), (h + t, h + t), (h, s * 0.98), (h - t, h + t), (s * 0.02, h),
                                (h - t, h - t)], fill=tuple(color) + (255,))
    g = im.filter(ImageFilter.GaussianBlur(s * 0.07)); out = Image.alpha_composite(g, g); out.alpha_composite(im)
    r = s * 0.07; ImageDraw.Draw(out).ellipse([h - r, h - r, h + r, h + r], fill=(255, 255, 255, 255))
    return out


def cursor(size):
    s = float(size); im = Image.new("RGBA", (int(s * 0.95), int(s * 1.45)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(3, 3), (3, s * 1.12), (s * 0.3, s * 0.87), (s * 0.5, s * 1.33), (s * 0.66, s * 1.26), (s * 0.46, s * 0.8), (s * 0.82, s * 0.8)]
    d.polygon(pts, fill=(255, 255, 255, 255)); d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=max(2, int(s / 14)), joint="curve")
    return shadowed(im, 6, 3, 110)


def tick(d, x, y, s, color=(255, 255, 255, 255), w=None):
    d.line([(x, y + s * 0.5), (x + s * 0.36, y + s * 0.85), (x + s, y + s * 0.1)], fill=color, width=w or max(3, int(s / 5)), joint="curve")


def hand_path(d, pts, color, width, frac):
    """draw the first frac (0-1) of a polyline (a marker stroke drawing itself); returns the pen tip"""
    n = max(2, int(len(pts) * clamp(frac)))
    if frac > 0:
        d.line(pts[:n], fill=color, width=width, joint="curve")
    return pts[n - 1]


def arrow_pts(x0, y0, x1, y1, bend=0.25, n=40):
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1) for t in np.linspace(0, 1, n)]


def arrow_head(d, pts, color, width, size):
    (xa, ya), (xb, yb) = pts[-4], pts[-1]; a = math.atan2(yb - ya, xb - xa)
    for s in (2.6, -2.6):
        d.line([(xb, yb), (xb + size * math.cos(a + s), yb + size * math.sin(a + s))], fill=color, width=width)


def glow_panel(w, h, r, top, bot, line, glow, gblur):
    """a rounded panel with a vertical gradient fill, a thin border and an outer glow -> (image, pad)"""
    w, h = int(w), int(h); pad = int(gblur * 2.2)
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    g = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(g).rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=glow)
    out.alpha_composite(g.filter(ImageFilter.GaussianBlur(gblur)))
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    fill = (np.float32(top) * (1 - t) + np.float32(bot) * t) * np.ones((1, w, 1), np.float32)
    body = Image.fromarray(np.concatenate([fill, np.full((h, w, 1), 255, np.float32)], 2).astype(np.uint8), "RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); body.putalpha(m)
    ImageDraw.Draw(body).rounded_rectangle([1, 1, w - 2, h - 2], r, outline=line, width=max(2, int(w / 400)))
    out.alpha_composite(body, (pad, pad))
    return out, pad


# ================================================================ the member's images (cards)
def card(im, w, radius=0.07):
    """a reel-shaped (9:16) rounded card of an image with a soft shadow"""
    w = max(8, int(w)); h = int(w * 16 / 9)
    src = im.convert("RGB"); sw, sh = src.size
    s = max(w / sw, h / sh)
    src = src.resize((max(w, int(sw * s)), max(h, int(sh * s))), Image.LANCZOS)
    l, t = (src.width - w) // 2, (src.height - h) // 2
    src = src.crop((l, t, l + w, t + h)).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(w * radius), fill=255)
    src.putalpha(m)
    ImageDraw.Draw(src).rounded_rectangle([0, 0, w - 1, h - 1], int(w * radius), outline=(0, 0, 0, 70), width=2)
    return shadowed(src, blur=max(6, w // 16), dy=w // 22, alpha=150)


def vary(im, i):
    """a different grade per card (pop / bw / warm / cool / moody) - only ever on the member's REAL images"""
    kind = ("pop", "bw", "warm", "cool", "moody")[i % 5]
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    return Image.fromarray((grade(a, kind) * 255).astype(np.uint8))


def thumb_grid(cards, cols, rows, cell, gap, i0=0, look=False):
    if not cards:
        raise Refuse("no images for the grid")
    ch = int(cell * 1.25)
    im = Image.new("RGBA", (cols * cell + (cols - 1) * gap, rows * ch + (rows - 1) * gap), (0, 0, 0, 0))
    for k in range(cols * rows):
        src = cards[(i0 + k) % len(cards)]; src = vary(src, i0 + k) if look else src.convert("RGB")
        im.alpha_composite(np_thumb_pil(src, cell, ch), ((k % cols) * (cell + gap), (k // cols) * (ch + gap)))
    return im


def np_thumb_pil(im, w, h):
    """an image cropped to w x h (focus a little above the centre) with rounded corners"""
    w, h = max(2, int(w)), max(2, int(h))
    src = im.convert("RGB"); s = max(w / src.width, h / src.height)
    t = src.resize((max(w, int(src.width * s) + 1), max(h, int(src.height * s) + 1)), Image.LANCZOS)
    l, tp = (t.width - w) // 2, int((t.height - h) * 0.3); t = t.crop((l, tp, l + w, tp + h)).convert("RGBA")
    m = Image.new("L", t.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], max(3, w // 10), fill=255); t.putalpha(m)
    return t


IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
VID_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")


def image_files(spec, root):
    """the member's images: a project-relative (or absolute) folder, a file, or a list of them -> sorted file paths.
    Refuses anything inside a ref/ folder (a competitor's reference is never shown)."""
    if not spec:
        return []
    items = spec if isinstance(spec, (list, tuple)) else [spec]
    out = []
    for it in items:
        p = str(it)
        p = p if os.path.isabs(p) else os.path.join(root or ROOT, p)
        parts = {x.lower() for x in os.path.normpath(p).replace("\\", "/").split("/")}
        if "ref" in parts:
            raise Refuse(f"images from ref/ are a reference, never shown: {it}")
        if os.path.isdir(p):
            out += [os.path.join(p, n) for n in sorted(os.listdir(p)) if n.lower().endswith(IMG_EXT + VID_EXT)]
        elif os.path.isfile(p) and p.lower().endswith(IMG_EXT + VID_EXT):
            out.append(p)
    return out


_img_cache = {}
CARD_MAX = 1920                                       # the member's images are kept at <= 1920 px on the long side


def _load_one(p):
    """one card image (a video gives its frame at 1 s), cached per file + size + date: every render pass of a process gets the SAME
    cards (a decoder that runs short of memory once can never swap a card between two passes); a failed video read is tried twice"""
    try:
        st = os.stat(p); k = (p, st.st_size, int(st.st_mtime))
    except OSError:
        return None
    if k in _img_cache:
        return _img_cache[k]
    im = None
    if p.lower().endswith(IMG_EXT):
        try:
            im = Image.open(p)
            im.draft("RGB", (CARD_MAX, CARD_MAX))          # a JPEG decodes straight at a smaller scale (no 24 MP frame in memory)
            im = im.convert("RGB")
        except OSError:
            im = None
    else:
        for _ in range(2):
            cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, 1000); ok, fr = cap.read(); cap.release()
            if ok and fr is not None:
                im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)); break
    if im is not None:
        if max(im.size) > CARD_MAX:                  # a 6000 x 4000 photo is 72 MB in memory: cards never show more than ~1920 px
            im.thumbnail((CARD_MAX, CARD_MAX), Image.LANCZOS)
        if len(_img_cache) >= 32:                    # keep memory bounded (a full-HD frame is ~6 MB)
            _img_cache.pop(next(iter(_img_cache)))
        _img_cache[k] = im
    return im


def load_images(spec, root, limit=24):
    """PIL RGB images for an effect's cards (a video gives its frame at 1 s); Refuse when there are none - never fake reels"""
    out = [im for im in (_load_one(p) for p in image_files(spec, root)[:limit]) if im is not None]
    if not out:
        raise Refuse(f"no images found in {spec!r} (the member's own reels / screenshots or the project's broll/ files)")
    return out


_emoji = {}


def emoji(ch, size, fetch=True):
    """a colour emoji as an RGBA image: Twemoji 72 px PNG (CC BY 4.0, cached in library/emoji like studio/shortstyles); None if missing"""
    code = "-".join(f"{ord(x):x}" for x in ch if ord(x) != 0xFE0F)
    k = (code, int(size))
    if k in _emoji:
        return _emoji[k]
    cache = os.path.join(ROOT, "library", "emoji"); f = os.path.join(cache, code + ".png")
    if not os.path.exists(f) and fetch:
        try:
            try:
                import truststore; truststore.inject_into_ssl()
            except ImportError:
                pass
            import requests
            r = requests.get(f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/72x72/{code}.png", timeout=20)
            if r.status_code == 200 and r.content[:8] == b"\x89PNG\r\n\x1a\n":
                os.makedirs(cache, exist_ok=True); open(f, "wb").write(r.content)
        except Exception:
            pass
    im = None
    if os.path.exists(f):
        try:
            src = Image.open(f).convert("RGBA")
            im = src.resize((max(1, int(size)), max(1, int(size * src.height / src.width))), Image.LANCZOS)
        except OSError:
            im = None
    _emoji[k] = im
    return im


# ================================================================ compositing onto the frame
def to_np(im):
    return np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0


def face_mask(c, x0, y0, x1, y1, who="all"):
    """1 inside the face ellipse (fw * 0.95 wide, fw * 1.35 tall), soft edge; region [y0:y1, x0:x1] - the speaker's face and every
    other person's face in frame (c.others); who="others" = only theirs"""
    yy, xx = np.ogrid[y0:y1, x0:x1]
    out = None
    for fx, fy, fw in (() if who == "others" else ((c.fx, c.fy, c.fw),)) + tuple(c.others or ()):
        if fx + fw * 1.1 < x0 or fx - fw * 1.1 > x1 or fy + fw * 1.5 < y0 or fy - fw * 1.5 > y1:
            continue
        e = ((xx - fx) / (fw * 0.95)) ** 2 + ((yy - fy) / (fw * 1.35)) ** 2
        f = np.clip((1.2 - e) / 0.3, 0, 1)
        out = f if out is None else np.maximum(out, f)
    if out is None:
        return np.zeros((max(0, y1 - y0), max(0, x1 - x0)), np.float32)
    return np.broadcast_to(out, (y1 - y0, x1 - x0)).astype(np.float32)


def behind_note(c, a, x0, y0):
    """content placed BEHIND the speaker (alpha a, HxW or HxWx1, top-left x0, y0): counts how much of it the OTHER people in frame
    hide (c.mo) into c.hid - render.py warns / skips an effect whose content mostly sits behind a bystander"""
    if c.hid is None:
        return
    a2 = a[..., 0] if a.ndim == 3 else a
    tot = float(a2.sum())
    if tot <= 0:
        return
    c.hid[0] += tot
    if c.mo is not None:
        h, w = a2.shape
        c.hid[1] += float((a2 * c.mo[y0:y0 + h, x0:x0 + w]).sum())


def comp(c, layer, x, y, alpha=1.0, behind=False, guard=False):
    """alpha-composite an RGBA layer (PIL or float array) with its top-left at (x, y).
    behind=True: hidden wherever the person is (the layer sits BEHIND the speaker).
    guard=True: hidden only where it would cover the face (the FACE GUARD - every front layer near the face uses it)."""
    L = to_np(layer) if isinstance(layer, Image.Image) else layer
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]
    a = L[..., 3:4] * alpha
    m = c.m[y0:y1, x0:x1, None]
    if behind:
        behind_note(c, a, x0, y0)
        a = a * (1 - m)
    elif guard:
        if c.hid is not None and c.others:              # a front layer the guard keeps off ANOTHER person's face: count what it loses
            tot = float(a.sum())
            if tot > 0:
                c.hid[0] += tot; c.hid[1] += float((a * (face_mask(c, x0, y0, x1, y1, "others")[..., None] * m)).sum())
        a = a * (1 - face_mask(c, x0, y0, x1, y1)[..., None] * m)
    dst = c.img[y0:y1, x0:x1]
    dst[:] = dst * (1 - a) + L[..., :3] * a


def place(c, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0, behind=False, guard=False):
    """draw a PIL image CENTRED on (cx, cy), scaled and rotated (degrees, counter-clockwise)"""
    if scale <= 0.01 or alpha <= 0:
        return
    if abs(scale - 1) > 0.005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(rot) > 0.05:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    comp(c, im, cx - im.width / 2, cy - im.height / 2, alpha, behind, guard)


def layer(c):
    """a transparent full-frame PIL layer + its ImageDraw (marker doodles, arrows); composite it with comp(c, lay, 0, 0)"""
    lay = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


# ================================================================ camera (moves the frame AND the matte AND the face together)
def camera(c, zoom, cx, cy):
    """zoom the whole frame (and the person matte) towards (cx, cy); capped at 2x so it stays sharp"""
    zoom = min(zoom, 2.0)
    if zoom <= 1.002:
        return
    cw, ch = c.W / zoom, c.H / zoom
    x0 = clamp(cx - cw / 2, 0, c.W - cw); y0 = clamp(cy - ch / 2, 0, c.H - ch)
    M = np.float32([[zoom, 0, -x0 * zoom], [0, zoom, -y0 * zoom]])
    c.img = cv2.warpAffine(c.img, M, (c.W, c.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    c.m = cv2.warpAffine(c.m, M, (c.W, c.H), flags=cv2.INTER_LINEAR)
    c.fx, c.fy, c.fw = (c.fx - x0) * zoom, (c.fy - y0) * zoom, c.fw * zoom
    moved(c, M)


def face_cam(c, zoom, head_at=0.40):
    """zoom on the face, keeping it at head_at of the frame height"""
    z = min(zoom, 2.0)
    camera(c, z, c.fx, c.fy + (c.H / z) * (0.5 - head_at))


def shift(c, dy):
    """slide the whole picture (and the speaker) down by dy px"""
    if abs(dy) < 0.5:
        return
    M = np.float32([[1, 0, 0], [0, 1, dy]])
    c.img = cv2.warpAffine(c.img, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    c.m = cv2.warpAffine(c.m, M, (c.W, c.H), flags=cv2.INTER_LINEAR); c.fy += dy
    moved(c, M)


def moved(c, M):
    """an effect moved the picture by the 2x3 affine M (zoom + shift, no rotation): the other people's faces + matte follow"""
    if c.others:
        s, tx, ty = float(M[0][0]), float(M[0][2]), float(M[1][2])
        c.others = [(x * s + tx, y * s + ty, w * s) for x, y, w in c.others]
    if c.mo is not None:
        c.mo = cv2.warpAffine(c.mo, np.float32(M), (c.W, c.H), flags=cv2.INTER_LINEAR)


# ================================================================ light + colour
def grade(img, kind="moody"):
    lum = (img @ np.float32([0.299, 0.587, 0.114]))[..., None]
    if kind == "bw":
        g = np.clip((lum - 0.5) * 1.25 + 0.5, 0, 1); return np.repeat(g, 3, axis=2)
    if kind == "warm":
        return np.clip(img * np.float32([1.08, 1.0, 0.86]) + 0.02, 0, 1)
    if kind == "cool":
        return np.clip(img * np.float32([0.9, 1.0, 1.1]), 0, 1)
    if kind == "pop":
        o = lum + (img - lum) * 1.35; return np.clip((o - 0.5) * 1.12 + 0.5, 0, 1)
    o = lum + (img - lum) * 0.6                       # moody: darker, softer colour, teal shadows, warm highlights
    o = np.power(np.clip(o, 0, 1), 1.3) * 0.88
    o = o + (1 - lum) * np.float32([-0.03, 0.035, 0.065]) + lum * np.float32([0.05, 0.015, -0.04])
    return np.clip((o - 0.42) * 1.12 + 0.42, 0, 1)


_vig = {}


def vignette(c, strength=0.35):
    k = (c.W, c.H)
    if k not in _vig:
        yy, xx = np.ogrid[0:c.H, 0:c.W]
        d = ((xx - c.W / 2) / (c.W * 0.75)) ** 2 + ((yy - c.H / 2) / (c.H * 0.7)) ** 2
        _vig[k] = np.clip(d, 0, 1).astype(np.float32)
    c.img *= (1 - strength * _vig[k])[..., None]


LIGHT_CHOKE, LIGHT_POW = 1.0, 2.0                 # light_matte: erode px at the 1080 design width, then m ** LIGHT_POW


def light_matte(c):
    """the person matte for LIGHT passes (the room dims / the lights die while the speaker stays lit): f = room * (1 - ml) + ml.
    An edge pixel of the soft matte is part wall, part hair; lit by m = 0.5 it keeps half the wall's brightness and reads as a
    pale rim brighter than both the dimmed wall and the hair (a cut-out sticker on a light wall). Choked here - eroded ~1 px (at
    1080), then squared - so the edge gets about the room's dimming. Layers placed BEHIND the speaker keep the soft c.m."""
    ml = np.ascontiguousarray(c.m, dtype=np.float32)
    if LIGHT_CHOKE > 0:
        r = max(1, int(round(c.D / 1080 * LIGHT_CHOKE)))
        ml = cv2.erode(ml, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    return ml * ml if LIGHT_POW == 2.0 else np.power(ml, LIGHT_POW)


_grid = {}


def grid(c):
    """(xx, yy) pixel coordinate arrays of the frame (cached) for per-pixel light maps"""
    if (c.W, c.H) not in _grid:
        yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32); _grid[(c.W, c.H)] = (xx, yy)
    return _grid[(c.W, c.H)]


def glass(c, w, h, r, cx, cy, amt=0.22, tint=(255, 255, 255), blur=None, alpha=240, dark=0.0):
    """a frosted glass panel: a blurred, tinted copy of what sits behind it (the live frame)"""
    w, h = int(w), int(h); blur = blur or max(8, int(c.D // 27)); pad = int(blur * 2)
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xs = np.clip(np.arange(x0 - pad, x0 + w + pad), 0, c.W - 1); ys = np.clip(np.arange(y0 - pad, y0 + h + pad), 0, c.H - 1)
    reg = cv2.GaussianBlur(np.ascontiguousarray(c.img[np.ix_(ys, xs)]), (0, 0), blur)[pad:pad + h, pad:pad + w]
    reg = reg * (1 - dark) * (1 - amt) + np.float32(tint) / 255 * amt
    im = Image.fromarray((np.clip(reg, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(r), fill=alpha); im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle([1, 1, w - 2, h - 2], int(r), outline=(255, 255, 255, 120), width=max(2, int(c.D // 540)))
    return im


def face_chip(c, e, size):
    """a round avatar cut from the speaker's own face (grabbed once, at the first frame of the beat)"""
    def grab():
        r = c.fw * 0.9; x0, y0 = int(max(0, c.fx - r)), int(max(0, c.fy - r * 1.05))
        crop = c.img[y0:int(y0 + 2 * r), x0:int(x0 + 2 * r)]
        return Image.fromarray((np.clip(crop, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    src = cached(e, "_face_chip", grab).resize((max(1, int(size)), max(1, int(size))), Image.LANCZOS)
    m = Image.new("L", src.size, 0); ImageDraw.Draw(m).ellipse([0, 0, src.width - 1, src.height - 1], fill=255); src.putalpha(m)
    return src


def frame_thumb(c, w, h):
    """the current frame as a small PIL thumbnail (cropped to w:h around the face)"""
    ar = w / h; ch = c.H * 0.62; cw = ch * ar
    x0 = int(clamp(c.fx - cw / 2, 0, max(0, c.W - cw))); y0 = int(clamp(c.fy - ch * 0.4, 0, max(0, c.H - ch)))
    crop = c.img[y0:int(y0 + ch), x0:int(x0 + cw)]
    return Image.fromarray((np.clip(crop, 0, 1) * 255).astype(np.uint8)).resize((int(w), int(h)), Image.LANCZOS)


def rand(e, seed=7):
    """a per-beat deterministic random generator (the same render every time)"""
    return cached(e, "_rnd", lambda: random.Random(seed))
