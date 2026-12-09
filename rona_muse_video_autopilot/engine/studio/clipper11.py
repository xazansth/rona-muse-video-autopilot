# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 11 = LILAC PITCH - the soft-UI agency promo look (research/clippers/clipper11: BREAKDOWN.md + frames/, a 10 s motion-design
studio ad with NO speaker). For the facecam editor the speaker lives INSIDE a rounded app-card on the stage (the reference's avatar
app-icon card, here with the real person); everything else is pure UI motion. Let it breathe: the speaker on screen most of the time (55-75 % face), graphics = short accents / brief cut-aways.
Built on studio/clipper1; our own shapes, never the
reference's brands / logos / mascot / copy:
  * stages: near-black violet (#07060C + violet haze) for the opening, then a white-lavender stage (#FBFAFF + soft #8B5CF6 glows)
  * type: Inter Tight 500-600, lowercase, words blur in one by one from the right in ONE line, the newest word light, then darkening
    (white on dark, #17123A on light); accents = violet #7C4DFF, lilac #C9B8FF, dark-violet pills #2A1A5E; a bubbly outlined
    marker title (Bricolage Grotesque 800, white fill, violet stroke) for the one "call to action"
  * devices act out the pitch: pixel-glitch type, a row of glossy app cards panning by, a "from me!" tilted tag with sparkles, a
    two-tone violet ribbon dropping behind an app-icon card + floating 3D tiles, rotating light rays behind a pill that flips upright
    and gets clicked, a chat icon with a red badge at the end
  * transitions: pixel (violet blocks dissolve), bloom (white-lilac bloom - dark to light), + clipper1 blur / push / flash

Themes: lilac (default, light stage) · night (dark violet stage) · aqua (mint-teal accent, light stage).

Devices: fn(K, t, dur, **params); "items_at": spoken words or output seconds.
  pixel_type   text ("*word*" = accent), dark (stage)                       words type in with violet pixel blocks + italic->upright
  card_row     cards [{icon, t, kind: "white" | "glass" | "photo", frame}], text (word over the row), tag ("from me!")
                                                                                cards slide in from the right, the camera pans, a tag pops
  ribbon_card  title ("Request|project", "|" = line break), icons [names], face (true: the speaker in the app card)
                                                                                violet ribbon drops, app card pops, tiles float around
  ray_pill     text, click (time / word)                                         light rays spin, the tilted pill flips upright, cursor clicks
  chat_end     text, badge (count)                                               words blur in, a chat icon with a red badge stays
  + every clipper1 device restyled by the theme (white stage + violet accent: ui_pop, stack_list, glass_counter ...).
Face layout: the speaker in a rounded card (CSS on #facew) - facecam.json "behind": false.
Transitions (facecam beat "in"/"out"): pixel · bloom · blur · push · flash · glitch · card · cut.

  python -m studio.clipper11 reel [theme]
  python -m studio.clipper11 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio import clipper1 as _C1
from studio.clipper1 import *                       # noqa: F401,F403
from studio.clipper1 import _rgba
from studio.clipper import esc
from studio.clipper13_icons import icon, glyph, still

FACES = _C1.FACES + [("C11T", "InterTight-600.ttf", "600"), ("C11T4", "InterTight-400.ttf", "400"), ("C11Bub", "BricolageGrotesque-800.ttf", "800"),
                     ("C11TI", "InterTight-600i.ttf", "600")]
_B = dict(_C1.THEMES["violet"], lf="C11T", lw=600, af="C11T", aw=600, nf="C11T", pill="#2A1A5E", on="#FFFFFF")
THEMES = {
    "lilac": dict(_B, name="Lilac pitch (white-lavender stage, violet UI)", dark=False, bg0="#FFFFFF", bg1="#EEE8FF", ac="#7C4DFF", ac2="#C9B8FF",
                  tx="#17123A", mu="#8C86A8", ink="#17123A"),
    "night": dict(_B, name="Night pitch (black-violet stage, violet glow)", dark=True, bg0="#1C1233", bg1="#05040A", ac="#8B5CF6", ac2="#D9CCFF",
                  tx="#FFFFFF", mu="#A49CC0", ink="#FFFFFF"),
    "aqua": dict(_B, name="Aqua pitch (white stage, teal UI)", dark=False, bg0="#FFFFFF", bg1="#E3F6F4", ac="#14B8A6", ac2="#A7F3EA", tx="#0F2A2A",
                 mu="#7A9896", pill="#0F3B38", ink="#0F2A2A"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "lilac"
    return dict(THEMES[k], id=k)


class Kit(_C1.Kit):
    def __init__(self, hf, th="lilac", *a, **kw):
        super().__init__(hf, theme(th), *a, **kw)

    def emoji(self, char, size, style=""):
        """drawn line icons (studio.clipper13_icons) for icon names - clipper1 devices pass their icons through here"""
        if isinstance(char, str) and char.startswith("i:"):      # "i:flask" = force the icon (word-like names count as text in icon_orbit)
            char = char[2:]
        s = icon(char, size, "currentColor", 1.9) if isinstance(char, str) else None
        if s:
            return f'<span style="display:inline-flex;{style}">{s}</span>'
        return super().emoji(char, size, style)


WINDOW = True                                   # the speaker always sits in a card: full-frame talkfx clips are skipped (studio/talkfx)
CSS = _C1.CSS + """
#facew{inset:auto!important;left:110px!important;top:250px!important;width:860px!important;height:1290px!important;border-radius:72px!important;
  box-shadow:0 0 0 12px #fff,0 40px 90px rgba(76,40,170,.35),0 0 120px rgba(124,77,255,.35)!important}
.c11cap{position:absolute;left:30px;right:30px;height:0}
.c11g{position:absolute;left:0;right:0;top:0;transform:translateY(-50%);text-align:center;opacity:0;white-space:nowrap}
.c11w{display:inline-block;margin:0 .13em;font-family:'C11T';font-weight:600;letter-spacing:-.015em}
.c11dark{position:absolute;inset:0;background:radial-gradient(70% 45% at 50% 50%,#1A1030 0%,#07060C 70%,#030206 100%)}
.c11lite{position:absolute;inset:0;background:radial-gradient(80% 60% at 50% 50%,#FFFFFF 0%,#F6F2FF 60%,#ECE4FF 100%)}
.c11haze{position:absolute;border-radius:50%;filter:blur(90px)}
.c11tile{position:absolute;border-radius:30px;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(145deg,#9B7BFF 0%,#6D3FF0 55%,#4A23B8 100%);box-shadow:inset 0 -10px 18px rgba(20,0,80,.35),inset 0 8px 14px rgba(255,255,255,.45),
  0 18px 30px rgba(60,20,160,.35)}
.c11glass{position:absolute;border-radius:40px;background:linear-gradient(160deg,rgba(255,255,255,.95),rgba(236,230,255,.85));
  box-shadow:0 30px 60px rgba(60,30,150,.25),inset 0 2px 0 #fff,0 0 0 1.5px rgba(124,77,255,.15)}
"""


def _stage(K, dark=None):
    dark = K.th["dark"] if dark is None else dark
    if dark:
        return ('<div class="c11dark"></div><div class="c11haze" style="left:240px;top:600px;width:600px;height:600px;background:rgba(124,77,255,.25)"></div>')
    return (f'<div class="c11lite"></div><div class="c11haze" style="left:-200px;top:1300px;width:800px;height:700px;background:{_rgba(K.th["ac"], .18)}"></div>'
            f'<div class="c11haze" style="left:600px;top:-200px;width:700px;height:600px;background:{_rgba(K.th["ac2"], .35)}"></div>')


# ================================================================ captions: one clean line under the card, words blur in from the right
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    return min(1020, len(txt) * 30 + 40), 40, 40


def captions_html(K, words, emph=None, y=1680, breaks=(), total=None, n=4, cls="", place=None):
    gs = caption_groups(words, emph, breaks, n)
    ink = K.th.get("ink", K.th["tx"]); els = []; lay = {}
    em = {tok(e) for e in (emph or [])}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]).lower() for i in g]
        a = max(0.0, words[g[0]]["s"] - 0.04)
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg"); fs = int(max(46, min(64, 960 / max(1, .5 * len(" ".join(toks))))))
        inner = "".join(f'<span class="c11w" id="{gid}w{k}" style="font-size:{fs}px;color:{K.th["ac"] if tok(x) in em else ink}">{esc(x)}</span>'
                        for k, x in enumerate(toks))
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c11g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c11g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1})
        ft(K, f"#{gid}", b - .12, {"opacity": 1, "filter": "blur(0px)"}, {"opacity": 0, "filter": "blur(8px)", "duration": .12})
        st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g):
            tk = max(a, words[i]["s"] - .05)
            ft(K, f"#{gid}w{k}", tk, {"opacity": 0, "x": 40, "filter": "blur(10px)"}, {"opacity": .45, "x": 0, "filter": "blur(0px)", "duration": .16, "ease": "power2.out"})
            to(K, f"#{gid}w{k}", tk + .2, {"opacity": 1, "duration": .2})
    if place:
        return {k: f'<div class="c11cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c11cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ devices (full screen)
def pixel_type(K, t, dur, text=None, dark=True, **_):
    i = K.uid("px"); its = words_for(K, t, dur, text) or [("hey", t + .05, True)]
    col = "#fff" if dark else K.th["tx"]
    line = "".join(f'<span class="c11w" id="{i}_w{k}" style="font-size:96px;color:{K.th["ac2"] if a else col}">{esc(w.lower())}</span>' for k, (w, _, a) in enumerate(its))
    rnd = random.Random(int(t * 10) + 3); blocks = ""
    for k in range(18):
        s = rnd.choice([40, 56, 72, 90]); x = rnd.uniform(150, 870); y = rnd.uniform(820, 1100)
        blocks += (f'<i class="c1a" id="{i}_b{k}" style="left:{x:.0f}px;top:{y:.0f}px;width:{s}px;height:{s * rnd.uniform(.5, 1.2):.0f}px;'
                   f'background:{_rgba(K.th["ac"], rnd.uniform(.35, .85))};opacity:0"></i>')
    inner = _stage(K, dark) + blocks + f'<div class="c1a" id="{i}_l" style="left:0;right:0;top:960px;transform:translateY(-50%);text-align:center;white-space:nowrap">{line}</div>'
    emit(K, i, t, dur, inner, stage=False)
    for k in range(18):
        t0 = t + rnd.uniform(0, .35)
        ft(K, f"#{i}_b{k}", t0, {"opacity": 0}, {"opacity": 1, "duration": .04})
        to(K, f"#{i}_b{k}", t0 + rnd.uniform(.08, .25), {"opacity": 0, "x": rnd.uniform(-60, 60), "duration": .06})
    for k, (w, tk, a) in enumerate(its):
        ft(K, f"#{i}_w{k}", tk, {"opacity": 0, "skewX": -16, "x": 30, "filter": "blur(10px)", "color": K.th["ac"]},
           {"opacity": 1, "skewX": 0, "x": 0, "filter": "blur(0px)", "duration": .22, "ease": "power3.out"})
        to(K, f"#{i}_w{k}", tk + .22, {"color": K.th["ac2"] if a else col, "duration": .2})
    ft(K, f"#{i}_l", t, {"scale": 1.0}, {"scale": 1.05, "duration": dur, "ease": "none"})
    K.sfx(t, "glitch" if False else "whoosh", .14); K.sfx(t + .05, "type", .16)
    return i


def card_row(K, t, dur, cards=None, text="better motion", tag="from me!", dark=True, **_):
    i = K.uid("cr")
    cards = list(cards or [{"icon": "play", "kind": "white"}, {"icon": "chart", "kind": "glass"}, {"icon": "chat", "kind": "white"}, {"icon": "star", "kind": "glass"}])
    cw = 300; gap = 36; n = len(cards); tw = n * cw + (n - 1) * gap
    row = ""
    for k, c in enumerate(cards):
        kind = c.get("kind", "white")
        if kind == "photo" and c.get("frame") is not None:
            src = still(K, float(c["frame"]), c.get("crop"), c.get("grade", "cool"))
            body = (f'<img src="{src}" style="width:100%;height:100%;object-fit:cover;filter:blur(1px) saturate(1.2)">' if src else "")
            bg = "#222"
        elif kind == "glass":
            body = glyph(K, c.get("icon", "star"), 120, "#fff", 1.8); bg = f"linear-gradient(150deg,{_rgba(K.th['ac2'], .9)},{K.th['ac']} 60%,#3B1C9C)"
        else:
            body = (f'<div style="width:150px;height:150px;border-radius:40px;background:#16122A;display:flex;align-items:center;justify-content:center;'
                    f'box-shadow:inset 0 0 30px {_rgba(K.th["ac"], .5)}">{glyph(K, c.get("icon", "play"), 84, K.th["ac2"], 2)}</div>'); bg = "linear-gradient(160deg,#FFFFFF,#ECE7FB)"
        row += (f'<div class="c1a" id="{i}_c{k}" style="left:{k * (cw + gap)}px;top:0;width:{cw}px;height:{cw}px;border-radius:44px;overflow:hidden;background:{bg};'
                f'display:flex;align-items:center;justify-content:center;box-shadow:0 0 50px {_rgba(K.th["ac"], .35)},0 24px 50px rgba(0,0,0,.45)">{body}</div>')
    x0 = 540 - cw // 2
    inner = _stage(K, dark) + f'<div class="c1a" id="{i}_row" style="left:{x0}px;top:{960 - cw // 2}px;width:{tw}px;height:{cw}px">{row}</div>'
    inner += (f'<div class="c1a" id="{i}_tx" style="left:0;right:0;top:960px;transform:translateY(-50%);text-align:center;opacity:0">'
              f'<span class="c11w" style="font-size:84px;color:{"#fff" if dark else K.th["tx"]};text-shadow:0 0 40px {_rgba(K.th["ac"], .6)}">{esc(text)}</span></div>')
    if tag:
        inner += (f'<div class="c1a" id="{i}_tg" style="left:640px;top:690px;padding:16px 34px;border-radius:30px 30px 30px 8px;background:{K.th["ac"]};color:#fff;'
                  f'font-family:C11TI;font-size:44px;transform:rotate(12deg);box-shadow:0 12px 30px {_rgba(K.th["ac"], .5)},inset 0 2px 0 rgba(255,255,255,.35);opacity:0">'
                  f'{esc(tag)}</div><div class="c1a" id="{i}_sp" style="left:610px;top:640px;width:70px;height:70px;opacity:0">{glyph(K, "star", 70, "#fff", 0)}</div>')
    emit(K, i, t, dur, inner, stage=False)
    t1 = t + dur * .5
    ft(K, f"#{i}_row", t, {"x": 900}, {"x": -(tw - cw) * .55, "duration": max(.6, t1 - t), "ease": "power2.out"})
    for k in range(n):
        ft(K, f"#{i}_c{k}", t + k * .07, {"scale": .6, "opacity": 0, "rotationY": 40}, {"scale": 1, "opacity": 1, "rotationY": 0, "duration": .35, "ease": "back.out(1.5)"})
    to(K, f"#{i}_row", t1, {"scale": .5, "opacity": 0, "filter": "blur(14px)", "duration": .25, "ease": "power2.in"})
    ft(K, f"#{i}_tx", t1 + .05, {"opacity": 0, "scaleX": 1.35, "filter": "blur(12px)"}, {"opacity": 1, "scaleX": 1, "filter": "blur(0px)", "duration": .35, "ease": "expo.out"})
    if tag:
        ft(K, f"#{i}_tg", t1 + .25, {"opacity": 0, "scale": .3, "rotation": -20}, {"opacity": 1, "scale": 1, "rotation": 12, "duration": .3, "ease": "back.out(2.4)"})
        ft(K, f"#{i}_sp", t1 + .3, {"opacity": 0, "scale": 0, "rotation": -90}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .3, "ease": "back.out(2)"})
        to(K, f"#{i}_sp", t1 + .7, {"scale": .7, "duration": .4, "yoyo": True, "repeat": 2})
        K.sfx(t1 + .25, "pop", .18)
    K.sfx(t, "whoosh", .18); K.sfx(t1, "whoosh", .14)
    return i


