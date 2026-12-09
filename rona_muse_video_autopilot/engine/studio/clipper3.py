# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 3 = SHOWCASE EMBER - a warm orange-graded talking-head edit (research/clippers/clipper3/BREAKDOWN.md). DEFAULT = the speaker
PLAIN full frame 1080x1920 (like clipper1) with the style's grade, captions, devices and transitions. The reference's portfolio framing
(light-grey page, small desaturated "raw" card, big "edited" card, label pills, handle) is only an opt-in: "show": {"layout": "showcase"}.
The edit itself: two-tier captions (small rounded lowercase lead words + one big
condensed art-deco display word in an orange gradient on a dark guide-line band with glowing dots), orange gradient pills stacking
on the spoken words, dark title cards with a warm glow, a blurred-footage title, a phone-camera UI with a title on it.
Rebuilt with our own shapes, fonts and words - never the reference's brands, watermark, prices, faces or copy.

Also the ENGINE for card layouts: studio/clipper4.py builds on it. How it works (facecam.py is not changed):
  * every clipper1 function is re-bound to this module's globals (_adopt), so the clipper1 devices call OUR emit / captions / theme
  * default (layout "full"): emit() is clipper1's - every device draws full frame in 1080x1920 stage coordinates
  * showcase(K) (layout "showcase" only): emit() puts every device INSIDE the edited card: a box at CARD with overflow hidden and the
    same 1080x1920 stage scaled into it - all device coordinates stay the clipper1 ones
  * showcase only: CSS moves facecam's face layer (#facew / #mattew) and the caption layers (#caps / #capsf) into the same card, and
    captions_html() writes the page chrome once (page colour, raw card = the same cut in black & white, label pills, handle)
  * transitions are full screen (showcase: they stay inside the card) (flash, warm light leak, defocus, dip) - the AUTO names push / blob / diag / glitch map to them.
    Do not use the facecam "card" transition (it shrinks the card itself): give every full-screen beat an explicit "out".

facecam.json: "style": "clipper3", "theme": "ember" | "rust" | "sand"
  "show": {"layout": "full" (default) | "showcase", "left": "Raw", "right_pre": "Me", "right": "Edited", "handle": "@yourname"}
           (no "show" / layout "full" = the speaker plain full frame; the label / handle keys only act with layout "showcase")
  "behind": false is recommended (the captions sit on a band in front of the speaker like the reference).

