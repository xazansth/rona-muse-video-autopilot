# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 14 = MASCOT POP - the bright app-ad motion style (research/clippers/clipper14: BREAKDOWN.md, a 9 s 9:16 learning-app
motion ad with a cartoon mascot, music + SFX only). Rebuilt for talking heads with OUR OWN mascot ("Sprout", a lime bean with a leaf,
drawn in SVG here) - never the reference's character, brand, app UI or copy.
  * flat off-white stage #F7F7F5, one saturated accent (lime) used as big flat shapes: a hill that rises, a liquid wipe, a full
    accent stage with a giant faint word
  * the mascot carries the story: jumps onto the hill and talks in tilted speech bubbles, peeks grumpy from behind a task card,
    peeks out under a bar, squashes into an app-icon tile; squash & stretch, bounce eases (back.out), everything pops
  * soft UI: white rounded cards with soft shadows, pink "not done" pills, a hand cursor that drags things away
  * type = rounded geometric sans (Figtree ExtraBold, closest OFL to the reference's rounded app face), dark grey #3C3C3C,
    words appear one by one, older words fade to light grey
  * the face (default, 2026-10-19): the speaker PLAIN full frame 1080x1920; captions = dark grey rounded sans words in a white
    rounded chip at the lower third, the accent word in a lime pill; the mascot leans in from the side edge
  * opt-in showcase framing (the reference's portfolio look): facecam.json "show": {"layout": "showcase"} -> the speaker in a big
    rounded window on the white stage (lime hill in the bottom band), captions on the white band, the mascot rises from the window edge
  * pacing ("let the video breathe"): speaker on screen ~55-65 %+; most devices as accents over the face (mascot_peek, big_pill,
    task_card / type_line "over": true); full-screen stages short, max ~1 per 6-8 s, never two in a row

Used through studio/facecam.py with facecam.json "style": "clipper14", "behind": false, "caption": {"y": 1560, "words": 3}
(theme "lime" | "sky" | "berry"). Every studio/clipper1 device works too.

Devices (new):
  mascot_hello  lines ["Hey!", ".."], items_at [..] (one spoken word per bubble), icon (true: ends squashing into an app-icon tile), head (markup / false)
  task_card     title, rows [..] (pink "not done" pills), word (giant faint word on the accent stage), mood grumpy|happy, done (index
                list: rows that flip to a green check), over (true: only the white card + mascot at the lower third over the
                speaker), y (card top)
  peek_toast    text ("You did 0 tasks"), drag (true: a hand cursor drags the bar down first) - mascot peeks under the bar
  type_line     text ("Start learning today"), button (first word as a lime button) - words one by one, older ones fade;
                over (true: in a white rounded card in the upper third over the speaker), y
  avatar_pop    label, hair, skin, headphones - our own round 3D-ish avatar bounces in and blinks
  mascot_peek   (on the face) text, side right|left, mood - the mascot leans in from the side edge (showcase: rises from the window
                edge) and waves with a bubble
  big_pill      (on the face) word, sub - a fat lime pill word that bounces in at the chest
Transitions: goo (lime liquid wipe with a wavy edge) · drop (white stage falls in with a bounce) · pop (accent circle iris) +
clipper1's (glitch / blob -> goo, diag -> drop, so facecam's automatic choices stay in style).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re

from studio.clipper1 import *                      # noqa: F401,F403
from studio import clipper1 as _C1
from studio.clipper import esc

_rgba = _C1._rgba
FACES = _C1.FACES + [("C14F", "Figtree-600.ttf", "600"), ("C14F", "Figtree-800.ttf", "800"), ("C14F", "Figtree-900.ttf", "900")]

_L = dict(_C1._D, dark=False, bg0="#F7F7F5", bg1="#F7F7F5", tx="#3C3C3C", mu="#AFAFAF", lf="C14F", lw=800, af="C14F", aw=900, nf="C14F",
          on="#FFFFFF", ink="#3C3C3C", pink="#FF8C99", pinkbg="#FDE6E9")
THEMES = {
    "lime": dict(_L, name="Lime pop (off-white, lime green, rounded sans)", ac="#58CC02", ac2="#89E219", ac3="#46A302", pill="#58CC02",
                 body0="#9BE84B", body1="#5DBE1C", belly="#C9F59A", foot="#3E9A0E"),
    "sky": dict(_L, name="Sky pop (off-white, sky blue)", ac="#1CB0F6", ac2="#84D8FF", ac3="#1899D6", pill="#1CB0F6",
                body0="#8FDBFF", body1="#2AA8E8", belly="#D2F1FF", foot="#1580B8"),
    "berry": dict(_L, name="Berry pop (off-white, pink-magenta)", ac="#FF4B8B", ac2="#FF9CC0", ac3="#D9306E", pill="#FF4B8B",
                  body0="#FFA3C4", body1="#F0558E", belly="#FFE0EC", foot="#C23A6E"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "lime"
    return dict(THEMES[k], id=k)


def tvars(th):
    return (_C1.tvars(th) + f";--scan:0;--vig:0;--ac3:{th['ac3']};--pink:{th['pink']};--pinkbg:{th['pinkbg']};--ink:{th['ink']};"
            f"--cs:0 18px 40px rgba(60,60,60,.14)")


def showcase(hf):
    """facecam.json "show": {"layout": "showcase"} -> the old framed layout (speaker in a rounded window on the white stage)"""
    try:
        cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(hf)), "facecam.json"), encoding="utf-8"))
        return (cfg.get("show") or {}).get("layout") == "showcase"
    except Exception:
        return False


