# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components shorts/23-tier-list/index.html (https://github.com/echris6/gta-components, commit 81181fd, MIT,
Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: rebuilt as a template + Shorts device
(route A) that keeps the source's board CSS and its tween timings and eases one for one - Python params instead of CONFIG, the board
at 16:9 too, our copies of the fonts and the host style's accent on the top tier instead of the sunset gradient, every item on its
spoken word instead of a fixed step, every size and fit in Python, text tiles over the shot's own footage.

gta_ui_tier - a TIER LIST board (2026-11-22, item 4 of handoffs/2026-11-22-gta-components.md on the owner's PC): the ranking the
script itself makes, drawn as one smoked-glass board in the game-menu language over the shot's own moving footage, always with the
RECREATION · NOT REAL GAMEPLAY chip under it.
  the board    one row per tier, top first (the top tier's letter in the host style's accent), hairline rows, a quiet "?" slot for
               every free place; the columns follow the fullest tier (2-4 - a longer tier wraps onto another line of its row)
  the items    text tiles in the order the narrator ranks them: each drops into its tier's row ON its spoken word (hf_build's
               `times` - studio/tplsync.py line_times -, else our own matcher: any alphabet, numbers either way, "GTA IV" = "GTA
               four"), the row flashes, the newest tile carries the white "selected" bar (one bright object per beat) and the bar
               jumps to each new drop; the last one gets the payoff (a punch, a lock-in ring, its letter kicks, its row stays lit);
               a tile that would land later than SEEN s before the board starts to leave is left out and said (never one nobody
               can read)
  where        16:9: gta_ui_tier(ctx, t0, dur, ...) - the board on the left (pos "right": on the right) over the footage, the
               other half of the picture clear; it stays on through the next plain shots while the ranking is said (hold "auto", at
               most MAX_HOLD s on screen) and goes on the first cut that leaves the full board HERO s on screen - a ranking still
               said when its hold ends keeps it on to the end of the last shot it spans (HERO s after its last tile); 9:16: the Shorts
               device `tier` (short_tier below, SHORTS = its studio.shortstyles.DEVICES entry) - the whole board of a tier Short,
               with its comment footer only as that Short's one story-tied CTA (cta)
Every word it draws is a param in the video's language (items, tiers, title, label, cta, chip) and nothing is invented: no item,
tier, title or number the line does not say; an item with no tier (or a tier the board does not have) is left out and said, never
placed by a guess. Text tiles only: picture tiles need shot ids (hand plans, later). Left out of the source on purpose: the sunset
gradient, the "Tier reveal" variant's stage, the sample plates and every media/ file, the page-side fits (document.fonts,
scrollWidth) and the fixed 0.52 s step.
python tools/gta_ui_tier_selftest.py tests it (a real small page in 16:9 and 9:16 too)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, re, shutil, unicodedata

from studio import gtaui as U

SOURCES = "shorts/23-tier-list/index.html"
TIERS = ("S", "A", "B", "C", "D", "E", "F")     # the usual tier letters, top first (a board's tiers when the line gives none)
MAX_TIERS, MAX_ITEMS = 6, 16
ACCENT = "#FF2E93"            # a Short's fallback accent (Game Hype's pink, motion_gtaui's fallback) - a 16:9 page paints __A__ itself
MAX_HOLD = 20.0               # held, it is on screen at most this long from its start (fn.hold_max): a ranking said over a few shots
LAND = 0.18                   # a tile sits in its slot this long after its drop starts (the source's LAND): it drops LAND before its word
GAP = 0.3                     # two drops never closer than this (the source works down to ~0.36 s a step), squeezed only when it must
FIRST = 0.2                   # the first drop never before t0 + FIRST: the board is in (its entrance squeezes to make room)
HERO = 2.0                    # the full board stays at least this long after its last tile lands before it goes
SEEN = 0.5                    # a tile lands at least this long before the board starts to leave - else it is left out (said: _in_time)
CTA_MIN = 1.2                 # a Short's footer row stays on at least this long, else it is left out (said)
FPS = 30
FEW = 1e-6
DIM_V = 0.42                  # the 9:16 dim behind the board (the source's CONFIG.dim)

# geometry per canvas: "h" = 16:9 (1920 x 1080, hf_build pages), "v" = 9:16 (1080 x 1920, the Shorts engine) - output pixels.
# 9:16 = the source's own numbers (x 72-936, kicker 250, title 288, board 430, rows 180 / tiles 128, letters 92, names 44, labels 24,
# board + footer above y 1480); 16:9 = the same board at the same proportions, left (or right) of the picture
GEO = {
    "h": dict(W=1920, H=1080, x=96, y=84, bw=880, letter=128, pad=14, row=132, tile=96, foot=0, let_px=80, nm_px=38, nm_min=24,
              sb_px=19, sb_gap=6, q_px=36, kick_px=22, kick_gap=12, title_px=68, title_min=40, title_gap=22, bottom=930, board_r=22,
              tile_r=16, drop=48, tile_pad=(22, 18, 14), hon_gap=14, cta_px=0, cta_min=0),
    "v": dict(W=1080, H=1920, x=72, y=250, bw=864, letter=150, pad=16, row=180, tile=128, foot=96, let_px=92, nm_px=44, nm_min=30,
              sb_px=24, sb_gap=8, q_px=44, kick_px=24, kick_gap=14, title_px=92, title_min=52, title_gap=50, bottom=1480, board_r=28,
              tile_r=20, drop=64, tile_pad=(24, 20, 16), hon_gap=18, cta_px=44, cta_min=30),
}

