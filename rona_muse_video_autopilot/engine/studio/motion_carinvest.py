# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CAR INVESTIGATION theme ("carinvest"): car-industry investigations (Chinese EVs vs Western makers, prices, teardowns, tariffs).
Breakdown: research/chinacars/BREAKDOWN.md. Real footage (reviews, factories, teardowns, showrooms, news pages) with a typewriter +
red editorial layer on black / dark-red stages with a lens-warped grid.
Courier Prime (bold / bold italic) + Oswald + Inter, red #D7263D, dark red #5A0F14.

Templates  T(ctx, t0, dur, **params):
  price_type     big white price types in digit by digit on the footage ("£7,500")
  type_title     typewriter title types in on the footage, chosen words in red italic ("Landscape to Portrait")
  red_label      white typewriter caps on red strips, typed line by line ("POLITICIANS CALL THEM / SURVEILLANCE PACKAGES")
  question_pill  small red box with a white question, centre of the frame
  spec_tag       top-left dark tag: optional number, red dot, typewriter caps ("218 • CLTC MILES", "DOLPHIN SURF")
  split_compare  black left / dark-red right halves, a rounded card on each with a caps label
  grid_board     warped black-red grid stage, framed photos with red typewriter labels
  cutout_title   dark stage, the car photo centred, red typewriter title + small white subtitle box
  gauge_share    dark grid, title, a battery gauge fills red while the % counts
  compare_bars   two labelled horizontal bars fill on the footage, a bracket note under them ("about 900 lb heavier")
  part_callouts  dark-red radial stage, the part centred, red-bordered labels with elbow leader lines
  arc_map        near-black world map, a red arc draws from one place to another, pills name both ends
  type_statement warped black grid, a sentence types in typewriter letters
python -m studio.motion_carinvest -> projects/_motion_demo/carinvest/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os

W, H = 1920, 1080
RED, DRED, LIME, BLUE = "#D7263D", "#5A0F14", "#B5E61D", "#3D8BEB"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm"))


def _bg(ctx, src, t0, dur, flt="", push=1.05):
    b = ctx.bg(src, t0, dur, move="none")
    if flt:
        ctx.js.append(f'tl.set("#{b}",{{filter:"{flt}"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return b


def _medel(ctx, src, t0, dur, track=12):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("civ")}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" data-media-start="0.3" '
                f'data-volume="0" muted playsinline src="{rel}"></video>')
    return f'<img src="{rel}"/>'


def _type(M, s, cls="cil"):
    return " ".join('<span class="ciwd">' + "".join(f'<span class="{cls}">{M.esc(c)}</span>' for c in w) + "</span>" for w in s.split(" "))


def _typejs(sel, t, per=0.045):
    return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:0.01,stagger:{per}}},{t:.3f});'


