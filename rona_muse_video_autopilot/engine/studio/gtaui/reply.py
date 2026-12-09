# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components shorts/41-comment-reply/index.html (https://github.com/echris6/gta-components, commit 81181fd, MIT,
Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: rebuilt as our own template + Shorts
device (route A) - ONE real comment the member gives (its public handle and its text, nothing else: no invented handle, comment,
likes, age or second comment), Python params instead of CONFIG, a 16:9 layout of our own, Inter and the host style's accent instead of
the sunset gradient, sizes, line breaks and the dock worked out in Python, the dock ON the answer's first word, the shot's own footage
under it, nothing of their motion kit.

gta_ui_reply - a REPLY-TO-A-COMMENT opener (2026-11-22, item 6 of handoffs/2026-11-22-gta-components.md on the owner's PC): a
viewer's comment pops in big over the dimmed, softly blurred opening shot ("you asked - here is the answer"), then ON the answer's
first word it docks out of the way and the footage clears - the video IS the reply. HAND PLANS ONLY (fn.hand_only: plan_gemini keeps
the automatic planner off it): it shows only a REAL comment the member gives from their own channel - the public @handle and the
text, copied as they are, never a planner's (or Claude's) words.
  kind "sticker"  (default) the light reply sticker: a white speech bubble with its tail - a round initial-letter avatar in the host
                  style's accent, "Reply to @handle", the comment in big heavy type; it pops out of its tail and docks with a
                  hand-placed tilt
  kind "card"     the dark comment card: smoked glass, a muted initial-letter avatar, the handle, the comment and a Reply pill - ON
                  the answer's first word the pill is tapped (a press and a flash), fills with the host style's accent and reads
                  "Video reply", and the card docks right after (the tap's result)
  where           16:9: gta_ui_reply(ctx, t0, dur, ...) - the comment big in the middle, then docked top-left (pos left / right /
                  center), held through the next plain shots (hold "auto", at most MAX_HOLD s on screen), the game tag moved off
                  the corner it docks in; 9:16: the Shorts device `reply` (short_reply below; SHORTS = its registry entry for
                  studio.shortstyles.DEVICES), the same anatomy at phone scale inside the Shorts safe zone (x 72-936), docked in
                  the hook zone at the top (y 290), the captions hidden while the comment is big
Every word it draws is the member's or a param the plan fills in the video's language (English defaults: "Reply to", "Reply",
"Video reply"); no RECREATION chip - a comment is not game UI (the chyron's rule). The avatar is the handle's first letter (no
picture, no channel art). Left out of the source on purpose: its comment stack (three invented viewer comments with likes and ages),
the like counts, the sunset gradient (the GTA VI logo's), their motion kit, their sample plates and fonts; the dimmed hold is one
backdrop-filter layer over the shot's own footage (Fast export bakes that window).
python tools/gta_ui_reply_selftest.py tests it (a real small page in 16:9 and 9:16 too)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, re, shutil, unicodedata

from studio import gtaui as U

SOURCES = "shorts/41-comment-reply/index.html"
KINDS = ("sticker", "card")
POS = ("left", "right", "center")
LABEL, REPLY, ANSWERED = "Reply to", "Reply", "Video reply"     # the English defaults of the words it draws (the plan gives them in
#                                                                 the video's language)
ACCENT = "#FF2E93"            # a Short's fallback accent (Game Hype's pink, motion_gtaui's fallback) - a 16:9 page paints __A__ itself
INK, PAPER = "#0B0B0E", "#FFFFFF"
MAX_HOLD = 8.0                # held: on screen at most this long from its start (docked over 1-2 more plain GTA shots of 2-3.5 s)
SHORT_DUR = 6.0               # a Short's reply without "dur" / "until" in shorts.json: on screen this long (the source runs 6.5 s)
MIN_BIG = 0.75                # the comment stays big at least this long before it docks
DOCK_LEN = 0.7                # the dock's move
TAP_LEAD = 0.4                # card: the dock comes this long after the pill's tap (the tap's result)
TAIL_ROOM = 1.1               # the dock starts at the latest this long before the end (docked a moment before it goes)
LEAD = 0.05                   # a step starts this long before its word
FEW = 1e-6

# geometry per canvas: "h" = 16:9 (1920 x 1080, hf_build pages), "v" = 9:16 (1080 x 1920, the Shorts engine) - output pixels.
#   s_* = the sticker: txt / min = the comment's size and its floor, maxw = the comment's widest line, minw / maxc = the bubble's
#         narrowest / widest, lab = the "Reply to @handle" line, av = the avatar, pad = (top, right, bottom, left), gap = avatar to
#         label, tgap = head to comment, r = corner radius, tail = (w, h, its distance from the bubble's side), lines = at most
#         this many lines, cy = the centre's height while big, dock / rot = its docked scale and tilt
#   c_* = the card: the same, + user = the handle line, agap = comment to the pill, pill = (height, label size, side padding),
#         rise = how far it rises in from
GEO = {
    "h": dict(W=1920, H=1080, x=96, y=64,
              s_txt=72, s_min=44, s_maxw=980, s_minw=520, s_maxc=1120, s_lab=28, s_av=54, s_pad=(30, 38, 36, 38), s_gap=14,
              s_tgap=14, s_r=30, s_tail=(40, 26, 52), s_lines=4, s_cy=486, s_dock=0.58, s_rot=-1.5,
              c_txt=58, c_min=36, c_maxw=940, c_minw=600, c_maxc=1180, c_user=30, c_av=70, c_pad=(28, 36, 30, 30), c_gap=24,
              c_tgap=8, c_agap=18, c_r=28, c_pill=(56, 28, 26), c_lines=5, c_cy=500, c_dock=0.56, c_rise=34),
    "v": dict(W=1080, H=1920, x=72, y=290,
              s_txt=92, s_min=58, s_maxw=768, s_minw=620, s_maxc=860, s_lab=34, s_av=64, s_pad=(38, 46, 44, 46), s_gap=18,
              s_tgap=18, s_r=36, s_tail=(46, 30, 66), s_lines=4, s_cy=855, s_dock=0.92, s_rot=-1.5,
              c_txt=52, c_min=36, c_maxw=700, c_minw=620, c_maxc=860, c_user=30, c_av=76, c_pad=(30, 36, 30, 32), c_gap=26,
              c_tgap=8, c_agap=16, c_r=28, c_pill=(60, 30, 26), c_lines=5, c_cy=840, c_dock=1.0, c_rise=46),
}

_SIZES = ("s_txt", "s_min", "s_minw", "s_lab", "s_av", "s_pad", "s_gap", "s_tgap", "s_r", "s_tail", "c_txt", "c_min", "c_minw", "c_user",
          "c_av", "c_pad", "c_gap", "c_tgap", "c_agap", "c_r", "c_pill", "c_rise")


def _scaled(g, k):
    """the canvas geometry at k x its type and spacing (a Short's smaller picture: the bars / window layouts - its widest lines stay
    bounded by the picture's own width), docked a little smaller too"""
    if k >= 1.0:
        return g
    out = dict(g)
    for key in _SIZES:
        v = g[key]
        out[key] = tuple(int(round(x * k)) for x in v) if isinstance(v, tuple) else int(round(v * k))
    out["s_dock"], out["c_dock"] = round(g["s_dock"] * 0.8, 3), round(g["c_dock"] * 0.8, 3)
    return out


# its own classes (prefix gtu-reply-), __A__ = the host style's accent; motion_gtaui puts them in the shared sheet (16:9), the Shorts
# device writes them on its page itself (short_reply). Its sizes are border-box whatever the page's reset (motion_gtaui.demo's page
# has none: _motion_css skips motion.CSS's reset). The bubble / the card take their content's own width (clamped), centred in a
# wrapper of Python's width (.gtu-reply-stk / .gtu-reply-cw) that carries every move: a line in a script Inter lacks (Arabic: the
# browser's fallback font, narrower than the kit's estimate) leaves no empty band, and the timeline stays literal
CSS = """
.gtu-reply,.gtu-reply *{box-sizing:border-box}
.gtu-reply-scrim{position:absolute;opacity:0;background:rgba(6,7,12,.4);backdrop-filter:blur(9px) saturate(1.08);
  -webkit-backdrop-filter:blur(9px) saturate(1.08)}
.gtu-reply-stk,.gtu-reply-cw{position:absolute;opacity:0;display:flex;justify-content:center;align-items:flex-start}
.gtu-reply-stk{filter:drop-shadow(0 1px 1px rgba(0,0,0,.22)) drop-shadow(0 22px 32px rgba(0,0,0,.4))}
.gtu-reply-bub{position:relative;flex:none;width:max-content;background:#FFFFFF}
.gtu-reply-tail{position:absolute;display:block;overflow:visible}
.gtu-reply-tail path{fill:#FFFFFF}
.gtu-reply-head{display:flex;align-items:center}
.gtu-reply-av{flex:none;display:flex;align-items:center;justify-content:center;border-radius:50%;font-family:'GTUB',sans-serif;
  font-weight:800;line-height:1;letter-spacing:-.02em}
.gtu-reply-av.a{background:__A__;box-shadow:inset 0 0 0 1px rgba(255,255,255,.25)}
.gtu-reply-lab{font-family:'GTUB',sans-serif;font-weight:600;line-height:1.15;color:#55555F;letter-spacing:-.01em;white-space:nowrap}
.gtu-reply-lab b{font-weight:700;color:#0B0B0E}
.gtu-reply-txt{font-family:'GTUB',sans-serif;font-weight:800;color:#0B0B0E;letter-spacing:-.035em}
.gtu-reply-ln{display:block;white-space:nowrap}
.gtu-reply-card{position:relative;flex:none;width:max-content;display:flex;align-items:flex-start;background:rgba(16,16,22,.84);
  backdrop-filter:blur(20px) saturate(1.4);-webkit-backdrop-filter:blur(20px) saturate(1.4);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.22),inset 0 1px 0 rgba(255,255,255,.1),0 1px 2px rgba(0,0,0,.3),0 26px 60px -22px rgba(0,0,0,.65)}
.gtu-reply-body{flex:1;min-width:0}
.gtu-reply-user{font-family:'GTUB',sans-serif;font-weight:600;line-height:1.2;color:rgba(255,255,255,.92);white-space:nowrap}
.gtu-reply-ctx{font-family:'GTUB',sans-serif;font-weight:700;color:#FFFFFF;letter-spacing:-.025em}
.gtu-reply-act{display:flex;align-items:center}
.gtu-reply-pill{position:relative;display:flex;align-items:center;border-radius:999px;background:rgba(255,255,255,.1);
  color:rgba(255,255,255,.86);font-family:'GTUB',sans-serif;font-weight:600;line-height:1}
.gtu-reply-fill,.gtu-reply-flash{position:absolute;inset:0;border-radius:inherit;opacity:0}
.gtu-reply-fill{background:__A__;box-shadow:inset 0 0 0 1px rgba(255,255,255,.18)}
.gtu-reply-flash{background:rgba(255,255,255,.25)}
.gtu-reply-pt{position:relative;display:grid;overflow:visible}
.gtu-reply-pt>span{grid-area:1/1;display:flex;align-items:center;white-space:nowrap}
.gtu-reply-pb{opacity:0;font-weight:800;letter-spacing:-.01em}
.gtu-reply-pb svg{display:block;flex:none;overflow:visible}
.gtu-reply-pb polygon{fill:currentColor}
.gtu-reply-txt[dir=rtl],.gtu-reply-ctx[dir=rtl],.gtu-reply-lab[dir=rtl],.gtu-reply-pb[dir=rtl]{letter-spacing:0}
"""
FACES = []                    # (the shared faces are enough: Inter = 'GTUB')
_SHORT_FILES = ((U.BODY, "100 900"),)                               # the files a Short's page needs (short_reply copies them)


def _k():
    """studio/gtakit.py: the hold, the word times and the game-tag frame every GTA device shares"""
    from studio import gtakit as K
    return K


# ================================================================================================ the plan's values
_KEEP = "\t\n\r" + chr(0x200D) + chr(0x200C)   # (tabs / line ends become spaces; the zero-width joiners stay: emoji, Persian)


def _txt(v, n=120):
    """a text param as clean one-line text (None / a bool / a list / a dict = no text; control characters out)"""
    if v is None or isinstance(v, (bool, list, tuple, dict, set)):
        return ""
    s = "".join(c for c in str(v) if unicodedata.category(c)[0] != "C" or c in _KEEP)
    return re.sub(r"\s+", " ", s).strip()[:n]


def _handle(v):
    """the commenter's public handle as the comment shows it: "@name" ("name" alone gets its @ - a handle never has a space); an
    older comment's channel name with spaces stays as written"""
    h = _txt(v, 64)
    if h and not re.search(r"\s", h) and not h.startswith("@"):
        h = "@" + h
    return h if h not in ("@", "") else ""


def _initial(handle):
    """the avatar's letter: the handle's first letter or digit (any alphabet), upper case - "" when it has none"""
    for c in str(handle or "").lstrip("@"):
        if c.isalnum():
            return c.upper()
    return ""


def _spec(who, handle="", text="", kind="sticker", label=LABEL, reply=REPLY, answered=ANSWERED, answer="", pos="left"):
    """the call's values checked -> the spec dict, or None (nothing to draw - said why). A bad optional value falls back and says so"""
    say = lambda m: print(f"[{who}] {m}")                                       # noqa: E731
    hd, tx = _handle(handle), _txt(text, 400)
    if not hd or not tx:
        miss = " and ".join(x for x, v in (("no handle", hd), ("no text", tx)) if not v)
        say(f"{miss} (the REAL comment the member gives from their own channel: its public @handle and its text, word for word - "
            f"never invented): nothing drawn")
        return None
    kd = _txt(kind, 20).lower() or "sticker"
    kd = {"bubble": "sticker", "light": "sticker", "white": "sticker", "reply": "sticker", "dark": "card", "glass": "card",
          "comment": "card", "stack": "card"}.get(kd, kd)
    if kd not in KINDS:
        say(f"kind {_txt(kind, 20)!r} unknown (sticker | card): sticker")
        kd = "sticker"
    p = _txt(pos, 20).lower().replace("_", "-").replace(" ", "-")
    p = {"": "left", "l": "left", "tl": "left", "top-left": "left", "topleft": "left", "r": "right", "tr": "right", "top-right": "right",
         "topright": "right", "c": "center", "centre": "center", "top": "center", "middle": "center", "top-center": "center",
         "top-centre": "center", "tc": "center"}.get(p, p)
    if p not in POS:
        say(f"pos {_txt(pos, 20)!r} unknown (left | right | center): left")
        p = "left"
    lab = LABEL if label is None else _txt(label, 30)
    rp = REPLY if reply is None else _txt(reply, 24)
    an = ANSWERED if answered is None else _txt(answered, 30)
    if len(str(text or "")) > 400:
        say("the comment is longer than 400 letters: cut there - give the part the video answers")
    return {"handle": hd, "text": tx, "kind": kd, "label": lab, "reply": rp, "answered": an, "answer": _txt(answer, 40), "pos": p,
            "initial": _initial(hd), "rtl": U.rtl(tx)}


# ================================================================================================ sizes (Python, never the page)
def _w(text, px, weight=800, ls=0.0):
    """a line's width in Inter (U.text_w: Chrome's way) + the wide letters' extra: a CJK letter is about 1 em and an emoji about
    1.2 em in the fallback font, where the kit counts 0.6 em for a letter Inter does not have"""
    t = str(text or "")
    extra = 0.0
    for c in t:
        if unicodedata.east_asian_width(c) in ("W", "F"):
            extra += (1.2 if unicodedata.category(c) == "So" else 1.0) - U.MISSING_EM
    return U.text_w(t, px, U.BODY, weight, ls) + extra * float(px)


NBSP = "\u00a0"
_CLOSE = re.compile(r"[?!:;»›%‰…)\]}”’.,]+")              # a mark that ends what comes before it (French: "vraiment ?")
_OPEN = re.compile(r"[«‹¿¡(\[{“‘]+")                      # ... and one that opens what comes after it ("« Ça")


def _tokens(text, px, maxw, weight, ls):
    """the comment's words - a mark that stands alone after a space ("?" / "!" / ":" / ";" / "»" in French, "%") glued to the word
    before it with a no-break space, an opening "«" / "¿" to the word after it (2026-11-23 review: a French comment wrapped as
    'Ça marche vraiment / ? J'ai essayé' - never a line that starts with its mark); a word wider than the line (a CJK line has no
    spaces, a long link) cut into pieces that fit"""
    words = []
    for wd in str(text).split():
        if words and (_CLOSE.fullmatch(wd) or _OPEN.fullmatch(words[-1])):
            words[-1] += NBSP + wd
        else:
            words.append(wd)
    out = []
    for wd in words:
        if _w(wd, px, weight, ls) <= maxw:
            out.append(wd)
            continue
        cur = ""
        for c in wd:
            if cur and _w(cur + c, px, weight, ls) > maxw:
                out.append(cur)
                cur = c
            else:
                cur += c
        if cur:
            out.append(cur)
    return out


def _wrap(toks, px, maxw, weight, ls):
    """the words wrapped greedily into lines no wider than maxw at px"""
    lines, cur = [], []
    for t in toks:
        if cur and _w(" ".join(cur + [t]), px, weight, ls) > maxw:
            lines.append(cur)
            cur = [t]
        else:
            cur.append(t)
    if cur:
        lines.append(cur)
    return [" ".join(x) for x in lines]


def _balance(toks, px, maxw, n, weight, ls):
    """the same number of lines, as even as they go (the narrowest width that still wraps into n lines - no orphan word)"""
    lines = _wrap(toks, px, maxw, weight, ls)
    if n <= 1 or len(lines) != n:
        return lines
    lo, hi = maxw * 0.45, maxw
    for _ in range(14):
        mid = (lo + hi) / 2
        if len(_wrap(toks, px, mid, weight, ls)) <= n:
            hi = mid
        else:
            lo = mid
    return _wrap(toks, px, hi, weight, ls)


def _fit_text(text, px0, px_min, maxw, most, weight, ls):
    """(px, lines, cut): the biggest size (2 px steps) at which the comment takes at most `most` lines no wider than maxw, its lines
    balanced; longer at px_min: cut after `most` lines with an ellipsis (cut True - said, the member gives the part the video answers)"""
    px = float(px0)
    while px >= px_min - FEW:
        toks = _tokens(text, px, maxw, weight, ls)
        lines = _wrap(toks, px, maxw, weight, ls)
        if len(lines) <= most:
            return int(px), _balance(toks, px, maxw, len(lines), weight, ls), False
        px -= 2
    toks = _tokens(text, px_min, maxw, weight, ls)
    lines = _wrap(toks, px_min, maxw, weight, ls)[:most]
    words = lines[-1].split(" ")                          # (its tokens: a glued mark's no-break space stays inside its word)
    while words and _w(" ".join(words) + "…", px_min, weight, ls) > maxw:
        words.pop()
    lines[-1] = (" ".join(words) if words else lines[-1][:max(1, len(lines[-1]) - 2)]) + "…"
    return int(px_min), lines, True


def _shrink(width, px, room, floor=0.6):
    """a one-line label's size so it fits `room` (never under floor x px)"""
    if width <= room or width <= 0:
        return px
    return max(round(px * floor), math.floor(px * room / width))


def _rgb(c):
    """'#RGB' / '#RRGGBB' / 'rgb(a)(r, g, b ...)' -> (r, g, b) 0-255, None when it is not one"""
    s = str(c or "").strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s)
    if m:
        h = m.group(1)
        h = "".join(x * 2 for x in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*[\d.]+\s*)?\)", s)
    return tuple(min(255, int(m.group(i))) for i in (1, 2, 3)) if m else None


def _lum(rgb):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def on_colour(accent):
    """the type colour on a fill of the accent: ink or white, whichever contrasts more (the host GTA accents are mostly bright:
    white on amber measures under 2:1)"""
    rgb = _rgb(accent)
    if rgb is None:
        return INK
    L = _lum(rgb)
    return INK if (L + 0.05) / (_lum((11, 11, 14)) + 0.05) >= 1.05 / (L + 0.05) else PAPER


def _tint(handle):
    """the card's avatar colour: a muted tone seeded by the handle (the same on every render; never the accent - that is the pill's)"""
    hue = U.rand("gtu-reply-tint", handle) * 360.0
    s, l = 0.16, 0.36                                     # (HSL -> RGB)
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((hue / 60.0) % 2 - 1))
    m = l - c / 2
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(hue // 60) % 6]
    return "#%02X%02X%02X" % tuple(int(round((v + m) * 255)) for v in (r, g, b))


def _label_w(sp, px):
    """the sticker's "Reply to @handle" line: its width at px (the lead-in at 600, the handle at 700)"""
    ls = 0.0 if U.rtl(sp["label"] or sp["handle"]) else -0.01
    lead = (sp["label"] + " ") if sp["label"] else ""
    return _w(lead, px, 600, ls) + _w(sp["handle"], px, 700, ls)


def _layout(sp, g, cx, cy, room):
    """the comment's boxes and sizes (output px) on canvas g, centred on (cx, cy) while big; room = the widest it may be there"""
    if sp["kind"] == "card":
        return _card_layout(sp, g, cx, cy, room)
    pt, pr, pb, pl = g["s_pad"]
    maxc = min(g["s_maxc"], room)
    inner_max = max(120, min(g["s_maxw"], maxc - pl - pr - 8))
    rtl = sp["rtl"]
    ls = 0.0 if rtl else -0.035
    px, lines, cut = _fit_text(sp["text"], g["s_txt"], g["s_min"], inner_max, g["s_lines"], 800, ls)
    lh = round(px * 1.04)
    widths = [_w(x, px, 800, ls) for x in lines]
    av, gap = g["s_av"], g["s_gap"]
    lab_px = g["s_lab"]
    lab_px = _shrink(_label_w(sp, lab_px), lab_px, inner_max - av - gap)
    head_w = av + gap + _label_w(sp, lab_px)
    inner = max(max(widths), head_w)
    w = int(min(maxc, max(min(g["s_minw"], maxc), pl + inner + pr + 8)))      # (+8: Chrome's own measure may round up a little)
    h = int(round(pt + av + g["s_tgap"] + lh * len(lines) + pb))
    tw, th, tside = g["s_tail"]
    L, T = int(round(cx - w / 2)), int(round(cy - (h + th) / 2))
    ox = (w - tside - tw * 0.3) if rtl else (tside + tw * 0.3)                 # the pop grows out of its tail
    oy = h + th * 0.6
    return {"kind": "sticker", "px": px, "lines": lines, "widths": widths, "cut": cut, "lh": lh, "rtl": rtl, "lab_px": lab_px,
            "w": w, "h": h, "hb": h + th, "x": L, "y": T, "ox": round(ox, 1), "oy": round(oy, 1), "pad": (pt, pr, pb, pl),
            "minw": int(min(g["s_minw"], maxc)), "maxc": int(maxc), "pill": False, "box": (L, T, L + w, T + h + th)}


def _card_layout(sp, g, cx, cy, room):
    pt, pr, pb, pl = g["c_pad"]
    maxc = min(g["c_maxc"], room)
    av, gap = g["c_av"], g["c_gap"]
    body_max = max(120, min(g["c_maxw"], maxc - pl - pr - av - gap - 8))
    rtl = sp["rtl"]
    ls = 0.0 if rtl else -0.025
    px, lines, cut = _fit_text(sp["text"], g["c_txt"], g["c_min"], body_max, g["c_lines"], 700, ls)
    lh = round(px * 1.16)
    widths = [_w(x, px, 700, ls) for x in lines]
    user_px = g["c_user"]
    user_px = _shrink(_w(sp["handle"], user_px, 600), user_px, body_max)
    ph, pf, ppad = g["c_pill"]
    pill = bool(sp["reply"] or sp["answered"])
    w_a = _w(sp["reply"], pf, 600) if sp["reply"] else 0.0
    glyph = round(pf * 0.8)
    pb_ls = 0.0 if U.rtl(sp["answered"]) else -0.01
    w_b = (glyph + round(pf * 0.33) + _w(sp["answered"], pf, 800, pb_ls)) if sp["answered"] else 0.0
    body = max(max(widths), _w(sp["handle"], user_px, 600), (2 * ppad + max(w_a, w_b) + 4) if pill else 0.0)
    w = int(min(maxc, max(min(g["c_minw"], maxc), pl + av + gap + body + pr + 8)))
    uh = round(user_px * 1.2)
    h = int(round(pt + uh + g["c_tgap"] + lh * len(lines) + ((g["c_agap"] + ph) if pill else 0) + pb))
    h = max(h, pt + av + pb)
    L, T = int(round(cx - w / 2)), int(round(cy - h / 2))
    return {"kind": "card", "px": px, "lines": lines, "widths": widths, "cut": cut, "lh": lh, "rtl": rtl, "user_px": user_px, "uh": uh,
            "w": w, "h": h, "hb": h, "x": L, "y": T, "ox": round(w / 2, 1), "oy": round(h / 2, 1), "pad": (pt, pr, pb, pl),
            "minw": int(min(g["c_minw"], maxc)), "maxc": int(maxc), "pill": pill, "ph": ph, "pf": pf, "ppad": ppad,
            "w_a": round(w_a + 2, 1), "w_b": round(w_b + 2, 1), "glyph": glyph, "box": (L, T, L + w, T + h)}


def _dock(L, s, rot, target):
    """(x, y, box): the GSAP x / y that carry the comment (scaled by s, turned by rot degrees about its transform origin) to its
    docked spot - target = (side, X, Y): its left edge (left) / right edge (right) / centre (center) at X, its top at Y - and the
    frame box it then takes"""
    a = math.radians(rot)
    c, si = math.cos(a), math.sin(a)
    ox, oy = L["ox"], L["oy"]
    pts = []
    for px_, py_ in ((0, 0), (L["w"], 0), (0, L["hb"]), (L["w"], L["hb"])):
        vx, vy = (px_ - ox) * s, (py_ - oy) * s
        pts.append((L["x"] + ox + vx * c - vy * si, L["y"] + oy + vx * si + vy * c))
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    side, X, Y = target
    dx = X - x0 if side == "left" else X - x1 if side == "right" else X - (x0 + x1) / 2
    dy = Y - y0
    return round(dx, 1), round(dy, 1), (round(x0 + dx, 1), round(y0 + dy, 1), round(x1 + dx, 1), round(y1 + dy, 1))


# ================================================================================================ the words
def _uni(w):
    """a word as the matcher compares it: case-folded, accents off, letters / digits of ANY alphabet only ("Île" = "ile", "المرسى"
    stays itself)"""
    s = unicodedata.normalize("NFKD", str(w or "").casefold())
    return re.sub(r"[\W_]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def _same(a, b):
    """a said word = a wanted one: the same, a number written either way (gtakit's rule), a plural / longer form (4+ letters)"""
    if not a or not b:
        return False
    if a == b:
        return True
    K = _k()
    if K.NUMW.get(a, a) == K.NUMW.get(b, b):
        return True
    return min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a))


