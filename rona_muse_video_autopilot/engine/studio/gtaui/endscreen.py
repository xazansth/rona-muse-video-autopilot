# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components components/02-end-screen/shorts/index.html (https://github.com/echris6/gta-components, commit 81181fd,
MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: variant B only, rebuilt as our own
template with its two frames on the spots YouTube's own "1 video, 1 subscribe" end-screen template gives its elements, CSS and SVG
instead of their Three.js bezels, ring and extruded title, Python params, our fonts and the host style's accent, the outro's own
footage as the bed, the payoffs on their spoken words and the outro's own length (5-20 s) instead of a fixed 8 s.

GTA UI device (handoffs/2026-11-22-gta-components.md item 3 on the owner's PC): gta_ui_endscreen - the end screen of a long upload.
The video's last shot (the outro, 5-20 s) blurs and darkens; an empty VIDEO frame and an empty round SUBSCRIBE frame swing in exactly
where YouTube's "1 video, 1 subscribe" end-screen template puts its two elements, under a big call to action ("WATCH THIS NEXT", in
the video's language) with a painted arrow into the video frame; when the arrow lands the frame locks in (it snaps to the host
accent, a punch, two light bands round its bezel, a halo). YouTube draws the member's video and channel picture into the frames
itself (youtube-post step 12: that template, no element moved) - the frames stay empty: never a picture, a caption or a recap under
them, never their avatar.jpg. Long-form only: a Short has no end screen (no Shorts device).