# its own classes (prefix gtu-tier-), __A__ = the host style's accent; motion_gtaui puts them in the shared sheet (16:9), the Shorts
# device writes them on its page itself (short_tier). The look is the source's game-menu board: smoked glass, hairline rows, quiet
# tiles and ONE opaque white "selected" bar on the tile that just landed.
CSS = """
.gtu-tier-scrim{position:absolute;inset:0;opacity:0;pointer-events:none}
.gtu-tier-kick{position:absolute;white-space:nowrap;font-family:'GTUB','GTUH',sans-serif;font-weight:600;line-height:1;
  color:rgba(255,255,255,.9);text-shadow:0 2px 2px rgba(0,0,0,.35),0 6px 24px rgba(0,0,0,.45);opacity:0}
.gtu-tier-title{position:absolute;white-space:nowrap;font-family:'GTUH','GTUB',sans-serif;font-weight:800;line-height:1;color:#FFFFFF;
  text-shadow:0 2px 2px rgba(0,0,0,.35),0 6px 24px rgba(0,0,0,.45);opacity:0}
.gtu-tier-board{position:absolute;overflow:hidden;opacity:0;background:rgba(14,14,20,.8);
  backdrop-filter:blur(20px) saturate(1.4);-webkit-backdrop-filter:blur(20px) saturate(1.4);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14),inset 0 0 0 1px rgba(255,255,255,.08),0 1px 2px rgba(0,0,0,.25),0 30px 80px -24px rgba(0,0,0,.65)}
.gtu-tier-row{position:absolute;left:0;right:0}
.gtu-tier-row+.gtu-tier-row::before{content:"";position:absolute;left:24px;right:24px;top:0;height:1px;background:rgba(255,255,255,.1)}
.gtu-tier-hl{position:absolute;inset:0;opacity:0;
  background:linear-gradient(90deg,rgba(255,255,255,.16) 0%,rgba(255,255,255,.06) 45%,rgba(255,255,255,0) 100%)}
.gtu-tier-board[dir=rtl] .gtu-tier-hl{background:linear-gradient(270deg,rgba(255,255,255,.16) 0%,rgba(255,255,255,.06) 45%,rgba(255,255,255,0) 100%)}
.gtu-tier-let{position:absolute;top:0;height:100%;display:flex;align-items:center;justify-content:center;opacity:0}
.gtu-tier-let span{display:inline-block;font-family:'GTUH',sans-serif;font-weight:900;line-height:1;color:#FFFFFF;padding-top:.04em;white-space:nowrap}
.gtu-tier-let.top span{color:__A__}
.gtu-tier-rule{position:absolute;top:24px;bottom:24px;width:1px;background:rgba(255,255,255,.1)}
.gtu-tier-ghost{position:absolute;display:flex;align-items:center;justify-content:center;opacity:0;background:transparent;
  box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.1)}
.gtu-tier-ghost b{font-family:'GTUH',sans-serif;font-weight:800;line-height:1;color:#FFFFFF;opacity:.25;padding-top:.04em}
.gtu-tier-foot{position:absolute;left:0;right:0;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.035)}
.gtu-tier-foot::before{content:"";position:absolute;left:24px;right:24px;top:0;height:1px;background:rgba(255,255,255,.16)}
.gtu-tier-foot span{display:inline-block;font-family:'GTUH',sans-serif;font-weight:800;line-height:1;color:#FFFFFF;white-space:nowrap;
  padding-top:.04em;opacity:0}
.gtu-tier-tile{position:absolute;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;opacity:0;transform-origin:50% 50%;
  background:rgba(255,255,255,.07);box-shadow:inset 0 0 0 1px rgba(255,255,255,.12);backface-visibility:hidden;-webkit-backface-visibility:hidden}
.gtu-tier-sel{position:absolute;inset:0;border-radius:inherit;background:linear-gradient(90deg,#FFFFFF 0%,#FFFFFF 70%,#D6D6DC 100%);
  box-shadow:0 1px 2px rgba(0,0,0,.28),0 16px 34px -14px rgba(0,0,0,.6)}
.gtu-tier-tile[dir=rtl] .gtu-tier-sel{background:linear-gradient(270deg,#FFFFFF 0%,#FFFFFF 70%,#D6D6DC 100%)}
.gtu-tier-ring{position:absolute;inset:0;border-radius:inherit;box-shadow:0 0 0 2px rgba(255,255,255,.85);opacity:0}
.gtu-tier-nm{position:relative;display:block;font-family:'GTUH','GTUB',sans-serif;font-weight:800;line-height:1.02;white-space:nowrap;
  color:#0B0B0E}
.gtu-tier-sb{position:relative;display:block;font-family:'GTUB','GTUH',sans-serif;font-weight:600;line-height:1;white-space:nowrap;
  color:rgba(11,11,14,.55);font-variant-numeric:tabular-nums}
.gtu-tier-v .gtu-tier-hon{height:48px;padding:0 22px 0 18px;gap:14px}
.gtu-tier-v .gtu-tier-hon i{width:12px;height:12px}
.gtu-tier-v .gtu-tier-hon span{font-size:24px}
"""
FACES = []                    # (the shared faces are enough: Barlow Condensed 800 / 900 for the board, Inter for the labels)
_SHORT_FILES = ((U.HUD, 600), (U.HUD, 800), (U.HUD, 900), (U.BODY, "100 900"))   # the files a Short's page needs (short_tier copies them)
# its line for the 8 GTA planners (studio/styles.py _with_borrow adds it to their BORROWED DEVICES list; the integrator, 2026-11-23):
# the tiers as the script says them (none given: the ones its items name, the gaps filled - never a tier the line does not say)
PLANNER = ('  {{"type":"gta_ui_tier","items":[["<tier as said: S, A, B ...>","<the item as said, 1-4 words>"],...],"tiers":[<every '
           'tier as said, top first: "S","A","B","C">],"title":"<the board\'s title as said - else leave it out>"}} only where the '
           'script itself ranks things into tiers (a tier list it says out loud): the tiers and items exactly as said, in the order '
           'said - each drops into its row ON its word, the board stays on through the next plain shots (leave them without a '
           'template); its RECREATION chip comes by itself - once a video')
_ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10", "xi": "11", "xii": "12"}


def _k():
    """studio/gtakit.py: the hold, the word times and the game-tag frame every GTA device shares"""
    from studio import gtakit as K
    return K


# ================================================================================================ the planner's values
def _txt(v, n=120):
    """a text param as clean one-line text (None / a bool / a list / a dict = no text; a number = its digits)"""
    if v is None or isinstance(v, (bool, list, tuple, dict, set)):
        return ""
    if isinstance(v, float):
        v = int(v) if math.isfinite(v) and v == int(v) else (v if math.isfinite(v) else "")
    return re.sub(r"\s+", " ", str(v)).strip()[:n]


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _tier_name(v):
    """a tier as written -> its name on the board ("s tier" / "Tier S" -> "S"); "" = none"""
    t = _txt(v, 16)
    t = re.sub(r"(?i)^tier\s+|\s+tier$", "", t).strip()
    return t.upper()[:8]


def _tiers(v):
    """the tiers param -> [names, top first] ([] = none given), None when it is no list of tiers"""
    if v is None or v is False or v == "":
        return []
    if isinstance(v, str):
        parts = [p for p in re.split(r"[\s,;/|>]+", v.strip()) if p]
        if len(parts) == 1 and 2 <= len(parts[0]) <= len(TIERS) and all(c in "".join(TIERS) for c in parts[0].upper()):
            parts = list(parts[0])                                       # ("SABC" = S, A, B, C)
    elif isinstance(v, (list, tuple)):
        parts = list(v)
    else:
        return None
    out = []
    for p in parts:
        t = _tier_name(p)
        if t and t not in out:
            out.append(t)
    return out


_SEP = re.compile(r"^\s*([^\s:|=]{1,10})\s*[:|=]\s*(\S.*)$")                        # "S: Vice City", "S | Vice City"
_DASH = re.compile(r"^\s*(\S{1,10})\s+[-–—]\s+(\S.*)$")                             # "S - Vice City"
_PAREN = re.compile(r"^(.*\S)\s*[(\[]\s*(?:tier\s+)?([^()\[\]\s]{1,8})(?:\s+tier)?\s*[)\]]\s*$", re.I)   # "Vice City (S)"


def _item(raw, known):
    """one item as the planner writes it -> (tier, text, sub, word): a dict {"text", "tier", "sub", "at"}, a [tier, text(, sub)]
    row (or [text, tier] when only its second value is a tier), "S: Vice City" / "Vice City (S)"; tier "" = it names none"""
    tier = text = sub = word = ""
    if isinstance(raw, dict):
        pick = lambda *ks: next((raw[k] for k in ks if _txt(raw.get(k))), "")         # noqa: E731
        text, tier = pick("text", "name", "item", "label", "title"), pick("tier", "rank", "row", "grade")
        sub, word = pick("sub", "note", "detail", "year"), pick("at_word", "at", "word")
    elif isinstance(raw, (list, tuple)):
        xs = [x for x in raw if _txt(x)]
        if len(xs) >= 2:
            a, b = _tier_name(xs[0]), _tier_name(xs[1])
            if a not in known and b in known:
                text, tier = xs[0], xs[1]
            else:
                tier, text = xs[0], xs[1]
            sub = xs[2] if len(xs) > 2 else ""
        elif xs:
            text = xs[0]
    else:
        s = _txt(raw, 120)
        m = _SEP.match(s) or _DASH.match(s)
        if m and _tier_name(m.group(1)):
            tier, text = m.group(1), m.group(2)
        else:
            m = _PAREN.match(s)
            if m:
                text, tier = m.group(1), m.group(2)
            else:
                text = s
    return _tier_name(tier), _txt(text, 60), _txt(sub, 40), _txt(word, 40)


def _derive(named):
    """the board's tiers when the line gives none, from the ones its items name: the usual letters in their order with the gaps
    between filled (S, A, C -> S A B C: an empty row is no invented item), numbers in their order, anything else as first named"""
    named = list(dict.fromkeys(named))
    if named and all(t in TIERS for t in named):
        idx = sorted(TIERS.index(t) for t in named)
        full = list(TIERS[idx[0]:idx[-1] + 1])
        return full if len(full) <= MAX_TIERS else [TIERS[i] for i in idx]
    if named and all(re.fullmatch(r"\d{1,2}", t) for t in named):
        return sorted(named, key=int)
    return named


def _side(v):
    p = _txt(v, 20).lower().replace("_", "-").replace(" ", "-")
    return {"": "left", "l": "left", "tl": "left", "top-left": "left", "start": "left", "r": "right", "tr": "right",
            "top-right": "right", "end": "right"}.get(p, p)


