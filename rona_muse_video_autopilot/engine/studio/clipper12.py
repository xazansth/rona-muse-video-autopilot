# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 12 = AMBER STUDIO - the warm creator-agency talking head (research/clippers/clipper12: BREAKDOWN.md + frames/, a 23 s reel of
a video-editor / motion-designer pitching his services). Built on studio/clipper1; our own shapes, never the reference's brands / logos /
faces / copy:
  * let it breathe: the speaker on screen most of the time (55-75 % face), graphics = short accents / brief cut-aways
  * the speaker fills the 9:16 frame (warm grade: lifted contrast, +saturation, slight sepia); graphics sit ON him at chest height
    and two short beats go full screen on a black stage with thin layout-grid guides (brand card, service cards)
  * captions = ONE big word (Montserrat ExtraBold ~150 px) + one small companion word (Montserrat SemiBold 58 px) tucked above-right
    or below-left; the big word lands AMBER and turns white when its companion is spoken; every 3rd group gets "•word•" dots
  * a white 4-point sparkle sits top-left over the scene (spins in big + blurred, twinkles); gold star trails under typed words
  * transitions: iris (a dark disc swallows the frame from a corner), band (a blurred amber bar sweeps up and reveals the face),
    swoosh (a giant amber arrow-blob sweeps across), + clipper1 glitch (RGB split) / blur / push
  * one amber accent #F5B70F on black / white, Unbounded 900 for the brand word

