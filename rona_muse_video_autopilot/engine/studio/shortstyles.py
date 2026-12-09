# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Caption presets and graphic devices for the SHORTS engine (studio/shorts.py). 9:16 canvas, 1080 x 1920 px.

Caption presets (shorts.json "caption"): fact · karaoke · word · meaning · bounce · curio, or any Podcast Reaper clip style id
(studio/clipstyles.py or a member's reaped CLIP style) - those keep their own look through clipper.captions. Override any preset key
with shorts.json "caption_opts": {"y": 1100, "size": 90, "words": 2, "upper": true, "italic": true, "stroke": 10}.
  curio  (Zver curiosity explainers) one Title Case word, Lilita One, yellow vertical gradient ("fill": ["#FFF35A", "#FFC21A"]), 5 px outline,
         hard drop shadow ("shadow": "0 6px 0 #000, 0 8px 14px rgba(0,0,0,.45)"), y 1200, pop 1.12 -> 1 in 0.08 s ("pop_from" / "pop_dur"),
         "numgroup": numbers + their unit stay one caption. Any preset may set "fill" (a colour or a [top, bottom] gradient) and "shadow"
         (drawn as drop-shadows, so they stay under a gradient fill).

Devices (shorts.json "devices"): every device has "t" (seconds) or "at" (a spoken word: "hole", "hole#2" = 2nd time it is said,
"hole+0.2" = 0.2 s after it starts) and "dur". Positions are output pixels (x 0-1080, y 0-1920) - read them off a sheet frame.
  arrow   x y = the TIP, angle = the way it points (0 right, 90 down, 180 left, 270 up), size, color - pops in small->big, bobs
  ring    x y r, dash, color, path [[t, x, y], ...] (tracks a moving subject) - pops in; "style": "timer" = a white ring that fills
          red clockwise over dur (+ a click)   {"type": "ring", "at": "clock", "dur": 3, "x": 540, "y": 900, "r": 90, "style": "timer"}
  label   text, pos top|center|bottom (or y), anim flash|type|wipe - black box, white heavy caps; fades out (a left-to-right wipe-out
          once read "0 % GRAVITY" for a frame of "90 % GRAVITY")
  glow    x y r color - soft light on the spot (where the ball lands)
  emoji   char x y size - pops with a wobble (Twemoji image, cached in library/emoji)
  flash   white frame (0.25 s) · colorwash color (tint in / out = chapter change) · punch scale (harder zoom on the impact word)
  card    text "SMALL|BIG|SMALL|BIG" style title|stat|name (captions hide while it shows)
  number  from to unit (count, old value red -> new value green when it goes the "good" way: good = "down" | "up")
  split   top / bottom = shot dicts like "shots" (two clips stacked for dur)
  spotlight  x y r feather opacity, path [[t, x, y], ...] - darkens everything but a feathered circle on the subject (inverted mask)
  text    top "BIG LINE" sub "smaller line" pos top|bottom (or y), typewriter true|false (default true), red ["word"] or *word* markup - the
          TEXT-COMMENTARY lines of the bars layout: big bold yellow line + smaller white line, key words red; holds until the next
          text on the same pos (or dur / "until")
  reveal  punch (1.1) - the reveal beat: a mild punch-in + a ding
  freeze / blurbox are handled by studio/shorts.py (they change the footage): see its docstring.
  emoji also takes "in": "slam" (slams in from the frame centre at 5x to x / y in 0.25 s + impact, the silent-shorts reaction emoji) and
          "path" [[t, x, y], ...] (follows a head); text / label take "anim": "<textfx preset>" (studio/textfx.py, when it exists) and text
          takes "style": tag | caption | typing | quote (= vtext below, "text" = the words).

Football / silent-visual / curio devices (studio/shortdevices.py; research/football_shorts/LESSONS.md 7, research/visual_shorts/LESSONS.md 4,
research/commentary_formats/zver.md 5b). Keys ending in _t are seconds AFTER the device starts, keys ending in _at are absolute (or a word).
Defaults sit inside the picture: the 3:4 picture in "layout": "frame34", the clip box in bars / window, else the full frame. Every motion
is on the GSAP timeline (frame-seek exact). The examples are shorts.json "devices" entries.
  rankcard  full-screen near-black card, thin "#4" numeral, kicker + the item; hard cut in / out, boom + whoosh, captions hidden.
            {"type": "rankcard", "at": "Number", "n": 4, "kicker": "NUMBER", "item": "Kylian Mbappe", "of": 4, "dur": 0.8}
            held-back #1: {"type": "rankcard", "at": "Number#4", "n": 1, "withheld": true, "item": "The slow fall", "reveal_t": 1.0, "dur": 1.6}
            (glow + slow push + a riser into it; the item blurred under GUESS WHO? until reveal_t / reveal_at - leave both out for "write
            his name in the comments")
  replay    ONE source moment replayed in N passes (R2), each with its own speed (slow passes frame-interpolated: "smooth": "mci" |
            "blend" | "none"), zoom + focus (the point that lands in the centre of the picture; sharp re-framing, not an upscale), hold (freeze the last frame, greyed) and NEW "marks" (any
            device), a 0.35 s rewind (reverse blur + "<<") between passes. Overlays the footage; voice + captions run on. Inside a pass
            every time ("t", "until", path / points / keys times) is a SOURCE second; positions are output pixels of the un-zoomed framing
            (read them off `studio.shorts frame`; `shortdevices track` gives "spath" in source seconds). Pass "until": "<word>" = the pass
            (+ its hold) ends on that word (its speed follows). fit x y pre grade scale like a shot. Cached in projects/<slug>/.cache/replay.
            {"type": "replay", "at": "Watch", "src": "pool/kick.mp4", "in": 12.0, "len": 2.5, "rewind": true, "passes": [
              {"speed": 1.0},
              {"speed": 0.5, "zoom": 1.6, "focus": [400, 900], "marks": [{"type": "arrow", "t": 12.4, "x": 380, "y": 860, "angle": 90, "size": 0.5}]},
              {"until": "The ball", "zoom": 1.9, "focus": [610, 860], "marks": [{"type": "tag", "text": "KEEPER", "spath": [[12.0, 610, 860], ...]}]},
              {"speed": 0.35, "hold": 1.0, "marks": [{"type": "trajectory", "points": [[12.6, 300, 1100], [13.2, 520, 820], [13.7, 700, 760]]},
                                                     {"type": "tint", "t": 13.7, "color": "red"}]}]}
  trajectory  dashed ball / run path that draws itself (arrowhead riding the tip, black 30 % shadow, swoosh): "from" "via" "to" (quadratic)
            or "points" [[x, y], ...] (smooth curve, drawn over draw x dur) or [[t, x, y], ...] (the tip reaches each point at its time =
            synced with the ball). color width dash [22, 14] (false = solid) head ball (a dot riding the tip) glow
            {"type": "trajectory", "at": "curls", "dur": 1.6, "from": [300, 1200], "via": [520, 700], "to": [760, 820], "color": "#FFFFFF"}
  tag       player name tag (1 word) above a ring that FOLLOWS him: path [[t, x, y], ...] = his centre (from `shortdevices track`), style
            glow | box | plain, color, r (ring radius), ring_style circle | floor | none, dash, pointer down | none, face (a round photo),
            size, gap; blurs in from 1.3x in 0.2 s; ends with its shot unless "cross": true
            {"type": "tag", "t": 0.1, "dur": 4.5, "text": "RUIZ", "color": "#2BFF5A", "r": 50, "path": [[0.0, 480, 900], [0.1, 486, 901], ...]}
  vtext     the silent-shorts text styles ("text", "|" = new line, *word* = key colour; also "anim": "<textfx preset>"):
            "style": "tag"     ONE coloured glowing word (a name, "2024"), blur-in 0.2 s, may follow a "path", held 2-8 s
            "style": "caption" 2-5 words on a black strip (60-90 % wide), italic heavy caps, typed in ~0.5 s, held 1.5-3 s, y = 80 % of the
                               picture; "stars": true adds decorative asterisks (*CLAIM*)
            "style": "typing"  letters typed at "cps" 20-40 (default 30), big white caps + black stroke, *claim* in green, centre-upper
            "style": "quote"   yellow glow caps in curly quotes + an optional small "label" ("FANS:") - the viewer's voice, never words
                               invented for a real person
            {"type": "vtext", "t": 0, "dur": 2.2, "style": "typing", "text": "MESSI > RONALDO *JUMP*"}
            {"type": "vtext", "t": 3.1, "dur": 2.0, "style": "caption", "text": "PLAYER MAKES *MISTAKE*", "stars": true}
  tint      colour flash on the picture: "color": "red" (0.3 s, mistake / fail, low hit) | "green" (0.5 s, goal / success / chosen, ding)
            | "white" | "purple" | "blue" | "gold" | "#hex"; "strength"   {"type": "tint", "at": "misses", "color": "red"}
  meter     a measured number riding the subject, stepping every "step" 0.25 s (a reading, not a smooth roll); kind "height" (a line
            from the ground "base" [x, y] to the tracked top, the value on its top) | "speed" (red SPEED pill + yellow km/h riding the
            ball) | "stat"; values from "keys" [[t, v], ...] or "per_px" (value per pixel above base) or "value"; unit dec color, hud
            (a "HEIGHT METER" pill top-left), final (yellow pop + ding on the last key)
            {"type": "meter", "t": 3.2, "dur": 2.6, "kind": "height", "base": [560, 1500], "path": [[3.2, 560, 900], ...],
             "keys": [[3.2, 1.8], [3.9, 2.94], [4.6, 2.56]], "unit": "M", "dec": 2, "hud": "height meter"}
  choice    2-4 framed option cards + a typed question, the viewer picks; at the pick the chosen card fills green 0.25 s and blinks
            twice (ding), the others dim. options [{"label", "img" | "src" + "in" | "emoji" | "crest" | "flag", "color"}], frame (border
            colour), y h (board), timer (s, a draining bar), pick (index | label | "a" / "b") + pick_t / pick_at, hide_caps
            {"type": "choice", "t": 6.1, "dur": 3.6, "question": "WALL *OR* KEEPER?", "pick": "b", "pick_t": 2.3,
             "options": [{"label": "The wall", "emoji": "\U0001F9F1"}, {"label": "The keeper", "img": "pool/keeper.jpg"}]}
  versus    X vs Y split (top = a, bottom = b; video / photo / emoji), names + live numbers ("keys" so the lead can change hands, or
            "value" counted up), neon divider + VS badge; the verdict flips the badge to an arrow at the winner (green + WINNER pill),
            the loser greys. Full-screen: captions hide.
            {"type": "versus", "at": "Who", "dur": 4, "stat": "jump", "unit": "M", "dec": 2, "verdict": "b", "verdict_t": 2.8,
             "a": {"name": "Ronaldo", "src": "pool/a.mp4", "in": 3.0, "value": 2.56}, "b": {"name": "Messi", "img": "pool/b.jpg", "value": 2.61}}
  pill      chapter pill (red, white caps) top centre, slides down 12 px + fades in, HOLDS until the next pill (or until / dur) and
            crossfades into it; color fg size icon (an emoji)   {"type": "pill", "at": "group", "text": "GROUP STAGE"}
  badge     persistent sticker for the whole short (or from / until): "flag": "be" (round, flagcdn cache) | "emoji" | "crest" (our
            drawn crest: {"colors": [c1, c2], "letter": "B", "pattern": "half|stripes|band|diag|plain", "shape": "shield|round|badge"})
            | "img"; pos bottom | top | tl | tr | bl | br, size 130 - never a real club logo   {"type": "badge", "flag": "be"}
  table     our own drawn standings card (dark navy glass, rows stagger in 80 ms, highlighted rows in the accent); rows
            [{"team", "flag" | "crest" | "emoji", "vals": [...]}] or ["Belgium", 3, "+7", 9]; cols (default P GD PTS), title, highlight,
            accent; data typed from a checkable source; captions hide
            {"type": "table", "at": "group", "dur": 3, "title": "Group G", "highlight": ["Belgium"],
             "rows": [{"team": "Belgium", "flag": "be", "vals": [3, "+7", 9]}, {"team": "England", "flag": "gb-eng", "vals": [3, "+5", 6]}]}
  scribble  hand-drawn ellipse around the detail (jittered loops that overshoot, drawn on in "draw" 0.3 s, 30 % shadow, optional
            "blink": true | {"on": 0.27, "off": 0.2}); x y rx ry rot color width passes overshoot seed; ends on the next cut at the latest
            {"type": "scribble", "at": "drop", "dur": 1.2, "x": 520, "y": 1180, "rx": 130, "ry": 95, "rot": -8, "color": "#E8141B"}
  harrow    hand-drawn curved arrow: tapered shaft drawn on in "draw" s (0 = pop in) + an open two-stroke head; tip at x y, "angle" = the
            way it points, "len", "bend" (curvature, sign = side), color width, "bob" px along its axis
            {"type": "harrow", "at": "this", "dur": 1.3, "x": 610, "y": 960, "angle": 120, "len": 170, "bend": 0.35, "color": "#E8141B"}
  hlabel    handwritten label (Caveat; "font": "marker" | "kalam"), lowercase as written, dark shadow, pops 0.8 -> 1 in 0.12 s, optional
            hand arrow "arrow": {"to": [x, y], "bend": 0.4}   {"type": "hlabel", "at": "new", "dur": 3.5, "text": "new road", "x": 760, "y": 520}
  drawline  a route drawn on over a map / diagram through "points" [[x, y], ...] (smooth; "smooth": false = straight), color width
            draw dash opacity   {"type": "drawline", "at": "road", "dur": 4, "points": [[300, 900], [420, 600]], "color": "#9B3FD1"}
  band      translucent colour band wiping in along from -> to (width, color, opacity, wipe) + an optional handwritten "text"
            {"type": "band", "at": "lost", "dur": 2.5, "from": [480, 0], "to": [700, 1920], "width": 260, "color": "#8E2BB5", "text": "new road!"}
  sticker   an image cut-out (PNG / SVG; make one with `python -m studio.cutout`) with a round white outline, "anim": "unfold" (scaleY
            0.05 -> 1, back.out) | "pop"; put it in the blurred margin above / below the box, never over the subject
            {"type": "sticker", "at": "pyramids", "dur": 1.8, "src": "stickers/pyramids.png", "x": 540, "y": 300, "w": 300}
  flash_open  micro-shots before the hero shot ("frames" [{"src", "in", "fit"}], "each" 0.07-0.17 s) then a white flash INTO the first
            shot (no frames = just the flash); silent    {"type": "flash_open", "t": 0, "frames": [{"src": "src/c1.mp4", "in": 12.3}], "each": 0.12}
  strobe    impact flicker on the shot under it: grayscale ("mode": "bw") or "invert" on / off every "every" 2 frames; MAX ONE per
            short (photosensitivity)   {"type": "strobe", "t": 4.9, "dur": 0.6, "mode": "bw", "every": 2}
  tally     HUD rows (round face = an image or an emoji + a count in a cyan pill); a tick [t, item, n] sets the count, bumps the pill
            1.2x + white flash   {"type": "tally", "t": 0.2, "dur": 6, "items": [{"face": "pool/a.png", "n": 39}, {"face": "pool/b.png",
            "n": 39}], "ticks": [[4.4, 1, 40]], "x": 40, "y": 160}
  say       a speech tag over a player ("PASS ME", "WAIT FOR IT"): rounded box + quotes + emoji icon, tail at x / y, pops 0.15 s, follows
            "path"; style yellow | green | black - the viewer's voice, never words invented for a real person
            {"type": "say", "t": 0.3, "dur": 2.4, "text": "pass me", "icon": "\u26BD", "style": "green", "path": [[0.3, 480, 860], ...]}
  grid      the "A vs B vs C" recap ending: 2-3 panels stacked ("src" + "in" / "img" / "emoji"), labels, a verdict emoji per cell
            slamming in, neon dividers; captions hide   {"type": "grid", "t": 9.4, "dur": 3, "cells": [{"src": "pool/a.mp4", "in": 2,
            "label": "Ruiz"}, {"img": "pool/b.jpg", "label": "Kane"}], "emoji": ["\U0001F60E", "\U0001F480"]}
  silhouette  line-up: N black person silhouettes in a row; each slot flips (0.3 s) to the player's cut-out on the word that names
            him (+ name)   {"type": "silhouette", "at": "line-up", "dur": 4, "slots": 4, "y": 1250, "fill": [{"slot": 1,
            "img": "cut/messi.png", "at": "Messi", "name": "Messi"}]}
GTA UI devices (studio/gtaui/<what>.py SHORTS, registered by studio/shortdevices.py; 2026-11-22, ported from the MIT library
echris6/gta-components - THIRD_PARTY_NOTICES.md; every key in each device's own docstring) - for GTA / game Shorts ONLY: objective,
result and tier are drawn game UI and carry RECREATION · NOT REAL GAMEPLAY by themselves (never removable), reply is their comment
card; a Short about anything else (a ranking of players, cars, films ...) uses the devices above (rankcard, table, tally ...), never
tier. Every word is a key in the video's language (nothing invented, numbers only as said), "accent" = shorts.json "accent", else the
GTA UI pink; inside the Shorts safe zone (x 72-936; bars / window: inside the picture).
  objective  the game's mission objective panel - text with its [keyword] in the accent, label, distance counting down to ARRIVED
            on "arrive", targets + targets_label; kind "title" = a mission-title lockup (title) handing off to it; dur / until
            (default 4.5 s)   {"type": "objective", "at": "Go", "text": "Go to the [Vice City Marina]", "label": "Leonida",
            "distance": "1.4 mi", "arrive": "there"}
  result    MISSION PASSED / FAILED, WASTED / BUSTED: kind passed | failed | wasted | busted slams ON "at" and lasts to the cut of
            the shot under it; payout + payout_at, reason, stars, slow + smooth "mci" | "blend" (wasted / busted's slow pass);
            failed / wasted / busted never in the first 7 s   {"type": "result", "at": "done", "kind": "passed", "payout":
            "$25,000", "payout_at": "25,000"}   {"type": "result", "at": "wasted", "kind": "wasted"}
  tier      a tier list board, each item dropping into its row ON its word, to the end of the Short by default; items [[tier,
            item], ...], tiers, title, label, cta (the board's footer = the Short's ONE story-tied CTA); captions hide
            {"type": "tier", "at": "Here's", "title": "Every main GTA, ranked", "items": [["C", "GTA 2"], ["B", "GTA III"],
            ["A", "Vice City"], ["S", "GTA IV"]], "cta": "Where does yours go?"}
  reply     HAND PLANS ONLY: one REAL comment the member gives from their own channel (handle + text, word for word), big over
            the dimmed picture, docking at the top ON the answer's first word; kind sticker | card; dur / until (default 6 s)
            {"type": "reply", "t": 0, "handle": "@<their handle>", "text": "<their comment, word for word>", "answer": "<word>"}
Football sounds (library/sfx family "football", CC0): pick_sfx kinds goal (crowd goal roar) · net · miss (crowd ooh) · foul (whistle
double) · fulltime (whistle triple) · whistle · kick · pass · post · crowd · applause; LAYERED kinds (SFX_LAYERS, layered(D, t, kind)):
"goal" = kick -> net (+0.25 s) -> roar (+0.4 s), "miss", "woodwork"; tint takes "sfx": "goal" | "miss" | "foul" | <kind>.
Helpers: `python -m studio.shortdevices track ...` (a subject path for tag / ring / spotlight / meter / emoji / say), `... beats <slug>`
(music beats + cuts snapped within +-0.12 s; shot "beats": n, times "beat:N"), `... snap <slug> t1,t2` (real frames of the built page
before a render), `... demo` (the device test shorts, projects/sd_up_*).
Quiet SFX come from library/sfx/INDEX.json categories through pick_sfx(kind, seed, avoid) (pop = soft click / bubble pop, click on
rings, whoosh, ding, shutter, riser, typing ...), never the same file twice in a row, never loud in the first second.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random, re, subprocess, tempfile, time
from studio.clipper import esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
RED = "#FF2D2D"

# ================================================================ caption presets
CAPTIONS = {
    # Toshu / Mindlab: heavy geometric sans, 1-3 words, centred on the subject, one highlight colour per sentence, tiny pop
    "fact": {"face": ("SCFact", "Montserrat-ExtraBold.ttf", "800"), "size": 88, "y": 1010, "words": 3, "chars": 16, "upper": False,
             "italic": False, "stroke": 13, "anim": "pop", "rule": "sentence",
             "palette": ["#FFE14A", "#3BFF6A", "#FF4D6A", "#4FD8FF", "#FF9A1F"]},
    # Manu Gowda: bold italic serif, Title Case, active word green, low in the frame
    "karaoke": {"face": ("SCKara", "PlayfairDisplay-Italic-VF.ttf", "400 900"), "weight": 900, "size": 80, "y": 1440, "words": 3, "chars": 20,
                "upper": False, "title": True, "italic": False, "stroke": 10, "anim": "none", "rule": "karaoke", "active": "#3CFF3C"},
    # Peugeot / mr_loox: ONE word at a time, white with a black stroke, keywords yellow
    "word": {"face": ("SCWord", "Poppins-Bold.ttf", "700"), "size": 104, "y": 1130, "words": 1, "chars": 14, "upper": False,
             "italic": False, "stroke": 14, "anim": "pop", "rule": "keyword", "key": "#FFE53B"},
    # RippleEffect: small black caps, keywords by meaning (money green, emphasis yellow, shock red), slide-in with a blur streak
    "meaning": {"face": ("SCMean", "Montserrat-Black.ttf", "900"), "size": 66, "y": 960, "words": 3, "chars": 22, "upper": True,
                "italic": False, "stroke": 10, "anim": "slide", "rule": "meaning",
                "colors": {"money": "#3BFF6A", "emph": "#FFE53B", "shock": "#FF3B4E"}},
    # commentary lessons (L03 / L10): ONE word at a time, bottom third, bold caps, thick stroke + small shadow, a bounce on every word
    "bounce": {"face": ("SCBounce", "Montserrat-Black.ttf", "900"), "size": 96, "y": 1450, "words": 1, "chars": 14, "upper": True,
               "italic": False, "stroke": 14, "anim": "bounce", "rule": "keyword", "key": "#FFE53B"},
    # Zver curiosity explainers (research/commentary_formats/zver.md gap 3): ONE Title Case word, every word yellow (vertical gradient),
    # rounded heavy font, thin black outline + HARD drop shadow, y ~1200, tiny pop; numbers stay one caption ("20 Billion")
    "curio": {"face": ("SCCurio", "LilitaOne-Regular.ttf", "400"), "size": 88, "y": 1200, "words": 1, "chars": 14, "upper": False,
              "title": True, "italic": False, "stroke": 5, "fill": ["#FFF35A", "#FFC21A"], "shadow": "0 6px 0 #000, 0 8px 14px rgba(0,0,0,.45)",
              "anim": "pop", "pop_from": 1.12, "pop_dur": 0.08, "rule": None, "numgroup": True},
}


# ================================================================ SFX: library/sfx/INDEX.json categories
SFX_DIR = os.path.join(ROOT, "library", "sfx")
# kind -> [(category, substring of the file name)]; a kind may also be written "category:substring"
SFX_KINDS = {
    "pop": [("click", "soft"), ("bubble", "pop")], "click": [("click", "")], "ding": [("ding", "")],
    "whoosh": [("whoosh", ""), ("swoosh", "")], "swoosh": [("swoosh", "")], "whip": [("swipe", "")], "swipe": [("swipe", "")],
    "riser": [("riser", "")], "shutter": [("camera", "shutter")], "flash": [("camera", "flash")], "camera": [("camera", "")],
    "impact": [("impact", "hit"), ("impact", "punch"), ("impact", "slam"), ("impact", "drop"), ("impact", "boom"), ("impact", "impact-1")],
    "glitch": [("glitch", "")], "type": [("typing", "data"), ("typing", "digits")], "typing": [("typing", "")],
    "money": [("cash", "")], "cash": [("cash", "")], "bubble": [("bubble", "")],
    # football family (CC0, library/sfx): a goal is layered - SFX_LAYERS["goal"] / layered(D, t, "goal")
    "goal": [("crowd", "goal-roar")], "net": [("net", "")], "miss": [("crowd", "miss-ooh")], "foul": [("whistle", "double")],
    "fulltime": [("whistle", "fulltime-triple")], "whistle": [("whistle", "short")], "whistle_long": [("whistle", "long")],
    "kick": [("kick", "shot-hard")], "pass": [("kick", "pass-soft")], "post": [("post", "")], "crowd": [("crowd", "ambience")],
    "applause": [("crowd", "applause")], "chant": [("crowd", "chant")],
}
# kinds that are several files on purpose: (kind, offset s, volume factor) - "goal" = kick -> net -> crowd roar (football LESSONS gap 11)
SFX_LAYERS = {"goal": [("kick", 0.0, 0.8), ("net", 0.25, 0.7), ("goal", 0.4, 1.0)],
              "miss": [("kick", 0.0, 0.8), ("miss", 0.3, 1.0)], "woodwork": [("kick", 0.0, 0.8), ("post", 0.22, 0.9), ("miss", 0.45, 0.9)]}


def layered(D, t, kind, vol=0.25):
    """play a layered kind (SFX_LAYERS) through the builder's sfx(); a plain kind plays one file"""
    for k, off, f in SFX_LAYERS.get(kind, [(kind, 0.0, 1.0)]):
        D.sfx(t + off, k, vol * f)
_LEVELS = {}
_LEVEL_CACHE = os.path.join(tempfile.gettempdir(), "rona_sfx_levels.json")


def sfx_index():
    p = os.path.join(SFX_DIR, "INDEX.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def _levels_disk():
    """the level cache on disk (another process may be writing it: a half-written file is retried, never taken as empty)"""
    for _ in range(4):
        try:
            return json.load(open(_LEVEL_CACHE))
        except FileNotFoundError:
            return {}
        except (ValueError, OSError):
            time.sleep(0.05)
    return {}


def _levels_save():
    """merge our new entries into the file and replace it atomically: several engines run at once and each used to overwrite the
    cache with its own (smaller) dict or read a half-written one -> every build re-measured ~400 SFX files (26 s, measured 2026-10-20)"""
    try:
        d = _levels_disk(); d.update(_LEVELS); _LEVELS.update(d)
        tmp = f"{_LEVEL_CACHE}.{os.getpid()}.tmp"
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        os.replace(tmp, _LEVEL_CACHE)
    except OSError:
        pass


def _measure(f):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True,
                       errors="replace").stderr
    mean = re.search(r"mean_volume: (-?[\d.]+)", o); mx = re.search(r"max_volume: (-?[\d.]+)", o)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o)
    return [float(mean.group(1)) if mean else -91.0, float(mx.group(1)) if mx else -91.0,
            (int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))) if d else 0.0]


def sfx_level(f, save=True):
    """(mean dB, peak dB, seconds) of a sound file, cached in %TEMP%"""
    if not _LEVELS:
        _LEVELS.update(_levels_disk())
    k = os.path.basename(f)
    if k not in _LEVELS:
        _LEVELS.update({a: b for a, b in _levels_disk().items() if a not in _LEVELS})     # measured by another process meanwhile?
    if k not in _LEVELS:
        _LEVELS[k] = _measure(f)
        if save:
            _levels_save()
    return tuple(_LEVELS[k])


def sfx_prefetch(paths):
    """measure every uncached file at once (cold cache on a new PC: ~600 files one by one took ~40 s, in parallel ~6 s)"""
    if not _LEVELS:
        _LEVELS.update(_levels_disk())
    todo = [p for p in dict.fromkeys(paths) if os.path.basename(p) not in _LEVELS]
    if not todo:
        return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max(2, min(8, (os.cpu_count() or 4) // 2))) as ex:
        for p, v in zip(todo, ex.map(_measure, todo)):
            _LEVELS[os.path.basename(p)] = v
    _levels_save()


def sfx_gain(f, peak=-6.0):
    """volume factor that brings a file's peak to `peak` dBFS (the pack's levels vary by 30 dB)"""
    mean, mx, _ = sfx_level(f)
    return round(min(4.0, max(0.25, 10 ** ((peak - mx) / 20))), 3)


def sfx_files(kind):
    """usable files of a kind (silent / clipped files are skipped)"""
    idx = sfx_index()
    rules = SFX_KINDS.get(kind) or ([tuple(kind.split(":", 1))] if ":" in kind else [(kind, "")])
    out = []
    cands = [os.path.join(SFX_DIR, f) for cat, sub in rules for f in idx.get(cat, []) if not sub or sub in f]
    sfx_prefetch([p for p in cands if os.path.exists(p)])
    for cat, sub in rules:
        for f in idx.get(cat, []):
            p = os.path.join(SFX_DIR, f)
            if (not sub or sub in f) and os.path.exists(p) and p not in out:
                mean, mx, dur = sfx_level(p)
                if mx > -30 and mean < -3 and dur > 0.05:
                    out.append(p)
    return out


def sfx_peak(f):
    """seconds into the file where it is loudest (a riser's top / hit) - risers are placed so this lands on the cut"""
    k = "peak:" + os.path.basename(f)
    sfx_level(f)
    if k not in _LEVELS:
        import numpy as np
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
        a = np.abs(np.frombuffer(raw, "<i2").astype(float))
        if len(a) < 800:
            _LEVELS[k] = len(a) / 8000.0
        else:
            env = np.convolve(a, np.ones(800) / 800, "same")
            _LEVELS[k] = round(float(np.argmax(env)) / 8000.0, 3)
        _levels_save()
    return _LEVELS[k]


def pick_sfx(kind, seed=0, avoid=None, dur=None):
    """one file of a kind (INDEX.json category), deterministic for a seed, never a file in `avoid` (the last one used ->
    no repeats back to back); dur = prefer files at least that long (risers that must reach a cut). None if the kind has no files"""
    fs = sfx_files(kind)
    if not fs:
        return None
    av = {avoid} if isinstance(avoid, str) else set(avoid or [])
    cand = [f for f in fs if f not in av] or fs
    if dur:                                            # risers: the peak must come at least ~dur into the file
        long_ = [f for f in cand if dur * 0.7 <= sfx_peak(f) <= dur + 3]
        cand = long_ or cand
    return random.Random(f"{kind}{seed}").choice(sorted(cand))
STOP = set("a an the and or but so of to in on at by for with from is are was were be been it its it's this that these those he she they "
           "we you i his her their our your my me him them as if then than there here what which who when where why how not no do does did "
           "can could will would should just very really all any some one two".split())


def caption_preset(name, opts=None):
    c = dict(CAPTIONS.get(name, CAPTIONS["fact"]))
    c.update(opts or {})
    return c


def caption_css(c):
    """CSS of a caption preset. Optional keys: "fill" = base colour, or [top, bottom] = a vertical gradient (per word, background-clip
    text); "shadow" = a CSS shadow list drawn as filter drop-shadows (they stay UNDER a gradient fill - a text-shadow would cover it)"""
    fam, f, wt = c["face"]
    weight = c.get("weight", wt.split()[-1])
    sh = "0 6px 18px rgba(0,0,0,.65), 0 2px 4px rgba(0,0,0,.6)"
    fill = c.get("fill"); grad = isinstance(fill, (list, tuple)) and len(fill) > 1
    base = fill[0] if isinstance(fill, (list, tuple)) else (fill or "#fff")
    shadow = c.get("shadow")
    drop = ("filter:" + " ".join(f"drop-shadow({s.strip()})" for s in re.split(r",(?![^(]*\))", shadow)) + ";") if shadow else ""
    wfill = (f"background:linear-gradient(180deg,{fill[0]} 18%,{fill[1]} 82%);-webkit-background-clip:text;background-clip:text;"
             f"-webkit-text-fill-color:transparent;" if grad else "")
    return (f".cap{{position:absolute;left:50px;right:50px;top:0;height:0;z-index:30}}"
            f".cg{{position:absolute;left:0;right:0;text-align:center;transform:translateY(-50%);font-family:'{fam}';font-weight:{weight};"
            f"font-size:{c['size']}px;line-height:1.08;color:{base};letter-spacing:-.005em;"
            f"{'font-style:italic;' if c.get('italic') else ''}"
            f"-webkit-text-stroke:{c['stroke']}px #000;paint-order:stroke fill;{'text-shadow:' + sh + ';' if not shadow else drop}}}"
            f".cw{{display:inline-block;margin:0 .11em;transform-origin:50% 60%;{wfill}}}"
            f".cw.on{{color:{c.get('active', '#3CFF3C')}}}")


def _norm(w):
    return re.sub(r"[^\w$%'-]", "", w.lower()).strip("'")


def _meaning(tok, cmap):
    """colour of a word for the 'meaning' rule: explicit word:color tags first, then money words"""
    if tok in cmap:
        return cmap[tok]
    return None


def color_words(words, sents, c, emph, rule):
    """-> list of colours (or None = white) per word index"""
    pal = c.get("palette", ["#FFE14A"]); key = c.get("key", pal[0]); col = c.get("colors", {})
    em, cmap = set(), {}
    for e in emph or []:
        if ":" in e:                                   # "dollars:money" / "shocked:red" / "word:#hex"
            w_, k_ = e.rsplit(":", 1)
            v = col.get(k_, {"green": "#3BFF6A", "yellow": "#FFE53B", "red": "#FF3B4E"}.get(k_, k_))
            for t in w_.split():
                cmap[_norm(t)] = v; em.add(_norm(t))
        else:
            for t in e.split():
                em.add(_norm(t))
    out = [None] * len(words)
    for k, (a, b) in enumerate(sents):
        sc = pal[k % len(pal)]
        for i in range(a, b):
            tok = _norm(words[i]["w"]); num = bool(re.search(r"\d", tok))
            if rule == "sentence_all":
                out[i] = sc if k % 2 == 0 else None
            elif rule == "sentence":
                out[i] = sc if (tok in em or num) else None
            elif rule == "keyword":
                out[i] = key if (tok in em or num) else None
            elif rule == "meaning":
                v = _meaning(tok, cmap)
                if v is None and (tok.startswith("$") or tok in ("dollars", "dollar", "million", "billion")):
                    v = col.get("money")
                if v is None and tok in em:
                    v = col.get("emph")
                out[i] = v
    return out


# ================================================================ device helpers
class Dev:
    """what a device function gets: shorts.Builder exposes els, js, uid(), sfx(t, kind, vol), hide_caps(a, b), punch(t, s), media(src)"""


def _trk(D):
    """a track index of its own for every timed element (HyperFrames lint: overlapping clips on one track conflict) - shared with
    studio/shortdevices.py (same counter on the builder)"""
    D._sd_trk = getattr(D, "_sd_trk", 59) + 1
    return D._sd_trk


def _track(D, i, path, origin=None):
    """follow a moving subject: path = [[t, x, y], ...] (t absolute or a spoken word). x / y TRANSFORM tweens relative to the element's
    own left / top (`origin`, default the first point): left / top tweens snap to whole pixels and stutter in frame-by-frame renders"""
    if not path:
        return
    ox, oy = origin if origin is not None else (path[0][1], path[0][2])
    for (t0, x0, y0), (t1, x1, y1) in zip(path, path[1:]):
        D.js.append(f'tl.fromTo("#{i}",{{x:{x0 - ox:.1f},y:{y0 - oy:.1f}}},{{x:{x1 - ox:.1f},y:{y1 - oy:.1f},duration:{max(t1 - t0, 0.04):.3f},'
                    f'ease:"none"}},{t0:.3f});')


def _out(D, sel, t_end, d=0.15):
    D.js.append(f'tl.to("{sel}",{{opacity:0,scale:0.6,duration:{d},ease:"power2.in"}},{t_end - d:.3f});')


def arrow(D, t, dur, x=540, y=900, angle=90, size=1.0, color=RED, bob=True, path=None, **_):
    i = D.uid("ar"); s = 1.0 * size
    svg = (f'<svg width="300" height="180" viewBox="-250 -90 260 180" style="position:absolute;left:-250px;top:-90px;overflow:visible">'
           f'<path d="M -230 -26 L -108 -26 L -108 -72 L -4 0 L -108 72 L -108 26 L -230 26 Z" fill="{color}" stroke="#000" stroke-width="9" '
           f'stroke-linejoin="round" style="filter:drop-shadow(0 8px 10px rgba(0,0,0,.55))"/>'
           f'<path d="M -222 -18 L -100 -18 L -100 -54" fill="none" stroke="rgba(255,255,255,.45)" stroke-width="6" stroke-linejoin="round"/></svg>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="left:{x}px;top:{y}px;width:0;height:0;transform:rotate({angle}deg) scale({s});z-index:24">'
                 f'<div class="ain" style="position:absolute;left:0;top:0;transform-origin:0 0">{svg}</div></div>')
    D.js.append(f'tl.fromTo("#{i} .ain",{{scale:0.15,opacity:0}},{{scale:1,opacity:1,duration:0.2,ease:"back.out(2.6)"}},{t:.3f});')
    if bob:
        n = max(1, int((dur - 0.35) / 0.32))
        D.js.append(f'tl.fromTo("#{i} .ain",{{x:0}},{{x:-16,duration:0.16,ease:"sine.inOut",yoyo:true,repeat:{2 * n - 1}}},{t + 0.22:.3f});')
    _track(D, i, path, (x, y))
    _out(D, f"#{i} .ain", t + dur)
    D.sfx(t, "pop", 0.25)


def ring(D, t, dur, x=540, y=960, r=120, color=RED, dash=False, width=10, path=None, wobble=False, style=None, **_):
    """a ring on the subject; "style": "timer" = a white ring that fills red clockwise over dur (a click at the start)"""
    if style == "timer":
        return _timer_ring(D, t, dur, x, y, r, color, width, path)
    i = D.uid("rg"); sz = 2 * r + 40
    da = 'stroke-dasharray="26 18" stroke-linecap="round"' if dash else ""
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="left:{x}px;top:{y}px;width:0;height:0;z-index:24"><div class="rin" style="position:absolute;left:{-sz / 2}px;top:{-sz / 2}px;'
                 f'width:{sz}px;height:{sz}px"><svg width="{sz}" height="{sz}" style="overflow:visible;filter:drop-shadow(0 0 8px rgba(0,0,0,.6))">'
                 f'<circle cx="{sz / 2}" cy="{sz / 2}" r="{r}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="{width + 6}" {da}/>'
                 f'<circle cx="{sz / 2}" cy="{sz / 2}" r="{r}" fill="none" stroke="{color}" stroke-width="{width}" {da}/></svg></div></div>')
    D.js.append(f'tl.fromTo("#{i} .rin",{{scale:0.25,opacity:0}},{{scale:1,opacity:1,duration:0.2,ease:"back.out(2.2)"}},{t:.3f});')
    if dash:
        D.js.append(f'tl.fromTo("#{i} .rin svg",{{rotation:0}},{{rotation:90,duration:{dur:.3f},ease:"none"}},{t:.3f});')
    if wobble:                                         # L10: small zoom-in / out keyframes + a tilt keep the circle alive
        n = max(1, int((dur - 0.4) / 0.36))
        D.js.append(f'tl.fromTo("#{i} .rin",{{scale:1,rotation:0}},{{scale:1.07,rotation:4,duration:0.18,ease:"sine.inOut",yoyo:true,'
                    f'repeat:{2 * n - 1}}},{t + 0.22:.3f});')
    _track(D, i, path, (x, y))
    _out(D, f"#{i} .rin", t + dur)
    D.sfx(t, "click", 0.3)


def _timer_ring(D, t, dur, x, y, r, color, width, path):
    i = D.uid("rt"); sz = 2 * r + 40; c = sz / 2
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="left:{x}px;top:{y}px;width:0;height:0;z-index:24"><div class="rin" style="position:absolute;left:{-sz / 2}px;top:{-sz / 2}px;'
                 f'width:{sz}px;height:{sz}px"><svg width="{sz}" height="{sz}" style="overflow:visible;filter:drop-shadow(0 0 8px rgba(0,0,0,.6))">'
                 f'<circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="{width + 6}"/>'
                 f'<circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="#fff" stroke-width="{width}"/>'
                 f'<circle class="rtp" cx="{c}" cy="{c}" r="{r}" fill="none" stroke="{color}" stroke-width="{width + 1}" pathLength="1" '
                 f'stroke-dasharray="1 1" stroke-dashoffset="1" transform="rotate(-90 {c} {c})"/></svg></div></div>')
    D.js.append(f'tl.fromTo("#{i} .rin",{{scale:0.25,opacity:0}},{{scale:1,opacity:1,duration:0.2,ease:"back.out(2.2)"}},{t:.3f});'
                f'tl.fromTo("#{i} .rtp",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:{max(0.2, dur - 0.35):.3f},ease:"none"}},{t + 0.2:.3f});')
    _track(D, i, path, (x, y))
    _out(D, f"#{i} .rin", t + dur)
    D.sfx(t, "click", 0.3)


def label(D, t, dur, text="", pos="top", y=None, anim="flash", color="#000", fg="#fff", size=70, **_):
    i = D.uid("lb")
    yy = y if y is not None else {"top": 240, "center": 960, "bottom": 1560}.get(pos, 240)
    chars = "".join(f'<span class="lc" style="display:none">{"&nbsp;" if ch == " " else esc(ch)}</span>' for ch in text) if anim == "type" else esc(text)
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="left:0;right:0;top:{yy}px;height:0;z-index:26;text-align:center"><span class="lbx" style="display:inline-block;'
                 f'transform:translateY(-50%);background:{color};color:{fg};font-family:SLabel;font-size:{size}px;line-height:1;padding:16px 26px 18px;'
                 f'text-transform:uppercase;letter-spacing:.01em;box-shadow:0 10px 30px rgba(0,0,0,.35)">{chars}</span></div>')
    if anim not in ("flash", "type", "wipe"):           # a textfx preset id (studio/textfx.py ks01-ks42); falls back to the flash
        from studio import shortdevices as SD
        pid = SD.tfx_id(D, anim)
        if pid:
            D.els[-1] = D.els[-1].replace(f'>{chars}</span></div>', '>' + SD.textfx_markup(D, pid, text, f"{i}x", size, fg, "#FFE14A", "SLabel")
                                          + '</span></div>')
            SD.textfx_play(D, pid, f"{i}x", t, dur)
            D.js.append(f'tl.to("#{i} .lbx",{{opacity:0,scale:0.96,duration:0.18,ease:"power2.in"}},{t + dur - 0.18:.3f});')
            return
        anim = "flash"
    if anim == "type":
        n = len(text)
        D.js.append(f'tl.set("#{i} .lc",{{display:"none"}},{t:.3f});')
        for k in range(n):
            D.js.append(f'tl.set("#{i} .lc:nth-child({k + 1})",{{display:"inline"}},{t + 0.06 * k:.3f});')
        D.sfx(t, "type", 0.18)
    elif anim == "wipe":
        D.js.append(f'tl.fromTo("#{i} .lbx",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:0.25,ease:"expo.out"}},{t:.3f});')
        D.sfx(t, "whoosh", 0.15)
    else:
        flash(D, t - 0.02, 0.22, 0.75)
        D.js.append(f'tl.fromTo("#{i} .lbx",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:0.16,ease:"power3.out"}},{t:.3f});')
    D.js.append(f'tl.to("#{i} .lbx",{{opacity:0,scale:0.96,duration:0.18,ease:"power2.in"}},{t + dur - 0.18:.3f});')


