# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - the style's TEXT (research/animation_builder/DESIGN.md 5.1, 5.2, 5.5, 5.6): the id of a new builder style,
its wrapper names, each pick's planner line, the pick records (DESIGN 1.5), INFO (the STYLE info + the planner's header), the
GENERATED theme.py, SHOW, research/devices.json and research/BUILDER.md. Pure text: nothing here renders, writes a file, starts a
process or reads the network; studio.motion / studio.styles / studio.user_styles are imported only INSIDE the functions that need
them (Save / Edit / refresh time - never on the page's GET).

  make_id(name, taken=()) -> "ab_<words>"   lowercase words of the name, every word tplsync.ON_CUT matches dropped (and the last
        word while the joined id matches: end_card, cold_open, countdown_list), <= 16 chars at a word boundary, "ab_style" when no
        word is left (an Arabic / emoji name); then _2, _3 ... while user_styles/<id>, library/style_pack/<id>, an add-on, a
        library/animbuilder/removed/<id>-* folder, a M.THEMES key, a styles.STYLES id, user_styles._reserved(), the prefix of a
        name already on studio.motion (<id>_...) or `taken` has it.
  wrapper_name(id, fn, style, taken) -> name | None   <id>_<fn minus its style prefix>, else <id>_<fn>, else <id>_x_<short> (an x
        breaks a junction such as ..._legend + card -> end_card), then shortened from the left / numbered: the first one with
        ON_CUT(fn) == ON_CUT(name), <= 41 chars, [a-z][a-z0-9_]{2,40}, not in taken, not on studio.motion. None = refuse the pick
        (code "broken"). item_card / teaser_strip (KEEP_NAME) keep their own name.
  planner_line(style_entry, fn, w, pics=()) -> line | None   the source planner's line for fn (styles.available() entry: GTA
        borrow lines included): its JSON renamed to w, ,"img"/"bg"/"src" placeholders stripped, every "key": value holding a
        "media:<shot id>" stripped (any key, lists too) and so is every picture parameter (pics) whose value is a placeholder
        (review AB-RT-1: a planner's "media:<id>" of a shot without footage fails the whole render in hf_build), every other
        template name on studio.motion replaced by its human name (JSON keys never touched), forbidden Autopilot phrases out,
        ONE line, braces doubled consistently (plan_gemini._braces(line) == line). None = the planner never writes
        {"type":"<fn>"} (a prose pack).
  hand_only(A, src=None, gone=(), pics=None) -> [names]   the pictures no planner can give that it needs (a required picture
        hf_build does not fill: img_a / img_b / cutout / map_img / (clip, label) sides ..., or a required / list parameter its
        source planner asked "media:<shot id>" for): pick_record then gives it "hand": [...] and line "" - a wrapper for HAND
        plans only (real files), never in the planner text (animbuilder_rt.style, planner_text), named in BUILDER.md
  synth_line(A, w, example=None) -> line   {{"type":"<w>","<param>":<own example value | public args | "<placeholder>">}} + the
        first sentence of its description; media parameters never listed.
  sig_of(fn) -> [[name, 0] required | [name, 1, JSON default] | [name, 2] (default not JSON) | ["**", 3] (takes **kw)]
  sample_args(A, fn=None) -> {param: value}   own best example > A["sample"] > public / probe args > the SAMPLE table (required
        parameters without defaults); MEDIA keys out (animbuilder_rt's media_args adds them), any OTHER picture / clip parameter
        (cutout, map_img, cut ...) = the marker "<still>" / "<clip>" (the runtime puts stock media there), never a member's file
  pick_record(A, id, taken, style_entry=None, label=None, keep=False, w=None) -> the 1.5 pick (w None = refused "broken");
        w=<frozen name> keeps an Edit's / refresh's wrapper name; a set `taken` gets the new name added
  info(name, niche, picks, style_entries, pace="auto", density="auto", look=None) -> INFO (+ "gap_s", "accent", "dominant")
  theme_text(id, recipe, draft=False) -> the theme.py text (5.2: recipe literals + 4 runtime calls; draft: ID = "<id>__next")
  helpers: show(picks), planner_text(info, picks), rename_info(info, name), recipe_of(...), frozen(recipe), retire(recipe, keys),
        devices(slots, picks), builder_md(id, name, recipe), human(fn, style=None), keep_names()

The recipe (request.json "anim_builder") that theme_text reads: the 1.5 shape + "name" (NAME) + "info" (INFO, frozen at Save) and
optionally "show"; recipe_of() builds it. Pick lines are stored WITHOUT indentation and never start with "- ": the planner
composer (animbuilder_rt.style / planner_text here) indents them under "- On the shot's own footage ..." / "- Full-screen beats ...".
Selftest: python tools/animtext_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import inspect, json, os, pprint, re, sys, time, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("RONA_ANIMBUILDER_DIR") or os.path.join(ROOT, "library", "animbuilder")
MARKET = os.path.join(ROOT, "library", "addons")   # approved add-ons (installed or not): their ids are taken

KEEP_NAME = ("item_card", "teaser_strip")   # picked under their own names (the planners' list logic is keyed on them)
ID_MAX = 16                                  # chars of a new id before its _2 / _3 (wrappers <= 41: <id>_<short>)
W_MAX = 41
W_RX = re.compile(r"[a-z][a-z0-9_]{2,40}")   # the planners' template-name regex (plan_gemini._style_tpl / plan_agents)
ID_RX = re.compile(r"ab_[a-z0-9_]{1,24}")    # a builder style id (the API's rule)
SHOW_MAX = 12                                # the preview reel's animations
MAX_PICKS = 24                               # DESIGN D13: 1 to 24 picks
VISUAL = ("motion", "cuts_only", "wipes", "glitch", "burn_style", "burns", "icons", "money_rain")   # plan keys a mix may take
COMPOSED_PLAN = ("cut_mix", "dissolve_len")   # + what a composed style measured (RI 2b: stylekeys' grammar, a Full study)
PACE = {"calm": "5-8", "normal": "3-6", "fast": "2-4"}      # Rhythm "Shots" (C3) -> shot_len; "auto" = the dominant source's
DENSITY = {"calm": 20, "normal": 12, "busy": 8}             # Rhythm "Animations" -> about one animation every N s
GAP_AUTO = 12
LINE_MAX = 700                               # one planner line (the JSON is never cut)
MEDIA = {"img", "bg", "src", "img_a", "img_b", "imgs", "srcs", "photos", "images", "pics"}   # animbuilder_rt's media_args fills these
PICS = MEDIA | {"media", "nodes", "cutout", "map_img", "image", "photo", "pic", "clips"}       # pictures / clips: never a planner value
_AUTO = {"ctx", "t0", "dur", "K", "t"}
FORBIDDEN = (("timed scene list", "scene list"), ("NOT the automatic planner", ""))   # autopilot.styles(): console-only phrases
OVER_HEAD = "- On the shot's own footage (timed to the word it shows):"
FULL_HEAD = "- Full-screen beats (the template draws its own stage; the shot's footage goes into it where it takes src / bg):"
EXCLUDE = {"smash", "whip", "dip", "flash_in", "data_stage", "watermark", "intro", "money_rain", "source_tag", "gh_word", "fc_grade",
           "centre_js", "exit_fade", "chars", "esc", "page", "demo", "font_css", "reaper_scene"}   # DESIGN 2.1 (animkinds: the list)
PRIVATE = ("studio.motion_signal", "studio.motion_dossier", "studio.motion_private_")
_DEV = ("ft", "gh", "cl", "hd", "fn", "fc", "fp", "rm", "wt", "dp", "pc", "ad")   # device prefixes a human name drops
_WORDS = {"bignum": "big number", "numtag": "number tag", "routemap": "route map", "altchart": "altitude chart", "lowline": "low line",
          "doc": "document", "pip": "picture in picture", "sfx": "sound effect", "vs": "versus", "img": "picture", "pct": "percent",
          "num": "number", "stat": "stat", "tl": "timeline", "bg": "background"}
_NUMK = {"value", "number", "count", "pct", "percent", "end_year", "start_year", "year", "amount", "price", "total", "to", "figure",
         "num", "n", "rank", "of", "days", "x", "y", "a", "b", "span", "zoom", "share", "speed", "max_v", "cells", "crossed"}
_LISTK = {"lines": '["<line>",...]', "items": '["<item>",...]', "rows": '[["<label>",<value>],...]', "bars": '[["<label>",<value>],...]',
          "points": '[["<when>","<note>"],...]', "labels": '["<label>",...]', "captions": '["<caption>",...]', "tags": '["<tag>",...]',
          "route": "[[lon,lat],[lon,lat]]", "places": '[[lon,lat,"<NAME>"]]', "center": "[lon,lat]", "pins": '[["<place>",<x 0-1>,<y 0-1>]]',
          "marks": '["<mark>",...]', "rings": '[[<x>,<y>,<radius>,"<LABEL>"]]', "note": '["<short note>"]'}
SAMPLE = {   # DESIGN 5.6: the last resort for a REQUIRED parameter without a default (neutral, short, no real names)
    "text": "The first test", "title": "The first test", "label": "Top speed", "name": "The prototype", "role": "Test pilot",
    "line": "It changed everything", "caption": "The first flight", "headline": "A new record on the first test", "sub": "Since 2026",
    "kicker": "The first test", "word": "changes", "words": "It changed everything", "quote": "It changed everything.",
    "who": "Test pilot, 2026", "source": "Test report, 2026", "unit": "KM/H", "tag": "NEW", "stamp": "2026", "note": ["The first test"],
    "term": "Prototype", "outlet": "The Daily Report", "handle": "@report", "body": "A short summary of the first test.",
    "header": "REPORT · 2026", "head": "FILE 1 · THE TEST", "channel": "MY CHANNEL", "place": "Test site", "city": "Paris",
    "country": "France", "region": "Europe", "subject": "The prototype", "statement": "It changed everything", "left": "Before",
    "right": "After", "value": 1250, "number": 1250, "count": 1250, "amount": 1250, "total": 1250, "figure": 1250, "price": 1250,
    "n": 7, "num": 7, "rank": 3, "of": 10, "pct": 64, "percent": 64, "share": 64, "year": 2026, "start_year": 1990,
    "end_year": 2026, "time": "12:47", "date": "12 MAY 2026", "days": 12, "lines": ["It changed everything."],
    "items": ["The first test", "The prototype", "The record"], "bars": [["Before", 40], ["After", 85]],
    "rows": [["Before", 40], ["After", 85]], "points": [["2019", "First test"], ["2022", "Prototype"], ["2026", "Today"]],
    "center": [0, 20], "span": 30, "a": 0, "b": 250, "x": 960, "y": 540, "labels": ["First", "Second"], "kind": "confirmed",
    "question": "What changed?", "term_def": "A short definition", "definition": "A short definition", "core": "CORE",
    "bypass": "AIR", "lines_b": ["After"], "lines_a": ["Before"], "captions": ["The first test", "The record"], "at": 0.5,
    "ats": [0.5, 1.5], "line1": "The first test", "line2": "It changed everything", "names": ["First", "Second"],
    "paras": ["A short paragraph about the first test."], "steps": ["First step", "Second step"], "count_label": "TESTS",
    "month": "MAY", "day": 12, "heading": "The first test", "doc": "A short document", "url": "example.com",
    "button": "Learn more", "prompt": "Make it better", "command": "run test", "user": "@user", "age": 30, "code": "A1",
    "codes": ["A1", "B2"], "tags": ["NEW"], "titles": ["The first test", "The record"], "game": "The game", "club": "The club",
    "start": 0, "end": 100, "small": "SINCE 2026", "total_label": "TOTAL"}


# ------------------------------------------------------------------------------------------------ small lazy imports
_AKM = {}


def _ak():
    """studio.animkinds (WP2) when it is on this PC, else None (the records then come from their own A data / our fallbacks)"""
    if "m" not in _AKM:
        try:
            from studio import animkinds as ak
            _AKM["m"] = ak
        except Exception:                                    # noqa: BLE001 - not there yet, or broken: our fallbacks
            _AKM["m"] = None
    return _AKM["m"]


def _M():
    from studio import motion as M
    return M


def _on_cut():
    from studio import tplsync
    return tplsync.ON_CUT


def keep_names():
    """the functions picked under their own names (animkinds.KEEP_NAME when present)"""
    ak = _ak()
    try:
        got = set(getattr(ak, "KEEP_NAME", None) or ()) if ak else set()
    except Exception:                                        # noqa: BLE001
        got = set()
    return got or set(KEEP_NAME)


_TPL = {"key": None, "names": frozenset()}


def _tpl_names():
    """every template on studio.motion (callable, (ctx, t0, dur) first) - cached while the module's attribute count stays"""
    try:
        M = sys.modules.get("studio.motion") or _M()
    except Exception:                                        # noqa: BLE001
        return frozenset()
    key = (id(M), len(vars(M)))
    if _TPL["key"] != key:
        out = set()
        for k, v in list(vars(M).items()):
            if k.startswith("_") or not callable(v) or isinstance(v, type):
                continue
            try:
                if list(inspect.signature(v).parameters)[:3] == ["ctx", "t0", "dur"]:
                    out.add(k)
            except (TypeError, ValueError):
                continue
        _TPL.update(key=key, names=frozenset(out))
    return _TPL["names"]


# ------------------------------------------------------------------------------------------------ 5.1 the id
_TRANSLIT = str.maketrans({"ß": "ss", "æ": "ae", "ø": "o", "œ": "oe", "đ": "d", "ł": "l", "þ": "th", "ð": "d", "ı": "i"})


def _words(name):
    """the lowercase [a-z0-9]+ words of a name (accents folded: "Café" -> cafe)"""
    s = unicodedata.normalize("NFKD", str(name or "")).lower().translate(_TRANSLIT)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", s)


class _Taken:
    """the reservations of a new id (B's checks + A's): read once per make_id"""

    def __init__(self, taken=()):
        from studio import user_styles as U
        self.U, self.taken = U, set(taken or ())
        self.addons = set()
        try:
            self.addons |= set(U._addon_dirs())
        except Exception:                                    # noqa: BLE001
            pass
        try:
            self.addons |= {x for x in os.listdir(MARKET) if os.path.isdir(os.path.join(MARKET, x))}
        except OSError:
            pass
        try:
            self.removed = os.listdir(os.path.join(DIR, "removed"))
        except OSError:
            self.removed = []
        try:
            M = _M()
            self.themes, self.names = set(M.THEMES), list(vars(M))
        except Exception:                                    # noqa: BLE001
            self.themes, self.names = set(), []
        try:
            from studio import styles as S
            self.catalog = {s["id"] for s in S.STYLES}
        except Exception:                                    # noqa: BLE001
            self.catalog = set()
        try:
            self.res = set(U._reserved())
        except Exception:                                    # noqa: BLE001
            self.res = set()

    def __call__(self, sid):
        U = self.U
        return (sid in self.taken or os.path.exists(os.path.join(U.DIR, sid)) or os.path.exists(os.path.join(U.PACK, sid))
                or sid in self.addons or any(x == sid or x.startswith(sid + "-") for x in self.removed) or sid in self.themes
                or sid in self.catalog or sid in self.res or any(k.startswith(sid + "_") for k in self.names))


def make_id(name, taken=()):
    """the id of a NEW builder style: "ab_" + the name's words (see the module docstring); `taken` = more ids to avoid"""
    rx = _on_cut()
    words = [w for w in _words(name) if not rx.search(w)]
    keep = []
    for w in words:
        if len("ab_" + "_".join(keep + [w])) <= ID_MAX:
            keep.append(w)
            continue
        if not keep:                                         # one very long first word: cut it
            keep.append(w[:ID_MAX - 3])
        break
    while keep and rx.search("ab_" + "_".join(keep)):        # a junction: "end card" -> end_card, "cold open", "countdown list"
        keep.pop()
    base = "ab_" + "_".join(keep) if keep else "ab_style"
    busy, sid, n = _Taken(taken), base, 2
    while busy(sid):
        sid = f"{base}_{n}"
        n += 1
    return sid


def _short(fn, style):
    """fn minus its style prefix (gta_countdown_versus -> versus, flight_probe_ft_quote -> ft_quote); base / built-in names whole"""
    s = str(style or "")
    return fn[len(s) + 1:] if s and fn.startswith(s + "_") and len(fn) > len(s) + 1 else fn


def wrapper_name(id, fn, style, taken=()):
    """the wrapper's name for fn in the builder style `id` (see the module docstring) - None when no name passes every rule"""
    if fn in keep_names():
        return fn
    rx = _on_cut()
    want = bool(rx.search(fn))
    try:
        M = _M()
        on_m = lambda w: hasattr(M, w)                       # noqa: E731
    except Exception:                                        # noqa: BLE001
        on_m = lambda w: False                               # noqa: E731
    taken = set(taken or ())
    short = _short(fn, style)
    parts = [p for p in short.split("_") if p]
    tails = ["_".join(parts[k:]) for k in range(1, len(parts))]       # shortened from the left, its last words kept
    cands = [f"{id}_{short}", f"{id}_{fn}", f"{id}_x_{short}"]
    for t in tails:
        cands += [f"{id}_{t}", f"{id}_x_{t}"]
    for k in range(2, MAX_PICKS + 2):                        # the same function from many styles: numbered
        cands += [f"{id}_{b}_{k}" for b in [short] + tails]
    for w in dict.fromkeys(cands):
        if (len(w) <= W_MAX and W_RX.fullmatch(w) and bool(rx.search(w)) == want and w not in taken and not on_m(w)):
            return w
    return None


# ------------------------------------------------------------------------------------------------ human names + the scrub
_PFX = {"key": None, "ids": ()}


def _prefix_ids():
    """style / theme ids a template name can start with, longest first (cached per studio.motion size)"""
    M = sys.modules.get("studio.motion")
    key = (id(M), len(vars(M)) if M else 0)
    if _PFX["key"] != key:
        ids = set()
        try:
            ids |= set(M.THEMES) if M else set()
        except Exception:                                    # noqa: BLE001
            pass
        try:
            from studio import styles as S
            ids |= {s["id"] for s in S.STYLES}
        except Exception:                                    # noqa: BLE001
            pass
        try:
            from studio import user_styles as U
            ids |= set(U._ids())
        except Exception:                                    # noqa: BLE001
            pass
        _PFX.update(key=key, ids=tuple(sorted((i for i in ids if i), key=len, reverse=True)))
    return _PFX["ids"]


def _safe_name(s):
    """a human name the planners' regexes can never read as a template: no braces, every template word capitalised"""
    s = re.sub(r"[{}\\]", "", " ".join(str(s or "").split()))
    names = _tpl_names()
    s = re.sub(r"(?<![A-Za-z0-9_])[a-z][a-z0-9_]*(?![A-Za-z0-9_])", lambda m: m.group(0).capitalize() if m.group(0) in names else m.group(0), s)
    return s[:1].upper() + s[1:]


def human(fn, style=None):
    """a template's human name ("Big number") - fn = its name or the function: animkinds.name when present (it takes the
    function), else its words without the style / device prefix"""
    name = fn if isinstance(fn, str) else getattr(fn, "__name__", "")
    ak = _ak()
    if ak:
        f = fn if callable(fn) else getattr(sys.modules.get("studio.motion"), str(name), None)
        if callable(f):
            try:
                n = ak.name(f, style)
                if isinstance(n, str) and n.strip():
                    return _safe_name(n)
            except Exception:                                # noqa: BLE001
                pass
    s = str(name or "")
    for p in ((style,) if style else ()) + _prefix_ids():
        if p and s.startswith(p + "_") and len(s) > len(p) + 1:
            s = s[len(p) + 1:]
            break
    parts = [p for p in s.split("_") if p]
    if len(parts) > 1 and parts[0] in _DEV:
        parts = parts[1:]
    return _safe_name(" ".join(_WORDS.get(p, p) for p in parts) or s)


_TOK = re.compile(r"(?<![A-Za-z0-9_])[a-z][a-z0-9_]{1,60}(?![A-Za-z0-9_])")


def _scrub(text, fn=None, w=None):
    """every template name on studio.motion -> its human name (fn itself -> w), JSON keys ("stamp": ...) never touched: the
    planner must never pick an un-picked source template (it would render unscoped, in its own colours)"""
    names = _tpl_names()
    if not names:
        return text

    def rep(m):
        t = m.group(0)
        if w and t == w:
            return t
        if m.start() > 0 and text[m.start() - 1] == '"' and re.match(r'"\s*:', text[m.end():m.end() + 4]):
            return t                                         # a parameter name: the template reads it
        if fn and t == fn:
            return w or t
        if t not in names:
            return t
        q0, q1 = text.rfind('"', 0, m.start()), text.find('"', m.end())
        if q0 >= 0 and q1 >= 0 and re.fullmatch(r"[a-z0-9_|]+", text[q0 + 1:q1]):
            return t                                         # an option value ("kind":"stamp", "a|pill|b"): as it is written
        return t.capitalize() if "_" not in t else human(t)   # a plain word (chapter, stamp, versus) keeps its meaning
    return _TOK.sub(rep, text)


def _no_forbidden(text):
    """the phrases that make Autopilot call a style console-only, out of a line ("(NOT the automatic planner)" leaves nothing)"""
    hit = False
    for a, b in FORBIDDEN:
        if re.search(re.escape(a), text, re.I):
            hit = True
            if not b:
                text = re.sub(r"\s*\(\s*" + re.escape(a) + r"\s*\)", "", text, flags=re.I)
            text = re.sub(re.escape(a), b, text, flags=re.I)
    if hit:                                                  # what the phrase leaves behind: "()", ", ;"
        text = re.sub(r"\s*,\s*([;,.])", r"\1", re.sub(r"\(\s*[,;]?\s*\)", "", text))
    return text


# ------------------------------------------------------------------------------------------------ 5.5 planner lines
_OBJ = re.compile(r'\{\s*"type"\s*:\s*"([a-z][a-z0-9_]*)"')
_BULLET = re.compile(r"\s?-\s")                             # a top-level bullet (plan_agents._full_names' rule)
_ITEM_LEAD = re.compile(r"\s*(?:-\s*)?(?:overlays?\s*:\s*)?", re.I)
_MV = r'(?:"[^"\n]*"|<[^<>\n]*>|\.\.\.|\[[^\[\]\n]*\]|-?\d[\d.]*|[A-Za-z_]+)'
_MEDIA_KV = r'"(?:img|bg|src)"\s*:\s*' + _MV


def _single(text):
    """a planner with SINGLE braces: each line written for str.format ({{"type": ...}}, consistently) is un-doubled"""
    out = []
    for ln in str(text or "").split("\n"):
        if ("{{" in ln or "}}" in ln) and not re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", ln)):
            ln = ln.replace("{{", "{").replace("}}", "}")
        out.append(ln)
    return "\n".join(out)


def _double(text):
    """every brace doubled: plan_gemini._braces(text) == text, and str.format() gives the single-brace JSON back"""
    return text.replace("{", "{{").replace("}", "}}")


def _ls(text, i):
    return text.rfind("\n", 0, i) + 1


def _le(text, i):
    j = text.find("\n", i)
    return len(text) if j < 0 else j


def _close(text, a, quotes=True):
    """the end (exclusive) of the {...} that opens at a - None when it never closes"""
    depth, q, i, n = 0, False, a, len(text)
    while i < n:
        c = text[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c in '"\n':
                q = False
        elif c == '"' and quotes:
            q = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def _objects(text):
    """the top-level {"type":"<name>", ...} objects of a single-brace text -> [(name, start, end)]"""
    out, end = [], -1
    for m in _OBJ.finditer(text):
        a = m.start()
        if a < end:                                          # inside the object before (a nested "type")
            continue
        b = _close(text, a) or _close(text, a, quotes=False) or _le(text, a)
        out.append((m.group(1), a, b))
        end = b
    return out


def _sep(between):
    """(end of the earlier object's words, start of the later one's) in the text between two objects on one line"""
    last = None
    for m in re.finditer(r"\s*[,;]\s*", between):
        last = m
    if last:
        return last.start(), last.end()
    if re.fullmatch(r"\s*(?:or|then|and|\+|&|/|\|)?\s*", between, re.I):
        return 0, len(between)
    return len(between), len(between)                       # all of it says something about the earlier one


def _walk_back(text, objs, L0):
    """an indented prose line holding the object continues a bullet: its head and the lines between -> (start, stopped at another
    object's line)"""
    s = L0
    while s > 0:
        p0 = _ls(text, s - 1)
        prev = text[p0:s - 1]
        if not prev.strip():
            return s, False
        if any(o[1] < s and o[2] > p0 for o in objs):
            return s, True
        if _BULLET.match(prev):
            return p0, False
        if not re.match(r"\s", prev):                        # an unindented line that is no bullet: a header - not ours
            return s, False
        s = p0
    return s, False


def _clause(text, s, a, after_obj):
    """the start of the clause that holds the object: after the last sentence end before it; a long lead (or one that continues
    another object's sentence) also loses what comes before its last colon / comma"""
    pre = text[s:a]
    cut = 0
    for m in re.finditer(r"(?<=[.;!?])\s+", pre):
        cut = m.end()
    rest = pre[cut:]
    if after_obj or len(" ".join(rest.split())) > 80:
        best = None
        for m in re.finditer(r'(?<!")\s*:\s+|,\s+' if after_obj else r'(?<!")\s*:\s+', rest):
            if rest[m.end():].strip():
                best = m
        if best:
            cut += best.end()
    return s + cut


def _strip_media(seg):
    ""","img":"<panel>" / ,"bg":<still> / ,"src":... pairs out: the renderer fills them from the shot (G1)"""
    seg = re.sub(r"\s*,\s*" + _MEDIA_KV, "", seg)
    return re.sub(r"(\{)\s*" + _MEDIA_KV + r"\s*,\s*", r"\1", seg)


_KEY = re.compile(r'"([A-Za-z_][A-Za-z0-9_]*)"\s*:\s*')
_PLACE_ANY = re.compile(r"<[^<>\n]*>|\.\.\.|…")
MREF = re.compile(r'(?:^|["\[,{])\s*media:')                # a "media:<shot id>" shot reference (never "Social media: ...")


def _value_end(s, i):
    """the end (exclusive) of the planner-JSON value that starts at i: a [..] / {..} (nested, quotes respected), a "string", a
    <placeholder>, else a bare word / number up to the next , } ]"""
    n = len(s)
    if i >= n:
        return i
    c = s[i]
    if c in "[{":
        depth, q, j = 0, False, i
        while j < n:
            ch = s[j]
            if q:
                if ch == "\\":
                    j += 2
                    continue
                if ch in '"\n':
                    q = False
            elif ch == '"':
                q = True
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
                if depth == 0:
                    return j + 1
            elif ch == "\n":
                return j
            j += 1
        return n
    if c == '"':
        j = i + 1
        while j < n and s[j] not in '"\n':
            j += 2 if s[j] == "\\" else 1
        return min(j + 1, n)
    if c == "<":
        j = s.find(">", i)
        return n if j < 0 else j + 1
    m = re.match(r"[^,}\]\n]*", s[i:])
    return i + len(m.group(0).rstrip())


def _strip_obj(obj, pics):
    """one {"type": ...} object of a line without its media pairs -> (object, the keys taken out): any pair whose value holds a
    "media:" shot reference (a list too), and a picture parameter (pics) whose value holds a placeholder / "..." (a "<panel>", a
    ["<clip>", "label"] side): no planner can give a picture, and a "media:<id>" of a shot that found no footage fails the WHOLE render
    in hf_build (_resolve's KeyError) before the wrapper runs - review AB-RT-1"""
    pairs, depth, q, i, n = [], 0, False, 0, len(obj)
    while i < n:
        c = obj[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c in '"\n':
                q = False
            i += 1
            continue
        if c == '"':
            m = _KEY.match(obj, i) if depth == 1 else None
            if m:
                ve = _value_end(obj, m.end())
                pairs.append((m.group(1), i, ve, obj[m.end():ve]))
                i = max(ve, i + 1)
                continue
            q = True
        elif c in "[{":
            depth += 1
        elif c in "]}":
            depth -= 1
        i += 1
    gone = []
    for k, a, b, v in reversed(pairs):
        if k == "type" or not (MREF.search(v) or (k in pics and _PLACE_ANY.search(v))):
            continue
        pre = re.search(r",\s*$", obj[:a])
        if pre:
            obj = obj[:pre.start()] + obj[b:]
        else:
            post = re.match(r"\s*,\s*", obj[b:])
            obj = obj[:a] + obj[b + (post.end() if post else 0):]
        gone.append(k)
    return obj, gone[::-1]


def _strip_pairs(seg, w, pics):
    """every {"type":"<w>", ...} object of a line through _strip_obj -> (line, the keys taken out)"""
    gone = []
    for name, a, b in reversed(_objects(seg)):
        if name == w:
            new, g = _strip_obj(seg[a:b], pics)
            seg = seg[:a] + new + seg[b:]
            gone = g + gone
    return seg, gone


def _cap(seg, w):
    """a line over LINE_MAX loses the end of its prose (never a piece of its JSON)"""
    if len(seg) <= LINE_MAX:
        return seg
    end = max((o[2] for o in _objects(seg) if o[0] == w), default=0)
    if end >= LINE_MAX:
        return seg
    cut = max((m.end() for m in re.finditer(r"[.;!?](?=\s)", seg[:LINE_MAX]) if m.end() > end), default=0)
    if not cut:
        cut = seg.rfind(" ", end, LINE_MAX)
        return (seg[:cut] if cut > end else seg[:LINE_MAX]).rstrip(" ,;") + " ..."
    return seg[:cut]


def _prose(line):
    """the words of a line outside its JSON objects"""
    t = _single(line)
    for _, a, b in reversed(_objects(t)):
        t = t[:a] + " " + t[b:]
    return " ".join(t.split())


def planner_line(style_entry, fn, w, pics=()):
    """the source style's planner line for fn, renamed to w and cleaned (module docstring) - None when it has none. pics = the
    animation's picture parameters (_pictures): their placeholder values go too, as every "media:<shot id>" value does"""
    return _planner_line(style_entry, fn, w, pics)[0]


def _planner_line(style_entry, fn, w, pics=()):
    """planner_line -> (line | None, the keys its JSON lost: media references / picture placeholders)"""
    pl = style_entry.get("planner") if isinstance(style_entry, dict) else None
    if not (pl and fn and w):
        return None, []
    text = _single(pl)
    objs = _objects(text)
    mine = [k for k, o in enumerate(objs) if o[0] == fn]
    if not mine:
        return None, []
    k = next((k for k in mine if _ITEM_LEAD.fullmatch(text[_ls(text, objs[k][1]):objs[k][1]])), mine[0])
    _, a, b = objs[k]
    L0 = _ls(text, a)
    prev = objs[k - 1] if k > 0 and objs[k - 1][2] > L0 else None
    mode = "item"
    if prev is not None:                                     # another object before ours on this line: our words start after it
        s = prev[2] + _sep(text[prev[2]:a])[1]
    elif _ITEM_LEAD.fullmatch(text[L0:a]):
        s = a
    else:                                                    # prose before the object: its clause (from the bullet head)
        mode, s, after = "prose", L0, False
        line0 = text[L0:_le(text, L0)]
        if re.match(r"\s", line0) and not _BULLET.match(line0):
            s, after = _walk_back(text, objs, L0)
        s = _clause(text, s, a, after)
    kk, e_obj = k, b                                         # "X or Y" of the same template: one line
    while (kk + 1 < len(objs) and objs[kk + 1][0] == fn and len(text[objs[kk][2]:objs[kk + 1][1]]) <= 40
           and "\n" not in text[objs[kk][2]:objs[kk + 1][1]]):
        kk += 1
        e_obj = objs[kk][2]
    nxt = objs[kk + 1] if kk + 1 < len(objs) else None
    Le = _le(text, e_obj)
    if nxt is not None and nxt[1] < Le:                      # another object later on this line: ours ends before its words
        e = e_obj + _sep(text[e_obj:nxt[1]])[0]
    else:                                                    # the lines that continue it (deeper, or a sentence that runs on)
        e, i = Le, Le
        base = len(text[L0:]) - len(text[L0:].lstrip(" \t"))
        last, runs_on = text[_ls(text, e_obj):Le], False
        while i < len(text):
            j = _le(text, i + 1)
            ln = text[i + 1:j]
            if not ln.strip() or _BULLET.match(ln):
                break
            m = _OBJ.search(ln)
            if m:                                            # the next template's line: does our sentence run on into it?
                lead = ln[:m.start()].strip()
                runs_on = bool(lead) and bool(re.match(r"[a-z(]", lead))
                break
            ind = len(ln) - len(ln.lstrip(" \t"))
            if ind == 0 or (ind <= base and (re.search(r"[.!?]\s*$", last) or not re.match(r"""[a-z("'0-9]""", ln.strip()))):
                break
            e = i = j
            last = ln
        tail = text[e_obj:e]
        if runs_on and tail.strip() and not re.search(r"""[.;:!?)\]"'>]\s*$""", tail):
            m = None                                         # "... then the questions with the" / "mascot, the dossier {...}":
            for m in re.finditer(r"\s*[,;]\s*", tail):        # its last clause belongs to the next template
                pass
            if m:
                e = e_obj + m.start()
    seg = re.sub(r"[ \t]*\n[ \t]*", " ", text[s:e])
    seg = re.sub(r"^\s*(?:-\s+)?(?:overlays?\s*:\s*)?", "", seg, flags=re.I)
    seg = re.sub(r"^(?:and|or|then|but)\s+", "", seg, flags=re.I)
    seg = re.sub(r"(?:\s*[,;+&]|\s+(?:or|then|and))+\s*$", "", seg, flags=re.I).strip()
    seg = re.sub(r'"type"\s*:\s*"' + re.escape(fn) + '"', '"type":"' + w + '"', seg)
    seg, gone = _strip_pairs(seg, w, set(pics or ()))
    seg = _no_forbidden(_scrub(_strip_media(_no_media_text(seg)), fn, w))
    seg = _cap(re.sub(r"\s{2,}", " ", seg).strip(), w)
    if f'"type":"{w}"' not in seg or MREF.search(seg):       # (a shot reference left in some other form: the line is not offered)
        return None, gone
    return _double(seg), gone


def _no_media_text(s):
    """prose without its "media:<shot id>" notes ('(plans: imgs accept "media:<shot id>")', '..., "media:<shot id>" or a clip path')"""
    s = re.sub(r"\s*\([^(){}]*media:<[^(){}]*\)", "", s)
    s = re.sub(r',\s*"?media:<[^<>{}]*>"?(?=\s+or\b)', "", s)
    return s


def _first_sentence(s, n=140):
    s = " ".join(str(s or "").split())
    m = re.search(r"(?<=[.!?])\s", s)
    s = s[:m.start()] if m else s
    if len(s) > n:
        s = s[:n].rsplit(" ", 1)[0].rstrip(",;:") + " ..."
    return s


def _jsonable(v):
    try:
        return json.loads(json.dumps(v, allow_nan=False)) == v
    except (TypeError, ValueError):
        return False


def _walk(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from _walk(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _walk(x)
    else:
        yield v


_FILE = re.compile(r"\.(?:jpe?g|png|webp|gif|bmp|svg|mp4|mov|webm|mkv|m4v|mp3|wav|m4a)$", re.I)
_PATHY = re.compile(r"(?:media[:/]|projects[\\/]|user_styles[\\/]|library[\\/]|[A-Za-z]:[\\/]|/|\\\\)")


def _is_file(v):
    """a value that is (or holds) a file / media path - never a sample, never in a planner line"""
    return any(isinstance(x, str) and (_FILE.search(x.strip()) or _PATHY.match(x.strip())) for x in _walk(v))


def _is_place(v):
    return isinstance(v, str) and (bool(re.fullmatch(r"\s*<[^<>]*>\s*", v)) or v.strip() in ("...", "…"))


_MARKS = ("<clip>", "<still>")


def _nested_marks(v):
    """a list / dict value that carries the media markers INSIDE it next to its own data - a (clip, label) side of split_compare /
    twin_panel / split_pair, a card {"src": "<still>", "labels": [...]}, a timeline event's picture: a sample keeps it as it is
    (animbuilder_rt._markers puts the stock media where a marker is). Never one with another placeholder or a file in it."""
    if not isinstance(v, (list, tuple, dict)) or not _jsonable(v):
        return False
    xs = list(_walk(v))
    marks = [x for x in xs if isinstance(x, str) and x.strip() in _MARKS]
    rest = [x for x in xs if not (isinstance(x, str) and x.strip() in _MARKS)]
    return bool(marks) and bool(rest) and not any(
        isinstance(x, str) and (_is_place(x) or _FILE.search(x.strip()) or _PATHY.match(x.strip())) for x in rest)


def _clean_params(d, takes=None, kw=False, text=()):
    """a params dict minus media keys, files, "<placeholders>", non-JSON values and (when the signature is known) keys the
    template does not take. text = the template's own text parameters (fn.text_params: gta_guide_flow's "nodes" are labels -
    a PICS name, kept)"""
    out = {}
    for k, v in (d or {}).items() if isinstance(d, dict) else ():
        if not isinstance(k, str) or (k in PICS and k not in text) or k in _AUTO or k == "type":
            continue
        if takes is not None and k not in takes and not kw:
            continue
        if v is None or _is_file(v) or _is_place(v) or any(_is_place(x) for x in _walk(v)) or not _jsonable(v):
            continue
        out[k] = v
    return out


def _own_example(A):
    """the member's own best example's params (score first, then the index's order)"""
    ex = [e for e in (A.get("examples") or []) if isinstance(e, dict) and isinstance(e.get("params"), dict) and e["params"]]
    ex.sort(key=lambda e: -float(e.get("score") or 0) if isinstance(e.get("score"), (int, float)) else 0.0)
    for e in ex:
        d = _clean_params(e["params"])
        if d:
            return d
    return {}


def _placeholder(n):
    if n in _LISTK:
        return _LISTK[n]
    if n in _NUMK or "year" in n or n.endswith(("_at", "_value", "_count", "_pct", "_num", "_total")):
        return "<number>"
    return json.dumps(f"<{n.replace('_', ' ')}>")


def _source(A):
    """the source template function of an animation (its "mod": a built-in -> studio.motion, user:<sid> -> that style's theme.py) -
    None when it is not on this PC"""
    fn, mod = A.get("fn"), str(A.get("mod") or "")
    if not fn:
        return None
    try:
        if mod.startswith("user:"):
            from studio import user_styles as U
            m = U._load(mod[5:])
            f = getattr(m, fn, None) if m else None
        else:
            f = getattr(_M(), fn, None)
        if callable(f) and list(inspect.signature(f).parameters)[:3] == ["ctx", "t0", "dur"]:
            return f
    except Exception:                                        # noqa: BLE001 - a style that does not load = a gone source
        pass
    return None


def sig_of(fn):
    """the fallback signature of a source (DESIGN 1.5): the parameters after (ctx, t0, dur), *args dropped"""
    try:
        ps = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return []
    if [p.name for p in ps[:3]] == ["ctx", "t0", "dur"]:
        ps = ps[3:]
    out = []
    for p in ps:
        if p.kind == p.VAR_POSITIONAL:
            continue
        if p.kind == p.VAR_KEYWORD:
            out.append(["**", 3])
        elif p.default is p.empty:
            out.append([p.name, 0])
        elif _jsonable(p.default):
            out.append([p.name, 1, p.default])
        else:
            out.append([p.name, 2])
    return out


def _params(A, src=None):
    """[{"n", "req", "d"?}] of an animation: A["params"] (the index), else its live signature"""
    ps = A.get("params")
    if isinstance(ps, list) and all(isinstance(p, dict) and p.get("n") for p in ps):
        return ps
    src = src or _source(A)
    out = []
    for s in sig_of(src) if src else []:
        if s[0] == "**":
            continue
        out.append({"n": s[0], "req": s[1] == 0, **({"d": s[2]} if s[1] == 1 else {})})
    return out


def _sig_params(A):
    """a fallback signature from the index's params when the source is gone"""
    out = []
    for p in A.get("params") or []:
        if isinstance(p, dict) and p.get("n"):
            out.append([p["n"], 0] if p.get("req") else ([p["n"], 1, p["d"]] if "d" in p and _jsonable(p["d"]) else [p["n"], 2]))
    return out


def _js(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def synth_line(A, w, example=None):
    """a planner line made from the animation itself (a pack that lists its templates in prose, a template no planner writes)"""
    A = A or {}
    fn = A.get("fn") or ""
    vals = example if isinstance(example, dict) else (_own_example(A) or _clean_params(A.get("sample")) or _clean_params(A.get("args")))
    vals = _clean_params(vals)
    src = _source(A)
    media = _pictures(A, src)                                # + what the probe / the member's examples show as a picture
    parts = ['"type":' + json.dumps(w)]
    for p in _params(A):                                     # (never a picture / clip parameter: the planner cannot give one)
        n = p.get("n")
        if not isinstance(n, str) or n in media or n in _AUTO or n == "**":
            continue
        v = vals.get(n)
        if v is not None and len(_js(v)) <= 120:
            parts.append(json.dumps(n) + ":" + _js(v))
        elif p.get("req"):
            parts.append(json.dumps(n) + ":" + _placeholder(n))
    desc = _first_sentence(A.get("desc") or A.get("doc") or (inspect.getdoc(src) if src else "") or A.get("name") or "")
    desc = desc.replace("{", "(").replace("}", ")")
    line = "{" + ",".join(parts) + "}" + (" " + desc if desc else "")
    return _double(_no_forbidden(_scrub(line, fn, w)))


_MCALL = (r"(?:\w*(?:med|media|img|image|pic|photo|still|frame|poster|cutout|bg|video|src)\w*|media)\(\s*(?:ctx\s*,\s*)?"
          r"(?:[\w.]+\s*,\s*)?")                          # a call that turns a parameter into a picture / clip on the page
_MP = {}


def _media_params(src):
    """the parameters a template hands to a media call (ctx.media / its module's _med / _bg ...): pictures and clips, whatever their
    names (cl_rank's cutout, map_circle's map_img, dp_parallax's cut) - cached per function"""
    k = id(src)
    if k not in _MP:
        try:
            code = inspect.getsource(src)
            ps = [p for p in list(inspect.signature(src).parameters)[3:]]
        except (OSError, TypeError, ValueError):
            code, ps = "", []
        _MP[k] = {p for p in ps if re.search(_MCALL + re.escape(p) + r"\b", code)}
    return _MP[k]


FILLED = ("img", "bg", "src")                  # the pictures hf_build fills from the shot's own footage (img on picture shots /
#                                                cl_* cards: animbuilder_rt.call puts the shot's src there)
LISTP = ("imgs", "items", "photos", "images", "pics", "srcs", "clips", "media", "nodes")   # picture LISTS: a device's whole point


def _pictures(A, src=None):
    """the parameters of an animation that take a picture / clip: the MEDIA / PICS names, what its code hands to a media call, and
    what its public args / sample / the member's examples give as one ("<still>" / "<clip>", a file, a (picture, label) side, a
    "media:<shot id>")"""
    A = A or {}
    src = src if callable(src) else _source(A)
    out = set(PICS) | (_media_params(src) if src is not None else set())
    for d in [A.get("args"), A.get("sample")] + [e.get("params") for e in A.get("examples") or [] if isinstance(e, dict)]:
        for k, v in (d or {}).items() if isinstance(d, dict) else ():
            if isinstance(k, str) and (_is_mark(v) or _is_file(v) or _nested_marks(v)
                                       or any(isinstance(x, str) and MREF.search(x) for x in _walk(v))):
                out.add(k)
    if src is not None:                                  # the source says which of them are text (fn.text_params: gta_guide_flow's
        out -= set(getattr(src, "text_params", ()) or ())   # "nodes" are labels + glyph names - as a picture list the flow went
    return out                                          # hand-only and never reached a planner, 2026-11-08 merge review)


def _is_mark(v):
    return isinstance(v, str) and v.strip() in _MARKS


def _required(A, src=None):
    """the parameters an animation cannot draw without (no default): the live signature's, else the index's"""
    src = src if callable(src) else _source(A or {})
    if src is not None:
        return [s[0] for s in sig_of(src) if s[0] != "**" and s[1] == 0]
    return [p["n"] for p in (A or {}).get("params") or [] if isinstance(p, dict) and p.get("n") and p.get("req")]


def hand_only(A, src=None, gone=(), pics=None):
    """the picture parameters no planner can give that an animation needs -> [names] ([] = the planners may use it): a required
    picture the renderer does not fill from the shot (cl_pair's img_a / img_b, cl_rank's cutout, map_circle's map_img, versus's
    center_img, twin_panel's (clip, caption) sides), or a parameter its source planner asked shot pictures for ("media:<shot id>":
    split_pair's sides, ft_polaroids' imgs) that is required or a picture list. Such a pick is a wrapper for HAND plans only (real
    picture files): never in the planner text - a "media:<id>" of a shot without footage fails the whole render (review AB-RT-1)"""
    pics = _pictures(A, src) if pics is None else pics
    text = set(getattr(src, "text_params", ()) or ()) if src is not None else set()
    req = set(_required(A, src))
    out = {k for k in req if k in pics and k not in FILLED and k not in text}
    out |= {k for k in gone or () if (k in req or k in LISTP) and k not in FILLED and k not in text}
    if not out and src is not None and getattr(src, "hand_only", False):   # the source says so itself (fn.hand_only: GTA's
        out = {"its pictures / clip, made by hand first"}   # gta_reveal_recreate needs its recreation render first - offered to
    return sorted(out)                                  # the planners it went into automatic plans, 2026-11-08 merge review)


def _marker(v, name=""):
    """a sample value for a picture / clip parameter: "<still>" / "<clip>" (the runtime puts its stock media there) - a list stays a
    list; never the member's own file"""
    if isinstance(v, (list, tuple)):
        return [_marker(x, name) for x in v] or ["<still>"]
    if v in ("<clip>", "<still>"):
        return v
    if isinstance(v, str) and re.search(r"\.(?:mp4|mov|webm|mkv|m4v)$", v.strip(), re.I):
        return "<clip>"
    return "<clip>" if not isinstance(v, str) and re.search(r"clip|video|src", name) else "<still>"


def _sample_value(n):
    if n in SAMPLE:
        return SAMPLE[n]
    if "year" in n:
        return 1990 if re.search(r"from|start|first", n) else 2026
    if n.endswith("_at"):                                    # a time inside the template (s)
        return 0.5
    if n.endswith(("_value", "_count", "_num", "_total")):
        return 1250
    if n.endswith("_pct"):
        return 64
    return "The first test"


def sample_args(A, fn=None):
    """the params of the pick's live sample / reel slot (DESIGN 5.6): own best example > A["sample"] > public / probe args > the
    SAMPLE table (required params). The design's media keys (MEDIA: src, bg, img, imgs ...) are left out - animbuilder_rt's
    media_args adds them; every OTHER picture / clip parameter (cutout, map_img, cut ...: a "<still>" / "<clip>" in the args, a file
    in an example, or a parameter the template hands to a media call) gets the marker "<still>" / "<clip>" instead of a value: the
    runtime puts its stock media there (a member's own file never goes into a sample)"""
    A = A or {}
    src = fn if callable(fn) else _source(A)
    sig = sig_of(src) if src else _sig_params(A)
    known = bool(sig) or src is not None
    takes = {s[0] for s in sig if s[0] != "**"} if known else None
    kw = any(s[0] == "**" for s in sig)
    req = [s[0] for s in sig if s[0] != "**" and s[1] == 0]
    text = set(getattr(src, "text_params", ()) or ()) if src is not None else set()   # (labels, never pictures: 2026-11-08 merge review -
    pics = ((_media_params(src) if src else set()) | (PICS & (takes or set()))) - MEDIA - text   # the flow's icons got stock photos)
    marks = {}
    srcs = [e.get("params") for e in sorted((e for e in A.get("examples") or [] if isinstance(e, dict)),
                                            key=lambda e: -float(e["score"]) if isinstance(e.get("score"), (int, float)) else 0.0)]
    for d in srcs + [A.get("sample"), A.get("args")]:
        for k, v in (d or {}).items() if isinstance(d, dict) else ():
            if (isinstance(k, str) and k not in MEDIA and k not in _AUTO and (takes is None or k in takes or kw)
                    and (k in pics or v in _MARKS or _is_file(v) or _nested_marks(v)) and k not in marks):
                marks[k] = json.loads(json.dumps(v)) if _nested_marks(v) else _marker(v, k)    # (clip, label) keeps its label
    out = {}
    for d in (_own_example(A), A.get("sample"), A.get("args")):
        d = {k: v for k, v in _clean_params(d, takes, kw, text).items() if k not in marks and k not in pics}
        if not d:
            continue
        if not out:
            out = dict(d)
        else:
            out.update({k: d[k] for k in req if k not in out and k in d})
    for k in req:
        if k in pics and k not in marks:
            marks[k] = _marker(None, k)
    own = {s[0] for s in sig if s[0] != "**" and s[1] == 1 and len(s) > 2 and s[2] is None}
    for k in [k for k, v in marks.items() if k in own and isinstance(v, str)]:
        del marks[k]                      # an OPTIONAL picture (map_img=None): the template's own one (gta_atlas: its Leonida map), never a stock photo
    out.update(marks)
    for k in req:
        if k not in out and (k not in PICS or k in text) and k not in _AUTO:
            out[k] = _sample_value(k)
    if "center" in out and takes and "span" in takes and "span" not in out and "center" not in pics:
        out["span"] = 30
    return out


# ------------------------------------------------------------------------------------------------ the pick record (1.5)
PICK_KEYS = ("key", "fn", "style", "style_name", "mod", "bundle", "inline", "w", "label", "keep", "keep_name", "layout", "kind", "from",
             "sample", "line", "doc", "sig")


def _flat(s, n=400):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " ..."


def _label(s):
    s = re.sub(r"[{}\\]", "", " ".join(str(s or "").split()))
    return s[:40].strip()


def _mod_theme(src):
    """the theme id of the module that defines a source (user_style_<sid> -> sid; studio.motion_<x> -> the theme of its THEME)"""
    mod = getattr(src, "__module__", "") or ""
    if mod.startswith("user_style_"):
        return mod[len("user_style_"):].removesuffix("__next")
    if mod.startswith("studio.motion_"):
        try:
            M = _M()
            th = getattr(sys.modules.get(mod), "THEME", None)
            hit = next((k for k, v in M.THEMES.items() if th is not None and v is th), None)
            return hit or (mod[len("studio.motion_"):] if mod[len("studio.motion_"):] in M.THEMES else None)
        except Exception:                                    # noqa: BLE001
            return None
    return None


def _style_theme(style, entry):
    return (entry or {}).get("theme") or ("" if style == "classic" else style)


def _mod_of(src, fn):
    ak = _ak()
    if ak:
        try:
            m = ak.mod_of(src) if src is not None else None
            if m:
                return m
        except Exception:                                    # noqa: BLE001
            pass
    mod = getattr(src, "__module__", "") or ""
    if mod.startswith("user_style_"):
        return "user:" + mod[len("user_style_"):].removesuffix("__next")
    return mod if mod.startswith("studio.motion") else "studio.motion"


def _bundle(style, entry, src):
    st = _style_theme(style, entry)
    ak = _ak()
    if ak and src is not None:
        try:
            b = ak.bundle(st, src)
            if isinstance(b, (list, tuple)):
                return list(b)
        except Exception:                                    # noqa: BLE001
            pass
    mt = _mod_theme(src) if src is not None else None
    return ([mt] if mt and mt != st else []) + ([st] if st else [])


def _inline(style, entry, src):
    st = _style_theme(style, entry)
    ak = _ak()
    if ak and src is not None:
        try:
            i = ak.inline(st, src)
            if i:
                return i
        except Exception:                                    # noqa: BLE001
            pass
    return (_mod_theme(src) if src is not None else None) or st


def _layout(src, fn):
    ak = _ak()
    if ak and src is not None:
        try:
            v = ak.layout(src)
            if v in ("over", "full"):
                return v
        except Exception:                                    # noqa: BLE001
            pass
    return "over" if re.search(r"label|tag|kicker|caption|pill|note|lowline|lower|credit|stamp|arrow|source|punch|sfx|badge|mark|"
                               r"circle|word|clock|numtag|figure|transcript|boxes", fn) else "full"


def _kind(src):
    ak = _ak()
    if ak and src is not None:
        try:
            return ak.kind(src) or "other"
        except Exception:                                    # noqa: BLE001
            pass
    return "other"


def pick_record(A, id, taken, style_entry=None, label=None, keep=False, w=None, when=None):
    """one pick of the recipe (DESIGN 1.5) from an animation record A (index.json / public.json shape, or hand-made with at least
    fn + style): `id` = the builder style's id (never the __next one), `taken` = the wrapper names already used in this style (a
    set gets the new name added), style_entry = the source style's styles.available() entry (its planner text), label = the
    member's own name for it (C4), keep = "Keep its own colours", w = a FROZEN wrapper name (Edit / refresh). "w": None = no
    wrapper name passes the rules -> refuse the pick (code "broken")"""
    A = dict(A or {})
    fn, style = A["fn"], A["style"]
    keepn = bool(A.get("keep_name")) or fn in keep_names()
    src = _source(A)
    if keepn:
        w = fn
    elif not w:
        w = wrapper_name(id, fn, style, taken)
    if w and isinstance(taken, set):
        taken.add(w)
    lab = _label(label) or _label(A.get("name")) or human(fn, style)
    doc = _flat(inspect.getdoc(src) if src else "") or _flat(A.get("doc")) or _flat(A.get("desc")) or lab
    line, hand = None, []
    if w:
        pics = set() if keepn else _pictures(A, src)
        line, gone = _planner_line(style_entry, fn, w, pics)
        hand = [] if keepn else hand_only(A, src, gone, pics)
        if hand:                                              # hand plans only: never in the planner text (DESIGN 5.5 + AB-RT-1)
            line = ""
        else:
            if line and not re.search(r"[A-Za-z]", _prose(line)):        # a bare JSON line: say what it is
                d = _first_sentence(A.get("desc") or doc).replace("{", "(").replace("}", ")")
                line = line + (" " + _double(_no_forbidden(_scrub(d, fn, w))) if d else "")
            line = line or synth_line(A, w)
            if when is not None:                             # (RI 2b: a composed pick - the animation's own line, never the
                wn = _double(_no_forbidden(_scrub(re.sub(r"[{}]", "", str(when)), fn, w))) if when else ""   # source planner's
                line = synth_line(A, w) + (f" - {wn}" if wn else "")   #  prose (it can name another niche), + its "when" clause
    frm = A.get("from")
    frm = [frm] if isinstance(frm, str) else list(frm or [])
    lay = A.get("layout") if A.get("layout") in ("over", "full") else _layout(src, fn)
    out = {"key": A.get("key") or f"{style}:{fn}", "fn": fn, "style": style,
           "style_name": A.get("style_name") or (style_entry or {}).get("name") or style,
           "mod": A.get("mod") or _mod_of(src, fn), "bundle": list(A.get("bundle") or _bundle(style, style_entry, src)),
           "inline": A.get("inline") or _inline(style, style_entry, src), "w": w, "label": lab, "keep": bool(keep),
           "keep_name": keepn, "layout": lay, "kind": A.get("kind") or _kind(src),
           "from": "video" if "video" in frm else "style" if "style" in frm else "catalog",
           "sample": sample_args(A, src), "line": line, "doc": doc, "sig": [] if keepn else (sig_of(src) if src else _sig_params(A))}
    if hand:
        out["hand"] = hand                                    # (optional key: the pictures a hand plan must give as real files)
    if when is not None:
        out["when"] = str(when)                               # (a composed pick: an Edit makes the same line again)
    return out


# ------------------------------------------------------------------------------------------------ 5.5 INFO
def _entries(style_entries):
    if isinstance(style_entries, dict):
        return {k: v for k, v in style_entries.items() if isinstance(v, dict)}
    return {e["id"]: e for e in style_entries or [] if isinstance(e, dict) and e.get("id")}


def _hex(v):
    return v.upper() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) else None


def _theme_of(entry, sid):
    tid = (entry or {}).get("theme") or sid
    try:
        th = _M().THEMES.get(tid) if tid else None
    except Exception:                                        # noqa: BLE001
        th = None
    return th if hasattr(th, "get") else {}


def _clean_text(s, n):
    """one line of member text: printable, spaces collapsed, no braces / backslashes, at most n chars"""
    s = "".join(c for c in str(s or "") if c.isprintable())
    return re.sub(r"[{}\\]", "", " ".join(s.split()))[:n].strip()


def _clean_name(name):
    return _clean_text(name, 40)


def _join(names, more="styles"):
    """"A", "A and B", "A, B, C and D", "A, B, C and 3 more styles" (never "1 more")"""
    names = [str(n) for n in dict.fromkeys(names) if n]
    if not names:
        return "the catalog"
    if len(names) > 4:
        return f"{', '.join(names[:3])} and {len(names) - 3} more {more}"
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _title(name, n, sources, composed=False):
    if composed:                                         # (RI 2b: a composed style names no source style - a reaped one is named
        return (f"STYLE: {_clean_name(name).upper() or 'MY STYLE'} (built by Rona Studio from your niche: {n} animation"   # after a
                f"{'' if n == 1 else 's'} from the catalog and your own styles - each keeps its own design, in this style's "  # channel)
                f"colours)")
    return (f"STYLE: {_clean_name(name).upper() or 'MY STYLE'} (made with the Animation Builder: {n} animation{'' if n == 1 else 's'} "
            f"from {_join(sources)} - each keeps its own design, in this style's colours)")


def _lenstr(v):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", str(v or ""))
    return f"{m.group(1)}-{m.group(2)}" if m and 0 < float(m.group(1)) <= float(m.group(2)) else None


def _header(name, n, sources, shot_len, gap, plan, composed=False, lines=()):
    cuts = ", hard cuts" if (plan or {}).get("cuts_only", True) else ""
    mix = (plan or {}).get("cut_mix")                      # (RI 2b: only a composed style's plan has it - its measured dissolves)
    if isinstance(mix, dict):
        try:
            d = float(mix.get("dissolve") or 0) / max(1e-9, float(mix.get("dissolve") or 0) + float(mix.get("cut") or 0))
        except (TypeError, ValueError):
            d = 0.0
        if d > 0:
            cuts = f", hard cuts with about {int(round(d * 100))} % dissolves"
    rows = [_title(name, n, sources, composed),
            f"- Footage first: real footage or a real photo of exactly what each line names; shots {shot_len} s{cuts}.",
            f"- About one animation every {gap} s, only where the line says the thing it shows (a number, a place, a person, a date, a "
            f"quote, a comparison); never two on one shot, never the same one twice in a row; the footage breathes between them."]
    rows += [f"- {str(x).strip()}" for x in list(lines or ())[:4] if isinstance(x, str) and str(x).strip()]   # (RI 2b: the niche's
    return [_no_forbidden(_scrub(re.sub(r"[{}]", "", r))) for r in rows]          #  measured lines, a composed style only)


def info(name, niche, picks, style_entries, pace="auto", density="auto", look=None, measured=None, composed=False):
    """INFO of a builder style (DESIGN 5.2 / 5.5): the look source's (else the dominant source's) VISUAL plan keys, the rhythm, the
    niche (the member's, else the dominant source's), tagline / description / the planner header, caption templates, the dominant
    source's background + hl_h (+ "accent": its THEME accent - the "original" preset's main colour; "gap_s"; "dominant")"""
    ents = _entries(style_entries)
    live = [p for p in picks or [] if isinstance(p, dict)]
    order, cnt = [], {}
    for p in live:
        s = p.get("style")
        if s not in cnt:
            order.append(s)
        cnt[s] = cnt.get(s, 0) + 1
    ranked = sorted(order, key=lambda s: -cnt[s])            # stable: a tie keeps the pick order
    dom = next((s for s in ranked if s in ents), ranked[0] if ranked else None)
    de = ents.get(dom) or {}
    pe = (ents.get(look) if look else None) or de
    plan = {k: v for k, v in (pe.get("plan") or {}).items() if k in VISUAL}
    me = measured if composed and isinstance(measured, dict) else {}   # (RI 2b: a composed style's measured rhythm wins)
    plan.update({k: v for k, v in (me.get("plan") or {}).items() if k in COMPOSED_PLAN})
    shot = (_lenstr(me.get("shot_len")) if pace in (None, "", "auto") else None) or PACE.get(pace) or _lenstr(de.get("shot_len")) \
        or "3-6"                                                 # (the page's Rhythm choice wins over the measured one)
    gap = (int(me["gap_s"]) if density in (None, "", "auto") and isinstance(me.get("gap_s"), (int, float)) and 4 <= me["gap_s"] <= 60
           else None) or DENSITY.get(density) or GAP_AUTO
    th = _theme_of(de, dom)
    sources = [p.get("style_name") or p.get("style") for p in live]
    labels = [p.get("label") for p in live if p.get("label")]
    n = len(live)
    caps = [p["w"] for p in live if p.get("w") and p.get("fn") in ((ents.get(p.get("style")) or {}).get("caption_templates") or ())]
    hl = th.get("hl_h")
    return {"niche": _clean_text(niche, 80) or _clean_text(de.get("niche"), 80),
            "shot_len": shot, "gap_s": gap, "plan": plan,
            "tagline": re.sub(r"[{}]", "", (f"Built by Rona Studio from your niche: {n} animation{'' if n == 1 else 's'}" if composed else
                                            f"My own mix: {n} animation{'' if n == 1 else 's'} from {_join(sources)}"))[:160],
            "description": re.sub(r"[{}]", "", (f"Built by Rona Studio from your niche and your script: {_join(labels, 'animations')}"
                                                f" - each keeps its own design, in this style's colours." if composed else
                                                f"Made with the Animation Builder: {_join(labels, 'animations')} - each keeps its own "
                                                f"design, in this style's colours.")),
            "header": _header(name, n, sources, shot, gap, plan, composed, me.get("lines") or ()), "caption_templates": caps,
            "background": _hex(th.get("background")) or "#0A0A0A", "hl_h": hl if isinstance(hl, str) and hl else "100%",
            "accent": _hex(th.get("accent")) or "#F5A524", "dominant": dom}


def rename_info(info_, name):
    """INFO with the planner header's style name changed (Rename: id + wrapper names stay)"""
    out = json.loads(json.dumps(info_ or {}))
    h = list(out.get("header") or [])
    if h and isinstance(h[0], str) and h[0].startswith("STYLE: "):
        i = h[0].rfind(" (made with the Animation Builder")
        i = i if i > 0 else h[0].rfind(" (built by Rona Studio")      # (RI 2b: a composed style's header)
        if i > 0:
            h[0] = "STYLE: " + (_clean_name(name).upper() or "MY STYLE") + h[0][i:]
    out["header"] = h
    return out


def planner_text(info_, picks):
    """the planner text animbuilder_rt.style() makes from INFO + the picks' lines (for checks and BUILDER.md): the header, then
    the "over" lines and the "full" lines under their two bullets, each line indented (an empty group is left out)"""
    use = [p for p in picks or [] if isinstance(p, dict) and p.get("line") and not p.get("hand") and not MREF.search(str(p["line"]))]
    over = [p["line"] for p in use if p.get("layout") != "full"]   # (a hand pick / a line that still asks for "media:<id>": never -
    full = [p["line"] for p in use if p.get("layout") == "full"]   # animbuilder_rt.style leaves them out the same way)
    rows = list((info_ or {}).get("header") or [])
    if over:
        rows += [OVER_HEAD] + ["  " + x for x in over]
    if full:
        rows += [FULL_HEAD] + ["  " + x for x in full]
    return "\n".join(rows) + "\n"


# ------------------------------------------------------------------------------------------------ 5.6 SHOW, devices.json, BUILDER.md
def show(picks, n=SHOW_MAX):
    """the reel's wrappers: the first n picks, every kind once before a kind twice, in the picks' order"""
    live = [p for p in picks or [] if isinstance(p, dict) and p.get("w")]
    chosen, kinds = [], set()
    for p in live:
        if len(chosen) < n and p.get("kind") not in kinds:
            chosen.append(id(p))
            kinds.add(p.get("kind"))
    for p in live:
        if len(chosen) < n and id(p) not in chosen:
            chosen.append(id(p))
    return [p["w"] for p in live if id(p) in chosen]


def devices(slots, picks, counts=None, minutes=None):
    """research/devices.json from the reel's slots ([{w | template | key, t0, ...}]): names for the graphics quota's labels; a
    composed style (RI 2b) adds each pick's "count" (THIS script's expected count of its kind) and the video's "minutes" -
    plan_agents.measured reads them (the quota's source "measured")"""
    by_w = {p.get("w"): p for p in picks or [] if isinstance(p, dict)}
    by_k = {p.get("key"): p for p in picks or [] if isinstance(p, dict)}
    out = []
    for s in slots or []:
        if not isinstance(s, dict):
            continue
        p = by_w.get(s.get("w") or s.get("template")) or by_k.get(s.get("key"))
        if p and p.get("w"):
            out.append({"name": p.get("label") or p["w"], "template": p["w"], "ours": round(float(s.get("t0") or 0) + 0.6, 2), "dur": 0.6,
                        **({"count": int(counts[p.get("key")])} if isinstance(counts, dict) and isinstance(counts.get(p.get("key")), int)
                           else {})})
    if isinstance(counts, dict):                                 # (RI 2b: the reel shows 12 picks at most - every other composed
        have = {d["template"] for d in out}                      #  pick gets a count-only row, the quota's measured count)
        for p in picks or []:
            if isinstance(p, dict) and p.get("w") and p["w"] not in have and isinstance(counts.get(p.get("key")), int):
                out.append({"name": p.get("label") or p["w"], "template": p["w"], "count": int(counts[p["key"]])})
                have.add(p["w"])
    return {"devices": out, **({"minutes": round(float(minutes), 2)} if isinstance(minutes, (int, float)) else {})}


def _md(s):
    return str(s if s is not None else "").replace("|", "/").replace("\n", " ")


def builder_md(id, name, recipe):
    """research/BUILDER.md: what the style is made of, for Claude"""
    r = recipe or {}
    picks, retired = r.get("picks") or [], r.get("retired") or []
    c = r.get("colors") or {}
    inf = r.get("info") or {}
    out = [f"# {_clean_name(name) or id} - made with the Animation Builder ({id})", "",
           f"Version {r.get('version') or 1}, saved {time.strftime('%Y-%m-%d %H:%M', time.localtime(r.get('edited') or r.get('made') or time.time()))}. "
           f"theme.py is GENERATED from request.json \"anim_builder\" (studio/animtext.py) - never edit it by hand.", "",
           f"## Animations ({len(picks)})", "",
           "| # | animation | wrapper | source (style / function) | layout | kind | from | colours |",
           "|---|---|---|---|---|---|---|---|"]
    for i, p in enumerate(picks, 1):
        out.append(f"| {i} | {_md(p.get('label'))} | {_md(p.get('w'))} | {_md(p.get('style_name'))} / {_md(p.get('fn'))} | {_md(p.get('layout'))} "
                   f"| {_md(p.get('kind'))} | {_md(p.get('from'))} | {'its own' if p.get('keep') else 'this style' + chr(39) + 's'}"
                   f"{' (CSS only: own name)' if p.get('keep_name') else ''} |")
    hand = [p for p in picks if isinstance(p, dict) and p.get("hand")]
    if hand:
        out += ["", "## Hand plans only (they need pictures no planner can give - never in the planner text)", "",
                "The automatic planners never use these. In a hand-made plan give each named parameter a REAL picture / clip file "
                "(a path under projects/<slug>/ or library/), never \"media:<shot id>\" and never a placeholder: hf_build resolves "
                "\"media:<id>\" before the template runs, and a shot that found no footage would stop the whole render.", ""]
        out += [f"- {_md(p.get('w'))} = {_md(p.get('style_name'))} / {_md(p.get('fn'))} ({_md(p.get('label'))}): needs "
                f"{', '.join(_md(x) for x in p['hand'])}" for p in hand]
    if retired:
        out += ["", "## Retired (an Edit removed them: still drawn for videos planned before, never planned again)", ""]
        out += [f"- {_md(p.get('w'))} = {_md(p.get('style_name'))} / {_md(p.get('fn'))} ({_md(p.get('label'))})" for p in retired]
    col = lambda k: c.get(k) or "its own"                    # noqa: E731
    out += ["", "## Colours", "",
            f"Preset {c.get('preset') or 'custom'}: main {col('accent')}, second {col('accent2')}, text / light parts {col('light')}, "
            f"cards / dark parts {col('dark')} (\"its own\" = each animation keeps that colour of its source).", "",
            "## Look, fonts, rhythm", "",
            f"- Footage look: {r.get('look') or 'none (natural footage)'}",
            f"- Fonts: {'GTA 6' if r.get('fonts') == 'gta6' else 'each animation' + chr(39) + 's own'}",
            f"- Shots {r.get('shot_len') or inf.get('shot_len') or '?'} s (pace {r.get('pace') or 'auto'}), about one animation every "
            f"{r.get('gap_s') or inf.get('gap_s') or GAP_AUTO} s (density {r.get('density') or 'auto'})",
            f"- Niche: {r.get('niche') or inf.get('niche') or '-'}",
            f"- Scoped CSS: {'yes' if r.get('scope', True) else 'no (the plain join - kill switch)'}", "",
            "## How to edit", "",
            f"- python -m studio.animbuilder edit {id} --add <key>... | --drop <key>... | --name \"...\" | --preset <id> | --accent #RRGGBB ...",
            f"- python -m studio.animbuilder show {id} | check {id} | refresh {id} | reel {id} | rename {id} \"<name>\" | delete {id}",
            "- In the studio: Animation Builder tab -> Your Animation Builder styles -> Edit.",
            "- After an update that changed styles: python -m studio.animbuilder refresh --all (planner lines follow the templates).", ""]
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------ the recipe
def frozen(recipe):
    """{key: wrapper name} of a saved recipe's picks AND retired picks (an Edit keeps them; a re-added retired pick gets its old
    wrapper back)"""
    out = {}
    for p in list((recipe or {}).get("retired") or []) + list((recipe or {}).get("picks") or []):
        if isinstance(p, dict) and p.get("key") and p.get("w"):
            out[p["key"]] = p["w"]
    return out


def retire(recipe, keep_keys):
    """the RETIRED list after an Edit that keeps `keep_keys`: earlier retired picks + the picks it drops (a re-added one leaves it)"""
    keep_keys = set(keep_keys or ())
    out, seen = [], set()
    for p in list((recipe or {}).get("retired") or []) + list((recipe or {}).get("picks") or []):
        if isinstance(p, dict) and p.get("w") and p.get("key") not in keep_keys and p["w"] not in seen:
            out.append(p)
            seen.add(p["w"])
    return out


def recipe_of(name, picks, info_, colors, fonts="keep", look=None, pace="auto", density="auto", scope=True, retired=(), old=None,
              composed=False, measured=None):
    """the request.json "anim_builder" record (DESIGN 1.5 + "name" + "info"); old = the recipe it replaces (Edit: version + 1)"""
    now = int(time.time())
    old = old or {}
    return {"v": 1, "version": int(old.get("version") or 0) + 1, "made": old.get("made") or now, "edited": now,
            "name": _clean_name(name), "picks": list(picks or []), "retired": list(retired or []), "colors": dict(colors or {}),
            "fonts": fonts or "keep", "look": look, "pace": pace or "auto", "density": density or "auto", "scope": bool(scope),
            "niche": (info_ or {}).get("niche", ""), "shot_len": (info_ or {}).get("shot_len"), "gap_s": (info_ or {}).get("gap_s"),
            "info": info_ or {}, **({"composed": True, "measured": dict(measured or {})} if composed else {})}


# ------------------------------------------------------------------------------------------------ 5.2 theme.py
_DEFUSE = (("getattr", "get\\x61ttr"), ("__module__", "__m\\x6fdule__"), ("sys.", "sy\\x73."), ("exec(", "ex\\x65c("),
           ("eval(", "ev\\x61l("))
_DOC_DEFUSE = (("getattr", "get attr"), ("__module__", "module"), ("sys.", "sys "), ("exec(", "exec ("), ("eval(", "eval ("))


def _lit(v):
    """a recipe value as a Python literal (pprint, width 130, keys in their order); the add-on scan's words never appear as such
    in it (written as escapes: the value stays the same)"""
    s = pprint.pformat(v, width=130, sort_dicts=False)
    for a, b in _DEFUSE:
        s = s.replace(a, b)
    return s


def _str_lit(s):
    """a str literal with double quotes (json.dumps: a valid Python literal with the same value)"""
    t = json.dumps(str(s), ensure_ascii=False)
    for a, b in _DEFUSE:
        t = t.replace(a, b)
    return t


def _doc_safe(s, n=140):
    s = "".join(c for c in str(s or "") if c.isprintable())
    s = " ".join(s.replace("\\", "/").replace('"', "'").split())
    for a, b in _DOC_DEFUSE:
        s = s.replace(a, b)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " ..."


def _min_info(r, name, picks):
    """INFO for a recipe saved without one (never fails: niche / rhythm from the recipe)"""
    shot, gap = _lenstr(r.get("shot_len")) or "3-6", r.get("gap_s") if isinstance(r.get("gap_s"), int) else GAP_AUTO
    src = [p.get("style_name") or p.get("style") for p in picks]
    return {"niche": str(r.get("niche") or "")[:80], "shot_len": shot, "gap_s": gap, "plan": {},
            "tagline": re.sub(r"[{}]", "", f"My own mix: {len(picks)} animation{'' if len(picks) == 1 else 's'} from {_join(src)}"),
            "description": "Made with the Animation Builder - each animation keeps its own design, in this style's colours.",
            "header": _header(name, len(picks), src, shot, gap, {}), "caption_templates": [], "background": "#0A0A0A", "hl_h": "100%"}


def _module_doc(sid, name, picks, retired):
    rows = [f"{_doc_safe(name, 60)} - an Animation Builder style (user_styles/{sid}/theme.py, stays on this computer).",
            "GENERATED by studio.animbuilder from request.json 'anim_builder' - never edit by hand: the Animation Builder tab (Edit) or",
            f"python -m studio.animbuilder edit {sid} ... rewrites it. Each animation is its source's own template, built from the source",
            "when this file loads, in its own design (its style's CSS, scoped to it) and this style's colours; one whose source is no longer on",
            "this PC skips quietly (the shot keeps its footage)."]
    for p, gone in [(p, False) for p in picks] + [(p, True) for p in retired]:
        if not isinstance(p, dict) or not p.get("w"):
            continue
        what = _doc_safe(_first_sentence(p.get("doc") or p.get("label") or p.get("fn"), 110), 120)
        own = _doc_safe(p.get("style_name") or p.get("style"), 40)
        why = (" - retired: drawn for videos planned before, never planned again" if gone else
               " - its own name: the planner's list logic knows it" if p.get("keep_name") else "")
        rows.append(f"{p['w']}  {what} ({own}{why})")
    return '"""' + "\n".join(rows) + '\n"""'


def theme_text(id, recipe, draft=False):
    """user_styles/<id>/theme.py (DESIGN 5.2): the recipe's data as literals + the 4 runtime calls - the same text for the draft
    (theme.next.py, the Save check) except ID = "<id>__next" (the registry key; the wrapper names do not change)"""
    if not ID_RX.fullmatch(str(id or "")):
        raise ValueError(f"not an Animation Builder style id: {id!r}")
    r = recipe or {}
    picks = [p for p in r.get("picks") or [] if isinstance(p, dict)]
    retired = [p for p in r.get("retired") or [] if isinstance(p, dict)]
    name = _clean_name(r.get("name")) or id
    colors = r.get("colors") or {"preset": "original", "accent": None, "accent2": None, "light": None, "dark": None}
    inf = r.get("info") or _min_info(r, name, picks)
    shw = list(r.get("show") or show(picks))
    scope = r.get("scope", True)
    rid = f"{id}__next" if draft else id
    return "\n".join([
        _module_doc(id, name, picks, retired),
        f"ID = {_str_lit(rid)}",
        f"NAME = {_str_lit(name)}",
        f"COLORS = {_lit(colors)}",
        f"FONTS = {_lit(r.get('fonts') or 'keep')}           # 'keep' | 'gta6' (C1)",
        f"LOOK = {_lit(r.get('look'))}              # the style whose footage grade / page rules are kept (C2); None = natural footage",
        f"SCOPE = {_lit(bool(scope))}             # False = the plain fixed-order join (kill switch, DESIGN 8.1)",
        "# frozen at Save from the dominant source (STYLE info + the planner's header)",
        f"INFO = {_lit(inf)}",
        "# the picks (DESIGN 1.5): each one's source, wrapper name, planner line, sample and fallback signature",
        f"PICKS = {_lit(picks)}",
        "# wrappers an Edit removed: still drawn for videos planned before, never planned again",
        f"RETIRED = {_lit(retired)}",
        "# the reel's animations (<= 12, kinds varied)",
        f"SHOW = {_lit(shw)}",
        "",
        "",
        "def _rt():",
        "    from studio import animbuilder_rt as RT",
        "    return RT",
        "",
        "",
        "THEME = _rt().theme(ID, PICKS + RETIRED, COLORS, LOOK, FONTS, SCOPE)  # accent / background / hl_h now, css / faces on first use",
        "TEMPLATES = _rt().templates(ID, PICKS + RETIRED)                      # one wrapper per wrapped pick, built from the CURRENT source",
        "STYLE = _rt().style(ID, NAME, INFO, PICKS)                            # planner text from the picks whose source resolves",
        "",
        "",
        "def sample(hf, only=None):",
        '    """every animation once on the sample footage -> (ctx, total, slots): the Save check and the live preview"""',
        "    return _rt().sample(hf, ID, only)",
        "",
        "",
        "def demo(hf):",
        f'    """the preview reel: python -m app.reaper preview {id} (the SHOW animations once each)"""',
        "    _rt().demo(hf, ID, SHOW)",
        ""])
