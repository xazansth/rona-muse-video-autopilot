# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 7 = SKY LAUNCH - the bright SaaS-launch promo look applied to a talking head (research/clippers/clipper7: BREAKDOWN.md,
a 16 s square app promo with no speaker). Everything is airy: a white -> sky-blue stage with soft light blobs, a generated cumulus cloud
bank at the bottom, white 4-point sparkles twinkling, heavy ROUNDED type (Nunito Black, navy on white / white on blue) that builds one
word at a time while the line re-centres like a camera following it, and tidy product UI (search bar + hand cursor, command menu, a
ring of app tiles spinning in, a shortcut being recorded, a black pill CTA growing from a dot).
DEFAULT layout = the speaker PLAIN full frame 1080x1920; the sky stages are short full-screen cut-aways, white glass chips float in on
the shoulder / chest, captions build word by word inside a white glass pill at the lower third (navy rounded type, accent word blue).
Opt-in framing: facecam.json "show": {"layout": "showcase"} = the speaker floats in a big rounded white-rimmed card over the sky (cloud
bank in front of its lower edge, sparkles around it, captions on the clouds under it).
Rebuilt with our own drawn icons / tiles / generated clouds (library/clipper7/clouds.png) - never the reference's product, logos or copy.

facecam.json: "style": "clipper7", "behind": false, "theme": "sky" | "dusk" | "mint", "caption": {"y": 1380} (full frame pill y),
  "show": {"layout": "full" (default) | "showcase"}.

Devices (*word* = accent; full-screen sky stages unless noted):
  sky_title     text, bg "white" | "blue"                        words build in the middle (line re-centres), sparkles pop around
  search_bar    text, items [{t, icon}], click                   glass search bar, hand cursor clicks, types, a command menu drops out
  icon_ring     icons [..], items [..] (menu rows), title         a ring of app tiles spins in around a menu card, then spins away
  shortcut_keys title, keys ["⌘", "K"], done ("Shortcut set!")   heading + a small "Recording..." card, key caps pop, turns to done
  cloud_cta     text, button, icon                               blue sky, the cloud bank rises, title blurs in, a dot grows into a pill
  float_chip    items [{t, icon}], items_at, side "left"|"right"  (over the face) white glass chips float in on the shoulder (beside the card in showcase)
Transitions: wipe (a hard vertical colour wipe with a thin line, also the auto "glitch" / "diag") · zoomblur (auto "blob" / "flash")
  · push · blur · card · cut.   Icons: studio.clipper5 ICON names.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re

from studio import clipper1 as C1
from studio.clipper1 import *                                         # noqa: F401,F403
from studio.clipper1 import _rgba, _fmt_js, _fmt_py                    # noqa: F401
from studio.clipper import esc
from studio.clipper5 import icon, tile, acc_split, ICON                # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLOUDS = os.path.join(ROOT, "library", "clipper7", "clouds.png")
CX, CY, CW, CH = 130, 210, 820, 1250          # showcase: the speaker's card
CAP_Y = 1600                                    # showcase: captions on the clouds under the card
CAP_FULL = 1380                                 # full frame default: captions in a white glass pill at the lower third

FACES = C1.FACES + [("C7Round", "Nunito-VF.ttf", "200 1000"), ("C7Tight", "InterTight-600.ttf", "600")]

_S = dict(C1._D, dark=False, tx="#14213D", mu="#7F8BA6", lf="C7Round", lw=800, af="C7Round", aw=900, nf="C7Round", on="#FFFFFF", pill="#0E0F14")
THEMES = {
    "sky": dict(_S, name="Sky launch (white -> sky blue, navy rounded type, clouds)", bg0="#FFFFFF", bg1="#CFE2FF", ac="#2F7BF5", ac2="#9CC6FF", blue="#3B8EF2"),
    "dusk": dict(_S, name="Dusk launch (white -> lilac, violet accent)", bg0="#FFFFFF", bg1="#E2D6FF", ac="#6B4CF0", ac2="#C4B3FF", blue="#7A5CF2"),
    "mint": dict(_S, name="Mint launch (white -> aqua, teal accent)", bg0="#FFFFFF", bg1="#CFF3EE", ac="#0FA39A", ac2="#8FE8DF", blue="#1BB3A6"),
}


