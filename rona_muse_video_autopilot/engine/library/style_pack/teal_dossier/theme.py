"""Teal Dossier - a Video Reaper style (user_styles/teal_dossier/theme.py; owner build for the built-in catalog, 2026-11-12).
Rebuilt by Claude with the Video Reaper PRECISION PROTOCOL from the produced opening reports of three episodes of a news magazine
(AI risk, US midterms, a great-powers summit). Every number below comes from research/BREAKDOWN.md (px of the 1080p frame, frames of
the reference's 25 fps grid: FR = 1/25 s).

The look: a dark, contrasty news-investigation report. Footage cut every ~2.3 s under a strong elliptical vignette, crushed blacks,
navy-teal shadows / cream highlights and light grain; a copper date stamp and a white / red name lower third on every dated sound
bite; quoted speakers subtitled in centred white Montserrat; the DOSSIER STAGE - documents, prints, portrait cards and cut-outs on
textured teal paper, felt or sage canvas, filmed by a slow virtual camera; social posts re-typed over a darkened duotone portrait;
2-3 clips sharing a dark board; a 1-s dip to black at every segment change.

Every template: def teal_dossier_<what>(ctx, t0, dur, **params) -> HTML in ctx (ctx.clip) + GSAP lines in ctx.js.
Plans use it as shot["template"] = {"type": "teal_dossier_<what>", ...}; params named bg / img / img_a / img_b / imgs default to /
resolve like any template's (hf_build: the shot's own footage, "media:<shot id>" = another shot's file).
Layering (data-track-index): template footage 8, stages 10-12, dip 28, date / lower third / subtitles 32-34. Plain footage shots get
the grade from THEME css (.clip.media + the page's .vig layer). Text in the templates is always a parameter: never a real person,
outlet, logo, handle or the reference's words as a default.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, hashlib, io, json, math, os, random, re, struct, subprocess, zlib
from urllib.parse import quote as _q

ID = "teal_dossier"
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = next((p for p in (os.path.join(HERE, "..", "..", "library", "fonts"), os.path.join(HERE, "..", "..", "..", "library", "fonts"))
              if os.path.isdir(p)), "")      # user_styles/<id>/ or library/style_pack/<id>/
W, H = 1920, 1080
FR = 1 / 25.0                                  # one frame of the reference

COPPER_L, PEACH, CREAM, CREAM_T = "#DE9870", "#DAB78D", "#E9E6C5", "#F9EDCE"
PAGE, INK = "#E2E3B8", "#1A1313"
CARD_BACK, CARD_RED, CARD_NAVY, CARD_TXT = "#E8E4C8", "#8F362B", "#1E3B54", "#EDE6CC"
COPPER_LINE, GOLD = "#A87648", "#C49A62"


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


# ============================================================ the grade (SVG filters as data URIs: they work on every page)
def _curve(x, lift=0.0, hi=0.0, gain=1.12, black=0.04, knee=0.76, top=0.22, gamma=1.0, mid=0.0):
    """crushed blacks (below `black` -> 0), contrast `gain`, mids pulled down by `gamma`, a soft knee (no hard clip); lift = shadow
    tint (luma 15-60), mid = mid-tone tint (luma ~70-180), hi = highlights"""
    c = max(0.0, (x - black) * gain) ** gamma
    if c > knee:
        c = knee + top * (1 - math.exp(-(c - knee) / top))
    w_sh = math.exp(-((x - 0.17) / 0.11) ** 2)
    w_mid = math.exp(-((x - 0.5) / 0.22) ** 2)
    w_hi = max(0.0, min(1.0, (x - 0.62) / 0.3))
    return max(0.0, min(1.0, c + lift * w_sh + mid * w_mid + hi * w_hi))


def _table(fn, n=17):
    return " ".join(f"{fn(k / (n - 1)):.4f}" for k in range(n))


def _ct(r, g, b):
    return (f"<feComponentTransfer><feFuncR type='table' tableValues='{r}'/><feFuncG type='table' tableValues='{g}'/>"
            f"<feFuncB type='table' tableValues='{b}'/></feComponentTransfer>")


def _svg_uri(fid, body):
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg'><filter id='{fid}' color-interpolation-filters='sRGB' x='0' y='0' width='100%' "
           f"height='100%'>{body}</filter></svg>")
    return 'url("data:image/svg+xml;utf8,' + _q(svg, safe="") + "#" + fid + '")'


def _interp(x, xs, ys):
    for i in range(1, len(xs)):
        if x <= xs[i]:
            a = (x - xs[i - 1]) / max(1e-9, xs[i] - xs[i - 1])
            return ys[i - 1] + (ys[i] - ys[i - 1]) * a
    return ys[-1]


def _gmap(stops, n=33):
    """a gradient map (luma -> colour) as a component transfer; stops = [(luma 0-255, '#rrggbb')]"""
    xs = [s / 255 for s, _ in stops]
    chans = [[int(c[1 + 2 * i:3 + 2 * i], 16) / 255 for _, c in stops] for i in range(3)]
    return _ct(*[_table(lambda x, ys=ys: _interp(x, xs, ys), n) for ys in chans])


_LUMA = "<feColorMatrix type='matrix' values='.2126 .7152 .0722 0 0 .2126 .7152 .0722 0 0 .2126 .7152 .0722 0 0 0 0 0 1 0'/>"
# footage, fitted on RAW camera / stock footage (2026-11-12, the pack demo; research/MATCH.md "Footage grade"): blacks below ~8
# crushed, the mids pulled down (gamma 1.2: input 115 -> 93, 153 -> 135), a soft knee from ~175 (217 -> 201, 255 -> 225, never a hard
# clip), natural saturation (the curve itself adds ~x1.2); navy-teal shadows (#0C1922-#242537), warm-neutral mids (R-G ~+3, G -3
# levels: the render read the mids ~3 levels green), cream highlights (#C8C8BA-#EBDBB7). (The first build was fitted on clips the
# broadcaster had already graded: on raw footage it left the mids ~20 levels and the highlights ~10-30 levels too bright, the
# blacks lifted.)
_FOOT = {"black": .03, "gain": 1 / .97, "gamma": 1.2, "knee": .68, "top": .32}
GRADE = _svg_uri("tdg", _ct(_table(lambda x: _curve(x, -.012, .012, **_FOOT)), _table(lambda x: _curve(x, .012, -.008, mid=-.012, **_FOOT)),
                            _table(lambda x: _curve(x, .05, -.075, **_FOOT))))
# archive: greyscale, blacks ~13, max luma ~216-225, slightly warm mids (#6E6C62); stretches a flat film transfer (raw p1 ~32,
# max ~205) to the reference's archive levels (v3: p1 13, p50 68, p95 164, p99 192)
_arch = lambda x, w: max(0.0, min(1.0, _curve(x, 0, 0, gain=1.25, black=.07, knee=.74, top=.15) + w * 4 * x * (1 - x)))
ARCH = _svg_uri("tda", "<feColorMatrix type='saturate' values='0'/>" + _ct(
    _table(lambda x: _arch(x, .02)), _table(lambda x: _arch(x, .012)), _table(lambda x: _arch(x, -.022))))
# faded (closing montage): lifted blacks (p1 ~0.06), p99 ~0.82, saturation ~0.3, olive mids (#605F49)
_fad = lambda x, w: max(0.0, min(1.0, .06 + .76 * x + w * 4 * x * (1 - x)))
FADED = _svg_uri("tdf", "<feColorMatrix type='saturate' values='0.3'/>" + _ct(
    _table(lambda x: _fad(x, .015)), _table(lambda x: _fad(x, .015)), _table(lambda x: _fad(x, -.07))))
# sage stage: everything on it takes a matte split tone (blacks #111424, whites #D0D0AC, saturation ~0.4)
SAGE_G = _svg_uri("tds", "<feColorMatrix type='saturate' values='0.5'/>" + _ct(
    _table(lambda x: 17 / 255 + x * (208 - 17) / 255), _table(lambda x: 20 / 255 + x * (208 - 20) / 255),
    _table(lambda x: 36 / 255 + x * (172 - 36) / 255)))
# felt stage: a cooler, flatter tone for photos lying on it
FELT_G = _svg_uri("tdt", "<feColorMatrix type='saturate' values='0.72'/>" + _ct(
    _table(lambda x: .05 + x * .82), _table(lambda x: .07 + x * .84), _table(lambda x: .09 + x * .80)))
# the source line's chromatic split, measured by cross-correlation on v2@12.0: R (-0.75, -1.0) / B (+0.5, +0.75) px against G
RGBS = ('url("data:image/svg+xml;utf8,' + _q("<svg xmlns='http://www.w3.org/2000/svg'><filter id='tdrgb' color-interpolation-filters='sRGB' "
        "x='-3%' y='-25%' width='106%' height='150%'>"
        "<feColorMatrix in='SourceGraphic' type='matrix' values='1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0' result='r'/>"
        "<feOffset in='r' dx='-0.75' dy='-1' result='r2'/>"
        "<feColorMatrix in='SourceGraphic' type='matrix' values='0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0' result='g'/>"
        "<feColorMatrix in='SourceGraphic' type='matrix' values='0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0' result='b'/>"
        "<feOffset in='b' dx='0.5' dy='0.75' result='b2'/>"
        "<feBlend in='r2' in2='g' mode='screen' result='rg'/><feBlend in='rg' in2='b2' mode='screen'/></filter></svg>", safe="")
        + '#tdrgb")')
# the waveform's soft bars with a horizontal channel split (v2@11.76 zoomed: orange left edges, cyan right edges)
WAVES = ('url("data:image/svg+xml;utf8,' + _q("<svg xmlns='http://www.w3.org/2000/svg'><filter id='tdwav' color-interpolation-filters='sRGB' "
        "x='-2%' y='-10%' width='104%' height='120%'><feGaussianBlur in='SourceGraphic' stdDeviation='0.55' result='s'/>"
        "<feColorMatrix in='s' type='matrix' values='1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0' result='r'/>"
        "<feOffset in='r' dx='-1.3' dy='0' result='r2'/>"
        "<feColorMatrix in='s' type='matrix' values='0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0' result='g'/>"
        "<feColorMatrix in='s' type='matrix' values='0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0' result='b'/>"
        "<feOffset in='b' dx='1.1' dy='0' result='b2'/>"
        "<feBlend in='r2' in2='g' mode='screen' result='rg'/><feBlend in='rg' in2='b2' mode='screen'/></filter></svg>", safe="")
        + '#tdwav")')
# duotone portrait plates (social posts / the portrait surface), by luma band
DUO = {"teal": _svg_uri("tdd", _LUMA + _gmap([(0, "#040B16"), (10, "#040B16"), (32, "#13232C"), (60, "#2C4247"), (92, "#575D5A"),
                                              (130, "#9B8468"), (175, "#D4B58B"), (228, "#E4DCB1"), (255, "#E4DCB1")])),
       "rose": _svg_uri("tdr", _LUMA + _gmap([(0, "#050D15"), (10, "#050D15"), (32, "#10212F"), (60, "#233F56"), (92, "#615A5F"),
                                              (130, "#8F7873"), (175, "#AF9C98"), (228, "#E1DFDC"), (255, "#E1DFDC")]))}


def _png_grey(w, h, rows):
    """a tiny PNG writer (8-bit grey) - no numpy / PIL at import time"""
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def _grain_uri(sigma, n=112, seed=7):
    """seamless monochrome grain around mid-grey (sigma in levels), blended with mix-blend-mode overlay: no change at black / white,
    +-sigma in the mids (film-like); shown at 3x = ~3 px grains"""
    r = random.Random(seed)
    g = [[r.gauss(0, 1) for _ in range(n)] for _ in range(n)]
    rows = [[max(0, min(255, int(round(128 + sigma * (g[y][x] + g[y - 1][x] + g[y][x - 1] + g[y - 1][x - 1]) / 2.0)))) for x in range(n)]
            for y in range(n)]
    return "data:image/png;base64," + base64.b64encode(_png_grey(n, n, rows)).decode()


GRAIN, GRAIN_H = _grain_uri(6.5), _grain_uri(24, seed=19)     # 2-3 % (footage / stages) | 8-12 % (duotone plates)
VIG_MASK = ("radial-gradient(ellipse farthest-corner at 50% 50%,#000 38%,rgba(0,0,0,.96) 40%,rgba(0,0,0,.89) 50%,rgba(0,0,0,.8) 60%,"
            "rgba(0,0,0,.64) 70%,rgba(0,0,0,.46) 80%,rgba(0,0,0,.27) 90%,rgba(0,0,0,.14) 100%)")   # the vignette as a mask over black
VIG = ("radial-gradient(ellipse farthest-corner at 50% 50%,rgba(8,8,11,0) 38%,rgba(8,8,11,.04) 40%,rgba(8,8,11,.11) 50%,"
       "rgba(8,8,11,.2) 60%,rgba(8,8,11,.36) 70%,rgba(8,8,11,.54) 80%,rgba(8,8,11,.73) 90%,rgba(8,8,11,.86) 100%)")
VIG_S = ("radial-gradient(ellipse farthest-corner at 50% 50%,rgba(6,9,11,0) 40%,rgba(6,9,11,.1) 52%,rgba(6,9,11,.24) 64%,"
         "rgba(6,9,11,.42) 76%,rgba(6,9,11,.6) 88%,rgba(6,9,11,.75) 100%)")      # stages: corners ~0.25 of the centre
# the teal document stage is lit from above the page, not vignetted: a dark top band (luma 24 at y 0, 49 at y 160, flat from y ~300),
# no falloff at the sides at mid-height, a faint bottom and corners (v1 9.4-10.4 s)
VIG_T = ("linear-gradient(180deg,rgba(6,9,11,.76) 0,rgba(6,9,11,.62) 3.7%,rgba(6,9,11,.45) 9.3%,rgba(6,9,11,.33) 14.8%,rgba(6,9,11,.22) 20.4%,"
         "rgba(6,9,11,.08) 27.8%,rgba(6,9,11,0) 37%,rgba(6,9,11,0) 85%,rgba(6,9,11,.15) 100%),"
         "radial-gradient(ellipse farthest-corner at 50% 45%,rgba(6,9,11,0) 70%,rgba(6,9,11,.3) 100%)")


# ============================================================ small helpers
def _cache(name):
    d = os.path.join(HERE, "cache"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def _is_video(src):
    return str(src).lower().endswith((".mp4", ".mov", ".webm", ".m4v"))


def _ok(src):
    return isinstance(src, str) and bool(src) and os.path.exists(src)


def _rel(ctx, src):
    """ctx.media once per file per page"""
    c = ctx.__dict__.setdefault("_td_media", {})
    if src not in c:
        c[src] = ctx.media(src)
    return c[src]


def _pic(ctx, src, t0, dur, style="", cls="", start=0.3, track=12, fit="cover", pos="50% 50%"):
    """a picture: a video is its own timed clip element (the renderer needs that), a still is an <img>"""
    st = f"position:absolute;object-fit:{fit};object-position:{pos};{style}"
    if _is_video(src):
        return (f'<video id="{ctx.uid("tv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{max(0.04, dur):.3f}" '
                f'data-track-index="{track}" data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{_rel(ctx, src)}" '
                f'style="{st}"></video>')
    return f'<img class="{cls}" src="{_rel(ctx, src)}" style="{st}"/>'


def _still(src, at=0.6):
    """a photo of src: a still as it is, a video's frame at `at` s (cached)"""
    if not _ok(src) or not _is_video(src):
        return src if _ok(src) else None
    out = _cache("f_" + hashlib.md5(f"{os.path.abspath(src)}|{os.path.getmtime(src)}|{at}".encode()).hexdigest()[:12] + ".jpg")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", src, "-frames:v", "1", "-q:v", "2", out], check=False)
    return out if os.path.exists(out) else None


def _look(heavy=False, stage=False, grain=True):
    """the screen-space look over a template: vignette (footage / stages; stage="teal" = the document stage's own light: a dark top
    band, faint corners, no side falloff) + grain"""
    v = "td-vigt" if stage == "teal" else "td-vigs" if stage else "td-vig"
    return f'<i class="{v}"></i>' + (f'<i class="{"td-grh" if heavy else "td-gr"}"></i>' if grain else "")


def _off(ctx, sel, t):
    ctx.js.append(f'tl.set("{sel}",{{opacity:0}},{t:.3f});')


def _dip(ctx, t, fo=12, black=1, fi=12, opening=False, track=28):
    """dip to black on the cut at t: linear fade-out fo frames, `black` black frames, linear fade-in fi frames (25 fps grid);
    opening = the report's own start: 1 black frame + a 10-11 frame fade-up"""
    b, o, i = black * FR, fo * FR, fi * FR
    if opening or t - b / 2 - o < 0:
        i = 10.5 * FR if opening else i
        eid = ctx.clip('<i class="td-black"></i>', max(0.0, t), b + i, track)
        ctx.js.append(f'tl.fromTo("#{eid} .td-black",{{opacity:1}},{{opacity:0,duration:{i:.3f},ease:"none"}},{max(0.0, t) + b:.3f});')
        return eid
    a = t - b / 2 - o
    eid = ctx.clip('<i class="td-black"></i>', a, o + b + i, track)
    ctx.js.append(f'tl.fromTo("#{eid} .td-black",{{opacity:0}},{{opacity:1,duration:{o:.3f},ease:"none"}},{a:.3f});'
                  f'tl.to("#{eid} .td-black",{{opacity:0,duration:{i:.3f},ease:"none"}},{t + b / 2:.3f});')
    return eid


def _maybe_dip(ctx, t0, dip):
    if dip:
        _dip(ctx, t0, opening=str(dip).lower() in ("open", "opening", "start"))


_FT = {}


def _tw(text, font, size, ls=0.0):
    """advance width in px of text in library/fonts/<font> at size px (+ CSS letter-spacing ls em per character)"""
    from PIL import ImageFont
    f = _FT.get(font)
    if f is None:
        f = _FT[font] = ImageFont.truetype(os.path.join(FONTS, font), 400)
    s = str(text)
    return f.getlength(s) * size / 400.0 + ls * size * len(s)


def _wrap(text, font, size, maxw, ls=0.0, max_lines=None):
    """lines that fit maxw ("|" or a newline = a forced break)"""
    out = []
    for para in re.split(r"\s*\|\s*|\n", str(text or "")):
        line = ""
        for w in para.split():
            t = (line + " " + w).strip()
            if line and _tw(t, font, size, ls) > maxw:
                out.append(line); line = w
            else:
                line = t
        out.append(line)
    out = [x for x in out if x] or [""]
    return out[:max_lines] if max_lines else out


def _top(baseline, size, lh, asc=.968, desc=.251):
    """the top of a line box (line-height lh) whose baseline sits at `baseline` (Montserrat metrics by default)"""
    return baseline - ((lh - (asc + desc) * size) / 2 + asc * size)


def _chars(text, cls):
    return "".join(f'<span class="{cls}">{"&nbsp;" if c == " " else E(c)}</span>' for c in str(text))


def _type_js(sel, t, per):
    """characters (display:none in CSS) appear one by one: a caret placed after them follows the typing"""
    return f'tl.set("{sel}",{{display:"inline",stagger:{max(0.001, per):.4f}}},{t:.3f});'