def _keys(text):
    """the comment's content words in order (gtakit's stop words out; a word of 1-2 Latin letters too) - all its words when none"""
    K = _k()
    toks = [t for t in (_uni(x) for x in str(text or "").split()) if t]
    keys = [t for t in toks if t not in K.STOP and (len(t) >= 3 or not t.isascii())]
    return keys or toks


def _read_end(ws, text, lo, hi):
    """when the narrator has read the comment out: the end of its last content word said in order between lo and hi (the run that
    matches the most of them, from a word that matches its first or second one) - None when fewer than half of them (at least
    two) are said: it was not read out"""
    keys = _keys(text)
    if not keys:
        return None
    ws = [(_uni(w), s, e) for w, s, e in ws if lo - FEW <= s <= hi]
    best = (0, None)
    for i, (n0, _s0, _e0) in enumerate(ws):
        first = next((j for j in range(min(2, len(keys))) if _same(n0, keys[j])), None)
        if first is None:
            continue
        got, last, j = 1, ws[i][2], first + 1
        for n, _s, e in ws[i + 1:]:
            if j >= len(keys):
                break
            hit = next((q for q in range(j, min(j + 3, len(keys))) if _same(n, keys[q])), None)   # (a key or two may go unsaid)
            if hit is not None:
                got, last, j = got + 1, e, hit + 1
        if got > best[0]:
            best = (got, last)
    need = 1 if len(keys) == 1 else max(2, math.ceil(len(keys) / 2))
    return best[1] if best[0] >= need else None