ON SINCE ITS REBUILD (2026-11-26; switched off 2026-11-23 on the review's FIX FIRST - ENDSCREEN_ON below is the one switch). Its
four fixes: plan_gemini.end_screen places it AFTER finish's snap and split, on the video's last 6-20 s from a sentence start or the
silent outro (before, the snap put it under the last sentence - black, with plain footage after it - and the split cut its shot to
a piece too short to draw: the fast styles); no captions under it (ctx.caps_off, hf_build); no English words on a video in another
language (_lang_words: the language's own, else the frames and the arrow only); a style whose own rule is no end card never gets
it (plan_gemini.own_no_end: Glass Briefing - BORROW_FOR below -, Teal Dossier). ENDSCREEN_ON = False switches it off everywhere at
call time, no restart: no planner is offered it (PLANNER and EVERY stay gathered; studio/styles.py _gta_ui and plan_gemini.py
house_devices read off() at every call), plan_gemini.check_template drops it on every plan shot (plan_gemini.switched_off reads
the template's `off` mark - an old plan's too, the graphics merge's final pass included) and the template itself draws nothing -
each says OFF_WHY (tools/gta_ui_endscreen_selftest.py forces it off for that path).

THE SLOTS (YT below): measured 2026-11-22 on public watch pages - the player response's endscreen elements (left / top / width as
fractions of the player, aspectRatio): of 155 end screens on 112 channels, 12 channels' 1 video + 1 subscribe were the very same
numbers to 8 digits (the template, untouched); every other 1 video + 1 subscribe layout was one channel's own (moved by hand). Their
geometry checks out: the video's and the circle's centres level (0.6863 of the height), the same 0.0228 margin left and right. In a
1920 x 1080 frame: the video at x 43.8-663.6, y 566.9-915.5 (619.8 x 348.6); the circle centred on (1728.0, 741.2), radius 148.2.
To check them again: any public video whose end screen is that template, untouched - its ytInitialPlayerResponse "endscreen".

  gta_ui_endscreen(ctx, t0, dur, bg=None, line=None, accent_word=None, subscribe=None, video_word="", sub_word="")
  layout(line, subscribe) -> every box the device draws, in page px (the selftest checks nothing sits in the slots)
  demo(D)   its turn in motion_gtaui.demo()'s reel (the official pack's highway + skyline moment, slowed)
  BORROW_FOR   the GTA styles offered PLANNER: all but Glass Briefing, whose own rule is no end card (plan_gemini.own_no_end)
  ENDSCREEN_ON, off()   the switch (on; False = off everywhere, above) and why it is off (None while it is on; gta_ui_endscreen.off)
python tools/gta_ui_endscreen_selftest.py tests it (a real hf_build page too)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
from studio import gtaui as U
import math, os, re

W, H = 1920, 1080
# YouTube's "1 video, 1 subscribe" end-screen template, as the player response gives its elements (fractions of the player:
# left / top / width, and the element's width / height) - see the module docstring; never move them (the frames are drawn there)
YT_TEMPLATE = "1 video, 1 subscribe"
YT = {"video": (0.022807017, 0.52492213, 0.32280701, 1.7777778),
      "subscribe": (0.82280701, 0.54906541, 0.15438597, 1.0)}
MIN_S, MAX_S = 5.0, 20.0          # YouTube's end-screen window: at least 5 s, at most the last 20 s of the video
BEZ, RO, RI = 16, 18, 4           # the video frame's bezel: its width outside the slot, its outer / inner corner radius
RING = 20                         # the subscribe ring's band outside the circle
PILL_H, PILL_PAD = 64, 30
TITLE_TOP, TITLE_W = 92, 1600     # the call to action: its top, its widest line (px)
LEAD_PILL = 0.12                  # the pill's spring peaks on its word
ARROW_DRAW = 0.44                 # the arrow paints on in this long, landing on the payoff
# the call to action and the pill's word in the video's language when the planner gave none (studio/vlang.py's code; the pill
# says what YouTube's own button says there). A language with no row here (Italian, which studio/vlang.py tells; Japanese; one
# it has no words for) gets none of its own: the frames and the arrow only, said - never English words (_lang_words)
WORDS = {"en": ("WATCH THIS NEXT", "SUBSCRIBE"), "fr": ("À VOIR ENSUITE", "S'ABONNER"),
         "es": ("MIRA ESTO A CONTINUACIÓN", "SUSCRIBIRSE"), "de": ("ALS NÄCHSTES ANSEHEN", "ABONNIEREN"),
         "pt": ("ASSISTA A SEGUIR", "INSCREVER-SE"), "nl": ("BEKIJK DIT HIERNA", "ABONNEREN"), "ar": ("شاهد التالي", "اشتراك")}
EN_LINES = ("WATCH THIS NEXT", "KEEP WATCHING", "UP NEXT", "DON'T STOP HERE", "MORE LIKE THIS", "YOUR NEXT WATCH",
            "THE STORY CONTINUES", "WATCH THIS ONE NEXT")   # the English call to action, one per video (_vary_line)


def _vary_line(src, t0):
    """an English call to action for this video from EN_LINES: the same one at every build of the same video (seeded by its outro
    clip's name and start), another one on the next video"""
    import hashlib
    h = int(hashlib.sha1(f"{os.path.basename(str(src))}|{float(t0):.1f}".encode("utf-8")).hexdigest(), 16)
    return EN_LINES[h % len(EN_LINES)]


CHROME = ("#F7F9FC", "#CDD3DC", "#8C94A2", "#ECEFF4", "#6F7785", "#BCC3CE")    # the bezel's metal, top to bottom
WALL_CHROME = ("#DDE2E9", "#6C7482")                                           # the accent word's walls

# ---- THE SWITCH: ON since the rebuild (2026-11-26; OFF from 2026-11-23) - False switches it off everywhere at call time (OFF_WHY)
ENDSCREEN_ON = False   # (Muse autopilot, 2026-12-14: the user's call - one end screen on many channels is a template)
OFF_WHY = ("the end screen is switched off (studio/gtaui/endscreen.py ENDSCREEN_ON = False) - the shot keeps its own "
           "footage")

# its line for the GTA planners (PLANNER below: gathered always, offered only while ENDSCREEN_ON)
PLANNER_LINE = ('  {{"type":"gta_ui_endscreen","on_cut":true,"line":"<WATCH THIS NEXT, in the video\'s language>",'
                '"subscribe":"<SUBSCRIBE, in the video\'s language>"}} the end screen, on the video\'s LAST shot only (its closing '
                'line or outro: calm footage of the video, a drive, a skyline) - the plan check sets it on the video\'s last 5-20 s '
                'by itself, never cut: two empty frames exactly where YouTube\'s "1 video, 1 subscribe" end-screen template puts its '
                'elements; nothing else on that shot (no caption, no recap grid; the last gta_countdown_cta goes on a shot before '
                'it) - once a video, never in a Short')
# the same end screen for EVERY other style (the owner's yes, 2026-11-22: "in every style, not only GTA"): studio/motion_gtaui.py
# gathers EVERY, studio/plan_gemini.py style_notes adds it to the notes of every style that does not name it yet (the GTA styles
# have PLANNER above in their BORROWED DEVICES list). No words to fill: it draws them in the video's own language (WORDS), so a
# member style's planner never copies a placeholder (plan_gemini._shared drops a template holding one). Offered only while ENDSCREEN_ON
EVERY_LINE = ('  {{"type":"gta_ui_endscreen","on_cut":true}} the end screen, on the video\'s LAST shot only (its closing line or '
              'outro) - the plan check sets it on the video\'s last 5-20 s by itself, never cut: two empty frames exactly where '
              'YouTube\'s "1 video, 1 subscribe" end-screen template puts its elements, their words in the video\'s language by '
              'themselves; nothing else on that shot (no caption, no overlay) - once a video, never in a Short')
# gathered always - studio/motion_gtaui.py reads PLANNER / EVERY once, when it loads this module; offered only while ENDSCREEN_ON
# (studio/styles.py _gta_ui and plan_gemini.house_devices read off() at every call: flipping the switch needs no restart)
PLANNER = PLANNER_LINE
EVERY = EVERY_LINE
# the GTA styles offered PLANNER (studio/motion_gtaui.py _for: a plain list = every template of this module) - all but Glass
# Briefing (gta_briefing): its own notes say "The end: plain footage + a last caption, no end card" (plan_gemini.own_no_end;
# tools/gta_ui_selftest.py checks this list against it). EVERY skips every style with such a rule too (plan_gemini.style_notes)
BORROW_FOR = ("gamehype", "gta_countdown", "gta_atlas", "gta_guide", "gta_reveal", "gta_doc", "gta_recap")


def off():
    """why the end screen is not offered, placed or drawn now - None once ENDSCREEN_ON (gta_ui_endscreen.off: plan_gemini.switched_off
    reads it, so check_template drops it on every plan shot while it is off; studio/styles.py _gta_ui and plan_gemini.house_devices
    read it at every call, so no planner is offered it while it is off)"""
    return None if ENDSCREEN_ON else OFF_WHY

CSS = """
.gtu-endscreen-sh{position:absolute;inset:0;opacity:0;background:radial-gradient(85% 48% at 50% 14%,rgba(4,5,10,.62),rgba(4,5,10,0) 72%),
  radial-gradient(125% 100% at 50% 50%,rgba(0,0,0,0) 46%,rgba(0,0,0,.66) 100%),
  linear-gradient(180deg,rgba(0,0,0,.22),rgba(0,0,0,0) 32%,rgba(0,0,0,0) 68%,rgba(0,0,0,.34))}
.gtu-endscreen-st{position:absolute;inset:0;perspective:1700px;perspective-origin:960px 540px}
.gtu-endscreen-v,.gtu-endscreen-vp,.gtu-endscreen-c,.gtu-endscreen-cp,.gtu-endscreen-aw,.gtu-endscreen-ah{position:absolute;left:0;top:0;
  width:1920px;height:1080px}
.gtu-endscreen-svg{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}
.gtu-endscreen-vb{filter:drop-shadow(0 20px 26px rgba(0,0,0,.58))}
.gtu-endscreen-vh,.gtu-endscreen-ch{position:absolute;opacity:0}
.gtu-endscreen-vh{border-radius:22px}
.gtu-endscreen-ch{border-radius:50%}
.gtu-endscreen-vg{position:absolute;overflow:hidden;border-radius:4px;
  background:linear-gradient(162deg,rgba(255,255,255,.11) 0%,rgba(255,255,255,.03) 34%,rgba(255,255,255,0) 35%),
  radial-gradient(120% 95% at 28% 18%,rgba(30,36,50,.62),rgba(6,8,12,.78));
  box-shadow:inset 0 14px 26px rgba(0,0,0,.5),inset 0 -8px 18px rgba(0,0,0,.32)}
.gtu-endscreen-vs{position:absolute;top:-20%;left:0;width:46%;height:140%;
  background:linear-gradient(100deg,rgba(255,255,255,0) 0%,rgba(255,255,255,.14) 45%,rgba(255,255,255,.22) 50%,rgba(255,255,255,.14) 55%,rgba(255,255,255,0) 100%)}
.gtu-endscreen-cg{position:absolute;border-radius:50%;background:radial-gradient(110% 110% at 32% 24%,rgba(30,36,50,.6),rgba(6,8,12,.8));
  box-shadow:inset 0 12px 24px rgba(0,0,0,.5)}
.gtu-endscreen-cx{position:absolute;opacity:0}
.gtu-endscreen-b1,.gtu-endscreen-cm0,.gtu-endscreen-cm1{opacity:0}
.gtu-endscreen-cm0,.gtu-endscreen-cm1{filter:drop-shadow(0 0 7px __A__)}
.gtu-endscreen-aw{filter:drop-shadow(0 8px 9px rgba(0,0,0,.6))}
.gtu-endscreen-p{position:absolute;display:flex;align-items:center;justify-content:center;border-radius:32px;white-space:nowrap;
  font-family:'GTUH','GTUB',sans-serif;font-weight:800;line-height:1}
.gtu-endscreen-p i{position:absolute;left:11px;right:11px;top:4px;height:27px;border-radius:27px;
  background:linear-gradient(180deg,rgba(255,255,255,.4),rgba(255,255,255,0))}
.gtu-endscreen-p b{position:relative;font-weight:800;letter-spacing:.05em;margin-right:-.05em}
.gtu-endscreen-p[dir=rtl] b{letter-spacing:0;margin-right:0}
.gtu-endscreen-t{position:absolute;left:0;width:1920px;text-align:center;white-space:nowrap;font-family:'GTUH','GTUB',sans-serif;
  font-weight:900;line-height:.98;color:#fff;letter-spacing:.01em}
.gtu-endscreen-t[dir=rtl]{letter-spacing:0}
.gtu-endscreen-l{display:block;transform:skewX(-7deg)}
.gtu-endscreen-t[dir=rtl] .gtu-endscreen-l{transform:none}
.gtu-endscreen-w{display:inline-block;transform-origin:50% 62%}
.gtu-endscreen-w.hot{color:__A__}
.gtu-endscreen-bk{position:absolute;inset:0;background:#000;opacity:0}
"""


# ================================================================================================ geometry
def slots(w=W, h=H):
    """the two YouTube elements in page px: {"video": (x, y, w, h), "subscribe": (cx, cy, r)}"""
    vl, vt, vw, va = YT["video"]
    sl, st, sw, sa = YT["subscribe"]
    d = sw * w
    return {"video": (vl * w, vt * h, vw * w, vw * w / va), "subscribe": (sl * w + d / 2, st * h + d / sa / 2, d / 2)}


def _rr(x, y, w, h, r):
    """a rounded rectangle as an SVG path, clockwise from the top edge's left end"""
    r = max(0.0, min(r, w / 2, h / 2))
    return (f"M{x + r:.2f} {y:.2f}H{x + w - r:.2f}A{r:.2f} {r:.2f} 0 0 1 {x + w:.2f} {y + r:.2f}V{y + h - r:.2f}"
            f"A{r:.2f} {r:.2f} 0 0 1 {x + w - r:.2f} {y + h:.2f}H{x + r:.2f}A{r:.2f} {r:.2f} 0 0 1 {x:.2f} {y + h - r:.2f}"
            f"V{y + r:.2f}A{r:.2f} {r:.2f} 0 0 1 {x + r:.2f} {y:.2f}Z")


def _circle(cx, cy, r):
    return f"M{cx - r:.2f} {cy:.2f}A{r:.2f} {r:.2f} 0 1 0 {cx + r:.2f} {cy:.2f}A{r:.2f} {r:.2f} 0 1 0 {cx - r:.2f} {cy:.2f}Z"


def _bez(p, t):
    u = 1 - t
    return tuple(u * u * u * p[0][j] + 3 * u * u * t * p[1][j] + 3 * u * t * t * p[2][j] + t * t * t * p[3][j] for j in (0, 1))


def _bezd(p, t):
    u = 1 - t
    return tuple(3 * u * u * (p[1][j] - p[0][j]) + 6 * u * t * (p[2][j] - p[1][j]) + 3 * t * t * (p[3][j] - p[2][j]) for j in (0, 1))


def _smooth(a, b, x):
    k = max(0.0, min(1.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def _split(words, face, weight, ls):
    """two lines of about the same width (the call to action too long for one)"""
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        d = abs(U.text_w(a, 100, face, weight, ls) - U.text_w(b, 100, face, weight, ls))
        if best is None or d < best[0]:
            best = (d, [a, b])
    return best[1] if best else [" ".join(words)]


def layout(line, subscribe):
    """every box the device draws, in page px: {"video", "subscribe" (the slots), "circle", "bezel", "ring", "title": (x0, y0, x1,
    y1) | None, "lines", "fs", "rtl", "ls", "pill": box | None, "pill_fs", "pill_rtl", "arrow": [shaft polygon points], "head": [3
    points], "tip", "base", "back" (the head's concave back), "centre": [the arrow's centre line], "mid" (the bezel's middle line),
    "comet_s", "perim", "notes": [what it left out, and why]} - the template draws exactly these. A call to action or a pill word too
    long to fit even at its smallest size is left out (never drawn cut off)"""
    S = slots()
    vx, vy, vw, vh = S["video"]
    cx, cy, r = S["subscribe"]
    out = {"video": (vx, vy, vx + vw, vy + vh), "subscribe": (cx - r, cy - r, cx + r, cy + r), "circle": (cx, cy, r),
           "bezel": (vx - BEZ, vy - BEZ, vx + vw + BEZ, vy + vh + BEZ), "ring": (cx - r - RING, cy - r - RING, cx + r + RING, cy + r + RING),
           "notes": []}
    # the call to action: one line as big as fits (100-200 px), else two balanced lines (64-150 px)
    rtl = U.rtl(line)
    ls = 0.0 if rtl else 0.01
    lines, fs = [], 0
    if line:
        fs = U.fit(line, TITLE_W, 200, min_px=100, face=U.HUD, weight=900, ls=ls)
        lines = [line]
        if U.text_w(line, fs, U.HUD, 900, ls) > TITLE_W + 0.5:                   # (too long for one line at 100 px)
            if len(line.split()) > 1:
                lines = _split(line.split(), U.HUD, 900, ls)
                fs = min(U.fit(x, TITLE_W, 150, min_px=64, face=U.HUD, weight=900, ls=ls) for x in lines)
            else:
                fs = U.fit(line, TITLE_W, 200, min_px=64, face=U.HUD, weight=900, ls=ls)
        if max(U.text_w(x, fs, U.HUD, 900, ls) for x in lines) > TITLE_W + 0.5:
            out["notes"].append(f"its line {line[:40]!r} ({len(line)} letters) is too long to fit even in two lines at 64 px - left "
                                f"out (2-6 words)")
            lines, fs = [], 0
    if lines:
        tw = max(U.text_w(x, fs, U.HUD, 900, ls) for x in lines) + (0 if rtl else fs * 0.13)   # (+ the italic's slant)
        out["title"] = (960 - tw / 2, TITLE_TOP, 960 + tw / 2, TITLE_TOP + len(lines) * fs * 0.98)
    else:
        out["title"] = None
    out.update(lines=lines, fs=fs, rtl=rtl, ls=ls)
    # the pill under the ring (a badge on its lower band, never inside the circle)
    out["pill"] = None
    if subscribe:
        room = min(2 * (W - 22 - cx), 340.0)
        srtl = U.rtl(subscribe)
        pls = 0.0 if srtl else 0.05
        pfs = U.fit(subscribe, room - 2 * PILL_PAD, 42, min_px=22, face=U.HUD, weight=800, ls=pls)
        tw = U.text_w(subscribe, pfs, U.HUD, 800, pls)
        if tw > room - 2 * PILL_PAD + 0.5:
            out["notes"].append(f"its pill word {subscribe[:40]!r} is too long for the pill even at 22 px - left out (1-2 words)")
        else:
            pw = tw + 2 * PILL_PAD
            py = cy + r + RING - 17
            out["pill"] = (cx - pw / 2, py, cx + pw / 2, py + PILL_H)
            out.update(pill_fs=pfs, pill_rtl=srtl)
    # the painted arrow: from under the call to action into the video frame's right edge (its head points left)
    tb = out["title"]
    tip = (vx + vw + BEZ + 12, vy + 0.22 * vh)
    base = (tip[0] + 58, tip[1])
    if tb:
        sx = max(1000.0, min(1240.0, 960 + (tb[2] - tb[0]) * 0.12))
        p0 = (sx, tb[3] + 26)
    else:
        p0 = (1080.0, 330.0)
    p = [p0, (p0[0] + 40, p0[1] + 150), (base[0] + 150, base[1] - 6), base]
    n = 40
    left, right, centre = [], [], []
    for i in range(n + 1):
        t = i / n
        x, y = _bez(p, t)
        dx, dy = _bezd(p, t)
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        wdt = (9 + (32 - 9) * math.sin(min(1.0, t / 0.38) * math.pi / 2)) if t < 0.38 else 32 + (26 - 32) * _smooth(0.38, 1.0, t)
        left.append((x + nx * wdt / 2, y + ny * wdt / 2))
        right.append((x - nx * wdt / 2, y - ny * wdt / 2))
        centre.append((x, y))
    dx, dy = _bezd(p, 1.0)
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln                                   # (the way the head points)
    hb = (base[0] - ux * 8, base[1] - uy * 8)
    out["arrow"] = left + right[::-1]
    out["head"] = [(hb[0] - uy * 44, hb[1] + ux * 44), (base[0] + ux * 58, base[1] + uy * 58), (hb[0] + uy * 44, hb[1] - ux * 44)]
    out.update(tip=out["head"][1], base=base, centre=centre, back=(base[0] + ux * 10, base[1] + uy * 10))
    # where the arrow lands on the bezel's middle line (the light bands start there), and that line's length
    mx, my, mw, mh, mr = vx - BEZ / 2, vy - BEZ / 2, vw + BEZ, vh + BEZ, (RO + RI) / 2
    out["perim"] = 2 * (mw + mh) - 8 * mr + 2 * math.pi * mr
    out["comet_s"] = (mw - 2 * mr) + math.pi * mr / 2 + max(0.0, min(mh - 2 * mr, out["tip"][1] - (my + mr)))
    out["mid"] = (mx, my, mw, mh, mr)
    return out


# ================================================================================================ colours (the host accent's shades)
def _rgb(c):
    s = str(c or "").strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s)
    if m:
        h = m.group(1)
        h = "".join(ch * 2 for ch in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*[\d.]+\s*)?\)", s)
    if m:
        return tuple(max(0, min(255, int(v))) for v in m.groups())
    return None


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in rgb)


