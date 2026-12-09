# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE DIAGRAM DESIGNER (Video Reaper phase 3, 2026-11-16 - ON since 2026-11-27: studio/reapdesign.py's one switch). About half of a
GTA 6 channel's graphics were a NEW animated diagram per sentence - maps with pins, gauges, phone screens, 3D street diagrams, figures,
charts - and no reap could rebuild them: the protocol never builds one-offs and the studio had no way to draw a picture nobody made
in advance. Now the planner (or the graphics agents) writes a small SCENE for the sentence and ONE generic template draws any such
scene in the reaped style's own colours and fonts: each element builds in on its word under a light camera move.

A SCENE (what a planner writes on a shot, as the template of the style - studio/reapdesign.py names it <style id>_<what>):
  {"type": "<id>_diagram", "title": "<0-5 words>", "backdrop": "stage", "camera": "push", "items": [<element>, ...]}
  2-8 elements, in the order they build; each on its own "at_word" (a word of that shot's sentence - hf_build puts it on that word,
  studio/tplsync.py line_times). x / y = 0-1 of the frame (0, 0 = top left); every text 1-4 words.
  pin       {x, y, label}                              a map pin dropping on its place, a pulse ring, its label
  zone      {x, y, r, label, style}                    an area / search circle (r = 0.04-0.45 of the frame's height; style ring | heat)
  road      {points: [[x, y], ...], label, arrow}      a route drawn on (2-12 points; arrow: true = an arrow head at its end)
  street    {from: [x, y], to: [x, y], label, width}   a street band with its centre line (width 0.03-0.15)
  building  {x, y, w, floors | h, label}               an isometric building rising from its base (x, y = the middle of its base)
  figure    {x, y, h, count, pose, label}              people in a neon outline (x, y = their feet; h 0.08-0.5; count 1-8;
                                                       pose stand | walk | point)
  arrow     {from, to, label, bend}                    an arrow drawn on: from / to = a place [x, y] or "<an element's label>" (its
                                                       title / text, or its item number) - named, it runs edge to edge, 14 px off
                                                       each element's box; bend -1 .. 1 curves it; its label beside the line
  pipe      {from, to, label}                          a dotted pipe: its tube drawn on, then dots flowing along it from "from" to
                                                       "to" until the shot's end - its ends as an arrow's (a place or an element's
                                                       label, joined edge to edge; one it cannot place or join leaves it out), its
                                                       label beside the tube
  label     {x, y, text}                               a text pill
  gauge     {x, y, value, text, label, size}           a dial whose needle sweeps to value (0-100); text = what it reads ("87%")
  phone     {x, y, title, rows: [...], h, look}        a phone screen: its app bar's title and up to 5 rows - look list (the rows
                                                       as a list, as before) | chat (message bubbles, one side then the other) |
                                                       app (an app's home screen: rounded tiles above 3 rows at most)
  chart     {x, y, w, h, type, values: [...], labels: [...], title}   2-8 bars (type bar) or a line (type line)
  stat      {x, y, value, prefix, suffix, label}       a big number counting up (value = the number as the narrator says it)
  card      {x, y, w, title, lines: [...]}             a glass card: a title and up to 4 lines
  keypad    {x, y, code, label, size}                  a key panel (3 x 4 keys) someone types a code on: each digit lights its key in
                                                       turn and fills a dot of its display - dots, never the digits (code = 0-8
                                                       digits, any other character dropped; size 0.25-0.7 of the frame's height)
  note      {x, y, text | lines: [...], label}         a sticky note pinned at a slight angle: 1-4 short lines in the style's text
                                                       face, as written (never in capitals); its text is never its label too
  sign      {x, y, text, label}                        a warning sign: a triangle with "!" over a plate with its words; it pops in
                                                       and blinks twice
  door      {x, y, h, label, open}                     a door in a thick accent frame: on its word it swings open on its hinge and
                                                       light spills from the gap across the floor (h = 0.25-0.75 of the frame's
                                                       height; open: false keeps it shut - a line of light under it)
  console   {x, y, w, label}                           a game console: its box with a light strip drawn on and a controller's outline
                                                       in front of it (w = 0.16-0.5 of the frame's width)
  backdrop = stage (the style's own stage colour, a faint grid) | map (the member's map file - app.reaper slot <id> map - with its
    credit chip; else, on a GTA style, the studio's own painted Leonida map; else a drawn map; a backdrop: the pins stand where the
    scene puts them) | grid (a blueprint grid) | footage (the elements over the shot's own picture, dimmed) | plain
  camera   = push (a slow push in, drifting toward each new element; it ENDS with every element and label inside the frame, under
    the title and centred) | pan | tilt (the stage settles from a tilt) | still
What it does with a scene it cannot draw as asked (scene(): each change said in the build log, never a stopped render):
  an element of a kind it does not know becomes a label when it has words (else it is left out); a bare text item is a label; a
  place off the frame is brought in; a number that is no number takes the kind's default ("87%" is 87; a stat whose value is words
  shows them as written, no count); an arrow / street / road with no ends it can place is left out, and so is an arrow whose end
  names no element of the scene (no drawn one's label / title / text / item number - the arrow itself, another arrow and one past
  MAX_ITEMS are none) or whose two elements stand too close for it (under 40 px between their boxes); more than MAX_ITEMS elements:
  the first ones; an unknown backdrop / camera: the stage / the push;
  rows / lines / labels written as ONE text: its parts at its commas (a number's own comma kept: "$1,200"), a {"text": ...} row: its
  words; a chart whose values are no list ("60, 70", 1200) is left out - never bars of its letters;
  a scene with NOTHING it can draw raises ValueError - hf_build rolls the template back and the shot keeps its own picture.
Examples (EXAMPLES, the planners get three of them in the style's notes - studio/reapdesign.py):
  "The airport is 40 minutes from the old town, and the bank sits downtown." ->
    {"title": "THE ROUTE", "backdrop": "map", "items": [{"kind": "pin", "x": 0.26, "y": 0.64, "label": "AIRPORT", "at_word":
    "airport"}, {"kind": "pin", "x": 0.66, "y": 0.4, "label": "OLD TOWN", "at_word": "old"}, {"kind": "road", "points": [[0.26, 0.64],
    [0.46, 0.56], [0.66, 0.4]], "label": "40 MIN", "at_word": "minutes"}, {"kind": "zone", "x": 0.8, "y": 0.68, "r": 0.1, "label":
    "DOWNTOWN", "at_word": "downtown"}]}
  "Demand sits at 80 percent: the tickets sold out in 45 seconds." -> a gauge (value 80, text "80%") + a stat (45, suffix " SEC")
  "Her phone gets the tip: the bank moves its cash tonight." -> a phone (rows NEW TIP / BANK VAN / TONIGHT) + a building + an arrow
  "Fans lined up: the first game sold for 60 dollars, the new one for 70." -> a bar chart (60, 70) + a walking crowd of figures
Drawing: HyperFrames HTML (absolute elements + inline SVG) and GSAP on the page's one paused timeline - fromTo tweens with fixed start
values only (every capture worker draws the same frame), counters through toLocaleString("en-US") (hf_build writes them in the
video's own language), its CSS scoped to the call's element (two styles on one page keep their own looks).
The look (colours + fonts): studio/reapdesign.py look(<style id>) - the style's own palette and faces (studio/reapborrow.py palette /
font_target); without one (a test, a catalog page) the page theme's accent and background.
2026-11-16 review (group 1 of 2): every element keeps ITS plan item's word when the scene leaves another out (plan_times; hf_build's
build log says the times it used: told); a text over its length keeps its first whole words (said); pills, stats, gauges, phones,
cards and charts are measured in the look's own faces (text_px: the font file, PIL) and kept inside box(camera) - the part of the
frame they stay in under the camera's move - and a pin's label takes the pin's other side rather than slide over it; the phone fits
its title on one line and its rows in 2 lines; the ground (stage glow, grid, a drawn map, a building's faces) is drawn in the
stage's own tone + the accent's tint - accent2 is for highlights - and a light stage (a cream page) draws in the light mode.
2026-11-16 review (group 2 of 2): every label pill is drawn on ONE top layer after the elements (_Draw.labels), at the first of its
places that covers no other element and no pill placed before it - in its element's own layer a later element hid it (a hotel on
Ocean Drive covered the street's name); a string where a list goes was split into its letters (see above); a chart's values are
written in the video's own language (studio/vlang.py num, as its stat counter); shown() names every number a scene shows, for the
graphics merge's "said in that shot" check (plan_gemini.unsaid_numbers - it read only a flat template's value / count / pct).
2026-11-26 (the release fixes, Fix 6): a "map" backdrop with no map file of the member's lays, on a GTA style, the studio's own
painted Leonida map (game_map: its wrapper in studio/reapdesign.py passes it - any other style keeps the drawn map) under the stage
colour's tint and the faint grid - never a filter, no credit chip; and no label pill sits on a zone's circle (the 11-17 re-reap: the
LAST SEEN pill sat on it): labels() takes no place whose box comes within RING_BAND px of a ring (D.rings - fully inside or outside
it is fine; its own place's ways out of a ring it meets are tried last), and a zone's own pill keeps RING_GAP px off its circle -
above, below, then beside it - the Designer only (selftest 10.6).
2026-11-26 (the release fixes, Fix 2a): an arrow joins two elements BY NAME - an end may name an element's label / title / text (any
case; else its whole words; else an item's number: scene() joins it, from_k / to_k) and the arrow then runs edge to edge, 14 px off
each box (studio/scenes.py _ex_clip's rule); a place end on an element snaps to it; its label sits beside the line, at the curve's
middle, and no label pill is put on an arrow's line (labels()) - the Designer only: draw_layer, Rona Studio scenes, draws as before
(selftest 10.0 holds that; 10.2a the arrows).
2026-11-26 (the release fixes, Fix 3a): the push ENDS framed - once labels() has placed every pill, diagram_scene gives _camera the
box of all it drew (_cam_box: every element's box + every pill) and where to frame it (_cam_area: MARGIN px in, under the title -
studio/scenes.py _under_title's rule); _cam_fit picks the end scale (CAM_REACH's 1.07 at most, PUSH_MIN at least) and the x / y that
centre that box, never past what its ground covers (the studio's stage: OVERSCAN px past the frame; footage: its dim; the style's own
stage, which never moves: no limit) - the scale runs 1.0 -> that end over the shot, the drift keys before the last stay, the LAST one
moves to that x / y and holds; still / pan / tilt and a _camera call with no fit draw as before (selftest 10.3a).
2026-11-26 (the release fixes, Fix 2b): a PIPE - a tube drawn on between two elements (or places), then dots flowing along it from
its "from" to its "to" until the template's end (accent2, a '2 22' dash; one fromTo of fixed values, a loop: the built time,
ctx._built_at, never waits for it) - its ends as an arrow's (LINKS: _join, _ends), its label beside its tube (selftest 10.2b).
Selftest: python tools/reaper_design_selftest.py (3, 5, 7, 8)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import colorsys, hashlib, html, json, math, os, random, re

W, H = 1920, 1080
FOOT_FADE = 0.3    # (RI3 SC4d) a scene over footage fades out over its last 0.3 s (draw_layer) - the seek QA reads it from here
OVERSCAN = 90      # (RI3 SC3) the stage's overscan: .rdz-stage starts this far outside the frame on every side (a pan never shows an edge)
KINDS = ("pin", "zone", "road", "street", "building", "figure", "arrow", "pipe", "label", "gauge", "phone", "chart", "stat", "card",
         "keypad", "note", "sign", "door", "console")
BACKDROPS = ("stage", "map", "grid", "footage", "plain")
CAMERAS = ("push", "pan", "tilt", "still")
MAX_ITEMS = 8
EDGE = 0.04                                     # (x / y kept this far inside the frame)
TEXT_MAX, TITLE_MAX = 28, 60
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts")
MONT = {500: "Montserrat-Medium.ttf", 600: "Montserrat-SemiBold.ttf", 700: "Montserrat-Bold.ttf", 800: "Montserrat-ExtraBold.ttf",
        900: "Montserrat-Black.ttf"}                    # (the page's own Mont: studio/motion.py font_css)
# the camera's reach (2026-11-16 review): its scale at the end and how far it drifts (px, x / y) - a text kept inside box() stays in
# the frame for the whole shot (push: 1.07 + a drift of up to 60 / 40 px toward each new element)
CAM_REACH = {"still": (1.0, 0, 0), "push": (1.07, 60, 40), "pan": (1.05, 54, 0), "tilt": (1.04, 0, 46)}
PUSH_MIN, PUSH_STEP = 0.95, 0.005               # (2026-11-26, Fix 3a) the Designer's push ENDS framing all it drew (_cam_fit):
#                                                 its end scale 1.07 at most, never under PUSH_MIN, tried lower in PUSH_STEP steps
#                                                 until it fits; its last key may move past CAM_REACH's drift to centre it
MARGIN = 28
TRACK = 12                                      # (over the shot's footage / card: tracks 0-1, under the overlays the style adds)
LINKS = ("arrow", "pipe")                       # (2026-11-26) the kinds that JOIN two elements: drawn after every other one, each
#                                                 end a place [x, y] or an element's name (scene() joins it: from_k / to_k - _ends)
GAP, LINK_MIN, SNAP = 14, 40, 24                # a joined end this far off its element's box / the shortest arrow left between two
#                                                 boxes / a place end this close to a box is that element's (px - studio/scenes.py
#                                                 EX_GAP / EX_MIN's rule)
PIPE_R, PIPE_FLOW = 15, 150                     # (2026-11-26) a pipe's half width, its edge in (px) / its dots' speed (px a second:
#                                                 37.5 px in 0.25 s, never a whole 24 px dot: two frames differ - selftest 10.2b)
SYN = {"marker": "pin", "location": "pin", "place": "pin", "area": "zone", "circle": "zone", "radius": "zone", "heat": "zone",
       "route": "road", "path": "road", "line": "road", "lane": "street", "house": "building", "tower": "building", "person": "figure",
       "flow": "pipe", "tube": "pipe",          # (2026-11-26: a dotted pipe, Fix 2b)
       "people": "figure", "crowd": "figure", "player": "figure", "text": "label", "tag": "label", "pill": "label", "meter": "gauge",
       "dial": "gauge", "speedometer": "gauge", "app": "phone", "screen": "phone", "graph": "chart", "bars": "chart", "number": "stat",
       "counter": "stat", "count": "stat", "panel": "card", "code": "keypad", "pin pad": "keypad", "pinpad": "keypad",
       "key pad": "keypad", "sticky": "note", "sticky note": "note", "post-it": "note", "postit": "note", "warning": "sign",
       "doors": "door", "doorway": "door", "entrance": "door", "front door": "door", "back door": "door", "game console": "console",
       "games console": "console", "gaming console": "console", "playstation": "console", "ps5": "console", "xbox": "console",
       "controller": "console", "gamepad": "console",
       "warning sign": "sign"}                     # (2026-11-26: a "note" is its own kind now - a sticky note, no more a card)


def esc(s):
    return html.escape(str(s), quote=True)


# ================================================================================================ colours
def _hex(c, d="#000000"):
    c = str(c or "").strip()
    if re.fullmatch(r"#[0-9A-Fa-f]{3}", c):
        c = "#" + "".join(x * 2 for x in c[1:])
    return c.upper() if re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else d


def _rgb(c):
    c = _hex(c)
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, k):
    """colour a -> b by k (0-1) as #RRGGBB"""
    ra, rb = _rgb(a), _rgb(b)
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(x + (y - x) * k))) for x, y in zip(ra, rb))


def rgba(c, a):
    r, g, b = _rgb(c)
    return f"rgba({r},{g},{b},{max(0.0, min(1.0, a)):.3f})"


def lum(c):
    """relative luminance 0-1"""
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(c)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def turn(c, deg):
    """the hue of c turned by deg (its lightness / saturation kept)"""
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in _rgb(c)])
    r, g, b = colorsys.hls_to_rgb((h + deg / 360) % 1, l, s)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def apart(c, stage, gap=0.08):
    """c's own hue + saturation, its lightness moved away from the stage's until their luminance differs by gap (a second colour that
    sank into the stage - 2026-11-16 review: it was swapped for an invented hue)"""
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in _rgb(c)])
    up, out = lum(stage) < 0.5, _hex(c)
    for _ in range(48):
        if abs(lum(out) - lum(stage)) >= gap:
            break
        l = min(0.96, l + 0.02) if up else max(0.04, l - 0.02)
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        out = "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))
    return out