def _said_at(ws, word, after):
    """when the narrator says `word` (its first content word) after `after` - None when not said"""
    keys = _keys(word)[:1]
    if not keys:
        return None
    for w, s, _e in ws:
        if s > after + FEW and _same(_uni(w), keys[0]):
            return s
    return None


def _answer_at(ws, sp, tin, lo, hi):
    """(time, why): when the answer starts - the dock (card: the pill's tap) lands ON it:
      the plan's `answer` word, said after the comment came on (and after it is read out, when it is: the comment may hold the
      same word) -> on that word;
      else the narrator reads the comment out -> on the first word he says after it (he moves on to the answer);
      else (not read out) -> the comment's reading time after it came on (0.9 s + 0.22 s a word, 1.4-3.2 s)
    always between lo (the comment big long enough) and hi (docked a moment before it goes)"""
    t, why = None, ""
    e = _read_end(ws, sp["text"], tin - 1.5, hi + 1.0)
    if sp["answer"]:
        s = _said_at(ws, sp["answer"], max(tin + 0.3, (e - 0.05) if e is not None else -1e9))
        if s is not None:
            t, why = s - LEAD, f"on its answer word {sp['answer']!r}"
        else:
            why = f"its answer word {sp['answer']!r} is not said while it is on - "
    if t is None and e is not None:
        nxt = next((s for _w_, s, _e in ws if s >= e - 0.02), None)
        near = nxt is not None and nxt - e <= 1.5
        t = (nxt - LEAD) if near else e + 0.2
        why += "on the first word after the comment is read out" if near else "right after the comment is read out"
    if t is None:
        n = len(sp["text"].split())
        t = tin + max(1.4, min(3.2, 0.9 + 0.22 * n))
        why += "after its reading time (the comment is not read out)"
    if t < lo or t > hi:
        why += f" - moved into the time it has ({lo:.2f}-{hi:.2f} s)"
    return round(min(max(t, lo), hi), 3), why


