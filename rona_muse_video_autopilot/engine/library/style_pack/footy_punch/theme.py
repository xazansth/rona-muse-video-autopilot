"""Footy Punch - football storytelling style (library/style_pack/footy_punch/theme.py, built-in style pack), 2026-10-18.
Look studied on a French football storytelling channel (fast footage-first cutting); everything here is drawn by us, nothing copied:
1-2.5 s shots that flip between full colour and contrasty black & white with jump punch-ins, huge bold italic captions slammed on the
voice, a red dashed circle around the player, round flag badges, club crests we draw ourselves (circles + colours + initials), score /
fee cards with crest boxes and big numbers, a red stamp word on B&W, split player cards with big numbers, lime / yellow stat captions on a
red brush stroke, a small channel watermark top-left (the member's channel name, placeholder FOOTY STUDIO).
Templates fp_<what>(ctx, t0, dur, ...), times absolute in seconds. Build reference: projects/olise/build_s1.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

ID = "footy_punch"
HERE = os.path.dirname(os.path.abspath(__file__))
RED = "#FF2B2B"
LIME = "#C8FF1E"
YEL = "#FFE81A"
COLORS = {"white": "#FFFFFF", "lime": LIME, "yellow": YEL, "red": RED}

# our own simple badges: (initials, ring name, ring colour, field pattern, field colours)
CLUBS = {
    "mci": ("MCFC", "MANCHESTER  CITY", "#6CABDD", "plain", ("#1C2C5B",)),
    "che": ("CFC", "CHELSEA  LONDON", "#034694", "plain", ("#0A2F7A",)),
    "rea": ("RFC", "READING  FOOTBALL", "#004494", "hoops", ("#004494", "#FFFFFF")),
    "cpl": ("CPFC", "CRYSTAL  PALACE", "#1B458F", "halves", ("#C4122E", "#1B458F")),
    "fcb": ("FCB", "BAYERN  MÜNCHEN", "#DC052D", "diamonds", ("#0066B2", "#FFFFFF")),
}


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm", ".mkv"))


def _med(ctx, src, t0, dur, track=5, start=0.0, cls=""):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("fpv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}"></video>')
    return f'<img class="{cls}" src="{rel}"/>'


def _out(ctx, eid, t_end, d=.12):
    ctx.js.append(f'tl.to("#{eid}",{{opacity:0,duration:{d}}},{t_end - d:.3f});')


# ------------------------------------------------------------------ drawn badges
def crest_svg(ctx, club, cls="fpcr"):
    ini, ring, rc, pat, cols = CLUBS[club]
    u = ctx.uid("cr")
    if pat == "hoops":
        field = "".join(f'<rect x="0" y="{k * 24}" width="200" height="12" fill="{cols[1]}"/>' for k in range(9))
        bgc = cols[0]
    elif pat == "halves":
        field = f'<rect x="100" y="0" width="100" height="200" fill="{cols[1]}"/>'
        bgc = cols[0]
    elif pat == "diamonds":
        field = "".join(f'<rect x="{-10 + (k % 8) * 28 + (14 if (k // 8) % 2 else 0)}" y="{-10 + (k // 8) * 14}" width="14" height="14" '
                        f'fill="{cols[1]}" transform="rotate(45 {-3 + (k % 8) * 28 + (14 if (k // 8) % 2 else 0)} {-3 + (k // 8) * 14})"/>' for k in range(8 * 16))
        bgc = cols[0]
    else:
        field = '<circle cx="100" cy="100" r="62" fill="none" stroke="rgba(255,255,255,.25)" stroke-width="3"/>'
        bgc = cols[0]
    fs = 54 if len(ini) <= 3 else 42
    return (f'<svg class="{cls}" viewBox="0 0 200 200"><defs><clipPath id="{u}c"><circle cx="100" cy="100" r="74"/></clipPath>'
            f'<path id="{u}p" d="M100,100 m-86,0 a86,86 0 1,1 172,0 a86,86 0 1,1 -172,0"/></defs>'
            f'<circle cx="100" cy="100" r="99" fill="{rc}"/><circle cx="100" cy="100" r="99" fill="none" stroke="#fff" stroke-width="3"/>'
            f'<g clip-path="url(#{u}c)"><rect width="200" height="200" fill="{bgc}"/>{field}</g>'
            f'<circle cx="100" cy="100" r="74" fill="none" stroke="#fff" stroke-width="4"/>'
            f'<text font-family="Mont" font-weight="800" font-size="13" fill="#fff" letter-spacing="2.5"><textPath href="#{u}p" startOffset="2%">{E(ring)}  ★  {E(ring)}  ★</textPath></text>'
            f'<rect x="{100 - (len(ini) * 17 + 18) / 2:.0f}" y="76" width="{len(ini) * 17 + 18}" height="48" rx="6" fill="#fff"/>'
            f'<text x="100" y="{100 + fs * .23:.0f}" text-anchor="middle" font-family="Mont" font-weight="900" font-size="{fs * .62:.0f}" fill="{rc if pat != "hoops" else cols[0]}">{E(ini)}</text></svg>')


def flag_svg(code, u=""):
    if code == "fr":
        f = '<rect width="67" height="200" fill="#0055A4"/><rect x="67" width="66" height="200" fill="#fff"/><rect x="133" width="67" height="200" fill="#EF4135"/>'
    elif code == "dz":
        f = ('<rect width="100" height="200" fill="#006233"/><rect x="100" width="100" height="200" fill="#fff"/>'
             '<circle cx="104" cy="100" r="44" fill="#D21034"/><circle cx="118" cy="100" r="36" fill="#fff"/>'
             '<polygon points="140,100 112,91 129,115 129,85 112,109" fill="#D21034"/>')
    elif code == "ng":
        f = '<rect width="67" height="200" fill="#008751"/><rect x="67" width="66" height="200" fill="#fff"/><rect x="133" width="67" height="200" fill="#008751"/>'
    elif code == "en":
        f = '<rect width="200" height="200" fill="#fff"/><rect x="82" width="36" height="200" fill="#CE1124"/><rect y="82" width="200" height="36" fill="#CE1124"/>'
    else:
        f = '<rect width="200" height="200" fill="#888"/>'
    return f'<svg viewBox="0 0 200 200"><clipPath id="fl{code}{u}"><circle cx="100" cy="100" r="100"/></clipPath><g clip-path="url(#fl{code}{u})">{f}</g></svg>'


BRUSH = ('<svg class="fpbr" viewBox="0 0 600 120" preserveAspectRatio="none"><path d="M8 38 C60 18 140 30 210 22 S380 12 470 20 S580 14 594 30 '
         'L588 64 C560 80 520 70 470 84 S330 92 250 98 S90 108 18 96 L28 80 L6 70 Z" fill="#E3171D"/>'
         '<path d="M40 100 C120 92 260 104 420 96 L560 92 L556 106 C430 114 200 116 46 112 Z" fill="#E3171D" opacity=".8"/></svg>')


# ------------------------------------------------------------------ FOOTAGE: colour / B&W, punch-ins
def fp_shot(ctx, t0, dur, src, bw=False, punch=(), drift=1.07, start=0.0, origin="50% 50%", shake=()):
    """one footage cut, full frame. bw=True (contrasty black & white) or a time (switches colour -> B&W at that moment);
    punch=[(at, scale)] jump zooms (instant, like a hard punch-in); drift = slow push over the shot; shake=[at] short camera shakes"""
    eid = ctx.clip(f'<div class="fpcam" style="transform-origin:{origin}"><div class="fppun" style="transform-origin:{origin}">'
                   f'{_med(ctx, src, t0, dur, 5, start, "fpv" + (" fpbw" if bw is True else ""))}</div></div><i class="fpvig"></i>', t0, dur, 4, cls="fpshot")
    js = f'tl.fromTo("#{eid} .fpcam",{{scale:1}},{{scale:{drift},duration:{dur:.3f},ease:"none"}},{t0:.3f});'
    for at, s in punch:
        js += f'tl.set("#{eid} .fppun",{{scale:{s}}},{at:.3f});'
    if bw is not True and bw:
        js += f'tl.set("#{eid} .fpv",{{filter:"grayscale(1) contrast(1.45) brightness(1.03)"}},{bw:.3f});'
    for at in shake:
        js += f'tl.fromTo("#{eid} .fpcam",{{x:-14,y:8}},{{x:0,y:0,duration:.05,repeat:3,yoyo:true,ease:"none"}},{at:.3f});'
    ctx.js.append(js)
    return eid


def fp_flash(ctx, t, d=.16, color="#fff"):
    """2-frame flash on a cut"""
    eid = ctx.clip(f'<i class="fpflash" style="background:{color}"></i>', t - .02, d, 30)
    ctx.js.append(f'tl.fromTo("#{eid} .fpflash",{{opacity:.95}},{{opacity:0,duration:{d - .02:.2f},ease:"power2.out"}},{t - .02:.3f});')


def fp_mark(ctx, t0, dur, name="FOOTY STUDIO"):
    """small channel watermark top-left for the whole video (the member's channel name)"""
    ctx.clip(f'<div class="fpmark"><i></i>{E(name)}</div>', t0, dur, 40)


# ------------------------------------------------------------------ TEXT
def fp_title(ctx, t0, dur, parts, x=960, y=540, size=190, align="center", font="cond", rot=-3, plate=False, out=True):
    """huge bold italic text slammed on the voice: parts = [(text, at, colour)] (colour white / lime / yellow / red); each part lands
    from big with a 2-frame shake; font cond (Anton) or mont (Montserrat Black); plate = a dark wash behind"""
    ps = "".join(f'<span class="p{k} c-{c}">{E(t)}</span>' + ("<br/>" if t.endswith("\n") else " ") for k, (t, _a, c) in enumerate(parts))
    tx = {"center": "-50%", "left": "0%", "right": "-100%"}[align]
    eid = ctx.clip((('<i class="fpwash"></i>') if plate else "")
                   + f'<div class="fptt f-{font}" style="left:{x}px;top:{y}px;font-size:{size}px;text-align:{align};transform:translate({tx},-50%) rotate({rot}deg) skewX(-9deg)"><div class="fpin">{ps}</div></div>',
                   t0, dur, 20)
    js = f'tl.fromTo("#{eid} .fpwash",{{opacity:0}},{{opacity:1,duration:.15}},{t0:.3f});' if plate else ""
    for k, (_t, a, _c) in enumerate(parts):
        js += (f'tl.fromTo("#{eid} .p{k}",{{scale:2.1,opacity:0}},{{scale:1,opacity:1,duration:.16,ease:"power4.in"}},{a:.3f});'
               f'tl.fromTo("#{eid} .fpin",{{x:-10,y:6}},{{x:0,y:0,duration:.04,repeat:3,yoyo:true,ease:"none"}},{a + .16:.3f});')
    ctx.js.append(js)
    if out:
        _out(ctx, eid, t0 + dur)
    return eid


def fp_stat(ctx, t0, dur, words, x=960, y=850, size=110, brush=True, rot=-4):
    """colourful bold italic stat caption (lime / yellow) on a red brush stroke: words = [(text, at, colour)]"""
    ws = "".join(f'<span class="w{k} c-{c}">{E(t)}</span> ' for k, (t, _a, c) in enumerate(words))
    eid = ctx.clip(f'<div class="fpstat" style="left:{x}px;top:{y}px;font-size:{size}px;transform:translate(-50%,-50%) rotate({rot}deg)">'
                   f'{BRUSH if brush else ""}<div class="tx">{ws}</div></div>', t0, dur, 21)
    js = (f'tl.fromTo("#{eid} .fpbr",{{scaleX:0}},{{scaleX:1,duration:.22,ease:"power3.out"}},{words[0][1] - .08:.3f});' if brush else "")
    for k, (_t, a, _c) in enumerate(words):
        js += f'tl.fromTo("#{eid} .w{k}",{{scale:.4,opacity:0,y:30}},{{scale:1,opacity:1,y:0,duration:.2,ease:"back.out(2.6)"}},{a:.3f});'
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def fp_stamp(ctx, t0, dur, word, at, x=960, y=540, size=230, rot=-7):
    """the red stamp word (REJECTED / EXCLU style) thumping onto B&W footage, with an ink-box border and a shake"""
    eid = ctx.clip(f'<div class="fpstamp" style="left:{x}px;top:{y}px;font-size:{size}px;transform:translate(-50%,-50%) rotate({rot}deg)">'
                   f'<div class="fpin"><b>{E(word)}</b></div></div>', t0, dur, 22)
    ctx.js.append(f'tl.fromTo("#{eid} .fpstamp b",{{scale:3,opacity:0}},{{scale:1,opacity:1,duration:.18,ease:"power4.in"}},{at:.3f});'
                  f'tl.fromTo("#{eid} .fpin",{{x:-16}},{{x:0,duration:.04,repeat:5,yoyo:true,ease:"none"}},{at + .18:.3f});'
                  f'tl.to("#{eid} .fpstamp b",{{scale:1.06,duration:{max(t0 + dur - at - .2, .2):.2f},ease:"none"}},{at + .2:.3f});')
    _out(ctx, eid, t0 + dur)
    return eid


# ------------------------------------------------------------------ ON FOOTAGE: circle, crests, flags
def fp_circle(ctx, t0, dur, x, y, r=120, at=None, to=None, label="", lab_at=None):
    """red dashed circle around the player in a crowd / wide shot; it lands from big, keeps turning; to=(x2, y2) follows the player
    linearly over the shot; label = small white tag under it"""
    at = t0 + .1 if at is None else at
    lab = f'<div class="fpcl">{E(label)}</div>' if label else ""
    eid = ctx.clip(f'<div class="fpcirc" style="left:{x}px;top:{y}px"><svg viewBox="0 0 300 300"><circle cx="150" cy="150" r="138"/></svg>{lab}</div>', t0, dur, 21)
    js = (f'tl.set("#{eid} .fpcirc",{{width:{2 * r},height:{2 * r},xPercent:-50,yPercent:-50}},{t0:.3f});'
          f'tl.fromTo("#{eid} .fpcirc svg",{{scale:2.2,opacity:0,rotation:-40}},{{scale:1,opacity:1,rotation:0,duration:.25,ease:"back.out(1.8)"}},{at:.3f});'
          f'tl.to("#{eid} .fpcirc svg",{{rotation:70,duration:{max(t0 + dur - at - .25, .2):.2f},ease:"none"}},{at + .25:.3f});')
    if to:
        js += f'tl.to("#{eid} .fpcirc",{{left:{to[0]},top:{to[1]},duration:{t0 + dur - at:.2f},ease:"none"}},{at:.3f});'
    if label:
        js += f'tl.fromTo("#{eid} .fpcl",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.18,ease:"back.out(2)"}},{(lab_at or at + .2):.3f});'
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


def fp_crest(ctx, t0, dur, club, at, x=1560, y=330, size=330):
    """our drawn club badge pops onto the footage (bounce + shine ring)"""
    eid = ctx.clip(f'<div class="fpcrest" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px">{crest_svg(ctx, club)}<i class="ring"></i></div>', t0, dur, 21)
    ctx.js.append(f'tl.fromTo("#{eid} .fpcrest",{{scale:0,rotation:-25,opacity:0}},{{scale:1,rotation:0,opacity:1,duration:.3,ease:"back.out(2.2)"}},{at:.3f});'
                  f'tl.fromTo("#{eid} .ring",{{scale:.9,opacity:.9}},{{scale:1.6,opacity:0,duration:.45,ease:"power2.out"}},{at + .12:.3f});'
                  f'tl.to("#{eid} .fpcrest",{{scale:1.06,duration:{max(t0 + dur - at - .3, .2):.2f},ease:"none"}},{at + .3:.3f});')
    _out(ctx, eid, t0 + dur)
    return eid


def fp_flags(ctx, t0, dur, codes, ats, x=960, y=600, size=300, gap=40, keep=None, keep_at=None):
    """round flag badges pop in a row (codes fr / dz / ng / en, one time each); at keep_at every flag but `keep` drops away and the kept
    one slides to the middle and grows"""
    n = len(codes); w = n * size + (n - 1) * gap
    fl = "".join(f'<div class="fpflag f{k}" style="left:{x - w / 2 + k * (size + gap)}px;top:{y - size / 2}px;width:{size}px;height:{size}px">{flag_svg(c, ctx.uid("f"))}</div>'
                 for k, c in enumerate(codes))
    eid = ctx.clip(fl, t0, dur, 21)
    js = ""
    for k, a in enumerate(ats):
        js += f'tl.fromTo("#{eid} .f{k}",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:.26,ease:"back.out(2.4)"}},{a:.3f});'
    if keep is not None and keep_at is not None:
        ki = codes.index(keep)
        for k in range(n):
            if k != ki:
                js += f'tl.to("#{eid} .f{k}",{{scale:0,opacity:0,y:80,duration:.22,ease:"power2.in"}},{keep_at:.3f});'
        js += f'tl.to("#{eid} .f{ki}",{{x:{x - size / 2 - (x - w / 2 + ki * (size + gap))},scale:1.35,duration:.35,ease:"back.out(1.6)"}},{keep_at + .12:.3f});'
    ctx.js.append(js); _out(ctx, eid, t0 + dur)
    return eid


# ------------------------------------------------------------------ FULL-FRAME CARDS
def fp_crestwall(ctx, t0, dur, club, name, at, sub="", sub_at=None):
    """full-frame club moment: a giant out-of-focus copy of our badge fills the frame in the club colour, the badge pops sharp,
    the club name slams under it in bold italic"""
    rc = CLUBS[club][2]
    subh = f'<div class="sub">{E(sub)}</div>' if sub else ""
    eid = ctx.clip(f'<div class="fpwall" style="--c:{rc}"><div class="big">{crest_svg(ctx, club)}</div><i class="stripes"></i>'
                   f'<div class="mid">{crest_svg(ctx, club)}</div><div class="nm">{E(name)}</div>{subh}</div>', t0, dur, 6)
    js = (f'tl.fromTo("#{eid} .big",{{scale:1.1,rotation:-8}},{{scale:1.35,rotation:4,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
          f'tl.fromTo("#{eid} .mid",{{scale:0,rotation:-30}},{{scale:1,rotation:0,duration:.32,ease:"back.out(2)"}},{t0 + .05:.3f});'
          f'tl.fromTo("#{eid} .nm",{{scale:2.2,opacity:0}},{{scale:1,opacity:1,duration:.18,ease:"power4.in"}},{at:.3f});'
          f'tl.fromTo("#{eid} .fpwall",{{x:-12}},{{x:0,duration:.04,repeat:3,yoyo:true}},{at + .18:.3f});')
    if sub:
        js += f'tl.fromTo("#{eid} .sub",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.2}},{(sub_at or at + .3):.3f});'
    ctx.js.append(js)
    return eid


def fp_score(ctx, t0, dur, rows, bg=None, title="", title_at=None, bw=True):
    """score card: stacked rows of a white crest box + a huge condensed number / word (rows = [(club, value, at, colour)]); a red X
    can strike a row: value starting with '!' gets a red cross stamped on it. Footage (B&W) runs dimmed behind"""
    rh = "".join(f'<div class="row r{k}"><div class="box">{crest_svg(ctx, c)}</div><b class="v c-{col}">{E(v.lstrip("!"))}</b>'
                 + ('<i class="x"></i>' if v.startswith("!") else "") + '</div>' for k, (c, v, _a, col) in enumerate(rows))
    bgh = _med(ctx, bg, t0, dur, 5, 0, "fpsbg" + (" fpbw" if bw else "")) if bg else ""
    th = f'<div class="ttl">{E(title)}</div>' if title else ""
    eid = ctx.clip(f'<div class="fpscore">{bgh}<i class="shade"></i>{th}<div class="card">{rh}</div></div>', t0, dur, 6)
    js = (f'tl.fromTo("#{eid} .fpsbg",{{scale:1.15}},{{scale:1.25,duration:{dur:.2f},ease:"none"}},{t0:.3f});' if bg else "")
    js += f'tl.fromTo("#{eid} .card",{{x:-900}},{{x:0,duration:.28,ease:"power4.out"}},{t0:.3f});'
    if title:
        js += f'tl.fromTo("#{eid} .ttl",{{opacity:0,x:60}},{{opacity:1,x:0,duration:.22,ease:"power3.out"}},{(title_at or t0 + .1):.3f});'
    for k, (_c, v, a, _col) in enumerate(rows):
        js += (f'tl.fromTo("#{eid} .r{k}",{{opacity:0,x:-120}},{{opacity:1,x:0,duration:.2,ease:"power3.out"}},{a:.3f});'
               f'tl.fromTo("#{eid} .r{k} .v",{{scale:1.8,opacity:0}},{{scale:1,opacity:1,duration:.16,ease:"power4.in"}},{a + .1:.3f});')
        if v.startswith("!"):
            js += f'tl.fromTo("#{eid} .r{k} .x",{{scale:2.5,opacity:0}},{{scale:1,opacity:1,duration:.16,ease:"power4.in"}},{a + .45:.3f});'
    ctx.js.append(js)
    return eid


def fp_fee(ctx, t0, dur, frm, to, value, at, prefix="£", suffix="M", bg=None, label="TRANSFER FEE", bw=False):
    """transfer card: crest box -> crest box, then the fee counts up huge in yellow italic on a red brush stroke (value is numeric)"""
    bgh = _med(ctx, bg, t0, dur, 5, 0, "fpsbg" + (" fpbw" if bw else "")) if bg else ""
    eid = ctx.clip(f'<div class="fpfee">{bgh}<i class="shade"></i><div class="pair"><div class="box a">{crest_svg(ctx, frm)}</div>'
                   f'<svg class="arr" viewBox="0 0 160 80"><path d="M6 40 H120 M96 12 L136 40 L96 68" /></svg><div class="box b">{crest_svg(ctx, to)}</div></div>'
                   f'<div class="lab">{E(label)}</div><div class="fee">{BRUSH}<b><span class="pre">{E(prefix)}</span><span class="num">0</span>'
                   f'<span class="suf">{E(suffix)}</span></b></div></div>', t0, dur, 6)
    js = (f'tl.fromTo("#{eid} .fpsbg",{{scale:1.12}},{{scale:1.22,duration:{dur:.2f},ease:"none"}},{t0:.3f});' if bg else "")
    js += (f'tl.fromTo("#{eid} .box.a",{{scale:0,rotation:-20}},{{scale:1,rotation:0,duration:.26,ease:"back.out(2)"}},{t0 + .02:.3f});'
           f'tl.fromTo("#{eid} .arr path",{{strokeDashoffset:300}},{{strokeDashoffset:0,duration:.25,ease:"power2.out"}},{t0 + .15:.3f});'
           f'tl.fromTo("#{eid} .box.b",{{scale:0,rotation:20}},{{scale:1,rotation:0,duration:.26,ease:"back.out(2)"}},{t0 + .3:.3f});'
           f'tl.fromTo("#{eid} .lab",{{opacity:0,y:-20}},{{opacity:1,y:0,duration:.2}},{at - .25:.3f});'
           f'tl.fromTo("#{eid} .fpbr",{{scaleX:0}},{{scaleX:1,duration:.22,ease:"power3.out"}},{at - .05:.3f});'
           f'tl.fromTo("#{eid} .fee b",{{scale:2,opacity:0}},{{scale:1,opacity:1,duration:.18,ease:"power4.in"}},{at:.3f});'
           f'(function(){{const e=document.querySelector("#{eid} .num");const o={{v:0}};tl.to(o,{{v:{float(value)},duration:.6,ease:"power2.out",'
           f'onUpdate:function(){{e.textContent=Math.round(o.v);}}}},{at:.3f});}})();'
           f'tl.fromTo("#{eid} .fpfee",{{x:-14}},{{x:0,duration:.04,repeat:3,yoyo:true}},{at + .6:.3f});')
    ctx.js.append(js)
    return eid


def fp_cards(ctx, t0, dur, cards, title="", title_at=None, bg="#0b0b0d"):
    """split player cards: rounded cards side by side on a dark stage, each = footage / photo / our badge on a club-colour gradient with a
    big number + label; cards = [{"media": path | None, "club": id, "num": "17", "label": "...", "at": t, "stamp": "REJECTED", "stamp_at": t,
    "bw": bool}]"""
    n = len(cards); cw = {1: 760, 2: 600, 3: 470}[n]; gap = 34
    x0 = 960 - (n * cw + (n - 1) * gap) / 2
    ch = ""
    for k, c in enumerate(cards):
        col = CLUBS[c["club"]][2] if c.get("club") else "#2a2a2e"
        if c.get("media"):
            inner = _med(ctx, c["media"], t0, dur, 5, 0, "cm" + (" fpbw" if c.get("bw") else ""))
        else:
            inner = f'<div class="cbadge">{crest_svg(ctx, c["club"])}</div>'
        st = f'<b class="st">{E(c["stamp"])}</b>' if c.get("stamp") else ""
        ch += (f'<div class="pc c{k}" style="left:{x0 + k * (cw + gap):.0f}px;width:{cw}px;--c:{col}">{inner}<i class="grad"></i>'
               f'<div class="num">{E(c.get("num", ""))}</div><div class="lb">{E(c.get("label", ""))}</div>{st}</div>')
    th = f'<div class="ttl">{E(title)}</div>' if title else ""
    eid = ctx.clip(f'<div class="fpcards" style="background:{bg}"><i class="glow"></i>{ch}{th}</div>', t0, dur, 6)
    js = ""
    for k, c in enumerate(cards):
        a = c.get("at", t0 + k * .08)
        js += (f'tl.fromTo("#{eid} .c{k}",{{y:900,rotation:{6 - k * 4}}},{{y:0,rotation:0,duration:.32,ease:"power4.out"}},{a:.3f});'
               f'tl.fromTo("#{eid} .c{k} .num",{{scale:2,opacity:0}},{{scale:1,opacity:1,duration:.18,ease:"power4.in"}},{a + .22:.3f});'
               f'tl.fromTo("#{eid} .c{k} .cm, #{eid} .c{k} .cbadge",{{scale:1.12}},{{scale:1.0,duration:{max(t0 + dur - a, .3):.2f},ease:"none"}},{a:.3f});')
        if c.get("stamp"):
            sa = c.get("stamp_at", a + .5)
            js += (f'tl.fromTo("#{eid} .c{k} .st",{{scale:3,opacity:0}},{{scale:1,opacity:1,duration:.16,ease:"power4.in"}},{sa:.3f});'
                   f'tl.to("#{eid} .c{k} .cm, #{eid} .c{k} .cbadge",{{filter:"grayscale(1) brightness(.55) contrast(1.3)",duration:.1}},{sa + .1:.3f});'
                   f'tl.fromTo("#{eid} .fpcards",{{x:-12}},{{x:0,duration:.04,repeat:3,yoyo:true}},{sa + .16:.3f});')
    if title:
        js += f'tl.fromTo("#{eid} .ttl",{{scale:2,opacity:0}},{{scale:1,opacity:1,duration:.18,ease:"power4.in"}},{(title_at or t0 + .3):.3f});'
    ctx.js.append(js)
    return eid


TEMPLATES = [fp_shot, fp_flash, fp_mark, fp_title, fp_stat, fp_stamp, fp_circle, fp_crest, fp_flags, fp_crestwall, fp_score, fp_fee, fp_cards]

CSS = r"""
.fpshot{background:#000;overflow:hidden;z-index:1}
.fpcam,.fppun{position:absolute;inset:0}
.fpv{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}
.fpbw{filter:grayscale(1) contrast(1.45) brightness(1.03)}
.fpvig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 55%,rgba(0,0,0,.55));pointer-events:none}
.fpflash{position:absolute;inset:0;opacity:0}
.fpmark{position:absolute;left:46px;top:36px;font-family:'Mont';font-weight:900;font-size:30px;color:#fff;letter-spacing:.02em;font-style:italic;
 text-shadow:0 2px 8px rgba(0,0,0,.6);display:flex;align-items:center;gap:12px;z-index:50}
.fpmark i{width:22px;height:22px;border-radius:50%;background:#C8FF1E;box-shadow:inset -5px -4px 0 rgba(0,0,0,.25)}
.c-white{color:#fff}.c-lime{color:#C8FF1E}.c-yellow{color:#FFE81A}.c-red{color:#FF2B2B}
.fpwash{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.55),rgba(0,0,0,.15) 70%)}
.fptt{position:absolute;white-space:nowrap;line-height:.9;z-index:8}
.fptt span{display:inline-block;-webkit-text-stroke:2px rgba(0,0,0,.35);text-shadow:0 8px 0 rgba(0,0,0,.35),0 14px 40px rgba(0,0,0,.6)}
.fptt.f-cond{font-family:'Anton';text-transform:uppercase;letter-spacing:.01em}
.fptt.f-mont{font-family:'Mont';font-weight:900;text-transform:uppercase;letter-spacing:-.02em}
.fpstat{position:absolute;white-space:nowrap;z-index:8;padding:10px 40px}
.fpstat .fpbr{position:absolute;left:-30px;right:-30px;top:-6px;bottom:-14px;width:calc(100% + 60px);height:calc(100% + 20px);transform-origin:0 50%}
.fpstat .tx{position:relative;font-family:'Mont';font-weight:900;font-style:italic;letter-spacing:-.02em;line-height:1}
.fpstat .tx span{display:inline-block;text-shadow:0 5px 0 rgba(0,0,0,.45)}
.fpstamp{position:absolute;white-space:nowrap;z-index:9}.fpin{display:inline-block}
.fpstamp b{display:inline-block;font-family:'Mont';font-weight:900;font-style:italic;text-transform:uppercase;color:#FF2B2B;letter-spacing:-.03em;line-height:1;
 padding:6px 34px 14px;border:12px solid #FF2B2B;border-radius:10px;text-shadow:0 0 30px rgba(255,255,255,.35);box-shadow:0 0 0 6px rgba(255,255,255,.18),inset 0 0 0 6px rgba(255,255,255,.12)}
.fpcirc{position:absolute;z-index:8}
.fpcirc svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.fpcirc circle{fill:none;stroke:#FF2B2B;stroke-width:13;stroke-dasharray:34 22;stroke-linecap:round;filter:drop-shadow(0 0 6px rgba(0,0,0,.6))}
.fpcl{position:absolute;left:50%;top:100%;transform:translate(-50%,14px);background:#FF2B2B;color:#fff;font-family:'Mont';font-weight:900;font-style:italic;font-size:34px;
 padding:4px 18px;white-space:nowrap}
.fpcrest{position:absolute;transform-origin:50% 50%;margin-left:0;z-index:8;translate:-50% -50%}
.fpcrest svg{width:100%;height:100%;filter:drop-shadow(0 18px 30px rgba(0,0,0,.55))}
.fpcrest .ring{position:absolute;inset:-6%;border-radius:50%;border:8px solid #fff}
.fpflag{position:absolute;border-radius:50%;box-shadow:0 0 0 10px #fff,0 24px 50px rgba(0,0,0,.55);z-index:8}
.fpflag svg{width:100%;height:100%;display:block}
.fpwall{position:absolute;inset:0;background:radial-gradient(ellipse at 40% 50%,var(--c),#05070d 85%);overflow:hidden}
.fpwall .big{position:absolute;left:-240px;top:-420px;width:1900px;height:1900px;opacity:.28}
.fpwall .big svg{width:100%;height:100%}
.fpwall .stripes{position:absolute;inset:0;background:repeating-linear-gradient(115deg,rgba(255,255,255,.05) 0 40px,transparent 40px 110px)}
.fpwall .mid{position:absolute;left:50%;top:400px;width:470px;height:470px;margin:-235px 0 0 -235px}
.fpwall .mid svg{width:100%;height:100%;filter:drop-shadow(0 30px 50px rgba(0,0,0,.6))}
.fpwall .nm{position:absolute;left:0;right:0;top:690px;text-align:center;font-family:'Anton';font-size:190px;line-height:1;color:#fff;text-transform:uppercase;
 transform:skewX(-9deg);text-shadow:0 10px 0 rgba(0,0,0,.35)}
.fpwall .sub{position:absolute;left:0;right:0;top:900px;text-align:center;font-family:'Mont';font-weight:900;font-style:italic;font-size:54px;color:#C8FF1E}
.fpscore,.fpfee,.fpcards{position:absolute;inset:0;overflow:hidden;background:#0b0b0d}
.fpsbg{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}
.fpscore .shade{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.85) 30%,rgba(0,0,0,.25))}
.fpscore .card{position:absolute;left:140px;top:170px;width:900px}
.fpscore .row{position:relative;display:flex;align-items:center;gap:56px;height:340px;border-bottom:6px solid rgba(255,255,255,.9)}
.fpscore .row:last-child{border-bottom:0}
.fpscore .box{width:280px;height:280px;background:#fff;border-radius:22px;padding:26px;box-shadow:0 20px 40px rgba(0,0,0,.5)}
.fpscore .box svg{width:100%;height:100%}
.fpscore .v{font-family:'Anton';font-size:300px;line-height:1;transform:skewX(-9deg);display:inline-block;text-shadow:0 10px 0 rgba(0,0,0,.4)}
.fpscore .x{position:absolute;left:380px;top:40px;width:330px;height:260px}
.fpscore .x:before,.fpscore .x:after{content:"";position:absolute;left:-10%;top:45%;width:120%;height:34px;background:#FF2B2B;border-radius:6px;transform:rotate(30deg);box-shadow:0 0 0 5px #fff}
.fpscore .x:after{transform:rotate(-30deg)}
.fpscore .ttl{position:absolute;right:120px;top:450px;width:700px;text-align:right;font-family:'Mont';font-weight:900;font-style:italic;font-size:96px;line-height:1;color:#fff;
 text-transform:uppercase;text-shadow:0 6px 0 rgba(0,0,0,.4)}
.fpfee .shade{position:absolute;inset:0;background:rgba(0,0,0,.55)}
.fpfee .pair{position:absolute;left:0;right:0;top:110px;display:flex;justify-content:center;align-items:center;gap:60px}
.fpfee .box{width:300px;height:300px;background:#fff;border-radius:26px;padding:28px;box-shadow:0 24px 50px rgba(0,0,0,.55)}
.fpfee .box svg{width:100%;height:100%}
.fpfee .arr{width:190px;height:96px}
.fpfee .arr path{fill:none;stroke:#C8FF1E;stroke-width:16;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:300}
.fpfee .lab{position:absolute;left:0;right:0;top:470px;text-align:center;font-family:'Mont';font-weight:900;font-style:italic;font-size:46px;letter-spacing:.12em;color:#fff}
.fpfee .fee{position:absolute;left:50%;top:560px;transform:translateX(-50%) rotate(-3deg);padding:0 70px}
.fpfee .fee .fpbr{position:absolute;left:-20px;top:40px;width:calc(100% + 40px);height:300px;transform-origin:0 50%}
.fpfee .fee b{position:relative;display:inline-block;font-family:'Anton';font-size:360px;line-height:1;color:#FFE81A;transform:skewX(-9deg);white-space:nowrap;
 text-shadow:0 12px 0 rgba(0,0,0,.45)}
.fpcards .glow{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 60%,rgba(200,255,30,.16),transparent 60%)}
.fpcards .pc{position:absolute;top:120px;height:840px;border-radius:34px;overflow:hidden;background:linear-gradient(170deg,var(--c),#0b0b0d 90%);
 box-shadow:0 0 0 6px rgba(255,255,255,.9),0 40px 80px rgba(0,0,0,.7)}
.fpcards .cm{position:absolute;left:50%;top:0;height:100%;width:auto;min-width:100%;transform-origin:50% 50%;translate:-50% 0;object-fit:cover}
.fpcards img.cm{width:100%;left:0;translate:0 0}
.fpcards video.cm{width:1493px;height:840px;left:50%;translate:-50% 0}
.fpcards .cbadge{position:absolute;left:12%;right:12%;top:120px;aspect-ratio:1}
.fpcards .cbadge svg{width:100%;height:100%;filter:drop-shadow(0 20px 40px rgba(0,0,0,.5))}
.fpcards .grad{position:absolute;left:0;right:0;bottom:0;height:55%;background:linear-gradient(transparent,var(--c) 80%)}
.fpcards .num{position:absolute;left:0;right:0;bottom:90px;text-align:center;font-family:'Anton';font-size:250px;line-height:1;color:#FFE81A;transform:skewX(-9deg);
 text-shadow:0 10px 0 rgba(0,0,0,.4)}
.fpcards .lb{position:absolute;left:0;right:0;bottom:36px;text-align:center;font-family:'Mont';font-weight:900;font-style:italic;font-size:40px;color:#fff;letter-spacing:.06em}
.fpcards .st{position:absolute;left:50%;top:44%;translate:-50% -50%;rotate:-10deg;font-family:'Mont';font-weight:900;font-style:italic;font-size:92px;color:#FF2B2B;
 border:9px solid #FF2B2B;border-radius:8px;padding:0 20px 6px;white-space:nowrap;background:rgba(0,0,0,.35)}
.fpcards .ttl{position:absolute;left:0;right:0;top:400px;text-align:center;font-family:'Anton';font-size:210px;line-height:.92;color:#fff;transform:skewX(-9deg);
 text-transform:uppercase;text-shadow:0 10px 0 rgba(0,0,0,.5),0 20px 60px rgba(0,0,0,.8)}
"""

THEME = {"accent": RED, "hl_h": "100%", "faces": [("Anton", "Anton-Regular.ttf", "400")], "css": CSS}

STYLE = {
    "name": "Footy Punch",
    "niche": "Football / soccer player stories",
    "tagline": "Fast football storytelling: colour vs B&W cuts, punch-ins, huge italic captions, crests, flags, fee cards, red stamps.",
    "description": "Player-story videos cut like the big football storytelling channels: 1-2.5 s shots that flip between full colour and "
                   "contrasty black & white with jump punch-ins, huge bold italic captions slammed on every key word, a red dashed circle "
                   "around the player, round flag badges for nationalities, our own drawn club crests, score and transfer-fee cards with "
                   "crest boxes and huge numbers, a red stamp word on B&W, split player cards with big numbers and lime / yellow stat "
                   "captions on a red brush stroke. Your channel name sits small top-left.",
    "templates": ["Colour / B&W footage + punch-ins", "Slam captions", "Lime stat on brush", "Red stamp word", "Dashed player circle",
                  "Crest pop", "Flag badges", "Crest wall", "Score card", "Transfer fee card", "Split player cards"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "1-2.5",
    "planner": """STYLE: FOOTY PUNCH (football player stories, fast storytelling)
Build as a timed scene list on the voice (words.json), every scene on its exact words, shots 1-2.5 s, footage of the exact club / player
named on each line (club kit colours must match the line). Templates (studio.motion after import):
- fp_shot(src, bw=True|False|switch_time, punch=[(at, scale)], shake=[at]) every footage cut; alternate colour and B&W; B&W for setbacks.
- fp_title(parts=[(text, at, colour)]) huge italic captions (place, year, age); fp_stat(words) lime/yellow stat on a red brush.
- fp_stamp(word, at) red stamp on B&W (REJECTED / EXCLU); fp_circle(x, y, r, to=) red dashed circle around the player in a wide shot.
- fp_crest(club, at) our drawn badge pops (clubs in CLUBS: initials + colours, add new ones there); fp_flags(codes, ats, keep, keep_at).
- fp_crestwall(club, name, at) full-frame club moment; fp_score(rows=[(club, value, at, colour)]) crest boxes + big numbers ('!' = red X);
  fp_fee(frm, to, value, at, prefix, suffix) transfer fee count-up; fp_cards(cards) split player cards with big numbers + stamps.
- fp_flash(t) on 1 cut in 3; fp_mark(channel) for the whole video. Never use another channel's footage, logo or name.
""",
}


def demo(hf):
    """preview = the Olise example (projects/olise/build_s1.py) when its clips exist"""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    clips = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "projects", "olise", "s1", "clips")
    fp_crestwall(ctx, 0, 1.6, "mci", "Manchester City", .5)
    if os.path.exists(os.path.join(clips, "rejected.mp4")):
        fp_shot(ctx, 1.6, 1.6, os.path.join(clips, "rejected.mp4"), bw=True, punch=[(2.2, 1.25)])
        fp_stamp(ctx, 1.6, 1.6, "REJECTED", 2.2)
    fp_fee(ctx, 3.2, 2.0, "rea", "cpl", 8, 3.7)
    fp_mark(ctx, 0, 5.2)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 5.2))