Themes: ember (orange #F07A2A on warm black; light-grey page in showcase) · rust (deep red-orange) · sand (gold on espresso).
Captions: lead = Outfit 600 lowercase white with a soft shadow; accent = Big Shoulders Display 900 uppercase, orange gradient,
  dark outline glow, on a translucent dark band with thin guide lines and glowing dots (the reference's caption band).
Devices (new; every clipper1 device also works on the warm stage - full frame, or inside the card in showcase):
  pill_stack   items [..], items_at [..], y (1240)    orange gradient pills grow from the left on the spoken words, stack down (over the face)
  band_title   text ("NINE out of TEN"), y (1120)     big display words + small lowercase connector words on the guide-line band (over)
  dark_title   kicker, word, ring (true)              black card with a warm glow from below, kicker types in, display word letters
                                                      blur in one by one, a soft blurred ring drifts top-right (full)
  blur_title   kicker, word                           the speaker's own footage heavily blurred + warm, the display word types on
                                                      letter by letter under a small kicker (full)
  camera_ui    kicker, word, sub, shutter (time)      a phone camera screen: blurred footage outside, the speaker
                                                      sharp inside an orange-rimmed frame, top bar (close / "Add sound" pill / flip),
                                                      Video|Photo toggle + shutter that clicks, title + sub pill on the picture (full)
Transitions: flash (white) · leak (warm light sweep) · blur (defocus) · dip (to black); push/blob/diag/glitch -> leak/flash.

  python -m studio.clipper3 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random, types

from studio import clipper1 as _C1
from studio.clipper1 import *                                  # noqa: F401,F403
from studio.clipper import esc


def _adopt(g, *mods):
    """copy every function of mods into globals g, re-bound so they look names up in g (our overrides win)"""
    names = {m.__name__ for m in mods}
    for m in mods:
        for n, f in list(vars(m).items()):
            if isinstance(f, types.FunctionType) and f.__module__ in names | {_C1.__name__}:
                nf = types.FunctionType(f.__code__, g, f.__name__, f.__defaults__, f.__closure__)
                nf.__kwdefaults__ = f.__kwdefaults__; nf.__doc__ = f.__doc__
                g[n] = nf


_adopt(globals(), _C1)
_base_emit = emit                       # noqa: F405  (clipper1's emit, re-bound)
_base_captions = captions_html          # noqa: F405
_base_tvars = tvars                     # noqa: F405

FACES = _C1.FACES + [("C3Out", "Outfit.ttf", "100 900"), ("C3Deco", "BigShouldersDisplay-900.ttf", "900"),
                     ("C3MB", "Montserrat-Black.ttf", "900"), ("C3MX", "Montserrat-ExtraBold.ttf", "800")]

_E = dict(_C1.THEMES["orange"], dark=True, tx="#FFFFFF", mu="#E9C7AE", lf="C3Out", lw=600, af="C3Deco", aw=900, nf="C3Deco",
          on="#1A0A02", pill="#1A0A02", page="#F3F3F1", ink="#111111", grade="saturate(1.32) contrast(1.06) brightness(1.02)",
          raw="grayscale(.88) sepia(.32) brightness(.86) contrast(.9)", layout="full")
THEMES = {
    "ember": dict(_E, name="Showcase ember (light page, orange edit, deco display)", bg0="#7A3510", bg1="#090403", ac="#F07A2A",
                  ac2="#FFC08A", g0="#FFD2A6", g1="#F3842F", g2="#B8461A"),
    "rust": dict(_E, name="Showcase rust (light page, red-orange edit)", bg0="#6E1C0C", bg1="#080303", ac="#E2522B", ac2="#FFB199",
                 g0="#FFC1A8", g1="#E85A30", g2="#962812"),
    "sand": dict(_E, name="Showcase sand (light page, gold on espresso)", bg0="#5C4320", bg1="#0A0704", ac="#E9B44C", ac2="#FFE2A6",
                 g0="#FFF0C8", g1="#EDB64E", g2="#9C6B1E", grade="saturate(1.12) contrast(1.05) sepia(.12)"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "ember", THEMES["ember"]), id=t or "ember")


def tvars(th):
    return (_base_tvars(th) + f";--pg:{th.get('page', '#F3F3F1')};--g0:{th.get('g0', th['ac2'])};--g1:{th.get('g1', th['ac'])};"
            f"--g2:{th.get('g2', th['ac'])}")


# ================================================================ layout: the edited card (+ the raw card) on the page
class Layout:
    """big = the edited card (x, y, w); small = the raw card; the 1080x1920 stage is scaled into the big card"""
    big = (444, 400, 543)
    small = (78, 540, 339)
    r = 30                                   # corner radius in output px
    rim = "none"
    shadow = "0 30px 60px rgba(0,0,0,.18)"

    @classmethod
    def box(cls):
        x, y, w = cls.big
        return x, y, w, round(w * 16 / 9), w / 1080


LAY = Layout


def _cfg(K):
    """facecam.json "show" (labels, handle, layout) - read from the project the Kit renders into"""
    if getattr(K, "_frame", None) is None:
        fr = {}
        try:
            if K.hf:
                fr = json.load(open(os.path.join(os.path.dirname(K.hf), "facecam.json"), encoding="utf-8")).get("show") or {}
        except Exception:
            fr = {}
        K._frame = fr
    return K._frame


def showcase(K):
    """the portfolio framing (page, raw card, label pills, handle) is OPT-IN: facecam.json "show": {"layout": "showcase"}"""
    return (_cfg(K).get("layout") or K.th.get("layout", "full")) == "showcase"


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True):
    """clipper1 emit with this style's stage (warm radial glow, blob, no scanlines): full frame by default; in the showcase layout the
    whole 1080x1920 stage is scaled into the edited card"""
    th = K.th; bg = ""
    if stage:
        bg = '<div class="c1bg"></div>'
        if th.get("blob", True):
            bg += f'<div class="c1blob" id="{i}_bl" style="left:190px;top:1100px;width:700px;height:700px;opacity:.22"></div>'
            ft(K, f"#{i}_bl", t, {"x": -70}, {"x": 70, "duration": max(dur, .3), "ease": "none"})
        bg += '<div class="c1vig"></div>'
    body = f'<div class="c1cam" id="{i}_c">{inner}</div>' if cam else inner
    if not showcase(K):                                         # plain full frame: the stage IS the screen
        K.els.append(f'<div id="{i}" class="clip c1 c3box" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                     f'style="z-index:{z};{tvars(th)};{style}">{bg}{body}</div>')
        K.mark(t)
        return i
    x, y, w, h, s = LAY.box()
    K.els.append(f'<div id="{i}" class="clip c1 c3box" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                 f'style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;right:auto;bottom:auto;border-radius:{LAY.r}px;z-index:{z};{tvars(th)};{style}">'
                 f'<div class="c3st" style="transform:scale({s:.5f})">{bg}{body}</div></div>')
    K.mark(t)
    return i


def chrome(K, total):
    """the page around the edited card: page colour, raw card (the same cut, desaturated), label pills, handle"""
    fr = _cfg(K); th = K.th
    x, y, w, h, s = LAY.box(); sx, sy, sw = LAY.small; shh = round(sw * 16 / 9)
    left, right, pre, handle = fr.get("left", "Raw"), fr.get("right", "Edited"), fr.get("right_pre", "Me"), fr.get("handle")
    raw = (f'<video class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" muted playsinline src="{K.face}" '
           f'data-volume="0" style="position:absolute;left:{sx}px;top:{sy}px;width:{sw}px;height:{shh}px;object-fit:cover;border-radius:{LAY.r - 6}px;'
           f'filter:{th["raw"]}"></video>') if K.face else ""
    html = (f'<div class="c3page"></div>'
            f'<div class="c3shadow" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{LAY.r}px;box-shadow:{LAY.shadow}"></div>{raw}'
            + (f'<div class="c3lab" style="left:{sx + sw // 2}px;top:{sy - 34}px"><b>{esc(left)}</b></div>' if left else "")
            + (f'<div class="c3lab" style="left:{x + w // 2}px;top:{y - 34}px">{esc(pre) + " " if pre else ""}<b>{esc(right)}</b></div>' if right else ""))
    K.els.append(f'<div id="c3chrome" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" '
                 f'style="inset:0;z-index:1;{tvars(th)}">{html}</div>')
    if handle:
        K.els.append(f'<div class="clip c3hd" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" '
                     f'style="left:{x}px;top:{y + h - 70}px;width:{w}px;z-index:46">{esc(handle)}</div>')


def grade_layer(K, total):
    """a colour layer over the face inside the card (warm push); subclasses override"""
    return


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=4, cls="", place=None):
    if K.hf and total and not getattr(K, "_chrome", False):
        K._chrome = True
        if showcase(K):
            chrome(K, total)
        grade_layer(K, total)
    return _base_captions(K, words, emph, y, breaks, total, n, "c3cap " + cls, place)


def layout_css():
    x, y, w, h, s = LAY.box()
    return (f"#facew,#mattew{{left:{x}px!important;top:{y}px!important;width:{w}px!important;height:{h}px!important;right:auto!important;"
            f"bottom:auto!important;border-radius:{LAY.r}px;overflow:hidden}}"
            f"#mattew{{pointer-events:none}}#mz video{{left:0!important;top:9.375%!important;width:100%!important;height:73.96%!important}}"
            f"#caps,#capsf{{left:0!important;top:0!important;right:auto!important;bottom:auto!important;width:1080px;height:1920px;transform-origin:0 0;"
            f"transform:translate({x}px,{y}px) scale({s:.5f});overflow:hidden;border-radius:{LAY.r / s:.0f}px}}"
            f".c3box{{overflow:hidden}}.c3st{{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0}}"
            f".c3fx{{left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{LAY.r}px;overflow:hidden;pointer-events:none}}")


BASE_CSS = _C1.CSS + """
.c3page{position:absolute;inset:0;background:var(--pg)}
.c3shadow{position:absolute;background:#000}
.c3lab{position:absolute;transform:translate(-50%,-50%);white-space:nowrap;font-family:'C1Inter';font-weight:600;font-size:30px;color:#111}
.c3lab b{display:inline-block;background:#111;color:#fff;border-radius:999px;padding:5px 18px 6px;font-weight:800;margin-left:4px}
.c3hd{text-align:center;font-family:'C1Inter';font-weight:800;font-size:28px;color:rgba(255,255,255,.32);letter-spacing:-.01em}
.c1scan{display:none}
"""

CSS = BASE_CSS + """
#facev{filter:var(--grade)}
.c3box .c1bg{background:radial-gradient(95% 55% at 50% 104%,var(--bg0) 0%,var(--bg1) 72%)}
.c3cap .c1l{font-family:'C3Out';font-weight:600;font-size:54px;text-transform:lowercase;letter-spacing:-.005em;
  text-shadow:0 2px 10px rgba(0,0,0,.65),0 0 2px rgba(0,0,0,.5)}
.c3cap .c1b,.c3deco{font-family:'C3Deco'!important;font-weight:900!important;text-transform:uppercase;letter-spacing:.005em;color:var(--g1);
  filter:drop-shadow(0 0 2px rgba(40,12,0,.9)) drop-shadow(0 4px 14px rgba(0,0,0,.55))}
.c3cap .c1b .c1w,.c3deco .c1w,.c3deco.c1w{background:linear-gradient(180deg,var(--g0) 0%,var(--g1) 46%,var(--g2) 100%);-webkit-background-clip:text;
  background-clip:text;-webkit-text-fill-color:transparent;padding:0 .02em}
.c3cap .c1b{position:relative;text-shadow:none}
.c3cap .c1g{padding:6px 0}
.c3band{position:absolute;left:-40px;right:-40px;background:rgba(14,6,2,.58);border-top:2px solid rgba(255,235,215,.32);
  border-bottom:2px solid rgba(255,235,215,.32)}
.c3dot{position:absolute;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;background:#FFE9D2;box-shadow:0 0 14px 4px rgba(255,190,130,.85)}
.c3vl{position:absolute;top:-2000px;bottom:-2000px;width:2px;background:rgba(255,235,215,.22)}
.c3pill{display:inline-block;white-space:nowrap;border-radius:999px;padding:10px 46px 12px;font-family:'C3Deco';font-weight:900;font-size:70px;
  letter-spacing:.01em;color:#fff;text-transform:uppercase;background:linear-gradient(90deg,#160802 0%,var(--g2) 42%,var(--g1) 78%,var(--g0) 100%);
  box-shadow:0 10px 26px rgba(0,0,0,.4),inset 0 2px 0 rgba(255,255,255,.25);text-shadow:0 2px 6px rgba(0,0,0,.45)}
.c3k{font-family:'C3Out';font-weight:600;color:#fff;text-transform:lowercase;text-shadow:0 2px 10px rgba(0,0,0,.6)}
"""


# ================================================================ new devices
def _letters(i, word, tag="L"):
    return "".join(f'<span class="c1w" style="margin:0" id="{i}_{tag}{k}">{esc(ch) if ch != " " else "&nbsp;"}</span>' for k, ch in enumerate(word))


def _band(i, top, h, xs=(150, 930), lines=True):
    """the dark translucent band with guide lines and glowing dots (stage coords)"""
    out = f'<div class="c3band" id="{i}_bd" style="top:{top}px;height:{h}px"></div>'
    if lines:
        for k, x in enumerate(xs):
            out += f'<div class="c3vl" id="{i}_vl{k}" style="left:{x}px"></div>'
            out += f'<div class="c3dot" id="{i}_d{k}a" style="left:{x}px;top:{top}px"></div><div class="c3dot" id="{i}_d{k}b" style="left:{x}px;top:{top + h}px"></div>'
    return out


def _band_anim(K, i, t, n=2):
    ft(K, f"#{i}_bd", t, {"scaleX": 0, "opacity": 0}, {"scaleX": 1, "opacity": 1, "duration": .3, "ease": "expo.out"})
    for k in range(n):
        ft(K, f"#{i}_vl{k}", t + .05, {"scaleY": 0, "opacity": 0}, {"scaleY": 1, "opacity": 1, "duration": .4, "ease": "power2.out"})
        for s_ in "ab":
            ft(K, f"#{i}_d{k}{s_}", t + .15 + k * .06, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .25, "ease": "back.out(3)"})
            ft(K, f"#{i}_d{k}{s_}", t + .4, {"opacity": 1}, {"opacity": .45, "duration": .35, "yoyo": True, "repeat": 5, "ease": "sine.inOut"})