# ================================================================================================ the drawing
def _tail_svg(tw, th, side, rtl, top):
    """the speech bubble's tail under its start edge (our own curve), mirrored for a right-to-left comment"""
    path = f"M0 0 L{tw - 2} 0 Q{tw * 0.56:.1f} {th * 0.45:.1f} {tw * 0.12:.1f} {th - 1:.1f} Q{tw * 0.3:.1f} {th * 0.48:.1f} 0 0 Z"
    edge = f"right:{side}px;transform:scaleX(-1)" if rtl else f"left:{side}px"
    return (f'<svg class="gtu-reply-tail" viewBox="0 0 {tw} {th}" style="width:{tw}px;height:{th}px;{edge};top:{top}px">'
            f'<path d="{path}"/></svg>')


def _lines_html(L):
    return "".join(f'<span class="gtu-reply-ln l{i}">{U.esc(x)}</span>' for i, x in enumerate(L["lines"]))


def _html(sp, g, L, accent, scrim_box):
    """the scrim (the dimmed, softly blurred hold over the shot's own footage) + the sticker / the card"""
    sx, sy, sw, sh = scrim_box
    out = [f'<div class="gtu-reply-scrim" style="left:{sx}px;top:{sy}px;width:{sw}px;height:{sh}px"></div>']
    d = ' dir="rtl"' if L["rtl"] else ""
    pt, pr, pb, pl = L["pad"]
    if L["kind"] == "sticker":
        av, ink = g["s_av"], on_colour(accent)
        ld = ' dir="rtl"' if U.rtl(sp["label"] or sp["handle"]) else ""
        lead = (U.esc(sp["label"]) + " ") if sp["label"] else ""
        tw, th, tside = g["s_tail"]
        out.append(f'<div class="gtu-reply-stk"{d} style="left:{L["x"]}px;top:{L["y"]}px;width:{L["w"]}px;height:{L["h"]}px;'
                   f'transform-origin:{L["ox"]}px {L["oy"]}px"><div class="gtu-reply-bub"{d} style="min-width:{L["minw"]}px;'
                   f'max-width:{L["maxc"]}px;height:{L["h"]}px;border-radius:{g["s_r"]}px;padding:{pt}px {pr}px {pb}px {pl}px">'
                   f'<div class="gtu-reply-head" style="gap:{g["s_gap"]}px;height:{av}px">'
                   f'<div class="gtu-reply-av a" style="width:{av}px;height:{av}px;font-size:{round(av * 0.47)}px;color:{ink}">'
                   f'{U.esc(sp["initial"])}</div><div class="gtu-reply-lab"{ld} style="font-size:{L["lab_px"]}px">{lead}<b><bdi>'
                   f'{U.esc(sp["handle"])}</bdi></b></div></div><div class="gtu-reply-txt"{d} style="margin-top:{g["s_tgap"]}px;'
                   f'font-size:{L["px"]}px;line-height:{L["lh"]}px">{_lines_html(L)}</div>'
                   f'{_tail_svg(tw, th, tside, L["rtl"], L["h"] - 3)}</div></div>')
        return "".join(out)
    av = g["c_av"]
    pill = ""
    if L["pill"]:
        ink = on_colour(accent)
        bd = ' dir="rtl"' if U.rtl(sp["answered"]) else ""
        gl = L["glyph"]
        pill = (f'<div class="gtu-reply-act" style="margin-top:{g["c_agap"]}px;min-width:{2 * L["ppad"] + max(L["w_a"], L["w_b"]) + 4:.0f}px">'
                f'<div class="gtu-reply-pill" style="height:{L["ph"]}px;'
                f'padding:0 {L["ppad"]}px;font-size:{L["pf"]}px"><i class="gtu-reply-fill"></i><i class="gtu-reply-flash"></i>'
                f'<span class="gtu-reply-pt" style="width:{L["w_a"]:.0f}px;height:{L["pf"]}px">'
                f'<span class="gtu-reply-pa">{U.esc(sp["reply"])}</span>'
                + (f'<span class="gtu-reply-pb"{bd} style="color:{ink};gap:{round(L["pf"] * 0.33)}px"><svg viewBox="0 0 24 24" '
                   f'style="width:{gl}px;height:{gl}px"><polygon points="6.5,4 20,12 6.5,20"/></svg>{U.esc(sp["answered"])}</span>'
                   if sp["answered"] else "")
                + "</span></div></div>")
    out.append(f'<div class="gtu-reply-cw" style="left:{L["x"]}px;top:{L["y"]}px;width:{L["w"]}px;height:{L["h"]}px;'
               f'transform-origin:50% 50%"><div class="gtu-reply-card"{d} style="min-width:{L["minw"]}px;max-width:{L["maxc"]}px;'
               f'height:{L["h"]}px;border-radius:{g["c_r"]}px;padding:{pt}px {pr}px {pb}px {pl}px;gap:{g["c_gap"]}px">'
               f'<div class="gtu-reply-av" style="width:{av}px;height:{av}px;font-size:{round(av * 0.45)}px;background:{_tint(sp["handle"])};'
               f'color:#FFFFFF">{U.esc(sp["initial"])}</div><div class="gtu-reply-body"><div class="gtu-reply-user" '
               f'style="font-size:{L["user_px"]}px;height:{L["uh"]}px"><bdi>{U.esc(sp["handle"])}</bdi></div>'
               f'<div class="gtu-reply-ctx"{d} style="margin-top:{g["c_tgap"]}px;font-size:{L["px"]}px;line-height:{L["lh"]}px">'
               f'{_lines_html(L)}</div>{pill}</div></div></div>')
    return "".join(out)


