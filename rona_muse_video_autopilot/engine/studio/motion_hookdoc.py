# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOOK DOC theme ("hookdoc"): mystery / history / science deep dives built around REAL clips: a cold-open hook cut from a podcast,
TV broadcast or research video (its own audio + burned-in caps captions), interview bites inside the story, and dense b-roll
with source credits. Breakdown: research/hookdoc/BREAKDOWN.md (two 28-min references: a Codex Gigas doc and an AI-decoding doc).

Look: every footage shot carries a small white source credit top-left; fast cuts (~3-4 s); colour flash between hook bites;
a dark "deep-space" stage with drifting particles, thin cyan scan lines and a glowing square tunnel for multi-panel beats;
navy fact boxes, a tilted photo card with a bright-blue banner for chapters, torn-paper reveals, red hand-drawn circles,
blue quote banners and a wide-tracked title with a red line. Montserrat (Black / ExtraBold / SemiBold), white / navy #13306B /
blue #1E6BFF / red #E0232E / flash yellow #FFE600.

Templates  T(ctx, t0, dur, **params):
  hd_clip       a real clip WITH its own audio (hook / interview): full frame, optional caps captions from its words, credit
  hd_credit     small white source credit top-left (on any footage shot)
  hd_flash      colour flash / overexposure between hook bites (yellow by default)
  hd_frame      deep-space stage: 1 framed panel, 2 side by side, or a 2x2 grid of footage; tunnel glow in the gutter
  hd_tunnel     transition: glowing square tunnel rushes at the camera (between sections)
  hd_label      navy fact box with a white rim, bottom-left ("3 FEET IN HEIGHT", "1.25 MILES OFFSHORE")
  hd_chapter    chapter beat: tilted white-framed photo card + bright-blue tilted banner, over a blurred dark copy
  hd_torn       footage revealed behind a torn-paper edge sweeping across
  hd_circle     red hand-drawn circle around a point of the footage + white label pill
  hd_quote      blue banner at the top with a bold quote (and an optional yellow highlight bar on the footage)
  hd_title      title card: wide-tracked white caps + a red box line, over dark footage (episode / list title)
python -m studio.motion_hookdoc -> projects/_motion_demo/hookdoc/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re

W, H = 1920, 1080
NAVY, BLUE, RED, FLASH, CYAN = "#13306B", "#1E6BFF", "#E0232E", "#FFE600", "#5FE6FF"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm", ".mkv"))


def _med(ctx, src, t0, dur, track=12, start=0.0, vol=0.0, cls="", style=""):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("hdv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="{vol}" {"muted " if not vol else ""}playsinline src="{rel}" style="{style}"></video>')
    return f'<img class="{cls}" src="{rel}" style="{style}"/>'


def _in(ctx, eid, t0, d=0.12):
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{d}}},{t0:.3f});')


STARS = ("radial-gradient(1.4px 1.4px at 12% 22%,#cfe9ff 60%,transparent 61%),radial-gradient(1.2px 1.2px at 72% 14%,#fff 60%,transparent 61%),"
         "radial-gradient(1px 1px at 33% 78%,#9fd7ff 60%,transparent 61%),radial-gradient(1.6px 1.6px at 88% 62%,#fff 60%,transparent 61%),"
         "radial-gradient(1px 1px at 52% 44%,#bfe8ff 60%,transparent 61%),radial-gradient(1.2px 1.2px at 6% 66%,#fff 60%,transparent 61%)")