def glow(D, t, dur, x=540, y=960, r=160, color="#C8FF5A", **_):
    i = D.uid("gl")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x - r}px;top:{y - r}px;'
                 f'width:{2 * r}px;height:{2 * r}px;border-radius:50%;background:radial-gradient(circle,{color} 0%,{color}88 35%,transparent 70%);'
                 f'mix-blend-mode:screen;z-index:22"></div>')
    D.js.append(f'tl.fromTo("#{i}",{{opacity:0,scale:0.5}},{{opacity:0.95,scale:1,duration:0.25,ease:"power2.out"}},{t:.3f});'
                f'tl.to("#{i}",{{opacity:0,duration:0.3}},{t + dur - 0.3:.3f});')


def _twemoji(char):
    """Twemoji SVG for an emoji (cached in library/emoji); None -> use the font"""
    code = "-".join(f"{ord(c):x}" for c in char if ord(c) != 0xFE0F)
    cache = os.path.join(ROOT, "library", "emoji"); os.makedirs(cache, exist_ok=True)
    f = os.path.join(cache, code + ".svg")
    if not os.path.exists(f):
        try:
            try:
                import truststore; truststore.inject_into_ssl()
            except ImportError:
                pass
            import requests
            r = requests.get(f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/svg/{code}.svg", timeout=20)
            if r.status_code != 200 or b"<svg" not in r.content[:200]:
                return None
            open(f, "wb").write(r.content)
        except Exception:
            return None
    return f


def emoji(D, t, dur, char="😂", x=820, y=700, size=190, path=None, shake=False, **kw):
    """pop with a wobble; "in": "slam" = slams in from the frame centre at 5x down to x / y in 0.25 s (expo.out, impact on landing - the
    reaction emoji of the silent shorts); "path" [[t, x, y], ...] = follows a head (emotion emoji above a player)"""
    i = D.uid("em"); f = _twemoji(char); mode = kw.get("in", "pop")
    if path:
        x, y = path[0][1], path[0][2]
    inner = f'<img src="{D.media(f)}" style="width:{size}px;height:{size}px">' if f else f'<span style="font-size:{size * 0.85:.0f}px;line-height:1">{esc(char)}</span>'
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:{x - size / 2}px;top:{y - size / 2}px;'
                 f'width:{size}px;height:{size}px;z-index:27;filter:drop-shadow(0 10px 14px rgba(0,0,0,.5))"><div class="ein">{inner}</div></div>')
    if mode == "slam":
        b = getattr(D, "box", None)
        cx, cy = (b["x"] + b["w"] / 2, b["y"] + b["h"] / 2) if b else (W / 2, H / 2)
        D.js.append(f'tl.fromTo("#{i} .ein",{{x:{cx - x:.0f},y:{cy - y:.0f},scale:5,rotation:-8,opacity:0}},{{x:0,y:0,scale:1,rotation:0,opacity:1,'
                    f'duration:0.25,ease:"expo.out"}},{t:.3f});'
                    f'tl.fromTo("#{i} .ein",{{scale:1.12}},{{scale:1,duration:0.18,ease:"power2.out"}},{t + 0.25:.3f});'
                    f'tl.to("#{i} .ein",{{rotation:6,duration:0.24,ease:"sine.inOut",yoyo:true,repeat:{max(1, int((dur - 0.7) / 0.24))}}},{t + 0.43:.3f});')
        D.sfx(t + 0.2, "impact", 0.18); D.sfx(t - 0.05, "whoosh", 0.12)
        if shake:
            D.punch(t + 0.22, 1.04, True)
    else:
        D.js.append(f'tl.fromTo("#{i} .ein",{{scale:0,rotation:-25}},{{scale:1,rotation:0,duration:0.32,ease:"back.out(2.8)"}},{t:.3f});'
                    f'tl.to("#{i} .ein",{{rotation:8,duration:0.22,ease:"sine.inOut",yoyo:true,repeat:{max(1, int((dur - 0.6) / 0.22))}}},{t + 0.32:.3f});')
        D.sfx(t, "pop", 0.22)
    if path:
        _track(D, i, [[pt, px - size / 2, py - size / 2] for pt, px, py in path], (x - size / 2, y - size / 2))
    _out(D, f"#{i} .ein", t + dur, 0.14)


