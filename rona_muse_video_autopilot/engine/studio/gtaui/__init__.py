# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GTA UI devices (2026-11-22, handoffs/2026-11-22-gta-components.md on the owner's PC): the gta_ui_* templates - the game's own UI
moments (a mission objective, MISSION PASSED / WASTED, a tier board, a news band, an end screen ...) ported from the MIT library
echris6/gta-components (route A: rewritten as our own HyperFrames templates, never their HTML / JS as-is; full notice in
THIRD_PARTY_NOTICES.md). No look of their own: the 8 GTA styles borrow them (studio/styles.py GTA_BORROW) and hf_build puts their
CSS + fonts on the page in the host style's accent (studio/motion_gtaui.py THEME).

ONE FILE PER TEMPLATE - studio/gtaui/<what>.py holds gta_ui_<what> and everything only it uses, and studio/motion_gtaui.py imports
every module of this package by itself (in name order): a new device is its own file + its own tools/gta_ui_<what>_selftest.py,
nothing else to edit (parallel branches never touch the same file). What a module may define (all optional but the template):
  gta_ui_<what>(ctx, t0, dur, ...)   every module-level function named gta_ui_* it defines becomes a plain function on studio.motion
                                     (shot["template"]["type"]); its docstring STARTS with the header line (HEADER, ported() reads it)
  CSS = "..."                        its own classes (prefix them gtu-<what>-), __A__ = the host style's accent - joined into
                                     motion_gtaui.THEME, a page gets them once
  FACES = [(family, file, weight)]   fonts it needs beyond the shared ones below (files of library/fonts)
  PLANNER = "..."                    its line(s) for the GTA planners, in GTA_BORROW's own format ('  {{"type":"gta_ui_<what>",...}} when
                                     to use it - its limit', doubled braces): studio/styles.py adds them to every GTA style's BORROWED
                                     DEVICES list (a style whose own text names the template keeps its own line)
  BORROW_FOR = ("gta_guide", ...)    only those GTA styles get its line(s) (default: all 8) - or {"gta_ui_<what>": (...)}
  demo(D)                            its turn in motion_gtaui.demo()'s 16:9 reel (D: motion_gtaui.Reel - takes cut from the official
                                     GTA 6 pack only, the narrator's words the steps land on)
Never at a module's top: an import of studio.motion or studio.motion_gtaui (both import this package; a module that does it is not
loaded - import them inside the template: def _m(): from studio import motion as M; return M) - and never a THEME of its own. Keep
its top light (every studio.motion import imports it): anything heavy goes inside the function that needs it.
The house rules for every device (licence, IP, renderer) are the handoff's "Rules for every item": one synchronous script on the
page's tl with literal calls and named eases, ids scoped by the template's eid, sizes and fits in Python (text_w / fit below), the
shot's own footage, no Rockstar trade dress, every drawn word a param in the video's language, nothing invented.

THE KIT - what every device shares (a module imports it at its top: from studio import gtaui as U):
  HEADER, ported(obj)       the header line a ported template's / Shorts device's / module's docstring starts with, and the source
                            path(s) it names (None = no header line)
  HONEST, chip(label)       the honesty chip every drawn game UI carries (RECREATION · NOT REAL GAMEPLAY), styled by CSS below
  HUD, BANNER, BODY         the shared font families: Barlow Condensed 600-900 (HUD lines), Archivo Expanded 700 / 900 (banners),
                            Inter (body) - FACES = their @font-face rows, FILES their library/fonts files
  text_w(), fit()           a line's width in px and the largest size that fits a box (PIL, the way Chrome lays the line out)
  rand(*key)                a seeded 0-1 value (never Math.random / Date / timers on the page)
  rtl(text)                 the text reads right to left (Arabic, Hebrew ...): give its element dir="rtl"
  esc(s)                    HTML-escaped text
  js(v), script(text)       a value as a JavaScript literal that is safe INSIDE the page's inline <script> (json.dumps alone leaves
                            "</" as it is), and a device's whole timeline text made safe the same way - every value a module writes
                            into its script goes through js(), every ctx.js / D.js append through script()
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import functools, hashlib, html, inspect, json, math, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, "library", "fonts")

# ------------------------------------------------------------------------------------------------ the source + the header line
SOURCE = "https://github.com/echris6/gta-components"
COMMIT, COMMIT_FULL = "81181fd", "81181fda29c98b53a0d14659d8d1dafd62d84060"     # read at this commit only (2026-11-21), never run
HEADER = ("Ported from gta-components {path} (https://github.com/echris6/gta-components, commit 81181fd, MIT, Copyright (c) 2026 Chris "
          "(everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: {changes}.")
