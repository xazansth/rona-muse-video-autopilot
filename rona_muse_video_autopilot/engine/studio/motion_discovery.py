# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""DISCOVERY theme ("discovery"): investigative deep dives on industry, energy, resources and infrastructure.
Built from the user's reference (breakdown in research/discovery/BREAKDOWN.md): footage-first, ~4 s clean cuts, numbers that
roll like an odometer on the footage, one-word chapter cards with a yellow rule, dark grid "evidence panels" with yellow caption
pills, subject tags and karaoke statements. Our own look: Anton + Inter, safety yellow on near-black.

Templates  T(ctx, t0, dur, **params):
  count_roll      big number lower-left, digits roll in like an odometer, unit pill slides up, slice-glitch exit (overlay "count")
  chapter_word    footage dims, yellow rule grows, one huge word + a one-line sentence (full-frame beat)
  evidence_panel  dark grid stage, kicker, footage cards swap left/right with a yellow caption pill each
  twin_panel      two footage cards side by side, a pill under each
  split_panel     title bar + two cards with a yellow divider + label bars, over darkened footage
  subject_tag     black box + yellow bar + condensed caps, top-left (overlay "subject")
  karaoke         wide-tracked caps statement, spoken word turns yellow (overlay "say")
  bar_chart       grid stage, bars grow and count, labels
  region_map      map image pushes in, a zone pulses, a subject tag names it
python -m studio.motion_discovery -> projects/_motion_demo/discovery/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random

W, H = 1920, 1080
YEL, INK = "#FFE01A", "#0B0B0C"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return p.lower().endswith((".mp4", ".mov", ".webm"))


