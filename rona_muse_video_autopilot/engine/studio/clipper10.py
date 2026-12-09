# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 10 - "MORPH ISLAND" (research/clippers/clipper10: a 14 s app-flow motion reel shown as a phone mock-up on cream, breakdown
in BREAKDOWN.md), rebuilt with our own shapes / words, never the reference's brand, logo, product names or copy:
  * the speaker PLAIN full frame 1080x1920 (facecam default); the island stages fill the whole screen (short 1-2.5 s cut-aways) and
    every island device has an "over": true variant: a small island pill morphing on the chest over the speaker (use it for most beats)
  * opt-in framing: facecam.json "show": {"layout": "showcase"} puts the whole short in a rounded "phone" window on a cream page with a
    soft drop shadow and a bold call-to-action line under it ("comment 'GUIDE'" + a small sub line), text from facecam.json
    "phone": {"cta": "...", "sub": "...", "paper": "#F6F1DC"} (the "phone" key alone does nothing any more)
  * ONE flat brand colour stage; ONE white / black container in the middle that MORPHS from state to state (app icon -> search bar
    typing -> product card + click -> black toast typing -> black delivery track -> done card -> icon), every morph a size + radius tween
    with a blur crossfade of the content - the "dynamic island" look
  * the brand colour floods out of the icon in a circle; the screen pinches into a pill between beats
  * captions = a black island pill at chest height, white Inter Tight, accent word in the brand colour, popping wider per phrase
  * music-only reference: crisp pops / clicks / type ticks on every morph

Used by studio/facecam.py with facecam.json "style": "clipper10" (+ "theme": tomato | cobalt | jade | plum | ink).
Devices (fn(K, t, dur, **params); icons = studio/clipicons names; text markup *x* = accent):
  island    steps [{kind, ...}], items_at [..] - the morphing container walking through states. kinds:
              icon {icon}  ·  notif {icon, text}  ·  search {text}  ·  card {title, price, rating, icon | img, button, label (after click)}
              toast {text}  ·  track {icon ("scooter"), text}  ·  done {icon, text}  ·  count {from, to, prefix, suffix, text}
            flood (true: starts on the paper colour and floods to the brand colour from the first state)
            over (true: no stage, a smaller island on the chest over the speaker; y = its centre, default 1440; scale, default 1)
  every m_* device below takes over / y / scale too
  m_search  text                       - island: dot -> search bar typing -> dot
  m_card    title, price, rating, icon | img, button, label - dot -> product card, the cursor clicks the button
  m_toast   text                       - dot -> black toast pill typing
  m_track   text, icon                 - dot -> black progress pill, the icon rides a glowing dashed line
  m_count   from, to, prefix, suffix, text - dot -> black pill with a counting number
  m_done    icon, text                 - dot -> white card with a big icon + caps label
Transitions (facecam beat "in" / "out"): flood (brand-colour circle from the centre), pinch (screen pinches out of a pill) + clipper1's
push / blur / card / cut; auto names blob / diag -> flood, glitch / flash -> pinch.

  python -m studio.clipper10 reel [theme]      every device once -> projects/clipper10_reel/out/short.mp4
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re, shutil

from studio import clipper1 as _C1
from studio.clipper1 import *                                    # noqa: F401,F403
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
HOLE = (100, 120, 880, 1440)                                      # the phone window (x, y, w, h) - "show" layout "showcase" only
CY = HOLE[1] + HOLE[3] // 2 - 40                                  # centre line of the island in the phone window
CAP = {"fs": 64, "fs2": 54}                                       # caption sizes (full frame; the phone window uses 54 / 46)


def _show(hf):
    try:
        return json.load(open(os.path.join(os.path.dirname(hf), "facecam.json"), encoding="utf-8")) or {}
    except Exception:
        return {}


def geo(K):
    """(island centre y, scale): full frame = the screen centre at 1.18x, the phone window = its centre at 1x"""
    return (CY, 1.0) if getattr(K, "showcase", False) else (930, 1.18)

