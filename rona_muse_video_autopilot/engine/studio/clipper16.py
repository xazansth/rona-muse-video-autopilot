# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CLIPPER 16 = UI KIT - the product-UI motion style (research/clippers/clipper16: BREAKDOWN.md, a 9.5 s square motion piece, music
only): soft white / charcoal stages where interface parts are BUILT on screen - a mesh-gradient widget card, a gradient "AI" pill
that types itself, then a toolbar of white chips (avatar chip, filter, segmented control, time picker, status chips, search field)
assembling piece by piece while the camera pulls back. Rebuilt with our own components and copy - never the reference's UI / names.
  * stages: off-white #FAFAFA (widget) and charcoal #212121 (components); ONE mesh gradient (amber -> coral -> violet) as the accent
  * every element enters from a dot / pill: scale .6 + blur -> 1 with a soft overshoot (back.out(1.4)), 60-120 ms stagger
  * soft depth: white chips with 1px rim + long soft shadow, gradient elements glow, secondary elements blurred (depth of field)
  * type = Inter Tight (closest OFL to the SF Pro UI face), semibold, small; numbers big and tight
  * transitions: soft blur-dissolve through grey, camera pull-back, the speaker shrinking into a card
  * the face (default, 2026-10-19): the speaker PLAIN full frame 1080x1920; captions = a white UI chip (dark text) at the lower
    third with the accent word in a gradient pill
  * opt-in showcase framing (the reference's framed-presentation look): facecam.json "show": {"layout": "showcase"} -> the speaker
    in a rounded window on the charcoal stage (top 2/3), captions in the band below the window
  * pacing ("let the video breathe"): speaker on screen ~55-65 %+; most devices as accents over the face (status_row, search_type,
    widget_card / ai_pill / toggle_card "over": true); full-screen stages short, max ~1 per 6-8 s, never two in a row

Used through studio/facecam.py with facecam.json "style": "clipper16", "behind": false, "caption": {"y": 1530, "words": 3}
(theme "aurora" | "ocean" | "mono"). Every studio/clipper1 device works too.

Devices (new):
  widget_card   value ("9:41"), unit ("AM"), label, rows [..], over, y - mesh-gradient card grows from two dots, 3D tilt, rows float
                at depth; "over": true = the card at the lower third over the speaker (y = card top, default 1200)
  ai_pill       text ("Ask AI"), over, y - gradient pill pops from a dot, sparkle spins in, the label types itself; "over": true =
                in the upper third over the speaker (y default 160)
  chip_build    rows [[chip ..] ..], items_at [..] (one time per chip, row by row) - chips assemble while the camera pulls back.
                chip = "text" or {kind, t, n, name}: kind grad | avatar (name) | ghost | filter (n) | seg | time | cta | icon |
                online | progress | offline | search (types t)
  toggle_card   title, rows [..], on [index ..], items_at [..], over, y - settings card, toggles flip on one by one; "over": true =
                the card at the lower third over the speaker
  search_type   (on the face, lower third) text, results [..] - a search field types, result chips pop
  status_row    (on the face, lower third) items [{kind online|progress|offline|grad, t}], items_at [..]
Transitions: dissolve (blur through grey) · pullback (incoming scene from a close zoom) + clipper1's (glitch / blob -> dissolve,
diag -> pullback) + facecam's "card".
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, random, re

from studio.clipper1 import *                      # noqa: F401,F403
from studio import clipper1 as _C1
from studio.clipper import esc

_rgba = _C1._rgba
FACES = _C1.FACES + [("C16T", "InterTight-400.ttf", "400"), ("C16T", "InterTight-600.ttf", "600"), ("C16T", "InterTight-800.ttf", "800")]

_U = dict(_C1._D, dark=True, bg0="#262626", bg1="#1C1C1C", tx="#FFFFFF", mu="#9A9A9A", lf="C16T", lw=600, af="C16T", aw=800, nf="C16T",
          on="#FFFFFF", pill="#2C2C2C")
