# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""FLIGHT TEST theme ("flighttest"): aviation / aerospace / defense deep dives (X-planes, fighters, hypersonics, programs, contracts).
Breakdown: research/flighttest/BREAKDOWN.md (two reference documentaries from an aviation channel, 25 min each).
Look: real archive + modern footage under a cold teal grade and a heavy vignette; small mono date / place stamps; yellow condensed
punch words; handwritten notes in white with the last line in yellow; framed footage cards over a blurred copy of themselves;
navy "blueprint" stages with a fine grid for chapters, charts, schematics, timelines and maps.
Barlow Condensed Bold + JetBrains Mono + Indie Flower, yellow #E6D82E, navy #10233D.

Templates  T(ctx, t0, dur, **params)      (on footage = drawn over the shot's own clip; stage = full screen)
  ft_kicker     on footage: mono date / place stamp top-left in a thin-bordered box, typed ("MAY 17, 2026 · MOJAVE DESERT")
  ft_punch      on footage: yellow condensed caps punch word top-centre ("EMPTY.", "A GAP")
  ft_note       on footage: handwritten note bottom-left, written on line by line, last line yellow ("3x the speed of sound" / ...)
  ft_inset      stage: the clip in a framed card over a blurred, darkened copy of itself + optional kicker / note
  ft_chapter    stage: navy blueprint grid, tilted flight-test card: big yellow number, white title, mono header, yellow stamp
  ft_quote      stage: letterboxed dark frame, faint footage, big yellow quote mark, typed mono quote (last line yellow), source
  ft_bignum     stage: navy, a huge yellow number counts up, a condensed yellow line slides in beside it ("25 · CHANCE IT FLIES AGAIN")
  ft_define     stage: charcoal, yellow bar, yellow term, then handwritten explanation lines
  ft_range      stage: blueprint speed chart: mono axis, outlined bars per technology, a green highlighted "gap", optional curve
  ft_schematic  stage: blueprint cut-away: nacelle outline, inlet spike, a yellow core box, dashed bypass path with labels
  ft_timeline   stage: navy, a line with yellow dots; years type in yellow with handwritten labels
  ft_map        stage: navy sea, flat grey land, highlighted countries in violet, yellow / white place boxes, dashed red range ring
  ft_polaroids  stage: blurred dark copy of a photo, polaroids drop in tilted with handwritten captions
  ft_paper      stage: a typed index card slides up over blurred footage, a yellow stamp slams on it
  ft_question   stage: dark, a square photo left, a yellow condensed question types in on the right
  ft_stat       stage: royal blue, "0 → 250" big white numbers, mono unit line ("KM/H · IN ~2 SECONDS · THE CATAPULT")
python -m studio.motion_flighttest -> projects/_motion_demo/flighttest/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os
from studio import vlang as VL

W, H = 1920, 1080
YEL, NAVY, VIO, RED = "#E6D82E", "#10233D", "#5B4FF0", "#E0414F"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADE = "sepia(.42) hue-rotate(166deg) saturate(1.05) contrast(1.1) brightness(.9)"



def nice_step(span, most=10):
    """a 1/2/5 x 10^n tick step giving at most `most` intervals over 0..span"""
    span = abs(float(span or 1)) or 1.0
    mag = 10 ** math.floor(math.log10(span / most))
    for f in (1, 2, 5, 10):
        if span / (f * mag) <= most:
            return f * mag
    return 10 * mag


def tick_label(v):
    return f"{int(round(v)):,}" if abs(v - round(v)) < 1e-6 else f"{v:g}"

def _m():
    from studio import motion as M
    return M


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm"))


def _med(ctx, src, t0, dur, track=12, cls="", start=0.3):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("ftv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start}" data-volume="0" muted playsinline src="{rel}"></video>')
    return f'<img class="{cls}" src="{rel}"/>'


def _in(ctx, eid, t0, d=0.25):
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{d}}},{t0:.3f});')


def _type(M, s):
    """letters for the typewriter; words kept together so lines wrap between words"""
    return " ".join('<span class="ftw">' + "".join(f'<span class="ftl">{M.esc(c)}</span>' for c in w) + "</span>" for w in s.split(" "))


def _typejs(sel, t, per=0.035):
    return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:0.01,stagger:{per}}},{t:.3f});'


def _write(ctx, eid, sel, t, lines, per=0.045, times=None):
    """handwriting: each line is revealed left to right at a writing pace - one after another, or each at its own time in `times`
    (hf_build: on its spoken word, 2026-11-15), never before t"""
    a = t
    for k, ln in enumerate(lines):
        a = _m()._line_at(times, k, a, t)
        d = max(0.35, len(ln) * per)
        ctx.js.append(f'tl.fromTo("#{eid} {sel} .n{k}",{{clipPath:"inset(-20% 100% -20% 0)"}},{{clipPath:"inset(-20% 0% -20% 0)",duration:{d:.2f},ease:"none"}},{a:.3f});')
        a += d + 0.15
    return a


def _notes(M, lines, yellow_last=True):
    out = ""
    for k, ln in enumerate(lines):
        y = yellow_last and k == len(lines) - 1 and len(lines) > 1
        out += f'<div class="n{k}{" y" if y else ""}">{M.esc(ln)}</div>'
    return out


def _stage(kind="navy"):
    return {"navy": '<div class="ftst navy"><i class="ftgrid"></i></div>', "char": '<div class="ftst char"></div>',
            "blue": '<div class="ftst blue"></div>', "dark": '<div class="ftst dark"></div>'}[kind]


