# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 2 = CLEAN CARD - the calm, Apple-keynote-like product edit (research/clippers/clipper2/BREAKDOWN.md): an off-white page,
tiny black words typing in, a white sheet rising, a grey placeholder card with a camera glyph that lights up into a profile card
(photo, title, avatar + handle, "+ More info" pill) under a soft teal bloom, more cards fanning out in 3D, the front card flying
away and the camera zooming INTO the next card until it is the full-screen footage: teal-graded speaker, giant white words sliding
across in perspective, a glowing emblem rippling onto the chest, then a dark glossy app icon tumbling onto white with
"Create this [pill] Name" assembling letter by letter. Soft motion-blur whips, no neon, no glow captions.
Our own shapes, icon and words - never the reference's brands, logos, faces or copy.
DEFAULT = the speaker PLAIN full frame 1080x1920 with the teal grade, captions, devices and whips. The reference's card / portfolio
framing (the white sheet settling into a placeholder card, profile cards with avatar + @handle + "More info") is an OPT-IN only:
"show": {"layout": "showcase"}.

facecam.json: "style": "clipper2", "theme": "frost" | "mono" | "sand", "behind": false (or true: the giant marquee words then pass
behind the speaker - person matte), "caption": {"y": 1180, "words": 3}, "show": {"layout": "full" (default) | "showcase"}
Captions: Inter Tight 600 white lead words, the accent word in a dark rounded pill (the "inside" pill of the reference), word by word.
Face: teal grade (soft-light colour layer + slight desaturation) - the "card" look of the reference.

Devices (new; every clipper1 device also works, restyled white / teal):
  typed_line   text ("is this clean?"), sheet (showcase only by default)   words type in one by one on the white page (full);
                                                          showcase / sheet true: a white sheet then rises into a grey placeholder card
  profile_card title, handle, cards [{title, src: face|bw|<image>|#color}], zoom (true), more ("More info")
                                                          placeholder -> lights up into a profile card, the other cards fan out in
                                                          3D, the front one flies off, the camera dives into the last card (full;
                                                          ends on full-bleed footage, give it "out": "cut"); the avatar + handle +
                                                          "More info" pill only in showcase (or chrome: true)
  marquee      text, y (980), behind (false)              giant white words in perspective slide right -> left across the speaker (over)
  emblem       glyph spark|star|bolt|play|heart|<letter>, x, y (1180), size   a glowing white emblem ripples onto the chest:
                                                          displacement wave settles, ripple lines fan out at the sides (over)
  app_icon     kicker ("Create this"), pill ("with"), name, glyph   a dark glossy squircle tumbles in from the corner, the kicker
                                                          blurs in, the pill tumbles in, the name letters assemble (full)
Transitions: whip (motion blur through white) · zoom (punch-in blur) · flash · blur; AUTO names push/blob/diag/glitch map to them.

  python -m studio.clipper2 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, random

from studio import clipper1 as _C1
from studio import clipper3 as _C3
from studio.clipper1 import *                                  # noqa: F401,F403
from studio.clipper import esc

_C3._adopt(globals(), _C1)
_base_captions = captions_html          # noqa: F405
_base_tvars = tvars                     # noqa: F405

FACES = _C1.FACES + [("C2IT", "InterTight-600.ttf", "600"), ("C2ITX", "InterTight-800.ttf", "800"), ("C2IT4", "InterTight-400.ttf", "400")]

_F = dict(_C1.THEMES["cyan"], dark=False, tx="#111111", mu="#7A7A7A", lf="C2IT", lw=600, af="C2ITX", aw=800, nf="C2ITX", on="#FFFFFF",
          pill="#111111", bg0="#FAFAF8", bg1="#EFEFEC")
THEMES = {
    "frost": dict(_F, name="Clean card frost (off-white page, teal-graded footage)", ac="#2A9BA6", ac2="#BFE9EC", tint="#0E6F7A",
                  grade="saturate(.82) contrast(1.1) brightness(.96)"),
    "mono": dict(_F, name="Clean card mono (white page, black & white footage)", ac="#111111", ac2="#D9D9D9", tint="#3A3A3A",
                 grade="grayscale(1) contrast(1.15)"),
    "sand": dict(_F, name="Clean card sand (warm white page, amber-graded footage)", ac="#C98A3A", ac2="#F3DDBE", tint="#8A5A1E",
                 grade="saturate(.9) contrast(1.08) sepia(.15)"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "frost", THEMES["frost"]), id=t or "frost")


def tvars(th):
    return _base_tvars(th) + f";--tint:{th.get('tint', th['ac'])};--grade:{th.get('grade', 'none')}"


def showcase(K):
    """the reference's card / portfolio framing is OPT-IN: facecam.json "show": {"layout": "showcase"}"""
    return (_C3._cfg(K).get("layout") or K.th.get("layout", "full")) == "showcase"


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=4, cls="", place=None):
    if K.hf and total and not getattr(K, "_chrome", False):
        K._chrome = True                                         # the teal grade over the face (under captions + devices)
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:3;'
                     f'pointer-events:none;{tvars(K.th)}"><div style="position:absolute;inset:0;background:var(--tint);mix-blend-mode:soft-light;opacity:.6"></div>'
                     f'<div style="position:absolute;inset:0;background:var(--tint);mix-blend-mode:color;opacity:.1"></div>'
                     f'<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 45%,transparent 60%,rgba(0,20,25,.3))"></div></div>')
    return _base_captions(K, words, emph, y, breaks, total, n, "c2cap " + cls, place)