def _spec(who, items=None, tiers=None, title="", label="", chip="", pos="left", cta=""):
    """the call's values checked -> the spec dict, or None (nothing to draw - said why). A bad optional value falls back and says so;
    an item without its tier (or with one the board does not have) is left out and said - never placed by a guess"""
    say = lambda m: print(f"[{who}] {m}")                                       # noqa: E731
    if isinstance(items, dict):
        raws = [items]
    elif isinstance(items, (list, tuple)):
        raws = list(items)
    elif _txt(items):
        raws = [items]
    else:
        raws = []
    given = _tiers(tiers)
    if given is None:
        say(f"tiers {_txt(tiers, 30) or type(tiers).__name__} is not a list of tiers: the tiers its items name")
        given = []
    if len(given) > MAX_TIERS:
        say(f"{len(given)} tiers: the first {MAX_TIERS} kept ({', '.join(given[MAX_TIERS:])} left out - their items too)")
        given = given[:MAX_TIERS]
    known = set(given) | set(TIERS)
    parsed = []
    for i, raw in enumerate(raws[:64]):
        tier, text, sub, word = _item(raw, known)
        if not text:
            say(f"item {i + 1} has no text: left out")
            continue
        if not tier:
            say(f"item {text!r} names no tier: left out (never placed by a guess - give it as [\"<tier>\", \"<item>\"])")
            continue
        parsed.append({"i": i, "tier": tier, "text": text, "sub": sub, "word": word})
    if given:
        for p in [p for p in parsed if p["tier"] not in given]:
            say(f"item {p['text']!r}: its tier {p['tier']!r} is not one of the board's ({', '.join(given)}): left out")
        parsed = [p for p in parsed if p["tier"] in given]
        tl = given
    else:
        tl = _derive([p["tier"] for p in parsed])
        if len(tl) > MAX_TIERS:
            say(f"its items name {len(tl)} tiers: the first {MAX_TIERS} kept ({', '.join(tl[MAX_TIERS:])} left out - their items too)")
            tl = tl[:MAX_TIERS]
            parsed = [p for p in parsed if p["tier"] in tl]
        if parsed and not all(t in TIERS or t.isdigit() for t in tl):
            say(f"no tiers given: the board's rows in the order its items name them ({', '.join(tl)}) - give tiers top first")
    if len(parsed) > MAX_ITEMS:
        say(f"{len(parsed)} items: the first {MAX_ITEMS} kept (a board reads up to {MAX_ITEMS})")
        parsed = parsed[:MAX_ITEMS]
    if len(parsed) < 2:
        say("fewer than 2 items with a tier: nothing drawn (items = the ranking as said, each [\"<tier>\", \"<item>\"], in the order "
            "the narrator ranks them)")
        return None
    ps = _side(pos)
    if ps not in ("left", "right"):
        say(f"pos {_txt(pos, 20)!r} unknown (left | right): left")
        ps = "left"
    ch = _txt(chip, 60)
    if ch and not re.search(r"[^\W\d_]", ch):
        say(f"chip {ch!r} has no words: {U.HONEST}")
        ch = ""
    return {"tiers": tl, "items": parsed, "of": len(raws), "title": _txt(title, 80), "label": _txt(label, 60), "chip": ch,
            "pos": ps, "cta": _txt(cta, 80)}


# ================================================================================================ sizes (Python, never the page)
def _w(text, px, face=U.HUD, weight=800, ls=0.0):
    return U.text_w(text, px, face, weight, ls)


def _ellipsis(s, width, px, face, weight, ls):
    """s as it fits `width` at px: whole, else cut with an ellipsis"""
    if _w(s, px, face, weight, ls) <= width + 0.5:
        return s
    while len(s) > 1 and _w(s.rstrip() + "…", px, face, weight, ls) > width + 0.5:
        s = s[:-1]
    return s.rstrip() + "…"


def _fit_name(nm, width, px, lo):
    """a tile's name -> (size, lines, letter-spacing): one line at the largest size from px down to lo (the source's shrink to fit),
    else two lines split where they balance best, else one line at lo cut with an ellipsis (its last resort)"""
    ls = 0.0 if U.rtl(nm) else 0.02
    one = U.fit(nm, width, px, min_px=lo, face=U.HUD, weight=800, ls=ls) or lo
    if _w(nm, one, ls=ls) <= width + 0.5:
        return one, [nm], ls
    ws = nm.split()
    best = None
    for i in range(1, len(ws)):
        a, b = " ".join(ws[:i]), " ".join(ws[i:])
        s = min(U.fit(a, width, px, min_px=lo, face=U.HUD, weight=800, ls=ls), U.fit(b, width, px, min_px=lo, face=U.HUD, weight=800, ls=ls))
        if s and max(_w(a, s, ls=ls), _w(b, s, ls=ls)) <= width + 0.5 and (best is None or s > best[0]):
            best = (s, [a, b])
    if best:
        return best[0], best[1], ls
    if len(ws) >= 2:                                                    # (a long name: two lines at lo, the second one cut)
        cut = 1
        while cut < len(ws) and _w(" ".join(ws[:cut + 1]), lo, ls=ls) <= width + 0.5:
            cut += 1
        a = _ellipsis(" ".join(ws[:cut]), width, lo, U.HUD, 800, ls)
        return lo, [a, _ellipsis(" ".join(ws[cut:]), width, lo, U.HUD, 800, ls)], ls
    return lo, [_ellipsis(nm, width, lo, U.HUD, 800, ls)], ls


def _fit_sub(sb, width, px):
    """a tile's small second line -> (letter-spacing, text): its tracking tightens first (.14 -> .02 em, the source's steps), then it
    is cut with an ellipsis - it never goes smaller"""
    if not sb:
        return 0.14, ""
    if U.rtl(sb):
        return 0.0, _ellipsis(sb, width, px, U.BODY, 600, 0.0)
    for ls in (0.14, 0.1, 0.06, 0.02):
        if _w(sb, px, U.BODY, 600, ls) <= width + 0.5:
            return ls, sb
    return 0.02, _ellipsis(sb, width, px, U.BODY, 600, 0.02)


def _is_rtl(sp):
    """the board reads right to left (letters on the right, tiles from the right) when most of its words do (Arabic, Hebrew ...)"""
    txts = [it["text"] for it in sp["items"]] + [x for x in (sp["title"], sp["label"]) if x]
    return sum(1 for x in txts if U.rtl(x)) * 2 > len(txts)