# ================================================================================================ ON FOOTAGE
def ft_kicker(ctx, t0, dur, text):
    """mono date / place stamp top-left (typed), e.g. 'MAY 17, 2026 · MOJAVE DESERT, CALIFORNIA'"""
    M = _m()
    eid = ctx.clip(f'<div class="ftkick">{_type(M, text.upper())}</div>', t0, dur, 16)
    ctx.js.append(f'tl.fromTo("#{eid} .ftkick",{{opacity:0}},{{opacity:1,duration:0.15}},{t0 + 0.1:.3f});' + _typejs(f"#{eid} .ftl", t0 + 0.2, min(0.04, 1.4 / max(len(text), 1))))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def ft_punch(ctx, t0, dur, text, y=70):
    """yellow condensed caps punch word top-centre over the footage"""
    M = _m()
    eid = ctx.clip(f'<div class="ftpunch" style="top:{y}px">{M.esc(text)}</div>', t0, dur, 16)
    ctx.js.append(f'tl.fromTo("#{eid} .ftpunch",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.35,ease:"power3.out"}},{t0 + 0.15:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def ft_note(ctx, t0, dur, lines, arrow=False, x=120, y=None, times=None):
    """handwritten note bottom-left, written on line by line; the last line is yellow (times: each line on its spoken word - set by
    the renderer, never by a plan)"""
    M = _m()
    lines = [lines] if isinstance(lines, str) else list(lines)
    if arrow:
        lines[0] = "→ " + lines[0]
    top = y if y is not None else 1000 - 76 * len(lines)
    eid = ctx.clip(f'<div class="ftnote" style="left:{x}px;top:{top}px">{_notes(M, lines)}</div>', t0, dur, 16)
    _write(ctx, eid, ".ftnote", t0 + 0.3, lines, times=times)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def ft_credit(ctx, t0, dur, text):
    """tiny mono footage credit top-right ('FOOTAGE · NASA')"""
    M = _m()
    ctx.clip(f'<div class="ftcred">{M.esc(text.upper())}</div>', t0, dur, 17)


# ================================================================================================ STAGES
def ft_inset(ctx, t0, dur, src, kicker=None, note=None, side="right", credit=None):
    """the clip in a framed card over a blurred, darkened copy of itself; kicker top-left, handwritten note bottom-left"""
    M = _m()
    left = 1000 if side == "right" else 220
    if side == "center":
        left = 560
    card = f'<div class="ftcard" style="left:{left}px;top:260px">{_med(ctx, src, t0, dur, 13)}</div>'
    eid = ctx.clip(f'<div class="ftblur">{_med(ctx, src, t0, dur, 12)}</div><div class="ftdim"></div>{card}', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftcard",{{opacity:0,y:30,scale:.96}},{{opacity:1,y:0,scale:1,duration:0.5,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.to("#{eid} .ftcard",{{x:{-30 if side == "right" else 30},duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .ftblur",{{scale:1.15}},{{scale:1.22,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    _in(ctx, eid, t0)
    if kicker:
        ft_kicker(ctx, t0 + 0.3, dur - 0.3, kicker)
    if note:
        ft_note(ctx, t0 + 0.6, dur - 0.6, note)
    if credit:
        ft_credit(ctx, t0, dur, credit)


def ft_chapter(ctx, t0, dur, num, title, stamp=None, channel="FIELD NOTES", ref=None):
    """navy blueprint grid, a slightly tilted flight-test card: big yellow chapter number, white title, mono header, yellow stamp"""
    M = _m()
    ref = ref or f"REF FT-{int(num):02d}-{len(title) % 9 + 1:02d}" if str(num).isdigit() else "REF FT-00"
    st = f'<div class="ftstamp">{M.esc(stamp)}</div>' if stamp else ""
    eid = ctx.clip(f'{_stage("navy")}<div class="ftchap"><div class="hd"><span>{M.esc(channel.upper())}</span><span>FLIGHT TEST CARD</span>'
                   f'<span>{M.esc(ref)}</span></div><b>{M.esc(str(num).zfill(2))}</b><h2>{M.esc(title.upper())}</h2><i class="rule"></i>{st}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftchap",{{opacity:0,scale:1.08,rotation:-3}},{{opacity:1,scale:1,rotation:-1.2,duration:0.6,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.fromTo("#{eid} .ftchap b",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.4}},{t0 + 0.4:.3f});'
                  f'tl.fromTo("#{eid} .ftchap h2",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.5,ease:"power2.out"}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .ftchap .rule",{{scaleX:0}},{{scaleX:1,duration:0.6}},{t0 + 0.7:.3f});'
                  f'tl.to("#{eid} .ftchap",{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0 + 0.6:.3f});')
    if stamp:
        ctx.js.append(f'tl.fromTo("#{eid} .ftstamp",{{opacity:0,scale:2.2}},{{opacity:1,scale:1,duration:0.25,ease:"power4.in"}},{t0 + 1.1:.3f});')
    _in(ctx, eid, t0)


def ft_quote(ctx, t0, dur, lines, source="", bg=None):
    """letterboxed dark frame, faint footage behind, big yellow quote mark, mono quote typed in (last line yellow), source line"""
    M = _m()
    lines = [lines] if isinstance(lines, str) else list(lines)
    b = f'<div class="ftqbg">{_med(ctx, bg, t0, dur, 12)}</div>' if bg else ""
    body = "".join(f'<div class="q{k}{" y" if k == len(lines) - 1 and len(lines) > 1 else ""}">{_type(M, ln)}</div>' for k, ln in enumerate(lines))
    eid = ctx.clip(f'{_stage("dark")}{b}<i class="ftlb t"></i><i class="ftlb b"></i><div class="ftquote"><em>“</em>{body}'
                   f'<small>{M.esc(source.upper())}</small></div>', t0, dur, 10)
    a = t0 + 0.5
    ctx.js.append(f'tl.fromTo("#{eid} .ftquote em",{{opacity:0,y:-20}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.15:.3f});')
    for k, ln in enumerate(lines):
        per = min(0.045, (dur * 0.55 / max(sum(len(x) for x in lines), 1)))
        ctx.js.append(_typejs(f"#{eid} .q{k} .ftl", a, per)); a += len(ln) * per + 0.25
    if source:
        ctx.js.append(f'tl.fromTo("#{eid} .ftquote small",{{opacity:0}},{{opacity:1,duration:0.4}},{a:.3f});')
    _in(ctx, eid, t0)


def ft_bignum(ctx, t0, dur, value, text, suffix="", dec=0):
    """navy stage: a huge yellow number counts up, a condensed yellow line slides in beside it (the number written the video's own
    way: studio/vlang.py here, hf_build's page_numbers for the count - 2026-11-15)"""
    M = _m()
    eid = ctx.clip(f'{_stage("navy")}<div class="ftbig"><b>{M.esc(VL.num(value, dec) + f"{suffix}")}</b><span>{M.esc(text.upper())}</span></div>', t0, dur, 10)
    ctx.js.append(f'(function(){{const e=document.querySelector("#{eid} .ftbig b");const o={{v:0}};'
                  f'tl.to(o,{{v:{value},duration:1.0,ease:"power2.out",onUpdate:function(){{e.textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}})+"{suffix}";}}}},{t0 + 0.2:.3f});}})();'
                  f'tl.fromTo("#{eid} .ftbig span",{{opacity:0,x:120}},{{opacity:1,x:0,duration:0.6,ease:"power3.out"}},{t0 + 0.6:.3f});'
                  f'tl.to("#{eid} .ftbig",{{x:-60,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    _in(ctx, eid, t0)


def ft_define(ctx, t0, dur, term, lines=(), times=None):
    """charcoal stage, yellow bar, yellow term, then handwritten explanation lines (times: each line on its spoken word - set by the
    renderer, never by a plan)"""
    M = _m()
    lines = list(lines)
    eid = ctx.clip(f'{_stage("char")}<div class="ftdef"><i></i><b>{M.esc(term.upper())}</b><div class="ftnote rel">{_notes(M, lines, yellow_last=False)}</div></div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftdef i",{{scaleY:0}},{{scaleY:1,duration:0.4}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .ftdef b",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.6,ease:"power2.out"}},{t0 + 0.35:.3f});')
    if lines:
        _write(ctx, eid, ".ftnote", t0 + 1.2, lines, times=times)
    _in(ctx, eid, t0)


def ft_range(ctx, t0, dur, bars, gap=None, title="SPEED RANGE · SIMPLIFIED", unit="MACH", max_v=6, curve=False):
    """blueprint chart: axis 0..max_v, outlined bars [["TURBOJET · MACH 0-3.1", 0, 3.1], ...], gap [a, b, "THE GAP"], optional curve"""
    M = _m()
    x0, x1, ya = 230, 1700, 880
    px = lambda v: x0 + (x1 - x0) * v / max_v
    tstep = nice_step(max_v)  # one tick per unit drew 50,001 ticks on a 0-50,000 axis (V0008 part 15 timed out)
    tvals = [round(k * tstep, 6) for k in range(int(max_v / tstep + 1e-9) + 1)]
    ticks = "".join(f'<i class="tk" style="left:{px(v):.0f}px"></i><span class="tl" style="left:{px(v):.0f}px">{unit} {tick_label(v)}</span>' for v in tvals)
    rows = "".join(f'<div class="br r{k}" style="left:{min(px(a), x1 - max(px(b) - px(a), len(lab) * 19 + 44)):.0f}px;top:{300 + k * 120}px;width:{max(px(b) - px(a), len(lab) * 19 + 44):.0f}px">{M.esc(lab.upper())}</div>'
                   for k, (lab, a, b) in enumerate(bars))
    gp = ""
    if gap:
        gp = f'<div class="gap" style="left:{px(gap[0]):.0f}px;width:{px(gap[1]) - px(gap[0]):.0f}px"><span>{M.esc(gap[2].upper())}</span></div>'
    cv = ""
    if curve:
        cv = f'<svg class="cv" viewBox="0 0 {W} {H}"><path d="M{px(gap[0] if gap else 2) - 260:.0f},{ya} Q{(px(gap[0]) + px(gap[1])) / 2 if gap else 900:.0f},{-80} {px(gap[1] if gap else 4) + 260:.0f},{ya}"/></svg>'
    eid = ctx.clip(f'{_stage("navy")}<div class="ftrng"><div class="ttl">{M.esc(title.upper())}</div><i class="ax" style="left:{x0}px;width:{x1 - x0}px;top:{ya}px"></i>'
                   f'<div class="tks" style="top:{ya}px">{ticks}</div>{gp}{rows}{cv}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ax",{{scaleX:0}},{{scaleX:1,duration:0.6}},{t0 + 0.2:.3f});'
                  f'tl.fromTo("#{eid} .tks > *",{{opacity:0}},{{opacity:1,duration:0.2,stagger:0.03}},{t0 + 0.4:.3f});')
    step = min(1.2, (dur - 2.5) / max(len(bars), 1))
    for k in range(len(bars)):
        ctx.js.append(f'tl.fromTo("#{eid} .r{k}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.5}},{t0 + 0.9 + k * step:.3f});')
    ga = t0 + 0.9 + len(bars) * step
    if gap:
        ctx.js.append(f'tl.fromTo("#{eid} .gap",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:0.5,ease:"power3.out"}},{ga:.3f});')
    if curve:
        ctx.js.append(f'(function(){{const p=document.querySelector("#{eid} .cv path");const L=p.getTotalLength();'
                      f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:1.2}},{ga + 0.4:.3f});}})();')
    _in(ctx, eid, t0)