class Kit(_C1.Kit):
    def __init__(self, hf, th="lime", *a, **k):
        super().__init__(hf, "neon", *a, **k)
        self.th = theme(th)
        self.show = bool(hf) and showcase(hf)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True):
    return _C1.emit(K, i, t, dur, inner, z=z, stage=stage, style=tvars(K.th) + ";" + style, cam=cam)


CSS = _C1.CSS + """
.c1bg{background:#F7F7F5}
.c1scan,.c1vig{display:none}
.c1blob{display:none}
.m14t{font-family:'C14F';font-weight:800;color:var(--ink);letter-spacing:-.01em}
.c14bub{position:absolute;padding:22px 38px;border-radius:30px;background:#fff;font-family:'C14F';font-weight:800;color:var(--ink);white-space:nowrap;
  box-shadow:0 12px 30px rgba(60,60,60,.16),0 0 0 3px #E5E5E5}
.c14card{position:absolute;border-radius:44px;background:#fff;box-shadow:0 24px 50px rgba(30,60,10,.22),0 0 0 3px rgba(0,0,0,.04)}
.c14l{display:inline-block;font-family:'C14F';font-weight:800;font-size:76px;line-height:1.1;color:#3C3C3C;letter-spacing:-.01em}
.c14a{display:inline-block;font-family:'C14F';font-weight:900;font-size:80px;line-height:1.05;color:#fff;background:var(--ac);padding:4px 26px 10px;
  border-radius:26px;box-shadow:0 7px 0 var(--ac3);margin:0 .08em}
.c14cap{display:inline-flex;align-items:center;gap:6px;padding:12px 26px 16px;border-radius:44px;background:#fff;
  box-shadow:0 16px 40px rgba(30,40,20,.32),0 0 0 3px rgba(0,0,0,.04)}
.c14cap .c14l{font-size:66px;margin:0 .1em}.c14cap .c14a{font-size:70px}
"""


# ================================================================ our mascot "Sprout" (SVG, ids for blink / wave / squash)
def mascot(K, i, size=300, mood="happy"):
    th = K.th; b0, b1, be, fo = th["body0"], th["body1"], th["belly"], th["foot"]
    lids = mood == "grumpy"
    mouth = ('<path d="M84 150 Q 100 166 116 150 Q 100 156 84 150Z" fill="#5A1A1A"/><path d="M93 157 Q 100 162 107 157 Q 100 160 93 157Z" fill="#FF7B8A"/>'
             if mood == "happy" else ('<path d="M88 156 Q 100 150 112 156" fill="none" stroke="#3A2A1A" stroke-width="5" stroke-linecap="round"/>' if lids else
                                      '<ellipse cx="100" cy="154" rx="9" ry="11" fill="#5A1A1A"/>'))
    eye = lambda cx, s: (f'<ellipse cx="{cx}" cy="104" rx="25" ry="29" fill="#fff"/><circle cx="{cx + s * 4}" cy="{110 if lids else 106}" r="13" fill="#23201C"/>'
                         f'<circle cx="{cx + s * 4 + 4}" cy="{104 if lids else 100}" r="4.5" fill="#fff"/>')
    lid = lambda cx: f'<path d="M{cx - 28} 104 L{cx - 28} 72 L{cx + 28} 72 L{cx + 28} {102 if cx < 100 else 96} Z" fill="{b0}"/>' if lids else ""
    return (f'<svg id="{i}_m" width="{size}" height="{size * 1.1:.0f}" viewBox="0 -14 200 234" style="overflow:visible"><defs>'
            f'<radialGradient id="{i}_mg" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="{b0}"/><stop offset="1" stop-color="{b1}"/></radialGradient></defs>'
            f'<g id="{i}_mb">'
            f'<ellipse cx="72" cy="212" rx="22" ry="10" fill="{fo}"/><ellipse cx="128" cy="212" rx="22" ry="10" fill="{fo}"/>'
            f'<g id="{i}_lf"><path d="M100 26 C 100 14, 102 6, 106 -2" fill="none" stroke="{fo}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M106 -2 C 124 -14, 146 -6, 148 6 C 132 14, 114 10, 106 -2Z" fill="{b1}"/></g>'
            f'<ellipse id="{i}_al" cx="22" cy="140" rx="16" ry="26" fill="{b1}" transform="rotate(20 22 140)"/>'
            f'<g id="{i}_ar"><ellipse cx="178" cy="140" rx="16" ry="26" fill="{b1}" transform="rotate(-20 178 140)"/></g>'
            f'<path d="M100 24 C 158 24, 186 72, 186 128 C 186 186, 150 214, 100 214 C 50 214, 14 186, 14 128 C 14 72, 42 24, 100 24Z" fill="url(#{i}_mg)"/>'
            f'<ellipse cx="100" cy="170" rx="56" ry="38" fill="{be}" opacity=".85"/>'
            f'<ellipse cx="58" cy="140" rx="13" ry="8" fill="#FF8FA3" opacity=".55"/><ellipse cx="142" cy="140" rx="13" ry="8" fill="#FF8FA3" opacity=".55"/>'
            f'<g id="{i}_ey">{eye(72, 1)}{eye(128, -1)}</g>{lid(72)}{lid(128)}{mouth}'
            f'<path d="M48 60 C 60 44, 76 38, 92 36" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".45"/></g></svg>')


