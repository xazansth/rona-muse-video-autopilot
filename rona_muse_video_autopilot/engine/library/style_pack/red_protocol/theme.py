"""Red Protocol - a Video Reaper style for the built-in catalog (user_styles/red_protocol/theme.py, stays on this computer).
Rebuilt by Claude from three videos of an AI / future documentary channel (research/BREAKDOWN.md + research/devices.json): its
b-roll grammar around the host - never the host, his face, voice, music or CG renders.
Every template: def red_protocol_<what>(ctx, t0, dur, **params) -> HTML on ctx (ctx.clip / ctx.media) + GSAP lines on ctx.js.
Plans use it as shot["template"] = {"type": "red_protocol_<what>", ...}; bg / src / img default to the shot's own footage (hf_build).

The look (v1 decides): every shot inside a 2.39:1 cinema band (1920 x 804 at y 138, 138 px pure-black bars), a dark "AI thriller"
grade - crushed blacks, indigo shadows, rosy highlights (paper white renders #FDF3F3), footage at saturate(.78), no grain - and a circular
vignette (x0.49 at the band corner). The tint, the vignette and the bars are THEME css over the whole page (#root::after = one
multiply layer), so plain footage, pages, cards and the red world share them, as in the reference; footage alone is screened over
an indigo #06050F (its crushed blacks / shadows turn indigo, pages stay neutral) and desaturated. Footage keeps its own camera move
(the renderer's punch-ins are switched off), stills push 0.55 %/s; hard cuts.
Palette: the red world #050001 -> #350507 -> #B60A0C -> glow #E98580 -> hot #FCACA5; display reds #E10A1A / #CE1B0F / #CB0012;
marker #B8322A (multiply, light pages) / #D81736 (dark pages); chapter ring #AA021A + #DF7267.
Type: Squada One (names, dates, the counter, chapter titles - zeros get a short inner slash), Montserrat, Inter, Poppins,
Source Serif 4, PT Serif, DM Sans, Outfit (all free Google fonts in library/fonts).

Layering: the renderer stacks clips in DOM order (data-track-index does not lift a clip) - hf_build puts every shot's footage first,
then the templates, so a template is always over its footage; inside a template the order of ctx.clip calls decides. The grade
sits above everything (#root::after z 97). Because the band + grade are page-wide THEME css, another style that borrows a Red
Protocol template brings them along (they are the look).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, random, re

ID = "red_protocol"
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = next((p for p in (os.path.join(HERE, "..", "..", "library", "fonts"), os.path.join(HERE, "..", "..", "..", "library", "fonts"))
              if os.path.isdir(p)), "")      # user_styles/<id>/ or library/style_pack/<id>/
W, H, FPS = 1920, 1080, 30.0
BT, BB = 138, 942                            # the 2.39 band (1920 x 804): everything that matters sits between these
# ---- theme tokens (research/BREAKDOWN.md "palette")
CG_BG, CG_BG2, CG_DEEP, CG_RED, CG_GLOW, CG_HOT = "#050001", "#120202", "#350507", "#B60A0C", "#E98580", "#FCACA5"
RED_DATE, RED_TITLE, RED_COUNT = "#E10A1A", "#CE1B0F", "#CB0012"
MARK_LIGHT, MARK_DARK = "#B8322A", "#D81736"
RING_CORE, RING_GLOW = "#AA021A", "#DF7267"
NAME_C, ROLE_C, CHAP_T, CHAP_N = "#FDFBFC", "#D8CDCC", "#FDF2FA", "#F8F3F9"   # chapter title / name (the card sits above the grade: as v3 renders them)
POST_FILL, CAPTION_C = "rgba(4,8,18,.62)", "#EEB4A1"
POST_X = 782                                 # the post card's left edge (v1: 780 at 0.9 s in, 760 at 8.4 s as it scales)
PAGE_INK, PAGE_BODY, PAGE_GREY = "#383A4C", "#5A464B", "#9C9197"   # light page: headline / body / meta (render #363546 / #553F44)
DARK_PAGES = {"dark": "#0F1626", "dark2": "#191925", "dark3": "#1F1E21"}
COUNT_COLS = [(8, "#E9B0B8"), (10, "#EDA0AC"), (12, "#E98594"), (14, "#E46579"), (16, "#DC445C"), (18, "#D72944"), (20, "#D31533"),
              (22, "#D00726"), (24, "#CF001D"), (29, "#CB0012")]           # the counter's colour, frame by frame (v3_w3@6.53)
# ---- fonts: file, hhea ascent / descent, cap height (em) - for line placement and Python-side wrapping
FM = {"squada": ("SquadaOne-Regular.ttf", .861, .196, .647), "mont": ("Montserrat-Regular.ttf", .968, .251, .700),
      "monti": ("Montserrat-Italic-VF.ttf", .968, .251, .700), "inter": ("Inter.ttf", .969, .241, .728),
      "interi": ("Inter-MediumItalic.ttf", .969, .241, .728), "pop7": ("Poppins-Bold.ttf", 1.05, .35, .705),
      "pop6": ("Poppins-SemiBold.ttf", 1.05, .35, .701), "ss7": ("SourceSerif4-700.ttf", 1.036, .335, .670),
      "ss6": ("SourceSerif4-600.ttf", 1.036, .335, .670),
      "ss4": ("SourceSerif4-400.ttf", 1.036, .335, .670), "pt": ("PTSerif-Regular.ttf", 1.039, .286, .700),
      "dm": ("DMSans.ttf", .992, .31, .700), "out": ("Outfit.ttf", 1.0, .26, .676)}
FAM = {"squada": "RPsq", "mont": "RPmo", "monti": "RPmi", "inter": "RPin", "interi": "RPii", "pop7": "RPpo", "pop6": "RPpo",
       "ss7": "RPss", "ss6": "RPss", "ss4": "RPss", "pt": "RPpt", "dm": "RPdm", "out": "RPou"}
WGT = {"pop7": 700, "pop6": 600, "ss7": 700, "ss6": 600, "ss4": 400}


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _cache(name):
    d = os.path.join(HERE, "cache"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def _is_video(src):
    return str(src).lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".mkv"))


def _is_image(src):
    return str(src).lower().endswith((".jpg", ".jpeg", ".png", ".webp"))


def _ok(src):
    return isinstance(src, str) and bool(src) and os.path.exists(src)


def _f(n):
    """frames -> seconds (30 fps)"""
    return n / FPS


def _seed(*parts):
    return int(hashlib.md5("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:8], 16)


# ============================================================ text measuring (Python-side wrapping: strokes need known lines)
_PF = {}


def _pf(key, size, wght=None):
    from PIL import ImageFont
    k = (key, int(round(size)), wght)
    if k not in _PF:
        f = ImageFont.truetype(os.path.join(FONTS, FM[key][0]), max(6, int(round(size))))
        try:
            axes = f.get_variation_axes()
            vals = []
            for a in axes:
                nm = (a.get("name") or b"").decode("latin-1", "ignore").lower() if isinstance(a.get("name"), bytes) else str(a.get("name") or "").lower()
                if "optical" in nm:
                    vals.append(max(a["minimum"], min(a["maximum"], size)))
                elif "weight" in nm:
                    vals.append(max(a["minimum"], min(a["maximum"], wght or WGT.get(key) or a["default"])))
                else:
                    vals.append(a["default"])
            f.set_variation_by_axes(vals)
        except Exception:
            pass
        _PF[k] = f
    return _PF[k]


def _tw(text, key, size, wght=None, ls=0.0):
    """width in px of `text` (letter-spacing ls in em)"""
    try:
        w = _pf(key, size, wght).getlength(str(text)) * size / max(6, int(round(size)))
    except Exception:
        w = len(str(text)) * size * .55
    return w + ls * size * len(str(text))


def _wrap(words, key, size, maxw, wght=None, ls=0.0):
    """word list -> lines (lists of word indexes) that fit maxw"""
    lines, cur = [], []
    for i, w in enumerate(words):
        t = " ".join([words[j] for j in cur] + [w])
        if cur and _tw(t, key, size, wght, ls) > maxw:
            lines.append(cur); cur = [i]
        else:
            cur.append(i)
    if cur:
        lines.append(cur)
    return lines


def _base_off(key, size, lh):
    """px from a line box's top to its baseline (line-height lh px)"""
    _, asc, desc, _c = FM[key]
    return (lh - (asc + desc) * size) / 2 + asc * size


def _cap(key, size):
    return FM[key][3] * size


def _font_css(key, size, wght=None, ls=0.0, lh=None):
    w = wght or WGT.get(key) or 400
    return (f"font-family:'{FAM[key]}';font-weight:{w};font-size:{size:.1f}px;letter-spacing:{ls:g}em;"
            f"line-height:{(lh or size):.1f}px")


def _norm(w):
    return re.sub(r"[^\w%$€£]+", "", str(w).lower())


# Squada One's own glyphs that differ from the reference face: the 0 gets a short inner slash (rpz), the 1 a flag at its cap top
# (rp1 - Squada's is a bare stem that reads as I), the colon two squares (rpk - Squada's dots are round)
SQ_CLS = {"0": "rpz", "1": "rp1", ":": "rpk"}


def _chars(text, cls="rp-c", zero=True):
    """letters as spans grouped per word (type-on effects that still wrap); zero=True (Squada text): 0 / 1 / : drawn like the
    reference's (SQ_CLS)"""
    out = []
    for w in str(text).split(" "):
        cs = "".join(f'<span class="{cls}{(" " + SQ_CLS[c]) if (zero and c in SQ_CLS) else ""}">{E(c)}</span>' for c in w)
        out.append(f'<span class="rp-w">{cs}</span>')
    return '<span class="rp-sp"> </span>'.join(out)


def _zeros(text):
    """'2025' -> HTML with the reference's slashed zeros, flagged ones and square colons (Squada's own have none)"""
    return "".join(f'<span class="{SQ_CLS[c]}">{E(c)}</span>' if c in SQ_CLS else E(c) for c in str(text))


# ============================================================ footage (the helper's base) + pictures inside templates
def _pic(ctx, src, t0, dur, track, style, cls="", pid=None, start=0.0):
    """a picture inside a template: a video is its own timed clip element (the renderer needs that), a still an <img>"""
    rel = ctx.media(src)
    pid = pid or ctx.uid("rp")
    if _is_video(src):
        return (f'<video id="{pid}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}" style="{style}"></video>')
    return f'<img id="{pid}" class="{cls}" src="{rel}" style="{style}"/>'


