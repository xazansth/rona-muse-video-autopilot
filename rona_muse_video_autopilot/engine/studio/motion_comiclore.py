# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""COMIC LORE theme ("comiclore"): comic-book lore explainers - character origins, "the 10 deadliest villains", power rankings.
Breakdown: research/fmt3/BREAKDOWN.md (two 28-min comic explainer videos, ~8 s shots).
Look: a pale grey collage of faded comic pages (library/comiclore/paper.jpg, generated - no copied art) behind comic panels
shown as white-bordered cards with a soft shadow that drift slowly; white comic lettering with a heavy black outline
(Bangers); a chapter badge top-left; full-screen panels that pan; ranking cards "#10" with a cut-out character and the name.

Templates  T(ctx, t0, dur, **params)      (all draw the paper stage themselves unless noted)
  cl_panel    one comic panel / page / cover as a card on the paper, slow drift + push; optional caption under it
  cl_full     full-screen panel with a slow pan (left/right/up/down) - for splash pages and wide panels
  cl_pair     two panels side by side, the second lands a beat later
  cl_tilt     a card swings in on a 3D tilt and settles (scene changes, "meanwhile")
  cl_tear     a panel rips open from the centre like torn paper
  cl_title    statement card: big comic lettering alone on the paper ("GALACTUS QUICKLY REALIZED ...")
  cl_rank     ranking: "#10" top-left, a cut-out character (transparent PNG) rises in the centre, the name lands under it
  cl_caption  overlay (no stage): a comic-lettering caption on top of whatever is on screen (a name, "SIXTH COSMOS")
  cl_badge    overlay (no stage): chapter badge top-left - small cover thumbnail + label - keep it on for the whole chapter
  cl_sfx      overlay (no stage): a sound-effect word pops and shakes ("BOOM!", "KRAKA-THOOM!")
python -m studio.motion_comiclore -> projects/_motion_demo/comiclore/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

W, H = 1920, 1080
YEL, RED = "#FFD43B", "#E8312F"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPER = os.path.join(ROOT, "library", "comiclore", "paper.jpg")


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return str(p).lower().endswith((".mp4", ".mov", ".webm"))


def _med(ctx, src, t0, dur, track=12, cls=""):
    rel = ctx.media(src)
    if _vid(src):
        return (f'<video id="{ctx.uid("clv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="0.3" data-volume="0" muted playsinline src="{rel}"></video>')
    return f'<img class="{cls}" src="{rel}"/>'


def _paper(ctx, rel=None):
    return f'<div class="clpaper" style="background-image:url({rel or ctx.media(PAPER)})"></div>' if os.path.exists(PAPER) else '<div class="clpaper"></div>'


def _ratio(src):
    try:
        from PIL import Image
        if not _vid(src):
            w, h = Image.open(src).size
            return w / h
    except Exception:
        pass
    return 16 / 9


def _box(src, maxw=1180, maxh=860):
    r = _ratio(src)
    w, h = (maxw, maxw / r) if maxw / r <= maxh else (maxh * r, maxh)
    return int(w), int(h)


def _letters(M, text):
    return M.esc(text.upper())


def _out(ctx, eid, t0, dur, d=0.35):
    _m().exit_fade(ctx, f"#{eid}", t0 + dur, d=d)


def _cap_html(M, text, y=860):
    return f'<div class="clcap" style="top:{y}px">{_letters(M, text)}</div>' if text else ""


def _cap_js(ctx, eid, t):
    ctx.js.append(f'tl.fromTo("#{eid} .clcap",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2.4)"}},{t:.3f});')


# ================================================================================================ STAGES
def cl_panel(ctx, t0, dur, img, caption="", drift="up", maxw=1180, maxh=860):
    """one panel / page / cover as a white-bordered card on the paper, slow drift + push; optional caption"""
    M = _m()
    w, h = _box(img, maxw, maxh)
    x, y = (W - w) // 2, (H - h) // 2
    eid = ctx.clip(f'{_paper(ctx)}<div class="clcard" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{_med(ctx, img, t0, dur, 13)}</div>'
                   + _cap_html(M, caption, min(y + h - 120, 880)), t0, dur, 10)
    dx, dy = {"up": (0, -26), "down": (0, 26), "left": (-36, 0), "right": (36, 0)}.get(drift, (0, -26))
    ctx.js.append(f'tl.fromTo("#{eid} .clcard",{{opacity:0,scale:.92,y:20}},{{opacity:1,scale:1,y:0,duration:0.45,ease:"power3.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .clcard",{{x:{dx},y:{dy},scale:1.05,duration:{dur:.2f},ease:"none"}},{t0 + 0.45:.3f});')
    if caption:
        _cap_js(ctx, eid, t0 + 0.6)
    _out(ctx, eid, t0, dur, 0.25)


