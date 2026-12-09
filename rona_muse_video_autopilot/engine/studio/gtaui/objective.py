# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components shorts/45-objective-line/index.html + components/48-mission-hud/ (https://github.com/echris6/gta-components,
commit 81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: rebuilt as our own
template + Shorts device (route A) - Python params instead of CONFIG, a 16:9 layout of our own, our fonts and the host style's accent,
every step on its spoken word, our digit strip and CSS cells instead of the Three.js drum and enamel cells, no crosshair / lock-on /
comet / explosion / target track.

gta_ui_objective - the game's own MISSION OBJECTIVE (2026-11-22, item 1 of handoffs/2026-11-22-gta-components.md on the owner's PC):
a drawn recreation of the in-game objective, always with the RECREATION · NOT REAL GAMEPLAY chip, over the shot's own moving footage.
  kind "line"   the objective panel top-left: a warm frosted HUD panel with a wide-tracked label, an optional distance readout and a
                hollow diamond before the objective line ("Go to the [Vice City Marina]": the bracketed keyword sweeps into the host
                style's accent ON its spoken word); the distance counts down and swaps to ARRIVED, the diamond fills and the panel's
                hairline catches one sheen on arrival (ON its word, else the latest cut it stays on through that leaves ARRIVED a
                moment on screen, else ~1 s before its end)
  kind "title"  the mission-title lockup: a wide-tracked label over a big condensed title (the title carries the accent first), then
                ON the objective's first word the title drains and clears and the objective panel takes over in its corner (the
                game's order); the lockup and its scrim belong to its own shot
  optional      targets left ("3 / 10", our digit strip rolling ON its number word) and a cell gauge (CSS cells booting up) in a
                tally row at the bottom of the panel
  where         16:9: gta_ui_objective(ctx, t0, dur, ...) - every GTA style borrows it (styles.GTA_BORROW + this file's planner line,
                added by the integrator), it stays on through the next plain shots (hold "auto", at most MAX_HOLD s on screen) and
                moves the game tag off the corner it uses; 9:16: the Shorts device `objective` (short_objective below, SHORTS = its
                registry entry for studio.shortstyles.DEVICES), the same anatomy at phone scale inside the Shorts safe zone
Every word it draws is a param the planner fills in the video's language (English defaults: "Arrived", "Targets"); numbers only as the
line says them; nothing invented (no place, name, network or number the line does not say). Left out of the source on purpose: the
crosshair, the lock-on brackets, the comet, the explosion and the hand-measured target track (no planner can fill it), the Three.js
drum / cells, their motion kit, their sample footage and every media/ file.
python tools/gta_ui_objective_selftest.py tests it (a real small page in 16:9 and 9:16 too)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, re, shutil, unicodedata

from studio import gtaui as U

SOURCES = "shorts/45-objective-line/index.html + components/48-mission-hud/"
KINDS = ("line", "title")
ARRIVED, TARGETS = "Arrived", "Targets"          # the English defaults of the words it draws (the planner gives them in the video's language)
ACCENT = "#FF2E93"            # a Short's fallback accent (Game Hype's pink, motion_gtaui's fallback) - a 16:9 page paints __A__ itself
MAX_HOLD = 12.0               # on screen at most this long from its start when held (2-4 plain GTA shots of 2-3.5 s): fn.hold_max
SHORT_DUR = 4.5               # a Short's objective without "dur" / "until" in shorts.json: on screen this long
FEW = 1e-6

# geometry per canvas: "h" = 16:9 (1920 x 1080, hf_build pages), "v" = 9:16 (1080 x 1920, the Shorts engine) - output pixels
GEO = {
    "h": dict(W=1920, H=1080, x=96, y=64, obj=50, obj_min=34, maxw=800, lab=20, dist=26, dia=24, gap=16, pad=(18, 28, 20, 24),
              head_gap=10, tally=34, tally_lab=18, of=24, cell=(14, 22), tally_gap=12, chip_gap=14,
              t_lab=24, t_px=140, t_min=72, t_maxw=1100, t_y=268, scrim=(820, 300)),
    "v": dict(W=1080, H=1920, x=72, y=296, obj=70, obj_min=46, maxw=724, lab=30, dist=32, dia=32, gap=22, pad=(24, 36, 28, 32),
              head_gap=14, tally=46, tally_lab=26, of=32, cell=(20, 30), tally_gap=16, chip_gap=18,
              t_lab=30, t_px=150, t_min=84, t_maxw=792, t_y=600, scrim=(760, 380)),    # (t_y: under the panel - no overlap at the handoff)
}

# its own classes (prefix gtu-objective-), __A__ = the host style's accent; motion_gtaui puts them in the shared sheet (16:9), the
# Shorts device writes them on its page itself (short_objective)
CSS = """
.gtu-objective-card{position:absolute;opacity:0;border-radius:8px;color:#FFFFFF;white-space:nowrap;
  background:linear-gradient(100deg,rgba(30,25,28,.62) 0%,rgba(28,24,27,.57) 55%,rgba(28,24,27,.52) 100%);
  backdrop-filter:blur(22px) saturate(1.15);-webkit-backdrop-filter:blur(22px) saturate(1.15);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.17),inset 0 0 0 1px rgba(255,255,255,.08),0 1px 2px rgba(0,0,0,.25),0 14px 30px -12px rgba(0,0,0,.45)}
.gtu-objective-sheen{position:absolute;inset:0;border-radius:inherit;opacity:0;pointer-events:none;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.42),inset 0 0 0 1px rgba(255,255,255,.26)}
.gtu-objective-head{position:relative;display:flex;align-items:center;justify-content:space-between}
.gtu-objective-lab{font-family:'GTUB','GTUH',sans-serif;font-weight:600;line-height:1;text-transform:uppercase;
  letter-spacing:.36em;color:rgba(255,255,255,.9);white-space:nowrap}
.gtu-objective-dist{position:relative;flex:none;line-height:1}
.gtu-objective-dist b{position:absolute;top:0;white-space:nowrap;font-family:'GTUH','GTUB',sans-serif;font-weight:600;line-height:1;
  text-transform:uppercase;letter-spacing:.06em;color:rgba(255,255,255,.9);font-variant-numeric:tabular-nums}
.gtu-objective-dist b.a{opacity:0;color:#FFFFFF}
.gtu-objective-row{position:relative;display:flex;align-items:flex-start}
.gtu-objective-dia{flex:none;overflow:visible;transform-origin:50% 50%}
.gtu-objective-dia polygon{fill:rgba(255,255,255,0);stroke:#FFFFFF;stroke-width:2.6;stroke-linejoin:miter;stroke-dasharray:100;
  stroke-dashoffset:100}
.gtu-objective-lines{display:flex;flex-direction:column}
.gtu-objective-ln{display:block;white-space:nowrap;font-family:'GTUH','GTUB',sans-serif;font-weight:600;line-height:1.1;
  letter-spacing:.004em;color:#FFFFFF;text-shadow:0 1px 2px rgba(0,0,0,.3)}
.gtu-objective-kw{color:transparent;-webkit-background-clip:text;background-clip:text;background-repeat:no-repeat;
  background-image:linear-gradient(90deg,__A__ 0%,__A__ 43%,#FFFFFF 56%,#FFFFFF 100%);background-size:230% 100%;background-position:100% 0%;
  text-shadow:none;filter:drop-shadow(0 1px 1px rgba(0,0,0,.25))}
.gtu-objective-kw.r{background-image:linear-gradient(270deg,__A__ 0%,__A__ 43%,#FFFFFF 56%,#FFFFFF 100%);background-position:0% 0%}
.gtu-objective-card[dir=rtl] .gtu-objective-ln,.gtu-objective-lab[dir=rtl],.gtu-objective-tally .lab[dir=rtl]{letter-spacing:0}
.gtu-objective-tally{position:relative;display:flex;align-items:center;white-space:nowrap;opacity:0}
.gtu-objective-tg,.gtu-objective-cl{display:inline-flex;align-items:center}
.gtu-objective-tally .lab{font-family:'GTUB','GTUH',sans-serif;font-weight:600;line-height:1;text-transform:uppercase;letter-spacing:.2em;
  color:rgba(255,255,255,.78)}
.gtu-objective-num{display:inline-flex;font-family:'GTUH',sans-serif;font-weight:800;line-height:1;color:#FFFFFF;
  font-variant-numeric:tabular-nums}
.gtu-objective-dc{display:inline-block;height:1em;overflow:hidden;line-height:1}
.gtu-objective-ds{display:flex;flex-direction:column}
.gtu-objective-ds i{display:block;height:1em;font-style:normal;text-align:center}
.gtu-objective-of{font-family:'GTUH',sans-serif;font-weight:600;line-height:1;color:rgba(255,255,255,.7)}
.gtu-objective-cells{display:inline-flex;align-items:center}
.gtu-objective-cell{display:inline-block;border-radius:3px;background:rgba(255,255,255,.16)}
.gtu-objective-cell.on{background:__A__;box-shadow:0 0 10px __A__}
.gtu-objective-scrim{position:absolute;inset:0;opacity:0}
.gtu-objective-lock{position:absolute;inset:0}
.gtu-objective-tl{position:absolute;text-align:center;font-family:'GTUB','GTUH',sans-serif;font-weight:600;line-height:1;
  text-transform:uppercase;letter-spacing:.36em;padding-left:.36em;color:rgba(255,255,255,.9);text-shadow:0 2px 10px rgba(0,0,0,.45);
  white-space:nowrap;opacity:0}
.gtu-objective-tw{position:absolute;display:flex;justify-content:center;clip-path:inset(-80px -240px 0px -240px)}
.gtu-objective-tt{display:block;font-family:'GTUH','GTUB',sans-serif;font-weight:800;line-height:1;text-transform:uppercase;
  letter-spacing:.025em;white-space:nowrap;color:transparent;-webkit-background-clip:text;background-clip:text;background-repeat:no-repeat;
  background-image:linear-gradient(90deg,__A__ 0%,__A__ 43%,#FFFFFF 56%,#FFFFFF 100%);background-size:230% 100%;background-position:100% 0%;
  filter:drop-shadow(0 2px 2px rgba(0,0,0,.35)) drop-shadow(0 6px 20px rgba(0,0,0,.4))}
.gtu-objective-tt.r{background-image:linear-gradient(270deg,__A__ 0%,__A__ 43%,#FFFFFF 56%,#FFFFFF 100%);background-position:0% 0%}
.gtu-objective-tt[dir=rtl],.gtu-objective-tl[dir=rtl]{letter-spacing:0;padding-left:0}
.gtu-objective-tc{position:absolute;display:flex;justify-content:center}
.gtu-objective-v .gtu-objective-pc{transform:scale(1.4);transform-origin:0 0}
.gtu-objective-v .gtu-objective-pr{transform-origin:100% 0}
.gtu-objective-v .gtu-objective-tch{transform:scale(1.4);transform-origin:50% 0}
"""
FACES = []                    # (the shared faces are enough: Barlow Condensed 600 / 800 for the HUD, Inter for the labels)
_SHORT_FILES = ((U.HUD, 600), (U.HUD, 800), (U.BODY, "100 900"))      # the files a Short's page needs (short_objective copies them)

# its line for the 8 GTA planners (studio/styles.py _with_borrow adds it to their BORROWED DEVICES list; the integrator, 2026-11-23).
# at_word: a "title" kind's lockup starts on the title's first word (tplsync reads a "title" param as a heading)
PLANNER = ('  {{"type":"gta_ui_objective","text":"<the objective as the line says it, its keyword in [brackets]: Go to the [Vice '
           'City Marina]>","label":"<the region / mission as said, optional>","distance":"<as said, e.g. 1.4 mi - optional>",'
           '"arrive":"<the word you get there on, optional>","targets":"<n/of as said - optional>","targets_label":"<what is '
           'counted, in the video\'s language>","kind":"line|title","title":"<kind title only: the mission / place name as said>",'
           '"at_word":"<kind title: the title\'s first word; else the line\'s first word>"}} the game\'s own MISSION OBJECTIVE (a '
           'drawn recreation - its RECREATION chip comes by itself; every word in the video\'s language, numbers only as said) on the '
           'WHERE / HOW line that opens an entry (tips, secrets, money, day one, before you play, the map): at most one per entry, '
           'never two in a row, never where the footage already shows the game\'s own objective; it stays on through the next plain '
           'shots by itself')


def _k():
    """studio/gtakit.py: the hold, the word times and the game-tag frame every GTA device shares"""
    from studio import gtakit as K
    return K


# ================================================================================================ the planner's values
def _txt(v, n=120):
    """a text param as clean one-line text (None / a bool / a list / a dict = no text)"""
    if v is None or isinstance(v, (bool, list, tuple, dict, set)):
        return ""
    return re.sub(r"\s+", " ", str(v)).strip()[:n]


def _parts(text):
    """'Go to the [Vice City Marina]' -> [("Go to the", False), ("Vice City Marina", True)]: the bracketed words are the keyword(s);
    a bracket with no partner is dropped"""
    out = []
    for k, chunk in enumerate(re.split(r"\[([^\[\]]*)\]", str(text or ""))):
        chunk = " ".join(chunk.replace("[", " ").replace("]", " ").split())
        if chunk:
            out.append((chunk, bool(k % 2)))
    return out


def _plain(parts):
    return " ".join(c for c, _kw in parts)


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


# a distance's unit as the line says it: a letter first (any alphabet - "1,000 m" is no 1 with a unit ",000 m"), then letters,
# their combining marks (the vowel signs of Hindi / Bengali / Tamil / Thai: "किमी", "กิโลเมตร"), spaces, "." and the degree sign
# only - never "<", ">", "/" or a quote (2026-11-23, the review's must-fix 3: "1 a</script>" passed the old [^\d]{0,11} and ended
# the page's script; its verify: a letters-only class refused every unit with a vowel sign). UNIT only splits the number from
# its unit (a letter, then no digit); _unit_ok then checks every character - a list's unit ([1.4, "mi"]) the very same way
UNIT = r"[^\W\d_][^\d]{0,11}"


def _unit_ok(u):
    return 0 < len(u) <= 12 and unicodedata.category(u[0])[0] == "L" and all(
        unicodedata.category(c)[0] in "LM" or c in " .°" for c in u[1:])


def _dist(v):
    """the distance as the line says it -> (value, decimals, unit) or None: "1.4 mi" / "0,8 km" / "800 m" / 1.4 / [1.4, "mi"] - a
    unit that is not one (_unit_ok: letters, their marks, spaces, "." and "°" only) = no distance (left out, said)"""
    if v is None or v is False or v == "":
        return None
    unit = ""
    if isinstance(v, (list, tuple)) and v:
        v, unit = v[0], _txt(v[1] if len(v) > 1 else "", 10)
    if _finite(v):
        s = repr(float(v)) if isinstance(v, float) else str(int(v))
    else:
        s = _txt(v, 24)
    m = re.fullmatch(r"(\d{1,4})(?:[.,](\d{1,2}))?\s*(" + UNIT + r")?", s.strip())
    if not m:
        return None
    dec = len(m.group(2) or "")
    if isinstance(v, float) and dec and set(m.group(2)) == {"0"}:
        dec = 0                                          # (1.0 written as a float = 1)
    val = float(m.group(1) + ("." + m.group(2) if m.group(2) else ""))
    if not (0 < val <= 9999):
        return None
    unit = _txt(m.group(3) or unit, 10).strip()
    if unit and not _unit_ok(unit):                      # (a list's unit: the same check as the text's)
        return None
    return val, min(dec, 2), unit


def _frac(v, of_default=None, top=999):
    """a count as the line says it -> (n, of | None) or None: "3/10" / "3 of 10" / [3, 10] / 3 / {"n": 3, "of": 10}"""
    if v is None or v is False or v == "":
        return None
    if isinstance(v, dict):
        v = [v.get("n", v.get("count", v.get("lit"))), v.get("of", v.get("total"))]
    if isinstance(v, (list, tuple)):
        a, b = (list(v) + [None, None])[:2]
    elif _finite(v):
        a, b = v, None
    else:
        m = re.fullmatch(r"\s*(\d{1,3})\s*(?:/|of|de|von|di|sur|из|من)?\s*(\d{1,3})?\s*", _txt(v, 30), re.I)
        if not m:
            return None
        a, b = m.group(1), m.group(2)
    try:
        n = int(float(str(a).strip()))
        of = int(float(str(b).strip())) if b not in (None, "") else of_default
    except (TypeError, ValueError, OverflowError):
        return None
    if n < 0 or n > top or (of is not None and (of < 1 or of > top)):
        return None
    if of is not None and n > of:
        n = of
    return n, of


def _side(v):
    p = _txt(v, 20).lower().replace("_", "-").replace(" ", "-")
    return {"": "left", "l": "left", "tl": "left", "top-left": "left", "topleft": "left", "r": "right", "tr": "right",
            "top-right": "right", "topright": "right"}.get(p, p)


def _spec(who, text="", kind="line", title="", label="", distance=None, arrived=ARRIVED, arrive="", targets=None,
          targets_label=TARGETS, cells=None, cells_label="", chip="", pos="left"):
    """the call's values checked -> the spec dict, or None (nothing to draw - said why). A bad optional value falls back and says so"""
    say = lambda m: print(f"[{who}] {m}")                                       # noqa: E731
    kd = _txt(kind, 20).lower() or "line"
    kd = {"objective": "line", "hud": "line", "panel": "line", "card": "line", "mission": "title", "lockup": "title",
          "start": "title", "card_title": "title"}.get(kd, kd)
    if kd not in KINDS:
        say(f"kind {_txt(kind, 20)!r} unknown (line | title): line")
        kd = "line"
    tx, tt = _txt(text, 400), _txt(title, 60)                          # (a longer objective is cut at three lines - and said)
    parts = _parts(tx)
    if kd == "title" and not tt:
        if not parts:
            say("kind title with no title and no text: nothing drawn (it needs the title as the line says it)")
            return None
        say("kind title with no title: the objective panel only")
        kd = "line"
    if kd == "line" and not parts:
        say("no text (the objective as the line says it, its keyword in [brackets]): nothing drawn")
        return None
    d = _dist(distance)
    if distance not in (None, False, "") and d is None:
        say(f"distance {_txt(distance, 24) or distance!r} is not a distance as said (\"1.4 mi\", \"800 m\"): left out")
    tg = _frac(targets)
    if targets not in (None, False, "") and tg is None:
        say(f"targets {_txt(targets, 24) or targets!r} is not a count (\"3/10\", 3): left out")
    cl = _frac(cells, of_default=5, top=10)
    if cells not in (None, False, "") and cl is None:
        say(f"cells {_txt(cells, 24) or cells!r} is not a cell count (\"4/5\", 4; at most 10 cells): left out")
    ps = _side(pos)
    if ps not in ("left", "right"):
        say(f"pos {_txt(pos, 20)!r} unknown (left | right): left")
        ps = "left"
    arr = ARRIVED if arrived is None else _txt(arrived, 24)
    return {"kind": kd, "parts": parts, "text": _plain(parts), "kws": [c for c, kw in parts if kw], "title": tt,
            "label": _txt(label, 40), "dist": d, "arrived": arr, "arrive": _txt(arrive, 40), "targets": tg,
            "targets_label": _txt(targets_label, 24) or TARGETS, "cells": cl, "cells_label": _txt(cells_label, 24),
            "chip": _txt(chip, 60), "pos": ps}


# ================================================================================================ sizes (Python, never the page)
def _w(text, px, face=U.HUD, weight=600, ls=0.0):
    return U.text_w(text, px, face, weight, ls)


def _wrap(parts, px, maxw):
    """the objective's words (word, is-keyword) wrapped greedily into lines no wider than maxw at px"""
    words = [(w, kw) for c, kw in parts for w in c.split()]
    lines, cur = [], []
    for wd in words:
        if cur and _w(" ".join(x for x, _ in cur + [wd]), px, ls=0.004) > maxw:
            lines.append(cur)
            cur = [wd]
        else:
            cur = cur + [wd]
    if cur:
        lines.append(cur)
    return lines


def _fit_lines(parts, g, maxw):
    """(px, lines): one line when it fits at 86 % of the size or more, else two, else three - at the size's floor at the least;
    longer = cut to three lines (cut True)"""
    px0, lo = g["obj"], g["obj_min"]
    for most, floor in ((1, px0 * 0.86), (2, lo), (3, lo)):
        px = px0
        while px >= floor - FEW:
            ls = _wrap(parts, px, maxw)
            if len(ls) <= most and max(_w(" ".join(x for x, _ in ln), px, ls=0.004) for ln in ls) <= maxw + 0.5:
                return px, ls, False
            px -= 2
    ls = _wrap(parts, lo, maxw)
    if len(ls) > 3:                                                     # (cut: its third line ends in an ellipsis)
        w, kw = ls[2][-1]
        return lo, ls[:2] + [ls[2][:-1] + [(w + "…", kw)]], True
    return lo, ls, False


def _fmt(v, dec, mark="."):
    return f"{v:.{dec}f}".replace(".", mark)


def _num_at(ws, n, after):
    """when the narrator says the number n (3 = "three" = "3rd") after `after` - never the number of a game ("GTA 6")"""
    K = _k()
    target, prev = str(int(n)), ""
    for w, s, _e in ws:
        nw = K.norm(w)
        if s > after and prev not in ("gta", "auto", "theft", "gtavi") and _isnum(re.sub(r"'s$", "", nw), target):
            return s
        prev = nw
    return None


def _isnum(w, target):
    m = re.fullmatch(r"(\d+)(?:st|nd|rd|th)?", w)
    return (m.group(1) == target) if m else _k().NUMW.get(w) == target


def _uni(w):
    """a word as the Unicode matcher compares it: case-folded, accents off, letters / digits of ANY alphabet only ("Île" = "ile",
    "المرسى" stays itself) - gtakit.norm keeps a-z / 0-9 only, so an Arabic or accented keyword never found its word"""
    s = unicodedata.normalize("NFKD", str(w or "").casefold())
    return re.sub(r"[\W_]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def _said(ws, text, after):
    """when the narrator says `text` (a word, a phrase: its first content words) after `after`; None = not said. gtakit's matcher
    first (numbers either way, plurals), then the Unicode one for a line in another alphabet / with accents"""
    if not str(text or "").strip():
        return None
    K = _k()
    t = K.first_said(ws, text, after, loose=True)
    if t is not None:
        return t
    keys = [k for k in (_uni(x) for x in str(text).split()) if k and k not in K.STOP][:2]
    for w, s, _e in ws:
        n = _uni(w)
        if s > after + 0.05 and n and any(n == k or (min(len(n), len(k)) >= 4 and (n.startswith(k) or k.startswith(n))) for k in keys):
            return s
    return None


def _times(ws, keys, first, last, gap=0.3, lead=0.08):
    """one time per step, in order, each ON its word (gtakit.times' rule, with _said: any alphabet) - a step whose word is not said
    between first and last is spread evenly between them, never closer than gap to the one before"""
    end = max(first, last)
    step = min(0.62, max(0.22, (end - first) / max(1, len(keys))))
    out, prev = [], first - 0.3
    for k, key in enumerate(keys):
        t = _said(ws, key, prev) if key else None
        t = t - lead if t is not None and first - 0.05 <= t - lead <= end else first + k * step
        t = max(t, prev + gap)
        out.append(round(t, 3))
        prev = t
    return out


def _layout(sp, g, left_x, right_x, y0, maxw, mark):
    """the objective panel's boxes, sizes and rows (output px) for spec sp on canvas g: its left edge at left_x (pos left) or its
    right edge at right_x (pos right), its top at y0; maxw = the widest objective line"""
    pt, pr, pb, pl = g["pad"]
    px, lines, cut = _fit_lines(sp["parts"], g, maxw)
    lh = round(px * 1.1)
    rtl = U.rtl(sp["text"])
    widths = [_w(" ".join(x for x, _ in ln), px, ls=0.004) for ln in lines]
    lab_px, dist_px = g["lab"], g["dist"]
    lab_w = _w(sp["label"].upper(), lab_px, U.BODY, 600, 0.0 if U.rtl(sp["label"]) else 0.36) if sp["label"] else 0.0
    dist_txt, dist_w = [], 0.0
    if sp["dist"]:
        v, dec, unit = sp["dist"]
        u = (" " + unit.upper()) if unit else ""
        dist_txt = [_fmt(v, dec, mark) + u, _fmt(0, dec, mark) + u] + ([sp["arrived"].upper()] if sp["arrived"] else [])
        dist_w = max(_w(s, dist_px, U.HUD, 600, 0.06) for s in dist_txt)
    head = bool(sp["label"] or sp["dist"])
    head_h = max(lab_px if sp["label"] else 0, dist_px if sp["dist"] else 0)
    tally, tally_h = [], 0
    if sp["targets"]:
        n, of = sp["targets"]
        tl_w = _w(sp["targets_label"].upper(), g["tally_lab"], U.BODY, 600, 0.0 if U.rtl(sp["targets_label"]) else 0.2)
        dig = max(_w(c, g["tally"], U.HUD, 800) for c in "0123456789")
        of_w = _w(f"/{of}", g["of"], U.HUD, 600) + g["of"] * 0.18 if of is not None else 0.0
        tally.append(("targets", tl_w + g["tally"] * 0.3 + dig * len(str(n)) + of_w))
        tally_h = max(tally_h, g["tally"])
    if sp["cells"]:
        lit, of = sp["cells"]
        cw, ch = g["cell"]
        cl_w = (_w(sp["cells_label"].upper(), g["tally_lab"], U.BODY, 600, 0.0 if U.rtl(sp["cells_label"]) else 0.2) + g["tally"] * 0.3
                if sp["cells_label"] else 0.0)
        tally.append(("cells", cl_w + of * cw + (of - 1) * round(cw * 0.36)))
        tally_h = max(tally_h, ch)
    tally_w = sum(w_ for _n, w_ in tally) + g["tally"] * 0.8 * (len(tally) - 1) if tally else 0.0
    body_w = g["dia"] + g["gap"] + max(widths)
    head_w = lab_w + (g["gap"] * 2.5 if sp["label"] and sp["dist"] else 0) + dist_w
    inner = max(body_w, head_w, tally_w)
    pw = round(pl + inner + pr + 6)                                   # (+6: the page's own measure may round up a little)
    ph = round(pt + (head_h + g["head_gap"] if head else 0) + lh * len(lines) + (g["tally_gap"] + tally_h if tally else 0) + pb)
    left = round(left_x) if sp["pos"] == "left" else round(right_x - pw)
    return {"px": px, "lines": lines, "widths": widths, "cut": cut, "lh": lh, "rtl": rtl, "lab_px": lab_px, "dist_px": dist_px,
            "dist_txt": dist_txt, "head_h": head_h, "tally": tally, "tally_h": tally_h, "tally_w": tally_w, "w": pw, "h": ph,
            "x": left, "y": round(y0), "top_body": pt + (head_h + g["head_gap"] if head else 0), "pad": g["pad"],
            "box": (left, round(y0), left + pw, round(y0) + ph)}


def _below(g, ty, L):
    """the title lockup's top: its place on the canvas, or lower - under the objective panel and its chip, so the two never cross
    at the handoff"""
    return ty if L is None else max(ty, L["y"] + L["h"] + g["chip_gap"] + 60)


def _title_geo(sp, g, cx, span, ty):
    """the mission-title lockup's sizes: the title fitted to t_maxw (never wider than the row it is centred in), its rows centred on
    cx in a row `span` px wide, the label's top at ty"""
    tt = sp["title"]
    rtl = U.rtl(tt)
    px = U.fit(tt.upper(), min(g["t_maxw"], span - 2 * g["x"]), g["t_px"], min_px=g["t_min"], face=U.HUD, weight=800,
               ls=0.0 if rtl else 0.025) or g["t_min"]
    lab_px = g["t_lab"]
    y_title = ty + (lab_px + 12 if sp["label"] else 0)
    th = round(px * 1.04)
    y_chip = y_title + th + 24
    return {"px": px, "rtl": rtl, "lab_px": lab_px, "ty": round(ty), "y_title": round(y_title), "th": th, "y_chip": round(y_chip),
            "x0": round(cx - span / 2), "span": round(span), "cx": cx,
            "box": (cx - min(g["t_maxw"], span) / 2, ty, cx + min(g["t_maxw"], span) / 2, y_chip + 34)}


def _title_html(sp, g, T):
    """the mission-title lockup: the scrim (its own shot's wash), the label, the big title in its rise mask, its honesty chip"""
    sw, sh = g["scrim"]
    scy = (T["ty"] + T["y_title"] + T["th"]) / 2
    row = f'left:{T["x0"]}px;width:{T["span"]}px'
    out = [f'<div class="gtu-objective-scrim" style="background:radial-gradient(ellipse {sw}px {sh}px at {T["cx"]:.0f}px {scy:.0f}px,'
           f'rgba(6,6,10,.45) 0%,rgba(6,6,10,.26) 46%,rgba(6,6,10,0) 100%)"></div><div class="gtu-objective-lock">']
    if sp["label"]:
        d = ' dir="rtl"' if U.rtl(sp["label"]) else ""
        out.append(f'<div class="gtu-objective-tl"{d} style="{row};top:{T["ty"]}px;font-size:{T["lab_px"]}px">{U.esc(sp["label"])}</div>')
    d = ' dir="rtl"' if T["rtl"] else ""
    out.append(f'<div class="gtu-objective-tw" style="{row};top:{T["y_title"]}px;height:{T["th"]}px">'
               f'<div class="gtu-objective-tt{" r" if T["rtl"] else ""}"{d} style="font-size:{T["px"]}px">{U.esc(sp["title"])}</div></div>')
    out.append(f'<div class="gtu-objective-tc" style="{row};top:{T["y_chip"]}px">'
               + U.chip(sp["chip"], cls="gtu-objective-tch", style="position:relative") + "</div></div>")
    return "".join(out)


def _digits(n, px):
    """our digit strip (motion.big_stat_roll's .dcol / .dstrip, in our classes): one rolling column per digit -> (html, [(column,
    steps)]) - column k lands on its digit after one full turn (steps = 10 + the digit)"""
    cols, steps = [], []
    for j, c in enumerate(str(int(n))):
        st = 10 + int(c)
        cols.append(f'<span class="gtu-objective-dc d{j}"><span class="gtu-objective-ds">'
                    + "".join(f"<i>{k % 10}</i>" for k in range(st + 1)) + "</span></span>")
        steps.append((j, st))
    return f'<span class="gtu-objective-num" dir="ltr" style="font-size:{px}px">{"".join(cols)}</span>', steps


def _kw_runs(lines):
    """the keyword runs of the wrapped lines, in order: consecutive keyword words of one line = one sweep span"""
    out = []
    for ln in lines:
        run = []
        for w, kw in list(ln) + [("", False)]:
            if kw:
                run.append(w)
            elif run:
                out.append(" ".join(run))
                run = []
    return out


def _panel_html(sp, L, g):
    """the objective panel + its honesty chip under it. Every size, line break and height is Python's (L); its width is the
    browser's own shrink-to-fit of those nowrap rows (another alphabet's fallback font is narrower than the estimate: no empty band),
    anchored at its corner's edge - left (pos left) or right (pos right)"""
    pt, pr, pb, pl = L["pad"]
    rtl, right = L["rtl"], sp["pos"] == "right"
    edge = f"right:{g['W'] - L['x'] - L['w']}px" if right else f"left:{L['x']}px"
    d = ' dir="rtl"' if rtl else ""
    out = [f'<div class="gtu-objective-card"{d} style="{edge};top:{L["y"]}px;height:{L["h"]}px;padding-top:{pt}px;padding-bottom:{pb}px;'
           f'padding-inline-start:{pl}px;padding-inline-end:{pr}px"><div class="gtu-objective-sheen"></div>']
    if sp["label"] or sp["dist"]:
        row = []
        if sp["label"]:
            dl = ' dir="rtl"' if U.rtl(sp["label"]) else ' dir="ltr"' if rtl else ""
            row.append(f'<div class="gtu-objective-lab"{dl} style="font-size:{L["lab_px"]}px">{U.esc(sp["label"])}</div>')
        else:
            row.append("<i></i>")                                        # (the readout keeps its end side)
        if sp["dist"]:
            fs = f'{"left" if rtl else "right"}:0;font-size:{L["dist_px"]}px'
            dw = max(_w(s, L["dist_px"], U.HUD, 600, 0.06) for s in L["dist_txt"])
            row.append(f'<div class="gtu-objective-dist" dir="ltr" style="width:{dw + 2:.0f}px;height:{L["dist_px"]}px">'
                       f'<b class="n" style="{fs}">{U.esc(L["dist_txt"][0])}</b>'
                       + (f'<b class="a" style="{fs}">{U.esc(sp["arrived"].upper())}</b>' if sp["arrived"] else "") + "</div>")
        out.append(f'<div class="gtu-objective-head" style="height:{L["head_h"]}px;margin-bottom:{g["head_gap"]}px;gap:{g["gap"] * 2.5:.0f}px">'
                   f'{"".join(row)}</div>')
    dia, lh, px = g["dia"], L["lh"], L["px"]
    lines, k = [], 0
    for i, ln in enumerate(L["lines"]):
        html, run = [], []
        for w, kw in list(ln) + [("", False)]:
            if kw:
                run.append(w)
                continue
            if run:
                html.append(f'<span class="gtu-objective-kw k{k}{" r" if rtl else ""}">{U.esc(" ".join(run))}</span>')
                k += 1
                run = []
            if w:
                html.append(U.esc(w))
        lines.append(f'<div class="gtu-objective-ln l{i}" style="font-size:{px}px;height:{lh}px">{" ".join(html)}</div>')
    out.append(f'<div class="gtu-objective-row" style="gap:{g["gap"]}px"><svg class="gtu-objective-dia" viewBox="0 0 32 32" '
               f'style="width:{dia}px;height:{dia}px;margin-top:{(lh - dia) / 2:.0f}px"><polygon points="16,1.5 30.5,16 16,30.5 1.5,16" '
               f'pathLength="100"/></svg><div class="gtu-objective-lines">{"".join(lines)}</div></div>')
    if L["tally"]:
        bits, gp = [], f'gap:{g["tally"] * 0.3:.0f}px'
        for what, _w_ in L["tally"]:
            if what == "targets":
                n, of = sp["targets"]
                num, _st = _digits(n, g["tally"])
                lab = sp["targets_label"]
                dl = ' dir="rtl"' if U.rtl(lab) else ""
                bits.append(f'<span class="gtu-objective-tg" style="{gp}"><b class="lab"{dl} style="font-size:{g["tally_lab"]}px">{U.esc(lab)}</b>'
                            f'<span dir="ltr" style="display:inline-flex;align-items:center;gap:{g["of"] * 0.18:.0f}px">{num}'
                            + (f'<em class="gtu-objective-of" style="font-size:{g["of"]}px;font-style:normal">/{of}</em>' if of is not None else "")
                            + "</span></span>")
            else:
                lit, of = sp["cells"]
                cw, ch = g["cell"]
                lab = sp["cells_label"]
                dl = ' dir="rtl"' if U.rtl(lab) else ""
                cells = "".join(f'<i class="gtu-objective-cell c{i}{" on" if i < lit else ""}" style="width:{cw}px;height:{ch}px;'
                                f'margin-left:{0 if i == 0 else round(cw * 0.36)}px"></i>' for i in range(of))
                bits.append(f'<span class="gtu-objective-cl" style="{gp}">'
                            + (f'<b class="lab"{dl} style="font-size:{g["tally_lab"]}px">{U.esc(lab)}</b>' if lab else "")
                            + f'<span class="gtu-objective-cells" dir="ltr">{cells}</span></span>')
        out.append(f'<div class="gtu-objective-tally" style="height:{L["tally_h"]}px;margin-top:{g["tally_gap"]}px;gap:{g["tally"] * 0.8:.0f}px">'
                   f'{"".join(bits)}</div>')
    out.append("</div>")
    cy = L["y"] + L["h"] + g["chip_gap"]
    out.append(U.chip(sp["chip"], cls="gtu-objective-pc" + (" gtu-objective-pr" if right else ""), style=f"{edge};top:{cy}px"))
    return "".join(out)


def _draw(js, sid, sp, g, L, t0, end, own_cut, cuts, ws, T=None, mark="."):
    """the timeline of one objective device - literal tl calls, numeric times, named eases (nothing made at runtime) - into js ->
    its step times ({"panel": ...} when the objective panel is drawn). sid = "#<eid>"; own_cut = its own shot's cut (the title
    lockup and its scrim never go past it); cuts = the cuts it stays on through; ws = [(word, start, end)] said while it is on"""
    st = {"in": round(t0, 3)}
    a2 = t0
    if sp["kind"] == "title":                                           # ---- the mission-title lockup, then the handoff
        rtl = T["rtl"]
        js.append(f'tl.fromTo("{sid} .gtu-objective-scrim",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power2.out"}},{t0:.3f});')
        if sp["label"]:
            js.append(f'tl.fromTo("{sid} .gtu-objective-tl",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:0.5,ease:"expo.out"}},'
                      f'{t0:.3f});')
        js.append(f'tl.fromTo("{sid} .gtu-objective-tt",{{yPercent:108}},{{yPercent:0,duration:0.5,ease:"expo.out"}},{t0 + 0.14:.3f});'
                  f'tl.set("{sid} .gtu-objective-tw",{{clipPath:"none"}},{t0 + 0.7:.3f});'
                  f'tl.fromTo("{sid} .gtu-objective-tch",{{opacity:0}},{{opacity:1,duration:0.2,ease:"power1.out"}},{t0 + 0.2:.3f});')
        tw = _said(ws, sp["title"], t0 - 0.1)
        tt = min(max((tw - 0.08) if tw is not None else t0 + 0.6, t0 + 0.5), t0 + 1.4)
        p0, p1 = ("0% 0%", "100% 0%") if rtl else ("100% 0%", "0% 0%")
        js.append(f'tl.fromTo("{sid} .gtu-objective-tt",{{backgroundPosition:"{p0}"}},{{backgroundPosition:"{p1}",duration:0.45,'
                  f'ease:"power2.inOut"}},{tt:.3f});')
        st["title_sweep"] = round(tt, 3)
        th = None
        if sp["parts"]:                                                 # the handoff ON the objective's first word - once the title
            to = _said(ws, sp["text"], t0 - 0.1)                        # has been read (its sweep + 0.55 s, 1.2 s at the least: a word
            th = to - 0.1 if to is not None else t0 + 2.0               # said before that = then), its lockup gone before its own
            th = min(max(th, tt + 0.55, t0 + 1.2), own_cut - 0.42)      # shot's cut, the panel ~1 s on screen - else the title alone
            if th < t0 + 0.9 or end - th < 1.0:
                print(f"[gta_ui_objective] the shot is too short for the handoff to the objective ({own_cut - t0:.2f} s on its shot): "
                      "the title card only")
                th = None
        if th is None:                                                  # the title card alone: it belongs to its own shot
            js.append(f'tl.set("{sid} .gtu-objective-lock",{{opacity:0}},{own_cut:.3f});'
                      f'tl.set("{sid} .gtu-objective-scrim",{{opacity:0}},{own_cut:.3f});')
            return st
        js.append(f'tl.to("{sid} .gtu-objective-tt",{{backgroundPosition:"{p0}",duration:0.3,ease:"power2.inOut"}},{th - 0.3:.3f});'
                  f'tl.fromTo("{sid} .gtu-objective-tw",{{opacity:1,y:0}},{{opacity:0,y:-16,duration:0.3,ease:"power2.in"}},{th:.3f});'
                  f'tl.to("{sid} .gtu-objective-tch",{{opacity:0,duration:0.2,ease:"power1.in"}},{th:.3f});'
                  f'tl.to("{sid} .gtu-objective-scrim",{{opacity:0,duration:0.4,ease:"power2.in"}},{th:.3f});'
                  f'tl.set("{sid} .gtu-objective-lock",{{opacity:0}},{th + 0.42:.3f});'
                  f'tl.set("{sid} .gtu-objective-scrim",{{opacity:0}},{th + 0.42:.3f});')
        if sp["label"]:
            js.append(f'tl.to("{sid} .gtu-objective-tl",{{opacity:0,duration:0.3,ease:"power2.in"}},{th:.3f});')
        st["handoff"] = round(th, 3)
        a2 = th + 0.05
    # ---- the objective panel: it wipes open from its corner's edge, the label, the diamond draws, the line wipes in
    rtl, right = L["rtl"], sp["pos"] == "right"
    card = f"{sid} .gtu-objective-card"
    shut = "inset(-60px -60px -60px 100% round 8px)" if right else "inset(-60px 100% -60px -60px round 8px)"
    js.append(f'tl.fromTo("{card}",{{opacity:0}},{{opacity:1,duration:0.18,ease:"power1.out"}},{a2:.3f});'
              f'tl.fromTo("{card}",{{clipPath:"{shut}",x:{24 if right else -24}}},{{clipPath:"inset(-60px -60px -60px -60px round 8px)",x:0,'
              f'duration:0.45,ease:"expo.out"}},{a2:.3f});'
              f'tl.fromTo("{sid} .gtu-objective-pc",{{opacity:0}},{{opacity:1,duration:0.2,ease:"power1.out"}},{a2 + 0.12:.3f});')
    if sp["label"]:
        js.append(f'tl.fromTo("{sid} .gtu-objective-lab",{{opacity:0,x:{14 if rtl else -14}}},{{opacity:1,x:0,duration:0.45,ease:"expo.out"}},'
                  f'{a2 + 0.16:.3f});')
    js.append(f'tl.fromTo("{sid} .gtu-objective-dia polygon",{{strokeDashoffset:100}},{{strokeDashoffset:0,duration:0.32,ease:"power2.out"}},'
              f'{a2 + 0.24:.3f});')
    w0 = "inset(-20px -20px -20px 100%)" if rtl else "inset(-20px 100% -20px -20px)"
    for i in range(len(L["lines"])):
        js.append(f'tl.fromTo("{sid} .gtu-objective-ln.l{i}",{{clipPath:"{w0}"}},{{clipPath:"inset(-20px -20px -20px -20px)",duration:0.5,'
                  f'ease:"power3.out"}},{a2 + 0.3 + 0.08 * i:.3f});')
    st["panel"] = round(a2, 3)
    lo = a2 + 0.3                                                       # (no step before the panel is there)
    # the arrival: ON its word, else the latest cut it stays on through that leaves ARRIVED a moment on screen, else before its end
    ta = None
    if sp["arrive"]:
        tw = _said(ws, sp["arrive"], a2 + 1.0)
        if tw is not None and a2 + 1.2 <= tw - 0.05 <= end - 0.55:
            ta = tw - 0.05
    if ta is None:
        cand = [c for c in cuts if c - a2 >= 1.8 and end - c >= 1.2]
        ta = cand[-1] if cand else (end - 1.0 if end - 1.0 - a2 >= 1.6 else None)
    # the keyword(s): each sweeps into the accent ON its word (after the line is in, before the arrival)
    keys = _kw_runs(L["lines"])
    if keys:
        last = (ta - 0.3) if ta is not None else end - 0.9
        tks = [round(max(lo, min(x, end - 0.6)), 3) for x in _times(ws, keys, a2 + 0.55, max(last, a2 + 0.6))]
        q0, q1 = ("0% 0%", "100% 0%") if rtl else ("100% 0%", "0% 0%")
        for j, tk in enumerate(tks):
            js.append(f'tl.fromTo("{sid} .gtu-objective-kw.k{j}",{{backgroundPosition:"{q0}"}},{{backgroundPosition:"{q1}",duration:0.5,'
                      f'ease:"power2.inOut"}},{tk:.3f});')
        st["keywords"] = tks
    # the tally row: it comes in with the targets' roll ON their number word (our digit strip - never a "0" waiting for it), the
    # cells boot up one by one after it
    if L["tally"]:
        tr = None
        if sp["targets"]:
            tn = _num_at(ws, sp["targets"][0], a2 + 0.2)
            tr = round(max(lo, min(max(tn - 0.06 if tn is not None else a2 + 0.75, a2 + 0.62), end - 0.8)), 3)
        t_tally = round(tr - 0.12, 3) if tr is not None else a2 + 0.5
        js.append(f'tl.fromTo("{sid} .gtu-objective-tally",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.3,ease:"power2.out"}},{t_tally:.3f});')
        if sp["targets"]:
            n, _of = sp["targets"]
            for j, steps in _digits(n, g["tally"])[1]:
                js.append(f'tl.fromTo("{sid} .gtu-objective-dc.d{j} .gtu-objective-ds",{{y:0}},{{y:{-steps * g["tally"]},duration:'
                          f'{0.55 + 0.08 * j:.2f},ease:"expo.out"}},{tr:.3f});')
            st["targets"] = tr
        if sp["cells"]:
            for i in range(sp["cells"][0]):
                js.append(f'tl.fromTo("{sid} .gtu-objective-cell.c{i}",{{opacity:0.18}},{{opacity:1,duration:0.12,ease:"power1.out"}},'
                          f'{t_tally + 0.2 + 0.07 * i:.3f});')
    # the distance: in after the panel, counts down (our own driver: ONE literal tween, its text a pure function of the time) and
    # swaps to the arrival word
    if sp["dist"]:
        v, dec, unit = sp["dist"]
        js.append(f'tl.fromTo("{sid} .gtu-objective-dist",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power2.out"}},{a2 + 0.9:.3f});')
        c0 = a2 + 1.2
        c1 = ((ta - 0.3) if sp["arrived"] else ta) if ta is not None else end - 0.5
        if c1 - c0 < 0.4:
            c0 = max(a2 + 0.95, c1 - 0.4)
        if c1 - c0 >= 0.3:
            m = 10 ** dec
            tail = U.js((" " + unit.upper()) if unit else "")                    # (U.js: a text in the page's script never ends it)
            rep = f".replace(\".\",{U.js(mark)})" if mark != "." else ""
            js.append(f'(function(){{var e=document.querySelector("{sid} .gtu-objective-dist .n"),o={{v:{v:g}}};tl.fromTo(o,{{v:{v:g}}},'
                      f'{{v:0,duration:{c1 - c0:.3f},ease:"none",onUpdate:function(){{e.textContent=(Math.max(0,Math.ceil(o.v*{m}-1e-6))/{m})'
                      f'.toFixed({dec}){rep}+{tail};}}}},{c0:.3f});}})();')
            st["count"] = [round(c0, 3), round(c1, 3)]
        if ta is not None and sp["arrived"]:
            js.append(f'tl.to("{sid} .gtu-objective-dist .n",{{opacity:0,duration:0.1,ease:"power1.in"}},{ta - 0.1:.3f});'
                      f'tl.fromTo("{sid} .gtu-objective-dist .a",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.28,ease:"expo.out"}},{ta:.3f});')
    if ta is not None:                                                  # arrival: the diamond fills + pops, the hairline's one sheen
        js.append(f'tl.fromTo("{sid} .gtu-objective-dia polygon",{{fill:"rgba(255,255,255,0)"}},{{fill:"rgba(255,255,255,1)",duration:0.12,'
                  f'ease:"power2.out"}},{ta:.3f});'
                  f'tl.fromTo("{sid} .gtu-objective-dia",{{scale:1}},{{scale:1.3,duration:0.08,ease:"power2.out"}},{ta:.3f});'
                  f'tl.to("{sid} .gtu-objective-dia",{{scale:1,duration:0.16,ease:"back.out(1.5)"}},{ta + 0.08:.3f});'
                  f'tl.fromTo("{sid} .gtu-objective-sheen",{{opacity:0}},{{opacity:1,duration:0.12,ease:"power2.out"}},{ta + 0.04:.3f});'
                  f'tl.to("{sid} .gtu-objective-sheen",{{opacity:0,duration:0.18,ease:"power2.in"}},{ta + 0.16:.3f});')
        st["arrive"] = round(ta, 3)
    return st


def _mark(lang=None):
    """the decimal mark of the page's language (studio/vlang.py: "," in French / Spanish / German ...), "." when it cannot tell"""
    try:
        from studio import vlang as VL
        return VL.seps(lang)[1] or "."
    except Exception:                                    # noqa: BLE001 - a number is never a failed render
        return "."


def _box_corner(box):
    """the game tag's corner on a shot whose device draws into `box`: the OTHER top corner when the box reaches one of the tag's
    spots (gtakit.TAG_ZONES), None when it reaches neither (the tag stays where the plan puts it)"""
    K = _k()
    ov = lambda z: max(0.0, min(box[2], z[2]) - max(box[0], z[0])) * max(0.0, min(box[3], z[3]) - max(box[1], z[1]))   # noqa: E731
    tl, tr = ov(K.TAG_ZONES["tl"]), ov(K.TAG_ZONES["tr"])
    return "tl" if tr > tl else "tr" if tl > tr else None


# ================================================================================================ 16:9: the template
def gta_ui_objective(ctx, t0, dur, text="", kind="line", title="", label="", distance=None, arrived=ARRIVED, arrive="", targets=None,
                     targets_label=TARGETS, cells=None, cells_label="", chip="", pos="left", hold="auto", bg=None):
    """Ported from gta-components shorts/45-objective-line/index.html + components/48-mission-hud/ (https://github.com/echris6/gta-components,
    commit 81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: our own 16:9 layout
    of the objective line + mission HUD - Python params, our fonts and the host accent, each step on its word, our digit strip and CSS
    cells, no crosshair / lock-on / comet / explosion.

    MISSION OBJECTIVE - the game's own "what to do next" line, drawn (a recreation: the RECREATION · NOT REAL GAMEPLAY chip is always
    on) over the shot's own moving footage, on the WHERE / HOW line that opens an entry:
      text           the objective as the line says it, in the video's language, its keyword in [brackets]: "Go to the [Vice City
                     Marina]" - the keyword sweeps into the host style's accent ON its spoken word (several [..] = several sweeps)
      kind           line (default): the objective panel top-left | title: the mission-title lockup first - label over a big condensed
                     `title` (the accent on the title), and ON the objective's first word (once the title has been read) it drains and
                     clears and the panel takes over (no text: the title card alone, for its own shot only)
      title          kind title: the mission / place name as the line says it ("Vice City") - plan it with "at_word" = the title's
                     first word: the renderer reads a "title" as a heading, so without it the template starts on the objective's words
      label          the wide-tracked label over the objective (a region, "Mission 3" ... as said; "" = none)
      distance       as the line says it ("1.4 mi", "800 m"; none = no readout): it counts down to 0 and swaps to `arrived`
      arrived        the arrival word in the video's language ("Arrived"; "" = the readout keeps its last number)
      arrive         the word the arrival lands on (the diamond fills, the hairline catches a sheen, ARRIVED); not said / none: the
                     latest cut it stays on through that leaves ARRIVED a moment on screen, else ~1 s before its end
      targets        targets left as the line says them ("3/10", 3): our digit strip rolls in ON the number word; targets_label =
                     its word ("Targets"; "Stashes" ...)
      cells          a cell gauge ("4/5": 4 lit of 5, at most 10): the cells boot up one by one; cells_label = its word ("" = none)
      chip           the honesty chip's words in the video's language ("" = RECREATION · NOT REAL GAMEPLAY)
      pos            left (default) | right: the panel's corner - the game tag goes to the other top corner
      hold           "auto": it stays on through the next plain footage cuts (at most MAX_HOLD s), out 0.4 s after the last one
      bg             the shot's own footage (the renderer fills it): no footage under it = nothing drawn (never a HUD on a bare card)
    A missing text (kind line) or a missing title and text (kind title) draws nothing and says why; any other bad value falls back."""
    K = _k()
    h = K.hold(hold, t0, dur)
    sp = _spec("gta_ui_objective", text, kind, title, label, distance, arrived, arrive, targets, targets_label, cells, cells_label, chip, pos)
    if sp is None:
        return None
    if not bg:
        print("[gta_ui_objective] no footage under it (bg: the shot's own clip): nothing drawn - a HUD always sits on moving footage")
        return None
    g = GEO["h"]
    mark = _mark()
    end = t0 + dur
    L = _layout(sp, g, g["x"], g["W"] - g["x"], g["y"], g["maxw"], mark) if sp["parts"] else None
    T = _title_geo(sp, g, g["W"] / 2, g["W"], _below(g, g["t_y"], L)) if sp["kind"] == "title" else None
    eid = ctx.uid("gtuo")
    sid = f"#{eid}"
    js = []
    st = _draw(js, sid, sp, g, L, t0, end, h.cut, list(h.cuts) if h else [], K.said(ctx, t0, dur), T, mark)
    html = (_title_html(sp, g, T) if T else "") + (_panel_html(sp, L, g) if "panel" in st else "")
    if "panel" in st and L["cut"]:
        print(f"[gta_ui_objective] the objective is too long for three lines at {L['px']} px: cut - shorten it ({sp['text'][:60]!r})")
    K.frame(ctx, K.OVER, corner=_box_corner(L["box"]) if "panel" in st else None)   # its corner taken: the game tag goes to the other
    ctx.clip(html, t0, dur, 20, cls="gtu-objective gtu-objective-h", eid=eid)
    ctx.js.append(U.script("".join(js)))
    K.exit(ctx, sid, h, t0, dur)
    ctx._gtu_objective = dict(st, box=L["box"] if "panel" in st else None, title_box=T["box"] if T else None)   # (the selftest reads them)
    return eid


gta_ui_objective.hold_max = MAX_HOLD                                    # (hf_build: gtakit.span's `most` - on screen at most that long)


# ================================================================================================ 9:16: the Shorts device `objective`
def short_objective(D, t, dur=None, text="", kind="line", title="", label="", distance=None, arrived=ARRIVED, arrive="", targets=None,
                    targets_label=TARGETS, cells=None, cells_label="", chip="", pos="left", accent=None, **_):
    """Ported from gta-components shorts/45-objective-line/index.html + components/48-mission-hud/ (https://github.com/echris6/gta-components,
    commit 81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the Shorts device
    `objective` - our own 9:16 drawing of it, steps on their words, the Short's accent, our fonts, no crosshair / lock-on / comet.

    The Shorts device `objective` (studio.shortstyles.DEVICES["objective"] once registered - SHORTS below): gta_ui_objective's
    objective panel / mission-title lockup at phone scale, top-left inside the Shorts safe zone (x 72-936, from y 296; a bars / window
    layout: inside its picture). Keys = gta_ui_objective's (text, kind, title, label, distance, arrived, arrive, targets,
    targets_label, cells, cells_label, chip, pos) + accent (default: shorts.json "accent", else ACCENT); "at" / "t" = when it comes on
    (a word or seconds), "dur" / "until" = how long (default SHORT_DUR s). The arrival (no `arrive` word said) lands on the latest cut
    it covers that leaves ARRIVED a moment on screen, else ~1 s before it goes.
      {"type": "objective", "at": "Go", "text": "Go to the [Vice City Marina]", "label": "Leonida", "distance": "1.4 mi", "arrive": "there"}
      {"type": "objective", "at": "Vice", "kind": "title", "title": "Vice City", "label": "Leonida", "text": "Take the [highway] downtown",
       "until": "exit"}"""
    sp = _spec("objective", text, kind, title, label, distance, arrived, arrive, targets, targets_label, cells, cells_label, chip, pos)
    if sp is None:
        return None
    try:
        t = float(t)
        if not math.isfinite(t):
            raise ValueError
    except (TypeError, ValueError):
        print(f"[objective] t {t!r} is no time: nothing drawn")
        return None
    total = float(getattr(D, "total", None) or 1e9)
    try:
        from studio import shortdevices as SD                           # (its own shorts.json dict: "dur" given or not, "until")
        dur = SD._dur(D, "objective", t, dur if dur is not None else SHORT_DUR, SHORT_DUR)
    except (Exception, SystemExit) as e:                                # noqa: BLE001 - an "until" word never said (studio.shorts.when
        print(f"[objective] its length could not be read ({e}): {SHORT_DUR:g} s")   # stops with SystemExit), no shortdevices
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
    x0 = ax + (g["x"] if not ax else 40)                                # (the Shorts safe zone x 72-936 of a full frame: its right
    x1 = ax + aw - (g["W"] - 936 if not ax else 40)                     #  side is the platform's own buttons)
    y0 = g["y"] if not ay else ay + 60
    pt, pr, pb, pl = g["pad"]
    maxw = max(120, min(g["maxw"], x1 - x0 - pl - pr - g["dia"] - g["gap"] - 6))
    words = getattr(D, "words", None) or []
    try:
        from studio import vlang as VL
        mark = _mark(VL.video_lang(words) if words else None)
    except Exception:                                                   # noqa: BLE001
        mark = "."
    acc = accent or (getattr(D, "cfg", None) or {}).get("accent") or ACCENT
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}|rgba?\([\d\s.,%]+\)", str(acc).strip()):
        print(f"[objective] accent {_txt(acc, 30)!r} is not a colour: {ACCENT}")
        acc = ACCENT
    L = _layout(sp, g, x0, x1, y0, maxw, mark) if sp["parts"] else None
    T = _title_geo(sp, g, ax + aw / 2, aw, _below(g, g["t_y"] if not ay else ay + 120, L)) if sp["kind"] == "title" else None
    eid = D.uid("gtuo")
    sid = f"#{eid}"
    shots = getattr(D, "shots", None) or []
    own = next((s["t"] + s["dur"] for s in shots if s["t"] - 1e-3 <= t < s["t"] + s["dur"]), end)
    cuts = [s["t"] for s in shots if t + 0.05 < s["t"] < end - 0.05]
    ws = [(str(w.get("w", "")), float(w["s"]), float(w.get("e", w["s"]))) for w in words
          if isinstance(w, dict) and _finite(w.get("s")) and t - 0.06 <= float(w["s"]) < end - 0.12]
    js = []
    st = _draw(js, sid, sp, g, L, t, end, min(own, end - 0.05), cuts, ws, T, mark)
    html = (_title_html(sp, g, T) if T else "") + (_panel_html(sp, L, g) if "panel" in st else "")
    if "panel" in st and L["cut"]:
        print(f"[objective] the objective is too long for three lines at {L['px']} px: cut - shorten it ({sp['text'][:60]!r})")
    style = ""
    if not getattr(D, "_gtu_objective_css", False):                     # its sheet + fonts, once a page (a Short's page has neither)
        D._gtu_objective_css = True
        style = f"<style>{_short_css(D, acc)}</style>"
    trk = getattr(D, "_sd_trk", 59) + 1                                 # (a track of its own: shortdevices' counter)
    D._sd_trk = trk
    D.els.append(f'<div id="{eid}" class="clip gtu-objective gtu-objective-v" data-start="{t:.3f}" data-duration="{dur:.3f}" '
                 f'data-track-index="{trk}" style="left:0;top:0;width:{g["W"]}px;height:{g["H"]}px;z-index:26">{style}{html}</div>')
    js.append(f'tl.to("{sid}",{{opacity:0,duration:0.2,ease:"power1.in"}},{end - 0.2:.3f});tl.set("{sid}",{{opacity:0}},{end - 0.01:.3f});')
    D.js.append(U.script("".join(js)))
    if st.get("arrive") is not None and callable(getattr(D, "sfx", None)):
        try:
            D.sfx(st["arrive"], "pop", 0.12)                            # (one quiet pop on the arrival; the sound pass may replace it)
        except Exception:                                               # noqa: BLE001
            pass
    D._gtu_objective = dict(st, box=L["box"] if "panel" in st else None, title_box=T["box"] if T else None, dur=round(dur, 3))
    return eid


def _short_css(D, accent):
    """a Short's page: the kit's chip CSS + ours in the Short's accent, and the faces it draws with (their files copied next to it)"""
    faces = []
    fdir = os.path.join(getattr(D, "hf", "") or ".", "fonts")
    for fam, w in _SHORT_FILES:
        f = U.FILES[(fam, w)]
        try:
            os.makedirs(fdir, exist_ok=True)
            if not os.path.isfile(os.path.join(fdir, f)):
                shutil.copy(os.path.join(U.FONTS, f), os.path.join(fdir, f))
        except OSError as e:
            print(f"[objective] font {f} not copied ({e}): the page falls back to a system font")
        faces.append(f"@font-face{{font-family:'{fam}';src:url('fonts/{f}');font-weight:{w}}}")
    return "".join(faces) + (U.CSS + CSS).replace("__A__", accent)


SHORTS = {"objective": short_objective}                                 # (the integrator registers it in studio.shortstyles.DEVICES)


# ================================================================================================ motion_gtaui.demo()'s turn
def demo(D):
    """its turn in the 16:9 reel (Rockstar's official GTA 6 footage only): the objective panel over the launch trailer's marina, held
    over two more boatyard shots (the keyword ON 'marina', ARRIVED ON 'there'), then the mission-title lockup over a highway into the
    city handing off to the panel ON 'Take'"""
    K = _k()
    m1 = D.clip("gtuo_marina", "launch", 4.45, 1.85)
    a = D.foot(m1, 1.85)
    D.foot(D.clip("gtuo_yacht", "launch", 9.35, 1.85), 1.85)
    D.foot(D.clip("gtuo_dock", "launch", 13.6, 0.9), 0.9)
    D.say("Go to the marina, it's one point four miles, and you're there", a + 0.15, 0.3)
    h = K.Hold.demo(a, [a + 1.85, a + 3.7])
    D.call(gta_ui_objective, a, h.dur, text="Go to the [marina]", label="Leonida", distance="1.4 mi", arrive="there", hold=h, bg=m1)
    v1 = D.clip("gtuo_highway", "trailer2", 34.7, 3.1)
    b = D.foot(v1, 3.1)
    D.foot(D.clip("gtuo_skyline", "trailer1", 2.75, 2.2), 2.2)
    D.say("Vice City.", b + 0.25, 0.32)
    D.say("Take the highway into the city", b + 1.7, 0.3)
    h2 = K.Hold.demo(b, [b + 3.1])
    D.call(gta_ui_objective, b, h2.dur, kind="title", title="Vice City", label="Leonida", text="Take the [highway] into the city",
           hold=h2, bg=v1)
