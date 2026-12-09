# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx batch "a" - CAMERA, LIGHT AND FULL FRAME: lean-in, slow-push, moody, spotlight (+ look sparkle = glitter-spotlight),
led-sign, rabbit-hole, dot-reveal, pause-point, glass-widgets (locked-on, the 10th camera effect, is the worked example in fx_core.py).
Ported from scripts/fx.py of claude-video-effects (MIT, Copyright (c) 2026 Vibha Ramprakash) - studio/talkfx/LICENSES-third-party.md.

Changes from fx.py: sizes follow the design width c.D (16:9 aware); light maps, rays, glows and frosted glass are computed at a
quarter of the resolution and the grades with OpenCV ops (same look, a fraction of the cost: 1.7-3x faster than fx.py on the same
frame, moody's grade 4-7x); the tunnel only warps the area each copy covers; the speaker stays
fully in front of the tunnel; led-sign dims the speaker a little slower than the room; moody fades out (fade, 0 = hard end on a cut);
glass-widgets is rewritten: every panel draws ONLY the member's own data (no default numbers, names, handles, calendar entries,
"edited by" brand pill, window buttons or brand-orange dots) and the whole effect refuses when nothing is given. The plain spotlight
is a grade (kind grade) - with a word, or as the sparkle look, it is a graphic.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

from studio import talkfx as _R
from studio.talkfx import effect
from studio.talkfx.core import (CREAM, INK, PEACH, WHITE, YELLOW, Refuse, arrow_head, arrow_pts, behind_note, cached, clamp, ease_back,  # noqa: F401
                                ease_inout, ease_out, face_cam, face_chip, fade, fit_size, font, gradient_text, hand_path,
                                layer, comp, light_matte, num_parts, place, pop, ramp, rgb, rrect, shadowed, star, text_img, vignette)

GRADES = ("moody", "bw", "warm", "cool", "pop")
FONTS_OK = ("serif", "bold", "didonei", "didone", "anton", "hand", "mono", "uib", "mont", "montb")


# ================================================================ small helpers of this batch
def _col(c, e, default, key="color"):
    """a colour param: #hex / [r, g, b] / "accent" (the style's accent) -> (r, g, b)"""
    v = e.o.get(key)
    if isinstance(v, str) and v.strip().lower() == "accent":
        return tuple(int(x) for x in c.accent)
    try:
        return rgb(v, default)
    except (TypeError, ValueError):
        raise Refuse(f"{e.name}: {key}={v!r} is not a colour (#rrggbb or accent)")


def _zoom(e, key, default):
    return min(2.0, max(1.0, e.num(key, default)))


def _caps_zoom(key, default, limit=1.1):
    """captions off when the camera pushes in: face_cam re-centres the head lower (40-46 %) and bigger, so the chin reaches the
    chest caption band (facecam y 950-1200 of 1920)"""
    def f(o):
        try:
            z = float(o.get(key, default))
        except (TypeError, ValueError):
            z = default
        return "off" if z > limit else "keep"
    return f


_LUMW = np.float32([[0.299, 0.587, 0.114]])


def _grade(img, kind="moody"):
    """core.grade() with OpenCV ops (same maths, ~7x faster at 1080x1920; a grade can run for 8 s): moody | bw | warm | cool | pop"""
    img = np.ascontiguousarray(img, dtype=np.float32)
    if kind == "warm":
        return np.clip(cv2.transform(img, np.float32([[1.08, 0, 0, 0.02], [0, 1.0, 0, 0.02], [0, 0, 0.86, 0.02]])), 0, 1)
    if kind == "cool":
        return np.clip(cv2.transform(img, np.float32([[0.9, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.1, 0]])), 0, 1)
    lum = cv2.transform(img, _LUMW)
    if kind == "bw":
        g = np.clip((lum - 0.5) * 1.25 + 0.5, 0, 1)
        return cv2.merge([g, g, g])
    l3 = cv2.merge([lum, lum, lum])
    if kind == "pop":                                                       # (lum + (img - lum) * 1.35 - 0.5) * 1.12 + 0.5
        o = cv2.addWeighted(img, 1.35 * 1.12, l3, -0.35 * 1.12, 0.5 - 0.5 * 1.12)
        return np.clip(o, 0, 1, out=o)
    o = cv2.addWeighted(img, 0.6, l3, 0.4, 0.0)                              # moody: softer colour, gamma, teal shadows, warm highlights
    np.clip(o, 0, 1, out=o)
    o = cv2.pow(o, 1.3)
    A = np.float32([-0.03, 0.035, 0.065]); Bv = (np.float32([0.05, 0.015, -0.04]) - A) * 1.12
    M = np.float32([[0.88 * 1.12, 0, 0], [0, 0.88 * 1.12, 0], [0, 0, 0.88 * 1.12]])
    o = cv2.transform(o, np.hstack([M, ((A - 0.42) * 1.12 + 0.42)[:, None]]).astype(np.float32))
    o += cv2.merge([lum * Bv[0], lum * Bv[1], lum * Bv[2]])
    return np.clip(o, 0, 1, out=o)


def _font_kind(e, default):
    k = str(e.o.get("font") or default)
    return k if k in FONTS_OK else default


_qgrid = {}


def _small_grid(W, H, q=4):
    """pixel coordinates (full-res units) of a 1/q grid of the frame - light maps are smooth, so they are computed small"""
    k = (W, H, q)
    if k not in _qgrid:
        h, w = H // q + 1, W // q + 1
        _qgrid[k] = (np.arange(w, dtype=np.float32) * q, np.arange(h, dtype=np.float32) * q)
    return _qgrid[k]


def _up(c, small):
    return cv2.resize(small.astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_LINEAR)


def _pool(c, rx, ry, cx, cy, power):
    """a soft elliptic light pool (1 at the centre, 0 outside), HxW"""
    xs, ys = _small_grid(c.W, c.H)
    d = ((ys[:, None] - cy) / ry) ** 2 + ((xs[None, :] - cx) / rx) ** 2
    return _up(c, np.clip(1 - d, 0, 1) ** power)


