# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Thumbnail Studio's ONE renderer (2026-12-08): project.json -> a 1280x720 picture, with Pillow. The page's Export and the
CLI's `render` are the same function (render / export). app/static/thumbapp.js draws the same layers on a canvas for the live
preview and follows the same rules - the drawing order (the layers' order, bottom first), the text layout and the shapes' geometry
are written down here ONCE and mirrored there:

  layer   {id, type image|text|shape, name, x, y (the CENTRE, canvas px), w, h, rot (degrees, clockwise), opacity 0-1, hidden, locked}
  image   {file (a name in assets/), flip, bright (0.2-2), blur (0-40 px)}   w x h = the size it is drawn at
  text    {text, font (a file of library/fonts), size (px), color, stroke (px), strokeColor, shadow, caps, box (a colour or ""),
           boxPad}   lines are `size * 1.15` apart, the baseline of line i is top + i * lh + size * 0.88, every line centred;
           w / h are measured by the renderer (the page measures the same way)
  shape   {kind circle|rect|arrow|line, color, thick (px), fill (a colour or ""; rect and circle)}   drawn in its w x h box:
           circle = an ellipse outline inside the box, rect = a rectangle outline inside the box, line = a line along the middle
           from the left edge to the right edge (round caps inside the box), arrow = the same with a head at the right edge
           (head width = h, head length = min(0.9 * h, 0.6 * w))
  canvas  {w, h, bg}
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, io, math, os, re, warnings

W, H = 1280, 720
MAX_PIXELS = 40_000_000                   # a picture bigger than this is refused (decompression bombs)
MAX_SIDE = 8000                            # no sprite is bigger than this on a side
MAX_LINE = 60                              # characters per text line


class ExportTooBig(Exception):
    """the picture stays over 2 MB even shrunk"""
MAX_BYTES = 2 * 1024 * 1024
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "library", "fonts")
DEFAULT_FONT = "Anton-Regular.ttf"
LH = 1.15                                   # line height / size
BASE = 0.88                                 # baseline of a line = its top + size * BASE
SS = 3                                      # shapes are drawn 3x and shrunk (smooth edges)
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\Z")
_FONT_OK = re.compile(r"[A-Za-z0-9_.-]{1,80}\.(?:ttf|otf)\Z")


def font_names():
    try:
        return sorted(f for f in os.listdir(FONTS) if _FONT_OK.fullmatch(f))
    except OSError:
        return []


def font_path(name):
    """a font file of library/fonts (a safe name only), else the house default, else None"""
    for n in (name, DEFAULT_FONT):
        if isinstance(n, str) and _FONT_OK.fullmatch(n) and os.path.isfile(os.path.join(FONTS, n)):
            return os.path.join(FONTS, n)
    names = font_names()
    return os.path.join(FONTS, names[0]) if names else None


def rgb(c, default=(255, 255, 255)):
    if not isinstance(c, str) or not _HEX.fullmatch(c):
        return default
    c = c[1:]
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def num(v, default=0.0, lo=-1e6, hi=1e6):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return default if v != v else max(lo, min(hi, v))


def _font(layer):
    from PIL import ImageFont
    size = max(4, int(round(num(layer.get("size"), 80, 4, 600))))
    p = font_path(layer.get("font"))
    try:
        f = ImageFont.truetype(p, size) if p else None
    except OSError:
        f = None
    if f is None:
        return ImageFont.load_default(), size
    try:   # a variable font: the instance the page's canvas draws (weight normal -> wght 400, auto optical size -> opsz = px size, stretch normal -> wdth 100)
        vals = []
        for a in f.get_variation_axes():
            n = a.get("name")
            n = (n.decode("latin-1") if isinstance(n, bytes) else str(n or "")).lower()
            v = 400 if "weight" in n else size if "optical" in n else 100 if "width" in n else a["default"]
            vals.append(max(a["minimum"], min(a["maximum"], v)))
        f.set_variation_by_axes(vals)
    except Exception:                                           # noqa: BLE001 - a static font (OSError: invalid argument): its own outlines
        pass
    return f, size


class Glyphs(Exception):
    """text the layer's font cannot draw (it would export as boxes): .chars = the missing characters, deduplicated, at most 20"""
    def __init__(self, chars):
        super().__init__(chars)
        self.chars = chars


_GLYPH = {}                                                     # (font file, char) -> True when the font draws it
_NOTDEF = {}


def _ink(f, ch):
    m = f.getmask(ch)
    return m.size, bytes(m)


def has_glyph(path, ch):
    """True when the font file draws `ch` (its mask differs from the font's own .notdef box); whitespace / control / format characters never count as missing"""
    import unicodedata
    if ch.isspace() or unicodedata.category(ch) in ("Cc", "Cf", "Zs", "Zl", "Zp"):
        return True
    k = (path, ch)
    if k not in _GLYPH:
        from PIL import ImageFont
        try:
            f = ImageFont.truetype(path, 48)                    # (the default instance: .notdef does not depend on the weight)
            if path not in _NOTDEF:
                _NOTDEF[path] = _ink(f, "\U0010fffd")
            _GLYPH[k] = _ink(f, ch) != _NOTDEF[path]
        except Exception:                                       # noqa: BLE001 - a font Pillow cannot open: nothing to judge
            _GLYPH[k] = True
    return _GLYPH[k]