def _foot(ctx, src, t0, dur, track=4, push=None, scan=False, fit="cover", start=0.0, flt="", dim=None, origin="50% 50%"):
    """full-frame footage / still graded like the reference (saturate .78; the band, tint and vignette come from THEME css).
    push in % per second: None = 0.55 for a still, 0 for a video (its own camera move only)"""
    pid = ctx.uid("rf")
    if push is None:
        push = 0.0 if _is_video(src) else 0.55
    if fit == "contain":                     # 4:3 archive: pillarboxed with black inside the band, never stretched
        st = f"position:absolute;left:0;top:{BT}px;width:{W}px;height:{BB - BT}px;object-fit:contain;transform-origin:{origin}"
    else:
        st = f"position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover;transform-origin:{origin}"
    f = "saturate(.78)" + (f" {flt}" if flt else "") + (f" brightness({dim})" if dim not in (None, 1, 1.0) else "")
    st += f";filter:{f}"
    pic = _pic(ctx, src, t0, dur, track + 1, st, "rp-g", pid, start)
    sc = '<i class="rp-scan"></i>' if scan else ""
    eid = ctx.clip(f'<div class="rp-ft">{pic}{sc}</div>', t0, dur, track)
    if push:
        ctx.js.append(f'tl.fromTo("#{pid}",{{scale:1}},{{scale:{1 + push / 100.0 * dur:.5f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    return eid, pid


def _camera(ctx, sel, t0, dur, push=0.28, origin="50% 50%"):
    """linear centred push in % per second (the reference's pages / documents)"""
    if push:
        ctx.js.append(f'tl.fromTo("{sel}",{{scale:1}},{{scale:{1 + push / 100.0 * dur:.5f},duration:{dur:.3f},ease:"none",'
                      f'transformOrigin:"{origin}"}},{t0:.3f});')


# ============================================================ the marker stroke (a dry-brush paint stroke, cached PNG)
def _stroke_png(w, h, tail, end, color, seed):
    """RGBA dry-brush stroke: a solid body with smooth wavy top / bottom edges (+-3.4 px, no fine jitter, no dry rows - the
    reference's body is solid), a tapered frayed tail on the LEFT (`tail` px) and a rough bristly right end (`end` px); w / h
    include them (+ 5 px of rough margin top and bottom)"""
    from PIL import Image
    import numpy as np
    w, h, tail, end = int(max(20, w)), int(max(10, h)), int(max(4, tail)), int(max(4, end))
    out = _cache(f"mk_{hashlib.md5(f'mk6|{w}|{h}|{tail}|{end}|{color}|{seed}'.encode()).hexdigest()[:14]}.png")
    if os.path.exists(out):
        return out
    rs = np.random.RandomState(seed % (2 ** 31))
    m = 5                                                      # rough margin
    HH = h + 2 * m

    def noise(n, amp, smooth):
        x = rs.randn(n + 4 * smooth)
        k = np.hanning(2 * smooth + 1); k /= k.sum()
        y = np.convolve(x, k, "same")[2 * smooth:2 * smooth + n]
        return y / (np.abs(y).max() + 1e-6) * amp

    top = m + noise(w, 3.4, 10)
    bot = m + h + noise(w, 3.4, 10)
    yy = np.arange(HH, dtype=np.float32)[:, None]
    xx = np.arange(w, dtype=np.float32)[None, :]
    body = np.clip(yy - top[None, :] + .5, 0, 1) * np.clip(bot[None, :] - yy + .5, 0, 1)
    # paint density: nearly uniform (a soft row-to-row variation, no streak lines)
    rowd = np.clip(.985 + noise(HH, .02, 5), .9, 1.0)
    along = np.clip(1.0 + noise(w, .04, 25)[None, :] + rs.randn(HH, w) * .012, .85, 1.04)
    a = body * rowd[:, None] * along
    # the left tail: rows start later towards the edges (tapered) and fray (each row its own start)
    rel = np.abs(yy[:, 0] - (m + h / 2.0)) / (h / 2.0 + m)
    start = tail * (.08 + .85 * np.clip(rel, 0, 1) ** 1.25 + rs.rand(HH) * .32)
    start = np.minimum(start, tail * 1.02)
    fade_in = np.clip((xx - start[:, None]) / (tail * .35 + 6), 0, 1)
    streak = (rs.rand(HH) < .35)[:, None] & (xx < start[:, None] + tail * .5)
    a = a * fade_in * np.where(streak, .55, 1.0)
    # the right end: rough, every row ends near w - end*(.15-.75)
    stop = w - end * (.15 + .6 * rs.rand(HH)) - np.clip(rel, 0, 1) * end * .3
    fade_out = np.clip((stop[:, None] - xx) / 5.0, 0, 1)
    a = np.clip(a * fade_out, 0, 1)
    r_, g_, b_ = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    img = np.zeros((HH, w, 4), np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = r_, g_, b_
    img[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(out)
    return out


# the marker's measured wipe (v1_w1@41.5, judge's 30 fps strip): the visible edge at f0..f19 of a 20 f stroke, f0 = the first
# red frame = 1 frame after the tween starts (p = (k + 1) / 20); v3 agrees (.98 at f14)
MK_TABLE = [.14, .31, .50, .63, .70, .76, .81, .85, .875, .884, .916, .92, .96, .97, .98, .989, .994, .994, .994, 1.0]
# the black hold's fade-in (v1_w1@35.33, 48 f): 6 / 25 / 57 / 86 % at f10 / 20 / 30 / 40 - eased in and out
BK_TABLE = [(0, 0), (10 / 48, .06), (20 / 48, .25), (30 / 48, .57), (40 / 48, .86), (1, 1)]


def _ease_js(ctx):
    """custom eases, once per page: RPPL(table) = a piecewise-linear ease through measured points; RPMK = the marker's wipe,
    RPBK = the black hold's fade-in"""
    if getattr(ctx, "_rp_ease", False):
        return
    ctx._rp_ease = True
    mk = json.dumps([[0, 0]] + [[round((k + 1) / len(MK_TABLE), 4), v] for k, v in enumerate(MK_TABLE)])
    bk = json.dumps([[round(a, 4), b] for a, b in BK_TABLE])
    ctx.js.append('window.RPPL=window.RPPL||function(T){return function(p){if(p<=0)return 0;if(p>=1)return 1;'
                  'for(var i=1;i<T.length;i++){if(p<=T[i][0]){var a=T[i-1],b=T[i];return a[1]+(b[1]-a[1])*(p-a[0])/(b[0]-a[0]);}}return 1;};};'
                  f'window.RPMK=window.RPMK||window.RPPL({mk});window.RPBK=window.RPBK||window.RPPL({bk});')


def _mark_dur(px):
    """frames a stroke of px (its visible length) takes: 20 f from 450 px, short segments 12-17 f"""
    return 20 if px >= 450 else int(round(12 + 5 * max(0.0, px) / 450.0))


def _mark_at99(df):
    """frames from a stroke's start until its edge reaches ~99 % (where the next chained line starts)"""
    k = next(i for i, v in enumerate(MK_TABLE) if v >= .989)
    return (k + 1) / len(MK_TABLE) * df


# ============================================================ page layout (our own pages - every word is a parameter)
def _blocks_html(ctx, blocks, marks, mcolor, dark, uid):
    """blocks = [{key, size, lh, wght, color, x, maxw, align, ls, text, base (first baseline y), gap, blur?, caps?, cls}] laid out
    top-down in Python (so every marked phrase's line is known); marks = [{"words", "at"}] -> (html, segs [(span id, px width,
    mark index)], extents [(top, bottom)] per block, focus block index)"""
    toks = [str(b.get("text") or "").split() for b in blocks]
    tag = [[-1] * len(t) for t in toks]
    found = []
    for mi, mk in enumerate(marks):
        want = [_norm(w) for w in str(mk.get("words") or "").split() if _norm(w)]
        hit = None
        if want:
            for bi, t in enumerate(toks):
                nt = [_norm(x) for x in t]
                for i in range(len(nt) - len(want) + 1):
                    if nt[i:i + len(want)] == want and all(v < 0 for v in tag[bi][i:i + len(want)]):
                        hit = (bi, i, i + len(want)); break
                if hit:
                    break
        if hit:
            bi, a, b = hit
            for i in range(a, b):
                tag[bi][i] = mi
            found.append(bi)
    html, segs, ext, y = [], [], [], None
    for bi, b in enumerate(blocks):
        key, size, lh = b["key"], b["size"], b["lh"]
        y = b["base"] if b.get("base") is not None else (y + b.get("gap", 40))
        words = toks[bi]
        if not words:                                         # (an empty block keeps its slot: html / ext / focus share indexes)
            ext.append((y, y)); html.append(""); continue
        lines = _wrap(words, key, size, b["maxw"], b.get("wght"), b.get("ls", 0))
        bo = _base_off(key, size, lh)
        top0 = y - bo
        rows = []
        for li, ln in enumerate(lines):
            parts, cur, cur_m = [], [], None

            def flush():
                if not cur:
                    return
                txt = " ".join(E(words[j]) for j in cur)
                if cur_m is None or cur_m < 0:
                    parts.append(txt)
                else:
                    sid = ctx.uid(uid + "s")
                    px = _tw(" ".join(words[j] for j in cur), key, size, b.get("wght"), b.get("ls", 0))
                    cap = _cap(key, size)
                    # stroke height: 1.1 x cap on a headline (v1: 52 px solid on a 48 px cap), 0.75 x the pitch on body text (v3)
                    sh = 1.1 * cap if size >= 56 else max(1.1 * cap, .75 * lh)
                    tail = int(18 + (_seed(sid, words[cur[0]]) % 70))     # frayed tail 15-165 px before the first letter
                    endp = int(30 + (_seed(words[cur[-1]], sid) % 40))    # 30-75 px past the last letter
                    wpng = px + tail + endp
                    png = _stroke_png(wpng, sh, tail, endp, mcolor, _seed(sid, txt))
                    stop = bo - .40 * cap - sh / 2 - 5                     # its centre 0.40 cap above the baseline
                    blend = "normal" if dark else "multiply"
                    zi = "z-index:-1;" if dark else ""
                    parts.append(f'<span class="rp-ms" id="{sid}">{txt}<img class="rp-mk" src="{ctx.media(png)}" style="left:-{tail}px;'
                                 f'top:{stop:.1f}px;width:calc(100% + {tail + endp}px);height:{sh + 10:.1f}px;mix-blend-mode:{blend};{zi}"/></span>')
                    xs, xe = .08 * tail, wpng - .15 * endp - 10          # the visible stroke: tail start .. last bristle
                    segs.append((sid, xe - xs, cur_m, xs / wpng, xe / wpng))

            for j in ln:
                mj = tag[bi][j]
                if cur and mj != cur_m:
                    flush(); cur = []
                cur.append(j); cur_m = mj
            flush()
            inner = " ".join(parts)
            lx = b["x"]
            if b.get("align") == "center":
                pos = f"left:0;width:{W}px;text-align:center"
            else:
                pos = f"left:{lx}px"
            rows.append(f'<div class="rp-ln" style="{pos};top:{top0 + li * lh:.1f}px;{_font_css(key, size, b.get("wght"), b.get("ls", 0), lh)};'
                        f'color:{b["color"]}{";text-transform:uppercase" if b.get("caps") else ""}">{inner}</div>')
        bot = y + (len(lines) - 1) * lh
        ext.append((y - _cap(key, size), bot))
        blur = b.get("blur")
        html.append(f'<div class="rp-blk {b.get("cls", "")}" data-b="{bi}"{f" style={chr(34)}filter:blur({blur}px){chr(34)}" if blur else ""}>'
                    + "".join(rows) + "</div>")
        y = bot
    focus = found[0] if found else None
    return html, segs, ext, focus


def _focus_blur(html, ext, focus, near=3.0, far=7.0):
    """the reference's depth of field on pages: the focus block sharp, ~3 px one block away, 6-9 px beyond (by distance on screen)"""
    if focus is None:
        return html
    f0, f1 = ext[focus]
    out = []
    for i, h in enumerate(html):
        if i == focus or "filter:blur" in h:
            out.append(h); continue
        a, b = ext[i]
        d = (a - f1) if a > f1 else ((f0 - b) if b < f0 else 0)
        bl = 0 if d < 70 else (near if d < 200 else far)
        out.append(h.replace('class="rp-blk', f'style="filter:blur({bl}px)" class="rp-blk', 1) if bl else h)
    return out


def _wipe_js(sel, f0, f1, df, t):
    """a stroke's clip wipe from its visible start (fraction f0 of the PNG) to its last bristle (f1) on the measured ease"""
    return (f'tl.fromTo("{sel}",{{clipPath:"inset(0 {100 - 100 * f0:.2f}% 0 0)"}},{{clipPath:"inset(0 {100 - 100 * f1:.2f}% 0 0)",'
            f'duration:{df / FPS:.3f},ease:window.RPMK}},{t:.3f});')


def _seg_js(ctx, segs, marks, t0, mark_dur_f=None, base_at=1.1):
    """every stroke segment wipes in on its time (chained: a phrase's next line starts 1 f after the last one reaches ~99 %)"""
    _ease_js(ctx)
    by = {}
    for sid, vis, mi, f0, f1 in segs:
        by.setdefault(mi, []).append((sid, vis, f0, f1))
    js, last = [], 0.0
    for mi in sorted(by):
        mk = marks[mi]
        at = mk.get("at")
        t = t0 + (float(at) if at is not None else (base_at if mi == 0 else last + .6))
        for sid, vis, f0, f1 in by[mi]:
            df = mark_dur_f or _mark_dur(vis)
            js.append(_wipe_js(f"#{sid} .rp-mk", f0, f1, df, t))
            t += (_mark_at99(df) + 1) / FPS
        last = t - t0
    ctx.js.extend(js)


def _marks(marks, headline, default_at=1.1):
    """marks: [{"words", "at"}] | ["phrase", ...] | "phrase" -> [{"words", "at"}]; none = the headline's first 2 words"""
    if isinstance(marks, str):
        marks = [marks]
    out = []
    for i, m in enumerate(marks or []):
        if isinstance(m, dict):
            out.append({"words": m.get("words") or m.get("text") or "", "at": m.get("at")})
        elif isinstance(m, (list, tuple)) and m:
            out.append({"words": str(m[0]), "at": (m[1] if len(m) > 1 else None)})
        else:
            out.append({"words": str(m), "at": None})
    if not out and headline:
        out = [{"words": " ".join(str(headline).split()[:2]), "at": default_at}]
    return out


def _paras(body):
    if not body:
        return []
    if isinstance(body, str):
        return [p.strip() for p in re.split(r"\n\s*\n|\s*\|\s*", body) if p.strip()]
    return [str(p) for p in body if str(p).strip()]


def _light_article(headline, standfirst, body, site, kicker, meta, font="serif"):
    """the light article page (v1_w1@42.4 / v3_w2): masthead, kicker, serif headline, sans standfirst, body, meta"""
    bk = []
    if site:
        bk.append({"key": "ss7", "size": 62, "lh": 70, "color": "#1E1E28", "x": 0, "maxw": 1200, "align": "center", "text": site,
                   "base": 222, "blur": 4.5, "cls": "rp-mast"})
    if kicker:
        bk.append({"key": "inter", "size": 20, "lh": 26, "wght": 600, "ls": .12, "caps": True, "color": "#8F8489", "x": 192,
                   "maxw": 1500, "text": kicker, "base": 352})
    bk.append({"key": "ss6", "size": 70, "lh": 74, "color": PAGE_INK, "x": 192, "maxw": 1530, "text": headline or "", "base": 452,
               "cls": "rp-hl"})
    if standfirst:
        bk.append({"key": "inter", "size": 30, "lh": 42, "wght": 600, "color": "#3A3D50", "x": 192, "maxw": 1540, "text": standfirst,
                   "gap": 66})
    for p in _paras(body):
        if font == "sans":
            bk.append({"key": "dm", "size": 36, "lh": 70, "wght": 400, "color": "#2F3140", "x": 150, "maxw": 1640, "text": p, "gap": 104})
        else:
            bk.append({"key": "pt", "size": 40, "lh": 60, "color": PAGE_BODY, "x": 192, "maxw": 1500, "text": p, "gap": 92})
    if meta:
        bk.append({"key": "inter", "size": 19, "lh": 38, "wght": 400, "color": PAGE_GREY, "x": 192, "maxw": 1500, "text": meta, "gap": 70})
    return bk


def _dark_article(headline, standfirst, body, site, kicker, meta):
    """the dark article page (v1_w2@4.0): spaced-caps masthead, white bold centred headline, grey standfirst, meta row"""
    bk = []
    if site:
        bk.append({"key": "inter", "size": 40, "lh": 48, "wght": 700, "ls": .14, "caps": True, "color": "#F3F1F4", "x": 0, "maxw": 1400,
                   "align": "center", "text": site, "base": 196, "blur": 1.2, "cls": "rp-mast"})
    if kicker:
        bk.append({"key": "inter", "size": 20, "lh": 26, "wght": 600, "ls": .14, "caps": True, "color": "#8C93A6", "x": 0, "maxw": 1500,
                   "align": "center", "text": kicker, "base": 282})
    bk.append({"key": "inter", "size": 76, "lh": 86, "wght": 700, "color": "#F4F2F5", "x": 0, "maxw": 1160, "align": "center",
               "text": headline or "", "base": 367, "cls": "rp-hl"})
    if standfirst:
        bk.append({"key": "inter", "size": 30, "lh": 39, "wght": 400, "color": "#B8BBC6", "x": 0, "maxw": 1230, "align": "center",
                   "text": standfirst, "gap": 76})
    for p in _paras(body):
        bk.append({"key": "inter", "size": 32, "lh": 52, "wght": 400, "color": "#C9CBD3", "x": 0, "maxw": 1240, "align": "center",
                   "text": p, "gap": 80})
    if meta:
        bk.append({"key": "inter", "size": 22, "lh": 30, "wght": 600, "color": "#C8CAD2", "x": 384, "maxw": 1200, "text": meta,
                   "gap": 100, "cls": "rp-meta"})
    return bk


def _page_core(ctx, uid, tone, headline, standfirst, body, site, kicker, meta, marks, font="serif"):
    """-> (inner html of a 1920 x 1080 page, segs, focus offset y) for the light / dark article"""
    dark = tone in DARK_PAGES
    bk = (_dark_article(headline, standfirst, body, site, kicker, meta) if dark
          else _light_article(headline, standfirst, body, site, kicker, meta, font))
    html, segs, ext, focus = _blocks_html(ctx, bk, marks, MARK_DARK if dark else MARK_LIGHT, dark, uid)
    html = _focus_blur(html, ext, focus if focus is not None else next((i for i, b in enumerate(bk) if b.get("cls") == "rp-hl"), None))
    off = 0.0
    if focus is not None:                                     # the marked paragraph near the frame centre (the focus band)
        a, b = ext[focus]
        off = max(-(a - 300), min(0.0, 540 - (a + b) / 2))
    deco = ""
    if dark:
        deco = ('<i class="rp-ico" style="left:1452px;top:178px"></i><i class="rp-ico" style="left:1530px;top:178px"></i>'
                '<i class="rp-pill" style="left:1660px;top:166px">&nbsp;</i>')
        if meta:
            deco += '<i class="rp-rule" style="top:822px"></i><i class="rp-rule" style="top:918px"></i>'
    elif site:
        deco = ('<i class="rp-burger" style="left:28px;top:186px"></i><i class="rp-pill rp-navy" style="left:1808px;top:174px">&nbsp;</i>'
                '<i class="rp-dot" style="left:1680px;top:192px"></i><i class="rp-dot" style="left:1745px;top:192px"></i>')
    return deco + "".join(html), segs, off


def _news_page(ctx, uid, headline, body, site, kicker, src, t0, dur, track, meta=""):
    """the light news page with a picture (v1_w2@44.0): sans wordmark, nav row, breadcrumb, a geometric sans headline, a soft
    left column (up to 5 lines) with the byline row under it, and a rounded picture card on the right (the shot's own clip /
    photo, nested)"""
    html = []
    if site:
        html.append(f'<div class="rp-ln rp-soft1" style="left:230px;top:150px;{_font_css("inter", 74, 800, -.02, 90)};color:#16161E">{E(site)}</div>')
    html.append('<i class="rp-sq" style="left:1612px;top:178px"></i>')
    html.append('<i class="rp-rule2 rp-soft2" style="top:284px"></i>')
    html.append('<div class="rp-nav rp-soft3">' + "".join(f'<i style="width:{w}px"></i>' for w in (62, 118, 80, 140, 104, 92, 112, 86)) + '</div>')
    if kicker:
        html.append(f'<div class="rp-ln rp-soft3" style="left:213px;top:368px;{_font_css("inter", 18, 600, .1, 24)};color:#2E8C8E;'
                    f'text-transform:uppercase">{E(kicker)}</div>')
    words = str(headline or "").split()
    lines = _wrap(words, "out", 65, 1420, 600)                        # geometric, single-storey a (x-height 30 px like v1)
    bo = _base_off("out", 65, 72)
    for i, ln in enumerate(lines[:3]):
        html.append(f'<div class="rp-ln" style="left:213px;top:{528 - bo + i * 72:.1f}px;{_font_css("out", 65, 600, -.005, 72)};'
                    f'color:#1F2433">{E(" ".join(words[j] for j in ln))}</div>')
    yb = 528 + (min(3, len(lines)) - 1) * 72 + 78                     # the soft column's first baseline (v1: 79 px under)
    bw = str(" ".join(_paras(body)) or "").split()
    bo2 = _base_off("out", 31, 44)
    bl = _wrap(bw, "out", 31, 700, 400)[:5]
    for i, ln in enumerate(bl):
        html.append(f'<div class="rp-ln rp-soft3" style="left:213px;top:{yb - bo2 + i * 44:.1f}px;{_font_css("out", 31, 400, 0, 44)};'
                    f'color:#8B8D97">{E(" ".join(bw[j] for j in ln))}</div>')
    if meta:                                                           # the byline row, 58 px under the column (soft caps)
        ym = yb + (max(1, len(bl)) - 1) * 44 + 58
        html.append(f'<div class="rp-ln rp-soft3" style="left:213px;top:{ym - _base_off("inter", 18, 24):.1f}px;{_font_css("inter", 18, 600, .05, 24)};'
                    f'color:#8B8D97;text-transform:uppercase">{E(meta)}</div>')
    if _ok(src):
        html.append(f'<div class="rp-ncard" style="left:1137px;top:648px;width:570px;height:420px">'
                    + _pic(ctx, src, t0, dur, track, "position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.78)", "")
                    + '</div>')
    return "".join(html)


def _forum_page(posts, tone):
    """a forum thread (v3_w2@0): posts with an avatar, a name bar, the text and a reply row - scrolled in wheel bursts"""
    dark = tone in DARK_PAGES
    ink, sub = ("#E8E8EE", "#8E93A3") if dark else ("#1C1C24", "#7D7B85")
    out, y = [], 230
    for k, p in enumerate(posts or []):
        txt = p if isinstance(p, str) else str(p.get("text") or "")
        words = txt.split()
        lines = _wrap(words, "inter", 34, 1300, 400)
        out.append(f'<i class="rp-av" style="top:{y}px;background:{["#7B3B46", "#3B577B", "#6B6B3B", "#3B7B6B"][k % 4]}"></i>'
                   f'<i class="rp-nm" style="top:{y + 12}px;width:{180 + (k * 37) % 120}px;background:{sub}"></i>'
                   f'<i class="rp-nm" style="top:{y + 14}px;left:{560 + (k * 37) % 120}px;width:90px;background:{sub};opacity:.5"></i>')
        for i, ln in enumerate(lines):
            out.append(f'<div class="rp-ln" style="left:370px;top:{y + 62 + i * 50}px;{_font_css("inter", 34, 400, 0, 50)};color:{ink}">'
                       f'{E(" ".join(words[j] for j in ln))}</div>')
        y += 62 + len(lines) * 50 + 40
        out.append(f'<i class="rp-nm" style="top:{y - 30}px;left:370px;width:260px;height:12px;background:{sub};opacity:.45"></i>'
                   f'<i class="rp-rule" style="top:{y + 6}px;left:280px;width:1400px;background:{"#26304A" if dark else "#E2DADD"}"></i>')
        y += 46
    return "".join(out)


# ============================================================ 0. helper: footage (the base of every plain shot)
def red_protocol_footage(ctx, t0, dur, bg=None, scan=False, push=None, fit="cover", dim=None):
    """a plain footage / still shot with the look: the 2.39 band, the grade, the vignette (THEME css) and optional static
    scanlines (scan=true on about half of the footage clips - news, interviews, stock; never pages, the red world or cards);
    stills push 0.55 %/s, videos keep their own camera move; fit="contain" = 4:3 archive pillarboxed inside the band"""
    if not _ok(bg):
        return
    _foot(ctx, bg, t0, dur, 4, push=push, scan=scan, fit=fit, dim=dim)


# ============================================================ 1. marker sweep
def red_protocol_marker(ctx, t0, dur, headline="The page's headline", body=None, marks=None, tone="light", tilt=False, site="",
                        kicker="", standfirst="", meta="", font="serif"):
    """an article page (ours, its text = the parameters) where a dry-brush red marker sweeps the phrase the narration reads, on
    that phrase's first word: marks = [{"words": "<exact words of headline / body>", "at": <s after the cut>}] (a phrase over 2
    lines = 2 strokes chained). Light page (paper renders #FDF3F3, LCD grid, serif headline) or tone dark; the marked paragraph
    sharp, the others soft; centred push 0.28 %/s; tilt=true = the 3D text page (lines slope 0.7 deg, drift + roll)."""
    M = _m()
    uid = ctx.uid("mk")
    mk = _marks(marks, headline)
    dark = tone in DARK_PAGES
    inner, segs, off = _page_core(ctx, uid, tone, headline, standfirst, body, site, kicker, meta, mk, font)
    bgc = DARK_PAGES.get(tone, "#FFFFFF")
    grid = '' if dark else '<i class="rp-lcd"></i>'
    tl_ = "rp-tilt" if tilt else ""
    eid = ctx.clip(f'<div class="rp-cam {uid}c"><div class="rp-pg {tl_}" style="background:{bgc}"><div class="rp-pgi" style="top:{40 + off:.1f}px">'
                   f'{inner}</div>{grid}</div></div>', t0, dur, 12)
    if tilt:   # the 3D text page: drift +6.7 / +2.5 px/s, roll -0.071 deg/s, zoom +0.12 %/s, all linear
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{x:0,y:0,rotation:0,scale:1}},{{x:{6.7 * dur:.1f},y:{2.5 * dur:.1f},rotation:{-.071 * dur:.3f},'
                      f'scale:{1 + .0012 * dur:.5f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    else:
        _camera(ctx, f"#{eid} .{uid}c", t0, dur, .28)
    _seg_js(ctx, segs, mk, t0)


# ============================================================ 2. page push
def red_protocol_page(ctx, t0, dur, headline="", standfirst="", body=None, site="", kicker="", meta="", tone="light", layout=None,
                      posts=None, img=None, src=None, push=0.28):
    """our own web / article / forum / report page filling the band (every word a parameter), or img = a real screenshot of the
    page (used when no headline is given). tone light (paper renders #FDF3F3 + LCD grid) | dark | dark2 | dark3 (#0F1626 /
    #191925 / #1F1E21: white bold centred headline); layout article | news (headline + soft column + the shot's own clip in a
    picture card, src) | forum (posts=[...], scrolled in wheel bursts). Masthead and meta soft, centred push 0.28 %/s (0.17-0.66)."""
    M = _m()
    uid = ctx.uid("pg")
    dark = tone in DARK_PAGES
    layout = layout or ("forum" if posts else "article")
    if layout == "news" and (dark or not _ok(src)):
        layout = "article"
    if not headline and not posts and _ok(img) and _is_image(img):   # a real screenshot fills the band
        eid = ctx.clip(f'<div class="rp-cam {uid}c"><img class="rp-shot" src="{ctx.media(img)}"/></div>', t0, dur, 12)
        _camera(ctx, f"#{eid} .{uid}c", t0, dur, push)
        return
    bgc = DARK_PAGES.get(tone, "#FFFFFF")
    if layout == "forum":
        inner = f'<div class="rp-pgi {uid}s">{_forum_page(posts or [headline or "..."], tone)}</div>'
    elif layout == "news":
        inner = f'<div class="rp-pgi">{_news_page(ctx, uid, headline, body or standfirst, site, kicker, src, t0, dur, 13, meta)}</div>'
    else:
        core, _s, _o = _page_core(ctx, uid, tone, headline, standfirst, body, site, kicker, meta, [])
        inner = f'<div class="rp-pgi">{core}</div>'
    grid = '' if dark else '<i class="rp-lcd"></i>'
    eid = ctx.clip(f'<div class="rp-cam {uid}c"><div class="rp-pg" style="background:{bgc}">{inner}{grid}</div></div>', t0, dur, 12)
    if layout == "forum":      # wheel-scroll bursts: 32 -> 11 -> 4 -> 0 px a frame @720 (~20 f each, ease-out), 2 s apart
        t, y = t0 + .6, 0
        while t + .7 < t0 + dur:
            y -= 210
            ctx.js.append(f'tl.to("#{eid} .{uid}s",{{y:{y},duration:0.667,ease:"power3.out"}},{t:.3f});')
            t += 2.0
    else:
        _camera(ctx, f"#{eid} .{uid}c", t0, dur, push)


# ============================================================ 3. search flurry
# the 10 flashes' framings (v1_w1@12.33-14.2, 30 fps strip): the sharp title's left edge on screen (px; < 0 = cut by the frame
# edge), the vertical offset of its line block from the frame centre, 2-line title?, a thumbnail tile at the result's right end?,
# the unzoomed results view with the tabs row (flash 5)? - every flash its own framing (the reference's flashes are 10 places)
SR_FRAMES = [(-150, 0, False, True, False), (-260, -45, False, True, False), (640, 50, False, False, False),
             (0, 60, True, True, False), (72, -40, True, False, True), (760, -60, True, False, False),
             (-260, -45, False, True, False), (750, -55, True, False, False), (360, 60, True, False, False),
             (-300, 55, False, True, False)]
SR_THUMBS = ["radial-gradient(circle at 38% 42%,#C9BDB4 0,#9C8D88 32%,#5A5058 72%,#3E3843 100%)",
             "radial-gradient(circle at 60% 35%,#B7C3CC 0,#7E8B97 35%,#4A4F5E 75%,#363844 100%)",
             "radial-gradient(circle at 45% 60%,#D2C4B0 0,#A08B78 30%,#5E4C48 70%,#3A3038 100%)",
             "linear-gradient(160deg,#8E8A93 0,#5C5762 45%,#4A4550 100%)"]
SR_Z = 2.0             # flash zoom: the flashed titles render at the landed title's size (v1: rows 507-570 vs 510-572)
SR_TS, SR_TL = 34, 44  # a result title on the (unzoomed) page: Inter 500 34 px, 44 px pitch


def _sr_land(uid, tabs, on, title, snip, date, x0=117, title_y=560, marker=None, ctx=None):
    """the results view at the landed scale (tabs row, source line, title 68 px in up to 2 lines, 2-line snippet 48 px, date
    43 px) -> (html, marker info or None); marker = the exact words to sweep with the dark marker, or None"""
    tw = "".join(f'<span class="{"on" if i == on else ("rp-far" if i in (0, len(tabs) - 1) else "")}">{E(x)}</span>' for i, x in enumerate(tabs))
    words = str(title).split()
    TS, TL = 68, 82                                           # the landed title (~68 px, 82 px pitch)
    lines = _wrap(words, "inter", TS, 1650, 500)[:2]
    bo = _base_off("inter", TS, TL)
    want = [_norm(w) for w in str(marker or "").split() if _norm(w)]
    tl_html, mk = "", None
    for i, ln in enumerate(lines):
        lw = [words[j] for j in ln]
        a = None
        if want and mk is None:
            nl = [_norm(w) for w in lw]
            a = next((q for q in range(len(nl) - len(want) + 1) if nl[q:q + len(want)] == want), None)
        if a is not None and ctx is not None:
            pre, ph, post = " ".join(lw[:a]), " ".join(lw[a:a + len(want)]), " ".join(lw[a + len(want):])
            sid = ctx.uid(uid + "s")
            px = _tw(ph, "inter", TS, 500)
            cap = _cap("inter", TS)
            sh, tail, endp = 1.4 * cap, 150, 34                  # v3: the phrase only, a ~150 px tapering tail, 1.4 x cap tall
            wpng = px + tail + endp
            png = _stroke_png(wpng, sh, tail, endp, MARK_DARK, _seed(sid, ph))
            stop = bo - .40 * cap - sh / 2 - 5
            txt_html = ((E(pre) + " " if pre else "") + f'<span class="rp-ms" id="{sid}">{E(ph)}<img class="rp-mk" src="{ctx.media(png)}" '
                        f'style="left:-{tail}px;top:{stop:.1f}px;width:calc(100% + {tail + endp}px);height:{sh + 10:.1f}px;z-index:-1"/></span>'
                        + (" " + E(post) if post else ""))
            mk = (sid, .08 * tail / wpng, (wpng - .15 * endp - 10) / wpng)
        else:
            txt_html = E(" ".join(lw))
        tl_html += (f'<div class="rp-ln rp-lt" style="left:{x0}px;top:{title_y - bo + i * TL:.1f}px;{_font_css("inter", TS, 500, 0, TL)}">'
                    f'{txt_html}</div>')
    yb = title_y + (len(lines) - 1) * TL                      # last title baseline
    sb = yb + 100                                             # first snippet baseline (2 lines, 72 px pitch)
    html = (f'<div class="rp-tabs" style="left:{x0 - 7}px">{tw}</div><i class="rp-tabl"></i>'
            f'<i class="rp-fav" style="left:{x0}px;top:{title_y - 140}px;width:50px;height:50px"></i>'
            f'<i class="rp-src" style="left:{x0 + 69}px;top:{title_y - 128}px;width:150px;height:26px"></i>{tl_html}'
            f'<div class="rp-ln rp-ls" style="left:{x0}px;top:{sb - _base_off("inter", 48, 72):.1f}px;{_font_css("inter", 48, 400, 0, 72)}">{E(snip)}</div>'
            f'<div class="rp-ln rp-ld" style="left:{x0}px;top:{sb + 72 + 86 - _base_off("inter", 43, 50):.1f}px;{_font_css("inter", 43, 400, 0, 50)}">'
            f'{E(date or "")}</div>')
    return html, mk


def red_protocol_search(ctx, t0, dur, title="The result the story lands on", snippet="", date="", results=None, flashes=None,
                        marker=False, tabs=None):
    """a coverage flurry that lands on one result: 10 dark results pages flashed 22,5,5,6,3,3,3,3,3,3 frames (flashes="v3" = 7 x
    3 f), each a different framing (SR_FRAMES: the sharp title cut by the frame edge or starting at 33-40 % W, 1 or 2 lines,
    +-60 px up / down, a thumbnail tile at the result's end in half of them, flash 5 the unzoomed view with the tabs row), the
    other lines defocused with a red / cyan fringe, the first pushing +4.4 %/s; then the landed result (title #A4DDE9 68 px,
    2-line snippet 48 px, date 43 px) held with a +1.10 %/s push. marker=true (or "<the exact words>") sweeps the dark marker
    under that phrase of the landed title 7 f after the landing (true = its first 3 words). Our own result text only:
    results = ["<title>", ...] (no engine UI, no outlets)."""
    M = _m()
    uid = ctx.uid("sr")
    fl = [3] * 7 if flashes == "v3" else (list(flashes) if isinstance(flashes, (list, tuple)) else [22, 5, 5, 6, 3, 3, 3, 3, 3, 3])
    res = [str(x) for x in (results or [])] or [title, f"What we know about {title.lower()}", f"{title}: the timeline",
                                                 f"Experts react to {title.lower()}", f"Why {title.lower()} matters now"]
    snip = snippet or "Reports describe the incident in detail, with the timeline of what happened and who was affected by it."
    tabs = tabs or ["All", "Images", "Videos", "News", "Forums", "Books", "Web", "More"]
    on = min(3, len(tabs) - 1)

    def lines_of(txt, two):
        w = str(txt).split()
        return [[w[j] for j in ln] for ln in _wrap(w, "inter", SR_TS, 440, 500)] if two else [w]

    def text_w(txt, two):
        """the result's text column when it has a thumbnail (the tile sits 40 px after it, at the column's right end; the snippet
        lines fill the column, a short title ends before it)"""
        return max(780, max(_tw(" ".join(ln), "inter", SR_TS, 500) for ln in lines_of(txt, two)))

    def result(k, txt, y, focus, two, thumb):
        """one result of the page column (the focused one's title is drawn again, sharp, above the blurred column - one blur
        filter a snapshot: the renderer warns about pages with many blur filters) -> (html, its height on the page)"""
        s1 = (txt + " - " + snip)[:120]
        tl_ = lines_of(txt, two)
        th = len(tl_) * SR_TL
        title_html = "".join(f'<div>{E(" ".join(ln))}</div>' for ln in tl_)
        clip = f";max-width:{text_w(txt, two):.0f}px;overflow:hidden" if thumb else ""     # the snippet stops before the tile
        hid = ' style="visibility:hidden"' if focus else ""
        return (f'<div class="rp-res" style="top:{y}px"><i class="rp-fav" style="background:{["#5A6170", "#6D5560", "#55706A"][k % 3]}"></i>'
                f'<i class="rp-src" style="width:{150 + (k * 53) % 120}px"></i><div class="rp-rt"{hid}>{title_html}</div>'
                f'<div style="position:relative;top:{th - SR_TL}px{clip}"><div class="rp-rs">{E(s1)}</div><div class="rp-rs">{E(snip[:110])}</div>'
                f'<div class="rp-rd">{E(date or "2 days ago")}</div></div></div>'), 250 + th - SR_TL

    html, t, js = [], t0, []
    for i, n in enumerate(fl):
        k = i % len(res)
        X, dy, two, thumb, tabsv = SR_FRAMES[i % len(SR_FRAMES)]
        d = n / FPS      # (display none / block: a hidden snapshot leaves the render tree)
        if tabsv:        # flash 5: the unzoomed results view, the tabs row on top, a 2-line title
            inner, _mk = _sr_land(uid, tabs, on, res[k], snip, date, x0=X, title_y=540 + dy)
            html.append(f'<div class="rp-snap {uid}f{i}" style="display:none"><div class="rp-land">{inner}</div></div>')
        else:
            fj = 2                                           # the sharp result: the 3rd of the column
            ys, y, parts = [], 80, []
            for j in range(6):
                hj, hh = result(j + k, res[(k + j - fj) % len(res)], y, j == fj, two and j == fj, thumb and j == fj)
                parts.append(hj); ys.append(y); y += hh
            ftxt = res[k]
            tl_ = lines_of(ftxt, two)
            sharp = "".join(f'<div>{E(" ".join(ln))}</div>' for ln in tl_)
            z = SR_Z + .1 * ((i * 7) % 3 - 1)
            tile = ""
            if thumb:                                        # a picture tile at the result's right end, kept on screen (cut <= 60 px)
                tx = text_w(ftxt, two) + 40
                X = min(X, 1980 - (tx + 148) * z)
                tile = f'<i class="rp-thumb" style="left:{tx:.0f}px;top:24px;background:{SR_THUMBS[k % len(SR_THUMBS)]}"></i>'
            page = ('<div class="rp-fr">' + "".join(parts) + '</div>'
                    + f'<div class="rp-res" style="top:{ys[fj]}px"><div class="rp-rt">{sharp}</div>{tile}</div>')
            cx = 300 - (X - 960) / z                         # the title's left edge (page x 300) lands at X
            cy = ys[fj] + 44 + len(tl_) * SR_TL / 2.0        # the title block's centre lands at 540 + dy
            html.append(f'<div class="rp-snap {uid}f{i}" style="display:none"><div class="rp-zw {uid}p{i}"><div class="rp-rpage" '
                        f'style="transform-origin:{cx:.1f}px {cy:.1f}px;transform:translate({960 - cx:.1f}px,{540 + dy - cy:.1f}px) scale({z:.3f})">'
                        f'{page}</div></div></div>')
            if i == 0:   # the first snippet pushes +4.4 %/s and drifts 8 px/s down
                js.append(f'tl.fromTo("#__E__ .{uid}p0",{{scale:1,y:0}},{{scale:{1 + .044 * d:.4f},y:{8 * d:.1f},duration:{d:.3f},ease:"none"}},{t:.3f});')
        js.append(f'tl.set("#__E__ .{uid}f{i}",{{display:"block"}},{t - .0004:.4f});tl.set("#__E__ .{uid}f{i}",{{display:"none"}},{t + d - .0004:.4f});')
        t += d
    land = t
    mwords = (str(marker) if isinstance(marker, str) and marker.strip() else
              (" ".join(str(title).split()[:3]) if marker else None))
    inner, mk = _sr_land(uid, tabs, on, title, snip, date, marker=mwords, ctx=ctx)
    landing = f'<div class="rp-land {uid}L" style="opacity:0">{inner}</div>'
    eid = ctx.clip(f'<div class="rp-srch"><div class="rp-cam {uid}c">{landing}</div>{"".join(html)}</div>', t0, dur, 12)
    ctx.js.extend(x.replace("__E__", eid) for x in js)
    ctx.js.append(f'tl.set("#{eid} .{uid}L",{{opacity:1}},{land - .0004:.4f});')
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{scale:1}},{{scale:{1 + .011 * max(.1, t0 + dur - land):.4f},duration:{max(.1, t0 + dur - land):.3f},'
                  f'ease:"none"}},{land:.3f});')
    if mk:
        _ease_js(ctx)
        sid, f0, f1 = mk
        ta = land + _f(7)                                     # v3: 7 f after the landing, 22 f long; the marked words turn pale pink
        ctx.js.append(_wipe_js(f"#{sid} .rp-mk", f0, f1, 22, ta))
        ctx.js.append(f'tl.fromTo("#{sid}",{{color:"#A4DDE9"}},{{color:"#FFE2E8",duration:{_f(10):.3f},ease:"none"}},{ta + _f(2):.3f});')


# ============================================================ 4. document on its blurred copy
def _doc_page(org, title, subtitle, body, img, ctx, kind):
    if _ok(img) and _is_image(img):
        return f'<img class="rp-docimg" src="{ctx.media(img)}"/>'
    if kind == "book":
        tw = str(title or "").upper().split()
        lines = _wrap(tw, "inter", 92, 560, 900)
        tl = "".join(f'<div>{E(" ".join(tw[j] for j in ln))}</div>' for ln in lines[:5])
        return (f'<div class="rp-book"><div class="rp-bk-k">{E(org or "")}</div><div class="rp-bk-t">{tl}</div><i class="rp-bk-r"></i>'
                f'<div class="rp-bk-s">{E(subtitle or "")}</div></div>')
    ps = "".join(f'<p>{E(p)}</p>' for p in _paras(body)) or ''.join(
        f'<p class="rp-ph" style="width:{w}%"></p>' for w in (96, 92, 98, 88, 95, 60, 97, 93, 90, 72))
    return (f'<div class="rp-pdf"><div class="rp-pdf-o">{E(org or "")}</div><div class="rp-pdf-t">{E(title or "")}</div>'
            f'<div class="rp-pdf-s">{E(subtitle or "")}</div><div class="rp-pdf-b">{ps}</div></div>')


def red_protocol_doc(ctx, t0, dur, title="", subtitle="Technical report", org="", body=None, img=None, kind="pdf", scroll_at=None,
                     keystone=False, bright=None):
    """a report / PDF / book named in the narration: a portrait page centred, 1002 px wide (52 % W) and taller than the band,
    over the same page x2.3, blurred 9 px and darkened to x0.28; centred push 0.29 %/s. img = a real page / cover image (used
    when no title is given); kind="book" = a cover 738 px wide at full height over a bright copy (x0.8); scroll_at = s after the
    cut where the page scrolls 0.6 of its height in 1.17 s; keystone=true = the camera moving across the page (3.4 s)."""
    uid = ctx.uid("dc")
    book = kind == "book"
    use_img = img if (not title and _ok(img) and _is_image(img)) else None
    page = _doc_page(org, title or ("Report" if not use_img else ""), subtitle, body, use_img, ctx, kind)
    if book:
        pw, ph, top = 738, 1080, 0
        br = .8 if bright is None else float(bright)
    else:
        pw, ph, top = 1002, 1417, 60
        br = .28 if bright is None else float(bright)
    left = (W - pw) / 2
    tool = '' if (book or use_img) else '<div class="rp-tool"><i></i><i></i><i></i><i></i></div>'
    # (the copy is scaled x2.3 after its blur: 3.9 px here = the 9 px measured on the frame; the book's 16 px = 7)
    bgc = (f'<div class="rp-docbg" style="left:{left}px;top:{top}px;width:{pw}px;height:{ph}px;filter:blur({7.0 if book else 3.9}px) brightness({br})">'
           f'<div class="rp-docin">{page}</div></div>')
    fg = (f'<div class="rp-docpg {uid}p" style="left:{left}px;top:{top}px;width:{pw}px;height:{ph}px"><div class="rp-docin {uid}s">{page}</div>'
          f'{"" if book else "<i class=rp-lcd></i>"}</div>')
    eid = ctx.clip(f'<div class="rp-cam {uid}c" style="background:#000">{bgc}{fg}{tool}</div>', t0, dur, 12)
    ctx.js.append(f'tl.set("#{eid} .rp-docbg",{{scale:2.3,transformOrigin:"{"50% 50%" if book else "60% 29%"}"}},{t0:.3f});')   # (v1: its title lands low-left)
    if keystone:   # push 7 %, pan -13 % W, tilt 8.5 % H over 3.4 s, the page in perspective
        d = min(3.4, dur)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}p",{{rotationY:14,rotationX:-5,transformPerspective:1600}},{{rotationY:8,rotationX:-2,duration:{d:.3f},'
                      f'ease:"none"}},{t0:.3f});tl.fromTo("#{eid} .{uid}c",{{scale:1,x:0,y:0}},{{scale:1.07,x:{-.13 * W:.0f},y:{.085 * H:.0f},'
                      f'duration:{d:.3f},ease:"none"}},{t0:.3f});')
    else:
        _camera(ctx, f"#{eid} .{uid}c", t0, dur, .29)
    if scroll_at is not None and not book:
        ctx.js.append(f'tl.to("#{eid} .{uid}s",{{y:{-.6 * ph:.0f},duration:1.17,ease:"power2.inOut"}},{t0 + float(scroll_at):.3f});')


# ============================================================ 5. page in 3D
def _stars(seed, n=210):
    r = random.Random(seed)
    out = []
    for i in range(n):
        s = r.choice((1, 1.5, 2, 2, 2.5, 3, 4))
        c = (r.choice(("#3A3B4C", "#44465A", "#4E5262", "#5A5F6E")) if r.random() > .1 else r.choice(("#8A8F9C", "#9A8676", "#B09A84")))
        out.append(f'<i style="left:{r.uniform(-60, W + 60):.0f}px;top:{r.uniform(BT - 40, BB + 40):.0f}px;width:{s}px;height:{s}px;background:{c}"></i>')
    return "".join(out)


def _chart(chart):
    """a dark benchmark chart page (v1_w3@0.8): axes, 1-3 series as lines with markers, a caption - all from `chart`"""
    ch = chart if isinstance(chart, dict) else {}
    series = ch.get("series") or [{"name": "Model A", "points": [[12, 54], [13, 57], [15, 61], [16, 60], [25, 64]]},
                                  {"name": "Model B", "points": [[11, 26], [15, 36], [20, 40], [31, 49], [36, 52]]}]
    xs = [float(p[0]) for s in series for p in s.get("points", [])] or [0, 1]
    ys = [float(p[1]) for s in series for p in s.get("points", [])] or [0, 1]
    x0, x1 = min(0.0, min(xs)), max(xs) * 1.15 or 1
    y0, y1 = min(ys) * .8, max(ys) * 1.1 or 1
    X = lambda v: 220 + (float(v) - x0) / (x1 - x0 or 1) * 1080
    Y = lambda v: 760 - (float(v) - y0) / (y1 - y0 or 1) * 560
    cols = ["#8FB4D8", "#C4644E", "#C9A15A"]
    svg = [f'<line x1="220" y1="200" x2="220" y2="760" class="ax"/><line x1="220" y1="760" x2="1320" y2="760" class="ax"/>']
    for k in range(5):
        yy = 760 - k * 140
        svg.append(f'<text x="200" y="{yy + 8}" class="tk" text-anchor="end">{E(round(y0 + (y1 - y0) * k / 4))}</text>')
    leg = []
    for si, s in enumerate(series[:3]):
        pts = " ".join(f"{X(p[0]):.0f},{Y(p[1]):.0f}" for p in s.get("points", []))
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{cols[si]}" stroke-width="3"/>')
        svg += [f'<circle cx="{X(p[0]):.0f}" cy="{Y(p[1]):.0f}" r="7" fill="{cols[si]}"/>' for p in s.get("points", [])]
        leg.append(f'<span><i style="background:{cols[si]}"></i>{E(s.get("name") or "")}</span>')
    return (f'<div class="rp-chart"><div class="rp-leg">{"".join(leg)}</div><svg viewBox="0 0 1440 860" class="rp-chsvg">{"".join(svg)}</svg>'
            f'<div class="rp-chx">{E(ch.get("x") or "")}</div><div class="rp-chcap">{E(ch.get("caption") or "")}</div></div>')


def red_protocol_page3d(ctx, t0, dur, mode="card", headline="", standfirst="", body=None, site="", kicker="", tone=None, img=None,
                        bg=None, src=None, out=False, chart=None, bg_start=None):
    """a site, blog or chart shown as an object. mode card (default): a 1204 x 664 page card turned in 3D (rotateX 22 / rotateY
    23.3 / rotateZ -9.1 deg, radius 33) that arrives small and flat (half size, frontal), grows over ~24 f and turns into its pose
    (f3-f17) over the picture behind, which keeps playing while it blurs (30 px) and darkens (x0.34). bg default = this shot's
    own footage (hf_build carries it on under the card); bg = the PREVIOUS shot's clip ("media:<its id>") needs bg_start = the
    second of that file its shot ended on (0.3 + that shot's length: hf_build plays every shot clip from 0.3 s), else that clip
    restarts from its first frame - a jump at the cut. A still bg pushes 0.55 %/s like every still (never a frozen picture
    behind the card). out=true swings it back out over the last 23 f. mode band: the page fills the band, tilted 0.7 deg, its left / right 20 %
    defocused, drifting 14.1 / 5.6 px/s, rolling -0.149 deg/s, zoom +0.40 %/s. mode stars: a dark card with a 1 px light edge
    floating over a starfield (#000519), push +0.21 %/s - chart = {"series": [{"name", "points": [[x, y], ...]}], "x", "caption"}.
    The page: our own (headline, standfirst, body, site, kicker; tone light | dark) or img = a real screenshot."""
    uid = ctx.uid("p3")
    shot = img if (not headline and _ok(img) and _is_image(img)) else None
    t_ = tone or ("light" if mode == "card" else "dark")
    if shot:
        page = f'<img class="rp-shot" style="top:0;height:100%" src="{ctx.media(shot)}"/>'
        pbg = "#FFFFFF"
    elif mode == "stars" and (chart or not headline):
        page, pbg = _chart(chart), "#0B0E18"
    elif mode == "card" and t_ not in DARK_PAGES:
        page = f'<div class="rp-pgi">{_news_page(ctx, uid, headline or "Our page", body or standfirst, site, kicker, src if _ok(src) else None, t0, dur, 15)}</div>'
        pbg = "#FFFFFF"
    else:
        core, _s, _o = _page_core(ctx, uid, t_, headline or "Our page", standfirst, body, site, kicker, "", [])
        page, pbg = f'<div class="rp-pgi">{core}</div>', DARK_PAGES.get(t_, "#FFFFFF")
    if mode == "band":
        eid = ctx.clip(f'<div class="rp-cam {uid}c"><div class="rp-tiltb">'
                       f'<div class="rp-pg rp-soft5" style="background:{pbg}">{page}</div>'
                       f'<div class="rp-pg rp-sharpc" style="background:{pbg}">{page}</div></div></div>', t0, dur, 12)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{x:0,y:0,rotation:0,scale:1}},{{x:{14.1 * dur:.1f},y:{5.6 * dur:.1f},rotation:{-.149 * dur:.3f},'
                      f'scale:{1 + .004 * dur:.4f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
        return
    if mode == "stars":
        eid = ctx.clip(f'<div class="rp-cam {uid}c" style="background:#000519"><div class="rp-stars {uid}st">{_stars(_seed(uid, t0))}</div>'
                       f'<div class="rp-scard" style="background:{pbg}"><div class="rp-scin">{page}</div></div></div>', t0, dur, 12)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{scale:1,x:0,y:0}},{{scale:{1 + .0021 * dur:.4f},x:{3.7 * dur:.1f},y:{1.7 * dur:.1f},'
                      f'duration:{dur:.3f},ease:"none"}},{t0:.3f});')
        return
    # card: the shot's own picture behind, blurred + darkened as the card swings in
    under = ""
    if _ok(bg):
        try:
            bs = max(0.0, float(bg_start)) if bg_start not in (None, "") else 0.0
        except (TypeError, ValueError):
            bs = 0.0
        under = _pic(ctx, bg, t0, dur, 13, "position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover", "rp-g rp-cbg " + uid + "b",
                     start=bs)
    eid = ctx.clip(f'<div class="rp-c3">{under}<div class="rp-c3w"><div class="rp-card3 {uid}k" style="background:{pbg}">'
                   f'<div class="rp-c3in">{page}</div></div></div></div>', t0, dur, 14)
    k, f = f"#{eid} .{uid}k", _f
    js = []
    if under:
        js.append(f'tl.fromTo("#{eid} .{uid}b",{{filter:"saturate(.78) blur(0px) brightness(1) contrast(1)"}},{{filter:"saturate(.78) blur(30px) '
                  f'brightness(.34) contrast(.94)",duration:{f(26):.3f},ease:"power2.out"}},{t0:.3f});')
        if not _is_video(bg):                 # a still behind the card keeps moving: the footage helper's 0.55 %/s push
            js.append(f'tl.fromTo("#{eid} .{uid}b",{{scale:1}},{{scale:{1 + .0055 * dur:.5f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    # the measured transform, in its own order: perspective(5000px) rotateX(22) rotateY(23.3) rotateZ(-9.1). The card arrives small
    # and flat (scale .5, frontal), grows on a fast ease-out (v2: .71 .84 .89 .93 .97 of its final width at f3 / 5 / 7 / 9 / 11,
    # settled ~f21-27 = GSAP power3.out over 25 f: .71 .81 .88 .94 .98 projected) and turns into its pose f3 -> f17 (power2.inOut)
    js.append(f'(function(){{var e=document.querySelector("{k}");var o={{s:0,r:0}};function up(){{var s=o.s,r=o.r;'
              f'e.style.transform="rotateX("+(22*r).toFixed(3)+"deg) rotateY("+(23.3*r).toFixed(3)+"deg) rotateZ("+(-9.1*r).toFixed(3)+"deg) '
              f'scale("+(.5+.5*s).toFixed(4)+")";}}'
              f'tl.fromTo(o,{{s:0}},{{s:1,duration:{f(25):.3f},ease:"power3.out",onUpdate:up}},{t0:.3f});'
              f'tl.fromTo(o,{{r:0}},{{r:1,duration:{f(14):.3f},ease:"power2.inOut",onUpdate:up}},{t0 + f(3):.3f});'
              + (f'tl.to(o,{{s:0,r:0,duration:{f(23):.3f},ease:"power2.in",onUpdate:up}},{t0 + dur - f(23):.3f});' if (out and dur > 2.0) else "")
              + 'up();})();')
    js.append(f'tl.fromTo("{k}",{{opacity:0}},{{opacity:1,duration:{f(7):.3f},ease:"power1.inOut"}},{t0:.3f});')
    if out and dur > 2.0:
        to = t0 + dur - f(23)
        js.append(f'tl.to("{k}",{{opacity:0,duration:{f(7):.3f},ease:"none"}},{to + f(16):.3f});')
        if under:
            js.append(f'tl.to("#{eid} .{uid}b",{{filter:"saturate(.78) blur(0px) brightness(1) contrast(1)",duration:{f(21):.3f},ease:"power2.in"}},{to + f(2):.3f});')
    ctx.js.extend(js)


# ============================================================ 6. social post card
def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s.strip()]


def red_protocol_post(ctx, t0, dur, handle="@account", text="What the account posted, sentence one. Sentence two.", at=None, bg=None,
                      stage="portrait", dim=1.0, keywords=None, header=""):
    """a quoted social post. stage portrait (default): the speaker's picture (bg = the shot's own photo / clip) fills the band;
    a navy-black card (rgba(4,8,18,.62), radius 18) at x 782-1880 / y 150-630 fades in over 7 f, the handle (Inter 700 58 px)
    types ~1.3 letters a frame, sentence 1 (Inter Medium Italic 51 px, white) cascades word by word every 2 f, each later sentence
    (white 55 %) starts on a NEW line on its spoken word: at = [<s after the cut for sentence 2>, ...]; the picture and the card
    scale together as one layer, +0.23 %/s about the frame's top-right corner (1890, 120). stage space: a light card in a red
    orbit space, key words (keywords=[...]) under a red glow that becomes a ring, fade from / to black (~10 s)."""
    if stage == "space":
        return _post_space(ctx, t0, dur, handle, text, keywords, header)
    uid = ctx.uid("po")
    ox, oy = 1890, 120                                        # the one-layer push's centre (v1: the picture moves 0.235 %/s about it)
    if _ok(bg):
        _foot(ctx, bg, t0, dur, 4, push=.23, dim=dim, origin=f"{ox}px {oy}px")
    sents = _sentences(text) or [str(text)]
    ats = list(at) if isinstance(at, (list, tuple)) else ([at] if at is not None else [])
    body = []
    for si, s in enumerate(sents):
        cls = "rp-pw1" if si == 0 else "rp-pw2"
        body.append(" ".join(f'<span class="rp-pw {cls} {uid}s{si}">{E(w)}</span>' for w in s.split()))
    eid = ctx.clip(f'<div class="rp-post {uid}k"><div class="rp-ph">{_chars(handle, "rp-c " + uid + "h", zero=False)}</div>'
                   f'<div class="rp-pb">{"<br>".join(body)}</div></div>', t0, dur, 20)
    js = [f'tl.fromTo("#{eid} .{uid}k",{{opacity:0}},{{opacity:1,duration:{_f(7):.3f},ease:"none"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}k",{{scale:1}},{{scale:{1 + .0023 * dur:.5f},duration:{dur:.3f},ease:"none",'
          f'transformOrigin:"{ox - POST_X:.0f}px {oy - 150:.0f}px"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}h",{{opacity:0}},{{opacity:1,duration:{_f(2):.3f},stagger:{1 / (1.3 * FPS):.4f},ease:"none"}},{t0 + _f(1):.3f});',
          f'tl.fromTo("#{eid} .{uid}s0",{{opacity:0,y:2}},{{opacity:1,y:0,duration:{_f(2.5):.3f},stagger:{_f(2):.4f},ease:"power1.out"}},{t0 + _f(3):.3f});']
    nxt = t0 + max(_f(3) + len(sents[0].split()) * _f(2) + 1.2, 3.3)
    for si in range(1, len(sents)):
        ts = t0 + float(ats[si - 1]) if si - 1 < len(ats) and ats[si - 1] is not None else nxt
        js.append(f'tl.fromTo("#{eid} .{uid}s{si}",{{opacity:0}},{{opacity:1,duration:{_f(3):.3f},stagger:{_f(1.2):.4f},ease:"power1.out"}},{ts:.3f});')
        nxt = ts + len(sents[si].split()) * _f(1.2) + 2.2
    ctx.js.extend(js)


def _post_space(ctx, t0, dur, handle, text, keywords, header):
    """the v3 space stage: a light post card floating in a red orbit space (ours, drawn - never their render)"""
    uid = ctx.uid("ps")
    kw = [k.lower() for k in (keywords or [])]
    words = str(text or "").split()
    if not kw and words:
        kw = [max(words, key=len).lower()]
    body = " ".join(f'<span class="{"rp-kw" if _norm(w) in [_norm(k) for k in kw] else ""}">{E(w)}</span>' for w in words)
    r = random.Random(_seed(uid, text))
    rings = "".join(f'<div class="rp-orb" style="width:{d}px;height:{d}px;margin:-{d / 2}px 0 0 -{d / 2}px;{"filter:blur(3px);opacity:.6;" if k % 2 else ""}'
                    f'border-color:{"#5E3D49" if k % 2 else "#C83246"}"><i style="left:{r.uniform(5, 95):.0f}%;top:0"></i>'
                    f'<i style="left:0;top:{r.uniform(20, 80):.0f}%"></i></div>' for k, d in enumerate((900, 1300, 1700, 2200)))
    planes = "".join(f'<i class="rp-plane" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></i>'
                     for x, y, w, h in ((-120, 140, 560, 300), (1500, 660, 620, 340), (40, 720, 420, 220), (1380, 120, 480, 220)))
    hd = header or (handle if handle else "")
    eid = ctx.clip(f'<div class="rp-space"><i class="rp-spot" style="left:300px;top:200px"></i><i class="rp-spot" style="left:1300px;top:600px"></i>'
                   f'<div class="rp-orbs {uid}o">{rings}</div><div class="rp-scam {uid}c"><div class="rp-pcard {uid}k">'
                   f'<div class="rp-pch">{E(hd)} <b>&#8226;</b> <span>2h</span></div><div class="rp-pct">{body}</div><i class="rp-glow {uid}g"></i>'
                   f'</div></div><div class="rp-planes {uid}pl">{planes}</div><i class="rp-blk2 {uid}x"></i></div>', t0, dur, 14)
    D = max(dur, 3.0)
    ring_t = t0 + D * .87
    js = [f'tl.fromTo("#{eid} .{uid}x",{{opacity:1}},{{opacity:0,duration:{_f(18):.3f},ease:"none"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}o",{{rotation:0}},{{rotation:24,duration:{D:.3f},ease:"none"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}k",{{filter:"blur(10px)"}},{{filter:"blur(0px)",duration:{D * .22:.3f},ease:"power1.inOut"}},{t0 + D * .2:.3f});',
          f'tl.fromTo("#{eid} .{uid}c",{{scale:1.08}},{{scale:1,duration:{D * .6:.3f},ease:"sine.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}pl",{{x:-120}},{{x:60,duration:{D:.3f},ease:"none"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}g",{{x:0}},{{x:220,duration:{D * .5:.3f},ease:"sine.inOut"}},{t0 + D * .25:.3f});',
          f'tl.to("#{eid} .{uid}c",{{scale:2.6,duration:{D * .2:.3f},ease:"power2.in"}},{t0 + D * .67:.3f});',
          f'tl.to("#{eid} .{uid}g",{{className:"rp-glow rp-ring {uid}g",duration:0.01}},{ring_t:.3f});',
          f'tl.to("#{eid} .{uid}c,#{eid} .{uid}pl",{{filter:"blur(8px)",duration:{D * .1:.3f}}},{ring_t + .2:.3f});',
          f'tl.to("#{eid} .{uid}x",{{opacity:1,duration:{_f(20):.3f},ease:"none"}},{t0 + dur - _f(20):.3f});']
    ctx.js.extend(js)


# ============================================================ 7. name tag
def _face_box(src, at=0.6):
    """the biggest face in the picture as [x, y, size] fractions of the 1920 x 1080 frame (OpenCV, cover-fit like the renderer)"""
    try:
        import cv2
        # (bug, 2026-11-12: a member's tool folder under OneDrive\<Arabic name>: OpenCV cannot open a path with non-English letters
        # on Windows - cv2.imread gave None and the face model loaded EMPTY ('!empty()', swallowed below), so the name tag sat at
        # the frame centre.) cvsafe = the plain OpenCV calls on a plain path, a working read / plain-letter model copy on any other
        from studio import cvsafe
        if _is_video(src):
            cap = cv2.VideoCapture(src); cap.set(cv2.CAP_PROP_POS_MSEC, at * 1000); ok, fr = cap.read(); cap.release()
            if not ok:
                return None
        else:
            fr = cvsafe.imread(src)
        if fr is None:
            return None
        h, w = fr.shape[:2]
        k = max(W / w, H / h)
        fr = cv2.resize(fr, (int(w * k + .5), int(h * k + .5)))
        oy, ox = (fr.shape[0] - H) // 2, (fr.shape[1] - W) // 2
        fr = fr[oy:oy + H, ox:ox + W]
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        cas = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
        if cas is None:                    # the face model did not load (cvsafe warned once): no face box - the frame centre
            return None
        fs = cas.detectMultiScale(gray, 1.1, 6, minSize=(90, 90))
        if len(fs) == 0:
            return None
        x, y, fw, fh = max(fs, key=lambda b: b[2] * b[3])
        return [(x + fw / 2) / W, (y + fh / 2) / H, fh / H]
    except Exception:
        return None


def red_protocol_name_tag(ctx, t0, dur, name="FIRST LAST", role="Their role", layout="box", face=None, src=None):
    """a real person's first appearance, named (once per person; the name / role are parameters, never preset text).
    layout box (default): a square outline (2 px #D4D4D8 + dark hairlines) around the face, the name in Squada One 74 px spaced
    caps under it - letters appear centre-out ~2 a frame, fading 35 -> 100 % and tracking +0.10 -> +0.04 em; the box turns in
    from -40 deg / 32 % (back-out); the role (Montserrat 29 px) 1.7 s later. layout side: box 491 px, name 120 px left of it.
    layout lower: Poppins name + role bottom-left rising out of a mask. face = [x, y, size] fractions of the frame (centre of the
    face, face height) - default: found in src (the shot's own picture), else the frame centre."""
    uid = ctx.uid("nt")
    nm = str(name or "").upper()
    if layout == "lower":
        bo1, bo2 = _base_off("pop7", 66, 80), _base_off("pop6", 52, 64)
        eid = ctx.clip(f'<div class="rp-low1" style="top:{849 - bo1:.1f}px;height:{bo1 + 7:.1f}px"><div class="{uid}a">{E(nm)}</div></div>'
                       f'<div class="rp-low2" style="top:{915 - bo2:.1f}px;height:{942 - 915 + bo2:.1f}px"><div class="{uid}b">{E(role)}</div></div>',
                       t0, dur, 22)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}a",{{y:28,opacity:0,filter:"blur(4px)"}},{{y:0,opacity:1,filter:"blur(0px)",duration:{_f(7):.3f},'
                      f'ease:"expo.out"}},{t0 + _f(2):.3f});')
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}b",{{y:68}},{{y:0,duration:{_f(11):.3f},ease:"expo.out"}},{t0 + _f(12):.3f});')
        return
    fb = face if isinstance(face, (list, tuple)) and len(face) >= 2 else (_face_box(src) if _ok(src) else None)
    side = layout == "side"
    if side:
        size = 491.0
        if fb:
            size = max(380.0, min(560.0, (fb[2] if len(fb) > 2 else .3) * H * 1.5))
            bx, by = fb[0] * W - size / 2, fb[1] * H - size / 2
        else:
            bx, by = .48 * W, .136 * H
    else:
        size = 581.0
        if fb:
            size = max(420.0, min(640.0, (fb[2] if len(fb) > 2 else .35) * H * 1.5))
            bx, by = fb[0] * W - size / 2, fb[1] * H - size / 2
        else:
            bx, by = (W - size) / 2, 150.0
    by = max(BT + 8, min(by, BB - size - (8 if side else 120)))       # inside the band (the name + role below the box too)
    bx = max(40, min(bx, W - size - 40))
    if side:
        nsz, cap_y = 120, by + 70
        npos = f"right:{W - bx + 27:.0f}px;text-align:right"
    else:
        nsz, cap_y = 74, by + size + 18
        npos = f"left:{bx + size / 2 - 900:.0f}px;width:1800px;text-align:center"
    ntop = cap_y - _base_off("squada", nsz, nsz) + _cap("squada", nsz)
    nlen = len(nm)
    order = sorted(range(nlen), key=lambda i: (abs(i - (nlen - 1) / 2.0), i))
    letters = "".join(f'<span class="rp-nl {uid}l{i}">{"&nbsp;" if c == " " else _zeros(c)}</span>' for i, c in enumerate(nm))
    rtop = nsz * .8325 + 13 - (_base_off("mont", 29, 34) - _cap("mont", 29))      # role cap top 13 px under the name's baseline
    role_html = (f'<div class="rp-role {uid}r" style="top:{rtop:.1f}px;{"left:0;right:auto" if side else ""}">{E(role)}</div>') if role else ""
    tag = (f'<div class="rp-nwrap" style="{npos};top:{ntop:.1f}px"><div class="rp-nm1 {uid}n" style="font-size:{nsz}px">'
           f'<span class="rp-nin">{letters}{role_html}</span></div></div>')
    eid = ctx.clip(f'<i class="rp-fbox {uid}x" style="left:{bx:.0f}px;top:{by:.0f}px;width:{size:.0f}px;height:{size:.0f}px"></i>{tag}', t0, dur, 22)
    tn = t0 + _f(15 if side else 7)
    tb = t0 + _f(12 if side else 21)
    js = [f'tl.set("#{eid} .rp-nl",{{opacity:0}},{t0:.3f});']
    for rank, i in enumerate(order):
        js.append(f'tl.set("#{eid} .{uid}l{i}",{{opacity:1}},{tn + _f(rank / 2.0):.3f});')
    js.append(f'tl.fromTo("#{eid} .{uid}n",{{opacity:.35,letterSpacing:"0.10em"}},{{opacity:1,letterSpacing:"0.04em",duration:{_f(25):.3f},ease:"power2.out"}},{tn:.3f});')
    rot0 = 45 if side else -40
    js.append(f'tl.fromTo("#{eid} .{uid}x",{{opacity:0}},{{opacity:1,duration:{_f(3):.3f}}},{tb:.3f});')
    js.append(f'tl.fromTo("#{eid} .{uid}x",{{scale:.32}},{{scale:1,duration:{_f(31):.3f},ease:"power3.out"}},{tb:.3f});')
    js.append(f'tl.fromTo("#{eid} .{uid}x",{{rotation:{rot0}}},{{rotation:0,duration:{_f(31):.3f},ease:"back.out({1.2 if side else 2.6})"}},{tb:.3f});')
    if role:     # the role pops 1.7 s after the name (v3_w1: name 28.4 s, role 30.1 s)
        js.append(f'tl.fromTo("#{eid} .{uid}r",{{opacity:0}},{{opacity:1,duration:{_f(6):.3f},ease:"none"}},{tn + 1.7:.3f});')
    ctx.js.extend(js)