def _mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def _lum(rgb):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2])


def palette(accent):
    """the host accent's shades: {"a", "hi", "lo", "deep", "glow" (rgba), "soft" (rgba), "ink" (the pill's text colour)} - an
    accent that is no colour falls back to Game Hype's pink"""
    rgb = _rgb(accent) or (255, 46, 147)
    white, black = (255, 255, 255), (0, 0, 0)
    ink = "#FFFFFF" if 1.05 / (_lum(rgb) + 0.05) >= 2.4 else "#0B0D12"
    return {"a": _hex(rgb), "hi": _hex(_mix(rgb, white, 0.38)), "lo": _hex(_mix(rgb, black, 0.42)), "deep": _hex(_mix(rgb, black, 0.68)),
            "wall": _hex(_mix(rgb, black, 0.2)), "glow": "rgba(%d,%d,%d,.55)" % rgb, "soft": "rgba(%d,%d,%d,.2)" % rgb, "ink": ink}


def _extrude(fs, top, bottom):
    """an extruded look in CSS: a stack of text-shadows from `top` to `bottom` (the walls), then two soft drop shadows"""
    a, b = _rgb(top), _rgb(bottom)
    depth = max(4.0, fs * 0.055)
    parts = [f"{0.35 * depth * i / 7:.1f}px {depth * i / 7:.1f}px 0 {_hex(_mix(a, b, i / 7))}" for i in range(1, 8)]
    parts += [f"0 {depth + fs * 0.04:.0f}px {fs * 0.08:.0f}px rgba(0,0,0,.55)", f"0 {depth + fs * 0.09:.0f}px {fs * 0.2:.0f}px rgba(0,0,0,.32)"]
    return ",".join(parts)