def flash(D, t, dur=0.25, strength=0.9, color="#fff", **_):
    i = D.uid("fl"); b = getattr(D, "box", None)               # bars / window layouts: the flash stays inside the clip box
    pos = (f"left:{b['x']}px;top:{b['y']}px;width:{b['w']}px;height:{b['h']}px;border-radius:{b.get('r', 0)}px" if b else "inset:0")
    D.els.append(f'<div id="{i}" class="clip" data-start="{max(t, 0):.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="{pos};background:{color};opacity:0;z-index:29"></div>')
    D.js.append(f'tl.fromTo("#{i}",{{opacity:{strength}}},{{opacity:0,duration:{dur:.3f},ease:"power2.out"}},{max(t, 0):.3f});')


def colorwash(D, t, dur=0.5, color="#FF5A1F", strength=0.6, **_):
    i = D.uid("cw")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" '
                 f'style="inset:0;background:{color};mix-blend-mode:hard-light;opacity:0;z-index:28"></div>')
    D.js.append(f'tl.fromTo("#{i}",{{opacity:0}},{{opacity:{strength},duration:{dur * 0.4:.3f},ease:"power2.out"}},{t:.3f});'
                f'tl.to("#{i}",{{opacity:0,duration:{dur * 0.5:.3f},ease:"power2.in"}},{t + dur * 0.5:.3f});')
    D.sfx(t, "whoosh", 0.18)