def finish_look(lk):
    """a look with every key the templates read: accent, accent2 (highlights), light, stage, dark, ink (text on the stage), panel (a
    pill / card's ground), line (a pill's edge), mode (dark / light: from the stage - a cream page draws light), tone (the stage's own
    glow: the ground - a floor, a drawn map's land, a building's faces), tint (the accent's light tint: grid lines, coasts), display /
    text (font families), faces [(alias, file, weight)], files (the text face's [(family, file, weight)] - texts are measured in them).
    2026-11-16 review: accent2 drew the ground (a peach second colour gave an orange grid on a brown floor) - it is kept for highlights;
    a style's own second colour is never swapped for an invented hue (only one with none gets a turn of its accent)"""
    lk = dict(lk or {})
    acc = _hex(lk.get("accent"), "#F5A524")
    stage = _hex(lk.get("stage") or lk.get("dark"), "#0B0D14")
    mode = "light" if lum(stage) > 0.42 else "dark"
    light = _hex(lk.get("light"), "#F4F6F8")
    if lum(light) < 0.55:
        light = "#F4F6F8"
    dark = _hex(lk.get("dark"), stage if mode == "dark" else "#14161C")
    if lum(dark) > 0.3:
        dark = "#14161C"
    a2 = _hex(lk.get("accent2"), "")
    if not a2 or a2 == acc:
        a2 = turn(acc, 150)                         # (no second colour of its own)
    elif abs(lum(a2) - lum(stage)) < 0.08:
        a2 = apart(a2, stage)                       # (its own, lifted off the stage)
    ink = light if mode == "dark" else dark
    tone = _hex(lk.get("tone"), "") or mix(stage, acc, 0.3 if mode == "dark" else 0.14)
    out = dict(lk, accent=acc, accent2=a2, light=light, stage=stage, dark=dark, mode=mode, ink=ink, tone=tone,
               tint=mix(acc, light, 0.45) if mode == "dark" else mix(dark, acc, 0.35),
               panel=mix(stage, "#000000", 0.35) if mode == "dark" else mix(stage, "#FFFFFF", 0.75),
               line=mix(stage, ink, 0.28))
    out["display"] = str(lk.get("display") or "Mont")
    out["text"] = str(lk.get("text") or "Mont")
    out["faces"] = [tuple(map(str, f[:3])) for f in lk.get("faces") or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
    out["files"] = [tuple(map(str, f[:3])) for f in lk.get("files") or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
    return out


def ctx_look(ctx):
    """no style's look given: the page theme's own accent + background (a catalog page, a test)"""
    th = getattr(ctx, "theme", None) or {}
    return finish_look({"accent": getattr(ctx, "accent", None) or th.get("accent"), "stage": th.get("background") or "#0B0D14"})


def faces_css(lk):
    return "".join(f"@font-face{{font-family:'{a}';src:url('fonts/{f}');font-weight:{w}}}" for a, f, w in lk.get("faces") or []
                   if re.fullmatch(r"[\w .\-]{1,60}", a) and re.fullmatch(r"[\w .\-]{1,120}", f) and re.fullmatch(r"[\d ]{1,9}", w))


def _fam(name):
    return "'" + re.sub(r"[^\w .\-]", "", str(name or "Mont"))[:60] + "'"


# ================================================================================================ the scene's checks
def _num(v, d=None, lo=None, hi=None):
    """a number from a number or a text that holds one ("87%", "1,200") - d when none; kept inside lo / hi"""
    if isinstance(v, bool):
        return d
    try:                                               # (RI3 S0 review: 10**400 / a 400-digit text raised OverflowError)
        fin = isinstance(v, (int, float)) and math.isfinite(v)
    except OverflowError:
        return d
    if fin:
        n = float(v)
    else:
        m = re.search(r"-?\d[\d,]*(?:\.\d+)?", str(v or ""))
        if not m:
            return d
        try:
            n = float(m.group(0).replace(",", ""))
        except ValueError:
            return d
    if lo is not None:
        n = max(lo, n)
    if hi is not None:
        n = min(hi, n)
    if not math.isfinite(n):                           # (a text of 400 digits reads as inf: no number)
        return d
    return int(n) if abs(n) < 1e15 and n == int(n) else n


def _txt(v, n=TEXT_MAX):
    """one line of words, n characters at most - a longer text keeps its first WHOLE words (2026-11-16 review: 'INTERNATIONAL
    AIRPORT TERMINAL' showed as '... TERMIN'); one word longer than n alone is cut inside it"""
    s = " ".join(str(v if v is not None else "").split())
    if len(s) <= n:
        return s
    head = s[:n + 1].rsplit(" ", 1)[0].rstrip() if " " in s[:n + 1] else ""
    return head or s[:n].rstrip()


def _said_cut(why, raw, kept, what):
    """the build log's words for a text _txt shortened (scene(): every change is said)"""
    full = " ".join(str(raw if raw is not None else "").split())
    if full and kept != full:
        why.append(f"{what} {full[:40]!r} cut to {kept!r} (its first whole words)")


_PARTS = re.compile(r"\s*(?:(?<!\d),|,(?!\d)|;|\n)\s*")      # (a comma between two digits is a number's own: "$1,200")


def _texts(v, what, why):
    """a list field (rows, lines, labels) -> its texts. 2026-11-16 review: a string where a list goes was split into its letters (a
    phone's rows N / E / W / T / I) and a dict row drew its Python repr: a list as it is (a dict in it gives its text / label / title /
    name; a number stays as written; anything else is left out, said); ONE text: its parts at its commas (said); else none (said)"""
    if v is None or (isinstance(v, (str, list, tuple, dict)) and not v):
        return []
    if isinstance(v, str):
        parts = [x for x in _PARTS.split(v) if x.strip()]
        if len(parts) > 1:
            why.append(f"its {what} written as one text - its {len(parts)} parts at its commas")
        return parts
    if isinstance(v, dict):
        v = [v]
    if not isinstance(v, (list, tuple)):
        why.append(f"its {what} {str(v)[:20]!r} are no list - left out")
        return []
    out = []
    for x in v:
        if isinstance(x, dict):
            x = next((x[k] for k in ("text", "label", "title", "name") if isinstance(x.get(k), (str, int, float))
                      and not isinstance(x.get(k), bool) and str(x[k]).strip()), None)
        if x is None or isinstance(x, bool) or not isinstance(x, (str, int, float)):
            why.append(f"one of its {what} is no text - left out")
            continue
        out.append(x)
    return out


# ================================================================================================ text widths (2026-11-16 review)
_TTF = {}


def face_file(lk, fam, weight=700):
    """the font file of library/fonts a family is drawn from at a weight: the look's own faces (its display face, its text face's
    files - studio/reapdesign.py look()), else the page's Mont - None when unknown"""
    best = None
    for a, f, w in list(lk.get("faces") or []) + [tuple(map(str, x[:3])) for x in lk.get("files") or [] if len(x) >= 3]:
        if a != fam:
            continue
        ws = [int(x) for x in str(w).split() if x.isdigit()] or [400]
        d = 0 if min(ws) <= weight <= max(ws) else min(abs(weight - min(ws)), abs(weight - max(ws)))
        if best is None or d < best[0]:
            best = (d, f)
    if best:
        return best[1]
    return MONT[min(MONT, key=lambda k: abs(k - weight))] if fam == "Mont" else None


def text_px(lk, text, px, fam, weight=700, ls=0.0, upper=True):
    """the width (px) one line of text takes on the page: its face's own file measured (PIL; a variable font at that weight;
    letter-spacing ls em after every letter, as Chrome draws it) + 2 % - a wide 0.72 em a letter when the file cannot be read"""
    t = str(text if text is not None else "")
    t = t.upper() if upper else t
    f = face_file(lk, fam, weight)
    try:
        key = (f, weight)
        fo = _TTF.get(key)
        if fo is None:
            from PIL import ImageFont
            fo = ImageFont.truetype(os.path.join(FONTS, f), 200)
            try:
                axes = fo.get_variation_axes()
                if axes:
                    fo.set_variation_by_axes([max(a.get("minimum", weight), min(a.get("maximum", weight), weight))
                                              if str(a.get("name", b"")).lower().find("weight") >= 0 else a.get("default", 0)
                                              for a in axes])
            except Exception:                           # noqa: BLE001 - (not a variable font)
                pass
            _TTF[key] = fo
        return (fo.getlength(t) * px / 200 + ls * px * len(t)) * 1.02
    except Exception:                                   # noqa: BLE001 - a width estimate, never a failed card
        return len(t) * px * (0.72 + ls)


def box(camera):
    """(x0, y0, x1, y1) px of the frame a text / card placed inside stays in for the WHOLE shot under that camera move (CAM_REACH)"""
    s, dx, dy = CAM_REACH.get(camera, CAM_REACH["push"])
    hx, hy = (W / 2 - MARGIN - dx) / s, (H / 2 - MARGIN - dy) / s
    return (W / 2 - hx, H / 2 - hy, W / 2 + hx, H / 2 + hy)


def pill_w(lk, text, sub=""):
    """a label pill's width (px): its padding + accent bar + its text (+ its sub text) in the look's text face (.rdz-pill)"""
    w = 14 + 6 + 12 + 20 + 4 + text_px(lk, text, 30, lk.get("text") or "Mont", 800, 0.05)
    return w + (12 + text_px(lk, sub, 22, lk.get("text") or "Mont", 800, 0.08) if sub else 0)


def _pt(v):
    """[x, y] of the frame (0-1, brought inside) | None"""
    if isinstance(v, dict):
        v = [v.get("x"), v.get("y")]
    if not isinstance(v, (list, tuple)) or len(v) < 2:
        return None
    x, y = _num(v[0]), _num(v[1])
    if x is None or y is None:
        return None
    return [round(max(EDGE, min(1 - EDGE, float(x))), 4), round(max(EDGE, min(1 - EDGE, float(y))), 4)]


def _affix(v, n):
    """a prefix / suffix: its own spaces kept (" SEC" stays apart from its number), one at most each side"""
    s = re.sub(r"\s+", " ", str(v if v is not None else ""))
    return s[:n]


def _default_xy(k, n):
    """a place for an element that names none: a row across the middle"""
    cols = max(1, min(4, n))
    return [round(0.2 + 0.6 * ((k % cols) + 0.5) / cols, 4), round(0.42 + 0.22 * (k // cols), 4)]


def scene(items, title="", backdrop="stage", camera="push"):
    """a planner's scene -> {"items": [elements it draws], "index": [each one's place in the plan's items], "of": how many the plan
    gave, "title", "backdrop", "camera", "notes": [what it changed, in words]} - see the module doc; an arrow whose end names an
    element has from_k / to_k, that element's place in "items" (_join - 2026-11-26). ValueError when nothing in it can be drawn"""
    notes, out, idx = [], [], []
    raw = items if isinstance(items, (list, tuple)) else ([items] if isinstance(items, (dict, str)) else [])
    if not isinstance(items, (list, tuple)):
        notes.append("items is no list of elements")
    for k, it in enumerate(raw):
        el, why = _element(it, k, len(raw))
        if why:
            notes.append(f"element {k + 1}: {why}")
        if el is not None:
            out.append(el)
            idx.append(k)
    cut = list(zip(idx[MAX_ITEMS:], out[MAX_ITEMS:]))   # (2026-11-26: an arrow that names one of these is told it is not drawn)
    if len(out) > MAX_ITEMS:
        notes.append(f"{len(out)} elements - the first {MAX_ITEMS} drawn (at most {MAX_ITEMS} in one diagram)")
        out, idx = out[:MAX_ITEMS], idx[:MAX_ITEMS]
    out, idx = _join(out, idx, cut, notes)          # (2026-11-26: the arrows' named ends -> the elements they join, after the cut)
    if not out:
        raise ValueError("nothing in its scene can be drawn (no element of a kind it draws, no words for a label)")
    t = _txt(title, TITLE_MAX)
    if len(" ".join(str(title or "").split())) > TITLE_MAX:
        notes.append(f"its title cut to its first whole words ({TITLE_MAX} characters at most)")
    bd = str(backdrop or "stage").strip().lower()
    if bd not in BACKDROPS:
        notes.append(f"backdrop {str(backdrop)[:20]!r} is none of {' / '.join(BACKDROPS)} - the stage")
        bd = "stage"
    cm = str(camera or "push").strip().lower()
    if cm not in CAMERAS:
        notes.append(f"camera {str(camera)[:20]!r} is none of {' / '.join(CAMERAS)} - the push")
        cm = "push"
    return {"items": out, "index": idx, "of": len(raw), "title": t, "backdrop": bd, "camera": cm, "notes": notes}


def _an(kind):
    """a joining kind as the build log names it (2026-11-26): 'an arrow', 'a pipe'"""
    return ("an " if str(kind)[:1] in ("a", "e", "i", "o", "u") else "a ") + str(kind)


def _norm(s):
    """a name as an arrow's end compares it (2026-11-26): any case, its spaces collapsed"""
    return " ".join(str(s).split()).casefold()


def _words(s):
    """a name's whole words, any case"""
    return set(re.findall(r"\w+", str(s).casefold()))


def _names(e):
    """what an arrow's end may call an element by: its label / text / title"""
    return [e[x] for x in ("label", "text", "title") if isinstance(e.get(x), str) and e[x].strip()]


def _find(ref, pool):
    """the element an arrow's end calls (ref: a name or a plan item's number) among pool [(its key, its plan place, element)] -> its
    key | None: the one whose label / text / title the name is (_norm), else the one whose name holds the most of its whole words
    or whose whole words it holds (the first of those), else - digits - the plan item of that number"""
    if isinstance(ref, str):
        n_, ws = _norm(ref), _words(ref)
        hit_ = next((p for p, _i, e in pool if any(_norm(x) == n_ for x in _names(e))), None)
        if hit_ is not None:
            return hit_
        best = (0, None)
        for p, _i, e in pool:
            for x in _names(e):
                xs = _words(x)
                if xs and ws and (xs <= ws or ws <= xs) and len(xs & ws) > best[0]:
                    best = (len(xs & ws), p)
        if best[1] is not None or not re.fullmatch(r"\d{1,3}", ref.strip()):
            return best[1]
        ref = int(ref.strip())
    return next((p for p, i, _e in pool if i == ref - 1), None)


def _join(out, idx, cut, notes):
    """(2026-11-26) the arrows whose ends NAME an element (from_ref / to_ref - _element) -> (out, idx): each kept arrow gets from_k /
    to_k, the place in the final out of the element it joins (_find - never an arrow); one whose end names no element drawn (none of
    the scene, the arrow itself, another arrow, one past MAX_ITEMS - cut: [(its plan place, element)]) or whose two ends name one
    element is left out, said"""
    pool = [(p, i, e) for p, (i, e) in enumerate(zip(idx, out)) if e["kind"] not in LINKS]
    links = [(p, i, e) for p, (i, e) in enumerate(zip(idx, out)) if e["kind"] in LINKS]
    gone, ends = set(), {}
    for p, i, e in links:
        got, why = {}, ""
        for end in ("from", "to"):
            ref = e.get(f"{end}_ref")
            j = None if ref is None else _find(ref, pool)
            if ref is not None and j is None:
                ln, cu = _find(ref, links), _find(ref, [(ci, ci, ce) for ci, ce in cut])
                why = (f"its \"{end}\" names the {e['kind']} itself ({ref!r})" if ln == p else
                       f"its \"{end}\" names {_an(out[ln]['kind'])} (element {idx[ln] + 1}) - {_an(e['kind'])} joins two elements"
                       if ln is not None else
                       f"its \"{end}\" names element {cu + 1}, past the first {MAX_ITEMS} drawn" if cu is not None else
                       f"its \"{end}\" names no element of the scene ({ref!r})")
                break
            if j is not None:
                got[end] = j
        if not why and len(got) == 2 and got["from"] == got["to"]:
            why = "its \"from\" and \"to\" name the same element"
        if why:
            notes.append(f"element {i + 1}: {why} - left out")
            gone.add(p)
        else:
            ends[p] = got
    keep = [p for p in range(len(out)) if p not in gone]
    new = {p: n for n, p in enumerate(keep)}
    for p, got in ends.items():
        for end, j in got.items():
            out[p][f"{end}_k"] = new[j]
    return [out[p] for p in keep], [idx[p] for p in keep]


def plan_times(times, sc):
    """hf_build's `times` - one per item of the PLAN (tplsync.line_times) - as one per element the scene DRAWS: times[its plan place]
    (2026-11-16 review: a scene that left one item out put every element on its own pace - 3 s before its word); times already one
    per drawn element as they are; else None (its own pace)"""
    if not isinstance(times, (list, tuple)):
        return None
    idx = list(sc.get("index") or [])
    if len(times) == sc.get("of") and idx and all(0 <= i < len(times) for i in idx):
        return [times[i] for i in idx]
    return list(times) if len(times) == len(sc.get("items") or []) else None


def told(ctx, sc, used):
    """tells hf_build what the template drew on the words (ctx._times_used: the times its drawn elements USED, the plan items it left
    out, how many the plan gave) - its build log says those, never the plan's (2026-11-16 review)"""
    try:
        ctx._times_used = {"times": [round(float(x), 3) for x in used] if used is not None else None,
                           "left": [k + 1 for k in range(int(sc.get("of") or 0)) if k not in set(sc.get("index") or [])],
                           "of": int(sc.get("of") or 0)}
    except Exception:                                   # noqa: BLE001 - a note, never a failed card
        pass


def shown(tp):
    """what a scene SHOWS that may hold a number, for the graphics merge's "said in that shot" check (plan_gemini.unsaid_numbers, via
    the designed template's _reap_shown - studio/reapdesign.py; 2026-11-16 review: a scene's numbers live in its items, and the merge
    read only a flat template's value / count / pct - a stat 45, a gauge 80 % and a chart 60 / 70 nobody said were kept) ->
    [(where, {"value": what it shows, "suffix" / "label": the words read with it}), ...]: each element scene() DRAWS (one it leaves
    out shows nothing) - a stat's number with its suffix / label (a "K" reads thousands, as a flat stat's), a chart's values (a 0 is
    where its axis starts) and every text: the title, labels, a gauge's reading, rows, lines"""
    tp = tp if isinstance(tp, dict) else {}
    try:
        sc = scene(tp.get("items"), tp.get("title") or "", tp.get("backdrop") or "stage", tp.get("camera") or "push")
    except ValueError:
        return []                                       # (nothing it can draw: hf_build rolls it back - nothing is shown)
    out = [("its title", {"value": sc["title"]})] if sc["title"] else []
    for k, e in zip(sc["index"], sc["items"]):
        at = f"item {k + 1} ({e['kind']})"
        if e["kind"] == "stat":
            out.append((at, {"value": e["value"], "suffix": e.get("suffix") or "", "label": e.get("label") or ""}))
        elif e["kind"] == "chart":
            out += [(at, {"value": v}) for v in e["values"] if v != 0]
        out += [(at, {"value": e[x]}) for x in ("text", "label", "title") if isinstance(e.get(x), str) and e[x]]
        out += [(at, {"value": s}) for x in ("rows", "lines", "labels") for s in e.get(x) or [] if isinstance(s, str) and s]
    return out


def _element(it, k, n):
    """one element -> (its clean dict | None, what was changed '' )"""
    if isinstance(it, str):
        s = _txt(it)
        return ({"kind": "label", "text": s, "x": _default_xy(k, n)[0], "y": _default_xy(k, n)[1]}, "a bare text - drawn as a label") \
            if s else (None, "an empty text - left out")
    if not isinstance(it, dict):
        return None, f"{type(it).__name__} is no element - left out"
    kind = str(it.get("kind") or it.get("type") or "").strip().lower()
    why = []
    if kind not in KINDS and kind in SYN:
        why.append(f"kind {kind!r} drawn as {SYN[kind]!r}")
        kind = SYN[kind]
    # 2026-11-16: a gauge's "text" is its reading and a chart's "title" its title - never copied into its label too (a gauge with
    # only its reading drew "80%" on the dial and again under it); only an explicit "label" is theirs, every other kind as before
    # (2026-11-26) a note's / a sign's "text" is what it SAYS (its lines, its plate) - never its label too: its "label", else its
    # "title" (a heading pill)
    raw_w = it.get("label") or ("" if kind in ("gauge", "chart") else it.get("title") if kind in ("note", "sign") else
                                it.get("text") or it.get("title")) or ""
    words = _txt(raw_w)
    if kind not in KINDS:
        if not words:
            return None, f"kind {kind or '(none)'!r} is no kind it draws ({', '.join(KINDS)}) and it has no words - left out"
        why.append(f"kind {kind or '(none)'!r} is no kind it draws - drawn as a label")
        kind = "label"
    e = {"kind": kind}
    aw = it.get("at_word")
    if isinstance(aw, str) and aw.strip():
        e["at_word"] = aw.strip()[:40]
    if kind in LINKS:                               # (2026-11-26) an end may NAME an element - its label / title / text, or a plan
        for end in ("from", "to"):                  # item's number: scene() joins it (_join) - or be a place [x, y] as before
            v, p = it.get(end), _pt(it.get(end))
            if p is not None:
                e[end] = p
            elif isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= v <= n and float(v).is_integer():
                e[f"{end}_ref"] = int(v)
            elif isinstance(v, str) and _txt(v):
                e[f"{end}_ref"] = _txt(v)
        if any(x not in e and f"{x}_ref" not in e for x in ("from", "to")) or ("from" in e and e["from"] == e.get("to")):
            return None, (f"{_an(kind)} needs \"from\" and \"to\" (each a place [x, y] or the label of an element of the scene, "
                          "two different ends) - left out")
        if kind == "arrow":
            e["bend"] = _num(it.get("bend"), 0, -1, 1)
    elif kind == "street":
        a, b = _pt(it.get("from")), _pt(it.get("to"))
        if a is None or b is None or a == b:
            return None, f"{kind} needs \"from\" and \"to\" ([x, y] each, two different places) - left out"
        e.update({"from": a, "to": b})
        e["width"] = _num(it.get("width"), 0.06, 0.03, 0.15)
    elif kind == "road":
        pts = [p for p in (_pt(x) for x in (it.get("points") or [])[:12]) if p]
        pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if len(pts) < 2:
            return None, "a road needs 2 or more points ([[x, y], ...]) - left out"
        if len(it.get("points") or []) > 12:
            why.append("its first 12 points drawn")
        e.update({"points": pts, "arrow": bool(it.get("arrow"))})
    else:
        p = _pt([it.get("x"), it.get("y")])
        if p is None:
            p = _default_xy(k, n)
            why.append("no x / y - placed in the middle row")
        elif abs(float(_num(it.get("x"))) - p[0]) > 1e-3 or abs(float(_num(it.get("y"))) - p[1]) > 1e-3:
            why.append("its place brought inside the frame")
        e.update({"x": p[0], "y": p[1]})
    if kind in ("pin", "zone", "road", "street", "building", "figure", "arrow", "pipe", "gauge", "stat", "chart"):
        if words:
            e["label"] = words
            _said_cut(why, raw_w, words, "its label")
    if kind == "label":
        if not words:
            return None, "a label with no text - left out"
        e["text"] = words
        _said_cut(why, raw_w, words, "its text")
    elif kind == "zone":
        e["r"] = _num(it.get("r"), 0.14, 0.04, 0.45)
        e["style"] = "heat" if str(it.get("style") or "").lower() == "heat" else "ring"
    elif kind == "building":
        e["w"] = _num(it.get("w"), 0.08, 0.03, 0.25)
        if it.get("h") is not None and _num(it.get("h")) is not None:
            e["h"] = _num(it.get("h"), 0.3, 0.06, 0.8)
        else:
            e["floors"] = int(_num(it.get("floors"), 6, 1, 40))
    elif kind == "figure":
        e["h"] = _num(it.get("h"), 0.22, 0.08, 0.5)
        e["count"] = int(_num(it.get("count"), 1, 1, 8))
        pose = str(it.get("pose") or "stand").lower()
        e["pose"] = pose if pose in ("stand", "walk", "point") else "stand"
    elif kind == "gauge":
        v = _num(it.get("value"))
        if v is None:
            why.append("its value is no number - 50")
        e["value"] = _num(v if v is not None else 50, 50, 0, 100)
        e["text"] = _txt(it.get("text") or (f"{e['value']}%"), 14)
        _said_cut(why, it.get("text"), e["text"], "its reading")
        e["size"] = _num(it.get("size"), 0.3, 0.15, 0.5)
    elif kind == "phone":
        e["title"] = _txt(it.get("title") or "", 18)
        _said_cut(why, it.get("title"), e["title"], "its title")
        raw_rows = [r for r in _texts(it.get("rows") or it.get("lines"), "rows", why) if _txt(r, 24)][:5]   # (never its letters)
        rows = [_txt(r, 24) for r in raw_rows]
        for r, s in zip(raw_rows, rows):
            _said_cut(why, r, s, "a row")
        e["rows"] = rows
        e["h"] = _num(it.get("h"), 0.62, 0.3, 0.86)
        # (2026-11-26) its look: "list" or none - the phone as before, byte for byte (no "look" kept); "chat" - its rows as message
        # bubbles; "app" - an app's home screen, its tiles above 3 rows at most; any other look - the list (said)
        lo = " ".join(str(it.get("look") or "").split()).lower()
        if lo in ("chat", "app"):
            e["look"] = lo
            if lo == "app" and len(rows) > 3:
                why.append(f"its first 3 rows of {len(rows)} (an app screen's tiles take the rest of it)")
                e["rows"] = rows[:3]
        elif lo and lo != "list":
            why.append(f"look {lo[:16]!r} is none of list / chat / app - its rows as a list")
    elif kind == "chart":
        rv = it.get("values")
        if rv not in (None, "") and not isinstance(rv, (list, tuple)):   # (2026-11-16 review: "60, 70" drew bars 6 / 0 / 0 / 0 / 7 / 0)
            return None, f"a chart's values must be a list of numbers ([60, 70]) - {str(rv)[:24]!r} is none - left out"
        vals = list(rv or [])[:8]
        own = [_txt(v.get("label") or v.get("text") or v.get("name") or "", 12) if isinstance(v, dict) else "" for v in vals]
        nums = [_num(v.get("value") if isinstance(v, dict) else v, lo=-1e12, hi=1e12) for v in vals]   # ({"value", "label"}: never a
        #   number of its repr; +-1e12: 1e308 made the span inf -> NaN tweens, the part frozen - RI3 S0 review)
        if any(x is None for x in nums):
            why.append("a chart value that is no number reads 0")
        nums = [0 if x is None else x for x in nums]
        if len(nums) < 2:
            return None, "a chart needs 2 or more values - left out"
        e["values"] = nums
        given = _texts(it.get("labels"), "labels", why)
        raw_l = [(given[i] if i < len(given) else "") or own[i] for i in range(len(nums))]
        e["labels"] = [_txt(x, 12) for x in raw_l]
        for r, s in zip(raw_l, e["labels"]):
            _said_cut(why, r, s, "a bar's label")
        e["type"] = "line" if str(it.get("type") or "").lower() == "line" else "bar"
        e["w"] = _num(it.get("w"), 0.36, 0.18, 0.8)
        e["h"] = _num(it.get("h"), 0.34, 0.16, 0.7)
        e["title"] = _txt(it.get("title") or "", 24)
        _said_cut(why, it.get("title"), e["title"], "its title")
    elif kind == "stat":
        v = it.get("value")
        if _num(v) is None:                         # (words: shown as written, no count; nothing: only its label)
            e["value"] = _txt(v if v is not None else "", 14)
            _said_cut(why, v, e["value"], "its value")
            if not e["value"] and not words:
                return None, "a stat needs a value - left out"
            why.append("its value is no number - " + ("shown as written, no count" if e["value"] else "only its label drawn"))
        else:
            e["value"] = _txt(v, 14) if isinstance(v, str) else _num(v)   # ("1,200" keeps its comma, 2026 stays 2026)
        e["prefix"] = _affix(it.get("prefix"), 4)
        e["suffix"] = _affix(it.get("suffix"), 8)
    elif kind == "card":
        e["title"] = _txt(it.get("title") or words, 24)
        _said_cut(why, it.get("title") or words, e["title"], "its title")
        raw_c = [r for r in _texts(it.get("lines") or it.get("rows"), "lines", why) if _txt(r, 30)][:4]
        e["lines"] = [_txt(r, 30) for r in raw_c]
        for r, s in zip(raw_c, e["lines"]):
            _said_cut(why, r, s, "a line")
        e["w"] = _num(it.get("w"), 0.26, 0.16, 0.5)
        if not e["title"] and not e["lines"]:
            return None, "a card with no title and no lines - left out"
    elif kind in ("keypad", "note", "sign"):        # (2026-11-26) the drawn objects: a keypad, a sticky note, a warning sign
        if words:
            e["label"] = words
            _said_cut(why, raw_w, words, "its label")
        if kind == "keypad":                        # (its code: its digits only, 8 at most - it lights keys, it shows no number)
            rc, code = it.get("code"), ""
            if isinstance(rc, float) and math.isfinite(rc) and rc == int(rc):
                rc = int(rc)
            if isinstance(rc, (list, tuple)):
                rc = "".join(str(x) for x in rc if isinstance(x, (str, int)) and not isinstance(x, bool))
            if isinstance(rc, (str, int, float)) and not isinstance(rc, bool):
                rc = " ".join(str(rc).split())
                code = re.sub(r"[^0-9]", "", rc)
                if code != rc:
                    why.append(f"its code {rc[:16]!r} - its digits only" + ("" if code else ": none, no key lights"))
            elif rc is not None:
                why.append("its code is no text of digits - no key lights")
            if len(code) > 8:
                why.append(f"its code's first 8 digits ({len(code)} given - a keypad takes 8 at most)")
                code = code[:8]
            e["code"] = code
            e["size"] = _num(it.get("size"), 0.42, 0.25, 0.7)
        elif kind == "note":                        # (its own words as written: 1-4 lines - one text at its commas, as rows are)
            src = it.get("lines") if it.get("lines") not in (None, "", [], ()) else it.get("text")
            raw_n = [r for r in _texts(src, "lines", why) if _txt(r, 30)]
            if len(raw_n) > 4:
                why.append(f"its first 4 lines of {len(raw_n)} (a note holds 4 at most)")
                raw_n = raw_n[:4]
            e["lines"] = [_txt(r, 30) for r in raw_n]
            for r, s in zip(raw_n, e["lines"]):
                _said_cut(why, r, s, "a line")
            if not e["lines"]:
                if not e.get("label"):
                    return None, "a note with no words (no text, no lines, no label) - left out"
                e["lines"] = [e.pop("label")]
                why.append("a note with no text - its label written on it")
        else:                                       # (a sign: its words on its plate, 24 characters at most)
            rt = it.get("text")
            rt = rt if isinstance(rt, (str, int, float)) and not isinstance(rt, bool) else ""
            e["text"] = _txt(rt, 24)
            _said_cut(why, rt, e["text"], "its words")
            if not e["text"]:
                if not e.get("label"):
                    return None, "a sign with no words (no text, no label) - left out"
                lb = e.pop("label")
                e["text"] = _txt(lb, 24)
                _said_cut(why, lb, e["text"], "its words")
                why.append("a sign with no text - its label on its plate")
    elif kind in ("door", "console"):               # (2026-11-26) a door that swings open, a game console with its controller
        if words:
            e["label"] = words
            _said_cut(why, raw_w, words, "its label")
        if kind == "door":                          # (its height; "open": false / "no" / "closed" keeps it shut, else it opens)
            e["h"] = _num(it.get("h"), 0.5, 0.25, 0.75)
            op = it.get("open")
            e["open"] = not (op is False or (isinstance(op, (int, float)) and op == 0)
                             or str(op).strip().lower() in ("false", "no", "off", "0", "shut", "closed", "locked"))
        else:                                       # (its front's width)
            e["w"] = _num(it.get("w"), 0.3, 0.16, 0.5)
    return e, "; ".join(why)


# ================================================================================================ the drawing
class _Draw:
    """one diagram's HTML + its tweens"""
    rings = ()                                  # (2026-11-26, Fix 6) the Designer's zones' circles, (x, y, r) px: labels() puts no
    #                                             label pill on their edges (_zone adds each one - never on a draw_layer page)

    def __init__(self, ctx, eid, lk, t0, dur, camera="push", designer=False):
        self.ctx, self.eid, self.lk, self.t0, self.dur = ctx, eid, lk, t0, dur
        self.html, self.js = [], []
        self.box = box(camera)                      # (texts / cards stay inside it under the camera: 2026-11-16 review)
        self.pills, self.solid = [], []             # (the label pills + what each element covers: labels() - 2026-11-16 review)
        self.designer, self.items, self.plan = designer, [], []   # (2026-11-26) the Designer's page (diagram_scene - draw_layer
        #   never sets it: Rona Studio scenes draw as before): its elements, their plan places, each element's box (bound: an arrow
        #   joins it there) and each arrow's line (labels() keeps every pill 10 px off it)
        self.boxes, self.paths = {}, {}
        self.built = t0                             # (when its last element is in - tw / _count_js: ctx._built_at)

    def q(self, sel):
        return f"#{self.eid} {sel}"

    def tw(self, sel, frm, to, at, d=0.5, ease="power3.out", ir=True, loop=False):
        """a fromTo tween (fixed start values: every capture worker draws the same frame), never after the template's own end;
        ir=False on every tween after the first one of a property on one element (GSAP writes a fromTo's start the moment it is
        made - the later one's start sat on the element until the first began, then a snap: reapkit's 2026-11-16 fix, RI3 S0).
        2026-11-26 (the Designer's release fix 7): its end, from its start as clamped here, goes into self.built - when the
        template's last element is in (diagram_scene: ctx._built_at) - unless it is the camera's move (.rdz-cam), the clip's own
        fade ('') or a loop=True one that runs on to the template's end (the zone's slow turn); the page's script is the same"""
        at = max(self.t0, min(float(at), self.t0 + self.dur - 0.05))
        if not loop and sel not in (".rdz-cam", ""):
            self.built = max(getattr(self, "built", self.t0), at + d)
        def fin(v):                                     # (never "nan" / "inf" in the page's script: a ReferenceError freezes it)
            return 0 if isinstance(v, float) and not math.isfinite(v) else v
        a = ",".join(f"{k}:{fin(v)}" for k, v in frm.items())
        b = ",".join(f"{k}:{fin(v)}" for k, v in to.items())
        self.js.append(f'tl.fromTo("{self.q(sel)}",{{{a}}},{{{b},duration:{d:.3f},ease:"{ease}"'
                       f'{"" if ir else ",immediateRender:false"}}},{at:.3f});')

    def _spot(self, wpx, x, y, side, gap):
        """(left, top) px of a pill wpx wide at (x, y) px: its left edge gap px right of x (side r), its right edge gap px left of x
        (side l) or its middle on x (side c) - kept inside the camera's box (2026-11-16 review: a 21 px a letter guess ran long labels
        off the frame). An r / l pill that does not fit on its side takes the other one (never slid over what it names); one that
        fits on neither sits above x"""
        x0, y0, x1, y1 = self.box
        if side in ("r", "l"):
            left = None
            for sd in (side, "l" if side == "r" else "r"):
                at = x + gap if sd == "r" else x - gap - wpx
                if at >= x0 - 0.5 and at + wpx <= x1 + 0.5:
                    left = at
                    break
            if left is None:
                left, y = x - wpx / 2, y - 64
        else:
            left = x - wpx / 2
        return max(x0, min(x1 - wpx, left)), max(y0, min(y1 - 52, y - 26))

    def pill(self, k, text, x, y, side="r", sub="", gap=0.0, alts=()):
        """element k's label pill at (x, y) px (_spot), its width measured in the look's own text face (pill_w) - kept for labels(),
        which draws every pill on ONE top layer after the elements (2026-11-16 review: in its element's own layer a later element
        hid it). alts = its element's other places for it, [(x, y)] (side c) or [(x, y, side, gap)], tried when its own covers
        another element -> '' (nothing in the element's own layer)"""
        wpx = pill_w(self.lk, text, sub)
        at = [self._spot(wpx, x, y, side, gap)]
        for a in alts:
            at.append(self._spot(wpx, a[0], a[1], a[2] if len(a) > 2 else "c", a[3] if len(a) > 3 else 0.0))
        self.pills.append({"k": k, "text": text, "sub": sub, "w": wpx, "at": at})
        return ""

    def bound(self, k, x0, y0, x1, y1):
        """element k's box (px), the union of what it draws (2026-11-26): an arrow joins it at its edge (_ends)"""
        b = self.boxes.get(k)
        self.boxes[k] = (x0, y0, x1, y1) if b is None else (min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))

    def mark(self, k, x0, y0, x1, y1):
        """what element k covers (px): no other element's label pill is put over it (labels) - its box too (bound)"""
        self.solid.append((k, (x0, y0, x1, y1)))
        self.bound(k, x0, y0, x1, y1)

    def labels(self):
        """every label pill on ONE top layer, after every element (2026-11-16 review: each sat in its own element's layer, and a later
        element hid it - a hotel on Ocean Drive covered the street's name), each at the first of its places that covers no element
        (mark), no pill placed before it and - the Designer's arrows (2026-11-26) - no arrow's line (10 px off it): its own place, its
        element's other places (alts), then each of those 64 / 128 px above or below - none free: its own place (still on top). A label
        an arrow joins (fixed - _ends) stays where it was drawn: the arrow ends at it. Its tweens are its own (.rdz-p<k>: hidden until
        they start)"""
        x0, y0, x1, y1 = self.box
        lines = [(a[0], a[1], b[0], b[1]) for pts in self.paths.values() for a, b in zip(pts, pts[1:])]
        placed = [(p["at"][0][0], p["at"][0][1], p["at"][0][0] + p["w"], p["at"][0][1] + 52) for p in self.pills if p.get("fixed")]
        out = []
        for p in self.pills:
            w = p["w"]
            cands = list(p["at"]) + [(l_, max(y0, min(y1 - 52, t_ + dy))) for dy in (-64, 64, -128, 128) for l_, t_ in p["at"]]
            taken = [b for _k, b in self.solid] + placed
            o_ = p["at"][0]                         # (2026-11-26, Fix 6) never on a zone's edge: no place whose box meets a ring's band
            for g in self.rings:                    # (below); its own place's ways out of each ring it meets are its last places
                if _on_ring((o_[0], o_[1], o_[0] + w, o_[1] + 52), g):          # (_off_ring, kept in the camera's box)
                    cands += [(max(x0, min(x1 - w, l_)), max(y0, min(y1 - 52, t_))) for l_, t_ in _off_ring(o_, w, g)]
            if p.get("fixed"):                      # (a label an arrow joins stays where it was drawn - _ends, 2026-11-26)
                cands, taken = p["at"][:1], []
            cands = [(l_, t_) for l_, t_ in cands if not any(_gap(s, (l_, t_, l_ + w, t_ + 52)) < 10 for s in lines)]
            cands = [(l_, t_) for l_, t_ in cands if not any(_on_ring((round(l_), round(t_), round(l_) + w, round(t_) + 52), g)
                                                             for g in self.rings)]      # (its box as the page rounds it: left:..px)
            free = next(((l_, t_) for l_, t_ in cands if not any(l_ - 6 < b[2] and b[0] < l_ + w + 6 and t_ - 6 < b[3] and b[1] < t_ + 58
                                                                 for b in taken)), None)
            left, top = free or p["at"][0]
            placed.append((left, top, left + w, top + 52))
            s = f'<em>{esc(p["sub"])}</em>' if p["sub"] else ""
            out.append(f'<div class="rdz-pill rdz-p{p["k"]}" style="left:{left:.0f}px;top:{top:.0f}px"><i></i><span>{esc(p["text"])}</span>'
                       f'{s}</div>')
        self.placed = placed                        # (2026-11-26: each pill's box where it went - the push frames them: _cam_box)
        return f'<div class="rdz-labs">{"".join(out)}</div>' if out else ""


def _css(eid, lk):
    """the diagram's own sheet, scoped to its element (#eid). 2026-11-16 review: the ground (stage glow, grid, blueprint) in the
    stage's own tone + the accent's tint - accent2 only for highlights; a light stage keeps its texts dark and its shadows soft"""
    a, a2, st, ink, pan, line = lk["accent"], lk["accent2"], lk["stage"], lk["ink"], lk["panel"], lk["line"]
    tone, tint, dk = lk.get("tone") or mix(st, a, .3), lk.get("tint") or mix(a, lk["light"], .45), lk["mode"] == "dark"
    disp, txt = _fam(lk["display"]), _fam(lk["text"])
    glow = f"drop-shadow(0 0 10px {rgba(a, .75)}) drop-shadow(0 0 26px {rgba(a, .35)})"
    pbg = mix(st, "#000000", .55)                           # (the phone's screen: dark on any stage - its rows light on it)
    ptx = lk["light"] if lum(pbg) < 0.35 else lk["dark"]
    E = f"#{eid}"
    return (faces_css(lk) +
            f"{E}{{position:absolute;inset:0;overflow:hidden}}"
            f"{E} .rdz-cam{{position:absolute;inset:0;transform-origin:50% 50%}}"
            f"{E} .rdz-stage{{position:absolute;left:-90px;top:-90px;right:-90px;bottom:-90px;background:radial-gradient(ellipse at 50% 44%,"
            f"{mix(st, tone, .5 if dk else .35)} 0%,{st} 58%,{mix(st, '#000000', .45 if dk else .08)} 100%)}}"
            f"{E} .rdz-grid{{position:absolute;inset:0;background-image:linear-gradient({rgba(tint, .07)} 2px,transparent 2px),"
            f"linear-gradient(90deg,{rgba(tint, .07)} 2px,transparent 2px);background-size:80px 80px;background-position:-2px -2px}}"
            f"{E} .rdz-bp{{background-image:linear-gradient({rgba(tint, .2)} 2px,transparent 2px),linear-gradient(90deg,{rgba(tint, .2)} 2px,"
            f"transparent 2px),linear-gradient({rgba(tint, .08)} 1px,transparent 1px),linear-gradient(90deg,{rgba(tint, .08)} 1px,transparent 1px);"
            f"background-size:400px 400px,400px 400px,40px 40px,40px 40px}}"
            f"{E} .rdz-vig{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 55%,"
            f"{rgba(mix(st, '#000000', .6), .7 if dk else .22)} 100%)}}"
            f"{E} .rdz-dim{{position:absolute;inset:0;background:{rgba(st, .58)}}}"
            f"{E} .rdz-mapimg{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.75) brightness(.62)}}"
            f"{E} .rdz-tint{{position:absolute;inset:0;background:{rgba(st, .34)}}}"
            f"{E} .rdz-svg{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;overflow:visible}}"
            f"{E} .rdz-el,{E} .rdz-labs{{position:absolute;left:0;top:0;width:{W}px;height:{H}px}}"
            f"{E} .rdz-glow{{filter:{glow}}}"
            f"{E} .rdz-pill{{position:absolute;display:flex;align-items:center;gap:12px;height:52px;padding:0 20px 0 14px;border-radius:10px;"
            f"background:{rgba(pan, .9)};border:2px solid {rgba(line, .9)};box-shadow:0 10px 28px rgba(0,0,0,.35);white-space:nowrap;"
            f"font-family:{txt},'Mont',sans-serif;font-weight:800;font-size:30px;letter-spacing:.05em;color:{ink};text-transform:uppercase}}"
            f"{E} .rdz-pill i{{display:block;width:6px;height:30px;border-radius:3px;background:{a};box-shadow:0 0 12px {rgba(a, .8)}}}"
            f"{E} .rdz-pill em{{font-style:normal;font-size:22px;color:{a2};letter-spacing:.08em}}"
            f"{E} .rdz-title{{position:absolute;left:96px;top:66px;font-family:{disp},'Mont',sans-serif;font-weight:900;font-size:66px;"
            f"line-height:1.05;letter-spacing:.02em;color:{ink};text-transform:uppercase;text-shadow:0 4px 24px rgba(0,0,0,{.35 if dk else .12})}}"
            f"{E} .rdz-title b{{display:block;height:8px;width:180px;margin-top:14px;border-radius:4px;background:linear-gradient(90deg,{a},{a2});"
            f"transform-origin:0 50%}}"
            f"{E} .rdz-disp{{font-family:{disp},'Mont',sans-serif;font-weight:900}}"
            f"{E} .rdz-txt{{font-family:{txt},'Mont',sans-serif;font-weight:700}}"
            # the phone (2026-11-16 review): its parts scale with it (--s), its title on ONE line in a size its width takes (--tf, an
            # ellipsis as the last resort), its rows grow to 2 lines in one size that fits them all (--rf), a long word breaks
            f"{E} .rdz-phonebox{{position:absolute;border-radius:calc(46px * var(--s));background:{pbg};border:3px solid {rgba(a2, .55)};"
            f"box-shadow:0 0 0 calc(10px * var(--s)) {mix(st, '#000000', .7)},0 30px 60px rgba(0,0,0,.5),0 0 40px {rgba(a, .25)};overflow:hidden}}"
            f"{E} .rdz-phonebox .bar{{height:calc(118px * var(--s));display:flex;align-items:flex-end;padding:0 calc(30px * var(--s)) "
            f"calc(18px * var(--s));border-bottom:2px solid {rgba(line, .8)};font-size:var(--tf);line-height:1.2;color:{a};"
            f"letter-spacing:.06em;text-transform:uppercase}}"
            f"{E} .rdz-phonebox .bar span{{display:block;min-width:0;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}"
            f"{E} .rdz-phonebox .row{{display:flex;align-items:center;gap:calc(18px * var(--s));min-height:calc(84px * var(--s));padding:"
            f"calc(10px * var(--s)) calc(30px * var(--s));border-bottom:1px solid {rgba(line, .5)};font-size:var(--rf);line-height:1.18;"
            f"color:{ptx};text-transform:uppercase;letter-spacing:.03em}}"
            f"{E} .rdz-phonebox .row span{{min-width:0;overflow-wrap:anywhere}}"
            f"{E} .rdz-phonebox .row i{{width:calc(18px * var(--s));height:calc(18px * var(--s));border-radius:50%;background:{a2};"
            f"box-shadow:0 0 10px {rgba(a2, .8)};flex:none}}"
            f"{E} .rdz-phonebox .notch{{position:absolute;left:50%;top:calc(14px * var(--s));width:calc(110px * var(--s));height:calc(24px * "
            f"var(--s));margin-left:calc(-55px * var(--s));border-radius:calc(12px * var(--s));background:{mix(st, '#000000', .8)}}}"
            f"{E} .rdz-cardbox{{position:absolute;padding:26px 30px 28px;border-radius:18px;background:{rgba(pan, .88)};border:2px solid "
            f"{rgba(line, .9)};border-top:6px solid {a};box-shadow:0 18px 44px rgba(0,0,0,.4)}}"
            f"{E} .rdz-cardbox h3{{margin:0 0 10px;font-size:40px;line-height:1.1;color:{ink};text-transform:uppercase;letter-spacing:.02em}}"
            f"{E} .rdz-cardbox p{{margin:8px 0 0;font-size:28px;color:{rgba(ink, .86)};text-transform:uppercase;letter-spacing:.03em}}"
            f"{E} .rdz-statv{{position:absolute;font-size:150px;line-height:1;color:{a};white-space:nowrap;text-shadow:0 0 30px {rgba(a, .55)}}}"
            f"{E} .rdz-statl{{position:absolute;font-size:32px;color:{ink};letter-spacing:.12em;text-transform:uppercase;white-space:nowrap}}"
            f"{E} .rdz-gtext{{position:absolute;font-size:64px;line-height:1;color:{ink};white-space:nowrap}}"
            f"{E} .rdz-needle{{position:absolute;height:10px;border-radius:5px;background:{ink};transform-origin:0 50%;"
            f"box-shadow:0 0 14px {rgba(a, .7)}}}"
            f"{E} .rdz-streetbox{{position:absolute;transform-origin:0 50%}}"
            f"{E} .rdz-streetbox .band{{position:absolute;inset:0;transform-origin:0 50%;background:{mix(st, ink, .14)};"
            f"border-top:4px solid {rgba(ink, .45)};border-bottom:4px solid {rgba(ink, .45)};box-shadow:0 0 24px {rgba(tint, .22)}}}"
            f"{E} .rdz-streetbox .band b{{position:absolute;left:0;right:0;top:50%;height:6px;margin-top:-3px;background:repeating-linear-gradient("
            f"90deg,{rgba(lk['light'] if dk else ink, .75)} 0 34px,transparent 34px 60px)}}")


GMAP_ZOOM, GMAP_TINT = 2.2, 0.5                 # (2026-11-26, Fix 6) the studio's painted game map (game_map): its box this many
#                                                 stages wide and tall from the stage's bottom-right corner, the picture covering
#                                                 it there (object-fit) - Leonida's south with Vice City and the Keys in the frame,
#                                                 the stage's overscan covered - under the stage colour at this alpha


def _backdrop(D, sc, map_img, credit, own=False, game_map=None):
    lk, bd = D.lk, sc["backdrop"]
    if own and bd in ("stage", "plain"):                # (2026-11-26: the style's OWN stage is drawn under it - its wrapper,
        return '<div class="rdz-stage rdz-own"></div>'  #  reapdesign.stage_under: a clear stage, its glow shows through)
    if bd == "footage":
        return '<div class="rdz-dim"></div>'
    if bd == "map":
        if map_img and os.path.isfile(str(map_img)):
            try:
                rel = D.ctx.media(map_img)
                return f'<div class="rdz-stage"><img class="rdz-mapimg" src="{esc(rel)}" alt=""/><div class="rdz-tint"></div><div class="rdz-grid"></div></div>'
            except Exception as e:                              # noqa: BLE001 - a map that cannot be copied: the drawn one
                print(f"[diagram] the member's map could not be laid ({type(e).__name__}) - a drawn map")
        # (2026-11-26, Fix 6) none of the member's, on a GTA style: the studio's own painted Leonida map (its wrapper passes it -
        # studio/reapdesign.py game_map) under the stage colour's tint + the faint grid; never a CSS filter (Fast export bakes or
        # refuses those - .rdz-mapimg's stays the member's file's), no credit chip (the studio's own picture)
        if game_map and os.path.isfile(str(game_map)):
            try:
                rel = D.ctx.media(game_map)
                gw, gh = (W + 2 * OVERSCAN) * GMAP_ZOOM, (H + 2 * OVERSCAN) * GMAP_ZOOM
                return (f'<div class="rdz-stage"><img class="rdz-gmap" src="{esc(rel)}" alt="" style="position:absolute;right:0;'
                        f'bottom:0;width:{gw:.0f}px;height:{gh:.0f}px;max-width:none;object-fit:cover;object-position:100% 100%"/>'
                        f'<div class="rdz-tint" style="background:{rgba(lk["stage"], GMAP_TINT)}"></div>'
                        f'<div class="rdz-grid"></div></div>')
            except Exception as e:                      # noqa: BLE001 - one that cannot be copied: the drawn map
                print(f"[diagram] the studio's game map could not be laid ({type(e).__name__}) - a drawn map")
        return f'<div class="rdz-stage">{_drawn_map(lk, sc)}<div class="rdz-grid"></div></div>'
    if bd == "grid":
        return '<div class="rdz-stage"><div class="rdz-grid rdz-bp"></div></div>'
    if bd == "plain":
        return '<div class="rdz-stage"></div>'
    return '<div class="rdz-stage"><div class="rdz-grid"></div></div>'


def _blob(rng, cx, cy, r, n=11):
    """a smooth closed land shape (a seeded wobbly circle) as an SVG path"""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (0.72 + 0.5 * rng.random())
        pts.append((cx + math.cos(a) * rr * 1.25, cy + math.sin(a) * rr))
    d = f"M{(pts[0][0] + pts[-1][0]) / 2:.1f},{(pts[0][1] + pts[-1][1]) / 2:.1f}"
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        d += f" Q{p[0]:.1f},{p[1]:.1f} {(p[0] + q[0]) / 2:.1f},{(p[1] + q[1]) / 2:.1f}"
    return d + " Z"


def _drawn_map(lk, sc):
    """the studio's own stylised map (no member's file): water, a few land masses with a glowing coast, roads - seeded by the scene's
    words, the same picture on every render"""
    seed = int(hashlib.sha1(json.dumps([sc["title"], [x.get("label") or x.get("text") for x in sc["items"]]]).encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    st, tone, tint = lk["stage"], lk.get("tone") or mix(lk["stage"], lk["accent"], .3), lk.get("tint") or lk["accent"]
    if lk["mode"] == "dark":                        # (2026-11-16 review: the stage's own tone + the accent's tint, never accent2 -
        water, land = mix(st, tone, .18), mix(st, tone, .5)   # a peach second colour drew brown land with orange coasts)
    else:
        water, land = mix(st, tone, .7), mix(st, "#FFFFFF", .4)
    coast = rgba(tint, .55)
    blobs = [(400 + rng.random() * 300, 360 + rng.random() * 260, 300 + rng.random() * 120),
             (1250 + rng.random() * 300, 520 + rng.random() * 220, 340 + rng.random() * 120),
             (900 + rng.random() * 200, 860 + rng.random() * 120, 180 + rng.random() * 80)]
    paths = "".join(f'<path d="{_blob(rng, x, y, r)}" fill="{land}" stroke="{coast}" stroke-width="5"/>' for x, y, r in blobs)
    roads = ""
    for _ in range(4):
        x1, y1, x2, y2 = rng.random() * W, rng.random() * H, rng.random() * W, rng.random() * H
        roads += (f'<path d="M{x1:.0f},{y1:.0f} Q{(x1 + x2) / 2 + rng.uniform(-200, 200):.0f},{(y1 + y2) / 2 + rng.uniform(-200, 200):.0f} '
                  f'{x2:.0f},{y2:.0f}" fill="none" stroke="{rgba(lk["ink"], .16)}" stroke-width="5" stroke-linecap="round"/>')
    return (f'<svg class="rdz-svg rdz-map" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect x="-200" y="-200" width="{W + 400}" '
            f'height="{H + 400}" fill="{water}"/><g style="filter:drop-shadow(0 0 18px {rgba(tint, .3)})">{paths}</g>{roads}</svg>')


def _len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _num_parts(v, prefix="", suffix=""):
    """a value that counts up -> (prefix, number, decimals, grouping, suffix) | None (a text that is no single number)"""
    s = str(v).strip()
    m = re.fullmatch(r"(\D*?)(-?\d[\d,]*(?:\.\d+)?)(\D*)", s)
    if not m:
        return None
    num = m.group(2)
    try:
        n = float(num.replace(",", ""))
    except ValueError:
        return None
    dec = len(num.split(".")[1]) if "." in num else 0
    grp = "," in num or (abs(n) >= 10000 and not (1000 <= abs(n) <= 2100 and dec == 0))
    return prefix + m.group(1), n, dec, grp, m.group(3) + suffix


def _count_js(D, sel, parts, at, d=1.0):
    from studio.gtaui import js as _sjs                # (script-safe literals: a value's "</script>" never ends the page's one
    pre, n, dec, grp, suf = parts                     #  inline script - RI3 S0, the reader's finding)
    fmt = (f'o.v.toLocaleString("en-US",{{minimumFractionDigits:{dec},maximumFractionDigits:{dec},useGrouping:{"true" if grp else "false"}}})')
    D.js.append(f'(function(){{var e=document.querySelector("{D.q(sel)}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{n!r},duration:{d:.3f},'
                f'ease:"power2.out",onUpdate:function(){{e.textContent={_sjs(pre)}+{fmt}+{_sjs(suf)};}}}},{at:.3f});}})();')
    if getattr(D, "built", None) is not None:         # (2026-11-26, fix 7: its number is in when its count ends - _Draw.built; a
        D.built = max(D.built, float(at) + d)         #  stand-in D with none - the selftests' - records nothing)


def _fmt0(parts):
    pre, n, dec, grp, suf = parts
    return f"{pre}{0:.{dec}f}{suf}"


def _fmt_end(parts):
    """a stat's number as it ENDS, in the page's language (the count-up's own toLocaleString ends the same) - for an entrance with no
    count-up (studio/scenes.py; RI3 SC1 review: "45,000" stayed English on a French page)"""
    from studio import vlang as VL
    pre, n, dec, grp, suf = parts
    s = VL.num(n, dec) if grp else f"{n:.{dec}f}".replace(".", VL.seps()[1])
    return f"{pre}{s}{suf}"


# ---------------------------------------------------------------- each kind: (html, anchor (x, y) px) + its tweens from its time t
def _pin(D, k, e, t):
    x, y = e["x"] * W, e["y"] * H
    a, st = D.lk["accent"], D.lk["stage"]
    side = "l" if e["x"] > 0.72 else "r"
    h = (f'<div class="rdz-el rdz-e{k} rdz-pin">'
         f'<div class="rdz-pr{k}" style="position:absolute;left:{x - 60:.0f}px;top:{y - 20:.0f}px;width:120px;height:40px;border-radius:50%;'
         f'border:4px solid {a};box-shadow:0 0 16px {rgba(a, .7)}"></div>'
         f'<div class="rdz-pr2{k}" style="position:absolute;left:{x - 34:.0f}px;top:{y - 11:.0f}px;width:68px;height:22px;border-radius:50%;'
         f'background:{rgba(a, .35)}"></div>'
         f'<svg class="rdz-pb{k} rdz-glow" viewBox="0 0 64 88" width="64" height="88" style="position:absolute;left:{x - 32:.0f}px;'
         f'top:{y - 86:.0f}px;overflow:visible"><path d="M32 86 C22 64 4 50 4 31 A28 28 0 1 1 60 31 C60 50 42 64 32 86 Z" fill="{a}"/>'
         f'<circle cx="32" cy="31" r="11" fill="{st}"/></svg>'
         + (D.pill(k, e["label"], x, y - 70, side, gap=44, alts=[(x, y - 70, "l" if side == "r" else "r", 44)])   # (the other
            if e.get("label") else "") + '</div>')     # side when it does not fit on its own, or covers another element there)
    D.mark(k, x - 34, y - 86, x + 34, y + 11)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-pb{k}", {"y": -120, "opacity": 0}, {"y": 0, "opacity": 1}, t, 0.5, "back.out(1.8)")
    D.tw(f".rdz-pr{k}", {"scale": 0.2, "opacity": 1}, {"scale": 1.8, "opacity": 0}, t + 0.35, 0.9, "power2.out")
    D.tw(f".rdz-pr2{k}", {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1}, t + 0.3, 0.35, "power2.out")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"clipPath": '"inset(0 100% 0 0)"', "x": -12}, {"clipPath": '"inset(0 0% 0 0)"', "x": 0}, t + 0.3, 0.45, "expo.out")
    return h, (x, y - 40)


RING_BAND, RING_GAP = 18, 24                    # (2026-11-26, Fix 6) a label pill this close to a zone's circle, px either side, is
#                                                 on its edge: labels() puts none there; a zone's own pill, and a pill moved off a
#                                                 ring, keeps this far outside it (the 11-17 re-reap: LAST SEEN sat on its circle)


def _on_ring(b, g, band=RING_BAND):
    """the box b (x0, y0, x1, y1 px) meets the band of the ring g = (x, y, r) px: a point of it under band px from the circle (a box
    fully inside the circle or fully outside it is off it)"""
    x, y, r = g
    near = math.hypot(max(b[0] - x, 0.0, x - b[2]), max(b[1] - y, 0.0, y - b[3]))
    far = math.hypot(max(abs(b[0] - x), abs(b[2] - x)), max(abs(b[1] - y), abs(b[3] - y)))
    return near < r + band and far > r - band


def _off_ring(at, w, g, gap=RING_GAP):
    """a label pill w px wide (52 tall) at `at` (its left, top px) moved off the ring g = (x, y, r) px -> its places [(left, top)],
    its nearest point gap px outside the circle: straight out from the circle's middle through the pill's middle, then above / below
    / left / right of the circle"""
    x, y, r = g
    cx, cy = at[0] + w / 2, at[1] + 26
    d = math.hypot(cx - x, cy - y)
    out = []
    for ux, uy in ([((cx - x) / d, (cy - y) / d)] if d >= 1 else []) + [(0.0, -1.0), (0.0, 1.0), (-1.0, 0.0), (1.0, 0.0)]:
        k_ = r + gap + abs(ux) * w / 2 + abs(uy) * 26           # (its middle this far out that way: all of it past r + gap)
        out.append((x + ux * k_ - w / 2, y + uy * k_ - 26))
    return out


def _zone(D, k, e, t):
    x, y, r = e["x"] * W, e["y"] * H, e["r"] * H
    a, a2 = D.lk["accent"], D.lk["accent2"]
    fill = (f"radial-gradient(circle,{rgba(a, .55)} 0%,{rgba(a, .28)} 45%,{rgba(a, 0)} 72%)" if e["style"] == "heat" else
            f"radial-gradient(circle,{rgba(a, .05)} 0%,{rgba(a, .16)} 70%,{rgba(a, .3)} 100%)")
    c = 2 * math.pi * (r - 3)
    zy, zalts = y - r - 40, [(x, y + r + 40)]   # (its label pill above its circle, else below - as it was)
    if D.designer:                              # (2026-11-26, Fix 6 - the 11-17 re-reap: LAST SEEN sat on its circle) its ring
        D.rings += ((x, y, r),)                 # keeps every label pill off its edge (labels()); its own pill RING_GAP px off it:
        hw = pill_w(D.lk, e["label"]) / 2 if e.get("label") else 0.0         # above, below, then left / right of it
        zy, zalts = y - r - RING_GAP - 26, [(x, y + r + RING_GAP + 26), (x - r - RING_GAP - hw, y), (x + r + RING_GAP + hw, y)]
    h = (f'<div class="rdz-el rdz-e{k} rdz-zone"><div class="rdz-zf{k}" style="position:absolute;left:{x - r:.0f}px;top:{y - r:.0f}px;'
         f'width:{2 * r:.0f}px;height:{2 * r:.0f}px;border-radius:50%;background:{fill}"></div>'
         f'<svg class="rdz-zd{k} rdz-glow" viewBox="0 0 {2 * r:.0f} {2 * r:.0f}" width="{2 * r:.0f}" height="{2 * r:.0f}" style="position:'
         f'absolute;left:{x - r:.0f}px;top:{y - r:.0f}px;overflow:visible"><circle cx="{r:.1f}" cy="{r:.1f}" r="{r - 3:.1f}" fill="none" '
         f'stroke="{a2 if e["style"] == "ring" else a}" stroke-width="5" stroke-dasharray="{c / 28:.1f} {c / 56:.1f}"/></svg>'
         + (D.pill(k, e["label"], x, zy, "c", alts=zalts) if e.get("label") else "") + '</div>')
    D.bound(k, x - r, y - r, x + r, y + r)          # (its circle's box: an arrow joins it there - 2026-11-26)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.2, "none")
    D.tw(f".rdz-zf{k}", {"scale": 0}, {"scale": 1}, t, 0.65, "expo.out")
    D.tw(f".rdz-zd{k}", {"scale": 0.4, "rotation": -40}, {"scale": 1, "rotation": 0}, t, 0.7, "expo.out")
    rest = max(0.5, D.t0 + D.dur - (t + 0.7))       # (its slow turn runs on to the template's end: a loop, never when it is in)
    D.tw(f".rdz-zd{k}", {"rotation": 0}, {"rotation": 18 * rest / 3}, t + 0.7, rest, "none", ir=False, loop=True)
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.3, 0.4)
    return h, (x, y)


def _path_el(D, k, e, t, d, length, head=None, label_at=None, kind="road", alts=()):
    a = D.lk["accent"]
    hd = ""
    if head:
        (hx, hy), ang = head
        hd = (f'<g class="rdz-ah{k}" style="transform-origin:{hx:.1f}px {hy:.1f}px"><polygon points="0,-17 34,0 0,17" fill="{a}" '
              f'transform="translate({hx:.1f},{hy:.1f}) rotate({ang:.1f}) translate(-22,0)"/></g>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-{kind}"><svg class="rdz-svg rdz-glow" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
         f'<path class="rdz-pg{k}" d="{d}" fill="none" stroke="{rgba(a, .3)}" stroke-width="20" stroke-linecap="round" stroke-linejoin="round" '
         f'style="stroke-dasharray:{length + 2:.1f};stroke-dashoffset:{length + 2:.1f}"/>'
         f'<path class="rdz-pl{k}" d="{d}" fill="none" stroke="{a}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" '
         f'style="stroke-dasharray:{length + 2:.1f};stroke-dashoffset:{length + 2:.1f}"/>{hd}</svg>'
         + (D.pill(k, e["label"], label_at[0], label_at[1], "c", alts=alts) if e.get("label") and label_at else "") + '</div>')
    dd = max(0.5, min(1.2, length / 1100))
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    for c in (f".rdz-pg{k}", f".rdz-pl{k}"):
        D.tw(c, {"strokeDashoffset": f"{length + 2:.1f}"}, {"strokeDashoffset": 0}, t, dd, "power2.inOut")
    if head:
        D.tw(f".rdz-ah{k}", {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1}, t + dd - 0.1, 0.3, "back.out(2.2)")
    if e.get("label") and label_at:
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + dd * 0.6, 0.4)
    return h


def _road(D, k, e, t):
    pts = [(p[0] * W, p[1] * H) for p in e["points"]]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    head = None
    if e.get("arrow"):
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        head = ((x2, y2), math.degrees(math.atan2(y2 - y1, x2 - x1)))
    mid = pts[len(pts) // 2] if len(pts) > 2 else ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
    alts = [(px, py - 58) for px, py in (_along(pts, f) for f in (0.25, 0.75))] + [(mid[0], mid[1] + 58)]
    h = _path_el(D, k, e, t, d, _len(pts), head, (mid[0], mid[1] - 58), "road", alts)
    D.bound(k, min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts))   # (2026-11-26)
    return h, (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _along(pts, f):
    """the point f (0-1) of the way along a polyline [(x, y), ...] px (a label's other places on it)"""
    left = _len(pts) * f
    for a, b in zip(pts, pts[1:]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        if left <= ln and ln > 0:
            return a[0] + (b[0] - a[0]) * left / ln, a[1] + (b[1] - a[1]) * left / ln
        left -= ln
    return pts[-1]


def _inside(p, b, pad=0.0):
    """the point p (x, y) lies inside the box b (x0, y0, x1, y1) grown by pad px"""
    return b[0] - pad <= p[0] <= b[2] + pad and b[1] - pad <= p[1] <= b[3] + pad


def _clip(a, b, gap=GAP, min_len=LINK_MIN):
    """(2026-11-26) the segment between two boxes' middles (x0, y0, x1, y1 px each; a place is a box of no size: never cut), cut gap
    px outside each box -> (x0, y0, x1, y1), None when under min_len px is left - studio/scenes.py _ex_clip's rule, copied (never
    imported)"""
    ax, ay, bx, by = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    d = math.hypot(bx - ax, by - ay)
    if d < 1:
        return None
    ux, uy = (bx - ax) / d, (by - ay) / d

    def leave(q):                                   # (where the ray from a box's middle leaves it, gap px out - a place: at once)
        if q[2] <= q[0] and q[3] <= q[1]:
            return 0.0
        hw, hh = (q[2] - q[0]) / 2 + gap, (q[3] - q[1]) / 2 + gap
        return min(hw / abs(ux) if ux else float("inf"), hh / abs(uy) if uy else float("inf"))
    t0, t1 = leave(a), d - leave(b)
    if t1 - t0 < min_len:
        return None
    return (ax + ux * t0, ay + uy * t0, ax + ux * t1, ay + uy * t1)


def _seg_box(s, b, pad=0.0):
    """the segment s (x0, y0, x1, y1) crosses the box b grown by pad px (Liang-Barsky - studio/scenes.py's rule, copied)"""
    x0, y0, x1, y1 = s
    dx, dy = x1 - x0, y1 - y0
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, x0 - (b[0] - pad)), (dx, (b[2] + pad) - x0), (-dy, y0 - (b[1] - pad)), (dy, (b[3] + pad) - y0)):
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


def _gap(s, b):
    """how far the segment s (x0, y0, x1, y1) passes from the box b (x0, y0, x1, y1), px - 0 when it crosses it"""
    if _seg_box(s, b):
        return 0.0
    dx, dy = s[2] - s[0], s[3] - s[1]
    d2 = dx * dx + dy * dy

    def to_seg(px, py):                             # (a point's distance to the segment)
        u = 0.0 if d2 <= 0 else max(0.0, min(1.0, ((px - s[0]) * dx + (py - s[1]) * dy) / d2))
        return math.hypot(px - (s[0] + u * dx), py - (s[1] + u * dy))
    return min([math.hypot(max(b[0] - x, 0.0, x - b[2]), max(b[1] - y, 0.0, y - b[3])) for x, y in (s[:2], s[2:])]
               + [to_seg(x, y) for x in (b[0], b[2]) for y in (b[1], b[3])])


def _ends(D, k, e):
    """(2026-11-26, the Designer) arrow k's two ends, px -> ((x1, y1), (x2, y2)) | None (too short there: left out, said). An end
    that NAMES an element (from_k / to_k - scene()) leaves its box GAP px out, on the line between the two ends' middles (_clip); a
    place end inside an element's box (+ SNAP px) is that element's - the smallest such; never one that holds the other end too (an
    arrow inside a zone stays as placed), never a road / street (a line's box is no place on it); a place and a box: the ray from
    the place toward the box, cut GAP px off it; two places: as written, any length (as before). A label it joins is pinned there
    (fixed: labels())"""
    its, bx, pt = D.items, [], []
    for end in ("from", "to"):
        j = e.get(f"{end}_k")
        bx.append(j)
        pt.append(None if j is not None else (e[end][0] * W, e[end][1] * H))
    for i in (0, 1):
        best = None
        for j, b in (D.boxes.items() if pt[i] is not None else ()):
            if (j == bx[1 - i] or j >= len(its) or its[j]["kind"] in LINKS + ("road", "street") or not _inside(pt[i], b, SNAP)
                    or (pt[1 - i] is not None and _inside(pt[1 - i], b, SNAP))):
                continue
            if best is None or (b[2] - b[0]) * (b[3] - b[1]) < best[0]:
                best = ((b[2] - b[0]) * (b[3] - b[1]), j)
        if best is not None:
            bx[i] = best[1]
    if bx[0] is None and bx[1] is None:
        return pt[0], pt[1]
    a, b = [D.boxes.get(j) if j is not None else (p[0], p[1], p[0], p[1]) for j, p in zip(bx, pt)]
    s = _clip(a, b) if a is not None and b is not None else None
    if s is None:
        print(f"[diagram] element {(D.plan[k] if k < len(D.plan) else k) + 1}: its ends stand too close for {_an(e['kind'])} "
              f"({LINK_MIN} px at least between the boxes it joins) - left out")
        return None
    for p in D.pills:
        if p["k"] in bx and p["k"] < len(its) and its[p["k"]]["kind"] == "label":
            p["fixed"] = True
    return (s[0], s[1]), (s[2], s[3])


def _beside(D, text, a, c, b, bend, gap=GAP):
    """(2026-11-26, the Designer) where an arrow's label pill goes (its middle, px) - beside its curve a -> c -> b, never on it: at
    the curve's middle, its near edge 14 px off the line along the curve's normal (14 + |nx| * w / 2 + |ny| * 26 px: w its measured
    width, 52 px its height), on the outer side of its bend (straight: the upper side) -> (that place, [the other side, then 0.3 /
    0.7 along on its side and on the other]) - labels() takes the first that is free; gap: the 14 (a pipe's GAP + PIPE_R: 14 px
    off its tube, 2026-11-26)"""
    w = pill_w(D.lk, text)
    sg = (1 if bend > 0 else -1) if bend else (-1 if b[0] > a[0] else 1)

    def at(u, s):
        px, py = ((1 - u) ** 2 * a[i] + 2 * (1 - u) * u * c[i] + u * u * b[i] for i in (0, 1))
        tx, ty = (2 * (1 - u) * (c[i] - a[i]) + 2 * u * (b[i] - c[i]) for i in (0, 1))
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / ln * s, tx / ln * s
        off = gap + abs(nx) * w / 2 + abs(ny) * 26
        return px + nx * off, py + ny * off
    return at(0.5, sg), [at(0.5, -sg), at(0.3, sg), at(0.7, sg), at(0.3, -sg), at(0.7, -sg)]


def _arrow(D, k, e, t):
    if D.designer:                                  # (2026-11-26) its ends at the elements it joins (_ends: None - too short
        ends = _ends(D, k, e)                       #  there, left out, said), its label beside its line (_beside)
        if ends is None:
            return "", None
        (x1, y1), (x2, y2) = ends
    else:                                           # (draw_layer never draws one: as it was, byte for byte)
        (x1, y1), (x2, y2) = [(p[0] * W, p[1] * H) for p in (e["from"], e["to"])]
    L = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / L, (x2 - x1) / L
    b = e.get("bend") or 0
    cx, cy = (x1 + x2) / 2 + nx * b * 0.35 * L, (y1 + y2) / 2 + ny * b * 0.35 * L
    pts = [((1 - u) ** 2 * x1 + 2 * (1 - u) * u * cx + u * u * x2, (1 - u) ** 2 * y1 + 2 * (1 - u) * u * cy + u * u * y2)
           for u in [i / 24 for i in range(25)]]
    tx, ty = pts[-1][0] - pts[-3][0], pts[-1][1] - pts[-3][1]
    hx, hy = x2 - tx / math.hypot(tx, ty) * 6, y2 - ty / math.hypot(tx, ty) * 6
    d = f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {hx:.1f},{hy:.1f}"
    mx, my = pts[12]
    ang = math.degrees(math.atan2(ty, tx))
    if D.designer:
        at, alts = _beside(D, e["label"], (x1, y1), (cx, cy), (x2, y2), b) if e.get("label") else (None, ())
        c_, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        q = pts + [(x2 + u_ * c_ - v_ * s_, y2 + u_ * s_ + v_ * c_) for u_, v_ in ((-22, -17), (12, 0), (-22, 17))]   # (+ its head)
        D.bound(k, min(x for x, _ in q) - 10, min(y for _, y in q) - 10, max(x for x, _ in q) + 10, max(y for _, y in q) + 10)
        D.paths[k] = pts                            # (its line: no label pill is put on it - labels())
    else:
        at = (mx + nx * 50, my + ny * 50 - 10)
        alts = [(mx - nx * 50, my - ny * 50 - 10)] + [(px + nx * 50, py + ny * 50 - 10) for px, py in (pts[6], pts[18])]
    h = _path_el(D, k, e, t, d, _len(pts), ((x2, y2), ang), at, "arrow", alts)
    return h, (mx, my)


def _pipe(D, k, e, t):
    """(2026-11-26, Fix 2b) a dotted PIPE, drawn after every other element (LINKS): its tube - a wide round stroke in the panel
    colour on the line colour's edge - drawn on as a road is, then its dots (accent2, a '2 22' dash, round caps) flowing along it
    from its "from" to its "to" until the template's end: one fromTo of fixed values (the same frame at every seek), a loop the
    built time never waits for (_Draw.tw loop - ctx._built_at). Its ends as an arrow's (_ends: edge to edge, GAP px off each box;
    None - too short there: left out, said - and two places under LINK_MIN px apart too), its path PIPE_R px in at each end (its
    round caps: the tube shown runs end to end), its label beside it (_beside: GAP px off the tube), its box D.boxes[k], its
    outline D.paths[k] (no label pill is put on it - labels())"""
    ends = _ends(D, k, e)
    if ends is None:
        return "", None
    (x1, y1), (x2, y2) = ends
    L = math.hypot(x2 - x1, y2 - y1)
    if L < LINK_MIN:                                # (two places that close: no pipe to see - left out, said)
        print(f"[diagram] element {(D.plan[k] if k < len(D.plan) else k) + 1}: its ends stand too close for a pipe "
              f"({LINK_MIN} px at least) - left out")
        return "", None
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    cut = min(PIPE_R, (L - 12) / 2)                 # (its round caps reach PIPE_R past its path: the tube shown runs end to end)
    ln = L - 2 * cut
    d = f"M{x1 + ux * cut:.1f},{y1 + uy * cut:.1f} L{x2 - ux * cut:.1f},{y2 - uy * cut:.1f}"
    lk, dash = D.lk, f"stroke-dasharray:{ln + 2:.1f};stroke-dashoffset:{ln + 2:.1f}"
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    at, alts = _beside(D, e["label"], (x1, y1), (mx, my), (x2, y2), 0, gap=GAP + PIPE_R) if e.get("label") else (None, ())
    h = (f'<div class="rdz-el rdz-e{k} rdz-pipe"><svg class="rdz-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
         f'<path class="rdz-pe{k}" d="{d}" fill="none" stroke="{lk["line"]}" stroke-width="{2 * PIPE_R}" stroke-linecap="round" '
         f'style="{dash}"/><path class="rdz-pt{k}" d="{d}" fill="none" stroke="{lk["panel"]}" stroke-width="{2 * PIPE_R - 8}" '
         f'stroke-linecap="round" style="{dash}"/><g style="filter:drop-shadow(0 0 8px {rgba(lk["accent2"], .85)})">'
         f'<path class="rdz-pd{k}" d="{d}" fill="none" stroke="{lk["accent2"]}" stroke-width="10" stroke-linecap="round" '
         f'style="stroke-dasharray:2 22;stroke-dashoffset:0;opacity:0"/></g></svg>'
         + (D.pill(k, e["label"], at[0], at[1], "c", alts=alts) if at else "") + '</div>')
    q = [(x1 + nx * PIPE_R, y1 + ny * PIPE_R), (x2 + nx * PIPE_R, y2 + ny * PIPE_R), (x2 - nx * PIPE_R, y2 - ny * PIPE_R),
         (x1 - nx * PIPE_R, y1 - ny * PIPE_R)]
    D.bound(k, min(x for x, _ in q) - 6, min(y for _, y in q) - 6, max(x for x, _ in q) + 6, max(y for _, y in q) + 6)
    D.paths[k] = q + q[:1]                          # (its tube's outline: no label pill is put on it - labels())
    dd = max(0.5, min(1.2, ln / 1100))
    t_in = min(t + dd, D.t0 + D.dur - 0.05)         # (its tube is in: its dots show and start to flow, to the template's end)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    for c in (f".rdz-pe{k}", f".rdz-pt{k}"):
        D.tw(c, {"strokeDashoffset": f"{ln + 2:.1f}"}, {"strokeDashoffset": 0}, t, dd, "power2.inOut")
    D.tw(f".rdz-pd{k}", {"opacity": 0}, {"opacity": 1}, t_in, 0.25, "power1.out")
    rest = D.t0 + D.dur - t_in
    D.tw(f".rdz-pd{k}", {"strokeDashoffset": 0}, {"strokeDashoffset": f"{-PIPE_FLOW * rest:.1f}"}, t_in, rest, "none", ir=False,
         loop=True)                                 # (one fromTo of fixed values - a loop: never what the built time waits for)
    if at:
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + dd * 0.6, 0.4)
    return h, (mx, my)


def _street(D, k, e, t):
    (x1, y1), (x2, y2) = [(p[0] * W, p[1] * H) for p in (e["from"], e["to"])]
    L, ang, wd = math.hypot(x2 - x1, y2 - y1), math.degrees(math.atan2(y2 - y1, x2 - x1)), e["width"] * H
    on = lambda u, dy: (x1 + (x2 - x1) * u, y1 + (y2 - y1) * u + dy)          # noqa: E731 - (a point along it, dy px off its line)
    alts = [on(u, -wd / 2 - 46) for u in (0.25, 0.75, 0.15, 0.85)] + [on(u, wd / 2 + 46) for u in (0.5, 0.25, 0.75)]
    #        (its label's other places: along it, then below it - its middle is where a building on it goes, 2026-11-16 review)
    h = (f'<div class="rdz-el rdz-e{k} rdz-street"><div class="rdz-streetbox" style="left:{x1:.0f}px;top:{y1 - wd / 2:.0f}px;width:{L:.0f}px;'
         f'height:{wd:.0f}px;transform:rotate({ang:.2f}deg)"><div class="band rdz-sb{k}"><b></b></div></div>'
         + (D.pill(k, e["label"], (x1 + x2) / 2, (y1 + y2) / 2 - wd / 2 - 46, "c", alts=alts) if e.get("label") else "") + '</div>')
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    ox, oy = abs(y2 - y1) / L * wd / 2, abs(x2 - x1) / L * wd / 2    # (its band's box: an arrow joins it there - 2026-11-26)
    D.bound(k, min(x1, x2) - ox, min(y1, y2) - oy, max(x1, x2) + ox, max(y1, y2) + oy)
    D.tw(f".rdz-sb{k}", {"scaleX": 0}, {"scaleX": 1}, t, 0.7, "power3.inOut")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.45, 0.4)
    return h, ((x1 + x2) / 2, (y1 + y2) / 2)