CSS = _C1.CSS + """
#facev{filter:var(--grade)}
.c1scan{display:none}
.c1blob{display:none}
.c1bg{background:radial-gradient(120% 75% at 50% 40%,var(--bg0) 0%,var(--bg1) 100%)!important}
.c2cap .c1l{font-family:'C2IT';font-weight:600;font-size:56px;color:#fff;text-shadow:0 2px 14px rgba(0,0,0,.45)}
.c2cap .c1b{display:table;margin:8px auto 0;font-family:'C2ITX'!important;font-weight:800!important;font-size:70px!important;color:#fff;
  background:rgba(14,14,14,.9);border-radius:24px;padding:2px 28px 10px;text-shadow:none;letter-spacing:-.01em;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.c2k{font-family:'C2IT';font-weight:600;color:#111}
.c2card{position:absolute;border-radius:58px;overflow:hidden;background:#EDEBE7;box-shadow:0 40px 80px rgba(20,40,45,.22),0 6px 18px rgba(0,0,0,.12)}
.c2more{position:absolute;right:34px;bottom:34px;background:#fff;color:#111;border-radius:999px;padding:12px 28px;font:700 30px 'C2IT';
  box-shadow:0 6px 16px rgba(0,0,0,.15)}
.c2pill{display:inline-block;background:#141414;color:#fff;border-radius:26px;padding:4px 26px 12px;font-family:'C2IT';font-weight:600}
"""
_STYLE_CSS = CSS


class Kit(_C1.Kit):
    def __init__(self, hf, th="frost", words=None, sfx=None, face=None, emph=None, track0=100):
        super().__init__(hf, theme(th), words, sfx, face, emph, track0)
        globals()["CSS"] = _STYLE_CSS + f"#root{{{tvars(self.th)}}}"

    def hide_caps(self, a, b):                                  # +1 ms: wins over a full-screen beat's "captions back on" at the same time
        self.caps_off.append((a + .001, b))


# ================================================================ helpers
CAM = ('<svg width="{s}" height="{s}" viewBox="0 0 64 64"><path d="M10 22 Q10 18 14 18 H22 L26 12 H38 L42 18 H50 Q54 18 54 22 V46 Q54 50 50 50 H14 '
       'Q10 50 10 46Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/><circle cx="32" cy="34" r="9" fill="none" stroke="{c}" '
       'stroke-width="4.5"/></svg>')