def theme(t):
    if isinstance(t, dict):
        base = THEMES.get(t.get("base", "sky"), THEMES["sky"])
        return dict(base, **{k: v for k, v in t.items() if k != "base"}, id=t.get("base", "sky"))
    return dict(THEMES.get(t or "sky", THEMES["sky"]), id=t or "sky")


def _cfg(K):
    """facecam.json "show" block of the project the Kit renders into"""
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
    """layout "showcase" (opt-in) = the speaker card floating on the sky; default "full" = the speaker plain full frame"""
    return _cfg(K).get("layout") == "showcase"


class Kit(C1.Kit):
    def __init__(self, hf, th="sky", *a, **k):
        super().__init__(hf, th if isinstance(th, dict) else {}, *a, **k)
        self.th = theme(th)
        globals()["CSS"] = _BASE_CSS + (SHOWCASE_CSS if showcase(self) else "")    # facecam reads CSS after creating the Kit


SHOWCASE_CSS = f"""
#facew,#mattew{{left:{CX}px!important;top:{CY}px!important;width:{CW}px!important;height:{CH}px!important;right:auto!important;bottom:auto!important;
  border-radius:64px;overflow:hidden;border:10px solid #fff;box-shadow:0 40px 90px rgba(40,90,170,.32),0 0 0 1px rgba(40,90,170,.08)}}
#facev{{object-position:50% 22%}}
"""
_BASE_CSS = C1.CSS + f"""
.c1bg{{background:linear-gradient(180deg,var(--bg0) 0%,var(--bg1) 100%)}}
.c1bg::before{{content:"";position:absolute;left:-200px;top:-150px;width:900px;height:700px;border-radius:50%;background:#fff;filter:blur(90px);opacity:.9}}
.c1bg::after{{content:"";position:absolute;right:-250px;top:700px;width:800px;height:800px;border-radius:50%;background:var(--ac2);filter:blur(120px);opacity:.45}}
.c7sky{{position:absolute;inset:0;overflow:hidden;background:linear-gradient(180deg,var(--bg0) 0%,var(--bg1) 100%)}}
.c7blue{{position:absolute;inset:0;overflow:hidden;background:linear-gradient(180deg,var(--blue) 0%,var(--ac) 100%)}}
.c7blob{{position:absolute;border-radius:50%;background:#fff;filter:blur(80px)}}
.c7t{{font-family:'C7Round';font-weight:900;letter-spacing:-.015em;line-height:1.08}}
.c7glass{{position:absolute;border-radius:999px;background:rgba(255,255,255,.82);border:1.5px solid #fff;backdrop-filter:blur(14px);
  box-shadow:0 18px 40px rgba(40,90,170,.18),inset 0 1px 0 #fff}}
.c7card{{position:absolute;border-radius:30px;background:rgba(255,255,255,.94);border:1.5px solid #fff;box-shadow:0 30px 70px rgba(40,90,170,.22)}}
.c7cap{{position:absolute;left:0;right:0;top:0;height:0}}
.c7line{{position:absolute;top:{CAP_Y}px;transform:translateY(-50%);white-space:nowrap;opacity:0}}
.c7w{{display:inline-block;margin:0 .12em}}
.c7pill{{display:inline-block;padding:.14em .55em .18em;border-radius:999px;background:rgba(255,255,255,.88);border:1.5px solid #fff;
  box-shadow:0 14px 34px rgba(20,50,110,.28),inset 0 1px 0 #fff}}
"""
CSS = _BASE_CSS + SHOWCASE_CSS

SPARK = '<svg width="{s}" height="{s}" viewBox="0 0 24 24" style="display:block;filter:drop-shadow(0 0 8px {g})"><path d="' + ICON["spark"] + '" fill="{c}"/></svg>'


def spark(s=60, c="#fff", g="rgba(80,150,255,.9)"):
    return SPARK.format(s=s, c=c, g=g)