def missing_chars(project):
    """the characters of the visible text layers that their fonts cannot draw -> a string (deduplicated, at most 20)"""
    seen = []
    for L in project.get("layers") or []:
        if not isinstance(L, dict) or L.get("hidden") or L.get("type") != "text":
            continue
        p = font_path(L.get("font"))
        if not p:
            continue
        for ln in text_lines(L):
            for ch in ln:
                if ch not in seen and not has_glyph(p, ch):
                    seen.append(ch)
    return "".join(seen[:20])


def text_lines(layer):
    s = str(layer.get("text") or "")
    if layer.get("caps"):
        s = s.upper()
    return [ln[:MAX_LINE] for ln in s.split("\n")[:12]] or [""]


def measure_text(layer):
    """-> (w, h) of a text layer's own box: the widest line (+ the box padding), n lines x the line height (+ the padding)"""
    f, size = _font(layer)
    lines = text_lines(layer)
    w = max((f.getlength(ln) for ln in lines), default=0.0)
    h = len(lines) * size * LH
    if layer.get("box"):
        pad = num(layer.get("boxPad"), 0.25, 0, 2) * size
        w, h = w + 2 * pad, h + pad * 0.6
    return max(1.0, w), max(1.0, h)


def _alpha(img, a):
    if a >= 0.999:
        return img
    r, g, b, al = img.split()
    return __import__("PIL.Image", fromlist=["Image"]).merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))


def _text_sprite(layer):
    from PIL import Image, ImageDraw, ImageFilter
    f, size = _font(layer)
    lines = text_lines(layer)
    tw, th = measure_text(layer)
    sw = int(round(num(layer.get("stroke"), 0, 0, 80)))
    shadow = bool(layer.get("shadow"))
    sh_d = max(2.0, size * 0.05)
    sh_blur = size * 0.04
    m = int(sw * 2 + (sh_d + sh_blur * 3 if shadow else 0) + 6)
    W2, H2 = int(math.ceil(tw)) + 2 * m, int(math.ceil(th)) + 2 * m
    if max(W2, H2) > MAX_SIDE:
        return None, (0, 0)
    fill = rgb(layer.get("color"), (255, 255, 255))
    scol = rgb(layer.get("strokeColor"), (0, 0, 0))
    out = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    if layer.get("box"):
        ImageDraw.Draw(out).rounded_rectangle([m, m, m + tw, m + th], radius=int(size * 0.12), fill=rgb(layer["box"]) + (255,))
    block = len(lines) * size * LH
    top = m + (th - block) / 2
    cx = m + tw / 2

    def draw_on(img):
        d = ImageDraw.Draw(img)
        for i, ln in enumerate(lines):
            y = top + i * size * LH + size * BASE
            d.text((cx, y), ln, font=f, fill=fill + (255,), anchor="ms", stroke_width=sw, stroke_fill=scol + (255,))
    text = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    draw_on(text)
    if shadow:
        mask = text.split()[3]
        sh = Image.new("L", (W2, H2), 0)
        sh.paste(mask, (int(round(sh_d)), int(round(sh_d))))
        sh = sh.filter(ImageFilter.GaussianBlur(sh_blur)).point(lambda v: int(v * 0.65))
        black = Image.new("RGBA", (W2, H2), (0, 0, 0, 255))
        black.putalpha(sh)
        out = Image.alpha_composite(out, black)
    return Image.alpha_composite(out, text), (m, m)


def _shape_sprite(layer):
    from PIL import Image, ImageDraw
    w, h = max(2, int(round(num(layer.get("w"), 100, 2, 4000)))), max(2, int(round(num(layer.get("h"), 100, 2, 4000))))
    t = max(1.0, min(num(layer.get("thick"), 8, 1, 200), float(min(w, h))))   # (a line thicker than its box would be clipped)
    col = rgb(layer.get("color"), (255, 0, 0)) + (255,)
    fill = layer.get("fill")
    fillc = rgb(fill) + (255,) if fill else None
    k = SS if max(w, h) <= 2000 else 1
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    kind = layer.get("kind")
    if kind == "circle":
        d.ellipse([0, 0, w * k - 1, h * k - 1], fill=fillc, outline=col, width=int(round(t * k)))
    elif kind == "rect":
        d.rectangle([0, 0, w * k - 1, h * k - 1], fill=fillc, outline=col, width=int(round(t * k)))
    elif kind in ("line", "arrow"):
        cy, r = h * k / 2, t * k / 2
        x0 = r
        if kind == "arrow":
            hl = min(0.9 * h, 0.6 * w) * k
            x1 = max(x0, w * k - hl + 1)
            d.polygon([(w * k, cy), (w * k - hl, 0), (w * k - hl, h * k)], fill=col)
        else:
            x1 = max(x0, w * k - r)
        d.line([(x0, cy), (x1, cy)], fill=col, width=int(round(t * k)))
        for x in (x0, x1) if kind == "line" else (x0,):
            d.ellipse([x - r, cy - r, x + r, cy + r], fill=col)
    return im.resize((w, h), Image.LANCZOS), (0, 0)