def _space(ctx, t0, dur, tunnel=True):
    """deep-space stage: particles drifting, faint scan lines, glowing square tunnel at the centre"""
    tun = ""
    if tunnel:
        sq = "".join(f'<i style="width:{60 + k * 70}px;height:{60 + k * 70}px;opacity:{0.9 - k * 0.11:.2f}"></i>' for k in range(8))
        tun = f'<div class="hdtun">{sq}<b></b></div>'
    eid = ctx.clip(f'<div class="hdspace"><div class="st s1"></div><div class="st s2"></div><div class="scan"></div>{tun}</div>', t0, dur, 9)
    ctx.js.append(f'tl.fromTo("#{eid} .s1",{{backgroundPosition:"0px 0px"}},{{backgroundPosition:"-160px 90px",duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .s2",{{backgroundPosition:"0px 0px",scale:1}},{{backgroundPosition:"120px -60px",scale:1.08,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if tunnel:
        ctx.js.append(f'tl.fromTo("#{eid} .hdtun i",{{scale:0.6}},{{scale:1.15,duration:{dur:.2f},ease:"none",stagger:0}},{t0:.3f});')
    return eid


# ================================================================================================ REAL CLIPS
def _caps(M, words, t0, start, dur, y=300, max_words=7):
    """caps captions grouped by phrase; words = [{"w","s","e"}] in the CLIP's own time (seconds from its start)"""
    els, js = [], []
    ws = [w for w in words if start - 0.05 <= w["s"] < start + dur]
    groups, cur = [], []
    for w in ws:
        cur.append(w)
        if w["w"][-1:] in ".?!," or len(cur) >= max_words:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    for k, g in enumerate(groups):
        a = t0 + g[0]["s"] - start - 0.03
        b = t0 + (groups[k + 1][0]["s"] - start - 0.03 if k + 1 < len(groups) else min(dur, g[-1]["e"] - start + 0.5))
        txt = " ".join(x["w"] for x in g).upper()
        els.append((txt, max(a, t0), max(b - max(a, t0), 0.2)))
    return els


def hd_clip(ctx, t0, dur, src, start=0.0, credit="", words=None, captions=True, vol=1.0, push=1.04, y=280):
    """a real clip (podcast / broadcast / research video / interview) with its own audio; caps captions from its transcript"""
    M = _m()
    eid = ctx.clip(f'<div class="hdfull">{_med(ctx, src, t0, dur, 12, start, vol)}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .hdfull",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if credit:
        hd_credit(ctx, t0, dur, credit)
    if captions and words:
        for txt, a, d in _caps(M, words, t0, start, dur):
            ctx.clip(f'<div class="hdcap" style="top:{y}px">{M.esc(txt)}</div>', a, d, 16)


def hd_credit(ctx, t0, dur, text):
    """source credit top-left: small play icon + channel name (as on the niche's channels)"""
    M = _m()
    if not text:
        return
    ctx.clip(f'<div class="hdcred"><i></i>{M.esc(text)}</div>', t0, dur, 17)


def hd_pill(ctx, t0, dur, text, x=960, y=960):
    """beige fact pill (date / number / place), centred on x"""
    M = _m()
    eid = ctx.clip(f'<div class="hdpillb" style="left:{x}px;top:{y}px">{M.esc(text.upper())}</div>', t0, dur, 18)
    if y >= 840:                                    # (Rona Muse patch) a label on the subtitles' line: no captions
        try:                                        # under it (hf_build._caps_off), as Discovery's karaoke
            ctx.caps_off = list(getattr(ctx, "caps_off", None) or []) + [(t0, t0 + dur)]
        except AttributeError:
            pass
    ctx.js.append(f'tl.fromTo("#{eid} .hdpillb",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.3,ease:"power2.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .hdpillb",{{opacity:0,duration:0.2}},{t0 + dur - 0.2:.3f});')


def hd_paper(ctx, t0, dur, src, title, start=0.0, credit=""):
    """chapter card: warm tan paper stage, white label with dark caps on the left, a polaroid-framed clip on the right"""
    M = _m()
    eid = ctx.clip(f'<div class="hdpaper"></div><div class="hdpl">{M.esc(title.upper())}</div>'
                   f'<div class="hdpol">{_med(ctx, src, t0, dur, 12, start)}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .hdpol",{{opacity:0,y:60,rotation:3}},{{opacity:1,y:0,rotation:0,duration:0.55,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.fromTo("#{eid} .hdpl",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.45,ease:"power3.out"}},{t0 + 0.3:.3f});'
                  f'tl.to("#{eid} .hdpol",{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0 + 0.6:.3f});')
    if credit:
        hd_credit(ctx, t0, dur, credit)


def hd_flash(ctx, t, color=FLASH, d=0.5):
    """overexposed colour flash centred on t (cover a hard cut between two hook bites)"""
    eid = ctx.clip(f'<div class="hdflash" style="background:radial-gradient(ellipse at 50% 50%,#fff 0%,{color} 45%,{color} 100%)"></div>', t - d / 2, d, 30)
    ctx.js.append(f'tl.fromTo("#{eid} .hdflash",{{opacity:0}},{{opacity:0.96,duration:{d * 0.35:.2f},ease:"power2.in"}},{t - d / 2:.3f});'
                  f'tl.to("#{eid} .hdflash",{{opacity:0,duration:{d * 0.6:.2f},ease:"power2.out"}},{t - d / 2 + d * 0.4:.3f});')


# ================================================================================================ STAGES
def hd_frame(ctx, t0, dur, srcs, credits=None, starts=None):
    """deep-space stage with 1, 2 or 4 footage panels (srcs = list of paths); panels slide in one after another"""
    M = _m()
    _space(ctx, t0, dur, tunnel=len(srcs) != 1)
    n = len(srcs); credits = credits or [""] * n; starts = starts or [0.4] * n
    if n == 1:
        boxes = [(240, 120, 1440, 810)]
    elif n == 2:
        boxes = [(40, 150, 900, 780), (980, 150, 900, 780)]
    else:
        boxes = [(30, 20, 900, 510), (990, 20, 900, 510), (30, 550, 900, 510), (990, 550, 900, 510)]
    html = ""
    for k, (src, (x, y, w, h)) in enumerate(zip(srcs, boxes)):
        cr = f'<span class="hdcred in">{M.esc(credits[k].upper())}</span>' if credits[k] else ""
        html += f'<div class="hdpan p{k}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{_med(ctx, src, t0, dur, 12 + k, starts[k])}{cr}</div>'
    eid = ctx.clip(html, t0, dur, 11)
    step = min(0.35, dur / (n + 3))
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{eid} .p{k}",{{opacity:0,scale:0.92}},{{opacity:1,scale:1,duration:0.35,ease:"power3.out"}},{t0 + 0.05 + k * step:.3f});'
                      f'tl.to("#{eid} .p{k}",{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0 + 0.4:.3f});')


def hd_tunnel(ctx, t, d=0.7):
    """glowing square tunnel rushing at the camera, centred on the cut at t"""
    sq = "".join(f'<i style="width:{80 + k * 140}px;height:{80 + k * 140}px"></i>' for k in range(10))
    eid = ctx.clip(f'<div class="hdspace"><div class="st s1"></div></div><div class="hdtun big">{sq}<b></b></div>', t - d / 2, d, 31)
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:{d * 0.25:.2f}}},{t - d / 2:.3f});'
                  f'tl.fromTo("#{eid} .hdtun",{{scale:0.4}},{{scale:5,duration:{d:.2f},ease:"power2.in"}},{t - d / 2:.3f});'
                  f'tl.to("#{eid}",{{opacity:0,duration:{d * 0.3:.2f}}},{t + d * 0.2:.3f});')


