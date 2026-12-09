# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 15 = MIDNIGHT PITCH - the talking-head offer short (research/clippers/clipper15: BREAKDOWN.md, a 44 s 9:16 creator pitch
reel): a speaker at a desk, cut every 1-3 s with full-screen navy "glow" stages and graphics laid ON the face. Rebuilt with our own
shapes, never the reference's brands / logos / product / copy.
  * stage = near-black navy with a royal-blue glow falling in from the top-left corner (no scanlines), one blue accent per video
  * type = Instrument Serif italic (small lead words) mixed with Inter (white / bold blue accent word), words blur-pop one by one,
    phrases can sit in a solid blue highlight box ("That [tells you]")
  * captions = plain white Inter SemiBold, 1-3 words, chest height, lowercase as spoken, optionally behind the speaker (matte)
  * on the face: red X + blue pill ("No plan"), a giant count-up number with a small blue pill ("700+ Clients"), the background
    REPLACED behind the speaker (light-blue wave stage + big word behind the head), a red burn tint with words behind the head,
    a white comment card as the call to action
  * transitions: zoom-blur, blue/violet light leak, navy swipe with a glowing edge

Used through studio/facecam.py with facecam.json "style": "clipper15" (theme "navy" | "plum"). Everything from studio/clipper1 also
works (same Kit / beats / params).

Text markup (kinetic / headlines): `_word_` = serif italic lead, `*word*` = bold accent colour, `[a few words]` = blue highlight box,
`|` = new line; markers may span words (`*pay for*`).
Devices (new, + every clipper1 device):
  kinetic       text (markup; default = the spoken words), y, size, list [..] + list_at [..] (chevron bullet rows), prop
                {"book": "Title", "sub": ..} | {"emoji": ".."} (slides in bottom-right)
  price_card    head (markup), plan, price, per, items [..] (+ items_at), button - small glass price tile that opens into a plan card
  gift_reveal   word ("Free"), tag ("!!"), emoji (optional; default = our own SVG gift box) - glass card, serif word snaps together,
                the gift rises, rays spin
  book_3d       title, sub, head (markup), kicker - our own 3D e-book turning in, light sweep over the cover
  dots_avatars  head (markup), label - three blue dots bounce and turn into avatar bubbles (our own SVG portraits)
  phone_notifs  head (markup), time, items [{t, sub}] (+ items_at) - light stage, tilted phone, notifications stack, pulse rings
  x_pill        (on the face) items [..], items_at [..], kind x|check, side right|left - red X spins in, blue pill slides out
  big_number    (on the face) from, to, prefix, suffix, label - giant white count-up at the chest + small blue pill on it
  bg_swap       (on the face, behind the speaker) text (markup), look wave|navy - new backdrop + giant word behind the head
  burn_tint     (on the face) text (markup, e.g. "_They_ *Burn out*") - red tint, embers, words behind the head
  comment_cta   (on the face) word, user, prop {"book": ..} | {"emoji": ..} - a white comment card "Comment WORD" slides in
Transitions: zoomblur · glow (light leak) · swipe (navy panel, glowing edge) + clipper1's (glitch -> zoomblur, blob -> glow,
diag -> swipe, so facecam's automatic choices stay in style).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re

from studio.clipper1 import *                      # noqa: F401,F403
from studio import clipper1 as _C1
from studio.clipper import esc

_rgba = _C1._rgba
FACES = _C1.FACES + [("C15Ser", "InstrumentSerif-Italic.ttf", "400"), ("C15T", "InterTight-400.ttf", "400"), ("C15T", "InterTight-600.ttf", "600"),
                     ("C15T", "InterTight-800.ttf", "800")]