# ============================================================ 8. red type (date / title / count)
def red_protocol_red_type(ctx, t0, dur, text="", mode="date", value=None, caption="", x=None, y=None):
    """a spoken date, amount or count in flat red Squada One, timed to its word (zeros slashed like the reference).
    text = the date / amount exactly as spoken - no preset: an empty text (or a count with no value) draws nothing.
    mode date (default): 148 px #E10A1A in an empty area (x / y = left / cap top in px, default 772 / 492), typed per character
    (f0, then ~2.5 f a letter, +5 f after a space), each fading 40 -> 65 -> 92 -> 100 % in 3 f; holds to the cut.
    mode title: up to 278 px #CE1B0F across the top of the band, typed ~1.2 letters a frame, each popping in.
    mode count: value (a number) counts up in 30 f (N (1 - (1 - t)^2.5)) at 370 px, centred, its colour running #E9B0B8 ->
    #CB0012; caption (Montserrat 800 italic caps 76 px #EEB4A1) revealed centre-out under it."""
    uid = ctx.uid("rt")
    if mode == "count":
        v = value if value not in (None, "") else text
        if v in (None, "") or not str(v).strip():
            return
        return _red_count(ctx, t0, dur, v, caption, uid)
    s = str(text or "").upper().strip()
    if not s:
        return
    if mode == "title":
        size = 278.0
        wdt = _tw(s, "squada", size, ls=.03)
        if wdt > 1755:
            size = size * 1755 / wdt
        ctop = 170 if y is None else float(y)
        top = ctop - (_base_off("squada", size, size) - _cap("squada", size))
        eid = ctx.clip(f'<div class="rp-rtt" style="top:{top:.1f}px;font-size:{size:.1f}px">{_chars(s, "rp-c " + uid + "c")}</div>', t0, dur, 21)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{opacity:0}},{{opacity:1,duration:0.001,stagger:{1 / (1.2 * FPS):.4f}}},{t0:.3f});')
        return
    size = 148.0
    xl = 772 if x is None else float(x)
    ctop = 492 if y is None else float(y)
    top = ctop - (_base_off("squada", size, size) - _cap("squada", size))
    eid = ctx.clip(f'<div class="rp-rtd" style="left:{xl:.0f}px;top:{top:.1f}px">{_chars(s, "rp-c " + uid + "c")}</div>', t0, dur, 21)
    # (per-letter timing: the letters in document order, spaces excluded)
    js = [f'tl.set("#{eid} .{uid}c",{{opacity:0}},{t0:.3f});',
          f'(function(){{var L=document.querySelectorAll("#{eid} .{uid}c");var ts=[{",".join(_type_times(s))}];'
          f'for(var i=0;i<L.length&&i<ts.length;i++){{tl.set(L[i],{{opacity:.4}},{t0:.3f}+ts[i]);'
          f'tl.to(L[i],{{opacity:1,duration:{_f(3):.3f},ease:"power1.out"}},{t0:.3f}+ts[i]);}}}})();']
    ctx.js.extend(js)


