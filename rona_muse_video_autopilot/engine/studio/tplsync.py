# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Templates on their word (2026-11-07). A shot's template - a style's motion graphic: a counter, a stat panel, a country map, a data
tag, a label, a quote - goes on screen ON the word it shows (its number, its country, its name) instead of on the shot's first frame.
A catalog style's shots run 5-9 s and every template started with its shot, so a figure could pop up seconds before (or after) the
narrator says it (a member's Deep Dive video: "5 seconds of delay between the audio and the text on screen").

  start(shot, words, footage=None) -> (t0, why): when the template starts - the shot's start (on the cut, why "") or LEAD before the
      first word in the shot that says what it shows (why "on '<word>' at 12.34 s"). footage = has_footage(shot, its sources.json
      row); None = only the shot's kind tells (a plan card has none).
  place(shot, words, footage=None) -> (t0, why, miss): start() + why the plan's own "at_word" did not put it on its word (not said in
      the shot, said right after the cut - 0.3-1.05 s in -, a shot under 3 s, "on_cut", no footage under it, a word late in the shot)
      - "" when it did or it has none. hf_build prints it (for a template that takes at_word itself - GTA's like click - only "not
      said": it finds its word).
  cut_note(shot, words, footage=None) -> the build log's line for a template with no "at_word" that stays on the cut of a shot of
      NOTE_LEN s or more because nothing it shows is said there ("" otherwise) - hf_build prints it (2026-11-15), never for the
      style's own footage shot (its base footage template: on the cut, no "at_word" - 2026-11-16).
  word_at(shot, words) -> (start s, the word) the template goes on over footage of its own (its at_word, else what it shows), None
      when it has none or stays on the cut whatever is said - the graphics merge starts a CARD shot just before it (2026-11-15).
  has_footage(shot, entry) -> bool: the shot shows a picture of its own under its template - hf_build draws its file (entry = its
      sources.json row). False: a plan card, a shot whose search found nothing, a hand plan's template backdrop (a still).
  carry_footage(els, n0, file, cs) -> n: hf_build - every clip of the shot's OWN footage the template drew from els[n0:] (a blurred
      background, a card's video) starts on the frame the shot shows at that moment, so the picture carries on under the template
      (a template that starts later would otherwise jump back to the clip's first frame).

On the cut, always: a template that IS the shot (a chapter / title / intro / outro / end card, an item / rank / list entry card, a
teaser, a stage, a tracker, a list deck, a radar, a recreation, the wanted HUD - ON_CUT), "on_cut": true, a template on a shot with
no footage of its own (a plan card, a "nothing found" shot, a hand plan's template backdrop: the template IS its picture, its at_word
too - 2026-11-10: a member style's full-screen graphics on its cards waited for their word, so the bare card stage showed for up to
5 s), a shot too short to move it, a word in its first MIN_SHIFT s, a number it
shows that is not said in the shot (then nothing else moves it), RONA_TPL_ON_CUT=1 (the old timing, for comparisons). "at_word":
"<word>" pins it to that word (the first one from the shot's start) - an ON_CUT name too (2026-11-10: a member style's
"<id>_deck_plan" or a "frank_rankings_..." style's templates matched the name list and their plan's word was ignored; "on_cut", the
3 s and MIN_SHIFT rules still hold). A word late in the shot: as late as MIN_HOLD on screen allows.
Numbers under 10 never anchor ("one", "two" are everywhere); a year (1000-2100) only on the same year.
A list template's items name it too (2026-11-15, bug mwdmfoyt: a member's stack TETE / THORAX / ABDOMEN / PATTES came on the cut,
3.9 s before 'tete' - its words were in a "lines" list, never read): lines / items / words / rows / points / pills (a [label, value]
row's or an [x, y, "label"] pin's text, a dict item's text / label) - it goes on its first spoken item, or on its heading (title /
term / head / header, HEAD_KEYS) when that is said first (2026-11-15 review: the items silenced the heading - a TOP SPEED chart or a
BYPASS RATIO definition came on seconds after the narrator said it); a heading still only when no other text names it. A template
with no at_word that stays on the cut of a shot of NOTE_LEN s or more because nothing it
shows is said there gets a build-log line (cut_note) - 22 of that member's 30 templates stayed on the cut and nothing said why.
A card shot keeps its template on the cut here (never a bare stage); the graphics merge starts a card whose word comes late just
before that word instead, when the shot before has footage to run on (studio/plan_agents.py, word_at) - and the render's slice
does it again from the final footage (studio/slice.py: graphics-merge runs while the footage downloads), and so does the sound
brief made before the render (studio/sounddesign.py, 2026-11-15 review: its moments are the render's).
  fills_times(params, fn) / times_key(params, tp, fn) / line_times(tp, words, t0, dur, key) (2026-11-15, the same bug: the
      stack's lines came in at the template's own pace from its start): a template that takes `times` and a list (LIST_KEYS), drawn
      for it (takes_times: one the tool ships, or fn.line_times = True - a member's own `times` is passed as the plan writes it),
      gets its `times` from hf_build only (a plan's is dropped): one start per line - LEAD s before the word that line shows (an
      item's own "at_word", else its words - one no other line has first -, else its number; the first said after the line before's
      and the words said with it: WHITE HOLE never on the "hole" of "black hole", 2026-11-15 review), never before the template
      itself; a line whose word is not said while it is on screen: no times (the template keeps its own pace, as the list overlay
      does) and the build log names it. GTA's tags / road (`times` = seconds after their start), the Atlas's x N multiplier and
      karaoke's word times take no such list: never touched.
  list_hint(fn) -> '' or how a member's own list template follows its words (2026-11-15 review): take times=None, start line k at
      times[k] (the video's clock; its own pace when None), set fn.line_times = True - hf_build's build log says it when such a list
      is said line by line but shows at its own pace.
  late(fn, tp, params, words, t0, dur, reach) / items_at(fn, tp, t0) (2026-11-23, bug mwq3d8sq: a War Tech map ended on 'Bahrain'
      while JORDAN / QATAR / KUWAIT / UAE / OMAN were said over the next shot - its pins' "at" came after its shot's end, drawn after
      the map was gone, and a FOUR JOBS list box stayed empty; nothing said so): the items a template lands with less than SEEN s
      left on screen - the ones it times itself with the plan's own seconds (fn.items_at: wt_map's pins, a style pack's [(text, at)]
      lines) and a list's lines on their words said after its end, up to `reach` (as far as a hold could keep it on). hf_build
      holds it over the next plain shot(s) until its last item has been seen (gtakit.hold_until - never over a card, another
      template, into another part; at most REACH s past its end) and names an item that still never shows (it lands in its last
      GONE s or after) in a WARNING; the list overlay's box stays on to its last item the same way, inside its shot.
The video's own language (studio/vlang.py; lang=None: read from the words): its common words never anchor a template either - the
French "plus" / "tout" did (shots 77 and 109 of that video) -, and a word matches without its elision or accents ("l'abdomen" =
ABDOMEN, "tête" = TETE).
A STYLE's own timing (2026-11-14, plan "lands" - studio/stylekeys.py; place(..., lands=plan.get("lands"))): "word" = on its word, an
ON_CUT name too (a reaped channel's titles land on their word mid-shot); "cut" = on the cut (a number too); <s> = that long after the
cut (a shot with footage of its own; a shot too short for it: on the cut). "at_word" / "on_cut" / no footage still win; a template
the style names nothing for keeps the rules above. The planners give every template an at_word now: the plan's checks leave it out
of a template the style lands on the cut / after a delay, and of one the tool ships whose name says it IS the shot (an item card, a
teaser ...) - studio/plan_gemini.py _timing_off (2026-11-15 review); a hand edit's at_word stays. Every planner prompt now shows
the style's own timing (its STYLE TIMING line, studio/plan_agents.py timing_note), and the checks also leave the at_word out of the
style's own footage shot (its base footage template: on the cut) - 2026-11-15 review, part 2.
Who follows it: studio/hf_build.py (the render), studio/sounddesign.py (the brief's moment for the template's sound), the Premiere /
CapCut exports (they read the built page). python tools/tplsync_selftest.py tests it (tools/template_word_selftest.py: at_word;
tools/hikka_empty_selftest.py: a shot with no footage of its own; tools/style_keys_selftest.py: lands)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, os, re, unicodedata
from studio import stylekeys as SK
from studio import vlang as VL

LEAD = 0.25        # the template starts this long before its word: its entrance (0.1-0.5 s in every theme) lands on the word
MIN_SHIFT = 0.8    # a word closer than this to the shot's start: the template stays on the cut
MIN_HOLD = 2.2     # it stays on screen at least this long: a word late in the shot -> as late as that allows
ON_CUT = re.compile(r"chapter|title|intro|opener|outro|end_?card|teaser|item_card|rank|entry|stage|cover|cold_?open|transition|"
                    r"whip|smash|wipe|\bdip\b|credit|logo|tracker|progress|section|eras|shelf|countdown_list|list_panel|carousel|pip|"
                    r"deck|radar|recreate|gta_guide_wanted", re.I)   # (2026-11-08: the list deck and the radar ARE the shot, a
#                     recreation's chips are on from its first frame, the wanted HUD comes in on the cut - their steps land on their words
#                     inside them; a "state": "search" must not start the HUD on the word "search")
HONEST = re.compile(r"\brecreation\s*[·•|:,/\-–—]*\s*not\s+real\s+gameplay\b|\bnot\s+real\s+gameplay\b|^\W*recreation\W*$", re.I)
#   the honesty chip's text ("RECREATION · NOT REAL GAMEPLAY", or the bare chip word): a label a template always shows, never the
#   word it starts on - only that phrase is taken out (2026-11-08: any text with "recreation" in it lost all its words - an NTSB
#   "recreation of the final approach" note no longer started on "NTSB")
NUM_KEYS = ("value", "number", "count", "pct", "percent", "end_year", "year", "amount", "price", "total", "to", "figure", "num")
NAME_KEYS = ("country", "region", "city", "place", "location", "state", "name", "label", "text", "caption", "headline", "subject",
             "who", "word", "brand", "kicker", "quote", "left", "right", "title", "term", "head", "header", "tag", "unit")
HEAD_KEYS = ("title", "term", "head", "header")   # a template's heading (a list's title, a definition's term): read only when no
#                                                   other text names it; a list's items never silence it (_name_toks, 2026-11-15 review)
LIST_KEYS = ("lines", "items", "words", "rows", "points", "pills")   # a list template's items name it too (2026-11-15) - its heading
#                                                                       as well: whichever is said first; their numbers never anchor
NOTE_LEN = 4.0     # a template with no at_word that stays on the cut of a shot this long or longer: the build log says why (cut_note)
SEEN = 1.0         # an item a template shows by itself (a map's pin, a list's line) needs this long on screen once it lands: one with
#                    less holds its template over the next plain shot(s) - late() + gtakit.hold_until (2026-11-23, bug mwq3d8sq)
GONE = 0.3         # an item that lands in its template's last GONE s (its exit fade) or after it is never seen: the build log's WARNING
REACH = 8.0        # an item is held for at most this long after its template's own end (a map's last names said over the next shot);
#                    a later one is the plan's own mistake - named in the WARNING, never held for
STOP = set("""the a an and or of to in on at for with from by is are was were be been being this that these those it its into over under
than then just only also more most very what when where which who whom whose why how all any each every some such their there here they
them your our his her has have had not no yes but so as if about after before since until while even still again ever never always once
like much many most other another same such both either neither one ones first last next new old big small good great real true says
said says year years time times today world million billion thousand hundred percent per cent""".split())
SCALE = {"k": 1e3, "thousand": 1e3, "thousands": 1e3, "m": 1e6, "mn": 1e6, "mil": 1e6, "million": 1e6, "millions": 1e6, "b": 1e9,
         "bn": 1e9, "billion": 1e9, "billions": 1e9, "t": 1e12, "tn": 1e12, "trillion": 1e12, "trillions": 1e12}
_UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                     "sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
_MULT = {"hundred": 100, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}
_NUM_RX = re.compile(r"(?<![A-Za-z\d.])(\d[\d,]*(?:\.\d+)?)\s*(k|m|mn|bn|b|t|tn|thousand|million|billion|trillion)?(?![A-Za-z])", re.I)


def _clean(w):
    return str(w).lower().replace("’", "'").strip(".,!?;:\"'()[]{}“”")


def _word_nums(words, i):
    """the numbers words[i] STARTS: digits as the transcript writes them ("$2.5", "45%", "1,200", "2.5bn") with a scale word after
    them ("2.5 billion" = 2.5 and 2.5e9), or a spelled-out number ("two hundred and fifty thousand" = 250000) -> a set"""
    tok = _clean(words[i]["w"])
    nxt = _clean(words[i + 1]["w"]) if i + 1 < len(words) else ""
    out = set()
    m = re.fullmatch(r"[$€£]?(\d[\d,]*(?:\.\d+)?)(k|m|mn|bn|b|t|tn)?%?", tok)
    if m:
        try:
            n = float(m.group(1).replace(",", ""))
        except ValueError:
            return out
        out.add(n)
        sc = SCALE.get((m.group(2) or "").lower()) or SCALE.get(nxt)
        if sc:
            out.add(n * sc)
        return out
    if tok.split("-")[0] in _UNITS or tok.split("-")[0] in _TENS:   # spelled out ("forty-five"): read on while the words are numbers
        total, cur, j = 0.0, 0.0, i
        while j < len(words):
            t = _clean(words[j]["w"]).replace("-", " ")
            parts = t.split()
            if not parts or not all(p in _UNITS or p in _TENS or p in _MULT or p == "and" for p in parts):
                break
            for p in parts:
                if p in _UNITS:
                    cur += _UNITS[p]
                elif p in _TENS:
                    cur += _TENS[p]
                elif p == "hundred":
                    cur = (cur or 1) * 100
                elif p in _MULT:
                    total += (cur or 1) * _MULT[p]; cur = 0.0
            j += 1
        out.add(total + cur)
    return out


def _tpl_nums(tp):
    """the numbers a template SHOWS (its value / count / pct ... and the numbers inside its text) with the K / M / B its unit or
    suffix gives them -> a set (numbers under 10 left out: they never anchor)"""
    vals = []
    for k in NUM_KEYS:
        v = tp.get(k)
        if isinstance(v, bool) or v is None:
            continue
        vals.append(v)
    for k in NAME_KEYS:
        v = tp.get(k)
        vals += [x for x in (v if isinstance(v, (list, tuple)) else [v]) if isinstance(x, str) and re.search(r"\d", x)]
        vals += [x for x in (v if isinstance(v, (list, tuple)) else []) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    unit_sc = None
    for k in ("unit", "suffix", "label", "caption"):
        w = re.sub(r"[^a-z]", "", (str(tp.get(k) or "").strip().split() or [""])[0].lower())
        if w in SCALE and w not in ("m", "t"):              # "M" may be metres, "T" tonnes: only the spelled-out ones scale
            unit_sc = SCALE[w]
            break
    out = set()
    for v in vals:
        if isinstance(v, (int, float)):
            try:
                got = [(float(v), None)]
            except OverflowError:                        # (a number past a float - a planner's / a hand-edited plan's: no
                got = []                                 #  anchor, never a failed build; RI3 SC1 review)
        else:
            got = []
            for m in _NUM_RX.finditer(str(v)):
                try:
                    got.append((float(m.group(1).replace(",", "")), SCALE.get((m.group(2) or "").lower())))
                except ValueError:
                    pass
        for n, sc in got:
            if n != n or n in (float("inf"), float("-inf")):   # (400 digits read as inf: no anchor)
                continue
            sc = sc or unit_sc
            if sc:                                          # "2.5B" / 2.5 + "BILLION BARRELS": only 2.5e9 (a bare 2.5 is any
                out.add(abs(n) * sc)                        # "2.5 percent" earlier in the shot)
            elif abs(n) >= 10:
                out.add(abs(n))
    return out


def _close(a, b):
    if a == b:
        return True
    if float(a).is_integer() and float(b).is_integer() and 1000 <= a <= 2100 and 1000 <= b <= 2100:
        return False                                        # a year: only the same year
    return math.isclose(a, b, rel_tol=0.015 if max(a, b) >= 1000 else 0.005)


_ELIDE = re.compile(r"^(?:l|d|j|m|n|s|t|c|qu|jusqu|lorsqu|puisqu|quoiqu|dell|dall|nell|sull|all|coll|un|quest|quell)'(?=[^\W\d_])")
_STOPS = {}


def _norm(w):
    w = str(w).lower().replace("’", "'")
    w = re.sub(r"'s$", "", w)
    w = _ELIDE.sub("", w)                                   # (2026-11-15: a French / Italian elision - "l'abdomen" = ABDOMEN - and
    w = "".join(c for c in unicodedata.normalize("NFKD", w) if not unicodedata.combining(c))   # no accents: "tête" = TETE)
    return w.strip(".,!?;:\"'()[]{}-“”")


def _stop(lang):
    """the words that never anchor a template: STOP, and in another language that language's common words too (2026-11-15)"""
    c = VL.code(lang) or "en"
    if c not in _STOPS:
        _STOPS[c] = STOP if c == "en" else frozenset(STOP | {_norm(w) for w in VL.WORDS.get(c, ())})
    return _STOPS[c]


def _toks(s, stop=STOP):
    """the content words of a template text: lower case, 4+ letters, no common word; a 3-letter acronym too ("USA", "BHP")"""
    out = []
    for m in re.finditer(r"[A-Za-zÀ-ÿĀ-ſ][A-Za-zÀ-ÿĀ-ſ'’\-]*", str(s)):
        n = _norm(m.group(0))
        if (len(n) >= 4 and n not in stop) or (len(n) == 3 and m.group(0).isupper() and n not in stop):
            out.append(n)
    return out


def _same(a, b):
    if a == b:
        return True
    if min(len(a), len(b)) >= 4 and a.rstrip("s") == b.rstrip("s"):
        return True
    return min(len(a), len(b)) >= 5 and (a.startswith(b) or b.startswith(a))


_PATH = re.compile(r"^(?:media:|https?://|[a-z]:[\\/]|[\\/]|projects[\\/])|\.(?:jpe?g|png|webp|gif|mp4|mov|webm)$", re.I)


def _items(v):
    """a list template's items as the texts they show: a text item, a [label, value] row's / an [x, y, "label"] pin's texts, a dict
    item's text / label - never a picture's path or "media:<id>" in a row ([image, "label"]: Car Investigation's photo board -
    2026-11-15: its folder's words could anchor the template)"""
    for x in (v if isinstance(v, (list, tuple)) else [v]):
        if isinstance(x, str):
            got = [x]
        elif isinstance(x, (list, tuple)):
            got = [y for y in x if isinstance(y, str)]
        elif isinstance(x, dict):
            got = [x[k] for k in ("text", "label") if isinstance(x.get(k), str)]
        else:
            got = []
        yield from (y for y in got if not _PATH.search(y.strip()))


def _item_num(it):
    """the number a list item shows of its own: a [year, "label"] point's year, a ["label", 45] row's value, a dict item's value
    (NUM_KEYS) - None when it has none, or two (an [x, y, "label"] pin's place)"""
    if isinstance(it, dict):
        return next((it[k] for k in NUM_KEYS if isinstance(it.get(k), (int, float)) and not isinstance(it.get(k), bool)), None)
    xs = [y for y in (it if isinstance(it, (list, tuple)) else []) if isinstance(y, (int, float)) and not isinstance(y, bool)]
    return xs[0] if len(xs) == 1 else None


def _name_toks(tp, stop=STOP):
    items = [t for k in LIST_KEYS for x in _items(tp.get(k)) for t in _toks(HONEST.sub(" ", x), stop)]   # a list's items name it too
    toks = []
    for k in NAME_KEYS:
        if (k in HEAD_KEYS and toks) or (k == "unit" and (toks or items)):   # its own title / term only when no other text names it
            continue                                        # - beside its list's items: it goes on whichever is said first (2026-11-15
        v = tp.get(k)                                       # review: the items silenced it, TOP SPEED / a BYPASS RATIO term came on
        for x in (v if isinstance(v, (list, tuple)) else [v]):   # seconds after the narrator said them); its unit only when nothing
            if isinstance(x, str):                            # else does (a drawn HUD's "RECREATION · NOT REAL GAMEPLAY" label:
                toks += _toks(HONEST.sub(" ", x), stop)       # never on "recreation" / "gameplay"; its other words count)
    return list(dict.fromkeys(toks + items))


def has_footage(shot, entry):
    """True: the shot shows a picture of its own under its template - hf_build draws its file (entry = the shot's sources.json row):
    a video / image / screenshot shot with a file (a GTA recreation clip too: "platform": "template" + a video). False: a plan card
    (an old clip still in sources.json too), a shot whose search found nothing (no row, no file, a "nothing found" row: hf_build
    draws the card stage, or the shot's must_show words as a text card), a hand plan's template-only row (its "template backdrop":
    a still) - the template IS the shot's picture: on the cut"""
    e = entry if isinstance(entry, dict) else {}
    backdrop = e.get("platform") == "template" and e.get("kind") != "video" and not e.get("recreation")
    return (str(shot.get("kind") or "") in ("video", "image", "screenshot") and bool(e.get("file")) and e.get("kind") != "card"
            and not backdrop)


def start(shot, words, tpl=None, footage=None, lands=None, lang=None):
    """(t0, why): when hf_build starts this shot's template (see the module docstring)"""
    return place(shot, words, tpl, footage, lands, lang)[:2]


def place(shot, words, tpl=None, footage=None, lands=None, lang=None):
    """(t0, why, miss): start() + why the plan's own "at_word" did not put the template on that word ("" when it did, or it has
    none) - hf_build prints it, so a plan's word that never lands shows in the build log (2026-11-10: a member style's templates
    pinned to their words still came in early and nothing said why). footage: has_footage(shot, its sources.json row) - False =
    no picture of its own under the template: on the cut, an at_word too (2026-11-10: else the bare card stage until its word, up
    to 5 s); None = only the shot's kind tells (a plan card has none). lands = the plan's "lands" (the style's own timing,
    studio/stylekeys.py); None = the rules of the module docstring. lang = the video's language (studio/vlang.py; None: read from
    the words) - its common words never anchor a template"""
    return _place(shot, words, tpl, footage, lands, lang)[:3]


def cut_note(shot, words, tpl=None, footage=None, lands=None, lang=None):
    """the build log's line for a template that stays on the cut of a shot of NOTE_LEN s or more with no "at_word" because nothing it
    shows is said there - its number, its words (a list's items too), or no text the timing reads - "" otherwise: it moved, the plan
    pinned it (place()'s miss says why that word was not used), it is meant for the cut (on_cut, a name on the ON_CUT list, the
    style's "lands"), a card shot (never a bare stage), a shorter shot. 2026-11-15, bug mwdmfoyt: 22 of a member's 30 templates
    stayed on the cut and nothing in the build log said why"""
    return _place(shot, words, tpl, footage, lands, lang)[3]


def word_at(shot, words, tpl=None, lands=None, lang=None):
    """(its start s, the word as words.json writes it) of the word this template goes on over footage of its own - its at_word, else
    the number / name it shows (place()'s rules) - or None: none said in the shot, or it stays on the cut whatever is said (on_cut,
    a name on the ON_CUT list, the style's "lands" cut / delay, a shot too short to move it). The graphics merge starts a CARD
    shot just before it (studio/plan_agents.py, 2026-11-15: the card itself never waits on a bare stage)"""
    return _place(shot, words, tpl, True, lands, lang)[4]


def takes_times(fn):
    """does hf_build give this template `times` - one start per line on the video's clock (line_times)? fn.line_times wins (True /
    False, on it or on what it wraps: studio/gtakit.py _chain); else only a template the tool ships (gtakit.shipped). A member's own
    `times` may mean something else (seconds after its start, as GTA's tags): it is passed as the plan writes it - the rule of a
    Hold (2026-11-15, bug mwelel3h: a member's own `hold` given a Hold stopped its parts)"""
    from studio import gtakit as GK
    for f in GK._chain(fn):
        v = getattr(f, "line_times", None)
        if v is not None:
            return bool(v)
    return GK.shipped(fn)


def list_hint(fn, params=None):
    """'' or what a list template needs so the renderer shows each of its lines on its word: one that takes a list (LIST_KEYS) but is
    not drawn for per-line times - not a template the tool ships, no fn.line_times of its own (True or False: its own say, '' then).
    2026-11-15 review: a member's reaped stack TETE / THORAX / ABDOMEN / PATTES started on 'tete', but its lines still came in at its
    own pace - a member's own template gets `times` only when it says so, and nothing told the reaping Claude. hf_build's build log
    says it for a list said line by line; app.reaper's check can ask it for every template of a style"""
    import inspect
    from studio import gtakit as GK
    try:
        ps = params if params is not None else inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return ""
    if (not any(k in ps for k in LIST_KEYS) or GK.shipped(fn)
            or any(getattr(f, "line_times", None) is not None for f in GK._chain(fn))):
        return ""
    nm = getattr(fn, "__name__", "the template")
    if "times" in ps:
        return (f"it takes `times`: when line k starts at times[k] - seconds on the video's clock - set {nm}.line_times = True and the "
                f"renderer fills them, each line on its word")
    return (f"take times=None, start line k at times[k] when it is given (seconds on the video's clock; its own pace when None) and "
            f"set {nm}.line_times = True - the renderer then fills them, each line on its word")


def fills_times(params, fn=None):
    """hf_build fills this template's `times` itself - a plan's is dropped: it takes `times` and a list (LIST_KEYS) and is drawn for
    it (takes_times(fn); fn None: not asked). GTA's tags / road, whose `times` are seconds after their start, the Atlas's x N
    multiplier and karaoke's word times take none of those lists: their `times` is the plan's, as written"""
    return "times" in params and any(k in params for k in LIST_KEYS) and (fn is None or takes_times(fn))


def times_key(params, tp, fn=None):
    """the list a template shows line by line - hf_build gives it `times`, one start per line (line_times) - or None: a template it
    fills `times` for (fills_times) whose list the plan fills with 2 lines or more"""
    if not fills_times(params, fn):
        return None
    return next((k for k in LIST_KEYS if k in params and isinstance(tp.get(k), (list, tuple)) and len(tp[k]) >= 2), None)


def line_times(tp, words, t0, dur, key, lang=None):
    """(times, unsaid): one start per line of the template's `key` list - LEAD s before the word that line shows (a dict item's own
    "at_word", else its words, else its number - a [year, "label"] point's year, a number in its text: the first one said after the
    line before's, else the first said at all), never before the template itself (t0) - from the words said while it is on screen
    (t0 .. t0 + dur). unsaid = the lines whose word is not said there; then times is None and the template keeps its own pace, as
    the list overlay does (hf_build). A picture's path in a row ([image, "label"]) is never read as words. 2026-11-15, bug
    mwdmfoyt: a stack TETE / THORAX / ABDOMEN / PATTES came in at its own pace from the template's start, not on its words"""
    items = tp.get(key)
    if not isinstance(items, (list, tuple)) or not words:
        return None, []
    stop = _stop(lang if lang is not None else VL.video_lang(words))
    win = [i for i, w in enumerate(words) if t0 - LEAD - 0.05 <= float(w["s"]) < t0 + dur - 0.3]
    ins = set(win)
    said = [[t for x in _items([it]) for t in _toks(x, stop)] for it in items]   # each line's words
    is_ = lambda i, ts: any(_same(_norm(words[i]["w"]), t) for t in ts)          # noqa: E731
    out, unsaid, prev = [], [], -1
    for n, it in enumerate(items):
        texts = list(_items([it]))
        aw = _norm(it.get("at_word") or "") if isinstance(it, dict) else ""
        toks, mine = said[n], []
        if aw:
            hits = [i for i in win if _norm(words[i]["w"]).startswith(aw)]
        else:
            hits = [i for i in win if is_(i, toks)]
            own = [t for t in toks if not any(_same(t, u) for m, ws in enumerate(said) if m != n for u in ws)]
            mine = [i for i in hits if is_(i, own)]         # a word no other line has goes first: one two lines share put the next
            if not hits:                                    # line on early (2026-11-15 review: WHITE HOLE on the "hole" of "black
                toks = []                                   # hole", 2 s before "white"); its words not said (or none): its number
                nums = _tpl_nums({"text": " ".join(texts), "value": _item_num(it)})
                hits = [i for i in win if any(_close(a, b) for a in _word_nums(words, i) for b in nums)] if nums else []
        hit = next((i for i in mine if i > prev), None)
        if hit is None:
            hit = next((i for i in hits if i > prev), (mine or hits)[0] if hits else None)
        if hit is None:
            unsaid.append(" / ".join(texts) or str(it))
            continue
        prev = hit
        while not aw and toks and prev + 1 in ins and is_(prev + 1, toks):   # past the rest of the words it was said with ("hole"
            prev += 1                                                        # after "black"): never the next line's word
        out.append(round(max(t0, float(words[hit]["s"]) - LEAD), 3))
    return (None if unsaid else out), unsaid


def items_at(fn, tp, t0):
    """[(what it shows, page time)] - when each item a template times ITSELF with the plan's own seconds lands: fn.items_at(tp, t0)
    on it or on what it wraps / copies (gtakit._chain) - wt_map's pins, a style pack's [(text, at)] lines; [] for a template that
    declares none (its items are the renderer's `times` - line_times - or its own pace inside its dur) or a list it cannot read"""
    from studio import gtakit as GK
    for f in GK._chain(fn):
        g = getattr(f, "items_at", None)
        if callable(g):
            try:
                return [(str(a), float(b)) for a, b in g(tp, t0)]
            except (TypeError, ValueError, KeyError, IndexError, AttributeError):
                return []
    return []


def late(fn, tp, params, words, t0, dur, reach=None, lang=None):
    """[(what it shows, page time)] in time order - this template's items that land with less than SEEN s left on screen (t0 ..
    t0 + dur): the ones it times itself (items_at) and the lines the renderer puts on their words (line_times - a list it fills
    `times` for) said up to `reach` (page time: as far as a hold over the plain shots after it could keep it on screen - hf_build,
    gtakit.hold_until; None = its own end). [] when every item lands in time (2026-11-23, bug mwq3d8sq)"""
    end = t0 + dur
    out = [x for x in items_at(fn, tp, t0) if x[1] > end - SEEN]
    tk = times_key(params, tp, fn)
    if tk and words:
        tms = line_times(tp, words, t0, max(reach or end, end) - t0, tk, lang=lang)[0]
        out += [(" / ".join(_items([it])) or str(it), t) for it, t in zip(tp[tk], tms or ()) if t > end - SEEN]
    return sorted(out, key=lambda x: x[1])


def _stays(st, en, nums, toks):
    """cut_note()'s line: a template with no at_word left on the cut of a NOTE_LEN s+ shot (nums / toks = what it shows)"""
    if en - st < NOTE_LEN:
        return ""
    what = ("the number it shows is not said there" if nums else
            f"none of its words ({', '.join(toks[:3])}{', ...' if len(toks) > 3 else ''}) is said there" if toks else
            "it shows no text the timing reads (text / label / title / lines / items ...)")
    return (f"stays on the cut ({st:.2f} s, a {en - st:.1f} s shot): no \"at_word\" and {what} - an \"at_word\" in the plan puts it "
            f"on its word")


def _place(shot, words, tpl=None, footage=None, lands=None, lang=None):
    """place()'s whole answer: (t0, why, miss, note, word) - note = cut_note()'s line, word = (its start s, the word) it goes on
    (word_at: also when it stays on the cut for a word said right after the cut) or None"""
    tp = tpl if tpl is not None else (shot.get("template") or {})
    st, en = float(shot.get("start", 0)), float(shot.get("end", 0))
    typ = str(tp.get("type") or "")
    aw = str(tp.get("at_word") or "").strip()
    aw = aw if _norm(aw) else ""                            # (punctuation only is no word)
    if footage is None:
        footage = str(shot.get("kind") or "") != "card"
    how = SK.lands_for(lands, typ) if (lands is not None and tp) else SK.MISSING   # the style's own timing for this template
    if os.environ.get("RONA_TPL_ON_CUT") or not tp or (ON_CUT.search(typ) and not aw and how is SK.MISSING):
        return st, "", "", "", None                         # (an ON_CUT name goes on its word only when the plan or the style says so)
    if how == "cut" and not aw:                             # the style measured it on the cut
        return st, "", "", "", None
    if isinstance(how, float) and not aw and not tp.get("on_cut") and footage:   # the style's fixed delay after the cut
        if en - st - how < 0.5:
            return st, "", f"the style lands it {how:g} s after the cut, but the shot is only {en - st:.2f} s long: on the cut", "", None
        return round(st + how, 3), f"{how:g} s after the cut (the style's \"lands\")", "", "", None
    if tp.get("on_cut") or not footage or en - st < MIN_SHIFT + MIN_HOLD or not words:
        why = ('"on_cut": true keeps it on the cut' if tp.get("on_cut") else
               "the shot has no footage of its own under it (a card, nothing found, a template backdrop): the template IS its "
               "picture, on the cut" if not footage else "no words" if not words else
               f"the shot is only {en - st:.2f} s long (a template moves in a shot of {MIN_SHIFT + MIN_HOLD:g} s or more)")
        return st, "", (f"its at_word {aw!r} is not used: {why}" if aw else ""), "", None
    win = [i for i, w in enumerate(words) if st - 0.05 <= float(w["s"]) < en - 0.3]
    hit, nums, toks = None, set(), []
    if aw:                                                  # the plan's own word: on it, or on the cut (nothing else moves it)
        want = _norm(aw)
        hit = next((i for i in win if _norm(words[i]["w"]).startswith(want)), None)
        if hit is None:
            return st, "", (f"its at_word {aw!r} is not said in this shot ({st:.2f}-{en:.2f} s; one word, the way words.json "
                            f"writes it): on the cut"), "", None
    else:
        nums = _tpl_nums(tp)
        if nums:                                            # a number it shows: ON that number, or nowhere else
            hit = next((i for i in win if any(_close(a, b) for a in _word_nums(words, i) for b in nums)), None)
        else:
            toks = _name_toks(tp, _stop(lang if lang is not None else VL.video_lang(words)))   # (the video's own common words: none)
            hit = next((i for i in win if any(_same(_norm(words[i]["w"]), t) for t in toks)), None) if toks else None
    if hit is None:                                         # (no at_word here: an at_word not said returned above)
        return st, "", "", _stays(st, en, nums, toks), None
    ws = float(words[hit]["s"])
    word = (ws, str(words[hit]["w"]))
    t0 = max(st, ws - LEAD)
    if en - t0 < MIN_HOLD:
        t0 = en - MIN_HOLD
    if t0 - st < MIN_SHIFT:                                 # (no note when its word is said on the cut or <= LEAD + 0.05 s after it)
        return st, "", (f"its at_word {aw!r} is said {max(ws - st, 0.0):.2f} s after the cut: it stays on the cut (a template "
                        f"moves for a word {MIN_SHIFT + LEAD:g} s or more into its shot)"
                        if aw and round(ws - st, 2) > LEAD + 0.05 else ""), "", word
    miss = ""
    if aw and ws - t0 > LEAD + 0.05:                        # a word late in its shot: as late as MIN_HOLD on screen allows
        miss = (f"its at_word {aw!r} is late in the shot: it starts {ws - t0:.2f} s before the word (it stays {MIN_HOLD:g} s on "
                f"screen before the next cut)")
    return round(t0, 3), f"on '{words[hit]['w']}' at {ws:.2f} s", miss, "", word


def carry_footage(els, n0, file, cs, media0=0.3):
    """every <video> the template added (els[n0:]) that plays a copy of the shot's own file (ctx.media names it mm<N>_<file name>):
    data-media-start = the frame the shot itself shows at that video's data-start (media0 + (start - cs): the shot's clip plays from
    media0 s at cs) -> the picture carries on under the template. Returns how many it moved."""
    if not file:
        return 0
    stem = os.path.splitext(os.path.basename(file))[0].replace(" ", "_")
    src = re.compile(r'src="media/mm\d+_' + re.escape(stem) + r'\.mp4"')
    n = 0
    for i in range(n0, len(els)):
        e = els[i]
        if "<video" not in e or not src.search(e):
            continue
        outer = re.search(r'data-start="([\d.]+)"', e)

        def fix(m):
            nonlocal n
            tag = m.group(0)
            if not src.search(tag):
                return tag
            ds = re.search(r'data-start="([\d.]+)"', tag) or outer
            if not ds:
                return tag
            ms = media0 + max(float(ds.group(1)) - cs, 0.0)
            n += 1
            if "data-media-start=" in tag:
                return re.sub(r'data-media-start="[^"]*"', f'data-media-start="{ms:.3f}"', tag)
            return tag.replace("<video", f'<video data-media-start="{ms:.3f}"', 1)
        els[i] = re.sub(r"<video\b[^>]*>", fix, e)
    return n
