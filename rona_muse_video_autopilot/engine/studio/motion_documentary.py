# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""DOCUMENTARY theme ("documentary"): cinematic resource / history documentaries.
Built from the user's reference (breakdown in research/documentary/BREAKDOWN.md): full-frame warm footage, slow pushes, sparse elegant
graphics - serif titles, gold counters, violet glow orbs, gold map circles, polaroids, card carousels, quotes that type in.

Templates  T(ctx, t0, dur, **params):
  callout_label  white label + curved leader line to a point on the footage (overlay "callout")
  orb_labels     one or two violet glow orbs with orange caps words, dotted link between them
  map_circle     map image, gold circle draws round a point, serif location types in bottom-left
  gold_counter   footage blurred + dimmed, gold glowing number counts up at the centre and grows
  stat_type      white number counts up, unit types letter by letter beside it (overlay "stat_type")
  polaroid       archive photo with white border, tilted, over a blurred dim copy
  card_carousel  dark radial stage, three rounded cards slide, the centre one grows
  name_lower     small-caps serif name + tracked role, lower-left (overlay "name")
  top_tag        tiny black pill, tracked caps, top-centre (overlay "toptag")
  quote_type     centred quote types word by word at the lower third (overlay "quote")
  serif_title    big serif caps top-left + small year (overlay "stitle")
  year_scrub     thin timeline, years slide past a dot to the target, vignette
  cash_bar       bar grows while the value counts, red -> amber -> green, label pill
  article_card   serif headline + paragraph with a gold rule, over dimmed footage
python -m studio.motion_documentary -> projects/_motion_demo/documentary/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random

W, H = 1920, 1080
GOLD, ORANGE, VIOLET = "#E9B44C", "#FF9D2E", "#6B2BD9"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return p.lower().endswith((".mp4", ".mov", ".webm"))