def _glyph(g, size=200, color="#fff"):
    paths = {"spark": "M50 6 C54 38 62 46 94 50 C62 54 54 62 50 94 C46 62 38 54 6 50 C38 46 46 38 50 6Z",
             "star": "M50 6 L61 38 L95 38 L67 58 L78 92 L50 71 L22 92 L33 58 L5 38 L39 38Z",
             "bolt": "M58 4 L20 56 H46 L38 96 L80 40 H54Z",
             "play": "M28 14 L84 50 L28 86Z",
             "heart": "M50 88 C14 64 6 42 18 26 C30 12 44 18 50 30 C56 18 70 12 82 26 C94 42 86 64 50 88Z"}
    if g in paths:
        return f'<svg width="{size}" height="{size}" viewBox="0 0 100 100"><path d="{paths[g]}" fill="{color}"/></svg>'
    return f'<div style="font:800 {int(size * .8)}px C2ITX;color:{color};line-height:1">{esc(str(g)[:2])}</div>'


def _src(K, i, t, dur, src, n, color="#C9D6D8"):
    """card content: face (colour graded) / bw (the speaker in black & white) / an image / a colour"""
    if src in ("face", "bw") and K.face:
        f = "grayscale(1) contrast(1.1) brightness(.92)" if src == "bw" else K.th.get("grade", "none")
        tint = ('' if src == "bw" else '<div style="position:absolute;inset:0;background:var(--tint);mix-blend-mode:soft-light;opacity:.85"></div>')
        return (f'<video id="{i}_v{n}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" '
                f'muted playsinline src="{K.face}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:{f}"></video>{tint}')
    if src and os.path.exists(str(src)):
        return f'<img src="{K.media(src)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">'
    c = src if isinstance(src, str) and src.startswith("#") else color
    return f'<div style="position:absolute;inset:0;background:linear-gradient(160deg,{c},{_rgba(c, .6)})"></div>'