def _w(text, fs):
    """rough rendered width of Nunito Black text"""
    return sum((.36 if ch in "il.,'!|" else .78 if ch in "mwMW" else .6 if ch.isupper() else .55) for ch in text) * fs + fs * .24


def build_line(K, i, items, cy, fs, color, acc, center=540, cls="c7t", glow="", pill=False):
    """words [(w, time, accent)] appearing one by one; each new word grows from font-size 0, so the centred line re-centres smoothly
    (pill=True: inside a white glass pill that grows with the line)"""
    spans = "".join(f'<span class="c7w" id="{i}_w{k}" style="font-size:0;opacity:0;{"color:" + acc if a else ""}">{esc(w)}</span>'
                    for k, (w, _, a) in enumerate(items))
    if pill:
        spans = f'<span class="c7pill" id="{i}_pl" style="opacity:0">{spans}</span>'
        if items:                                        # the empty pill stays hidden until the first word arrives
            ft(K, f"#{i}_pl", items[0][1], {"opacity": 0, "scale": .85}, {"opacity": 1, "scale": 1, "duration": .2, "ease": "power2.out"})
    html = (f'<div class="c1a {cls}" id="{i}_ln" style="left:0;right:0;top:{cy}px;transform:translateY(-50%);text-align:center;white-space:nowrap;'
            f'font-size:{fs}px;color:{color};{glow}">{spans}</div>')
    for k, (w, tt, a) in enumerate(items):
        ft(K, f"#{i}_w{k}", tt, {"fontSize": 0, "opacity": 0, "filter": "blur(12px)"},
           {"fontSize": fs, "opacity": 1, "filter": "blur(0px)", "duration": .3, "ease": "power3.out"})
    return html