def _type_times(s):
    """seconds after the start for every letter of s (spaces excluded): f0, then ~2.5 f a letter, +5 f after a space"""
    out, f, first, sp = [], 0.0, True, False
    for c in s:
        if c == " ":
            sp = True; continue
        if not first:
            f += 5.0 if sp else 2.5
        out.append(f"{round(f) / FPS:.4f}")
        first, sp = False, False
    return out


def _red_count(ctx, t0, dur, value, caption, uid):
    try:
        v = float(str(value).replace(",", "").replace(" ", "").replace(" ", ""))
    except ValueError:
        v = 0.0
    dec = len(str(value).split(".")[1]) if "." in str(value) else 0
    size = 370
    top = .34 * H - (_base_off("squada", size, size) - _cap("squada", size))
    cap_top = .34 * H + _cap("squada", size) + 13
    ctop = cap_top - (_base_off("monti", 76, 80) - _cap("monti", 76))
    cols = json.dumps([[f, c] for f, c in COUNT_COLS])
    eid = ctx.clip(f'<div class="rp-cnt {uid}n" style="top:{top:.1f}px">0</div>'
                   + (f'<div class="rp-cap {uid}c" style="top:{ctop:.1f}px">{E(str(caption).upper())}</div>' if caption else ""), t0, dur, 21)
    js = [f'tl.fromTo("#{eid} .{uid}n",{{opacity:0}},{{opacity:1,duration:{_f(5):.3f},ease:"none"}},{t0 + _f(1):.3f});',
          f'(function(){{var e=document.querySelector("#{eid} .{uid}n");var C={cols};var o={{t:0}};'
          f'function hx(c){{return[parseInt(c.substr(1,2),16),parseInt(c.substr(3,2),16),parseInt(c.substr(5,2),16)];}}'
          f'function col(f){{if(f<=C[0][0])return C[0][1];for(var i=1;i<C.length;i++){{if(f<=C[i][0]){{var a=hx(C[i-1][1]),b=hx(C[i][1]),'
          f'k=(f-C[i-1][0])/(C[i][0]-C[i-1][0]);return"rgb("+Math.round(a[0]+(b[0]-a[0])*k)+","+Math.round(a[1]+(b[1]-a[1])*k)+","+Math.round(a[2]+(b[2]-a[2])*k)+")";}}}}return C[C.length-1][1];}}'
          f'function fmt(x){{var s=x.toFixed({dec}),p=s.split(".");p[0]=p[0].replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,"\\u0001");s=p.join(".");'
          f'return s.replace(/0/g,"\\u0002").replace(/1/g,"\\u0003").replace(/\\u0001/g,"<i class=\\"rp-th\\"></i>")'
          f'.replace(/\\u0002/g,"<span class=\\"rpz\\">0</span>").replace(/\\u0003/g,"<span class=\\"rp1\\">1</span>");}}'
          f'function up(){{var f=o.t*{FPS:g};var k=Math.max(0,Math.min(1,(f-2)/30));var n={v}*(1-Math.pow(1-k,2.5));e.innerHTML=fmt(n);e.style.color=col(f);}}'
          f'tl.fromTo(o,{{t:0}},{{t:{dur:.3f},duration:{dur:.3f},ease:"none",onUpdate:up}},{t0:.3f});up();}})();']
    if caption:
        js.append(f'tl.fromTo("#{eid} .{uid}c",{{clipPath:"inset(0 50% 0 50%)"}},{{clipPath:"inset(0 0% 0 0%)",duration:{_f(8):.3f},ease:"power2.out"}},'
                  f'{t0 + _f(6):.3f});')
    ctx.js.extend(js)