THEMES = {
    "aurora": dict(_U, name="Aurora UI (charcoal + white chips, amber-coral-violet mesh)", ac="#FF7E6B", ac2="#FFC27A", g1="#FFB84D", g2="#FF7A85", g3="#5B5BF0"),
    "ocean": dict(_U, name="Ocean UI (charcoal + white chips, cyan-blue-indigo mesh)", ac="#3B8BFF", ac2="#8FE3FF", g1="#5EE7F2", g2="#3B8BFF", g3="#4B2BD6"),
    "mono": dict(_U, name="Mono UI (charcoal + white chips, lime-teal mesh)", ac="#2FD3A0", ac2="#D8FF6A", g1="#D8FF6A", g2="#2FD3A0", g3="#1C7CD6"),
}


def theme(t):
    if isinstance(t, dict):
        return t
    k = t if t in THEMES else "aurora"
    return dict(THEMES[k], id=k)


def mesh(th):
    return (f"radial-gradient(70% 110% at 0% 0%,{th['g1']} 0%,{_rgba(th['g1'], 0)} 70%),radial-gradient(80% 120% at 100% 100%,{th['g3']} 10%,"
            f"{_rgba(th['g3'], 0)} 70%),linear-gradient(115deg,{th['g1']},{th['g2']} 48%,{th['g3']})")


def tvars(th):
    return _C1.tvars(th) + f";--scan:0;--vig:0;--mesh:{mesh(th)};--g1:{th['g1']};--g2:{th['g2']};--g3:{th['g3']}"


def showcase(hf):
    """facecam.json "show": {"layout": "showcase"} -> the old framed layout (speaker in a rounded window on the charcoal stage)"""
    try:
        cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(hf)), "facecam.json"), encoding="utf-8"))
        return (cfg.get("show") or {}).get("layout") == "showcase"
    except Exception:
        return False


class Kit(_C1.Kit):
    def __init__(self, hf, th="aurora", *a, **k):
        super().__init__(hf, "neon", *a, **k)
        self.th = theme(th)
        self.show = bool(hf) and showcase(hf)


def emit(K, i, t, dur, inner, z=40, stage=True, style="", cam=True):
    return _C1.emit(K, i, t, dur, inner, z=z, stage=stage, style=tvars(K.th) + ";" + style, cam=cam)


CSS = _C1.CSS + """
.c1bg{background:radial-gradient(90% 60% at 50% 45%,#272727,#1B1B1B)}
.c1scan,.c1vig,.c1blob{display:none}
.u16{position:absolute;display:flex;align-items:center;gap:20px;height:100px;padding:0 34px;border-radius:30px;background:#fff;color:#111;
  font-family:'C16T';font-weight:600;font-size:38px;white-space:nowrap;box-shadow:0 18px 40px rgba(0,0,0,.35),inset 0 0 0 1.5px rgba(255,255,255,.7)}
.u16g{background:var(--mesh);color:#fff;box-shadow:0 18px 50px rgba(0,0,0,.35),0 0 50px rgba(255,140,120,.25),inset 0 0 0 1.5px rgba(255,255,255,.35)}
.u16c{display:inline-block;font-family:'C16T';font-weight:600;font-size:66px;line-height:1;color:#151515}
.u16a{display:inline-block;font-family:'C16T';font-weight:800;font-size:68px;line-height:1;color:#fff;background:var(--mesh);padding:14px 26px 18px;border-radius:22px;
  margin:0 .06em}
.u16cap{display:inline-flex;align-items:center;gap:14px;padding:22px 34px;border-radius:40px;background:#fff;box-shadow:0 20px 50px rgba(0,0,0,.45)}
"""

SPARK = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24" style="flex:none"><path d="M10 2 C 10.6 7, 12 8.6, 17 9.2 C 12 9.8, 10.6 11.4, 10 16.4 '
         'C 9.4 11.4, 8 9.8, 3 9.2 C 8 8.6, 9.4 7, 10 2Z" fill="#fff"/><path d="M18 13 C 18.3 15.3, 19 16, 21.4 16.3 C 19 16.6, 18.3 17.3, 18 19.6 '
         'C 17.7 17.3, 17 16.6, 14.6 16.3 C 17 16, 17.7 15.3, 18 13Z" fill="#fff"/></svg>')