def _draw(js, sid, sp, g, L, t0, end, cut, ws, target, who="gta_ui_reply"):
    """the timeline of one reply - literal tl calls, numeric times, named eases (nothing made at runtime) - into js -> its step
    times. sid = "#<eid>"; cut = its own shot's cut (the scrim belongs to that shot: it clears before it); ws = [(word, start, end)]
    around it; target = where it docks (_dock)"""
    card = L["kind"] == "card"
    el = f"{sid} .gtu-reply-{'cw' if card else 'stk'}"
    sc = f"{sid} .gtu-reply-scrim"
    tin = t0 + 0.05
    st = {"in": round(tin, 3)}
    has_scrim = cut - t0 >= 1.0                                          # (a shot shorter than that: no dimmed hold)
    if has_scrim:                                                        # the hold eases in from the clear footage
        js.append(f'tl.fromTo("{sc}",{{opacity:0}},{{opacity:1,duration:0.18,ease:"power1.out"}},{t0:.3f});')
    if card:                                                             # ---- the card rises in, whole
        js.append(f'tl.fromTo("{el}",{{opacity:0,y:{g["c_rise"]},scale:0.96}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"expo.out"}},'
                  f'{tin:.3f});')
    else:                                                                # ---- the sticker pops out of its tail, solid from its first frame
        js.append(f'tl.fromTo("{el}",{{opacity:0}},{{opacity:1,duration:0.03,ease:"none"}},{tin:.3f});'
                  f'tl.fromTo("{el}",{{scale:0.86}},{{scale:1,duration:0.42,ease:"back.out(1.5)"}},{tin:.3f});'
                  f'tl.fromTo("{sid} .gtu-reply-av",{{scale:0.6}},{{scale:1,duration:0.4,ease:"back.out(2.2)"}},{tin + 0.05:.3f});')
    lead = TAP_LEAD if (card and L["pill"]) else 0.0
    lo, hi = tin + MIN_BIG, end - TAIL_ROOM - lead                      # (big long enough to read; docked a moment before it goes)
    s, rot = (g["c_dock"], 0.0) if card else (g["s_dock"], (-g["s_rot"] if L["rtl"] else g["s_rot"]))
    dx, dy, box = _dock(L, s, rot, target)
    st.update(big=L["box"], docked=box, dx=dx, dy=dy)
    if hi < lo:                                                          # too short to dock: it stays big over its (dimmed) shot
        print(f"[{who}] {end - t0:.2f} s is too short for the dock: the comment stays big over its shot "
              f"(a reply needs {MIN_BIG + TAIL_ROOM + lead + 0.05:.2f} s or more)")
        st["dock"] = None
        st["docked"] = None
        return st
    ta, why = _answer_at(ws, sp, tin, lo, hi)
    st["why"] = why
    if sp["answer"] and "is not said" in why:                            # (the plan's own word that never lands: said in the build log)
        print(f"[{who}] {why.replace(' - ', ': the dock lands ', 1)} at {ta:.2f} s")
    if card and L["pill"]:                                               # ---- the tap ON the answer's word: press + flash, the fill
        p = f"{sid} .gtu-reply-pill"                                     # and the new label land on it, the pill widens first
        js.append(f'tl.fromTo("{p}",{{scale:1}},{{scale:0.9,duration:0.08,ease:"power2.out"}},{ta - 0.04:.3f});'
                  f'tl.fromTo("{sid} .gtu-reply-flash",{{opacity:0}},{{opacity:1,duration:0.03,ease:"none"}},{ta - 0.04:.3f});'
                  f'tl.fromTo("{sid} .gtu-reply-flash",{{opacity:1}},{{opacity:0,duration:0.07,ease:"power1.out"}},{ta - 0.01:.3f});'
                  f'tl.fromTo("{sid} .gtu-reply-fill",{{opacity:0}},{{opacity:1,duration:0.12,ease:"power2.out"}},{ta:.3f});'
                  f'tl.fromTo("{p}",{{scale:0.9}},{{scale:1,duration:0.3,ease:"back.out(2)"}},{ta + 0.04:.3f});')
        if sp["reply"]:
            js.append(f'tl.fromTo("{sid} .gtu-reply-pa",{{opacity:1,y:0}},{{opacity:0,y:-8,duration:0.1,ease:"power1.in"}},{ta:.3f});')
        if sp["answered"]:
            js.append(f'tl.fromTo("{sid} .gtu-reply-pt",{{width:{L["w_a"]:.0f}}},{{width:{L["w_b"]:.0f},duration:0.22,ease:"power4.out"}},'
                      f'{ta:.3f});'
                      f'tl.fromTo("{sid} .gtu-reply-pb",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.2,ease:"power3.out"}},{ta + 0.1:.3f});')
        st["tap"] = ta
    td = round(ta + lead, 3)                                             # ---- the dock: out of the way, the footage clears
    js.append(f'tl.fromTo("{el}",{{x:0,y:0,scale:1,rotation:0}},{{x:{dx:g},y:{dy:g},scale:{s:g},rotation:{rot:g},duration:{DOCK_LEN},'
              f'ease:"power3.inOut"}},{td:.3f});')
    st["dock"] = td
    if has_scrim:
        so = max(t0 + 0.3, min(td + 0.05, cut - 0.72))
        js.append(f'tl.fromTo("{sc}",{{opacity:1}},{{opacity:0,duration:{max(0.2, min(0.7, cut - 0.02 - so)):.2f},ease:"power2.inOut"}},'
                  f'{so:.3f});')
        st["clear"] = round(so, 3)
    return st


