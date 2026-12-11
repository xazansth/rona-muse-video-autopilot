# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""TOP LIST theme ("insolite"): top 10-20 videos about unusual things (vehicles, gadgets, places, inventions).
Built from the user's reference (breakdown in research/insolite/BREAKDOWN.md): footage-first, whip-blur cuts, a polaroid
item card for every entry of the list, yellow fact boxes, source tags on every clip, waving flags, money rain, crumpled-paper
galleries, a sepia teaser strip and a split-grid cold open.

Templates  T(ctx, t0, dur, **params):
  item_card     polaroid photo + caption on the glitchy dark data stage (one per list entry); optional rank stamp
  teaser_strip  sepia burned-edge frames of upcoming items slide past (after the cold open)
  split_grid    2x2 grid of four clips/images (cold open energy)
  paper_slides  footage cards on crumpled white paper, whipping in/out sideways (mini gallery)
  fact_box      yellow box grows from a thin bar, text types in (overlay "fact")
  source_tag    "▶ CHANNEL" credit, top-left (auto from sources.json when plan "credit_tags": true)
  flag_badge    rounded waving flag pops in (overlay "flag", ISO country code)
  money_rain    tumbling bills (overlay "money")
  whip          horizontal motion-blur whip between two elements (shot "transition": "whip")
  flash_in      white flash
python -m studio.motion_insolite -> projects/_motion_demo/insolite/hf
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random

W, H = 1920, 1080
YEL, INK, CYAN = "#FFE14D", "#111111", "#25D8FF"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "library", "insolite")


def _m():
    from studio import motion as M
    return M


def _vid(p):
    return p.lower().endswith((".mp4", ".mov", ".webm"))