def _word(c, s, kind, fill, glow=None, frac=0.9, gap=1.1, start=None):
    """one word sized to frac of the width AND to the room above the head (16:9 has little headroom)"""
    room = 2 * (c.fy - c.fw * gap - c.H * 0.03)
    max_h = max(c.D * 0.16, min(c.D * 0.42, room))
    size = fit_size(s, c.W * frac, kind, int(start or c.D * 0.37), max_h=max_h)
    return text_img(s, size, kind, fill=fill, glow=glow)


def _word_x(c):
    return c.W / 2 * 0.6 + c.fx * 0.4


def _lum(col):
    return (0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]) / 255


def _on(col):
    """text colour that reads on a fill of colour col"""
    return INK if _lum(col) > 0.6 else WHITE


def _deep(col, target=0.42):
    """the accent darkened until it reads on a light page"""
    l = _lum(col)
    return tuple(int(v * min(1.0, target / max(l, 1e-3))) for v in col)


def _soft(col, k=0.45):
    return tuple(int(v + (255 - v) * k) for v in col)


# ================================================================ 1. lean-in (camera)
@effect("lean-in", "a fast punch-in on one word",
        kind="camera", value=1, caps=_caps_zoom("zoom", 1.45), aspect="any", dur=(0.4, 2.0),
        aliases=("lean",),
        params={"zoom": "how far the camera punches in on the face (1.45, max 2; captions hide above 1.1)",
                "speed": "seconds the punch takes (0.18)"},
        demo={"zoom": 1.45, "dur": 1.2})
def fx_lean_in(c, e):
    z = _zoom(e, "zoom", 1.45)
    face_cam(c, 1 + (z - 1) * ease_out(c.lt / max(0.04, e.num("speed", 0.18))), 0.42)


# ================================================================ 2. slow-push (camera)
@effect("slow-push", "a slow cinematic push-in to your face, the room melting out of focus",
        kind="camera", value=1, caps=_caps_zoom("zoom", 1.6), aspect="any", dur=(2.0, 6.0),
        params={"zoom": "where the push ends (1.6, max 2; captions hide above 1.1)",
                "blur": "how soft the room gets, share of the design width (0.006; 0 = no blur)"},
        demo={"zoom": 1.6, "dur": 3.0})
def fx_slow_push(c, e):
    p = ease_inout(c.lt / e.d)
    face_cam(c, 1 + (_zoom(e, "zoom", 1.6) - 1) * p, 0.4)
    s = c.D * max(0.0, e.num("blur", 0.006)) * p
    if s > 0.6:                                                            # the room melts (blurred at half size: it is soft anyway)
        img = np.ascontiguousarray(c.img, dtype=np.float32)
        if s > 2:
            sm = cv2.resize(img, (c.W // 2, c.H // 2), interpolation=cv2.INTER_AREA)
            bl = cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / 2), (c.W, c.H), interpolation=cv2.INTER_LINEAR)
        else:
            bl = cv2.GaussianBlur(img, (0, 0), s)
        c.img = bl + (img - bl) * c.m[..., None]
    vignette(c, 0.25 * p)


# ================================================================ 3. moody (grade)
@effect("moody", "a moody colour grade: darker, softer, teal shadows",
        kind="grade", value=1, caps="keep", aspect="any", dur=(1.0, 8.0),
        params={"grade": "moody | bw | warm | cool | pop", "fade": "seconds it fades back out at the end (0.3; 0 = hard end on a cut)"},
        demo={"grade": "moody", "dur": 3.0})
def fx_moody(c, e):
    g = str(e.o.get("grade") or "moody").lower()
    if g not in GRADES:
        raise Refuse(f"moody: grade {g!r} - use one of {', '.join(GRADES)}")
    k = ramp(c, e, 0.35, max(0.0, e.num("fade", 0.3)))
    if k <= 0:
        return
    c.img = cv2.addWeighted(np.ascontiguousarray(c.img, dtype=np.float32), 1 - k, _grade(c.img, g), k, 0.0)
    vignette(c, 0.4 * k)


# ================================================================ 4. spotlight (+ look sparkle = glitter-spotlight)
def _spot_kind(o):
    return "graphic" if o.get("look") == "sparkle" or str(o.get("text") or "").strip() else "grade"


@effect("spotlight", "kill the lights, keep you lit",
        kind=_spot_kind, value=1, aspect="any", dur=(1.5, 4.0),
        caps=lambda o: "off" if o.get("look") == "sparkle" else "keep",   # sparkle pushes the head down to 46 %: chin on the captions
        looks={"sparkle": "glitter-spotlight"},
        params={"text": "an optional glowing word behind your head (plain look: none = a pure light grade; sparkle look: default "
                        "the beat's key spoken word)",
                "color": "word / glow colour (#hex or accent; plain: peach, sparkle: gold)",
                "font": "serif (Instrument Serif italic, default) | bold | anton ... (plain look)",
                "push": "slow push-in on the face (1.1; sparkle 1.12)",
                "look": "sparkle = gold rays, a halo, a gold word with a shine and twinkling sparkles"},
        demo={"text": "Canada"})
def fx_spotlight(c, e):
    if e.look == "sparkle":
        return _sparkle(c, e)
    face_cam(c, 1 + (_zoom(e, "push", 1.1) - 1) * ease_inout(c.lt / e.d))
    k = ramp(c, e, 0.3, 0.25)
    pool = _pool(c, c.D * 0.5, c.H * 0.46, c.fx, c.fy + c.H * 0.2, 1.6)
    bright = 1 - k * (1 - (0.2 + 0.45 * pool))
    ml = light_matte(c)                                                    # choked: no pale rim at the hair
    c.img *= (bright * (1 - ml) + ml * (1 + 0.04 * k))[..., None]
    word = str(e.o.get("text") or "").strip()
    if word:
        col = _col(c, e, PEACH); kind = _font_kind(e, "serif")
        im = cached(e, "w", lambda: _word(c, word, kind, col, glow=(col, max(6, int(26 * c.D / 1080)))))
        place(c, im, _word_x(c), max(c.fy - c.fw * 1.1, im.height * 0.45), alpha=k, behind=True)
    np.clip(c.img, 0, 1, out=c.img)


