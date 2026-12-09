# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 6 = GLASS DECK - premium small-precise glass UI on a talking head (research/clippers/clipper6: BREAKDOWN.md, a 22 s editor
showcase reel). DEFAULT layout = the speaker PLAIN full frame 1080x1920 (like clipper1). Graphics are small and precise: frosted-glass
chips, outlined glass panels, glowing caps words and counters ON the speaker's chest / lower third, and white-lilac "UI pages" that fill
the whole screen as short cut-aways (a clock + "24 hours", a sentence being typed then selected). Captions: one white lead line + one
glowing indigo CAPS word at chest height. Inter Tight (UI sans) everywhere, one indigo accent.
Every device is written in a 620x1100 design space and scaled to the layout (x1.742 full frame, x1 in the showcase card).
Opt-in framing (the reference's portfolio look): facecam.json "show": {"layout": "showcase"} = the speaker in a rounded 9:16 card
(right of centre) on an off-white page, a duller copy of the card peeking behind it, labels + tag pills above (theme label / tag /
back_tag keys - they only show with layout "showcase").
Rebuilt with our own drawn icons / shapes - never the reference's brands, logos, faces or copy.

facecam.json: "style": "clipper6", "behind": false, "theme": "indigo" | "violet" | "teal" or a dict {"base": "indigo",
"label": "Me", "tag": "PRO", "back_tag": "RAW"} (labels above the cards, showcase layout only).
  "show": {"layout": "full" (default) | "showcase"}.

Devices (*word* = accent; "over" devices sit on the speaker's chest, "page" devices fill the screen - or the card in showcase):
  glass_chips  items [{t, icon}], items_at                     (over) frosted pills with an icon tile pop in stacked on the chest
  tick_count   from, to, icon                                 (over) a white number ticking up fast + a small icon
  tag_word     word                                           (over) an indigo glass chip slams on the face, the face blur-zooms
  glass_stat   label, icon, values [..], values_at, sub        (over) outlined glass panel: header, value chips counting, sub pill
  photo_flip   word, imgs [..] | icons [..]                   (over) glowing caps word + framed photo cards flipping in
  views_pill   to, icon ("eye"), click                        (over) glass pill counting views + a cursor click
  clock_card   text ("If you give me just a *minute*"), big   (page) lilac page, an indigo clock spins in, big words + drawn underline
  select_text  text                                           (page) the sentence types in, a selection sweeps over it with handles
Transitions: whip (vertical motion blur, also the auto "glitch" / "diag") · whiteout (the frame / card washes to white, auto "blob" / "flash")
  · push · blur · card · cut.   Icons: studio.clipper5 ICON names.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, random, re

from studio import clipper1 as C1
from studio.clipper1 import *                                         # noqa: F401,F403
from studio.clipper1 import _rgba, _fmt_js, _fmt_py                    # noqa: F401
from studio.clipper import esc
from studio.clipper5 import icon, tile, acc_split, ICON                # noqa: F401

CX, CY, CW, CH = 350, 440, 620, 1100        # showcase: the speaker's card. CW x CH is also the DESIGN space every device is written in
MX = CX + CW // 2                            # its centre x
BX, BY, BW, BHh = 96, 640, 380, 676         # showcase: the duller card behind
LAYOUTS = {"full": dict(x=0, y=0, w=1080, h=1920, r=0),             # default: the speaker plain full frame
           "showcase": dict(x=CX, y=CY, w=CW, h=CH, r=46)}          # opt-in: the portfolio card on the off-white page

FACES = C1.FACES + [("C6Tight", "InterTight-800.ttf", "800"), ("C6TightM", "InterTight-600.ttf", "600"), ("C6TightR", "InterTight-400.ttf", "400"),
                    ("C6Mono", "SpaceMono-400.ttf", "400")]

_P = dict(C1._D, dark=False, tx="#121318", mu="#8A8FA3", lf="C6TightM", lw=600, af="C6Tight", aw=800, nf="C6Tight", on="#FFFFFF", pill="#111216",
          bg0="#FCFCFA", bg1="#F3F3EF", label=None, tag=None, back_tag=None)
THEMES = {
    "indigo": dict(_P, name="Indigo glass (off-white page, indigo #4353E8)", ac="#4353E8", ac2="#9AA6FF"),
    "violet": dict(_P, name="Violet glass (off-white page, violet)", ac="#7B3FE4", ac2="#C6A6FF"),
    "teal": dict(_P, name="Teal glass (off-white page, teal)", ac="#0FA3A3", ac2="#8FE8E2"),
}


def theme(t):
    if isinstance(t, dict):
        base = THEMES.get(t.get("base", "indigo"), THEMES["indigo"])
        return dict(base, **{k: v for k, v in t.items() if k != "base"}, id=t.get("base", "indigo"))
    return dict(THEMES.get(t or "indigo", THEMES["indigo"]), id=t or "indigo")


def _cfg(K):
    """facecam.json "show" block of the project the Kit renders into"""
    if getattr(K, "_frame", None) is None:
        fr = {}
        try:
            if K.hf:
                fr = json.load(open(_yo.path.join(_yo.path.dirname(K.hf), "facecam.json"), encoding="utf-8")).get("show") or {}
        except Exception:
            fr = {}
        K._frame = fr
    return K._frame


def lay(K):
    """the layout: x, y, w, h, r (radius), s (scale of the CW x CH design space), name"""
    if getattr(K, "_lay", None) is None:
        name = _cfg(K).get("layout") or "full"
        L = dict(LAYOUTS.get(name, LAYOUTS["full"])); L["name"] = name if name in LAYOUTS else "full"
        L["s"] = L["w"] / CW
        K._lay = L
    return K._lay


def showcase(K):
    return lay(K)["name"] == "showcase"


def box(K, inner, extra=""):
    """the CW-wide design space, scaled to the layout (x1 in the card, x1.742 full frame)"""
    L = lay(K); s = L["s"]
    if abs(s - 1) < 1e-3:
        return f'<div style="position:absolute;left:0;top:0;width:{CW}px;height:{CH}px;{extra}">{inner}</div>'
    return (f'<div style="position:absolute;left:0;top:0;width:{CW}px;height:{L["h"] / s:.1f}px;transform:scale({s:.4f});transform-origin:0 0;{extra}">'
            f'{inner}</div>')


class Kit(C1.Kit):
    def __init__(self, hf, th="indigo", *a, **k):
        super().__init__(hf, th if isinstance(th, dict) else {}, *a, **k)
        self.th = theme(th)
        globals()["CSS"] = _BASE_CSS + (SHOWCASE_CSS if showcase(self) else "")    # facecam reads CSS after creating the Kit


SHOWCASE_CSS = f"""
#facew,#mattew{{left:{CX}px!important;top:{CY}px!important;width:{CW}px!important;height:{CH}px!important;right:auto!important;bottom:auto!important;
  border-radius:46px;overflow:hidden;box-shadow:0 40px 80px rgba(30,34,60,.28),0 8px 20px rgba(30,34,60,.12)}}
#facew #fz{{transform-origin:50% 30%}}
.c6pg{{box-shadow:0 40px 80px rgba(30,34,60,.28)}}
"""
_BASE_CSS = C1.CSS + f"""
.c1bg{{background:radial-gradient(90% 60% at 60% 45%,#FFFFFF,var(--bg1))}}
.c6pg{{position:absolute;overflow:hidden;background:linear-gradient(165deg,#FFFFFF 0%,#F2F3FB 55%,#DCDFFB 100%)}}
.c6glass{{position:absolute;border-radius:18px;background:linear-gradient(160deg,rgba(255,255,255,.34),rgba(255,255,255,.12));border:1.5px solid rgba(255,255,255,.55);
  backdrop-filter:blur(14px) saturate(1.3);box-shadow:0 14px 30px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.6);color:#fff;font-family:'C6TightM';font-weight:600}}
.c6glow{{font-family:'C6Tight';font-weight:800;text-transform:uppercase;color:var(--ac2);letter-spacing:-.005em;
  text-shadow:0 0 18px var(--ac),0 0 40px var(--ac),0 2px 6px rgba(0,0,0,.4)}}
.c6lead{{font-family:'C6TightM';font-weight:600;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.7)}}
.c6cap{{position:absolute;left:0;right:0;top:0;height:0}}
.c6g{{position:absolute;left:20px;width:{CW - 40}px;top:810px;transform:translateY(-50%);text-align:center;opacity:0;line-height:1.05}}
.c6g .w{{display:inline-block;margin:0 .12em}}
.c6grain{{position:absolute;inset:0;opacity:.05;mix-blend-mode:multiply;background-image:repeating-radial-gradient(circle at 23% 41%,#000 0 1px,transparent 1px 3px)}}
.c6tagp{{display:inline-block;padding:4px 16px;border-radius:999px;background:var(--pill);color:#fff;font-family:'C6Tight';font-weight:800}}
"""
CSS = _BASE_CSS + SHOWCASE_CSS


def face_video(K, t, dur, style=""):
    return (f'<video class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
            f'src="{K.face}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;{style}"></video>')


# ================================================================ captions: small white lead line + one glowing indigo CAPS word
def captions_html(K, words, emph=None, y=None, breaks=(), total=None, n=4, cls="", place=None):
    th = K.th
    if showcase(K):
        _deck(K, total or (words[-1]["e"] + 1 if words else 1))
    gs = C1.caption_groups(words, emph, breaks, 5)
    els = []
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
        lead = "".join(f'<span class="w" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks) if k != ai)
        html = f'<div class="c6lead" style="font-size:36px">{lead}</div>' if lead else ""
        if ai is not None:
            fs = int(max(40, min(76, (CW - 50) / max(1, .66 * len(toks[ai])))))
            html += f'<div class="c6glow" style="font-size:{fs}px;margin-top:2px"><span class="w" id="{gid}w{ai}">{esc(toks[ai])}</span></div>'
        els.append(f'<div class="c6g" id="{gid}">{html}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            if k == ai:
                ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 18, "filter": "blur(10px)", "letterSpacing": ".2em"},
                   {"opacity": 1, "y": 0, "filter": "blur(0px)", "letterSpacing": "-.005em", "duration": .32, "ease": "power3.out"})
            else:
                blur_in(K, f"#{gid}w{k}", tt, .16, 10)
    L = lay(K)
    html = f'<div class="c6cap cap {cls}" style="left:{L["x"]}px;top:{L["y"]}px;{tvars(th)}">{box(K, "".join(els))}</div>'
    return {"front": html} if place else html


def _deck(K, total):
    """the duller card behind (z 1, under the speaker) + the labels above both cards (z 96, over everything)"""
    if getattr(K, "_dk", False):
        return
    K._dk = True
    th = K.th
    if K.face:
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="left:{BX}px;top:{BY}px;width:{BW}px;'
                     f'height:{BHh}px;z-index:1;border-radius:34px;overflow:hidden;box-shadow:0 26px 50px rgba(30,34,60,.25)">'
                     f'<video class="clip" data-start="0" data-duration="{total:.3f}" data-media-start="0" data-track-index="{K.track()}" muted playsinline src="{K.face}" '
                     f'data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.35) brightness(.72) contrast(.92)"></video></div>')
    lab = ""
    if th.get("label") or th.get("tag"):
        lab += (f'<div style="position:absolute;left:{CX}px;width:{CW}px;top:{CY - 62}px;text-align:center;font-family:C6Tight;font-weight:800;font-size:40px;color:#111">'
                f'{esc(th.get("label") or "")} ' + (f'<span class="c6tagp" style="font-size:32px">{esc(th["tag"])}</span>' if th.get("tag") else "") + '</div>')
    if th.get("back_tag"):
        lab += (f'<div style="position:absolute;left:{BX}px;width:{BW - 120}px;top:{BY - 54}px;text-align:center"><span class="c6tagp" style="font-size:30px">'
                f'{esc(th["back_tag"])}</span></div>')
    if lab:
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:96;pointer-events:none;'
                     f'{tvars(th)}">{lab}</div>')