@contextlib.contextmanager
def bomb_guard():
    """inside it a picture over MAX_PIXELS raises (Pillow's decompression-bomb warning becomes an error) - never loaded"""
    from PIL import Image
    old = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            yield
    finally:
        Image.MAX_IMAGE_PIXELS = old


def open_safe(src):
    """a path or bytes -> a loaded PIL image, None when it is over MAX_PIXELS, a decompression bomb or broken (checked before loading)"""
    from PIL import Image
    try:
        with bomb_guard():
            im = Image.open(io.BytesIO(src) if isinstance(src, (bytes, bytearray)) else src)
            if im.width * im.height > MAX_PIXELS:
                return None
            im.load()
            return im
    except Exception:                                           # noqa: BLE001
        return None


def _image_sprite(layer, assets):
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    name = layer.get("file")
    p = os.path.join(assets, name) if isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name) else None
    if not p or not os.path.isfile(p):
        return None, (0, 0)
    w, h = max(1, int(round(num(layer.get("w"), 100, 1, 8000)))), max(1, int(round(num(layer.get("h"), 100, 1, 8000))))
    im = open_safe(p)
    if im is None:
        return None, (0, 0)
    im = im.convert("RGBA").resize((w, h), Image.LANCZOS)
    if layer.get("flip"):
        im = ImageOps.mirror(im)
    b = num(layer.get("bright"), 1, 0.2, 2)
    if abs(b - 1) > 0.01:
        a = im.split()[3]
        im = ImageEnhance.Brightness(im.convert("RGB")).enhance(b).convert("RGBA")
        im.putalpha(a)
    bl = num(layer.get("blur"), 0, 0, 40)
    if bl > 0.3:
        im = im.filter(ImageFilter.GaussianBlur(bl))
    return im, (0, 0)


def render(project, assets, size=None):
    """project (a dict) + the folder of its pictures -> a PIL RGB image of canvas size (1280x720)"""
    from PIL import Image
    cw, ch = int(num(project.get("w"), W, 16, 4000)), int(num(project.get("h"), H, 16, 4000))
    canvas = Image.new("RGB", (cw, ch), rgb(project.get("bg"), (16, 16, 16)))
    for L in project.get("layers") or []:
        if not isinstance(L, dict) or L.get("hidden"):
            continue
        t = L.get("type")
        if t == "text":
            sp, _ = _text_sprite(L)
        elif t == "shape":
            sp, _ = _shape_sprite(L)
        elif t == "image":
            sp, _ = _image_sprite(L, assets)
        else:
            continue
        if sp is None:
            continue
        if sp.width > 2 * MAX_SIDE or sp.height > 2 * MAX_SIDE:
            continue
        sp = _alpha(sp, num(L.get("opacity"), 1, 0, 1))
        rot = num(L.get("rot"), 0, -3600, 3600)
        if abs(rot % 360) > 0.01:
            sp = sp.rotate(-rot, resample=Image.BICUBIC, expand=True)
        # (a text sprite carries a margin on every side, so its centre is the layer's centre too)
        x = int(round(num(L.get("x"), cw / 2) - sp.width / 2))
        y = int(round(num(L.get("y"), ch / 2) - sp.height / 2))
        canvas.paste(sp.convert("RGB"), (x, y), sp.split()[3])
    if size and tuple(size) != (cw, ch):
        canvas = canvas.resize(tuple(size), Image.LANCZOS)
    return canvas


def jpg_bytes(im, limit=MAX_BYTES):
    """the best JPG quality that stays under YouTube's 2 MB -> (bytes, quality, picture). Still over at quality 30: shrunk to 1024 wide
    and tried again; still over: ExportTooBig"""
    def go(pic):
        q = 95
        while True:
            buf = io.BytesIO()
            pic.save(buf, "JPEG", quality=q, optimize=True)
            data = buf.getvalue()
            if len(data) <= limit or q <= 30:
                return data, q
            q -= 5
    data, q = go(im)
    if len(data) > limit:
        from PIL import Image
        im = im.resize((1024, round(im.height * 1024 / im.width)), Image.LANCZOS)
        data, q = go(im)
        if len(data) > limit:
            raise ExportTooBig()
    return data, q, im


def export(project, assets, out):
    """render + save: a JPG under 2 MB at `out` (atomic) -> {path, bytes, w, h, q}. Always a JPG: the studio's readers (My videos,
    Post on YouTube) take the newest .jpg of out/thumbnail/ - a PNG would never be found"""
    bad = missing_chars(project)
    if bad:
        raise Glyphs(bad)
    im = render(project, assets)
    data, q, im = jpg_bytes(im)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = f"{out}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, out)
    return {"path": out, "bytes": len(data), "w": im.width, "h": im.height, "q": q}