def blink(K, i, t, dur, every=1.4):
    n = 0; tt = t + .5
    while tt < t + dur - .2 and n < 6:
        ft(K, f"#{i}_ey", tt, {"scaleY": 1}, {"scaleY": .08, "duration": .07, "yoyo": True, "repeat": 1, "transformOrigin": "50% 50%"})
        tt += every; n += 1


def icon_tile(K, i, size=230):
    th = K.th
    return (f'<div id="{i}_ic" style="width:{size}px;height:{size}px;border-radius:{size * .26:.0f}px;background:linear-gradient(160deg,{th["body0"]},{th["body1"]});'
            f'box-shadow:0 {size * .06:.0f}px 0 {th["foot"]},0 30px 40px rgba(40,80,10,.25);display:flex;align-items:center;justify-content:center;gap:{size * .07:.0f}px">'
            + "".join(f'<div style="width:{size * .27:.0f}px;height:{size * .32:.0f}px;border-radius:50%;background:#fff;position:relative">'
                      f'<div style="position:absolute;left:{size * .08:.0f}px;top:{size * .1:.0f}px;width:{size * .13:.0f}px;height:{size * .13:.0f}px;border-radius:50%;'
                      f'background:#23201C"></div></div>' for _ in range(2)) + '</div>')


HAND = ('<svg width="120" height="130" viewBox="0 0 60 64"><path d="M20 30 L20 9 C20 5 26 5 26 9 L26 26 L26 6 C26 2 32 2 32 6 L32 26 L32 8 C32 4 38 4 38 8 L38 27 '
        'L38 14 C38 10 44 10 44 14 L44 38 C44 52 36 60 26 60 C18 60 14 56 9 48 L3 37 C1 33 6 30 9 33 L14 39 L14 30 C14 26 20 26 20 30Z" fill="#fff" '
        'stroke="#2B2B2B" stroke-width="2.6" stroke-linejoin="round"/></svg>')


def bubble(K, i, text, x, y, rot=-14, fs=58, tail="left"):
    tl = ('<svg style="position:absolute;left:-26px;bottom:14px" width="44" height="40"><path d="M44 4 L2 34 L40 30Z" fill="#fff"/></svg>' if tail == "left" else
          '<svg style="position:absolute;right:-26px;bottom:14px" width="44" height="40"><path d="M0 4 L42 34 L4 30Z" fill="#fff"/></svg>')
    return (f'<div class="c14bub" id="{i}" style="left:{x}px;top:{y}px;font-size:{fs}px;transform:rotate({rot}deg);transform-origin:{"0% 100%" if tail == "left" else "100% 100%"}">'
            f'{tl}{esc(text)}</div>')


def mtext(K, i, t, dur, text, y, size=84, step=None, color=None):
    """headline in the rounded sans: words pop one by one, *x* = accent colour"""
    toks = str(text).split(); n = len(toks) or 1
    step = step if step is not None else min(.16, dur * .4 / n)
    out = ""
    for k, w in enumerate(toks):
        acc = w.startswith("*")
        w = w.strip("*_")
        out += (f'<span class="c1w" id="{i}_t{k}" style="{"color:var(--ac)" if acc else ("color:" + color if color else "")}">{esc(w)}</span>')
        ft(K, f"#{i}_t{k}", t + .06 + k * step, {"opacity": 0, "y": 40, "scale": .6}, {"opacity": 1, "y": 0, "scale": 1, "duration": .32, "ease": "back.out(2.2)"})
    fs = int(min(size, 1900 / max(len(text), 1)))
    return f'<div class="c1a m14t" style="left:40px;right:40px;top:{y}px;text-align:center;font-size:{fs}px;line-height:1.1;transform:translateY(-50%)">{out}</div>'