def _layout(sp, g, cta=False):
    """every box, size and line of the board (output px) for spec sp on canvas g -> dict: its left edge at g's x (pos right: its
    mirror); cta = the board keeps room for its footer row (9:16)"""
    tiers, its = sp["tiers"], sp["items"]
    rtl = _is_rtl(sp)
    counts = {t: 0 for t in tiers}
    for it in its:
        counts[it["tier"]] += 1
    cols = min(4, max(2, max(counts.values())))
    lines = {t: max(1, math.ceil(counts[t] / cols)) for t in tiers}
    bw = g["bw"]
    bx = g["x"] if sp["pos"] == "left" else g["W"] - g["x"] - bw
    y = g["y"]
    head = {}
    if sp["label"]:
        lab = sp["label"].upper()
        ls = 0.0 if U.rtl(lab) else 0.35
        px = U.fit(lab, bw, g["kick_px"], min_px=round(g["kick_px"] * 0.7), face=U.BODY, weight=600, ls=ls) or g["kick_px"]
        head["label"] = {"text": _ellipsis(lab, bw, px, U.BODY, 600, ls), "px": px, "ls": ls, "y": y, "rtl": U.rtl(lab)}
        y += g["kick_px"] + g["kick_gap"]
    if sp["title"]:
        tt = sp["title"].upper()
        ls = 0.0 if U.rtl(tt) else 0.02
        px = U.fit(tt, bw, g["title_px"], min_px=g["title_min"], face=U.HUD, weight=800, ls=ls) or g["title_min"]
        head["title"] = {"text": _ellipsis(tt, bw, px, U.HUD, 800, ls), "px": px, "ls": ls, "y": y + (g["title_px"] - px), "rtl": U.rtl(tt)}
        y += g["title_px"] + g["title_gap"]
    elif sp["label"]:
        y += g["title_gap"] - g["kick_gap"]
    top = y
    foot = g["foot"] if cta else 0
    row, tile, pad = g["row"], g["tile"], g["pad"]
    need = sum(row + (lines[t] - 1) * (tile + pad) for t in tiers)
    k = max(0.6, min(1.0, (g["bottom"] - top - foot) / max(1, need)))
    if k < 1:
        row, tile, pad = math.floor(row * k), math.floor(tile * k), max(8, math.floor(pad * k))
    kf = max(0.75, k)                                                   # (the type shrinks less than the rows)
    rows, acc = [], 0
    for t in tiers:
        hh = row + (lines[t] - 1) * (tile + pad)
        rows.append({"tier": t, "rel": acc, "h": hh})
        acc += hh
    rows_h = acc
    lw = g["letter"]
    tw = math.floor((bw - lw - pad * (cols + 1)) / cols)
    tpx = {2: g["tile_pad"][0], 3: g["tile_pad"][1]}.get(cols, g["tile_pad"][2])
    off = (row - tile) / 2
    lpx = round(g["let_px"] * kf)
    letters = []
    for t in tiers:
        s = U.fit(t, lw - 20, lpx, min_px=round(lpx * 0.4), face=U.HUD, weight=900) or lpx
        letters.append(s)
    nm_px, nm_lo, sb_px = round(g["nm_px"] * kf), round(g["nm_min"] * kf), round(g["sb_px"] * kf)
    inner = tw - 2 * tpx
    slots, tiles, dropped_sub = {}, [], []
    ri_of = {t: i for i, t in enumerate(tiers)}

    def slot_xy(ri, s):
        col, ln = s % cols, s // cols
        x = lw + pad + col * (tw + pad)
        if rtl:
            x = bw - x - tw
        return x, rows[ri]["rel"] + off + ln * (tile + pad)
    for it in its:
        ri = ri_of[it["tier"]]
        s = slots.get(ri, 0)
        slots[ri] = s + 1
        sx, sy = slot_xy(ri, s)
        nm = it["text"].upper()
        px, nl, nls = _fit_name(nm, inner, nm_px, nm_lo)
        sb = it["sub"].upper()
        sls, sbt = _fit_sub(sb, inner, sb_px)
        h_nm = len(nl) * round(px * 1.02)
        h_sb = (sb_px + g["sb_gap"]) if sbt else 0
        while h_nm + h_sb > tile - 12 and px > round(nm_lo * 0.8):     # (two lines + a second line: the name shrinks a little)
            px -= 1
            h_nm = len(nl) * round(px * 1.02)
        if h_nm + h_sb > tile - 12 and sbt:
            dropped_sub.append(it["text"])
            sbt, h_sb = "", 0
        tiles.append({"ri": ri, "slot": s, "x": bx + sx, "y": top + sy, "bx": sx, "by": sy, "px": px, "lines": nl, "ls": nls,
                      "sub": sbt, "sls": sls, "rtl": U.rtl(nm)})
    ghosts = []
    for ri, t in enumerate(tiers):
        for s in range(lines[t] * cols):
            gx, gy = slot_xy(ri, s)
            ghosts.append({"ri": ri, "slot": s, "x": gx, "y": gy, "free": s >= counts[t]})
    cta_txt, cta_px = "", 0
    if cta and sp["cta"]:
        cta_txt = sp["cta"].upper()
        cls_ = 0.0 if U.rtl(cta_txt) else 0.04
        cta_px = U.fit(cta_txt, bw - 96, g["cta_px"], min_px=g["cta_min"], face=U.HUD, weight=800, ls=cls_) or g["cta_min"]
        cta_txt = _ellipsis(cta_txt, bw - 96, cta_px, U.HUD, 800, cls_)
    hon_y = top + rows_h + g["hon_gap"]
    hon_h = 48 if g["W"] < g["H"] else 34                              # (the chip: the kit's 34 px, 48 at phone size)
    y0 = min([h_["y"] for h_ in head.values()] + [top])
    box = (bx, y0, bx + bw, hon_y + foot + hon_h)                       # (the chip is narrower than the board: inside its width)
    return {"rtl": rtl, "cols": cols, "lines": lines, "counts": counts, "bx": bx, "bw": bw, "top": top, "rows": rows, "rows_h": rows_h,
            "row": row, "tile": tile, "pad": pad, "tw": tw, "tpx": tpx, "lw": lw, "letters": letters, "tiles": tiles, "ghosts": ghosts,
            "head": head, "q_px": round(g["q_px"] * kf), "sb_px": sb_px, "sb_gap": g["sb_gap"], "k": round(k, 3), "foot": foot,
            "cta": cta_txt, "cta_px": cta_px, "hon_y": hon_y, "box": box, "dropped_sub": dropped_sub}


def _html(sp, L, g):
    """the board: its dim, the label + title, the board (rows, letters, "?" slots, the footer row), the tiles and the honesty chip.
    Every size, break and line is Python's (L); the tiles sit in frame space (outside the board, as the source's)"""
    rtl, bx, bw = L["rtl"], L["bx"], L["bw"]
    out = []
    if g["W"] > g["H"]:                                                  # 16:9: the board's side darker, the other half clear
        dg = "270deg" if bx + bw / 2 > g["W"] / 2 else "90deg"
        out.append(f'<div class="gtu-tier-scrim" style="background:linear-gradient({dg},rgba(8,8,12,.5) 0%,rgba(8,8,12,.38) 38%,'
                   f'rgba(8,8,12,0) 64%)"></div>')
    else:                                                                # 9:16: the source's top-to-bottom dim
        d = DIM_V
        out.append(f'<div class="gtu-tier-scrim" style="background:linear-gradient(180deg,rgba(8,8,12,{d:.2f}) 0%,rgba(8,8,12,'
                   f'{d * 0.8:.3f}) 55%,rgba(8,8,12,{d * 0.55:.3f}) 76%,rgba(8,8,12,0) 92%)"></div>')
    al = "right" if rtl else "left"
    for key, cls in (("label", "gtu-tier-kick"), ("title", "gtu-tier-title")):
        hd = L["head"].get(key)
        if not hd:
            continue
        d = ' dir="rtl"' if hd["rtl"] else ""
        out.append(f'<div class="{cls}"{d} style="left:{bx}px;top:{hd["y"]:.0f}px;width:{bw}px;text-align:{al};font-size:{hd["px"]}px;'
                   f'letter-spacing:{hd["ls"]:g}em">{U.esc(hd["text"])}</div>')
    side = "right" if rtl else "left"
    bd = ' dir="rtl"' if rtl else ""
    out.append(f'<div class="gtu-tier-board"{bd} style="left:{bx}px;top:{L["top"]}px;width:{bw}px;height:{L["rows_h"]}px;'
               f'border-radius:{g["board_r"]}px">')
    for ri, rw in enumerate(L["rows"]):
        d = ' dir="rtl"' if U.rtl(rw["tier"]) else ""
        out.append(f'<div class="gtu-tier-row r{ri}" style="top:{rw["rel"]}px;height:{rw["h"]}px"><div class="gtu-tier-hl"></div>'
                   f'<div class="gtu-tier-let{" top" if ri == 0 else ""}" style="{side}:0;width:{L["lw"]}px"><span{d} '
                   f'style="font-size:{L["letters"][ri]}px">{U.esc(rw["tier"])}</span></div>'
                   f'<div class="gtu-tier-rule" style="{side}:{L["lw"]}px"></div></div>')
    for gh in L["ghosts"]:
        out.append(f'<div class="gtu-tier-ghost g{gh["ri"]}_{gh["slot"]}{" free" if gh["free"] else ""}" style="left:{gh["x"]:.0f}px;'
                   f'top:{gh["y"]:.0f}px;width:{L["tw"]}px;height:{L["tile"]}px;border-radius:{g["tile_r"]}px">'
                   f'<b style="font-size:{L["q_px"]}px">?</b></div>')
    if L["cta"]:
        d = ' dir="rtl"' if U.rtl(L["cta"]) else ""
        out.append(f'<div class="gtu-tier-foot" style="top:{L["rows_h"]}px;height:{L["foot"]}px"><span{d} style="font-size:{L["cta_px"]}px;'
                   f'letter-spacing:{0 if U.rtl(L["cta"]) else 0.04:g}em">{U.esc(L["cta"])}</span></div>')
    out.append("</div>")
    for n, (it, tl_) in enumerate(zip(sp["items"], L["tiles"])):
        d = ' dir="rtl"' if tl_["rtl"] else ""
        nm = "".join(f'<span class="gtu-tier-nm" style="font-size:{tl_["px"]}px;letter-spacing:{tl_["ls"]:g}em">{U.esc(x)}</span>'
                     for x in tl_["lines"])
        sb = (f'<span class="gtu-tier-sb" style="font-size:{L["sb_px"]}px;letter-spacing:{tl_["sls"]:g}em;margin-top:{L["sb_gap"]}px">'
              f'{U.esc(tl_["sub"])}</span>') if tl_["sub"] else ""
        out.append(f'<div class="gtu-tier-tile t{n}"{d} style="left:{tl_["x"]:.0f}px;top:{tl_["y"]:.0f}px;width:{L["tw"]}px;'
                   f'height:{L["tile"]}px;padding:0 {L["tpx"]}px;border-radius:{g["tile_r"]}px;z-index:{10 + n}">'
                   f'<div class="gtu-tier-sel"></div><div class="gtu-tier-ring"></div>{nm}{sb}</div>')
    edge = f"right:{g['W'] - bx - bw}px" if rtl else f"left:{bx}px"
    out.append(U.chip(sp["chip"], cls="gtu-tier-hon", style=f"{edge};top:{L['hon_y']}px"))
    return "".join(out)