def over(K, i, t, dur, inner):
    """an on-the-chest device clipped to the speaker's card"""
    L = lay(K)
    emit(K, i, t, dur, f'<div class="c1a" style="left:{L["x"]}px;top:{L["y"]}px;width:{L["w"]}px;height:{L["h"]}px;border-radius:{L["r"]}px;overflow:hidden">'
                       f'{box(K, inner)}</div>',
         z=30, stage=False)
    K.hide_caps(t, t + dur)


def page(K, i, t, dur, inner):
    L = lay(K)
    emit(K, i, t, dur, f'<div class="c6pg" id="{i}_pg" style="left:{L["x"]}px;top:{L["y"]}px;width:{L["w"]}px;height:{L["h"]}px;border-radius:{L["r"]}px">'
                       f'{box(K, inner)}<div class="c6grain"></div></div>', z=40, stage=False)


def _tile(name, size, ac):
    return (f'<div style="flex:none;width:{size}px;height:{size}px;border-radius:{int(size * .28)}px;background:linear-gradient(145deg,{_rgba(ac, .95)},{ac});'
            f'display:flex;align-items:center;justify-content:center;box-shadow:0 0 18px {_rgba(ac, .6)}">{icon(name, int(size * .58), "#fff", 2.2)}</div>')


# ================================================================ devices (coordinates inside the card: 0..620 x 0..1100)
def glass_chips(K, t, dur, items=(), at=None, **p):
    i = K.uid("gch"); items = [x if isinstance(x, dict) else {"t": x} for x in (items or ["phone call", "text message"])]
    ts = items_times(K, t, dur, len(items), at, span=.6)
    y0 = 760 - (len(items) - 1) * 38; rows = ""
    for k, it in enumerate(items):
        rows += (f'<div class="c6glass" id="{i}_r{k}" style="left:{CW // 2 - 170}px;top:{y0 + k * 86}px;height:74px;padding:0 30px 0 10px;display:flex;align-items:center;'
                 f'gap:16px;font-size:34px;opacity:0;white-space:nowrap">{_tile(it.get("icon", "chat"), 56, K.th["ac"])}{esc(it["t"])}</div>')
    over(K, i, t, dur, rows)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "scale": .7, "y": 20, "filter": "blur(8px)"}, {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "back.out(1.8)"})
        K.sfx(tk, "pop", .16)
    return i