def ft_schematic(ctx, t0, dur, core="TURBOJET CORE", bypass="BYPASS · AIR GOES AROUND THE CORE", title="ENGINE · NACELLE CUT-AWAY · SIMPLIFIED"):
    """blueprint cut-away: nacelle outline, inlet spike, a yellow core box, then a dashed bypass path around it"""
    M = _m()
    eid = ctx.clip(f'{_stage("navy")}<div class="ftsch"><div class="ttl">{M.esc(title.upper())}</div><svg viewBox="0 0 {W} {H}">'
                   f'<path class="ol" d="M560 300 L770 240 L1660 240 L1790 285 L1790 715 L1660 760 L770 760 L560 700"/>'
                   f'<path class="sp" d="M450 500 L690 445 L760 455 L760 545 L690 555 Z"/>'
                   f'<path class="by" d="M820 330 L1700 330 L1700 380 M820 670 L1700 670 L1700 620"/></svg>'
                   f'<div class="core">{M.esc(core.upper())}</div><div class="byl">{M.esc(bypass.upper())}</div></div>', t0, dur, 10)
    ctx.js.append(f'(function(){{const p=document.querySelector("#{eid} .ol");const L=p.getTotalLength();'
                  f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:1.0,ease:"power1.inOut"}},{t0 + 0.2:.3f});}})();'
                  f'tl.fromTo("#{eid} .sp",{{opacity:0,x:-80}},{{opacity:1,x:0,duration:0.5}},{t0 + 0.9:.3f});'
                  f'tl.fromTo("#{eid} .core",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.6)"}},{t0 + 1.3:.3f});'
                  f'tl.fromTo("#{eid} .by",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 2.2:.3f});'
                  f'tl.fromTo("#{eid} .by",{{strokeDashoffset:0}},{{strokeDashoffset:-200,duration:{max(dur - 2.2, 1):.2f},ease:"none"}},{t0 + 2.2:.3f});'
                  f'tl.fromTo("#{eid} .byl",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 2.4:.3f});')
    _in(ctx, eid, t0)