def _grid_svg(step=120, k=0.22, col="rgba(255,255,255,.16)"):
    """barrel-distorted grid (the reference's lens-warped grid)"""
    def warp(x, y):
        nx, ny = (x - W / 2) / (W / 2), (y - H / 2) / (W / 2)
        r2 = nx * nx + ny * ny; f = 1 + k * r2
        return W / 2 + nx * f * W / 2, H / 2 + ny * f * W / 2
    paths = []
    for gx in range(-step * 2, W + step * 3, step):
        pts = [warp(gx, y) for y in range(-200, H + 220, 40)]
        paths.append("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts))
    for gy in range(-step * 2, H + step * 3, step):
        pts = [warp(x, gy) for x in range(-200, W + 220, 40)]
        paths.append("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts))
    return (f'<svg class="cigrid" viewBox="0 0 {W} {H}" preserveAspectRatio="none"><path d="{" ".join(paths)}" '
            f'fill="none" stroke="{col}" stroke-width="2"/></svg>')


def _stage(ctx, t0, dur, kind="black"):
    """black | red (warm red glow) | split (black left, dark red right) - with the warped grid on black/red"""
    grid = _grid_svg() if kind in ("black", "red") else ""
    return ctx.clip(f'<div class="cist {kind}">{grid}</div>', t0, dur, 10)


# ================================================================================================ ON FOOTAGE
def price_type(ctx, t0, dur, text, y=520):
    """big white price that types in character by character on the footage"""
    M = _m()
    eid = ctx.clip(f'<div class="ciprice" style="top:{y - 90}px">{"".join(f"<span class=cil>{M.esc(c)}</span>" for c in text)}</div>', t0, dur, 14)
    ctx.js.append(_typejs(f"#{eid} .cil", t0 + 0.2, 0.12)
                  + f'tl.to("#{eid} .ciprice",{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def type_title(ctx, t0, dur, text, red=None, bg=None, size=96, y=None):
    """typewriter title types in; words listed in `red` are red bold italic. On the shot's footage, dimmed."""
    M = _m()
    if bg:
        _bg(ctx, bg, t0, dur, "brightness(.5) saturate(.7)", push=1.05)
    reds = {w.lower().strip(".,") for w in (red or [])}
    words = []
    for w in text.split(" "):
        cls = " r" if w.lower().strip(".,") in reds else ""
        words.append(f'<span class="ciwd{cls}">' + "".join(f'<span class="cil">{M.esc(c)}</span>' for c in w) + "</span>")
    top = y if y is not None else 540 - size // 2 - 10
    eid = ctx.clip(f'<div class="cititle" style="top:{top}px;font-size:{size}px">{" ".join(words)}</div>', t0, dur, 14)
    n = len(text.replace(" ", ""))
    ctx.js.append(_typejs(f"#{eid} .cil", t0 + 0.2, min(0.07, (dur * 0.45) / max(n, 1))))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def red_label(ctx, t0, dur, lines, x=None, y=None, times=None):
    """white typewriter caps on red strips, typed line by line; centred unless x/y given. times = one start per line, each on its
    spoken word - set by the renderer (hf_build, 2026-11-15), never by a plan; without it they type one after another"""
    M = _m()
    lines = lines if isinstance(lines, list) else [lines]
    pos = f"left:{x}px;top:{y}px;text-align:left" if x is not None else f"left:0;width:{W}px;top:{(y or 500)}px;text-align:center"
    html = "".join(f'<div><span class="cired k{k}">{_type(M, ln.upper())}</span></div>' for k, ln in enumerate(lines))
    eid = ctx.clip(f'<div class="cirl" style="{pos}">{html}</div>', t0, dur, 15)
    a = t0 + 0.2
    for k, ln in enumerate(lines):
        a = M._line_at(times, k, a, t0 + 0.2)
        ctx.js.append(f'tl.fromTo("#{eid} .k{k}",{{opacity:0}},{{opacity:1,duration:0.05}},{a:.3f});' + _typejs(f"#{eid} .k{k} .cil", a, 0.04))
        a += 0.04 * len(ln) + 0.15
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def question_pill(ctx, t0, dur, text):
    """small red box with a white question at the centre of the frame"""
    M = _m()
    eid = ctx.clip(f'<div class="ciq">{M.esc(text)}</div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .ciq",{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)"}},{t0 + 0.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def spec_tag(ctx, t0, dur, text, value=None):
    """top-left dark tag: optional number + red dot + typewriter caps"""
    M = _m()
    num = f'<b>{M.esc(str(value))}</b><i class="cidot"></i>' if value is not None else ""
    eid = ctx.clip(f'<div class="citag">{num}<span>{_type(M, text.upper())}</span></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .citag",{{opacity:0,x:-16}},{{opacity:1,x:0,duration:0.3}},{t0 + 0.2:.3f});'
                  + _typejs(f"#{eid} .citag .cil", t0 + 0.35, 0.045))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def compare_bars(ctx, t0, dur, left, right, note=""):
    """two labelled horizontal bars fill on the footage (left/right: [label, value, colour?]); a bracket note under them"""
    M = _m()
    top = max(float(left[1]), float(right[1])) or 1
    lc = left[2] if len(left) > 2 else LIME; rc = right[2] if len(right) > 2 else BLUE
    eid = ctx.clip(f'<div class="cicb"><div class="cbc c0"><em>{M.esc(left[0])}</em><span><i style="background:{lc};width:{100 * float(left[1]) / top:.0f}%"></i></span></div>'
                   f'<div class="cbc c1"><em>{M.esc(right[0])}</em><span><i style="background:{rc};width:{100 * float(right[1]) / top:.0f}%"></i></span></div>'
                   + (f'<div class="cbn"><svg viewBox="0 0 960 60"><path d="M240,0 L240,30 L720,30 L720,0" fill="none" stroke="#fff" stroke-width="2.5"/></svg><b>{M.esc(note)}</b></div>' if note else "")
                   + '</div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .cbc",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.35,stagger:0.25}},{t0 + 0.2:.3f});'
                  f'tl.fromTo("#{eid} .cbc span i",{{scaleX:0}},{{scaleX:1,duration:1.0,ease:"power2.out",stagger:0.3}},{t0 + 0.5:.3f});'
                  f'tl.fromTo("#{eid} .cbn",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 1.7:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ================================================================================================ FULL SCREEN
def split_compare(ctx, t0, dur, left, right):
    """black left half, dark-red right half; a rounded card pops on each with a caps label (left/right: [image or clip, "label"])"""
    M = _m()
    _stage(ctx, t0, dur, "split")
    cards = ""
    for k, (it, x) in enumerate(((left, 230), (right, 1190))):
        cards += f'<div class="cisc k{k}" style="left:{x}px"><div class="cicard">{_medel(ctx, it[0], t0, dur)}</div><b>{_type(M, it[1].upper())}</b></div>'
    eid = ctx.clip(cards, t0, dur, 12)
    for k in range(2):
        a = t0 + 0.15 + k * 1.1
        ctx.js.append(f'tl.fromTo("#{eid} .k{k} .cicard",{{opacity:0,scale:0.5}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.5)"}},{a:.3f});'
                      + _typejs(f"#{eid} .k{k} .cil", a + 0.4, 0.05))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def grid_board(ctx, t0, dur, items, tint="red", times=None):
    """warped grid stage (red glow or black), framed photos with red typewriter labels (items: [[image or clip, "label"], ...]);
    times = one start per photo, each on its label's spoken word - set by the renderer (hf_build, 2026-11-15), never by a plan;
    else one every 0.7 s"""
    M = _m()
    _stage(ctx, t0, dur, tint)
    n = len(items); gap = 1600 // n
    html = ""
    for k, it in enumerate(items):
        x = 160 + gap * k + (gap - 520) // 2
        html += f'<div class="cigb k{k}" style="left:{x}px"><div class="ciframe">{_medel(ctx, it[0], t0, dur)}</div><b>{_type(M, it[1].upper())}</b></div>'
    eid = ctx.clip(html, t0, dur, 12)
    for k in range(n):
        a = M._line_at(times, k, t0 + 0.2 + k * 0.7, t0 + 0.2)
        ctx.js.append(f'tl.fromTo("#{eid} .k{k} .ciframe",{{opacity:0,scale:0.7,rotation:-4}},{{opacity:1,scale:1,rotation:0,duration:0.45,ease:"back.out(1.5)"}},{a:.3f});'
                      f'tl.fromTo("#{eid} .k{k} b",{{opacity:0}},{{opacity:1,duration:0.05}},{a + 0.4:.3f});' + _typejs(f"#{eid} .k{k} .cil", a + 0.4, 0.04))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def cutout_title(ctx, t0, dur, img, title, sub=""):
    """dark textured stage, the car centred (soft-edged), red typewriter title types under it, small white subtitle box"""
    M = _m()
    ctx.clip('<div class="cist dark"></div>', t0, dur, 10)
    eid = ctx.clip(f'<div class="cicut"><img src="{ctx.media(img)}"/></div><div class="cictitle">{_type(M, title.upper())}</div>'
                   + (f'<div class="cicsub"><span>{M.esc(sub)}</span></div>' if sub else ""), t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .cicut",{{opacity:0,scale:0.92}},{{opacity:1,scale:1,duration:0.8,ease:"power2.out"}},{t0 + 0.1:.3f});'
                  f'tl.to("#{eid} .cicut",{{scale:1.04,duration:{max(dur - 0.9, 0.5):.2f},ease:"none"}},{t0 + 0.9:.3f});'
                  + _typejs(f"#{eid} .cictitle .cil", t0 + 0.7, 0.06)
                  + (f'tl.fromTo("#{eid} .cicsub span",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.8,ease:"none"}},{t0 + 1.6:.3f});' if sub else ""))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def gauge_share(ctx, t0, dur, title, value, caption=""):
    """dark grid; a battery-style gauge fills red to value % while the number counts"""
    M = _m()
    from studio.motion_documentary import _count
    _stage(ctx, t0, dur, "black")
    v = float(value); v = int(v) if v == int(v) else v
    eid = ctx.clip(f'<div class="cigt">{M.esc(title)}</div><div class="cigauge"><i style="height:{max(v, 2):.0f}%"></i></div>'
                   f'<div class="cigv">0%</div><div class="cigc">{M.esc(caption)}</div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .cigt",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .cigauge",{{opacity:0}},{{opacity:1,duration:0.3}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} .cigauge i",{{scaleY:0}},{{scaleY:1,duration:1.4,ease:"power2.out"}},{t0 + 0.6:.3f});'
                  + _count(f"#{eid} .cigv", v, t0 + 0.6, 1.4, "", "%") +
                  f'tl.fromTo("#{eid} .cigc",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 1.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def part_callouts(ctx, t0, dur, img, labels):
    """dark-red radial stage, the part centred; red-bordered labels with elbow leader lines.
    labels: [[x, y, "Match stitch"], ...] (x, y = point on the 1920x1080 frame; labels go above / left / right automatically)"""
    M = _m()
    ctx.clip('<div class="cist redglow"></div>', t0, dur, 10)
    svg, tags = "", ""
    for k, (x, y, txt) in enumerate(labels):
        if y < 400:
            lx, ly = x, 160; path = f"M{x},{y} L{x},{ly + 30}"
        elif x < 960:
            lx, ly = 470, 860; path = f"M{x},{y} L{x},{ly - 40} L{lx + 120},{ly - 40} L{lx + 120},{ly}"
        else:
            lx, ly = 1450, 860; path = f"M{x},{y} L{lx + 120},{y} L{lx + 120},{ly}"
        svg += f'<path class="cipl k{k}" d="{path}"/><circle class="cipd k{k}" cx="{x}" cy="{y}" r="6"/>'
        tags += f'<div class="cipt k{k}" style="left:{lx}px;top:{ly}px">{M.esc(txt)}</div>'
    eid = ctx.clip(f'<div class="cipart"><img src="{ctx.media(img)}"/></div><svg class="cisvg" viewBox="0 0 {W} {H}">{svg}</svg>{tags}', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .cipart",{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.6,ease:"power2.out"}},{t0 + 0.1:.3f});')
    for k in range(len(labels)):
        a = t0 + 0.7 + k * 0.45
        ctx.js.append(f'tl.fromTo("#{eid} .cipd.k{k}",{{opacity:0}},{{opacity:1,duration:0.15}},{a:.3f});'
                      f'(function(){{const p=document.querySelector("#{eid} .cipl.k{k}");const L=p.getTotalLength();'
                      f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:0.4}},{a:.3f});}})();'
                      f'tl.fromTo("#{eid} .cipt.k{k}",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.3}},{a + 0.35:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def arc_map(ctx, t0, dur, start, end, center=None, span=None):
    """near-black world map; a red arc draws from start to end, pills name both ends. start/end: [lon, lat, "label"]"""
    from studio import geomap as G
    M = _m()
    start, end = list(start), list(end)
    if end[0] - start[0] > 180:                    # take the short way round (e.g. China -> USA over the Pacific)
        end[0] -= 360
    elif end[0] - start[0] < -180:
        end[0] += 360
    if center is None:
        center = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 8)
    if span is None:
        span = min(max(abs(end[0] - start[0]) * 1.6, 40), 330)
    r = G.render("ciarc", [], center=tuple(center), span=span, dim=0.5)
    meta = json.load(open(r["meta"]))
    (x1, y1), (x2, y2) = G.xy(meta, start[0], start[1]), G.xy(meta, end[0], end[1])
    cx, cy = (x1 + x2) / 2, min(y1, y2) - max(abs(x2 - x1) * 0.18, 80)
    eid = ctx.clip(f'<img class="cimap" src="{ctx.media(r["base"])}"/><svg class="cisvg" viewBox="0 0 {W} {H}">'
                   f'<path class="ciarc" d="M{x1},{y1} Q{cx:.0f},{cy:.0f} {x2},{y2}"/><circle cx="{x1}" cy="{y1}" r="8" class="cie a"/>'
                   f'<circle cx="{x2}" cy="{y2}" r="8" class="cie b"/></svg>'
                   f'<div class="cipill a" style="left:{x1}px;top:{y1 + 18}px">{M.esc(start[2])}</div>'
                   f'<div class="cipill b" style="left:{x2}px;top:{y2 + 18}px">{M.esc(end[2])}</div>', t0, dur, 11)
    ctx.js.append(f'tl.fromTo("#{eid} .cimap",{{opacity:0,scale:1.04}},{{opacity:1,scale:1,duration:0.8}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .cie.a,#{eid} .cipill.a",{{opacity:0}},{{opacity:1,duration:0.3}},{t0 + 0.4:.3f});'
                  f'(function(){{const p=document.querySelector("#{eid} .ciarc");const L=p.getTotalLength();'
                  f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:{min(2.2, dur * 0.5):.2f},ease:"power1.inOut"}},{t0 + 0.7:.3f});}})();'
                  f'tl.fromTo("#{eid} .cie.b,#{eid} .cipill.b",{{opacity:0}},{{opacity:1,duration:0.3}},{t0 + 0.7 + min(2.2, dur * 0.5):.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def type_statement(ctx, t0, dur, text):
    """warped black grid; a sentence types in large typewriter letters"""
    M = _m()
    _stage(ctx, t0, dur, "black")
    eid = ctx.clip(f'<div class="cistate">{_type(M, text)}</div>', t0, dur, 12)
    ctx.js.append(_typejs(f"#{eid} .cil", t0 + 0.3, min(0.08, (dur * 0.6) / max(len(text), 1))))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