THEMES = {
    "navy": dict(_C1._D, name="Midnight navy (navy-black, royal blue glow, serif italic + Inter)", bg0="#0B3BB0", bg1="#02040A", ac="#2F6BFF",
                 ac2="#A9C4FF", mu="#8E9BBA", lf="C15Ser", lw=400, af="C15T", aw=800, nf="C15T", pill="#123A9C", on="#FFFFFF",
                 red="#D7203A", light0="#E6EDFF", light1="#BFD0FF"),
    "plum": dict(_C1._D, name="Midnight plum (black-violet, violet glow)", bg0="#4A1BA8", bg1="#05030B", ac="#8B5CF6", ac2="#D9C8FF",
                 mu="#A79BC0", lf="C15Ser", lw=400, af="C15T", aw=800, nf="C15T", pill="#3B1C86", on="#FFFFFF",
                 red="#E0264A", light0="#F0E9FF", light1="#D6C6FF"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "navy"
    return dict(THEMES[k], id=k)


def tvars(th):
    return (_C1.tvars(th) + f";--scan:0;--red:{th.get('red', '#D7203A')};--l0:{th.get('light0', '#E6EDFF')};--l1:{th.get('light1', '#BFD0FF')};"
            f"--hl:{_rgba(th['ac'], .92)}")


class Kit(_C1.Kit):
    def __init__(self, hf, th="navy", *a, **k):
        super().__init__(hf, "neon", *a, **k)
        self.th = theme(th)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True):
    return _C1.emit(K, i, t, dur, inner, z=z, stage=stage, style=tvars(K.th) + ";" + style, cam=cam)


CSS = _C1.CSS + """
.c1bg{background:radial-gradient(85% 48% at 0% 0%,var(--bg0) 0%,rgba(0,0,0,0) 100%),radial-gradient(60% 40% at 100% 100%,rgba(30,60,160,.28),rgba(0,0,0,0) 100%),
  linear-gradient(180deg,#040917,var(--bg1))}
.c1scan{display:none}
.c1blob{opacity:.08!important}
.k15{position:absolute;left:40px;right:40px;text-align:center;line-height:1.08}
.k15 .ln{display:block;white-space:nowrap}
.k15 .w{display:inline-block;margin:0 .12em;font-family:'C15T';font-weight:600;color:#fff;letter-spacing:-.025em}
.k15 .s{font-family:'C15Ser';font-weight:400;letter-spacing:0;color:#fff}
.k15 .a{font-family:'C15T';font-weight:800;color:var(--ac);text-shadow:0 0 30px var(--acg)}
.k15 .hl{display:inline-block;position:relative;padding:0 .14em;margin:0 .06em}
.k15 .hl>i{position:absolute;inset:.02em -.02em -.06em;background:var(--hl);border-radius:4px;transform-origin:0 50%}
.k15 .hl .w{position:relative;color:#fff;font-weight:700}
.c15l{display:block;font-family:'C15T';font-weight:600;font-size:76px;line-height:1.06;color:#fff;letter-spacing:-.03em;
  text-shadow:0 3px 18px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.6)}
.c15glass{position:absolute;border-radius:44px;background:linear-gradient(160deg,rgba(60,110,255,.42),rgba(20,50,150,.22) 60%,rgba(10,30,90,.3));
  border:2px solid rgba(150,185,255,.55);box-shadow:0 40px 90px rgba(0,0,0,.55),inset 0 0 50px rgba(80,140,255,.25),0 0 80px rgba(47,107,255,.25)}
"""


# ================================================================ kinetic text (serif italic + Inter + highlight box)
def parse(text):
    """markup -> lines [[(word, kind, hl_group)]]: _x_ serif, *x* accent, [..] highlight box, | new line (markers may span words)"""
    lines, g = [], 0
    for ln in str(text).split("|"):
        toks, hl, mode = [], None, None
        for w in ln.split():
            if w.startswith("["):
                g += 1; hl = g; w = w[1:]
            close = w.endswith("]")
            if close:
                w = w[:-1]
            kind = mode or "sans"
            if w[:1] in "_*" and len(w) > 1:
                kind = "serif" if w[0] == "_" else "acc"
                if not (w.endswith(w[0]) and len(w) > 2):
                    mode = kind
                w = w[1:]
            if mode and w.endswith("_" if mode == "serif" else "*"):
                w = w[:-1]; kind = mode; mode = None
            elif w.endswith(("_", "*")) and len(w) > 1:
                w = w[:-1]
            toks.append((w, kind, hl))
            if close:
                hl = None
        lines.append(toks)
    return lines


def spoken_markup(K, t, dur):
    its = words_for(K, t, dur)
    return " ".join((f"*{w}*" if a else f"_{w}_") for w, _, a in its) if its else ""


def ktext(K, i, t, dur, text, y, size=104, lead=.05, step=None, color=None):
    """kinetic headline html at y (centre of the block), words blur-pop in order; returns html"""
    lines = parse(text)
    n = sum(len(l) for l in lines) or 1
    step = step if step is not None else min(.15, dur * .42 / n)
    out, k = "", 0
    for ln in lines:
        wl = sum(len(w) for w, _, _ in ln) + len(ln)
        fs = int(min(size, 980 / max(1, wl * .5)))
        html, k0, cur = "", k, None
        for w, kind, hl in ln:
            cls = "w" + (" s" if kind == "serif" else (" a" if kind == "acc" else ""))
            sz = fs * (1.12 if kind == "serif" else (1.25 if kind == "acc" else 1))
            sp = f'<span class="{cls}" id="{i}_k{k}" style="font-size:{sz:.0f}px{";color:" + color if color and kind == "sans" else ""}">{esc(w)}</span>'
            if hl != cur:
                if cur is not None:
                    html += "</span>"
                if hl is not None:
                    html += f'<span class="hl"><i id="{i}_hl{hl}"></i>'
                cur = hl
            html += sp
            tk = t + lead + k * step
            ft(K, f"#{i}_k{k}", tk, {"opacity": 0, "y": 34, "scale": .9, "filter": "blur(10px)"},
               {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
            if hl is not None and (k == k0 or html.endswith(f'<i id="{i}_hl{hl}"></i>' + sp)):
                ft(K, f"#{i}_hl{hl}", tk + .06, {"scaleX": 0}, {"scaleX": 1, "duration": .26, "ease": "power3.out"})
            k += 1
        if cur is not None:
            html += "</span>"
        out += f'<span class="ln">{html}</span>'
    return f'<div class="k15" style="top:{y}px;transform:translateY(-50%)">{out}</div>'


def chevron_rows(K, i, t, dur, items, at, x=250, y=700, fs=60):
    ts = items_times(K, t, dur, len(items), at, lead=.5, span=.75)
    out = ""
    for k, (it, tk) in enumerate(zip(items, ts)):
        out += (f'<div class="c1a" id="{i}_r{k}" style="left:{x}px;top:{y + k * fs * 1.45:.0f}px;font-family:C15T;font-weight:500;font-size:{fs}px;color:#fff;'
                f'white-space:nowrap;opacity:0;letter-spacing:-.02em"><svg width="{fs * .5:.0f}" height="{fs * .62:.0f}" viewBox="0 0 10 14" style="margin-right:22px">'
                f'<path d="M2 1.5 L8 7 L2 12.5" fill="none" stroke="var(--ac)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>{esc(it)}</div>')
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "x": -40, "filter": "blur(8px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
        K.sfx(tk, "pop", .12)
    return out


def book_html(i, title="Starter Kit", sub="From zero to your first win", w=460, h=640, accent="var(--ac)"):
    words = title.upper().split()
    half = max(1, len(words) // 2)
    t1, t2 = " ".join(words[:half]), " ".join(words[half:])
    d = 34
    return (f'<div id="{i}_bk" style="position:relative;width:{w}px;height:{h}px;transform-style:preserve-3d">'
            f'<div style="position:absolute;inset:0;transform:translateZ(-{d // 2}px);background:#0B0B0E;border-radius:6px"></div>'
            f'<div style="position:absolute;top:4px;bottom:4px;left:{w - d // 2}px;width:{d}px;transform:rotateY(90deg);'
            f'background:repeating-linear-gradient(90deg,#F4F4F4 0 3px,#D9D9D9 3px 4px)"></div>'
            f'<div style="position:absolute;left:4px;right:4px;top:{h - d // 2}px;height:{d}px;transform:rotateX(90deg);'
            f'background:repeating-linear-gradient(0deg,#F4F4F4 0 3px,#D5D5D5 3px 4px)"></div>'
            f'<div style="position:absolute;inset:0;transform:translateZ({d // 2}px);border-radius:6px;overflow:hidden;'
            f'background:linear-gradient(160deg,#1C1D24,#09090C 70%);box-shadow:inset 0 0 0 2px rgba(255,255,255,.06);text-align:center;font-family:C15T">'
            f'<div style="margin:{h * .12:.0f}px auto 0;width:70px;height:70px;border-radius:18px;background:{accent};box-shadow:0 0 30px {accent}"></div>'
            f'<div style="margin-top:{h * .07:.0f}px;font-weight:900;font-style:italic;font-size:{min(84, int(w * 1.5 / max(len(t1), 1))):.0f}px;'
            f'line-height:.95;color:#fff;letter-spacing:-.02em">{esc(t1)}</div>'
            f'<div style="font-weight:900;font-style:italic;font-size:{min(84, int(w * 1.5 / max(len(t2), 1))):.0f}px;line-height:.95;color:{accent};'
            f'letter-spacing:-.02em">{esc(t2)}</div>'
            f'<div style="margin:24px 50px 0;font-weight:500;font-size:22px;color:#B8BDCC">{esc(sub)}</div>'
            f'<div id="{i}_sw" style="position:absolute;top:-20%;bottom:-20%;left:-60%;width:40%;transform:rotate(18deg);'
            f'background:linear-gradient(90deg,transparent,rgba(255,255,255,.22),transparent)"></div></div></div>')


def gift_svg(i, size=340):
    """our own glossy gift box (SVG gradients, ribbon, soft highlight) - no emoji / clip-art"""
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 200 200" style="overflow:visible;filter:drop-shadow(0 30px 34px rgba(0,0,0,.5))"><defs>'
            f'<linearGradient id="{i}gb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B57BFF"/><stop offset=".55" stop-color="#7A3CF0"/>'
            f'<stop offset="1" stop-color="#4B1BB0"/></linearGradient><linearGradient id="{i}gs" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5A22C8"/>'
            f'<stop offset="1" stop-color="#3A1190"/></linearGradient><linearGradient id="{i}gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3E8FF"/>'
            f'<stop offset="1" stop-color="#C9A8FF"/></linearGradient><linearGradient id="{i}gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D2A9FF"/>'
            f'<stop offset="1" stop-color="#8F55F5"/></linearGradient></defs>'
            f'<path d="M38 92 L112 104 L112 186 L38 170 Z" fill="url(#{i}gb)"/><path d="M112 104 L166 90 L166 170 L112 186 Z" fill="url(#{i}gs)"/>'
            f'<path d="M30 74 L112 86 L174 72 L92 62 Z" fill="url(#{i}gl)"/><path d="M30 74 L112 86 L112 106 L30 93 Z" fill="#A66BFF"/>'
            f'<path d="M112 86 L174 72 L174 90 L112 106 Z" fill="#6A2EDB"/>'
            f'<path d="M66 68 L84 70 L84 176 L66 172 Z" fill="url(#{i}gr)"/><path d="M128 82 L144 78 L144 178 L128 182 Z" fill="#B992FF"/>'
            f'<path d="M100 66 C 70 20, 40 40, 66 62 C 80 72, 96 70, 100 66 Z" fill="url(#{i}gr)"/>'
            f'<path d="M104 66 C 140 22, 170 44, 140 64 C 126 72, 110 70, 104 66 Z" fill="#E3D0FF"/>'
            f'<ellipse cx="102" cy="66" rx="12" ry="8" fill="#F6EEFF"/>'
            f'<path d="M44 98 L60 100 L60 150 L44 146 Z" fill="#fff" opacity=".18"/></svg>')


def avatar_svg(i, k, size=180):
    """our own flat-shaded portrait bubble (head + shoulders, varied hair / skin) - no emoji"""
    skin = ["#C98B63", "#F1C7A5", "#8D5A3B"][k % 3]; hair = ["#1E1A18", "#6B3E1F", "#0E0C0B"][k % 3]
    top = ['<path d="M62 70 C 60 40, 140 36, 138 72 C 130 56, 74 54, 62 70Z"', '<path d="M58 84 C 50 30, 150 30, 142 86 C 140 60, 120 50, 100 52 C 80 50, 62 60, 58 84Z"',
           '<path d="M64 66 C 70 46, 130 44, 136 66 C 120 58, 84 58, 64 66Z"'][k % 3]
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 200 200"><defs><linearGradient id="{i}av{k}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#3D63D8"/><stop offset="1" stop-color="#14286B"/></linearGradient></defs>'
            f'<rect width="200" height="200" fill="url(#{i}av{k})"/>'
            f'<path d="M30 200 C 36 150, 70 136, 100 136 C 130 136, 164 150, 170 200 Z" fill="{["#F2F4FA", "#1F2430", "#3E6FD8"][k % 3]}"/>'
            f'<rect x="88" y="112" width="24" height="30" rx="8" fill="{skin}"/><ellipse cx="100" cy="86" rx="36" ry="42" fill="{skin}"/>'
            f'{top} fill="{hair}"/>'
            f'<ellipse cx="86" cy="88" rx="3.6" ry="4.4" fill="#1A1412"/><ellipse cx="114" cy="88" rx="3.6" ry="4.4" fill="#1A1412"/>'
            f'<path d="M88 106 Q 100 116 112 106" fill="none" stroke="#5A2E22" stroke-width="3.4" stroke-linecap="round"/></svg>')


def prop_html(K, i, prop, w=380, h=530):
    if not prop:
        return ""
    if prop.get("book"):
        return book_html(i + "p", prop["book"], prop.get("sub", ""), w, h)
    return K.emoji(prop["emoji"], w) if prop.get("emoji") else ""


# ================================================================ devices: stages
def kinetic(K, t, dur, text=None, y=None, size=110, list=None, list_at=None, prop=None, at=None, **p):
    i = K.uid("kn")
    text = text or spoken_markup(K, t, dur) or "..."
    y = y or (360 if list else (820 if prop else 900))
    inner = ktext(K, i, t, dur, text, y, size)
    if list:
        inner += chevron_rows(K, i, t, dur, list, list_at or at, y=y + 150)
    if prop:
        inner += (f'<div class="c1a" id="{i}_pr" style="right:-60px;top:{1240 if list else 1150}px;perspective:1600px">'
                  f'<div id="{i}_pi" style="transform:rotateZ(-22deg) rotateY(-24deg) rotateX(8deg);transform-style:preserve-3d">{prop_html(K, i, prop)}</div></div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": 1.05, "duration": dur, "ease": "none"})
    if prop:
        ft(K, f"#{i}_pr", t + .15, {"x": 420, "y": 300, "opacity": 0}, {"x": 0, "y": 0, "opacity": 1, "duration": .55, "ease": "expo.out"})
        ft(K, f"#{i}_pr", t + .7, {"y": 0}, {"y": -24, "duration": 1.2, "yoyo": True, "repeat": max(1, int(dur / 1.2)), "ease": "sine.inOut"})
    K.sfx(t, "whoosh", .16)
    return i


def price_card(K, t, dur, head="content _creation_", plan="Starter", price="$500", per="/ month", items=None, button="Get started", at=None, **p):
    i = K.uid("pc"); items = items or ["Brand kit", "Banner designs", "5 content templates", "Strategy guide"]
    x0, y0, cw, chh = 170, 560, 740, 900
    ts = items_times(K, t + .55, max(.4, dur - .75), len(items), at, lead=.05, span=.6)
    rows = "".join(f'<div id="{i}_r{k}" style="display:flex;align-items:center;gap:22px;margin-top:26px;opacity:0;font-family:C15T;font-weight:500;font-size:34px;color:#E8EEFF">'
                   f'<div style="flex:none;width:44px;height:44px;border-radius:10px;background:var(--ac);display:flex;align-items:center;justify-content:center">'
                   f'<svg width="30" height="30" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" '
                   f'stroke-linejoin="round"/></svg></div>{esc(it)}</div>' for k, it in enumerate(items))
    inner = ktext(K, i, t, dur, head, 330, 92) if head else ""
    inner += (f'<div class="c1a" id="{i}_o" style="left:{x0 - 34}px;top:{y0 - 34}px;width:{cw + 68}px;height:{chh + 68}px;border-radius:56px;'
              f'border:2px solid rgba(120,160,255,.35);background:rgba(20,40,110,.18)"></div>'
              f'<div class="c15glass" id="{i}_k" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;padding:56px 60px;font-family:C15T">'
              f'<div id="{i}_pl" style="font-weight:500;font-size:46px;color:var(--ac2);opacity:0">{esc(plan)}</div>'
              f'<div style="height:110px"></div><div style="height:2px;background:rgba(170,200,255,.4);margin:18px 0 10px"></div>{rows}'
              f'<div id="{i}_b" style="position:absolute;left:60px;right:60px;bottom:56px;height:104px;border-radius:999px;background:var(--ac);'
              f'display:flex;align-items:center;justify-content:center;font-weight:700;font-size:40px;color:#fff;box-shadow:0 0 40px var(--acg);opacity:0">'
              f'{esc(button)} &#8594;</div></div>'
              f'<div class="c1a" id="{i}_p" style="left:{x0 + 60}px;top:{y0 + 130}px;font-family:C15T;font-weight:800;font-size:96px;color:#fff;'
              f'letter-spacing:-.03em;white-space:nowrap;transform-origin:0 50%">{esc(price)}<span id="{i}_pe" style="font-size:40px;font-weight:500;'
              f'margin-left:12px;opacity:0">{esc(per)}</span></div>')
    emit(K, i, t, dur, inner)
    te = t + .5
    # small square tile with the price -> opens into the plan card
    ft(K, f"#{i}_k", t, {"clipPath": "inset(30% 22% 40% 22% round 44px)", "scale": .7, "opacity": 0, "filter": "blur(10px)"},
       {"clipPath": "inset(30% 22% 40% 22% round 44px)", "scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    to(K, f"#{i}_k", te, {"clipPath": "inset(0% 0% 0% 0% round 44px)", "duration": .38, "ease": "expo.inOut"})
    ft(K, f"#{i}_o", te + .2, {"opacity": 0, "scale": .94}, {"opacity": 1, "scale": 1, "duration": .35, "ease": "power2.out"})
    ft(K, f"#{i}_p", t, {"x": 140 - 60 + 40, "y": 330, "scale": 1.15, "opacity": 0}, {"x": 140 - 60 + 40, "y": 330, "scale": 1.15, "opacity": 1, "duration": .25})
    to(K, f"#{i}_p", te, {"x": 0, "y": 0, "scale": 1, "duration": .38, "ease": "expo.inOut"})
    ft(K, f"#{i}_pe", te + .3, {"opacity": 0, "x": -10}, {"opacity": 1, "x": 0, "duration": .2})
    ft(K, f"#{i}_pl", te + .25, {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0, "duration": .25})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0, "duration": .24, "ease": "power2.out"})
        K.sfx(tk, "pop", .1)
    tb = min(t + dur - .35, ts[-1] + .25 if ts else te + .6)
    ft(K, f"#{i}_b", tb, {"opacity": 0, "scale": .8}, {"opacity": 1, "scale": 1, "duration": .3, "ease": "back.out(2)"})
    ft(K, f"#{i}_c", t, {"scale": 1.04}, {"scale": 1.0, "duration": dur, "ease": "none"})
    K.sfx(t, "whoosh", .18); K.sfx(te, "whoosh", .14)
    return i


def gift_reveal(K, t, dur, word="Free", emoji=None, tag="!!", **p):
    i = K.uid("gr"); cy = 960
    rays_ = (f'<div class="c1a" id="{i}_ry" style="left:-460px;top:{cy - 1000}px;width:2000px;height:2000px;opacity:.55;'
             f'background:repeating-conic-gradient(from 0deg,rgba(40,90,255,.55) 0deg 6deg,transparent 6deg 18deg);'
             f'-webkit-mask-image:radial-gradient(circle,#000 10%,transparent 55%);mask-image:radial-gradient(circle,#000 10%,transparent 55%)"></div>')
    letters = "".join(f'<span class="c1w" style="margin:0" id="{i}_L{k}">{esc(ch)}</span>' for k, ch in enumerate(word))
    fs = int(min(300, 1150 / max(len(word), 1)))
    inner = (rays_ + f'<div class="c15glass" id="{i}_k" style="left:230px;top:{cy - 380}px;width:620px;height:760px;border-radius:56px"></div>'
             f'<div class="c1a" id="{i}_w" style="left:0;right:0;top:{cy - 210}px;text-align:center;font-family:C15Ser;font-size:{fs}px;line-height:1;'
             f'color:#5B8CFF;text-shadow:0 0 40px rgba(60,110,255,.6);white-space:nowrap">{letters}</div>'
             f'<div class="c1a" id="{i}_g" style="left:0;right:0;top:{cy - 40}px;text-align:center">{K.emoji(emoji, 330) if emoji else gift_svg(i, 340)}</div>')
    if tag:
        inner += (f'<div class="c1a" id="{i}_t" style="left:740px;top:{cy - 470}px;padding:10px 26px;background:var(--ac);color:#fff;font-family:C15T;'
                  f'font-weight:900;font-style:italic;font-size:76px;line-height:1;transform:rotate(18deg);box-shadow:0 0 40px var(--acg)">{esc(tag)}</div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_ry", t, {"rotation": 0, "opacity": 0}, {"rotation": 40, "opacity": .55, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_k", t, {"scale": .6, "opacity": 0, "rotationY": 30, "filter": "blur(12px)"},
       {"scale": 1, "opacity": 1, "rotationY": 0, "filter": "blur(0px)", "duration": .38, "ease": "power3.out"})
    mid = (len(word) - 1) / 2
    for k in range(len(word)):
        ft(K, f"#{i}_L{k}", t + .12 + k * .03, {"x": (k - mid) * 90, "opacity": 0, "filter": "blur(12px)"},
           {"x": 0, "opacity": 1, "filter": "blur(0px)", "duration": .5, "ease": "expo.out"})
    ft(K, f"#{i}_g", t + .3, {"y": 260, "scale": .4, "opacity": 0}, {"y": 0, "scale": 1, "opacity": 1, "duration": .45, "ease": "back.out(1.7)"})
    ft(K, f"#{i}_g", t + .75, {"y": 0}, {"y": -18, "duration": .8, "yoyo": True, "repeat": max(1, int(dur / .8)), "ease": "sine.inOut"})
    if tag:
        ft(K, f"#{i}_t", t + .45, {"scale": 0, "rotation": -30}, {"scale": 1, "rotation": 18, "duration": .32, "ease": "back.out(2.5)"})
    K.sfx(t, "whoosh", .18); K.sfx(t + .3, "pop", .22)
    return i


def book_3d(K, t, dur, title="Starter Kit", sub="From zero to your first win", head="_I built a_ simple *E-Book*", kicker=None, **p):
    i = K.uid("bk")
    inner = ktext(K, i, t, dur, head, 300, 100) if head else ""
    inner += (f'<div class="c1a" style="left:0;right:0;top:560px;height:900px;perspective:1800px;display:flex;align-items:center;justify-content:center">'
              f'<div id="{i}_r" style="transform-style:preserve-3d">{book_html(i, title, sub, 520, 720)}</div></div>'
              f'<div class="c1a" style="left:240px;top:1500px;width:600px;height:60px;border-radius:50%;background:rgba(0,0,0,.6);filter:blur(24px)"></div>')
    if kicker:
        inner += f'<div class="c1a" id="{i}_kk" style="left:0;right:0;top:1600px;text-align:center;font-family:C15T;font-weight:500;font-size:44px;color:var(--mu)">{esc(kicker)}</div>'
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_r", t, {"rotationY": -75, "rotationX": 22, "rotationZ": -8, "y": 160, "opacity": 0, "scale": .8},
       {"rotationY": -24, "rotationX": 10, "rotationZ": -4, "y": 0, "opacity": 1, "scale": 1, "duration": .6, "ease": "power3.out"})
    to(K, f"#{i}_r", t + .6, {"rotationY": -14, "rotationX": 6, "duration": max(.3, dur - .6), "ease": "sine.inOut"})
    ft(K, f"#{i}_sw", t + .45, {"x": 0}, {"x": 900, "duration": .8, "ease": "power2.inOut"})
    if kicker:
        blur_in(K, f"#{i}_kk", t + .5)
    K.sfx(t, "whoosh", .2)
    return i


def dots_avatars(K, t, dur, head="_Just the actual_ *Strategy*", avatars=None, label="creators use", **p):
    i = K.uid("da"); av = list(avatars or ["", "", ""])[:3] + ["", "", ""]
    pos = [(400, 1080), (540, 960), (680, 1080)]
    inner = ktext(K, i, t, dur, head, 640, 120) if head else ""
    for k, (x, y) in enumerate(pos):
        inner += (f'<div class="c1a" id="{i}_d{k}" style="left:{x - 110}px;top:{y - 110}px;width:220px;height:220px;border-radius:50%;background:var(--ac);'
                  f'box-shadow:0 0 40px var(--acg);overflow:hidden;display:flex;align-items:center;justify-content:center;border:5px solid var(--ac)">'
                  f'<div id="{i}_a{k}" style="opacity:0;width:100%;height:100%;display:flex;align-items:center;justify-content:center;'
                  f'">{avatar_svg(i, k, 220)}</div></div>')
    if label:
        inner += f'<div class="c1a" id="{i}_lb" style="left:0;right:0;top:1290px;text-align:center;font-family:C15Ser;font-size:64px;color:#DDE6FF">{esc(label)}</div>'
    emit(K, i, t, dur, inner)
    tm = t + min(.75, dur * .45)
    for k in range(3):
        ft(K, f"#{i}_d{k}", t + .05 + k * .07, {"scale": .25, "opacity": 0, "y": 80}, {"scale": .42, "opacity": 1, "y": 0, "duration": .3, "ease": "back.out(2.4)"})
        ft(K, f"#{i}_d{k}", t + .4 + k * .07, {"y": 0}, {"y": -40, "duration": .16, "yoyo": True, "repeat": 1, "ease": "power2.out"})
        to(K, f"#{i}_d{k}", tm + k * .06, {"scale": 1, "duration": .35, "ease": "back.out(1.8)"})
        ft(K, f"#{i}_a{k}", tm + k * .06 + .05, {"opacity": 0, "scale": .6}, {"opacity": 1, "scale": 1, "duration": .3, "ease": "power2.out"})
        K.sfx(tm + k * .06, "pop", .12)
    if label:
        blur_in(K, f"#{i}_lb", tm + .2)
    return i


def phone_notifs(K, t, dur, head="_My clients_ *pay for*", time="1:47", items=None, at=None, **p):
    i = K.uid("pn"); items = items or [{"t": "Payment received", "sub": "+$1,500.00"}, {"t": "Payment received", "sub": "+$750.00"},
                                         {"t": "Payment received", "sub": "+$500.00"}]
    items = [x if isinstance(x, dict) else {"t": x} for x in items]
    ts = items_times(K, t + .35, max(.4, dur - .5), len(items), at, lead=.05, span=.7)
    pw, ph = 600, 1180; px, py = 240, 560
    notes = "".join(f'<div id="{i}_n{k}" style="margin:0 28px 18px;padding:22px 26px;border-radius:30px;background:rgba(255,255,255,.82);display:flex;gap:20px;'
                    f'align-items:center;opacity:0;box-shadow:0 10px 24px rgba(20,30,90,.25)"><div style="flex:none;width:64px;height:64px;border-radius:16px;'
                    f'background:var(--ac);color:#fff;font-family:C15T;font-weight:900;font-size:38px;display:flex;align-items:center;justify-content:center">$</div>'
                    f'<div style="font-family:C15T;line-height:1.2"><div style="font-weight:700;font-size:28px;color:#111">{esc(it["t"])}</div>'
                    f'<div style="font-weight:500;font-size:26px;color:#444">{esc(it.get("sub", ""))}</div></div></div>' for k, it in enumerate(items))
    rings = "".join(f'<div class="c1a" id="{i}_rg{k}" style="left:{540 - 420}px;top:{1180 - 420}px;width:840px;height:840px;border-radius:50%;'
                    f'border:70px solid {_rgba(K.th["ac"], .22)};opacity:0"></div>' for k in range(2))
    inner = (f'<div class="c1a" style="inset:0;background:linear-gradient(170deg,var(--l0) 0%,var(--l1) 55%,{K.th["ac"]} 130%)"></div>' + rings
             + (ktext(K, i, t, dur, head, 300, 104, color="#14204A") if head else "")
             + f'<div class="c1a" style="left:{px}px;top:{py}px;perspective:1800px"><div id="{i}_ph" style="width:{pw}px;height:{ph}px;border-radius:90px;'
             f'background:#0E0F14;padding:16px;box-shadow:0 60px 120px rgba(20,30,90,.45),inset 0 0 0 3px #3A3D48">'
             f'<div style="position:relative;width:100%;height:100%;border-radius:76px;overflow:hidden;background:radial-gradient(120% 70% at 50% 80%,#6B4BFF,#1F3BB8 45%,#0A1748)">'
             f'<div style="position:absolute;left:50%;top:22px;width:170px;height:46px;margin-left:-85px;border-radius:30px;background:#000"></div>'
             f'<div style="text-align:center;padding-top:120px;font-family:C15T;color:#fff"><div style="font-weight:500;font-size:30px;opacity:.85">Monday</div>'
             f'<div style="font-weight:700;font-size:150px;line-height:1;letter-spacing:-.04em">{esc(time)}</div></div>'
             f'<div style="margin-top:40px">{notes}</div></div></div></div>')
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_ph", t, {"rotationX": 30, "rotationZ": -20, "rotationY": 20, "y": 500, "opacity": 0},
       {"rotationX": 10, "rotationZ": -8, "rotationY": 10, "y": 0, "opacity": 1, "duration": .55, "ease": "power3.out"})
    to(K, f"#{i}_ph", t + .55, {"rotationZ": -4, "rotationX": 6, "duration": max(.3, dur - .55), "ease": "sine.inOut"})
    for k in range(2):
        ft(K, f"#{i}_rg{k}", t + .3 + k * .5, {"scale": .5, "opacity": .9}, {"scale": 1.4, "opacity": 0, "duration": 1.2, "repeat": max(0, int(dur / 1.2)), "ease": "power1.out"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_n{k}", tk, {"opacity": 0, "y": -60, "scale": .9}, {"opacity": 1, "y": 0, "scale": 1, "duration": .3, "ease": "back.out(1.6)"})
        K.sfx(tk, "money" if k == 0 else "pop", .16)
    K.sfx(t, "whoosh", .18)
    return i


# ================================================================ devices: on the face
def x_pill(K, t, dur, items=None, at=None, kind="x", side="right", y=1180, **p):
    i = K.uid("xp"); items = list(items or ["No plan"])
    ts = items_times(K, t, dur, len(items), at, lead=.02, span=.8)
    col = "var(--red)" if kind == "x" else "#1FB35B"
    icon = ('<path d="M7 7 L17 17 M17 7 L7 17" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/>' if kind == "x" else
            '<path d="M5.5 12.5l4.5 4.5L18.5 7.5" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')
    inner = ""
    for k, (txt, tk) in enumerate(zip(items, ts)):
        r = side == "right" if k % 2 == 0 else side != "right"        # alternate sides like the reference
        pw = int(len(txt) * 34 + 150)
        cxx = 540 - (pw + 160) // 2
        circ = (f'<div id="{i}_c{k}" style="position:absolute;{"left" if r else "right"}:0;top:0;width:160px;height:160px;border-radius:50%;background:{col};'
                f'border:5px solid #fff;box-shadow:0 10px 30px rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;z-index:2">'
                f'<svg width="96" height="96" viewBox="0 0 24 24">{icon}</svg></div>')
        pill = (f'<div id="{i}_p{k}" style="position:absolute;{"left" if r else "right"}:110px;top:24px;height:112px;width:{pw}px;border-radius:999px;'
                f'background:{_rgba(K.th["pill"], .78)};border:4px solid var(--ac2);box-shadow:0 10px 30px rgba(0,0,0,.35);display:flex;align-items:center;'
                f'{"padding-left:80px" if r else "padding-right:80px;justify-content:flex-end"};padding-{"right" if r else "left"}:36px;font-family:C15T;font-weight:600;'
                f'font-size:60px;letter-spacing:-.03em;color:#fff;white-space:nowrap;backdrop-filter:blur(6px)">{esc(txt)}</div>')
        inner += f'<div class="c1a" id="{i}_g{k}" style="left:{cxx}px;top:{y - 80}px;width:{pw + 160}px;height:160px;opacity:0">{pill}{circ}</div>'
        st(K, f"#{i}_g{k}", tk, {"opacity": 1})
        ft(K, f"#{i}_c{k}", tk, {"scale": 0, "rotation": -200}, {"scale": 1, "rotation": 0, "duration": .32, "ease": "back.out(1.8)"})
        ft(K, f"#{i}_p{k}", tk + .12, {"clipPath": f"inset(0 {'100%' if r else '0'} 0 {'0' if r else '100%'} round 999px)" if True else ""},
           {"clipPath": "inset(0 0% 0 0% round 999px)", "duration": .3, "ease": "power3.out"})
        if k + 1 < len(ts):
            to(K, f"#{i}_g{k}", ts[k + 1] - .12, {"opacity": 0, "y": -50, "filter": "blur(8px)", "duration": .12})
        K.sfx(tk, "impact" if kind == "x" else "pop", .16)
    emit(K, i, t, dur, inner, z=30, stage=False)
    to(K, f"#{i}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    return i


def big_number(K, t, dur, to_=None, prefix="", suffix="+", label="Clients", y=1110, **p):
    i = K.uid("bn"); a = float(p.get("from", 0)); b = float(p.get("to", to_ if to_ is not None else 700))
    final = f"{prefix}{int(b):,}{suffix}"
    fs = int(min(330, 1700 / max(len(final), 1)))
    inner = (f'<div class="c1a" id="{i}_n" style="left:0;right:0;top:{y - fs * .55:.0f}px;text-align:center;font-family:C15T;font-weight:800;'
             f'font-size:{fs}px;line-height:1.1;color:#fff;letter-spacing:-.05em;text-shadow:0 10px 40px rgba(0,0,0,.45)">{esc(prefix)}<span id="{i}_v">{int(a):,}</span>{esc(suffix)}</div>')
    if label:
        inner += (f'<div class="c1a" style="left:0;right:0;top:{y - 40}px;text-align:center"><span id="{i}_l" style="display:inline-block;padding:10px 34px;'
                  f'border-radius:999px;background:var(--ac);color:#fff;font-family:C15T;font-weight:600;font-size:52px;letter-spacing:-.02em;'
                  f'box-shadow:0 10px 30px rgba(0,0,0,.35),0 0 30px var(--acg);transform:rotate(-4deg)">{esc(label)}</span></div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_n", t, {"scale": 1.4, "opacity": 0, "filter": "blur(16px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .26, "ease": "power3.out"})
    run = max(.4, min(.9, dur - .5))
    J(K, f'(function(){{var o={{v:{a}}};tl.to(o,{{v:{b},duration:{run:.2f},ease:"power2.out",onUpdate:function(){{var e=document.querySelector("#{i}_v");'
         f'if(e)e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t + .05:.3f});}})();')
    if label:
        ft(K, f"#{i}_l", t + .3, {"scale": 0, "rotation": -20}, {"scale": 1, "rotation": -4, "duration": .3, "ease": "back.out(2.4)"})
    to(K, f"#{i}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    K.sfx(t, "whoosh", .16); K.sfx(t + .05 + run, "pop", .2)
    return i


def bg_swap(K, t, dur, text=None, look="wave", y=330, **p):
    """a new backdrop BEHIND the speaker (z between the face video and the person matte), giant word behind the head"""
    i = K.uid("bs"); text = text or spoken_markup(K, t, dur).replace("_", "") or "..."
    if look == "wave":
        bg = (f'<div class="c1a" style="inset:0;background:linear-gradient(180deg,#F2F6FF,var(--l0) 40%,var(--l1))"></div>'
              f'<svg class="c1a" id="{i}_wv" style="left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">'
              f'<path d="M150 0 C 300 260, 120 520, 330 760 C 470 920, 420 1180, 380 1920 L 720 1920 C 680 1200, 640 920, 760 760 C 960 520, 780 260, 930 0 Z" '
              f'fill="{_rgba(K.th["ac"], .55)}"/><path d="M260 0 C 380 240, 250 480, 420 720 C 520 880, 500 1200, 470 1920 L 620 1920 C 600 1200, 580 900, 660 720 '
              f'C 820 480, 700 240, 820 0 Z" fill="{_rgba(K.th["ac"], .75)}"/></svg>')
        tcol = "#FFFFFF"
    else:
        bg = '<div class="c1bg"></div>'
        tcol = "#FFFFFF"
    inner = (f'<div class="c1a" id="{i}_b" style="inset:0;-webkit-mask-image:linear-gradient(#000 74%,transparent 83%);mask-image:linear-gradient(#000 74%,transparent 83%)">'
             f'{bg}</div>' + ktext(K, i, t, dur, text, y, 190, step=.12, color=tcol))
    emit(K, i, t, dur, inner, z=4, stage=False)
    ft(K, f"#{i}_b", t, {"opacity": 0}, {"opacity": 1, "duration": .14})
    if look == "wave":
        ft(K, f"#{i}_wv", t, {"y": 700, "scaleX": .6}, {"y": 0, "scaleX": 1, "duration": .45, "ease": "expo.out"})
        ft(K, f"#{i}_wv", t + .45, {"x": 0}, {"x": 26, "duration": 1.0, "yoyo": True, "repeat": max(1, int(dur)), "ease": "sine.inOut"})
    to(K, f"#{i}", t + dur - .12, {"opacity": 0, "duration": .12})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    K.sfx(t, "whoosh", .2)
    return i


def burn_tint(K, t, dur, text="_They_ *Burn out*", y=360, **p):
    i = K.uid("bt"); rnd = random.Random(int(t * 13))
    tint = (f'<div class="c1a" id="{i}_w" style="inset:0;background:radial-gradient(90% 60% at 50% 70%,#FF3B1F,#7A0710 60%,#200004);mix-blend-mode:multiply;opacity:0"></div>'
            f'<div class="c1a" id="{i}_g" style="left:-100px;right:-100px;bottom:-200px;height:900px;background:radial-gradient(60% 50% at 50% 100%,rgba(255,90,20,.65),transparent 70%);'
            f'mix-blend-mode:screen;opacity:0"></div>')
    emb = "".join(f'<i class="c1a" id="{i}_e{k}" style="left:{rnd.uniform(60, 1020):.0f}px;top:{rnd.uniform(1300, 1900):.0f}px;width:{rnd.choice([6, 9, 12])}px;'
                  f'height:{rnd.choice([6, 9, 12])}px;border-radius:50%;background:#FFB347;box-shadow:0 0 14px #FF6A00;opacity:0;mix-blend-mode:screen"></i>' for k in range(22))
    emit(K, i, t, dur, tint + emb, z=31, stage=False)
    ft(K, f"#{i}_w", t, {"opacity": 0}, {"opacity": .78, "duration": .2})
    ft(K, f"#{i}_g", t, {"opacity": 0}, {"opacity": 1, "duration": .3})
    ft(K, f"#{i}_g", t + .3, {"opacity": 1}, {"opacity": .6, "duration": .25, "yoyo": True, "repeat": max(1, int(dur / .25)), "ease": "sine.inOut"})
    for k in range(22):
        t0 = t + rnd.uniform(0, max(.1, dur - .9))
        ft(K, f"#{i}_e{k}", t0, {"opacity": 0, "y": 0, "x": 0}, {"opacity": 1, "y": -rnd.uniform(500, 1000), "x": rnd.uniform(-80, 80), "duration": rnd.uniform(.8, 1.4), "ease": "power1.out"})
        to(K, f"#{i}_e{k}", t0 + .7, {"opacity": 0, "duration": .3})
    j = K.uid("btw")
    words = ktext(K, j, t + .05, dur, text, y, 190, step=.14).replace('class="k15"', 'class="k15" style="filter:drop-shadow(0 0 30px rgba(255,40,20,.6))"', 1)
    words = words.replace("var(--ac)", "#FF2A2A")
    emit(K, j, t, dur, f'<div style="--ac:#FF2A2A;--acg:rgba(255,40,40,.7)">{words}</div>', z=4, stage=False)
    for x in (i, j):
        to(K, f"#{x}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    K.sfx(t, "impact", .22)
    return i


def comment_cta(K, t, dur, word="GUIDE", user="username", prop=None, y=1060, **p):
    i = K.uid("cc"); prop = prop if prop is not None else {"book": "Starter Kit"}
    inner = (f'<div class="c1a" id="{i}_k" style="left:70px;top:{y - 110}px;width:760px;height:220px;border-radius:34px;background:rgba(255,255,255,.96);'
             f'box-shadow:0 30px 60px rgba(0,0,0,.4);padding:30px 36px;font-family:C15T;color:#111;display:flex;gap:26px">'
             f'<div style="flex:none;width:76px;height:76px;border-radius:50%;background:#D9DCE3;display:flex;align-items:flex-end;justify-content:center;overflow:hidden">'
             f'<div style="width:46px;height:46px;border-radius:50%;background:#A3A8B4;margin-bottom:-14px"></div></div>'
             f'<div><div style="font-weight:700;font-size:30px">{esc(user)}</div><div style="font-weight:500;font-size:40px;margin-top:6px">Comment '
             f'<b id="{i}_w">&ldquo;{esc(word)}&rdquo;</b></div><div style="font-weight:500;font-size:26px;color:#888;margin-top:12px;word-spacing:40px">like reply</div></div></div>')
    if prop:
        inner += (f'<div class="c1a" id="{i}_pr" style="left:720px;top:{y - 300}px;perspective:1400px"><div style="transform:rotateZ(10deg) rotateY(-20deg);'
                  f'transform-style:preserve-3d">{prop_html(K, i, prop, 260, 360)}</div></div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_k", t, {"x": -500, "opacity": 0, "filter": "blur(10px)"}, {"x": 0, "opacity": 1, "filter": "blur(0px)", "duration": .38, "ease": "expo.out"})
    ft(K, f"#{i}_w", t + .4, {"color": "#111"}, {"color": K.th["ac"], "duration": .2})
    if prop:
        ft(K, f"#{i}_pr", t + .3, {"scale": 0, "rotation": -30, "opacity": 0}, {"scale": 1, "rotation": 0, "opacity": 1, "duration": .4, "ease": "back.out(1.8)"})
    to(K, f"#{i}", t + dur - .16, {"opacity": 0, "duration": .16})
    K.sfx(t, "whoosh", .16); K.sfx(t + .3, "pop", .2)
    return i


# ================================================================ captions: plain white Inter, 1-3 words
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    w = len(txt) * 0.5 * 76
    lines = 1 if w <= 900 else 2
    return min(960, w / lines + 30), 50 * lines, 50 * lines


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=3, cls="", place=None):
    gs = caption_groups(words, emph, breaks, n)
    els, lay = [], {}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]
        a = words[g[0]]["s"] - 0.04
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg")
        inner = '<span class="c15l" style="white-space:normal;max-width:900px;margin:0 auto">' + "".join(
            f'<span class="c1w" style="margin:0 .1em" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks)) + '</span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c1g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c1g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 14, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .16, "ease": "power2.out"})
    if place:
        return {k: f'<div class="c1cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_zoomblur(K, T, out_sel=None, in_sel=None, **_):
    if out_sel:
        to(K, out_sel, T - .18, {"scale": 1.18, "filter": "blur(24px)", "duration": .18, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"scale": 1, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"scale": 1.14, "filter": "blur(26px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .3,
                                                                               "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .14, "whoosh", .2); K.mark(T - .18); K.mark(T)


def t_glow(K, T, **_):
    i = K.uid("tl"); c = K.th["ac"]
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .22:.3f}" data-duration=".5" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;'
                 f'pointer-events:none;mix-blend-mode:screen"><div id="{i}_b" style="position:absolute;left:-900px;top:-300px;width:1300px;height:2500px;'
                 f'background:radial-gradient(closest-side,rgba(255,255,255,.95),{_rgba(c, .9)} 35%,rgba(150,60,255,.55) 60%,transparent);filter:blur(40px)"></div></div>')
    ft(K, f"#{i}_b", T - .22, {"x": 0, "opacity": .2}, {"x": 1800, "opacity": 1, "duration": .5, "ease": "power2.inOut"})
    K.sfx(T - .2, "whoosh", .2); K.mark(T - .22); K.mark(T)


def t_swipe(K, T, **_):
    i = K.uid("tw")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .18:.3f}" data-duration=".38" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden">'
                 f'<div id="{i}_b" style="position:absolute;left:-100px;right:-100px;top:0;height:2200px;background:linear-gradient(180deg,{K.th["bg0"]},{K.th["bg1"]} 60%);'
                 f'border-top:6px solid {K.th["ac2"]};box-shadow:0 -10px 70px {_rgba(K.th["ac"], .9)}"></div></div>')
    ft(K, f"#{i}_b", T - .18, {"y": 2000}, {"y": -2300, "duration": .38, "ease": "power3.inOut"})
    K.sfx(T - .16, "whoosh", .2); K.mark(T - .18); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, zoomblur=t_zoomblur, glow=t_glow, swipe=t_swipe, glitch=t_zoomblur, blob=t_glow, diag=t_swipe)

DEVICES = dict(_C1.DEVICES, kinetic=kinetic, price_card=price_card, gift_reveal=gift_reveal, book_3d=book_3d, dots_avatars=dots_avatars,
               phone_notifs=phone_notifs, x_pill=x_pill, big_number=big_number, bg_swap=bg_swap, burn_tint=burn_tint, comment_cta=comment_cta)
OVER_ONLY = _C1.OVER_ONLY | {"x_pill", "big_number", "bg_swap", "burn_tint", "comment_cta"}


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if "to" in p and kind in ("glass_counter", "big_number"):
        p["to_"] = p["to"]
    return DEVICES[kind](K, t, dur, **p)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