def _box_corner(box):
    """the game tag's corner on a shot whose reply docks into `box`: the OTHER top corner when the box reaches one of the tag's spots
    (gtakit.TAG_ZONES), None when it reaches neither (the tag stays where the plan puts it)"""
    if not box:
        return None
    K = _k()
    ov = lambda z: max(0.0, min(box[2], z[2]) - max(box[0], z[0])) * max(0.0, min(box[3], z[3]) - max(box[1], z[1]))   # noqa: E731
    tl, tr = ov(K.TAG_ZONES["tl"]), ov(K.TAG_ZONES["tr"])
    return "tl" if tr > tl else "tr" if tl > tr else None


def _ws(words, a, b):
    """[(word, start, end)] of words.json-style rows or gtakit tuples said between a and b"""
    out = []
    for w in words or []:
        try:
            if isinstance(w, dict):
                x, s, e = str(w.get("w", "")), float(w["s"]), float(w.get("e", w["s"]))
            else:
                x, s, e = str(w[0]), float(w[1]), float(w[2])
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if math.isfinite(s) and a <= s <= b and x.strip():
            out.append((x, s, e if math.isfinite(e) else s + 0.3))
    return sorted(out, key=lambda r: r[1])


# ================================================================================================ 16:9: the template
def gta_ui_reply(ctx, t0, dur, handle="", text="", kind="sticker", label=LABEL, reply=REPLY, answered=ANSWERED, answer="", pos="left",
                 hold="auto", bg=None):
    """Ported from gta-components shorts/41-comment-reply/index.html (https://github.com/echris6/gta-components, commit 81181fd,
    MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: our own 16:9 layout of the reply
    sticker and a one-comment card - Python params, Inter and the host accent, the dock on its word, the shot's own footage.

    REPLY TO A COMMENT - HAND PLANS ONLY (gta_ui_reply.hand_only: the automatic planner never uses it): a REAL comment the member
    gives from their own channel, never a planner's words. It pops in big over the shot's own footage (dimmed and softly blurred
    behind it), then ON the answer's first word it docks top-left and the footage clears; it stays docked over the next plain shots:
      handle         the commenter's public @handle exactly as it shows under the comment ("name" alone gets its @)
      text           the comment, word for word as written (up to 400 letters; longer = cut, said)
      kind           sticker (default): the white reply sticker | card: the dark comment card with its Reply pill
      label          the sticker's lead-in before the handle in the video's language ("Reply to"; "" = the handle alone)
      reply          the card's pill label ("Reply"); answered = its label after the tap ("Video reply"); both "" = no pill
      answer         the word the answer starts on (the dock; card: the pill's tap) - none / not said: the first word the narrator
                     says after reading the comment out, else its reading time
      pos            left (default) | right | center: where it docks at the top - the game tag goes to the other top corner
      hold           "auto": it stays docked through the next plain footage cuts (at most MAX_HOLD s), out 0.4 s after the last one
      bg             the shot's own footage (the renderer fills it): no footage under it = nothing drawn (never a static card)
    Plan it on the video's first shot (the hook) with "on_cut": true, or "at_word": the comment's first word. A missing handle or
    text draws nothing and says why; any other bad value falls back and says so."""
    K = _k()
    try:
        t0, dur = float(t0), float(dur)
        if not (math.isfinite(t0) and math.isfinite(dur) and dur > 0):
            raise ValueError
    except (TypeError, ValueError):
        print(f"[gta_ui_reply] t0 {t0!r} / dur {dur!r} is no time: nothing drawn")
        return None
    h = K.hold(hold, t0, dur)
    sp = _spec("gta_ui_reply", handle, text, kind, label, reply, answered, answer, pos)
    if sp is None:
        return None
    if not bg or not os.path.isfile(str(bg)):
        print("[gta_ui_reply] no footage under it (bg: the shot's own clip): nothing drawn - the reply always sits on the shot's "
              "moving footage, never on a bare card")
        return None
    g = GEO["h"]
    end = t0 + dur
    cy = g["c_cy"] if sp["kind"] == "card" else g["s_cy"]
    L = _layout(sp, g, g["W"] / 2, cy, g["W"] - 2 * g["x"])
    target = {"left": ("left", g["x"], g["y"]), "right": ("right", g["W"] - g["x"], g["y"]),
              "center": ("center", g["W"] / 2, g["y"])}[sp["pos"]]
    eid = ctx.uid("gtrp")
    sid = f"#{eid}"
    js = []
    ws = _ws(K.words(ctx), t0 - 1.6, end + 0.5)
    st = _draw(js, sid, sp, g, L, t0, end, h.cut, ws, target)
    if L["cut"]:
        print(f"[gta_ui_reply] the comment is too long for {g['c_lines' if L['kind'] == 'card' else 's_lines']} lines at {L['px']} px: "
              f"cut - give the part the video answers ({sp['text'][:60]!r})")
    K.frame(ctx, K.OVER, corner=_box_corner(st.get("docked")))          # its corner taken: the game tag goes to the other one
    ctx.clip(_html(sp, g, L, ctx.accent, (0, 0, g["W"], g["H"])), t0, dur, 20, cls="gtu-reply gtu-reply-h", eid=eid)
    if h:
        K.until_cut(ctx, f"{sid} .gtu-reply-scrim", h)                   # (the dimmed hold belongs to its own shot)
        el = f"{sid} .gtu-reply-{'cw' if L['kind'] == 'card' else 'stk'}"
        if st.get("dock") is not None:                                   # it lifts a little as it fades out (the hold's exit)
            js.append(f'tl.to("{el}",{{y:{st["dy"] - 12:g},duration:{h.fade:.2f},ease:"power2.in"}},{end - h.fade:.3f});')
    ctx.js.append(U.script("".join(js)))
    K.exit(ctx, sid, h, t0, dur)
    big_end = (st["dock"] + 0.3) if st.get("dock") is not None else end   # the comment big = the captions would say it twice: hf_build
    ctx.__dict__.setdefault("caps_off", []).append((round(t0, 3), round(min(end, big_end), 3)))   # draws none from there to the
    #   dock (ctx.caps_off, as the Short's device hides them - 2026-11-23 review: the scrim only blurred them, Game Hype's word sharp)
    ctx._gtu_reply = dict(st, layout={k: L[k] for k in ("px", "lines", "w", "h", "x", "y", "cut")})   # (the selftest reads them)
    return eid