# ============================================================ 9. the red world (our own canvas scenes)
WORLD_JS = r"""window.RPW=window.RPW||(function(){
var W=1920,H=1080,BT=138,BB=942,SP=null,SC={};
function R(s){return function(){s|=0;s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
function hs(a,b){var h=(Math.imul(a|0,374761393)+Math.imul(b|0,668265263))|0;h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967296;}
function cv(w,h){var c=document.createElement("canvas");c.width=w;c.height=h;return c;}
function sm(x){x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);}
function sprites(){if(SP)return SP;SP={};var tones=["#B60A0C","#E98580","#FEB5AD"],n=48,r=R(91),a=cv(12*n,48),g=a.getContext("2d");
 for(var t=0;t<3;t++){g.fillStyle=tones[t];for(var k=0;k<n;k++){for(var y=0;y<7;y++)for(var x=0;x<5;x++){if(r()<0.46)g.fillRect(k*12+1+x*2,t*16+1+y*2,2,2);}}}
 SP.glyph=a;SP.n=n;
 function gl(c0,c1,s){var c=cv(128,128),q=c.getContext("2d"),gr=q.createRadialGradient(64,64,0,64,64,64);gr.addColorStop(0,c0);gr.addColorStop(s,c1);gr.addColorStop(1,"rgba(0,0,0,0)");q.fillStyle=gr;q.fillRect(0,0,128,128);return c;}
 SP.hot=gl("rgba(255,236,232,1)","rgba(252,172,165,.5)",.2);SP.red=gl("rgba(233,133,128,.85)","rgba(182,10,12,.4)",.25);SP.deep=gl("rgba(150,10,12,.5)","rgba(71,8,10,.28)",.45);
 return SP;}
function glyph(g,k,tone,x,y,s,a){if(a<=0.01)return;g.globalAlpha=Math.min(1,a);g.drawImage(SP.glyph,(k%SP.n)*12,tone*16,12,16,x-s*.375,y-s*.5,s*.75,s);}
function spr(g,img,x,y,r,a){if(a<=0.01)return;g.globalAlpha=Math.min(1,a);g.drawImage(img,x-r,y-r,r*2,r*2);}
function base(g,c1,c2,x,y){var gr=g.createRadialGradient(x||W/2,y||H*.48,40,x||W/2,y||H*.48,1150);gr.addColorStop(0,c1);gr.addColorStop(1,c2);g.globalAlpha=1;g.globalCompositeOperation="source-over";g.fillStyle=gr;g.fillRect(0,0,W,H);}
SC.corridor={init:function(r){var S=[];for(var k=0;k<4200;k++){var side=r()<.5?-1:1,rk=(r()*28)|0;
  S.push({x:side*(1.55+r()*.14),y:-1.75+3.1*r(),z:rk*.5+r()*.1,b:.25+.75*r(),t:r()<.012?2:(r()<.07?1:0),ph:r()*6.28});}
 var Q=[];for(var q1=0;q1<90;q1++){var sd=r()<.5?-1:1;Q.push({x:sd*(1.56+r()*.1),y:-1.6+2.9*r(),z:r()*14,w:.02+.05*r(),h:.015+.03*r(),a:.12+.25*r()});}
 var K=[];for(var q=0;q<56;q++)K.push({side:q%2?1:-1,z:(q>>1)*.5+.25,a:.08+.12*r()});
 var F=[];for(var j=0;j<150;j++)F.push({x:(r()*2-1)*1.45,z:r()*14,b:.3+.7*r()});
 var cw=220,ch=Math.round(H*.53-BT+120),c=cv(cw,ch),q2=c.getContext("2d");
 var gw=q2.createLinearGradient(0,0,cw,0);gw.addColorStop(0,"rgba(150,8,10,0)");gw.addColorStop(.5,"rgba(170,14,16,.2)");gw.addColorStop(1,"rgba(150,8,10,0)");q2.fillStyle=gw;q2.fillRect(0,0,cw,ch);
 var gx=q2.createLinearGradient(cw/2-30,0,cw/2+30,0);gx.addColorStop(0,"rgba(190,12,16,0)");gx.addColorStop(.3,"rgba(205,18,22,.33)");gx.addColorStop(.5,"rgba(232,36,36,.5)");gx.addColorStop(.7,"rgba(205,18,22,.33)");gx.addColorStop(1,"rgba(190,12,16,0)");
 q2.fillStyle=gx;q2.fillRect(cw/2-30,0,60,ch);
 var fv=q2.createLinearGradient(0,0,0,ch);fv.addColorStop(0,"rgba(0,0,0,.85)");fv.addColorStop(.35,"rgba(0,0,0,1)");fv.addColorStop((ch-210)/ch,"rgba(0,0,0,.9)");fv.addColorStop(1,"rgba(0,0,0,0)");
 q2.globalCompositeOperation="destination-in";q2.fillStyle=fv;q2.fillRect(0,0,cw,ch);
 return{S:S,Q:Q,K:K,F:F,L:14,col:c};},
 draw:function(g,u,D,P){base(g,"#160203","#050001",W*.5,H*.58);var vx=W*(.33+.37*sm(u/3.5)),vy=H*.53,f=760,cz=u*1.9,L=P.L,bot=vy+6;
 g.globalCompositeOperation="lighter";spr(g,SP.deep,W*.5,H*.5,1150,.22);spr(g,SP.deep,vx,vy,820,.7);spr(g,SP.deep,vx,vy+120,520,.6);spr(g,SP.deep,vx,BT+60,340,.45);spr(g,SP.deep,vx,BB-40,640,.45);
 g.lineWidth=2;g.strokeStyle="#8E0C10";for(var q=0;q<P.K.length;q++){var e=P.K[q],z=((e.z-cz)%L+L)%L+.3,s=f/z,x=vx+e.side*1.6*s*.9;if(x<-4||x>W+4)continue;
  g.globalAlpha=Math.min(1,1.8/z)*e.a;g.beginPath();g.moveTo(x,Math.max(BT,vy-1.75*s*.85));g.lineTo(x,Math.min(BB,vy+1.35*s*.85));g.stroke();}
 for(var i0=0;i0<P.Q.length;i0++){var b0=P.Q[i0],z0=((b0.z-cz)%L+L)%L+.3,s0=f/z0,x0=vx+b0.x*s0*.9,y0=vy+b0.y*s0*.85;if(x0<-40||x0>W+40||y0<BT-40||y0>BB+40)continue;
  g.globalAlpha=Math.min(1,1.6/z0)*b0.a;g.fillStyle="#A00A0D";g.fillRect(x0,y0,Math.max(2,b0.w*s0),Math.max(2,b0.h*s0));}
 var cols=["#B60A0C","#E98580","#FCACA5"];
 for(var i=0;i<P.S.length;i++){var o=P.S[i],z1=((o.z-cz)%L+L)%L+.3,s1=f/z1,x1=vx+o.x*s1*.9,y1=vy+o.y*s1*.85;if(x1<-6||x1>W+6||y1<BT-6||y1>BB+6)continue;
  var sz=1.6+2.4*Math.min(1,1.8/z1);g.globalAlpha=Math.min(1,2.8/z1)*o.b*(.6+.4*Math.sin(u*3+o.ph));g.fillStyle=cols[o.t];g.fillRect(x1,y1,sz,sz);}
 g.globalAlpha=1;g.drawImage(P.col,vx-110,BT);spr(g,SP.red,vx,bot-60,150,.2);
 for(var k=0;k<11;k++){var z2=((k*1.25-cz*.9)%13.75+13.75)%13.75+.55,s2=f/z2,y2=vy-1.05*s2*.85,len=.27*s2,hh=Math.max(1.5,.011*s2);if(y2<BT-2||y2>bot-26)continue;
  var nr=Math.min(1,1.25/z2);g.globalAlpha=Math.min(.95,.3+.8*nr);g.fillStyle=nr>.55?"#FFD2CC":(nr>.28?"#FF7468":"#D8343A");g.fillRect(vx-len/2,y2,len,hh);}
 g.fillStyle="#9A0A0E";for(var k2=0;k2<P.F.length;k2++){var e2=P.F[k2],z4=((e2.z-cz)%L+L)%L+.4,s4=f/z4,y4=vy+.6*s4,x4=vx+e2.x*s4*.9;if(y4>BB+2||y4<bot-4||x4<-10||x4>W+10)continue;
  g.globalAlpha=Math.min(.5,1.1/z4)*e2.b*.7;g.fillRect(x4-.02*s4,y4,.04*s4,Math.max(1,.006*s4));}
 var gf=g.createLinearGradient(vx-70,0,vx+70,0);gf.addColorStop(0,"rgba(200,24,26,0)");gf.addColorStop(.5,"rgba(200,24,26,.1)");gf.addColorStop(1,"rgba(200,24,26,0)");g.globalAlpha=1;g.fillStyle=gf;g.fillRect(vx-70,bot,140,BB-bot);
 g.fillStyle="#D0303A";for(var j2=0;j2<12;j2++){var z3=((j2*1.17-cz)%14+14)%14+.3,s3=f/z3,y3=vy+s3*.6;if(y3>BB+4||y3<bot)continue;g.globalAlpha=Math.min(.7,1.2/z3);var hl=Math.min(60,.03*s3+6);g.fillRect(vx-hl/2,y3,hl,Math.max(1.2,.004*s3));}
 g.globalCompositeOperation="source-over";g.globalAlpha=1;}};
SC.burst={init:function(r){var A=[];for(var i=0;i<34;i++){var a0=i<16?((r()<.5?0:Math.PI)+(r()-.5)*1.2):r()*6.283;
  A.push({a:a0,off:r()*1150,len:7+((r()*9)|0),k:(r()*48)|0,sp:430+r()*110,s0:.85+.3*r(),hot:r()<.55,w:.5+.5*r()});}
 var C=[];for(var j=0;j<380;j++){var rr=Math.sqrt(r())*125,aa=r()*6.283;C.push({x:Math.cos(aa)*rr,y:Math.sin(aa)*rr*.9,k:(r()*48)|0,s:6+r()*8,b:.45+.55*r(),t:r()<.14?2:(r()<.42?1:0),ph:r()*6.28});}
 var B=[];for(var j2=0;j2<60;j2++)B.push({a:r()*6.283,off:r()*1100,sp:300+r()*350,s:3+r()*7,t:r()<.2});return{A:A,C:C,B:B};},
 draw:function(g,u,D,P){base(g,"#120202","#050001");var cx=W*.5,cy=H*.48;g.globalCompositeOperation="lighter";spr(g,SP.deep,cx,cy,760,1);spr(g,SP.deep,cx,cy,1100,.18);
 var cols=["#B60A0C","#E98580","#FCACA5"];
 for(var j=0;j<P.C.length;j++){var c=P.C[j];glyph(g,c.k,c.t,cx+c.x,cy+c.y,c.s,c.b*(.7+.3*Math.sin(u*9+c.ph)));}
 for(var i2=0;i2<P.A.length;i2++){var o2=P.A[i2],ca2=Math.cos(o2.a),sa2=Math.sin(o2.a),head=((o2.off+o2.sp*u)%1250)+80;
  var sz=(16+24*Math.min(1,head/900))*o2.s0,gap=sz*.95,n=o2.len;
  var al0=Math.min(1,head/240)*Math.max(0,1-head/1250);if(al0<=.01)continue;
  var tl=Math.min(head-60,n*gap+60),x0=cx+ca2*(head-tl),y0=cy+sa2*(head-tl),x1=cx+ca2*head,y1=cy+sa2*head;
  var gr=g.createLinearGradient(x0,y0,x1,y1);gr.addColorStop(0,"rgba(182,10,12,0)");gr.addColorStop(1,"rgba(210,30,32,"+(.5*al0*o2.w).toFixed(3)+")");
  g.globalAlpha=1;g.strokeStyle=gr;g.lineWidth=Math.max(2,sz*.35);g.beginPath();g.moveTo(x0,y0);g.lineTo(x1,y1);g.stroke();
  for(var k=0;k<n;k++){var rr2=head-k*gap;if(rr2<70)break;var x=cx+ca2*rr2,y=cy+sa2*rr2;if(y<BT-60||y>BB+60||x<-60||x>W+60)continue;
   var tone=(k==0&&o2.hot)?2:(k<3?1:0),s2=k==0?sz*1.15:sz*(1-k*.03);
   glyph(g,(o2.k+k)%48,tone,x,y,s2,Math.min(1,1.2*al0*(1-k/(n+1)))*(.65+.35*hs(i2*31+k,(u*8)|0)));
   if(k==0&&o2.hot)spr(g,SP.hot,x,y,sz*.9,.5*al0);}}
 for(var b=0;b<P.B.length;b++){var o3=P.B[b],r3=((o3.off+o3.sp*u)%1150)+60,x3=cx+Math.cos(o3.a)*r3,y3=cy+Math.sin(o3.a)*r3;g.globalAlpha=Math.max(0,1-r3/1200)*.5;g.fillStyle=o3.t?"#FCACA5":"#B60A0C";g.fillRect(x3-o3.s/2,y3-o3.s/2,o3.s*(1+r3/500),o3.s);}
 g.globalAlpha=.7;g.strokeStyle="#D83A3A";g.lineWidth=2;g.beginPath();g.arc(cx,cy,290,u*.25,u*.25+6.0);g.stroke();
 g.globalAlpha=.6;g.lineWidth=1.5;g.strokeStyle="#E98580";g.beginPath();g.arc(cx,cy,150,-u*.4,-u*.4+5.4);g.stroke();
 g.globalAlpha=.45;g.beginPath();g.arc(cx,cy,108,u*.6,u*.6+4.6);g.stroke();
 g.globalAlpha=.6;g.lineWidth=1;g.strokeStyle="#E98580";g.beginPath();for(var k4=0;k4<36;k4++){var an=k4/36*6.283+u*.25;g.moveTo(cx+Math.cos(an)*278,cy+Math.sin(an)*278);g.lineTo(cx+Math.cos(an)*286,cy+Math.sin(an)*286);}g.stroke();
 g.globalAlpha=.3;g.strokeStyle="rgba(182,10,12,.8)";g.lineWidth=1.5;g.beginPath();g.arc(cx,cy,470,-u*.15,-u*.15+5.9);g.stroke();
 spr(g,SP.red,cx,cy,250,.45);g.globalCompositeOperation="source-over";g.globalAlpha=1;}};
SC.shaft={init:function(r){var S=[];for(var i=0;i<20;i++)S.push({x:(r()-.5)*.2*W,y0:r()*H*1.4,v:40+r()*70,rad:10+r()*34});var Q=[];for(var j=0;j<560;j++)Q.push({x:r()<.5?r()*.37*W:W-r()*.37*W,y:BT+r()*(BB-BT),k:(r()*48)|0,t:r()<.08?2:(r()<.4?1:0),s:10+r()*12,b:.2+.8*r()});return{S:S,Q:Q};},
 draw:function(g,u,D,P){base(g,"#120202","#050001");var sc=1.06-.014*u,cx=W/2,cy=H/2;g.save();g.translate(cx,cy);g.scale(sc,sc);g.translate(-cx,-cy);g.globalCompositeOperation="lighter";
 for(var j=0;j<P.Q.length;j++){var o=P.Q[j];glyph(g,o.k,o.t,o.x,o.y,o.s,o.b*(.45+.55*hs(j,(u*5)|0))*.65);}
 var bw=W*.09,gr=g.createLinearGradient(cx-bw,0,cx+bw,0);gr.addColorStop(0,"rgba(182,10,12,0)");gr.addColorStop(.3,"rgba(182,10,12,.42)");gr.addColorStop(.5,"rgba(240,90,85,.85)");gr.addColorStop(.7,"rgba(182,10,12,.42)");gr.addColorStop(1,"rgba(182,10,12,0)");
 g.globalAlpha=1;g.fillStyle=gr;g.fillRect(cx-bw,BT-80,bw*2,BB-BT+160);spr(g,SP.red,cx,BB-40,440,.75);g.globalCompositeOperation="source-over";
 for(var i=0;i<P.S.length;i++){var s=P.S[i],y=((s.y0+s.v*u)%(H*1.4))-H*.2,x=cx+s.x,gg=g.createRadialGradient(x-s.rad*.35,y-s.rad*.35,s.rad*.1,x,y,s.rad);gg.addColorStop(0,"#5a2226");gg.addColorStop(.6,"#1a0507");gg.addColorStop(1,"#070102");g.globalAlpha=1;g.fillStyle=gg;g.beginPath();g.arc(x,y,s.rad,0,6.283);g.fill();g.strokeStyle="rgba(240,110,100,.5)";g.lineWidth=1.5;g.beginPath();g.arc(x,y,s.rad-1,-1.2,.6);g.stroke();}
 var mg=g.createLinearGradient(0,BB-280,0,BB);mg.addColorStop(0,"rgba(90,8,10,0)");mg.addColorStop(1,"rgba(120,14,16,.55)");g.fillStyle=mg;g.fillRect(0,BB-280,W,280);g.restore();g.globalAlpha=1;}};
SC.debris={init:function(r){var I=[];for(var i=0;i<95;i++)I.push({x:r()*W*1.3,y:r()*H*1.3,z:.3+.7*r(),k:(r()*3)|0,s:6+r()*38,rot:r()*6.28,vr:(r()-.5)*1.2});return{I:I};},
 draw:function(g,u,D,P){base(g,"#1a0304","#050001",W*.55,H*.6);g.globalCompositeOperation="lighter";spr(g,SP.deep,W*.55,H*.6,900,.9);spr(g,SP.deep,W*.2,H*.3,600,.6);g.globalCompositeOperation="source-over";var L=W*1.3,M=H*1.3;
 for(var i=0;i<P.I.length;i++){var o=P.I[i],sp=110*o.z,x=((o.x-sp*u)%L+L)%L-W*.15,y=((o.y-sp*.55*u)%M+M)%M-H*.15,s=o.s*(.5+o.z);g.save();g.translate(x,y);g.rotate(o.rot+o.vr*u);g.globalAlpha=.35+.65*o.z;
  if(o.k==0){g.fillStyle="#3a0608";g.beginPath();g.moveTo(-s,s*.5);g.lineTo(s*.9,-s*.2);g.lineTo(-s*.2,-s*.8);g.closePath();g.fill();g.strokeStyle="rgba(233,133,128,.55)";g.lineWidth=1;g.stroke();}
  else if(o.k==1){g.fillStyle="#2a0406";g.fillRect(-s/2,-s/2,s,s);g.fillStyle="rgba(182,10,12,.55)";g.fillRect(-s/2,-s/2,s,s*.28);}
  else{var gg=g.createRadialGradient(-s*.3,-s*.3,1,0,0,s*.6);gg.addColorStop(0,"#7a1a1c");gg.addColorStop(1,"#120203");g.fillStyle=gg;g.beginPath();g.arc(0,0,s*.6,0,6.283);g.fill();}g.restore();}
 g.globalAlpha=1;}};
SC.tower={init:function(r){var C=[];for(var i=0;i<1300;i++)C.push({u:r(),v:r(),b:r(),f:r()<.15});var K=[];for(var j=0;j<34;j++)K.push({x:r()*(W+600),y:BT-40+r()*520,r:110+r()*260,v:10+r()*22,a:.35+.5*r()});return{C:C,K:K};},
 draw:function(g,u,D,P){base(g,"#240305","#070102",W*.5,H*.3);g.globalCompositeOperation="lighter";for(var j=0;j<P.K.length;j++){var k=P.K[j];spr(g,SP.deep,((k.x+k.v*u)%(W+600))-300,k.y,k.r,k.a);}g.globalCompositeOperation="source-over";
 var x0=W*.41,x1=W*.59,top=BT-60,bx0=W*.37,bx1=W*.63;g.globalAlpha=1;g.fillStyle="#0b0102";g.beginPath();g.moveTo(x0,top);g.lineTo(x1,top);g.lineTo(bx1,BB+40);g.lineTo(bx0,BB+40);g.closePath();g.fill();g.globalCompositeOperation="lighter";
 for(var i=0;i<P.C.length;i++){var c=P.C[i],yy=top+(BB+40-top)*c.v,w0=x0+(bx0-x0)*c.v,w1=x1+(bx1-x1)*c.v,xx=w0+(w1-w0)*c.u;g.globalAlpha=c.b*(c.f?(.5+.5*hs(i,(u*4)|0)):.5)*.8;g.fillStyle=c.b>.93?"#FCACA5":"#B60A0C";g.fillRect(xx,yy,5,3);}
 g.globalCompositeOperation="source-over";var mg=g.createLinearGradient(0,BB-230,0,BB);mg.addColorStop(0,"rgba(80,6,8,0)");mg.addColorStop(1,"rgba(110,12,14,.6)");g.globalAlpha=1;g.fillStyle=mg;g.fillRect(0,BB-230,W,230);}};
SC.glyphs={init:function(r){var G=[];for(var i=0;i<1150;i++)G.push({c:(r()*60)|0,y:BT-20+r()*(BB-BT+40),k:(r()*48)|0,t:r()<.05?2:(r()<.4?1:0),s:22+r()*24,b:.3+.7*r()});return{G:G};},
 draw:function(g,u,D,P){g.globalAlpha=1;g.globalCompositeOperation="source-over";g.fillStyle="#050001";g.fillRect(0,0,W,H);var off=u*220,cw=64,L=60*cw;
 for(var p=0;p<12;p++){var gx=((p*5*cw-off)%L+L)%L-cw*2;g.fillStyle="#0A0B20";g.fillRect(gx,BT,cw*.7,BB-BT);}g.globalCompositeOperation="lighter";
 for(var i=0;i<P.G.length;i++){var o=P.G[i];if(o.c%5==0)continue;var x=((o.c*cw-off)%L+L)%L-cw*2;if(x<-60||x>W+60)continue;glyph(g,o.k,o.t,x,o.y,o.s,o.b*(.6+.4*hs(i,(u*9)|0)));if(o.t==2)spr(g,SP.hot,x,o.y,o.s*.9,.35);}
 g.globalCompositeOperation="source-over";g.globalAlpha=1;}};
SC.network={init:function(r){var N=[],C=[];for(var c=0;c<8;c++)C.push({x:W*(.12+.76*r()),y:BT+70+(BB-BT-140)*r()});for(var i=0;i<170;i++){var cc=C[(r()*C.length)|0];N.push({x:cc.x+(r()+r()+r()-1.5)*170,y:cc.y+(r()+r()+r()-1.5)*120,s:.5+r(),ph:r()*6.28});}
 var E=[];for(var a=0;a<N.length;a++)for(var b=a+1;b<N.length;b++){var dx=N[a].x-N[b].x,dy=N[a].y-N[b].y;if(dx*dx+dy*dy<14400&&r()<.55)E.push([a,b]);}for(var k=0;k<14;k++)E.push([(r()*N.length)|0,(r()*N.length)|0]);return{N:N,E:E};},
 draw:function(g,u,D,P,cfg){base(g,"#120202","#050001");var ex=(cfg.explode&&D>2.6)?Math.max(0,(u-(D-2.2))/2.0):0,cx=W/2,cy=H*.48;
 var Q=P.N.map(function(n){var x=n.x+Math.sin(u*.6+n.ph)*14+u*18,y=n.y+Math.cos(u*.5+n.ph)*10;if(ex>0){var dx=x-cx,dy=y-cy,d=Math.sqrt(dx*dx+dy*dy)+1,e=ex*ex*(900+300*n.s);x+=dx/d*e;y+=dy/d*e;}return[x,y];});
 g.globalCompositeOperation="lighter";g.lineWidth=1;g.strokeStyle="rgba(214,40,40,.45)";g.globalAlpha=Math.max(0,1-ex*1.5);g.beginPath();for(var j=0;j<P.E.length;j++){var a=Q[P.E[j][0]],b=Q[P.E[j][1]];g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);}g.stroke();
 for(var i=0;i<Q.length;i++){var p=Q[i],n=P.N[i];spr(g,SP.red,p[0],p[1],10+8*n.s,.7*(1-ex*.6));spr(g,SP.hot,p[0],p[1],3+3*n.s,.95*(1-ex*.5));}
 if(ex>0&&ex<.4)spr(g,SP.hot,cx,cy,400*ex/.4,(.4-ex)/.4*.6);g.globalCompositeOperation="source-over";g.globalAlpha=1;}};
SC.particles={init:function(r){var P=[],cx=W*.47,cy=H*.5,S=1.08,Q=[[-120,330],[-150,200],[-190,80],[-205,-40],[-190,-150],[-140,-235],[-60,-280],[30,-285],[110,-255],[165,-195],[190,-120],[195,-60],[205,-20],[200,10],[215,60],[245,105],[215,125],[205,140],[215,165],[205,180],[212,200],[195,220],[190,250],[160,280],[100,290],[70,330],[60,420],[-110,420]];
 function inside(x,y){var c=false;for(var i=0,j=Q.length-1;i<Q.length;j=i++){var a=Q[i],b=Q[j];if(((a[1]>y)!=(b[1]>y))&&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]))c=!c;}return c;}
 while(P.length<3000){var x=-215+r()*470,y=-290+r()*715;if(!inside(x,y))continue;P.push({x:cx+x*S,y:cy+y*S*.86,b:Math.max(.15,Math.min(1,.55+x/520+(r()-.5)*.3)),tb:.2+.8*((x+215)/470)+r()*.12,vx:-(40+r()*140),vy:(r()-.5)*60,s:1.4+r()*1.8});}return{P:P};},
 draw:function(g,u,D,P){base(g,"#120202","#050001");g.globalCompositeOperation="lighter";var span=Math.max(1.5,D-1.0);
 for(var i=0;i<P.P.length;i++){var p=P.P[i],t0=p.tb*span*.7,dt=Math.max(0,u-t0),x=p.x+p.vx*dt-14*dt*dt,y=p.y+p.vy*dt-8*dt*dt,a=p.b*Math.max(0,1-dt/2.5);if(a<=0)continue;g.globalAlpha=a;g.fillStyle=p.b>.8?"#FCACA5":(p.b>.45?"#E98580":"#B60A0C");g.fillRect(x,y,p.s,p.s);}
 g.globalCompositeOperation="source-over";g.globalAlpha=1;}};
return function(c0,cfg){sprites();var g=c0.getContext("2d"),A=cv(W,H),B=cv(W,H),ga=A.getContext("2d"),gb=B.getContext("2d"),L=cfg.scenes,P=[],st=[],acc=0;
 for(var i=0;i<L.length;i++){P.push(SC[L[i][0]].init(R(cfg.seed*977+i*131)));st.push(acc);acc+=L[i][1];}
 var X=cfg.xf||.333;
 function one(gg,i,u){gg.setTransform(1,0,0,1,0,0);gg.globalAlpha=1;gg.globalCompositeOperation="source-over";SC[L[i][0]].draw(gg,Math.max(0,u),L[i][1],P[i],cfg);}
 return function(t){var i=0;while(i<L.length-1&&t>=st[i+1])i++;var u=t-st[i];one(ga,i,u);var mix=0,j=-1;
  if(i<L.length-1&&st[i+1]-t<X/2){j=i+1;mix=.5-(st[i+1]-t)/X;}else if(i>0&&u<X/2){j=i-1;mix=.5-u/X;}
  if(j>=0)one(gb,j,t-st[j]);
  var wz=1,pulse=0;if(cfg.whoosh){var e=Math.min(i<L.length-1?st[i+1]-t:9,i>0?u:9);if(e<.1){wz=1+(.1-e)*1.4;pulse=(.1-e)/.1;}}
  g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation="source-over";g.globalAlpha=1;g.fillStyle="#000";g.fillRect(0,0,W,H);
  g.translate(W/2,H/2);g.scale(wz,wz);g.translate(-W/2,-H/2);g.drawImage(A,0,0);if(j>=0){g.globalAlpha=mix;g.drawImage(B,0,0);g.globalAlpha=1;}
  g.setTransform(1,0,0,1,0,0);if(pulse>0){g.globalCompositeOperation="lighter";g.fillStyle="rgba(255,70,60,"+(.18*pulse)+")";g.fillRect(0,0,W,H);g.globalCompositeOperation="source-over";}};};
})();
window.RPRAIN=window.RPRAIN||function(c0,seed){var g=c0.getContext("2d"),s=seed|0,r=function(){s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;},D=[];
 for(var i=0;i<1100;i++)D.push({x:r()*1920,y:r()*1080,w:3+r()*3,l:15+r()*45,v:900+r()*900,on:r()});
 return function(p,tt){g.clearRect(0,0,1920,1080);if(p<=0||p>=1.05)return;var k=Math.max(0,(p-.45)/.55),cr=Math.round(255-170*k),cg=Math.round(236-226*k),cb=Math.round(232-222*k);
  g.fillStyle="rgba("+cr+","+cg+","+cb+",.7)";for(var i=0;i<D.length;i++){var d=D[i];if(d.on>p*1.2)continue;g.fillRect(d.x,(d.y+d.v*tt)%1180-50,d.w,d.l);}};};
"""


