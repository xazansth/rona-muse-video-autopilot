"""Footy CRT - cinematic football documentary (library/style_pack/footy_crt/theme.py, built-in style pack), 2026-10-18.
The footage plays inside a retro wood-cabinet CRT television standing in a dim living room (drawn in HTML/CSS/SVG: lamp, plant,
sideboard, rabbit-ear antenna, picture frame, dust in the lamp light). The camera pushes slowly into the set; on a cue the screen
fills the frame and dissolves into full-frame footage. Faded cinematic grade with crushed blacks, heavy vignette, film grain,
chromatic edges, slow dissolves, small white sentence-case subtitles, thin year titles over stadiums, small lower thirds.
Templates fc_<what>(ctx, t0, dur, ...). Our own set - never a reference channel's footage, room plate or name.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import os

ID = "footy_crt"
HERE = os.path.dirname(os.path.abspath(__file__))
ACC = "#E9E4DA"

# screen geometry in set pixels (TV body 470,230 / bezel +40 / screen +22) -> centre and the camera that fills the frame with it
SCR = (532, 292, 596, 476)
SCX, SCY = SCR[0] + SCR[2] / 2, SCR[1] + SCR[3] / 2
FILL = (round(max(1920 / SCR[2], 1080 / SCR[3]) * 1.03, 3), round(960 - SCX), round(540 - SCY))

_TRACK = [200]


def _m():
    from studio import motion as M
    return M


def E(s):
    return _m().esc(s)


def _tr():
    _TRACK[0] += 1
    return _TRACK[0]


def _vid(ctx, src, t0, dur, ms=0.0, cls="", style=""):
    rel = ctx.media(src)
    return (f'<video id="{ctx.uid("fcv")}" class="clip {cls}" style="{style}" data-start="{t0:.3f}" data-duration="{dur:.3f}" '
            f'data-track-index="{_tr()}" data-media-start="{ms:.3f}" data-volume="0" muted playsinline src="{rel}"></video>')


def _root(ctx, inner, t0, dur, z):
    return ctx.clip(inner, t0, dur, _tr(), style=f"z-index:{z};overflow:hidden")


def _fade(ctx, eid, t0, dur, xin, xout):
    js = f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{xin:.2f},ease:"sine.inOut"}},{t0:.3f});' if xin else ""
    if xout:
        js += f'tl.to("#{eid}",{{opacity:0,duration:{xout:.2f},ease:"sine.inOut"}},{t0 + dur - xout:.3f});'
    ctx.js.append(js)


# ------------------------------------------------------------------ the living-room set (static SVG + CSS)
def _plant():
    out = []
    for k in range(13):
        a = math.radians(-150 + k * 10 + (7 if k % 2 else 0))
        ln = 200 + (k * 37) % 150
        x0, y0 = 1505, 742
        x1, y1 = x0 + math.cos(a) * ln, y0 + math.sin(a) * ln
        nx, ny = -math.sin(a) * 34, math.cos(a) * 34
        mx, my = x0 + math.cos(a) * ln * .55, y0 + math.sin(a) * ln * .55 - 30
        out.append(f'<path d="M{x0} {y0} Q{mx + nx:.0f} {my + ny:.0f} {x1:.0f} {y1:.0f} Q{mx - nx:.0f} {my - ny:.0f} {x0} {y0}Z" class="lf"/>')
    return "".join(out)


DECO = ('<svg class="fcdeco" viewBox="0 0 1920 1080"><defs>'
        '<linearGradient id="fcshade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9b877"/><stop offset=".7" stop-color="#ffdca6"/>'
        '<stop offset="1" stop-color="#fff0d0"/></linearGradient>'
        '<linearGradient id="fcpot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3a2a1e"/><stop offset=".35" stop-color="#5a412e"/>'
        '<stop offset="1" stop-color="#140d08"/></linearGradient>'
        '<radialGradient id="fcpic" cx=".4" cy=".4" r=".8"><stop offset="0" stop-color="#3b3027"/><stop offset="1" stop-color="#120d0a"/></radialGradient></defs>'
        # picture frame on the wall
        '<rect x="1590" y="170" width="230" height="290" class="pf"/><rect x="1612" y="192" width="186" height="246" fill="url(#fcpic)"/>'
        '<path d="M1630 420 L1690 330 L1730 380 L1760 340 L1790 420Z" fill="#0c0907" opacity=".8"/>'
        # lamp: base, stem, shade, bulb glow
        '<ellipse cx="380" cy="826" rx="70" ry="10" fill="#0b0805"/><path d="M335 826 Q340 770 380 760 Q420 770 425 826Z" fill="#2c2017"/>'
        '<rect x="375" y="680" width="10" height="84" fill="#3a2a1d"/>'
        '<path d="M318 548 L442 548 L488 690 L272 690Z" fill="url(#fcshade)" class="shd"/>'
        '<ellipse cx="380" cy="690" rx="108" ry="12" fill="#fff4dc" opacity=".85"/>'
        # plant in a pot on the right end of the sideboard
        f'<g class="plant">{_plant()}</g><path d="M1450 742 L1560 742 L1548 830 L1462 830Z" fill="url(#fcpot)"/>'
        '<rect x="1444" y="734" width="122" height="14" rx="4" fill="#4a3424"/>'
        '</svg>')

DUST = "".join(f'<i class="fcdust d{k}" style="left:{250 + (k * 97) % 330}px;top:{380 + (k * 53) % 380}px;'
               f'width:{2 + k % 3}px;height:{2 + k % 3}px;opacity:{.25 + (k % 4) * .12:.2f}"></i>' for k in range(18))


def _set(screen_inner, label):
    return (f'<div class="fcset"><i class="fcwall"></i><i class="fcstripe"></i><i class="fcglow"></i><i class="fcspill"></i>{DECO}<i class="fchalo"></i>'
            f'<div class="fcant"><i class="a1"></i><i class="a2"></i><b></b></div>'
            f'<div class="fctv"><i class="grain"></i><div class="fcbez"><div class="fcscr">{screen_inner}</div></div>'
            f'<div class="fcpanel"><b class="kn k1"><i></i></b><b class="kn k2"><i></i></b><i class="grille"></i><i class="led"></i></div>'
            f'<i class="fcrim"></i></div>'
            f'<div class="fccab"><i class="top"></i><i class="dr d1"></i><i class="dr d2"></i><b class="h1"></b><b class="h2"></b></div>'
            f'<i class="fctspill"></i>{DUST}</div>'
            f'<i class="fcdark"></i><i class="fcrvig"></i><div class="fclab">{E(label)}</div>')


# ------------------------------------------------------------------ ROOM: the CRT in the living room
def fc_room(ctx, t0, dur, clips, label="", label_at=.6, label_out=None, cam=(), cam0=(1.0, 0, 0), power=(), fill_at=None,
            fill_dur=1.1, xin=.5, xout=0.0, z=10):
    """the TV in a dim living room; clips = [(src, at, dur, media_start, gray)] play inside the screen one after another with a
    burst of static between them; cam0 = (scale, x, y) start camera, cam = [(at, dur, scale, x, y, ease)] camera moves;
    power = [("off"|"on", at)] CRT switch-off (picture collapses to a line and a dot, the room goes dark) / switch-on;
    label = grey caption under the TV (blurs in at label_at); fill_at = the camera pushes until the screen fills the frame
    (put an fc_full of the same clip at t0 + fill_at + .6 with media_start continuing, it dissolves over)"""
    vids = ""
    for k, c in enumerate(clips):
        src, at, d, ms = c[0], c[1], c[2], c[3] if len(c) > 3 else 0.0
        gray = len(c) > 4 and c[4]
        vids += _vid(ctx, src, t0 + at, d, ms, cls=f"fcsv{k}" + (" fcgray" if gray else ""))
    inner = (f'<div class="fcpic">{vids}<i class="fcscan"></i><i class="fcflash"></i></div><i class="fcnoise"></i><i class="fcdot"></i>'
             f'<i class="fcsvig"></i><i class="fcglare"></i>')
    eid = _root(ctx, f'<div class="fcroom">{_set(inner, label)}</div>', t0, dur, z)
    R = f"#{eid}"
    s0, x0, y0 = cam0
    js = f'tl.set("{R} .fcset",{{scale:{s0},x:{x0},y:{y0}}},{t0:.3f});'
    for at, d, s, x, y, *ease in cam:
        js += f'tl.to("{R} .fcset",{{scale:{s},x:{x},y:{y},duration:{d:.2f},ease:"{ease[0] if ease else "sine.inOut"}"}},{t0 + at:.3f});'
    # flicker of the screen light on the wall and the table, lamp breathing, dust drifting in the lamp light
    js += (f'tl.fromTo("{R} .fcspill,{R} .fctspill",{{opacity:.85}},{{opacity:"random(0.6,1)",duration:.09,ease:"none",repeat:{int(dur / .09)},'
           f'repeatRefresh:true}},{t0:.3f});'
           f'tl.fromTo("{R} .fcglow",{{opacity:.9}},{{opacity:1,duration:1.6,ease:"sine.inOut",yoyo:true,repeat:{int(dur / 1.6)}}},{t0:.3f});'
           f'tl.fromTo("{R} .fcdust",{{y:0,x:0}},{{y:"random(-90,-30)",x:"random(-30,30)",duration:{dur:.2f},ease:"none"}},{t0:.3f});'
           f'tl.fromTo("{R} .fcnoise",{{backgroundPosition:"0px 0px"}},{{backgroundPosition:"random(-300,300)px random(-300,300)px",duration:.05,'
           f'ease:"steps(1)",repeat:{int(dur / .05)},repeatRefresh:true}},{t0:.3f});'
           f'tl.fromTo("{R} .fcscan",{{y:0}},{{y:6,duration:.5,ease:"none",repeat:{int(dur / .5)}}},{t0:.3f});')
    for k, c in enumerate(clips):
        at = c[1]
        js += f'tl.set("{R} .fcsv{k}",{{opacity:1}},{t0 + at:.3f});'
        if k:
            js += (f'tl.set("{R} .fcnoise",{{opacity:.9}},{t0 + at - .07:.3f});'
                   f'tl.to("{R} .fcnoise",{{opacity:0,duration:.16,ease:"power1.in"}},{t0 + at - .06:.3f});'
                   f'tl.set("{R} .fcpic",{{y:-24}},{t0 + at - .03:.3f});'
                   f'tl.to("{R} .fcpic",{{y:0,duration:.14,ease:"power2.out"}},{t0 + at - .02:.3f});'
                   f'tl.set("{R} .fcsv{k - 1}",{{opacity:0}},{t0 + at:.3f});')
    for kind, at in power:
        a = t0 + at
        if kind == "off":
            js += (f'tl.to("{R} .fcflash",{{opacity:.9,duration:.08}},{a:.3f});'
                   f'tl.to("{R} .fcpic",{{scaleY:.008,duration:.13,ease:"power3.in"}},{a:.3f});'
                   f'tl.to("{R} .fcpic",{{scaleX:0,duration:.16,ease:"power3.in"}},{a + .13:.3f});'
                   f'tl.fromTo("{R} .fcdot",{{opacity:0,scale:1}},{{opacity:1,duration:.05}},{a + .2:.3f});'
                   f'tl.to("{R} .fcdot",{{opacity:0,scale:.15,duration:.9,ease:"power2.out"}},{a + .3:.3f});'
                   f'tl.to("{R} .fcspill,{R} .fctspill",{{autoAlpha:0,duration:.3}},{a + .1:.3f});'
                   f'tl.to("{R} .fcdark",{{opacity:.55,duration:.9,ease:"power2.out"}},{a + .1:.3f});')
        else:
            js += (f'tl.set("{R} .fcpic",{{scaleX:0,scaleY:.008}},{a - .01:.3f});'
                   f'tl.set("{R} .fcflash",{{opacity:.9}},{a - .01:.3f});'
                   f'tl.to("{R} .fcpic",{{scaleX:1,duration:.14,ease:"power3.out"}},{a:.3f});'
                   f'tl.to("{R} .fcpic",{{scaleY:1,duration:.22,ease:"power3.out"}},{a + .14:.3f});'
                   f'tl.to("{R} .fcflash",{{opacity:0,duration:.35}},{a + .2:.3f});'
                   f'tl.to("{R} .fcspill,{R} .fctspill",{{autoAlpha:1,duration:.3}},{a + .1:.3f});'
                   f'tl.to("{R} .fcdark",{{opacity:0,duration:.6}},{a:.3f});')
    if label:
        js += f'tl.fromTo("{R} .fclab",{{opacity:0,y:14,filter:"blur(10px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:1.0,ease:"power2.out"}},{t0 + label_at:.3f});'
        if label_out is not None:
            js += f'tl.to("{R} .fclab",{{opacity:0,filter:"blur(8px)",duration:.5}},{t0 + label_out:.3f});'
    if fill_at is not None:
        s, x, y = FILL
        js += (f'tl.to("{R} .fcset",{{scale:{s},x:{x},y:{y},duration:{fill_dur:.2f},ease:"power2.in"}},{t0 + fill_at:.3f});'
               f'tl.to("{R} .fclab",{{opacity:0,duration:.3}},{t0 + fill_at:.3f});'
               f'tl.to("{R} .fcrvig",{{opacity:0,duration:{fill_dur:.2f}}},{t0 + fill_at:.3f});')
    ctx.js.append(js)
    _fade(ctx, eid, t0, dur, xin, xout)
    return eid


# ------------------------------------------------------------------ FULL: full-frame graded footage
def fc_full(ctx, t0, dur, src, ms=0.0, push=(1.0, 1.08), drift=(0, 0), xin=.5, xout=0.0, z=10, origin="50% 50%"):
    """full-frame footage in the faded film grade (crushed blacks, heavy vignette, chromatic edges) with a slow push;
    xin = dissolve over the previous scene, xout = fade to black at the end"""
    v = _vid(ctx, src, t0, dur, ms, cls="fcfv", style=f"transform-origin:{origin}")
    eid = _root(ctx, f'<div class="fcfull">{v}<i class="fcca"></i><i class="fcfvig"></i></div>', t0, dur, z)
    ctx.js.append(f'tl.fromTo("#{eid} .fcfv",{{scale:{push[0]},x:0,y:0}},{{scale:{push[1]},x:{drift[0]},y:{drift[1]},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    _fade(ctx, eid, t0, dur, xin, xout)
    return eid


# ------------------------------------------------------------------ TITLE: thin year / name over the picture
def fc_title(ctx, t0, dur, text, kicker="", size=250, top=330, z=30, weight=200):
    """a big thin title (a year, a name) breathes in out of a blur with a small spaced kicker above it, drifts, fades"""
    eid = _root(ctx, f'<div class="fctitle" style="top:{top}px"><em>{E(kicker)}</em><b style="font-size:{size}px;font-weight:{weight}">{E(text)}</b></div>',
                t0, dur, z)
    ctx.js.append(f'tl.fromTo("#{eid} b",{{opacity:0,scale:1.08,filter:"blur(16px)"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:1.3,ease:"power2.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} em",{{opacity:0,y:12}},{{opacity:1,y:0,duration:.9,ease:"power2.out"}},{t0 + .25:.3f});'
                  f'tl.to("#{eid} .fctitle",{{y:-14,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.to("#{eid} b,#{eid} em",{{opacity:0,filter:"blur(10px)",duration:.6}},{t0 + dur - .6:.3f});')
    return eid


# ------------------------------------------------------------------ LOWER: small archive lower third
def fc_lower(ctx, t0, dur, title, sub="", z=30):
    """a small lower third: a thin rule draws, the title and a grey line of context slide in"""
    eid = _root(ctx, f'<div class="fclow"><i></i><b>{E(title)}</b><em>{E(sub)}</em></div>', t0, dur, z)
    ctx.js.append(f'tl.fromTo("#{eid} i",{{scaleX:0}},{{scaleX:1,duration:.6,ease:"power2.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} b",{{opacity:0,x:-18}},{{opacity:1,x:0,duration:.6,ease:"power2.out"}},{t0 + .15:.3f});'
                  f'tl.fromTo("#{eid} em",{{opacity:0,x:-18}},{{opacity:1,x:0,duration:.6,ease:"power2.out"}},{t0 + .3:.3f});'
                  f'tl.to("#{eid} .fclow",{{opacity:0,duration:.4}},{t0 + dur - .4:.3f});')
    return eid


# ------------------------------------------------------------------ SUBS: narration subtitles
def fc_subs(ctx, items, end, z=50):
    """small white sentence-case subtitles at the bottom; items = [(text, start, stop)] (from words.json)"""
    ps = "".join(f'<p class="s{k}">{E(t)}</p>' for k, (t, _, _) in enumerate(items))
    eid = _root(ctx, f'<div class="fcsubs">{ps}</div>', 0, end, z)
    js = ""
    for k, (_, a, b) in enumerate(items):
        js += (f'tl.fromTo("#{eid} .s{k}",{{opacity:0}},{{opacity:1,duration:.12}},{a:.3f});'
               f'tl.to("#{eid} .s{k}",{{opacity:0,duration:.12}},{b:.3f});')
    ctx.js.append(js)
    return eid


# ------------------------------------------------------------------ GRADE: grain, gate weave light, edges over everything
def fc_grade(ctx, t0, dur, z=40, fade_in=.6, fade_out=.6):
    """film grain, a soft light breathing, faint chromatic frame edges and the fade from / to black"""
    eid = _root(ctx, '<div class="fcgrade"><i class="gr"></i><i class="lift"></i><i class="ca"></i><i class="blk"></i></div>', t0, dur, z)
    js = (f'tl.fromTo("#{eid} .gr",{{x:0,y:0}},{{x:"random(-180,180)",y:"random(-180,180)",duration:.042,ease:"steps(1)",repeat:{int(dur / .042)},'
          f'repeatRefresh:true}},{t0:.3f});'
          f'tl.fromTo("#{eid} .lift",{{opacity:.5}},{{opacity:"random(0.35,0.7)",duration:.12,ease:"none",repeat:{int(dur / .12)},repeatRefresh:true}},{t0:.3f});')
    if fade_in:
        js += f'tl.fromTo("#{eid} .blk",{{opacity:1}},{{opacity:0,duration:{fade_in:.2f},ease:"sine.out"}},{t0:.3f});'
    else:
        js += f'tl.set("#{eid} .blk",{{opacity:0}},{t0:.3f});'
    if fade_out:
        js += f'tl.to("#{eid} .blk",{{opacity:1,duration:{fade_out:.2f},ease:"sine.in"}},{t0 + dur - fade_out:.3f});'
    ctx.js.append(js)
    return eid


TEMPLATES = [fc_room, fc_full, fc_title, fc_lower, fc_subs, fc_grade]

NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='256' height='256'><filter id='n'>"
         "<feTurbulence type='fractalNoise' baseFrequency='{f}' numOctaves='2' stitchTiles='stitch'/>"
         "<feColorMatrix values='.33 .33 .33 0 0 .33 .33 .33 0 0 .33 .33 .33 0 0 0 0 0 0 1'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")

OWN_CSS = r"""
.fcroom{position:absolute;inset:0;background:#030202;overflow:hidden}
.fcset{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:__SX__px __SY__px}
.fcwall{position:absolute;inset:-200px;background:radial-gradient(ellipse 900px 700px at 580px 640px,#3a2717 0%,#1c130c 45%,#0a0705 75%,#040302 100%)}
.fcstripe{position:absolute;inset:-200px;background:repeating-linear-gradient(90deg,rgba(255,220,180,.016) 0 3px,transparent 3px 58px);opacity:.9}
.fcglow{position:absolute;left:-220px;top:180px;width:1200px;height:1000px;background:radial-gradient(ellipse at 50% 45%,rgba(255,170,92,.42),rgba(255,140,60,.12) 38%,transparent 66%)}
.fcspill{position:absolute;left:330px;top:120px;width:1000px;height:820px;background:radial-gradient(ellipse at 50% 50%,rgba(130,175,255,.20),rgba(90,130,220,.07) 45%,transparent 68%)}
.fcdeco{position:absolute;left:0;top:0;width:1920px;height:1080px;filter:blur(1.4px)}
.fchalo{position:absolute;left:150px;top:470px;width:460px;height:320px;border-radius:50%;background:radial-gradient(ellipse at 50% 55%,rgba(255,214,150,.55),rgba(255,170,90,.18) 40%,transparent 70%)}
.fcdeco .pf{fill:#1d140d;stroke:#3b2a1c;stroke-width:6}
.fcdeco .shd{filter:drop-shadow(0 0 30px rgba(255,190,110,.6))}
.fcdeco .lf{fill:#0a0806;stroke:rgba(150,180,255,.10);stroke-width:2}
.fcant{position:absolute;left:870px;top:228px;width:60px;height:10px}
.fcant b{position:absolute;left:4px;top:-16px;width:52px;height:24px;border-radius:26px 26px 4px 4px;background:linear-gradient(#2c2622,#0e0c0a)}
.fcant i{position:absolute;left:29px;bottom:14px;width:3px;height:300px;background:linear-gradient(#9b938a,#3a352f);transform-origin:50% 100%;border-radius:2px}
.fcant .a1{transform:rotate(-30deg)}.fcant .a2{transform:rotate(24deg)}
.fctv{position:absolute;left:470px;top:230px;width:860px;height:600px;border-radius:28px;
 background:linear-gradient(180deg,rgba(255,220,180,.10),transparent 18%,transparent 80%,rgba(0,0,0,.45)),
  repeating-linear-gradient(92deg,rgba(0,0,0,.13) 0 2px,transparent 2px 9px,rgba(255,200,150,.04) 9px 11px,transparent 11px 23px),
  linear-gradient(90deg,#4a2f1b,#36210f 40%,#2a190c 75%,#3c2614);
 box-shadow:0 50px 90px rgba(0,0,0,.85),0 0 0 2px #1a0f07,inset 0 2px 0 rgba(255,210,160,.18),inset 0 -4px 10px rgba(0,0,0,.6)}
.fctv .grain{position:absolute;inset:0;border-radius:28px;background:radial-gradient(ellipse at 15% 60%,rgba(255,170,90,.16),transparent 55%)}
.fcrim{position:absolute;inset:0;border-radius:28px;box-shadow:inset 18px 0 30px -18px rgba(255,170,90,.35)}
.fcbez{position:absolute;left:40px;top:40px;width:640px;height:520px;border-radius:34px;padding:22px;
 background:linear-gradient(160deg,#2b2622,#15120f 40%,#0b0908);box-shadow:inset 0 0 0 2px #050403,inset 0 3px 8px rgba(255,255,255,.08),0 2px 0 rgba(255,220,180,.12)}
.fcscr{position:relative;width:596px;height:476px;border-radius:46px/52px;overflow:hidden;background:#06090b;
 box-shadow:0 0 0 3px #050404,0 0 40px rgba(140,190,255,.25)}
.fcpic{position:absolute;inset:0;transform-origin:50% 50%;background:#000}
.fcpic video{position:absolute;left:-4%;top:-4%;width:108%;height:108%;object-fit:cover;opacity:0;filter:saturate(1.2) contrast(1.12) brightness(1.08) blur(.6px)}
.fcpic video.fcgray{filter:grayscale(.85) contrast(1.25) brightness(.95) blur(.6px)}
.fcscan{position:absolute;left:0;right:0;top:-12px;bottom:-12px;background:repeating-linear-gradient(0deg,rgba(0,0,0,.32) 0 2px,transparent 2px 4px)}
.fcflash{position:absolute;inset:0;background:#eef6ff;opacity:0}
.fcnoise{position:absolute;inset:0;opacity:0;background-image:__NOISE2__;background-size:220px 220px;filter:contrast(2.2) brightness(1.2)}
.fcdot{position:absolute;left:50%;top:50%;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;opacity:0;
 background:radial-gradient(circle,#fff 0 25%,rgba(200,225,255,.6) 45%,transparent 70%)}
.fcsvig{position:absolute;inset:0;border-radius:46px/52px;box-shadow:inset 0 0 70px 26px rgba(0,0,0,.78),inset 4px 0 10px rgba(255,40,60,.25),inset -4px 0 10px rgba(40,200,255,.25);
 background:radial-gradient(ellipse at 50% 50%,transparent 55%,rgba(0,0,0,.45))}
.fcglare{position:absolute;inset:0;border-radius:46px/52px;background:linear-gradient(128deg,rgba(255,255,255,.20) 0%,rgba(255,255,255,.06) 22%,transparent 38%),
 radial-gradient(ellipse 60% 30% at 30% 10%,rgba(255,255,255,.12),transparent 70%)}
.fcpanel{position:absolute;left:706px;top:40px;width:116px;height:520px;border-radius:14px;background:linear-gradient(180deg,#1d1916,#0f0d0b);
 box-shadow:inset 0 0 0 2px #070605,inset 0 2px 4px rgba(255,255,255,.07)}
.fcpanel .kn{position:absolute;left:24px;width:68px;height:68px;border-radius:50%;
 background:radial-gradient(circle at 35% 30%,#d8d2c8,#8a8378 35%,#3a3631 70%,#141210);box-shadow:0 6px 12px rgba(0,0,0,.7)}
.fcpanel .kn i{position:absolute;left:31px;top:6px;width:6px;height:22px;border-radius:3px;background:#1a1714}
.fcpanel .k1{top:40px}.fcpanel .k2{top:140px}.fcpanel .k2 i{transform:rotate(60deg);transform-origin:3px 28px}
.fcpanel .grille{position:absolute;left:18px;right:18px;top:250px;height:200px;background:repeating-linear-gradient(0deg,#050404 0 5px,#2a241f 5px 8px);border-radius:6px}
.fcpanel .led{position:absolute;left:52px;top:478px;width:12px;height:12px;border-radius:50%;background:#ff3b2a;box-shadow:0 0 12px 3px rgba(255,60,40,.7)}
.fccab{position:absolute;left:230px;top:826px;width:1460px;height:320px;background:linear-gradient(180deg,#2e1f14,#1a110b 40%,#0d0805);
 box-shadow:0 -2px 0 rgba(255,200,150,.14)}
.fccab .top{position:absolute;left:-14px;right:-14px;top:-6px;height:22px;border-radius:4px;
 background:linear-gradient(90deg,rgba(255,180,100,.40),rgba(120,80,50,.15) 35%,rgba(110,140,200,.12) 50%,rgba(60,40,25,.2) 80%),linear-gradient(#523826,#2a1b10)}
.fccab .dr{position:absolute;top:44px;width:660px;height:200px;border-radius:6px;box-shadow:inset 0 0 0 2px rgba(0,0,0,.55),inset 0 2px 0 rgba(255,200,150,.07)}
.fccab .d1{left:40px}.fccab .d2{right:40px}
.fccab b{position:absolute;top:70px;width:70px;height:10px;border-radius:5px;background:linear-gradient(#a98a5c,#4d3a22)}
.fccab .h1{left:335px}.fccab .h2{right:335px}
.fctspill{position:absolute;left:470px;top:806px;width:860px;height:90px;background:radial-gradient(ellipse at 50% 30%,rgba(150,190,255,.22),transparent 70%)}
.fcdust{position:absolute;border-radius:50%;background:#ffd9a8;box-shadow:0 0 6px rgba(255,210,150,.8)}
.fclab{position:absolute;left:200px;right:200px;top:858px;text-align:center;font-family:'InterV';font-weight:700;font-size:50px;letter-spacing:.01em;
 color:#a9a7a3;text-shadow:0 4px 18px rgba(0,0,0,.9),0 0 2px rgba(0,0,0,.6);opacity:0}
.fcdark{position:absolute;inset:0;background:#000;opacity:0}
.fcrvig{position:absolute;inset:0;background:radial-gradient(ellipse 75% 75% at 46% 48%,transparent 40%,rgba(0,0,0,.55) 75%,rgba(0,0,0,.92))}
.fcfull{position:absolute;inset:0;background:#000;overflow:hidden}
.fcfv{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;filter:contrast(1.16) saturate(.8) brightness(.9) sepia(.1)}
.fcca{position:absolute;inset:0;box-shadow:inset 10px 0 22px -6px rgba(255,40,60,.22),inset -10px 0 22px -6px rgba(40,190,255,.22),inset 0 8px 20px -6px rgba(255,60,80,.12)}
.fcfvig{position:absolute;inset:0;background:radial-gradient(ellipse 80% 78% at 50% 48%,transparent 38%,rgba(0,0,0,.5) 72%,rgba(0,0,0,.93))}
.fctitle{position:absolute;left:0;right:0;text-align:center}
.fctitle em{display:block;font-style:normal;font-family:'InterV';font-weight:500;font-size:30px;letter-spacing:.55em;padding-left:.55em;color:#d9d4cb;
 text-transform:uppercase;text-shadow:0 2px 14px rgba(0,0,0,.9)}
.fctitle b{display:block;font-family:'InterV';line-height:1;letter-spacing:.06em;color:rgba(240,236,228,.9);
 text-shadow:0 6px 40px rgba(0,0,0,.75),0 0 30px rgba(255,255,255,.12)}
.fclow{position:absolute;left:120px;bottom:190px}
.fclow i{display:block;width:70px;height:3px;background:#e9e4da;transform-origin:0 50%;margin-bottom:16px}
.fclow b{display:block;font-family:'InterV';font-weight:600;font-size:36px;color:#f2eee8;text-shadow:0 2px 14px rgba(0,0,0,.9)}
.fclow em{display:block;margin-top:6px;font-style:normal;font-family:'InterV';font-weight:400;font-size:24px;color:#bdb8b0;text-shadow:0 2px 12px rgba(0,0,0,.9)}
.fcsubs{position:absolute;left:0;right:0;bottom:0;height:1080px;pointer-events:none}
.fcsubs p{position:absolute;left:330px;right:330px;bottom:64px;text-align:center;font-family:'InterV';font-weight:500;font-size:35px;line-height:1.3;
 color:#fbfaf7;opacity:0;text-shadow:0 2px 3px rgba(0,0,0,.85),0 0 16px rgba(0,0,0,.75)}
.fcgrade{position:absolute;inset:0;pointer-events:none;overflow:hidden}
.fcgrade .gr{position:absolute;left:-200px;top:-200px;width:2320px;height:1480px;opacity:.10;background-image:__NOISE1__;background-size:256px 256px}
.fcgrade .lift{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,rgba(255,236,210,.05),transparent 60%),rgba(16,18,22,.07)}
.fcgrade .ca{position:absolute;inset:0;box-shadow:inset 0 0 160px 40px rgba(0,0,0,.55)}
.fcgrade .blk{position:absolute;inset:0;background:#000;opacity:0}
"""


def _css():
    return (OWN_CSS.replace("__SX__", f"{SCX:.0f}").replace("__SY__", f"{SCY:.0f}")
            .replace("__NOISE1__", NOISE.replace("{f}", ".85")).replace("__NOISE2__", NOISE.replace("{f}", "1.6")))


THEME = {"accent": ACC, "hl_h": "100%", "faces": [("InterV", "Inter.ttf", "100 900")], "css": _css()}

STYLE = {
    "name": "Footy CRT",
    "niche": "Football / player stories / careers",
    "tagline": "Cinematic football documentary: the footage plays on a retro CRT in a dim living room, then fills the frame.",
    "description": "Player stories told like a late-night football documentary: the clip plays inside a wood-cabinet CRT television "
                   "in a dim living room (warm lamp, plant, rabbit-ear antenna, static between channels), the camera pushes slowly into "
                   "the set until the screen fills the frame and dissolves into full-frame footage. Faded film grade with crushed blacks, "
                   "heavy vignette, grain and chromatic edges; thin year titles over stadiums, small lower thirds, a grey caption under the "
                   "TV, the TV switching off on a rejection beat, and small white subtitles carrying the narration.",
    "templates": ["CRT room (push, fill, flips, power off/on)", "Full-frame film grade", "Thin year title", "Lower third", "Subtitles",
                  "Grain + fade"],
    "formats": ["long", "short"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    "shot_len": "2-5",
    "planner": """STYLE: FOOTY CRT (football player stories, cinematic doc)
- Build as a timed scene list on the voice (words.json). Alternate fc_room (clip on the TV in the room, camera push, caption under
  the TV: club / fee / competition) and fc_full (full-frame, dissolve .4-.6 s). Every ~3rd room scene ends with fill_at -> fc_full of
  the SAME clip continuing (screen fills the frame). Rejection / ending beats: power=[("off", at)] on the TV, then ("on", at).
- fc_title for years / places over a stadium ("2016" kicker "LONDON"); fc_lower for awards / transfers on full-frame footage.
- fc_subs for the whole narration (script spelling, phrases of <= 12 words); fc_grade over everything (grain, fade in/out).
- Footage: the exact club / kit named on each line (Reading shirt for Reading, Bayern red for Bayern...), no presenters, crop bugs.
""",
}


def demo(hf):
    """short reel: room with two clips + a flip + power off/on, fill into full frame, year title, lower third, subtitles"""
    import glob
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf, exist_ok=True)
    ctx = M.Ctx(hf, theme=ID)
    root = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    cl = sorted(glob.glob(os.path.join(root, "projects", "olise", "s2", "clips", "c*.mp4")))
    if len(cl) < 3:
        fc_room(ctx, 0, 4, [], label="Footy CRT"); open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 4)); return
    fc_full(ctx, 0, 2.6, cl[0], xin=0); fc_title(ctx, .2, 2.2, "2016", "London")
    fc_room(ctx, 2.4, 4.6, [(cl[1], 0, 1.6), (cl[2], 1.6, 3.0)], label="Footy CRT", label_at=.8, cam=[(0, 4.6, 1.2, 40, 10)],
            power=[("off", 3.6)])
    fc_grade(ctx, 0, 7.0)
    fc_subs(ctx, [("The footage plays on the TV in the room.", .3, 2.3), ("Then the TV switches off.", 5.8, 6.8)], 7.0)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, 7.0))
