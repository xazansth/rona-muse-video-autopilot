# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ported from gta-components components/49-status-banner/long-form/index.html + components/49-status-banner/shorts/index.html +
shorts/10-mission-passed/index.html + shorts/09-wasted-stamp/index.html (https://github.com/echris6/gta-components, commit 81181fd,
MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the four results as ONE template and
ONE Shorts device, rebuilt as our own code - Python params instead of CONFIG, our fonts and the host style's accent, CSS 3D / SVG /
CSS filters instead of Three.js, their glyph meshes and look.js, the shot's own footage (a slowed copy made before the page instead of
their baked clips), every step on its word.

GTA UI - RESULT (2026-11-22, handoffs/2026-11-22-gta-components.md item 2 on the owner's PC; the owner's yes the same day: the game's
own words WASTED / BUSTED / MISSION PASSED / FAILED in our fonts + the host accent + the RECREATION chip): the game's result screen as
our banner over the shot's own moving footage - one template, four kinds that share the band, the grade and the word slam.
  passed   MISSION PASSED in one wide line (Archivo Expanded 900): on the hit the held shot drains to grey, a smoked-glass band (a blurred
           copy of the shot clipped to it) splits open from a line in the accent, the letters flip up one by one (a CSS rotateX in
           perspective, a drop-shadow bloom), a light sweep paints the colour back (a moving mask on a colour copy); the payout the line
           says rolls in on our digit strip (sizes fitted in Python) and lands ON its word: a punch, an exposure pulse, a streak
  failed   MISSION / FAILED + the reason as said: the band cuts in on the hit, the world drains to cold mono keeping only bright red (an
           SVG feColorMatrix tweened on the template's own copy of the shot), an exposure pulse, a shake and a push on that copy
  wasted   the death-cam: the shot at real speed to the hit, then a slowed, frame-blended copy of it (made before the page: setpts +
  busted   framerate - a Short: the replay device's mci slow pass) under a tone curve (an SVG feComponentTransfer) that drains it to
           mono; letterbox bars cut in, the band wipes in, the word slams (its letters' tracking, a blur, an RGB split, a flash and a
           shake on the footage only), a glint crosses the band; busted keeps only bright red / blue (an SVG key) and empties the wanted
           stars the line says
Every drawn word is a param in the video's language (English defaults; Arabic / Hebrew lines read right to left and move word by
word); the honesty chip (RECREATION · NOT REAL GAMEPLAY) is always on; no hold - it lands on its cut (everything is gone by the shot's
cut). WASTED / BUSTED / FAILED never in the video's first 7 s (HYPE FIRST): there it draws nothing and says why. No footage under it
(a card shot): nothing drawn, said - it never becomes a static text card.
  SHORTS = {"result": short_result}   the same four on a Short (9:16, the clip box of the bars / window layouts too) - for
                                      studio.shortstyles.DEVICES (its keys + shorts.json examples: short_result's docstring)
python tools/gta_ui_result_selftest.py tests it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re, shutil, subprocess, unicodedata

from studio import gtaui as U

KINDS = ("passed", "failed", "wasted", "busted")
_ALIAS = {"pass": "passed", "complete": "passed", "completed": "passed", "success": "passed", "win": "passed", "mission_passed": "passed",
          "mission passed": "passed", "fail": "failed", "mission_failed": "failed", "mission failed": "failed", "lose": "failed",
          "dead": "wasted", "death": "wasted", "died": "wasted", "arrest": "busted", "arrested": "busted", "bust": "busted",
          "caught": "busted"}
WORDS = {"passed": ("MISSION PASSED", ""), "failed": ("FAILED", "MISSION"), "wasted": ("WASTED", ""), "busted": ("BUSTED", "")}
VIOLENT = ("failed", "wasted", "busted")       # HYPE FIRST (rule 6): never in the video's first FIRST_S seconds
FIRST_S = 7.0
MIN_LEN = 1.2                                  # a shot shorter than this (hit to cut) is too short to read a result
SLOW_RANGE = (1.0, 3.0)                        # the death-cam: how many times slower (1 = no slow pass)
MAX_STARS = 6
CAP = 400                                      # a text param is read this far, then cut after a whole word to its own size (_P.cap)
_V = 1                                         # bump when a cached slowed copy would come out different
HON_H = 34                                     # the honesty chip's height (studio/gtaui/__init__.py CSS)
SW, SH = 1080, 1920                            # a Short's page
CURRENCY = set("$€£¥₹₩₽¢₺₦₴₱")
LUMA = (0.2126, 0.7152, 0.0722)
COLD = (0.92, 0.98, 1.10)                      # failed's cold cast on the mono grade (R, G, B)
RED_KEY = "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  7 -7 -1.5 0 -2.6"     # alpha = 7R - 7G - 1.5B - 2.6: bright saturated red only
BLUE_KEY = "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -4 -5 8 0 -3.2"      # alpha = 8B - 4R - 5G - 3.2: bright police blue only (not the sky, not cyan)

PLANNER = ('  {{"type":"gta_ui_result","kind":"passed|failed|wasted|busted","payout":"<passed: the payout exactly as the line says it, '
           'else leave it out>","reason":"<failed: the reason as said, else leave it out>","stars":<busted: the wanted stars the line '
           'says, else leave it out>,"at_word":"<the word it slams on>"}} the game\'s result screen as our banner over the shot (its '
           'RECREATION chip comes by itself; it lands on its cut, no hold): passed on a finished mission / heist / money line, failed '
           'on a fail line over a police or crash shot, wasted / busted on the clip that shows it (busted on police lines); "title" / '
           '"kicker" / "reason" / "chip" in the video\'s language (English by default: MISSION PASSED, MISSION + FAILED, WASTED, BUSTED) '
           '- never in the first 7 s, never on a person being hit, at most one every ~2 min, never two in a row')


def _k():
    """studio/gtakit.py: the word times, the game-tag frame (imported when a template runs - this module's top stays light)"""
    from studio import gtakit as K
    return K


# ================================================================================================ small helpers
def _n(v, d=0.0):
    """a finite float (a bad / missing value = d)"""
    try:
        x = float(v)
    except (TypeError, ValueError, OverflowError):
        return d
    return x if math.isfinite(x) else d


def _t(x):
    """a timeline position (seconds, 3 decimals - never NaN / Infinity)"""
    return f"{_n(x):.3f}"


def _v(x, n=4):
    s = f"{_n(x):.{n}f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _js(d):
    """a JS object literal from a dict: numbers finite + rounded, strings quoted (U.js: safe inside the page's inline <script>),
    nested dicts - never an expression or a function"""
    out = []
    for k, v in d.items():
        if isinstance(v, dict):
            out.append(f"{k}:{_js(v)}")
        elif isinstance(v, bool):
            out.append(f"{k}:{'true' if v else 'false'}")
        elif isinstance(v, (int, float)):
            out.append(f"{k}:{_v(v)}")
        else:
            out.append(f"{k}:{U.js(str(v))}")
    return "{" + ",".join(out) + "}"


def _set(sel, d, at):
    return f"tl.set({U.js(sel)},{_js(d)},{_t(at)});"


def _to(sel, d, at):
    return f"tl.to({U.js(sel)},{_js(d)},{_t(at)});"


def _ft(sel, a, b, at):
    return f"tl.fromTo({U.js(sel)},{_js(a)},{_js(b)},{_t(at)});"


def _txt(v, n=80):
    """a text param as clean one-line text (None / False = none, a list = its parts joined, a dict = none)"""
    if v is None or v is False or isinstance(v, (dict, set)):
        return ""
    if isinstance(v, (list, tuple)):
        v = " ".join(str(x) for x in v if x is not None and not isinstance(x, (dict, list, tuple)))
    return re.sub(r"\s+", " ", str(v)).strip()[:n]


def _isvid(p):
    return str(p or "").lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v"))


def _glyphs(text):
    """the letters of a line as the flip / tracking animates them, a combining accent kept with its letter - None when the script must
    stay whole (Arabic, Hebrew, Devanagari, Thai ...: its letters join or reorder, so the line moves word by word)"""
    out = []
    for c in str(text or ""):
        if unicodedata.combining(c) and out:
            out[-1] += c
            continue
        if c.isalpha() and not any(s in unicodedata.name(c, "") for s in ("LATIN", "GREEK", "CYRILLIC")):
            return None
        out.append(c)
    return out


def _w(text, px, face, weight, ls=0.0, letters=False):
    """the width (px) one line takes: U.text_w (Chrome's way); letters = drawn one letter a box (no kerning between them)"""
    gl = _glyphs(text) if letters else None
    if not gl:
        return U.text_w(text, px, face, weight, ls)
    return sum(U.text_w(g, px, face, weight, 0.0) for g in gl) + ls * px * len(gl)


def _fit(text, width, px, min_px, face, weight, ls=0.0, letters=False):
    """the largest whole size (<= px, >= min_px) at which the line fits width (widths are linear in the size)"""
    w1 = _w(text, 100.0, face, weight, ls, letters) / 100.0
    best = px if w1 <= 0 else min(px, width / w1)
    return int(max(min_px, min(px, best)))


def _hex(c):
    """#RRGGBB (a bad colour: the GTA UI fallback accent)"""
    s = str(c or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", s):
        return s.upper()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", s):
        return "#" + "".join(x * 2 for x in s[1:]).upper()
    return "#FF2E93"                                         # (= studio/motion_gtaui.py ACCENT, Game Hype's pink)


# ================================================================================================ the params
class _P:
    """the template's / device's params, cleaned (every bad value falls back to its default and says so)"""

    def __init__(self, who, kind, title, kicker, reason, payout, stars, slow, chip):
        self.who, self.notes = who, []
        k = re.sub(r"\s+", " ", str(kind or "").strip().lower()).replace("-", "_")
        k = _ALIAS.get(k, k)
        if k not in KINDS:
            self.say(f"kind {_txt(kind, 24)!r} unknown (passed | failed | wasted | busted): passed")
            k = "passed"
        self.kind = k
        w0, k0 = WORDS[k]
        tt = _txt(title, CAP)
        kk = None if kicker is None else _txt(kicker, CAP)
        if k == "failed" and tt and kk is None and " " in tt:       # "MISSION FAILED" as one title: MISSION / FAILED
            kk, tt = tt.rsplit(" ", 1)
        tt = self.cap(tt, 40, "title")
        kk = None if kk is None else self.cap(kk, 30, "kicker") if k == "failed" else kk
        self.title = (tt or w0).upper()
        self.kicker = (k0 if kk is None else kk).upper() if k == "failed" else ""
        if kk and k != "failed":
            self.say(f"a kicker is for failed only - {kk!r} left out")
        self.reason = self.cap(_txt(reason, CAP), 60, "reason") if k == "failed" else ""
        if _txt(reason) and k != "failed":
            self.say("a reason is for failed only - left out")
        pay = "" if isinstance(payout, bool) else _txt(payout, 24)
        if isinstance(payout, (int, float)) and not isinstance(payout, bool) and _n(payout, None) is not None:
            pay = f"{int(payout):,}" if float(payout).is_integer() else f"{payout:g}"
        self.payout = pay if k == "passed" else ""
        if pay and k != "passed":
            self.say("a payout is for passed only - left out")
        st = 0
        if stars not in (None, "", 0, False):
            st = int(_n(stars)) if _n(stars, None) is not None else -1
            if st < 0:
                self.say(f"stars {_txt(stars, 12)!r} is not a number of stars: none")
                st = 0
            if st > MAX_STARS:
                self.say(f"stars {st}: at most {MAX_STARS}")
                st = MAX_STARS
        self.stars = st if k == "busted" else 0
        if st and k != "busted":
            self.say("wanted stars are for busted only - left out")
        sl = _n(slow, None)
        if sl is None:
            self.say(f"slow {_txt(slow, 12)!r} is not a number: 2")
            sl = 2.0
        self.slow = round(max(SLOW_RANGE[0], min(SLOW_RANGE[1], sl)), 3)
        self.chip = None if chip in (None, False) else (_txt(chip, 60) or None)

    def say(self, msg):
        self.notes.append(msg)
        print(f"[{self.who}] {msg}")

    def cap(self, s, n, what):
        """a drawn text longer than n letters cut after its last whole word that fits, with "…" (never a word cut in two - a 67-letter
        German reason drew "...bevor du entkommen k", 2026-11-23 review) - said; one word longer than that alone: cut in it, "…" """
        s = str(s or "")
        if len(s) <= n:
            return s
        words, out = s.split(" "), ""
        for w in words:
            nxt = (out + " " + w) if out else w
            if len(nxt) + 1 > n:
                break
            out = nxt
        out = (out.rstrip(" ,;:-–—") or s[:n - 1].rstrip()) + "…"
        self.say(f"its {what} is {len(s)} letters (at most {n}): cut after a whole word - {out!r} (shorten it to fit)")
        return out

    def count(self):
        """how many boxes the title animates (passed: its letters / words), how many stars empty (busted)"""
        if self.kind == "passed":
            gl = _glyphs(self.title)
            return len([x for x in gl if x != " "]) if gl is not None else len(self.title.split())
        return self.stars if self.kind == "busted" else 0


def _hit(K, p, ws, t0, end, at_word):
    """the hit (page time): ON its word - the plan's at_word, else the banner's own words said in the shot (WASTED, the kicker ...) -
    else on the cut (wasted / busted: a short real-speed lead-in first). Never so late that the result has no time on screen."""
    room = 1.4 if p.kind in ("wasted", "busted") else 1.15
    latest = max(t0, end - room)
    for w in (at_word, p.title, p.kicker):
        if not _txt(w):
            continue
        tw = K.first_said(ws, _txt(w), t0 - 0.12, loose=True)
        if tw is not None and t0 - 0.06 <= tw <= latest:
            return round(max(tw, t0), 3), f"on '{_txt(w)}' at {tw:.2f} s"
    lead = max(0.0, min(0.8, end - t0 - 2.4)) if p.kind in ("wasted", "busted") else 0.0
    return round(min(t0 + lead, latest), 3), ""


# ================================================================================================ the frame's layout
def _geom(W, H, x0=0.0, y0=0.0):
    """every position of the banner from its picture's size (16:9 = the long-form frame, 9:16 = a Short or its clip box)"""
    W, H = float(W), float(H)
    if W >= H:                                               # 16:9 (the band at 48 %, 300 px tall on 1080)
        g = dict(tx=x0 + W / 2, by=y0 + H * 0.4815, bh=H * 0.2778, title_w=W * 0.75, title_px=H * 0.139, pay_w=W * 0.52,
                 pay_px=H * 0.089, kick_px=H * 0.0315, hero_w=W * 0.57, hero_px=H * 0.157, reason_w=W * 0.78, reason_px=H * 0.037,
                 word_w=W * 0.458, word_px=H * 0.176, rib=H * 0.2185, bar_open=H * 0.128, bar_hold=H * 0.157, star=H * 0.0426)
    else:                                                    # 9:16 (the text column centred on the Shorts safe zone, x 72-936)
        g = dict(tx=x0 + W * 0.4667, by=y0 + H * 0.46875, bh=H * 0.198, title_w=W * 0.8, title_px=W * 0.0815, pay_w=W * 0.70,
                 pay_px=W * 0.185, kick_px=W * 0.028, hero_w=W * 0.722, hero_px=W * 0.152, reason_w=W * 0.8, reason_px=W * 0.037,
                 word_w=W * 0.70, word_px=W * 0.148, rib=H * 0.109, bar_open=H * 0.2865, bar_hold=H * 0.323, star=W * 0.037)
    g.update(W=W, H=H, x0=float(x0), y0=float(y0), wide=W >= H, sk=H * 150 / 1080)
    return g


def _px(x):
    """a CSS length in a tweened string, never with a trailing ".0": GSAP takes the text after a value's number as its unit, so
    "2630.0px" reads as unit ".0px" against a start in "px" and falls back to a layout-dependent unit conversion - the colour mask of
    a real page stayed put mid-sweep on the renderer (2026-11-22)"""
    return _v(x, 1) + "px"


def _poly0(g):
    """the colour copy's mask before the sweep (empty: left of the frame) and after it (the whole frame) - the sweep's centre line"""
    W, H, sk = g["W"], g["H"], g["sk"]
    return (f"polygon(0px 0px,{_px(-560 + sk)} 0px,{_px(-560 - sk)} {_px(H)},0px {_px(H)})",
            f"polygon(0px 0px,{_px(W + 560 + sk)} 0px,{_px(W + 560 - sk)} {_px(H)},0px {_px(H)})")


def _skew(g):
    return -round(math.degrees(math.atan(2 * g["sk"] / g["H"])), 2)


# ================================================================================================ the drawing
def _letters(text, cls, sp_w):
    """the line as boxes: one a letter (Latin / Greek / Cyrillic, accents kept with their letter) or one a word (a script that joins
    or reorders) -> (html, how many boxes, "l" | "w")"""
    gl = _glyphs(text)
    if gl is None:
        parts = [w for w in text.split(" ") if w]
        return "".join(f'<span class="{cls} l{i}">{U.esc(w)}</span>' for i, w in enumerate(parts)), len(parts), "w"
    out, n = [], 0
    for g in gl:
        if g == " ":
            out.append(f'<span class="gtu-result-sp" style="width:{sp_w:.1f}px"></span>')
            continue
        out.append(f'<span class="{cls} l{n}">{U.esc(g)}</span>')
        n += 1
    return "".join(out), n, "l"


def _line(cls, x, y, w, px, inner, rtl=False, style=""):
    """a centred one-line box: its centre at (x, y), px its font size (the box is one line tall)"""
    d = ' dir="rtl"' if rtl else ""
    return (f'<div class="gtu-result-line {cls}"{d} style="left:{x - w / 2:.1f}px;top:{y - px * 0.58:.1f}px;width:{w:.1f}px;'
            f'height:{px * 1.16:.1f}px;font-size:{px:.0f}px{";" + style if style else ""}">{inner}</div>')


def _pay_tokens(text):
    """the payout as the line writes it -> [("d", "2") | ("c", "$") | ("s", ",") | ("w", "million")]: an ASCII digit = a column of
    our digit strip, a currency sign = small and raised, a word = small, anything else (separators, spaces) = as written"""
    toks = []
    for ch in str(text or ""):
        if ch in "0123456789":
            toks.append(("d", ch))
        elif ch in CURRENCY or unicodedata.category(ch) == "Sc":
            toks.append(("c", ch))
        elif ch.isalpha():
            if toks and toks[-1][0] == "w":
                toks[-1] = ("w", toks[-1][1] + ch)
            else:
                toks.append(("w", ch))
        else:
            toks.append(("s", ch))
    return toks


def _pay_layout(text, width, px_max, px_min):
    """(font px, its line height, tokens with their widths, total width): the payout fitted to its box in Python - every digit
    column as wide as the widest digit (it rolls through all ten)"""
    toks = _pay_tokens(text)

    def widths(px):
        dw = max(U.text_w(d, px, U.BODY, 800) for d in "0123456789")
        out = []
        for kind, s in toks:
            if kind == "d":
                out.append(dw)
            elif kind == "c":
                out.append(U.text_w(s, px * 0.55, U.BODY, 800) + px * 0.05)
            elif kind == "w":
                out.append(U.text_w(s, px * 0.5, U.BODY, 800) + px * 0.06)
            else:
                out.append(max(U.text_w(s, px, U.BODY, 800), px * 0.12 if s == " " else 0.0))
        return out
    tot = sum(widths(100.0)) / 100.0
    px = int(max(px_min, min(px_max, width / tot))) if tot > 0 else int(px_max)
    ws = widths(px)
    return px, int(math.ceil(px * 1.08)), list(zip(toks, ws)), sum(ws)


def _star_pts():
    pts = []
    for i in range(10):
        r = 46.0 if i % 2 == 0 else 19.5
        a = math.pi / 2 + i * math.pi / 5
        pts.append(f"{50 + r * math.cos(a):.1f},{50 - r * math.sin(a):.1f}")
    return " ".join(pts)


_STAR = _star_pts()


def _table(fn, n=11):
    return " ".join(f"{max(0.0, min(1.0, fn(i / (n - 1)))):.4f}" for i in range(n))


# the death-cam's tone curves (our own, each with its contrast): wasted = a highlight shoulder (sunlit paint and smoke keep their
# texture), busted = a crushed noir (shadows to black, the upper mids lifted)
IDENT = _table(lambda x: x)
CURVE = {"wasted": _table(lambda x: (0.955 * (1 - (1 - x) ** 1.32) - 0.5) * 1.14 + 0.5),
         "busted": _table(lambda x: (max(0.0, (x - 0.07) / 0.93) ** 0.8 - 0.5) * 1.2 + 0.5)}


def _mono(g, lift=1.5, off=-0.06):
    """failed's grade at g (0 = the shot as it is, 1 = cold mono): an feColorMatrix's values"""
    rows = []
    for i in range(3):
        row = [(1 - g) * (1.0 if i == j else 0.0) + g * LUMA[j] * lift * COLD[i] for j in range(3)]
        rows.append(" ".join(f"{v:.4f}" for v in row) + f" 0 {g * off:.4f}")
    return "  ".join(rows) + "  0 0 0 1 0"


def _defs(eid, kind):
    """the SVG grade of the template's own copy of the shot (none for passed: a CSS grey there)"""
    if kind == "passed":
        return ""
    head = (f'<svg class="gtu-result-defs" width="0" height="0" aria-hidden="true"><filter id="{eid}g" x="0" y="0" width="100%" '
            f'height="100%" color-interpolation-filters="sRGB">')
    if kind == "failed":
        body = (f'<feColorMatrix class="gtu-result-mono" in="SourceGraphic" type="matrix" values="{_mono(0)}" result="m"/>'
                f'<feColorMatrix in="SourceGraphic" type="matrix" values="{RED_KEY}" result="kr"/>'
                '<feColorMatrix in="SourceGraphic" type="saturate" values="1.3" result="hot"/>'
                '<feComposite in="hot" in2="kr" operator="in" result="r"/><feMerge><feMergeNode in="m"/><feMergeNode in="r"/></feMerge>')
    else:
        fn = "".join(f'<feFunc{c} class="gtu-result-fn" type="table" tableValues="{IDENT}"/>' for c in "RGB")
        body = ('<feColorMatrix class="gtu-result-sat" in="SourceGraphic" type="saturate" values="1" result="s"/>'
                f'<feComponentTransfer in="s" result="c">{fn}</feComponentTransfer>')
        if kind == "busted":                             # BUSTED's selective colour: only bright red / blue (the lights) survive
            body += (f'<feColorMatrix in="SourceGraphic" type="matrix" values="{RED_KEY}" result="kr"/>'
                     f'<feColorMatrix in="SourceGraphic" type="matrix" values="{BLUE_KEY}" result="kb"/>'
                     '<feColorMatrix in="SourceGraphic" type="saturate" values="1.35" result="hot"/>'
                     '<feComposite in="hot" in2="kr" operator="in" result="r"/><feComposite in="hot" in2="kb" operator="in" result="b"/>'
                     '<feMerge><feMergeNode in="c"/><feMergeNode in="r"/><feMergeNode in="b"/></feMerge>')
    return head + body + "</filter></svg>"


def _plan(kind, t0, end, h, n, pay_land=None, has_pay=False):
    """the banner's beats (page times) from its hit to its cut - squeezed on a short shot, never past the cut"""
    T = {"h": h, "end": end, "chip": h + 0.08}
    if kind == "passed":
        x_out = end - 0.42
        fd, st, sd = 0.46, min(0.024, 0.3 / max(n - 1, 1)), 0.78
        need = 0.12 + (n - 1) * st + fd + sd + 0.2
        if x_out - h < need:                              # a short shot: a quicker flip and sweep
            k = max(0.35, (x_out - h) / need)
            fd, st, sd = max(0.26, fd * k), st * k, max(0.4, sd * k)
        T.update(x_out=x_out, flip=h + 0.12, st=st, fd=fd, sd=sd)
        T["lock"] = T["flip"] + max(n - 1, 0) * st + fd
        T["sweep"] = T["lock"] - 0.05 if T["lock"] - 0.05 + sd <= x_out - 0.05 else None
        if has_pay:
            rise_d = 0.45
            dflt = max((T["sweep"] if T["sweep"] is not None else T["lock"]) + 0.26, h + 0.5) + rise_d
            land = pay_land if (pay_land is not None and h + 0.55 <= pay_land <= x_out - 0.35) else min(dflt, x_out - 0.35)
            rise = max(h + 0.2, land - rise_d)
            T.update(pay_rise=rise, pay_land=max(land, rise + 0.2))
    elif kind == "failed":
        T.update(x_out=end - 0.42, kick=max(t0, h - 0.38), reason=h + 0.3)
    else:
        x_out = max(h + 0.5, end - 0.72)
        T.update(x_out=x_out, band_out=x_out + 0.08, shut=max(x_out + 0.1, end - 0.45), stars=h + 0.3)
        T["tight"] = h + 0.6 if T["shut"] - (h + 0.6) >= 0.4 else None
        T["glint"] = h + 1.1 if kind == "wasted" and h + 1.1 + 0.8 <= x_out else None
        T["clear"] = None
        if n:                                             # the wanted stars empty right to left late in the hold
            c = x_out - 0.25 - 0.16 * n
            if c >= T["stars"] + 0.45 + 0.06 * n:
                T["clear"] = c
    return T


def _draw(eid, p, g, T, foot):
    """the banner's HTML and timeline calls (each one a literal tl call with numeric times and named eases) from its params, its
    layout (g), its beats (T) and the footage layers the caller made (foot: base / col / band HTML) -> (html, [js])"""
    K = p.kind
    sid = f"#{eid}"
    death = K in ("wasted", "busted")
    W, H, x0, y0, tx, bh = g["W"], g["H"], g["x0"], g["y0"], g["tx"], g["bh"]
    by = y0 + H / 2 if death else g["by"]                  # (the death-cam's band sits on its letterbox's centre)
    h, end, x_out = T["h"], T["end"], T["x_out"]
    js, parts, lock = [], [_defs(eid, K)], []
    S = lambda c: f"{sid} .gtu-result-{c}"                   # noqa: E731
    E2 = f"{S('et')},{S('eb')}"
    box = f"left:{x0:.1f}px;top:{y0:.1f}px;width:{W:.1f}px;height:{H:.1f}px"

    # ---- the footage (the template's own copies of the shot) + its camera
    flash = '<div class="gtu-result-flash"></div>' if death else ""
    fstyle = f' style="filter:url(#{eid}g)"' if death else ""
    parts.append(f'<div class="gtu-result-cam" style="{box}"><div class="gtu-result-push"><div class="gtu-result-expo">'
                 f'<div class="gtu-result-foot"{fstyle}>{foot.get("base", "")}{foot.get("col", "")}</div></div></div>{flash}</div>')

    # ---- the band: a blurred copy of the shot clipped to it, smoked; its lines in the accent
    rib = g["rib"] if death else bh
    bt, bb = by - y0 - rib / 2, H - (by - y0 + rib / 2)                  # its insets in the picture box
    closed = f"inset({_px(by - y0)} 0px {_px(H - (by - y0))} 0px)"              # (_px: never "370.0px" in a tweened string)
    opened = f"inset({_px(bt)} 0px {_px(bb)} 0px)"
    left0, right0 = f"inset({_px(bt)} {_px(W)} {_px(bb)} 0px)", f"inset({_px(bt)} 0px {_px(bb)} {_px(W)})"
    parts.append(f'<div class="gtu-result-band" style="{box};clip-path:{left0 if death else closed}">{foot.get("band", "")}'
                 f'<i class="gtu-result-tint" style="top:{bt:.1f}px;height:{rib:.1f}px"></i></div>')
    if not death:
        parts.append(f'<i class="gtu-result-shade gtu-result-st" style="left:{x0:.1f}px;top:{by - bh / 2 - 90:.1f}px;width:{W:.1f}px;'
                     f'height:90px"></i><i class="gtu-result-shade gtu-result-sb" style="left:{x0:.1f}px;top:{by + bh / 2:.1f}px;'
                     f'width:{W:.1f}px;height:90px"></i>')
    if K == "passed" or T.get("glint"):
        parts.append(f'<div class="gtu-result-sweep{" gtu-result-glint" if death else ""}" style="left:{x0:.1f}px;top:{y0 - 60:.1f}px;'
                     f'width:520px;height:{H + 120:.1f}px"></div>')
    for c, y in (("et", by - rib / 2), ("eb", by + rib / 2)):
        yy = by if K == "passed" else y                  # (passed: both lines start on the band's centre line and split open)
        parts.append(f'<i class="gtu-result-edge gtu-result-{c}" style="left:{x0:.1f}px;top:{yy - 1.5:.1f}px;width:{W:.1f}px;'
                     f'transform-origin:{"0% 50%" if death else "50% 50%"}"></i>')
    if death:
        parts.append(f'<div class="gtu-result-bars" style="{box}"><i class="gtu-result-bt" style="height:{H / 2:.1f}px"></i>'
                     f'<i class="gtu-result-bb" style="height:{H / 2:.1f}px"></i></div>')

    # ---- the words, and each kind's beats
    if K == "passed":
        has_pay = bool(p.payout)
        ty = by - bh * 0.15 if has_pay else by
        px_max = g["title_px"] * (0.88 if has_pay else 1.0)
        rtl = U.rtl(p.title)
        letters = _glyphs(p.title) is not None
        px = _fit(p.title, g["title_w"], px_max, px_max * 0.4, U.BANNER, 900, 0.02, letters)
        sp = U.text_w(" ", px, U.BANNER, 900) + 0.02 * px
        inner, n, mode = _letters(p.title, "gtu-result-l", sp)
        gap = f"gap:{sp:.1f}px" if mode == "w" else ""
        tw = min(W, g["title_w"] * 1.1)
        lock.append(_line("gtu-result-bloom gtu-result-title", tx, ty, tw, px, U.esc(p.title), rtl))
        lock.append(f'<div class="gtu-result-glow">{_line("gtu-result-title", tx, ty, tw, px, inner, rtl, gap)}</div>')
        for i in range(n):                                # each letter flips up off its back, rocks past upright and locks
            js.append(_ft(f"{S('l')}.l{i}", {"opacity": 0, "rotationX": -96, "y": round(px * 0.18, 1)},
                          {"opacity": 1, "rotationX": 0, "y": 0, "duration": T["fd"], "ease": "back.out(1.9)"}, T["flip"] + i * T["st"]))
        if has_pay:
            ppx, lh, toks, pw = _pay_layout(p.payout, g["pay_w"], g["pay_px"], g["pay_px"] * 0.45)
            py = by + bh * (0.2 if g["wide"] else 0.16)
            cols, cells_html, j = [], [], 0
            for (k_, s_), w_ in toks:
                if k_ == "d":
                    steps = (1 + min(2, j)) * 10 + int(s_)        # the low digits spin more: a counter's roll
                    cells = "".join(f"<i>{q % 10}</i>" for q in range(steps + 1))
                    cells_html.append(f'<span class="gtu-result-dcol c{j}" style="width:{w_:.1f}px;height:{lh}px">'
                                      f'<span class="gtu-result-dstrip" style="line-height:{lh}px">{cells}</span></span>')
                    cols.append((j, steps))
                    j += 1
                elif k_ == "c":
                    cells_html.append(f'<span class="gtu-result-dsym" style="width:{w_:.1f}px;font-size:{ppx * 0.55:.0f}px;'
                                      f'line-height:{ppx * 0.55:.0f}px;margin-top:{lh * 0.16:.0f}px">{U.esc(s_)}</span>')
                elif k_ == "w":
                    cells_html.append(f'<span class="gtu-result-dsym" style="width:{w_:.1f}px;font-size:{ppx * 0.5:.0f}px;'
                                      f'line-height:{lh}px">{U.esc(s_)}</span>')
                else:
                    cells_html.append(f'<span class="gtu-result-dsym" style="width:{w_:.1f}px;line-height:{lh}px">'
                                      f'{"&nbsp;" if s_ == " " else U.esc(s_)}</span>')
            pd = ' dir="rtl"' if U.rtl(p.payout) else ""
            lock.append(f'<div class="gtu-result-pay"{pd} style="left:{tx - pw / 2 - 20:.1f}px;top:{py - lh / 2:.1f}px;width:{pw + 40:.1f}px;'
                        f'height:{lh}px;font-size:{ppx}px"><div class="gtu-result-payg"><div class="gtu-result-payk">'
                        f'{"".join(cells_html)}</div></div></div>')
            lock.append(f'<i class="gtu-result-streak" style="left:{x0 - W * 0.05:.1f}px;top:{py - 120:.1f}px;width:{W * 1.1:.1f}px;'
                        f'height:240px"></i>')
            rise, land = T["pay_rise"], T["pay_land"]
            js.append(_ft(S("pay"), {"opacity": 0, "y": round(lh * 0.4, 1), "filter": "blur(10px)"},
                          {"opacity": 1, "y": 0, "filter": "blur(0px)", "duration": 0.42, "ease": "expo.out"}, rise))
            js.append(_set(S("pay"), {"filter": "none"}, rise + 0.43))
            for jj, steps in cols:                        # every column lands on the payout's word, together
                js.append(_ft(f"{S('dcol')}.c{jj} .gtu-result-dstrip", {"y": 0},
                              {"y": -steps * lh, "duration": land - rise, "ease": "power2.out"}, rise))
            js.append(_set(S("payk"), {"scale": 1.07}, land))             # the landing: a punch, an exposure pulse, a streak
            js.append(_to(S("payk"), {"scale": 1, "duration": 0.45, "ease": "expo.out"}, land))
            js.append(_set(S("expo"), {"filter": "brightness(1.5)"}, land - 0.033))
            js.append(_to(S("expo"), {"filter": "brightness(1)", "duration": 0.4, "ease": "power2.out"}, land + 0.033))
            js.append(_ft(S("streak"), {"opacity": 0, "scaleX": 0.5}, {"opacity": 1, "scaleX": 1, "duration": 0.033, "ease": "none"},
                          land - 0.033))
            js.append(_to(S("streak"), {"opacity": 0, "scaleY": 0.6, "duration": 0.42, "ease": "power2.in"}, land + 0.2))
        # the grey drain on the hit, the band splitting open from its line, the light sweep that paints the colour back
        js.append(_ft(S("base"), {"filter": "grayscale(0) contrast(1) brightness(1)"},
                      {"filter": "grayscale(1) contrast(1.2) brightness(0.82)", "duration": 0.28, "ease": "power1.inOut"}, h))
        js.append(_ft(E2, {"opacity": 1, "scaleX": 0}, {"scaleX": 1, "duration": 0.16, "ease": "expo.out"}, h))
        js.append(_to(S("et"), {"y": round(-bh / 2, 1), "duration": 0.34, "ease": "back.out(1.5)"}, h + 0.1))
        js.append(_to(S("eb"), {"y": round(bh / 2, 1), "duration": 0.34, "ease": "back.out(1.5)"}, h + 0.1))
        js.append(_ft(S("band"), {"clipPath": closed}, {"clipPath": opened, "duration": 0.34, "ease": "back.out(1.5)"}, h + 0.1))
        js.append(_ft(f"{S('st')},{S('sb')}", {"opacity": 0}, {"opacity": 1, "duration": 0.34, "ease": "power2.out"}, h + 0.1))
        if T["sweep"] is not None:
            ts, sd = T["sweep"], T["sd"]
            fade = min(0.2, sd / 3)
            p0, p1 = _poly0(g)
            js.append(_set(S("sweep"), {"x": -820, "skewX": _skew(g)}, ts - 0.05))
            js.append(_ft(S("sweep"), {"x": -820}, {"x": round(W + 300, 1), "duration": sd, "ease": "power2.inOut"}, ts))
            js.append(_ft(S("sweep"), {"opacity": 0}, {"opacity": 1, "duration": fade, "ease": "power1.out"}, ts))
            js.append(_to(S("sweep"), {"opacity": 0, "duration": fade, "ease": "power1.in"}, ts + sd - fade))
            js.append(_ft(S("col"), {"clipPath": p0}, {"clipPath": p1, "duration": sd, "ease": "power2.inOut"}, ts))
            js.append(_ft(S("bloom"), {"opacity": 0}, {"opacity": 0.85, "duration": sd / 2, "ease": "sine.inOut"}, ts))
            js.append(_to(S("bloom"), {"opacity": 0.4, "duration": sd / 2, "ease": "sine.inOut"}, ts + sd / 2))
        else:
            js.append(_ft(S("bloom"), {"opacity": 0}, {"opacity": 0.4, "duration": 0.3, "ease": "power2.out"}, T["lock"]))
        js.append(_ft(S("drift"), {"scale": 1}, {"scale": 1.016, "duration": max(0.1, x_out - T["lock"]), "ease": "sine.inOut"},
                      T["lock"]))
    elif K == "failed":
        rows = []                                         # (what, px) top to bottom, centred in the band
        if p.kicker:
            rows.append(("kick", _fit(p.kicker, g["hero_w"] * 1.3, g["kick_px"], g["kick_px"] * 0.6, U.BANNER, 700, 0.5)))
        rows.append(("hero", _fit(p.title, g["hero_w"], g["hero_px"], g["hero_px"] * 0.35, U.BANNER, 900, 0.0)))
        rws = [w for w in p.reason.split(" ") if w]
        rpx = _fit(p.reason, g["reason_w"], g["reason_px"], g["reason_px"] * 0.6, U.BODY, 600, -0.01) if rws else 0
        if rws:
            rows.append(("reason", rpx))
        gaps = {"kick": 0.55, "hero": 0.2, "reason": 0.42}
        y = by - (sum(px_ for _k_, px_ in rows) + sum(px_ * gaps[k_] for k_, px_ in rows[1:])) / 2
        for i, (k_, px_) in enumerate(rows):
            y += px_ * gaps[k_] if i else 0.0
            cy = y + px_ / 2
            if k_ == "kick":
                lock.append(_line("gtu-result-kick", tx, cy, W, px_, U.esc(p.kicker), U.rtl(p.kicker)))
            elif k_ == "hero":
                hero = f'<span class="gtu-result-hs"><span class="gtu-result-hf">{U.esc(p.title)}</span></span>'
                lock.append(f'<div class="gtu-result-hglow">{_line("gtu-result-hero", tx, cy, W, px_, hero, U.rtl(p.title))}</div>')
            else:
                inner = "".join(f'<span class="gtu-result-rw w{j}">{U.esc(w)}</span>' for j, w in enumerate(rws))
                lock.append(_line("gtu-result-reason", tx, cy, W, px_, inner, U.rtl(p.reason),
                                  f"gap:{U.text_w(' ', px_, U.BODY, 600):.1f}px"))
            y += px_
        if p.kicker:                                      # the kicker tracks in just before the hit (anticipation)
            js.append(_ft(S("kick"), {"opacity": 0, "filter": "blur(12px)", "letterSpacing": "0.86em", "textIndent": "0.86em"},
                          {"opacity": 1, "filter": "blur(0px)", "letterSpacing": "0.5em", "textIndent": "0.5em", "duration": 0.6,
                           "ease": "expo.out"}, T["kick"]))
            js.append(_set(S("kick"), {"filter": "none"}, T["kick"] + 0.61))
        js.append(_set(S("band"), {"clipPath": opened}, h))           # ON the hit: the band cuts in, FAILED slams, the world drains
        js.append(_set(E2, {"opacity": 1}, h))
        js.append(_ft(E2, {"filter": "brightness(2.4)"}, {"filter": "brightness(1)", "duration": 0.3, "ease": "power2.out"}, h))
        js.append(_set(f"{S('st')},{S('sb')}", {"opacity": 1}, h))
        js.append(_set(S("hero"), {"opacity": 1}, h))
        js.append(_ft(S("hs"), {"scale": 1.2, "filter": "blur(12px)"}, {"scale": 1, "filter": "blur(0px)", "duration": 0.26,
                                                                        "ease": "expo.out"}, h))
        js.append(_set(S("hs"), {"filter": "none"}, h + 0.27))
        js.append(_set(S("foot"), {"filter": f"url(#{eid}g)"}, h))
        js.append(_ft(S("mono"), {"attr": {"values": _mono(0.86)}}, {"attr": {"values": _mono(1.0)}, "duration": 0.067, "ease": "none"},
                      h))
        js.append(_set(S("expo"), {"filter": "brightness(1.85) saturate(1.2)"}, h))
        js.append(_to(S("expo"), {"filter": "brightness(1) saturate(1)", "duration": 0.36, "ease": "power2.out"}, h + 0.1))
        for j in range(len(rws)):                         # the reason rises word by word under it
            js.append(_ft(f"{S('rw')}.w{j}", {"opacity": 0, "y": round(rpx * 0.55, 1)},
                          {"opacity": 1, "y": 0, "duration": 0.6, "ease": "expo.out"}, T["reason"] + 0.06 * j))
        js.append(_ft(S("drift"), {"scale": 1}, {"scale": 1.016, "duration": max(0.1, x_out - h - 0.5), "ease": "sine.inOut"},
                      h + 0.5))
    else:                                                 # wasted / busted
        rtl = U.rtl(p.title)
        letters = _glyphs(p.title) is not None
        wpx = _fit(p.title, g["word_w"], g["word_px"], g["word_px"] * 0.35, U.BANNER, 900, 0.045, letters)
        sp = U.text_w(" ", wpx, U.BANNER, 900) + 0.045 * wpx
        inner, n, mode = _letters(p.title, "gtu-result-wl", sp)
        gap = f"gap:{sp:.1f}px" if mode == "w" else ""
        lock.append(f'<div class="gtu-result-wglow"><div class="gtu-result-slam" style="transform-origin:{tx:.1f}px {by:.1f}px">'
                    f'{_line("gtu-result-word", tx, by, W, wpx, inner, rtl, gap)}</div></div>')
        if p.stars:                                       # the wanted stars the line says, in the top bar
            s_ = g["star"]
            sy = y0 + g["bar_open"] * 0.5 if g["wide"] else y0 + g["bar_hold"] - H * 0.0396
            gs = s_ * 0.45
            row_w = p.stars * s_ + (p.stars - 1) * gs
            stars = "".join(f'<div class="gtu-result-star s{i}" style="width:{s_:.1f}px;height:{s_:.1f}px"><svg viewBox="0 0 100 100">'
                            f'<polygon class="f" points="{_STAR}"/><polygon class="o" points="{_STAR}"/></svg></div>' for i in range(p.stars))
            lock.append(f'<div class="gtu-result-stars" style="left:{tx - row_w / 2:.1f}px;top:{sy - s_ / 2:.1f}px;width:{row_w:.1f}px;'
                        f'height:{s_:.1f}px;gap:{gs:.1f}px">{stars}</div>')
        half = H / 2
        bars = f"{S('bt')},{S('bb')}"
        js.append(_set(bars, {"scaleY": round(g["bar_open"] / half, 4)}, h))                 # the letterbox cuts in on the hit
        if T["tight"] is not None:
            js.append(_to(bars, {"scaleY": round(g["bar_hold"] / half, 4), "duration": T["shut"] - T["tight"], "ease": "sine.inOut"},
                          T["tight"]))
        js.append(_to(bars, {"scaleY": round((half - 3) / half, 4), "duration": end - T["shut"], "ease": "power3.in"}, T["shut"]))
        js.append(_ft(S("band"), {"clipPath": left0}, {"clipPath": opened, "duration": 0.26, "ease": "expo.out"}, h))
        js.append(_ft(E2, {"opacity": 1, "scaleX": 0}, {"scaleX": 1, "duration": 0.26, "ease": "expo.out"}, h))
        js.append(_set(S("flash"), {"opacity": 0.55}, h))
        js.append(_to(S("flash"), {"opacity": 0, "duration": 0.36, "ease": "power2.out"}, h))
        js.append(_ft(S("sat"), {"attr": {"values": "1"}}, {"attr": {"values": "0"}, "duration": 0.45, "ease": "power2.out"}, h))
        js.append(_ft(S("fn"), {"attr": {"tableValues": IDENT}}, {"attr": {"tableValues": CURVE[K]}, "duration": 0.45,
                                                                     "ease": "power2.out"}, h))
        js.append(_set(S("slam"), {"opacity": 0.55}, h))                              # the word slams onto the band
        js.append(_to(S("slam"), {"opacity": 1, "duration": 0.1, "ease": "power2.out"}, h))
        js.append(_ft(S("slam"), {"scale": 1.2}, {"scale": 1, "duration": 0.55, "ease": "expo.out"}, h))
        js.append(_ft(S("slam"), {"filter": "blur(16px)"}, {"filter": "blur(0px)", "duration": 0.32, "ease": "expo.out"}, h))
        js.append(_set(S("slam"), {"filter": "none"}, h + 0.33))
        js.append(_to(S("slam"), {"scale": 1.035, "duration": max(0.1, x_out - h - 0.55), "ease": "none"}, h + 0.55))
        js.append(_set(S("word"), {"textShadow": "-8px 0px 0px rgba(255,36,70,0.85), 8px 0px 0px rgba(40,214,255,0.85)"}, h))
        js.append(_to(S("word"), {"textShadow": "0px 0px 0px rgba(255,36,70,0), 0px 0px 0px rgba(40,214,255,0)", "duration": 0.25,
                                  "ease": "power2.out"}, h))
        if mode == "l":                                   # the tracking slam: the letters close in, then drift apart a hair
            mid = (n - 1) / 2
            for i in range(n):
                js.append(_ft(f"{S('wl')}.l{i}", {"x": round((i - mid) * 0.175 * wpx, 1)}, {"x": 0, "duration": 0.6, "ease": "expo.out"},
                              h))
                js.append(_to(f"{S('wl')}.l{i}", {"x": round((i - mid) * 0.015 * wpx, 1), "duration": max(0.1, x_out - h - 0.6),
                                                  "ease": "none"}, h + 0.6))
        if T.get("glint"):                                # the second beat: a glint crosses the band
            tg = T["glint"]
            js.append(_set(S("sweep"), {"x": -820, "skewX": _skew(g)}, tg - 0.05))
            js.append(_ft(S("sweep"), {"x": -820}, {"x": round(W + 300, 1), "duration": 0.8, "ease": "power1.inOut"}, tg))
            js.append(_ft(S("sweep"), {"opacity": 0}, {"opacity": 0.55, "duration": 0.2, "ease": "power1.out"}, tg))
            js.append(_to(S("sweep"), {"opacity": 0, "duration": 0.2, "ease": "power1.in"}, tg + 0.6))
        if p.stars:
            for i in range(p.stars):
                js.append(_ft(f"{S('star')}.s{i}", {"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1, "duration": 0.45,
                                                                                    "ease": "back.out(2)"}, T["stars"] + 0.06 * i))
            if T["clear"] is not None:                    # the wanted level clears: right to left
                for j, i in enumerate(range(p.stars - 1, -1, -1)):
                    a = T["clear"] + 0.16 * j
                    js.append(_to(f"{S('star')}.s{i} .f", {"opacity": 0, "duration": 0.14, "ease": "power2.out"}, a))
                    js.append(_set(f"{S('star')}.s{i}", {"scale": 1.16}, a))
                    js.append(_to(f"{S('star')}.s{i}", {"scale": 1, "duration": 0.26, "ease": "power3.out"}, a))

    # ---- the hit on the footage: a punch + a shake (failed / wasted / busted), a slow push through the hold
    if K != "passed":
        amp = 12 if death else 10
        js.append(_set(S("cam"), {"scale": 1.045 if death else 1.04}, h))
        js.append(_to(S("cam"), {"scale": 1, "duration": 0.36, "ease": "power2.out"}, h))
        for i, (dx, dy) in enumerate(((1, -0.6), (-0.9, 0.7), (0.7, -0.4), (-0.4, 0.3), (0.2, -0.1), (0, 0))):
            js.append(_to(S("cam"), {"x": round(dx * amp, 1), "y": round(dy * amp, 1), "duration": 0.05, "ease": "none"}, h + 0.05 * i))
    js.append(_ft(S("push"), {"scale": 1}, {"scale": 1.06 if death else 1.04 if K == "failed" else 1.05,
                                            "duration": max(0.1, end - h), "ease": "none"}, h))

    # ---- the honesty chip (always on), then the exit: everything is gone by the cut (no hold)
    if g["wide"]:
        ctop = (y0 + H - g["bar_open"] / 2 - HON_H / 2) if death else (y0 + H - H * 0.052 - HON_H)
        cpos = f"left:{x0 + W * 0.05:.1f}px;top:{ctop:.1f}px"
    else:
        ctop = (y0 + H - g["bar_open"] + H * 0.025) if death else (by + bh / 2 + H * 0.022)
        cw = U.text_w((p.chip or U.HONEST).upper(), 17, U.HUD, 600, 0.16) + 46
        cpos = f"left:{tx - cw / 2:.1f}px;top:{ctop:.1f}px"
    chip = U.chip(p.chip, cls="gtu-result-chip", style=cpos)
    parts.append(f'<div class="gtu-result-lock" style="transform-origin:{tx:.1f}px {by:.1f}px"><div class="gtu-result-drift" '
                 f'style="transform-origin:{tx:.1f}px {by:.1f}px">{"".join(lock)}</div></div>{chip}')
    js.append(_ft(S("chip"), {"opacity": 0}, {"opacity": 1, "duration": 0.2, "ease": "power1.out"}, T["chip"]))
    js.append(_to(S("chip"), {"opacity": 0, "duration": 0.18, "ease": "power1.in"}, x_out + 0.12))
    if not death:                                         # the band and its words collapse into the band's line, the line retracts
        js.append(_to(S("band"), {"clipPath": closed, "duration": 0.28, "ease": "power3.in"}, x_out))
        js.append(_to(S("lock"), {"scaleY": 0.02, "opacity": 0, "duration": 0.28, "ease": "power3.in"}, x_out))
        js.append(_to(f"{S('st')},{S('sb')}", {"opacity": 0, "duration": 0.28, "ease": "power3.in"}, x_out))
        cy0 = 0.0 if K == "passed" else round(bh / 2, 1)  # (failed's lines sit on the band's edges: they travel to its centre)
        js.append(_to(S("et"), {"y": cy0, "duration": 0.28, "ease": "power3.in"}, x_out))
        js.append(_to(S("eb"), {"y": -cy0, "duration": 0.28, "ease": "power3.in"}, x_out))
        js.append(_to(E2, {"scaleX": 0, "duration": 0.13, "ease": "power2.in"}, x_out + 0.27))
        js.append(_set(E2, {"opacity": 0}, x_out + 0.41))
    else:                                                 # the type blurs out, the band wipes off, the letterbox shuts on the cut
        js.append(_set(S("lock"), {"filter": "blur(0px)"}, x_out))   # (a filter on the whole layer only from its exit on)
        js.append(_to(S("lock"), {"opacity": 0, "scale": 1.05, "filter": "blur(14px)", "duration": 0.42, "ease": "power2.in"}, x_out))
        js.append(_set(S("lock"), {"opacity": 0}, x_out + 0.43))
        js.append(_to(S("band"), {"clipPath": right0, "duration": 0.34, "ease": "power3.in"}, T["band_out"]))
        js.append(_to(E2, {"opacity": 0, "duration": 0.2, "ease": "power2.in"}, T["band_out"]))
        js.append(_set(E2, {"opacity": 0}, T["band_out"] + 0.21))
    js.append(_set(sid, {"opacity": 0}, end))             # off ON its cut: not one frame of it over the next shot
    return "".join(parts), js


# ================================================================================================ the long-form footage
def _media(ctx, src):
    """the shot's file on this page, normalised once per page (several copies of it share one file)"""
    cache = ctx.__dict__.setdefault("_gtu_media", {})
    if src not in cache:
        cache[src] = ctx.media(src)
    return cache[src]


def _clock(ctx, t0, dur, src):
    """(cs, k): the page time the shot's own clip starts and how much the renderer slowed its file (hf_build plays a shot's clip from
    0.3 s at cs = its cut - 0.42 s, the first shot of a page from its start; norm_video slows a clip shorter than its shot up to 2.5x).
    The frame the shot shows at page time t is file second 0.3 + t - cs on a copy normalised like the shot's own (ctx.media: hf_build
    slows the template's copies the same way), (0.3 + t - cs) / k on the original file. The shot = the one of the page's plan whose
    cut is the template's (t0 + dur - 0.05; a template moved onto its word starts later in it). A demo / test page: ctx._gtu_media0 =
    the file second at t0; no plan: 0.3 at t0."""
    m0 = getattr(ctx, "_gtu_media0", None)
    if m0 is not None:
        return t0 + 0.3 - _n(m0, 0.3), 1.0
    K = _k()
    plan = K._jload(os.path.join(K.project(ctx), "plan.json")) or {}
    shots = [s for s in (plan.get("shots") or []) if isinstance(s, dict)]
    starts = ([0.0] + [_n(s.get("start")) for s in shots[1:]]) if shots else []
    cut = t0 + dur - 0.05
    cs, need = t0, None
    try:
        from studio import hf_build as HB
        lead = float(HB.T)
    except Exception:                                    # noqa: BLE001
        HB, lead = None, 0.42
    for i, a in enumerate(starts):
        b = starts[i + 1] if i + 1 < len(starts) else None
        if a - 1e-3 <= t0 and (b is None or abs(b - cut) < 0.06):
            cs = max(a - (lead if i else 0.0), 0.0)
            need = 0.3 + (cut - cs) + 0.1
            break
    k = 1.0
    if need and HB is not None and _isvid(src):
        try:
            k = HB._slow(HB._vdur(src), need)
        except Exception:                                # noqa: BLE001
            k = 1.0
    return cs, k


def _video_t(ctx, t):
    """t (page time) on the whole video's clock - a render part (<slug>_pN) starts at its first shot's time in the main plan; None =
    not a video project (a demo / preview page: no 7-second rule there)"""
    K = _k()
    root = os.path.normpath(K.project(ctx))
    plan = K._jload(os.path.join(root, "plan.json")) or {}
    shots = [s for s in (plan.get("shots") or []) if isinstance(s, dict)]
    if not shots:
        return None
    m = re.fullmatch(r"(.+)_p(\d+)", os.path.basename(root))
    if not m:
        return t
    main = K._jload(os.path.join(os.path.dirname(root), m.group(1), "plan.json")) or {}
    first = shots[0].get("id")
    for s in main.get("shots") or []:
        if isinstance(s, dict) and first is not None and s.get("id") == first:
            return t + _n(s.get("start"))
    return t if m.group(2) in ("0", "1") else None


def _tonemap(src):
    """norm_video's HDR tone-map (an HDR clip switches HyperFrames' whole part to 10-bit)"""
    try:
        tr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer", "-of", "csv=p=0",
                             src], capture_output=True, text=True, errors="replace", timeout=60).stdout.strip().strip(",")
    except (OSError, subprocess.TimeoutExpired):
        tr = ""
    return ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
            if tr in ("arib-std-b67", "smpte2084") else "")