gta_ui_reply.hold_max = MAX_HOLD                                        # (hf_build: gtakit.span's `most` - on screen at most that long)
gta_ui_reply.hand_only = True                                           # (plan_gemini: hand plans only - a real comment the member gives)


# ================================================================================================ 9:16: the Shorts device `reply`
def short_reply(D, t, dur=None, handle="", text="", kind="sticker", label=LABEL, reply=REPLY, answered=ANSWERED, answer="", accent=None,
                **_):
    """Ported from gta-components shorts/41-comment-reply/index.html (https://github.com/echris6/gta-components, commit 81181fd,
    MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the Shorts device `reply` - our
    own 9:16 drawing of the reply sticker and a one-comment card, the Short's accent, Inter, the dock on its word.

    The Shorts device `reply` (studio.shortstyles.DEVICES["reply"] once registered - SHORTS below) - HAND PLANS ONLY like
    gta_ui_reply (short_reply.hand_only): only a REAL comment the member gives from their own channel. The comment pops in big over
    the dimmed, softly blurred picture (inside the Shorts safe zone x 72-936; a bars / window layout: inside its picture), then ON the
    answer's first word it docks in the hook zone at the top (y 290) and the picture clears; the captions are hidden while it is
    big. Keys = gta_ui_reply's (handle, text, kind, label, reply, answered, answer) + accent (default: shorts.json "accent", else
    ACCENT); "at" / "t" = when it comes on (a word or seconds), "dur" / "until" = how long (default SHORT_DUR s).
      {"type": "reply", "t": 0, "handle": "@<their handle>", "text": "<their comment, word for word>", "answer": "<first answer word>"}
      {"type": "reply", "t": 0, "kind": "card", "handle": "@<their handle>", "text": "<their comment>", "until": "<a word>"}"""
    sp = _spec("reply", handle, text, kind, label, reply, answered, answer, "center")
    if sp is None:
        return None
    try:
        t = float(t)
        if not math.isfinite(t):
            raise ValueError
    except (TypeError, ValueError):
        print(f"[reply] t {t!r} is no time: nothing drawn")
        return None
    total = float(getattr(D, "total", None) or 1e9)
    try:
        from studio import shortdevices as SD                           # (its own shorts.json dict: "dur" given or not, "until")
        dur = SD._dur(D, "reply", t, dur if dur is not None else SHORT_DUR, SHORT_DUR)
    except (Exception, SystemExit) as e:                                # noqa: BLE001 - an "until" word never said (studio.shorts.when
        print(f"[reply] its length could not be read ({e}): {SHORT_DUR:g} s")   # stops with SystemExit), no shortdevices
        dur = SHORT_DUR
    try:
        dur = float(dur)
    except (TypeError, ValueError):
        dur = SHORT_DUR
    dur = max(0.05, min(dur if math.isfinite(dur) and dur > 0 else SHORT_DUR, total - t))
    end = t + dur
    g = GEO["v"]
    b = getattr(D, "box", None)                                         # the picture the devices sit on (bars / window / frame34)
    if b:
        ax, ay, aw, ah = b["x"], b["y"], b["w"], b["h"]
    elif (getattr(D, "cfg", None) or {}).get("layout") == "frame34":
        ax, ay, aw, ah = 0, 240, g["W"], 1440
    else:
        ax, ay, aw, ah = 0, 0, g["W"], g["H"]
    full = (ax, ay, aw, ah) == (0, 0, g["W"], g["H"])
    if full:                                                            # the Shorts safe zone x 72-936 (its right side is the
        x0, x1, cy, top = 72, 936, g["c_cy"] if sp["kind"] == "card" else g["s_cy"], g["y"]   # platform's own buttons), hook zone 290
    else:                                                               # a smaller picture (bars 608 px tall, window 808): the
        g = _scaled(g, max(0.6, min(1.0, ah / 1400.0)))                 # comment at its scale, docked smaller, inside the picture
        x0, x1 = ax + 40, ax + aw - 40
        cy, top = ay + ah * 0.46, ay + 32
    acc = accent or (getattr(D, "cfg", None) or {}).get("accent") or ACCENT
    if _rgb(acc) is None:
        print(f"[reply] accent {_txt(acc, 30)!r} is not a colour: {ACCENT}")
        acc = ACCENT
    L = _layout(sp, g, (x0 + x1) / 2, cy, x1 - x0 - 4)
    eid = D.uid("gtrp")
    sid = f"#{eid}"
    words = getattr(D, "words", None) or []
    ws = _ws(words, t - 1.6, end + 0.5)
    js = []
    st = _draw(js, sid, sp, g, L, t, end, end, ws, ("center", (x0 + x1) / 2, top), who="reply")
    if L["cut"]:
        print(f"[reply] the comment is too long for {g['c_lines' if L['kind'] == 'card' else 's_lines']} lines at {L['px']} px: cut - "
              f"give the part the video answers ({sp['text'][:60]!r})")
    style = ""
    if not getattr(D, "_gtu_reply_css", False):                         # its sheet + fonts, once a page (a Short's page has neither)
        D._gtu_reply_css = True
        style = f"<style>{_short_css(D, acc)}</style>"
    trk = getattr(D, "_sd_trk", 59) + 1                                 # (a track of its own: shortdevices' counter)
    D._sd_trk = trk
    D.els.append(f'<div id="{eid}" class="clip gtu-reply gtu-reply-v" data-start="{t:.3f}" data-duration="{dur:.3f}" '
                 f'data-track-index="{trk}" style="left:0;top:0;width:{g["W"]}px;height:{g["H"]}px;z-index:26">{style}'
                 f'{_html(sp, g, L, acc, (ax, ay, aw, ah))}</div>')
    el = f"{sid} .gtu-reply-{'cw' if L['kind'] == 'card' else 'stk'}"
    out = max(t + 0.3, end - 0.36)
    js.append(f'tl.to("{el}",{{opacity:0,y:{(st["dy"] if st.get("dock") is not None else 0) - 14:g},duration:0.32,ease:"power2.in"}},'
              f'{out:.3f});tl.set("{sid}",{{opacity:0}},{end - 0.01:.3f});')
    D.js.append(U.script("".join(js)))
    big_end = (st["dock"] + 0.3) if st.get("dock") is not None else end
    if callable(getattr(D, "hide_caps", None)):                         # the comment big = the captions would say it twice
        D.hide_caps(round(t, 3), round(min(end, big_end), 3))
    if callable(getattr(D, "sfx", None)):
        try:
            D.sfx(t + 0.05, "pop", 0.16)                                # (a quiet pop on its entrance, a click on the card's tap; the
            if st.get("tap") is not None:                               #  sound pass may replace them)
                D.sfx(st["tap"], "click", 0.14)
        except Exception:                                               # noqa: BLE001
            pass
    D._gtu_reply = dict(st, dur=round(dur, 3), layout={k: L[k] for k in ("px", "lines", "w", "h", "x", "y", "cut")})
    return eid