def hd_label(ctx, t0, dur, text, x=96, y=930):
    M = _m()
    eid = ctx.clip(f'<div class="hdlab" style="left:{x}px;top:{y}px">{M.esc(text.upper())}</div>', t0, dur, 18)
    if y >= 840:                                    # (Rona Muse patch) a label on the subtitles' line: no captions
        try:                                        # under it (hf_build._caps_off), as Discovery's karaoke
            ctx.caps_off = list(getattr(ctx, "caps_off", None) or []) + [(t0, t0 + dur)]
        except AttributeError:
            pass
    ctx.js.append(f'tl.fromTo("#{eid} .hdlab",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.3,ease:"power3.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .hdlab",{{opacity:0,duration:0.2}},{t0 + dur - 0.2:.3f});')


def hd_chapter(ctx, t0, dur, src, title, start=0.5, credit=""):
    """tilted white-framed card + bright-blue tilted banner over a blurred, darkened copy of the same footage"""
    M = _m()
    eid = ctx.clip(f'<div class="hdblur">{_med(ctx, src, t0, dur, 12, start)}</div><div class="hddim"></div>'
                   f'<div class="hdcard">{_med(ctx, src, t0, dur, 13, start)}</div><div class="hdban">{M.esc(title.upper())}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .hdcard",{{opacity:0,scale:1.25,rotation:-8}},{{opacity:1,scale:1,rotation:-3,duration:0.45,ease:"power3.out"}},{t0 + 0.05:.3f});'
                  f'tl.fromTo("#{eid} .hdban",{{opacity:0,x:-200}},{{opacity:1,x:0,duration:0.35,ease:"back.out(1.6)"}},{t0 + 0.35:.3f});'
                  f'tl.to("#{eid} .hdcard,#{eid} .hdban",{{scale:1.04,duration:{dur:.2f},ease:"none"}},{t0 + 0.5:.3f});'
                  f'tl.fromTo("#{eid} .hdblur",{{scale:1.1}},{{scale:1.2,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if credit:
        hd_credit(ctx, t0, dur, credit)


def hd_torn(ctx, t0, dur, src, start=0.5, credit="", label=None):
    """the next footage arrives behind a torn-paper edge sweeping from the left"""
    M = _m()
    eid = ctx.clip(f'<div class="hdfull hdtorn">{_med(ctx, src, t0, dur, 12, start)}</div><div class="hdedge"></div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .hdtorn",{{clipPath:"polygon(0 0,0% 0,0% 100%,0 100%)"}},{{clipPath:"polygon(0 0,100% 0,100% 100%,0 100%)",duration:0.6,ease:"power2.inOut"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .hdedge",{{x:-160}},{{x:2080,duration:0.6,ease:"power2.inOut"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .hdtorn",{{scale:1}},{{scale:1.06,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if credit:
        hd_credit(ctx, t0, dur, credit)
    if label:
        hd_label(ctx, t0 + 0.6, dur - 0.7, label)


def hd_circle(ctx, t0, dur, x, y, rx=150, ry=95, label="", lx=None, ly=None):
    """red hand-drawn circle around (x, y) drawn on, then a white label pill"""
    M = _m()
    lx = lx if lx is not None else x + rx + 40; ly = ly if ly is not None else y - 40
    path = (f"M{x - rx},{y} C{x - rx},{y - ry * 1.1} {x + rx * 1.05},{y - ry * 1.05} {x + rx},{y + 4} "
            f"C{x + rx * 0.95},{y + ry * 1.1} {x - rx * 1.1},{y + ry} {x - rx + 8},{y - ry * 0.35}")
    pill = f'<div class="hdpill" style="left:{lx}px;top:{ly}px">{M.esc(label)}</div>' if label else ""
    eid = ctx.clip(f'<svg class="hdsvg" viewBox="0 0 {W} {H}"><path class="hdc" d="{path}"/></svg>{pill}', t0, dur, 19)
    ctx.js.append(f'(function(){{const p=document.querySelector("#{eid} .hdc");const L=p.getTotalLength();'
                  f'tl.fromTo(p,{{strokeDasharray:L,strokeDashoffset:L}},{{strokeDashoffset:0,duration:0.5,ease:"power2.out"}},{t0 + 0.1:.3f});}})();')
    if label:
        ctx.js.append(f'tl.fromTo("#{eid} .hdpill",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.3}},{t0 + 0.55:.3f});')


def hd_quote(ctx, t0, dur, text, hl=None):
    """blue banner across the top with a bold quote; hl = (x, y, w, h) yellow highlight bar on the footage"""
    M = _m()
    bar = f'<i class="hdhl" style="left:{hl[0]}px;top:{hl[1]}px;width:{hl[2]}px;height:{hl[3]}px"></i>' if hl else ""
    eid = ctx.clip(f'{bar}<div class="hdquote">{M.esc(text)}</div>', t0, dur, 18)
    ctx.js.append(f'tl.fromTo("#{eid} .hdquote",{{y:-260}},{{y:0,duration:0.45,ease:"power3.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .hdquote",{{y:-260,duration:0.35,ease:"power2.in"}},{t0 + dur - 0.35:.3f});')
    if hl:
        ctx.js.append(f'tl.fromTo("#{eid} .hdhl",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"power2.out"}},{t0 + 0.5:.3f});')


def hd_title(ctx, t0, dur, line1, line2, src=None, start=0.5):
    """wide-tracked white caps + a red box line, over dark footage (or the deep-space stage)"""
    M = _m()
    if src:
        b = f'<div class="hdfull" style="filter:brightness(.35) saturate(.6)">{_med(ctx, src, t0, dur, 11, start)}</div>'
        ctx.clip(b, t0, dur, 9)
    else:
        _space(ctx, t0, dur, tunnel=False)
    eid = ctx.clip(f'<div class="hdtitle"><b>{M.esc(line1.upper())}</b><span>{M.esc(line2.upper())}</span></div>', t0, dur, 18)
    ctx.js.append(f'tl.fromTo("#{eid} .hdtitle b",{{opacity:0,letterSpacing:"0.6em"}},{{opacity:1,letterSpacing:"0.22em",duration:0.8,ease:"power3.out"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .hdtitle span",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.5,ease:"power3.out"}},{t0 + 0.5:.3f});')


CSS = """
.hdfull{position:absolute;inset:0;overflow:hidden}.hdfull video,.hdfull img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hdcred{position:absolute;left:26px;top:22px;display:flex;align-items:center;gap:8px;font-family:'HDB';font-weight:700;font-size:22px;color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.7)}
.hdcred i{display:inline-block;width:26px;height:18px;border-radius:5px;background:#fff;position:relative;box-shadow:0 1px 4px rgba(0,0,0,.5)}
.hdcred i::after{content:"";position:absolute;left:10px;top:4px;border-left:8px solid #111;border-top:5px solid transparent;border-bottom:5px solid transparent}
.hdpillb{position:absolute;transform:translateX(-50%);padding:6px 20px;background:#e9dcc3;border-radius:6px;font-family:'HDB';font-weight:800;font-size:34px;
  color:#1d1a15;letter-spacing:.02em;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.45)}
.hdpaper{position:absolute;inset:0;background:radial-gradient(ellipse at 40% 45%,#c8a676 0%,#b48f5e 55%,#8f6d44 100%)}
.hdpaper::after{content:"";position:absolute;inset:0;background:repeating-radial-gradient(circle at 30% 30%,rgba(0,0,0,.035) 0 2px,transparent 2px 5px);mix-blend-mode:multiply}
.hdpl{position:absolute;left:160px;top:470px;max-width:760px;padding:12px 26px;background:#f1ece2;font-family:'HDB';font-weight:800;font-size:46px;line-height:1.1;color:#26221c;
  box-shadow:0 8px 22px rgba(0,0,0,.3)}
.hdpol{position:absolute;left:980px;top:150px;width:760px;height:780px;padding:16px;background:#f4f1ea;border-radius:10px;box-shadow:0 26px 60px rgba(0,0,0,.45)}
.hdpol video,.hdpol img{width:100%;height:100%;object-fit:cover;border-radius:6px}
.hdcred.in{left:14px;top:10px;font-size:18px;display:block}
.hdcap{position:absolute;left:220px;right:220px;text-align:center;font-family:'HDB';font-weight:800;font-size:44px;line-height:1.15;color:#fff;
  text-shadow:0 3px 0 rgba(0,0,0,.55),0 0 22px rgba(0,0,0,.7)}
.hdflash{position:absolute;inset:0;mix-blend-mode:screen}
.hdspace{position:absolute;inset:0;overflow:hidden;background:radial-gradient(ellipse 70% 60% at 50% 50%,#0c1a2e 0%,#04070d 70%,#010205 100%)}
.hdspace .st{position:absolute;inset:-200px;background-image:__S__;background-size:420px 300px}.hdspace .s2{background-size:260px 220px;opacity:.6}
.hdspace .scan{position:absolute;inset:0;background:repeating-linear-gradient(90deg,transparent 0 158px,rgba(95,230,255,.10) 158px 160px)}
.hdtun{position:absolute;left:50%;top:50%;width:0;height:0}
.hdtun i{position:absolute;left:0;top:0;transform:translate(-50%,-50%);border:2px solid rgba(95,230,255,.75);box-shadow:0 0 18px rgba(95,230,255,.35)}
.hdtun b{position:absolute;left:-26px;top:-26px;width:52px;height:52px;background:#e9fbff;box-shadow:0 0 50px 24px rgba(140,240,255,.9)}
.hdtun.big i{border-width:3px}
.hdpan{position:absolute;overflow:hidden;border:2px solid rgba(160,230,255,.55);box-shadow:0 0 0 1px rgba(0,0,0,.6),0 20px 40px rgba(0,0,0,.6)}
.hdpan video,.hdpan img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hdlab{position:absolute;padding:12px 26px;background:__N__;border:3px solid #fff;font-family:'HDB';font-weight:800;font-size:40px;letter-spacing:.02em;color:#fff;
  box-shadow:0 8px 24px rgba(0,0,0,.45);white-space:nowrap}
.hdblur{position:absolute;inset:-80px}.hdblur video,.hdblur img{width:100%;height:100%;object-fit:cover;filter:blur(18px) brightness(.55)}
.hddim{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,.05),rgba(0,0,0,.55))}
.hdcard{position:absolute;left:520px;top:150px;width:900px;height:560px;border:12px solid #fff;box-shadow:0 30px 60px rgba(0,0,0,.6);overflow:hidden;transform:rotate(-3deg)}
.hdcard video,.hdcard img{width:100%;height:100%;object-fit:cover}
.hdban{position:absolute;left:440px;top:700px;padding:10px 30px;background:__B__;font-family:'HDK';font-weight:900;font-size:50px;color:#0b0b0b;transform:rotate(-3deg);
  box-shadow:0 10px 26px rgba(0,0,0,.5);white-space:nowrap}
.hdedge{position:absolute;top:-40px;left:0;width:160px;height:1160px;background:linear-gradient(90deg,rgba(245,240,228,0),#f3eee2 40%,#e9e2d0 70%,rgba(0,0,0,0));
  clip-path:polygon(40% 0,62% 4%,48% 9%,66% 15%,50% 21%,70% 28%,52% 35%,68% 42%,49% 49%,71% 57%,53% 64%,69% 71%,50% 79%,67% 86%,51% 93%,64% 100%,0 100%,0 0);filter:drop-shadow(6px 0 6px rgba(0,0,0,.4))}
.hdsvg{position:absolute;left:0;top:0;width:1920px;height:1080px}.hdc{fill:none;stroke:__R__;stroke-width:9;stroke-linecap:round}
.hdpill{position:absolute;padding:8px 24px;background:rgba(245,245,245,.95);font-family:'HDB';font-style:italic;font-weight:700;font-size:58px;color:#111}
.hdquote{position:absolute;left:60px;right:60px;top:40px;padding:26px 40px;background:__B__;border-radius:6px;font-family:'HDK';font-weight:900;font-size:62px;line-height:1.1;color:#fff;
  letter-spacing:-.02em;box-shadow:0 16px 40px rgba(0,0,0,.45)}
.hdhl{position:absolute;background:rgba(255,230,0,.75);mix-blend-mode:multiply;transform-origin:0 50%}
.hdtitle{position:absolute;left:0;top:450px;width:1920px;text-align:center}
.hdtitle b{display:block;font-family:'HDB';font-weight:700;font-size:84px;letter-spacing:.22em;color:#fff;text-shadow:0 4px 20px rgba(0,0,0,.7)}
.hdtitle span{display:inline-block;margin-top:6px;padding:4px 26px;background:__R__;font-family:'HDB';font-weight:700;font-size:84px;letter-spacing:.22em;color:#fff}
""".replace("__N__", NAVY).replace("__B__", BLUE).replace("__R__", RED).replace("__S__", STARS)

THEME = {"accent": BLUE, "hl_h": "100%", "css": CSS,
         "faces": [("HDK", "Montserrat-Black.ttf", "900"), ("HDB", "Montserrat-ExtraBold.ttf", "800"), ("HDB", "Montserrat-Bold.ttf", "700")]}