def ribbon_card(K, t, dur, title="Request|project", icons=None, face=True, **_):
    i = K.uid("rb"); icons = list(icons or ["camera", "film", "pen", "gear"])
    l1, _, l2 = title.partition("|")
    card_in = (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
               f'src="{K.face}" data-volume="0" style="position:absolute;left:-60px;top:-40px;width:400px;height:711px;object-fit:cover"></video>'
               if face and K.face else f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center">{glyph(K, "person", 180, K.th["ac"], 1.6)}</div>')
    inner = _stage(K, False)
    inner += (f'<div class="c1a" id="{i}_rb" style="left:350px;top:-40px;width:380px;height:2000px;transform-origin:50% 0">'
              f'<div style="position:absolute;inset:0;background:linear-gradient(90deg,{K.th["ac"]} 0 50%,{_rgba(K.th["ac"], .78)} 50% 100%);'
              f'clip-path:polygon(4% 0,96% 0,88% 50%,100% 100%,0 100%,12% 50%)"></div></div>')
    inner += (f'<div class="c1a" id="{i}_k" style="left:340px;top:640px;width:400px;height:400px;border-radius:96px;background:#fff;padding:22px;'
              f'box-shadow:0 0 0 10px {_rgba(K.th["ac2"], .6)},0 40px 80px rgba(60,20,160,.35),0 0 90px {_rgba(K.th["ac"], .45)}">'
              f'<div style="position:relative;width:100%;height:100%;border-radius:76px;overflow:hidden;background:#F2EEFF">{card_in}</div></div>')
    stroke = f"-webkit-text-stroke:10px {K.th['ac']};paint-order:stroke fill"
    inner += (f'<div class="c1a" id="{i}_tt" style="left:0;right:0;top:1080px;text-align:center;font-family:C11Bub;font-weight:800;color:#fff;line-height:.95;'
              f'filter:drop-shadow(0 10px 20px rgba(60,20,160,.35))"><div style="font-size:120px;{stroke}">{esc(l1)}</div>'
              f'<div style="font-size:150px;text-transform:uppercase;{stroke}">{esc(l2)}</div></div>')
    pos = [(250, 600), (830, 620), (220, 860), (860, 880), (300, 1430), (790, 1400)]
    for k, nm in enumerate(icons[:6]):
        x, y = pos[k]; s = 120 - (k % 2) * 16
        inner += (f'<div class="c11tile" id="{i}_i{k}" style="left:{x - s / 2:.0f}px;top:{y - s / 2:.0f}px;width:{s}px;height:{s}px;transform:rotate({(-1) ** k * 14}deg)">'
                  f'{glyph(K, nm, int(s * .55), "#fff", 2.1)}</div>')
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_rb", t, {"scaleY": 0}, {"scaleY": 1, "duration": .35, "ease": "power3.out"})
    ft(K, f"#{i}_k", t + .12, {"scale": 0, "rotation": -25}, {"scale": 1, "rotation": 0, "duration": .45, "ease": "back.out(1.7)"})
    ft(K, f"#{i}_tt", t + .3, {"scale": .4, "opacity": 0, "y": 60}, {"scale": 1, "opacity": 1, "y": 0, "duration": .4, "ease": "back.out(2)"})
    for k in range(min(6, len(icons))):
        x, y = pos[k]; dx = (x - 540) * .5
        ft(K, f"#{i}_i{k}", t + .25 + k * .06, {"x": -dx, "y": 960 - y, "scale": 0, "opacity": 0}, {"x": 0, "y": 0, "scale": 1, "opacity": 1, "duration": .45, "ease": "back.out(1.6)"})
        ft(K, f"#{i}_i{k}", t + .7, {"y": 0}, {"y": -18 if k % 2 else 18, "duration": .7, "yoyo": True, "repeat": max(1, int(dur / .7)), "ease": "sine.inOut"})
    to(K, f"#{i}_k", t + dur - .3, {"rotation": 12, "scale": 1.05, "duration": .3, "ease": "power2.in"})
    K.sfx(t, "whoosh", .2); K.sfx(t + .15, "pop", .2)
    return i


def ray_pill(K, t, dur, text="few spots left...", click=None, **_):
    i = K.uid("rp"); clk = K.when(click, None) or t + max(.7, dur * .55)
    rays = (f'<div class="c1a" id="{i}_ry" style="left:-460px;top:-60px;width:2000px;height:2000px;border-radius:50%;'
            f'background:repeating-conic-gradient(from 0deg,{_rgba(K.th["ac"], .85)} 0deg 16deg,transparent 16deg 45deg);filter:blur(36px);'
            f'-webkit-mask-image:radial-gradient(circle,#000 10%,transparent 62%);mask-image:radial-gradient(circle,#000 10%,transparent 62%)"></div>')
    pill = (f'<div class="c1a" id="{i}_p" style="left:210px;top:890px;width:660px;height:140px;border-radius:70px;background:{K.th["pill"]};'
            f'display:flex;align-items:center;justify-content:center;gap:24px;font-family:C11T;font-size:54px;color:#fff;'
            f'box-shadow:0 0 0 6px {_rgba(K.th["ac2"], .55)},0 24px 60px rgba(40,10,120,.45)"><i style="width:16px;height:16px;border-radius:50%;'
            f'background:{K.th["ac2"]};box-shadow:0 0 12px {K.th["ac2"]}"></i>{esc(text)}</div>')
    inner = _stage(K, False) + rays + pill + ripple(K, i, clk, 600, 960, 110, K.th["ac"]) + cursor_click(K, i, clk, 600, 975, (360, 420))
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_ry", t, {"rotation": 0, "scale": .6, "opacity": 0}, {"rotation": 70, "scale": 1, "opacity": 1, "duration": max(.6, clk - t), "ease": "power1.out"})
    to(K, f"#{i}_ry", clk + .05, {"opacity": 0, "scale": 1.3, "duration": .35})
    ft(K, f"#{i}_p", t, {"rotation": 28, "scale": .7, "opacity": 0, "filter": "blur(10px)", "rotationX": 50},
       {"rotation": -14, "scale": 1, "opacity": 1, "filter": "blur(0px)", "rotationX": 0, "duration": .4, "ease": "power3.out"})
    to(K, f"#{i}_p", t + .5, {"rotation": 0, "duration": .35, "ease": "back.out(2)"})
    ft(K, f"#{i}_p", clk, {"scale": .9}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
    to(K, f"#{i}_cur", clk + .35, {"x": 420, "y": -380, "rotation": 30, "opacity": 0, "duration": .4, "ease": "power2.in"})
    K.sfx(t, "whoosh", .18)
    return i


CHAT = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">'
        '<path d="M12 3.5c5 0 9 3.4 9 7.7s-4 7.7-9 7.7c-1.2 0-2.3-.2-3.4-.5L4 20l1.2-3.6C3.8 15 3 13.2 3 11.2 3 6.9 7 3.5 12 3.5z"/>'
        '<path d="M8 11.3h.01M12 11.3h.01M16 11.3h.01" stroke-width="2.6"/></svg>')


def chat_end(K, t, dur, text="see you in my", badge="1", **_):
    i = K.uid("ce"); ws = text.split(); ts = items_times(K, t, dur, len(ws), None, lead=.05, span=.4)
    line = "".join(f'<span class="c11w" id="{i}_w{k}" style="font-size:72px;color:{K.th["tx"]}">{esc(w)}</span>' for k, w in enumerate(ws))
    icon_ = (f'<span id="{i}_ic" style="display:inline-block;position:relative;vertical-align:middle;margin-left:12px">{CHAT.replace("{s}", "84").replace("{c}", K.th["mu"])}'
             f'<i id="{i}_bd" style="position:absolute;right:-6px;top:-4px;width:30px;height:30px;border-radius:50%;background:#FF3B4E;color:#fff;font:700 18px/30px C11T;'
             f'text-align:center;font-style:normal;box-shadow:0 0 0 4px #fff">{esc(badge)}</i></span>')
    inner = _stage(K, False) + f'<div class="c1a" style="left:0;right:0;top:960px;transform:translateY(-50%);text-align:center;white-space:nowrap">{line}{icon_}</div>'
    emit(K, i, t, dur, inner, stage=False)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_w{k}", tk, {"opacity": 0, "x": 40, "filter": "blur(10px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .2})
    ti = ts[-1] + .2
    ft(K, f"#{i}_ic", ti, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2.4)"})
    ft(K, f"#{i}_bd", ti + .3, {"scale": 0}, {"scale": 1, "duration": .25, "ease": "back.out(3)"})
    tf = t + dur * .7
    for k in range(len(ws)):
        to(K, f"#{i}_w{k}", tf + k * .04, {"opacity": 0, "filter": "blur(10px)", "duration": .2})
    K.sfx(ti + .3, "pop", .2)
    return i


