# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 4 = SHOWCASE NOIR - a warm-graded talking-head edit with yellow glow (research/clippers/clipper4/BREAKDOWN.md). DEFAULT = the
speaker PLAIN full frame 1080x1920: warm-graded speaker, wide heavy uppercase captions (white lead line + one yellow glowing word),
yellow-rimmed glass pills stacking on the words, falling bills, a glass row of app icons a cursor clicks, floating post tiles with view
counts, and a grey "arc stage" (thick white swoosh drawing itself, a star badge dropping in, "[ bracket ]" text opening, a drawn 3D prop
landing on the arc, a barcode) - white flash / bokeh transitions, all full screen.
The reference's portfolio framing is an OPT-IN only ("show": {"layout": "showcase"}): the whole screen a blurred black & white copy of
the speaker, a small B&W "Raw" card with a profile card under it, the big glass-rimmed "Edited" card (label pills on the top edges),
the member's handle in grey under the cards - every device then draws inside the edited card.
Our own shapes, icons and words - never the reference's handle, profile, logos or copy.

Built on the clipper3 engine (full frame by default; in showcase every device draws into the edited card; see studio/clipper3.py).
facecam.json: "style": "clipper4", "theme": "gold" | "ice" | "rose", "behind": false,
  "show": {"layout": "full" (default) | "showcase", "left": "Raw", "right": "Edited", "handle": "@yourname", "name": "yourname",
           "stats": ["24", "18.4K", "312"], "bio": ["Creator", "I turn ideas into videos"]}
           (no "show" = plain full frame; left / right / handle / name / stats / bio only act with layout "showcase")

Captions: Archivo 900 uppercase, lead line white, accent word yellow gradient + glow, word-by-word blur-in, chest height.
Devices (new; clipper1 + clipper3 devices also work, full frame - or inside the card in showcase):
  glow_pills   items [..], items_at [..], y (1150)   dark glass pills with a glowing yellow rim stack on the spoken words (over)
  arc_stage    text ("Full time"), sub ("Editors"), prop clapper|phone|coin|<cut-out png>, badge (true), arc 1|2
               grey grain stage: a thick white arc draws itself, a star badge drops in, "[ text ]" opens from the brackets,
               the prop lands on the arc, the sub word + underline, a barcode (full)
  social_row   icons [play, camera, note, chat, heart, mail], click (index), y (1290)   glass row of our own drawn icons,
               a cursor glides in and clicks one (over)
  post_tiles   views ["1.5M", "2.5M", "1.5M"], y (70)   three floating post tiles (the speaker's own footage inside, eye icon +
               views) fan in above the head (over)
Transitions: flash (white, 1-2 frames like the reference) · bokeh (white light blooms) · blur · leak · dip.

  python -m studio.clipper4 themes
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random

from studio import clipper1 as _C1
from studio import clipper3 as _C3
from studio.clipper3 import *                                  # noqa: F401,F403
from studio.clipper import esc

_C3._adopt(globals(), _C1, _C3)                                # every function looks names up HERE (our overrides win)

FACES = _C3.FACES + [("C4Arch", "Archivo-900.ttf", "900"), ("C4Tek", "Tektur-800.ttf", "800"), ("C4IT", "InterTight-600.ttf", "600"),
                     ("C4ITX", "InterTight-800.ttf", "800")]

_G = dict(_C3.THEMES["ember"], dark=True, tx="#FFFFFF", mu="#B9B9B9", lf="C4Arch", lw=900, af="C4Arch", aw=900, nf="C4Arch", on="#111",
          pill="#121212", page="#0B0B0B", bg0="#3A3A3A", bg1="#121212", grade="sepia(.22) saturate(1.28) contrast(1.08) brightness(1.04)",
          raw="grayscale(1) contrast(1.12) brightness(.92)", layout="full", blob=False)