FACES = _C1.FACES + [("C10T", "InterTight-800.ttf", "800"), ("C10S", "InterTight-600.ttf", "600"), ("C10R", "InterTight-400.ttf", "400")]

_M = dict(dark=True, tx="#FFFFFF", mu="#FFE2D6", lf="C10S", lw=600, af="C10T", aw=800, nf="C10T", pill="#111111", on="#FFFFFF", paper="#F6F1DC")
THEMES = {
    "tomato": dict(_M, name="Tomato (flat orange-red stage, cream page)", bg0="#E2461B", bg1="#E2461B", ac="#E2461B", ac2="#FF9A6E"),
    "cobalt": dict(_M, name="Cobalt (flat electric blue stage, cream page)", bg0="#2B59F3", bg1="#2B59F3", ac="#2B59F3", ac2="#9DB5FF", mu="#D7E0FF"),
    "jade": dict(_M, name="Jade (flat green stage, cream page)", bg0="#0F9D63", bg1="#0F9D63", ac="#0F9D63", ac2="#7FE3B4", mu="#D3F5E4"),
    "plum": dict(_M, name="Plum (flat violet stage, lilac page)", bg0="#6E37E8", bg1="#6E37E8", ac="#6E37E8", ac2="#C5A8FF", mu="#E6DAFF",
                 paper="#F1EEF8"),
    "ink": dict(_M, name="Ink (near-black stage, lime accent, grey page)", bg0="#151515", bg1="#151515", ac="#C8FF3D", ac2="#E6FFA0",
                mu="#BDBDBD", paper="#ECECEC", pill="#000000"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "tomato", THEMES["tomato"]), id=t or "tomato")


def tvars(th):
    return _C1.tvars(th) + f";--paper:{th.get('paper', '#F6F1DC')};--stage:{th['bg0']}"


CSS = _C1.CSS + """
.c10st{position:absolute;inset:0;background:var(--stage)}
.c10is{position:absolute;overflow:hidden;background:#fff;box-shadow:0 30px 60px rgba(0,0,0,.22)}
.c10ly{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:0}
.c10cap{display:inline-flex;align-items:center;justify-content:center;padding:.33em .74em .41em;border-radius:999px;background:#111;color:#fff;
  font-family:'C10S';font-weight:600;font-size:54px;line-height:1.1;white-space:nowrap;box-shadow:0 18px 40px rgba(0,0,0,.35)}
.c10cap .a{font-family:'C10T';font-weight:800;color:var(--ac2)}
.c10w{display:inline-block;margin:0 .12em}
.c10frame{position:absolute;pointer-events:none}
"""


class Kit(_C1.Kit):
    def __init__(self, hf, th="tomato", *a, **k):
        super().__init__(hf, theme(th), *a, **k)
        fc = _show(hf) if hf and self.face else {}
        self.showcase = (fc.get("show") or {}).get("layout") == "showcase"
        CAP.update(fs=54, fs2=46) if self.showcase else CAP.update(fs=64, fs2=54)
        if self.showcase:                                        # opt-in: the phone window on the paper page + the call-to-action line
            cfg = fc.get("phone") or {}
            self.els.append(frame_html(self.th, cfg.get("cta", "comment 'GUIDE'"), cfg.get("sub", "I'll send you the free guide."),
                                       cfg.get("paper")))


def frame_html(th, cta, sub, paper=None):
    x, y, w, h = HOLE; pp = paper or th.get("paper", "#F6F1DC")
    return (f'<div class="c10frame" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:64px;z-index:95;'
            f'box-shadow:22px 34px 40px rgba(60,40,10,.38),0 0 0 3000px {pp}"></div>'
            f'<div class="c10frame" style="left:40px;right:40px;top:{y + h + 46}px;z-index:96;text-align:center;font-family:C10T;font-weight:800;'
            f'font-size:{min(84, int(1800 / max(len(cta), 1)))}px;line-height:1.05;color:#111;letter-spacing:-.01em">{esc(cta)}</div>'
            f'<div class="c10frame" style="left:40px;right:40px;top:{y + h + 150}px;z-index:96;text-align:center;font-family:C10S;font-weight:600;'
            f'font-size:36px;color:#3A3A3A">{esc(sub)}</div>')


