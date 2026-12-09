# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 13 = GOLD REPORT - the talking-head money / city explainer look (research/clippers/clipper13: BREAKDOWN.md + frames/, a 58 s
real-estate investing reel). Built on studio/clipper1 (Kit, timeline helpers, transitions); our own shapes, never the reference's brands /
logos / faces / copy:
  * the speaker stays on screen ~85 % of the time (full 9:16 frame, warm-dark set); graphics sit ON the face at chest height
    (glass labels, pills, photo cards, avatar rows) and only a few beats go full screen (map orbit, 3D card carousel, document)
  * captions = heavy wide CAPS (Archivo Black) in two lines: a small white lead line + a big GOLD-GRADIENT punch line (1-3 words),
    dark drop shadow, chest height, the whole group pops; a group with a "!word" from emph turns RED (bad news: "that story ends")
  * accents: gold gradient #FFF7CF -> #F7D66A -> #B07A1C, glass plates rgba(18,18,20,.62) with a 1.5 px light rim, orange #FF7A1A
    send button, flag fills (stripes) on place names, colour washes on the background (green = money, red = trouble)
  * transitions: police (red / blue light bars + white bloom), whip (zoom-blur punch), + clipper1's glitch / blur / flash / push

Themes: gold (default) · silver (white-silver punch line, cyan glass) · rose (rose-gold).

Devices: fn(K, t, dur, **params); text markup *word* = accent; times in "items_at" = spoken words or seconds. Visuals: our own drawn
icons (studio/clipper13_icons.py, also through K.emoji for clipper1 devices) and graded stills of the speaker video ("frame": s, "crop").
Fonts: Archivo 900 (captions), Tektur 800 (labels), Inter Tight 600 (UI).
  glass_label   text, icon (drawn icon name from studio/clipper13_icons ICONS, glows), fill ("stripes" | [colours] flag fill), y, x ("left" | "center")      ON THE FACE
  flag_text     top (small white line), text (big caps), fill "stripes" | [colours] | "gold", rain (money rain)       ON THE FACE
  year_pill     label ("Year"), from, to (rolls like a slot machine), y                                               ON THE FACE
  bg_tint       color ("#1FA34A" money green / "#D7263D" red), strength (0-1) - the background around the speaker     ON THE FACE
  police_flash  (white bloom + red / blue light bars at chest)                                                         ON THE FACE
  avatar_row    n (5), label ("Investor"), focus (1-based), icons [icon names] (instead of people), y                    ON THE FACE
  photo_labels  items [{t, img | frame + crop + grade | icon, color}], items_at [..], y  (photo cards with a dark label bar, one per item)  ON THE FACE
  bullet_pills  items [..], items_at [..], y  (dark glass pills, orange dot, stack down one by one)                    ON THE FACE
  send_pill     text, y  (glass pill + orange send button, the plane flies off)                                        ON THE FACE
  icon_pop      icons [icon names] (3 + 2 rows of glass circles at the chest), items_at [..]                           ON THE FACE
  map_orbit     country (countries50m name), colors [..] (stripes fill), icons [icon names] (orbit), label, head        FULL SCREEN
  card_stack    items [{t, tag, img | frame | icon, color}], items_at [..]  (3D vertical carousel on black, one step per item) FULL SCREEN
  doc_face      title, rows (n), head  (white spreadsheet page + the speaker in a glossy circle)                      FULL SCREEN
  + every clipper1 device (glass_counter, money_rain, tint_hit, stack_list ...) restyled by the theme.
Transitions (facecam beat "in"/"out"): police · whip · glitch · blur · flash · push · blob · diag · card · cut.

  python -m studio.clipper13 reel [theme]     every device once -> projects/clipper13_reel/out/short.mp4
  python -m studio.clipper13 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio import clipper1 as _C1
from studio.clipper1 import *                       # noqa: F401,F403  (Kit helpers, ft/to/st, emit, head, devices, transitions)
from studio.clipper1 import _rgba, _fmt_js, _fmt_py, _country_svg
from studio.clipper import esc
from studio.clipper13_icons import icon, glyph, still, ICONS

# ================================================================ themes
FACES = _C1.FACES + [("C13Arch", "Archivo-900.ttf", "900"), ("C13Tek", "Tektur-800.ttf", "800"), ("C13UI", "InterTight-600.ttf", "600")]
_B = dict(_C1.THEMES["neon"], dark=True, tx="#FFFFFF", mu="#A8A29A", lf="C1Inter", lw=600, af="C13Arch", aw=400, nf="C13Arch",
          bg0="#2A2118", bg1="#050505", pill="#141416", on="#1B1204", red=("#FFD0C8", "#FF6B5E", "#E0242E", "#9E1218"), orange="#FF7A1A")