def punch(D, t, dur=None, scale=1.12, shake=False, **_):
    D.punch(t, scale, shake)
    D.sfx(t - 0.05, "impact", 0.16)


def card(D, t, dur, text="", style="title", y=None, accent="#FFE14A", **_):
    """title: alternating small / BIG stacked lines ("A VECU|SOUS L'EAU"), each line on its own beat; stat: one big value + small label;
    name: small kicker + big name"""
    i = D.uid("cd"); lines = [x.strip() for x in text.split("|") if x.strip()]
    yy = y or {"title": 1060, "stat": 900, "name": 1300}.get(style, 1000)
    rows = ""
    for k, ln in enumerate(lines):
        big = (k % 2 == 1) if style in ("title", "name") else (k == 0)
        fs = 150 if big else 64
        col = accent if (big and style == "stat") else "#fff"
        rows += f'<div class="cl cl{k}" style="font-size:{fs}px;color:{col};line-height:1.02">{esc(ln)}</div>'
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:40px;right:40px;top:{yy}px;'
                 f'height:0;z-index:26"><div class="cin" style="position:absolute;left:0;right:0;transform:translateY(-50%);text-align:center;'
                 f'font-family:SCard;font-weight:900;text-transform:uppercase;-webkit-text-stroke:8px #000;paint-order:stroke fill;'
                 f'text-shadow:0 10px 28px rgba(0,0,0,.7)">{rows}</div></div>')
    step = min(0.35, max(0.12, (dur - 0.6) / max(len(lines), 1)))
    for k in range(len(lines)):
        D.js.append(f'tl.fromTo("#{i} .cl{k}",{{scale:1.5,opacity:0}},{{scale:1,opacity:1,duration:0.16,ease:"power3.out"}},{t + k * step:.3f});')
    D.js.append(f'tl.to("#{i} .cin",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')
    D.hide_caps(t, t + dur)
    D.sfx(t, "pop", 0.22)