# ================================================================================================ the words
def _uni(w):
    """a word as the matcher compares it: case-folded, accents off, letters / digits of ANY alphabet only ("Île" = "ile", an Arabic
    word stays itself) - gtakit.norm keeps a-z / 0-9 only, so an Arabic or accented item never found its word"""
    s = unicodedata.normalize("NFKD", str(w or "").casefold())
    return re.sub(r"[\W_]+", "", "".join(c for c in s if not unicodedata.combining(c)))


def _key(w, item=False):
    """the comparable form of one word: a number in one form ("4" = "four" = "4th"; a Roman numeral "IV" = 4 - in an item only when
    written in capitals, never "I"), else _uni"""
    n = _uni(w)
    if not n:
        return ""
    if n.isdigit():
        return str(int(n)) if len(n) < 6 else n
    m = re.fullmatch(r"(\d+)(?:st|nd|rd|th)", n)
    if m:
        return str(int(m.group(1)))
    K = _k()
    if n in K.NUMW:
        return K.NUMW[n]
    if n in _ROMAN and n != "x" and (not item or str(w).strip().isupper()):
        return _ROMAN[n]
    return n


def _stop(lang=None):
    """the words that never anchor an item: gtakit's (English) + the video language's common words (studio/vlang.py)"""
    K = _k()
    out = {_uni(w) for w in K.STOP}
    try:
        from studio import vlang as VL
        c = VL.code(lang) if lang else VL.current()
        out |= {_uni(w) for w in VL.WORDS.get(c or "en", ())}
    except Exception:                                                   # noqa: BLE001 - the English list is enough
        pass
    return out


def _toks(text, stop):
    """an item's content words (_key forms): no common word, a Latin word 2 letters at least - a number at any length"""
    out = []
    for m in re.finditer(r"[^\W_]+", str(text or "")):
        k = _key(m.group(0), item=True)
        if not k or (not k.isdigit() and (k in stop or (len(k) < 2 and k.isascii()))):
            continue
        out.append(k)
    return out


def _same(a, b):
    """a said word = an item's word: the same, the same number, a plural / longer form (4+ / 5+ letters, tplsync's rule)"""
    if a == b:
        return True
    if a.isdigit() or b.isdigit():
        return False
    if min(len(a), len(b)) >= 4 and a.rstrip("s") == b.rstrip("s"):
        return True
    return min(len(a), len(b)) >= 5 and (a.startswith(b) or b.startswith(a))


def _word_times(ws, its, stop):
    """each item's word (seconds, None = not said there), in the order the narrator ranks them: item k's own "at" word, else the
    first of its OWN words (one no other item has: "GTA III" vs "GTA IV" land on "three" / "four") said after item k-1's, moved
    back to the start of its name when the words right before are its other words ("GTA" of "GTA four"). ws = [(word, start, end)]"""
    keys = [_key(w) for w, _s, _e in ws]
    toks = [_toks(it["text"], stop) for it in its]
    out, prev = [], -1
    for k, it in enumerate(its):
        hit = None
        if it.get("word"):
            want = _toks(it["word"], set()) or [_uni(it["word"])]
            hit = next((i for i in range(prev + 1, len(ws)) if keys[i] and _same(keys[i], want[0])), None)
        if hit is None and toks[k]:
            others = [u for j, ts in enumerate(toks) if j != k for u in ts]
            own = [t for t in toks[k] if not any(_same(t, u) for u in others)] or toks[k]
            hit = next((i for i in range(prev + 1, len(ws)) if keys[i] and any(_same(keys[i], t) for t in own)), None)
            if hit is not None:
                j = hit
                while (j - 1 > prev and keys[j - 1] and any(_same(keys[j - 1], t) for t in toks[k])
                       and ws[hit][1] - ws[j - 1][1] < 1.2):
                    j -= 1
                hit_at, last = j, hit
                while last + 1 < len(ws) and keys[last + 1] and any(_same(keys[last + 1], t) for t in toks[k]):
                    last += 1                                           # (past the rest of its own name: never the next item's word)
                out.append(float(ws[hit_at][1]))
                prev = last
                continue
        if hit is None:
            out.append(None)
            continue
        out.append(float(ws[hit][1]))
        prev = hit
    return out


def _beats(wt, first, last):
    """the drop times: each LAND before its item's word, on a frame, never before `first`, never closer than GAP to the one before
    (squeezed to 0.2 / 0.12 s only when the items would run past `last`); an item whose word is not said is spread evenly between its
    said neighbours (or over the window)"""
    n = len(wt)
    raw = [None if w is None else w - LAND for w in wt]
    k = 0
    while k < n:
        if raw[k] is not None:
            k += 1
            continue
        j = k
        while j < n and raw[j] is None:
            j += 1
        a = raw[k - 1] if k > 0 else None
        b = raw[j] if j < n else None
        m = j - k
        if a is None and b is None:                                     # nothing said: the source's own pace (its first drop ~0.65 s
            base = first + 0.45 if last - first >= n * 0.36 + 0.45 else first   # after the board, a step up to 0.62 s), squeezed into
            step = min(0.62, max(0.12, (last - base) / max(1, n - 1)))          # a short window (0.12 s at the least)
            for q in range(k, j):
                raw[q] = base + q * step
        elif a is None:
            for q in range(k, j):
                raw[q] = max(first, b - (j - q) * GAP)
        elif b is None:
            step = min(0.62, max(GAP, (last - a) / (m + 1)))
            for q in range(k, j):
                raw[q] = a + (q - k + 1) * step
        else:
            for q in range(k, j):
                raw[q] = a + (b - a) * (q - k + 1) / (m + 1)
        k = j
    res = []
    for gap in (GAP, 0.2, 0.12):
        res, prev = [], None
        for x in raw:
            x = max(x, first)
            if prev is not None:
                x = max(x, prev + gap)
            x = math.ceil(x * FPS - FEW) / FPS
            res.append(round(x, 3))
            prev = x
        if not res or res[-1] <= last + FEW:
            break
    return res


def _in_time(sp, wt, first, last, leave, who):
    """(sp, wt, drops) with only the items whose tile lands at least SEEN s before the board starts to leave (`leave`: its fade, or
    its cut) - a later one is left out and said, never a tile nobody can read (2026-11-23 review: tiles said as the hold ended
    landed while the board faded); None when fewer than 2 are left (said: nothing drawn). wt = each item's word time (_beats)"""
    while True:                                                         # (each round leaves one out at least: it ends; a spread item
        drops = _beats(wt, first, last)                                 #  can move once the late ones are gone - checked again)
        late = [k for k, d in enumerate(drops) if d + LAND > leave - SEEN + FEW]
        if not late:
            return sp, wt, drops
        print(f"[{who}] {', '.join(repr(sp['items'][k]['text']) for k in late[:4])}: left out - it would land after the board starts "
              f"to leave ({leave:.2f} s), never a tile nobody can read (say it earlier, or give the board a plain shot more)")
        keep = [k for k in range(len(drops)) if k not in late]
        if len(keep) < 2:
            print(f"[{who}] fewer than 2 items land while the board is on: nothing drawn")
            return None
        sp = dict(sp, items=[sp["items"][k] for k in keep])
        wt = [wt[k] for k in keep]


