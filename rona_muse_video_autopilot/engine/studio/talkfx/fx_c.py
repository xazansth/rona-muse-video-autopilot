# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx batch "c" - CARDS AND THE MEMBER'S MEDIA: noise, lineup, orbit, carousel-spin, phone-fan, profile-wall, check-pills, broll-split, headline-wall, pastel-word.
Ported from scripts/fx.py of claude-video-effects (MIT, Copyright (c) 2026 Vibha Ramprakash) - studio/talkfx/LICENSES-third-party.md.
Follow THE PATTERN in the studio/talkfx/__init__.py docstring (studio/talkfx/fx_core.py is the worked example). Edit ONLY this file.

What changed from fx.py (brand-free, the member's own media / words / numbers only):
- images are REQUIRED where fx.py faked "different reels" with re-graded frames of the speaker's own clip (noise, orbit,
  carousel-spin, phone-fan, profile-wall, check-pills, broll-split): the member's folder or the project's literal broll/ files.
- every default copy is gone: the author's name / handle, her effect names (lineup), another creator's reel titles naming AI
  products with view counts (headline-wall), the invented 197,000 / 672K numbers. Numbers are REQUIRED and shown as given.
- profile-wall has no Posts / Reels / Tagged tab row (a platform's profile UI); Follow buttons and pills take the theme accent
  (c.accent) instead of the platform blue / purple; phone-fan's phones are generic (a punch-hole camera, no notch).
- sizes come from the design width c.D (16:9 aware) and cards are capped by the frame height, so 16:9 never gets frame-tall cards.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

from studio.talkfx import effect
from studio.talkfx.core import *  # noqa: F401,F403
from studio.talkfx.core import (CREAM, INK, WHITE, Refuse, card, cached, clamp, comp, cursor, ease_back, ease_inout, ease_out, fade,  # noqa: F811
                                face_chip, fit_size, font, glass, lines_fit, np_thumb_pil, num_parts, place, ramp, rand, rrect,
                                shadowed, shift, text_img, thumb_grid, tick, to_np)

# demo / reel images: literal b-roll the tool ships (library/stock, the members' fallback b-roll pool) - never another creator's reels
DEMO_IMAGES = ["library/stock/" + n + ".mp4" for n in (
    "anthony-shkraba-production-business", "editing-friends-business-real", "planning-business-real-estate", "reading-books-business-real",
    "man-happy-raise-business", "coding-business-real-estate", "land-broll-business-real", "circle-friends-emotion", "money-overlays-6")]
TEST_IMAGES = DEMO_IMAGES[:4]


# ================================================================ shared helpers
def _items(e, key="text", need=True):
    """a list param (JSON list or "a|b|c") -> clean strings; Refuse when it is REQUIRED and empty (never default copy)"""
    v = e.o.get(key)
    vals = v if isinstance(v, (list, tuple)) else ([] if v is None else str(v).split("|"))
    out = [str(x).strip() for x in vals if str(x).strip()]
    if not out and need:
        raise Refuse(f"{e.name}: needs {key} - the member's own words, joined by |")
    return out


def _cards(e):
    if not e.cards:
        raise Refuse(f"{e.name}: needs images - the member's own reels / screenshots or the project's broll/ files")
    return e.cards


def _lum(col):
    return (0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]) / 255


def _on(col):
    """readable text colour on a fill of col (the accent can be light or dark)"""
    return INK if _lum(col) > 0.6 else WHITE


def _deep(col, lim=0.45):
    """the accent darkened until it reads as text on white"""
    l = _lum(col)
    return tuple(int(x) for x in col[:3]) if l <= lim else tuple(int(x * lim / l) for x in col[:3])


def _cw(c, size, cap=0.38):
    """card width: size x the design width, capped so a 9:16 card stays under cap x the frame height (16:9 has little room)"""
    return int(max(8, min(c.D * size, c.H * cap * 9 / 16)))


def _wide(c, k=1.5):
    """horizontal stretch for rings / arcs: 1 in 9:16, up to k in 16:9 (use the width the frame has)"""
    return min(k, c.W / c.D)


def _is_num(v):
    return v is not None and any(ch.isdigit() for ch in str(v))


def _count(spec, k=1.0):
    """'197,000' / '12.4K' / '59%' / '$1,200' counted up to k (0-1) in the member's own format"""
    s = str(spec).strip()
    v, suf, dec = num_parts(s)
    j = 0
    while j < len(s) and not (s[j].isdigit() or s[j] in ".-"):
        j += 1
    n = v * clamp(k)
    commas = "," in s or (not suf and not dec and v >= 10000)
    body = (f"{n:,.{dec}f}" if commas else f"{n:.{dec}f}") if dec else (f"{int(round(n)):,}" if commas else str(int(round(n))))
    return s[:j] + body + suf


class _Pile:
    """cards that stopped moving (fixed frame position, full size, no rotation left to apply) are merged into ONE cached layer:
    one composite a frame instead of one per card (noise / headline-wall pile up to 16 cards)"""

    def __init__(self, W, H):
        self.canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.n = 0; self.box = None; self.arr = None

    def add(self, im, cx, cy):
        """the same pixel position place(c, im, cx, cy) would use"""
        x, y = int(round(cx - im.width / 2)), int(round(cy - im.height / 2))
        x0, y0 = max(0, x), max(0, y); x1, y1 = min(self.canvas.width, x + im.width), min(self.canvas.height, y + im.height)
        self.n += 1
        if x1 <= x0 or y1 <= y0:
            return
        self.canvas.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))
        b = self.box
        self.box = (x0, y0, x1, y1) if b is None else (min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))
        self.arr = to_np(self.canvas.crop(self.box))

    def draw(self, c, alpha, behind=True):
        if self.arr is not None:
            comp(c, self.arr, self.box[0], self.box[1], alpha, behind=behind)


def _coprime_step(n):
    for s in (3, 2, 5, 7, 11):
        if math.gcd(s, n) == 1:
            return s
    return 1


