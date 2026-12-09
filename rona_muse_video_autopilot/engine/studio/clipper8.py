# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 8 - "PASTEL AIR" (research/clippers/clipper8: a 145 s landscape SaaS launch film, breakdown in BREAKDOWN.md), rebuilt for
9:16 talking-head shorts with our own shapes / words, never the reference's brand, logo, product names, people or copy:
  * airy light stages: white base + 3 big blurred pastel blobs (sky / blush / mint / butter / aqua / lilac) that drift; the TINT changes
    from beat to beat like the reference (yellow pill -> green pill, pink mic -> white chips ...)
  * kinetic words: light-weight soft-blue Manrope, one phrase at a time, blur-in or typed with a caret; one accent word heavier
  * glossy "3D" objects: a numbered diamond tile, jelly pills, a liquid ring meter, a mic orb with ripples; floating white glass UI
    cards in 3D perspective (chat bubbles, tilted lists, pipeline pills with a travelling dot)
  * the speaker PLAIN full frame 1080x1920 (facecam default); captions = a frosted white pill, 3 words, typed in with a caret, accent word
    bold in the accent colour. Most devices also have an "over": true variant (no stage, frosted / glossy accents on the face in the
    lower or upper third) - use those for most beats and keep the full-screen pastel stages as short 1-2.5 s cut-aways
  * opt-in framing: facecam.json "show": {"layout": "showcase"} puts the speaker in a rounded white-rimmed window over the pastel stage
  * soft transitions only: white bloom (blur -> white -> blur), a 4-point sparkle that swoops across, blur push
  * calm music bed, soft pops / whooshes, typing ticks under the kinetic words

Used by studio/facecam.py with facecam.json "style": "clipper8" (+ "theme": sky | blush | mint | butter | lilac;
"show": {"layout": "showcase"} = the old rounded-window framing, default off).
Every clipper1 device still works (restyled by the light theme); the signature devices below are what make the look.
Devices: fn(K, t, dur, **params); "tint": sky|blush|mint|butter|aqua|lilac|paper changes that stage's pastel blobs; text markup *x* = accent.
  air_type     text (own words, else the spoken words), mode "type" (typed + caret, default) | "swap" (one word / phrase at a time), icon (one of our
               line icons, studio/clipicons, after the last word), size; over (frosted pill on the face), pos "lower" (default) | "upper", y
  gloss_tile   num ("1"), emoji (= an icon name from studio/clipicons, instead of num), label (kinetic line under it) - glossy diamond tile spins in (3D), floats, flips away
  jelly_pills  items [..], items_at [..], tints [..] - 3D jelly pill words, letters bounce in, the pill flips to the next word, stage
               changes colour per word; over (the pills alone at the chest, y)
  float_cards  title, items [{t, sub, icon}], items_at [..] - tilted glass panel (skeleton rows) + white message bubbles popping around it;
               over (the bubbles alone, lower third, y = top of the first bubble; captions stay on)
  orb_pulse    icon (clipicons name), items [..] (chips), items_at [..] - glowing orb with ripple rings on a liquid stage, chips float out around it
  ring_stat    from, to, suffix ("%"), prefix, icon, label - accent disc shrinks through ripple rings into an orb, a ring draws round,
               liquid fills it while the number counts
  chip_track   steps [{t, tag, icon}], items_at [..], final ("Human led" sticker on the last step) - vertical pipeline, a glowing dot
               travels the line and lights each pill; over (compact pills on the chest, y = centre)
  tilt_list    rows [{name, msg}], focus (row index), label ("Replying instantly..."), done ("Lead answered") - 3D tilted contact list
               scrolls, an accent bar slides over the focused row with a cursor, then a green done chip
  stat_tiles   value ("8-10%"), label, icon - the number types alone on white, then lands in a card on a tilted grid of blank tiles
Transitions (facecam beat "in" / "out"): bloom, sparkle + clipper1's push / blur / card / cut. The auto names blob / flash -> bloom,
glitch / diag -> sparkle, so facecam's automatic choices stay soft.

  python -m studio.clipper8 reel [theme]      every signature device once -> projects/clipper8_reel/out/short.mp4 (+ sheet)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio import clipper1 as _C1
from studio.clipper1 import *                                    # noqa: F401,F403  (Kit, J, ft, to, st, blur_in, head, words_for, ...)
from studio.clipper1 import _rgba, _fmt_js, _fmt_py              # noqa: F401  (facecam uses C1._rgba)
from studio.clipper import esc
from studio.clipicons import icon as _icon, is_icon


# GSAP shifts EVERY child of the timeline when one is inserted at a negative time (a beat / caption / transition at t=0 moved the whole
# video late by ~0.5 s) -> positions are clamped at 0 here (facecam calls C1.ft / C1.to / C1.st of this module too)
def ft(K, sel, at, frm, dst):
    K.js.append(f'tl.fromTo("{sel}",{json.dumps(frm)},{json.dumps(dst)},{max(at, 0):.3f});')


def to(K, sel, at, props):
    K.js.append(f'tl.to("{sel}",{json.dumps(props)},{max(at, 0):.3f});')


def st(K, sel, at, props):
    K.js.append(f'tl.set("{sel}",{json.dumps(props)},{max(at, 0):.3f});')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920

FACES = _C1.FACES + [("C8Man", "Manrope.ttf", "200 800")]

TINTS = {   # bg0, bg1, blob1, blob2, blob3
    "sky": ("#F6FAFF", "#E3EFFF", "#A6D2FF", "#F5D3F1", "#B7C5FF"),
    "blush": ("#FFF8FA", "#FFE7EF", "#FFB8CE", "#FFD9E6", "#F7C3DA"),
    "mint": ("#F6FFF9", "#E1FAEA", "#9EF0B8", "#CBF6E2", "#A8EED6"),
    "butter": ("#FFF9E9", "#F8E8B8", "#F7DB8B", "#FBEFC9", "#F2D07A"),
    "aqua": ("#F2FDFF", "#D8F6FA", "#7FE6F1", "#C0F2F7", "#A7E2FF"),
    "lilac": ("#FAF7FF", "#ECE6FF", "#CDB9FF", "#F3D4F6", "#BACAFF"),
    "paper": ("#FFFFFF", "#F3F6FA", "#FFFFFF", "#EEF2F9", "#F6F6FB"),
}

_A = dict(dark=False, lf="C8Man", lw=500, af="C8Man", aw=800, nf="C8Man", pill="#FFFFFF")
THEMES = {
    "sky": dict(_A, name="Pastel sky (white + sky blue, soft blue ink)", bg0="#F6FAFF", bg1="#E3EFFF", ac="#3C7BEA", ac2="#9FD0FF",
                tx="#2F5FAE", mu="#8EA6CB", on="#FFFFFF", tint="sky"),
    "blush": dict(_A, name="Pastel blush (white + pink, rose ink)", bg0="#FFF8FA", bg1="#FFE7EF", ac="#E5467C", ac2="#FFC3D7",
                  tx="#B23A66", mu="#C996AA", on="#FFFFFF", tint="blush"),
    "mint": dict(_A, name="Pastel mint (white + mint green, teal ink)", bg0="#F6FFF9", bg1="#E1FAEA", ac="#19B46B", ac2="#A8F3C8",
                 tx="#1C7A5A", mu="#86B7A2", on="#FFFFFF", tint="mint"),
    "butter": dict(_A, name="Pastel butter (cream + honey yellow, amber ink)", bg0="#FFF9E9", bg1="#F8E8B8", ac="#E09A12", ac2="#FFE29A",
                   tx="#9A6410", mu="#C2A570", on="#FFFFFF", tint="butter"),
    "lilac": dict(_A, name="Pastel lilac (white + violet, indigo ink)", bg0="#FAF7FF", bg1="#ECE6FF", ac="#7B5CF0", ac2="#D3C6FF",
                  tx="#4B3FA6", mu="#9C95C8", on="#FFFFFF", tint="lilac"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "sky", THEMES["sky"]), id=t or "sky")


