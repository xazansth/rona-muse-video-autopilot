"""Paper Collage - our own style (library/style_pack/collage_paper/theme.py, built-in style pack), 2026-10-18.
The LOOK of a paper-collage explainer rebuilt from scratch with our own assets: halftone / duotone cut-outs with a white sticker
edge, torn pastel paper layers (cream, salmon, navy, mustard, black with blue halftone dots), paper grain, serif headlines
(DM Serif Display + Instrument Serif italic), handwriting (Indie Flower) for marker circles, arrows, notes and tables, typewriter
documents, printed receipts, spotlight triangles and rubber stamps. Every layer drifts; marks are drawn on their word.
Textures: python library/style_pack/collage_paper/paperkit.py (tex/). Halftones of a project's photos: paperkit.halftone / torn_piece / sticker.
Templates pc_<what>(ctx, t0, dur, ...) - all times passed to a template are ABSOLUTE seconds (from words.json).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

ID = "collage_paper"
HERE = os.path.dirname(os.path.abspath(__file__))
TEXD = os.path.join(HERE, "tex")
RED = "#C8321F"
CREAM, SALMON, NAVY, MUSTARD = "#EFE6D2", "#E07A5F", "#3D4A8C", "#E8B04A"


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


_MC = {}


def _med(ctx, p):
    """copy a file into the composition once"""
    key = (ctx.hf, p)
    if key not in _MC:
        _MC[key] = ctx.media(p)
    return _MC[key]


def tex(ctx, name):
    return _med(ctx, os.path.join(TEXD, name))


def _chars(text, cls="c"):
    """one span per letter (typed / written one by one), grouped per word so lines only break between words"""
    return " ".join('<span class="wd">' + "".join(f'<span class="{cls}">{E(ch)}</span>' for ch in w) + "</span>"
                    for w in text.split(" ") if w)


def _type(sel, t, per=.035):
    return f'tl.fromTo("{sel}",{{opacity:0}},{{opacity:1,duration:.01,stagger:{per}}},{t:.3f});'


def _write(sel, t, per=.05):
    """handwriting: letters appear one after another with a tiny drop"""
    return f'tl.fromTo("{sel}",{{opacity:0,y:-6}},{{opacity:1,y:0,duration:.08,stagger:{per}}},{t:.3f});'


def _draw(sel, t, d=.4, ease="power1.inOut"):
    return f'tl.set("{sel}",{{opacity:1}},{t:.3f});tl.fromTo("{sel}",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:{d},ease:"{ease}"}},{t:.3f});'


def _drift(eid, t0, dur, items):
    """items: (cls, dx, dy, drot, dscale) - each layer floats a little for the whole scene (collage parallax). Uses xPercent /
    yPercent so it never fights the entry tweens (x / y / rotation / scale); the stage itself slowly pushes in."""
    js = f'tl.fromTo("#{eid} .stage",{{scale:1}},{{scale:1.045,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
    for cls, dx, dy, dr, ds in items:
        js += (f'tl.fromTo("#{eid} {cls}",{{xPercent:{-dx / 16:.2f},yPercent:{-dy / 16:.2f}}},'
               f'{{xPercent:{dx / 16:.2f},yPercent:{dy / 16:.2f},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return js


def _pop(sel, t, fr=None, d=.45, ease="back.out(1.7)"):
    fr = fr or "scale:.6,opacity:0,rotation:-8"
    return f'tl.fromTo("{sel}",{{{fr}}},{{scale:1,opacity:1,rotation:0,x:0,y:0,duration:{d},ease:"{ease}"}},{t:.3f});'


ENTER = {"left": "x:-1980,rotation:-4", "right": "x:1980,rotation:4", "up": "y:1150,rotation:3", "down": "y:-1150,rotation:-3"}


def _enter(eid, t0, kind):
    if not kind:
        return f'tl.fromTo("#{eid} .stage",{{opacity:0}},{{opacity:1,duration:.3}},{t0:.3f});'
    return f'tl.fromTo("#{eid} .stage",{{{ENTER[kind]}}},{{x:0,y:0,rotation:0,duration:.42,ease:"power3.out"}},{t0:.3f});'


# hand-drawn marks (viewBox 0 0 100 100, stretched; strokes keep their width)
CIRCLE = ('<svg class="mk" viewBox="0 0 100 100" preserveAspectRatio="none"><path pathLength="1" vector-effect="non-scaling-stroke" '
          'd="M58 6 C25 2 4 22 6 52 C8 84 40 97 66 92 C92 86 99 56 92 32 C86 12 62 4 36 10"/></svg>')
STRIKE = ('<svg class="mk" viewBox="0 0 100 20" preserveAspectRatio="none"><path pathLength="1" vector-effect="non-scaling-stroke" '
          'd="M0 11 C12 8 24 13 38 10 S62 7 76 11 S92 9 100 8"/></svg>')
ULINE = ('<svg class="mk" viewBox="0 0 100 20" preserveAspectRatio="none"><path pathLength="1" vector-effect="non-scaling-stroke" '
         'd="M0 13 C20 8 45 10 70 9 S92 10 100 6"/></svg>')


def arrow(d, cls="arw"):
    """hand-drawn arrow along a cubic path d ("M x y C x1 y1 x2 y2 x y", 0 0 400 300 box) with a head drawn at the end"""
    import math
    n = [float(v) for v in d.replace("M", " ").replace("C", " ").replace(",", " ").split()]
    (cx, cy), (ex, ey) = n[-4:-2], n[-2:]
    a = math.atan2(ey - cy, ex - cx)
    p = lambda s: (ex - 34 * math.cos(a + s), ey - 34 * math.sin(a + s))
    (ax, ay), (bx, by) = p(.5), p(-.5)
    return (f'<svg class="{cls}" viewBox="0 0 400 300"><path class="ab" pathLength="1" d="{d}"/>'
            f'<path class="ah" pathLength="1" d="M{ax:.0f} {ay:.0f} L{ex:.0f} {ey:.0f} L{bx:.0f} {by:.0f}"/></svg>')


PLANE = ('<svg viewBox="0 0 200 120"><g fill="#17161a" stroke="#f3ecdc" stroke-width="4" stroke-linejoin="round">'
         '<path d="M86 6 L108 6 L116 54 L116 66 L108 114 L86 114 L94 66 L94 54 Z"/>'
         '<path d="M160 36 L176 36 L182 58 L182 62 L176 84 L160 84 L166 62 L166 58 Z"/>'
         '<path d="M18 60 C18 52 30 50 60 51 L182 56 L186 60 L182 64 L60 69 C30 70 18 68 18 60 Z"/></g>'
         '<circle cx="101" cy="24" r="8" fill="#C8321F"/><circle cx="101" cy="96" r="8" fill="#C8321F"/>'
         '<rect x="10" y="44" width="5" height="32" rx="2" fill="#17161a"/></svg>')


def _bg(ctx, name):
    return f'<img class="bgp" src="{tex(ctx, name)}"/>'


def _close(ctx, eid, t_end, fade=0):
    if fade:
        ctx.js.append(f'tl.to("#{eid} .stage",{{opacity:0,duration:{fade}}},{t_end - fade:.3f});')


# ------------------------------------------------------------------ 1 CALENDAR: torn calendar page, marker circle on the day
def pc_calendar(ctx, t0, dur, month, year, first_dow, days, day, day_at, year_at, note="", note_at=None, tag="", enter=None):
    """a torn calendar sheet drops onto dark paper between navy / mustard-dot / salmon scraps; the days print in, the `day` is
    circled in red marker on day_at, the year pops on year_at, a handwritten note + arrow and a mustard time tag join"""
    cells = "".join(f'<b class="d{k}" style="left:{((first_dow + k - 1) % 7) * 111}px;top:{((first_dow + k - 1) // 7) * 104}px">{k}</b>'
                    for k in range(1, days + 1))
    idx = first_dow + day - 1
    cx, cy = 60 + (idx % 7) * 111, 280 + (idx // 7) * 104
    rings = "".join(f'<i style="left:{70 + k * 66}px"></i>' for k in range(12))
    eid = ctx.clip(f'<div class="pc pccal"><div class="stage">{_bg(ctx, "bg_dark.jpg")}'
                   f'<img class="p1" src="{tex(ctx, "t_navy.png")}"/><img class="p2" src="{tex(ctx, "t_mustard_dots.png")}"/>'
                   f'<img class="p3" src="{tex(ctx, "t_salmon_tall.png")}"/>'
                   f'<div class="sheet" style="background-image:url({tex(ctx, "bg_cream.jpg")})"><div class="rg">{rings}</div>'
                   f'<h1>{E(month)}</h1><h2>{E(year)}</h2>'
                   f'<div class="dw">{"".join(f"<s>{x}</s>" for x in "SMTWTFS")}</div><div class="days">{cells}</div>'
                   f'<div class="cir" style="left:{cx - 22}px;top:{cy - 18}px">{CIRCLE}</div></div>'
                   f'<img class="tp tp1" src="{tex(ctx, "tape.png")}"/><img class="tp tp2" src="{tex(ctx, "tape.png")}"/>'
                   f'<div class="tag" style="background-image:url({tex(ctx, "t_mustard.png")})">{_chars(tag)}</div>'
                   f'<div class="note">{_chars(note, "h")}</div>{arrow("M40 260 C120 250 230 170 330 70")}'
                   f'</div><i class="vig"></i></div>', t0, dur, 12)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".p1", 40, 20, 2, .03), (".p2", -50, -20, -2, .04), (".p3", 30, 40, 3, .02), (".sheet", 0, -24, 1, .05),
                                  (".tag", 20, -10, -2, 0), (".note", -10, -14, 1, 0)])
          + f'tl.fromTo("#{eid} .sheet",{{y:-140,rotation:-9,opacity:0}},{{y:0,rotation:-2.5,opacity:1,duration:.55,ease:"power3.out"}},{t0 + .05:.3f});'
          + f'tl.fromTo("#{eid} .tp",{{opacity:0,scale:1.4}},{{opacity:.95,scale:1,duration:.2,stagger:.1}},{t0 + .5:.3f});'
          + f'tl.fromTo("#{eid} .days b",{{opacity:0,y:8}},{{opacity:1,y:0,duration:.12,stagger:.012}},{t0 + .25:.3f});'
          + _draw(f"#{eid} .cir path", day_at, .5)
          + f'tl.to("#{eid} .d{day}",{{color:"{RED}",scale:1.18,duration:.25}},{day_at + .1:.3f});'
          + f'tl.fromTo("#{eid} h2",{{scale:.4,opacity:0,rotation:-10}},{{scale:1,opacity:1,rotation:0,duration:.4,ease:"back.out(2)"}},{year_at:.3f});'
          + _pop(f"#{eid} .tag", year_at + .15, "scale:1.5,opacity:0,rotation:12", .3, "power4.in") + _type(f"#{eid} .tag .c", year_at + .4, .03))
    if note:
        na = note_at if note_at is not None else day_at + .35
        js += _write(f"#{eid} .note .h", na, .04) + _draw(f"#{eid} .arw .ab", na + .2, .45) + _draw(f"#{eid} .arw .ah", na + .6, .15)
    ctx.js.append(js)


# ------------------------------------------------------------------ 2 HEADLINE: halftone photo + newsprint clipping + planes
def pc_headline(ctx, t0, dur, photo, head, head_at, deck, label="", label_at=None, planes_at=None, mast="EXTRA", enter="right"):
    """a torn halftone photo on a big salmon sheet; a typeset newsprint clipping slides in and its HEAD slams on head_at;
    the deck words get a mustard highlighter on their own words (deck: [(word, at)]); a handwritten label + arrow points at the
    photo; black cut-paper planes sweep over the collage on planes_at"""
    dk = " ".join(f'<span class="hw w{k}"><i></i>{E(w)}</span>' for k, (w, _) in enumerate(deck))
    planes = "".join(f'<div class="pl pl{k}">{PLANE}</div>' for k in range(3))
    eid = ctx.clip(f'<div class="pc pchead"><div class="stage">{_bg(ctx, "bg_dark.jpg")}'
                   f'<img class="sal" src="{tex(ctx, "t_salmon_big.png")}"/><img class="sky" src="{tex(ctx, "t_sky.png")}"/>'
                   f'<img class="nv" src="{tex(ctx, "t_navy_dots.png")}"/>'
                   f'<img class="ph" src="{_med(ctx, photo)}"/>'
                   f'<div class="clip_" style="background-image:url({tex(ctx, "t_cream.png")})"><div class="ms">{E(mast)}</div>'
                   f'<h1>{E(head)}</h1><div class="dk">{dk}</div><div class="cols"><i></i><i></i><i></i></div></div>'
                   f'<img class="tp tp1" src="{tex(ctx, "tape.png")}"/>'
                   f'<div class="lab">{_chars(label, "h")}</div>{arrow("M60 250 C90 170 150 110 300 60")}{planes}'
                   f'</div><i class="vig"></i></div>', t0, dur, 13)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".sal", -30, 10, -1, .03), (".sky", 30, 20, 3, 0), (".nv", -20, -30, -2, .02), (".ph", 30, -16, 1.5, .06),
                                  (".clip_", -26, 14, -1, .04), (".lab", 10, -10, 1, 0)])
          + f'tl.fromTo("#{eid} .ph",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.35,ease:"power3.out"}},{t0 + .05:.3f});'
          + f'tl.fromTo("#{eid} .clip_",{{x:900,rotation:14}},{{x:0,rotation:0,duration:.38,ease:"power3.out"}},{head_at - .25:.3f});'
          + f'tl.fromTo("#{eid} h1",{{scale:2.4,opacity:0}},{{scale:1,opacity:1,duration:.2,ease:"power4.in"}},{head_at:.3f});'
          + f'tl.fromTo("#{eid} .stage",{{x:0}},{{x:10,duration:.04,repeat:5,yoyo:true}},{head_at + .2:.3f});'
          + f'tl.fromTo("#{eid} .tp1",{{opacity:0}},{{opacity:.95,duration:.15}},{head_at + .2:.3f});'
          + f'tl.fromTo("#{eid} .dk .hw",{{opacity:0}},{{opacity:1,duration:.15,stagger:.05}},{head_at + .15:.3f});')
    for k, (_, at) in enumerate(deck):
        js += f'tl.fromTo("#{eid} .w{k} i",{{scaleX:0}},{{scaleX:1,duration:.22,ease:"power2.out"}},{at:.3f});'
    if label:
        la = label_at if label_at is not None else head_at + .8
        js += _write(f"#{eid} .lab .h", la, .05) + _draw(f"#{eid} .arw .ab", la + .15, .4) + _draw(f"#{eid} .arw .ah", la + .5, .12)
    if planes_at is not None:
        for k in range(3):
            js += (f'tl.fromTo("#{eid} .pl{k}",{{x:0,y:0,opacity:1}},{{x:-2700,y:{220 + k * 60},duration:{1.35 + k * .12:.2f},ease:"none"}},'
                   f'{planes_at - .35 + k * .14:.3f});')
    ctx.js.append(js)


# ------------------------------------------------------------------ 3 SPOTLIGHT: halftone cut-out in a warm triangle + sticky note
def pc_spotlight(ctx, t0, dur, cut, kicker, kicker_at, name, name_at, dateline="", note="", note_at=None, tag="", tag_at=None, enter="up"):
    """black paper with blue halftone dots, a warm spotlight triangle; the white-edged halftone cut-out rises into it on name_at;
    serif kicker + name on the left, a mustard sticky note slaps on note_at, a salmon label + arrow on tag_at"""
    eid = ctx.clip(f'<div class="pc pcspot"><div class="stage">{_bg(ctx, "bg_dots.jpg")}'
                   f'<svg class="beam" viewBox="0 0 1920 1080" preserveAspectRatio="none"><defs><linearGradient id="bm{t0:.0f}" x1="0" y1="0" x2="0" y2="1">'
                   f'<stop offset="0" stop-color="#FFE3AE" stop-opacity=".95"/><stop offset="1" stop-color="#F6C77E" stop-opacity=".35"/></linearGradient></defs>'
                   f'<polygon points="1130,-10 1250,-10 1720,1090 640,1090" fill="url(#bm{t0:.0f})"/></svg><i class="pool"></i>'
                   f'<img class="strip" src="{tex(ctx, "t_navy_strip.png")}"/>'
                   f'<img class="cut" src="{_med(ctx, cut)}"/>'
                   f'<div class="dl">{_chars(dateline)}</div>'
                   f'<img class="hl" src="{tex(ctx, "t_strip_salmon.png")}"/>'
                   f'<div class="kk">{E(kicker)}</div><div class="nm">{E(name)}</div>'
                   f'<div class="sticky"><img class="tp" src="{tex(ctx, "tape.png")}"/><p>{_chars(note, "h")}</p></div>'
                   f'<div class="lbl">{_chars(tag)}</div>{arrow("M30 200 C110 250 220 250 360 170")}'
                   f'</div><i class="vig"></i></div>', t0, dur, 12)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".bgp", -30, 0, 0, .05), (".beam", 20, 0, 0, .03), (".cut", -20, -14, 0, .05), (".strip", 30, 0, -1, 0),
                                  (".sticky", -12, 16, 3, 0), (".kk,.nm", 16, 0, 0, 0), (".hl", 24, 0, 0, 0)])
          + f'tl.fromTo("#{eid} .beam,#{eid} .pool",{{opacity:0}},{{opacity:1,duration:.5}},{t0 + .1:.3f});'
          + f'tl.fromTo("#{eid} .beam",{{scaleX:.6}},{{scaleX:1,transformOrigin:"62% 0%",duration:.7,ease:"power2.out"}},{t0 + .1:.3f});'
          + _type(f"#{eid} .dl .c", t0 + .15, .02)
          + f'tl.fromTo("#{eid} .kk",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.45,ease:"power3.out"}},{kicker_at:.3f});'
          + f'tl.fromTo("#{eid} .cut",{{y:420,opacity:0}},{{y:0,opacity:1,duration:.9,ease:"power3.out"}},{min(name_at - .35, kicker_at + .25):.3f});'
          + f'tl.fromTo("#{eid} .hl",{{scaleX:0}},{{scaleX:1,transformOrigin:"0% 50%",duration:.35,ease:"power2.out"}},{name_at - .1:.3f});'
          + f'tl.fromTo("#{eid} .nm",{{opacity:0,y:60,rotation:-3}},{{opacity:1,y:0,rotation:0,duration:.45,ease:"back.out(1.6)"}},{name_at:.3f});')
    if note:
        js += _pop(f"#{eid} .sticky", note_at, "scale:1.6,opacity:0,rotation:24", .32, "power4.in") + _write(f"#{eid} .sticky .h", note_at + .25, .035)
    if tag:
        js += (_pop(f"#{eid} .lbl", tag_at, "x:-300,opacity:0,rotation:-8", .35, "power3.out") + _type(f"#{eid} .lbl .c", tag_at + .1, .02)
               + _draw(f"#{eid} .arw .ab", tag_at + .3, .4) + _draw(f"#{eid} .arw .ah", tag_at + .65, .12))
    ctx.js.append(js)


# ------------------------------------------------------------------ 4 DRAFT: typed sentence on notebook paper, red pencil + ink word
def pc_draft(ctx, t0, dur, header, header_at, lines, strike, strike_at, ink, ink_at, circle_at, backing=None, date="", enter="left"):
    """lined notebook paper on cream between torn scraps (and a halftone scan of the real draft); `header` handwritten; the sentence
    types word by word (lines: [[(word, at), ...], ...]); the words in `strike` (indexes into the flat word list) are crossed
    out in red pencil on strike_at, `ink` is handwritten above them, circled on circle_at while the camera pushes in"""
    flat, html_lines, k = [], [], 0
    sk = set(strike)
    for ln in lines:
        parts, buf = [], []
        for w, at in ln:
            span = f'<span class="w w{k}">{_chars(w)}</span>'
            if k in sk:
                buf.append(span)
            else:
                if buf:
                    parts.append(f'<span class="sk">{" ".join(buf)}{STRIKE}<b class="ink">{_chars(ink, "h")}<i class="ic">{CIRCLE}</i></b></span>'); buf = []
                parts.append(span)
            flat.append((w, at)); k += 1
        if buf:
            parts.append(f'<span class="sk">{" ".join(buf)}{STRIKE}<b class="ink">{_chars(ink, "h")}<i class="ic">{CIRCLE}</i></b></span>')
        html_lines.append(f'<p>{" ".join(parts)}</p>')
    back = f'<img class="bk" src="{_med(ctx, backing)}"/>' if backing else ""
    eid = ctx.clip(f'<div class="pc pcdraft"><div class="stage">{_bg(ctx, "bg_cream.jpg")}'
                   f'<img class="p1" src="{tex(ctx, "t_navy_dots.png")}"/><img class="p2" src="{tex(ctx, "t_salmon.png")}"/>'
                   f'<img class="p3" src="{tex(ctx, "t_strip_mustard.png")}"/>{back}'
                   f'<div class="cam"><div class="nb"><i class="mg"></i><i class="ho h1"></i><i class="ho h2"></i><i class="ho h3"></i>'
                   f'<div class="hd">{_chars(header, "h")}</div><div class="dt">{_chars(date, "h")}</div>'
                   f'<div class="tx">{"".join(html_lines)}</div></div>'
                   f'<svg class="clipx" viewBox="0 0 60 160"><path d="M20 150 L20 30 C20 10 46 10 46 30 L46 130 C46 142 32 142 32 130 L32 40"/></svg></div>'
                   f'</div><i class="vig"></i></div>', t0, dur, 12)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".p1", 40, -20, 3, .03), (".p2", -30, 20, -2, .02), (".p3", 40, 0, -1, 0), (".bk", -24, 10, -2, .04)])
          + f'tl.fromTo("#{eid} .cam",{{scale:1,x:0,y:0}},{{scale:1.04,x:-10,y:-6,duration:{circle_at - t0:.2f},ease:"none"}},{t0:.3f});'
          + _write(f"#{eid} .hd .h", header_at, .06) + _write(f"#{eid} .dt .h", header_at + .4, .03))
    for k, (w, at) in enumerate(flat):
        js += _type(f"#{eid} .w{k} .c", at, min(.04, .3 / max(len(w), 1)))
    js += (_draw(f"#{eid} .sk > .mk path", strike_at, .4)
           + f'tl.to("#{eid} .sk .w .c",{{color:"#8b8378",duration:.3}},{strike_at:.3f});'
           + _write(f"#{eid} .ink .h", ink_at, .07)
           + _draw(f"#{eid} .ic path", circle_at, .45)
           + f'tl.to("#{eid} .cam",{{scale:1.28,x:-300,y:-20,duration:{max(t0 + dur - circle_at, .4):.2f},ease:"power2.inOut"}},{circle_at:.3f});'
           + f'tl.fromTo("#{eid} .ink",{{scale:1}},{{scale:1.14,duration:.25,ease:"back.out(3)"}},{circle_at:.3f});')
    ctx.js.append(js)


# ------------------------------------------------------------------ 5 RECEIPT: a receipt prints the cost line by line
def pc_receipt(ctx, t0, dur, title, meta, rows, total_label, total, total_at, circle_at, photo=None, caption="", stamp_row=None,
               stamp_at=None, side="", side_at=None, enter="right"):
    """a paper receipt with a zig-zag torn edge rises on dark paper and prints its rows on the voice (rows: [(label, value, at)]);
    TOTAL counts up on total_at and gets a red marker circle on circle_at; a rubber stamp on a row, a torn halftone photo with a
    handwritten caption and a mustard side note"""
    rs = "".join(f'<div class="r r{k}"><span>{_chars(lab)}</span><i></i><b>{E(val)}</b>'
                 + (f'<img class="st" src="{tex(ctx, "stamp_sunk.png")}"/>' if k == stamp_row else "") + '</div>'
                 for k, (lab, val, _) in enumerate(rows))
    ph = f'<img class="ph" src="{_med(ctx, photo)}"/><img class="tp" src="{tex(ctx, "tape.png")}"/>' if photo else ""
    eid = ctx.clip(f'<div class="pc pcrec"><div class="stage">{_bg(ctx, "bg_dark.jpg")}'
                   f'<img class="p1" src="{tex(ctx, "t_salmon_tall.png")}"/><img class="p2" src="{tex(ctx, "t_black_dots.png")}"/>'
                   f'<img class="p3" src="{tex(ctx, "t_sky.png")}"/>{ph}<div class="cap">{_chars(caption, "h")}</div>'
                   f'<div class="rc"><h1>{E(title)}</h1><div class="mt">{"".join(f"<p>{_chars(m)}</p>" for m in meta)}</div>'
                   f'<div class="rows">{rs}</div><div class="tot"><span>{E(total_label)}</span><b>0</b><div class="cir">{CIRCLE}</div></div>'
                   f'<div class="bar"></div><div class="zz"></div></div>'
                   f'<div class="side" style="background-image:url({tex(ctx, "t_mustard.png")})"><p>{_chars(side, "h")}</p></div>'
                   f'</div><i class="vig"></i></div>', t0, dur, 12)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".p1", 30, -20, 2, .02), (".p2", -40, 20, -2, .03), (".p3", 20, 30, 3, 0), (".ph", 26, -10, 2, .04),
                                  (".rc", 0, -30, .8, .03), (".side", -16, 10, -2, 0), (".cap", 10, -6, 0, 0)])
          + f'tl.fromTo("#{eid} .rc",{{y:900,rotation:6}},{{y:0,rotation:1.5,duration:.6,ease:"power3.out"}},{t0 + .05:.3f});'
          + _type(f"#{eid} .mt .c", t0 + .3, .008)
          + (f'tl.fromTo("#{eid} .ph",{{x:-600,rotation:-20,opacity:0}},{{x:0,rotation:0,opacity:1,duration:.5,ease:"power3.out"}},{t0 + .2:.3f});'
             f'tl.fromTo("#{eid} .tp",{{opacity:0}},{{opacity:.95,duration:.15}},{t0 + .6:.3f});' if photo else "")
          + _write(f"#{eid} .cap .h", t0 + .7, .05))
    for k, (lab, _, at) in enumerate(rows):
        js += (_type(f"#{eid} .r{k} span .c", at, .018)
               + f'tl.fromTo("#{eid} .r{k} i",{{scaleX:0}},{{scaleX:1,transformOrigin:"0% 50%",duration:.25}},{at + .15:.3f});'
               f'tl.fromTo("#{eid} .r{k} b",{{opacity:0,x:20}},{{opacity:1,x:0,duration:.2}},{at + .3:.3f});')
    if stamp_row is not None:
        js += f'tl.fromTo("#{eid} .st",{{scale:2.6,opacity:0,rotation:-30}},{{scale:1,opacity:.95,rotation:-12,duration:.2,ease:"power4.in"}},{stamp_at:.3f});'
    js += (f'tl.fromTo("#{eid} .tot",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.25}},{total_at - .15:.3f});'
           f'(function(){{const e=document.querySelector("#{eid} .tot b");const o={{v:0}};tl.to(o,{{v:{int(total)},duration:.9,ease:"power2.out",'
           f'onUpdate:function(){{e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{total_at:.3f});}})();'
           + _draw(f"#{eid} .tot .cir path", circle_at, .45)
           + f'tl.fromTo("#{eid} .bar",{{opacity:0}},{{opacity:1,duration:.2}},{total_at + .3:.3f});')
    if side:
        sa = side_at if side_at is not None else total_at + .4
        js += _pop(f"#{eid} .side", sa, "scale:1.4,opacity:0,rotation:16", .3, "power4.in") + _write(f"#{eid} .side .h", sa + .2, .035)
    ctx.js.append(js)


# ------------------------------------------------------------------ 6 STAMP DOC: the real document, a handwritten tally, a rubber stamp
def pc_stamp_doc(ctx, t0, dur, doc, kicker, kicker_at, table_head, table_rows, table_at, stamp, stamp_at, enter="down"):
    """the torn document scan on cream between navy and salmon scraps; a typed kicker with a mustard highlight; a handwritten
    table on lined paper draws its rules and rows (table_rows: [(a, b, c)]); a distressed red rubber stamp thumps on stamp_at"""
    th = "".join(f'<span class="c{k}">{_chars(x, "h")}</span>' for k, x in enumerate(table_head))
    trs = "".join(f'<div class="tr t{j}">' + "".join(f'<span class="c{k}">{_chars(x, "h")}</span>' for k, x in enumerate(r)) + "</div>"
                  for j, r in enumerate(table_rows))
    eid = ctx.clip(f'<div class="pc pcdoc"><div class="stage">{_bg(ctx, "bg_cream.jpg")}'
                   f'<img class="p1" src="{tex(ctx, "t_navy.png")}"/><img class="p2" src="{tex(ctx, "t_salmon.png")}"/>'
                   f'<img class="p3" src="{tex(ctx, "t_mustard_dots.png")}"/>'
                   f'<div class="dc"><img class="doc" src="{_med(ctx, doc)}"/><img class="stp" src="{tex(ctx, stamp)}"/></div>'
                   f'<div class="kk"><i></i>{_chars(kicker)}</div>'
                   f'<div class="tb"><div class="th">{th}</div>{trs}<svg class="gr" viewBox="0 0 700 330" preserveAspectRatio="none">'
                   f'<path pathLength="1" d="M10 80 C200 76 450 84 690 78"/><path pathLength="1" d="M300 12 C302 120 298 220 302 320"/>'
                   f'<path pathLength="1" d="M500 14 C498 130 503 230 499 322"/></svg></div>'
                   f'<img class="tp" src="{tex(ctx, "tape.png")}"/>'
                   f'</div><i class="vig"></i></div>', t0, dur, 13)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".p1", 40, -20, 2, .03), (".p2", -30, 20, -3, .02), (".p3", 20, -20, 2, 0), (".dc", 20, -16, 1.5, .05),
                                  (".tb", -20, 10, -1, .03), (".kk", 14, 0, 0, 0)])
          + f'tl.fromTo("#{eid} .kk i",{{scaleX:0}},{{scaleX:1,transformOrigin:"0% 50%",duration:.3}},{kicker_at:.3f});'
          + _type(f"#{eid} .kk .c", kicker_at, .03)
          + f'tl.fromTo("#{eid} .tb",{{x:500,opacity:0,rotation:10}},{{x:0,opacity:1,rotation:0,duration:.4,ease:"power3.out"}},{table_at - .35:.3f});'
          + f'tl.fromTo("#{eid} .tp",{{opacity:0}},{{opacity:.9,duration:.15}},{table_at:.3f});'
          + _draw(f"#{eid} .gr path", table_at - .1, .3)
          + _write(f"#{eid} .th .h", table_at - .05, .015))
    for j in range(len(table_rows)):
        js += _write(f"#{eid} .t{j} .h", table_at + .25 + j * .4, .03)
    js += (f'tl.fromTo("#{eid} .stp",{{scale:2.8,opacity:0,rotation:-34}},{{scale:1,opacity:.94,rotation:-14,duration:.2,ease:"power4.in"}},{stamp_at:.3f});'
           f'tl.fromTo("#{eid} .dc",{{scale:1}},{{scale:.97,duration:.07,yoyo:true,repeat:1}},{stamp_at + .2:.3f});'
           f'tl.fromTo("#{eid} .stage",{{y:0}},{{y:8,duration:.04,repeat:5,yoyo:true}},{stamp_at + .2:.3f});')
    ctx.js.append(js)


# ------------------------------------------------------------------ 7 CLOSE: cream page, serif statement, marker underline, halftone photo
def pc_close(ctx, t0, dur, photo, kicker, line1, line1_at, line2, line2_at, ul_at, note="", note_at=None, enter="left", fade=.6):
    """closing cream page: a torn duotone photo taped on the right over salmon / mustard / sky scraps; serif line1 rises,
    italic line2 follows word by word, the last words get a red marker underline; a handwritten note + arrow to the photo"""
    w2 = line2.split(" ")
    br = max(1, len(w2) - 3)                       # last three words on their own line, underlined
    l2 = (" ".join(f'<span class="v">{E(w)}</span>' for w in w2[:br]) + '<br><span class="uw">'
          + " ".join(f'<span class="v">{E(w)}</span>' for w in w2[br:]) + f'<span class="ul">{ULINE}</span></span>')
    eid = ctx.clip(f'<div class="pc pcclose"><div class="stage">{_bg(ctx, "bg_cream.jpg")}'
                   f'<img class="p1" src="{tex(ctx, "t_salmon_tall.png")}"/><img class="p2" src="{tex(ctx, "t_strip_mustard.png")}"/>'
                   f'<img class="p3" src="{tex(ctx, "t_sky.png")}"/><img class="p4" src="{tex(ctx, "t_navy_dots.png")}"/>'
                   f'<img class="ph" src="{_med(ctx, photo)}"/><img class="tp" src="{tex(ctx, "tape.png")}"/>'
                   f'<div class="kk">{_chars(kicker)}</div><h1>{E(line1)}</h1><h2>{l2}</h2>'
                   f'<div class="note">{_chars(note, "h")}</div>{arrow("M20 220 C120 240 250 200 360 100")}'
                   f'</div><i class="vig"></i></div>', t0, dur, 14)
    js = (_enter(eid, t0, enter)
          + _drift(eid, t0, dur, [(".p1", -30, 20, 2, .03), (".p2", 40, 0, -1, 0), (".p3", 20, 30, 4, 0), (".p4", -30, -20, -2, .02),
                                  (".ph", -20, -16, 1.5, .05), (".tp", -20, -16, 1.5, 0), ("h1,h2,.kk", 20, 0, 0, .02)])
          + f'tl.fromTo("#{eid} .ph",{{x:500,rotation:12,opacity:0}},{{x:0,rotation:0,opacity:1,duration:.55,ease:"power3.out"}},{t0 + .05:.3f});'
          + f'tl.fromTo("#{eid} .tp",{{opacity:0}},{{opacity:.95,duration:.15}},{t0 + .5:.3f});'
          + _type(f"#{eid} .kk .c", t0 + .15, .02)
          + f'tl.fromTo("#{eid} h1",{{y:60,opacity:0}},{{y:0,opacity:1,duration:.5,ease:"power3.out"}},{line1_at:.3f});')
    per = max(.08, (ul_at - line2_at) / max(len(w2) - 1, 1))
    js += f'tl.fromTo("#{eid} .v",{{y:40,opacity:0}},{{y:0,opacity:1,duration:.35,stagger:{per:.3f},ease:"power3.out"}},{line2_at:.3f});'
    js += _draw(f"#{eid} .ul path", ul_at + .1, .5)
    if note:
        na = note_at if note_at is not None else ul_at + .5
        js += _write(f"#{eid} .note .h", na, .04) + _draw(f"#{eid} .arw .ab", na + .2, .4) + _draw(f"#{eid} .arw .ah", na + .55, .12)
    ctx.js.append(js)
    _close(ctx, eid, t0 + dur, fade)


# ------------------------------------------------------------------ grain + paper vignette over everything
def pc_grain(ctx, total):
    eid = ctx.clip(f'<div class="pcgrain"><img src="{tex(ctx, "grain.png")}"/></div>', 0, total, 90)
    ctx.js.append(f'tl.fromTo("#{eid} img",{{x:0,y:0}},{{x:-40,y:-30,duration:.25,repeat:{int(total / .25)},yoyo:true,ease:"steps(3)"}},0);')


TEMPLATES = [pc_calendar, pc_headline, pc_spotlight, pc_draft, pc_receipt, pc_stamp_doc, pc_close]

CSS = r"""
.pc{position:absolute;inset:0;overflow:hidden;background:#141312}
.pc .stage{position:absolute;inset:0;overflow:hidden;background:#1a1817}
.pc .bgp{position:absolute;left:-3%;top:-3%;width:106%;height:106%;object-fit:cover}
.pc .vig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 48%,transparent 55%,rgba(20,14,8,.42));z-index:40}
.pc img,.pc div,.pc svg,.pc h1,.pc h2{position:absolute}
.pc .c,.pc .h{display:inline-block}.pc .wd{display:inline-block;white-space:nowrap}
.pc .tp{width:230px;z-index:30}
.pc .mk{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.pc .mk path{fill:none;stroke:#C8321F;stroke-width:7;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0}
.pc .arw{width:400px;height:300px;overflow:visible;z-index:25}
.pc .arw path{fill:none;stroke:#1d1b1a;stroke-width:6;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0}
.pcgrain{position:absolute;inset:0;overflow:hidden;pointer-events:none}
.pcgrain img{position:absolute;left:-40px;top:-40px;width:2000px;height:1160px;opacity:.55}
/* 1 calendar */
.pccal .p1{left:-160px;top:-120px;width:900px;transform:rotate(8deg)}
.pccal .p2{left:1260px;top:640px;width:760px;transform:rotate(-6deg)}
.pccal .p3{left:1440px;top:-260px;width:520px;transform:rotate(16deg)}
.pccal .sheet{left:520px;top:110px;width:900px;height:860px;background-size:cover;box-shadow:0 30px 70px rgba(0,0,0,.55);transform:rotate(-2.5deg)}
.pccal .rg i{position:absolute;top:18px;width:26px;height:26px;border-radius:50%;background:#1a1817;box-shadow:inset 0 3px 4px rgba(0,0,0,.6)}
.pccal h1{left:60px;top:66px;margin:0;font-family:'DMSerif';font-weight:400;font-size:118px;line-height:1;color:#1b1a1d;letter-spacing:.01em}
.pccal h2{right:56px;top:58px;margin:0;font-family:'ISerif';font-weight:400;font-size:132px;line-height:1;color:#C8321F}
.pccal .dw{left:60px;top:220px;width:777px;display:flex}
.pccal .dw s{flex:1;text-align:center;text-decoration:none;font-family:'CourierP';font-weight:700;font-size:30px;color:#7c6f5f}
.pccal .days{left:60px;top:280px;width:777px;height:530px}
.pccal .days b{position:absolute;width:111px;height:96px;text-align:center;font-family:'DMSerif';font-weight:400;font-size:60px;line-height:96px;color:#25232a;border-top:2px solid rgba(60,50,40,.18)}
.pccal .cir{width:155px;height:132px;z-index:3}
.pccal .tp1{left:470px;top:84px;transform:rotate(-24deg)}.pccal .tp2{left:1260px;top:90px;transform:rotate(18deg)}
.pccal .tag{left:90px;top:250px;width:380px;height:190px;background-size:100% 100%;transform:rotate(-8deg);font-family:'CourierP';font-weight:700;font-size:44px;color:#1b1a1d;display:flex;align-items:center;justify-content:center;padding-bottom:6px;box-sizing:border-box}
.pccal .note{left:70px;top:620px;width:420px;font-family:'IndieF';font-size:70px;line-height:1.05;color:#F3ECDC;transform:rotate(-6deg)}
.pccal .arw{left:300px;top:390px}.pccal .arw path{stroke:#F3ECDC}
/* 2 headline */
.pchead .sal{left:-80px;top:20px;width:1640px;transform:rotate(-2deg)}
.pchead .sky{left:1500px;top:-90px;width:560px;transform:rotate(10deg)}
.pchead .nv{left:1330px;top:760px;width:700px;transform:rotate(-7deg)}
.pchead .ph{left:30px;top:70px;width:1080px;transform:rotate(-3deg)}
.pchead .clip_{left:1020px;top:190px;width:860px;height:800px;background-size:100% 100%;transform:rotate(3deg);z-index:5}
.pchead .clip_ .ms{position:absolute;left:90px;right:90px;top:90px;padding-bottom:10px;border-bottom:3px double #2a2724;font-family:'CourierP';font-weight:700;font-size:24px;letter-spacing:.18em;color:#2a2724;text-align:center}
.pchead .clip_ h1{position:absolute;left:0;right:0;top:140px;margin:0;text-align:center;font-family:'DMSerif';font-weight:400;font-size:250px;line-height:1;color:#141312}
.pchead .clip_ .dk{position:absolute;left:90px;right:90px;top:410px;text-align:center;font-family:'Anton';font-size:60px;line-height:1.18;color:#141312;text-transform:uppercase}
.pchead .hw{position:relative;display:inline-block;z-index:0;padding:0 6px}
.pchead .hw i{position:absolute;left:0;right:0;top:18%;bottom:6%;background:#E8B04A;z-index:-1;transform-origin:0 50%;transform:scaleX(0);opacity:.95}
.pchead .cols{position:absolute;left:90px;right:90px;top:590px;height:140px;display:flex;gap:26px}
.pchead .cols i{position:relative;flex:1;background:repeating-linear-gradient(#8f877b 0 6px,transparent 6px 17px);opacity:.55}
.pchead .tp1{left:1300px;top:170px;transform:rotate(-8deg)}
.pchead .lab{left:120px;top:900px;font-family:'IndieF';font-size:80px;line-height:1;color:#1d1b1a;transform:rotate(-4deg);z-index:6}
.pchead .arw{left:340px;top:660px}
.pchead .pl{left:1960px;width:250px;height:150px;z-index:30;transform:rotate(-6deg)}
.pchead .pl svg{width:250px;height:150px;filter:drop-shadow(12px 22px 6px rgba(0,0,0,.35))}
.pchead .pl0{top:40px}.pchead .pl1{top:150px;left:2150px;width:200px}.pchead .pl2{top:-40px;left:2350px}
/* 3 spotlight */
.pcspot .beam{left:0;top:0;width:1920px;height:1080px;z-index:1}
.pcspot .pool{left:740px;top:880px;width:900px;height:260px;border-radius:50%;background:radial-gradient(ellipse,rgba(255,220,160,.55),transparent 70%);z-index:1}
.pcspot .strip{left:-60px;top:880px;width:1300px;transform:rotate(-2deg);z-index:2}
.pcspot .cut{left:700px;top:330px;width:1080px;z-index:3}
.pcspot .dl{left:110px;top:120px;background:#EFE6D2;padding:10px 18px;font-family:'CourierP';font-weight:700;font-size:26px;letter-spacing:.14em;color:#1b1a1d;transform:rotate(-2deg);z-index:6}
.pcspot .kk{left:110px;top:220px;font-family:'ISerif';font-size:118px;line-height:1;color:#F3ECDC;z-index:6}
.pcspot .hl{left:64px;top:350px;width:830px;height:210px;transform:rotate(-2deg);z-index:4}
.pcspot .nm{left:110px;top:368px;font-family:'DMSerif';font-weight:400;font-size:150px;line-height:1;color:#1b1a1d;z-index:6}
.pcspot .sticky{left:1500px;top:110px;width:360px;height:330px;background:#EDBE58;box-shadow:10px 24px 40px rgba(0,0,0,.5);transform:rotate(6deg);z-index:8}
.pcspot .sticky .tp{left:70px;top:-40px;width:220px}
.pcspot .sticky p{position:absolute;left:30px;right:24px;top:56px;margin:0;font-family:'IndieF';font-size:58px;line-height:1.08;color:#1d1b1a}
.pcspot .lbl{left:110px;top:640px;background:#E07A5F;padding:14px 26px;font-family:'CourierP';font-weight:700;font-size:38px;letter-spacing:.06em;color:#fff;box-shadow:6px 12px 24px rgba(0,0,0,.4);z-index:6;transform:rotate(-3deg)}
.pcspot .arw{left:470px;top:560px}.pcspot .arw path{stroke:#F3ECDC}
/* 4 draft */
.pcdraft .p1{left:-180px;top:620px;width:860px;transform:rotate(12deg)}
.pcdraft .p2{left:1420px;top:-140px;width:700px;transform:rotate(-8deg)}
.pcdraft .p3{left:900px;top:900px;width:1300px;transform:rotate(-3deg)}
.pcdraft .bk{left:30px;top:70px;width:560px;transform:rotate(-9deg)}
.pcdraft .cam{position:absolute;inset:0;transform-origin:76% 53%}
.pcdraft .nb{left:400px;top:170px;width:1300px;height:740px;background:#FBF8EF;box-shadow:0 30px 70px rgba(40,30,20,.45);transform:rotate(-1.5deg);
 background-image:repeating-linear-gradient(transparent 0 118px,#9DB6D6 118px 121px);background-position:0 92px}
.pcdraft .mg{position:absolute;left:120px;top:0;bottom:0;width:3px;background:#E48A8A}
.pcdraft .ho{position:absolute;left:40px;width:34px;height:34px;border-radius:50%;background:#e9dfc9;box-shadow:inset 0 3px 5px rgba(0,0,0,.35)}
.pcdraft .h1{top:110px}.pcdraft .h2{top:350px}.pcdraft .h3{top:590px}
.pcdraft .hd{left:160px;top:38px;font-family:'IndieF';font-size:80px;line-height:1;color:#27387A}
.pcdraft .dt{right:70px;top:60px;font-family:'IndieF';font-size:48px;line-height:1;color:#27387A}
.pcdraft .tx{left:160px;top:252px;width:1100px;font-family:'Elite';font-size:70px;color:#1d1b1a}
.pcdraft .tx p{margin:0;height:121px;line-height:121px;white-space:nowrap}
.pcdraft .w{display:inline-block}
.pcdraft .sk{position:relative;display:inline-block}
.pcdraft .sk > .mk{left:-14px;top:30%;width:calc(100% + 28px);height:40%}
.pcdraft .ink{position:absolute;left:calc(100% + 60px);top:-26px;font-family:'IndieF';font-weight:400;font-size:132px;line-height:1;color:#C8321F;white-space:nowrap;transform:rotate(-5deg)}
.pcdraft .ic{position:absolute;left:-40px;top:-14px;width:calc(100% + 80px);height:150px}
.pcdraft .ic .mk path{stroke-width:6}
.pcdraft .clipx{left:520px;top:110px;width:60px;height:160px;transform:rotate(-1.5deg);overflow:visible}
.pcdraft .clipx path{fill:none;stroke:#8c8f96;stroke-width:7;stroke-linecap:round}
/* 5 receipt */
.pcrec .p1{left:1560px;top:-160px;width:520px;transform:rotate(-12deg)}
.pcrec .p2{left:1180px;top:560px;width:960px;transform:rotate(6deg)}
.pcrec .p3{left:-140px;top:-120px;width:560px;transform:rotate(-10deg)}
.pcrec .ph{left:30px;top:230px;width:640px;transform:rotate(-7deg)}
.pcrec .tp{left:250px;top:200px;transform:rotate(-14deg)}
.pcrec .cap{left:110px;top:760px;font-family:'IndieF';font-size:66px;line-height:1;color:#F3ECDC;transform:rotate(-5deg)}
.pcrec .rc{left:700px;top:46px;width:560px;height:990px;background:#F4F0E6;box-shadow:0 30px 70px rgba(0,0,0,.6);transform:rotate(1.5deg);padding:0;z-index:5}
.pcrec .rc h1{left:0;right:0;top:44px;margin:0;text-align:center;font-family:'InterV';font-weight:800;font-size:76px;line-height:1;letter-spacing:.02em;color:#1b1a1d}
.pcrec .mt{left:44px;right:44px;top:140px;padding-bottom:16px;border-bottom:3px dashed #9b9286;font-family:'CourierP';font-size:22px;line-height:1.5;color:#5f574d}
.pcrec .mt p{margin:0}
.pcrec .rows{left:44px;right:44px;top:270px}
.pcrec .r{position:relative;display:flex;align-items:baseline;gap:12px;height:96px;font-family:'CourierP';font-weight:700;color:#1b1a1d}
.pcrec .r span{position:relative;font-size:30px;white-space:nowrap}
.pcrec .r i{position:relative;flex:1;height:2px;border-bottom:4px dotted #8f877b;transform-origin:0 50%}
.pcrec .r b{position:relative;font-family:'DMSerif';font-weight:400;font-size:62px;line-height:1}
.pcrec .st{left:300px;top:-60px;width:200px;z-index:6}
.pcrec .tot{left:44px;right:44px;top:600px;height:150px;border-top:4px double #1b1a1d;padding-top:20px}
.pcrec .tot span{position:absolute;left:0;top:30px;font-family:'CourierP';font-weight:700;font-size:30px;color:#1b1a1d;line-height:1.2;width:180px}
.pcrec .tot b{position:absolute;right:0;top:20px;font-family:'DMSerif';font-weight:400;font-size:126px;line-height:1;color:#C8321F}
.pcrec .tot .cir{left:170px;top:-6px;width:320px;height:170px}
.pcrec .bar{left:60px;right:60px;top:800px;height:110px;opacity:0;
 background:repeating-linear-gradient(90deg,#1b1a1d 0 3px,transparent 3px 7px,#1b1a1d 7px 13px,transparent 13px 16px,#1b1a1d 16px 18px,transparent 18px 24px,#1b1a1d 24px 29px,transparent 29px 33px)}
.pcrec .zz{left:0;right:0;bottom:-20px;height:22px;background:linear-gradient(135deg,#F4F0E6 50%,transparent 50%) 0 0/28px 22px repeat-x,linear-gradient(225deg,#F4F0E6 50%,transparent 50%) 0 0/28px 22px repeat-x}
.pcrec .side{left:1340px;top:150px;width:520px;height:380px;background-size:100% 100%;transform:rotate(5deg);z-index:6}
.pcrec .side p{position:absolute;left:60px;right:50px;top:80px;margin:0;font-family:'IndieF';font-size:62px;line-height:1.08;color:#1d1b1a}
/* 6 stamp doc */
.pcdoc .p1{left:-200px;top:600px;width:960px;transform:rotate(-8deg)}
.pcdoc .p2{left:1460px;top:-120px;width:620px;transform:rotate(10deg)}
.pcdoc .p3{left:1380px;top:760px;width:640px;transform:rotate(-4deg)}
.pcdoc .dc{left:140px;top:30px;width:720px;height:1000px;transform:rotate(-3deg)}
.pcdoc .doc{left:0;top:0;width:720px}
.pcdoc .stp{left:20px;top:420px;width:640px;z-index:5;opacity:0}
.pcdoc .kk{left:980px;top:140px;padding:6px 16px;font-family:'CourierP';font-weight:700;font-size:40px;letter-spacing:.12em;color:#1b1a1d;z-index:6}
.pcdoc .kk i{position:absolute;left:0;right:0;top:10%;bottom:10%;background:#E8B04A;z-index:-1}
.pcdoc .tb{left:960px;top:290px;width:780px;height:420px;background:#FBF8EF;box-shadow:0 24px 50px rgba(40,30,20,.4);transform:rotate(2deg);
 background-image:repeating-linear-gradient(transparent 0 58px,#B9CCE3 58px 60px);z-index:4}
.pcdoc .tb .tp{left:270px;top:-36px}
.pcdoc .th,.pcdoc .tr{position:absolute;left:30px;right:30px;display:flex;font-family:'IndieF';color:#1d1b1a}
.pcdoc .th{top:40px;font-size:48px}.pcdoc .t0{top:140px;font-size:76px}.pcdoc .t1{top:250px;font-size:76px}
.pcdoc .th span,.pcdoc .tr span{position:relative;white-space:nowrap}
.pcdoc .c0{width:290px}.pcdoc .c1{width:210px;text-align:center}.pcdoc .c2{width:200px;text-align:center}
.pcdoc .tr .c2{color:#C8321F}
.pcdoc .gr{left:30px;top:40px;width:700px;height:330px;overflow:visible}
.pcdoc .gr path{fill:none;stroke:#1d1b1a;stroke-width:4;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0}
.pcdoc > .stage > .tp{left:1180px;top:262px;transform:rotate(4deg)}
/* 7 close */
.pcclose .p1{left:1500px;top:-160px;width:560px;transform:rotate(-10deg)}
.pcclose .p2{left:-200px;top:-60px;width:1200px;transform:rotate(-3deg)}
.pcclose .p3{left:880px;top:820px;width:520px;transform:rotate(8deg)}
.pcclose .p4{left:-160px;top:760px;width:820px;transform:rotate(6deg)}
.pcclose .ph{left:1060px;top:60px;width:820px;transform:rotate(3deg);z-index:3}
.pcclose .tp{left:1350px;top:40px;transform:rotate(-6deg);z-index:4}
.pcclose .kk{left:110px;top:250px;font-family:'CourierP';font-weight:700;font-size:32px;letter-spacing:.2em;color:#5f574d;z-index:5}
.pcclose h1{left:100px;top:300px;margin:0;font-family:'DMSerif';font-weight:400;font-size:118px;line-height:1;color:#1b1a1d;z-index:5;white-space:nowrap}
.pcclose h2{left:100px;top:440px;width:960px;white-space:nowrap;margin:0;font-family:'ISerif';font-weight:400;font-size:150px;line-height:1.02;color:#C8321F;z-index:5}
.pcclose .v{display:inline-block}
.pcclose .uw{position:relative;display:inline-block}.pcclose .ul{position:absolute;left:-10px;right:-10px;top:auto;bottom:-24px;height:40px}
.pcclose .ul .mk path{stroke-width:8}
.pcclose .note{left:620px;top:870px;font-family:'IndieF';font-size:64px;line-height:1;color:#1d1b1a;transform:rotate(-4deg);z-index:6}
.pcclose .arw{left:780px;top:700px;z-index:6}
"""

FACES = [("DMSerif", "DMSerifDisplay-Regular.ttf", "400"), ("ISerif", "InstrumentSerif-Italic.ttf", "400"), ("IndieF", "IndieFlower-Regular.ttf", "400"),
         ("Elite", "SpecialElite.ttf", "400"), ("CourierP", "CourierPrime-Bold.ttf", "700"), ("CourierP", "CourierPrime.ttf", "400"),
         ("Anton", "Anton-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")]

THEME = {"accent": RED, "hl_h": "100%", "faces": FACES, "css": CSS}

STYLE = {
    "name": "Paper Collage",
    "niche": "History / explainers / business stories",
    "tagline": "Halftone cut-outs, torn pastel paper, serif headlines, marker circles, receipts and rubber stamps.",
    "description": "A tactile paper-collage explainer: archive photos become halftone / duotone cut-outs with a white sticker edge, "
                   "pasted over torn cream, salmon, navy and mustard paper with grain; serif headlines and italic serif lines, "
                   "handwritten notes, arrows and tables, red marker circles drawn on the exact word, typed drafts with red-pencil "
                   "corrections, receipts that print the numbers, spotlight triangles and rubber stamps. Every layer drifts.",
    "templates": ["Calendar page + marker circle", "Halftone photo + newsprint clipping", "Spotlight cut-out + sticky note",
                  "Typed draft + red pencil", "Printed receipt + total", "Document + handwritten tally + stamp", "Closing cream page"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "3-5",
    "planner": """STYLE: PAPER COLLAGE (every shot is a collage scene; times are absolute word times from words.json)
- pc_calendar(month, year, first_dow, days, day, day_at, year_at, note, tag): a date.
- pc_headline(photo=torn halftone, head, head_at, deck=[(word, at)], label, label_at, planes_at): the news / event.
- pc_spotlight(cut=sticker cut-out, kicker, kicker_at, name, name_at, dateline, note, note_at, tag, tag_at): a person.
- pc_draft(header, header_at, lines=[[(word, at)]], strike=[idx], strike_at, ink, ink_at, circle_at, backing): a quote / correction.
- pc_receipt(title, meta, rows=[(label, value, at)], total_label, total(int), total_at, circle_at, photo, caption, stamp_row, side): costs / losses.
- pc_stamp_doc(doc, kicker, kicker_at, table_head, table_rows, table_at, stamp png, stamp_at): a decision / vote.
- pc_close(photo, kicker, line1, line1_at, line2, line2_at, ul_at, note): the outcome.
Prepare photos with paperkit.halftone + torn_piece / sticker; pc_grain(ctx, total) on top of the whole video.
""",
}


def demo(hf):
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    pc_calendar(ctx, 0, 3.0, "JULY", "1969", 2, 31, 20, .6, 1.2, note="moon landing", tag="20:17 UTC")
    pc_grain(ctx, 3.0)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 3.0))