HEADER_RX = re.compile(r"Ported from gta-components (?P<path>\S.*?) \(https://github\.com/echris6/gta-components, commit 81181fd, MIT, "
                       r"Copyright \(c\) 2026 Chris \(everestchris\) - full notice in THIRD_PARTY_NOTICES\.md\)\. Changes: (?P<changes>\S.*?)\.(?:\s|$)")


def ported(obj):
    """the source path(s) the header line at the very start of obj's docstring names (a template, a Shorts device, a module) -
    whitespace collapsed, so the line may wrap - else None (no docstring, or it does not start with the header line)"""
    doc = " ".join((inspect.getdoc(obj) or "").split())
    m = HEADER_RX.match(doc)
    return m.group("path") if m else None


# ------------------------------------------------------------------------------------------------ fonts
# OFL, from Google Fonts upstream with their OFL.txt (library/fonts/LICENSES.md) - never the library's shared/fonts copies
HUD, BANNER, BODY = "GTUH", "GTUX", "GTUB"
FILES = {(HUD, 600): "BarlowCondensed-SemiBold.ttf", (HUD, 700): "BarlowCondensed-Bold.ttf", (HUD, 800): "BarlowCondensed-ExtraBold.ttf",
         (HUD, 900): "BarlowCondensed-Black.ttf", (BANNER, 700): "ArchivoExpanded-Bold.ttf", (BANNER, 900): "ArchivoExpanded-Black.ttf",
         (BODY, "100 900"): "Inter.ttf"}                                         # (Inter: the variable font, weights 100-900)
FACES = [(fam, f, str(w)) for (fam, w), f in FILES.items()]
MISSING_EM = 0.6           # a letter the face does not have (Arabic in Barlow): Chrome draws it in a fallback font - about this wide


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


# ------------------------------------------------------------------------------------------------ the page's script, safe
def script(text):
    """a device's timeline text made safe for the HTML tokenizer before it joins the page's ONE inline <script> (2026-11-23, the
    review's must-fix 3: a plan's distance "1 a</script>" ended the script there - the rest did not parse, window.__timelines["main"]
    was never set and every template of that render part froze): "</" -> "<\\/" (the end tag), "<!--" -> "<\\u0021--" (the other
    way out: its escaped states), U+2028 / U+2029 written as escapes. Our timelines are literal tl calls - numbers, selectors and js()
    literals -, so any of these can only sit inside a string literal, where the escape is the very same text; nothing else changes"""
    s = str(text if text is not None else "")
    if "<" in s or "\u2028" in s or "\u2029" in s:
        s = s.replace("</", "<\\/").replace("<!--", "<\\u0021--").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return s


def js(v):
    """v (a text, a number, a list, a dict ...) as a JavaScript literal that is safe INSIDE the page's inline <script>: json.dumps,
    then script()'s escapes ("</" -> "<\\/", "<!--", U+2028 / U+2029) - the same value in JS and in JSON"""
    return (script(json.dumps(v)).replace("toLocaleString(", "toLocaleString\\u0028")   # (RI3 S0 review: vlang.page_numbers rewrites
            .replace("NumberFormat(", "NumberFormat\\u0028"))   # these two calls anywhere in the joined script - inside a string too:
    #   raw quotes, a SyntaxError on fr / es / de / pt / it pages. Inside a JSON string \u0028 is the very same '('; only these two
    #   words: every other literal stays byte for byte what it was)


def _weights(face):
    return sorted(w for f, w in FILES if f == face and isinstance(w, int))


def font_file(face=HUD, weight=800):
    """the library/fonts file Chrome draws `face` at `weight` with (the nearest weight the face has, the heavier one on a tie)"""
    if face == BODY:
        return FILES[(BODY, "100 900")]
    ws = _weights(face) or _weights(HUD)
    try:
        w = float(weight)
    except (TypeError, ValueError):
        w = 800.0
    best = min(ws, key=lambda x: (abs(x - w), -x))
    return FILES[(face if (face, best) in FILES else HUD, best)]


@functools.lru_cache(maxsize=32)
def _cmap(path):
    try:
        from fontTools.ttLib import TTFont
        return frozenset(TTFont(path, lazy=True).getBestCmap() or {})
    except Exception:                                    # noqa: BLE001 - no fontTools: every letter counts as the face's own
        return None


@functools.lru_cache(maxsize=64)
def _pil(path, wght=None, opsz=None):
    """the face at 200 px (widths scale linearly), a variable font set to its weight / optical size the way Chrome sets them"""
    from PIL import ImageFont
    f = ImageFont.truetype(path, 200)
    if wght is not None:
        try:
            vals = []
            for a in f.get_variation_axes():             # (Inter: [optical size, weight] - in the font's own order)
                n = a.get("name")
                n = (n.decode("latin-1") if isinstance(n, bytes) else str(n or "")).lower()
                v = wght if "weight" in n else opsz if ("optical" in n and opsz is not None) else a["default"]
                vals.append(max(a["minimum"], min(a["maximum"], v)))
            if vals:
                f.set_variation_by_axes(vals)
        except Exception:                                # noqa: BLE001 - a static face or no variation support: its default
            pass
    return f