def spark(s=44):
    return SPARK.replace("{s}", str(s))


# ================================================================ chips
def chip_w(c):
    k, t = c.get("kind", "text"), str(c.get("t", ""))
    base = {"grad": 110, "avatar": 190, "ghost": 120, "filter": 150, "seg": 0, "time": 150, "cta": 70, "icon": 0, "online": 100, "progress": 120,
            "offline": 100, "search": 130, "text": 70}.get(k, 70)
    if k == "seg":
        return 330
    if k == "icon":
        return 100
    return int(base + len(t or c.get("name", "")) * 21)


def chip_html(K, cid, c):
    k = c.get("kind", "text"); t = c.get("t", ""); w = chip_w(c)
    st_ = f'id="{cid}" style="left:0;top:0;width:{w}px;position:relative;display:inline-flex;flex:none;opacity:0'
    if k == "grad":
        return f'<div class="u16 u16g" {st_};justify-content:center">{spark(44)}{esc(t)}</div>'
    if k == "cta":
        return f'<div class="u16 u16g" {st_};justify-content:center;font-size:32px">{esc(t)}</div>'
    if k == "avatar":
        nm = c.get("name") or t
        return (f'<div class="u16" {st_};padding-left:16px"><div style="width:66px;height:66px;border-radius:50%;background:var(--mesh);display:flex;'
                f'align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:30px">{esc(nm[:1].upper())}</div>{esc(nm)}'
                f'<span style="margin-left:auto;color:#AAA;font-size:34px">&#10005;</span></div>')
    if k == "ghost":
        return (f'<div class="u16" {st_};background:transparent;color:#9C9C9C;box-shadow:none;border:2.5px dashed #4A4A4A">'
                f'<svg width="44" height="36" viewBox="0 0 24 20"><path d="M7 16 H5.5 A4 4 0 0 1 5.5 8 A6 6 0 0 1 17 6.5 A4.5 4.5 0 0 1 18 16 H17 M12 10 V17 M9 12.5 L12 9.5 L15 12.5" '
                f'fill="none" stroke="#9C9C9C" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>{esc(t)}</div>')
    if k == "filter":
        return (f'<div class="u16" {st_};color:#555">{esc(t)}<span style="color:#BBB">&middot;</span><b style="color:#2F7CF6;font-weight:600">{esc(str(c.get("n", 2)))}</b>'
                f'<span style="margin-left:auto;color:#BBB;font-size:32px;border-left:2px solid #EEE;padding-left:18px">&#10005;</span></div>')
    if k == "seg":
        ic = lambda d: (f'<div style="flex:1;height:76px;border-radius:22px;display:flex;align-items:center;justify-content:center;{"background:#fff;box-shadow:0 4px 10px rgba(0,0,0,.12)" if d == 0 else ""}">'
                        f'<svg width="44" height="36" viewBox="0 0 22 18"><path d="{["M2 3h14M2 9h9M2 15h14", "M4 3h14M6.5 9h9M4 15h14", "M6 3h14M11 9h9M6 15h14"][d]}" stroke="#333" stroke-width="2.2" stroke-linecap="round"/></svg></div>')
        return f'<div class="u16" {st_};background:#E9E9E9;padding:0 12px;gap:6px">{ic(0)}{ic(1)}{ic(2)}</div>'
    if k == "time":
        return (f'<div class="u16" {st_}">{esc(t)}<svg style="margin-left:auto" width="26" height="40" viewBox="0 0 12 20"><path d="M2 7 L6 3 L10 7 M2 13 L6 17 L10 13" '
                f'fill="none" stroke="#AAA" stroke-width="1.8" stroke-linecap="round"/></svg></div>')
    if k == "icon":
        return (f'<div class="u16" {st_};justify-content:center;padding:0"><svg width="40" height="40" viewBox="0 0 20 20"><rect x="2" y="3" width="16" height="14" rx="3" '
                f'fill="none" stroke="#666" stroke-width="1.6"/><path d="M7 3 V17 M13 7.5 L10.5 10 L13 12.5" fill="none" stroke="#666" stroke-width="1.6" stroke-linecap="round"/></svg></div>')
    if k in ("online", "progress", "offline"):
        col, bg = {"online": ("#2E9E5B", "#BFEFD0"), "progress": ("#2F7CF6", "#EAF2FF"), "offline": ("#D9455B", "#FFD6DC")}[k]
        dot = (f'<div style="width:40px;height:40px;border-radius:50%;border:4px dashed {col}"></div>' if k == "progress" else
               f'<div style="width:16px;height:16px;border-radius:50%;background:{col}"></div>')
        return f'<div class="u16" {st_};background:{bg};color:{col};justify-content:center">{dot}{esc(t)}</div>'
    if k == "search":
        chars = "".join(f'<span id="{cid}_c{j}" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for j, ch in enumerate(t))
        return (f'<div class="u16" {st_};background:#E6E6E6;color:#8A8A8A;padding-right:10px"><div style="flex:1;overflow:hidden">{chars}'
                f'<span id="{cid}_car" style="display:inline-block;width:3px;height:40px;background:#555;vertical-align:middle;margin-left:3px"></span></div>'
                f'<div style="width:80px;height:80px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center">'
                f'<svg width="36" height="36" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="#333" stroke-width="2.4"/>'
                f'<path d="M15.5 15.5l5 5" stroke="#333" stroke-width="2.4" stroke-linecap="round"/></svg></div></div>')
    return f'<div class="u16" {st_};justify-content:center">{esc(t)}</div>'


def chip_in(K, cid, tk, c):
    ft(K, f"#{cid}", tk, {"opacity": 0, "scale": .55, "y": 30, "filter": "blur(10px)"},
       {"opacity": 1, "scale": 1, "y": 0, "filter": "blur(0px)", "duration": .32, "ease": "back.out(1.5)"})
    if c.get("kind") == "search":
        n = len(c.get("t", ""))
        for j in range(n):
            st(K, f"#{cid}_c{j}", tk + .3 + j * .045, {"display": "inline"})
    K.sfx(tk, "pop", .1)


def norm(c):
    return c if isinstance(c, dict) else {"kind": "text", "t": c}


# ================================================================ devices: stages
def widget_card(K, t, dur, value="9:41", unit="AM", label="Today", rows=None, over=False, y=None, **p):
    i = K.uid("wc"); rows = list(rows or ["Morning plan", "Write the script"])
    cw, chh, x0, y0 = 760, 470, 160, (int(y or 1200) if over else 720)
    inner = (("" if over else '<div class="c1a" style="inset:0;background:#FAFAFA"></div>')
             + f'<div class="c1a" id="{i}_d1" style="left:470px;top:{y0 + 220}px;width:40px;height:40px;border-radius:50%;background:var(--g1)"></div>'
             f'<div class="c1a" id="{i}_d2" style="left:560px;top:{y0 + 210}px;width:30px;height:30px;border-radius:50%;background:#BDBDBD;filter:blur(2px)"></div>'
             f'<div class="c1a" style="left:{x0}px;top:{y0}px;width:{cw}px;height:{chh}px;perspective:1600px">'
             f'<div id="{i}_k" style="position:absolute;inset:0;border-radius:70px;background:var(--mesh);box-shadow:0 40px 80px rgba(80,60,120,.28),'
             f'inset 0 0 0 10px rgba(255,255,255,.55);overflow:hidden">'
             f'<div style="position:absolute;left:60px;bottom:60px;font-family:C16T;color:#fff"><div style="font-weight:600;font-size:40px;opacity:.95;display:flex;'
             f'align-items:center;gap:12px"><span style="width:22px;height:22px;border-radius:50%;background:#FFE08A"></span>{esc(label)}</div>'
             f'<div id="{i}_v" style="font-weight:800;font-size:150px;line-height:1;letter-spacing:-.04em">{esc(value)}<span style="font-size:50px;margin-left:10px">{esc(unit)}</span></div></div>'
             f'</div></div>')
    for k, r in enumerate(rows[:3]):
        fy = y0 - 90 + k * 104; fx = x0 + 400 + (k % 2) * 40
        blur = "filter:blur(3px);" if k == len(rows[:3]) - 1 and k > 0 else ""
        inner += (f'<div class="c1a" id="{i}_r{k}" style="left:{fx}px;top:{fy}px;{blur}"><div class="u16" style="position:relative;height:88px;font-size:34px;'
                  f'border-radius:24px;padding:0 26px;gap:16px"><div style="width:30px;height:30px;border-radius:8px;border:3px solid #333"></div>'
                  f'<div style="width:40px;height:10px;border-radius:5px;background:var(--g2)"></div>{esc(r)}</div></div>')
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=False, cam=not over)
    if over:
        K.hide_caps(t, t + dur)
        to(K, f"#{i}", t + dur - .18, {"opacity": 0, "duration": .16})
    ft(K, f"#{i}_d1", t, {"scale": 0}, {"scale": 1, "duration": .2, "ease": "back.out(2)"})
    ft(K, f"#{i}_d2", t + .06, {"scale": 0}, {"scale": 1, "duration": .2, "ease": "back.out(2)"})
    to(K, f"#{i}_d1,#{i}_d2", t + .26, {"opacity": 0, "duration": .1})
    ft(K, f"#{i}_k", t + .22, {"clipPath": "inset(40% 38% 40% 38% round 70px)", "rotationY": 0, "rotationX": 0, "scale": .9},
       {"clipPath": "inset(0% 0% 0% 0% round 70px)", "scale": 1, "duration": .45, "ease": "expo.out"})
    ft(K, f"#{i}_k", t + .6, {"rotationY": 0, "rotationX": 0}, {"rotationY": -14, "rotationX": 8, "duration": max(.3, dur - .6), "ease": "sine.inOut"})
    for k in range(len(rows[:3])):
        tk = t + .55 + k * .14
        ft(K, f"#{i}_r{k}", tk, {"opacity": 0, "x": 120, "y": 40, "scale": .7}, {"opacity": 1, "x": 0, "y": 0, "scale": 1, "duration": .4, "ease": "back.out(1.4)"})
        ft(K, f"#{i}_r{k}", tk + .4, {"y": 0}, {"y": -14 if k % 2 == 0 else 12, "duration": 1.0, "yoyo": True, "repeat": max(1, int(dur)), "ease": "sine.inOut"})
        K.sfx(tk, "pop", .1)
    K.sfx(t, "pop", .16); K.sfx(t + .22, "whoosh", .16)
    return i