# ================================================================================================ the template
def _say(t0, why):
    print(f"[gtaui] gta_ui_endscreen at {t0}: nothing drawn - {why}")


def _text(v):
    """a drawn text param -> its words on one line ("" = none); a list's items joined, a number written as it is (a dict is no
    text: none)"""
    if v is None or v is False or isinstance(v, dict):
        return ""
    if isinstance(v, (list, tuple)):
        v = " ".join(str(x) for x in v if x not in (None, False))
    return " ".join(str(v).split())


def _caps(s):
    return s.upper() if not U.rtl(s) else s


def _bare(s):
    """a text as it is compared with the English row: in capitals, no punctuation ("Watch this next!" = WATCH THIS NEXT)"""
    return " ".join(re.sub(r"[\W_]+", " ", str(s)).upper().split())


def _lang_words(line, subscribe, lang):
    """the call to action and the pill's word on a video in `lang` (studio/vlang.py's code; "" = not English, a language it has no
    words for) -> (line, pill word, [what it says]). None = the language's own (WORDS); a language with no row: none of its own,
    the frames and the arrow only (said once). On a video that is not English a planner's English row words (WATCH THIS NEXT /
    SUBSCRIBE, compared in capitals without punctuation) are left out for the row's own, or none (said); its own words are kept"""
    row = WORDS.get(str(lang or ""))
    got, eng, notes = [], [], []
    for k, (v, what) in enumerate(((line, "line"), (subscribe, "subscribe"))):
        w = _caps(_text(v))
        if v is not None and lang != "en" and w and _bare(w) == _bare(WORDS["en"][k]):
            eng.append(repr(w))
            if row:
                notes.append(f"its {what} {w!r} is English and this video is in {lang} - {row[k]!r} instead")
            v = None
        got.append(w if v is not None else row[k] if row else "")
    if not row and (line is None or subscribe is None or eng):
        notes.append(f"no words of its own in this video's language ({lang or 'not English, one studio/vlang.py has no words for'})"
                     + (f" - its English {' / '.join(eng)} left out" if eng else "")
                     + (": the frames and the arrow only" if not any(got) else f": no {'pill' if got[0] else 'call to action'}"))
    return got[0], got[1], notes


