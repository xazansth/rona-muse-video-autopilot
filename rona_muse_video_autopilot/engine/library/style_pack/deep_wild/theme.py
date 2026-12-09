"""Deep Wild - a Video Reaper style (built-in style pack; a member's own user_styles/deep_wild/ wins).
Rebuilt by Claude with the Video Reaper from ocean / wilderness explainer documentaries (sibling style: apex_tier).
Every template: def deep_wild_<what>(ctx, t0, dur, **params) -> adds HTML to ctx (ctx.clip / ctx.bg / ctx.media) and GSAP lines to ctx.js.
Plans use it as shot["template"] = {"type": "deep_wild_<what>", ...}; params named bg / src default to the shot's own footage.

The look: "why does nature do this?" explainers. Cool, dark, vignetted real footage (ocean, ice, wilderness) cut every ~3.8 s and,
for about half the runtime, animated diagrams on a deep-navy stage with soft god-rays and drifting particles: translucent
specimen illustrations with a hand-written scale bar, glowing country outlines on a perspective grid, a stylised globe whose
region floods with colour, cross-sections with a glowing orange bedrock edge, thin timelines with orange pins and a cyan year.
Type: a heavy wide sans in white with ONE key word in glowing cyan (or hollow), small spaced caps labels, hand-written measures.

Layering (data-track-index): footage 4-5, navy stage 10, pictures / diagrams 12-13, look (grade, vignette) 20, text 24-26.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, random, re

ID = "deep_wild"
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = next((p for p in (os.path.join(HERE, "..", "..", "library", "fonts"), os.path.join(HERE, "..", "..", "..", "library", "fonts"))
              if os.path.isdir(p)), "")      # user_styles/<id>/ or library/style_pack/<id>/
NAVY_D, NAVY, NAVY_L = "#060C13", "#0C1824", "#17293A"
CYAN, CYAN_RGB, WHITE, GREY = "#8FE6F8", (143, 230, 248), "#EEF4F6", "#AEBBC2"
ORANGE, RED, ICE, ROCK, MINT = "#F0883E", "#E0483A", "#DCEFF5", "#4E3A2E", "#A8DCD2"
W, H = 1920, 1080


def _m():
    from studio import motion as M
    return M


def _cache(name):
    d = os.path.join(HERE, "cache"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def _is_video(src):
    return str(src).lower().endswith((".mp4", ".mov", ".webm", ".m4v"))


def _ok(src):
    return bool(src) and os.path.exists(str(src))


def _pic(ctx, src, t0, dur, style="", track=13, start=0.3, cls="", fit="cover"):
    """a picture inside a stage: a video is its own timed clip element (the renderer needs that), a still is an <img>"""
    rel = ctx.media(src)
    st = f"position:absolute;{style};object-fit:{fit}"
    if _is_video(src):
        return (f'<video id="{ctx.uid("pv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}" style="{st}"></video>')
    return f'<img class="{cls}" src="{rel}" style="{st}"/>'


def _bg(ctx, src, t0, dur, flt="", push=1.06, track=4):
    """full-frame footage / still with a slow push and an optional CSS filter"""
    b = ctx.bg(src, t0, dur, move="none", track=track)
    if flt:
        ctx.js.append(f'tl.set("#{b}",{{filter:"{flt}"}},{t0:.3f});')
    if push and push != 1:
        ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return b


def _num(v):
    s = str(v).replace(",", "").strip()
    try:
        f = float(s)
    except ValueError:
        return 0.0, 0
    return f, (len(s.split(".")[1]) if "." in s else 0)


def _count_js(sel, a, b, t, d, dec=0, ease="power2.out", comma=True):
    """a number that counts a -> b (seek-safe: onUpdate on a proxy object writes the text), with the thousands separator and decimal
    mark of the video's language (studio/vlang.py - 2026-11-15: a member's French video, whose style copied this, showed 2,243) and
    its grouping (VL.group_js: Spanish writes 2243 but 22.430 - 2026-11-15 review)"""
    from studio import vlang as VL
    g, dm = VL.seps()
    return (f'(function(){{var e=document.querySelector("{sel}");var o={{v:{a}}};'
            f'tl.fromTo(o,{{v:{a}}},{{v:{b},duration:{d:.2f},ease:"{ease}",onUpdate:function(){{var x=o.v.toFixed({dec});'
            + ('var p=x.split(".");p[0]=p[0].replace(' + VL.group_js() + ',' + json.dumps(g) + ');x=p.join(' + json.dumps(dm) + ');'
               if comma else '' if dm == "." else 'x=x.replace(".",' + json.dumps(dm) + ');')
            + f'if(e)e.textContent=x;}}}},{t:.3f});}})();')


def _fmt(v, dec=0):
    from studio import vlang as VL
    return VL.num(v, dec)                               # (the video's own way: "2,243" / "2 243" - 2026-11-15)


# ============================================================ shared stage (navy, god-rays, particles) + footage look
def _stage(ctx, t0, dur, rays=True, motes=True, seed=3, tint=None, track=10):
    """the reference's diagram stage: deep-navy radial gradient, slow soft light shafts from the top, drifting specks"""
    uid = ctx.uid("st")
    r = random.Random(seed)
    html = [f'<div class="dw-sky"{f" style={chr(34)}background:{tint}{chr(34)}" if tint else ""}></div>']
    if rays:
        for i, (x, w_, o) in enumerate(((560, 150, .22), (900, 90, .16), (1240, 200, .18), (1500, 70, .12))):
            html.append(f'<div class="dw-ray {uid}r{i}" style="left:{x}px;width:{w_}px;opacity:{o}"></div>')
    if motes:
        dots = []
        for i in range(46):
            x, y, s, o = r.uniform(0, W), r.uniform(0, H + 120), r.choice((2, 2, 3, 3, 4, 5)), r.uniform(.18, .6)
            dots.append(f'<i style="left:{x:.0f}px;top:{y:.0f}px;width:{s}px;height:{s}px;opacity:{o:.2f}"></i>')
        html.append(f'<div class="dw-motes {uid}m">{"".join(dots)}</div>')
    html.append('<div class="dw-vig"></div>')
    eid = ctx.clip("".join(html), t0, dur, track, cls="dw-stage")
    js = []
    if rays:
        for i in range(4):
            js.append(f'tl.fromTo("#{eid} .{uid}r{i}",{{x:{-40 + 25 * i}}},{{x:{50 - 20 * i},duration:{dur:.2f},ease:"sine.inOut"}},{t0:.3f});')
    if motes:
        js.append(f'tl.fromTo("#{eid} .{uid}m",{{y:0}},{{y:{-min(160, 26 * dur):.0f},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    ctx.js.extend(js)
    return eid


def _look(ctx, t0, dur, grade="cool", track=20):
    """the footage look: cool / deep-blue tint and a heavy dark vignette (the reference never shows a raw, bright frame)"""
    g = {"cool": "rgba(20,60,90,.18)", "deep": "rgba(10,40,120,.32)", "warm": "rgba(120,70,30,.12)", "none": "transparent"}.get(grade, grade)
    return ctx.clip(f'<div class="dw-tint" style="background:{g}"></div><div class="dw-vig"></div>', t0, dur, track, cls="dw-look")


def _foot(ctx, src, t0, dur, push=1.06, grade="cool", dim=None, track=4, look=True):
    """footage (or a still) as the shot's base, graded like the reference"""
    flt = "saturate(.82) contrast(1.06)" + (f" brightness({dim})" if dim else "")
    b = _bg(ctx, src, t0, dur, flt, push, track)
    if look:
        _look(ctx, t0, dur, grade)
    return b


# ============================================================ statement typography (shared)
def _words(text):
    """markup -> [(line, [(word, kind)])]: UPPERCASE word = big, lowercase = small caps, *WORD* = big cyan, ~WORD~ = big hollow,
    ' | ' breaks the line. A text with no lowercase at all is one size (all big)."""
    lines = []
    for ln in str(text or "").split("|"):
        ws = []
        for w in ln.split():
            if w.startswith("*") and w.endswith("*") and len(w) > 2:
                ws.append((w.strip("*"), "key"))
            elif w.startswith("~") and w.endswith("~") and len(w) > 2:
                ws.append((w.strip("~"), "hollow"))
            elif re.search(r"[a-z]", w) and not re.search(r"[A-Z]{2}", w):
                ws.append((w, "small"))
            else:
                ws.append((w, "big"))
        if ws:
            lines.append(ws)
    return lines


def _fit(lines, big, small, maxw=1640):
    """font sizes that keep the widest line inside maxw (Archivo Black caps ~0.80 em a letter)"""
    widest = 0.0
    for ws in lines:
        w = 0.0
        for word, k in ws:
            w += (len(word) + 0.6) * 0.80 * (small if k == "small" else big)
        widest = max(widest, w)
    k = min(1.0, maxw / max(1.0, widest))
    return big * k, small * k


def _statement_html(M, lines, big, small, uid):
    out = []
    for ws in lines:
        parts = []
        for word, k in ws:
            cls = {"big": "dw-w", "small": "dw-w dw-s", "key": "dw-w dw-key", "hollow": "dw-w dw-hol"}[k]
            fs = small if k == "small" else big
            parts.append(f'<span class="{cls} {uid}w" style="font-size:{fs:.0f}px">{M.esc(word.upper())}</span>')
        out.append(f'<div class="dw-line">{" ".join(parts)}</div>')
    return "".join(out)


def _words_js(sel, t, n, span):
    st = min(0.22, max(0.07, span / max(1, n)))
    return (f'tl.fromTo("{sel}",{{opacity:0,scale:.9,filter:"blur(8px)"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:0.28,'
            f'ease:"power3.out",stagger:{st:.3f}}},{t:.3f});')


# ============================================================ D1 statement
def deep_wild_statement(ctx, t0, dur, text="but it ISN'T.", bg=None, x=None, y=None, size=150, dim=0.42, stage=True):
    """the narrator's turn line, word by word, centred: lowercase words in smaller caps, UPPERCASE words big, *WORD* big glowing
    cyan, ~WORD~ big hollow outline, ' | ' = new line. bg = footage under it (dimmed to `dim`); none = the navy stage.
    x / y = centre of the block in px (default the frame centre). 2-7 words, 2.5-4 s."""
    M = _m()
    if _ok(bg):
        _foot(ctx, bg, t0, dur, push=1.05, dim=dim)
    elif stage:
        _stage(ctx, t0, dur, rays=False, seed=11)
    lines = _words(text) or [[("â€¦", "big")]]
    big, small = _fit(lines, size, size * 0.64)
    uid = ctx.uid("sm")
    cx, cy = (x if x is not None else 960), (y if y is not None else 540)
    eid = ctx.clip(f'<div class="dw-stm" style="left:{cx}px;top:{cy}px">{_statement_html(M, lines, big, small, uid)}</div>', t0, dur, 25)
    n = sum(len(ws) for ws in lines)
    ctx.js.append(M.centre_js(ctx, "dw-stm", f"#{eid} .dw-stm"))
    ctx.js.append(_words_js(f"#{eid} .{uid}w", t0 + 0.15, n, min(1.4, dur * 0.4)))
    ctx.js.append(f'tl.fromTo("#{eid} .dw-stm",{{scale:1}},{{scale:1.035,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D2 stat over footage
def deep_wild_stat(ctx, t0, dur, value=130, unit="MILLION", sub="", lead="", prefix="", unit_style="key", bg=None, pos="top",
                   count=True, decimals=None):
    """a big number over footage: the number in white heavy caps counts up, its unit in glowing cyan beside it (unit_style
    'key'), or small raised ('sup', e.g. Â°F / %); `lead` = a small italic word before it ('over'); `sub` = a line under it
    ('MÂ³ OF WATER EVERY SECOND' in spaced caps, or lowercase words 'miles per hour.' in bold). pos = top | center | right."""
    M = _m()
    if _ok(bg):
        _foot(ctx, bg, t0, dur, push=1.05, dim=0.85)
    else:
        _stage(ctx, t0, dur, seed=5)
    val, dec = _num(value)
    dec = dec if decimals is None else int(decimals)
    uid = ctx.uid("sn")
    pos_css = {"top": "left:960px;top:230px", "center": "left:960px;top:500px", "right": "left:1330px;top:300px",
               "left": "left:600px;top:300px"}.get(pos, "left:960px;top:230px")
    u = ""
    if unit:
        u = (f'<span class="dw-sup">{M.esc(unit)}</span>' if unit_style == "sup"
             else f'<span class="dw-key dw-sunit">&nbsp;{M.esc(str(unit).upper())}</span>')
    caps = bool(sub) and not re.search(r"[a-z]", str(sub))
    s_html = (f'<div class="{"dw-subc" if caps else "dw-subl"}">{M.esc(sub)}</div>' if sub else "")
    l_html = f'<span class="dw-lead">{M.esc(lead)}</span>' if lead else ""
    start = _fmt(0 if count else val, dec)
    html = (f'<div class="dw-stat" style="{pos_css}"><div class="dw-srow">{l_html}<span class="dw-num">{M.esc(prefix)}'
            f'<b class="{uid}n">{start}</b></span>{u}</div>{s_html}</div>')
    eid = ctx.clip(html, t0, dur, 25)
    ctx.js.append(M.centre_js(ctx, "dw-stat", f"#{eid} .dw-stat"))
    ctx.js.append(f'tl.fromTo("#{eid} .dw-srow",{{opacity:0,scale:.86,filter:"blur(10px)"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:0.4,ease:"power3.out"}},{t0 + 0.2:.3f});')
    if count and val:
        ctx.js.append(_count_js(f"#{eid} .{uid}n", 0, val, t0 + 0.2, min(1.4, dur * 0.4), dec))
    if sub:
        ctx.js.append(f'tl.fromTo("#{eid} .dw-subc,#{eid} .dw-subl",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{t0 + 0.7:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ specimen illustrations (cached RGBA)
def _specimen_png(src):
    """an illustration on transparency: a PNG with alpha is kept; a drawing on white becomes the reference's translucent
    'blueprint' animal (pale-cyan line work over a soft teal body); a photo is cut out (rembg) when available, else kept framed."""
    from PIL import Image
    sig = hashlib.md5(("spec3|" + os.path.abspath(src)).encode()).hexdigest()[:12]
    out = _cache(f"spec_{sig}.png")
    if os.path.exists(out):
        return out, "png"
    im = Image.open(src)
    im.load()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        a = im.getchannel("A")
        if a.getextrema()[0] < 200:
            bb = a.point(lambda v: 255 if v > 20 else 0).getbbox()
            (im.crop(bb) if bb else im).save(out)
            return out, "png"
    import numpy as np
    rgb = np.asarray(im.convert("RGB")).astype(np.float32)
    lum = rgb.mean(-1) / 255.0
    border = np.concatenate([lum[:6].ravel(), lum[-6:].ravel(), lum[:, :6].ravel(), lum[:, -6:].ravel()])
    if border.mean() > 0.88:                                     # a drawing on white -> blueprint specimen
        from PIL import ImageDraw, ImageFilter
        ink = np.clip((0.86 - lum) * 3.2, 0, 1)
        m = Image.fromarray(((lum > 0.80) * 255).astype(np.uint8))
        m = m.filter(ImageFilter.MinFilter(3))
        h_, w_ = lum.shape
        m2 = m.copy()
        for c in ((0, 0), (w_ - 1, 0), (0, h_ - 1), (w_ - 1, h_ - 1)):
            if m2.getpixel(c) == 255:
                ImageDraw.floodfill(m2, c, 128)
        outside = np.asarray(m2) == 128
        body = ~outside
        if body.mean() > 0.9 or body.mean() < 0.02:
            body = ink > 0.15
        body_a = np.asarray(Image.fromarray((body * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255.0
        shade = np.clip(0.55 + 0.45 * (1 - np.linspace(0, 1, h_))[:, None], 0, 1)
        col = np.zeros((h_, w_, 4), np.float32)
        teal = np.array([96, 168, 190], np.float32); line = np.array([214, 244, 252], np.float32)
        a_body = body_a * 0.42 * shade
        a_line = np.clip(ink * 1.15, 0, 1) * (body_a > 0.05)
        a = np.clip(a_body + a_line * (1 - a_body), 0, 1)
        rgbo = (teal * a_body[..., None] + line * a_line[..., None] * (1 - a_body[..., None])) / np.maximum(a[..., None], 1e-4)
        col[..., :3] = rgbo; col[..., 3] = a * 255
        img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGBA")
        bb = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        (img.crop(bb) if bb else img).save(out)
        return out, "png"
    try:                                                          # a photo: cut the animal out
        from rembg import remove, new_session
        try:
            sess = new_session("isnet-general-use")
        except Exception:
            sess = new_session()
        c = remove(im.convert("RGB"), session=sess)
        bb = c.getchannel("A").point(lambda v: 255 if v > 30 else 0).getbbox()
        if bb and (bb[2] - bb[0]) * (bb[3] - bb[1]) > 0.04 * c.size[0] * c.size[1]:
            c.crop(bb).save(out)
            return out, "png"
    except Exception:
        pass
    return src, "photo"


# ============================================================ D3 specimen + scale bar
def deep_wild_specimen(ctx, t0, dur, src=None, label="", scale="", width=1100, x=960, y=520, tint="navy", flip=False):
    """an animal / object as a clean illustration floating on the navy stage (god-rays, specks), gently drifting; `label` =
    small spaced caps top-left with a short rule (the species); `scale` = a hand-written measure under a bar the width of the
    animal ('5 m', '30 cm'). src = a PNG cut-out, a drawing on white (becomes a translucent blueprint animal) or a photo (cut
    out). tint = navy | red (a warm stage behind it, for danger / heat). Best 3-5 s."""
    M = _m()
    src = None if _is_video(src) else src     # (a clip - the shot's own footage the renderer fills - has no still to cut out, 2026-11-15)
    _stage(ctx, t0, dur, seed=7, tint=("radial-gradient(ellipse 60% 55% at 50% 50%,#5a1d17 0%,#2a0d0b 45%,#07080b 100%)" if tint == "red" else None))
    uid = ctx.uid("sp")
    html = []
    hgt = 0
    if _ok(src):
        from PIL import Image
        png, kind = _specimen_png(src)
        iw, ih = Image.open(png).size
        hgt = width * ih / max(1, iw)
        if hgt > 640:
            width = width * 640 / hgt; hgt = 640
        fl = "transform:scaleX(-1);" if flip else ""
        cls = "dw-spec" if kind == "png" else "dw-spec dw-specf"
        html.append(f'<div class="{uid}a" style="position:absolute;left:{x - width / 2:.0f}px;top:{y - hgt / 2:.0f}px;width:{width:.0f}px;height:{hgt:.0f}px">'
                    f'<img class="{cls}" src="{ctx.media(png)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;{fl}"/></div>')
    if scale:
        by = y + hgt / 2 + 34
        html.append(f'<div class="dw-bar {uid}b" style="left:{x - width / 2:.0f}px;top:{by:.0f}px;width:{width:.0f}px"><i></i><u></u><s></s></div>'
                    f'<div class="dw-hand {uid}h" style="left:{x - 300}px;width:600px;top:{by + 20:.0f}px">{M.esc(scale)}</div>')
    if label:
        html.append(f'<div class="dw-tag {uid}t">{M.esc(str(label).upper())}<span></span></div>')
    eid = ctx.clip("".join(html), t0, dur, 13)
    js = []
    if _ok(src):
        js.append(f'tl.fromTo("#{eid} .{uid}a",{{opacity:0,x:-60,scale:.94}},{{opacity:1,x:0,scale:1,duration:0.9,ease:"power2.out"}},{t0 + 0.05:.3f});')
        js.append(f'tl.to("#{eid} .{uid}a",{{x:40,y:-10,duration:{max(0.5, dur - 0.95):.2f},ease:"sine.inOut"}},{t0 + 0.95:.3f});')
    if scale:
        js.append(f'tl.fromTo("#{eid} .{uid}b",{{clipPath:"inset(0 50% 0 50%)"}},{{clipPath:"inset(0 0% 0 0%)",duration:0.6,ease:"power2.out"}},{t0 + 0.9:.3f});')
        js.append(f'tl.fromTo("#{eid} .{uid}h",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{t0 + 1.3:.3f});')
        js.append(f'tl.to("#{eid} .{uid}b,#{eid} .{uid}h",{{x:40,y:-10,duration:{max(0.5, dur - 0.95):.2f},ease:"sine.inOut"}},{t0 + 0.95:.3f});')
    if label:
        js.append(f'tl.fromTo("#{eid} .{uid}t",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.5,ease:"power2.out"}},{t0 + 0.3:.3f});')
        js.append(f'tl.fromTo("#{eid} .{uid}t span",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power2.out"}},{t0 + 0.45:.3f});')
    ctx.js.extend(js)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D4 versus (= then â‰ )
def deep_wild_versus(ctx, t0, dur, left="GIANT SQUID", right="COLOSSAL SQUID", img_a=None, img_b=None, flip_at=0.45, same=False):
    """two names people confuse: both spaced-caps labels fade in over ONE picture, an '=' appears between them; then the frame
    splits on a slanted white line - left half cool blue with img_a small, right half warm red with img_b bigger - and the '='
    becomes 'â‰ ' in a ring on the line. same = true keeps '=' (they ARE the same). img = cut-outs / drawings / photos. 4-6 s."""
    M = _m()
    _stage(ctx, t0, dur, rays=False, seed=21)
    uid = ctx.uid("vs")
    tf = t0 + dur * flip_at
    pa = _specimen_png(img_a)[0] if _ok(img_a) else None
    pb = _specimen_png(img_b)[0] if _ok(img_b) else pa
    html = [f'<div class="dw-vhalf dw-vl {uid}L"></div><div class="dw-vhalf dw-vr {uid}R"></div>',
            f'<svg class="dw-vline {uid}s" viewBox="0 0 1920 1080"><line x1="1010" y1="-20" x2="930" y2="1100"/></svg>']
    if pa:
        html.append(f'<img class="dw-spec {uid}one" src="{ctx.media(pa)}" style="position:absolute;left:560px;top:430px;width:800px;height:280px;object-fit:contain"/>')
        html.append(f'<img class="dw-spec {uid}a" src="{ctx.media(pa)}" style="position:absolute;left:120px;top:480px;width:660px;height:200px;object-fit:contain"/>')
    if pb:
        html.append(f'<img class="dw-spec {uid}b" src="{ctx.media(pb)}" style="position:absolute;left:1030px;top:420px;width:800px;height:320px;object-fit:contain"/>')
    html.append(f'<div class="dw-vlab {uid}l1" style="left:180px;width:600px">{M.esc(str(left).upper())}</div>'
                f'<div class="dw-vlab {uid}l2" style="left:1140px;width:600px">{M.esc(str(right).upper())}</div>'
                f'<div class="dw-veq {uid}e">=</div><div class="dw-vne {uid}n">{"=" if same else "&ne;"}</div>')
    eid = ctx.clip("".join(html), t0, dur, 13)
    js = [f'tl.set("#{eid} .{uid}L,#{eid} .{uid}R,#{eid} .{uid}s,#{eid} .{uid}a,#{eid} .{uid}b,#{eid} .{uid}n",{{opacity:0}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}one",{{opacity:0,x:-30}},{{opacity:.9,x:20,duration:{tf - t0:.2f},ease:"sine.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}l1",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.25:.3f});',
          f'tl.fromTo("#{eid} .{uid}l2",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.6:.3f});',
          f'tl.fromTo("#{eid} .{uid}e",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)"}},{t0 + 1.0:.3f});',
          f'tl.set("#{eid} .{uid}one,#{eid} .{uid}e",{{opacity:0}},{tf:.3f});',
          f'tl.set("#{eid} .{uid}L,#{eid} .{uid}R,#{eid} .{uid}s,#{eid} .{uid}n",{{opacity:1}},{tf:.3f});',
          f'tl.fromTo("#{eid} .{uid}s line",{{strokeDashoffset:1200}},{{strokeDashoffset:0,duration:0.35,ease:"power2.out"}},{tf:.3f});',
          f'tl.fromTo("#{eid} .{uid}n",{{scale:.4,rotation:-90}},{{scale:1,rotation:0,duration:0.4,ease:"back.out(2)"}},{tf + 0.1:.3f});',
          f'tl.fromTo("#{eid} .{uid}a",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.45,ease:"power2.out"}},{tf:.3f});',
          f'tl.fromTo("#{eid} .{uid}b",{{opacity:0,x:40}},{{opacity:1,x:0,duration:0.45,ease:"power2.out"}},{tf + 0.05:.3f});',
          f'tl.to("#{eid} .{uid}a,#{eid} .{uid}b",{{x:"+=16",duration:{max(0.4, t0 + dur - tf - 0.5):.2f},ease:"none"}},{tf + 0.5:.3f});']
    ctx.js.extend(js)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D5 timeline
def deep_wild_timeline(ctx, t0, dur, events=None, end="today", highlight=-1, span=None):
    """a thin horizontal timeline on the navy stage: ticks, orange pins rising one by one at their years (with a photo card
    above when given), the highlighted event's year in big glowing cyan with a bright dot. events = [[year, "label", "photo"?], ...]
    (2-5; label / photo optional); end = the label at the right end ('today', '' for none); span = [first, last] years of the line."""
    M = _m()
    events = [e if isinstance(e, (list, tuple)) else [e] for e in (events or [[1903, ""], [1958, ""], [2025, ""]])]
    ys = []
    for e in events:
        try:
            ys.append(float(str(e[0]).replace(",", "")))
        except ValueError:
            ys.append(float(len(ys)))
    lo, hi = (float(span[0]), float(span[1])) if span else (min(ys) - (max(ys) - min(ys) or 10) * 0.15, max(ys) + (max(ys) - min(ys) or 10) * 0.12)
    X0, X1, Y = 170, 1750, 760
    px = lambda yr: X0 + (yr - lo) / max(1e-6, hi - lo) * (X1 - X0)
    hi_i = highlight % len(events)
    _stage(ctx, t0, dur, rays=False, seed=31)
    uid = ctx.uid("tl")
    html = [f'<div class="dw-tline {uid}ln" style="left:{X0}px;top:{Y}px;width:{X1 - X0}px"></div>']
    for k in range(9):
        html.append(f'<div class="dw-tick {uid}k" style="left:{X0 + (X1 - X0) * (k + 0.5) / 9:.0f}px;top:{Y - 9}px"></div>')
    if end:
        html.append(f'<div class="dw-tend {uid}end" style="left:{X1 - 100}px;top:{Y - 44}px">{M.esc(end)}</div><div class="dw-tdot {uid}end" style="left:{X1 - 7}px;top:{Y - 7}px"></div>')
    n = len(events)
    gap = (dur - 1.4) / max(1, n)
    times = []
    for i, e in enumerate(events):
        x = px(ys[i]); at = t0 + 0.4 + gap * i; times.append(at)
        lab = e[1] if len(e) > 1 else ""
        img = e[2] if len(e) > 2 else None
        if i == hi_i:
            html.append(f'<div class="dw-tdot dw-tdh {uid}p{i}" style="left:{x - 11:.0f}px;top:{Y - 11}px"></div>'
                        f'<div class="dw-tyh {uid}y{i}" style="left:{x - 200:.0f}px;top:{Y + 40}px">{M.esc(e[0])}</div>')
        else:
            html.append(f'<div class="dw-pin {uid}p{i}" style="left:{x - 9:.0f}px;top:{Y - 58}px"><i></i><b></b></div>'
                        f'<div class="dw-ty {uid}y{i}" style="left:{x - 150:.0f}px;top:{Y + 26}px">{M.esc(e[0])}</div>')
        if lab:
            html.append(f'<div class="dw-tlab {uid}y{i}" style="left:{x - 180:.0f}px;top:{Y + (150 if i == hi_i else 72)}px">{M.esc(lab)}</div>')
        if _ok(img):
            cw = 360
            html.append(f'<div class="dw-tcard {uid}c{i}" style="left:{min(max(x - cw / 2, 60), 1860 - cw):.0f}px;top:{Y - 330}px;width:{cw}px;height:230px">'
                        f'{_pic(ctx, img, at, t0 + dur - at, "inset:0;width:100%;height:100%")}</div>')
    eid = ctx.clip("".join(html), t0, dur, 13)
    js = [f'tl.fromTo("#{eid} .{uid}ln",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"power2.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}k",{{opacity:0}},{{opacity:1,duration:0.2,stagger:0.04}},{t0 + 0.3:.3f});']
    if end:
        js.append(f'tl.fromTo("#{eid} .{uid}end",{{opacity:0}},{{opacity:1,duration:0.3}},{t0 + 0.6:.3f});')
    for i, at in enumerate(times):
        js.append(f'tl.fromTo("#{eid} .{uid}p{i}",{{opacity:0,y:20,scale:.5}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(2.2)"}},{at:.3f});'
                  f'tl.fromTo("#{eid} .{uid}y{i}",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{at + 0.1:.3f});')
        if len(events[i]) > 2 and _ok(events[i][2]):
            js.append(f'tl.fromTo("#{eid} .{uid}c{i}",{{opacity:0,y:30,scale:.9}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{at + 0.05:.3f});')
    js.append(f'tl.fromTo("#{eid}",{{scale:1}},{{scale:1.03,duration:{dur:.2f},ease:"none",transformOrigin:"50% 70%"}},{t0:.3f});')
    ctx.js.extend(js)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ projections + land (cached rasters)
def _ortho(lon0, lat0, lon, lat):
    """orthographic projection on the unit sphere -> (x, y, visible)"""
    p0, l0, p, l = map(math.radians, (lat0, lon0, lat, lon))
    cosc = math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l - l0)
    x = math.cos(p) * math.sin(l - l0)
    y = math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l - l0)
    return x, y, cosc > 0


def _features():
    from studio import geomap as G
    return json.load(open(os.path.join(G.MAPS, "geo", "countries50m.geojson"), encoding="utf-8"))["features"]


def _eq_mask(names=None, W_=4096):
    """equirectangular mask (W_ x W_/2) of every land polygon (names=None) or of the named countries. Cached."""
    from PIL import Image, ImageDraw
    key = "all" if not names else "|".join(sorted(n.lower() for n in names))
    p = _cache(f"eq_{hashlib.md5(key.encode()).hexdigest()[:10]}_{W_}.png")
    if os.path.exists(p):
        return p
    H_ = W_ // 2
    im = Image.new("L", (W_, H_), 0); d = ImageDraw.Draw(im)
    if names:
        from studio import geomap as G
        geoms = [G.country_geom(n) for n in names]
    else:
        geoms = [f["geometry"] for f in _features()]
    for g in geoms:
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            ring = poly[0]
            d.polygon([((lo + 180) / 360 * W_, (90 - la) / 180 * H_) for lo, la in ring], fill=255)
    im.save(p)
    return p


def _globe_imgs(lon0, lat0, hl_names=None, box=None, D=1000):
    """stylised Earth seen from space: deep-blue ocean with a faint sea-floor texture, ochre land with relief, white ice, a soft
    atmosphere rim (base PNG) + the highlight layer (the region flooded red, RGBA PNG). Cached."""
    sig = hashlib.md5(json.dumps(["g4", round(lon0, 2), round(lat0, 2), hl_names, box, D]).encode()).hexdigest()[:12]
    out = {"base": _cache(f"globe_{sig}.png"), "hl": _cache(f"globe_{sig}_hl.png"), "D": D}
    if os.path.exists(out["base"]) and os.path.exists(out["hl"]):
        return out
    import numpy as np
    from PIL import Image, ImageFilter
    from studio import geomap as G
    Image.MAX_IMAGE_PIXELS = None
    land = np.asarray(Image.open(_eq_mask()).convert("L"))
    LH, LW = land.shape
    bm = G._src()
    bmw = 4096
    bms = np.asarray(bm.resize((bmw, bmw // 2), Image.BILINEAR)).astype(np.float32)
    P = int(D * 1.2); R = D / 2
    ys, xs = np.mgrid[0:P, 0:P].astype(np.float32)
    x = (xs - P / 2) / R; y = -(ys - P / 2) / R
    rho = np.sqrt(x * x + y * y); inside = rho <= 1.0
    rc = np.clip(rho, 1e-6, 1.0); c = np.arcsin(rc)
    p0, l0 = math.radians(lat0), math.radians(lon0)
    sc, cc = np.sin(c), np.cos(c)
    lat = np.arcsin(np.clip(cc * math.sin(p0) + y * sc * math.cos(p0) / rc, -1, 1))
    lon = l0 + np.arctan2(x * sc, rc * cc * math.cos(p0) - y * sc * math.sin(p0))
    u = ((np.degrees(lon) + 180) % 360 / 360)
    v = np.clip((90 - np.degrees(lat)) / 180, 0, 0.9999)
    lm = land[(v * LH).astype(np.int32), (u * LW).astype(np.int32) % LW] > 127
    b = bms[(v * (bmw // 2)).astype(np.int32), (u * bmw).astype(np.int32) % bmw]
    lum = b.mean(-1) / 255.0
    ocean = np.array([22, 70, 120], np.float32) * (0.75 + 0.6 * lum[..., None]) + np.array([8, 22, 40], np.float32)
    ochre = np.array([196, 150, 82], np.float32) * (0.62 + 0.55 * lum[..., None])
    icec = np.array([226, 238, 244], np.float32)
    ice = (lum > 0.62) & lm
    rgb = np.where(lm[..., None], ochre, ocean)
    rgb = np.where(ice[..., None], icec * (0.85 + 0.15 * lum[..., None]), rgb)
    # light from the upper left + limb darkening
    lx, ly, lz = -0.45, 0.5, 0.74
    nz = np.sqrt(np.clip(1 - rc * rc, 0, 1))
    lam = np.clip(x * lx + y * ly + nz * lz, 0, 1)
    rgb = rgb * (0.30 + 0.85 * lam[..., None])
    alpha = Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
    disc = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA"); disc.putalpha(alpha)
    ring = (np.where(rho <= 1, np.clip(1 - (1 - rho) / 0.05, 0, 1) ** 3 * 0.55, 0)
            + np.where(rho > 1, np.clip(1 - (rho - 1) / 0.09, 0, 1) ** 2.2 * 0.75, 0))
    atm = Image.new("RGBA", (P, P), (110, 200, 255, 0)); atm.putalpha(Image.fromarray((ring * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(D / 220)))
    Image.alpha_composite(disc, atm).save(out["base"])
    # highlight: named countries (their land) and / or a lon-lat box (its ocean + land)
    hm = np.zeros_like(inside)
    if hl_names:
        hmask = np.asarray(Image.open(_eq_mask(hl_names)).convert("L"))
        HH, HW = hmask.shape
        hm |= hmask[(v * HH).astype(np.int32), (u * HW).astype(np.int32) % HW] > 127
    if box:
        lo_, la_ = np.degrees(lon), np.degrees(lat)
        lo_ = (lo_ + 180) % 360 - 180
        a0, b0, a1, b1 = [float(q) for q in box]
        bx = ((lo_ >= a0) & (lo_ <= a1) & (la_ >= b0) & (la_ <= b1)).astype(np.float32)
        # an organic edge (the reference paints a region, not a rectangle): blur the box and cut it with smooth noise
        rs = np.random.RandomState(7)
        nz_ = np.asarray(Image.fromarray((rs.rand(24, 24) * 255).astype(np.uint8)).resize((P, P), Image.BICUBIC)).astype(np.float32) / 255
        bxs = np.asarray(Image.fromarray((bx * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(D / 28))).astype(np.float32) / 255
        hm |= ((bxs + (nz_ - 0.5) * 0.45) > 0.5) & ~lm
    hm &= inside
    hA = Image.fromarray((hm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    red = np.array([224, 72, 58], np.float32) * (0.55 + 0.6 * lam[..., None])
    hl = Image.fromarray(np.clip(red, 0, 255).astype(np.uint8)).convert("RGBA"); hl.putalpha(hA.point(lambda q: int(q * 0.92)))
    edge = Image.fromarray((hm * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(3))
    glow = Image.new("RGBA", (P, P), (255, 150, 90, 0)); glow.putalpha(edge.point(lambda q: min(255, q * 3)))
    Image.alpha_composite(hl, glow).save(out["hl"])
    return out


def _hl_centre(lon0, lat0, hl_names, box, D):
    """frame position (relative to the globe box) of the highlighted region's centre"""
    pts = []
    if box:
        a0, b0, a1, b1 = [float(q) for q in box]
        pts.append(((a0 + a1) / 2, (b0 + b1) / 2))
    if hl_names:
        from studio import geomap as G
        x0, y0, x1, y1 = G.bbox(hl_names)
        pts.append(((x0 + x1) / 2, (y0 + y1) / 2))
    if not pts:
        return 0.5, 0.5
    lo = sum(p[0] for p in pts) / len(pts); la = sum(p[1] for p in pts) / len(pts)
    x, y, vis = _ortho(lon0, lat0, lo, la)
    P = D * 1.2
    return (P / 2 + x * D / 2) / P, (P / 2 - y * D / 2) / P


# ============================================================ D6 globe
def deep_wild_globe(ctx, t0, dur, lon=-30, lat=55, highlight=None, box=None, label="", size=860, spin=8, from_black=True):
    """a stylised Earth from space on black (deep-blue ocean, ochre land, white ice, a cyan atmosphere rim), slowly turning
    in; then a region floods red from its centre with a hot glowing edge (highlight = [country names], box = [lon0, lat0,
    lon1, lat1] for a sea) and a small spaced-caps label appears beside it. lon / lat = the point facing the camera. 4-6 s."""
    M = _m()
    names = [highlight] if isinstance(highlight, str) else (list(highlight) if highlight else None)
    try:
        g = _globe_imgs(float(lon), float(lat), names, box)
    except Exception:
        g = _globe_imgs(float(lon), float(lat), None, None)
        names = box = None
    uid = ctx.uid("gl")
    P = size * 1.2
    fx, fy = _hl_centre(float(lon), float(lat), names, box, g["D"])
    html = (f'<div class="dw-space"></div><div class="dw-gw {uid}w" style="left:{960 - P / 2:.0f}px;top:{540 - P / 2:.0f}px;width:{P:.0f}px;height:{P:.0f}px">'
            f'<img class="dw-gi" src="{ctx.media(g["base"])}"/>'
            f'<img class="dw-gi dw-ghl {uid}h" src="{ctx.media(g["hl"])}" style="--r:0%;-webkit-mask-image:radial-gradient(circle at {fx * 100:.1f}% {fy * 100:.1f}%,#000 var(--r),transparent calc(var(--r) + 8%));mask-image:radial-gradient(circle at {fx * 100:.1f}% {fy * 100:.1f}%,#000 var(--r),transparent calc(var(--r) + 8%))"/>'
            f'</div>')
    if label:
        lx = 960 - P / 2 + fx * P; ly = 540 - P / 2 + fy * P
        side = "right" if lx < 1300 else "left"
        st = f"left:{lx + 60:.0f}px" if side == "right" else f"right:{1920 - lx + 60:.0f}px;text-align:right"
        html += f'<div class="dw-glab {uid}l" style="{st};top:{ly - 18:.0f}px">{M.esc(str(label).upper())}</div>'
    html += '<div class="dw-vig"></div>'
    eid = ctx.clip(html, t0, dur, 12, cls="dw-stage")
    js = []
    if from_black:
        js.append(f'tl.fromTo("#{eid} .{uid}w",{{opacity:0}},{{opacity:1,duration:0.8,ease:"sine.out"}},{t0:.3f});')
    js.append(f'tl.fromTo("#{eid} .{uid}w",{{scale:.92,rotation:{-spin}}},{{scale:1.04,rotation:0,duration:{dur:.2f},ease:"power1.out"}},{t0:.3f});')
    if names or box:
        js.append(f'tl.fromTo("#{eid} .{uid}h",{{"--r":"0%"}},{{"--r":"62%",duration:{min(2.2, dur * 0.5):.2f},ease:"power1.inOut"}},{t0 + dur * 0.28:.3f});')
    if label:
        js.append(f'tl.fromTo("#{eid} .{uid}l",{{opacity:0,letterSpacing:"0.5em"}},{{opacity:1,letterSpacing:"0.3em",duration:0.6,ease:"power2.out"}},{t0 + dur * 0.45:.3f});')
    ctx.js.extend(js)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


# ============================================================ D7 country outline on the grid
def _outline_path(country, box_w=760, box_h=780):
    """SVG path of the country's rings in an orthographic view centred on it, fitted into box_w x box_h; + the projector"""
    from studio import geomap as G
    geom = G.country_geom(country)
    x0, y0, x1, y1 = G.bbox([country])
    lon0, lat0 = (x0 + x1) / 2, (y0 + y1) / 2
    rings = [r for r in G._rings(geom)]
    big = max(G._area(r) for r in rings)
    rings = [r for r in rings if G._area(r) >= big * 0.004]
    pts = [[_ortho(lon0, lat0, lo, la)[:2] for lo, la in r] for r in rings]
    xs = [p[0] for r in pts for p in r]; ys = [p[1] for r in pts for p in r]
    k = min(box_w / (max(xs) - min(xs) or 1), box_h / (max(ys) - min(ys) or 1))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    proj = lambda lo, la: ((_ortho(lon0, lat0, lo, la)[0] - cx) * k, -(_ortho(lon0, lat0, lo, la)[1] - cy) * k)
    d = ""
    for r in pts:
        step = max(1, len(r) // 900)
        rr = r[::step]
        d += "M" + " L".join(f"{(px - cx) * k:.1f},{-(py - cy) * k:.1f}" for px, py in rr) + " Z "
    return d, proj


def deep_wild_outline(ctx, t0, dur, country="Greenland", stat="", stat_sub="", fill="ice", ring=None, dots=None, label="", x=840):
    """one country as a glowing white outline on a faint perspective grid (navy): the line draws itself, the inside fills
    (fill = ice: white ice spreading from the centre over a dark rock rim; rock: brown; none), then cyan dots pop where things
    are (dots = [[lon, lat], ...]) and an orange hand-drawn ring circles a spot (ring = [lon, lat, radius km]); `stat` = a big
    number to the right that counts up ('80%', '2,200 m'), `stat_sub` its small line. 4-6 s."""
    M = _m()
    _stage(ctx, t0, dur, rays=False, motes=False, seed=41)
    uid = ctx.uid("ol")
    try:
        d, proj = _outline_path(country)
    except Exception:
        d, proj = "M-200,-260 L180,-300 L260,120 L-40,330 L-240,40 Z", (lambda lo, la: (0, 0))
    cy = 540
    svg = [f'<svg class="dw-osvg" viewBox="0 0 1920 1080"><defs>'
           f'<radialGradient id="{uid}ig" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="#F4FBFE"/><stop offset=".7" stop-color="#D3E8F0"/>'
           f'<stop offset="1" stop-color="#9FC3D2"/></radialGradient>'
           f'<clipPath id="{uid}cp"><path transform="translate({x},{cy})" d="{d}"/></clipPath></defs>'
           f'<g class="{uid}fill" clip-path="url(#{uid}cp)">'
           f'<rect x="0" y="0" width="1920" height="1080" fill="{"#3B2C23" if fill in ("ice", "rock") else "rgba(160,200,220,.10)"}"/>']
    if fill == "ice":
        svg.append(f'<g transform="translate({x},{cy})"><g class="{uid}ice"><path transform="scale(.86)" d="{d}" fill="url(#{uid}ig)"/></g></g>')
    svg.append('</g>')
    svg.append(f'<path class="dw-oglow {uid}g" transform="translate({x},{cy})" d="{d}"/>'
               f'<path class="dw-oline {uid}o" pathLength="1" transform="translate({x},{cy})" d="{d}"/>')
    dot_js = []
    for i, p in enumerate(dots or []):
        px, py = proj(float(p[0]), float(p[1]))
        svg.append(f'<circle class="dw-odot {uid}d" cx="{x + px:.0f}" cy="{cy + py:.0f}" r="7"/>')
    if ring:
        px, py = proj(float(ring[0]), float(ring[1]))
        from studio import geomap as G
        rk = float(ring[2]) if len(ring) > 2 else 300.0
        px2, _ = proj(float(ring[0]) + rk / (111.0 * max(0.2, math.cos(math.radians(float(ring[1]))))), float(ring[1]))
        rr = max(30.0, abs(px2 - px))
        rnd = random.Random(int(abs(px) + abs(py)))
        pts = []
        for k in range(0, 41):
            a = -1.9 + k / 40 * (2 * math.pi + 0.5)
            q = rr * (1 + rnd.uniform(-0.05, 0.05))
            pts.append(f"{x + px + q * math.cos(a):.1f},{cy + py + q * 0.92 * math.sin(a):.1f}")
        svg.append(f'<polyline class="dw-oring {uid}r" pathLength="1" points="{" ".join(pts)}"/>')
    svg.append('</svg>')
    grid = '<div class="dw-floor"><div></div></div>'
    side = ""
    if stat:
        m_ = re.match(r"^\s*([^\d\-âˆ’]*)([\-âˆ’]?[\d,]*\.?\d+)\s*(.*)$", str(stat))
        if m_:
            pre, num, suf = m_.groups()
            val, dec = _num(num.replace("âˆ’", "-"))
            side = (f'<div class="dw-ostat {uid}s"><span class="dw-num">{M.esc(pre)}<b class="{uid}n">0</b></span>'
                    f'<span class="dw-sup">{M.esc(suf)}</span>' + (f'<div class="dw-subc">{M.esc(stat_sub)}</div>' if stat_sub else "") + '</div>')
            dot_js.append(_count_js(f"#__E__ .{uid}n", 0, val, t0 + 1.4, 1.1, dec))
        else:
            side = f'<div class="dw-ostat {uid}s"><span class="dw-num">{M.esc(stat)}</span></div>'
    if label:
        side += f'<div class="dw-tag {uid}t">{M.esc(str(label).upper())}<span></span></div>'
    eid = ctx.clip(grid + "".join(svg) + side, t0, dur, 13)
    js = [f'tl.fromTo("#{eid} .dw-floor",{{opacity:0}},{{opacity:1,duration:0.8}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}o",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:1.0,ease:"power2.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}g",{{opacity:0}},{{opacity:1,duration:0.8}},{t0 + 0.6:.3f});',
          f'tl.fromTo("#{eid} .{uid}fill",{{opacity:0}},{{opacity:1,duration:0.5}},{t0 + 0.5:.3f});']
    if fill == "ice":
        js.append(f'tl.fromTo("#{eid} .{uid}ice",{{scale:.05,svgOrigin:"0 0"}},{{scale:1,svgOrigin:"0 0",duration:1.4,ease:"power2.out"}},{t0 + 0.6:.3f});')
    if dots:
        js.append(f'tl.fromTo("#{eid} .{uid}d",{{opacity:0,scale:0,transformOrigin:"50% 50%"}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(3)",stagger:0.05}},{t0 + 1.8:.3f});')
    if ring:
        js.append(f'tl.fromTo("#{eid} .{uid}r",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.7,ease:"power2.inOut"}},{t0 + dur * 0.55:.3f});')
    if stat:
        js.append(f'tl.fromTo("#{eid} .{uid}s",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.45,ease:"power2.out"}},{t0 + 1.3:.3f});')
    if label:
        js.append(f'tl.fromTo("#{eid} .{uid}t",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.5,ease:"power2.out"}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} .{uid}t span",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power2.out"}},{t0 + 0.45:.3f});')
    js.append(f'tl.fromTo("#{eid} .dw-osvg",{{scale:1}},{{scale:1.04,duration:{dur:.2f},ease:"none",transformOrigin:"{x}px 540px"}},{t0:.3f});')
    ctx.js.extend(js + [j.replace("__E__", eid) for j in dot_js])
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D8 cross-section
def _wave(x0, x1, y, amp, n, seed, step=40):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    pts = []
    x = x0
    while x <= x1 + 0.1:
        yy = y + amp * (0.6 * math.sin(x / 260 + ph[0]) + 0.3 * math.sin(x / 110 + ph[1]) + 0.1 * math.sin(x / 47 + ph[2]))
        pts.append((x, yy)); x += step
    return pts


def deep_wild_section(ctx, t0, dur, kind="ocean", depth="", marker_x=1180, marker_depth=0.72, top_label="", src=None):
    """a cut-away diagram: kind = ocean (sea surface with drifting ice, water banded from pale cyan to deep navy) or ice (a dome
    of ice with flow lines lying on mountains); the sea-floor / bedrock in brown with a glowing orange edge that draws itself;
    then a dashed measuring line drops from the surface to the marker (marker_x px, marker_depth 0-1 of the column) with the
    hand-written `depth` ('2,200 m'); src = optional small cut-out / drawing placed at the marker. 4-6 s."""
    M = _m()
    src = None if _is_video(src) else src     # (a clip - the shot's own footage the renderer fills - has no still to cut out, 2026-11-15)
    _stage(ctx, t0, dur, rays=False, motes=True, seed=51)
    uid = ctx.uid("cs")
    top = 330 if kind == "ocean" else 260
    floor = _wave(-40, 1960, 880, 55, 0, 7)
    floor_d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in floor)
    rock = floor_d + " L1960,1100 L-40,1100 Z"
    if kind == "ice":
        dome = [(x, 880 - 520 * max(0.0, 1 - ((x - 960) / 1000) ** 2) ** 0.5) for x in range(-40, 1961, 40)]
        body = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in dome) + " L" + " L".join(f"{x:.0f},{y:.0f}" for x, y in reversed(floor)) + " Z"
        lines = []
        for k in range(1, 8):
            f = k / 8
            pts = [(x, y + (880 - y) * f) for x, y in dome]
            lines.append("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts))
        surf_y = lambda x: 880 - 520 * max(0.0, 1 - ((x - 960) / 1000) ** 2) ** 0.5
        grad = '<stop offset="0" stop-color="#D9F0F7"/><stop offset=".35" stop-color="#8CC8DE"/><stop offset="1" stop-color="#2D6E92"/>'
    else:
        surf = _wave(-40, 1960, top, 6, 0, 3)
        body = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in surf) + " L" + " L".join(f"{x:.0f},{y:.0f}" for x, y in reversed(floor)) + " Z"
        lines = []
        for k in range(1, 9):
            f = k / 9
            pts = [(x, top + (fy - top) * f + 6 * math.sin(x / 150 + k)) for (x, fy) in floor]
            lines.append("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts))
        surf_y = lambda x: top
        grad = '<stop offset="0" stop-color="#6FC3D9"/><stop offset=".25" stop-color="#2C7FA3"/><stop offset=".7" stop-color="#123F63"/><stop offset="1" stop-color="#0A2236"/>'
    floes = ""
    if kind == "ocean":
        r = random.Random(5)
        for k in range(7):
            fx = 80 + k * 270 + r.uniform(-40, 40); fw = r.uniform(90, 190)
            floes += f'<path class="{uid}f" d="M{fx:.0f},{top + 2} l{fw * .1:.0f},-14 l{fw * .8:.0f},-4 l{fw * .1:.0f},18 Z" fill="#EAF6FA" opacity=".92"/>'
    # marker
    fy_m = next((y for x, y in floor if x >= marker_x), 880)
    sy = surf_y(marker_x)
    my = sy + (fy_m - sy) * float(marker_depth)
    svg = (f'<svg class="dw-csvg" viewBox="0 0 1920 1080"><defs><linearGradient id="{uid}w" x1="0" y1="0" x2="0" y2="1">{grad}</linearGradient>'
           f'<linearGradient id="{uid}r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6A4A36"/><stop offset="1" stop-color="#2B1D16"/></linearGradient></defs>'
           f'<g class="{uid}body"><path d="{body}" fill="url(#{uid}w)"/>'
           + "".join(f'<path d="{l}" class="dw-cl"/>' for l in lines) + f'{floes}</g>'
           f'<path class="{uid}rock" d="{rock}" fill="url(#{uid}r)"/>'
           f'<path class="dw-cedge-g {uid}eg" d="{floor_d}"/><path class="dw-cedge {uid}e" pathLength="1" d="{floor_d}"/>'
           f'<line class="dw-cmeas {uid}m" x1="{marker_x}" y1="{sy:.0f}" x2="{marker_x}" y2="{my:.0f}"/>'
           f'<path class="dw-carrow {uid}a" d="M{marker_x - 12},{my - 18:.0f} L{marker_x},{my:.0f} L{marker_x + 12},{my - 18:.0f}"/>'
           f'<circle class="dw-cdot {uid}d" cx="{marker_x}" cy="{my:.0f}" r="10"/></svg>')
    extra = ""
    if depth:
        extra += f'<div class="dw-hand dw-chand {uid}h" style="left:{marker_x + 34}px;top:{(sy + my) / 2 - 34:.0f}px">{M.esc(depth)}</div>'
    if _ok(src):
        png, kind_ = _specimen_png(src)
        extra += (f'<img class="dw-spec {uid}s" src="{ctx.media(png)}" style="position:absolute;left:{marker_x - 420}px;top:{my - 70:.0f}px;'
                  f'width:380px;height:140px;object-fit:contain"/>')
    if top_label:
        extra += f'<div class="dw-tag {uid}t">{M.esc(str(top_label).upper())}<span></span></div>'
    eid = ctx.clip(svg + extra, t0, dur, 13)
    js = [f'tl.fromTo("#{eid} .{uid}rock",{{y:120}},{{y:0,duration:0.6,ease:"power3.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}body",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.6,ease:"power2.out"}},{t0:.3f});',
          f'tl.fromTo("#{eid} .{uid}e",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:1.1,ease:"power1.inOut"}},{t0 + 0.6:.3f});',
          f'tl.fromTo("#{eid} .{uid}eg",{{opacity:0}},{{opacity:1,duration:0.8}},{t0 + 1.0:.3f});',
          f'tl.fromTo("#{eid} .{uid}m",{{attr:{{y2:{sy:.0f}}}}},{{attr:{{y2:{my:.0f}}},duration:0.8,ease:"power2.inOut"}},{t0 + 1.4:.3f});',
          f'tl.fromTo("#{eid} .{uid}a,#{eid} .{uid}d",{{opacity:0}},{{opacity:1,duration:0.25}},{t0 + 2.1:.3f});']
    if kind == "ocean":
        js.append(f'tl.fromTo("#{eid} .{uid}f",{{x:0}},{{x:60,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if depth:
        js.append(f'tl.fromTo("#{eid} .{uid}h",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.35}},{t0 + 1.9:.3f});')
    if _ok(src):
        js.append(f'tl.fromTo("#{eid} .{uid}s",{{opacity:0,x:-80}},{{opacity:1,x:0,duration:1.2,ease:"power2.out"}},{t0 + 1.8:.3f});')
    if top_label:
        js.append(f'tl.fromTo("#{eid} .{uid}t",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.5}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} .{uid}t span",{{scaleX:0}},{{scaleX:1,duration:0.6}},{t0 + 0.45:.3f});')
    js.append(f'tl.fromTo("#{eid} .dw-csvg",{{scale:1}},{{scale:1.05,duration:{dur:.2f},ease:"none",transformOrigin:"{marker_x}px 600px"}},{t0:.3f});')
    ctx.js.extend(js)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D9 depth HUD over footage
def deep_wild_depth(ctx, t0, dur, bg=None, depth_from=0, depth_to=600, unit="m", label="DEPTH", target=None, grade="deep"):
    """dive footage under a deep-blue grade with the HUD: small 'DEPTH' caps + a counter top-right that runs depth_from ->
    depth_to, and four viewfinder corners that close in from the frame edges onto the subject (target = [x, y, w, h] as
    fractions of the frame; default the centre). 3-6 s."""
    M = _m()
    if _ok(bg):
        _foot(ctx, bg, t0, dur, push=1.08, grade=grade)
    else:
        _stage(ctx, t0, dur, seed=61, tint="radial-gradient(ellipse 70% 65% at 50% 50%,#1440a8 0%,#0b2260 45%,#040a1c 100%)")
    uid = ctx.uid("dp")
    tx, ty, tw, th = (target or [0.36, 0.30, 0.28, 0.40])
    X, Y, Wd, Hd = tx * W, ty * H, tw * W, th * H
    val, dec = _num(depth_to)
    a0, _ = _num(depth_from)
    html = (f'<div class="dw-hud {uid}u"><div class="dw-hudl">{M.esc(str(label).upper())}</div>'
            f'<div class="dw-hudv"><b class="{uid}n">{_fmt(a0, dec)}</b> {M.esc(unit)}</div></div>'
            f'<div class="dw-vf {uid}v" style="left:{X:.0f}px;top:{Y:.0f}px;width:{Wd:.0f}px;height:{Hd:.0f}px"><i class="a"></i><i class="b"></i><i class="c"></i><i class="d"></i></div>')
    eid = ctx.clip(html, t0, dur, 25)
    ctx.js += [f'tl.fromTo("#{eid} .{uid}u",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.15:.3f});',
               _count_js(f"#{eid} .{uid}n", a0, val, t0 + 0.2, max(0.8, dur * 0.7), dec, ease="power1.inOut"),
               f'tl.fromTo("#{eid} .{uid}v",{{scale:2.2,opacity:0}},{{scale:1,opacity:1,duration:0.9,ease:"power3.out"}},{t0 + 0.4:.3f});',
               f'tl.to("#{eid} .{uid}v",{{scale:1.05,duration:0.5,ease:"sine.inOut",yoyo:true,repeat:1}},{t0 + 1.4:.3f});']
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D10 framed inset + hand-drawn circle
def deep_wild_inset(ctx, t0, dur, src=None, circle=None, credit="", start=0.3):
    """a real photo / clip shown as a framed picture (no border, deep shadow) over a blurred, darkened copy of itself, slowly
    pushing in; a red hand-drawn loop draws itself around the detail (circle = [x, y, r] as fractions of the picture: x / y
    0-1, r of its width). credit = a small caption bottom-left (the photo's source / licence). 3-5 s."""
    M = _m()
    if not _ok(src):
        _stage(ctx, t0, dur, seed=71)
        return
    uid = ctx.uid("in")
    CW, CH = 1240, 700
    cx0, cy0 = 960 - CW / 2, 520 - CH / 2
    loop = ""
    if circle:
        fx, fy, fr = [float(q) for q in (list(circle) + [0.12])[:3]]
        r_ = fr * CW; px, py = cx0 + fx * CW, cy0 + fy * CH
        rnd = random.Random(int(fx * 1000 + fy * 100))
        pts = []
        for k in range(0, 72):
            a = -2.2 + k / 71 * (2 * math.pi + 0.7)
            q = r_ * (1 + 0.035 * math.sin(k * 0.9 + fx * 7) + rnd.uniform(-0.012, 0.012)) * (1 + 0.05 * k / 71)
            pts.append(f"{px + q * math.cos(a):.1f},{py + q * 0.86 * math.sin(a):.1f}")
        loop = f'<svg class="dw-loop" viewBox="0 0 1920 1080"><polyline class="{uid}c" pathLength="1" points="{" ".join(pts)}"/></svg>'
    html = (f'<div class="dw-inb">{_pic(ctx, src, t0, dur, "inset:-40px;width:2000px;height:1160px", start=start, cls="dw-blur")}</div>'
            f'<div class="dw-inc {uid}k" style="left:{cx0:.0f}px;top:{cy0:.0f}px;width:{CW}px;height:{CH}px">'
            f'{_pic(ctx, src, t0, dur, "inset:0;width:100%;height:100%", start=start, track=14)}</div>{loop}'
            + (f'<div class="dw-credit">{M.esc(credit)}</div>' if credit else ""))
    eid = ctx.clip(html, t0, dur, 12, cls="dw-stage")
    ctx.js += [f'tl.fromTo("#{eid} .{uid}k",{{opacity:0,scale:.94}},{{opacity:1,scale:1,duration:0.5,ease:"power3.out"}},{t0:.3f});',
               f'tl.to("#{eid} .{uid}k",{{scale:1.04,duration:{max(0.4, dur - 0.5):.2f},ease:"none"}},{t0 + 0.5:.3f});']
    if circle:
        ctx.js += [f'tl.fromTo("#{eid} .{uid}c",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.7,ease:"power2.inOut"}},{t0 + min(1.0, dur * 0.35):.3f});',
                   f'tl.to("#{eid} .dw-loop",{{scale:1.04,duration:{max(0.4, dur - 0.5):.2f},ease:"none",transformOrigin:"960px 520px"}},{t0 + 0.5:.3f});']
    _look(ctx, t0, dur, "none")


# ============================================================ D11 inline phrase (small words + one heavy word / hand note)
def deep_wild_phrase(ctx, t0, dur, text="a hard WALL of physics.", bg=None, pos="low", hand=False, dim=0.8):
    """a quiet line low on the frame over footage or a diagram: small medium-weight words with ONE word in heavy pale-teal
    caps (write it in UPPERCASE), appearing word by word. hand = true: a hand-written aside instead ('no clue.'), typed
    letter by letter, centred. pos = low | mid | top."""
    M = _m()
    if _ok(bg):
        _foot(ctx, bg, t0, dur, push=1.05, dim=dim)
    uid = ctx.uid("ph")
    top = {"low": 700, "mid": 470, "top": 180}.get(pos, 700)
    if hand:
        letters = "".join(f'<span class="{uid}c">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in str(text))
        eid = ctx.clip(f'<div class="dw-phh" style="top:{top}px">{letters}</div>', t0, dur, 25)
        n = len(str(text))
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{opacity:0}},{{opacity:1,duration:0.01,stagger:{min(0.09, 0.9 / max(1, n)):.3f}}},{t0 + 0.2:.3f});')
    else:
        parts = []
        for w in str(text).split():
            big = bool(re.search(r"[A-Z]{2}", w)) and not re.search(r"[a-z]", w)
            parts.append(f'<span class="{"dw-phb" if big else "dw-phs"} {uid}w">{M.esc(w)}</span>')
        eid = ctx.clip(f'<div class="dw-ph" style="top:{top}px">{" ".join(parts)}</div>', t0, dur, 25)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}w",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.3,ease:"power2.out",stagger:0.22}},{t0 + 0.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ============================================================ D12 graded footage (hero shot)
def deep_wild_footage(ctx, t0, dur, bg=None, push=1.07, grade="cool", label=""):
    """a hero footage shot in the reference's grade: a little desaturated, cool (grade = cool | deep | warm | none) under a
    heavy dark vignette, slow push-in; label = optional small spaced caps tag top-left with a rule (the place / species)."""
    M = _m()
    if _ok(bg):
        _foot(ctx, bg, t0, dur, push=push, grade=grade)
    else:
        _stage(ctx, t0, dur, seed=81)
    if label:
        uid = ctx.uid("ft")
        eid = ctx.clip(f'<div class="dw-tag {uid}t">{M.esc(str(label).upper())}<span></span></div>', t0, dur, 25)
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}t",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.5}},{t0 + 0.4:.3f});'
                      f'tl.fromTo("#{eid} .{uid}t span",{{scaleX:0}},{{scaleX:1,duration:0.6}},{t0 + 0.55:.3f});')
        M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


TEMPLATES = [deep_wild_statement, deep_wild_stat, deep_wild_specimen, deep_wild_versus, deep_wild_timeline, deep_wild_globe,
             deep_wild_outline, deep_wild_section, deep_wild_depth, deep_wild_inset, deep_wild_phrase, deep_wild_footage]

CSS = """
.dw-stage{overflow:hidden;background:__NAVY_D__}
.dw-sky,.dw-space{position:absolute;inset:0;background:radial-gradient(ellipse 75% 70% at 50% 45%,#13283a 0%,#0b1824 48%,#05090f 100%)}
.dw-space{background:radial-gradient(ellipse 70% 70% at 50% 50%,#0a121c 0%,#04070b 70%,#020304 100%)}
.dw-ray{position:absolute;top:-200px;height:1300px;transform:rotate(16deg);transform-origin:50% 0;filter:blur(26px);
  background:linear-gradient(180deg,rgba(150,215,240,.75) 0%,rgba(110,180,220,.25) 45%,rgba(90,150,200,0) 85%)}
.dw-motes{position:absolute;left:0;top:0;width:1920px;height:1300px}
.dw-motes i{position:absolute;border-radius:50%;background:#bfe6f3;box-shadow:0 0 6px rgba(170,225,245,.7)}
.dw-vig{position:absolute;inset:0;background:radial-gradient(ellipse 78% 74% at 50% 48%,transparent 48%,rgba(2,5,9,.55) 80%,rgba(1,3,6,.9) 100%)}
.dw-look{pointer-events:none}.dw-tint{position:absolute;inset:0;mix-blend-mode:multiply}
/* statement */
.dw-stm{position:absolute;transform:translate(-50%,-50%);text-align:center;white-space:nowrap}
.dw-line{line-height:1.02;margin:6px 0}
.dw-w{display:inline-block;margin:0 .14em;font-family:'DWh';font-weight:400;color:__WHITE__;letter-spacing:.005em;
  text-shadow:0 4px 26px rgba(0,0,0,.55),0 0 2px rgba(0,0,0,.4)}
.dw-s{color:#DCE6EA}
.dw-key{color:__CYAN__;text-shadow:0 0 22px rgba(120,220,250,.55),0 0 6px rgba(160,235,255,.6),0 4px 24px rgba(0,0,0,.5)}
.dw-hol{color:transparent;-webkit-text-stroke:3px rgba(236,244,247,.92);text-shadow:none}
/* stat */
.dw-stat{position:absolute;transform:translate(-50%,-50%);text-align:center;white-space:nowrap}
.dw-srow{display:inline-flex;align-items:baseline;gap:10px}
.dw-num{font-family:'DWh';font-size:150px;line-height:1;color:__WHITE__;text-shadow:0 6px 30px rgba(0,0,0,.55)}
.dw-num b{font-weight:400}
.dw-sunit{font-family:'DWh';font-size:150px;line-height:1}
.dw-sup{font-family:'DWh';font-size:64px;color:__WHITE__;align-self:flex-start;margin-top:14px;text-shadow:0 4px 18px rgba(0,0,0,.5)}
.dw-lead{font-family:'DWli';font-style:italic;font-weight:700;font-size:52px;color:__WHITE__;margin-right:6px;text-shadow:0 3px 14px rgba(0,0,0,.6)}
.dw-subc{font-family:'DWl';font-weight:600;font-size:26px;letter-spacing:.24em;color:#D6E3E8;margin-top:12px;text-shadow:0 2px 10px rgba(0,0,0,.7)}
.dw-subl{font-family:'DWl';font-weight:600;font-size:44px;color:__WHITE__;margin-top:6px;text-align:right;text-shadow:0 3px 14px rgba(0,0,0,.6)}
/* specimen */
.dw-spec{filter:drop-shadow(0 0 14px rgba(140,220,245,.28)) drop-shadow(0 18px 30px rgba(0,0,0,.45))}
.dw-specf{border-radius:6px;object-fit:cover !important;box-shadow:0 26px 60px rgba(0,0,0,.6)}
.dw-bar{position:absolute;height:22px}
.dw-bar i{position:absolute;left:0;right:0;top:10px;height:3px;background:#E8F2F5;box-shadow:0 0 8px rgba(200,240,255,.5)}
.dw-bar u,.dw-bar s{position:absolute;top:0;width:3px;height:22px;background:#E8F2F5}.dw-bar u{left:0}.dw-bar s{right:0}
.dw-hand{position:absolute;text-align:center;font-family:'DWk';font-weight:700;font-style:italic;font-size:46px;color:#E4EEF2;
  text-shadow:0 2px 10px rgba(0,0,0,.6)}
.dw-tag{position:absolute;left:96px;top:86px;font-family:'DWl';font-weight:600;font-size:24px;letter-spacing:.32em;color:#DDE8EC;white-space:nowrap}
.dw-tag span{position:absolute;left:0;bottom:-12px;width:120px;height:2px;background:rgba(220,235,240,.7);transform-origin:0 50%}
/* versus */
.dw-vhalf{position:absolute;top:0;height:1080px}
.dw-vl{left:0;width:1010px;background:radial-gradient(ellipse 70% 60% at 40% 60%,rgba(30,90,140,.35),rgba(5,12,20,0) 70%);
  clip-path:polygon(0 0,1010px 0,930px 1080px,0 1080px)}
.dw-vr{left:0;width:1920px;background:radial-gradient(ellipse 50% 60% at 75% 60%,rgba(170,50,35,.55),rgba(60,15,10,.35) 55%,rgba(5,8,12,0) 100%);
  clip-path:polygon(1010px 0,1920px 0,1920px 1080px,930px 1080px)}
.dw-vline{position:absolute;inset:0;width:1920px;height:1080px}
.dw-vline line{stroke:#EEF6F8;stroke-width:3;stroke-dasharray:1200;filter:drop-shadow(0 0 6px rgba(220,245,255,.8))}
.dw-vlab{position:absolute;top:280px;text-align:center;font-family:'DWl';font-weight:600;font-size:30px;letter-spacing:.26em;color:#E6EEF1;white-space:nowrap}
.dw-veq{position:absolute;left:930px;top:262px;width:60px;text-align:center;font-family:'DWl';font-weight:600;font-size:56px;color:#CFDCE1}
.dw-vne{position:absolute;left:964px;top:272px;width:56px;height:56px;margin-left:-28px;border-radius:50%;border:2px solid #E6EEF1;background:#0d1822;
  text-align:center;line-height:50px;font-family:'DWl';font-weight:600;font-size:36px;color:#F2F7F9}
/* timeline */
.dw-tline{position:absolute;height:3px;background:linear-gradient(90deg,rgba(200,215,222,.15),rgba(200,215,222,.75) 12%,rgba(200,215,222,.75));transform-origin:0 50%}
.dw-tick{position:absolute;width:2px;height:20px;background:rgba(210,222,228,.6)}
.dw-pin{position:absolute;width:18px;height:58px}.dw-pin i{position:absolute;left:0;top:0;width:18px;height:18px;border-radius:50%;background:#B9533F;box-shadow:0 0 10px rgba(240,120,80,.6)}
.dw-pin b{position:absolute;left:8px;top:16px;width:2px;height:42px;background:#B9533F}
.dw-tdot{position:absolute;width:14px;height:14px;border-radius:50%;background:#DDE8EC}
.dw-tdh{width:22px;height:22px;background:__CYAN__;box-shadow:0 0 18px rgba(140,230,250,.9),0 0 40px rgba(140,230,250,.5)}
.dw-ty{position:absolute;width:300px;text-align:center;font-family:'DWh';font-size:34px;color:#DCE6EA}
.dw-tyh{position:absolute;width:400px;text-align:center;font-family:'DWh';font-size:96px;line-height:1;color:__CYAN__;
  text-shadow:0 0 26px rgba(120,220,250,.6),0 0 6px rgba(170,240,255,.7)}
.dw-tlab{position:absolute;width:360px;text-align:center;font-family:'DWl';font-weight:600;font-size:22px;letter-spacing:.2em;color:#AFC0C8;text-transform:uppercase}
.dw-tend{position:absolute;width:200px;text-align:center;font-family:'DWl';font-weight:600;font-size:22px;color:#C9D6DC}
.dw-tcard{position:absolute;overflow:hidden;box-shadow:0 20px 50px rgba(0,0,0,.6);background:#111}
/* globe */
.dw-gw{position:absolute;transform-origin:50% 50%}.dw-gi{position:absolute;left:0;top:0;width:100%;height:100%}
.dw-glab{position:absolute;font-family:'DWl';font-weight:600;font-size:26px;letter-spacing:.3em;color:#F2F6F8;white-space:nowrap;
  text-shadow:0 2px 12px rgba(0,0,0,.8)}
/* outline */
.dw-floor{position:absolute;left:-480px;top:430px;width:2880px;height:900px;perspective:900px}
.dw-floor div{position:absolute;inset:0;transform:rotateX(62deg);transform-origin:50% 0;
  background-image:linear-gradient(rgba(120,170,200,.10) 2px,transparent 2px),linear-gradient(90deg,rgba(120,170,200,.10) 2px,transparent 2px);
  background-size:150px 150px;-webkit-mask-image:radial-gradient(ellipse 50% 60% at 50% 20%,#000 30%,transparent 80%);mask-image:radial-gradient(ellipse 50% 60% at 50% 20%,#000 30%,transparent 80%)}
.dw-osvg,.dw-csvg,.dw-loop{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}
.dw-oline{fill:none;stroke:#F2FAFD;stroke-width:4;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1}
.dw-oglow{fill:none;stroke:rgba(170,225,245,.55);stroke-width:16;filter:blur(10px)}
.dw-odot{fill:#3FD0F0;filter:drop-shadow(0 0 6px rgba(80,220,250,.9))}
.dw-oring{fill:none;stroke:__ORANGE__;stroke-width:6;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;
  filter:drop-shadow(0 0 6px rgba(240,140,60,.6))}
.dw-ostat{position:absolute;left:1340px;top:420px;white-space:nowrap}
.dw-ostat .dw-num{font-size:130px}
/* section */
.dw-cl{fill:none;stroke:rgba(225,245,252,.18);stroke-width:2}
.dw-cedge{fill:none;stroke:#FFB062;stroke-width:5;stroke-dasharray:1;stroke-dashoffset:1;stroke-linejoin:round}
.dw-cedge-g{fill:none;stroke:rgba(255,150,60,.75);stroke-width:18;filter:blur(9px)}
.dw-cmeas{stroke:#EEF6F8;stroke-width:3;stroke-dasharray:10 9}
.dw-carrow{fill:none;stroke:#EEF6F8;stroke-width:3}
.dw-cdot{fill:__ORANGE__;filter:drop-shadow(0 0 10px rgba(255,150,70,.95))}
.dw-chand{width:auto;text-align:left;white-space:nowrap}
/* depth HUD */
.dw-hud{position:absolute;right:86px;top:70px;text-align:right}
.dw-hudl{font-family:'DWl';font-weight:600;font-size:20px;letter-spacing:.32em;color:#C9D8DE}
.dw-hudv{font-family:'DWl';font-weight:600;font-size:52px;color:#F4F8FA;margin-top:4px;text-shadow:0 2px 12px rgba(0,0,0,.5)}
.dw-hudv b{font-weight:600}
.dw-vf{position:absolute;transform-origin:50% 50%}
.dw-vf i{position:absolute;width:44px;height:44px;border-color:rgba(225,240,248,.85);border-style:solid;border-width:0}
.dw-vf .a{left:0;top:0;border-left-width:3px;border-top-width:3px}.dw-vf .b{right:0;top:0;border-right-width:3px;border-top-width:3px}
.dw-vf .c{left:0;bottom:0;border-left-width:3px;border-bottom-width:3px}.dw-vf .d{right:0;bottom:0;border-right-width:3px;border-bottom-width:3px}
/* inset */
.dw-inb{position:absolute;inset:0;overflow:hidden}
.dw-blur{filter:blur(30px) brightness(.42) saturate(.8)}
.dw-inc{position:absolute;overflow:hidden;box-shadow:0 34px 80px rgba(0,0,0,.75),0 0 0 1px rgba(255,255,255,.06);transform-origin:50% 50%}
.dw-loop polyline{fill:none;stroke:#E2392F;stroke-width:6;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;
  filter:drop-shadow(0 0 3px rgba(0,0,0,.45))}
.dw-credit{position:absolute;left:40px;bottom:30px;font-family:'DWl';font-weight:600;font-size:20px;color:rgba(236,242,245,.9);text-shadow:0 1px 6px rgba(0,0,0,.8);letter-spacing:.04em}
/* phrase */
.dw-ph{position:absolute;left:0;right:0;text-align:center;white-space:nowrap}
.dw-phs{display:inline-block;margin:0 .13em;font-family:'DWm';font-weight:500;font-size:52px;color:#E8EEF1;text-shadow:0 2px 14px rgba(0,0,0,.65)}
.dw-phb{display:inline-block;font-family:'DWh';font-size:80px;color:__MINT__;letter-spacing:.02em;margin:0 8px;
  text-shadow:0 0 18px rgba(160,225,210,.35),0 3px 16px rgba(0,0,0,.6)}
.dw-phh{position:absolute;left:0;right:0;text-align:center;font-family:'DWk';font-weight:700;font-size:92px;color:#F2F5F6;
  text-shadow:0 3px 18px rgba(0,0,0,.65)}
"""
for _k, _v in {"__NAVY_D__": NAVY_D, "__WHITE__": WHITE, "__CYAN__": CYAN, "__ORANGE__": ORANGE, "__MINT__": MINT}.items():
    CSS = CSS.replace(_k, _v)

THEME = {"accent": CYAN, "hl_h": "100%",
         "faces": [("DWh", "ArchivoBlack-Regular.ttf", "400"), ("DWl", "Montserrat-SemiBold.ttf", "600"),
                   ("DWm", "Montserrat-Medium.ttf", "500"), ("DWli", "Montserrat-Italic-VF.ttf", "100 900"),
                   ("DWk", "Kalam-700.ttf", "700"), ("UI", "Inter.ttf", "100 900")], "css": CSS}

STYLE = {
    "name": "Deep Wild",
    "niche": "nature / ocean / wilderness explainer documentaries",
    "tagline": "Why-does-nature-do-this explainers: dark cool footage and animated navy diagrams - glowing outlines, a flooding globe, cross-sections, cyan key words.",
    "description": "Cool, dark, heavily vignetted real footage of oceans, ice and wild places, cut every ~4 s, and for about half the runtime "
                   "animated diagrams on a deep-navy stage with soft light shafts and drifting specks: translucent specimen drawings with "
                   "a hand-written scale bar, country outlines glowing on a perspective grid, a stylised globe whose region floods red, "
                   "cross-sections with a glowing orange bedrock edge, thin timelines with orange pins and a cyan year. Heavy wide white "
                   "caps with one glowing cyan key word, small spaced labels, hand-written measures.",
    "templates": ["Turn statement", "Big stat", "Specimen + scale bar", "Versus (= then â‰ )", "Timeline", "Globe flood",
                  "Country outline", "Cross-section", "Depth HUD", "Framed photo + red loop", "Inline phrase / hand note", "Graded footage"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "3-5",
    "planner": """STYLE: DEEP WILD (nature / ocean / wilderness "why" explainers, ~170 wpm narration)
- Shots 3-5 s (the opening minute faster, ~3 s), hard cuts; real footage of EXACTLY the animal / place named (oceans, ice, deep-sea
  ROV footage, aerial wilderness), always cool and dark. About half the runtime is diagrams on the navy stage (templates below);
  graphics hold 4-6 s. No captions, icons, zoom punches, whips or flashes. Never a channel's logo, watermark, name, intro or music.
- Opening (first 60 s): a rule of nature -> the exception (the subject) -> "it should be X. ~but it ISN'T." -> the question as a
  statement with ONE cyan key word -> "before we answer that..." -> a versus / specimen that defines the subject.
- Templates (shot "template"; bg / src are the shot's own footage - never write a picture there, no file name, "<placeholder>"
  or description: leave them out, the renderer fills them; search the shot for the picture it needs):
  {{"type":"deep_wild_statement","text":"but it ISN'T."}} 2.5-4 s on every TURN line (2-7 words): lowercase words = small caps, UPPERCASE = big, *WORD* = glowing cyan key word, ~WORD~ = hollow, " | " = new line; "bg" = footage under it (else the navy stage)
  {{"type":"deep_wild_stat","value":"130","unit":"MILLION","sub":"M3 OF WATER EVERY SECOND"}} 3-4 s on a striking number over its footage; "unit_style":"sup" for Â°F / %; "lead":"over"
  {{"type":"deep_wild_specimen","label":"<SPECIES>","scale":"<5 m>"}} 3-5 s when the animal or its size is introduced (an image shot: its picture - a drawing on white, a cut-out or a photo of the animal - is the specimen)
  {{"type":"deep_wild_versus","left":"<NAME A>","right":"<NAME B>"}} 4-6 s when two things are confused / compared
  {{"type":"deep_wild_timeline","events":[[1903,"<label>","<photo>"],[2025,"<label>"]],"highlight":-1}} 5-7 s for dates / history / "how long ago"
  {{"type":"deep_wild_globe","lon":<lon>,"lat":<lat>,"highlight":["<country>"],"box":[lon0,lat0,lon1,lat1],"label":"<REGION>"}} 4-6 s to locate a region / ocean on Earth (box for seas)
  {{"type":"deep_wild_outline","country":"<country>","stat":"80%","stat_sub":"<WHAT>","dots":[[lon,lat],...],"ring":[lon,lat,km]}} 4-6 s for a country / island and its numbers
  {{"type":"deep_wild_section","kind":"ocean|ice","depth":"<2,200 m>"}} 4-6 s for depth / thickness / what lies beneath (an image shot of the animal: its small drawing at the marker)
  {{"type":"deep_wild_depth","depth_to":<metres>}} 3-5 s on descent / deep-sea footage (the shot's own)
  {{"type":"deep_wild_inset","circle":[x,y,r],"credit":"<source>"}} 3-5 s on evidence: the shot's real photo / clip with one detail circled
  {{"type":"deep_wild_phrase","text":"a hard WALL of physics."}} over footage or after a diagram (one UPPERCASE word); "hand":true for a short aside ("no clue.")
  {{"type":"deep_wild_footage","grade":"cool|deep","label":"<PLACE>"}} hero footage with the look (optional small label)
- Coordinates [lon, lat]; countries are Natural Earth names. Drawings / generated images are illustrations only; real animals and
  places use real footage / photos (Commons, NASA, NOAA, Openverse) with credits.
""",
}


# ============================================================ preview reel (our own images: NOAA / NASA / Commons, see demo_src/CREDITS.md)
def _credits_md():
    p = os.path.join(HERE, "demo_src", "credits.json")
    if not os.path.exists(p):
        return
    c = json.load(open(p, encoding="utf-8"))
    lines = ["# Preview reel credits (Deep Wild)", "", "Every picture / clip in the preview reel, its source and licence:", ""]
    for f, m in sorted(c.items()):
        lines.append(f"- `{f}` - {m.get('file')} - {m.get('author') or m.get('credit') or 'unknown author'} - {m.get('license')} - {m.get('page')}"
                     + (f" (cut {m['cut'][0]}-{m['cut'][0] + m['cut'][1]} s)" if m.get("cut") else ""))
    lines += ["", "Maps / globe: Natural Earth (public domain) + NASA Blue Marble (public domain), via library/maps.",
              "Diagrams (stage, outlines, cross-section, timeline) are drawn by the template code. No reference footage, text, music or logos."]
    open(os.path.join(HERE, "demo_src", "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def demo(hf):
    """python -m app.reaper preview deep_wild -> every template once (~56 s) on 'why the Greenland shark lives for centuries'."""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    D = lambda f: os.path.join(HERE, "demo_src", f)
    _credits_md()
    t = 0.0
    deep_wild_footage(ctx, t, 3.2, bg=D("icebergs.mp4"), grade="cool"); t += 3.2
    deep_wild_statement(ctx, t, 3.0, "it should NOT | *EXIST.*", bg=D("fjord.mp4")); t += 3.0
    deep_wild_globe(ctx, t, 5.0, lon=-28, lat=58, box=[-62, 56, 12, 80], label="North Atlantic"); t += 5.0
    deep_wild_depth(ctx, t, 4.0, bg=D("shark2.jpg"), depth_from=0, depth_to=2200, target=[0.06, 0.24, 0.86, 0.56]); t += 4.0
    deep_wild_specimen(ctx, t, 4.6, src=D("sleeper.jpg"), label="Sleeper shark", scale="up to 7 m", width=1200); t += 4.6
    deep_wild_versus(ctx, t, 5.0, "Greenland shark", "Great white", img_a=D("sleeper.jpg"), img_b=D("whiteshark.jpg")); t += 5.0
    deep_wild_stat(ctx, t, 3.6, value=400, unit="YEARS", sub="ESTIMATED LIFESPAN", bg=D("deep.mp4")); t += 3.6
    deep_wild_timeline(ctx, t, 6.0, events=[[1627, "born (estimate)"], [1820, "first drawing", D("scoresby.png")], [2016, "eye-lens dating", D("shark1.jpg")]], highlight=0, span=[1560, 2075]); t += 6.0
    deep_wild_outline(ctx, t, 5.0, country="Greenland", stat="80%", stat_sub="UNDER ICE", dots=[[-51.7, 64.2], [-52.1, 70.7], [-21.9, 70.5], [-38.0, 65.6], [-68.8, 76.5]],
                      ring=[-41, 74, 350]); t += 5.0
    deep_wild_section(ctx, t, 5.0, kind="ocean", depth="2,200 m", src=D("sleeper.jpg"), top_label="Arctic water column"); t += 5.0
    deep_wild_inset(ctx, t, 4.0, src=D("shark1.jpg"), circle=[0.64, 0.21, 0.045], credit="Photo: NOAA, public domain"); t += 4.0
    deep_wild_phrase(ctx, t, 3.4, "a body built for SLOWNESS.", bg=D("fish.mp4")); t += 3.4
    deep_wild_phrase(ctx, t, 2.6, "no rush.", hand=True, bg=D("deep.mp4"), pos="mid", dim=0.6); t += 2.6
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