def number(D, t, dur, **p):
    i = D.uid("nb"); a, b = float(p.get("from", 0)), float(p.get("to", 100)); unit = esc(p.get("unit", ""))
    good = p.get("good", "down"); ok = (b < a) if good == "down" else (b > a)
    dec = max(len(str(p.get("from", 0)).split(".")[1]) if "." in str(p.get("from", 0)) else 0,
              len(str(p.get("to", 0)).split(".")[1]) if "." in str(p.get("to", 0)) else 0)
    y = p.get("y", 820)
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:0;right:0;top:{y}px;height:0;z-index:26">'
                 f'<div class="nin" style="position:absolute;left:0;right:0;transform:translateY(-50%);text-align:center;font-family:SCard;font-weight:900;'
                 f'font-size:{p.get("size", 230)}px;line-height:1;color:#FF3B4E;-webkit-text-stroke:10px #000;paint-order:stroke fill;'
                 f'text-shadow:0 12px 30px rgba(0,0,0,.7)"><span class="nv">{a:.{dec}f}</span><span style="font-size:.42em"> {unit}</span></div></div>')
    run = max(0.5, min(1.2, dur - 0.8))
    D.js.append(f'tl.fromTo("#{i} .nin",{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:0.18,ease:"power3.out"}},{t:.3f});'
                f'(function(){{const o={{v:{a}}};tl.to(o,{{v:{b},duration:{run:.2f},ease:"power2.inOut",onUpdate:function(){{'
                f'document.querySelector("#{i} .nv").textContent=o.v.toFixed({dec});}}}},{t + 0.3:.3f});}})();')
    if ok:
        D.js.append(f'tl.to("#{i} .nin",{{color:"#3BFF6A",duration:0.1}},{t + 0.3 + run:.3f});'
                    f'tl.fromTo("#{i} .nin",{{scale:1.15}},{{scale:1,duration:0.2,ease:"back.out(2)"}},{t + 0.3 + run:.3f});')
    D.js.append(f'tl.to("#{i} .nin",{{opacity:0,duration:0.15}},{t + dur - 0.15:.3f});')
    D.hide_caps(t, t + dur)
    D.sfx(t + 0.3 + run, "pop", 0.22)