def _blink_js(sel, t, until, on=6, off=6):
    """a hard on / off blink (6 frames on, 6 off) from t until `until`"""
    n = int(max(0.0, until - t) / ((on + off) * FR / 2))
    if n < 1:
        return ""
    return (f'tl.to("{sel}",{{opacity:0,duration:0.001,repeat:{n},yoyo:true,repeatDelay:{on * FR:.3f},ease:"none"}},'
            f'{t + on * FR:.3f});')


def _held(hold):
    return bool(hold) and hasattr(hold, "cuts")


def _steps(t, dur, fn, step=2 * FR):
    """'on twos': [(time, value)] every `step` s from t to t + dur, value = fn(progress 0..1)"""
    n = max(1, int(round(dur / step)))
    return [(t + k * step, fn(k / n)) for k in range(n + 1)]


def _ease_out(p, k=3):
    return 1 - (1 - p) ** k


def _ease_io(p):
    return p * p * (3 - 2 * p)


# ============================================================ generated textures (cached PNGs in cache/)
def _tex(name, fn):
    p = _cache(name)
    if not os.path.exists(p):
        fn(p)
    return p


def _speckles(path, n=640, seed=11, dots=900, fibres=60, col=(235, 240, 230), alpha=(.18, .7), dark=0, blur=0.35):
    """a seamless n x n RGBA tile: light specks + short fibres (+ dark specks) on transparent"""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(seed)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    wrap = [(dx, dy) for dx in (-n, 0, n) for dy in (-n, 0, n)]
    for k in range(dots + dark):
        x, y, s = r.uniform(0, n), r.uniform(0, n), r.choice((1.0, 1.2, 1.5, 2.0, 2.5, 3.2))
        c = col if k < dots else (8, 10, 12)
        a = int(255 * r.uniform(*alpha))
        for dx, dy in wrap:
            d.ellipse([x + dx - s / 2, y + dy - s / 2, x + dx + s / 2, y + dy + s / 2], fill=c + (a,))
    for _ in range(fibres):
        x, y, ang, ln = r.uniform(0, n), r.uniform(0, n), r.uniform(0, math.pi), r.uniform(6, 24)
        pts = [(x + math.cos(ang) * k * ln / 4 + r.uniform(-1.2, 1.2), y + math.sin(ang) * k * ln / 4 + r.uniform(-1.2, 1.2)) for k in range(5)]
        a = int(255 * r.uniform(.1, .28))
        for dx, dy in wrap:
            d.line([(px + dx, py + dy) for px, py in pts], fill=col + (a,), width=1)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im.save(path)


def _dashes(path, cell=17, n=646, seed=5):
    """the sage canvas' embossed dash texture: a short dash per ~17-px cell, light top edge + dark bottom edge (seamless)"""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(seed)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for gy in range(0, n, cell):
        for gx in range(0, n, cell):
            x, y = gx + r.uniform(1, 5), gy + r.uniform(5, 11)
            ln = r.uniform(7, 12)
            for dx, dy in ((0, 0), (-n, 0), (0, -n)):
                d.line([(x + dx, y + dy - 1), (x + dx + ln, y + dy - 1)], fill=(255, 255, 238, 70), width=1)
                d.line([(x + dx, y + dy + 1), (x + dx + ln, y + dy + 1)], fill=(40, 42, 30, 80), width=1)
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    im.save(path)


def _tile(ctx, kind):
    """kind -> (relative url of its seamless tile, tile px)"""
    if kind == "teal":
        p = _tex("tile_teal.png", lambda f: _speckles(f, seed=11, dots=1100, fibres=90))
    elif kind == "felt":
        p = _tex("tile_felt.png", lambda f: _speckles(f, seed=23, dots=2600, fibres=700, col=(150, 190, 205), alpha=(.04, .14), dark=1600, blur=0.5))
    elif kind == "sage":
        p = _tex("tile_sage.png", lambda f: _dashes(f))
        return _rel(ctx, p), 646
    elif kind == "board":
        p = _tex("tile_board.png", lambda f: _speckles(f, seed=31, dots=700, fibres=30, col=(150, 160, 160), alpha=(.08, .3), dark=900))
    else:   # grunge
        p = _tex("tile_grunge.png", lambda f: _speckles(f, seed=41, dots=500, fibres=120, col=(120, 110, 95), alpha=(.05, .22), dark=1400, blur=0.9))
    return _rel(ctx, p), 640


# ============================================================ D1 date / year stamp
def teal_dossier_date(ctx, t0, dur, text="12/03/2026", life=4.92, hold="auto", dip=False, delay=None):
    """the copper date stamp top-left (x 72, y 159, 35 px tall): 2 frames after the cut (4 after a dip's black frame) a 2-3 px line
    on its bottom edge grows UP into the box in 2 frames, the white digits come in over 3 more; it lives 4.92 s (carried over the
    cuts of the same clip), the digits fade in 2 frames and the box collapses down onto its line. text = "DD/MM/YYYY" of the clip,
    or "YYYY" on archive. Cut out with its shot when the shot ends first."""
    _maybe_dip(ctx, t0, dip)
    d = (4 if dip else 2) * FR if delay is None else max(0.0, float(delay))
    t0, dur = t0 + d, dur - d
    life = max(0.6, float(life or 4.92))
    own = dur >= life - 0.02 or _held(hold)
    end = min(life, dur) if own else max(0.2, dur - 0.05)
    uid = ctx.uid("tdd")
    eid = ctx.clip(f'<div class="td-date"><div class="td-date-b {uid}b"><i></i></div><span class="{uid}t">{E(text)}</span></div>', t0, end, 34)
    b, tx = f"#{eid} .{uid}b", f"#{eid} .{uid}t"
    js = [f'tl.fromTo("{b}",{{scaleY:.075}},{{scaleY:1,duration:.08,ease:"power2.out"}},{t0:.3f});',
          f'tl.fromTo("{tx}",{{opacity:0}},{{opacity:1,duration:.12,ease:"power1.out"}},{t0 + FR:.3f});']
    if own:
        o = t0 + end - 4 * FR
        js += [f'tl.to("{tx}",{{opacity:0,duration:.12,ease:"none"}},{o:.3f});',
               f'tl.set("{b}",{{scaleY:.4}},{o + 2 * FR:.3f});tl.set("{b}",{{scaleY:.05}},{o + 3 * FR:.3f});',
               f'tl.set("#{eid}",{{opacity:0}},{o + 4 * FR - .005:.3f});']
    ctx.js.append("".join(js))
    return eid


teal_dossier_date.hold_max = 4.92


# ============================================================ D2 name lower third
def teal_dossier_lower(ctx, t0, dur, name="Name Surname", role="Role, organisation", date="", life=4.8, hold="auto", dip=False):
    """the name lower third: a white gradient bar leaning like "/" (name, Montserrat ExtraBold 37 px, black) over a red band sinking
    into shadow (role, Montserrat Medium 39 px, white). A hairline at y 981 splits open in 5-6 frames - the bar grows up, the band
    down, both texts slide in with motion blur; it holds ~4.3 s, the bars fade, the texts leave with a horizontal smear (~4.8 s).
    date = "DD/MM/YYYY": the date stamp comes with it (2-4 frames earlier, the way the reference always pairs them)."""
    _maybe_dip(ctx, t0, dip)
    d0 = (4 if dip else 2) * FR                     # after the cut: the stamp first, the lower third 3 frames later
    s = t0 + d0
    if date:
        teal_dossier_date(ctx, t0, dur, text=date, life=life + 3 * FR, hold=hold, delay=d0)
        s = t0 + d0 + 3 * FR
    d2 = dur - (s - t0)
    own = d2 >= life - 0.02 or _held(hold)
    end = min(life, d2) if own else max(0.25, d2 - 0.05)
    uid = ctx.uid("tdl")
    nw = _tw(name, "Montserrat-ExtraBold.ttf", 37, -0.06)
    hw = 26.5 + nw + 36.8 - 25.5
    sm = f"{uid}sm"
    html = (f'<svg class="td-defs"><filter id="{sm}" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="0 0"/></filter></svg>'
            f'<div class="td-lt-n"><b class="{uid}nb"></b><span class="{uid}tx {uid}nt" style="filter:url(#{sm})">{E(name)}</span></div>'
            f'<div class="td-lt-r"><b class="{uid}rb"></b><span class="{uid}tx {uid}rt" style="filter:url(#{sm})">{E(role)}</span></div>'
            f'<i class="td-lt-h {uid}h" style="width:{hw:.1f}px"></i>')
    eid = ctx.clip(html, s, end, 33)
    q = lambda c: f"#{eid} .{uid}{c}"
    o = s + end - 7 * FR
    ctx.js.append(
        f'tl.fromTo("{q("h")}",{{opacity:1,scaleY:.75}},{{scaleY:.75,duration:.001}},{s:.3f});tl.set("{q("h")}",{{scaleY:2.5}},{s + 2 * FR:.3f});'
        f'tl.set("{q("h")}",{{opacity:0}},{s + 4 * FR:.3f});'
        f'tl.fromTo("{q("nb")},{q("rb")}",{{scaleY:0}},{{scaleY:1,duration:{4 * FR:.3f},ease:"power2.out"}},{s + 2.5 * FR:.3f});'
        f'tl.fromTo("{q("nt")}",{{y:30,opacity:0}},{{y:0,opacity:1,duration:{3.5 * FR:.3f},ease:"power2.out"}},{s + 2.5 * FR:.3f});'
        f'tl.fromTo("{q("rt")}",{{y:-30,opacity:0}},{{y:0,opacity:1,duration:{3.5 * FR:.3f},ease:"power2.out"}},{s + 2.5 * FR:.3f});'
        f'tl.fromTo("#{sm} feGaussianBlur",{{attr:{{stdDeviation:"0 7"}}}},{{attr:{{stdDeviation:"0 0"}},duration:{3.5 * FR:.3f},ease:"power2.out"}},{s + 2.5 * FR:.3f});')
    if own:
        ctx.js.append(
            f'tl.to("{q("nb")},{q("rb")}",{{opacity:0,duration:{2.5 * FR:.3f},ease:"none"}},{o:.3f});'
            f'tl.to("{q("tx")}",{{opacity:0,duration:{4.5 * FR:.3f},ease:"power1.in"}},{o + 2 * FR:.3f});'
            f'tl.to("#{sm} feGaussianBlur",{{attr:{{stdDeviation:"10 0"}},duration:{4.5 * FR:.3f},ease:"power1.in"}},{o + 2 * FR:.3f});')
    return eid


teal_dossier_lower.hold_max = 4.92


# ============================================================ D3 quote subtitles (a quoted speaker's own words)
def _wave_env(texts, times, end, seed):
    """a speech-like loudness envelope on the 1-frame grid (no audio file): syllable bursts over a running voice (~0.4 between
    syllables), a short pause now and then, a breath at each sentence end"""
    r = random.Random(seed)
    n = int(math.ceil(end / FR)) + 1
    env = [0.0] * n
    bounds = list(times) + [end]
    for k in range(len(times)):
        a, b = bounds[k], bounds[k + 1] - 0.22
        for j in range(int((a + 0.06) / FR), min(n, int(b / FR) + 1)):
            env[j] = r.uniform(.32, .45)
        t = a + 0.06
        while t < b:
            syl = r.uniform(0.12, 0.24); amp = r.uniform(.72, 1.0)
            for j in range(int(t / FR), min(n, int((t + syl) / FR) + 1)):
                p = (j * FR - t) / syl
                if 0 <= p <= 1:
                    env[j] = max(env[j], amp * math.sin(math.pi * p) ** .5)
            if r.random() < .12:                    # a short pause inside the sentence
                gap = r.uniform(0.12, 0.25)
                for j in range(int((t + syl) / FR) + 1, min(n, int((t + syl + gap) / FR))):
                    env[j] = r.uniform(.04, .1)
                t += gap
            t += syl + r.uniform(0.0, 0.04)
    return [round(max(.03, v), 3) for v in env]