# ================================================================ captions: navy rounded words building on the clouds under the card
def captions_html(K, words, emph=None, y=None, breaks=(), total=None, n=4, cls="", place=None):
    th = K.th
    sc = showcase(K)
    if sc:
        _scene(K, total or (words[-1]["e"] + 1 if words else 1))
    cy = CAP_Y if sc else int(y or CAP_FULL)
    gs = C1.caption_groups(words, emph, breaks, 4)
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
        txt = " ".join(toks); fs = int(max(46, min(78 if sc else 66, (980 if sc else 820) / max(1, _w(txt, 1)))))
        its = [(x, max(a, words[i]["s"] - .03), k == ai) for k, (x, i) in enumerate(zip(toks, g))]
        inner = build_line(K, gid, its, 0, fs, th["tx"], th["ac"], pill=not sc,
                           glow="text-shadow:0 2px 0 rgba(255,255,255,.9),0 6px 20px rgba(255,255,255,.9)" if sc else "")
        els.append(f'<div class="c1a" id="{gid}" style="left:0;top:{cy}px;width:1080px;height:0;opacity:0">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
    html = f'<div class="c7cap cap {cls}" style="{tvars(th)}">{"".join(els)}</div>'
    return {"front": html} if place else html


def _scene(K, total):
    """the cloud bank in front of the card's lower edge + twinkling sparkles around the card (persistent)"""
    if getattr(K, "_sc", False) or not K.hf:
        return
    K._sc = True
    cl = K.media(CLOUDS)
    K.els.append(f'<div class="clip" id="c7clouds" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="left:-260px;top:1330px;width:1600px;'
                 f'height:760px;z-index:4;pointer-events:none"><img src="{cl}" style="width:100%;height:100%;opacity:.97"></div>')
    J(K, f'tl.fromTo("#c7clouds",{{x:-40}},{{x:40,duration:{total:.2f},ease:"none"}},0);')
    rnd = random.Random(3); sp = ""
    pos = [(80, 300), (1000, 420), (60, 1000), (1010, 1180), (980, 190), (110, 1380)]
    for k, (x, y) in enumerate(pos):
        s = rnd.choice([46, 60, 74])
        sp += f'<div id="c7s{k}" style="position:absolute;left:{x - s // 2}px;top:{y - s // 2}px">{spark(s)}</div>'
        J(K, f'tl.fromTo("#c7s{k}",{{scale:.4,opacity:.3,rotation:0}},{{scale:1,opacity:1,rotation:45,duration:{rnd.uniform(.9, 1.5):.2f},yoyo:true,'
             f'repeat:{int(total / 1.1) + 1},ease:"sine.inOut"}},{rnd.uniform(0, .8):.2f});')
    K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{K.track()}" style="inset:0;z-index:4;pointer-events:none">{sp}</div>')


def sky(K, i, blue=False, clouds=False):
    bl = ('<div class="c7blob" style="left:-220px;top:-160px;width:900px;height:640px;opacity:.85"></div>'
          '<div class="c7blob" style="right:-260px;top:520px;width:760px;height:760px;opacity:.35"></div>')
    if blue:
        bl = ('<div class="c7blob" style="left:520px;top:-200px;width:700px;height:520px;opacity:.35"></div>'
              '<div class="c7blob" style="left:-300px;top:1300px;width:900px;height:700px;opacity:.3"></div>')
    cl = (f'<img class="c1a" id="{i}_cl" src="{K.media(CLOUDS)}" style="left:-260px;top:1240px;width:1600px;height:760px">' if clouds else "")
    bg = f"linear-gradient(180deg,{K.th['blue']} 0%,{K.th['ac']} 100%)" if blue else f"linear-gradient(180deg,{K.th['bg0']} 0%,{K.th['bg1']} 100%)"
    return f'<div class="c7sky" style="background:{bg}">{bl}{cl}</div>'


def _sparks(K, i, t, pts, color="#fff"):
    out = ""
    for k, (x, y, s) in enumerate(pts):
        out += f'<div class="c1a" id="{i}_sp{k}" style="left:{x - s // 2}px;top:{y - s // 2}px;opacity:0">{spark(s, color)}</div>'
        ft(K, f"#{i}_sp{k}", t + .1 + k * .07, {"opacity": 0, "scale": 0, "rotation": -90}, {"opacity": 1, "scale": 1, "rotation": 0, "duration": .45, "ease": "back.out(2.4)"})
        ft(K, f"#{i}_sp{k}", t + .6 + k * .07, {"rotation": 0}, {"rotation": 30, "duration": .9, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
    return out


HAND = ('<svg width="86" height="96" viewBox="0 0 30 34"><path d="M10 15V5.5a2 2 0 0 1 4 0V14 M14 13v-2a2 2 0 0 1 4 0v3 M18 13.5a2 2 0 0 1 4 0V15 M22 15a2 2 0 0 1 4 0v6.5'
        'c0 6-3.5 10-9 10h-1.5c-3.5 0-5.5-1.6-7.5-4.6L3.6 20.6a2.1 2.1 0 0 1 3.3-2.5L10 21.5" fill="#fff" stroke="#14213D" stroke-width="1.7" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>')


def hand(K, i, t_click, x, y, frm=(260, 260)):
    hid = f"{i}_hd"
    ft(K, f"#{hid}", t_click - .45, {"x": frm[0], "y": frm[1], "opacity": 0}, {"x": 0, "y": 0, "opacity": 1, "duration": .4, "ease": "power2.out"})
    ft(K, f"#{hid}", t_click, {"scale": 1}, {"scale": .85, "duration": .08, "yoyo": True, "repeat": 1})
    K.sfx(t_click, "pop", .22)
    return f'<div class="c1a" id="{hid}" style="left:{x - 24}px;top:{y - 6}px;z-index:9;filter:drop-shadow(0 8px 10px rgba(20,40,90,.3))">{HAND}</div>'


# ================================================================ devices
def sky_title(K, t, dur, text=None, bg="white", **p):
    i = K.uid("stl"); blue = bg == "blue"
    its = words_for(K, t, dur, text)
    raw = " ".join(w for w, _, _ in its); fs = int(max(70, min(130, 960 / max(1, _w(raw, 1)))))
    col = "#fff" if blue else K.th["tx"]; acc = "#fff" if blue else K.th["ac"]
    inner = sky(K, i, blue) + build_line(K, i, its, 900, fs, col, acc, glow="text-shadow:0 8px 30px rgba(20,60,140,.35)" if blue else "")
    pts = [(170, 760, 70), (930, 700, 56), (880, 1040, 110), (210, 1060, 50), (560, 640, 40)]
    inner += _sparks(K, i, t, pts, "#fff" if blue else K.th["ac"])
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_c", t, {"scale": 1.0}, {"scale": 1.07, "duration": dur, "ease": "none"})
    K.sfx(t, "whoosh", .16)
    return i


def search_bar(K, t, dur, text="search actions", items=None, click=None, **p):
    i = K.uid("sb"); ac = K.th["ac"]
    items = [x if isinstance(x, dict) else {"t": x} for x in (items or [{"t": "Fix grammar", "icon": "pen"}, {"t": "Shorten text", "icon": "layers"},
                                                                       {"t": "Rephrase", "icon": "spark"}, {"t": "Write an essay", "icon": "chat"}])]
    clk = K.when(click, None) or (t + .45)
    t_menu = t + max(.9, min(dur * .55, dur - .7))
    chars = "".join(f'<span id="{i}_c{k}" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(text))
    bar = (f'<div class="c7glass" id="{i}_b" style="left:150px;top:820px;width:780px;height:120px;display:flex;align-items:center;gap:22px;padding:0 36px;'
           f'font-family:C7Tight;font-size:40px;color:{K.th["tx"]}">{icon("search", 44, "#8E99B3", 2.4)}<div>{chars}<span id="{i}_car" style="display:inline-block;'
           f'width:3px;height:44px;background:{ac};vertical-align:middle;margin-left:2px"></span></div></div>')
    rows = "".join(f'<div id="{i}_r{k}" style="display:flex;align-items:center;gap:22px;padding:18px 30px;font-family:C7Tight;font-size:36px;color:{K.th["tx"]};opacity:0;'
                   f'{"background:" + _rgba(ac, .1) + ";border-radius:16px" if k == 0 else ""}">{icon(it.get("icon", "spark"), 40, ac, 2.2)}{esc(it["t"])}</div>'
                   for k, it in enumerate(items))
    menu = (f'<div class="c7card" id="{i}_m" style="left:190px;top:700px;width:700px;padding:26px 24px;opacity:0">'
            f'<div style="display:flex;align-items:center;gap:16px;padding:6px 30px 18px;border-bottom:1.5px solid #E6ECF7;font-family:C7Tight;font-size:30px;color:#9AA5BD">'
            f'{icon("search", 32, "#9AA5BD", 2.4)}{esc(text)}</div>{rows}</div>')
    inner = sky(K, i) + bar + menu + hand(K, i, clk, 560, 900)
    inner += _sparks(K, i, t, [(150, 760, 50), (960, 860, 80), (900, 640, 40)], ac)
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_b", t, {"width": 120, "x": 330, "opacity": 0}, {"width": 780, "x": 0, "opacity": 1, "duration": .4, "ease": "power3.out"})
    rate = min(.05, (t_menu - clk - .3) / max(len(text), 1))
    for k in range(len(text)):
        st(K, f"#{i}_c{k}", clk + .15 + k * rate, {"display": "inline"})
    ft(K, f"#{i}_car", t, {"opacity": 1}, {"opacity": 0, "duration": .25, "repeat": max(1, int(dur / .25)), "yoyo": True, "ease": "steps(1)"})
    K.sfx(clk + .15, "type", .18)
    to(K, f"#{i}_b", t_menu - .05, {"y": -200, "opacity": 0, "scale": .9, "filter": "blur(8px)", "duration": .3, "ease": "power2.in"})
    to(K, f"#{i}_hd", t_menu - .05, {"opacity": 0, "y": -120, "duration": .3})
    ft(K, f"#{i}_m", t_menu, {"opacity": 0, "y": 80, "scale": .9, "filter": "blur(12px)"}, {"opacity": 1, "y": 0, "scale": 1, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    for k in range(len(items)):
        ft(K, f"#{i}_r{k}", t_menu + .12 + k * .07, {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0, "duration": .25, "ease": "power2.out"})
    K.sfx(t_menu, "pop", .2)
    return i


def icon_ring(K, t, dur, icons=None, items=None, title=None, **p):
    i = K.uid("ir"); ac = K.th["ac"]
    icons = list(icons or ["chat", "pen", "globe", "film", "music", "camera", "grid", "mic", "star", "bag", "heart", "bolt", "lock", "rocket"])
    items = list(items or ["Fix grammar", "Shorten text", "Rephrase", "Write an essay"])
    cx, cy, R = 540, 960, 400
    ring = ""
    for k, nm in enumerate(icons):
        a = 2 * math.pi * k / len(icons) - math.pi / 2
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        ring += f'<div class="c1a" style="left:{x - 50:.0f}px;top:{y - 50:.0f}px"><div class="c7ic" id="{i}_t{k}">{tile(nm, 100, k)}</div></div>'
    rows = "".join(f'<div style="display:flex;align-items:center;gap:16px;padding:12px 18px;font-family:C7Tight;font-size:28px;color:{K.th["tx"]}">'
                   f'{icon(["pen", "layers", "spark", "chat", "check"][k % 5], 30, ac, 2.2)}{esc(x)}</div>' for k, x in enumerate(items))
    card = (f'<div class="c7card" id="{i}_k" style="left:{cx - 210}px;top:{cy - 200}px;width:420px;padding:20px 16px">'
            f'<div style="display:flex;align-items:center;gap:12px;padding:6px 18px 14px;border-bottom:1.5px solid #E6ECF7;font-family:C7Tight;font-size:24px;color:#9AA5BD">'
            f'{icon("search", 26, "#9AA5BD", 2.4)}{esc(title or "Search")}</div>{rows}</div>')
    inner = sky(K, i) + f'<div class="c1a" id="{i}_rg" style="left:0;top:0;width:1080px;height:1920px;transform-origin:{cx}px {cy}px">{ring}</div>' + card
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_k", t, {"opacity": 0, "scale": .85, "filter": "blur(10px)"}, {"opacity": 1, "scale": 1, "filter": "blur(0px)", "duration": .35, "ease": "power3.out"})
    ft(K, f"#{i}_rg", t, {"rotation": -120, "scale": .55, "filter": "blur(10px)"}, {"rotation": 0, "scale": 1, "filter": "blur(0px)", "duration": .7, "ease": "expo.out"})
    to(K, f"#{i}_rg", t + .7, {"rotation": 14, "duration": max(.2, dur - 1.0), "ease": "none"})
    if dur > 1.2:
        to(K, f"#{i}_rg", t + dur - .3, {"rotation": 120, "scale": 1.5, "opacity": 0, "filter": "blur(12px)", "duration": .3, "ease": "power2.in"})
    for k in range(len(icons)):
        ft(K, f"#{i}_t{k}", t + .05 + k * .025, {"scale": 0}, {"scale": 1, "duration": .35, "ease": "back.out(2)"})
    K.sfx(t, "whoosh", .22)
    return i


def shortcut_keys(K, t, dur, title="Shortcut your way to *better writing*", keys=("⌘", "K"), done="Shortcut set!", **p):
    i = K.uid("sk"); ac = K.th["ac"]
    ws = acc_split(title)
    th_ = "".join(f'<span class="c1w" id="{i}_w{k}" style="{"color:" + ac if a else ""}">{esc(w)}</span>' for k, (w, a) in enumerate(ws))
    caps = "".join(f'<div id="{i}_k{k}" style="width:78px;height:78px;border-radius:18px;background:linear-gradient(180deg,#FFFFFF,#E9EEF8);border:1.5px solid #D5DDEC;'
                   f'box-shadow:0 5px 0 #C9D3E6,0 10px 18px rgba(40,90,170,.15);display:flex;align-items:center;justify-content:center;font-family:C7Tight;font-size:38px;'
                   f'color:{K.th["tx"]};opacity:0">{esc(kk)}</div>' for k, kk in enumerate(keys))
    card = (f'<div class="c7card" id="{i}_cd" style="left:330px;top:960px;width:420px;height:230px;text-align:center">'
            f'<div style="display:flex;justify-content:center;gap:16px;margin-top:40px">{caps}</div>'
            f'<div id="{i}_rec" style="position:absolute;left:0;right:0;bottom:30px;font-family:C7Tight;font-size:28px;color:#9AA5BD">'
            f'<span id="{i}_dot" style="display:inline-block;width:14px;height:14px;border-radius:50%;background:#FF4D5E;margin-right:10px"></span>Recording...</div>'
            f'<div id="{i}_dn" style="position:absolute;left:0;right:0;bottom:30px;font-family:C7Tight;font-size:28px;color:{ac};opacity:0">{esc(done)}</div></div>')
    inner = (sky(K, i) + f'<div class="c1a c7t" style="left:90px;right:90px;top:690px;text-align:center;font-size:76px;color:{K.th["tx"]}">{th_}</div>' + card)
    emit(K, i, t, dur, inner, stage=False)
    for k in range(len(ws)):
        blur_in(K, f"#{i}_w{k}", t + .05 + k * .06)
    ft(K, f"#{i}_cd", t + .2, {"opacity": 0, "y": 60, "scale": .9}, {"opacity": 1, "y": 0, "scale": 1, "duration": .35, "ease": "back.out(1.5)"})
    ft(K, f"#{i}_dot", t + .3, {"opacity": 1}, {"opacity": .2, "duration": .3, "yoyo": True, "repeat": 5})
    step = min(.35, (dur - 1.0) / max(len(keys), 1))
    for k in range(len(keys)):
        tk = t + .5 + k * step
        ft(K, f"#{i}_k{k}", tk, {"opacity": 0, "scale": .4, "y": -30}, {"opacity": 1, "scale": 1, "y": 0, "duration": .25, "ease": "back.out(2.6)"})
        K.sfx(tk, "type", .2)
    td = t + .5 + len(keys) * step + .1
    to(K, f"#{i}_rec", td, {"opacity": 0, "duration": .12})
    ft(K, f"#{i}_dn", td, {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0, "duration": .25})
    to(K, f"[id^={i}_k]", td, {"backgroundColor": _rgba(ac, .12), "borderColor": ac, "duration": .2})
    K.sfx(td, "pop", .2)
    return i


def cloud_cta(K, t, dur, text="Write *10x* faster.", button="Get started", icon_="bolt", **p):
    i = K.uid("cta")
    its = words_for(K, t, dur, text)
    raw = " ".join(w for w, _, _ in its); fs = int(max(70, min(120, 940 / max(1, _w(raw, 1)))))
    letters = ""
    for k, (w, tt, a) in enumerate(its):
        letters += f'<span class="c1w" id="{i}_w{k}" style="margin:0 .12em">{esc(w)}</span>'
    btn = (f'<div class="c1a" style="left:0;right:0;top:960px;text-align:center"><div id="{i}_b" style="display:inline-flex;align-items:center;gap:16px;height:100px;'
           f'padding:0 46px;border-radius:999px;background:#0E0F14;color:#fff;font-family:C7Tight;font-size:36px;overflow:hidden;white-space:nowrap;'
           f'box-shadow:0 18px 40px rgba(10,20,50,.35)"><span id="{i}_bi">{icon(p.get("icon", icon_), 40, "#fff", 2.2)}</span><span id="{i}_bt">{esc(button)}</span></div></div>')
    inner = (sky(K, i, blue=True, clouds=True) + f'<div class="c1a c7t" style="left:0;right:0;top:760px;text-align:center;font-size:{fs}px;color:#fff;'
             f'text-shadow:0 10px 30px rgba(20,60,140,.35)">{letters}</div>' + btn)
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_cl", t, {"y": 300}, {"y": 0, "duration": min(1.2, dur), "ease": "power3.out"})
    for k, (w, tt, a) in enumerate(its):
        ft(K, f"#{i}_w{k}", max(t + .1, tt), {"opacity": 0, "y": -30, "filter": "blur(16px)", "scale": 1.15},
           {"opacity": 1, "y": 0, "filter": "blur(0px)", "scale": 1, "duration": .4, "ease": "power3.out"})
    tb = t + min(.9, dur * .45)
    ft(K, f"#{i}_b", tb, {"scaleX": .14, "scaleY": .9, "opacity": 0}, {"scaleX": 1, "scaleY": 1, "opacity": 1, "duration": .35, "ease": "expo.out"})
    ft(K, f"#{i}_bt", tb + .2, {"opacity": 0, "x": -20}, {"opacity": 1, "x": 0, "duration": .3})
    K.sfx(t, "whoosh", .2); K.sfx(tb, "pop", .22)
    return i


def float_chip(K, t, dur, items=None, at=None, side="right", **p):
    i = K.uid("fc"); ac = K.th["ac"]
    items = [x if isinstance(x, dict) else {"t": x} for x in (items or [{"t": "New idea", "icon": "spark"}])]
    ts = items_times(K, t, dur, len(items), at, span=.6)
    rows = ""
    for k, it in enumerate(items):
        y = (560 if showcase(K) else 1000) + k * 150         # beside the card / on the shoulder + chest full frame
        pos = f"right:{40 + (k % 2) * 60}px" if side == "right" else f"left:{40 + (k % 2) * 60}px"
        rows += (f'<div class="c7glass" id="{i}_r{k}" style="{pos};top:{y}px;height:112px;padding:0 40px 0 14px;display:flex;align-items:center;gap:20px;opacity:0;'
                 f'font-family:C7Tight;font-size:38px;color:{K.th["tx"]};white-space:nowrap">'
                 f'<div style="width:84px;height:84px;border-radius:50%;background:linear-gradient(145deg,{K.th["ac2"]},{ac});display:flex;align-items:center;'
                 f'justify-content:center;box-shadow:0 0 20px {_rgba(ac, .5)}">{icon(it.get("icon", "spark"), 44, "#fff", 2.3)}</div>{esc(it["t"])}</div>')
    emit(K, i, t, dur, rows, z=30, stage=False)
    for k, tk in enumerate(ts):
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "x": 120 if side == "right" else -120, "scale": .8, "filter": "blur(10px)"},
           {"opacity": 1, "x": 0, "scale": 1, "filter": "blur(0px)", "duration": .35, "ease": "back.out(1.6)"})
        ft(K, f"#{i}_r{k}", tk + .35, {"y": 0}, {"y": -12, "duration": .8, "yoyo": True, "repeat": 3, "ease": "sine.inOut"})
        K.sfx(tk, "pop", .16)
    return i


# ================================================================ transitions
def t_wipe(K, T, **_):
    i = K.uid("twp"); c = K.th["blue"]
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .18:.3f}" data-duration=".4" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden">'
                 f'<div id="{i}_b" style="position:absolute;top:0;bottom:0;left:0;width:1400px;background:linear-gradient(90deg,{c} 0,{c} 92%,#fff 92%,#fff 93%,transparent 93%)"></div></div>')
    ft(K, f"#{i}_b", T - .18, {"x": -1420}, {"x": 1100, "duration": .4, "ease": "power2.inOut"})
    K.sfx(T - .15, "whoosh", .22); K.mark(T - .18); K.mark(T)


def t_zoomblur(K, T, out_sel=None, in_sel=None, **_):
    if out_sel:
        to(K, out_sel, T - .15, {"scale": 1.12, "filter": "blur(20px)", "opacity": .6, "duration": .15, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"scale": 1, "filter": "blur(0px)", "opacity": 1})
    if in_sel:
        ft(K, in_sel, T, {"scale": .88, "filter": "blur(24px)", "opacity": .4}, {"scale": 1, "filter": "blur(0px)", "opacity": 1, "duration": .3, "ease": "expo.out",
                                                                             "immediateRender": False})
    K.sfx(T - .1, "whoosh", .18); K.mark(T)


TRANSITIONS = dict(C1.TRANSITIONS, wipe=t_wipe, zoomblur=t_zoomblur, glitch=t_wipe, diag=t_wipe, blob=t_zoomblur, flash=t_zoomblur)
DEVICES = {"sky_title": sky_title, "search_bar": search_bar, "icon_ring": icon_ring, "shortcut_keys": shortcut_keys, "cloud_cta": cloud_cta, "float_chip": float_chip}
OVER_ONLY = {"float_chip"}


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