def _from_times(times, its, who):
    """hf_build's `times` (one start per plan item on the video's clock, LEAD before its word: studio/tplsync.py line_times) -> each
    drawn item's word, or None when they are not one finite number per plan item (said)"""
    if times is None:
        return None
    if not (isinstance(times, (list, tuple)) and all(_finite(x) for x in times)):
        print(f"[{who}] times {str(times)[:40]!r} is not a list of seconds: each item on its word by its own matcher")
        return None
    try:
        from studio import tplsync as TS
        lead = float(TS.LEAD)
    except Exception:                                                   # noqa: BLE001
        lead = 0.25
    if not all(it["i"] < len(times) for it in its):
        print(f"[{who}] times has {len(times)} value(s) for {max(it['i'] for it in its) + 1} items: each item on its word by its own matcher")
        return None
    return [float(times[it["i"]]) + lead for it in its]


# ================================================================================================ the timeline
def _draw(js, sid, sp, L, g, t0, end, drops, cta_t=None):
    """the timeline of one board - literal tl calls with numeric times and named eases (nothing made at runtime) - into js -> its
    step times. sid = "#<eid>"; drops = each item's drop start (in order); cta_t = the footer row's moment (9:16) or None"""
    rtl = L["rtl"]
    n = len(drops)
    st = {"in": round(t0, 3), "drops": list(drops), "lands": [round(d + LAND, 3) for d in drops]}
    sq = min(1.0, max(0.0, (drops[0] - t0 - FIRST) / 0.5)) if drops else 1.0     # (an early first drop squeezes the entrance)
    js.append(f'tl.fromTo("{sid} .gtu-tier-scrim",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power2.out"}},{t0:.3f});')
    if "label" in L["head"]:
        js.append(f'tl.fromTo("{sid} .gtu-tier-kick",{{y:18,opacity:0}},{{y:0,opacity:1,duration:0.36,ease:"power3.out"}},{t0:.3f});')
    if "title" in L["head"]:
        js.append(f'tl.fromTo("{sid} .gtu-tier-title",{{y:34,opacity:0}},{{y:0,opacity:1,duration:0.42,ease:"expo.out"}},'
                  f'{t0 + 0.05 * sq:.3f});')
    js.append(f'tl.fromTo("{sid} .gtu-tier-board",{{y:40,opacity:0}},{{y:0,opacity:1,duration:{0.3 + 0.15 * sq:.2f},ease:"expo.out"}},'
              f'{t0 + 0.1 * sq:.3f});'
              f'tl.fromTo("{sid} .gtu-tier-let",{{x:{24 if rtl else -24},opacity:0}},{{x:0,opacity:1,duration:0.32,ease:"power3.out",'
              f'stagger:0.05}},{t0 + 0.2 * sq:.3f});')
    g_in = t0 + 0.28 * sq
    g_end = g_in + 0.3
    js.append(f'tl.fromTo("{sid} .gtu-tier-ghost",{{opacity:0}},{{opacity:1,duration:0.3,ease:"power2.out"}},{g_in:.3f});'
              f'tl.fromTo("{sid} .gtu-tier-hon",{{opacity:0}},{{opacity:1,duration:0.25,ease:"power1.out"}},{t0 + 0.3 * sq:.3f});')
    lit = set()
    for k, (d, tl_) in enumerate(zip(drops, L["tiles"])):
        tile, ri, last = f"{sid} .gtu-tier-tile.t{k}", tl_["ri"], k == n - 1
        row = f"{sid} .gtu-tier-row.r{ri}"
        js.append(f'tl.fromTo("{tile}",{{opacity:0}},{{opacity:1,duration:0.08,ease:"power2.out"}},{d:.3f});'
                  f'tl.fromTo("{tile}",{{y:-{g["drop"]},scale:0.94}},{{y:0,scale:1,duration:0.36,ease:"expo.out"}},{d:.3f});'
                  f'tl.to("{sid} .gtu-tier-ghost.g{ri}_{tl_["slot"]}",{{opacity:0,duration:0.12,ease:"power2.out"}},{max(d + 0.04, g_end):.3f});')
        if ri in lit:
            js.append(f'tl.to("{row} .gtu-tier-hl",{{opacity:1,duration:0.1,ease:"none"}},{d + 0.08:.3f});')
        else:
            js.append(f'tl.fromTo("{row} .gtu-tier-hl",{{opacity:0}},{{opacity:1,duration:0.1,ease:"none"}},{d + 0.08:.3f});')
            lit.add(ri)
        js.append(f'tl.to("{row} .gtu-tier-hl",{{opacity:{0.5 if last else 0},duration:0.26,ease:"power2.out"}},{d + 0.2:.3f});')
        if k:                                                           # the bar jumps: the tile before goes quiet (its text white)
            a = math.ceil(max(d, drops[k - 1] + LAND) * FPS - FEW) / FPS
            prev = f"{sid} .gtu-tier-tile.t{k - 1}"
            js.append(f'tl.fromTo("{prev} .gtu-tier-sel",{{opacity:1}},{{opacity:0,duration:0.1,ease:"power4.out"}},{a:.3f});'
                      f'tl.set("{prev} .gtu-tier-nm",{{color:"#FFFFFF"}},{a + 0.02:.3f});')
            if L["tiles"][k - 1]["sub"]:
                js.append(f'tl.set("{prev} .gtu-tier-sb",{{color:"rgba(255,255,255,0.55)"}},{a + 0.02:.3f});')
        letter = f"{row} .gtu-tier-let span"
        if last:                                                        # the payoff: a punch, the lock-in ring, the letter kicks
            p = d + 0.36
            js.append(f'tl.to("{tile}",{{scale:1.05,duration:0.09,ease:"power2.out"}},{p:.3f});'
                      f'tl.to("{tile}",{{scale:1,duration:0.19,ease:"power3.out"}},{p + 0.09:.3f});'
                      f'tl.fromTo("{tile} .gtu-tier-ring",{{opacity:0.9,scaleX:1,scaleY:1}},{{opacity:0,scaleX:{1 + 28 / L["tw"]:.4f},'
                      f'scaleY:{1 + 28 / L["tile"]:.4f},duration:0.46,ease:"power2.out",immediateRender:false}},{p:.3f});'
                      f'tl.fromTo("{letter}",{{scale:1}},{{scale:1.2,duration:0.09,ease:"power2.out",immediateRender:false}},{p:.3f});'
                      f'tl.to("{letter}",{{scale:1,duration:0.3,ease:"power3.out"}},{p + 0.09:.3f});')
            st["payoff"] = round(p, 3)
        else:
            js.append(f'tl.fromTo("{letter}",{{scale:1.12}},{{scale:1,duration:0.3,ease:"power3.out",immediateRender:false}},'
                      f'{d + 0.1:.3f});')
    if cta_t is not None and L["cta"]:                                  # the footer row: the board grows it under the ranking
        js.append(f'tl.to("{sid} .gtu-tier-board",{{height:{L["rows_h"] + L["foot"]},duration:0.4,ease:"power3.out"}},{cta_t:.3f});'
                  f'tl.to("{sid} .gtu-tier-hon",{{y:{L["foot"]},duration:0.4,ease:"power3.out"}},{cta_t:.3f});'
                  f'tl.fromTo("{sid} .gtu-tier-foot span",{{y:22,opacity:0}},{{y:0,opacity:1,duration:0.34,ease:"power3.out"}},'
                  f'{cta_t + 0.08:.3f});')
        st["cta"] = round(cta_t, 3)
        if any(gh["free"] for gh in L["ghosts"]):                       # the slots nobody filled breathe, pointing at the prompt
            x, cyc = cta_t + 0.45, 0
            while x + 1.0 <= end - 0.3 and cyc < 8:
                js.append(f'tl.to("{sid} .gtu-tier-ghost.free b",{{opacity:0.55,duration:0.5,ease:"sine.inOut"}},{x:.3f});'
                          f'tl.to("{sid} .gtu-tier-ghost.free b",{{opacity:0.25,duration:0.5,ease:"sine.inOut"}},{x + 0.5:.3f});')
                x += 1.0
                cyc += 1
    return st