def _media_el(ctx, src, t0, dur, box, track=11, eid=None):
    """a footage card: video or still filling the box (css string)"""
    eid = eid or ctx.uid("dc"); rel = ctx.media(src)
    if _vid(src):
        ctx.els.append(f'<video id="{eid}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                       f'data-media-start="0.3" data-volume="0" muted playsinline src="{rel}" style="{box};object-fit:cover"></video>')
    else:
        ctx.els.append(f'<div id="{eid}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" style="{box};overflow:hidden">'
                       f'<img src="{rel}" style="width:100%;height:100%;object-fit:cover"/></div>')
    return eid


def _bgdim(ctx, bg, t0, dur, to=0.38, grey=0.6):
    b = ctx.bg(bg, t0, dur)
    ctx.js.append(f'tl.fromTo("#{b}",{{filter:"brightness(1) grayscale(0)"}},{{filter:"brightness({to}) grayscale({grey})",duration:0.35,ease:"power2.out"}},{t0:.3f});')
    return b


def _stage(ctx, t0, dur):
    return ctx.clip('<div class="dgrid"></div>', t0, dur, 10)


# ================================================================================================ ON FOOTAGE
def count_roll(ctx, t0, dur, value, unit="", x=96, y=600):
    """odometer number lower-left; unit pill slides up; vertical slice-glitch exit"""
    M = _m(); rnd = random.Random(hash(str(value)) & 0xffff)
    cols = []
    for ch in str(value):
        if ch.isdigit():
            seq = [str(rnd.randint(0, 9)) for _ in range(7)] + [ch]
            cols.append(f'<span class="dcc dd"><span class="dcs">{"".join(f"<b>{d}</b>" for d in seq)}</span></span>')
        else:
            cols.append(f'<span class="dcc ds"><b>{M.esc(ch)}</b></span>')
    pill = f'<div class="dcu">{M.esc(unit.upper())}</div>' if unit else ""
    eid = ctx.clip(f'<div class="dcnt" style="left:{x}px;top:{y}px"><div class="dcn">{"".join(cols)}</div>{pill}</div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .dcn",{{opacity:0}},{{opacity:1,duration:0.08}},{t0:.3f});')
    n = 0
    for k, ch in enumerate(str(value)):
        if ch.isdigit():
            ctx.js.append(f'tl.fromTo("#{eid} .dcc:nth-child({k + 1}) .dcs",{{y:0}},{{y:-1372,duration:{0.45 + n * 0.07:.2f},ease:"power3.out"}},{t0:.3f});')
            n += 1
    ctx.js.append(f'tl.fromTo("#{eid} .dcu",{{clipPath:"inset(100% 0 0 0)",y:14}},{{clipPath:"inset(0% 0 0 0)",y:0,duration:0.3,ease:"power3.out"}},{t0 + 0.55:.3f});')
    te = t0 + dur - 0.3
    for k in range(len(str(value))):
        ctx.js.append(f'tl.to("#{eid} .dcc:nth-child({k + 1})",{{y:{rnd.choice([-1, 1]) * rnd.randint(40, 120)},opacity:0,duration:0.18,ease:"power2.in"}},{te + rnd.uniform(0, 0.1):.3f});')
    ctx.js.append(f'tl.to("#{eid} .dcu",{{opacity:0,duration:0.15}},{te:.3f});')


def subject_tag(ctx, t0, dur, text, x=40, y=40):
    """black box, thick yellow bar, white condensed caps; wipes in from the bar"""
    M = _m()
    eid = ctx.clip(f'<div class="dtag" style="left:{x}px;top:{y}px"><i></i><span>{M.esc(text.upper())}</span></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .dtag",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.35,ease:"power3.out"}},{t0 + 0.25:.3f});'
                  f'tl.fromTo("#{eid} .dtag span",{{x:-24,opacity:0}},{{x:0,opacity:1,duration:0.35,ease:"power3.out"}},{t0 + 0.35:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def karaoke(ctx, t0, dur, text, times=None, y=930):
    """wide-tracked caps statement bottom-centre; each word turns yellow when it is spoken (times = absolute word starts)"""
    M = _m()
    words = text.upper().split()
    eid = ctx.clip('<div class="dkar" style="top:%dpx">%s</div>' % (y, " ".join(f'<span class="dkw">{M.esc(w)}</span>' for w in words)), t0, dur, 15)
    # (Rona Muse patch, 2026-12-11) the statement IS the spoken words, drawn where the subtitles sit: the fourth Muse test showed
    # both on top of each other ("HIS FIRST DESIGN WAS SO UGLY" over its own subtitle) - no subtitles while it is on screen, as
    # the GTA reply's comment asks through ctx.caps_off (hf_build._caps_off)
    try:
        if getattr(ctx, "caps_off", None) is None:
            ctx.caps_off = []
        ctx.caps_off.append((t0, t0 + dur))
    except AttributeError:                                 # (a Ctx that takes no new attribute: the subtitles stay, as before)
        pass
    if not times or len(times) != len(words):
        per = min(0.32, (dur - 0.8) / max(len(words), 1)); times = [t0 + 0.2 + k * per for k in range(len(words))]
    ctx.js.append(f'tl.fromTo("#{eid} .dkar",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.3,ease:"power2.out"}},{t0:.3f});')
    for k, tt in enumerate(times):
        nxt = times[k + 1] if k + 1 < len(times) else tt + 0.6
        ctx.js.append(f'tl.set("#{eid} .dkw:nth-child({k + 1})",{{color:"{YEL}"}},{tt:.3f});'
                      f'tl.set("#{eid} .dkw:nth-child({k + 1})",{{color:"#FFFFFF"}},{max(nxt, tt + 0.25):.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


# ================================================================================================ FULL-FRAME BEATS
def chapter_word(ctx, t0, dur, bg, word, sub=""):
    """footage dims + desaturates, a yellow rule grows through the frame, a huge word drops in, one sentence under it"""
    M = _m()
    _bgdim(ctx, bg, t0, dur)
    eid = ctx.clip(f'<i class="drule"></i><div class="dchw">{M.esc(word.upper())}</div>'
                   + (f'<div class="dchs">{M.esc(sub)}</div>' if sub else ""), t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .drule",{{scaleY:0}},{{scaleY:1,duration:0.45,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.to("#{eid} .drule",{{x:60,duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .dchw",{{opacity:0,scale:1.1}},{{opacity:1,scale:1,duration:0.35,ease:"power3.out"}},{t0 + 0.25:.3f});'
                  f'tl.to("#{eid} .dchw",{{scale:1.04,duration:{dur - 0.6:.2f},ease:"none"}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .dchs",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.4}},{t0 + 0.8:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def _pill(ctx, eid, cls, text, t):
    ctx.js.append(f'tl.fromTo("#{eid} .{cls}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.3,ease:"power3.out"}},{t:.3f});'
                  f'tl.fromTo("#{eid} .{cls} span",{{opacity:0}},{{opacity:1,duration:0.15}},{t + 0.25:.3f});')


def evidence_panel(ctx, t0, dur, kicker, cards):
    """cards = [(src, caption), ...]; each card holds dur/n, the next slides in from the right as the old one leaves left"""
    M = _m()
    _stage(ctx, t0, dur)
    ctx.clip(f'<div class="dkick">{M.esc(kicker.upper())}</div>', t0, dur, 16)
    n = len(cards); per = dur / n
    box = "left:200px;top:120px;width:1520px;height:760px;box-shadow:0 30px 70px rgba(0,0,0,.6);outline:1px solid rgba(255,255,255,.08)"
    for k, (src, cap) in enumerate(cards):
        a = t0 + k * per; d = per + (0.35 if k < n - 1 else 0)
        cid = _media_el(ctx, src, a, d, "position:absolute;" + box, track=11 + k % 2)
        pid = ctx.clip(f'<div class="dpill" style="left:200px;top:910px"><i></i><span>{M.esc(cap.upper())}</span></div>', a, per, 16)
        if k == 0:
            ctx.js.append(f'tl.fromTo("#{cid}",{{opacity:0,scale:1.04}},{{opacity:1,scale:1,duration:0.4,ease:"power2.out"}},{a:.3f});')
        else:
            ctx.js.append(f'tl.fromTo("#{cid}",{{x:1700}},{{x:0,duration:0.35,ease:"power3.inOut"}},{a:.3f});')
        if k < n - 1:
            ctx.js.append(f'tl.to("#{cid}",{{x:-1800,duration:0.35,ease:"power3.inOut"}},{a + per:.3f});')
        ctx.js.append(f'tl.fromTo("#{cid}",{{scale:1}},{{scale:1.03,duration:{per:.2f},ease:"none"}},{a + 0.4:.3f});')
        _pill(ctx, pid, "dpill", cap, a + 0.35)


def twin_panel(ctx, t0, dur, kicker, left, right):
    """two footage cards side by side on the grid, each with a caption pill; the right one lands 0.6 s later"""
    M = _m()
    _stage(ctx, t0, dur)
    ctx.clip(f'<div class="dkick">{M.esc(kicker.upper())}</div>', t0, dur, 16)
    for k, ((src, cap), x) in enumerate(((left, 110), (right, 990))):
        a = t0 + 0.1 + k * 0.6
        cid = _media_el(ctx, src, a, t0 + dur - a, f"position:absolute;left:{x}px;top:250px;width:820px;height:470px;"
                        "box-shadow:0 26px 60px rgba(0,0,0,.6)", track=11 + k)
        pid = ctx.clip(f'<div class="dpill" style="left:{x}px;top:750px"><i></i><span>{M.esc(cap.upper())}</span></div>', a, t0 + dur - a, 16)
        ctx.js.append(f'tl.fromTo("#{cid}",{{y:60,opacity:0}},{{y:0,opacity:1,duration:0.4,ease:"power3.out"}},{a:.3f});')
        _pill(ctx, pid, "dpill", cap, a + 0.4)


def split_panel(ctx, t0, dur, bg, title, left, right):
    """darkened footage; black title bar top-left; two cards with a yellow divider; black label bars with yellow text"""
    M = _m()
    _bgdim(ctx, bg, t0, dur, to=0.3, grey=0.4)
    eid = ctx.clip(f'<div class="dsbar">{M.esc(title.upper())}</div><i class="dsdiv"></i>'
                   f'<div class="dslab l">{M.esc(left[1].upper())}</div><div class="dslab r">{M.esc(right[1].upper())}</div>', t0, dur, 16)
    for k, (src, x) in enumerate(((left[0], 110), (right[0], 990))):
        a = t0 + 0.35 + k * 0.45
        cid = _media_el(ctx, src, a, t0 + dur - a, f"position:absolute;left:{x}px;top:260px;width:820px;height:520px;box-shadow:0 26px 60px rgba(0,0,0,.6)", track=11 + k)
        ctx.js.append(f'tl.fromTo("#{cid}",{{scale:0.9,opacity:0}},{{scale:1,opacity:1,duration:0.4,ease:"power3.out"}},{a:.3f});')
    ctx.js.append(f'tl.fromTo("#{eid} .dsbar",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.35,ease:"power3.out"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .dsdiv",{{scaleY:0}},{{scaleY:1,duration:0.4,ease:"power3.out"}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .dslab.l",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.3}},{t0 + 0.9:.3f});'
                  f'tl.fromTo("#{eid} .dslab.r",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.3}},{t0 + 1.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def bar_chart(ctx, t0, dur, title, bars, unit=""):
    """bars = [(label, value)]; grid stage, bars grow one after another and their numbers count"""
    M = _m()
    _stage(ctx, t0, dur)
    unit = (" " + unit.strip()) if unit and unit.strip()[:1].isalpha() else (unit or "")   # (2026-12-14: "33KNOTS" -> "33 KNOTS"; % / $ stay)
    vmax = max(v for _, v in bars) or 1
    n = len(bars); bw = min(220, 1300 // n - 60); gap = (1400 - n * bw) / max(n - 1, 1) if n > 1 else 0
    items = ""
    for k, (lab, v) in enumerate(bars):
        x = 260 + k * (bw + gap); h = 560 * v / vmax
        items += (f'<div class="dbar b{k}" style="left:{x:.0f}px;width:{bw}px;height:{h:.0f}px"></div>'
                  f'<div class="dbv v{k}" style="left:{x - 40:.0f}px;width:{bw + 80}px;top:{860 - h - 110:.0f}px">0{M.esc(unit)}</div>'
                  f'<div class="dbl" style="left:{x - 40:.0f}px;width:{bw + 80}px">{M.esc(lab.upper())}</div>')
    eid = ctx.clip(f'<div class="dkick">{M.esc(title.upper())}</div><i class="dbase"></i>{items}', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .dbase",{{scaleX:0}},{{scaleX:1,duration:0.4,ease:"power3.out"}},{t0 + 0.1:.3f});')
    for k, (_, v) in enumerate(bars):
        a = t0 + 0.4 + k * 0.35
        ctx.js.append(f'tl.fromTo("#{eid} .b{k}",{{scaleY:0}},{{scaleY:1,duration:0.6,ease:"power3.out"}},{a:.3f});'
                      f'tl.fromTo("#{eid} .v{k}",{{opacity:0}},{{opacity:1,duration:0.2}},{a + 0.1:.3f});')
        dec = len(str(v).split(".")[1]) if "." in str(v) else 0
        ctx.js.append(f'(function(){{const e=document.querySelector("#{eid} .v{k}");const o={{v:0}};tl.to(o,{{v:{v},duration:0.6,ease:"power3.out",'
                      f'onUpdate:function(){{e.textContent=o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}})+"{M.esc(unit)}";}}}},{a:.3f});}})();')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


def region_map(ctx, t0, dur, map_img, x, y, rx, ry, label, rot=0):
    """map pushes in towards a zone; the zone fills and pulses; a subject tag names it (zone moves with the map)"""
    M = _m()
    rel = ctx.media(map_img)
    eid = ctx.clip(f'<div class="dmap" style="transform-origin:{x}px {y}px"><img src="{rel}"/>'
                   f'<div class="dzone" style="left:{x - rx}px;top:{y - ry}px;width:{2 * rx}px;height:{2 * ry}px;transform:rotate({rot}deg)"></div></div>', t0, dur, 11)
    ctx.js.append(f'tl.fromTo("#{eid} .dmap",{{scale:1}},{{scale:1.22,duration:{dur:.2f},ease:"power1.inOut"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .dmap img",{{filter:"saturate(1)"}},{{filter:"saturate(.5) brightness(.8)",duration:0.5}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .dzone",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.6,ease:"back.out(1.6)"}},{t0 + 0.4:.3f});'
                  f'tl.to("#{eid} .dzone",{{boxShadow:"0 0 0 30px rgba(255,224,26,0)",duration:1.1,repeat:{max(int(dur) - 1, 1)},ease:"power1.out"}},{t0 + 1.0:.3f});')
    subject_tag(ctx, t0 + 0.6, dur - 0.6, label)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


CSS = """
html,body{font-family:'InterV',sans-serif}
.dgrid{position:absolute;inset:0;background-color:__INK__;
  background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);
  background-size:64px 64px}
.dgrid::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,transparent 40%,rgba(0,0,0,.65) 100%)}
.dkick{position:absolute;left:200px;top:58px;font-family:'InterV';font-weight:800;font-size:28px;letter-spacing:.3em;color:__A__}
.dcnt{position:absolute}
.dcn{display:flex;font-family:'Anton';font-size:190px;line-height:196px;color:#fff;text-shadow:0 6px 30px rgba(0,0,0,.55)}
.dcc{display:inline-block;height:196px;overflow:hidden}.dcs{display:flex;flex-direction:column}.dcs b,.ds b{display:block;height:196px;line-height:196px;font-weight:400}
.dcu{display:inline-block;margin-top:2px;background:__A__;color:#111;font-family:'Anton';font-size:34px;line-height:44px;padding:0 14px;letter-spacing:.04em}
.dtag{position:absolute;display:flex;align-items:center;background:rgba(10,10,12,.86);height:74px;padding:0 26px 0 0}
.dtag i{width:12px;height:100%;background:__A__;margin-right:20px}.dtag span{font-family:'Anton';font-size:46px;color:#fff;letter-spacing:.02em}
.dkar{position:absolute;left:0;width:1920px;text-align:center;font-family:'Anton';font-size:58px;letter-spacing:.14em;color:#fff;
  text-shadow:0 4px 18px rgba(0,0,0,.85),0 0 2px rgba(0,0,0,.9);padding:0 120px;word-spacing:.12em}
.drule{position:absolute;left:1000px;top:0;width:4px;height:1080px;background:__A__;transform-origin:50% 0;box-shadow:0 0 18px rgba(255,224,26,.5)}
.dchw{position:absolute;left:0;top:380px;width:1920px;text-align:center;font-family:'Anton';font-size:230px;line-height:250px;color:#fff;letter-spacing:.01em;
  text-shadow:0 10px 50px rgba(0,0,0,.6)}
.dchs{position:absolute;left:0;top:650px;width:1920px;text-align:center;font-family:'InterV';font-weight:600;font-size:34px;color:rgba(255,255,255,.92)}
.dpill{position:absolute;display:flex;align-items:center;background:__A__;height:70px;padding:0 26px 0 0}
.dpill i{width:8px;height:100%;background:#111;margin-right:16px}.dpill span{font-family:'Anton';font-size:46px;color:#111;letter-spacing:.03em}
.dsbar{position:absolute;left:110px;top:110px;background:#0B0B0C;color:#fff;font-family:'Anton';font-size:60px;padding:6px 36px 4px 24px;border-left:12px solid __A__}
.dsdiv{position:absolute;left:955px;top:260px;width:6px;height:520px;background:__A__;transform-origin:50% 0}
.dslab{position:absolute;top:810px;width:820px;text-align:center;background:#0B0B0C;color:__A__;font-family:'Anton';font-size:38px;line-height:62px;letter-spacing:.06em}
.dslab.l{left:110px}.dslab.r{left:990px}
.dbase{position:absolute;left:200px;top:860px;width:1520px;height:4px;background:#fff;transform-origin:0 50%}
.dbar{position:absolute;bottom:220px;background:__A__;transform-origin:50% 100%}
.dbv{position:absolute;text-align:center;font-family:'Anton';font-size:84px;color:#fff}
.dbl{position:absolute;top:886px;text-align:center;font-family:'InterV';font-weight:800;font-size:24px;letter-spacing:.18em;color:rgba(255,255,255,.85)}
.dmap{position:absolute;left:0;top:0;width:1920px;height:1080px}.dmap img{width:1920px;height:1080px;object-fit:cover}
.dzone{position:absolute;border-radius:50%;background:rgba(255,224,26,.38);border:4px solid __A__;box-shadow:0 0 0 0 rgba(255,224,26,.6)}
/* generic overlays in this look */
.pill3{background:__A__;color:#111;border-radius:0;font-family:'Anton';font-weight:400}
.lk3{background:__A__;color:#111;border-radius:0}.lx3{font-family:'Anton';font-weight:400;background:#0B0B0C;border:0;border-left:12px solid __A__;border-radius:0}
.plate{background:#0B0B0C;border-radius:0;border-left:12px solid __A__}.pv{font-family:'Anton';color:#fff}.plab{color:__A__;font-family:'InterV'}
.hlbox{background:__A__;border-radius:0}.hlt{font-family:'Anton';color:#111}
""".replace("__INK__", INK)

THEME = {"accent": YEL, "hl_h": "100%", "faces": [("Anton", "Anton-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")], "css": CSS}


def demo():
    """python -m studio.motion_discovery -> projects/_motion_demo/discovery/hf (every template once)"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "discovery", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="discovery")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    seq = json.load(open(S("seq_discovery.json")))
    t = 0.0
    b = ctx.bg(S(seq["a"]), t, 4.2); count_roll(ctx, t + 0.4, 3.6, "12", "months"); t += 4.2
    b = ctx.bg(S(seq["b"]), t, 4.0); subject_tag(ctx, t, 4.0, seq["tag"]); t += 4.0
    chapter_word(ctx, t, 4.5, S(seq["c"]), "Money", "Nobody could make it flow at a rate worth the money."); t += 4.5
    evidence_panel(ctx, t, 7.0, "Drilling the field", [(S(seq["d"]), "Thousands of wells drilled"), (S(seq["e"]), "Stopped short of the prize")]); t += 7.0
    b = ctx.bg(S(seq["f"]), t, 4.0); count_roll(ctx, t + 0.3, 3.6, "1,000", "kilometres"); t += 4.0
    twin_panel(ctx, t, 5.0, "Supply chain", (S(seq["g"]), "Tankers carry the cargo"), (S(seq["h"]), "Asia supplies the fuel")); t += 5.0
    b = ctx.bg(S(seq["i"]), t, 4.5); karaoke(ctx, t + 0.3, 4.1, "The tool for that is not a better pump."); t += 4.5
    split_panel(ctx, t, 5.5, S(seq["j"]), "Well geometry", (S(seq["k"]), "Vertical well"), (S(seq["l"]), "Horizontal well")); t += 5.5
    bar_chart(ctx, t, 5.0, "Working refineries", [("2005", 8), ("2015", 4), ("2026", 2)]); t += 5.0
    region_map(ctx, t, 5.0, S(seq["map"]), *seq["zone"][:4], seq["zone_label"], rot=seq["zone"][4]); t += 5.0
    b = ctx.bg(S(seq["m"]), t, 4.0); count_roll(ctx, t + 0.3, 3.6, "92", "%"); t += 4.0
    chapter_word(ctx, t, 4.5, S(seq["n"]), "Resource", "The prize nobody drilled for."); t += 4.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[discovery] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