def ft_timeline(ctx, t0, dur, points, times=None):
    """navy stage, a line; each point = [year, handwritten label] gets a yellow dot, the year types in yellow above (times: each
    point on its spoken word - set by the renderer, never by a plan; else one after another)"""
    M = _m()
    n = len(points); xs = [260 + k * (1400 / max(n - 1, 1)) for k in range(n)] if n > 1 else [300]
    pts = "".join(f'<div class="pt p{k}" style="left:{x:.0f}px"><b>{M.esc(str(y))}</b><i></i><div class="ftnote rel"><div class="n0">{M.esc(lab)}</div></div></div>'
                  for k, ((y, lab), x) in enumerate(zip(points, xs)))
    eid = ctx.clip(f'{_stage("navy")}<div class="fttl"><i class="ln"></i>{pts}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ln",{{scaleX:0}},{{scaleX:1,duration:0.8,ease:"power2.out"}},{t0 + 0.1:.3f});')
    step = min(1.6, (dur - 1.2) / max(n, 1))
    for k in range(n):
        a = M._line_at(times, k, t0 + 0.5 + k * step, t0 + 0.5)
        ctx.js.append(f'tl.fromTo("#{eid} .p{k} i",{{scale:0}},{{scale:1,duration:0.3,ease:"back.out(2.5)"}},{a:.3f});'
                      f'tl.fromTo("#{eid} .p{k} b",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35}},{a + 0.1:.3f});')
        _write(ctx, eid, f".p{k} .ftnote", a + 0.4, [points[k][1]])
    _in(ctx, eid, t0)


def ft_map(ctx, t0, dur, center, span, highlight=(), places=(), ring=None, target=None, title="SIMPLIFIED · RANGES APPROXIMATE"):
    """navy sea, flat grey land, highlighted countries in violet; places [[lon, lat, "LABEL", "yellow|white"]];
    ring {"lon","lat","km","label","sub"} dashed red range ring; target {"lon","lat","label","km"} yellow circle"""
    from studio import geomap as G
    M = _m()
    key = "ftmap_" + "_".join(str(round(v, 1)) for v in (*center, span)) + "_" + "-".join(h[:6] for h in highlight)
    out = os.path.join(G.CACHE, key + ".png")
    meta = G.meta_for(tuple(center), span, W, H)
    if not os.path.exists(out):
        from PIL import Image, ImageDraw, ImageFilter
        os.makedirs(G.CACHE, exist_ok=True)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img); seen = set()
        for g in G._geo().values():
            if id(g) in seen:
                continue
            seen.add(id(g))
            for ring_ in G._rings(g):
                pts = [G.xy(meta, *p) for p in ring_]
                xs = [x for x, _ in pts]
                if max(xs) < -100 or min(xs) > W + 100 or max(abs(x) for x in xs) > W * 6:
                    continue
                d.polygon(pts, fill=(118, 124, 138, 255), outline=(150, 156, 170, 255))
        for name in highlight:
            for ring_ in G._rings(G.country_geom(name)):
                d.polygon([G.xy(meta, *p) for p in ring_], fill=(91, 79, 240, 255))
        img.save(out)
    lab = ""
    for k, p in enumerate(places):
        x, y = G.xy(meta, p[0], p[1])
        lab += f'<div class="plc l{k} {p[3] if len(p) > 3 else "white"}" style="left:{x:.0f}px;top:{y:.0f}px">{M.esc(p[2].upper())}</div>'
    svg = ""
    if ring:
        cx, cy = G.xy(meta, ring["lon"], ring["lat"]); r = ring["km"] / 111.0 * meta["kx"]
        svg += f'<circle class="rg" cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}"/>'
        lab += (f'<div class="rgl" style="left:{min(max(cx + r * 0.55, 60), W - 460):.0f}px;top:{min(max(cy - r * 0.86, 120), H - 200):.0f}px"><b>{M.esc(ring["label"].upper())}</b>'
                f'<span>{M.esc(ring.get("sub", ""))}</span></div>')
    if target:
        tx, ty = G.xy(meta, target["lon"], target["lat"]); tr = target.get("km", 900) / 111.0 * meta["kx"]
        svg += f'<circle class="tg" cx="{tx:.0f}" cy="{ty:.0f}" r="{tr:.0f}"/><circle class="tgd" cx="{tx:.0f}" cy="{ty:.0f}" r="9"/>'
        lab += f'<div class="plc tgl yellow" style="left:{tx:.0f}px;top:{ty + tr + 30:.0f}px">{M.esc(target["label"].upper())}</div>'
    eid = ctx.clip(f'{_stage("navy")}<img class="ftmapimg" src="{ctx.media(out)}"/><svg class="ftmsvg" viewBox="0 0 {W} {H}">{svg}</svg>{lab}'
                   f'<div class="ftmt">{M.esc(title.upper())}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftmapimg",{{opacity:0,scale:1.05}},{{opacity:1,scale:1,duration:0.8}},{t0:.3f});'
                  f'tl.to("#{eid} .ftmapimg,#{eid} .ftmsvg",{{scale:1.06,duration:{dur:.2f},ease:"none",transformOrigin:"50% 50%"}},{t0 + 0.8:.3f});')
    for k in range(len(places)):
        ctx.js.append(f'tl.fromTo("#{eid} .l{k}",{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2)"}},{t0 + 0.6 + k * 0.35:.3f});')
    a = t0 + 0.8 + len(places) * 0.35
    if ring:
        ctx.js.append(f'tl.fromTo("#{eid} .rg",{{scale:0,transformOrigin:"50% 50%",transformBox:"fill-box"}},{{scale:1,duration:1.0,ease:"power2.out"}},{a:.3f});'
                      f'tl.fromTo("#{eid} .rgl",{{opacity:0}},{{opacity:1,duration:0.4}},{a + 0.8:.3f});')
        a += 1.4
    if target:
        ctx.js.append(f'tl.fromTo("#{eid} .tg,#{eid} .tgd",{{scale:0,transformOrigin:"50% 50%",transformBox:"fill-box"}},{{scale:1,duration:0.6,ease:"back.out(1.6)"}},{a:.3f});'
                      f'tl.fromTo("#{eid} .tgl",{{opacity:0}},{{opacity:1,duration:0.3}},{a + 0.4:.3f});')
    _in(ctx, eid, t0)


