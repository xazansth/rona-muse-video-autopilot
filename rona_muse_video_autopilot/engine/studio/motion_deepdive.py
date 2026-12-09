# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""DEEP DIVE theme ("deepdive"): in-depth resource / geopolitics discovery videos (Australian discovery channels).
Breakdown: research/deepdive/BREAKDOWN.md. Full-frame aerials and macro shots, 5-10 s, dips to black between beats,
country maps lit on a dark Blue Marble globe, frosted glass number panels, timeline chapter titles, small black data tags.
Shares the documentary devices (gold counter, stat + typed unit, callout, map circle, year scrub, article card, polaroid, orbs),
restyled by this theme.

Templates  T(ctx, t0, dur, **params):
  country_map     dark globe, the country lights up with a white rim, its name types in; optional pins and zoom from a wider view
  glass_stat      footage blurred behind a frosted dark panel, number counts up with a caption
  chapter_line    dark grid stage, a timeline draws with small date tags at both ends, the chapter title fades in
  corner_tag      black data tag: "tr" = black box, heavy caps (top-right); "bl" = rounded pill, condensed caps, orange dots (bottom-left)
  serif_kicker    big light serif caps top-left ("OPERATING SINCE 2017"); a number counts up ("10" + small "2023")
  pill_label      centred grey glass pill with white caps ("JAPANESE CASH INVESTMENT")
  multiplier_bars dark stage, two bars grow while their values count ("1x" red vs "10x" blue)
  photo_pair      two white-bordered B&W photos land on a blurred dark copy of the footage
  specimen_plaque museum-style dark plaque bottom-right (name + formula / detail)
  big_percent     big white number with a condensed caption under it, on the footage
  dip             fade through black between two shots (transition "dip")
python -m studio.motion_deepdive -> projects/_motion_demo/deepdive/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os

W, H = 1920, 1080
ORANGE, RED, BLUE = "#F2A33A", "#E5484D", "#4A63F0"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _doc():
    from studio import motion_documentary as D
    return D