Themes: amber (default) · sun (bright yellow #FFC814) · copper (#E07B39).

Devices: fn(K, t, dur, **params); "items_at": spoken words or output seconds.
  type_word     word, trail (gold star trail), blur (blur the scene behind while typing)                    ON THE FACE
  sparkle       x, y, size, n (1-3 stars)                                                                  ON THE FACE
  profile_card  name, bio [lines], highlights [{t, icon, color}], zoom (push into the highlight row)        ON THE FACE
                (only as the member's own follow / CTA moment at the very end - never as a portfolio frame around the edit)
  sticker_card  icon (drawn icon name), sign (text on the hanging wood sign), cut (cut-out PNG; default = a cut-out of the speaker
                made with studio.cutout from the face video at "cut_at" s), y                              ON THE FACE
  brand_reveal  name (the member's brand / channel), sub, flip (white card second half)                    FULL SCREEN
  service_cards items [..] (cycle one per spoken item), items_at [..], icons [..]                          FULL SCREEN
  + every clipper1 device restyled by the theme (glass_counter, ui_pop, stack_list ...).
Transitions (facecam beat "in"/"out"): iris · band · swoosh · glitch · blur · push · flash · card · cut.

  python -m studio.clipper12 reel [theme]
  python -m studio.clipper12 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio import clipper1 as _C1
from studio.clipper1 import *                       # noqa: F401,F403
from studio.clipper1 import _rgba
from studio.clipper import esc
from studio.clipper13_icons import icon, glyph, still

FACES = _C1.FACES + [("C12MX", "Montserrat-ExtraBold.ttf", "800"), ("C12MS", "Montserrat-SemiBold.ttf", "600"), ("C12MM", "Montserrat-Medium.ttf", "500"),
                     ("C12Brand", "Unbounded-900.ttf", "900")]
_B = dict(_C1.THEMES["neon"], dark=True, tx="#FFFFFF", mu="#B9AE9C", lf="C12MS", lw=600, af="C12MX", aw=800, nf="C12MX", bg0="#2A2010", bg1="#050505",
          pill="#17130B", on="#1A1204")
THEMES = {
    "amber": dict(_B, name="Amber studio (warm grade, amber accent, black grid stages)", ac="#F5B70F", ac2="#FFE27A"),
    "sun": dict(_B, name="Sun (bright yellow)", ac="#FFC814", ac2="#FFF0A0"),
    "copper": dict(_B, name="Copper (burnt orange)", ac="#E07B39", ac2="#FFC9A0", bg0="#2A1508"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "amber"
    return dict(THEMES[k], id=k)


class Kit(_C1.Kit):
    def __init__(self, hf, th="amber", *a, **kw):
        super().__init__(hf, theme(th), *a, **kw)

    def emoji(self, char, size, style=""):
        """drawn line icons (studio.clipper13_icons) for icon names - clipper1 devices pass their icons through here"""
        if isinstance(char, str) and char.startswith("i:"):      # "i:flask" = force the icon (word-like names count as text in icon_orbit)
            char = char[2:]
        s = icon(char, size, "currentColor", 1.9) if isinstance(char, str) else None
        if s:
            return f'<span style="display:inline-flex;{style}">{s}</span>'
        return super().emoji(char, size, style)


CSS = _C1.CSS + """
#facev{filter:contrast(1.07) saturate(1.14) sepia(.10) brightness(.98)}
.c12cap{position:absolute;left:30px;right:30px;height:0}
.c12g{position:absolute;left:0;right:0;top:0;transform:translateY(-50%);text-align:center;opacity:0}
.c12in{display:inline-block;position:relative;text-align:left}
.c12b{display:block;font-family:'C12MX';font-weight:800;line-height:.92;letter-spacing:-.02em;color:#fff;
  text-shadow:0 4px 22px rgba(0,0,0,.45),0 1px 3px rgba(0,0,0,.35)}
.c12s{position:absolute;font-family:'C12MS';font-weight:600;font-size:58px;line-height:1;color:#fff;white-space:nowrap;
  text-shadow:0 3px 14px rgba(0,0,0,.5)}
.c12dot{display:inline-block;width:14px;height:14px;border-radius:50%;background:#fff;margin:0 8px;vertical-align:middle}
.c12grid{position:absolute;inset:0;background:#000}
.c12gl{position:absolute;background:rgba(255,255,255,.13)}
.c12gold{background:radial-gradient(120% 120% at 0% 100%,var(--ac) 0%,{ac_d} 38%,#000 85%)}
"""


def _css(th):
    return CSS.replace("{ac_d}", _rgba(th["ac"], .35))


STAR = ('<svg width="100%" height="100%" viewBox="-12 -12 24 24" style="overflow:visible"><path d="M0 -11 C 1 -2 2 -1 11 0 C 2 1 1 2 0 11 C -1 2 -2 1 -11 0 '
        'C -2 -1 -1 -2 0 -11Z" fill="{c}"/></svg>')


def star(c="#fff"):
    return STAR.replace("{c}", c)


# ================================================================ captions: one big word + a small companion
def caption_box(words, g, emph=None):
    toks = [clean(words[i]["w"]) for i in g]; ai = pick_accent(toks, emph)
    ai = 0 if ai is None else ai
    fs = _bfs(toks[ai])
    return min(1020, len(toks[ai]) * fs * .62 + 120), fs / 2 + 60, fs / 2 + 60


def _bfs(w):
    return int(max(96, min(160, 900 / max(1, .6 * len(w)))))


def captions_html(K, words, emph=None, y=1010, breaks=(), total=None, n=2, cls="", place=None):
    gs = caption_groups(words, emph, breaks, 2)
    els = []; lay = {}
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]
        ai = pick_accent(toks, emph); ai = (len(toks) - 1 if len(toks) > 1 else 0) if ai is None else ai
        a = max(0.0, words[g[0]]["s"] - 0.04)
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        for bt in breaks:
            if words[g[-1]]["s"] < bt < b + 0.06:
                b = bt
        gid = K.uid("cg"); big = toks[ai]; fs = _bfs(big)
        others = [k for k in range(len(toks)) if k != ai]
        small = ""
        for j, k in enumerate(others):
            dots = g_i % 3 == 1
            txt = (f'<i class="c12dot"></i>{esc(toks[k])}<i class="c12dot"></i>' if dots else esc(toks[k]))
            pos = (f"right:-10px;bottom:{fs * .86:.0f}px" if k < ai else f"left:6px;top:{fs * .9:.0f}px")
            small += f'<span class="c12s" id="{gid}s{k}" style="{pos}">{txt}</span>'
        letters = (len(big) <= 12 and g_i == 0)
        bigh = ("".join(f'<span id="{gid}L{k}" style="display:inline-block">{esc(ch)}</span>' for k, ch in enumerate(big)) if letters else esc(big))
        inner = f'<span class="c12in"><span class="c12b" id="{gid}B" style="font-size:{fs}px;color:{K.th["ac"]}">{bigh}</span>{small}</span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c12g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c12g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        tb = max(a, words[g[ai]]["s"] - .04)
        if letters:
            for k in range(len(big)):
                ft(K, f"#{gid}L{k}", tb + k * .045, {"opacity": 0, "x": 30, "filter": "blur(6px)"}, {"opacity": 1, "x": 0, "filter": "blur(0px)", "duration": .14})
        else:
            ft(K, f"#{gid}B", tb, {"opacity": 0, "scale": .82, "filter": "blur(14px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .22, "ease": "power3.out"})
        tw = None
        for k in others:
            tk = max(a, words[g[k]]["s"] - .04)
            ft(K, f"#{gid}s{k}", tk, {"opacity": 0, "y": 16, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .18, "ease": "power2.out"})
            tw = max(tw or 0, tk)
        tw = max(tw or 0, tb + .38)
        if tw < b - .05:
            to(K, f"#{gid}B", tw, {"color": "#FFFFFF", "duration": .18})
    if place:
        return {k: f'<div class="c12cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c12cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ on the face
def _over(K, i, t, dur, inner, z=30, caps=True):
    emit(K, i, t, dur, inner, z=z, stage=False)
    if caps:
        K.hide_caps(t, t + dur)


def sparkle(K, t, dur, x=150, y=330, size=120, n=1, **_):
    i = K.uid("sk"); out = ""
    for k in range(int(n)):
        s = size * (1 - .35 * k); xx = x + k * 110; yy = y + (k % 2) * 90 - k * 20
        out += (f'<div class="c1a" id="{i}_s{k}" style="left:{xx - s / 2:.0f}px;top:{yy - s / 2:.0f}px;width:{s:.0f}px;height:{s:.0f}px;'
                f'filter:drop-shadow(0 0 14px rgba(255,255,255,.7))">{star()}</div>')
    _over(K, i, t, dur, out, z=33, caps=False)
    for k in range(int(n)):
        ft(K, f"#{i}_s{k}", t + k * .12, {"scale": 3.2, "rotation": -140, "opacity": 0, "filter": "blur(12px)"},
           {"scale": 1, "rotation": 0, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "expo.out"})
        ft(K, f"#{i}_s{k}", t + .5 + k * .12, {"scale": 1}, {"scale": .78, "duration": .45, "yoyo": True, "repeat": max(1, int((dur - .6) / .45)), "ease": "sine.inOut"})
        to(K, f"#{i}_s{k}", t + dur - .2, {"scale": 2.4, "opacity": 0, "filter": "blur(10px)", "duration": .2})
    K.sfx(t, "pop", .16)
    return i


def type_word(K, t, dur, word="Hello", trail=True, blur=True, y=980, **_):
    i = K.uid("tw"); fs = _bfs(word) + 10
    letters = "".join(f'<span id="{i}_L{k}" style="display:inline-block;color:{"#fff" if k < len(word) * .6 else K.th["ac"]}">{esc(ch)}</span>'
                      for k, ch in enumerate(word))
    inner = (f'<div class="c1a" id="{i}_bk" style="inset:0;backdrop-filter:blur(18px);background:rgba(0,0,0,.12)"></div>' if blur else "")
    inner += (f'<div class="c1a" style="left:0;right:0;top:{y}px;transform:translateY(-50%);text-align:center"><span class="c12b" style="font-size:{fs}px;display:inline-block">'
              f'{letters}</span></div>')
    rate = min(.09, max(.04, (dur * .5) / max(len(word), 1)))
    if trail:
        for k in range(6):
            sz = 70 - k * 6
            inner += (f'<div class="c1a" id="{i}_t{k}" style="left:{230 + k * 80}px;top:{y + fs * .55 + (k % 2) * 16:.0f}px;width:{sz}px;height:{sz}px;opacity:0;'
                      f'filter:blur({1 + k * .6:.1f}px) drop-shadow(0 0 12px {K.th["ac"]})">{star(K.th["ac2"])}</div>')
    _over(K, i, t, dur, inner)
    if blur:
        ft(K, f"#{i}_bk", t, {"opacity": 0}, {"opacity": 1, "duration": .2})
        to(K, f"#{i}_bk", t + dur - .25, {"opacity": 0, "duration": .25})
    for k in range(len(word)):
        ft(K, f"#{i}_L{k}", t + .05 + k * rate, {"opacity": 0, "y": 30, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .14})
        to(K, f"#{i}_L{k}", t + .05 + len(word) * rate + .2, {"color": "#FFFFFF", "duration": .2})
    if trail:
        for k in range(6):
            tk = t + .05 + k * rate * len(word) / 6
            ft(K, f"#{i}_t{k}", tk, {"opacity": 0, "x": -120, "scale": .3, "rotation": -90}, {"opacity": 1, "x": 0, "scale": 1, "rotation": 0, "duration": .3, "ease": "power2.out"})
            to(K, f"#{i}_t{k}", tk + .35, {"opacity": 0, "x": 120, "duration": .4, "ease": "power1.in"})
    K.sfx(t, "type", .2); K.sfx(t + .05, "whoosh", .12)
    return i


def profile_card(K, t, dur, name="your.channel", bio=None, highlights=None, zoom=True, y=1130, **_):
    i = K.uid("pc")
    bio = list(bio or ["Video editor | Motion designer", "5 years · 60+ clients", "Bookings open"])
    hl = list(highlights or [{"t": "Shorts", "icon": "play", "color": "#E5382F"}, {"t": "Life", "icon": "bolt", "color": "#F5B70F"},
                             {"t": "Work", "icon": "film", "color": "#3A3A3A"}, {"t": "Edits", "icon": "scissors", "color": "#F07A2B"},
                             {"t": "Clients", "icon": "heart", "color": "#E2486A"}])
    cw, chh = 880, 560; x0 = 100; y0 = y - chh // 2
    av = (f'<div style="width:150px;height:150px;border-radius:50%;overflow:hidden;position:relative;flex:none;border:4px solid #fff;box-shadow:0 0 0 3px {K.th["ac"]}">'
          + (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
             f'src="{K.face}" data-volume="0" style="position:absolute;left:-95px;top:-60px;width:340px;height:604px;object-fit:cover"></video>' if K.face else
             f'<div style="position:absolute;inset:0;background:{K.th["ac"]}"></div>') + '</div>')
    stats = "".join(f'<div style="text-align:center"><div style="font-family:C12MX;font-size:36px;color:#111">{v}</div>'
                    f'<div style="font-family:C12MM;font-size:22px;color:#777">{l}</div></div>' for v, l in (("128", "posts"), ("12.4K", "followers"), ("310", "following")))
    hls = "".join(f'<div id="{i}_h{k}" style="text-align:center;width:120px"><div style="width:110px;height:110px;margin:0 auto;border-radius:50%;border:3px solid #E3E3E3;'
                  f'display:flex;align-items:center;justify-content:center"><div style="width:88px;height:88px;border-radius:50%;background:{h.get("color", K.th["ac"])};'
                  f'display:flex;align-items:center;justify-content:center;box-shadow:inset 0 -6px 12px rgba(0,0,0,.18),inset 0 6px 10px rgba(255,255,255,.35)">'
                  f'{glyph(K, h.get("icon", "star"), 46, "#fff", 2.2)}</div></div><div style="margin-top:10px;font-family:C12MS;font-size:22px;color:#222;'
                  f'text-transform:uppercase">{esc(h.get("t", ""))}</div></div>' for k, h in enumerate(hl))
    card = (f'<div class="c1a" id="{i}_k" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;border-radius:44px;background:#fff;overflow:hidden;'
            f'box-shadow:0 30px 70px rgba(0,0,0,.5),0 0 60px {_rgba(K.th["ac"], .35)};transform-origin:50% 78%">'
            f'<div style="display:flex;align-items:center;gap:40px;padding:40px 46px 0">{av}<div style="flex:1"><div style="font-family:C12MX;font-size:38px;color:#111">'
            f'{esc(name)} <span style="color:#3897F0">&#10003;</span></div><div style="display:flex;justify-content:space-between;margin-top:14px">{stats}</div></div></div>'
            f'<div style="padding:18px 50px 0;font-family:C12MM;font-size:25px;line-height:1.45;color:#333">' + "".join(f'<div>· {esc(b)}</div>' for b in bio) + '</div>'
            f'<div style="display:flex;gap:30px;padding:22px 40px 0;justify-content:center">{hls}</div>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:46px;background:linear-gradient(0deg,{K.th["ac"]},{_rgba(K.th["ac"], 0)})"></div></div>')
    _over(K, i, t, dur, card)
    ft(K, f"#{i}_k", t, {"y": 700, "opacity": 0, "scale": .9}, {"y": 0, "opacity": 1, "scale": 1, "duration": .45, "ease": "expo.out"})
    for k in range(len(hl)):
        ft(K, f"#{i}_h{k}", t + .35 + k * .06, {"scale": .4, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .25, "ease": "back.out(2)"})
    if zoom and dur > 1.6:
        tz = t + max(1.0, dur * .45)
        to(K, f"#{i}_k", tz, {"scale": 1.3, "y": -110, "duration": .5, "ease": "power3.inOut"})
        K.sfx(tz, "whoosh", .14)
    to(K, f"#{i}_k", t + dur - .2, {"opacity": 0, "y": "+=200", "duration": .2, "ease": "power2.in"})
    K.sfx(t, "whoosh", .18)
    return i


def _cut_of_speaker(K, at):
    """a transparent cut-out of the speaker (studio.cutout) from the face video at output second `at` -> media path (cached per project)"""
    src = os.path.join(K.hf, "media", "face.mp4")
    if not os.path.exists(src):
        return None
    cache = os.path.join(os.path.dirname(K.hf), f"cut_speaker_{int(at * 100)}.png")
    if not os.path.exists(cache):
        try:
            from studio.cutout import cutout
            cutout(src, cache, at=at)
        except Exception as e:
            print("[clipper12] cut-out failed:", str(e)[:120]); return None
    return K.media(cache)


def sticker_card(K, t, dur, icon_="camera", sign="Subscribe", cut=None, cut_at=None, y=1150, **p):
    i = K.uid("sc"); ic = p.get("icon", icon_)
    img = K.media(cut) if cut else _cut_of_speaker(K, cut_at if cut_at is not None else t)
    w, h = 620, 210; x0 = 540 - w // 2
    tile = (f'<div style="width:150px;height:150px;border-radius:38px;flex:none;background:linear-gradient(145deg,#FFD36B,{K.th["ac"]} 45%,#C2410C);'
            f'display:flex;align-items:center;justify-content:center;box-shadow:inset 0 -10px 18px rgba(0,0,0,.25),inset 0 8px 14px rgba(255,255,255,.45),'
            f'0 10px 22px rgba(0,0,0,.25)">{glyph(K, ic, 92, "#fff", 2)}</div>')
    figure = (f'<img id="{i}_f" src="{img}" style="position:absolute;right:190px;bottom:-6px;height:250px;filter:grayscale(.15) drop-shadow(0 8px 10px rgba(0,0,0,.35))">'
              if img else "")
    wood = (f'<div id="{i}_s" style="position:absolute;right:26px;top:58px;width:210px;height:110px;transform-origin:50% -40px">'
            f'<svg class="c1a" style="left:0;top:-48px" width="210" height="50"><path d="M30 50 L105 4 L180 50" fill="none" stroke="#5A3B1E" stroke-width="4"/></svg>'
            f'<div style="position:absolute;inset:0;border-radius:10px;background:repeating-linear-gradient(90deg,#8B5A2B 0 9px,#7A4C22 9px 13px,#93633A 13px 22px);'
            f'border:4px solid #5A3B1E;box-shadow:0 8px 14px rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center;font-family:C12MX;'
            f'font-size:{min(40, int(300 / max(len(sign), 1)))}px;color:#FFF2D6;text-shadow:0 2px 0 #4A2E14;letter-spacing:.04em;text-transform:uppercase">{esc(sign)}</div></div>')
    card = (f'<div class="c1a" id="{i}_k" style="left:{x0}px;top:{y - h // 2}px;width:{w}px;height:{h}px;border-radius:36px;background:#fff;'
            f'box-shadow:0 0 0 4px {_rgba(K.th["ac2"], .9)},0 0 50px {_rgba(K.th["ac"], .85)},0 20px 40px rgba(0,0,0,.35);overflow:visible">'
            f'<div id="{i}_in" style="position:absolute;inset:0;display:flex;align-items:center;padding-left:34px">{tile}</div>{figure}{wood}</div>')
    _over(K, i, t, dur, card)
    ft(K, f"#{i}_k", t, {"scaleX": .12, "scaleY": .25, "opacity": 0}, {"scaleX": 1, "scaleY": 1, "opacity": 1, "duration": .38, "ease": "expo.out"})
    ft(K, f"#{i}_in", t + .25, {"opacity": 0, "x": -40}, {"opacity": 1, "x": 0, "duration": .25})
    ft(K, f"#{i}_s", t + .35, {"y": -160, "rotation": 14, "opacity": 0}, {"y": 0, "rotation": 0, "opacity": 1, "duration": .5, "ease": "bounce.out"})
    to(K, f"#{i}_s", t + .9, {"rotation": -5, "duration": .5, "yoyo": True, "repeat": max(1, int((dur - 1) / .5)), "ease": "sine.inOut"})
    if img:
        ft(K, f"#{i}_f", t + .3, {"x": -160, "opacity": 0}, {"x": 0, "opacity": 1, "duration": .35, "ease": "power3.out"})
        to(K, f"#{i}_f", t + .7, {"x": 14, "duration": .35, "yoyo": True, "repeat": max(1, int((dur - .8) / .35)), "ease": "sine.inOut"})
    K.sfx(t, "pop", .2); K.sfx(t + .5, "impact", .1)
    return i


# ================================================================ full screen: black grid stage
def _grid(i, k=0):
    xs = [36, 150, 930, 1044]; ys = [300, 520, 1400, 1620]
    out = '<div class="c12grid"></div>'
    for j, x in enumerate(xs):
        out += f'<i class="c12gl" id="{i}_gx{j}" style="left:{x}px;top:0;width:2px;height:1920px"></i>'
    for j, y in enumerate(ys):
        out += f'<i class="c12gl" id="{i}_gy{j}" style="top:{y}px;left:0;height:2px;width:1080px"></i>'
    return out


def _grid_js(K, i, t):
    for j, d in enumerate((-1, -1, 1, 1)):
        ft(K, f"#{i}_gx{j}", t, {"x": -d * 120, "opacity": 0}, {"x": 0, "opacity": 1, "duration": .6, "ease": "expo.out"})
        ft(K, f"#{i}_gy{j}", t, {"y": -d * 160, "opacity": 0}, {"y": 0, "opacity": 1, "duration": .6, "ease": "expo.out"})


def brand_reveal(K, t, dur, name="Your Brand", sub="creative studio", flip=True, **_):
    i = K.uid("br"); fs = int(min(84, 700 / max(1, .78 * len(name))))
    sp = (f'<div id="{i}_sp" style="position:absolute;width:64px;height:64px;filter:drop-shadow(0 0 10px #fff)">{star("#fff")}</div>')
    inner = _grid(i)
    inner += (f'<div class="c1a" id="{i}_k" style="left:220px;top:730px;width:640px;height:420px;border-radius:6px;overflow:hidden;'
              f'background:linear-gradient(140deg,{K.th["ac2"]} 0%,{K.th["ac"]} 40%,{_rgba(K.th["ac"], .55)} 75%,#2A1C02);box-shadow:0 30px 80px rgba(0,0,0,.6)">'
              f'<div id="{i}_dk" style="position:absolute;inset:0;background:radial-gradient(130% 120% at 0% 100%,{K.th["ac"]} 0%,{_rgba(K.th["ac"], .35)} 40%,#000 85%);opacity:0"></div>'
              f'<div id="{i}_wh" style="position:absolute;inset:0;background:#fff;opacity:0"></div>'
              f'<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">'
              f'<div style="position:relative"><div id="{i}_n" style="font-family:C12Brand;font-weight:900;font-size:{fs}px;letter-spacing:.02em;color:#fff;text-transform:uppercase">'
              f'{esc(name)}</div><div style="position:absolute;right:-40px;top:-40px">{sp}</div></div>'
              f'<div id="{i}_sb" style="margin-top:10px;font-family:C12MS;font-size:22px;letter-spacing:.4em;text-transform:uppercase;color:rgba(255,255,255,.85)">{esc(sub)}</div>'
              f'</div></div>')
    emit(K, i, t, dur, inner, stage=False)
    _grid_js(K, i, t)
    ft(K, f"#{i}_k", t, {"scale": .03, "opacity": 0}, {"scale": .5, "opacity": 1, "duration": .25, "ease": "power2.out"})
    to(K, f"#{i}_k", t + .25, {"scale": 1, "duration": .45, "ease": "expo.out"})
    ft(K, f"#{i}_n", t + .3, {"opacity": 0, "scaleX": 1.4, "filter": "blur(8px)"}, {"opacity": 1, "scaleX": 1, "filter": "blur(0px)", "duration": .45, "ease": "expo.out"})
    ft(K, f"#{i}_sb", t + .5, {"opacity": 0}, {"opacity": 1, "duration": .3})
    ft(K, f"#{i}_sp", t + .45, {"scale": 0, "rotation": -180}, {"scale": 1, "rotation": 0, "duration": .45, "ease": "back.out(2)"})
    ft(K, f"#{i}_dk", t + .6, {"opacity": 0}, {"opacity": 1, "duration": .5})
    if flip and dur > 1.8:
        tf = t + dur * .55
        to(K, f"#{i}_k", tf - .12, {"scaleX": .02, "duration": .12, "ease": "power2.in"})
        st(K, f"#{i}_wh", tf, {"opacity": 1}); st(K, f"#{i}_n", tf, {"color": K.th["ac"]}); st(K, f"#{i}_sb", tf, {"color": K.th["ac"]})
        to(K, f"#{i}_k", tf, {"scaleX": 1, "duration": .2, "ease": "back.out(1.6)"})
        ft(K, f"#{i}_n", tf + .05, {"x": 120}, {"x": 0, "duration": .4, "ease": "expo.out"})
        K.sfx(tf, "whoosh", .16)
    K.sfx(t, "riser", .1); K.sfx(t + .3, "pop", .18)
    return i


def service_cards(K, t, dur, items=(), at=None, icons=None, **_):
    i = K.uid("sv"); items = list(items) or ["Filming", "Editing", "Motion design"]; n = len(items)
    ts = items_times(K, t, dur, n, at, lead=.08, span=.85)
    inner = _grid(i)
    inner += (f'<div class="c1a c12gold" id="{i}_k" style="left:150px;top:520px;width:780px;height:880px;border-radius:4px;'
              f'box-shadow:0 30px 80px rgba(0,0,0,.6)"></div>')
    for k, txt in enumerate(items):
        ic = (f'<div style="margin-bottom:26px;display:flex;justify-content:center;filter:drop-shadow(0 0 14px {_rgba(K.th["ac"], .9)})">'
              f'{glyph(K, icons[k], 120, "#fff", 1.7)}</div>' if icons and k < len(icons) else "")
        inner += (f'<div class="c1a" id="{i}_t{k}" style="left:150px;width:780px;top:960px;transform:translateY(-50%);text-align:center;opacity:0">{ic}'
                  f'<div style="font-family:C12MM;font-weight:500;font-size:{min(84, int(1200 / max(len(txt), 1)))}px;color:#fff">{esc(txt)}</div></div>')
    emit(K, i, t, dur, inner, stage=False)
    _grid_js(K, i, t)
    ft(K, f"#{i}_k", t, {"opacity": 0, "scale": .85}, {"opacity": 1, "scale": 1, "duration": .35, "ease": "power3.out"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_t{k}", tk, {"opacity": 0, "filter": "blur(14px)", "y": 20}, {"opacity": 1, "filter": "blur(0px)", "y": 0, "duration": .25, "ease": "power2.out"})
        if k + 1 < n:
            to(K, f"#{i}_t{k}", ts[k + 1] - .14, {"opacity": 0, "filter": "blur(14px)", "duration": .14})
            ft(K, f"#{i}_k", ts[k + 1] - .1, {"backgroundPosition": "0% 0%"}, {"scale": .97, "duration": .1, "yoyo": True, "repeat": 1})
        K.sfx(tk, "pop", .14)
    return i


# ================================================================ transitions
def t_iris(K, T, **_):
    """a dark disc grows from the top-right corner and swallows the frame (out of the face into a stage)"""
    i = K.uid("ti")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .3:.3f}" data-duration=".36" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<div id="{i}_d" style="position:absolute;left:{1080 - 2400}px;top:-2400px;width:4800px;height:4800px;border-radius:50%;'
                 f'background:radial-gradient(circle,#2B2B2B 0%,#3A3A3A 60%,#5A5A5A 70%,#2A2A2A 71%)"></div></div>')
    ft(K, f"#{i}_d", T - .3, {"scale": .02}, {"scale": 1, "duration": .3, "ease": "power2.in"})
    K.sfx(T - .3, "whoosh", .2); K.mark(T - .3); K.mark(T)


def t_band(K, T, **_):
    """a blurred amber bar sweeps up the frame (reveals the next scene behind it)"""
    i = K.uid("tbd"); c = K.th["ac"]
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".46" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<div id="{i}_b" style="position:absolute;left:-40px;right:-40px;top:0;height:700px;background:linear-gradient(180deg,{_rgba(c, 0)},{c} 30%,{c} 70%,{_rgba(c, 0)});'
                 f'filter:blur(18px)"></div></div>')
    ft(K, f"#{i}_b", T - .2, {"y": 1950}, {"y": -800, "duration": .46, "ease": "power2.inOut"})
    K.sfx(T - .2, "whoosh", .22); K.mark(T - .2); K.mark(T)


def t_swoosh(K, T, **_):
    """a giant amber arrow-blob sweeps across the frame"""
    i = K.uid("tsw"); c = K.th["ac"]
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .24:.3f}" data-duration=".5" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;pointer-events:none">'
                 f'<svg id="{i}_s" style="position:absolute;left:-1700px;top:-60px;filter:drop-shadow(0 0 30px {_rgba(c, .9)})" width="1800" height="2040" viewBox="0 0 900 1020">'
                 f'<path d="M0 260 C 260 200 420 120 520 0 C 640 180 800 360 900 510 C 800 660 640 840 520 1020 C 420 900 260 820 0 760 Z" fill="{c}"/>'
                 f'<path d="M0 360 C 300 330 470 260 560 160" stroke="{K.th["ac2"]}" stroke-width="26" fill="none" stroke-linecap="round" opacity=".7"/></svg></div>')
    ft(K, f"#{i}_s", T - .24, {"x": 0, "skewX": -10}, {"x": 3000, "skewX": 0, "duration": .5, "ease": "power2.inOut"})
    K.sfx(T - .24, "whoosh", .24); K.mark(T - .24); K.mark(T)


def _safe(fn):
    """GSAP shifts the WHOLE timeline when a tween sits at a negative time (each one adds up): no transition in the first 0.25 s"""
    def f(K, T, **kw):
        if T < 0.25:
            return None
        return fn(K, T, **kw)
    return f


TRANSITIONS = {k: _safe(v) for k, v in dict(_C1.TRANSITIONS, iris=t_iris, band=t_band, swoosh=t_swoosh).items()}
DEVICES = dict(_C1.DEVICES, type_word=type_word, sparkle=sparkle, profile_card=profile_card, sticker_card=sticker_card,
               brand_reveal=brand_reveal, service_cards=service_cards)
OVER_ONLY = set(_C1.OVER_ONLY) | {"type_word", "sparkle", "profile_card", "sticker_card"}


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if kind == "glass_counter" and "to" in p:
        p["to_"] = p.pop("to"); p["to"] = p["to_"]
    if kind == "sticker_card" and "icon" in p:
        p["icon_"] = p.pop("icon")
    return DEVICES[kind](K, t, dur, **p)


CSS = _css(THEMES["amber"])          # facecam reads CSS (amber glow tint; the accent colour itself comes from the theme vars)

REEL = [
    ("type_word", {"word": "Hello"}),
    ("sparkle", {"n": 2}),
    ("brand_reveal", {"name": "Northlight", "sub": "creative studio"}),
    ("service_cards", {"items": ["Filming", "Editing", "Motion design"], "icons": ["camera", "scissors", "pen"]}),
    ("profile_card", {"name": "northlight.studio"}),
    ("sticker_card", {"icon": "camera", "sign": "Follow"}),
    ("glass_counter", {"from": 0, "to": 60, "suffix": "+", "label": "Happy clients", "head": False}),
]


def reel(th="amber", seg=2.2):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper12_reel"
    hf = os.path.join(_C1.ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(_C1.ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)
    K.els.append(f'<div class="clip c1" data-start="0" data-duration="{len(REEL) * seg:.3f}" data-track-index="1" style="z-index:1;{tvars(K.th)}"><div class="c1bg"></div></div>')
    t = 0.0
    for kind, prm in REEL:
        call(K, kind, t, seg, prm); t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=104)
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, None, bed, -16, None, [], sfx)
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    page(hf, {"faces": FACES, "css": _css(K.th)}, W, H, total, K.els, K.js)
    json.dump({"total": total, "fps": 30, "cuts": [], "fx": sorted(set(K.marks))}, open(os.path.join(hf, "short.json"), "w"))
    shorts.render(slug); shorts.sheet(slug)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "reel":
        reel(a[1] if len(a) > 1 else "amber")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