# ================================================================ 1. noise - reels pile up behind the head
@effect("noise", "your reels pile up behind your head, one every quarter second",
        kind="graphic", value=1, caps="keep", aspect="any", needs=("images",), dur=(1.5, 3.5),
        params={"images": "REQUIRED: the member's own reels / screenshots folder, or the project's literal broll/ files",
                "size": "card width as a share of the design width (0.34)"},
        demo={"images": DEMO_IMAGES})
def fx_noise(c, e):
    cards_in = _cards(e)
    cw = _cw(c, e.num("size", 0.34), 0.45)

    def setup():
        r = rand(e); n = min(16, max(4, int(e.d / 0.22)))
        return [(r.uniform(0.14, 0.86), r.uniform(0.12, 0.52), r.uniform(-7, 7)) for _ in range(n)]
    pos = cached(e, "pos", setup)
    cards = cached(e, "cards", lambda: [card(im, cw) for im in cards_in])
    tilted = cached(e, "tilt", lambda: [cards[i % len(cards)].rotate(r, Image.BICUBIC, expand=True) for i, (_, _, r) in enumerate(pos)])
    if "pile" not in e.state or c.lt < e.state["pile"].n * 0.22 + 0.03:      # (a jump back in time starts the pile again)
        e.state["pile"] = _Pile(c.W, c.H)
    pile = e.state["pile"]
    out = fade(c, e)
    while pile.n < len(pos) and c.lt >= pile.n * 0.22 + 0.25:               # landed cards join the pile (drawn once a frame)
        x, y, _ = pos[pile.n]; pile.add(tilted[pile.n], x * c.W, y * c.H)
    pile.draw(c, out)
    for i in range(pile.n, len(pos)):
        x, y, r = pos[i]; t0 = i * 0.22
        if c.lt < t0:
            break
        k = ease_back((c.lt - t0) / 0.25)
        place(c, tilted[i], x * c.W, y * c.H, 0.6 + 0.4 * k, 0, clamp((c.lt - t0) / 0.08) * out, behind=True)


