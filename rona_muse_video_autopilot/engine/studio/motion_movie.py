# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""MOVIE EXPLAINER theme ("movie"): film analysis, comparisons and breakdowns.
Built from the user's reference (breakdown in research/movie/BREAKDOWN.md): every clip is a shadowed card on a white or near-black stage
(often split white | black), bold caps captions, tiny tracked credits, red rubber stamps, blue numbers, checklists, line-expand cards.

Templates  T(ctx, t0, dur, **params):
  film_card    stage (white/black/split) + one clip card that opens from a thin line; caption, credit, chapter kicker, optional
               stamp / side number / side card / checklist / red bar - one call composes a whole beat
  split_pair   white left / black right, one card per side with captions and a title pill
  versus       white | black split, left title tracked ink, centre object image, right title red
  stamp        red outlined rotated word that slams onto a point (overlay "stamp" on any shot)
python -m studio.motion_movie -> projects/_motion_demo/movie/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random

W, H = 1920, 1080
RED, BLUE, PAPER, INK = "#D7262B", "#2F6CD8", "#FAFAFA", "#0E0E10"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return p.lower().endswith((".mp4", ".mov", ".webm"))


def _stage(ctx, t0, dur, kind):
    """kind: white | black | split (white left 34 %, black right) | split_r (black left, white right)"""
    cls = {"white": "mvw", "black": "mvb", "split": "mvs", "split_r": "mvsr"}[kind]
    return ctx.clip(f'<div class="{cls}"></div>', t0, dur, 10)