# ================================================================ transitions
def t_pixel(K, T, **_):
    i = K.uid("tpx"); rnd = random.Random(int(T * 100)); bl = ""
    for k in range(40):
        s = rnd.choice([90, 120, 160, 220]); x = rnd.uniform(-60, 1060); y = rnd.uniform(-60, 1880)
        bl += (f'<i id="{i}_b{k}" style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:{s}px;height:{s}px;'
               f'background:{rnd.choice([K.th["ac"], K.th["ac2"], "#2A1A5E"])};opacity:0"></i>')
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .15:.3f}" data-duration=".34" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">{bl}</div>')
    for k in range(40):
        t0 = T - .15 + rnd.uniform(0, .12)
        st(K, f"#{i}_b{k}", t0, {"opacity": 1}); st(K, f"#{i}_b{k}", t0 + rnd.uniform(.08, .2), {"opacity": 0})
    K.sfx(T - .12, "whoosh", .18); K.mark(T - .15); K.mark(T)


def t_bloom(K, T, **_):
    i = K.uid("tbl")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".5" data-track-index="{K.track()}" style="inset:0;z-index:90;pointer-events:none;'
                 f'background:radial-gradient(circle at 50% 50%,#FFFFFF 0%,{K.th["ac2"]} 45%,{_rgba(K.th["ac"], .6)} 100%);opacity:0"></div>')
    ft(K, f"#{i}", T - .2, {"opacity": 0}, {"opacity": 1, "duration": .2, "ease": "power2.in"})
    to(K, f"#{i}", T + .02, {"opacity": 0, "duration": .28, "ease": "power2.out"})
    K.sfx(T - .2, "whoosh", .18); K.mark(T - .2); K.mark(T)