def _world_js(ctx):
    if getattr(ctx, "_rp_world", False):
        return
    ctx._rp_world = True
    ctx.js.append(WORLD_JS)


SCENES = ("corridor", "burst", "shaft", "debris", "tower", "glyphs", "network", "particles")
RAIN_LUMA = [1, .99, .97, .90, .82, .70, .54, .34, .155, .05, .013, .013]  # the rain dissolve's picture, f0-f11 (v1_w1@5.1)


def red_protocol_world(ctx, t0, dur, scenes=None, rain=False, bg=None, rain_at=0.4, explode=True, whoosh=True, seed=7):
    """abstract AI lines with no literal footage: our own red-world canvas (never the channel's renders) - scenes corridor
    (walls of fine 2-4 px red specks on racks dissolving into a red haze, a soft light column with receding ceiling dashes
    travelling 33 -> 70 % W, a floor of dim dashes), burst (a dense hub of small red glyphs, HUD rings, ~34 streams of 16-40 px
    glyphs flying out ~450 px/s with motion streaks), shaft (a beam,
    descending spheres, pull-back), debris, tower (lit monolith, red clouds), glyphs (code panels tracking past), network
    (nodes + filaments, exploding outward over its last 2 s when explode=true), particles (a head breaking apart).
    scenes = ["corridor", ["burst", 2.5], ...] (seconds; the rest share the time); no cuts inside: 10 f dissolves, a 6 f whoosh
    (push + ONE light pulse peaking on the change, like v1's luma 8 -> 21.7 -> 10) at each change when whoosh=true. rain=true: the shot's own picture (bg) dissolves into it after rain_at
    s - 10 f of digital rain while the picture goes dark through red-brown, a 3-4 f near-black gap, then the world fades up.
    3-21 s; mostly near-black (80-87 % of the pixels under luma 12), additive red glow."""
    uid = ctx.uid("wd")
    _world_js(ctx)
    lst = scenes or (["corridor", "burst"] if dur < 8 else ["tower", "glyphs", "network"])
    lst = [x if isinstance(x, (list, tuple)) else [x, None] for x in (lst if isinstance(lst, (list, tuple)) else [lst])]
    lst = [[str(a).lower(), b] for a, b in lst if str(a).lower() in SCENES] or [["corridor", None]]
    pre = float(rain_at) if (rain and _ok(bg)) else 0.0      # the world starts under the dissolve (it fades up through the rain)
    wl = max(1.0, dur - pre)
    fixed = sum(float(b) for a, b in lst if b)
    free = [i for i, (a, b) in enumerate(lst) if not b]
    each = max(1.0, (wl - fixed) / len(free)) if free else 0
    sc = [[a, float(b) if b else each] for a, b in lst]
    tot = sum(b for a, b in sc)
    if tot < wl:
        sc[-1][1] += wl - tot
    cfg = json.dumps({"scenes": sc, "seed": int(seed), "explode": bool(explode), "whoosh": bool(whoosh)})
    rainh = ""
    if pre:
        rainh = (_pic(ctx, bg, t0, pre + _f(10.5), 13, "position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover", "rp-g " + uid + "b")
                 + f'<i class="rp-tint {uid}t"></i><canvas class="rp-rain {uid}r" width="1920" height="1080"></canvas>')
    eid = ctx.clip(f'<div class="rp-world"><canvas class="rp-wc {uid}w" width="1920" height="1080"></canvas>{rainh}</div>', t0, dur, 12)
    tw = t0 + pre
    js = [f'(function(){{var c=document.querySelector("#{eid} .{uid}w");var d=RPW(c,{cfg});var o={{t:0}};'
          f'tl.fromTo(o,{{t:0}},{{t:{wl:.3f},duration:{wl:.3f},ease:"none",onUpdate:function(){{d(o.t);}}}},{tw:.3f});d(0);}})();']
    if pre:
        ra = t0 + rain_at
        # the picture goes dark first (v1_w1@5.1: normalised luma .99 .97 .90 .82 .70 .54 .34 .155 .05 .013 at f1-f10 through
        # white -> #B08070 -> #300808), a 3-4 f near-black gap, then the world fades up (f8 -> f14, under the tint until f11)
        lk = json.dumps(RAIN_LUMA)
        js += [f'tl.fromTo("#{eid} .{uid}w",{{opacity:0}},{{opacity:1,duration:{_f(6):.3f},ease:"power2.in"}},{ra + _f(8):.3f});',
               f'(function(){{var e=document.querySelector("#{eid} .{uid}t");var LK={lk};var o={{f:0}};'
               f'function mx(a,b,k){{return[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k];}}'
               f'function up(){{var f=Math.max(0,Math.min(LK.length-1,o.f)),i=Math.min(LK.length-2,Math.floor(f)),L=LK[i]+(LK[i+1]-LK[i])*(f-i),c;'
               f'var A=[255,255,255],B=[176,128,112],C=[48,8,8];if(L>=.55)c=mx(A,B,(1-L)/.45);else if(L>=.078)c=mx(B,C,(.55-L)/.472);'
               f'else c=[C[0]*L/.078,C[1]*L/.078,C[2]*L/.078];e.style.backgroundColor="rgb("+Math.round(c[0])+","+Math.round(c[1])+","+Math.round(c[2])+")";}}'
               f'tl.fromTo(o,{{f:0}},{{f:{len(RAIN_LUMA) - 1},duration:{_f(len(RAIN_LUMA) - 1):.3f},ease:"none",onUpdate:up}},{ra - _f(.5):.3f});up();}})();',
               f'tl.set("#{eid} .{uid}b,#{eid} .{uid}t",{{opacity:0}},{ra + _f(10.5):.3f});',
               f'(function(){{var c=document.querySelector("#{eid} .{uid}r");var d=RPRAIN(c,{int(seed) * 31 + 5});var o={{p:0}};'
               f'tl.fromTo(o,{{p:0}},{{p:1.06,duration:{_f(11):.3f},ease:"none",onUpdate:function(){{d(o.p,o.p*{_f(11):.3f});}}}},{ra:.3f});d(0,0);}})();']
    ctx.js.extend(js)


# ============================================================ 10. chapter card
RING_R = [(0, 53), (1, 125), (2, 182), (3, 235), (4, 279), (5, 319), (6, 358), (8, 422), (10, 479), (12, 527), (14, 569), (16, 608),
          (18, 641), (20, 671), (24, 723), (28, 767), (36, 830), (44, 882), (52, 921), (58, 947), (70, 975), (90, 992)]   # v3_w1@77.03
# the zoom-through's RGB smear (v3_w1@80.12: horizontal colour copies of every letter up to ~50 px out, peaking at f93): x, blur,
# colour of each text-shadow copy, and their alphas at the peak
CH_SMEAR = [(-48, 10, "60,120,255"), (-28, 6, "80,220,255"), (-12, 3, "255,255,255"), (12, 3, "255,255,255"), (28, 6, "255,230,60"),
            (48, 10, "255,30,40")]
CH_SMEAR_A = [.5, .55, .55, .55, .55, .5]


def red_protocol_chapter(ctx, t0, dur, title="CHAPTER 1:", name="The chapter's name"):
    """a chapter start (no narration over it): 2 f of black, then a white-hot point blooms (f2) and opens into a white-hot ring
    (#FFFFFF core, #FFD0D0 glow, a soft halo outside, the inside dark) that turns red from ~f7 (by f11; a thin white inner
    rim fades to ~f18) - core #FF2A3C with a strong red glow on its inner side, a pale-blue fringe on its lower-right arc,
    dimming as it widens - while it races outward (r = the measured 53 -> 947 px in 58 f) through a dark-red room; the title
    (Squada One 132 px white with a soft white halo; its 1 flagged and its colon two squares like the reference) types 1
    letter a frame from f52, the name (Montserrat 26 px, right-aligned under it) 2 a frame from f60; from f80 (or 1 s before
    the end) the ring goes, the title + name zoom 1.00 -> 1.08 (f82-88) -> 1.51 (f88-94) with an RGB smear and hold there,
    full bright, on the dark-red room until the cut. The card sits above the page grade (v3's card has no vignette), inside
    the band. ~3.9 s."""
    uid = ctx.uid("ch")
    ring = json.dumps(RING_R)
    D = max(dur, 2.4)
    t_exit = t0 + max(_f(88), D - 1.0)          # the big zoom (v3_w1: 1.08 at f88 -> 1.51 at f94 with the smear, then a hold)
    eid = ctx.clip(f'<div class="rp-chap {uid}a"><i class="rp-room"></i><i class="rp-door" style="left:610px;top:300px;width:250px;height:470px"></i>'
                   f'<i class="rp-door" style="left:1080px;top:340px;width:180px;height:420px;opacity:.6"></i>'
                   f'<div class="rp-cring {uid}r"><i class="rp-fringe"></i></div><div class="rp-cring rp-cringi {uid}i"></div>'
                   f'<div class="rp-cring rp-cringw {uid}q"></div>'
                   f'<i class="rp-bloom {uid}b"></i><i class="rp-black {uid}k"></i></div>'
                   f'<div class="rp-chw {uid}w"><div class="rp-chin"><div class="rp-cht {uid}h">{_chars(str(title).upper(), "rp-c " + uid + "t")}</div>'
                   f'<div class="rp-chn">{_chars(name, "rp-c " + uid + "n", zero=False)}</div></div></div>', t0, D, 24,
                   style=f"z-index:98;clip-path:inset({BT}px 0 {H - BB}px 0)")   # above the page grade (v3's card: no vignette, no rosy
    #                                                                       gain - the ring keeps its brightness out to the band's edges), in the band
    on = t0 + _f(1.5)                           # (a 0.001 s set just before f2: the frame f2 already shows the point)
    glow = "0px 0px 3px rgba(255,255,255,.25), 0px 0px 20px rgba(255,255,255,.42)"    # the halo: +19 / +15 / +5 luma 6 / 10 / 16 px out
    smear0 = ", ".join(f"{x}px 0px {b}px rgba({c},0)" for x, b, c in CH_SMEAR)
    smear1 = ", ".join(f"{x}px 0px {b}px rgba({c},{a})" for (x, b, c), a in zip(CH_SMEAR, CH_SMEAR_A))
    js = [f'tl.fromTo("#{eid} .{uid}k",{{opacity:1}},{{opacity:0,duration:0.001}},{on:.3f});',
          f'tl.fromTo("#{eid} .{uid}b",{{opacity:1}},{{opacity:0,duration:{_f(2):.3f},ease:"power2.out"}},{t0 + _f(2):.3f});',
          f'(function(){{var E=[document.querySelector("#{eid} .{uid}r"),document.querySelector("#{eid} .{uid}i"),document.querySelector("#{eid} .{uid}q")];var K={ring};var o={{f:0}};'
          f'function up(){{var f=o.f,r=K[K.length-1][1];'
          f'for(var i=1;i<K.length;i++){{if(f<=K[i][0]){{var a=K[i-1],b=K[i],k=(f-a[0])/(b[0]-a[0]);r=a[1]+(b[1]-a[1])*k;break;}}}}'
          f'for(var j=0;j<E.length;j++){{E[j].style.width=E[j].style.height=(2*r)+"px";E[j].style.marginLeft=E[j].style.marginTop=(-r)+"px";}}}}'
          f'tl.fromTo(o,{{f:0}},{{f:90,duration:3.0,ease:"none",onUpdate:up}},{t0 + _f(2):.3f});up();}})();',
          f'tl.fromTo("#{eid} .{uid}r",{{opacity:0}},{{opacity:1,duration:0.001}},{on:.3f});',
          f'tl.fromTo("#{eid} .{uid}q,#{eid} .{uid}i",{{opacity:0}},{{opacity:1,duration:0.001}},{on:.3f});',
          # white-hot: the whole ring white at f2-f4, red outside by ~f8 (q), a white inner rim + halo fading to ~f22 (i)
          f'tl.to("#{eid} .{uid}q",{{opacity:0,duration:{_f(9):.3f},ease:"power1.in"}},{t0 + _f(2):.3f});',
          f'tl.to("#{eid} .{uid}i",{{opacity:0,duration:{_f(16):.3f},ease:"none"}},{t0 + _f(2):.3f});',
          f'tl.to("#{eid} .{uid}r",{{opacity:.72,duration:{_f(40):.3f},ease:"none"}},{t0 + _f(16):.3f});',      # it dims as it widens (v3)
          f'tl.to("#{eid} .{uid}r",{{opacity:0,duration:{_f(6):.3f},ease:"none"}},{t_exit - _f(8):.3f});',
          f'tl.fromTo("#{eid} .{uid}t",{{opacity:0}},{{opacity:1,duration:0.001,stagger:{_f(1):.4f}}},{t0 + _f(52):.3f});',
          f'tl.fromTo("#{eid} .{uid}n",{{opacity:0}},{{opacity:1,duration:0.001,stagger:{_f(.5):.4f}}},{t0 + _f(60):.3f});',
          f'tl.to("#{eid} .{uid}w",{{scale:1.08,duration:{_f(6):.3f},ease:"power1.in"}},{t_exit - _f(6):.3f});',
          f'tl.to("#{eid} .{uid}w",{{scale:1.51,duration:{_f(6):.3f},ease:"power2.in"}},{t_exit:.3f});',
          f'tl.fromTo("#{eid} .{uid}h",{{textShadow:"{glow}, {smear0}"}},{{textShadow:"{glow}, {smear1}",duration:{_f(5):.3f},ease:"power1.in"}},'
          f'{t_exit:.3f});',
          f'tl.to("#{eid} .{uid}h",{{textShadow:"{glow}, {smear0}",duration:{_f(2):.3f},ease:"none"}},{t_exit + _f(5):.3f});']
    ctx.js.extend(js)


