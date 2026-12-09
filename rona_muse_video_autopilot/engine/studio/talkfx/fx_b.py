# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx batch "b" - TYPE, STAMPS AND COVERS: red-collage, headline-box, split-headline, cover-star (+ look editorial), reject-stamp,
countdown-flip, scribble, match-cut, comment-box (backdrop-word is in fx_core).
Ported from scripts/fx.py of claude-video-effects (MIT, Copyright (c) 2026 Vibha Ramprakash) - studio/talkfx/LICENSES-third-party.md.
Changes from fx.py: sizes from c.D (16:9 aware: a block behind the head shrinks into the room above it or goes beside the face,
wherever the person matte hides it least; marker / stamp / comment bar a little bigger there since D is small), only
the member's own words (the pack's default copy is gone: text defaults to the beat's accent / spoken word, lines are required),
the theme accent replaces platform colours, the comment sheet is a generic one (no platform name / colours, Twemoji PNG emoji, the
speaker's own face chip), cover-star refuses real magazine mastheads, the stamp's shake moves the matte with the frame, the cover
lines get the face guard fx.py lacked.

Extra function attributes (the registry reads them: Spec.marks_of / Spec.face_of; @effect(marks=..., face="grade") does the same):
  fn.marks(o, d) -> [seconds into the beat] = the slam / flip / post moments for the sound agent (the engine marks the beat start)
  fn.grades_face = True -> the effect regrades the WHOLE frame (speaker included); its overlays still never cover the face
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import random
import re

import cv2
import numpy as np

from studio.talkfx import effect
from studio.talkfx.core import *  # noqa: F401,F403
from studio.talkfx.core import Image, ImageDraw, ImageFilter, Refuse  # noqa: F401  (explicit for readers)

RED, STAMP, MAST = (238, 34, 34), (214, 40, 40), (232, 36, 52)


# ================================================================ batch helpers
def _lines(e, key="text", required=True):
    v = e.o.get(key)
    items = v if isinstance(v, (list, tuple)) else str(v or "").split("|")
    out = [str(x).strip() for x in items if str(x).strip()]
    if required and not out:
        raise Refuse(f"{e.name}: needs {key} - your own lines joined by | (never invented)")
    return out


def _lum(col):
    return (0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]) / 255


def _ink_on(col):
    """readable text colour on a fill of col"""
    return INK if _lum(col) > 0.6 else WHITE


def _deep(col, target=0.5):
    """col darkened until it reads on a light background (a yellow accent on white / cream)"""
    lm = _lum(col)
    return tuple(int(v * target / lm) for v in col) if lm > target + 0.08 else tuple(col)


def _px(c, v):
    """fx.py pixel sizes were tuned at 1080 design width"""
    return max(1, int(round(v * c.D / 1080)))


def _spot_at(c, mode, w, h, cx, cy, top):
    if mode == "above":
        s = clamp((top - c.H * 0.04) / max(h, 1), 0.55, 1.0)
        lo = c.H * 0.04 + h * s / 2
        return cx, clamp(cy, lo, max(lo, top - h * s / 2)), s
    sd = -1 if mode == "left" else 1
    free = (c.fx - c.fw * 1.4 - c.W * 0.03) if sd < 0 else (c.W * 0.97 - c.fx - c.fw * 1.4)
    s = clamp(min(free / max(w, 1), c.H * 0.85 / max(h, 1)), 0.35, 1.0)
    return c.fx + sd * (c.fw * 1.4 + w * s / 2), clamp(c.fy, c.H * 0.04 + h * s / 2, c.H * 0.96 - h * s / 2), s


def _spot(c, e, w, h, cx, cy, top=None, key="spot"):
    """centre + scale of a w x h block that sits BEHIND the head at the pack's spot (cx, cy). 9:16: unchanged. 16:9 (little
    headroom): above the head shrunk into the room there (down to 55 %), or beside the face - whichever spot the person matte
    (the speaker AND anyone behind them) covers least, decided once a beat (the pack's spot wins a tie)."""
    if c.W <= c.H:
        return cx, cy, 1.0
    top = c.fy - c.fw * 1.1 if top is None else top
    if key not in e.state:
        best = None
        for mode in ("above", "left", "right"):
            if mode == "above" and top - c.H * 0.04 < h * 0.55:
                continue
            if mode != "above" and ((c.fx - c.fw * 1.4 - c.W * 0.03) if mode == "left" else (c.W * 0.97 - c.fx - c.fw * 1.4)) < w * 0.35:
                continue
            x, y, s = _spot_at(c, mode, w, h, cx, cy, top)
            x0, y0, x1, y1 = int(max(0, x - w * s / 2)), int(max(0, y - h * s / 2)), int(min(c.W, x + w * s / 2)), int(min(c.H, y + h * s / 2))
            cov = float(c.m[y0:y1, x0:x1].mean()) if x1 > x0 and y1 > y0 else 1.0
            score = cov - (0.1 if mode == "above" else 0.0) - 0.05 * s
            if best is None or score < best[0]:
                best = (score, mode)
        e.state[key] = best[1] if best else ("left" if c.fx > c.W / 2 else "right")
    return _spot_at(c, e.state[key], w, h, cx, cy, top)


def _side(c, e, key="side"):
    """16:9: the freer side of the face, decided once a beat -> -1 left / +1 right"""
    if key not in e.state:
        e.state[key] = -1 if c.fx > c.W / 2 else 1
    return e.state[key]


# ================================================================ 1. red-collage
@effect("red-collage", "black and white you, a giant red word behind, your own lines slamming in beside you",
        kind="graphic", value=1, caps="off", aspect="any", needs=("lines",), dur=(2.0, 3.5),
        params={"text": "the giant red word (default: the beat's accent / longest spoken word)",
                "lines": "short lines joined by | that slam in (REQUIRED - your own words; 3 read best, the 2nd turns red)",
                "tag": "the small blinking tag bottom-left (default REC + the word)",
                "color": "the red (#hex, default #ee2222)"},
        demo={"text": "CANADA", "lines": "SAY HI|EVERYONE|AT HOME"})