def split(D, t, dur, top=None, bottom=None, **_):
    D.split(t, dur, top, bottom)


def _box_style(D):
    b = getattr(D, "box", None)
    return (f"left:{b['x']}px;top:{b['y']}px;width:{b['w']}px;height:{b['h']}px;border-radius:{b.get('r', 0)}px;overflow:hidden"
            if b else "inset:0;overflow:hidden"), b


def spotlight(D, t, dur, x=540, y=900, r=230, feather=150, opacity=0.68, path=None, fade=0.25, **_):
    """vignette spotlight (L01 / L06 / L09): a black layer with an inverted feathered circle on the subject; follows `path`.
    Inside the clip box in the bars / window layouts, so the text above / below stays bright."""
    i = D.uid("sp"); st, b = _box_style(D); ox, oy = (b["x"], b["y"]) if b else (0, 0)
    R = 2600
    D.els.append(f'<div class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="{st};z-index:21;pointer-events:none">'
                 f'<div id="{i}" style="position:absolute;left:{x - ox}px;top:{y - oy}px;width:0;height:0"><div class="spi" style="position:absolute;'
                 f'left:-{R}px;top:-{R}px;width:{2 * R}px;height:{2 * R}px;opacity:0;background:radial-gradient(circle at 50% 50%,'
                 f'rgba(0,0,0,0) {r}px,rgba(0,0,0,{opacity}) {r + feather}px)"></div></div></div>')
    D.js.append(f'tl.fromTo("#{i} .spi",{{opacity:0}},{{opacity:1,duration:{fade},ease:"power2.out"}},{t:.3f});'
                f'tl.to("#{i} .spi",{{opacity:0,duration:{fade},ease:"power2.in"}},{t + dur - fade:.3f});')
    if path:
        _track(D, i, [[pt, px - ox, py - oy] for pt, px, py in path], (x - ox, y - oy))