def ico(K, name, size, color="var(--ac)", sw=1.9, style=""):
    if is_icon(name) or not name:
        return _icon(name or "sparkle", size, color, sw, style=style)
    return K.emoji(name, size, style)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True, paper=False):
    bg = f'<div class="c10st" id="{i}_bg" style="{"background:var(--paper)" if paper else ""}"></div>' if stage else ""
    body = f'<div class="c1cam" id="{i}_c">{inner}</div>' if cam else inner
    K.els.append(f'<div id="{i}" class="clip c1" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                 f'style="z-index:{z};{tvars(K.th)};{style}">{bg}{body}</div>')
    K.mark(t)
    return i


def plain(text):
    return re.sub(r"\*", "", text or "")


def typed(K, i, key, text, t0, per=.04):
    for k in range(len(text)):
        st(K, f"#{i}_{key}{k}", t0 + k * per, {"display": "inline"})
    return "<span>" + "".join(f'<span id="{i}_{key}{k}" style="display:none">{esc(ch)}</span>' for k, ch in enumerate(text)) + "</span>"


# ================================================================ the morphing island
SIZES = {"dot": (110, 110, 55, "#fff"), "icon": (230, 230, 64, "#fff"), "notif": (760, 150, 75, "#fff"), "search": (780, 132, 66, "#fff"),
         "card": (640, 720, 64, "#fff"), "toast": (820, 150, 75, "#111"), "track": (820, 170, 85, "#111"), "done": (580, 440, 60, "#fff"),
         "count": (660, 270, 135, "#111"), "app": (240, 240, 66, "#111")}


def _layer(K, i, k, s, t0, nxt):
    """content of state k -> html (+ its own timeline)"""
    kind = s.get("kind", "icon"); per = .045
    if kind in ("icon", "app"):
        col = "#fff" if kind == "app" else "var(--ac)"
        return ico(K, s.get("icon", "bag"), 130, "var(--ac)" if kind == "app" else col, 1.9)
    if kind == "notif":
        return (f'<div style="display:flex;align-items:center;gap:22px;padding:0 36px;width:100%">'
                f'<div style="flex:none;width:86px;height:86px;border-radius:24px;background:var(--ac);display:flex;align-items:center;justify-content:center">'
                f'{ico(K, s.get("icon", "bell"), 52, "#fff", 2)}</div><div style="font-family:C10S;font-size:42px;line-height:1.15;color:#111">'
                f'{esc(plain(s.get("text", "")))}</div></div>')
    if kind == "search":
        txt = plain(s.get("text", "search"))
        per = max(.03, min(.09, (nxt - t0 - .5) / max(len(txt), 1)))
        return (f'<div style="display:flex;align-items:center;gap:24px;padding:0 40px;width:100%">{ico(K, "search", 54, "#555", 2.4)}'
                f'<div style="flex:1;font-family:C10S;font-size:46px;color:#111;white-space:nowrap;overflow:hidden">{typed(K, i, f"s{k}_", txt, t0 + .35, per)}'
                f'<span id="{i}_cr{k}" style="display:inline-block;width:4px;height:46px;vertical-align:-6px;margin-left:4px;background:var(--ac)"></span></div>'
                f'{ico(K, "mic", 50, "var(--ac)", 2.2)}</div>')
    if kind == "card":
        vis = (f'<img src="{K.media(s["img"])}" style="max-width:420px;max-height:330px;filter:drop-shadow(0 20px 24px rgba(0,0,0,.25))">' if s.get("img") else
               f'<div style="width:320px;height:320px;border-radius:50%;background:radial-gradient(circle at 40% 35%,#fff,{_rgba(K.th["ac"], .18)} 70%);'
               f'display:flex;align-items:center;justify-content:center">{ico(K, s.get("icon", "bag"), 190, "var(--ac)", 1.5)}</div>')
        btn = s.get("button", "ADD")
        return (f'<div style="position:absolute;inset:0;padding:44px 50px">'
                f'<div style="height:350px;display:flex;align-items:center;justify-content:center">{vis}</div>'
                f'<div style="margin-top:20px;font-family:C10T;font-size:52px;color:#111">{esc(plain(s.get("title", "Product")))}</div>'
                f'<div style="margin-top:14px;display:flex;align-items:center;justify-content:space-between">'
                f'<span style="font-family:C10T;font-size:56px;color:#111">{esc(s.get("price", ""))}</span>'
                + (f'<span style="padding:8px 18px;border-radius:12px;background:#1FAE55;color:#fff;font-family:C10T;font-size:30px">★ {esc(s.get("rating"))}</span>'
                   if s.get("rating") else "") + '</div>'
                f'<div id="{i}_bt{k}" style="position:absolute;right:50px;bottom:44px;padding:16px 40px;border-radius:18px;border:3px solid #1FAE55;'
                f'color:#1FAE55;font-family:C10T;font-size:36px;background:#fff"><span id="{i}_b1{k}">{esc(btn)}</span>'
                f'<span id="{i}_b2{k}" style="display:none">{esc(s.get("label") or btn)}</span></div>'
                f'<div id="{i}_cu{k}" style="position:absolute;right:40px;bottom:-10px;opacity:0;z-index:3">{CURSOR}</div></div>')
    if kind == "toast":
        txt = plain(s.get("text", "On its way")).upper()
        per = max(.025, min(.07, (nxt - t0 - .5) / max(len(txt), 1)))
        return (f'<div style="font-family:C10T;font-size:42px;letter-spacing:.05em;color:#fff;white-space:nowrap">{typed(K, i, f"t{k}_", txt, t0 + .35, per)}</div>')
    if kind == "track":
        dots = "".join(f'<i style="position:absolute;left:{70 + j * 64}px;top:83px;width:14px;height:4px;border-radius:2px;background:#4CFF7A;'
                       f'box-shadow:0 0 8px #4CFF7A"></i>' for j in range(10))
        return (f'<div style="position:absolute;inset:0">{dots}'
                f'<i style="position:absolute;left:60px;top:76px;width:18px;height:18px;border-radius:50%;background:#4CFF7A;box-shadow:0 0 14px #4CFF7A"></i>'
                f'<i style="position:absolute;right:60px;top:76px;width:18px;height:18px;border-radius:50%;border:3px solid #4CFF7A"></i>'
                f'<div id="{i}_rd{k}" style="position:absolute;left:60px;top:28px">{ico(K, s.get("icon", "scooter"), 100, "#FFD24A", 2)}</div>'
                + (f'<div style="position:absolute;left:0;right:0;bottom:-58px;text-align:center;font-family:C10T;font-size:30px;color:#fff">{esc(plain(s["text"]))}</div>'
                   if s.get("text") else "") + '</div>')
    if kind == "done":
        return (f'<div style="text-align:center">{ico(K, s.get("icon", "check"), 190, "var(--ac)", 1.7, "margin:0 auto")}'
                f'<div style="margin-top:26px;font-family:C10T;font-size:48px;letter-spacing:.02em;color:#111">{esc(plain(s.get("text", "Done")).upper())}</div></div>')
    if kind == "count":
        a = float(s.get("from", 0)); b = float(s.get("to", 100)); dec = 2 if "." in str(s.get("to", "")) else 0
        J(K, f'(function(){{var f={_fmt_js(dec, ",")};var o={{v:{a}}};tl.to(o,{{v:{b},duration:{max(.4, min(1.2, nxt - t0 - .6)):.2f},ease:"power2.out",onUpdate:function(){{'
             f'var e=document.querySelector("#{i}_v{k}");if(e)e.textContent=f(o.v);}}}},{t0 + .3:.3f});}})();')
        return (f'<div style="text-align:center;color:#fff"><div style="font-family:C10T;font-size:120px;line-height:1;font-variant-numeric:tabular-nums">'
                f'{esc(s.get("prefix", ""))}<span id="{i}_v{k}">{_fmt_py(a, dec, ",")}</span>{esc(s.get("suffix", ""))}</div>'
                + (f'<div style="margin-top:10px;font-family:C10S;font-size:32px;color:rgba(255,255,255,.75)">{esc(plain(s["text"]))}</div>' if s.get("text") else "")
                + '</div>')
    return ""


def island(K, t, dur, steps=(), at=None, flood=False, intro=True, outro=True, over=False, y=None, scale=None, **p):
    """one container morphing from state to state on the brand-colour stage (over: a small island on the chest, no stage)"""
    i = K.uid("is"); steps = [s if isinstance(s, dict) else {"kind": s} for s in (steps or [{"kind": "icon"}])]
    n = len(steps)
    CY, sc = geo(K)
    if over:
        CY, sc, flood = (y or 1440), (scale or 1.0), False
    elif y:
        CY = y
    lead = .32 if intro else .02
    ts = items_times(K, t, dur, n, at, lead=lead, span=.8)
    if not at:                                                    # spread evenly over the beat
        span = dur - lead - (.35 if outro else .1)
        ts = [t + lead + k * span / n for k in range(n)]
    ends = ts[1:] + [t + dur - (.3 if outro else 0)]
    layers = "".join(f'<div class="c10ly" id="{i}_l{k}">{_layer(K, i, k, s, ts[k], ends[k])}</div>' for k, s in enumerate(steps))
    w0, h0, r0, c0 = SIZES["dot"] if intro else SIZES[steps[0].get("kind", "icon")]
    box = (f'<div class="c10is" id="{i}_b" style="left:{540 - w0 / 2:.0f}px;top:{CY - h0 / 2:.0f}px;width:{w0}px;height:{h0}px;border-radius:{r0}px;'
           f'background:{c0}">{layers}</div>')
    fl = (f'<div class="c1a" id="{i}_fl" style="left:{540 - 1400}px;top:{CY - 1400}px;width:2800px;height:2800px;border-radius:50%;background:var(--stage)"></div>'
          if flood else "")
    sh = "filter:drop-shadow(0 18px 30px rgba(0,0,0,.35))" if over else ""
    inner = f'<div class="c1a" style="inset:0;transform:scale({sc});transform-origin:540px {CY}px;{sh}">{fl + box}</div>' if sc != 1 or over else fl + box
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over, paper=flood)
    if over:
        K.hide_caps(t, t + dur)
    if intro:
        ft(K, f"#{i}_b", t, {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1, "duration": .28, "ease": "back.out(2.2)"})
    for k, s in enumerate(steps):
        kind = s.get("kind", "icon"); w, h, r, c = SIZES.get(kind, SIZES["icon"]); tk = ts[k]
        to(K, f"#{i}_b", tk - (.04 if k or intro else 0), {"left": 540 - w / 2, "top": CY - h / 2, "width": w, "height": h, "borderRadius": r, "backgroundColor": c,
                                                             "duration": .42 if (k or intro) else .01, "ease": "expo.inOut"})
        if k:
            to(K, f"#{i}_l{k - 1}", tk - .04, {"opacity": 0, "filter": "blur(12px)", "scale": .9, "duration": .16})
        ft(K, f"#{i}_l{k}", tk + .16, {"opacity": 0, "filter": "blur(14px)", "scale": 1.08}, {"opacity": 1, "filter": "blur(0px)", "scale": 1, "duration": .26, "ease": "power2.out"})
        K.sfx(tk, "pop", .18)
        if kind == "card":
            tc = s.get("click")
            tc = K.when(tc, None) if tc is not None else tk + max(.7, (ends[k] - tk) * .65)
            ft(K, f"#{i}_cu{k}", tc - .35, {"opacity": 0, "x": 140, "y": 160}, {"opacity": 1, "x": 0, "y": 0, "duration": .32, "ease": "power2.out"})
            ft(K, f"#{i}_bt{k}", tc, {"scale": 1}, {"scale": .88, "duration": .08, "yoyo": True, "repeat": 1})
            to(K, f"#{i}_bt{k}", tc + .05, {"backgroundColor": "#1FAE55", "color": "#fff", "duration": .1})
            st(K, f"#{i}_b1{k}", tc + .06, {"display": "none"}); st(K, f"#{i}_b2{k}", tc + .06, {"display": "inline"})
            K.sfx(tc, "pop", .24)
        if kind == "search":
            ft(K, f"#{i}_cr{k}", tk, {"opacity": 1}, {"opacity": 0, "duration": .28, "repeat": max(1, int((ends[k] - tk) / .28)), "yoyo": True, "ease": "steps(1)"})
            K.sfx(tk + .35, "type", .12)
        if kind == "toast":
            K.sfx(tk + .35, "type", .1)
        if kind == "track":
            ft(K, f"#{i}_rd{k}", tk + .3, {"x": 0}, {"x": 560, "duration": max(.5, ends[k] - tk - .45), "ease": "power1.inOut"})
            ft(K, f"#{i}_rd{k}", tk + .3, {"y": 0}, {"y": -6, "duration": .12, "yoyo": True, "repeat": max(1, int((ends[k] - tk) / .12)), "ease": "sine.inOut"})
        if kind in ("done", "icon", "app") and k:
            ft(K, f"#{i}_b", tk + .42, {"scale": 1.08}, {"scale": 1, "duration": .3, "ease": "back.out(2.5)"})
    J(K, f'tl.fromTo("#{i}_b",{{y:-10}},{{y:10,duration:.9,yoyo:true,repeat:{max(1, int(dur / .9))},ease:"sine.inOut"}},{t:.3f});')   # never a frozen frame
    if flood:
        tf = ts[0] + min(.45, max(.15, dur * .2)); df = min(.5, max(.3, dur * .3))
        ft(K, f"#{i}_fl", tf, {"scale": 0}, {"scale": 1, "duration": df, "ease": "power2.in"})
        K.sfx(tf, "whoosh", .2)
    if outro:
        te = t + dur - .3
        to(K, f"#{i}_l{n - 1}", te, {"opacity": 0, "filter": "blur(10px)", "duration": .12})
        to(K, f"#{i}_b", te, {"left": 540 - 55, "top": CY - 55, "width": 110, "height": 110, "borderRadius": 55, "duration": .22, "ease": "expo.in"})
        to(K, f"#{i}_b", te + .2, {"scale": 0, "duration": .08})
    return i