def _card(ctx, src, t0, dur, x, y, w, h, track=11, open_line=True):
    eid = ctx.uid("mc"); rel = ctx.media(src)
    box = f"left:{x}px;top:{y}px;width:{w}px;height:{h}px"
    if _vid(src):
        ctx.els.append(f'<div id="{eid}" class="clip mvcard" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" style="{box}">'
                       f'<video id="{eid}v" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" data-media-start="0.3" '
                       f'data-volume="0" muted playsinline src="{rel}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video></div>')
    else:
        ctx.els.append(f'<div id="{eid}" class="clip mvcard" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" style="{box}">'
                       f'<img src="{rel}" style="width:100%;height:100%;object-fit:cover"/></div>')
    if open_line:   # thin line -> card opens vertically; collapses back to a line at the end
        ctx.js.append(f'tl.fromTo("#{eid}",{{clipPath:"inset(49.6% 30% 49.6% 30%)"}},{{clipPath:"inset(49.6% 0% 49.6% 0%)",duration:0.25,ease:"power2.out"}},{t0:.3f});'
                      f'tl.to("#{eid}",{{clipPath:"inset(0% 0% 0% 0%)",duration:0.35,ease:"power3.out"}},{t0 + 0.25:.3f});'
                      f'tl.to("#{eid}",{{clipPath:"inset(49.6% 0% 49.6% 0%)",duration:0.25,ease:"power3.in"}},{t0 + dur - 0.3:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("#{eid}",{{scale:0.85,opacity:0}},{{scale:1,opacity:1,duration:0.4,ease:"back.out(1.6)"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{eid}",{{scale:1}},{{scale:1.025,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return eid


def _text(ctx, html, t0, dur, cls, x, y, w=None, center=False, delay=0.5, typing=False):
    M = _m()
    sty = f"left:{x}px;top:{y}px;" + (f"width:{w}px;" if w else "") + ("text-align:center;" if center else "")
    eid = ctx.clip(f'<div class="{cls}" style="{sty}">{html}</div>', t0, dur, 14)
    if typing:
        ctx.js.append(f'tl.fromTo("#{eid} .{cls}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.45,ease:"power2.out"}},{t0 + delay:.3f});')
    else:
        ctx.js.append(f'tl.fromTo("#{eid} .{cls}",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.35,ease:"power2.out"}},{t0 + delay:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)
    return eid


def stamp(ctx, t0, dur, text, x=1300, y=640, rot=-10, track=16):
    """red outlined rotated rubber stamp slams onto (x, y)"""
    M = _m()
    eid = ctx.clip(f'<div class="mvst" style="left:{x}px;top:{y}px;transform:rotate({rot}deg)">{M.esc(text.upper())}</div>', t0, dur, track)
    ctx.js.append(f'tl.fromTo("#{eid} .mvst",{{scale:2.2,opacity:0}},{{scale:1,opacity:1,duration:0.22,ease:"power4.in"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .mvst",{{x:-4}},{{x:0,duration:0.12,ease:"steps(3)"}},{t0 + 0.22:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def _number(ctx, t0, dur, value, label, x, y, color=BLUE):
    """blue number blurs in with digits rolling, small tracked label under it"""
    M = _m()
    s = str(value); m = __import__("re").match(r"^([^\d]*)([\d.,]+)(.*)$", s)
    pre, num, suf = (m.group(1), m.group(2), m.group(3)) if m else ("", s, "")
    fs = 150 if len(s) <= 4 else (120 if len(s) <= 6 else 96)
    eid = ctx.clip(f'<div class="mvnum" style="left:{x}px;top:{y}px;color:{color}"><b style="font-size:{fs}px">{M.esc(pre)}0{M.esc(suf)}</b><i>{M.esc(label.upper())}</i></div>', t0, dur, 15)
    raw = num.replace(",", ""); dec = len(raw.split(".")[1]) if "." in raw else 0
    ctx.js.append(f'tl.fromTo("#{eid} .mvnum b",{{opacity:0,filter:"blur(12px)"}},{{opacity:1,filter:"blur(0px)",duration:0.45}},{t0:.3f});'
                  f'(function(){{const e=document.querySelector("#{eid} .mvnum b");const o={{v:0}};tl.to(o,{{v:{raw},duration:0.7,ease:"power3.out",'
                  f'onUpdate:function(){{e.textContent="{pre}"+o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec}}})+"{suf}";}}}},{t0:.3f});}})();'
                  f'tl.fromTo("#{eid} .mvnum i",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.4}},{t0 + 0.5:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def film_card(ctx, t0, dur, src, caption="", credit="", chapter="", stage="white", title_spaced="",
              stamp_text=None, number=None, number_label="", side_img=None, side_caption="", side_bar="",
              checklist=None, check_title="", red_bar=""):
    """one composed beat: stage + main clip card (+ optional stamp, side number, side card, checklist, red bar)"""
    M = _m()
    _stage(ctx, t0, dur, stage)
    dark = stage in ("black",)
    compact = bool(number or side_img or checklist or red_bar)
    split = stage in ("split",)
    x, y, w, h = (760, 250, 1060, 600) if split else ((130, 250, 1060, 600) if compact else (430, 210, 1060, 600))
    sx = 90 if split else 1260                       # side column: white third on a split stage, right of the card otherwise
    dark = dark or split
    _card(ctx, src, t0, dur, x, y, w, h)
    tc = "#fff" if dark else INK
    if chapter:
        _text(ctx, M.esc(chapter.upper()), t0, dur, "mvkick", x, y - 52, w, True, 0.4)
    if title_spaced:
        eid = ctx.clip(f'<div class="mvts" style="left:{x}px;top:{y + h + 46}px;width:{w}px;color:{tc}">{M.esc(title_spaced.upper())}</div>', t0, dur, 14)
        ctx.js.append(f'tl.fromTo("#{eid} .mvts",{{letterSpacing:"0.9em",opacity:0}},{{letterSpacing:"0.5em",opacity:1,duration:0.8,ease:"power3.out"}},{t0 + 0.4:.3f});')
    elif caption:
        _text(ctx, M.esc(caption.upper()), t0, dur, "mvcapw" if dark else "mvcap", x, y + h + 32, w, True, 0.55, typing=True)
    if credit:
        _text(ctx, M.esc(credit.upper()), t0, dur, "mvcred", x, y + h + (96 if caption or title_spaced else 30), w, True, 0.8)
    if stamp_text:
        stamp(ctx, t0 + min(1.2, dur * 0.35), dur - min(1.2, dur * 0.35), stamp_text, x + w - 300, y + h - 120)
    if number is not None:
        _number(ctx, t0 + 0.7, dur - 0.7, number, number_label, sx - 40 if split else 1280, 380)
    if side_img:
        sid = _card(ctx, side_img, t0 + 0.9, dur - 0.9, sx, 300, 300, 420, track=12, open_line=False)
        if side_caption:
            _text(ctx, M.esc(side_caption.upper()), t0 + 0.9, dur - 0.9, "mvcaps", sx - 60, 740, 420, True, 0.3)
        if side_bar:
            _bar(ctx, t0 + 1.4, dur - 1.4, side_bar, sx, 800, 300)
    if checklist:
        if check_title:
            _text(ctx, M.esc(check_title.upper()), t0, dur, "mvkick2", sx, 330, 560, False, 0.5)
        items = "".join(f'<div class="mvck c{k}"><i></i><span>{M.esc(it)}</span></div>' for k, it in enumerate(checklist))
        eid = ctx.clip(f'<div class="mvcl" style="left:{sx}px;top:380px">{items}</div>', t0, dur, 15)
        for k in range(len(checklist)):
            a = t0 + 0.8 + k * 0.45
            ctx.js.append(f'tl.fromTo("#{eid} .c{k}",{{opacity:0,x:-10}},{{opacity:1,x:0,duration:0.25}},{a:.3f});'
                          f'tl.fromTo("#{eid} .c{k} i",{{backgroundColor:"rgba(47,108,216,0)"}},{{backgroundColor:"{BLUE}",duration:0.15}},{a + 0.2:.3f});')
        M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)
    if red_bar:
        _bar(ctx, t0 + 0.8, dur - 0.8, red_bar, sx, 520, 560 if not split else 520)


def _bar(ctx, t0, dur, text, x, y, w):
    """a red bar grows, then white tiny caps appear inside"""
    M = _m()
    eid = ctx.clip(f'<div class="mvbar" style="left:{x}px;top:{y}px;width:{w}px"><span>{M.esc(text.upper())}</span></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .mvbar",{{scaleX:0}},{{scaleX:1,duration:0.35,ease:"power3.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .mvbar span",{{opacity:0}},{{opacity:1,duration:0.2}},{t0 + 0.3:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


def split_pair(ctx, t0, dur, left, right, title=""):
    """white left half / black right half; left=(src, caption), right=(src, caption); optional black title pill at the seam"""
    M = _m()
    ctx.clip('<div class="mvhalf"></div>', t0, dur, 10)
    _card(ctx, left[0], t0, dur, 90, 330, 780, 440)
    _card(ctx, right[0], t0 + 0.35, dur - 0.35, 1050, 330, 780, 440, track=12)
    _text(ctx, M.esc(left[1].upper()), t0, dur, "mvcap", 90, 800, 780, True, 0.6)
    _text(ctx, M.esc(right[1].upper()), t0, dur, "mvcapw", 1050, 800, 780, True, 0.9)
    if title:
        _text(ctx, M.esc(title.upper()), t0, dur, "mvpill", 960 - 200, 200, 400, True, 1.2)


def versus(ctx, t0, dur, left_title, center_img, right_title, tag=""):
    """white | black split; tracked ink title left, centre object, red title right; optional black tag under the object"""
    M = _m()
    ctx.clip('<div class="mvhalf"></div>', t0, dur, 10)
    eid = ctx.clip(f'<div class="mvvl">{M.esc(left_title.upper())}</div><img class="mvvc" src="{ctx.media(center_img)}"/>'
                   f'<div class="mvvr">{M.esc(right_title.upper())}</div>' + (f'<div class="mvvt">{M.esc(tag.upper())}</div>' if tag else ""), t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .mvvc",{{y:-500,rotation:-200}},{{y:0,rotation:0,duration:0.8,ease:"bounce.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .mvvt",{{scaleX:0}},{{scaleX:1,duration:0.3}},{t0 + 0.8:.3f});'
                  f'tl.fromTo("#{eid} .mvvl",{{opacity:0,letterSpacing:"0.6em"}},{{opacity:1,letterSpacing:"0.22em",duration:0.7,ease:"power3.out"}},{t0 + 1.0:.3f});'
                  f'tl.fromTo("#{eid} .mvvr",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.35,ease:"power3.out"}},{t0 + 1.4:.3f});'
                  f'tl.to("#{eid} .mvvc",{{rotationY:360,duration:{max(dur - 2, 1):.2f},ease:"none"}},{t0 + 1.0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


CSS = """
html,body{font-family:'Mont',sans-serif}
.mvw{position:absolute;inset:0;background:__P__}
.mvb{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,#1C1C20 0%,__I__ 70%)}
.mvs{position:absolute;inset:0;background:linear-gradient(90deg,__P__ 0 34%,__I__ 34% 100%)}
.mvsr{position:absolute;inset:0;background:linear-gradient(90deg,__I__ 0 66%,__P__ 66% 100%)}
.mvhalf{position:absolute;inset:0;background:linear-gradient(90deg,__P__ 0 50%,__I__ 50% 100%)}
.mvcard{position:absolute;border-radius:14px;overflow:hidden;box-shadow:0 30px 60px rgba(0,0,0,.35),0 8px 18px rgba(0,0,0,.2);background:#000}
.mvkick{position:absolute;font-family:'InterV';font-weight:700;font-size:16px;letter-spacing:.32em;color:#8A8A90}
.mvkick2{position:absolute;font-family:'InterV';font-weight:700;font-size:18px;letter-spacing:.28em;color:#8A8A90}
.mvcap{position:absolute;font-family:'Mont';font-weight:900;font-size:36px;letter-spacing:.01em;color:__I__}
.mvcaps{position:absolute;font-family:'Mont';font-weight:900;font-size:26px;color:__I__;line-height:1.1}
.mvcapw{position:absolute;font-family:'Mont';font-weight:900;font-size:36px;letter-spacing:.01em;color:#fff}
.mvcred{position:absolute;font-family:'InterV';font-weight:700;font-size:15px;letter-spacing:.32em;color:#8A8A90}
.mvts{position:absolute;text-align:center;font-family:'Mont';font-weight:800;font-size:40px;letter-spacing:.5em}
.mvst{position:absolute;padding:6px 26px;border:7px solid __R__;border-radius:12px;color:__R__;background:rgba(255,255,255,.92);font-family:'Mont';
  font-weight:900;font-size:70px;letter-spacing:.02em;box-shadow:0 8px 24px rgba(0,0,0,.25)}
.mvnum{position:absolute;text-align:center;width:520px}
.mvnum b{display:block;font-family:'Mont';font-weight:900;font-size:150px;line-height:1}
.mvnum i{display:block;font-style:normal;font-family:'InterV';font-weight:800;font-size:20px;letter-spacing:.3em;color:#7A7A80;margin-top:12px}
.mvcl{position:absolute}.mvck{display:flex;align-items:center;gap:16px;margin:14px 0;font-family:'Mont';font-weight:700;font-size:34px;color:__I__}
.mvck i{width:30px;height:30px;border-radius:6px;border:3px solid __B__;display:block;position:relative}
.mvck i::after{content:"";position:absolute;left:7px;top:1px;width:8px;height:15px;border:solid #fff;border-width:0 4px 4px 0;transform:rotate(45deg)}
.mvbar{position:absolute;height:44px;background:__R__;transform-origin:0 50%;display:flex;align-items:center;justify-content:center}
.mvbar span{font-family:'InterV';font-weight:800;font-size:18px;letter-spacing:.2em;color:#fff}
.mvpill{position:absolute;background:__I__;color:#fff;font-family:'Mont';font-weight:800;font-size:26px;padding:10px 0;border-radius:6px;box-shadow:0 10px 24px rgba(0,0,0,.4)}
.mvvl{position:absolute;left:140px;top:450px;width:600px;font-family:'Mont';font-weight:800;font-size:64px;line-height:1.15;color:__I__;letter-spacing:.22em}
.mvvc{position:absolute;left:810px;top:390px;width:300px;height:300px;object-fit:contain;filter:drop-shadow(0 20px 30px rgba(0,0,0,.45))}
.mvvr{position:absolute;left:1200px;top:430px;width:620px;font-family:'Anton';font-size:150px;line-height:1;color:__R__;letter-spacing:.02em}
.mvvt{position:absolute;left:860px;top:730px;width:200px;background:__I__;color:#fff;font-family:'Mont';font-weight:800;font-size:24px;text-align:center;
  padding:8px 0;border-radius:6px;box-shadow:0 0 0 2px rgba(255,255,255,.6)}
""".replace("__P__", PAPER).replace("__I__", INK).replace("__R__", RED).replace("__B__", BLUE)

THEME = {"accent": RED, "hl_h": "100%", "faces": [("Anton", "Anton-Regular.ttf", "400"), ("InterV", "Inter.ttf", "100 900")], "css": CSS}


def demo():
    """python -m studio.motion_movie -> projects/_motion_demo/movie/hf"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "movie", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="movie")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    t = 0.0
    film_card(ctx, t, 4.5, S("m_notld1.mp4"), title_spaced="Night of the living dead", stamp_text="A lie"); t += 4.5
    film_card(ctx, t, 5.0, S("m_det2.mp4"), caption="Takes the blame", credit="Detour · 1945", side_img=S("st_m_det3.jpg"),
              side_caption="The hitchhiker", side_bar="1 car · 2 strangers"); t += 5.0
    film_card(ctx, t, 4.5, S("m_gen1.mp4"), chapter="Chapter 1 · The chase", caption="Stealing the train", credit="The General · 1926",
              number=6, number_label="minutes"); t += 4.5
    split_pair(ctx, t, 5.0, (S("m_nosf2.mp4"), "Nosferatu"), (S("m_met1.mp4"), "Metropolis"), title="Silent horror vs silent sci-fi"); t += 5.0
    versus(ctx, t, 5.0, "Nosferatu", S("st_m_met1.jpg"), "Metropolis", tag="1922 vs 1927"); t += 5.0
    film_card(ctx, t, 5.5, S("m_met2.mp4"), caption="The biggest lie in the film", stage="split", checklist=["The city", "The machine", "The robot", "The flood"],
              check_title="A plan for everything"); t += 5.5
    film_card(ctx, t, 4.5, S("m_notld2.mp4"), caption="Trapped on purpose", stage="black", red_bar="One house · seven strangers"); t += 4.5
    film_card(ctx, t, 4.5, S("m_gen2.mp4"), caption="Something's gone wrong", credit="(it hasn't)", stamp_text="Planned", number="$750K",
              number_label="budget · a record in 1926"); t += 4.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[movie] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