CSS = """
.ciwd{display:inline-block;white-space:nowrap}
.cist{position:absolute;inset:0;overflow:hidden;background:#0B0B0C}
.cist.red{background:radial-gradient(ellipse at 50% 120%,#E0412A 0%,#7E1B12 30%,#3A0A0A 60%,#120405 100%)}
.cist.black{background:radial-gradient(ellipse at 50% 50%,#1A1A1C 0%,#0B0B0C 70%)}
.cist.split{background:linear-gradient(90deg,#0E0E0F 0%,#151314 50%,__D__ 50%,#3A0A0D 100%)}
.cist.dark{background:radial-gradient(ellipse at 50% 40%,#2A2A2A 0%,#121212 60%,#070707 100%)}
.cist.dark::after{content:"";position:absolute;inset:0;opacity:.18;background-image:repeating-linear-gradient(0deg,rgba(255,255,255,.04) 0 1px,transparent 1px 3px)}
.cist.redglow{background:radial-gradient(ellipse at 50% 50%,#6E1018 0%,#2E070B 45%,#0A0204 100%)}
.cigrid{position:absolute;inset:0;width:1920px;height:1080px}
.ciprice{position:absolute;left:0;width:1920px;text-align:center;font-family:'InterV';font-weight:900;font-size:170px;color:#fff;letter-spacing:-.01em;
  text-shadow:0 0 2px #000,0 6px 0 rgba(0,0,0,.55),0 12px 40px rgba(0,0,0,.6)}
.cititle{position:absolute;left:120px;width:1680px;text-align:center;font-family:'CPB';font-weight:700;color:#fff;line-height:1.15;
  text-shadow:0 4px 14px rgba(0,0,0,.75)}
.cititle .r{font-family:'CPBI';font-style:italic;color:__R__}
.cirl{position:absolute;line-height:1.05}
.cired{display:inline-block;background:__R__;color:#fff;font-family:'CPB';font-weight:700;font-size:54px;padding:4px 18px;margin:2px 0;letter-spacing:.02em}
.ciq{position:absolute;left:50%;top:505px;transform:translateX(-50%);background:__R__;color:#fff;font-family:'CPB';font-size:34px;padding:10px 24px;
  border-radius:6px;white-space:nowrap;box-shadow:0 8px 24px rgba(0,0,0,.45)}
.citag{position:absolute;left:60px;top:50px;display:flex;align-items:center;gap:14px;background:rgba(14,14,14,.92);border:1px solid rgba(255,255,255,.18);
  padding:10px 20px;border-radius:4px;color:#fff}
.citag b{font-family:'CPB';font-size:40px}.citag .cidot{width:12px;height:12px;border-radius:50%;background:__R__}
.citag span{font-family:'CPB';font-size:40px;letter-spacing:.04em}
.cicb{position:absolute;left:240px;top:780px;width:1440px}
.cbc{position:absolute;top:0;width:620px}.cbc.c0{left:0}.cbc.c1{left:820px}
.cbc em{display:block;font-style:normal;font-family:'Osw';font-weight:700;font-size:36px;color:#fff;text-shadow:0 3px 10px rgba(0,0,0,.7);margin-bottom:10px;text-align:center}
.cbc span{display:block;height:20px;background:rgba(255,255,255,.35)}.cbc span i{display:block;height:20px;transform-origin:0 50%}
.cbn{position:absolute;left:240px;top:110px;width:960px;text-align:center}.cbn svg{width:960px;height:60px}
.cbn b{display:block;font-family:'Osw';font-weight:700;font-size:34px;color:#fff;text-shadow:0 3px 10px rgba(0,0,0,.7)}
.cisc{position:absolute;top:290px;width:500px;text-align:center}
.cicard{position:relative;width:500px;height:340px;border-radius:26px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.6)}
.cicard img,.cicard video,.ciframe img,.ciframe video{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover}
.cisc b{display:block;margin-top:46px;font-family:'InterV';font-weight:700;font-size:30px;letter-spacing:.14em;color:#EDEDED}
.cigb{position:absolute;top:300px;width:520px;text-align:center}
.ciframe{position:relative;width:520px;height:330px;border:12px solid #F2F2F2;box-shadow:0 20px 50px rgba(0,0,0,.6)}
.cigb b{display:inline-block;margin-top:48px;background:__R__;color:#fff;font-family:'CPB';font-size:40px;padding:4px 18px}
.cicut{position:absolute;left:460px;top:150px;width:1000px;height:600px;
  -webkit-mask-image:radial-gradient(ellipse at 50% 50%,#000 52%,transparent 72%);mask-image:radial-gradient(ellipse at 50% 50%,#000 52%,transparent 72%)}
.cicut img{width:100%;height:100%;object-fit:cover;filter:grayscale(.2) contrast(1.05)}
.cictitle{position:absolute;left:0;width:1920px;top:780px;text-align:center;font-family:'CPB';font-size:68px;color:__R__;letter-spacing:.06em}
.cicsub{position:absolute;left:0;width:1920px;top:880px;text-align:center}
.cicsub span{display:inline-block;background:#EDEDED;color:#111;font-family:'CPB';font-size:30px;padding:4px 14px}
.cigt{position:absolute;left:0;width:1920px;top:120px;text-align:center;font-family:'Osw';font-weight:700;font-size:66px;color:#fff}
.cigauge{position:absolute;left:860px;top:290px;width:110px;height:480px;border:6px solid #fff;border-radius:8px;padding:8px}
.cigauge::before{content:"";position:absolute;left:30px;top:-24px;width:38px;height:14px;background:#fff;border-radius:3px 3px 0 0}
.cigauge i{position:absolute;left:8px;right:8px;bottom:8px;background:__R__;transform-origin:50% 100%}
.cigv{position:absolute;left:1080px;top:420px;font-family:'Osw';font-weight:700;font-size:170px;color:__R__}
.cigc{position:absolute;left:0;width:1920px;top:830px;text-align:center;font-family:'InterV';font-size:22px;color:#BBB;letter-spacing:.06em}
.cipart{position:absolute;left:560px;top:190px;width:800px;height:700px;
  -webkit-mask-image:radial-gradient(ellipse at 50% 50%,#000 50%,transparent 70%);mask-image:radial-gradient(ellipse at 50% 50%,#000 50%,transparent 70%)}
.cipart img{width:100%;height:100%;object-fit:cover}
.cisvg{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}
.cipl{fill:none;stroke:__R__;stroke-width:3}.cipd{fill:__R__}
.cipt{position:absolute;transform:translateX(-50%);background:#120507;border:3px solid __R__;color:__R__;font-family:'InterV';font-weight:700;font-size:32px;
  padding:6px 22px;border-radius:8px;white-space:nowrap}
.cimap{position:absolute;left:0;top:0;width:1920px;height:1080px;filter:grayscale(1) brightness(1.25) contrast(1.2)}
.ciarc{fill:none;stroke:__R__;stroke-width:4;filter:drop-shadow(0 0 8px rgba(215,38,61,.7))}.cie{fill:__R__}
.cipill{position:absolute;transform:translateX(-50%);background:#EDEDED;color:#111;font-family:'InterV';font-weight:600;font-size:22px;padding:4px 12px;border-radius:4px;white-space:nowrap}
.cistate{position:absolute;left:180px;top:470px;width:1560px;font-family:'CPB';font-size:70px;color:#EDEDED;line-height:1.25}
""".replace("__R__", RED).replace("__D__", DRED)