# ================================================================ devices
def typed_line(K, t, dur, text=None, sheet=None, **p):
    """tiny words type in one by one on the page, then a white sheet rises into a grey placeholder card with a camera glyph"""
    i = K.uid("tl")
    if sheet is None:
        sheet = showcase(K)
    fsz = 58 if sheet else 92                                     # full frame without the sheet: the line is the picture
    its = words_for(K, t, dur, text) if text else [(w, tt, False) for w, tt, _ in words_for(K, t, dur)]
    line = "".join(f'<span class="c1w" id="{i}_w{k}" style="margin:0 .12em">{esc(w)}</span>' for k, (w, _, _) in enumerate(its))
    ts = t + max(.5, dur * .5)
    inner = (f'<div class="c1a" id="{i}_l" style="left:0;right:0;top:900px;text-align:center"><span class="c2k" style="font-size:{fsz}px">{line}</span></div>'
             + (f'<div class="c1a" id="{i}_sh" style="left:60px;width:960px;top:1100px;height:1500px;border-radius:70px;background:#fff;'
                f'box-shadow:0 -20px 70px rgba(0,0,0,.08)"><div id="{i}_cm" style="position:absolute;left:0;right:0;top:330px;text-align:center;opacity:0">'
                f'{CAM.format(s=150, c="#fff")}</div></div>' if sheet else ""))
    emit(K, i, t, dur, inner)
    for k, (w, tt, a) in enumerate(its):
        ft(K, f"#{i}_w{k}", tt, {"opacity": 0, "y": 18, "filter": "blur(8px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .2, "ease": "power2.out"})
        K.sfx(tt, "type", .1)
    ft(K, f"#{i}_l", t, {"y": 30}, {"y": -10, "duration": dur, "ease": "none"})
    if sheet:
        ft(K, f"#{i}_sh", ts, {"y": 900}, {"y": 0, "duration": .45, "ease": "power3.out"})
        to(K, f"#{i}_l", ts, {"y": -560, "scale": .8, "duration": .45, "ease": "power3.out"})
        to(K, f"#{i}_sh", ts + .45, {"left": 250, "width": 580, "top": 560, "height": 820, "borderRadius": 60, "background": "#EDEBE7",
                                    "duration": .4, "ease": "power3.inOut"})
        to(K, f"#{i}_l", ts + .45, {"opacity": 0, "duration": .25})
        to(K, f"#{i}_cm", ts + .7, {"opacity": 1, "top": 330, "duration": .2})
        K.sfx(ts, "whoosh", .16)
    return i


def profile_card(K, t, dur, title="Your channel", handle="@you", cards=None, zoom=True, more="More info", chrome=None, **p):
    """placeholder card lights up into a profile card, other cards fan out in 3D, the front one flies off, the camera dives into the last one"""
    i = K.uid("pf")
    cards = cards or [{"title": title, "src": "bw"}, {"title": title, "src": "face"}, {"title": "", "src": "#D8CFC0"}]
    cw, chh = 560, 760; x0, y0 = 540 - cw // 2, 960 - chh // 2
    if chrome is None:
        chrome = showcase(K)
    av = "" if not chrome else (f'<div style="position:absolute;left:30px;bottom:30px;display:flex;align-items:center;gap:14px;color:#fff;font:600 24px C2IT">'
          f'<i style="width:58px;height:58px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#9fdde2,#1c5e66);display:inline-block;'
          f'border:2px solid rgba(255,255,255,.7)"></i><span>{esc(handle)}<br><span style="opacity:.6;font-size:20px">just now</span></span></div>'
          f'<div class="c2more">+ {esc(more)}</div>')
    fan = [(170, -8, 14), (300, 6, 26)]                           # x offset, rotation, rotateY of the back cards
    inner = (f'<div class="c1a" id="{i}_gl" style="left:120px;top:{y0 + 200}px;width:840px;height:700px;border-radius:50%;'
             f'background:radial-gradient(closest-side,{_rgba(K.th["ac"], .55)},transparent);filter:blur(40px);opacity:0"></div>'
             f'<div class="c1a" style="left:0;top:0;width:1080px;height:1920px;perspective:2200px">')
    order = list(range(len(cards)))[::-1]
    for k in order:
        c = cards[k]
        inner += (f'<div class="c2card" id="{i}_k{k}" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;z-index:{10 - k};'
                  f'{"" if k == 0 else "opacity:0;"}">' + _src(K, i, t, dur, c.get("src"), k)
                  + '<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25),transparent 22%,transparent 70%,rgba(0,0,0,.4))"></div>'
                  + (f'<div style="position:absolute;left:0;right:0;top:34px;text-align:center;font:600 34px C2IT;color:#fff">{esc(c.get("title", ""))}</div>'
                     if c.get("title") else "") + av + '</div>')
    inner += (f'</div><div class="c1a" id="{i}_ph" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;border-radius:58px;background:#EDEBE7;'
              f'z-index:20;box-shadow:0 40px 80px rgba(20,40,45,.18)"><div style="position:absolute;left:0;right:0;top:{chh // 2 - 75}px;text-align:center">'
              f'{CAM.format(s=150, c="#fff")}</div></div>')
    emit(K, i, t, dur, inner)
    t1 = t + min(.35, dur * .15)                                  # placeholder lights up
    ft(K, f"#{i}_ph", t, {"scale": .9, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .25, "ease": "power2.out"})
    ft(K, f"#{i}_ph", t1, {"filter": "brightness(1)"}, {"filter": "brightness(1.35) blur(6px)", "opacity": 0, "duration": .22, "ease": "power2.in"})
    ft(K, f"#{i}_gl", t1, {"opacity": 0}, {"opacity": 1, "duration": .5})
    K.sfx(t1, "pop", .2)
    n = len(cards); t2 = t + dur * .32                            # fan out
    for k in range(1, n):
        fx, rot, ry = fan[min(k - 1, len(fan) - 1)]
        ft(K, f"#{i}_k{k}", t2 + (k - 1) * .08, {"opacity": 0, "x": 0, "rotation": 0, "rotationY": 0},
           {"opacity": 1, "x": fx, "y": -30 * k, "rotation": rot, "rotationY": -ry, "scale": .92, "duration": .45, "ease": "power3.out"})
    to(K, f"#{i}_k0", t2, {"x": -150, "y": 60, "rotation": -12, "rotationY": 22, "duration": .45, "ease": "power3.out"})
    K.sfx(t2, "whoosh", .16)
    t3 = t + dur * .58                                            # the front card flies off, the next comes to the front
    to(K, f"#{i}_k0", t3, {"x": -900, "y": 900, "rotation": -30, "duration": .45, "ease": "power3.in"})
    if n > 2:
        to(K, f"#{i}_k2", t3, {"x": 700, "y": -800, "rotation": 25, "duration": .45, "ease": "power3.in"})
    if n > 1:
        to(K, f"#{i}_k1", t3 + .1, {"x": 0, "y": 0, "rotation": 0, "rotationY": 0, "scale": 1, "duration": .45, "ease": "power3.inOut"})
        K.sfx(t3, "whoosh", .18)
        if zoom and dur > 1.4:
            tz = t + dur - .32
            to(K, f"#{i}_k1", tz, {"scale": 1920 / chh * 1.02, "borderRadius": 0, "duration": .32, "ease": "expo.in"})
            to(K, f"#{i}_gl", tz, {"opacity": 0, "duration": .2})
            K.sfx(tz, "whoosh", .2)
    return i


def marquee(K, t, dur, text=None, y=980, behind=False, **p):
    """giant white words in perspective slide right -> left across the speaker"""
    i = K.uid("mq")
    if not text:
        text = " ".join(clean(w["w"]) for w in K.spoken(t, dur)) or "..."
    fs = int(p.get("size", 230))
    inner = (f'<div class="c1a" style="left:0;top:{y - fs // 2 - 40}px;width:1080px;height:{fs + 80}px;perspective:900px">'
             f'<div id="{i}_m" style="position:absolute;left:0;top:40px;white-space:nowrap;font:800 {fs}px C2ITX;color:#fff;letter-spacing:-.03em;'
             f'line-height:1;transform:rotateY(-24deg);transform-origin:0 50%;text-shadow:0 10px 40px rgba(0,0,0,.35)">{esc(text)}</div></div>')
    emit(K, i, t, dur, inner, z=4 if behind else 30, stage=False)
    wpx = len(text) * fs * .56
    ft(K, f"#{i}_m", t, {"x": 1100, "filter": "blur(10px)"}, {"x": 1100 - min(wpx + 300, 1100 + wpx * .55), "filter": "blur(0px)", "duration": dur, "ease": "power1.out"})
    K.sfx(t, "whoosh", .2); K.hide_caps(t, t + dur)
    return i


def emblem(K, t, dur, glyph="spark", x=540, y=1180, size=230, **p):
    """a glowing white emblem ripples onto the chest (displacement wave settles), ripple lines fan out at the sides"""
    i = K.uid("em")
    lines = ""
    for side in (-1, 1):
        for k in range(4):
            dx = side * (size * .7 + k * 46)
            lines += (f'<svg class="c1a" id="{i}_r{side}{k}" style="left:{x + dx - 20:.0f}px;top:{y - 170}px;opacity:0" width="40" height="340" viewBox="0 0 40 340">'
                      f'<path d="M20 0 C 36 40, 4 80, 20 120 S 36 200, 20 240 S 4 300, 20 340" fill="none" stroke="rgba(255,255,255,.7)" stroke-width="3"/></svg>')
    inner = (f'<svg width="0" height="0" style="position:absolute"><filter id="{i}_df" x="-30%" y="-30%" width="160%" height="160%">'
             f'<feTurbulence id="{i}_tb" type="fractalNoise" baseFrequency="0.012 0.06" numOctaves="2" seed="3"/>'
             f'<feDisplacementMap id="{i}_dm" in="SourceGraphic" scale="90" xChannelSelector="R" yChannelSelector="G"/></filter></svg>'
             + lines + f'<div class="c1a" id="{i}_g" style="left:{x - size // 2}px;top:{y - size // 2}px;width:{size}px;height:{size}px;'
             f'filter:url(#{i}_df) drop-shadow(0 0 30px rgba(255,255,255,.85)) drop-shadow(0 0 70px {_rgba(K.th["ac2"], .8)})">{_glyph(glyph, size)}</div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_g", t, {"opacity": 0, "scale": 1.25}, {"opacity": 1, "scale": 1, "duration": .35, "ease": "power2.out"})
    ft(K, f"#{i}_dm", t, {"attr": {"scale": 140}}, {"attr": {"scale": 0}, "duration": min(1.0, dur * .6), "ease": "power2.out"})
    ft(K, f"#{i}_tb", t, {"attr": {"baseFrequency": "0.012 0.06"}}, {"attr": {"baseFrequency": "0.004 0.02"}, "duration": min(1.0, dur * .6)})
    for side in (-1, 1):
        for k in range(4):
            ft(K, f"#{i}_r{side}{k}", t + .05 + k * .06, {"opacity": 0, "x": 0}, {"opacity": .9 - k * .18, "x": side * 30, "duration": .3, "ease": "power2.out"})
            to(K, f"#{i}_r{side}{k}", t + min(.9, dur * .6) + k * .05, {"opacity": 0, "x": side * 80, "duration": .35})
    ft(K, f"#{i}_g", t + .4, {"filter": f"url(#{i}_df) drop-shadow(0 0 30px rgba(255,255,255,.85)) drop-shadow(0 0 70px {_rgba(K.th['ac2'], .8)})"},
       {"y": -10, "duration": .9, "yoyo": True, "repeat": max(1, int(dur / .9)), "ease": "sine.inOut"})
    K.sfx(t, "impact", .14); K.sfx(t + .05, "whoosh", .14)
    return i


def app_icon(K, t, dur, kicker="Create this", pill="with", name="Your App", glyph="spark", **p):
    """a dark glossy squircle tumbles in from the corner; the kicker blurs in, the pill tumbles in, the name letters assemble"""
    i = K.uid("ai"); s = 330
    icon = (f'<div id="{i}_ic" style="position:absolute;left:{540 - s // 2}px;top:1040px;width:{s}px;height:{s}px;border-radius:{int(s * .26)}px;'
            f'background:linear-gradient(155deg,#3A2226 0%,#140A0C 55%,#050203 100%);box-shadow:0 50px 70px rgba(30,10,12,.45),0 12px 24px rgba(0,0,0,.3),'
            f'inset 0 2px 0 rgba(255,255,255,.18),inset 0 -12px 30px rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center">'
            f'<div style="opacity:.55;filter:drop-shadow(0 2px 0 rgba(255,255,255,.25))">{_glyph(glyph, int(s * .5), "#2E1C1F")}</div>'
            f'<div style="position:absolute;inset:0;border-radius:inherit;background:linear-gradient(160deg,rgba(255,255,255,.16),transparent 40%)"></div></div>')
    fs = fit(name, 640, 110, .55)
    inner = (f'<div class="c1a" style="left:0;top:0;width:1080px;height:1920px;perspective:1600px">{icon}</div>'
             f'<div class="c1a" style="left:0;right:0;top:700px;text-align:center"><div class="c2k" id="{i}_k" style="font-size:76px;color:#6E6E6E">{esc(kicker)}</div>'
             f'<div style="margin-top:6px;white-space:nowrap"><span class="c2pill" id="{i}_p" style="font-size:{int(fs * .8)}px;vertical-align:middle">{esc(pill)}</span>'
             f'<span class="c2k" style="font-size:{fs}px;font-family:C2ITX;font-weight:800;margin-left:14px;vertical-align:middle">{_C3._letters(i, name)}</span></div></div>')
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_ic", t, {"x": 420, "y": -900, "rotation": 50, "rotationX": 40, "scale": .35, "filter": "blur(8px)"},
       {"x": 0, "y": 0, "rotation": 0, "rotationX": 0, "scale": 1, "filter": "blur(0px)", "duration": .5, "ease": "power3.out"})
    ft(K, f"#{i}_ic", t + .48, {"rotation": 0}, {"rotation": -4, "duration": .14, "yoyo": True, "repeat": 1})
    K.sfx(t + .5, "impact", .14)
    tk = t + min(.3, dur * .2)
    blur_in(K, f"#{i}_k", tk, .25, 20)
    tp = tk + .2
    ft(K, f"#{i}_p", tp, {"x": -300, "y": -200, "rotation": -60, "opacity": 0}, {"x": 0, "y": 0, "rotation": 0, "opacity": 1, "duration": .45, "ease": "back.out(1.4)"})
    K.sfx(tp, "pop", .2)
    for k in range(len(name)):
        ft(K, f"#{i}_L{k}", tp + .2 + k * .035, {"opacity": 0, "filter": "blur(12px)", "y": 20}, {"opacity": 1, "filter": "blur(0px)", "y": 0, "duration": .3, "ease": "power2.out"})
    if dur > 2.2:
        to(K, f"#{i}_c", t + dur - .4, {"scale": .86, "opacity": .0, "filter": "blur(10px)", "duration": .4, "ease": "power2.in"})
    return i


# ================================================================ transitions
def _fx(K, T, d, inner, z=90):
    i = K.uid("tx")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T:.3f}" data-duration="{d:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:{z};pointer-events:none">{inner}</div>')
    return i


def t_whip(K, T, out_sel=None, in_sel=None, **_):
    """motion blur through soft white"""
    out_sel = out_sel if T > .2 else None                       # a tween before 0 would stick
    if out_sel:
        to(K, out_sel, T - .16, {"x": -200, "filter": "blur(26px)", "duration": .16, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"x": 0, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"x": 260, "filter": "blur(26px)"}, {"x": 0, "filter": "blur(0px)", "duration": .28, "ease": "expo.out", "immediateRender": False})
    i = _fx(K, T - .14, .32, '<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,0),#fff 45%,rgba(255,255,255,0))"></div>')
    ft(K, f"#{i}", T - .14, {"opacity": 0}, {"opacity": .85, "duration": .14, "ease": "power1.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .18})
    K.sfx(T - .14, "whoosh", .2); K.mark(T - .14); K.mark(T)


def t_zoom(K, T, out_sel=None, in_sel=None, **_):
    out_sel = out_sel if T > .2 else None                       # a tween before 0 would stick
    if out_sel:
        to(K, out_sel, T - .15, {"scale": 1.25, "filter": "blur(18px)", "duration": .15, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"scale": 1, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"scale": .82, "filter": "blur(20px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .12, "whoosh", .18); K.mark(T)


def t_flash(K, T, **_):
    i = _fx(K, T, .3, '<div style="position:absolute;inset:0;background:#fff"></div>')
    ft(K, f"#{i}", T, {"opacity": .95}, {"opacity": 0, "duration": .3, "ease": "power2.out"})
    K.sfx(T - .05, "whoosh", .16); K.mark(T)


def t_blur(K, T, out_sel=None, in_sel=None, **_):
    return _C1.t_blur(K, T, out_sel if T > .2 else None, in_sel)


TRANSITIONS = {"whip": t_whip, "zoom": t_zoom, "flash": t_flash, "blur": t_blur,
               "push": t_whip, "blob": t_zoom, "diag": t_whip, "glitch": t_zoom}

DEVICES = {k: globals()[f.__name__] for k, f in _C1.DEVICES.items()}
DEVICES.update({"typed_line": typed_line, "profile_card": profile_card, "marquee": marquee, "emblem": emblem, "app_icon": app_icon})
OVER_ONLY = set(_C1.OVER_ONLY) | {"marquee", "emblem"}


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