def _rays(c, ox, oy):
    """golden rays fanning out from (ox, oy) + a soft core (computed at a quarter of the resolution)"""
    xs, ys = _small_grid(c.W, c.H)
    dx, dy = xs[None, :] - ox, ys[:, None] - oy
    ang = np.arctan2(dy, dx); rad = np.hypot(dx, dy)
    r = (0.5 + 0.5 * np.cos(16 * ang + c.lt * 0.9)) ** 5 * np.exp(-rad / (c.H * 0.42)) + 0.9 * np.exp(-(rad / (c.H * 0.2)) ** 2)
    return _up(c, r)


def _sparkle(c, e):
    k = ramp(c, e, 0.25, 0.2); W, H = c.W, c.H
    face_cam(c, 1 + (_zoom(e, "push", 1.12) - 1) * ease_inout(c.lt / e.d), 0.46)
    gold255 = _col(c, e, (255, 190, 128)); gold = np.float32(gold255) / 255
    pool = _pool(c, c.D * 0.55, H * 0.5, c.fx, c.fy + H * 0.15, 1.5)
    ml = light_matte(c)                                                    # choked: no pale rim at the hair
    c.img *= ((1 - k * (0.92 - 0.3 * pool)) * (1 - ml) + ml * (1 + 0.06 * k))[..., None]
    rays = _rays(c, c.fx, c.fy - c.fw * 1.1)
    hs = cv2.resize(c.m, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    halo = np.clip(_up(c, cv2.GaussianBlur(hs, (0, 0), c.D * 0.006)) * 1.6 - c.m, 0, 1)
    c.img += (rays * 0.32 + halo * 0.7)[..., None] * gold * (k * (1 - c.m[..., None]))
    word = str(e.o.get("text") or "").strip() or e.key_word()
    if word:
        def wimg():
            room = 2 * (c.fy - c.fw * 1.05 - H * 0.03)
            size = fit_size(word, W * 0.86, "didonei", int(H * 0.2), max_h=max(c.D * 0.16, min(c.D * 0.4, room)))
            im = gradient_text(word, size, "didonei", (255, 255, 250), (255, 200, 130), glow=(gold255, size * 0.06))
            return np.asarray(shadowed(im, max(2, int(size * 0.05)), 0, 200), np.float32) / 255
        wa = cached(e, "w", wimg); wh, ww = wa.shape[:2]
        pos = (-0.3 + 1.6 * clamp((c.lt - 0.25) / 0.9)) * ww * 1.3          # the shine band sweeps across the word once
        band = np.exp(-(((np.arange(ww, dtype=np.float32)[None, :] + np.arange(wh, dtype=np.float32)[:, None] * 0.5) - pos) / (ww * 0.07)) ** 2)
        w2 = wa.copy(); w2[..., :3] = np.clip(w2[..., :3] + band[..., None] * 0.9, 0, 1)
        im = Image.fromarray((w2 * 255).astype(np.uint8), "RGBA")
        place(c, im, _word_x(c), max(wh * 0.5 + H * 0.06, c.fy - c.fw * 1.05 - wh * 0.28), 1.08 - 0.08 * ease_out(c.lt / 0.5), 0, k,
              behind=True)

    def spots():
        rnd = random.Random(9)
        return [(rnd.uniform(0.04, 0.96), rnd.uniform(0.07, 0.62), rnd.uniform(0.025, 0.07), rnd.uniform(0, 6.3), rnd.uniform(5, 9),
                 rnd.random() < 0.35) for _ in range(48)]
    spr = cached(e, "star", lambda: star(c.D * 0.07))
    for x, y, sz, ph, sp, front in cached(e, "sp", spots):
        a = max(0.0, math.sin(ph + c.lt * sp)) ** 2 * k
        if a < 0.03:
            continue
        place(c, spr, x * W, y * H, sz / 0.07 * (0.45 + 0.75 * a), c.lt * 40 + ph * 30, a, behind=not front, guard=front)
    np.clip(c.img, 0, 1, out=c.img)


_R.ALIASES.setdefault("glitter", "glitter-spotlight")      # fx.py's short name of the look


# ================================================================ 5. led-sign
def _led_setup(c, e):
    lines = [s.strip() for s in e.text(upper=True).split("|") if s.strip()][:3]
    if not lines:
        raise Refuse("led-sign: needs text")
    mats = []
    for s in lines:
        f = font("uib", 40); w = int(f.getlength(s)) + 8
        im = Image.new("L", (w, 56), 0); ImageDraw.Draw(im).text((4, 2), s, font=f, fill=255)
        im = im.crop(im.getbbox() or (0, 0, w, 56))
        rows = 11; cols = max(1, round(im.width / im.height * rows))
        mats.append(np.asarray(im.resize((cols, rows), Image.BOX), np.float32) / 255 > 0.42)
    cols = max(m.shape[1] for m in mats) + 2
    cell = max(3, int(min(c.W * 0.96 / cols, c.H * 0.3 / (len(mats) * 12))))
    L = np.zeros((len(mats) * 12 - 1, cols), np.float32)
    for i, m in enumerate(mats):
        o = (cols - m.shape[1]) // 2; L[i * 12:i * 12 + 11, o:o + m.shape[1]] = m
    yy, xx = np.mgrid[0:cell, 0:cell].astype(np.float32); rr = np.hypot(xx - cell / 2 + 0.5, yy - cell / 2 + 0.5)
    dot = np.clip(cell * 0.36 - rr + 0.5, 0, 1)
    return L, cell, dot, np.random.default_rng(3).random(L.shape).astype(np.float32)


@effect("led-sign", "the lights drop and a glowing LED sign types itself out behind you",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.5, 3.5),
        params={"text": "the sign (default: the beat's key spoken word; up to 3 lines joined by |)",
                "color": "LED colour (#hex or accent; default warm orange)", "push": "slow push-in on the face (1.08)"},
        demo={"text": "CANADA"})