def _audio_env(path, end, bars=118):
    """a real quote audio on the 1-frame grid -> (loudness 0.03-1 per frame, per frame a string of `bars` digits 0-9 = that
    frame's 40-ms |sample| envelope spread over the bars), or None"""
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
        vals = struct.unpack(f"<{len(raw) // 2}h", raw[:len(raw) // 2 * 2])
        step = int(round(8000 * FR))
        n = int(end / FR) + 2
        rms, shapes = [], []
        for i in range(0, len(vals), step):
            seg = vals[i:i + step]
            rms.append(math.sqrt(sum(v * v for v in seg) / max(1, len(seg))))
            cell = [max(abs(v) for v in seg[int(b * len(seg) / bars):max(int(b * len(seg) / bars) + 1, int((b + 1) * len(seg) / bars))] or [0])
                    for b in range(bars)] if seg else [0] * bars
            top = max(cell) or 1
            shapes.append("".join(str(min(9, int(9.99 * c / top))) for c in cell))
        top = sorted(rms)[int(len(rms) * .95)] if rms else 1
        env = [round(max(.03, min(1.0, v / max(1.0, top))), 3) for v in rms]
        return (env + [.03] * n)[:n], (shapes + ["0" * bars] * n)[:n]
    except Exception:
        return None


def teal_dossier_quote(ctx, t0, dur, lines=None, mode="bite", source="SOURCE", date="", audio=None, stamp="", bg=None, dip=False):
    """a quoted speaker's words as centred white subtitles (Montserrat SemiBold 45 px, 42-px pitch, max 2 lines), on with the shot's
    first frame, swapped hard at each sentence end, off with the cut. mode "bite" (the speaker on camera): a 72 % black box grows up
    from y 893. mode "audio" (their recorded voice over other footage): a dark panel with a feathered foot, an audio waveform (fixed
    bars every 8.5 px) and the source line "SOURCE  D/MM/YYYY" in Montserrat Black caps with an RGB split; the footage pushes in.
    lines = ["sentence", ...] (a "|" forces the line break) or [{"text", "at": s from the start}]; stamp = a date stamp with it;
    audio = the quote's audio file (drives the waveform)."""
    lines = lines or ["Their own words, translated,|on one or two lines.", "Each sentence swaps hard."]
    items = [x if isinstance(x, dict) else {"text": str(x)} for x in (lines if isinstance(lines, (list, tuple)) else [lines])]
    end = max(0.3, dur - 0.05)
    if all("at" in x for x in items):
        times = [max(0.0, float(x["at"])) for x in items]
    else:
        times = [end * k / len(items) for k in range(len(items))]
    audio_mode = str(mode).lower() == "audio"
    uid = ctx.uid("tdq")
    html, bid = [], None
    if _ok(bg) and audio_mode:                     # (audio mode pushes the footage: its own copy first, then the dip, then the text;
        #                                            a bite is the speaker's locked shot as it is - the shot's own footage)
        bid = ctx.clip(f'<div class="td-full {uid}bg">{_pic(ctx, bg, t0, end, "inset:0;width:100%;height:100%", "td-grade", track=10)}</div>'
                       f'{_look()}', t0, end, 10)
    _maybe_dip(ctx, t0, dip)
    if audio_mode:
        html.append('<i class="td-qpanel"></i>')
        bars = "".join(f'<i style="left:{3.5 + 8.5 * k:.1f}px"></i>' for k in range(118))
        html.append(f'<div class="td-wave">{bars}</div>')
        html.append(f'<div class="td-qsrc">{E(str(source).upper())}{"&nbsp;&nbsp;" + E(date) if date else ""}</div>')
    for k, it in enumerate(items):
        ls = _wrap(it.get("text", ""), "Montserrat-SemiBold.ttf", 45, 900 if audio_mode else 1500, max_lines=2)
        html.append(f'<div class="td-qs {"td-qs-a" if audio_mode else "td-qs-b"} {uid}s{k}">{"<br>".join(E(x) for x in ls)}</div>')
    eid = ctx.clip("".join(html), t0, end, 32)
    js = []
    for k in range(len(items)):
        a = t0 + times[k]
        js.append(f'tl.set("#{eid} .{uid}s{k}",{{opacity:1}},{a:.3f});')
        if k + 1 < len(items):
            js.append(f'tl.set("#{eid} .{uid}s{k}",{{opacity:0}},{t0 + times[k + 1]:.3f});')
    if _ok(bg) and audio_mode:                  # the footage under a quote pushes +4.4 %/s with +1.24 deg/s
        js.append(f'tl.fromTo("#{bid} .{uid}bg",{{scale:1,rotation:0}},{{scale:{1 + .044 * end:.4f},rotation:{1.24 * end:.3f},'
                  f'duration:{end:.3f},ease:"none"}},{t0:.3f});')
    if audio_mode:
        # a new waveform every frame (25 fps grid): the frame's loudness e times a shape S(i) across the 118 bars - loud bursts and
        # flat runs side by side. With the quote's audio: S = that frame's 40-ms |sample| envelope; without: 2-4 bumps
        # a*exp(-((i-c)/w)^2) drawn from a hash of the frame (3-5 bumps, c 0-117, w 8-26 bars, a .55-1.15) times a voiced texture (the
        # bars rise and fall in groups of 4-7: .25-1) and .7-1 per bar - measured on v2 11.68-12.60: 92-113 of the 118 bars live,
        # median 10-22 px, max 29-62 px, neighbouring bars differ by 0.30-0.45 of the mean
        ae = _audio_env(audio, end) if _ok(audio) else None
        env, shapes = ae if ae else (_wave_env([x.get("text", "") for x in items], times, end,
                                               seed=sum(map(ord, "".join(x.get("text", "") for x in items)))), None)
        js.append(f'(function(){{var bs=document.querySelectorAll("#{eid} .td-wave i");var E={json.dumps(env)};var Q={json.dumps(shapes)};'
                  f'var N=bs.length,o={{k:0}};function h(n){{var x=Math.sin(n*12.9898+4.1414)*43758.5453;return x-Math.floor(x);}}'
                  f'tl.fromTo(o,{{k:0}},{{k:{len(env) - 1},duration:{(len(env) - 1) * FR:.3f},ease:"none",onUpdate:function(){{'
                  f'var k=Math.round(o.k),e=E[Math.min(E.length-1,k)],S=[],i,j;'
                  f'if(Q){{var q=Q[Math.min(Q.length-1,k)];for(i=0;i<N;i++)S.push(Math.max(.05,(+q.charAt(i))/9));}}'
                  f'else{{var nb=3+Math.floor(h(k*7.13+1.7)*3),B=[],P=4+3*h(k*2.3+.7),F=Math.PI*h(k*5.1+.3);'
                  f'for(j=0;j<nb;j++)B.push([h(k*3.17+j*17.3)*117,8+h(k*5.71+j*11.9)*18,.55+h(k*9.37+j*7.7)*.6]);'
                  f'for(i=0;i<N;i++){{var s=0;for(j=0;j<nb;j++){{var d=(i-B[j][0])/B[j][1];s+=B[j][2]*Math.exp(-d*d);}}'
                  f'S.push(Math.max(.05,Math.min(1,s))*(.25+.75*Math.pow(Math.abs(Math.sin(Math.PI*i/P+F)*(.55+.45*Math.sin(Math.PI*i/(2.7*P)+2*F))),1.1))'
                  f'*(.7+.3*h(i*1.37+k*.731)));}}}}'
                  f'for(i=0;i<N;i++){{var v=Math.max(.05,Math.min(1,1.15*e*S[i]));bs[i].style.transform="translateY("+((h(i*3.31+k*1.73)-.5)*.35*v*31).toFixed(2)+"px) scaleY("+v.toFixed(3)+")";}}'
                  f'}}}},{t0:.3f});}})();')
    ctx.js.append("".join(js))
    if stamp:
        teal_dossier_date(ctx, t0, dur, text=stamp, delay=4 * FR)
    return eid


# ============================================================ the dossier stages (shared)
def _surface(ctx, kind, plate=None, t0=0.0, dur=1.0, duo="rose"):
    """the stage surface inside the camera plane (bigger than the frame: the camera may pull back to x0.68)"""
    if kind == "portrait" and _ok(plate):
        return (f'<div class="td-surf td-surf-port">{_pic(ctx, plate, t0, dur, "left:1200px;top:780px;width:2320px;height:1320px", "td-duo-" + duo, track=10)}'
                f'<i class="td-grh"></i></div>')
    k = kind if kind in ("felt", "sage") else "teal"
    u, n = _tile(ctx, k)
    return f'<div class="td-surf td-surf-{k}"><i class="td-tile" style="background-image:url({u});background-size:{n}px {n}px"></i></div>'


EMBLEM = ('<svg viewBox="0 0 120 80" class="td-emb"><g fill="{c}"><path d="M60 6 L104 30 L16 30 Z"/><rect x="18" y="33" width="84" height="5"/>'
          '<rect x="24" y="41" width="8" height="26"/><rect x="40" y="41" width="8" height="26"/><rect x="56" y="41" width="8" height="26"/>'
          '<rect x="72" y="41" width="8" height="26"/><rect x="88" y="41" width="8" height="26"/><rect x="14" y="69" width="92" height="7"/></g></svg>')
STAR = '<svg viewBox="0 0 20 20"><path d="M10 1 L12.6 7.2 L19.4 7.6 L14.2 12 L15.9 18.6 L10 15 L4.1 18.6 L5.8 12 L0.6 7.6 L7.4 7.2 Z" fill="{c}"/></svg>'


def _felt_frame(emblem=""):
    """the felt table's copper frame line (x 12.4-86.6 %W, y 13.3-85 %H) + a gold topic emblem breaking its bottom edge, 3 stars a side"""
    stars = "".join(f'<i class="td-fstar" style="left:{x}px">{STAR.format(c=GOLD)}</i>' for x in (-118, -94, -70, 56, 80, 104))
    emb = f'<img class="td-femb-img" src="{emblem}"/>' if emblem else EMBLEM.format(c=GOLD)
    return f'<div class="td-fframe"></div><div class="td-femb">{emb}{stars}</div>'


def _cam_js(sel, keys):
    """keys = [(t, {transform props}), ...] -> instant sets (hard cuts / drawings on twos)"""
    return "".join(f'tl.set("{sel}",{json.dumps(v)},{t:.3f});' for t, v in keys)


# the document stage's pull-back, measured frame by frame on v1 12.33-17.58 s (page width -> scale, page edge -> truck): the zoom runs
# at a constant -6.5 % of the start size per second; the truck (px at 1080p, the plane moving left) peaks ~14 %W/s 0.8-1 s in and
# tails off to ~0.6 %W/s; the plane rises 13 px with the truck. Keys every 0.2 s (a monotone fit of the measurements).
_PB = (0.0, -13.3, -32.2, -63.1, -109.0, -164.4, -215.1, -255.9, -286.4, -309.8, -331.4, -350.0, -364.9, -377.7, -388.9, -398.7,
       -407.2, -414.6, -421.1, -426.8, -431.6, -436.1, -440.4, -444.3, -447.7, -450.6, -453.0)


def _pull(u):
    """(scale, x, y) of the stage camera u s into the pull-back (past 5.2 s it eases to a stop at x0.62)"""
    if u <= 5.2:
        i = min(len(_PB) - 2, int(u / 0.2))
        x = _PB[i] + (_PB[i + 1] - _PB[i]) * (u - 0.2 * i) / 0.2
        s = 1 - .065 * u
    else:
        e = 1 - math.exp(-(u - 5.2) / .6)
        x, s = _PB[-1] - 12 * .6 * e, 1 - .065 * 5.2 - .065 * .6 * e
    return s, x, 13 * x / 453.0                   # (x < 0: the plane rises with the truck)


def _pull_js(sel, t, A, k=1.0):
    """the pull-back from t for A s (the move played 1/k x faster) as linear segments every 0.2 s"""
    out, a = [], 0.0
    while a < A - 1e-6:
        b = min(A, a + 0.2)
        (s0, x0, y0), (s1, x1, y1) = _pull(a / k), _pull(b / k)
        out.append(f'tl.fromTo("{sel}",{{scale:{s0:.4f},x:{x0:.1f},y:{y0:.1f}}},{{scale:{s1:.4f},x:{x1:.1f},y:{y1:.1f},duration:{b - a:.3f},'
                   f'ease:"none",immediateRender:false}},{t + a:.3f});')
        a = b
    return "".join(out)


# ============================================================ D4 stage document
def _page_html(uid, page):
    """the cream document page (1155 px wide, EB Garamond): author, toggle, 2-line bold title (typed), date, body (line by line)"""
    au, ti = str(page.get("author") or ""), str(page.get("title") or "")
    dt, body, link = str(page.get("date") or ""), str(page.get("body") or ""), str(page.get("link") or "")
    tl_ = _wrap(ti, "EBGaramond-700.ttf", 113, 1155 - 2 * 82, max_lines=2)
    bl = _wrap(body, "EBGaramond-400.ttf", 33, 1155 - 2 * 82)[:11]       # 11 body lines fill the 1190-px page (the reference's 11)
    def bline(x):
        h = E(x)
        if link and link in x:
            h = h.replace(E(link), f'<u>{E(link)}</u>', 1)
        return h
    title = "".join(f'<div class="td-pg-tl">{_chars(x, uid + "tc")}<i class="td-ibeam {uid}ib{k}"></i></div>' for k, x in enumerate(tl_))
    body_h = "".join(f'<div class="td-pg-bl {uid}bl">{bline(x)}</div>' for x in bl)
    return (f'<div class="td-pg {uid}pg"><i class="td-pg-shade"></i><i class="td-gr td-pg-gr"></i><div class="td-pg-au {uid}au">{E(au)}</div>'
            f'<i class="td-pg-tog"></i><div class="td-pg-tt" style="top:{259 - 98.6:.1f}px">{title}</div>'
            f'<div class="td-pg-dt {uid}dt" style="top:{499 - 30 * 1.007 - (40 - 30 * 1.305) / 2:.1f}px">{E(dt)}</div>'
            f'<div class="td-pg-bd" style="top:{582 - 33 * 1.007 - (54 - 33 * 1.305) / 2:.1f}px">{body_h}</div></div>'), [len(x) for x in tl_], len(bl)


def _press_html(ctx, uid, press, t0, dur, imgs=None):
    """generic clippings (never a real masthead): off-white pages, condensed black headline, serif columns, an optional photo
    (clipping k shows imgs[k]: a top-level list, which the build resolves - a "media:" id nested in a clipping never is)"""
    out = []
    ims = [x for x in (imgs or []) if _ok(x)]
    pos = [(250, 300, -4.0, 880), (720, 220, 3.0, 820), (1120, 330, -2.5, 760)]
    for k, c in enumerate(press[:3]):
        c = c if isinstance(c, dict) else {"headline": str(c)}
        x, y, rot, w = pos[k]
        hl = _wrap(str(c.get("headline") or "").upper(), "Anton-Regular.ttf", 92, w - 80, max_lines=3)
        body = (str(c.get("body") or "") + " ") * 8
        cols = "".join(f'<p>{E(body[:520])}</p>' for _ in range(2))
        im = c.get("img") if _ok(c.get("img")) else ims[k] if k < len(ims) else None
        ph = (f'<div class="td-pr-ph {uid}ph{k}">{_pic(ctx, im, t0, dur, "inset:0;width:100%;height:100%", track=11)}</div>'
              if im else "")
        out.append(f'<div class="td-pr {uid}pr{k}" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({rot}deg)">'
                   f'<i class="td-pr-rule"></i><div class="td-pr-hl">{"".join(f"<div class={chr(34)}{uid}hl{k}{chr(34)}>{E(x)}</div>" for x in hl)}</div>'
                   f'{ph}<div class="td-pr-cols">{cols}</div><i class="td-gr"></i></div>')
    return "".join(out)


def _profile_html(ctx, uid, prof, banner, avatar, t0, dur):
    """a printed social-profile page (generic: banner, avatar, name, handle, joined line, counts, tabs) on cream #EAE6D2"""
    bh = _pic(ctx, banner, t0, dur, "inset:0;width:100%;height:100%", "td-felt-g", track=11) if _ok(banner) else ""
    av = _pic(ctx, avatar, t0, dur, "inset:0;width:100%;height:100%", "td-felt-g", track=11, pos="50% 30%") if _ok(avatar) else ""
    # joined / site / followers / following: only what the plan gives (never a made-up date or count printed on a real account)
    jn = [x for x in ((f'&#9638;&nbsp; Joined {E(prof["joined"])}' if prof.get("joined") else ""),
                      (f'<span>{E(prof["site"])}</span>' if prof.get("site") else "")) if x]
    ct = [x for x in ((f'<b>{E(prof["followers"])}</b> Followers' if prof.get("followers") else ""),
                      (f'<b>{E(prof["following"])}</b> Following' if prof.get("following") else "")) if x]
    return (f'<div class="td-pf {uid}pf"><div class="td-pf-in {uid}pfi"><div class="td-pf-ban">{bh}</div><div class="td-pf-av">{av}</div>'
            f'<i class="td-pf-more">&middot;&middot;&middot;</i><div class="td-pf-nm">{E(prof.get("name") or "Account Name")}<i></i></div>'
            f'<div class="td-pf-hd">{E(prof.get("handle") or "@handle")}</div>'
            + (f'<div class="td-pf-jn">{"&nbsp;&nbsp;&nbsp;".join(jn)}</div>' if jn else "")
            + (f'<div class="td-pf-ct">{"&nbsp;&nbsp;&nbsp;&nbsp;".join(ct)}</div>' if ct else "") +
            f'<div class="td-pf-tabs"><span class="on">Posts</span><span>Replies</span><span>Media</span></div>'
            f'<div class="td-pf-post">{E(prof.get("post") or "")}</div></div><i class="td-gr"></i></div>')


def teal_dossier_stage_doc(ctx, t0, dur, surface="", title="", page=None, quote=None, press=None, profile=None, bg=None, img=None,
                           imgs=None, cam=True, dip=False):
    """THE DOSSIER STAGE, a document: textured teal paper (surface "teal"; "felt" / "sage" / "portrait" = a darkened duotone of bg).
    title = one word in spaced peach caps that fades in grey and settles 128 -> 100 % (20 frames); then the cream page rises from below
    (top edge 1080 -> 63 px in 28 frames, 90 % in 17, tilt 10 -> 2.7 deg), its author fades in, the bold serif title types 2 letters a
    frame behind an I-beam, the body comes line by line (11 lines fill the lit page); the camera holds 1 s, then pulls back at a steady
    -6.5 %/s while it trucks right (peak ~14 %W/s at 0.8-1 s, tailing off) until the cut, the quote {"text","name","role","org"} typing
    in the right half as it comes into view (source lines ~50 letters/s, the quote 14.5 letters/s, "_" cursor blinking 6 on / 6 off). page = {"author","title","date","body","link"}. press = [{"headline","body"}] = generic clippings
    rising / sliding in over the portrait plate (bg), clipping k with the photo imgs[k]; profile = {"name","handle","joined","site",
    "followers","following"} = a printed profile page sliding in at a steep angle onto the felt (banner = bg, avatar = img; joined /
    site / counts left out = not printed)."""
    uid = ctx.uid("tds")
    kind = "profile" if profile else "press" if press else "page"
    surface = surface or {"profile": "felt", "press": "portrait" if _ok(bg) else "teal"}.get(kind, "teal")
    end = max(0.5, dur - 0.05)
    inner, js = [], []
    if kind == "profile" or surface == "felt":
        inner.append(_felt_frame())
    plane_extra = ""
    if kind == "page":
        page = dict(page or {})
        page.setdefault("author", "Author Name"); page.setdefault("title", "Title of the key document")
        page.setdefault("date", "Month 2026")
        page.setdefault("body", "The document the story turns on, set as it was published: a few sentences of its own text, line by line, "
                                "with the passage that matters underlined so the viewer can follow it. Every word here is a parameter.")
        if surface == "teal":
            inner.append('<i class="td-pan td-pan-a"></i><i class="td-pan td-pan-b"></i><i class="td-pan td-pan-c"></i><i class="td-pan td-pan-d"></i>')
        if title:
            inner.append(f'<div class="td-tw {uid}tw">{E(str(title).upper())}</div>')
        ph, n_title, n_body = _page_html(uid, page)
        inner.append(ph)
        q = dict(quote or {}) if quote else None
        # the quote lives on the stage plane, placed where the reference's sits (its pull-back measured frame by frame, v1 16.2-17.4 s:
        # at x0.67 the quote reads 80 px from x 49.8 %W, cap top 35.8 %H; source lines 55.6 px from x 48.8 %W, org word 65 px)
        if q:                                      # lines up to 1063 px of the plane (the reference's widest); the first one types
            ql = _wrap(str(q.get("text") or ""), "Montserrat-Bold.ttf", 120, 1063, -0.05)   # while the right half is still coming
            if ql and _tw(ql[0], "Montserrat-Bold.ttf", 120, -0.05) > 820:                  # into view: it must fit 820 px
                ql = _wrap(ql[0], "Montserrat-Bold.ttf", 120, 820, -0.05) + ql[1:]
            ql = ql[:3]
            inner.append('<div class="td-sq" style="left:1623px;top:311px">'
                         + "".join(f'<div>{_chars(x, f"{uid}qc {uid}q{k}")}<i class="td-qcur {uid}qk{k}"></i></div>' for k, x in enumerate(ql))
                         + '</div>')
            src = [x for x in (q.get("name"), q.get("role")) if x]
            inner.append('<div class="td-ssrc" style="left:1588.5px;top:680.4px">'
                         + "".join(f'<div>{_chars(x, uid + "sc")}</div>' for x in src) + '</div>')
            if q.get("org"):
                inner.append(f'<div class="td-sorg {uid}org" style="left:1741px;top:869px">{E(str(q["org"]).upper())}</div>')
        # ---- timing
        tw0 = t0 + 0.2
        rise = t0 + (1.46 if title else 0.25)
        if title:
            js.append(f'tl.fromTo("#{{E}} .{uid}tw",{{opacity:0,scale:1.28,color:"#8C8C86"}},{{opacity:.95,duration:{6 * FR:.3f},ease:"none"}},{tw0:.3f});'
                      f'tl.to("#{{E}} .{uid}tw",{{scale:1,duration:{20 * FR:.3f},ease:"power3.out"}},{tw0 + 6 * FR:.3f});'
                      f'tl.to("#{{E}} .{uid}tw",{{color:"{PEACH}",opacity:1,duration:{6 * FR:.3f},ease:"none"}},{tw0 + 6 * FR:.3f});')
        js.append(f'tl.set("#{{E}} .{uid}pg",{{opacity:0}},{t0:.3f});tl.set("#{{E}} .{uid}pg",{{opacity:1}},{rise:.3f});'
                  f'tl.fromTo("#{{E}} .{uid}pg",{{y:1240,rotation:-10}},{{y:0,rotation:-2.7,duration:{28 * FR:.3f},ease:"power2.out"}},{rise:.3f});')
        settled = rise + 28 * FR
        js.append(f'tl.fromTo("#{{E}} .{uid}au",{{opacity:0}},{{opacity:1,duration:{4 * FR:.3f},ease:"none"}},{rise + 17 * FR:.3f});')
        ty = settled - 6 * FR
        js.append(_type_js(f"#{{E}} .{uid}tc", ty, FR / 2))
        t_after = ty + sum(n_title) * FR / 2
        tl0 = ty                                   # one I-beam per title line, on while its line types
        for k, nk in enumerate(n_title):
            t1 = tl0 + nk * FR / 2
            js.append(f'tl.set("#{{E}} .{uid}ib{k}",{{opacity:1}},{tl0:.3f});tl.set("#{{E}} .{uid}ib{k}",{{opacity:0}},'
                      f'{(t1 if k < len(n_title) - 1 else t_after + 6 * FR):.3f});')
            tl0 = t1
        js.append(f'tl.fromTo("#{{E}} .{uid}dt",{{opacity:0}},{{opacity:1,duration:{3 * FR:.3f}}},{t_after:.3f});')
        js.append(f'tl.fromTo("#{{E}} .{uid}bl",{{opacity:0}},{{opacity:1,duration:.001,stagger:{2.75 * FR:.3f}}},{t_after + 3 * FR:.3f});')
        cs = max(settled + 1.0, t0 + 2.9)          # the pull-back starts 1 s after the page settles (reference: cut + 3.6 s)
        if cam and t0 + end - cs > 1.2:
            A = t0 + end - cs
            kc = min(1.0, A / 4.0)                 # a short shot plays the measured move faster: its 4-s state (the quote in frame) at the cut
            if q:
                js.append(_pull_js(f"#{{E}} .{uid}cam", cs, A, kc))
            else:                                  # no quote to bring in: the same zoom, a short truck that keeps the page central
                js.append(f'tl.fromTo("#{{E}} .{uid}cam",{{scale:1}},{{scale:{max(.8, 1 - .065 * A):.4f},duration:{A:.3f},ease:"none"}},{cs:.3f});'
                          f'tl.fromTo("#{{E}} .{uid}cam",{{x:0,y:0}},{{x:-190,y:-6,duration:{A:.3f},ease:"power2.out"}},{cs:.3f});')
            if q:
                qs = cs + 0.89 * kc                # the source lines type ~50 letters / s from 0.9 s into the move; the quote starts
                n_src = sum(len(x) for x in src)  # ~12 letters into the 2nd source line (cursor 2 frames before), 14.5 letters / s
                n1 = min(n_src, len(src[0]) + 12) if src else 0
                n_q = len("".join(ql))
                avail = max(0.8, t0 + end - 0.6 - qs)
                k = min(1.0, avail / (n1 / 50 + n_q / 14.5))
                js.append(_type_js(f"#{{E}} .{uid}sc", qs, 1 / 50 * k))
                q0 = qs + n1 / 50 * k
                js.append(_type_js(f"#{{E}} .{uid}qc", q0, 1 / 14.5 * k))
                qe = q0 + n_q / 14.5 * k
                if q.get("org"):                   # the organisation word fades in ~0.55 s after the source lines are done
                    js.append(f'tl.fromTo("#{{E}} .{uid}org",{{opacity:0}},{{opacity:1,duration:{3.5 * FR:.3f}}},{qs + (n_src / 50 + 0.55) * k:.3f});')
                a = q0                             # the "_" cursor rides each line while it types, then blinks 6 on / 6 off on the last
                for i, x in enumerate(ql):
                    b = a + len(x) / 14.5 * k
                    js.append(f'tl.set("#{{E}} .{uid}qk{i}",{{opacity:1}},{(a - 2 * FR if i == 0 else a):.3f});')
                    if i < len(ql) - 1:
                        js.append(f'tl.set("#{{E}} .{uid}qk{i}",{{opacity:0}},{b:.3f});')
                    a = b
                js.append(_blink_js(f"#{{E}} .{uid}qk{len(ql) - 1}", qe, t0 + end))
    elif kind == "press":
        inner.append(_press_html(ctx, uid, [c if isinstance(c, dict) else {"headline": c} for c in press], t0, end, imgs))
        n = min(3, len(press))
        js.append(f'tl.fromTo("#{{E}} .{uid}pr0",{{x:420,y:760,rotation:4}},{{x:0,y:0,rotation:-4,duration:{11 * FR:.3f},ease:"power2.out"}},{t0 + 0.2:.3f});')
        tt = t0 + 0.2 + 11 * FR
        for k in range(1, n):
            js.append(f'tl.fromTo("#{{E}} .{uid}pr{k}",{{x:1300,opacity:1}},{{x:0,duration:{10 * FR:.3f},ease:"power2.out"}},{tt + 0.45 * (k - 1):.3f});')
            tt2 = tt + 0.45 * (k - 1) + 10 * FR
        last = n - 1
        t_land = t0 + 0.2 + 11 * FR if n == 1 else tt + 0.45 * (n - 2) + 10 * FR
        js.append(f'tl.fromTo("#{{E}} .{uid}hl{last}",{{opacity:0}},{{opacity:1,duration:.001,stagger:{8 * FR / 3:.3f}}},{t_land:.3f});')
        js.append(f'tl.fromTo("#{{E}} .{uid}ph{last}",{{opacity:0}},{{opacity:1,duration:{3 * FR:.3f}}},{t_land + 8 * FR:.3f});')
        js.append(f'tl.fromTo("#{{E}} .{uid}cam",{{x:0,scale:1.08}},{{x:{-0.122 * W * end / 4:.0f},scale:{1.08 - .115 * end / 4:.3f},duration:{end:.3f},ease:"none"}},{t0:.3f});')
    else:   # profile print on the felt
        prof = dict(profile or {})
        banner = bg if _ok(bg) else img
        inner.append(_profile_html(ctx, uid, prof, banner, img if _ok(img) else banner, t0, end))
        s = t0 + 0.1
        js.append(f'tl.fromTo("#{{E}} .{uid}pf",{{y:760,rotationX:58,filter:"blur(9px)"}},{{y:0,rotationX:0,filter:"blur(0px)",duration:{20 * FR:.3f},ease:"power2.out"}},{s:.3f});')
        js.append(f'tl.fromTo("#{{E}} .{uid}cam",{{scale:1.49,y:-260}},{{scale:1,y:0,duration:{20 * FR:.3f},ease:"power2.out"}},{s:.3f});')
        sp = s + 39 * FR
        js.append(f'tl.to("#{{E}} .{uid}cam",{{scale:1.1,duration:{5 * FR:.3f},ease:"power2.out"}},{sp:.3f});')
        js.append(f'tl.to("#{{E}} .{uid}pfi",{{y:-300,duration:{20 * FR:.3f},ease:"power2.inOut"}},{sp + 8 * FR:.3f});')
        js.append(f'tl.to("#{{E}} .{uid}cam",{{scale:1.16,duration:{max(0.3, t0 + end - sp - 5 * FR):.3f},ease:"none"}},{sp + 5 * FR:.3f});')
    surf = _surface(ctx, surface, bg, t0, end)
    eid = ctx.clip(f'<div class="td-st"><div class="td-cam {uid}cam" style="perspective:1600px">{surf}{"".join(inner)}{plane_extra}</div>'
                   f'{_look(stage="teal" if surface == "teal" else True)}</div>', t0, end, 11)
    ctx.js.append("".join(js).replace("{E}", eid))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


# ============================================================ D5 stage cut-outs
def _cutout_full(src):
    """rembg mask of a photo at its own size (aligned with it) -> (rgba png, mask png, (w, h), trimmed rgba png, (tw, th)) cached;
    None when rembg fails"""
    key = hashlib.md5(f"{os.path.abspath(src)}|{os.path.getmtime(src)}".encode()).hexdigest()[:12]
    rgba, mask, trim = _cache(f"cut_{key}.png"), _cache(f"mask_{key}.png"), _cache(f"trim_{key}.png")
    if not (os.path.exists(rgba) and os.path.exists(mask) and os.path.exists(trim)):
        try:
            from PIL import Image
            try:
                import truststore; truststore.inject_into_ssl()
            except ImportError:
                pass
            from rembg import remove, new_session
            im = Image.open(src).convert("RGBA")
            home = os.path.join(os.path.expanduser("~"), ".u2net")
            best = os.path.join(home, "isnet-general-use.onnx")
            model = "isnet-general-use" if os.path.exists(best) and os.path.getsize(best) > 170_000_000 else "u2netp"
            out = remove(im, session=new_session(model))
            a = out.getchannel("A").point(lambda v: 0 if v < 110 else min(255, int((v - 110) * 255 / 120)))
            a = _largest(a)
            out.putalpha(a); out.save(rgba)
            Image.merge("RGBA", (a, a, a, a)).save(mask)
            bb = a.getbbox() or (0, 0, out.width, out.height)
            out.crop((max(0, bb[0] - 6), max(0, bb[1] - 6), min(out.width, bb[2] + 6), min(out.height, bb[3] + 6))).save(trim)
        except Exception as e:                     # noqa: BLE001 - a photo without a cut-out still shows as a print
            print(f"[teal_dossier] cut-out failed for {os.path.basename(src)}: {e}")
            return None
    from PIL import Image
    return rgba, mask, Image.open(rgba).size, trim, Image.open(trim).size


def _largest(a):
    """keep the largest blob of an alpha mask (one figure)"""
    import numpy as np, cv2
    from PIL import Image
    m = np.array(a)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 40).astype("uint8"), 8)
    if n <= 2:
        return a
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = np.where(lab == k, m, 0).astype("uint8")
    return Image.fromarray(m)