def pill_stack(K, t, dur, items=(), at=None, y=1240, **p):
    """orange gradient pills grow from the left on the spoken words and stack downward (over the face)"""
    i = K.uid("ps"); items = list(items) or ["The first point", "The second"]
    ts = items_times(K, t, dur, len(items), at)
    gap = 116; inner = ""
    for k, txt in enumerate(items):
        inner += (f'<div class="c1a" style="left:0;right:0;top:{y + k * gap}px;text-align:center;transform:translateY(-50%)">'
                  f'<span class="c3pill" id="{i}_p{k}" style="transform-origin:0% 50%;opacity:0;font-size:{min(70, int(1500 / max(len(txt), 1)))}px">'
                  f'<span id="{i}_t{k}" style="display:inline-block">{esc(txt)}</span></span></div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "scaleX": .12, "x": -120, "filter": "blur(10px)"},
           {"opacity": 1, "scaleX": 1, "x": 0, "filter": "blur(0px)", "duration": .34, "ease": "expo.out"})
        ft(K, f"#{i}_t{k}", tk + .08, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .25, "ease": "power2.out"})
        K.sfx(tk, "pop", .18)
    K.hide_caps(t, t + dur)
    return i


def band_title(K, t, dur, text=None, y=1120, **p):
    """display words + small lowercase connector words on the guide-line band (over the face): "NINE out of TEN" """
    i = K.uid("bt")
    if not text:
        text = " ".join(clean(w["w"]).upper() if len(clean(w["w"])) > 3 else clean(w["w"]).lower() for w in K.spoken(t, dur)) or "..."
    toks = text.split(); step = min(.22, dur * .5 / max(len(toks), 1))
    ws = K.spoken(t, dur)
    times = [max(t + .02, ws[k]["s"] - .03) if k < len(ws) else t + .1 + k * step for k in range(len(toks))]
    big = sum(len(x) for x in toks if not x.islower()); fs = int(max(90, min(170, 900 / max(1, .48 * big + .3 * sum(len(x) for x in toks if x.islower())))))
    h = int(fs * 1.25)
    line = "".join((f'<span class="c1w c3k" id="{i}_w{k}" style="font-size:{int(fs * .3)}px;vertical-align:middle;margin:0 .25em">{esc(x)}</span>' if x.islower()
                    else f'<span class="c1w c3deco" id="{i}_w{k}" style="font-size:{fs}px;margin:0 .08em">{esc(x)}</span>') for k, x in enumerate(toks))
    inner = (_band(i, y - h // 2, h) + f'<div class="c1a" style="left:0;right:0;top:{y}px;transform:translateY(-50%);text-align:center;white-space:nowrap;'
             f'line-height:1">{line}</div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    _band_anim(K, i, t)
    for k, tt in enumerate(times):
        ft(K, f"#{i}_w{k}", tt, {"opacity": 0, "y": 30, "scale": .8, "filter": "blur(10px)"},
           {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .26, "ease": "back.out(1.7)"})
    K.sfx(t, "whoosh", .16); K.hide_caps(t, t + dur)
    return i


def dark_title(K, t, dur, kicker="", word=None, ring=True, **p):
    """black card, warm glow rising from the bottom, kicker words type in, the display word's letters blur in one by one"""
    i = K.uid("dt")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[-1][0] if its else "Word")
        kicker = kicker or " ".join(w for w, _, a in its if not a)
    word = word.upper(); fs = fit(word, 900, 250, .47)
    kw = kicker.split()
    inner = ((f'<div class="c1a" id="{i}_rg" style="left:640px;top:330px;width:300px;height:300px;border-radius:50%;border:34px solid rgba(255,255,255,.16);'
              f'filter:blur(9px)"></div>' if ring else "")
             + f'<div class="c1a" id="{i}_gl" style="left:-200px;right:-200px;top:1250px;height:1100px;border-radius:50%;'
               f'background:radial-gradient(closest-side,{_rgba(K.th["g0"], .55)},{_rgba(K.th["ac"], .35)} 45%,transparent)"></div>'
             + f'<div class="c1a" style="left:40px;right:40px;top:960px;transform:translateY(-50%);text-align:center">'
             + (f'<div class="c3k" style="font-size:50px;margin-bottom:6px">' + "".join(f'<span class="c1w" id="{i}_k{k}">{esc(x)}</span>' for k, x in enumerate(kw)) + '</div>' if kw else "")
             + f'<div class="c3deco" style="font-size:{fs}px;line-height:1;white-space:nowrap">{_letters(i, word)}</div></div>')
    emit(K, i, t, dur, inner)
    ws = K.spoken(t, dur); step = min(.12, dur * .3 / max(len(kw), 1))
    for k in range(len(kw)):
        blur_in(K, f"#{i}_k{k}", (ws[k]["s"] - .03) if k < len(ws) else t + .05 + k * step, .2, 10)
    ta = t + min(.6, dur * .35)
    if ws and len(ws) > len(kw):
        ta = max(t + .1, ws[len(kw)]["s"] - .04)
    for k in range(len(word)):
        ft(K, f"#{i}_L{k}", ta + k * .035, {"opacity": 0, "y": 40, "filter": "blur(14px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_gl", t, {"y": 260, "opacity": .4}, {"y": 0, "opacity": 1, "duration": max(.4, dur), "ease": "power2.out"})
    if ring:
        ft(K, f"#{i}_rg", t, {"x": 0, "y": 0, "rotation": 0}, {"x": -60, "y": 40, "rotation": 40, "duration": max(.4, dur), "ease": "none"})
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": 1.05, "duration": dur, "ease": "none"})
    K.sfx(t, "whoosh", .18); K.sfx(ta, "impact", .14)
    return i


def _face_vid(K, i, t, dur, style, n="v"):
    return (f'<video id="{i}_{n}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" '
            f'muted playsinline src="{K.face}" data-volume="0" style="position:absolute;object-fit:cover;{style}"></video>') if K.face else ""


def blur_title(K, t, dur, kicker="", word=None, **p):
    """the speaker's own footage, heavily blurred + warm, the display word types on letter by letter under a small kicker"""
    i = K.uid("bl")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[-1][0] if its else "Word")
        kicker = kicker or " ".join(w for w, _, a in its if not a)
    word = word.upper(); fs = fit(word, 900, 220, .47)
    inner = (_face_vid(K, i, t, dur, "left:-160px;top:-280px;width:1400px;height:2480px;filter:blur(34px) brightness(.62) sepia(.45) saturate(1.7)")
             + f'<div class="c1a" style="inset:0;background:linear-gradient(180deg,rgba(20,8,2,.35),rgba(20,8,2,0) 40%,{_rgba(K.th["ac"], .35)} 100%)"></div>'
             + f'<div class="c1a" style="left:40px;right:40px;top:1010px;transform:translateY(-50%);text-align:center">'
             + (f'<div class="c3k" id="{i}_k" style="font-size:40px;margin-bottom:4px">{esc(kicker)}</div>' if kicker else "")
             + f'<div class="c3deco" style="font-size:{fs}px;line-height:1;white-space:nowrap">{_letters(i, word)}</div></div>')
    emit(K, i, t, dur, inner, stage=False, z=40)
    if kicker:
        blur_in(K, f"#{i}_k", t + .05)
    ws = K.spoken(t, dur); ta = t + .25
    hit = [w for w in ws if clean(w["w"]).upper() == word.split()[0]]
    if hit:
        ta = max(t + .1, hit[0]["s"] - .04)
    for k in range(len(word)):
        st(K, f"#{i}_L{k}", t, {"opacity": 0})
        ft(K, f"#{i}_L{k}", ta + k * .045, {"opacity": 0, "scale": 1.5}, {"opacity": 1, "scale": 1, "duration": .12, "ease": "power2.out"})
    ft(K, f"#{i}_v", t, {"scale": 1.08}, {"scale": 1.0, "duration": dur, "ease": "none"})
    K.sfx(ta, "type", .2)
    return i


def camera_ui(K, t, dur, kicker="", word=None, sub=None, shutter=None, **p):
    """a phone camera screen: blurred footage outside, the speaker sharp inside an orange-rimmed frame, top bar, Video|Photo toggle,
    shutter (clicks at `shutter` or near the end), a title + sub pill on the picture"""
    i = K.uid("cu")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), "")
        kicker = kicker or " ".join(w for w, _, a in its[:max(0, [a for _, _, a in its].index(True) if any(a for _, _, a in its) else 0)])
    word = (word or "").upper(); fs = fit(word, 820, 170, .47) if word else 100
    fx, fy, fw, fh = 72, 137, 936, 1588
    ico = 'stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round"'
    inner = (_face_vid(K, i, t, dur, "left:-160px;top:-280px;width:1400px;height:2480px;filter:blur(30px) brightness(.55) sepia(.4) saturate(1.6)", "vb")
             + f'<div class="c1a" id="{i}_f" style="left:{fx}px;top:{fy}px;width:{fw}px;height:{fh}px;border-radius:44px;overflow:hidden;'
               f'border:4px solid {_rgba(K.th["ac"], .9)};box-shadow:0 30px 70px rgba(0,0,0,.55),0 0 40px {_rgba(K.th["ac"], .35)}">'
             + _face_vid(K, i, t, dur, f"left:-{fx}px;top:-{fy}px;width:1080px;height:1920px;filter:{K.th.get('grade', 'none')}", "vf")
             + f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35),transparent 18%,transparent 62%,rgba(0,0,0,.45))"></div>'
             + f'<svg style="position:absolute;left:44px;top:46px" width="44" height="44"><path d="M8 8 L36 36 M36 8 L8 36" {ico}/></svg>'
             + f'<div style="position:absolute;left:0;right:0;top:40px;text-align:center"><span style="display:inline-block;background:rgba(10,10,10,.72);'
               f'color:#fff;border-radius:999px;padding:12px 34px;font:600 36px C1Inter">Add sound</span></div>'
             + f'<svg style="position:absolute;right:46px;top:46px" width="48" height="48" viewBox="0 0 48 48"><path d="M38 20 A15 15 0 1 0 39 30" {ico}/>'
               f'<path d="M30 18 L39 20 L40 11" {ico}/></svg>'
             + f'<div style="position:absolute;left:0;right:0;top:{int(fh * .52)}px;text-align:center">'
             + (f'<div class="c3k" id="{i}_k" style="font-size:52px">{esc(kicker)}</div>' if kicker else "")
             + (f'<div class="c3deco" style="font-size:{fs}px;line-height:1;white-space:nowrap">{_letters(i, word)}</div>' if word else "")
             + (f'<div id="{i}_sb" style="display:inline-block;margin-top:14px;background:{_rgba(K.th["g0"], .85)};color:#fff;border-radius:999px;'
                f'padding:8px 30px 10px;font:600 40px C3Out;text-shadow:0 1px 4px rgba(0,0,0,.3)">{esc(sub)}</div>' if sub else "")
             + '</div>'
             + f'<div style="position:absolute;left:0;right:0;bottom:250px;text-align:center;font:600 36px C1Inter;color:#fff">Video &nbsp;'
               f'<span style="background:#fff;color:#111;border-radius:999px;padding:6px 22px">Photo</span></div>'
             + f'<div id="{i}_sh" style="position:absolute;left:{fw // 2 - 75}px;bottom:70px;width:150px;height:150px;border-radius:50%;border:8px solid #fff;'
               f'background:rgba(255,255,255,.88);box-shadow:0 0 30px rgba(255,255,255,.55)"></div>'
             + f'<div id="{i}_fl" style="position:absolute;inset:0;background:#fff;opacity:0"></div></div>')
    emit(K, i, t, dur, inner, stage=False, z=40)
    ft(K, f"#{i}_f", t, {"scale": 1.12, "opacity": 0, "filter": "blur(16px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    ws = K.spoken(t, dur)
    if kicker:
        blur_in(K, f"#{i}_k", t + .2)
    if word:
        hit = [w for w in ws if clean(w["w"]).upper() == word.split()[0]]
        ta = max(t + .3, hit[0]["s"] - .04) if hit else t + .45
        for k in range(len(word)):
            ft(K, f"#{i}_L{k}", ta + k * .03, {"opacity": 0, "y": 30, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .26, "ease": "power3.out"})
        K.sfx(ta, "pop", .2)
    if sub:
        ft(K, f"#{i}_sb", t + min(dur * .55, 1.0), {"opacity": 0, "scale": .6}, {"opacity": 1, "scale": 1, "duration": .25, "ease": "back.out(2)"})
    tsh = K.when(shutter, t + dur - .45) if shutter is not None else t + dur - .45
    if tsh > t + .5:
        ft(K, f"#{i}_sh", tsh, {"scale": 1}, {"scale": .8, "duration": .08, "yoyo": True, "repeat": 1})
        ft(K, f"#{i}_fl", tsh + .05, {"opacity": .85}, {"opacity": 0, "duration": .3})
        K.sfx(tsh, "pop", .22)
    K.sfx(t, "whoosh", .18)
    return i


# ================================================================ transitions: full screen (inside the card in showcase)
def _fx_layer(K, T, d, inner, z=90):
    i = K.uid("tx")
    if showcase(K):
        x, y, w, h, s = LAY.box()
        K.els.append(f'<div id="{i}" class="clip c3fx" data-start="{T:.3f}" data-duration="{d:.3f}" data-track-index="{K.track()}" style="z-index:{z};{tvars(K.th)}">{inner}</div>')
    else:
        K.els.append(f'<div id="{i}" class="clip" data-start="{T:.3f}" data-duration="{d:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:{z};{tvars(K.th)}">{inner}</div>')
    return i


def t_flash(K, T, **_):
    i = _fx_layer(K, T - .03, .3, '<div style="position:absolute;inset:0;background:#fff"></div>')
    ft(K, f"#{i}", T - .03, {"opacity": 1}, {"opacity": 0, "duration": .3, "ease": "power2.out"})
    K.sfx(T - .05, "whoosh", .16); K.mark(T)


def t_leak(K, T, **_):
    c = K.th["ac"]; c2 = K.th.get("g0", K.th["ac2"])
    i = _fx_layer(K, T - .2, .45, f'<div id="__I_b" style="position:absolute;left:-150%;top:-20%;width:140%;height:140%;border-radius:50%;'
                                f'background:radial-gradient(circle,{c2} 0%,{_rgba(c, .85)} 35%,{_rgba(c, 0)} 70%);filter:blur(20px);mix-blend-mode:screen"></div>')
    K.els[-1] = K.els[-1].replace("__I", i)
    ft(K, f"#{i}_b", T - .2, {"xPercent": 0, "opacity": .2}, {"xPercent": 190, "opacity": 1, "duration": .45, "ease": "power2.inOut"})
    K.sfx(T - .18, "whoosh", .2); K.mark(T - .2); K.mark(T)


def t_blur(K, T, out_sel=None, in_sel=None, **_):
    out_sel = out_sel if T > .2 else None                       # a tween before 0 would stick
    if out_sel:
        ft(K, out_sel, T - .16, {"filter": "blur(0px) brightness(1)"},             # explicit start: a tween from "none" starts black
           {"filter": "blur(22px) brightness(1.25)", "duration": .16, "ease": "power1.in", "immediateRender": False})
        st(K, out_sel, T + .01, {"filter": "blur(0px) brightness(1)"})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(26px) brightness(1.25)"}, {"filter": "blur(0px) brightness(1)", "duration": .26, "ease": "power2.out", "immediateRender": False})
    K.sfx(T - .1, "whoosh", .15); K.mark(T)


def t_dip(K, T, **_):
    i = _fx_layer(K, T - .12, .3, '<div style="position:absolute;inset:0;background:#000"></div>')
    ft(K, f"#{i}", T - .12, {"opacity": 0}, {"opacity": 1, "duration": .12, "ease": "power1.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .18, "ease": "power1.out"})
    K.sfx(T - .1, "whoosh", .14); K.mark(T)


def t_flashblur(K, T, out_sel=None, in_sel=None, **_):
    t_blur(K, T, out_sel, in_sel); t_flash(K, T)


TRANSITIONS = {"flash": t_flash, "leak": t_leak, "blur": t_blur, "dip": t_dip, "flashblur": t_flashblur,
               "push": t_leak, "blob": t_leak, "diag": t_flash, "glitch": t_flashblur}

DEVICES = dict(_C1.DEVICES)
DEVICES.pop("face_card", None)                                  # the speaker is already in a card
for _k in list(DEVICES):
    DEVICES[_k] = globals()[DEVICES[_k].__name__]               # the re-bound versions (draw into the card)
DEVICES.update({"pill_stack": pill_stack, "band_title": band_title, "dark_title": dark_title, "blur_title": blur_title, "camera_ui": camera_ui})
OVER_ONLY = set(_C1.OVER_ONLY) | {"pill_stack", "band_title"}


# facecam reads C1.CSS after creating the Kit: the Kit writes the layout + theme vars (#root gets --grade etc.) into CSS
def _root_vars_css(th):
    return f"#root{{{tvars(th)};--grade:{th.get('grade', 'none')}}}"


def layout_css_for(K):
    return layout_css() if showcase(K) else ""


_STYLE_CSS = CSS


class Kit(_C1.Kit):
    def __init__(self, hf, th="ember", words=None, sfx=None, face=None, emph=None, track0=100):
        super().__init__(hf, theme(th), words, sfx, face, emph, track0)
        globals()["CSS"] = globals()["_STYLE_CSS"] + layout_css_for(self) + _root_vars_css(self.th)

    def hide_caps(self, a, b):                                  # +1 ms: wins over a full-screen beat's "captions back on" at the same time
        self.caps_off.append((a + .001, b))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