# ================================================================ devices: stages
def mascot_hello(K, t, dur, lines=None, at=None, icon=True, head=False, **p):
    i = K.uid("mh"); lines = list(lines or ["Hey!", "Ready?"])
    ts = items_times(K, t + .3, max(.4, dur - .5), len(lines), at, lead=0, span=.6)
    hill_top = 1180
    inner = mtext(K, i + "h", t, dur, head, 300, 90) if head else ""
    inner += (f'<div class="c1a" id="{i}_hl" style="left:-360px;top:{hill_top}px;width:1800px;height:1800px;border-radius:50%;background:var(--ac2)"></div>'
              f'<div class="c1a" id="{i}_mw" style="left:{540 - 150}px;top:{hill_top - 315}px;transform-origin:50% 100%">{mascot(K, i, 300, "happy")}</div>')
    for k, ln in enumerate(lines):
        fsb = 64 if len(ln) < 10 else 52
        bx = int(min(640, 1040 - (len(ln) * fsb * .56 + 90)))
        inner += bubble(K, f"{i}_b{k}", ln, bx, hill_top - 470 - (20 if k else 0), -14 if k % 2 == 0 else 12, fsb)
    if icon:
        inner += f'<div class="c1a" id="{i}_iw" style="left:{540 - 130}px;top:{hill_top - 360}px;opacity:0">{icon_tile(K, i, 260)}</div>'
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_hl", t, {"y": 900, "scaleX": .3}, {"y": 0, "scaleX": 1, "duration": .42, "ease": "back.out(1.4)"})
    ft(K, f"#{i}_mw", t + .18, {"y": 420, "scaleY": 1.25, "scaleX": .8}, {"y": -90, "scaleY": 1.1, "scaleX": .92, "duration": .26, "ease": "power2.out"})
    to(K, f"#{i}_mw", t + .44, {"y": 0, "scaleY": .78, "scaleX": 1.18, "duration": .14, "ease": "power2.in"})
    to(K, f"#{i}_mw", t + .58, {"scaleY": 1, "scaleX": 1, "duration": .3, "ease": "elastic.out(1,.45)"})
    ft(K, f"#{i}_lf", t + .58, {"rotation": 0}, {"rotation": 14, "duration": .25, "yoyo": True, "repeat": 3, "transformOrigin": "0% 100%", "ease": "sine.inOut"})
    blink(K, i, t, dur)
    t_end = t + dur - (.5 if icon and dur > 1.7 else 0)
    for k, tk in enumerate(ts):
        tk = max(tk, t + .5)
        rot = -14 if k % 2 == 0 else 12
        ft(K, f"#{i}_b{k}", tk, {"scale": 0, "opacity": 0, "rotation": rot - 30}, {"scale": 1, "opacity": 1, "rotation": rot, "duration": .3, "ease": "back.out(2.4)"})
        ft(K, f"#{i}_ar", tk, {"rotation": 0}, {"rotation": -30, "duration": .14, "yoyo": True, "repeat": 3, "transformOrigin": "0% 100%"})
        ft(K, f"#{i}_mw", tk, {"rotation": 0}, {"rotation": -6 if k % 2 == 0 else 6, "duration": .2, "ease": "back.out(3)"})
        nxt = ts[k + 1] if k + 1 < len(ts) else t_end
        to(K, f"#{i}_b{k}", max(tk + .3, nxt - .12), {"scale": .3, "opacity": 0, "rotation": rot + 40, "duration": .12, "ease": "power2.in"})
        K.sfx(tk, "pop", .22)
    if icon and dur > 1.7:
        to(K, f"#{i}_hl", t_end, {"y": 1200, "duration": .35, "ease": "power3.in"})
        to(K, f"#{i}_mw", t_end, {"scaleX": 1.3, "scaleY": .5, "y": 40, "duration": .12, "ease": "power2.in"})
        to(K, f"#{i}_mw", t_end + .12, {"scale": 0, "opacity": 0, "duration": .1})
        ft(K, f"#{i}_iw", t_end + .1, {"scale": 0, "rotation": -40, "opacity": 0}, {"scale": 1, "rotation": 0, "opacity": 1, "duration": .38, "ease": "back.out(2.2)"})
        K.sfx(t_end + .1, "pop", .2)
    K.sfx(t, "whoosh", .18)
    return i


