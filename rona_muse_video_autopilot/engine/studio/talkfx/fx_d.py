# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""talkfx batch "d" - UI PANELS AND DATA: glass-graph (+ look bento), the-bill, checklist, todo, toggles, tier-list, timeline, tap,
uninstall, shortcut-rain.
Ported from scripts/fx.py of claude-video-effects (MIT, Copyright (c) 2026 Vibha Ramprakash) - studio/talkfx/LICENSES-third-party.md.
Follow THE PATTERN in the studio/talkfx/__init__.py docstring (studio/talkfx/fx_core.py is the worked example). Edit ONLY this file.

What changed from fx.py: every panel sizes from c.D and keeps to the free side of the face / under the chin in 16:9; the platform
colours (follow blue, system-dialog blue, the switch green, the orange spark / tile) became c.accent; every invented default is gone
(receipt, task lists, view counts, the 59 % / 197K / 672K numbers, the AI-editor titles): the member's own words and REAL numbers, or
Refuse; todo / toggles / checklist share one tick rule (spoken words or seconds -> e.times; fx.py read toggles' ticks as seconds into
the effect and todo's as video seconds); tap's click time is "flip" (fx.py's "at" clashes with the beat's own "at"); timeline shows
the real timecode; the checklist icon is a neutral spinner / tick; glass-graph's bento tiles only draw from real numbers and keep off
the face; uninstall's dialog is a plain progress card.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from studio.talkfx import effect
from studio.talkfx.core import (CREAM, INK, WHITE, YELLOW, Refuse, cached, clamp, comp, cv2, ease_back, ease_inout, ease_out,
                                face_cam, fade, fit_size, fit_text, font, glass, light_matte, lines_fit, num_parts, place, pop, ramp, rgb, rrect,
                                shadowed, text_img, tick, vignette)


# ================================================================ shared helpers
def _ink_on(col):
    """dark text on a light fill (a yellow accent), white text on a dark one"""
    r, g, b = [int(x) for x in col[:3]]
    return INK if 0.299 * r + 0.587 * g + 0.114 * b > 165 else WHITE


def _side(c, e):
    """+1 = the free side is right of the face, -1 = left. Decided on the beat's first frame, so a panel never jumps sides."""
    return cached(e, "_side", lambda: 1 if c.fx <= c.W / 2 else -1)


def _cx(c, w, x=None, margin=0.03):
    """a centre x keeping a panel w px wide inside the frame (default: under / on the face)"""
    m = c.W * margin
    x = c.fx if x is None else x
    if w + 2 * m >= c.W:
        return c.W / 2
    return clamp(x, w / 2 + m, c.W - w / 2 - m)


GUARD_K = 1.55   # the face guard reaches ~1.5 face widths under the face centre (comp's soft ellipse): a panel under the chin starts below


def _under(c, e, w, h):
    """where a panel w x h px that belongs under the chin goes: "below" when it fits between the face guard and the frame bottom,
    else (16:9: a small face low in a wide frame) "side" = beside the head on its free side. Decided on the beat's first frame."""
    return cached(e, "_under", lambda: "below" if c.H >= c.W or c.fy + c.fw * GUARD_K + h <= c.H * 0.97 else "side")


def _beside(c, e, w, h):
    """centre of a panel w x h px standing beside the head (free side), level with the face / shoulders"""
    x = _cx(c, w, c.fx + _side(c, e) * (c.fw * 1.25 + w / 2))
    return x, clamp(c.fy + c.fw * 0.5, h / 2 + c.H * 0.04, c.H - h / 2 - c.H * 0.04)


def _list(e, key="text", what="items", most=8):
    """the member's list (a | string or a JSON list) -> [str]; Refuse when empty / too long"""
    v = e.o.get(key)
    items = [str(x).strip() for x in (v if isinstance(v, (list, tuple)) else str(v or "").split("|"))]
    items = [x for x in items if x]
    if not items:
        raise Refuse(f"{e.name}: needs {key} - the member's own {what} joined by |")
    if len(items) > most:
        raise Refuse(f"{e.name}: {len(items)} {what} - at most {most} fit")
    return items


def _ticks(e, n, default):
    """when each of n rows ticks (seconds into the beat): the "ticks" param (spoken words resolved by the build, or seconds) else default"""
    try:
        ts = e.times("ticks", n)
    except (TypeError, ValueError):
        raise Refuse(f"{e.name}: ticks must be spoken words (the build resolves them) or seconds")
    return list(default) if ts is None else ts[:n]


def _num(v, what):
    """a real number as the member wrote it: '$12.4K' -> {pre '$', v 12.4, suf 'K', dp 1, commas, raw}; Refuse when there is none"""
    s = str(v).strip()
    if not any(ch.isdigit() for ch in s):
        raise Refuse(f"{what}={s!r} is not a number - give the member's REAL number (never a made-up one)")
    val, suf, dp = num_parts(s)
    j = 0
    while j < len(s) and not (s[j].isdigit() or s[j] in ".-"):
        j += 1
    return {"pre": s[:j], "v": val, "suf": suf, "dp": dp, "commas": "," in s, "raw": s}


def _fmt(n, v, done=False):
    """a counting value in the target's format; done = the target exactly as written"""
    if done:
        return n["raw"]
    return f"{n['pre']}{v:,.{n['dp']}f}{n['suf']}" if n["commas"] else f"{n['pre']}{v:.{n['dp']}f}{n['suf']}"


def _pair(v):
    """'29%::of viewers' -> ('29%', 'of viewers')"""
    a, _, b = str(v).partition("::")
    return a.strip(), b.strip()


def _bar_vals(v):
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v], ""
    a, lab = _pair(v)
    return [x.strip() for x in a.split("|") if x.strip()], lab


# ================================================================ 1. glass-graph (+ look bento)
def _check_graph(d):
    for k in ("from", "to"):
        if d.get(k) not in (None, ""):
            _num(d[k], k)
    if d.get("look") == "bento":
        if d.get("donut"):
            p = _num(_pair(d["donut"])[0], "donut")["v"]
            if not 0 <= p <= 100:
                return f"donut {p:g} is not a percentage (0-100)"
        if d.get("kpi"):
            _num(_pair(d["kpi"])[0], "kpi")
        if d.get("bars"):
            vals, _ = _bar_vals(d["bars"])
            if not vals:
                return "bars needs the member's values joined by | (\"197|140|124::label\")"
            for x in vals:
                _num(x, "bars")
    return None