def _f(x):
    return f"{x:.3f}"


def gta_ui_endscreen(ctx, t0, dur, bg=None, line=None, accent_word=None, subscribe=None, video_word="", sub_word=""):
    """Ported from gta-components components/02-end-screen/shorts/index.html (https://github.com/echris6/gta-components, commit
    81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: variant B rebuilt in CSS
    and SVG on YouTube's own "1 video, 1 subscribe" spots, with Python params, our fonts, the host accent and the outro's own footage.

    The end screen on the video's LAST shot (its closing line or outro): its own footage (bg - hf_build passes it)
    blurs and darkens, an empty video frame and an empty round subscribe frame come in exactly where YouTube's "1 video, 1
    subscribe" template puts its elements (YT), the call to action lands word by word above them and a painted arrow draws into
    the video frame, which locks in where it lands; it holds to the end and goes to black in the last 0.45 s. On the cut, always
    (the planner line gives "on_cut": true); a "card" frame (no game tag on it); no captions under it (ctx.caps_off: hf_build
    draws none while it is on screen, nor Game Hype's one-word captions). Its length: the shot's (dur - 0.05, hf_build's
    convention) - under 5 s nothing is drawn (YouTube needs 5 s), over 20 s it takes the last 20 s.
      line         the call to action (None = "WATCH THIS NEXT" in the video's language, studio/vlang.py - none in a language
                   WORDS has no row for; "" = none)
      accent_word  the word(s) of the line drawn in the host accent (None = its last word; "" = none)
      subscribe    the pill's word under the round frame (None = "SUBSCRIBE" in the video's language - none in a language WORDS
                   has no row for; "" = no pill). On a video that is not English a planner's English line / pill word (WATCH
                   THIS NEXT / SUBSCRIBE) is left out for the language's own, or none (said); its own words in it are kept
      video_word   the spoken word the arrow lands on (the video frame's lock-in) - "" = the line's own words when the narrator
                   says them in the outro, else 1.7 s in
      sub_word     the spoken word the pill springs on - "" = the pill's own word when said, else 1.0 s in
    Never a picture inside the frames (YouTube draws the video and the channel picture there), never a chip (it is no game UI).
    Returns the template's element id, or None when it draws nothing (and says why). While ENDSCREEN_ON is False (forced off - the
    module docstring): it draws nothing and says so - an old plan that still holds it renders its shot's own footage."""
    from studio import gtakit as K
    why_off = off()
    if why_off:
        print(f"[gtaui] gta_ui_endscreen: nothing drawn - {why_off}")
        return None
    try:
        t0, dur = float(t0), float(dur)
        if not (math.isfinite(t0) and math.isfinite(dur)):
            raise ValueError
    except (TypeError, ValueError):
        _say(repr(t0), f"its start / length are no numbers ({t0!r}, {dur!r})")
        return None
    cut = t0 + dur - 0.05
    if cut - t0 < MIN_S - 0.02:
        _say(f"{t0:.2f} s", f"the outro is {max(0.0, cut - t0):.2f} s long and YouTube's end screen needs {MIN_S:g}-{MAX_S:g} s "
                            f"(make the last shot 5-20 s, or leave the end screen out)")
        return None
    src = str(bg) if isinstance(bg, (str, os.PathLike)) and str(bg).strip() else ""
    if not src or not os.path.isfile(src):
        _say(f"{t0:.2f} s", "it draws over the outro's own footage and this shot has none" + (f" ({src} is not a file)" if src else ""))
        return None
    n_el, n_js, n_co = len(ctx.els), len(ctx.js), len(ctx.__dict__.get("caps_off") or [])
    try:
        return _draw(ctx, t0, dur, src, line, accent_word, subscribe, video_word, sub_word)
    except Exception as e:                                     # noqa: BLE001 - hf_build catches only OSError / ValueError around a
        del ctx.els[n_el:]                                     # template: one end screen never stops a render part - what it drew is
        del ctx.js[n_js:]                                      # rolled back (no half card, no "card" frame left, no captions window
        del (ctx.__dict__.get("caps_off") or [])[n_co:]        # asked for) and said
        K.begin(ctx)
        _say(f"{t0:.2f} s", f"{type(e).__name__}: {str(e)[:160]}")
        return None


gta_ui_endscreen.off = off                                     # (plan_gemini.switched_off: a template switched off for now)