def _bgf(ctx, bg, t0, dur, flt="", push=1.06):
    b = ctx.bg(bg, t0, dur, move="none")
    if flt:
        ctx.js.append(f'tl.set("#{b}",{{filter:"{flt}"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return b


def _count(sel, value, t, d, prefix="", suffix="", start=0):
    s = str(value).replace(",", ""); dec = len(s.split(".")[1]) if "." in s else 0
    return (f'(function(){{const e=document.querySelector("{sel}");const o={{v:{start}}};tl.to(o,{{v:{s},duration:{d},ease:"power2.out",'
            f'onUpdate:function(){{e.textContent="{prefix}"+o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}})+"{suffix}";}}}},{t:.3f});}})();')


# ================================================================================================ ON FOOTAGE
def callout_label(ctx, t0, dur, text, x=960, y=420, lx=None, ly=None):
    """white label with a curved leader line from (x, y) on the footage to the label at (lx, ly)"""
    M = _m()
    lx = lx if lx is not None else min(x + 260, 1600); ly = ly if ly is not None else max(y - 200, 120)
    path = f"M{x},{y} C{x + 40},{(y + ly) / 2} {lx - 120},{ly + 10} {lx - 8},{ly}"
    eid = ctx.clip(f'<svg class="dosvg" viewBox="0 0 {W} {H}"><path class="docl" d="{path}"/><circle class="docd" cx="{x}" cy="{y}" r="7"/></svg>'
                   f'<div class="docal" style="left:{lx}px;top:{ly - 26}px">{M.esc(text)}</div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .docd",{{scale:0,transformOrigin:"50% 50%"}},{{scale:1,duration:0.3,ease:"back.out(3)"}},{t0 + 0.2:.3f});'
                  f'(function(){{const p=document.querySelector("#{eid} .docl");const L=p.getTotalLength();'
                  f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:0.6,ease:"power2.out"}},{t0 + 0.3:.3f});}})();'
                  f'tl.fromTo("#{eid} .docal",{{opacity:0,x:-12}},{{opacity:1,x:0,duration:0.4,ease:"power2.out"}},{t0 + 0.8:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def orb_labels(ctx, t0, dur, left, right=None, y=540):
    """violet glow orb(s) with orange caps word(s); the second appears after a dotted link draws"""
    M = _m()
    xs = [560, 1360] if right else [960]
    words = [left] + ([right] if right else [])
    orbs = "".join(f'<div class="doorb o{k}" style="left:{x - 230}px;top:{y - 230}px"><span>{M.esc(w.upper())}</span></div>' for k, (x, w) in enumerate(zip(xs, words)))
    link = f'<i class="dolink" style="left:{xs[0] + 150}px;top:{y}px;width:{xs[1] - xs[0] - 300}px"></i>' if right else ""
    eid = ctx.clip(orbs + link, t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .o0",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.8,ease:"power2.out"}},{t0 + 0.1:.3f});')
    if right:
        ctx.js.append(f'tl.fromTo("#{eid} .dolink",{{scaleX:0}},{{scaleX:1,duration:0.6,ease:"power2.inOut"}},{t0 + 1.0:.3f});'
                      f'tl.fromTo("#{eid} .o1",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.8,ease:"power2.out"}},{t0 + 1.5:.3f});')
    for k in range(len(words)):                       # gentle breathing, each orb after its own entrance
        a = t0 + (0.9 if k == 0 else 2.3)
        ctx.js.append(f'tl.to("#{eid} .o{k}",{{scale:1.05,duration:1.4,repeat:{max(int((t0 + dur - a) / 1.4) - 1, 1)},yoyo:true,ease:"sine.inOut"}},{a:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


def map_circle(ctx, t0, dur, map_img, x, y, r, place):
    """map pushes slowly; a gold circle draws round (x, y); the serif place name types in bottom-left"""
    M = _m()
    rel = ctx.media(map_img)
    letters = "".join(f'<span class="dol">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in place)
    eid = ctx.clip(f'<div class="domap" style="transform-origin:{x}px {y}px"><img src="{rel}"/>'
                   f'<svg class="dosvg" viewBox="0 0 {W} {H}"><circle class="docir" cx="{x}" cy="{y}" r="{r}"/></svg></div>'
                   f'<div class="doplace">{letters}</div><div class="dovig"></div>', t0, dur, 11)
    ctx.js.append(f'tl.fromTo("#{eid} .domap",{{scale:1}},{{scale:1.12,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'(function(){{const p=document.querySelector("#{eid} .docir");const L=2*Math.PI*{r};'
                  f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:1.0,ease:"power2.inOut"}},{t0 + 0.5:.3f});}})();'
                  f'tl.fromTo("#{eid} .dol",{{opacity:0}},{{opacity:1,duration:0.04,stagger:{min(0.06, max(0.0, dur - 2.2) / max(len(place), 1)):.3f}}},'
                  f'{min(t0 + 1.4, t0 + max(dur * 0.4, 0.3)):.3f});')   # (Muse autopilot: the whole place name up before the exit, as stat_type)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