def _graph(im, c, e, g, col, k):
    """label + counting number + climbing area graph with a glow drawn INTO im (a glass panel). k = the look's proportions."""
    gw, gh = im.size
    lay = Image.new("RGBA", (gw, gh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); pad = gw * k["pad"]
    lab = str(e.o.get("text") or "").strip().upper()
    if lab:
        d.text((pad, pad * k["lab_y"]), lab, font=font("mono", fit_size(lab, gw * 0.52, "mono", int(gw * k["lab"]))),
               fill=(255, 255, 255, k["lab_a"]))
    a = _num(e.o.get("from") or "0", "from"); b = _num(e.o.get("to"), "to")
    s = _fmt(b, a["v"] + (b["v"] - a["v"]) * g, done=g >= 1)
    f = font("uib", int(gw * k["num"])); d.text((gw - pad - f.getlength(s), pad * k["num_y"]), s, font=f, fill=(255, 255, 255, 255))
    x0, x1, y0, y1 = pad, gw - pad, gh - pad * k["y0"], gh * k["y1"]
    for j in range(1, 4):
        yy = y0 - (y0 - y1) * j / k["grid"]
        d.line([(x0, yy), (x1, yy)], fill=(255, 255, 255, 40), width=max(1, int(gw * 0.002)))
    n = k["n"]
    pts = [(x0 + (x1 - x0) * j / n, y0 - (y0 - y1) * ((j / n) ** k["exp"]) + math.sin(j / n * k["freq"]) * gh * k["amp"] * (1 - j / n))
           for j in range(int(n * g) + 1)]
    if len(pts) > 1:
        area = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        ImageDraw.Draw(area).polygon(pts + [(pts[-1][0], y0), (x0, y0)], fill=tuple(col) + (k["area"],)); lay.alpha_composite(area)
        lw = max(4, int(gw * k["lw"])); gl = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        ImageDraw.Draw(gl).line(pts, fill=tuple(col) + (255,), width=lw * 3, joint="curve")
        lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(lw * 2)))
        ImageDraw.Draw(lay).line(pts, fill=tuple(col) + (255,), width=lw, joint="curve")
        hx, hy = pts[-1]; r = lw * k["head"]
        ImageDraw.Draw(lay).ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 255, 255, 255), outline=tuple(col) + (255,),
                                    width=max(2, lw // 2))
    im.alpha_composite(lay)


CARD_K = dict(pad=0.07, lab=0.04, lab_a=190, lab_y=0.9, num=0.12, num_y=0.55, y0=0.9, y1=0.36, grid=3.4, n=60, exp=1.5, freq=13,
              amp=0.018, area=55, lw=0.011, head=1.9)
SCREEN_K = dict(pad=0.05, lab=0.026, lab_a=180, lab_y=0.8, num=0.085, num_y=0.45, y0=0.8, y1=0.3, grid=3.3, n=80, exp=1.7, freq=17,
                amp=0.02, area=60, lw=0.006, head=2.0)


def _highlight(w, h):
    """the glass card's top sheen (white fading out over the top 45 %), clipped to the rounded card"""
    a = (np.clip(1 - np.linspace(0, 1, h) * 2.2, 0, 1)[:, None] * np.ones(w) * 46).astype(np.uint8)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(h * 0.12), fill=255)
    im = Image.fromarray(np.dstack([np.full((h, w, 3), 255, np.uint8), np.minimum(a, np.asarray(m))]), "RGBA")
    return im


@effect("glass-graph", "a frosted glass card floats under your chin while a graph climbs and your number counts up",
        kind="graphic", value=3, caps="off", aspect="any", needs=("to",), dur=(1.5, 3.5),
        looks={"bento": None}, aliases=("graph",), check=_check_graph,
        params={"to": "REQUIRED: the member's REAL number the count lands on, as it should read (12.4K, 59%, $1,200)",
                "from": "where the count starts (default 0 = a count-up)",
                "text": "the small label over the graph, e.g. SUBSCRIBERS (the member's words; default none)",
                "color": "the graph colour (#hex, default the style's accent)",
                "look": "bento = the graph on a smoked-glass screen behind you + glass tiles in front (each tile only with its data)",
                "donut": "bento: a real percentage + label, \"29%::returning viewers\"",
                "kpi": "bento: a real number + label, \"672K::views\"",
                "bars": "bento: real values + label, \"197|140|124::top videos, K views\" (the first bar in the accent)"},
        demo={"text": "CREW FLIGHTS", "from": "1", "to": "13"})