def task_card(K, t, dur, title="Daily tasks", rows=None, word="today", mood="grumpy", done=None, over=False, y=None, **p):
    i = K.uid("tc"); rows = list(rows or ["Not done", "Not done"]); done = set(done or [])
    th = K.th
    cx0, cy0, cw, ch = 150, 700, 780, 170 + 120 * len(rows)
    if over:
        cy0 = int(y or 1920 - 150 - ch)
    rws = ""
    for k, r in enumerate(rows):
        ok = k in done
        rws += (f'<div id="{i}_r{k}" style="display:flex;align-items:center;gap:26px;margin-top:30px;opacity:0">'
                f'<div style="width:8px;height:84px;border-radius:4px;background:{"var(--ac)" if ok else "var(--pink)"}"></div>'
                f'<div style="width:110px;height:64px;border-radius:22px;background:{"var(--ac)" if ok else "var(--pinkbg)"};border:3px solid {"var(--ac3)" if ok else "var(--pink)"};'
                f'display:flex;align-items:center;justify-content:center;color:#fff;font-family:C14F;font-weight:900;font-size:40px">{"&#10003;" if ok else ""}</div>'
                f'<div style="font-family:C14F;font-weight:800;font-size:46px;color:{"var(--ac3)" if ok else "var(--pink)"}">{esc(r)}</div></div>')
    inner = ("" if over else
             f'<div class="c1a" style="inset:0;background:var(--ac)"></div>'
             f'<div class="c1a" id="{i}_wd" style="left:540px;top:960px;font-family:C14F;font-weight:900;font-size:520px;line-height:1;white-space:nowrap;'
             f'color:{_rgba(th["ac3"], .55)};transform:translate(-50%,-50%) rotate(90deg)">{esc(word)}</div>')
    inner += (             f'<div class="c1a" id="{i}_mw" style="left:{cx0 + cw - 300}px;top:{cy0 + ch - 330}px;transform-origin:50% 100%">{mascot(K, i, 300, mood)}</div>'
             f'<div class="c14card" id="{i}_k" style="left:{cx0}px;top:{cy0}px;width:{cw}px;height:{ch}px;padding:40px 50px">'
             f'<div style="display:flex;align-items:center;font-family:C14F;font-weight:800;font-size:52px;color:#4B4B4B">{esc(title)}'
             f'<div style="margin-left:auto;display:flex;gap:26px;align-items:center"><svg width="54" height="44" viewBox="0 0 27 22"><path d="M8 3h17M8 11h17M8 19h17" '
             f'stroke="#777" stroke-width="2.6" stroke-linecap="round"/><circle cx="2.5" cy="3" r="2" fill="#777"/><circle cx="2.5" cy="11" r="2" fill="#777"/>'
             f'<circle cx="2.5" cy="19" r="2" fill="#777"/></svg><div style="width:62px;height:62px;border-radius:50%;background:#EEE;display:flex;align-items:center;'
             f'justify-content:center;color:#555;font-size:36px">&#10005;</div></div></div>{rws}</div>'
             f'<div class="c1a" id="{i}_bar" style="left:{cx0 + cw - 330}px;top:{cy0 + ch + 18}px;width:300px;height:22px;border-radius:11px;background:#3A3A3A"></div>')
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=False, cam=not over)
    if over:
        K.hide_caps(t, t + dur)
        to(K, f"#{i}_k,#{i}_bar,#{i}_mw", t + dur - .2, {"opacity": 0, "y": "+=60", "duration": .18})
    else:
        ft(K, f"#{i}_wd", t, {"y": 200}, {"y": -200, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_k", t, {"scale": .3, "opacity": 0, "y": 200}, {"scale": 1, "opacity": 1, "y": 0, "duration": .38, "ease": "back.out(1.6)"})
    ft(K, f"#{i}_bar", t + .2, {"scaleX": 0}, {"scaleX": 1, "duration": .3, "ease": "power3.out"})
    for k in range(len(rows)):
        tk = t + .3 + k * min(.25, dur * .2)
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .25, "ease": "power2.out"})
    tp = t + min(.7, dur * .35)
    ft(K, f"#{i}_mw", tp, {"x": -200, "y": 60, "rotation": 0}, {"x": 150, "y": -150, "rotation": 10, "duration": .4, "ease": "back.out(1.8)"})
    blink(K, i, tp, dur - (tp - t), 1.1)
    if dur > 1.6 and not over:
        tq = t + dur - .45
        to(K, f"#{i}_mw", tq - .2, {"x": 0, "y": 30, "rotation": -4, "duration": .25, "ease": "power2.inOut"})
        to(K, f"#{i}_k", tq, {"y": 1300, "rotation": 6, "filter": "blur(6px)", "duration": .4, "ease": "power3.in"})
        to(K, f"#{i}_bar", tq, {"y": 1300, "duration": .4, "ease": "power3.in"})
    K.sfx(t, "pop", .2); K.sfx(tp, "whoosh", .14)
    return i


def peek_toast(K, t, dur, text="You did 0 tasks", drag=True, mood="worried", **p):
    i = K.uid("pt"); y = 860
    inner = (f'<div class="c1a" id="{i}_tn" style="inset:0;background:var(--pinkbg);opacity:0"></div>'
             f'<div class="c1a" style="left:0;right:0;top:{y + 16}px;height:330px;overflow:hidden"><div id="{i}_mw" style="position:absolute;left:{540 - 130}px;top:330px">'
             f'{mascot(K, i, 260, "surprised")}</div></div>'
             f'<div class="c1a" id="{i}_bar" style="left:{540 - 200}px;top:{y}px;width:400px;height:28px;border-radius:14px;background:#3A3A3A"></div>'
             f'<div class="c1a" style="left:0;right:0;top:{y + 330}px;text-align:center"><span id="{i}_ts" style="display:inline-block;padding:22px 44px;border-radius:24px;'
             f'background:var(--pink);color:#fff;font-family:C14F;font-weight:800;font-size:52px;box-shadow:0 8px 0 #E0707E;opacity:0">{esc(text)}</span></div>')
    if drag:
        inner += f'<div class="c1a" id="{i}_hd" style="left:{540 + 120}px;top:{y - 40}px;opacity:0">{HAND}</div>'
    emit(K, i, t, dur, inner)
    tb = t
    if drag:
        tb = t + .55
        ft(K, f"#{i}_bar", t, {"y": -420, "scaleX": .6}, {"y": -420, "scaleX": 1, "duration": .2})
        ft(K, f"#{i}_hd", t + .05, {"opacity": 0, "y": -420, "x": 200}, {"opacity": 1, "y": -420, "x": 0, "duration": .2, "ease": "power2.out"})
        to(K, f"#{i}_hd", t + .28, {"y": 0, "duration": .3, "ease": "power2.inOut"})
        to(K, f"#{i}_bar", t + .28, {"y": 0, "duration": .3, "ease": "power2.inOut"})
        to(K, f"#{i}_hd", tb, {"x": 300, "y": -300, "opacity": 0, "rotation": 20, "duration": .3, "ease": "power2.in"})
        K.sfx(t + .28, "whoosh", .14)
    else:
        ft(K, f"#{i}_bar", t, {"scaleX": 0}, {"scaleX": 1, "duration": .25, "ease": "power3.out"})
    ft(K, f"#{i}_mw", tb, {"y": 0}, {"y": -200, "duration": .35, "ease": "back.out(1.8)"})
    ft(K, f"#{i}_tn", tb + .1, {"opacity": 0}, {"opacity": 1, "duration": .2})
    ft(K, f"#{i}_ts", tb + .2, {"opacity": 0, "y": -40, "scale": .6, "rotation": -6}, {"opacity": 1, "y": 0, "scale": 1, "rotation": -2, "duration": .34, "ease": "back.out(2.2)"})
    ft(K, f"#{i}_ts", tb + .6, {"x": 0}, {"x": 12, "duration": .05, "yoyo": True, "repeat": 5})
    blink(K, i, tb, dur - (tb - t), 1.0)
    K.sfx(tb + .2, "pop", .22)
    return i