def fx_red_collage(c, e):
    lines = cached(e, "lines", lambda: _lines(e, "lines"))
    k = ramp(c, e, 0.15, 0)                                                     # you in B/W, the room darker B/W (= grade "bw",
    g = np.clip((cv2.cvtColor(c.img, cv2.COLOR_RGB2GRAY) - 0.5) * 1.25 + 0.5, 0, 1) * (0.62 + 0.38 * light_matte(c))   # x 0.62 off you)
    bw = cv2.cvtColor(np.ascontiguousarray(g, dtype=np.float32), cv2.COLOR_GRAY2RGB)
    c.img = bw if k >= 1 else cv2.addWeighted(c.img, 1 - k, bw, k, 0)
    vignette(c, 0.45 * k)
    red = rgb(e.o.get("color"), RED); al = fade(c, e)
    word = cached(e, "word", lambda: e.text(upper=True))

    def big():
        room = 2 * (c.fy - c.fw * 1.05 - c.H * 0.02)                           # 16:9: cap the height to the room above the head
        size = fit_size(word, c.W * 0.98, "uib", 700, max_h=max(c.D * 0.16, min(c.D * 0.5, room)))
        return text_img(word, size, "uib", red, glow=(red, max(8, c.D * 0.031)))
    w = cached(e, "w", big)
    s = 1.12 - 0.12 * ease_out(c.lt / 0.4)
    place(c, w, c.W / 2, max(w.height * 0.42, c.fy - c.fw * 1.05), s, 0, clamp(c.lt / 0.12) * al, behind=True)   # BEHIND you
    if c.W <= c.H:                                                              # 9:16: stacked under the face, from the left edge
        size = cached(e, "sz", lambda: min(lines_fit(lines, c.D * 0.8, "uib", int(c.D * 0.14)),   # + fits under the chin
                                           max(int(c.D * 0.09), int((c.H * 0.95 - c.fy - c.fw * 1.55) / len(lines)))))
        x0 = c.W * 0.05                                    # (fx.py let the last line run off the bottom)
        y = min(max(c.H * 0.5, c.fy + c.fw * 1.55), c.H * 0.95 - size * len(lines))
    else:                                                                       # 16:9: no room under the face - beside it
        sd = _side(c, e)

        def sz16():
            free = (c.fx - c.fw * 1.25 - c.W * 0.04) if sd < 0 else (c.W * 0.96 - c.fx - c.fw * 1.25)
            return lines_fit(lines, max(c.D * 0.3, min(c.D * 0.9, free)), "uib", int(min(c.D * 0.14, c.H * 0.7 / len(lines))))
        size = cached(e, "sz", sz16)
        x0 = c.W * 0.04 if sd < 0 else c.fx + c.fw * 1.25
        y = clamp(c.fy - size * len(lines) / 2, c.H * 0.06, c.H * 0.94 - size * len(lines))
    y_top = y
    for j, ln in enumerate(lines):
        im = cached(e, ("l", j), lambda: text_img(ln, size, "uib", red if j == 1 else WHITE, shadow=_px(c, 8)))
        kk = clamp((c.lt - 0.18 - 0.13 * j) / 0.16)
        if kk > 0:
            place(c, im, x0 + im.width / 2, y + im.height / 2, 1.4 - 0.4 * ease_out(kk), 0, kk * al, guard=True)
        y += size
    tag = cached(e, "tag", lambda: text_img(str(e.o.get("tag") or "REC  ·  " + word), c.D * 0.027, "mono", red))
    dot = cached(e, "dot", lambda: _dot(int(tag.height * 0.4), red))
    blink = 1.0 if int(c.lt * 2.5) % 2 == 0 else 0.35
    tx, ty = c.W * 0.07, c.H * 0.93                                             # bottom-left; above the lines when they reach it
    if c.W <= c.H and y + size * 0.2 > c.H * 0.9:
        tx, ty = x0 + dot.width, y_top + size * 0.15
    place(c, dot, tx, ty, alpha=al * k * blink, guard=True)
    place(c, tag, tx + dot.width + tag.width / 2, ty, alpha=al * k, guard=True)


def _dot(s, col):
    im = Image.new("RGBA", (max(2, s), max(2, s)), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, im.width - 1, im.width - 1], fill=tuple(col) + (255,))
    return im


fx_red_collage.grades_face = True


# ================================================================ 2. headline-box
@effect("headline-box", "a punch-in with a clean two-line headline, the last line in a white box",
        kind="graphic", value=2, caps="off", aspect="any", needs=("text",), dur=(1.5, 3.0),
        params={"text": "the headline lines joined by | (REQUIRED - your own words; the last line gets the white box)",
                "zoom": "the punch-in on your face (1.2, max 2)"},
        demo={"text": "What a|crazy day."})
def fx_headline_box(c, e):
    lines = cached(e, "lines", lambda: _lines(e, "text"))
    zoom = min(2.0, max(1.0, e.num("zoom", 1.2)))
    if "fw0" not in e.state:                                                    # the face before the push (sizes the headline)
        e.state["fw0"] = c.fw
    face_cam(c, 1 + (zoom - 1) * ease_out(c.lt / 0.22), 0.45)
    W, al, n = c.W, fade(c, e), len(lines)

    def layout():
        S = lines_fit(lines, min(W, c.D * 1.25) * 0.84, "uib", int(c.D * 0.085))
        if W <= c.H:
            return S, None
        fy1, fw1 = c.H * 0.45, e.state["fw0"] * zoom                            # where the push leaves the face
        room = fy1 - fw1 * 1.4 - c.H * 0.04
        if room >= S * 1.3 * n * 0.8:                                           # 16:9: above the head when it fits (shrunk a bit)
            return min(S, int(room / (1.3 * n))), None
        sd = -1 if c.fx > W / 2 else 1                                          # else beside the face on its freer side
        free = (c.W / 2 - fw1 * 1.3) * 0.92
        return lines_fit(lines, free, "uib", int(min(c.D * 0.11, c.H * 0.7 / (1.3 * n)))), sd
    S, sd = cached(e, "lay", layout)
    if sd is None:
        x = W / 2
        y = max(c.H * 0.06 if W <= c.H else c.H * 0.04, c.fy - c.fw * 1.3 - S * 1.3 * n)
    else:
        x = c.fx + sd * (c.fw * 1.3 + (c.W / 2 - c.fw * 1.3) / 2)
        y = c.fy - S * 1.3 * n / 2
    for j, ln in enumerate(lines):
        kj = clamp((c.lt - 0.1 - 0.12 * j) / 0.18)
        if kj <= 0:
            y += S * 1.3; continue
        boxed = j == n - 1
        t = cached(e, ("t", j), lambda: text_img(ln, S, "uib", (16, 16, 18) if boxed else WHITE, shadow=0 if boxed else _px(c, 9)))
        if boxed:                                                               # the white box wipes in left to right
            bw = t.width - S * 0.15
            bx = cached(e, "box", lambda: rrect(bw, S * 1.22, S * 0.08, (255, 255, 255, 255)))
            bx = bx.crop((0, 0, max(1, int(bx.width * ease_out(kj))), bx.height))
            comp(c, bx, x - bw / 2, y, al, guard=True)
        place(c, t, x, y + S * 0.6, 0.92 + 0.08 * ease_out(kj), 0, al * kj, guard=True)
        y += S * 1.3


# ================================================================ 3. split-headline (9:16)
@effect("split-headline", "a clean headline card slides down and pushes you into the bottom of the frame",
        kind="graphic", value=2, caps="off", aspect="9:16", needs=("text",), dur=(2.0, 4.0), gap_full=True,
        params={"text": "the headline lines joined by | (REQUIRED - your own words)",
                "hl": "one of your words that gets the accent box", "pill": "a small pill under the card (your words; none when not given)",
                "color": "accent (#hex, default the style's accent)", "height": "card height, share of the frame (0.36)",
                "push": "how far you are pushed down, share of the card (0.72)"},
        demo={"text": "Hi to|everyone|at home.", "hl": "everyone", "pill": "from orbit"})