def tint_vars(name):
    b0, b1, m1, m2, m3 = TINTS.get(name or "sky", TINTS["sky"])
    return f"--bg0:{b0};--bg1:{b1};--m1:{m1};--m2:{m2};--m3:{m3}"


def tvars(th):
    return _C1.tvars(th) + ";" + tint_vars(th.get("tint", "sky")) + ";--glass:rgba(255,255,255,.74);--edge:rgba(255,255,255,.95)"


CSS = _C1.CSS + """
.c8st{position:absolute;inset:0;overflow:hidden;background:linear-gradient(170deg,var(--bg0),var(--bg1))}
.c8b{position:absolute;border-radius:50%;filter:blur(90px);opacity:.9}
.c8b1{left:-320px;top:-260px;width:1100px;height:1100px;background:var(--m1)}
.c8b2{right:-380px;top:640px;width:1000px;height:1150px;background:var(--m2)}
.c8b3{left:-240px;bottom:-420px;width:1250px;height:950px;background:var(--m3)}
.c8haze{position:absolute;inset:0;background:radial-gradient(60% 40% at 50% 46%,rgba(255,255,255,.78),rgba(255,255,255,0) 100%)}
.c8w{display:inline-block;margin:0 .13em;white-space:nowrap}
.c8acc{font-weight:800;color:var(--ac)}
.c8glass{position:absolute;border-radius:40px;background:var(--glass);border:2px solid var(--edge);box-shadow:0 30px 70px rgba(40,70,140,.16),inset 0 2px 0 #fff;
  backdrop-filter:blur(16px)}
.c8card{position:absolute;border-radius:30px;background:#fff;box-shadow:0 18px 44px rgba(40,70,140,.16);border:1.5px solid rgba(220,230,245,.9)}
.c8sk{position:absolute;border-radius:10px;background:linear-gradient(90deg,#E4EEFA,#F1F6FD)}
.c8caret{display:inline-block;width:6px;height:.92em;margin-left:6px;vertical-align:-.1em;border-radius:3px;background:var(--ac)}
.c8cap{display:inline-block;padding:16px 40px 22px;border-radius:999px;background:rgba(255,255,255,.80);border:2px solid #fff;
  box-shadow:0 18px 50px rgba(30,60,120,.22);backdrop-filter:blur(18px);font-family:'C8Man';font-weight:600;font-size:72px;line-height:1.16;color:var(--tx);
  white-space:nowrap}
.c8cap .a{font-weight:800;color:var(--ac)}
.c8win{position:absolute;left:34px;top:40px;right:34px;bottom:40px;border-radius:72px;border:7px solid rgba(255,255,255,.92);
  box-shadow:0 0 0 1.5px rgba(160,190,230,.5),0 30px 80px rgba(40,70,140,.25);pointer-events:none}
.c8ovl{display:inline-block;max-width:1010px;padding:18px 46px 26px;border-radius:64px;background:rgba(255,255,255,.86);border:2px solid #fff;
  box-shadow:0 20px 56px rgba(30,60,120,.26);backdrop-filter:blur(18px)}
"""


# ================================================================ kit: the speaker plain full frame (the rounded window = "show" layout "showcase")
def _show(hf):
    try:
        return json.load(open(os.path.join(os.path.dirname(hf), "facecam.json"), encoding="utf-8")).get("show") or {}
    except Exception:
        return {}


class Kit(_C1.Kit):
    def __init__(self, hf, th="sky", *a, **k):
        super().__init__(hf, theme(th), *a, **k)
        self.showcase = bool(hf and self.face and _show(hf).get("layout") == "showcase")
        if self.showcase:                                        # opt-in: white window rim over the pastel stage (under the graphics)
            self.els.append('<style>#facew,#mattew{clip-path:inset(40px 34px 40px 34px round 72px)}</style>')
            self.els.append(f'<div class="c8win" style="z-index:4"></div>')