def _slow_copy(ctx, src, at, need, slow, who="gta_ui_result"):
    """a slowed, frame-blended copy of the shot's own file from its second `at`, `need` s long on the page and `slow` x slower
    (setpts + framerate: the slow pass of gtakit.pack_vf / studio.shorts.cut_shot), framed and encoded like hf_build's clips
    (1080p30, closed GOP, SDR), cached in the project's .cache/gtaui -> its page path ("media/gtu_slow_<key>.mp4"), or None (the
    template then plays its real-speed copy and says so)"""
    try:
        from studio import hf_build as HB
        st = os.stat(src)
    except (ImportError, OSError):
        return None
    key = hashlib.md5(json.dumps([_V, os.path.abspath(src), st.st_size, st.st_mtime_ns, round(at, 3), round(need, 3),
                                  round(slow, 3)]).encode()).hexdigest()[:16]
    cache = os.path.join(_k().project(ctx), ".cache", "gtaui")
    f = os.path.join(cache, f"result_{key}.mp4")
    if not (os.path.isfile(f) and os.path.getsize(f) > 2000):
        os.makedirs(cache, exist_ok=True)
        fit = HB._fit(src)
        fit = fit[7:] if fit.startswith("fps=30,") else (fit[:-7] if fit.endswith(",fps=30") else fit)
        vf = f"{_tonemap(src)}{fit},setpts={slow:.4f}*PTS,framerate=fps=30,format=yuv420p"
        tmp = f + ".tmp.mp4"
        r = None
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(at, 0.0):.3f}", "-t", f"{need / slow + 0.3:.3f}", "-i", src,
                                "-an", "-vf", vf, "-t", f"{need + 0.1:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                                "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                                "-g", "30", "-keyint_min", "30", "-sc_threshold", "0", "-movflags", "+faststart", "-f", "mp4", tmp],
                               capture_output=True, text=True, errors="replace", timeout=900)
            good = r.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 2000
        except (OSError, subprocess.TimeoutExpired) as e:
            good = False
            print(f"[{who}] the slowed copy failed ({type(e).__name__}) - its real-speed copy plays instead")
        if not good:
            if r is not None:
                print(f"[{who}] the slowed copy failed ({(r.stderr or '').strip()[-160:]}) - its real-speed copy plays instead")
            try:
                os.remove(tmp)
            except OSError:
                pass
            return None
        os.replace(tmp, f)
    name = f"gtu_slow_{key}.mp4"
    dst = os.path.join(ctx.hf, "media", name)
    if not os.path.isfile(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(f, dst)
    return "media/" + name


def _lf_foot(ctx, eid, p, src, t0, dur, T, g):
    """the long-form footage layers: copies of the shot's own clip, each on the frame the shot shows (passed: the base that greys +
    the colour copy the sweep paints back + the band's blurred copy; failed: the base under the grade + the band; wasted / busted:
    the slowed copy from the hit + its blurred band) -> {"base", "col", "band"}"""
    stop = T["end"]                                        # (every copy ends ON the cut: never over the next shot's clips)
    vid = _isvid(src)
    rel = _media(ctx, src)
    cs, k = _clock(ctx, t0, dur, src)
    n = [0]

    def v(cls, a, track, r=None, ms=None, style=""):
        n[0] += 1
        st = f' style="{style}"' if style else ""
        if not vid:
            return f'<img class="gtu-result-v {cls}" src="{r or rel}" alt=""{st}>'
        ms = max(0.3 + (a - cs), 0.0) if ms is None else ms        # (a demo's cs is t0 + 0.3: clamped after the sum, its copy at t0
        #                                                             plays file second 0, the frame its take shows - not 0.3 s ahead)
        return (f'<video id="{eid}v{n[0]}" class="clip gtu-result-v {cls}" data-start="{a:.3f}" data-duration="{max(stop - a, 0.04):.3f}" '
                f'data-track-index="{track}" data-media-start="{ms:.3f}" data-volume="0" muted playsinline src="{r or rel}"{st}></video>')
    h = T["h"]
    if p.kind == "passed":
        ts = T.get("sweep")
        col = (f'<div class="gtu-result-col" style="clip-path:{_poly0(g)[0]}">{v("gtu-result-cv", ts, 7)}</div>'
               if ts is not None else "")
        return {"base": v("gtu-result-base", t0, 6), "col": col, "band": v("gtu-result-bandv", h + 0.1, 8)}
    if p.kind == "failed":
        return {"base": v("gtu-result-base", t0, 6), "band": v("gtu-result-bandv", h, 8)}
    bstyle = f"filter:url(#{eid}g) blur(22px) brightness(.34) saturate(.5)"      # (the band drains with the footage)
    rs = None
    if vid and p.slow > 1.0:                               # wasted / busted: the death-cam's slowed copy from the hit
        need = stop - h
        at = max(0.3 + (h - cs), 0.0) / k
        slow = p.slow
        try:
            from studio import hf_build as HB
            left = HB._vdur(src) - at
        except Exception:                                  # noqa: BLE001
            left = need / slow + 1.0
        if left < need / slow + 0.1:                       # the file ends sooner: a gentler slow-down fits, or none
            slow = need / max(left - 0.1, 0.05) if left > 0.15 else 1.0
            if slow > p.slow or slow < 1.05:
                slow = 1.0
            else:
                p.say(f"the shot's file ends {left:.2f} s after the hit: slowed {slow:.2f}x instead of {p.slow:g}x")
        if slow > 1.0:
            rs = _slow_copy(ctx, src, at, need, slow, p.who)
    if rs:
        return {"base": v("gtu-result-base", h, 6, r=rs, ms=0.0), "band": v("gtu-result-bandv", h, 8, r=rs, ms=0.0, style=bstyle)}
    return {"base": v("gtu-result-base", h, 6), "band": v("gtu-result-bandv", h, 8, style=bstyle)}


# ================================================================================================ the template
def gta_ui_result(ctx, t0, dur, kind="passed", title=None, kicker=None, reason="", payout="", stars=0, slow=2.0, at_word=None,
                  chip=None, bg=None):
    """Ported from gta-components components/49-status-banner/long-form/index.html + components/49-status-banner/shorts/index.html +
    shorts/10-mission-passed/index.html + shorts/09-wasted-stamp/index.html (https://github.com/echris6/gta-components, commit
    81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: one template for the four
    results in our fonts and the host accent, CSS / SVG instead of Three.js and look.js, the shot's own footage (a slowed copy made
    before the page), every step on its word.

    The game's result screen as our banner over the shot's own moving footage (16:9; the Shorts device is short_result):
      kind     passed | failed | wasted | busted (what each one draws: the module docstring)
      title    the banner's words in the video's language (default MISSION PASSED / FAILED / WASTED / BUSTED); failed: "MISSION
               FAILED" as one title = kicker MISSION + FAILED
      kicker   failed's small line over the word (default MISSION; "" = none)
      reason   failed's reason exactly as said (default none - never invented)
      payout   passed's payout exactly as the line says it ("$25,000", "+$1,500,000"): its digits roll on our digit strip and land
               ON its word (default none - never invented)
      stars    busted's wanted stars, as the line says them (0-6, default none): they pop in the top bar and empty out
      slow     wasted / busted: how many times slower the death-cam plays from the hit (1-3, default 2 = half speed)
      at_word  the word it slams on (the plan's; else the banner's own words said in the shot, else the cut)
      chip     the honesty chip's words in the video's language (default RECREATION · NOT REAL GAMEPLAY - always on)
      bg       the shot's own footage (the renderer fills it). None: nothing drawn, said (never a static text card)
    No hold: it lands on its cut. WASTED / BUSTED / FAILED in the video's first 7 s: nothing drawn, said (HYPE FIRST)."""
    K = _k()
    p = _P("gta_ui_result", kind, title, kicker, reason, payout, stars, slow, chip)
    t0, dur = _n(t0), _n(dur)
    end = t0 + dur - 0.05
    if not bg or not os.path.isfile(str(bg)):
        p.say("no footage under it (bg) - nothing drawn: the result draws over the shot's own moving footage, never as a card")
        return None
    if end - t0 < MIN_LEN:
        p.say(f"the shot is only {end - t0:.2f} s - nothing drawn (a result needs {MIN_LEN:g} s on screen)")
        return None
    ws = K.said(ctx, t0, dur)
    h, _why = _hit(K, p, ws, t0, end, at_word)
    vt = _video_t(ctx, h)
    if p.kind in VIOLENT and vt is not None and vt < FIRST_S:
        p.say(f"{p.title} at {vt:.2f} s of the video - nothing drawn: never in the first {FIRST_S:g} s (HYPE FIRST)")
        return None
    G = _geom(1920, 1080)
    land = K.first_said(ws, p.payout, h + 0.3, loose=True) if p.payout else None
    T = _plan(p.kind, t0, end, h, p.count(), land, bool(p.payout))
    K.frame(ctx, K.OVER)                                   # drawn on the shot's footage: a GTA 5 clip keeps its game tag top-right
    eid = ctx.uid("gtur")
    foot = _lf_foot(ctx, eid, p, str(bg), t0, dur, T, G)
    html, js = _draw(eid, p, G, T, foot)
    ctx.clip(html, t0, dur, 20, cls=f"gtu-result gtu-result-{p.kind}", eid=eid)
    ctx.js.append(U.script("".join(js)))
    return eid


# ================================================================================================ the Shorts device (9:16)
def _sd_trk(D):
    """a track of its own for every timed element (the counter studio/shortdevices.py shares on the builder)"""
    D._sd_trk = getattr(D, "_sd_trk", 59) + 1
    return D._sd_trk


def _short_sheet(D, accent):
    """our sheet + fonts on a Short's page, once (a Short has no style theme to borrow them from): the font files into its fonts/, the
    @font-face rows + the kit's chip CSS + this module's CSS in the accent, as one <style> - the way studio/shortdevices.py adds
    textfx's CSS. -> the accent the page's sheet has (the first device's)"""
    if getattr(D, "_gtu_sheet", None):
        return D._gtu_sheet
    hf = getattr(D, "hf", None) or os.path.dirname(os.path.abspath(D.mdir))
    fdir = os.path.join(hf, "fonts")
    os.makedirs(fdir, exist_ok=True)
    for _fam, f, _w in U.FACES:
        src = os.path.join(U.FONTS, f)
        if os.path.isfile(src) and not os.path.isfile(os.path.join(fdir, f)):
            shutil.copy(src, fdir)
    faces = "".join(f"@font-face{{font-family:'{fam}';src:url('fonts/{f}');font-weight:{w}}}" for fam, f, w in U.FACES)
    head = (f"/* gta_ui_result: ported from gta-components components/49-status-banner + shorts/10-mission-passed + "
            f"shorts/09-wasted-stamp (commit {U.COMMIT}, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in "
            f"THIRD_PARTY_NOTICES.md); CSS adapted from gta-components' CSS */")   # (no link: nothing a Short's device emits holds one)
    D.els.append(f"<style>{head}{faces}{(U.CSS + CSS).replace('__A__', accent)}</style>")
    D._gtu_sheet = accent
    return accent


def _short_shot(D, t):
    """(index, the shot dict) the Short shows at t - (None, None) when the builder has no shots"""
    shots = getattr(D, "shots", None) or []
    for k, s in enumerate(shots):
        if _n(s.get("t")) - 1e-3 <= t < _n(s.get("t")) + _n(s.get("dur")):
            return k, s
    return (len(shots) - 1, shots[-1]) if shots else (None, None)


def _track_x(s, at):
    """a focus-aware crop's x (0-1) at source second `at` of its shot (studio.shorts track_x keys) - its own x without keys"""
    keys = (s.get("_track") or {}).get("keys") or []
    rel = at - _n(s.get("in"))
    if not keys:
        return _n(s.get("x"), 0.5)
    for (a, xa), (b, xb) in zip(keys, keys[1:]):
        if a <= rel <= b:
            return xa + (xb - xa) * (rel - a) / max(b - a, 1e-6)
    return keys[0][1] if rel < keys[0][0] else keys[-1][1]


def _short_dur(D, t, dur, s_end):
    """the device's end: shorts.json's own "dur" / "until" when it wrote one (the build hands every device a 1.5 s default), else
    the cut of the shot under it"""
    try:
        from studio import shortdevices as SD
        return t + SD._dur(D, "result", t, dur if dur is not None else s_end - t, s_end - t)
    except Exception:                                      # noqa: BLE001 - a lighter builder: as given
        return t + (_n(dur, s_end - t) if dur is not None else s_end - t)


def short_result(D, t, dur=None, kind="passed", title=None, kicker=None, reason="", payout="", stars=0, slow=2.0, smooth="mci",
                 accent=None, chip=None, payout_at=None, **_):
    """Ported from gta-components components/49-status-banner/long-form/index.html + components/49-status-banner/shorts/index.html +
    shorts/10-mission-passed/index.html + shorts/09-wasted-stamp/index.html (https://github.com/echris6/gta-components, commit
    81181fd, MIT, Copyright (c) 2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: the Shorts device of
    gta_ui_result - our fonts and an accent, CSS / SVG instead of Three.js and look.js, the replay device's mci slow pass of the shot
    under it.

    shorts.json device "result" (9:16 - inside the clip box of the bars / window layouts too): "t" / "at" = the HIT (the slam lands ON
    that word); it lasts until the cut of the shot under it (it lands on its cut - a "dur" / "until" ends it sooner, never later; a
    death-cam always ends with its shot). kind passed | failed | wasted | busted; title / kicker / reason / payout / stars / chip as
    gta_ui_result's (in the video's language, nothing invented); payout_at = the word the payout lands on (default: 0.45 s after it
    rises); slow (1-3) + smooth ("mci" | "blend") = wasted / busted's slow pass of the shot under it (shortdevices._replay_media,
    cached in projects/<slug>/.cache/replay); accent = its colour (default the short's "accent", else the GTA UI pink). Captions hide
    while it shows; failed / wasted / busted never in the first 7 s.
      {"type": "result", "at": "wasted", "kind": "wasted"}
      {"type": "result", "at": "done", "kind": "passed", "payout": "$25,000", "payout_at": "25,000"}
      {"type": "result", "at": "busted", "kind": "busted", "stars": 5, "smooth": "blend"}"""
    p = _P("result", kind, title, kicker, reason, payout, stars, slow, chip)
    t = _n(t)
    k, s = _short_shot(D, t)
    if s is None:
        p.say("the Short has no shots yet - nothing drawn")
        return t
    s_end = min(_n(s.get("t")) + _n(s.get("dur")), _n(getattr(D, "total", None), 1e9))
    end = s_end if p.kind in ("wasted", "busted") else min(s_end, _short_dur(D, t, dur, s_end))   # (a death-cam ends with its shot)
    if p.kind in VIOLENT and t < FIRST_S:
        p.say(f"{p.title} at {t:.2f} s - nothing drawn: never in the first {FIRST_S:g} s (HYPE FIRST)")
        return t
    if end - t < MIN_LEN:
        p.say(f"only {end - t:.2f} s to the cut of its shot - nothing drawn (a result needs {MIN_LEN:g} s: an earlier word, or a later "
              f"cut)")
        return t
    try:
        from studio import shortdevices as SD
        ax, ay, aw, ah = SD.area(D)
    except Exception:                                      # noqa: BLE001 - a lighter builder: the full frame
        ax, ay, aw, ah = 0, 0, SW, SH
    acc = _short_sheet(D, _hex(accent or (getattr(D, "cfg", None) or {}).get("accent")))
    G = _geom(aw, ah, ax, ay)
    h = round(t, 3)
    t0 = max(_n(s.get("t")), h - 0.38) if p.kind == "failed" and p.kicker else h      # (failed: its kicker tracks in before the hit)
    land = None
    if p.payout and payout_at is not None:
        if isinstance(payout_at, (int, float)) and not isinstance(payout_at, bool):
            land = float(payout_at)
        else:
            try:
                from studio.shorts import when_after
                land = when_after(str(payout_at), getattr(D, "words", None) or [], h + 0.3, None)
            except (ImportError, SystemExit, ValueError, TypeError):
                land = None
    T = _plan(p.kind, t0, end, h, p.count(), land, bool(p.payout))
    eid = D.uid("gtur")
    foot = _short_foot(D, eid, p, k, s, t0, h, end, G, T, smooth)
    html, js = _draw(eid, p, G, T, foot)
    D.els.append(f'<div id="{eid}" class="clip gtu-result gtu-result-{p.kind}" data-start="{t0:.3f}" data-duration="{end - t0 + 0.05:.3f}" '
                 f'data-track-index="{_sd_trk(D)}" style="position:absolute;left:0;top:0;width:{SW}px;height:{SH}px;z-index:24">'
                 f'{html}</div>')
    D.js.extend(U.script(x) for x in (foot.get("js") or []))
    D.js.append(U.script("".join(js)))
    if hasattr(D, "hide_caps"):
        D.hide_caps(t0, end)
    snd = ([(h - 0.05, "whoosh", 0.16), (T.get("pay_land"), "cash", 0.26)] if p.kind == "passed" else
           [(h, "impact", 0.3)] + ([(h + 0.02, "whoosh", 0.14)] if p.kind != "failed" else []))
    for at, kind_, vol in snd:
        if at is not None and hasattr(D, "sfx"):
            try:
                D.sfx(max(0.0, at), kind_, vol)
            except Exception:                              # noqa: BLE001 - a builder without sounds
                pass
    D.__dict__.setdefault("fx_marks", []).extend([round(h, 3), round(end, 3)])    # (planned picture jumps: the Short's qc skips them)
    print(f"[result] {p.kind} at {h:.2f}s on shot {k} -> its cut {end:.2f}s ({acc})")
    return end


def _short_foot(D, eid, p, k, s, t0, h, end, G, T, smooth):
    """the Short's footage layers: copies of the shot's own cut (media/s<k>.mp4) on the frame it shows, with its zoom - wasted /
    busted: the replay device's slow pass of the shot under it from the hit -> {"base", "col", "band", "js"}"""
    rel = f"media/s{k:02d}.mp4"
    have = os.path.isfile(os.path.join(getattr(D, "mdir", "") or "", f"s{k:02d}.mp4"))
    cfg = getattr(D, "cfg", None) or {}
    zz0 = s.get("zoom") or cfg.get("zoom") or [1.0, 1.0]
    z0, z1 = (_n(zz0[0], 1.0), _n(zz0[1], 1.0)) if isinstance(zz0, (list, tuple)) and len(zz0) >= 2 else (1.0, 1.0)
    st, sd = _n(s.get("t")), max(_n(s.get("dur")), 0.04)
    z = lambda x: z0 + (z1 - z0) * max(0.0, min(1.0, (x - st) / sd))            # noqa: E731 - the shot's own zoom at x
    fo = s.get("focus")
    org = (f"{_n(fo[0]) - G['x0']:.0f}px {_n(fo[1]) - G['y0']:.0f}px" if isinstance(fo, (list, tuple)) and len(fo) == 2
           else "50% 50%")
    js, n = [], [0]
    stop = end                                             # (every copy ends ON the cut)

    def v(cls, a, r, ms, zz=None, style=""):
        n[0] += 1
        vid_id = f"{eid}v{n[0]}"
        if zz:
            js.append(_ft(f"#{vid_id}", {"scale": round(zz[0], 4)}, {"scale": round(zz[1], 4), "duration": max(stop - a, 0.04),
                                                                     "ease": "none"}, a))
        return (f'<video id="{vid_id}" class="clip gtu-result-v {cls}" data-start="{a:.3f}" data-duration="{max(stop - a, 0.04):.3f}" '
                f'data-track-index="{_sd_trk(D)}" data-media-start="{max(ms, 0.0):.3f}" data-volume="0" muted playsinline src="{r}" '
                f'style="transform-origin:{org}{";" + style if style else ""}"></video>')
    if not have:
        p.say(f"its shot's cut (media/s{k:02d}.mp4) is not on the page - the banner over the shot, without its grade")
        return {"base": "", "band": "", "js": []}
    if p.kind == "passed":
        ts = T.get("sweep")
        col = (f'<div class="gtu-result-col" style="clip-path:{_poly0(G)[0]}">{v("gtu-result-cv", ts, rel, ts - st, (z(ts), z(stop)))}</div>'
               if ts is not None else "")
        return {"base": v("gtu-result-base", t0, rel, t0 - st, (z(t0), z(stop))), "col": col,
                "band": v("gtu-result-bandv", h + 0.1, rel, h + 0.1 - st), "js": js}
    if p.kind == "failed":
        return {"base": v("gtu-result-base", t0, rel, t0 - st, (z(t0), z(stop))), "band": v("gtu-result-bandv", h, rel, h - st), "js": js}
    bstyle = f"filter:url(#{eid}g) blur(22px) brightness(.34) saturate(.5)"
    rs = None
    src = s.get("_src")
    if src and os.path.isfile(str(src)) and _isvid(src) and p.slow > 1.0:
        try:
            from studio import shortdevices as SD, shorts as SH
            spd0 = _n(s.get("speed"), 1.0) or 1.0
            fr = _n(s.get("in")) + (h - st) * spd0
            spd = 1.0 / p.slow
            left = SH._dur(src) - fr
            if left < (stop - h) * spd + 0.15:             # the clip ends sooner: a gentler slow pass, or none
                spd = max(spd, (left - 0.15) / max(stop - h, 0.05)) if left > 0.3 else 1.0
                if spd >= 0.95:
                    spd = 1.0
                else:
                    p.say(f"the clip ends {left:.2f} s after the hit: slowed {1 / spd:.2f}x instead of {p.slow:g}x")
            if spd < 1.0:
                fit = s.get("_fit") or D.fit_of(s, src)
                xf = s.get("x", 0.5)
                if fit == "track":                         # a focus-aware crop: cover on where its subject is at the hit
                    fit, xf = "cover", _track_x(s, fr)
                grade = None if s.get("grade") is False else (s.get("grade") or cfg.get("grade"))
                aspect = float(s.get("aspect") or (cfg.get("fit_rules") or {}).get("box_aspect") or 1.0)
                rs = SD._replay_media(D, src, fr, fr + (stop - h) * spd + 0.1, spd, 0.0, 1.0, (0, 0), fit, xf, s.get("y", 0.5),
                                      s.get("pre", cfg.get("pre", "")) or "", smooth or "mci", grade, False, int(G["W"]) // 2 * 2,
                                      int(G["H"]) // 2 * 2, int(getattr(D, "fps", 30) or 30), scale=s.get("scale", 1.0), aspect=aspect,
                                      bg=cfg.get("bg"))
        except Exception as e:                             # noqa: BLE001 - never a failed Short for a slow pass
            p.say(f"the slow pass failed ({type(e).__name__}: {str(e)[:120]}) - the shot plays at its own speed under it")
            rs = None
    zz = (z(h), z(h) * 1.04)
    if rs:
        return {"base": v("gtu-result-base", h, rs, 0.0, zz), "band": v("gtu-result-bandv", h, rs, 0.0, style=bstyle), "js": js}
    return {"base": v("gtu-result-base", h, rel, h - st, zz), "band": v("gtu-result-bandv", h, rel, h - st, style=bstyle), "js": js}


SHORTS = {"result": short_result}


# ================================================================================================ CSS (__A__ = the host accent)
CSS = """
.gtu-result{overflow:hidden}
.gtu-result-cam{position:absolute;overflow:hidden;transform-origin:50% 50%}
.gtu-result-push,.gtu-result-expo,.gtu-result-foot,.gtu-result-col{position:absolute;inset:0;transform-origin:50% 50%}
.gtu-result-v{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover}
.gtu-result-flash{position:absolute;inset:0;opacity:0;background:#FFFFFF}
.gtu-result-busted .gtu-result-flash{background:#C9DAFF}
.gtu-result-defs{position:absolute;width:0;height:0;overflow:hidden}
.gtu-result-band{position:absolute;overflow:hidden}
.gtu-result-bandv{transform:scale(1.08);filter:blur(18px) brightness(.4) saturate(.55) contrast(1.12)}
.gtu-result-tint{position:absolute;left:0;width:100%;
  background:linear-gradient(180deg,color-mix(in srgb,__A__ 18%,transparent) 0%,rgba(0,0,0,0) 9%,rgba(0,0,0,0) 70%,rgba(0,0,0,.32) 100%),
  radial-gradient(ellipse 58% 120% at 50% 50%,rgba(0,0,0,.28) 0%,rgba(0,0,0,0) 100%),linear-gradient(180deg,rgba(6,6,10,.22),rgba(6,6,10,.34))}
.gtu-result-wasted .gtu-result-tint,.gtu-result-busted .gtu-result-tint{background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.5) 5%,
  rgba(0,0,0,.66) 12%,rgba(0,0,0,.66) 88%,rgba(0,0,0,.5) 95%,rgba(0,0,0,0) 100%)}
.gtu-result-shade{position:absolute;opacity:0}
.gtu-result-st{background:linear-gradient(0deg,rgba(0,0,0,.42),rgba(0,0,0,0))}
.gtu-result-sb{background:linear-gradient(180deg,rgba(0,0,0,.42),rgba(0,0,0,0))}
.gtu-result-edge{position:absolute;height:3px;opacity:0;
  background:linear-gradient(90deg,rgba(0,0,0,0) 0%,color-mix(in srgb,__A__ 88%,transparent) 22%,color-mix(in srgb,__A__ 50%,#FFFFFF) 50%,
  color-mix(in srgb,__A__ 88%,transparent) 78%,rgba(0,0,0,0) 100%);
  box-shadow:0 0 14px color-mix(in srgb,__A__ 60%,transparent),0 0 3px color-mix(in srgb,__A__ 50%,#FFFFFF)}
.gtu-result-sweep{position:absolute;opacity:0;mix-blend-mode:screen;pointer-events:none;
  background:linear-gradient(90deg,rgba(0,0,0,0) 0%,color-mix(in srgb,__A__ 14%,transparent) 28%,color-mix(in srgb,__A__ 38%,transparent) 46%,
  rgba(255,250,238,.55) 50%,color-mix(in srgb,__A__ 38%,transparent) 54%,color-mix(in srgb,__A__ 14%,transparent) 72%,rgba(0,0,0,0) 100%)}
.gtu-result-glint{background:linear-gradient(90deg,rgba(0,0,0,0) 40%,rgba(255,236,226,.32) 49%,rgba(255,250,246,.5) 50%,
  rgba(255,236,226,.32) 51%,rgba(0,0,0,0) 60%)}
.gtu-result-bars{position:absolute;pointer-events:none}
.gtu-result-bars i{position:absolute;left:0;width:100%;background:#000000;transform:scaleY(0)}
.gtu-result-bt{top:0;transform-origin:50% 0%}
.gtu-result-bb{bottom:0;transform-origin:50% 100%}
.gtu-result-lock,.gtu-result-drift{position:absolute;inset:0}
.gtu-result-line{position:absolute;display:flex;justify-content:center;align-items:center;white-space:nowrap;line-height:1.16}
.gtu-result-sp{display:inline-block}
.gtu-result-title{font-family:'GTUX','GTUB',sans-serif;font-weight:900;letter-spacing:.02em;perspective:1400px}
.gtu-result-glow{position:absolute;inset:0;filter:drop-shadow(0 6px 18px rgba(0,0,0,.6)) drop-shadow(0 0 2px rgba(0,0,0,.55))}
.gtu-result-l,.gtu-result-wl,.gtu-result-hf{display:inline-block;color:transparent;-webkit-background-clip:text;background-clip:text;
  background-image:linear-gradient(180deg,#FFFFFF 0%,color-mix(in srgb,__A__ 42%,#FFFFFF) 30%,__A__ 64%,color-mix(in srgb,__A__ 70%,#000000) 100%)}
.gtu-result-l{opacity:0;transform-origin:50% 86%;backface-visibility:hidden}
.gtu-result-bloom{opacity:0;color:__A__;filter:blur(14px)}
.gtu-result-pay{position:absolute;display:flex;justify-content:center;align-items:flex-start;opacity:0;font-family:'GTUB',sans-serif;
  font-weight:800;line-height:1}
.gtu-result-payg{display:flex;filter:drop-shadow(0 6px 22px rgba(0,0,0,.55)) drop-shadow(0 0 26px color-mix(in srgb,__A__ 40%,transparent))}
.gtu-result-payk{position:relative;display:flex;align-items:flex-start}
.gtu-result-dcol{display:block;position:relative;overflow:hidden}
.gtu-result-dstrip{display:block}
.gtu-result-dstrip i,.gtu-result-dsym{display:block;font-style:normal;text-align:center;color:transparent;-webkit-background-clip:text;
  background-clip:text;background-image:linear-gradient(180deg,#FFFFFF 18%,color-mix(in srgb,__A__ 28%,#FFFFFF) 62%,color-mix(in srgb,__A__ 62%,#FFFFFF) 92%)}
.gtu-result-streak{position:absolute;opacity:0;mix-blend-mode:screen;pointer-events:none;transform-origin:50% 50%;
  background:radial-gradient(ellipse 36% 50% at 50% 50%,color-mix(in srgb,__A__ 55%,transparent) 0%,color-mix(in srgb,__A__ 22%,transparent) 40%,rgba(0,0,0,0) 76%)}
.gtu-result-streak:before{content:"";position:absolute;left:0;right:0;top:104px;height:32px;filter:blur(9px);
  background:linear-gradient(90deg,rgba(0,0,0,0) 4%,color-mix(in srgb,__A__ 50%,transparent) 24%,color-mix(in srgb,__A__ 40%,#FFFFFF) 46%,color-mix(in srgb,__A__ 50%,transparent) 70%,rgba(0,0,0,0) 90%)}
.gtu-result-streak:after{content:"";position:absolute;left:0;right:0;top:117px;height:6px;filter:blur(1.2px);
  background:linear-gradient(90deg,rgba(0,0,0,0) 8%,rgba(255,246,236,.8) 24%,#FFFFFF 46%,rgba(255,246,236,.8) 68%,rgba(0,0,0,0) 86%)}
.gtu-result-kick{font-family:'GTUX','GTUB',sans-serif;font-weight:700;letter-spacing:.5em;text-indent:.5em;color:rgba(255,255,255,.92);
  opacity:0;text-shadow:0 1px 1px rgba(0,0,0,.35),0 4px 18px rgba(0,0,0,.5)}
.gtu-result-kick[dir=rtl]{letter-spacing:0;text-indent:0}
.gtu-result-hglow{position:absolute;inset:0;filter:drop-shadow(0 0 16px color-mix(in srgb,__A__ 42%,transparent))
  drop-shadow(0 0 52px color-mix(in srgb,__A__ 24%,transparent)) drop-shadow(0 10px 30px rgba(0,0,0,.5))}
.gtu-result-hero{font-family:'GTUX','GTUB',sans-serif;font-weight:900;opacity:0}
.gtu-result-hs{display:inline-block;transform-origin:50% 55%}
.gtu-result-reason{font-family:'GTUB',sans-serif;font-weight:600;letter-spacing:-.01em;color:#FFFFFF;
  text-shadow:0 1px 1px rgba(0,0,0,.4),0 4px 18px rgba(0,0,0,.55)}
.gtu-result-rw{display:inline-block;opacity:0}
.gtu-result-wglow{position:absolute;inset:0;filter:drop-shadow(0 6px 14px rgba(0,0,0,.36))
  drop-shadow(0 0 14px color-mix(in srgb,__A__ 80%,transparent)) drop-shadow(0 0 42px color-mix(in srgb,__A__ 50%,transparent))}
.gtu-result-slam{position:absolute;inset:0;opacity:0}
.gtu-result-word{font-family:'GTUX','GTUB',sans-serif;font-weight:900;letter-spacing:.045em}
.gtu-result-word[dir=rtl]{letter-spacing:0}
.gtu-result-stars{position:absolute;display:flex;justify-content:center}
.gtu-result-star{opacity:0;flex:none}
.gtu-result-star svg{display:block;width:100%;height:100%;overflow:visible}
.gtu-result-star .f{fill:#FFFFFF}
.gtu-result-star .o{fill:none;stroke:rgba(255,255,255,.9);stroke-width:5;stroke-linejoin:round}
.gtu-result-chip{z-index:6}
"""


# ================================================================================================ the demo reel's turn
def demo(D):
    """the result turn of motion_gtaui.demo()'s 16:9 reel: the four kinds, each on ONE shot of Rockstar's official GTA 6 footage that
    fits it and lasts the whole turn (shots.json: a cheer in a convertible, a police car on Ocean Drive, a pickup throwing sparks, a
    police stop - never a person being hit), each slam on the narrator's word"""
    turns = (("res_pass", "trailer1", 24.85, 2.55, "passed", "The job is done and the city is yours", {}),    # (on the cut)
             ("res_fail", "launch", 46.35, 1.85, "failed", "Mission failed the police were waiting", {"reason": "The police were waiting"}),
             ("res_waste", "trailer2", 120.75, 2.15, "wasted", "Wasted", {}),
             ("res_bust", "trailer2", 45.35, 3.4, "busted", "The cops close in busted", {}))
    try:
        for _nm, video, *_r in turns:
            D._pack(video)
    except SystemExit as e:                                # (Rockstar's official pack only - never another clip in its place)
        print(f"[gtaui] result: its demo turn is left out - {e}")
        return
    D.ctx._gtu_media0 = 0.0                                # (the reel's takes play from their first frame)
    try:
        for name, video, at, dur, kind, line, kw in turns:
            clip = D.clip(name, video, at, dur)
            a = D.foot(clip, dur)
            D.say(line, a + 0.1, 0.32)
            D.call(gta_ui_result, a, dur + 0.05, kind=kind, bg=clip, **kw)
    finally:
        D.ctx.__dict__.pop("_gtu_media0", None)
