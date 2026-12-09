# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""REAPER SCENES (Reaper Intelligence phase 3 - R1: the number and quote beats; places come with SC3): the planner writes WHAT a line
shows - a scene, spec v1 - and this module decides HOW and draws it (studio/diagram.py draw_layer). ONE SCHEMA generates the
validator and the planner's text, so the two never drift.

    {"type": "reaper_scene", "v": 1, "beat": "number" | "quote", "title": "...", "items": [1-6 items]}     the planner's (spec_text)
    "form": {"layout", "entrance", "camera", "backdrop", "dim", "profile"}                                  finish's (form): frozen
    "form" "tfx" (RI3 R2g-4, only while Text FX is on): its title's / rows' / dates' preset, the last key - never the planner's
    plan.json "scene_seed": the video's seed (seed) - the render reads plan.json only

reaper_scene(ctx, t0, dur, ...) is the ONLY interpreter: put on studio.motion before user_styles.register (a member's theme can never
shadow it), it checks the scene strictly - no repairs: a scene that fails is dropped and the shot keeps its own footage (a
ValueError: hf_build rolls back) - and the lock (UNLOCKED False; a tester: RONA_REAPER_SCENES_UNLOCK=1), then draws. Nothing in a
spec is a path, colour, CSS, font or script: the look is the style's (diagram.finish_look), every text escaped (diagram.esc,
gtaui.js / gtaui.script), every number finite. Frame by frame: literal fromTo tweens, transforms / opacity / clip-path only, the
camera settles 1.2 s after the last entrance and holds.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNLOCKED = True                 # ON (2026-11-24, the owner's "turn it on"): the scenes draw in COMPOSED styles only
#                                 (plan_gemini.scenes_on); False = locked again (a tester then: RONA_REAPER_SCENES_UNLOCK=1)
V = 1
LIMITS = {"bytes": 4096, "items": (1, 6), "title": 40, "label": 28, "quote": 120, "by": 28, "prefix": 4, "suffix": 8,
          "gauge_text": 14, "chart_label": 12, "chart_values": (2, 8), "num_max": 1e12, "num_min": 1e-4, "at_word": 40,
          "stat_value": 14, "quote_items": 1, "row": 28, "date": 14,
          "side": 14}   # (a stat's value as text: the Diagram keeps 14 characters - a longer one drew another number;
#                         quote_items: one quote a scene - RI3 SC1b; row: a list's row, a label's 28 - RI3 R2a; date: a timeline's
#                         date - RI3 R2b; side: a versus side's words - RI3 R2c)
# an item kind: its beat, its keys -> (type, its LIMITS key / enum), the keys it needs, its line in the planner's text
ITEMS = {
    "stat": {"beat": "number", "need": ("value", "at_word"),
             "keys": {"value": ("num", None), "prefix": ("text", "prefix"), "suffix": ("text", "suffix"), "label": ("text", "label"),
                      "at_word": ("word", None)},
             "say": '{"kind": "stat", "value": "<the number as said, digits>", "prefix": "<up to 4: $, EUR>", "suffix": "<up to 8: M, '
                    '%, knots>", "label": "<up to 28 characters>", "at_word": "<the word it appears on>"}'},
    "gauge": {"beat": "number", "need": ("value", "at_word"),
              "keys": {"value": ("share", None), "text": ("text", "gauge_text"), "label": ("text", "label"), "at_word": ("word", None)},
              "say": '{"kind": "gauge", "value": <a share said, 0-100>, "text": "<up to 14: 87%>", "label": "<up to 28>", '
                     '"at_word": "..."}'},
    "chart": {"beat": "number", "need": ("values", "at_word"),
              "keys": {"type": ("enum", ("bar", "line")), "values": ("nums", None), "labels": ("texts", "chart_label"),
                       "at_word": ("word", None)},
              "say": '{"kind": "chart", "type": "bar" | "line", "values": [2-8 numbers, each said], "labels": ["<up to 12 each>"], '
                     '"at_word": "..."}'},
    "quote": {"beat": "quote", "need": ("text", "at_word"),
              "keys": {"text": ("text", "quote"), "by": ("text", "by"), "at_word": ("word", None)},
              "say": '{"kind": "quote", "text": "<the words EXACTLY as said, up to 120>", "by": "<who - only when the script names '
                     'them>", "at_word": "..."}'},
}
BEATS = {b: tuple(k for k, d in ITEMS.items() if d["beat"] == b) for b in ("number", "quote")}
SCENE_KEYS = ("type", "v", "beat", "title", "items", "at_word")   # (at_word: where the scene comes in - finish writes its first
#                                                                   item's when the planner did not: hf_build places it there)
TYPE = "reaper_scene"           # a plan names the interpreter itself - never "<style>_scene", a name a member's style may own
STRICT = False                  # an unknown key is DROPPED and the scene kept (True: it refuses the scene) - the G spike (2026-11-24,
#                                 168 real-script scenes, 4 Gemini models): 84 % valid strict, 85 % with unknown keys dropped; nothing
#                                 unknown ever reaches a drawer either way
FORMS = {"layout": ("centre", "left_third", "right_third", "split", "band"), "entrance": ("rise", "wipe", "pop", "count", "draw"),
         "camera": ("push", "pan", "tilt", "still"), "backdrop": ("footage", "stage", "plain"), "profile": ("lite", "full")}
DIM = (0.2, 0.6)
MAX_TWEENS = 100
_BAD_CH = set("<>`\\{}")
PLACE_ON = True                 # (RI3 SC3) the place beat - ON (2026-11-25, the owner's "switch everything on"); False = off for
#                                 everyone (a tester then turns it on: RONA_REAPER_PLACE=1) - the planner's text, the tags and every check
#                                 as before
PLACE_ITEMS = {                 # (RI3 SC3) a place scene's items: names only - the map (geomap) knows where they are
    "country": {"beat": "place", "need": ("label", "at_word"),
                "keys": {"label": ("text", "label"), "at_word": ("word", None)},
                "say": '{"kind": "country", "label": "<a country the line names, as said>", "at_word": "<the word it is said on>"}'},
    "pin": {"beat": "place", "need": ("label", "at_word"),
            "keys": {"label": ("text", "label"), "at_word": ("word", None)},
            "say": '{"kind": "pin", "label": "<a state / province / region the line names, as said - of the USA, Canada, Brazil, Russia, '
                   'China, India, Indonesia, Australia or South Africa only>", "at_word": "..."}'},
}
PLACE_COUNTRIES, PLACE_PINS = (1, 3), 3
PLACE_EXAMPLE = ({"type": "reaper_scene", "v": 1, "beat": "place",
                  "items": [{"kind": "pin", "label": "Texas", "at_word": "Texas"},
                            {"kind": "country", "label": "United States", "at_word": "Texas"},
                            {"kind": "country", "label": "Bahamas", "at_word": "Bahamas"}]},
                 "31.0 | [place] It took off from Texas and came down off the Bahamas.")
PLACE_MASK = {                  # (RI3 SC3 unit 2b) a place name next to these words is no place to draw - a ship / an airline
    #                             named after it (USS Texas, Air India, China Airlines), a sea / a river / a city named after it
    #                             (the Gulf of Mexico, the South China Sea, the Niger delta, the Delaware River, Washington D.C.)
    "pre": frozenset({"uss", "hms", "hmcs", "hmas", "hmnzs", "ss", "mv", "rms", "sv", "fv", "air", "lake", "mount", "mt", "cape"}),
    "post": frozenset({"airlines", "airline", "airways", "sea", "delta", "ocean", "strait", "straits", "channel", "sound", "beach",
                       "river", "trench", "basin", "current", "d.c", "dc"}),   # (never "gulf" / "bay": Florida's Gulf coast; never
    #                                                                            "air": the United States Air Force - unit 2c)
    "of": frozenset({"gulf", "bay", "sea", "strait", "straits", "ocean", "isthmus", "bight"}),   # (the Gulf of Mexico, the Sea of
    #                                                       Japan, the Straits of Florida - never "the sound of Texas": unit 2c)
    "phrases": frozenset({"new england", "new guinea", "panama city", "kansas city", "south america", "north america",
                          "central america", "latin america", "america cup", "holland america", "prince of wales", "north west",
                          "federal", "jewish"}),   # (whole phrases that hold a place's name and are none of it - "America's Cup")
}
PLACE_NAMESAKES = frozenset({"virginia", "montana", "alberta"})   # (beside subjectpool.GAZ_SKIP: first names as often as places)
_PIDX = {}
_PABBR = frozenset({"mt", "st", "ft", "dr", "mr", "mrs", "ms", "jr", "sr", "no", "vs", "uss", "hms", "hmcs", "hmas", "hmnzs", "ss", "mv",
                    "rms", "sv", "fv"})   # (unit 2c) a word with a dot at its end that ends no sentence (Mt. Washington, USS. ...)
LIST_ON = True                  # (RI3 R2a) the list beat - ON (2026-11-25, the owner's "switch everything on"); False = off for
#                                 everyone (a tester then turns it on: RONA_REAPER_LIST=1) - the planner's text, the tags and every check
#                                 as before
LIST_ITEMS = {                  # (RI3 R2a) a list scene's items: its rows, each on the word it is said on
    "row": {"beat": "list", "need": ("text", "at_word"),
            "keys": {"text": ("text", "row"), "at_word": ("word", None)},
            "say": '{"kind": "row", "text": "<one entry of the list, word for word as said - up to 28 characters>", "at_word": '
                   '"<one of its own words, the one it is said on>"}'},
}
LIST_LAYOUTS = ("left_third", "right_third", "centre")   # (a column of rows: beside the picture's subject, or across its middle)
LIST_FS = (64, 36)              # (a list's rows: ONE size for all of them, from 64 px down to 36 px - 2 lines a row at most)
ROW_GAP = 2                     # (R2a-2) a row's words as said: each at most this many said words after the one before (one word
#                                 left out between them: "RADIO SILENT" for "the radio went silent"); a number of the row stands for
#                                 up to 3 said words more ("forty five"); in its shot's own words, from 1.5 s before its start
LIST_EXAMPLE = ({"type": "reaper_scene", "v": 1, "beat": "list", "title": "WHAT FAILED",
                 "items": [{"kind": "row", "text": "THE BILGE PUMP", "at_word": "bilge"},
                           {"kind": "row", "text": "THE RADIO", "at_word": "radio"},
                           {"kind": "row", "text": "THE ENGINE", "at_word": "engine"}]},
                "63.0 | [list] First, the bilge pump failed. Second, the radio. Third, the engine.")
TIMELINE_ON = True              # (RI3 R2b) the timeline beat - ON (2026-11-25, the owner's "switch everything on"); False = off for
#                                 everyone (a tester then turns it on: RONA_REAPER_TIMELINE=1) - the planner's text, the tags and every check
#                                 as before
TIMELINE_ITEMS = {              # (RI3 R2b) a timeline scene's items: its events, each on the word it is said on
    "event": {"beat": "timeline", "need": ("date", "at_word"),
              "keys": {"date": ("text", "date"), "text": ("text", "row"), "at_word": ("word", None)},
              "say": '{"kind": "event", "date": "<its date as said - a year, a decade, a month and day; up to 14 characters, a digit in '
                     'it>", "text": "<optional: what happened then, word for word as said - up to 28>", "at_word": "<one of its own '
                     'words, the one it is said on>"}'},
}
TL_DATE_FS = (60, 32)           # (RI3 R2b) a timeline's dates: ONE size for all of them (the display face), 60 px down to 32 px
TL_CAP_FS = (30, 22)            # (RI3 R2b) its captions: ONE size for all of them (the text face), 30 px down to 22 px, 3 lines each
_DATE_RX = re.compile(r"[^\W_]+(?:(?:, ?|\. ?| |[/'-])[^\W_]+)*")   # (R2b-2: a date is letters and digits, a space, a comma or . / ' -
#                                                               between them - never a sign said nowhere: "$100", "99%", "-5", "2000+")
TIMELINE_EXAMPLE = ({"type": "reaper_scene", "v": 1, "beat": "timeline", "title": "HER LIFE AT SEA",
                     "items": [{"kind": "event", "date": "1984", "text": "BUILT IN TAIWAN", "at_word": "1984"},
                               {"kind": "event", "date": "1999", "text": "SOLD TO A FAMILY", "at_word": "1999"},
                               {"kind": "event", "date": "2008", "text": "LOST OFF FLORIDA", "at_word": "2008"}]},
                    "71.5 | [timeline] She was built in Taiwan in 1984, sold to a family in 1999 and lost off Florida in 2008.")
VERSUS_ON = True                # (RI3 R2c) the versus beat - ON (2026-11-25, the owner's "switch everything on"); False = off for
#                                 everyone (a tester then turns it on: RONA_REAPER_VERSUS=1) - the planner's text, the tags and every check
#                                 as before
_SIDE_KEYS = {"value": ("num", None), "prefix": ("text", "prefix"), "suffix": ("text", "suffix"), "text": ("text", "side"),
              "label": ("text", "label"), "at_word": ("word", None)}
VERSUS_ITEMS = {                # (RI3 R2c) a versus scene's items: exactly a "from" then a "to" - each a number OR words
    "from": {"beat": "versus", "need": ("at_word",), "keys": dict(_SIDE_KEYS),
             "say": '{"kind": "from", "value": "<the number as said, digits>" (or "text": "<up to 14: the words said>"), "prefix": '
                    '"<up to 4>", "suffix": "<up to 8>", "label": "<up to 28: what it is>", "at_word": "<the word it is said on>"}'},
    "to": {"beat": "versus", "need": ("at_word",), "keys": dict(_SIDE_KEYS),
           "say": '{"kind": "to", ... the same keys: what it became}'},
}
VS_LANE = 200                   # (RI3 R2c) the arrow's lane between the two sides (px)
VERSUS_EXAMPLE = ({"type": "reaper_scene", "v": 1, "beat": "versus", "title": "THE PRICE DROP",
                   "items": [{"kind": "from", "value": "11.2", "prefix": "$", "suffix": "M", "label": "FIRST ASKING PRICE",
                              "at_word": "11.2"},
                             {"kind": "to", "value": "8.45", "prefix": "$", "suffix": "M", "label": "SOLD FOR", "at_word": "8.45"}]},
                  "12.4 | [number, versus] Her price dropped from 11.2 million dollars to 8.45 million.")
_FROM_TO = re.compile(r"\bfrom\b(?:[^.;!?]|(?<=\d)\.(?=\d)){0,40}?\d(?:[^.;!?]|(?<=\d)\.(?=\d)){0,40}?\bto\b"
                      r"(?:[^.;!?]|(?<=\d)\.(?=\d)){0,40}?\d", re.I)   # (R2c: a change from a number to a number - its tag's
#                                     other cue; a decimal point is no sentence's end there: "from 11.2 million dollars to 8.45")
_YEAR_SPAN = re.compile(r"\bfrom\s+(?:the\s+)?[12]\d{3}s?\b[^.;!?]{0,40}?\bto\s+(?:the\s+)?[12]\d{3}s?\b", re.I)   # (R2c-3:
#                                     "from 2015 to 2020" is a span of years - the timeline's, never a versus's)
_TO_NUM = re.compile(r"\d(?:[^.;!?]|(?<=\d)\.(?=\d)){0,40}?\b(?:dropped|fell|rose|grew|climbed|jumped|plunged|soared|slid|dipped|"
                     r"surged|sank|tumbled|slipped|shrank|declined|increased|decreased|cut|slashed|reduced|lowered|raised)\b"
                     r"(?:\s+\w+){0,3}?\s+to\s+(?:(?:just|only|about|around|roughly|under|over)\s+)?\$?\d", re.I)   # (R2c-5 .. R2c-7 /
#                                     R2c-6: a change said "11.2 million, then dropped to 8.45" - never "raised money to build 3 boats")
_WORD_TO = re.compile(r"\b(?:changed|switched|converted|repowered|renamed)\b[^.;!?]{0,30}?\bfrom\b[^.;!?]{1,40}?\b(?:to|into)\b",
                      re.I)   # (R2c-5: "converted from diesel to electric")
EXPLAIN_ON = True               # (RI3 R2d) the explain beat - ON (2026-11-25, the owner's "switch everything on"); False = off for
#                                 everyone (a tester then turns it on: RONA_REAPER_EXPLAIN=1) - the planner's text, the tags and every check
#                                 as before
EX_W = 440                      # (RI3 R2d) an explain item's widest box (px)
EX_PAD = 22                     # (a node card's padding, px)
EX_GAP = 14                     # (an arrow's ends: this far off its items' boxes, px)
EX_MIN = 40                     # (an arrow's shortest drawn length, px)
EX_HEAD = 18                    # (an arrow's room off a third item or the other arrow: its head's half-width 16 px + 2, px)
EX_ARROWS = 2                   # (an explain scene's arrows at most)
EXPLAIN_ITEMS = {               # (RI3 R2d) an explain scene's items: nodes / figures at their own places, up to 2 arrows - 6 in all
    "node": {"beat": "explain", "need": ("text", "x", "y", "at_word"),
             "keys": {"text": ("text", "row"), "x": ("frac", None), "y": ("frac", None), "at_word": ("word", None)},
             "say": '{"kind": "node", "text": "<up to 28: the words said>", "x": <0.15-0.85: across>, "y": <0.15-0.85: down>, '
                    '"at_word": "<one of its words>"}'},
    "figure": {"beat": "explain", "need": ("value", "x", "y", "at_word"),
               "keys": {"value": ("num", None), "prefix": ("text", "prefix"), "suffix": ("text", "suffix"),
                        "label": ("text", "label"), "x": ("frac", None), "y": ("frac", None), "at_word": ("word", None)},
               "say": '{"kind": "figure", "value": "<the number as said, digits>", "prefix": "<up to 4>", "suffix": "<up to 8>", '
                      '"label": "<up to 28>", "x": ..., "y": ..., "at_word": "<the word it is said on>"}'},
    "arrow": {"beat": "explain", "need": ("from", "to", "at_word"),
              "keys": {"from": ("index", None), "to": ("index", None), "at_word": ("word", None)},
              "say": '{"kind": "arrow", "from": <the number of the item it starts at, 1-6>, "to": <the item it points to>, '
                     '"at_word": "<a word said BETWEEN its two items - its verb, or the to of from X to Y>"}'},
}
EXPLAIN_EXAMPLE = ({"type": "reaper_scene", "v": 1, "beat": "explain", "title": "HOW SHE MOVES",
                    "items": [{"kind": "node", "text": "ENGINE", "x": 0.18, "y": 0.5, "at_word": "engine"},
                              {"kind": "arrow", "from": 1, "to": 3, "at_word": "drives"},
                              {"kind": "node", "text": "GEARBOX", "x": 0.5, "y": 0.5, "at_word": "gearbox"},
                              {"kind": "arrow", "from": 3, "to": 5, "at_word": "turns"},
                              {"kind": "node", "text": "PROPELLER", "x": 0.82, "y": 0.5, "at_word": "propeller"}]},
                   "33.0 | [explain] The engine drives the gearbox, which turns the propeller.")
_RELV_TAG = re.compile(r"\b(?:drives|drove|powers|powered|turns|turned|feeds|fed|pumps|pumped|charges|"
                       r"charged|supplies|supplied|fuels|fuell?ed|controls|controlled|steers|steered|generates|"
                       r"generated|produces|produced|delivers|delivered|spins|spun|rotates|rotated|flows|flowed|"
                       r"connects|connected)\s+"
                       r"(?:(?:directly|straight|from|to|into|through|out|down|up)\s+)?"
                       r"(?:the|a|an|its|her|his|their|our|this|that|these|those)\b", re.I)   # (RI3 R2d: a relation said - a verb
#                       that drives / feeds / turns something: "drives the gearbox", "pumped from the bilge"; never a noun -
#                       "the bilge pump" -, nor a push to a place: "sent the yacht to the bottom" (R2d-2); English only)


def place_on():
    return PLACE_ON or os.environ.get("RONA_REAPER_PLACE") == "1"


def list_on():
    return LIST_ON or os.environ.get("RONA_REAPER_LIST") == "1"


def timeline_on():
    return TIMELINE_ON or os.environ.get("RONA_REAPER_TIMELINE") == "1"


def versus_on():
    return VERSUS_ON or os.environ.get("RONA_REAPER_VERSUS") == "1"


def explain_on():
    return EXPLAIN_ON or os.environ.get("RONA_REAPER_EXPLAIN") == "1"


TFX_ON = True                   # (RI3 R2f) Text FX - a scene's title (R2g: its rows / dates too) split into letters, played by a
#                                 textfx preset - ON (2026-11-27, the owner's "switch everything on"); False = off for everyone (a
#                                 tester then turns it on: RONA_REAPER_TFX=1); off, check_form drops a form's "tfx": every plan, form
#                                 and page as before
TFX_LITE = ("ks34", "ks22", "ks38", "ks39", "ks40", "ks41", "ks42")   # (the presets a lite profile may draw - no
#                                 filter, each proven at lite on still; within TFX_SAFE) - 2026-11-27, the owner's yes
#                                 to the variety: every lite candidate the qa --full runs passed (lite / still and
#                                 full / still, push, pan - all clean); form() picks one a scene's texts afford
TFX_SAFE = TFX_LITE + ("ks07", "ks15", "ks21", "ks28")   # (RI3 R2f) the presets a full profile may draw (full: still,
#                                 push and pan - never a tilt): the lite ones + textfx's MIX_IDS (a blur on their way
#                                 in), all clean at full in the same runs
TFX_IN = 0.9                    # (s) a unit's IN: each preset plays with dur TFX_IN / 0.45 = 2.0 s, so its IN ends by
#                                 min(2.0 x 0.45, natural) - the contract `python -m studio.textfx qa` checks at dur 2.0
TFX_UNITS = 3                   # (a scene's Text FX units at most: its title + its rows / dates - R2g-1)
TFX_TWEENS = 40                 # (the runtime tweens its units may add: TFX_COST - the page's own tween count cannot see them)
TFX_COST = {"ks34": (0, 0, 1, 0)}   # (a preset's runtime tweens per letter / word / line / root, from its js: ks34 one a line)
TFX_SLACK = 1.04                # (R2g-1: a Text FX row / date measured x this - inline-block letters lose their kerning)


def tfx_on():
    return TFX_ON or os.environ.get("RONA_REAPER_TFX") == "1"


TFX_CANDIDATES = {"lite": ("ks22", "ks34", "ks38", "ks39", "ks40", "ks41", "ks42"), "full": ("ks07", "ks15", "ks21", "ks28")}
#                 (RI3 R2g-3) the Text FX presets the seek QA tries (qa_tfx_cases): lite - none draws a filter by default (ks22's
#                 blur only when blur_em > 0, its default 0.0); full - textfx's own MIX_IDS (a blur on their way in). TFX_LITE /
#                 TFX_SAFE ship the ones it passed (R2g-4: TFX_LITE within TFX_SAFE within these)
#                 (RI3 R2g-4) what ships is what the QA proved - a preset at lite (TFX_LITE) by a clean lite / still case, at
#                 full (TFX_SAFE) by clean full / still, push and pan cases (qa_verdicts' lines of `python -m studio.scenes qa`
#                 on a PC with Chrome) - 2026-11-27: the qa --full runs passed every candidate, all of them ship (the
#                 owner's yes; form() picks only one a scene's texts afford: _tfx_affords); tools/scenes_selftest.py
#                 holds them to its QA run
TFX_COST.update({"ks22": (2, 0, 0, 0), "ks38": (2, 0, 0, 0), "ks39": (1, 0, 0, 0), "ks40": (0, 1, 0, 0), "ks41": (2, 0, 0, 0),
                 "ks42": (2, 0, 0, 0), "ks07": (0, 5, 0, 0), "ks15": (0, 0, 3, 0), "ks21": (3, 0, 0, 0), "ks28": (3, 0, 0, 0)})
#                 (RI3 R2g-3) each candidate's run-time tweens per letter / word / line / root, read from its js (ks34's above):
#                 22 / 38 / 41 / 42 two a letter (its opacity and its scale or tracking), 39 one a letter, 40 one a word, 07 five
#                 a word (x, opacity, blur and the set that ends it, its letters' scale), 15 three a line, 21 / 28 three a letter
#                 (their blur's end set too) - the seek QA measures each case's and flags more than this (qa_page.js)


def _geo():
    """(RI3 SC3) studio.geomap for a place scene's names, or None (no map module, or its licence check stopped it - no place scene,
    never a crash of the plan / the render)"""
    try:
        from studio import geomap as G
        return G
    except (Exception, SystemExit):                      # noqa: BLE001
        return None
_SYM_OK = set("\u00b0\u00a9\u00ae\u2122")   # (° © ® ™: the symbols a fact uses - every other So / Sk / Me is refused)
_NUMSTR = re.compile(r"^[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")   # (commas only between groups of 3: "1,5" is refused,
#                                                                           never read as 15)


def unlocked():
    return UNLOCKED or os.environ.get("RONA_REAPER_SCENES_UNLOCK") == "1"


class SceneError(ValueError):
    """a scene that is not drawn - hf_build rolls it back and prints its .plain line (the shot keeps its own footage)"""

    def __init__(self, plain):
        super().__init__(plain)
        self.plain = plain


# ================================================================================================ the schema: the validator
def _text_bad(s):
    """why a text is refused, or None: control / format (bidi, zero-width) / private-use characters, U+2028/9, or < > ` \\ { }"""
    for ch in s:
        if ch in _BAD_CH:
            return f"holds {ch!r}"
        if unicodedata.category(ch) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp"):
            return f"holds U+{ord(ch):04X}"
        if unicodedata.category(ch) in ("So", "Sk", "Me") and ch not in _SYM_OK:   # (RI3 SC1b review: a symbol over a word -
            return f"holds the symbol U+{ord(ch):04X}"                            #  a cross, a skull, an enclosing "no")
    if re.search(r"[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff\u20d0-\u20ff\ufe20-\ufe2f]{2}", s):
        return "holds stacked marks"
    run = 0
    for ch in s:                                         # (RI3 round 3: 3 combining marks of any script in a row)
        run = run + 1 if unicodedata.category(ch) == "Mn" else 0
        if run >= 3:
            return "holds stacked marks"
        if unicodedata.category(ch) == "No" and ch not in "\u00b2\u00b3":   # (a numeral as a symbol - one-half, a circled 1 -
            return f"holds the numeral U+{ord(ch):04X}"                       #  is never checked as said: digits only)
    return None


def num(v):
    """a finite number from a number or a numeric text ("11.2", "1,200") - within +-1e12 - else None"""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        try:
            f = float(v)
        except OverflowError:
            return None
    elif isinstance(v, str) and _NUMSTR.match(v.strip()):
        try:
            f = float(v.strip().replace(",", ""))
        except (ValueError, OverflowError):
            return None
    else:
        return None
    return f if math.isfinite(f) and abs(f) <= LIMITS["num_max"] else None


def check(sc, strict=None, need_type=True):
    """a scene as the planner wrote it -> {"ok", "why": [reasons], "dropped": [unknown keys removed (strict False)], "scene": as kept}.
    strict (STRICT): an unknown key refuses the scene; else it is removed. need_type False: the render's call (hf_build took
    "type" off)"""
    strict = STRICT if strict is None else strict
    why, dropped = [], []
    if not isinstance(sc, dict):
        return {"ok": False, "why": ["not an object"], "dropped": [], "scene": None}
    try:
        size = len(json.dumps(sc, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError, OverflowError):
        size = LIMITS["bytes"] + 1
    if size > LIMITS["bytes"]:
        why.append(f"{size} bytes (over {LIMITS['bytes']})")
    out = {}
    for k, v in sc.items():
        if k not in SCENE_KEYS:
            (why.append(f"unknown key {str(k)[:24]!r}") if strict else dropped.append(str(k)[:24]))
            continue
        out[k] = v
    if need_type and out.get("type") != TYPE:
        why.append(f"type {str(out.get('type'))[:40]!r} (only {TYPE})")
    if out.get("v") != V or isinstance(out.get("v"), bool):
        why.append(f"v {str(out.get('v'))[:8]} (only {V}: update the studio)")
    beat = out.get("beat") if isinstance(out.get("beat"), str) else None   # (a list / dict there: refused, never a TypeError)
    if beat not in BEATS and not (beat == "place" and place_on()) and not (beat == "list" and list_on()) \
            and not (beat == "timeline" and timeline_on()) and not (beat == "versus" and versus_on()) \
            and not (beat == "explain" and explain_on()):
        why.append(f"beat {str(beat)[:16]!r} (one of {', '.join(BEATS)})")
    t = out.get("title")
    if t not in (None, ""):
        if not isinstance(t, str):
            why.append("title is no text")
        elif len(t) > LIMITS["title"]:
            why.append(f"title over {LIMITS['title']} characters")
        elif _text_bad(t):
            why.append(f"title {_text_bad(t)}")
    aw = out.get("at_word")
    if aw is not None and (not isinstance(aw, str) or not aw.strip() or len(aw) > LIMITS["at_word"] or _text_bad(aw)):
        why.append("at_word is no word of the line")
    items = out.get("items")
    lo, hi = LIMITS["items"]
    if not isinstance(items, list) or not lo <= len(items) <= hi:
        why.append(f"items: {len(items) if isinstance(items, list) else type(items).__name__} ({lo}-{hi})")
        items = items if isinstance(items, list) else []
    kept = []
    for i, it in enumerate(items[:hi]):
        w, it2 = _item(it, beat, strict, dropped)
        why += [f"item {i + 1}: {x}" for x in w]
        kept.append(it2)
    if beat == "quote" and len(kept) > LIMITS["quote_items"]:   # (RI3 SC1b: one quote a scene - two ran over each other; a
        why.append(f"{len(kept)} quotes - one quote a scene (another quote: its own shot's scene)")   #  second: its own shot)
    if beat == "place" and place_on():                # (RI3 SC3: the places by name - a region outside them dropped)
        kept = _place_check(kept, why, dropped)
    if beat == "versus" and versus_on() and [it.get("kind") if isinstance(it, dict) else None for it in kept] != ["from", "to"]:
        why.append("a versus is exactly two sides: a from, then a to")   # (RI3 R2c)
    if beat == "explain" and explain_on():            # (RI3 R2d: nodes / figures, up to 2 arrows - 6 items in all; each arrow
        #                                                between two of them)
        why += _explain_check(kept)
    out["items"] = kept
    return {"ok": not why, "why": why, "dropped": dropped, "scene": out}


def _explain_check(its):
    """(RI3 R2d) an explain scene's own rules -> reasons: 2 nodes / figures at least, EX_ARROWS arrows at most; each arrow between two
    OTHER items, both nodes / figures, listed between them (its from before it, its to after it - the order they are said: from,
    its word, to), never two arrows over the same two items"""
    why, pairs = [], set()
    kinds = [it.get("kind") if isinstance(it, dict) else None for it in its]
    if sum(k in ("node", "figure") for k in kinds) < 2:
        why.append("an explain has 2 nodes / figures at least")
    if kinds.count("arrow") > EX_ARROWS:
        why.append(f"an explain has {EX_ARROWS} arrows at most")
    for i, it in enumerate(its):
        if kinds[i] != "arrow":
            continue
        f, t = it.get("from"), it.get("to")
        if not all(isinstance(x, int) and not isinstance(x, bool) for x in (f, t)):
            continue                                  # (_item refused it already)
        if not 1 <= f < i + 1 < t <= len(its):
            why.append(f"item {i + 1}: an arrow is listed between its two items - its from before it, its to after it")
        elif kinds[f - 1] not in ("node", "figure") or kinds[t - 1] not in ("node", "figure"):
            why.append(f"item {i + 1}: an arrow joins two nodes / figures")
        elif frozenset((f, t)) in pairs:
            why.append(f"item {i + 1}: two arrows over the same two items")
        else:
            pairs.add(frozenset((f, t)))
    return why


def _place_check(items, why, dropped):
    """(RI3 SC3) a place scene's items by NAME, through the map's own lists (geomap): 1-3 countries the map knows that share one map
    (never the USA and Japan), up to PLACE_PINS regions - a region that is none of the scene's countries' is DROPPED (the scene kept,
    the note in `dropped`), a country named twice too, a region off the map's frame (Alaska on the USA's) and one over PLACE_PINS
    as well. No coordinates, no file: the map is found by the names alone -> the items kept, in the planner's order. (Unit 2b) each
    label drawn clean (NFKC, one space, no stop around it) - the map's own name when only the matcher reads it (Guinea Bissau,
    Florida's); a map error refuses the scene, never a crash of the plan"""
    G = _geo()
    if G is None:
        why.append("its places cannot be read on this PC (the map module)")
        return items
    try:
        return _place_check_(G, items, why, dropped)
    except Exception as e:                               # noqa: BLE001 - (a damaged map file: the scene refused, the plan goes on)
        why.append(f"its places cannot be read on this PC ({type(e).__name__})")
        return items


def _place_check_(G, items, why, dropped):
    cs, keep, lab = [], set(), {}
    for i, it in enumerate(items):
        if not (isinstance(it, dict) and it.get("kind") == "country" and isinstance(it.get("label"), str)):
            continue
        it["label"] = _plabel(it["label"])
        nm = _pcountry_of(G, it["label"])
        if nm is None:
            why.append(f"item {i + 1}: no country of the map is named {it['label'][:28]!r}")
            continue
        if nm in cs:
            dropped.append(f"country {nm} twice")
            continue
        if not _resolves(G, it["label"]):
            it["label"] = nm                              # (the drawer reads the map's name: geomap's own reading)
        elif re.match(r"(?i)the\s", it["label"]) and not nm.lower().startswith("the ") and _pcountry_of(G, it["label"][4:]) == nm:
            it["label"] = it["label"][4:].strip()         # (unit 2c: "The Mexico" -> "Mexico"; "The Bahamas", the map's name, kept)
        cs.append(nm)
        lab[nm] = it["label"]
        keep.add(id(it))
    lo, hi = PLACE_COUNTRIES
    view = None
    if not lo <= len(cs) <= hi:
        why.append(f"{len(cs)} countries ({lo}-{hi})")
    elif not why:
        try:
            a = G.place_args(cs)
            view = (a["center"], a["span"])
        except ValueError:
            why.append("its countries cannot share one map (too far apart)")
    seen = []
    for it in items:
        if not (isinstance(it, dict) and it.get("kind") == "pin" and isinstance(it.get("label"), str)):
            continue
        it["label"] = lb = _plabel(it["label"])
        r = _ppin_of(G, lb, cs) if cs else None
        if r is None:
            dropped.append(f"pin {lb[:28]}: no region of the scene's countries")
            continue
        if (r["country"], r["name"]) in seen:
            dropped.append(f"pin {lb[:28]}: twice")
            continue
        if view and not G.in_view(r["lon"], r["lat"], *view):
            cn = next((v[0] for v in G._names().values() if v[1] == r["country"] and v[0]), r["country"])
            dropped.append(f"pin {lb[:28]}: {r['name']} is off its map (outside the frame of {lab.get(cn, cn)})")
            continue
        if len(seen) >= PLACE_PINS:
            dropped.append(f"pin {lb[:28]}: over {PLACE_PINS} regions (the first {PLACE_PINS} kept)")
            continue
        if G.resolve_pin(lb, cs) is None:
            it["label"] = r["name"]
        seen.append((r["country"], r["name"]))
        keep.add(id(it))
    return [it for it in items if id(it) in keep or not (isinstance(it, dict) and isinstance(it.get("kind"), str)
                                                          and it["kind"] in PLACE_ITEMS)]   # (unit 2b: a list / dict kind is no
    #                                                                                         TypeError - _item refused it already)


def _plabel(s):
    """(RI3 SC3 unit 2b) a place label as drawn: NFKC (fullwidth letters), one space, no quote mark / stop around it ("U.S." kept)"""
    s = " ".join(unicodedata.normalize("NFKC", s).split()).strip(" ,;:!?\"'\u201c\u201d\u2018\u2019")
    return s[:-1].rstrip() if s.endswith(".") and "." not in s[:-1] else s


def _resolves(G, label):
    try:
        G.resolve_country(label)
        return True
    except KeyError:
        return False


def _pcountry_of(G, label):
    """(RI3 SC3 unit 2b) a country's label -> the map's name (ADMIN), or None: geomap's own reading first, then the matcher's
    (Guinea Bissau, Cote d'Ivoire's) - a name two countries share (Congo, Korea) never"""
    try:
        return G.resolve_country(label)
    except KeyError:
        return (_pidx(G).get(_pnorm(label)) or {}).get("country")


def _ppin_of(G, label, countries):
    """(RI3 SC3 unit 2b) a region's label -> geomap.resolve_pin's {"name", "lon", "lat", "country"} or None - its own reading first,
    then the matcher's (Florida's, Quebec's)"""
    r = G.resolve_pin(label, countries)
    if r is None:
        reg = (_pidx(G).get(_pnorm(label)) or {}).get("region")
        r = G.resolve_pin(reg, countries) if reg else None
    return r


def _pnorm(s):
    """(RI3 SC3 unit 2b) a text as place names are matched - the narration's words and the map's names alike: _said_norm, accents
    folded (Quebec = Quebec with its accent), a hyphen a space (Guinea-Bissau), a possessive off (Florida's = Florida)"""
    s = "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c))
    return re.sub(r"(?<=[^\W_])'s\b", "", _said_norm(s))


def _pidx(G):
    """(RI3 SC3 unit 2b) the place names the map knows, as _pnorm reads them -> {words: {"country": ADMIN, "region": its admin-1
    key} | {"mask": True}}: every map name and spoken form of a country (geomap._names), every region's name (geomap._adm1),
    PLACE_MASK's phrases and the names two countries share (geomap.AMBIGUOUS) as no place. (Unit 2c) cached on the map's own two
    lists - the same objects, never their id()"""
    names, adm = G._names(), G._adm1()
    c = _PIDX.get("v")
    if not c or c[0] is not names or c[1] is not adm:
        idx = {}
        for nm, r in names.items():
            p = _pnorm(nm)
            if p and r and r[0]:
                idx.setdefault(p, {}).setdefault("country", r[0])
        for nm in adm:
            p = _pnorm(nm)
            if p:
                idx.setdefault(p, {}).setdefault("region", nm)
        for nm in set(getattr(G, "AMBIGUOUS", ())) | PLACE_MASK["phrases"]:
            idx[_pnorm(nm)] = {"mask": True}
        c = _PIDX["v"] = (names, adm, idx, min(8, max((len(p.split()) for p in idx), default=1)))
    return c[2]


def _ptoks(*parts):
    """(RI3 SC3 unit 2c) words as the place matcher reads them -> (tokens, the token indexes a sentence ends after, each part's
    (start, end) token range): a sentence's end (. ! ? ; :) is a wall - no mask and no name reaches across it; "U.S.", "D.C.",
    "Mt." end none"""
    toks, brk, rng = [], set(), []
    for part in parts:
        a = len(toks)
        for w in str(part or "").split():
            tw = _pnorm(w).split()
            if not tw:
                if toks and re.search(r"[.!?;:]", w):     # (round 3: "Texas ! Sea levels" - a wall after the word before)
                    brk.add(len(toks) - 1)
                continue
            toks += tw
            if re.search(r"[.!?;:][\"')\]\u201d\u2019]*$", w):
                core = re.sub(r"[\"'()\[\]\u201c\u201d\u2018\u2019]", "", w)
                if not (re.fullmatch(r"(?:[^\W\d_]\.){2,}", core) or core.rstrip(".").lower() in _PABBR):
                    brk.add(len(toks) - 1)
        rng.append((a, len(toks)))
    return toks, brk, rng


def _places_said(text, G=None, before="", after=""):
    """(RI3 SC3 unit 2b) the places a text names, as the map knows them - the longest name first ("New Mexico" is the US state,
    never Mexico; "Northern Ireland" the UK, never Ireland), none next to a PLACE_MASK word (USS Texas, Air India, the Gulf of
    Mexico, the Niger delta) nor inside a PLACE_MASK phrase -> [(its words, {"country" / "region": ...}, qualified)]: qualified =
    "state" / "province" next to it (Washington State, the state of Georgia). (Unit 2c) a sentence's end is a wall (_ptoks);
    before / after: the word either side of the shot - read as context ("New | Mexico", "USS | Texas"), never a place of its own"""
    G = G or _geo()
    if G is None:
        return []
    idx = _pidx(G)
    mx = _PIDX["v"][3]
    ws, brk, rng = _ptoks(before, text, after)
    lo, hi = rng[1]
    out, i = [], 0
    while i < len(ws):
        hit, n = None, 0
        for n in range(min(mx, len(ws) - i), 0, -1):
            if any(k in brk for k in range(i, i + n - 1)):
                continue                                  # (a name never runs across a sentence's end)
            hit = idx.get(" ".join(ws[i:i + n]))
            if hit:
                break
        if not hit:
            i += 1
            continue
        p1 = ws[i - 1] if i >= 1 and (i - 1) not in brk else ""
        p2 = ws[i - 2] if p1 and i >= 2 and (i - 2) not in brk else ""
        p3 = ws[i - 3] if p2 and i >= 3 and (i - 3) not in brk else ""
        nx = ws[i + n] if i + n < len(ws) and (i + n - 1) not in brk else ""
        if lo <= i < hi and not ("mask" in hit or p1 in PLACE_MASK["pre"] or nx in PLACE_MASK["post"]
                                 or (p1 == "of" and p2 in PLACE_MASK["of"]) or (p1 == "the" and p2 == "of" and p3 in PLACE_MASK["of"])):
            out.append((" ".join(ws[i:i + n]), hit, nx in ("state", "province") or (p1 == "of" and p2 in ("state", "province"))))
        i += n
    return out


def _item(it, beat, strict, dropped):
    if not isinstance(it, dict):
        return ["not an object"], it
    kind = it.get("kind")
    d = (PLACE_ITEMS if beat == "place" and place_on() else LIST_ITEMS if beat == "list" and list_on()
         else TIMELINE_ITEMS if beat == "timeline" and timeline_on() else VERSUS_ITEMS if beat == "versus" and versus_on()
         else EXPLAIN_ITEMS if beat == "explain" and explain_on() else ITEMS).get(kind) if isinstance(kind, str) else None
    if d is None:
        return [f"kind {str(kind)[:16]!r}"], it
    why, out = [], {"kind": kind}
    if beat in BEATS and kind not in BEATS[beat]:
        why.append(f"a {kind} in a {beat} scene")
    for k, v in it.items():
        if k == "kind":
            continue
        if k not in d["keys"]:
            (why.append(f"unknown key {str(k)[:24]!r}") if strict else dropped.append(f"{kind}.{str(k)[:24]}"))
            continue
        typ, arg = d["keys"][k]
        out[k] = v
        if typ == "text":
            if not isinstance(v, str):
                why.append(f"{k} is no text")
            elif k in ("prefix", "suffix") and re.search(r"\d", v):   # (RI3 SC1b review: "$10" + "5" drew $105 - a number
                why.append(f"{k} holds a digit")                         #  is its value's, said and checked)
            elif len(v) > LIMITS[arg]:
                why.append(f"{k} over {LIMITS[arg]} characters ({len(v)})")
            elif _text_bad(v):
                why.append(f"{k} {_text_bad(v)}")
            elif k == "suffix" and re.fullmatch(r"[^\W\d_][^\W\d_.]*\.?(?: [^\W\d_][^\W\d_.]*\.?)*", v.strip()) \
                    and len(re.sub(r"[\W\d_]", "", v.split()[0])) >= 3 and len(v.strip()) < LIMITS[arg]:
                out[k] = " " + v.strip()                  # (R1 round 4: a word unit apart from its number - "2.5 hours", "10 min";
                #                                            "M" / "ft" / "nm" / "K TONS" stay on it - the places sample drew "2.5hours")
        elif typ == "word":
            if not isinstance(v, str) or not v.strip() or len(v) > LIMITS["at_word"] or _text_bad(v):
                why.append(f"{k} is no word of the line")
        elif typ == "num":
            n = num(v)
            if n is None:
                why.append(f"{k} is no finite number")
            elif isinstance(v, str) and len(v.strip()) > LIMITS["stat_value"]:
                why.append(f"{k} over {LIMITS['stat_value']} characters (the number drawn would not be this one)")
            elif 0 < abs(n) < LIMITS["num_min"]:
                why.append(f"{k} too small to draw (under {LIMITS['num_min']:g})")
        elif typ == "share":
            n = num(v)
            if n is None or not 0 <= n <= 100:
                why.append(f"{k} is no share of 0-100")
        elif typ == "nums":
            lo, hi = LIMITS["chart_values"]
            if not isinstance(v, list) or not lo <= len(v) <= hi:
                why.append(f"{k}: {len(v) if isinstance(v, list) else type(v).__name__} values ({lo}-{hi})")
            elif any(num(x) is None for x in v):
                why.append(f"{k}: a value that is no finite number")
        elif typ == "texts":
            if not isinstance(v, list) or any(not isinstance(x, str) or len(x) > LIMITS[arg] or _text_bad(x) for x in v):
                why.append(f"{k}: each a text of up to {LIMITS[arg]}")
        elif typ == "frac":                           # (RI3 R2d: an explain item's place - never clamped, never repaired)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.15 <= v <= 0.85:   # (R2d-2: compared as it is -
                why.append(f"{k} is no place of 0.15-0.85")   # a huge int never raises, nan / inf out; where a card fits whole)
        elif typ == "index":                          # (RI3 R2d: an arrow's item number)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= LIMITS["items"][1]:
                why.append(f"{k} is no item number (1-{LIMITS['items'][1]})")
        elif typ == "enum":
            if v not in arg:
                why.append(f"{k} {str(v)[:16]!r} (one of {', '.join(arg)})")
    for k in d["need"]:
        if k not in it:
            why.append(f"no {k}")
    if kind == "chart" and isinstance(it.get("labels"), list) and isinstance(it.get("values"), list) \
            and len(it["labels"]) not in (0, len(it["values"])):
        why.append("labels and values differ in number")
    if kind == "row" and isinstance(it.get("text"), str):   # (RI3 R2a: a row holds words - never a blank one; left to right only:
        if not _said_norm(it["text"]):                    #  a right-to-left script is measured and drawn wrong here - not yet)
            why.append("text holds no word")
        elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in it["text"]):
            why.append("text is right-to-left (a list's rows are drawn left to right only)")
        elif isinstance(it.get("at_word"), str) and not _aw_in(it["at_word"], it["text"]):   # (R2a-2: on one of its OWN words -
            why.append("at_word is no word of its own row")                                #  never another row's)
    if kind == "event" and isinstance(it.get("date"), str):   # (RI3 R2b: a date holds a digit - a year, a day; a caption given holds
        cap = it.get("text") if isinstance(it.get("text"), str) else ""   #  words; left to right only; its at_word its own)
        if not re.search(r"[0-9]", it["date"]):
            why.append("date holds no digit (a year, a day)")
        elif not _DATE_RX.fullmatch(it["date"].strip()):
            why.append("date holds a sign or a symbol (a date is letters and digits, a space, a comma or . / ' - between them)")
        elif re.search(r"[0-9][ /-]+[0-9]", it["date"]):   # (R2b-3: "1984-2024", "1984 2024" - a range or a bundle, never one date)
            why.append("date holds two numbers side by side (one date an event - never a range)")
        elif not (re.search(r"(?<!\d)\d{3,4}[sS]?(?!\d)", it["date"])           # (R2b-4: a year / a decade, or a month - never a
                  or any(_fold(x.lower()) in _MONTHS for x in re.findall(r"[^\W\d_]+", it["date"]))):   # bare 12: a quantity)
            why.append("date holds no year and no month (a date is a year, a decade, or a month and its day)")
        elif "text" in it and isinstance(it.get("text"), str) and (not _said_norm(cap) or not re.search(r"[^\W\d_]", cap)):
            why.append("text holds no word (a caption says what happened then)")   # (R2b-3: never a caption of digits only)
        elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in it["date"] + cap):
            why.append("text is right-to-left (a timeline is drawn left to right only)")
        elif isinstance(it.get("at_word"), str) and not _aw_in(it["at_word"], f"{it['date']} {cap}"):
            why.append("at_word is no word of its own event")
    if kind in ("from", "to"):                        # (RI3 R2c: a side is a number OR words - never both, never neither; its words
        if ("value" in it) == ("text" in it):         #  hold a word, left to right, its at_word one of them; a number's prefix /
            why.append("a side holds a value or a text - one of them")   #  suffix only on a number)
        elif "text" in it and isinstance(it.get("text"), str):
            if "prefix" in it or "suffix" in it:
                why.append("a side of words has no prefix or suffix")
            elif not _said_norm(it["text"]) or not re.search(r"[^\W\d_]", it["text"]):
                why.append("text holds no word")
            elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in it["text"] + str(it.get("label") or "")):
                why.append("text is right-to-left (a versus is drawn left to right only)")
            elif isinstance(it.get("at_word"), str) and not _aw_in(it["at_word"], it["text"]):
                why.append("at_word is no word of its own side")
        elif "value" in it:                           # (RI3 R2c-2: a side's number is never signed; its label left to right too)
            if str(it.get("value")).strip()[:1] in ("-", "+") or (num(it.get("value")) or 0) < 0 \
                    or any(ch == "-" or unicodedata.category(ch) == "Sm" for ch in str(it.get("prefix") or "")):
                why.append("a side's number is never signed")   # (R2c-4: its prefix neither - "-", "+", a minus sign)
            elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in str(it.get("label") or "")):
                why.append("label is right-to-left (a versus is drawn left to right only)")
    if kind == "node" and isinstance(it.get("text"), str):   # (RI3 R2d: a node holds words, left to right, its at_word its own)
        if not _said_norm(it["text"]) or not re.search(r"[^\W\d_]", it["text"]):
            why.append("text holds no word")
        elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in it["text"]):
            why.append("text is right-to-left (an explain is drawn left to right only)")
        elif isinstance(it.get("at_word"), str) and not _aw_in(it["at_word"], it["text"]):
            why.append("at_word is no word of its own node")
    if kind == "figure" and "value" in it:            # (RI3 R2d: a figure's number is never signed, nor its prefix; its label left
        if str(it.get("value")).strip()[:1] in ("-", "+") or (num(it.get("value")) or 0) < 0 \
                or any(ch == "-" or unicodedata.category(ch) == "Sm" for ch in str(it.get("prefix") or "")):   # to right)
            why.append("a figure's number is never signed")
        elif any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in str(it.get("label") or "")):
            why.append("label is right-to-left (an explain is drawn left to right only)")
    return why, out


# ================================================================================================ the schema: the planner's text
EXAMPLES = [
    ({"type": TYPE, "v": 1, "beat": "number", "title": "THE PRICE DROP",
      "items": [{"kind": "stat", "value": "11.2", "prefix": "$", "suffix": "M", "label": "FIRST ASKING PRICE", "at_word": "11.2"},
                {"kind": "stat", "value": "8.45", "prefix": "$", "suffix": "M", "label": "SOLD FOR", "at_word": "8.45"}]},
     "12.4 | [number] She was listed at 11.2 million dollars and sold for 8.45 million."),
    ({"type": TYPE, "v": 1, "beat": "quote",
      "items": [{"kind": "quote", "text": "We were never going to make it to shore", "by": "the captain", "at_word": "never"}]},
     '48.0 | [quote] The captain later wrote: "We were never going to make it to shore."'),
    ({"type": TYPE, "v": 1, "beat": "number",
      "items": [{"kind": "chart", "type": "bar", "values": [41, 51, 63], "labels": ["N41", "N51", "N63"], "at_word": "three"}]},
     "95.6 | [number] Three models came out of those molds: the 41, the 51 and the 63."),
]


def _example(sc, style=None):
    return json.loads(json.dumps(sc))


def spec_text(style=None):
    """the planner's text for a style's scenes, generated from ITEMS / LIMITS (+ the examples, each checked here first) - the
    plan names the interpreter itself (TYPE: a "<style>_scene" a member's style may own would skip every check)"""
    for sc, _ in EXAMPLES:
        r = check(_example(sc, style))
        if not r["ok"]:
            raise SceneError(f"an example of the scene spec does not pass its own check: {r['why'][:2]}")
    kinds = "\n".join(f"  beat \"{d['beat']}\": " + d["say"] for d in ITEMS.values())
    ex = "\n".join(f"  line {line}\n  -> \"template\": {json.dumps(_example(sc, style))}" for sc, line in EXAMPLES)
    return (f"\n\nSCENES - this style draws its own animated scenes (spec v{V}). A line tagged [number] or [quote] after its time MAY "
            f"get a scene as its shot's \"template\" (instead of another template), when that number / quote is the point of the "
            f"line:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": \"number\" | \"quote\", \"title\": \"<optional, up to "
            f"{LIMITS['title']} characters>\", \"items\": [{LIMITS['items'][0]}-{LIMITS['items'][1]} items; a quote beat: exactly {LIMITS['quote_items']}]}}\n"
            f"The items of each beat:\n{kinds}\n"
            f"Rules: only these keys (a scene with any other key is dropped); every number and every quote must be SAID in that "
            f"shot's own lines (a quote word for word - only the words said, never the narration that reports them: 'she tells him ...', '... he said'; a number in a title or a label too); at_word = one word of that shot's line where the item appears; text never "
            f"holds < > ` \\ {{ }}; at most one scene every ~8 seconds; the shot keeps its own footage search (the scene is drawn over "
            f"it).\nExamples:\n{ex}\n") + (_place_text(style) if place_on() else "") + (_list_text(style) if list_on() else "") \
        + (_timeline_text(style) if timeline_on() else "") + (_versus_text(style) if versus_on() else "") \
        + (_explain_text(style) if explain_on() else "")


def _place_text(style=None):
    """(RI3 SC3) the place beat's part of the planner's text (only while place_on()) - its example checked first"""
    sc, line = PLACE_EXAMPLE
    try:                                                 # (unit 2b: a map file missing / damaged on this PC - the example fails
        r = check(_example(sc, style))                   #  its own check: no place part, the planner's text never fails over it)
    except Exception:                                    # noqa: BLE001
        return ""
    if not r["ok"]:
        return ""
    kinds = "\n".join("  " + d["say"] for d in PLACE_ITEMS.values())
    return (f"PLACES: a line tagged [place] MAY get a place scene - the studio's own map, its countries lit, up to {PLACE_PINS} "
            f"regions named:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": \"place\", \"title\": \"<optional>\", \"items\": "
            f"[{PLACE_COUNTRIES[0]}-{PLACE_COUNTRIES[1]} countries, 0-{PLACE_PINS} regions]}}\nIts items:\n{kinds}\n"
            f"Rules: names only, as said in that shot's lines, the items in the order they are said - never a town, coordinates, a "
            f"file or a picture; a region needs its country among the items (a region said names its country: Texas -> United "
            f"States); a name that is as often a person's or a word (Georgia, Washington, Victoria, Jordan) only where the line makes "
            f"it the place (Washington State, or its country said); never a place inside a ship's, an airline's or a sea's name "
            f"(USS Texas, Air India, the Gulf of Mexico); countries far apart (the USA and Japan) never share one map.\nExample:\n  line {line}\n  -> \"template\": {json.dumps(_example(sc, style))}\n")


def _timeline_text(style=None):
    """(RI3 R2b) the timeline beat's part of the planner's text (only while timeline_on()) - its example checked first"""
    sc, line = TIMELINE_EXAMPLE
    try:
        r = check(_example(sc, style))
    except Exception:                                    # noqa: BLE001
        return ""
    if not r["ok"]:
        return ""
    kinds = "\n".join("  " + d["say"] for d in TIMELINE_ITEMS.values())
    return (f"TIMELINES: a line tagged [timeline] MAY get a timeline scene - the dates the line says, one event each, each coming in "
            f"on the word it is said on, along one axis:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": \"timeline\", \"title\": "
            f"\"<optional>\", \"items\": [{LIMITS['items'][0]}-{LIMITS['items'][1]} events]}}\nIts items:\n{kinds}\n"
            f"Rules: a date as said (its digits said; never a date worked out), a caption word for word as said in that shot's lines - "
            f"a word may be left out, never one added, moved, summarised or translated; its at_word one of its own words (the year "
            f"as said, mostly); the events in the order they are said - never sorted.\nExample:\n  line {line}\n  -> \"template\": "
            f"{json.dumps(_example(sc, style))}\n")


def _explain_text(style=None):
    """(RI3 R2d) the explain beat's part of the planner's text (only while explain_on()) - its example checked first"""
    sc, line = EXPLAIN_EXAMPLE
    try:
        r = check(_example(sc, style))
    except Exception:                                    # noqa: BLE001
        return ""
    if not r["ok"]:
        return ""
    kinds = "\n".join("  " + d["say"] for d in EXPLAIN_ITEMS.values())
    return (f"EXPLAIN: a line tagged [explain] MAY get an explain scene - how one thing drives, feeds or turns another: its parts at "
            f"their own places, an arrow from one to the next as it is said:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": "
            f"\"explain\", \"title\": \"<optional>\", \"items\": [nodes / figures (2 at least) and up to {EX_ARROWS} arrows, "
            f"6 items in all, in the order said]}}\nIts items:\n{kinds}\nRules: a node's words and a figure's number as said - never "
            f"a word added; an arrow ONLY where the line says, as a fact, that one drives / feeds / turns / powers the other ('The "
            f"engine drives the gearbox', 'The tank feeds fuel to the engine', 'Fuel flows from the tank to the engine') - never a "
            f"route, a range or a change ('runs from A to B', 'went from 11 to 8 million'); listed between its two items, its at_word "
            f"a word said between them (two arrows from one item: its name said again before the second - 'The engine drives the "
            f"pump, and the engine turns the alternator'); the places x / y (0.15-0.85) never put two items over each other, an "
            f"arrow never crosses a third item.\nExample:\n  line "
            f"{line}\n  -> \"template\": {json.dumps(_example(sc, style))}\n")


def _versus_text(style=None):
    """(RI3 R2c) the versus beat's part of the planner's text (only while versus_on()) - its example checked first"""
    sc, line = VERSUS_EXAMPLE
    try:
        r = check(_example(sc, style))
    except Exception:                                    # noqa: BLE001
        return ""
    if not r["ok"]:
        return ""
    kinds = "\n".join("  " + d["say"] for d in VERSUS_ITEMS.values())
    return (f"VERSUS: a line tagged [versus] MAY get a versus scene - what something was and what it became, side by side, an arrow "
            f"between:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": \"versus\", \"title\": \"<optional>\", \"items\": [exactly "
            f"a from, then a to]}}\nIts items:\n{kinds}\n"
            f"Rules: ONE change said as a fact, the from before the to - 'dropped from X to Y', 'X, then dropped to Y', 'converted "
            f"from X to Y' - never two things compared ('X versus Y'), a range or a plan; a side is a number as said (its size said "
            f"too: 8.45 million - never $8.45T; never a bare model number or a year) or a few words said as written - never a word "
            f"added; its at_word the word it is said on.\nExample:\n  line {line}\n  -> "
            f"\"template\": {json.dumps(_example(sc, style))}\n")


def _list_text(style=None):
    """(RI3 R2a) the list beat's part of the planner's text (only while list_on()) - its example checked first"""
    sc, line = LIST_EXAMPLE
    try:
        r = check(_example(sc, style))
    except Exception:                                    # noqa: BLE001
        return ""
    if not r["ok"]:
        return ""
    kinds = "\n".join("  " + d["say"] for d in LIST_ITEMS.values())
    return (f"LISTS: a line tagged [list] MAY get a list scene - the entries the line names, one row each, each coming in on the word "
            f"it is said on:\n  {{\"type\": \"{TYPE}\", \"v\": {V}, \"beat\": \"list\", \"title\": \"<optional>\", \"items\": "
            f"[{LIMITS['items'][0]}-{LIMITS['items'][1]} rows]}}\nIts items:\n{kinds}\n"
            f"Rules: a row is one entry of the list the line says, word for word as said in that shot's lines - a word may be left "
            f"out, never one added, moved, summarised or translated (a number in it said too); its at_word one of its own words; the "
            f"rows in the order they are said.\nExample:\n  line {line}\n  -> \"template\": {json.dumps(_example(sc, style))}\n")


# ================================================================================================ HOW: the form, frozen at finish
def seed(slug):
    """the video's variation seed: sha256("rs1|" + member + "|" + slug)[:16] - member = the licence's member hash (local, no network:
    rona_license is only called), else a per-PC salt (library/scenemem/salt.txt, git-ignored). Only the seed is stored (plan.json
    "scene_seed"); nothing derived from it travels"""
    member = ""
    try:
        import rona_license as YL
        p = YL.check()
        member = YL.member_hash(p) if isinstance(p, dict) and p.get("member") else ""
    except Exception:                                    # noqa: BLE001 - (no licence read: the PC's own salt)
        member = ""
    if not member:
        member = _salt()
    return hashlib.sha256(f"rs1|{member}|{slug}".encode("utf-8")).hexdigest()[:16]


def _salt():
    """this PC's own salt (library/scenemem/salt.txt: 32 hex, git-ignored, never sent) - the variation seed with no licence member,
    and the scene memory's private key (RI3 M1). Made ONCE, atomically under its lock (two first users never make two - M1-1b: a
    second salt would re-key a video mid-way); a file that is no salt is replaced the same way -> the salt, or "no-salt" when none
    can be kept"""
    p = os.path.join(ROOT, "library", "scenemem", "salt.txt")

    def rd():
        try:
            s = open(p, encoding="utf-8").read().strip()
        except OSError:
            return None
        return s if re.fullmatch(r"[0-9a-f]{32}", s) else None
    s = rd()
    if s:
        return s
    try:
        from studio import jsonio
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with jsonio.locked(p) as lk:
            s = rd()                                     # (made meanwhile by another: that one)
            if s or not lk.held:
                return s or "no-salt"
            jsonio.write_text(p, os.urandom(16).hex())
        return rd() or "no-salt"
    except OSError:
        return "no-salt"


def _pick(vseed, shot, k, options, weights=None, prev=()):
    """one of options, seeded (gtaui.rand(vseed, shot, k)) over its weights - x0.2 for one a previous scene used"""
    from studio import gtaui as GU
    w = [max(0.0, float((weights or {}).get(o, 1.0))) * (0.2 if o in prev else 1.0) for o in options]
    tot = sum(w) or float(len(options))
    r, acc = GU.rand(vseed, shot, k) * tot, 0.0
    for o, x in zip(options, w if sum(w) else [1.0] * len(options)):
        acc += x
        if r < acc:
            return o
    return options[-1]


def _form_tfx(out, vseed, shot, sc, prev, lite):
    """(RI3 R2g-4) form()'s last key: while Text FX is on (tfx_on), the preset a scene's title / rows / dates take - "tfx",
    seeded per shot on its OWN key (no other pick moves) from TFX_LITE (lite) or TFX_SAFE (full), x0.2 for one either previous
    scene used -, added LAST (plan.json's key order); only for a scene with a title (a place scene's too), a list or a timeline,
    never under a tilting camera, none from an empty set (check_form keeps it while on, at its profile's set, never under a
    tilt; the drawer still decides per text - Text FX never refuses a scene). The planner never names one. Off: out as it
    came, byte for byte. (2026-11-27, the variety) only from the presets its texts afford (_tfx_affords: one over TFX_TWEENS
    would leave its title plain at the draw), in the set's order - each affords them: the same pick as from the whole set;
    none does: the set as it is"""
    if not tfx_on() or out.get("camera") == "tilt":
        return out
    t, opts = sc.get("title"), TFX_LITE if lite else TFX_SAFE
    if opts and ((isinstance(t, str) and t.strip()) or sc.get("beat") in ("list", "timeline")):
        opts = tuple(p for p in opts if _tfx_affords(p, sc)) or opts
        out["tfx"] = _pick(vseed, shot, "tfx", opts, None, [p.get("tfx") for p in prev])
    return out


def _tfx_affords(pid, sc):
    """(2026-11-27, the Text FX variety - the owner's yes) whether a scene's texts afford preset pid within TFX_TWEENS, as
    _tfx_plan counts them: its title, as ONE line (exact for a letter / word / root cost; a line cost - ks34, ks15 - at most a
    line off, never near the budget), else - no title - a list's rows / a timeline's dates, all of them, TFX_UNITS at most.
    A preset over it leaves the title plain at the draw (a 17-letter title is 51 tweens in ks21 / ks28): form() never
    picks it"""
    t = sc.get("title")
    if isinstance(t, str) and t.strip():
        return _tfx_cost(pid, [t.strip()]) <= TFX_TWEENS
    items = [i for i in sc.get("items") or [] if isinstance(i, dict)]
    texts = ([str(i.get("text") or "") for i in items if i.get("kind") == "row"] if sc.get("beat") == "list" else
             [str(i.get("date") or "") for i in items if i.get("kind") == "event"] if sc.get("beat") == "timeline" else [])
    return bool(texts) and len(texts) <= TFX_UNITS and sum(_tfx_cost(pid, [s]) for s in texts) <= TFX_TWEENS


def form(vseed, shot, sc, prev=(), lite=True, weights=None, footage=True):
    """HOW a checked scene is drawn - frozen at finish into its template's "form" (the render reads plan.json only): each choice
    seeded per shot over the kit's weights (x0.2 for a form either previous scene used); lite (under 12 GB or no NVIDIA): a held
    camera, no glow; no footage of its own: the stage, never a dim over nothing; (RI3 R2g-4) while Text FX is on, its preset
    "tfx" too, the last key (_form_tfx)"""
    prev = [p for p in prev if isinstance(p, dict)]
    items = [i for i in sc.get("items") or [] if isinstance(i, dict)]
    kinds = {i.get("kind") for i in items}
    n = len(items)
    wt = weights or {}
    if sc.get("beat") == "place":                     # (RI3 SC3: the map IS its picture - centre, a held camera; its entrance
        out_ = {"layout": "centre", "camera": "still", "backdrop": "map", "profile": "lite" if lite else "full",   # seeded)
                "entrance": _pick(vseed, shot, "entrance", ("rise", "wipe", "pop"), wt.get("entrance"),
                                  [p.get("entrance") for p in prev]),
                "dim": round(DIM[0] + (DIM[1] - DIM[0]) * _pick(vseed, shot, "dim", (0.3, 0.45, 0.6)), 2)}
        return _form_tfx(out_, vseed, shot, sc, prev, lite)   # (RI3 R2g-4: a place scene's title takes Text FX too)
    if sc.get("beat") == "list":                      # (RI3 R2a: a column of rows - beside the picture's subject or across it;
        lays = LIST_LAYOUTS                           #  its entrances rise / wipe / pop: a row never counts nor draws)
    elif sc.get("beat") == "timeline":                # (RI3 R2b: one axis across the middle - its dates never count up)
        lays = ("centre",)
    elif sc.get("beat") == "versus":                  # (RI3 R2c: side by side, an arrow between - its numbers never count up)
        lays = ("split",)
    elif sc.get("beat") == "explain":                 # (RI3 R2d: its items at their own places - its numbers never count up)
        lays = ("centre",)
    elif sc.get("beat") == "quote":
        lays = ("band", "centre", "left_third")
    elif n >= 3 or "chart" in kinds:
        lays = ("centre",)
    elif n == 2:
        lays = ("split", "centre")
    else:
        lays = ("centre", "left_third", "right_third") + (("band",) if kinds == {"stat"} else ())
    ents = ("rise", "wipe", "pop") + (("count",) if kinds == {"stat"} else ("draw",) if kinds <= {"gauge", "chart"} else ())
    wt = weights or {}
    out_ = {"layout": _pick(vseed, shot, "layout", lays, wt.get("layout"), [p.get("layout") for p in prev]),
            "entrance": _pick(vseed, shot, "entrance", ents, wt.get("entrance"), [p.get("entrance") for p in prev]),
            "camera": "still" if lite else _pick(vseed, shot, "camera", FORMS["camera"], wt.get("camera"), [p.get("camera") for p in prev]),
            "backdrop": "footage" if footage else _pick(vseed, shot, "backdrop", ("stage", "plain"), wt.get("backdrop")),
            "dim": round(DIM[0] + (DIM[1] - DIM[0]) * _pick(vseed, shot, "dim", (0.3, 0.45, 0.6)), 2),
            "profile": "lite" if lite else "full"}
    return _form_tfx(out_, vseed, shot, sc, prev, lite)   # (RI3 R2g-4: its Text FX preset last - only while Text FX is on)


def check_form(fm, sc):
    """the frozen form as the render reads it: each enum known, dim within DIM - else this default (a hand-written plan): centre,
    each item's own entrance, a held camera over its own footage, lite. (RI3 R2f-4) Its "tfx" (Text FX) only when tfx_on(), a
    preset its profile may draw (TFX_LITE / TFX_SAFE) and no tilt camera - else none: no Text FX"""
    fm = fm if isinstance(fm, dict) else {}
    out = {"layout": "centre", "entrance": "count", "camera": "still", "backdrop": "footage", "dim": 0.35, "profile": "lite"}
    for k in ("layout", "entrance", "camera", "backdrop", "profile"):
        if fm.get(k) in FORMS[k]:
            out[k] = fm[k]
    d = num(fm.get("dim"))
    if d is not None and DIM[0] <= d <= DIM[1]:
        out["dim"] = round(d, 2)
    if out["profile"] == "lite":
        out["camera"] = "still"
    if isinstance(sc, dict) and sc.get("beat") == "place":   # (RI3 SC3: a place scene's map, centre, held - whatever was written;
        out.update(backdrop="map", layout="centre", camera="still",   # "map" on any other beat is no FORMS backdrop: its default;
                   entrance=out["entrance"] if out["entrance"] in ("rise", "wipe", "pop") else "rise")   # unit 3b: its 3 entrances)
    if isinstance(sc, dict) and sc.get("beat") == "list":    # (RI3 R2a: a list's own layouts and entrances - whatever was written)
        out.update(layout=out["layout"] if out["layout"] in LIST_LAYOUTS else "centre",
                   entrance=out["entrance"] if out["entrance"] in ("rise", "wipe", "pop") else "rise")
    if isinstance(sc, dict) and sc.get("beat") == "timeline":   # (RI3 R2b: its axis across the middle, its 3 entrances)
        out.update(layout="centre", entrance=out["entrance"] if out["entrance"] in ("rise", "wipe", "pop") else "rise")
    if isinstance(sc, dict) and sc.get("beat") == "versus":     # (RI3 R2c: side by side, its 3 entrances - never a count-up)
        out.update(layout="split", entrance=out["entrance"] if out["entrance"] in ("rise", "wipe", "pop") else "rise")
    if isinstance(sc, dict) and sc.get("beat") == "explain":    # (RI3 R2d: its items at their own places, its 3 entrances)
        out.update(layout="centre", entrance=out["entrance"] if out["entrance"] in ("rise", "wipe", "pop") else "rise")
    tfx = fm.get("tfx")                                  # (RI3 R2f-4: Text FX - a preset proven for its profile, never under a
    if tfx_on() and isinstance(tfx, str) and tfx in (TFX_LITE if out["profile"] == "lite" else TFX_SAFE) \
            and out["camera"] != "tilt":                 #  tilt, only with the switch on; none: no Text FX. The key LAST:
        out["tfx"] = tfx                                 #  plan.json's key order)
    return out


# ================================================================================================ drawing
_SPOTS = {
    "centre": {1: [(0.5, 0.52)], 2: [(0.33, 0.52), (0.67, 0.52)], 3: [(0.2, 0.52), (0.5, 0.52), (0.8, 0.52)]},
    "left_third": {1: [(0.28, 0.52)], 2: [(0.28, 0.36), (0.28, 0.7)], 3: [(0.28, 0.28), (0.28, 0.52), (0.28, 0.76)]},
    "right_third": {1: [(0.72, 0.52)], 2: [(0.72, 0.36), (0.72, 0.7)], 3: [(0.72, 0.28), (0.72, 0.52), (0.72, 0.76)]},
    "split": {1: [(0.5, 0.52)], 2: [(0.3, 0.52), (0.7, 0.52)], 3: [(0.25, 0.4), (0.75, 0.4), (0.5, 0.74)]},
    "band": {1: [(0.5, 0.72)], 2: [(0.33, 0.74), (0.67, 0.74)], 3: [(0.2, 0.74), (0.5, 0.74), (0.8, 0.74)]},
}


def spots(layout, n):
    """the items' (x, y) 0-1 for a layout - more than 3 items: two rows across the frame"""
    lay = _SPOTS.get(layout) or _SPOTS["centre"]
    if n in lay:
        return list(lay[n])
    top = (n + 1) // 2
    return ([((k + 0.5) / top, 0.38) for k in range(top)] + [((k + 0.5) / (n - top), 0.72) for k in range(n - top)])


def _slots(pts, box=None):
    """each item's room (w, h: 0-1 of the frame) from its layout's spots: two items whose middles lie further apart across than
    down share the gap across, else the gap down; never past the frame's edge; alone: most of the frame. Each item is sized to its
    room (RI3 SC1b: a chart / gauge / 3 long stats overlapped) - draw_layer refuses a scene whose items still would"""
    b = box or (0.0, 0.04, 1.0, 0.96)                    # (RI3 SC1b review: the CAMERA's safe box - DG.box, 0-1 here: an edge item
    room = [[min(0.9, 2 * min(x - b[0], b[2] - x)), min(0.8, 2 * min(y - b[1], b[3] - y))] for x, y in pts]   # is never pulled in)
    for i, (xi, yi) in enumerate(pts):
        for j in range(i + 1, len(pts)):
            dx, dy = abs(xi - pts[j][0]), abs(yi - pts[j][1])
            a = 0 if dx >= dy else 1
            room[i][a] = min(room[i][a], dx if a == 0 else dy)
            room[j][a] = min(room[j][a], dx if a == 0 else dy)
    return [(max(0.05, w), max(0.05, h)) for w, h in room]


def _gsize(room, label):
    """a gauge's size (the Diagram's: its dial R = size * H / 2 + 40 px, its reading + label under it) inside its room - the
    Diagram's 0.3 at most, 0.15 at least"""
    from studio import diagram as DG
    r = min(0.47 * room[0] * DG.W, 0.47 * room[1] * DG.H)  # (its dial above its middle, in its half room - RI3 SC1b review)
    return max(0.15, min(0.3, (r - 40) * 2 / DG.H))


def _quote(D, k, e, t):
    """a quote, word for word: display text in curly quotes, wrapped inside the camera's box at its layout's width (3 lines at most,
    its size down to 40 px), its "by" under it; its entrance from e["_ent"] (rise / wipe / pop)"""
    from studio import diagram as DG
    lk, (x0, y0, x1, y1) = D.lk, D.box
    text, by = f"“{e['text']}”", e.get("by") or ""
    avail = max(200.0, min(x1 - x0, DG.W * float(e.get("w") or 0.62)))
    fs, lines = 72, _qlines(lk, text, 72, avail)
    while fs > 40 and (lines is None or len(lines) > 3):
        fs -= 4
        lines = _qlines(lk, text, fs, avail)
    if lines is None or len(lines) > 4:                  # (its lines broken HERE, measured as drawn: the browser never
        raise SceneError("the quote is too long for its place")   # re-wraps it when a face arrives - RI3 SC1 review)
    n = len(lines)
    ht = n * fs * 1.15
    bh = ht + (58 if by else 0)
    x, y = float(e["x"]) * DG.W, float(e["y"]) * DG.H
    L, T = max(x0, min(x1 - avail, x - avail / 2)), max(y0, min(y1 - bh, y - bh / 2))
    ink, a = lk["ink"], lk["accent"]
    org = f' style="transform-origin:{L + avail / 2:.0f}px {T + bh / 2:.0f}px"' if e.get("_ent") == "pop" else ""
    h = (f'<div class="rdz-el rdz-e{k} rdz-quote"{org}><div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;'
         f'width:{avail:.0f}px;font-size:{fs}px;line-height:1.15;color:{ink};font-weight:800;white-space:nowrap">'
         + "<br>".join(DG.esc(x) for x in lines) + '</div>'
         + (f'<div class="rdz-txt rdz-qb{k}" style="position:absolute;left:{L:.0f}px;top:{T + ht + 16:.0f}px;font-size:30px;color:{a};'
            f'letter-spacing:.08em;text-transform:uppercase;white-space:nowrap">— {DG.esc(by)}</div>' if by else "") + '</div>')
    D.mark(k, L, T, L + avail, T + bh)
    DG._appear(D, k, e.get("_ent") or "rise", t, (L, T, L + avail, T + bh))
    if by:
        D.tw(f".rdz-qb{k}", {"opacity": 0, "x": -16}, {"opacity": 1, "x": 0}, t + 0.45, 0.4)
    return h, (L + avail / 2, T + bh / 2)


def _qlines(lk, text, px, avail):
    """a quote's lines at px inside avail px - whole words, measured in its display face as drawn (upper=False); None when one
    word alone is wider"""
    from studio import diagram as DG
    out, cur = [], ""
    for w in text.split():
        if DG.text_px(lk, w, px, lk["display"], 800, 0, False) > avail:
            return None
        t = f"{cur} {w}" if cur else w
        if cur and DG.text_px(lk, t, px, lk["display"], 800, 0, False) > avail:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def _list_elements(sc, fm, lk):
    """(RI3 R2a) a list scene's rows as ONE column: one size for every row (LIST_FS - the largest at which each row takes 2 lines at
    most, whole words, measured in the look's own display face as drawn: the browser never re-wraps them), stacked in their order
    with a gap, beside the subject (left / right third) or across the middle, inside the camera's box and under the title -> one
    element per row: {"kind": "row", "text", "lines", "fs", "x" / "y" (0-1: its top-left), "w" (0-1: the column's width), "_ent"}.
    A list that cannot fit: SceneError (the shot keeps its footage). (RI3 R2g-1) A form with Text FX (fm "tfx") whose rows can
    take it (_tfx_can: _tfx_plan's rule, the word times aside): each row broken at (avail - its mark) / TFX_SLACK and the
    column its mark + TFX_SLACK x its widest line - a preset's letters, each its own box, lose the face's kerning; rows that
    cannot take it, or a list that fits only without the slack: measured as before, each row "_noslack" (_tfx_plan keeps them
    plain - Text FX never refuses a scene) (no Text FX: x 1.0, the same floats)"""
    from studio import diagram as DG
    rows = [str(it["text"]).strip() for it in sc["items"]]
    bad = _bad_letter(rows, _face_cmap(lk))              # (R2a-2: every letter drawn in the look's own face - never the browser's
    if bad is not None:                                  #  fallback, wider than measured: a CJK / fullwidth row ran off its column)
        raise SceneError(f"a row holds a letter its face does not draw (U+{ord(bad):04X})")
    x0, y0, x1, y1 = DG.box(fm["camera"])
    top = _under_title(sc, lk, y0)
    cx = {"left_third": 0.28, "right_third": 0.72}.get(fm["layout"], 0.5) * DG.W
    avail = min(x1 - x0, DG.W * (0.62 if fm["layout"] == "centre" else 0.4))
    mk = 34.0                                            # (each row's mark: 10 px, then 24 px before its words)
    ent = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else "rise"
    tx = _tfx_can(sc, fm, lk, rows)                      # (RI3 R2g-1 review: the slack only where the rows CAN take
    for sl, plain in (((TFX_SLACK, False), (1.0, True)) if tx else ((1.0, True),)):   # Text FX - _tfx_can -,
        #                                                  then without it: drawn as before, its rows plain - Text FX
        #                                                  never refuses a scene)
        for fs in range(LIST_FS[0], LIST_FS[1] - 1, -4):
            lines = [_rlines(lk, r, fs, (avail - mk) / sl) for r in rows]
            if any(ln is None or not ln or len(ln) > 2 for ln in lines):
                continue
            gap = max(14.0, 0.38 * fs)
            hs = [len(ln) * fs * 1.12 for ln in lines]
            tot = sum(hs) + gap * (len(rows) - 1)
            if tot > y1 - top:
                continue
            wmax = mk + sl * max(DG.text_px(lk, x, fs, lk["display"], 800, 0.02, True) for ln in lines for x in ln)
            L = max(x0, min(x1 - wmax, cx - wmax / 2))
            T = max(top, min(y1 - tot, 0.52 * DG.H - tot / 2))
            out = []
            for r, ln, h in zip(rows, lines, hs):
                out.append({"kind": "row", "text": r, "lines": ln, "fs": fs, "x": L / DG.W, "y": T / DG.H,
                            "w": wmax / DG.W, "_ent": ent})
                if fm.get("tfx") and plain:          # (measured without the slack: _tfx_plan keeps its rows
                    out[-1]["_noslack"] = True       #  plain)
                T += h + gap
            return out
    raise SceneError("the list is too long for its place")


def _under_title(sc, lk, y0):
    """(RI3 R2a-2) where a scene's own items may start under its title - draw_layer's .rdz-title: 66 px from the top, its lines of
    66 px at 1.05 (a long one wraps to 2 lines in the browser: measured here, 6 % kept for the browser's own measure), its bar 14 +
    8 px, then 28 px of air -> px; y0 (the camera box's top) when there is no title"""
    from studio import diagram as DG
    t = sc.get("title")
    if not t:
        return y0
    tl = 1 if DG.text_px(lk, t, 66, lk["display"], 900, 0.02, True) <= 0.94 * (DG.W - 96) else 2
    return max(y0, 66 + tl * 66 * 1.05 + 22 + 28)


def _tfx_text_ok(s):
    """(RI3 R2f-4) a text Text FX may split into letters (one inline-block span each): not blank, nothing _text_bad refuses, and
    every character (composed first: NFC) a letter or mark of the Latin, Greek or Cyrillic script (by its Unicode name), an ASCII
    digit, a space, punctuation of no right-to-left class or a symbol _text_bad lets through (° © ® ™, $ € + ...) - never a
    right-to-left, joined or other script (a span a letter breaks its shaping) nor a wide letter -> bool (False: drawn plain)"""
    if not isinstance(s, str) or not s.strip() or _text_bad(s):
        return False
    for ch in unicodedata.normalize("NFC", s):
        cat = unicodedata.category(ch)
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            return False
        if cat[0] in "LM":
            good = unicodedata.name(ch, "").startswith(("LATIN", "GREEK", "CYRILLIC"))
        elif cat[0] == "P":
            good = unicodedata.bidirectional(ch) not in ("R", "AL", "AN")
        elif cat[0] == "S":
            good = _text_bad(ch) is None
        else:
            good = ch == " " or ch in "0123456789"
        if not good:
            return False
    return True


def _tfx_esc(s):
    """(RI3 R2f-4) a text as textfx.split_html draws it, letter for letter: its "|" (a new line there) and "*" (an accent word)
    escaped - a backslash or a line break, the only other characters split_html reads, never pass _text_bad"""
    return str(s).replace("|", "\\|").replace("*", "\\*")


def _tfx_cost(pid, lines):
    """(RI3 R2f-4) the tweens a Text FX unit adds at run time (the page's own tween count cannot see them): its letters, words and
    lines (.ch / .wd / .ln of split_html, as drawn) and its root, each times TFX_COST[pid] - a preset with no known cost: 10**6
    (never drawn)"""
    c = TFX_COST.get(pid) if isinstance(pid, str) else None
    if not (isinstance(c, tuple) and len(c) == 4):
        return 10 ** 6
    from studio import textfx as TF
    h = TF.split_html("|".join(_tfx_esc(x) for x in lines))
    n = (h.count('<span class="ch'), h.count('<span class="wd'), h.count('<span class="ln"'), 1)
    return sum(k * m for k, m in zip(c, n))


def _title_lines(lk, title):
    """(RI3 R2f-4) a title's lines for Text FX, as draw_layer's .rdz-title draws it (66 px, the display face at 900, .02 em, UPPER
    CASE): ONE line by _under_title's rule (0.94 x (W - 96): 6 % kept for the browser's own measure), else the greedy break into
    2 lines, each inside that width (a title split into letters is never re-wrapped by the browser) -> [line, ...], or None (the
    title stays plain)"""
    from studio import diagram as DG
    ws = str(title or "").split()
    if not ws:
        return None
    cap = 0.94 * (DG.W - 96)
    wd = lambda s: DG.text_px(lk, s, 66, lk["display"], 900, 0.02, True)   # noqa: E731
    if wd(" ".join(ws)) <= cap:
        return [" ".join(ws)]
    k = 1
    while k < len(ws) and wd(" ".join(ws[:k + 1])) <= cap:
        k += 1
    a, b = " ".join(ws[:k]), " ".join(ws[k:])
    return [a, b] if b and wd(a) <= cap and wd(b) <= cap else None


def _tfx_title_lines(lk, title):
    """(the Text FX release, 2026-11-27 - its review) a title's lines for Text FX (_title_lines) only when the look's display face
    draws every letter of it at 900 (_bad_letter over _face_cmap, as a list's rows are checked): a Greek or Cyrillic title in a face
    of Latin letters only is measured in that face's empty boxes while the browser draws the fallback face's - its letters, never
    re-wrapped, could run off the frame -> [line, ...], or None (the title stays plain: wrapped by the browser, as before)"""
    if _bad_letter([title], _face_cmap(lk, None, 900)) is not None:
        return None
    return _title_lines(lk, title)


def _tfx_can(sc, fm, lk, texts):
    """(RI3 R2g-1 review) whether a list's rows / a timeline's dates (texts) can take their form's Text FX - _tfx_plan's rule
    as far as it is known before they are measured: fm's preset, each text _tfx_text_ok, the title counted as _tfx_plan counts
    it (its lines known - _tfx_title_lines - and its own tweens within TFX_TWEENS, else plain), TFX_UNITS and TFX_TWEENS in all,
    each text as ONE line (exact for a letter / word / root cost; a line cost - ks34, ks15 - never comes near the budget here).
    Never the word times (_tfx_plan's own): one verdict at plan time (_fits) and at the render -> bool (False: as before)"""
    pid = fm.get("tfx")
    if not pid or len(texts) > TFX_UNITS or not all(_tfx_text_ok(s) for s in texts):
        return False
    t = sc.get("title") or ""
    tl = _tfx_title_lines(lk, t) if _tfx_text_ok(t) else None
    tc = _tfx_cost(pid, tl) if tl else 0
    if tc > TFX_TWEENS:                                  # (its title alone over the budget: plain in _tfx_plan)
        tl, tc = None, 0
    return len(texts) + (1 if tl else 0) <= TFX_UNITS and tc + sum(_tfx_cost(pid, [s]) for s in texts) <= TFX_TWEENS


def _tfx_unit(D, uid, lines, pid, t, lh, fx):
    """(RI3 R2f-4) one Text FX unit at t (clamped as D.tw clamps): its lines split into letters (textfx.split_html: the root #uid,
    a line-height lh and nothing else - its letters take the drawer's face, size, colour, tracking and case), its preset QUEUED on
    the page's own tl (textfx.queue_js, dur TFX_IN / 0.45 = 2.0 s: the page hook plays it once the fonts loaded) and a marker over
    its IN (textfx.marker_js: Fast export captures those frames, never holds them); fx (reaper_scene's) counts it - units, cost,
    list += {id, lines, t, end, cost} -> its markup"""
    from studio import textfx as TF
    t = max(D.t0, min(float(t), D.t0 + D.dur - 0.05))
    h = TF.split_html("|".join(_tfx_esc(x) for x in lines), cls="ksfx", eid=uid, style=f"line-height:{lh:g}")
    D.js.append(TF.queue_js(uid, pid, t, TFX_IN / 0.45, {}))
    D.js.append(TF.marker_js(t, TFX_IN + TF.MARK_PAD))
    c = _tfx_cost(pid, lines)
    fx["units"] += 1
    fx["cost"] += c
    fx["list"].append({"id": uid, "lines": list(lines), "t": round(t, 3), "end": round(t + TFX_IN, 3), "cost": c})
    return h


def _face_cmap(lk, fam=None, weight=800):
    """(RI3 R2a-2) the code points the look's display face (or `fam`) draws at `weight` (gtaui._cmap of its file), or None when that
    cannot be read (no fontTools, no file: every letter counts as the face's own - gtaui's own rule)"""
    try:
        from studio import diagram as DG, gtaui as GU
        f = DG.face_file(lk, fam or lk["display"], weight)
        return GU._cmap(os.path.join(DG.FONTS, f)) if f else None
    except Exception:                                    # noqa: BLE001
        return None


def _bad_letter(texts, cm):
    """(RI3 R2a-3) the first letter of these texts (as drawn: upper case) the face cannot draw - by its code points (cm: _face_cmap);
    none known (no fontTools): a wide / fullwidth letter, or a letter of no Latin, Greek or Cyrillic script -> it, or None"""
    for s in texts:
        for ch in str(s).upper():
            if ch.isspace():
                continue
            if cm:
                if ord(ch) not in cm:
                    return ch
            elif unicodedata.east_asian_width(ch) in ("W", "F") or (
                    unicodedata.category(ch).startswith("L") and not unicodedata.name(ch, "").startswith(("LATIN", "GREEK", "CYRILLIC"))):
                return ch
    return None


def _aw_in(aw, text):
    """(RI3 R2a-2) an item's at_word is one of its OWN words as the render reads words (tplsync._norm; a hyphen or a slash splits
    them): the same word, or the start of one (3 letters at least - R2a-3: "th" started "then" / "three")"""
    from studio import tplsync as TS
    a = TS._norm(aw)
    ws = [TS._norm(w) for w in re.split(r"[\s\-\u2010-\u2015/]+", str(text)) if w]
    return bool(a) and " " not in a and any(w == a or (len(a) >= 3 and w.startswith(a)) for w in ws)


def _rlines(lk, text, px, avail):
    """(RI3 R2a) a row's lines at px inside avail px - whole words, measured UPPER CASE in the display face as drawn (800, .02 em);
    None when one word alone is wider"""
    from studio import diagram as DG
    out, cur = [], ""
    for w in text.split():
        if DG.text_px(lk, w, px, lk["display"], 800, 0.02, True) > avail:
            return None
        t = f"{cur} {w}" if cur else w
        if cur and DG.text_px(lk, t, px, lk["display"], 800, 0.02, True) > avail:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def _wlines(lk, text, px, avail, fam, weight, ls):
    """(RI3 R2b) a text's lines at px inside avail px - whole words, measured UPPER CASE in `fam` at `weight`, `ls` em letter-spacing,
    as drawn; None when one word alone is wider"""
    from studio import diagram as DG
    out, cur = [], ""
    for w in str(text).split():
        if DG.text_px(lk, w, px, fam, weight, ls, True) > avail:
            return None
        t = f"{cur} {w}" if cur else w
        if cur and DG.text_px(lk, t, px, fam, weight, ls, True) > avail:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def _tl_elements(sc, fm, lk):
    """(RI3 R2b) a timeline scene's events on ONE axis across the middle, evenly spaced in the order they are said (never by their
    dates: years close together would overlap), each in its own column: its date in one size for all (the display face, TL_DATE_FS),
    its caption in one size for all (the text face, TL_CAP_FS, 3 lines at most), each measured as drawn - the browser never re-wraps
    them -, inside the camera's box and under the title; every letter in its face -> one element per event: {"kind": "event",
    "date", "lines" (its caption's), "x" (its column's middle, px), "col" (px), "y" (the block's top, px), "fd" / "fc" (the sizes),
    "axis" {"y", "a", "b", "xs"} (px), "n", "_ent"}. One that cannot fit: SceneError (the shot keeps its footage). (RI3
    R2g-1) A form with Text FX (fm "tfx") whose dates can take it (_tfx_can: _tfx_plan's rule, the word times aside):
    each date fits at TFX_SLACK x its measure - a preset's letters, each its own box, lose the face's kerning; dates that
    cannot take it, or that fit only without the slack: measured as before, each event "_noslack" (_tfx_plan keeps them plain)
    (no Text FX: x 1.0, the same floats)"""
    from studio import diagram as DG
    evs = sc["items"]
    n = len(evs)
    dates = [str(e["date"]).strip() for e in evs]
    caps = [str(e.get("text") or "").strip() for e in evs]
    for cm, txts in ((_face_cmap(lk), dates), (_face_cmap(lk, lk["text"], 700), caps)):
        bad = _bad_letter(txts, cm)
        if bad is not None:
            raise SceneError(f"an event holds a letter its face does not draw (U+{ord(bad):04X})")
    x0, y0, x1, y1 = DG.box(fm["camera"])
    top = _under_title(sc, lk, y0)
    col = ((x1 - 20) - (x0 + 20)) / n
    xs = [x0 + 20 + col * (k + 0.5) for k in range(n)]
    tx = _tfx_can(sc, fm, lk, dates)                     # (RI3 R2g-1 review: the slack only where the dates CAN take
    fd, plain = None, True                               #  Text FX - _tfx_can -, then without it: as before, the dates plain)
    for sl, plain in (((TFX_SLACK, False), (1.0, True)) if tx else ((1.0, True),)):
        fd = next((f for f in range(TL_DATE_FS[0], TL_DATE_FS[1] - 1, -4)
                   if all(DG.text_px(lk, d, f, lk["display"], 800, 0.02, True) * sl <= col - 24 for d in dates)), None)
        if fd is not None:
            break
    if fd is None:
        raise SceneError("a date of the timeline is too long for its place")
    fc, lines = None, None
    for f in range(TL_CAP_FS[0], TL_CAP_FS[1] - 1, -2):
        ls_ = [_wlines(lk, c, f, col - 24, lk["text"], 700, 0.04) if c else [] for c in caps]
        if all(x is not None and len(x) <= 3 for x in ls_):
            fc, lines = f, ls_
            break
    if fc is None:
        raise SceneError("a caption of the timeline is too long for its place")
    hc = max(len(x) for x in lines) * fc * 1.2
    tot = fd * 1.1 + 18 + 22 + (18 + hc if hc else 0)
    if tot > y1 - top:
        raise SceneError("the timeline is too tall for its place")
    T = max(top, min(y1 - tot, 0.54 * DG.H - tot / 2))
    axis = {"y": T + fd * 1.1 + 18 + 11, "a": xs[0] - col / 2 + 12, "b": xs[-1] + col / 2 - 12, "xs": xs}
    ent = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else "rise"
    ns = {"_noslack": True} if fm.get("tfx") and plain else {}   # (measured without the slack: plain - _tfx_plan)
    return [dict({"kind": "event", "date": d, "lines": ln, "x": x, "col": col, "y": T, "fd": fd, "fc": fc, "axis": axis,
                  "n": n, "_ent": ent}, **ns) for d, ln, x in zip(dates, lines, xs)]


def _event(D, k, e, t):
    """(RI3 R2b) a timeline's event on its own word: its piece of the axis drawn up to it (event 0 lays the whole axis in its OWN
    layer - never part of an event's box -, each piece hidden until its event draws it, the last event the tail too), its date (the
    form's entrance), its dot, its caption under the axis. (RI3 R2g-1) With its scene's Text FX (e["_tfx"]: _tfx_plan's)
    its date is the preset's letters (_tfx_unit: from t + 0.1, at its line-height 1.1) and the event only fades in (a 0.15 s
    veil); its piece of the axis, its dot and its caption as before"""
    from studio import diagram as DG
    lk = D.lk
    ink, a = lk["ink"], lk["accent"]
    ax, x, col, T = e["axis"], float(e["x"]), float(e["col"]), float(e["y"])
    fd, fc, ay = float(e["fd"]), float(e["fc"]), float(e["axis"]["y"])
    pre = ""
    if k == 0:
        cuts = [float(ax["a"])] + [float(v) for v in ax["xs"]] + [float(ax["b"])]
        pre = ('<div class="rdz-el rdz-axis">' + "".join(
            f'<i class="rdz-ax{j}" style="position:absolute;left:{cuts[j]:.0f}px;top:{ay - 3:.0f}px;width:{cuts[j + 1] - cuts[j]:.0f}px;'
            f'height:6px;border-radius:3px;background:{DG.rgba(ink, .45)};transform-origin:0 50%"></i>' for j in range(len(cuts) - 1))
            + '</div>')
    w, cap = col - 24, e.get("lines") or []
    L = x - w / 2
    bot = ay + 11 + (18 + len(cap) * fc * 1.2 if cap else 0)
    org = f' style="transform-origin:{x:.0f}px {(T + bot) / 2:.0f}px"' if e.get("_ent") == "pop" else ""
    fx = e.get("_tfx")                                   # (RI3 R2g-1: its date in its scene's Text FX - _tfx_plan's choice)
    day = DG.esc(e["date"]) if fx is None else _tfx_unit(D, f"{D.eid}x{k}", [e["date"]], fx["pid"], t + 0.1, 1.1, fx)
    h = (pre + f'<div class="rdz-el rdz-e{k} rdz-event"{org}>'
         f'<div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;width:{w:.0f}px;font-size:{fd:.0f}px;'
         f'line-height:1.1;color:{a};font-weight:800;letter-spacing:.02em;text-transform:uppercase;white-space:nowrap;'
         f'text-align:center">{day}</div>'
         f'<i class="rdz-tdot{k}" style="position:absolute;left:{x - 11:.0f}px;top:{ay - 11:.0f}px;width:22px;height:22px;'
         f'border-radius:50%;background:{a};box-shadow:0 0 0 6px {DG.rgba(a, .25)}"></i>'
         + (f'<div class="rdz-txt rdz-tcap{k}" style="position:absolute;left:{L:.0f}px;top:{ay + 29:.0f}px;width:{w:.0f}px;'
            f'font-size:{fc:.0f}px;line-height:1.2;color:{ink};font-weight:700;letter-spacing:.04em;text-transform:uppercase;'
            f'white-space:nowrap;text-align:center">' + "<br>".join(DG.esc(x_) for x_ in cap) + '</div>' if cap else "")
         + '</div>')
    D.mark(k, L, T, L + w, bot)
    D.tw(f".rdz-ax{k}", {"scaleX": 0}, {"scaleX": 1}, t, 0.3, "power2.out")
    if fx is None:
        DG._appear(D, k, e.get("_ent") or "rise", t + 0.1, (L, T, L + w, bot))
    else:                                                # (its date's letters come in by the preset: the event only fades in)
        D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t + 0.1, 0.15, "none")
    D.tw(f".rdz-tdot{k}", {"scale": 0}, {"scale": 1}, t + 0.25, 0.35, "back.out(2.2)")   # (R2b-2: once its piece is there)
    if cap:
        D.tw(f".rdz-tcap{k}", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, t + 0.3, 0.4)
    if k == int(e["n"]) - 1:
        D.tw(f".rdz-ax{k + 1}", {"scaleX": 0}, {"scaleX": 1}, t + 0.3, 0.3, "power2.out")
    return h, (x, (T + bot) / 2)


def _vs_shown(it):
    """(RI3 R2c) what a versus side shows as its big text: a number as it ENDS in the page's language (the Diagram's own _num_parts /
    _fmt_end - never a count-up), its prefix / suffix kept; or its words"""
    from studio import diagram as DG
    if it.get("value") is not None:
        v = it["value"] if isinstance(it["value"], str) else DG._num(it["value"])   # (R2c-2: 8 draws "8", never "8.0")
        parts = DG._num_parts(v, it.get("prefix") or "", it.get("suffix") or "")
        return DG._fmt_end(parts) if parts else f"{it.get('prefix') or ''}{v}{it.get('suffix') or ''}"
    return str(it.get("text") or "").strip()


def _vs_elements(sc, fm, lk):
    """(RI3 R2c) a versus scene's two sides, side by side with an arrow's lane between them: ONE size for both big texts (the display
    face at 900, 150 px down to 64 px - the widest fits its half), ONE size for both labels (the text face, 32 px down to 20 px, 2
    lines at most), measured as drawn, under the title, inside the camera's box; every letter in its face -> two elements {"kind":
    "from" / "to", "shown", "lines", "fs", "lfs", "x" (its room's middle, px), "w", "y" (the block's top, px), "arrow" (x from, x to,
    y - px), "_ent"}; SceneError when it cannot fit"""
    from studio import diagram as DG
    its = sc["items"]
    shown = [_vs_shown(it) for it in its]
    labs = [str(it.get("label") or "").strip() for it in its]
    for cm, txts in ((_face_cmap(lk, None, 900), shown), (_face_cmap(lk, lk["text"], 700), labs)):
        bad = _bad_letter(txts, cm)
        if bad is not None:
            raise SceneError(f"a side holds a letter its face does not draw (U+{ord(bad):04X})")
    x0, y0, x1, y1 = DG.box(fm["camera"])
    top = _under_title(sc, lk, y0)
    cx = (x0 + x1) / 2
    w = (x1 - x0) / 2 - VS_LANE / 2 - 10
    xs = [x0 + 10 + w / 2, x1 - 10 - w / 2]
    fs = 150.0
    wv = max(DG.text_px(lk, s, fs, lk["display"], 900, 0.0, True) for s in shown)
    if wv > w:
        fs = fs * w / wv
    if fs < 64:
        raise SceneError("a side of the versus is too long for its place")
    fs = float(int(fs))
    lfs, lines = None, None
    for f in range(32, 19, -2):
        ls_ = [_wlines(lk, s, f, w, lk["text"], 700, 0.12) if s else [] for s in labs]
        if all(x is not None and len(x) <= 2 for x in ls_):
            lfs, lines = float(f), ls_
            break
    if lfs is None:
        raise SceneError("a label of the versus is too long for its place")
    hl = max(len(x) for x in lines) * lfs * 1.2
    tot = fs + (14 + hl if hl else 0)
    if tot > y1 - top:
        raise SceneError("the versus is too tall for its place")
    T = max(top, min(y1 - tot, 0.52 * DG.H - tot / 2))
    arrow = {"a": cx - VS_LANE / 2 + 24, "b": cx + VS_LANE / 2 - 24, "y": T + fs * 0.5}
    ent = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else "rise"
    return [{"kind": it["kind"], "shown": s, "lines": ln, "fs": fs, "lfs": lfs, "x": x, "w": w, "y": T, "arrow": arrow, "_ent": ent}
            for it, s, ln, x in zip(its, shown, lines, xs)]


def _vside(D, k, e, t):
    """(RI3 R2c) a versus side on its own word: its big text (the "from" in the ink, the "to" in the accent - never a count-up), its
    label under it; the "to" side draws the arrow first (its own layer - never part of a side's box: a shaft from the left, its head),
    then comes in"""
    from studio import diagram as DG
    lk = D.lk
    ink, a = lk["ink"], lk["accent"]
    x, w, T, fs, lfs = float(e["x"]), float(e["w"]), float(e["y"]), float(e["fs"]), float(e["lfs"])
    L, ln = x - w / 2, e.get("lines") or []
    bot = T + fs + (14 + len(ln) * lfs * 1.2 if ln else 0)
    to = e["kind"] == "to"
    pre, t_in = "", t
    if to:                                           # (the arrow, then the "to": from its word on)
        ar = e["arrow"]
        ax0, ax1, ay = float(ar["a"]), float(ar["b"]), float(ar["y"])
        pre = (f'<div class="rdz-el rdz-vsarrow"><i class="rdz-vsh" style="position:absolute;left:{ax0:.0f}px;top:{ay - 4:.0f}px;'
               f'width:{ax1 - ax0 - 22:.0f}px;height:8px;border-radius:4px;background:{a};transform-origin:0 50%"></i>'
               f'<i class="rdz-vsa" style="position:absolute;left:{ax1 - 28:.0f}px;top:{ay - 18:.0f}px;width:0;height:0;'
               f'border-left:28px solid {a};border-top:18px solid transparent;border-bottom:18px solid transparent;'
               f'transform-origin:0 50%"></i></div>')
        D.tw(".rdz-vsh", {"scaleX": 0}, {"scaleX": 1}, t, 0.35, "power2.out")
        D.tw(".rdz-vsa", {"scale": 0}, {"scale": 1}, t + 0.25, 0.3, "back.out(2)")
        t_in = t + 0.2
    org = f' style="transform-origin:{x:.0f}px {(T + bot) / 2:.0f}px"' if e.get("_ent") == "pop" else ""
    h = (pre + f'<div class="rdz-el rdz-e{k} rdz-side"{org}>'
         f'<div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;width:{w:.0f}px;font-size:{fs:.0f}px;'
         f'line-height:1;color:{a if to else ink};font-weight:900;text-transform:uppercase;white-space:nowrap;text-align:center">'
         f'{DG.esc(e["shown"])}</div>'
         + (f'<div class="rdz-txt rdz-vl{k}" style="position:absolute;left:{L:.0f}px;top:{T + fs + 14:.0f}px;width:{w:.0f}px;'
            f'font-size:{lfs:.0f}px;line-height:1.2;color:{ink};font-weight:700;letter-spacing:.12em;text-transform:uppercase;'
            f'white-space:nowrap;text-align:center">' + "<br>".join(DG.esc(x_) for x_ in ln) + '</div>' if ln else "")
         + '</div>')
    D.mark(k, L, T, L + w, bot)
    DG._appear(D, k, e.get("_ent") or "rise", t_in, (L, T, L + w, bot))
    if ln:
        D.tw(f".rdz-vl{k}", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, t_in + 0.35, 0.4)
    return h, (x, (T + bot) / 2)


def _ex_clip(a, b, gap=None):
    """(RI3 R2d) the segment between two boxes' centres, cut `gap` px (EX_GAP) outside each box -> (x0, y0, x1, y1), or None when
    under EX_MIN px is left"""
    gap = EX_GAP if gap is None else gap
    ax, ay, bx, by = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    d = math.hypot(bx - ax, by - ay)
    if d < 1:
        return None
    ux, uy = (bx - ax) / d, (by - ay) / d

    def leave(bx_):                                   # (where the ray from a box's centre leaves it, gap px out)
        hw, hh = (bx_[2] - bx_[0]) / 2 + gap, (bx_[3] - bx_[1]) / 2 + gap
        return min(hw / abs(ux) if ux else float("inf"), hh / abs(uy) if uy else float("inf"))
    t0, t1 = leave(a), d - leave(b)
    if t1 - t0 < EX_MIN:
        return None
    return (ax + ux * t0, ay + uy * t0, ax + ux * t1, ay + uy * t1)


def _seg_box(s, bx, pad):
    """(RI3 R2d) the segment s crosses the box bx grown by pad px (Liang-Barsky)"""
    x0, y0, x1, y1 = s
    dx, dy = x1 - x0, y1 - y0
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, x0 - (bx[0] - pad)), (dx, (bx[2] + pad) - x0), (-dy, y0 - (bx[1] - pad)), (dy, (bx[3] + pad) - y0)):
        if p == 0:
            if q < 0:
                return False
            continue
        r = q / p
        if p < 0:
            lo = max(lo, r)
        else:
            hi = min(hi, r)
        if lo > hi:
            return False
    return True


def _pt_seg(px, py, s):
    """(RI3 R2d-2) the distance from a point to the segment s"""
    x0, y0, x1, y1 = s
    dx, dy = x1 - x0, y1 - y0
    d2 = dx * dx + dy * dy
    u = 0.0 if d2 <= 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / d2))
    return math.hypot(px - (x0 + u * dx), py - (y0 + u * dy))


def _seg_seg(s, u):
    """(RI3 R2d) two segments cross inside both (a shared end or a touch is no cross)"""
    def orient(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    o1, o2 = orient(*s, *u[:2]), orient(*s, *u[2:])
    o3, o4 = orient(*u, *s[:2]), orient(*u, *s[2:])
    return o1 * o2 < 0 and o3 * o4 < 0


def _ex_elements(sc, fm, lk):
    """(RI3 R2d / R2d-2) an explain scene's items at their own places: each node a measured card (its words in the display face at
    800 - the face they are drawn in, a list row's -, 40 px down to 26 px, 2 lines at most, EX_W wide at most), each figure its
    number (the display face at 900, 96 px down to 56 px - never a count-up) and its label under it (24 px, 2 lines at most); each
    centred on its x / y (0.15 .. 0.85 of the camera's box under the title) and wholly inside that box; each arrow a straight line
    from its from-item's box to its to-item's (the centres' segment cut EX_GAP px off both boxes, EX_MIN px at least), never within
    EX_HEAD px of a third item (its head's half-width), never across the other arrow nor its head within EX_HEAD px of it -> one
    element per item, in the items' order ({"kind": "xnode" / "xfig" / "xarrow", px, "_ent"}); SceneError when it cannot be drawn
    so"""
    from studio import diagram as DG
    its = sc["items"]
    for cm, txts in ((_face_cmap(lk, None, 800), [str(it.get("text") or "") for it in its if it["kind"] == "node"]),
                     (_face_cmap(lk, None, 900), [_vs_shown(it) for it in its if it["kind"] == "figure"]),
                     (_face_cmap(lk, lk["text"], 700), [str(it.get("label") or "") for it in its if it["kind"] == "figure"])):
        bad = _bad_letter(txts, cm)
        if bad is not None:
            raise SceneError(f"an item holds a letter its face does not draw (U+{ord(bad):04X})")
    x0, y0, x1, y1 = DG.box(fm["camera"])
    top = _under_title(sc, lk, y0)
    if y1 - top < 160:
        raise SceneError("the explain has no room under its title")
    ent = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else "rise"
    els, boxes = [], {}
    for i, it in enumerate(its):
        if it["kind"] == "arrow":
            els.append(None)
            continue
        cx, cy = x0 + float(it["x"]) * (x1 - x0), top + float(it["y"]) * (y1 - top)
        if it["kind"] == "node":
            ln, fs = None, 40
            while fs >= 26:
                ln = _wlines(lk, it["text"], fs, EX_W - 2 * EX_PAD, lk["display"], 800, 0.02)
                if ln is not None and len(ln) <= 2:
                    break
                fs -= 2
            if ln is None or len(ln) > 2:
                raise SceneError("a node of the explain is too long for its place")
            tw = max(DG.text_px(lk, x_, fs, lk["display"], 800, 0.02, True) for x_ in ln)
            w, h = tw + 2 * EX_PAD, len(ln) * fs * 1.15 + 2 * (EX_PAD - 6)
            el = {"kind": "xnode", "lines": ln, "fs": float(fs)}
        else:
            s = _vs_shown(it)
            fs = 96.0
            wv = DG.text_px(lk, s, fs, lk["display"], 900, 0.0, True)
            if wv > EX_W:
                fs = fs * EX_W / wv
            if fs < 56:
                raise SceneError("a figure of the explain is too long for its place")
            fs = float(int(fs))
            wv = DG.text_px(lk, s, fs, lk["display"], 900, 0.0, True)
            lab = str(it.get("label") or "").strip()
            ln = _wlines(lk, lab, 24, EX_W, lk["text"], 700, 0.12) if lab else []
            if ln is None or len(ln) > 2:
                raise SceneError("a label of the explain is too long for its place")
            lw = max([DG.text_px(lk, x_, 24, lk["text"], 700, 0.12, True) for x_ in ln] or [0.0])
            w, h = max(wv, lw) + 8, fs + (10 + len(ln) * 24 * 1.2 if ln else 0)
            el = {"kind": "xfig", "shown": s, "lines": ln, "fs": fs, "lfs": 24.0}
        L, T = cx - w / 2, cy - h / 2
        if L < x0 + 10 or L + w > x1 - 10 or T < top or T + h > y1:
            raise SceneError("an item of the explain is outside its place (its x / y with its size)")
        el.update(x=L, y=T, w=w, h=h, _ent=ent)
        boxes[i] = (L, T, L + w, T + h)
        els.append(el)
    segs = []
    for i, it in enumerate(its):
        if it["kind"] != "arrow":
            continue
        fi, ti = it["from"] - 1, it["to"] - 1
        seg = _ex_clip(boxes[fi], boxes[ti])
        if seg is None:
            raise SceneError(f"two items an arrow joins are too close for it ({EX_MIN} px at least between their boxes)")
        if any(_seg_box(seg, bx, EX_HEAD) for j, bx in boxes.items() if j not in (fi, ti)):
            raise SceneError("an arrow of the explain crosses another item")
        if any(_seg_seg(seg, sg) for sg in segs):
            raise SceneError("the two arrows of the explain cross")
        if any(_pt_seg(seg[2], seg[3], sg) < EX_HEAD + 4 or _pt_seg(sg[2], sg[3], seg) < EX_HEAD + 4 for sg in segs):
            raise SceneError("the two arrows of the explain meet too close (an arrow's head on the other)")
        segs.append(seg)
        els[i] = {"kind": "xarrow", "x0": seg[0], "y0": seg[1], "x1": seg[2], "y1": seg[3], "_ent": ent}
    return els


def _exitem(D, k, e, t):
    """(RI3 R2d) an explain node (a card: its words in the display face, an accent edge) or figure (its number in the accent - never a
    count-up -, its label under it) on its own word - marked: two items never over each other"""
    from studio import diagram as DG
    lk = D.lk
    ink, a = lk["ink"], lk["accent"]
    L, T, w, h, fs = float(e["x"]), float(e["y"]), float(e["w"]), float(e["h"]), float(e["fs"])
    org = f' style="transform-origin:{L + w / 2:.0f}px {T + h / 2:.0f}px"' if e.get("_ent") == "pop" else ""
    ln = e.get("lines") or []
    if e["kind"] == "xnode":
        body = (f'<div class="rdz-xcard" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
                f'box-sizing:border-box;border-radius:14px;background:{DG.rgba("#000000", .42)};border:2px solid {DG.rgba(a, .85)};'
                f'box-shadow:0 0 18px {DG.rgba(a, .35)}"></div>'
                f'<div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T + EX_PAD - 6:.0f}px;width:{w:.0f}px;'
                f'font-size:{fs:.0f}px;line-height:1.15;color:{ink};font-weight:800;letter-spacing:.02em;text-transform:uppercase;'
                f'white-space:nowrap;text-align:center">' + "<br>".join(DG.esc(x_) for x_ in ln) + '</div>')
    else:
        body = (f'<div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;width:{w:.0f}px;font-size:{fs:.0f}px;'
                f'line-height:1;color:{a};font-weight:900;text-transform:uppercase;white-space:nowrap;text-align:center">'
                f'{DG.esc(e["shown"])}</div>'
                + (f'<div class="rdz-txt rdz-xl{k}" style="position:absolute;left:{L:.0f}px;top:{T + fs + 10:.0f}px;width:{w:.0f}px;'
                   f'font-size:{float(e["lfs"]):.0f}px;line-height:1.2;color:{ink};font-weight:700;letter-spacing:.12em;'
                   f'text-transform:uppercase;white-space:nowrap;text-align:center">' + "<br>".join(DG.esc(x_) for x_ in ln)
                   + '</div>' if ln else ""))
    h_ = f'<div class="rdz-el rdz-e{k} rdz-xitem"{org}>' + body + '</div>'
    D.mark(k, L, T, L + w, T + h)
    DG._appear(D, k, e.get("_ent") or "rise", t, (L, T, L + w, T + h))
    if e["kind"] == "xfig" and ln:
        D.tw(f".rdz-xl{k}", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, t + 0.35, 0.4)
    return h_, (L + w / 2, T + h / 2)


def _exarrow(D, k, e, t):
    """(RI3 R2d) an explain arrow on its own word - a straight shaft from its from-item's box toward its to-item's, its head at the
    end, in its own layer (never marked: it touches both items), drawn out from its start"""
    from studio import diagram as DG
    a = D.lk["accent"]
    x0, y0, x1, y1 = float(e["x0"]), float(e["y0"]), float(e["x1"]), float(e["y1"])
    ln = math.hypot(x1 - x0, y1 - y0)
    deg = math.degrees(math.atan2(y1 - y0, x1 - x0))
    h_ = (f'<div class="rdz-el rdz-xarrow"><div class="rdz-xrot" style="position:absolute;left:{x0:.1f}px;top:{y0:.1f}px;'
          f'width:0;height:0;transform:rotate({deg:.2f}deg);transform-origin:0 0">'
          f'<i class="rdz-xsh rdz-xsh{k}" style="position:absolute;left:0;top:-4px;width:{ln - 24:.1f}px;height:8px;'
          f'border-radius:4px;background:{a};transform-origin:0 50%"></i>'
          f'<i class="rdz-xsa rdz-xsa{k}" style="position:absolute;left:{ln - 28:.1f}px;top:-16px;width:0;height:0;'
          f'border-left:28px solid {a};border-top:16px solid transparent;border-bottom:16px solid transparent;'
          f'transform-origin:0 50%"></i></div></div>')
    D.tw(f".rdz-xsh{k}", {"scaleX": 0}, {"scaleX": 1}, t, 0.4, "power2.out")
    D.tw(f".rdz-xsa{k}", {"scale": 0}, {"scale": 1}, t + 0.3, 0.3, "back.out(2)")
    return h_, ((x0 + x1) / 2, (y0 + y1) / 2)


def _row(D, k, e, t):
    """(RI3 R2a) a list's row on its own word: its accent mark, its words (the lines _list_elements measured - broken HERE, never by
    the browser) at the column's place; its entrance from e["_ent"] (rise / wipe / pop), its mark drawn down after it. (RI3
    R2g-1) With its scene's Text FX (e["_tfx"]: _tfx_plan's) its words are the preset's letters (_tfx_unit: from t, at its
    line-height 1.12) and the row only fades in (a 0.15 s veil - never a wipe over its letters); its mark as before"""
    from studio import diagram as DG
    lk = D.lk
    L, T, w, fs = float(e["x"]) * DG.W, float(e["y"]) * DG.H, float(e["w"]) * DG.W, float(e["fs"])
    ht = len(e["lines"]) * fs * 1.12
    ink, a = lk["ink"], lk["accent"]
    org = f' style="transform-origin:{L + w / 2:.0f}px {T + ht / 2:.0f}px"' if e.get("_ent") == "pop" else ""
    fx = e.get("_tfx")                                   # (RI3 R2g-1: its words in its scene's Text FX - _tfx_plan's choice)
    words = ("<br>".join(DG.esc(x) for x in e["lines"]) if fx is None
             else _tfx_unit(D, f"{D.eid}x{k}", e["lines"], fx["pid"], t, 1.12, fx))
    h = (f'<div class="rdz-el rdz-e{k} rdz-row"{org}><i class="rdz-rm{k}" style="position:absolute;left:{L:.0f}px;'
         f'top:{T + 0.16 * fs:.0f}px;width:10px;height:{ht - 0.32 * fs:.0f}px;border-radius:5px;background:{a};'
         f'box-shadow:0 0 14px {DG.rgba(a, .7)};transform-origin:50% 0"></i>'
         f'<div class="rdz-disp" style="position:absolute;left:{L + 34:.0f}px;top:{T:.0f}px;width:{w - 34:.0f}px;font-size:{fs:.0f}px;'
         f'line-height:1.12;color:{ink};font-weight:800;letter-spacing:.02em;text-transform:uppercase;white-space:nowrap">'
         + words + '</div></div>')
    D.mark(k, L, T, L + w, T + ht)
    if fx is None:
        DG._appear(D, k, e.get("_ent") or "rise", t, (L, T, L + w, T + ht))
    else:                                                # (its letters come in by the preset: the row only fades in)
        D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-rm{k}", {"scaleY": 0}, {"scaleY": 1}, t + 0.1, 0.4, "expo.out")
    return h, (L + w / 2, T + ht / 2)


def _own_s(el, ent):
    """how long an element builds from its time: its entrance and EVERY tween of its own drawer (a gauge's arc 1.3 s, a chart's
    last value 0.85 + 0.12 per value, a line's last dot 1.45 s, a quote's \"by\" 0.85 s, a stat's count 1.05 s / its label 0.75 s)
    - every one done 0.4 s before the cut (RI3 SC1 review: they ran past it)"""
    k = el.get("kind")
    if k == "stat":
        return 1.05 if ent is None else 0.75
    if k == "gauge":
        return 1.3
    if k == "chart":
        n = len(el.get("values") or [])
        return max(0.85 + 0.12 * max(0, n - 1), 1.45 if el.get("type") == "line" else 0.0)
    if k == "pin":
        return 1.25                                      # (RI3 SC3: its drop 0.5 s, its ring 0.35 + 0.9 s)
    if k == "pcountry":
        return 0.9                                       # (its lit land 0.6 s, its name 0.3 + 0.45 s)
    if k == "row":
        return 0.65                                      # (RI3 R2a: its entrance 0.5 / 0.6 s, its mark 0.1 + 0.4 s)
    if k == "event":
        return 0.75                                      # (RI3 R2b: its entrance 0.1 + 0.6 s, its caption 0.3 + 0.4 s, the tail)
    if k == "from":
        return 0.8                                       # (RI3 R2c: its entrance 0.6 s, its label 0.35 + 0.4 s)
    if k == "to":
        return 1.0                                       # (the arrow 0.35 s, then its entrance 0.2 + 0.6 s, its label 0.55 + 0.4 s)
    if k in ("xnode", "xfig"):
        return 0.8                                       # (RI3 R2d: its entrance 0.6 s; a figure's label 0.35 + 0.4 s)
    if k == "xarrow":
        return 0.65                                      # (RI3 R2d: its shaft 0.4 s, its head 0.3 + 0.3 s)
    return 0.85


def _elements(sc, fm):
    """a checked scene + its form -> the Diagram's elements (diagram._element builds each one's fields; x / y from the layout;
    "_ent": rise / pop / wipe, or None = the drawer's own - a stat's count-up, a gauge / chart's draw)"""
    from studio import diagram as DG
    items = sc["items"]
    sp = spots(fm["layout"], len(items))
    bx = DG.box(fm["camera"])                            # (RI3 SC1b: each item sized to its own room, inside the camera's box)
    rm = _slots(sp, (bx[0] / DG.W, bx[1] / DG.H, bx[2] / DG.W, bx[3] / DG.H))
    ent = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else None
    out = []
    for k, (it, (x, y)) in enumerate(zip(items, sp)):
        if it["kind"] == "quote":
            out.append({"kind": "quote", "text": it["text"], "by": it.get("by") or "", "x": x, "y": y,
                        "w": (0.62 if fm["layout"] in ("centre", "band") else 0.4) if len(items) == 1 else   # (its ONE quote: its
                             min(0.62 if fm["layout"] in ("centre", "band") else 0.4, 0.94 * rm[k][0]),   #  full width, _quote
                        "_ent": ent})                                                                     #  keeps it in the box)
            continue
        src = dict(it, x=x, y=y)
        if it["kind"] == "stat":
            src["value"] = it["value"] if isinstance(it["value"], str) else num(it["value"])
        elif it["kind"] == "gauge":
            src["value"] = num(it["value"])
            src["size"] = _gsize(rm[k], it.get("label"))
        else:
            src["values"] = [num(v) for v in it["values"]]
            dw, dh = (0.7, 0.62) if fm["layout"] == "centre" else (0.42, 0.55)
            from studio import diagram as DG_
            src["w"] = min(dw, (0.94 * rm[k][0] * DG_.W - 52) / DG_.W)   # (its card's edge: 26 px a side, 22 px up / down)
            src["h"] = min(dh, (0.94 * rm[k][1] * DG_.H - 44) / DG_.H)
        el, _ = DG._element(src, k, len(items))
        if el is None:
            raise SceneError(f"item {k + 1} ({it['kind']}) could not be drawn")
        el.update(x=x, y=y, _ent=ent)
        if it["kind"] in ("stat", "gauge", "chart"):
            el["_slot"] = rm[k]                          # (the Diagram's _stat / _gauge: its number / label inside this room)
        out.append(el)
    return out


def _pcountry(D, k, e, t):
    """(RI3 SC3) a country of a place scene: its name on its own label point (a pill: the labels layer keeps it off the pins) - the
    lit countries fade in on the scene's first word (draw_layer: units 4+5 review)"""
    from studio import diagram as DG
    x, y = e["x"] * DG.W, e["y"] * DG.H
    D.pill(k, e["label"], x, y, "c", alts=[(x, y + 64, "c", 0.0)])
    D.tw(f".rdz-p{k}", {"clipPath": '"inset(0 100% 0 0)"', "x": -12}, {"clipPath": '"inset(0 0% 0 0)"', "x": 0}, t + 0.3, 0.45, "expo.out")
    return f'<div class="rdz-el rdz-e{k}"></div>', (x, y)


def _place_elements(ctx, sc):
    """(RI3 SC3) a place scene's elements, one per item KEPT - hf_build's times are one per item, so the caller keeps the times of
    these indexes: each country's name on its own label point, each region's pin on its label point (an off-frame one dropped),
    their positions from the CACHED map's own projection (geomap.cached - never a decode here). No cached map: SceneError (the
    'scenes maps' step did not make it - the shot keeps its footage). ctx._maps_mode "drawn" (_fits: a layout check, never a
    render): no picture, the names on the layout's spots, no pin (a pin on a drawn map would be a false place) ->
    (elements, kept item indexes, {"map_img", "map_lit"})"""
    from studio import diagram as DG
    G = _geo()
    if G is None:
        raise SceneError("no map module on this PC - the shot keeps its footage")
    items = sc["items"]
    try:
        cs = [G.resolve_country(it["label"]) for it in items if it["kind"] == "country"]
    except KeyError as e:
        raise SceneError(f"a country of the scene is not on the map ({e})") from e
    drawn = getattr(ctx, "_maps_mode", "cache") == "drawn"
    files, meta = ({}, None)
    if not drawn:
        c = G.cached(cs)
        if not c:
            raise SceneError(f"no map for {', '.join(cs)[:60]} yet (the 'scenes maps' step makes it) - the shot keeps its footage")
        with open(c["meta"], encoding="utf-8") as fh:
            meta = json.load(fh)
        files = {"map_img": c["base"], "map_lit": c["lit"]}
    sp = spots("centre", max(1, len(items)))
    els, keep = [], []
    for i, it in enumerate(items):
        if drawn and it["kind"] in ("country", "pin"):   # (a layout check only - never rendered: each item on the layout's spots,
            x, y = sp[min(len(els), len(sp) - 1)]        #  its pins timed like the real ones - units 4+5 review: a shot too short
            els.append({"kind": "pcountry" if it["kind"] == "country" else "pin", "label": it["label"], "x": x, "y": y})
            keep.append(i)                               #  for its pins passed the plan's check and dropped at the build)
        elif it["kind"] == "country":
            r = G._names()[G._key(G.resolve_country(it["label"]))]
            lon, lat = float(r[2]), float(r[3])
            px, py = G.xy(meta, lon + round((meta["lon_c"] - lon) / 360.0) * 360.0, lat)
            x = min(max(px, 160), DG.W - 160) / DG.W   # (its label point is inside its frame by geomap.place_view; held
            y = min(max(py, 90), DG.H - 90) / DG.H     #  inside the safe box all the same)
            els.append({"kind": "pcountry", "label": it["label"], "x": x, "y": y})
            keep.append(i)
        elif it["kind"] == "pin":
            p = G.resolve_pin(it["label"], cs)
            if not p:
                continue
            lon = p["lon"] + round((meta["lon_c"] - p["lon"]) / 360.0) * 360.0
            px, py = G.xy(meta, lon, p["lat"])
            if not (60 <= px <= DG.W - 60 and 100 <= py <= DG.H - 60):   # (off its frame, or its pin's head over the top)
                continue
            els.append({"kind": "pin", "label": it["label"], "x": px / DG.W, "y": py / DG.H})
            keep.append(i)
    return els, keep, files


def _place_times(orig, kept, keep, times):
    """(RI3 SC3, units 4+5 review) hf_build's word times are one per item of the PLAN's scene (tplsync, on each item's at_word);
    check() may have dropped some (an off-frame region, a country named twice) and _place_elements more (a pin over the top) -> the
    times of the elements drawn: the plan's items matched to the kept ones in order by kind + at_word + the PLACE each names (round
    3: a dropped twin with the same word never hands a kept item its time - check never reorders nor changes an at_word), or None
    (no match, or a time that is no finite number - the scene's own pace)"""
    if not (isinstance(orig, list) and isinstance(times, (list, tuple)) and len(times) == len(orig)):
        return None
    G = _geo()
    cs = [c for c in (_pcountry_of(G, it.get("label")) for it in kept if it.get("kind") == "country") if c] if G else []

    def ident(it):
        try:
            if it.get("kind") == "country":
                p = _pcountry_of(G, it.get("label"))
            else:
                r = _ppin_of(G, it.get("label"), cs)
                p = (r["country"], r["name"]) if r else None
        except Exception:                                # noqa: BLE001 - (no place: never a match)
            p = None
        return it.get("kind"), it.get("at_word"), p
    idx, j = [], 0
    for i, it in enumerate(orig):
        if j < len(kept) and isinstance(it, dict) and ident(it) == ident(kept[j]):
            idx.append(i)
            j += 1
    if j != len(kept) or any(not 0 <= k < len(idx) for k in keep):
        return None
    out = [times[idx[k]] for k in keep]
    return out if all(num(x) is not None for x in out) else None


def _tfx_plan(ctx, sc, els, tm, t0, dur, fx):
    """(RI3 R2f-5) which of a drawn scene's texts take its Text FX (fx: reaper_scene's - its preset, what its units add): its
    title, when it is a Latin / Greek / Cyrillic text (_tfx_text_ok) whose lines are known as draw_layer draws it (_tfx_title_lines),
    its IN (from t0 + 0.1, TFX_IN) and the marker after it done 0.4 s before the cut and its runtime tweens within TFX_TWEENS -
    else it stays plain: Text FX never refuses a scene. (RI3 R2g-1) A list's rows / a timeline's dates (els, on tm as draw_layer
    rounds it - element_times; a date from its event's t + 0.1) take it too - e["_tfx"] = fx, _row / _event draw them - but only
    ALL of them, else the title alone (the rows stay alike): with the title's unit TFX_UNITS at most, TFX_TWEENS in all, each
    text _tfx_text_ok, each IN and its marker done 0.4 s before the cut, all measured with the slack (no "_noslack") -> the
    hook for draw_layer's title_fx (_tfx_unit: the title's letters, at its own line-height 1.05) or None"""
    from studio import diagram as DG, textfx as TF
    title, pid, cut = sc.get("title") or "", fx["pid"], t0 + dur - 0.4
    lines = None
    if _tfx_text_ok(title) and t0 + 0.1 + TFX_IN + TF.MARK_PAD <= cut:
        lines = _tfx_title_lines(DG.ctx_look(ctx), title)
    cost = fx["cost"] + (_tfx_cost(pid, lines) if lines else 0)
    if cost > TFX_TWEENS:                                # (its title alone over the budget: plain)
        lines, cost = None, fx["cost"]
    if els and {e.get("kind") for e in els} in ({"row"}, {"event"}):   # (R2g-1: a list's rows / a timeline's dates, on the
        at = DG.element_times(t0, dur, len(els), tm)                   #  times draw_layer draws them at, rounded as it does)
        its = [(e["lines"], e["text"], a) if e["kind"] == "row" else ([e["date"]], e["date"], a + 0.1) for e, a in zip(els, at)]
        if (fx["units"] + (1 if lines else 0) + len(its) <= TFX_UNITS
                and cost + sum(_tfx_cost(pid, ln) for ln, _s, _a in its) <= TFX_TWEENS
                and all(_tfx_text_ok(s) and a + TFX_IN + TF.MARK_PAD <= cut for _ln, s, a in its)
                and not any(e.get("_noslack") for e in els)):   # (R2g-1 review: measured without the slack - plain)
            for e in els:                                # (ALL of them or none: the rows stay alike)
                e["_tfx"] = fx
    if not lines:
        return None

    def hook(D, at):                                     # (draw_layer's own D, at t0 + 0.1 -> the letters drawn instead)
        return _tfx_unit(D, D.eid + "xt", lines, pid, at, 1.05, fx)
    return hook


def reaper_scene(ctx, t0, dur, /, v=None, beat=None, title="", items=None, form=None, times=None, **extra):
    """THE SCENES' ONLY INTERPRETER (studio.motion's name - no member theme can shadow it; the Animation Builder pick "scene:v1"):
    the lock, the strict check (no repairs: a failing scene is dropped - hf_build rolls back, the shot keeps its footage), the frozen
    form, then the Diagram's drawers (draw_layer) on each item's word (`times`: hf_build's, one per item), every entrance done 0.4 s
    before the cut, 100 tweens at most. The look is the style's (ctx) - never a plan's: a "look" key is an unknown one. Any error
    is a SceneError (a ValueError). (RI3 R2f-5) A form's Text FX, on a page that loads its library (ctx.libs: hf_build's, the
    QA's, _fits'): its title - and (R2g-1) a list's rows / a timeline's dates, all or none - in the preset's own letters where
    _tfx_plan allows it (else plain), their runtime tweens counted in the 100; the page asks for the library (ctx.libs += its
    id) only once the scene is drawn - ctx._tfx_drawn: its units"""
    if not unlocked():
        raise SceneError("Reaper scenes are locked (a tester: RONA_REAPER_SCENES_UNLOCK=1) - the shot keeps its own footage")
    try:
        t0, dur = float(t0), float(dur)
        if not (math.isfinite(t0) and math.isfinite(dur)) or dur <= 0:
            raise SceneError("its time on screen is no number")
        r = check(dict({"v": v, "beat": beat, "title": title or "", "items": items}, **extra), need_type=False)   # (a plan key named
        #   ctx / t0 / dur lands in extra - positional-only - and is dropped: never a TypeError before the lock; RI3 SC1 review)
        if not r["ok"]:
            raise SceneError("the scene was dropped - " + "; ".join(r["why"][:3]))
        sc = r["scene"]
        fm = check_form(form, sc)
        fx = None                                        # (RI3 R2f-5: its Text FX - the preset, what its units add)
        if fm.get("tfx") and isinstance(getattr(ctx, "libs", None), list):   # (a preset check_form kept, one textfx has, on a
            from studio import textfx as TF                                  #  page that loads the library: hf_build's, the
            if fm["tfx"] in TF.PRESETS:                                      #  QA's, _fits' - never a preview's)
                fx = {"pid": fm["tfx"], "units": 0, "cost": 0, "list": []}
        mapkw = {}
        if sc.get("beat") == "place":                 # (RI3 SC3: its elements from the cached map; hf_build's times are one per
            els, keep, mapkw = _place_elements(ctx, sc)   # item of the PLAN's scene - the drawn ones' kept, matched by their words)
            if isinstance(times, (list, tuple)):
                times = _place_times(items, sc["items"], keep, times)
                if times is None:
                    print("[scenes] a place scene's word times did not match its items - it is drawn at its own pace")
            if not els:
                raise SceneError("nothing of the place scene can be drawn - the shot keeps its footage")
        elif sc.get("beat") == "list":                # (RI3 R2a: its rows measured as ONE column, in the page's own look - the
            from studio import diagram as DG          #  look draw_layer draws it in)
            els = _list_elements(sc, fm, DG.ctx_look(ctx))
        elif sc.get("beat") == "timeline":            # (RI3 R2b: its events along ONE axis, measured in the page's own look)
            from studio import diagram as DG
            els = _tl_elements(sc, fm, DG.ctx_look(ctx))
        elif sc.get("beat") == "versus":              # (RI3 R2c: its two sides side by side, measured in the page's own look)
            from studio import diagram as DG
            els = _vs_elements(sc, fm, DG.ctx_look(ctx))
        elif sc.get("beat") == "explain":             # (RI3 R2d: its items at their places, its arrows between - measured in the
            from studio import diagram as DG          #  page's own look)
            els = _ex_elements(sc, fm, DG.ctx_look(ctx))
        else:
            els = _elements(sc, fm)
        n = len(els)
        ent_ = fm["entrance"] if fm["entrance"] in ("rise", "wipe", "pop") else None
        end = t0 + dur - 0.4 - max(_own_s(el, ent_) for el in els)   # (every element's every tween done 0.4 s before the cut)
        if end < t0 + 0.05:
            raise SceneError(f"its shot is too short for it ({dur:.1f} s)")
        tm = None
        if isinstance(times, (list, tuple)) and len(times) == n and all(num(x) is not None for x in times):
            tm = [min(end, max(t0, float(x))) for x in times]
        else:
            tm = [min(end, t0 + 0.3 + k * min(0.9, max(0.3, (end - t0 - 0.3) / max(1, n - 1)))) for k in range(n)]
        tfx_title = None if fx is None else _tfx_plan(ctx, sc, els, tm, t0, dur, fx)   # (RI3 R2f-5: its title's Text FX
        from studio import diagram as DG                                               #  hook - None: the title plain)
        # (the stack review, 2026-11-26) the title's hook only when there is one: without it, main's very call - the one
        # tools/reaper_design_selftest.py 10.0 draws with the base's draw_layer, which has no title_fx
        fxkw = {"title_fx": tfx_title} if tfx_title is not None else {}
        nj = len(ctx.js)
        eid, used = DG.draw_layer(ctx, t0, dur, els, title=sc.get("title") or "", backdrop=fm["backdrop"], camera=fm["camera"],
                                  dim=fm["dim"], look=None, times=tm, extra={"quote": _quote, "pcountry": _pcountry, "row": _row,
                                                                       "event": _event, "from": _vside, "to": _vside,
                                                                       "xnode": _exitem, "xfig": _exitem, "xarrow": _exarrow},
                                  lite=fm["profile"] == "lite", apart=sc.get("beat") != "place", **fxkw,
                                  **mapkw)   # (RI3 SC1b: items
        #                                    that would overlap: refused, never drawn - a place scene's names move off its pins)
        js = "".join(ctx.js[nj:])
        ntw = js.count("tl.fromTo(") + (fx["cost"] if fx is not None else 0)   # (RI3 R2f-5: + the tweens its Text FX adds at
        if ntw > MAX_TWEENS:                                                   #  run time: the page's count cannot see them)
            raise SceneError(f"{ntw} tweens (at most {MAX_TWEENS})"
                             + (f" - {fx['cost']} of them its Text FX's, at run time" if fx is not None and fx["cost"] else ""))
        bad = [w for w in ("Math.random", "Date.", "Date(", "setTimeout", "setInterval", "requestAnimationFrame", "</", "<!--")
               if w in js]
        nf = re.search(r"[:,(\[]\s*-?(?:nan|inf|NaN|Infinity)\b", js)   # (a non-finite number as a value: a ReferenceError freezes
        if bad or nf:                                                 #  the whole part - also Python's lowercase nan / inf)
            raise SceneError(f"its script holds {bad[0] if bad else nf.group(0)!r}")
        try:
            ctx._scene_drawn = shape(sc, fm)             # (RI phase 3 M1a: hf_build notes what it really drew - shapes only)
            ctx._times_used = {"times": [round(x, 3) for x in used], "left": [], "of": n}
        except Exception:                                # noqa: BLE001 - a note, never a failed scene
            pass
        if fx is not None:                               # (RI3 R2f-5: drawn - only now its page loads the preset's library,
            ctx._tfx_drawn = fx["list"]                  #  never for a refused scene; its units: what the seek QA checks)
            if fx["list"]:
                ctx.libs.append(fx["pid"])
        return eid
    except SceneError:
        raise
    except Exception as e:                               # noqa: BLE001 - any other error: one bad scene, never a failed part
        raise SceneError(f"the scene could not be drawn ({type(e).__name__}: {str(e)[:80]})") from e


reaper_scene.line_times = True          # hf_build fills `times` from its items' at_words (studio/tplsync.py line_times)


# ================================================================================================ the planners (SC2)
def tags(text, lang=None):
    """the tags a scene-planning prompt gives one script line - [number] / [quote] - from studio/linekinds (its own reading, never
    the planner's) -> "[number, quote] " or "" """
    try:
        from studio import linekinds as LK
        k = LK.kinds(text, lang)
    except Exception:                                    # noqa: BLE001 - (no tag: the line as before)
        return ""
    t = [b for b, kk in (("number", "numbers"), ("quote", "quotes")) if kk in k]
    if place_on() and "places" in k and _names_place(text):   # (RI3 SC3: only a line that names a place the map knows)
        t.insert(1 if t and t[0] == "number" else 0, "place")
    if list_on() and "lists" in k:                    # (RI3 R2a: a line linekinds reads as a list's entries - "number one", "top
        t.append("list")                              #  5", "first, ... second, ..."; English only, as linekinds reads them)
    if timeline_on() and "dates" in k:                # (RI3 R2b: a line linekinds reads dates in - years, decades, a month and
        t.append("timeline")                          #  day; in every language, as linekinds reads them)
    tx_ = str(text or "")
    if versus_on() and not _YEAR_SPAN.search(tx_) and (_FROM_TO.search(tx_) or _TO_NUM.search(tx_) or _WORD_TO.search(tx_)):
        t.append("versus")                            # (RI3 R2c / R2c-5: a change said - "from 11.2 to 8.45", "11.2 million, then
        #                                                dropped to 8.45", "converted from diesel to electric"; English only - never
        #                                                two things compared, "versus" - nor a span "from 2015 to 2020")
    if explain_on() and _RELV_TAG.search(tx_):
        t.append("explain")                           # (RI3 R2d: a relation said - "The engine drives the gearbox"; English only)
    return f"[{', '.join(t)}] " if t else ""


def _names_place(text):
    """(RI3 SC3) a line names a country or a region the map knows (_places_said: the longest name, never one inside a ship's, an
    airline's or a sea's name) that is no namesake - or one the line makes a place ("Washington State") -; linekinds' places read
    towns and namesakes the map cannot draw. Never raises (a map error: no tag - unit 2b)"""
    try:
        skip = _namesakes()
        return any(w not in skip or q for w, _h, q in _places_said(text))
    except Exception:                                    # noqa: BLE001
        return False


def _namesakes():
    """the place names that are as often a person, a word or another place (subjectpool.GAZ_SKIP: Georgia, Jordan, Chad, Turkey ...;
    PLACE_NAMESAKES: Virginia, Montana, Alberta) - as _pnorm reads them"""
    try:
        from studio import subjectpool as SP
        base = set(SP.GAZ_SKIP)
    except Exception:                                    # noqa: BLE001
        base = {"georgia", "jordan", "chad", "victoria", "washington", "turkey", "guinea", "jersey", "indiana", "nevada", "delaware",
                "orange", "amazonas", "para", "acre", "north west", "free state", "federal", "jewish"}
    return {_pnorm(x) for x in base} | set(PLACE_NAMESAKES)


def _f(v, d=-1.0):
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return d
    return f if math.isfinite(f) else d


def _said_norm(s):
    s = str(s or "").lower().replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    return " ".join(re.findall(r"[^\W_]+(?:[.'][^\W_]+)*", s))


MAG = {"k": 1e3, "thousand": 1e3, "mn": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9, "t": 1e12, "tn": 1e12,
       "trillion": 1e12}    # a stat's suffix that sizes its value (a lone "m" is metres too: plan_gemini's own lenient rule there)
_CUR = "$\u20ac\u00a3\u00a5\u20b9"   # $ EUR GBP JPY INR - a sign said with the number ("$429,000.")
RENDER_END = 0.3     # (R1 round 2) the render times an item only to a word before its shot's end - 0.25 s (tplsync.line_times
#                      reads up to t_on + d_on - 0.3, hf_build's d_on = the rest of the shot + 0.05): the plan keeps 0.05 s more (its rounding)


def _rwin(ws, t0, t1):
    """the words the render times a scene's items by: tplsync.line_times' own window [t0 - LEAD - 0.05, t1 - RENDER_END) - t0 the
    scene's start on screen (_on), t1 its shot's end"""
    from studio import tplsync as TS
    return [w for w in ws or [] if isinstance(w, dict) and t0 - TS.LEAD - 0.05 <= _f(w.get("s")) < t1 - RENDER_END]


def _on(sc, ws, t0, t1):
    """(R1 round 3) when the render puts this scene on screen in its shot [t0, t1): tplsync.place on its FIRST item's at_word
    (finish_pass makes it the scene's - hf_build places it there), with footage under it (the latest start: the strict side). The
    render times its items only from that start - 0.3 s on (line_times): one said earlier is no line it times, and the whole scene
    then runs at its own pace (the review: an item shown ~1 s before it is said)"""
    from studio import tplsync as TS
    its = sc.get("items") or []
    aw = its[0].get("at_word") if its and isinstance(its[0], dict) and its[0].get("at_word") else sc.get("at_word")
    pw = [{"w": str(w.get("w", "")), "s": _f(w.get("s"))} for w in ws or [] if isinstance(w, dict) and _f(w.get("s")) >= 0]
    try:
        return float(TS.place({"start": t0, "end": t1}, pw, tpl=dict(sc, at_word=aw) if aw else dict(sc), footage=True)[0])
    except Exception:                                    # noqa: BLE001 - (never a crash of the plan: on the cut, as before)
        return t0


def _core(x):
    """a word in the render's form (tplsync._norm) without a leading currency sign or its digits' commas: '$429,000.' -> '429000'"""
    from studio import tplsync as TS
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", TS._norm(x)).lstrip(_CUR)   # (a decimal comma "1,5" stays: never "15")


def _numcore(x):
    m = re.match(r"\d[\d.]*", _core(x))
    return m.group().rstrip(".") if m else ""


def fit_words(sc, words, t0, t1):
    """(R1, 2026-11-24) a number's at_word written without the currency sign or the commas the transcript has - '429,000' for the
    said '$429,000.' - is set to that word as said in its own shot [t0, t1): the render's rule (tplsync: the START of one word in its
    normal form) then finds it; before, the scene dropped (the yachts sample lost its $429,000 line). Only an at_word with a digit,
    only to a word of its shot that says the same number and starts like it - never another number (round 3: an item after the
    first only to a word from the scene's own start on - _on). In place -> how many were set"""
    from studio import tplsync as TS
    n = [0]

    def fit(o, lo):                                      # (R1 round 2: the render's own window - round 3: from lo, the scene's start)
        win = [str(w.get("w", "")) for w in _rwin(words, lo, t1)]
        norms = [TS._norm(w) for w in win]
        aw = o.get("at_word") if isinstance(o, dict) else None
        if not isinstance(aw, str) or not re.search(r"\d", aw):
            return
        a = TS._norm(aw)
        if a and " " not in a and any(w.startswith(a) for w in norms):
            return                                       # (heard as written: never changed)
        c, nc = _core(aw), _numcore(aw)
        hit = next((w for w in win if nc and _numcore(w) == nc and _core(w).startswith(c)), None)
        if hit is None:
            return
        h = TS._norm(hit)
        if any(w.startswith(h) and _numcore(r) != nc for w, r in zip(norms, win)):
            return                                       # (the render would time it on another number - "$1.55" for "$1.5": dropped)
        o["at_word"] = h
        n[0] += 1
    its = sc.get("items") or []
    fit(sc, t0)
    if its:
        fit(its[0], t0)                                  # (its first item's word starts the scene: _on)
        on = _on(sc, words, t0, t1)
        for it in its[1:]:
            fit(it, on)
    return n[0]


_NOT_SHARE = (r"(?!\s+(?:a|an|boat|boats|ship|ships|plane|car|time|times|year|years|place|world|party|parties|century|hour|hours|mile|"
              r"miles|day|days|week|weeks|month|months|minute|minutes|million|billion|thousand|trillion|way|past|to|dozen|"
              r"generation|round|term|quarter|half)\b)")   # (a share word followed by a thing it counts is none: "half an hour")
_FRAC = ((r"\bthree quarters?\b" + _NOT_SHARE, 75.0), (r"\btwo thirds?\b" + _NOT_SHARE, 200 / 3),
         (r"\b(?:a|one) quarter\b" + _NOT_SHARE, 25.0), (r"\b(?:a|one) third\b" + _NOT_SHARE, 100 / 3),
         (r"\bhalf\b" + _NOT_SHARE, 50.0))


def _fractions(words, t0, t1):
    """(R1) the shares said as words in a shot - 'half' 50, 'a quarter' 25, 'three quarters' 75, 'a third' 33.3, 'two thirds' 66.7 -
    the percents a gauge's dial may show for them (the yachts sample: 'lose half its value' drew a 50 % dial); an ordinal ('the
    third boat', 'the first quarter') is no share"""
    s = " ".join(_said_norm(w.get("w", "")) + (" |" if re.search(r"[.!?;:][\"')\u201d\u2019]*$", str(w.get("w", ""))) else "")
                 for w in words or [] if isinstance(w, dict) and t0 - 0.01 <= _f(w.get("s")) < t1)   # (" |": a sentence end)
    out = set()
    for rx, v in _FRAC:
        if re.search(rx, s):
            out |= {float(math.floor(v)), float(math.ceil(v))}   # (whole numbers only: a 33.3 in the set made 33 a "cut-down" one)
    return out


_SPEECH = (r"(?:says|said|say|saying|tells|told|tell|telling|asks|asked|ask|asking|radios|radioed|radioing|reports|reported|"
           r"writes|wrote|written|replies|replied|replying|answers|answered|adds|added|warns|warned|warning|admits|admitted|recalls|"
           r"recalled|remembers|remembered|explains|explained|explaining|shouts|shouted|shouting|yells|yelled|yelling|screams|"
           r"screamed|screaming|whispers|whispered|whispering|announces|announced|announcing|declares|declared|declaring|insists|"
           r"insisted|insisting|confirms|confirmed|cries|cried|orders|ordered|begs|begged|begging|pleads|pleaded|pleading|repeats|"
           r"repeated|repeating|responds|responded|claims|claimed|states|stated|notes|noted|concludes|concluded|testifies|testified|"
           r"testifying|alleges|alleged|argues|argued|describes|described)")   # (lower case: a verb inside its sentence - "Tell them
#                                                                             ..." / "The United States" are none; never "calls")
_INFL = (r"(?i:tells|told|telling|says|said|saying|asks|asked|asking|radios|radioed|radioing|reported|writes|wrote|written|replies|"
         r"replied|replying|answered|adds|added|warns|warned|admits|admitted|recalls|recalled|remembers|remembered|explains|explained|"
         r"explaining|shouts|shouted|shouting|yells|yelled|yelling|screams|screamed|screaming|whispers|whispered|whispering|announces|"
         r"announced|announcing|declares|declared|declaring|insists|insisted|insisting|confirms|confirmed|cried|ordered|begs|begged|"
         r"begging|pleads|pleaded|pleading|repeats|repeated|repeating|responds|responded|claimed|stated|noted|concludes|concluded|"
         r"testifies|testified|testifying|alleges|alleged|argues|argued|describes|described)")   # (a verb's -s / -ed / -ing forms
#                                                     in any case: never an order "Tell them ...", never a noun "Orders are orders")
_REPORT = re.compile(r"(?:" + _SPEECH[3:-1] + r"|found|finds|determined|determines|decided|decides|revealed|reveals|showed|shows|"
                     r"suggests|suggested|believe|believes|believed|maintains|maintained|denies|denied|warn|estimates|estimated|"
                     r"stating|claiming|alleging)")   # (what a sentence reports a clause with - findings and beliefs too)
_SAYS = re.compile(_SPEECH)
_VOICE = re.compile(r"(?:shouted|shouts|yelled|yells|screamed|screams|cried|radioed|radios|whispered|whispers|read|reads)")
_AMBIG = {"warning", "warnings", "orders", "notes", "states", "claims", "reports", "cries", "answers"}   # (a noun as often)
_DETS = {"the", "a", "an", "his", "her", "their", "its", "my", "our", "your", "no", "final", "last", "first", "new", "news", "this",
         "that", "these", "those", "any", "some", "every", "each", "official", "written", "early", "urgent", "automated", "repeated"}
_WHO = (r"(?:(?:(?:Mr|Mrs|Ms|Dr|Capt|Cpt|Lt|Sgt|Prof)\.?\s+)?(?:(?i:she|he|they|it)|(?i:the|a|an|his|her|their|its|one)\s+"
        r"[\w'\u2019-]+(?:\s+[\w'\u2019-]+){0,2}|(?!(?:I|We|You|My|Our|Your|Me|Us|The|A|An|His|Her|Their|Its|That|This|These|Those|"
        r"No|Some|Any|There|Here|Then)\b)[A-Z][\w'\u2019-]*(?:\s+[A-Z][\w'\u2019-]*){0,2})(?:['\u2019](?:s|d))?)")   # (never I /
#                                                     we / you: the speaker's own; "She's telling", "Mr. Smith"; "The warning" is no name)
_ADV = (r"(?:(?:[a-z]+ly|then|later|also|again|just|still|now|finally|first|once|even|never|only|soon|is|was|were|are|am|had|has|"
        r"have|been|being|be|did|does|do|would|will|could|can|must|may|might)\s+){0,3}")   # ("had told", "was telling", "calmly then")
_REP_HEAD = re.compile(rf"^\W*(?:(?i:then|and|but|so|later|now|finally|suddenly|again|still)\W+)?{_WHO}\s+{_ADV}{_SPEECH}\b")
_REP_VERB = re.compile(rf"^\W*(?:{_ADV}{_SPEECH}|(?i:{_ADV}){_INFL})\s+\w")   # (a quote cut to start at its verb: "tells the
#                                                                                 controller they ...", "Told the tower ...")
_REP_TAIL = re.compile(rf"(?:[,;:]\s*{_WHO}\s+{_ADV}{_SPEECH}\b(?:\s+[\w'\u2019-]+){{0,4}}|\s{_WHO}\s+{_ADV}{_SPEECH})\W*$")
_TOLD_ME = re.compile(rf"\b{_SPEECH}\s+(?:me|us)\b")   # ("he told me to jump": what was said TO the speaker - their words)
_FIRST = re.compile(r"\b(?:i|me|my|mine|we|us|our|ours|you|your|yours)(?:['\u2019](?:m|re|ve|d|ll|s))?\b", re.I)
_THIRD = re.compile(r"\b(?:he|she|they|him|her|them|his|their|theirs)(?:['\u2019](?:s|re|ve|d|ll))?\b", re.I)


def _bare(w):
    return re.sub(r"[^\w'\u2019-]", "", str(w))


def _speaks(words, rx):
    """a report verb among these words as said, in order (rx on a word in its own case: a verb inside its sentence is lower case) -
    a noun-like one after 'the' / 'his' / 'final' ('the warning', 'his notes') is none; "according to" is one"""
    tk = [_bare(w) for w in words]
    for i, t in enumerate(tk):
        if t.lower() == "according" and i + 1 < len(tk) and tk[i + 1].lower() == "to":
            return True
        if rx.fullmatch(t) and not (t in _AMBIG and i and tk[i - 1].lower() in _DETS):
            return True
    return False


def _reported(text, ws, t0, t1):
    """(R1 round 5) a quote that is the narration's REPORT of what was said, not the words: the quotes sample drew "She tells the
    controller they're picking up ice" in quote marks. Two ways:
    - its text holds its own report: "She tells ...", "She had told / was telling ...", "Mr. Smith says ...", "tells the controller
      ..." / "Told the tower ..." (cut at its verb), "..., she tells the controller", "... he said" - kept only when the transcript
      gives it as someone's words (right after a ':', a "said," / "remembers:", a ',' that ends a 'told us' / 'told investigators' -
      or ended by ", one survivor said"), or when what is said is said TO the speaker ("he told me to jump", "told us ...");
    - it goes on a sentence that reports it, with no I / we / you in it: a 'said' / 'told reporters' / 'wrote that' / 'claims' /
      'found that' / 'believe' among its 4 words before it with no ':' / ',' / ';' between ("A spokesman said | the company was
      cooperating fully", "The captain wrote that | the sea was flat calm" - round 5's review), "according to" before it (a comma
      too: "According to the NTSB, | the pilot lost control"), or a speech verb further back while it speaks of the speaker in the
      third person ("She tells the controller | they're picking up ice": she said "we're"). Right after a voice verb (shouted,
      radioed, read ...) with no 'they' / 'she' in it, it is the words ("A passenger shouted | man overboard").
    A noun after 'the' / 'his' / 'final' is no verb ('the warning', 'his notes'). Read where it is said word for word (its shot +- 6 s,
    as said() reads it); one place where it is someone's own words keeps it -> why it drops, or "" """
    t = str(text or "").strip()
    q = _said_norm(t).split()
    near = [w for w in ws if t0 - 6 <= _f(w.get("s")) < t1 + 6]
    toks = [(x, i) for i, w in enumerate(near) for x in _said_norm(w.get("w", "")).split()]
    spans = [(toks[j][1], toks[j + len(q) - 1][1]) for j in range(len(toks) - len(q) + 1)
             if q and [x for x, _ in toks[j:j + len(q)]] == q]
    raw = lambda i: str(near[i].get("w", "")).strip() if 0 <= i < len(near) else ""   # noqa: E731
    own = bool(_REP_HEAD.search(t) or _REP_VERB.search(t) or _REP_TAIL.search(t)) and not _TOLD_ME.search(t)
    why = ""
    for b, e in spans:
        pw = raw(b - 1)
        head, k = [], b - 1                              # (its sentence before it, nearest first)
        while k >= 0 and len(head) < 14 and not re.search(r"[.!?]\W*$", raw(k)):
            head.append(raw(k))
            k -= 1
        fwd = head[::-1]
        if own:
            if pw.endswith(":") or re.fullmatch(rf"\W*{_SPEECH}[,:]", pw) or (pw.endswith(",") and _speaks(fwd[-4:], _SAYS)) or (
                    raw(e).endswith(",") and _speaks([raw(k) for k in range(e + 1, e + 5)], _SAYS)):
                return ""                                # (someone's words that report: "One survivor remembers: they told ...")
            why = ("holds its own report ('she tells ...', 'was telling ...', '... he said'): the narration about the words, never "
                   "the words")
            continue
        acc = _speaks(fwd, re.compile("(?!)"))            # ("according to" - its comma is no quote mark)
        direct = (re.search(r"[,:;]\W*$", pw) and not acc) or (_VOICE.fullmatch(_bare(pw)) and not _THIRD.search(t))
        if fwd and not direct and not _FIRST.search(t) and (
                acc or _speaks(fwd[-4:], _REPORT) or (_speaks(fwd, _SAYS) and _THIRD.search(t))):
            why = ("is reported speech (it goes on its sentence's 'said' / 'told reporters' / 'wrote that' / 'according to' with "
                   "no ':' or ','): the narration's words, never the speaker's")
            continue
        return ""
    return why


def _group_said(sc, ws, t0, t1):
    """(R1 round 5) a stat's value of 4 digits written without the comma its shot says it with - "2000" for the said "2,000" - takes
    that comma: the drawer keeps a 4-digit number unbroken (a year: "in 2008"), so the quotes sample drew "2000ft" for "2,000 feet".
    Only a plain whole number, only when a word of its own shot says the same number grouped and none says it plain ("in 2000
    and 2,000": as it is - round 5's review). In place"""
    said_ = [str(w.get("w", "")) for w in ws if t0 - 0.05 <= _f(w.get("s")) < t1]
    grouped = {re.sub(r"\D", "", m) for w in said_ for m in re.findall(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?!\d|[.,]\d)", w)}
    plain = {m for w in said_ for m in re.findall(r"(?<![\d.,])\d{4}(?!\d|[.,]\d)", w)}   # (a comma after it is no group: "2000,")
    for it in sc.get("items") or []:
        v = it.get("value") if isinstance(it, dict) and it.get("kind") in ("stat", "from", "to", "figure") else None   # (R2c / R2d)
        s = str(v).strip() if isinstance(v, (int, str)) and not isinstance(v, bool) else ""
        if re.fullmatch(r"[1-9]\d{3}", s) and s in grouped and s not in plain:
            it["value"] = f"{int(s):,}"


def _place_said(sc, text, before="", after=""):
    """(RI3 SC3) a place scene against its shot's OWN words (unit 2b: [t0, t1) only - a place said in the next shot is never this
    one's): each country said - by any of its map names or spoken forms (geomap.ALIASES: America, the U.S., Britain ...), the
    longest name read (New Mexico is no Mexico, Northern Ireland no Ireland), never one inside a ship's, an airline's or a sea's
    name - or named by a region of it that is said (Texas -> the USA); a region not said is DROPPED (the scene kept); a namesake
    (Georgia, Jordan, Chad, Turkey ...) counts only where the line makes it the place: a country - another place of the scene that
    is none said too; a region - its country said, or "Washington State" / "the state of Georgia" -> why it drops, or ""
    (sc["items"] changed in place). Never raises (a map error: the scene drops)"""
    G = _geo()
    if G is None:
        return "its places cannot be read on this PC (the map module)"
    try:
        return _place_said_(sc, text, G, before, after)
    except Exception as e:                               # noqa: BLE001
        return f"its places cannot be read on this PC ({type(e).__name__})"


def _place_said_(sc, text, G, before="", after=""):
    items = [it for it in sc.get("items") or [] if isinstance(it, dict)]
    skip, found = _namesakes(), _places_said(text, G, before, after)
    cn = {id(it): _pcountry_of(G, it.get("label")) for it in items if it.get("kind") == "country"}
    cs = [c for c in cn.values() if c]
    a3 = {c: G._names()[G._key(c)][1] for c in cs}
    reg = {id(it): _ppin_of(G, it.get("label"), cs) if cs else None for it in items if it.get("kind") == "pin"}

    def heard(it):                                    # -> "firm" / "namesake" / "" (not said)
        if it.get("kind") == "country":
            hs = [(w, q) for w, h, q in found if cn[id(it)] and h.get("country") == cn[id(it)]]
        else:
            r, hs = reg[id(it)], []
            for w, h, q in found:
                r2 = G.resolve_pin(h["region"], cs) if r and h.get("region") else None
                if r2 and (r2["country"], r2["name"]) == (r["country"], r["name"]):
                    hs.append((w, q))
        if any(w not in skip or (q and it.get("kind") == "pin") for w, q in hs):
            return "firm"
        return "namesake" if hs else ""
    said_ = {id(it): heard(it) for it in items}
    firm = {id(it) for it in items if said_[id(it)] == "firm"}
    named = {a3.get(cn[id(it)]) for it in items if it.get("kind") == "country" and id(it) in firm}
    pins_in, keep = set(), []
    for it in items:
        r = reg.get(id(it))
        if it.get("kind") == "pin" and r and (id(it) in firm or (said_[id(it)] == "namesake" and r["country"] in named)):
            pins_in.add(r["country"])
    for it in items:
        if it.get("kind") == "pin":
            r = reg.get(id(it))
            if r and r["country"] in pins_in and (id(it) in firm or (said_[id(it)] == "namesake" and r["country"] in named)):
                keep.append(it)
            continue
        if id(it) in firm or (said_[id(it)] == "namesake" and firm) or a3.get(cn.get(id(it))) in pins_in:
            keep.append(it)                           # (said; a namesake with a place said too; named by its region: Texas)
            continue
        return (f"its country {str(it.get('label'))[:28]!r} is not said in its shot" +
                (" (a namesake: another place of the scene must be said too)" if said_[id(it)] == "namesake" else ""))
    sc["items"] = keep
    return ""


def said(sc, words, t0, t1):
    """a checked scene against the words said in its shot [t0, t1): every at_word said there, every number said there (plan_gemini.
    unsaid_numbers - its K / M / B, its unit; a gauge's percent also as a share word: _fractions), a quote word for word (its shot
    +- 6 s) -> why it drops, or \"\". (R1) A number's at_word is first set to the word as said (fit_words: '$429,000.' for
    '429,000') - the scene is changed in place, so the caller keeps the fitted copy; round 5: a 4-digit value takes the comma it
    is said with (_group_said), a quote that is the narration's report of what was said drops (_reported)"""
    from studio import plan_gemini as PG
    ws = [w for w in words or [] if isinstance(w, dict)]
    fit_words(sc, ws, t0, t1)
    _group_said(sc, ws, t0, t1)                       # (R1 round 5: "2000" said "2,000" draws "2,000ft", never "2000ft")
    wide = _said_norm(" ".join(str(w.get("w", "")) for w in ws if t0 - 6 <= _f(w.get("s")) < t1 + 6))
    if sc.get("beat") == "place":                     # (RI3 SC3: its places said - a region not said dropped, the scene kept;
        wt = sorted(ws, key=lambda w: _f(w.get("s")))   # unit 2b: its own shot's words; 2c: words either side as context - "New
        jn = lambda xs: " ".join(str(w.get("w", "")) for w in xs)   # noqa: E731 - | Mexico" across a cut is no Mexico; round 3:
        why_ = _place_said(sc, jn([w for w in wt if t0 <= _f(w.get("s")) < t1]),   # in time order, 3 words before ("Gulf of |
                           before=jn([w for w in wt if _f(w.get("s")) < t0][-3:]),   # Mexico"), 2 after)
                           after=jn([w for w in wt if _f(w.get("s")) >= t1][:2]))
        if why_:
            return why_
    from studio import tplsync as TS
    win = [TS._norm(w.get("w", "")) for w in _rwin(ws, t0, t1)]   # (R1 round 2: the render's own window - never its shot's last 0.3 s)
    on = _on(sc, ws, t0, t1)                                       # (R1 round 3: its items only from the scene's own start on)
    iwin = [TS._norm(w.get("w", "")) for w in _rwin(ws, on, t1)]
    late = [str(w.get("w", "")) for w in ws if t1 - RENDER_END <= _f(w.get("s")) < t1]
    early = [str(w.get("w", "")) for w in ws if t0 - TS.LEAD - 0.05 <= _f(w.get("s")) < on - TS.LEAD - 0.05]
    sp = lambda: PG.spoken_numbers(ws, t0, t1, spelled=True)
    spans_ = {}                                       # (RI3 R2a-3: each row's words as said - where: its at_word is said there)

    def heard(aw, w_=None):                           # (the render's own rule - tplsync: the start of ONE word in its normal
        a = TS._norm(aw) if isinstance(aw, str) else ""   # form; "$8.45" never takes "8.45", "8.45 million" is no word)
        return bool(a) and " " not in a and any(w.startswith(a) for w in (win if w_ is None else w_))

    def among(aw, raw):                               # (its message only: said there as written, or as the same number - fit_words)
        a = TS._norm(aw) if isinstance(aw, str) else ""
        if not a or " " in a:
            return False
        nc = _numcore(aw) if re.search(r"\d", aw) else ""
        return any(TS._norm(w).startswith(a) or (nc and _numcore(w) == nc and _core(w).startswith(_core(aw))) for w in raw)
    if sc.get("at_word") and not heard(sc.get("at_word")):
        return ("its at_word is said too late in its shot (its last 0.3 s: it would show before it is said)"
                if among(sc.get("at_word"), late) else "its at_word is not said in its shot")
    for tp in ([{"value": sc.get("title")}] if re.search(r"\d", str(sc.get("title") or "")) else []):
        miss = PG.unsaid_numbers(tp, sp)
        if miss:
            return f"its title: {miss[0]}"
    for i, it in enumerate(sc.get("items") or []):
        if not isinstance(it, dict):
            continue
        if not heard(it.get("at_word"), iwin):
            aw_ = f"item {i + 1}'s at_word {str(it.get('at_word'))[:20]!r}"
            return (f"{aw_} is said too late in its shot (its last 0.3 s: it would show before it is said)"
                    if among(it.get("at_word"), late) else
                    f"{aw_} is said before its scene comes on ({on:.2f} s, on its first item's word: the render would not time it - "
                    f"the whole scene would run at its own pace)" if among(it.get("at_word"), early) else
                    f"{aw_} is not said in its shot")
        k = it.get("kind")
        vside = k in ("from", "to", "figure") and it.get("value") is not None   # (RI3 R2c / R2d: a versus side's number, an
        #                                                                          explain figure's - a stat's own checks)
        tps = ([{"value": it.get("value"), "suffix": it.get("suffix"), "label": it.get("label")}] if k == "stat" or vside else
               [{"value": it.get("value"), "suffix": "%"}, {"value": it.get("text")}] if k == "gauge" else   # (its dial's text)
               [{"value": x} for x in it.get("values") or []] if k == "chart" else [])
        own = len(tps)                                 # (the dial's own value / text: a share word may say them - R1)
        tps += [{"value": x} for x in ([it.get("label")] + list(it.get("labels") or []) + [it.get("by")]   # (RI3 SC1b review:
                                       + ([it.get("text")] if k in ("row", "event", "node") else [])   #  a number on screen is
                                       + ([it.get("date")] if k == "event" else []))   #  said there; RI3 R2a / R2b: a row's, an event's
                if isinstance(x, str) and re.search(r"\d", x)]
        fr = _fractions(ws, t0, t1) if k == "gauge" else set()
        for j, tp in enumerate(tps):
            miss = PG.unsaid_numbers(tp, (lambda fr=fr: sp() | fr) if fr and j < own else sp)
            if miss:
                return f"item {i + 1}: {miss[0]}"
        if k == "stat" or vside:                      # (its size said too: "8.45 million" never draws "$8.45T" - the shared check
            mg = MAG.get(re.sub(r"[^a-z]", "", (str(it.get("suffix") or "").strip().split() or [""])[0].lower()))   # reads it raw)
            nv = num(it.get("value"))
            if mg and nv is not None and not any(PG._isclose(abs(nv) * mg, abs(x)) for x in sp()):
                return f"item {i + 1}: {it.get('value')} {str(it.get('suffix') or '').strip()} is not the size said in its shot"
        if k == "quote" and str(it.get("by") or "").strip():   # (who said it: only a name the script says - never one added)
            alls = set(_said_norm(" ".join(str(w.get("w", "")) for w in ws)).split())
            need = [x for x in _said_norm(it.get("by")).split() if len(x) > 1]
            if need and not all(x in alls for x in need):
                return f"item {i + 1}'s 'by' is not named in the script"
        if k == "quote":
            q = _said_norm(it.get("text"))
            if not q or f" {q} " not in f" {wide} ":           # (word for word, on word bounds)
                return f"item {i + 1}'s quote is not said word for word"
            rep = _reported(it.get("text"), ws, t0, t1)   # (R1 round 5: the quotes sample drew the narration's "She tells the
            if rep:                                          #  controller they're picking up ice" in quote marks)
                return f"item {i + 1}'s quote {rep}"
        if k == "row":                                # (RI3 R2a: a list row shows only words said; R2a-2: AS said - in their
            why_ = _row_said(it.get("text"), ws, t0, t1, spans_.setdefault(i, []))   #  order, near-verbatim, in its own
            #                                                                                 shot; its numbers above)
            if why_:
                return f"item {i + 1}'s row {why_}"
        if k == "node" and isinstance(it.get("text"), str):   # (RI3 R2d: a node's words AS said - a list row's rule)
            why_ = _row_said(it["text"], ws, t0, t1, spans_.setdefault(i, []))
            if why_:
                return f"item {i + 1}'s node {why_}"
        if k in ("from", "to") and isinstance(it.get("text"), str):   # (RI3 R2c: a side of words AS said - a list row's rule)
            why_ = _row_said(it["text"], ws, t0, t1, spans_.setdefault(i, []))
            if why_:
                return f"item {i + 1}'s side {why_}"
        if vside:                                     # (RI3 R2c-2: a side's number - its at_word one of the words it is said
            spans_.setdefault(i, []).extend(_vs_num_spans(it, ws, t0, t1, to_side=k == "to"))   # with, never "price")
        if k == "event":                              # (RI3 R2b / R2b-2: an event's date and caption AS said - ONE claim, said
            why_ = _event_said(it.get("date"), it.get("text"), ws, t0, t1, spans_.setdefault(i, []))   #  together; its numbers
            if why_:                                                                                    #  above)
                return f"item {i + 1}'s {why_}"
    if sc.get("beat") == "versus" and versus_on():    # (RI3 R2c / R2c-5: the arrow's claim - its from and its to ONE change, a
        vsp_ = {}                                     #  fact - first; then each side's at_word on THAT pair's own words)
        why_ = _versus_said(sc, ws, t0, t1, spans=vsp_)
        if why_:
            return why_
        spans_.update(vsp_)
    if sc.get("beat") == "explain" and explain_on():  # (RI3 R2d: each arrow's claim - its two items ONE relation, a fact -
        xsp_ = {}                                     #  first; then each arrow's at_word on the words between its items)
        why_ = _explain_said(sc, ws, t0, t1, spans=xsp_)
        if why_:
            return why_
        spans_.update(xsp_)
    if sc.get("beat") in ("list", "timeline", "versus", "explain"):   # (RI3 R2a .. R2d: its items in the order said - the render's
        why_ = _rows_in_order(sc, ws, on, t1, spans_)  #  R2a-3: each on a word said WITH its own words)
        if why_:
            return why_
    return ""


_NEG = frozenset({"not", "no", "never", "nor", "neither", "none", "nobody", "nothing", "nowhere", "without", "cannot"})   # (R2a-3:
#                                                                 a word that turns a claim round - never one left out of a row)
_CLAUSE = re.compile(r"[,.;:!?\u2026][\"'\u201d\u2019)\]]*$")   # (R2a-3: a said word that ends a clause - a row never runs past it)


def _fold(x):
    """(RI3 R2a-3) a word as both sides of a row's check read it: its 's off, its accents off ("Montreal's" = "MONTREAL")"""
    x = re.sub(r"'s$", "", x)
    return "".join(c for c in unicodedata.normalize("NFKD", x) if not unicodedata.combining(c))


def _row_said(text, ws, t0, t1, spans=None, runs=None):
    """(RI3 R2a-2 / R2a-3) a list row's words as said in its shot (from 1.5 s before its start): every word said - a word with a
    letter or a dot / an apostrophe between digits as WRITTEN ("N41", "3RD", "10.11.2025": never read as a number, nor a number with
    free letters, "3CLICKHERE"); both sides read alike (_fold: 's, accents); in the row's own order, each at most ROW_GAP said words
    after the one before - never past a word that ends a clause, never a NOT left out ("ENGINE DID FAIL" for "the engine did not
    fail"), nor one just before it ("no radio worked"); a number of the row said WHERE it shows it - between the words it stands
    between (up to 3 said words more for each), just before its first word or just after its last, in its clause (plan_gemini's own
    reading of the words there). spans (a list): gets each place it is said (its first and last said word's time); runs (a list,
    R2b-3): each place as its first and last said token -> why it drops, or "" """
    from studio import plan_gemini as PG
    said_, raw_, end_, send_, wd_, start_ok = _said_tokens(ws, t0, t1)
    toks = _said_norm(text).split()
    num_ = lambda x: re.fullmatch(r"\d+(?:\.\d+)?", x) is not None   # noqa: E731
    have = set(said_)
    miss = [x for x in toks if not num_(x) and _fold(x) not in have]
    if miss:
        return f"holds {miss[0][:24]!r}, a word not said in its shot"
    seq, nums, lead = [], [], []                      # (each word of the row with the numbers just before it)
    for x in toks:
        if num_(x):
            nums.append(num(x))
        else:
            if not seq:
                lead = nums
            seq.append((_fold(x), nums if seq else []))
            nums = []
    trail = nums
    if not seq:
        return ""                                    # (a row of numbers only: each checked as said)
    neg = lambda i: raw_[i] in _NEG or raw_[i].endswith("n't")   # noqa: E731

    def has(vals, a, b):                             # (these numbers said by the said words a .. b-1)
        g = []
        for i in range(max(0, a), min(len(said_), b)):
            if not g or g[-1] is not wd_[i]:
                g.append(wd_[i])
        sp_ = PG.spoken_numbers([{"w": str(w.get("w", "")), "s": 0.0} for w in g], -1.0, 1.0, spelled=True)
        return all(v is not None and any(PG._isclose(abs(v), abs(s)) for s in sp_) for v in vals)
    memo = {}

    def fits(k, j):                                  # (word k of the row said at j: the rest after it -> its last word's place)
        if (k, j) not in memo:
            r = None
            if k + 1 == len(seq):
                r = j
            else:
                x, nv = seq[k + 1]
                for m in range(j + 1, min(len(said_), j + ROW_GAP + 3 * len(nv) + 1)):
                    if said_[m] != x or any(end_[i] for i in range(j, m)) or any(neg(i) for i in range(j + 1, m)):
                        continue
                    if nv and not has(nv, j + 1, m):
                        continue
                    r = fits(k + 1, m)
                    if r is not None:
                        break
            memo[(k, j)] = r
        return memo[(k, j)]
    found = []
    for j in range(len(said_)):
        if said_[j] != seq[0][0]:
            continue
        a = j
        if lead:                                     # (its leading numbers: said just before it, in its clause)
            a = j
            while a - 1 >= 0 and j - (a - 1) <= 3 * len(lead) and not end_[a - 1]:
                a -= 1
            if not has(lead, a, j) or any(neg(i) for i in range(a, j)):
                continue
        if a - 1 >= 0 and neg(a - 1):
            continue                                 # (never a NOT just before it: "no radio worked")
        e = fits(0, j)
        if e is None:
            continue
        z = e
        if trail:                                    # (its trailing numbers: said just after it, in its clause)
            while z + 1 < len(said_) and z + 1 - e <= 3 * len(trail) and not end_[z]:
                z += 1
            if z == e or not has(trail, e + 1, z + 1) or any(neg(i) for i in range(e + 1, z + 1)):
                continue
        found.append((a, z))
    if not found:
        return "is not said as written (its words in their order, a word left out at most, in its clause, in its shot)"
    if spans is not None:
        spans += [(_f(wd_[a].get("s")), _f(wd_[z].get("s"))) for a, z in found]
    if runs is not None:
        runs += found
    return ""


_SENT = re.compile(r"[.;!?\u2026][\"'\u201d\u2019)\]]*$")   # (R2b-2: a said word that ends a sentence)


def _said_tokens(ws, t0, t1, join_dates=False):
    """(RI3 R2a-3 / R2b-2) the said words of a shot from 1.5 s before its start, as tokens: as read (_fold), as said, whether one ends a
    clause (, . ; : ! ?) or a sentence (. ; ! ?), its word; and whether the first one opens a sentence (nothing said before it, or a
    word that ends one) -> (said_, raw_, end_, send_, wd_, start_ok). join_dates (R2b-3 / R2b-5 / R2b-7): a day's comma before
    its year ("March 5, 1984", "March 5th, 1984") or a month's ("March, 1984") ends no clause; nor does "Mr." / "St." / "U.S."
    before a name"""
    src = sorted((w for w in ws or [] if isinstance(w, dict) and t0 - 1.5 <= _f(w.get("s")) < t1), key=lambda w: _f(w.get("s")))
    said_, raw_, end_, send_, wd_ = [], [], [], [], []
    for w in src:
        tk = _said_norm(w.get("w", "")).split()
        s_ = str(w.get("w", "")).strip()
        for q, x in enumerate(tk):
            said_.append(_fold(x))
            raw_.append(x)
            end_.append(q == len(tk) - 1 and bool(_CLAUSE.search(s_)))
            send_.append(q == len(tk) - 1 and bool(_SENT.search(s_)))
            wd_.append(w)
    if join_dates:                                   # (R2b-4 / R2b-5: "March 5, 1984", "March 5th, 1984", "March, 1984")
        for i in range(len(raw_) - 1):
            if not end_[i] or send_[i] or not str(wd_[i].get("w", "")).strip().endswith(",") \
                    or not re.fullmatch(r"\d{3,4}", raw_[i + 1]) or not 1000 <= int(raw_[i + 1]) <= 2999:
                continue
            m_ = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?", raw_[i])
            if (m_ and i > 0 and said_[i - 1] in _MONTHS and 1 <= int(m_.group(1)) <= 31) or said_[i] in _MONTHS:
                end_[i] = False
        for i in range(len(raw_) - 1):                # (R2b-7: "Mr." / "St." / "U.S." end no sentence before a name - "Reportedly,
            if raw_[i] in _ABBR and end_[i] and wd_[i] is not wd_[i + 1] \
                    and str(wd_[i + 1].get("w", "")).strip()[:1].isupper():   # Mr. Smith bought her in 1999" is ONE sentence)
                end_[i] = send_[i] = False
    before = [w for w in ws or [] if isinstance(w, dict) and _f(w.get("s")) < t0 - 1.5]
    pw = max(before, key=lambda w: _f(w.get("s"))) if before else None
    return said_, raw_, end_, send_, wd_, pw is None or bool(_SENT.search(str(pw.get("w", "")).strip()))


_MONTHS = frozenset("january february march april may june july august september october november december jan feb mar apr jun "
                    "jul aug sep sept oct nov dec".split())   # (R2b-4: a date's month)
_CONNECT = frozenset({"in", "on", "during"})   # (R2b-3 / R2b-4: the one word a date follows its caption by)
_NUM_WORDS = frozenset("zero oh one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                       "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand and first "
                       "second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth "
                       "sixteenth seventeenth eighteenth nineteenth twentieth thirtieth".split())   # (R2b-3: a number said in words)
_TIMEW = frozenset({"in", "on", "during", "then", "later", "finally", "early", "late", "mid", "the", "of", "spring", "summer",
                    "autumn", "fall", "winter", "year", "years", "month", "months", "week", "weeks", "day", "days", "decade",
                    "decades", "century", "next", "following", "same", "that", "a", "an", "just", "only", "soon", "shortly",
                    "eventually", "again", "also", "end", "back", "earlier", "ago", "already", "way"}) | _NUM_WORDS | _MONTHS
#                    (R2b-4 .. R2b-8: the words of a time phrase - "A year later, in 2001,", "In the spring of 1999", "In March of
#                    1984", "Back in 1999,", "Two years ago, in 2001,")
_TQUAL = frozenset({"by", "before", "after", "until", "till", "since", "from", "to", "through", "prior", "pre", "post", "past",
                    "within", "between", "than", "beyond", "towards", "toward"})   # (R2b-5: a word that makes a date a bound, never
#                                                                                    the date - "by the spring of 1999", "pre-1999")
_HEDGE = frozenset({"almost", "nearly", "barely", "hardly", "scarcely", "rarely", "practically", "virtually", "narrowly"})   # (R2b-6:
#                                         a word that makes what happened not happen - in its clause: "She almost sank in 1999")
_APPROX = frozenset({"about", "around", "roughly", "approximately", "approx", "circa", "nearly", "almost"})   # (R2b-6: a date
#                                       said as a guess - right before its time phrase or right after it: "in about 1999", "1999,
#                                       roughly" - "sailed around the world" elsewhere in its sentence is no guess at its date)
_DOUBT = frozenset({"supposedly", "reportedly", "allegedly", "possibly", "probably", "perhaps", "maybe", "likely", "unlikely",
                    "apparently", "reputedly", "seemingly", "presumably", "ostensibly", "purportedly", "arguably", "estimated",
                    "say", "says", "said", "rumor", "rumors", "rumored", "rumour", "rumours", "rumoured", "legend", "myth",
                    "believe", "believed", "believes", "thought", "think", "thinks", "suspect", "convinced", "adamant",
                    "suspected", "suspects", "guess", "guessed", "unclear", "unknown", "unconfirmed", "uncertain", "doubt",
                    "doubts", "doubtful", "disputed", "false", "untrue", "wrong", "incorrect", "mistaken", "mistakenly",
                    "wrongly", "falsely", "erroneously", "fake", "hoax", "theory", "seems", "seemed", "appears", "appeared",
                    "instead", "rather", "except", "excepting", "unsuccessfully", "unsuccessful", "either", "technically",
                    "nominally", "theoretically", "alleged", "reported", "purported", "suggest", "suggests", "suggested",
                    "suggesting", "possible", "probable", "speculated", "speculation", "unverified", "unproven", "unsure",
                    "presumed", "assumed", "deny", "denies", "alleges", "allegation", "allegations", "assume", "assumes",
                    "assumption", "assumptions", "misconception",
                    "misconceptions", "belief", "beliefs", "folklore", "hearsay", "lore", "told", "lied",
                    "fraud", "bogus", "allege", "alleging", "accuse", "accuses", "accused", "accusing", "accusation",
                    "accusations", "contend", "contends", "contended", "argue", "argues", "argued", "testified", "testify",
                    "testifies", "swore", "assert", "asserts", "asserted", "aver", "avers", "averred", "estimate", "estimates",
                    "reckon", "reckons", "reckoned", "predict", "predicts", "predicted", "feared", "speculate", "speculates",
                    "theorize", "theorizes", "theorized", "theorise", "theorises", "theorised", "recount", "recounts",
                    "recounted", "contending", "testifying", "asserting", "denying", "purports", "insistent"})   # (R2b-5 .. R2b-13:
#                      a doubt or a "not this" over its whole SENTENCE - "Reportedly, ...", "..., allegedly", "Reports suggest
#                      ...", "Most people assume ...", "Instead of being sold in 1999, she was scrapped", "Every yacht except
#                      her was sold in 1999")
_DOUBT2 = frozenset({("at", "least"), ("on", "paper"), ("in", "theory"), ("so", "called"), ("story", "goes"),
                     ("folklore", "has"), ("legend", "has"), ("different", "story"), ("listed", "as"), ("billed", "as"),
                     ("advertised", "as"), ("marketed", "as"), ("a", "lie"), ("the", "lie"), ("complete", "lie"),
                     ("outright", "lie"), ("all", "lies"), ("pure", "lies"), ("word", "is"), ("i", "heard"), ("i've", "heard"),
                     ("we've", "heard"), ("word", "has"), ("i", "hear"), ("we", "hear")})   # (R2b-6 .. R2b-13: the same, two
#                      words - "sold, on paper, in 1999", "..., a lie the broker told", "Word has it ..."; "lying about" only
#                      before no number: never "lying about a mile off")
_CORRECT2 = frozenset({("in", "fact"), ("in", "reality"), ("in", "truth")})   # (R2b-8: a correction - only AFTER the claim's clause
#                       or opening the next sentence, as "actually": "..., in fact, she was leased", "In fact, she was scrapped." -
#                       never "She was, in fact, built in 1984")
_CORRECT_OPEN = frozenset({("the", "truth"), ("the", "reality"), ("the", "fact")})   # (R2b-9: opening the NEXT sentence only -
#                       "Most people assume ... The truth is she was built in 2001.")
_TRUE = frozenset({"true", "happened", "happen", "correct", "accurate", "right", "case"})   # (R2b-6: after a NOT, the claim taken back -
#                     "..., but that is not true", "That never happened." - "so" only as "not so" ending its sentence)
_FAIL = frozenset({"failed", "fail", "fails", "failing", "tried", "try", "tries", "trying", "attempted", "attempt", "attempts",
                   "refused", "refuse", "unable", "planned", "plan", "plans", "planning", "hoped", "hope", "hoping", "wanted",
                   "want", "wanting", "intended", "meant", "expected", "supposed", "due", "scheduled", "slated",
                   "escaped", "escape", "avoided", "avoid", "spared", "prevented", "postponed", "aborted", "delayed", "missed",
                   "cancelled", "canceled", "denied", "gonna", "gotta", "wanna", "hafta", "preparing", "aiming", "threatened",
                   "threatening", "verge", "brink", "proposed", "collapsed", "hopes", "wants", "expects", "expect", "intends",
                   "intend", "aims", "aim", "aimed", "seeks", "seek", "seeking", "promised", "promises", "vowed", "pledged",
                   "wishes", "wished", "anticipates", "anticipated", "rejected", "shelved", "dreamed", "dreamt", "discussed",
                   "mulling", "mulled", "proposes", "offered", "considering", "contemplating", "contemplated", "asked", "asks",
                   "ask", "requested", "urged", "demanded", "begged", "pressed", "lobbied", "advised", "recommended",
                   "pleaded"})   # (R2b-5 .. R2b-8: a word that says the thing did NOT
#                      happen as such - or is only planned: "Scott hopes to sell her in 2027"; "due to the fire" is a cause)
_PLAN2 = frozenset({("to", "be"), ("set", "to"), ("poised", "to"), ("ready", "to"), ("bound", "to"), ("had", "to"),
                    ("has", "to"), ("have", "to"), ("needed", "to"), ("need", "to"), ("needs", "to"), ("was", "to"),
                    ("were", "to"), ("is", "to"), ("are", "to"), ("other", "than"), ("all", "but"), ("about", "to"),
                    ("looking", "to"), ("came", "close"), ("come", "close"), ("comes", "close"), ("came", "within"),
                    ("fell", "through"), ("falling", "through"), ("called", "off"), ("was", "going"), ("were", "going"),
                    ("is", "going"), ("are", "going"), ("going", "to"), ("yet", "to"), ("still", "to"), ("has", "yet"),
                    ("had", "yet"), ("turned", "down"), ("decided", "against"), ("decided", "to"), ("agreed", "to"),
                    ("offered", "to"), ("declined", "to"), ("decline", "to"), ("declines", "to"), ("opted", "against"),
                    ("ruled", "out"), ("talked", "about"), ("thinking", "of"), ("thinking", "about"), ("idea", "of"),
                    ("toyed", "with"), ("flirted", "with"), ("danger", "of"), ("risk", "of"), ("came", "near"), ("fell", "apart"),
                    ("backed", "out"), ("dropped", "out"), ("sought", "to"), ("willing", "to"), ("prepared", "to"),
                    ("eager", "to"), ("keen", "to"), ("in", "talks"), ("in", "negotiations")})   # (R2b-5 .. R2b-12:
#                      a plan, a must, a near miss or an exception, never a fact - "was to be sold", "all but sunk", "about to
#                      sink", "came close to being sold", "she's going to", "had yet to leave", "decided against selling")
_RETRACT2 = frozenset({("pulled", "out"), ("backed", "out"), ("fell", "through"), ("called", "off"), ("never", "happened"),
                       ("went", "wrong"), ("fell", "apart"), ("walked", "away"), ("dropped", "out"),
                       ("walked", "off"), ("cold", "feet"), ("second", "thoughts"), ("the", "plug"), ("lost", "interest"),
                       ("bowed", "out"), ("backed", "away"),
                       ("fairy", "tale"), ("tall", "tale"), ("thrown", "out")})   # (R2b-7 .. R2b-20: the
#                                             claim undone after a "but" or in the next sentence - "..., but the
#                                             buyer pulled out" - never a new claim: "..., but she never left Taiwan")
_UNDONE = frozenset({"cancelled", "canceled", "reversed", "voided", "annulled", "undone", "rescinded", "aborted",
                     "revoked", "fabricated", "invented", "myth", "hoax", "false", "untrue", "fiction",
                     "reneged", "defaulted", "nonsense", "rubbish", "hogwash", "baloney", "bunkum", "fable", "quashed"})   # (R2b-7 ..
#                      R2b-20: the same, one word - "..., but the sale was cancelled", "The story is a myth.", "the seizure was
#                      quashed"; never "collapsed" alone - the deal's own failure only, _FAIL_DEALN: "the quote collapsed")
_DONE_W = frozenset({"closed", "completed", "finalized", "finalised", "materialized", "materialised", "finished", "happened",
                     "occurred", "proceeded", "paid", "arrived", "showed", "signed", "ahead", "delivery", "place", "possession",
                     "fruition", "through", "close", "complete", "finalize", "finalise", "happen", "proceed", "pay", "materialize",
                     "materialise", "occur", "sign", "settle", "settled", "transfer", "transferred", "clear", "cleared", "fund",
                     "funded", "came", "come", "got", "turned", "work", "worked", "pan", "panned", "paying"})   # (R2b-8 .. R2b-19: after
#                                                                   "not" / "never" - "..., but the deal never closed", "the buyer
#                                                                   never paid"; _DONE_P / _DONE_GEN / _PRESENCE draw on it)
_DEAL = frozenset({"deal", "deals", "sale", "sales", "purchase", "transaction", "contract", "offer", "it", "buyer", "buyers",
                   "financing", "funding", "money", "payment", "bid", "agreement", "paperwork", "closing", "delivery", "handover",
                   "loan", "mortgage", "escrow", "listing", "transfer", "check", "cheque", "funds", "cash",
                   "deposit", "payments", "papers", "talks", "negotiations", "purchaser", "purchasers"})   # (R2b-9 .. R2b-16:
#                   the deal and its people - "never closed" undoes the claim only said of them, never "the new owners never
#                   finished the refit")
_BUYERW = frozenset({"buyer", "buyers", "purchaser", "purchasers"})   # (R2b-16: the deal's people - never its object, nor a
#                   passive's subject: "The buyer was killed in the crash.")
_DEALO = frozenset({"deal", "sale", "purchase", "transaction", "contract", "offer", "financing", "funding", "loan", "mortgage",
                    "escrow", "transfer", "payment", "payments", "check", "cheque", "agreement", "closing", "bid", "deposit", "funds",
                    "money", "cash", "paperwork", "handover", "delivery", "talks", "negotiations"})   # (R2b-16: a verb's deal
#                   object - "killed the deal", "pulled the financing" - never "killed sales", "dropped the listing price")
_DEAL_PRE = frozenset({"whole", "entire", "pending", "planned", "proposed", "new", "agreed"})   # (R2b-16: "killed the whole deal")
_OUT_ADV = frozenset({"again", "too", "later", "early", "late", "today", "altogether", "entirely", "completely", "outright",
                      "off", "soon", "afterwards", "afterward", "then", "now", "back", "anyway", "instead", "first"})   # (R2b-16 /
#                   R2b-20: an adverb after the pair or the object - never the object itself: "pulled out of the business soon
#                   after" - its head is "business")
_TIME_OBJ = frozenset({"next", "following", "same", "day", "week", "month", "year", "morning", "night", "last", "days", "weeks",
                       "months", "years", "hours", "hour", "minutes", "minute", "moment", "moments", "few", "couple",
                       "afternoon", "evening", "weekend", "eve", "time", "later", "earlier", "before"})   # (R2b-16 .. R2b-19:
#                   the head of a time phrase after "pulled out" - "the very next day", "a few days later" - never a thing)
_PULL_OBJ = frozenset({"engines", "anchors", "lines", "stakes", "everything", "all", "seats", "carpets", "wiring", "tanks", "plugs",
                       "fittings", "panels"})   # (R2b-17: a thing pulled out - "pulled out all the stops", "pulled out the engines")
_PULL_THING = _PULL_OBJ | frozenset({"engine", "anchor", "seat", "stop", "stops", "plug", "line", "panel", "tank", "carpet",
                                     "fitting", "stake", "cabinets", "interior", "mast", "masts", "generator", "generators",
                                     "batteries", "battery", "pump", "pumps", "shaft", "propeller", "rudder", "windows", "furniture",
                                     "galley", "teak", "deck", "decks", "toilet", "toilets", "electronics", "diesel",
                                     "diesels", "motor", "motors", "gearbox", "transmission", "bulkhead", "bulkheads", "wall",
                                     "walls", "winch", "winches", "stove", "wheel", "helm", "radar", "bunks", "settee", "sink",
                                     "thrusters", "stabilizers", "rigging", "cabin", "headliner", "floorboards", "tankage",
                                     "plumbing", "pipes", "hoses", "wires", "cables", "lights"})   # (R2b-18 / R2b-19: a part
#                   pulled out - the HEAD of the object keeps "pulled out" no undo: "pulled out the old diesel"; never a time, a
#                   deal, a reason or anything else: "pulled out the very next day", "its financing", "after the engine survey")
_OBJ_STOP = frozenset({"within", "without", "amid", "despite", "per", "via", "beyond", "toward", "towards", "upon", "against",
                       "between", "among", "inside", "outside", "throughout", "near", "like", "than", "past"})   # (R2b-19: more
#                   words an object's noun phrase never runs past - "closed within the window")
_SAFE_W = frozenset({"unharmed", "unhurt", "uninjured", "unscathed", "alive", "safely", "intact", "injured", "hurt", "shaken",
                     "bruised"})   # (R2b-19: "Both pilots walked away unharmed." - a crash's survivors, never a deal undone)
_THROUGH_THING = frozenset({"deck", "decks", "ice", "floor", "floors", "cracks", "roof", "hatch", "net", "window", "hole", "hull",
                            "planks", "boards", "clouds", "water", "surface", "trapdoor", "skylight", "glass",
                            "cockpit"})   # (R2b-18: a thing fallen through - "fell through the deck"; never "the following week")
_OUT_PLACE = frozenset({"slip", "berth", "harbor", "harbour", "marina", "port", "dock", "yard", "boatyard", "shipyard", "hangar",
                        "garage", "driveway", "channel", "race", "competition", "regatta", "rally", "water", "way", "storm",
                        "spot", "inlet", "bay", "river", "canal", "lock", "mooring", "anchorage", "parking", "business",
                        "industry", "company", "firm", "market", "game", "trip", "voyage", "passage",
                        "crossing"})   # (R2b-18 .. R2b-22: a place or a trip backed or pulled out of - "backed out of
#                   the slip", "pulled out of the business", "backed out of the delivery trip"; never "out of buying her", "out of
#                   the whole thing")
_CLOSE_THING = frozenset({"gap", "distance", "door", "doors", "hatch", "hatches", "lid", "valve", "valves", "throttle", "loop",
                          "lead", "deficit", "shop", "yard", "factory", "plant", "office", "marina", "road", "channel", "airport",
                          "base", "port", "harbor", "harbour", "window", "windows", "curtains", "eyes"})   # (R2b-18: a thing
#                   closed - "never closed the gap"; never "never closed the deal", "never closed in time")
_PRESENCE = frozenset({"showed", "arrived", "possession", "through", "ahead", "place", "delivery"})   # (R2b-18: a done word of
#                   the deal's people besides a payment - "the buyer never showed up / arrived / took possession / came through";
#                   never "the buyer never got to enjoy her", "the bank never turned a profit")
_SALEV = frozenset({"sold", "bought", "purchased", "acquired", "sell", "buy", "selling", "buying"})   # (R2b-17: a sale said as a
#                   verb - its people undo it: "She was sold in 2005, and he never paid")
_RETRACT_PEOPLE = frozenset({("backed", "out"), ("back", "out"), ("backs", "out"), ("pulled", "out"), ("pull", "out"),
                             ("pulls", "out"), ("walked", "away"), ("walk", "away"), ("bowed", "out"), ("bow", "out"),
                             ("dropped", "out"), ("drop", "out"), ("cold", "feet"), ("second", "thoughts"),
                             ("lost", "interest")})   # (R2b-17 / R2b-18: a
#                   withdrawal by the deal's people - never the boat's own fate: "and she fell apart within a year")
_LEGALN = frozenset({"seizure", "seizures", "case", "ruling", "charges", "lawsuit", "suit", "arrest", "detention",
                     "impoundment", "forfeiture", "sanctions", "ban", "injunction", "freeze", "lien", "verdict", "conviction",
                     "judgment", "judgement", "embargo"})   # (R2b-20 / R2b-21: a legal act - its undo: "the seizure was thrown out /
#                   lifted / quashed", "A judge threw out the case." - never "order": "At the owner's order she was lifted out")
_LIFTN = frozenset({"seizure", "seizures", "arrest", "detention", "impoundment", "sanctions", "ban", "injunction", "freeze", "lien",
                    "embargo"})   # (R2b-21: what is lifted when it is undone - "the seizure was lifted")
_LEGAL_UNDO = frozenset({"dismissed", "overturned", "threw", "thrown", "struck", "vacated", "quashed", "voided",
                         "annulled", "dropped", "withdrew", "withdrawn"})   # (R2b-21 / R2b-22: a legal act undone, active or passive - "A judge threw out the case.", "The charges
#                   were dismissed.", "The court overturned the seizure." - a legal word its object or its passive's subject)
_DOC_N = frozenset({"list", "log", "logs", "manual", "records", "file", "files", "register", "registry", "website", "papers",
                    "documents"})   # (R2b-21: a document - "according to the crew list" cites it, never a party's word)
_CLAIMANT = frozenset({"owner", "owners", "seller", "sellers", "buyer", "buyers", "broker", "brokers", "family", "locals", "rumor",
                       "rumors", "rumour", "rumours", "legend", "captain", "skipper", "crew"})   # (R2b-20: "according to the owner" -
#                   a party's own word, a doubt - never "according to the records")
_DEAL_GATED = frozenset({("called", "off"), ("went", "wrong"), ("walked", "off"), ("walked", "away"), ("walk", "away"),
                         ("thrown", "out"), ("fell", "apart"), ("fall", "apart"), ("falls", "apart"),
                         ("walks", "away")})   # (R2b-17 .. R2b-21: an undo only beside a deal word, its people or a legal act
#                   (_LEGALN) - "the sale was called off", "the buyer walked away", "the seizure was thrown out", "the deal / the plan /
#                   everything fell apart" - never "The search was called off.", "Everything went wrong.", "Both pilots walked away
#                   unharmed.", "the teak deck fell apart")
_SUBJ = frozenset({"he", "she", "they", "who", "that", "which"})   # (R2b-16: a subject said of the deal's people - "..., but he
#                   never paid", "... to a buyer who never paid")
_DONE_P = frozenset({"paid", "pay", "signed", "sign", "closed", "close", "settled", "settle", "funded",
                     "fund", "paying"})   # (R2b-16 / R2b-19: what the deal's people never did - pay, sign, close; never "finished the
#                   refit" - "the buyer never finished paying for her" is one)
_DONE_GEN = frozenset({"came", "come", "got", "turned", "work", "worked", "pan", "panned"})   # (R2b-14 .. R2b-17: only of a
#                   deal word that is no "it" - "The money never came.", "the deal didn't work out" - never "It never came back.";
#                   "it didn't work out" / "it never panned out" are its own)
_UNDONE_DEAL = frozenset({"withdrawn", "withdrew", "blocked", "scrapped", "abandoned", "terminated", "halted", "unwound",
                          "overturned", "refused", "rejected", "vetoed", "pulled", "dropped", "killed", "derailed", "stopped",
                          "suspended", "ditched", "nixed", "scuppered", "torpedoed", "denied", "declined"})   # (R2b-11 .. R2b-18:
#                   undone only said of the deal - its object ("a judge blocked the sale", "the bank pulled the financing") or
#                   its passive's subject ("the deal was (later) scrapped") - never "A fallen mast blocked the channel.", "The
#                   seller refused to comment.", "It was pulled free the next day.")
_PARTY = frozenset({"seller", "sellers", "bank", "banks", "lender", "lenders", "judge", "judges", "court", "courts",
                    "regulators"})   # (R2b-12: the deal's party, for a withdrawal or a block - "the seller withdrew")
_PARTY_UNDO = frozenset({"withdrew", "withdrawn", "blocked", "halted", "vetoed", "overturned", "refused"})   # (R2b-12 / R2b-13:
#                   its party ending the sentence - "the seller withdrew", "the bank refused")
_DEALN = frozenset({"deal", "deals", "sale", "sales", "purchase", "transaction", "contract", "offer", "financing", "funding",
                    "money", "payment", "payments", "bid", "agreement", "closing", "loan", "mortgage", "escrow", "transfer", "check",
                    "cheque", "plan", "plans", "funds", "cash", "deposit", "papers", "talks", "negotiations"})   # (R2b-14 ..
#                   R2b-16: the deal itself, never its
#                   people - "the deal died", never "the buyer died")
_DEALP = frozenset({"deal", "deals", "sale", "sales", "purchase", "transaction", "contract", "offer", "bid", "agreement", "closing",
                    "transfer", "plan", "plans", "talks", "negotiations"})   # (R2b-15 / R2b-16: the deal proper, never its
#                   money - "the sale was frozen", never "her owner's funds were frozen")
_WENT = frozenset({"went", "go", "goes", "gone", "going", "fell", "fall", "falls", "turned", "turn", "turns"})   # (R2b-15: "went
#                   south", "fell flat", "turned sour", "went broke")
_FAIL_DEALN = frozenset({"unravelled", "unraveled", "nullified", "invalidated", "stalled", "faltered", "foundered", "evaporated",
                         "lapsed", "expired", "fizzled", "bounced", "soured", "crumbled", "imploded", "tanked", "flopped", "blew",
                         "off", "sour", "south", "flat", "died", "folded", "dead", "collapse", "collapses", "collapsed", "froze",
                         "frozen"})   # (R2b-14 / R2b-15: said of the deal itself, _deal_failed - "the deal blew up", "fizzled
#                   out", "the check bounced", "the deal was off", "went south", "fell flat", "for the deal to collapse" - never
#                   "the engine blew up", "paid off the loan", "Sales took off.")
_FAIL_DEAL = frozenset({"failed", "fail", "fails", "unable", "balked", "bailed", "vanished", "disappeared",
                        "bust", "bankrupt", "insolvent", "broke", "disappear", "default"})   # (R2b-13 .. R2b-17: a failure said
#                   of the deal or its seller - "the deal failed to close", "the buyer went bankrupt", "the seller vanished" -
#                   never "the engine failed", "The buyer broke the record.")
_PAYV = frozenset({"pay", "close", "sign", "complete", "finance", "fund", "lend", "proceed", "buy", "sell", "honor", "honour",
                   "release", "transfer", "register"})   # (R2b-13: "the buyer refused to pay" - never "refused to be named")
_MONEYV = frozenset({"raise", "raised", "get", "got", "find", "found", "secure", "secured", "obtain", "obtained", "arrange",
                     "arranged", "have", "had", "come", "produce", "produced", "wire", "wired", "pay", "paid", "make", "made"})
_MONEY = frozenset({"money", "funds", "financing", "funding", "loan", "deposit", "cash", "payment", "payments", "mortgage"})
#                   (R2b-13: "the buyer couldn't raise the money", "never got the financing" - never "not for the money")
_DISMISS = frozenset({("far", "from", "it"), ("quite", "the", "opposite"), ("the", "opposite"), ("not", "even", "close"),
                      ("not", "at", "all"), ("nothing", "of", "the", "sort"), ("hardly",)})   # (R2b-13: a next sentence that
#                   dismisses the claim, whole - never "Her wreck lies far from shore.")
_FFWD = frozenset({"rewind", "jump", "jumps", "cut", "cuts", "flash", "flashes", "skip", "skips"})   # (R2b-10: "Cut to 2001")
_FFWD2 = frozenset({"fast", "flash", "jump", "skip", "cut", "let's", "lets", "go"})   # (R2b-10: "Fast forward to 2001" - never
#                                                    "pushed back to 2001", "dates back to 1999", "looking forward to 2001")
_ALLEG = frozenset({"complaint", "complaints", "lawsuit", "lawsuits", "suit", "filing", "filings", "plaintiff", "plaintiffs",
                    "allegation", "allegations", "prosecutors", "prosecution", "accusers", "petition", "indictment", "defendant",
                    "defendants", "attorneys", "attorney", "lawyers", "lawyer"})   # (R2b-10 / R2b-11: "according to the complaint" is
#                     an allegation, never a fact - "according to records" a citation)
_NEARW = frozenset({"minutes", "seconds", "moments", "hours", "inches", "feet", "yards", "days", "minute", "second", "moment",
                    "hour", "inch", "foot", "yard", "day", "wave", "waves", "step", "steps", "mile", "miles", "breath",
                    "edge"})   # (R2b-11 / R2b-12: "minutes from sinking", "an hour away from capsizing", "on the edge of sinking"
#                     - a near miss of the claim's own word: never "minutes from port", "rescued minutes from sinking")
_NEAR_END = frozenset({"disaster", "sinking", "capsize", "capsizing", "ruin", "death", "collapse", "bankruptcy", "grounding"})
_STORY2 = frozenset({("story", "goes"), ("different", "story"), ("legend", "has"), ("folklore", "has")})   # (R2b-11: a next
#                     sentence that tells it as a story - "So the story goes." - never "At least three crew were lost.")
_RETRACT2B = frozenset({("walk", "away"), ("walks", "away"), ("pull", "out"), ("pulls", "out"), ("back", "out"), ("backs", "out"),
                        ("fall", "through"), ("falls", "through"), ("fall", "apart"), ("falls", "apart"), ("drop", "out"),
                        ("drops", "out")})   # (R2b-15: the same, its plain form - only beside a deal word: "only for the buyer
#                     to walk away", "The buyer would later pull out." - never "lucky to walk away")
_EARLIER = frozenset({"after", "because", "since", "once", "whereas", "if"})   # (R2b-15 / R2b-16: a clause that tells what
#                     came before the claim, or why - "sold in 2008, after the first buyer backed out"; never "as" / "when" /
#                     "while": "..., and as the sale was closing the buyer backed out")
_RETRACT_CORE = frozenset({("fell", "through"), ("fall", "through"), ("falls", "through"), ("backed", "out"), ("back", "out"),
                           ("backs", "out"), ("bowed", "out"), ("bow", "out")})   # (R2b-16: an undo that is the deal's
#                     whatever its words - "only for the couple to back out", "and then the whole thing fell through")
_UNDO_CORE = frozenset({"reneged", "rescinded", "annulled"})   # (R2b-16: the same, one word)
_COPULA = frozenset({"was", "is", "were", "are", "been", "be"})
_DUE_CAUSE = frozenset({"bad", "heavy", "high", "low", "poor", "mechanical", "engine", "weather", "storm", "storms", "fire",
                        "fires", "damage", "rust", "rot", "corrosion", "age", "neglect", "cost", "costs", "lack", "budget", "money",
                        "debt", "debts", "illness", "health", "war", "ice", "piracy", "fuel", "rough", "bankruptcy",
                        "electrical", "flood", "floods", "collision", "grounding", "accident"})   # (R2b-8 / R2b-10: "due to" is
#                      a cause only before one of these, an -ing word, a name or a determiner / a pronoun (after a copula only
#                      with a cause after it or an event before it - _EVENT_N) - "due to the fire", "due to flooding", "due to
#                      Hurricane Mitch"; else a plan: "due to race", "due to enter service", "Payment was due to the yard")
_ORDSUP = frozenset({"first", "last", "only", "second", "third", "latest", "newest", "oldest", "largest", "biggest", "smallest",
                     "fastest", "longest", "next"})   # (R2b-8: "the first ... to be built in 1984" is a fact, no plan)
_MODAL = frozenset({"could", "would", "should", "might", "may", "must", "will", "can", "shall", "ought"})   # (R2b-5: never a fact)
_COND = frozenset({"if", "unless", "whether", "suppose", "supposing", "imagine", "assuming", "hypothetically"})   # (R2b-5: a
#                                                                 condition over its whole sentence, never a fact - "If true, ...")
_PRON = frozenset({"she", "he", "it", "they", "we", "you", "i"})
_DET = frozenset({"the", "a", "an", "her", "his", "its", "their", "our", "my", "this"})
_AUX = frozenset({"was", "were", "is", "are", "had", "has", "have", "been", "got", "be"})   # (R2b-5: no modal, no "did")
_AFTER = _PRON | _DET | _AUX | frozenset({"to", "by", "off", "at", "for", "with", "from", "near", "in", "on", "after", "before",
                                          "under", "into", "onto", "as", "when", "while", "and", "but", "then", "so", "until",
                                          "outside", "inside", "across", "along", "during", "once", "where", "which", "who",
                                          "aboard", "abroad", "again", "through", "via", "back", "out", "up", "down", "over",
                                          "amid", "following", "only", "alone", "about", "around", "due", "because", "despite",
                                          "thanks", "owing"})   # (R2b-5 .. R2b-9: what may
#                                                        follow a date ("sank in 1999 about a mile off Florida") -
#                                                        a name too (its word written with a capital, only when the date
#                                                        follows in / on / during, a month or a clause's start - "in a /
#                                                        that / the same 1999 Nordhavn" is a boat's year) - never a noun it
#                                                        counts: "in 2008 dollars", "1999 feet of water")
_TIMEDATE = frozenset({"in", "on", "during", "of", "early", "late", "mid", "since", "by", "until", "till", "from", "through",
                       "last", "next"})   # (R2b-6 / R2b-7: the word before May the month - "In May 1984" - never "that may")
_ABBR = frozenset({"mr", "mrs", "ms", "dr", "st", "capt", "cdr", "col", "gen", "lt", "sgt", "jr", "sr", "prof", "rev", "mt",
                   "u.s", "u.k", "vs", "adm", "cmdr", "maj", "cpl", "pvt", "sen", "gov", "hon", "fr"})   # (R2b-7: a word
#                                                    whose period ends no sentence before a name - "Mr. Smith")
_SAYW = frozenset({"maintain", "maintains", "maintained", "maintaining", "state", "states", "stated", "swear", "swears", "sworn",
                   "recall", "recalls", "recalled", "recalling", "declare", "declares", "declared", "dispute", "disputes", "hear",
                   "heard", "understood", "figured", "submits", "submitted", "charged", "charges", "charge", "claim", "claims",
                   "claimed", "claiming", "remember", "remembers", "remembered", "insist", "insists", "insisted",
                   "insisting"})   # (R2b-12 .. R2b-20: a word that
#                    reports the claim as someone's word in one of its senses only - _saying)
_REPUTE = frozenset({"widely", "generally", "commonly", "universally", "often", "long", "still", "highly", "largely", "broadly",
                     "frequently", "usually", "traditionally"})   # (R2b-12: "widely considered the best" - a reputation)
_EVENT_N = frozenset({"sinking", "fire", "fires", "collapse", "loss", "losses", "grounding", "failure", "failures", "accident",
                      "accidents", "damage", "delay", "delays", "crash", "collision", "flooding", "flood", "explosion", "capsize",
                      "capsizing", "breakdown", "leak", "leaks", "death", "deaths", "wreck", "rollover", "problem", "problems",
                      "error", "errors", "fault", "faults", "demise"})   # (R2b-12: "The grounding was due to a navigation error" -
#                      an event's cause, never "Payment was due to the yard")
_LIE_PRE = _DET | _COPULA | frozenset({"all", "pure", "just", "more", "complete", "total", "outright", "big", "blatant", "that's",
                                       "it's", "thats"})   # (R2b-12: "a lie", "was a lie", "All lies." - never "Her wreck lies
#                                                             off Florida.")
_STOPW = frozenset({"and", "but", "or", "so", "which", "who", "whom", "whose", "that", "because", "yet", "when", "while", "until",
                    "after", "before", "since", "if", "as", "though", "although", "where", "whereas"})   # (R2b-13: a joint - the
#                    words after a reporting verb stop there)
_IRREG_PAST = frozenset({"sank", "sunk", "sold", "built", "made", "went", "came", "took", "began", "ran", "broke", "lost",
                         "hit", "struck", "caught", "fell", "grew", "rose", "drove", "flew", "froze", "sat", "stood", "held",
                         "kept", "met", "paid", "said", "sent", "shook", "spent", "split", "spun", "stole", "threw", "tore", "wore",
                         "won", "wrote", "burnt", "became", "bought", "brought", "fought", "sought", "taught", "thought", "found",
                         "bound", "dealt", "felt", "fled", "fed", "sped", "slid", "hid", "knew", "gave", "got", "saw",
                         "told", "withdrew", "overtook", "drew", "blew", "chose", "hung", "meant", "rode", "shrank", "stuck",
                         "swore", "woke", "beat", "shot", "lay", "laid", "put", "cut", "let", "shut", "spoke", "lent",
                         "hurt", "slept", "heard", "swam", "ate"})   # (R2b-13 .. R2b-15: a past verb with no
#                        -ed - never "left" / "led" / "set": "maintained the left engine")
_ED_NOT = frozenset({"speed", "hundred", "need", "seed", "breed", "greed", "deed", "steed", "naked", "wicked", "rugged", "sacred",
                     "kindred", "beloved", "indeed", "proceed", "exceed", "succeed", "embed"})   # (R2b-13: -ed, no past verb)
_TIMEN = frozenset({"time", "day", "year", "years", "outset", "start", "hearing", "trial", "interview", "moment", "end",
                    "court"})   # (R2b-14: "claimed at the time that ..." - a time, never an object: "the boats that ...")
_JOINT = frozenset({"and", "but", "or", "so", "which", "who", "whom", "whose", "because", "yet", "if", "though", "although",
                    "whereas", "where"})   # (R2b-14: a clause's joint - never a time word: "maintained since 2001 that")
_PREPW = frozenset({"for", "at", "in", "on", "by", "with", "from", "to", "of", "after", "before", "during", "since", "until", "over",
                    "under", "through", "into", "about", "around", "across"})   # (R2b-14: never a noun before a present verb)
_KEPT_ADV = frozenset({"well", "being", "badly", "poorly", "carefully", "properly", "lovingly", "meticulously", "never", "regularly",
                       "professionally", "beautifully", "immaculately", "impeccably", "perfectly", "nicely", "fully",
                       "constantly", "routinely", "religiously", "expertly", "faithfully", "diligently"})   # (R2b-12 / R2b-13:
#                      "well maintained" - kept, no report)
_S_NOTV = frozenset({"this", "always", "perhaps", "sometimes", "afterwards", "towards", "besides", "nowadays", "thus", "hers",
                     "ours", "yours", "theirs", "upwards", "downwards", "backwards", "forwards", "sideways",
                     "plus"})   # (R2b-15: an -s word that is no present verb - "maintained the boat this way")
_FRAME_W = frozenset({"this", "every", "all", "ever", "still", "always", "years", "decades", "then", "later", "since", "to",
                      "day", "now", "that", "however", "also", "oath"})   # (R2b-16 / R2b-17: a time phrase's words before a
#                   pronoun's frame - "to this day she", "claimed, however, she", "under oath she", "in 2001 she")
_THAT_NOUN = frozenset({"day", "point", "time", "night", "way", "one", "year", "moment", "morning", "week", "month", "summer",
                        "winter", "season", "voyage", "trip"})   # (R2b-15: "that day", "up to that point" - a demonstrative)


def _date_runs(dt, said_, raw_, end_):
    """(RI3 R2b-3) every place a date is said as ONE run - its words as said, each number as its digits (with st / nd / rd / th for a
    day) or as up to 4 said NUMBER words that read as it (plan_gemini's own spelled reading: "nineteen eighty-four"), never across a
    clause's end inside it -> [(first, last) said token]"""
    from studio import plan_gemini as PG
    out = []
    for s in range(len(said_)):
        i, ok = s, True
        for k, x in enumerate(dt):
            if i >= len(said_) or (k and end_[i - 1]):
                ok = False
                break
            if not re.fullmatch(r"\d+(?:\.\d+)?", x):
                if said_[i] != _fold(x):
                    ok = False
                    break
                i += 1
                continue
            if raw_[i] == x or re.fullmatch(re.escape(x) + r"(?:st|nd|rd|th)", raw_[i]):   # (R2b-8: "1999's" is no 1999)
                i += 1
                continue
            v, hit = num(x), None
            for m in range(1, 5):                     # (never a window that only holds its digits: "built in 1984" is no run of it)
                if i + m > len(said_) or (m > 1 and end_[i + m - 2]) or said_[i + m - 1] not in _NUM_WORDS or said_[i] == "and":
                    break
                sp_ = PG.spoken_numbers([{"w": raw_[q], "s": 0.0} for q in range(i, i + m)], -1.0, 1.0, spelled=True)
                if v is not None and any(PG._isclose(abs(v), abs(y)) for y in sp_):
                    hit = i + m
                    break
            if hit is None:
                ok = False
                break
            i = hit
        if ok and dt:
            out.append((s, i - 1))
    return out


def _gap_ok(ws_):
    """(RI3 R2b-4) the said words between a date and its caption after it: up to 3, each a pronoun, a determiner or an auxiliary (never
    a modal) - one other word only right after a determiner ("the boat was") - never a relative clause ("the yard that built her")
    nor a joint ("and", "then")"""
    if len(ws_) > 3:
        return False
    free = False
    for q, x in enumerate(ws_):
        if x in _PRON or x in _DET or x in _AUX:
            continue
        if free or q == 0 or ws_[q - 1] not in _DET:
            return False
        free = True
    return True


def _head(ds, end_, raw_, start_ok):
    """(RI3 R2b-4) the first token of the clause that holds token ds - after the clause end before it, or after an "and" / "but" that
    starts it ("... and in 2015 she was sold"); None when that is not known (the words start mid-sentence)"""
    c = ds
    while c - 1 >= 0 and not end_[c - 1] and raw_[c - 1] not in ("and", "but"):
        c -= 1
    return None if c == 0 and not start_ok else c


def _yearish(i, said_):
    """(RI3 R2b-5) the said token i reads as a year or a month (a range's other end: "1999 to 2001") - 3-4 digits, a month, or two
    number words / nineteen / twenty + one ("nineteen ninety", never "two brothers")"""
    if i >= len(said_):
        return False
    x = said_[i]
    if re.fullmatch(r"\d{3,4}s?", x) or x in _MONTHS:
        return True
    return x in _NUM_WORDS and i + 1 < len(said_) and said_[i + 1] in _NUM_WORDS and x not in ("and", "one", "a")


def _ffwd(xs, q):
    """(RI3 R2b-10 / R2b-12) the "to" at xs[q] is a flash-forward's or a flash-back's, never a bound: "Fast forward to 2001", "Cut
    to 2001", "Let's go back to 1999", "Jump back to 1999" - never "pushed back to 2001", "looking forward to 2001", "The records
    go back to 1999" (a bound still)"""
    return xs[q - 1] in _FFWD or (xs[q - 1] in ("forward", "ahead") and q >= 2 and xs[q - 2] in _FFWD2) \
        or (xs[q - 1] == "back" and q >= 2 and (xs[q - 2] in ("flash", "flashes", "cut", "rewind", "jump", "jumps", "skip", "skips")
                                               or (xs[q - 2] == "go" and q >= 3 and xs[q - 3] in ("let's", "lets", "us", "we", "now"))))


def _finite_ahead(xs, k, ends=None):
    """(RI3 R2b-13 .. R2b-15) a finite verb said in the 5 words after xs[k], never past a joint (_STOPW) nor a clause's end (ends: the
    sentence's own clause ends): a reporting verb before it has a clause of its own - "maintain the yacht sank", "maintains the
    boat meets every standard" - never "maintain the hull every year", "maintained the boat, refitted her twice" """
    for j in range(k + 1, min(len(xs), k + 6)):
        if ends is not None and ends[j - 1]:
            return False
        y = xs[j]
        if y in _STOPW:
            return False
        if y in _COPULA or y in ("had", "has", "have", "did", "does") or y in _MODAL or y in _IRREG_PAST \
                or (y.endswith("ed") and len(y) > 4 and y not in _ED_NOT) \
                or (j == k + 2 and xs[k] in _DET and xs[k + 1] not in _PREPW and len(y) > 3 and y.endswith("s")
                    and not y.endswith(("ss", "us", "'s")) and y not in _S_NOTV):   # ("the boat meets" - never "her for
            #                                                                                 years", "the boat this way")
            return True
    return False


def _obj_words(xs, i, n=4):
    """(RI3 R2b-18 / R2b-19) up to n words from xs[i] - an object's noun phrase, never past a joint or a preposition ("pulled out,
    and the deck ..."), none when it opens on one or on a participle ("pulled out after / over / citing / following the engine
    survey" - a reason, no object)"""
    out = []
    for y in xs[i:i + n]:
        if y in _STOPW or y in _PREPW or y in _OBJ_STOP or (not out and (y.endswith("ing") or y in ("due", "pending"))):
            break
        out.append(y)
    return out


def _obj_head(xs, i, n=4):
    """(RI3 R2b-19) the head of the noun phrase from xs[i] - its last word (_obj_words): "the port deal" -> deal, never port"""
    for y in reversed(_obj_words(xs, i, n)):
        if not y.endswith("ly") and y not in _OUT_ADV:   # (past an adverb: "closed the hatch properly" -> hatch)
            return y
    return ""


def _undo_pair(xs, k, pairs):
    """(RI3 R2b-16 / R2b-17) the two words at xs[k] are one of `pairs` said as an undo - unless what follows makes it a thing's:
    a pull out with a THING as its object ("pulled out the old engine", "pulled out three engines", "pulled out all the stops" - a
    time, a reason or an adverb is no object: "pulled out the next day", "a few days later", "due to the survey", "just before
    closing", "citing rot"), out of a place ("backed out of the slip", "pulled out of the harbor" - out of a deal is one), a fall
    through a thing ("fell through the deck"), a walk away with a prize ("walked away with a bargain" - with the deposit is one),
    a call off or a wrong turn with no deal word near ("The search was called off.", "Everything went wrong."); R2b-18: each
    exclusion a POSITIVE list of things (_PULL_THING, _THROUGH_THING, _OUT_PLACE) - never "any word after a determiner": "pulled
    out the very next day", "fell through the following week", "backed out of buying her" undo it"""
    if k + 1 >= len(xs) or (xs[k], xs[k + 1]) not in pairs:
        return False
    w, p = xs[k], xs[k + 1]
    nx = xs[k + 2] if k + 2 < len(xs) else ""
    if p == "away" and nx == "with":                  # (a prize, or the deal's own money: "with the deposit", "with $20,000 of
        return any(y in _DEALO or y in ("refund", "nothing") for y in xs[k + 3:k + 8])   # his deposit" - R2b-19)
    if p == "away" and nx in _SAFE_W:
        return False                                  # (R2b-19: "Both pilots walked away unharmed.")
    if (w, p) in _DEAL_GATED:
        return any(y in _DEAL or y in _PARTY or y in _LEGALN or y in ("thing", "arrangement")
                   or (p == "apart" and y in _DEALN)   # (R2b-21: "the plan fell apart")
                   for y in xs[max(0, k - 4):k] + xs[k + 2:k + 5]) \
            or (p == "apart" and any(y in ("everything", "all") for y in _bef_adv(xs, k, 2)))   # (R2b-22: "everything (soon) fell
    #                                                                                                apart" - never "After all, her old deck")
    if p == "out" and nx == "of":                     # (R2b-18 / R2b-19: no undo only out of a place - its head: "backed out of the
        return _obj_head(xs, k + 3) not in _OUT_PLACE   # slip", never "out of the marina deal")
    if p == "out" and w in ("pulled", "pull", "pulls") and (nx in _PULL_OBJ or _obj_head(xs, k + 2) in _PULL_THING):
        return False                                  # (R2b-18 / R2b-19: no undo only with a part pulled out - its head: "the old
    #                                                    diesel" - never a reason: "after the engine survey")
    if p == "through" and nx in _DET and _obj_head(xs, k + 3, 3) in _THROUGH_THING:
        return False                                  # (R2b-18: no undo only through a thing - "fell through the deck")
    return True


def _near_done(xs, q):
    """(RI3 R2b-17) the done word at xs[q] is said of a distance or a habit, never of a deal - "never came close to her top speed",
    "never closed the gap", "never settled into a routine" """
    x, nx, pv = xs[q], (xs[q + 1] if q + 1 < len(xs) else ""), (xs[q - 1] if q > 0 else "")
    if x in ("came", "come", "got", "get") and nx in ("close", "closer", "near"):
        return True
    if x in ("close", "closer") and pv in ("came", "come", "got", "get", "comes", "gets"):
        return True
    if x in ("close", "closed") and _obj_head(xs, q + 1) in _CLOSE_THING:
        return True                                   # (R2b-18 / R2b-19: a thing closed, its head - never "never closed the deal",
        #                                                "in time", "the port deal")
    return x in ("settled", "settle") and nx in ("into", "in", "down", "for")


def _people_undone(xs):
    """(RI3 R2b-17) a clause that opens on the deal's people undoes it ("..., and he never paid", "... a couple who never paid",
    "... and never closed", "..., and then they backed out") - a payment, a signing or a closing never made, a withdrawal, a default
    - never the boat's own fate ("and she fell apart within a year")"""
    if any(_undo_pair(xs, k, _RETRACT_PEOPLE) for k in range(len(xs) - 1)) or any(x in ("reneged", "defaulted") for x in xs):
        return True
    if any(x == "stopped" and xs[k + 1:k + 2] == ["paying"] for k, x in enumerate(xs)):
        return True
    if any(x in ("changed", "change", "changes") and xs[k + 2:k + 3] == ["mind"] for k, x in enumerate(xs)):
        return True                                   # (R2b-18: "..., and he changed his mind")
    for j, y in enumerate(xs):
        if not (y in ("not", "never") or y.endswith("n't")):
            continue
        dq = [x for q, x in enumerate(xs[j + 1:j + 4], j + 1) if not _near_done(xs, q)]
        if any(x in _DONE_P for x in dq):
            return True                               # ("..., and he never paid", "... and never closed")
        if any(x in _PRESENCE for x in dq) and (j >= 1 and xs[j - 1] in ("he", "they", "who")):
            return True                               # (R2b-18: "... a buyer who never showed up" - never the boat: "and she
    return False                                      #  never arrived")


def _deal_object(xs, k):
    """(RI3 R2b-16) the verb at xs[k] has a deal as its object - "a judge blocked the sale", "the bank pulled the buyer's
    financing", "killed the whole deal" - the noun phrase ending there: never "killed sales", "dropped the listing price", "broke
    sales records\""""
    q = k + 1
    while q < len(xs) and q - k <= 3 and (xs[q] in _DET or xs[q].endswith("'s") or xs[q] in _DEAL_PRE):
        q += 1
    if q >= len(xs) or xs[q] not in _DEALO:
        return False
    nx = xs[q + 1] if q + 1 < len(xs) else ""
    return not nx or not nx.isalpha() or nx in _PREPW or nx in _STOPW or nx.endswith("ly") or nx in _OUT_ADV


_ADV_SKIP = frozenset({"later", "soon", "then", "also", "just"})   # (R2b-22: adverbs read past - with any "-ly" word)


def _bef_adv(xs, k, n=2):
    """(RI3 R2b-22) the n words right before xs[k], past up to 2 adverbs ("it all soon collapsed" -> it, all; "everything quickly
    fell apart" -> everything)"""
    j = k - 1
    while j >= 0 and j >= k - 2 and (xs[j].endswith("ly") or xs[j] in _ADV_SKIP):
        j -= 1
    return xs[max(0, j - n + 1):j + 1]


def _cop_at(xs, k):
    """(RI3 R2b-22) the copula right before xs[k], past up to 2 adverbs ("was lifted", "was later lifted", "were quickly
    dismissed") - its index, else -1"""
    j = k - 1
    while j >= 0 and j >= k - 2 and (xs[j].endswith("ly") or xs[j] in _ADV_SKIP):
        j -= 1
    return j if j >= 0 and xs[j] in _COPULA else -1


def _legal_undone(xs, k):
    """(RI3 R2b-21 / R2b-22) a legal act undone at xs[k] (_LEGAL_UNDO): its object a legal word ("A judge threw out the case.", "The
    court overturned the seizure.") - a suit only after "dropped" / "withdrew" ("dropped the charges", never "dropped the ban on her
    racing") - or an order, by a court's word only ("threw out the order", never "dropped the order for new sails"); or its
    passive's subject one ("The charges were (later) dropped.", "the order was thrown out", "the case against her was dismissed");
    never "The storm threw her onto the rocks.", nor "In this case the owner was thrown overboard" (a person)"""
    if xs[k] not in _LEGAL_UNDO:
        return False
    nouns = (frozenset({"case", "charges", "charge", "lawsuit", "suit", "complaint"}) if xs[k] in ("dropped", "withdrew", "withdrawn")
             else _LEGALN | {"order", "orders"})
    if any(y in nouns for y in _obj_words(xs, k + 1, 5)):
        return True
    c = _cop_at(xs, k)
    if c < 1:
        return False
    return xs[c - 1] in nouns or any(xs[i] in nouns and xs[i + 1] in ("against", "over", "on", "for", "of", "in")
                                     for i in range(max(0, c - 4), c - 1))


def _claimant_at(xs, i, ends=None):
    """(RI3 R2b-21 / R2b-22) a party in the phrase from xs[i], up to 5 words and never past its clause's end ("the owner", "the
    previous owner", "her former owners", "the owner's son", "the boat's original owner") - never a document it names ("the crew
    list", "the owner's manual") nor a party in the next clause ("according to the records, the owner ...")"""
    for j in range(i, min(len(xs), i + 5)):
        w = xs[j][:-2] if xs[j].endswith("'s") else xs[j]
        if w in _CLAIMANT and not (j + 1 < len(xs) and xs[j + 1] in _DOC_N):
            return True
        if ends is not None and j < len(ends) and ends[j]:
            return False
    return False


def _deal_failed(xs, k):
    """(RI3 R2b-15) the failure word xs[k] (_FAIL_DEALN) said of the deal itself, its word in the 4 before - "the deal blew up",
    "fizzled out", "the check bounced", "for the deal to collapse", "the sale was frozen"; "off" only after a copula ("the deal was
    off" - never "paid off the loan", "Sales took off.", "The sale went off without a hitch."); "flat" / "south" / "sour" after
    went / fell / turned; "died" / "folded" / "dead" right after the deal word ("the deal died", "the deal was dead" - never
    "Months after the sale, the old owner died."); "froze" / "frozen" only of the deal proper (never "the funds were frozen")"""
    x, bef = xs[k], xs[max(0, k - 4):k]
    p1 = bef[-1] if bef else ""
    if x == "off":
        return p1 in _COPULA and any(y in _DEALN for y in bef[:-1])
    if x in ("flat", "south", "sour"):
        return p1 in _WENT and any(y in _DEALN for y in bef[:-1])
    if x in ("died", "folded"):
        return p1 in _DEALN
    if x == "dead":
        return p1 in _DEALN or (p1 in _COPULA and len(bef) >= 2 and bef[-2] in _DEALN)
    if x in ("froze", "frozen"):
        return any(y in _DEALP for y in bef)
    if x in ("collapse", "collapses", "collapsed"):   # (R2b-21 / R2b-22: "..., but it (soon) collapsed", "it all collapsed", "the
        b2 = _bef_adv(xs, k, 2)                       #  whole thing collapsed" - never "the quote", "all three masts collapsed")
        return any(y in _DEALN for y in bef) or b2[-1:] in (["it"], ["thing"], ["everything"], ["arrangement"]) \
            or b2 in (["it", "all"], ["everything", "all"])
    return any(y in _DEALN for y in bef)


def _that_frame(xs, k):
    """(RI3 R2b-14 .. R2b-16) a "that" clause after the reporting verb at xs[k], up to 6 words on, past adverbs or a time phrase -
    "maintained for years that", "claimed at the time that", "maintain, however, that" - or its subject pronoun past a time phrase
    only ("maintained for years she was sold", "maintain to this day she") - never a relative "maintained the boats that ...", a
    demonstrative ("up to that point", "like that"), a clause of its own ("maintained for years until they sold her"), an object
    ("maintained the engines every year they owned her")"""
    for j in range(k + 1, min(len(xs), k + 7)):
        y = xs[j]
        if y == "that" and ((j + 1 < len(xs) and xs[j + 1] in _THAT_NOUN) or xs[j - 1] in _PREPW or xs[j - 1] == "like"):
            continue                                  # ("that day", "up to that point", "like that" - a demonstrative)
        if y == "that" or (y in ("she", "he", "they") and j > k + 1):
            between = xs[k + 1:j]
            if y != "that":                           # (R2b-16: a pronoun - its time phrase alone between)
                return all((w in _PREPW or w in _DET or w in _TIMEN or w.endswith("ly") or w in _FRAME_W or w[:1].isdigit())
                           and (w not in _STOPW or w == "that") for w in between)   # ("at that time she" - a demonstrative)
            return not any(w in _JOINT for w in between) and (not any(w in _DET for w in between) or xs[j - 1] in _TIMEN)
        if y in _JOINT:
            return False
    return False


def _saying(xs, k, ends=None):
    """(RI3 R2b-12 .. R2b-15) xs[k] (one sentence's words; ends: its clause ends) reports the claim as someone's word - "The
    defendants maintain the yacht sank ...", "The complaint states ...", "Locals swear she ...", "As I recall, ...", "declared that
    ...", "The owners dispute that ...", "heard she ...", "He claimed to have found ...", "maintained for years that ...", "The suit
    charges the yard ...", "That's what the survivors remember." - never in its other sense: "well maintained", "too costly to
    maintain, so ...", "maintained her for years", "the United States", "the stated price", "As stated", "swear by", "sworn in", "a
    recall", "were recalled", "declared a total loss", "a dispute", "heard a bang", "claiming twelve lives", "an insurance claim",
    "was claimed by the sea", "The storm claimed the ship in 1999.", "is remembered as" """
    x = xs[k]
    if x not in _SAYW:
        return False
    p = xs[k - 1] if k > 0 else ""
    n = xs[k + 1] if k + 1 < len(xs) else ""
    if p in _ALLEG:                                   # ("The defendants maintain ...", "The suit charges ...", "Prosecutors claim")
        return True
    if x.startswith("claim"):                         # (R2b-14 / R2b-15: a claim that reports - "claimed to have found", "claimed
        if n == "by" and (p in _COPULA or p == "being"):   #  at the time that", "claims she ...", "claims the yacht sank", "claims
            return False                              #  400 yachts were sold", "That's what they claim." - never in its honest
        if (p in _DET or p in ("insurance", "salvage", "legal", "no") or p.endswith("'s")) and not _that_frame(xs, k):   # senses:
            return False                              #  "was claimed by the sea", "the insurance claim was paid", "claiming twelve
        if n in ("lives", "victims", "responsibility", "credit", "ownership", "title", "salvage", "damages", "compensation",
                 "insurance") or (n == "the" and xs[k + 2:k + 3] in (["lives"], ["life"])):   # lives", "The storm claimed the
            return False                                                                      # ship in 1999.", "The sea claimed her")
        return n in ("that", "to") or n in _PRON - {"it"} or not n or _that_frame(xs, k) or _finite_ahead(xs, k + 1, ends)
    if x.startswith("maintain") or x.startswith("remember"):
        if x.startswith("remember") and n in ("when", "how") and p not in _COPULA and p != "being":   # (never "She is
            #                                                                                     remembered when ...")
            return True                               # (R2b-16: "I remember when she was sold in 2005." - a memory, reported)
        if (n == "that" and not (k + 2 < len(xs) and xs[k + 2] in _THAT_NOUN)) or n in _PRON - {"it"} \
                or (p not in _COPULA and p not in _KEPT_ADV and _that_frame(xs, k)):   # (R2b-16: never "remember that night")
            return True                               # ("maintain that ...", "maintained for years that ...", "remember she ..." -
        #                                                never a passive: "was meticulously maintained right up to that point")
        if (p in _COPULA or p in _KEPT_ADV or n in _STOPW or n in ("by", "at", "well", "for", "as", "to") or n[:1].isdigit()
                or n in _NUM_WORDS):
            return False                              # ("was maintained", "well maintained", "too costly to maintain, so ...",
            #                                            "is remembered as")
        if not n:                                     # ("That's what the owners maintain.", "That's what the survivors remember."
            return (x.startswith("maintain") and p not in ("to", "not") and p not in _MODAL and not p.endswith("n't")) \
                or (x.startswith("remember") and "what" in xs[max(0, k - 4):k])   # - never "too costly to maintain.", "Few
        return _finite_ahead(xs, k + 1, ends)         #  remember."; "maintain the yacht sank" - never "maintained her for years")
    if x == "states":
        return n in ("that", "she", "he", "it", "they", "the", "her", "his", "its", "their", "a", "an") and p not in (
            "united", "the", "these", "those", "other", "several", "many", "both", "all", "some", "few", "member", "southern",
            "northern", "eastern", "western", "gulf", "coastal", "baltic", "nordic", "us", "fifty")
    if x == "stated":
        return p not in _DET and p != "as"
    if x == "state":
        return n in ("that", "she", "he", "they") and p not in _DET and p not in ("of", "same", "home", "each", "every", "any",
                                                                                  "which", "what", "that")
    if x in ("swear", "swears", "sworn"):
        return n not in ("by", "in", "allegiance")
    if x.startswith("insist"):
        return n not in ("on", "upon")                # (R2b-20: "insisted that she ..." a report - never "insisted on keeping the
        #                                                original name", "insisted on a handshake closing")
    if x.startswith("recall"):
        return (p not in _DET and p not in ("safety", "product", "total", "factory", "engine", "voluntary", "massive")
                and not p[:1].isdigit() and not (x == "recalled" and (p in _COPULA or p == "being")))
    if x in ("declare", "declares", "declared"):
        return n in ("that", "she", "he", "they")
    if x in ("dispute", "disputes"):
        return (n in ("that", "she", "he", "they", "whether", "the", "her", "his", "its", "their", "this", "it")
                and p not in _DET and p not in ("of", "legal", "long", "bitter", "in", "court", "contract", "ownership", "payment",
                                                "insurance", "warranty", "billing", "no", "without"))
    if x in ("hear", "heard"):
        return n in ("that", "she", "he", "they", "rumors", "rumours", "stories", "tell", "talk", "she's", "he's")
    if x == "understood":
        return n == "that" or p in _COPULA
    if x == "figured":
        return n in ("that", "she", "he", "they")
    return n == "that"                                # (submits, submitted, charge(s / d): "The complaint charges that ...")


def _turns_out(xs):
    """(RI3 R2b-12 / R2b-13) a next sentence that opens "It turns out ...", "Turns out, ...", "It later turned out she ...", "As it
    turned out, ..." - the claim before it taken back - never "It turned out to be her last voyage.", "It turned out the bilge
    pumps had failed." (a reveal) """
    i = 1 if xs[:1] == ["as"] else 0
    i += 1 if xs[i:i + 1] == ["it"] else 0
    i += 1 if xs[i:i + 1] in (["later"], ["soon"], ["eventually"], ["also"], ["quickly"], ["then"]) else 0
    if xs[i:i + 2] == ["turns", "out"]:
        return xs[i + 2:i + 3] != ["to"]
    return xs[i:i + 2] == ["turned", "out"] and (xs[:1] == ["as"] or xs[i + 2:i + 3] in (["that"], ["she"], ["he"], ["they"]))


def _full_tokens(ws, wd_):
    """(RI3 R2b-6 / R2c) ALL the words said as tokens (_said_tokens with its day joins) and where a shot's own first token (wd_[0])
    sits in them -> (tokens, offset or None) - a clause or a sentence never ends at a shot's edge"""
    full = _said_tokens(ws, float("-inf"), float("inf"), join_dates=True)
    return full, (next((k for k, w_ in enumerate(full[4]) if w_ is wd_[0]), None) if wd_ else None)


def _fact(full, off, a, z, skip):
    """(RI3 R2b-6 / R2b-7 / R2c) a shot's said tokens a .. z (its own indexes; skip: its own words that never count against it) say
    a FACT, read in ALL the words said (full, off: _full_tokens): no NOT, verb hedge, failure, plan or modal (contracted too) in its
    clause (back over an "and" - never past a clause's end or a "but" that joins two claims; on to its end or the next "and" /
    "but"); no doubt, "not this", condition, inverted condition, counterfactual, retraction or question in its sentence, nor a "but"
    after it or a next sentence that undoes it -> "" or the rule it breaks ("a NOT", "a doubt", "taken back" ...) - the
    timeline's events and the versus's arrow alike"""
    f_said, f_raw, f_end, f_send, f_wd, _ = full
    nf = len(f_said)

    def month_may(q):                                 # (May the month, never the modal: "In May 1984", "May 5th", "May of 1984";
        nx_ = f_said[q + 1] if q + 1 < nf else ""     #  never "that may have", "this may be")
        if re.fullmatch(r"\d{1,4}(?:st|nd|rd|th)?", nx_) or nx_ == "of":
            return True
        return q > 0 and f_raw[q - 1] in _TIMEDATE and str(f_wd[q].get("w", "")).strip()[:1] == "M" \
            and nx_ not in ("have", "be", "been", "not", "well", "also", "even", "never", "still", "soon")

    def modal(q):                                     # (a modal - contracted too: "could've", "she'd", "she'll")
        x = f_raw[q]
        b, _, suf = x.partition("'")
        return (x in _MODAL and not (x == "may" and month_may(q))) or (b in _MODAL and bool(suf)) or suf in ("ll", "d")

    nots = lambda xs: any(y in _NEG or y.endswith("n't") for y in xs)   # noqa: E731

    flat = lambda xs: any(y in ("not", "never") or y.endswith("n't") for y in xs)   # noqa: E731 - (a NOT said of a claim -
    #                                                                     never "Nothing happened for years.")

    def back(xs, k):                                  # (the claim taken back at xs[k]: "not" / "never" before "true" / "happened"
        if xs[k] in _TRUE:                            #  ...; "not so" ending its sentence)
            return flat(xs[max(0, k - 2):k])
        return xs[k] == "so" and k == len(xs) - 1 and k > 0 and xs[k - 1] in ("not", "never")

    def undone(xs):                                   # (the claim undone in xs: "the buyer pulled out", "the sale fell through",
        two_ = list(zip(xs, xs[1:]))                  #  "never went through", "never closed", "was cancelled", "a myth" -
        if any(_undo_pair(xs, k, _RETRACT2) for k in range(len(xs) - 1)) or any(x in _UNDONE for x in xs):
            return True                               # (never a new claim with a NOT: "she never left Taiwan")
        if any(x == "lifted" and _cop_at(xs, k) >= 0 and any(y in _LIFTN for y in xs[max(0, k - 5):k]) for k, x in enumerate(xs)):
            return True                               # (R2b-20 / R2b-21: "the seizure was lifted" - never "she was lifted out of the
        #                                                water", "At the owner's order she was lifted")
        if any(_legal_undone(xs, k) for k in range(len(xs))):
            return True                               # (R2b-21: "A judge threw out the case.", "The charges were dismissed." - never
        #                                                "The storm threw her onto the rocks.")
        if any(x == "no" and xs[k + 1:k + 2] != [] and xs[k + 1] in ("record", "records", "evidence", "proof")
               and xs[k + 2:k + 3] != [] and (xs[k + 2] in ("of", "that", "the") or xs[k + 2] in _PRON or xs[k + 2] == "her")
               and (xs[k + 3:k + 5] == ["any", "such"] or any(y in _DEALO for y in xs[k + 3:k + 6])
                    or any(xs[j] == "ever" and any(y in capw_ for y in xs[j + 1:j + 4]) for j in range(k + 2, min(len(xs), k + 6))))
               for k, x in enumerate(xs)):   # (R2b-22: "no evidence she ever sank", "no record of her ever being sold" - the
            #                                   caption's own verb after "ever"; never "no evidence she had ever run aground")
            return True                               # (R2b-20 / R2b-21: "the yard has no record of any such work", "no evidence the
        #                                                sale ever happened" - the claim itself unrecorded; never "There is no record
        #                                                of the crew.", "No trace of her was ever found.", "no sign of rot before the
        #                                                purchase")
        if any(x == "turned" and xs[k + 1:k + 2] == ["down"] and _deal_object(xs, k + 1) for k, x in enumerate(xs)):
            return True                               # (R2b-17: "the bank turned down the loan" - never "turned down the river")
        if any(x == "otherwise" and k > 0 and (k == len(xs) - 1 or xs[k + 1] in ("though", "however")
                                               or (xs[k + 1] in _PRON and xs[k - 1] not in ("but", "and", "yet", "so")))
               for k, x in enumerate(xs)):
            return True                               # (R2b-10 .. R2b-12: "The records prove otherwise.", "The records say otherwise:
        #                                                she ..." - never "Otherwise, the record is silent.", "The hull is otherwise
        #                                                original.", "But otherwise she was in good shape.")
        for k, x in enumerate(xs):                    # (R2b-11 .. R2b-15: the deal undone - a deal word its object ("a judge blocked
            if x in _UNDONE_DEAL or x in _FAIL_DEAL or x in _FAIL_DEALN:   # the sale", "pulled the financing"), its passive's
                bef = xs[max(0, k - 4):k]             #  subject, adverbs between ("the deal was later scrapped"), a failure's
                p1 = bef[-1] if bef else ""           #  subject ("the deal failed to close", "the buyer went bankrupt", "the
                if (((x in _UNDONE_DEAL or x in _FAIL_DEAL)   # seller vanished", "the deal blew up" - _deal_failed), its party
                     and _deal_object(xs, k))                 # withdrawing ("the
                        or (x in _UNDONE_DEAL and any(y in _COPULA or y in ("been", "being", "got") for y in xs[max(0, k - 3):k])
                            and any(y in _DEAL and y != "it" and y not in _BUYERW for y in bef))   # seller withdrew at the last
                        #                                                                   minute"), its party
                        or (x in _FAIL_DEAL and (x != "broke" or p1 in _WENT or p1 in _COPULA)   # refusing to pay ("the buyer
                            and any((y in _DEAL and y != "it") or y in ("seller", "sellers") for y in bef))   # refused to pay")
                        or (x in _FAIL_DEALN and _deal_failed(xs, k))                         # - never "The buyer refused to
                        or (x in ("withdrew", "withdrawn")                                    # be named.", "A judge halted the
                            and any(y in _DEAL or y in _PARTY for y in xs[max(0, k - 3):k]))   # trial.", "It was pulled free
                        or (x in _PARTY_UNDO and k + 1 == len(xs)                             # the next day.", "The Navy
                            and any(y in _DEAL or y in _PARTY for y in xs[max(0, k - 2):k]))   # refused to release the
                        or (x in ("refused", "declined") and xs[k + 1:k + 2] == ["to"] and xs[k + 2:k + 3] != []   # report.", "paid
                            #                                                                   off the loan"; R2b-18: "declined to")
                            and xs[k + 2] in _PAYV and any(y in _DEAL or y in _PARTY for y in xs[max(0, k - 3):k]))):
                    return True
        if any(x in ("had", "has", "have") and xs[k + 1:k + 2] == ["no"] and xs[k + 2:k + 3] != [] and xs[k + 2] in _MONEY
               and any((y in _DEAL and y != "it") or y in _PARTY for y in xs[max(0, k - 4):k]) for k, x in enumerate(xs)):
            return True                               # (R2b-14 / R2b-15: "It turned out the buyer had no money." - never "They had
        #                                                no money for a survey.")
        if any(x in ("ran", "run", "runs") and xs[k + 1:k + 3] == ["out", "of"] and any(y in _MONEY for y in xs[k + 3:k + 5])
               and any((y in _DEAL and y != "it") or y in ("seller", "sellers") for y in xs[max(0, k - 4):k])
               for k, x in enumerate(xs)):
            return True                               # (R2b-15: "the buyer ran out of money" - never "The owners ran out of money.")
        if any(x == "stopped" and (xs[k + 1:k + 2] == ["paying"] or (xs[k + 1:k + 2] == ["making"]
                                                                   and any(y in ("payment", "payments") for y in xs[k + 2:k + 4])))
               and any(y in _BUYERW or y in _PARTY or y in ("seller", "sellers") for y in xs[max(0, k - 4):k])
               for k, x in enumerate(xs)):
            return True                               # (R2b-16: "The buyer stopped making payments." - never "They stopped making
        #                                                them in 2012.")
        if any(x == "rejected" and any(y in _BUYERW for y in xs[max(0, k - 3):k])
               and (xs[k + 1:k + 2] in (["her"], ["it"]) or (xs[k + 1:k + 2] == ["the"] and xs[k + 2:k + 3] in (["boat"], ["yacht"],
                                                                                                    ["vessel"], ["ship"])))
               for k, x in enumerate(xs)):
            return True                               # (R2b-16: "The buyer rejected her after the survey." - never "The court
        #                                                rejected the appeal.", "The buyer rejected the paint scheme.")
        for j, y in enumerate(xs):                    # (R2b-13 / R2b-15: "the buyer couldn't raise the money", "never got the
            if not (y in ("not", "never") or y.endswith("n't")) or xs[j + 1:j + 2] == []:   # financing", "never made the
                continue                              #  payment", "the buyer couldn't afford her" - never "not for the money",
            if xs[j + 1] in _MONEYV and any(x in (("payment", "payments", "deposit") if xs[j + 1] in ("make", "made") else _MONEY)
                                            for x in xs[j + 2:j + 5]):   # "The owner never made any money from her.")
                return True
            if "afford" in xs[j + 1:j + 3] and any((x in _DEAL and x != "it") or x in ("seller", "sellers")
                                                   for x in xs[max(0, j - 4):j]):
                return True
        if any(x in ("lie", "lies") and k > 0 and xs[k - 1] in _LIE_PRE for k, x in enumerate(xs)):
            return True                               # (R2b-12: "That was a lie.", "All lies." - never "Her wreck lies off Florida.")
        if any(x in ("changed", "change", "changes") and xs[k + 2:k + 3] == ["mind"] for k, x in enumerate(xs)):
            return True                               # (R2b-12: "..., but the buyer changed his mind")
        for j, y in enumerate(xs):                    # (R2b-9 .. R2b-16: "never closed" said OF the deal - never "she was never
            if not (y in ("not", "never") or y.endswith("n't")):   # finished"; _DONE_GEN only of a deal word that is no "it": "The
                continue                              #  money never came." - never "It never came back."; R2b-16: said of its
            dq = [(q, x) for q, x in enumerate(xs[j + 1:j + 4], j + 1) if x in _DONE_W and not _near_done(xs, q)]   # people
            if not dq:                                #  too: R2b-17 - a buyer / seller / party up to 8 words back (never a
                continue                              #  job done before no deal word: "never finished the refit"), or a pronoun,
            dw = [x for _, x in dq]                   #  a relative or no subject after a joint with a payment, a signing or a
            bef = xs[max(0, j - 4):j]                 #  closing (_DONE_P: "..., but he never paid", "..., but never closed") -
            thing = [x for x in bef if x in _DEAL and x not in _BUYERW]   # never "she never came close to her top speed")
            if thing and (any(x not in _DONE_GEN for x in dw) or any(x != "it" for x in thing)
                          or any(x in ("work", "worked", "pan", "panned") and xs[q + 1:q + 2] == ["out"] for q, x in dq)):
                return True                           # ("it didn't work out", "it never panned out")
            party = any(x in _BUYERW or x in _PARTY or x in ("seller", "sellers") for x in xs[max(0, j - 8):j])
            after = any(x in _DEAL and x != "it" and x not in _BUYERW for x in xs[j + 1:j + 5])
            if party and (any(x in _DONE_P or x in _PRESENCE for x in dw) or after):
                return True                           # ("the buyer never showed up / arrived / took possession / came through" -
            #                                            R2b-18: never "the buyer never got to enjoy her", "the bank never turned a
            #                                            profit")
            who = (j >= 1 and xs[j - 1] in _SUBJ) or (j >= 2 and xs[j - 2] in _SUBJ and xs[j - 1] in ("had", "has", "did", "would")) \
                or j == 0 or xs[j - 1] in ("but", "and", "yet")
            if who and (any(x in _DONE_P for x in dw) or after):
                return True
        return any(p_ in (("went", "through"), ("go", "through"), ("gone", "through")) and nots(xs[max(0, k - 2):k])
                   for k, p_ in enumerate(two_))

    numw = lambda q: re.fullmatch(r"\d[\d.]*", f_said[q]) is not None or f_said[q] in _NUM_WORDS   # noqa: E731

    if off is None:                               # (no shot found in all the words said)
        return "not read"
    a, z, skip = a + off, z + off, {q + off for q in skip}
    capw_ = frozenset(f_raw[q] for q in skip if 0 <= q < nf) - _DET - _PRON   # (R2b-22: the caption's own words -
    #                                                      "no record she was ever SOLD" - and its date's)
    h = a                                         # (its clause: back over an "and" - never past a clause's end or a "but" that
    while h - 1 >= 0 and not f_end[h - 1] and (f_raw[h - 1] != "but" or (h >= 2 and f_raw[h - 2] == "all")):   # joins two
        h -= 1                                    # claims ("all but" is none); on to its end or to the next "and" / "but")
    e = z
    while e < nf - 1 and not f_end[e] and f_raw[e + 1] not in ("and", "but"):
        e += 1
    s, t = h, e                                   # (its sentence)
    while s - 1 >= 0 and not f_send[s - 1]:
        s -= 1
    while t < nf - 1 and not f_send[t]:
        t += 1
    if h > 0 and f_end[h - 1] and not f_send[h - 1] \
            and all(f_raw[q] in _TIMEW or re.fullmatch(r"\d[\d.]*(?:st|nd|rd|th|s)?", f_said[q]) for q in range(h, e + 1)):
        b_ = h - 1                                # (R2b-8 / R2b-9: a time phrase set off in commas - "She was not, in 1999,
        while b_ - 1 >= 0 and not f_end[b_ - 1]:  #  sold": the clause right before it said with a NOT - never "Not long
            b_ -= 1                               #  after, in 2001, she sank")
        for k in range(b_, h):
            if (f_raw[k] in _NEG or f_raw[k].endswith("n't")) \
                    and not (f_raw[k] == "not" and f_raw[k + 1] in ("long", "much", "far", "only", "until", "surprisingly",
                                                                     "coincidentally", "unusually", "necessarily", "exactly",
                                                                     "surprising")):
                return "a NOT"
    for q in range(h, e + 1):                     # (no NOT, verb hedge, failure, plan, modal in its clause - "due to the fire" is
        x = f_raw[q]                              #  a cause, "the first ... to be built" no plan)
        if q < e and not {q, q + 1} <= skip and (x, f_raw[q + 1]) in _PLAN2 \
                and not ((x, f_raw[q + 1]) == ("to", "be") and (any(f_raw[p] in _ORDSUP for p in range(max(h, q - 4), q))
                                                              or f_raw[max(h, q - 2):q] == ["went", "on"])) \
                and not (x in ("declined", "decline", "declines") and q + 2 < nf
                         and (numw(q + 2) or (f_raw[q + 2] in ("just", "only", "about", "around", "roughly", "under", "below",
                                                              "nearly") and q + 3 < nf and numw(q + 3)))):
            return "a plan or a failure"          # (R2b-11 / R2b-12: "then declined to 8.45 million" is a change, no refusal -
            #                                        never "declined to refit her" for a caption that says REFIT)
        if q in skip:
            continue
        if x in _NEG or x.endswith("n't") or x in ("zero", "nil"):
            return "a NOT"
        if x in _HEDGE:
            return "a hedge"
        if modal(q):
            return "a modal"
        if x == "due" and f_raw[q + 1:q + 2] == ["to"]:   # (R2b-10 / R2b-11: a cause before a cause word, an -ing word or
            n2 = f_raw[q + 2] if q + 2 < nf else ""     #  a name - "due to the fire", "due to Hurricane Mitch"; a
            n3 = f_raw[q + 3] if q + 3 < nf else ""     #  determiner / pronoun is a cause too unless a copula is before
            cause = n2 in _DUE_CAUSE or n2.endswith("ing") or (q + 2 < nf and str(f_wd[q + 2].get("w", "")).strip()[:1].isupper())
            if not cause and n2 in _DET | _PRON:          # "due" with no cause after it: "Payment was due to the yard"; R2b-12:
                cause = (not (q > 0 and f_raw[q - 1] in _COPULA) or n3 in _DUE_CAUSE or n3.endswith("ing")   # an event's
                         or any(f_raw[p_] in _EVENT_N for p_ in range(h, q)))   # cause - "The grounding was due to a ...")
            if cause:
                continue
            return "a plan or a failure"
        if x == "considered":                     # (R2b-11 .. R2b-13: "considered a refit", "also considered selling", "was
            nx_ = f_raw[q + 1] if q + 1 < nf else ""   #  considered for conversion", "A refit was considered in 2008", "was
            sup = _ORDSUP | {"best", "finest", "most", "greatest", "top", "worst"}   # considered by the owners" - never "was
            cop = q > h and (f_raw[q - 1] in _COPULA or f_raw[q - 1] in ("being", "she's", "he's", "it's", "that's", "they're")
                             or (q - 1 > h and f_raw[q - 2] in _COPULA and f_raw[q - 1] in _REPUTE | {"now", "also", "once",
                                                                                                     "then"}))
            by_ = nx_ == "by" and not any(f_raw[r] in sup or f_raw[r] == "one" for r in range(q + 2, min(nf, q + 6)))
            title = nx_ in ("one", "as", "among", "to") or (nx_ == "by" and not by_) or (   # considered the best", "is now
                nx_ == "the" and q + 2 < nf and f_raw[q + 2] in sup)                        #  considered a classic", "was
            if nx_ == "for" or by_ or (nx_.endswith("ing") and not cop) \
                    or (cop and (f_end[q] or nx_ in ("in", "on", "at", "during", "after", "before", "until", "since", ""))) \
                    or not (cop or title or (q > h and f_raw[q - 1] in _REPUTE)):   # considered by many the finest")
                return "a plan or a failure"
        if x in ("declined", "decline", "declines") and q + 1 < nf and f_raw[q + 1] in _DET:
            return "a plan or a failure"          # (R2b-11: "declined the offer" - never "her price declined from ...")
        j_ = q + 2 if f_raw[q + 1:q + 2] == ["away"] else q + 1
        of_ = x == "edge" or "within" in f_raw[max(h, q - 3):q]   # (R2b-13: "within an hour of sinking")
        if x in _NEARW and j_ + 1 < nf and f_raw[j_] == ("of" if of_ else "from") and j_ + 1 in skip \
                and (f_raw[j_ + 1].endswith("ing") or f_raw[j_ + 1] in _NEAR_END) \
                and not str(f_wd[j_ + 1].get("w", "")).strip()[:1].isupper():
            return "a plan or a failure"          # (R2b-11 / R2b-12: "minutes (away) from sinking", "an hour from capsizing", "on
            #                                        the edge of sinking" for its own word - never "minutes from port",
            #                                        "rescued minutes from sinking", "days from Beijing")
        if x == "set" and f_raw[q + 1:q + 3] == ["out", "to"]:
            return "a plan or a failure"          # (R2b-12: "set out to sell her" - never "set out from Newport in 1999")
        if x in ("walked", "walks", "pulled", "pulls") and f_raw[q + 1:q + 2] in (["away"], ["out"]) and q + 1 not in skip \
                and any(y in _DEAL and y != "it" for y in f_raw[max(h, q - 4):q] + f_raw[q + 2:min(e + 1, q + 6)]):
            return "a plan or a failure"          # (R2b-12: "the buyer walked away from the sale" - never "walked away unhurt")
        if x in ("ordered", "instructed", "directed", "authorized", "authorised", "approved") and q + 2 < nf \
                and f_raw[q + 1] in _PRON | _DET | {"him", "them", "that"} \
                and any(r in skip and not numw(r) and not any(f_end[u] for u in range(q, r))
                        for r in range(q + 2, min(nf, q + (7 if f_raw[q + 1] == "that" else 5)))):   # (R2b-14: "ordered that
            #                                                                                       the yacht be sold")
            return "a plan or a failure"          # (R2b-12 / R2b-13: "A judge ordered her / the yacht sold", "The court approved
            #                                        the sale" - an order, never the thing done; never "ordered her in 1999")
        if x == "gave" and f_raw[q + 1:q + 2] == ["up"] and q + 2 < nf and (f_raw[q + 2] == "on" or f_raw[q + 2].endswith("ing")):
            return "a plan or a failure"          # (R2b-10: "gave up on selling" - never "gave up his job and bought her")
        if x == "close" and f_raw[q + 1:q + 2] == ["to"] and q + 2 < nf and f_raw[q + 2].endswith("ing") \
                and not str(f_wd[q + 2].get("w", "")).strip()[:1].isupper():
            return "a plan or a failure"          # (R2b-9: "close to sinking" - never "sank close to shore", "close to Beijing")
        if x == "or" and not (q > 0 and q + 1 < nf and numw(q - 1) and numw(q + 1)):
            return "a doubt"                      # (R2b-10: one of two in its clause - "She sank or was scuttled in 1999"; "2 or 3")
        if x in _FAIL:
            return "a plan or a failure"
        pv_ = q - 1                               # (R2b-21: past an adverb - "to also be sold", "will finally be")
        while pv_ > h and (f_raw[pv_].endswith("ly") or f_raw[pv_] in ("also", "still", "soon", "then", "later", "ever")):
            pv_ -= 1
        if x == "be" and q > h and f_raw[pv_] not in _MODAL and f_raw[pv_] not in ("to", "not", "never", "cannot") \
                and not f_raw[pv_].endswith(("'ll", "'d", "n't")):
            return "a plan or a failure"          # (R2b-20: a subjunctive - "an order that she be seized in 2015", "ruled that
            #                                        she be sold" - an order, never the thing done)
    if s + 1 < nf and f_raw[s] in ("had", "were", "should") and f_raw[s + 1] in _PRON | _DET:
        return "a condition"                      # (an inverted condition: "Had she been sold in 1999, ...")
    sent, ends_ = f_raw[s:t + 1], f_end[s:t + 1]
    for q in range(s, t + 1):                     # (its sentence: no doubt, no "not this", no condition, no counterfactual, no
        if q in skip:                             #  question, nothing taken back - nor a correction or a "but" after its
            continue                              #  clause, nor the next sentence)
        if f_raw[q] in _DOUBT or _saying(sent, q - s, ends_) or (q < t and (f_raw[q], f_raw[q + 1]) in _DOUBT2) \
                or (q + 2 <= t and f_raw[q] in ("lying", "lies") and f_raw[q + 1] == "about"
                    and not (numw(q + 2) or f_raw[q + 2] in ("a", "an", "half"))) \
                or (f_raw[q] == "according" and f_raw[q + 1:q + 2] == ["to"]
                    and (any(y in _ALLEG for y in f_raw[q + 2:q + 5])
                         or _claimant_at(f_raw, q + 2, f_end))):   # (R2b-20 .. R2b-22: "according to the (previous) owner",
            #                                                                     never "the crew list", "the owner's manual")
            return "a doubt"                      # (R2b-10 / R2b-12: "According to the complaint, ...", "The defendants maintain
            #                                        ..." - an allegation; "lying about her age" - never "lying about a mile off")
        if f_raw[q] in _COND:
            return "a condition"
        if modal(q) and (f_raw[q].endswith("'ve") or (q < t and f_raw[q + 1] == "have")):
            return "a counterfactual"             # ("would have", "could've")
        if back(sent, q - s):
            return "taken back"                   # ("..., but that is not true")
        if q > e and (f_raw[q] == "actually" or (q < t and (f_raw[q], f_raw[q + 1]) in _CORRECT2)):
            return "taken back"                   # ("..., in fact, she was leased" - never "She was, in fact, built in 1984")
    for r in range(e + 1, t + 1):                 # ("..., but the sale never went through", "..., but the buyer pulled out")
        if f_raw[r] in ("but", "however", "yet", "though", "although"):
            if undone(f_raw[r + 1:t + 1]) or any(x in ("really", "truly", "actually", "originally") for x in f_raw[r + 1:r + 5]):
                return "taken back"               # (R2b-11: "..., but she was really built in 2003")
            break
    r = z + 1                                     # (R2b-15 .. R2b-17: the deal undone later in its sentence after ANY joint -
    dealw_ = lambda ws_: any((y in _DEAL and y != "it") or y in _PARTY or (y in ("thing", "arrangement") and q_ > 0   # noqa: E731
                                                                             and ws_[q_ - 1] == "whole")
                             for q_, y in enumerate(ws_))   # - each clause after the
    while r <= t:                                 #  claim read alone: "..., only for the deal to collapse", "..., and then the
        u = r + 1                                 #  deal fell through", "... before the sale fell apart" - said of the deal: a
        while u <= t and not f_end[u - 1] and f_raw[u] not in _STOPW:   # deal word or its party in that clause (never "it");
            u += 1                                #  an undo that is the deal's whatever its words ("only for the couple to
        cl_ = f_raw[r:u]                          #  back out"); a clause that opens on the deal's people - a pronoun, a
        rest_ = cl_[1:]                           #  relative, no subject after a joint ("..., and he never paid", "... a
        while rest_ and rest_[0] in ("then", "later", "soon", "eventually", "also", "ultimately", "finally"):   # couple who
            rest_ = rest_[1:]                     #  never paid", "... and never closed") - with a payment, a closing or a
        w1_ = rest_[0] if rest_ else ""           #  withdrawal (_people_undone), the claim's clause or one after it holding
        subj_ = cl_[0] in _SUBJ or (cl_[0] in ("and", "but", "then", "so", "yet")   # a deal word, its party or a sale verb;
                                    and (w1_ in _SUBJ or w1_ in ("never", "not") or w1_.endswith("n't")))   # never in a clause
        core_ = any(_undo_pair(cl_, q, _RETRACT_CORE) for q in range(len(cl_) - 1)) or any(x in _UNDO_CORE for x in cl_)
        own_ = dealw_(cl_) and (undone(cl_) or any(_undo_pair(cl_, q, _RETRACT2B) for q in range(len(cl_) - 1)))
        own_ = own_ or (cl_[0] in ("and", "then", "so") and any(w in ("everything", "all") for w in cl_[1:4])
                        and (dealw_(f_raw[h:r]) or any(y in _SALEV for y in f_raw[h:r])) and undone(cl_))   # (R2b-22: after a
        #                                                   sale, "..., and then it all collapsed / everything fell apart" - never
        #                                                   "..., and it collapsed in a storm in 2008", nor after a launch)
        via_ = subj_ and (dealw_(f_raw[h:r]) or any(y in _SALEV for y in f_raw[h:r])) and _people_undone(cl_)
        rel_ = cl_[0] in ("that", "which") and f_raw[r - 1] != "it" and (f_raw[r - 1] in _DEAL or f_raw[r - 1] in _DEALN) \
            and (undone([f_raw[r - 1]] + cl_)   # ("a deal that collapsed" - R2b-20: its antecedent read with it)
                 or any(_undo_pair(cl_, q, _RETRACT2B) for q in range(len(cl_) - 1)))
        if f_raw[r] not in _EARLIER and (core_ or own_ or via_ or rel_):   # that tells what came before it ("..., after the first
            return "taken back"                   #  buyer backed out"), nor of something else ("... and her deck collapsed",
        r = u                                     #  "... and the new owner pulled out the engines", "and she fell apart")
    if t + 1 < nf:                                # (the next sentence: "Or so the papers say.", "Not quite.", "That's a myth.",
        v = t + 1                                 #  "In fact, she was scrapped.", "The sale never went through." - never "No
        while v < nf - 1 and not f_send[v]:       #  survivors.", "Not one survived.", "That's when the trouble began.")
            v += 1
        nxt, nends_ = f_raw[t + 1:v + 1], f_end[t + 1:v + 1]
        two = list(zip(nxt, nxt[1:]))
        if nxt[0] == "or" or (len(nxt) <= 3 and nxt[0] in ("not", "nope")
                              and nxt[1:2] not in (["one"], ["many"], ["much"], ["all"], ["every"], ["everyone"], ["a"],
                                                   ["long"], ["even"], ["only"])) \
                or (len(nxt) == 1 and nxt[0] in ("no", "never")) or any(back(nxt, k) for k in range(len(nxt))) \
                or nxt[0] == "actually" or (nxt[0] in ("but", "no", "and", "well", "yet") and "actually" in nxt[1:4]) \
                or (bool(two) and (two[0] in _CORRECT2 or (two[0] in _CORRECT_OPEN and nxt[2:3] in (["is"], ["was"])))) \
                or (len(nxt) <= 10 and undone(nxt)) or (len(nxt) <= 8 and any(p_ in _STORY2 for p_ in two)) \
                or (len(nxt) <= 25 and (undone(nxt) or any(_undo_pair(nxt, k, _RETRACT2B) for k in range(len(nxt) - 1)))
                    and any((y in _DEAL and y != "it") or y in _PARTY for y in nxt)) \
                or _turns_out(nxt) \
                or (bool(two) and two[0] == ("at", "least") and ((t + 2 < nf and f_end[t + 2])
                                                                 or nxt[2:3] in (["that's"], ["thats"], ["so"])
                                                                 or nxt[2:4] in (["that", "is"], ["that", "was"]))) \
                or tuple(nxt) in _DISMISS or ("truth" in nxt and ("further" in nxt or "farther" in nxt)) \
                or (bool(two) and two[0] in (("what", "really"), ("what", "actually"))):
            return "taken back"                   # (R2b-9 .. R2b-12: "But she was actually built in 2001.", "The truth is ...",
            #                                        "So the story goes.", "Turns out, ...", "At least that's what ...", "Far from
            #                                        it.", "Nothing could be further from the truth." - never
            #                                        "It actually took three years.", "The real work began in 2001.", "It
            #                                        turned out to be her last voyage."; R2b-15: up to 25 words
            #                                        when it names the deal or its party - "A week before closing, the
            #                                        buyer's lender pulled the financing and the whole deal collapsed.")
        if len(nxt) <= 3 or nxt[0] in ("that", "this", "it", "which", "that's", "it's", "thats", "its"):
            if any((x in _DOUBT and not (x == "said" and k > 0 and nxt[k - 1] in ("that", "having")))   # ("That said, ..."
                   or x in _COND or _saying(nxt, k, nends_)                                             #  is no doubt)
                   for k, x in enumerate(nxt)) or any(p_ in _DOUBT2 for p_ in two):
                return "taken back"               # (pointing back at it: "That's a myth.", "It was a hoax.", "Pure legend.")
        if nxt[0] in ("however", "but", "though", "yet") and undone(nxt):
            return "taken back"                   # ("However, the buyer pulled out." - never "However, she kept her name.")
    return "a question" if "?" in str(f_wd[t].get("w", "")) else ""


def _event_said(date, cap, ws, t0, t1, spans=None):
    """(RI3 R2b-2 .. R2b-16) a timeline event AS said - its date and its caption ONE claim, a FACT. Its date said as ONE run (_date_runs)
    that is a date there: never next to another number ("1999-2001" - its own day is none: "March 5, 1984"), never a number with a
    comma or a currency ("$2,008"), never one of two or of a list ("1984 or 1999", "1999 to 2001", "built and sold in 1984 and
    1999", "1999, 2001 and 2008"), never a bound or a guess (_TQUAL / _APPROX through its time phrase: "by the spring of 1999",
    "pre-1999", "in about 1999"; "in 1999 at the latest", "1999, roughly" - a phrasal verb's "over" is no bound: "took over in
    1999"), never a quantity (the word after it: a clause's end, a function word or a name - never "2008 dollars"). A pair (or a
    date alone) holds only as a FACT, read in ALL the words said (never cut at the shot's edge): no NOT, no verb hedge (almost,
    nearly ...), no failure (tried, failed, cancelled, escaped ...), no plan (was to be, set to, due, gonna ...), no modal (could,
    could've, she'd, she'll ...) in its clause (back over an "and", never past a "but"; on to the next "and" / "but"); no doubt
    (reportedly, some say, legend, false ..., a reporting verb - _saying), no "not this" (instead, rather, except), no condition
    (if, either, "Had she been ..."), no counterfactual ("would have"), no question in its SENTENCE, nor a next sentence that
    takes it back ("Or so the papers say.", "That's a myth.", "In fact, ..."), nor the deal undone later in its sentence after
    any joint ("..., but the sale never went through", "..., only for the deal to collapse", "... to a buyer who never paid") -
    the caption's own words aside (the card shows them: "SALE FAILED"); a reason names the rule a fact broke. A date alone is said
    AS a time (after in / on / during or a time word - never "Hull 1984", "a 1984 Nordhavn"). With a caption, a date run and the
    caption's run (a list row's rule) pair in only three shapes:
      (1) the caption then its date, in one clause: one of in / on / during ("on" only for a day or a month), then up to 3 time words
          ("sold in the early 1990s");
      (2) its date opening the caption's clause (time words only before it: "In the spring of 1999"; a clause may start after "and"
          / "but"), between it and the caption only a pronoun / a determiner / an auxiliary (_gap_ok);
      (3) its date in a phrase that OPENS the sentence, one comma after it ("In 1984, she was built", "A year later, in 2001, she
          sank") - the same words between -
    never a date said with another claim -> why it drops ("date ..." / "caption ..."), or "" """
    date, cap = str(date or "").strip(), str(cap or "").strip()
    said_, raw_, end_, send_, wd_, start_ok = _said_tokens(ws, t0, t1, join_dates=True)
    numtok =lambda i: re.fullmatch(r"\d[\d.]*", said_[i]) is not None or said_[i] in (_NUM_WORDS - {"and"})   # noqa: E731

    def dayno(q):                                     # (a day's number next to its month: "March 5th", "5 March", "the 5th of March")
        if not re.fullmatch(r"\d{1,2}(?:st|nd|rd|th)?", said_[q]):
            return False
        return (q > 0 and said_[q - 1] in _MONTHS) or (q + 1 < len(said_) and said_[q + 1] in _MONTHS) \
            or (q + 2 < len(said_) and said_[q + 1] == "of" and said_[q + 2] in _MONTHS)

    timew = lambda q: raw_[q] in _TIMEW or dayno(q)   # noqa: E731 - (a time phrase's word: "On March 5th,", "A year later,")
    druns = _date_runs(_said_norm(date).split(), said_, raw_, end_)
    if not druns:
        return "date is not said in its shot as written (its words and its numbers, as one run)"

    full, off = _full_tokens(ws, wd_)                 # (R2b-6: ALL the words said - a clause or a sentence never ends at the
    f_said, f_raw, f_end, f_send, f_wd, _ = full      #  shot's edge; the shot's own tokens sit at off ..)
    fact = lambda a, z, skip: _fact(full, off, a, z, skip)   # noqa: E731

    def listed(ds, de):                               # (one of a list of dates: "1984 and 1999", "1999, 2001 and 2008")
        q = de + 1
        if not send_[de] and q < len(said_):
            if raw_[q] in ("and", "or", "nor") and not end_[q]:
                q += 1
            if q < len(said_) and (end_[de] or q > de + 1) and _yearish(q, said_):
                return True
        q = ds - 1                                    # (before it, past its own month / day: "1983 and March 1984")
        while q >= 0 and not end_[q] and (said_[q] in _MONTHS or dayno(q)):
            q -= 1
        if q < 0 or send_[q]:
            return False
        if raw_[q] in ("and", "or", "nor") and not end_[q]:
            return q > 0 and not send_[q - 1] and _yearish(q - 1, said_)
        return end_[q] and _yearish(q, said_)

    _cw = lambda q: str(wd_[q].get("w", "")).strip().rstrip(",.;:!?\"')]")   # noqa: E731 - (a said word, its end marks off)

    def bad_run(ds, de):                              # (the date run is no date there -> why, or "")
        if (ds > 0 and not end_[ds - 1] and numtok(ds - 1) and not dayno(ds - 1)) \
                or (de + 1 < len(said_) and not end_[de] and numtok(de + 1)):
            return "next to another number"           # ("1999-2001", "1999 2 boats" - its own day is none)
        if any(re.fullmatch(r"\d[\d.]*", said_[q]) and (re.search(r"\d,\d", _cw(q)) or any(ch == "%" or unicodedata.category(ch) == "Sc"
                                                                                      for ch in _cw(q)))
               for q in range(ds, de + 1)):
            return "a currency or a thousands comma"   # ("$2,008", "1,999")
        nx = raw_[de + 1] if de + 1 < len(said_) else ""
        if (nx == "or" and not send_[de]) or (nx in ("to", "through", "till", "until") and not end_[de] and _yearish(de + 2, said_)) \
                or (cap and listed(ds, de)) or (not cap and listed(ds, de) and "or" in raw_[de + 1:de + 8]):
            return "one of two or of a list"          # ("1984, or 1985", "1999 to 2001"; with a caption, one of a list: "built and
        #                                               sold in 1984 and 1999" - a date alone in a list claims nothing, unless the
        #                                               list is one of them: "in 1984, 1985 or 1986")
        if not end_[de] and raw_[de + 1:de + 3] == ["at", "the"] and any(x in ("latest", "earliest") for x in raw_[de + 3:de + 5]):
            return "a bound"                          # ("in 1999 at the latest")
        if ds > 0 and raw_[ds - 1] in ("approx", "ca", "c", "circa"):
            return "a guess"                          # (R2b-9: "approx. 1999", "ca. 1999" - its period ends no guess)
        if raw_[de + 1:de + 3] == ["give", "or"]:
            return "a guess"                          # ("1999, give or take")
        q = ds - 1                                    # (a bound or a guess: a _TQUAL / _APPROX word before its time phrase - "by
        while q >= 0 and not end_[q] and timew(q) and raw_[q] != "that":   # the spring of 1999", "in about 1999")
            q -= 1
        if q >= 0 and not end_[q] and raw_[q] in _TQUAL and not (raw_[q] == "to" and q > 0 and _ffwd(raw_, q)):
            return "a bound"                          # (R2b-9 / R2b-10: "Fast forward to 2001" is none - "pushed back to 2001" is)
        if q >= 2 and not end_[q] and raw_[q] == "as" and ((raw_[q - 1] in ("early", "late", "recently", "far", "long", "soon")
                                                            and raw_[q - 2] == "as")
                                                           or (q >= 3 and raw_[q - 1] in ("back", "ago") and raw_[q - 2] in ("far", "long")
                                                               and raw_[q - 3] == "as")):
            return "a bound"                          # (R2b-9 / R2b-10: "as early as 1999", "as far back as 1999")
        b_ = ds - 1                                   # (R2b-10: a range's end said "between the spring of 1999 and the fall of 2001")
        while b_ >= 0 and not end_[b_] and raw_[b_] != "between":
            b_ -= 1
        if b_ >= 0 and raw_[b_] == "between" and not end_[b_] and any(_yearish(r, said_) for r in range(b_ + 1, ds)):
            return "one of two or of a list"
        if q >= 0 and not end_[q] and raw_[q] in _APPROX:
            return "a guess"
        if nx in _APPROX and not send_[de] and (end_[de] or nx in ("roughly", "approximately", "approx", "circa")) \
                and not (de + 2 < len(said_) and numtok(de + 2)):
            return "a guess"                          # ("1999, roughly" - never "sank in 1999 about a mile off", "In 1999, about
        #                                               400 boats ...")
        if any(raw_[p] == "or" for p in range(max(0, ds - 3), ds) if not any(end_[r] for r in range(p, ds))) \
                or (listed(ds, de) and "between" in raw_[max(0, ds - 5):ds]):
            return "one of two or of a list"          # (R2b-9: "between 1999 and 2001" - its end is no date of its own)
        if any(said_[q] in ("hundred", "thousand") for q in range(ds, de + 1)) \
                and not (ds > 0 and (end_[ds - 1] or raw_[ds - 1] in _CONNECT | {"of", "since", "by", "until", "till", "from",
                                                                                 "through", "early", "late", "mid", "spring",
                                                                                 "summer", "autumn", "fall", "winter", "year",
                                                                                 "season"})):
            return "a quantity or a boat's year"      # (R2b-9 / R2b-10: "Only two thousand were built" - a count, no year)
        if nx in ("were", "are", "have") and not end_[de] and not (ds > 0 and raw_[ds - 1] in _CONNECT):
            return "a quantity or a boat's year"      # (R2b-10: "Only 2000 were built" - a year takes "was")
        name = de + 1 < len(said_) and str(wd_[de + 1].get("w", "")).strip()[:1].isupper() \
            and (ds == 0 or end_[ds - 1] or raw_[ds - 1] in _CONNECT | {"of"} or said_[ds - 1] in _MONTHS
                 or (raw_[ds - 1] in ("early", "late", "mid", "spring", "summer", "autumn", "fall", "winter")
                     and (ds == 1 or end_[ds - 2] or raw_[ds - 2] in _CONNECT | {"of", "from", "since", "until", "by"}))) \
            and not (de + 2 < len(said_) and re.fullmatch(r"\d+[a-z]{0,2}", said_[de + 2]))   # (a name after it:
        #      "In 1999 Smith", "In late 1999 Scott" - only after in / on / during / of, a month, a time word or a clause's start,
        #      never before a model's number: "in a / that / the same / an early 1999 Nordhavn", "1999 Nordhavn 46s" is a boat's year)
        return "a quantity or a boat's year" if not end_[de] and nx and nx not in _AFTER and not name else ""
    kept, why_ = [], set()                            # (R2b-8: why each run is no date there - the reason says it)
    for r in druns:
        b_ = bad_run(*r)
        if b_:
            why_.add(b_)
        else:
            kept.append(r)
    druns = kept
    if not druns:
        return ("date is said only with a NOT, an 'or', in a list of dates or with a word that changes it (before, until, by, "
                "around, after, than ...) - " + ", ".join(sorted(why_)))
    tm = lambda i: _f(wd_[i].get("s"))               # noqa: E731
    if not cap:                                       # (R2b-6: a date alone, said AS a time - after in / on / during, a time word,
        def timed(ds):                                #  "and" after another date, a clause's start - never "Hull 1984", "a 1984
            p = ds + off - 1 if off is not None else -1   # Nordhavn"; a fact)
            if p < 0:
                return True
            if f_raw[p] in ("no", "number", "hull", "#"):
                return False                          # (R2b-9: "Hull No. 1984" is a number, no time)
            if f_raw[p] == "to" and p > 0 and _ffwd(f_raw, p):
                return True                           # (R2b-9: "Fast forward to 2001,")
            if f_raw[p] in ("a", "an", "the"):        # (after "a" / "the" only in a time phrase: "in the 1990s")
                return p > 0 and f_raw[p - 1] in ("in", "on", "during", "of", "since", "by", "until", "till", "from", "through")
            return f_end[p] or f_raw[p] in _TIMEW or (p >= off and dayno(p - off)) \
                or (f_raw[p] == "and" and p > 0 and _yearish(p - 1, f_said))
        alone, labs = [], set()
        for r in druns:
            lab = fact(r[0], r[1], set(range(r[0], r[1] + 1))) if timed(r[0]) else "not as a time"
            if lab:
                labs.add(lab)
            else:
                alone.append(r)
        if not alone:
            return ("date alone is said only with a NOT, a doubt or not as a time (after in / on / during, a time word) - "
                    + ", ".join(sorted(labs)))
        if spans is not None:
            spans += [(tm(s), tm(e)) for s, e in alone]
        return ""
    cruns, pairs, labs = [], [], set()
    w = _row_said(cap, ws, t0, t1, runs=cruns)
    day = any(x.lower() in _MONTHS for x in re.findall(r"[^\W\d_]+", date))
    capw = {_fold(x) for x in _said_norm(cap).split()}
    for cs, ce in ([] if w else cruns):
        for ds, de in druns:                          # (its own words never count against it: "SALE FAILED" shows the failure)
            skip = set(range(ds, de + 1)) | {q for q in range(cs, ce + 1) if said_[q] in capw}
            if ds > ce:                               # (1) the caption, then its date
                gap = [raw_[q] for q in range(ce + 1, ds)]
                if gap[:1] and gap[0] in _CONNECT and (gap[0] != "on" or day) and len(gap) <= 4 \
                        and all(x in _TIMEW and x not in _CONNECT for x in gap[1:]) \
                        and not any(end_[q] for q in range(ce, ds)):
                    lab = fact(cs, de, skip)
                    if lab:
                        labs.add(lab)
                    else:
                        pairs.append((cs, de))
                continue
            if de >= cs or not _gap_ok([raw_[q] for q in range(de + 1, cs)]):
                continue
            if not any(end_[q] for q in range(de, cs)):   # (2) its date opening the caption's clause
                c = _head(ds, end_, raw_, start_ok)
                if c is not None and ds - c <= 5 and all(timew(q) for q in range(c, ds)):
                    lab = fact(c, ce, skip)
                    if lab:
                        labs.add(lab)
                    else:
                        pairs.append((ds, ce))
                continue
            if end_[de] and not send_[de] and not any(end_[q] for q in range(de + 1, cs)):   # (3) an opening phrase, one comma
                s0 = ds
                while s0 - 1 >= 0 and not send_[s0 - 1]:
                    s0 -= 1
                pre = range(s0, ds)
                if (s0 > 0 or start_ok) and len(pre) <= 5 and all(timew(q) for q in pre) and sum(end_[q] for q in pre) <= 1:
                    lab = fact(s0, ce, skip)
                    if lab:
                        labs.add(lab)
                    else:
                        pairs.append((ds, ce))
    if not pairs:
        return f"caption {w}" if w else ("date is not said with its caption as a fact (one claim: the date said in the clause of what "
                                         "happened then)" + (" - " + ", ".join(sorted(labs)) if labs else ""))
    if spans is not None:
        spans += [(tm(a), tm(z)) for a, z in pairs]
    return ""


_UNITW = frozenset(MAG) | frozenset({
    "dollars", "dollar", "bucks", "euros", "euro", "pounds", "pound", "sterling", "yen", "francs", "feet", "foot", "ft", "metres",
    "meters", "metre", "meter", "inches", "inch", "knots", "knot", "kts", "miles", "mile", "nm", "kilometres", "kilometers", "km",
    "tons", "tonnes", "ton", "tonne", "lbs", "kg", "kilos", "hp", "horsepower", "kw", "litres", "liters", "gallons", "gallon",
    "percent", "per", "cent", "degrees", "hours", "hour", "days", "years", "months", "weeks", "minutes", "people", "guests", "crew",
    "cabins", "berths", "engines", "nautical", "square", "cubic", "mph", "kph", "mpg", "gph", "us", "usd", "mil", "mln"})   # (RI3
#                                         R2c: the words a side's number is said with - "11.2 million dollars", "40 feet")
_UNITN = {"ft": "feet", "foot": "feet", "kts": "knots", "knot": "knots", "kn": "knots", "dollar": "dollars", "bucks": "dollars",
          "usd": "dollars", "us": "dollars", "euro": "euros", "metre": "meters", "metres": "meters", "meter": "meters", "mile": "miles",
          "ton": "tons", "tonne": "tons", "tonnes": "tons", "hour": "hours", "day": "days", "gallon": "gallons", "inch": "inches",
          "pound": "pounds", "hp": "horsepower"}   # (RI3 R2c-3: one unit, many words - "40 feet" and "60 ft" are one measure)
_CHANGEV = frozenset({
    "dropped", "drops", "fell", "falls", "rose", "rises", "grew", "grows", "climbed", "climbs", "jumped", "jumps", "shrank",
    "shrinks", "went", "goes", "changed", "changes", "switched", "switches", "moved", "cut", "slashed", "raised", "increased",
    "increases", "decreased", "decreases", "reduced", "lowered", "doubled", "tripled", "halved", "upgraded", "converted", "turned",
    "became", "becomes", "plunged", "soared", "tumbled", "slid", "dipped", "surged", "spiked", "ballooned", "skyrocketed",
    "crashed", "renamed", "repowered", "expanded", "stretched", "extended", "lengthened", "shortened", "declined", "declines",
    "slipped", "sank", "sagged", "shed", "gained", "improved", "dwindled", "shifted"})   # (RI3 R2c: a word that says X became Y -
#                                         never one that turns it round: "replaced", "swapped", "succeeded", "overtook")
_WORDCHANGE = frozenset({"changed", "switched", "converted", "upgraded", "repowered", "renamed", "became", "becomes", "turned",
                         "refitted"})   # (RI3 R2c-3: between two sides of WORDS only a change word - never a move: "the crew
#                                          jumped to the lifeboat", "stretched from Norfolk to Miami"; "turned" only "into")
_WORDCHANGE_A = frozenset({"changed", "switched", "converted", "repowered", "renamed"})   # (RI3 R2c-5: "from X to Y" between two
#                                         sides of words only after a word that changes a state - never "refitted from keel to
#                                         masthead", "turned from Newport to Bermuda", "upgraded from the cabin to the engine room")
_LADDER_ADJ = frozenset({"bigger", "larger", "newer", "longer", "smaller", "older", "pricier", "heavier"})   # (RI3 R2c-7: a ladder
#                                         said in the past is still a ladder - "climbed from 3 thousand to 9 thousand for bigger boats")
_EXTENT_CUE = frozenset({"goes", "go", "spans", "span", "extends", "stretches", "ranges", "range", "runs", "run"})   # (RI3 R2c-3:
#                                         a present-tense extent before "from" is a range - "The scale goes from 8 knots to 10")
_BECOME = frozenset({"became", "becomes", "renamed"})   # (RI3 R2c: the change words that take what it became with no "to" -
#                           "Her diesel became electric", "Wind Dancer was renamed Lacey Kay"; "dropped 8.45 million" is BY that much)
_VSFILL = frozenset({"a", "an", "the", "just", "only", "mere", "her", "his", "its", "their"})   # (RI3 R2c: a side's own lead word)
_RANGEW = frozenset({"anywhere", "between", "range", "ranges", "ranging", "ranged", "varies", "vary", "varying", "varied",
                     "spans", "spanning"})   # (RI3 R2c-2: "from X to Y" as a range, never a change - "sell for anywhere from
#                                               8.45 million to 11.2 million")
_QUALW = frozenset({"over", "under", "above", "below", "about", "around", "roughly", "approximately", "approx", "nearly",
                    "almost", "circa", "some", "upwards", "close", "shy", "north", "excess", "ballpark", "estimated",
                    "somewhere"})   # (RI3 R2c-2 / R2c-3: a number said
#                                                                                         as a bound or a guess - "over 11.2 million")
_QUAL2 = frozenset({("more", "than"), ("less", "than"), ("fewer", "than"), ("up", "to"), ("at", "most"), ("at", "least"),
                    ("as", "much"), ("as", "little"), ("as", "many"), ("close", "to"), ("in", "excess"), ("as", "low"),
                    ("as", "high"), ("as", "few"), ("much", "as"), ("little", "as"), ("many", "as"), ("few", "as"),
                    ("high", "as"), ("low", "as"), ("far", "as"), ("long", "as")})   # (R2c-5: "as high as 11.2 million" - the
#                                                    pair before the number is the second "as" and its word)
_POSTQ = frozenset({"ish", "plus", "thereabouts", "abouts", "roughly", "approximately", "approx"})   # (RI3 R2c-3 / R2c-4: a
#                                                    guess after it - "8 million or so", "8 million-ish", "11.2 million, roughly")
_POSTQ2 = frozenset({("or", "so"), ("or", "more"), ("or", "less"), ("give", "or"), ("and", "up"), ("at", "best"), ("at", "most"),
                     ("or", "thereabouts"), ("more", "or")})
_QUAL_OF = frozenset({"neighborhood", "neighbourhood", "region", "order", "tune", "vicinity"})   # (RI3 R2c-4: "in the neighborhood
#                                                    of 11.2 million" is a guess)
_RANGE_ALL = _RANGEW | frozenset({"start", "starts", "starting", "begin", "begins", "beginning", "depending", "depends", "depend",
                                  "based", "priced", "maximum", "minimum", "tops", "options", "option"})   # (RI3 R2c-4: a ladder
#                     or a range in its clause or after it, whatever its shape - "starts at 8.45 million and goes up to 11.2 million",
#                     "climbs from ... to ... depending on the trim")
_IDIOMS = frozenset({("bow", "stern"), ("stem", "stern"), ("top", "bottom"), ("head", "toe"), ("end", "end"), ("start", "finish"),
                     ("front", "back"), ("fore", "aft"), ("side", "side"), ("coast", "coast"), ("port", "starboard")})   # (RI3
#                     R2c-4: "refitted from stem to stern" names a whole, never a change)
_PASSIVE_EXT = frozenset({"stretched", "extended", "spanned", "lengthened", "widened"})   # (RI3 R2c-4: a change only said of
#                     her - "She was stretched from 57 to 62 feet", "lengthened her from" - never "The reef extended from 8 to 12")
_NUMPREV = frozenset({"number", "no", "model", "hull", "class", "series", "lot", "flight", "version", "mark", "mk", "type"})   # (RI3
#                                                    R2c-3: a number that names a thing - "hull number 57", "the model 46")


def _vs_value(v):
    """(RI3 R2c) a versus side's number as said: a string as written, an int, a whole float as an int ("8", never "8.0") - else ""
    """
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        return ""
    if isinstance(v, float):
        return (str(int(v)) if v.is_integer() else repr(v)) if math.isfinite(v) else ""
    return str(v)


def _vs_units(raw_, end_, z):
    """(RI3 R2c-3) the unit words said right after a side's number run (up to 2, never past a clause's end) -> (their set without
    a size word, the last token's index)"""
    k = z
    while k - z < (3 if "per" in raw_[z + 1:k + 1] else 2) and k + 1 < len(raw_) and not end_[k] and raw_[k + 1] in _UNITW:
        k += 1
    return {_UNITN.get(x, x) for x in raw_[z + 1:k + 1] if x not in MAG and x != "per"}, k


def _vs_runs(it, said_, raw_, end_, send_, wd_, start_ok, to_side=False):
    """(RI3 R2c-2 / R2c-3) where a side's number is said AS its measure: each run of its digits (or their spelled reading) - never a
    year or a day without a unit or a sign ("from 2015 to 2020", "the 5th"), never a model's or a hull's number ("the Nordhavn 57",
    "hull number 57", a bare number with no unit word after it), never a bound or a guess before or after it ("over 11.2 million",
    "8 million or so"; a to's "up to" is its gap's)"""
    v = _vs_value(it.get("value"))
    bare = not str(it.get("prefix") or "").strip() and not str(it.get("suffix") or "").strip()
    out = []
    for a, z in (_date_runs(_said_norm(v).split(), said_, raw_, end_) if _said_norm(v) else []):
        tok = raw_[a]
        if bare and (re.fullmatch(r"[12]\d{3}", tok) or re.search(r"\d(?:st|nd|rd|th)$", raw_[z])):
            continue
        pw = str(wd_[a - 1].get("w", "")).strip() if a > 0 and wd_[a - 1] is not wd_[a] else ""
        first = (a - 1 == 0 and start_ok) or (a >= 2 and send_[a - 2])
        units, k = _vs_units(raw_, end_, z)
        if bare and re.fullmatch(r"\d{1,3}", tok) and k == z:
            continue                                  # (a bare small number with no unit word after it names a thing)
        if pw[:1].isupper() and (not first or bare or k == z) or (a > 0 and raw_[a - 1] in _NUMPREV):
            continue
        if (a > 0 and raw_[a - 1] in _QUALW) or (a > 1 and raw_[a - 1] == "of" and raw_[a - 2] in _QUAL_OF) \
                or (a > 1 and (raw_[a - 2], raw_[a - 1]) in _QUAL2 and not (to_side and (raw_[a - 2], raw_[a - 1]) == ("up", "to"))):
            continue
        nx = raw_[k + 1:k + 3]
        if (nx[:1] and nx[0] in _POSTQ) or tuple(nx) in _POSTQ2:
            continue
        out.append((a, z))
    return out


def _vs_num_spans(it, ws, t0, t1, to_side=False):
    """(RI3 R2c-2 / R2c-3) where a side's number is said AS its measure in its shot (_vs_runs), with up to 2 of its unit words, as
    (start, end) seconds - its at_word must be one of those words (_rows_in_order)"""
    said_, raw_, end_, send_, wd_, start_ok = _said_tokens(ws, t0, t1, join_dates=True)   # (R2c-5: as _versus_said reads them)
    out = []
    for a, z in _vs_runs(it, said_, raw_, end_, send_, wd_, start_ok, to_side):
        out.append((_f(wd_[a].get("s")), _f(wd_[_vs_units(raw_, end_, z)[1]].get("s"))))
    return out


def _vs_gap(gap, words=False):
    """(RI3 R2c) the said words BETWEEN a versus's two sides -> its shape ("A": "... to" - a from's "from" and a change word right
    before it needed; "B": a change word in the past; "C": versus / vs / compared to / with - refused by _versus_said, R2c-5) or
    None: up to 3 of the from's unit words first
    ("11.2 million dollars"), then only that shape's own words and one lead word of the to ("to just 8.45", "all the way down to
    8.45") - never another word ("and another dropped to 8.45"); words (two sides of words): only a change word, never a move"""
    i, n = 0, len(gap)
    while i < n and i < 3 and gap[i] in _UNITW:
        i += 1
    rest = lambda j: n - j <= 1 and all(x in _VSFILL for x in gap[j:])   # noqa: E731
    if gap[i:i + 3] == ["all", "the", "way"]:
        i += 3                                        # ("from 11.2 million all the way down to 8.45")
    if i + 1 < n and gap[i] in ("down", "up") and gap[i + 1] == "to":
        i += 1                                        # ("from 11.2 million down to 8.45")
    if i < n and gap[i] == "to":
        return "A" if rest(i + 1) else None
    if i < n and gap[i] in ("versus", "vs"):
        return "C" if rest(i + 1) else None
    if i + 1 < n and gap[i] == "compared" and gap[i + 1] in ("to", "with"):
        return "C" if rest(i + 2) else None
    if i < n and gap[i] in ("and", "then", "but"):
        i += 1
        if i < n and gap[i] == "then" and gap[i - 1] == "and":
            i += 1
    aux = i < n and gap[i] in ("was", "were", "had", "has", "have", "been", "got")   # (R2c-7: never "is" / "are" - a present
    #                                                                                 passive: "and is raised to 11.2 for the long-range")
    if aux:
        i += 1
    if not (i < n and gap[i] in (_WORDCHANGE if words else _CHANGEV)):
        return None
    verb = gap[i]
    if verb.endswith("s"):                            # (R2c-5 / R2c-6: a change said in the past only - never a ladder in the
        return None                                   #  present, "then" or not: "is 8.45 million and goes up to 11.2 million")
    if verb in _PASSIVE_EXT and not aux:              # (R2c-4: "was 40 feet, then was stretched to 46" - never "and extended to 12")
        return None
    i += 1
    if words and verb == "turned" and not (i < n and gap[i] == "into"):
        return None
    if gap[i:i + 3] == ["all", "the", "way"]:
        i += 3
    if i < n and gap[i] in ("down", "up"):
        i += 1
    if i < n and gap[i] in ("to", "into"):
        i += 1
    elif verb not in _BECOME:                         # ("dropped 8.45 million" is a drop BY it - only "dropped to 8.45")
        return None
    return "B" if rest(i) else None


def _versus_said(sc, ws, t0, t1, spans=None):
    """(RI3 R2c .. R2c-7) a versus's arrow AS said - its from and its to ONE claim, said as a FACT (the timeline's model, _fact):
    each side's said run (a number AS its measure - _vs_runs; words: a list row's rule), the from's run before the to's, in ONE
    sentence, the words between them one of two shapes (_vs_gap): "dropped from 11.2 million dollars to 8.45 million" (A: a
    "from" right before the from and a change word right before it - "cut her price from" - never a range, a route or a span:
    "sells for anywhere from ... to ...", "sailed from Newport to Bermuda", "The scale goes from 8 knots to 10"), "was 11.2 million,
    then dropped to 8.45" (B: a change word, said in the past) - never "40 feet versus 60 feet" (C: two things
    compared - R2c-5), never a word side's extent ("refitted from keel to masthead": words only after changed / switched /
    converted / repowered / renamed), never an infinitive ("pushed her to cut her price from"); two numbers of ONE measure (the
    same currency, the same unit and sign, declared and said) - never two claims ("Her price was 11.2 million, and another boat's
    was 8.45 million"). spans (R2c-5): {0: [...], 1: [...]} - where each side is said in the pair that makes the claim, so its
    at_word is one of THOSE words -> why it drops, or "" """
    its = [it for it in sc.get("items") or [] if isinstance(it, dict)]
    if [it.get("kind") for it in its] != ["from", "to"]:
        return ""                                     # (check() refuses it already)
    said_, raw_, end_, send_, wd_, start_ok = _said_tokens(ws, t0, t1, join_dates=True)
    if not said_:
        return "its sides are not said in its shot"
    nums = [it.get("value") is not None for it in its]
    if all(nums):                                     # (one measure: "$11.2M" to "$8.45M", "40 FT" to "60 FT" - never "57" to
        cur = [(re.sub(r"[^A-Za-z]", "", str(it.get("prefix") or "")).upper(),   # "$8.45M", "8 KN" to "3", "EUR" to "USD",
                re.sub(r"[^\W\d_]|[\d\s.,]", "", str(it.get("prefix") or ""))) for it in its]   # "$11.2M" to "$8.45")
        cur = [("", "$") if c_ in ("US", "USD") and s_ in ("$", "") else (c_, s_) for c_, s_ in cur]   # (R2c-5: "US$" is "$")
        sym = [re.sub(r"[A-Za-z\s.]", "", str(it.get("suffix") or "")) for it in its]   # (R2c-5: "50%" to "40" - two measures)
        if sym[0] != sym[1]:
            return "its two numbers are not one measure (the same currency, the same unit)"
        unit = [re.sub(r"[^a-z]", "", str(it.get("suffix") or "").lower()) for it in its]
        scaled = [u in MAG or u == "m" for u in unit]
        unit = ["" if s_ else _UNITN.get(u, u) for u, s_ in zip(unit, scaled)]
        if cur[0] != cur[1] or unit[0] != unit[1] or scaled[0] != scaled[1]:
            return "its two numbers are not one measure (the same currency, the same unit)"
    runs, own = [], []                                # (each side's runs; the words of a side that are its own - a number's all)
    for j, it in enumerate(its):
        if it.get("value") is not None:
            runs.append(_vs_runs(it, said_, raw_, end_, send_, wd_, start_ok, to_side=j == 1))
            own.append(None)
        else:
            r_ = []
            _row_said(str(it.get("text") or ""), ws, t0, t1, runs=r_)
            runs.append(r_)
            own.append({_fold(x) for x in _said_norm(it.get("text") or "").split()})
    mine = lambda a, z, w_: {q for q in range(a, z + 1) if w_ is None or said_[q] in w_}   # noqa: E731
    lo = lambda q: q + 1 < len(raw_) and not str(wd_[q + 1].get("w", "")).strip()[:1].isupper()   # noqa: E731 - (R2c-5: "40
    stop = lambda q: send_[q] and not (raw_[q] in ("vs", "ft", "approx") and lo(q))   # noqa: E731 - ft. to 46 ft." ends no
    cl = lambda q: end_[q] and not (raw_[q] in ("vs", "ft", "approx") and lo(q))      # noqa: E731 - sentence; "40 ft. Then" does)
    if not any(nums) and tuple(_fold(_said_norm(it.get("text") or "")) for it in its) in _IDIOMS:
        return "its from and its to are an idiom, no change (\"from stem to stern\")"
    words = not any(nums)
    if words and _fold(_said_norm(its[0].get("text") or "")) == _fold(_said_norm(its[1].get("text") or "")):
        return "its from and its to are the same words, no change (\"from year to year\")"   # (R2c-5)
    cue = lambda x: x in _WORDCHANGE_A if words else (x in _CHANGEV and x not in _EXTENT_CUE)   # noqa: E731

    def cue_at(i):                                    # (R2c-4: a past extent only said of her - "was stretched", "lengthened her")
        if not cue(raw_[i]) or (i > 0 and raw_[i - 1] in ("to", "is", "are", "am")) or raw_[i].endswith("s"):
            return False                              # (R2c-5 .. R2c-7: never an infinitive - "pushed her to cut her price from" -
        #                                                nor a present, active or passive: "Fuel burn climbs from 8 to 14 gallons an
        #                                                hour as you speed up", "The engines are upgraded from 400 to 600 horsepower")
        return raw_[i] not in _PASSIVE_EXT or (i > 0 and raw_[i - 1] in ("was", "were", "been", "being")) \
            or (i + 1 < len(raw_) and raw_[i + 1] in _DET | _PRON)
    full, off = _full_tokens(ws, wd_)
    labs = set()
    for fs, fe in runs[0]:
        for ts, te in runs[1]:
            if ts <= fe or any(stop(q) for q in range(fs, te)) or sum(cl(q) for q in range(fe, ts)) > 1:
                continue
            shape = _vs_gap([raw_[q] for q in range(fe + 1, ts)], words=words)
            if shape is None:
                continue
            if shape == "C":                          # (R2c-5: "X versus Y" compares two things - "4 million versus 2 million for a
                labs.add("two things compared, no change")   # used one" - never a change from X to Y)
                continue
            h_ = fs                                   # (R2c-4: a ladder or a range anywhere in its clause and after it, whatever
            while h_ - 1 >= 0 and not cl(h_ - 1):     #  its shape - "starts at 8.45 million and goes up to 11.2 million")
                h_ -= 1
            e_ = te
            while e_ + 1 < len(raw_) and not stop(e_):
                e_ += 1
            if any(raw_[r] in _RANGE_ALL or raw_[r] in _LADDER_ADJ for r in range(h_, e_ + 1)):   # (R2c-7: "for bigger boats")
                labs.add("a range or a route, no change")
                continue
            if all(nums):                             # (the units SAID: "11.2 million dollars to 8.45 million euros" is two)
                fu, tu = _vs_units(raw_, end_, fe)[0], _vs_units(raw_, end_, te)[0]
                if fu and tu and fu != tu:
                    labs.add("two measures said")
                    continue
            if shape == "A":                          # (a "from" right before the from; a change word right before it: "dropped
                p = fs - 1 if fs >= 1 and raw_[fs - 1] == "from" else \
                    fs - 2 if fs >= 2 and raw_[fs - 2] == "from" and raw_[fs - 1] in _VSFILL else None   # from", "fell sharply
                if p is None:                                                                      # from", "cut her price from")
                    continue
                ok_ = (p >= 1 and not cl(p - 1) and cue_at(p - 1)) \
                    or (p >= 2 and not cl(p - 2) and not cl(p - 1) and cue_at(p - 2)
                        and (raw_[p - 1].endswith("ly") or raw_[p - 1] in ("up", "down", "back") or raw_[p - 1] in _DET | _PRON)) \
                    or any(p >= k and not any(cl(r) for r in range(p - k, p)) and cue_at(p - k) and raw_[p - k + 1] in _DET
                           for k in (3, 4))
                h_ = p
                while h_ - 1 >= 0 and not cl(h_ - 1):
                    h_ -= 1
                if not ok_ or any(raw_[r] in _RANGEW for r in range(h_, te + 1)):
                    inf_ = any(p - k >= 1 and raw_[p - k - 1] == "to" and cue(raw_[p - k]) for k in (1, 2, 3, 4))
                    pres_ = any(p - k >= 0 and not any(cl(r) for r in range(p - k, p)) and raw_[p - k].endswith("s")
                                and cue(raw_[p - k]) for k in (1, 2, 3, 4))   # (R2c-7: in its own clause only)
                    labs.add("a plan or a request, no change done" if not ok_ and inf_ else
                             "a ladder or a range said in the present, no change" if not ok_ and pres_ else
                             "a range or a route, no change")
                    continue                          # (R2c-5: "pushed her to cut her price from" - a request)
            lab = _fact(full, off, fs, te, mine(fs, fe, own[0]) | mine(ts, te, own[1]))
            if not lab:
                if spans is not None:                 # (R2c-5: each side's at_word on THIS pair's words - never an earlier run)
                    ue = lambda j, z: _vs_units(raw_, end_, z)[1] if its[j].get("value") is not None else z   # noqa: E731
                    tm_ = lambda q: _f(wd_[q].get("s"))   # noqa: E731
                    spans[0], spans[1] = [(tm_(fs), tm_(ue(0, fe)))], [(tm_(ts), tm_(ue(1, te)))]
                return ""
            labs.add(lab)
    return ("its from and its to are not said as one change, as a fact (from X to Y, X dropped to Y - in one "
            "sentence)" + (" - " + ", ".join(sorted(labs)) if labs else ""))


_ACTV = frozenset({
    "drive", "drives", "drove", "power", "powers", "powered", "turn", "turns", "turned", "spin", "spins", "spun", "feed", "feeds",
    "fed", "pump", "pumps", "pumped", "charge", "charges", "charged", "cool", "cools", "cooled", "heat", "heats", "heated",
    "supply", "supplies", "supplied", "fuel", "fuels", "fueled", "fuelled", "control", "controls", "controlled", "steer", "steers",
    "steered", "operate", "operates", "operated", "generate", "generates", "generated", "produce", "produces", "produced",
    "deliver", "delivers", "delivered", "rotate", "rotates", "rotated"})   # (RI3 R2d / R2d-2: X acts on Y, its to-item right
#                     after it - "The engine drives the gearbox"; never a motion, a route or a push: go, run, lead, pass, return,
#                     reach, travel, move, push, pull, send, carry - "The race ran from Newport to Bermuda", "The storm drove her
#                     onto the rocks")
_OUTV = frozenset({"make", "makes", "made"})   # (RI3 R2d-2: an output - only toward a figure: "The engine makes 800 horsepower")
_FLOWV = frozenset({"feed", "feeds", "fed", "supply", "supplies", "supplied", "pump", "pumps", "pumped", "deliver", "delivers",
                    "delivered", "transfer", "transfers", "transferred", "send", "sends", "sent", "carry", "carries",
                    "carried"})   # (RI3 R2d-2 / R2d-3: a flow toward its to-item, only of what it carries (_CARRIED) - "feeds fuel
#                     to the engine", "Fuel is pumped from the tank to the engine" - never "The yacht was delivered from Newport
#                     to Fort Lauderdale", "The ferry carries passengers from Miami to Nassau")
_FLOWN = frozenset({"flow", "flows", "flowed", "drain", "drains", "drained"})   # (RI3 R2d-3: a flow whatever flows - "Fuel flows
#                     from the tank to the engine", "The bilge drains into the sump")
_FFLOW = _FLOWV | _FLOWN   # (RI3 R2d-2: the verbs before a flow's "from" - never "runs from Norfolk to Miami")
_PARTV = _FFLOW | frozenset({"connect", "connects", "connected"})   # (RI3 R2d-2 / R2d-3: a verb then its particle - "flows into
#                     the tank", "connects to the gearbox"; never "linked": an association, "The owner was linked to the fraud")
_SYMV = frozenset({"connected", "attached", "coupled", "bolted", "geared"})   # (RI3 R2d-2 .. R2d-4: never "wired": "The deposit
#                     was wired to the seller";
#                     a passive that keeps the arrow's way - "The engine is connected to the gearbox"; never "is driven through")
_CARRIED = frozenset({"fuel", "power", "water", "oil", "air", "signal", "signals", "current", "coolant", "energy", "electricity",
                      "exhaust", "gas", "diesel", "torque", "heat", "steam", "fluid", "seawater", "data",
                      "pressure"})   # (RI3 R2d-2: what a flow carries - never "sent the yacht to the bottom", "carried the boat
#                     into the harbor", "carries passengers from Miami to Nassau")
_PEOPLEW = frozenset({"owner", "owners", "captain", "crew", "buyer", "buyers", "seller", "sellers", "family", "police", "court",
                      "judge", "fraud", "crime", "cartel", "investors", "lawyer", "lawyers", "government", "prosecutors",
                      "authorities", "man", "woman", "accident", "scandal", "company"})   # (RI3 R2d-3: a person or a case - a
#                     link or a charge said of one is another sense: "The owner was connected to the cartel", "Prosecutors charged
#                     the owner")
_SENSEV = frozenset({"connect", "connects", "connected", "charge", "charges", "charged", "attach", "attaches",
                     "attached"})   # (RI3 R2d-3 / R2d-4: their other senses)
_EVENTW = frozenset({"crash", "sinking", "fire", "collision", "lawsuit", "incident", "death", "deaths", "explosion", "sale",
                     "deal", "dispute", "debt", "investigation", "case", "claim", "money", "funds", "cash", "payment", "deposit",
                     "lien", "loan"})   # (RI3 R2d-4: an event, a case or money - a link said of one is an association or a
#                     payment: "The crash was connected to a fuel leak", "A lien was attached to the yacht")
_PLACEW = frozenset({"harbor", "harbour", "port", "marina", "island", "islands", "coast", "shore", "dock", "docks", "bay", "city",
                     "town", "sea", "ocean", "river", "lake", "yard", "boatyard", "shipyard", "terminal", "refinery", "mainland",
                     "airport", "hospital", "scene", "base", "station", "bottom", "beach", "pier"})   # (RI3 R2d-4: a place
#                     - a flow toward one is a route: "The tanker delivered fuel to the harbor", "from the marina to the boatyard")
_PUSHV = frozenset({"drive", "drives", "drove", "driven", "push", "pushes", "pushed", "turn", "turns", "turned", "steer", "steers",
                    "steered"})   # (RI3 R2d-4: "drove the yacht to the rocks", "drove the owner to bankruptcy" - another sense)
_EX_ADV = frozenset({"directly", "also", "really", "actually", "physically", "mechanically", "hydraulically", "electrically",
                     "constantly", "continuously", "usually", "normally", "typically", "simply", "still", "always",
                     "now"})   # (RI3 R2d-2: an adverb before the verb - never "The engine assembly drives ...")
_RELP = frozenset({"to", "into", "through"})   # (RI3 R2d / R2d-2: the particle before the to-item - never "onto" / "toward")
_BAREIRR = frozenset({"drove", "spun", "fed", "sent", "made"})   # (RI3 R2d-2: a past with no -s / -ed)
_HEADPREP = frozenset({"of", "on", "in", "at", "for", "with", "by", "about", "from", "under", "behind", "inside", "near", "beside",
                       "aboard", "to", "into", "onto", "off"})   # (RI3 R2d-2: a from-item right after one is a part of another
#                     thing - "the fuel pump on the engine feeds", "the roar of the engine drives")
_TAILOK = frozenset({"and", "or", "but", "so", "then", "too", "via", "as", "while", "when", "which", "that", "who", "itself",
                     "themselves", "directly", "again", "instead", "together", "alone", "overnight", "nonstop", "now", "here",
                     "there", "today", "only", "even", "anyway", "underway", "below", "above", "forward", "aft", "astern", "ahead",
                     "hard", "fast", "all", "both", "every", "each", "harder", "faster", "where", "whenever"})   # (RI3 R2d-2 /
#                     R2d-3: a word that may follow a to-item - never a noun it is part of: "the gearbox oil pump", "drives the
#                     passengers mad")
_PHRASAL = frozenset({"around", "round", "into", "onto", "over", "back", "away", "off", "up", "down", "out", "aground",
                      "ashore"})   # (RI3 R2d-3: a phrasal verb's particle after the to-item - another sense: "turned the boat
#                     around", "drove the yacht into the reef", "turned the marina into a disaster zone")
_SUBJ_PRE = frozenset({"twin", "main", "two", "both", "new", "old", "big", "small", "first", "second", "port", "starboard",
                       "diesel", "electric", "single", "giant", "huge", "massive", "tiny"})   # (RI3 R2d-3: words a subject's
#                     noun phrase may open with - "The twin diesels")


def _ex_gap(gap, units=False, to_fig=False, plural=False, carried=False):
    """(RI3 R2d .. R2d-3) the said words BETWEEN an arrow's from-item and its to-item -> its shape or None: "R" - [the from's unit
    words] [which / that / and / then] [an adverb, _EX_ADV] a verb that acts on its to-item (_ACTV; _OUTV toward a figure only),
    its to-item right after it (a lead word at most: "drives the propeller", "makes 800 horsepower"); or a flow (_FLOWV) and what
    it carries (_CARRIED, a lead word with it: "feeds fuel to the engine"), or a verb and its particle (_PARTV: "flows into the
    tank", "connects to the gearbox" - "directly" / "straight" between at most), then to / into / through; a passive only of a
    link, or of a flow when the from-item is what flows (carried: "Fuel is fed to the engine"), then to / into ("is connected
    to" - never "is driven through the gearbox", "is driven by", "The yacht was delivered to the buyer"); a verb with no -s / -ed
    only after a joint or a plural ("The engines drive" - never "the engine control unit"). "C" - the flow-and-carried form
    (the caller refuses a named to-item: "carried fuel to Rotterdam"). "F" - a flow's to / into ("from the tank to the engine":
    its "from" and the verb before it are the caller's). "J" - an "R" after a joint "and" / "then" (the caller checks the from-item
    is its clause's subject). Never another clause ("and the shaft is long"), never a NOT, never a motion or a route ("ran into
    the reef", "went to the bridge"), never a push to a place ("drove her onto the rocks", "pushes the boat to 10 knots"); R2d-4:
    a send / a carry / a delivery only of what it carries ("feeds into" alone stands bare - never "transferred to the new
    owner")"""
    i, n = 0, len(gap)
    if units:
        while i < n and i < 3 and gap[i] in _UNITW:
            i += 1
    rest = lambda j: n - j <= 1 and all(x in _VSFILL for x in gap[j:])   # noqa: E731
    if i < n and gap[i] in ("to", "into"):
        return "F" if rest(i + 1) else None
    joint = i < n and gap[i] in ("which", "that", "and", "then")
    andj = joint and gap[i] in ("and", "then")
    if joint:
        i += 1
        if i < n and gap[i] == "then" and gap[i - 1] == "and":
            i += 1
    if i < n and gap[i] in _EX_ADV:
        i += 1
    if i < n and gap[i] in ("is", "are", "was", "were", "gets", "get", "got", "been", "being"):
        i += 1                                        # (a passive: a link, or a flow of the from-item itself, then to / into -
        if i < n and gap[i] in _EX_ADV:               #  its way kept)
            i += 1
        if not (i < n and (gap[i] in _SYMV or (gap[i] in _FLOWV and carried))):
            return None
        i += 1
        if i < n and gap[i] in ("directly", "straight"):
            i += 1
        return ("J" if andj else "R") if i < n and gap[i] in ("to", "into") and rest(i + 1) else None
    if not (i < n and (gap[i] in _ACTV or gap[i] in _OUTV or gap[i] in _PARTV)) or (i > 0 and gap[i - 1] == "to"):
        return None
    verb = gap[i]
    if not (verb.endswith(("s", "ed")) or verb in _BAREIRR or joint or plural):
        return None                                   # (a bare verb with no subject of its own: "the engine control unit")
    i += 1
    if (verb in _ACTV or (verb in _OUTV and to_fig)) and rest(i):
        return "J" if andj else "R"
    if verb not in _PARTV:
        return None
    j = i
    if verb in _FLOWV:                                # (what it carries: "feeds fuel to", "pumps the water into")
        while j < n and j - i < 2 and (gap[j] in _CARRIED or gap[j] in _VSFILL):
            j += 1
        if j > i and not any(x in _CARRIED for x in gap[i:j]):
            return None
        if j == i and not (verb in ("feed", "feeds", "fed", "pump", "pumps", "pumped") and j < n and gap[j] == "into"):
            return None                               # (R2d-4: never "transferred to the new owner" - only "feeds into")
    if j == i and j < n and gap[j] in ("directly", "straight"):
        j += 1
    if not (j < n and gap[j] in _RELP and rest(j + 1)):
        return None
    return "J" if andj else ("C" if j > i and verb in _FLOWV else "R")


def _explain_said(sc, ws, t0, t1, spans=None):
    """(RI3 R2d .. R2d-3) an explain scene's arrows AS said - each arrow's two items ONE relation, said as a FACT (the timeline's
    model, _fact): its from-item's said run (a node's words as written - a list row's rule; a figure's number as its measure -
    _vs_runs) before its to-item's in ONE sentence, the words between them a relation (_ex_gap: "The engine drives the propeller",
    "the gearbox, which turns the shaft", "The tank feeds fuel to the engine"; "Fuel flows from the tank to the engine" - a flow
    verb before "from", of what it carries, between two nodes that are no names); a node the thing itself (never right after of
    / on / in ...: "the fuel pump on the engine feeds", nor before a noun it is part of or a phrasal verb's particle: "the gearbox
    oil pump", "turned the boat around"); after a joint "and" / "then" the from-item its clause's subject ("The engine starts, and
    then drives" - never "The owner sold the boat and controlled the company") - never two claims side by side ("The engine is big
    and the propeller is small"), never a route, a range or a change ("runs from Norfolk to Miami", "was delivered from Newport to
    Fort Lauderdale", "went from 11.2 million to 8.45 million"), never a passive that turns the arrow or moves a thing to a place
    ("is driven by", "is driven through", "was delivered to the buyer" - honest drops), never a link or a charge said of a person
    or a case ("The owner was connected to the cartel"), never a NOT, a plan, a doubt. spans: {arrow index: [(start, end)]} - the
    words between its two items, so its at_word is one of THOSE -> why it drops, or "" """
    its = sc.get("items") or []
    said_, raw_, end_, send_, wd_, start_ok = _said_tokens(ws, t0, t1, join_dates=True)
    if not said_:
        return "its items are not said in its shot"

    def runs_of(it):
        if it.get("kind") == "figure":
            return _vs_runs(it, said_, raw_, end_, send_, wd_, start_ok)
        r_ = []
        _row_said(str(it.get("text") or ""), ws, t0, t1, runs=r_)
        return r_

    def own_of(it):
        return None if it.get("kind") == "figure" else {_fold(x) for x in _said_norm(it.get("text") or "").split()}

    def named(q):                                     # (R2d-3 / R2d-4: a said word written as a name mid-sentence - a place, a
        while q + 1 < len(raw_) and raw_[q] in _VSFILL:   # person - past a lead word: "the Gulf")
            q += 1
        return str(wd_[q].get("w", "")).strip()[:1].isupper() and not ((q == 0 and start_ok) or (q > 0 and send_[q - 1]))

    def head_of(it):                                  # (R2d-4: an item's head - the last word of its text)
        w_ = _said_norm(str(it.get("text") or "")).split() if it.get("kind") != "figure" else []
        return _fold(w_[-1]) if w_ else ""

    def words_of(it):
        return {_fold(x) for x in _said_norm(str(it.get("text") or "")).split()} if it.get("kind") != "figure" else set()

    def part_of(fs, fe, ts, te, a_, b_, shape):       # (R2d-2: a node that is a part of another thing - its head word elsewhere;
        if a_.get("kind") != "figure" and shape in ("R", "C", "J") and raw_[fe + 1] not in ("which", "that"):   # a relative's is
            b = fs - 1                                #  its own: "fuel to the engine, which drives the shaft")
            while b >= 0 and not end_[b] and raw_[b] in _VSFILL:
                b -= 1
            if b >= 0 and not end_[b] and raw_[b] in _HEADPREP:
                return True
        q = te + 1
        if b_.get("kind") == "figure" or q >= len(raw_) or end_[te] or not raw_[q].isalpha():
            return False
        if raw_[q] in ("up", "around", "about") and (raw_[q + 1:q + 2] == ["to"] and q + 2 < len(raw_) and raw_[q + 2][:1].isdigit()
                                                      or raw_[q + 1:q + 2] != [] and raw_[q + 1][:1].isdigit()):
            return False                              # (R2d-4: "turns the propeller up to 2,000 rpm" - a speed, no particle)
        if raw_[q] in ("to", "toward", "towards") and any(w in _PUSHV for w in raw_[fe + 1:ts]):
            return True                               # (R2d-4: "drove the yacht to the rocks" - a push to a place)
        return raw_[q] in _PHRASAL or (raw_[q] not in _TAILOK and raw_[q] not in _PREPW and raw_[q] not in _STOPW
                                       and not raw_[q].endswith("ly"))

    def subject(fs):                                  # (R2d-3: the from-item opens its clause - its subject)
        c = fs
        while c - 1 >= 0 and not end_[c - 1] and (raw_[c - 1] in _VSFILL or raw_[c - 1] in _SUBJ_PRE):
            c -= 1
        return (c == 0 and start_ok) or (c > 0 and (end_[c - 1] or raw_[c - 1] in ("and", "but", "then", "so", "which", "while",
                                                                                    "when", "once")))
    mine = lambda a, z, w_: {q for q in range(a, z + 1) if w_ is None or said_[q] in w_}   # noqa: E731
    tm_ = lambda q: _f(wd_[q].get("s"))   # noqa: E731
    full, off = _full_tokens(ws, wd_)
    for k, ar in enumerate(its):
        if not isinstance(ar, dict) or ar.get("kind") != "arrow":
            continue
        a_, b_ = its[ar["from"] - 1], its[ar["to"] - 1]      # (check() keeps only arrows between two other items, in their order)
        figs = (a_.get("kind") == "figure") + (b_.get("kind") == "figure")
        people = bool((words_of(a_) | words_of(b_)) & (_PEOPLEW | _EVENTW))   # (R2d-4: or an event, a case, money)
        places = head_of(a_) in _PLACEW or head_of(b_) in _PLACEW
        labs, done = set(), False
        for fs, fe in runs_of(a_):
            for ts, te in runs_of(b_):
                if ts <= fe + 1 or any(send_[q] for q in range(fs, te)) or sum(end_[q] for q in range(fe, ts)) > 1:
                    continue
                plural = a_.get("kind") != "figure" and raw_[fe].endswith("s") and not raw_[fe].endswith(("ss", "'s"))
                gap = [raw_[q] for q in range(fe + 1, ts)]
                shape = _ex_gap(gap, units=a_.get("kind") == "figure", to_fig=b_.get("kind") == "figure", plural=plural,
                                carried=head_of(a_) in _CARRIED)   # (R2d-4: the from-item's head is what flows - never
                #                                                     "The diesel trawler was delivered to the buyer")
                if shape is None:
                    continue
                if shape == "F":                      # ("Fuel flows from the tank to the engine": a "from" right before the
                    p = fs - 1 if fs >= 1 and raw_[fs - 1] == "from" else \
                        fs - 2 if fs >= 2 and raw_[fs - 2] == "from" and raw_[fs - 1] in _VSFILL else None   # from-item, a flow
                    lo_, hi_ = max(0, (p or fs) - 4), min(len(raw_), te + 5)   # verb up to 3 words before it - of what it
                    flow_ = p is not None and any(   # carries for a feed / a pump / a send ... - between two nodes that are
                        p - j >= 0 and raw_[p - j] in _FFLOW and not any(end_[r] for r in range(p - j, p))   # no names, never
                        and not (p - j >= 1 and raw_[p - j - 1] == "to")   # a range word near it, never "from Newport to
                        and (raw_[p - j] in _FLOWN or any(raw_[q] in _CARRIED for q in range(p - j + 1, p))   # Bermuda" with
                             or (p - j - 1 >= 0 and raw_[p - j - 1] in _CARRIED)   # no flow, never an infinitive; R2d-4: what
                             or (p - j - 2 >= 0 and raw_[p - j - 1] in ("is", "are", "was", "were", "gets", "got", "been")   # flows
                                 and raw_[p - j - 2] in _CARRIED))   # its object or its subject's head - never "An air ambulance
                        for j in (1, 2, 3))                       # delivered the patient from the scene to the hospital")
                    if not flow_ or figs or places or named(fs) or named(ts) or any(raw_[q] in _RANGE_ALL for q in range(lo_, hi_)):
                        labs.add("a route or a range, no relation")
                        continue
                if shape == "C" and (named(ts) or places):   # (R2d-3 / R2d-4: a flow's to-item a name or a place - a
                    #                                              destination: "carried fuel to Rotterdam / to the harbor")
                    labs.add("a route or a range, no relation")   # Rotterdam")
                    continue
                if shape == "J" and not subject(fs):  # (R2d-3: "sold the boat and controlled the company" - the owner's)
                    labs.add("a relation of another thing")
                    continue
                if (people and any(w in _SENSEV or w in _SYMV for w in gap)) \
                        or (b_.get("kind") == "figure" and any(w in ("turn", "turns", "turned") for w in gap)):   # (R2d-3 / R2d-4:
                    #                                              "The owner was connected to the cartel", "The crash was connected
                    #                                              to a fuel leak", "The owner turned 60")
                    labs.add("a relation of another thing")
                    continue
                if part_of(fs, fe, ts, te, a_, b_, shape):
                    labs.add("a part of another thing")
                    continue
                lab = _fact(full, off, fs, te, mine(fs, fe, own_of(a_)) | mine(ts, te, own_of(b_)))
                if lab:
                    labs.add(lab)
                    continue
                if spans is not None:
                    spans[k] = [(tm_(fe + 1), tm_(ts - 1))]
                done = True
                break
            if done:
                break
        if not done:
            return (f"item {k + 1}'s arrow is not said as one relation, as a fact (X drives Y, X feeds Y, from X to Y - in one "
                    f"sentence)" + (" - " + ", ".join(sorted(labs)) if labs else ""))
    return ""


def _rows_in_order(sc, ws, on, t1, spans=None):
    """(RI3 R2a) a list's rows in the order they are said: each row's at_word said after the row before's, in the render's own
    window (tplsync.line_times takes each item's first such word after the item before's - a row said earlier would come in out of
    its place); (R2a-3) that word one of the words its row is said with (spans: _row_said's, per item - else the render brings the
    row in on another word: "the" for "then") -> why the scene drops, or "" """
    from studio import tplsync as TS
    ww = sorted(_rwin(ws, on, t1), key=lambda w: _f(w.get("s")))
    win = [TS._norm(w.get("w", "")) for w in ww]
    prev = -1
    for i, it in enumerate(sc.get("items") or []):
        a = TS._norm(it.get("at_word")) if isinstance(it, dict) and isinstance(it.get("at_word"), str) else ""
        hit = next((j for j, w in enumerate(win) if j > prev and a and " " not in a and w.startswith(a)), None)
        if hit is None:
            return (f"item {i + 1}'s at_word is said only before item {i}'s - the "
                    f"{({'timeline': 'events', 'versus': 'sides', 'explain': 'items'}).get(sc.get('beat'), 'rows')} come in the "
                    f"order they are said"
                    if i else f"item {i + 1}'s at_word is not said in its shot")
        sp_ = (spans or {}).get(i)
        if sp_ and not any(s0 - 0.01 <= _f(ww[hit].get("s")) <= s1 + 0.01 for s0, s1 in sp_):
            return f"item {i + 1}'s at_word is not said with its own words - the render would bring it in on another word"
        prev = hit
    return ""


LITE_ALWAYS = False      # (RI3 SC4) the render gate's lever ("fail = lite everywhere"): True - or RONA_REAPER_LITE=1 - freezes every
#                          scene lite whatever the PC; off, _lite() is as before (tools/scenes_gate.py measures)


def _lite():
    """lite: under 12 GB of memory or with no NVIDIA card (render_parts.LOW_RAM_GB, preflight.nvidia_name) - frozen at finish (a cloud
    render of the plan draws what this PC chose); LITE_ALWAYS / RONA_REAPER_LITE=1: always (RI3 SC4, the gate's lever)"""
    if LITE_ALWAYS or os.environ.get("RONA_REAPER_LITE") == "1":
        return True
    try:
        from studio import render_parts as RP, preflight as PF
        return RP._ram() < RP.LOW_RAM_GB or not PF.nvidia_name()
    except Exception:                                    # noqa: BLE001 - (cannot tell: the light one)
        return True


def _fits(sc, dur):
    """a kept scene drawn once on a throwaway page (the interpreter itself, its overlap refusal included) -> why it cannot be drawn,
    or "" - only while the scenes are unlocked (the render's own rule: locked, it draws nothing anyway). The look is the default
    one: the style's own faces may still differ a little - the render's refusal stays the last word"""
    if not unlocked():
        return ""
    import shutil
    import tempfile
    from studio import motion as M
    d = tempfile.mkdtemp(prefix="scene_fit_")
    try:
        c = M.Ctx(os.path.join(d, "w"))
        c._maps_mode = "drawn"                           # (RI3 SC3: a place scene's layout only - never a map decode here)
        c.libs = []                                      # (RI3 R2f-5: it loads Text FX as hf_build's page does - the render's
        #                                                   own draw, its Text FX's runtime tweens counted too)
        reaper_scene(c, 1.0, max(0.5, float(dur)), form=sc.get("form"),
                     **{k: v for k, v in sc.items() if k in ("v", "beat", "title", "items", "at_word")})
        return ""
    except Exception as e:                               # noqa: BLE001 - (a SceneError: why, in its words)
        return f"it does not fit its shot ({str(e)[:120]})"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def finish_pass(slug, shots, words, duration, note=None, lite=None):
    """SC2, on the FINAL shots (after the split, before plan.json is written): each scene checked again (check) and on what its shot
    says (said) - else it drops alone, the shot keeps its footage -, its shot's overlays off (a scene's shot has none), its top-level
    at_word (its first item's: hf_build places it there), its form frozen from the video's seed (form; lite under 12 GB or with no
    NVIDIA) -> the seed for plan.json "scene_seed" ("" when no scene stays)"""
    note = note or (lambda *a: None)
    lite = _lite() if lite is None else lite
    sd, prev, kept = seed(slug), [], 0
    for i, s in enumerate(shots):
        tp = s.get("template")
        if not (isinstance(tp, dict) and tp.get("type") == TYPE):
            continue
        t0 = _f(s.get("start"), 0.0)
        t1 = _f(shots[i + 1].get("start"), t0) if i + 1 < len(shots) else _f(duration, t0) + 0.4
        try:                                             # (RI3 SC2b review: one scene that raises drops alone, never the merge)
            r = check(tp)
            why = "; ".join(r["why"][:2]) if not r["ok"] else said(r["scene"], words, t0, t1)
        except Exception as e:                           # noqa: BLE001
            r, why = {"ok": False}, f"it could not be read ({type(e).__name__})"
        if why:
            s.pop("template", None)
            note("template", f"shot at {t0:.1f} s: its scene dropped - {why}")
            continue
        sc = r["scene"]
        if sc["items"] and sc["items"][0].get("at_word"):   # (always its first item's: a later one left every item
            sc["at_word"] = sc["items"][0]["at_word"]        #  without its time - the render's window starts there)
        sc["form"] = form(sd, s.get("id"), sc, prev[-2:], lite=lite, footage=s.get("kind") in ("video", "image", "screenshot"))
        why = _fits(sc, t1 - t0)                         # (RI3 round 3: drawn once here - one that cannot fit drops at the plan,
        #                                                   its shot's overlays kept: never refused at render with them gone)
        if why and sc["form"].get("tfx"):                                   # (the Text FX release, 2026-11-27, its review: Text
            plain = {k: v for k, v in sc["form"].items() if k != "tfx"}     #  FX never refuses a scene - one its letters' tweens
            line = (dict(sc["form"], tfx="ks34"),) if sc["form"]["tfx"] != "ks34" and "ks34" in (   #  push past MAX_TWEENS
                TFX_LITE if sc["form"].get("profile") == "lite" else TFX_SAFE) else ()   #  takes the line preset - the
            for alt in line + (plain,):                                     #  variety, 2026-11-27 -, else is frozen without
                if not _fits(dict(sc, form=alt), t1 - t0):                  #  its preset)
                    sc["form"], why = alt, ""
                    break
        if why:
            s.pop("template", None)
            note("template", f"shot at {t0:.1f} s: its scene dropped - {why}")
            continue
        prev.append(sc["form"])
        s["template"] = sc
        if s.get("overlays"):
            s["overlays"] = []
            note("overlay", f"shot at {t0:.1f} s: its overlays dropped - a scene's shot has none")
        kept += 1
    return sd if kept else ""


# ================================================================================================ the local ledger (M1a)
LEDGER = os.path.join(ROOT, "library", "scenemem", "ledger.jsonl")   # (M1a's v1 file: RI3 M1 migrates it into studio/scenemem.py)
DRAWN = "scenes_drawn.json"            # a project's note of what its render really drew (hf_build: per shot id, shapes only)
LEDGER_MIN_S = 120.0                   # a video under 2 minutes - a sample - never goes in


def nonce():
    """a scenes plan's own id (plan.json "plan_nonce"): a re-plan of the same video is another plan, never its 'removed' scenes
    (the RI3 feasibility critic, 2.4). Random - nothing about the video in it"""
    import secrets
    return secrets.token_hex(8)


def shape(sc, fm):
    """a drawn scene's SHAPE: beat | its items' kinds | layout | entrance | camera | backdrop - enums only, never a word, a number
    or a name (anything else: "?")"""
    sc = sc if isinstance(sc, dict) else {}
    fm = fm if isinstance(fm, dict) else {}
    items = sc.get("items") if isinstance(sc.get("items"), list) else []
    els = "+".join(it.get("kind") if isinstance(it, dict) and it.get("kind") in _SHAPE_KINDS else "?" for it in items) or "?"
    beat = sc.get("beat") if sc.get("beat") in _SHAPE_BEATS else "?"
    one = lambda k: fm.get(k) if fm.get(k) in _shape_enum(k) and not (fm.get(k) == "map" and beat != "place") else "?"   # noqa: E731
    return "|".join([beat, els] + [one(k) for k in ("layout", "entrance", "camera", "backdrop")])


_SHAPE_BEATS = tuple(BEATS) + ("place", "list", "timeline", "versus", "explain")   # (RI3 SC3: the place beat, its kinds, its map -
_SHAPE_KINDS = (tuple(ITEMS) + tuple(PLACE_ITEMS) + tuple(LIST_ITEMS) + tuple(TIMELINE_ITEMS) + tuple(VERSUS_ITEMS)
                + tuple(EXPLAIN_ITEMS))   # enums still; R2a: the list beat and its row; R2b: the timeline and its event; R2c:
#                                           versus, from, to; R2d: explain, node, figure, arrow)


def _shape_enum(k):
    return FORMS[k] + (("map",) if k == "backdrop" else ())


def line_kind(words, t0, t1, lang=None):
    """what linekinds reads in a shot's own words (never the planner's tag) -> "numbers", "numbers+quotes" ... or "plain" """
    text = " ".join(str(w.get("w", "")) for w in words or [] if isinstance(w, dict) and t0 - 0.05 <= _f(w.get("s")) < t1)
    try:
        from studio import linekinds as LK
        k = sorted(str(x) for x in LK.kinds(text, lang) if x in LK.KINDS)
    except Exception:                                    # noqa: BLE001
        k = []
    return "+".join(k) or "plain"


def _shape_ok(v):
    """a shape exactly as shape() writes it - 6 parts, each from its own list or "?" (the ledger's last gate: M1b reads it - never
    a free word, RI3 M1a review)"""
    p = v.split("|") if isinstance(v, str) else []
    one = lambda x, opts: x == "?" or x in opts
    return (len(p) == 6 and one(p[0], _SHAPE_BEATS) and all(one(k, _SHAPE_KINDS) for k in p[1].split("+"))
            and all(one(x, _shape_enum(f)) for x, f in zip(p[2:], ("layout", "entrance", "camera", "backdrop")))
            and (p[5] != "map" or p[0] == "place"))


def _kind_ok(v):
    """a line kind exactly as line_kind() writes it: linekinds' own kinds joined by "+", or "plain" """
    from studio import linekinds as LK
    return isinstance(v, str) and (v == "plain" or all(k in LK.KINDS for k in v.split("+")))


def drawn_write(root, ids, drawn, plan_nonce):
    """hf_build, after each page: what it really drew -> <the main project>/scenes_drawn.json {"v", "nonce", "shots": {id:
    {"shape", "kind"}}} - a render part's shots replaced by id under a lock (the parts build apart), another plan's nonce starts it
    over. Nothing written when nothing was drawn and no note exists (scenes off: no file); nothing at all when the scene memory is
    off (RI3 M1: studio/scenemem.py - this note is the memory's only input)"""
    from studio import jsonio, scenemem as SM
    if not SM.on():
        return
    main = re.sub(r"_p\d+$", "", os.path.normpath(root))
    p = os.path.join(main, DRAWN)
    if not drawn and not os.path.exists(p):
        return
    with jsonio.locked(p):
        d = jsonio.read_json(p, {}, strict=True) if os.path.exists(p) else {}
        if not isinstance(d, dict) or d.get("nonce") != (plan_nonce or "") or not isinstance(d.get("shots"), dict):
            d = {"v": 1, "nonce": plan_nonce or "", "shots": {}}
        for i in ids:
            d["shots"].pop(str(i), None)
        for r in drawn:
            if _shape_ok(r.get("shape")) and _kind_ok(r.get("kind")):
                d["shots"][str(r["id"])] = {"shape": r["shape"], "kind": r["kind"]}
        jsonio.write_json(p, d)


def ledger_done(slug, j, root=None):
    """app.status done (RI phase 3 M1a; RI3 M1: studio/scenemem.py): the scenes this delivered video really drew, in this PC's scene
    memory - its first done the BASELINE, a later done what each of those shots shows now - shapes + line kinds only, never a word,
    number, name, place or slug; nothing at all while the memory is off. Never: an Autopilot video, a run the app started
    (RONA_APP_RUNS_PIPELINE), a sample under 2 minutes, a video sent to an editor (Fast export / CapCut: what was delivered there is
    not what was drawn), another plan's note -> why it was left out, or "" when written"""
    from studio import jsonio, scenemem as SM
    if not SM.on():
        return "memory off"
    root = root or os.path.join(ROOT, "projects", slug)
    d = jsonio.read_json(os.path.join(root, DRAWN), {}) or {}
    d = d if isinstance(d, dict) else {}
    if (j.get("options") or {}).get("autopilot"):
        return "an Autopilot video"
    if os.environ.get("RONA_APP_RUNS_PIPELINE") == "1":   # (only "1" means it - jobs.py, CLAUDE.md)
        return "a run the app started"
    vid = str(j.get("video") or "").replace("\\", "/")
    if not re.fullmatch(r"(?:.*/)?out/" + re.escape(slug) + r"(?:_[a-z0-9]{1,8})?\.mp4", vid):   # (the delivered FILE decides:
        return "delivered from another file (an editor's export)"   # the studio's own render is out/<slug>[_sd].mp4)
    plan = jsonio.read_json(os.path.join(root, "plan.json"), {}) or {}
    plan = plan if isinstance(plan, dict) else {}
    nc = plan.get("plan_nonce")
    if not (isinstance(nc, str) and re.fullmatch(r"[0-9a-f]{16}", nc)) or (d and d.get("nonce") != nc):
        return "drawn from another plan"
    wd = jsonio.read_json(os.path.join(root, "words.json"), {}) or {}
    if _f(wd.get("duration") if isinstance(wd, dict) else None, 0.0) < LEDGER_MIN_S:
        return "a sample under 2 minutes"
    return SM.record(plan, d, nc, topic=lambda: SM.topic_for(slug, j))   # (RI3 M1-2a: the niche the member named, as one topic -
    #                                                                          read at the video's first done only; never its words)


# ================================================================================================ the seek QA (never per video)
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"     # (the very build every HyperFrames page loads: hf_build)
QA_DIR = os.path.join(ROOT, "library", "scenes", "qa")
QA_FIX = {
    "stats": {"v": 1, "beat": "number", "title": "THE PRICE DROP", "items": [
        {"kind": "stat", "value": "11.2", "prefix": "$", "suffix": "M", "label": "FIRST ASKING PRICE", "at_word": "11.2"},
        {"kind": "stat", "value": "8.45", "prefix": "$", "suffix": "M", "label": "SOLD FOR", "at_word": "8.45"}]},
    "stat": {"v": 1, "beat": "number", "items": [{"kind": "stat", "value": "45,000", "suffix": " TONS", "label": "OF STEEL",
                                                  "at_word": "45,000"}]},
    "mixed": {"v": 1, "beat": "number", "items": [{"kind": "gauge", "value": 87, "text": "87%", "label": "FULL", "at_word": "87"},
                                                  {"kind": "chart", "type": "line", "values": [3, 5, 2.5, 6], "labels": ["A", "B", "C", "D"],
                                                   "at_word": "x"}]},
    "bars": {"v": 1, "beat": "number", "title": "THREE MOLDS", "items": [
        {"kind": "chart", "type": "bar", "values": [41, 51, 63], "labels": ["N41", "N51", "N63"], "at_word": "three"}]},
    "longs": {"v": 1, "beat": "number", "items": [    # (RI3 SC1b: three long numbers side by side - each sized to its room)
        {"kind": "stat", "value": "100,000,000", "prefix": "$", "label": "THE FIRST OFFER", "at_word": "hundred"},
        {"kind": "stat", "value": "250,000,000", "prefix": "$", "label": "THE SECOND OFFER", "at_word": "two"},
        {"kind": "stat", "value": "410,000,000", "prefix": "$", "label": "WHAT IT SOLD FOR", "at_word": "four"}]},
    "quote": {"v": 1, "beat": "quote", "items": [{"kind": "quote", "text": "We were never going to make it to shore - not that night, "
                                                  "not with that sea running", "by": "the captain", "at_word": "never"}]},
}


QA_PLACE = {        # (RI3 SC4) place scenes for the seek QA - drawn from a stand-in map (qa_build: no decode) on the real projection
    "place": {"v": 1, "beat": "place", "items": [{"kind": "pin", "label": "Texas", "at_word": "Texas"},
                                                 {"kind": "country", "label": "United States", "at_word": "Texas"},
                                                 {"kind": "country", "label": "Bahamas", "at_word": "Bahamas"}]},
    "place1": {"v": 1, "beat": "place", "items": [{"kind": "country", "label": "France", "at_word": "France"}]},
}
QA_LIST = {          # (RI3 R2a) list scenes for the seek QA: one row; three under a title; six of the longest rows (28 characters,
    #                  a number, an accent, a possessive) under a long title
    "list1": {"v": 1, "beat": "list", "items": [{"kind": "row", "text": "THE BILGE PUMP", "at_word": "bilge"}]},
    "list3": {"v": 1, "beat": "list", "title": "WHAT FAILED", "items": [
        {"kind": "row", "text": "THE BILGE PUMP", "at_word": "bilge"}, {"kind": "row", "text": "THE RADIO", "at_word": "radio"},
        {"kind": "row", "text": "THE ENGINE", "at_word": "engine"}]},
    "list6": {"v": 1, "beat": "list", "title": "WHY HER OWNERS WALKED AWAY FROM MILLIONS", "items": [
        {"kind": "row", "text": "A CRACKED FUEL LINE AT DAWN", "at_word": "cracked"},
        {"kind": "row", "text": "TWO BILGE PUMPS THAT FAILED", "at_word": "pumps"},
        {"kind": "row", "text": "THE RADIO WENT SILENT AT SEA", "at_word": "radio"},
        {"kind": "row", "text": "NO FLARES ON BOARD THAT DAY", "at_word": "flares"},
        {"kind": "row", "text": "MONTR\u00c9AL'S HARBOUR PILOT", "at_word": "pilot"},
        {"kind": "row", "text": "3 CREW IN A 40 KNOT GALE", "at_word": "crew"}]},
}
QA_LIST_TIMING = (("list3", 0.0, 2.6, [1.1, 1.6, 2.1]),   # (RI3 R2a) a part's first shot, short: its later rows clamped to its end
                  ("list6", 1.0, 6.0, None))             # no word times: the rows at the scene's own pace
QA_TIMELINE = {      # (RI3 R2b) timeline scenes for the seek QA: two events; four (a month and day, a decade, one with no caption)
    #                  under a title; six of the longest captions under the longest title
    "tl2": {"v": 1, "beat": "timeline", "items": [{"kind": "event", "date": "1984", "text": "BUILT IN TAIWAN", "at_word": "1984"},
                                                  {"kind": "event", "date": "2008", "text": "LOST OFF FLORIDA", "at_word": "2008"}]},
    "tl4": {"v": 1, "beat": "timeline", "title": "HER LIFE AT SEA", "items": [
        {"kind": "event", "date": "MARCH 5, 1984", "text": "BUILT IN TAIWAN", "at_word": "1984"},
        {"kind": "event", "date": "1999", "at_word": "1999"},
        {"kind": "event", "date": "THE 2000S", "text": "SOLD THREE TIMES", "at_word": "sold"},
        {"kind": "event", "date": "2008", "text": "LOST OFF FLORIDA", "at_word": "2008"}]},
    "tl6": {"v": 1, "beat": "timeline", "title": "WHY HER OWNERS WALKED AWAY FROM MILLIONS", "items": [
        {"kind": "event", "date": "1971", "text": "A CRACKED FUEL LINE AT DAWN", "at_word": "1971"},
        {"kind": "event", "date": "1984", "text": "TWO BILGE PUMPS THAT FAILED", "at_word": "1984"},
        {"kind": "event", "date": "1990", "text": "THE RADIO WENT SILENT AT SEA", "at_word": "1990"},
        {"kind": "event", "date": "2001", "text": "MONTR\u00c9AL'S HARBOUR PILOT", "at_word": "2001"},
        {"kind": "event", "date": "2015", "text": "3 CREW IN A 40 KNOT GALE", "at_word": "2015"},
        {"kind": "event", "date": "2024", "text": "NO FLARES ON BOARD THAT DAY", "at_word": "2024"}]},
}
QA_TIMELINE_TIMING = (("tl4", 0.0, 3.0, [1.0, 1.6, 2.2, 2.8]),   # (RI3 R2b) a part's first shot, short: its later events clamped
                      ("tl6", 1.0, 6.0, None))                   # no word times: the events at the scene's own pace
QA_VERSUS = {        # (RI3 R2c) versus scenes for the seek QA: two prices; two words; the widest number against a word under the
    #                  longest title
    "vs_num": {"v": 1, "beat": "versus", "title": "THE PRICE DROP", "items": [
        {"kind": "from", "value": "11.2", "prefix": "$", "suffix": "M", "label": "FIRST ASKING PRICE", "at_word": "11.2"},
        {"kind": "to", "value": "8.45", "prefix": "$", "suffix": "M", "label": "SOLD FOR", "at_word": "8.45"}]},
    "vs_text": {"v": 1, "beat": "versus", "items": [
        {"kind": "from", "text": "DIESEL", "label": "BEFORE THE REFIT", "at_word": "diesel"},
        {"kind": "to", "text": "ELECTRIC", "label": "AFTER IT", "at_word": "electric"}]},
    "vs_long": {"v": 1, "beat": "versus", "title": "WHY HER OWNERS WALKED AWAY FROM MILLIONS", "items": [
        {"kind": "from", "value": "410,000,000", "prefix": "$", "label": "WHAT THE FIRST OWNER PAID", "at_word": "four"},
        {"kind": "to", "text": "NOTHING", "label": "WHAT THE LAST ONE GOT BACK", "at_word": "nothing"}]},
}
QA_VERSUS_TIMING = (("vs_num", 0.0, 2.8, [1.0, 1.9]),   # (RI3 R2c) a part's first shot, short: its "to" clamped to its end
                    ("vs_text", 1.0, 6.0, None))       # no word times: its own pace
QA_EXPLAIN = {       # (RI3 R2d) explain scenes for the seek QA: a chain of three with two arrows across; a figure and two nodes
    #                  under the longest title; six items - a chain of three across the top, a figure under it; (R2d-3) a hub
    #                  with two arrows across the diagonals (the arrow turned)
    "ex_chain": {"v": 1, "beat": "explain", "title": "HOW SHE MOVES", "items": [
        {"kind": "node", "text": "ENGINE", "x": 0.15, "y": 0.5, "at_word": "engine"},
        {"kind": "arrow", "from": 1, "to": 3, "at_word": "drives"},
        {"kind": "node", "text": "GEARBOX", "x": 0.5, "y": 0.5, "at_word": "gearbox"},
        {"kind": "arrow", "from": 3, "to": 5, "at_word": "turns"},
        {"kind": "node", "text": "PROPELLER", "x": 0.85, "y": 0.5, "at_word": "propeller"}]},
    "ex_fig": {"v": 1, "beat": "explain", "title": "WHY HER OWNERS WALKED AWAY FROM MILLIONS", "items": [
        {"kind": "node", "text": "TWIN DIESEL GENERATORS", "x": 0.2, "y": 0.3, "at_word": "generators"},
        {"kind": "arrow", "from": 1, "to": 3, "at_word": "charge"},
        {"kind": "node", "text": "THE LITHIUM BATTERY BANK", "x": 0.75, "y": 0.3, "at_word": "battery"},
        {"kind": "figure", "value": "1,200", "suffix": " KWH", "label": "STORED ON BOARD", "x": 0.5, "y": 0.78,
         "at_word": "1,200"}]},
    "ex_six": {"v": 1, "beat": "explain", "items": [
        {"kind": "node", "text": "FUEL TANK", "x": 0.15, "y": 0.2, "at_word": "tank"},
        {"kind": "arrow", "from": 1, "to": 3, "at_word": "to"},
        {"kind": "node", "text": "ENGINE", "x": 0.5, "y": 0.2, "at_word": "engine"},
        {"kind": "arrow", "from": 3, "to": 5, "at_word": "drives"},
        {"kind": "node", "text": "SHAFT", "x": 0.85, "y": 0.2, "at_word": "shaft"},
        {"kind": "figure", "value": "800", "suffix": " HP", "label": "AT FULL POWER", "x": 0.5, "y": 0.8, "at_word": "800"}]},
    "ex_diag": {"v": 1, "beat": "explain", "title": "WHERE HER POWER GOES", "items": [
        {"kind": "node", "text": "ENGINE", "x": 0.25, "y": 0.5, "at_word": "engine"},
        {"kind": "arrow", "from": 1, "to": 3, "at_word": "drives"},
        {"kind": "node", "text": "HYDRAULIC PUMP", "x": 0.75, "y": 0.22, "at_word": "pump"},
        {"kind": "arrow", "from": 1, "to": 5, "at_word": "turns"},
        {"kind": "node", "text": "ALTERNATOR", "x": 0.75, "y": 0.78, "at_word": "alternator"}]},
}
QA_EXPLAIN_TIMING = (("ex_chain", 0.0, 3.0, [0.6, 1.0, 1.4, 1.8, 2.2]),   # (RI3 R2d) a part's first shot, short: its later items
                     ("ex_fig", 1.0, 6.0, None))                         # clamped; no word times: its own pace
QA_TFX = {           # (RI3 R2g-3) Text FX scenes for the seek QA (qa_tfx_cases): the longest title (40 characters, 2 lines) over
    #                  one stat; a short title over 2 rows, one the widest (an accent, a possessive); a short title over 2 dates -
    #                  13 letters in all: even a preset of 3 tweens a letter draws its 3 units (39 of TFX_TWEENS)
    "tfx_title": {"v": 1, "beat": "number", "title": "WHY HER OWNERS WALKED AWAY FROM MILLIONS", "items": [
        {"kind": "stat", "value": "410,000,000", "prefix": "$", "label": "WHAT IT SOLD FOR", "at_word": "four"}]},
    "tfx_rows": {"v": 1, "beat": "list", "title": "ON BOARD", "items": [
        {"kind": "row", "text": "MONTRÉAL'S HARBOUR PILOT", "at_word": "pilot"},
        {"kind": "row", "text": "THE MATE", "at_word": "mate"}]},
    "tfx_dates": {"v": 1, "beat": "timeline", "title": "AT SEA", "items": [
        {"kind": "event", "date": "1984", "text": "BUILT IN TAIWAN", "at_word": "1984"},
        {"kind": "event", "date": "2008", "text": "LOST OFF FLORIDA", "at_word": "2008"}]},
}
QA_TIMING = (("stat", 0.0, 2.5, [1.6]),          # (RI3 SC4) a part's first shot, short, its word late (clamped to the shot)
             ("stats", 1.0, 3.5, [2.4, 2.7]),    # a short shot, two words close to its end
             ("quote", 1.0, 6.0, None))          # no word times: the scene's own pace
QA_REST = 0.45      # (RI3 SC4) the at-rest look, 0.45 s before the cut - every entrance is done 0.4 s before it (reaper_scene)
QA_HOOK = ("stats", 1.0, 6.0, [1.4, 2.6])   # (RI3 R2f-6) the font hook page's scene (_qa_hook): QA_FIX's titled number scene


def qa_place_cases():
    """(RI3 SC4) the place cases: a place scene's form is fixed (the map, centre, a held camera) - each entrance x profile"""
    return [(f, {"layout": "centre", "entrance": e, "camera": "still", "backdrop": "map", "dim": 0.45, "profile": p})
            for f in QA_PLACE for e in ("rise", "wipe", "pop") for p in ("lite", "full")]


def qa_list_cases():
    """(RI3 R2a) the list cases: each fixture on each of its 3 layouts and with each entrance; every camera, backdrop and profile at
    least once (lite always holds its camera)"""
    rows = (("list1", "centre", "rise", "still", "footage", "lite"), ("list1", "left_third", "wipe", "push", "stage", "full"),
            ("list1", "right_third", "pop", "still", "plain", "lite"), ("list3", "centre", "wipe", "pan", "plain", "full"),
            ("list3", "left_third", "pop", "still", "footage", "lite"), ("list3", "right_third", "rise", "tilt", "stage", "full"),
            ("list6", "centre", "pop", "push", "stage", "full"), ("list6", "left_third", "rise", "still", "plain", "lite"),
            ("list6", "right_third", "wipe", "pan", "footage", "full"), ("list6", "centre", "wipe", "still", "footage", "lite"),
            ("list3", "centre", "rise", "still", "stage", "lite"), ("list6", "left_third", "pop", "tilt", "footage", "full"))
    return [(f, {"layout": l, "entrance": e, "camera": c, "backdrop": b, "dim": 0.45, "profile": p}) for f, l, e, c, b, p in rows]


def qa_timeline_cases():
    """(RI3 R2b) the timeline cases (its axis across the middle): each fixture with each entrance; every camera, backdrop and profile
    at least once (lite always holds its camera)"""
    rows = (("tl2", "rise", "still", "footage", "lite"), ("tl2", "wipe", "push", "stage", "full"), ("tl2", "pop", "tilt", "plain", "full"),
            ("tl4", "wipe", "still", "plain", "lite"), ("tl4", "pop", "pan", "footage", "full"), ("tl4", "rise", "push", "stage", "full"),
            ("tl6", "pop", "still", "stage", "lite"), ("tl6", "rise", "pan", "plain", "full"), ("tl6", "wipe", "tilt", "footage", "full"))
    return [(f, {"layout": "centre", "entrance": e, "camera": c, "backdrop": b, "dim": 0.45, "profile": p}) for f, e, c, b, p in rows]


def qa_versus_cases():
    """(RI3 R2c) the versus cases (side by side): each fixture with each entrance; every camera, backdrop and profile at least once
    (lite always holds its camera)"""
    rows = (("vs_num", "rise", "still", "footage", "lite"), ("vs_num", "wipe", "push", "stage", "full"), ("vs_num", "pop", "tilt", "plain", "full"),
            ("vs_text", "wipe", "still", "plain", "lite"), ("vs_text", "pop", "pan", "footage", "full"), ("vs_text", "rise", "push", "stage", "full"),
            ("vs_long", "pop", "still", "stage", "lite"), ("vs_long", "rise", "pan", "plain", "full"), ("vs_long", "wipe", "tilt", "footage", "full"))
    return [(f, {"layout": "split", "entrance": e, "camera": c, "backdrop": b, "dim": 0.45, "profile": p}) for f, e, c, b, p in rows]


def qa_explain_cases():
    """(RI3 R2d) the explain cases (items at their places, arrows between): each fixture with each entrance; every camera, backdrop
    and profile at least once (lite always holds its camera)"""
    rows = (("ex_chain", "rise", "still", "footage", "lite"), ("ex_chain", "wipe", "push", "stage", "full"),
            ("ex_chain", "pop", "tilt", "plain", "full"), ("ex_fig", "wipe", "still", "plain", "lite"),
            ("ex_fig", "pop", "pan", "footage", "full"), ("ex_fig", "rise", "push", "stage", "full"),
            ("ex_six", "pop", "still", "stage", "lite"), ("ex_six", "rise", "pan", "plain", "full"),
            ("ex_six", "wipe", "tilt", "footage", "full"), ("ex_diag", "rise", "push", "footage", "full"),
            ("ex_diag", "wipe", "pan", "stage", "full"), ("ex_diag", "pop", "still", "plain", "lite"))
    return [(f, {"layout": "centre", "entrance": e, "camera": c, "backdrop": b, "dim": 0.45, "profile": p}) for f, e, c, b, p in rows]


def qa_tfx_cases(full=False):
    """(RI3 R2g-3) the Text FX cases - out of qa_cases (its set is pinned): each lite candidate (TFX_CANDIDATES) at lite on still
    and at full on still, push and pan, each full one at full on still, push and pan - the pairs that prove a preset (R2g-4: a lite
    one by lite / still, a full one by full / still, push and pan) -, on the QA_TFX fixtures it draws (_qa_tfx_want) in turn, its
    layout, entrance and backdrop in turn too (40 cases); --full: every candidate x fixture it draws x its pairs -> [(fixture,
    form)], the form's "tfx" its preset (a candidate that draws no fixture: no case - its pairs stay unproven)"""
    lays = {"number": ("centre", "left_third", "right_third", "band"), "list": LIST_LAYOUTS, "timeline": ("centre",)}
    out = []
    for kind in ("lite", "full"):
        pairs = ((("lite", "still"),) if kind == "lite" else ()) + (("full", "still"), ("full", "push"), ("full", "pan"))
        for j, pid in enumerate(TFX_CANDIDATES[kind]):
            fits = [f for f in QA_TFX if _qa_tfx_want(pid, QA_TFX[f])]
            for k, (prof, cam) in enumerate(pairs if fits else ()):
                for f in (fits if full else [fits[(j + k) % len(fits)]]):
                    n, ls = len(out), lays[QA_TFX[f]["beat"]]
                    out.append((f, {"layout": ls[n % len(ls)], "entrance": ("rise", "wipe", "pop")[n // 2 % 3], "camera": cam,
                                    "backdrop": ("footage", "stage", "plain")[n // 3 % 3], "dim": 0.45, "profile": prof,
                                    "tfx": pid}))
    return out


def _qa_tfx_want(pid, sc):
    """(RI3 R2g-3) the Text FX units QA fixture sc shows with preset pid, by _tfx_plan's own rules - every text _tfx_text_ok, the
    title's unit and the items' TFX_UNITS at most, TFX_TWEENS at TFX_COST (_tfx_cost); the fixtures' word times leave each IN its
    room - decided only where no line break can change it (a title or a row may take 2 lines, a date 1): ["xt", "x0", ...] its
    title and all its rows / dates (their units' ids after the scene's eid), ["xt"] its title alone (the items over the budget
    even on one line each), else None - a pair that would show nothing, or whose units the line breaks decide, is never run"""
    t, l = sc.get("title") or "", (TFX_COST.get(pid) or (0, 0, 0, 0))[2]   # (l: a line's tweens - a 2-line text's more)
    its = [(i["text"], l) if i["kind"] == "row" else (i["date"], 0) for i in sc.get("items") or []
           if i.get("kind") in ("row", "event")]
    if not _tfx_text_ok(t) or _tfx_cost(pid, [t]) + l > TFX_TWEENS:
        return None
    lo = _tfx_cost(pid, [t]) + sum(_tfx_cost(pid, [s]) for s, _x in its)
    hi = lo + l + sum(x for _s, x in its)
    fine = all(_tfx_text_ok(s) for s, _x in its)
    if its and fine and 1 + len(its) <= TFX_UNITS and hi <= TFX_TWEENS:
        return ["xt"] + [f"x{k}" for k in range(len(its))]
    if not its or not fine or 1 + len(its) > TFX_UNITS or lo > TFX_TWEENS:
        return ["xt"]
    return None


def _qa_tfx_draw(ctx, t0, dur, /, **kw):
    """(RI3 R2g-3) reaper_scene for one Text FX case of qa_build: Text FX on and every candidate allowed - TFX_ON, TFX_LITE the
    lite candidates, TFX_SAFE all of them - in this call only (the switch and the tuples as found after it, whatever happens)"""
    global TFX_ON, TFX_SAFE, TFX_LITE
    was = (TFX_ON, TFX_SAFE, TFX_LITE)
    try:
        TFX_ON, TFX_LITE, TFX_SAFE = True, TFX_CANDIDATES["lite"], TFX_CANDIDATES["lite"] + TFX_CANDIDATES["full"]
        return reaper_scene(ctx, t0, dur, **kw)
    finally:
        TFX_ON, TFX_SAFE, TFX_LITE = was


def _qa_maps(G, d):
    """(RI3 SC4) a stand-in map for each QA place fixture, in a QA-only cache d: a 32 x 18 picture and lit layer (no decode, no real
    map) with the REAL projection's meta - the pins and names land where a render puts them"""
    from PIL import Image
    os.makedirs(d, exist_ok=True)
    for sc in QA_PLACE.values():
        a = G.place_args([G.resolve_country(i["label"]) for i in sc["items"] if i["kind"] == "country"])
        p = os.path.join(d, f"{a['key']}_{G._sig(a['names'], a['center'], a['span'], a['tint'], a['dim'], a['w'], a['h'], a['others'])}_")
        Image.new("RGB", (32, 18), (9, 14, 32)).save(p + "base.jpg")
        lit = Image.new("RGBA", (32, 18), (0, 0, 0, 0))
        lit.paste((60, 160, 90, 255), (10, 6, 22, 12))
        lit.save(p + "lit.png")
        with open(p + "meta.json", "w", encoding="utf-8") as fh:
            json.dump(dict(G.meta_for(a["center"], a["span"]), names=a["names"], center=a["center"], span=a["span"]), fh)


def qa_cases(full=False):
    """the QA's (fixture, form) cases: --full every fixture x layout x entrance x camera x backdrop x profile; else a pairwise set -
    every value of each choice beside every value of every other at least once (a greedy covering array, ~30)"""
    import itertools
    names = list(QA_FIX)
    axes = [names, list(FORMS["layout"]), list(FORMS["entrance"]), list(FORMS["camera"]), list(FORMS["backdrop"]), list(FORMS["profile"])]
    combos = [c for c in itertools.product(*axes) if not (c[5] == "lite" and c[3] != "still")]   # (lite holds its camera:
    if not full:                                                                                   #  never counted as moving)
        need = {(a, c[a], b, c[b]) for c in combos for a, b in itertools.combinations(range(len(axes)), 2)}
        pick = []
        while need:
            best = max(combos, key=lambda c: sum((a, c[a], b, c[b]) in need for a, b in itertools.combinations(range(len(axes)), 2)))
            pick.append(best)
            need -= {(a, best[a], b, best[b]) for a, b in itertools.combinations(range(len(axes)), 2)}
        combos = pick
    return [(f, {"layout": l, "entrance": e, "camera": c, "backdrop": b, "dim": 0.45, "profile": p}) for f, l, e, c, b, p in combos]


def _qa_hook(d, fm, refused, log=print):
    """(RI3 R2f-6) the font hook page's one scene: QA_HOOK drawn with the Text FX form fm on a page that loads the library
    (ctx.libs, as hf_build's own) -> {"html", "js", "t0", "dur", "rest", "at" (the middle of its title's IN), "libs", "units"};
    None when textfx has no ks34 here (no hook page - said) or the scene is refused / its title drew no Text FX (a refused line:
    no pass)"""
    from studio import motion as M, textfx as TF, hf_build as HB
    if "ks34" not in TF.PRESETS:
        log("[scenes] qa: no Text FX preset ks34 here - the font hook page is left out")
        return None
    global TFX_LITE, TFX_SAFE
    fx, t0, dur, tms = QA_HOOK
    c = M.Ctx(os.path.join(d, "w", "hook"))
    c.libs = []                                          # (a page that loads Text FX - hf_build's own Ctx has the list)
    was = (TFX_LITE, TFX_SAFE)                           # (R2f-6 review: ks34 allowed for this one draw, whatever the
    try:                                                 #  shipped tuples hold - the hook page proves the page's hook,
        TFX_LITE = tuple(dict.fromkeys(TFX_LITE + ("ks34",)))   # not a preset; the tuples as found after it)
        TFX_SAFE = tuple(dict.fromkeys(TFX_SAFE + ("ks34",)))
        reaper_scene(c, t0, dur, form=dict(fm), times=list(tms), **QA_FIX[fx])
    except SceneError as e:
        refused.append(f"hook:{fx}: refused - {e}")
        return None
    finally:
        TFX_LITE, TFX_SAFE = was
    units, ids = getattr(c, "_tfx_drawn", None) or [], HB._lib_ids(c)
    if len(units) != 1 or ids != ["ks34"]:
        refused.append(f"hook:{fx}: its title drew {len(units)} Text FX units ({ids}) - one of ks34 wanted: no font hook page")
        return None
    u = units[0]
    return {"html": "".join(c.els), "js": "".join(c.js), "t0": t0, "dur": dur, "rest": round(t0 + dur - QA_REST, 3),
            "at": round((float(u["t"]) + float(u["end"])) / 2, 3), "libs": ids, "units": [u["id"]]}


def _qa_hook_page(hk, fcss, src):
    """(RI3 R2f-6) the font hook page: hf_build's own skeleton around its one scene - its root (data-composition-id main), the
    faces with every font URL '?hook' (never cached: scenes_qa.js holds them 1.5 s, then not at all), the presets' CSS and their
    <script data-lib> (hf_build's _lib_css / _lib_script) right before the bare script that registers its timeline at once"""
    from studio import hf_build as HB

    def late(s):
        return re.sub(r"url\('(fonts/[\w .\-]+)'\)", r"url('\1?hook')", s)
    head = (f'<script src="{src}"></script>\n<style>{late(fcss)}*{{margin:0;padding:0;box-sizing:border-box}}'
            f'html,body{{width:1920px;height:1080px;overflow:hidden;background:#000}}.clip{{position:absolute}}'
            f'.tpl{{position:absolute;inset:0}}{HB._lib_css(hk["libs"])}</style></head>')
    root = (f'<div id="root" data-composition-id="main" data-start="0" data-duration="{hk["t0"] + hk["dur"] + 0.4:.3f}" '
            f'data-width="1920" data-height="1080">')
    return "\n".join(['<!doctype html>',
                      '<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1920, height=1080" />',
                      head, '<body>', root, late(hk["html"]), '</div>', HB._lib_script(hk["libs"]) + '<script>',
                      'window.__timelines = window.__timelines || {};', 'const tl = gsap.timeline({ paused: true });', hk["js"],
                      'window.__timelines["main"] = tl;', '</script>', '</body></html>'])


def _qa_hook_probs(hk):
    """(RI3 R2f-6) qa()'s problem lines for the font hook page's result (scenes_qa.js: results.hook) - none when its timeline
    waited for its fonts (held 1.5 s: not registered at 300 ms), registered with them late and at once, its title's letters
    moved in their IN (the queued preset call ran) and stood the same at rest both ways"""
    if not isinstance(hk, dict) or not (hk.get("error") or all(k in hk for k in ("early_a", "reg_a", "reg_b", "same"))):
        return ["hook: the font hook page gave no result"]
    if hk.get("error"):
        return [f"hook: the font hook page could not be checked - {str(hk['error'])[:160]}"]
    out = []
    if hk["early_a"] is not False:
        out.append("hook: its timeline registered before its fonts loaded (held 1.5 s, it was there at 300 ms) - a preset "
                   "would measure the stand-in font")
    if hk["reg_a"] is not True or hk["reg_b"] is not True:
        out.append(f"hook: its timeline never registered in 30 s (fonts held: {hk['reg_a']}, at once: {hk['reg_b']}) - a render "
                   "would wait for it in vain")
    else:
        if hk.get("moved") is not True:
            out.append("hook: its title's letters never moved in their IN - the queued preset call did not run on the registered "
                       "timeline")
        if hk["same"] is not True:
            out.append(f"hook: its letters at rest differ with its fonts held and at once ({str(hk.get('diff') or '?')[:120]})")
    return out


def qa_build(d, full=False, log=print):
    """(RI3 SC4) the QA page in folder d: every case drawn by reaper_scene (scenes unlocked and the place beat on, in this call only)
    - the pairwise number / quote set, the place cases (a stand-in map: _qa_maps, geomap's cache pointed at d/maps meanwhile), the
    timing cases (QA_TIMING) - its pictures copied beside the page (media/c<i>_..., one name per case), its fonts, GSAP from the
    tool's own copy (library/vendor: no network; the CDN only when that copy is missing) -> (cases, refused lines). (RI3 R2a) the
    list cases too (the list beat on in this call only): each row on its own word, a short shot, its own pace; (RI3 R2b) the
    timeline cases (the timeline beat on in this call only); (RI3 R2c) the versus cases (the versus beat on in this call only);
    (RI3 R2d) the explain cases (the explain beat on in this call only). (RI3 R2f-6) When textfx has ks34 (Text FX on in this call
    only), the font hook page too: d/hook.html - one Text FX title (QA_HOOK, _qa_hook) in hf_build's own skeleton, every font URL
    '?hook' (_qa_hook_page) - and d/hook.json (its rest time, the middle of its title's IN): scenes_qa.js opens it with its fonts
    held 1.5 s, then at once; a hook scene refused or drawn without its Text FX is a refused line"""
    global UNLOCKED, PLACE_ON, LIST_ON, TIMELINE_ON, VERSUS_ON, EXPLAIN_ON, TFX_ON
    import shutil
    from studio import gtaui as GU, motion as M, diagram as DG
    was, G, keep_cache = (UNLOCKED, PLACE_ON, LIST_ON, TIMELINE_ON, VERSUS_ON, EXPLAIN_ON, TFX_ON), None, None
    try:                                                 # (R2b-2: every flip inside the try - the finally always restores them)
        UNLOCKED, PLACE_ON, LIST_ON, TIMELINE_ON, VERSUS_ON, EXPLAIN_ON = True, True, True, True, True, True
        TFX_ON = True                                    # (RI3 R2f-6: Text FX on - drawn only where a form names a preset and
        #                                                  its page loads the library: the font hook page's scene)
        G = _geo()
        keep_cache = G.CACHE if G is not None else None
        times = [1.4, 2.6, 3.8]
        todo = [(fx, QA_FIX[fx], fm, 1.0, 6.0, times) for fx, fm in qa_cases(full)]
        if G is not None:
            G.CACHE = os.path.join(d, "maps")
            _qa_maps(G, G.CACHE)
            todo += [(fx, QA_PLACE[fx], fm, 1.0, 6.0, times) for fx, fm in qa_place_cases()]
        else:
            log("[scenes] qa: no map module here - the place cases are left out")
        tfm = {"layout": "centre", "entrance": "rise", "camera": "still", "backdrop": "footage", "dim": 0.45, "profile": "lite"}
        todo += [(fx, QA_FIX[fx], dict(tfm), t0, dur, tms) for fx, t0, dur, tms in QA_TIMING]
        todo += [(fx, QA_LIST[fx], fm, 1.0, 6.0, [round(1.3 + 0.55 * j, 2) for j in range(len(QA_LIST[fx]["items"]))])
                 for fx, fm in qa_list_cases()]          # (RI3 R2a: each row on its own word)
        todo += [(fx, QA_LIST[fx], dict(tfm), t0, dur, tms) for fx, t0, dur, tms in QA_LIST_TIMING]
        todo += [(fx, QA_TIMELINE[fx], fm, 1.0, 6.0, [round(1.3 + 0.55 * j, 2) for j in range(len(QA_TIMELINE[fx]["items"]))])
                 for fx, fm in qa_timeline_cases()]      # (RI3 R2b: each event on its own word)
        todo += [(fx, QA_TIMELINE[fx], dict(tfm), t0, dur, tms) for fx, t0, dur, tms in QA_TIMELINE_TIMING]
        todo += [(fx, QA_VERSUS[fx], fm, 1.0, 6.0, [1.4, 2.9]) for fx, fm in qa_versus_cases()]   # (RI3 R2c: each side on its word)
        vfm = dict(tfm, layout="split")
        todo += [(fx, QA_VERSUS[fx], dict(vfm), t0, dur, tms) for fx, t0, dur, tms in QA_VERSUS_TIMING]
        todo += [(fx, QA_EXPLAIN[fx], fm, 1.0, 6.0, [round(1.2 + 0.5 * j, 2) for j in range(len(QA_EXPLAIN[fx]["items"]))])
                 for fx, fm in qa_explain_cases()]       # (RI3 R2d: each item on its own word)
        xfm = dict(tfm, layout="centre")
        todo += [(fx, QA_EXPLAIN[fx], dict(xfm), t0, dur, tms) for fx, t0, dur, tms in QA_EXPLAIN_TIMING]
        todo += [(fx, QA_TFX[fx], fm, 1.0, 6.0, times) for fx, fm in qa_tfx_cases(full)]   # (RI3 R2g-3: the Text FX cases -
        #                                                each item on its own word, its preset allowed while it is drawn: _qa_tfx_draw)
        os.makedirs(os.path.join(d, "media"), exist_ok=True)
        cases, refused = [], []
        for i, (fx, sc, fm, t0, dur, tms) in enumerate(todo):
            cid = (f"{i}:{fx}:" + "/".join(str(fm[k]) for k in ("layout", "entrance", "camera", "backdrop", "profile"))
                   + ("" if (t0, dur) == (1.0, 6.0) else f"@{t0:g}+{dur:g}") + ("" if tms else "@own-pace")
                   + (f"#{fm['tfx']}" if fm.get("tfx") else ""))   # (RI3 R2g-3: a Text FX case's preset, last - qa_split reads it)
            c, tpid = M.Ctx(os.path.join(d, "w", f"c{i}")), fm.get("tfx")
            if tpid:                                     # (RI3 R2g-3: a Text FX case's page loads its presets - hf_build's opt-in)
                c.libs = []
            try:                                         # (RI3 SC1b review: a refused case is a problem line, never the QA's end)
                teid = (_qa_tfx_draw if tpid else reaper_scene)(c, t0, dur, form=fm, times=tms[:len(sc["items"])] if tms else None,
                                                                **sc)
            except SceneError as e:
                refused.append(f"{cid}: refused - {e}")
                continue
            got = (getattr(c, "_times_used", None) or {}).get("of")
            if (fx in QA_PLACE or fx in QA_LIST or fx in QA_TIMELINE or fx in QA_VERSUS or fx in QA_EXPLAIN or fx in QA_TFX) \
                    and got != len(sc["items"]):             # (SC4d: a place case that
                #                                           dropped a pin / a name is no pass - R2a / R2b: nor a list / timeline short of
                #                                           one of its items)
                #                                                                     is no pass - R2a: nor a list that drew fewer rows)
                refused.append(f"{cid}: drew {got} of its {len(sc['items'])} items")
                continue
            if tpid:                                     # (RI3 R2g-3: a Text FX case is no pass without exactly the units it is
                #                                           built for - _qa_tfx_want - and its library asked for: never a check
                #                                           over nothing)
                twant = sorted(f"{teid}{w}" for w in _qa_tfx_want(tpid, sc) or [])
                tdrew = sorted(str(u.get("id")) for u in getattr(c, "_tfx_drawn", None) or [])
                tlibs = getattr(c, "libs", None) or []
                if not twant or tdrew != twant or tpid not in tlibs:
                    refused.append(f"{cid}: drew Text FX on {', '.join(tdrew) or 'nothing'} - its case is built for "
                                   f"{', '.join(twant) or 'nothing'}"
                                   + ("" if tpid in tlibs else f"; its page asked for no {tpid}"))
                    continue
            html = "".join(c.els)
            for f in sorted(os.listdir(os.path.join(c.hf, "media"))):   # (RI3 SC4: its pictures beside the page - they 404'd)
                shutil.copy(os.path.join(c.hf, "media", f), os.path.join(d, "media", f"c{i}_{f}"))
                html = html.replace(f'"media/{f}"', f'"media/c{i}_{f}"')
            cases.append({"id": cid, "html": html, "js": "".join(c.js), "t0": t0, "dur": dur, "rest": QA_REST,
                          "profile": fm["profile"], "camera": fm["camera"],
                          "fade": DG.FOOT_FADE if fm["backdrop"] == "footage" else 0.0})
            if tpid:                                     # (RI3 R2g-3: what qa_page.js reads a Text FX case by - its units (id,
                #                                           lines, IN's end), the camera's box, its presets' tweens estimated)
                tunits = [{k: u.get(k) for k in ("id", "lines", "t", "end", "cost")} for u in c._tfx_drawn]
                cases[-1].update(tfx=tunits, box=list(DG.box(fm["camera"])), tfx_cost=sum(int(u.get("cost") or 0) for u in tunits))
        hook = _qa_hook(d, dict(tfm, tfx="ks34"), refused, log)   # (RI3 R2f-6: the font hook page's scene - None: none here)
        os.makedirs(os.path.join(d, "fonts"), exist_ok=True)
        fcss = M.font_css()                              # (the faces every real page declares - hf_build's _motion_css)
        for f in set(re.findall(r"url\('fonts/([\w .\-]+)'\)", fcss + "".join(c_["html"] for c_ in cases)
                                + (hook["html"] if hook else ""))):   # (RI3 R2f-6: the font hook page's own faces too)
            if os.path.isfile(os.path.join(DG.FONTS, f)):
                shutil.copy(os.path.join(DG.FONTS, f), os.path.join(d, "fonts", f))
        gs = os.path.join(ROOT, "library", "vendor", "gsap-3.14.2", "gsap.min.js")
        if os.path.isfile(gs):                           # (RI3 SC4: the tool's own copy of the very build - the QA runs offline)
            shutil.copy(gs, os.path.join(d, "gsap.min.js"))
        tlib = ""                                        # (RI3 R2g-3: every candidate's preset and textfx's CSS in the head - each
        if any(c_.get("tfx") for c_ in cases):           #  Text FX case's queued calls run in each build: qa_page.js)
            from studio import textfx as TFQ
            tids = [p for p in TFX_CANDIDATES["lite"] + TFX_CANDIDATES["full"] if p in TFQ.PRESETS]
            tjs = TFQ.js_bundle(tids) if tids else ""
            if tjs and "</script" not in tjs.lower():
                tlib = f"<style>{TFQ.css('ksfx')}</style><script>{tjs}</script>"
            else:
                log("[scenes] qa: the Text FX presets could not join the QA page - its Text FX cases will say so")
        with open(os.path.join(QA_DIR, "qa_page.js"), encoding="utf-8") as fh:
            code = fh.read()
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(f'<!doctype html><html><head><meta charset="UTF-8"/><script src="{"gsap.min.js" if os.path.isfile(gs) else GSAP}">'
                     f'</script><style>{fcss}body{{margin:0;background:#000}}#stage{{position:absolute;left:0;top:0;width:1920px;'
                     f'height:1080px;overflow:hidden}}</style>{tlib}</head><body><div id="stage"></div><script>{code}</script>'
                     f'<script>window.SCENES_CASES = {GU.script(json.dumps(cases))};</script></body></html>')
        if hook:                                         # (RI3 R2f-6: the font hook page + its times - scenes_qa.js opens it)
            with open(os.path.join(d, "hook.html"), "w", encoding="utf-8") as fh:
                fh.write(_qa_hook_page(hook, fcss, "gsap.min.js" if os.path.isfile(gs) else GSAP))
            with open(os.path.join(d, "hook.json"), "w", encoding="utf-8") as fh:
                json.dump({"rest": hook["rest"], "at": hook["at"], "units": hook["units"]}, fh)
        return cases, refused
    finally:
        UNLOCKED, PLACE_ON, LIST_ON, TIMELINE_ON, VERSUS_ON, EXPLAIN_ON, TFX_ON = was
        if G is not None:
            G.CACHE = keep_cache


# (RI3 R2g-3) a Text FX case's id (qa_build: "<i>:<fixture>:<layout>/<entrance>/<camera>/<backdrop>/<profile>#<preset>") -> its
# camera, its profile, its preset
_QA_TFX_ID = re.compile(r"\d+:[^:\s]+:[^/\s]+/[^/\s]+/([^/\s]+)/[^/\s]+/(lite|full)#(ks\d\d)")


def qa_split(probs):
    """(RI3 R2g-3) the QA's problem lines -> (the shipped ones, the candidates' own): the line of a Text FX case (its id ends in
    "#<preset>") whose preset does not ship at its profile - TFX_LITE at lite, TFX_SAFE at full, as they stand outside the QA -
    goes to the second list (never a failed QA: R2g-4 ships a candidate on its pass only); every other line - a case without
    Text FX, a shipped preset's case, the page's own - to the first"""
    ship, cand = [], []
    for p in probs or []:
        m = _QA_TFX_ID.fullmatch(str(p).split(": ", 1)[0])
        (cand if m and m.group(3) not in (TFX_LITE if m.group(2) == "lite" else TFX_SAFE) else ship).append(p)
    return ship, cand


def qa_verdicts(stats, probs):
    """(RI3 R2g-3) one line per Text FX candidate from a QA run - qa's stats (the cases seeked) and its problem lines (a refused
    case has one too): a profile / camera pair passes with a case and no problem in any of its cases; a lite candidate is proven
    at lite by lite / still, any candidate at full by full / still, push and pan - what R2g-4 sets TFX_LITE / TFX_SAFE from"""
    seen, bad = {}, set()
    for cid, b in [(str(s.get("id")), False) for s in stats or []] + [(str(p).split(": ", 1)[0], True) for p in probs or []]:
        m = _QA_TFX_ID.fullmatch(cid)
        if m:
            seen.setdefault((m.group(3), m.group(2), m.group(1)), set()).add(cid)
            if b:
                bad.add(cid)
    out = []
    for kind in ("lite", "full"):
        pairs = ((("lite", "still"),) if kind == "lite" else ()) + (("full", "still"), ("full", "push"), ("full", "pan"))
        for pid in TFX_CANDIDATES[kind]:
            got = {pr: seen.get((pid,) + pr, set()) for pr in pairs}
            fine = {pr: bool(v) and not v & bad for pr, v in got.items()}
            ships = [x for x, tup in (("lite", TFX_LITE), ("full", TFX_SAFE)) if pid in tup]
            res = (([f"lite {'PASS' if fine[('lite', 'still')] else 'FAIL'}"] if kind == "lite" else [])
                   + [f"full {'PASS' if all(fine[pr] for pr in pairs if pr[0] == 'full') else 'FAIL'}"])
            out.append(f"text fx {pid} ({kind} candidate, {'ships at ' + ' and '.join(ships) if ships else 'not shipped'}): "
                       + ", ".join(f"{a}/{c} {len(got[(a, c)] - bad)}/{len(got[(a, c)])}" for a, c in pairs)
                       + f" clean - {', '.join(res)}")
    return out


def qa(full=False, log=print, stats=None, hook=None):
    """`python -m studio.scenes qa [--full]`: the QA cases (qa_build) seeked in headless Chrome forward, backward and fresh
    (library/scenes/qa: the Text FX harness's pattern) -> (cases, [problem lines]); None when no Chrome / node is here, or Chrome
    could not start (memory). stats (RI3 SC4): a list that gets each case's {"id", "n", "last", "hold"} - the last frame that
    changes before the closing fade and the still time after it (Fast export captures that as 2 frames). Renders nothing, touches
    no project. hook (RI3 R2f-6): a dict that gets the font hook page's result (scenes_qa.js: early_a / reg_a / reg_b / moved /
    same / n / diff) - its problem lines (_qa_hook_probs) are in the list"""
    import shutil
    import subprocess
    import tempfile
    runner, page_js = os.path.join(QA_DIR, "scenes_qa.js"), os.path.join(QA_DIR, "qa_page.js")
    if not (os.path.isfile(runner) and os.path.isfile(page_js)) or not shutil.which("node"):
        log("[scenes] qa: no node / harness here - not run")
        return None
    d = tempfile.mkdtemp(prefix="scenes_qa_")
    try:
        cases, refused = qa_build(d, full, log)
        res_p = os.path.join(d, "results.json")
        p = subprocess.Popen(["node", runner, d, res_p], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             errors="replace")
        try:                                             # (SC4d: a hang is bounded - each page call times out at 600 s - and the
            so, se = p.communicate(timeout=900)          #  node tree is ended with its Chrome, never left running)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            else:
                p.kill()
            p.communicate()
            return len(cases), ["the QA harness did not end in 900 s - its Chrome was stopped"]
        try:
            res = json.load(open(res_p, encoding="utf-8"))
        except (OSError, ValueError):
            res = None
        if p.returncode or not res:
            tail = (se or so or "")[-400:]
            if "no Chrome found" in tail or p.returncode == 3:
                log("[scenes] qa: no Chrome here, or it could not start (memory) - not run: " + tail.strip()[-160:])
                return None
            return len(cases), [f"the QA harness failed: {tail}"]
        probs = [f"{c_['id']}: {p}" for c_ in res["cases"] for p in c_.get("problems") or []]
        probs += [f"{c_['id']}: console: {e[:120]}" for c_ in res["cases"] for e in c_.get("errors") or []]
        probs += [f"page: {e[:160]}" for e in res.get("page_errors") or []]
        if os.path.isfile(os.path.join(d, "hook.html")):   # (RI3 R2f-6: qa_build wrote the font hook page - its verdict)
            probs += _qa_hook_probs(res.get("hook"))
            if hook is not None and isinstance(res.get("hook"), dict):
                hook.update(res["hook"])
        if stats is not None:
            stats += [{k: c_.get(k) for k in ("id", "n", "last", "hold", "glows")} for c_ in res["cases"]]
        return len(cases) + len(refused), refused + probs
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ================================================================================================ (RI3 SC3 unit 6) the maps step
MAPS_BUDGET_S = 90.0     # one build's maps step at most (reading the plan too) - the rest: their scenes drop at the page build, their
#                          shots keep their footage
MAPS_RAM_GB = (1.5, 3.0)  # memory free: under 1.5 GB only a small AND sharp picture (scale 4+); under 3 GB a half-size picture at
#                           least (175 MB decoded, never 700); under 0.5 GB or unknown no map (_map_scale)
MAPS_MAX = 24            # (round 3) distinct maps one build makes at most - the rest are skipped (a plan with more places drops them)


def has_place(slug, root=None):
    """(RI3 SC3 unit 6) the plan of `slug` holds a place scene while place scenes are on - a cheap read, no map module"""
    if not place_on():
        return False
    try:
        with open(os.path.join(root or os.path.join(ROOT, "projects"), str(slug), "plan.json"), encoding="utf-8") as fh:
            plan = json.load(fh)
        return any(isinstance(s, dict) and isinstance(s.get("template"), dict) and s["template"].get("type") == TYPE
                   and s["template"].get("beat") == "place" for s in plan.get("shots") or [])
    except Exception:                                    # noqa: BLE001 - (no plan / a damaged one: no maps step)
        return False


def _free_gb():
    """memory free in GB: render_parts.mem_avail (Windows, macOS's vm_stat, Linux - round 3: macOS read too), else
    clean_cuts._ram_gb; None when neither can read it"""
    try:
        from studio import render_parts as RP
        g = RP.mem_avail()[0]
        if g is not None:
            return g
    except Exception:                                    # noqa: BLE001
        pass
    try:
        from studio import clean_cuts as CC
        return CC._ram_gb()[1]
    except Exception:                                    # noqa: BLE001
        return None


def _peak_mb():
    """this process's peak memory in MB (Windows: GetProcessMemoryInfo's PeakWorkingSetSize; elsewhere ru_maxrss), or None"""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                                   "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                                                   "PagefileUsage", "PeakPagefileUsage")]
            k32, ps = ctypes.windll.kernel32, ctypes.windll.psapi
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            c = PMC()
            c.cb = ctypes.sizeof(PMC)
            return c.PeakWorkingSetSize / 2 ** 20 if ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb) else None
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 2 ** 20 if sys.platform == "darwin" else r / 1024
    except Exception:                                    # noqa: BLE001
        return None


def _map_scale(span, free, big=True):
    """(RI3 SC3 unit 6) the picture's draft scale for a map `span` degrees of longitude wide with `free` GB of memory free -> 1 / 2 /
    4 / 8, or None (no map). Sharp enough for 1920 px: the 21600 px picture has 60 / scale pixels a degree, the frame needs 1920 /
    span (scale <= span / 32). Memory: under 0.5 GB or unknown no map; under MAPS_RAM_GB[0] only a picture that is small AND sharp
    (a span over 128 degrees: scale 4+, 44 MB - round 3); under MAPS_RAM_GB[1] a half-size picture at least. big False (only the
    5400 px picture on this PC - 44 MB at full size): full size"""
    if free is None or free < 0.5:
        return None
    if not big:
        return 1
    need = max(s for s in (1, 2, 4, 8) if s <= max(1.0, float(span) / 32.0))
    if free < MAPS_RAM_GB[0]:
        return need if need >= 4 else None
    return need if free >= MAPS_RAM_GB[1] else max(need, 2)


def maps(slug, root=None, ram=None, render=None, clock=None, peak=None, say=print):
    """(RI3 SC3 unit 6) the 'scenes maps' step - BEFORE the pages are built (render_parts.build_parts - Fast export too -, the studio's
    build job): every place scene of the plan gets its map rendered into geomap's cache (geomap.place_args: the same map the page
    build looks up), one at a time, the smallest picture that is sharp enough (_map_scale) - the smallest pictures first -, in
    MAPS_BUDGET_S at most; a map already cached is skipped. A scene with no map drops at the page build (its shot keeps its
    footage): this NEVER raises and never writes plan.json. Its record: <project>/scenes_maps.json. ram / render / clock / peak:
    the tests' fakes (free GB, geomap.render, a clock in seconds, peak MB) -> the record"""
    import time as _t
    clock = clock or _t.monotonic
    rec = {"at": round(_t.time()), "maps": [], "peak_mb": None}
    s_ = str(slug)
    if not s_.strip(" .") or os.path.isabs(s_) or "/" in s_ or "\\" in s_ or ".." in s_:
        say("[maps] that is no project name - no map to make")   # (round 3: never a folder outside projects/)
        return rec
    proj = os.path.join(root or os.path.join(ROOT, "projects"), s_)
    t0 = clock()                                         # (round 3: the budget counts from here - reading the plan too)
    try:
        if not has_place(slug, root):
            say("[maps] no place scene in the plan - no map to make")
            return rec
        G = _geo()
        if G is None:
            say("[maps] no map module on this PC - the place scenes drop, their shots keep their footage")
            return rec
        try:                                             # (round 3: a render a killed step cut off left its temp files)
            for f in os.listdir(G.CACHE) if os.path.isdir(G.CACHE) else []:
                if f.startswith("place_") and f.endswith(".tmp") and _t.time() - os.path.getmtime(os.path.join(G.CACHE, f)) > 600:
                    os.remove(os.path.join(G.CACHE, f))
        except OSError:
            pass
        with open(os.path.join(proj, "plan.json"), encoding="utf-8") as fh:
            plan = json.load(fh)
        todo, more = {}, []
        for s in plan.get("shots") or []:
            if clock() - t0 > MAPS_BUDGET_S:
                rec["maps"].append({"names": [], "status": "skipped", "why": f"time (over {MAPS_BUDGET_S:.0f} s reading the plan)"})
                break
            tp = s.get("template") if isinstance(s, dict) else None
            if not (isinstance(tp, dict) and tp.get("type") == TYPE and tp.get("beat") == "place"):
                continue
            try:                                         # (round 3: one odd scene is skipped alone)
                r = check(dict(tp), strict=False)        # (the page build's own reading: the same names, the same map)
                if not r["ok"]:
                    continue
                a = G.place_args([_pcountry_of(G, it["label"]) for it in r["scene"]["items"] if it.get("kind") == "country"])
            except Exception:                            # noqa: BLE001
                continue
            k = json.dumps(a["names"])
            if k not in todo and len(todo) >= MAPS_MAX:
                if k not in more:
                    more.append(k)
                    rec["maps"].append({"names": a["names"], "status": "skipped", "why": f"cap ({MAPS_MAX} maps a build)"})
                continue
            todo.setdefault(k, a)
        free = (ram or _free_gb)()
        big = os.path.exists(os.path.join(G.MAPS, "bluemarble_bathy_21600.jpg"))
        jobs = []
        for a in todo.values():
            c = G.cached(a["names"])
            if c:
                rec["maps"].append({"names": a["names"], "status": "cached", "scale": c["scale"]})
                continue
            sc_ = _map_scale(a["span"], free, big)
            if sc_ is None:
                rec["maps"].append({"names": a["names"], "status": "skipped",
                                    "why": "ram unknown" if free is None else f"ram ({free:.1f} GB free)"})
                continue
            jobs.append((sc_, a))
        jobs.sort(key=lambda j: -j[0])
        last = None
        for sc_, a in jobs:
            if clock() - t0 > MAPS_BUDGET_S:
                rec["maps"].append({"names": a["names"], "status": "skipped", "why": f"time (over {MAPS_BUDGET_S:.0f} s)"})
                continue
            if last is not None and sc_ != last:
                getattr(G, "_SRC", {}).clear()           # (one decoded picture at a time)
            last, t1 = sc_, clock()
            try:
                out = (render or G.render)(a["key"], a["names"], center=a["center"], span=a["span"], tint=a["tint"], dim=a["dim"],
                                           w=a["w"], h=a["h"], others=a["others"], scale=sc_)
                made = isinstance(out, dict) and all(os.path.isfile(str(out.get(k) or "")) for k in ("base", "lit", "meta"))
                rec["maps"].append({"names": a["names"], "status": "made" if made else "failed", "scale": sc_,
                                    "secs": round(clock() - t1, 1)})
            except Exception as e:                       # noqa: BLE001 - (one map: never the others, never the build)
                rec["maps"].append({"names": a["names"], "status": "failed", "scale": sc_, "why": f"{type(e).__name__}: {str(e)[:80]}"})
        rec["peak_mb"] = (peak or _peak_mb)()
        for m in rec["maps"]:
            say(f"[maps] {' + '.join(m['names'])[:80]}: {m['status']}" + (f" at 1/{m['scale']}" if m.get("scale") else "")
                + (f" in {m['secs']} s" if m.get("secs") is not None else "") + (f" - {m['why']}" if m.get("why") else ""))
        n = {k: sum(1 for m in rec["maps"] if m["status"] == k) for k in ("made", "cached", "skipped", "failed")}
        fr = "unknown" if free is None else f"{free:.1f} GB"
        pk = "?" if rec["peak_mb"] is None else f"{rec['peak_mb']:.0f}"
        say(f"[maps] {n['made']} made, {n['cached']} cached, {n['skipped']} skipped, {n['failed']} failed - free memory {fr}, peak "
            f"{pk} MB" + (" - a scene with no map drops at the page build, its shot keeps its footage" if n["skipped"] or n["failed"]
                          else ""))
    except Exception as e:                               # noqa: BLE001 - (never a stop of the build)
        rec["error"] = f"{type(e).__name__}: {str(e)[:120]}"
        say(f"[maps] the maps step stopped ({rec['error']}) - the place scenes drop, their shots keep their footage")
    try:
        if os.path.isdir(proj):
            with open(os.path.join(proj, "scenes_maps.json"), "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1)
    except OSError:
        pass
    return rec


def main(a):
    if a[:1] == ["maps"] and len(a) > 1:             # (RI3 SC3 unit 6: always exit 0 - the build goes on either way)
        maps(a[1])
        return
    if a[:1] == ["qa"]:
        st, hk = [], {}
        got = qa("--full" in a, stats=st, hook=hk)
        if got is None:
            sys.exit(0)
        n, probs = got
        allp = probs                                     # (RI3 R2g-3: a Text FX candidate's own problems never fail the QA - they
        probs, cand = qa_split(allp)                     #  and each candidate's verdict are printed: R2g-4 ships what passed)
        for p in cand:
            print(f"  candidate {p}")
        for v_ in qa_verdicts(st, allp):
            print(f"  {v_}")
        for p in probs:
            print(f"  PROBLEM {p}")
        held = [s for s in st if "/still/" in str(s.get("id")) and "@" not in str(s.get("id")) and s.get("hold") is not None]
        print(f"[scenes] qa: {n} cases seeked forward, backward and fresh - {'OK' if not probs else str(len(probs)) + ' problems'}"
              + (f"; held scenes stand still {min(s['hold'] for s in held):.2f}-{max(s['hold'] for s in held):.2f} s before the "
                 f"cut (Fast export: 2 frames each)" if held else ""))
        if hk:                                           # (RI3 R2f-6: the font hook page was opened - its problems are above)
            print("[scenes] qa: the font hook page - " + ("its timeline waited for its fonts (held 1.5 s), its preset played and "
                                                          f"its {hk.get('n')} letters stood the same at rest as with them at once"
                                                          if not _qa_hook_probs(hk) else "see its problem lines above"))
        sys.exit(1 if probs else 0)
    if a[:1] == ["spec"] and len(a) > 1:
        print(spec_text(a[1]))
        return
    sys.exit("python -m studio.scenes qa [--full] | spec <style id> | maps <slug>")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    main(sys.argv[1:])
