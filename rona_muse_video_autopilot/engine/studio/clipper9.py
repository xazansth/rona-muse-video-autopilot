# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 9 - "EMBER GLASS" (research/clippers/clipper9: a 27 s agency talking-head reel, breakdown in BREAKDOWN.md), rebuilt with our
own shapes / words, never the reference's brand, logo, people or copy:
  * warm cinematic grade on the speaker (amber / brown, soft vignette) and near-black stages lit by an orange glow from below
  * captions = ONE frosted orange glass plaque over the chest carrying the whole phrase (2 lines, bold white Plus Jakarta Sans), unfolding
    in with a digital split; the accent word glows amber
  * opener: the speaker seen in black & white on a camera monitor (REC, timecode, guides, meters), the monitor pushes in and turns colour
  * an orange light flare (bokeh star + glow) wipes between face and graphics
  * graphics: a glass numeral tile that morphs into a tall glowing card (typed title + step dashes), an AI prompt bar typing on a soft
    peach stage, a dark glass dashboard window with a counting amount and a line drawn by an arrow cursor, amber HUD panels popping in
    BEHIND the speaker (person matte)
  * pacing: 3-4 s face beats, 1.5-3 s graphics, music bed + whooshes on every flare

Used by studio/facecam.py with facecam.json "style": "clipper9" (+ "theme": ember | gold | crimson). Every clipper1 device still works
(dark theme restyles it); the signature devices below make the look. Text markup *x* = accent.
  monitor_open  rec ("REC"), iso, label - the speaker in B&W on a camera monitor, pushes in to full screen + colour (facecam only;
                put it on the first ~1.5 s, "out": "cut" - an intro, the only long full-screen moment)
  num_morph     num ("1"), title, sub, steps (3), step (1), over, y - glass numeral tile -> morphs into a tall glowing card, title + sub
                typed; "over": true = a small tile at the chest morphing into a lower-third glass card over the speaker
  prompt_bar    text, over, y - white AI prompt bar types on a peach stage, send button pulses, bar flies off; "over": true = only the
                bar (warm glow under it) at the lower third over the speaker
  glass_chart   from, to, prefix ("$"), dec, change ("+24.6%"), label, over, y - dark glass window: amount counts, a line draws behind
                an arrow cursor; "over": true = a compact glass window at the chest
Pacing (Rona, 2026-10-19: "let the video breathe"): the speaker stays full frame ~55-65 % of the time; most devices are accents OVER
the face ("over": true, hud_panels, glass_plaque, glass_counter / stack_list / word_box over); full-screen cut-aways are short (~1-2.5 s),
max ~1 per 6-8 s, never two in a row.
  hud_panels    n (5), seed - amber HUD screens pop in BEHIND the speaker (over the face; needs "behind": true for the depth)
  glass_plaque  text, sub - a big glass plaque statement over the chest (over the face, captions hidden)
Transitions (facecam beat "in" / "out"): flare (orange light flare) + clipper1's push / blur / card / cut; the auto names blob / flash /
diag / glitch -> flare.

  python -m studio.clipper9 reel [theme]      every signature device once -> projects/clipper9_reel/out/short.mp4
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

FACES = _C1.FACES + [("C9Jak", "PlusJakartaSans-800.ttf", "800"), ("C9JakS", "PlusJakartaSans-600.ttf", "600"),
                     ("C9JakR", "PlusJakartaSans-400.ttf", "400")]