THEMES = {
    "gold": dict(_B, name="Gold report (gold gradient caps, dark glass)", ac="#F2C94C", ac2="#FFF1B8", g=("#FFF7CF", "#F7D66A", "#D9A531", "#B07A1C")),
    "silver": dict(_B, name="Silver report (white-silver caps, cyan glass)", ac="#7FD8FF", ac2="#E6F7FF", g=("#FFFFFF", "#E4E9EE", "#AEB8C2", "#6E7A86"),
                   bg0="#16202A"),
    "rose": dict(_B, name="Rose report (rose-gold caps)", ac="#F4A38C", ac2="#FFE1D6", g=("#FFF1EA", "#F9C2AE", "#E08A72", "#A8533F"), bg0="#2A1816"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "gold"
    return dict(THEMES[k], id=k)


class Kit(_C1.Kit):
    def __init__(self, hf, th="gold", *a, **kw):
        super().__init__(hf, theme(th), *a, **kw)

    def emoji(self, char, size, style=""):
        """drawn line icons (studio.clipper13_icons) for icon names - clipper1 devices pass their icons through here"""
        if isinstance(char, str) and char.startswith("i:"):      # "i:flask" = force the icon (word-like names count as text in icon_orbit)
            char = char[2:]
        s = icon(char, size, "currentColor", 1.9) if isinstance(char, str) else None
        if s:
            return f'<span style="display:inline-flex;{style}">{s}</span>'
        return super().emoji(char, size, style)


def gold(th, red=False):
    g = th["red"] if red else th["g"]
    return f"linear-gradient(180deg,{g[0]} 0%,{g[1]} 42%,{g[2]} 72%,{g[3]} 100%)"


CSS = _C1.CSS + """
.c13cap{position:absolute;left:24px;right:24px;height:0}
.c13g{position:absolute;left:0;right:0;top:0;transform:translateY(-50%);text-align:center;opacity:0}
.c13l{display:block;font-family:'C13Arch';font-size:46px;line-height:1.02;color:#fff;text-transform:uppercase;letter-spacing:-.005em;
  text-shadow:0 3px 0 rgba(0,0,0,.45),0 4px 18px rgba(0,0,0,.75)}
.c13b{display:block;font-family:'C13Arch';line-height:.98;text-transform:uppercase;letter-spacing:-.01em;
  filter:drop-shadow(0 4px 0 rgba(0,0,0,.5)) drop-shadow(0 8px 18px rgba(0,0,0,.6))}
.c13b .c1w{-webkit-background-clip:text;background-clip:text;color:transparent;padding:0 .02em}
.c13glass{position:absolute;border-radius:26px;background:linear-gradient(180deg,rgba(40,40,44,.72),rgba(10,10,12,.78));border:1.5px solid rgba(255,255,255,.2);
  box-shadow:0 18px 50px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.18);backdrop-filter:blur(14px)}
.c13wide{font-family:'C13Tek';letter-spacing:.06em;text-transform:uppercase;color:#fff}
.c13black{position:absolute;inset:0;background:radial-gradient(90% 60% at 50% 48%,#17161A 0%,#050506 70%,#000 100%)}
"""


def _fill(K, fill):
    """CSS background for a text fill: stripes (flag-like) / list of colours (hard bands) / gold gradient"""
    if fill == "stripes":
        return "linear-gradient(90deg,#1E3FA8 0 36%,transparent 36%),repeating-linear-gradient(180deg,#E3263A 0 14%,#FFFFFF 14% 28%)"
    if isinstance(fill, (list, tuple)) and fill:
        n = len(fill); stops = ",".join(f"{c} {100 * k / n:.0f}% {100 * (k + 1) / n:.0f}%" for k, c in enumerate(fill))
        return f"linear-gradient(90deg,{stops})"
    return gold(K.th)


# ================================================================ captions: two lines, heavy caps, gold gradient punch line
def _split(toks):
    """-> index where the big line starts: the last 1-3 words, ~<= 14 letters"""
    if len(toks) <= 1:
        return 0
    k = len(toks) - 1; chars = len(toks[k])
    while k - 1 >= 1 and len(toks) - k < 3 and chars + len(toks[k - 1]) + 1 <= 14:
        k -= 1; chars += len(toks[k]) + 1
    return k


def _bigfs(txt):
    return int(max(64, min(96, 980 / max(1, .74 * len(txt)))))


def caption_box(words, g, emph=None):
    toks = [clean(words[i]["w"]).upper() for i in g]; k = _split(toks)
    l1 = " ".join(toks[:k]); l2 = " ".join(toks[k:]); fs = _bigfs(l2)
    w = max(len(l1) * 46 * .78, len(l2) * fs * .74) + 30
    hh = (50 if l1 else 0) + fs
    return min(1030, w), hh / 2, hh / 2


def captions_html(K, words, emph=None, y=1000, breaks=(), total=None, n=6, cls="", place=None):
    neg = {tok(e) for e in (emph or []) if str(e).startswith("!")}
    gs = caption_groups(words, emph, breaks, max(n, 5))
    els = []; lay = {}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]).upper() for i in g]
        k0 = _split(toks); red = any(tok(t) in neg for t in toks)
        a = max(0.0, words[g[0]]["s"] - 0.04)
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg"); fs = _bigfs(" ".join(toks[k0:]))
        l1 = "".join(f'<span class="c1w" style="margin:0 .14em" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks[:k0]))
        l2 = "".join(f'<span class="c1w" style="margin:0 .1em;background-image:{gold(K.th, red)}" id="{gid}w{k0 + k}">{esc(x)}</span>'
                     for k, x in enumerate(toks[k0:]))
        inner = (f'<span class="c13l">{l1}</span>' if l1 else "") + f'<span class="c13b" id="{gid}B" style="font-size:{fs}px">{l2}</span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c13g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c13g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g[:k0]):
            ft(K, f"#{gid}w{k}", max(a, words[i]["s"] - .05), {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0, "duration": .1, "ease": "power2.out"})
        tb = max(a, words[g[k0]]["s"] - .04)
        ft(K, f"#{gid}B", tb, {"opacity": 0, "scale": 1.28, "filter": "blur(6px)"},
           {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .16, "ease": "power3.out"})
    if place:
        return {k: f'<div class="c13cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c13cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ devices on the face
def _over(K, i, t, dur, inner, z=30):
    emit(K, i, t, dur, inner, z=z, stage=False)
    K.hide_caps(t, t + dur)


def glass_label(K, t, dur, text="City", icon=None, fill=None, y=1180, x="left", **_):
    i = K.uid("gl"); txt = text.upper(); fs = int(max(46, min(78, 560 / max(1, .78 * len(txt)))))
    wpx = int(len(txt) * fs * .86 + (190 if icon else 90))
    left = 60 if x == "left" else (1080 - wpx) // 2
    tstyle = (f"background-image:{_fill(K, fill)};-webkit-background-clip:text;background-clip:text;color:transparent;"
              f"filter:drop-shadow(0 0 10px rgba(255,255,255,.35))" if fill else "text-shadow:0 0 18px rgba(255,255,255,.55)")
    letters = "".join(f'<span id="{i}_k{k}" style="display:inline-block">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(txt))
    ic = (f'<div id="{i}_ic" style="margin-left:28px;filter:drop-shadow(0 0 14px {K.th["ac2"]}) drop-shadow(0 0 4px {K.th["ac"]})">{glyph(K, icon, 92, "#FFF6D8", 2.1)}</div>'
          if icon else "")
    inner = (f'<div class="c13glass" id="{i}_g" style="left:{left}px;top:{y - 80}px;width:{wpx}px;height:160px;display:flex;align-items:center;padding:0 46px">'
             f'<div class="c13wide" style="font-size:{fs}px;white-space:nowrap;{tstyle}">{letters}</div>{ic}</div>')
    _over(K, i, t, dur, inner)
    ft(K, f"#{i}_g", t, {"opacity": 0, "scale": .7, "y": 40, "filter": "blur(12px)"},
       {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .28, "ease": "back.out(1.6)"})
    for k in range(len(txt)):
        ft(K, f"#{i}_k{k}", t + .08 + k * .025, {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0, "duration": .18, "ease": "power2.out"})
    if icon:
        ft(K, f"#{i}_ic", t + .2, {"opacity": 0, "scale": .3, "rotation": -30}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .3, "ease": "back.out(2.2)"})
        ft(K, f"#{i}_ic", t + .5, {"filter": f"drop-shadow(0 0 6px {K.th['ac2']})"}, {"filter": f"drop-shadow(0 0 22px {K.th['ac2']})",
                                                                                     "duration": .4, "yoyo": True, "repeat": max(1, int(dur / .4) - 1)})
    to(K, f"#{i}_g", t + dur - .16, {"opacity": 0, "y": 20, "filter": "blur(8px)", "duration": .16})
    K.sfx(t, "whoosh", .16); K.sfx(t + .15, "pop", .14)
    return i


def flag_text(K, t, dur, top="", text="America", fill="stripes", rain=False, y=1000, **_):
    i = K.uid("ft"); big = text.upper(); fs = int(max(80, min(150, 1000 / max(1, .78 * len(big)))))
    inner = (bills(K, i, t + .05, dur, 12, z=1) if rain else "")
    inner += (f'<div class="c1a" style="left:20px;right:20px;top:{y}px;transform:translateY(-50%);text-align:center">'
              + (f'<div id="{i}_t" class="c13l" style="font-size:54px">{esc(top.upper())}</div>' if top else "")
              + f'<div id="{i}_b" style="font-family:C13Arch;font-size:{fs}px;line-height:.98;background-image:{_fill(K, fill)};background-size:100% 100%;'
              f'-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 5px 0 rgba(0,0,0,.55)) drop-shadow(0 10px 22px rgba(0,0,0,.6))">'
              f'{esc(big)}</div></div>')
    _over(K, i, t, dur, inner, z=31)
    if top:
        ft(K, f"#{i}_t", t, {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0, "duration": .14})
    ft(K, f"#{i}_b", t + .1, {"opacity": 0, "scale": 1.5, "filter": "blur(10px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .2, "ease": "power4.out"})
    for j, (dx, dy) in enumerate([(10, -6), (-8, 6), (5, -3), (0, 0)]):
        to(K, f"#{i}_b", t + .3 + .04 * j, {"x": dx, "y": dy, "duration": .04, "ease": "none"})
    K.sfx(t + .1, "impact", .2)
    if rain:
        K.sfx(t, "money", .25)
    return i


def year_pill(K, t, dur, label="Year", y=1150, **p):
    i = K.uid("yp"); a = int(p.get("from", 1940)); b = int(p.get("to", 1950))
    vals = list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
    lh = 96
    strip = "".join(f'<div style="height:{lh}px;line-height:{lh}px">{v}</div>' for v in vals)
    inner = (f'<div class="c13glass" id="{i}_g" style="left:270px;top:{y - 70}px;width:540px;height:140px;border-radius:40px;display:flex;align-items:center;'
             f'padding:0 26px 0 50px;gap:30px">'
             f'<div style="font-family:C13UI;font-weight:500;font-size:60px;color:#fff">{esc(label)}</div>'
             f'<div style="flex:1;height:{lh}px;border-radius:24px;background:rgba(255,255,255,.07);border:1.5px solid rgba(255,255,255,.12);overflow:hidden;position:relative">'
             f'<div id="{i}_s" style="position:absolute;left:0;right:0;top:0;text-align:center;font-family:C13UI;font-weight:500;font-size:68px;color:{K.th["ac"]};'
             f'text-shadow:0 0 18px {_rgba(K.th["ac"], .6)};font-variant-numeric:tabular-nums">{strip}</div></div></div>')
    _over(K, i, t, dur, inner)
    ft(K, f"#{i}_g", t, {"opacity": 0, "y": 60, "scale": .85, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    run_ = max(.5, min(1.2, dur - .5))
    ft(K, f"#{i}_s", t + .2, {"y": 0}, {"y": -(len(vals) - 1) * lh, "duration": run_, "ease": "power3.inOut"})
    ft(K, f"#{i}_s", t + .2, {"filter": "blur(0px)"}, {"filter": "blur(4px)", "duration": run_ / 2, "yoyo": True, "repeat": 1})
    to(K, f"#{i}_g", t + dur - .15, {"opacity": 0, "filter": "blur(8px)", "duration": .15})
    K.sfx(t, "whoosh", .14); K.sfx(t + .2 + run_, "pop", .18)
    return i


def bg_tint(K, t, dur, color="#1FA34A", strength=.8, **_):
    """colour wash on the BACKGROUND (the centre / speaker stays natural)"""
    i = K.uid("bt")
    mask = "radial-gradient(ellipse 36% 44% at 50% 52%,transparent 55%,#000 92%)"
    inner = f'<div class="c1a" id="{i}_w" style="inset:0;background:{color};opacity:0;-webkit-mask-image:{mask};mask-image:{mask}"></div>'
    emit(K, i, t, dur, inner, z=4, stage=False, style="mix-blend-mode:color")      # blend the whole layer with the face video under it
    j = K.uid("bt")
    emit(K, j, t, dur, inner.replace(f"{i}_w", f"{j}_w"), z=4, stage=False, style="mix-blend-mode:soft-light")
    ft(K, f"#{i}_w", t, {"opacity": 0}, {"opacity": strength, "duration": .12})
    ft(K, f"#{j}_w", t, {"opacity": 0}, {"opacity": .8, "duration": .12})
    to(K, f"#{i}_w,#{j}_w", t + dur - .12, {"opacity": 0, "duration": .12})
    K.sfx(t, "whoosh", .12)
    return i


def _police_html(i, y=1080):
    return (f'<div class="c1a" id="{i}_bl" style="left:-200px;right:-200px;top:{y - 380}px;height:760px;border-radius:50%;'
            f'background:radial-gradient(closest-side,rgba(255,255,255,1),rgba(255,255,255,.6) 45%,transparent);opacity:0"></div>'
            f'<div class="c1a" id="{i}_r" style="left:-100px;width:620px;top:{y - 30}px;height:60px;border-radius:30px;background:#FF1F3D;filter:blur(14px);'
            f'box-shadow:0 0 60px #FF1F3D;opacity:0"></div>'
            f'<div class="c1a" id="{i}_bb" style="right:-100px;width:620px;top:{y - 30}px;height:60px;border-radius:30px;background:#1F5BFF;filter:blur(14px);'
            f'box-shadow:0 0 60px #1F5BFF;opacity:0"></div>'
            f'<div class="c1a" id="{i}_core" style="left:0;right:0;top:{y - 12}px;height:24px;background:#fff;filter:blur(4px);opacity:0"></div>')


def _police_js(K, i, t):
    ft(K, f"#{i}_bl", t, {"opacity": 0, "scaleX": .4}, {"opacity": .95, "scaleX": 1.1, "duration": .12})
    to(K, f"#{i}_bl", t + .2, {"opacity": 0, "duration": .3})
    ft(K, f"#{i}_core", t, {"opacity": 0, "scaleX": .2}, {"opacity": 1, "scaleX": 1, "duration": .1})
    to(K, f"#{i}_core", t + .25, {"opacity": 0, "duration": .2})
    for k, sel in enumerate((f"#{i}_r", f"#{i}_bb")):
        ft(K, sel, t + .02, {"opacity": 0, "x": -300 if k == 0 else 300}, {"opacity": 1, "x": 0, "duration": .12})
        for j in range(3):
            to(K, sel, t + .14 + j * .1, {"opacity": .3 if j % 2 == 0 else 1, "duration": .05})
        to(K, sel, t + .45, {"opacity": 0, "duration": .15})


def police_flash(K, t, dur=.6, y=1080, **_):
    i = K.uid("pf")
    emit(K, i, t, max(dur, .62), _police_html(i, y), z=32, stage=False)
    _police_js(K, i, t)
    K.sfx(t, "impact", .2); K.sfx(t, "whoosh", .14)
    return i


def _person_svg(fill, sz):
    return (f'<svg width="{sz}" height="{sz}" viewBox="0 0 24 24"><circle cx="12" cy="8.2" r="4.2" fill="{fill}"/>'
            f'<path d="M3.8 21c.8-4.6 4.2-7 8.2-7s7.4 2.4 8.2 7z" fill="{fill}"/></svg>')


def avatar_row(K, t, dur, n=5, label="Investor", focus=None, icons=None, y=1180, **_):
    i = K.uid("ar"); n = len(icons) if icons else n; f = (int(focus) - 1) if focus else n // 2
    gap = 170; x0 = 540 - (n - 1) * gap / 2; out = ""
    for k in range(n):
        x = x0 + k * gap; hi = k == f
        vis = glyph(K, icons[k], 70) if icons else _person_svg("#FFFFFF" if hi else "rgba(255,255,255,.55)", 84)
        out += (f'<div class="c1a" id="{i}_a{k}" style="left:{x - 70:.0f}px;top:{y - 70}px;width:140px;height:140px;border-radius:50%;display:flex;'
                f'align-items:center;justify-content:center;background:{"rgba(255,255,255,.12)" if hi else "rgba(255,255,255,.06)"};'
                f'border:{"4px solid #fff" if hi else "1.5px solid rgba(255,255,255,.18)"};backdrop-filter:blur(6px);'
                f'{"box-shadow:0 0 30px rgba(255,255,255,.35)" if hi else "filter:blur(5px)"}">{vis}</div>')
    xf = x0 + f * gap
    if label:
        out += (f'<div class="c1a" id="{i}_tag" style="left:{xf - 150:.0f}px;width:300px;top:{y - 190}px;text-align:center"><span style="display:inline-block;'
                f'padding:12px 26px;border-radius:14px;background:#fff;color:#111;font-family:C13UI;font-weight:600;font-size:34px;transform:rotate(-6deg);'
                f'box-shadow:0 10px 24px rgba(0,0,0,.4)">{esc(label)}</span></div>')
    out = f'<div class="c1a" style="left:0;right:0;top:{y - 110}px;height:220px;background:linear-gradient(90deg,transparent,rgba(0,0,0,.35),transparent)"></div>' + out
    _over(K, i, t, dur, out)
    for k in range(n):
        ft(K, f"#{i}_a{k}", t + abs(k - f) * .06, {"opacity": 0, "scale": .4}, {"opacity": 1, "scale": 1, "duration": .25, "ease": "back.out(2)"})
    if label:
        ft(K, f"#{i}_tag", t + .3, {"opacity": 0, "y": 30, "scale": .5}, {"opacity": 1, "y": 0, "scale": 1, "duration": .25, "ease": "back.out(2.4)"})
    K.sfx(t, "pop", .16); K.sfx(t + .3, "pop", .14)
    return i


def _photo(K, it, w, h):
    """a photo for a card: img (path) | frame (output second of the speaker video, + crop [x, y, w, h], grade) | a drawn icon on a gradient"""
    src = None
    if it.get("img"):
        src = K.media(it["img"])
    elif it.get("frame") is not None:
        src = still(K, float(it["frame"]), it.get("crop"), it.get("grade", "warm"))
    if src:
        return (f'<div style="position:relative;width:{w}px;height:{h}px;overflow:hidden"><img src="{src}" style="width:100%;height:100%;object-fit:cover;display:block">'
                f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,255,255,.08),transparent 40%,rgba(0,0,0,.35))"></div></div>')
    col = it.get("color", K.th["ac"])
    return (f'<div style="width:{w}px;height:{h}px;display:flex;align-items:center;justify-content:center;'
            f'background:radial-gradient(circle at 40% 35%,{_rgba(col, .85)},{_rgba(col, .3)} 55%,#121214)">'
            f'<div style="filter:drop-shadow(0 0 16px rgba(255,255,255,.5))">{glyph(K, it.get("icon") or it.get("emoji") or "city", int(h * .5), "#fff", 1.6)}</div></div>')


def photo_labels(K, t, dur, items=(), at=None, y=1160, **_):
    i = K.uid("pl"); items = [x if isinstance(x, dict) else {"t": x} for x in (items or ["Military", "Tourism"])]
    n = len(items); ts = items_times(K, t, dur, n, at)
    cw, chh = 300, 210; gap = 24; x0 = 540 - (n * cw + (n - 1) * gap) / 2; out = ""
    for k, it in enumerate(items):
        out += (f'<div class="c1a" id="{i}_c{k}" style="left:{x0 + k * (cw + gap):.0f}px;top:{y - 150}px;width:{cw}px;opacity:0">'
                f'<div style="border-radius:10px;overflow:hidden;border:2px solid rgba(255,255,255,.55);box-shadow:0 14px 34px rgba(0,0,0,.5)">{_photo(K, it, cw, chh)}</div>'
                f'<div style="margin-top:8px;height:74px;border-radius:8px;background:rgba(14,14,16,.88);border:1.5px solid rgba(255,255,255,.28);display:flex;'
                f'align-items:center;justify-content:center;font-family:C13UI;font-weight:500;font-size:38px;color:#fff">{esc(it.get("t", ""))}</div></div>')
    _over(K, i, t, dur, out)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_c{k}", tk, {"opacity": 0, "y": 80, "scale": .7, "filter": "blur(10px)"},
           {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .28, "ease": "back.out(1.5)"})
        K.sfx(tk, "pop", .16)
    return i


def bullet_pills(K, t, dur, items=(), at=None, y=1080, **_):
    i = K.uid("bp"); items = list(items) or ["Industries", "Job types", "Recession resistant"]
    ts = items_times(K, t, dur, len(items), at); out = ""
    for k, txt in enumerate(items):
        out += (f'<div class="c13glass" id="{i}_p{k}" style="left:90px;top:{y + k * 92}px;width:{max(420, int(len(txt) * 24 + 180))}px;height:78px;border-radius:16px;'
                f'display:flex;align-items:center;padding:0 30px;gap:22px;font-family:C13UI;font-weight:500;font-size:38px;color:#fff;opacity:0">'
                f'<i style="width:14px;height:14px;border-radius:50%;background:{K.th["orange"]};box-shadow:0 0 12px {K.th["orange"]}"></i>{esc(txt)}</div>')
    _over(K, i, t, dur, out)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "x": -60, "filter": "blur(10px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .25, "ease": "power3.out"})
        K.sfx(tk, "pop", .13)
    return i


PLANE = ('<svg width="44" height="44" viewBox="0 0 24 24"><path d="M3 11.5 21 3l-7.5 18-2.6-7.3z" fill="#fff"/></svg>')


def send_pill(K, t, dur, text="Numbers", y=1160, **_):
    i = K.uid("sp")
    inner = (f'<div class="c13glass" id="{i}_g" style="left:170px;top:{y - 56}px;width:740px;height:112px;border-radius:30px;display:flex;align-items:center;'
             f'padding:0 18px 0 44px;justify-content:space-between;font-family:C13UI;font-weight:500;font-size:44px;color:#fff">'
             f'<span id="{i}_t">{esc(text)}</span><div id="{i}_b" style="width:120px;height:78px;border-radius:22px;background:{K.th["orange"]};display:flex;'
             f'align-items:center;justify-content:center;box-shadow:0 0 26px {_rgba(K.th["orange"], .6)}"><div id="{i}_pl">{PLANE}</div></div></div>')
    _over(K, i, t, dur, inner)
    ft(K, f"#{i}_g", t, {"opacity": 0, "width": 200, "filter": "blur(10px)"}, {"opacity": 1, "width": 740, "filter": "blur(0px)", "duration": .32, "ease": "power3.out"})
    ft(K, f"#{i}_t", t + .2, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .2})
    tc = t + max(.6, dur * .6)
    ft(K, f"#{i}_b", tc, {"scale": .85}, {"scale": 1, "duration": .25, "ease": "back.out(3)"})
    to(K, f"#{i}_pl", tc + .05, {"x": 120, "y": -120, "opacity": 0, "rotation": -20, "duration": .35, "ease": "power2.in"})
    K.sfx(t, "pop", .16); K.sfx(tc, "whoosh", .16)
    return i


COLUMN = ('<svg width="70" height="70" viewBox="0 0 24 24" fill="#E8E8EA"><path d="M3 5h18v2H3zM4.5 19h15v2h-15zM5.5 8h2v10h-2zM9.25 8h2v10h-2zM12.75 8h2v10h-2z'
          'M16.5 8h2v10h-2z"/></svg>')


def icon_pop(K, t, dur, icons=None, at=None, y=1200, **_):
    i = K.uid("ip"); icons = list(icons or [None] * 5); n = len(icons)
    ts = items_times(K, t, dur, n, at, span=.5)
    row1 = min(3, n); pos = [(540 + (k - (row1 - 1) / 2) * 190, y) for k in range(row1)]
    pos += [(540 + (k - (n - row1 - 1) / 2) * 190, y + 170) for k in range(n - row1)]
    if n > row1:
        pos = [(x, yy - 170) for x, yy in pos]
    out = ""
    for k, (x, yy) in enumerate(pos):
        vis = glyph(K, icons[k], 76) if icons[k] else COLUMN
        out += (f'<div class="c1a" id="{i}_i{k}" style="left:{x - 75:.0f}px;top:{yy - 75:.0f}px;width:150px;height:150px;border-radius:50%;display:flex;'
                f'align-items:center;justify-content:center;background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.28),rgba(30,30,34,.85));'
                f'border:1.5px solid rgba(255,255,255,.35);box-shadow:0 14px 30px rgba(0,0,0,.5),0 0 24px rgba(255,255,255,.15);opacity:0">{vis}</div>')
    _over(K, i, t, dur, out)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_i{k}", tk, {"opacity": 0, "scale": .2, "y": 50}, {"opacity": 1, "scale": 1, "y": 0, "duration": .28, "ease": "back.out(2.2)"})
        K.sfx(tk, "pop", .12)
    return i


# ================================================================ full-screen devices (black stage)
def map_orbit(K, t, dur, country="United States", colors=None, icons=None, label=None, **p):
    i = K.uid("mo"); colors = list(colors or ["#1E3FA8", "#FFFFFF", "#E3263A"]); icons = list(icons or [None] * 6)
    cx, cy, R = 540, 980, 330; bw = 420
    try:
        d, _ = _country_svg(country, bw, bw, 0)
    except Exception:
        d = f"M40,40 L{bw - 40},40 L{bw - 40},{bw - 40} L40,{bw - 40} Z"
    n = len(colors); stops = "".join(f'<stop offset="{k / n:.3f}" stop-color="{c}"/><stop offset="{(k + 1) / n:.3f}" stop-color="{c}"/>' for k, c in enumerate(colors))
    emb = (f'<svg width="{bw}" height="{bw}" style="overflow:visible"><defs><linearGradient id="{i}_lg" x1="0" x2="1">{stops}</linearGradient></defs>'
           f'<path d="{d}" fill="url(#{i}_lg)" stroke="#fff" stroke-width="5" stroke-linejoin="round" style="filter:drop-shadow(0 0 22px rgba(255,255,255,.55))"/></svg>')
    inner = '<div class="c13black"></div>' + head(K, i, t, dur, p.get("head", False), y=230)
    inner += (f'<svg class="c1a" style="left:{cx - R - 6}px;top:{cy - R - 6}px" width="{2 * R + 12}" height="{2 * R + 12}"><circle id="{i}_ring" cx="{R + 6}" cy="{R + 6}" '
              f'r="{R}" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="3" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg>'
              f'<div class="c1a" id="{i}_e" style="left:{cx - bw / 2:.0f}px;top:{cy - bw / 2:.0f}px">{emb}</div>')
    orb = ""
    for k, e in enumerate(icons):
        ang = -90 + 360 * k / len(icons); x = cx + R * math.cos(math.radians(ang)); y = cy + R * math.sin(math.radians(ang))
        vis = glyph(K, e, 66) if e else COLUMN
        orb += (f'<div class="c1a" id="{i}_i{k}" style="left:{x - 66:.0f}px;top:{y - 66:.0f}px;width:132px;height:132px;border-radius:50%;display:flex;'
                f'align-items:center;justify-content:center;background:radial-gradient(circle at 35% 30%,#4A4A50,#141416);border:2px solid rgba(255,255,255,.45);'
                f'box-shadow:0 0 30px rgba(255,255,255,.3)"><div class="cr">{vis}</div></div>')
    inner += f'<div class="c1a" id="{i}_o" style="left:0;top:0;width:1080px;height:1920px;transform-origin:{cx}px {cy}px">{orb}</div>'
    if label:
        inner += f'<div class="c1a" id="{i}_lb" style="left:40px;right:40px;top:{cy + R + 130}px;text-align:center"><span class="c13l" style="font-size:64px">{esc(label.upper())}</span></div>'
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_e", t, {"scale": 0, "opacity": 0, "rotation": -20}, {"scale": 1, "opacity": 1, "rotation": 0, "duration": .4, "ease": "back.out(1.6)"})
    ft(K, f"#{i}_ring", t + .2, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .6, "ease": "power2.out"})
    ft(K, f"#{i}_o", t, {"rotation": -60}, {"rotation": 30, "duration": dur, "ease": "power2.out"})
    ft(K, f"#{i}_o .cr", t, {"rotation": 60}, {"rotation": -30, "duration": dur, "ease": "power2.out"})
    for k in range(len(icons)):
        ft(K, f"#{i}_i{k}", t + .25 + k * .07, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .3, "ease": "back.out(2)"})
    if label:
        blur_in(K, f"#{i}_lb", t + .5)
    K.sfx(t, "whoosh", .18); K.sfx(t + .25, "pop", .14)
    return i


def card_stack(K, t, dur, items=(), at=None, **p):
    """3D vertical carousel of photo cards on black: the focused card big + sharp in the middle, neighbours small, dim and tilted"""
    i = K.uid("cs"); items = [x if isinstance(x, dict) else {"t": x} for x in (items or ["One", "Two", "Three"])]
    n = len(items); ts = items_times(K, t, dur, n, at, lead=.1, span=.85)
    cw, chh = 600, 420
    inner = '<div class="c13black"></div>' + head(K, i, t, dur, p.get("head", False), y=170)
    for k, it in enumerate(items):
        inner += (f'<div class="c1a" style="left:{540 - cw // 2}px;top:{960 - chh // 2 - 40}px;width:{cw}px;height:{chh + 90}px;perspective:1400px">'
                  f'<div id="{i}_k{k}" style="position:absolute;inset:0;border-radius:22px;background:#0D0D0F;border:2px solid rgba(255,255,255,.22);'
                  f'box-shadow:0 30px 70px rgba(0,0,0,.7),0 0 40px rgba(255,255,255,.06);padding:16px;opacity:0">'
                  f'<div style="position:relative;border-radius:12px;overflow:hidden">{_photo(K, it, cw - 36, chh - 50)}'
                  f'<div style="position:absolute;left:12px;top:12px;padding:6px 14px;border-radius:8px;background:#fff;color:#111;font-family:C13UI;font-weight:700;'
                  f'font-size:22px">{esc(it.get("tag", f"#{k + 1}"))}</div></div>'
                  f'<div style="margin-top:16px;text-align:center;font-family:C13UI;font-weight:600;font-size:34px;color:#fff">{esc(it.get("t", ""))}</div></div></div>')
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_c", t, {"scale": 1.0, "y": 0}, {"scale": 1.1, "y": -30, "duration": dur, "ease": "none"})     # slow push: never a frozen frame
    for c, tk in enumerate(ts):
        for k in range(n):
            d = k - c
            props = {"y": d * 470 if abs(d) <= 1 else d * 360, "z": -abs(d) * 420, "rotationX": -22 * max(-1, min(1, d)),
                     "opacity": 0 if abs(d) > 2 else (1 if d == 0 else .4), "filter": f"blur({0 if d == 0 else 4}px) brightness({1 if d == 0 else .55})",
                     "duration": .4, "ease": "power3.inOut"}
            if c == 0:
                ft(K, f"#{i}_k{k}", t, {"y": d * 470 + 900, "z": -600, "opacity": 0}, dict(props, duration=.45, ease="power3.out"))
            else:
                ft(K, f"#{i}_k{k}", tk, {"filter": f"blur(10px) brightness({1 if d == 0 else .55})"}, props)
        K.sfx(tk, "whoosh", .14)
    return i


def doc_face(K, t, dur, title="Sample proforma", rows=18, **p):
    i = K.uid("df")
    if not K.face:
        print("[clipper13] doc_face needs the face video"); return None
    rnd = random.Random(13); rw = ""
    for k in range(int(rows)):
        sec = k % 6 == 0
        rw += (f'<div style="display:flex;height:44px;align-items:center;border-bottom:1px solid #D7DCE3;{"background:#19B6E0;color:#fff;font-weight:700" if sec else ""}">'
               f'<div style="flex:1.4;padding-left:14px">{"Section " + str(k // 6 + 1) if sec else "Line item " + str(k)}</div>'
               f'<div style="flex:1;text-align:right;padding-right:14px">{"" if sec else "$" + format(rnd.randint(120, 9900), ",")}</div>'
               f'<div style="flex:1;text-align:right;padding-right:14px">{"" if sec else str(rnd.randint(1, 99)) + "%"}</div></div>')
    page_ = (f'<div class="c1a" id="{i}_d" style="left:110px;top:300px;width:860px;height:1300px;background:#fff;box-shadow:0 30px 80px rgba(20,30,60,.25);'
             f'font-family:C13UI;font-size:24px;color:#1B2A3A;overflow:hidden">'
             f'<div style="height:90px;background:#1B2E5A;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:34px;'
             f'letter-spacing:.08em;text-transform:uppercase">{esc(title)}</div>{rw}</div>')
    R = 250
    circ = (f'<div class="c1a" id="{i}_c" style="left:{540 - R}px;top:{960 - R}px;width:{2 * R}px;height:{2 * R}px;border-radius:50%;overflow:hidden;'
            f'border:10px solid #EDEFF3;box-shadow:0 0 0 3px #9AA3AE,0 30px 70px rgba(0,0,0,.45)">'
            f'<video id="{i}_v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
            f'src="{K.face}" data-volume="0" style="position:absolute;left:-{1080 * .52 / 2 - R:.0f}px;top:-{1920 * .52 * .34 - R:.0f}px;width:{1080 * .52:.0f}px;'
            f'height:{1920 * .52:.0f}px;object-fit:cover"></video>'
            f'<div style="position:absolute;inset:0;border-radius:50%;background:linear-gradient(160deg,rgba(255,255,255,.35),transparent 40%)"></div></div>')
    inner = '<div class="c1a" style="inset:0;background:#F7F8FA"></div>' + page_ + circ
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_d", t, {"opacity": 0, "y": 160, "scale": .92}, {"opacity": 1, "y": 0, "scale": 1, "duration": .4, "ease": "power3.out"})
    ft(K, f"#{i}_d", t + .4, {"y": 0}, {"y": -80, "duration": max(.3, dur - .4), "ease": "none"})
    ft(K, f"#{i}_c", t + .1, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .35, "ease": "back.out(1.6)"})
    K.sfx(t, "whoosh", .18); K.sfx(t + .12, "pop", .16)
    return i