def fx_led_sign(c, e):
    k = ramp(c, e, 0.2, 0.2)
    kp = ramp(c, e, 0.5, 0.2)                                              # the speaker dims a touch, slower than the room
    face_cam(c, 1 + (_zoom(e, "push", 1.08) - 1) * ease_inout(c.lt / e.d), 0.42)
    col = np.float32(_col(c, e, (255, 146, 48))) / 255
    L, cell, dot, rnd = cached(e, "m", lambda: _led_setup(c, e))
    rows, cols = L.shape
    sweep = clamp((c.lt - 0.15) / 0.75) * (cols + 4)                        # the letters type in from the left
    lit = L * np.clip((sweep - np.arange(cols)[None, :]) / 3, 0, 1)
    b = np.maximum(lit * (0.82 + 0.18 * np.sin(rnd * 50 + c.lt * 30)), 0.09)   # flicker; unlit dots stay faintly visible
    pan = np.kron(b, dot)[..., None] * col
    ph, pw = pan.shape[:2]
    sm = cv2.resize(pan, (max(1, pw // 4), max(1, ph // 4)), interpolation=cv2.INTER_AREA)
    glow = cv2.resize(cv2.GaussianBlur(sm, (0, 0), max(0.6, cell * 0.9 / 4)), (pw, ph), interpolation=cv2.INTER_LINEAR)
    pan = np.clip(pan + glow * 1.6, 0, 1)
    x0 = int(c.W / 2 - pw / 2); y0 = int(max(c.H * 0.03, c.fy - c.fw * 0.75 - ph))
    pool = _pool(c, c.D * 0.6, c.H * 0.55, c.fx, c.fy + c.H * 0.25, 1.0)
    bright = 1 - k * (0.84 - 0.3 * pool)
    ml = light_matte(c)                                                    # choked: no pale rim at the hair
    c.img *= (bright * (1 - ml) + ml * (1 - 0.18 * kp))[..., None]
    xa, xb = max(0, x0), min(c.W, x0 + pw); ya, yb = max(0, y0), min(c.H, y0 + ph)
    if xb > xa and yb > ya:                                                # the sign is light ADDED behind the speaker
        behind_note(c, pan[ya - y0:yb - y0, xa - x0:xb - x0].max(2) * k, xa, ya)
        sub = pan[ya - y0:yb - y0, xa - x0:xb - x0] * k * (1 - c.m[ya:yb, xa:xb, None])
        c.img[ya:yb, xa:xb] = np.clip(c.img[ya:yb, xa:xb] + sub, 0, 1)


# ================================================================ 6. rabbit-hole
_rect = {}


def _tunnel_masks(W, H, D):
    """(H, W, 2) float: [frame area, its white border] - warped with every copy of the frame (cached per size)"""
    k = (W, H)
    if k not in _rect:
        t = max(3, int(D / 120))
        a = np.ones((H, W, 2), np.float32); a[..., 1] = 0
        a[:t, :, 1] = a[-t:, :, 1] = 1; a[:, :t, 1] = a[:, -t:, 1] = 1
        _rect[k] = a
    return _rect[k]


@effect("rabbit-hole", "the frame tunnels into itself, spinning",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(2.0, 4.0), heavy=True, gap_full=True,
        aliases=("tunnel",),
        params={"ratio": "size of each copy inside the last (0.62)", "speed": "how fast it falls in (0.8 copies a second)",
                "spin": "degrees each copy turns (10)"},
        demo={"dur": 2.5})
def fx_rabbit_hole(c, e):
    k = ease_out(c.lt / 0.4) * clamp((e.d - c.lt) / 0.3)
    if k <= 0:
        return
    W, H = c.W, c.H
    masks = _tunnel_masks(W, H, c.D)
    r = min(0.9, max(0.3, e.num("ratio", 0.62))); spin = e.num("spin", 10)
    z = (c.lt * e.num("speed", 0.8)) % 1.0
    src = c.img; out = src.copy()
    corners = np.float32([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1]])
    for lev in range(1, 7):
        s = r ** (lev - z * k)
        if s < 0.03:
            break
        M = cv2.getRotationMatrix2D((c.fx, c.fy), (lev - z) * spin * k, s)
        pts = corners @ M.T                                                # only the area this copy covers is warped
        x0, y0 = max(0, int(math.floor(pts[:, 0].min()))), max(0, int(math.floor(pts[:, 1].min())))
        x1, y1 = min(W, int(math.ceil(pts[:, 0].max()))), min(H, int(math.ceil(pts[:, 1].max())))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
        L = cv2.warpAffine(src, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        ab = cv2.warpAffine(masks, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        a = ab[..., 0:1] * k; bd = ab[..., 1:2] * k
        reg = out[y0:y1, x0:x1]
        reg[:] = reg * (1 - a) + L * a
        reg[:] = reg * (1 - bd) + bd
    m = c.m[..., None]                                                      # you stay in front while the room tunnels behind you
    c.img = out * (1 - m) + src * m


# ================================================================ 7. dot-reveal
@effect("dot-reveal", "your shot builds itself out of glowing dots, then snaps into the full picture",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.0, 2.5), gap_full=True, face="rebuild",
        aliases=("halftone",),
        params={"color": "dot colour while the shot builds (#hex or accent; default coral)",
                "cell": "dot spacing, share of the design width (0.017)", "bg": "background between the dots (#hex, default near black)"},
        demo={"dur": 2.0})
def fx_dot_reveal(c, e):
    p = clamp(c.lt / e.d); W, H = c.W, c.H
    cell = max(4, int(c.D * min(0.06, max(0.008, e.num("cell", 0.017)))))
    gh, gw = H // cell + 1, W // cell + 1

    def geo():
        yy, xx = np.mgrid[0:gh * cell, 0:gw * cell].astype(np.float32)
        dist = np.sqrt((xx % cell - cell / 2 + 0.5) ** 2 + (yy % cell - cell / 2 + 0.5) ** 2)[:H, :W]
        return dist, np.random.default_rng(5).random((gh, gw)).astype(np.float32)
    dist, thr = cached(e, "geo", geo)
    pad = np.pad(c.img, ((0, gh * cell - H), (0, gw * cell - W), (0, 0)), mode="edge")
    small = cv2.resize(pad, (gw, gh), interpolation=cv2.INTER_AREA)
    lum = small @ np.float32([0.299, 0.587, 0.114])
    on = np.clip((p * 1.7 - thr * 0.95) / 0.3, 0, 1)                        # dots switch on at random
    sparkle = 0.75 + 0.25 * np.sin(thr * 40 + c.lt * 18)
    r = (0.18 + 0.32 * np.sqrt(np.clip(lum, 0, 1))) * cell * on              # bright = big dots
    col = np.float32(_col(c, e, (255, 128, 80))) / 255
    q2 = clamp((p - 0.3) / 0.35)                                            # the dots take the real colours
    dc = col * (0.55 + 0.6 * lum[..., None]) * sparkle[..., None] * (1 - q2) + np.clip(small * 1.15, 0, 1) * q2
    big = lambda a: cv2.resize(a.astype(np.float32), (gw * cell, gh * cell), interpolation=cv2.INTER_NEAREST)[:H, :W]
    dm = np.clip(big(r) - dist + 0.5, 0, 1)[..., None]
    bgc = np.float32(_col(c, e, (20, 20, 22), "bg")) / 255
    dots = bgc * (1 - dm) + big(dc) * dm
    q = ease_inout((p - 0.6) / 0.4)                                         # then snaps into the picture
    c.img = np.clip(dots * (1 - q) + c.img * q, 0, 1).astype(np.float32)


# ================================================================ 8. pause-point
@effect("pause-point", "freeze the frame and point at something with a hand-drawn arrow",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.0, 2.0),
        params={"text": "the hand-lettered label (default: the beat's key spoken word, else 'look here') - put the beat on a PAUSE: "
                        "the picture freezes while the sound runs on",
                "color": "marker colour (#hex or accent; default yellow)",
                "label_x": "where the label sits across the frame, 0-1 (0.72; under 0.5 = the arrow comes from the left)"},
        demo={"text": "look here", "dur": 1.6})
def fx_pause_point(c, e):
    if "f" not in e.state:                                                  # the beat's FIRST frame, held
        e.state["f"] = (c.img.copy(), c.m.copy(), c.fx, c.fy, c.fw, list(c.others or ()), None if c.mo is None else c.mo.copy())
    img, m, c.fx, c.fy, c.fw, oth, mo = e.state["f"]
    c.img, c.m, c.others, c.mo = img.copy(), m, list(oth), mo
    face_cam(c, 1 + 0.06 * ease_out(c.lt / e.d), 0.4)
    c.img = cv2.addWeighted(np.ascontiguousarray(c.img, dtype=np.float32), 0.92, _grade(c.img, "bw"), 0.08, 0.0)
    col = _col(c, e, YELLOW) + (255,)
    lay, d = layer(c); D = c.D
    s = D * 0.1; bx, by = c.W * 0.05, c.H * 0.06                           # the pause icon, top left
    d.rounded_rectangle([bx, by, bx + s, by + s], max(4, int(D * 0.015)), fill=(0, 0, 0, 150))
    for fx_ in (0.25, 0.6):
        d.rectangle([bx + s * fx_, by + s * 0.25, bx + s * (fx_ + 0.17), by + s * 0.75], fill=(255, 255, 255, 230))
    lab = cached(e, "lab", lambda: text_img(e.text(default="look here"), D * 0.07, "hand", col[:3], shadow=max(2, int(D / 180))))
    lx = clamp(e.num("label_x", 0.72), 0.05, 0.95)
    side = 1 if lx * c.W >= c.fx else -1
    tx = clamp(c.W * lx, lab.width * 0.55 + c.W * 0.02, c.W * 0.98 - lab.width * 0.55)
    ty = max(c.fy - c.fw * 2.2, lab.height * 0.6 + c.H * 0.04)
    pts = arrow_pts(tx - side * D * 0.05, ty + D * 0.06, c.fx + side * c.fw * 0.75, c.fy - c.fw * 0.35, 0.3 * side)
    k = ease_out((c.lt - 0.15) / 0.4); wd = max(3, int(D / 140))
    hand_path(d, pts, col, wd, k)                                          # the marker arrow draws itself
    if k >= 0.99:
        arrow_head(d, pts, col, wd, D * 0.04)
    bb = lay.getbbox()                                                     # composite only where the marker drew
    if bb:
        comp(c, lay.crop(bb), bb[0], bb[1])
    place(c, lab, tx, ty - lab.height * 0.2, 0.7 + 0.3 * ease_back(c.lt / 0.3), -6 * side, clamp(c.lt / 0.1), guard=True)


# ================================================================ 9. glass-widgets (rewritten: the member's own data only)
GW_KEYS = ("text", "label", "name", "bars", "event", "ring", "song", "pill")
GW_SIMPLE = ("text", "label", "name", "pill")


def _given(d, k):
    return str(d.get(k) or "").strip() != ""


def _gw_check(d):
    if not any(_given(d, k) for k in GW_KEYS):
        return ("draws only your own data - give at least one of: text (+ title, sub) / label / name (+ handle) / bars / event "
                "(+ day, date) / ring / song / pill")
    if d.get("look") == "simple" and not any(_given(d, k) for k in GW_SIMPLE):
        return "the simple look shows text / label / name / pill - use look full for bars / event / ring / song"
    return None


def _split2(s):
    s = str(s)
    return (s.split("::", 1) + [""])[:2] if "::" in s else (s, "")


def _fit(s, max_w, kind, size):
    size = int(size)
    while size > 6 and font(kind, size).getlength(s) > max_w:
        size = int(size * 0.93)
    return font(kind, size)


def _frost(c, blur, q=4):
    """the live frame frosted, kept at 1/q of the resolution - every glass panel of this frame samples it"""
    sm = cv2.resize(c.img, (max(1, c.W // q), max(1, c.H // q)), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(sm, (0, 0), blur / q), c.W / sm.shape[1], c.H / sm.shape[0]


def _glass(c, F, w, h, r, cx, cy, amt=0.14, tint=(255, 255, 255), dark=0.0, alpha=240):
    """a frosted glass panel: the blurred frame behind it (bilinear from the small frost), tinted, rounded, thin white rim"""
    sm, qx, qy = F
    w, h = max(2, int(w)), max(2, int(h)); x0, y0 = int(cx - w / 2), int(cy - h / 2)
    mx = np.clip((np.arange(x0, x0 + w, dtype=np.float32) + 0.5) / qx - 0.5, 0, sm.shape[1] - 1)
    my = np.clip((np.arange(y0, y0 + h, dtype=np.float32) + 0.5) / qy - 0.5, 0, sm.shape[0] - 1)
    reg = cv2.remap(sm, np.ascontiguousarray(np.broadcast_to(mx[None, :], (h, w))), np.ascontiguousarray(np.broadcast_to(my[:, None], (h, w))),
                    cv2.INTER_LINEAR)
    reg = reg * ((1 - dark) * (1 - amt)) + np.float32(tint) / 255 * amt
    im = Image.fromarray((np.clip(reg, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(r), fill=alpha); im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle([1, 1, w - 2, h - 2], int(r), outline=(255, 255, 255, 120), width=max(2, int(c.D // 540)))
    return im


def _gw_static(c, e, kind, w, h, u):
    """the parts of a widget that never change (text, chip) on a transparent layer the size of the panel"""
    o = e.o; A = tuple(c.accent); wt = (255, 255, 255)
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "stat":
        S = w
        if _given(o, "title"):
            d.ellipse([S * 0.1, S * 0.115, S * 0.16, S * 0.175], fill=A + (255,))
            d.text((S * 0.2, S * 0.145), str(o["title"]), font=_fit(str(o["title"]), S * 0.72, "uim", S * 0.085), fill=wt + (235,), anchor="lm")
        t = str(o["text"])
        d.text((S * 0.08, S * 0.2), t, font=_fit(t, S * 0.84, "uib", S * 0.44), fill=wt + (255,))
        for j, ln in enumerate([x for x in str(o.get("sub") or "").split("|") if x.strip()][:2]):
            d.text((S * 0.1, S * (0.7 + 0.11 * j)), ln, font=_fit(ln, S * 0.82, "uim", S * 0.085), fill=wt + (235,))
    elif kind == "progress":
        bh = h; lab = str(o["label"])
        d.ellipse([bh * 0.17, bh * 0.2, bh * 0.28, bh * 0.31], fill=A + (255,))
        d.text((bh * 0.36, bh * 0.255), lab, font=_fit(lab, w - bh * 0.53, "uim", bh * 0.19), fill=wt + (240,), anchor="lm")
    elif kind == "profile":
        bh = h; av = face_chip(c, e, bh * 0.62)
        im.alpha_composite(av, (int(w - bh * 0.19 - av.width), int((h - av.height) / 2)))
        tw = w - bh * 0.2 - av.width - bh * 0.35; name = str(o["name"])
        if _given(o, "handle"):
            d.text((bh * 0.2, bh * 0.36), name, font=_fit(name, tw, "uib", bh * 0.22), fill=wt + (255,), anchor="lm")
            d.text((bh * 0.2, bh * 0.66), str(o["handle"]), font=_fit(str(o["handle"]), tw, "uim", bh * 0.14), fill=wt + (215,), anchor="lm")
        else:
            d.text((bh * 0.2, bh * 0.5), name, font=_fit(name, tw, "uib", bh * 0.24), fill=wt + (255,), anchor="lm")
    elif kind == "bars":
        label = _split2(o["bars"])[1]
        if label:
            d.text((24 * u, 30 * u), label, font=_fit(label, w - 48 * u, "mono", 15 * u), fill=wt + (220,), anchor="lm")
    elif kind == "song":
        A2 = tuple(int(v * 0.72) for v in A); S = int(96 * u)
        t = np.linspace(0, 1, S, dtype=np.float32)[:, None, None]
        art = Image.fromarray(np.concatenate([(np.float32(A) * (1 - t) + np.float32(A2) * t) * np.ones((1, S, 1), np.float32),
                                              np.full((S, S, 1), 255, np.float32)], 2).astype(np.uint8), "RGBA")
        am = Image.new("L", art.size, 0); ImageDraw.Draw(am).rounded_rectangle([0, 0, S - 1, S - 1], int(16 * u), fill=255); art.putalpha(am)
        ad = ImageDraw.Draw(art); on = _on(A) + (255,)                       # a plain music note
        ad.ellipse([S * 0.3, S * 0.58, S * 0.5, S * 0.74], fill=on); ad.rectangle([S * 0.46, S * 0.24, S * 0.51, S * 0.66], fill=on)
        ad.polygon([(S * 0.51, S * 0.24), (S * 0.72, S * 0.32), (S * 0.72, S * 0.42), (S * 0.51, S * 0.34)], fill=on)
        im.alpha_composite(art, (int(22 * u), int(22 * u)))
        d.text((134 * u, 44 * u), "NOW PLAYING", font=font("mono", 15 * u), fill=wt + (200,), anchor="lm")
        song = str(o["song"])
        d.text((134 * u, 78 * u), song, font=_fit(song, w - 154 * u, "uib", 28 * u), fill=wt + (255,), anchor="lm")
        if _given(o, "song_sub"):
            d.text((134 * u, 108 * u), str(o["song_sub"]), font=_fit(str(o["song_sub"]), w - 154 * u, "uim", 20 * u), fill=wt + (200,), anchor="lm")
        cxm, cym = w / 2, 184 * u
        d.polygon([(cxm - 12 * u, cym - 16 * u), (cxm - 12 * u, cym + 16 * u), (cxm + 16 * u, cym)], fill=wt + (255,))
        for sg in (-1, 1):
            x = cxm + sg * 80 * u
            for dx in (-10, 4):
                d.polygon([(x + sg * dx * u, cym - 11 * u), (x + sg * dx * u, cym + 11 * u), (x + sg * (dx + 16) * u, cym)], fill=wt + (220,))
    elif kind == "event":
        top = 22 * u
        if _given(o, "day"):
            d.text((26 * u, 36 * u), str(o["day"]).upper(), font=font("uib", 22 * u), fill=_soft(A, 0.25) + (255,), anchor="lm")
        if _given(o, "date"):
            d.text((26 * u, 82 * u), str(o["date"]), font=_fit(str(o["date"]), w - 52 * u, "uib", 56 * u), fill=wt + (255,), anchor="lm")
        if _given(o, "day") or _given(o, "date"):
            top = 120 * u
        d.rounded_rectangle([22 * u, top, w - 22 * u, top + 48 * u], 12 * u, fill=A + (215,))
        ev = str(o["event"])
        d.text((36 * u, top + 24 * u), ev, font=_fit(ev, w - 72 * u, "uib", 22 * u), fill=_on(A) + (255,), anchor="lm")
    elif kind == "ring":
        val, label = _split2(o["ring"]); R = w; rr = R * 0.34
        d.ellipse([R / 2 - rr, R / 2 - rr - 8 * u, R / 2 + rr, R / 2 + rr - 8 * u], outline=wt + (60,), width=max(2, int(16 * u)))
        d.text((R / 2, R / 2 - 8 * u), val.strip(), font=_fit(val.strip(), rr * 1.2, "uib", 52 * u), fill=wt + (255,), anchor="mm")
        if label:
            d.text((R / 2, R - 26 * u), label, font=_fit(label, R * 0.8, "uim", 20 * u), fill=wt + (210,), anchor="mm")
    return im


def _gw_anim(c, e, kind, im, w, h, u):
    """the parts that move: the progress bar, the bars rising, the ring filling, the play line"""
    A = tuple(c.accent); wt = (255, 255, 255); d = ImageDraw.Draw(im)
    if kind == "progress":
        bh = h; p = ease_inout(c.lt / max(0.3, e.d * 0.85))
        d.rounded_rectangle([bh * 0.17, bh * 0.5, w - bh * 0.17, bh * 0.6], bh * 0.05, fill=wt + (70,))
        d.rounded_rectangle([bh * 0.17, bh * 0.5, bh * 0.17 + (w - bh * 0.34) * max(0.04, p), bh * 0.6], bh * 0.05, fill=wt + (245,))
        d.text((bh * 0.17, bh * 0.78), f"{int(p * 100)}%", font=font("uim", bh * 0.14), fill=wt + (210,), anchor="lm")
    elif kind == "bars":
        vals, label = _split2(e.o["bars"]); toks = [x.strip() for x in str(vals).split("|") if x.strip()][:9]
        nums = [max(0.0, num_parts(t)[0]) for t in toks]; top = max(nums) or 1.0; best = toks[nums.index(max(nums))]
        y_in = (56 if label else 22) * u
        inn = rrect(w - 36 * u, h - y_in - 18 * u, 20 * u, (250, 248, 244, 255)); di = ImageDraw.Draw(inn); iw, ih = inn.size
        dk = _deep(A); lt_ = _soft(dk, 0.35)
        di.text((16 * u, 18 * u), best, font=_fit(best, iw - 32 * u, "anton", 44 * u), fill=dk + (255,))
        n = len(nums); gx0, gx1, gy1 = 16 * u, iw - 16 * u, ih - 18 * u; bw = (gx1 - gx0) / n * 0.66
        for j, v in enumerate(nums):
            q = ease_out((c.lt - 0.35 - 0.05 * j) / 0.4); hh = (ih * 0.42) * v / top * q; x0 = gx0 + (gx1 - gx0) * j / n
            if hh > 1:
                di.rounded_rectangle([x0, gy1 - hh, x0 + bw, gy1], max(1, int(5 * u)), fill=(lt_ if v == top else dk) + (255,))
        im.alpha_composite(inn, (int(18 * u), int(y_in)))
    elif kind == "ring":
        val, _ = _split2(e.o["ring"]); R = w; rr = R * 0.34
        v, unit, _d = num_parts(val)
        frac = clamp(v / 100) if "%" in val else 1.0
        rp = ease_inout((c.lt - 0.4) / 1.0) * frac
        if rp > 0.002:
            d.arc([R / 2 - rr, R / 2 - rr - 8 * u, R / 2 + rr, R / 2 + rr - 8 * u], -90, -90 + 360 * rp, fill=A + (255,), width=max(2, int(16 * u)))
    elif kind == "song":
        pp = clamp(c.lt / max(0.5, e.d))
        d.rounded_rectangle([22 * u, 140 * u, w - 22 * u, 146 * u], 3 * u, fill=wt + (70,))
        d.rounded_rectangle([22 * u, 140 * u, 22 * u + (w - 44 * u) * pp, 146 * u], 3 * u, fill=wt + (240,))
    return im


def _gw_plan(c, e, simple):
    """[(kind, w, h, cx, cy, front)] in the order they pop in; columns stack only the widgets that have data"""
    o = e.o; W, H = c.W, c.H; u = c.D / 1080; out = []
    if simple:
        mg = c.D * 0.055; S = c.D * 0.31; y = H * 0.07; bw, bh = c.D * 0.37, c.D * 0.15
        if _given(o, "text"):
            out.append(("stat", S, S, mg + S / 2, y + S / 2, False))
        ry = y
        for kind in ("progress", "profile"):
            if _given(o, "label" if kind == "progress" else "name"):
                out.append((kind, bw, bh, W - mg - bw / 2, ry + bh / 2, False)); ry += bh + mg * 0.45
        return out
    left, right = [], []
    if _given(o, "text"):
        left.append(("stat", 300 * u, 300 * u))
    if _given(o, "label"):
        right.append(("progress", 400 * u, 150 * u))
    if _given(o, "name"):
        right.append(("profile", 400 * u, 150 * u))
    if _given(o, "bars"):
        left.append(("bars", 330 * u, 330 * u if _split2(o["bars"])[1] else 300 * u))
    if _given(o, "song"):
        right.append(("song", 360 * u, 220 * u))
    if _given(o, "event"):
        left.append(("event", 330 * u, 190 * u if (_given(o, "day") or _given(o, "date")) else 92 * u))
    if _given(o, "ring"):
        right.append(("ring", 250 * u, 250 * u))
    pos = {}
    for col, side in ((left, -1), (right, 1)):
        y = 118 * u
        for kind, w, h in col:
            x = 50 * u + w / 2 if side < 0 else W - 50 * u - w / 2
            pos[kind] = (kind, w, h, x, y + h / 2, False); y += h + 24 * u
    for kind in ("stat", "progress", "profile", "bars", "song", "event", "ring"):      # fx.py's pop-in order
        if kind in pos:
            out.append(pos[kind])
    return out


def _gw_pill(c, e, F, simple):
    pre, hi = (str(e.o["pill"]).split("|", 1) + [""])[:2]
    f1, f2 = font("uim", c.D * 0.045), font("uib", c.D * 0.045)
    tw = f1.getlength(pre) + f2.getlength(hi); ph = c.D * 0.105; pw = min(tw + ph * 0.9, c.W * 0.92)
    py = c.H * (0.865 if simple else 0.875)
    q = _glass(c, F, pw, ph, ph / 2, c.W / 2, py, amt=0.16, tint=(70, 70, 76)); d = ImageDraw.Draw(q)
    d.text(((pw - tw) / 2, ph / 2), pre, font=f1, fill=(255, 255, 255, 255), anchor="lm")
    d.text(((pw - tw) / 2 + f1.getlength(pre), ph / 2), hi, font=f2, fill=_soft(tuple(c.accent), 0.3) + (255,), anchor="lm")
    return shadowed(q, max(4, int(14 * c.D / 1080)), max(2, int(6 * c.D / 1080)), 70), py


def _gw_radius(kind, w, h, u):
    return {"progress": h * 0.28, "profile": h * 0.28, "bars": 44 * u, "song": 40 * u, "event": min(40 * u, h * 0.3),
            "ring": 56 * u}.get(kind, min(w, h) * 0.2)


@effect("glass-widgets", "frosted glass widgets with your own numbers and words float around your head",
        kind="graphic", value=2, aspect="any", dur=(2.0, 4.0), heavy=True, face="grade",
        caps=lambda o: "keep" if o.get("look") == "simple" else "off",
        looks={"simple": None, "full": None},
        check=_gw_check,
        params={"look": "full (default: up to 7 panels in two columns + the pill) | simple (3 panels + the pill)",
                "text": "the big text / number of the stat tile (yours - e.g. your real subscriber count)",
                "title": "the stat tile's small title", "sub": "1-2 small lines under it (joined by |)",
                "label": "a progress panel: its line (the bar fills over the beat)",
                "name": "a profile panel with your face: your name", "handle": "your handle under the name (optional)",
                "bars": "full look: your real values joined by | with an optional label after :: (e.g. 12K|9K|7K::views)",
                "event": "full look: a calendar panel line", "day": "its day (optional)", "date": "its date (optional)",
                "ring": "full look: a ring with your real number (72%::label; a % fills the ring to it)",
                "song": "full look: a now-playing panel with your track / title", "song_sub": "its small second line (optional)",
                "pill": "the glass pill under you, in front: your words; text after | is highlighted",
                "grade": "warm (default) | none | moody | cool | bw | pop - the grade under the glass",
                "dark": "how dark the glass is (0.22)"},
        demo={"text": "13", "title": "Crew", "sub": "arrival|day", "label": "Rendering with talkfx", "name": "YT Reaper",
              "event": "Crew-13 arrival", "pill": "Edited with |YT Reaper", "dur": 3.0})
def fx_glass_widgets(c, e):
    prob = _gw_check(dict(e.o, look=e.look))
    if prob:
        raise Refuse(f"glass-widgets: {prob}")
    simple = e.look == "simple"; u = c.D / 1080
    g = str(e.o.get("grade", "warm") or "warm").lower()
    k0 = ramp(c, e, 0.3, 0)
    if g != "none":
        if g not in GRADES:
            raise Refuse(f"glass-widgets: grade {g!r} - use none or one of {', '.join(GRADES)}")
        c.img = cv2.addWeighted(np.ascontiguousarray(c.img, dtype=np.float32), 1 - 0.6 * k0, _grade(c.img, g), 0.6 * k0, 0.0)
    al = fade(c, e); gd = clamp(e.num("dark", 0.2 if simple else 0.22), 0, 0.9)
    F = _frost(c, max(8, int(c.D // 27)))
    plan = cached(e, "plan", lambda: _gw_plan(c, e, simple))
    step, pd, fa = (0.12, 0.3, 0.1) if simple else (0.07, 0.32, 0.08)
    for i, (kind, w, h, x, y, front) in enumerate(plan):
        t0 = step * i
        if c.lt < t0:
            continue
        gl = _glass(c, F, w, h, _gw_radius(kind, w, h, u), x, y, amt=0.14, dark=gd)
        _gw_anim(c, e, kind, gl, w, h, u)                                   # moving parts first, the text stays on top
        gl.alpha_composite(cached(e, "st_" + kind, lambda: _gw_static(c, e, kind, w, h, u)))
        bob = 6 * u * math.sin(2 * math.pi * (c.lt * 0.55 + i * 0.17))
        place(c, gl, x, y + bob, 0.6 + 0.4 * pop(c, t0, pd), 0, al * clamp((c.lt - t0) / fa), behind=True)
    if _given(e.o, "pill"):                                                # in FRONT, under the chin - face-guarded
        t0 = 0.4 if simple else 0.07 * len(plan)
        if c.lt >= t0:
            pill, py = _gw_pill(c, e, F, simple)
            place(c, pill, c.W / 2, py, 0.7 + 0.3 * pop(c, t0, pd), 0, al * clamp((c.lt - t0) / fa), guard=True)


# (name, demo params) of every effect in this batch - tools/talkfx_selftest.py renders each on a synthetic frame
SELFTEST = [
    ("lean-in", {"zoom": 1.45}),
    ("slow-push", {"zoom": 1.6}),
    ("moody", {"grade": "moody"}), ("moody", {"grade": "bw"}), ("moody", {"grade": "warm"}), ("moody", {"grade": "cool"}),
    ("moody", {"grade": "pop"}),
    ("spotlight", {}),
    ("spotlight", {"text": "CANADA"}),
    ("led-sign", {"text": "CANADA"}),
    ("led-sign", {"text": "TWO|LINES"}),
    ("rabbit-hole", {}),
    ("dot-reveal", {}),
    ("pause-point", {"text": "look here"}),
    ("glass-widgets", {"text": "13", "title": "Crew", "sub": "arrival|day", "label": "Rendering with talkfx", "name": "YT Reaper",
                       "event": "Crew-13 arrival", "pill": "Edited with |YT Reaper"}),
    ("glass-widgets", {"bars": "3|2|1::test values", "ring": "50%::test", "song": "test track", "song_sub": "test line",
                       "event": "test line", "day": "MON", "date": "1", "pill": "test |pill", "look": "full"}),
]