THEME = {"accent": RED, "hl_h": "100%",
         "faces": [("CPB", "CourierPrime-Bold.ttf", "700"), ("CPBI", "CourierPrime-BoldItalic.ttf", "700"), ("Osw", "Oswald-Bold.ttf", "700"),
                   ("InterV", "Inter.ttf", "100 900")],
         "css": CSS}


def demo():
    """python -m studio.motion_carinvest -> projects/_motion_demo/carinvest/hf"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "carinvest", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="carinvest")
    N = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    t = 0.0

    def foot(src, d):
        nonlocal t
        _bg(ctx, N(src), t, d, push=1.05)
        return t
    a = foot("c_ev.mp4", 4.0); price_type(ctx, a, 4.0, "£7,500"); t += 4.0
    a = foot("c_robots.mp4", 3.5); question_pill(ctx, a, 3.5, "How does smart design keep costs low?"); t += 3.5
    arc_map(ctx, t, 5.0, [114.1, 22.5, "Shenzhen, China"], [-83.4, 42.4, "Livonia, Michigan"]); t += 5.0
    a = foot("c_studio.mp4", 4.0); spec_tag(ctx, a, 4.0, "CLTC miles", 252); t += 4.0
    type_title(ctx, t, 4.0, "Landscape to Portrait", red=["Landscape"], bg=N("c_dash.mp4")); t += 4.0
    a = foot("c_traffic.mp4", 4.5); compare_bars(ctx, a, 4.5, ["BYD Seagull — 2,734 lb", 2734], ["Chevrolet Bolt — approx. 3,600 lb", 3600], "about 900 lb heavier"); t += 4.5
    split_compare(ctx, t, 4.5, [N("c_engine.mp4"), "LFP battery"], [N("c_robot2.mp4"), "Nickel-based"]); t += 4.5
    cutout_title(ctx, t, 4.5, N("st_c_studio.jpg"), "Efficiency, built in", "Lighter, simpler, cheaper to build."); t += 4.5
    a = foot("c_road.mp4", 4.0); red_label(ctx, a, 4.0, ["Politicians call them", "surveillance packages"]); t += 4.0
    gauge_share(ctx, t, 4.5, "Chinese brands' UK share", 20, "Britain · August"); t += 4.5
    grid_board(ctx, t, 4.5, [[N("st_c_ev.jpg"), "Latin America £16k"], [N("st_c_robots.jpg"), "China home price"]]); t += 4.5
    part_callouts(ctx, t, 4.5, N("st_c_engine.jpg"), [[960, 300, "Match stitch"], [760, 640, "Gray synth"], [1180, 600, "Seat seams"]]); t += 4.5
    type_statement(ctx, t, 4.5, "Built in China for very little profit."); t += 4.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[carinvest] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