def _marked(text, red, yellow=None):
    """*word* -> red; words in `red` -> red; returns html spans per character group (for the typewriter: one span per char)"""
    reds = {_norm(w) for w in red or []}
    out = []
    for k, tok in enumerate(re.split(r"(\s+)", text)):
        if not tok:
            continue
        if tok.isspace():
            out.append((" ", None)); continue
        hot = tok.startswith("*") and tok.rstrip(".,!?:;").endswith("*")
        clean = tok.replace("*", "")
        out.append((clean, "#FF3B3B" if hot or _norm(clean) in reds else None))
    return out


def text(D, t, dur, top="", sub="", pos="top", y=None, red=None, type=True, cps=34, color="#FFE14A", sub_color="#FFFFFF",
         size=74, sub_size=48, box=True, upper=True, typewriter=None, style=None, anim=None, **kw):
    """TEXT-COMMENTARY lines (L06): line 1 big bold yellow, line 2 smaller white, key words red, minimal black box, typewriter reveal
    ("typewriter": false = a pop instead; the device's own "type": "text" key cannot carry that switch).
    "style": tag | caption | typing | quote (or bar / glow) = the silent-shorts text styles (shortdevices.vtext, "text" = the words);
    "anim": "<textfx preset>" = studio/textfx.py animates the lines (when that module exists)"""
    if style:
        from studio import shortdevices as SD
        words = kw.pop("text", None) or "|".join(x for x in (top, sub) if x)
        return SD.vtext(D, t, dur, text=words, style=style, y=y, anim=anim, upper=upper, cps=None if cps == 34 else cps, **kw)
    type = (type is True or type == "text") if typewriter is None else bool(typewriter)
    i = D.uid("tx"); b = getattr(D, "box", None)
    if y is None:                                   # bars / window: the top text sits ON the clip's top edge, the bottom text under it
        if b:
            y = b["y"] - 34 if pos == "top" else b["y"] + b["h"] + 34
        else:
            y = 330 if pos == "top" else 1480
    if b and pos == "top":
        inner = "bottom:0"                          # grows upwards from y
    elif b:
        inner = "top:0"                             # grows downwards from y
    else:
        inner = "top:0;transform:translateY(-50%)"  # centred on y
    bg = "background:rgba(0,0,0,.82);border-radius:12px;padding:8px 18px 10px;" if box else ""
    rows, n = "", 0
    for k, (ln, fs, col, wt) in enumerate(((top, size, color, 900), (sub, sub_size, sub_color, 800))):
        if not ln:
            continue
        ln = ln.upper() if (upper and k == 0) else ln
        spans = ""
        for word, rc in _marked(ln, red):
            if word == " ":
                spans += '<span class="tc" style="opacity:0"> </span>' if type else " "; n += 1 if type else 0; continue
            c = f"color:{rc};" if rc else ""
            if type:
                spans += f'<span style="{c}white-space:nowrap">' + "".join(f'<span class="tc" style="opacity:0">{esc(ch)}</span>' for ch in word) + "</span>"
                n += len(word)
            else:
                spans += f'<span style="{c}">{esc(word)}</span>'
        rows += (f'<div style="display:inline-block;{bg}margin:5px 0;font-family:STxt;font-weight:{wt};font-size:{fs}px;line-height:1.08;color:{col};'
                 f'text-shadow:0 4px 14px rgba(0,0,0,.6)">{spans}</div><br>')
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{_trk(D)}" style="left:46px;right:46px;top:{y}px;'
                 f'height:0;z-index:26;text-align:center"><div class="txi" style="position:absolute;left:0;right:0;{inner}">{rows}</div></div>')
    if type and n:
        step = 1.0 / cps
        D.js.append(f'(function(){{const c=document.querySelectorAll("#{i} .tc");c.forEach(function(e,k){{tl.set(e,{{opacity:1}},{t:.3f}+k*{step:.4f});}});}})();')
        D.sfx(t, "type", 0.12)
    else:
        D.js.append(f'tl.fromTo("#{i} .txi",{{scale:1.18,opacity:0}},{{scale:1,opacity:1,duration:0.16,ease:"power3.out"}},{t:.3f});')
        D.sfx(t, "pop", 0.2)
    D.js.append(f'tl.to("#{i} .txi",{{opacity:0,duration:0.12}},{t + dur - 0.12:.3f});')