def _draw(ctx, t0, dur, src, line, accent_word, subscribe, video_word, sub_word):
    """gta_ui_endscreen's drawing, its values checked (t0 / dur numbers, the outro 5 s or more, src a file)"""
    from studio import gtakit as K, vlang as VL
    cut = t0 + dur - 0.05
    a = max(t0, cut - MAX_S)                                   # (a longer outro: the end screen is its last 20 s)
    e, end = cut, t0 + dur
    lang = VL.current()                                        # the video's language: the page's (hf_build sets it), else its
    if lang == "en":                                           # project's words.json - "" = not English, one studio/vlang.py has no
        lang = VL.video_lang(K.project(ctx))                   # words for (the page says "en" then); no words.json: "en" (the demo)
    txt, sub, lang_notes = _lang_words(line, subscribe, lang)
    if lang == "en" and _bare(_caps(txt)) == _bare(WORDS["en"][0]):   # (Muse autopilot, 2026-12-14: every video ended on the same
        txt = _vary_line(src, t0)                                       #  "WATCH THIS NEXT" - the English line is drawn from EN_LINES)
    L = layout(txt, sub)
    for n_ in lang_notes + L["notes"]:                         # (English words on a video in another language, no words of its own
        print(f"[gtaui] gta_ui_endscreen at {t0:.2f} s: {n_}") #  in it, a line / pill word too long to fit: left out, said)
    P = palette(getattr(ctx, "accent", None))
    K.frame(ctx, "card")                                       # a full-screen card: no game tag on this shot
    eid = ctx.uid("gtues")
    js = []
    # ---- the bed: the outro's own footage, racked out of focus and darkened, drifting
    rel = ctx.media(src)
    bid = f"{eid}b"
    if src.lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".mkv")):
        ctx.els.append(f'<video id="{bid}" class="clip full" data-start="{_f(a)}" data-duration="{_f(end - a)}" data-track-index="4" '
                       f'data-media-start="{0.3 + (a - t0):.3f}" data-volume="0" muted playsinline src="{rel}"></video>')
    else:
        ctx.els.append(f'<div id="{bid}w" class="clip" style="position:absolute;inset:0;overflow:hidden;background:#000" '
                       f'data-start="{_f(a)}" data-duration="{_f(end - a)}" data-track-index="4"><img id="{bid}" class="full" src="{rel}"/></div>')
    js.append(f'tl.fromTo("#{bid}",{{filter:"blur(0px) brightness(1) contrast(1) saturate(1)",scale:1.02}},'
              f'{{filter:"blur(9px) brightness(0.46) contrast(1.15) saturate(1.1)",scale:1.07,duration:0.7,ease:"power2.inOut"}},{_f(a)});')
    js.append(f'tl.fromTo("#{bid}",{{scale:1.07,x:0}},{{scale:1.12,x:-30,duration:{_f(max(0.1, end - a - 0.7))},ease:"none",'
              f'immediateRender:false}},{_f(a + 0.7)});')
    # ---- when the steps land: the payoffs on their spoken words (said in the outro), else the house pace
    vw_ = _text(video_word) or txt
    sw_ = _text(sub_word) or sub
    w_v = K.when(ctx, vw_, a, e - a) if vw_ else None
    w_s = K.when(ctx, sw_, a, e - a) if sw_ else None
    t_pay = min(max(w_v, a + 1.15), e - 2.2) if w_v is not None else a + 1.72
    t_pill = min(max(w_s - LEAD_PILL, a + 0.95), e - 1.2) if w_s is not None else a + 1.0
    # ---- the video frame (its bezel, the accent copy it snaps to, the light bands, the halo, the empty glass)
    S = slots()
    vx, vy, vw, vh = S["video"]
    cx, cy, r = S["subscribe"]
    vcx, vcy = vx + vw / 2, vy + vh / 2
    bez = _rr(vx - BEZ, vy - BEZ, vw + 2 * BEZ, vh + 2 * BEZ, RO) + _rr(vx, vy, vw, vh, RI)
    mx, my, mw, mh, mr = L["mid"]
    mid = _rr(mx, my, mw, mh, mr)
    per, s0, lc = L["perim"], L["comet_s"], 150.0
    stops = lambda cols: "".join(f'<stop offset="{k / (len(cols) - 1):.2f}" stop-color="{c}"/>' for k, c in enumerate(cols))
    video = (f'<div class="gtu-endscreen-v" style="transform-origin:{vcx:.1f}px {vcy:.1f}px">'
             f'<div class="gtu-endscreen-vp" style="transform-origin:{vcx:.1f}px {vcy:.1f}px">'
             f'<div class="gtu-endscreen-vh" style="left:{vx - BEZ:.2f}px;top:{vy - BEZ:.2f}px;width:{vw + 2 * BEZ:.2f}px;height:{vh + 2 * BEZ:.2f}px;'
             f'box-shadow:0 0 46px 10px {P["glow"]},0 0 110px 26px {P["soft"]}"></div>'
             f'<div class="gtu-endscreen-vg" style="left:{vx:.2f}px;top:{vy:.2f}px;width:{vw:.2f}px;height:{vh:.2f}px">'
             f'<i class="gtu-endscreen-vs"></i></div>'
             f'<svg class="gtu-endscreen-svg gtu-endscreen-vb" viewBox="0 0 {W} {H}">'
             f'<defs><linearGradient id="{eid}gc" x1="0" y1="0" x2="0" y2="1">{stops(CHROME)}</linearGradient>'
             f'<linearGradient id="{eid}ga" x1="0" y1="0" x2="0" y2="1">{stops((P["hi"], P["a"], P["lo"], P["a"]))}</linearGradient></defs>'
             f'<path class="gtu-endscreen-b0" d="{bez}" fill="url(#{eid}gc)" fill-rule="evenodd"/>'
             f'<path class="gtu-endscreen-b1" d="{bez}" fill="url(#{eid}ga)" fill-rule="evenodd"/>'
             f'<path d="{_rr(vx - 1, vy - 1, vw + 2, vh + 2, RI + 1)}" fill="none" stroke="rgba(0,0,0,.62)" stroke-width="2"/>'
             f'<path d="{_rr(vx - BEZ + 0.75, vy - BEZ + 0.75, vw + 2 * BEZ - 1.5, vh + 2 * BEZ - 1.5, RO - 0.75)}" fill="none" '
             f'stroke="rgba(255,255,255,.4)" stroke-width="1.5"/>'
             f'<path class="gtu-endscreen-cm0" d="{mid}" fill="none" stroke="#FFF7EC" stroke-width="5" stroke-linecap="round" '
             f'stroke-dasharray="{lc:.1f} {per - lc:.1f}" stroke-dashoffset="{-(s0 - lc / 2):.1f}"/>'
             f'<path class="gtu-endscreen-cm1" d="{mid}" fill="none" stroke="#FFF7EC" stroke-width="5" stroke-linecap="round" '
             f'stroke-dasharray="{lc:.1f} {per - lc:.1f}" stroke-dashoffset="{-(s0 - lc / 2):.1f}"/>'
             f'</svg></div></div>')
    # ---- the round subscribe frame (the ring in the accent, its keylines, the highlight that walks round it, a soft halo)
    ro_ = r + RING
    ring = _circle(cx, cy, ro_) + _circle(cx, cy, r)
    side = 2 * ro_
    arc = 2 * math.pi * (r + RING / 2)
    hl = (f'<div class="gtu-endscreen-cx" style="left:{cx - ro_:.2f}px;top:{cy - ro_:.2f}px;width:{side:.2f}px;height:{side:.2f}px">'
          f'<svg width="{side:.2f}" height="{side:.2f}" viewBox="0 0 {side:.2f} {side:.2f}">'
          f'<circle cx="{ro_:.2f}" cy="{ro_:.2f}" r="{r + RING / 2:.2f}" fill="none" stroke="rgba(255,255,255,.62)" '
          f'stroke-width="{RING - 7}" stroke-linecap="round" stroke-dasharray="{arc * 0.09:.1f} {arc * 0.91:.1f}"/></svg></div>')
    circle = (f'<div class="gtu-endscreen-c" style="transform-origin:{cx:.1f}px {cy:.1f}px">'
              f'<div class="gtu-endscreen-cp" style="transform-origin:{cx:.1f}px {cy:.1f}px">'
              f'<div class="gtu-endscreen-ch" style="left:{cx - ro_:.2f}px;top:{cy - ro_:.2f}px;width:{side:.2f}px;height:{side:.2f}px;'
              f'box-shadow:0 0 40px 8px {P["glow"]},0 0 96px 22px {P["soft"]}"></div>'
              f'<div class="gtu-endscreen-cg" style="left:{cx - r:.2f}px;top:{cy - r:.2f}px;width:{2 * r:.2f}px;height:{2 * r:.2f}px"></div>'
              f'<svg class="gtu-endscreen-svg gtu-endscreen-vb" viewBox="0 0 {W} {H}">'
              f'<defs><linearGradient id="{eid}gr" x1="0" y1="0" x2="0" y2="1">{stops((P["hi"], P["a"], P["lo"]))}</linearGradient></defs>'
              f'<path d="{ring}" fill="url(#{eid}gr)" fill-rule="evenodd"/>'
              f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 1:.2f}" fill="none" stroke="rgba(0,0,0,.6)" stroke-width="2"/>'
              f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{ro_ - 0.75:.2f}" fill="none" stroke="rgba(255,255,255,.38)" stroke-width="1.5"/>'
              f'</svg>{hl}</div></div>')
    # ---- the painted arrow: a tapered shaft revealed along its centre line, then its head pops on its base
    pts = lambda ps: "L".join(f"{x:.1f} {y:.1f}" for x, y in ps)
    cl = L["centre"] + [L["base"]]
    clen = sum(math.hypot(cl[i + 1][0] - cl[i][0], cl[i + 1][1] - cl[i][1]) for i in range(len(cl) - 1))
    hd = L["head"]
    head_d = (f"M{hd[0][0]:.1f} {hd[0][1]:.1f}L{hd[1][0]:.1f} {hd[1][1]:.1f}L{hd[2][0]:.1f} {hd[2][1]:.1f}"
              f"Q{L['back'][0]:.1f} {L['back'][1]:.1f} {hd[0][0]:.1f} {hd[0][1]:.1f}Z")
    arrow = (f'<div class="gtu-endscreen-aw"><svg class="gtu-endscreen-svg" viewBox="0 0 {W} {H}">'
             f'<defs><linearGradient id="{eid}gw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/>'
             f'<stop offset="1" stop-color="#E3E6EE"/></linearGradient>'
             f'<mask id="{eid}m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
             f'<path class="gtu-endscreen-am" d="M{pts(cl)}" fill="none" stroke="#fff" stroke-width="90" stroke-linecap="round" '
             f'stroke-dasharray="{clen:.1f} {clen + 400:.1f}" stroke-dashoffset="{clen + 60:.1f}"/></mask></defs>'
             f'<g mask="url(#{eid}m)"><path d="M{pts(L["arrow"])}Z" fill="{P["a"]}" stroke="{P["a"]}" stroke-width="12" stroke-linejoin="round"/>'
             f'<path d="M{pts(L["arrow"])}Z" fill="url(#{eid}gw)"/></g></svg>'
             f'<div class="gtu-endscreen-ah" style="transform-origin:{L["base"][0]:.1f}px {L["base"][1]:.1f}px">'
             f'<svg class="gtu-endscreen-svg" viewBox="0 0 {W} {H}">'
             f'<path d="{head_d}" fill="{P["a"]}" stroke="{P["a"]}" stroke-width="12" stroke-linejoin="round"/>'
             f'<path d="{head_d}" fill="url(#{eid}gw)"/></svg></div></div>')
    # ---- the pill (a badge on the ring's lower band) and the call to action
    pill = ""
    if L["pill"]:
        x0, y0, x1, _y1 = L["pill"]
        pdir = ' dir="rtl"' if L.get("pill_rtl") else ""
        pill = (f'<div class="gtu-endscreen-p" style="left:{x0:.1f}px;top:{y0:.1f}px;width:{x1 - x0:.1f}px;height:{PILL_H}px;'
                f'transform-origin:50% 50%;background:linear-gradient(180deg,{P["hi"]} 0%,{P["a"]} 46%,{P["lo"]} 100%);'
                f'box-shadow:inset 0 2px 0 rgba(255,255,255,.45),inset 0 -5px 9px rgba(0,0,0,.28),0 0 0 4px rgba(10,11,18,.92),'
                f'0 14px 26px rgba(0,0,0,.55)"{pdir}><i></i>'
                f'<b style="font-size:{L["pill_fs"]}px;color:{P["ink"]};text-shadow:0 2px 0 {P["deep"]}">{U.esc(sub)}</b></div>')
    title, words = "", []
    if L["lines"]:
        allw = [w for ln in L["lines"] for w in ln.split()]
        if accent_word is None:
            hot = {len(allw) - 1} if allw else set()
        else:
            want = {re.sub(r"\W+", "", x).lower() for x in _text(accent_word).split()} - {""}
            hot = {i for i, w in enumerate(allw) if re.sub(r"\W+", "", w).lower() in want}
            if want and not hot:
                print(f"[gtaui] gta_ui_endscreen at {t0:.2f} s: accent_word {_text(accent_word)!r} is not in its line - drawn in white")
        hot_css = ' style="text-shadow:' + _extrude(L["fs"], WALL_CHROME[0], WALL_CHROME[1]) + '"'   # (the accent word's chrome walls)
        k, rows = 0, []
        for ln in L["lines"]:
            spans = []
            for w in ln.split():
                spans.append(f'<span class="gtu-endscreen-w w{k}{" hot" if k in hot else ""}"{hot_css if k in hot else ""}>'
                             f'{U.esc(w)}</span>')
                words.append(k)
                k += 1
            rows.append(f'<span class="gtu-endscreen-l">{" ".join(spans)}</span>')
        tdir = ' dir="rtl"' if L["rtl"] else ""
        title = (f'<div class="gtu-endscreen-t" style="top:{TITLE_TOP}px;font-size:{L["fs"]}px;'
                 f'text-shadow:{_extrude(L["fs"], P["wall"], P["deep"])}"{tdir}>{"".join(rows)}</div>')
    ctx.clip(f'<div class="gtu-endscreen-sh"></div><div class="gtu-endscreen-st">{video}{circle}</div>{arrow}{pill}{title}'
             f'<div class="gtu-endscreen-bk"></div>', a, end - a, 14, cls="gtu-endscreen", eid=eid)
    ctx.__dict__.setdefault("caps_off", []).append((round(a, 3), round(end, 3)))   # no captions under it while it is on screen
    #   (from its cut; a shot over 20 s: its last 20 s - the narration before keeps its subtitles): hf_build reads ctx.caps_off (as
    #   for gta_ui_reply's big comment) - nor Game Hype's one-word captions. plan_gemini.finish puts its cut on a sentence start or
    #   the silent outro, so no caption group runs across it; past 20 s one that starts before its last 20 s may run on into them
    q = f"#{eid} .gtu-endscreen-"
    # ---- the entrance (from the cut)
    js.append(f'tl.fromTo("{q}sh",{{opacity:0}},{{opacity:1,duration:0.6,ease:"power2.out"}},{_f(a + 0.1)});')
    for i in words:
        js.append(f'tl.fromTo("{q}w.w{i}",{{opacity:0,scale:1.45,y:-30}},{{opacity:1,scale:1,y:0,duration:0.42,'
                  f'ease:"{"back.out(2.6)" if i == words[-1] else "back.out(2)"}"}},{_f(a + 0.22 + 0.085 * i)});')
    js.append(f'tl.fromTo("{q}v",{{opacity:0,x:-420,rotationY:38,scale:0.8}},{{opacity:1,x:0,rotationY:0,scale:1,duration:0.72,'
              f'ease:"expo.out"}},{_f(a + 0.36)});')
    js.append(f'tl.fromTo("{q}c",{{opacity:0,rotationY:-200,scale:0.55}},{{opacity:1,rotationY:0,scale:1,duration:0.8,'
              f'ease:"back.out(1.25)"}},{_f(a + 0.58)});')
    js.append(f'tl.fromTo("{q}ch",{{opacity:0}},{{opacity:0.5,duration:0.5,ease:"power2.out"}},{_f(a + 1.1)});')
    js.append(f'tl.fromTo("{q}cx",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power2.out"}},{_f(a + 1.3)});')
    spin = max(0.5, (e - 0.6) - (a + 1.3))
    js.append(f'tl.fromTo("{q}cx",{{rotation:0}},{{rotation:{360 * max(1, round(spin / 7.0))},duration:{_f(spin)},ease:"none"}},{_f(a + 1.3)});')
    if pill:
        js.append(f'tl.fromTo("#{eid} .gtu-endscreen-p",{{opacity:0,scale:0.3}},{{opacity:1,scale:1,duration:0.5,ease:"back.out(2.6)"}},'
                  f'{_f(t_pill)});')
    if w_s is not None and pill:                               # the ring answers its word: a punch + its halo flares
        tw = t_pill + LEAD_PILL
        js.append(f'tl.fromTo("{q}cp",{{scale:1}},{{scale:1.05,duration:0.08,ease:"power2.out"}},{_f(tw)});'
                  f'tl.fromTo("{q}cp",{{scale:1.05}},{{scale:1,duration:0.5,ease:"power3.out",immediateRender:false}},{_f(tw + 0.08)});'
                  f'tl.fromTo("{q}ch",{{opacity:0.5}},{{opacity:1,duration:0.08,ease:"none",immediateRender:false}},{_f(max(tw, a + 1.62))});'
                  f'tl.fromTo("{q}ch",{{opacity:1}},{{opacity:0.5,duration:0.6,ease:"power2.out",immediateRender:false}},'
                  f'{_f(max(tw, a + 1.62) + 0.08)});')
    # ---- the arrow paints on and lands: the video frame locks in (the accent snap on the hit frame, a punch, the bands, the halo)
    js.append(f'tl.fromTo("{q}am",{{strokeDashoffset:{clen + 60:.1f}}},{{strokeDashoffset:0,duration:{ARROW_DRAW},ease:"power2.inOut"}},'
              f'{_f(t_pay - ARROW_DRAW)});')
    js.append(f'tl.fromTo("{q}ah",{{scale:0}},{{scale:1,duration:0.24,ease:"back.out(3)"}},{_f(t_pay - 0.06)});')
    js.append(f'tl.set("{q}b1",{{opacity:1}},{_f(t_pay)});')
    js.append(f'tl.fromTo("{q}vp",{{scale:1}},{{scale:1.035,duration:0.07,ease:"power2.out"}},{_f(t_pay)});'
              f'tl.fromTo("{q}vp",{{scale:1.035}},{{scale:1,duration:0.5,ease:"power3.out",immediateRender:false}},{_f(t_pay + 0.07)});')
    js.append(f'tl.fromTo("{q}vh",{{opacity:0}},{{opacity:1,duration:0.07,ease:"none"}},{_f(t_pay)});'
              f'tl.fromTo("{q}vh",{{opacity:1}},{{opacity:0.55,duration:0.6,ease:"power2.out",immediateRender:false}},{_f(t_pay + 0.17)});')
    o0 = -(s0 - lc / 2)
    js.append(f'tl.set("{q}cm0,{q}cm1",{{opacity:1}},{_f(t_pay)});'
              f'tl.fromTo("{q}cm0",{{strokeDashoffset:{o0:.1f}}},{{strokeDashoffset:{o0 - per / 2:.1f},duration:0.55,ease:"power2.out"}},{_f(t_pay)});'
              f'tl.fromTo("{q}cm1",{{strokeDashoffset:{o0:.1f}}},{{strokeDashoffset:{o0 + per / 2:.1f},duration:0.55,ease:"power2.out"}},{_f(t_pay)});'
              f'tl.fromTo("{q}cm0,{q}cm1",{{opacity:1}},{{opacity:0,duration:0.2,ease:"power1.in",immediateRender:false}},{_f(t_pay + 0.38)});')
    js.append(f'tl.fromTo("{q}vs",{{xPercent:-160}},{{xPercent:260,duration:0.85,ease:"power2.inOut"}},{_f(t_pay + 0.25)});')
    tb_, half = t_pay + 0.8, 1.4                                # then the halo breathes while it holds
    n = int(max(0.0, (e - 0.9) - tb_) // half)
    if n >= 1:
        js.append(f'tl.fromTo("{q}vh",{{opacity:0.55}},{{opacity:0.85,duration:{half},ease:"sine.inOut",yoyo:true,repeat:{n - 1},'
                  f'immediateRender:false}},{_f(tb_)});')
    # ---- the end: the arrow retracts along its path, the picture goes to black (the video is over)
    js.append(f'tl.fromTo("{q}ah",{{scale:1}},{{scale:0,duration:0.1,ease:"power2.in",immediateRender:false}},{_f(e - 0.82)});'
              f'tl.fromTo("{q}am",{{strokeDashoffset:0}},{{strokeDashoffset:{clen + 60:.1f},duration:0.22,ease:"power2.in",'
              f'immediateRender:false}},{_f(e - 0.76)});')
    js.append(f'tl.fromTo("{q}bk",{{opacity:0}},{{opacity:1,duration:0.42,ease:"power2.in"}},{_f(e - 0.45)});')
    ctx.js.append(U.script("".join(js)))
    return eid


# ================================================================================================ its turn in the demo reel
def demo(D):
    """the end screen on the official pack's highway + skyline moment (Trailer 2, 34.6-38.4 s: traffic, towers, no people), slowed
    to a 6 s outro inside that moment; the narrator says the call to action and the pill's word so the payoffs land on them.
    No pack on this PC, or the end screen switched off (ENDSCREEN_ON): the turn is left out (said) and the reel goes on"""
    if off():
        print(f"[gtaui] gta_ui_endscreen: no demo turn - {off()}")
        return
    try:
        clip = D.clip("endscreen_outro", "trailer2", 34.65, 6.0, slow=1.7)   # (6.1 s at 1.7x slower = 3.59 s of source: ends 38.24 s,
    except SystemExit as e:                                                  #  inside the moment - no frame of the next shot)
        print(f"[gtaui] gta_ui_endscreen: no demo turn - {e}")
        return
    a = D.foot(clip, 6.0)
    D.say("watch this next and subscribe", a + 1.55, 0.36)
    D.call(gta_ui_endscreen, a, 6.05, bg=clip)