THEMES = {
    "gold": dict(_G, name="Showcase noir gold (blurred B&W backdrop, warm edit, yellow glow)", ac="#FFD21F", ac2="#FFF1A6",
                 g0="#FFF6B8", g1="#FFD52A", g2="#E2A400"),
    "ice": dict(_G, name="Showcase noir ice (cool edit, ice-blue glow)", ac="#5CC8FF", ac2="#D2F0FF", g0="#E6F7FF", g1="#69CBFF", g2="#2C86D6",
                grade="saturate(1.1) contrast(1.08) hue-rotate(-8deg)"),
    "rose": dict(_G, name="Showcase noir rose (warm edit, rose glow)", ac="#FF5C8A", ac2="#FFD0DE", g0="#FFE1EA", g1="#FF6A94", g2="#D12D62"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "gold", THEMES["gold"]), id=t or "gold")


class Layout(_C3.Layout):
    big = (427, 408, 571)
    small = (77, 550, 348)
    r = 26


LAY = Layout


def _icon(name, size=64, color="#fff", sw=5):
    """our own line icons (no brand logos)"""
    a = f'fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"'
    p = {"play": f'<rect x="8" y="14" width="48" height="36" rx="10" {a}/><path d="M28 24 L40 32 L28 40Z" fill="{color}"/>',
         "camera": f'<rect x="8" y="8" width="48" height="48" rx="14" {a}/><circle cx="32" cy="32" r="11" {a}/><circle cx="46" cy="18" r="3" fill="{color}"/>',
         "note": f'<path d="M24 46 V14 L50 9 V40" {a}/><circle cx="18" cy="46" r="7" {a}/><circle cx="44" cy="41" r="7" {a}/>',
         "chat": f'<path d="M10 14 H54 V42 H28 L16 52 V42 H10Z" {a}/>',
         "heart": f'<path d="M32 52 C10 38 6 26 14 17 C21 10 29 13 32 20 C35 13 43 10 50 17 C58 26 54 38 32 52Z" {a}/>',
         "mail": f'<rect x="8" y="14" width="48" height="36" rx="6" {a}/><path d="M10 18 L32 34 L54 18" {a}/>',
         "plus": f'<rect x="10" y="10" width="44" height="44" rx="12" {a}/><path d="M32 22 V42 M22 32 H42" {a}/>',
         "ring": f'<circle cx="32" cy="32" r="20" {a}/><circle cx="32" cy="32" r="7" {a}/>',
         "eye": f'<path d="M6 32 C16 16 48 16 58 32 C48 48 16 48 6 32Z" {a}/><circle cx="32" cy="32" r="7" fill="{color}"/>'}.get(name, "")
    return f'<svg width="{size}" height="{size}" viewBox="0 0 64 64">{p}</svg>'


