# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Design on the footage (the image engine, build-order step 2a) - ON for every member since image engine release 2 (2026-12-08,
the owner's yes of 2026-12-07): studio/flags.py footdesign() (FOOTDESIGN_DEFAULT True; RONA_FOOTDESIGN=0 turns it off on one PC). Off: nothing is
picked, drawn or written - the plan, the pages and the exports are as before the release, byte for byte (a page note an earlier
build left is rewritten "switch": "off", nothing in it), and the bed (2b) and the crossings (2c) are off with it.

What it does: a word-timed number (a count to the spoken value, a stat line, a strap, a corner stat), a name / role label beside the
person on a clip, a caps pill or a tag pair, a list or checklist panel - drawn ON a footage clip in the member's own style profile
(the skin), with the reference study's mechanics: text lands on its word (0.25 s lead) or on the profile's own anchor, leaves with
the cut or within 1 s of its sentence's end (a 0.25 s fade), a single label or number lives 2-4 s, nothing in a shot's first 0.2 s,
an element ends inside its own shot; never on a face, never in the profile's furniture, the channel pill or a source credit, never
under its lowest line (the strap alone takes the caption band, the captions silent meanwhile - one caption system); every line's
measured contrast repaired in the brand's order (the drawer: studio/footdesign_draw.py); the hook (its first 40 s) one device a
beat, labelled footage shots about one in five after it (round(0.2 N)), never more than one in three (floor(N / 3); a filed rate r:
round(r N), never above ceil(r N) - above one in three only for a profile that files a form of its own, its signature device), never
two devices on one shot nor on shots side by side, numbers at least 45 s apart, a name
label once per person (the first naming the budget keeps; a name born from the words only over its one confirmed face); the shots
left clean are clean on purpose (the record's "bare": why).

What it takes: ONLY the planner's four generic overlay types (lower_third, stat, tag, list) on a footage clip - each is redrawn (taken)
or left out (the budget, the profile's limits) - left out only where the style files its own footage_text rate (thinning(), fix
round 2026-12-08): with nothing filed, an overlay it does not redraw plays as planned (the record's "kept"), only what the style's
own limits never show stays off; the style's own overlay types are never touched and count first in the budget, as do
its templates; icons are not counted. The one device born from the words is the name label (photofx.spoken_name: a name the
narrator says that the shot's search names too) - never where the style's look bans its name tags. The member's own rules come
first (member_rules(), CLAUDE.md "Member rules", fix round 2026-12-08): rules that forbid graphics or text on clips = no pick at all
(the record's "gate" says why, every planned overlay as planned, the page as with the switch off); rules that limit graphics = no
label born from the words, no bed (2b), no crossing (2c), and nothing left out (the record's "rules" says so). With no such rules the
video's remembered TASTE lines (studio.taste, the graphics agents' lines; read only) count the same way. Numbers come only from the
planner's stat overlays. The four conditional techniques wait (split_panel_with_picture, t_highlight_headline,
t_keyword_box_caption, t_typed_caps_title); typed is only an entrance verb a profile may file.

The video gate: a motion page with a theme - never a GTA style (styles.GTA_STYLES), game tags (gtakit.tags_cfg) or word captions.

The profile (profile()): seven slots - palette, type, stage, edge, tempo, limits, budget - each value from, in turn, the style's filed
STYLE plan key "footage_text" ("filed"), the style's own look (photofx.style_look: its ink, faces, skin, shape and move - never a
house theme's, whose look is its template's own; the plan's "lands" through stylekeys.lands_for; the plan's colours "da") ("style" /
"plan"), or the neutral ("neutral": multi-channel forms only - count-up, name + role, caps pill, list panel, tag pair; the bundled
Montserrat at 700 / 600 / 400 in sentence case; 40 px margins and the lowest line at y 860 (never lower while the captions run); a
0.4 s ease-out rise landing on the word, a count of about 1 s ending on the spoken number, a 0.25 s fade out; limits full; no
furniture). Strap, corner stat, stat line and checklist only where filed. "footage_text" (_filed): limits none | small | full, bare,
caps, plate box | pill | strip | bar | none, number count | count:<0.4-2.0> | roll | step | whole, entrance rise | pop | wipe | slide
| drop | typed | typed:<8-60>, anchors {label | number | pill | list: lower-left | lower-right | upper-left | upper-right | left-third
| right-third}, margin (16-160 px), lowest (700-1040), furniture [[x, y, w, h]], captions one | keep, rate (0.05-0.6), forms [corner,
strap, line, check, pair] - its skin beside them (FT_SKIN); a key or a value outside it: a WARNING line, the neutral's.

The life cycle is photofx's (studio/photofx.py):
  record      plan_gemini.finish: plan["footdesign"] = {"v": 1, "seed"} for a style plan made while the switch is on (gate passed)
  assign      slice, over the WHOLE video before the parts are cut - pixel-free: plan["footdesign"]["picks"] keyed by shot id, times
              from the shot's start, never written on the shots; "gen" 1 stamped at once, 0 when a part of the video was built before
              (its page note hf/footdesign.json does not say gen 1 - photofx's _built_before rule): gen 0 is never designed - one
              generation a video. The way in for such a video: its record's "gen" set to 1, then a full render
  parts_pass  render_parts --only: the parts built again are picked again over the whole video in memory, the others keep theirs
  page        hf_build: a part plays its picks (the main page picks in memory) and the drawer PLACES each one on the page's own clip
              through the page's camera; the overlays it took or left out are skipped in the overlays loop (FDPage.skip - the
              overlays keep their numbers); a device that cannot be drawn leaves its shot's overlays as planned; hf/footdesign.json
              says what was drawn ([id, kind, form, a, b] from the shot's start), turned "off" ([id, k, type]) and "skipped" (why)
  exports     premiere skips every note's "off" overlays whatever the switch says (CapCut follows its model); the elements are
              graphics like any other (class "clip tpl fd"); Fast export's estimate reads share(); its reel reads the page
  bed         (build-order step 2b, studio/footbed.py - ON since release 2: RONA_FOOTBED=0 turns it off; only with FOOTDESIGN) gen. 2
              of this record: under a proof the narrator says (a count / stat line on its spoken number, a list on its words, a
              lower_third claim read word for word) a flat veil, or the profile's baked blur, sits under the card from its landing;
              while its sentence runs the card stays fixed over up to 3 clean clips cutting underneath (picks[id]["d"]["bed"],
              followers {"u": anchor}, rec["nobed"]); the page places the card ONCE over the frames as the bed shows them, the veil
              in the page's own elements under the overlays and captions, the blur ONE FFmpeg pass a clip (the shot's own <video> src
              swapped: still one video a shot); a video sliced with the bed off is set back to gen 1 for good
  cross       (build-order step 2c, studio/footcross.py - ON since release 2: RONA_FOOTCROSS=0 turns it off; only with FOOTDESIGN)
              generation 3 (4 with the bed) of this record: a said number or label near its cut keeps its place over up to 3 more
              clean clips or plain photos while its sentence runs, a value of the same measure said on one of them rolls / counts /
              swaps in place on its word, a filed step band lights each step on its word (picks[first]["x"], members {"u": first},
              rec["nocross"]); the page places a group ONCE over its members' frames and draws it on the top track through the
              drawer's own html_js (never a second video); a render part's join carries it in its built state (the next page draws it
              from 0 at rest, placed as the page before noted it, or it leaves on the join's cut); a video sliced with it off is set
              back for good

  python -m studio.footdesign status                      the switches (ON by default; RONA_FOOTDESIGN=0 turns it off on one PC)
  python -m studio.footdesign dry <slug>                  the picks over the whole video, in memory (nothing written)
  python -m studio.footdesign report <slug> [--frames DIR] [--graphics]  what the pages drew / turned off / skipped (+ sample frames of each)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import hashlib
import json
import math
import os
import re
import sys
import time

V, GEN = 1, 1                      # the record's version; the design's one generation (gen 0: a video begun before it - never designed)
GEN2 = 2                           # the footage bed (step 2b, studio/footbed.py): 2a's devices + beds
GEN3 = 3                           # what crosses the cut (step 2c, studio/footcross.py): 2a's devices + crossings
GEN4 = 4                           # 2a's devices + beds + crossings
BED, CROSS = 1, 2                  # a generation's features (photofx's own GEN 3 is photofx's record: no clash)
XCOUNTS = ("bridges", "rescued", "leads", "changes", "bands", "steps", "crossed_cuts")   # (step 2c's counts)
FEATS = {1: 0, 2: BED, 3: CROSS, 4: BED | CROSS}
GEN_OF = {0: GEN, BED: GEN2, CROSS: GEN3, BED | CROSS: GEN4}
HOOK_S = 40.0                      # the hook: the video's first 40 s, counted in BEATS - one device a shot, at least BEAT s between two
BEAT = (6.0, 12.0)                 # devices: 6 s in a fast style (its median shot under 3 s), 12 s in a calm one - one in three at most
RATE = 0.2                         # labelled footage shots after the hook: about one in five (round(0.2 N)) ...
CEIL = 1.0 / 3.0                   # ... never more than one in three (floor(N / 3)); a filed rate r: round(r N), never above ceil(r N)
NUM_GAP = 45.0                     # s between two numbers on footage
LEAD = 0.25                        # a text lands this long before its word
FIRST = 0.2                        # nothing in a shot's first 0.2 s
MIN_LIFE = 2.0                     # s: shorter in its own shot - left out (too short)
LIFE = (2.0, 4.0)                  # a label, a number, a pill or a pair: 2-4 s (a list: until its last row has been seen)
TAIL = 0.5                         # it leaves this long after its sentence's end (within 1 s of it)
CUT_GAP = 0.04                     # an element ends this long before its shot's cut at the latest (one frame)
SENT_MAX = 40                      # a sentence: the words up to one ending . ? ! - 40 words at the most
ON_CUT = 0.3                       # an element that would leave this close to its shot's cut leaves WITH the cut (no pop-off just before
EXIT = 0.25                        # it); it fades out over its last 0.25 s (where the profile files a hard exit, "exit": "cut": none on its cut)
COUNT = (0.4, 2.0)                 # a number's count (the neutral's: 1 s) ends on its word: 0.4 s at the least when the word comes early,
#                                    2 s at the most when the element lands long before its word - else the number arrives whole
COUNT_LATE = 0.3                   # (release 2) a count ends at most this long after its word (+0.1 s is its own end): a number said in
#                                    its shot's first moments, too early for a 0.4 s count, arrives whole instead of landing late
GENERIC = ("lower_third", "stat", "tag", "list")
KIND = {"lower_third": "name", "stat": "number", "tag": "tag", "list": "list"}
FORMS = ("count_up", "stat_line", "stat_strap", "corner_stat", "name_role", "caps_pill", "tag_pair", "list_panel", "checklist")
NEUTRAL_FORMS = ("count_up", "name_role", "caps_pill", "list_panel", "tag_pair")      # multi-channel forms only
FILED_ONLY = ("stat_line", "stat_strap", "corner_stat", "checklist")                 # only where a profile files them
WAITING = ("split_panel_with_picture", "t_highlight_headline", "t_keyword_box_caption", "t_typed_caps_title")
OF_KIND = {"number": ("count_up", "stat_line", "stat_strap", "corner_stat"), "name": ("name_role",),
           "tag": ("tag_pair", "caps_pill"), "list": ("list_panel", "checklist")}
PRIO = {"number": 3, "name": 3, "list": 2, "tag": 1}
WAYS = ("rise", "fade", "drop", "slide", "wipe", "pop", "blur", "scale", "type")   # (the entrances a style's own look may say)
PACE = {"brisk": 0.3, "even": 0.4, "slow": 0.5}
EASE = {"snap": "expo.out", "smooth": "power2.out", "spring": "back.out(1.4)"}
NEUTRAL_FACE = {"d": ("Montserrat-Bold.ttf", 700), "l": ("Montserrat-SemiBold.ttf", 600), "t": ("Montserrat-Regular.ttf", 400)}
# the style's "footage_text" - its profile for text on its footage, the keys a reap files: their values and, where it is silent, the
# neutral (in brackets). A key it does not know or a value outside its key's is said (WARNING) and left out: the neutral's
LIMITS = ("none", "small", "full")                 # limits: text on its footage - none / caption size only (40 px or less) / full [full]
PLATES = ("box", "pill", "strip", "bar", "none")   # plate: the label plate's shape [box] ("#RRGGBB": a box in that colour)
NUMBERS = ("count", "roll", "step", "whole")       # number: the number entrance [count, 1 s] ("count:<0.4-2.0>": its seconds)
ENTRANCES = ("rise", "pop", "wipe", "slide", "drop", "typed")   # entrance [rise] ("typed:<8-60>": its letters a second)
ANCHORS = ("lower-left", "lower-right", "upper-left", "upper-right", "left-third", "right-third")   # anchors: {device: one} [none:
DEVICES = {"label": ("name_role",), "number": ("count_up", "stat_line", "corner_stat"),                 # the emptier side]
           "pill": ("caps_pill", "tag_pair"), "list": ("list_panel", "checklist")}
EXTRA = {"corner": "corner_stat", "strap": "stat_strap", "line": "stat_line", "check": "checklist", "pair": "tag_pair"}   # forms
FT_KEYS = ("limits", "bare", "plate", "number", "entrance", "anchors", "margin", "lowest", "furniture", "captions", "rate", "forms",
           "caps")                                 # (+ margin 16-160 px [40], lowest 700-1040 [860; never under 860 while the
#                                                    subtitles run], furniture [[x, y, w, h]] [none], captions one / keep [keep],
#                                                    rate 0.05-0.6 [none: 1 in 5, never above 1 in 3], bare / caps true / false [false])
FT_SKIN = ("ink", "accent", "grey", "plate_ink", "dim", "type", "case", "label_case", "track", "label_track", "marks", "corner",
           "border", "shadow", "lands", "pace", "ease", "exit")   # (a skin filed beside them: read before the style's own look)
FT_ALIAS = {"limit": "limits", "anchor": "anchors", "count_s": "number"}   # (their first names: still read)
WATERMARK = (34, 60, 19, 260, 110)  # motion's channel pill (.cwm): its left, its icon + padding, px a letter, an image's width, its bottom
CREDIT = (26, 52, 21, 90)           # the source credit (.isrc, credit_tags): its left, its play icon + gap, px a letter, its bottom
_PUNCT = ".,!?;:'\"()[]“”‘’…"


def _say(log, msg):
    if log:
        try:
            log(msg)
        except Exception:                              # noqa: BLE001 - a log line never stops a build
            pass


def _j(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def on():
    """design on the footage is on (flags.footdesign(): RONA_FOOTDESIGN, default ON since release 2 - RONA_FOOTDESIGN=0 off)"""
    from studio import flags
    return flags.footdesign()


def _bed():
    """the footage bed is on (step 2b, studio/footbed.py): design on the footage AND flags.footbed() (RONA_FOOTBED, default ON since
    release 2 - RONA_FOOTBED=0 or RONA_FOOTDESIGN=0 turns it off)"""
    from studio import flags
    return on() and flags.footbed()


def _cross():
    """what crosses the cut is on (step 2c, studio/footcross.py): design on the footage AND flags.footcross() (RONA_FOOTCROSS, default
    ON since release 2 - RONA_FOOTCROSS=0 or RONA_FOOTDESIGN=0 turns it off)"""
    from studio import flags
    return on() and flags.footcross()


VIDEO_OFF = "the member turned labels on clips off for this video"


def _video_off(root):
    """(2026-12-08, studio/switches.py) the parts the member turned off for THIS video (its request's options.engine_off: labels /
    bed / cross) - read at slice and on the main page before slice only (one generation a video: a part turned off after the video
    was built counts when it is built again whole, never in render_parts --only). Nothing set / any failure: frozenset() - today's"""
    if not root:
        return frozenset()
    try:
        from studio import switches as SW
        return SW.video_off(root)
    except Exception:                                  # noqa: BLE001 - a choice that cannot be read never stops a build
        return frozenset()


def _video_mode(root, mode, why):
    """labels off for this video = the design stands down as the member's rules that forbid it do -> (mode, why)"""
    if "labels" in _video_off(root):
        return "forbid", VIDEO_OFF
    return mode, why


def _stamp(shots, root):
    """a new record's generation - THE one rule (slice stamps it, a main page in memory): 0 when a part of the video was built
    without the design; else 2a's devices with each feature on this PC that no part was built without - the footage bed (no part
    built by a generation without beds), the crossings (step 2c: none built without crossings): 1, 2 (beds), 3 (crossings), 4 (both)"""
    if _built_before(shots, root):
        return 0
    f, off = 0, _video_off(root)                       # (2026-12-08: a part the member turned off for this video - without it)
    if _bed() and "bed" not in off and not _built_before(shots, root, GEN2):
        f |= BED
    if _cross() and "cross" not in off and not _built_before(shots, root, GEN3):
        f |= CROSS
    return GEN_OF[f]


def rec_ok(rec):
    return isinstance(rec, dict) and rec.get("v") == V and not isinstance(rec.get("v"), bool)


def _gen(rec):
    g = rec.get("gen") if isinstance(rec, dict) else None
    return g if isinstance(g, int) and not isinstance(g, bool) else None


def _seed(slug):
    return hashlib.sha256(("fd1|" + str(slug)).encode("utf-8")).hexdigest()[:16]


def _idv(sid):
    return int(sid) if str(sid).lstrip("-").isdigit() else sid


def _idkey(sid):
    return (0, int(sid), "") if str(sid).lstrip("-").isdigit() else (1, 0, str(sid))


def gate(plan):
    """(True, "") when a video may get design on its footage: a motion page with a theme - never a GTA style, game tags or word
    captions -> else (False, why)"""
    if not isinstance(plan, dict):
        return False, "no plan"
    if not plan.get("motion") or not plan.get("theme"):
        return False, "not a motion page with a theme"
    if plan.get("word_captions"):
        return False, "one-word captions run over the whole video"
    from studio import gtakit, styles
    if plan.get("style") in styles.GTA_STYLES:
        return False, "a GTA style"
    if gtakit.tags_cfg(plan) is not None:
        return False, "game tags on its shots"
    return True, ""


def record(slug, plan):
    """the plan record plan_gemini.finish writes for a NEW style plan -> {"v": 1, "seed"} or None (the switch off, or the video gate
    says no: no key at all)"""
    if not on() or not gate(plan)[0]:
        return None
    return {"v": V, "seed": _seed(slug)}


# ------------------------------------------------------------------ the profile: seven slots, each value with where it came from
def _hex(c):
    c = str(c or "").strip()
    return c.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", c) else None


def _filed_face(v):
    """a filed face {"file", "wt"} -> a face a page can carry, measured (photofx_draw.face_ok) and declared by the drawer's sheet -
    None when it cannot be measured here"""
    if not isinstance(v, dict) or not isinstance(v.get("file"), str):
        return None
    try:
        wt = int(v.get("wt") or 400)
    except (TypeError, ValueError):
        return None
    stem = re.sub(r"[^A-Za-z0-9]", "", os.path.splitext(os.path.basename(v["file"]))[0])[:28]
    face = {"fam": f"fd{stem}{wt}", "file": os.path.basename(v["file"]), "wt": wt, "decl": True}
    try:
        from studio import photofx_draw as PD
        if not PD.face_ok({"fam": face["fam"], "file": face["file"], "wt": wt}):
            return None
    except Exception:                                  # noqa: BLE001 - it cannot be measured: not used
        return None
    return face


def _look(plan):
    try:
        from studio import photofx as PX
        prec = plan.get("photofx") if isinstance(plan.get("photofx"), dict) else {}
        return PX.style_look(plan, prec, PX.member_say(prec), log=None, g4=True) or {}
    except Exception as e:                             # noqa: BLE001 - nothing of the style read: the neutral, said (profile's WARNING)
        return {"err": f"{type(e).__name__}: {str(e)[:120]}"}


def _warn(log, key, val, allowed):
    _say(log, f"[footdesign] WARNING the style's \"footage_text\" {key} {val!r} is not one of {allowed} - left out (the neutral's)")


def _num(x, lo, hi):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi else None


_ONE_OF = {"case": ("sentence", "upper", "as-is"), "label_case": ("sentence", "upper", "as-is"), "marks": ("numbers", "squares"),
           "corner": ("square", "soft", "round"), "border": ("none", "hairline", "paper", "accent"), "shadow": ("none", "flat", "soft"),
           "pace": tuple(PACE), "ease": tuple(EASE), "exit": ("cut", "fade"), "captions": ("one", "keep")}


def _filed(plan, log=None):
    """the style's "footage_text" read against its contract (FT_KEYS; the skin filed beside them, FT_SKIN; the first names of three
    keys, FT_ALIAS) -> {key: value} normalised: limits, bare, plate (its shape) + plate_colour, number + count (s), entrance (+ cps),
    anchors {device: side}, margin (px), lowest, furniture [(x0, y0, x1, y1)], captions, rate, forms [the forms it adds], caps - and
    the skin's keys. A key it does not know, a value outside its key's: said (WARNING), left out - the neutral's"""
    ft = plan.get("footage_text") if isinstance(plan, dict) else None
    if ft is None:
        return {}
    if not isinstance(ft, dict):
        _warn(log, "", ft, "a set of keys (" + ", ".join(FT_KEYS) + ")")
        return {}
    out = {}
    for k0 in sorted(ft, key=lambda k: (k not in FT_ALIAS, str(k))):   # (a first name before its key: the key's own value wins)
        v, k, bad = ft[k0], FT_ALIAS.get(k0, k0), None
        if k == "limits":
            v2 = "small" if v == "caption" else v          # ("caption": its first name)
            if v2 in LIMITS:
                out["limits"] = v2
            else:
                bad = " / ".join(LIMITS)
        elif k in ("bare", "caps"):
            if isinstance(v, bool):
                out[k] = v
            else:
                bad = "true / false"
        elif k == "plate":
            if v in PLATES:
                out["plate"] = v
            elif _hex(v):                                  # (a colour: a box plate in it)
                out["plate"], out["plate_colour"] = "box", _hex(v)
            else:
                bad = " / ".join(PLATES) + " (or a #RRGGBB colour)"
        elif k == "number":
            m = re.fullmatch(r"count:(\d+(?:\.\d+)?)", v.strip()) if isinstance(v, str) else None
            if k0 == "count_s":                            # (its first name: the count's seconds)
                if _num(v, *COUNT) is not None:
                    out["count"] = float(v)
                else:
                    bad = f"{COUNT[0]:g}-{COUNT[1]:g} s"
            elif v in NUMBERS:
                out["number"] = v
            elif m and COUNT[0] <= float(m.group(1)) <= COUNT[1]:
                out["number"], out["count"] = "count", float(m.group(1))
            else:
                bad = " / ".join(NUMBERS) + f" / count:<{COUNT[0]:g}-{COUNT[1]:g}>"
        elif k == "entrance":
            m = re.fullmatch(r"typed:(\d+(?:\.\d+)?)", v.strip()) if isinstance(v, str) else None
            if v in ENTRANCES or v == "type":              # ("type": its first name)
                out["entrance"] = "type" if v in ("typed", "type") else v
            elif m and 8 <= float(m.group(1)) <= 60:
                out["entrance"], out["cps"] = "type", float(m.group(1))
            else:
                bad = " / ".join(ENTRANCES) + " / typed:<8-60>"
        elif k == "anchors":
            got = dict(out.get("anchors") or {})
            if k0 == "anchor":                             # (its first name: one side for every device)
                if v in ANCHORS:
                    got = {d: v for d in DEVICES}
                else:
                    bad = " / ".join(ANCHORS)
            elif isinstance(v, dict):
                for dk, dv in v.items():
                    if dk in DEVICES and dv in ANCHORS:
                        got[dk] = dv
                    else:
                        _warn(log, f"anchors {dk!r}", dv, f"{' / '.join(DEVICES)}: {' / '.join(ANCHORS)}")
            else:
                bad = "{" + " / ".join(DEVICES) + ": " + " / ".join(ANCHORS) + "}"
            if got:
                out["anchors"] = got
        elif k == "margin":
            if _num(v, 16, 160) is not None:
                out["margin"] = float(v)
            elif _num(v, 0.0084, 0.0833) is not None:      # (a share of the frame's width: its first form)
                out["margin"] = round(float(v) * 1920, 1)
            else:
                bad = "16-160 px"
        elif k == "lowest":
            if _num(v, 700, 1040) is not None:
                out["lowest"] = float(v)
            else:
                bad = "700-1040 px from the top"
        elif k == "furniture":
            if isinstance(v, list):
                boxes = []
                for b in v:
                    if (isinstance(b, (list, tuple)) and len(b) == 4 and all(_num(x, -4000, 4000) is not None for x in b)
                            and b[2] > 0 and b[3] > 0):
                        boxes.append((float(b[0]), float(b[1]), float(b[0]) + float(b[2]), float(b[1]) + float(b[3])))
                    else:
                        _warn(log, "furniture box", b, "[x, y, w, h] in px (w and h above 0)")
                out["furniture"] = boxes
            else:
                bad = "a list of [x, y, w, h] boxes"
        elif k == "rate":
            if _num(v, 0.05, 0.6) is not None:
                out["rate"] = float(v)
            else:
                bad = "0.05-0.6"
        elif k == "forms":
            if isinstance(v, list):
                fs = []
                for f in v:
                    f2 = f if f in EXTRA else next((x for x, full in EXTRA.items() if full == f), None)   # (a form's full name)
                    if f2:
                        fs.append(EXTRA[f2])
                    elif f not in NEUTRAL_FORMS:           # (a neutral form named: it is there anyway)
                        _warn(log, "forms item", f, " / ".join(EXTRA))
                out["forms"] = fs
            else:
                bad = "a list of " + " / ".join(EXTRA)
        elif k in ("ink", "accent", "grey", "plate_ink"):
            if _hex(v):
                out[k] = _hex(v)
            else:
                bad = "a #RRGGBB colour"
        elif k == "dim":
            if v == "none":
                out["dim"] = "none"
            elif _hex(v):
                out["dim"] = {"colour": _hex(v), "alpha": None}
            elif (isinstance(v, dict) and set(v) <= {"colour", "alpha"} and (v.get("colour") is None or _hex(v.get("colour")))
                  and (v.get("alpha") is None or _num(v.get("alpha"), 0, 0.9) is not None)):
                out["dim"] = {"colour": _hex(v.get("colour")), "alpha": _num(v.get("alpha"), 0, 0.9)}
            else:
                bad = "none / a #RRGGBB colour / {colour, alpha 0-0.9}"
        elif k == "type":
            if isinstance(v, dict) and v and set(v) <= {"d", "l", "t", "n"}:
                out["type"] = v
            else:
                bad = "{d / l / t / n: {file, wt}}"
        elif k in ("track", "label_track"):
            if _num(v, 0, 0.4) is not None:
                out[k] = float(v)
            else:
                bad = "0-0.4 em"
        elif k == "lands":
            from studio import stylekeys as SK
            lv = SK.lands_for(v, "footage_text", log=lambda *_a, **_k: None)
            if lv is SK.MISSING:
                bad = "word / cut / seconds after the cut (0-5)"
            else:
                out["lands"] = lv
        elif k in _ONE_OF:
            if v in _ONE_OF[k]:
                out[k] = v
            else:
                bad = " / ".join(_ONE_OF[k])
        elif k == "bed":
            pass                                       # (step 2b's bed slot: studio/footbed.slot reads it and says its own WARNING)
        elif k == "cross" and _cross():
            pass                                       # (step 2c's slot: studio/footcross reads it and says its own WARNING; off: unused)
        else:
            _say(log, f"[footdesign] WARNING the style's \"footage_text\" key {k0!r} is not one of its keys ({', '.join(FT_KEYS)}; its "
                      f"skin: {', '.join(FT_SKIN)}) - left out (the neutral's)")
        if bad:
            _warn(log, k0, v, bad)
    return out


def profile(plan, log=None):
    """the member's profile for text on footage -> {"palette", "type", "stage", "edge", "tempo", "limits", "budget", "ban", "from",
    "kind"}: each value from the style's filed "footage_text" (filed: its contract, _filed), its own look (style: photofx.style_look -
    never a house theme's, whose look is the template's own: the neutral there) / its plan (plan) or the neutral (neutral) - never a
    house constant; "from" says where each value came from (the record's "src", the report)"""
    fl = _filed(plan, log)
    lk = _look(plan)
    if lk.get("err"):                                  # (photofx's reader failed - never silently: the neutral, said)
        _say(log, f"[footdesign] WARNING the style's own look could not be read ({lk['err']}) - its text on footage takes the neutral")
    v = (lk.get("v") or {}) if lk.get("kind") != "house" else {}
    skin = v.get("skin") if isinstance(v.get("skin"), dict) else {}
    inks = v.get("ink") if isinstance(v.get("ink"), list) else []
    face = v.get("face") if isinstance(v.get("face"), dict) else {}
    shape = v.get("shape") if isinstance(v.get("shape"), dict) else {}
    move = v.get("move") if isinstance(v.get("move"), dict) else {}
    da = plan.get("da") if isinstance(plan.get("da"), dict) else {}
    src = {}

    def pick(key, *cands):
        for val, fr in cands:
            if val is not None and val != "" and val != []:
                src[key] = fr
                return val
        src[key] = "neutral"
        return None
    pal = {"ink": pick("palette.ink", (fl.get("ink"), "filed"), (_hex(skin.get("ink")), "style"),
                       (_hex(inks[2]) if len(inks) > 2 else None, "style"), (_hex(da.get("text")), "plan")) or "#FFFFFF"}
    pal["accent"] = pick("palette.accent", (fl.get("accent"), "filed"), (_hex(skin.get("accent")), "style"),
                         (_hex(inks[0]) if inks else None, "style"), (_hex(da.get("accent")), "plan"))
    pal["grey"] = pick("palette.grey", (fl.get("grey"), "filed"))
    if fl.get("plate") == "none":
        pal["plate"] = None
        src["palette.plate"] = "filed"
    else:
        pal["plate"] = pick("palette.plate", (fl.get("plate_colour"), "filed"), (_hex(skin.get("plate")), "style"),
                            (_hex(da.get("background")), "plan")) or "#111111"
    pin = pick("palette.plate_ink", (fl.get("plate_ink"), "filed"), (_hex(skin.get("plate_ink")), "style"))
    if pin is None and pal["plate"]:                   # (the neutral plate's ink: the ink where it reads on the plate, else white or
        from studio import footdesign_draw as D        #  near-black, whichever reads)
        L = D.lum(pal["plate"])
        pin = pal["ink"] if D.ratio(D.lum(pal["ink"]), L) >= 4.5 else max(("#FFFFFF", "#111111"), key=lambda c: D.ratio(D.lum(c), L))
    pal["plate_ink"] = pin or pal["ink"]
    dim = fl.get("dim")
    if dim == "none":
        pal["dim"] = None
        src["palette.dim"] = "filed"
    else:
        pal["dim"] = pick("palette.dim", ((dim or {}).get("colour"), "filed"), (_hex(skin.get("dim")), "style")) or "#000000"
    ft = fl.get("type") or {}
    ty = {}
    for role, alt in (("d", "d"), ("l", "t"), ("t", "t"), ("n", "d")):
        got = _filed_face(ft.get(role)) or (_filed_face(ft.get("d")) if role == "n" else None)
        if got:
            ty[role] = got
            src[f"type.{role}"] = "filed"
        elif isinstance(face.get(alt), dict) and face[alt].get("fam") and face[alt].get("file"):
            ty[role] = {"fam": str(face[alt]["fam"]), "file": str(face[alt]["file"]), "wt": int(face[alt].get("wt") or 400), "decl": False}
            src[f"type.{role}"] = "style"
        else:
            f_, w_ = NEUTRAL_FACE["d" if role == "n" else role]
            ty[role] = {"fam": "fdN", "file": f_, "wt": w_, "decl": True}
            src[f"type.{role}"] = "neutral"
    ty["case"] = pick("type.case", ("upper" if fl.get("caps") is True else None, "filed"), (fl.get("case"), "filed")) or "sentence"
    ty["label_case"] = pick("type.label_case", (fl.get("label_case"), "filed")) or ty["case"]
    ty["track"] = float(pick("type.track", (fl.get("track"), "filed")) or 0.0)
    ty["label_track"] = float(pick("type.label_track", (fl.get("label_track"), "filed")) or 0.0)
    ty["marks"] = pick("type.marks", (fl.get("marks"), "filed")) or "squares"
    stage = {"bare": fl.get("bare") is True, "dim_min": float((dim or {}).get("alpha") or 0.0) if isinstance(dim, dict) else 0.0}
    src["stage.bare"] = "filed" if "bare" in fl else "neutral"
    edge = {"corner": pick("edge.corner", (fl.get("corner"), "filed"), (shape.get("corner"), "style")) or "soft",
            "border": pick("edge.border", (fl.get("border"), "filed"), (shape.get("border"), "style")) or "none",
            "shadow": pick("edge.shadow", (fl.get("shadow"), "filed"), (shape.get("shadow"), "style")) or "none",
            "plate": pick("edge.plate", (fl.get("plate"), "filed")) or "box"}
    from studio import stylekeys as SK
    lands, by = fl.get("lands"), {}
    if lands is not None:
        src["tempo.lands"] = "filed"
    else:
        for typ in GENERIC:                            # (the plan's "lands" for each of the four overlay types it redraws)
            lv = SK.lands_for(plan.get("lands"), typ, log=lambda *_a, **_k: None)
            if lv is not SK.MISSING:
                by[KIND[typ]] = lv
        lands = SK.lands_for(plan.get("lands"), "footage_text", log=lambda *_a, **_k: None)
        lands = "word" if lands is SK.MISSING else lands
        src["tempo.lands"] = "plan" if by or plan.get("lands") is not None else "neutral"
    tempo = {"lands": lands, "lands_by": by, "lead": LEAD,
             "in": PACE.get(pick("tempo.pace", (fl.get("pace"), "filed"), (move.get("pace"), "style")) or "", 0.4),
             "ease": EASE.get(pick("tempo.ease", (fl.get("ease"), "filed"), (move.get("ease"), "style")) or "", "power2.out"),
             "way": pick("tempo.way", (fl.get("entrance"), "filed"), (move.get("way") if move.get("way") in WAYS else None, "style")) or "rise",
             "cps": float(fl.get("cps") or 26.0),
             "number": pick("tempo.number", (fl.get("number"), "filed")) or "count",
             "count": float(pick("tempo.count", (fl.get("count"), "filed")) or 1.0),
             "exit": pick("tempo.exit", (fl.get("exit"), "filed"))}     # (None / "fade": a 0.25 s fade; "cut": none when it leaves on its cut)
    caps_on = plan.get("captions", True) is not False
    captions = pick("limits.captions", (fl.get("captions"), "filed")) or "keep"
    lowest = float(pick("limits.lowest", (fl.get("lowest"), "filed")) or 860.0)
    if caps_on and captions != "one":                  # (never under the subtitles while they run)
        lowest = min(lowest, 860.0)
    limits = {"limit": pick("limits.limit", (fl.get("limits"), "filed")) or "full",
              "margin": float(pick("limits.margin", (fl.get("margin"), "filed")) or 40.0),
              "anchors": dict(pick("limits.anchors", (fl.get("anchors"), "filed")) or {}),
              "furniture": list(fl.get("furniture") or []), "lowest": lowest, "captions": captions}
    src["limits.furniture"] = "filed" if limits["furniture"] else "neutral"
    extra = list(pick("budget.forms", (fl.get("forms") or None, "filed")) or [])
    rate = fl.get("rate")
    if rate is not None and rate > CEIL + 1e-9 and not extra:
        _say(log, f"[footdesign] WARNING the style's \"footage_text\" rate {rate:g} is above one shot in three but it files no form of its "
                  f"own (its signature device): at most one in three")
    budget = {"forms": list(NEUTRAL_FORMS) + [f for f in extra if f not in NEUTRAL_FORMS], "extra": extra,
              "num": next((f for f in extra if f in ("corner_stat", "stat_strap", "stat_line")), "count_up"),
              "rate": float(pick("budget.rate", (rate, "filed")) or RATE), "filed_rate": rate is not None}
    return {"palette": pal, "type": ty, "stage": stage, "edge": edge, "tempo": tempo, "limits": limits, "budget": budget,
            "ban": [k for k in lk.get("ban") or () if isinstance(k, str)], "from": src, "kind": lk.get("kind") or "neutral"}


SLOT_WORD = {"palette": "colours", "type": "type", "stage": "backing", "edge": "edges", "tempo": "timing", "limits": "places",
             "budget": "how often"}
FROM_WORD = {"filed": "the style's footage text", "style": "the style's own look", "plan": "the plan", "neutral": "the neutral"}


def plain_from(prof):
    """from_line in plain words for the build log ('colours from the style's own look, timing from the plan + the neutral, ...') -
    the record keeps from_line's own words"""
    by = {}
    for k, fr in sorted((prof.get("from") or {}).items()):
        by.setdefault(k.split(".")[0], []).append(fr)
    return ", ".join(f"{SLOT_WORD.get(slot, slot)} from {' + '.join(FROM_WORD.get(x, x) for x in sorted(set(v), key=v.index))}"
                     for slot, v in by.items())


def from_line(prof):
    """the profile's sources in one line: each slot -> where its values came from (filed / style / plan / neutral)"""
    by = {}
    for k, fr in sorted((prof.get("from") or {}).items()):
        by.setdefault(k.split(".")[0], []).append(fr)
    return ", ".join(f"{slot} {'+'.join(sorted(set(v), key=v.index))}" for slot, v in by.items())


# ------------------------------------------------------------------ words: when a thing is said, where its sentence ends
def _norm(w):
    return str(w or "").strip(_PUNCT + " ").lower()


def _find(words, term, t0, t1):
    """the first word from t0 (-0.01) up to t1 that starts with the term (case and edge punctuation ignored) -> its start, or None"""
    term = _norm(term)
    if not term:
        return None
    for x in words:
        s = float(x.get("s", 0))
        if s >= t1:
            break
        if s >= t0 - 0.01 and _norm(x.get("w")).startswith(term):
            return s
    return None


def _whole(v):
    """a number's whole part as digits ("2,400" / 2400 / "$2,400.50" -> "2400")"""
    return re.sub(r"\D", "", str(v).strip().split(".")[0])


def _find_num(words, value, t0, t1):
    """when the stat's value is said over the shot: the first word whose whole part is the value's -> its start, or None"""
    want = _whole(value)
    if not want:
        return None
    for x in words:
        s = float(x.get("s", 0))
        if s >= t1:
            break
        if s >= t0 - 0.01 and re.search(r"\d", str(x.get("w"))) and _whole(str(x.get("w")).strip(_PUNCT)) == want:
            return s
    return None


def _sent_end(words, t):
    """the end of the sentence being said at time t (a word ending . ! ? closes it; a sentence is 40 words at the most) -> its last
    word's end; None without words"""
    if not words:
        return None
    i = next((k for k, x in enumerate(words) if float(x.get("e", 0)) >= t), len(words) - 1)
    for x in words[i:i + SENT_MAX]:
        if str(x.get("w") or "").rstrip("\"')”’").endswith((".", "!", "?")):
            return float(x.get("e", 0))
    return float(words[min(i + SENT_MAX, len(words)) - 1].get("e", 0))


def _ov_on(o, st, se, words):
    """hf_build's ov_on: just before its word in the shot, else its "at" - never in the shot's first 0.2 s"""
    t = _find(words, o.get("at_word"), st, se) if o.get("at_word") else None
    try:
        at = float(o.get("at", 0.8))
    except (TypeError, ValueError):
        at = 0.8
    return max((t if t is not None else st + at + 0.12) - 0.12, st + FIRST)


# ------------------------------------------------------------------ CHOOSE (pixel-free)
def _fp(ov):
    return hashlib.sha1(json.dumps(ov, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]


def footage(s, r):
    """a footage clip of its own: a video source drawn full frame (stillmotion.layout_of: not an inset), not a card, a template, a
    web page, a held or a gameplay-HUD shot"""
    if not (isinstance(r, dict) and bool(r.get("file")) and r.get("kind", "video") == "video" and r.get("platform") != "web"
            and s.get("kind") not in ("card", "screenshot") and not isinstance(s.get("card"), dict) and not s.get("template")
            and not s.get("hud") and "_hold_by" not in s and not s.get("_backdrop")):
        return False
    from studio import stillmotion as SM
    return SM.layout_of(s, r) != "inset"


def _own_text(s):
    """the style's own text on a shot: a template, or an overlay of a type the design never takes (icons are not counted)"""
    return bool(s.get("template")) or any(isinstance(o, dict) and o.get("type") not in GENERIC + ("icon",) for o in s.get("overlays") or [])


def _form(kind, prof, seed=None, two=False):
    """the form a kind takes in this profile -> form or None (the profile shows no such text on its footage). The neutral's forms
    (count-up, name + role, caps pill, list panel, tag pair) and the ones it files ("forms": corner, strap, line, check, pair): the
    video's ONE number form (the first of corner / strap / line it files, else the count-up), a checklist for a list where it files
    "check", two tags as a pair. Its limits: none - nothing; small - caption size only: a number only as a stat line ("line" filed),
    a name label, a pill only where it files its plate, no list, no pair"""
    lim = prof["limits"]["limit"]
    forms = prof["budget"]["forms"]
    if lim == "none":
        return None
    if kind == "number":
        if lim == "small":
            return "stat_line" if "stat_line" in forms else None
        return prof["budget"]["num"]
    if kind == "name":
        return "name_role"
    if kind == "tag":
        if lim == "small":
            return "caps_pill" if prof["from"].get("edge.plate") == "filed" and prof["palette"].get("plate") else None
        return "tag_pair" if two and "tag_pair" in forms else "caps_pill"
    if kind == "list":
        if lim == "small":
            return None
        return "checklist" if "checklist" in forms else "list_panel"
    return None


def _life(kind, form, st, se, t_w, words, prof, items=None, whole=False):
    """(a, b, why) - when the element comes on and leaves (absolute s): the profile's anchor (its word with the 0.25 s lead - a
    number that counts comes on its count's length before its word, the count ending on it -, the cut, a set delay after it), never
    in the shot's first 0.2 s; it leaves within 1 s of its sentence's end, a label, a number, a pill or a pair after 2-4 s, a list
    once its last row has been seen - inside its own shot (its cut - 0.04 s): an element that would leave within 0.3 s of its cut
    leaves WITH the cut"""
    la = (prof["tempo"].get("lands_by") or {}).get(kind, prof["tempo"]["lands"])
    lead = LEAD                                        # (a number that counts ENDS its count on its word: it comes on its count before it)
    if kind == "number" and not whole and prof["tempo"]["number"] != "whole" and form != "stat_strap":
        lead = max(LEAD, float(prof["tempo"]["count"]) + 0.05)
    if la == "word":
        a = t_w - lead
    elif la == "cut":
        a = st + FIRST
    else:
        a = min(st + max(float(la), FIRST), max(t_w - lead, st + FIRST))
    a = max(a, st + FIRST)
    if kind == "list":
        last = max(items or [t_w])
        b = min(max(last + 1.0, (_sent_end(words, last) or last) + TAIL, a + LIFE[0]), a + 10.0)
    else:                                              # (2-4 s, and never more than 1 s after its sentence's end)
        e_s = _sent_end(words, t_w) or t_w
        b = min(max(e_s + TAIL, a + LIFE[0]), a + LIFE[1], e_s + 1.0)
    cut = se - CUT_GAP
    b = min(b, cut)
    if b >= cut - ON_CUT:                              # (it would leave just before the cut: it leaves with it)
        b = cut
    if b - a < MIN_LIFE - 1e-6:
        return None, None, "too short in its own shot"
    if kind == "list" and items and max(items) > b - 0.3:
        return None, None, "its items are said after its shot"
    return round(a, 3), round(b, 3), ""


def _count_window(a, b, t_w, count):
    """a number's count (absolute s) -> [c0, c1] ending on its word (c1 = the word + 0.1): its filed length; shorter (0.4 s at the
    least, over just after its word - COUNT_LATE at the most) when the word comes early; from its landing to its word (2 s at the
    most) when it lands long before its word - a start value is never held on screen. None: no room for a count in its life, or a
    word said too early for even the shortest count to end near it (release 2: it landed up to 0.6 s late) - the number arrives
    whole"""
    c1 = t_w + 0.1
    c0 = c1 - count
    if c0 < a + 0.15:                                  # (said early: a shorter count, at least 0.4 s)
        c0 = a + 0.15
        c1 = max(c1, c0 + COUNT[0])
        if c1 > t_w + COUNT_LATE + 1e-6:               # (said in the shot's first moments: no count ends near its word - it arrives whole)
            return None
    elif c0 > a + 0.5:                                 # (it lands at its cut or a set delay, long before its word: it counts from
        if c1 - (a + 0.15) > COUNT[1] + 1e-6:          #  its landing to its word - too long a wait: it arrives whole)
            return None
        c0 = a + 0.15
    if c1 > b - 0.3 + 1e-6:
        return None
    return [round(c0, 3), round(c1, 3)]


def _nkey(name):
    """a person's name as the one-label rule compares it"""
    return " ".join(str(name or "").split()).casefold()


def _photo_name(s):
    """the name a photo treatment's name tag shows on this shot ('' none)"""
    p = s.get("photofx")
    t = p.get("text") if isinstance(p, dict) and p.get("type") in ("nametag", "namebar") else None
    return _nkey(t.get("name")) if isinstance(t, dict) else ""


def _cands(shots, reg, plan, words, prof, seed, total, born=True):
    """every eligible footage shot's candidate device (or why it stays clean) -> (cands, bare, off, foot, shown). foot: [(id, start,
    the style's own text, long enough to carry a device)] of the footage shots; shown: {name: [times]} - the names on screen as
    planned (a planner lower third on a shot the design never takes, a photo treatment's name tag). A person's namings all stay
    candidates: choose() labels the first one its budget keeps. born=False (E1: the member's rules limit the graphics): no label
    born from the words - only the planner's overlays are candidates"""
    from studio import footdesign_draw as D
    ban_names = bool({"nametag", "namebar"} & set(prof.get("ban") or ()))
    lim = prof["limits"]["limit"]
    cands, bare, off, foot, shown = [], {}, {}, [], {}
    for i, s in enumerate(shots):
        if not isinstance(s, dict):
            continue
        sid = str(s.get("id"))
        r = reg.get(sid) if isinstance(reg, dict) else None
        st = float(s.get("start", 0)) if i else 0.0
        se = float(shots[i + 1]["start"]) if i + 1 < len(shots) else total
        if _photo_name(s):
            shown.setdefault(_photo_name(s), []).append(st)
        vid = bool(isinstance(r, dict) and r.get("file") and r.get("kind", "video") == "video" and s.get("kind") not in ("card", "screenshot"))
        own = _own_text(s)
        mine = vid and not own and footage(s, r)       # (the shots whose generic overlays the design takes or leaves out ...)
        if not mine:                                   # (... the others' lower thirds show as planned)
            for o in s.get("overlays") or []:
                if isinstance(o, dict) and o.get("type") == "lower_third" and str(o.get("text") or "").strip():
                    shown.setdefault(_nkey(o["text"]), []).append(_ov_on(o, st, se, words))
        if not vid:
            continue
        foot.append((sid, st, own, se - st >= 2.6))
        if not mine:
            continue
        ovs = [(k, o) for k, o in enumerate(s.get("overlays") or []) if isinstance(o, dict) and o.get("type") in GENERIC]
        if not ovs:
            got = None
            if lim != "none" and not ban_names and se - st >= FIRST + MIN_LIFE:
                try:
                    from studio import photofx as PX
                    got = PX.spoken_name(s, words, st, se)
                except Exception:                      # noqa: BLE001 - no name read: no label
                    got = None
            if got and not born:                       # (E1: the member's rules limit the graphics - nothing born from the words)
                bare[sid] = "the member's rules limit the graphics: no new label"
                continue
            if got:
                t_w = st + float(got[1])
                a, b, _w = _life("name", "name_role", st, se, t_w, words, prof)
                if a is not None:
                    cands.append({"sid": sid, "st": st, "kind": "name", "form": "name_role", "ks": [], "type": "spoken_name", "fp": "",
                                  "a": a, "b": b, "w": t_w, "tx": {"n": str(got[0]), "r": ""}, "prio": 3, "nm": _nkey(got[0]),
                                  "why": "the narrator names the person its search names"})
                    continue
            bare[sid] = "the line names nothing to label" if lim != "none" else "the profile shows no text on its footage"
            continue
        if lim == "none":
            off[sid] = [[k, o["type"], "the profile shows no text on its footage"] for k, o in ovs]
            bare[sid] = "the profile shows no text on its footage"
            continue
        by = {}
        for k, o in ovs:
            by.setdefault(KIND[o["type"]], []).append((k, o))
        dev, why_none = None, []
        for kind in ("number", "name", "list", "tag"):
            if kind not in by:
                continue
            k0, o0 = by[kind][0]
            form = _form(kind, prof, seed, two=kind == "tag" and len(by[kind]) >= 2)
            if form is None:
                why_none.append("the profile shows only a small caption on its footage" if lim == "small" and kind != "name"
                                else f"the profile shows no {kind} on its footage")
                continue
            items, t2, whole, nm, year = None, None, False, "", False
            if kind == "number":
                t_w = _find_num(words, o0.get("value"), st, se)
                if t_w is None and o0.get("at_word"):
                    t_w = _find(words, o0.get("at_word"), st, se)
                said = t_w is not None
                t_w = t_w if said else _ov_on(o0, st, se, words) + 0.12
                tx = {"v": o0.get("value"), "u": str(o0.get("unit") or ""), "l": str(o0.get("label") or "")}
                said_w = next((x.get("w") for x in words if said and float(x.get("s", 0)) == t_w), None) or o0.get("at_word")
                year = D.is_year(tx, said_w)           # (a year shows whole, ungrouped - it may roll, it never counts up)
                whole = form == "stat_strap" or prof["tempo"]["number"] == "whole" or (year and prof["tempo"]["number"] != "roll")
                prio = 3 if said else 1
                why = "a number the narrator says over its picture" if said else "the planner's number (not said over this shot)"
            elif kind == "name":
                nm = str(o0.get("text") or "").strip()
                if not nm:
                    why_none.append("a name label with no name")
                    continue
                t_w = _find(words, o0.get("at_word"), st, se) if o0.get("at_word") else None
                t_w = t_w if t_w is not None else _find(words, nm.split()[0], st, se)
                t_w = t_w if t_w is not None else _ov_on(o0, st, se, words) + 0.12
                tx = {"n": nm, "r": str(o0.get("kicker") or "").strip()}
                prio, why = 3, "the planner's name / role label on its person's clip"
            elif kind == "list":
                its = [it for it in o0.get("items") or [] if isinstance(it, dict) and str(it.get("text") or "").strip()]
                if not 2 <= len(its) <= 6:
                    why_none.append("a list of fewer than 2 or more than 6 items")
                    continue
                t0 = _ov_on(o0, st, se, words)
                items = [(_find(words, it.get("at_word"), t0 - 0.2, se) if it.get("at_word") else None) for it in its]
                if any(x is None for x in items):
                    items = [t0 + 0.3 + q * 0.6 for q in range(len(its))]
                t_w = min(t0 + 0.12, min(items))
                tx = {"k": str(o0.get("kicker") or "").strip(), "it": [str(it["text"]).strip() for it in its]}
                prio, why = 2, "the planner's list, a row on each word"
            else:
                tags = by["tag"][:2] if form == "tag_pair" else by["tag"][:1]
                txts = [str(o.get("text") or "").strip() for _k, o in tags]
                if any(not t or len(t.split()) > 4 for t in txts):
                    why_none.append("a tag of more than 4 words")
                    continue
                t_w = _find(words, tags[0][1].get("at_word") or txts[0].split()[0], st, se)
                t_w = t_w if t_w is not None else _ov_on(tags[0][1], st, se, words) + 0.12
                tx = {"t": txts[0]}
                if form == "tag_pair":
                    tx["t2"] = txts[1]
                    t2 = _find(words, tags[1][1].get("at_word") or txts[1].split()[0], t_w + 0.05, se)
                prio, why = 1, "the planner's tag" + (" pair" if form == "tag_pair" else "")
            if t_w >= se - MIN_LIFE:
                why_none.append(f"its {kind} is said too late in its shot")
                continue
            a, b, why_l = _life(kind, form, st, se, t_w, words, prof, items, whole=whole)
            cw = None
            if a is not None and kind == "number" and not whole:
                cw = _count_window(a, b, t_w, float(prof["tempo"]["count"]))
                if cw is None:                         # (no room for its count: it arrives whole, on its word)
                    whole = True
                    a, b, why_l = _life(kind, form, st, se, t_w, words, prof, items, whole=True)
            if a is None:
                why_none.append(why_l)
                continue
            ks = [k for k, _o in (by["tag"][:2] if form == "tag_pair" else by["tag"][:1])] if kind == "tag" else [k0]
            dev = {"sid": sid, "st": st, "kind": kind, "form": form, "ks": ks, "type": o0["type"], "a": a, "b": b, "w": t_w, "tx": tx,
                   "prio": prio, "why": why, "fp": "|".join(_fp(s["overlays"][k]) for k in ks)}
            if kind == "number":
                dev["year"] = year
                if cw:
                    dev["c"] = cw
                else:
                    dev["whole"] = True
            if kind == "list":
                dev["items"] = [round(x, 3) for x in items]
            if form == "tag_pair":
                dev["t2"] = round(min(max(t2 if t2 is not None else a + 0.45, a + 0.3), b - 0.8), 3)
            if kind == "name":
                dev["nm"] = _nkey(nm)
            break
        if dev is None:
            why0 = (why_none or ["nothing of it fits the profile"])[0]
            done = {x[0] for x in off.get(sid, [])}
            off.setdefault(sid, []).extend([k, o["type"], why0] for k, o in ovs if k not in done)
            bare[sid] = why0
            continue
        done = {x[0] for x in off.get(sid, [])}
        off.setdefault(sid, []).extend([k, o["type"], "one device a shot"] for k, o in ovs if k not in dev["ks"] and k not in done)
        cands.append(dev)
    return cands, bare, off, foot, shown


KEPT = " - kept as planned"
STYLE_WHY = "the profile shows "                       # (an off-code of the style's own limits / forms: _cands, _form)


def thinning(prof, root=None):
    """(fix round 2026-12-08, the orchestrator's D2 + E1) may 2a leave a planned overlay OUT? True only when the style files its own
    footage_text rate (the profile's budget "filed_rate"). Else (the neutral budget) 2a only redraws what it can: every planned
    overlay it does not redraw plays exactly as the planner placed it - on Style catalog / Video Reaper requests the style decides
    the graphics' density, and the member's own rules were the planner's to follow (member_rules(): they stop what 2a / 2b / 2c ADD,
    never take a planned overlay away). root: kept for the callers, not read"""
    return bool(((prof or {}).get("budget") or {}).get("filed_rate"))


# (E1) the member's words that forbid text on the video - narrow on purpose: 'no captions' / 'no subtitles' (the subtitles, another
# thing), 'no text-to-speech', 'no stock footage', 'no filler', 'no music' never match; 'no graphics / animations / overlays / effects'
# is density.parse_rules' own (max_graphics_pct 0). (fix round 4 of 2026-12-08, review1c) a lead word - no / never / don't / do not /
# without / avoid - then at most 25 characters inside ONE clause (no , . ; ! ? or digit between; never through but / except / only /
# unless / more / than / too / many / much / every / forget / fewer / less / over / music / sound / sfx / voice / stock / footage):
# "don't put text on the clips", 'Never put any text on my clips', 'Avoid text on clips', 'No captions or text', 'without any text'
# forbid; 'no captions' / 'no subtitles' alone, 'Never more than 3 graphics', 'No stock footage, text is fine' do not. Another
# wording or language ('No txt', 'Zero text', 'No words on screen', French ...): Claude sets the record's "gen" 0 (the make-video skill)
_LEAD = r"\b(?:no|never|don[’']?t|do\s+not|without|avoid)\b"
_GAP = (r"(?:(?!\b(?:but|except|only|unless|more|than|too|many|much|every|forget|fewer|less|over|music|sounds?|sfx|voice|stock|"
        r"footage)\b)[^.;,!?\n\d]){0,25}?")
NO_TEXT = re.compile(_LEAD + _GAP + r"\b(?:on[- ]?screen\s+(?:text|labels?|titles?)|texts?|labels?|lower[- ]?thirds?|name\s+(?:tags?|labels?)"
                     r"|titles?\s+on\s+(?:the\s+)?(?:screen|clips?|footage|video))\b(?![-\s]*to[-\s]*speech)", re.I)
# (fix round 4) the same lead words for graphics: 'without graphics', "I don't want any graphics", 'Never add animations', 'avoid
# overlays' forbid (density.parse_rules reads only 'no <graphics word>'); a plural or 'any <word>' - 'never a graphic every second'
# (the old default's own words) stays a limit
NO_GFX = re.compile(_LEAD + _GAP + r"\b(?:(?:motion\s+)?graphics|animations|overlays|any\s+(?:graphic|animation|overlay))\b", re.I)
# (fix round 3 of 2026-12-08) the common English wordings that LIMIT graphics or text without a number density.parse_rules reads:
# minimal / fewer / few / less / not too many / only a few + graphics / animations / overlays / text / labels / effects, and
# 'graphics only as accents' - narrow on purpose: 'fewer cuts', 'less music', 'minimal b-roll', 'few stock clips', 'fewer sound
# effects' and 'add a few graphics' never match (another wording or language: Claude sets the record's "gen" 0 - the make-video skill)
LIMIT_WORDS = re.compile(r"(?:\b(?:minimal|fewer|less|not\s+too\s+many|(?:only|just)\s+a\s+few)|(?<!\ba )\bfew)\s+"
                         r"(?:(?:on[- ]?screen|animated|motion)\s+)?(?:graphics?|animations?|overlays?|text|labels?|effects?)\b"
                         r"|\b(?:graphics?|animations?|overlays?)\s+only\s+as\s+(?:an?\s+)?accents?\b", re.I)
RULES_FORBID = {"graphics": "the member's rules ask for no graphics", "text": "the member's rules ask for no text on clips"}
RULES_LIMIT = ("the member's rules limit the graphics: only the planner's overlays are redrawn (no label from the words, no bed, no "
               "crossing), nothing is left out")
TASTE_FORBID = {"graphics": "the member's taste (a remembered line) asks for no graphics",
                "text": "the member's taste (a remembered line) asks for no text on clips"}
TASTE_LIMIT = ("the member's taste (a remembered line) limits the graphics: only the planner's overlays are redrawn (no label from the "
               "words, no bed, no crossing), nothing is left out")


def member_rules(root):
    """(E1, CLAUDE.md "Member rules": the member's rules beat the style defaults) the member's own rules for this video, read as
    density reads them (density._rules_text: rules.txt / job.json, a sub-project or a render part reads its parent's; the page's old
    pre-filled b-roll-first default = no rules) -> ("forbid", why): no graphics (parse_rules' max_graphics_pct 0) or no text on clips
    (NO_TEXT) - the design on the footage stands down for the video, every planned overlay as planned; ("limit", why): any other
    graphics rule (a share, a gap, or a LIMIT_WORDS wording: 'minimal graphics', 'fewer animations') - 2a / 2b / 2c add nothing (only the planner's overlays are redrawn, at their place) and leave
    nothing out; (None, "") - no rules, or none about graphics. (fix round 4, review1c) the request's rules give no mode: the video's
    TASTE lines (Reaper Intelligence: the ones its graphics agents get, _taste_lines) are read the same way - the request's own rules
    win when they give a mode. A wording the reader does not catch: Claude sets the record's "gen" 0 before the build (the make-video
    skill)"""
    if not root:
        return None, ""
    try:
        from studio import density as DN
        from app.reqtool import is_default_rules
        txt = DN._rules_text(str(root)).strip()
        if txt and is_default_rules(txt):
            txt = ""
    except Exception:                                  # noqa: BLE001 - no rules read: none (the planner followed them)
        txt = ""
    m = _rules_mode(txt, RULES_FORBID, RULES_LIMIT) if txt else (None, "")
    if m[0]:
        return m
    tl = _taste_lines(root)
    return _rules_mode(tl, TASTE_FORBID, TASTE_LIMIT) if tl else (None, "")


def _rules_mode(txt, forbid, limit):
    """the member's words (rules or taste lines) -> ("forbid", why) / ("limit", why) / (None, "") - member_rules' readers"""
    try:
        from studio import density as DN
        got = DN.parse_rules(txt)
    except Exception:                                  # noqa: BLE001
        got = {}
    if got.get("max_graphics_pct") == 0 or NO_GFX.search(txt):
        return "forbid", forbid["graphics"]
    if NO_TEXT.search(txt):
        return "forbid", forbid["text"]
    if got or LIMIT_WORDS.search(txt):
        return "limit", limit
    return None, ""


def _taste_lines(root):
    """(fix round 4, review1c) the member's remembered taste lines this video's graphics agents get (studio.taste.block(slug,
    "graphics"): its snapshot, or what it would take now) as plain text, the header and the 'general' note left out - "" when taste
    is off, none reaches the video or anything fails (a broken taste store = no taste, never a dead build). READ ONLY: write=False,
    record=False - no snapshot written, nothing noted for done's TASTE APPLIED. A render part (projects/<slug>_p<k>, no job.json of
    its own) reads its video's"""
    try:
        from studio import taste as TS
        d = os.path.abspath(str(root))
        name = os.path.basename(d)
        m = re.fullmatch(r"(.+)_p\d+", name)
        if m and not os.path.isfile(os.path.join(d, "job.json")) and os.path.isdir(os.path.join(os.path.dirname(d), m.group(1))):
            name, d = m.group(1), os.path.join(os.path.dirname(d), m.group(1))
        tb = TS.block(name, "graphics", root=d, write=False, record=False)
        rows = str(tb or "").splitlines()[1:]
        return "\n".join(re.sub(r"^\s*-\s*\w+:\s*", "", r.replace(TS.GENERAL, "")) for r in rows).strip()   # (the area word left out)
    except Exception:                                  # noqa: BLE001 - a broken taste store: no taste
        return ""


def choose(shots, reg, plan, words, prof, seed, fixed=None, total=None, log=None, thin=True, born=True):
    """the picks over the WHOLE video, pixel-free -> (picks {id: {"d": device, "off": [[k, type, why]]}}, bare {id: why}, counts).
    A device: kind, form, ks (the planner's overlays it takes), type, fp (their fingerprint), a / b / w (on, off, its word: seconds
    from the shot's start), tx (its words), c (a count's window) or whole (a number that arrives whole), items (a list's rows), t2 (a
    pair's second tag), why. The budget: the style's own text and the built parts' picks (fixed = {id: pick}, render_parts --only:
    kept byte for byte) count first; the hook (its first 40 s) in beats - one device a shot, 6 s apart in a fast style, 12 s in a
    calm one, one shot in three at most; after it about one footage shot in five (round(0.2 N)), never more than one in three
    (floor(N / 3)) - a filed rate r: round(r N), never above ceil(r N), and above one in three only where the profile files a form of
    its own (its signature device); never two labelled footage shots side by side; numbers 45 s
    apart; one label per person a video: a person's namings are tried in time order - the first one the budget keeps is labelled,
    a naming the budget drops leaves the next one free.
    thin (thinning(): the callers in this module pass it; True = the rules above as they stand): False = the neutral budget leaves
    NOTHING out - every overlay a rule would turn off (its reason code whatever: the budget, numbers apart, named before, the
    ceiling, too short, one device a shot ...) goes to the pick's "kept" ([k, type, why]) and plays as planned; a shot whose planned
    overlays 2a cannot take whole (one device a shot) gets no device at all; a kept name label counts as shown (one label a person).
    Only what the style's own limits never show ("the profile shows ...": a filed / its look's limits or forms) stays off.
    born (E1, member_rules() "limit"): False = no label born from the words (_cands)"""
    words = [w for w in (words or []) if isinstance(w, dict)]
    shots = [s for s in shots or [] if isinstance(s, dict)]
    if total is None:
        total = max([float(w.get("e", 0)) + 0.4 for w in words[-1:]] + [float(shots[-1].get("start", 0)) + 3.0 if shots else 0.0])
    fixed = fixed or {}
    cands, bare, off, foot, shown = _cands(shots, reg, plan, words, prof, seed, total, born=born)
    if not thin:                                       # (D2) a shot 2a cannot take whole keeps all its planned overlays: no device
        lim = prof["limits"]["limit"]
        whole = []
        for c in cands:
            xs = off.get(c["sid"], [])
            oth = []
            for x in xs:
                if len(x) >= 3 and x[2] == "one device a shot":
                    kd = KIND.get(str(x[1]))
                    if kd and _form(kd, prof) is None:  # (a kind the style's own limits never show: its decision, still off)
                        x[2] = ("the profile shows only a small caption on its footage" if lim == "small" and kd != "name"
                                else f"the profile shows no {kd} on its footage")
                    else:
                        oth.append(x)
            if oth:
                done = {x[0] for x in xs}
                xs.extend([k, c["type"], "one device a shot"] for k in c["ks"] if k not in done)
                bare[c["sid"]] = "one device a shot"
                if c["kind"] == "name" and c["ks"]:
                    shown.setdefault(c["nm"], []).append(c["a"])
            else:
                whole.append(c)
        cands = whole
    order = {sid: n for n, (sid, _st, _own, _ok) in enumerate(foot)}
    hook = {sid for sid, st, _o, ok_ in foot if st < HOOK_S and ok_}
    after = {sid for sid, st, _o, ok_ in foot if st >= HOOK_S and ok_}
    lab = {sid for sid, _st, own, _ok in foot if own}
    lab_form = {sid: None for sid in lab}              # (the form each labelled shot shows: a filed rate above one in three is for the
    #                                                    profile's own form only - every other device stays within one in three)
    starts = {str(s.get("id")): (float(s.get("start", 0)) if i else 0.0) for i, s in enumerate(shots)}
    picks, named, beats, nums = {}, set(), [], []
    for sid, p in fixed.items():                       # (the built parts' picks: as their pages play them)
        if not isinstance(p, dict):
            continue
        picks[str(sid)] = json.loads(json.dumps(p))
        d = p.get("d")
        if isinstance(d, dict):
            lab.add(str(sid))
            lab_form[str(sid)] = d.get("form")
            t0 = starts.get(str(sid), 0.0)
            if d.get("kind") == "number":
                nums.append(t0 + float(d.get("w") or 0))
            if d.get("kind") == "name":
                named.add(_nkey((d.get("tx") or {}).get("n")))
            if t0 < HOOK_S:
                beats.append(t0 + float(d.get("a") or 0))
    lens = sorted(float(shots[i + 1]["start"]) - starts[str(s.get("id"))] for i, s in enumerate(shots[:-1]))
    med = (lens[len(lens) // 2] if len(lens) % 2 else (lens[len(lens) // 2 - 1] + lens[len(lens) // 2]) / 2) if lens else 5.0
    beat = BEAT[0] if med < 3.0 else BEAT[1]
    rate, n_a = prof["budget"]["rate"], len(after)
    target = int(math.floor(n_a * rate + 0.5))
    ceiling = int(math.floor(n_a * CEIL + 1e-9))       # (one in three; a filed rate: ceil(r N) - above one in three only for the
    if prof["budget"].get("filed_rate"):               #  signature device of a profile that files a form of its own)
        ceiling = int(math.ceil(n_a * rate - 1e-9)) if prof["budget"].get("extra") else min(int(math.ceil(n_a * rate - 1e-9)), ceiling)
    cap_a, cap_h = min(target, ceiling), len(hook) // 3
    extra = set(prof["budget"].get("extra") or ())
    cap_plain = min(cap_a, int(math.floor(n_a * CEIL + 1e-9)))   # (release 2: above one in three only for the signature form)
    h = lambda c: hashlib.sha256(f"{seed}|{c['sid']}".encode("utf-8")).hexdigest()
    queue = sorted([c for c in cands if c["sid"] not in fixed], key=lambda c: (-c["prio"], h(c)))
    groups, todo, seen = {}, [], set()
    for c in queue:                                    # (a person's namings in time order, at the place of the first of them)
        if c["kind"] == "name":
            groups.setdefault(c["nm"], []).append(c)
    for c in queue:
        if c["kind"] != "name":
            todo.append(c)
        elif c["nm"] not in seen:
            seen.add(c["nm"])
            todo.extend(sorted(groups[c["nm"]], key=lambda x: x["a"]))
    taken = []
    for c in todo:
        sid, in_hook = c["sid"], c["sid"] in hook
        n_lab = sum(1 for x in lab if (x in hook if in_hook else x in after))
        why = None
        if c["kind"] == "name" and (c["nm"] in named or any(t < c["a"] for t in shown.get(c["nm"], ()))):
            why = "named before (one label per person a video)"
        elif n_lab + 1 > (cap_h if in_hook else cap_a):
            why = ("the hook: at most one labelled footage shot in three" if in_hook else
                   f"the budget: about one labelled footage shot in {max(1, round(1 / rate))} after the hook")
        elif (not in_hook and cap_plain < cap_a and c.get("form") not in extra
              and sum(1 for x in lab if x in after and lab_form.get(x) not in extra) + 1 > cap_plain):
            why = "the budget: more than one labelled footage shot in three only for the style's own form"
        elif in_hook and any(abs(c["a"] - t) < beat for t in beats):
            why = f"the hook: one device a beat ({beat:g} s apart)"
        elif c["kind"] == "number" and any(abs(c["w"] - t) < NUM_GAP for t in nums):
            why = f"numbers on footage at least {NUM_GAP:g} s apart"
        elif any(abs(order.get(x, -99) - order.get(sid, -9)) == 1 for x in lab):
            why = "the shot beside it is labelled already"
        if why:
            done = {x[0] for x in off.get(sid, [])}
            off.setdefault(sid, []).extend([k, c["type"], why] for k in c["ks"] if k not in done)
            bare[sid] = why
            if not thin and c["kind"] == "name" and c["ks"]:   # (D2: the planner's label plays as planned - its person is named)
                named.add(c["nm"])
            continue
        lab.add(sid)
        lab_form[sid] = c.get("form")
        taken.append(c)
        if c["kind"] == "number":
            nums.append(c["w"])
        if c["kind"] == "name":
            named.add(c["nm"])
        if in_hook:
            beats.append(c["a"])
    for c in taken:
        st = c["st"]
        d = {"kind": c["kind"], "form": c["form"], "ks": c["ks"], "type": c["type"], "fp": c["fp"], "a": round(c["a"] - st, 3),
             "b": round(c["b"] - st, 3), "w": round(c["w"] - st, 3), "tx": c["tx"], "why": c["why"]}
        if c.get("c"):
            d["c"] = [round(c["c"][0] - st, 3), round(c["c"][1] - st, 3)]
        if c.get("whole"):
            d["whole"] = True
        if c["kind"] == "number":
            d["year"] = bool(c.get("year"))
        if c.get("items"):
            d["items"] = [round(x - st, 3) for x in c["items"]]
        if c.get("t2") is not None:
            d["t2"] = round(c["t2"] - st, 3)
        picks.setdefault(c["sid"], {})["d"] = d
    srt = lambda xs: sorted({int(x[0]): [int(x[0]), str(x[1]), str(x[2])] for x in xs}.values())   # noqa: E731
    kept_ids = set()
    for sid, xs in off.items():
        if sid in fixed:
            continue
        if thin:
            picks.setdefault(sid, {})["off"] = srt(xs)
            continue
        own = [x for x in xs if str(x[2]).startswith(STYLE_WHY)]     # (D2: the style's own limits stay its decision)
        kx = [x for x in xs if not str(x[2]).startswith(STYLE_WHY)]
        if own:
            picks.setdefault(sid, {})["off"] = srt(own)
        if kx:
            picks.setdefault(sid, {})["kept"] = srt(kx)
            kept_ids.add(sid)
    if not thin:
        bare = {k: (v + KEPT if k in kept_ids else v) for k, v in bare.items()}
    dev = [p["d"] for p in picks.values() if isinstance(p.get("d"), dict)]
    counts = {"footage": len(foot), "hook": len(hook), "after": len(after), "own": sum(1 for _s, _t, own, _ok in foot if own),
              "labelled_hook": sum(1 for x in lab if x in hook), "labelled_after": sum(1 for x in lab if x in after),
              "target": target, "ceiling": ceiling, "beat": beat,
              "devices": len(dev), "by_kind": _tally(d["kind"] for d in dev), "by_form": _tally(d["form"] for d in dev),
              "left_out": sum(len(p.get("off") or []) for sid, p in picks.items() if sid not in fixed)}
    if not thin:                                       # (D2: the overlays that play as planned - only the neutral budget has any)
        counts["kept"] = sum(len(p.get("kept") or []) for sid, p in picks.items() if sid not in fixed)
    return picks, {k: v for k, v in bare.items() if not (picks.get(k) or {}).get("d")}, counts


def _tally(xs):
    out = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ the life cycle: slice, render parts
def _built_before(shots, root, g=GEN):
    """a part of THIS video was built before the design picked it (its page note hf/footdesign.json does not say a designed generation
    holding every feature of generation g) -> True (g = GEN2: a part a generation without beds built counts too; g = GEN3, step 2c: one
    without crossings; notes saying nothing, 0, 1 or 2 give 2b's own results).
    photofx's rule (photofx._built_before): a part counts only when at least half of its shots are this plan's shots as they stand
    (apart from start, end, move, photo treatment and the page's own marks)"""
    from studio import stillmotion as SM
    main = os.path.normpath(SM._main_root(str(root or "")))
    parent, base = os.path.dirname(main), os.path.basename(main)
    if not base:
        return False
    try:
        names = sorted(n for n in os.listdir(parent or ".") if re.fullmatch(re.escape(base) + r"_p\d+", n))
    except OSError:
        return False
    strip = lambda d: {k: v for k, v in d.items() if k not in ("start", "end", "movement", "photofx") and not str(k).startswith("_")}
    mine = {s.get("id"): strip(s) for s in shots if isinstance(s, dict)}
    for name in names:
        pd = os.path.join(parent, name)
        if not os.path.isfile(os.path.join(pd, "hf", "index.html")):
            continue                                   # (sliced, never built: nothing of it was shown yet)
        n = _gen(_j(os.path.join(pd, "hf", "footdesign.json")))
        if FEATS.get(n) is not None and FEATS[n] & FEATS.get(g, 0) == FEATS.get(g, 0):
            continue                                   # (the design built it, with generation g's features)
        pp = _j(os.path.join(pd, "plan.json"))
        theirs = [ps for ps in ((pp.get("shots") if isinstance(pp, dict) else None) or []) if isinstance(ps, dict)]
        same = sum(1 for ps in theirs if ps.get("id") in mine and mine[ps.get("id")] == strip(ps))
        if theirs and 2 * same >= len(theirs):
            return True
    return False


def assign(shots, reg, plan, root, words=None, log=None, fixed=None, total=None):
    """slice (the WHOLE video, before the parts are cut): the record's "gen" stamped at once (_stamp: 1, 2 with the footage bed on, 3
    with the crossings on, 4 with both; 0 when a part of the video was built before), then a designed video's picks into
    plan["footdesign"] (never on the shots) - gen 2 / 4 with its beds (studio/footbed.py; the bed off on this PC: without them for
    good), gen 3 / 4 with its crossings (step 2c, studio/footcross.py; off on this PC: without them for good) -> True when the record
    changed (slice then writes plan.json). The switch off or no record: nothing, False. Never half a pass: the record is replaced
    whole at its end"""
    rec = plan.get("footdesign") if isinstance(plan, dict) else None
    if not on() or not rec_ok(rec):
        return False
    new = json.loads(json.dumps(rec))
    if _gen(new) is None:
        new["gen"] = _stamp(shots, root)
        if new["gen"] == 0:
            _say(log, "[footdesign] this video was built before design on the footage: its overlays stay as they were (one design a "
                      "video) - to have it designed, set \"gen\" to 1 in its plan.json \"footdesign\" record and render the whole video again")
    voff = _video_off(root) if fixed is None else frozenset()   # (2026-12-08: the member's own choice for this video - at slice only)
    if FEATS.get(new["gen"], 0) & BED and (not _bed() or "bed" in voff):  # (step 2b: sliced with the footage bed off - without beds for
        new["gen"] = GEN_OF[FEATS[new["gen"]] & ~BED]                      #  good, its beds gone)
        new.pop("nobed", None)
        _say(log, ("[footdesign] the footage bed is off for this video (the member's choice)" if _bed() else
                   "[footdesign] the footage bed is off on this PC") + ": this video keeps its cards without beds from now on (one "
                  "generation a video - its record's \"gen\" set to 2 and a full render bring them back)")
    if FEATS.get(new["gen"], 0) & CROSS and (not _cross() or "cross" in voff):   # (step 2c: sliced with the crossings off - for good)
        new["gen"] = GEN_OF[FEATS[new["gen"]] & ~CROSS]
        pk = new.get("picks") if isinstance(new.get("picks"), dict) else {}
        xs = {str(k) for k, p in pk.items() if isinstance(p, dict) and isinstance(p.get("x"), dict)}
        for k in list(pk):
            p = pk[k]
            if not isinstance(p, dict):
                continue
            p.pop("x", None)
            if p.get("u") is not None and str(p["u"]) in xs:
                p.pop("u")
                if not p:
                    del pk[k]                          # (a member 2a never picked: no pick at all, as 2a left it)
        new.pop("nocross", None)
        for k in XCOUNTS:
            (new.get("counts") if isinstance(new.get("counts"), dict) else {}).pop(k, None)
        _say(log, ("[footdesign] what crosses the cut is off for this video (the member's choice)" if _cross() else
                   "[footdesign] what crosses the cut is off on this PC") + ": this video keeps its cards inside their shots from now on "
                  "(one generation a video - its record's \"gen\" set to 3 (4 with the bed) and a full render bring the crossings back)")
    if FEATS.get(new["gen"]) is not None:
        ok_, why = gate(plan)
        mode, rwhy = member_rules(root) if ok_ else (None, "")
        if ok_ and fixed is None:                      # (2026-12-08: labels off for this video - as the rules that forbid it, at slice)
            mode, rwhy = _video_mode(root, mode, rwhy)
        if mode == "forbid":                           # (E1: the member's rules forbid graphics / text on clips - no pick at all)
            ok_, why = False, rwhy
        if ok_:
            prof = profile(plan, log)
            seed = new.get("seed") or _seed(os.path.basename(str(root)))
            picks, bare, counts = choose(shots, reg, plan, words or [], prof, seed, fixed=fixed, total=total, thin=thinning(prof, root),
                                         born=mode != "limit")
            nobed = None
            if FEATS[new["gen"]] & BED and mode != "limit":   # (step 2b: the beds over the whole video, after 2a's picks - both switches
                #                                               on; E1: never under the member's limiting rules)
                from studio import footbed as FB
                nobed, bc = FB.beds(picks, shots, reg, plan, words or [], prof, fixed=fixed, total=total, log=log)
                counts.update(bc)
            nocross, xlog = None, []
            if FEATS[new["gen"]] & CROSS and mode != "limit":   # (step 2c: the crossings over the whole video, after 2a's picks and
                from studio import footcross as FC              #  2b's beds; E1: never under the member's limiting rules)
                nocross, xc = FC.groups(picks, shots, reg, plan, words or [], prof, counts, seed, fixed=fixed, total=total,
                                        log=xlog.append)
                counts.update(xc)
            new.update(picks=picks, bare=bare, counts=counts, src=from_line(prof))
            new.pop("gate", None)
            if nobed is None:
                new.pop("nobed", None)
            else:
                new["nobed"] = nobed
            if nocross is None:
                new.pop("nocross", None)
            else:
                new["nocross"] = nocross
            if mode:
                new["rules"] = rwhy
            else:
                new.pop("rules", None)
            _say(log, f"[footdesign] design on the footage: {counts['labelled_after']} of {counts['after']} footage shots after the hook "
                      f"carry a label or a number (target {counts['target']}, at most {counts['ceiling']}), {counts['labelled_hook']} in "
                      f"the hook; {counts['left_out']} planner overlays left out"
                      + (f", {counts['kept']} kept as planned (nothing filed thins the style's overlays)" if counts.get("kept") else "")
                      + " - python -m studio.footdesign dry "
                      f"{os.path.basename(os.path.normpath(str(root)))}")
            if mode:
                _say(log, f"[footdesign] {rwhy}")
            if nobed is not None:
                _say(log, FB.say(nobed, counts, FB.slot(plan, prof)))
            for m in xlog:                             # (step 2c: the crossings' lines after 2a's and 2b's)
                _say(log, m)
        else:
            new.update(picks={}, bare={}, gate=why)
            for k in ("counts", "src", "nobed", "nocross", "rules"):
                new.pop(k, None)
            if mode == "forbid":
                _say(log, f"[footdesign] no design on the footage in this video - {why}: every planned overlay plays as planned")
    else:
        for k in ("picks", "bare", "counts", "src", "gate", "nobed", "nocross", "rules"):
            new.pop(k, None)
    changed = json.dumps(new, sort_keys=True) != json.dumps(rec, sort_keys=True)
    plan["footdesign"] = new
    return changed


def parts_pass(slug, proj, plan, reg, words, todo, parts, log=print):
    """render_parts --only: the picks again over the WHOLE video for the parts built again (todo); the parts NOT built again keep the
    picks their pages play (read from their own plan.json, byte for byte, counted first). In memory only (plan): the parts built
    again copy it into THEIR plan.json - the project's own plan.json is never written here. (2026-12-08 page4 R2) a part the record
    took back since the parts were built (app.status engine <slug> bed on, or the record's "gen" set back by hand): its bit is left out
    of THIS pass when a part not built again was built without it (its own designed record) - one look in the video, a WARNING names
    the full render that brings it; parts that all carry the record's generation: the pass as before"""
    rec = plan.get("footdesign")
    if not on() or not rec_ok(rec):
        return False
    fixed, frozen, xparts, lack = {}, {}, [], {}       # (step 2c: every pick the parts not built again play; those showing crossings)
    base = os.path.dirname(os.path.normpath(str(proj)))
    for j in range(1, int(parts) + 1):
        pj = os.path.join(base, f"{slug}_p{j}")
        if j in todo or not os.path.isfile(os.path.join(pj, "hf", "index.html")):
            continue
        pp = _j(os.path.join(pj, "plan.json"))
        if not isinstance(pp, dict):
            continue
        prec = pp.get("footdesign") if rec_ok(pp.get("footdesign")) else {}
        ppk = prec.get("picks") if isinstance(prec.get("picks"), dict) else {}
        if FEATS.get(_gen(prec)) is not None and FEATS.get(_gen(rec)) is not None:   # (R2: a frozen part's own designed generation)
            for b in (BED, CROSS):
                if FEATS[_gen(rec)] & b and not FEATS[_gen(prec)] & b:
                    lack.setdefault(b, []).append(j)
        for ps in pp.get("shots") or []:
            if isinstance(ps, dict):
                fixed[str(ps.get("id"))] = ppk.get(str(ps.get("id"))) or {}
        for k, p in ppk.items():                       # (step 2c: the first part wins)
            frozen.setdefault(str(k), p)
        hx = lambda p: isinstance(p, dict) and isinstance(p.get("x"), dict)
        if any(hx(p) or (isinstance(p, dict) and p.get("u") is not None and hx(ppk.get(str(p["u"]))))
               for p in (ppk.get(str(ps.get("id"))) for ps in pp.get("shots") or [] if isinstance(ps, dict))):
            xparts.append(j)
    if lack:                                           # (R2: the record's bit a frozen part was built without - not in this pass)
        rec = plan["footdesign"] = dict(rec, gen=GEN_OF[FEATS[_gen(rec)] & ~sum(lack)])
        js = sorted({j for v in lack.values() for j in v})
        _say(log, f"[footdesign] WARNING part{'s' if len(js) > 1 else ''} {', '.join(map(str, js))} "
                  f"{'were' if len(js) > 1 else 'was'} built without "
                  + " and ".join(w for k, w in ((BED, "the darker clip behind a line"), (CROSS, "text that stays across cuts")) if k in lack)
                  + " that this video's record now has: the parts built again go without it too (one look in the video) - render the "
                  f"whole video again to bring it (python -m studio.render_parts {slug})")
    if xparts and not _cross():
        for j in xparts:
            _say(log, f"[footdesign] WARNING part {j} was built with crossings and they are off on this PC: render the whole video again "
                      f"for one generation (python -m studio.render_parts {slug})")
    elif _cross() and FEATS.get(_gen(rec), 0) & CROSS:   # (step 2c: a group touching a part not built again is kept whole, byte for byte)
        from studio import footcross as FC
        FC.fix_groups(fixed, frozen)
        FC.stale(fixed, plan.get("shots"), base, slug, parts, todo, log=log)
    return assign(plan["shots"], reg, plan, proj, words=words, log=log, fixed=fixed)


# ------------------------------------------------------------------ the page (hf_build): place + draw, the overlays it turns off
class FDPage:
    """what one page drew on its footage and turned off: skip(s, ov) for hf_build's overlays loop, note() for hf/footdesign.json"""

    def __init__(self, gen, why=""):
        self.gen, self.why = gen, why
        self.drawn, self.off, self.skipped, self.placed = [], {}, {}, []
        self.secs, self.frames, self.limits = 0.0, 0, None
        self.beds, self.baked, self.nobed, self.bake_secs = [], [], {}, 0.0      # (step 2b: generation 2's beds - its note only)
        self.cross, self.nocross = [], {}                                         # (step 2c: generations 3 / 4's crossings - their note only)

    def turn_off(self, sid, k, typ):
        self.off.setdefault(str(sid), {})[int(k)] = str(typ)

    def skip(self, s, ov):
        """True: the planner's overlay ov of shot s is not drawn as planned on this page (redrawn on the footage, or left out)"""
        ks = self.off.get(str(s.get("id")))
        if not ks:
            return False
        for k, o in enumerate(s.get("overlays") or []):
            if o is ov:
                return k in ks
        return False

    def note(self):
        n = {"v": V, "gen": self.gen, "switch": "on", "drawn": self.drawn,
             "off": [[_idv(sid), k, t] for sid in sorted(self.off, key=_idkey) for k, t in sorted(self.off[sid].items())],
             "skipped": self.skipped, "secs": self.secs, "frames": self.frames}
        if self.why:
            n["why"] = self.why
        if self.placed:                                # ([id, zone, stage, alpha, worst ratio, faces, beside its person, the safe rule,
            n["placed"] = self.placed                  #  [x, y, w, h], the face boxes, its fix, the furniture kept out])
        if self.limits:
            n["limits"] = self.limits
        if FEATS.get(self.gen, 0) & BED:               # (step 2b: a gen-1 note stays 2a's, key for key)
            n.update(beds=self.beds, baked=self.baked, bake_secs=self.bake_secs,
                     nobed=dict(sorted(self.nobed.items(), key=lambda kv: _idkey(kv[0]))))
        if FEATS.get(self.gen, 0) & CROSS:             # (step 2c: gen-1 / gen-2 notes stay 2a's / 2b's, key for key)
            n.update(cross=self.cross, nocross=dict(sorted(self.nocross.items(), key=lambda kv: _idkey(kv[0]))))
        return n


def _hb():
    """hf_build as this process runs it (python -m studio.hf_build: its __main__) - for shot_cam"""
    for name in ("studio.hf_build", "__main__"):
        m = sys.modules.get(name)
        if m is not None and hasattr(m, "shot_cam") and hasattr(m, "norm_video"):
            return m
    from studio import hf_build
    return hf_build


def _marks(d, dev, a):
    """the sounds of the planner's overlay it takes, on the element's own moments"""
    if d["kind"] == "number":
        t = dev["count"][1] if dev.get("count") else a + 0.1
        return [(t, "impact"), (t, "riser")]
    if d["kind"] == "tag":
        return [(a, "pop")] + ([(dev["t2"], "pop")] if dev.get("t2") is not None else [])
    return [(a, "whoosh")]


def _wm_box(wm):
    """motion's channel pill / logo (.cwm, the plan's "watermark", the whole part): its box (x0, y0, x1, y1) - x under 34 + 60 + 19
    a letter (an image: 260 px), y under 110 - or None"""
    if not wm:
        return None
    left, icon, per, img, low = WATERMARK
    if isinstance(wm, dict) and wm.get("img"):
        return (0.0, 0.0, float(left + img), float(low))
    text = wm if isinstance(wm, str) else str(wm.get("text") or "") if isinstance(wm, dict) else ""
    return (0.0, 0.0, float(left + icon + per * len(text)), float(low))


def _credit_box(plan, s, r):
    """the source credit hf_build draws on this shot (.isrc: a cuts-only plan's "credit_tags", a clip with its channel, no
    template): its box - x under 26 + 52 + 21 a letter, y under 90 - or None"""
    if not (plan.get("credit_tags") and plan.get("cuts_only") and isinstance(r, dict) and r.get("channel") and not s.get("template")):
        return None
    left, icon, per, low = CREDIT
    return (0.0, 0.0, float(left + icon + per * len(str(r["channel"]).upper()[:34])), float(low))


def _draw(s, d, prof, root, hf, reg, drawn, els, js, detect, furn, fdp, bed=None):
    """one element: its clip, camera, frames, faces, place and HTML -> (html, js, caps_off, sounds, faces used, a, b, place, dev, the
    bed kept or None). bed (step 2b: footbed.on_page's kept group, absolute times): the card to the bed's end (it leaves with the
    group's last cut when it ends within 0.3 s of it), one sample more at the middle of each clip cutting under it (its own clip, its
    own camera), placed ONCE over the frames as the bed shows them at the veil's depth (the ladder); a close face on the anchor's
    clip drops the bed (the card at 2a's own end), one on a follower ends the group before it. Raises footdesign_draw.Skip (its
    shot's overlays then play as planned)"""
    from studio import footdesign_draw as D
    sid = s.get("id")
    dr = drawn.get(sid) if isinstance(drawn, dict) else None
    if not isinstance(dr, dict) or not dr.get("video") or dr.get("owner") != sid or not dr.get("tid"):
        raise D.Skip("the shot shows no clip of its own here")
    ovs = s.get("overlays") or []
    ks = [int(k) for k in d.get("ks") or []]
    if any(not 0 <= k < len(ovs) or not isinstance(ovs[k], dict) for k in ks) or "|".join(_fp(ovs[k]) for k in ks) != str(d.get("fp") or ""):
        raise D.Skip("the shot's overlays changed since the pick")
    st = float(s.get("start", 0))
    own_end = float(s.get("_own_end", s.get("end", st + float(d["b"]) + CUT_GAP)))
    cut = own_end - CUT_GAP
    a, b = st + float(d["a"]), min(st + float(d["b"]), cut)
    if b >= cut - ON_CUT:                              # (it would leave just before its cut: it leaves with it)
        b = cut
    b2a, cut2a = b, cut
    if bed is not None:                                # (step 2b: the card to its bed's end - it may pass the cuts under it)
        b, cut = _bed_end(bed, s, cut)
    if b - a < MIN_LIFE - 1e-6:
        raise D.Skip("its sentence leaves it under 2 s")
    r = reg.get(str(sid)) if isinstance(reg, dict) else None
    e0, e1 = dr.get("els") or (0, 0)
    j0, j1 = dr.get("js") or (0, 0)
    cam = _hb().shot_cam(root, r, dr["tid"], els[e0:e1], js[j0:j1], float(dr["cs"]), float(dr["dur"]), a) if isinstance(r, dict) and r.get("file") else None
    eid = "fd" + re.sub(r"[^A-Za-z0-9_-]", "_", str(sid))
    dev = dict(d, eid=eid)
    dev["from"] = 0.0
    dev["count"] = _count_of(d, st, a, b)
    if d.get("items"):
        dev["items"] = [st + float(x) for x in d["items"]]
    if d.get("t2") is not None:
        dev["t2"] = st + float(d["t2"])
    if d["kind"] == "number":
        D.number(dev, prof)
    w, h, ls, rows = D.block(d["form"], dev, prof)
    bo = min(b, cut2a)                                 # (the samples on its own clip: five across its life there)
    times = [round(a + 0.1 + (bo - a - 0.2) * i / 4.0, 3) for i in range(5)]
    clip = os.path.join(hf, "media", f"{dr['tid']}.mp4")
    frs = D.frames(clip, float(dr["cs"]), times, cam)
    fdp.frames += len(frs)
    safe = not frs or detect is None
    fs = D.faces(frs, detect) if not safe else []
    shown = frs
    if bed is not None:                                # (step 2b) the bed: its clips' samples and faces, its depth, the frames it shows
        from studio import footbed as FB
        if safe or FB.close_face(fs):
            fdp.nobed[str(sid)] = ("a close face on its clip" if not safe else
                                   "no face finder or no frame here: a close face cannot be ruled out")
            bed, b, cut = None, b2a, cut2a
            if b - a < MIN_LIFE - 1e-6:
                raise D.Skip("its sentence leaves it under 2 s")
            keep = [n for n, (t, _x) in enumerate(frs) if t <= b2a + 1e-6]
            frs, fs = [frs[n] for n in keep], ([fs[n] for n in keep] if fs else [])
            shown = frs
        else:
            for n, (fid, f0, f1) in enumerate(bed.get("fs") or []):
                drf, rf, tm = drawn.get(fid), reg.get(str(fid)) if isinstance(reg, dict) else None, (f0 + f1) / 2
                ef0, ef1 = drf.get("els") or (0, 0)
                jf0, jf1 = drf.get("js") or (0, 0)
                camf = (_hb().shot_cam(root, rf, drf["tid"], els[ef0:ef1], js[jf0:jf1], float(drf["cs"]), float(drf["dur"]), f0)
                        if isinstance(rf, dict) and rf.get("file") else None)
                got = D.frames(os.path.join(hf, "media", f"{drf['tid']}.mp4"), float(drf["cs"]), [tm], camf)
                fdp.frames += len(got)
                ff = D.faces(got, detect) if got else []
                if not got or FB.close_face(ff):
                    fdp.nobed[str(fid)] = "a close face on its clip" if got else "its clip could not be read"
                    bed = FB.stop_at(bed, n)
                    break
                frs, fs = frs + got, fs + ff
            b, cut = _bed_end(bed, s, cut2a)
            ink = prof["palette"]["plate_ink"] if d["form"] in D.BOX_FORMS and prof["palette"]["plate"] else prof["palette"]["ink"]
            bed["al"] = FB.alpha(frs, bed, ink)
            shown = FB.under(frs, bed, bed["al"])
        dev["count"] = _count_of(d, st, a, b)
    if d.get("type") == "spoken_name":                 # (a name from the words: only over its one confirmed person)
        if safe:
            raise D.Skip("no face finder on this PC: no name label from the words")
        if D.person(fs)[0] is None:
            raise D.Skip("two people are in the picture" if D.person(fs)[1] == "two people in the picture" else
                         "the picture does not show the person it names")
    if safe and d["kind"] == "list":
        raise D.Skip("no face finder on this PC: no list panel")
    pp = prof
    if bed is not None and d["form"] not in D.BOX_FORMS:   # (step 2b: the bed is the card's stage - its type straight on the frames as
        pp = dict(prof, stage=dict(prof["stage"], bare=True, dim_min=0.0))   # the bed shows them first, 2a's band only where that fails)
    pl = D.place(d["form"], w, h, pp, shown, fs, rows, furniture=furn, safe=safe)
    el, jj, cp = D.html_js(eid, d["form"], dev, prof, pl, ls, a, b, on_cut=b >= cut - 1e-6)
    used = [f for _r, _t, f, _sz, _k, _u in ls if f.get("decl")]
    fdp.placed.append([_idv(sid), pl["zone"], pl["stage"], pl["alpha"], pl["contrast"], pl["faces"], bool(pl["person"]), pl["safe"],
                       [pl["x"], pl["y"], pl["w"], pl["h"]], pl["face_boxes"], pl["fix"], [[round(v) for v in f] for f in furn]])
    return (el, jj, cp, _marks(d, dev, a), used, a, b, pl, dev,
            (dict(bed, a=round(a, 3), e=round(b, 3)) if bed is not None else None))


def _count_of(d, st, a, b):
    """its count as picked - ending on its word - inside [a, b - 0.3], or none (cut shorter here: whole)"""
    if d.get("c") and not d.get("whole"):
        c0, c1 = st + float(d["c"][0]), st + float(d["c"][1])
        if c0 >= a and c1 <= b - 0.3 + 1e-6 and c1 - c0 >= COUNT[0] - 1e-6:
            return c0, c1
    return None


def _bed_end(bed, s, cut):
    """(step 2b) the card's end over its bed and the cut it may leave with: the bed's e; when the bed lingers to the group's last
    cut (its z on that cut) and the card ends within ON_CUT of it, that cut - it leaves with it, as 2a's own elements do; a bed that
    lifts mid-shot takes its card with it -> (b, cut)"""
    fs = bed.get("fs") or []
    gcut = (float(fs[-1][2]) - CUT_GAP) if fs else cut
    b = min(float(bed["e"]), gcut)
    return (gcut if b >= gcut - ON_CUT and not bed.get("mid") else b), gcut


STAGE_WORD = {"bare": "straight on the picture", "dim": "on a soft dark band", "plate": "on its plate"}
BED_WORD = "on its bed (the clip pushed back under it)"   # (release 2: a card on its bed was said "straight on the picture")


def _plain(d, dev):
    """one element in plain words for the build log ('a number counting up to 2,400 as it is said', 'the name label "Ana Silva"')"""
    tx = d.get("tx") or {}
    if d.get("kind") == "number":
        n = dev.get("num_text") if isinstance(dev, dict) and dev.get("num_text") else tx.get("v")
        mode = dev.get("mode") if isinstance(dev, dict) else None
        return (f"a number counting up to {n} as it is said" if mode in ("count", "step") else
                f"a number rolling to {n} as it is said" if mode == "roll" else f"the number {n}, shown whole")
    if d.get("kind") == "name":
        return f'the name label "{str(tx.get("n") or "")[:40]}"' + (f' ({str(tx["r"])[:30]})' if tx.get("r") else "")
    if d.get("kind") == "tag":
        return f'the pill "{str(tx.get("t") or "")[:30]}"' + (f' and "{str(tx["t2"])[:30]}"' if tx.get("t2") else "")
    return f"a list of {len(tx.get('it') or [])} rows" + (f' ("{str(tx["k"])[:30]}")' if tx.get("k") else "")


WORD = {"count_up": "number", "stat_line": "number line", "stat_strap": "number strap", "corner_stat": "corner number",
        "name_role": "name label", "caps_pill": "pill", "tag_pair": "pair of pills", "list_panel": "list", "checklist": "checklist"}


def page(root, hf, plan, reg, shots, words, wobj, drawn, els, js, mctx, sfx, repick=True, log=print):
    """hf_build, before its overlays loop: the design on this page's footage -> FDPage (skip() for the loop, note() for
    hf/footdesign.json) or None (no record, or the video gate says no). A part plays the picks in its plan.json; the main page
    (repick) plays the video's picks once slice made them, before that it picks in memory, over the video as slice does. Every element is placed on the page's own clip and drawn into mctx - all
    of them at the end, at once; an element that cannot be drawn leaves its shot's overlays as planned (said, and in the note's
    "skipped"). Step 2c (a gen-3 / gen-4 record, the crossings on): the shots of a group wait for the end of the loop, then each
    group is drawn ONCE over them (footcross.draw_groups) - or its keeper's own 2a card (card(), the loop's own body)"""
    rec = plan.get("footdesign")
    if not rec_ok(rec) or mctx is None or not gate(plan)[0] or rec.get("gate"):
        return None                                    # (E1: a record slice gated - the member's rules forbid it - draws nothing)
    rp = rec.get("picks") if isinstance(rec.get("picks"), dict) else None
    mode = _video_mode(root, member_rules(root)[0], "")[0] if repick and rp is None else None   # (+ labels off for this video)
    if mode == "forbid":                               # (E1: the main page before slice picked: the member's rules forbid it)
        return None
    t_0 = time.time()
    gen = _gen(rec)
    if repick and gen is None:
        gen = _stamp(shots, root)                      # (in memory: a page build never writes the plan)
    if FEATS.get(gen) is not None:                     # (steps 2b / 2c: a feature off on this PC - the generation without it: no veil, no
        gen = GEN_OF[FEATS[gen] & ((BED if _bed() else 0) | (CROSS if _cross() else 0))]   # bake (2 plays as 1); no crossing (3 as 1, 4 as 2)
    fdp = FDPage(gen)
    if FEATS.get(gen) is None:
        fdp.why = ("a video begun before the design on its footage (gen 0): its overlays as planned" if gen == 0 else
                   "not picked yet (slice picks it over the whole video)")
        return fdp
    prof = profile(plan, log)
    bed_on, cross_on = bool(FEATS[gen] & BED), bool(FEATS[gen] & CROSS)
    if cross_on:
        from studio import footcross as FC
    if repick and rp is None:                          # (the main page before slice picked the video: in memory, as slice picks it -
        seed = rec.get("seed") or _seed(os.path.basename(str(root)))   # the words' end as its total; once slice picked: the
        picks, _bare, counts = choose(shots, reg, plan, words, prof, seed, thin=thinning(prof, root),   # video's own picks, so the
                                      born=mode != "limit")                                             # main page and its parts
        if bed_on and mode != "limit":                 #  never disagree; E1: the member's limiting rules - no bed, no crossing)
            from studio import footbed as FB
            fdp.nobed.update(FB.beds(picks, shots, reg, plan, words, prof, log=log)[0])
        if cross_on and mode != "limit":               # (step 2c: the crossings over the main page, in memory - as slice groups them)
            fdp.nocross.update(FC.groups(picks, shots, reg, plan, words, prof, counts, seed, log=log)[0])
    else:
        picks = rp or {}
    from studio import footdesign_draw as D
    detect, _eng = D.finder()
    furn = list(prof["limits"]["furniture"])
    wm = _wm_box(plan.get("watermark"))
    if wm:
        furn.append(wm)
    out_e, out_j, caps, marks, faces = [], [], [], [], {}
    beds_here = []                                     # (step 2b) [(id, the bed kept)] - baked, veiled and noted at the end, at once
    xi = FC.index(picks) if cross_on else {}           # (step 2c: every first shot and member of a group - drawn with its group, after
    xm = []                                            # the loop; 2b's bed followers are not in it)

    def card(s, p, offs):
        """2a's own card on one shot (with 2b's bed under it) - the loop's body; step 2c's fallback for a group not drawn here"""
        sid = str(s.get("id"))
        d = p.get("d") if isinstance(p.get("d"), dict) else None
        if d is None:
            for k, t in offs:
                fdp.turn_off(sid, k, t)
            return
        cb = _credit_box(plan, s, reg.get(sid) if isinstance(reg, dict) else None)
        kept = None
        if bed_on and isinstance(d.get("bed"), dict):
            from studio import footbed as FB
            kept, why_b = FB.on_page(d["bed"], s, shots, drawn, els, mctx.els, js=js, reg=reg)
            if why_b:
                fdp.nobed[sid if kept is None else str((d["bed"].get("f") or [])[len(kept["f"])])] = why_b
        try:
            el, jj, cp, mk, used, a, b, pl, dv, kept = _draw(s, d, prof, root, hf, reg, drawn, els, js, detect,
                                                             furn + ([cb] if cb else []), fdp, bed=kept)
        except D.Skip as e:
            fdp.skipped[sid] = e.plain
            _say(log, f"[footdesign] shot {sid}: its {WORD.get(d.get('form'), 'text')} left out - {e.plain}: its overlays as planned")
            return
        except Exception as e:                         # noqa: BLE001 - one element, never the page: its shot's overlays as planned
            fdp.skipped[sid] = f"{type(e).__name__}: {str(e)[:120]}"
            _say(log, f"[footdesign] WARNING shot {sid}: its {WORD.get(d.get('form'), 'text')} not drawn ({type(e).__name__}: "
                      f"{str(e)[:120]}) - its overlays as planned")
            return
        out_e.append(el)
        out_j.extend(jj)
        caps.extend(cp)
        marks.extend(mk)
        for f in used:
            faces[(f["fam"], f["file"], f["wt"])] = 1
        st = float(s.get("start", 0))
        fdp.drawn.append([_idv(sid), d["kind"], d["form"], round(a - st, 2), round(b - st, 2)])
        stage_w = BED_WORD if kept is not None and pl["stage"] == "bare" else STAGE_WORD.get(pl["stage"], "")
        _say(log, f"[footdesign] shot {sid}: {_plain(d, dv)} on screen {a:.1f}-{b:.1f} s, {pl['zone']}, {stage_w}"
                  f"{' (its coloured words in its main colour: theirs did not read there)' if '; its ' in str(pl.get('fix')) else ''} - its "
                  f"text reads at {pl['contrast']:.1f}:1 or better")
        for k in d.get("ks") or []:
            fdp.turn_off(sid, k, d.get("type"))
        for k, t in offs:
            fdp.turn_off(sid, k, t)
        if kept is not None:
            beds_here.append((s.get("id"), kept))
    for s in shots:
        if not isinstance(s, dict):
            continue
        sid = str(s.get("id"))
        p = picks.get(sid)
        if not isinstance(p, dict):
            continue
        ovs = s.get("overlays") or []
        offs = []
        for x in p.get("off") or []:
            try:
                k, t = int(x[0]), str(x[1])
            except (TypeError, ValueError, IndexError):
                continue
            if 0 <= k < len(ovs) and isinstance(ovs[k], dict) and ovs[k].get("type") == t:
                offs.append((k, t))
        if sid in xi:
            xm.append((s, p, offs))
            continue
        card(s, p, offs)
    nc0 = dict(fdp.nocross)
    if xm:                                             # (step 2c: the groups, one at a time - each drawn once over its shots, or 2a's card)
        page_end = max([float(s.get("end") or 0) for s in shots if isinstance(s, dict)] + [0.0])
        for el, jj, cp, mk, used in FC.draw_groups(xm, picks, shots, drawn, els, js, root, hf, reg, prof, detect, furn, fdp, page_end,
                                                   card, plan=plan, log=log):
            out_e.append(el)
            out_j.extend(jj)
            caps.extend(cp)
            marks.extend(mk)
            for f in used:
                faces[(f["fam"], f["file"], f["wt"])] = 1
    if beds_here:                                      # (step 2b) bakes, swaps, veils, stickers - computed whole, then applied
        from studio import footbed as FB
        v_html, v_js, swaps = FB.finish(beds_here, hf, drawn, shots, els, fdp, prof, log=log)
        for i, x in swaps:
            els[i] = x                                 # (a blur bed's clips: their baked copies - still one <video> a shot)
        els.extend(v_html)                             # (the veils: the page's own elements - under the overlays, captions and cards)
        js.extend(v_js)
    if out_e:
        mctx.els.extend(out_e)
        mctx.js.extend(out_j)
        sfx.extend(marks)
        if caps:
            mctx.caps_off = list(getattr(mctx, "caps_off", None) or []) + caps
        if not hasattr(mctx, "borrowed"):
            mctx.borrowed = {}
        mctx.borrowed["studio.footdesign_draw"] = {"css": D.CSS, "faces": [list(k) for k in sorted(faces)]}
    fdp.secs = round(time.time() - t_0, 2)
    fdp.limits = {"margin": prof["limits"]["margin"], "lowest": prof["limits"]["lowest"]}
    here = {str(s.get("id")) for s in shots if isinstance(s, dict)}
    nkept = sum(len(p.get("kept") or []) for sid, p in picks.items() if sid in here and isinstance(p, dict))
    _say(log, f"[footdesign] {len(fdp.drawn)} labels / numbers drawn on this page's clips, {sum(len(v) for v in fdp.off.values())} "   # (fix round 4: the
              f"planned overlays replaced or left out, {nkept} planned overlays kept as planned (nothing filed thins them), "             # record's "kept" here;
              f"{len(fdp.skipped)} shots fell back to their planned overlays at build - it took {fdp.secs:.1f} s ({fdp.frames} "        # skipped = a drawing
              f"frames looked at); the look comes from: {plain_from(prof)}")                                                             # fallback)
    if bed_on:
        nv = sum(1 for x in fdp.beds if x[1] == "veil")
        first = min(fdp.nobed.items(), key=lambda kv: _idkey(kv[0])) if fdp.nobed else None
        _say(log, f"[footdesign] beds on this page: {len(fdp.beds)} ({nv} veil, {len(fdp.beds) - nv} baked blur), "
                  f"{sum(len(x[7]) for x in fdp.beds)} clips cutting under their cards; baked {len(fdp.baked)} clips in "
                  f"{fdp.bake_secs:.1f} s ({sum(1 for x in fdp.baked if not x[2])} reused)"
                  + (f"; dropped here: shot {first[0]} - {first[1]}" if first else ""))
    if cross_on:
        nd = {k: v for k, v in fdp.nocross.items() if nc0.get(k) != v}
        first = min(nd.items(), key=lambda kv: _idkey(kv[0])) if nd else None
        nf = sum(1 for x in fdp.cross if x[4] == "first")
        _say(log, f"[footdesign] crossings on this page: {len(fdp.cross)} ({nf} starting here, {len(fdp.cross) - nf} carried over the part "
                  f"join), {sum(max(0, len(x[5]) - (x[4] == 'cont')) for x in fdp.cross)} cuts held under them, "
                  f"{sum(1 for x in fdp.cross if x[1] == 'band')} step bands" + (f"; not drawn here: shot {first[0]} - {first[1]}" if first else ""))
    return fdp


def write_note(hf, fdp, fail=None, on_=None):
    """hf/footdesign.json - what the page drew / turned off (the exports read "off"), why it failed, or an earlier build's note
    rewritten empty ("switch": "off" with the switch off): never left stale -> the note, or None (nothing to say: no file)"""
    path = os.path.join(hf, "footdesign.json")
    on_ = on() if on_ is None else bool(on_)
    if fdp is not None:
        note = fdp.note()
    elif fail:
        note = {"v": V, "switch": "on", "failed": str(fail)[:200], "drawn": [], "off": []}
    elif os.path.exists(path):
        note = {"v": V, "switch": "on" if on_ else "off", "drawn": [], "off": []}
    else:
        return None
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(note, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, path)
    return note


def share(plan):
    """Fast export's estimate (fastexport._share): ([(a, b)] the windows its elements move in, video seconds; {(id, k, type)} the
    planned overlays it redrew or left out) - only for a designed record (gen 1-4) of a video the gate lets in, else ([], set()). A
    gen-2 / gen-4 pick's bed (the footage bed on): its card's exit at the bed's end, the veil's ramp and its lift (studio/footbed.windows).
    A gen-3 / gen-4 record's crossings (step 2c, the crossings on): the shots of a group move only as their group - its windows once
    (studio/footcross.windows), every overlay it takes in off"""
    rec = plan.get("footdesign") if isinstance(plan, dict) else None
    if not rec_ok(rec) or FEATS.get(_gen(rec)) is None or not gate(plan)[0]:
        return [], set()
    beds_on = bool(FEATS[_gen(rec)] & BED) and _bed()
    xi = {}
    if FEATS[_gen(rec)] & CROSS and _cross():
        from studio import footcross as FC
        xi = FC.index(rec.get("picks") if isinstance(rec.get("picks"), dict) else {})
    st = {str(s.get("id")): (float(s.get("start", 0)) if i else 0.0) for i, s in enumerate(plan.get("shots") or []) if isinstance(s, dict)}
    wins, off = [], set()
    for sid, p in (rec.get("picks") if isinstance(rec.get("picks"), dict) else {}).items():
        if not isinstance(p, dict) or str(sid) not in st:
            continue
        for x in p.get("off") or []:
            try:
                off.add((str(sid), int(x[0]), str(x[1])))
            except (TypeError, ValueError, IndexError):
                continue
        d = p.get("d")
        if not isinstance(d, dict):
            continue
        t0 = st[str(sid)]
        try:
            for k in d.get("ks") or []:
                off.add((str(sid), int(k), str(d.get("type"))))
            if str(sid) in xi:
                continue                                             # (step 2c: its group's windows, below)
            a, b = t0 + float(d["a"]), t0 + float(d["b"])
            wins.append((a - 0.1, a + 0.75))                         # its entrance (a role, a dim band with it)
            if d.get("c") and not d.get("whole"):
                wins.append((t0 + float(d["c"][0]) - 0.05, t0 + float(d["c"][1]) + 0.1))   # the count / roll
            wins += [(t0 + float(x) - 0.05, t0 + float(x) + 0.5) for x in d.get("items") or []]
            if d.get("t2") is not None:
                wins.append((t0 + float(d["t2"]) - 0.05, t0 + float(d["t2"]) + 0.45))
            if beds_on and isinstance(d.get("bed"), dict):
                from studio import footbed as FB
                wins += FB.windows(d, t0)                            # (step 2b) its exit at the bed's end, the veil's ramp, its lift
            else:
                wins.append((b - EXIT - 0.15, b + 0.1))              # its exit (its 0.25 s fade)
        except (TypeError, ValueError, KeyError, IndexError):
            continue
    if xi:                                                           # (step 2c: each group once - its entrance, changes, lights, exit)
        prof = profile(plan)
        rc = FC.slot(plan, prof)
        for sid, p in rec["picks"].items():
            x = p.get("x") if isinstance(p, dict) else None
            if not isinstance(x, dict) or str(sid) not in st:
                continue
            try:
                wins += FC.windows(x, st[str(sid)], prof, rc)
                off |= {(str(c[0]), int(c[1]), str(c[2])) for c in x.get("c") or []}
            except (TypeError, ValueError, KeyError, IndexError):
                continue
    return wins, off


# ------------------------------------------------------------------ the console
def _said(name):
    """where a switch's value comes from, for status: 'RONA_X=0 on this PC (the studio's env file)' / '... (the environment)' / 'the
    default' (flags.studio_env: the env file first, then the environment - fix round 3: a line in that file reaches every run)"""
    from studio import flags
    v, w = flags.studio_env(name)
    if not v:
        return "the default"
    return f"{name}={v} on this PC ({'the studio env file' if w == '.env' else 'the environment'})"


def status():
    from studio import flags
    print(f"DESIGN ON THE FOOTAGE: {'ON' if on() else 'OFF'} ({_said('RONA_FOOTDESIGN')}; FOOTDESIGN_DEFAULT {flags.FOOTDESIGN_DEFAULT})")
    print("  ON for every member since image engine release 2 (2026-12-08): a style plan made gets the record, its render redraws "
          "the planner's name / number / tag / list overlays on footage in the member's own style (the ones it does not redraw "
          "play as planned - only a style that files its own rate thins them; the member's rules that forbid graphics or text on clips "
          "turn it off for their video, rules that limit graphics stop what it adds); RONA_FOOTDESIGN=0 on one PC turns it off there, the bed and the crossings with it (a plan made while it is "
          "off stays as planned); FOOTDESIGN_DEFAULT = False would turn it off for every member")
    print(f"THE FOOTAGE BED (2b): {'ON' if flags.footbed() else 'OFF'} ({_said('RONA_FOOTBED')}; FOOTBED_DEFAULT {flags.FOOTBED_DEFAULT})"
          + (" - off here: it needs design on the footage, and RONA_FOOTDESIGN turns that off" if flags.footbed() and not on() else ""))
    print("  ON for every member since image engine release 2 (2026-12-08), with design on the footage: a style video gets a veil, or "
          "its style's baked blur, under its said numbers, word-timed lists and read-out claims on footage, the card fixed over up to "
          "3 clips cutting underneath (the bake's seconds in each page note); RONA_FOOTBED=0 on one PC turns it off there; "
          "FOOTBED_DEFAULT = False would turn it off for every member")
    print(f"WHAT CROSSES THE CUT (2c): {'ON' if _cross() else 'OFF'} ({_said('RONA_FOOTCROSS')}; FOOTCROSS_DEFAULT {flags.FOOTCROSS_DEFAULT})"
          + (" - off here: it needs design on the footage, and RONA_FOOTDESIGN turns that off" if flags.footcross() and not on() else ""))
    print("  ON for every member since image engine release 2 (2026-12-08), with design on the footage: a style video gets its said "
          "numbers and labels held across up to 3 cuts while their sentence runs (gone within 1 s of its end), a value said on the "
          "next shot changing in place on its word, and (only where its style files one) a step band over a process told across "
          "several clips; RONA_FOOTCROSS=0 on one PC turns it off there; FOOTCROSS_DEFAULT = False would turn it off for every member")
    print(f"THE CAMERA: {'ON' if flags.camera() else 'OFF'} ({_said('RONA_CAMERA')}; CAMERA_DEFAULT {flags.CAMERA_DEFAULT}) - it acts only on "
          "a plan whose style files a camera (studio/stillmotion.py camera_on)")
    print("  Off on one PC: the line RONA_FOOTDESIGN=0 (RONA_FOOTBED=0 / RONA_FOOTCROSS=0 one part, RONA_CAMERA=0 the camera) in the studio's "
          "env file: the next build reads it - the page's runner and a console run alike, no restart")


def _load(slug):
    root = os.path.join("projects", slug)
    plan, reg, wd = _j(os.path.join(root, "plan.json")), _j(os.path.join(root, "sources.json")), _j(os.path.join(root, "words.json"))
    if not isinstance(plan, dict) or not isinstance(wd, dict):
        sys.exit(f"projects/{slug}: no plan.json / words.json")
    return root, plan, reg if isinstance(reg, dict) else {}, wd


def dry(slug, show=True):
    """the picks over the whole video in memory (nothing written) -> (picks, bare, counts, profile); with the crossings on (step 2c)
    their groups too, each refusal in its words, and the TABLES CHECK of the 2c rules"""
    root, plan, reg, wd = _load(slug)
    rec = plan.get("footdesign") if rec_ok(plan.get("footdesign")) else {"v": V, "seed": _seed(slug)}
    ok_, why = gate(plan)
    prof = profile(plan, print if show else None)       # (a filed key or value outside its contract: its WARNING)
    shots = plan.get("shots") or []
    mode, rwhy = _video_mode(root, *member_rules(root)) if ok_ else (None, "")   # (+ labels off for this video, 2026-12-08)
    if mode == "forbid":                               # (E1: the member's rules forbid graphics / text on clips)
        ok_, why = False, rwhy
    if not ok_:
        if show:
            print(f"{slug}: no design on its footage - {why}")
        return {}, {}, {}, prof
    if show and mode:
        print(f"{slug}: {rwhy}")
    picks, bare, counts = choose(shots, reg, plan, wd.get("words") or [], prof, rec.get("seed") or _seed(slug),
                                 thin=thinning(prof, root), born=mode != "limit")   # (as slice picks)
    nobed = {}
    if _bed() and mode != "limit" and "bed" not in _video_off(root):   # (step 2b) the beds over the whole video, in memory
        from studio import footbed as FB
        nobed, bc = FB.beds(picks, shots, reg, plan, wd.get("words") or [], prof, log=print if show else None)
        counts.update(bc)
    nocross, FC = {}, None
    if _cross() and mode != "limit" and "cross" not in _video_off(root):   # (step 2c) the crossings, in memory - as slice groups them
        from studio import footcross as FC
        nocross, xc = FC.groups(picks, shots, reg, plan, wd.get("words") or [], prof, counts, rec.get("seed") or _seed(slug),
                                log=print if show else None)
        counts.update(xc)
    if show:
        print(f"{slug}: the profile - {from_line(prof)}")
        for i, s in enumerate(shots):
            sid = str(s.get("id"))
            p, st = picks.get(sid) or {}, float(s.get("start", 0)) if i else 0.0
            d = p.get("d")
            line = (f"{d['kind']} as {d['form']} {st + d['a']:.2f}-{st + d['b']:.2f} s ({d['why']})" if d else
                    f"clean ({bare[sid]})" if sid in bare else "")
            offs = "; ".join([f"overlay {x[0]} {x[1]} left out: {x[2]}" for x in p.get("off") or []]
                             + [f"overlay {x[0]} {x[1]} kept as planned: {x[2]}" for x in p.get("kept") or []])
            bt = _bed_line(d.get("bed"), st, d) if d else ""
            xt, band = _cross_line(p.get("x"), st, FC) if FC is not None else ("", False)
            if line or offs:
                print(f"  shot {sid} @ {st:.1f} s: {line}{' | ' if line and offs else ''}{offs}" + (f" | {bt}" if bt else "")
                      + (f" | {xt}" if xt and not band else ""))
            if xt and (band or not (line or offs)):
                print(f"  shot {sid} @ {st:.1f} s: {xt}")
            if sid in nobed:
                print(f"  shot {sid}: no bed - {nobed[sid]}")
            if sid in nocross:
                print(f"  shot {sid}: no crossing - {nocross[sid]}")
        print(f"  COUNTS {json.dumps(counts)}")
        if FC is not None:
            print("  TABLES CHECK (2c)")
            wl = [w for w in wd.get("words") or [] if isinstance(w, dict)]
            tot = max([float(w.get("e", 0)) + 0.4 for w in wl[-1:]] + [float(shots[-1].get("start", 0)) + 3.0 if shots else 0.0])
            for rule, ok_, detail in FC.tables({"picks": picks}, shots, wd.get("words") or [], tot, prof=prof, rc=FC.slot(plan, prof)):
                print(f"    {'PASS' if ok_ else 'FAIL'} {rule}: {detail}")
    return picks, bare, counts, prof


def _bed_line(bed, st, d):
    """dry's words for a pick's bed: BED veil 0.65 #141417 A-Z s over shots N, M (figure) - stop: why"""
    if not isinstance(bed, dict):
        return ""
    k = f"blur {bed.get('bl')} px" if bed.get("k") == "blur" else str(bed.get("k"))
    over = f"over shots {', '.join(str(x) for x in bed.get('f') or [])}" if bed.get("f") else "over its own shot"
    return (f"BED {k} {float(bed.get('al') or 0):.2f} {bed.get('c')} {st + float(d.get('a') or 0):.2f}-{st + float(bed.get('z') or 0):.2f} s "
            f"{over} ({bed.get('p')})" + (f" - {bed['kw']}" if bed.get("kw") else "") + (f" - stop: {bed['stop']}" if bed.get("stop") else ""))


def _cross_line(x, st, FC):
    """dry's words for a group's first shot (step 2c): CROSS bridge 'V' A-B s over shots N, M - stop: why; a changing value with each
    change's way, shot, word and seconds; CROSS band 'TITLE' A-B s over shots N, M: 1 STEP @ T (shot S), ... -> (words, a band)"""
    if not isinstance(x, dict):
        return "", False
    a, b = st + float(x.get("a") or 0), st + float(x.get("b") or 0)
    over = f"over shots {', '.join(str(m) for m in x.get('f') or [])}" + (f" - stop: {x['stop']}" if x.get("stop") else "")
    if x.get("k") == "band":
        lit = ", ".join(f"{n} {str(t).upper()} @ {st + float(w):.2f} (shot {m})" for n, (t, w, m) in enumerate(x.get("st") or [], 1))
        return f"CROSS band '{str(x.get('ti') or '').upper()}' {a:.2f}-{b:.2f} s {over}: {lit}", True
    vals = [v["text"] if v else str(raw) for v, raw in zip(FC.texts(x), x.get("v") or [])]
    ch, w = x.get("ch") or [], x.get("w") or []
    if not ch:
        return f"CROSS bridge '{vals[0] if vals else ''}' {a:.2f}-{b:.2f} s {over}", False
    how = []
    for j, c in enumerate(ch):
        t = st + float(w[j + 1]) if j + 1 < len(w) else st + float(c[1])
        how.append(f"{c[2]} on shot {c[3]} at {t:.2f} s, {float(c[1]) - float(c[0]):.2f} s")
    return f"CROSS bridge {' -> '.join(vals)} ({'; '.join(how)}) {a:.2f}-{b:.2f} s {over}", False


def _pages(slug):
    out = []
    for name in [slug] + sorted((n for n in os.listdir("projects") if re.fullmatch(re.escape(slug) + r"_p\d+", n)),
                                key=lambda n: int(n.rsplit("_p", 1)[1])):
        pd = os.path.join("projects", name)
        if os.path.isfile(os.path.join(pd, "hf", "footdesign.json")):
            out.append((name, pd))
    return out


def report(slug, frames=None, graphics=False):
    """what the pages drew on their footage, turned off and skipped; frames = a folder (never in the project): three captured frames
    of every element (its entrance, its hold, its exit) from a copy of its page (hyperframes snapshot), its faces boxed red, the
    element green, the zones it kept out of grey. Step 2c: every page's crossings (placed, carried over a part join, not drawn and
    why) and each group's pairing across the joins - formatted here, footcross is never imported; with frames, a crossing's cuts
    (1/30 s either side), changes, step lights and join frames too; graphics: the copy's clips and photos hidden (the graphics alone)"""
    xs = _xpairs(slug)                                 # (step 2c: the parts' crossings by group, for the pairing)
    got, bake = [], [0, 0.0, 0.0, False]            # (step 2b: baked clips, their clip seconds, their FFmpeg seconds, a gen-2 page)
    for name, pd in _pages(slug):
        note = _j(os.path.join(pd, "hf", "footdesign.json")) or {}
        print(f"{name}: switch {note.get('switch')}, gen {note.get('gen')}, {len(note.get('drawn') or [])} drawn, "
              f"{len(note.get('off') or [])} planned overlays off, {len(note.get('skipped') or {})} as planned"
              + (f" - {note['secs']} s, {note.get('frames')} frames read" if "secs" in note else "") + (f" ({note['why']})" if note.get("why") else ""))
        plan = _j(os.path.join(pd, "plan.json")) or {}
        st = {str(s.get("id")): (float(s.get("start", 0)) if i else 0.0) for i, s in enumerate(plan.get("shots") or [])}
        pl = {str(x[0]): x for x in note.get("placed") or []}
        pk = (plan.get("footdesign") or {}).get("picks") if isinstance(plan.get("footdesign"), dict) else None
        for x in note.get("drawn") or []:
            sid, kind, form, a, b = str(x[0]), x[1], x[2], float(x[3]), float(x[4])
            p = pl.get(sid)
            print(f"  shot {sid}: {kind} as {form}, {st.get(sid, 0) + a:.2f}-{st.get(sid, 0) + b:.2f} s on the page"
                  + (f" - {p[1]}, {p[10] if len(p) > 10 else p[2]}, contrast {p[4]}:1 (its worst line), {p[5]} faces"
                     + (", beside its person" if p[6] and form == "name_role" else "") + (", the safe rule" if p[7] else "") if p else ""))
            c = (((pk or {}).get(sid) or {}).get("d") or {}).get("c") if isinstance(pk, dict) else None
            bx = next((y for y in note.get("beds") or [] if str(y[0]) == sid), None)
            got.append((name, pd, sid, form, st.get(sid, 0) + a, st.get(sid, 0) + b,
                        st.get(sid, 0) + float(c[1]) if isinstance(c, list) and len(c) == 2 else None, p, note.get("limits"),
                        [st[str(f)] for f in (bx[7] if bx else []) if str(f) in st]))
        for sid, why in (note.get("skipped") or {}).items():
            print(f"  shot {sid}: as planned - {why}")
        if FEATS.get(_gen(note), 0) & BED:             # (step 2b: the beds, the baked clips - formatted here, footbed never imported)
            bake[3] = True
            ends = {str(s.get("id")): float(s.get("_own_end", s.get("end") or 0) or 0) for s in plan.get("shots") or []}
            for x in note.get("beds") or []:
                sid, t0 = str(x[0]), st.get(str(x[0]), 0)
                rb = ((((pk or {}).get(sid) or {}).get("d") or {}).get("bed") or {}) if isinstance(pk, dict) else {}
                k = x[1] + (f" {rb['bl']} px" if x[1] == "blur" and rb.get("bl") else "") + (f" {rb['c']}" if rb.get("c") else "")
                print(f"  bed under shot {sid}: {k} at {float(x[3]):.2f}{f' ({x[8]})' if len(x) > 8 else ''}, {t0 + float(x[4]):.2f}-"
                      f"{t0 + float(x[6]):.2f} s over {('shots ' + ', '.join(str(f) for f in x[7])) if x[7] else 'its own shot'} ({x[2]}), "
                      f"its card to {t0 + float(x[5]):.2f} s")
            if note.get("baked"):
                print("  baked: " + ", ".join(f"{x[1]} {float(x[2]):.2f} s" for x in note["baked"]))
            for x in note.get("baked") or []:
                sid = str(x[0])
                nxt = [v for v in st.values() if v > st.get(sid, 0)]
                ln = (ends.get(sid) or (min(nxt) if nxt else st.get(sid, 0))) - st.get(sid, 0)
                bake[0], bake[1], bake[2] = bake[0] + 1, bake[1] + 0.3 + max(0.0, ln) + 0.1, bake[2] + float(x[2])
            for sid, why in (note.get("nobed") or {}).items():
                print(f"  shot {sid}: no bed here - {why}")
        pno = _part_no(slug, name)
        pend = _page_len(pd)                           # (its page's own length: the root's data-duration)
        for e in note.get("cross") or []:              # (step 2c: the crossings drawn on this page)
            try:
                f0, k, role, here, a, b = str(e[0]), str(e[1]), str(e[4]), [str(m) for m in e[5]], float(e[6]), float(e[7])
            except (TypeError, ValueError, IndexError):
                continue
            seen = (xs.get((f0, str(e[2]))) or []) if pno else []
            prev = [q for q, _r, _k in seen if q < pno]
            print(f"  crossing from shot {f0} ({k}) {a:.2f}-{b:.2f} s on this page "
                  + (f"over shots {', '.join(here)}" if here else "to the part join") + f" - {e[8]}, {e[13]}, contrast {e[17]}:1"
                  + ((f"; carried over the part join, placed as part {max(prev)} noted it" if prev else "; carried over the part join")
                     if role == "cont" else "")
                  + ("; split at the part join: two abutting V2 items in Premiere" if len({q for q, _r, _k in seen}) > 1 else ""))
            px = [f0, e[8], e[13], e[15], e[17], e[18], False, False, [e[9], e[10], e[11], e[12]], [], e[13], []]
            got.append((name, pd, f0, "x" + k, a, b, None, px, note.get("limits"), [],
                        _xframes(e, ((pk or {}).get(f0) or {}).get("x") if isinstance(pk, dict) else None, st, pend)))
        for sid, why in (note.get("nocross") or {}).items():
            print(f"  crossing from shot {sid}: not drawn here - {why}")
    for (f0, _fp), seen in sorted(xs.items(), key=lambda kv: (_idkey(kv[0][0]), kv[0][1])):   # (step 2c: the groups over the joins)
        at = {q: r for q, r, _k in seen}
        for q, r, k in sorted(set(seen)):
            if r != "cont":
                continue
            if q - 1 in at:
                print(f"  shot {f0}'s {k} crosses the join p{q - 1} > p{q} (first + cont: one element)")
            else:
                print(f"WARNING a continuation without its first: shot {f0} in part {q} - render parts {q - 1} and {q} again")
    if bake[3]:
        per = bake[2] / bake[1] if bake[1] else 0.0
        print(f"bake: {bake[0]} clips, {bake[1]:.1f} s of clip, {bake[2]:.1f} s of FFmpeg ({per:.3f} s a clip second); a 20-minute video at "
              f"the cap (90 s of clip): about {90.0 * per:.1f} s")       # (footbed.BAKE_CAP: 45 s of clip per started 10 minutes)
    if frames and got:
        _frames(got, frames, graphics=graphics)
    return got


def _part_no(slug, name):
    """a page's part number (step 2c): <slug>_p<k> -> k, the main page -> 0"""
    return int(name.rsplit("_p", 1)[1]) if re.fullmatch(re.escape(slug) + r"_p\d+", name) else 0


def _page_len(pd):
    """a built page's length in seconds (step 2c): its root's data-duration in hf/index.html - 0.0 when it cannot be read"""
    try:
        with open(os.path.join(pd, "hf", "index.html"), encoding="utf-8", errors="replace") as fh:
            m = re.search(r'id="root"[^>]*?data-duration="([\d.]+)"', fh.read())
        return float(m.group(1)) if m else 0.0
    except (OSError, ValueError):
        return 0.0


def _xpairs(slug):
    """every part page's crossings by group (step 2c): {(first, fp): [(part, role, k)]} - the main page left out"""
    out = {}
    for name, pd in _pages(slug):
        pno = _part_no(slug, name)
        for e in (_j(os.path.join(pd, "hf", "footdesign.json")) or {}).get("cross") or [] if pno else []:
            try:
                out.setdefault((str(e[0]), str(e[2])), []).append((pno, str(e[4]), str(e[1])))
            except (TypeError, IndexError):
                continue
    return out


def _xframes(e, x, st, pend):
    """a crossing's frames on its page (step 2c, page seconds): 1/30 s either side of each cut it holds over, 0.2 s after each change
    and each step light, the page's last frame when it runs to the page's end, 0.00 s on a continuation page -> [(tag, t)]"""
    out = []
    try:
        f0, role, here, a, b = str(e[0]), str(e[4]), [str(m) for m in e[5]], float(e[6]), float(e[7])
    except (TypeError, ValueError, IndexError):
        return out
    cuts = sorted(st[m] for m in here if m in st and a + 1e-6 < st[m] < b - 1e-6)
    for i, c in enumerate(cuts, 1):
        out += [(f"4cut{i}a", c - 1 / 30), (f"4cut{i}b", c + 1 / 30)]
    if isinstance(x, dict):
        fs, offs = [str(m) for m in x.get("f") or []], [float(o) for o in x.get("o") or []]
        t0 = st.get(f0)
        if t0 is None:                                 # (a continuation page: its first shot's start from a member's offset)
            t0 = next((st[m] - offs[fs.index(m)] for m in here if m in st and m in fs and fs.index(m) < len(offs)), None)
        if t0 is not None:
            for i, c in enumerate(x.get("ch") or [], 1):
                if a <= t0 + float(c[1]) + 0.2 <= b:
                    out.append((f"4chg{i}", t0 + float(c[1]) + 0.2))
            for i, (_t, w, _m) in enumerate(x.get("st") or [], 1):
                q = float(w) - LEAD                    # (the light: its word - the lead, moved off a cut as the band does)
                for c in offs:
                    if q < c + 0.1 and q + 0.25 > c - 0.1:
                        q = c + 0.1
                if a <= t0 + q + 0.2 <= b:
                    out.append((f"4step{i}", t0 + q + 0.2))
    if pend > 0 and b >= pend - 0.06:
        out.append(("5join_end", pend - 1 / 30))
    if role == "cont":
        out.append(("5join_start", 0.0))
    return out


def _boxes(png, p, lim):
    """a proof frame: the faces the drawer kept out (red), the element (green), the zones it kept out of - the margins, the lowest
    line, the furniture (grey)"""
    try:
        from PIL import Image, ImageDraw
        im = Image.open(png).convert("RGB")
        sx, sy = im.width / 1920.0, im.height / 1080.0
        dr = ImageDraw.Draw(im)
        box = lambda b, col, w_: dr.rectangle([b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy], outline=col, width=w_)
        if isinstance(lim, dict):
            m, low = float(lim.get("margin") or 40), float(lim.get("lowest") or 860)
            box((m, m, 1920 - m, low), (150, 150, 150), 2)
        for f in (p[11] if p and len(p) > 11 else []):
            box(f, (150, 150, 150), 3)
        for f in (p[9] if p and len(p) > 9 else []):
            box(f, (235, 40, 40), 3)
        if p and len(p) > 8:
            x, y, w, h = p[8]
            box((x, y, x + w, y + h), (40, 220, 90), 3)
        im.save(png)
    except Exception:                                  # noqa: BLE001 - a proof frame without its boxes
        pass


def _frames(got, out, graphics=False):
    """three frames of every drawn element - its entrance (0.15 s in), its hold (the middle; a counting number once its count is
    over), its exit (0.1 s before it leaves) - captured by HyperFrames from a COPY of its page (vendor.localize on the copy: the page
    itself is never touched), each with its boxes (_boxes)"""
    import glob
    import shutil
    import subprocess
    import tempfile
    from studio import reapborrow as RB, vendor
    os.makedirs(out, exist_ok=True)
    by = {}
    for name, pd, sid, form, a, b, ce, *more in got:
        by.setdefault((name, pd), []).append((sid, form, a, b, ce, more[0] if more else None, more[1] if len(more) > 1 else None,
                                              more[2] if len(more) > 2 else [], more[3] if len(more) > 3 else []))
    n = 0
    for (name, pd), els in by.items():
        tmp = tempfile.mkdtemp(prefix="fdframes_")
        try:
            hf = os.path.join(tmp, "hf")
            shutil.copytree(os.path.join(pd, "hf"), hf)
            vendor.localize(hf)
            if graphics:                               # (step 2c: the graphics alone - the COPY's clips and photos hidden)
                ip = os.path.join(hf, "index.html")
                with open(ip, encoding="utf-8", newline="") as fh:
                    doc = fh.read()
                with open(ip, "w", encoding="utf-8", newline="") as fh:
                    fh.write(doc.replace("</head>", "<style>video,.clip.media{opacity:0!important}</style></head>", 1))
            ts, tags = [], []
            for sid, form, a, b, ce, p, lim, cuts, xf in els:
                hold = (a + b) / 2 if ce is None else min(max((a + b) / 2, ce + 0.15), b - 0.3)
                for tag, t in (("1entrance", a + 0.15), ("2hold", hold), ("3exit", b - 0.1)) + tuple(
                        (f"4cut{i}", c + 0.2) for i, c in enumerate(cuts, 1)) + tuple(xf):   # (2b: 0.2 s after each cut under a bed; 2c's)
                    ts.append(round(t, 2))
                    tags.append((f"{name}_s{sid}_{form}_{tag}", p, lim))
            od = os.path.join(tmp, "snaps")
            at = sorted(set(ts)) if any(e_[8] for e_ in els) else ts   # (step 2c: a page with a crossing asks each moment once, in order -
            subprocess.run(RB.hf_cmd() + ["snapshot", hf, "--at", ",".join(f"{t:.2f}" for t in at), "--no-end", "-o", od, "--describe",
                                          "false"], capture_output=True, text=True, errors="replace", timeout=900,
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            fs = sorted(glob.glob(os.path.join(od, "frame-*.png")))
            pairs = ([(fs[at.index(t)], tg, t) for tg, t in zip(tags, ts)] if at is not ts and len(fs) == len(at)
                     else list(zip(fs, tags, ts)))      # its group's card and its frames share their moments)
            for f, (tag, p, lim), t in pairs:
                dst = os.path.join(out, f"{tag}_{t:.2f}s.png")
                shutil.copyfile(f, dst)
                _boxes(dst, p, lim)
                n += 1
            if len(fs) != len(at):
                print(f"  {name}: {len(fs)} frames captured of {len(at)} asked")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{n} frames -> {out} (faces red, the element green, the zones it kept out of grey)")
    return n


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # (a name with an accent prints as "?" on a cp1252 console, never a crash)
    args = sys.argv[1:]
    if not args or args[0] not in ("status", "dry", "report") or (args[0] != "status" and len(args) < 2):
        sys.exit(__doc__)
    if args[0] == "status":
        status()
    elif args[0] == "dry":
        dry(args[1])
    else:
        report(args[1], frames=args[args.index("--frames") + 1] if "--frames" in args[2:-1] else None, graphics="--graphics" in args[2:])