def _box_corner(box):
    """the game tag's corner on a shot whose device draws into `box`: the OTHER top corner when the box reaches one of the tag's
    spots (gtakit.TAG_ZONES), None when it reaches neither (the tag stays where the plan puts it)"""
    K = _k()
    ov = lambda z: max(0.0, min(box[2], z[2]) - max(box[0], z[0])) * max(0.0, min(box[3], z[3]) - max(box[1], z[1]))   # noqa: E731
    tl, tr = ov(K.TAG_ZONES["tl"]), ov(K.TAG_ZONES["tr"])
    return "tl" if tr > tl else "tr" if tl > tr else None


def _told(ctx, sp, drops):
    """tells hf_build what it drew on the words (its build log then names the items left out - studio/diagram.py's told())"""
    try:
        drawn = {it["i"] for it in sp["items"]}
        ctx._times_used = {"times": [round(float(d), 3) for d in drops], "left": [k + 1 for k in range(sp["of"]) if k not in drawn],
                           "of": int(sp["of"])}
    except Exception:                                                   # noqa: BLE001 - a note, never a failed board
        pass


# ================================================================================================ 16:9: the template
def gta_ui_tier(ctx, t0, dur, items=None, tiers=None, title="", label="", chip="", pos="left", times=None, hold="auto", bg=None):
    """Ported from gta-components shorts/23-tier-list/index.html (https://github.com/echris6/gta-components, commit 81181fd, MIT,
    Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the tier list's board at 16:9, its CSS
    and tween timings kept - Python params, our copies of the fonts and the host accent on the top tier, each item on its word, every
    fit in Python, over the shot's footage.

    TIER LIST - the ranking the script itself makes, drawn as the game-menu board (the RECREATION · NOT REAL GAMEPLAY chip under it)
    over the shot's own moving footage, the other half of the picture clear:
      items    the ranking as said, in the order the narrator ranks them: [["<tier>", "<item>"], ...] (or {"tier", "text", "sub", "at"}
               / "S: Vice City"); each drops into its tier's row ON its word, the newest carries the white selected bar, the last
               gets the payoff. sub = a small second line as said (a year); "at" = the word it lands on when not its own words. An item
               without its tier, or with one the board does not have, is left out and said - never placed by a guess
      tiers    the rows as said, top first (["S", "A", "B", "C"]); none = the ones its items name (the usual letters with the gaps
               between filled: S, A, C -> S A B C) - the top row's letter in the host style's accent
      title    the board's title as said ("Every main GTA, ranked"; "" = none); label = the small wide-tracked label over it
      chip     the honesty chip's words in the video's language ("" = RECREATION · NOT REAL GAMEPLAY)
      pos      left (default) | right: the board's side - the game tag goes to the other top corner
      times    hf_build's: one start per plan item on the video's clock (studio/tplsync.py line_times, LEAD before its word) - none:
               its own matcher finds each item's word (any alphabet, numbers either way); an item not said is spread between
      hold     "auto": it stays on through the next plain footage cuts while the ranking is said (at most MAX_HOLD s), and goes on
               the first cut that leaves the full board HERO s on screen (else at the end of the hold)
      bg       the shot's own footage (the renderer fills it): no footage under it = nothing drawn (never a board on a bare card)
    Fewer than 2 items with a tier draws nothing and says why; any other bad value falls back and says so."""
    K = _k()
    h = K.hold(hold, t0, dur)
    sp = _spec("gta_ui_tier", items, tiers, title, label, chip, pos)
    if sp is None:
        return None
    if not (isinstance(bg, str) and bg.strip() and os.path.isfile(bg)):
        print("[gta_ui_tier] no footage under it (bg: the shot's own clip): nothing drawn - the board always sits on moving footage")
        return None
    g = GEO["h"]
    end = t0 + dur
    # 2026-11-23 review: a ranking still said when its hold ends dropped its last tiles after the board had begun to leave (items
    # said at 12.2 / 12.45 s of a hold out at 12.40 s: never read). Held, the board may stay on to the end of the last shot it spans
    # (gtakit Hold.room, within MAX_HOLD s) - its words are read that far; a tile that still lands later is left out (_in_time, said)
    room = max(end, min(float(getattr(h, "room", end) or end), t0 + MAX_HOLD)) if h else end
    ws = K.said(ctx, t0, room - t0)
    wt = _from_times(times, sp["items"], "gta_ui_tier")
    src = "times"
    if wt is None:
        wt, src = _word_times(ws, sp["items"], _stop()), "words"
    off = end - (0.0 if h else 0.05)                                    # (not held: off at its own cut - gtakit.exit's rule)
    if h and room > end + FEW:
        land = _beats(wt, t0 + FIRST, room - 1.0)[-1] + LAND            # (where its last tile lands, given the room it may take)
        if land > end - h.fade - SEEN:                                  # the ranking runs on: the board stays HERO s after its last
            end = round(min(room, land + HERO + h.fade), 3)             # tile lands, never past the last shot it spans
            print(f"[gta_ui_tier] its last item lands at {land:.2f} s, after the hold's exit ({t0 + dur - h.fade:.2f} s): the board "
                  f"stays to {end:.2f} s, inside the last shot it spans (to {room:.2f} s)")
            dur, off = end - t0, end
    if ws or src == "times":                                            # (a board with no words to follow - a dry build, a demo
        got = _in_time(sp, wt, t0 + FIRST, off - 1.0, end - (h.fade if h else 0.05), "gta_ui_tier")   # page - keeps its own pace)
        if got is None:
            return None
        sp, wt, drops = got
    else:
        drops = _beats(wt, t0 + FIRST, off - 1.0)
    L = _layout(sp, g)
    unsaid = [it["text"] for it, w in zip(sp["items"], wt) if w is None]
    if unsaid and ws:
        print(f"[gta_ui_tier] {', '.join(repr(x) for x in unsaid[:4])} not said while it is on screen: spread between the items around it")
    if L["dropped_sub"]:
        print(f"[gta_ui_tier] no room for the second line of {', '.join(repr(x) for x in L['dropped_sub'][:3])}: left out")
    eid = ctx.uid("gtut")
    sid = f"#{eid}"
    js = []
    st = _draw(js, sid, sp, L, g, t0, off, drops)
    land = st["lands"][-1]
    out_t = None
    if h:                                                               # held: out on the first cut it spans that leaves the full board
        cand = [c for c in h.cuts if c >= land + HERO - FEW]            # HERO s on screen (never lingering over shots it has no item for)
        if cand and cand[0] + K.AFTER + h.fade < t0 + dur - 0.02:
            out_t = round(cand[0] + K.AFTER, 3)
    K.frame(ctx, K.OVER, corner=_box_corner(L["box"]))                  # its side taken: the game tag goes to the other top corner
    ctx.clip(_html(sp, L, g), t0, dur, 20, cls="gtu-tier gtu-tier-h", eid=eid)
    ctx.js.append(U.script("".join(js)))
    if out_t is not None:
        ctx.js.append(f'tl.to("{sid}",{{opacity:0,duration:{h.fade:.2f},ease:"power1.in"}},{out_t:.3f});'
                      f'tl.set("{sid}",{{opacity:0}},{out_t + h.fade:.3f});')
    else:
        K.exit(ctx, sid, h, t0, dur)
    if times is not None:
        _told(ctx, sp, drops)
    ctx._gtu_tier = dict(st, src=src, words=[None if w is None else round(w, 3) for w in wt], out=out_t, box=L["box"], k=L["k"],
                         cols=L["cols"], rtl=L["rtl"], tiers=list(sp["tiers"]), items=[it["text"] for it in sp["items"]])   # (the selftest reads it)
    return eid


gta_ui_tier.hold_max = MAX_HOLD                                         # (hf_build: gtakit.span's `most` - on screen at most that long)