def chrome(K, total):
    """dark blurred B&W backdrop of the speaker, raw card + profile card, label pills on the card edges, handle"""
    fr = _cfg(K); th = K.th
    x, y, w, h, s = LAY.box(); sx, sy, sw = LAY.small; shh = round(sw * 16 / 9)
    left, right, handle = fr.get("left", "Raw"), fr.get("right", "Edited"), fr.get("handle", "@yourname")
    name = fr.get("name") or (handle or "yourname").lstrip("@")
    stats = (fr.get("stats") or ["24", "18.4K", "312"]) + ["", "", ""]
    bio = fr.get("bio") or ["Creator", "I turn ideas into videos"]

    def vid(style, extra=""):
        return (f'<video class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" muted playsinline src="{K.face}" '
                f'data-volume="0" style="position:absolute;object-fit:cover;{style}"></video>') if K.face else ""
    py = sy + shh + 14; ph = y + h - py
    prof = (f'<div class="c4prof" style="left:{sx}px;top:{py}px;width:{sw}px;height:{ph}px">'
            f'<div style="display:flex;align-items:center;gap:8px;font:800 27px C4ITX;color:#fff">{esc(name)}<span style="font-size:18px;opacity:.7">&#9662;</span>'
            f'<i style="width:9px;height:9px;border-radius:50%;background:#FF3B5C;display:inline-block"></i><span style="flex:1"></span>'
            f'<span style="position:relative">{_icon("ring", 34, "#fff", 5)}<b style="position:absolute;right:-8px;top:-8px;background:#FF3B5C;color:#fff;'
            f'font:800 13px C1Inter;border-radius:9px;padding:1px 5px">8</b></span>{_icon("plus", 34, "#fff", 5)}</div>'
            f'<div style="display:flex;align-items:center;gap:22px;margin-top:16px">'
            f'<div style="position:relative;width:86px;height:86px;border-radius:50%;overflow:hidden;background:linear-gradient(135deg,#7B5CFF,#3B2A9A);flex:none">'
            + vid("left:-30px;top:-10px;width:146px;height:260px") +
            f'</div><div style="display:flex;gap:22px;font:600 19px C1Inter;color:#cfd2e0;text-align:left">'
            + "".join(f'<div><div style="font:800 24px C4ITX;color:#fff">{esc(v)}</div>{lab}</div>' for v, lab in zip(stats[:3], ("posts", "followers", "following")))
            + f'</div></div><div style="margin-top:14px;font:600 18px C1Inter;color:#9aa0b8">{esc(bio[0])}</div>'
            + "".join(f'<div style="font:500 18px C1Inter;color:#e6e8f0">{esc(b)}</div>' for b in bio[1:3]) + '</div>')
    html = (f'<div class="c3page" style="background:#0A0A0A"></div>'
            + vid("left:-270px;top:-480px;width:1620px;height:2880px;filter:blur(38px) grayscale(1) brightness(.5) contrast(1.1)")
            + '<div style="position:absolute;inset:0;background:radial-gradient(90% 60% at 50% 45%,rgba(0,0,0,0),rgba(0,0,0,.55))"></div>'
            + f'<div class="c4rim" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{LAY.r}px;box-shadow:0 30px 80px rgba(0,0,0,.6)"></div>'
            + vid(f"left:{sx}px;top:{sy}px;width:{sw}px;height:{shh}px;border-radius:{LAY.r - 4}px;filter:{th['raw']}")
            + f'<div class="c4rim" style="left:{sx}px;top:{sy}px;width:{sw}px;height:{shh}px;border-radius:{LAY.r - 4}px"></div>' + prof
            + (f'<div class="c4hd" style="top:{y + h + 50}px">{esc(handle)}</div>' if handle else ""))
    K.els.append(f'<div id="c4chrome" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" '
                 f'style="inset:0;z-index:1;{tvars(th)}">{html}</div>')
    top = (f'<div class="c4rim" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{LAY.r}px;background:none"></div>'
           + (f'<div class="c4lab" style="left:{sx + sw // 2}px;top:{sy}px">{esc(left)}</div>' if left else "")
           + (f'<div class="c4lab" style="left:{x + w // 2}px;top:{y}px">{esc(right)}</div>' if right else ""))
    K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:95;pointer-events:none">{top}</div>')