def tick_count(K, t, dur, icon_="spark", **p):
    i = K.uid("tc"); a = float(p.get("from", 1200)); b = float(p.get("to", 1900))
    inner = (f'<div class="c1a" style="left:0;right:0;top:640px;text-align:center"><span id="{i}_v" style="font-family:C6Tight;font-weight:800;font-size:76px;color:#fff;'
             f'text-shadow:0 0 20px rgba(255,255,255,.4),0 4px 14px rgba(0,0,0,.5)">{int(a)}</span>'
             f'<span id="{i}_i" style="display:inline-block;margin-left:16px;vertical-align:middle;filter:drop-shadow(0 0 10px #fff)">{icon(p.get("icon", icon_), 54, "#fff", 2.2)}</span></div>')
    over(K, i, t, dur, inner)
    ft(K, f"#{i}_v", t, {"opacity": 0, "scale": .7, "filter": "blur(10px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .25})
    J(K, f'(function(){{var o={{v:{a}}};tl.to(o,{{v:{b},duration:{max(.4, dur - .2):.2f},ease:"none",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=Math.round(o.v);}}}},{t:.3f});}})();')
    ft(K, f"#{i}_i", t + .1, {"rotation": -20}, {"rotation": 20, "duration": .25, "yoyo": True, "repeat": max(1, int(dur / .25)), "ease": "sine.inOut"})
    K.sfx(t, "type", .14)
    return i


def tag_word(K, t, dur, word=None, **p):
    i = K.uid("tw")
    if not word:
        its = words_for(K, t, dur); word = next((w for w, _, a in its if a), its[0][0] if its else "")
    inner = (f'<div class="c1a" style="left:0;right:0;top:470px;text-align:center"><span id="{i}_b" style="display:inline-block;padding:10px 30px;border-radius:14px;'
             f'background:linear-gradient(180deg,{_rgba(K.th["ac"], .92)},{K.th["ac"]});color:#fff;font-family:C6TightM;font-weight:600;font-size:42px;'
             f'box-shadow:0 0 30px {_rgba(K.th["ac"], .7)},inset 0 1px 0 rgba(255,255,255,.4)">{esc(word)}</span></div>')
    over(K, i, t, dur, inner)
    ft(K, f"#{i}_b", t, {"scale": 1.8, "opacity": 0, "filter": "blur(14px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .22, "ease": "power4.out"})
    ft(K, "#facev,#facew video.tfxv", t, {"filter": "blur(6px)"}, {"filter": "blur(0px)", "duration": .3, "ease": "power2.out", "immediateRender": False})
    K.sfx(t, "pop", .2)
    return i


def glass_stat(K, t, dur, label="Total sold", icon="home", values=(177, 46), at=None, sub=None, **p):
    i = K.uid("gs"); vals = list(values)
    ts = items_times(K, t + .3, max(.4, dur - .4), len(vals), at, span=.7)
    chips = "".join(f'<div id="{i}_c{k}" style="padding:6px 22px;border-radius:12px;background:{K.th["ac"]};color:#fff;font-family:C6Tight;font-size:42px;opacity:0;'
                    f'box-shadow:0 0 20px {_rgba(K.th["ac"], .7)}"><span id="{i}_v{k}">0</span></div>' for k in range(len(vals)))
    inner = (f'<div class="c1a" id="{i}_k" style="left:40px;top:560px;width:{CW - 80}px;height:250px;border-radius:26px;border:2.5px solid {_rgba(K.th["ac2"], .9)};'
             f'background:rgba(20,24,60,.35);backdrop-filter:blur(10px);box-shadow:0 0 30px {_rgba(K.th["ac"], .45)},inset 0 0 30px {_rgba(K.th["ac"], .25)}">'
             f'<div style="position:absolute;left:0;right:0;top:30px;display:flex;justify-content:center;align-items:center;gap:14px;font-family:C6TightM;font-size:38px;color:#fff">'
             f'{globals()["icon"](icon, 40, "#fff", 2.2)}{esc(label)}</div>'
             f'<div style="position:absolute;left:30px;right:30px;top:120px;display:flex;justify-content:center;align-items:center;gap:30px">'
             f'<div style="flex:1;height:2px;background:rgba(255,255,255,.35)"></div>{chips}<div style="flex:1;height:2px;background:rgba(255,255,255,.35)"></div></div>'
             + (f'<div id="{i}_s" style="position:absolute;left:0;right:0;top:186px;text-align:center;opacity:0"><span style="padding:6px 20px;border-radius:12px;'
                f'border:2px solid rgba(255,255,255,.7);color:#fff;font-family:C6TightM;font-size:28px">{esc(sub)}</span></div>' if sub else "") + '</div>')
    over(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "scale": 1.25, "filter": "blur(12px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_c{k}", tk, {"opacity": 0, "scale": .5}, {"opacity": 1, "scale": 1, "duration": .25, "ease": "back.out(2)"})
        J(K, f'(function(){{var o={{v:0}};tl.to(o,{{v:{float(vals[k])},duration:.5,ease:"power2.out",onUpdate:function(){{'
             f'var e=document.querySelector("#{i}_v{k}");if(e)e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{tk:.3f});}})();')
        K.sfx(tk, "pop", .16)
    if sub:
        ft(K, f"#{i}_s", ts[-1] + .3, {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0, "duration": .25})
    return i


def photo_flip(K, t, dur, word="Professional", imgs=None, icons=None, **p):
    i = K.uid("pf"); n = len(imgs or icons or ["camera", "film"])
    cards = ""
    for k in range(n):
        if imgs:
            vis = f'<img src="{K.media(imgs[k])}" style="width:100%;height:100%;object-fit:cover">'
        else:
            nm = (icons or ["camera", "film"])[k]
            vis = (f'<div style="width:100%;height:100%;background:radial-gradient(90% 80% at 40% 30%,#F4EEE6,#BFB3A5);display:flex;align-items:center;justify-content:center">'
                   f'{icon(nm, 76, "#5A5048", 1.8)}</div>')
        x = CW // 2 - (n * 170) // 2 + k * 170
        cards += (f'<div class="c1a" id="{i}_p{k}" style="left:{x}px;top:640px;width:150px;height:200px;padding:8px;background:#fff;border-radius:6px;opacity:0;'
                  f'box-shadow:0 14px 30px rgba(0,0,0,.45);transform:rotate({-5 + 10 * (k % 2)}deg)">{vis}</div>')
    inner = (f'<div class="c1a c6glow" id="{i}_w" style="left:0;right:0;top:560px;text-align:center;font-size:{int(min(64, (CW - 40) / (.66 * len(word))))}px">{esc(word)}</div>'
             f'<div class="c1a" style="inset:0;perspective:900px">{cards}</div>')
    over(K, i, t, dur, inner)
    ft(K, f"#{i}_w", t, {"opacity": 0, "letterSpacing": ".3em", "filter": "blur(10px)"}, {"opacity": 1, "letterSpacing": "-.005em", "filter": "blur(0px)", "duration": .35})
    for k in range(n):
        tk = t + .3 + k * min(.35, dur * .25)
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "rotationY": -100, "y": 40}, {"opacity": 1, "rotationY": 0, "y": 0, "duration": .4, "ease": "back.out(1.4)"})
        K.sfx(tk, "pop", .16)
    return i


def views_pill(K, t, dur, to=10000, icon_="eye", click=None, **p):
    i = K.uid("vp"); b = float(to)
    clk = K.when(click, None) or (t + max(.5, dur * .6))
    inner = (f'<div class="c1a" style="left:0;right:0;top:720px;text-align:center"><span class="c6glass" id="{i}_k" style="position:relative;display:inline-flex;align-items:center;'
             f'gap:14px;padding:12px 30px;border-radius:999px;font-size:36px;border-color:{_rgba(K.th["ac2"], .9)};box-shadow:0 0 24px {_rgba(K.th["ac"], .6)}">'
             f'{icon(p.get("icon", icon_), 42, "#fff", 2.2)}<span id="{i}_v">0</span></span></div>'
             + cursor_click(K, i, clk, CW // 2 + 40, 760, frm=(160, 200)))
    over(K, i, t, dur, inner)
    ft(K, f"#{i}_k", t, {"opacity": 0, "scale": .6, "filter": "blur(8px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .28, "ease": "back.out(1.8)"})
    J(K, f'(function(){{var o={{v:0}};tl.to(o,{{v:{b},duration:{max(.5, clk - t):.2f},ease:"power1.out",onUpdate:function(){{'
         f'var e=document.querySelector("#{i}_v");if(e)e.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t:.3f});}})();')
    ft(K, f"#{i}_k", clk, {"scale": .9}, {"scale": 1, "duration": .3, "ease": "back.out(3)"})
    return i


def clock_card(K, t, dur, text=None, big=None, **p):
    i = K.uid("ck"); ac = K.th["ac"]
    its = words_for(K, t, dur, text)
    ai = next((k for k, x in enumerate(its) if x[2]), len(its) - 1) if its else 0
    lead = its[:max(0, ai - (1 if big is None and ai > 0 and len(its[ai][0]) < 6 else 0))]
    tail = its[len(lead):]
    clock = (f'<svg width="170" height="170" viewBox="0 0 100 100"><defs><radialGradient id="{i}_g" cx="40%" cy="35%"><stop offset="0" stop-color="{_rgba(ac, .75)}"/>'
             f'<stop offset="1" stop-color="{ac}"/></radialGradient></defs><circle cx="50" cy="50" r="46" fill="url(#{i}_g)"/>'
             f'<g id="{i}_h" style="transform-origin:50px 50px"><path d="M50 50 V24" stroke="#fff" stroke-width="6" stroke-linecap="round"/></g>'
             f'<g id="{i}_m" style="transform-origin:50px 50px"><path d="M50 50 H72" stroke="#fff" stroke-width="6" stroke-linecap="round"/></g></svg>')
    lh = "".join(f'<span class="c1w" id="{i}_l{k}">{esc(w)}</span>' for k, (w, _, _) in enumerate(lead))
    bh = "".join(f'<span class="c1w" id="{i}_b{k}" style="{"color:" + ac if a else ""}">{esc(w)}</span>' for k, (w, _, a) in enumerate(tail))
    bw = sum(len(w) + 1 for w, _, _ in tail)
    fs = int(min(84, (CW - 80) / max(1, .5 * bw)))
    inner = (f'<div class="c1a" id="{i}_ck" style="left:{CW // 2 - 85}px;top:280px">{clock}</div>'
             f'<div class="c1a" style="left:30px;right:30px;top:500px;text-align:center;font-family:C6TightR;font-size:34px;color:#9A9DB0">{lh}</div>'
             f'<div class="c1a" style="left:20px;right:20px;top:548px;text-align:center;font-family:C6TightM;font-weight:600;font-size:{fs}px;color:#20222C;letter-spacing:-.02em">{bh}'
             f'<svg width="{min(CW - 80, int(fs * .5 * bw))}" height="24" style="display:block;margin:4px auto 0;overflow:visible"><path id="{i}_u" d="M4 14 Q {min(CW - 80, int(fs * .5 * bw)) / 2:.0f} 4 '
             f'{min(CW - 80, int(fs * .5 * bw)) - 4} 12" fill="none" stroke="{ac}" stroke-width="5" stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg></div>')
    page(K, i, t, dur, inner)
    ft(K, f"#{i}_ck", t, {"x": 260, "scale": .4, "opacity": 0, "filter": "blur(14px)"}, {"x": 0, "scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "expo.out"})
    ft(K, f"#{i}_m", t, {"rotation": -200}, {"rotation": 0, "duration": .8, "ease": "power3.out"})
    ft(K, f"#{i}_h", t, {"rotation": -60}, {"rotation": 0, "duration": .8, "ease": "power3.out"})
    for k, (w, tt, _) in enumerate(lead):
        blur_in(K, f"#{i}_l{k}", max(t + .15, tt))
    for k, (w, tt, _) in enumerate(tail):
        ft(K, f"#{i}_b{k}", max(t + .25, tt), {"opacity": 0, "y": 30, "filter": "blur(10px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    ft(K, f"#{i}_u", max(t + .5, tail[-1][1] + .25 if tail else t + .5), {"attr": {"stroke-dashoffset": 100}}, {"attr": {"stroke-dashoffset": 0}, "duration": .35, "ease": "power2.out"})
    K.sfx(t, "whoosh", .18)
    return i


def select_text(K, t, dur, text="I'd really appreciate it", **p):
    i = K.uid("sx"); ac = K.th["ac"]
    n = len(text); fs = int(min(56, (CW - 80) / max(1, .5 * n)))
    chars = "".join(f'<span id="{i}_c{k}" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(text))
    wpx = int(fs * .5 * n)
    inner = (f'<div class="c1a" style="left:0;right:0;top:500px;text-align:center"><div style="position:relative;display:inline-block;font-family:C6TightM;font-weight:600;'
             f'font-size:{fs}px;color:#5E6070;white-space:nowrap"><div id="{i}_hl" style="position:absolute;left:-6px;top:-4px;bottom:-4px;width:calc(100% + 12px);transform-origin:0 50%;transform:scaleX(0);background:{_rgba(ac, .28)};'
             f'border-radius:6px"></div><span style="position:relative">{chars}</span><span id="{i}_car" style="display:inline-block;width:4px;height:{fs}px;background:{ac};'
             f'vertical-align:middle;margin-left:3px"></span><div id="{i}_hd" style="position:absolute;right:-12px;bottom:-16px;width:18px;height:18px;border-radius:50%;'
             f'background:{ac};opacity:0"></div></div></div>')
    page(K, i, t, dur, inner)
    rate = min(.045, (dur * .45) / max(n, 1))
    for k in range(n):
        st(K, f"#{i}_c{k}", t + .1 + k * rate, {"display": "inline"})
    t1 = t + .15 + n * rate
    ft(K, f"#{i}_hl", t1, {"scaleX": 0}, {"scaleX": 1, "duration": max(.3, min(.6, t + dur - t1 - .2)), "ease": "power2.inOut"})
    ft(K, f"#{i}_hd", t1, {"opacity": 0}, {"opacity": 1, "duration": .1})
    ft(K, f"#{i}_car", t, {"opacity": 1}, {"opacity": 0, "duration": .25, "repeat": max(1, int(dur / .25)), "yoyo": True, "ease": "steps(1)"})
    ft(K, f"#{i}_pg", t, {"scale": 1}, {"scale": 1.04, "duration": dur, "ease": "none"})
    K.sfx(t + .1, "type", .2)
    return i


# ================================================================ transitions (inside the card)
def t_whip(K, T, out_sel=None, in_sel=None, **_):
    if out_sel:
        to(K, out_sel, T - .12, {"y": 240, "filter": "blur(18px)", "duration": .12, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"y": 0, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"y": -320, "filter": "blur(22px)"}, {"y": 0, "filter": "blur(0px)", "duration": .26, "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .1, "whoosh", .22); K.mark(T - .12); K.mark(T)


def t_whiteout(K, T, **_):
    i = K.uid("two"); L = lay(K)
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".5" data-track-index="{K.track()}" style="left:{L["x"]}px;top:{L["y"]}px;'
                 f'width:{L["w"]}px;height:{L["h"]}px;border-radius:{L["r"]}px;z-index:90;background:linear-gradient(165deg,#fff,#E6E8FB);opacity:0"></div>')
    ft(K, f"#{i}", T - .2, {"opacity": 0}, {"opacity": 1, "duration": .2, "ease": "power1.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .3, "ease": "power1.out"})
    K.sfx(T - .2, "whoosh", .15); K.mark(T - .2); K.mark(T)


TRANSITIONS = dict(C1.TRANSITIONS, whip=t_whip, whiteout=t_whiteout, glitch=t_whip, diag=t_whip, blob=t_whiteout, flash=t_whiteout)
DEVICES = {"glass_chips": glass_chips, "tick_count": tick_count, "tag_word": tag_word, "glass_stat": glass_stat, "photo_flip": photo_flip,
           "views_pill": views_pill, "clock_card": clock_card, "select_text": select_text}
OVER_ONLY = {"glass_chips", "tick_count", "tag_word", "glass_stat", "photo_flip", "views_pill"}


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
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