def cl_full(ctx, t0, dur, img, pan="right", caption=""):
    """full-screen panel with a slow pan - splash pages and wide panels"""
    M = _m()
    sx, sy = {"right": ("-6%", "0%"), "left": ("6%", "0%"), "up": ("0%", "6%"), "down": ("0%", "-6%")}.get(pan, ("-6%", "0%"))
    eid = ctx.clip(f'<div class="clfull">{_med(ctx, img, t0, dur, 12)}</div>' + _cap_html(M, caption), t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .clfull img,#{eid} .clfull video",{{scale:1.16,xPercent:0,yPercent:0}},'
                  f'{{scale:1.16,xPercent:{sx[:-1]},yPercent:{sy[:-1]},duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                  f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:0.3}},{t0:.3f});')
    if caption:
        _cap_js(ctx, eid, t0 + 0.5)
    _out(ctx, eid, t0, dur, 0.25)


def cl_pair(ctx, t0, dur, img_a, img_b, caption=""):
    """two panels side by side on the paper; the second lands a beat later"""
    M = _m()
    cards = ""
    for k, src in enumerate((img_a, img_b)):
        w, h = _box(src, 780, 800)
        x = (480 if k == 0 else 1440) - w // 2
        cards += f'<div class="clcard c{k}" style="left:{x}px;top:{(H - h) // 2}px;width:{w}px;height:{h}px">{_med(ctx, src, t0, dur, 13)}</div>'
    eid = ctx.clip(f'{_paper(ctx)}{cards}' + _cap_html(M, caption), t0, dur, 10)
    for k in range(2):
        ctx.js.append(f'tl.fromTo("#{eid} .c{k}",{{opacity:0,y:40,rotation:{-3 if k else 3}}},{{opacity:1,y:0,rotation:0,duration:0.45,ease:"power3.out"}},{t0 + k * 0.7:.3f});'
                      f'tl.to("#{eid} .c{k}",{{y:{-18 if k else 18},duration:{dur:.2f},ease:"none"}},{t0 + 0.45 + k * 0.7:.3f});')
    if caption:
        _cap_js(ctx, eid, t0 + 1.3)
    _out(ctx, eid, t0, dur, 0.25)


def cl_tilt(ctx, t0, dur, img, caption=""):
    """a card swings in on a 3D tilt (perspective), then settles flat and drifts"""
    M = _m()
    w, h = _box(img, 1400, 820)
    eid = ctx.clip(f'{_paper(ctx)}<div class="clpersp"><div class="clcard" style="left:{(W - w) // 2}px;top:{(H - h) // 2}px;width:{w}px;height:{h}px">'
                   f'{_med(ctx, img, t0, dur, 13)}</div></div>' + _cap_html(M, caption), t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .clcard",{{rotationY:-38,rotationX:12,x:260,opacity:0}},{{rotationY:0,rotationX:0,x:0,opacity:1,duration:0.9,ease:"power3.out"}},{t0:.3f});'
                  f'tl.to("#{eid} .clcard",{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0 + 0.9:.3f});')
    if caption:
        _cap_js(ctx, eid, t0 + 1.0)
    _out(ctx, eid, t0, dur, 0.25)