def type_line(K, t, dur, text="Start learning today", button="Start", at=None, over=False, y=None, **p):
    i = K.uid("tl"); toks = text.split()
    has_btn = bool(button) and toks and toks[0].lower() == str(button).lower()
    ts = items_times(K, t, dur, len(toks), at, lead=.05, span=.7)
    out = ""
    for k, w in enumerate(toks):
        if k == 0 and has_btn:
            out += (f'<span class="c1w" id="{i}_w{k}" style="display:inline-block;padding:8px 34px 14px;border-radius:30px;background:var(--ac);color:#fff;'
                    f'box-shadow:0 9px 0 var(--ac3);margin-right:.2em">{esc(w)}</span>')
        else:
            out += f'<span class="c1w" id="{i}_w{k}" style="color:#3C3C3C">{esc(w)}</span>'
    if over:                                   # on the face: the line in a white rounded card in the upper third (above the head)
        fs = int(min(84, 1500 / max(len(text), 1)))
        inner = (f'<div class="c1a" style="left:0;right:0;top:{int(y or 250)}px;text-align:center;transform:translateY(-50%)"><div id="{i}_ln" class="m14t" '
                 f'style="display:inline-block;white-space:nowrap;font-size:{fs}px;padding:26px 44px 32px;border-radius:44px;background:#fff;'
                 f'box-shadow:0 20px 44px rgba(30,40,20,.3)">{out}</div></div>')
        emit(K, i, t, dur, inner, z=30, stage=False, cam=False)
        ft(K, f"#{i}_ln", t, {"scale": .5, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2)"})
        to(K, f"#{i}_ln", t + dur - .18, {"scale": .6, "opacity": 0, "duration": .16})
        K.hide_caps(t, t + dur)
    else:
        fs = int(min(120, 1700 / max(len(text), 1)))
        inner = f'<div class="c1a m14t" id="{i}_ln" style="left:0;right:0;top:960px;text-align:center;font-size:{fs}px;transform:translateY(-50%);white-space:nowrap">{out}</div>'
        emit(K, i, t, dur, inner)
    for k, tk in enumerate(ts):
        if k == 0 and has_btn:
            ft(K, f"#{i}_w0", tk, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2.6)"})
            ft(K, f"#{i}_w0", tk + .35, {"y": 0, "boxShadow": f"0 9px 0 {K.th['ac3']}"}, {"y": 7, "boxShadow": f"0 2px 0 {K.th['ac3']}", "duration": .08, "yoyo": True, "repeat": 1})
        else:
            ft(K, f"#{i}_w{k}", tk, {"opacity": 0, "y": 30, "filter": "blur(6px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .22, "ease": "power2.out"})
        for j in range(k):
            to(K, f"#{i}_w{j}", tk, {"opacity": max(0, .45 - .25 * (k - j - 1)), "duration": .2})
        K.sfx(tk, "pop", .12)
    return i


def avatar_pop(K, t, dur, label=None, skin="#B9805A", hair="#2A1C14", headphones=True, **p):
    i = K.uid("ap")
    hp = ('<path d="M44 100 C 44 40, 156 40, 156 100" fill="none" stroke="#1B1B1B" stroke-width="12"/><rect x="30" y="92" width="26" height="46" rx="12" fill="#1B1B1B"/>'
          '<rect x="144" y="92" width="26" height="46" rx="12" fill="#1B1B1B"/>' if headphones else "")
    svg = (f'<svg width="480" height="480" viewBox="0 0 200 200"><defs><radialGradient id="{i}_sk" cx=".4" cy=".35" r=".75"><stop offset="0" stop-color="#E0A67C"/>'
           f'<stop offset="1" stop-color="{skin}"/></radialGradient></defs><ellipse cx="100" cy="186" rx="50" ry="8" fill="rgba(0,0,0,.12)"/>'
           f'<ellipse cx="100" cy="104" rx="50" ry="60" fill="url(#{i}_sk)"/><path d="M52 92 C 50 50, 150 50, 148 92 C 140 70, 64 66, 52 92Z" fill="{hair}"/>'
           f'<g id="{i}_ey"><ellipse cx="82" cy="108" rx="9" ry="7" fill="#fff"/><ellipse cx="118" cy="108" rx="9" ry="7" fill="#fff"/>'
           f'<circle cx="83" cy="108" r="4.5" fill="#3B2A5A"/><circle cx="117" cy="108" r="4.5" fill="#3B2A5A"/></g>'
           f'<path d="M90 140 Q 100 146 110 140" fill="none" stroke="#7A3F2A" stroke-width="3.5" stroke-linecap="round"/>{hp}</svg>')
    inner = f'<div class="c1a" id="{i}_a" style="left:{540 - 240}px;top:{880 - 240}px">{svg}</div>'
    if label:
        inner += mtext(K, i + "l", t + .3, dur, label, 1230, 84)
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_a", t, {"scale": 0, "y": 120}, {"scale": 1, "y": 0, "duration": .42, "ease": "back.out(2.2)"})
    ft(K, f"#{i}_a", t + .42, {"rotation": 0}, {"rotation": 6, "duration": .3, "yoyo": True, "repeat": max(1, int(dur / .3) - 2), "ease": "sine.inOut"})
    blink(K, i, t, dur, 1.0)
    K.sfx(t, "pop", .22)
    return i


# ================================================================ devices: on the face
def mascot_peek(K, t, dur, text="Hey!", side="right", mood="happy", **p):
    i = K.uid("mp"); x = 700 if side == "right" else 80
    if not K.show:                             # plain full frame: the mascot leans in from the side edge at chest height, bubble beside it
        r = side == "right"; mx = 1080 - 200 if r else -80; my = 1040
        bw = int(len(text or "") * 58 * .56 + 90)
        inner = (f'<div class="c1a" style="inset:0;overflow:hidden"><div id="{i}_mw" style="position:absolute;left:{mx}px;top:{my}px;'
                 f'transform:rotate({-18 if r else 18}deg);transform-origin:50% 100%">{mascot(K, i, 280, mood)}</div></div>')
        if text:
            inner += bubble(K, f"{i}_b", text, (mx - bw - 30) if r else 230, my - 60, -8 if r else 8, 58, "right" if r else "left")
        emit(K, i, t, dur, inner, z=30, stage=False)
        ft(K, f"#{i}_mw", t, {"x": 360 if r else -360}, {"x": 0, "duration": .35, "ease": "back.out(1.8)"})
        ft(K, f"#{i}_ar", t + .3, {"rotation": 0}, {"rotation": -35, "duration": .14, "yoyo": True, "repeat": 5, "transformOrigin": "0% 100%"})
        if text:
            ft(K, f"#{i}_b", t + .25, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2.4)"})
            to(K, f"#{i}_b", t + dur - .2, {"scale": 0, "opacity": 0, "duration": .15})
        blink(K, i, t, dur, 1.0)
        to(K, f"#{i}_mw", t + dur - .25, {"x": 360 if r else -360, "duration": .25, "ease": "power2.in"})
        K.sfx(t, "pop", .2)
        return i
    inner = (f'<div class="c1a" style="left:36px;top:36px;width:1008px;height:1464px;border-radius:64px;overflow:hidden">'
             f'<div id="{i}_mw" style="position:absolute;left:{x - 36}px;top:{1464 - 290}px;transform-origin:50% 100%">{mascot(K, i, 280, mood)}</div></div>')
    if text:
        inner += bubble(K, f"{i}_b", text, x - (260 if side == "right" else -200), 1150, -10 if side == "right" else 10, 58, "right" if side == "right" else "left")
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_mw", t, {"y": 400}, {"y": 0, "duration": .35, "ease": "back.out(1.8)"})
    ft(K, f"#{i}_ar", t + .3, {"rotation": 0}, {"rotation": -35, "duration": .14, "yoyo": True, "repeat": 5, "transformOrigin": "0% 100%"})
    if text:
        ft(K, f"#{i}_b", t + .25, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2.4)"})
    blink(K, i, t, dur, 1.0)
    to(K, f"#{i}_mw", t + dur - .25, {"y": 400, "duration": .25, "ease": "power2.in"})
    if text:
        to(K, f"#{i}_b", t + dur - .2, {"scale": 0, "opacity": 0, "duration": .15})
    K.sfx(t, "pop", .2)
    return i


def big_pill(K, t, dur, word=None, sub=None, y=1180, **p):
    i = K.uid("bp")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[0][0] if its else "")
    fs = int(min(130, 1500 / max(len(word), 1)))
    inner = (f'<div class="c1a" style="left:0;right:0;top:{y}px;text-align:center;transform:translateY(-50%)"><span id="{i}_p" class="c14a" '
             f'style="font-size:{fs}px;padding:10px 48px 18px;border-radius:40px;box-shadow:0 12px 0 var(--ac3),0 30px 50px rgba(0,0,0,.25)">{esc(word)}</span></div>')
    if sub:
        inner += (f'<div class="c1a" style="left:0;right:0;top:{y - fs - 40}px;text-align:center"><span id="{i}_s" class="c14bub" style="position:relative;'
                  f'font-size:46px;display:inline-block">{esc(sub)}</span></div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_p", t, {"scale": 0, "rotation": -12}, {"scale": 1, "rotation": -3, "duration": .34, "ease": "back.out(2.6)"})
    if sub:
        ft(K, f"#{i}_s", t + .15, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .28, "ease": "back.out(2.4)"})
    to(K, f"#{i}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    K.sfx(t, "pop", .24)
    return i


# ================================================================ captions on the white band: dark grey rounded sans + accent word in a lime pill
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    return min(1040, len(txt) * .55 * 70 + 100), 56, 56


def captions_html(K, words, emph=None, y=1700, breaks=(), total=None, n=3, cls="", place=None):
    gs = caption_groups(words, emph, breaks, n)
    els = []
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]; ai = pick_accent(toks, emph)
        a = words[g[0]]["s"] - 0.04
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        gid = K.uid("cg")
        inner = "".join((f'<span class="c14a" id="{gid}w{k}">{esc(x)}</span>' if k == ai else f'<span class="c14l c1w" id="{gid}w{k}">{esc(x)}</span>')
                        for k, x in enumerate(toks))
        if not K.show:                          # plain full frame: the line sits in a white rounded chip so it reads on the video
            inner = f'<span class="c14cap" id="{gid}b">{inner}</span>'
        els.append(f'<div class="c1g" id="{gid}" style="white-space:nowrap">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        if not K.show:
            ft(K, f"#{gid}b", a, {"scale": .6, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .22, "ease": "back.out(2)"})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 26, "scale": .7}, {"opacity": 1, "y": 0, "scale": 1, "duration": .22, "ease": "back.out(2.4)"})
    th = K.th
    if total and K.show:                                               # the layout: speaker in a big rounded window on the white stage (z 3, under captions)
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="9" style="inset:0;z-index:3;overflow:hidden;pointer-events:none">'
                     f'<div style="position:absolute;left:36px;top:36px;width:1008px;height:1464px;border-radius:64px;box-shadow:0 0 0 1600px #F7F7F5,'
                     f'inset 0 0 0 3px rgba(0,0,0,.05)"></div>'
                     f'<div style="position:absolute;left:-300px;top:1790px;width:900px;height:600px;border-radius:50%;background:{th["ac2"]}"></div>'
                     f'<div style="position:absolute;left:760px;top:1840px;width:700px;height:500px;border-radius:50%;background:{th["ac"]}"></div></div>')
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_goo(K, T, **_):
    i = K.uid("tg"); th = K.th
    wave = "M0 220 C 140 120, 260 40, 420 110 C 560 170, 650 20, 800 70 C 920 110, 1000 30, 1080 90 L1080 2700 L0 2700Z"
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .3:.3f}" data-duration=".62" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<svg id="{i}_a" style="position:absolute;left:0;top:0" width="1080" height="2700" viewBox="0 0 1080 2700"><path d="{wave}" fill="{th["ac2"]}"/></svg>'
                 f'<svg id="{i}_b" style="position:absolute;left:0;top:0" width="1080" height="2700" viewBox="0 0 1080 2700"><path d="{wave}" fill="{th["ac"]}" '
                 f'transform="translate(1080 0) scale(-1 1)"/></svg></div>')
    ft(K, f"#{i}_a", T - .3, {"y": 1950}, {"y": -2800, "duration": .62, "ease": "power2.inOut"})
    ft(K, f"#{i}_b", T - .24, {"y": 2050}, {"y": -2800, "duration": .56, "ease": "power2.inOut"})
    K.sfx(T - .25, "whoosh", .22); K.mark(T - .3); K.mark(T)