# ================================================================ 2. lineup - numbered tiles on two arcs above the head
def _tile(i, name, tw):
    im = rrect(tw, int(tw * 1.25), tw * 0.16, (24, 24, 28, 225), (255, 255, 255, 60), 2); d = ImageDraw.Draw(im)
    num = text_img(f"{i + 1:02d}", tw * 0.42, "serif", CREAM)
    im.alpha_composite(num, ((tw - num.width) // 2, int(tw * 0.04)))
    words = name.split(" ")
    lines = [" ".join(words[:len(words) // 2 or 1]), " ".join(words[len(words) // 2 or 1:])] if len(name) > 10 else [name]
    lines = [ln for ln in lines if ln]
    fs = tw * 0.15
    while fs > 6 and max(font("ui", fs).getlength(ln) for ln in lines) > tw * 0.9:     # long words shrink instead of spilling out
        fs *= 0.92
    f = font("ui", fs)
    for j, ln in enumerate(lines):
        d.text((tw / 2, tw * (0.78 + 0.19 * j)), ln, font=f, fill=(255, 255, 255, 235), anchor="mm")
    return shadowed(im, 8, 5, 90)


@effect("lineup", "numbered tiles fan out in an arc above your head",
        kind="graphic", value=2, caps="keep", aspect="any", needs=("text",), dur=(1.5, 3.0),
        aliases=("line-up",),
        params={"text": "REQUIRED: the tile names joined by | (the member's own list, up to 16)"},
        demo={"text": "Hook|Story|B-roll|Captions|Music|Sound|Zooms|Cuts|Thumbnail|Title"})
def fx_lineup(c, e):
    names = cached(e, "names", lambda: _items(e)[:16])
    tw = int(c.D * 0.105)
    tiles = cached(e, "tiles", lambda: [_tile(i, n, tw) for i, n in enumerate(names)])
    n = len(tiles); outer = math.ceil(n / 2 + 0.5); inner = n - outer
    cx, cy = c.W / 2 * 0.6 + c.fx * 0.4, c.fy + c.fw * 0.3
    sx = _wide(c)                                                          # 16:9: a wider arc, same height
    room = max(c.D * 0.2, cy - tw * 1.25 * 0.6)                            # the outer arc never leaves the frame top
    slots = []
    for cnt, R in ((outer, c.D * 0.47), (inner, c.D * 0.33)):
        ry = min(R * 1.05, room * R / (c.D * 0.47))
        for k in range(cnt):
            a = math.pi / 2 if cnt == 1 else math.pi * (0.94 - 0.88 * k / (cnt - 1))
            slots.append((cx + R * sx * math.cos(a), cy - ry * math.sin(a), math.degrees(a - math.pi / 2) * 0.3))
    out = fade(c, e)
    for i, (x, y, r) in enumerate(slots[:n]):
        t0 = 0.035 * i
        if c.lt < t0:
            continue
        k = ease_back((c.lt - t0) / 0.3)
        place(c, tiles[i], x, y + (1 - k) * c.D * 0.037, 0.5 + 0.5 * k, r, clamp((c.lt - t0) / 0.1) * out, behind=True)


# ================================================================ 3. orbit - cards circle the head (behind at the top, in front at the bottom)
@effect("orbit", "your reels circle your head: in front at the bottom, behind you at the top",
        kind="graphic", value=1, caps="keep", aspect="any", needs=("images",), dur=(2.0, 4.0),
        params={"images": "REQUIRED: the member's own reels / screenshots folder, or the project's literal broll/ files",
                "count": "cards on the ring (6, 2-12)", "speed": "turn speed in radians a second (1.9)",
                "size": "card width as a share of the design width (0.2)"},
        demo={"images": DEMO_IMAGES})
def fx_orbit(c, e):
    cards_in = _cards(e)
    K = int(clamp(e.num("count", 6), 2, 12)); cw = _cw(c, e.num("size", 0.2), 0.3)
    cards = cached(e, "cards", lambda: [card(im, cw) for im in cards_in])
    intro, out = ease_out(c.lt / 0.4), fade(c, e, 0.25)
    rx, ry = c.D * 0.38 * _wide(c, 1.4) * intro, max(c.fw * 1.5, c.H * 0.1)
    oy = c.fy + c.fw * 0.9
    sp = e.num("speed", 1.9)
    items = sorted((math.sin(th), th, i) for i, th in ((i, i * 2 * math.pi / K + c.lt * sp) for i in range(K)))
    for depth, th, i in items:
        place(c, cards[i % len(cards)], c.fx + rx * math.cos(th), oy + ry * math.sin(th), (0.78 + 0.24 * (depth + 1) / 2) * (0.5 + 0.5 * intro),
              -6 * math.cos(th), out * clamp(c.lt / 0.15), behind=depth < 0, guard=depth >= 0)


# ================================================================ 4. carousel-spin - a 3D ring of cards spins round you and stops
@effect("carousel-spin", "your reels spin around you in a 3D carousel, then slow to a stop",
        kind="graphic", value=1, caps="keep", aspect="any", needs=("images",), dur=(2.0, 4.0),
        params={"images": "REQUIRED: the member's own reels / screenshots folder, or the project's literal broll/ files",
                "count": "cards on the ring (6-12, default = the images, 6 at least)", "size": "card width as a share of the design width (0.3)",
                "turns": "how far the ring turns before it stops (1.1)"},
        demo={"images": DEMO_IMAGES})
def fx_carousel_spin(c, e):
    cards_in = _cards(e)
    K = int(clamp(e.num("count", max(6, min(12, len(cards_in)))), 3, 16)); cw = _cw(c, e.num("size", 0.3), 0.36)
    ry = c.D * 0.124

    def fit():
        """the ring's centre under the face, and the card size, so the FRONT cards (depth 1, x1.06) end above the frame's bottom
        (16:9 / a Head Cast framing with the chest at the bottom cut a third of them off): up towards the chin first, then smaller"""
        lim = c.H * 0.97; dy = c.fw * 1.8; w = cw
        over = lambda d_, w_: c.fy + d_ + ry + w_ * 16 / 9 * 1.06 / 2 - lim
        if over(dy, w) > 0:
            dy = max(c.fw * 1.2, dy - over(dy, w))
        if over(dy, w) > 0:
            w = max(cw * 0.55, (lim - c.fy - dy - ry) / (16 / 9 * 1.06 / 2))
        return dy, int(w)
    dy, cw = cached(e, "fit", fit)

    def mk():
        out = []
        for im in cards_in:
            f = card(im, cw); a = np.asarray(f).copy(); a[..., :3] = (a[..., :3] * 0.55).astype(np.uint8)
            out.append((f, Image.fromarray(a, "RGBA")))
        return out
    cards = cached(e, "cards", mk)
    k = ramp(c, e, 0.3, 0.25)
    if k > 0:                                                              # the room dims around you (you stay lit: matte)
        w, h = max(2, c.W // 4), max(2, c.H // 4)                          # a smooth light map: quarter size is plenty
        yy, xx = np.ogrid[0:h, 0:w]
        d = ((xx * (c.W / w) - c.fx) / (c.W * 0.55)) ** 2 + ((yy * (c.H / h) - (c.fy + c.H * 0.15)) / (c.H * 0.5)) ** 2
        dim = cv2.resize((1 - k * 0.5 * np.clip(d, 0, 1) - k * 0.12).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_LINEAR)
        ml = light_matte(c)                                                # choked: no pale rim at the hair
        c.img *= (dim + (1 - dim) * ml)[..., None]
    p = clamp(c.lt / e.d); spin = e.num("turns", 1.1) * 2 * math.pi * (1 - (1 - p) ** 2.4)
    intro, out = ease_out(c.lt / 0.45), fade(c, e, 0.25)
    R = c.D * 0.56 * _wide(c) * intro
    cy = c.fy + dy
    n = len(cards); step = _coprime_step(n)                                # neighbours show different images
    items = sorted((math.cos(i * 2 * math.pi / K + spin), i * 2 * math.pi / K + spin, i) for i in range(K))
    for depth, th, i in items:
        f, dk = cards[(i * step) % n]; src = f if depth >= 0 else dk
        sx = max(0.06, abs(math.cos(th)) ** 0.6)                           # squashed by the angle: edge-on at the sides
        s = (0.72 + 0.34 * (depth + 1) / 2) * (0.5 + 0.5 * intro)
        w2, h2 = max(2, int(src.width * s * sx)), max(2, int(src.height * s))
        place(c, src.resize((w2, h2), Image.BILINEAR), c.fx + R * math.sin(th), cy + ry * depth, 1.0, 0,
              out * clamp(c.lt / 0.12) * (0.85 + 0.15 * depth), behind=depth < 0, guard=depth >= 0)


# ================================================================ 5. phone-fan - a hand of phones under a two-line headline (9:16)
def _phone(im, pw, ph):
    body = rrect(pw, ph, pw * 0.16, (14, 14, 16, 255)); b = max(3, pw // 33)
    body.alpha_composite(np_thumb_pil(im, pw - 2 * b, ph - 2 * b), (b, b))
    r = pw * 0.03; d = ImageDraw.Draw(body)                                # a generic punch-hole camera (no notch, no brand)
    d.ellipse([pw / 2 - r, b + ph * 0.022 - r, pw / 2 + r, b + ph * 0.022 + r], fill=(8, 8, 10, 255))
    return shadowed(body, 14, 8, 120)


@effect("phone-fan", "your reels fan out like a hand of phones in front of you, under a two-line headline",
        kind="graphic", value=1, caps="off", aspect="9:16", needs=("images", "text"), dur=(2.0, 3.0),
        params={"images": "REQUIRED: the member's own reels / screenshots folder, or the project's literal broll/ files",
                "text": "REQUIRED: the headline, lines joined by | (2 reads best; the last line sits in a white box)"},
        demo={"images": DEMO_IMAGES, "text": "Every clip|in one place."})
def fx_phone_fan(c, e):
    cards_in = _cards(e)
    W, H = c.W, c.H; al = fade(c, e)
    lines = cached(e, "lines", lambda: _items(e)[:3])
    S = cached(e, "sz", lambda: lines_fit(lines, c.D * 0.84, "uib", int(c.D * 0.08)))
    y = max(H * 0.06, c.fy - c.fw * 1.3 - S * 1.3 * len(lines))
    for j, ln in enumerate(lines):
        kj = clamp((c.lt - 0.05 - 0.1 * j) / 0.18); last = j == len(lines) - 1
        t = cached(e, ("t", j), lambda: text_img(ln, S, "uib", INK if last else WHITE, shadow=0 if last else 9))
        if last:
            bw = t.width - S * 0.15
            comp(c, cached(e, ("box", j), lambda: rrect(bw, S * 1.22, S * 0.08, (255, 255, 255, 255))), W / 2 - bw / 2, y, al * kj, guard=True)
        place(c, t, W / 2, y + S * 0.6, 1, 0, al * kj, guard=True); y += S * 1.3
    pw = int(c.D * 0.23); ph = int(pw * 2.0)
    phones = cached(e, "ph", lambda: [_phone(cards_in[i % len(cards_in)], pw, ph) for i in range(4)])
    cx = W / 2 * 0.5 + c.fx * 0.5; cy = max(c.fy + c.fw * 1.1 + ph / 2, H * 0.62)
    cy = min(cy, H - ph * 0.42)
    for i, o in enumerate((-1.5, -0.5, 0.5, 1.5)):
        q = ease_back((c.lt - 0.2 - 0.06 * i) / 0.4)
        place(c, phones[i], cx + o * c.D * 0.19 * q, cy + o * o * c.D * 0.025 * q, 0.9, -o * 11 * q, al * clamp((c.lt - 0.2) / 0.1), guard=True)


# ================================================================ 6. profile-wall - the member's grid on the wall + a real counter under the chin
def _pw_check(d):
    if not _is_num(d.get("count")):
        return "count must be the member's REAL number (e.g. 12,400 or 12.4K) - never invented"
    return None


@effect("profile-wall", "your own grid fills the wall behind you while your real number counts up under your chin",
        kind="graphic", value=3, caps="off", aspect="any", needs=("images", "count"), dur=(2.0, 4.0),
        check=_pw_check,
        params={"images": "REQUIRED: the member's own reels / screenshots (8 fill the grid; fewer repeat)",
                "count": "REQUIRED: the member's REAL number, written as it should read (12,400 / 12.4K / 59%)",
                "label": "what the number counts (it swaps in at 1.15 s; without it the number stays)",
                "name": "the member's own name / channel (adds the profile row with their face chip and a Follow button)",
                "sub": "a small line under the name (optional)"},
        demo={"images": DEMO_IMAGES, "count": "54", "label": "b-roll clips", "name": "YT Reaper", "sub": "stock library"})
def fx_profile_wall(c, e):
    cards_in = _cards(e)
    W, H = c.W, c.H; al = fade(c, e)
    cols = 4 if W <= H else 6

    def wall():
        pw = int(min(W * 0.92, c.D * 0.92 * cols / 4)); cell = int(pw * 0.9 / cols); gap = int(pw * 0.048 / max(1, cols - 1))
        gr = thumb_grid(cards_in, cols, 2, cell, gap)
        pad = max(int((pw - gr.width) / 2), int(c.D * 0.025))
        im = rrect(pw, gr.height + 2 * pad, c.D * 0.035, (16, 16, 18, 240))
        im.alpha_composite(gr, ((pw - gr.width) // 2, pad))                # no tab row: the member's grid only
        return shadowed(im, 20, 10, 110)
    wl = cached(e, "wall", wall)
    place(c, wl, W / 2, H * 0.04 + wl.height / 2, 0.94 + 0.06 * ease_out(c.lt / 0.35), 0, al * clamp(c.lt / 0.15), behind=True)
    name = str(e.o.get("name") or "").strip(); label = str(e.o.get("label") or "").strip()
    cw, chh = c.D * 0.76, c.D * (0.25 if name else 0.15)
    cy = min(H * 0.86, c.fy + c.fw * 2.6)
    g = glass(c, cw, chh, c.D * 0.045, W / 2, cy, amt=0.5, tint=(12, 12, 14)); d = ImageDraw.Draw(g)
    ny = chh * (0.33 if name else 0.5)
    final = _count(e.o["count"])
    nsz = cached(e, "nsz", lambda: fit_size(max(final, label, key=len), cw * 0.88, "uib", int(c.D * 0.075)))
    swap = clamp((c.lt - 1.15) / 0.2) if label else 0.0
    if swap < 1:
        d.text((cw / 2, ny), _count(e.o["count"], ease_out((c.lt - 0.2) / 0.8)), font=font("uib", nsz), fill=(255, 255, 255, int(255 * (1 - swap))), anchor="mm")
    if swap > 0:
        d.text((cw / 2, ny), label, font=font("uib", nsz), fill=(255, 255, 255, int(255 * swap)), anchor="mm")
    if name:
        cu = chh * 0.3
        av = face_chip(c, e, cu); g.alpha_composite(av, (int(chh * 0.14), int(chh * 0.58)))
        fn = font("uib", min(chh * 0.09, fit_size(name, cw - chh * 1.6, "uib", int(chh * 0.09))))
        d.text((chh * 0.52, chh * 0.68), name, font=fn, fill=(255, 255, 255, 255), anchor="lm")
        if e.o.get("sub"):
            d.text((chh * 0.52, chh * 0.8), str(e.o["sub"]), font=font("uim", chh * 0.075), fill=(170, 170, 176, 255), anchor="lm")
        on = c.lt >= e.d * 0.7
        d.rounded_rectangle([cw - chh * 0.95, chh * 0.62, cw - chh * 0.14, chh * 0.86], chh * 0.12, fill=((60, 60, 66, 255) if on else (255, 255, 255, 255)))
        d.text((cw - chh * 0.545, chh * 0.74), "Following" if on else "Follow", font=font("uib", chh * 0.08),
               fill=((255, 255, 255, 255) if on else (16, 16, 18, 255)), anchor="mm")
    place(c, g, W / 2, cy + (1 - ease_out((c.lt - 0.05) / 0.3)) * H * 0.1, 1, 0, al * clamp((c.lt - 0.05) / 0.12), guard=True)


# ================================================================ 7. check-pills - grid-paper room, boards behind you, accent pills get clicked
_gp = {}


def _paper(c):
    k = (c.W, c.H)
    if k not in _gp:
        g = np.ones((c.H, c.W, 3), np.float32) * np.float32([0.935, 0.945, 0.96]); st = max(12, int(c.D / 20)); lw = max(1, int(c.D / 700))
        for x in range(0, c.W, st):
            g[:, x:x + lw] = np.float32([0.86, 0.875, 0.9])
        for y in range(0, c.H, st):
            g[y:y + lw] = np.float32([0.86, 0.875, 0.9])
        _gp.clear(); _gp[k] = g
    return _gp[k]


def _board(cards, i0, title, bw, acc):
    cell, gap = int(bw * 0.28), int(bw * 0.025)
    gr = thumb_grid(cards, 3, 3, cell, gap, i0=i0)
    top = int(bw * 0.2) if title else int(bw * 0.06)
    im = rrect(bw, top + gr.height + int(bw * 0.06), bw * 0.07, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    if title:
        d.ellipse([bw * 0.06, bw * 0.055, bw * 0.15, bw * 0.145], fill=tuple(acc) + (255,))
        f = font("uib", min(bw * 0.06, fit_size(title, bw * 0.75, "uib", int(bw * 0.06))))
        d.text((bw * 0.19, bw * 0.1), title, font=f, fill=(20, 20, 22, 255), anchor="lm")
    im.alpha_composite(gr, ((bw - gr.width) // 2, top))
    return shadowed(im, 16, 8, 70)


def _pill(name, ph, acc, clicked):
    fg = _on(acc)
    t = text_img(name, ph * 0.42, "uib", fg); pw = int(t.width + ph * (0.75 if clicked else 0.35))
    p = rrect(pw, ph, ph / 2, tuple(acc) + (255,)); p.alpha_composite(t, (int(ph * 0.18), int((ph - t.height) / 2)))
    if clicked:
        tick(ImageDraw.Draw(p), pw - ph * 0.55, ph * 0.33, ph * 0.33, color=tuple(fg) + (255,))
    return shadowed(p, 10, 5, 90)


def _pill_layout(c, names, ph):
    """pill centres as offsets from the face (worked out once, on the beat's first frame): fx.py's spots around the chest,
    squeezed into the room under the chin when the face is low (fx.py clamped them all onto one line there) and pushed apart so
    no two pills overlap. -> [(dx, dy, width)]"""
    W, H = c.W, c.H
    spots = [(-0.95, 2.35), (0.55, 2.0), (-0.35, 2.95), (0.95, 2.75), (0.1, 3.45), (-1.1, 3.3)]
    f = font("uib", ph * 0.42)
    ws = [f.getlength(n) + ph * 0.4 + ph * 0.75 for n in names]                    # the clicked (widest) pill
    top, bot = max(H * 0.3, c.fy + c.fw * 1.5), H * 0.9
    sys_ = [spots[i % 6][1] for i in range(len(names))]
    if c.fy + max(sys_) * c.fw > bot:                                              # not enough room: squeeze the rows
        top = min(top, bot - ph * 1.3)
        sys_ = [top + (sy - 2.0) / 1.45 * (bot - top) for sy in sys_]
    else:
        sys_ = [max(top, c.fy + sy * c.fw) for sy in sys_]
    pts = []
    for i, w in enumerate(ws):
        x = clamp(c.fx + spots[i % 6][0] * c.fw * 1.6, max(W * 0.16, w / 2 + ph * 0.2), min(W * 0.84, W - w / 2 - ph * 0.2)); y = sys_[i]
        for _ in range(24):                                                        # push apart from the pills already placed
            hit = next(((px, py, pw) for px, py, pw in pts if abs(x - px) < (w + pw) / 2 + ph * 0.25 and abs(y - py) < ph * 1.2), None)
            if hit is None:
                break
            px, py, pw = hit; side = 1 if (x > px or (x == px and x >= c.fx)) else -1
            nx = px + side * ((w + pw) / 2 + ph * 0.3)
            if w / 2 + ph * 0.2 <= nx <= W - w / 2 - ph * 0.2:
                x = nx
            else:                                                                  # no room sideways: the next row
                y = y + ph * 1.3 if y + ph * 1.3 <= H - ph else y - ph * 1.3
        pts.append((x, y, w))
    return [(x - c.fx, y - c.fy, w) for x, y, w in pts]


@effect("check-pills", "grid-paper room, your reels pinned behind you and accent pills that get clicked",
        kind="graphic", value=1, caps="off", aspect="any", needs=("images", "text"), dur=(2.0, 3.5), gap_full=True,
        params={"images": "REQUIRED: the member's own reels / screenshots (two 3x3 boards)",
                "text": "REQUIRED: the pills joined by | (the member's words, up to 6)",
                "handle": "the first board's title (the member's own name / handle; no title without it)",
                "board": "the second board's title (the member's own words; optional)"},
        demo={"images": DEMO_IMAGES, "text": "Hook|Captions|Cuts|B-roll", "handle": "YT Reaper", "board": "b-roll library"})
def fx_check_pills(c, e):
    cards_in = _cards(e)
    W, H = c.W, c.H; k = ramp(c, e, 0.15, 0); m = c.m[..., None]; al = fade(c, e)
    if k > 0:                                                              # the room becomes grid paper (you stay: matte)
        P = _paper(c); new = P + (c.img - P) * m
        c.img = new if k >= 1 else c.img * (1 - k) + new * k
    acc = tuple(c.accent)
    bw = int(c.D * 0.44)
    b1 = cached(e, "b1", lambda: _board(cards_in, 0, str(e.o.get("handle") or "").strip(), bw, acc))
    b2 = cached(e, "b2", lambda: _board(cards_in, 3, str(e.o.get("board") or "").strip(), bw, acc))
    by = max(H * 0.17, c.fy - c.fw * 0.9)
    place(c, b1, W * 0.25, by, 0.6 + 0.4 * pop(c, 0.0), 8, al * clamp(c.lt / 0.1), behind=True)
    place(c, b2, W * 0.76, by - c.D * 0.02, 0.6 + 0.4 * pop(c, 0.1), -8, al * clamp((c.lt - 0.1) / 0.1), behind=True)
    names = cached(e, "names", lambda: _items(e)[:6])
    ph = c.D * 0.078; cu = cached(e, "cur", lambda: cursor(c.D * 0.055))
    offs = cached(e, "layout", lambda: _pill_layout(c, names, ph))
    pos = []
    for i, nm in enumerate(names):
        dx, dy, pw = offs[i]
        x = clamp(c.fx + dx, pw / 2 + ph * 0.2, W - pw / 2 - ph * 0.2); y = clamp(c.fy + dy, ph, H - ph)
        t0 = 0.22 + 0.2 * i; pos.append((x, y, t0))
        if c.lt < t0:
            continue
        clicked = c.lt >= t0 + 0.12
        pill = cached(e, ("pill", i, clicked), lambda: _pill(nm, ph, acc, clicked))
        sq = 1 - 0.1 * math.sin(math.pi * clamp((c.lt - t0 - 0.12) / 0.2))
        place(c, pill, x, y, (0.5 + 0.5 * pop(c, t0, 0.25)) * sq, 0, al, guard=True)
    if pos and c.lt > pos[0][2] - 0.1:                                     # the cursor clicks each pill in turn
        seg = [p for p in pos if p[2] <= c.lt + 0.1]; tx, ty, t0 = seg[-1]
        px, py = (pos[len(seg) - 2][0], pos[len(seg) - 2][1]) if len(seg) > 1 else (W * 0.9, H * 0.95)
        q = ease_inout((c.lt - (t0 - 0.12)) / 0.2)
        place(c, cu, px + (tx - px) * q + ph * 0.3 + cu.width / 2, py + (ty - py) * q + ph * 0.1 + cu.height / 2, 1, 0, al)


# ================================================================ 8. broll-split - literal b-roll on top, you pushed into the bottom half (9:16)
@effect("broll-split", "split screen: your b-roll on top with a price-tag sticker, you on the bottom",
        kind="graphic", value=1, caps="off", aspect="9:16", needs=("images", "text"), dur=(2.0, 4.0),
        params={"images": "REQUIRED: a LITERAL b-roll photo / clip of what you say (the project's broll/ or cutaways/ file)",
                "pick": "which of the images (0 = the first)", "text": "REQUIRED: the sticker - the member's own claim (e.g. their real before -> after)"},
        demo={"images": DEMO_IMAGES[2:3], "text": "B-roll on top"})
def fx_broll_split(c, e):
    cards_in = _cards(e)
    W, H = c.W, c.H; k = ease_out(c.lt / 0.3) * clamp((e.d - c.lt) / 0.2); al = fade(c, e)
    shift(c, (H * 0.72 - c.fy) * k)                                        # you slide into the bottom half
    sh = int(H * 0.5 * k); hh = int(H * 0.5)
    if sh > 2:
        def prescale():                                                    # the source once at the push's biggest size
            src = cards_in[int(e.num("pick", 0)) % len(cards_in)].convert("RGB")
            s = max(W * 1.06 / src.width, hh * 1.06 / src.height)
            return src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
        base = cached(e, "src", prescale)
        f = (1.0 + 0.06 * clamp(c.lt / e.d)) / 1.06                        # a slow push on the b-roll
        im = base.resize((max(W, int(base.width * f) + 1), max(hh, int(base.height * f) + 1)), Image.BILINEAR)
        l, t = (im.width - W) // 2, int((im.height - hh) * 0.35); im = im.crop((l, t, l + W, t + hh))
        c.img[:sh] = np.asarray(im)[hh - sh:].astype(np.float32) / 255; c.m[:sh] = 0
        sw = max(2, int(H / 640)); c.img[max(0, sh - sw):sh + sw] = 1.0  # the white seam
    def sticker():
        tag = text_img(str(e.text()), c.D * 0.06, "uib", (16, 16, 18))
        tw, th = int(tag.width + c.D * 0.11), int(tag.height * 1.25)
        st = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(st); n = th * 0.5
        d.polygon([(0, th / 2), (n, 0), (tw, 0), (tw, th), (n, th)], fill=(255, 255, 255, 255))
        d.ellipse([n * 0.55, th / 2 - n * 0.16, n * 0.87, th / 2 + n * 0.16], fill=(200, 200, 205, 255))
        st.alpha_composite(tag, (int(n * 1.05), (th - tag.height) // 2))
        return shadowed(st, 12, 6, 110)
    if not str(e.o.get("text") or "").strip():
        raise Refuse("broll-split: needs text - the sticker is the member's own claim")
    place(c, cached(e, "tag", sticker), W * 0.66, H * 0.39 * k, 0.5 + 0.5 * pop(c, 0.3), 8, al * clamp((c.lt - 0.3) / 0.08), guard=True)


# ================================================================ 9. headline-wall - the member's own reel titles pile up, their real total pops
LOOKS_HW = [((255, 255, 255), (20, 20, 22)), ((22, 20, 24), (255, 255, 255)), ((246, 238, 226), (30, 24, 20)), ((255, 214, 10), (20, 20, 22))]


def _hcard(title, meta, look, cw, handle):
    bg, fg = look; cw = int(cw); f = font("uib", cw * 0.085); lines, cur = [], ""
    for w_ in title.split(" "):
        tst = (cur + " " + w_).strip()
        if f.getlength(tst) > cw * 0.84 and cur:
            lines.append(cur); cur = w_
        else:
            cur = tst
    lines.append(cur); lines = lines[:4]; lh = cw * 0.1
    chh = int(cw * 0.1 + lh * len(lines) + cw * 0.16)
    im = rrect(cw, chh, cw * 0.04, bg + (255,)); d = ImageDraw.Draw(im)
    for j, ln in enumerate(lines):
        d.text((cw * 0.08, cw * 0.07 + j * lh), ln, font=f, fill=fg + (255,))
    my = chh - cw * 0.085; s = cw * 0.04
    d.polygon([(cw * 0.08, my - s / 2), (cw * 0.08, my + s / 2), (cw * 0.08 + s * 0.9, my)], fill=(255, 48, 64, 255))
    line = "  ·  ".join(x for x in (handle, meta) if x)
    if line:
        d.text((cw * 0.08 + s * 1.5, my), line, font=font("uim", cw * 0.045), fill=fg + (170,), anchor="lm")
    return shadowed(im, 14, 8, 110)


def _hw_check(d):
    if not _is_num(d.get("total")):
        return "total must be the member's REAL total (e.g. 672K) - never invented"
    return None


@effect("headline-wall", "a wall of your own reel headlines piles up behind your head, then your real total pops in front",
        kind="graphic", value=3, caps="off", aspect="any", needs=("text", "total"), dur=(2.0, 3.0),
        aliases=("headline-pile",), check=_hw_check,
        params={"text": "REQUIRED: the member's OWN reel titles, each 'title::meta' (meta = its real views, optional), joined by |",
                "total": "REQUIRED: the member's REAL total, as it should read (672K)", "label": "what the total counts (optional)",
                "handle": "the member's own handle, shown on every card (optional)",
                "count": "cards on the wall (default: one per title, max 13; more repeats titles)", "gap": "seconds between cards (0.09)"},
        demo={"text": "Planning a business::b-roll|Editing with friends::b-roll|Reading at a desk::b-roll|Writing at the laptop::b-roll|"
                      "A field of flowers::b-roll|Coding at night::b-roll|Friends on a call::b-roll", "total": "54", "label": "stock clips"})
def fx_headline_wall(c, e):
    W, H = c.W, c.H; u = c.D / 1080; al = fade(c, e)
    items = cached(e, "items", lambda: [(x.split("::") + [""])[:2] for x in _items(e)])
    if not _is_num(e.o.get("total")):
        raise Refuse("headline-wall: needs total - the member's REAL total, never invented")
    N = int(clamp(e.num("count", min(13, len(items))), 1, 24))
    handle = str(e.o.get("handle") or "").strip()
    cards = cached(e, "cards", lambda: [_hcard(items[i % len(items)][0].strip(), items[i % len(items)][1].strip(), LOOKS_HW[i % 4],
                                               c.D * 0.5, handle) for i in range(N)])
    pos = cached(e, "pos", lambda: [(random.Random(i * 7 + 1).uniform(0.2, 0.8), random.Random(i * 7 + 2).uniform(0.07, 0.42),
                                     random.Random(i * 7 + 3).uniform(-9, 9)) for i in range(N)])
    gap = max(0.02, e.num("gap", 0.09))
    tilted = cached(e, "tilt", lambda: [cards[i].rotate(pos[i][2], Image.BICUBIC, expand=True) for i in range(N)])
    if "pile" not in e.state or (e.state["pile"].n and c.lt < (e.state["pile"].n - 1) * gap + 0.22):   # a jump back: start again
        e.state["pile"] = _Pile(W, H)
    pile = e.state["pile"]
    while pile.n < N and c.lt >= pile.n * gap + 0.22:                      # landed cards join the pile (drawn once a frame)
        pile.add(tilted[pile.n], pos[pile.n][0] * W, pos[pile.n][1] * H)
    pile.draw(c, al)
    for i in range(pile.n, N):
        t0 = i * gap
        if c.lt < t0:
            break
        x, y, r = pos[i]; kk = ease_back((c.lt - t0) / 0.22)
        place(c, tilted[i], x * W, y * H, 0.55 + 0.45 * kk, 0, al * clamp((c.lt - t0) / 0.06), behind=True)
    t1 = N * gap + 0.1
    if c.lt > t1:
        def mk():
            acc = tuple(c.accent); fg = _on(acc)
            a = text_img(str(e.o["total"]).strip(), 96 * u, "anton", fg); lab = str(e.o.get("label") or "").strip()
            b = text_img(lab, 34 * u, "uib", fg) if lab else None
            pw = int(a.width + (b.width if b else 0) + 30 * u); ph = int(max(a.height, b.height if b else 0) + 10 * u)
            pill = rrect(pw, ph, ph * 0.28, acc + (245,)); pill.alpha_composite(a, (int(8 * u), (ph - a.height) // 2))
            if b:
                pill.alpha_composite(b, (int(a.width + 8 * u), (ph - b.height) // 2))
            return shadowed(pill, 18, 8, 110)
        place(c, cached(e, "pill", mk), W / 2, max(c.fy + c.fw * 1.8, H * 0.6), 0.6 + 0.4 * pop(c, t1, 0.3), -3,
              al * clamp((c.lt - t1) / 0.08), guard=True)


# ================================================================ 10. pastel-word - lavender room, a giant word behind you, the member's own profile card
_grad = {}


def _lavender(c):
    k = (c.W, c.H)
    if k not in _grad:
        yy, xx = np.mgrid[0:c.H, 0:c.W].astype(np.float32); t = np.clip((yy / c.H) * 0.8 + (xx / c.W) * 0.2, 0, 1)[..., None]
        _grad.clear(); _grad[k] = np.float32([0.70, 0.67, 0.97]) * (1 - t) + np.float32([0.93, 0.90, 1.0]) * t
    return _grad[k]


@effect("pastel-word", "a soft lavender backdrop, a giant word behind you and your own profile card that gets followed",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(2.0, 4.0), gap_full=True,
        aliases=("pastel-follow",),
        params={"text": "the giant word (default: the beat's accent / longest spoken word)",
                "name": "the member's own name / channel - the profile card only draws with it",
                "handle": "the member's own handle (optional, on the card)", "role": "a word after the handle (optional, accent colour)"},
        demo={"text": "CANADA", "name": "YT Reaper", "role": "talking-head effects"})
def fx_pastel_word(c, e):
    W, H = c.W, c.H; k = ramp(c, e, 0.2, 0); m = c.m[..., None]; al = fade(c, e)
    word = cached(e, "word", lambda: e.text(upper=True))
    if k > 0:                                                              # the room becomes a lavender gradient lit like the room
        lum = (c.img @ np.float32([0.299, 0.587, 0.114]))[..., None]
        bg = _lavender(c) * (0.86 + 0.22 * lum)
        you = np.clip(c.img * 0.93 + 0.05, 0, 1)
        new = bg + (you - bg) * m
        c.img = new if k >= 1 else c.img * (1 - k) + new * k

    def big():
        room = 2 * (c.fy - c.fw * 1.2 - c.H * 0.02)                        # 16:9 has little headroom: cap the height
        size = fit_size(word, c.W * 0.96, "uib", 700, max_h=max(c.D * 0.14, min(c.D * 0.42, room)))
        return shadowed(text_img(word, size, "uib", WHITE), 24, 12, 60)
    w = cached(e, "w", big)
    dk = ease_out(c.lt / 0.45)
    place(c, w, W / 2, max(w.height * 0.4, c.fy - c.fw * 1.2) - (1 - dk) * H * 0.06, 1, 0, al * clamp(c.lt / 0.15), behind=True)
    name = str(e.o.get("name") or "").strip()
    if not name:                                                           # no invented name / handle: no card
        return
    acc = tuple(c.accent); deep = _deep(acc)
    cw, chh = c.D * 0.86, c.D * 0.15; cy = H * 0.865 + (1 - ease_out((c.lt - 0.15) / 0.35)) * H * 0.2
    at = e.d * 0.6; on = c.lt >= at

    def base():
        im = rrect(cw, chh, chh * 0.3, (255, 255, 255, 248)); d = ImageDraw.Draw(im)
        av = face_chip(c, e, chh * 0.64); im.alpha_composite(av, (int(chh * 0.18), int((chh - av.height) / 2)))
        d.text((chh * 0.98, chh * 0.38), name, font=font("uib", min(chh * 0.22, fit_size(name, cw - chh * 2.4, "uib", int(chh * 0.22)))),
               fill=(20, 20, 22, 255), anchor="lm")
        h1 = str(e.o.get("handle") or "").strip(); role = str(e.o.get("role") or "").strip(); f = font("uim", chh * 0.15)
        h1 = h1 + "  ·  " if h1 and role else h1
        d.text((chh * 0.98, chh * 0.66), h1, font=f, fill=(140, 140, 150, 255), anchor="lm")
        if role:
            d.text((chh * 0.98 + f.getlength(h1), chh * 0.66), role, font=f, fill=deep + (255,), anchor="lm")
        return im

    def button(state):
        im = base().copy(); d = ImageDraw.Draw(im); f = font("uib", chh * 0.17); lab = "Following" if state else "Follow"
        bw, bh = f.getlength(lab) + chh * 0.4, chh * 0.4; x1 = cw - chh * 0.22
        d.rounded_rectangle([x1 - bw, chh / 2 - bh / 2, x1, chh / 2 + bh / 2], bh / 2,
                            fill=((236, 236, 240, 255) if state else acc + (255,)))
        d.text((x1 - bw / 2, chh / 2), lab, font=f, fill=((120, 120, 128, 255) if state else tuple(_on(acc)) + (255,)), anchor="mm")
        return shadowed(im, 18, 8, 90)
    cd = cached(e, ("card", on), lambda: button(on))
    sq = 1 - 0.06 * math.sin(math.pi * clamp((c.lt - at) / 0.25)) if on else 1
    place(c, cd, W / 2, cy, sq, 0, al * clamp((c.lt - 0.15) / 0.12), guard=True)
    cu = cached(e, "cur", lambda: cursor(c.D * 0.06))
    ck = ease_inout((c.lt - 0.25) / max(0.2, at - 0.3))
    bwid = font("uib", chh * 0.17).getlength("Follow") + chh * 0.4
    tx, ty = W / 2 + cw / 2 - chh * 0.22 - bwid / 2, cy + chh * 0.05
    sx, sy = W * 1.02, H * 1.02
    place(c, cu, sx + (tx - sx) * ck + cu.width / 2, sy + (ty - sy) * ck + cu.height / 2, 0.85 if on and c.lt - at < 0.15 else 1, 0,
          al * clamp((c.lt - 0.25) / 0.1))


# (name, demo params) of every effect in this batch - tools/talkfx_selftest.py renders each on a synthetic frame
SELFTEST = [
    ("noise", {"images": TEST_IMAGES}),
    ("lineup", {"text": "Hook|Story|B-roll|Captions|Music|Cuts|Thumbnail"}),
    ("orbit", {"images": TEST_IMAGES}),
    ("carousel-spin", {"images": TEST_IMAGES}),
    ("phone-fan", {"images": TEST_IMAGES, "text": "Every clip|in one place."}),
    ("profile-wall", {"images": TEST_IMAGES, "count": "12,400", "label": "subscribers", "name": "YT Reaper", "sub": "test"}),
    ("check-pills", {"images": TEST_IMAGES, "text": "Hook|Captions|Cuts|B-roll", "handle": "YT Reaper", "board": "b-roll"}),
    ("broll-split", {"images": TEST_IMAGES[:1], "text": "B-roll on top"}),
    ("headline-wall", {"text": "First title::1.2K views|Second title::900 views|Third title", "total": "2.1K", "label": "views"}),
    ("pastel-word", {"text": "CANADA", "name": "YT Reaper", "handle": "reaper", "role": "editor"}),
]