def text_w(text, px, face=HUD, weight=800, ls=0.0):
    """the width (px) one line of `text` takes at `px` in `face` / `weight`, letter-spacing `ls` em after every letter (Chrome's
    way, like gtakit.text_w); a letter the face does not have (another alphabet) counts MISSING_EM. Never raises: a width estimate"""
    t = str(text if text is not None else "")
    try:
        px, ls = float(px), float(ls or 0)
        if not (math.isfinite(px) and math.isfinite(ls)):
            raise ValueError
    except (TypeError, ValueError):
        px, ls = 20.0, 0.0
    if not t:
        return 0.0
    path = os.path.join(FONTS, font_file(face, weight))
    try:
        var = face == BODY                               # (Chrome sets Inter's optical size to the font size: 14-32)
        wv = int(float(weight)) if var else None
        f = _pil(path, wv, max(14, min(32, round(px))) if var else None)
        cm = _cmap(path)
        own = "".join(c for c in t if cm is None or ord(c) in cm or c.isspace())
        other = len(t) - len(own)
        return f.getlength(own) * px / 200.0 + other * px * MISSING_EM + ls * px * len(t)
    except Exception:                                    # noqa: BLE001 - never a failed render for a measurement
        return len(t) * px * (0.62 + ls)


def fit(text, width, px, min_px=None, face=HUD, weight=800, ls=0.0):
    """the largest font size (whole px, at most `px`) at which one line of `text` fits `width` px - never below min_px (default
    45 % of px: past that the line is too long for its box, shorten it)"""
    try:
        px, width = float(px), float(width)
        lo = float(min_px) if min_px is not None else px * 0.45
    except (TypeError, ValueError):
        return 0
    if not all(math.isfinite(v) and v > 0 for v in (px, width, lo)):
        return 0
    w1 = text_w(text, 100.0, face, weight, ls) / 100.0                      # (a line's width is linear in its size)
    best = px if w1 <= 0 else min(px, width / w1)
    return int(max(lo, min(px, best)))


# ------------------------------------------------------------------------------------------------ the rest of the kit
def rand(*key):
    """a seeded value in [0, 1) from any key (the template's eid, an index, a word ...): the same on every render, every PC"""
    h = hashlib.md5("\x1f".join(str(k) for k in key).encode("utf-8")).hexdigest()
    return int(h[:12], 16) / float(16 ** 12)


def rtl(text):
    """True when the text's first strong letter reads right to left (Arabic, Hebrew ...): its element gets dir="rtl" (the browser
    then lays it out right to left; a mixed line keeps the first one's direction)"""
    for c in str(text or ""):
        b = unicodedata.bidirectional(c)
        if b in ("R", "AL"):
            return True
        if b == "L":
            return False
    return False


HONEST = "RECREATION · NOT REAL GAMEPLAY"


def chip(label=None, cls="", style=""):
    """the honesty chip every drawn game UI carries (RECREATION · NOT REAL GAMEPLAY - never removable): a dark pill in letter-spaced
    caps with a dot in the host accent; label = the planner's words for it in the video's language (empty = the English default)"""
    lab = " ".join(str(label).split())[:60] if label not in (None, False) else ""
    lab = lab or HONEST
    c = " ".join(("gtu-hon " + str(cls or "")).split())
    st = f' style="{esc(style)}"' if style else ""
    d = ' dir="rtl"' if rtl(lab) else ""
    return f'<div class="{esc(c)}"{st}{d}><i></i><span>{esc(lab.upper())}</span></div>'


# the kit's own CSS (motion_gtaui.THEME puts it first, then each module's CSS); __A__ = the host style's accent
CSS = """
.gtu-hon{position:absolute;display:flex;align-items:center;gap:10px;height:34px;padding:0 16px 0 13px;border-radius:999px;
  background:rgba(10,11,18,.8);border:1px solid rgba(255,255,255,.16);white-space:nowrap;z-index:5}
.gtu-hon i{flex:none;width:9px;height:9px;border-radius:50%;background:__A__;box-shadow:0 0 8px __A__}
.gtu-hon span{font-family:'GTUH','GTUB',sans-serif;font-weight:600;font-size:17px;line-height:1;letter-spacing:.16em;margin-right:-.16em;
  color:rgba(255,255,255,.92)}
.gtu-hon[dir=rtl] span{letter-spacing:0;margin-right:0}
"""
