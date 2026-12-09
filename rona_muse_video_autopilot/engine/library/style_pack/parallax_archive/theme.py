"""Parallax Archive - a Video Reaper style (built-in style pack; a member's own user_styles/parallax_archive/ wins).
Rebuilt by Claude with the Video Reaper from a history myth-vs-reality cold open.
Every template: def parallax_archive_<what>(ctx, t0, dur, **params) -> adds HTML to ctx (ctx.clip / ctx.bg / ctx.media) and GSAP lines to ctx.js.
Plans use it as shot["template"] = {"type": "parallax_archive_<what>", ...}; params named bg / src default to the shot's own footage.

The look: ONE continuous camera move through photoreal archive-era stills. Every still is cut into layers (background plate,
cut-out subjects, foreground smoke / debris) that move by depth = real 2.5D parallax. Scene changes are never cuts: a lateral
dolly with a smoke column crossing the seam, a dark blurred object sweeping past the lens, a push-in through a photo held in
frame. Cold desaturated grade, heavy vignette, soft-focus edges, chromatic aberration on white text, grain, dust and gate weave.
Type: a bold geometric sans title typed with a light date line; a humanist serif statement typed letter by letter with one
word painted red (marker texture + bloom); a closing phrase laid in perspective on a surface with a neon-red arc drawing in.

Layering (data-track-index = z order): picture stage 10-13, look (grade / vignette / soft edge) 20, text 24-26, film (grain /
dust / scratches) 40. Every template adds its own look + film for its span (look=False to skip, e.g. when stacking).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, math, os, random

ID = "parallax_archive"
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = next((p for p in (os.path.join(HERE, "..", "..", "library", "fonts"), os.path.join(HERE, "..", "..", "..", "library", "fonts"))
              if os.path.isdir(p)), "")      # user_styles/<id>/ or library/style_pack/<id>/
RED, WHITE, WARM_W, STEEL, INK = "#FF1E2D", "#F4F4F2", "#F3EEE4", "#5F7385", "#0B0D10"
W, H = 1920, 1080
C = 1.12          # the canonical camera pose (every layer at scale C, x 0): each shot STARTS here and every transition LANDS here,
                  # so shot -> shot is one continuous move with no jump (keep |drift| <= 200 so the plate never shows an edge)


def _m():
    from studio import motion as M
    return M


def _cache(name):
    d = os.path.join(HERE, "cache"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def _is_video(src):
    return str(src).lower().endswith((".mp4", ".mov", ".webm", ".m4v"))


def _pic(ctx, src, t0, dur, style="", track=13, start=0.0, cls=""):
    """a picture inside a stage: a video must be its own timed clip element (the renderer needs that), a still is an <img>"""
    rel = ctx.media(src)
    st = f"position:absolute;{style}"
    if _is_video(src):
        return (f'<video id="{ctx.uid("pv")}" class="clip {cls}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="{start:.3f}" data-volume="0" muted playsinline src="{rel}" style="{st};object-fit:cover"></video>')
    return f'<img class="{cls}" src="{rel}" style="{st};object-fit:cover"/>'


FULL = "left:0;top:0;width:1920px;height:1080px"


# ============================================================ generated textures (cached PNGs, deterministic)
def _fbm(h, w, seed, scales=(4, 8, 16, 32, 64, 128), gains=None):
    import numpy as np
    from PIL import Image
    r = np.random.RandomState(seed)
    acc = np.zeros((h, w), np.float32); tot = 0.0
    gains = gains or [1.0 / (1.6 ** i) for i in range(len(scales))][::-1]
    for s, g in zip(scales, gains):
        gh, gw = max(2, h // s + 2), max(2, w // s + 2)
        a = (r.rand(gh, gw) * 255).astype(np.uint8)
        im = Image.fromarray(a).resize((w + s * 2, h + s * 2), Image.BICUBIC).crop((s, s, s + w, s + h))
        acc += np.asarray(im, np.float32) / 255 * g; tot += g
    acc /= tot
    return (acc - acc.min()) / max(1e-6, acc.max() - acc.min())


def _png(name, make):
    p = _cache(name)
    if not os.path.exists(p):
        make().save(p)
    return p


def _grain_png():
    def mk():
        import numpy as np
        from PIL import Image
        r = np.random.RandomState(7)
        a = np.clip(128 + r.randn(512, 512) * 42, 0, 255).astype(np.uint8)
        return Image.fromarray(a).convert("RGB")
    return _png("grain_v1.png", mk)


def _smoke_png(seed=3):
    """a tall column of grey smoke / spray with darker debris specks, transparent around it (foreground wipe element)"""
    def mk():
        import numpy as np
        from PIL import Image, ImageFilter
        h, w = 1500, 900
        n = _fbm(h, w, seed); n2 = _fbm(h, w, seed + 11, scales=(16, 32, 64, 128, 256))
        xs = np.linspace(-1, 1, w)[None, :]
        edge = 0.78 + 0.30 * (n2 - 0.5) * 2                       # ragged column edges
        col = np.clip(1 - (np.abs(xs) / edge) ** 3.0, 0, 1)
        a = np.clip(col * (0.85 + 1.1 * (n - 0.3)), 0, 1)
        lum = 120 + 125 * n - 60 * (1 - n2)
        r = np.random.RandomState(seed)
        specks = (r.rand(h, w) > 0.9992).astype(np.float32) * (col > .6)
        sp = np.asarray(Image.fromarray((specks * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)), np.float32) / 255
        lum = lum * (1 - 0.75 * sp); a = np.maximum(a, sp * 0.95)
        rgb = np.stack([lum * 0.97, lum * 0.99, lum * 1.02], -1)
        img = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8)
        return Image.fromarray(img, "RGBA").filter(ImageFilter.GaussianBlur(1.5))
    return _png(f"smoke_v3_{seed}.png", mk)


def _debris_png(seed=5):
    """a band of dark rubble / wet sand along the bottom of the frame (near-lens foreground, blurred in the template)"""
    def mk():
        import numpy as np
        from PIL import Image, ImageFilter
        h, w = 520, 2600
        n = _fbm(h, w, seed, scales=(3, 6, 12, 24, 48, 160)); top = _fbm(1, w, seed + 1, scales=(40, 90, 200))[0]
        ys = np.linspace(0, 1, h)[:, None]
        horizon = 0.40 + 0.22 * top[None, :]
        a = np.clip((ys - horizon) * 14, 0, 1)
        lum = 40 + 150 * n ** 1.4
        img = np.dstack([lum * 0.95, lum * 0.97, lum, a * 255]).clip(0, 255).astype(np.uint8)
        return Image.fromarray(img, "RGBA").filter(ImageFilter.GaussianBlur(0.8))
    return _png(f"debris_v2_{seed}.png", mk)


def _redtex_png():
    """rough red marker / brush texture (clipped into the red word)"""
    def mk():
        import numpy as np
        from PIL import Image
        n = _fbm(300, 1400, 21, scales=(2, 4, 8, 16, 48)); s = _fbm(300, 1400, 22, scales=(1, 2, 3))
        k = np.clip(0.80 + 0.32 * n + 0.16 * (s - 0.5), 0, 1.05)
        rgb = np.stack([255 * k, 18 * k + 12 * s, 34 * k + 10 * s], -1)
        return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    return _png("redtex_v2.png", mk)


def _redmask_png():
    """alpha texture of a dry marker / brush stroke (horizontal streaks + speckle), used as the red word's mask"""
    def mk():
        import numpy as np
        from PIL import Image
        h, w = 320, 1400
        n = _fbm(h, w, 23, scales=(2, 4, 8, 16, 48))
        r = np.random.RandomState(24)
        streak = np.repeat(r.rand(h, 1), w, 1)
        streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((w // 40, h), Image.BILINEAR).resize((w, h), Image.BICUBIC), np.float32) / 255
        speck = (r.rand(h, w) > 0.985).astype(np.float32)
        a = np.clip(0.88 + 0.22 * n + 0.12 * (streak - 0.5) - 0.35 * speck, 0.55, 1.0)
        return Image.fromarray(np.dstack([np.full((h, w), 255, np.uint8)] * 3 + [(a * 255).astype(np.uint8)]), "RGBA")
    return _png("redmask_v2.png", mk)


def _occluder_png(shape="cross"):
    """a dark weathered stone / wood object seen very close to the lens: cross | pillar | trunk"""
    def mk():
        import numpy as np
        from PIL import Image, ImageDraw, ImageFilter
        w, h = 1500, 1900
        m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
        if shape == "cross":
            d.rounded_rectangle([480, 0, 1020, h], 40, fill=255)
            d.rounded_rectangle([0, 0, w, 430], 50, fill=255)
        elif shape == "trunk":
            pts = [(520 + 60 * math.sin(y / 230.0), y) for y in range(0, h + 1, 50)]
            pts += [(1060 + 70 * math.sin(y / 190.0 + 1), y) for y in range(h, -1, -50)]
            d.polygon(pts, fill=255)
        else:
            d.rounded_rectangle([430, 0, 1070, h], 30, fill=255)
        n = _fbm(h, w, 31, scales=(2, 5, 12, 30, 80, 200))
        xs = np.linspace(0, 1, w)[None, :]
        shade = 0.55 + 0.45 * np.sin(xs * math.pi) if shape != "cross" else 0.7 + 0.3 * np.ones_like(xs)
        lum = (45 + 70 * n) * shade
        img = np.dstack([lum * 0.98, lum, lum * 1.03, np.asarray(m, np.float32)]).clip(0, 255).astype(np.uint8)
        return Image.fromarray(img, "RGBA").filter(ImageFilter.GaussianBlur(2))
    return _png(f"occ_v1_{shape}.png", mk)


# ============================================================ cut-outs (rembg, cached)
_SESS = None


def _rembg(im):
    global _SESS
    from rembg import remove, new_session
    if _SESS is None:
        try:
            _SESS = new_session("isnet-general-use")
        except Exception:
            _SESS = new_session()
    return remove(im, session=_SESS)


def _cutout(src):
    """a transparent PNG of the subject: .png kept as is; a still goes through rembg once (cached)"""
    if str(src).lower().endswith(".png") or src in ("smoke", "debris"):
        return src
    sig = hashlib.md5(os.path.abspath(src).encode()).hexdigest()[:12]
    out = _cache(f"cut_{sig}.png")
    if not os.path.exists(out):
        from PIL import Image
        _rembg(Image.open(src).convert("RGB")).save(out)
    return out


def _split(src):
    """ONE still -> (background plate with the subject painted out, subject cut-out PNG), both 1920x1080. Cached."""
    sig = hashlib.md5(("split2|" + os.path.abspath(src)).encode()).hexdigest()[:12]
    plate, cut = _cache(f"plate_{sig}.jpg"), _cache(f"subj_{sig}.png")
    if os.path.exists(plate) and os.path.exists(cut):
        return plate, cut
    import numpy as np, cv2
    from PIL import Image, ImageOps
    im = ImageOps.fit(Image.open(src).convert("RGB"), (W, H), Image.LANCZOS)
    c = _rembg(im); c.save(cut)
    a = np.asarray(c)[:, :, 3]
    bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    m = cv2.dilate((a > 30).astype(np.uint8) * 255, np.ones((61, 61), np.uint8))
    sm = cv2.resize(bgr, None, fx=.5, fy=.5); ms = cv2.resize(m, None, fx=.5, fy=.5)
    r = cv2.resize(cv2.inpaint(sm, ms, 14, cv2.INPAINT_TELEA), (W, H))
    r = cv2.GaussianBlur(r, (0, 0), 6)
    mm = cv2.GaussianBlur(m, (41, 41), 0)[:, :, None] / 255.0
    # (bug, 2026-11-12: a member's tool folder under OneDrive\<Arabic name>: cv2.imwrite wrote NO plate into this cache - OpenCV
    # cannot open a path with non-English letters on Windows - so the scene pointed at a missing background and rembg + the
    # inpaint ran again every build.) cvsafe.imwrite = cv2.imwrite on a plain path, the same JPEG bytes on any other
    from studio import cvsafe
    cvsafe.imwrite(plate, (bgr * (1 - mm) + r * mm).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return plate, cut


# ============================================================ the global look (shared by every template)
_GRADE = {False: ("saturate(.56) contrast(1.13) brightness(.95)", "rgba(70,100,130,.13)"),
          True: ("saturate(.78) contrast(1.10) brightness(.94) sepia(.18)", "rgba(150,95,40,.10)")}


def _look(ctx, t0, dur, warm=False, ring=True, warm_at=None):
    """grade + vignette + soft-focus edge ring over the picture (track 20, under the text).
    warm_at = (t, d): the grade turns from cold to warm over d s from t (an exterior becoming an interior, no grade jump)"""
    def grade_html(w, cls=""):
        g, tint = _GRADE[w]
        return (f'<div class="pa-grade {cls}" style="backdrop-filter:{g};-webkit-backdrop-filter:{g}"></div>'
                f'<div class="pa-tint {cls}" style="background:{tint}"></div>')
    if warm_at:
        uid = ctx.uid("lk")
        html = grade_html(False, f"{uid}c") + grade_html(True, f"{uid}w")
    else:
        html = grade_html(warm)
    html += ('<div class="pa-ring"></div>' if ring else "") + '<div class="pa-vig"></div>'
    eid = ctx.clip(html, t0, dur, 20, cls="pa-look")
    if warm_at:
        ta, td = warm_at
        ctx.js.append(f'gsap.set("#{eid} .{uid}w",{{opacity:0}});'
                      f'tl.fromTo("#{eid} .{uid}w",{{opacity:0}},{{opacity:1,duration:{td:.3f},ease:"sine.inOut"}},{ta:.3f});'
                      f'tl.fromTo("#{eid} .{uid}c",{{opacity:1}},{{opacity:0,duration:{td:.3f},ease:"sine.inOut"}},{ta:.3f});')


def _ca_defs(fid, px=2.6):
    """an SVG filter splitting the picture into R / G / B and shifting R left, B right = lens chromatic aberration"""
    m = lambda r, g, b: f'{r} 0 0 0 0  0 {g} 0 0 0  0 0 {b} 0 0  0 0 0 1 0'
    return (f'<svg width="0" height="0" style="position:absolute"><filter id="{fid}" x="0" y="0" width="100%" height="100%" '
            f'color-interpolation-filters="sRGB">'
            f'<feColorMatrix in="SourceGraphic" type="matrix" values="{m(1, 0, 0)}" result="r"/><feOffset in="r" dx="-{px}" result="r2"/>'
            f'<feColorMatrix in="SourceGraphic" type="matrix" values="{m(0, 1, 0)}" result="g"/>'
            f'<feColorMatrix in="SourceGraphic" type="matrix" values="{m(0, 0, 1)}" result="b"/><feOffset in="b" dx="{px}" result="b2"/>'
            f'<feBlend in="r2" in2="g" mode="screen" result="rg"/><feBlend in="rg" in2="b2" mode="screen"/></filter></svg>')


def _stage(ctx, html, t0, dur, track=10):
    """a picture stage clip with the lens chromatic aberration on the whole picture"""
    fid = ctx.uid("ca")
    return ctx.clip(_ca_defs(fid) + html, t0, dur, track, cls="pa-stage", style=f"filter:url(#{fid})")


def _film(ctx, t0, dur, seed=1):
    """grain + dust specks + vertical scratches + the odd tape streak, over everything (track 40). Seeded = deterministic."""
    r = random.Random(seed * 7919 + int(t0 * 100))
    uid = ctx.uid("fm")
    parts = [f'<div class="pa-grain" style="background-image:url({ctx.media(_grain_png())})"></div>']
    js = []
    n = max(1, int(dur * 12))
    js.append(f'tl.fromTo("#{uid} .pa-grain",{{backgroundPosition:"0px 0px"}},{{backgroundPosition:"{n * 173}px {n * 311}px",'
              f'duration:{dur:.3f},ease:"steps({n})"}},{t0:.3f});')
    # one faint persistent scratch (drifts a little) + short bright ones
    sx = r.randint(1500, 1820)
    parts.append(f'<i class="pa-scr {uid}s0" style="left:{sx}px;opacity:.2"></i>')
    js.append(f'tl.fromTo("#{uid} .{uid}s0",{{x:0}},{{x:{r.randint(-40, 40)},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    k = 1
    tt = t0 + r.uniform(0.3, 1.2)
    while tt < t0 + dur - 0.3:
        x = r.randint(80, 1840)
        parts.append(f'<i class="pa-scr {uid}s{k}" style="left:{x}px;opacity:0"></i>')
        d = r.uniform(0.15, 0.5)
        js.append(f'tl.set("#{uid} .{uid}s{k}",{{opacity:{r.uniform(.35, .7):.2f}}},{tt:.3f});tl.set("#{uid} .{uid}s{k}",{{opacity:0}},{tt + d:.3f});')
        k += 1; tt += r.uniform(0.9, 2.2)
    # dust specks: 1-2 frames each
    tt = t0 + 0.1; j = 0
    while tt < t0 + dur - 0.1:
        x, y, s = r.randint(40, 1880), r.randint(40, 1040), r.choice([3, 4, 5, 7, 10])
        hair = r.random() < 0.25
        st = (f"left:{x}px;top:{y}px;width:{s * (6 if hair else 1)}px;height:{s if not hair else 2}px;"
              f"transform:rotate({r.randint(0, 180)}deg);border-radius:{'1px' if hair else '50%'}")
        parts.append(f'<b class="pa-dust {uid}d{j}" style="{st}"></b>')
        js.append(f'tl.set("#{uid} .{uid}d{j}",{{opacity:{r.uniform(.5, .9):.2f}}},{tt:.3f});tl.set("#{uid} .{uid}d{j}",{{opacity:0}},{tt + 0.08:.3f});')
        j += 1; tt += r.uniform(0.18, 0.55)
    # tape streak: a faint thin horizontal line for 2 frames, rarely (the reference has almost none)
    tt = t0 + r.uniform(1.5, 3.5); q = 0
    while tt < t0 + dur - 0.2:
        y, x, w = r.randint(330, 620), r.randint(0, 900), r.randint(400, 900)
        parts.append(f'<u class="pa-streak {uid}g{q}" style="left:{x}px;top:{y}px;width:{w}px"></u>')
        js.append(f'tl.set("#{uid} .{uid}g{q}",{{opacity:.35}},{tt:.3f});tl.set("#{uid} .{uid}g{q}",{{opacity:0}},{tt + 0.07:.3f});')
        q += 1; tt += r.uniform(5.0, 8.0)
    ctx.clip("".join(parts), t0, dur, 40, cls="pa-film", style="z-index:40", eid=uid)
    ctx.js.extend(js)


def _weave(ctx, sel, t0, dur, amp=1.6, seed=3):
    """faint gate weave: the whole picture jitters a pixel or two, 8 times a second (seeded)"""
    r = random.Random(seed + int(t0 * 10))
    t, out = t0, []
    while t < t0 + dur:
        out.append(f'tl.to("{sel}",{{x:{r.uniform(-amp, amp):.2f},y:{r.uniform(-amp, amp):.2f},duration:0.125,ease:"sine.inOut"}},{t:.3f});')
        t += 0.125
    ctx.js.extend(out)


def _finish(ctx, t0, dur, stage_sel=None, warm=False, look=True):
    if stage_sel:
        _weave(ctx, stage_sel, t0, dur)
    if look:
        _look(ctx, t0, dur, warm=warm)
        _film(ctx, t0, dur)


# ============================================================ the parallax core (layers by depth)
def _norm_layer(L, default_depth=1.0):
    if isinstance(L, str):
        L = {"src": L}
    L = dict(L); L.setdefault("depth", default_depth)
    L.setdefault("x", 0); L.setdefault("y", 0); L.setdefault("w", W)
    return L


def _fg_layer(fg):
    if not fg:
        return None
    if isinstance(fg, str):
        fg = {"src": fg}
    fg = dict(fg)
    s = fg["src"]
    if s == "smoke":
        fg.setdefault("x", -330); fg.setdefault("y", -180); fg.setdefault("w", 820); fg.setdefault("blur", 3)
    elif s == "debris":
        fg.setdefault("x", -340); fg.setdefault("y", 760); fg.setdefault("w", 2600); fg.setdefault("blur", 7)
    fg.setdefault("depth", 2.0); fg.setdefault("blur", 6); fg.setdefault("x", 0); fg.setdefault("y", 0); fg.setdefault("w", W)
    return fg


def _src_of(ctx, s):
    return {"smoke": _smoke_png, "debris": _debris_png}.get(s, lambda: s)()


def _spec(s, start=0.0):
    """a scene: a picture path, or {"bg", "layers", "fg", "split", "start", "title": (text, date, x, y), "extra": [(html, depth)],
    "cont": {"push", "drift", "dur"} (the camera move of the shot just before, continued inside a transition)}"""
    s = dict(s) if isinstance(s, dict) else {"bg": s}
    s.setdefault("start", start)
    return s


def _title_html(M, text, date, x, y, cls="", typed=True):
    """the title block (typed = letters as spans for the typewriter; False = finished, static)"""
    word = (lambda s, c: _letters(M, s, c)) if typed else (lambda s, c: M.esc(s))
    return (f'<div class="pa-title {cls}" style="left:{x}px;top:{y}px"><div class="pa-tw">{word(text, "pa-tl")}</div>'
            + (f'<div class="pa-td">{word(date, "pa-dl")}</div>' if date else "") + "</div>")


def _stack(ctx, spec, t0, dur, uid, track=10, bg_depth=0.45):
    """the layers of one scene as full-frame .pa-ly divs: returns (html, [(selector, depth)])"""
    M = _m()
    sp = _spec(spec)
    bg = sp.get("bg")
    layers = [_norm_layer(L) for L in (sp.get("layers") or [])]
    if sp.get("split") and bg and not _is_video(bg):
        plate, subj = _split(bg); bg = plate
        layers = [{"src": subj, "depth": 1.0, "x": 0, "y": 0, "w": W}] + layers
    fgl = _fg_layer(sp.get("fg"))
    extra = list(sp.get("extra") or [])
    if sp.get("title"):
        extra.append((_title_html(M, *sp["title"], typed=False), 0.6))
    html, sels = [], []
    if bg:
        html.append(f'<div class="pa-ly {uid}b">{_pic(ctx, bg, t0, dur, FULL, track=track + 1, start=sp["start"])}</div>')
        sels.append((f".{uid}b", sp.get("bg_depth", bg_depth)))
    for i, L in enumerate(layers):
        src = _cutout(L["src"])
        blur = L.get("blur", 0)
        flt = f"filter:blur({blur}px)" if blur else ""
        html.append(f'<div class="pa-ly {uid}l{i}"><img class="pa-cut" src="{ctx.media(_src_of(ctx, src))}" '
                    f'style="position:absolute;left:{L["x"]}px;top:{L["y"]}px;width:{L["w"]}px;{flt}"/></div>')
        sels.append((f".{uid}l{i}", L["depth"]))
    for i, (h, d) in enumerate(extra):
        html.append(f'<div class="pa-ly {uid}e{i}">{h}</div>')
        sels.append((f".{uid}e{i}", d))
    if fgl:
        html.append(f'<div class="pa-ly {uid}f"><img src="{ctx.media(_src_of(ctx, fgl["src"]))}" style="position:absolute;'
                    f'left:{fgl["x"]}px;top:{fgl["y"]}px;width:{fgl["w"]}px;filter:blur({fgl["blur"]}px) brightness(.85)"/></div>')
        sels.append((f".{uid}f", fgl["depth"]))
    return "".join(html), sels


def _end_pose(push, drift, d):
    """where a layer of depth d is at the END of a parallax shot (it started at the canonical pose C, 0)"""
    return C * (1 + (push - 1) * d), drift * d


def _move_js(eid, sels, t0, dur, mode, cont=None):
    """per-layer camera moves inside a transition. mode "a" = the outgoing scene: it carries on the previous shot's move
    exactly (cont = that shot's push / drift / dur), or starts at the canonical pose. mode "b" = the incoming scene: it
    pushes in by depth and LANDS on the canonical pose, where the next shot starts - no jump either side."""
    out = []
    for sel, d in sels:
        if mode == "a":
            if cont:
                p, dr, pd = cont.get("push", 1.08), cont.get("drift", -110), max(0.5, cont.get("dur", 3.5))
                s0, x0 = _end_pose(p, dr, d)
                s1, x1 = s0 + C * (p - 1) * d * dur / pd, x0 + dr * d * dur / pd
            else:
                s0, x0, s1, x1 = C, 0, C * (1 + 0.03 * d), -40 * d
        else:
            s0, x0, s1, x1 = C * (1 - 0.04 * d), 70 * d, C, 0
        out.append(f'tl.fromTo("#{eid} {sel}",{{x:{x0:.1f},scale:{s0:.4f}}},{{x:{x1:.1f},scale:{s1:.4f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    return out


def _parallax(ctx, t0, dur, bg, layers=None, fg=None, push=1.08, drift=-110, split=False, extra=None, start=0.0,
              bg_depth=0.45, track=10, ease="none"):
    """builds one stage: bg plate (depth bg_depth) + cut-out layers + foreground. Every layer starts at the canonical pose
    (scale C, x 0 = registered, exactly where the previous transition landed) and the camera pushes (push) and drifts (drift px)
    so each layer ends at scale C*(1+(push-1)*depth), x drift*depth. extra = [(html, depth)] (a title living IN the scene)."""
    uid = ctx.uid("px")
    inner, sels = _stack(ctx, {"bg": bg, "layers": layers, "fg": fg, "split": split, "start": start, "extra": extra},
                         t0, dur, uid, track, bg_depth)
    eid = _stage(ctx, f'<div class="pa-weave"><div class="pa-cam">{inner}</div></div>', t0, dur, track)
    for sel, d in sels:
        s1, x1 = _end_pose(push, drift, d)
        ctx.js.append(f'tl.fromTo("#{eid} {sel}",{{x:0,scale:{C:.4f}}},{{x:{x1:.1f},scale:{s1:.4f},'
                      f'duration:{dur:.3f},ease:"{ease}"}},{t0:.3f});')
    return eid


def _letters(M, text, cls):
    """letters as spans grouped per word (typed in one by one; words never break)"""
    return " ".join('<span class="pa-wd">' + "".join(f'<span class="{cls}">{M.esc(c)}</span>' for c in w) + "</span>"
                    for w in str(text).split(" "))


def _type_js(sel, t, n, total):
    per = max(0.018, total / max(1, n))
    return (f'tl.fromTo("{sel}",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:0.12,ease:"power1.out",'
            f'stagger:{per:.3f}}},{t:.3f});')


# ============================================================ D1 typewriter title + date
def parallax_archive_title(ctx, t0, dur, text, date="", bg=None, layers=None, fg=None, split=False, x=640, y=330,
                           push=1.07, drift=-120, at=0.25, look=True, start=0.0):
    """the episode / chapter title living IN the opening scene: a bold geometric sans word (Montserrat ExtraBold, white, soft
    shadow, chromatic fringes) types in letter by letter in ~0.6 s, then a small light date line types under it. The title sits
    on the background's depth, so it drifts with the scene while cut-out subjects slide past in front of it.
    bg = the scene (still or footage); layers / fg / split as parallax_archive_layers. x / y = title top-left in px.
    The next shot should be a transition whose `a` is this same scene with "title": (text, date, x, y) and "cont": {push, drift, dur}
    so the title keeps sliding away with the scene instead of vanishing."""
    M = _m()
    tid = ctx.uid("tt")
    tx = _title_html(M, text, date, x, y, tid)
    eid0 = None
    if bg:
        eid0 = _parallax(ctx, t0, dur, bg, layers, fg, push, drift, split, start=start, extra=[(tx, 0.6)])
        sel = f".{tid}"
    else:
        eid = ctx.clip(tx, t0, dur, 24, style="z-index:24")
        ctx.js.append(f'tl.fromTo("#{eid} .{tid}",{{x:0}},{{x:{drift * 0.6:.0f},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
        sel = f"#{eid} .{tid}"
    nt = len(str(text).replace(" ", ""))
    ctx.js.append(_type_js(f"{sel} .pa-tl", t0 + at, nt, min(0.7, 0.09 * nt)))
    if date:
        nd = len(str(date).replace(" ", ""))
        ctx.js.append(_type_js(f"{sel} .pa-dl", t0 + at + min(0.7, 0.09 * nt) + 0.15, nd, min(1.3, 0.07 * nd)))
    if bg:
        _finish(ctx, t0, dur, f"#{eid0} .pa-weave", look=look)
    return tid


# ============================================================ D2 parallax layer stack
def parallax_archive_layers(ctx, t0, dur, bg, layers=None, fg=None, push=1.08, drift=-110, split=True, warm=False, look=True, start=0.0):
    """THE BASE SHOT of this style (use it for most of the video). One still becomes a 2.5D scene: the background plate,
    1-3 cut-out PNG layers and an optional near-lens foreground; the camera pushes in (push = end scale) and drifts sideways
    (drift = px, negative = camera moves right) and every layer moves by its depth (background 0.45, subjects 1.0,
    foreground 2.0) - nothing ever stands still.
    bg = still or footage. split = True cuts the main subject out of bg automatically (rembg) and paints it out of the plate.
    layers = [{"src": png or still (auto cut-out), "depth": 1.0, "x": 0, "y": 0, "w": 1920, "blur": 0}] (x/y/w in frame px).
    fg = "smoke" | "debris" | a PNG | {"src","x","y","w","depth","blur"}. warm = True for interiors (amber grade)."""
    eid = _parallax(ctx, t0, dur, bg, layers, fg, push, drift, split, start=start)
    _finish(ctx, t0, dur, f"#{eid} .pa-weave", warm=warm, look=look)
    return eid


# ============================================================ D3 lateral dolly with a smoke column over the seam
def parallax_archive_dolly(ctx, t0, dur, a, b, fg="smoke", overlap=620, look=True, a_start=0.0, b_start=0.0, warm=False, cont=None):
    """the camera slides sideways from scene a to scene b (b to the right) and a tall blurred foreground column races past the
    lens (fg = "smoke" | "debris" | a PNG); scene b is revealed exactly behind the column's centre, so a becomes b with no
    visible edge. a / b = a picture or a layered scene {"bg","layers","fg","split","title"} (layers keep their own parallax
    during the slide). cont = {push, drift, dur} of the shot before, when a is that same scene (its move carries on, no jump).
    b lands on the canonical pose, so the next parallax shot on b continues seamlessly. Best 3-4.5 s."""
    uid = ctx.uid("dl")
    travel = W - overlap
    sa, sb = _spec(a, a_start), _spec(b, b_start)
    ha, sela = _stack(ctx, sa, t0, dur, uid + "a")
    hb, selb = _stack(ctx, sb, t0, dur, uid + "b")
    k, cw = 2.4, 1150                                                     # off screen at both ends with the default overlap
    seam0 = travel + overlap / 2
    c0, c1 = 960 + (seam0 - 960) * k, 960 + (seam0 - travel - 960) * k   # the column's centre on screen, start / end
    e0, e1 = c0 - travel, c1                                              # ... in b's own coordinates (b is revealed right of it)
    fgsrc = _src_of(ctx, fg if isinstance(fg, str) else fg.get("src")) if fg else None
    mask = "linear-gradient(90deg,transparent calc(var(--e) - 170px),#000 calc(var(--e) + 170px))"
    html = [f'<div class="pa-weave"><div class="pa-cam {uid}c" style="width:{W * 2}px">',
            f'<div class="pa-blk" style="left:0">{ha}</div>',
            f'<div class="pa-blk {uid}m" style="left:{travel}px;overflow:hidden;--e:{e0:.0f}px;-webkit-mask-image:{mask};mask-image:{mask}">{hb}</div></div>']
    if fgsrc:
        html.append(f'<img class="{uid}f" src="{ctx.media(fgsrc)}" style="position:absolute;left:0;top:-260px;width:{cw}px;height:1600px;'
                    f'filter:blur(5px)"/>')
    html.append("</div>")
    eid = _stage(ctx, "".join(html), t0, dur)
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{x:0}},{{x:{-travel},duration:{dur:.3f},ease:"power2.inOut"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}m",{{"--e":"{e0:.0f}px"}},{{"--e":"{e1:.0f}px",duration:{dur:.3f},ease:"power2.inOut"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}c",{{filter:"blur(0px)"}},{{filter:"blur(3px)",duration:{dur * 0.2:.3f},yoyo:true,repeat:1,ease:"sine.inOut"}},{t0 + dur * 0.3:.3f});')
    ctx.js += _move_js(eid, sela, t0, dur, "a", cont or sa.get("cont")) + _move_js(eid, selb, t0, dur, "b")
    if fgsrc:     # the column moves k x the camera, centred on the seam when the seam crosses the frame centre
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}f",{{x:{c0 - cw / 2:.0f}}},{{x:{c1 - cw / 2:.0f},duration:{dur:.3f},ease:"power2.inOut"}},{t0:.3f});')
    _finish(ctx, t0, dur, f"#{eid} .pa-weave", warm=warm, look=look)
    return eid


# ============================================================ D4 near-lens occluder pass
def parallax_archive_occluder(ctx, t0, dur, a, b, shape="cross", src=None, at=0.25, sweep=1.3, look=True, a_start=0.0, b_start=0.0,
                              warm_b=False, cont=None):
    """a large weathered object right in front of the lens (shape = cross | pillar | trunk, or src = your own PNG; the cross
    shows its arm along the top of the frame) sweeps across the frame right -> left in ~sweep s, starting at `at` (fraction of
    dur); scene a is cut away exactly under the object's centre, and scene b is already there behind it. a / b = a picture or a
    layered scene (see parallax_archive_dolly); cont = the previous shot's move when a is that same scene. b lands on the
    canonical pose. Use it to change place / time (a beach -> a cemetery). Best 2.8-3.5 s."""
    uid = ctx.uid("oc")
    occ = src or _occluder_png(shape)
    ts = t0 + dur * at
    sa, sb = _spec(a, a_start), _spec(b, b_start)
    ha, sela = _stack(ctx, sa, t0, dur, uid + "a")
    hb, selb = _stack(ctx, sb, t0, dur, uid + "b")
    ow, oh = 1400, 1773
    x0, x1 = W + 50, -ow - 50                            # occluder left edge, start / end
    e0, e1 = x0 + ow / 2, x1 + ow / 2                    # its post's centre = the edge where a is cut away
    poly = lambda e: f"polygon(0px 0px, {e:.0f}px 0px, {e:.0f}px 1080px, 0px 1080px)"
    html = (f'<div class="pa-weave">'
            f'<div class="pa-blk">{hb}</div>'
            f'<div class="pa-blk {uid}a" style="overflow:hidden;clip-path:{poly(e0)}">{ha}</div>'
            f'<img class="{uid}o" src="{ctx.media(occ)}" style="position:absolute;left:0;top:-150px;width:{ow}px;height:{oh}px;'
            f'filter:blur(4px) brightness(1.35) contrast(1.1)"/></div>')
    eid = _stage(ctx, html, t0, dur)
    ctx.js += [
        f'gsap.set("#{eid} .{uid}o",{{x:{x0}}});',
        f'tl.fromTo("#{eid} .{uid}o",{{x:{x0},y:-40,rotation:-6}},{{x:{x1},y:40,rotation:-2,duration:{sweep:.3f},ease:"power1.inOut"}},{ts:.3f});',
        f'tl.fromTo("#{eid} .{uid}a",{{clipPath:"{poly(e0)}"}},{{clipPath:"{poly(e1)}",duration:{sweep:.3f},ease:"power1.inOut"}},{ts:.3f});',
    ]
    ctx.js += _move_js(eid, sela, t0, dur, "a", cont or sa.get("cont")) + _move_js(eid, selb, t0, dur, "b")
    _finish(ctx, t0, dur, f"#{eid} .pa-weave", look=look)
    return eid


# ============================================================ D5 serif statement with one red marker word
def parallax_archive_statement(ctx, t0, dur, text, red="", bg=None, layers=None, fg=None, split=False, x=1000, y=70, width=860,
                               size=118, at=0.35, look=True, start=0.0, push=1.07, drift=-90, tail=0.45):
    """the narrator's turn ("That is not in question.") typed letter by letter in a humanist ITALIC serif (Gentium Book Plus
    Italic, warm white, glow + chromatic fringes) at the upper right, over the slowly pushing scene. The word `red` (one word of
    text) is painted solid red with a dry-marker texture, a dark red edge and a red bloom. Lines break at " | " in text.
    Holds to the end of the shot and dissolves over the first `tail` s of the next shot (a prop rising over it), never cut.
    bg / layers / fg / split as parallax_archive_layers."""
    M = _m()
    eid0 = None
    if bg:
        eid0 = _parallax(ctx, t0, dur, bg, layers, fg, push, drift, split, start=start)
    lines = [ln.strip() for ln in str(text).split("|")]
    red_l = str(red).lower().strip(" .,!?")
    out = []
    for ln in lines:
        ws = []
        for w in ln.split(" "):
            core = w.lower().strip(" .,!?")
            letters = "".join(f'<span class="pa-sl">{M.esc(c)}</span>' for c in w)
            ws.append(f'<span class="pa-wd{" pa-red" if red_l and core == red_l else ""}">{letters}</span>')
        out.append('<div class="pa-sline">' + " ".join(ws) + "</div>")
    uid = ctx.uid("st")
    mk = ctx.media(_redmask_png())
    html = (f'<div class="pa-state {uid}" style="left:{x}px;top:{y}px;width:{width}px;font-size:{size}px">{"".join(out)}</div>'
            .replace('class="pa-wd pa-red"', f'class="pa-wd pa-red" style="-webkit-mask-image:url({mk});mask-image:url({mk})"'))
    tail = max(0.0, tail)
    eid = ctx.clip(html, t0, dur + tail, 25, style="z-index:25")      # z-index: stays over the next shot's stage during the tail
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}",{{x:0,y:0}},{{x:{drift * 0.5 * (dur + tail) / dur:.0f},y:4,duration:{dur + tail:.2f},ease:"none"}},{t0:.3f});')
    if tail:
        ctx.js.append(f'tl.to("#{eid} .{uid}",{{opacity:0,filter:"blur(6px)",duration:{tail:.3f},ease:"power1.in"}},{t0 + dur:.3f});')
    n = len(str(text).replace(" ", "").replace("|", ""))
    ctx.js.append(_type_js(f"#{eid} .pa-sl", t0 + at, n, min(1.8, 0.075 * n)))
    if look:
        _finish(ctx, t0, dur, f"#{eid0} .pa-weave" if eid0 else None)
    return eid


# ============================================================ D6 prop held into frame
def _place_css(place):
    x, y, w = place[:3]; rot = place[3] if len(place) > 3 else 0
    return f"left:{x}px;top:{y}px;width:{w}px;transform:rotate({rot}deg)"


UNDER_BLUR = "blur(12px) brightness(.62) saturate(.8)"


def parallax_archive_prop(ctx, t0, dur, src, under=None, enter=0.8, place=(330, 70, 1260, -1.2), drift=True, look=True, under_start=0.0,
                          under_pose=None):
    """a document / newspaper / letter / photo (src = its image, which may already include the hands holding it; your own
    invented paper, never a real outlet's masthead) rises in from the bottom-right, turns straight and settles in ~enter s,
    then breathes slightly as if held. `under` = the previous scene: it starts sharp exactly where that shot ended
    (under_pose = (scale, x) = its background's end pose, e.g. _end_pose(push, drift, 0.45); default the canonical pose) and
    racks out of focus and darkens as the paper rises. place = (x, y, width, rotation) of the paper at rest.
    Returns that rest pose (hand it to parallax_archive_pushin, with under_pose=(scale * 1.05, x))."""
    if _is_video(src):            # (2026-11-15 review: a clip is no document to hold - the renderer drew it as a broken <img>)
        print("[parallax_archive] prop: its src is a clip, not a still (no document to hold) - not drawn, the shot keeps its footage")
        return None
    uid = ctx.uid("pp")
    us, ux = under_pose or (C, 0)
    html = ""
    if under:
        html += f'<div class="pa-ly {uid}u">{_pic(ctx, under, t0, dur, FULL, start=under_start)}</div>'
    else:
        html += '<div class="pa-ly pa-dark"></div>'
    html += f'<img class="pa-prop {uid}p" src="{ctx.media(src)}" style="position:absolute;{_place_css(place)}"/>'
    eid = _stage(ctx, f'<div class="pa-weave">{html}</div>', t0, dur)
    if under:
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}u",{{filter:"blur(0px) brightness(1) saturate(1)"}},{{filter:"{UNDER_BLUR}",'
                      f'duration:{enter * 0.9:.3f},ease:"power1.out"}},{t0:.3f});')
    rot = place[3] if len(place) > 3 else 0
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}p",{{x:560,y:1150,rotation:{rot + 13}}},{{x:0,y:0,rotation:{rot},duration:{enter:.3f},ease:"power3.out"}},{t0:.3f});')
    if drift:      # breathes, and is back at the rest pose at the very end (so a push-in can take over seamlessly)
        mid = t0 + enter
        half = max(0.3, (dur - enter) / 2)
        ctx.js.append(f'tl.to("#{eid} .{uid}p",{{x:-14,y:-10,rotation:{rot - 0.6:.2f},duration:{half:.3f},ease:"sine.inOut",yoyo:true,repeat:1}},{mid:.3f});')
    if under:
        ctx.js.append(f'tl.fromTo("#{eid} .{uid}u",{{scale:{us:.4f},x:{ux:.1f}}},{{scale:{us * 1.05:.4f},x:{ux:.1f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    _finish(ctx, t0, dur, f"#{eid} .pa-weave", look=look)
    return tuple(place)


# ============================================================ D7 push-in through a photo
def parallax_archive_pushin(ctx, t0, dur, src, rect, into, place=None, under=None, dive=0.62, look=True, into_start=0.0, warm=False,
                            under_pose=None):
    """the camera dives into one photo of an image (rect = [x, y, w, h] of that photo inside src, in src pixels; 16:9 works
    best): the photo grows to full frame, cross-fades into `into` (the live scene, still or footage) and the move carries on
    into it, landing on the canonical pose (so a parallax shot on `into` continues it). place = (x, y, width, rotation) where
    src sits in the frame (from parallax_archive_prop; None = full frame); under = what is behind a placed src (blurred, at
    under_pose = (scale, x), where the prop left it). warm = the grade turns warm during the dive (an interior).
    dive = share of dur spent diving. Best 2.5-4 s."""
    if _is_video(src):            # (2026-11-15 review: a clip has no photo to dive into - the prop before it was not drawn either)
        print("[parallax_archive] pushin: its src is a clip, not a still (no photo to dive into) - not drawn, the shot keeps its footage")
        return None
    from PIL import Image
    iw, ih = Image.open(src).size
    if place is None:
        place = (0, 0, W, 0)
    px, py, pw = place[:3]; rot = place[3] if len(place) > 3 else 0
    k = pw / iw; ph = ih * k
    rx, ry, rw, rh = [float(v) for v in rect]
    fx, fy, fw, fh = px + rx * k, py + ry * k, rw * k, rh * k          # the photo in frame px (rotation ignored for the maths)
    s = max(W / fw, H / fh)
    cx, cy = fx + fw / 2, fy + fh / 2
    tx, ty = 960 - cx * s, 540 - cy * s
    td = dur * dive; tend = t0 + td
    uid = ctx.uid("pi")
    html = ""
    if under:
        us, ux = under_pose or (C * 1.05, 0)
        html += (f'<div class="pa-ly" style="filter:{UNDER_BLUR};transform:translateX({ux:.1f}px) scale({us:.4f})">'
                 f'{_pic(ctx, under, t0, td, FULL)}</div>')
    else:
        html += '<div class="pa-ly pa-dark"></div>'
    html += (f'<div style="position:absolute;left:{px}px;top:{py}px;width:{pw}px;height:{ph:.0f}px;transform:rotate({rot}deg);transform-origin:50% 50%">'
             f'<img class="pa-prop" src="{ctx.media(src)}" style="position:absolute;left:0;top:0;width:100%;height:100%"/>'
             f'<div class="{uid}i" style="position:absolute;left:{rx * k:.1f}px;top:{ry * k:.1f}px;width:{fw:.1f}px;height:{fh:.1f}px;overflow:hidden;opacity:0">'
             f'{_pic(ctx, into, t0, td, "left:0;top:0;width:100%;height:100%", start=into_start)}</div></div>')
    eid = _stage(ctx, f'<div class="pa-cam {uid}c" style="transform-origin:0 0">{html}</div>', t0, td)
    ctx.js += [
        f'tl.fromTo("#{eid} .{uid}c",{{x:0,y:0,scale:1,rotation:0}},{{x:{tx:.1f},y:{ty:.1f},scale:{s:.4f},rotation:{-rot},duration:{td:.3f},ease:"power2.in"}},{t0:.3f});',
        f'tl.fromTo("#{eid} .{uid}i",{{opacity:0}},{{opacity:1,duration:{td * 0.5:.3f},ease:"sine.inOut"}},{t0 + td * 0.42:.3f});',
    ]
    # the live scene carries the move on (same media time as the photo inside the dive)
    rest = t0 + dur - tend
    if rest > 0.05:
        e2 = _stage(ctx, f'<div class="pa-weave"><div class="pa-ly {uid}n">{_pic(ctx, into, tend, rest, FULL, start=into_start + td)}</div></div>',
                    tend, rest)
        ctx.js.append(f'tl.fromTo("#{e2} .{uid}n",{{scale:1.0}},{{scale:{C:.4f},duration:{rest:.3f},ease:"sine.out"}},{tend:.3f});')
        _weave(ctx, f"#{e2} .pa-weave", tend, rest)
    if look:
        _look(ctx, t0, dur, warm=False, warm_at=(t0 + td * 0.4, td * 0.6) if warm else None); _film(ctx, t0, dur)
    return eid


# ============================================================ D8 perspective text on a surface + neon red arc
def parallax_archive_surface_text(ctx, t0, dur, text, bg=None, layers=None, split=False, x=960, y=500, size=104, tilt=(10, -30, -4.5),
                                  line_from=(640, 668), at=0.35, warm=True, look=True, start=0.0, push=1.07, drift=-80):
    """the closing phrase laid in perspective ON a surface (a map table, a desk, the ground): the serif in warm white with
    chromatic fringes, typed letter by letter, growing toward the viewer on the right; then a glowing neon-red brush arc
    draws in ~0.7 s from a point in the scene (line_from = [x, y], e.g. a hand on the map) to the start of the phrase.
    tilt = (rotateX, rotateY, rotateZ) degrees. bg / layers / split as parallax_archive_layers (warm = interior grade)."""
    M = _m()
    eid0 = None
    if bg:
        eid0 = _parallax(ctx, t0, dur, bg, layers, None, push, drift, split, start=start)
    uid = ctx.uid("su")
    rx, ry, rz = tilt
    ex, ey = x - 8, y + size * 0.62
    sx, sy = line_from
    mx, my = (sx + ex) / 2 + 40, min(sy, ey) - 120
    n = len(str(text).replace(" ", ""))
    d = f"M{sx},{sy} Q{mx:.0f},{my:.0f} {ex:.0f},{ey:.0f}"
    html = (f'<div class="pa-surf" style="left:{x}px;top:{y}px;perspective:1300px">'
            f'<div class="pa-surft {uid}t" style="font-size:{size}px;transform:rotateX({rx}deg) rotateY({ry}deg) rotateZ({rz}deg)">'
            f'{_letters(M, text, "pa-ul")}</div></div>'
            f'<svg class="pa-arc" viewBox="0 0 1920 1080"><path class="pa-arc-r {uid}a" pathLength="1" d="{d}"/>'
            f'<path class="pa-arc-c {uid}a" pathLength="1" d="{d}"/></svg>')
    eid = ctx.clip(html, t0, dur, 25, style="z-index:25")
    ctx.js.append(f'tl.fromTo("#{eid} .pa-surf, #{eid} .pa-arc",{{x:0}},{{x:{drift * 0.6:.0f},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    ctx.js.append(_type_js(f"#{eid} .pa-ul", t0 + at, n, min(1.4, 0.08 * n)))
    ctx.js.append(f'tl.fromTo("#{eid} .{uid}a",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.7,ease:"power2.inOut"}},{t0 + at + 0.45:.3f});')
    if look:
        _finish(ctx, t0, dur, f"#{eid0} .pa-weave" if eid0 else None, warm=warm)
    return eid


TEMPLATES = [parallax_archive_title, parallax_archive_layers, parallax_archive_dolly, parallax_archive_occluder,
             parallax_archive_statement, parallax_archive_prop, parallax_archive_pushin, parallax_archive_surface_text]

# 2026-11-15 (review of bugs mwgbt1te / mwfjey50): the pictures the renderer fills when the plan gives none (the planner leaves every
# picture out) - this style's scene grammar, as demo() draws it (studio/hf_build.py _pic_rule). A transition runs from the scene the
# shot before ENDS on (its still, cut-out / layers, smoke, a title shot's title and its camera move) into the scene of the shot after
# it - before, it landed on its own still and the next shot hard-cut to another one; a prop holds its own still (the document) over the
# shot before's; the push-in dives from that document (over the prop's backdrop) into the shot after it. The occluder's src is a PNG
# of your own only - never a shot's still (it swept a copy of one instead of its stone pillar): shape draws it.
parallax_archive_dolly.pic_fill = {"a": "scene_before", "b": "scene_after"}
parallax_archive_occluder.pic_fill = {"a": "scene_before", "b": "scene_after", "src": None}
parallax_archive_prop.pic_fill = {"src": "own", "under": "before"}
parallax_archive_pushin.pic_fill = {"src": "before:src", "under": "before:under", "into": "after"}
for _f in (parallax_archive_layers, parallax_archive_statement, parallax_archive_surface_text):
    _f.pic_scene = ()             # a SCENE shot: its still + cut-outs + foreground + camera move (a transition next to it carries them on)
del _f
parallax_archive_title.pic_scene = ("text", "date", "x", "y")   # ... and its title stays in that scene through the transition after it

CA_W = "-3.5px 0 0 rgba(255,30,60,.7),3.5px 0 0 rgba(30,215,255,.62),0 0 18px rgba(255,255,255,.28),0 4px 22px rgba(0,0,0,.55)"
CSS = """
.pa-stage{overflow:hidden;background:#0b0d10}
.pa-weave,.pa-cam,.pa-ly,.pa-blk{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:50% 50%}
.pa-cut{filter:drop-shadow(-2px 0 0 rgba(255,0,40,.32)) drop-shadow(2px 0 0 rgba(0,220,255,.30))}
.pa-dark{background:radial-gradient(ellipse at 50% 45%,#2b2f33 0%,#0c0e10 75%)}
.pa-prop{filter:drop-shadow(0 30px 50px rgba(0,0,0,.7)) drop-shadow(-2px 0 0 rgba(255,0,40,.28)) drop-shadow(2px 0 0 rgba(0,220,255,.25));transform-origin:60% 80%}
.pa-look{pointer-events:none}
.pa-grade,.pa-tint,.pa-ring,.pa-vig{position:absolute;inset:0}
.pa-ring{backdrop-filter:blur(5px);-webkit-backdrop-filter:blur(5px);
  -webkit-mask-image:radial-gradient(ellipse 62% 60% at 50% 50%,transparent 55%,#000 100%);mask-image:radial-gradient(ellipse 62% 60% at 50% 50%,transparent 55%,#000 100%)}
.pa-vig{background:radial-gradient(ellipse 75% 72% at 50% 48%,transparent 42%,rgba(5,7,9,.42) 74%,rgba(3,4,6,.82) 100%)}
.pa-film{pointer-events:none}
.pa-grain{position:absolute;inset:0;background-size:512px 512px;mix-blend-mode:overlay;opacity:.15}
.pa-scr{position:absolute;top:0;width:2px;height:1080px;background:linear-gradient(180deg,rgba(255,255,255,.0),rgba(235,240,245,.9) 20%,rgba(235,240,245,.7) 80%,rgba(255,255,255,0))}
.pa-dust{position:absolute;opacity:0;background:rgba(235,235,230,.9);box-shadow:0 0 2px rgba(0,0,0,.5)}
.pa-streak{position:absolute;height:3px;opacity:0;background:linear-gradient(90deg,transparent,rgba(255,255,255,.8) 15%,rgba(240,248,255,.7) 85%,transparent);
  filter:blur(1px)}
.pa-wd{display:inline-block;white-space:nowrap}
.pa-title{position:absolute;white-space:nowrap}
.pa-tw{font-family:'PAm';font-weight:800;font-size:128px;line-height:1;letter-spacing:-.005em;color:#F7F7F5;text-shadow:__CA__}
.pa-td{font-family:'PAu';font-weight:400;font-size:38px;line-height:1;margin:22px 0 0 34px;color:rgba(246,246,244,.86);
  text-shadow:-1.5px 0 0 rgba(255,30,60,.55),1.5px 0 0 rgba(30,215,255,.5),0 2px 10px rgba(0,0,0,.6)}
.pa-state{position:absolute;font-family:'PAsi';font-weight:400;line-height:1.0;color:__WW__;text-shadow:__CA__}
.pa-sline{white-space:nowrap}
.pa-red{padding:.25em .3em;margin:-.25em -.3em;-webkit-mask-size:700px 160px;mask-size:700px 160px;
  filter:drop-shadow(0 0 4px rgba(255,30,45,.9)) drop-shadow(0 0 16px rgba(255,10,30,.7)) drop-shadow(0 0 38px rgba(230,0,20,.5))}
.pa-red .pa-sl{color:#FF1E2D;text-shadow:0 0 1px #8a0012,1.5px 2px 0 rgba(110,0,14,.85),-2.5px 0 0 rgba(255,90,110,.45),2.5px 0 0 rgba(60,200,255,.22)}
.pa-surf{position:absolute;white-space:nowrap}
.pa-surft{font-family:'PAs';font-weight:400;line-height:1;color:__WW__;transform-origin:0% 60%;text-shadow:__CA__}
.pa-arc{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible;
  filter:drop-shadow(0 0 4px rgba(255,20,35,1)) drop-shadow(0 0 14px rgba(255,0,25,.9)) drop-shadow(0 0 34px rgba(255,0,20,.6))}
.pa-arc path{fill:none;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1}
.pa-arc-r{stroke:#FF1424;stroke-width:7}
.pa-arc-c{stroke:#FFB4BA;stroke-width:2.2}
""".replace("__CA__", CA_W).replace("__WW__", WARM_W)

THEME = {"accent": RED, "hl_h": "100%",
         "faces": [("PAm", "Montserrat-ExtraBold.ttf", "800"), ("PAs", "GentiumBookPlus-Regular.ttf", "400"),
                   ("PAsi", "GentiumBookPlus-Italic.ttf", "400"), ("PAu", "Inter.ttf", "100 900"), ("UI", "Inter.ttf", "100 900")],
         "css": CSS}

STYLE = {
    "name": "Parallax Archive",
    "niche": "history myth-vs-reality documentaries",
    "tagline": "One endless camera move through photoreal archive-era stills cut into 2.5D layers - smoke, stone and paper wipes instead of cuts.",
    "description": "Every still is split into a background plate, cut-out subjects and near-lens smoke or debris that move at their own depth, "
                   "and the camera never stops: lateral dollies behind smoke columns, dark objects sweeping past the lens, push-ins through a "
                   "photo in a held document. Cold desaturated grade, heavy vignette, soft edges, grain and dust; a bold typed title with a "
                   "date, serif statements with one red marker word, and a closing phrase laid on the map table under a neon-red arc.",
    "templates": ["Typewriter title + date", "Parallax layers", "Smoke dolly", "Occluder pass", "Serif statement + red word",
                  "Prop held into frame", "Photo push-in", "Surface text + red arc"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "captions": False},
    "shot_len": "2.5-4",
    "planner": """STYLE: PARALLAX ARCHIVE (history myth-vs-reality documentaries)
- ONE continuous camera move: no hard cuts. Every shot is a template below; a new scene every 2.5-4 s. Each shot is a photoreal
  archive-era STILL (our own generated period images, 16:9, overcast / low sun, cinematic; real public-domain archive photos
  whenever a real, named person must appear - never a generated likeness of a real person). Interiors are warm (amber), exteriors cold.
- Scene changes are always one of: parallax_archive_dolly (smoke column), parallax_archive_occluder (dark object past the lens),
  parallax_archive_prop + parallax_archive_pushin (a held document, then dive into its photo). Rotate them; never two alike in a row.
- Templates (shot "template"). PICTURES: never write one - no file name, no "<still>", no description in bg / a / b / src / under /
  into / layers: the renderer fills them from the shots around it (bg = this shot's own still; a transition's a / b = the scene of
  the shot before / after it; a prop's src = its own still, under = the still of the shot just before it; a push-in's src = that
  prop's document, into = the still of the shot after it). Each shot's queries find its still.
  {{"type":"parallax_archive_title","text":"<1-2 words>","date":"<date line, e.g. June 6th, 1944.>","split":true}} the video's first shot (3-5 s); also each new chapter
  {{"type":"parallax_archive_layers","split":true,"fg":"smoke","push":1.08,"drift":-110}} THE BASE SHOT, most of the runtime: subject auto cut out, 2.5D parallax; "fg" = "smoke", "debris" or none; "warm":true for interiors
  {{"type":"parallax_archive_dolly","fg":"smoke"}} 3-4.5 s, sideways slide from the shot before's scene (a) into the next shot's (b) behind a smoke / debris column
  {{"type":"parallax_archive_occluder","shape":"cross|pillar|trunk"}} 2.5-3.5 s, a change of place or time (battle -> memorial): a dark stone / wood object sweeps past the lens from the shot before's scene into the next shot's
  {{"type":"parallax_archive_statement","text":"That is not | in question.","red":"question"}} 2.5-4 s on the narrator's TURN lines (the myth / the reality): 2-6 words, exactly ONE red word, " | " breaks the line
  {{"type":"parallax_archive_prop"}} 2.5-3.5 s when the script cites a report / headline / letter: this shot's still (src) is a period document / newspaper held by two hands (invented masthead) - a photo, never a clip - rising over the shot before's still (under)
  {{"type":"parallax_archive_pushin","rect":[x,y,w,h],"place":[330,70,1260,-1.2]}} right after a prop: dive into one photo of the prop's document (rect = that photo inside it, in its pixels; place = where the prop holds it - its default here) and land on the next shot's still
  {{"type":"parallax_archive_surface_text","text":"<2-3 words, the thesis>","line_from":[x,y]}} 3-4 s, once per section at the reveal ("strategic reality"), on an interior still with a table / map
- CONTINUITY: a transition (dolly / occluder) sits BETWEEN two scene shots (title / layers / statement / surface text): it runs
  from the scene the shot just before it ends on (its still, cut-out, smoke, title and camera move - the renderer carries them on)
  into the scene of the shot after it, so its own still is never shown. Never place two non-transition shots on different pictures
  back to back - that is a hard cut, which this style never has.
- Text is rare: one title, then a statement or surface text only on the turns of the argument. No captions, icons, lower thirds or charts.
- Never a channel's footage, words, logo, music or flag graphics copied from a reference.
""",
}


# ============================================================ preview reel (local only: reference stills cut into layers)
def _demo_doc(D):
    """an invented period paper (our own masthead + words) with two photos pasted in; returns (path, warroom photo rect)"""
    out = D("doc.png")
    rect = (70, 330, 720, 405)
    if os.path.exists(out):
        return out, rect
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
    F = lambda f, s: ImageFont.truetype(os.path.join(FONTS, f), s)
    w, h = 1300, 1000
    n = _fbm(h, w, 41, scales=(2, 6, 20, 60, 200))
    base = np.stack([224 - 40 * n, 207 - 42 * n, 172 - 44 * n], -1)
    ys, xs = np.mgrid[0:h, 0:w]
    edge = np.clip(np.minimum(np.minimum(xs, w - xs), np.minimum(ys, h - ys)) / 60, 0, 1)[..., None]
    paper = Image.fromarray(np.clip(base * (0.72 + 0.28 * edge), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(paper)
    ink = (38, 32, 26)
    d.text((w / 2, 52), "THE EVENING DISPATCH", font=F("PlayfairDisplay-900.ttf", 74), fill=ink, anchor="mm")
    d.line([(60, 100), (w - 60, 100)], fill=ink, width=3); d.line([(60, 140), (w - 60, 140)], fill=ink, width=1)
    d.text((70, 120), "Vol. 3 - No. 112", font=F("SourceSerif4-400.ttf", 22), fill=ink, anchor="lm")
    d.text((w - 70, 120), "Late Edition", font=F("SourceSerif4-400.ttf", 22), fill=ink, anchor="rm")
    d.text((w / 2, 215), "THE CROSSING BEGINS", font=F("Oswald-Bold.ttf", 108), fill=ink, anchor="mm")
    d.text((w / 2, 292), "Fleet Sails Under Cover of Storm; Planners Wait for Word", font=F("SourceSerif4-700.ttf", 34), fill=ink, anchor="mm")
    room = ImageOps.fit(Image.open(D("st_19.8.png")).convert("L"), rect[2:], Image.LANCZOS).convert("RGB")
    paper.paste(room, rect[:2])
    boat = ImageOps.fit(Image.open(D("st_9.6.png")).convert("L"), (420, 300), Image.LANCZOS).convert("RGB")
    paper.paste(boat, (820, 330))
    r = random.Random(5)
    for col_x, y0, y1, cw in ((820, 650, 950, 420), (70, 800, 950, 340), (440, 800, 950, 350)):
        y = y0
        while y < y1:
            d.line([(col_x, y), (col_x + r.randint(int(cw * .6), cw), y)], fill=(80, 70, 60), width=7); y += 17
    d.text((70, 778), "Planners Meet Through the Night", font=F("SourceSerif4-700.ttf", 26), fill=ink, anchor="ls")
    paper = Image.blend(paper, paper.filter(ImageFilter.GaussianBlur(0.8)), 0.5)
    paper.save(out)
    return out, rect


def demo(hf):
    """python -m app.reaper preview parallax_archive -> every template once, as one continuous camera move (~26 s)."""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    D = lambda f: os.path.join(HERE, "demo_src", f)
    doc, rect = _demo_doc(D)
    t = 0.0
    # ONE continuous camera move: every shot starts exactly where the one before ended (scene dicts + cont + under_pose)
    boat, cem, room = D("st_9.6.png"), D("st_12.3.png"), D("st_19.8.png")
    run = {"bg": D("plate_sea.jpg"), "layers": [{"src": D("cut_runner.png"), "depth": 1.0}], "fg": "debris"}
    # 1 title in the opening scene: the boat cut out of its own still (auto split) slides in front of the typed title
    parallax_archive_title(ctx, t, 4.2, "Crossing", "Dawn, June 1944.", bg=boat, split=True, x=600, y=250, push=1.08, drift=-100); t += 4.2
    # 2 lateral dolly: the same boat scene (title still in it, move carried on) -> the beach, a smoke column over the seam
    parallax_archive_dolly(ctx, t, 3.6, {"bg": boat, "split": True, "title": ("Crossing", "Dawn, June 1944.", 600, 250),
                                         "cont": {"push": 1.08, "drift": -100, "dur": 4.2}}, run, fg="smoke"); t += 3.6
    # 3 the base shot on the beach: background plate + running soldier cut-out + near-lens debris, each at its own depth
    parallax_archive_layers(ctx, t, 3.4, run["bg"], layers=run["layers"], fg="debris", split=False, push=1.10, drift=-150); t += 3.4
    # 4 occluder: the beach (its move carried on) -> the cemetery behind a weathered stone cross
    parallax_archive_occluder(ctx, t, 3.2, dict(run, cont={"push": 1.10, "drift": -150, "dur": 3.4}), cem, shape="cross"); t += 3.2
    # 5 statement with one red word over the cemetery (starts on the pose the occluder landed on)
    parallax_archive_statement(ctx, t, 3.4, "Nobody doubts | their courage.", red="courage", bg=cem, x=900, y=70, push=1.07, drift=-90); t += 3.4
    # 6 a paper held into frame: the cemetery racks out of focus from exactly where the statement left it
    us, ux = _end_pose(1.07, -90, 0.45)
    pose = parallax_archive_prop(ctx, t, 2.8, doc, under=cem, under_pose=(us, ux)); t += 2.8
    # 7 dive into its photo -> the war room (grade turns warm during the dive)
    parallax_archive_pushin(ctx, t, 2.8, doc, rect, room, place=pose, under=cem, under_pose=(us * 1.05, ux), warm=True); t += 2.8
    # 8 the closing phrase on the map table + red arc from the hand (officers cut out = parallax)
    parallax_archive_surface_text(ctx, t, 3.8, "the real plan", bg=room, split=True, x=980, y=520, line_from=(650, 668)); t += 3.8
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