def ai_pill(K, t, dur, text="Ask AI", over=False, y=None, **p):
    i = K.uid("ai"); py = int(y or 110) if over else 870
    letters = "".join(f'<span id="{i}_l{k}" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for k, ch in enumerate(text))
    w = 300 + len(text) * 46
    inner = (f'<div class="c1a" id="{i}_glow" style="left:{540 - w // 2 - 60}px;top:{py - 50}px;width:{w + 120}px;height:280px;border-radius:999px;background:var(--mesh);'
             f'filter:blur(70px);opacity:0"></div>'
             f'<div class="c1a" id="{i}_p" style="left:{540 - w // 2}px;top:{py}px;width:{w}px;height:180px;border-radius:60px;background:var(--mesh);'
             f'box-shadow:0 30px 70px rgba(0,0,0,.45),inset 0 0 0 2px rgba(255,255,255,.35);display:flex;align-items:center;justify-content:center;gap:24px;'
             f'font-family:C16T;font-weight:600;font-size:76px;color:#fff;overflow:hidden">'
             f'<div id="{i}_s">{spark(90)}</div><div style="white-space:nowrap">{letters}</div></div>')
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over, cam=not over)
    if over:
        to(K, f"#{i}", t + dur - .18, {"opacity": 0, "duration": .16})
    ft(K, f"#{i}_p", t, {"width": 70, "x": w // 2 - 35, "scaleY": .4, "opacity": 0}, {"width": 260, "x": w // 2 - 130, "scaleY": 1, "opacity": 1, "duration": .3, "ease": "back.out(1.6)"})
    ft(K, f"#{i}_s", t + .12, {"rotation": -180, "scale": 0}, {"rotation": 0, "scale": 1, "duration": .45, "ease": "back.out(1.8)"})
    to(K, f"#{i}_p", t + .42, {"width": w, "x": 0, "duration": .35, "ease": "expo.out"})
    ft(K, f"#{i}_glow", t + .3, {"opacity": 0}, {"opacity": .55, "duration": .5})
    for k in range(len(text)):
        st(K, f"#{i}_l{k}", t + .5 + k * .06, {"display": "inline"})
    if not over:
        ft(K, f"#{i}_c", t, {"scale": 1.15}, {"scale": 1.0, "duration": dur, "ease": "power1.out"})
    K.sfx(t, "pop", .2); K.sfx(t + .5, "type", .14)
    return i


def chip_build(K, t, dur, rows=None, at=None, **p):
    i = K.uid("cb")
    rows = rows or [[{"kind": "grad", "t": "Ask AI"}, {"kind": "avatar", "name": "Maya"}, {"kind": "ghost", "t": "Upload"}],
                    [{"kind": "filter", "t": "Filter", "n": 2}, {"kind": "seg"}, {"kind": "time", "t": "30 mins"}],
                    [{"kind": "icon"}, {"kind": "online", "t": "Online"}, {"kind": "progress", "t": "In progress"}]]
    rows = [[norm(c) for c in r] for r in rows]
    flat = [c for r in rows for c in r]
    ts = items_times(K, t, dur, len(flat), at, lead=.08, span=.75)
    gap, rh = 22, 100 + 22
    y_top = 960 - (len(rows) * rh) // 2
    html, n = "", 0
    for r_i, r in enumerate(rows):
        html += f'<div style="position:absolute;left:0;right:0;top:{y_top + r_i * rh}px;display:flex;justify-content:center;gap:{gap}px">'
        for c in r:
            html += chip_html(K, f"{i}_c{n}", c); n += 1
        html += '</div>'
    rw = max(sum(chip_w(c) for c in r) + gap * (len(r) - 1) for r in rows)
    inner = f'<div class="c1a" id="{i}_g" style="inset:0;transform-origin:50% 50%">{html}</div>'
    emit(K, i, t, dur, inner)
    for k, (c, tk) in enumerate(zip(flat, ts)):
        chip_in(K, f"{i}_c{k}", tk, c)
    z1 = min(1.4, 980 / max(rw, 1)); z0 = z1 * 1.35
    ft(K, f"#{i}_g", t, {"scale": z0, "y": (960 - (y_top + rh / 2)) * z0 * .9}, {"scale": z1, "y": 0, "duration": max(.6, dur * .85), "ease": "power2.inOut"})
    K.sfx(t, "whoosh", .12)
    return i


def toggle_card(K, t, dur, title="Settings", rows=None, on=None, at=None, over=False, y=None, **p):
    i = K.uid("tg"); rows = list(rows or ["Auto captions", "Smart cuts", "Music bed"]); on = list(range(len(rows))) if on is None else on
    ts = items_times(K, t + .3, max(.4, dur - .4), len(on), at, lead=.05, span=.7)
    rh = 130; ch = 150 + rh * len(rows); y0 = (int(y or 1920 - 150 - ch) if over else 960 - ch // 2)
    rws = "".join(f'<div style="display:flex;align-items:center;height:{rh}px;border-top:1.5px solid #EEE;font-family:C16T;font-weight:600;font-size:48px;color:#151515">'
                  f'{esc(r)}<div id="{i}_t{k}" style="margin-left:auto;width:120px;height:70px;border-radius:999px;background:#E3E3E3;position:relative">'
                  f'<div id="{i}_k{k}" style="position:absolute;left:6px;top:6px;width:58px;height:58px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.25)"></div>'
                  f'</div></div>' for k, r in enumerate(rows))
    inner = (f'<div class="c1a" id="{i}_cd" style="left:140px;top:{y0}px;width:800px;height:{ch}px;border-radius:50px;background:#fff;padding:40px 50px 10px;'
             f'box-shadow:0 40px 90px rgba(0,0,0,.5)"><div style="font-family:C16T;font-weight:800;font-size:60px;color:#151515;margin-bottom:24px;display:flex;'
             f'align-items:center;gap:18px"><div style="width:60px;height:60px;border-radius:18px;background:var(--mesh)"></div>{esc(title)}</div>{rws}</div>')
    emit(K, i, t, dur, inner, z=30 if over else 40, stage=not over, cam=not over)
    if over:
        K.hide_caps(t, t + dur)
        to(K, f"#{i}_cd", t + dur - .2, {"opacity": 0, "y": 60, "duration": .18})
    ft(K, f"#{i}_cd", t, {"scale": .6, "opacity": 0, "filter": "blur(12px)", "y": 80}, {"scale": 1, "opacity": 1, "filter": "blur(0px)", "y": 0, "duration": .38, "ease": "back.out(1.4)"})
    for k, tk in zip(on, ts):
        to(K, f"#{i}_k{k}", tk, {"x": 50, "duration": .22, "ease": "back.out(2)"})
        to(K, f"#{i}_t{k}", tk, {"background": K.th["g2"], "duration": .15})
        K.sfx(tk, "pop", .12)
    return i


# ================================================================ devices: on the face (in the band under the window)
def search_type(K, t, dur, text="how to start", results=None, y=1540, **p):
    i = K.uid("st"); results = list(results or [])
    c = {"kind": "search", "t": text}; w = max(700, chip_w(c) + 120)
    inner = (f'<div class="c1a" style="left:{540 - w // 2}px;top:{y - 50}px;width:{w}px;transform:scale(1.2)">{chip_html(K, i + "_s", dict(c, kind="search"))}</div>'
             .replace(f'width:{chip_w(c)}px', f'width:{w}px'))
    inner += (f'<div class="c1a" style="left:0;right:0;top:{y + 100}px;display:flex;justify-content:center;gap:18px;transform:scale(1.2)">'
              + "".join(chip_html(K, f"{i}_r{k}", {"kind": "progress" if k == 0 else "text", "t": r}) for k, r in enumerate(results)) + '</div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    chip_in(K, f"{i}_s", t, c)
    for k in range(len(results)):
        chip_in(K, f"{i}_r{k}", t + .35 + len(text) * .045 + k * .12, {"kind": "text"})
    to(K, f"#{i}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    K.sfx(t + .3, "type", .14)
    return i


def status_row(K, t, dur, items=None, at=None, y=1560, **p):
    i = K.uid("sr"); items = [norm(x) for x in (items or [{"kind": "online", "t": "Online"}, {"kind": "progress", "t": "In progress"}])]
    ts = items_times(K, t, dur, len(items), at, lead=.02, span=.6)
    inner = (f'<div class="c1a" style="left:0;right:0;top:{y - 50}px;display:flex;justify-content:center;gap:20px;transform:scale(1.3)">'
             + "".join(chip_html(K, f"{i}_c{k}", c) for k, c in enumerate(items)) + '</div>')
    emit(K, i, t, dur, inner, z=30, stage=False)
    for k, (c, tk) in enumerate(zip(items, ts)):
        chip_in(K, f"{i}_c{k}", tk, c)
    to(K, f"#{i}", t + dur - .14, {"opacity": 0, "duration": .14})
    K.hide_caps(t + .02, t + dur)   # +.02: after a full-screen beat re-shows the captions at t
    return i


# ================================================================ captions: a white UI chip under the window, accent word in a gradient pill
def caption_box(words, g, emph=None):
    txt = " ".join(clean(words[i]["w"]) for i in g)
    return min(1000, len(txt) * .52 * 56 + 80), 50, 50


def captions_html(K, words, emph=None, y=1530, breaks=(), total=None, n=3, cls="", place=None):
    gs = caption_groups(words, emph, breaks, n)
    els = []
    for g_i, g in enumerate(gs):
        toks = [clean(words[i]["w"]) for i in g]; ai = pick_accent(toks, emph)
        a = words[g[0]]["s"] - 0.04
        b = (words[gs[g_i + 1][0]]["s"] - 0.04) if g_i + 1 < len(gs) else min(total or 1e9, words[g[-1]]["e"] + 0.6)
        b = min(b, words[g[-1]]["e"] + 0.9)
        gid = K.uid("cg")
        inner = "".join((f'<span class="u16a" id="{gid}w{k}">{esc(x)}</span>' if k == ai else f'<span class="u16c" id="{gid}w{k}">{esc(x)}</span>')
                        for k, x in enumerate(toks))
        els.append(f'<div class="c1g" id="{gid}" style="white-space:nowrap"><span class="u16cap" id="{gid}b">{inner}</span></div>')
        st(K, f"#{gid}", a, {"opacity": 1}); st(K, f"#{gid}", b, {"opacity": 0})
        ft(K, f"#{gid}b", a, {"scale": .7, "filter": "blur(8px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .22, "ease": "back.out(1.6)"})
        for k, i in enumerate(g):
            tt = max(a, words[i]["s"] - 0.03)
            ft(K, f"#{gid}w{k}", tt, {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0, "duration": .16, "ease": "power2.out"})
    if total and K.show:                                    # opt-in showcase layout: the speaker in a rounded window on the charcoal stage (z 3)
        K.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="9" style="inset:0;z-index:3;overflow:hidden;pointer-events:none">'
                     f'<div style="position:absolute;left:60px;top:140px;width:960px;height:1220px;border-radius:60px;box-shadow:0 0 0 1600px #1E1E1E,'
                     f'inset 0 0 0 2px rgba(255,255,255,.10),inset 0 0 60px rgba(0,0,0,.35)"></div></div>')
    return f'<div class="c1cap cap {cls}" style="top:{y}px;{tvars(K.th)}">{"".join(els)}</div>'


# ================================================================ transitions
def t_dissolve(K, T, out_sel=None, in_sel=None, **_):
    i = K.uid("td")
    K.els.append(f'<div id="{i}" class="clip" data-start="{T - .2:.3f}" data-duration=".45" data-track-index="{K.track()}" style="inset:0;z-index:90;background:#6E6E6E;'
                 f'opacity:0;pointer-events:none"></div>')
    ft(K, f"#{i}", T - .2, {"opacity": 0}, {"opacity": .85, "duration": .2, "ease": "power1.in"})
    to(K, f"#{i}", T, {"opacity": 0, "duration": .25, "ease": "power1.out"})
    if out_sel:
        to(K, out_sel, T - .2, {"filter": "blur(20px)", "duration": .2})
        st(K, out_sel, T + .01, {"filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"filter": "blur(20px)"}, {"filter": "blur(0px)", "duration": .3, "immediateRender": False})
    K.sfx(T - .15, "whoosh", .14); K.mark(T - .2); K.mark(T)


def t_pullback(K, T, out_sel=None, in_sel=None, **_):
    if out_sel:
        to(K, out_sel, T - .15, {"scale": .85, "opacity": .4, "filter": "blur(10px)", "duration": .15, "ease": "power2.in"})
        st(K, out_sel, T + .01, {"scale": 1, "opacity": 1, "filter": "blur(0px)"})
    if in_sel:
        ft(K, in_sel, T, {"scale": 1.6, "filter": "blur(16px)"}, {"scale": 1, "filter": "blur(0px)", "duration": .4, "ease": "expo.out", "immediateRender": False})
    K.sfx(T - .1, "whoosh", .18); K.mark(T - .15); K.mark(T)


TRANSITIONS = dict(_C1.TRANSITIONS, dissolve=t_dissolve, pullback=t_pullback, glitch=t_dissolve, blob=t_dissolve, diag=t_pullback)

DEVICES = dict(_C1.DEVICES, widget_card=widget_card, ai_pill=ai_pill, chip_build=chip_build, toggle_card=toggle_card, search_type=search_type,
               status_row=status_row)
OVER_ONLY = _C1.OVER_ONLY | {"search_type", "status_row"}


def is_fullscreen(kind, params):
    return kind in DEVICES and kind not in OVER_ONLY and not params.get("over")


def call(K, kind, t, dur, params):
    p = {k: v for k, v in params.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "items_at")}
    if params.get("items_at"):
        p["at"] = params["items_at"]
    if kind == "glass_counter" and "to" in p:
        p["to_"] = p["to"]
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