# ------------------------------------------------------------------------------------------------ generated textures
def _asset(name):
    os.makedirs(ASSETS, exist_ok=True)
    p = os.path.join(ASSETS, name)
    if os.path.exists(p):
        return p
    import numpy as np
    from PIL import Image, ImageFilter
    rnd = np.random.default_rng(7)
    if name == "paper.jpg":                      # crumpled white paper: smoothed noise lit from the top-left
        h = np.zeros((H, W))
        for s, a in ((180, 1.0), (60, 0.6), (18, 0.25)):
            n = Image.fromarray((rnd.random((H // s + 2, W // s + 2)) * 255).astype("uint8")).resize((W, H), Image.BICUBIC)
            h += np.asarray(n, float) / 255 * a
        gy, gx = np.gradient(h)
        shade = 0.5 + (gx * -1.0 + gy * -1.0) * 9
        shade = np.clip(shade, 0, 1)
        img = (232 + (shade - 0.5) * 46).clip(0, 255).astype("uint8")
        Image.fromarray(img).convert("RGB").filter(ImageFilter.GaussianBlur(0.6)).save(p, quality=90)
    elif name == "burn.png":                     # cream frame with burned, torn inner edge (sepia teaser)
        w, h = 900, 600
        a = np.zeros((h, w)); yy, xx = np.mgrid[0:h, 0:w]
        d = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(float)
        noise = np.asarray(Image.fromarray((rnd.random((h // 6, w // 6)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255
        edge = 34 + noise * 26
        frame = (d < edge)
        burn = (d >= edge) & (d < edge + 10 + noise * 12)
        rgba = np.zeros((h, w, 4), "uint8")
        rgba[frame] = (226, 214, 188, 255)
        rgba[burn] = (70, 48, 28, 230)
        Image.fromarray(rgba, "RGBA").filter(ImageFilter.GaussianBlur(0.8)).save(p)
    elif name == "bill.png":                     # stylised banknote for the money rain
        w, h = 300, 128
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 6, fill=(214, 226, 200, 255), outline=(98, 128, 92, 255), width=3)
        d.rounded_rectangle((10, 10, w - 11, h - 11), 4, outline=(130, 158, 120, 255), width=2)
        d.ellipse((w // 2 - 34, 22, w // 2 + 34, h - 22), fill=(176, 196, 160, 255), outline=(98, 128, 92, 255), width=2)
        for x in (24, w - 64):
            d.text((x, 16), "100", fill=(70, 100, 66, 255))
            d.text((x, h - 34), "100", fill=(70, 100, 66, 255))
        im.save(p)
    return p


def flag_file(code):
    """ISO 3166 alpha-2 -> cached PNG from flagcdn.com"""
    code = code.lower()
    d = os.path.join(ASSETS, "flags"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, code + ".png")
    if not os.path.exists(p) or not os.path.getsize(p):   # (an empty file = a download that broke off: fetched again)
        try:
            import truststore; truststore.inject_into_ssl()
        except ImportError:
            pass
        import urllib.request
        with urllib.request.urlopen(f"https://flagcdn.com/w640/{code}.png", timeout=20) as r:
            data = r.read()
        open(p + ".part", "wb").write(data)          # written whole, then swapped in: a timeout never leaves a 0-byte flag
        os.replace(p + ".part", p)                   # that the next render uses without a word
    return p


# ------------------------------------------------------------------------------------------------ stages
def data_stage(ctx, t0, dur, seed=5):
    """dark navy stage, flickering vertical cyan glitch streaks near the edges, drifting dust"""
    rnd = random.Random(seed)
    streaks = ""
    for k in range(14):
        x = rnd.choice([rnd.randint(20, 260), rnd.randint(1660, 1900)])
        streaks += (f'<i class="ist s{k}" style="left:{x}px;top:{rnd.randint(-200, 600)}px;height:{rnd.randint(200, 700)}px;'
                    f'width:{rnd.choice([3, 4, 6, 8])}px;opacity:{rnd.uniform(.25, .8):.2f}"></i>')
    dust = "".join(f'<b class="idu" style="left:{rnd.randint(0, W)}px;top:{rnd.randint(0, H)}px;width:{rnd.choice([2, 2, 3, 4])}px;'
                   f'height:{rnd.choice([2, 2, 3, 4])}px;opacity:{rnd.uniform(.2, .7):.2f}"></b>' for _ in range(70))
    eid = ctx.clip(f'<div class="istage">{streaks}{dust}<div class="ivig"></div></div>', t0, dur, 10)
    for k in range(14):
        ctx.js.append(f'tl.fromTo("#{eid} .s{k}",{{y:0}},{{y:{rnd.randint(-160, 160)},duration:{dur:.2f},ease:"none"}},{t0:.3f});'
                      f'tl.to("#{eid} .s{k}",{{opacity:0.05,duration:0.08,repeat:{int(dur * 2)},yoyo:true,ease:"steps(1)"}},{t0 + rnd.uniform(0, .4):.3f});')
    ctx.js.append(f'tl.fromTo("#{eid} .idu",{{y:0,x:0}},{{y:-60,x:30,duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return eid


# ------------------------------------------------------------------------------------------------ item card
def item_card(ctx, t0, dur, img, caption, rank=None, tilt=None, seed=3):
    """the entry card for one list item: polaroid drops in tilted and blurred, settles, holds, slow push"""
    M = _m()
    data_stage(ctx, t0, dur, seed)
    r = tilt if tilt is not None else random.Random(seed).choice([-6, -4, 4, 6])
    stamp = f'<div class="irank">#{M.esc(str(rank))}</div>' if rank is not None else ""
    eid = ctx.clip(f'<div class="ipol" style="--r:{r}deg"><div class="ipi"><img src="{ctx.media(img)}"/></div>'
                   f'<div class="ipc">{M.esc(caption.upper())}</div>{stamp}</div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .ipol",{{scale:0.55,opacity:0,filter:"blur(14px)",rotation:{r * 2.5}}},'
                  f'{{scale:1,opacity:1,filter:"blur(0px)",rotation:{r},duration:0.55,ease:"back.out(1.5)"}},{t0 + 0.05:.3f});'
                  f'tl.to("#{eid} .ipol",{{scale:1.05,duration:{dur - 0.6:.2f},ease:"none"}},{t0 + 0.6:.3f});'
                  f'tl.fromTo("#{eid} .irank",{{scale:2.6,opacity:0,rotation:-20}},{{scale:1,opacity:1,rotation:-8,duration:0.35,ease:"power4.in"}},{t0 + 0.6:.3f});')
    flash_in(ctx, t0, 0.25)
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.2)


# ------------------------------------------------------------------------------------------------ teaser strip
def teaser_strip(ctx, t0, dur, imgs):
    """sepia burned-edge frames of the upcoming items slide right-to-left past the camera, slow push"""
    if not imgs:                                     # every item card found nothing: no empty full-screen stage over the shot
        return
    M = _m()
    burn = ctx.media(_asset("burn.png"))
    n = len(imgs); step = 1020
    cards = "".join(f'<div class="itz" style="left:{560 + k * step}px"><img class="itp" src="{ctx.media(im)}"/><img class="itb" src="{burn}"/></div>'
                    for k, im in enumerate(imgs))
    eid = ctx.clip(f'<div class="itzs"></div><div class="itrack">{cards}</div><div class="ivig"></div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .itrack",{{x:200}},{{x:{-step * max(n - 1, 1) - 120},duration:{dur:.2f},ease:"power1.inOut"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .itrack",{{scale:1.12}},{{scale:1,duration:{dur:.2f},ease:"none",transformOrigin:"50% 50%"}},{t0:.3f});'
                  f'tl.fromTo("#{eid}",{{opacity:0}},{{opacity:1,duration:0.3}},{t0:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.25)


# ------------------------------------------------------------------------------------------------ split grid
def split_grid(ctx, t0, dur, srcs):
    """2x2 grid of four clips or images, cells pop in one by one"""
    M = _m()
    pos = [(0, 0), (960, 0), (0, 540), (960, 540)]
    ctx.clip('<div style="position:absolute;inset:0;background:#000"></div>', t0, dur, 10)   # first: later DOM draws on top
    ids = []
    for k, (src, (x, y)) in enumerate(zip(srcs[:4], pos)):
        eid = ctx.uid("ig"); rel = ctx.media(src)
        box = f"position:absolute;left:{x + 4}px;top:{y + 4}px;width:952px;height:532px;overflow:hidden"
        if _vid(src):
            ctx.els.append(f'<video id="{eid}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{11 + k}" '
                           f'data-media-start="0.3" data-volume="0" muted playsinline src="{rel}" style="{box};object-fit:cover"></video>')
        else:
            ctx.els.append(f'<div id="{eid}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{11 + k}" style="{box}">'
                           f'<img src="{rel}" style="width:100%;height:100%;object-fit:cover"/></div>')
        ctx.js.append(f'tl.fromTo("#{eid}",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:"power3.out"}},{t0 + k * 0.12:.3f});')
        ids.append(eid)


# ------------------------------------------------------------------------------------------------ paper slides
def paper_slides(ctx, t0, dur, srcs, caption_box=None):
    """crumpled white paper; each footage card whips in from the right, holds, whips out left (motion blur)"""
    M = _m()
    ctx.clip(f'<div class="ipap" style="background-image:url({ctx.media(_asset("paper.jpg"))})"></div>', t0, dur, 10)
    n = len(srcs); per = dur / n
    for k, src in enumerate(srcs):
        a = t0 + k * per; eid = ctx.uid("ips"); rel = ctx.media(src)
        box = "position:absolute;left:240px;top:150px;width:1440px;height:810px;box-shadow:0 26px 60px rgba(0,0,0,.35);object-fit:cover"
        if _vid(src):
            ctx.els.append(f'<video id="{eid}" class="clip" data-start="{a:.3f}" data-duration="{per + 0.3:.3f}" data-track-index="{11 + k % 2}" '
                           f'data-media-start="0.3" data-volume="0" muted playsinline src="{rel}" style="{box}"></video>')
        else:
            ctx.els.append(f'<div id="{eid}" class="clip" data-start="{a:.3f}" data-duration="{per + 0.3:.3f}" data-track-index="{11 + k % 2}" '
                           f'style="{box};overflow:hidden"><img src="{rel}" style="width:100%;height:100%;object-fit:cover"/></div>')
        ctx.js.append(f'tl.fromTo("#{eid}",{{x:{1500 if k else 0},scale:{1 if k else 1.34},filter:"blur({20 if k else 0}px)"}},'
                      f'{{x:0,scale:1,filter:"blur(0px)",duration:{0.35 if k else 0.6},ease:"power3.out"}},{a:.3f});'
                      + (f'tl.to("#{eid}",{{x:-1700,filter:"blur(22px)",duration:0.3,ease:"power3.in"}},{a + per - 0.05:.3f});' if k < n - 1 else ""))
    if caption_box:
        fact_box(ctx, t0 + 0.8, dur - 1.0, caption_box, x=280, y=870)


# ------------------------------------------------------------------------------------------------ overlays
def fact_box(ctx, t0, dur, text, x=110, y=905):
    """yellow box born as a thin bar, grows right while the text types letter by letter"""
    M = _m()
    letters = "".join(f'<span class="ifl">{"&nbsp;" if c == " " else M.esc(c)}</span>' for c in text.upper())
    eid = ctx.clip(f'<div class="ifb" style="left:{x}px;top:{y}px"><div class="ifbt">{letters}</div></div>', t0, dur, 15)
    if y >= 840:                                    # (Rona Muse patch) a label on the subtitles' line: no captions
        try:                                        # under it (hf_build._caps_off), as Discovery's karaoke
            ctx.caps_off = list(getattr(ctx, "caps_off", None) or []) + [(t0, t0 + dur)]
        except AttributeError:
            pass
    n = max(len(text), 1)
    ctx.js.append(f'tl.fromTo("#{eid} .ifb",{{clipPath:"inset(0 calc(100% - 10px) 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{0.18 + n * 0.035:.2f},ease:"power2.out"}},{t0:.3f});'
                  f'tl.fromTo("#{eid} .ifl",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.12,stagger:0.035,ease:"power2.out"}},{t0 + 0.12:.3f});'
                  f'tl.set("#{eid} .ifb",{{opacity:0}},{t0 + dur - 0.02:.3f});')


def source_tag(ctx, t0, dur, channel):
    """▶ CHANNEL credit top-left, like a YouTube clip credit"""
    M = _m()
    eid = ctx.clip(f'<div class="isrc"><i><svg viewBox="0 0 24 24"><path d="M9 7l8 5-8 5z" fill="#fff"/></svg></i>{M.esc(channel.upper()[:34])}</div>', t0, dur, 16)
    ctx.js.append(f'tl.fromTo("#{eid} .isrc",{{opacity:0}},{{opacity:1,duration:0.15}},{t0:.3f});')


def flag_badge(ctx, t0, dur, country, x=1580, y=720):
    """rounded flag pops in and waves (vertical strips moving on a sine)"""
    M = _m()
    try:
        rel = ctx.media(flag_file(country))
    except Exception as e:                           # noqa: BLE001 - no internet / no such flag at render time: the part builds
        print(f"[motion] flag {country!r} skipped ({str(e)[:80]})")   # without the badge (it failed the whole render)
        return
    n = 16; w, h = 300, 200
    strips = "".join(f'<i class="iff f{k}" style="left:{k * w / n:.1f}px;width:{w / n + 1:.1f}px;background:url({rel}) -{k * w / n:.1f}px 0/{w}px {h}px"></i>'
                     for k in range(n))
    eid = ctx.clip(f'<div class="ifg" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{strips}<div class="ifsh"></div></div>', t0, dur, 15)
    ctx.js.append(f'tl.fromTo("#{eid} .ifg",{{scale:0,rotation:-12}},{{scale:1,rotation:0,duration:0.45,ease:"back.out(2.2)"}},{t0:.3f});')
    cycles = max(1, int(dur / 0.9))
    for k in range(n):
        ctx.js.append(f'tl.fromTo("#{eid} .f{k}",{{y:-7}},{{y:7,duration:0.45,ease:"sine.inOut",repeat:{cycles * 2 - 1},yoyo:true}},{t0 + k * 0.04:.3f});')
    ctx.js.append(f'tl.to("#{eid} .ifg",{{scale:0,duration:0.25,ease:"back.in(2)"}},{t0 + dur - 0.25:.3f});')


def money_rain(ctx, t0, dur, n=46, seed=9):
    """bills tumble down across the frame (deterministic)"""
    rnd = random.Random(seed); rel = ctx.media(_asset("bill.png"))
    bills = ""
    for k in range(n):
        bills += f'<img class="imb b{k}" src="{rel}" style="left:{rnd.randint(-100, W)}px;width:{rnd.randint(90, 200)}px"/>'
    eid = ctx.clip(bills, t0, dur, 14)
    rnd = random.Random(seed)
    for k in range(n):
        st = t0 + rnd.uniform(0, dur * 0.5); fall = rnd.uniform(1.4, 2.6)
        ctx.js.append(f'tl.fromTo("#{eid} .b{k}",{{y:-220,rotation:{rnd.randint(-90, 90)},rotationX:{rnd.randint(0, 60)}}},'
                      f'{{y:{H + 120},x:{rnd.randint(-160, 160)},rotation:{rnd.randint(-400, 400)},rotationX:{rnd.randint(120, 540)},duration:{fall:.2f},ease:"none"}},{st:.3f});')


def whip(ctx, t, out_sel=None, in_sel=None, d=0.22, dx=900):
    """horizontal motion-blur whip: outgoing smears left, incoming slides in from the right"""
    if out_sel:
        ctx.js.append(f'tl.to("{out_sel}",{{x:-{dx},filter:"blur(26px)",duration:{d:.2f},ease:"power3.in"}},{t - d:.3f});')
    if in_sel:
        ctx.js.append(f'tl.fromTo("{in_sel}",{{x:{dx},filter:"blur(26px)"}},{{x:0,filter:"blur(0px)",duration:{d + 0.1:.2f},ease:"power3.out"}},{t:.3f});')


def flash_in(ctx, t, d=0.3):
    eid = ctx.clip('<div style="position:absolute;inset:0;background:#fff"></div>', t, d, 19)
    ctx.js.append(f'tl.fromTo("#{eid}",{{opacity:1}},{{opacity:0,duration:{d:.2f},ease:"power2.out"}},{t:.3f});')


CSS = """
html,body{font-family:'Mont',sans-serif}
.istage{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,#0B1220 0%,#05070C 70%,#020305 100%);overflow:hidden}
.ist{position:absolute;background:linear-gradient(180deg,transparent,__C__ 20%,#9BF0FF 50%,__C__ 80%,transparent);box-shadow:0 0 18px __C__;filter:blur(.5px)}
.idu{position:absolute;border-radius:50%;background:#cfe8ff}
.ivig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 45%,rgba(0,0,0,.7) 100%)}
.ipol{position:absolute;left:50%;top:50%;width:1100px;margin:-400px 0 0 -550px;background:#F4F2EC;padding:30px 30px 0;transform:rotate(var(--r));
  box-shadow:0 40px 90px rgba(0,0,0,.7),inset 0 0 0 1px rgba(0,0,0,.08)}
.ipi{width:1040px;height:600px;overflow:hidden;background:#000}.ipi img{width:100%;height:100%;object-fit:cover}
.ipc{height:170px;display:flex;align-items:center;justify-content:center;font-family:'Mont';font-weight:900;font-size:60px;color:#141414;letter-spacing:.01em;text-align:center}
.irank{position:absolute;right:-40px;top:-50px;width:170px;height:170px;border-radius:50%;background:#E8202A;color:#fff;font-family:'Mont';font-weight:900;
  font-size:72px;display:flex;align-items:center;justify-content:center;box-shadow:0 14px 34px rgba(0,0,0,.5);border:6px solid #fff}
.itzs{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,#3A2A1A 0%,#1A120A 70%,#0A0704 100%)}
.itrack{position:absolute;left:0;top:0;width:1920px;height:1080px}
.itz{position:absolute;top:240px;width:900px;height:600px;margin-left:-450px}
.itp{position:absolute;left:30px;top:30px;width:840px;height:540px;object-fit:cover;filter:sepia(.75) contrast(1.08) brightness(.92)}
.itb{position:absolute;inset:0;width:900px;height:600px}
.ipap{position:absolute;inset:0;background-size:cover}
.ifb{position:absolute;background:__A__;padding:8px 22px 6px;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.ifbt{font-family:'Mont';font-weight:900;font-size:58px;line-height:1.05;color:#111;white-space:nowrap;letter-spacing:.01em}.ifl{display:inline-block}
.isrc{position:absolute;left:26px;top:20px;display:flex;align-items:center;gap:10px;font-family:'Oswald';font-weight:700;font-size:34px;color:#fff;
  letter-spacing:.01em;text-shadow:0 2px 8px rgba(0,0,0,.85)}
.isrc i{width:46px;height:32px;border-radius:8px;background:rgba(120,120,120,.85);display:flex;align-items:center;justify-content:center}.isrc svg{width:26px;height:26px}
.ifg{position:absolute;border-radius:26px;overflow:hidden;box-shadow:0 18px 40px rgba(0,0,0,.5)}
.iff{position:absolute;top:0;height:100%}
.ifsh{position:absolute;inset:0;background:linear-gradient(100deg,rgba(255,255,255,.25),transparent 30%,rgba(0,0,0,.18) 60%,rgba(255,255,255,.18) 85%,transparent);
  border-radius:26px;box-shadow:inset 0 0 0 4px rgba(255,255,255,.35)}
.imb{position:absolute;top:0;filter:drop-shadow(0 6px 8px rgba(0,0,0,.35))}
/* generic overlays in this look */
.pill3{background:__A__;color:#111;border-radius:0;font-family:'Mont';font-weight:900}
.lk3{background:__A__;color:#111;border-radius:0}.lx3{font-family:'Mont';font-weight:900;background:#111;border:0;border-left:10px solid __A__;border-radius:0}
.plate{background:__A__;border-radius:0;box-shadow:0 10px 30px rgba(0,0,0,.4)}.pv{font-family:'Mont';font-weight:900;color:#111}.pfx{color:#111}.plab{color:#111;font-family:'Mont'}
.hlbox{background:__A__;border-radius:0}.hlt{font-family:'Mont';font-weight:900;color:#111}
""".replace("__C__", CYAN)

THEME = {"accent": YEL, "hl_h": "100%", "faces": [("InterV", "Inter.ttf", "100 900")], "css": CSS}


def demo():
    """python -m studio.motion_insolite -> projects/_motion_demo/insolite/hf"""
    import shutil, sys
    M = _m()
    hf = os.path.join(ROOT, "projects", "_motion_demo", "insolite", "hf")
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme="insolite")
    S = lambda f: os.path.join(ROOT, "projects", "_motion_demo", "niche_src", f)
    seq = json.load(open(S("seq_insolite.json")))
    t = 0.0
    split_grid(ctx, t, 3.0, [S(x) for x in seq["grid"]]); t += 3.0
    flash_in(ctx, t, 0.35)
    teaser_strip(ctx, t, 5.0, [S(x) for x in seq["teaser"]]); t += 5.0
    item_card(ctx, t, 3.6, S(seq["card1"][0]), seq["card1"][1], rank=10); t += 3.6
    b1 = ctx.bg(S(seq["clip1"]), t, 4.5)
    whip(ctx, t, None, f"#{b1}")
    source_tag(ctx, t, 4.5, "Car Channel")
    fact_box(ctx, t + 1.2, 3.0, "1,100 KG"); t += 4.5
    b2 = ctx.bg(S(seq["clip2"]), t, 4.5)
    whip(ctx, t, f"#{b1}", f"#{b2}")
    source_tag(ctx, t, 4.5, "Global Updates")
    money_rain(ctx, t + 0.3, 4.0)
    fact_box(ctx, t + 1.0, 3.3, "Half a million $"); t += 4.5
    b3 = ctx.bg(S(seq["clip3"]), t, 4.0)
    source_tag(ctx, t, 4.0, "Auto Catalog")
    flag_badge(ctx, t + 0.6, 3.2, "sk")
    fact_box(ctx, t + 0.8, 3.0, "Made in Slovakia"); t += 4.0
    paper_slides(ctx, t, 6.0, [S(x) for x in seq["paper"]], caption_box="$50,000"); t += 6.0
    item_card(ctx, t, 3.6, S(seq["card2"][0]), seq["card2"][1], rank=9); t += 3.6
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
    print(f"[insolite] demo {t:.1f}s -> {hf}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    demo()