# ============================================================ 11. black (the open + the hold)
def red_protocol_black(ctx, t0, dur, mode="hold", secs=None, fade=None):
    """pure #000000. mode open: the video's first 20-26 f (secs, default 0.8 s) then a hard cut in (the sound starts on the black).
    mode hold: 1.8-2.7 s of black (secs, default 2.0) at the end of the cold open or a long block - the narration pauses - then
    the shot's own picture fades in over 48 f, eased in and out like v1 (6 / 25 / 57 / 86 % at f10 / 20 / 30 / 40; fade, default
    1.6 s; 0 = a hard cut)."""
    s = float(secs) if secs is not None else (0.8 if mode == "open" else 2.0)
    fd = 0.0 if mode == "open" else (1.6 if fade is None else float(fade))
    s = min(s, dur)
    tot = min(dur, s + fd)
    eid = ctx.clip('<i class="rp-black" style="display:block"></i>', t0, tot, 30)
    if fd and tot > s:
        _ease_js(ctx)
        ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:1}},{{opacity:0,duration:{tot - s:.3f},ease:window.RPBK}},{t0 + s:.3f});')


TEMPLATES = [red_protocol_footage, red_protocol_marker, red_protocol_page, red_protocol_search, red_protocol_doc, red_protocol_page3d,
             red_protocol_post, red_protocol_name_tag, red_protocol_red_type, red_protocol_world, red_protocol_chapter, red_protocol_black]

# ============================================================ THEME: the look (the grade over the whole page) + every template's css
VIGNETTE = ("radial-gradient(circle at 50% 50%,#FFF5F6 0,#F1E8E9 420px,#E5DCDD 540px,#D4CCCD 660px,#BFB7B8 780px,#A49D9E 900px,"
            "#898384 1000px,#7C7778 1041px)")       # rosy gain (white -> #FFF5F6: v1's paper renders p95 #FEF1F2-#FEF4F6, G/R .95-.96,
#                                                     B/R .955-.97) x vignette 1 - 0.055 (d / 420)^2.46, one multiply layer
SHADOW = "#06050F"                                 # footage only: screened over this, crushed blacks turn indigo (#0A0B15 shadows)
CSS = """
#root{background:__SH__}
.clip.media{filter:saturate(.78);mix-blend-mode:screen}
.rp-g{filter:saturate(.78)}
video.clip.media{transform:none!important}
img.clip.media{transform:none!important;transform-origin:50% 50%;animation:rpPush 40s linear both}
@keyframes rpPush{from{scale:1}to{scale:1.22}}
video.clip.media:nth-of-type(2n){-webkit-mask-image:repeating-linear-gradient(0deg,#000 0 2.8px,rgba(0,0,0,.965) 2.8px 5.6px);
  mask-image:repeating-linear-gradient(0deg,#000 0 2.8px,rgba(0,0,0,.965) 2.8px 5.6px)}
#root::after{content:"";position:absolute;left:0;top:0;width:1920px;height:1080px;z-index:97;pointer-events:none;mix-blend-mode:multiply;
  background:linear-gradient(#000,#000) 0 0/1920px 138px no-repeat,linear-gradient(#000,#000) 0 942px/1920px 138px no-repeat,__VIG__}
.rp-ft{position:absolute;inset:0;overflow:hidden;background:__SH__}
.rp-ft .rp-g{mix-blend-mode:screen}
.rp-scan{position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(0,0,0,.035) 0 2.8px,rgba(0,0,0,0) 2.8px 5.6px);pointer-events:none}
.rp-w{display:inline-block;white-space:nowrap}.rp-c{display:inline-block}.rp-sp{display:inline}
.rpz{position:relative;display:inline-block}
.rpz::after{content:"";position:absolute;left:50%;top:50%;width:.085em;height:.30em;margin:-.15em 0 0 -.0425em;background:currentColor;
  transform:rotate(27deg);border-radius:.01em}
/* Squada's 1 + its flag (v3 chapter: an arm 9 px left x 17 px tall at the cap top of a 132 px title; em of a 1 em line box: the
   cap top at .1855 em) and the colon as two squares (21 x 20 px at 132 px, .125 em above the baseline and .136 em under the cap) */
.rp1{position:relative;display:inline-block}
.rp1::before{content:"";position:absolute;left:-.006em;top:.1855em;width:.084em;height:.129em;background:currentColor;
  border-radius:.008em 0 0 .004em}
.rpk{position:relative;display:inline-block;-webkit-text-fill-color:transparent;text-shadow:none}
.rpk::before,.rpk::after{content:"";position:absolute;left:.055em;width:.152em;height:.159em;background:currentColor;border-radius:.012em}
.rpk::before{top:.3215em}.rpk::after{top:.5485em}
.rp-th{display:inline-block;width:.2em}
/* pages */
.rp-cam{position:absolute;inset:0;overflow:hidden;transform-origin:50% 50%}
.rp-pg{position:absolute;left:-40px;top:-40px;width:2000px;height:1160px;overflow:hidden;isolation:isolate}
.rp-pgi{position:absolute;left:40px;top:40px;width:1920px;height:1080px}
.rp-pg.rp-tilt{transform:perspective(2400px) rotateY(5deg) rotateZ(.7deg);transform-origin:40% 50%}
.rp-ln{position:absolute;white-space:nowrap}
.rp-ms{position:relative;display:inline-block}
.rp-mk{position:absolute;max-width:none;pointer-events:none;clip-path:inset(0 100% 0 0)}
.rp-lcd{position:absolute;inset:0;pointer-events:none;mix-blend-mode:multiply;
  background-image:linear-gradient(rgba(0,0,0,.055) 1px,transparent 1px),linear-gradient(90deg,rgba(0,0,0,.055) 1px,transparent 1px);background-size:4px 4px}
.rp-shot{position:absolute;left:0;top:138px;width:1920px;height:804px;object-fit:cover;object-position:50% 0;filter:saturate(.9)}
.rp-soft1{filter:blur(1.4px)}.rp-soft2{filter:blur(2px)}.rp-soft3{filter:blur(3px)}.rp-soft4{filter:blur(4.5px)}.rp-soft5{filter:blur(5px)}
.rp-ico{position:absolute;width:26px;height:26px;border:3px solid #E6E6EC;border-radius:50%;filter:blur(1px)}
.rp-pill{position:absolute;width:130px;height:52px;border-radius:10px;background:#E8E4E8;filter:blur(1.5px);font-style:normal}
.rp-pill.rp-navy{background:#22305E;width:120px;height:50px;filter:blur(4px)}
.rp-dot{position:absolute;width:34px;height:14px;border-radius:3px;background:#B9B3B8;filter:blur(4px)}
.rp-burger{position:absolute;width:40px;height:26px;border-top:4px solid #555;border-bottom:4px solid #555;filter:blur(4px)}
.rp-burger::after{content:"";position:absolute;left:0;right:0;top:7px;height:4px;background:#555}
.rp-rule{position:absolute;left:352px;width:1216px;height:2px;background:#26304A}
.rp-rule2{position:absolute;left:230px;width:1460px;height:2px;background:#DED7DA}
.rp-sq{position:absolute;width:62px;height:62px;border-radius:9px;background:#15151C;filter:blur(2px)}
.rp-nav{position:absolute;left:452px;top:318px;display:flex;gap:22px}
.rp-nav i{display:block;height:10px;border-radius:3px;background:#77757E}
.rp-ncard{position:absolute;border-radius:12px;overflow:hidden;background:#111;filter:blur(2.5px)}
.rp-av{position:absolute;left:280px;width:60px;height:60px;border-radius:50%}
.rp-nm{position:absolute;left:370px;height:16px;border-radius:4px;display:block}
/* search */
.rp-srch{position:absolute;inset:0;background:#1E2130;overflow:hidden}
.rp-snap{position:absolute;inset:0;background:#1E2130;overflow:hidden}
.rp-zw{position:absolute;inset:0;transform-origin:50% 50%}
.rp-rpage{position:absolute;left:0;top:0;width:1920px;height:1600px}
.rp-res{position:absolute;left:300px;width:1300px;height:200px}
.rp-res .rp-fav{position:absolute;left:0;top:4px}
.rp-fav{position:absolute;width:28px;height:28px;border-radius:7px;background:#5A6170;display:block}
.rp-src{position:absolute;left:40px;top:10px;width:220px;height:16px;border-radius:4px;background:#5B5E68;display:block}
.rp-rt{position:absolute;left:0;top:44px;white-space:nowrap;font-family:'RPin';font-weight:500;font-size:34px;line-height:44px;color:#A0DAF0;
  text-shadow:1.2px 0 0 rgba(255,60,60,.4),-.6px 0 0 rgba(60,220,255,.35)}
.rp-rs{position:relative;top:96px;white-space:nowrap;font-family:'RPin';font-weight:600;font-size:22px;line-height:30px;color:#D8DAE0}
.rp-rd{position:relative;top:100px;font-family:'RPin';font-size:20px;line-height:28px;color:#A2A6AD}
/* (the snippets are zoomed x2: 3.4 px of blur / a 3 px fringe here = the 7 px / 6 px measured on the frame) */
.rp-fr{position:absolute;inset:0;filter:blur(3.4px)}
.rp-fr .rp-rt,.rp-fr .rp-rs,.rp-fr .rp-rd{text-shadow:3px 0 0 rgba(255,40,40,.32),-1.5px 0 0 rgba(40,220,255,.26)}
.rp-thumb{position:absolute;width:148px;height:148px;border-radius:12px;display:block;filter:blur(1.2px)}
.rp-land{position:absolute;inset:0}
.rp-tabs{position:absolute;left:110px;top:222px;display:flex;gap:80px;font-family:'RPin';font-weight:500;font-size:44px;line-height:56px;color:#A2A6AE}
.rp-tabs span{position:relative;white-space:nowrap}
.rp-tabs .on{color:#FFFFFF;font-weight:600}
.rp-tabs .on::after{content:"";position:absolute;left:0;right:0;top:80px;height:6px;border-radius:3px 3px 0 0;background:#FFFFFF}
.rp-tabs .rp-far{filter:blur(2.5px);opacity:.75}
.rp-tabl{position:absolute;left:0;top:308px;width:1920px;height:2px;background:#3A3B48}
.rp-lt{color:#A4DDE9;text-shadow:1.5px 0 0 rgba(255,70,70,.28),-1.5px 0 0 rgba(70,200,255,.25)}
.rp-ls{width:1760px;white-space:normal;color:#D4D4DA;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
  text-shadow:1.5px 0 0 rgba(255,70,70,.25),-1.5px 0 0 rgba(70,200,255,.22)}
.rp-ld{color:#DCDCE2;filter:blur(1px)}
/* documents */
.rp-docbg,.rp-docpg{position:absolute;overflow:hidden;background:#FFFFFF}
.rp-docpg{box-shadow:0 0 0 1px rgba(0,0,0,.25)}
.rp-docin{position:absolute;left:0;top:0;width:100%;height:100%}
.rp-docimg{display:block;width:100%;height:auto}
.rp-pdf{position:relative;padding:176px 93px 0}
.rp-pdf-o{font-family:'RPin';font-weight:700;font-size:34px;color:#1C1C24;letter-spacing:-.01em;height:348px}
.rp-pdf-t{font-family:'RPin';font-weight:400;font-size:52px;line-height:72px;color:#22222A;width:720px}
.rp-pdf-s{font-family:'RPin';font-weight:400;font-size:32px;color:#2A2A32;margin-top:38px}
.rp-pdf-b{margin-top:220px}
.rp-pdf-b p{font-family:'RPin';font-size:24px;line-height:38px;color:#3A3A44;margin:0 0 22px}
.rp-pdf-b p.rp-ph{height:16px;background:#D9D6DA;border-radius:3px;margin:0 0 24px}
.rp-tool{position:absolute;left:840px;top:880px;width:240px;height:46px;border-radius:23px;background:rgba(120,120,128,.55);display:flex;gap:22px;
  justify-content:center;align-items:center}
.rp-tool i{display:block;width:24px;height:24px;border:3px solid rgba(255,255,255,.85);border-radius:50%}
.rp-book{position:absolute;inset:0;background:#0C0B0D;padding:120px 70px;text-align:center}
.rp-bk-k{font-family:'RPin';font-weight:700;font-size:26px;letter-spacing:.2em;color:#CFC9CC;text-transform:uppercase}
.rp-bk-t{margin-top:70px;font-family:'RPin';font-weight:900;font-size:92px;line-height:96px;color:#F6F4F5}
.rp-bk-r{display:block;width:180px;height:10px;margin:60px auto 40px;background:#C4161C}
.rp-bk-s{font-family:'RPin';font-weight:600;font-size:30px;line-height:40px;color:#D8D2D5;text-transform:uppercase;letter-spacing:.08em}
/* page in 3D */
.rp-c3{position:absolute;inset:0;overflow:hidden;background:#000}
.rp-c3w{position:absolute;left:0;top:0;width:1920px;height:1080px;perspective:5000px}
.rp-card3{position:absolute;left:364px;top:207px;width:1204px;height:664px;border-radius:33px;overflow:hidden;
  box-shadow:0 12px 30px rgba(0,0,0,.45);transform-origin:50% 50%}
.rp-c3in{position:absolute;left:0;top:0;width:1920px;height:1059px;transform:scale(.6271);transform-origin:0 0}
.rp-tiltb{position:absolute;inset:-60px;transform:perspective(2600px) rotateY(-6deg) rotateZ(.7deg)}
.rp-tiltb .rp-pg{left:20px;top:20px}
.rp-sharpc{-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 22%,#000 78%,transparent 100%);mask-image:linear-gradient(90deg,transparent 0,#000 22%,#000 78%,transparent 100%)}
.rp-stars{position:absolute;inset:-80px}
.rp-stars i{position:absolute;border-radius:50%;display:block}
.rp-scard{position:absolute;left:300px;top:110px;width:1320px;height:900px;border:1px solid rgba(220,225,240,.35);border-radius:10px;overflow:hidden;
  transform:perspective(3000px) rotateX(4deg) rotateY(-3deg)}
.rp-scin{position:absolute;left:0;top:0;width:1920px;height:1310px;transform:scale(.6875);transform-origin:0 0}
.rp-chart{position:absolute;inset:0;background:#0B0E18}
.rp-chsvg{position:absolute;left:120px;top:120px;width:1440px;height:860px}
.rp-chsvg .ax{stroke:#C9CCD6;stroke-width:2}.rp-chsvg .tk{fill:#C9CCD6;font-family:'RPin';font-size:24px}
.rp-leg{position:absolute;left:330px;top:70px;display:flex;gap:44px;font-family:'RPin';font-weight:600;font-size:26px;color:#C9CCD6}
.rp-leg i{display:inline-block;width:16px;height:16px;border-radius:50%;margin-right:10px;vertical-align:-1px}
.rp-chx{position:absolute;left:0;width:1700px;top:1010px;text-align:center;font-family:'RPin';font-size:30px;color:#C9CCD6}
.rp-chcap{position:absolute;left:330px;width:1150px;top:1090px;text-align:center;font-family:'RPii';font-size:30px;line-height:44px;color:#E6E3E8}
/* post */
.rp-post{position:absolute;left:__PX__px;top:150px;width:__PW__px;height:480px;border-radius:18px;background:__POST__}
.rp-ph{position:absolute;left:42px;top:__PHT__px;font-family:'RPin';font-weight:700;font-size:58px;line-height:58px;letter-spacing:.02em;color:#FFFFFF;white-space:nowrap}
.rp-pb{position:absolute;left:42px;top:__PBT__px;width:1004px;font-family:'RPii';font-weight:500;font-size:51px;line-height:64.5px;letter-spacing:.01em}
.rp-pw{display:inline-block}.rp-pw1{color:#FFFFFF}.rp-pw2{color:rgba(255,255,255,.55)}
.rp-space{position:absolute;inset:0;background:radial-gradient(ellipse 60% 70% at 45% 45%,#1B090C 0%,#140305 60%,#0B0103 100%);overflow:hidden}
.rp-spot{position:absolute;width:520px;height:520px;border-radius:50%;background:radial-gradient(circle,rgba(170,30,40,.35),rgba(0,0,0,0) 70%)}
.rp-orbs{position:absolute;left:960px;top:560px;width:0;height:0;transform:rotateX(68deg)}
.rp-orb{position:absolute;left:0;top:0;border:2.5px solid #C83246;border-radius:50%}
.rp-orb i{position:absolute;width:6px;height:6px;margin:-3px;border-radius:50%;background:#FFF;box-shadow:0 0 10px 3px rgba(255,255,255,.8)}
.rp-scam{position:absolute;inset:0;transform-origin:62% 52%}
.rp-pcard{position:absolute;left:555px;top:368px;width:1170px;height:405px;border-radius:24px;background:#DEDEDE;
  transform:perspective(2200px) rotateY(-12deg) rotateZ(-1.7deg);padding:48px 64px;overflow:hidden}
.rp-pch{font-family:'RPin';font-weight:600;font-size:28px;color:#6E6E6E}.rp-pch b{color:#FF4466}.rp-pch span{color:#A8A8A8}
.rp-pct{margin-top:26px;font-family:'RPin';font-weight:500;font-size:36px;line-height:52px;color:#6E6E6E}
.rp-kw{color:#FF4466}
.rp-glow{position:absolute;left:420px;top:150px;width:140px;height:140px;border-radius:50%;background:radial-gradient(circle,rgba(255,194,206,.75),rgba(255,68,102,.35) 45%,rgba(255,68,102,0) 70%);mix-blend-mode:multiply}
.rp-glow.rp-ring{background:none;border:4px solid #FF2A4A;box-shadow:0 0 18px rgba(255,42,74,.9),inset 0 0 18px rgba(255,42,74,.7);width:160px;height:160px;mix-blend-mode:normal}
.rp-planes{position:absolute;inset:0}
.rp-plane{position:absolute;border-radius:24px;background:#E8E8E8;filter:blur(22px);opacity:.75}
.rp-blk2{position:absolute;inset:0;background:#000;display:block}
/* name tag */
.rp-fbox{position:absolute;border:2px solid #D4D4D8;box-shadow:0 0 0 1px rgba(8,6,8,.65),inset 0 0 0 1px rgba(8,6,8,.65);transform-origin:50% 50%}
.rp-nwrap{position:absolute}
.rp-nm1{display:inline-block;font-family:'RPsq';font-weight:400;line-height:1;color:__NAME__;letter-spacing:.04em;white-space:nowrap}
.rp-nin{position:relative;display:inline-block}
.rp-nl{display:inline-block}
.rp-role{position:absolute;right:0;white-space:nowrap;font-family:'RPmo';font-weight:400;font-size:29px;line-height:34px;color:__ROLE__;letter-spacing:0}
.rp-low1{position:absolute;left:128px;height:120px;overflow:hidden;font-family:'RPpo';font-weight:700;font-size:66px;line-height:80px;
  letter-spacing:.02em;color:rgba(255,255,255,.92);white-space:nowrap}
.rp-low2{position:absolute;left:128px;overflow:hidden;font-family:'RPpo';font-weight:600;font-size:52px;line-height:64px;letter-spacing:.01em;
  color:rgba(255,255,255,.9);white-space:nowrap}
/* red type */
.rp-rtd{position:absolute;font-family:'RPsq';font-weight:400;font-size:148px;line-height:148px;letter-spacing:.02em;color:__DATE__;white-space:nowrap}
.rp-rtt{position:absolute;left:0;width:1920px;text-align:center;font-family:'RPsq';font-weight:400;line-height:1;letter-spacing:.03em;color:__TITLE__;white-space:nowrap}
.rp-cnt{position:absolute;left:0;width:1920px;text-align:center;font-family:'RPsq';font-weight:400;font-size:370px;line-height:370px;letter-spacing:.03em;color:#E9B0B8;white-space:nowrap}
.rp-cap{position:absolute;left:0;width:1920px;text-align:center;font-family:'RPmi';font-weight:800;font-size:76px;line-height:80px;letter-spacing:-.02em;color:__CAPC__;white-space:nowrap}
/* red world */
.rp-world{position:absolute;inset:0;background:#050001;overflow:hidden}
.rp-wc,.rp-rain{position:absolute;left:0;top:0;width:1920px;height:1080px}
.rp-tint{position:absolute;inset:0;mix-blend-mode:multiply;background:#FFFFFF}
/* chapter */
.rp-chap{position:absolute;inset:0;overflow:hidden}
.rp-room{position:absolute;inset:0;background:radial-gradient(ellipse 70% 70% at 50% 50%,#150204 0%,#120103 70%,#0B0102 100%)}
.rp-door{position:absolute;background:#2A0508;filter:blur(40px);opacity:.8;display:block}
.rp-cring{position:absolute;left:960px;top:532px;width:106px;height:106px;margin:-53px 0 0 -53px;border-radius:50%;opacity:0;
  border:3px solid #FF2A3C;background:rgba(6,0,1,.45);
  box-shadow:0 0 3px 1px #FF3A48,0 0 10px 3px rgba(235,36,46,.7),0 0 26px 8px rgba(210,24,34,.4),inset 0 0 6px 3px rgba(255,52,62,.95),
  inset 0 0 22px 10px rgba(205,22,30,.8),inset 0 0 52px 18px rgba(150,10,16,.45)}
.rp-cring.rp-cringw{background:none;border-color:#FFFFFF;box-shadow:0 0 4px 1px #FFFFFF,0 0 10px 4px rgba(255,208,208,.95),
  0 0 26px 10px rgba(255,208,208,.7),inset 0 0 8px 3px rgba(255,225,225,.7)}
.rp-cring.rp-cringi{background:none;border-color:transparent;box-shadow:inset 0 0 0 1.5px #FFFFFF,inset 0 0 5px 1px rgba(255,230,230,.55),
  0 0 14px 4px rgba(255,215,215,.45),0 0 70px 30px rgba(255,200,200,.15)}
.rp-fringe{position:absolute;inset:-5px;border-radius:50%;border:4px solid rgba(225,238,255,.95);display:block;filter:blur(1px);
  -webkit-mask-image:conic-gradient(from 90deg,transparent 0deg,#000 20deg,#000 70deg,transparent 95deg,transparent 360deg);
  mask-image:conic-gradient(from 90deg,transparent 0deg,#000 20deg,#000 70deg,transparent 95deg,transparent 360deg)}
.rp-bloom{position:absolute;left:960px;top:532px;width:1000px;height:1000px;margin:-500px 0 0 -500px;border-radius:50%;display:block;opacity:0;
  background:radial-gradient(circle,#FFFFFF 0,#FFFFFF 5%,rgba(255,240,240,.4) 12%,rgba(255,220,220,.11) 24%,rgba(255,210,210,.045) 48%,
    rgba(255,205,205,.012) 72%,rgba(255,200,200,0) 100%)}
.rp-black{position:absolute;inset:0;background:#000;display:block}
.rp-chw{position:absolute;left:0;width:1920px;top:461px;text-align:center;transform-origin:50% 50%}
.rp-chin{position:relative;display:inline-block}
.rp-cht{font-family:'RPsq';font-weight:400;font-size:132px;line-height:132px;letter-spacing:.02em;color:__CT__;
  text-shadow:0 0 3px rgba(255,255,255,.25),0 0 20px rgba(255,255,255,.42);white-space:nowrap}
.rp-cht .rp1::before,.rp-cht .rpk::before,.rp-cht .rpk::after{box-shadow:0 0 3px rgba(255,255,255,.25),0 0 20px rgba(255,255,255,.42)}
.rp-chn{position:absolute;right:0;top:112px;text-align:right;font-family:'RPmo';font-weight:400;font-size:26px;line-height:26px;color:__CN__;white-space:nowrap}
"""
for _k, _v in {"__VIG__": VIGNETTE, "__SH__": SHADOW, "__POST__": POST_FILL, "__NAME__": NAME_C, "__ROLE__": ROLE_C, "__DATE__": RED_DATE, "__TITLE__": RED_TITLE,
               "__CAPC__": CAPTION_C, "__RC__": RING_CORE, "__CT__": CHAP_T, "__CN__": CHAP_N,
               "__PX__": str(POST_X), "__PW__": str(1880 - POST_X),
               "__PHT__": f"{196 - 150 - (_base_off('inter', 58, 58) - .728 * 58):.1f}",
               "__PBT__": f"{196 + .728 * 58 + 91.5 - 150 - _base_off('interi', 51, 64.5):.1f}"}.items():
    CSS = CSS.replace(_k, _v)