def ft_polaroids(ctx, t0, dur, items=None, bg=None, imgs=None, captions=None):
    """blurred dark backdrop (bg or the first photo), polaroids drop in tilted with handwritten captions:
    items [[img, caption], ...]  or  imgs [img, ...] + captions [text, ...] (plans: imgs accept "media:<shot id>")"""
    M = _m()
    if not items:
        items = [[im, (captions or [""] * len(imgs))[k] if k < len(captions or []) else ""] for k, im in enumerate(imgs or [])]
    bgsrc = bg or items[0][0]
    n = len(items); w = 380
    cards = ""
    for k, (img, cap) in enumerate(items):
        x = 960 - (n * (w + 60) - 60) / 2 + k * (w + 60)
        rot = [-5, 4, -2, 6][k % 4]
        cards += (f'<div class="ftpol p{k}" style="left:{x:.0f}px;top:300px;width:{w}px;transform:rotate({rot}deg)">{_med(ctx, img, t0, dur, 13 + k)}'
                  f'<span>{M.esc(cap)}</span></div>')
    eid = ctx.clip(f'<div class="ftblur">{_med(ctx, bgsrc, t0, dur, 12)}</div><div class="ftdim"></div>{cards}', t0, dur, 10)
    step = min(1.2, (dur - 1) / max(n, 1))
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{eid} .p{k}",{{opacity:0,y:-500}},{{opacity:1,y:0,duration:0.5,ease:"back.out(1.2)"}},{t0 + 0.2 + k * step:.3f});')
    _in(ctx, eid, t0)


def ft_paper(ctx, t0, dur, lines, stamp=None, bg=None, head="FIELD FILE"):
    """a typed index card slides up (over blurred footage when bg is given); a yellow stamp slams on it"""
    M = _m()
    b = f'<div class="ftblur">{_med(ctx, bg, t0, dur, 12)}</div><div class="ftdim"></div>' if bg else _stage("dark")
    body = "".join(f'<div class="q{k}">{_type(M, ln)}</div>' for k, ln in enumerate(lines))
    st = f'<div class="ftstamp p">{M.esc(stamp)}</div>' if stamp else ""
    eid = ctx.clip(f'{b}<div class="ftpaper"><small>{M.esc(head.upper())}</small><i></i>{body}{st}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftpaper",{{y:700,rotation:-6}},{{y:0,rotation:-2,duration:0.6,ease:"power3.out"}},{t0 + 0.05:.3f});')
    a = t0 + 0.6
    for k, ln in enumerate(lines):
        ctx.js.append(_typejs(f"#{eid} .q{k} .ftl", a, 0.03)); a += len(ln) * 0.03 + 0.15
    if stamp:
        ctx.js.append(f'tl.fromTo("#{eid} .ftstamp",{{opacity:0,scale:2.4}},{{opacity:1,scale:1,duration:0.22,ease:"power4.in"}},{a + 0.2:.3f});')
    _in(ctx, eid, t0)


def ft_question(ctx, t0, dur, text, img=None):
    """dark stage, a square photo / clip left, a yellow condensed question types in on the right"""
    M = _m()
    ph = f'<div class="ftqimg">{_med(ctx, img, t0, dur, 12)}</div>' if img else '<div class="ftqimg"></div>'
    eid = ctx.clip(f'{_stage("dark")}{ph}<div class="ftqtxt">{_type(M, text.upper())}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .ftqimg",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.5}},{t0 + 0.1:.3f});'
                  + _typejs(f"#{eid} .ftqtxt .ftl", t0 + 0.5, min(0.04, (dur * 0.5) / max(len(text), 1))))
    _in(ctx, eid, t0)