def _one(kind):
    def f(K, t, dur, **p):
        s = dict(p, kind=kind)
        kw = {k: s.pop(k) for k in ("over", "y", "scale") if k in s}
        s.pop("head", None)
        return island(K, t, dur, steps=[s], **kw)
    f.__name__ = "m_" + kind
    return f


m_search, m_card, m_toast, m_track, m_count, m_done = (_one(k) for k in ("search", "card", "toast", "track", "count", "done"))


# ================================================================ captions: a black island pill
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    return min(980, len(txt) * .54 * CAP["fs"] + 100), CAP["fs"] - 8, CAP["fs"] - 8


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
        fs = CAP["fs"] if len(" ".join(toks)) <= 22 else CAP["fs2"]
        inner = "".join(f'<span class="c10w{" a" if k == ai else ""}" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks))
        inner = f'<span class="c10cap" id="{gid}p" style="font-size:{fs}px">{inner}</span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c1g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c1g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        ft(K, f"#{gid}p", a, {"scaleX": .35, "scaleY": .8, "filter": "blur(6px)"}, {"scaleX": 1, "scaleY": 1, "filter": "blur(0px)", "duration": .3, "ease": "expo.out"})
        for k, i in enumerate(g):
            tt = max(a + .06, words[i]["s"] - 0.03)
            ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 10, "filter": "blur(6px)"}, {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": .14})
    if place:
        return {k: f'<div class="c1cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_flood(K, T, out_sel=None, in_sel=None, **_):
    """the brand colour floods out from the centre in a circle, then opens on the next shot"""
    i = K.uid("tf"); cy = geo(K)[0]
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".46" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;'
                 f'{tvars(K.th)}"><div id="{i}_c" style="position:absolute;left:{540 - 1300}px;top:{cy - 1300}px;width:2600px;height:2600px;border-radius:50%;'
                 f'background:var(--stage)"></div></div>')
    ft(K, f"#{i}_c", T - .2, {"scale": 0}, {"scale": 1, "duration": .2, "ease": "power2.in"})
    to(K, f"#{i}_c", T, {"scale": 0, "duration": .26, "ease": "power2.out"})
    K.sfx(T - .2, "whoosh", .18); K.mark(T - .2); K.mark(T)


def t_pinch(K, T, out_sel=None, in_sel=None, **_):
    """the outgoing shot pinches into a pill, the next one opens out of a pill"""
    if out_sel:
        to(K, out_sel, T - .18, {"clipPath": f"inset(44% 30% 44% 30% round 200px)", "duration": .18, "ease": "power3.in"})
        st(K, out_sel, T + .01, {"clipPath": "inset(0% 0% 0% 0% round 0px)"})
    if in_sel:
        ft(K, in_sel, T, {"clipPath": "inset(44% 30% 44% 30% round 200px)"}, {"clipPath": "inset(0% 0% 0% 0% round 0px)", "duration": .3, "ease": "expo.out",
                                                                             "immediateRender": False})
    K.sfx(T - .12, "pop", .18); K.mark(T - .18); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, flood=t_flood, pinch=t_pinch, blob=t_flood, diag=t_flood, glitch=t_pinch, flash=t_pinch)