def gold_counter(ctx, t0, dur, bg, value, prefix="$", suffix=""):
    """footage blurred + dimmed; gold glowing number counts up from 0 and grows"""
    M = _m()
    _bgf(ctx, bg, t0, dur, "blur(6px) brightness(.45) saturate(.8)")
    eid = ctx.clip(f'<div class="dogold">{M.esc(prefix)}0{M.esc(suffix)}</div>', t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} .dogold",{{scale:0.45,opacity:0}},{{scale:1,opacity:1,duration:{min(2.4, dur - 1):.2f},ease:"power2.out"}},{t0 + 0.2:.3f});'
                  + _count(f"#{eid} .dogold", value, t0 + 0.2, min(2.4, dur - 1), prefix, suffix))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def stat_type(ctx, t0, dur, bg, value, unit="", start=None):
    """footage blurred; white number counts up, then the unit types letter by letter beside it"""
    M = _m()
    if bg:
        _bgf(ctx, bg, t0, dur, "blur(8px) brightness(.7)")
    v = float(str(value).replace(",", "")); st = start if start is not None else v * 0.9999 if v > 1000 else 0
    letters = "".join(f'<span class="dol">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in unit)
    eid = ctx.clip(f'<div class="dostat"><b>0</b><i>{letters}</i></div>', t0, dur, 13)
    # (Muse autopilot, 2026-12-16, V0004 review: "264 battal" - the unit typed 0.07 s a letter from 1.2 s in, so a short shot cut
    # it before its last letters; now the count and the typing fit inside the time on screen, the whole unit up 0.8 s before the exit)
    cnt = min(1.0, max(0.4, dur * 0.35)); a = t0 + 0.1 + cnt + 0.1
    stg = min(0.07, max(0.0, (t0 + dur - 0.8 - a)) / max(len(unit), 1))
    ctx.js.append(f'tl.fromTo("#{eid} .dostat",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:0.6}},{t0 + 0.1:.3f});'
                  + _count(f"#{eid} .dostat b", value, t0 + 0.1, cnt, start=st) +
                  f'tl.fromTo("#{eid} .dostat .dol",{{opacity:0}},{{opacity:1,duration:0.03,stagger:{stg:.3f}}},{a:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def polaroid(ctx, t0, dur, img, rot=None):
    """archive photo with a white border, tilted, floating over a blurred dark copy"""
    M = _m()
    r = rot if rot is not None else random.Random(img).choice([-7, -5, 5, 7])
    _bgf(ctx, img, t0, dur, "blur(16px) brightness(.35)", push=1.1)
    eid = ctx.clip(f'<div class="dopol" style="transform:rotate({r}deg)"><img src="{ctx.media(img)}"/></div>', t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} .dopol",{{y:80,opacity:0,rotation:{r * 2}}},{{y:0,opacity:1,rotation:{r},duration:0.8,ease:"power3.out"}},{t0 + 0.1:.3f});'
                  f'tl.to("#{eid} .dopol",{{scale:1.06,duration:{dur - 0.9:.2f},ease:"none"}},{t0 + 0.9:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def card_carousel(ctx, t0, dur, imgs):
    """dark radial stage; rounded portrait cards slide left one step at a time, the centre card grows"""
    M = _m()
    ctx.clip('<div class="dostage"></div>', t0, dur, 10)
    n = len(imgs); gap = 330
    cards = "".join(f'<div class="docard c{k}" style="left:{960 - 140 + k * gap}px"><img src="{ctx.media(im)}"/></div>' for k, im in enumerate(imgs))
    eid = ctx.clip(f'<div class="dotrack">{cards}</div>', t0, dur, 12)
    steps = max(n - 1, 1); per = (dur - 0.8) / steps
    ctx.js.append(f'tl.fromTo("#{eid} .docard",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.5,stagger:0.1}},{t0:.3f});')
    for k in range(n):
        ctx.js.append(f'tl.set("#{eid} .c{k}",{{scale:{1.25 if k == 0 else 0.85}}},{t0:.3f});')
    for s in range(1, n):
        a = t0 + 0.4 + s * per - 0.5
        ctx.js.append(f'tl.to("#{eid} .dotrack",{{x:{-s * gap},duration:0.6,ease:"power3.inOut"}},{a:.3f});'
                      f'tl.to("#{eid} .c{s - 1}",{{scale:0.85,filter:"brightness(.6)",duration:0.6}},{a:.3f});'
                      f'tl.to("#{eid} .c{s}",{{scale:1.25,filter:"brightness(1)",duration:0.6}},{a:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def name_lower(ctx, t0, dur, name, role=""):
    """small-caps serif name + tracked role, lower-left"""
    M = _m()
    eid = ctx.clip(f'<div class="doname"><b>{M.esc(name)}</b><i>{M.esc(role.upper())}</i></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .doname b",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.5}},{t0 + 0.2:.3f});'
                  f'tl.fromTo("#{eid} .doname i",{{opacity:0}},{{opacity:1,duration:0.5}},{t0 + 0.5:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def top_tag(ctx, t0, dur, text):
    """tiny black pill with tracked white caps, top-centre"""
    M = _m()
    eid = ctx.clip(f'<div class="dotop">{M.esc(text.upper())}</div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .dotop",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def quote_type(ctx, t0, dur, text):
    """centred quote types word by word at the lower third"""
    M = _m()
    words = text.split()
    eid = ctx.clip('<div class="doq">' + " ".join(f'<span class="dow">{M.esc(w)}</span>' for w in words) + '</div>', t0, dur, 15)
    per = min(0.22, (dur * 0.55) / max(len(words), 1))
    ctx.js.append(f'tl.fromTo("#{eid} .dow",{{opacity:0}},{{opacity:1,duration:0.15,stagger:{per:.3f}}},{t0 + 0.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def serif_title(ctx, t0, dur, title, sub=""):
    """big serif caps top-left with a small line under it"""
    M = _m()
    eid = ctx.clip(f'<div class="dost"><b>{M.esc(title.upper())}</b><i>{M.esc(sub)}</i></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .dost b",{{opacity:0,letterSpacing:"0.12em",filter:"blur(8px)"}},{{opacity:1,letterSpacing:"0.02em",filter:"blur(0px)",duration:1.0,ease:"power2.out"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .dost i",{{opacity:0}},{{opacity:1,duration:0.6}},{t0 + 0.7:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


def year_scrub(ctx, t0, dur, bg, start_year, end_year):
    """heavy vignette; a thin timeline, years slide past a centre dot from start_year to end_year"""
    M = _m()
    _bgf(ctx, bg, t0, dur, "brightness(.55) saturate(.7)")
    start_year, end_year = int(start_year), int(end_year)
    span = abs(end_year - start_year)
    k = 1  # years per label: one label a year made 14,000 elements for a 12,000 BC scrub
    for k in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000):
        if span / k <= 40:
            break
    lo, hi = min(start_year, end_year) - 3 * k, max(start_year, end_year) + 3 * k; step = 260 / k
    ys = sorted(set(range(lo - lo % k, hi + 1, k)) | {start_year, end_year})
    ys = [y for y in ys if y in (start_year, end_year) or min(abs(y - start_year), abs(y - end_year)) >= k * 0.6]
    yc = lambda y: f"y{y}".replace("-", "m")
    years = "".join(f'<b class="doy {yc(y)}" style="left:{(y - lo) * step:.0f}px">{y}</b>' for y in ys)
    x_of = lambda y: round(960 - (y - lo) * step)
    eid = ctx.clip(f'<div class="dovig2"></div><i class="doline"></i><i class="dodot"></i><div class="doyears" style="transform:translateX({x_of(start_year)}px)">{years}</div>', t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} .doline",{{scaleX:0}},{{scaleX:1,duration:0.6}},{t0 + 0.1:.3f});'
                  f'tl.to("#{eid} .doyears",{{x:{x_of(end_year)},duration:{max(dur - 2.0, 1.2):.2f},ease:"power2.inOut"}},{t0 + 0.6:.3f});'
                  f'tl.to("#{eid} .{yc(end_year)}",{{color:"#fff",scale:1.25,duration:0.4}},{t0 + max(dur - 1.4, 1.8):.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def cash_bar(ctx, t0, dur, bg, value, label, prefix="$", suffix="M"):
    """a bar grows while the value counts; colour red -> amber -> green; white label pill under it"""
    M = _m()
    _bgf(ctx, bg, t0, dur, "blur(4px) brightness(.75)")
    eid = ctx.clip(f'<div class="docb"><i class="docbar"></i><b>{M.esc(prefix)}0{M.esc(suffix)}</b></div><div class="docbl">{M.esc(label.upper())}</div>', t0, dur, 13)
    d = min(2.6, dur - 1.0)
    ctx.js.append(f'tl.fromTo("#{eid} .docbl",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .docbar",{{scaleY:0.05,backgroundColor:"#C8462B"}},{{scaleY:1,backgroundColor:"#3FAE4A",duration:{d:.2f},ease:"power2.out"}},{t0 + 0.4:.3f});'
                  + _count(f"#{eid} .docb b", value, t0 + 0.4, d, prefix, suffix))
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.35)


def article_card(ctx, t0, dur, bg, headline, body=""):
    """dimmed footage; serif headline, then a paragraph with a gold left rule"""
    M = _m()
    _bgf(ctx, bg, t0, dur, "brightness(.42) saturate(.75)")
    eid = ctx.clip(f'<div class="doart"><h1>{M.esc(headline)}</h1><p>{M.esc(body)}</p></div>', t0, dur, 13)
    ctx.js.append(f'tl.fromTo("#{eid} h1",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.7,ease:"power2.out"}},{t0 + 0.3:.3f});'
                  f'tl.fromTo("#{eid} p",{{opacity:0,clipPath:"inset(0 0 100% 0)"}},{{opacity:1,clipPath:"inset(0 0 0% 0)",duration:0.9,ease:"power2.out"}},{t0 + 1.0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.4)


CSS = """
html,body{font-family:'InterV',sans-serif}
.dosvg{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}
.docl{fill:none;stroke:#fff;stroke-width:2.5;filter:drop-shadow(0 2px 4px rgba(0,0,0,.6))}.docd{fill:#fff}
.docal{position:absolute;background:#F7F4EE;color:#1D1A16;font-family:'InterV';font-weight:700;font-size:26px;padding:12px 26px;border-radius:6px;
  box-shadow:0 10px 30px rgba(0,0,0,.35);white-space:nowrap}
.doorb{position:absolute;width:460px;height:460px;border-radius:50%;
  background:radial-gradient(circle at 50% 50%,rgba(107,43,217,.95) 0%,rgba(80,20,170,.75) 35%,rgba(40,10,90,.35) 62%,transparent 72%);
  display:flex;align-items:center;justify-content:center;filter:blur(.3px)}
.doorb span{font-family:'InterV';font-weight:800;font-size:40px;color:__O__;letter-spacing:.02em;text-shadow:0 0 18px rgba(255,157,46,.6)}
.dolink{position:absolute;height:0;border-top:4px dotted rgba(255,255,255,.75);transform-origin:0 50%}
.domap{position:absolute;inset:0}.domap img{width:1920px;height:1080px;object-fit:cover}
.docir{fill:none;stroke:__A__;stroke-width:7;filter:drop-shadow(0 0 10px rgba(233,180,76,.7))}
.doplace{position:absolute;left:70px;bottom:60px;font-family:'DMSerif';font-size:56px;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.8)}
.dovig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 50%,rgba(0,0,0,.55) 100%)}
.dogold{position:absolute;left:0;top:430px;width:1920px;text-align:center;font-family:'DMSerif';font-size:170px;color:__A__;
  text-shadow:0 0 30px rgba(255,170,40,.75),0 0 80px rgba(255,140,20,.45);transform-origin:50% 50%}
.dostat{position:absolute;left:0;top:440px;width:1920px;display:flex;justify-content:center;align-items:baseline;gap:22px}
.dostat b{font-family:'InterV';font-weight:900;font-size:150px;color:#fff;text-shadow:0 8px 40px rgba(0,0,0,.6)}
.dostat i{font-style:normal;font-family:'InterV';font-weight:700;font-size:58px;color:#fff;text-shadow:0 4px 20px rgba(0,0,0,.6)}
.dopol{position:absolute;left:560px;top:250px;width:800px;height:560px;background:#F4F1EA;padding:24px 24px 70px;box-shadow:0 40px 90px rgba(0,0,0,.65)}
.dopol img{width:100%;height:100%;object-fit:cover;filter:sepia(.25) contrast(1.05)}
.dostage{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,#2A2A2C 0%,#121213 55%,#060607 100%)}
.dotrack{position:absolute;left:0;top:0;width:1920px;height:1080px}
.docard{position:absolute;top:340px;width:280px;height:400px;border-radius:18px;overflow:hidden;box-shadow:0 30px 70px rgba(0,0,0,.7)}
.docard img{width:100%;height:100%;object-fit:cover}
.doname{position:absolute;left:70px;bottom:80px;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.8)}
.doname b{display:block;font-family:'DMSerif';font-weight:400;font-size:44px;font-variant:small-caps;letter-spacing:.02em}
.doname i{display:block;font-style:normal;font-family:'InterV';font-weight:600;font-size:18px;letter-spacing:.28em;opacity:.85;margin-top:4px}
.dotop{position:absolute;left:50%;top:44px;transform:translateX(-50%);background:rgba(10,10,10,.85);color:#fff;font-family:'InterV';font-weight:800;
  font-size:22px;letter-spacing:.2em;padding:10px 22px;border-radius:4px;white-space:nowrap}
.doq{position:absolute;left:260px;width:1400px;top:780px;text-align:center;font-family:'InterV';font-weight:700;font-size:46px;line-height:1.3;color:#fff;
  text-shadow:0 4px 18px rgba(0,0,0,.85)}
.dost{position:absolute;left:70px;top:60px;color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.7),0 6px 30px rgba(0,0,0,.6)}
.dost b{display:block;font-family:'DMSerif';font-weight:400;font-size:84px;line-height:1}.dost i{display:block;font-style:normal;font-family:'DMSerif';font-size:28px;opacity:.85;margin-top:8px}
.dovig2{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 25%,rgba(0,0,0,.85) 85%)}
.doline{position:absolute;left:260px;top:540px;width:1400px;height:2px;background:rgba(255,255,255,.55)}
.dodot{position:absolute;left:952px;top:532px;width:16px;height:16px;border-radius:50%;background:#fff;box-shadow:0 0 14px #fff}
.doyears{position:absolute;left:0;top:568px}.doy{position:absolute;width:200px;margin-left:-100px;text-align:center;font-family:'InterV';font-weight:800;font-size:44px;color:rgba(255,255,255,.4)}
.docb{position:absolute;left:860px;top:220px;width:200px;height:560px}
.docbar{position:absolute;left:0;bottom:0;width:200px;height:560px;transform-origin:50% 100%;opacity:.88}
.docb b{position:absolute;left:-100px;width:400px;bottom:-70px;text-align:center;font-family:'InterV';font-weight:800;font-size:54px;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.6)}
.docbl{position:absolute;left:50%;top:880px;transform:translateX(-50%);background:#fff;color:#111;font-family:'InterV';font-weight:800;font-size:26px;
  letter-spacing:.12em;padding:8px 22px;border-radius:6px}
.doart{position:absolute;left:90px;top:300px;width:900px;color:#fff}
.doart h1{font-family:'DMSerif';font-weight:400;font-size:76px;line-height:1.05;margin-bottom:26px}
.doart p{font-family:'DMSerif';font-size:30px;line-height:1.45;opacity:.92;border-left:5px solid __A__;padding-left:24px}
""".replace("__O__", ORANGE)

THEME = {"accent": GOLD, "hl_h": "100%", "faces": [("DMSerif", "DMSerifDisplay-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")], "css": CSS}


def demo():
    """python -m studio.motion_documentary -> projects/_motion_demo/documentary/hf"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "documentary", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="documentary")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    t = 0.0

    def foot(src, d):
        nonlocal t
        b = ctx.bg(S(src), t, d, move="none"); ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:1.06,duration:{d}}},{t:.3f});'); return t
    a = foot("o_dunes.mp4", 4.5); serif_title(ctx, a, 4.5, "Pure hydrogen under", "Australia"); t += 4.5
    a = foot("o_pumpjacks.mp4", 4.5); callout_label(ctx, a, 4.5, "The first oil well", 760, 560, 1180, 300); t += 4.5
    a = foot("o_refnight.mp4", 5.0); orb_labels(ctx, a, 5.0, "Fuel import", "Refinery"); t += 5.0
    map_circle(ctx, t, 5.5, S("map_au.jpg"), 1506, 761, 120, "Roma, Queensland"); t += 5.5
    gold_counter(ctx, t, 4.5, S("o_plain.mp4"), 3200000000); t += 4.5
    stat_type(ctx, t, 4.5, S("o_mine.mp4"), "70,000,000", "Tons a Year"); t += 4.5
    polaroid(ctx, t, 4.5, S("st_o_pumpjacks.jpg")); t += 4.5
    card_carousel(ctx, t, 5.0, [S(f) for f in ("st_o_refinery.jpg", "st_o_platform.jpg", "st_o_port.jpg", "st_o_mine.jpg")]); t += 5.0
    a = foot("o_pump.mp4", 4.5); name_lower(ctx, a, 4.5, "Neil McDonald", "Managing director"); top_tag(ctx, a, 4.5, "The fuel problem"); t += 4.5
    a = foot("o_platform.mp4", 5.0); quote_type(ctx, a, 5.0, "“Flow testing is the moment of truth for any discovery.”"); t += 5.0
    year_scrub(ctx, t, 5.0, S("o_refinery.mp4"), 2026, 2018); t += 5.0
    cash_bar(ctx, t, 4.5, S("o_port.mp4"), 11.0, "Cash on hand"); t += 4.5
    article_card(ctx, t, 5.5, S("o_chimney.mp4"), "Australia down to two working refineries",
                 "The country now imports most of its diesel and jet fuel, leaving only weeks of supply in reserve."); t += 5.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[documentary] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