def fx_split_headline(c, e):
    lines = cached(e, "lines", lambda: _lines(e, "text"))
    k = ease_out(c.lt / 0.38) * clamp((e.d - c.lt) / 0.25)
    ch = c.H * clamp(e.num("height", 0.36), 0.2, 0.5)
    top0 = cached(e, "top0", lambda: c.fy - c.fw * 1.3)                         # the top of the head when the beat starts
    push = max(ch * clamp(e.num("push", 0.72), 0.0, 1.2), min(ch * 1.2, ch * 1.03 - top0))   # a high face is pushed further
    shift(c, push * k)                                                          # you slide down with the card
    top = ch * k; W = c.W; col = rgb(e.o.get("color"), c.accent); deep = _deep(col)
    lay = Image.new("RGBA", (W, int(ch)), (244, 242, 236, 255)); d = ImageDraw.Draw(lay)
    hl = re.sub(r"[^\w'-]", "", str(e.o.get("hl") or "")).lower()
    S = cached(e, "sz", lambda: min(lines_fit(lines, W * 0.84, "uib", int(W * 0.135)), int(ch * 0.8 / (1.04 * len(lines)))))
    f = font("uib", S); x0, y0 = W * 0.07, ch * 0.13
    for j, ln in enumerate(lines):
        kj = clamp((c.lt - 0.12 - 0.08 * j) / 0.18)
        if kj <= 0:
            continue
        y = y0 + j * S * 1.04 + (1 - ease_out(kj)) * S * 0.35; a = int(255 * kj)
        x = x0
        for word in ln.split(" "):
            core = word.rstrip(".,!?:;")
            tail = word[len(core):]
            wl = f.getlength(core)
            if hl and core.lower().strip("'") == hl:
                hk = ease_out((c.lt - 0.42) / 0.22); pad = S * 0.12
                if hk > 0:
                    d.rounded_rectangle([x - pad, y + S * 0.02, x - pad + (wl + 2 * pad) * hk, y + S * 1.1], S * 0.16, fill=col + (a,))
                d.text((x, y), core, font=f, fill=(_ink_on(col) + (a,)) if hk > 0.55 else (20, 20, 22, a))
            else:
                d.text((x, y), core, font=f, fill=(20, 20, 22, a))
            x += wl
            if tail:
                d.text((x, y), tail, font=f, fill=deep + (a,)); x += f.getlength(tail)
            x += f.getlength(" ") + (S * 0.12 if hl and core.lower() == hl else 0)
    d.rectangle([0, ch - max(5, W // 180), W, ch], fill=col + (255,))
    comp(c, lay, 0, top - ch)                                                   # the card covers the top: you were pushed below it
    if e.o.get("pill"):
        def mk():
            pt = text_img(str(e.o["pill"]), W * 0.034, "uib", _ink_on(col))
            p = rrect(pt.width + W * 0.02, pt.height * 0.95, pt.height * 0.47, col + (255,))
            p.alpha_composite(pt, (int(W * 0.01), int(-pt.height * 0.025)))
            return shadowed(p, _px(c, 10), _px(c, 4), 80)
        pill = cached(e, "pill", mk)
        place(c, pill, W * 0.93 - pill.width / 2, top + pill.height * 0.6, 0.6 + 0.4 * pop(c, 0.62), 0,
              clamp((c.lt - 0.62) / 0.1) * k, guard=True)


# ================================================================ 4. cover-star (+ look editorial) (9:16)
# real magazines' mastheads (normalised: A-Z 0-9 and spaces) - a cover never wears another publication's name
MASTHEADS = {"TIME", "VOGUE", "TEEN VOGUE", "FORBES", "ELLE", "GQ", "ESQUIRE", "COSMOPOLITAN", "COSMO", "ROLLING STONE", "VANITY FAIR",
             "HARPERS BAZAAR", "BAZAAR", "NEWSWEEK", "WIRED", "VARIETY", "BILLBOARD", "NATIONAL GEOGRAPHIC", "NEW YORKER",
             "THE NEW YORKER", "ECONOMIST", "THE ECONOMIST", "FORTUNE", "ENTREPRENEUR", "MARIE CLAIRE", "GLAMOUR", "PEOPLE", "PLAYBOY",
             "MAXIM", "LIFE", "TATLER", "DAZED", "INSTYLE", "ALLURE", "NYLON", "SPORTS ILLUSTRATED", "FAST COMPANY", "BUSINESSWEEK",
             "BLOOMBERG BUSINESSWEEK", "TIME OUT", "MENS HEALTH", "WOMENS HEALTH", "READERS DIGEST", "SCIENTIFIC AMERICAN",
             "POPULAR MECHANICS", "MOTOR TREND", "TOP GEAR", "ROBB REPORT", "HYPEBEAST", "XXL", "PITCHFORK", "LOFFICIEL", "NUMERO",
             "KERRANG", "NME", "MOJO", "W MAGAZINE", "OK MAGAZINE", "HELLO MAGAZINE"}


def _norm(s):
    return " ".join(re.sub(r"[^A-Z0-9 ]", " ", str(s).upper().replace("'", "").replace("&", " ")).split())


def _masthead_problem(t):
    return f"{t!r} is a real magazine's masthead - put your own word on the cover" if t and _norm(t) in MASTHEADS else None


def _cover_check(d):
    return _masthead_problem(d.get("text"))


@effect("cover-star", "you become a magazine cover, with the title behind your head",
        kind="graphic", value=1, caps="off", aspect="9:16", dur=(2.0, 4.0), looks={"editorial": None}, check=_cover_check,
        params={"text": "the masthead (default: the beat's accent / longest spoken word; real magazine names are refused)",
                "lines": "cover lines joined by | (your own words; none when not given)",
                "issue": "the small issue line over the masthead (your words; none when not given)",
                "right": "editorial look: lines on the right joined by | (your words)",
                "color": "masthead colour (#hex; red, editorial: ink)", "accent": "editorial look: the 2nd cover line's colour (#hex)",
                "lines_y": "editorial look: top of the left lines, share of the height (0.575)",
                "right_y": "editorial look: top of the right lines (0.715)", "look": "editorial = warm film, a Playfair masthead"},
        demo={"text": "CANADA", "issue": "THE HOME ISSUE  ·  2026", "lines": "a crazy day|a long day|it feels|really good",
              "right": "a crazy day,|a long day"})
def fx_cover_star(c, e):
    title = cached(e, "title", lambda: _masthead(e))
    if e.look == "editorial":
        return _cover_editorial(c, e, title)
    k = ease_out(c.lt / 0.35); al = fade(c, e)
    c.img = c.img * (1 - 0.6 * k) + grade(c.img, "pop") * 0.6 * k
    col = rgb(e.o.get("color"), MAST)
    mast = cached(e, "m", lambda: fit_text(title, c.W * 0.92, "bold", 600, fill=col))
    mast_h = min(mast.height, c.H * 0.24)
    place(c, mast, c.W / 2, c.H * 0.035 + mast_h / 2 - (1 - k) * mast_h, mast_h / mast.height, 0, al * k, behind=True)
    if e.o.get("issue"):
        iss = cached(e, "i", lambda: text_img(str(e.o["issue"]), c.D * 0.025, "mono", WHITE, shadow=_px(c, 3)))
        place(c, iss, c.W / 2, c.H * 0.03, alpha=al * k, behind=True)
    lines = cached(e, "lines", lambda: _lines(e, "lines", required=False))
    ims = [cached(e, ("l", j), lambda: text_img(ln, c.D * (0.085 if j == 0 else 0.045), "serif" if j == 0 else "bold",
                                                 YELLOW if j == 0 else WHITE, shadow=_px(c, 5))) for j, ln in enumerate(lines)]
    y = cached(e, "ly", lambda: _under_face(c, c.H * 0.5, sum(im.height * 0.86 for im in ims)))
    for j, im in enumerate(ims):
        kj = ease_out((c.lt - 0.15 - 0.08 * j) / 0.3)
        comp(c, im, c.W * 0.05 - (1 - kj) * _px(c, 60), y, al * kj, guard=True); y += im.height * 0.86
    bc = cached(e, "b", lambda: _barcode(c.D))
    comp(c, bc, c.W * 0.95 - bc.width, c.H * 0.93 - bc.height, al * k, guard=True)


def _on_dark(c, im, x, y, lum=0.38, share=0.2):
    """does a text line (RGBA, top-left x, y) sit partly on a dark part of the frame (a navy / black top)? > share of its letters
    on it = yes: cream ink with a dark glow reads on skin and wall too, dark ink on a navy top does not (a hand moving over the
    shirt changes the mix during the beat - the choice is made once, so it leans to cream)"""
    a = np.asarray(im.split()[3], np.float32) / 255
    x, y = int(round(x)), int(round(y)); h, w = a.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0:
        return False
    aa = (a[y0 - y:y1 - y, x0 - x:x1 - x] > 0.5).astype(np.float32)
    lv = c.img[y0:y1, x0:x1] @ np.float32([0.299, 0.587, 0.114])
    return float((aa * (lv < lum)).sum()) > share * max(float(aa.sum()), 1.0)


def _glowed(im, col, blur):
    """a soft glow of col behind a text image (tracked lines have none); .glow_pad = the padding it added on each side"""
    pad = int(blur * 2.5) + 2
    a = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0); a.paste(im.split()[3], (pad, pad))
    g = Image.new("RGBA", a.size, tuple(col) + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(blur)))
    out = Image.alpha_composite(g, g); out.alpha_composite(im, (pad, pad))
    out.glow_pad = pad
    return out


def _under_face(c, y, block_h):
    """cover lines start at the pack's height, or under the face guard on a close-up (fx.py hid most of each line behind the
    face there), kept above the bottom 10 %"""
    return max(y, min(c.fy + c.fw * 1.6, c.H * 0.9 - block_h))


def _masthead(e):
    t = e.text(upper=True)
    prob = _masthead_problem(t)
    if prob:
        raise Refuse(f"cover-star: {prob}")
    return t


def _barcode(D):
    rnd = random.Random(1); bw, bh = int(D * 0.16), int(D * 0.09)
    im = Image.new("RGBA", (bw, bh), (255, 255, 255, 255)); d = ImageDraw.Draw(im); x = 8
    while x < bw - 8:
        w = rnd.choice((2, 2, 3, 5)); d.rectangle([x, 6, x + w - 1, bh - 18], fill=(0, 0, 0, 255)); x += w + rnd.choice((2, 3, 4))
    return im


def _cover_editorial(c, e, title):
    k = ease_out(c.lt / 0.35); al = fade(c, e); W, H = c.W, c.H
    lum = (c.img @ np.float32([0.299, 0.587, 0.114]))[..., None]
    soft = (c.img * 0.82 + lum * 0.18) * 0.9 + np.float32((252, 238, 228)) / 255 * 0.1      # warm film softening
    q = 4                                                                                # bloom: blurred at quarter size, then up
    bloom = cv2.resize(cv2.GaussianBlur(np.ascontiguousarray(np.clip(c.img[::q, ::q] - 0.62, 0, 1)), (0, 0), W * 0.012 / q),
                       (W, H), interpolation=cv2.INTER_LINEAR)
    c.img = c.img * (1 - k) + np.clip(soft + bloom * 0.55, 0, 1) * k
    ink, rose = rgb(e.o.get("color"), (26, 20, 22)), rgb(e.o.get("accent"), (168, 70, 94))
    cream = (252, 244, 236)

    def mast():
        size = int(H * 0.16)
        while size > 20 and font("didoneb", size).getlength(title) + size * 0.04 * len(title) > W * 0.92:
            size = int(size * 0.95)
        return tracked(title, size, "didoneb", ink, size * 0.04)
    m = cached(e, "m", mast)
    place(c, m, W / 2, H * 0.085 + m.height / 2, 1.05 - 0.05 * ease_out(c.lt / 0.5), 0, al * k, behind=True)
    if e.o.get("issue"):
        iss = cached(e, "i", lambda: tracked(str(e.o["issue"]), int(W * 0.022), "ui", ink, W * 0.006))
        place(c, iss, W / 2, H * 0.075, alpha=al * k, behind=True)
    rule = cached(e, "r", lambda: rrect(W * 0.86, max(3, W // 600), 1, ink + (255,)))
    place(c, rule, W / 2, H * 0.087 + m.height, alpha=al * k * 0.8, behind=True)
    styles = [("didonei", 0.085, ink), ("didoneb", 0.105, rose), ("ui", 0.03, ink)]
    night = (34, 26, 30)                                                         # the glow behind cream ink on a dark top
    ims = []                                                                     # the plain line images set the layout (as before)
    for j, ln in enumerate(cached(e, "lines", lambda: _lines(e, "lines", required=False))):
        kind, sz, col = styles[min(j, 2)]
        ims.append((cached(e, ("l", j), lambda: (tracked(ln, int(W * sz), kind, col, W * 0.006) if kind == "ui"
                                                 else text_img(ln, W * sz, kind, col, glow=(cream, W * 0.012)))), kind, ln, sz, col))
    y = cached(e, "ly", lambda: H * clamp(e.num("lines_y", 0.575), 0.3, 0.9) if e.o.get("lines_y") not in (None, "") else
               _under_face(c, H * 0.575, sum(im.height * (0.82 if kd != "ui" else 1.6) for im, kd, *_ in ims)))
    for j, (im, kind, ln, sz, col) in enumerate(ims):
        kj = ease_out((c.lt - 0.2 - 0.1 * j) / 0.35)

        def pick(im=im, kind=kind, ln=ln, sz=sz, col=col, y=y):
            """dark ink on a dark top (navy / black) vanishes: such a line goes cream with a dark glow; the small tracked lines get
            a glow either way (cream behind ink) -> (image, padding the glow added)"""
            dark = _on_dark(c, im, W * 0.05, y)
            ink_ = (col if col != ink else cream) if dark else col
            if kind == "ui":
                g = _glowed(tracked(ln, int(W * sz), kind, ink_, W * 0.006), night if dark else cream, W * 0.008)
                return g, g.glow_pad
            return (text_img(ln, W * sz, kind, ink_, glow=(night, W * 0.012)) if dark else im), 0
        im2, pad = cached(e, ("lc", j), pick)
        comp(c, im2, W * 0.05 - pad - (1 - kj) * W * 0.03, y - pad, al * kj, guard=True); y += im.height * (0.82 if kind != "ui" else 1.6)
    y = H * clamp(e.num("right_y", 0.715), 0.3, 0.92)
    for j, ln in enumerate(cached(e, "right", lambda: _lines(e, "right", required=False))):
        im = cached(e, ("r", j), lambda: text_img(ln, W * 0.058, "didonei", ink, glow=(cream, W * 0.01)))
        im2 = cached(e, ("rc", j), lambda: text_img(ln, W * 0.058, "didonei", cream, glow=(night, W * 0.01))
                     if _on_dark(c, im, W * 0.95 - im.width, y) else im)
        kj = ease_out((c.lt - 0.45 - 0.1 * j) / 0.35)
        comp(c, im2, W * 0.95 - im.width + (1 - kj) * W * 0.03, y, al * kj, guard=True); y += im.height * 0.78


fx_cover_star.grades_face = True


# ================================================================ 5. reject-stamp
@effect("reject-stamp", "a big rubber stamp slams onto the screen under your face",
        kind="graphic", value=1, caps="off", aspect="any", dur=(1.0, 2.0),
        params={"text": "the stamp word (default: the beat's accent / longest spoken word)", "color": "ink colour (#hex, default red)",
                "angle": "tilt in degrees (12)", "y": "vertical centre, share of the frame height (default: under the chin)"},
        demo={"text": "CRAZY", "dur": 1.6})
def fx_reject_stamp(c, e):
    word = cached(e, "word", lambda: e.text(upper=True)); col = rgb(e.o.get("color"), STAMP)

    def build():
        sw = c.D * (0.62 if c.W <= c.H else 0.9)                                # 16:9: a little wider (still well inside the frame)
        t = fit_text(word, sw, "bold", int(sw * 0.3), fill=col); pad = int(t.height * 0.12)
        im = Image.new("RGBA", (t.width + 4 * pad, t.height + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([3, 3, im.width - 4, im.height - 4], _px(c, 18), outline=col + (255,), width=max(4, pad // 2))
        im.alpha_composite(t, (2 * pad, pad))
        a = np.asarray(im.split()[3], np.float32) * np.clip(np.random.default_rng(3).uniform(0.55, 1.6, (im.height, im.width)), 0, 1)
        im.putalpha(Image.fromarray(a.astype(np.uint8)))                         # rough, grainy rubber edges
        return im
    st = cached(e, "s", build)
    k = clamp(c.lt / 0.16); sc = 2.3 - 1.3 * k * k
    if 0.16 < c.lt < 0.45:                                                      # the slam shakes the camera (frame + matte + face)
        a = (0.45 - c.lt) / 0.29 * c.D * 0.012; rnd = np.random.default_rng(int(round(c.t * 30)))
        dx, dy = float(rnd.uniform(-a, a)), float(rnd.uniform(-a, a))
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        c.img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
        c.m = cv2.warpAffine(c.m, M, (c.W, c.H)); c.fx += dx; c.fy += dy; moved(c, M)
    ang = e.num("angle", 12); rad = math.radians(abs(ang))
    half = (st.width * math.sin(rad) + st.height * math.cos(rad)) / 2              # the tilted stamp's half height (landed)
    y = clamp(e.num("y", 0) * c.H if e.o.get("y") not in (None, "") else c.fy + c.fw * 2.7, 0, min(c.H * 0.85, c.H * 0.97 - half))
    place(c, st, c.W / 2 * 0.6 + c.fx * 0.4, y, sc, ang, k * fade(c, e), guard=True)   # FACE GUARD


fx_reject_stamp.marks = lambda o, d: [0.16]


# ================================================================ 6. countdown-flip
@effect("countdown-flip", "a 3, 2, 1 flip clock above your head",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.5, 5.0),
        params={"from": "the first number (3; 1-9) - the beat is split evenly, about one second a number"},
        demo={"from": 3, "dur": 3.0})
def fx_countdown_flip(c, e):
    n0 = int(clamp(e.num("from", 3), 1, 9)); seg = e.d / n0
    i = min(n0 - 1, int(c.lt / seg)); cur, prev = n0 - i, n0 - i + 1
    f = clamp((c.lt - i * seg) / 0.3) if i > 0 else 1.0
    tw, th = int(c.D * 0.3), int(c.D * 0.38)

    def halves():
        out = {}
        for num in range(0, n0 + 2):
            im = rrect(tw, th, tw * 0.1, (30, 30, 34, 255))
            ImageDraw.Draw(im).text((tw / 2, th / 2), str(num), font=font("bold", th * 0.62), fill=CREAM + (255,), anchor="mm")
            out[(num, True)], out[(num, False)] = im.crop((0, 0, tw, th // 2)), im.crop((0, th // 2, tw, th))
        return out
    hv = cached(e, "h", halves)
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    im.paste(hv[(cur, True)], (0, 0)); im.paste(hv[(prev if f < 1 else cur, False)], (0, th // 2))
    if f < 0.5:                                                                 # the old top flap falls...
        h = max(1, int(th / 2 * (1 - 2 * f))); im.paste(hv[(prev, True)].resize((tw, h)), (0, th // 2 - h))
    elif f < 1:                                                                 # ...and the new bottom flap lands
        h = max(1, int(th / 2 * (2 * f - 1))); im.paste(hv[(cur, False)].resize((tw, h)), (0, th // 2))
    ImageDraw.Draw(im).line([(0, th // 2), (tw, th // 2)], fill=(0, 0, 0, 255), width=max(2, _px(c, 4)))
    tile = shadowed(im, _px(c, 16), _px(c, 10), 120)
    cx, cy, s = _spot(c, e, tile.width, tile.height, c.W / 2 * 0.6 + c.fx * 0.4, max(th / 2 + c.H * 0.05, c.fy - c.fw * 2.3))
    place(c, tile, cx, cy, s * (0.7 + 0.3 * ease_back(c.lt / 0.3)), 0, fade(c, e), behind=True)   # BEHIND you


fx_countdown_flip.marks = lambda o, d: [0.0] + [d * j / max(1, int(clamp(float(o.get("from") or 3), 1, 9)))
                                                for j in range(1, int(clamp(float(o.get("from") or 3), 1, 9)))]


# ================================================================ 7. scribble
@effect("scribble", "marker doodles draw themselves around you: a ring, an arrow from a hand-lettered label, sparks",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.5, 3.0),
        params={"text": "the hand-lettered label (default: the beat's accent / longest spoken word)",
                "color": "marker colour (#hex, default yellow)"},
        demo={"text": "good!"})
def fx_scribble(c, e):
    label = cached(e, "label", lambda: e.text())
    k16 = 1.45 if c.W > c.H else 1.0                                            # 16:9: a bolder marker (D is small there)
    col = rgb(e.o.get("color"), YELLOW) + (255,); wd = max(4, int(c.D * k16 / 130))
    lay, d = layer(c)
    rx, ry = c.fw * 1.0, c.fw * 1.3
    angs = np.linspace(-1.9, -1.9 + 2 * math.pi * 1.08, 70)
    ring = [(c.fx + rx * (1 + 0.04 * math.sin(3 * a)) * math.cos(a), c.fy + ry * (1 + 0.04 * math.cos(2 * a)) * math.sin(a)) for a in angs]
    hand_path(d, ring, col, wd, ease_inout(c.lt / 0.5))                        # a ring AROUND the head (outside the face)
    lab = cached(e, "lab", lambda: text_img(label, c.D * 0.075 * k16 ** 1.6, "hand", col[:3], shadow=_px(c, 6)))
    lx = clamp(c.fx + c.fw * 2.3, max(c.W * 0.2, lab.width * 0.5), min(c.W * 0.8, c.W - lab.width * 0.5))
    ly = max(c.H * 0.08, c.fy - c.fw * 2.4)
    pts = arrow_pts(lx - c.fw * 0.3, ly + c.fw * 0.5, c.fx + rx * 0.85, c.fy - ry * 0.75, -0.3)
    k2 = ease_out((c.lt - 0.45) / 0.35)
    if k2 > 0:
        hand_path(d, pts, col, wd, k2)
    if k2 >= 0.99:
        arrow_head(d, pts, col, wd, c.D * 0.035 * k16)
    for j, (sx, sy) in enumerate(((c.fx - c.fw * 1.9, c.fy - c.fw * 1.2), (c.fx - c.fw * 1.5, c.fy + c.fw * 0.6),
                                  (c.fx + c.fw * 1.6, c.fy + c.fw * 0.3))):
        ks = ease_back((c.lt - 0.8 - 0.1 * j) / 0.25) * c.fw * 0.28
        if ks > 0:
            d.line([(sx - ks, sy), (sx + ks, sy)], fill=col, width=wd); d.line([(sx, sy - ks), (sx, sy + ks)], fill=col, width=wd)
    al = fade(c, e)
    bb = lay.getbbox()
    if bb:                                                                      # composite only the drawn part (cheaper)
        comp(c, lay.crop(bb), bb[0], bb[1], al)
    if c.lt > 0.7:
        place(c, lab, lx, ly - lab.height * 0.15, 0.7 + 0.3 * ease_back((c.lt - 0.7) / 0.3), 8, al, guard=True)


# ================================================================ 8. match-cut
# filler copy of the news pages: the original pack's own MIT text (no outlet names) - blurred page texture around the word
MATCH_TXT = ("one clip went in and every cut came back before lunch while editors once spent whole weeks rebuilding the same "
             "timeline by hand early users called it unsettling then impossible to ignore the dead air was gone the captions "
             "matched and the colour finally looked like the room it was shot in nobody opened an editing app all week").split()
MATCH_PAPER = [(246, 243, 236), (236, 229, 212), (251, 251, 250), (241, 236, 228), (232, 232, 230), (248, 240, 228)]
MATCH_FONT = ["serif", "mont", "ui", "serif", "anton", "monts"]
MATCH_SIZE = [0.085, 0.07, 0.072, 0.095, 0.08, 0.068]
MATCH_DURS = [0.15, 0.15, 0.17, 0.19, 0.22, 0.26, 0.3, 0.45]


@effect("match-cut", "news pages cut on one word, locked in place behind your head",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(2.0, 3.0), gap_full=True,
        params={"text": "the word locked in the red box (default: the beat's accent / longest spoken word)",
                "color": "box colour (#hex, default red)"},
        demo={"text": "Canada", "dur": 2.6})
def fx_match_cut(c, e):
    word = cached(e, "word", lambda: e.text())
    k = clamp(c.lt / 0.06) * fade(c, e, 0.12)
    face_cam(c, 1 + 0.06 * ease_out(c.lt / e.d), 0.44)

    def anchor():                                                               # the word's spot: above the head, inside the frame
        ww = max(font(MATCH_FONT[j], _msize(c, j, word)).getlength(word) for j in range(6)) * 1.2
        wh = max(_msize(c, j, word) for j in range(6)) * 1.3
        lo, hi = ww / 2 + c.D * 0.04, max(ww / 2 + c.D * 0.04, c.W - ww / 2 - c.D * 0.04)
        wy = max(c.H * 0.1, c.fy - c.fw * 1.55)
        if c.W <= c.H:
            return clamp(c.W / 2 * 0.5 + c.fx * 0.5, lo, hi), wy
        best = None                                                             # 16:9: where people (matte) hide the least of it
        for k_, x in enumerate((c.W / 2 * 0.5 + c.fx * 0.5, c.fx - c.fw * 2.2, c.fx + c.fw * 2.2)):
            x = clamp(x, lo, hi)
            y0, y1, x0, x1 = int(max(0, wy - wh / 2)), int(min(c.H, wy + wh / 2)), int(max(0, x - ww / 2)), int(min(c.W, x + ww / 2))
            cov = float(c.m[y0:y1, x0:x1].mean()) - (0.1 if k_ == 0 else 0.0) if x1 > x0 and y1 > y0 else 1.0
            if best is None or cov < best[0]:
                best = (cov, x)
        return best[1], wy
    wx, wy = cached(e, "anchor", anchor)
    t, j = c.lt, 0
    while j < len(MATCH_DURS) - 1 and t > MATCH_DURS[j]:
        t -= MATCH_DURS[j]; j += 1
    if e.state.get("pg_j") != j:                                               # one page in memory at a time (float, ~25 MB at 1080p)
        e.state["pg_j"], e.state["pg"] = j, _match_page(c, e, j, wx, wy, word).astype(np.float32) / 255
    a = (1 - c.m[..., None]) * k
    bx, by, bw_, bh_ = _match_box(c, j, wx, wy, word)                          # the red word box: counted for the group check
    x0, y0, x1, y1 = int(max(0, bx)), int(max(0, by)), int(min(c.W, bx + bw_)), int(min(c.H, by + bh_))
    if x1 > x0 and y1 > y0:
        behind_note(c, np.full((y1 - y0, x1 - x0), k, np.float32), x0, y0)
    c.img = c.img + (e.state["pg"] - c.img) * a                                 # the page replaces the room, you stay in front


def _msize(c, j, word):
    size = c.D * MATCH_SIZE[j % 6] * (1.5 if c.W > c.H else 1.0)                # 16:9: bigger type (D is small there)
    ww = font(MATCH_FONT[j % 6], size).getlength(word)
    return size * min(1.0, c.W * 0.86 / max(ww, 1))                             # a long word shrinks its page's type to fit


fx_match_cut.marks = lambda o, d: [round(sum(MATCH_DURS[:j]), 3) for j in range(len(MATCH_DURS)) if sum(MATCH_DURS[:j]) < d]


def _match_box(c, j, wx, wy, word):
    """the red word box of page j: (x, y, w, h) - the same numbers _match_page draws it with"""
    size = _msize(c, j, word); f = font(MATCH_FONT[j % 6], size)
    asc = -f.getbbox("Ag")[1]; ww = f.getlength(word); bb = f.getbbox(word); padx, pady = size * 0.22, size * 0.12
    return wx - ww / 2 - padx, wy - asc + bb[1] - pady, ww + 2 * padx, (bb[3] - bb[1]) + 2 * pady + size * 0.08


def _match_page(c, e, j, wx, wy, word):
    """one article page (uint8 HxWx3) with the word in a red box locked at (wx, wy)"""
    W, H = c.W, c.H; rnd = random.Random(31 + j)
    paper, kind = MATCH_PAPER[j % 6], MATCH_FONT[j % 6]
    size = _msize(c, j, word); f = font(kind, size); lh = size * 1.22
    red = rgb(e.o.get("color"), STAMP)
    im = Image.new("RGB", (W, H), paper); d = ImageDraw.Draw(im); ink = (40, 38, 36)
    asc = -f.getbbox("Ag")[1]
    ww = f.getlength(word); bx0 = wx - ww / 2

    def run(x, y, direction):                                                   # one line of filler words, drawn in one call
        words = []
        while (x < W + size if direction > 0 else x > -size * 6):
            w_ = rnd.choice(MATCH_TXT) + " "; words.append(w_)
            x += f.getlength(w_) * direction
        line = "".join(words if direction > 0 else words[::-1])
        d.text((x - f.getlength(line) if direction > 0 else x, y), line, font=f, fill=ink)
    off = rnd.uniform(0, size * 3)
    ky = wy - asc
    y = ky - lh * math.ceil(ky / lh + 1)
    while y < H + lh:
        if abs(y - ky) >= 1:
            run(-off - rnd.uniform(0, size * 4), y, 1)
        y += lh
    d.rectangle([0, ky - lh * 0.1, W, ky + lh * 0.95], fill=paper)             # the word's own line: text runs out from the box
    run(bx0 - size * 0.45, ky, -1); run(bx0 + ww + size * 0.45, ky, 1)
    a = np.asarray(im, np.float32) / 255
    bl = cv2.GaussianBlur(a, (0, 0), max(1.0, c.D * 0.006))
    yy, xx = np.ogrid[0:H, 0:W]
    dd = np.clip((((xx - wx) / (W * 0.62)) ** 2 + ((yy - wy) / (H * 0.32)) ** 2) - 0.15, 0, 1)[..., None]
    a = a * (1 - dd) + bl * dd                                                  # sharp round the word, soft + darker at the edges
    a *= (1 - 0.18 * np.clip(dd * 1.4, 0, 1))
    pg = Image.fromarray((a * 255).astype(np.uint8)).convert("RGBA")
    bb = f.getbbox(word); padx, pady = size * 0.22, size * 0.12
    box = rrect(ww + 2 * padx, (bb[3] - bb[1]) + 2 * pady + size * 0.08, size * 0.08, red + (255,))
    ImageDraw.Draw(box).text((padx, pady - bb[1]), word, font=f, fill=(255, 255, 255, 255))
    pg.alpha_composite(box, (int(bx0 - padx), int(wy - asc + bb[1] - pady)))
    return np.asarray(pg.convert("RGB"), np.uint8)


# ================================================================ 9. comment-box (looks sheet | bar)
REACT = ["\U0001f525", "\U0001f602", "\U0001f60d", "\U0001f44f", "\U0001f64c", "\U0001f62e", "❤️", "\U0001f4af"]


def _comment_check(d):
    if d.get("handle") and str(d["handle"]).strip().lstrip("@").lower() in ("you", "author"):
        return "handle: your own handle (not a placeholder)"
    return None


@effect("comment-box", "a comment sheet above your head types your word, posts it, gets a heart and your reply",
        kind="graphic", value=1, aspect="any", dur=(2.5, 4.0), check=_comment_check,
        caps=lambda o: "off" if o.get("look") == "bar" else "keep",
        looks={"sheet": None, "bar": None},
        params={"text": "the word typed into the comment (default: the beat's accent / longest spoken word)",
                "handle": "YOUR own handle, shown on your reply (no @; none = no name)",
                "reply": "your reply under the comment (your words; no reply row when not given)",
                "chip": "a small link chip under the reply (your words; none when not given)",
                "look": "sheet (default: a dark comment sheet above your head, your hair in front) | bar (a comment bar low in the frame)"},
        demo={"text": "CANADA", "handle": "ytreaper", "reply": "Hi everyone at home", "chip": "Canada", "dur": 3.2})
def fx_comment_box(c, e):
    (_comment_bar if e.look == "bar" else _comment_sheet)(c, e)


fx_comment_box.marks = lambda o, d: ([0.35 + 0.08 * len(str(o.get("text") or "word")) + 0.25] if o.get("look") == "bar"
                                     else [0.4 + 0.06 * len(str(o.get("text") or "word")), 0.65 + 0.06 * len(str(o.get("text") or "word"))])


def _person(sz, bg=(92, 92, 98), fg=(210, 210, 214)):
    """a neutral avatar (a person glyph) - never a platform's or another creator's picture"""
    s = max(4, int(sz)); im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=tuple(bg) + (255,))
    m = Image.new("L", (s, s), 0); md = ImageDraw.Draw(m)
    md.ellipse([s * 0.34, s * 0.18, s * 0.66, s * 0.5], fill=255); md.ellipse([s * 0.16, s * 0.56, s * 0.84, s * 1.2], fill=255)
    circ = Image.new("L", (s, s), 0); ImageDraw.Draw(circ).ellipse([0, 0, s - 1, s - 1], fill=255)
    m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(circ)))
    im.paste(Image.new("RGBA", (s, s), tuple(fg) + (255,)), (0, 0), m)
    return im


def _faded(im, a):
    im = im.copy(); im.putalpha(im.split()[3].point(lambda v: v * a // 255)); return im


def _comment_sheet(c, e):
    """a dark comment sheet above your head (your hair in front): the word types in, posts, gets a heart, then your reply drops in"""
    W, H = c.W, c.H; u = c.D / 1080; al = fade(c, e)
    word = cached(e, "word", lambda: e.text())
    handle = str(e.o.get("handle") or "").strip().lstrip("@")
    reply, chip = str(e.o.get("reply") or "").strip(), str(e.o.get("chip") or "").strip()
    ac = tuple(c.accent); acd = tuple(int(v * 0.55 + 70 * 0.45) for v in ac)
    sw, sh = 740 * u, 450 * u
    t_post = 0.3 + 0.06 * len(word) + 0.1; t_heart, t_rep = t_post + 0.25, t_post + 0.4
    sheet = rrect(sw, sh, 30 * u, (38, 38, 40, 248)); d = ImageDraw.Draw(sheet)
    white, grey = (245, 245, 245, 255), (160, 160, 166, 255)
    d.rounded_rectangle([sw / 2 - 32 * u, 14 * u, sw / 2 + 32 * u, 20 * u], 3 * u, fill=(110, 110, 116, 255))
    d.text((sw / 2, 50 * u), "Comments", font=font("uib", 26 * u), fill=white, anchor="mm")
    d.line([(0, 80 * u), (sw, 80 * u)], fill=(60, 60, 64, 255), width=max(1, int(2 * u)))
    if c.lt < t_post:
        d.text((sw / 2, 190 * u), "Start the conversation.", font=font("uim", 21 * u), fill=grey, anchor="mm")
    else:
        q = ease_out((c.lt - t_post) / 0.25); oy = (1 - q) * -20 * u; a8 = int(255 * clamp(q * 1.5))
        sheet.alpha_composite(_faded(_person(46 * u), a8), (int(26 * u), int(100 * u + oy)))
        d.text((88 * u, 108 * u + oy), "you", font=font("uib", 19 * u), fill=white[:3] + (a8,), anchor="lm")
        d.text((88 * u + font("uib", 19 * u).getlength("you ") + 4 * u, 108 * u + oy), "now", font=font("uim", 18 * u),
               fill=grey[:3] + (a8,), anchor="lm")
        wf = font("uib", 50 * u)
        while wf.size > 14 and wf.getlength(word) > sw - 150 * u:                # a long word shrinks to fit the sheet
            wf = font("uib", wf.size * 0.9)
        d.text((86 * u, 128 * u + oy + (50 * u - wf.size) * 0.5), word, font=wf, fill=white[:3] + (a8,))
        d.text((88 * u, 196 * u + oy), "Reply", font=font("uim", 17 * u), fill=grey[:3] + (a8,), anchor="lm")
        hk = ease_back((c.lt - t_heart) / 0.3)
        if hk > 0:
            hh = heart(30 * u * hk, (255, 48, 64)); sheet.alpha_composite(hh, (int(sw - 46 * u - hh.width / 2), int(130 * u - hh.height / 2)))
        rk = ease_out((c.lt - t_rep) / 0.25)
        if rk > 0 and reply:
            ra = int(255 * clamp(rk * 1.5)); ry = 226 * u + (1 - rk) * 16 * u; rx = 88 * u
            sheet.alpha_composite(_faded(face_chip(c, e, 34 * u), ra), (int(rx), int(ry)))   # the speaker's OWN face
            nx = rx + 46 * u
            if handle:
                d.text((nx, ry + 8 * u), handle, font=font("uib", 18 * u), fill=white[:3] + (ra,), anchor="lm")
                nx += font("uib", 18 * u).getlength(handle) + 10 * u
            d.text((nx, ry + 8 * u), "Author", font=font("uim", 16 * u), fill=grey[:3] + (ra,), anchor="lm")
            rf = font("uim", 22 * u)
            d.text((rx + 46 * u, ry + 36 * u), reply, font=rf, fill=white[:3] + (ra,), anchor="lm")
            gift = emoji("\U0001f381", 24 * u)
            if gift is not None:
                sheet.alpha_composite(_faded(gift, ra), (int(rx + 52 * u + rf.getlength(reply)), int(ry + 36 * u - gift.height / 2)))
            ck = ease_back((c.lt - t_rep - 0.12) / 0.3)
            if ck > 0 and chip:
                ct = text_img(chip, 19 * u, "uib", _ink_on(ac)); lk = emoji("\U0001f517", 20 * u)
                cw_ = ct.width + (lk.width + 4 * u if lk is not None else 0) + 10 * u
                cp = rrect(cw_, ct.height * 0.9, ct.height * 0.45, ac + (255,))
                x0 = 6 * u
                if lk is not None:
                    cp.alpha_composite(lk, (int(x0 + 4 * u), int((cp.height - lk.height) / 2))); x0 += lk.width + 4 * u
                cp.alpha_composite(ct, (int(x0), int((cp.height - ct.height) / 2)))
                cp = cp.resize((max(1, int(cp.width * (0.6 + 0.4 * ck))), max(1, int(cp.height * (0.6 + 0.4 * ck)))))
                sheet.alpha_composite(cp, (int(rx + 46 * u), int(ry + 56 * u)))
    ey = sh - 140 * u
    for j, ch in enumerate(REACT):
        im = emoji(ch, 36 * u)
        if im is not None:
            sheet.alpha_composite(im, (int(36 * u + j * (sw - 72 * u - 36 * u) / 7), int(ey)))
    iy = sh - 78 * u
    sheet.alpha_composite(_person(48 * u), (int(22 * u), int(iy)))
    d.rounded_rectangle([82 * u, iy, sw - 22 * u, iy + 48 * u], 24 * u, fill=(54, 54, 58, 255))
    typed = word[:int(clamp((c.lt - 0.3) / (0.06 * len(word))) * len(word) + 1e-3)] if c.lt < t_post else ""
    tf = font("uib", 26 * u)
    if typed:
        d.text((104 * u, iy + 24 * u), typed, font=tf, fill=white, anchor="lm")
        if int(c.lt * 4) % 2:
            xc = 104 * u + tf.getlength(typed) + 3 * u
            d.rectangle([xc, iy + 10 * u, xc + 2 * u, iy + 38 * u], fill=ac + (255,))
    else:
        d.text((104 * u, iy + 24 * u), f"Add a comment for {handle}" if handle else "Add a comment...", font=font("uim", 20 * u),
               fill=grey, anchor="lm")
    pressed = t_post - 0.08 <= c.lt < t_post
    post_col = (tuple(min(255, int(v * 0.6 + 255 * 0.4)) for v in ac) if pressed else (ac if typed else acd)) + (255,)
    d.text((sw - 44 * u, iy + 24 * u), "Post", font=font("uib", 23 * u), fill=post_col, anchor="rm")
    blur, dy = max(4, int(22 * u)), max(2, int(10 * u)); pad = int(blur * 2 + dy)          # the shadow never changes: blur it once
    shade = cached(e, "sheet_sh", lambda: shadowed(rrect(sw, sh, 30 * u, (38, 38, 40, 248)), blur, dy, 120))
    out = shade.copy(); out.alpha_composite(sheet, (pad, pad)); sheet = out
    bottom = c.fy - c.fw * 0.5; s = 1.0                                         # the hair overlaps the sheet's bottom edge
    if bottom - sheet.height < H * 0.02:
        s = max(0.6, (bottom - H * 0.02) / sheet.height)
    cx, cy = W / 2 * 0.5 + c.fx * 0.5, bottom - sheet.height * s / 2
    if c.W > c.H:                                                               # 16:9: above, or beside you when people / no room
        cx, cy, s = _spot(c, e, sheet.width, sheet.height, cx, bottom - sheet.height / 2, top=bottom, key="sheet")
    cy += 3 * u * math.sin(c.lt * 3.2)
    place(c, sheet, cx, cy, s * (0.85 + 0.15 * ease_back(c.lt / 0.3)), 1.2, al * clamp(c.lt / 0.1), behind=True)   # BEHIND you


def _bar_spot(c, bw, bh):
    """where the bar + its comment bubble fit WITHOUT touching a face guard - the speaker's or another person's (a soft hole bitten
    out of the white UI looks melted): ("below", y, x, s) under the chin / ("side", y, x, s) beside the face in 16:9, on the side
    people cover least / None = no room (the sheet look is drawn instead). Decided on the beat's first frame, with a margin for the
    punch-ins of the jump cuts."""
    need = 1.5 * bh + c.D * 0.02                                                # bubble + bar: bar centre to the bubble's top
    pad = c.D * 0.03

    def clear(cx, y, s):                                                        # the bubble + bar rectangle stays off every face
        x0, x1 = int(max(0, cx - bw * s / 2 - pad)), int(min(c.W, cx + bw * s / 2 + pad))
        y0, y1 = int(max(0, y - need * s - pad)), int(min(c.H, y + bh * s / 2 + pad))
        if x1 <= x0 or y1 <= y0:
            return False
        sub = Ctx(); sub.fx, sub.fy, sub.fw = c.fx, c.fy, c.fw * 1.15; sub.others = [(x, y_, w * 1.15) for x, y_, w in (c.others or ())]
        return float(face_mask(sub, x0, y0, x1, y1).max()) < 0.02
    guard = c.fy + c.fw * 1.35 * 1.1 * 1.15                                     # the speaker's guard bottom (+15 %: a punch-in)
    x = c.W / 2 * 0.6 + c.fx * 0.4
    for s in (1.0, 0.85, 0.72):
        lo, hi = guard + pad + need * s, c.H * 0.97 - bh * s / 2
        if lo <= hi:
            y = clamp(c.H * 0.8, lo, hi)
            if clear(x, y, s):
                return ("below", y, x, s)
    if c.W > c.H:                                                               # 16:9: beside the face, where people cover least
        best = None
        for sd in (-1, 1):
            free = (c.fx - c.fw * 1.4 - c.W * 0.03) if sd < 0 else (c.W * 0.97 - c.fx - c.fw * 1.4)
            s = clamp(free / max(bw, 1), 0.0, 1.0)
            if s < 0.5:
                continue
            cx = c.fx + sd * (c.fw * 1.4 + bw * s / 2)
            for y in (clamp(c.fy + c.fw * 0.9, c.H * 0.06 + need * s, c.H * 0.97 - bh * s / 2), c.H * 0.97 - bh * s / 2):
                if not clear(cx, y, s):
                    continue
                x0, x1 = int(max(0, cx - bw * s / 2)), int(min(c.W, cx + bw * s / 2)); y0, y1 = int(max(0, y - need * s)), int(min(c.H, y + bh * s / 2))
                cov = float(c.m[y0:y1, x0:x1].mean()) if x1 > x0 and y1 > y0 else 1.0
                if best is None or cov < best[0]:
                    best = (cov, ("side", y, cx, s))
        if best:
            return best[1]
    return None


def _comment_bar(c, e):
    """a white comment bar low in the frame: the word types, posts, and pops up as a comment with a heart - placed where the face
    guard never bites it (under the chin, beside the face in 16:9, else the sheet look)"""
    word = cached(e, "word", lambda: e.text())
    ac = tuple(c.accent); acp = _deep(ac)
    k16 = 1.45 if c.W > c.H else 1.0                                            # 16:9: a wider bar (D is small there)
    bw, bh = int(c.D * 0.9 * k16), int(c.D * 0.11 * k16)
    spot = cached(e, "bar_spot", lambda: _bar_spot(c, bw, bh))
    if spot is None:                                                            # no room off the face: the sheet behind the head
        return _comment_sheet(c, e)
    mode, y_end, bx, sc = spot
    if sc < 0.999:
        bw, bh = int(bw * sc), int(bh * sc)
    slide = ease_out(c.lt / 0.3); y = y_end + (1 - slide) * c.H * 0.25
    type_t, post_t = 0.35, 0.35 + 0.08 * len(word) + 0.25
    typed = word[:int(clamp((c.lt - type_t) / (0.08 * len(word))) * len(word) + 0.001)] if c.lt < post_t else ""
    im = rrect(bw, bh, bh / 2, (255, 255, 255, 245)); d = ImageDraw.Draw(im)
    r = bh * 0.32
    im.alpha_composite(_person(2 * r, bg=(200, 200, 206), fg=(255, 255, 255)), (int(bh * 0.2), int(bh / 2 - r)))
    f = font("ui", bh * 0.3)
    while f.size > 10 and f.getlength(word + "|") > bw - bh * 2.4:
        f = font("ui", f.size * 0.9)
    if typed:
        d.text((bh * 0.95, bh / 2), typed + ("|" if int(c.lt * 4) % 2 else ""), font=f, fill=INK + (255,), anchor="lm")
    elif c.lt < post_t:
        d.text((bh * 0.95, bh / 2), "Add a comment...", font=f, fill=(150, 150, 150, 255), anchor="lm")
    light = tuple(int(v * 0.45 + 255 * 0.55) for v in acp)
    d.text((bw - bh * 0.4, bh / 2), "Post", font=font("ui", bh * 0.3), fill=(acp if typed else light) + (255,), anchor="rm")
    al = fade(c, e)
    bx = bx if mode == "side" else c.W / 2 * 0.6 + c.fx * 0.4                  # under the chin it follows the face across the frame
    place(c, cached(e, ("bar_sh", typed, int(c.lt * 4) % 2, c.lt < post_t), lambda: shadowed(im, _px(c, 14), _px(c, 6), 100)),
          bx, y, alpha=al, guard=True)
    if c.lt >= post_t:
        k = ease_back((c.lt - post_t) / 0.3)
        hk = ease_back((c.lt - post_t - 0.3) / 0.3)
        bub = rrect(int(c.D * 0.52 * k16 * sc), int(bh * 0.85), bh * 0.3, (255, 255, 255, 240)); bd = ImageDraw.Draw(bub)
        bd.text((bh * 0.3, bub.height * 0.32), "you", font=font("ui", bh * 0.2), fill=(120, 120, 120, 255), anchor="lm")
        bd.text((bh * 0.3, bub.height * 0.66), word, font=f, fill=INK + (255,), anchor="lm")
        if hk > 0:
            hh = heart(bh * 0.4 * hk); bub.alpha_composite(hh, (int(bub.width - bh * 0.3 - hh.width), int(bub.height / 2 - hh.height / 2)))
        x0 = bx - bw / 2 + c.D * 0.03 * sc
        place(c, shadowed(bub, _px(c, 12), _px(c, 5), 90), x0 + bub.width / 2, y - bh * 1.05, 0.7 + 0.3 * k, 0,
              al * clamp((c.lt - post_t) / 0.1), guard=True)


# (name, demo params) of every effect in this batch - tools/talkfx_selftest.py renders each on a synthetic frame
SELFTEST = [
    ("red-collage", {"text": "CANADA", "lines": "SAY HI|EVERYONE|AT HOME"}),
    ("headline-box", {"text": "What a|crazy day."}),
    ("split-headline", {"text": "Hi to|everyone|at home.", "hl": "everyone", "pill": "from orbit"}),
    ("cover-star", {"text": "CANADA", "issue": "THE HOME ISSUE", "lines": "a crazy day|a long day", "right": "a crazy day,|a long day"}),
    ("reject-stamp", {"text": "CRAZY", "dur": 1.6}),
    ("countdown-flip", {"from": 3, "dur": 3.0}),
    ("scribble", {"text": "good!"}),
    ("match-cut", {"text": "Canada", "dur": 2.6}),
    ("comment-box", {"text": "CANADA", "handle": "ytreaper", "reply": "Hi everyone at home", "chip": "Canada", "dur": 3.2}),
]