OWN = {"island": island, "m_search": m_search, "m_card": m_card, "m_toast": m_toast, "m_track": m_track, "m_count": m_count, "m_done": m_done}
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


REEL = [
    ("island", {"flood": True, "steps": [{"kind": "icon", "icon": "bag"}, {"kind": "notif", "icon": "bell", "text": "Your order is ready to track"},
                                          {"kind": "search", "text": "ramen bowl"}], "dur": 4.5}),
    ("m_card", {"title": "Ramen bowl", "price": "$12", "rating": "4.8", "icon": "food", "button": "ADD", "label": "ADDED", "dur": 2.6}),
    ("m_toast", {"text": "Your order is on the way", "dur": 2.4}),
    ("m_track", {"icon": "scooter", "dur": 2.6}),
    ("m_count", {"from": 0, "to": 12, "suffix": " min", "text": "until it arrives", "dur": 2.2}),
    ("m_done", {"icon": "check", "text": "Delivered", "dur": 2.0}),
]


def reel(th="tomato"):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper10_reel"
    hf = os.path.join(ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)                                     # plain full screen (the phone page is opt-in for facecam)
    t = 0.0; cuts = []
    for k, (kind, prm) in enumerate(REEL):
        prm = dict(prm); d = prm.pop("dur")
        call(K, kind, t, d, prm)
        t += d
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=118)
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, None, bed, -16, None, [], sfx)
    K.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    page(hf, {"faces": FACES, "css": CSS}, W, H, total, K.els, K.js)
    json.dump({"total": total, "fps": 30, "cuts": cuts, "fx": sorted(set(K.marks))}, open(os.path.join(hf, "short.json"), "w"))
    shorts.render(slug); shorts.sheet(slug)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = _ys.argv[1:]
    if a and a[0] == "reel":
        reel(a[1] if len(a) > 1 else "tomato")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