THEME = {"accent": RED_DATE, "hl_h": "100%",
         "faces": [("RPsq", "SquadaOne-Regular.ttf", "400"), ("RPmo", "Montserrat-Regular.ttf", "400"),
                   ("RPmi", "Montserrat-Italic-VF.ttf", "100 900"), ("RPin", "Inter.ttf", "100 900"),
                   ("RPii", "Inter-MediumItalic.ttf", "500"), ("RPpo", "Poppins-Bold.ttf", "700"), ("RPpo", "Poppins-SemiBold.ttf", "600"),
                   ("RPss", "SourceSerif4-700.ttf", "700"), ("RPss", "SourceSerif4-600.ttf", "600"), ("RPss", "SourceSerif4-400.ttf", "400"),
                   ("RPpt", "PTSerif-Regular.ttf", "400"), ("RPdm", "DMSans.ttf", "100 1000"), ("RPou", "Outfit.ttf", "100 900")],
         "css": CSS}

STYLE = {
    "name": "Red Protocol",
    "niche": "cinematic AI / technology / future documentaries and investigations",
    "tagline": "Cinematic AI investigations: a 2.39 letterbox, a dark rosy grade, red marker sweeps on articles, typed social posts and a glowing red machine world.",
    "description": "A dark cinematic documentary look for AI, technology and future stories: every shot in a 2.39:1 band under a "
                   "crushed, rosy-indigo grade with a soft vignette, hard cuts every ~2.4 s. The story is told through its evidence - "
                   "article pages pushed in slowly with a dry red marker sweeping the phrase being read, search flurries that land on "
                   "one result, reports floating over their own blurred copy, web pages turned in 3D, social posts typing in line by "
                   "line over the speaker's picture, square-framed name tags in spaced caps, red dates and counters typed on the word "
                   "- and the abstract parts dive into a glowing red machine world of glyph corridors, light shafts and exploding "
                   "networks. Chapter rings, black pauses.",
    "templates": ["Marker sweep", "Page push", "Search flurry", "Document on its blur", "Page in 3D", "Social post card", "Name tag",
                  "Red date / counter", "Red world", "Chapter ring", "Black open / hold", "Graded footage"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "2-3",
    "planner": """STYLE: RED PROTOCOL (cinematic AI / technology / future investigations; documentary narration)
- Pace: body shots median 2.4 s (shot_len 2-3), hard cuts ONLY (no whips, leaks, flashes, glitches, zoom punches). The hook (first
  ~40 s) cuts faster (median 1.8 s, one micro-montage of 3-8 f flashes of one object allowed) and ENDS on a black hold. Pages,
  documents and post cards hold 3-8 s; a red-world sequence 4-20 s. Devices come in CLUSTERS around one source (a page, its marker,
  the document, a red date) separated by plain stock runs of 1.5-3 s with NO graphic (about 4.5 signature devices a minute).
- Footage: real footage of exactly what is said (labs, servers, offices, the people named, their talks and interviews, archive);
  never a channel's logo, a broadcaster's bug or lower third, a watermark, a host. No captions, no icons. Every shot sits in the
  2.39 band with the grade by itself (THEME); plain shots need no template. Full-screen templates (page, marker, search, doc,
  page3d, post, world, black) take "on_cut": true.
- Templates (shot "template"; bg / src / img default to the shot's own footage; every text is OUR words for THIS video):
  {{"type":"red_protocol_black","mode":"open","secs":0.8,"on_cut":true}} the video's first shot: 20-26 f of black, the sound starts on it
  {{"type":"red_protocol_black","mode":"hold","secs":2.0,"fade":1.6,"on_cut":true}} at the end of the cold open / a long block, where the narration pauses (1.8-2.7 s), then this shot fades in (eased, 1.6 s)
  {{"type":"red_protocol_marker","headline":"<the article's headline, our words>","standfirst":"<1-2 sentences>","site":"<generic section / site word, never an outlet name>","kicker":"<SECTION · TOPIC>","marks":[{{"words":"<exact words of the headline / body being read>","at":<s after the cut, on that phrase's first word>}}],"on_cut":true}} 4-8 s when the narration reads or paraphrases a written source; "body":["<paragraph>",...] to mark a paragraph instead; "tilt":true for the 3D text page; "tone":"dark"
  {{"type":"red_protocol_page","headline":"<headline>","standfirst":"<sub-line>","site":"<generic>","tone":"light|dark","layout":"article|news","on_cut":true}} 3-5 s when a report, website, announcement or statement is named - 2-3 page shots in a row (1.1-3.2 s each) when several sources are named; "layout":"news" puts the shot's own clip in a picture card; no headline = img (a real screenshot) fills the band; "posts":["<post>",...] = a forum thread scrolled in bursts
  {{"type":"red_protocol_search","title":"<the result the story lands on>","results":["<5-8 short headline-like titles about the topic>"],"snippet":"<one sentence>","date":"<as spoken>","marker":"<the exact words of the title being read>","on_cut":true}} 3.5-5 s on "everyone was writing about it / searching for it" lines: 1.9 s of flashing results, then the landed one (marker: that phrase swept in red; leave it out for none)
  {{"type":"red_protocol_doc","title":"<report / paper title>","subtitle":"<Technical report | Paper | Book>","org":"<generic author line>","on_cut":true}} 3-5 s when a report, paper or PDF is named; "kind":"book" for a book cover; "scroll_at":<s> to scroll into it; no title = img (a real page / cover)
  {{"type":"red_protocol_page3d","mode":"card","headline":"<the site's headline>","standfirst":"<sub-line>","site":"<generic>","on_cut":true}} 3-6 s for a website / platform / blog / benchmark shown as an object (the card grows in from half size and turns into its 3D pose over a blurred picture that keeps moving: no "bg" = this shot's own footage, which carries on under the card - the safe default; to keep the PREVIOUS shot playing behind it, as the reference does: "bg":"media:<the previous shot's id>","bg_start":<0.3 + that shot's length in s> - without bg_start that clip restarts from its first frame, a jump at the cut); "mode":"band" (a dark blog page tilted across the band) | "stars" (a dark card over a starfield, "chart":{{"series":[{{"name":"<A>","points":[[x,y],...]}}],"x":"<axis>","caption":"<line>"}}); "out":true swings it back out
  {{"type":"red_protocol_post","handle":"@<the account the narration names>","text":"<the post's exact words as the narration quotes them (translated the way the narration translates them), 1-3 sentences>","at":[<s after the cut when sentence 2 is spoken>],"on_cut":true}} 6-10 s when someone's post / statement online is quoted (every sentence on its own line), over THAT person's photo or clip (bg); "stage":"space" + "keywords":["<word>"] for a post with no picture (~10 s). Never words the account did not post: no quoted post in the narration = no post card
  {{"type":"red_protocol_name_tag","name":"<FIRST LAST as spoken>","role":"<their role, short>","layout":"box"}} once per real person, on their first shot, over THEIR footage (the box finds the face; "layout":"lower" for a seated interview, "side" for a wide shot)
  {{"type":"red_protocol_red_type","text":"<the date / year / amount exactly as spoken, CAPS>","mode":"date"}} on the word, in an empty dark part of the shot ("x"/"y" px); "mode":"title" = a big date across the top; "mode":"count","value":<number as spoken>,"caption":"<WHAT IT COUNTS>" = a red counter
  {{"type":"red_protocol_world","scenes":["corridor","burst"],"rain":false,"on_cut":true}} 4-20 s on abstract AI lines with no literal footage (the AI thinking, spreading, escaping, networks of agents, "the system"): scenes corridor | burst | shaft | debris | tower | glyphs | network (ends in an explosion) | particles (a head breaking apart), ~3-6 s each; "rain":true dissolves the shot's own picture into it
  {{"type":"red_protocol_chapter","title":"CHAPTER <N>:","name":"<the chapter's name>"}} 3.9 s at every chapter start, with NO narration over it (leave a pause)
  {{"type":"red_protocol_footage","fit":"contain"}} only for 4:3 archive (pillarboxed inside the band) - plain shots need no template: every other plain clip gets the static scanlines by itself, stills push 0.55 %/s
- Never a real person's words as on-screen text unless the narration quotes them; never an outlet's masthead, a broadcaster's
  graphics, a company logo or a search engine's UI in a template - our own words and generic pages only.
""",
}


# ============================================================ preview reel (shareable media only: demo_pack/; its credits ship in PREVIEW_CREDITS + demo()'s docstring)
# One line per picture / clip of preview.mp4 + poster.jpg - the same lines go into the pack's request.json "preview_credits" and into
# preview.mp4's comment tag (CC BY 2.0 asks for the credit and the licence's address with every copy; the rest is credited anyway).
PREVIEW_CREDITS = [
    "Discover Supercomputer 5 - NASA Goddard Space Flight Center, photo NASA/Pat Izzo - public domain "
    "(NASA Image and Video Library GSFC_20171208_Archive_e002027) - cropped, colour-graded",
    "Aerial Views of Goddard: General Campus - NASA Goddard Space Flight Center / Scientific Visualization Studio - public domain "
    "(svs.gsfc.nasa.gov/14485) - colour-graded",
    "Pedestrian Area - Taurus Media Technik - no copyright, no restrictions (CC0, Wikimedia Commons) - cropped, colour-graded",
    "Station - Taurus Media Technik - no copyright, no restrictions (CC0, Wikimedia Commons) - colour-graded",
    "Laboratory scientist conducts an experiment with a Rotary evaporator - National Eye Institute, National Institutes of Health - "
    "CC BY 2.0 https://creativecommons.org/licenses/by/2.0/ (flickr.com/photos/nationaleyeinstitute/9955408003, Wikimedia Commons) - "
    "cropped, colour-graded",
    "Dark-haired woman by a tree - Allef Vinicius - CC0 (Unsplash, Wikimedia Commons) - cropped, colour-graded",
    "Man Hoodie Salamanca - Comete El Coco - CC0 (Unsplash, Wikimedia Commons) - cropped, colour-graded",
    "Staring out building windows - Alex Knight - CC0 (Unsplash, Wikimedia Commons) - cropped, colour-graded",
    "Bearded man in hoodie - Ryan Holloway - CC0 (Unsplash, Wikimedia Commons) - mirrored, cropped, colour-graded",
]


def _credits_md():
    """demo_pack/credits.json -> demo_pack/CREDITS.md (every picture / clip of the preview reel: source, author, licence, edit)"""
    p = os.path.join(HERE, "demo_pack", "credits.json")
    if not os.path.exists(p):
        return
    c = json.load(open(p, encoding="utf-8"))
    lines = ["# Preview reel credits (Red Protocol)", "",
             "Every picture / clip in the preview reel (preview.mp4, poster.jpg), its source, author and licence:", ""]
    for f, m in sorted(c.items()):
        lines.append(f"- `{f}` - {m.get('file')} - {m.get('author') or m.get('credit') or 'unknown author'} - {m.get('license')}"
                     + (f" {m['license_url']}" if m.get("license_url") else "") + f" - {m.get('page')}"
                     + (f" (cut {m['cut'][0]:g}-{m['cut'][0] + m['cut'][1]:g} s)" if m.get("cut") else "")
                     + (f"; original: {m['source']}" if m.get("source") else "")
                     + (f"; edit: {m['edit']}" if m.get("edit") else ""))
    by = [(f, m) for f, m in sorted(c.items()) if "CC BY" in str(m.get("license"))]
    lines += ["", "CC BY files (attribution required - it ships in theme.py PREVIEW_CREDITS, the demo() docstring, the pack's request.json "
                  "preview_credits and preview.mp4's comment tag): "
              + (", ".join(f"`{f}` ({m.get('author')}, {m.get('license', '').split(' (')[0]} {m.get('license_url', '')})".replace(" )", ")")
                           for f, m in by) or "none") + ".",
              "The red world, the pages, the search results, the document, the post card, the name tag, the red date and the chapter "
              "card are drawn by the template code (our own words). No reference footage, text, music, logos or CG renders; the "
              "people are non-notable stock models with invented names and roles.",
              "Shipped credit lines (PREVIEW_CREDITS):"] + [f"- {x}" for x in PREVIEW_CREDITS]
    open(os.path.join(HERE, "demo_pack", "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def demo(hf):
    """python -m app.reaper preview red_protocol -> every device once (~59 s) on an invented story: a city lets an AI run its power
    grid through a heat wave. Our own words only - no real event, person, company, outlet or handle, and none of the reference's
    headlines, dates or numbers; the mastheads (Quillmere, Nightdesk, Watchpoint), the name NADIA KESTREL and @gridroom_notes are
    coined and were web-checked. Media: only shareable files from demo_pack/ (never a cut of the references), credited here and in
    PREVIEW_CREDITS (the same lines ship in the pack's request.json "preview_credits" and in preview.mp4's comment tag):
    - aisle.jpg (the poster): 'Discover Supercomputer 5', NASA Goddard Space Flight Center, photo NASA/Pat Izzo - public domain
      (https://images.nasa.gov/details/GSFC_20171208_Archive_e002027) - cropped, colour-graded.
    - campus.mp4: 'Aerial Views of Goddard: General Campus', NASA Goddard Space Flight Center / Scientific Visualization Studio -
      public domain (https://svs.gsfc.nasa.gov/14485/) - one 3 s take, colour-graded.
    - feet.mp4 / city.mp4: the 'Pedestrian Area' and 'Station' sequences, Taurus Media Technik (2001; "Restrictions of use: No
      restrictions. Copyright: No Copyright", https://media.xiph.org/video/derf/y4m/ReadMe_1080p.txt) - CC0 on Wikimedia Commons
      (https://commons.wikimedia.org/wiki/File:Video_Codec_Test_pedestrian_area_1080p25.y4m.webm,
      https://commons.wikimedia.org/wiki/File:Video_Codec_Test_station2_1080p25.y4m.webm) - one take each, feet cropped to the
      legs, 25 -> 30 fps (0.83x), colour-graded.
    - lab.jpg: 'Laboratory scientist conducts an experiment with a Rotary evaporator', National Eye Institute, National Institutes of
      Health - licensed CC BY 2.0 (https://creativecommons.org/licenses/by/2.0/) -
      https://www.flickr.com/photos/nationaleyeinstitute/9955408003/ (Wikimedia Commons:
      https://commons.wikimedia.org/wiki/File:Laboratory_scientist_conducts_an_experiment_with_a_Rotary_evaporator.jpg) -
      cropped and colour-graded.
    - director.jpg / speaker.jpg / window.jpg / ceo_warm.jpg: Unsplash photos published before June 2017 under CC0 1.0 (kept on
      Wikimedia Commons) by Allef Vinicius, Comete El Coco, Alex Knight and Ryan Holloway - cropped, colour-graded (ceo_warm
      mirrored). The people are anonymous stock models; the name and the role on them are invented."""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    D = lambda f: os.path.join(HERE, "demo_pack", f)
    _credits_md()
    t = 0.0
    red_protocol_black(ctx, t, 0.8, mode="open"); t += 0.8                                       # black open (ref v1_w1@0.4)
    red_protocol_footage(ctx, t, 1.9, bg=D("campus.mp4"), scan=True); t += 1.9
    red_protocol_world(ctx, t, 7.0, scenes=[["corridor", 3.6], "burst"], rain=True, bg=D("aisle.jpg"), rain_at=0.5); t += 7.0
    red_protocol_search(ctx, t, 3.9, title="An AI kept the city's lights on through the heat wave",
                        results=["Inside the three nights the grid ran itself", "Operators confirm the model made every call",
                                 "What the trial log really shows", "No blackout, no one at the switch",
                                 "Engineers react to the grid trial", "A timeline of the heat wave"],
                        snippet="The operators say nobody touched a switch for three nights. The log lists every decision the model made.",
                        date="2 days ago", marker=True); t += 3.9
    red_protocol_footage(ctx, t, 2.1, bg=D("feet.mp4")); t += 2.1                              # one real take: legs on the pavement
    red_protocol_footage(ctx, t, 3.6, bg=D("director.jpg")); red_protocol_name_tag(ctx, t, 3.6, "NADIA KESTREL", "Grid director",
                                                                                     src=D("director.jpg")); t += 3.6
    red_protocol_post(ctx, t, 8.6, handle="@gridroom_notes",
                      text="Three nights and nobody touched a switch. The model made every call on its own.",
                      at=[3.3], bg=D("speaker.jpg")); t += 8.6
    red_protocol_footage(ctx, t, 3.4, bg=D("window.jpg")); red_protocol_black(ctx, t, 3.4, mode="hold", secs=1.8); t += 3.4
    red_protocol_marker(ctx, t, 5.4, headline="Heat wave: an AI ran the grid for three nights and no light went out",
                        standfirst="The city's operators handed the model the whole network and watched it balance demand through record heat.",
                        site="Quillmere", kicker="Tech · Energy", meta="Science desk · 6 min read",
                        marks=[{"words": "for three nights", "at": 3.9}]); t += 5.4
    red_protocol_page(ctx, t, 4.2, headline="Operators extend the grid trial to a second city after three quiet nights",
                      body="The utility says the model will take the night shift in a second city from next month, with engineers "
                           "watching every decision it makes, a manual switch kept within reach and the full log published "
                           "every morning.",
                      site="Nightdesk", kicker="Home / Energy", meta="By the energy desk · 15 July, 07:40", layout="news",
                      src=D("lab.jpg")); t += 4.2
    red_protocol_doc(ctx, t, 3.6, title="The night-shift model: three nights in a heat wave", subtitle="Field trial results",
                     org="City Grid Office"); t += 3.6
    red_protocol_footage(ctx, t, 1.2, bg=D("city.mp4")); t += 1.2                              # the shot the card swings in over:
    red_protocol_page3d(ctx, t, 4.6, mode="card", headline="Every decision the grid model made, in public",  # the same take carries on
                        standfirst="The full trial log is online, hour by hour, for anyone to check.", site="Watchpoint",
                        bg=D("city.mp4"), bg_start=1.2, src=D("lab.jpg")); t += 4.6
    red_protocol_footage(ctx, t, 2.6, bg=D("ceo_warm.jpg")); red_protocol_red_type(ctx, t + 0.4, 2.2, "12 JULY", x=150, y=492); t += 2.6
    red_protocol_chapter(ctx, t, 3.9, "CHAPTER 1:", "Nobody at the switch."); t += 3.9
    red_protocol_footage(ctx, t, 1.9, bg=D("campus.mp4"), scan=True); t += 1.9
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