short_reply.hand_only = True


def _short_css(D, accent):
    """a Short's page: our CSS in the Short's accent, and the face it draws with (its file copied next to the page)"""
    faces = []
    hf = getattr(D, "hf", None)
    fdir = os.path.join(hf, "fonts") if hf else None                    # (a builder with no page folder: no copy anywhere else)
    for fam, w in _SHORT_FILES:
        f = U.FILES[(fam, w)]
        try:
            if fdir is None:
                raise OSError("the builder has no page folder")
            os.makedirs(fdir, exist_ok=True)
            if not os.path.isfile(os.path.join(fdir, f)):
                shutil.copy(os.path.join(U.FONTS, f), os.path.join(fdir, f))
        except OSError as e:
            print(f"[reply] font {f} not copied ({e}): the page falls back to a system font")
        faces.append(f"@font-face{{font-family:'{fam}';src:url('fonts/{f}');font-weight:{w}}}")
    head = (f"/* gta_ui_reply: ported from gta-components {SOURCES} (commit {U.COMMIT}, MIT, Copyright (c) 2026 Chris (everestchris) - "
            f"full notice in THIRD_PARTY_NOTICES.md); CSS adapted from gta-components' CSS */")
    return head + "".join(faces) + CSS.replace("__A__", accent)


SHORTS = {"reply": short_reply}                                         # (the integrator registers it in studio.shortstyles.DEVICES)


# ================================================================================================ motion_gtaui.demo()'s turn
def demo(D):
    """its turn in the 16:9 reel (Rockstar's official GTA 6 footage only). A demo has no member's comment, so it never invents one:
    the handle and the comment say what goes there. The sticker over the launch trailer's boatyard, docked ON 'Here' (the first word
    after the narrator reads it out) and held over two more water shots; then the card over trailer 2's porch, its pill tapped ON
    'answer' and docked right after"""
    K = _k()
    a1 = D.clip("gtrp_hull", "launch", 6.35, 2.9)
    a = D.foot(a1, 2.9)
    D.foot(D.clip("gtrp_bridge", "trailer1", 35.75, 1.65), 1.65)
    D.foot(D.clip("gtrp_marina", "launch", 4.45, 1.8), 1.8)
    D.say("A real comment from your channel, word for word. Here is the answer.", a + 0.1, 0.2)
    h = K.Hold.demo(a, [a + 2.9, a + 4.55])
    D.call(gta_ui_reply, a, h.dur, handle="@handle", text="A real comment from your channel, word for word", hold=h, bg=a1)
    b1 = D.clip("gtrp_porch", "trailer2", 20.5, 2.75)
    b = D.foot(b1, 2.75)
    D.foot(D.clip("gtrp_boatyard", "launch", 11.3, 2.15), 2.15)
    D.foot(D.clip("gtrp_dock", "trailer2", 81.45, 1.6), 1.6)
    D.say("Your viewer's comment, as written. This video is the answer.", b + 0.1, 0.2)
    h2 = K.Hold.demo(b, [b + 2.75, b + 4.9])
    D.call(gta_ui_reply, b, h2.dur, kind="card", handle="@handle", text="Your viewer's comment, as written", answer="answer",
           hold=h2, bg=b1)
