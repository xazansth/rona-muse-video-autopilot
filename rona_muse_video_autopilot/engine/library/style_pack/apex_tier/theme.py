"""Apex Tier - a Video Reaper style (built-in style pack; a member's own user_styles/apex_tier/ wins).
Rebuilt by Claude with the Video Reaper from prehistoric "could X beat every Y?" ranking documentaries (sibling style: deep_wild).
Every template: def apex_tier_<what>(ctx, t0, dur, **params) -> adds HTML to ctx (ctx.clip / ctx.bg / ctx.media) and GSAP lines to ctx.js.
Plans use it as shot["template"] = {"type": "apex_tier_<what>", ...}; params named bg / src default to the shot's own footage.

The look: a versus / ranking countdown. Mostly full-frame nature and paleo-documentary footage cut every ~3.7 s, each clip with a
tiny serif source line bottom-left; every contender opens with its NAME in tall condensed white letters with a hard black shadow
over a blurred, darkened shot (from black, back to black); evidence as framed pictures over a blurred copy of themselves (skulls,
paleo-art, fossils), a paper excerpt with a yellow highlighter, a scale chart (the champion in RED, a person and the rival in black
on a lavender-to-mint grid) and the running TIER BOARD where each rival drops into its row.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, random

ID = "apex_tier"
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = next((p for p in (os.path.join(HERE, "..", "..", "library", "fonts"), os.path.join(HERE, "..", "..", "..", "library", "fonts"))
              if os.path.isdir(p)), "")      # user_styles/<id>/ or library/style_pack/<id>/
RED, INK, BOARD, PAPER, HL = "#E10600", "#0E0E0E", "#1B1B19", "#FFFFFF", "#FFF200"
TIER_COLS = ["#FF7F7F", "#FFBF7F", "#FFDF7F", "#BFFF7F", "#7FFF7F"]
TIER_LABS = ["Destroys it", "Wins (close)", "50 / 50", "Loses (close)", "No chance"]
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
    rel = ctx.media(src)
    st = f"position:absolute;{style};object-fit:{fit}"
    if _is_video(src):
        return (f'<video id="{ctx.uid("pv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}" style="{st}"></video>')
    return f'<img class="{cls}" src="{rel}" style="{st}"/>'


def _bg(ctx, src, t0, dur, flt="", push=1.06, track=4):
    b = ctx.bg(src, t0, dur, move="none", track=track)
    if flt:
        ctx.js.append(f'tl.set("#{b}",{{filter:"{flt}"}},{t0:.3f});')
    if push and push != 1:
        ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return b


def _blurred(ctx, src, t0, dur, dark=0.45, blur=26, track=10):
    """a blurred, darkened copy of the picture filling the frame (the reference's backdrop for cards and names)"""
    eid = ctx.clip(f'<div class="at-bb">{_pic(ctx, src, t0, dur, "inset:-60px;width:2040px;height:1200px", track=track + 1, cls="at-bbi")}</div>',
                   t0, dur, track, style=f"--dk:{dark};--bl:{blur}px")
    ctx.js.append(f'tl.fromTo("#{eid} .at-bb",{{scale:1}},{{scale:1.08,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return eid


def _credit(ctx, t0, dur, text):
    M = _m()
    eid = ctx.clip(f'<div class="at-cred">{M.esc(text)}</div>', t0, dur, 26)
    return eid


# ============================================================ D1 footage + source line
def apex_tier_clip(ctx, t0, dur, bg=None, credit="", push=1.05):
    """a full-frame clip (or a still with a slow push) with the reference's tiny serif source line bottom-left (credit =
    where the footage / picture comes from: the film, the photographer, 'Wikimedia Commons, CC BY-SA')."""
    if _ok(bg):
        _bg(ctx, bg, t0, dur, "saturate(1.05) contrast(1.04)", push)
    else:
        ctx.clip('<div class="at-black"></div>', t0, dur, 4)
    if credit:
        _credit(ctx, t0, dur, credit)


# ============================================================ D2 contender name
def apex_tier_name(ctx, t0, dur, text="Smilodon", bg=None, credit=""):
    """each contender's chapter: from black, the next shot blurred and dark, its NAME in tall condensed white letters with a
    hard black shadow, then back to black. text = the animal's name as said (1-3 words). 2-3.5 s."""
    M = _m()
    if _ok(bg):
        _blurred(ctx, bg, t0, dur, dark=0.42, blur=12)
    else:
        ctx.clip('<div class="at-black"></div>', t0, dur, 10)
    size = 190 if len(str(text)) <= 12 else max(110, int(190 * 12 / len(str(text))))
    eid = ctx.clip(f'<div class="at-name" style="font-size:{size}px">{M.esc(text)}</div>', t0, dur, 25)
    blk = ctx.clip('<div class="at-black"></div>', t0, dur, 27)
    ctx.js += [f'tl.fromTo("#{blk}",{{opacity:1}},{{opacity:0,duration:0.7,ease:"sine.out"}},{t0:.3f});',
               f'tl.to("#{blk}",{{opacity:1,duration:0.5,ease:"sine.in"}},{t0 + dur - 0.5:.3f});',
               f'tl.fromTo("#{eid} .at-name",{{scale:.96}},{{scale:1.03,duration:{dur:.2f},ease:"none"}},{t0:.3f});']
    if credit:
        _credit(ctx, t0, dur, credit)


# ============================================================ D3 framed picture
def apex_tier_framed(ctx, t0, dur, src=None, credit="", box=None):
    """evidence as a framed picture (a skull, a fossil, a museum mount, paleo-art) over a blurred dark copy of itself: it fades
    in and slowly grows. Tall pictures stay tall. credit = the tiny source line. box = [w, h] max size in px. 3-5 s."""
    M = _m()
    if not _ok(src):
        ctx.clip('<div class="at-black"></div>', t0, dur, 10)
        return
    _blurred(ctx, src, t0, dur, dark=0.30, blur=30)
    bw, bh = (box or [1180, 780])
    ar = 16 / 9
    if not _is_video(src):
        from PIL import Image
        iw, ih = Image.open(src).size
        ar = iw / max(1, ih)
    w_ = min(bw, bh * ar); h_ = w_ / ar
    uid = ctx.uid("fr")
    eid = ctx.clip(f'<div class="at-card {uid}c" style="left:{960 - w_ / 2:.0f}px;top:{540 - h_ / 2:.0f}px;width:{w_:.0f}px;height:{h_:.0f}px">'
                   f'{_pic(ctx, src, t0, dur, "inset:0;width:100%;height:100%", track=14)}</div>', t0, dur, 13)
    ctx.js += [f'tl.fromTo("#{eid} .{uid}c",{{opacity:0,scale:.97}},{{opacity:1,scale:1,duration:0.45,ease:"power2.out"}},{t0:.3f});',
               f'tl.to("#{eid} .{uid}c",{{scale:1.05,duration:{max(0.4, dur - 0.45):.2f},ease:"none"}},{t0 + 0.45:.3f});']
    if credit:
        _credit(ctx, t0, dur, credit)


# ============================================================ silhouettes (cached)
def _silhouette(src, rgb=(14, 14, 14)):
    """an animal as a flat silhouette PNG: alpha of a cut-out, or the shape of a drawing on white (outside flood-filled),
    or a rembg cut-out of a photo. Returns (path, aspect w/h) or (None, 1)."""
    from PIL import Image, ImageDraw, ImageFilter
    sig = hashlib.md5(json.dumps(["sil2", os.path.abspath(src), rgb]).encode()).hexdigest()[:12]
    out = _cache(f"sil_{sig}.png")
    if os.path.exists(out):
        im = Image.open(out); return out, im.size[0] / im.size[1]
    im = Image.open(src); im.load()
    a = None
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        al = im.getchannel("A")
        if al.getextrema()[0] < 200:
            a = al.point(lambda v: 255 if v > 90 else 0)
    if a is None:
        import numpy as np
        g = np.asarray(im.convert("L")).astype(np.float32) / 255
        border = np.concatenate([g[:5].ravel(), g[-5:].ravel(), g[:, :5].ravel(), g[:, -5:].ravel()])
        if border.mean() > 0.85:
            m = Image.fromarray(((g > 0.86) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
            w_, h_ = m.size
            for c in ((0, 0), (w_ - 1, 0), (0, h_ - 1), (w_ - 1, h_ - 1)):
                if m.getpixel(c) == 255:
                    ImageDraw.floodfill(m, c, 128)
            a = Image.fromarray(((np.asarray(m) != 128) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
        else:
            try:
                from rembg import remove, new_session
                try:
                    sess = new_session("isnet-general-use")
                except Exception:
                    sess = new_session()
                a = remove(im.convert("RGB"), session=sess).getchannel("A").point(lambda v: 255 if v > 90 else 0)
            except Exception:
                return None, 1.0
    bb = a.getbbox()
    if not bb:
        return None, 1.0
    a = a.crop(bb)
    s = Image.new("RGBA", a.size, rgb + (0,)); s.putalpha(a)
    s.save(out)
    return out, a.size[0] / a.size[1]


_HUMAN = ("M50,4 a18,18 0 1,1 -0.1,0 Z M38,44 L62,44 Q74,46 76,60 L84,140 Q85,148 79,149 L74,150 L68,92 L66,92 L66,170 L64,290 "
          "Q64,298 56,298 L54,298 L52,180 L48,180 L46,298 L44,298 Q36,298 36,290 L34,170 L34,92 L32,92 L26,150 L21,149 Q15,148 16,140 "
          "L24,60 Q26,46 38,44 Z")


# ============================================================ D4 scale chart
def apex_tier_size_chart(ctx, t0, dur, subject=None, reference=None, subject_h=4.0, reference_h=5.3, person_h=5.92,
                         subject_name="Smilodon", caption="", unit="ft", bg=None):
    """the size comparison: a card with a lavender-to-mint grid, the CHAMPION (reference, the animal every rival is measured
    against) as a RED silhouette on the left, a person in black, the rival (subject) in black on the right, all to scale,
    feet along both axes, an italic line on top ('<Rival> compared with a 1,100 lb polar bear and a 5 ft 11 in person.').
    subject / reference = cut-outs, drawings on white or photos (made into silhouettes); *_h = standing heights in `unit`."""
    M = _m()
    if _ok(bg):
        _blurred(ctx, bg, t0, dur, dark=0.35, blur=30)
    else:
        ctx.clip('<div class="at-dark"></div>', t0, dur, 10)
    uid = ctx.uid("sc")
    CW, CH = 1240, 760
    PX0, PY0, PW, PH = 70, 70, CW - 110, CH - 130          # plot area inside the card
    sil = []
    for src, h_, col in ((reference, reference_h, (225, 6, 0)), (None, person_h, None), (subject, subject_h, (14, 14, 14))):
        if col is None:
            sil.append(("human", 100 / 300.0, float(person_h)))
        elif _ok(src):
            p, ar = _silhouette(src, col)
            sil.append((p, ar, float(h_)) if p else (None, 1.0, float(h_)))
        else:
            sil.append((None, 1.0, float(h_)))
    tallest = max(s[2] for s in sil)
    ymax = max(6, math.ceil(tallest * 1.35))
    k = PH / ymax                                           # px per unit
    total_w = sum(s[2] * s[1] * k for s in sil if s[0]) + 80
    xmax = max(10, math.ceil(total_w / k * 1.08))
    k = min(k, PW / xmax)
    grid = []
    for i in range(int(xmax) + 1):
        x = PX0 + i * k
        if x <= PX0 + PW + 1:
            grid.append(f'<line x1="{x:.1f}" y1="{PY0}" x2="{x:.1f}" y2="{PY0 + PH}"/>')
            grid.append(f'<text x="{x:.1f}" y="{PY0 + PH + 26}" class="at-ax">{i}</text>')
    for j in range(int(ymax) + 1):
        y = PY0 + PH - j * k
        if y >= PY0 - 1:
            grid.append(f'<line x1="{PX0}" y1="{y:.1f}" x2="{PX0 + PW}" y2="{y:.1f}"/>')
            grid.append(f'<text x="{PX0 - 14}" y="{y + 6:.1f}" class="at-ax" text-anchor="end">{j}</text>')
    figs = []
    x = PX0 + 0.6 * k
    for i, (p, ar, h_) in enumerate(sil):
        hh = h_ * k; ww = hh * ar
        if p == "human":
            figs.append(f'<svg class="at-fig {uid}f{i}" viewBox="0 0 100 300" preserveAspectRatio="none" style="left:{x:.0f}px;top:{PY0 + PH - hh:.0f}px;width:{ww:.0f}px;height:{hh:.0f}px">'
                        f'<path d="{_HUMAN}" fill="#0E0E0E"/></svg>')
        elif p:
            figs.append(f'<img class="at-fig {uid}f{i}" src="{ctx.media(p)}" style="left:{x:.0f}px;top:{PY0 + PH - hh:.0f}px;width:{ww:.0f}px;height:{hh:.0f}px"/>')
        x += ww + 0.5 * k
    cap = caption or f"{subject_name} compared with the champion and a 5 ft 11 in person."
    html = (f'<div class="at-chart {uid}c" style="left:{960 - CW / 2}px;top:{540 - CH / 2}px;width:{CW}px;height:{CH}px">'
            f'<div class="at-plot" style="left:{PX0}px;top:{PY0}px;width:{PW}px;height:{PH}px"></div>'
            f'<svg class="at-grid" viewBox="0 0 {CW} {CH}">{"".join(grid)}<line class="at-axis" x1="{PX0}" y1="{PY0}" x2="{PX0}" y2="{PY0 + PH}"/>'
            f'<line class="at-axis" x1="{PX0}" y1="{PY0 + PH}" x2="{PX0 + PW}" y2="{PY0 + PH}"/></svg>'
            f'{"".join(figs)}<div class="at-ccap">{_italic_first(M, cap, subject_name)}</div></div>')
    eid = ctx.clip(html, t0, dur, 13)
    js = [f'tl.fromTo("#{eid} .{uid}c",{{opacity:0,scale:.95}},{{opacity:1,scale:1,duration:0.45,ease:"power2.out"}},{t0:.3f});',
          f'tl.to("#{eid} .{uid}c",{{scale:1.04,duration:{max(0.4, dur - 0.45):.2f},ease:"none"}},{t0 + 0.45:.3f});']
    for i in range(3):
        js.append(f'tl.fromTo("#{eid} .{uid}f{i}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{t0 + 0.35 + 0.3 * i:.3f});')
    ctx.js.extend(js)


def _italic_first(M, cap, name):
    s = M.esc(cap)
    n = M.esc(name or "")
    if n and s.startswith(n):
        return f"<i>{n}</i>{s[len(n):]}"
    return s


# ============================================================ D5 tier board
def apex_tier_tiers(ctx, t0, dur, items=None, rows=None, drop=-1, mystery=True):
    """the running tier board (dark, five coloured rows: 'Destroys it' ... 'No chance' by default): the rivals already ranked sit
    in their rows, the tray below holds the ones still to come (+ a '?' tile); the DROP item (default the last) lifts out of the
    tray and lands in its row with a bounce. items = [[picture, row 0-4], ...] in the video's order; rows = 5 labels. 3-5 s."""
    M = _m()
    labs = list(rows or TIER_LABS)[:5]
    while len(labs) < 5:
        labs.append("")
    items = [it for it in (items or []) if isinstance(it, (list, tuple)) and it and _ok(it[0])]
    d_i = (drop % len(items)) if items else -1
    ctx.clip('<div class="at-board"></div>', t0, dur, 10)
    uid = ctx.uid("tb")
    BX, BY, RW, RH, LW, TS = 110, 58, 1700, 146, 220, 132
    html = []
    for r, lab in enumerate(labs):
        y = BY + r * (RH + 6)
        html.append(f'<div class="at-row" style="left:{BX}px;top:{y}px;width:{RW}px;height:{RH}px">'
                    f'<div class="at-rlab" style="width:{LW}px;background:{TIER_COLS[r]}">{M.esc(lab)}</div></div>')
    counts = [0] * 5
    tray_x = BX
    TY = BY + 5 * (RH + 6) + 30
    js = []
    for i, (src, *rest) in enumerate(items):
        row = int(rest[0]) % 5 if rest else 2
        tx = BX + LW + 10 + counts[row] * (TS + 8); ty = BY + row * (RH + 6) + (RH - TS) / 2
        counts[row] += 1
        cls = f"{uid}i{i}"
        if i < d_i:
            html.append(f'<div class="at-tile {cls}" style="left:{tx:.0f}px;top:{ty:.0f}px">{_pic(ctx, src, t0, dur, "inset:0;width:100%;height:100%")}</div>')
        elif i == d_i:
            sx, sy = tray_x, TY
            html.append(f'<div class="at-tile at-drop {cls}" style="left:{tx:.0f}px;top:{ty:.0f}px">{_pic(ctx, src, t0, dur, "inset:0;width:100%;height:100%")}</div>')
            ta = t0 + min(1.0, dur * 0.3)
            js.append(f'tl.fromTo("#__E__ .{cls}",{{x:{sx - tx:.0f},y:{sy - ty:.0f},scale:1}},{{x:{sx - tx:.0f},y:{sy - ty - 40:.0f},scale:1.25,duration:0.35,ease:"power2.out"}},{ta:.3f});')
            js.append(f'tl.to("#__E__ .{cls}",{{x:0,y:0,scale:1,duration:0.6,ease:"back.out(1.6)"}},{ta + 0.4:.3f});')
            tray_x += TS + 8
        else:
            html.append(f'<div class="at-tile at-tray {cls}" style="left:{tray_x:.0f}px;top:{TY}px">{_pic(ctx, src, t0, dur, "inset:0;width:100%;height:100%")}</div>')
            tray_x += TS + 8
    if mystery:
        html.append(f'<div class="at-tile at-q" style="left:{tray_x:.0f}px;top:{TY}px">?</div>')
    eid = ctx.clip("".join(html), t0, dur, 13)
    ctx.js += [j.replace("__E__", eid) for j in js]
    ctx.js.append(f'tl.fromTo("#{eid}",{{scale:1}},{{scale:1.03,duration:{dur:.2f},ease:"none"}},{t0:.3f});')


# ============================================================ D6 paper excerpt + highlighter
def apex_tier_source(ctx, t0, dur, text="", highlight="", title="Abstract", credit="", bg=None):
    """the evidence: a white page (a study's abstract / an encyclopedia line) over a blurred dark backdrop; the camera pushes in
    slowly while a yellow highlighter wipes over the key phrase (highlight = the exact words inside text). Keep the excerpt REAL
    and credited (credit = the journal / site + licence). 4-6 s."""
    M = _m()
    if _ok(bg):
        _blurred(ctx, bg, t0, dur, dark=0.3, blur=30)
    else:
        ctx.clip('<div class="at-dark"></div>', t0, dur, 10)
    text = str(text or "Text of the source goes here.")
    body = M.esc(text)
    hl = M.esc(highlight) if highlight and highlight in text else ""
    uid = ctx.uid("so")
    if hl:
        body = body.replace(hl, f'<span class="at-hl {uid}h">{hl}</span>', 1)
    html = (f'<div class="at-page {uid}p"><div class="at-ptabs"><b>{M.esc(title)}</b><span>Figures</span><span>References</span>'
            f'<span>Cite</span></div><div class="at-ptitle">{M.esc(title)}</div><div class="at-pbody">{body}</div>'
            + (f'<div class="at-psrc">{M.esc(credit)}</div>' if credit else "") + '</div>')
    eid = ctx.clip(html, t0, dur, 13)
    js = [f'tl.fromTo("#{eid} .{uid}p",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.5,ease:"power2.out"}},{t0:.3f});',
          f'tl.to("#{eid} .{uid}p",{{scale:1.16,y:-30,duration:{max(0.4, dur - 0.5):.2f},ease:"sine.inOut"}},{t0 + 0.5:.3f});']
    if hl:
        js.append(f'tl.fromTo("#{eid} .{uid}h",{{backgroundSize:"0% 100%"}},{{backgroundSize:"100% 100%",duration:0.7,ease:"power1.inOut"}},{t0 + min(1.4, dur * 0.35):.3f});')
    ctx.js.extend(js)


TEMPLATES = [apex_tier_clip, apex_tier_name, apex_tier_framed, apex_tier_size_chart, apex_tier_tiers, apex_tier_source]

CSS = """
.at-black{position:absolute;inset:0;background:#000}
.at-dark{position:absolute;inset:0;background:radial-gradient(ellipse 80% 75% at 50% 50%,#2a2a2a 0%,#111 60%,#050505 100%)}
.at-bb{position:absolute;inset:0;overflow:hidden;background:#000}
.at-bbi{filter:blur(var(--bl)) brightness(var(--dk)) saturate(.9)}
.at-cred{position:absolute;left:22px;bottom:16px;font-family:'ATs';font-size:22px;color:#F4F4F4;text-shadow:0 1px 3px rgba(0,0,0,.9),0 0 8px rgba(0,0,0,.6)}
.at-name{position:absolute;left:0;right:0;top:50%;transform:translateY(-54%);text-align:center;font-family:'ATc';line-height:1;color:#FFFFFF;
  letter-spacing:.005em;text-shadow:6px 6px 0 #000,0 0 18px rgba(0,0,0,.85),0 0 4px #000}
.at-card{position:absolute;overflow:hidden;background:#111;box-shadow:0 22px 60px rgba(0,0,0,.75),0 0 0 2px rgba(255,255,255,.05);transform-origin:50% 50%}
/* scale chart */
.at-chart{position:absolute;background:#FFFFFF;box-shadow:0 24px 70px rgba(0,0,0,.6);transform-origin:50% 50%;overflow:hidden}
.at-plot{position:absolute;background:linear-gradient(180deg,#9FB0F2 0%,#C9D6F4 35%,#E6F6EA 75%,#EAFBE1 100%)}
.at-grid{position:absolute;inset:0;width:100%;height:100%}
.at-grid line{stroke:rgba(70,80,120,.32);stroke-width:1.2}
.at-grid .at-axis{stroke:#222;stroke-width:2.5}
.at-ax{font-family:'UI';font-size:17px;fill:#222;text-anchor:middle}
.at-fig{position:absolute}
.at-ccap{position:absolute;left:84px;top:22px;font-family:'ATs';font-size:24px;color:#111;white-space:nowrap}
.at-ccap i{font-family:'ATsi';font-style:italic}
/* tier board */
.at-board{position:absolute;inset:0;background:#141413}
.at-row{position:absolute;background:#1F1F1D;border:1px solid #2B2B28}
.at-rlab{position:absolute;left:0;top:0;bottom:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:0 10px;
  font-family:'UI';font-weight:700;font-size:28px;line-height:1.15;color:#1a1a1a}
.at-tile{position:absolute;width:132px;height:132px;overflow:hidden;background:#2b2b2b;box-shadow:0 4px 12px rgba(0,0,0,.5)}
.at-drop{z-index:5;box-shadow:0 14px 34px rgba(0,0,0,.8),0 0 0 3px #fff}
.at-q{display:flex;align-items:center;justify-content:center;font-family:'UI';font-weight:800;font-size:96px;color:#fff;background:#000}
/* source page */
.at-page{position:absolute;left:330px;top:120px;width:1260px;min-height:900px;background:#fff;box-shadow:0 30px 80px rgba(0,0,0,.7);
  padding:30px 60px 40px;transform-origin:45% 40%}
.at-ptabs{display:flex;gap:44px;font-family:'UI';font-size:24px;color:#2f5f9e;border-bottom:2px solid #c8ced6;padding-bottom:14px}
.at-ptabs b{color:#173a6a}
.at-ptitle{font-family:'UI';font-weight:700;font-size:34px;color:#111;margin:34px 0 24px}
.at-pbody{font-family:'UI';font-weight:400;font-size:40px;line-height:1.6;color:#222}
.at-hl{background-image:linear-gradient(__HL__,__HL__);background-repeat:no-repeat;background-position:0 50%;background-size:0% 100%;padding:0 2px}
.at-psrc{font-family:'ATsi';font-style:italic;font-size:26px;color:#666;margin-top:26px}
""".replace("__HL__", HL)

THEME = {"accent": RED, "hl_h": "100%",
         "faces": [("ATc", "Anton-Regular.ttf", "400"), ("ATs", "SourceSerif4-400.ttf", "400"), ("ATsi", "SourceSerif4-400i.ttf", "400"),
                   ("UI", "Inter.ttf", "100 900")], "css": CSS}

STYLE = {
    "name": "Apex Tier",
    "niche": "prehistoric animal versus / ranking documentaries",
    "tagline": "Could X beat every Y? Nature footage, a tall white name card per rival, scale charts with the champion in red and a live tier board.",
    "description": "A countdown of match-ups: full-frame wildlife and paleo footage cut every ~3.7 s, each with a tiny serif source line; every "
                   "rival opens with its name in tall condensed white letters on a blurred dark shot; evidence as framed pictures over a "
                   "blurred copy of themselves, a highlighted paper excerpt, a size chart (champion in red, a person and the rival in black) "
                   "and a running tier board where each rival drops into its row.",
    "templates": ["Clip + source line", "Rival name card", "Framed picture", "Size chart", "Tier board", "Highlighted source"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "3-4.5",
    "planner": """STYLE: APEX TIER (prehistoric / animal "could X beat every Y?" rankings, ~185 wpm narration)
- Shots 3-4.5 s, hard cuts and short fades to black only around the name cards. ~85 % of the runtime is footage of EXACTLY the animal named
  (real wildlife clips; paleo-art / museum photos / CC 3D models for extinct animals, always credited). No captions, icons, zooms, whips.
- Structure: a 30 s hook (the champion's feats in 3 numbers -> "but what about back when..." -> 3 rivals with sizes -> "let's find out")
  then one chapter per rival (~1-1.5 min): name card -> what / where / when -> weight + weapons -> size chart -> the fight reasoning ->
  verdict -> tier board drop. A "mystery round" before the last rival. End on the full board.
- Templates (shot "template"; bg / src are the shot's own footage - never write a picture there, no file name, "<placeholder>"
  or description: leave them out, the renderer fills them; search the shot for the picture it needs):
  {{"type":"apex_tier_clip","credit":"<source of the clip / picture>"}} any plain shot that needs its source line
  {{"type":"apex_tier_name","text":"<Rival name>"}} 2-3.5 s, the first shot of every rival's chapter (bg = that rival's best shot)
  {{"type":"apex_tier_framed","credit":"<source>"}} 3-5 s on evidence: the shot's own skull / fossil / paleo-art / museum photo, framed
  {{"type":"apex_tier_size_chart","reference":"<champion picture>","reference_h":<ft>,"subject":"<rival picture>","subject_h":<ft>,"subject_name":"<Rival>","caption":"<Rival> compared with a 1,100 lb polar bear and a 5 ft 11 in person."}} 4-5 s when the rival's size is given
  {{"type":"apex_tier_tiers","items":[["<picture>",<row 0-4>],...],"drop":-1}} 3-5 s at every verdict (all rivals so far, in order; the last one drops in)
  {{"type":"apex_tier_source","text":"<a REAL excerpt>","highlight":"<its key words>","title":"Abstract","credit":"<journal / site, licence>"}} 4-6 s when a study / measurement is quoted
- Never a channel's logo, watermark, name, intro or music; never footage, tier pictures or chart drawings copied from a reference.
""",
}


# ============================================================ preview reel (our own images: Commons / NPS / USFWS, see demo_src/CREDITS.md)
def _credits_md():
    p = os.path.join(HERE, "demo_src", "credits.json")
    if not os.path.exists(p):
        return
    c = json.load(open(p, encoding="utf-8"))
    lines = ["# Preview reel credits (Apex Tier)", "", "Every picture / clip in the preview reel, its source and licence:", ""]
    for f, m in sorted(c.items()):
        lines.append(f"- `{f}` - {m.get('file')} - {m.get('author') or m.get('credit') or 'unknown author'} - {m.get('license')} - {m.get('page')}"
                     + (f" (cut {m['cut'][0]}-{m['cut'][0] + m['cut'][1]} s)" if m.get("cut") else ""))
    lines += ["", "The source-page excerpt is a paraphrase written for the preview (no real study's text). Chart, board and name cards are drawn by the template code.",
              "No reference footage, text, music or logos."]
    open(os.path.join(HERE, "demo_src", "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def _cr(f):
    """the source line for a demo file, from credits.json"""
    p = os.path.join(HERE, "demo_src", "credits.json")
    try:
        m = json.load(open(p, encoding="utf-8"))[f]
    except Exception:
        return ""
    a = (m.get("author") or "").split(",")[0].strip()[:40]
    return f"{a + ' / ' if a else ''}Wikimedia Commons, {m.get('license')}"


def demo(hf):
    """python -m app.reaper preview apex_tier -> every template once (~46 s): 'could a Smilodon beat the Ice Age giants?'"""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    D = lambda f: os.path.join(HERE, "demo_src", f)
    _credits_md()
    t = 0.0
    apex_tier_clip(ctx, t, 3.0, bg=D("bear_walk.mp4"), credit=_cr("bear_walk.mp4")); t += 3.0
    apex_tier_clip(ctx, t, 3.0, bg=D("smilo_knight.jpg"), credit=_cr("smilo_knight.jpg"), push=1.08); t += 3.0
    apex_tier_clip(ctx, t, 3.0, bg=D("bear_play.mp4"), credit=_cr("bear_play.mp4")); t += 3.0
    apex_tier_clip(ctx, t, 3.0, bg=D("riou.jpg"), credit=_cr("riou.jpg"), push=1.10); t += 3.0
    apex_tier_name(ctx, t, 3.0, "Cave Bear", bg=D("riou.jpg")); t += 3.0
    apex_tier_clip(ctx, t, 3.4, bg=D("bear_fish.mp4"), credit=_cr("bear_fish.mp4")); t += 3.4
    apex_tier_framed(ctx, t, 4.0, src=D("cavebear_skel.jpg"), credit=_cr("cavebear_skel.jpg")); t += 4.0
    apex_tier_size_chart(ctx, t, 5.0, subject=D("cavebear_cut.png"), subject_h=5.6, reference=D("smilo_art.jpg"), reference_h=4.0,
                         subject_name="Cave bear", caption="Cave bear compared with a 900 lb Smilodon and a 5 ft 11 in person.",
                         bg=D("bear_walk.mp4")); t += 5.0
    apex_tier_source(ctx, t, 5.2, title="Abstract",
                     text="Bite-force estimates from skull models suggest the saber-toothed cat relied on a powerful neck and forelimbs "
                          "rather than jaw muscles, pinning large prey before a precise, shearing bite to the throat.",
                     highlight="pinning large prey before a precise, shearing bite", credit="Paraphrased summary written for this preview",
                     bg=D("smilo_skull.jpg")); t += 5.2
    apex_tier_framed(ctx, t, 3.6, src=D("smilo_skull.jpg"), credit=_cr("smilo_skull.jpg")); t += 3.6
    apex_tier_name(ctx, t, 2.8, "Megatherium", bg=D("mega_art.jpg")); t += 2.8
    apex_tier_framed(ctx, t, 3.5, src=D("mega_art.jpg"), credit=_cr("mega_art.jpg")); t += 3.5
    apex_tier_tiers(ctx, t, 5.0, items=[[D("cavebear_skel.jpg"), 3], [D("mega_art.jpg"), 4], [D("riou.jpg"), 1]], drop=1); t += 5.0
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