SPEAKER_COLORS = ["#4FD8FF", "#FFE14A", "#FF6AD5", "#7CFF6A", "#FF9A3C"]


def speakers(D, lines, y=None, size=50, label_size=40, colors=None, panel=True):
    """text-only commentary (L09): each spoken line on a black panel under the clip - the speaker's label in colour, their words
    in white, every word appears as it is said; the line blinks off when they stop.
    lines = [{"a": t, "b": t, "who": "MAN", "words": [[text, t], ...]}] (output times)"""
    b = getattr(D, "box", None)
    y = y if y is not None else ((b["y"] + b["h"] + 60) if b else 1380)
    cmap, k = dict(colors or {}), 0
    for ln in lines:
        if ln.get("who") and ln["who"] not in cmap:
            cmap[ln["who"]] = SPEAKER_COLORS[len(cmap) % len(SPEAKER_COLORS)]
    if panel and not b:
        D.els.append(f'<div class="clip" data-start="0" data-duration="{D.total:.3f}" data-track-index="{_trk(D)}" style="left:0;right:0;top:{y - 40}px;'
                     f'height:{min(520, 1920 - y + 40)}px;background:#000;z-index:19"></div>')
    for ln in lines:
        i = D.uid("sk"); who = ln.get("who") or ""
        lab = (f'<div style="font-family:SLabel;font-size:{label_size}px;letter-spacing:.04em;color:{cmap.get(who, "#4FD8FF")};margin-bottom:10px">'
               f'{esc(who.upper())}</div>') if who else ""
        ws = "".join(f'<span class="sw" style="opacity:0">{esc(w)} </span>' for w, _ in ln["words"])
        D.els.append(f'<div id="{i}" class="clip" data-start="{ln["a"]:.3f}" data-duration="{max(ln["b"] - ln["a"], 0.1):.3f}" data-track-index="{_trk(D)}" '
                     f'style="left:60px;right:60px;top:{y}px;z-index:27;text-align:center">{lab}<div style="font-family:STxt;font-weight:800;'
                     f'font-size:{size}px;line-height:1.16;color:#fff">{ws}</div></div>')
        for j, (_, wt) in enumerate(ln["words"]):
            D.js.append(f'tl.set("#{i} .sw:nth-child({j + 1})",{{opacity:1}},{max(wt, ln["a"]):.3f});')
        k += 1
    return cmap


def reveal(D, t, dur=None, punch=1.1, **_):
    """the reveal beat (L10): a mild punch-in on the clip + a bell ding"""
    D.punch(t, punch)
    D.sfx(t, "ding", 0.3)


DEVICES = {"arrow": arrow, "ring": ring, "label": label, "glow": glow, "emoji": emoji, "flash": flash, "colorwash": colorwash,
           "punch": punch, "card": card, "number": number, "split": split, "spotlight": spotlight, "text": text, "reveal": reveal}
FACES = [("SLabel", "ArchivoBlack-Regular.ttf", "400"), ("SCard", "Montserrat-Italic-VF.ttf", "100 900"),
         ("STxt", "Montserrat-Black.ttf", "900"), ("STxt", "Montserrat-ExtraBold.ttf", "800")]


# the football / silent-visual / curio devices live in studio/shortdevices.py and register themselves into DEVICES + FACES
try:
    from studio import shortdevices as _shortdevices  # noqa: E402,F401
except ImportError as _e:                              # a member's copy without the module still builds the classic devices
    print(f"[shortstyles] shortdevices not loaded: {_e}")