def _letters(M, s, cls="ddl"):
    return "".join(f'<span class="{cls}">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in s)


# ================================================================================================ MAPS
def country_map(ctx, t0, dur, country, label=None, tint="native", pins=None, also=None, zoom_from=None, center=None, span=None):
    """country lit on a dark globe, white rim, name types in at its centre.
    country: name or list of names. pins: [[lon, lat, "text"], ...]. also: [[name, tint, strength], ...] softly lit neighbours.
    zoom_from: span (degrees) of a wider starting view (e.g. 120) - the camera flies in from it."""
    from studio import geomap as G
    M = _m()
    names = country if isinstance(country, list) else [country]
    tgt = G.render("dd", names, center=tuple(center) if center else None, span=span, tint=tint, others=also)
    meta = json.load(open(tgt["meta"]))
    lbl = names[0] if label is None else label
    cx, cy = G.centroid(names[0], meta)
    pin_html = ""
    for k, (lon, lat, txt) in enumerate(pins or []):
        x, y = G.xy(meta, lon, lat)
        pin_html += f'<div class="ddpin p{k}" style="left:{x}px;top:{y}px"><i></i><b>{M.esc(txt)}</b></div>'
    inner = (f'<img class="ddbase" src="{ctx.media(tgt["base"])}"/><img class="ddlit" src="{ctx.media(tgt["lit"])}"/>'
             + (f'<div class="ddcname" style="left:{cx}px;top:{cy}px">{_letters(M, lbl.upper())}</div>' if lbl else "") + pin_html)
    wide = ""
    if zoom_from:
        wv = G.render("ddw", names, center=(meta["lon_c"], meta["lat_c"]), span=zoom_from, tint=tint, others=also)
        wide = f'<div class="ddwide"><img src="{ctx.media(wv["base"])}"/><img class="ddlitw" src="{ctx.media(wv["lit"])}"/></div>'
    eid = ctx.clip(f'<div class="ddmap">{wide}<div class="ddtgt">{inner}</div></div><div class="ddvig"></div>', t0, dur, 11)
    a = t0
    if zoom_from:
        f = zoom_from / meta["span"]; fly = min(2.2, dur * 0.4)
        ctx.js.append(f'tl.set("#{eid} .ddtgt",{{transformOrigin:"50% 50%",scale:{1 / f:.4f},opacity:0}},{t0:.3f});'
                      f'tl.fromTo("#{eid} .ddwide",{{opacity:0}},{{opacity:1,duration:0.5}},{t0:.3f});'
                      f'tl.fromTo("#{eid} .ddlitw",{{opacity:0}},{{opacity:1,duration:0.6}},{t0 + 0.3:.3f});'
                      f'tl.to("#{eid} .ddwide",{{scale:{f:.4f},transformOrigin:"50% 50%",duration:{fly:.2f},ease:"power2.inOut"}},{t0 + 0.5:.3f});'
                      f'tl.to("#{eid} .ddtgt",{{scale:1,duration:{fly:.2f},ease:"power2.inOut"}},{t0 + 0.5:.3f});'
                      f'tl.to("#{eid} .ddtgt",{{opacity:1,duration:{fly * 0.5:.2f}}},{t0 + 0.5 + fly * 0.5:.3f});'
                      f'tl.set("#{eid} .ddwide",{{opacity:0}},{t0 + 0.55 + fly:.3f});')
        a = t0 + 0.5 + fly
        ctx.js.append(f'tl.set("#{eid} .ddlit",{{opacity:1}},{t0:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("#{eid} .ddbase",{{opacity:0}},{{opacity:1,duration:0.6}},{t0:.3f});'
                      f'tl.fromTo("#{eid} .ddlit",{{opacity:0,filter:"brightness(.4)",scale:0.985}},{{opacity:1,filter:"brightness(1)",scale:1,duration:1.1,ease:"power2.out"}},{t0 + 0.3:.3f});')
        a = t0 + 0.9
    ctx.js.append(f'tl.fromTo("#{eid} .ddtgt",{{scale:1}},{{scale:1.07,duration:{max(t0 + dur - a, 0.5):.2f},ease:"none"}},{a:.3f});')
    if lbl:
        ctx.js.append(f'tl.fromTo("#{eid} .ddcname .ddl",{{opacity:0}},{{opacity:1,duration:0.03,stagger:0.07}},{a + 0.2:.3f});')
    for k in range(len(pins or [])):
        ctx.js.append(f'tl.fromTo("#{eid} .p{k}",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)"}},{a + 0.6 + k * 0.5:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


# ================================================================================================ NUMBERS
def glass_stat(ctx, t0, dur, bg, value, label="", prefix="", suffix=""):
    """footage blurred behind a frosted dark rounded panel; the number counts up, caption under it"""
    M = _m(); D = _doc()
    if bg:
        D._bgf(ctx, bg, t0, dur, "brightness(.62) saturate(.8)", push=1.05)
    eid = ctx.clip(f'<div class="ddglass"><b>{M.esc(prefix)}0{M.esc(suffix)}</b><i>{M.esc(label)}</i></div>', t0, dur, 13)
    d = min(2.0, dur * 0.4)
    ctx.js.append(f'tl.fromTo("#{eid} .ddglass",{{opacity:0,scale:0.94}},{{opacity:1,scale:1,duration:0.5,ease:"power2.out"}},{t0 + 0.15:.3f});'
                  + D._count(f"#{eid} .ddglass b", value, t0 + 0.3, d, prefix, suffix)
                  + f'tl.to("#{eid} .ddglass",{{scale:1.04,duration:{max(dur - 0.7, 0.5):.2f},ease:"none"}},{t0 + 0.65:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def big_percent(ctx, t0, dur, value, caption="", suffix="%", prefix=""):
    """big white bold number (counts up) with a condensed caps caption under it, centred on the footage"""
    M = _m(); D = _doc()
    eid = ctx.clip(f'<div class="ddpct"><b>{M.esc(prefix)}0{M.esc(suffix)}</b><i>{M.esc(caption.upper())}</i></div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .ddpct b",{{opacity:0,filter:"blur(12px)",scale:1.15}},{{opacity:1,filter:"blur(0px)",scale:1,duration:0.6,ease:"power2.out"}},{t0 + 0.1:.3f});'
                  + D._count(f"#{eid} .ddpct b", value, t0 + 0.1, 0.9, prefix, suffix)
                  + f'tl.fromTo("#{eid} .ddpct i",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.7:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def multiplier_bars(ctx, t0, dur, title, left, right):
    """dark radial stage; two bars grow from the baseline while their values count ("1x" vs "10x").
    left/right: [label, value, colour?]"""
    M = _m(); D = _doc()
    num = lambda v: int(float(v)) if float(v) == int(float(v)) else float(v)
    lv, rv = num(left[1]), num(right[1]); top = max(lv, rv) or 1
    lc = left[2] if len(left) > 2 else RED; rc = right[2] if len(right) > 2 else BLUE
    hl, hr = max(14, 420 * lv / top), max(14, 420 * rv / top)
    eid = ctx.clip(f'<div class="ddstage"></div><div class="ddmul"><h3>{M.esc(title)}</h3><i class="ddsep"></i>'
                   f'<div class="ddcol c0"><div class="stk"><b style="color:{lc}">0x</b><span class="ddbar b0" style="background:{lc}"></span></div><em>{M.esc(left[0].upper())}</em></div>'
                   f'<div class="ddcol c1"><div class="stk"><b style="color:{rc}">0x</b><span class="ddbar b1" style="background:{rc}"></span></div><em>{M.esc(right[0].upper())}</em></div></div>', t0, dur, 12)
    d = min(2.2, dur * 0.45)
    ctx.js.append(f'tl.fromTo("#{eid} .ddmul h3",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .ddsep,#{eid} em",{{opacity:0}},{{opacity:1,duration:0.4}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} .b0",{{height:0}},{{height:{hl:.0f},duration:{d:.2f},ease:"power2.out"}},{t0 + 0.5:.3f});'
                  f'tl.fromTo("#{eid} .b1",{{height:0}},{{height:{hr:.0f},duration:{d:.2f},ease:"power2.out"}},{t0 + 0.5:.3f});'
                  + D._count(f"#{eid} .c0 b", lv, t0 + 0.5, d, "", "x") + D._count(f"#{eid} .c1 b", rv, t0 + 0.5, d, "", "x"))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


# ================================================================================================ TEXT
def chapter_line(ctx, t0, dur, title, left="", right=""):
    """dark grid stage; a thin timeline draws left to right, small white date tags pop at both ends, the title fades in tracked"""
    M = _m()
    tags = (f'<b class="ddtg t0">{M.esc(left)}</b>' if left else "") + (f'<b class="ddtg t1">{M.esc(right)}</b>' if right else "")
    eid = ctx.clip(f'<div class="ddgrid"></div><div class="ddch"><h2>{M.esc(title.upper())}</h2><i class="ddtl"></i><i class="ddmid"></i>{tags}</div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .ddtl",{{scaleX:0}},{{scaleX:1,duration:0.9,ease:"power2.inOut"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .t0",{{opacity:0,y:6}},{{opacity:1,y:0,duration:0.3}},{t0 + 0.2:.3f});'
                  f'tl.fromTo("#{eid} .ddmid",{{scale:0}},{{scale:1,duration:0.3}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .t1",{{opacity:0,y:6}},{{opacity:1,y:0,duration:0.3}},{t0 + 0.95:.3f});'
                  f'tl.fromTo("#{eid} h2",{{opacity:0,letterSpacing:"0.24em"}},{{opacity:1,letterSpacing:"0.12em",duration:1.1,ease:"power2.out"}},{t0 + 0.5:.3f});'
                  f'tl.to("#{eid} .ddch",{{y:-6,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


def corner_tag(ctx, t0, dur, text, pos="tr"):
    """small black data tag. pos "tr": black box with heavy white caps, top-right (types in).
    pos "bl": rounded dark pill, condensed caps, parts split by "•" get orange dots, bottom-left."""
    M = _m()
    if pos == "bl":
        parts = [p.strip() for p in text.replace("·", "•").split("•")]
        inner = '<em>•</em>'.join(f'<span>{M.esc(p.upper())}</span>' for p in parts)
        eid = ctx.clip(f'<div class="ddbl">{inner}</div>', t0, dur, 15)
        ctx.js.append(f'tl.fromTo("#{eid} .ddbl",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.4,ease:"power2.out"}},{t0 + 0.25:.3f});')
    else:
        eid = ctx.clip(f'<div class="ddtr">{_letters(M, text.upper())}</div>', t0, dur, 15)
        ctx.js.append(f'tl.fromTo("#{eid} .ddtr",{{opacity:0}},{{opacity:1,duration:0.2}},{t0 + 0.25:.3f});'
                      f'tl.fromTo("#{eid} .ddtr .ddl",{{opacity:0}},{{opacity:1,duration:0.02,stagger:0.035}},{t0 + 0.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def serif_kicker(ctx, t0, dur, text, sub=""):
    """big light serif caps top-left. A plain number counts up (with `sub` small under it, e.g. a year)."""
    M = _m(); D = _doc()
    num = str(text).replace(",", "").replace(".", "", 1).isdigit()
    eid = ctx.clip(f'<div class="ddsk{" n" if num else ""}"><b>{M.esc(str(text).upper() if not num else "0")}</b><i>{M.esc(sub)}</i></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .ddsk b",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:0.8,ease:"power2.out"}},{t0 + 0.2:.3f});'
                  f'tl.fromTo("#{eid} .ddsk i",{{opacity:0}},{{opacity:1,duration:0.5}},{t0 + 0.8:.3f});')
    if num:
        ctx.js.append(D._count(f"#{eid} .ddsk b", text, t0 + 0.2, 1.0))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


def pill_label(ctx, t0, dur, text, y=540):
    """centred translucent grey pill with white caps"""
    M = _m()
    eid = ctx.clip(f'<div class="ddpill" style="top:{y - 30}px">{M.esc(text.upper())}</div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .ddpill",{{opacity:0,scale:0.96}},{{opacity:1,scale:1,duration:0.5}},{t0 + 0.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def specimen_plaque(ctx, t0, dur, name, detail=""):
    """museum-style dark plaque bottom-right: caps name + small formula / detail"""
    M = _m()
    eid = ctx.clip(f'<div class="ddplq"><b>{M.esc(name.upper())}</b><i>{M.esc(detail)}</i></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .ddplq",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.5,ease:"power2.out"}},{t0 + 0.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


# ================================================================================================ PHOTOS
def photo_pair(ctx, t0, dur, bg=None, img=None, img2=None):
    """blurred dark copy of the footage; the back photo lands first, then the front photo slides over it.
    img = front photo (defaults to the shot's own photo), img2 = back photo (defaults to img)"""
    M = _m(); D = _doc()
    img1 = img or bg
    D._bgf(ctx, bg or img1, t0, dur, "blur(14px) brightness(.4) saturate(.6)", push=1.08)
    img2 = img2 or img1
    eid = ctx.clip(f'<div class="ddph back"><img src="{ctx.media(img2)}"/></div><div class="ddph front"><img src="{ctx.media(img1)}"/></div>', t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} .back",{{opacity:0,x:120,rotation:12}},{{opacity:1,x:0,rotation:6,duration:0.6,ease:"power3.out"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .front",{{opacity:0,x:200,rotation:-2}},{{opacity:1,x:0,rotation:-4,duration:0.7,ease:"power3.out"}},{t0 + 0.6:.3f});'
                  f'tl.to("#{eid} .ddph",{{scale:1.05,duration:{max(dur - 1.3, 0.5):.2f},ease:"none"}},{t0 + 1.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


# ================================================================================================ TRANSITION
def dip(ctx, t, d=0.5):
    """fade through black centred on the cut at t"""
    eid = ctx.clip('<div class="dddip"></div>', max(t - d / 2, 0), d, 30)
    ctx.js.append(f'tl.fromTo("#{eid} .dddip",{{opacity:0}},{{opacity:1,duration:{d / 2:.3f},ease:"power1.in"}},{max(t - d / 2, 0):.3f});'
                  f'tl.to("#{eid} .dddip",{{opacity:0,duration:{d / 2:.3f},ease:"power1.out"}},{t:.3f});')


CSS = """
.ddmap{position:absolute;inset:0;overflow:hidden;background:#02060E}
.ddwide,.ddtgt{position:absolute;inset:0}.ddwide img,.ddtgt img{position:absolute;left:0;top:0;width:1920px;height:1080px}
.ddcname{position:absolute;transform:translate(-50%,-50%);font-family:'InterV';font-weight:800;font-size:46px;letter-spacing:.06em;color:#fff;
  white-space:nowrap;text-shadow:0 2px 4px rgba(0,0,0,.7),0 0 24px rgba(0,0,0,.6)}
.ddpin{position:absolute;transform:translate(-50%,-100%)}.ddpin i{position:absolute;left:50%;bottom:-8px;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:#fff;box-shadow:0 0 10px #fff}
.ddpin b{display:block;margin-bottom:16px;background:#fff;color:#141414;font-family:'InterV';font-weight:700;font-size:22px;padding:6px 14px;border-radius:5px;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.5)}
.ddvig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 55%,rgba(0,0,0,.55) 100%)}
.ddglass{position:absolute;left:50%;top:50%;width:760px;margin-left:-380px;margin-top:-170px;padding:52px 40px 46px;border-radius:30px;text-align:center;
  background:rgba(28,26,24,.55);backdrop-filter:blur(26px) saturate(.9);-webkit-backdrop-filter:blur(26px);border:1px solid rgba(255,255,255,.10);
  box-shadow:0 30px 80px rgba(0,0,0,.45)}
.ddglass b{display:block;font-family:'OpenSansV';font-weight:700;font-size:150px;line-height:1;color:#fff;letter-spacing:-.01em}
.ddglass i{display:block;font-style:normal;font-family:'OpenSansV';font-weight:400;font-size:36px;color:rgba(255,255,255,.88);margin-top:26px;letter-spacing:.02em}
.ddpct{position:absolute;left:0;top:360px;width:1920px;text-align:center;color:#fff;text-shadow:0 6px 30px rgba(0,0,0,.6)}
.ddpct b{display:block;font-family:'InterV';font-weight:900;font-size:190px;line-height:1}
.ddpct i{display:block;font-style:normal;font-family:'Bebas';font-size:46px;letter-spacing:.06em;margin-top:10px}
.ddstage{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#262626 0%,#141414 55%,#0A0A0A 100%)}
.ddmul{position:absolute;left:560px;top:190px;width:800px;height:700px}
.ddmul h3{position:absolute;left:0;width:800px;top:0;text-align:center;font-family:'OpenSansV';font-weight:700;font-size:34px;color:#fff}
.ddsep{position:absolute;left:399px;top:110px;width:2px;height:520px;background:rgba(255,255,255,.10)}
.ddcol{position:absolute;top:110px;width:300px;height:520px}.ddcol.c0{left:50px}.ddcol.c1{left:450px}
.ddcol .stk{position:absolute;left:0;bottom:60px;width:300px;display:flex;flex-direction:column;align-items:center}
.ddcol .ddbar{display:block;width:150px;height:0;border-radius:4px 4px 0 0}
.ddcol b{font-family:'OpenSansV';font-weight:800;font-size:54px;margin-bottom:8px}
.ddcol em{position:absolute;left:0;width:300px;bottom:10px;text-align:center;font-style:normal;font-family:'OpenSansV';font-weight:700;font-size:20px;letter-spacing:.06em;color:#E8E8E8}
.ddgrid{position:absolute;inset:0;background-color:#141414;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:96px 96px}
.ddgrid::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 30%,rgba(0,0,0,.6) 100%)}
.ddch{position:absolute;left:260px;top:440px;width:1400px;height:200px}
.ddch h2{position:absolute;left:0;width:1400px;top:0;text-align:center;font-family:'Bebas';font-weight:400;font-size:96px;color:#F2F2F2;letter-spacing:.12em;white-space:nowrap}
.ddtl{position:absolute;left:0;top:150px;width:1400px;height:2px;background:rgba(255,255,255,.35);transform-origin:0 50%}
.ddmid{position:absolute;left:695px;top:146px;width:10px;height:10px;border-radius:50%;background:#fff}
.ddtg{position:absolute;top:116px;background:#fff;color:#111;font-family:'InterV';font-weight:800;font-size:20px;padding:3px 12px;border-radius:3px}
.ddtg.t0{left:40px}.ddtg.t1{right:40px}
.ddtr{position:absolute;right:70px;top:56px;background:#050505;color:#fff;font-family:'InterV';font-weight:900;font-size:34px;letter-spacing:.08em;
  padding:14px 30px;box-shadow:0 8px 24px rgba(0,0,0,.4);white-space:nowrap}
.ddbl{position:absolute;left:70px;bottom:64px;background:rgba(18,16,14,.88);color:#fff;font-family:'Bebas';font-size:44px;letter-spacing:.04em;
  padding:10px 26px 6px;border-radius:14px;white-space:nowrap;box-shadow:0 8px 24px rgba(0,0,0,.4)}
.ddbl em{font-style:normal;color:__O__;margin:0 14px;font-family:'InterV';font-size:30px;vertical-align:6px}
.ddsk{position:absolute;left:84px;top:64px;font-variant-numeric:lining-nums;font-feature-settings:"lnum" 1;color:#E9ECEF;text-shadow:0 2px 8px rgba(0,0,0,.55),0 8px 40px rgba(0,0,0,.35)}
.ddsk b{display:block;font-family:'Cormorant';font-weight:500;font-size:112px;line-height:1;letter-spacing:.02em}
.ddsk.n b{font-size:120px}.ddsk i{display:block;font-style:normal;font-family:'Cormorant';font-weight:500;font-size:34px;margin-top:4px;opacity:.9}
.ddpill{position:absolute;left:50%;transform:translateX(-50%);background:rgba(70,70,70,.72);color:#fff;font-family:'InterV';font-weight:600;font-size:30px;
  letter-spacing:.04em;padding:12px 30px;border-radius:8px;white-space:nowrap;backdrop-filter:blur(6px)}
.ddplq{position:absolute;right:70px;bottom:70px;width:440px;background:linear-gradient(180deg,#24272B,#15171A);border:1px solid rgba(255,255,255,.12);
  border-radius:10px;padding:22px 28px;box-shadow:0 18px 40px rgba(0,0,0,.55)}
.ddplq b{display:block;font-family:'OpenSansV';font-weight:600;font-size:34px;letter-spacing:.08em;color:#EDEDED}
.ddplq i{display:block;font-style:normal;font-family:'OpenSansV';font-size:22px;color:#BDBDBD;margin-top:6px}
.ddph{position:absolute;left:560px;top:270px;width:800px;height:540px;background:#F2F0EA;padding:18px;box-shadow:0 30px 70px rgba(0,0,0,.6)}
.ddph img{width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.1)}
.ddph.back{left:700px;top:230px}
.dddip{position:absolute;inset:0;background:#000}
.dogold{font-family:'OswaldB';font-weight:700;font-size:150px;letter-spacing:.01em;color:#FFC23A;
  background:linear-gradient(180deg,#FFE7A0 0%,#FFC23A 45%,#E08A12 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;
  filter:drop-shadow(0 0 18px rgba(255,150,30,.55)) drop-shadow(0 4px 2px rgba(80,30,0,.6));text-shadow:none}
""".replace("__O__", ORANGE)


def _theme():
    D = _doc()
    return {"accent": D.GOLD, "hl_h": "100%",
            "faces": D.THEME["faces"] + [("Cormorant", "CormorantGaramond.ttf", "300 700"), ("OpenSansV", "OpenSans.ttf", "300 800"),
                                         ("Bebas", "BebasNeue-Regular.ttf", "400"), ("OswaldB", "Oswald-Bold.ttf", "700")],
            "css": D.CSS + CSS}


THEME = _theme()


def demo():
    """python -m studio.motion_deepdive -> projects/_motion_demo/deepdive/hf (every template once)"""
    import shutil, sys
    M = _m(); D = _doc()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "deepdive", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="deepdive")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    t = 0.0

    def foot(src, d):
        nonlocal t
        D._bgf(ctx, S(src), t, d, push=1.06)
        return t
    country_map(ctx, t, 5.0, "Australia", tint="red"); t += 5.0
    dip(ctx, t)
    a = foot("o_refnight.mp4", 4.5); serif_kicker(ctx, a, 4.5, "Operating since 2017"); t += 4.5
    a = foot("o_pumpjacks.mp4", 4.5); corner_tag(ctx, a, 4.5, "400 kg of rare earths"); t += 4.5
    glass_stat(ctx, t, 5.0, S("o_refinery.mp4"), 2010, "China's Rare Earth Dominance"); t += 5.0
    dip(ctx, t)
    chapter_line(ctx, t, 4.5, "The chemistry monopoly", "1983", "2026"); t += 4.5
    dip(ctx, t)
    country_map(ctx, t, 6.0, "China", zoom_from=150, pins=[[116.4, 39.9, "Beijing"]]); t += 6.0
    D.stat_type(ctx, t, 4.5, S("o_mine.mp4"), 15, "Rare Earth Oxides"); t += 4.5
    D.gold_counter(ctx, t, 4.5, S("o_plain.mp4"), 549000000); t += 4.5
    a = foot("o_pump.mp4", 4.0); big_percent(ctx, a, 4.0, 20, "EV motors outside China supplied by one company"); t += 4.0
    a = foot("o_port.mp4", 4.5); corner_tag(ctx, a, 4.5, "Jan 2024 • Mine suspension", pos="bl"); t += 4.5
    multiplier_bars(ctx, t, 5.0, "Value Multiplier: Lithium Processing", ["Raw spodumene", 1], ["Lithium hydroxide", 10]); t += 5.0
    dip(ctx, t)
    photo_pair(ctx, t, 4.5, S("o_platform.mp4"), img=S("st_o_pumpjacks.jpg"), img2=S("st_o_mine.jpg")); t += 4.5
    a = foot("o_chimney.mp4", 4.0); pill_label(ctx, a, 4.0, "Japanese cash investment"); t += 4.0
    a = foot("o_refnight2.mp4", 4.5); D.callout_label(ctx, a, 4.5, "Lithium Processing", 880, 520, 1250, 300); specimen_plaque(ctx, a, 4.5, "Carbonatite", "(Ca, Na, K) CO3-rich igneous rock"); t += 4.5
    D.article_card(ctx, t, 5.5, S("o_dunes.mp4"), "Tianqi forms joint venture with IGO",
                   "A Chinese lithium producer partnered with an Australian miner in 2022, combining Chinese processing expertise with Australian resources."); t += 5.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[deepdive] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