def _safe(fn):
    """GSAP shifts the WHOLE timeline when a tween sits at a negative time (each one adds up): no transition in the first 0.25 s"""
    def f(K, T, **kw):
        if T < 0.25:
            return None
        return fn(K, T, **kw)
    return f


TRANSITIONS = {k: _safe(v) for k, v in dict(_C1.TRANSITIONS, pixel=t_pixel, bloom=t_bloom).items()}
DEVICES = dict(_C1.DEVICES, pixel_type=pixel_type, card_row=card_row, ribbon_card=ribbon_card, ray_pill=ray_pill, chat_end=chat_end)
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


REEL = [
    ("pixel_type", {"text": "hey do you *need*"}),
    ("card_row", {"text": "better motion"}),
    ("ribbon_card", {"face": False}),
    ("ray_pill", {}),
    ("chat_end", {}),
    ("ui_pop", {"kind": "button", "text": "Book a call", "label": "Booked", "head": False}),
]


def reel(th="lilac", seg=2.0):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper11_reel"
    hf = os.path.join(_C1.ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(_C1.ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)
    t = 0.0
    for kind, prm in REEL:
        call(K, kind, t, seg, prm); t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=118)
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, None, bed, -16, None, [], sfx)
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    page(hf, {"faces": FACES, "css": CSS}, W, H, total, K.els, K.js)
    json.dump({"total": total, "fps": 30, "cuts": [], "fx": sorted(set(K.marks))}, open(os.path.join(hf, "short.json"), "w"))
    shorts.render(slug); shorts.sheet(slug)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "reel":
        reel(a[1] if len(a) > 1 else "lilac")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