def ft_stat(ctx, t0, dur, a, b, unit=""):
    """royal-blue stage: 'a → b' big white numbers (b counts up), a mono unit line under them"""
    M = _m()
    eid = ctx.clip(f'{_stage("blue")}<div class="ftstat"><b><span>{M.esc(str(a))}</span>→<span class="v">{M.esc(str(b))}</span></b><small>{M.esc(unit.upper())}</small></div>', t0, dur, 10)
    try:
        bv = float(str(b).replace(",", ""))
        ctx.js.append(f'(function(){{const e=document.querySelector("#{eid} .v");const o={{v:0}};'
                      f'tl.to(o,{{v:{bv},duration:1.0,ease:"power2.out",onUpdate:function(){{e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t0 + 0.4:.3f});}})();')
    except ValueError:
        pass
    ctx.js.append(f'tl.fromTo("#{eid} .ftstat b",{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.6)"}},{t0 + 0.15:.3f});'
                  f'tl.fromTo("#{eid} .ftstat small",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.9:.3f});')
    _in(ctx, eid, t0)


ft_stat.text_params = ("a", "b")    # its a / b are its numbers, never pictures (hf_build's / check_template's picture rule, 2026-11-15)


CSS = """
.clip.media,.ftcard video,.ftcard img,.ftblur video,.ftblur img,.ftqbg video,.ftqimg video,.ftqimg img,.ftpol video,.ftpol img{filter:__G__}
.vig{background:radial-gradient(ellipse 80% 75% at 50% 48%,transparent 45%,rgba(4,10,18,.62) 100%)!important}
.ftst{position:absolute;inset:0;overflow:hidden}
.ftst.navy{background:radial-gradient(ellipse 70% 70% at 50% 40%,#1A3A5E 0%,#10233D 55%,#08121F 100%)}
.ftst.char{background:radial-gradient(ellipse 80% 80% at 50% 40%,#22262D 0%,#14171C 60%,#0B0D10 100%)}
.ftst.blue{background:radial-gradient(ellipse 70% 70% at 50% 45%,#2B2FC8 0%,#1A1D8E 55%,#0E1050 100%)}
.ftst.dark{background:radial-gradient(ellipse 70% 70% at 50% 45%,#1B2433 0%,#0D121A 70%)}
.ftgrid{position:absolute;inset:0;background-image:linear-gradient(rgba(130,170,220,.10) 1px,transparent 1px),linear-gradient(90deg,rgba(130,170,220,.10) 1px,transparent 1px);background-size:58px 58px}
.ftw{display:inline-block;white-space:nowrap}.ftl{white-space:pre}
.ftkick{position:absolute;left:58px;top:52px;padding:8px 16px;background:rgba(10,16,26,.82);border:2px solid rgba(230,216,46,.75);font-family:'FTM';font-size:22px;letter-spacing:.24em;color:#E9EDF2}
.ftcred{position:absolute;right:52px;top:40px;font-family:'FTM';font-size:14px;letter-spacing:.24em;color:rgba(225,230,238,.55)}
.ftpunch{position:absolute;left:0;width:1920px;text-align:center;font-family:'FTC';font-size:110px;line-height:1;color:__Y__;letter-spacing:.01em;text-shadow:0 6px 30px rgba(0,0,0,.65)}
.ftnote{position:absolute;font-family:'FTH';font-size:68px;line-height:1.1;color:#F2F2EE;text-shadow:0 3px 14px rgba(0,0,0,.75);white-space:nowrap}
.ftnote.rel{position:relative}.ftnote .y{color:__Y__}
.ftblur{position:absolute;inset:-60px}.ftblur video,.ftblur img{width:100%;height:100%;object-fit:cover;filter:blur(22px) brightness(.55) saturate(.6) !important}
.ftdim{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(10,14,20,.15),rgba(5,8,12,.7))}
.ftcard{position:absolute;width:760px;height:560px;border:3px solid rgba(235,240,246,.85);box-shadow:0 30px 70px rgba(0,0,0,.65)}
.ftcard video,.ftcard img{width:100%;height:100%;object-fit:cover;display:block}
.ftchap{position:absolute;left:330px;top:250px;width:1260px;height:580px;border:2px solid rgba(220,232,245,.75)}
.ftchap .hd{position:absolute;left:40px;right:40px;top:26px;display:flex;justify-content:space-between;font-family:'FTM';font-size:20px;letter-spacing:.3em;color:rgba(220,232,245,.7)}
.ftchap b{position:absolute;left:90px;top:200px;font-family:'FTC';font-size:220px;line-height:1;color:__Y__}
.ftchap h2{position:absolute;left:390px;top:262px;width:800px;font-family:'FTC';font-weight:700;font-size:92px;line-height:.98;color:#F2F4F7}
.ftchap .rule{position:absolute;left:90px;right:90px;bottom:120px;height:2px;background:rgba(220,232,245,.6);transform-origin:0 50%}
.ftstamp{position:absolute;right:60px;bottom:40px;padding:6px 20px;border:4px solid __Y__;font-family:'FTC';font-size:64px;color:__Y__;transform:rotate(-8deg)}
.ftstamp.p{right:40px;bottom:30px;background:__Y__;color:#141414;border-color:#141414;font-size:58px}
.ftqbg{position:absolute;inset:0;opacity:.35}.ftqbg video,.ftqbg img{width:100%;height:100%;object-fit:cover}
.ftlb{position:absolute;left:0;width:1920px;height:110px;background:#07090D}.ftlb.t{top:0}.ftlb.b{bottom:0}
.ftquote{position:absolute;left:260px;top:180px;width:1400px;text-align:center}
.ftquote em{display:block;font-style:normal;font-family:'FTC';font-size:220px;line-height:.8;color:__Y__;height:150px}
.ftquote div{font-family:'FTM';font-size:46px;line-height:1.5;color:#EEF1F5;letter-spacing:.02em}.ftquote div.y{color:__Y__}
.ftquote small{display:block;margin-top:40px;font-family:'FTM';font-size:22px;letter-spacing:.3em;color:rgba(230,235,240,.6)}
.ftbig{position:absolute;left:150px;top:390px;display:flex;align-items:flex-end;white-space:nowrap}
.ftbig b{font-family:'FTC';font-size:300px;line-height:.82;color:__Y__}
.ftbig span{margin-left:40px;margin-bottom:12px;font-family:'FTC';font-size:120px;line-height:1;color:__Y__}
.ftdef{position:absolute;left:150px;top:180px;width:1500px}
.ftdef i{position:absolute;left:-40px;top:0;width:8px;height:420px;background:__Y__;transform-origin:50% 0}
.ftdef b{display:block;font-family:'FTC';font-size:96px;line-height:1;color:__Y__}
.ftdef .ftnote{margin-top:60px;font-size:60px}
.ftrng .ttl,.ftsch .ttl{position:absolute;left:80px;top:60px;font-family:'FTM';font-size:22px;letter-spacing:.3em;color:rgba(220,232,245,.75)}
.ftrng .ax{position:absolute;height:3px;background:rgba(225,235,245,.85);transform-origin:0 50%}
.ftrng .tks{position:absolute;left:0;width:1920px}.ftrng .tk{position:absolute;top:-10px;width:3px;height:22px;background:rgba(225,235,245,.85)}
.ftrng .tl{position:absolute;top:30px;transform:translateX(-50%);font-family:'FTM';font-size:22px;letter-spacing:.2em;color:rgba(225,235,245,.8);white-space:nowrap}
.ftrng .br{position:absolute;height:64px;border:2px solid rgba(230,238,246,.85);background:rgba(10,22,40,.6);font-family:'FTM';font-size:22px;letter-spacing:.18em;color:#EEF2F6;
  display:flex;align-items:center;padding-left:18px;white-space:nowrap}
.ftrng .gap{position:absolute;top:220px;height:660px;background:rgba(120,200,90,.30);border:3px dashed #8FE07A;transform-origin:50% 100%}
.ftrng .gap span{position:absolute;left:50%;top:-56px;transform:translateX(-50%);font-family:'FTC';font-size:48px;color:#B8F2A6;white-space:nowrap}
.ftrng .cv,.ftsch svg,.ftmsvg{position:absolute;left:0;top:0;width:1920px;height:1080px}
.ftrng .cv path{fill:none;stroke:#F2F4F7;stroke-width:4}
.ftsch .ol{fill:none;stroke:#E8EEF5;stroke-width:4}.ftsch .sp{fill:rgba(220,232,245,.25);stroke:#E8EEF5;stroke-width:4}
.ftsch .by{fill:none;stroke:__Y__;stroke-width:5;stroke-dasharray:22 14}
.ftsch .core{position:absolute;left:1020px;top:400px;width:520px;height:200px;border-radius:12px;background:#B7B23A;border:3px solid __Y__;display:flex;align-items:center;justify-content:center;
  font-family:'FTM';font-size:30px;letter-spacing:.3em;color:#1E2410}
.ftsch .byl{position:absolute;left:820px;top:270px;font-family:'FTM';font-size:22px;letter-spacing:.2em;color:__Y__}
.fttl .ln{position:absolute;left:200px;top:560px;width:1520px;height:3px;background:rgba(225,235,245,.8);transform-origin:0 50%}
.fttl .pt{position:absolute;top:560px}.fttl .pt b{position:absolute;left:-10px;bottom:46px;font-family:'FTC';font-size:120px;line-height:1;color:__Y__;white-space:nowrap}
.fttl .pt i{position:absolute;left:-16px;top:-15px;width:32px;height:32px;border-radius:50%;background:__Y__;box-shadow:0 0 18px rgba(230,216,46,.7)}
.fttl .pt .ftnote{position:absolute;left:-12px;top:40px;font-size:46px}
.ftmapimg{position:absolute;left:0;top:0;width:1920px;height:1080px}
.ftmsvg .rg{fill:rgba(224,65,79,.10);stroke:__R__;stroke-width:4;stroke-dasharray:16 12}
.ftmsvg .tg{fill:rgba(230,216,46,.08);stroke:__Y__;stroke-width:5}.ftmsvg .tgd{fill:__Y__}
.plc{position:absolute;transform:translate(-50%,-50%);padding:4px 14px;font-family:'FTC';font-size:36px;color:#121212;background:#F1F1EC;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,.4)}
.plc.yellow{background:__Y__}
.rgl{position:absolute}.rgl b{display:inline-block;padding:4px 14px;background:__R__;font-family:'FTC';font-size:40px;color:#fff;white-space:nowrap}
.rgl span{display:block;margin-top:4px;font-family:'FTM';font-size:18px;color:#E8ECF1;white-space:nowrap}
.ftmt{position:absolute;left:80px;top:50px;font-family:'FTM';font-size:22px;letter-spacing:.3em;color:rgba(225,235,245,.7)}
.ftpol{position:absolute;padding:16px 16px 70px;background:#F4F1E8;box-shadow:0 26px 50px rgba(0,0,0,.55)}
.ftpol video,.ftpol img{width:100%;height:300px;object-fit:cover;display:block}
.ftpol span{position:absolute;left:0;right:0;bottom:14px;text-align:center;font-family:'FTH';font-size:38px;color:#1A1A1A}
.ftpaper{position:absolute;left:420px;top:230px;width:1080px;height:560px;padding:60px 70px;background:#F6F6F2;box-shadow:0 30px 70px rgba(0,0,0,.55);transform:rotate(-2deg)}
.ftpaper small{display:block;font-family:'FTM';font-size:20px;letter-spacing:.3em;color:#5A5F68}
.ftpaper i{display:block;height:2px;margin:18px 0 34px;background:#C9CCD2}
.ftpaper div{font-family:'FTM';font-size:34px;line-height:1.7;color:#1E2228}
.ftqimg{position:absolute;left:320px;top:320px;width:440px;height:440px;background:#05070A;box-shadow:0 20px 50px rgba(0,0,0,.6)}
.ftqimg video,.ftqimg img{width:100%;height:100%;object-fit:cover}
.ftqtxt{position:absolute;left:840px;top:420px;width:820px;font-family:'FTC';font-size:76px;line-height:1.05;color:__Y__}
.ftstat{position:absolute;left:0;top:360px;width:1920px;text-align:center;color:#fff}
.ftstat b{display:block;font-family:'FTC';font-size:250px;line-height:1;letter-spacing:.02em}.ftstat b span{display:inline-block;margin:0 30px}
.ftstat small{display:block;margin-top:24px;font-family:'FTM';font-size:28px;letter-spacing:.35em;color:rgba(235,240,255,.85)}
""".replace("__Y__", YEL).replace("__R__", RED).replace("__G__", GRADE)