def _contour(mask_png, box, pos=(0.5, 0.3), grow=6, n=26):
    """the figure's outline in a print's own px (object-fit cover in box (w, h), object-position pos), grown by `grow` px, from the
    bottom-right UP round the head and down the left; cut where the print's edge cuts the figure -> [(x, y)]"""
    import numpy as np, cv2
    from PIL import Image
    m = np.array(Image.open(mask_png).convert("L"))
    sh, sw = m.shape
    bw, bh = box
    sc = max(bw / sw, bh / sh)
    ox, oy = (bw - sw * sc) * pos[0], (bh - sh * sc) * pos[1]
    m2 = cv2.resize(m, (max(1, int(sw * sc)), max(1, int(sh * sc))), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((int(bh) + 2, int(bw) + 2), "uint8")
    x0, y0 = int(round(ox)), int(round(oy))
    xs, ys = max(0, x0), max(0, y0)
    xe, ye = min(canvas.shape[1], x0 + m2.shape[1]), min(canvas.shape[0], y0 + m2.shape[0])
    canvas[ys:ye, xs:xe] = m2[ys - y0:ye - y0, xs - x0:xe - x0]
    canvas = cv2.dilate((canvas > 100).astype("uint8") * 255, np.ones((2 * grow + 1, 2 * grow + 1), "uint8"))
    cs, _ = cv2.findContours(canvas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return []
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    keep = [(x, y) for x, y in c if y < bh - 3 and 2 < x < bw - 2]
    if len(keep) < 8:
        return []
    pts = np.array(keep)
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area > 0:                                    # (image y down: positive = clockwise on screen) -> counter-clockwise
        pts = pts[::-1]
    start = int(np.argmax(pts[:, 0] + pts[:, 1] * 1.5))          # the bottom-right
    pts = np.roll(pts, -start, axis=0)
    jumps = np.where(np.hypot(*(np.diff(pts, axis=0).T)) > 12)[0]   # where the print's edge cut it: stop there
    if len(jumps):
        pts = pts[:jumps[0] + 1]
    d = np.concatenate([[0], np.cumsum(np.hypot(*(np.diff(pts, axis=0).T)))])
    if d[-1] < 40:
        return []
    at = np.linspace(0, d[-1], n)
    return [(float(np.interp(a, d, pts[:, 0])), float(np.interp(a, d, pts[:, 1]))) for a in at]


SCISSORS = ('<svg viewBox="-70 -32 150 64" width="{w}" height="{h}" style="overflow:visible">'
            '<g class="ba"><path d="M-6 -4 L70 -14 L80 -5 L0 9 Z" fill="#DADDE2" stroke="#6f747c" stroke-width="1.2"/>'
            '<path d="M-16 -7 L0 0" stroke="#B8201A" stroke-width="10" stroke-linecap="round"/>'
            '<ellipse cx="-36" cy="-12" rx="18" ry="14" fill="none" stroke="#B8201A" stroke-width="8.5"/></g>'
            '<g class="bb"><path d="M-6 4 L70 14 L80 5 L0 -9 Z" fill="#C5C9CF" stroke="#6f747c" stroke-width="1.2"/>'
            '<path d="M-16 7 L0 0" stroke="#B8201A" stroke-width="10" stroke-linecap="round"/>'
            '<ellipse cx="-36" cy="12" rx="18" ry="14" fill="none" stroke="#B8201A" stroke-width="8.5"/></g>'
            '<circle r="3.6" fill="#4a4d52"/></svg>')


def _hole_mask(mask_png, grow):
    """a print's mask with the figure cut out (the figure grown by `grow` px of the photo, a 1.2-px soft edge): the canvas shows
    through the hole -> cached RGBA png (alpha = keep)"""
    out = mask_png[:-4] + f"_hole{grow}.png"
    if not os.path.exists(out):
        import numpy as np, cv2
        from PIL import Image
        m = np.array(Image.open(mask_png).convert("L"))
        k = 2 * int(grow) + 1
        d = cv2.dilate((m > 100).astype("uint8") * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        a = 255 - cv2.GaussianBlur(d, (0, 0), 1.2)
        Image.merge("RGBA", [Image.fromarray(a)] * 4).save(out)
    return out

PROPS = ('<i class="td-prop td-ruler" style="left:1300px;top:808px;transform:rotate(-1.5deg)"></i>'
         '<i class="td-prop td-pencil" style="left:1440px;top:1032px;transform:rotate(-2deg)"></i>'
         '<i class="td-prop td-sharp" style="left:-8px;top:570px"></i>'
         '<i class="td-prop td-pen" style="left:1400px;top:-60px;transform:rotate(64deg)"></i>'
         '<i class="td-prop td-pen" style="left:1690px;top:-40px;transform:rotate(58deg)"></i>')


def teal_dossier_stage_cutout(ctx, t0, dur, imgs=None, bg=None, surface="sage", pops=None, drop=None, snap=True, dip=False):
    """THE DOSSIER STAGE, cut-outs: 2-3 photo prints tilted 2-4 deg on the sage canvas (pen, pencil, ruler, sharpener at the edges):
    imgs = the people (each cut out; the first that cuts out is the one the scissors trace), bg = the shot's own footage only fills a
    missing 3rd print, as a plain print (never cut - unless there is no img at all); everything on twos; red scissors travel the
    outline of the person in a print
    (13 drawings, a dashed cut line drawn behind them) after the opening wide (held up to 4.3 s under a slow pull-back x1.29 -> x1.0) -
    every cut print keeps a real hole (the canvas shows through) with a dashed outline; a sage card with a cardboard rim slides
    in, the cut-outs fly onto it (4-6 drawings each, the 3rd 0.6 s later), pops (imgs) pop in behind them one drawing each, a snap push
    x1.44 with -4.7 deg roll, then a slow push. drop = an object photo that slides in from the foreground big and blurred and settles
    in front of the card (9 drawings). surface "felt" = the card table instead."""
    uid = ctx.uid("tdc")
    end = max(0.6, dur - 0.05)
    src = [(x, True) for x in (imgs or []) if _ok(x)][:3]
    if _ok(bg) and len(src) < 3:                    # (a member's shot always has its own footage as bg: it never takes a person's
        src.append((bg, False))                     # place, and the scissors never trace what rembg finds in a hall or a crowd)
    prints, person = [], []
    for p, is_img in src:
        s = _still(p)
        if s and s not in prints:
            prints.append(s); person.append(is_img)
    prints, person = prints[:3], person[:3]
    if not prints:
        _maybe_dip(ctx, t0, dip)
        return None
    pbox = [(530, 10, 464, 490, 2.2), (986, 146, 854, 504, -1.6), (374, 470, 406, 486, -3.0)]
    if len(prints) == 2:
        pbox = [(430, 120, 600, 500, 2.2), (1080, 260, 760, 470, -2.0)]
    elif len(prints) == 1:
        pbox = [(560, 180, 800, 560, -2.0)]
    cuts = [_cutout_full(p) if (is_img or not any(person)) else None for p, is_img in zip(prints, person)]
    html, js = [], []
    tsel = lambda c: f"#{{E}} .{uid}{c}"
    img_st = "position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%"
    for k, (p, (x, y, w, h, rot)) in enumerate(zip(prints, pbox)):
        holed = ol = ""
        if cuts[k]:                                 # after the cut: the same photo with a real hole (the canvas shows through it),
            sw, sh_ = cuts[k][2]                    # cut ~6 px outside the figure, outlined by the dashed cut line (#D3DABF graded)
            hm = _rel(ctx, _hole_mask(cuts[k][1], max(2, int(round(6 / max(w / sw, h / sh_))))))
            holed = (f'<img class="{uid}ph{k}" src="{_rel(ctx, p)}" style="{img_st};opacity:0;-webkit-mask-image:url({hm});mask-image:url({hm});'
                     f'-webkit-mask-size:cover;mask-size:cover;-webkit-mask-position:50% 30%;mask-position:50% 30%;-webkit-mask-repeat:no-repeat;'
                     f'mask-repeat:no-repeat"/>')
            op_ = _contour(cuts[k][1], (w, h), n=60)
            if len(op_) > 3:
                ol = (f'<svg class="td-cutsvg {uid}ol{k}" style="opacity:0" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><polyline points="'
                      + " ".join(f"{px:.1f},{py:.1f}" for px, py in op_)
                      + '" fill="none" stroke="#fff" stroke-width="3.5" stroke-dasharray="8 7"/></svg>')
        html.append(f'<div class="td-print {uid}p{k}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg)">'
                    f'<img class="{uid}pf{k}" src="{_rel(ctx, p)}" style="{img_st}"/>{holed}{ol}'
                    f'<svg class="td-cutsvg {uid}cs{k}" viewBox="0 0 {w} {h}" width="{w}" height="{h}"></svg></div>')
    html.append(PROPS)
    # the composite card (wide-shot coordinates): 747 x 465, centred at (950, 470)
    cw, chh, cx, cy = 747, 465, 950 - 747 / 2, 470 - 465 / 2
    figs, pops_h = [], []
    good = [c for c in cuts if c]
    n_f = len(good[:3])
    centres = {1: (.5,), 2: (.36, .64), 3: (.25, .5, .75)}.get(n_f, ())
    for j, c in enumerate(good[:3]):                # the figures fill the card: head ~4 % under its top edge, a standing figure
        fw, fh = c[4]                               # trimmed at the card's foot (up to 30 % of it, v3 9.4-12.9 s), side by side,
        trim = max(0.0, min(1.0, (fh / max(1, fw) - 1.6) / 0.8)) * 0.30   # shoulders overlapping
        hh = (chh - 42) * 0.96 / (1 - trim)
        ww = fw * hh / fh
        if ww > (cw - 42) * 0.5:                    # a wide cut-out (a group): fit its width instead
            ww = (cw - 42) * 0.5; hh = fh * ww / fw; trim = max(0.0, 1 - (chh - 42) * 0.96 / hh)
        fx = (cw - 21 * 2) * centres[j] - ww / 2
        figs.append(f'<img class="td-fig {uid}fg{j}" src="{_rel(ctx, c[3])}" style="left:{fx:.0f}px;bottom:-{hh * trim:.0f}px;height:{hh:.0f}px"/>')
    for j, pimg in enumerate([x for x in (pops or []) if _ok(x)][:3]):
        pimg = _still(pimg)
        n = len([x for x in (pops or []) if _ok(x)][:3])
        pops_h.append(f'<img class="td-pop {uid}po{j}" src="{_rel(ctx, pimg)}" style="left:{j * 100 / n:.2f}%;width:{100 / n:.2f}%"/>')
    html.append(f'<div class="td-card {uid}card" style="left:{cx:.0f}px;top:{cy:.0f}px;width:{cw}px;height:{chh}px"><div class="td-card-in">'
                f'{"".join(pops_h)}{"".join(figs)}</div></div>')
    if _ok(drop):
        dc = _cutout_full(_still(drop))
        if dc:
            dw, dh = dc[4]
            hh = 420
            html.append(f'<img class="td-drop {uid}dr" src="{_rel(ctx, dc[3])}" style="left:{950 - dw * hh / dh / 2:.0f}px;top:{560:.0f}px;height:{hh}px"/>')
    # ---- timing (all on twos)
    t = t0
    wide = lambda s, rot=0.0, x=0.0, y=0.0: {"scale": round(s, 4), "rotation": round(rot, 3), "x": round(x, 1), "y": round(y, 1)}
    k_cut = next((k for k, c in enumerate(cuts) if c), None)
    # the opening wide holds the prints under a slow pull-back (x1.29 -> x1.0 over 4.3 s = -6.7 % / s, +0.6 deg/s roll, the content
    # drifting up 43 px/s), as long as the shot leaves room for the cut, the card and the snap push (5.6 s); then the hard cut in
    t_close = t0 + min(4.3, max(0.9, end - 5.6))
    t_back = t_close + (13 * 2 * FR + 0.12 if k_cut is not None else 0)
    js.append(_cam_js(tsel("cam"), [(a, wide(1.29 - 0.0674 * (a - t0), 0.6 * (a - t0), 0, -43.3 * (a - t0)))
                                    for a, p in _steps(t0, t_close - t0, lambda p: p) if a < t_close - 1e-3]))
    if k_cut is not None:
        x, y, w, h, rot = pbox[k_cut]
        pts = _contour(cuts[k_cut][1], (w, h), n=14)
        sc = min(2.2, 860 / h)
        ks = 2.0 / sc                              # the scissors read ~280 px long on screen at the close-up (loops ~70 px)
        pcx, pcy = x + w / 2, y + h / 2
        js.append(_cam_js(tsel("cam"), [(t_close, {"scale": round(sc, 3), "rotation": round(-rot, 2), "x": round((960 - pcx) * sc, 1),
                                                   "y": round((540 - pcy) * sc, 1)})]))
        if len(pts) > 3:
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
            svg = (f'<defs><mask id="{uid}mk{k_cut}" maskUnits="userSpaceOnUse"><polyline class="{uid}mp" points="{d}" fill="none" stroke="#fff" stroke-width="10" '
                   f'stroke-dasharray="{L:.0f} {L:.0f}" stroke-dashoffset="{L:.0f}"/></mask></defs>'
                   f'<polyline points="{d}" fill="none" stroke="#fff" stroke-width="{3.5 / sc:.2f}" stroke-dasharray="{8 / sc:.1f} {7 / sc:.1f}" '
                   f'mask="url(#{uid}mk{k_cut})"/>')
            html[k_cut] = html[k_cut].replace(f'<svg class="td-cutsvg {uid}cs{k_cut}" viewBox="0 0 {w} {h}" width="{w}" height="{h}"></svg>',
                                              f'<svg class="td-cutsvg {uid}cs{k_cut}" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{svg}</svg>'
                                              f'<div class="td-scis {uid}sc" style="width:{150 * ks:.1f}px;height:{64 * ks:.1f}px;transform-origin:{75 * ks:.1f}px {32 * ks:.1f}px">'
                                              f'{SCISSORS.replace("{w}", f"{150 * ks:.1f}").replace("{h}", f"{64 * ks:.1f}")}</div>')
            seg = [0.0]
            for i in range(len(pts) - 1):
                seg.append(seg[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
            js.append(f'tl.set("{tsel("sc")}",{{opacity:0}},{t0:.3f});tl.set("{tsel("sc")}",{{opacity:1}},{t_close:.3f});')
            for i in range(13):                    # (the first drawing on the cut: the scissors already at the figure's foot)
                a = t_close + (0.08 + i * 2 * FR if i else 0.0)
                fpos = i / 12 * (len(pts) - 1)
                j = min(len(pts) - 2, int(fpos))
                f = fpos - j
                px = pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f
                py = pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f
                ang = math.degrees(math.atan2(pts[j + 1][1] - pts[j][1], pts[j + 1][0] - pts[j][0]))
                drawn = seg[j] + (seg[j + 1] - seg[j]) * f
                op = 24 if i % 2 else 6                # the blades open ~50 deg / nearly close on alternate drawings
                js.append(f'tl.set("{tsel("sc")}",{{x:{px - 75 * ks:.1f},y:{py - 32 * ks:.1f},rotation:{ang:.1f}}},{a:.3f});'
                          f'tl.set("{tsel("sc")} .ba",{{rotation:{-op},svgOrigin:"0 0"}},{a:.3f});tl.set("{tsel("sc")} .bb",{{rotation:{op},svgOrigin:"0 0"}},{a:.3f});'
                          f'tl.set("{tsel("mp")}",{{attr:{{"stroke-dashoffset":{L - drawn:.1f}}}}},{a:.3f});')
            js.append(f'tl.set("{tsel("mp")}",{{attr:{{"stroke-dashoffset":0}}}},{t_back - 0.04:.3f});tl.set("{tsel("sc")}",{{opacity:0}},{t_back:.3f});')
    for k, c in enumerate(cuts):                    # back on the wide: every cut print shows its hole and its dashed outline
        if c:
            js.append(f'tl.set("{tsel("pf" + str(k))}",{{opacity:1}},{t0:.3f});tl.set("{tsel("pf" + str(k))}",{{opacity:0}},{t_back:.3f});'
                      f'tl.set("{tsel("ph" + str(k))}",{{opacity:0}},{t0:.3f});tl.set("{tsel("ph" + str(k))}",{{opacity:1}},{t_back:.3f});'
                      f'tl.set("{tsel("ol" + str(k))}",{{opacity:0}},{t0:.3f});tl.set("{tsel("ol" + str(k))}",{{opacity:1}},{t_back:.3f});')
    if k_cut is not None:                           # (the traced line hands over to the full outline)
        js.append(f'tl.set("{tsel("cs" + str(k_cut))}",{{opacity:1}},{t0:.3f});tl.set("{tsel("cs" + str(k_cut))}",{{opacity:0}},{t_back:.3f});')
    # the card slides in from the upper right (3 drawings), the figures fly in (5 drawings each), pops pop, snap push
    tc = t_back + 2 * FR
    js.append(_cam_js(tsel("cam"), [(t_back, wide(1.0))]))
    js.append(_cam_js(tsel("card"), [(a, {"x": round(700 * (1 - p), 1), "y": round(-520 * (1 - p), 1), "opacity": 1})
                                     for a, p in _steps(tc, 4 * FR, lambda p: _ease_out(p))]))
    js.append(f'tl.set("{tsel("card")}",{{opacity:0}},{t0:.3f});')
    t_f = tc + 6 * FR
    starts = [t_f, t_f + 2 * FR, t_f + 2 * FR + 0.6]
    for j in range(len(figs)):
        sx = -560 if j < 2 else 560
        js.append(f'tl.set("{tsel("fg" + str(j))}",{{opacity:0}},{t0:.3f});')
        js.append(_cam_js(tsel("fg" + str(j)), [(a, {"x": round(sx * (1 - p), 1), "opacity": 1})
                                                 for a, p in _steps(starts[j], 10 * FR, lambda p: _ease_out(p))]))
    t_last = starts[min(2, max(0, len(figs) - 1))] + 10 * FR
    for j in range(len(pops_h)):
        js.append(f'tl.set("{tsel("po" + str(j))}",{{opacity:0}},{t0:.3f});tl.set("{tsel("po" + str(j))}",{{opacity:1}},{t_last + 0.3 + j * 4 * FR:.3f});')
    t_snap = t_last + 0.3 + len(pops_h) * 4 * FR + 0.1
    ccx, ccy = 950, 470
    if _ok(drop) and "td-drop" in "".join(html):
        js.append(f'tl.set("{tsel("dr")}",{{opacity:0}},{t0:.3f});')
        js.append(_cam_js(tsel("dr"), [(a, {"x": round(420 * (1 - p), 1), "y": round(380 * (1 - p), 1), "scale": round(1.7 - .7 * p, 3),
                                            "filter": f"blur({12 * (1 - p):.1f}px)", "opacity": 1})
                                       for a, p in _steps(t_snap, 18 * FR, lambda p: _ease_out(p))]))
        t_snap += 20 * FR
    if snap and t0 + end - t_snap > 0.5:
        T = min(1.4, max(0.4, t0 + end - t_snap - 0.3))
        sc_e, rot_e = 1.44, -4.7
        keys = [(a, wide(1 + (sc_e - 1) * p, rot_e * p, (960 - ccx) * (1 + (sc_e - 1) * p) * p, (540 - ccy) * (1 + (sc_e - 1) * p) * p))
                for a, p in _steps(t_snap, T, _ease_io)]
        js.append(_cam_js(tsel("cam"), keys))
        a0 = t_snap + T
        keys = [(a, wide(sc_e * (1 + .02 * (a - a0)), rot_e, (960 - ccx) * sc_e * (1 + .02 * (a - a0)), (540 - ccy) * sc_e * (1 + .02 * (a - a0))))
                for a, p in _steps(a0, max(0.08, t0 + end - a0), lambda p: p)]
        js.append(_cam_js(tsel("cam"), keys))
    else:
        js.append(_cam_js(tsel("cam"), [(a, wide(1 + .02 * (a - t_back))) for a, p in _steps(t_back, max(0.08, t0 + end - t_back), lambda p: p)]))
    surf = _surface(ctx, "felt" if surface == "felt" else "sage")
    grade = "td-felt-s" if surface == "felt" else "td-sage-g"     # the objects take the stage look; the canvas is already graded
    eid = ctx.clip(f'<div class="td-st {grade}"><div class="td-cam {uid}cam"><div class="td-plane">{surf}{"".join(html)}</div></div>'
                   f'{_look(stage=True)}</div>', t0, end, 11)
    ctx.js.append("".join(js).replace("{E}", eid))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


# ============================================================ D6 stage portrait cards
def _card_html(ctx, uid, k, img, name, title, t0, dur):
    stars = "".join(STAR.format(c=CARD_RED) for _ in range(4))
    stars_c = "".join(STAR.format(c=CARD_TXT) for _ in range(4))
    ph = _pic(ctx, img, t0, dur, "inset:0;width:100%;height:100%", "td-felt-g", track=11, pos="50% 25%") if _ok(img) else ""
    back = (f'<div class="td-cb"><i class="td-cb-b"></i><div class="td-cb-st t">{stars}</div><div class="td-cb-st b">{stars}</div>'
            f'<div class="td-cb-em"><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="{CARD_NAVY}" stroke="{CARD_RED}" stroke-width="7"/>'
            f'<path d="M50 22 L57.6 41 L78 41.6 L62 54 L67.6 74 L50 62.4 L32.4 74 L38 54 L22 41.6 L42.4 41 Z" fill="{CARD_BACK}"/></svg></div></div>')
    face = (f'<div class="td-cf"><i class="td-cf-b"></i><div class="td-cf-st">{stars_c}</div><div class="td-cf-ph">{ph}</div>'
            + (f'<div class="td-cf-nm">{E(str(name).upper())}</div>' if str(name or "").strip() else "")
            + (f'<div class="td-cf-ti">{E(str(title).upper())}</div>' if str(title or "").strip() else "") + '</div>')
    return f'<div class="td-pc {uid}c{k}"><div class="td-pc-in {uid}ci{k}">{back}{face}</div></div>'


def teal_dossier_stage_cards(ctx, t0, dur, imgs=None, names=None, titles=None, bg=None, emblem="", dip=False):
    """THE DOSSIER STAGE, portrait cards: on the navy-teal felt (copper frame line, gold emblem + 3 stars a side) 2-4 cards are dealt
    one at a time from the lower right, big and motion-blurred, landing tilted (8-10 frames each) under a camera swoop; then a hard
    cut per card to a low oblique angle (shallow depth of field, dolly-in +10.5 %/s) where it flips on its vertical axis (9 frames)
    to its face: navy card, photo, NAME and TITLE in cream condensed caps. Card backs: cream, brick-red border, a generic emblem.
    names / titles = their names and roles, one card per name (a missing one stays blank - never a made-up label under a real face);
    imgs = their photos in the same order; bg (the shot's own footage) only fills a missing photo, as card 1 - so with one photo
    fewer than names, names[0] is the person the shot itself shows."""
    uid = ctx.uid("tdk")
    end = max(0.6, dur - 0.05)
    ims = [x for x in (imgs or []) if _ok(x)]
    names = [str(x) for x in (names or [])]
    if names:
        n = max(2, min(4, len(names)))
        ph = ims if len(ims) >= n or not _ok(bg) else [bg] + ims
    else:
        ph = ims or ([bg] if _ok(bg) else [])
        n = max(2, min(4, len(ph) or 3))
    names = (names + [""] * 4)[:n]
    titles = ([str(x) for x in (titles or [])] + [""] * 4)[:n]
    ph = ([_still(p) for p in ph] + [None] * 4)[:n]
    spots = {2: [(790, 550, -8), (1130, 545, 10)], 3: [(675, 558, -10), (1012, 543, 0), (1340, 540, 15)],
             4: [(560, 560, -10), (840, 545, -3), (1110, 548, 6), (1380, 540, 14)]}[n]
    cards = "".join(_card_html(ctx, uid, k, ph[k], names[k], titles[k], t0, end) for k in range(n))
    pos_css = "".join(f'.{uid}c{k}{{left:{x - 115}px;top:{y - 181.5}px;transform:rotate({r}deg)}}' for k, (x, y, r) in enumerate(spots))
    surf = _surface(ctx, "felt")
    eid = ctx.clip(f'<style>{pos_css}</style><div class="td-st"><div class="td-cam {uid}cam" style="perspective:1500px"><div class="td-plane3 {uid}pl">'
                   f'{surf}<i class="td-felt-off {uid}off"></i>{_felt_frame()}{cards}</div></div><i class="td-dof {uid}dof"></i>{_look(stage=True)}</div>',
                   t0, end, 11)
    q = lambda c: f"#{eid} .{uid}{c}"
    js = []
    A = min(1.64, end * 0.28)                     # shot A: the deal, shot level (the frame line stays flat), a slow push x0.913 ->
    js.append(f'tl.fromTo("{q("pl")}",{{scale:.913,rotation:0,x:0,y:2}},{{scale:1.021,rotation:0,x:0,y:2,duration:{A:.3f},ease:"none"}},{t0:.3f});')
    # x1.021 (+6.9 %/s), while the table light comes up (the felt from #0C1326 to its lit teal-blue in ~1 s; the cards are lit)
    js.append(f'tl.fromTo("{q("off")}",{{opacity:.74}},{{opacity:0,duration:{min(1.05, A):.3f},ease:"none"}},{t0:.3f});')
    for k in range(n):
        a = t0 + 0.1 + k * (A - 0.5) / max(1, n - 1)
        js.append(f'tl.fromTo("{q("c" + str(k))}",{{x:900,y:720,scale:1.7,rotation:40,filter:"blur(12px)",opacity:1}},'
                  f'{{x:0,y:0,scale:1,rotation:{spots[k][2]},filter:"blur(0px)",duration:{9 * FR:.3f},ease:"power2.out"}},{a:.3f});')
        js.append(f'tl.set("{q("c" + str(k))}",{{opacity:0}},{t0:.3f});')
    rest = end - A
    per = rest / n
    for k in range(n):
        s = t0 + A + k * per
        x, y, r = spots[k]
        sc = 1.95
        side = -1 if k % 2 else 1
        js.append(f'tl.set("{q("pl")}",{{scale:{sc},rotation:{-r * .6 + side * 3:.1f},x:{(960 - x) * sc:.0f},y:{(540 - y) * sc + 40:.0f},rotationX:24}},{s:.3f});')
        js.append(f'tl.to("{q("pl")}",{{scale:{sc * (1 + .105 * per):.3f},x:"+={side * 0.012 * W * per:.0f}",y:"+={0.03 * H * per:.0f}",'
                  f'duration:{per:.3f},ease:"none"}},{s:.3f});')
        fl = s + min(0.35, per * 0.25)
        js.append(f'tl.to("{q("ci" + str(k))}",{{rotationY:180,duration:{9 * FR:.3f},ease:"power2.inOut"}},{fl:.3f});')
    js.append(f'tl.set("{q("dof")}",{{opacity:1}},{t0 + A:.3f});tl.set("{q("dof")}",{{opacity:0}},{t0:.3f});')
    ctx.js.append("".join(js))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


# ============================================================ D7 social posts over a darkened duotone portrait
def _post_html(ctx, uid, name, handle, text, link, meta, stats, avatar, t0, dur, lines):
    av = _pic(ctx, avatar, t0, dur, "inset:0;width:100%;height:100%", track=13, pos="50% 22%") if _ok(avatar) else ""
    body = "".join(f'<div class="td-so-l {uid}bl">{E(x) if x else "&nbsp;"}</div>' for x in lines)
    lk = ""
    if link:                                        # the link card: the author's name in bold over the page title in regular serif
        lt = _wrap(link, "EBGaramond-400.ttf", 46, 520, max_lines=2)
        lk = (f'<div class="td-so-lk {uid}lk"><div class="td-so-lkt"><b>{E(name)}</b><br>{"<br>".join(E(x) for x in lt)}</div>'
              f'<span class="td-so-pill">{E(name)} &mdash; {E(str(link)[:40])}</span></div>')
    return (f'<div class="td-so-hd {uid}hd"><div class="td-so-av">{av}</div><div class="td-so-nm">{E(name)}<i></i></div>'
            f'<div class="td-so-hn">{E(handle)}</div><svg class="td-so-ic" viewBox="0 0 24 24"><path d="M5 4h14v16H5z" fill="none" stroke="#d8d2c4" stroke-width="2"/>'
            f'<path d="M8 9h8M8 13h8M8 17h5" stroke="#d8d2c4" stroke-width="2"/></svg></div>'
            f'<div class="td-so-box {uid}box"><div class="td-so-tx">{body}</div>{lk}</div>'
            + (f'<div class="td-so-meta {uid}mt"><span>{_chars(meta, uid + "mc")}</span><b>{E(stats)}</b></div>' if (meta or stats) else ""))


def teal_dossier_social(ctx, t0, dur, name="Account Name", handle="@handle", text="", link="", meta="", stats="", reply=None, bg=None,
                        img=None, img_b=None, side="right", tone="teal", dip=False):
    """a social post re-typed over a darkened DUOTONE portrait with heavy grain (bg = the poster's photo / footage: live for 6 frames,
    then it snaps to the teal-sepia map; tone "rose" = blue / rose): a 3-px outline line opens into the dark post box while the header
    fades in, the text types line by line and the box grows with it, the meta line types, the link card fades in, the card drifts
    up-left and settles (~1.8 s). meta = the post's "time · date · views" and stats = its "reposts  likes", exactly as shown on the
    post (left out = not drawn: never a made-up number on a real post). reply = {"name","role","text","translation","meta"}: the next
    portrait (img_b) slides up from below under the card (16 frames), the post folds into a reply box and the reply's small original
    text is typed over by the big translation (Inter Light 84 px, 24 letters/s, "_" cursor); its own meta line under it (left out =
    none). img = the poster's avatar (default: the portrait). Never the network's logo."""
    uid = ctx.uid("tdso")
    end = max(0.6, dur - 0.05)
    text = text or ("The post, re-typed word for word: its first paragraph here.\nA second paragraph, the way the account wrote it.")
    lines = []
    for para in str(text).split("\n"):
        lines += _wrap(para, "Inter.ttf", 21, 586) + [""]
    lines = lines[:-1][:16]
    plate = bg if _ok(bg) else img
    avatar = img if _ok(img) else (plate if plate and not _is_video(plate) else _still(plate) if plate else None)
    left = 705 if side == "right" else 420
    post = _post_html(ctx, uid, name, handle, text, link, meta, stats, avatar, t0, end, lines)
    plates = ""
    sh = -11.5 if side == "right" else 11.5           # the portrait sits on the side away from the card (x1.3, shifted)
    if _ok(plate):
        plates += (f'<div class="td-full {uid}live">{_pic(ctx, plate, t0, end, "inset:0;width:100%;height:100%", "td-grade", track=10)}</div>'
                   f'<div class="td-full {uid}duo"><div class="td-shift" style="transform:scale(1.3) translateX({sh}%)">'
                   f'{_pic(ctx, plate, t0, end, "inset:0;width:100%;height:100%", "td-duo-" + tone, track=10)}</div><i class="td-grh"></i></div>')
    nb = ""
    r = dict(reply or {}) if reply else None
    dg = lambda d: f'background:linear-gradient({d},rgba(5,7,20,.62) 10%,rgba(5,7,20,0) 62%)'
    if r and _ok(img_b):                            # the next portrait carries its own shade, on the side of the reply box (mirrored)
        nb = (f'<div class="td-full {uid}nx"><div class="td-shift" style="transform:scale(1.3) translateX({-sh}%)">'
              f'{_pic(ctx, img_b, t0, end, "inset:0;width:100%;height:100%", "td-duo-" + tone, track=10)}</div>'
              f'<i class="td-so-dark" style="{dg("90deg" if side == "right" else "270deg")}"></i><i class="td-grh"></i></div>')
    dark = f'<i class="td-so-dark {uid}dk" style="{dg("270deg" if side == "right" else "90deg")}"></i>'
    reply_h = ""
    if r:
        rleft = 425 if side == "right" else 885
        tr = str(r.get("translation") or r.get("text") or "")
        orig = str(r.get("text") or tr)
        reply_h = (f'<div class="td-sr {uid}rp" style="left:{rleft}px">'
                   f'<div class="td-sr-hd"><div class="td-sr-av">{_pic(ctx, _still(img_b) if _ok(img_b) else avatar, t0, end, "inset:0;width:100%;height:100%", track=13, pos="50% 22%") if (img_b or avatar) else ""}</div>'
                   f'<div class="td-sr-nm">{E(r.get("name") or "Second Account")}<i></i></div><div class="td-sr-ro">{E(r.get("role") or "Role, organisation")}</div></div>'
                   f'<div class="td-sr-box {uid}rb" style="height:{133 + (198 + len(lines) * 22.5) * 0.9 + 70:.0f}px"><div class="td-sr-ln"><span class="td-sr-old">{_chars(orig, uid + "oc")}</span>'
                   f'<span class="td-sr-new">{_chars(tr, uid + "nc")}<i class="td-sr-cur {uid}cu"></i></span></div>'
                   f'<div class="td-sr-ic">' + "".join(f'<i style="left:{40 + 128 * k}px"></i>' for k in range(5)) + '</div></div>'
                   + (f'<div class="td-sr-meta">{E(r["meta"])}</div>' if r.get("meta") else "") + '</div>')
    html = (f'<div class="td-st">{plates}{nb}{dark}{_look()}{reply_h}'
            f'<div class="td-so {uid}card" style="left:{left}px">{post}</div></div>')
    eid = ctx.clip(html, t0, end, 12)
    q = lambda c: f"#{eid} .{uid}{c}"
    js = []
    s = t0
    n_l = len(lines)
    h_text = 21 * 2 + n_l * 22.5
    h_body = h_text + (300 if link else 0)
    h0 = min(245.0, h_body)                         # the outline opens straight to ~245 px in 7 frames, then only grows (text, link card)
    js.append(f'tl.set("{q("duo")}",{{opacity:0}},{s:.3f});tl.set("{q("duo")}",{{opacity:1}},{s + 6 * FR:.3f});')
    js.append(f'tl.fromTo("{q("box")}",{{height:0}},{{height:{h0:.0f},duration:{7 * FR:.3f},ease:"power2.out"}},{s:.3f});')
    js.append(f'tl.fromTo("{q("card")}",{{x:150,y:70}},{{x:70,y:60,duration:{7 * FR:.3f},ease:"power2.out"}},{s:.3f});')
    js.append(f'tl.fromTo("{q("hd")}",{{opacity:0}},{{opacity:1,duration:{2 * FR:.3f}}},{s + 4 * FR:.3f});')
    js.append(f'tl.fromTo("{q("bl")}",{{opacity:0}},{{opacity:1,duration:.001,stagger:{1.5 * FR:.3f}}},{s + 13 * FR:.3f});')
    if h_text > h0:
        js.append(f'tl.fromTo("{q("box")}",{{height:{h0:.0f}}},{{height:{h_text:.0f},duration:{max(FR, n_l * 1.5 * FR):.3f},ease:"none",immediateRender:false}},'
                  f'{s + 13 * FR:.3f});')
    if meta:
        js.append(f'tl.set("{q("mc")}",{{opacity:0}},{s:.3f});tl.to("{q("mc")}",{{opacity:1,duration:.001,stagger:{11 * FR / max(1, len(meta)):.4f}}},{s + 14 * FR:.3f});')
    if stats:
        js.append(f'tl.fromTo("{q("mt")} b",{{opacity:0}},{{opacity:1,duration:{3 * FR:.3f}}},{s + 22 * FR:.3f});')
    if link:
        lt0 = s + max(26 * FR, 13 * FR + n_l * 1.5 * FR)
        js.append(f'tl.fromTo("{q("box")}",{{height:{max(h0, h_text):.0f}}},{{height:{h_body:.0f},duration:{4 * FR:.3f},ease:"power2.out",immediateRender:false}},'
                  f'{lt0:.3f});')
        js.append(f'tl.fromTo("{q("lk")}",{{opacity:0}},{{opacity:1,duration:{4 * FR:.3f}}},{lt0:.3f});')
    js.append(f'tl.to("{q("card")}",{{x:0,y:0,duration:{28 * FR:.3f},ease:"power2.out"}},{s + 16 * FR:.3f});')
    js.append(f'tl.fromTo("{q("duo")} .td-shift > *,{q("live")} > *",{{scale:1}},{{scale:{1 + .012 * end:.4f},duration:{end:.3f},ease:"none"}},{s:.3f});')
    if r:
        r0 = t0 + max(2.2, min(2.6, end * 0.36))
        if nb:                                      # (the first portrait's shade goes with it)
            js.append(f'tl.fromTo("{q("nx")}",{{yPercent:100}},{{yPercent:0,duration:{16 * FR:.3f},ease:"power2.out"}},{r0:.3f});'
                      f'tl.set("{q("nx")}",{{yPercent:100}},{t0:.3f});'
                      f'tl.fromTo("{q("dk")}",{{opacity:1}},{{opacity:0,duration:{16 * FR:.3f},ease:"power2.out"}},{r0:.3f});')
        rleft = 425 if side == "right" else 885
        js.append(f'tl.to("{q("card")}",{{x:{rleft + 33 - left},y:{385 - 201},scale:.9,transformOrigin:"0 0",duration:.3,ease:"power2.inOut"}},{r0 + .1:.3f});')
        if link:
            js.append(f'tl.to("{q("lk")}",{{opacity:0,height:0,marginTop:0,duration:.3,ease:"power2.in"}},{r0 + .1:.3f});'
                      f'tl.to("{q("box")}",{{height:{21 * 2 + n_l * 22.5:.0f},duration:.3,ease:"power2.in"}},{r0 + .1:.3f});')
        js.append(f'tl.fromTo("{q("rp")}",{{opacity:0}},{{opacity:1,duration:{6 * FR:.3f}}},{r0 + .25:.3f});')
        js.append(f'tl.fromTo("{q("rb")}",{{clipPath:"inset(20% 8% 30% 8%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.3,ease:"power2.out"}},{r0 + .25:.3f});')
        tr = str(r.get("translation") or r.get("text") or "")
        orig = str(r.get("text") or tr)
        o0 = r0 + 0.6
        js.append(_type_js(q("oc"), o0, 1 / 40))
        n0 = o0 + len(orig) / 40 + 0.35
        per = 1 / 24.0
        js.append(_type_js(q("nc"), n0, per))
        k_old = max(1, len(orig)) / max(1, len(tr))
        js.append(f'tl.to("{q("oc")}",{{opacity:0,duration:.001,stagger:{per / k_old:.4f}}},{n0:.3f});')
        js.append(f'tl.fromTo("{q("cu")}",{{opacity:0}},{{opacity:1,duration:.001}},{n0:.3f});' + _blink_js(q("cu"), n0 + len(tr) * per, t0 + end))
    ctx.js.append("".join(js))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


# ============================================================ D8 split panels
SPLIT_W = [(0.0, 10.0), (0.2, 12.4), (0.6, 16.2), (1.0, 18.2), (1.6, 21.2), (2.6, 26.2), (3.6, 29.1), (4.6, 32.0)]


def teal_dossier_split(ctx, t0, dur, layout="band", imgs=None, names=None, bg=None, exit="", dip=False):
    """2-3 footage panels on a dark board. layout "band": a full-bleed band on the speckled grey-teal board - 2 clips in a 50 %H band
    split at the centre, or (names = ["A", "B"]) 3 panels 40 / 20 / 40 %W in a 40 %H band: white name panels (our own type, never a
    logo) coming up grey -> white in 6 frames around the clip; it leaves on a warm amber glow rising from the bottom (10-11 frames).
    "overlap": two framed panels (6-px black strokes) on dark grunge, drifting -1.4 / +3.5 %/s; the left one grows to full frame in
    11 frames at the end. "strips": three full-height strips with 9-px black bars, the middle one widening 10 -> 32 %W (ease-out).
    imgs = the clips (bg = the shot's own footage is the first)."""
    uid = ctx.uid("tdp")
    end = max(0.5, dur - 0.05)
    ms = [p for p in ([bg] if _ok(bg) else []) + [x for x in (imgs or []) if _ok(x)]]
    ms = [p for i, p in enumerate(ms) if p not in ms[:i]]
    lay = str(layout or "band").lower()
    js, html = [], []
    q = lambda c: f"#{{E}} .{uid}{c}"
    P = lambda src, cls="td-grade", st="inset:0;width:100%;height:100%": _pic(ctx, src, t0, end, st, cls, track=11) if _ok(src) else ""
    if lay == "strips":
        a, b, c = (ms + ms + ms)[:3] if ms else (None, None, None)
        html.append(f'<div class="td-sp-s" style="left:0;width:864px">{P(a)}</div><div class="td-sp-s" style="left:1056px;width:864px">{P(c)}</div>'
                    f'<div class="td-sp-s td-sp-mid {uid}mid" style="left:653px;width:614px">{P(b)}</div>'
                    f'<i class="td-sp-bar {uid}bl" style="left:{960 - 96 - 9}px"></i><i class="td-sp-bar {uid}br" style="left:{960 + 96}px"></i>')
        segs = [(t, wv) for t, wv in SPLIT_W if t <= end + 0.6]
        for (ta, wa), (tb, wb) in zip(segs, segs[1:]):
            ia, ib = (614 - wa / 100 * W) / 2, (614 - wb / 100 * W) / 2
            js.append(f'tl.fromTo("{q("mid")}",{{clipPath:"inset(0px {ia:.1f}px 0px {ia:.1f}px)"}},{{clipPath:"inset(0px {ib:.1f}px 0px {ib:.1f}px)",'
                      f'duration:{tb - ta:.3f},ease:"none",immediateRender:false}},{t0 + ta:.3f});')
            js.append(f'tl.fromTo("{q("bl")}",{{x:{-(wa / 200 * W - 96):.1f}}},{{x:{-(wb / 200 * W - 96):.1f},duration:{tb - ta:.3f},ease:"none",immediateRender:false}},{t0 + ta:.3f});')
            js.append(f'tl.fromTo("{q("br")}",{{x:{wa / 200 * W - 96:.1f}}},{{x:{wb / 200 * W - 96:.1f},duration:{tb - ta:.3f},ease:"none",immediateRender:false}},{t0 + ta:.3f});')
        js.append(f'tl.set("{q("mid")}",{{clipPath:"inset(0px 211px 0px 211px)"}},{t0:.3f});')
        board = ""
    elif lay == "overlap":
        u, n = _tile(ctx, "grunge")
        board = f'<div class="td-board td-board-g"><i class="td-tile" style="background-image:url({u});background-size:{n}px {n}px"></i></div>'
        a, b = (ms + ms)[:2] if ms else (None, None)
        html.append(f'<div class="td-sp-o {uid}or" style="left:900px;top:159px;width:1100px;height:759px">{P(b)}</div>'
                    f'<div class="td-sp-o {uid}ol" style="left:-40px;top:110px;width:1018px;height:859px">{P(a)}</div>')
        js.append(f'tl.fromTo("{q("ol")} > *",{{scale:1}},{{scale:{1 - .014 * end:.4f},duration:{end:.3f},ease:"none"}},{t0:.3f});')
        js.append(f'tl.fromTo("{q("or")} > *",{{scale:1}},{{scale:{1 + .035 * end:.4f},duration:{end:.3f},ease:"none"}},{t0:.3f});')
        if (exit or "full") == "full" and end > 1.2:
            o = t0 + end - 16 * FR
            js.append(f'tl.to("{q("or")}",{{x:1150,duration:{5 * FR:.3f},ease:"power2.in"}},{o:.3f});')
            js.append(f'tl.to("{q("ol")}",{{left:0,top:0,width:{W},height:{H},borderWidth:0,duration:{11 * FR:.3f},ease:"power2.out"}},{o + 5 * FR:.3f});')
    else:
        u, n = _tile(ctx, "board")
        board = f'<div class="td-board td-board-d"><i class="td-tile" style="background-image:url({u});background-size:{n}px {n}px"></i></div>'
        nm = [x for x in (names or []) if str(x).strip()]
        if len(nm) >= 2 or len(ms) >= 3:
            y0, hh = 324, 430.5
            mid = ms[0] if ms else None
            sides = []
            for k, x0 in ((0, 0), (1, 1152)):
                if len(nm) > k:
                    sides.append(f'<div class="td-sp-name {uid}nm" style="left:{x0}px;top:{y0}px;width:768px;height:{hh}px"><span>{E(str(nm[k]).upper())}</span></div>')
                else:
                    src = ms[1 + k] if len(ms) > 1 + k else None
                    sides.append(f'<div class="td-sp-p" style="left:{x0}px;top:{y0}px;width:768px;height:{hh}px">{P(src)}</div>')
            html.append(sides[0] + f'<div class="td-sp-p" style="left:768px;top:{y0}px;width:384px;height:{hh}px">{P(mid)}</div>' + sides[1])
            js.append(f'tl.fromTo("{q("nm")}",{{filter:"brightness(.6)"}},{{filter:"brightness(1)",duration:{6 * FR:.3f},ease:"none"}},{t0:.3f});')
        else:
            y0, hh = 270, 538.5
            a, b = (ms + ms)[:2] if ms else (None, None)
            html.append(f'<div class="td-sp-p" style="left:0;top:{y0}px;width:960px;height:{hh}px">{P(a)}</div>'
                        f'<div class="td-sp-p" style="left:960px;top:{y0}px;width:960px;height:{hh}px">{P(b)}</div>')
        if (exit or "glow") == "glow" and end > 0.9:
            html.append(f'<i class="td-glow {uid}gl"></i>')
            js.append(f'tl.fromTo("{q("gl")}",{{opacity:0}},{{opacity:1,duration:{10.5 * FR:.3f},ease:"power1.in"}},{t0 + end - 10.5 * FR:.3f});')
    eid = ctx.clip(f'<div class="td-st">{board}{"".join(html)}{_look(stage=bool(board))}</div>', t0, end, 11)
    ctx.js.append("".join(js).replace("{E}", eid))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


# ============================================================ D9 dip to black / D10 focus-in / helper footage
def teal_dossier_dip(ctx, t0, dur, fade_out=12, black=1, fade_in=12, opening=False):
    """a dip to black on this shot's cut (a segment / topic change): linear fade-out 12 frames, 1 black frame, linear fade-in 12
    frames (~1 s); opening = the report's start (1 black frame + a 10-11 frame fade-up). The date stamp, lower third and subtitles
    stay on top of it."""
    return _dip(ctx, t0, float(fade_out), float(black), float(fade_in), opening=bool(opening))


FOCUS = [18, 18, 18, 15, 15, 15, 12, 12, 12, 12, 9, 9, 9, 7.5, 7.5, 6, 4.5, 4.5, 3, 2.3, 0]

def teal_dossier_focus(ctx, t0, dur, bg=None, sigma=18, dip=False):
    """a shot opens out of focus on a hard cut and snaps sharp: Gaussian blur sigma 18 px (27 for a bigger turn) -> 0 over 20 frames,
    near-linear (18, 18, 18, 15, 15, 15, 12 ... 3, 2.3, 0). bg = the shot's own footage."""
    if not _ok(bg):
        _maybe_dip(ctx, t0, dip)
        return None
    end = max(0.3, dur - 0.05)
    uid = ctx.uid("tdf")
    k = float(sigma or 18) / 18.0
    eid = ctx.clip(f'<div class="td-full"><div class="td-fw {uid}w">{_pic(ctx, bg, t0, end, "inset:0;width:100%;height:100%", "td-grade", track=10)}</div></div>'
                   f'{_look()}', t0, end, 10)
    ctx.js.append("".join(f'tl.set("#{eid} .{uid}w",{{filter:"blur({s * k:.2f}px)"}},{t0 + i * FR:.3f});' for i, s in enumerate(FOCUS)))
    _maybe_dip(ctx, t0, dip)                        # (after its own layers: the dip covers them; overlays come later)
    return eid


def _aspect(src):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
                             capture_output=True, text=True).stdout.strip().split(",")
        return float(out[0]) / float(out[1])
    except Exception:
        return 16 / 9


def teal_dossier_footage(ctx, t0, dur, bg=None, mode="grade", year="", aspect=None, push=None, dip=False):
    """HELPER (no device of its own): the grade every plain shot gets - strong elliptical vignette, crushed blacks, navy-teal shadows
    / cream highlights, 2-3 % grain. mode "archive" = greyscale (max luma ~216), pillarboxed at the clip's own aspect on black, with
    year = "YYYY" in the date stamp; "faded" = lifted blacks, low saturation (closing montage). push = %/s on a still (default 1)."""
    if not _ok(bg):
        _maybe_dip(ctx, t0, dip)
        return None
    end = max(0.3, dur - 0.05)
    uid = ctx.uid("tdh")
    md = str(mode or "grade").lower()
    cls = {"archive": "td-arch", "faded": "td-faded"}.get(md, "td-grade")
    st = "inset:0;width:100%;height:100%"
    if md == "archive":
        ar = float(aspect) if aspect else (_aspect(bg) if _is_video(bg) else 16 / 9)
        if ar < 1.7:
            w = H * ar
            st = f"left:{(W - w) / 2:.0f}px;top:0;width:{w:.0f}px;height:100%"
    eid = ctx.clip(f'<div class="td-full" style="background:#000"><div class="td-fw0 {uid}m" style="position:absolute;inset:0">'
                   f'{_pic(ctx, bg, t0, end, st, cls, track=8)}</div></div>{_look(grain=md != "archive")}', t0, end, 8)
    pv = (1.0 if not _is_video(bg) else 0.0) if push is None else float(push)
    if pv:
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}m",{{scale:1}},{{scale:{1 + pv / 100 * end:.4f},duration:{end:.3f},ease:"none"}},{t0:.3f});')
    _maybe_dip(ctx, t0, dip)
    if md == "archive" and year:
        teal_dossier_date(ctx, t0, dur, text=str(year), delay=(4 if dip else 2) * FR)
    return eid


TEMPLATES = [teal_dossier_date, teal_dossier_lower, teal_dossier_quote, teal_dossier_stage_doc, teal_dossier_stage_cutout,
             teal_dossier_stage_cards, teal_dossier_social, teal_dossier_split, teal_dossier_dip, teal_dossier_focus, teal_dossier_footage]

CSS = """
.clip.media{filter:__GRADE__;-webkit-mask-image:__VMASK__;mask-image:__VMASK__}
video.clip.media{transform:none!important}
.vig{background:none!important}
.vig::after{content:"";position:absolute;inset:0;background:url(__GR__) 0 0/336px 336px;mix-blend-mode:overlay;animation:tdgr 1s steps(25) infinite}
@keyframes tdgr{0%{background-position:0 0}100%{background-position:3125px 2275px}}
.dddip{position:absolute;inset:0;background:#000}
.td-grade{filter:__GRADE__}.td-arch{filter:__ARCH__}.td-faded{filter:__FADED__}
.td-sage-g .td-print,.td-sage-g .td-card,.td-sage-g .td-prop{filter:__SAGE__}.td-sage-g .td-drop{filter:__SAGE__ drop-shadow(12px 22px 18px rgba(0,0,0,.45))}
.td-felt-s .td-print,.td-felt-s .td-card,.td-felt-s .td-prop{filter:__FELT__}.td-felt-s .td-drop{filter:__FELT__ drop-shadow(12px 22px 18px rgba(0,0,0,.45))}
.td-felt-g{filter:__FELT__}.td-duo-teal{filter:__DUOT__}.td-duo-rose{filter:__DUOR__}
.td-vig,.td-vigs,.td-vigt,.td-gr,.td-grh,.td-black{position:absolute;inset:0;pointer-events:none}
.td-vig{background:__VIG__}.td-vigs{background:__VIGS__}.td-vigt{background:__VIGT__}
.td-gr{background:url(__GR__) 0 0/336px 336px;mix-blend-mode:overlay;animation:tdgr 1s steps(25) infinite}
.td-grh{background:url(__GRH__) 0 0/336px 336px;mix-blend-mode:overlay;animation:tdgr 1s steps(25) infinite}
.td-black{background:#000}
.td-defs{position:absolute;width:0;height:0;overflow:hidden}
.td-full{position:absolute;inset:0;overflow:hidden}
.td-st{position:absolute;inset:0;overflow:hidden;background:#000}
.td-cam{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:50% 50%}
.td-plane,.td-plane3{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:50% 50%}
.td-plane3{transform-style:preserve-3d}
.td-fw{position:absolute;inset:-60px}
/* D1 date stamp */
.td-date{position:absolute;left:72px;top:159px;height:35px}
.td-date-b{position:absolute;inset:0;background:linear-gradient(90deg,rgba(123,80,56,.88) 0,rgba(150,100,64,.88) 234px);transform-origin:50% 100%}
.td-date-b i{position:absolute;left:0;top:0;width:12px;height:28px;background:__COPPER__;clip-path:polygon(0 0,100% 0,0 100%);filter:blur(.4px)}
.td-date span{position:relative;display:block;padding:0 24px 0 27px;font:600 31.5px/35px 'TDM';letter-spacing:.03em;color:#fff;white-space:nowrap}
/* D2 lower third */
.td-lt-n{position:absolute;left:245px;top:915px;height:66px;padding:0 36.8px 0 26.5px;white-space:nowrap;
  clip-path:polygon(25.5px 0,100% 0,calc(100% - 25.5px) 100%,0 100%)}
.td-lt-n b{position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,255,255,0) 0%,rgba(255,255,255,.87) 100%);transform-origin:50% 100%}
.td-lt-n span{position:relative;display:block;padding-top:22.25px;font:800 37px/37px 'TDM';letter-spacing:-.06em;color:#000}
.td-lt-r{position:absolute;left:222.6px;top:982px;height:68px;padding:0 41.4px 0 34.4px;white-space:nowrap;
  clip-path:polygon(21px 0,100% 0,calc(100% - 31.7px) 100%,0 100%)}
.td-lt-r b{position:absolute;inset:0;background:linear-gradient(180deg,rgba(126,18,0,.72) 0%,rgba(79,6,0,.48) 56%,rgba(37,0,0,.43) 91%,rgba(37,0,0,0) 100%);transform-origin:50% 0}
.td-lt-r span{position:relative;display:block;margin-top:-1.5px;font:500 39px/39px 'TDM';letter-spacing:-.06em;color:#fff}
.td-lt-h{position:absolute;left:245px;top:980px;height:2px;background:#D9D9D9;transform-origin:50% 50%}
/* D3 quote subtitles */
.td-qs{position:absolute;font:600 45px/42px 'TDM';color:#fff;text-align:center;white-space:nowrap;opacity:0}
.td-qs-b{left:960px;bottom:187px;transform:translateX(-50%);padding:6.9px 16px 11.1px;background:rgba(0,0,0,.72)}
.td-qs-a{left:458px;width:1005px;bottom:233px}
.td-qpanel{position:absolute;left:458px;top:749px;width:1005px;height:234px;background:linear-gradient(180deg,rgba(18,12,17,.66) 0,rgba(18,12,17,.66) 189px,rgba(18,12,17,0) 234px)}
.td-wave{position:absolute;left:458px;top:874px;width:1005px;height:62px;
  -webkit-mask-image:linear-gradient(90deg,transparent 0,#000 45px,#000 960px,transparent 1005px);mask-image:linear-gradient(90deg,transparent 0,#000 45px,#000 960px,transparent 1005px);
  filter:__WAVES__}
.td-wave i{position:absolute;top:0;width:4px;height:62px;background:#E6E2CC;transform:scaleY(.05);transform-origin:50% 50%}
.td-qsrc{position:absolute;left:991px;top:953.25px;transform:translateX(-50%);font:900 30px/30px 'TDM';letter-spacing:.02em;color:#DADEC8;white-space:nowrap;
  filter:__RGBS__}
/* stages */
.td-surf{position:absolute;left:-1400px;top:-900px;width:4720px;height:2880px}
.td-tile{position:absolute;inset:0}
.td-surf-teal{background:radial-gradient(ellipse 980px 330px at 2550px 1660px,rgba(149,140,131,.55),rgba(149,140,131,0) 100%),
  linear-gradient(180deg,#121F23 0,#121F23 812px,#2F4E57 824px,#2F4E57 2050px,#22393F 2300px,#1B2E33 2600px,#152529 100%),#2F4E57}
.td-surf-felt{background:radial-gradient(ellipse 1500px 1000px at 2360px 1440px,#154D6A 0%,#0E3A52 30%,#0B2E44 60%,#0A1A2C 85%,#000005 100%)}
.td-felt-off{position:absolute;left:-1400px;top:-900px;width:4720px;height:2880px;background:#050816;opacity:0}
.td-surf-sage{background:radial-gradient(ellipse 1500px 900px at 2360px 1440px,#CFD2B2 0%,#BFC1A3 30%,#ADAF95 55%,#8F917B 80%,#4A4B3F 100%)}
.td-surf-port{overflow:hidden}.td-surf-port > *{position:absolute}
.td-pan{position:absolute}
.td-pan-a{left:-300px;top:-88px;width:2232px;height:1388px;background:rgba(62,98,106,.12)}
.td-pan-b{left:1932px;top:-600px;width:1700px;height:1072px;background:linear-gradient(180deg,rgba(8,19,25,.7) 0,rgba(8,19,25,.62) 48%,rgba(8,19,25,.42) 100%)}
.td-pan-c{left:1932px;top:472px;width:837px;height:1100px;background:linear-gradient(90deg,rgba(8,19,25,0) 0,rgba(8,19,25,.3) 100%)}
.td-pan-d{left:2769px;top:472px;width:900px;height:1100px;background:rgba(8,19,25,.38)}
.td-tw{position:absolute;left:0;width:1986px;top:424px;text-align:center;font:600 138px/138px 'TDM';letter-spacing:.13em;color:__PEACH__;white-space:nowrap;transform-origin:993px 70px}
/* the document page */
.td-pg{position:absolute;left:345px;top:63px;width:1155px;height:1165px;transform-origin:0 0;
  background:linear-gradient(90deg,rgba(0,0,0,0) 39%,rgba(0,0,0,.08) 57%,rgba(0,0,0,.21) 74%,rgba(0,0,0,.37) 91%,rgba(0,0,0,.45) 100%),
    linear-gradient(180deg,rgba(0,0,0,0) 0,rgba(0,0,0,0) 24.6%,rgba(0,0,0,0) 41.8%,rgba(0,0,0,.05) 59%,rgba(0,0,0,.25) 74%,
    rgba(0,0,0,.4) 85%,rgba(0,0,0,.5) 100%),radial-gradient(ellipse 900px 700px at 30% 35%,#EAEAC0 0%,#E8E8BA 60%,#E2E2B4 100%);
  box-shadow:6px 9px 30px rgba(0,0,0,.25),18px 26px 60px rgba(0,0,0,.35),48px 24px 130px rgba(0,0,0,.55)}
.td-pg-shade{position:absolute;inset:0;background:linear-gradient(100deg,rgba(255,255,240,.08) 0,rgba(0,0,0,0) 40%)}
.td-pg-gr{opacity:.9}
.td-pg-au{position:absolute;left:82px;top:16px;font:700 41px/50px 'TDG';color:__INK__}
.td-pg-tog{position:absolute;right:66px;top:34px;width:52px;height:26px;border-radius:13px;border:2.5px solid #2a2a26}
.td-pg-tog::after{content:"";position:absolute;left:4px;top:3.5px;width:16px;height:16px;border-radius:50%;background:#1d1d1a}
.td-pg-tt{position:absolute;left:82px;font:700 113px/117px 'TDG';color:__INK__;letter-spacing:-.005em;white-space:nowrap}
.td-pg-tt span{display:none}
.td-ibeam{display:inline-block;width:5px;height:96px;background:__INK__;vertical-align:-8px;margin-left:6px;opacity:0}
.td-pg-dt{position:absolute;left:82px;font:400 30px/40px 'TDG';color:#8D8A67}
.td-pg-bd{position:absolute;left:82px;width:991px;font:400 33px/54px 'TDG';color:#2A2418;white-space:nowrap}
.td-pg-bd u{text-decoration-thickness:2px;text-underline-offset:5px}
/* the stage quote (plane px: after the x0.68 pull-back it reads 84 / 58 px) */
.td-sq{position:absolute;width:1150px;font:700 120px/122.1px 'TDM';letter-spacing:-.05em;color:__CREAM__;white-space:nowrap}
.td-sq span,.td-ssrc span,.td-sr-ln span span{display:none}
.td-qcur{display:inline-block;width:74.3px;height:15px;background:__CREAM__;margin-left:4px;vertical-align:-6.4px;opacity:0}
.td-ssrc{position:absolute;font:300 82.9px/83.5px 'TDM';letter-spacing:-.04em;color:#E7E5CB;white-space:nowrap}
.td-sorg{position:absolute;font:600 97px/97px 'TDM';letter-spacing:.13em;color:__PEACH__;white-space:nowrap;opacity:0}
/* press clippings */
.td-pr{position:absolute;min-height:900px;padding:34px 40px;background:#E8E4C8;transform-origin:50% 0;box-shadow:6px 9px 30px rgba(0,0,0,.35)}
.td-pr-rule{display:block;height:5px;background:#151515;margin-bottom:18px}
.td-pr-hl{font:400 92px/88px 'TDA';color:#111;letter-spacing:-.01em}
.td-pr-ph{position:relative;height:300px;margin:22px 0 18px;overflow:hidden}
.td-pr-cols{columns:2;column-gap:30px;font:400 21px/30px 'TDG';color:#333;text-align:justify;max-height:330px;overflow:hidden}
.td-pr-cols p{margin:0}
/* profile print */
.td-pf{position:absolute;left:345px;top:76px;width:1229px;height:842px;background:#EAE6D2;overflow:hidden;transform-origin:50% 100%;
  box-shadow:6px 9px 30px rgba(0,0,0,.35)}
.td-pf-in{position:absolute;inset:0}
.td-pf-ban{position:absolute;left:0;top:0;width:100%;height:312px;overflow:hidden;background:#3a4a52}
.td-pf-av{position:absolute;left:40px;top:220px;width:184px;height:184px;border-radius:50%;overflow:hidden;border:7px solid #EAE6D2;background:#556}
.td-pf-more{position:absolute;right:46px;top:338px;width:62px;height:62px;border-radius:50%;border:2px solid #cfcab8;font:700 30px/52px 'TDI';color:#333;text-align:center;font-style:normal}
.td-pf-nm{position:absolute;left:44px;top:428px;font:700 44px/52px 'TDI';color:#141414}
.td-pf-nm i{display:inline-block;width:30px;height:30px;border-radius:50%;background:#9C4B3A;margin-left:12px;vertical-align:-4px}
.td-pf-hd{position:absolute;left:44px;top:484px;font:400 32px/40px 'TDI';color:#6d6d66}
.td-pf-jn{position:absolute;left:44px;top:552px;font:400 32px/40px 'TDI';color:#6d6d66}.td-pf-jn span{color:#2F5873}
.td-pf-ct{position:absolute;left:44px;top:614px;font:400 32px/40px 'TDI';color:#6d6d66}.td-pf-ct b{color:#141414;font-weight:700}
.td-pf-tabs{position:absolute;left:0;right:0;top:700px;display:flex;justify-content:space-around;font:600 28px/40px 'TDI';color:#8b8b84}
.td-pf-tabs .on{color:#222;border-bottom:5px solid #2F6E9E;padding:0 60px 14px}
.td-pf-post{position:absolute;left:44px;right:44px;top:800px;font:400 34px/46px 'TDI';color:#222}
/* felt frame + emblem */
.td-fframe{position:absolute;left:238px;top:144px;width:1425px;height:774px;border:4.5px solid __COPPERL__;box-shadow:0 0 6px rgba(168,118,72,.25)}
.td-femb{position:absolute;left:960px;top:918px;width:0;height:0}
.td-emb,.td-femb-img{position:absolute;left:-75px;top:-62px;width:150px;height:100px;background:radial-gradient(#0f2a3c 40%,rgba(15,42,60,0) 72%)}
.td-fstar{position:absolute;top:-9px;width:16px;height:16px}.td-fstar svg{width:100%;height:100%}
/* cut-outs */
.td-print{position:absolute;transform-origin:50% 50%;border:4px solid #E9E7D6;box-shadow:6px 9px 30px rgba(0,0,0,.25);overflow:visible}
.td-print > img{border:0}
.td-cutsvg{position:absolute;left:0;top:0;overflow:visible}
.td-scis{position:absolute;left:0;top:0}
.td-shift{position:absolute;inset:0;transform-origin:50% 30%}
.td-scis svg{position:absolute;left:0;top:0;filter:drop-shadow(3px 5px 4px rgba(0,0,0,.35))}
.td-scis .ba,.td-scis .bb{transform-origin:0 0}
.td-card{position:absolute;padding:21px;background:linear-gradient(180deg,#7D6550,#886952);box-shadow:0 0 0 3.5px rgba(20,16,10,.55),10px 14px 30px rgba(0,0,0,.35)}
.td-card-in{position:absolute;inset:21px;overflow:hidden;background:linear-gradient(180deg,#BCBFA0,#D3D6B4);box-shadow:inset 0 0 0 7.5px rgba(238,240,222,.75)}
.td-fig{position:absolute;filter:drop-shadow(0 0 9px rgba(0,0,0,.35))}
.td-pop{position:absolute;top:0;height:100%;object-fit:cover}
.td-drop{position:absolute;filter:drop-shadow(12px 22px 18px rgba(0,0,0,.45))}
.td-prop{position:absolute;display:block}
.td-ruler{width:640px;height:56px;background:linear-gradient(180deg,#111 0,#1c1c1c 100%);box-shadow:4px 7px 12px rgba(0,0,0,.4);
  background-image:repeating-linear-gradient(90deg,#d8d8d0 0 2px,transparent 2px 22px),linear-gradient(#141414,#141414);background-size:100% 14px,100% 100%;background-repeat:no-repeat}
.td-pencil{width:520px;height:26px;border-radius:3px;background:linear-gradient(180deg,#d9a464,#b57d43 60%,#9c6634);box-shadow:4px 7px 10px rgba(0,0,0,.35)}
.td-pencil::before{content:"";position:absolute;left:-46px;top:0;border-right:46px solid #e8c79a;border-top:13px solid transparent;border-bottom:13px solid transparent}
.td-sharp{width:120px;height:120px;border-radius:50%;background:radial-gradient(circle at 40% 35%,#d7d9dc,#8e9297 60%,#55595e);box-shadow:5px 8px 14px rgba(0,0,0,.4)}
.td-pen{width:300px;height:30px;border-radius:15px;background:linear-gradient(180deg,#2b2b2b,#0c0c0c);box-shadow:4px 7px 12px rgba(0,0,0,.45)}
/* portrait cards */
.td-pc{position:absolute;width:230px;height:363px;transform-origin:50% 50%;transform-style:preserve-3d}
.td-pc-in{position:absolute;inset:0;transform-style:preserve-3d}
.td-cb,.td-cf{position:absolute;inset:0;border-radius:9px;backface-visibility:hidden;-webkit-backface-visibility:hidden;overflow:hidden;
  box-shadow:3px 6px 14px rgba(0,0,0,.45)}
.td-cb{background:__CBACK__}
.td-cb-b{position:absolute;inset:14px;border:5px solid __CRED__;border-radius:5px}
.td-cb-st{position:absolute;left:0;right:0;height:9px;display:flex;justify-content:center;gap:3px}.td-cb-st svg{width:8px;height:8px}
.td-cb-st.t{top:4px}.td-cb-st.b{bottom:2px}
.td-cb-em{position:absolute;left:50%;top:50%;width:104px;height:104px;margin:-52px 0 0 -52px}
.td-cf{background:__CNAVY__;transform:rotateY(180deg)}
.td-cf-b{position:absolute;inset:9px;border:2.5px solid #B23A2E;border-radius:5px}
.td-cf-st{position:absolute;left:0;right:0;top:3px;display:flex;justify-content:center;gap:4px;padding:0 6px}.td-cf-st svg{width:11px;height:11px;background:__CNAVY__}
.td-cf-ph{position:absolute;left:10%;top:9%;width:80%;height:60%;overflow:hidden;background:#2c4660}
.td-cf-nm{position:absolute;left:0;right:0;top:73%;text-align:center;font:700 28.4px/30px 'TDO';color:__CTXT__;letter-spacing:.01em;white-space:nowrap}
.td-cf-ti{position:absolute;left:0;right:0;top:83.5%;text-align:center;font:700 18.5px/20px 'TDO';color:__CTXT__;white-space:nowrap}
.td-dof{position:absolute;inset:0;opacity:0;pointer-events:none;
  backdrop-filter:blur(5px);-webkit-backdrop-filter:blur(5px);
  -webkit-mask-image:linear-gradient(180deg,#000 0,rgba(0,0,0,0) 26%,rgba(0,0,0,0) 72%,#000 100%);mask-image:linear-gradient(180deg,#000 0,rgba(0,0,0,0) 26%,rgba(0,0,0,0) 72%,#000 100%)}
/* social posts */
.td-so-dark{position:absolute;inset:0}
.td-so{position:absolute;top:201px;width:633px;transform-origin:0 0}
.td-so-hd{position:relative;height:114px}
.td-so-av{position:absolute;left:9px;top:0;width:93px;height:93px;border-radius:50%;overflow:hidden;background:#1b2a30}
.td-so-nm{position:absolute;left:117px;top:12px;font:700 36px/44px 'TDI';letter-spacing:.05em;color:#EDE3C6;white-space:nowrap}
.td-so-nm i{display:inline-block;width:33px;height:33px;border-radius:50%;background:#4A6E72;margin-left:10px;vertical-align:-5px}
.td-so-hn{position:absolute;left:117px;top:56px;font:400 27px/34px 'TDI';color:#A39480;white-space:nowrap}
.td-so-ic{position:absolute;right:20px;top:20px;width:44px;height:44px}
.td-so-box{position:relative;background:rgba(8,5,16,.88);border:3px solid #625A5A;border-radius:6px;overflow:hidden;height:0}
.td-so-tx{padding:21px 21px 0}
.td-so-l{font:400 21px/22.5px 'TDI';color:#CEB7A9;white-space:nowrap}
.td-so-lk{position:relative;margin:16px 21px 0;height:262px;border-radius:9px;background:#E7E9BD;overflow:hidden}
.td-so-lkt{position:absolute;left:28px;top:34px;font:400 46px/50px 'TDG';color:#1A1A1A;white-space:nowrap}.td-so-lkt b{font-weight:700}
.td-so-pill{position:absolute;left:12px;bottom:12px;padding:3px 10px;background:#24221d;color:#E7E9BD;font:500 15px/20px 'TDI';border-radius:3px;white-space:nowrap}
.td-so-meta{position:relative;margin-top:12px;display:flex;justify-content:space-between;font:400 23px/30px 'TDI';color:#BFB4A4;white-space:nowrap}
.td-so-meta b{font-weight:600;color:#BFB4A4}
.td-so-meta span span{opacity:0}
.td-sr{position:absolute;top:102px;width:739px;transform:perspective(1400px) rotateY(1.2deg) rotateX(.6deg);opacity:0}
.td-sr-hd{position:relative;height:150px}
.td-sr-av{position:absolute;left:0;top:0;width:105px;height:105px;border-radius:50%;overflow:hidden;background:#1b2a30}
.td-sr-nm{position:absolute;left:133px;top:14px;font:700 42px/50px 'TDI';letter-spacing:.05em;color:#EDE3C6;white-space:nowrap}
.td-sr-nm i{display:inline-block;width:36px;height:36px;border-radius:50%;background:#4A6E72;margin-left:10px;vertical-align:-6px}
.td-sr-ro{position:absolute;left:133px;top:66px;font:400 38px/44px 'TDI';color:#CAC8B5;white-space:nowrap}
.td-sr-box{position:relative;height:760px;background:rgba(8,5,16,.88);border:3px solid #625A5A;border-radius:6px}
.td-sr-ln{position:absolute;left:30px;top:20px;height:100px;white-space:nowrap}
.td-sr-old{position:absolute;left:0;top:44px;font:400 30px/36px 'TDI';color:#CEB7A9}
.td-sr-new{position:absolute;left:0;top:0;font:300 84px/100px 'TDI';color:__CREAMT__}
.td-sr-cur{display:inline-block;width:45px;height:4.5px;background:__CREAMT__;margin-left:4px;vertical-align:-10px;opacity:0}
.td-sr-ic{position:absolute;left:0;right:0;bottom:22px;height:30px}
.td-sr-ic i{position:absolute;top:0;width:28px;height:28px;border:2.5px solid #8d877c;border-radius:6px}
.td-sr-meta{margin-top:12px;font:400 23px/30px 'TDI';color:#BFB4A4;white-space:nowrap}
/* split boards */
.td-board{position:absolute;inset:0}
.td-board-d{background:linear-gradient(180deg,#0F1415 0,#242B2E 18%,#293136 50%,#242B2E 82%,#161C1F 100%)}
.td-board-g{background:radial-gradient(ellipse 80% 80% at 50% 50%,#191A19 0%,#14110E 70%,#040100 100%)}
.td-sp-p,.td-sp-o,.td-sp-s,.td-sp-name{position:absolute;overflow:hidden}
.td-sp-s{top:0;height:1080px}
.td-sp-o{border:6px solid #000;box-sizing:border-box}
.td-sp-o > *{transform-origin:50% 50%}
.td-sp-bar{position:absolute;top:0;width:9px;height:1080px;background:#000}
.td-sp-name{background:linear-gradient(180deg,#ECF0F1 0,#E6E9EA 55%,#DEDEDE 100%);display:flex;align-items:center;justify-content:center}
.td-sp-name span{font:800 66px/66px 'TDM';letter-spacing:.1em;color:#121212;white-space:nowrap}
.td-glow{position:absolute;inset:0;mix-blend-mode:screen;background:linear-gradient(0deg,rgba(255,150,64,.5) 0,rgba(240,128,52,.22) 38%,rgba(200,100,40,0) 72%)}
"""
for _k, _v in {"__GRADE__": GRADE, "__ARCH__": ARCH, "__FADED__": FADED, "__SAGE__": SAGE_G, "__FELT__": FELT_G, "__DUOT__": DUO["teal"],
               "__DUOR__": DUO["rose"], "__RGBS__": RGBS, "__WAVES__": WAVES, "__VIGT__": VIG_T, "__VIGS__": VIG_S, "__VMASK__": VIG_MASK, "__VIG__": VIG, "__GRH__": GRAIN_H, "__GR__": GRAIN, "__COPPERL__": COPPER_LINE,
               "__COPPER__": COPPER_L, "__PEACH__": PEACH, "__CREAMT__": CREAM_T, "__CREAM__": CREAM, "__INK__": INK, "__CBACK__": CARD_BACK,
               "__CRED__": CARD_RED, "__CNAVY__": CARD_NAVY, "__CTXT__": CARD_TXT}.items():
    CSS = CSS.replace(_k, _v)

THEME = {"accent": COPPER_L, "hl_h": "100%",
         "faces": [("TDM", "Montserrat-Light.ttf", "300"), ("TDM", "Montserrat-Medium.ttf", "500"), ("TDM", "Montserrat-SemiBold.ttf", "600"),
                   ("TDM", "Montserrat-Bold.ttf", "700"), ("TDM", "Montserrat-ExtraBold.ttf", "800"), ("TDM", "Montserrat-Black.ttf", "900"),
                   ("TDI", "Inter.ttf", "100 900"), ("TDG", "EBGaramond-400.ttf", "400"), ("TDG", "EBGaramond-500.ttf", "500"),
                   ("TDG", "EBGaramond-700.ttf", "700"), ("TDO", "Oswald-Bold.ttf", "700"), ("TDA", "Anton-Regular.ttf", "400")],
         "css": CSS}

STYLE = {
    "name": "Teal Dossier",
    "niche": "news investigations and explainers: AI / tech, politics, geopolitics, business",
    "tagline": "Investigative news reports: dark teal-graded footage, copper date stamps, red lower thirds and a dossier stage of typed documents, cut-outs and portrait cards.",
    "description": "A dark, contrasty news-investigation report. Real footage cut every ~2 s under a strong vignette with crushed blacks, "
                   "navy-teal shadows and light grain; every dated sound bite gets a copper date stamp and a white / red name lower "
                   "third, quoted speakers get centred white subtitles. Between the footage the story is laid out on a dossier stage - "
                   "documents typing onto cream paper on teal, photos cut out with red scissors on a sage canvas, portrait cards flipped "
                   "on a felt table - plus social posts re-typed over darkened duotone portraits, split panels on a dark board and a "
                   "1-s dip to black at every new segment.",
    "templates": ["Date stamp", "Name lower third", "Quote subtitles", "Dossier document", "Dossier cut-outs", "Portrait cards",
                  "Social post + reply", "Split panels", "Dip to black", "Focus-in", "Graded / archive footage"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "1.5-3",
    "end_screen": False,   # its own ending: the planner's Outro rule (a montage of 0.8-1 s shots, then a hard cut) - never the
    #                        GTA UI end screen there (studio/plan_gemini.py own_no_end; the planner text stays as written)
    "planner": """STYLE: TEAL DOSSIER (news investigations and explainers: AI / tech, politics, geopolitics, business)
- Footage first: hard cuts every 1.5-3 s (the body's median ~2.3 s) of EXACTLY what each line names - news footage, speeches,
  interviews, the building / room / screen / crowd / document named. Footage plays as shot (no Ken Burns on video). Hook: 1.2-2.3 s
  cuts of strong footage, or open on a dossier stage; the first dossier stage within the first 30 s. Outro: a montage of 0.8-1 s
  shots, then a hard cut.
- The narration is NEVER captioned. Only a quoted speaker gets subtitles (teal_dossier_quote).
- Hard cuts everywhere; a 1-s dip to black at every segment / topic change (~2 per minute): {{"type":"teal_dossier_dip"}} on the
  first shot of the new segment, or "dip": true on that shot's template. Never dissolves, whips, flashes, glitches or zoom punches.
- Add "on_cut": true to every template below except teal_dossier_dip (they start on the shot's first frame).
- Social / split shots run 4-5 s each, the dossier stages 7-11 s (something new every 0.5-1.5 s inside); a sound bite holds 4.5-5 s under its
  date stamp + lower third. Per minute about: date 1.5, lower third 1, dip 2, split 0.7, social 0.7, each stage 0.5, quote 0.3,
  focus 0.3.
- Templates (shot "template"; bg defaults to the shot's own footage, "media:<shot id>" = another shot's footage or photo; imgs only
  hold what you list):
  {{"type":"teal_dossier_lower","name":"<Full Name>","role":"<role, organisation>","date":"<DD/MM/YYYY of the clip>","on_cut":true}} on the first shot of a named speaker's sound bite (interview, speech, TV clip) - the shot shows that person speaking
  {{"type":"teal_dossier_date","text":"<DD/MM/YYYY>","on_cut":true}} on the first shot of a dated clip with no named speaker (an event, a press conference)
  {{"type":"teal_dossier_quote","mode":"bite","lines":["<their words, translated, <=2 short lines>","<next sentence>"],"stamp":"<DD/MM/YYYY>","on_cut":true}} when the speaker on camera is quoted; "mode":"audio" with "source":"<SOURCE NAME>","date":"<D/MM/YYYY>" when their recorded voice plays over other footage of them
  {{"type":"teal_dossier_stage_doc","title":"<ONE WORD>","page":{{"author":"<who wrote it>","title":"<document title>","date":"<Month YYYY>","body":"<the document's own opening, 90-130 words: it fills the page>","link":"<words to underline>"}},"quote":{{"text":"<the key sentence in quotes>","name":"<who>","role":"<their role>","org":"<ORGANISATION>"}},"on_cut":true}} for the story's key document / essay / statement (8-9 s: the page types, then the camera pulls back while the quote types)
  {{"type":"teal_dossier_stage_doc","press":[{{"headline":"<HEADLINE>","body":"<one sentence>"}}],"imgs":["media:<photo id of clipping 1>",...],"bg":"media:<portrait shot id>","on_cut":true}} when the press reacts (generic clippings over a darkened portrait; clipping k shows imgs[k])
  {{"type":"teal_dossier_stage_doc","profile":{{"name":"<account name>","handle":"@<handle>","joined":"<Month YYYY as shown>","followers":"<as shown>","following":"<as shown>"}},"on_cut":true}} for a public figure's account page (printed on the felt table; bg = its banner photo; leave out joined / followers / following you do not know - they are not printed then)
  {{"type":"teal_dossier_social","name":"<account name>","handle":"@<handle>","text":"<the post, word for word>","link":"<linked page title>","meta":"<time · date · views exactly as shown>","stats":"<reposts  likes exactly as shown>","reply":{{"name":"<who replied>","role":"<their role>","text":"<the reply as written>","translation":"<the reply, translated / short>","meta":"<the reply's own time · date · views>"}},"img_b":"media:<photo of who replied>","on_cut":true}} for a post and a reply (bg = a portrait of the poster; leave out a meta / stats you do not know - nothing is drawn then) - 5-7 s
  {{"type":"teal_dossier_stage_cards","imgs":["media:<photo id>",...],"names":["<NAME>",...],"titles":["<TITLE>",...],"on_cut":true}} for a cast of 2-4 people (candidates, contenders, rivals): one photo per name, in the same order (with one photo fewer than names, card 1 shows the shot's own footage - so names[0] = the person that shot shows) - 6-9 s
  {{"type":"teal_dossier_stage_cutout","imgs":["media:<photo id>",...],"pops":["media:<id>"],"on_cut":true}} when people / things are brought together (a meeting, an alliance, a deal): 1-3 photos of the people (standing, half or full body - not face close-ups), cut out with scissors (the first one on camera) and assembled on one card; the shot's own footage only lies beside them as a plain print - 9-11 s ("drop":"media:<object photo>" adds an object in front)
  {{"type":"teal_dossier_split","layout":"band","imgs":["media:<id>"],"on_cut":true}} for two things at once (2 clips; "names":["<A>","<B>"] = name / footage / name); "layout":"overlap" = two framed panels; "layout":"strips" = three vertical strips, the middle one widening
  {{"type":"teal_dossier_focus","on_cut":true}} on the first shot after a turn (a war room, a memorial): it opens out of focus and snaps sharp
  {{"type":"teal_dossier_dip"}} on the first shot of a new segment
  {{"type":"teal_dossier_footage","mode":"archive","year":"<YYYY>","on_cut":true}} on archive / newsreel footage (greyscale, pillarboxed, year stamp); "mode":"faded" on the closing montage
- Real people's names, roles, quotes, handles and outlets only as parameters, exactly as reported; never a logo or a masthead.
""",
}


# ============================================================ preview reel (shareable media only: Pexels + public-domain archive, see demo_pack/CREDITS.md)
def _credits_md():
    p = os.path.join(HERE, "demo_pack", "credits.json")
    if not os.path.exists(p):
        return
    c = json.load(open(p, encoding="utf-8"))
    lines = ["# Preview reel credits (Teal Dossier)", "", "Every picture / clip in the preview reel, its source and licence:", ""]
    for f, m in sorted(c.items()):
        lines.append(f"- `{f}` - {m.get('file')} - {m.get('author') or m.get('credit') or 'unknown author'} - {m.get('license')} - {m.get('page')}"
                     + (f" (cut {m['cut'][0]:g}-{m['cut'][0] + m['cut'][1]:g} s)" if m.get("cut") else ""))
    lines += ["", "People are stock actors from staged shoots (no real public figure). Every name, role, handle, quote, post, number and "
                  "date in the reel is invented for it (a lab holding back its next model, a vote count, a summit) and follows no real "
                  "post, statement or date - except the archive film's year (1945, its real year).",
              "The stages (teal paper, felt table, sage canvas, props, scissors, portrait cards, emblem), the document, the post, the "
              "stamps and lower thirds are drawn by the template code (fonts: Montserrat, Inter, EB Garamond, Oswald, Anton - Google "
              "Fonts, OFL). No reference footage, text, music or logos."]
    open(os.path.join(HERE, "demo_pack", "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def demo(hf):
    """python -m app.reaper preview teal_dossier -> every template once (~59 s). The preview uses only shareable media (Pexels stock
    actors and b-roll, a public-domain 1945 newsreel for the archive shot): demo_pack/, sources and licences in demo_pack/CREDITS.md
    (written from demo_pack/credits.json on every run); no shot plays the same footage twice. demo_src/ (cuts of the references, local
    study only) is never read. Every text is invented for this reel and follows no real post, statement or date."""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    D = lambda f: os.path.join(HERE, "demo_pack", f)
    _credits_md()
    F = lambda t, d, src, **k: teal_dossier_footage(ctx, t, d + 0.05, bg=D(src), **k)   # (+0.05 like hf_build: no black frame at its cut)
    t = 0.0
    # 1. the report opens on the dossier stage: a title word, the document rises and types, the camera pulls back, the quote types
    teal_dossier_stage_doc(ctx, t, 8.4, title="COMPUTE", dip="open",
                           page={"author": "Name Surname", "title": "Why we are holding|our next model", "date": "March 2026",
                                 "body": "Our next model finished training this month. It is the most capable system we have built, and it "
                                         "will stay on our own servers for ninety days before anyone outside the company can use it. We want "
                                         "that time to learn what it can do before the rest of the world has to find out. The pause will cost "
                                         "us money, and it may cost us customers; we have decided that both are worth paying. We are not "
                                         "asking any lab to stop its work. We are asking for one simple rule the whole field can keep: no new "
                                         "frontier model reaches the public until it has spent ninety days with the people who built it. For "
                                         "years speed has been the only measure of success in this industry. It should not be the only one. "
                                         "The people who use these systems are not asking us to be first. They are asking us to be right, and "
                                         "that takes time.",
                                 "link": "stay on our own servers"},
                           quote={"text": '"Speed is not|a safety plan."', "name": "Name Surname", "role": "Chief executive", "org": "The Lab"})
    t += 8.4
    # 2. a dated sound bite: date stamp + lower third after a dip
    F(t, 5.2, "speaker.mp4")
    teal_dossier_lower(ctx, t, 5.25, name="Name Surname", role="Chief executive, AI lab", date="09/03/2026", dip=True); t += 5.2
    # 3. the post over a darkened duotone portrait, then a reply over the next portrait (the plates' rooms pulled down to near black)
    teal_dossier_social(ctx, t, 7.05, name="Name Surname", handle="@namesurname", bg=D("still_ceo.jpg"), img_b=D("still_speaker.jpg"),
                        text="Our next model is finished. It stays with us for ninety days before anyone outside the company can use it.\n"
                             "We are asking every lab to keep the same ninety days.",
                        link="Why we are holding our next model", meta="9:12 AM · 9 Mar 2026 · 412K views", stats="3.1K reposts   14K likes",
                        reply={"name": "Second Founder", "role": "Chief executive, chip start-up", "text": "Long overdue.",
                               "translation": "About time.", "meta": "10:47 AM · 9 Mar 2026 · 96K views"})
    t += 7.0
    F(t, 1.3, "racks.mp4"); t += 1.3
    # 4. two clips on the dark board (after a dip), warm glow out
    teal_dossier_split(ctx, t, 3.05, layout="band", imgs=[D("leader_band.mp4"), D("racks_band.mp4")], dip=True); t += 3.0
    F(t, 1.2, "capitol.mp4"); t += 1.2
    # 5. a quoted speaker's recorded words over footage of him (audio mode)
    teal_dossier_quote(ctx, t, 3.95, mode="audio", lines=["The count is not over yet.", "Every ballot|will be read."], source="Source",
                       date="21/05/2026", bg=D("candidate.mp4")); t += 3.9
    F(t, 1.2, "voters.mp4"); t += 1.2
    # 6. portrait cards dealt and flipped on the felt (three candidates of one campaign shoot; no card face appears elsewhere in the reel)
    teal_dossier_stage_cards(ctx, t, 7.05, imgs=[D("still_cand_a.jpg"), D("still_leader.jpg"), D("still_cand_c.jpg")],
                             names=["Candidate A", "Candidate B", "Candidate C"], titles=["State governor", "City mayor", "State senator"]); t += 7.0
    # 7. cut-outs on the sage canvas: the prints held wide, scissors, the composite card, a snap push (after a dip)
    teal_dossier_stage_cutout(ctx, t, 10.05, imgs=[D("still_walk.jpg"), D("still_hall.jpg"), D("still_door.jpg")],
                              pops=[D("still_capitol.jpg")], dip=True); t += 10.0
    # 8. focus-in on a hard cut, the late-night typing beat (a lit screen), then archive with a year stamp
    teal_dossier_focus(ctx, t, 1.05, bg=D("warroom.mp4")); t += 1.0
    F(t, 0.8, "typing.mp4"); t += 0.8
    F(t, 1.9, "archive.mp4", mode="archive", year="1945", aspect=1.215); t += 1.9
    # 9. a dip to black into a sound bite with subtitles (bite mode)
    F(t, 3.3, "leader.mp4")
    teal_dossier_dip(ctx, t, 1.0)
    teal_dossier_quote(ctx, t, 3.35, mode="bite", lines=["We came to talk,|not to sign.", "Not today."], stamp="07/06/2026"); t += 3.3
    # 10. three strips, the middle one widening (later slices of the takes, the speaker re-centred: no footage plays twice)
    teal_dossier_split(ctx, t, 3.05, layout="strips", imgs=[D("leader_strip.mp4"), D("speaker_strip.mp4"), D("racks_strip.mp4")]); t += 3.0
    F(t, 1.2, "capitol_end.mp4"); t += 1.2
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