_E = dict(dark=True, tx="#FFFFFF", lf="C9JakS", lw=600, af="C9Jak", aw=800, nf="C9Jak", on="#1A0B03")
THEMES = {
    "ember": dict(_E, name="Ember glass (warm black, orange glow)", bg0="#3B1606", bg1="#050302", ac="#FF8A1F", ac2="#FFC27A", mu="#C9A58A",
                  pill="#2A1408", warm="#FF7A12"),
    "gold": dict(_E, name="Gold glass (warm black, amber gold)", bg0="#3A2606", bg1="#050402", ac="#F5B53C", ac2="#FFE2A0", mu="#C9B48A",
                 pill="#2A1E08", warm="#F2A21E"),
    "crimson": dict(_E, name="Crimson glass (black, red-orange)", bg0="#3E0D08", bg1="#050202", ac="#FF4D2E", ac2="#FFB09A", mu="#C99A90",
                    pill="#2A0C08", warm="#FF3D1F"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    return dict(THEMES.get(t or "ember", THEMES["ember"]), id=t or "ember")


def tvars(th):
    return _C1.tvars(th) + f";--warm:{th.get('warm', th['ac'])};--wg:{_rgba(th.get('warm', th['ac']), .55)}"


CSS = _C1.CSS + """
.c9st{position:absolute;inset:0;overflow:hidden;background:radial-gradient(120% 60% at 50% 105%,var(--bg0) 0%,var(--bg1) 70%)}
.c9glow{position:absolute;left:-200px;right:-200px;bottom:-500px;height:1100px;border-radius:50%;background:var(--warm);filter:blur(160px);opacity:.42}
.c9grain{position:absolute;inset:0;opacity:.07;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='180' height='180' filter='url(%23n)'/></svg>")}
.c9plq{display:inline-block;max-width:900px;padding:24px 44px 30px;border-radius:36px;white-space:normal;text-align:center;
  background:linear-gradient(160deg,rgba(255,170,90,.46),rgba(140,50,10,.38));border:2px solid rgba(255,214,176,.6);
  box-shadow:0 0 50px var(--wg),0 24px 60px rgba(0,0,0,.45),inset 0 2px 0 rgba(255,255,255,.45),inset 0 -12px 30px rgba(120,30,0,.25);
  backdrop-filter:blur(16px) saturate(1.3);font-family:'C9Jak';font-weight:800;font-size:62px;line-height:1.1;color:#fff;
  text-shadow:0 2px 10px rgba(80,20,0,.45)}
.c9plq .a{color:var(--ac2);text-shadow:0 0 24px var(--acg),0 2px 10px rgba(80,20,0,.4)}
.c9w{display:inline-block;margin:0 .12em}
.c9card{position:absolute;border-radius:56px;background:linear-gradient(180deg,rgba(40,18,6,.92),rgba(14,6,2,.96));
  box-shadow:0 0 0 2.5px var(--ac),0 0 60px var(--wg),inset 0 0 60px rgba(255,120,30,.12)}
.c9mono{font-family:'C1Mono';font-weight:500}
#facev,#mz video{filter:contrast(1.06) saturate(1.12) sepia(.16) brightness(.98)}
.c9warm{position:absolute;inset:0;pointer-events:none;background:radial-gradient(125% 80% at 50% 45%,rgba(0,0,0,0) 62%,rgba(30,8,0,.5) 100%)}
"""


class Kit(_C1.Kit):
    def __init__(self, hf, th="ember", *a, **k):
        super().__init__(hf, theme(th), *a, **k)
        if hf and self.face:                                       # facecam: warm grade + vignette on the speaker (under captions)
            self.els.append('<div class="c9warm" style="z-index:8"></div>')   # above the matte (z 6) so the person is graded too


def ico(K, name, size, color="var(--ac)", sw=1.8, style=""):
    if is_icon(name) or not name:
        return _icon(name or "sparkle", size, color, sw, style=style)
    return K.emoji(name, size, style)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True, light=False):
    bg = ""
    if stage:
        bg = (f'<div class="c9st"><div class="c9glow" id="{i}_gl"></div><div class="c9grain"></div></div>' if not light else
              f'<div class="c1a" style="inset:0;background:radial-gradient(100% 70% at 50% 40%,#FFF4EA,#FFB98A 70%,#F4864A)"><div class="c9grain"></div></div>')
        if not light:
            ft(K, f"#{i}_gl", t, {"x": -80, "opacity": .3}, {"x": 80, "opacity": .5, "duration": max(dur, .3), "ease": "sine.inOut"})
    body = f'<div class="c1cam" id="{i}_c">{inner}</div>' if cam else inner
    K.els.append(f'<div id="{i}" class="clip c1" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{K.track()}" '
                 f'style="z-index:{z};{tvars(K.th)};{style}">{bg}{body}</div>')
    K.mark(t)
    return i


def typed(K, i, key, text, t0, per=.035):
    """-> html spans typed in one by one from t0 (display none -> inline)"""
    for k in range(len(text)):
        st(K, f"#{i}_{key}{k}", t0 + k * per, {"display": "inline"})
    return "".join(f'<span id="{i}_{key}{k}" style="display:none">{esc(ch)}</span>' for k, ch in enumerate(text))


def plain(text):
    return re.sub(r"\*", "", text or "")


# ================================================================ devices
def monitor_open(K, t, dur, rec="REC", iso="ISO 800  1/50  f2.8", label=None, **p):
    """the speaker in black & white on a camera monitor, the monitor pushes in to full screen + colour"""
    i = K.uid("mo")
    if not K.face:
        print("[clipper9] monitor_open needs the face video (facecam)"); return None
    mw, mh = 600, 1066; x0, y0 = 240, 380
    rnd = random.Random(7)
    meters = "".join(f'<i id="{i}_m{k}" style="position:absolute;left:{20 + k * 16}px;bottom:0;width:10px;height:{rnd.randint(20, 90)}px;'
                     f'background:linear-gradient(0deg,#7CFF6B,#FFE45C 70%,#FF5A3A);transform-origin:50% 100%"></i>' for k in range(10))
    hist = "".join(f'<i style="position:absolute;left:{k * 9}px;bottom:0;width:7px;height:{int(10 + 60 * math.exp(-((k - 18) / 8) ** 2) + rnd.uniform(0, 8))}px;'
                   f'background:rgba(255,255,255,.55)"></i>' for k in range(40))
    br = "".join(f'<path d="{d}" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="4"/>' for d in
                 ("M30 90 V30 H90", f"M{mw - 90} 30 H{mw - 30} V90", f"M30 {mh - 90} V{mh - 30} H90", f"M{mw - 90} {mh - 30} H{mw - 30} V{mh - 90}"))
    scr = (f'<div class="c1a" id="{i}_s" style="left:{x0}px;top:{y0}px;width:{mw}px;height:{mh}px;overflow:hidden;border-radius:6px;transform-origin:50% 50%;'
           f'box-shadow:0 0 0 14px #121212,0 0 0 16px #2A2A2A,0 50px 120px rgba(0,0,0,.8)">'
           f'<video id="{i}_v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-media-start="{t:.3f}" data-track-index="{K.track()}" muted playsinline '
           f'src="{K.face}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.15) brightness(.95)"></video>'
           f'<div id="{i}_ui" style="position:absolute;inset:0">'
           f'<svg style="position:absolute;inset:0" width="{mw}" height="{mh}">{br}<line x1="{mw / 3:.0f}" y1="0" x2="{mw / 3:.0f}" y2="{mh}" stroke="rgba(255,255,255,.18)"/>'
           f'<line x1="{2 * mw / 3:.0f}" y1="0" x2="{2 * mw / 3:.0f}" y2="{mh}" stroke="rgba(255,255,255,.18)"/>'
           f'<line x1="0" y1="{mh / 3:.0f}" x2="{mw}" y2="{mh / 3:.0f}" stroke="rgba(255,255,255,.18)"/><line x1="0" y1="{2 * mh / 3:.0f}" x2="{mw}" y2="{2 * mh / 3:.0f}" '
           f'stroke="rgba(255,255,255,.18)"/></svg>'
           f'<div class="c9mono" style="position:absolute;left:40px;top:44px;font-size:26px;color:#fff;display:flex;gap:14px;align-items:center">'
           f'<i id="{i}_rd" style="display:block;width:20px;height:20px;border-radius:50%;background:#FF3B30"></i>{esc(rec)}</div>'
           f'<div class="c9mono" id="{i}_tc" style="position:absolute;right:40px;top:44px;font-size:26px;color:#fff">00:00:00:00</div>'
           f'<div class="c9mono" style="position:absolute;left:40px;bottom:44px;font-size:22px;color:rgba(255,255,255,.85)">{esc(iso)}</div>'
           f'<div style="position:absolute;right:40px;bottom:40px;width:360px;height:80px">{hist}</div>'
           f'<div style="position:absolute;left:40px;bottom:90px;width:180px;height:90px">{meters}</div></div></div>')
    rig = (f'<div class="c1a" style="inset:0;background:radial-gradient(60% 40% at 30% 20%,#2A2A2A,#060606 70%)"></div>'
           f'<div class="c1a" style="left:-120px;top:120px;width:300px;height:1500px;border-radius:40px;background:linear-gradient(90deg,#1C1C1C,#0A0A0A);filter:blur(6px)"></div>'
           f'<div class="c1a" style="right:-80px;top:-60px;width:360px;height:700px;border-radius:50%;background:radial-gradient(circle,#3A3A3A,#0A0A0A 70%);filter:blur(10px)"></div>')
    inner = rig + scr
    if label:
        inner += (f'<div class="c1a" id="{i}_lb" style="left:0;right:0;top:220px;text-align:center"><span class="c9plq" style="font-size:44px;padding:16px 34px 20px">'
                  f'{esc(plain(label))}</span></div>')
    emit(K, i, t, dur, inner, stage=False)
    ft(K, f"#{i}_c", t, {"scale": 1.0, "rotation": -2.5, "x": 30}, {"scale": 1.1, "rotation": 0, "x": 0, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_rd", t, {"opacity": 1}, {"opacity": .15, "duration": .45, "repeat": max(1, int(dur / .45)), "yoyo": True, "ease": "steps(1)"})
    for k in range(10):
        ft(K, f"#{i}_m{k}", t, {"scaleY": .3}, {"scaleY": 1.1, "duration": .12 + k * .013, "repeat": max(1, int(dur / .14)), "yoyo": True, "ease": "none"})
    J(K, f'(function(){{var o={{v:0}};tl.to(o,{{v:{dur:.2f},duration:{dur:.2f},ease:"none",onUpdate:function(){{var e=document.querySelector("#{i}_tc");'
         f'if(!e)return;var s=Math.floor(o.v),f=Math.floor((o.v-s)*25);e.textContent="00:00:"+("0"+s).slice(-2)+":"+("0"+f).slice(-2);}}}},{t:.3f});}})();')
    if label:
        ft(K, f"#{i}_lb", t + .2, {"opacity": 0, "clipPath": "inset(50% 0 50% 0)"}, {"opacity": 1, "clipPath": "inset(0% 0 0% 0)", "duration": .3})
        to(K, f"#{i}_lb", t + dur - .5, {"opacity": 0, "duration": .2})
    tp = t + dur - .5
    sx = 1080 / mw
    to(K, f"#{i}_c", tp, {"scale": 1, "rotation": 0, "x": 0, "duration": .2, "ease": "power2.in"})
    to(K, f"#{i}_s", tp, {"scale": sx * 1.02, "y": (960 - (y0 + mh / 2)), "borderRadius": 0, "boxShadow": "0 0 0 0px #121212", "duration": .48, "ease": "expo.inOut"})
    to(K, f"#{i}_ui", tp, {"opacity": 0, "duration": .2})
    to(K, f"#{i}_v", tp + .1, {"filter": "grayscale(0) contrast(1.06) brightness(1) sepia(.12) saturate(1.1)", "duration": .38})
    K.sfx(t, "whoosh", .12); K.sfx(tp, "whoosh", .22)
    return i


def num_morph(K, t, dur, num="1", title="", sub="", steps=3, step=1, over=False, y=None, **p):
    """glass numeral tile -> morphs into a tall glowing card; title + sub typed in, step dashes.
    over=True: on the face - a small tile at the chest morphs into a lower-third glass card (y = card top, default 1180)"""
    i = K.uid("nm"); title = plain(title) or " ".join(w for w, _, _ in words_for(K, t, dur)); sub = plain(sub)
    tm = t + min(.9 if not over else .6, dur * .35)               # morph time
    if over:
        y = int(y or 1180)
        k0 = dict(left=430, top=y + 60, size=220, r=48, nfs=160)
        k1 = dict(left=80, top=y, width=920, height=440, borderRadius=48)
        tfs = 96 if len(title) <= 8 else (70 if len(title) < 22 else 56); sfs = 42; ttop = 70; dsb = 44; arr = 40
    else:
        k0 = dict(left=340, top=560, size=400, r=76, nfs=300)
        k1 = dict(left=110, top=330, width=860, height=1180, borderRadius=64)
        tfs = 120 if len(title) <= 8 else (80 if len(title) < 28 else 62); sfs = 52; ttop = 260; dsb = 70; arr = 46
    tile = (f'<div class="c1a" id="{i}_k" style="left:{k0["left"]}px;top:{k0["top"]}px;width:{k0["size"]}px;height:{k0["size"]}px;border-radius:{k0["r"]}px;overflow:hidden;'
            f'background:linear-gradient(160deg,rgba(255,150,60,.28),rgba(40,14,4,{.86 if over else .92}) 60%);box-shadow:0 0 0 2.5px {_rgba(K.th["ac"], .75)},0 0 70px var(--wg),'
            f'inset 0 2px 0 rgba(255,255,255,.35),inset 0 -30px 60px rgba(255,110,20,.18){";backdrop-filter:blur(14px)" if over else ""}">'
            f'<div id="{i}_n" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:C9Jak;font-size:{k0["nfs"]}px;'
            f'line-height:1;color:#fff;text-shadow:0 0 40px var(--wg)">{esc(num)}</div>'
            f'<div id="{i}_ar" style="position:absolute;right:{arr}px;top:{arr}px;opacity:0">{_icon("arrow_up", 64, "#fff", 2.2)}</div>'
            f'<div id="{i}_tx" style="position:absolute;left:64px;right:64px;top:{ttop}px;opacity:0">'
            f'<div style="font-family:C9Jak;font-size:{tfs}px;line-height:1.08;color:#fff">{typed(K, i, "t", title, tm + .45, .03)}</div>'
            f'<div style="margin-top:{20 if over else 34}px;font-family:C9JakS;font-size:{sfs}px;line-height:1.25;color:{"#F2D9C4" if over else "var(--mu)"}">'
            f'{typed(K, i, "s", sub, tm + .5 + len(title) * .03, .022)}</div></div>'
            f'<div id="{i}_ds" style="position:absolute;left:64px;right:64px;bottom:{dsb}px;display:flex;gap:22px;opacity:0">'
            + "".join(f'<i style="display:block;flex:1;height:8px;border-radius:4px;background:{"#fff" if k + 1 == step else "rgba(255,255,255,.22)"}"></i>'
                      for k in range(steps)) + '</div></div>')
    emit(K, i, t, dur, tile, z=30 if over else 40, stage=not over, cam=not over)
    ft(K, f"#{i}_k", t, {"scale": 1.6, "opacity": 0, "filter": "blur(26px)"}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "duration": .42, "ease": "expo.out"})
    ft(K, f"#{i}_n", t + .1, {"scale": .7}, {"scale": 1, "duration": .5, "ease": "back.out(1.6)"})
    to(K, f"#{i}_n", tm, {"opacity": 0, "scale": .6, "filter": "blur(14px)", "duration": .22})
    to(K, f"#{i}_k", tm, dict(k1, duration=.55, ease="expo.inOut"))
    if over:
        ft(K, f"#{i}_ar", tm + .4, {"opacity": 0, "x": -20, "y": 20}, {"opacity": 1, "x": 0, "y": 0, "duration": .3})
        st(K, f"#{i}_tx", tm + .4, {"opacity": 1})
        ft(K, f"#{i}_ds", tm + .45, {"opacity": 0}, {"opacity": 1, "duration": .3})
        to(K, f"#{i}_k", t + dur - .2, {"opacity": 0, "y": 40, "filter": "blur(10px)", "duration": .18})
        K.hide_caps(t, t + dur)
        K.sfx(t, "whoosh", .16); K.sfx(tm, "whoosh", .12); K.sfx(tm + .45, "type", .1)
        return i
    ft(K, f"#{i}_ar", tm + .4, {"opacity": 0, "x": -20, "y": 20}, {"opacity": 1, "x": 0, "y": 0, "duration": .3})
    st(K, f"#{i}_tx", tm + .4, {"opacity": 1})
    ft(K, f"#{i}_ds", tm + .45, {"opacity": 0}, {"opacity": 1, "duration": .3})
    ft(K, f"#{i}_c", tm, {"scale": 1}, {"scale": 1.05, "duration": max(.3, t + dur - tm), "ease": "none"})
    K.sfx(t, "whoosh", .18); K.sfx(tm, "whoosh", .14); K.sfx(tm + .45, "type", .1)
    return i


def prompt_bar(K, t, dur, text="", over=False, y=None, **p):
    """white AI prompt bar typing on a soft peach stage; send pulses, the bar flies off.
    over=True: on the face - only the bar, at the chest / lower third (y = bar top, default 1300), warm glow under it"""
    i = K.uid("pb"); text = plain(text) or " ".join(w for w, _, _ in words_for(K, t, dur))
    rows = "" if over else "".join(
        f'<div class="c1a" id="{i}_r{k}" style="left:{(k % 3) * 360 - 60 + (k // 3 % 2) * 140}px;top:{120 + (k // 3) * 150}px;width:{300 + (k * 37) % 120}px;'
        f'height:56px;border-radius:28px;background:rgba(255,255,255,.55);filter:blur(5px)"></div>' for k in range(36))
    per = max(.02, min(.06, (dur - 1.0) * .8 / max(len(text), 1)))
    by = int(y or 1300) if over else 820
    if over:
        rows = (f'<div class="c1a" id="{i}_gw" style="left:40px;top:{by - 40}px;width:1000px;height:280px;border-radius:140px;background:var(--warm);'
                f'filter:blur(70px);opacity:.45"></div>')
    bar = (f'<div class="c1a" style="inset:0;perspective:1600px"><div id="{i}_b" style="position:absolute;left:70px;top:{by}px;width:940px;min-height:170px;'
           f'border-radius:38px;background:#fff;box-shadow:0 40px 90px rgba(150,60,10,.35),0 0 0 1.5px rgba(255,255,255,.9);display:flex;align-items:center;'
           f'gap:26px;padding:34px 34px 34px 40px">'
           f'<div style="flex:none">{_icon("sparkle", 56, "var(--ac)", 0, fill="var(--ac)")}</div>'
           f'<div style="flex:1;font-family:C9JakS;font-size:44px;line-height:1.25;color:#3A2A20">{typed(K, i, "t", text, t + .45, per)}'
           f'<span id="{i}_cr" style="display:inline-block;width:4px;height:44px;vertical-align:-6px;margin-left:4px;background:var(--ac)"></span></div>'
           f'<div id="{i}_go" style="flex:none;width:92px;height:92px;border-radius:50%;background:var(--ac);display:flex;align-items:center;justify-content:center;'
           f'box-shadow:0 10px 30px var(--wg)">{_icon("arrow_up", 46, "#fff", 2.6, style="transform:rotate(-45deg)")}</div></div></div>')
    if over:
        emit(K, i, t, dur, rows + bar, z=30, stage=False, cam=False)
        K.hide_caps(t, t + dur)
    else:
        emit(K, i, t, dur, rows + bar, light=True)
        for k in range(36):
            ft(K, f"#{i}_r{k}", t, {"x": 0}, {"x": (-1) ** k * 60, "duration": dur, "ease": "none"})
    ft(K, f"#{i}_b", t, {"y": 260, "rotationX": 40, "opacity": 0, "filter": "blur(16px)"},
       {"y": 0, "rotationX": 8, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})
    to(K, f"#{i}_b", t + .45, {"rotationX": 0, "duration": max(.3, dur - .9), "ease": "none"})
    ft(K, f"#{i}_cr", t, {"opacity": 1}, {"opacity": 0, "duration": .3, "repeat": max(1, int(dur / .3)), "yoyo": True, "ease": "steps(1)"})
    tg = t + .45 + len(text) * per + .1
    if tg < t + dur - .3:
        ft(K, f"#{i}_go", tg, {"scale": 1}, {"scale": .8, "duration": .1, "yoyo": True, "repeat": 1})
        to(K, f"#{i}_b", t + dur - .25, {"y": -500, "opacity": 0, "filter": "blur(12px)", "duration": .25, "ease": "power2.in"})
        K.sfx(tg, "pop", .2)
    K.sfx(t, "whoosh", .14); K.sfx(t + .45, "type", .12)
    return i


def glass_chart(K, t, dur, prefix="$", suffix="", dec=None, change=None, label="", over=False, y=None, **p):
    """dark glass window: the amount counts, a line draws behind an arrow cursor.
    over=True: on the face - a compact glass window at the chest / lower third (y = window top, default 1150), no stage"""
    if over:
        return _glass_chart_over(K, t, dur, prefix, suffix, dec, change, label, int(y or 1150), **p)
    i = K.uid("gc"); a = float(p.get("from", 0)); b = float(p.get("to", 32145.56))
    dec = dec if dec is not None else (2 if "." in str(p.get("to", "")) else 0)
    rnd = random.Random(int(b) % 97)
    pts = [(0, 300)]
    for k in range(1, 9):
        pts.append((k * 100, 300 - k * 26 + rnd.uniform(-40, 30)))
    d = "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
    final = f"{prefix}{_fmt_py(b, dec, ',')}{suffix}"; fs = min(130, int(1300 / max(len(final), 1) / .6))
    dust = "".join(f'<i class="c1a" style="left:{rnd.uniform(0, 1080):.0f}px;top:{rnd.uniform(160, 520):.0f}px;width:{rnd.choice([3, 4, 6])}px;height:{rnd.choice([3, 4, 6])}px;'
                   f'border-radius:50%;background:#FFD7A0;opacity:{rnd.uniform(.3, .9):.2f};box-shadow:0 0 8px #FFB060"></i>' for _ in range(40))
    win = (f'<div class="c1a" style="inset:0;perspective:1600px"><div id="{i}_w" style="position:absolute;left:70px;top:600px;width:940px;height:780px;border-radius:44px;'
           f'background:linear-gradient(180deg,rgba(40,18,6,.85),rgba(10,5,2,.95));box-shadow:0 0 0 2px {_rgba(K.th["ac2"], .55)},0 -10px 60px var(--wg),'
           f'0 40px 100px rgba(0,0,0,.6),inset 0 2px 0 rgba(255,220,180,.45)">'
           f'<div style="position:absolute;left:44px;top:40px;display:flex;gap:14px">' + "".join('<i style="display:block;width:22px;height:22px;border-radius:50%;'
                                                                                          'background:rgba(255,255,255,.3)"></i>' for _ in range(3)) + '</div>'
           f'<div style="position:absolute;left:56px;top:110px;font-family:C9Jak;font-size:{fs}px;line-height:1.1;color:#fff;font-variant-numeric:tabular-nums">'
           f'{esc(prefix)}<span id="{i}_v">{_fmt_py(a, dec, ",")}</span>{esc(suffix)}</div>'
           + (f'<div style="position:absolute;left:60px;top:{130 + fs * 1.1:.0f}px;font-family:C9JakS;font-size:38px;color:var(--mu)">{esc(change)}</div>' if change else "")
           + (f'<div style="position:absolute;right:56px;top:40px;font-family:C9JakS;font-size:30px;color:var(--mu);letter-spacing:.08em;text-transform:uppercase">'
              f'{esc(label)}</div>' if label else "")
           + f'<svg style="position:absolute;left:50px;top:360px;overflow:visible" width="840" height="360"><path id="{i}_p" d="{d}" fill="none" stroke="#fff" '
           f'stroke-width="5" stroke-linejoin="round" stroke-linecap="round" style="filter:drop-shadow(0 0 6px rgba(255,190,120,.8))"/>'
           f'<g id="{i}_cu"><circle r="16" fill="var(--ac2)" style="filter:drop-shadow(0 0 12px var(--ac))"/>'
           f'<path d="M-6 6 L34 22 L16 30 L10 50 Z" fill="var(--ac)" transform="translate(-6 8)"/></g></svg></div></div>')
    emit(K, i, t, dur, dust + win)
    ft(K, f"#{i}_w", t, {"y": 200, "rotationX": 30, "opacity": 0, "filter": "blur(16px)"},
       {"y": 0, "rotationX": 0, "opacity": 1, "filter": "blur(0px)", "duration": .45, "ease": "power3.out"})
    run = max(.7, min(2.0, dur - .7)); t1 = t + .35
    J(K, f'(function(){{var f={_fmt_js(dec, ",")};var o={{v:0}};tl.to(o,{{v:1,duration:{run:.2f},ease:"power1.inOut",onUpdate:function(){{'
         f'var p=document.querySelector("#{i}_p"),c=document.querySelector("#{i}_cu"),e=document.querySelector("#{i}_v");if(!p)return;'
         f'var L=p.getTotalLength();p.style.strokeDasharray=L;p.style.strokeDashoffset=L*(1-o.v);var q=p.getPointAtLength(L*o.v);'
         f'c.setAttribute("transform","translate("+q.x+" "+q.y+")");if(e)e.textContent=f({a}+({b}-{a})*o.v);}}}},{t1:.3f});}})();')
    ft(K, f"#{i}_c", t, {"scale": 1}, {"scale": 1.06, "duration": dur, "ease": "none"})
    K.sfx(t, "whoosh", .16); K.sfx(t1 + run, "money" if prefix in ("$", "€", "£") and prefix else "pop", .22)
    return i


def _glass_chart_over(K, t, dur, prefix, suffix, dec, change, label, y, **p):
    i = K.uid("gc"); a = float(p.get("from", 0)); b = float(p.get("to", 32145.56))
    dec = dec if dec is not None else (2 if "." in str(p.get("to", "")) else 0)
    rnd = random.Random(int(b) % 97)
    pts = [(0, 300)]
    for k in range(1, 9):
        pts.append((k * 100, 300 - k * 26 + rnd.uniform(-40, 30)))
    d = "M" + " L".join(f"{x:.0f} {yy:.0f}" for x, yy in pts)
    final = f"{prefix}{_fmt_py(b, dec, ',')}{suffix}"; fs = min(110, int(560 / max(len(final), 1) / .6))
    win = (f'<div class="c1a" style="inset:0;perspective:1600px"><div id="{i}_w" style="position:absolute;left:100px;top:{y}px;width:880px;height:500px;border-radius:40px;'
           f'background:linear-gradient(180deg,rgba(40,18,6,.78),rgba(10,5,2,.9));backdrop-filter:blur(14px);box-shadow:0 0 0 2px {_rgba(K.th["ac2"], .55)},'
           f'0 -10px 60px var(--wg),0 30px 80px rgba(0,0,0,.55),inset 0 2px 0 rgba(255,220,180,.45)">'
           f'<div style="position:absolute;left:44px;top:42px;font-family:C9Jak;font-size:{fs}px;line-height:1.05;color:#fff;font-variant-numeric:tabular-nums">'
           f'{esc(prefix)}<span id="{i}_v">{_fmt_py(a, dec, ",")}</span>{esc(suffix)}</div>'
           + (f'<div style="position:absolute;left:48px;top:{52 + fs * 1.05:.0f}px;font-family:C9JakS;font-size:34px;color:#F2D9C4">{esc(change)}</div>' if change else "")
           + (f'<div style="position:absolute;right:44px;top:44px;font-family:C9JakS;font-size:28px;color:#F2D9C4;letter-spacing:.08em;text-transform:uppercase">'
              f'{esc(label)}</div>' if label else "")
           + f'<svg style="position:absolute;left:470px;top:150px;overflow:visible" width="370" height="300" viewBox="-20 -40 840 380">'
           f'<path id="{i}_p" d="{d}" fill="none" stroke="#fff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" '
           f'style="filter:drop-shadow(0 0 6px rgba(255,190,120,.8))"/><g id="{i}_cu"><circle r="24" fill="var(--ac2)" style="filter:drop-shadow(0 0 12px var(--ac))"/>'
           f'<path d="M-9 9 L51 33 L24 45 L15 75 Z" fill="var(--ac)" transform="translate(-9 12)"/></g></svg></div></div>')
    emit(K, i, t, dur, win, z=30, stage=False, cam=False)
    ft(K, f"#{i}_w", t, {"y": 160, "rotationX": 30, "opacity": 0, "filter": "blur(16px)"},
       {"y": 0, "rotationX": 0, "opacity": 1, "filter": "blur(0px)", "duration": .42, "ease": "power3.out"})
    run = max(.6, min(1.6, dur - .7)); t1 = t + .3
    J(K, f'(function(){{var f={_fmt_js(dec, ",")};var o={{v:0}};tl.to(o,{{v:1,duration:{run:.2f},ease:"power1.inOut",onUpdate:function(){{'
         f'var p=document.querySelector("#{i}_p"),c=document.querySelector("#{i}_cu"),e=document.querySelector("#{i}_v");if(!p)return;'
         f'var L=p.getTotalLength();p.style.strokeDasharray=L;p.style.strokeDashoffset=L*(1-o.v);var q=p.getPointAtLength(L*o.v);'
         f'c.setAttribute("transform","translate("+q.x+" "+q.y+")");if(e)e.textContent=f({a}+({b}-{a})*o.v);}}}},{t1:.3f});}})();')
    to(K, f"#{i}_w", t + dur - .2, {"opacity": 0, "y": 40, "filter": "blur(10px)", "duration": .18})
    K.hide_caps(t, t + dur)
    K.sfx(t, "whoosh", .14); K.sfx(t1 + run, "money" if prefix in ("$", "€", "£") and prefix else "pop", .2)
    return i


def hud_panels(K, t, dur, n=5, seed=3, **p):
    """amber HUD screens pop in BEHIND the speaker (z under the person matte)"""
    i = K.uid("hp"); rnd = random.Random(seed)
    slots = [(40, 330, 300, 170), (760, 300, 280, 200), (60, 620, 250, 130), (790, 620, 250, 150), (650, 180, 200, 90), (120, 180, 220, 100)][:n]
    out = ""
    for k, (x, y, w, h) in enumerate(slots):
        kind = k % 3
        if kind == 0:
            body = "".join(f'<i style="position:absolute;left:{14 + j * (w - 28) / 9:.0f}px;bottom:14px;width:{(w - 28) / 9 - 6:.0f}px;height:{rnd.randint(15, h - 50)}px;'
                           f'background:var(--ac);opacity:.85"></i>' for j in range(9))
        elif kind == 1:
            body = "".join(f'<i style="position:absolute;left:14px;top:{36 + j * 22}px;width:{rnd.randint(60, w - 40)}px;height:10px;background:var(--ac2);opacity:.7"></i>'
                           for j in range(max(1, (h - 46) // 22)))
        else:
            body = (f'<div class="c9mono" style="position:absolute;left:14px;top:30px;font-size:{h // 3}px;color:var(--ac2)">{rnd.randint(12, 98)}.{rnd.randint(1, 9)}%</div>'
                    f'<svg style="position:absolute;left:10px;bottom:10px" width="{w - 20}" height="{h // 3}"><path d="M0 {h // 3} '
                    + " ".join(f"L{j * (w - 20) / 8:.0f} {rnd.uniform(0, h / 3):.0f}" for j in range(9)) + '" fill="none" stroke="var(--ac)" stroke-width="3"/></svg>')
        out += (f'<div class="c1a" id="{i}_p{k}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border:2px solid {_rgba(K.th["ac"], .8)};border-radius:6px;'
                f'background:linear-gradient(180deg,{_rgba(K.th["ac"], .22)},rgba(20,8,2,.55));box-shadow:0 0 30px {_rgba(K.th["ac"], .35)};opacity:0;'
                f'transform-origin:0 50%"><div style="position:absolute;left:0;right:0;top:0;height:20px;background:{_rgba(K.th["ac"], .55)}"></div>{body}</div>')
    emit(K, i, t, dur, out, z=4, stage=False, cam=False)
    for k in range(len(slots)):
        tk = t + .1 + k * min(.18, dur / 8)
        ft(K, f"#{i}_p{k}", tk, {"opacity": 0, "scaleX": 0}, {"opacity": 1, "scaleX": 1, "duration": .22, "ease": "power3.out"})
        ft(K, f"#{i}_p{k}", tk + .22, {"opacity": 1}, {"opacity": .55, "duration": .05, "yoyo": True, "repeat": 3})
        ft(K, f"#{i}_p{k}", tk + .45, {"y": 0}, {"y": (-1) ** k * 14, "duration": max(.3, dur - .6), "ease": "sine.inOut"})
        to(K, f"#{i}_p{k}", t + dur - .2, {"opacity": 0, "scaleX": .2, "duration": .18})
        K.sfx(tk, "pop", .08)
    return i


def glass_plaque(K, t, dur, text=None, sub=None, y=1180, **p):
    """a big glass plaque statement over the chest (captions hidden)"""
    i = K.uid("gq")
    its = words_for(K, t, dur, text)
    words = "".join(f'<span class="c9w{" a" if a else ""}" id="{i}_w{k}">{esc(w)}</span>' for k, (w, _, a) in enumerate(its))
    inner = (f'<div class="c1a" style="left:0;right:0;top:{y}px;transform:translateY(-50%);text-align:center">'
             f'<div class="c9plq" id="{i}_q" style="font-size:72px;max-width:960px">{words}'
             + (f'<div style="margin-top:12px;font-family:C9JakS;font-size:36px;color:rgba(255,235,215,.85)">{esc(sub)}</div>' if sub else "") + '</div></div>')
    emit(K, i, t, dur, inner, z=30, stage=False, cam=False)
    ft(K, f"#{i}_q", t, {"clipPath": "inset(48% 0% 48% 0% round 36px)", "opacity": 0, "filter": "brightness(2) blur(6px)"},
       {"clipPath": "inset(0% 0% 0% 0% round 36px)", "opacity": 1, "filter": "brightness(1) blur(0px)", "duration": .3, "ease": "expo.out"})
    for k, (w, tt, a) in enumerate(its):
        ft(K, f"#{i}_w{k}", max(t + .1, tt), {"opacity": 0, "y": 10}, {"opacity": 1, "y": 0, "duration": .14})
    to(K, f"#{i}_q", t + dur - .18, {"opacity": 0, "scale": .96, "filter": "blur(8px)", "duration": .16})
    K.hide_caps(t, t + dur)
    K.sfx(t, "whoosh", .14)
    return i


# ================================================================ captions: one glass plaque per phrase
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    w = min(900, len(txt) * .55 * 62 + 90); lines = 1 if len(txt) * .55 * 62 < 810 else 2
    return w, 44 + 35 * lines, 44 + 35 * lines


def captions_html(K, words, emph=None, y=1080, breaks=(), total=None, n=6, cls="", place=None):
    n = max(n, 6)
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
        inner = "".join(f'<span class="c9w{" a" if k == ai else ""}" id="{gid}w{k}">{esc(x)}</span>' for k, x in enumerate(toks))
        inner = f'<span class="c9plq" id="{gid}p">{inner}</span>'
        if place:
            gy, layer = place(g_i, a, b, g)
            lay.setdefault(layer, []).append(f'<div class="c1g" id="{gid}" style="top:{gy}px">{inner}</div>')
        else:
            els.append(f'<div class="c1g" id="{gid}">{inner}</div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        ft(K, f"#{gid}p", a, {"clipPath": "inset(46% 0% 46% 0% round 36px)", "filter": "brightness(1.8) blur(5px)"},
           {"clipPath": "inset(0% 0% 0% 0% round 36px)", "filter": "brightness(1) blur(0px)", "duration": .22, "ease": "expo.out"})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            if k == ai:
                ft(K, f"#{gid}w{k}", tt, {"opacity": .25, "scale": .8}, {"opacity": 1, "scale": 1, "duration": .2, "ease": "back.out(2)"})
            else:
                ft(K, f"#{gid}w{k}", tt, {"opacity": .25}, {"opacity": 1, "duration": .1})
    if place:
        return {k: f'<div class="c1cap cap {cls}" style="top:0;{tvars(K.th)}">{"".join(v)}</div>' for k, v in lay.items()}
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_flare(K, T, out_sel=None, in_sel=None, **_):
    """orange light flare: a hot glow + bokeh star sweep across, the screen burns out and back"""
    i = K.uid("tf"); c = K.th.get("warm", K.th["ac"])
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .26:.3f}" data-duration=".6" data-track-index="{K.track()}" style="inset:0;z-index:90;overflow:hidden;'
                 f'mix-blend-mode:screen;pointer-events:none">'
                 f'<div id="{i}_g" style="position:absolute;left:-900px;top:-300px;width:1500px;height:2500px;border-radius:50%;'
                 f'background:radial-gradient(circle at 60% 50%,#FFF3D6 0%,#FFC060 18%,{c} 40%,{_rgba(c, 0)} 70%);filter:blur(20px)"></div>'
                 f'<svg id="{i}_s" style="position:absolute;left:-500px;top:600px;overflow:visible" width="700" height="700" viewBox="-10 -10 20 20">'
                 f'<path d="M0 -10 Q 1.6 -1.6 10 0 Q 1.6 1.6 0 10 Q -1.6 1.6 -10 0 Q -1.6 -1.6 0 -10Z" fill="#FFB347" style="filter:blur(.6px)"/></svg>'
                 f'<div id="{i}_w" style="position:absolute;inset:0;background:{c};opacity:0"></div></div>')
    ft(K, f"#{i}_g", T - .26, {"x": 0, "rotation": -20}, {"x": 2300, "rotation": 10, "duration": .6, "ease": "power2.inOut"})
    ft(K, f"#{i}_s", T - .26, {"x": 0, "y": 0, "rotation": 0, "scale": .5}, {"x": 1700, "y": -400, "rotation": 120, "scale": 1.4, "duration": .6, "ease": "power2.inOut"})
    ft(K, f"#{i}_w", T - .1, {"opacity": 0}, {"opacity": .85, "duration": .1})
    to(K, f"#{i}_w", T, {"opacity": 0, "duration": .25})
    if in_sel:
        ft(K, in_sel, T, {"filter": "brightness(1.8) blur(10px)"}, {"filter": "brightness(1) blur(0px)", "duration": .3, "immediateRender": False})
    K.sfx(T - .22, "whoosh", .22); K.mark(T - .26); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, flare=t_flare, blob=t_flare, flash=t_flare, diag=t_flare, glitch=t_flare)

OWN = {"monitor_open": monitor_open, "num_morph": num_morph, "prompt_bar": prompt_bar, "glass_chart": glass_chart, "hud_panels": hud_panels,
       "glass_plaque": glass_plaque}
DEVICES = dict(_C1.DEVICES, **OWN)
OVER_ONLY = set(_C1.OVER_ONLY) | {"hud_panels", "glass_plaque"}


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
    ("num_morph", {"num": "1", "title": "Know your real problem", "sub": "before you spend a cent on ads", "steps": 3, "step": 1}),
    ("prompt_bar", {"text": "Build a marketing plan for my cafe"}),
    ("glass_chart", {"from": 0, "to": 32145.56, "prefix": "$", "change": "+24.6% this month", "label": "Revenue"}),
    ("type_stage", {"text": "One *system* for everything"}),
    ("glass_counter", {"from": 0, "to": 1200, "suffix": " clients", "label": "Booked", "head": False}),
]


def reel(th="ember", seg=2.8):
    from studio.clipper import page
    from studio import shorts
    slug = "clipper9_reel"
    hf = os.path.join(ROOT, "projects", slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    sfx = []

    def snd(t, kind, vol):
        import glob
        fs = sorted(glob.glob(os.path.join(ROOT, "library", "sfx", f"{kind}-*.wav")))
        if fs:
            sfx.append((fs[len(sfx) % len(fs)], t, vol))
    K = Kit(hf, th, sfx=snd)
    t = 0.0; cuts = []
    for k, (kind, prm) in enumerate(REEL):
        rid = call(K, kind, t, seg, prm)
        if k:
            t_flare(K, t, in_sel=f"#{rid}" if rid else None); cuts.append(round(t, 3))
        t += seg
    total = round(t, 3)
    bed = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + .5, 0.0, bpm=100)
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
        reel(a[1] if len(a) > 1 else "ember")
    elif a and a[0] == "themes":
        for k, v in THEMES.items():
            print(f"{k:9s} {v['name']}  accent {v['ac']}")
    else:
        print(__doc__)