def _building(D, k, e, t):
    x, y = e["x"] * W, e["y"] * H
    bw = e["w"] * W
    bh = e["h"] * H if "h" in e else min(0.8 * H, e["floors"] * 34 + 20)
    dep = bw * 0.42                                 # (the side face's depth, up and right: an isometric look)
    lk, a = D.lk, D.lk["accent"]
    tone = lk.get("tone") or mix(lk["stage"], a, .3)        # (2026-11-16 review: its faces in the stage's own tone, never accent2)
    front, side, top = mix(lk["stage"], tone, .55), mix(lk["stage"], tone, .3), mix(lk["stage"], a, .42)
    w_on, w_off = (rgba(lk["light"], .78), rgba(lk["light"], .14)) if lk["mode"] == "dark" else (rgba(lk["ink"], .5), rgba(lk["ink"], .12))
    L, R, T, B = x - bw / 2, x + bw / 2, y - bh, y
    poly = lambda pts: " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)    # noqa: E731
    floors = max(1, min(40, int(e.get("floors") or round(bh / 34))))
    cols = max(2, min(8, int(bw // 34)))
    win, lit = [], random.Random(f"{k}{e.get('label')}")
    fh, cw = (bh - 18) / floors, bw / cols
    for f in range(floors):
        for c in range(cols):
            on = lit.random() < 0.62
            win.append(f'<rect x="{L + c * cw + cw * .22:.1f}" y="{T + 12 + f * fh + fh * .22:.1f}" width="{cw * .56:.1f}" height="{fh * .5:.1f}" '
                       f'rx="2" fill="{w_on if on else w_off}"/>')
    sv = (f'<svg class="rdz-bd{k}" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="position:absolute;left:0;top:0;overflow:visible;'
          f'transform-origin:{x:.1f}px {y:.1f}px">'
          f'<polygon points="{poly([(R, B), (R + dep, B - dep * .55), (R + dep, T - dep * .55), (R, T)])}" fill="{side}" stroke="{rgba(a, .85)}" stroke-width="3"/>'
          f'<polygon points="{poly([(L, T), (R, T), (R + dep, T - dep * .55), (L + dep, T - dep * .55)])}" fill="{top}" stroke="{a}" stroke-width="3"/>'
          f'<rect x="{L:.1f}" y="{T:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{front}" stroke="{a}" stroke-width="3"/>'
          f'<g class="rdz-bw{k}">{"".join(win[:320])}</g></svg>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-building"><div class="rdz-glow" style="position:absolute;inset:0">{sv}</div>'
         + (D.pill(k, e["label"], x + dep / 2, T - dep * .55 - 50, "c") if e.get("label") else "") + '</div>')
    D.mark(k, L, T - dep * .55, R + dep, B)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-bd{k}", {"scaleY": 0}, {"scaleY": 1}, t, 0.75, "power3.out")
    D.tw(f".rdz-bw{k}", {"opacity": 0}, {"opacity": 1}, t + 0.55, 0.4, "power1.out")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.6, 0.4)
    return h, (x, y - bh / 2)


_POSES = {"stand": "M-20 74 L-30 150 M20 74 L30 150 M-10 150 L-14 255 M10 150 L14 255",
          "walk": "M-20 74 L-38 140 M20 74 L40 132 M-10 150 L-32 255 M10 150 L34 255",
          "point": "M-20 74 L-30 150 M20 74 L70 34 M-10 150 L-14 255 M10 150 L14 255"}


def _figure(D, k, e, t):
    x, y, hh, n = e["x"] * W, e["y"] * H, e["h"] * H, e["count"]
    sc = hh / 262
    gap = 62 * sc * 1.25
    a, a2, st = D.lk["accent"], D.lk["accent2"], D.lk["stage"]
    x0 = x - gap * (n - 1) / 2
    figs = []
    for i in range(n):
        fx = max(40, min(W - 40, x0 + i * gap))
        col = a if i % 3 == 0 else a2
        figs.append(f'<svg class="rdz-fg{k}_{i} rdz-glow" viewBox="-80 -6 160 268" width="{160 * sc:.1f}" height="{268 * sc:.1f}" '
                    f'style="position:absolute;left:{fx - 80 * sc:.1f}px;top:{y - 262 * sc:.1f}px;overflow:visible">'
                    f'<circle cx="0" cy="30" r="24" fill="{rgba(st, .6)}" stroke="{col}" stroke-width="8"/>'
                    f'<path d="M-19 68 Q0 60 19 68 L16 148 Q0 154 -16 148 Z" fill="{rgba(st, .6)}" stroke="{col}" stroke-width="8" stroke-linejoin="round"/>'
                    f'<path d="{_POSES[e["pose"]]}" fill="none" stroke="{col}" stroke-width="12" stroke-linecap="round"/></svg>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-figure">{"".join(figs)}'
         + (D.pill(k, e["label"], x, y + 46, "c", alts=[(x, y - hh - 40)]) if e.get("label") else "") + '</div>')
    D.mark(k, x0 - 80 * sc, y - 262 * sc, x0 + gap * (n - 1) + 80 * sc, y + 4)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    for i in range(n):
        D.tw(f".rdz-fg{k}_{i}", {"y": 40, "opacity": 0}, {"y": 0, "opacity": 1}, t + i * 0.08, 0.45, "back.out(1.6)")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": -10}, {"opacity": 1, "y": 0}, t + 0.3 + n * 0.05, 0.4)
    return h, (x, y - hh / 2)


def _label(D, k, e, t):
    x, y = e["x"] * W, e["y"] * H
    h = f'<div class="rdz-el rdz-e{k} rdz-label">{D.pill(k, e["text"], x, y, "c")}</div>'
    (l_, t_), w_ = D.pills[-1]["at"][0], D.pills[-1]["w"]   # (its box: its pill's first place - an arrow that joins it pins
    D.bound(k, l_, t_, l_ + w_, t_ + 52)                    #  the pill there: _ends, labels() - 2026-11-26)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.1, "none")
    D.tw(f".rdz-p{k}", {"clipPath": '"inset(0 50% 0 50%)"', "y": 12}, {"clipPath": '"inset(0 0% 0 0%)"', "y": 0}, t, 0.45, "expo.out")
    return h, (x, y)


def _gauge(D, k, e, t):
    x, y = e["x"] * W, e["y"] * H
    R = e["size"] * H / 2 + 40
    a, a2, ink = D.lk["accent"], D.lk["accent2"], D.lk["ink"]
    # (2026-11-16 review) the dial, its reading and its label kept inside the camera's box: its middle moved in as far as they need
    lk, (x0, y0, x1, y1) = D.lk, D.box
    wt = text_px(lk, e["text"], 64, lk["display"], 900, 0, False)
    wl = text_px(lk, e.get("label") or "", 32, lk["text"], 700, 0.12) if e.get("label") else 0
    lfs, sl, rfs = 32.0, e.get("_slot"), 64.0        # (RI3 SC1b review: a Reaper scene's gauge label fitted to its room; the
    if sl and wt > 0.94 * sl[0] * W:                #  Diagram's own gauges have no "_slot": byte for byte as before; round 3:
        rfs = max(32.0, 64.0 * 0.94 * sl[0] * W / wt)   # its reading too)
        wt = text_px(lk, e["text"], rfs, lk["display"], 900, 0, False)
    if sl and wl > 0.94 * sl[0] * W:
        lfs = max(16.0, 32.0 * 0.94 * sl[0] * W / wl)
        wl = text_px(lk, e.get("label") or "", lfs, lk["text"], 700, 0.12)
    hw = max(R, wt / 2, wl / 2)
    low = 152 if e.get("label") else 100
    x = max(x0 + hw, min(x1 - hw, x)) if x1 - x0 > 2 * hw else (x0 + x1) / 2
    y = max(y0 + R, min(y1 - low, y)) if y1 - y0 > R + low else (y0 + y1) / 2
    arc = math.pi * (R - 16)
    v = e["value"] / 100
    gid = f"{D.eid}g{k}"
    ticks = "".join(f'<line x1="{R + math.cos(math.pi + math.pi * i / 10) * (R - 44):.1f}" y1="{R + math.sin(math.pi + math.pi * i / 10) * (R - 44):.1f}" '
                    f'x2="{R + math.cos(math.pi + math.pi * i / 10) * (R - 34 + (6 if i % 5 == 0 else 0)):.1f}" '
                    f'y2="{R + math.sin(math.pi + math.pi * i / 10) * (R - 34 + (6 if i % 5 == 0 else 0)):.1f}" stroke="{rgba(ink, .5)}" '
                    f'stroke-width="{4 if i % 5 == 0 else 2}"/>' for i in range(11))
    d_arc = f"M{16:.1f},{R:.1f} A{R - 16:.1f},{R - 16:.1f} 0 0 1 {2 * R - 16:.1f},{R:.1f}"
    parts = _num_parts(e["text"])
    shown = _fmt0(parts) if parts else e["text"]
    h = (f'<div class="rdz-el rdz-e{k} rdz-gauge"{_origin(e, x, y)}><svg class="rdz-glow" viewBox="0 0 {2 * R:.0f} {R + 10:.0f}" width="{2 * R:.0f}" height="{R + 10:.0f}" '
         f'style="position:absolute;left:{x - R:.0f}px;top:{y - R:.0f}px;overflow:visible"><defs><linearGradient id="{gid}" x1="0" x2="1">'
         f'<stop offset="0" stop-color="{a2}"/><stop offset="1" stop-color="{a}"/></linearGradient></defs>'
         f'<path d="{d_arc}" fill="none" stroke="{rgba(ink, .14)}" stroke-width="30" stroke-linecap="round"/>{ticks}'
         f'<path class="rdz-ga{k}" d="{d_arc}" fill="none" stroke="url(#{gid})" stroke-width="30" stroke-linecap="round" '
         f'style="stroke-dasharray:{arc:.1f};stroke-dashoffset:{arc:.1f}"/></svg>'
         f'<div class="rdz-needle rdz-gn{k}" style="left:{x:.0f}px;top:{y - 5:.0f}px;width:{R * .74:.0f}px;transform:rotate(180deg)"></div>'
         f'<div style="position:absolute;left:{x - 20:.0f}px;top:{y - 20:.0f}px;width:40px;height:40px;border-radius:50%;background:{a};'
         f'box-shadow:0 0 18px {rgba(a, .8)}"></div>'
         f'<div class="rdz-gtext rdz-disp rdz-gt{k}" style="left:{x - wt / 2:.0f}px;top:{y + 34:.0f}px;width:{wt:.0f}px;'
         + (f'font-size:{rfs:.0f}px;' if rfs < 64 else "") + 'text-align:center">'
         f'{esc(shown)}</div>'                      # (boxes of their measured width: never translateX(-50%) - see _stat)
         + (f'<div class="rdz-statl rdz-txt rdz-gl{k}" style="left:{x - wl / 2:.0f}px;top:{y + 112:.0f}px;width:{wl:.0f}px;'
            + (f'font-size:{lfs:.0f}px;' if lfs < 32 else "") + 'text-align:center">'
            + f'{esc(e["label"])}</div>' if e.get("label") else "") + '</div>')
    D.mark(k, x - hw, y - R, x + hw, y + low)
    _appear(D, k, e.get("_ent"), t, (x - hw, y - R, x + hw, y + low))
    D.tw(f".rdz-ga{k}", {"strokeDashoffset": f"{arc:.1f}"}, {"strokeDashoffset": f"{arc * (1 - v):.1f}"}, t + 0.2, 1.1, "power2.out")
    D.tw(f".rdz-gn{k}", {"rotation": 180}, {"rotation": 180 + 180 * v}, t + 0.2, 1.1, "power2.out")
    if parts:
        _count_js(D, f".rdz-gt{k}", parts, t + 0.2, 1.1)
    if e.get("label"):                              # (a transform, never a letter-spacing tween: its width stays the one measured)
        D.tw(f".rdz-gl{k}", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, t + 0.5, 0.45, "power2.out")
    return h, (x, y - R / 2)


def _lines(lk, text, px, avail, fam, weight, ls, upper=True):
    """how many lines a text wraps into at px in avail px - whole words, as the browser breaks them (99: one word alone is wider) -
    its words in capitals, or as written with upper=False (a note's lines, 2026-11-26)"""
    words = str(text or "").split()
    sp, n, cur = text_px(lk, " ", px, fam, weight, ls, False), 0, 0.0
    for w_ in words:
        ww = text_px(lk, w_, px, fam, weight, ls, upper)
        if ww > avail:
            return 99
        if n and cur + sp + ww <= avail:
            cur += sp + ww
        else:
            n, cur = n + 1, ww
    return n


def _phone(D, k, e, t):
    if e.get("look") in ("chat", "app"):           # (2026-11-26: its other looks - _phone_look; none / "list": the phone as
        return _phone_look(D, k, e, t)             #  before, byte for byte)
    lk, (x0, y0, x1, y1) = D.lk, D.box
    x, y = e["x"] * W, e["y"] * H
    ph = min(e["h"] * H, y1 - y0)
    pw, s = ph * 0.5, ph / 670.0                   # (s: its parts' scale - 1 at the default h 0.62)
    L, T = max(x0, min(x1 - pw, x - pw / 2)), max(y0, min(y1 - ph, y - ph / 2))
    # (2026-11-16 review: in a wide reaped face a 14-letter title went under the notch on 2 lines and 4-word rows overprinted)
    tav, tf = pw - 60 * s - 6, 34 * s              # its title on ONE line: the size its width takes (18 at the least, then an ellipsis)
    if e["title"]:
        tw = text_px(lk, e["title"], tf, lk["display"], 900, 0.06)
        if tw > tav:
            tf = max(18 * s, tf * tav / tw)
    rav, room, rf = pw - 96 * s - 6, ph - 142 * s, 18 * s    # its rows: ONE size, the largest 30 .. 18 px that wraps each in 2 lines
    for i in range(13):                                    # at most and fits them all in the phone (a word wider still breaks)
        px = (30 - i) * s
        ns = [_lines(lk, r, px, rav, lk["text"], 700, 0.03) for r in e["rows"]]
        if max(ns or [1]) <= 2 and sum(max(84 * s, n * px * 1.18 + 20 * s) + 1 for n in ns) <= room:
            rf = px
            break
    rows = "".join(f'<div class="row rdz-txt rdz-pr{k}_{i}"><i></i><span>{esc(r)}</span></div>' for i, r in enumerate(e["rows"]))
    h = (f'<div class="rdz-el rdz-e{k} rdz-phone"><div class="rdz-phonebox" style="left:{L:.0f}px;top:{T:.0f}px;width:{pw:.0f}px;height:{ph:.0f}px;'
         f'--s:{s:.3f};--tf:{tf:.1f}px;--rf:{rf:.1f}px"><div class="notch"></div><div class="bar rdz-disp"><span>{esc(e["title"] or "")}</span>'
         f'</div>{rows}</div></div>')
    D.mark(k, L, T, L + pw, T + ph)
    D.tw(f".rdz-e{k}", {"opacity": 0, "y": 120}, {"opacity": 1, "y": 0}, t, 0.55)
    for i in range(len(e["rows"])):
        D.tw(f".rdz-pr{k}_{i}", {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0}, t + 0.45 + i * 0.16, 0.35)
    return h, (L + pw / 2, T + ph / 2)


def _chart(D, k, e, t):
    x0, y0, x1, y1 = D.box                          # (its card's edge 26 px out, inside the camera's box - 2026-11-16 review)
    x, y, cw, ch = e["x"] * W, e["y"] * H, min(e["w"] * W, x1 - x0 - 52), min(e["h"] * H, y1 - y0 - 44)
    L, T = max(x0 + 26, min(x1 - 26 - cw, x - cw / 2)), max(y0 + 22, min(y1 - 22 - ch, y - ch / 2))
    a, a2, ink = D.lk["accent"], D.lk["accent2"], D.lk["ink"]
    vals = e["values"]
    top = max(max(vals), 0) or 1
    bot = min(min(vals), 0)
    span = (top - bot) or 1
    pad_t, pad_b = (100 if e.get("title") else 58), 44
    gh = ch - pad_t - pad_b
    base = T + pad_t + gh * (top / span)
    n = len(vals)
    gid = f"{D.eid}c{k}"
    grid = "".join(f'<line x1="{L:.0f}" x2="{L + cw:.0f}" y1="{T + pad_t + gh * i / 4:.1f}" y2="{T + pad_t + gh * i / 4:.1f}" '
                   f'stroke="{rgba(ink, .1)}" stroke-width="2"/>' for i in range(5))
    body, labs = "", ""
    slot = cw / n
    vfs, bfs = 28.0, 24.0                           # (RI3 round 3: a Reaper scene's chart - "_slot" - fits its values / bar labels
    if e.get("_slot"):                              #  to a bar's width; the Diagram's own charts: 28 / 24 px as before)
        wv_ = max([text_px(D.lk, _vtext(v), 28, D.lk["text"], 700, 0, False) for v in vals] or [1.0])
        wb_ = max([text_px(D.lk, str(x).upper(), 24, D.lk["text"], 700, 0.06) for x in e["labels"] if x] or [1.0])
        vfs = max(14.0, min(28.0, 28.0 * 0.92 * slot / wv_))
        bfs = max(12.0, min(24.0, 24.0 * 0.92 * slot / wb_))
    for i, v in enumerate(vals):
        cx = L + slot * (i + 0.5)
        yv = T + pad_t + gh * ((top - v) / span)
        if e["type"] == "bar":
            bw = slot * 0.58
            body += (f'<rect class="rdz-cb{k}_{i}" x="{cx - bw / 2:.1f}" y="{min(yv, base):.1f}" width="{bw:.1f}" height="{max(2, abs(base - yv)):.1f}" '
                     f'rx="6" fill="url(#{gid})" style="transform-origin:{cx:.1f}px {base:.1f}px"/>')
        vw = text_px(D.lk, _vtext(v), vfs, D.lk["text"], 700, 0, False)   # (its tweened value in a box of its measured width - see _stat)
        labs += (f'<div class="rdz-txt rdz-cv{k}_{i}" style="position:absolute;left:{cx - vw / 2:.0f}px;top:{yv - 46:.0f}px;width:{vw:.0f}px;'
                 f'text-align:center;font-size:{vfs:.0f}px;color:{ink};white-space:nowrap">{esc(_vtext(v))}</div>'
                 + (f'<div class="rdz-txt" style="position:absolute;left:{cx:.0f}px;top:{T + ch - pad_b + 8:.0f}px;transform:translateX(-50%);'
                    f'font-size:{bfs:.0f}px;color:{rgba(ink, .8)};letter-spacing:.06em;text-transform:uppercase;white-space:nowrap">{esc(e["labels"][i])}</div>'
                    if e["labels"][i] else ""))
    line_len = 0.0
    if e["type"] == "line":
        pts = [(L + slot * (i + 0.5), T + pad_t + gh * ((top - v) / span)) for i, v in enumerate(vals)]
        line_len = _len(pts)
        body += (f'<path class="rdz-cl{k}" d="M{" L".join(f"{px:.1f},{py:.1f}" for px, py in pts)}" fill="none" stroke="{a}" stroke-width="8" '
                 f'stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:{line_len + 2:.1f};stroke-dashoffset:{line_len + 2:.1f}"/>'
                 + "".join(f'<circle class="rdz-cd{k}_{i}" cx="{px:.1f}" cy="{py:.1f}" r="11" fill="{a2}" style="transform-origin:{px:.1f}px {py:.1f}px"/>'
                           for i, (px, py) in enumerate(pts)))
    h = (f'<div class="rdz-el rdz-e{k} rdz-chart"{_origin(e, L + cw / 2, T + ch / 2)}><div class="rdz-cardbox" style="left:{L - 26:.0f}px;top:{T - 22:.0f}px;width:{cw + 52:.0f}px;'
         f'height:{ch + 44:.0f}px;padding:0;border-top-width:6px"></div>'
         + (f'<div class="rdz-disp" style="position:absolute;left:{L:.0f}px;top:{T - 4:.0f}px;font-size:34px;color:{ink};text-transform:uppercase;'
            f'letter-spacing:.03em">{esc(e["title"])}</div>' if e.get("title") else "")
         + f'<svg class="rdz-svg rdz-glow" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs><linearGradient id="{gid}" x1="0" y1="1" x2="0" y2="0">'
           f'<stop offset="0" stop-color="{a2}"/><stop offset="1" stop-color="{a}"/></linearGradient></defs>{grid}'
           f'<line x1="{L:.0f}" x2="{L + cw:.0f}" y1="{base:.1f}" y2="{base:.1f}" stroke="{rgba(ink, .55)}" stroke-width="3"/>{body}</svg>{labs}</div>')
    D.mark(k, L - 26, T - 22, L + cw + 26, T + ch + 22)
    _appear(D, k, e.get("_ent"), t, (L - 26, T - 22, L + cw + 26, T + ch + 22))
    for i in range(n):
        if e["type"] == "bar":
            D.tw(f".rdz-cb{k}_{i}", {"scaleY": 0}, {"scaleY": 1}, t + 0.25 + i * 0.12, 0.6, "power3.out")
        else:
            D.tw(f".rdz-cd{k}_{i}", {"scale": 0}, {"scale": 1}, t + 0.25 + 0.9 * i / max(1, n - 1), 0.3, "back.out(2.5)")
        D.tw(f".rdz-cv{k}_{i}", {"opacity": 0, "y": 10}, {"opacity": 1, "y": 0}, t + 0.55 + i * 0.12, 0.3)
    if e["type"] == "line":
        D.tw(f".rdz-cl{k}", {"strokeDashoffset": f"{line_len + 2:.1f}"}, {"strokeDashoffset": 0}, t + 0.25, 0.9, "power2.inOut")
    return h, (L + cw / 2, T + ch / 2)


def _vtext(v):
    """a chart value as its label writes it, in the video's own language (studio/vlang.py: hf_build sets the page's while it builds;
    2026-11-16 review: Python's '12,000' / '2.5' stayed on a German page whose stat counter read '12.000' / '2,5') - grouped from
    10,000 on as the counter groups it (a year, a count under it: its digits as written), its own decimals (6 at most)"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    from studio import vlang as VL
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    dec = len(s.split(".")[1]) if "." in s else 0
    return VL.num(v, dec) if abs(v) >= 10000 else s.replace(".", VL.seps()[1])


def _stat(D, k, e, t):
    x, y = e["x"] * W, e["y"] * H
    parts = _num_parts(e["value"], e.get("prefix") or "", e.get("suffix") or "")
    ent = e.get("_ent")                             # (studio/scenes.py's entrance - none: the Diagram's own, byte for byte)
    shown = (_fmt0(parts) if parts and ent in (None, "count") else      # (no count-up: its number as it ends, from the start)
             (_fmt_end(parts) if parts else                          # (in the page's language, as the count-up ends: RI3 SC1 review)
              f"{e.get('prefix') or ''}{e['value']}{e.get('suffix') or ''}"))
    # (2026-11-16 review) its number as it ENDS (the count's last text, the widest) measured in the display face: a size its box
    # takes, its middle moved in so the number and its label stay inside the camera's box
    lk, (x0, y0, x1, y1) = D.lk, D.box
    last = (f"{parts[0]}{(f'{parts[1]:,.{parts[2]}f}' if parts[3] else f'{parts[1]:.{parts[2]}f}')}{parts[4]}" if parts else shown)
    fs, cap = 150.0, 0.62 * (x1 - x0)              # (a number takes 2/3 of the frame at most: the scene's other elements keep room)
    sl = e.get("_slot")                             # (RI3 SC1b: a Reaper scene's stat inside its room - studio/scenes.py; the
    if sl:                                          #  Diagram's own stats have none: byte for byte as before)
        cap, hh = min(cap, 0.94 * sl[0] * W), 0.47 * sl[1] * H   # (its half room: 0.64 fs above its middle, 0.36 fs + label below)
        fs = max(64.0, min(fs, hh / 0.64, (hh - (54 if e.get("label") else 0)) / 0.36))
    wv = text_px(lk, last, fs, lk["display"], 900, 0, False)
    if wv > cap:
        fs, wv = max(64.0, fs * cap / wv), cap
        if sl:                                      # (RI3 SC1b review: at the 64 px floor it is wider than cap - its real width,
            wv = text_px(lk, last, fs, lk["display"], 900, 0, False)   # so the scene's overlap check sees it)
    wl = text_px(lk, e.get("label") or "", 32, lk["text"], 700, 0.12) if e.get("label") else 0
    lfs = 32.0
    if sl and wl > 0.94 * sl[0] * W:                # (a scene's label fitted to its room)
        lfs = max(16.0, 32.0 * 0.94 * sl[0] * W / wl)
        wl = text_px(lk, e.get("label") or "", lfs, lk["text"], 700, 0.12)
    hw = min((x1 - x0) / 2, max(wv, wl) / 2)
    x = max(x0 + hw, min(x1 - hw, x))
    top_v, low = 0.64 * fs, 0.36 * fs + (54 if e.get("label") else 0)
    y = max(y0 + top_v, min(y1 - low, y)) if y1 - y0 > top_v + low else (y0 + y1) / 2
    # (a box of its measured width, centred by its own left - never translateX(-50%): GSAP turns that into pixels when it first
    #  tweens the element, while the count still reads "0 FANS", and the finished number then sat off to the right)
    h = (f'<div class="rdz-el rdz-e{k} rdz-stat"><div class="rdz-statv rdz-disp rdz-sv{k}" style="left:{x - wv / 2:.0f}px;top:{y - 0.64 * fs:.0f}px;'
         f'width:{wv:.0f}px;font-size:{fs:.0f}px;text-align:center">{esc(shown)}</div>'
         + (f'<div class="rdz-statl rdz-txt rdz-sl{k}" style="left:{x - wl / 2:.0f}px;top:{y + 0.36 * fs + 12:.0f}px;width:{wl:.0f}px;'
            + (f'font-size:{lfs:.0f}px;' if lfs < 32 else "")
            + f'text-align:center">{esc(e["label"])}</div>' if e.get("label") else "") + '</div>')
    D.mark(k, x - hw, y - top_v, x + hw, y + low)
    if ent == "wipe":
        _appear(D, k, ent, t, (x - hw, y - top_v, x + hw, y + low))
    else:
        D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    if ent == "rise":
        D.tw(f".rdz-sv{k}", {"y": 40, "opacity": 0}, {"y": 0, "opacity": 1}, t, 0.5, "power3.out")
    elif ent != "wipe":
        D.tw(f".rdz-sv{k}", {"scale": 0.55 if ent == "pop" else 0.7, "opacity": 0}, {"scale": 1, "opacity": 1}, t, 0.5,
             "back.out(1.7)")
    if parts and ent in (None, "count"):
        _count_js(D, f".rdz-sv{k}", parts, t + 0.05, 1.0)
    if e.get("label"):
        D.tw(f".rdz-sl{k}", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, t + 0.35, 0.4)
    return h, (x, y)


def _card(D, k, e, t):
    x0, y0, x1, y1 = D.box                          # (inside the camera's box - 2026-11-16 review)
    x, y, cw = e["x"] * W, e["y"] * H, min(e["w"] * W, x1 - x0)
    est = 110 + 46 * len(e["lines"])
    L, T = max(x0, min(x1 - cw, x - cw / 2)), max(y0, min(y1 - est, y - est / 2))
    lines = "".join(f'<p class="rdz-txt rdz-cl{k}_{i}">{esc(r)}</p>' for i, r in enumerate(e["lines"]))
    h = (f'<div class="rdz-el rdz-e{k} rdz-card"><div class="rdz-cardbox" style="left:{L:.0f}px;top:{T:.0f}px;width:{cw:.0f}px">'
         + (f'<h3 class="rdz-disp">{esc(e["title"])}</h3>' if e.get("title") else "") + f'{lines}</div></div>')
    D.mark(k, L, T, L + cw, T + est)
    D.tw(f".rdz-e{k}", {"opacity": 0, "y": 40}, {"opacity": 1, "y": 0}, t, 0.5)
    for i in range(len(e["lines"])):
        D.tw(f".rdz-cl{k}_{i}", {"opacity": 0, "x": -16}, {"opacity": 1, "x": 0}, t + 0.3 + i * 0.14, 0.35)
    return h, (L + cw / 2, T + est / 2)


_KEYS = "123456789*0#"                              # (a keypad's 12 keys, row by row)


def _keypad(D, k, e, t):
    """(2026-11-26) a key panel (3 x 4 keys on the style's panel, its accent edge) someone types a code on: its keys pop in, then
    each digit of its code lights its key in turn and fills a dot of its display - dots, never the digits (no number nobody said is
    shown); kept inside the camera's box"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    a, a2, ink, light = lk["accent"], lk["accent2"], lk["ink"], lk["light"]
    ph = min(e["size"] * H, y1 - y0)
    u, bd = ph / 560.0, 4.0                         # (u: its parts' scale - 1 at 560 px tall; bd: its accent edge)
    pw = 380 * u
    L, T = max(x0, min(x1 - pw, e["x"] * W - pw / 2)), max(y0, min(y1 - ph, e["y"] * H - ph / 2))
    iw, ih, pad, gap, dh = pw - 2 * bd, ph - 2 * bd, 22 * u, 12 * u, 84 * u
    kw, kh = (iw - 2 * pad - 2 * gap) / 3, (ih - 2 * pad - dh - 18 * u - 3 * gap) / 4
    code, keys = str(e.get("code") or ""), []
    for i, ch in enumerate(_KEYS):
        r_, c_ = divmod(i, 3)
        kx, ky = pad + c_ * (kw + gap), pad + dh + 18 * u + r_ * (kh + gap)
        lit = "".join(f'<i class="rdz-kh{k}_{j}" style="position:absolute;inset:0;border-radius:inherit;background:{rgba(a2, .5)};'
                      f'box-shadow:0 0 {22 * u:.0f}px {rgba(a2, .85)}"></i>' for j, d_ in enumerate(code) if _KEYS.index(d_) == i)
        keys.append(f'<div class="rdz-kk{k}_{i}" style="position:absolute;left:{kx:.1f}px;top:{ky:.1f}px;width:{kw:.1f}px;'
                    f'height:{kh:.1f}px;box-sizing:border-box;border-radius:{14 * u:.0f}px;background:{rgba(light, .07)};border:2px solid '
                    f'{rgba(a, .6)};display:flex;align-items:center;justify-content:center">{lit}<b class="rdz-disp" style="position:'
                    f'relative;font-size:{kh * .46:.0f}px;line-height:1;color:{ink}">{esc(ch)}</b></div>')
    dbg = mix(lk["stage"], "#000000", .55)          # (its display dark on any stage, as the phone's screen - its empty dots on it)
    ring = rgba(light if lum(dbg) < 0.35 else lk["dark"], .45)
    n, slots, dw = len(code), len(code) or 4, iw - 2 * pad
    sp = min(44 * u, (dw - 36 * u) / slots)
    rd, dots = min(12 * u, sp * 0.34), ""
    for j in range(slots):
        cx = (dw - 4) / 2 + (j - (slots - 1) / 2) * sp
        at = (f"position:absolute;left:{cx - rd:.1f}px;top:{(dh - 4) / 2 - rd:.1f}px;width:{2 * rd:.1f}px;height:{2 * rd:.1f}px;"
              f"border-radius:50%")
        dots += f'<i style="{at};box-sizing:border-box;border:2px solid {ring}"></i>'
        if j < n:
            dots += f'<i class="rdz-kd{k}_{j}" style="{at};background:{a2};box-shadow:0 0 {12 * u:.0f}px {rgba(a2, .9)}"></i>'
    disp = (f'<div style="position:absolute;left:{pad:.1f}px;top:{pad:.1f}px;width:{dw:.1f}px;height:{dh:.1f}px;box-sizing:border-box;'
            f'border-radius:{12 * u:.0f}px;background:{dbg};border:2px solid {rgba(lk["line"], .9)}">{dots}</div>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-keypad"><div class="rdz-kp{k}" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;'
         f'width:{pw:.0f}px;height:{ph:.0f}px;box-sizing:border-box;border-radius:{30 * u:.0f}px;background:{rgba(lk["panel"], .94)};'
         f'border:{bd:.0f}px solid {a};box-shadow:0 24px 50px rgba(0,0,0,.45),0 0 30px {rgba(a, .3)}">{disp}{"".join(keys)}</div>'
         + (D.pill(k, e["label"], L + pw / 2, T + ph + 40, "c", alts=[(L + pw / 2, T - 40)]) if e.get("label") else "") + '</div>')
    D.mark(k, L, T, L + pw, T + ph)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-kp{k}", {"scale": 0.82}, {"scale": 1}, t, 0.5, "back.out(1.7)")
    for i in range(len(_KEYS)):
        D.tw(f".rdz-kk{k}_{i}", {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1}, t + 0.12 + i * 0.03, 0.3, "back.out(2)")
    t1, end = t + 0.8, D.t0 + D.dur - 0.35          # (its code once every key is in, a digit at a time, all before the shot ends)
    step = 0.24 if n < 2 else max(0.08, min(0.24, (end - t1) / (n - 1)))
    for j in range(n):                              # (a light's later tween ir=False: the same frame at every seek)
        tj = min(end, t1 + j * step)
        D.tw(f".rdz-kh{k}_{j}", {"opacity": 0}, {"opacity": 1}, tj, 0.08, "none")
        D.tw(f".rdz-kh{k}_{j}", {"opacity": 1}, {"opacity": 0}, tj + 0.16, 0.3, "power1.out", ir=False)
        D.tw(f".rdz-kd{k}_{j}", {"scale": 0, "opacity": 0}, {"scale": 1, "opacity": 1}, tj, 0.2, "back.out(2.4)")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.4, 0.4)
    return h, (L + pw / 2, T + ph / 2)


def _note(D, k, e, t):
    """(2026-11-26) a sticky note pinned at -4 degrees - its paper the style's second colour mixed to its light, a pin dot in its
    accent - with its 1-4 lines in the text face as written (never in capitals), in ONE size that fits them all (_lines: 2 lines each
    at most), kept inside the camera's box with its turn and its swing; it drops in with a small swing"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    a, a2, light = lk["accent"], lk["accent2"], lk["light"]
    nw, nh, m = 400.0, 380.0, 36.0                  # (m: its turn and its swing reach up to 36 px past its square)
    L, T = max(x0 + m, min(x1 - m - nw, e["x"] * W - nw / 2)), max(y0 + m, min(y1 - m - nh, e["y"] * H - nh / 2))
    paper = next((mix(a2, light, f) for f in (.55, .65, .75, .85) if lum(mix(a2, light, f)) >= 0.5), mix(a2, light, .92))
    ink = lk["dark"] if (lum(paper) + .05) / (lum(lk["dark"]) + .05) >= 4.5 else "#14161C"   # (its words dark on its light paper)
    sx, sy, sb = 34.0, 58.0, 30.0                   # (its sides, its top - its glue strip and its pin - and its bottom)
    av, room, fs = nw - 2 * sx - 4, nh - sy - sb, 22.0
    for px in range(46, 21, -2):                    # (ONE size: the largest 46 .. 22 px that wraps each line in 2 at most and fits
        ns = [_lines(lk, r, px, av, lk["text"], 700, 0.0, False) for r in e["lines"]]   # them all - a word wider still breaks)
        if max(ns or [1]) <= 2 and sum(ns) * px * 1.22 + 10 * (len(ns) - 1) <= room:
            fs = float(px)
            break
    lines = "".join(f'<p class="rdz-txt rdz-nl{k}_{i}" style="margin:{10 if i else 0}px 0 0;font-size:{fs:.0f}px;line-height:1.22;'
                    f'color:{ink};overflow-wrap:anywhere">{esc(r)}</p>' for i, r in enumerate(e["lines"]))
    h = (f'<div class="rdz-el rdz-e{k} rdz-note"><div class="rdz-nb{k}" style="position:absolute;left:{L:.0f}px;top:{T:.0f}px;'
         f'width:{nw:.0f}px;height:{nh:.0f}px;box-sizing:border-box;padding:{sy:.0f}px {sx:.0f}px {sb:.0f}px;border-radius:6px;'
         f'background:linear-gradient(170deg,{rgba(light, .5)} 0%,{rgba(light, 0)} 42%),{paper};box-shadow:0 22px 40px rgba(0,0,0,.42);'
         f'transform:rotate(-4deg);transform-origin:50% 26px"><i style="position:absolute;left:0;top:0;right:0;height:{sy - 18:.0f}px;'
         f'border-radius:6px 6px 0 0;background:{rgba(a2, .38)}"></i><b style="position:absolute;left:{nw / 2 - 14:.0f}px;top:12px;'
         f'width:28px;height:28px;border-radius:50%;background:{a};box-shadow:0 0 14px {rgba(a, .85)},0 4px 6px rgba(0,0,0,.45)"></b>'
         f'{lines}</div>'
         + (D.pill(k, e["label"], L + nw / 2, T + nh + 56, "c", alts=[(L + nw / 2, T - 58)]) if e.get("label") else "") + '</div>')
    D.mark(k, L - 2, T - 14, L + nw + 25, T + nh + 14)      # (its square turned -4 degrees about its pin)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-nb{k}", {"y": -70, "rotation": 7}, {"y": 0, "rotation": -4}, t, 0.85, "back.out(2.6)")
    for i in range(len(e["lines"])):
        D.tw(f".rdz-nl{k}_{i}", {"opacity": 0, "x": -10}, {"opacity": 1, "x": 0}, t + 0.45 + i * 0.16, 0.35)
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.5, 0.4)
    return h, (L + nw / 2, T + nh / 2)


def _sign(D, k, e, t):
    """(2026-11-26) a warning sign: a triangle (its edge in the style's second colour on its panel, a '!' in its display face) over a
    plate with its words (in the text face, measured: a size its plate takes), kept inside the camera's box; it pops in, then blinks
    twice"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    a, a2, ink = lk["accent"], lk["accent2"], lk["ink"]
    tw_, th, gap, plh, fs = 260.0, 228.0, 18.0, 64.0, 34.0
    wt = text_px(lk, e["text"], fs, lk["text"], 800, 0.06)
    cap = min(x1 - x0, 760.0) - 52                  # (its plate: 26 px a side around its words, 760 px wide at most)
    if wt > cap:
        fs = max(18.0, fs * cap / wt)
        wt = text_px(lk, e["text"], fs, lk["text"], 800, 0.06)
    pw_ = min(x1 - x0, max(tw_, wt + 52))
    hw, tot = max(tw_, pw_) / 2, th + gap + plh
    cx, top = max(x0 + hw, min(x1 - hw, e["x"] * W)), max(y0, min(y1 - tot, e["y"] * H - tot / 2))
    pan, edge = rgba(lk["panel"], .94), rgba(lk["line"], .9)
    tri = (f'<svg viewBox="0 0 {tw_:.0f} {th:.0f}" width="{tw_:.0f}" height="{th:.0f}" style="position:absolute;left:0;top:0;'
           f'overflow:visible;filter:drop-shadow(0 0 12px {rgba(a2, .7)})"><polygon points="{tw_ / 2:.0f},16 {tw_ - 14:.0f},'
           f'{th - 14:.0f} 14,{th - 14:.0f}" fill="{pan}" stroke="{a2}" stroke-width="14" stroke-linejoin="round"/></svg>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-sign"><div class="rdz-sg{k}" style="position:absolute;left:{cx - tw_ / 2:.0f}px;'
         f'top:{top:.0f}px;width:{tw_:.0f}px;height:{th:.0f}px">{tri}<b class="rdz-disp" style="position:absolute;left:0;'
         f'top:{th * .3:.0f}px;width:{tw_:.0f}px;height:{th * .64:.0f}px;display:flex;align-items:center;justify-content:center;'
         f'font-size:{th * .38:.0f}px;line-height:1;color:{a2}">!</b></div>'
         f'<div class="rdz-sp{k}" style="position:absolute;left:{cx - pw_ / 2:.0f}px;top:{top + th + gap:.0f}px;width:{pw_:.0f}px;'
         f'height:{plh:.0f}px;box-sizing:border-box;border-radius:10px;background:{pan};border:2px solid {edge};border-top:6px solid '
         f'{a};box-shadow:0 14px 30px rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center"><span class="rdz-txt" '
         f'style="font-weight:800;font-size:{fs:.0f}px;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;color:{ink}">'
         f'{esc(e["text"])}</span></div>'
         + (D.pill(k, e["label"], cx, top + tot + 40, "c", alts=[(cx, top - 40)]) if e.get("label") else "") + '</div>')
    D.mark(k, cx - hw, top, cx + hw, top + tot)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.12, "none")
    D.tw(f".rdz-sg{k}", {"scale": 0.3, "opacity": 0}, {"scale": 1, "opacity": 1}, t, 0.5, "back.out(2.2)")
    if t + 1.2 <= D.t0 + D.dur - 0.05:              # (it blinks twice when the shot has room - every later opacity tween ir=False)
        for at, fr, to in ((0.6, 1, 0.25), (0.74, 0.25, 1), (0.9, 1, 0.25), (1.04, 0.25, 1)):
            D.tw(f".rdz-sg{k}", {"opacity": fr}, {"opacity": to}, t + at, 0.12, "none", ir=False)
    D.tw(f".rdz-sp{k}", {"opacity": 0, "y": 16}, {"opacity": 1, "y": 0}, t + 0.3, 0.4)
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.5, 0.4)
    return h, (cx, top + th / 2)


# (a game controller's outline in 320 x 200 - _console draws its D-pad, buttons and sticks over it)
_PAD = ("M96,36 L224,36 C262,36 282,52 292,86 L312,150 C320,180 296,198 270,186 C254,178 244,162 232,146 L220,130 L100,130 L88,146 "
        "C76,162 66,178 50,186 C24,198 0,180 8,150 L28,86 C38,52 58,36 96,36 Z")
# (an app tile's simple glyphs in 100 x 100: a dot, a square, play, bars, a plus, a chat bubble, a key, a heart)
_GLYPHS = ('<circle cx="50" cy="50" r="22" fill="{c}"/>',
           '<rect x="27" y="27" width="46" height="46" rx="10" fill="none" stroke="{c}" stroke-width="10"/>',
           '<polygon points="38,26 76,50 38,74" fill="{c}"/>',
           '<path d="M28 74V54M50 74V28M72 74V44" fill="none" stroke="{c}" stroke-width="12" stroke-linecap="round"/>',
           '<path d="M50 26V74M26 50H74" fill="none" stroke="{c}" stroke-width="12" stroke-linecap="round"/>',
           '<path d="M24 30H76V64H48L34 77V64H24Z" fill="{c}"/>',
           '<circle cx="50" cy="42" r="17" fill="none" stroke="{c}" stroke-width="10"/><path d="M50 59V77" stroke="{c}" '
           'stroke-width="10" stroke-linecap="round"/>',
           '<path d="M50 75C22 56 24 31 39 29C45 28 48 32 50 36C52 32 55 28 61 29C76 31 78 56 50 75Z" fill="{c}"/>')


def _ink_on(c, lk):
    """the look's dark or its light: whichever reads better on a ground c (#RRGGBB)"""
    lc = lum(c)
    return lk["dark"] if (lc + .05) / (lum(lk["dark"]) + .05) >= (lum(lk["light"]) + .05) / (lc + .05) else lk["light"]


def _door(D, k, e, t):
    """(2026-11-26) a door in a thick frame of the style's accent: its panel (the stage's own tone, two inset panels, a handle in its
    second colour) hangs on its left hinge and, on its word, swings open - scaleX 1 -> .22 from its hinge at t + 0.5 - while light
    spills from the gap, around it and across the floor in front of it; "open": false keeps it shut (a line of light under it).
    x, y = its middle; kept inside the camera's box with its light on the floor"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    a, a2, st = lk["accent"], lk["accent2"], lk["stage"]
    tone = lk.get("tone") or mix(st, a, .3)
    lit = mix(lk["light"], a2, .25) if lk["mode"] == "dark" else mix(a2, lk["light"], .3)    # (the light of the room behind it)
    dh = min(e["h"] * H, (y1 - y0) / 1.26)          # (its height + its light on the floor below its sill: 0.26 of it)
    u = dh / 540.0                                  # (its parts' scale: 1 at 540 px tall)
    dw, fb, sp = dh * 0.5, max(10.0, 24 * u), dh * 0.26     # (its width, its frame's thickness, its light's reach on the floor)
    iw, ih, pg = dw - 2 * fb, dh - fb, max(4.0, 8 * u)      # (its doorway - no frame at its sill - and the gap under its panel)
    m = iw * 0.25                                   # (its light on the floor ends a quarter of the doorway wider each side,
    ov = max(0.0, m - fb)                           #  this far past its frame)
    L = max(x0 + ov, min(x1 - ov - dw, e["x"] * W - dw / 2))
    T = max(y0, min(y1 - dh - sp, e["y"] * H - dh / 2))
    face, gid, sw = mix(st, tone, .62), f"{D.eid}w{k}", iw + 2 * m
    at = f"position:absolute;left:{L + fb:.1f}px;top:{T + fb:.1f}px;width:{iw:.1f}px"     # (its doorway's box)
    wash = (f'<svg class="rdz-dw{k}" style="position:absolute;left:{L + fb - m:.1f}px;top:{T + dh:.1f}px;width:{sw:.1f}px;'
            f'height:{sp:.1f}px;overflow:visible;transform-origin:50% 0" viewBox="0 0 {sw:.1f} {sp:.1f}"><defs><linearGradient '
            f'id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{lit}" stop-opacity=".6"/><stop offset="1" '
            f'stop-color="{lit}" stop-opacity="0"/></linearGradient></defs><polygon points="{m:.1f},0 {m + iw:.1f},0 {sw:.1f},'
            f'{sp:.1f} 0,{sp:.1f}" fill="url(#{gid})"/></svg>')
    room = (f'<div class="rdz-dl{k}" style="{at};height:{ih:.1f}px;background:linear-gradient(180deg,{lit} 0%,'
            f'{mix(lit, a2, .25)} 100%)"></div>')
    halo = (f'<div class="rdz-dh{k}" style="{at};height:{ih:.1f}px;box-shadow:0 0 {70 * u:.0f}px {14 * u:.0f}px '
            f'{rgba(lit, .55)}"></div>' if e["open"] else "")
    insets = "".join(f'<i style="position:absolute;left:{iw * .16:.1f}px;top:{ih * f_:.1f}px;width:{iw * .68:.1f}px;height:'
                     f'{ih * .34:.1f}px;border:{max(2.0, 4 * u):.1f}px solid {rgba(a, .38)};border-radius:{6 * u:.1f}px"></i>'
                     for f_ in (.07, .52))
    panel = (f'<div class="rdz-dp{k}" style="{at};height:{ih - pg:.1f}px;transform-origin:0 50%;border-radius:{4 * u:.1f}px;'
             f'background:linear-gradient(90deg,{mix(face, "#000000", .3)} 0%,{face} 16%,{face} 100%);box-shadow:inset 0 0 0 2px '
             f'{rgba(a, .9)}">{insets}<b style="position:absolute;left:{iw * .8:.1f}px;top:{ih * .5 - 10 * u:.1f}px;width:'
             f'{20 * u:.1f}px;height:{20 * u:.1f}px;border-radius:50%;background:{a2};box-shadow:0 0 {12 * u:.0f}px '
             f'{rgba(a2, .9)}"></b></div>')
    frame = (f'<div class="rdz-df{k}" style="position:absolute;left:{L:.1f}px;top:{T:.1f}px;width:{dw:.1f}px;height:{dh:.1f}px;'
             f'border:{fb:.1f}px solid {a};border-bottom:0;border-radius:{10 * u:.1f}px {10 * u:.1f}px 0 0;box-shadow:0 0 '
             f'{26 * u:.0f}px {rgba(a, .5)},inset 0 0 {16 * u:.0f}px {rgba(a, .4)}"></div><div style="position:absolute;left:'
             f'{L - ov:.1f}px;top:{T + dh - 3 * u:.1f}px;width:{dw + 2 * ov:.1f}px;height:{6 * u:.1f}px;border-radius:'
             f'{3 * u:.1f}px;background:{rgba(a, .7)}"></div>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-door">{wash}{room}{halo}{panel}{frame}'
         + (D.pill(k, e["label"], L + dw / 2, T + dh + 46, "c", alts=[(L + dw / 2, T - 40)]) if e.get("label") else "") + '</div>')
    D.mark(k, L, T, L + dw, T + dh)
    D.bound(k, L + fb - m, T + dh, L + fb - m + sw, T + dh + sp)   # (2026-11-26 review: its light on the floor, its sill
    #   as wide, in its box - the push frames them, _cam_box; a bound, never a mark: a label pill may still sit on the light)
    D.tw(f".rdz-e{k}", {"opacity": 0, "y": 40}, {"opacity": 1, "y": 0}, t, 0.5)
    if e["open"]:                                   # (it swings open on its hinge: the light in its gap, around it, on the floor)
        D.tw(f".rdz-dp{k}", {"scaleX": 1}, {"scaleX": 0.22}, t + 0.5, 0.7, "power2.inOut")
        D.tw(f".rdz-dl{k}", {"opacity": 0}, {"opacity": 1}, t + 0.5, 0.35, "power1.out")
        D.tw(f".rdz-dh{k}", {"opacity": 0}, {"opacity": 1}, t + 0.65, 0.6, "power1.out")
        D.tw(f".rdz-dw{k}", {"opacity": 0, "scaleX": 0.4}, {"opacity": 1, "scaleX": 1}, t + 0.65, 0.6, "power2.out")
    else:                                           # (shut: a line of light under it, a faint light on the floor)
        D.tw(f".rdz-dl{k}", {"opacity": 0}, {"opacity": 1}, t + 0.5, 0.4, "power1.out")
        D.tw(f".rdz-dw{k}", {"opacity": 0, "scaleX": 0.6}, {"opacity": 0.35, "scaleX": 0.6}, t + 0.5, 0.4, "power1.out")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.45, 0.4)
    return h, (L + dw / 2, T + dh / 2)


def _console(D, k, e, t):
    """(2026-11-26) a game console: its box (the stage's own tone, an isometric top and side as a building has, its accent edges, a
    power light in the style's second colour) with a light strip drawn on across its front in that colour, and a controller's
    outline in front of it in its accent glow; x, y = the middle of its front; kept inside the camera's box"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    a, a2, st = lk["accent"], lk["accent2"], lk["stage"]
    tone = lk.get("tone") or mix(st, a, .3)
    cw = min(e["w"] * W, (x1 - x0) / 1.14, (y1 - y0) / 0.58)   # (its front: its side 0.14 of it deep, all of it 0.58 of it tall)
    ch, dep, gw = cw * 0.3, cw * 0.14, cw * 0.5
    up, gh = dep * 0.55, gw * 0.625                 # (its top face's rise above its front; its controller, 320 x 200 in its units)
    low = gh * 0.62                                 # (its controller's part below its front)
    L = max(x0, min(x1 - cw - dep, e["x"] * W - cw / 2))
    T = max(y0 + up, min(y1 - ch - low, e["y"] * H - ch / 2))
    bw, bh, B = cw + dep, up + ch, T + ch
    poly = lambda pts: " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)    # noqa: E731
    front, side, top = mix(st, tone, .5), mix(st, tone, .28), mix(st, a, .36)
    body = (f'<svg class="rdz-xb{k}" style="position:absolute;left:{L:.1f}px;top:{T - up:.1f}px;width:{bw:.1f}px;height:{bh:.1f}px;'
            f'overflow:visible" viewBox="0 0 {bw:.1f} {bh:.1f}"><polygon points="{poly([(cw, bh), (bw, ch), (bw, 0), (cw, up)])}" '
            f'fill="{side}" stroke="{rgba(a, .85)}" stroke-width="3" stroke-linejoin="round"/><polygon points="'
            f'{poly([(0, up), (cw, up), (bw, 0), (dep, 0)])}" fill="{top}" stroke="{a}" stroke-width="3" stroke-linejoin="round"/>'
            f'<rect x="0" y="{up:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="{ch * .08:.1f}" fill="{front}" stroke="{a}" '
            f'stroke-width="3"/><rect x="{cw * .05:.1f}" y="{up + ch * .72:.1f}" width="{cw * .17:.1f}" height="'
            f'{max(3.0, ch * .05):.1f}" rx="2" fill="{rgba(lk["ink"], .3)}"/><circle cx="{cw * .93:.1f}" cy="{up + ch * .74:.1f}" '
            f'r="{max(4.0, ch * .045):.1f}" fill="{a2}"/></svg>')
    sh = max(4.0, ch * .045)                        # (its light strip's height)
    strip = (f'<div class="rdz-xs{k}" style="position:absolute;left:{L + cw * .08:.1f}px;top:{T + ch * .4 - sh / 2:.1f}px;width:'
             f'{cw * .84:.1f}px;height:{sh:.1f}px;border-radius:{sh / 2:.1f}px;background:{a2};box-shadow:0 0 14px {rgba(a2, .9)},'
             f'0 0 30px {rgba(a2, .45)};transform-origin:0 50%"></div>')
    gx, gy = L + cw / 2 - gw / 2, B - gh * 0.38      # (its controller over the lower part of its front)
    pad = (f'<svg class="rdz-xc{k} rdz-glow" style="position:absolute;left:{gx:.1f}px;top:{gy:.1f}px;width:{gw:.1f}px;height:'
           f'{gh:.1f}px;overflow:visible" viewBox="0 0 320 200"><path d="{_PAD}" fill="{rgba(st, .92)}" stroke="{a}" '
           f'stroke-width="9" stroke-linejoin="round"/><path d="M76 68V108M56 88H96" fill="none" stroke="{a}" stroke-width="10" '
           f'stroke-linecap="round"/>'
           + "".join(f'<circle cx="{bx_}" cy="{by_}" r="8" fill="{a2}"/>' for bx_, by_ in ((244, 70), (264, 88), (244, 106), (224, 88)))
           + f'<circle cx="126" cy="106" r="15" fill="none" stroke="{a}" stroke-width="7"/><circle cx="194" cy="106" r="15" '
             f'fill="none" stroke="{a}" stroke-width="7"/></svg>')
    h = (f'<div class="rdz-el rdz-e{k} rdz-console">{body}{strip}{pad}'
         + (D.pill(k, e["label"], L + cw / 2, B + low + 46, "c", alts=[(L + bw / 2, T - up - 40)]) if e.get("label") else "")
         + '</div>')
    D.mark(k, L, T - up, L + bw, B + low)
    D.tw(f".rdz-e{k}", {"opacity": 0}, {"opacity": 1}, t, 0.15, "none")
    D.tw(f".rdz-xb{k}", {"y": 40, "opacity": 0}, {"y": 0, "opacity": 1}, t, 0.55, "power3.out")
    D.tw(f".rdz-xs{k}", {"scaleX": 0}, {"scaleX": 1}, t + 0.4, 0.7, "power2.inOut")
    D.tw(f".rdz-xc{k}", {"y": 50, "scale": 0.85, "opacity": 0}, {"y": 0, "scale": 1, "opacity": 1}, t + 0.6, 0.5, "back.out(1.7)")
    if e.get("label"):
        D.tw(f".rdz-p{k}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, t + 0.6, 0.4)
    return h, (L + cw / 2, T + ch / 2)


def _phone_look(D, k, e, t):
    """(2026-11-26) a phone's other looks (its "look"; none or "list" is _phone's own, byte for byte). chat: its rows as message
    bubbles, one side then the other (its first on the left), each as wide as its words (as written, never in capitals) in ONE size
    measured to fit them all - larger when there are few, a typing bubble after fewer than 3 - standing in the screen's own flow, so
    none prints over the next. app: an app's home screen - 2-3 rows of 3 rounded tiles in the style's colours with simple glyphs
    (the first one pulsing, a dot on it) above its rows (3 at most, drawn as the list draws them). Its box, notch and title bar are
    the list's; kept inside the camera's box, never two-thirds empty"""
    lk, (x0, y0, x1, y1) = D.lk, D.box
    x, y = e["x"] * W, e["y"] * H
    ph = min(e["h"] * H, y1 - y0)
    pw, s = ph * 0.5, ph / 670.0                   # (s: its parts' scale - 1 at the default h 0.62, as the list's)
    L, T = max(x0, min(x1 - pw, x - pw / 2)), max(y0, min(y1 - ph, y - ph / 2))
    tav, tf = pw - 60 * s - 6, 34 * s              # (its title on ONE line in the size its width takes, as the list's)
    if e["title"]:
        tw = text_px(lk, e["title"], tf, lk["display"], 900, 0.06)
        if tw > tav:
            tf = max(18 * s, tf * tav / tw)
    a, a2, st, rows = lk["accent"], lk["accent2"], lk["stage"], e["rows"]
    pbg, n, rf, body = mix(st, "#000000", .55), len(rows), 18 * s, []      # (its screen's ground, as _css draws it)
    top, room, end = 118 * s, ph - 6 - 118 * s, D.t0 + D.dur - 0.45       # (its screen under its title bar, inside its 3 px edges)
    D.mark(k, L, T, L + pw, T + ph)
    D.tw(f".rdz-e{k}", {"opacity": 0, "y": 120}, {"opacity": 1, "y": 0}, t, 0.55)
    if e["look"] == "chat":
        sx, bx, by, gap = 22 * s, 20 * s, 12 * s, 14 * s     # (the screen's sides, a bubble's padding, the least gap between two)
        bmax = (pw - 6 - 2 * sx) * 0.84             # (a bubble: 84 % of the screen's width at most)
        av, typ, inc = bmax - 2 * bx - 4, n < 3, mix(pbg, lk["light"], .16)   # (its words' width; a typing bubble; a message in)
        cnt, fs, ns, tb = n + (1 if typ else 0), 18 * s, [], (2 * by + 20 * s + 4 if typ else 0)
        for c in range((56, 48, 42, 38, 34)[min(max(n, 1), 5) - 1], 17, -2):   # (ONE size: the largest that wraps each in 3 lines
            px = c * s                                                          #  at most and fits them all - larger when few)
            ns = [_lines(lk, r, px, av, lk["text"], 700, 0.0, False) for r in rows]
            if max(ns or [1]) <= 3 and sum(m * px * 1.22 + 2 * by + 4 for m in ns) + tb + gap * (cnt + 1) <= room - 40 * s:
                fs = px
                break
        est = sum(min(m, 3) * fs * 1.22 + 2 * by + 4 for m in ns) + tb
        sp = max(gap, min(5 * gap, (room - 40 * s - est) / (cnt + 1)))   # (the room left: shared above them and between them)
        for i, r in enumerate(rows):
            me = i % 2 == 1                         # (its first on the left - a message in - then one side, then the other)
            g = a if me else inc
            rad = " ".join(f"{v * s:.1f}px" for v in ((24, 24, 6, 24) if me else (24, 24, 24, 6)))   # (its tail's corner)
            glow = f";box-shadow:0 0 {18 * s:.0f}px {rgba(a, .35)}" if me else ""
            body.append(f'<div class="rdz-bub rdz-txt rdz-mb{k}_{i}" style="align-self:flex-{"end" if me else "start"};max-width:'
                        f'{bmax:.1f}px;padding:{by:.1f}px {bx:.1f}px;border-radius:{rad};background:{g};border:2px solid '
                        f'{rgba(a, .9) if me else rgba(a2, .4)};color:{_ink_on(g, lk)};overflow-wrap:anywhere;transform-origin:'
                        f'{"100%" if me else "0%"} 100%{glow}">{esc(r)}</div>')
        if typ:                                     # (its next one being typed, on the next side: its 3 dots go round twice)
            me = n % 2 == 1
            g = a if me else inc
            dots = "".join(f'<i class="rdz-md{k}_{j}" style="display:inline-block;width:{14 * s:.1f}px;height:{14 * s:.1f}px;margin:0 '
                           f'{4 * s:.1f}px;border-radius:50%;background:{_ink_on(g, lk)}"></i>' for j in range(3))
            body.append(f'<div class="rdz-typing rdz-mt{k}" style="align-self:flex-{"end" if me else "start"};padding:'
                        f'{by + 3 * s:.1f}px {bx:.1f}px;border-radius:{24 * s:.1f}px;background:{g};border:2px solid '
                        f'{rgba(a, .9) if me else rgba(a2, .4)};line-height:0;transform-origin:{"100%" if me else "0%"} '
                        f'100%">{dots}</div>')
        inner = (f'<div class="rdz-chat" style="position:absolute;left:0;right:0;top:{top:.1f}px;bottom:0;padding:'
                 f'{20 * s + sp - gap:.1f}px {sx:.1f}px {20 * s:.1f}px;display:flex;flex-direction:column;gap:{sp:.1f}px;'
                 f'font-size:{fs:.1f}px;line-height:1.22">{"".join(body)}</div>')
        t1 = t + 0.45
        step = 0.42 if cnt < 2 else max(0.16, min(0.42, (end - t1) / (cnt - 1)))
        for i in range(n):
            D.tw(f".rdz-mb{k}_{i}", {"opacity": 0, "y": 18, "scale": 0.86}, {"opacity": 1, "y": 0, "scale": 1}, t1 + i * step, 0.4,
                 "back.out(1.8)")
        if typ:
            tt = t1 + n * step
            D.tw(f".rdz-mt{k}", {"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1}, tt, 0.3, "back.out(2)")
            for j in range(3):                      # (every later tween on a dot immediateRender:false: the same frame at any seek)
                for c_ in range(2):
                    at_ = tt + 0.3 + c_ * 0.6 + j * 0.15
                    D.tw(f".rdz-md{k}_{j}", {"opacity": 0.3}, {"opacity": 1}, at_, 0.2, "none", ir=c_ == 0)
                    D.tw(f".rdz-md{k}_{j}", {"opacity": 1}, {"opacity": 0.3}, at_ + 0.2, 0.25, "none", ir=False)
    else:                                           # (app: 3 rows of tiles over 0-2 rows, 2 over 3 - then its rows)
        tr, sx, gap = (3 if n <= 2 else 2), 30 * s, 22 * s
        tz = (pw - 6 - 2 * sx - 2 * gap) / 3        # (a tile: 3 across its screen)
        gt = top + 24 * s
        rt = gt + tr * tz + (tr - 1) * gap + 18 * s
        rav = pw - 96 * s - 6                       # (its rows: ONE size, the largest 30 .. 18 px that wraps each in 2 lines at most
        for i in range(13):                         #  and fits them all under its tiles - as the list finds it)
            px = (30 - i) * s
            ns = [_lines(lk, r, px, rav, lk["text"], 700, 0.03) for r in rows]
            if max(ns or [1]) <= 2 and sum(max(84 * s, m * px * 1.18 + 20 * s) + 1 for m in ns) <= ph - 6 - rt:
                rf = px
                break
        grounds = (a, a2, mix(a, a2, .5), mix(a, st, .3), mix(a2, st, .3), mix(lk["light"], a, .45))
        for i in range(3 * tr):
            r_, c_ = divmod(i, 3)
            g = grounds[i % len(grounds)]
            gl = _GLYPHS[i % len(_GLYPHS)].format(c=_ink_on(g, lk))
            body.append(f'<div class="rdz-tile rdz-at{k}_{i}" style="position:absolute;left:{sx + c_ * (tz + gap):.1f}px;top:'
                        f'{gt + r_ * (tz + gap):.1f}px;width:{tz:.1f}px;height:{tz:.1f}px;border-radius:{tz * .26:.1f}px;background:'
                        f'linear-gradient(160deg,{mix(g, lk["light"], .22)} 0%,{g} 70%);box-shadow:0 {6 * s:.1f}px {14 * s:.1f}px '
                        f'rgba(0,0,0,.35);display:flex;align-items:center;justify-content:center"><svg viewBox="0 0 100 100" '
                        f'width="{tz * .58:.1f}" height="{tz * .58:.1f}">{gl}</svg></div>')
        body.append(f'<div class="rdz-ap{k}" style="position:absolute;left:{sx - 6 * s:.1f}px;top:{gt - 6 * s:.1f}px;width:'
                    f'{tz + 12 * s:.1f}px;height:{tz + 12 * s:.1f}px;border-radius:{tz * .3:.1f}px;border:{3 * s:.1f}px solid {a2};'
                    f'box-shadow:0 0 {14 * s:.0f}px {rgba(a2, .8)}"></div><b class="rdz-ab{k}" style="position:absolute;left:'
                    f'{sx + tz - 14 * s:.1f}px;top:{gt - 10 * s:.1f}px;width:{24 * s:.1f}px;height:{24 * s:.1f}px;border-radius:50%;'
                    f'background:{a2};border:{3 * s:.1f}px solid {pbg}"></b>')
        rws = "".join(f'<div class="row rdz-txt rdz-ar{k}_{i}"><i></i><span>{esc(r)}</span></div>' for i, r in enumerate(rows))
        if rws:
            body.append(f'<div class="rdz-arows" style="position:absolute;left:0;right:0;top:{rt:.1f}px">{rws}</div>')
        inner = "".join(body)
        for i in range(3 * tr):
            D.tw(f".rdz-at{k}_{i}", {"scale": 0.4, "opacity": 0}, {"scale": 1, "opacity": 1}, t + 0.35 + i * 0.05, 0.35,
                 "back.out(1.8)")
        tp = t + 0.65 + 3 * tr * 0.05               # (once its tiles are in: a dot on its first one, its ring pulses twice)
        D.tw(f".rdz-ab{k}", {"scale": 0}, {"scale": 1}, tp, 0.3, "back.out(2.6)")
        D.tw(f".rdz-ap{k}", {"scale": 0.9, "opacity": 0}, {"scale": 1, "opacity": 0.9}, tp - 0.15, 0.15, "none")
        for c_ in range(2):                         # (every later tween on its ring immediateRender:false)
            D.tw(f".rdz-ap{k}", {"scale": 1, "opacity": 0.9}, {"scale": 1.3, "opacity": 0}, tp + c_ * 0.7, 0.6, "power2.out",
                 ir=False)
        for i in range(n):
            D.tw(f".rdz-ar{k}_{i}", {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0}, tp + 0.1 + i * 0.16, 0.35)
    h = (f'<div class="rdz-el rdz-e{k} rdz-phone rdz-look-{e["look"]}"><div class="rdz-phonebox" style="left:{L:.0f}px;'
         f'top:{T:.0f}px;width:{pw:.0f}px;height:{ph:.0f}px;--s:{s:.3f};--tf:{tf:.1f}px;--rf:{rf:.1f}px"><div class="notch"></div>'
         f'<div class="bar rdz-disp"><span>{esc(e["title"] or "")}</span></div>{inner}</div></div>')
    return h, (L + pw / 2, T + ph / 2)


DRAW = {"pin": _pin, "zone": _zone, "road": _road, "street": _street, "building": _building, "figure": _figure, "arrow": _arrow,
        "pipe": _pipe, "label": _label, "gauge": _gauge, "phone": _phone, "chart": _chart, "stat": _stat, "card": _card,
        "keypad": _keypad, "note": _note, "sign": _sign, "door": _door,
        "console": _console}


def element_times(t0, dur, n, times=None):
    """when each element builds: times[k] (one per DRAWN element - plan_times maps hf_build's, on its word - never before t0, never in
    the last 0.4 s) or its own pace (one after the other inside the first ~70 % of the template)"""
    end = t0 + max(0.6, dur - 0.4)
    if isinstance(times, (list, tuple)) and len(times) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in times):
        return [round(min(end, max(t0, float(x))), 3) for x in times]
    first = t0 + min(0.35, dur * 0.1)
    step = 0.0 if n < 2 else min(0.9, max(0.3, (dur * 0.7 - (first - t0)) / (n - 1)))
    return [round(min(end, first + k * step), 3) for k in range(n)]


def _cam_box(D):
    """(2026-11-26, Fix 3a) what the Designer's push frames: every element's box (D.boxes: mark / bound; a label element by where
    its pill went) and every label pill where labels() put it (D.placed) -> (x0, y0, x1, y1) px | None (nothing recorded)"""
    its = getattr(D, "items", None) or []
    bs = [b for k, b in D.boxes.items() if not (k < len(its) and its[k]["kind"] == "label")] + list(getattr(D, "placed", None) or [])
    if not bs:
        return None
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def _cam_area(lk, title=""):
    """(2026-11-26, Fix 3a) where the Designer's push frames its scene: MARGIN px inside the frame, under its title (.rdz-title: 66
    px from the top, its lines of 66 px at 1.05 - a long one wraps to 2 in the browser: measured here, 6 % kept for the browser's
    own measure - its bar 14 + 8 px, then 28 px of air: studio/scenes.py _under_title's rule, copied) -> (x0, y0, x1, y1) px"""
    top = float(MARGIN)
    if title:
        lines = 1 if text_px(lk, title, 66, lk["display"], 900, 0.02, True) <= 0.94 * (W - 96) else 2
        top = max(top, 66 + lines * 66 * 1.05 + 22 + 28)
    return (float(MARGIN), top, float(W - MARGIN), float(H - MARGIN))


def _cam_fit(box, area, reach=OVERSCAN, frac=1.0):
    """(2026-11-26, Fix 3a) how the push ENDS to frame box (x0, y0, x1, y1 px - _cam_box) in area (_cam_area) -> (its end scale, x, y,
    the shift its ground allows (x, y px) | None). .rdz-cam scales from the frame's middle, then moves: a point p ends at W / 2 + x +
    s * (p - W / 2) (y the same with H). The scale: the one the box fits the area at - CAM_REACH's push (1.07) at most, PUSH_MIN at
    least, never so low that its ground stops covering the frame; x / y put the scaled box's middle on the area's middle, each within
    what the ground allows - reach = how far past the frame the ground that moves with the camera reaches (the studio's stage:
    OVERSCAN; footage: its dim, 0) or None (nothing that moves needs covering: the style's own stage); the scale runs 1.0 -> its end
    over the shot and the last drift key starts at frac (0-1 of the shot), so the ground is measured at the lowest scale from there
    on. Inside the area first: a scale at which no shift the ground allows frames the box gives way to the next one PUSH_STEP lower
    (at the lowest: the one that frames it best); then centred as far as the ground allows"""
    hw, hh = W / 2, H / 2
    lo = PUSH_MIN if reach is None else max(PUSH_MIN, hw / (hw + reach), hh / (hh + reach))
    s = max(lo, min(CAM_REACH["push"][0], (area[2] - area[0]) / max(1.0, box[2] - box[0]),
                    (area[3] - area[1]) / max(1.0, box[3] - box[1])))
    s = max(lo, math.floor(s * 1000 + 1e-6) / 1000)
    cx, cy, mx, my = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (area[0] + area[2]) / 2, (area[1] + area[3]) / 2
    best = None
    while True:
        x, y, lim = round(mx - hw - s * (cx - hw), 1), round(my - hh - s * (cy - hh), 1), None
        if reach is not None:                       # (its ground covers the frame at the lowest scale from the last key on)
            low = min(s, 1 + (s - 1) * frac)
            lim = (max(0.0, math.floor(((hw + reach) * low - hw) * 10) / 10),
                   max(0.0, math.floor(((hh + reach) * low - hh) * 10) / 10))
            x, y = max(-lim[0], min(lim[0], x)), max(-lim[1], min(lim[1], y))
        m = min(hw + x + s * (box[0] - hw) - area[0], area[2] - hw - x - s * (box[2] - hw), hh + y + s * (box[1] - hh) - area[1],
                area[3] - hh - y - s * (box[3] - hh))
        if best is None or m > best[0]:
            best = (m, s, x, y, lim)
        if m >= -1e-6 or s <= lo + 1e-9:
            return best[1:]
        s = max(lo, round(s - PUSH_STEP, 3))


def _camera(D, sc, anchors, times, fit=None):
    """the light camera move on .rdz-cam: fromTo tweens with fixed start values, one after the other (never two on one property at
    once) - push: a slow push in + a drift toward each new element; pan: across; tilt: the stage settles from a tilt; still: none.
    (2026-11-26, Fix 3a) fit = (the box of all it drew, the area to frame it in, its ground's reach - diagram_scene's: _cam_box,
    _cam_area): the push then ENDS with all of it inside the area and centred - its scale runs 1.0 -> _cam_fit's end over the whole
    shot, the drift keys before the last stay (kept where the ground covers when the end is under 1.0) and the LAST one moves to
    _cam_fit's x / y and holds; no fit (a test, a direct call): as before, byte for byte"""
    cm, t0, dur = sc["camera"], D.t0, D.dur
    if cm == "still":
        return
    sel = ".rdz-cam"
    if cm == "pan":
        D.tw(sel, {"x": 54, "scale": 1.05}, {"x": -54, "scale": 1.05}, t0, dur, "none")
        return
    if cm == "tilt":                                    # (.rdz-tilt holds the perspective: diagram_scene)
        D.tw(sel, {"rotationX": 16, "y": 46, "scale": 1.0}, {"rotationX": 0, "y": 0, "scale": 1.0}, t0, min(1.6, dur * 0.5), "power2.out")
        rest = dur - min(1.6, dur * 0.5)
        if rest > 0.3:
            D.tw(sel, {"scale": 1.0}, {"scale": 1.04}, t0 + min(1.6, dur * 0.5), rest, "none", ir=False)
        return
    keys = []
    for (ax, ay), tk in zip(anchors, times):
        nx, ny = max(-60, min(60, -(ax - W / 2) * 0.07)), max(-40, min(40, -(ay - H / 2) * 0.07))
        keys.append((tk, nx, ny))
    keys.sort(key=lambda q: q[0])                       # (time order: an item said before the one before it - RI3 S0 review)
    end = CAM_REACH["push"][0]
    if fit is not None:                                 # (2026-11-26, Fix 3a: the push ENDS framed - no element: one key at once)
        keys = keys or [(t0, 0.0, 0.0)]
        at = max(t0, min(float(keys[-1][0]), t0 + dur - 0.05))   # (where the last key starts: tw's own clamp)
        end, xe, ye, lim = _cam_fit(fit[0], fit[1], fit[2] if len(fit) > 2 else OVERSCAN, (at - t0) / dur if dur > 0 else 1.0)
        if lim is not None and end < 1:                 # (an end under 1.0 - more than the area to frame: the keys before the last
            keys = [(tk, max(-lim[0], min(lim[0], nx)), max(-lim[1], min(lim[1], ny))) for tk, nx, ny in keys]   # kept covered too)
        keys[-1] = (keys[-1][0], xe, ye)
    D.tw(sel, {"scale": 1.0}, {"scale": end}, t0, dur, "none")           # push: the whole shot
    px, py, first = 0.0, 0.0, True
    for i, (tk, nx, ny) in enumerate(keys):
        nxt = keys[i + 1][0] if i + 1 < len(keys) else t0 + dur
        d = min(1.1, max(0.0, nxt - tk))
        if d < 0.15:
            if fit is None or i + 1 < len(keys):
                continue
            d = max(0.05, d)                            # (the framed end is never skipped)
        D.tw(sel, {"x": f"{px:.1f}", "y": f"{py:.1f}"}, {"x": f"{nx:.1f}", "y": f"{ny:.1f}"}, tk, d, "power2.inOut", ir=first)
        px, py, first = nx, ny, False


def _origin(e, x, y):
    """a pop entrance scales an element from its own middle (studio/scenes.py; nothing for the Diagram's own scenes: byte for byte)"""
    return f' style="transform-origin:{x:.0f}px {y:.0f}px"' if e.get("_ent") == "pop" else ""


def _appear(D, k, ent, t, bx):
    """an element's own entrance (studio/scenes.py's form): none / draw / count = the Diagram's own tween, byte for byte; rise; pop
    (from its own middle - _origin); wipe (a clip over its own box, left to right - transforms + clip-path only, never a layout
    property: the same frame at every seek)"""
    if ent == "rise":
        D.tw(f".rdz-e{k}", {"opacity": 0, "y": 40}, {"opacity": 1, "y": 0}, t, 0.5, "power3.out")
    elif ent == "pop":
        D.tw(f".rdz-e{k}", {"opacity": 0, "scale": 0.85}, {"opacity": 1, "scale": 1}, t, 0.5, "back.out(1.7)")
    elif ent == "wipe":
        x0 = max(0.0, min(float(W), float(bx[0]) - 60))   # (its glow / shadow reach 26-44 px out: the clip starts 60 px further
        #                                                    left - never a faint strip before the wipe; RI3 SC1 review)
        D.tw(f".rdz-e{k}", {"clipPath": f'"inset(0px {W - x0:.0f}px 0px 0px)"'}, {"clipPath": '"inset(0px 0px 0px 0px)"'}, t, 0.6,
             "power2.inOut")
    else:
        D.tw(f".rdz-e{k}", {"opacity": 0, "y": 30}, {"opacity": 1, "y": 0}, t, 0.45)


def _lite_css(eid):
    """lite (studio/scenes.py: under 12 GB or no NVIDIA): no glow, no shadow - every frame cheap to draw, the same in Fast export.
    (RI3 SC4) the seek QA's lite check found the pill's bar, a pin's ring and a gauge's hub still glowing - the last two INLINE
    shadows, which only an !important rule turns off - and the phone's rows / the street's band had none either"""
    E = f"#{eid}"
    return (f"{E} .rdz-glow{{filter:none}}{E} .rdz-statv,{E} .rdz-title{{text-shadow:none}}"
            f"{E} .rdz-pill,{E} .rdz-cardbox,{E} .rdz-needle,{E} .rdz-phonebox{{box-shadow:none}}"
            f"{E} .rdz-pill i,{E} .rdz-phonebox .row i,{E} .rdz-streetbox .band,{E} [style*='box-shadow']{{box-shadow:none!important}}")


def _settle(D, camera, t_end, settle=1.2):
    """the scenes' camera: ONE move from the shot's start that ends `settle` s after t_end (the last entrance's end), then holds - push
    1.0 -> 1.05, pan 30 -> 0 px, tilt 10 deg + 30 px -> level; still: none (a held frame: Fast export keeps it as it is)"""
    if camera not in ("push", "pan", "tilt"):
        return
    end = min(D.t0 + D.dur - 0.05, t_end + settle)
    d = max(0.3, end - D.t0)
    if camera == "push":
        D.tw(".rdz-cam", {"scale": 1.0}, {"scale": 1.05}, D.t0, d, "power2.out")
    elif camera == "pan":
        D.tw(".rdz-cam", {"x": 30}, {"x": 0}, D.t0, d, "power2.out")
    else:
        D.tw(".rdz-cam", {"rotationX": 10, "y": 30}, {"rotationX": 0, "y": 0}, D.t0, d, "power2.out")


def draw_layer(ctx, t0, dur, els, title="", backdrop="footage", camera="still", dim=0.35, look=None, times=None, extra=None,
               lite=True, settle=1.2, apart=False, map_img=None, map_lit=None, title_fx=None):
    """THE SCENES' DRAWING (studio/scenes.py's interpreter is its only caller): elements already checked and placed - {"kind", "x" /
    "y" (0-1 of the frame), its drawer's fields, "_ent": its entrance} - drawn by the Diagram's drawers (+ extra: kind -> drawer),
    each on its time (one per element, else its own pace), under a camera that SETTLES `settle` s after the last entrance and then
    holds, over the shot's own footage under an rgba dim (backdrop "footage" - never a filter: Fast export bakes or refuses those) or
    the stage / plain ground. No repairs here: the caller refused what it could not draw. lite: no glow, no shadow, a static
    vignette (under 12 GB or no NVIDIA). apart: two elements' boxes over each other (more than 8 px each way) refuse the whole
    layer - a ValueError, nothing drawn (RI3 SC1b). (RI3 SC3) backdrop "map": a place scene's ground - map_img / map_lit (geomap's
    cached picture and its lit countries: _place_map, registered with the frame), the lit countries faded in on the first element's
    time; the drawn map when there is no picture. (RI3 R2f) title_fx(D, at): a hook -> the title's own markup (studio/scenes.py's
    Text FX letters, their preset + marker queued on D.js by the hook) or None; given markup, the title fades in (0.15 s), its
    bar as before; no hook / None: every byte as before. diagram_scene is untouched -> (the clip's eid, the times used)"""
    lk = finish_look(look) if look else ctx_look(ctx)
    eid = ctx.uid("rdz")
    cam = camera if camera in CAMERAS else "still"
    D = _Draw(ctx, eid, lk, float(t0), float(dur), cam)
    draw = dict(DRAW, **(extra or {}))
    tms = element_times(D.t0, D.dur, len(els), times)
    body = []
    for k, (e, tk) in enumerate(zip(els, tms)):
        h, _ = draw[e["kind"]](D, k, e, tk)
        body.append(h)
    if apart:                                       # (RI3 SC1b: a scene's items never over each other - sized to their rooms by
        for i, (ki, a_) in enumerate(D.solid):      #  studio/scenes.py; one that still is: refused here, never drawn)
            for kj, b_ in D.solid[i + 1:]:
                if ki != kj and min(a_[2], b_[2]) - max(a_[0], b_[0]) > 8 and min(a_[3], b_[3]) - max(a_[1], b_[1]) > 8:
                    raise ValueError(f"items {ki + 1} and {kj + 1} would overlap")
    body.append(D.labels())
    bd = backdrop if backdrop in ("footage", "stage", "plain", "map") else "footage"
    if bd == "footage":
        back = (f'<div class="rdz-dim" style="background:rgba(0,0,0,{max(0.0, min(0.7, float(dim))):.2f});left:-90px;top:-90px;'
                f'right:-90px;bottom:-90px"></div>')       # (the stage's overscan: a pan / tilt never shows an undimmed strip)
    elif bd == "map":
        back = _place_map(D, title, els, map_img, map_lit)
    else:
        back = _backdrop(D, {"backdrop": bd}, None, None)
    fx_html = title_fx(D, D.t0 + 0.1) if title and callable(title_fx) else None   # (RI3 R2f: the title in Text FX letters - the
    fx_html = fx_html if isinstance(fx_html, str) and fx_html.strip() else None   #  hook queued their preset; None: as before)
    title_html = (f'<div class="rdz-title rdz-ti">{fx_html or esc(title)}<b class="rdz-tb"></b></div>' if title else "")
    persp = ";perspective:1600px" if cam == "tilt" else ""
    inner = (f'<style>{_css(eid, lk)}{_lite_css(eid) if lite else ""}</style><div class="rdz-tilt" style="position:absolute;inset:0'
             f'{persp}"><div class="rdz-cam">{back}{"".join(body)}</div></div>' + ('<div class="rdz-vig"></div>' if bd != "footage" else "")
             + title_html)
    ctx.clip(inner, D.t0, D.dur, TRACK, eid=eid)
    D.tw(".rdz-cam", {"opacity": 0}, {"opacity": 1}, D.t0, 0.3 if bd != "footage" else 0.4, "power1.out")
    if title:
        if fx_html:                                      # (RI3 R2f: the letters come in by their preset - only a 0.15 s veil)
            D.tw(".rdz-ti", {"opacity": 0}, {"opacity": 1}, D.t0 + 0.1, 0.15, "none")
        else:
            D.tw(".rdz-ti", {"opacity": 0, "y": -18}, {"opacity": 1, "y": 0}, D.t0 + 0.1, 0.45)
        D.tw(".rdz-tb", {"scaleX": 0}, {"scaleX": 1}, D.t0 + 0.25, 0.5, "expo.out")
    if bd == "map" and map_img and map_lit:              # (RI3 SC3 units 4+5 review: the lit countries on the scene's FIRST word - a
        D.tw(".rdz-plit", {"opacity": 0}, {"opacity": 1}, min(tms) if tms else D.t0, 0.6, "power1.out")   # pin said first too)
    _settle(D, cam, (max(tms) if tms else D.t0) + 1.0, settle)
    if bd == "footage" and D.dur > 1.0:                 # (draw_layer's own fade - diagram_scene's stays as it was)
        D.tw("", {"opacity": 1}, {"opacity": 0}, D.t0 + D.dur - FOOT_FADE, FOOT_FADE, "power2.in")
    ctx.js.append("".join(D.js).replace(f'"#{eid} "', f'"#{eid}"'))
    try:
        from studio import gtakit as GK
        GK.frame(ctx, "overlay" if bd == "footage" else "card")
    except Exception:                                           # noqa: BLE001 - (the game tag layer then reads its table)
        pass
    return eid, tms


def _place_map(D, title, els, map_img, map_lit):
    """(RI3 SC3) a place scene's ground: the studio's own map picture (geomap's cache, copied next to the page by ctx.media - which
    takes only a picture inside the tool), its lit countries over it (hidden: draw_layer fades them in), no CSS filter (geomap
    already darkened it; Fast export bakes or refuses filters). Both pictures sit on the FRAME's pixels - the stage starts 90 px
    outside it (its overscan), so they are placed 90 px in: the pins and names are drawn on the same 1920 x 1080 projection (units
    4+5 review: they sat 90 px off their places). No picture (a layout check, never a render): the drawn map, labelled with the
    scene's own names"""
    if map_img:
        base = esc(D.ctx.media(map_img))
        at = f"position:absolute;left:{OVERSCAN}px;top:{OVERSCAN}px;width:{W}px;height:{H}px"   # (exactly the frame: a place scene's
        #                                                camera is always still - check_form - so no pan shows the stage around it)
        lit = f'<img class="rdz-plit" src="{esc(D.ctx.media(map_lit))}" alt="" style="{at};opacity:0"/>' if map_lit else ""
        return f'<div class="rdz-stage"><img class="rdz-pmap" src="{base}" alt="" style="{at}"/>{lit}</div>'
    sc = {"title": title or "", "items": [{"label": e.get("label") or e.get("text") or ""} for e in els]}
    return f'<div class="rdz-stage">{_drawn_map(D.lk, sc)}<div class="rdz-grid"></div></div>'


def diagram_scene(ctx, t0, dur, items, title="", backdrop="stage", camera="push", times=None, look=None, map_img=None,
                  credit=None, own_stage=False, game_map=None):
    """THE DIAGRAM DESIGNER: a scene the planner wrote for its sentence, drawn in the style's colours + fonts - items = 2-8 elements
    (pin / zone / road / street / building / figure / arrow / pipe / label / gauge / phone / chart / stat / card, x / y = 0-1 of the
    frame, each on its "at_word"), title, backdrop (stage / map / grid / footage / plain), camera (push / pan / tilt / still). Each
    element builds in on its word under a light camera move; one it does not know becomes a label (studio/diagram.py: the scene's
    schema)."""
    try:
        sc = scene(items, title, backdrop, camera)
    except (TypeError, OverflowError, KeyError, AttributeError, IndexError) as e:   # (hf_build rolls a ValueError back: one bad
        raise ValueError(f"the scene could not be read ({type(e).__name__}: {str(e)[:80]})") from e   # scene, never a part)
    for n_ in sc["notes"]:
        print(f"[diagram] {n_}")
    lk = finish_look(look) if look else ctx_look(ctx)
    eid = ctx.uid("rdz")
    D = _Draw(ctx, eid, lk, float(t0), float(dur), sc["camera"], designer=True)   # (2026-11-26: its arrows join its elements)
    its = D.items = sc["items"]
    D.plan = sc["index"]
    mine = plan_times(times, sc)                    # (2026-11-16 review: each drawn element on ITS plan item's word)
    times_ = element_times(D.t0, D.dur, len(its), mine)
    told(ctx, sc, times_ if mine is not None else None)
    body, anchors = [""] * len(its), [None] * len(its)   # (2026-11-26) every element first, then the arrows that join them -
    for k in sorted(range(len(its)), key=lambda k_: its[k_]["kind"] in LINKS):   # their ends need the boxes; each in its own
        body[k], anchors[k] = DRAW[its[k]["kind"]](D, k, its[k], times_[k])      # place on the page: the plan's z-order kept
    gone = [k for k, a in enumerate(anchors) if a is None]
    if gone:                                        # (an arrow whose elements stand too close: left out, said - hf_build is told)
        keep = [k for k in range(len(its)) if k not in gone]
        told(ctx, dict(sc, index=[sc["index"][k] for k in keep]), [times_[k] for k in keep] if mine is not None else None)
    body.append(D.labels())                         # (every label pill on one top layer, off the elements: 2026-11-16 review)
    # (2026-11-26) the style's OWN stage is drawn under the scene first (its wrapper: studio/reapdesign.py stage_under) - a clear
    # stage over it then: its rule after _css (which stays as draw_layer has it), no grid, no vignette
    own = bool(own_stage) and sc["backdrop"] in ("stage", "plain")
    sheet = _css(eid, lk) + (f"#{eid} .rdz-own{{background:none}}" if own else "")
    back = _backdrop(D, sc, map_img, credit, own, game_map)   # (game_map: the studio's painted map its wrapper passes - Fix 6)
    title_html = (f'<div class="rdz-title rdz-ti">{esc(sc["title"])}<b class="rdz-tb"></b></div>' if sc["title"] else "")
    persp = ";perspective:1600px" if sc["camera"] == "tilt" else ""
    inner = (f'<style>{sheet}</style><div class="rdz-tilt" style="position:absolute;inset:0{persp}"><div class="rdz-cam">{back}'
             f'{"".join(body)}</div></div>' + (f'<div class="rdz-vig"></div>' if sc["backdrop"] != "footage" and not own else "")
             + title_html)
    ctx.clip(inner, D.t0, D.dur, TRACK, eid=eid)
    D.tw(".rdz-cam", {"opacity": 0}, {"opacity": 1}, D.t0, 0.3 if sc["backdrop"] != "footage" else 0.4, "power1.out")
    if sc["title"]:
        D.tw(".rdz-ti", {"opacity": 0, "y": -18}, {"opacity": 1, "y": 0}, D.t0 + 0.1, 0.45)
        D.tw(".rdz-tb", {"scaleX": 0}, {"scaleX": 1}, D.t0 + 0.25, 0.5, "expo.out")
    # (2026-11-26, Fix 3a) what moves with the camera and must keep covering the frame: the studio's stage (OVERSCAN px past it), the
    # footage's dim (none past it); the style's own stage - drawn under the diagram on a track that never moves, its .rdz-stage
    # rdz-own and clear - needs nothing
    reach = None if re.search(r'class="[^"]*\brdz-own\b', back) else (0 if sc["backdrop"] == "footage" else OVERSCAN)
    cbox = _cam_box(D)
    _camera(D, sc, [a for a in anchors if a], [tk for a, tk in zip(anchors, times_) if a],   # (an arrow left out: no drift to it)
            fit=(cbox, _cam_area(lk, sc["title"]), reach) if cbox and sc["camera"] == "push" else None)   # (it ENDS framed, centred)
    if sc["backdrop"] == "footage" and D.dur > 1.0:
        D.tw("", {"opacity": 1}, {"opacity": 0}, D.t0 + D.dur - 0.3, 0.3, "power2.in")
    ctx._built_at = round(min(D.t0 + D.dur - 0.05, D.built), 3)    # (2026-11-26, fix 7) when its last element is in, in reel
    #   time (_Draw.built: never the camera, the clip's fade or a loop): app.reaper's compare takes the style's "ours" frame no
    #   earlier. draw_layer - Rona Studio scenes' drawing - sets nothing
    ctx.js.append("".join(D.js).replace(f'"#{eid} "', f'"#{eid}"'))
    if credit and sc["backdrop"] == "map" and map_img and os.path.isfile(str(map_img)):
        try:
            from studio import reapslots as SL
            SL.chip(ctx, D.t0, D.dur, credit, "bl", lk["dark"], lk["light"])
        except Exception as e:                                  # noqa: BLE001 - the chip is never worth a failed card
            print(f"[diagram] the map's credit chip was left out ({type(e).__name__})")
    try:
        from studio import gtakit as GK
        GK.frame(ctx, "overlay" if sc["backdrop"] == "footage" else "card")
    except Exception:                                           # noqa: BLE001 - (the game tag layer then reads its table)
        pass
    return eid


diagram_scene.line_times = True          # hf_build fills `times` from its items' words (studio/tplsync.py line_times)


# ================================================================================================ the planners' text
EXAMPLES = [
    {"say": "The airport is 40 minutes from the old town, and the bank sits downtown.", "title": "THE ROUTE", "backdrop": "map",
     "items": [{"kind": "pin", "x": 0.26, "y": 0.64, "label": "AIRPORT", "at_word": "airport"},
               {"kind": "pin", "x": 0.66, "y": 0.4, "label": "OLD TOWN", "at_word": "old"},
               {"kind": "road", "points": [[0.26, 0.64], [0.46, 0.56], [0.66, 0.4]], "label": "40 MIN", "at_word": "minutes"},
               {"kind": "zone", "x": 0.8, "y": 0.68, "r": 0.1, "label": "DOWNTOWN", "at_word": "downtown"}]},
    {"say": "Demand sits at 80 percent: the tickets sold out in 45 seconds.", "title": "SOLD OUT",
     "items": [{"kind": "gauge", "x": 0.32, "y": 0.6, "value": 80, "text": "80%", "label": "DEMAND", "at_word": "demand"},
               {"kind": "stat", "x": 0.7, "y": 0.52, "value": 45, "suffix": " SEC", "label": "TO SELL OUT", "at_word": "seconds"}]},
    {"say": "Her phone gets the tip: the bank moves its cash tonight.",
     "items": [{"kind": "phone", "x": 0.26, "y": 0.52, "title": "MESSAGES", "rows": ["NEW TIP", "BANK VAN", "TONIGHT"], "at_word": "phone"},
               {"kind": "building", "x": 0.72, "y": 0.8, "w": 0.12, "floors": 10, "label": "BANK", "at_word": "bank"},
               {"kind": "arrow", "from": "MESSAGES", "to": "BANK", "label": "CASH", "bend": -0.4, "at_word": "cash"}]},
    {"say": "Fans lined up: the first game sold for 60 dollars, the new one for 70.", "title": "LAUNCH PRICE",
     "items": [{"kind": "figure", "x": 0.17, "y": 0.86, "count": 4, "pose": "walk", "label": "FANS", "at_word": "fans"},
               {"kind": "chart", "x": 0.6, "y": 0.52, "w": 0.4, "h": 0.42, "type": "bar", "values": [60, 70], "labels": ["FIRST", "NEW"],
                "at_word": "sold"}]},
]


def _double(text):
    return text.replace("{", "{{").replace("}", "}}")


def example_json(ex, w):
    """one example as the planner writes it: {"type": w, ...} on one line (no "say")"""
    d = {"type": w, **{k: v for k, v in ex.items() if k != "say"}}
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False)


def planner_line(w, n_examples=3):
    """the style's planner lines for its diagram template w (braces doubled: a planner prompt's str.format() gives the JSON back)"""
    head = (f"- {w} - the Diagram Designer: a NEW picture-explainer for ONE sentence, drawn in this style's own colours + fonts, where "
            f"the narrator explains WHERE or HOW (places, a route, a building, people, a level, an app screen, a trend) - "
            f'{{"type":"{w}","title":"<0-5 words>","items":[<2-7 elements>]}}.\n'
            f"  Each element builds in on its \"at_word\" (one word of THAT shot's sentence, in the order they are said); x / y = 0-1 of "
            f"the frame (0,0 = top left), keep them apart; 1-4 words per text; every number (a stat, a gauge, a chart, one in a label) "
            f"only as the narrator says it in THAT shot - one not said there leaves the whole scene out.\n"
            f"  Elements: pin {{x,y,label}} - zone {{x,y,r,label}} an area (r 0.05-0.4) - road {{points:[[x,y],...],label,arrow}} a "
            f"route drawn on - street {{from:[x,y],to:[x,y],label}} - building {{x,y,w,floors,label}} (x,y = its base) - figure "
            f"{{x,y,count,pose:stand|walk|point,label}} people (x,y = their feet) - arrow {{from:[x,y] or \"<an element's "
            f"label>\",to:[x,y] or \"<an element's label>\",label,bend}} (an end that names an element - its label, title or text - "
            f"joins it edge to edge: name both ends when it joins two elements) - pipe {{from,to,label}} a dotted pipe whose dots "
            f"flow from \"from\" to \"to\" (cash, data, people on the move; its ends as an arrow's) - label "
            f"{{x,y,text}} - gauge {{x,y,value 0-100,text,label}} - phone {{x,y,title,rows:[...],look:list|chat|app}} "
            f"(its rows as a list, message bubbles or an app's tiles) - chart {{x,y,w,h,type:bar|line,"
            f"values:[...],labels:[...]}} - stat {{x,y,value,prefix,suffix,label}} a counting number - card {{x,y,title,lines:[...]}} - "
            f"keypad {{x,y,code,label}} a code typed key by key (its display fills with dots, never the digits) - note "
            f"{{x,y,lines:[...],label}} a sticky note in its own words (1-4 short lines) - sign "
            f"{{x,y,text,label}} a warning sign - door {{x,y,h,label,open}} a door that swings open (open:false keeps it shut) "
            f"- console {{x,y,w,label}} a game console and its controller.\n"
            f"  Optional: \"backdrop\": stage | map (the member's map file, else a drawn map) | grid | footage (over the shot's own "
            f"picture) | plain; \"camera\": push | pan | tilt | still.\n")
    exs = "".join(f"  e.g. ({ex['say']}) {example_json(ex, w)}\n" for ex in EXAMPLES[:max(1, n_examples)])
    return _double(head) + _double(exs)


def schema_text():
    """the scene schema + every example, as `python -m studio.reapdesign schema` prints it"""
    doc = __doc__ or ""
    a, b = doc.find("A SCENE"), doc.find("Examples (EXAMPLES")
    out = doc[a:b].rstrip() + "\n\nExamples:\n"
    for ex in EXAMPLES:
        out += f"  \"{ex['say']}\"\n    {example_json(ex, '<id>_diagram')}\n"
    return out