# the clipper3 device rules (.c3band / .c3pill / .c3k / .c3dot / .c3vl): band_title, pill_stack ... are clipper4 devices too (they drew
# unstyled - a plain white cut-off line - before 2026-10-20)
_C3_DEVICE_CSS = _C3.CSS[_C3.CSS.index(".c3band"):]
CSS = _C3.BASE_CSS + _C3_DEVICE_CSS + """
#facev{filter:var(--grade)}
.c3box .c1bg{background:radial-gradient(90% 60% at 50% 40%,var(--bg0) 0%,var(--bg1) 78%)}
.c4rim{position:absolute;border:3px solid rgba(255,255,255,.82);box-shadow:0 0 22px rgba(255,255,255,.18),inset 0 0 18px rgba(255,255,255,.08)}
.c4lab{position:absolute;transform:translate(-50%,-50%);background:#111;color:#fff;border:2.5px solid rgba(255,255,255,.9);border-radius:999px;
  padding:6px 30px 8px;font:800 30px 'C1Inter';white-space:nowrap;box-shadow:0 6px 16px rgba(0,0,0,.5)}
.c4prof{position:absolute;background:linear-gradient(180deg,#0E1020,#090A14);border:3px solid rgba(255,255,255,.82);border-radius:20px;padding:16px 18px;
  overflow:hidden;box-shadow:0 0 22px rgba(255,255,255,.12)}
.c4hd{position:absolute;left:0;right:0;text-align:center;font:800 56px 'C4ITX';color:rgba(205,205,205,.55);letter-spacing:-.01em}
.c4cap .c1l{font-family:'C4Arch';font-weight:900;font-size:58px;text-transform:uppercase;letter-spacing:.01em;color:#fff;
  text-shadow:0 0 18px rgba(255,255,255,.35),0 3px 12px rgba(0,0,0,.7)}
.c4cap .c1b{font-family:'C4Arch'!important;font-weight:900!important;text-transform:uppercase;letter-spacing:.01em;zoom:.74;
  filter:drop-shadow(0 0 16px var(--acg)) drop-shadow(0 4px 10px rgba(0,0,0,.6));text-shadow:none}
.c4cap .c1b .c1w,.c4y{background:linear-gradient(180deg,var(--g0) 0%,var(--g1) 50%,var(--g2) 100%);-webkit-background-clip:text;background-clip:text;
  -webkit-text-fill-color:transparent}
.c4pill{display:inline-block;white-space:nowrap;border-radius:999px;padding:16px 46px 18px;background:linear-gradient(180deg,rgba(40,36,20,.78),rgba(12,12,10,.78));
  border:3px solid var(--g1);box-shadow:0 0 26px var(--acg),inset 0 0 18px rgba(255,220,80,.18)}
.c4pill span{font-family:'C4Tek';font-weight:800;text-transform:uppercase;letter-spacing:.03em;font-size:62px}
.c4glass{background:linear-gradient(180deg,rgba(255,255,255,.2),rgba(255,255,255,.07));border:2px solid rgba(255,255,255,.45);
  box-shadow:0 18px 40px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.4);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}
.c4grain{position:absolute;inset:0;opacity:.16;mix-blend-mode:overlay}
"""
_STYLE_CSS = CSS


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=4, cls="", place=None):
    if K.hf and total and not getattr(K, "_chrome", False):
        K._chrome = True
        if showcase(K):
            chrome(K, total)
    return _base_captions(K, words, emph, y, breaks, total, n, "c4cap " + cls, place)


class Kit(_C1.Kit):
    def __init__(self, hf, th="gold", words=None, sfx=None, face=None, emph=None, track0=100):
        super().__init__(hf, theme(th), words, sfx, face, emph, track0)
        globals()["CSS"] = _STYLE_CSS + layout_css_for(self) + _root_vars_css(self.th)

    def hide_caps(self, a, b):                                  # +1 ms: wins over a full-screen beat's "captions back on" at the same time
        self.caps_off.append((a + .001, b))