def fx_glass_graph(c, e):
    if e.look == "bento":
        return _bento(c, e)
    q = ease_out(c.lt / 0.4); al = fade(c, e) * clamp(c.lt / 0.12)
    if al <= 0:
        return
    D = c.D; cw, ch = D * 0.74, D * 0.46; sc = 0.88 + 0.12 * q
    gw, gh = int(cw * sc), int(ch * sc)
    if _under(c, e, cw, ch) == "below":   # under the chin (fx.py), rising in; its top stays below the face guard
        cx, cy = _cx(c, cw), min(c.H - ch * 0.62, max(c.fy + c.fw * 2.7, c.fy + c.fw * GUARD_K + ch / 2))
    else:                                 # 16:9, no room under the chin: beside the head
        cx, cy = _beside(c, e, cw, ch)
    cy += (1 - q) * D * 0.08
    im = glass(c, gw, gh, gh * 0.12, cx, cy, amt=0.16, blur=max(10, int(D // 30)), dark=0.12)
    im.alpha_composite(cached(e, ("hi", gw, gh), lambda: _highlight(gw, gh)))
    g = ease_inout((c.lt - 0.25) / max(0.3, e.d * 0.72))
    _graph(im, c, e, g, rgb(e.o.get("color"), c.accent), CARD_K)
    place(c, shadowed(im, max(10, int(D // 70)), D // 90, 90), cx, cy, alpha=al, guard=True)   # FACE GUARD


def _donut(size, pct, col, label, value):
    S = int(size) * 2; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(S * 0.1); pad = int(S * 0.08)
    d.arc([pad, pad, S - pad, S - pad], 0, 360, fill=(255, 255, 255, 46), width=w)
    if pct > 0.002:
        d.arc([pad, pad, S - pad, S - pad], -90, -90 + 360 * pct, fill=tuple(col) + (255,), width=w)
    d.text((S / 2, S / 2 - S * 0.02), value, font=font("uib", S * 0.2), fill=(255, 255, 255, 255), anchor="mm")
    if label:
        lab = label.upper()
        d.text((S / 2, S / 2 + S * 0.15), lab, font=font("mono", fit_size(lab, S * 0.6, "mono", int(S * 0.065))),
               fill=(255, 255, 255, 170), anchor="mm")
    return im.resize((int(size), int(size)), Image.LANCZOS)


def _bento(c, e):
    W, H, D = c.W, c.H, c.D; al = fade(c, e) * clamp(c.lt / 0.12)
    if al <= 0:
        return
    col = rgb(e.o.get("color"), c.accent); peach = (255, 160, 122)
    q = ease_out(c.lt / 0.4)
    if W < H:                       # 9:16 (fx.py): a wide smoked-glass screen across the top, behind the head
        pw, ph = int(W * 0.9), int(H * 0.3); pcx, pcy = W / 2, H * 0.08 + ph / 2
    else:                           # 16:9: no headroom - the screen stands on the free side of the face
        sd = _side(c, e); pw, ph = int(D * 0.86), int(D * 0.5)
        pcx, pcy = _cx(c, pw, W / 2 + sd * W * 0.29), H * 0.36
    pcy += (1 - q) * H * 0.02
    pan = glass(c, pw, ph, D * 0.04, pcx, pcy, amt=0.06, dark=0.62, blur=max(10, int(D // 30)))
    _graph(pan, c, e, ease_inout((c.lt - 0.2) / max(0.3, e.d * 0.75)), col, SCREEN_K)
    place(c, pan, pcx, pcy, alpha=al * q, behind=True)                       # BEHIND the speaker

    def tile(i, cx, cy, tw, th, draw):
        k = pop(c, 0.15 + 0.12 * i, 0.4)
        if k <= 0:
            return
        t = glass(c, tw, th, D * 0.035, cx, cy, amt=0.08, dark=0.5, blur=max(10, int(D // 34)))
        draw(t, ImageDraw.Draw(t), tw, th)
        place(c, shadowed(t, max(8, int(D // 80)), D // 120, 90), cx, cy, 0.7 + 0.3 * k, 0, al * clamp(k * 2), guard=True)   # FACE GUARD

    tw = D * 0.25; gap = D * 0.02
    if W < H:
        ty = max(H * 0.5, c.fy + c.fw * 1.1); xl, xr = W * 0.15, W * 0.85
    else:                           # 16:9: the tiles stand on the other side of the face
        xc = W / 2 - _side(c, e) * W * 0.3; ty = H * 0.24; xl, xr = xc - tw / 2 - gap, xc + tw / 2 + gap
    i = 0
    if e.o.get("donut"):
        dv, dl = _pair(e.o["donut"]); pct = _num(dv, "donut")["v"] / 100

        def dr_donut(t, d, w, h):
            p = ease_out((c.lt - 0.35) / 0.8) * pct
            dn = _donut(w * 0.86, p, peach, dl, f"{round(p * 100)}%" if p < pct else dv)
            t.alpha_composite(dn, (int((w - dn.width) / 2), int((h - dn.height) / 2)))
        tile(i, xl, ty + tw * 0.5, int(tw), int(tw), dr_donut); i += 1
    if e.o.get("kpi"):
        kv, kl = _pair(e.o["kpi"]); kn = _num(kv, "kpi")

        def dr_kpi(t, d, w, h):
            p = ease_out((c.lt - 0.45) / 0.8)
            d.text((w * 0.1, h * 0.18), _fmt(kn, kn["v"] * p, done=p >= 1), font=font("uib", fit_size(kv, w * 0.8, "uib", int(h * 0.36))),
                   fill=(255, 255, 255, 255))
            if kl:
                d.text((w * 0.1, h * 0.7), kl.upper(), font=font("mono", fit_size(kl.upper(), w * 0.8, "mono", int(h * 0.1))),
                       fill=(255, 255, 255, 170))
        tile(i, xl, ty + tw + gap + tw * 0.28, int(tw), int(tw * 0.56), dr_kpi); i += 1
    if e.o.get("bars"):
        bv, bl = _bar_vals(e.o["bars"]); vals = [_num(v, "bars")["v"] for v in bv]; mx = max(max(vals), 1e-9)

        def dr_bars(t, d, w, h):
            if bl:
                d.text((w * 0.1, h * 0.06), bl.upper(), font=font("mono", fit_size(bl.upper(), w * 0.8, "mono", int(w * 0.055))),
                       fill=(255, 255, 255, 170))
            n = len(vals); bw = w * 0.8 / n; top, base = h * 0.2, h * 0.88
            for j, v in enumerate(vals):
                kk = ease_out((c.lt - 0.4 - 0.08 * j) / 0.5); hgt = (base - top) * max(0.0, v) / mx * kk; x = w * 0.1 + j * bw
                d.rounded_rectangle([x + bw * 0.14, base - hgt, x + bw * 0.86, base], int(bw * 0.18),
                                    fill=(tuple(col) + (255,)) if j == 0 else (255, 255, 255, 150))
                if kk > 0.6:
                    d.text((x + bw / 2, base - hgt - w * 0.02), bv[j], font=font("uib", fit_size(bv[j], bw * 0.95, "uib", int(w * 0.06))),
                           fill=(255, 255, 255, 230), anchor="md")
        tile(i, xr, ty + tw * 0.65, int(tw), int(tw * 1.3), dr_bars)


# ================================================================ 2. the-bill
@effect("the-bill", "your lines print out like a receipt, into the wall above your head",
        kind="graphic", value=2, caps="keep", aspect="any", needs=("text",), dur=(2.0, 4.0), aliases=("receipt",),
        params={"text": "REQUIRED: the receipt lines joined by | - the member's own words; the LAST line is the total "
                        "(\"TODAY|1x hook|1x story|TOTAL: 1 video\")"},
        demo={"text": "TODAY|1x crazy day|1x long day|CSA: back|TOTAL: feels good"})
def fx_the_bill(c, e):
    W, H, D = c.W, c.H, c.D; u = D / 1080
    lines = _list(e, "text", "receipt lines", 12)

    def build():
        pw = int(D * 0.5); lh = int(pw * 0.085); pad = int(pw * 0.08)
        im = Image.new("RGBA", (pw, pad * 2 + lh * (len(lines) + 1)), CREAM + (255,)); d = ImageDraw.Draw(im)
        f = font("mono", lines_fit(lines, pw - 2 * pad, "mono", lh * 0.62))
        step = max(8, int(lh * 0.3)); lw = max(2, int(lh / 22))
        for i, ln in enumerate(lines):
            last = i == len(lines) - 1
            y = pad + lh * i + (lh if last else 0)
            if last and len(lines) > 1:                                      # the dashed rule above the total
                for x in range(pad, pw - pad, step):
                    d.line([(x, y - lh * 0.45), (x + step // 2, y - lh * 0.45)], fill=INK + (140,), width=lw)
            d.text((pad, y), ln, font=f, fill=INK + (255,))
        return im
    rec = cached(e, "r", build)
    slot_y, sw = H * 0.075, D * 0.62

    def mode():                     # fx.py: centred above the head; 16:9 without the headroom: the free side of the face
        room = c.fy - c.fw * 1.3 - slot_y
        if W > H and room < rec.height * 0.75:
            return _cx(c, sw, W / 2 + _side(c, e) * W * 0.29), H * 0.85 - slot_y
        return W / 2, max(D * 0.074, room)
    cx, max_h = cached(e, "mode", mode)
    s = min(1.0, max_h / rec.height)
    L = int(rec.height * ease_inout(c.lt / (e.d * 0.75)))                    # prints over 75 % of the beat
    al = clamp((e.d - c.lt) / 0.25)
    if L > 2:
        z = max(6, int(rec.width / 36))
        jag = Image.new("RGBA", (rec.width, L + z), (0, 0, 0, 0)); jag.paste(rec.crop((0, 0, rec.width, L)), (0, 0))
        ImageDraw.Draw(jag).polygon([(x, L) for x in range(0, rec.width + 1, 2 * z)] + [(rec.width, L)] +
                                    [(x + z, L + z) for x in range(rec.width - 2 * z, -1, -2 * z)], fill=CREAM + (255,))
        paper = shadowed(jag, max(4, int(10 * u)), 6 * u, 90)
        if s < 1:
            paper = paper.resize((max(1, int(paper.width * s)), max(1, int(paper.height * s))), Image.BILINEAR)
        comp(c, paper, cx - paper.width / 2, slot_y - 10 * s * u, al, behind=True)          # BEHIND the speaker
    slot = cached(e, "slot", lambda: shadowed(rrect(sw, D * 0.053, D * 0.027, (30, 30, 34, 255), (90, 90, 96, 255), max(2, int(3 * u))),
                                              max(4, int(10 * u)), 6 * u, 140))
    place(c, slot, cx, slot_y, alpha=al * clamp(c.lt / 0.15), behind=True)


# ================================================================ 3. checklist
@effect("checklist", "a dark glass task list builds under your chin: each step spins, then ticks",
        kind="graphic", value=2, caps="off", aspect="any", needs=("text",), dur=(2.0, 4.0), times=("ticks",),
        params={"text": "REQUIRED: the steps joined by |, each \"step::small note\" (the note is optional) - the member's own words",
                "title": "the card's title (the member's words; default: the progress, \"1 of 3 done\")",
                "ticks": "when each step completes: spoken words or seconds, one per step (default: an equal share of the beat)",
                "color": "the spinner / tick colour (#hex, default the style's accent)"},
        demo={"text": "Say hi to Canada::home|A crazy, long day::today|CSA back::flag", "title": "Today"})
def fx_checklist(c, e):
    W, H, D = c.W, c.H, c.D; u = D / 1080; al = fade(c, e)
    rows = [(x.split("::") + [""])[:2] for x in _list(e, "text", "steps", 7)]
    n = len(rows); cw = D * 0.9; rh = 104 * u; hh = 120 * u; chh = hh + rh * n + 26 * u
    if _under(c, e, cw, chh) == "below":                                    # under the chin, below the face guard
        cx = _cx(c, cw); cy = min(max(c.fy + c.fw * GUARD_K, H * 0.42), H * 0.93 - chh) + chh / 2
    else:                                                                    # 16:9, no room under the chin: beside the head
        cx, cy = _beside(c, e, cw, chh)
    cy += (1 - ease_out(c.lt / 0.35)) * H * 0.12
    span = max(0.4, e.d - 0.55)
    done_at = _ticks(e, n, [0.3 + span * (i + 1) / n for i in range(n)])
    col = rgb(e.o.get("color"), c.accent); on_col = _ink_on(col) + (255,)
    g = glass(c, cw, chh, 40 * u, cx, cy, amt=0.78, tint=(14, 13, 16), blur=int(30 * u)); d = ImageDraw.Draw(g)
    nd = sum(c.lt >= t for t in done_at)
    # header icon: a neutral spinner while steps run, a filled tick when every step is done
    sx, sy, r0 = 44 * u, hh / 2, 18 * u
    if nd >= n:
        d.ellipse([sx - r0, sy - r0, sx + r0, sy + r0], fill=tuple(col) + (255,)); tick(d, sx - r0 * 0.5, sy - r0 * 0.45, r0, on_col, max(2, int(4 * u)))
    else:
        a0 = (c.lt * 400) % 360
        d.ellipse([sx - r0, sy - r0, sx + r0, sy + r0], outline=(255, 255, 255, 60), width=max(2, int(5 * u)))
        d.arc([sx - r0, sy - r0, sx + r0, sy + r0], a0, a0 + 110, fill=tuple(col) + (255,), width=max(2, int(5 * u)))
    title = str(e.o.get("title") or "").strip()
    prog = f"{nd} of {n}"
    if title:
        d.text((80 * u, hh / 2), title, font=font("uib", fit_size(title, cw - 260 * u, "uib", int(42 * u))), fill=(255, 255, 255, 255), anchor="lm")
        d.text((cw - 36 * u, hh / 2), prog, font=font("uim", 28 * u), fill=(170, 170, 176, 255), anchor="rm")
    else:
        d.text((80 * u, hh / 2), prog + " done", font=font("uib", 42 * u), fill=(255, 255, 255, 255), anchor="lm")
    d.line([(30 * u, hh), (cw - 30 * u, hh)], fill=(255, 255, 255, 30), width=max(1, int(2 * u)))
    fm = font("mono", 28 * u)
    meta_w = max([fm.getlength(m) for _, m in rows] + [0])
    ft = font("uib", lines_fit([t for t, _ in rows], cw - 140 * u - meta_w, "uib", 40 * u))
    for i, (txt, meta) in enumerate(rows):
        y = hh + 13 * u + rh * i + rh / 2; x = 56 * u; r_ = 24 * u
        start = done_at[i - 1] if i else min(0.3, done_at[0] - 0.2)
        if c.lt >= done_at[i]:
            q = ease_back((c.lt - done_at[i]) / 0.25); rr = r_ * (0.6 + 0.4 * q)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(col) + (255,)); tick(d, x - rr * 0.5, y - rr * 0.45, rr, on_col, max(2, int(5 * u)))
            fc, mc = (255, 255, 255, 255), tuple(col) + (255,)
        elif c.lt >= start:                                                  # running: a spinning arc
            a0 = (c.lt * 540) % 360
            d.ellipse([x - r_, y - r_, x + r_, y + r_], outline=(255, 255, 255, 50), width=max(2, int(5 * u)))
            d.arc([x - r_, y - r_, x + r_, y + r_], a0, a0 + 100, fill=tuple(col) + (255,), width=max(2, int(5 * u)))
            fc, mc = (255, 255, 255, 255), (170, 170, 176, 255)
        else:
            d.ellipse([x - r_, y - r_, x + r_, y + r_], outline=(255, 255, 255, 60), width=max(2, int(4 * u)))
            fc, mc = (255, 255, 255, 110), (170, 170, 176, 90)
        d.text((x + 48 * u, y), txt, font=ft, fill=fc, anchor="lm")
        if meta:
            d.text((cw - 36 * u, y), meta, font=fm, fill=mc, anchor="rm")
    place(c, shadowed(g, max(8, int(24 * u)), 12 * u, 120), cx, cy, 1, 0, al * clamp(c.lt / 0.12), guard=True)   # FACE GUARD


# ================================================================ 4. todo
@effect("todo", "a checklist card beside your head ticks off as you talk",
        kind="graphic", value=2, caps="keep", aspect="any", needs=("text",), dur=(2.0, 5.0), times=("ticks",),
        params={"text": "REQUIRED: the items joined by | (the member's own words)",
                "ticks": "when each item is ticked: spoken words or seconds, one per item (default: evenly spaced)",
                "title": "the card's title (default TO DO)", "color": "the tick colour (#hex, default the style's accent)"},
        demo={"text": "Say hi to Canada|Crazy, long day|Bring the flag back", "title": "Today"})
def fx_todo(c, e):
    W, H, D = c.W, c.H, c.D; u = D / 1080
    items = _list(e, "text", "items", 8); n = len(items)
    ticks = _ticks(e, n, [e.d * (i + 1) / (n + 1) for i in range(n)])
    cw = int(D * 0.5); lh = int(cw * 0.13); pad = int(cw * 0.07); bx = lh * 0.42; rad = max(3, int(6 * u))
    f = font("ui", lines_fit(items, cw - pad * 2 - bx * 1.5, "ui", lh * 0.4))
    col = rgb(e.o.get("color"), c.accent)
    title = str(e.o.get("title") or "TO DO").upper()

    def base():
        im = rrect(cw, pad * 2 + lh * (n + 1), cw * 0.07, (250, 248, 242, 235)); d = ImageDraw.Draw(im)
        d.text((pad, pad), title, font=font("ui", fit_size(title, cw * 0.6, "ui", int(lh * 0.42))), fill=(200, 140, 20, 255))
        for i, it in enumerate(items):
            y = pad + lh * (i + 1)
            d.rounded_rectangle([pad, y + lh * 0.12, pad + bx, y + lh * 0.12 + bx], rad, outline=(160, 160, 160, 255), width=max(2, int(3 * u)))
            d.text((pad + bx * 1.5, y + lh * 0.12 + bx / 2), it, font=f, fill=INK + (255,), anchor="lm")
        return im
    im = cached(e, "base", base).copy(); d = ImageDraw.Draw(im)
    done = sum(c.lt >= t for t in ticks)
    d.text((cw - pad, pad), f"{done} of {n}", font=font("ui", lh * 0.36), fill=(120, 120, 120, 255), anchor="ra")
    for i, it in enumerate(items):
        if c.lt < ticks[i]:
            continue
        y = pad + lh * (i + 1); by = y + lh * 0.12; ym = by + bx / 2
        k = ease_out((c.lt - ticks[i]) / 0.25)
        d.rounded_rectangle([pad, by, pad + bx, by + bx], rad, fill=tuple(col) + (255,))
        d.line([(pad + bx * .22, by + bx * .52), (pad + bx * .42, by + bx * .74), (pad + bx * .8, by + bx * .28)],
               fill=_ink_on(col) + (255,), width=max(2, int(4 * u)))
        d.line([(pad + bx * 1.5, ym), (pad + bx * 1.5 + f.getlength(it) * k, ym)], fill=INK + (255,), width=max(2, int(3 * u)))
    card = shadowed(im, max(6, int(14 * u)), 8 * u, 90)
    x = _cx(c, cw, c.fx + _side(c, e) * (c.fw * 0.8 + cw / 2), margin=0.05)      # beside the head, on its free side
    sc = min(1.0, H * 0.85 / card.height)
    y = max(card.height * sc / 2 + H * 0.04, c.fy - c.fw * 1.4)
    place(c, card, x, y, sc * (0.8 + 0.2 * ease_back(c.lt / 0.3)), 0, clamp(c.lt / 0.12) * clamp((e.d - c.lt) / 0.2), behind=True)


# ================================================================ 5. toggles
@effect("toggles", "a settings card flips its switches on, one line at a time",
        kind="graphic", value=2, caps=lambda o: "off" if o.get("pos") == "below" else "keep", aspect="any", needs=("text",),
        dur=(1.5, 3.0), times=("ticks",), aliases=("switches",),
        params={"text": "REQUIRED: the rows joined by | (the member's own words)",
                "ticks": "when each switch flips on: spoken words or seconds, one per row (default 0.45 s, then every 0.34 s)",
                "pos": "above (default: tucked behind your head, with a gentle push-in) | below (under the chin, in front)",
                "overlap": "above: how far your head overlaps the card's bottom edge (x the face width, default 0.08)",
                "zoom": "above: the gentle push-in (default 1.12, max 1.5)", "color": "the 'on' colour (#hex, default the style's accent)"},
        demo={"text": "Say hi to Canada|CSA back|Flag back"})
def fx_toggles(c, e):
    rows = _list(e, "text", "rows", 6); n = len(rows)
    above = e.o.get("pos", "above") != "below"
    if above:                                                                # camera FIRST: the head drops to 56 %
        face_cam(c, 1 + (min(1.5, max(1.0, e.num("zoom", 1.12))) - 1) * ease_out(c.lt / 0.5), 0.56)
    W, H, D = c.W, c.H, c.D
    cw = int(D * 0.72); rh = int(D * 0.125); ch = rh * n; r = int(D * 0.055)
    tw, th = int(D * 0.135), int(D * 0.08); tx = cw - int(D * 0.05) - tw

    def base():
        im = rrect(cw, ch, r, (255, 255, 255, 250)); d = ImageDraw.Draw(im)
        f = font("ui", lines_fit(rows, tx - D * 0.08, "ui", D * 0.05))
        for i, s in enumerate(rows):
            d.text((D * 0.05, i * rh + rh / 2), s, font=f, fill=(18, 18, 20, 255), anchor="lm")
            if i:
                d.line([(D * 0.05, i * rh), (cw, i * rh)], fill=(222, 222, 226, 255), width=max(2, int(D // 900)))
        blur = max(10, int(D // 60))
        return shadowed(im, blur, D // 90, 110), int(blur * 2 + D // 90)
    sh, pad = cached(e, "base", base)
    ts = _ticks(e, n, [0.45 + 0.34 * i for i in range(n)])
    im = sh.copy(); d = ImageDraw.Draw(im)
    off, on = np.float32((233, 233, 235)), np.float32(rgb(e.o.get("color"), c.accent))
    for i in range(n):
        k = ease_out((c.lt - ts[i]) / 0.2)
        x0, y0 = pad + tx, pad + i * rh + (rh - th) / 2
        d.rounded_rectangle([x0, y0, x0 + tw, y0 + th], th // 2, fill=tuple(int(v) for v in off * (1 - k) + on * k) + (255,))
        kr = th / 2 - D * 0.006; kx = x0 + th / 2 + (tw - th) * k; ky = y0 + th / 2
        d.ellipse([kx - kr, ky - kr + D * 0.002, kx + kr, ky + kr + D * 0.004], fill=(0, 0, 0, 40))
        d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=(255, 255, 255, 255))
    q = pop(c, 0.0, 0.38); al = fade(c, e) * clamp(c.lt / 0.1)
    cx = _cx(c, cw)
    if not above:
        if _under(c, e, cw, ch) == "below":
            x, y = cx, min(H - ch * 0.75, max(c.fy + c.fw * 2.5, c.fy + c.fw * GUARD_K + ch / 2))
        else:                                                                # 16:9, no room under the chin: beside the head
            x, y = _beside(c, e, cw, ch)
        place(c, im, x, y, 0.6 + 0.4 * q, 0, al, guard=True)                # FACE GUARD
        return
    # above you, tucked behind your head: your hair overlaps only the bottom edge
    cy = max(H * 0.08 + ch / 2, c.fy - c.fw * 0.95 + c.fw * e.num("overlap", 0.08) - ch / 2)
    place(c, im, cx, cy + (1 - q) * D * 0.04, 0.6 + 0.4 * q, 0, al, behind=True)


# ================================================================ 6. tier-list
TIERS = [("S", (255, 127, 127)), ("A", (255, 191, 127)), ("B", (255, 223, 127)), ("C", (191, 255, 127)), ("D", (127, 191, 255)),
         ("F", (191, 127, 255))]


@effect("tier-list", "a tier board drops in under your face and your item flies into S tier",
        kind="graphic", value=2, caps="off", aspect="any", needs=("item",), dur=(1.5, 3.5),
        params={"item": "REQUIRED: what flies into S tier (the member's words)",
                "title": "the question above your head (the member's words; default none)",
                "others": "what already sits on the board, rows B, C, D, F, joined by | (optional)",
                "color": "the item tile colour (#hex, default the style's accent)"},
        demo={"item": "CSA back", "title": "best part of the day?", "others": "the long day|the crazy day"})
def fx_tier_list(c, e):
    W, H, D = c.W, c.H, c.D; u = D / 1080; al = fade(c, e)
    item = str(e.o.get("item") or "").strip()
    if not item:
        raise Refuse("tier-list: needs item - what the member puts in S tier")
    title = str(e.o.get("title") or "").strip()
    if title:
        ttl = cached(e, "ttl", lambda: fit_text(title, W * 0.88, "serif", int(D * 0.11), fill=YELLOW, shadow=8))
        place(c, ttl, _cx(c, ttl.width), max(ttl.height * 0.6, c.fy - c.fw * 1.65), 0.9 + 0.1 * ease_out(c.lt / 0.3), 0,
              al * clamp(c.lt / 0.15), behind=True)                         # BEHIND the speaker
    cw = int(D * 0.66); rh = int(D * 0.082); pad = int(D * 0.015); chh = pad * 2 + rh * 6 + pad * 5
    others = [x.strip() for x in str(e.o.get("others") or "").split("|") if x.strip()]
    fill = dict(zip("BCDF", others))
    sb, sdy = max(6, int(18 * u)), int(10 * u); spad = int(sb * 2 + sdy)     # the board's shadow padding

    def board():
        im = rrect(cw, chh, D * 0.025, (22, 22, 26, 240)); d = ImageDraw.Draw(im)
        fo = font("uim", rh * 0.3)
        for i, (lab, tc) in enumerate(TIERS):
            y = pad + i * (rh + pad)
            d.rounded_rectangle([pad, y, pad + rh, y + rh], rh * 0.14, fill=tc + (255,))
            d.text((pad + rh / 2, y + rh / 2), lab, font=font("uib", rh * 0.5), fill=(20, 20, 22, 255), anchor="mm")
            d.rounded_rectangle([pad * 2 + rh, y, cw - pad, y + rh], rh * 0.14, fill=(40, 40, 46, 255))
            if lab in fill:
                s = fill[lab]; fs = fit_size(s, cw - pad * 5 - rh * 1.4, "uim", int(rh * 0.3)); fo = font("uim", fs)
                tw = fo.getlength(s) + rh * 0.4
                d.rounded_rectangle([pad * 3 + rh, y + rh * 0.15, pad * 3 + rh + tw, y + rh * 0.85], rh * 0.12, fill=(78, 78, 86, 255))
                d.text((pad * 3 + rh + rh * 0.2, y + rh / 2), s, font=fo, fill=(225, 225, 230, 255), anchor="lm")
        return shadowed(im, sb, sdy, 120)
    bd = cached(e, "bd", board)
    vw, vh = bd.width - 2 * spad, bd.height - 2 * spad                       # the board without its shadow padding

    def layout():
        # the S row (where the item lands) must clear the face guard: a face low in a 9:16 frame shrinks the board (down to
        # 0.62x) instead of pushing its top row into the guard, where it would vanish; 16:9 without the room: beside the head
        fit = (H * 0.97 - max(c.fy + c.fw * GUARD_K, H * 0.45)) / vh
        if W > H and fit < 0.85:
            return "side", min(1.0, H * 0.9 / vh), _side(c, e)
        return "below", clamp(fit, 0.62, 1.0), 1
    mode, sc, sd = cached(e, "lay", layout)
    k = ease_back(c.lt / 0.35)
    if mode == "below":
        top = min(H * 0.97 - vh * sc, max(c.fy + c.fw * GUARD_K, H * 0.45))
        bx, by = _cx(c, vw * sc), top + vh * sc / 2
    else:
        bx, by = _beside(c, e, vw * sc, vh * sc)
    by += (1 - k) * H * 0.15
    place(c, bd, bx, by, sc, 0, al * clamp(c.lt / 0.12), guard=True)         # FACE GUARD
    col = rgb(e.o.get("color"), c.accent)

    def mk_tile():
        fs = fit_size(item, cw - pad * 5 - rh * 1.6, "uib", int(rh * 0.36)); tx = text_img(item, fs, "uib", _ink_on(col))
        t = rrect(max(int(rh * 2.6), tx.width + int(rh * 0.2)), int(rh * 0.8), rh * 0.16, col + (255,))
        t.alpha_composite(tx, ((t.width - tx.width) // 2, (t.height - tx.height) // 2))
        return shadowed(t, max(4, int(8 * u)), 4 * u, 100), t.width
    tl, vis_w = cached(e, "tile", mk_tile)
    sx = clamp(bx + sd * vw * sc * 0.62, tl.width * 0.55, W - tl.width * 0.55); sy = c.fy + c.fw * 0.4   # flies in from the outside
    ex = bx + (spad + pad * 3 + rh + vis_w / 2 - bd.width / 2) * sc; ey = by + (spad + pad + rh / 2 - bd.height / 2) * sc
    q = ease_back((c.lt - 0.45) / 0.4)
    if c.lt > 0.4:
        place(c, tl, sx + (ex - sx) * q, sy + (ey - sy) * q, (1.25 - 0.25 * clamp(q)) * (1 + (sc - 1) * clamp(q)), 18 * (1 - clamp(q)), al,
              guard=True)


# ================================================================ 7. timeline
ROOM_RED = np.outer(np.float32([1.05, 0.3, 0.27]) * 0.85, np.float32([0.299, 0.587, 0.114]))   # rgb -> luma -> dark red
YOU_WARM = np.diag(np.float32([1.04, 0.86, 0.82]))


def _tc(t, fps):
    f = int(round(t * fps)); r = max(1, int(round(fps)))
    s = f // r
    return f"{s // 60:02d}:{s % 60:02d}:{f % r:02d}"


@effect("timeline", "a dark red film grade with an editing timeline, a REC timecode and a glowing playhead",
        kind="graphic", value=2, caps="off", aspect="any", dur=(2.0, 4.0), gap_full=True, face="grade", aliases=("edit-timeline",),
        params={"text": "the big title top-left (default: the beat's key spoken word, in caps)",
                "sub": "a small line under the title (the member's words; default none)",
                "tc": "the label before the timecode (default REC; the timecode is the video's real time)",
                "color": "the red (#hex, default #FF342C)"},
        demo={"text": "ARRIVAL", "sub": "a crazy, long day"})
def fx_timeline(c, e):
    W, H, D = c.W, c.H, c.D; k = ramp(c, e, 0.2, 0.15); al = fade(c, e)
    title = cached(e, "title", lambda: str(e.o["text"]).upper() if e.o.get("text") else e.text(upper=True))
    if k > 0:   # room = dark red film (luma x red), speaker = kept warm; mixed by the matte - two colour matrices (cv2: fast)
        A = ((1 - k) * np.eye(3) + k * ROOM_RED).astype(np.float32); Bm = (k * (YOU_WARM - ROOM_RED)).astype(np.float32)
        c.img = np.clip(cv2.transform(c.img, A) + cv2.transform(c.img, Bm) * light_matte(c)[..., None], 0, 1)   # choked: no rim
        vignette(c, 0.5 * k)
    red = rgb(e.o.get("color"), (255, 52, 44))
    sl = (1 - ease_out(c.lt / 0.35)) * D * 0.08; tb = clamp(c.lt / 0.15) * al
    rec = text_img(f"{e.o.get('tc') or 'REC'} {_tc(c.t, c.fps)}", D * 0.032, "mono", red)
    dot = Image.new("RGBA", (int(rec.height * 0.36),) * 2, (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse([0, 0, dot.width - 1, dot.width - 1], fill=red + (255,))
    x0, y0 = W * 0.065, H * 0.075 if H > W else H * 0.06
    comp(c, dot, x0 - sl, y0 + (rec.height - dot.height) / 2, tb * (1.0 if int(c.lt * 2.5) % 2 == 0 else 0.35), guard=True)
    comp(c, rec, x0 + dot.width * 1.4 - sl, y0, tb, guard=True)
    ti = cached(e, "ti", lambda: text_img(title, fit_size(title, W * 0.86, "uib", int(D * 0.13)), "uib", WHITE, shadow=10))
    comp(c, ti, x0 - D * 0.01 - sl, y0 + rec.height * 0.85, tb, guard=True)
    if e.o.get("sub"):
        su = cached(e, "su", lambda: text_img(str(e.o["sub"]), fit_size(str(e.o["sub"]), W * 0.86, "uim", int(D * 0.037)), "uim", red))
        comp(c, su, x0 - sl, y0 + rec.height * 0.85 + ti.height * 0.88, tb, guard=True)
    # the editing timeline across the bottom: 3 tracks light up as the playhead crosses them
    pw, phh = int(W * 0.9), int(D * 0.338)
    py = min(H * 0.755, H * 0.975 - phh) + (1 - ease_out((c.lt - 0.1) / 0.35)) * H * 0.3
    lay = rrect(pw, phh, D * 0.03, (14, 10, 10, 215), (255, 70, 60, 90), 2); d = ImageDraw.Draw(lay)
    fm = font("mono", D * 0.022)
    for j in range(4):
        d.text((pw * (0.05 + 0.3 * j), phh * 0.12), _tc(e.start + e.d * j / 3, c.fps)[:5], font=fm, fill=(170, 170, 175, 255), anchor="lm")
    clips = [(r, a, b) for r, segs in enumerate([[(0.04, 0.24), (0.26, 0.5), (0.53, 0.76), (0.79, 0.96)],
                                                 [(0.04, 0.3), (0.33, 0.45), (0.48, 0.7)], [(0.04, 0.55), (0.6, 0.96)]]) for a, b in segs]
    ph_x = pw * (0.04 + 0.92 * clamp(c.lt / (e.d * 0.95)))
    glow = Image.new("RGBA", (pw, phh), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for r, a, b in clips:
        ty = phh * (0.27 + 0.235 * r); on = pw * a < ph_x
        d.rounded_rectangle([pw * a, ty, pw * b, ty + phh * 0.17], phh * 0.04, fill=red + (255,) if on else (120, 30, 28, 255))
        if on:
            gd.rounded_rectangle([pw * a, ty, pw * b, ty + phh * 0.17], phh * 0.04, fill=red + (200,))
    d.line([(ph_x, phh * 0.2), (ph_x, phh * 0.97)], fill=(255, 255, 255, 255), width=max(3, int(D // 300)))
    gd.line([(ph_x, phh * 0.2), (ph_x, phh * 0.97)], fill=(255, 255, 255, 255), width=max(8, int(D // 100)))
    lay = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(4, int(D // 90)))), lay)
    comp(c, lay, (W - pw) / 2, py, al, guard=True)                           # FACE GUARD


# ================================================================ 8. tap
@effect("tap", "a Follow button pops up beside you and flips to Following",
        kind="graphic", value=1, caps="off", aspect="any", dur=(1.0, 2.5), times=("flip",), aliases=("follow-button",),
        params={"flip": "when it gets clicked: a spoken word or a second (default 45 % into the beat)",
                "text": "the two labels joined by | (default \"+ Follow|Following\"; e.g. \"Join|Joined\")",
                "x": "button centre x, 0-1 of the width (default beside the face)",
                "y": "button centre y, 0-1 of the height (default beside the chin)",
                "color": "the clicked colour (#hex, default dark grey - it starts in the style's accent)"},
        demo={})
def fx_tap(c, e):
    W, H, D = c.W, c.H, c.D; u = D / 1080
    try:
        fl = e.times("flip")
    except (TypeError, ValueError):
        raise Refuse("tap: flip must be a spoken word (the build resolves it) or a second")
    at = fl[0] if fl else e.d * 0.45
    labels = (str(e.o.get("text") or "+ Follow|Following").split("|") + ["", ""])[:2]
    if not labels[1]:
        labels[1] = labels[0]
    bw, bh = int(D * 0.3), int(D * 0.09)
    x = clamp(float(e.o["x"]) * W if e.o.get("x") not in (None, "") else c.fx + c.fw * 1.9, bw / 2 + D * 0.03, W - bw / 2 - D * 0.03)
    y = clamp(float(e.o["y"]) * H if e.o.get("y") not in (None, "") else c.fy + c.fw * 1.6, bh + D * 0.03, H - bh - D * 0.03)
    on = c.lt >= at
    col = rgb(e.o.get("color"), (44, 44, 50)) if on else tuple(c.accent)

    def btn(state):
        im = rrect(bw, bh, bh * 0.28, col + (255,)); d = ImageDraw.Draw(im); s = labels[1 if state else 0]
        d.text((bw / 2, bh / 2), s, font=font("ui", fit_size(s, bw * 0.84, "ui", int(bh * 0.4))), fill=_ink_on(col) + (255,), anchor="mm")
        return shadowed(im, max(6, int(12 * u)), 6 * u, 110)
    im = cached(e, ("btn", on), lambda: btn(on))
    sq = 1.0
    if on:
        q = (c.lt - at) / 0.3; sq = 1 - 0.12 * math.sin(math.pi * clamp(q)) if q < 1 else 1
    place(c, im, x, y, (0.6 + 0.4 * ease_back(c.lt / 0.3)) * sq, 0, clamp(c.lt / 0.1) * clamp((e.d - c.lt) / 0.2), guard=True)
    if on and c.lt - at < 0.4:                                               # the click ring
        q = (c.lt - at) / 0.4; r = int(bh * (0.3 + 0.9 * q)); ring = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([4, 4, 2 * r + 4, 2 * r + 4], outline=(255, 255, 255, int(220 * (1 - q))), width=max(2, int(5 * u)))
        place(c, ring, x, y, guard=True)


# ================================================================ 9. uninstall
@effect("uninstall", "a glitchy progress bar breaks the frame apart - place it right before a cut",
        kind="graphic", value=1, caps="off", aspect="any", dur=(1.5, 3.0), gap_full=True, face="rebuild", aliases=("glitch-bar",),
        params={"text": "the dialog line (default \"Uninstalling...\"; the member's words, e.g. \"Deleting old habits...\")",
                "color": "the progress bar colour (#hex, default the style's accent)"},
        demo={})
def fx_uninstall(c, e):
    W, H, D = c.W, c.H, c.D; k = D / 1080
    p = clamp(c.lt / e.d); g = p ** 1.6
    rnd = np.random.default_rng(int(round(c.t * c.fps)))                     # the same glitch on every render
    sh = int(g * D * 0.025)
    if sh:                                                                   # RGB split
        c.img = np.stack([np.roll(c.img[..., 0], sh, 1), c.img[..., 1], np.roll(c.img[..., 2], -sh, 1)], -1)
    for _ in range(int(2 + g * 10)):                                         # slice offsets
        y0 = int(rnd.uniform(0, H)); hh = int(rnd.uniform(8, 60) * k); off = int(rnd.uniform(-1, 1) * g * D * 0.08)
        c.img[y0:y0 + hh] = np.roll(c.img[y0:y0 + hh], off, 1)
    if p > 0.82:                                                             # pixelate + darken into the cut
        q = (p - 0.82) / 0.18; f = 1 + int(q * 40 * k)
        small = cv2.resize(c.img, (max(1, W // f), max(1, H // f)), interpolation=cv2.INTER_AREA)
        c.img = np.ascontiguousarray(cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST) * (1 - 0.6 * q))
    bw, bh = int(D * 0.7), int(D * 0.2)
    txt = str(e.o.get("text") or "Uninstalling...")
    col = rgb(e.o.get("color"), c.accent)
    im = rrect(bw, bh, 22 * k, (245, 245, 247, 240)); d = ImageDraw.Draw(im)
    d.text((bw * 0.06, bh * 0.28), txt, font=font("ui", fit_size(txt, bw * 0.88, "ui", int(bh * 0.18))), fill=INK + (255,), anchor="lm")
    d.rounded_rectangle([bw * 0.06, bh * 0.56, bw * 0.94, bh * 0.7], 8 * k, fill=(215, 215, 220, 255))
    d.rounded_rectangle([bw * 0.06, bh * 0.56, bw * 0.06 + bw * 0.88 * max(0.03, ease_inout(p)), bh * 0.7], 8 * k, fill=col + (255,))
    d.text((bw * 0.94, bh * 0.85), f"{int(ease_inout(p) * 100)}%", font=font("ui", bh * 0.13), fill=(110, 110, 110, 255), anchor="rm")
    sim = shadowed(im, max(6, int(16 * k)), 8 * k, 120)
    y = max(H * 0.16, bh * 0.62 + H * 0.03)
    x = W / 2
    if W > H and y + bh / 2 > c.fy - c.fw * 1.3:                             # 16:9: no room above the head - the free side
        x = _cx(c, bw, W / 2 + _side(c, e) * W * 0.29)
    place(c, sim, x, y, 0.8 + 0.2 * ease_back(c.lt / 0.3), 0, clamp(c.lt / 0.1), guard=True)


# ================================================================ 10. shortcut-rain
@effect("shortcut-rain", "keyboard keys rain down behind you",
        kind="graphic", value=1, caps="keep", aspect="any", dur=(1.5, 3.5), aliases=("keys", "key-rain"),
        params={"text": "the key labels joined by | (default ctrl|C|V|Z|esc|tab|shift|enter|alt|/)",
                "count": "how many keys fall (default 26 in 9:16, more across a 16:9 frame; max 60)"},
        demo={})
def fx_shortcut_rain(c, e):
    W, H, D = c.W, c.H, c.D
    keys = [x.strip() for x in str(e.o.get("text") or "ctrl|C|V|Z|esc|tab|shift|enter|alt|/").split("|") if x.strip()] or ["esc"]
    ks = int(D * 0.1)

    def cap(kl):
        fk = font("mono", ks * 0.36); w = max(ks, int(fk.getlength(kl) + ks * 0.5)); inset = max(2, ks // 27)
        im = rrect(w, ks, ks * 0.18, (190, 190, 198, 255)); top = rrect(w - 2 * inset, ks - 3.5 * inset, ks * 0.16, (246, 246, 248, 255))
        im.alpha_composite(top, (inset, max(1, int(inset * 0.75))))
        ImageDraw.Draw(im).text((w / 2, ks * 0.44), kl, font=fk, fill=INK + (255,), anchor="mm")
        return shadowed(im, max(4, int(ks / 13)), ks / 18, 100)
    caps = cached(e, "caps", lambda: [cap(kl) for kl in keys])
    n = int(min(60, e.num("count", round(26 * min(2.0, W / D)))))

    def parts():
        out = []
        for i in range(max(0, n)):
            out.append((random.Random(i).random(), random.Random(i + 99).random() * max(0.1, e.d - 0.8),
                        0.45 + 0.4 * random.Random(i + 7).random(), random.Random(i + 3).uniform(-25, 25),
                        random.Random(i + 5).uniform(-60, 60)))
        return out
    al = clamp((e.d - c.lt) / 0.2)
    for i, (x, t0, v, r0, w) in enumerate(cached(e, "p", parts)):
        if c.lt < t0:
            continue
        y = -ks + (c.lt - t0) * v * H
        if y - ks > H:
            continue
        place(c, caps[i % len(caps)], W * (0.04 + 0.92 * x), y, 0.75 + 0.35 * v, r0 + w * (c.lt - t0), al, behind=True)   # BEHIND


# (name, demo params) of every effect in this batch - tools/talkfx_selftest.py renders each on a synthetic frame (test values on a
# synthetic frame only; the demo= params above are what the NASA test clip shows)
SELFTEST = [
    ("glass-graph", {"text": "VIEWS", "from": "0", "to": "12.4K", "donut": "29%::returning", "kpi": "4.8K::likes",
                     "bars": "9|7|5|3::top videos"}),
    ("the-bill", {"text": "TODAY|1x hook|1x story|TOTAL: 1 video"}),
    ("checklist", {"text": "Hook::0-3 s|Story::beat 2|Payoff::end", "title": "Edit plan"}),
    ("todo", {"text": "Pick a niche|Post daily|Reply to comments"}),
    ("toggles", {"text": "One clip|No editing app|Done"}),
    ("toggles", {"text": "One clip|No editing app|Done", "pos": "below"}),
    ("tier-list", {"item": "B-roll", "title": "best way to edit?", "others": "templates|apps"}),
    ("timeline", {"text": "AUTO EDIT", "sub": "on the beat"}),
    ("tap", {}),
    ("uninstall", {"text": "Deleting old habits..."}),
    ("shortcut-rain", {}),
]
