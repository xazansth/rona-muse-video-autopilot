# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx batch "core": the two pattern effects every batch copies (a front layer + camera, a behind-the-head layer).
Ported from scripts/fx.py of claude-video-effects (MIT, Copyright (c) 2026 Vibha Ramprakash) - studio/talkfx/LICENSES-third-party.md.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
from studio.talkfx import effect
from studio.talkfx.core import (CREAM, INK, Image, ImageDraw, Refuse, clamp, ease_back, ease_out, face_cam, fit_size, place,  # noqa: F401
                                rgb, rrect, shadowed, text_img, cached)


# ---------------------------------------------------------------- 1. a camera move + a thin outline + a face-guarded pill
@effect("locked-on", "corner brackets snap onto your face and the camera follows you",
        kind="graphic", value=1, aspect="any", dur=(1.0, 3.0),
        caps="off",                       # the 1.35x push puts the face where the chest captions sit; the pill carries the word
        aliases=("lock-on",),
        params={"text": "the tag under the chin (default LOCKED ON; a short spoken key word reads best)",
                "zoom": "how far the camera pushes in on the face (1.35, max 2)"},
        demo={"text": "CRAZY", "zoom": 1.35})
def fx_locked_on(c, e):
    zoom = min(2.0, max(1.0, e.num("zoom", 1.35)))
    face_cam(c, 1 + (zoom - 1) * ease_out(c.lt / 0.6))                     # camera FIRST: the face moves, then we draw on it
    snap = ease_out(c.lt / 0.22)
    s = c.fw * 0.85 * (1 + 0.6 * (1 - snap))                                # brackets start 60 % wider and snap in
    al = clamp(c.lt / 0.12) * clamp((e.d - c.lt) / 0.2)
    q = max(2, int(c.D / 300))                                              # brackets cached per 3-4 px of size (the blur is the cost)
    if e.state.get("br_k") != int(s / q):                                   # keep only the current size (memory)
        e.state["br_k"], e.state["br"] = int(s / q), _brackets(int(s / q) * q, c.D)
    place(c, e.state["br"], c.fx, c.fy, alpha=al)                           # thin outline AROUND the face: plain layer
    tag = cached(e, "tag", lambda: text_img(str(e.o.get("text") or "LOCKED ON").upper(), c.D * 0.03, "mono", INK))
    pill = cached(e, "pill", lambda: _pill(tag))
    # under the chin, just outside the face-guard ellipse (fx.py put it inside, where the guard hid it on every close-up)
    py = c.fy + max(s * 1.25 + pill.height, c.fw * 1.35 * 1.12 + pill.height * 0.6)
    place(c, pill, c.fx, py, alpha=clamp((c.lt - 0.15) / 0.15) * al, guard=True)   # FACE GUARD


def _brackets(s, D):
    size = int(2 * s + 40)
    im = Image.new("RGBA", (size, int(size * 1.25)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 20, 20, size - 20, im.height - 20
    L = int(s * 0.32); wd = max(3, int(D / 200))
    for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(px, py + dy * L), (px, py), (px + dx * L, py)], fill=(255, 255, 255, 255), width=wd, joint="curve")
    return shadowed(im, 6, 2, 120)


def _pill(tag):
    p = rrect(tag.width + 10, tag.height, tag.height / 2, (255, 255, 255, 235)); p.alpha_composite(tag, (5, 0))
    return p


# ---------------------------------------------------------------- 2. a layer BEHIND the speaker that follows the face
@effect("backdrop-word", "a giant word drops in behind you",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.5, 3.0),
        params={"text": "the word (default: the beat's accent / longest spoken word)",
                "color": "text colour (#hex, default cream)", "font": "bold (Archivo Black) | serif (Instrument Serif italic)"},
        demo={"text": "CANADA"})
def fx_backdrop_word(c, e):
    kind = e.o.get("font", "bold") if e.o.get("font") in ("bold", "serif") else "bold"

    def build():
        word = str(e.o["text"]) if e.o.get("text") else e.text(upper=(kind == "bold"))   # the member's text as written
        # 16:9 has little headroom: cap the word's height to the room above the face (9:16 keeps the 94 %-width fit)
        room = 2 * (c.fy - c.fw * 1.05 - c.H * 0.03)
        max_h = max(c.D * 0.16, min(c.D * 0.42, room))
        size = fit_size(word, c.W * 0.94, kind, 400, max_h=max_h)
        return text_img(word, size, kind, fill=rgb(e.o.get("color"), CREAM), shadow=10)
    im = cached(e, "w", build)
    k = ease_back(c.lt / 0.42)                                              # drops from above the frame with a back-ease landing
    y_end = max(c.fy - c.fw * 1.05, im.height * 0.42)
    y = -im.height + (y_end + im.height) * k
    place(c, im, c.W / 2 * 0.6 + c.fx * 0.4, y, alpha=clamp((e.d - c.lt) / 0.2), behind=True)   # BEHIND the speaker


SELFTEST = [("locked-on", {"text": "CRAZY"}), ("backdrop-word", {"text": "CANADA"})]