def t_drop(K, T, out_sel=None, in_sel=None, **_):
    if in_sel:
        ft(K, in_sel, T, {"y": -1920}, {"y": 0, "duration": .42, "ease": "bounce.out", "immediateRender": False})
    if out_sel:
        to(K, out_sel, T - .01, {"y": 0, "duration": .01})
    K.sfx(T, "whoosh", .18); K.sfx(T + .3, "pop", .16); K.mark(T)


def t_pop(K, T, **_):
    i = K.uid("tp")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".45" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<div id="{i}_c" style="position:absolute;left:{540 - 1200}px;top:{960 - 1200}px;width:2400px;height:2400px;border-radius:50%;background:{K.th["ac"]}"></div></div>')
    ft(K, f"#{i}_c", T - .2, {"scale": 0}, {"scale": 1, "duration": .2, "ease": "power2.in"})
    to(K, f"#{i}_c", T, {"scale": 0, "duration": .25, "ease": "power2.out"})
    K.sfx(T - .15, "pop", .2); K.mark(T - .2); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, goo=t_goo, drop=t_drop, pop=t_pop, glitch=t_goo, blob=t_goo, diag=t_drop)

DEVICES = dict(_C1.DEVICES, mascot_hello=mascot_hello, task_card=task_card, peek_toast=peek_toast, type_line=type_line, avatar_pop=avatar_pop,
               mascot_peek=mascot_peek, big_pill=big_pill)
OVER_ONLY = _C1.OVER_ONLY | {"mascot_peek", "big_pill"}


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if kind == "glass_counter" and "to" in p:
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