# ================================================================ transitions
def t_police(K, T, **_):
    i = K.uid("tp")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .12:.3f}" data-duration=".62" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;'
                 f'pointer-events:none">{_police_html(i)}</div>')
    _police_js(K, i, T - .12)
    K.sfx(T - .12, "impact", .18); K.mark(T - .12); K.mark(T)


def t_whip(K, T, out_sel=None, in_sel=None, **_):
    """zoom-blur punch: the outgoing layer rushes in, the incoming one settles from a big blurred zoom"""
    if out_sel:
        to(K, out_sel, T - .12, {"scale": 1.35, "filter": "blur(18px) brightness(1.3)", "duration": .12, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"scale": 1, "filter": "blur(0px) brightness(1)"})
    if in_sel:
        ft(K, in_sel, T, {"scale": 1.4, "filter": "blur(22px) brightness(1.3)"},
           {"scale": 1, "filter": "blur(0px) brightness(1)", "duration": .26, "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .1, "whoosh", .22); K.mark(T - .12); K.mark(T)


def _safe(fn):
    """GSAP shifts the WHOLE timeline when a tween sits at a negative time (each one adds up): no transition in the first 0.25 s"""
    def f(K, T, **kw):
        if T < 0.25:
            return None
        return fn(K, T, **kw)
    return f


TRANSITIONS = {k: _safe(v) for k, v in dict(_C1.TRANSITIONS, police=t_police, whip=t_whip).items()}

DEVICES = dict(_C1.DEVICES, glass_label=glass_label, flag_text=flag_text, year_pill=year_pill, bg_tint=bg_tint, police_flash=police_flash,
               avatar_row=avatar_row, photo_labels=photo_labels, bullet_pills=bullet_pills, send_pill=send_pill, icon_pop=icon_pop,
               map_orbit=map_orbit, card_stack=card_stack, doc_face=doc_face)
OVER_ONLY = set(_C1.OVER_ONLY) | {"glass_label", "flag_text", "year_pill", "bg_tint", "police_flash", "avatar_row", "photo_labels", "bullet_pills",
                                  "send_pill", "icon_pop"}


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
    ("glass_label", {"text": "Detroit", "icon": "city"}),
    ("flag_text", {"top": "Wealthiest city in", "text": "America", "rain": True}),
    ("year_pill", {"from": 1940, "to": 1950}),
    ("bg_tint", {"color": "#D7263D"}),
    ("police_flash", {}),
    ("glass_label", {"text": "San Antonio", "fill": ["#1E3FA8", "#FFFFFF", "#E3263A"]}),
    ("avatar_row", {"label": "Investor"}),
    ("photo_labels", {"items": [{"t": "Military", "icon": "trophy"}, {"t": "Tourism", "icon": "camera"}]}),
    ("map_orbit", {"country": "Italy", "colors": ["#1F9D55", "#FFFFFF", "#D7263D"]}),
    ("card_stack", {"items": [{"t": "Military and government", "tag": "Pillar 1", "icon": "bank"}, {"t": "Health care", "tag": "Pillar 2", "icon": "hospital"},
                              {"t": "Financial services", "tag": "Pillar 3", "icon": "money"}]}),
    ("icon_pop", {}),
    ("bullet_pills", {"items": ["Industries", "Job types", "Recession resistant"]}),
    ("send_pill", {"text": "Numbers"}),
    ("glass_counter", {"from": 0, "to": 4200, "prefix": "$", "label": "Monthly rent", "head": False}),
]


def reel(th="gold", seg=1.9):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper13_reel"
    hf = os.path.join(_C1.ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(_C1.ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)
    K.els.append(f'<div class="clip c1" data-start="0" data-duration="{len(REEL) * seg:.3f}" data-track-index="1" style="z-index:1;{tvars(K.th)}">'
                 f'<div class="c1bg"></div></div>')
    t = 0.0
    for kind, prm in REEL:
        call(K, kind, t, seg, prm); t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=100)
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
        reel(a[1] if len(a) > 1 else "gold")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