# ================================================================ devices
def glow_pills(K, t, dur, items=(), at=None, y=1150, **p):
    i = K.uid("gp"); items = list(items) or ["First point", "Second point"]
    ts = items_times(K, t, dur, len(items), at); gap = 124; inner = ""
    for k, txt in enumerate(items):
        inner += (f'<div class="c1a" style="left:0;right:0;top:{y + k * gap}px;text-align:center;transform:translateY(-50%)">'
                  f'<span class="c4pill" id="{i}_p{k}" style="opacity:0"><span class="c4y" style="font-size:{min(62, int(1300 / max(len(txt), 1)))}px">'
                  f'{esc(txt)}</span></span></div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "scale": .55, "filter": "blur(14px)"},
           {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.9)"})
        ft(K, f"#{i}_p{k}", tk + .3, {"boxShadow": f"0 0 18px {_rgba(K.th['ac'], .35)}"}, {"boxShadow": f"0 0 44px {_rgba(K.th['ac'], .8)}",
           "duration": .45, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
        K.sfx(tk, "pop", .2)
    K.hide_caps(t, t + dur)
    return i


def _prop(K, prop, size=360):
    if prop and os.path.exists(str(prop)):
        return f'<img src="{K.media(prop)}" style="max-width:{size}px;max-height:{int(size * 1.2)}px;filter:drop-shadow(0 30px 30px rgba(0,0,0,.55));-webkit-mask-image:linear-gradient(#000 55%,transparent 96%);mask-image:linear-gradient(#000 55%,transparent 96%)">'
    if prop == "phone":
        return (f'<svg width="{size}" height="{size}" viewBox="0 0 200 200" style="filter:drop-shadow(0 28px 26px rgba(0,0,0,.6))">'
                '<defs><linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3a3f"/><stop offset="1" stop-color="#0d0d10"/></linearGradient>'
                '<linearGradient id="ps" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE27A"/><stop offset="1" stop-color="#FF8A3D"/></linearGradient></defs>'
                '<g transform="rotate(-14 100 100)"><rect x="58" y="14" width="86" height="172" rx="18" fill="url(#pg)" stroke="#888" stroke-width="2"/>'
                '<rect x="65" y="24" width="72" height="152" rx="12" fill="url(#ps)"/><rect x="88" y="28" width="26" height="7" rx="3.5" fill="#111"/>'
                '<path d="M92 92 L112 102 L92 112Z" fill="#fff"/></g></svg>')
    if prop == "coin":
        return (f'<svg width="{size}" height="{size}" viewBox="0 0 200 200" style="filter:drop-shadow(0 28px 26px rgba(0,0,0,.6))">'
                '<defs><radialGradient id="cg" cx=".35" cy=".3"><stop offset="0" stop-color="#FFF6C8"/><stop offset=".55" stop-color="#F2C230"/>'
                '<stop offset="1" stop-color="#9A6A00"/></radialGradient></defs><ellipse cx="100" cy="112" rx="70" ry="70" fill="#7A5200"/>'
                '<circle cx="100" cy="100" r="70" fill="url(#cg)"/><circle cx="100" cy="100" r="54" fill="none" stroke="#B88600" stroke-width="5"/>'
                '<text x="100" y="124" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="68" fill="#9A6A00">$</text></svg>')
    # clapperboard (default): our own drawn 3D-ish prop
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 200 200" style="filter:drop-shadow(0 28px 26px rgba(0,0,0,.6))">'
            '<defs><linearGradient id="kb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b3b40"/><stop offset="1" stop-color="#121214"/></linearGradient>'
            '<pattern id="ks" width="28" height="28" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="14" height="28" fill="#f4f4f4"/>'
            '<rect x="14" width="14" height="28" fill="#161616"/></pattern></defs><g transform="rotate(-12 100 110)">'
            '<rect x="30" y="78" width="140" height="96" rx="8" fill="url(#kb)" stroke="#555" stroke-width="2"/>'
            '<rect x="30" y="60" width="140" height="22" rx="4" fill="url(#ks)" stroke="#444" stroke-width="2"/>'
            '<g transform="rotate(-20 32 58)"><rect x="30" y="36" width="140" height="22" rx="4" fill="url(#ks)" stroke="#444" stroke-width="2"/></g>'
            '<path d="M44 104 H156 M44 126 H156 M44 148 H120" stroke="#8a8a90" stroke-width="3"/><circle cx="40" cy="58" r="5" fill="#bbb"/></g></svg>')


def _grain(i):
    return (f'<svg class="c4grain" width="1080" height="1920"><filter id="{i}_gn"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" '
            f'stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter><rect width="1080" height="1920" filter="url(#{i}_gn)"/></svg>')


def _barcode(x, y, w=230, h=60):
    rnd = random.Random(7); out = ""; cx = 0
    while cx < w:
        bw = rnd.choice([3, 3, 5, 7, 9]); out += f'<rect x="{cx}" y="0" width="{bw}" height="{h}" fill="rgba(255,255,255,.75)"/>'; cx += bw + rnd.choice([3, 4, 6])
    return f'<svg class="c1a" style="left:{x}px;top:{y}px" width="{w}" height="{h}">{out}</svg>'


def arc_stage(K, t, dur, text="Full time", sub=None, prop="clapper", badge=True, arc=1, **p):
    """grey grain stage: thick white arc draws itself, star badge drops in, [ text ] opens, prop lands on the arc, sub + underline, barcode"""
    i = K.uid("as")
    d = ("M -120 1900 C -60 1250, 420 980, 1260 1060" if arc == 1 else "M -150 1180 C 300 1500, 820 1500, 1250 1120")
    star = ('<svg width="190" height="190" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="#fff"/>'
            '<path d="M50 18 C53 40 60 47 82 50 C60 53 53 60 50 82 C47 60 40 53 18 50 C40 47 47 40 50 18Z" fill="#111"/></svg>')
    words = text.split()
    tx = "".join(f'<span class="c1w" id="{i}_w{k}" style="margin:0 .12em">{esc(x)}</span>' for k, x in enumerate(words))
    inner = (_grain(i)
             + f'<svg class="c1a" style="left:0;top:0;overflow:visible" width="1080" height="1920"><path id="{i}_arc" d="{d}" fill="none" stroke="#F4F4F4" '
               f'stroke-width="78" stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" '
               f'style="filter:drop-shadow(0 18px 30px rgba(0,0,0,.5))"/></svg>'
             + (f'<div class="c1a" id="{i}_st" style="left:445px;top:150px">{star}</div>' if badge else "")
             + f'<div class="c1a" style="left:0;right:0;top:470px;text-align:center;white-space:nowrap;font:600 96px C4IT;color:#fff;letter-spacing:-.01em">'
               f'<span id="{i}_bl" style="display:inline-block">[</span>{tx}<span id="{i}_br" style="display:inline-block">]</span></div>'
             + (f'<div class="c1a" id="{i}_pr" style="left:{540 - 290}px;top:640px;width:580px;text-align:center">{_prop(K, prop, 580)}</div>' if prop and os.path.exists(str(prop))
                else f'<div class="c1a" id="{i}_pr" style="left:{540 - 190}px;top:720px;width:380px;text-align:center">{_prop(K, prop, 380)}</div>')
             + (f'<div class="c1a" style="left:0;right:0;top:{1300 if arc == 1 else 1560}px;text-align:center"><span id="{i}_sb" style="display:inline-block;font:800 110px C4ITX;'
                f'color:#fff;letter-spacing:-.02em">{esc(sub)}</span><svg id="{i}_ul" width="360" height="30" style="display:block;margin:0 auto">'
                f'<path d="M6 16 Q 180 4 354 14" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" pathLength="100" stroke-dasharray="100" '
                f'stroke-dashoffset="100"/></svg></div>' if sub else "")
             + _barcode(780, 1790))
    emit(K, i, t, dur, inner)
    ft(K, f"#{i}_arc", t, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": min(.7, dur * .5), "ease": "power3.out"})
    if badge:
        ft(K, f"#{i}_st", t + .05, {"y": -420, "rotation": -90, "opacity": 0}, {"y": 0, "rotation": 0, "opacity": 1, "duration": .55, "ease": "bounce.out"})
    ws = K.spoken(t, dur); tt = t + .2
    ft(K, f"#{i}_bl", tt, {"x": 160, "opacity": 0}, {"x": 0, "opacity": 1, "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_br", tt, {"x": -160, "opacity": 0}, {"x": 0, "opacity": 1, "duration": .3, "ease": "power3.out"})
    for k in range(len(words)):
        hit = [w for w in ws if clean(w["w"]).lower() == words[k].lower()]
        tk = tt + .12 + k * .12
        ft(K, f"#{i}_w{k}", tk, {"opacity": 0, "y": 40, "filter": "blur(10px)", "scale": .8},
           {"opacity": 1, "y": 0, "filter": "blur(0px)", "scale": 1, "duration": .28, "ease": "power3.out"})
    tp = t + min(.55, dur * .35)
    ft(K, f"#{i}_pr", tp, {"y": -900, "rotation": 30, "scale": .7, "filter": "blur(8px)"},
       {"y": 0, "rotation": 0, "scale": 1, "filter": "blur(0px)", "duration": .5, "ease": "back.out(1.4)"})
    ft(K, f"#{i}_pr", tp + .5, {"y": 0}, {"y": -16, "duration": .8, "yoyo": True, "repeat": max(1, int(dur / .8)), "ease": "sine.inOut"})
    K.sfx(tp + .4, "impact", .14)
    if sub:
        ts_ = t + dur * .55
        hit = [w for w in ws if clean(w["w"]).lower() == sub.split()[0].lower()]
        if hit:
            ts_ = max(t + .3, hit[0]["s"] - .04)
        ft(K, f"#{i}_sb", ts_, {"opacity": 0, "y": 50, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
        ft(K, f"#{i}_ul path", ts_ + .2, {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .3})
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": 1.05, "duration": dur, "ease": "none"})
    K.sfx(t, "whoosh", .2)
    return i


def social_row(K, t, dur, icons=("play", "camera", "note"), click=1, y=1290, **p):
    """a glass row of our own drawn icons; a cursor glides in and clicks one (over the face)"""
    i = K.uid("sr"); icons = list(icons); n = len(icons); cw = 130; gap = 26; W_ = n * cw + (n - 1) * gap + 60
    x0 = 540 - W_ // 2
    cells = "".join(f'<div id="{i}_i{k}" style="width:{cw}px;height:{cw}px;border-radius:30px;display:flex;align-items:center;justify-content:center;'
                    f'background:rgba(0,0,0,.35);border:2px solid rgba(255,255,255,.25)">{_icon(nm, 76)}</div>' for k, nm in enumerate(icons))
    k = max(0, min(n - 1, int(click)))
    cx = x0 + 30 + k * (cw + gap) + cw // 2; cyy = y + 30 + cw // 2
    inner = (f'<div class="c1a c4glass" id="{i}_r" style="left:{x0}px;top:{y}px;padding:30px;border-radius:44px;display:flex;gap:{gap}px">{cells}</div>'
             + cursor_click(K, i, t + min(.75, dur * .5), cx - 10, cyy - 6) + ripple(K, i, t + min(.75, dur * .5), cx, cyy, 70, "#fff"))
    emit(K, i, t, dur, inner, z=30, stage=False)
    ft(K, f"#{i}_r", t, {"opacity": 0, "y": 40, "scale": .8, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.6)"})
    tc = t + min(.75, dur * .5)
    ft(K, f"#{i}_i{k}", tc, {"scale": 1, "background": "rgba(0,0,0,.35)"}, {"scale": 1.12, "background": _rgba(K.th["ac"], .55), "duration": .14, "ease": "power2.out"})
    to(K, f"#{i}_i{k}", tc + .14, {"scale": 1, "duration": .2})
    K.sfx(t, "pop", .16)
    return i


def post_tiles(K, t, dur, views=("1.5M", "2.5M", "1.5M"), y=70, **p):
    """three floating post tiles (the speaker's own footage inside, eye icon + views) fan in above the head (over the face)"""
    i = K.uid("pt"); views = list(views)[:3] + ["1M"] * (3 - len(list(views)[:3]))
    pos = [(110, y + 50, 270, 330, 0), (405, y, 270, 350, 0), (700, y + 50, 270, 330, 0)]
    order = [1, 0, 2]; inner = ""
    for k, (x, yy, w, h, _) in enumerate(pos):
        inner += (f'<div class="c1a" id="{i}_t{k}" style="left:{x}px;top:{yy}px;width:{w}px;height:{h}px;border-radius:22px;overflow:hidden;'
                  f'box-shadow:0 20px 40px rgba(0,0,0,.55);border:2px solid rgba(255,255,255,.35);opacity:0">'
                  + _face_vid(K, f"{i}_{k}", t, dur, f"left:-{140 + k * 30}px;top:-80px;width:600px;height:1067px;filter:saturate(1.2) brightness(.8)")
                  + f'<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.1),rgba(0,0,0,.65))"></div>'
                  f'<div style="position:absolute;left:0;right:0;top:{h // 2 - 40}px;text-align:center;font:800 40px C4ITX;color:#fff;'
                  f'text-shadow:0 2px 8px rgba(0,0,0,.6)">{_icon("eye", 40)} {esc(views[k])}</div>'
                  f'<div style="position:absolute;left:{w // 2 - 50}px;top:{h // 2 + 22}px;width:100px;height:44px;border-radius:22px;background:#34C759">'
                  f'<i style="position:absolute;right:5px;top:5px;width:34px;height:34px;border-radius:50%;background:#fff"></i></div></div>')
    emit(K, i, t, dur, inner, z=29, stage=False)
    for n_, k in enumerate(order):
        ft(K, f"#{i}_t{k}", t + n_ * .12, {"opacity": 0, "y": 60, "scale": .8, "filter": "blur(16px)"},
           {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .38, "ease": "power3.out"})
        ft(K, f"#{i}_t{k}", t + .5 + n_ * .1, {"y": 0}, {"y": -12, "duration": .9, "yoyo": True, "repeat": max(1, int(dur / .9)), "ease": "sine.inOut"})
    K.sfx(t, "whoosh", .16)
    return i


# ================================================================ transitions
def t_bokeh(K, T, **_):
    rnd = random.Random(int(T * 37)); dots = ""
    for k in range(9):
        r = rnd.uniform(90, 260)
        dots += (f'<i style="position:absolute;left:{rnd.uniform(-10, 90):.0f}%;top:{rnd.uniform(-10, 90):.0f}%;width:{r:.0f}px;height:{r:.0f}px;border-radius:50%;'
                 f'background:radial-gradient(circle,rgba(255,255,255,.95),rgba(255,255,255,.35) 55%,rgba(255,255,255,0) 72%);filter:blur(6px)"></i>')
    i = _fx_layer(K, T - .16, .42, f'<div style="position:absolute;inset:0;background:rgba(255,255,255,.55)"></div>{dots}')
    ft(K, f"#{i}", T - .16, {"opacity": 0, "scale": 1.2}, {"opacity": 1, "scale": 1, "duration": .16, "ease": "power2.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .26, "ease": "power2.out"})
    K.sfx(T - .14, "whoosh", .18); K.mark(T - .16); K.mark(T)


def t_flash(K, T, **_):
    i = _fx_layer(K, T - .034, .2, '<div style="position:absolute;inset:0;background:#fff"></div>')
    ft(K, f"#{i}", T - .034, {"opacity": 1}, {"opacity": 0, "duration": .12, "ease": "power2.in"})
    K.sfx(T - .05, "whoosh", .16); K.mark(T)


TRANSITIONS = {"flash": t_flash, "bokeh": t_bokeh, "blur": t_blur, "leak": t_leak, "dip": t_dip, "flashblur": t_flashblur,
               "push": t_bokeh, "blob": t_bokeh, "diag": t_flash, "glitch": t_flashblur}

DEVICES = {k: globals()[f.__name__] for k, f in _C3.DEVICES.items()}
DEVICES.update({"glow_pills": glow_pills, "arc_stage": arc_stage, "social_row": social_row, "post_tiles": post_tiles})
OVER_ONLY = set(_C3.OVER_ONLY) | {"glow_pills", "social_row", "post_tiles"}


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