def cl_tear(ctx, t0, dur, img, caption=""):
    """the panel rips open from the centre like torn paper, revealing the art"""
    M = _m()
    w, h = _box(img, 1500, 860)
    eid = ctx.clip(f'{_paper(ctx)}<div class="cltear" style="left:{(W - w) // 2}px;top:{(H - h) // 2}px;width:{w}px;height:{h}px">'
                   f'{_med(ctx, img, t0, dur, 13)}</div>' + _cap_html(M, caption), t0, dur, 10)
    closed = "polygon(49% 0,51% 0,52% 20%,49% 40%,52% 60%,49% 80%,51% 100%,49% 100%,48% 80%,51% 60%,48% 40%,51% 20%)"
    open_ = "polygon(0 0,100% 0,100% 20%,100% 40%,100% 60%,100% 80%,100% 100%,0 100%,0 80%,0 60%,0 40%,0 20%)"
    ctx.js.append(f'tl.fromTo("#{eid} .cltear",{{clipPath:"{closed}"}},{{clipPath:"{open_}",duration:0.8,ease:"power3.inOut"}},{t0 + 0.1:.3f});'
                  f'tl.to("#{eid} .cltear",{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    if caption:
        _cap_js(ctx, eid, t0 + 0.9)
    _out(ctx, eid, t0, dur, 0.25)


def cl_title(ctx, t0, dur, text):
    """statement card: big comic lettering alone on the paper, word by word"""
    M = _m()
    words = "".join(f'<span class="w{k}">{M.esc(w.upper())}</span> ' for k, w in enumerate(text.split()))
    eid = ctx.clip(f'{_paper(ctx)}<div class="cltitle">{words}</div>', t0, dur, 10)
    n = len(text.split())
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{eid} .w{k}",{{opacity:0,scale:1.4}},{{opacity:1,scale:1,duration:0.22,ease:"back.out(2.5)"}},{t0 + 0.2 + k * min(0.16, 1.6 / n):.3f});')
    _out(ctx, eid, t0, dur, 0.25)


def cl_rank(ctx, t0, dur, num, cutout, name):
    """ranking: '#10' top-left, the cut-out character rises in the centre, the name lands under it"""
    M = _m()
    eid = ctx.clip(f'{_paper(ctx)}<div class="clnum">#{M.esc(str(num))}</div><div class="clcut">{_med(ctx, cutout, t0, dur, 13)}</div>'
                   f'<div class="clname">{_letters(M, name)}</div>', t0, dur, 10)
    ctx.js.append(f'tl.fromTo("#{eid} .clnum",{{opacity:0,scale:2,rotation:-12}},{{opacity:1,scale:1,rotation:0,duration:0.4,ease:"back.out(2)"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .clcut",{{opacity:0,y:120}},{{opacity:1,y:0,duration:0.6,ease:"power3.out"}},{t0 + 0.3:.3f});'
                  f'tl.to("#{eid} .clcut",{{scale:1.05,duration:{dur:.2f},ease:"none"}},{t0 + 0.9:.3f});'
                  f'tl.fromTo("#{eid} .clname",{{opacity:0,scale:1.4}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2.4)"}},{t0 + 0.9:.3f});')
    _out(ctx, eid, t0, dur, 0.3)


# ================================================================================================ OVERLAYS
def cl_caption(ctx, t0, dur, text, y=860):
    """comic-lettering caption on top of whatever is on screen"""
    M = _m()
    eid = ctx.clip(_cap_html(M, text, y), t0, dur, 18)
    if y >= 840:                                    # (Rona Muse patch) a label on the subtitles' line: no captions
        try:                                        # under it (hf_build._caps_off), as Discovery's karaoke
            ctx.caps_off = list(getattr(ctx, "caps_off", None) or []) + [(t0, t0 + dur)]
        except AttributeError:
            pass
    _cap_js(ctx, eid, t0 + 0.1)
    _out(ctx, eid, t0, dur, 0.2)


def cl_badge(ctx, t0, dur, img, label):
    """chapter badge top-left: small cover thumbnail + label; keep it on for the whole chapter"""
    M = _m()
    eid = ctx.clip(f'<div class="clbadge"><div class="clthumb">{_med(ctx, img, t0, dur, 19)}</div><span>{_letters(M, label)}</span></div>', t0, dur, 19)
    ctx.js.append(f'tl.fromTo("#{eid} .clbadge",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.4,ease:"power3.out"}},{t0:.3f});')
    _out(ctx, eid, t0, dur, 0.3)


def cl_sfx(ctx, t0, dur, word, x=1250, y=260, rot=-8):
    """a sound-effect word pops and shakes"""
    M = _m()
    eid = ctx.clip(f'<div class="clsfx" style="left:{x}px;top:{y}px;transform:rotate({rot}deg)">{_letters(M, word)}</div>', t0, dur, 18)
    ctx.js.append(f'tl.fromTo("#{eid} .clsfx",{{opacity:0,scale:.2}},{{opacity:1,scale:1,duration:0.25,ease:"back.out(3)"}},{t0:.3f});'
                  f'tl.to("#{eid} .clsfx",{{x:"+=6",yoyo:true,repeat:5,duration:0.05}},{t0 + 0.25:.3f});')
    _out(ctx, eid, t0, dur, 0.2)


CSS = """
.clpaper{position:absolute;inset:0;background:#ECECEC center/cover no-repeat}
.clcard{position:absolute;background:#fff;padding:7px;box-sizing:border-box;box-shadow:0 18px 40px rgba(0,0,0,.28),0 3px 8px rgba(0,0,0,.18)}
.clcard img,.clcard video{width:100%;height:100%;object-fit:cover;display:block}
.clpersp{position:absolute;inset:0;perspective:1600px}
.clfull{position:absolute;inset:0;overflow:hidden;background:#000}
.clfull img,.clfull video{width:100%;height:100%;object-fit:cover}
.cltear{position:absolute;box-shadow:0 18px 40px rgba(0,0,0,.25)}
.cltear img,.cltear video{width:100%;height:100%;object-fit:cover}
.clcap,.cltitle,.clname,.clnum,.clsfx{font-family:'CLB';color:#fff;letter-spacing:.02em;
  -webkit-text-stroke:3px #111;paint-order:stroke fill;text-shadow:0 5px 0 #111,0 8px 18px rgba(0,0,0,.35)}
.clcap{position:absolute;left:0;right:0;text-align:center;font-size:88px;line-height:1}
.cltitle{position:absolute;left:180px;right:180px;top:50%;transform:translateY(-50%);text-align:center;font-size:126px;line-height:1.02}
.cltitle span{display:inline-block}
.clnum{position:absolute;left:70px;top:40px;font-size:150px;line-height:1}
.clcut{position:absolute;left:0;right:0;top:70px;height:820px;text-align:center}
.clcut img,.clcut video{height:100%;filter:drop-shadow(0 18px 30px rgba(0,0,0,.35))}
.clname{position:absolute;left:0;right:0;top:860px;text-align:center;font-size:96px}
.clbadge{position:absolute;left:34px;top:30px;width:150px;text-align:center}
.clthumb{width:120px;height:120px;margin:0 auto;background:#fff;padding:4px;box-shadow:0 6px 14px rgba(0,0,0,.3)}
.clthumb img,.clthumb video{width:100%;height:100%;object-fit:cover;display:block}
.clbadge span{display:block;margin-top:8px;font-family:'CLB';font-size:24px;color:#fff;-webkit-text-stroke:1.5px #111;paint-order:stroke fill}
.clsfx{position:absolute;font-size:150px;color:__A__;text-shadow:0 7px 0 #111}
"""

THEME = {"accent": YEL, "hl_h": "100%", "css": CSS, "faces": [("CLB", "Bangers-Regular.ttf", "400")]}


def demo():
    """python -m studio.motion_comiclore -> projects/_motion_demo/comiclore/hf (every template once, public-domain Golden Age comics)"""
    import shutil
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "comiclore", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="comiclore")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "comiclore_src", f)
    t = 0.0

    def add(fn, d, *a, **k):
        nonlocal t
        fn(ctx, t, d, *a, **k); t += d
    cl_badge(ctx, 0, 21.5, S("c03.jpg"), "The Origin")
    add(cl_title, 3.5, "Before the stars, there was one world")
    add(cl_panel, 4.5, S("c03.jpg"), caption="The Red Comet")
    add(cl_full, 4.5, S("wide1.jpg"), pan="right")
    add(cl_pair, 5.0, S("c01.jpg"), S("c05.jpg"), caption="Two rivals")
    cl_sfx(ctx, t + 0.8, 2.2, "Kraka-thoom!")
    add(cl_tilt, 4.0, S("wide2.jpg"))
    cl_badge(ctx, t, 13.0, S("c04.jpg"), "The Deadliest")
    add(cl_rank, 4.5, 10, S("cut1.png"), "Samson")
    add(cl_tear, 4.0, S("c04.jpg"), caption="The giant killer")
    add(cl_panel, 4.5, S("c06.jpg"), drift="left")
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[comiclore] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