THEME = {"accent": YEL, "hl_h": "100%", "css": CSS,
         "faces": [("FTC", "BarlowCondensed-Bold.ttf", "700"), ("FTM", "JetBrainsMono.ttf", "100 800"), ("FTH", "IndieFlower-Regular.ttf", "400")]}


def demo(theme="flighttest"):
    """python -m studio.motion_flighttest [theme] -> projects/_motion_demo/<theme>/hf"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", theme, "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=theme)
    C = lambda f: os.path.join(ROOT, "projects", "challenge_5", "media", f)
    P = lambda f: os.path.join(ROOT, "projects", "challenge_5", "pool", f)
    t = 0.0

    def foot(src, d, start=1.0):
        nonlocal t
        b = ctx.bg(src, t, d, move="none", start=start)
        ctx.js.append(f'tl.set("#{b}",{{filter:"{GRADE}"}},{t:.3f});tl.fromTo("#{b}",{{scale:1}},{{scale:1.06,duration:{d:.2f},ease:"none"}},{t:.3f});')
        return t
    a = foot(P("nasa_takeoff.mp4"), 4.5, 6); ft_kicker(ctx, a + 0.2, 4.2, "MAY 17, 2026 · MOJAVE DESERT, CALIFORNIA"); ft_credit(ctx, a, 4.5, "FOOTAGE · NASA ARMSTRONG"); t += 4.5
    a = foot(C("sr_71_hangar_0.jpg"), 3.5); ft_punch(ctx, a + 0.4, 3.0, "EMPTY."); t += 3.5
    ft_inset(ctx, t, 5.0, P("nasa_refuel.mp4"), kicker="SR-71 BLACKBIRD · NASA 844", note=["the last one ever built"], credit="FOOTAGE · NASA DRYDEN"); t += 5.0
    a = foot(C("sr_71_blackbird_in_fligh_0.jpg"), 5.0); ft_note(ctx, a + 0.2, 4.8, ["3x the speed of sound", "for more than an hour", "at the edge of space"]); t += 5.0
    ft_chapter(ctx, t, 4.5, 2, "What we actually know", stamp="2026", channel="YOUR CHANNEL"); t += 4.5
    ft_quote(ctx, t, 6.0, ["“A wind tunnel can tell you if a design works.", "Only the sky can tell you if it survives.”"], "Flight test engineer · paraphrased",
             bg=P("lasre.mp4")); t += 6.0
    ft_bignum(ctx, t, 4.0, 25, "% chance it flies again", suffix=""); t += 4.0
    ft_define(ctx, t, 5.0, "Turbine-based combined cycle", ["a jet engine to take off and climb", "a ramjet for extreme speed"]); t += 5.0
    ft_range(ctx, t, 6.5, [["TURBOJET · MACH 0-3.1", 0, 3.1], ["RAMJET · USEFUL FROM ~MACH 3", 3.0, 5.0], ["SCRAMJET · FROM ~MACH 5", 5.0, 6.0]],
             gap=[2.5, 3.2, "THE GAP"], title="AIR-BREATHING ENGINES · SPEED RANGE · SIMPLIFIED"); t += 6.5
    ft_schematic(ctx, t, 5.5, title="J58 · NACELLE CUT-AWAY · SIMPLIFIED"); t += 5.5
    ft_timeline(ctx, t, 5.0, [["1964", "first flight"], ["1999", "last NASA flight"], ["2026", "the hangar"]]); t += 5.0
    ft_map(ctx, t, 6.0, (125, 25), 70, highlight=["China"], places=[[105, 35, "CHINA", "yellow"], [138.5, 36.5, "JAPAN"], [144.8, 13.4, "GUAM"]],
           ring={"lon": 113, "lat": 28, "km": 4000, "label": "DF-26 · ~4,000 KM", "sub": "carrier-killer range (est.)"},
           target={"lon": 150, "lat": 20, "label": "U.S. CARRIER", "km": 500}, title="WESTERN PACIFIC · SIMPLIFIED · RANGES APPROXIMATE"); t += 6.0
    ft_polaroids(ctx, t, 4.5, [[C("sr_71_cockpit_0.jpg"), "the pilots"], [C("sr_71_j58_engine_1.jpg"), "engines · heat"], [C("sr_71_nasa_844_1.jpg"), "aerodynamics"]]); t += 4.5
    ft_paper(ctx, t, 5.0, ["MIKE RELJA · FORMER SR-71 TEST ENGINEER", "ASKED BY: NASA SPECIAL PROJECTS", "\"HELP US RETURN 844 TO FLIGHT?\""], stamp="NOT THE ONLY ONE",
             bg=C("sr_71_hangar_1.jpg"), head="FILE 2 · WHO WAS CALLED"); t += 5.0
    ft_question(ctx, t, 4.5, "Why would NASA even try? What does a 59-year-old jet have?", img=C("sr_71_blackbird_dryden_r_2.jpg")); t += 4.5
    ft_stat(ctx, t, 4.0, 0, 250, "km/h · in ~2 seconds · the catapult"); t += 4.0
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[flighttest] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import sys; demo(*sys.argv[1:2])