# ================================================================================================ 9:16: the Shorts device `tier`
def short_tier(D, t, dur=None, items=None, tiers=None, title="", label="", cta="", chip="", accent=None, **_):
    """Ported from gta-components shorts/23-tier-list/index.html (https://github.com/echris6/gta-components, commit 81181fd, MIT,
    Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the Shorts device `tier` - the
    source's 9:16 board, its CSS and tween timings kept, every item on its word, the Short's accent on the top tier, our copies of the
    fonts, its footer only as the story's CTA.

    The Shorts device `tier` (studio.shortstyles.DEVICES["tier"] once registered - SHORTS below): gta_ui_tier's board at the source's
    phone layout (x 72-936, from y 250, board + footer above y 1480) - the whole board of a tier Short. Keys = gta_ui_tier's (items,
    tiers, title, label, chip) + cta + accent (default: shorts.json "accent", else ACCENT); "at" / "t" = when it comes on (a word or
    seconds), "dur" / "until" = how long (default: to the end of the Short). Each item drops ON its word (its own "at" word, else its
    own words said after the one before); cta = the board's footer row, the Short's ONE story-tied CTA (in the video's language - ""
    = none): it comes 0.45 s after the last item lands (on its own words when the narrator says them later), at least CTA_MIN s on
    screen, and the empty "?" slots breathe toward it. Captions hide while it shows (the board is the words); one quiet pop a drop.
      {"type": "tier", "at": "Here's", "until": "end", "label": "My tier list", "title": "Every main GTA, ranked",
       "items": [["C", "GTA 2"], ["B", "GTA III"], ["A", "Vice City"], ["S", "GTA IV"]], "cta": "Where does yours go?"}"""
    sp = _spec("tier", items, tiers, title, label, chip, "left", cta)
    if sp is None:
        return None
    try:
        t = float(t)
        if not math.isfinite(t):
            raise ValueError
    except (TypeError, ValueError):
        print(f"[tier] t {t!r} is no time: nothing drawn")
        return None
    total = float(getattr(D, "total", None) or 1e9)
    rest = total - t if total < 1e8 else 8.0                            # (the whole board: to the end of the Short)
    try:
        from studio import shortdevices as SD                           # (its own shorts.json dict: "dur" given or not, "until")
        dur = SD._dur(D, "tier", t, dur if dur is not None else rest, rest)
    except (Exception, SystemExit) as e:                                # noqa: BLE001 - an "until" word never said (studio.shorts.when
        print(f"[tier] its length could not be read ({e}): to the end of the Short")   # stops with SystemExit), no shortdevices
        dur = rest
    try:
        dur = float(dur)
    except (TypeError, ValueError):
        dur = rest
    dur = max(0.05, min(dur if math.isfinite(dur) and dur > 0 else rest, total - t))
    end = t + dur
    g = GEO["v"]
    acc = accent or (getattr(D, "cfg", None) or {}).get("accent") or ACCENT
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}|rgba?\([\d\s.,%]+\)", str(acc).strip()):
        print(f"[tier] accent {_txt(acc, 30)!r} is not a colour: {ACCENT}")
        acc = ACCENT
    words = getattr(D, "words", None) or []
    ws = [(str(w.get("w", "")), float(w["s"]), float(w.get("e", w["s"]))) for w in words
          if isinstance(w, dict) and _finite(w.get("s")) and t - 0.06 <= float(w["s"]) < end - 0.12]
    try:
        from studio import vlang as VL
        lang = VL.video_lang(words) if words else None
    except Exception:                                                   # noqa: BLE001
        lang = None
    L = _layout(sp, g, cta=bool(sp["cta"]))
    wt = _word_times(ws, sp["items"], _stop(lang))
    room = CTA_MIN + 0.45 if L["cta"] else 0.0
    n_its = len(sp["items"])
    if ws:                                                              # (a tile that would land as the board fades: left out, said -
        got = _in_time(sp, wt, t + FIRST, end - 1.0 - room, end - 0.2, "tier")   # a Short with no words keeps its own pace)
        if got is None:
            return None
        sp, wt, drops = got
    else:
        drops = _beats(wt, t + FIRST, end - 1.0 - room)
    if len(sp["items"]) != n_its:
        L = _layout(sp, g, cta=bool(sp["cta"]))
    land = drops[-1] + LAND
    cta_t = None
    if L["cta"]:
        said = _word_times([w for w in ws if w[1] > land + 0.2], [{"text": sp["cta"], "word": ""}], _stop(lang))[0]
        cta_t = said - 0.1 if said is not None and said - 0.1 <= end - CTA_MIN else land + 0.45
        cta_t = round(max(cta_t, land + 0.45), 3)
        if end - cta_t < CTA_MIN:
            print(f"[tier] no time left for its footer row ({end - cta_t:.2f} s after the last item): left out - a longer \"dur\" shows it")
            cta_t = None
    unsaid = [it["text"] for it, w in zip(sp["items"], wt) if w is None]
    if unsaid and ws:
        print(f"[tier] {', '.join(repr(x) for x in unsaid[:4])} not said while it is on screen: spread between the items around it")
    if L["dropped_sub"]:
        print(f"[tier] no room for the second line of {', '.join(repr(x) for x in L['dropped_sub'][:3])}: left out")
    eid = D.uid("gtut")
    sid = f"#{eid}"
    js = []
    st = _draw(js, sid, sp, L, g, t, end, drops, cta_t)
    style = ""
    if not getattr(D, "_gtu_tier_css", False):                          # its sheet + fonts, once a page (a Short's page has neither)
        D._gtu_tier_css = True
        style = f"<style>{_short_css(D, acc)}</style>"
    trk = getattr(D, "_sd_trk", 59) + 1                                 # (a track of its own: shortdevices' counter)
    D._sd_trk = trk
    D.els.append(f'<div id="{eid}" class="clip gtu-tier gtu-tier-v" data-start="{t:.3f}" data-duration="{dur:.3f}" '
                 f'data-track-index="{trk}" style="left:0;top:0;width:{g["W"]}px;height:{g["H"]}px;z-index:26">{style}{_html(sp, L, g)}</div>')
    js.append(f'tl.to("{sid}",{{opacity:0,duration:0.2,ease:"power1.in"}},{end - 0.2:.3f});tl.set("{sid}",{{opacity:0}},{end - 0.01:.3f});')
    D.js.append(U.script("".join(js)))
    if callable(getattr(D, "hide_caps", None)):
        D.hide_caps(t, end)                                             # (the board is the words: captions under it would double them)
    if callable(getattr(D, "sfx", None)):
        for x in st["lands"][:12]:
            try:
                D.sfx(x, "pop", 0.1)                                    # (one quiet pop a drop; the sound pass may replace them)
            except Exception:                                           # noqa: BLE001
                break
    D._gtu_tier = dict(st, words=[None if w is None else round(w, 3) for w in wt], box=L["box"], k=L["k"], cols=L["cols"], rtl=L["rtl"],
                       dur=round(dur, 3), tiers=list(sp["tiers"]), items=[it["text"] for it in sp["items"]])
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
            print(f"[tier] font {f} not copied ({e}): the page falls back to a system font")
        faces.append(f"@font-face{{font-family:'{fam}';src:url('fonts/{f}');font-weight:{w}}}")
    return "".join(faces) + (U.CSS + CSS).replace("__A__", accent)


SHORTS = {"tier": short_tier}                                           # (the integrator registers it in studio.shortstyles.DEVICES)


# ================================================================================================ motion_gtaui.demo()'s turn
def demo(D):
    """its turn in the 16:9 reel (Rockstar's official GTA 6 footage only): a tier board of the trailers' moments held over the next
    plain shots, each item dropping ON its word while its footage shows it - the highway into Vice City, the beach gym, the jet ski
    jump, Brian's Marina -, the full board on screen through the boatyard shot after it"""
    K = _k()
    c1 = D.clip("gtut_highway", "trailer2", 34.7, 3.0)
    a = D.foot(c1, 3.0)
    D.foot(D.clip("gtut_gym", "trailer2", 38.5, 2.3), 2.3)
    D.foot(D.clip("gtut_jetski", "trailer2", 140.1, 1.7), 1.7)
    D.foot(D.clip("gtut_marina", "launch", 4.45, 1.85), 1.85)
    D.foot(D.clip("gtut_boatyard", "launch", 6.4, 1.9), 1.9)
    D.say("S tier, Vice City.", a + 0.35, 0.3)
    D.say("A tier, the beach gym", a + 3.1, 0.3)
    D.say("and the jet skis.", a + 5.35, 0.3)
    D.say("B tier, the marina.", a + 6.3, 0.28)
    h = K.Hold.demo(a, [a + 3.0, a + 5.3, a + 7.0, a + 8.85])
    D.call(gta_ui_tier, a, h.dur, items=[["S", "Vice City"], ["A", "Beach gym"], ["A", "Jet skis"], ["B", "Marina"]],
           tiers=["S", "A", "B", "C"], title="GTA 6 trailer moments, ranked", label="My tier list", hold=h, bg=c1)