# ================================================================ stage + small helpers
def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True, tint=None):
    bg = ""
    if stage:
        bg = (f'<div class="c8st" style="{tint_vars(tint or K.th.get("tint"))}"><i class="c8b c8b1" id="{i}_b1"></i><i class="c8b c8b2" id="{i}_b2"></i>'
              f'<i class="c8b c8b3" id="{i}_b3"></i><div class="c8haze"></div></div>')
        d = max(dur, .3)
        ft(K, f"#{i}_b1", t, {"x": -60, "y": 0}, {"x": 90, "y": 60, "duration": d, "ease": "none"})
        ft(K, f"#{i}_b2", t, {"x": 40, "y": 0}, {"x": -90, "y": -50, "duration": d, "ease": "none"})
        ft(K, f"#{i}_b3", t, {"x": 0}, {"x": 80, "duration": d, "ease": "none"})
    body = f'<div class="c1cam" id="{i}_c">{inner}</div>' if cam else inner
    K.els.append(f'<div id="{i}" class="clip c1" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                 f'style="z-index:{z};{tvars(K.th)};{style}">{bg}{body}</div>')
    K.mark(t)
    return i


def push_cam(K, i, t, dur, s=1.06):
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": s, "duration": dur, "ease": "none"})


def soft_in(K, sel, at, d=.32, y=30, scale=.94):
    ft(K, sel, at, {"opacity": 0, "y": y, "scale": scale, "filter": "blur(14px)"},
       {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": d, "ease": "power3.out"})


def soft_out(K, sel, at, d=.22):
    to(K, sel, at, {"opacity": 0, "scale": 1.04, "filter": "blur(14px)", "duration": d, "ease": "power2.in"})


def kinetic(K, i, t, dur, text=None, y=960, size=96, mode="type", icon=None, sfx=True, box=False):
    """-> html of a kinetic line (centred). mode type: letters typed per word + caret; swap: one word at a time; box: in a frosted pill"""
    its = words_for(K, t, dur, text) or [("...", t + .05, True)]
    if mode == "swap":
        if text:                                                 # own words: spread over the beat
            step = dur * .7 / max(len(its), 1)
            its = [(w, t + .05 + k * step, a) for k, (w, _, a) in enumerate(its)]
        out = ""
        for k, (w, tt, a) in enumerate(its):
            wt = f'<span class="c8ovl">{esc(w)}</span>' if box else esc(w)
            out += (f'<div class="c1a" id="{i}_k{k}" style="left:30px;right:30px;top:{y}px;transform:translateY(-50%);text-align:center;opacity:0;'
                    f'font-size:{fit(w, 860 if box else 960, size + (30 if a else 0), .56)}px;font-weight:{800 if a else 500};color:{"var(--ac)" if a else "var(--tx)"}">{wt}</div>')
            nxt = its[k + 1][1] if k + 1 < len(its) else t + dur
            soft_in(K, f"#{i}_k{k}", tt, max(.08, min(.22, (nxt - tt) * .7)), 0, .92)
            if k + 1 < len(its):
                st(K, f"#{i}_k{k}", nxt, {"opacity": 0})
        return out
    words = ""
    for k, (w, tt, a) in enumerate(its):
        chars = "".join(f'<span id="{i}_c{k}_{n}" style="display:none">{esc(ch)}</span>' for n, ch in enumerate(w))
        words += f'<span class="c8w{" c8acc" if a else ""}">{chars}</span>'
        nxt = its[k + 1][1] if k + 1 < len(its) else tt + .5
        step = max(.018, min(.06, (nxt - tt) * .7 / max(len(w), 1)))
        for n in range(len(w)):
            st(K, f"#{i}_c{k}_{n}", tt + n * step, {"display": "inline"})
        if sfx and k % 2 == 0:
            K.sfx(tt, "type", .08)
    ic = (f'<span id="{i}_ic" style="display:inline-block;vertical-align:-.12em;margin-left:14px;opacity:0">{ico(K, icon, int(size * .8), 'var(--ac)', 2.2)}</span>'
          if icon else "")
    lines = 1 if sum(len(w) + 1 for w, _, _ in its) * size * .5 < (880 if box else 980) else 2
    fs = size if lines == 1 else int(size * .8)
    body = f'{words}<span class="c8caret" id="{i}_cr"></span>{ic}'
    if box:
        body = f'<span class="c8ovl">{body}</span>'
    html = (f'<div class="c1a" style="left:40px;right:40px;top:{y}px;transform:translateY(-50%);text-align:center;font-size:{fs}px;line-height:1.18;'
            f'color:var(--tx)">{body}</div>')
    ft(K, f"#{i}_cr", t, {"opacity": 1}, {"opacity": 0, "duration": .28, "repeat": max(1, int(dur / .28)), "yoyo": True, "ease": "steps(1)"})
    if icon:
        tl_ = its[-1][1] + .25
        ft(K, f"#{i}_ic", tl_, {"opacity": 0, "scale": .3, "rotation": -40}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .35, "ease": "back.out(2.2)"})
    return html


def ico(K, name, size, color="var(--ac)", sw=1.8, style=""):
    """our drawn line icon (studio/clipicons) - an emoji only as a last resort"""
    if is_icon(name) or not name:
        return _icon(name or "sparkle", size, color, sw, style=style)
    return K.emoji(name, size, style)


def sparkle_svg(i, n, x, y, s, color="var(--ac2)"):
    return (f'<svg class="c1a" id="{i}_s{n}" style="left:{x}px;top:{y}px;opacity:0;overflow:visible" width="{s}" height="{s}" viewBox="-10 -10 20 20">'
            f'<path d="M0 -10 Q 1.2 -1.2 10 0 Q 1.2 1.2 0 10 Q -1.2 1.2 -10 0 Q -1.2 -1.2 0 -10Z" fill="{color}" '
            f'style="filter:drop-shadow(0 0 6px rgba(255,255,255,.9))"/></svg>')


INITIAL_COLS = ["#F3B7C9", "#B9D3FF", "#C8F1D4", "#FFE2A8", "#D9CCFF", "#FFC9B0", "#BDEBF2"]


def avatar(name, size=84, k=0):
    ini = "".join(x[0] for x in str(name).split()[:2]).upper()
    return (f'<div style="width:{size}px;height:{size}px;border-radius:50%;background:{INITIAL_COLS[k % len(INITIAL_COLS)]};display:flex;align-items:center;'
            f'justify-content:center;font-family:C8Man;font-weight:800;font-size:{int(size * .38)}px;color:#33415C;flex:none">{esc(ini)}</div>')


# ================================================================ devices
def air_type(K, t, dur, text=None, mode="type", icon=None, size=None, tint="paper", over=False, pos="lower", y=None, **p):
    """kinetic words on an airy stage (over: in a frosted pill on the face, lower / upper third)"""
    i = K.uid("at")
    if over:
        y = y or (330 if pos == "upper" else 1470)
        inner = kinetic(K, i, t, dur, text, y, size or 86, mode, icon, box=True)
        emit(K, i, t, dur, inner, z=30, stage=False)
        ft(K, f"#{i}_c", t, {"opacity": 0, "y": 40, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .28, "ease": "power3.out"})
        if dur > .8:
            soft_out(K, f"#{i}_c", t + dur - .22)
        K.hide_caps(t, t + dur)
        K.sfx(t, "whoosh", .08)
        return i
    inner = kinetic(K, i, t, dur, text, 950, size or 120, mode, icon)
    emit(K, i, t, dur, inner, tint=tint)
    push_cam(K, i, t, dur, 1.05)
    K.sfx(t, "whoosh", .1)
    return i


def gloss_tile(K, t, dur, num="1", emoji=None, label=None, tint="aqua", **p):
    """glossy rounded diamond tile with a number / emoji: spins in (3D), floats, flips away"""
    i = K.uid("gt"); S = 400
    face = (ico(K, emoji, 220, '#fff', 2.2, 'filter:drop-shadow(0 6px 14px rgba(0,60,120,.3))') if emoji else
            f'<span style="font-family:C8Man;font-weight:800;font-style:italic;font-size:250px;line-height:1;color:#fff;'
            f'text-shadow:0 6px 18px rgba(0,60,120,.25)">{esc(num)}</span>')
    tile = (f'<div id="{i}_t" style="position:absolute;left:{540 - S // 2}px;top:{820 - S // 2}px;width:{S}px;height:{S}px;transform-style:preserve-3d">'
            f'<div style="position:absolute;inset:0;border-radius:96px;transform:rotate(45deg);background:linear-gradient(145deg,var(--ac2) 0%,var(--ac) 70%,'
            f'{_rgba(K.th["ac"], 1)} 100%);box-shadow:0 50px 70px {_rgba(K.th["ac"], .35)},inset 0 10px 22px rgba(255,255,255,.65),'
            f'inset 0 -26px 40px rgba(0,30,90,.22)"></div>'
            f'<div style="position:absolute;left:60px;top:40px;width:180px;height:90px;border-radius:50%;background:rgba(255,255,255,.55);filter:blur(18px)"></div>'
            f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;transform:translateZ(30px)">{face}</div></div>')
    shadow = (f'<div class="c1a" id="{i}_sh" style="left:340px;top:1110px;width:400px;height:70px;border-radius:50%;background:{_rgba(K.th["ac"], .28)};'
              f'filter:blur(24px)"></div>')
    inner = f'<div class="c1a" style="inset:0;perspective:1500px">{shadow}{tile}</div>'
    if label:
        inner += kinetic(K, i, t + .35, dur - .35, label, 1370, 78)
    emit(K, i, t, dur, inner, tint=tint)
    ft(K, f"#{i}_t", t, {"rotationY": -110, "rotationX": 25, "scale": .35, "opacity": 0, "filter": "blur(16px)"},
       {"rotationY": 0, "rotationX": 0, "scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .55, "ease": "back.out(1.5)"})
    ft(K, f"#{i}_t", t + .55, {"y": 0, "rotationY": 0}, {"y": -24, "rotationY": 14, "duration": max(.4, (dur - .9) / 2), "yoyo": True, "repeat": 1, "ease": "sine.inOut"})
    if dur > 1.2:
        to(K, f"#{i}_t", t + dur - .3, {"rotationY": 90, "scale": .7, "y": 60, "opacity": 0, "duration": .28, "ease": "power2.in"})
    ft(K, f"#{i}_sh", t, {"opacity": 0, "scale": .4}, {"opacity": 1, "scale": 1, "duration": .5})
    K.sfx(t, "whoosh", .16); K.sfx(t + .45, "pop", .2)
    return i


PILL_COLS = {"butter": ("#FFF7DD", "#F9E4A2", "#E9A21A", "#C98A10"), "mint": ("#F1FFF4", "#C9F6D4", "#33C76A", "#22A455"),
             "sky": ("#F2F8FF", "#CFE3FF", "#3C7BEA", "#2C62C4"), "blush": ("#FFF3F7", "#FFD3E2", "#E5467C", "#C23363"),
             "lilac": ("#F7F3FF", "#E0D6FF", "#7B5CF0", "#5D42CF"), "aqua": ("#F0FDFF", "#C6F3F8", "#14B8C9", "#0E93A3")}


def jelly_pills(K, t, dur, items=(), at=None, tints=None, over=False, y=None, **p):
    """3D jelly pill words; the stage colour changes with every word (over: the pills alone at the chest)"""
    i = K.uid("jp"); items = list(items) or ["Buyer", "Seller"]
    py = y or (1440 if over else 960)
    tints = list(tints or ["butter", "mint", "sky", "blush", "lilac"])
    ts = items_times(K, t, dur, len(items), at, lead=.05, span=.8)
    inner = ""
    for k, w in enumerate(items):
        tn = tints[k % len(tints)]; c0, c1, ink, edge = PILL_COLS.get(tn, PILL_COLS["butter"])
        b0, b1, m1, m2, m3 = TINTS.get(tn, TINTS["butter"])
        if not over:
            inner += f'<div class="c1a" id="{i}_bg{k}" style="inset:0;background:radial-gradient(90% 60% at 50% 45%,{b0},{m1});opacity:{1 if k == 0 else 0}"></div>'
    for k, w in enumerate(items):
        tn = tints[k % len(tints)]; c0, c1, ink, edge = PILL_COLS.get(tn, PILL_COLS["butter"])
        fs = fit(w, 640, 132, .58) if over else fit(w, 760, 190, .58)
        letters = "".join(f'<span id="{i}_l{k}_{n}" style="display:inline-block">{esc(ch)}</span>' for n, ch in enumerate(w))
        inner += (f'<div class="c1a" style="left:0;right:0;top:{py}px;height:0;perspective:1400px">'
                  f'<div id="{i}_p{k}" style="position:absolute;left:50%;top:0;transform:translate(-50%,-50%);opacity:0;white-space:nowrap;'
                  f'padding:{int(fs * .22)}px {int(fs * .5)}px {int(fs * .3)}px;border-radius:999px;background:linear-gradient(180deg,{c0},{c1});'
                  f'box-shadow:0 18px 0 {edge},0 40px 60px rgba(120,90,20,.25),inset 0 8px 14px rgba(255,255,255,.9),inset 0 -10px 20px rgba(0,0,0,.06);'
                  f'font-family:C8Man;font-weight:800;font-size:{fs}px;line-height:1;color:{ink};text-shadow:0 5px 0 {edge},0 10px 20px rgba(0,0,0,.12)">'
                  f'{letters}</div></div>'
                  f'<div class="c1a" id="{i}_d{k}" style="left:{700}px;top:{py - 140}px;width:120px;height:90px;border-radius:50%;background:#fff;opacity:0;'
                  f'filter:blur(2px);box-shadow:0 10px 30px rgba(0,0,0,.08)"></div>')
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=False)
    if over:
        K.hide_caps(t, t + dur)
        if dur > .9:
            soft_out(K, f"#{i}_c", t + dur - .2, .18)
    for k, w in enumerate(items):
        tk = ts[k]; nxt = ts[k + 1] if k + 1 < len(items) else None
        if k and not over:
            ft(K, f"#{i}_bg{k}", tk - .05, {"opacity": 0}, {"opacity": 1, "duration": .25})
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "rotationX": -70, "rotationZ": -18, "scale": .4, "filter": "blur(10px)"},
           {"opacity": 1, "rotationX": 0, "rotationZ": 0, "scale": 1, "filter": "blur(0px)", "duration": .42, "ease": "back.out(1.7)"})
        for n in range(len(w)):
            ft(K, f"#{i}_l{k}_{n}", tk + .08 + n * .035, {"y": -70, "scaleY": 1.3, "opacity": 0},
               {"y": 0, "scaleY": 1, "opacity": 1, "duration": .38, "ease": "back.out(3)"})
        ft(K, f"#{i}_p{k}", tk + .5, {"rotationZ": 0}, {"rotationZ": -3, "duration": .5, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
        if nxt is not None:
            ft(K, f"#{i}_d{k}", nxt - .3, {"opacity": 0, "scale": .2, "x": 0}, {"opacity": .95, "scale": 1.2, "x": -260, "duration": .22, "ease": "power2.out"})
            to(K, f"#{i}_d{k}", nxt - .08, {"opacity": 0, "scale": .3, "duration": .1})
            to(K, f"#{i}_p{k}", nxt - .16, {"rotationX": 75, "rotationZ": 22, "scale": .5, "opacity": 0, "filter": "blur(8px)", "duration": .2, "ease": "power2.in"})
        K.sfx(tk, "pop", .22)
    return i


def float_cards(K, t, dur, title="New messages", items=(), at=None, tint="aqua", over=False, y=None, **p):
    """tilted glass panel with skeleton rows + white message bubbles popping around it (over: the bubbles alone, lower third)"""
    i = K.uid("fc"); items = [x if isinstance(x, dict) else {"t": x} for x in (items or ["Hello, is this available?", "Missed call", "Can we book a visit?"])]
    ts = items_times(K, t, dur, len(items), at, lead=.25, span=.75)
    rows = "".join(f'<div class="c8sk" style="left:56px;top:{200 + r * 150}px;width:70px;height:70px;border-radius:50%;background:{_rgba(K.th["ac"], .35)}"></div>'
                   f'<div class="c8sk" style="left:150px;top:{205 + r * 150}px;width:{380 - (r % 2) * 90}px;height:22px"></div>'
                   f'<div class="c8sk" style="left:150px;top:{245 + r * 150}px;width:{250 + (r % 3) * 40}px;height:18px;opacity:.7"></div>' for r in range(6))
    panel = (f'<div class="c1a" style="inset:0;perspective:1600px"><div class="c8glass" id="{i}_pn" style="left:250px;top:330px;width:620px;height:1180px;'
             f'transform:rotateY(-24deg) rotateX(6deg);transform-origin:50% 50%">'
             f'<div class="c1a" style="left:56px;top:70px;font-family:C8Man;font-weight:700;font-size:44px;color:#24324D">{esc(title)}</div>'
             f'<div class="c1a" style="left:56px;top:136px;display:flex;gap:16px">'
             + "".join(f'<i style="display:block;width:{w}px;height:30px;border-radius:15px;background:{"var(--ac)" if n == 0 else "#E8EEF7"};opacity:{1 if n == 0 else .9}"></i>'
                       for n, w in enumerate((90, 70, 70))) + f'</div>{rows}</div></div>')
    pos = [(30, 440), (370, 760), (30, 1080), (370, 1380), (50, 1600), (360, 280)]
    if over:
        y0 = y or 1250
        pos = [(50, y0), (370, y0 + 190), (50, y0 + 380), (370, y0 + 570)]
    bub = ""
    for k, it in enumerate(items):
        x, y = pos[k % len(pos)]
        ic = it.get("icon", "chat")
        bub += (f'<div class="c8card" id="{i}_m{k}" style="left:{x}px;top:{y}px;width:{660 if over else 680}px;padding:{"26px 32px" if over else "34px 38px"};display:flex;align-items:center;gap:22px;opacity:0;z-index:5">'
                f'<div style="width:96px;height:96px;border-radius:28px;background:{_rgba(K.th["ac"], .12)};display:flex;align-items:center;justify-content:center;flex:none">'
                f'{ico(K, ic, 58)}</div><div style="font-family:C8Man;font-weight:700;font-size:48px;line-height:1.2;color:#22314C">{esc(it["t"])}'
                + (f'<div style="font-weight:500;font-size:30px;color:#8090A8;margin-top:4px">{esc(it["sub"])}</div>' if it.get("sub") else "")
                + '</div></div>')
    if over:
        emit(K, i, t, dur, bub, z=30, stage=False)
        if dur > .9:
            soft_out(K, f"#{i}_c", t + dur - .22)
    else:
        emit(K, i, t, dur, panel + bub, tint=tint)
        push_cam(K, i, t, dur, 1.07)
        ft(K, f"#{i}_pn", t, {"opacity": 0, "x": 260, "rotationY": -50, "filter": "blur(16px)"},
           {"opacity": 1, "x": 0, "rotationY": -24, "filter": "blur(0px)", "duration": .5, "ease": "power3.out"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_m{k}", tk, {"opacity": 0, "scale": .6, "y": 40, "filter": "blur(12px)"},
           {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .32, "ease": "back.out(1.8)"})
        ft(K, f"#{i}_m{k}", tk + .32, {"y": 0}, {"y": (-1 if k % 2 else 1) * (8 if over else 18), "duration": max(.5, t + dur - tk - .32), "ease": "sine.inOut"})
        K.sfx(tk, "pop", .16)
    return i


def orb_pulse(K, t, dur, icon="mic", items=(), at=None, tint="blush", **p):
    """glowing orb with ripple rings on a liquid stage; chips float out around it"""
    i = K.uid("op"); items = list(items)
    ts = items_times(K, t, dur, len(items), at, lead=dur * .35, span=.6) if items else []
    cx, cy = 540, 900
    rings = "".join(f'<div class="c1a" id="{i}_r{k}" style="left:{cx - 200}px;top:{cy - 200}px;width:400px;height:400px;border-radius:50%;'
                    f'border:4px solid {_rgba(K.th["ac"], .45)};opacity:0"></div>' for k in range(3))
    liquid = "".join(f'<div class="c1a" id="{i}_q{k}" style="left:{x}px;top:{y}px;width:{s}px;height:{s * .8:.0f}px;border-radius:50%;'
                     f'background:radial-gradient(circle,rgba(255,255,255,.75),rgba(255,255,255,0) 70%);filter:blur(8px)"></div>'
                     for k, (x, y, s) in enumerate([(-80, 200, 520), (640, 360, 460), (120, 1300, 600), (700, 1500, 420), (300, 640, 300)]))
    orb = (f'<div class="c1a" id="{i}_o" style="left:{cx - 190}px;top:{cy - 190}px;width:380px;height:380px;border-radius:50%;background:radial-gradient(circle at 45% 35%,#fff,'
           f'{_rgba(K.th["ac2"], 1)} 120%);box-shadow:0 0 0 14px rgba(255,255,255,.55),0 0 80px {_rgba(K.th["ac"], .55)},inset 0 -12px 30px {_rgba(K.th["ac"], .25)};'
           f'display:flex;align-items:center;justify-content:center">{ico(K, icon, 170, 'var(--ac)', 1.6)}</div>')
    pos = [(40, 470), (520, 400), (30, 1220), (500, 1300), (280, 1520), (280, 260)]
    chips = ""
    for k, txt in enumerate(items):
        x, y = pos[k % len(pos)]
        chips += (f'<div class="c8card" id="{i}_c{k}" style="left:{x}px;top:{y}px;padding:18px 28px 18px 18px;border-radius:999px;display:flex;align-items:center;gap:16px;'
                  f'opacity:0;white-space:nowrap">{avatar(txt, 84, k)}<span style="font-family:C8Man;font-weight:700;font-size:48px;color:#2A3550">{esc(txt)}</span></div>')
    wash = f'<div class="c1a" id="{i}_wh" style="inset:0;background:linear-gradient(180deg,#FFFFFF,#F4F5F8);opacity:0"></div>'
    inner = liquid + wash + rings + orb + chips
    emit(K, i, t, dur, inner, tint=tint)
    for k in range(5):
        ft(K, f"#{i}_q{k}", t, {"x": 0, "y": 0, "scale": 1}, {"x": (-1) ** k * 120, "y": 60 * (k % 3 - 1), "scale": 1.25, "duration": dur, "ease": "sine.inOut"})
    ft(K, f"#{i}_o", t, {"scale": .3, "opacity": 0, "filter": "blur(14px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "back.out(1.8)"})
    ft(K, f"#{i}_o", t + .45, {"scale": 1}, {"scale": 1.06, "duration": .45, "yoyo": True, "repeat": max(1, int(dur / .45)), "ease": "sine.inOut"})
    for k in range(3):
        ft(K, f"#{i}_r{k}", t + .2 + k * .35, {"scale": .7, "opacity": .9}, {"scale": 2.2, "opacity": 0, "duration": 1.05, "repeat": max(0, int(dur / 1.05)), "ease": "power1.out"})
    if ts:
        ft(K, f"#{i}_wh", ts[0] - .15, {"opacity": 0}, {"opacity": .85, "duration": .35})
        to(K, f"#{i}_o", ts[0] - .15, {"scale": .62, "duration": .35, "ease": "power2.inOut"})
    for k, tk in enumerate(ts):
        x, y = pos[k % len(pos)]
        ft(K, f"#{i}_c{k}", tk, {"opacity": 0, "x": cx - x - 150, "y": cy - y - 40, "scale": .3, "filter": "blur(10px)"},
           {"opacity": 1, "x": 0, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .42, "ease": "power3.out"})
        K.sfx(tk, "pop", .14)
    K.sfx(t, "whoosh", .14)
    return i


def ring_stat(K, t, dur, label=None, prefix="", suffix="%", icon="rocket", tint="paper", **p):
    """accent disc shrinks through ripple rings into an orb, a ring draws round it, liquid fills while the number counts"""
    i = K.uid("rs"); a = float(p.get("from", 0)); b = float(p.get("to", 60)); pct = max(4, min(100, float(p.get("pct", b if suffix == "%" else 75))))
    cx, cy, R = 540, 880, 230
    rings = "".join(f'<div class="c1a" id="{i}_r{k}" style="left:{cx - 330 - k * 170}px;top:{cy - 330 - k * 170}px;width:{660 + k * 340}px;height:{660 + k * 340}px;'
                    f'border-radius:50%;background:{_rgba(K.th["ac"], .32 - k * .09)}"></div>' for k in range(3))
    C = 2 * math.pi * (R + 34)
    ring = (f'<svg class="c1a" style="left:{cx - R - 60}px;top:{cy - R - 60}px;overflow:visible" width="{2 * R + 120}" height="{2 * R + 120}">'
            f'<circle cx="{R + 60}" cy="{R + 60}" r="{R + 34}" fill="none" stroke="{_rgba(K.th["ac"], .15)}" stroke-width="22"/>'
            f'<circle id="{i}_ar" cx="{R + 60}" cy="{R + 60}" r="{R + 34}" fill="none" stroke="var(--ac)" stroke-width="22" stroke-linecap="round" '
            f'stroke-dasharray="{C:.1f}" stroke-dashoffset="{C:.1f}" transform="rotate(-90 {R + 60} {R + 60})" style="filter:drop-shadow(0 0 10px var(--acg))"/></svg>')
    fill_h = 2 * R
    orb = (f'<div class="c1a" id="{i}_o" style="left:{cx - R}px;top:{cy - R}px;width:{2 * R}px;height:{2 * R}px;border-radius:50%;overflow:hidden;'
           f'background:#fff;box-shadow:0 30px 70px {_rgba(K.th["ac"], .3)},inset 0 0 0 6px {_rgba(K.th["ac"], .12)}">'
           f'<div id="{i}_lq" style="position:absolute;left:-20%;width:140%;bottom:0;height:0;background:linear-gradient(180deg,var(--ac2),var(--ac));'
           f'border-radius:46% 54% 0 0 / 22px 22px 0 0"></div>'
           f'<div id="{i}_ic" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center">{ico(K, icon, 170, 'var(--ac)', 1.6)}</div>'
           f'<div id="{i}_n" class="c1num" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:0;font-family:C8Man;'
           f'font-weight:800;font-size:{min(150, int(900 / max(len(prefix + str(int(b)) + suffix), 1)))}px;color:var(--tx);text-shadow:0 0 18px #fff,0 0 6px #fff">'
           f'<span style="white-space:pre">{esc(prefix)}<span id="{i}_v">{_fmt_py(a, 0, ",")}</span>{esc(suffix)}</span></div></div>')
    disc = f'<div class="c1a" id="{i}_dk" style="inset:0;background:var(--ac)"></div>'
    inner = disc + rings + ring + orb
    if label:
        inner += kinetic(K, i, t + .9, dur - .9, label, cy + R + 220, 74, sfx=False)
    emit(K, i, t, dur, inner, tint=tint)
    ft(K, f"#{i}_dk", t, {"opacity": 1}, {"opacity": 0, "duration": .3, "ease": "power1.in"})
    for k in range(3):
        ft(K, f"#{i}_r{k}", t, {"scale": 1.6, "opacity": 1}, {"scale": .4, "opacity": 0, "duration": .55 + k * .08, "ease": "power3.inOut"})
    ft(K, f"#{i}_o", t, {"scale": 2.4, "opacity": .6}, {"scale": 1, "opacity": 1, "duration": .5, "ease": "power3.out"})
    run = max(.6, min(1.4, dur - 1.0)); t1 = t + .55
    ft(K, f"#{i}_ar", t1, {"attr": {"stroke-dashoffset": C}}, {"attr": {"stroke-dashoffset": C * (1 - pct / 100)}, "duration": run, "ease": "power2.inOut"})
    ft(K, f"#{i}_lq", t1, {"height": 0}, {"height": fill_h * pct / 100 + 20, "duration": run, "ease": "power2.inOut"})
    to(K, f"#{i}_ic", t1, {"opacity": 0, "scale": .5, "duration": .2})
    ft(K, f"#{i}_n", t1 + .1, {"opacity": 0, "scale": .6}, {"opacity": 1, "scale": 1, "duration": .3, "ease": "back.out(2)"})
    J(K, f'(function(){{var o={{v:{a}}};tl.to(o,{{v:{b},duration:{run:.2f},ease:"power2.inOut",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t1:.3f});}})();')
    ft(K, f"#{i}_o", t1 + run, {"scale": 1.07}, {"scale": 1, "duration": .3, "ease": "back.out(2)"})
    K.sfx(t, "whoosh", .16); K.sfx(t1 + run, "pop", .22)
    return i


def chip_track(K, t, dur, steps=(), at=None, final=None, tint="lilac", over=False, y=None, **p):
    """vertical pipeline: a glowing dot travels the line and lights each pill (+ a sticker on the last one); over: compact on the chest"""
    i = K.uid("ct"); steps = [x if isinstance(x, dict) else {"t": x} for x in (steps or ["Lead in", "Qualified", "Deal closed"])]
    n = len(steps); gap = min(185 if over else 300, (520 if over else 1100) / max(n - 1, 1)); y0 = (y or (1430 if over else 960)) - gap * (n - 1) / 2
    lx = 110 if over else 100; ib, isz, fsz, pad = (92, 54, 62, "20px 36px 20px 20px") if over else (96, 58, 66, "26px 34px 26px 26px")
    ts = items_times(K, t, dur, n, at, lead=.25, span=.78)
    path = (f'<svg class="c1a" style="left:0;top:0;overflow:visible" width="1080" height="1920">'
            f'<path d="M{lx} {y0:.0f} L{lx} {y0 + gap * (n - 1):.0f}" stroke="{"rgba(255,255,255,.7)" if over else _rgba(K.th["ac"], .25)}" stroke-width="6" stroke-dasharray="4 14" stroke-linecap="round" fill="none"/>'
            f'<path id="{i}_ln" d="M{lx} {y0:.0f} L{lx} {y0 + gap * (n - 1):.0f}" stroke="var(--ac)" stroke-width="6" stroke-linecap="round" fill="none" '
            f'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg>')
    pills = ""
    for k, s in enumerate(steps):
        y = y0 + k * gap
        tag = s.get("tag")
        pills += (f'<div class="c1a" style="left:{lx + 50}px;right:0;top:{y:.0f}px;height:0;display:flex;justify-content:flex-start">'
                  f'<div id="{i}_p{k}" style="transform:translateY(-50%);display:flex;align-items:center;gap:24px;padding:{pad};border-radius:999px;'
                  f'background:rgba(255,255,255,{.94 if over else .88});border:2px solid #fff;box-shadow:0 16px 40px rgba(60,60,140,{.3 if over else .18});opacity:{.9 if over else .5};white-space:nowrap">'
                  f'<div style="width:{ib}px;height:{ib}px;border-radius:50%;background:{_rgba(K.th["ac"], .12)};display:flex;align-items:center;justify-content:center">'
                  f'{ico(K, s.get("icon", "sparkle"), isz)}</div><span style="font-family:C8Man;font-weight:700;font-size:{fsz}px;color:var(--tx)">{esc(s["t"])}</span>'
                  + (f'<span id="{i}_g{k}" style="padding:10px 20px;border-radius:999px;background:{_rgba(K.th["ac"], .14)};color:var(--ac);font-family:C8Man;'
                     f'font-weight:800;font-size:32px;opacity:0">{esc(tag)}</span>' if tag else "") + '</div></div>')
    dot = (f'<div class="c1a" id="{i}_dt" style="left:{lx - 26}px;top:{y0 - 26:.0f}px;width:52px;height:52px;border-radius:50%;background:#fff;'
           f'box-shadow:0 0 0 8px {_rgba(K.th["ac"], .25)},0 0 40px var(--ac);z-index:4"></div>')
    stk = ""
    if final:
        stk = (f'<div class="c1a" id="{i}_fx" style="left:{700 if over else 640}px;top:{y0 + gap * (n - 1) - (110 if over else 150):.0f}px;padding:14px 30px;border-radius:16px;background:#E8436F;'
               f'color:#fff;font-family:C8Man;font-weight:800;font-size:34px;transform:rotate(-12deg);box-shadow:0 14px 30px rgba(232,67,111,.4);opacity:0;z-index:5">'
               f'{esc(final)}</div>')
    if over:
        emit(K, i, t, dur, path + pills + dot + stk, z=30, stage=False)
        ft(K, f"#{i}_c", t, {"opacity": 0, "y": 50, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
        if dur > .9:
            soft_out(K, f"#{i}_c", t + dur - .22)
        K.hide_caps(t, t + dur)
    else:
        emit(K, i, t, dur, path + pills + dot + stk, tint=tint)
        push_cam(K, i, t, dur, 1.04)
    for k, tk in enumerate(ts):
        if k:
            to(K, f"#{i}_dt", tk - .3, {"y": k * gap, "duration": .3, "ease": "power2.inOut"})
        ft(K, f"#{i}_p{k}", tk, {"opacity": .8 if over else .35, "scale": .92}, {"opacity": 1, "scale": 1.06, "duration": .25, "ease": "back.out(2)"})
        to(K, f"#{i}_p{k}", tk + .25, {"scale": 1, "duration": .2})
        if steps[k].get("tag"):
            ft(K, f"#{i}_g{k}", tk + .15, {"opacity": 0, "x": -20}, {"opacity": 1, "x": 0, "duration": .25})
        K.sfx(tk, "pop", .16)
    ft(K, f"#{i}_ln", ts[0], {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": max(.3, ts[-1] - ts[0]), "ease": "none"})
    if final:
        tf = ts[-1] + .35
        ft(K, f"#{i}_fx", tf, {"opacity": 0, "scale": 2.2, "rotation": -30}, {"opacity": 1, "scale": 1, "rotation": -12, "duration": .3, "ease": "back.out(2.4)"})
        K.sfx(tf, "pop", .22)
    return i


def tilt_list(K, t, dur, rows=(), focus=3, label="Replying instantly...", done=None, tint="paper", **p):
    """3D tilted contact list scrolls; an accent bar slides over the focused row with a cursor, then a green done chip"""
    i = K.uid("tl")
    rows = [r if isinstance(r, dict) else {"name": r} for r in (rows or [{"name": f"Contact {k + 1}"} for k in range(7)])]
    rh = 190; inner_rows = ""
    for k, r in enumerate(rows):
        inner_rows += (f'<div class="c8card" style="left:0;top:{k * rh}px;width:820px;height:{rh - 26}px;display:flex;align-items:center;gap:26px;padding:0 34px">'
                       f'{avatar(r["name"], 96, k)}<div style="flex:1;min-width:0"><div style="font-family:C8Man;font-weight:800;font-size:38px;color:#1E2A40">{esc(r["name"])}</div>'
                       f'<div style="font-family:C8Man;font-weight:500;font-size:28px;color:#8692A6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'
                       f'{esc(r.get("msg", "Is this still available?"))}</div></div><div style="font-family:C8Man;font-weight:600;font-size:24px;color:var(--ac)">'
                       f'{esc(r.get("time", "now"))}</div></div>')
    fy = focus * rh
    bar = (f'<div id="{i}_hb" style="position:absolute;left:-30px;top:{fy - 6}px;width:880px;height:{rh - 14}px;border-radius:999px;background:linear-gradient(90deg,'
           f'#E8436F,#F06A8C);box-shadow:0 24px 50px rgba(232,67,111,.4);display:flex;align-items:center;padding-left:70px;color:#fff;font-family:C8Man;'
           f'font-weight:700;font-size:46px;opacity:0;white-space:nowrap">{kinetic_static(i, label)}</div>'
           f'<div id="{i}_cu" style="position:absolute;left:640px;top:{fy + 60}px;opacity:0">{CURSOR}</div>')
    lst = (f'<div class="c1a" style="inset:0;perspective:1800px"><div id="{i}_l" style="position:absolute;left:130px;top:260px;width:820px;height:{len(rows) * rh}px;'
           f'transform:rotateX(38deg) rotateZ(-24deg);transform-origin:50% 30%;transform-style:preserve-3d">{inner_rows}{bar}</div></div>')
    chip = ""
    if done:
        chip = (f'<div class="c1a" id="{i}_dn" style="left:0;right:0;top:1560px;text-align:center;opacity:0"><span style="display:inline-flex;align-items:center;gap:16px;'
                f'padding:22px 40px;border-radius:999px;background:#fff;box-shadow:0 20px 50px rgba(30,160,90,.25);font-family:C8Man;font-weight:800;font-size:42px;'
                f'color:#1E9E5A">✓ {esc(done)}</span></div>')
    emit(K, i, t, dur, lst + chip, tint=tint)
    ft(K, f"#{i}_l", t, {"y": 300, "opacity": 0, "filter": "blur(14px)"}, {"y": 0, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})
    to(K, f"#{i}_l", t + .45, {"y": -160, "duration": max(.5, dur - .45), "ease": "none"})
    tf = t + min(.75, dur * .3)
    ft(K, f"#{i}_hb", tf, {"opacity": 0, "scaleX": .3, "x": -200}, {"opacity": 1, "scaleX": 1, "x": 0, "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_cu", tf + .1, {"opacity": 0, "x": 160, "y": 120}, {"opacity": 1, "x": 0, "y": 0, "duration": .3, "ease": "power2.out"})
    for k in range(len(label)):
        st(K, f"#{i}_tc{k}", tf + .15 + k * .025, {"display": "inline"})
    K.sfx(tf, "whoosh", .14); K.sfx(tf + .15, "type", .1)
    if done:
        td = t + dur * .72
        ft(K, f"#{i}_dn", td, {"opacity": 0, "y": 40, "scale": .7}, {"opacity": 1, "y": 0, "scale": 1, "duration": .3, "ease": "back.out(2)"})
        K.sfx(td, "pop", .2)
    return i


def kinetic_static(i, text):
    return "<span>" + "".join(f'<span id="{i}_tc{k}" style="display:none">{esc(ch)}</span>' for k, ch in enumerate(text)) + "</span>"


def stat_tiles(K, t, dur, value="8-10%", label="", icon="↗", tint="paper", **p):
    """the number types alone on white, then lands in a card on a tilted grid of blank tiles"""
    i = K.uid("sg"); fs = min(220, int(1500 / max(len(value), 1)))
    grid = ""
    for r in range(9):
        for c in range(4):
            grid += (f'<div style="position:absolute;left:{c * 330 - 80 + (r % 2) * 40}px;top:{r * 250 - 120}px;width:290px;height:210px;border-radius:40px;'
                     f'background:#fff;box-shadow:0 10px 30px rgba(40,60,110,.08)"></div>')
    grid = (f'<div class="c1a" style="inset:0;perspective:1600px"><div id="{i}_gr" style="position:absolute;left:-100px;top:-100px;width:1400px;height:2200px;'
            f'transform:rotateX(28deg) rotateZ(-10deg);opacity:0">{grid}</div></div>')
    big = (f'<div class="c1a" id="{i}_nb" style="left:0;right:0;top:960px;transform:translateY(-50%);text-align:center;font-family:C8Man;font-weight:800;'
           f'font-size:{fs}px;letter-spacing:-.02em;color:#141B2B">{kinetic_static(i, value)}</div>')
    card = (f'<div class="c1a" id="{i}_cd" style="left:150px;top:760px;width:780px;height:400px;border-radius:56px;background:#fff;box-shadow:0 40px 90px rgba(40,60,130,.22);'
            f'opacity:0"><div style="position:absolute;left:60px;top:70px;font-family:C8Man;font-weight:800;font-size:{int(fs * .62)}px;color:#141B2B">{esc(value)}</div>'
            f'<div style="position:absolute;left:62px;top:{90 + int(fs * .7)}px;font-family:C8Man;font-weight:600;font-size:46px;color:var(--ac)">{esc(label)}</div>'
            f'<div style="position:absolute;right:60px;bottom:60px;width:110px;height:110px;border-radius:50%;background:var(--ac);color:#fff;display:flex;'
            f'align-items:center;justify-content:center;font-family:C8Man;font-weight:800;font-size:60px;box-shadow:0 12px 30px var(--acg)">{esc(icon)}</div></div>')
    emit(K, i, t, dur, grid + big + card, tint=tint)
    for k in range(len(value)):
        st(K, f"#{i}_tc{k}", t + .05 + k * .05, {"display": "inline"})
    tc = t + max(.6, min(1.1, dur * .45))
    to(K, f"#{i}_nb", tc, {"opacity": 0, "scale": .7, "y": -40, "duration": .2})
    ft(K, f"#{i}_gr", tc - .05, {"opacity": 0, "scale": 1.3}, {"opacity": 1, "scale": 1, "duration": .45, "ease": "power3.out"})
    ft(K, f"#{i}_cd", tc, {"opacity": 0, "scale": 1.4, "rotation": -6, "filter": "blur(10px)"},
       {"opacity": 1, "scale": 1, "rotation": -4, "filter": "blur(0px)", "duration": .4, "ease": "back.out(1.6)"})
    to(K, f"#{i}_cd", tc + .4, {"rotation": 0, "y": -20, "duration": max(.3, t + dur - tc - .4), "ease": "sine.inOut"})
    K.sfx(t, "type", .12); K.sfx(tc, "pop", .22)
    return i


# ================================================================ captions on the face: a frosted white pill typed in with a caret
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    w = min(1010, len(txt) * .56 * 72 + 110)
    return w, 62, 62


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=3, cls="", place=None):
    n = min(n, 3)
    gs = caption_groups(words, emph, breaks, n)
    els = []; lay = {}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]
        ai = pick_accent(toks, emph)
        a = words[g[0]]["s"] - 0.04
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg")
        fs = 72 if len(" ".join(toks)) <= 20 else 60
        inner = "".join(f'<span class="c8w{" a" if k == ai else ""}" id="{gid}w{k}" style="display:none">{esc(x)}</span>' for k, x in enumerate(toks))
        inner = f'<span class="c8cap" id="{gid}p" style="font-size:{fs}px">{inner}<span class="c8caret" id="{gid}cr"></span></span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c1g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c1g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        ft(K, f"#{gid}p", a, {"scale": .86, "filter": "blur(8px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .2, "ease": "power3.out"})
        ft(K, f"#{gid}cr", a, {"opacity": 1}, {"opacity": 0, "duration": .25, "repeat": max(1, int((b - a) / .25)), "yoyo": True, "ease": "steps(1)"})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            st(K, f"#{gid}w{k}", tt, {"display": "inline-block"})
            ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 8}, {"opacity": 1, "y": 0, "duration": .12})
    if place:
        return {k: f'<div class="c1cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_bloom(K, T, out_sel=None, in_sel=None, **_):
    """soft white bloom: blur out -> white -> blur in"""
    i = K.uid("tb")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".46" data-track-index="{K.track()}" style="inset:0;z-index:90;'
                 f'background:radial-gradient(70% 50% at 50% 50%,#FFFFFF,rgba(255,255,255,.92) 60%,rgba(240,246,255,.85));opacity:0"></div>')
    ft(K, f"#{i}", T - .2, {"opacity": 0}, {"opacity": 1, "duration": .2, "ease": "power2.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .26, "ease": "power2.out"})
    if out_sel:
        to(K, out_sel, T - .2, {"filter": "blur(18px)", "duration": .2})
        st(K, out_sel, T + .01, {"filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(20px)"}, {"filter": "blur(0px)", "duration": .3, "ease": "power2.out", "immediateRender": False})
    K.sfx(T - .15, "whoosh", .14); K.mark(T - .2); K.mark(T)


def t_sparkle(K, T, out_sel=None, in_sel=None, **_):
    """a 4-point sparkle swoops across with a light streak, white bloom at the cut"""
    i = K.uid("tk")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .24:.3f}" data-duration=".5" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden">'
                 f'<div id="{i}_w" style="position:absolute;inset:0;background:#fff;opacity:0"></div>'
                 f'<div id="{i}_st" style="position:absolute;left:-200px;top:1200px;width:1500px;height:120px;border-radius:60px;'
                 f'background:linear-gradient(90deg,rgba(150,210,255,0),rgba(120,200,255,.9),rgba(255,255,255,0));filter:blur(10px);transform:rotate(-38deg)"></div>'
                 f'<svg id="{i}_s" style="position:absolute;left:-200px;top:1500px;overflow:visible" width="240" height="240" viewBox="-10 -10 20 20">'
                 f'<path d="M0 -10 Q 1.2 -1.2 10 0 Q 1.2 1.2 0 10 Q -1.2 1.2 -10 0 Q -1.2 -1.2 0 -10Z" fill="#5BC8FF" '
                 f'style="filter:drop-shadow(0 0 4px #fff) drop-shadow(0 0 14px #8FD6FF)"/></svg></div>')
    ft(K, f"#{i}_s", T - .24, {"x": 0, "y": 0, "rotation": 0, "scale": .6}, {"x": 1400, "y": -1300, "rotation": 200, "scale": 1.3, "duration": .5, "ease": "power2.inOut"})
    ft(K, f"#{i}_st", T - .24, {"x": -900, "opacity": 0}, {"x": 900, "opacity": 1, "duration": .5, "ease": "power2.inOut"})
    ft(K, f"#{i}_w", T - .1, {"opacity": 0}, {"opacity": .9, "duration": .1})
    to(K, f"#{i}_w", T, {"opacity": 0, "duration": .2})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(16px)", "scale": 1.04}, {"filter": "blur(0px)", "scale": 1, "duration": .28, "immediateRender": False})
    K.sfx(T - .2, "whoosh", .2); K.mark(T - .24); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, bloom=t_bloom, sparkle=t_sparkle, blob=t_bloom, flash=t_bloom, glitch=t_sparkle, diag=t_sparkle)

OWN = {"air_type": air_type, "gloss_tile": gloss_tile, "jelly_pills": jelly_pills, "float_cards": float_cards, "orb_pulse": orb_pulse,
       "ring_stat": ring_stat, "chip_track": chip_track, "tilt_list": tilt_list, "stat_tiles": stat_tiles}
DEVICES = dict(_C1.DEVICES, **OWN)
OVER_ONLY = set(_C1.OVER_ONLY)


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if kind == "glass_counter" and "to" in p:
        p["to_"] = p.pop("to"); p["to"] = p["to_"]
    return DEVICES[kind](K, t, dur, **p)


# ================================================================ reel
REEL = [
    ("air_type", {"text": "AI is changing *every* industry"}),
    ("gloss_tile", {"num": "1", "label": "The first *problem*"}),
    ("jelly_pills", {"items": ["Buyer", "Seller", "Renter"], "at": [1.0, 1.7, 2.4]}),
    ("float_cards", {"title": "New leads", "items": [{"t": "Is it still available?", "icon": "chat"}, {"t": "Missed call", "sub": "unknown number", "icon": "phone"},
                                                   {"t": "Can we book a visit?", "icon": "calendar"}]}),
    ("orb_pulse", {"icon": "mic", "items": ["Lead captured", "Visit booked", "Follow-up sent", "Reply in 2 min"]}),
    ("ring_stat", {"from": 0, "to": 60, "label": "more *productive*"}),
    ("chip_track", {"steps": [{"t": "Lead in", "icon": "inbox", "tag": "Auto"}, {"t": "Qualified", "icon": "target", "tag": "Auto"}, {"t": "Deal closed", "icon": "handshake"}],
                    "final": "Human led"}),
    ("tilt_list", {"rows": [{"name": "Dana Cole"}, {"name": "Sam Rivera"}, {"name": "Fatou Ndiaye"}, {"name": "Omar Haddad"}, {"name": "Mia Clark"},
                            {"name": "Leo Novak"}, {"name": "Ivy Chen"}], "focus": 3, "done": "Lead answered"}),
    ("stat_tiles", {"value": "8-10%", "label": "come back", "icon": "↑"}),
    ("air_type", {"text": "every single *day*", "mode": "swap", "tint": "sky"}),
]


def reel(th="sky", seg=2.6):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper8_reel"
    hf = os.path.join(ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)
    t = 0.0; cuts = []
    trs = ["bloom", "sparkle", "push", "blur"]
    for k, (kind, prm) in enumerate(REEL):
        prm = dict(prm)
        if "at" in prm:
            prm["at"] = [t + x for x in prm["at"]]
        rid = call(K, kind, t, seg, prm)
        if k:
            TRANSITIONS[trs[k % len(trs)]](K, t, out_sel=None, in_sel=f"#{rid}" if rid else None)
            cuts.append(round(t, 3))
        t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=96)
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, None, bed, -16, None, [], sfx)
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    page(hf, {"faces": FACES, "css": CSS}, W, H, total, K.els, K.js)
    json.dump({"total": total, "fps": 30, "cuts": cuts, "fx": sorted(set(K.marks))}, open(os.path.join(hf, "short.json"), "w"))
    print(f"[clipper8] reel: {len(REEL)} devices, {total:.1f}s -> render")
    shorts.render(slug); shorts.sheet(slug)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "reel":
        reel(a[1] if len(a) > 1 else "sky")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
