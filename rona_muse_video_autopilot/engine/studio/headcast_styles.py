# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HEAD CAST STUDIO - creator style presets for the facecam editor (studio/facecam.py + studio/headcast.py).

A member uploads a talking-head recording and gets it edited in the grammar of a famous long-form creator. Each preset was rebuilt from
private reference studies (research/headcast/BREAKDOWN_<creator>.md, library/headcast/REFERENCES.json) with OUR code, OUR fonts
(library/fonts) and OUR sfx (library/sfx) - never the creator's footage, audio, logos, names or copy.

  gadzhi    CINEMATIC EDUCATOR   dark moody grade + vignette, long takes with slow push-ins, 1.0/1.2/1.4 scale changes, no running captions
                                 (16:9): white caps lower-third titles with an icon + script sub-line, black side cards, pill progress bars,
                                 list-tracker dial on a topographic stage between points
  sander    (gadzhi family)      same engine, glowing bar charts on a black grid, a little faster
  hormozi   BOLD VALUE           hard punch cuts wide 1.0 / medium 1.3 / close 1.6 every ~3 s, dark note cards typing beside the face,
                                 electric-purple stages with yellow Montserrat Black caps, yellow caps keyword lines (9:16: bold 3-word caps
                                 captions with a yellow active word)
  denzel    BRIGHT TUTORIAL      bright warm grade, angle-change punches ~3 s, white word captions, white cards with orange text, app tiles
  louiskey  MINIMAL KEYNOTE      warm low-contrast grade, slow push-ins, side text in the empty space (grey lead + white bold + red accent
                                 word), big red numbers, white notification stacks, light-grey keynote stages
  leoduff   (minimal family)     face ~95 %: jump-cut zooms + corner stickers (emoji / objects) only
  clipper1  the original Clipper 1 short style (studio/clipper1.py, 9:16 only)
SHORT-FORM presets (9:16 default, research/headcast/NEW_STYLES.md; caption kinds + devices in studio/headcast_short.py):
  notebook  NOTEBOOK           headline notes writing themselves at the top (count as a caption layer), karaoke pill, rolling gold numbers
  essay     QUIET ESSAY        no punch, small serif captions, a black hook band on the first line, no music
  editorial EDITORIAL TEACHER  serif captions with the key word on its own 2x line, white title-box hook, "signature": "Your Name"
  diary     CINEMATIC INTERVIEW  darkest grade, punch 1.0 / 1.45 / 1.8 every 2.2 s, 1-2 word white captions ("captions": {"kind":
                               "kinetic"} = stacked kinetic captions), white promise banner, draw_arrow / label_arrow
  framed    CINEMATIC ESSAY    rounded square window on black, mixed sans / serif-italic captions, teal flat cards, b-roll per phrase
  tierlist  DESK RANKER        tier board under the face, tier beats fly into their rows
  techtest  PRODUCT TEST       gradient keyword caps, price_tag ladder, badges, zoom-blur transitions
  + the premise pack for every preset: object_label, money_float, name_tag, cta_arrow

"polish" per preset (studio/headcast.py, overridable per project in facecam.json "polish": {...}): smooth (eased push-ins power3.inOut
on key lines + motion blur in those windows), settle (the first frame settles 1.12 -> 1.0 expo.out), ease "expo" (entrances without
overshoot) | "back" (bounce kept: hormozi), grain (ffmpeg noise strength, 0 = off), vig (ffmpeg vignette angle, 0 = off; the CSS
"vignette" stays), ca (edge-only chromatic aberration on full-screen transitions), bg {blur, dim, sat} (person matte: background blur /
dim behind the speaker on key lines, null = off), behind (auto drafts one back_title = big text BEHIND the speaker), amt (push +%).

MEMBER STYLES (trained with the Video Reaper, request "format": "headcast"): user_styles/<id>/theme.py HEADCAST = a preset dict in this
schema - "base": the nearest built-in preset + only the keys that differ ("name" = the member's name for it, never a creator's name /
logo / copy). preset("<id>") / user_preset() merge it over the base: p["id"] = the base (engine behaviour), p["style_id"] = <id>,
p["user"] = True; user_presets() lists the finished ones (studio.facecam styles() shows them first with a YOUR STYLE badge).

  python -m studio.headcast_styles                 list the presets (+ the member's trained styles)
  python -m studio.headcast_styles match <video>   features of a reference video -> nearest preset (studio.facecam ref does this per project)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# fonts: (css family, file in library/fonts, weight)
F_MB = ("HCMontB", "Montserrat-Black.ttf", "900")
F_MX = ("HCMontX", "Montserrat-ExtraBold.ttf", "800")
F_MI = ("HCMontI", "Montserrat-Italic-VF.ttf", "100 900")
F_PB = ("HCPop", "Poppins-Bold.ttf", "700")
F_PX = ("HCPopX", "Poppins-ExtraBold.ttf", "800")
F_IN = ("HCInter", "Inter.ttf", "100 900")
F_IT = ("HCTight", "InterTight-800.ttf", "800")
F_IT4 = ("HCTight4", "InterTight-400.ttf", "400")
F_SC = ("HCScript", "Allura-400.ttf", "400")

PRESETS = {
    "gadzhi": {
        "tagline": "Cinematic educator: moody grade, long takes with slow push-ins, caps lower-thirds, side cards, list dial between points.",
        "name": "Cinematic Educator", "family": "cinematic_educator", "ref": "Iman Gadzhi (long-form)",
        "faces": [F_MX, F_PB, F_IN, F_SC],
        "head": "HCMontX", "body": "HCPop", "ui": "HCInter", "script": "HCScript",
        "c": {"ac": "#2B5BFF", "ac2": "#E3262E", "tx": "#FFFFFF", "mu": "#A9B0C0", "stage": "#07070A", "line": "#2A2A30", "card": "#000000"},
        "grade": "contrast(1.12) saturate(1.14) brightness(.95)", "vignette": .42,
        "punch": [1.0, 1.2, 1.0, 1.38, 1.08], "punch_every": 7.0, "push": .035, "gap": .6,
        "captions": {"16:9": {"mode": "off"}, "9:16": {"mode": "words", "n": 3, "kind": "clean", "y": 1290, "size": 74}},
        "title": "lower", "full": "topo", "full_max": .22, "every": {"title": 12, "slam": 26, "chapter": 0, "stat": 12, "sticker": 14, "note": 0},
        "trans": "zoomblur", "music": {"bpm": 84, "db": -22}, "sfx": {"title": "swoosh", "full": "whoosh", "stat": "whoosh", "sticker": "click"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 7, "vig": 0, "ca": 1, "bg": {"blur": 6, "dim": .8, "sat": .88}, "behind": 1, "amt": .14},
    },
    "sander": {
        "tagline": "Cinematic explainer: dark set, angle changes, glowing bar charts, clean titles.",
        "base": "gadzhi", "name": "Cinematic Explainer", "ref": "Sander Stage (long-form)",
        "punch": [1.0, 1.25, 1.0, 1.4], "punch_every": 4.5, "every": {"title": 12, "slam": 30, "stat": 10, "sticker": 0, "chart": 1},
        "c": {"ac": "#FFFFFF", "ac2": "#38B2AC", "tx": "#FFFFFF", "mu": "#9AA3AE", "stage": "#050505", "line": "#262626", "card": "#0B0B0B"},
    },
    "hormozi": {
        "tagline": "Bold value: hard punch-in cuts, note cards typing beside you, purple + yellow slams, big caps captions on shorts.",
        "name": "Bold Value", "family": "bold_value", "ref": "Alex Hormozi (long-form + shorts)",
        "faces": [F_MB, F_MI, F_PX, F_IN],
        "head": "HCMontB", "body": "HCPopX", "ui": "HCInter", "script": "HCMontI",
        "c": {"ac": "#FFE600", "ac2": "#E0202A", "tx": "#FFFFFF", "mu": "#BDBDBD", "stage": "#6A00F4", "line": "#000000", "card": "#1E1E1E"},
        "grade": "contrast(1.06) saturate(1.06)", "vignette": 0,
        "punch": [1.0, 1.32, 1.0, 1.6, 1.15], "punch_every": 2.8, "push": 0,
        "captions": {"16:9": {"mode": "keywords"}, "9:16": {"mode": "words", "n": 3, "kind": "bold", "y": 1240, "size": 96}},
        "title": "keyword", "full": "purple", "full_max": .25, "every": {"title": 12, "slam": 20, "chapter": 0, "stat": 10, "sticker": 0, "note": 24},
        "trans": "cut", "music": {"bpm": 100, "db": -24}, "sfx": {"title": "whoosh", "full": "whoosh", "stat": "cash", "note": "typing", "slam": "impact"},
        "polish": {"smooth": 1, "settle": 1, "ease": "back", "grain": 4, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .1},
    },
    "denzel": {
        "tagline": "Bright tutorial: warm high-key look, angle changes, white word captions, white + orange cards.",
        "name": "Bright Tutorial", "family": "bright_tutorial", "ref": "Yomi Denzel (long-form, FR)",
        "faces": [F_IT, F_IN, F_IT4],
        "head": "HCTight", "body": "HCTight", "ui": "HCInter", "script": "HCTight4",
        "c": {"ac": "#FF6A13", "ac2": "#FF6A13", "tx": "#FFFFFF", "mu": "#E8E8E8", "stage": "#FFFFFF", "line": "#E9E9E9", "card": "#FFFFFF"},
        "grade": "brightness(1.05) saturate(1.1) contrast(1.03)", "vignette": 0,
        "punch": [1.0, 1.28, 1.0, 1.18], "punch_every": 3.2, "push": .02,
        "captions": {"16:9": {"mode": "words", "n": 4, "kind": "blur", "y": 800, "size": 92},
                     "9:16": {"mode": "words", "n": 3, "kind": "blur", "y": 1260, "size": 84}},
        "title": "card", "full": "white", "full_max": .2, "every": {"title": 0, "slam": 24, "chapter": 0, "stat": 12, "sticker": 16, "note": 0},
        "trans": "whip", "music": {"bpm": 104, "db": -23}, "sfx": {"title": "swoosh", "full": "swipe", "stat": "whoosh", "sticker": "click"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 4, "vig": .45, "ca": 1, "bg": None, "behind": 1, "amt": .12},
    },
    "louiskey": {
        "tagline": "Minimal keynote: warm soft grade, side text with one red word, big red numbers, light keynote cards.",
        "name": "Minimal Keynote", "family": "minimal_keynote", "ref": "Louis Key (long-form, FR)",
        "faces": [F_IT, F_IT4, F_IN],
        "head": "HCTight", "body": "HCTight", "ui": "HCInter", "script": "HCTight4",
        "c": {"ac": "#E5243B", "ac2": "#E5243B", "tx": "#FFFFFF", "mu": "#D9D9D9", "stage": "#EFEFEF", "line": "#1A1A1A", "card": "#FFFFFF"},
        "grade": "contrast(.97) saturate(.88) sepia(.08) brightness(1.02)", "vignette": .18,
        "punch": [1.0, 1.1], "punch_every": 9.0, "push": .05, "gap": .55,
        "captions": {"16:9": {"mode": "off"}, "9:16": {"mode": "words", "n": 4, "kind": "clean", "y": 1300, "size": 64}},
        "title": "side", "full": "light", "full_max": .16, "every": {"title": 12, "slam": 30, "chapter": 0, "stat": 10, "sticker": 0, "note": 0, "notif": 30},
        "trans": "fade", "music": {"bpm": 76, "db": -24}, "sfx": {"title": None, "full": "swoosh", "stat": "click", "notif": "ding"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 6, "vig": 0, "ca": 0, "bg": {"blur": 5, "dim": .86, "sat": .9}, "behind": 1, "amt": .12},
    },
    "leoduff": {
        "tagline": "Face first: you on screen ~95 %, gentle zooms, emoji / object stickers on the nouns.",
        "base": "louiskey", "name": "Face First", "ref": "Léo Duff (long-form, FR)",
        "punch": [1.0, 1.13], "punch_every": 6.0, "push": .03, "title": "none", "full_max": 0,
        "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 10, "note": 0, "notif": 0},
        "sfx": {"sticker": "click"}, "polish": {"behind": 0},
    },
    # ---- SHORT-FORM presets (9:16 by default; research/headcast/NEW_STYLES.md, 2026-10-21; devices + caption kinds in studio/headcast_short.py)
    "notebook": {
        "tagline": "Notebook: the key line writes itself at the top as you say it, karaoke pill captions, gold rolling numbers. Face ~90 %.",
        "name": "Notebook", "family": "notebook", "ref": "Ali Abdaal (shorts)", "aspect": "9:16",
        "faces": [F_PB, F_IN], "head": "HSBebas", "body": "HSPop", "ui": "HSInter", "script": "HSFrauncesI",
        "c": {"ac": "#F2C14E", "ac2": "#D7263D", "tx": "#FFFFFF", "mu": "#E6E6E6", "stage": "#FFFFFF", "line": "#E9E9E9", "card": "#FFFFFF"},
        "grade": "brightness(1.06) contrast(.94) saturate(.82) sepia(.04)", "vignette": 0,
        "punch": [1.0, 1.25, 1.0, 1.12], "punch_every": 4.5, "push": 0, "gap": .4,
        "captions": {"9:16": {"mode": "words", "n": 4, "kind": "pill", "y": 1400, "size": 46}, "16:9": {"mode": "words", "n": 4, "kind": "pill", "y": 930, "size": 34}},
        "title": "none", "full": "white", "full_max": 0, "every": {"title": 0, "slam": 40, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notes": 6, "notif": 0},
        "trans": "cut", "music": {"bpm": 84, "db": -26}, "sfx": {"notes": "swoosh", "roll": "typing", "sticker": "pop"},
        "polish": {"smooth": 1, "settle": 0, "ease": "expo", "grain": 3, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .1},
        "auto_extra": {"notes": 1, "roll": 1},
    },
    "essay": {
        "tagline": "Quiet Essay: one locked close-up, small serif captions, a black hook band on the first line. Nothing else.",
        "name": "Quiet Essay", "family": "essay", "ref": "Dan Koe (shorts)", "aspect": "9:16",
        "faces": [F_IN], "head": "HSGaramond", "body": "HSGaramond", "ui": "HSInter", "script": "HSGaramondI",
        "c": {"ac": "#F3E07A", "ac2": "#E5484D", "tx": "#FFFFFF", "mu": "#DDDDDD", "stage": "#000000", "line": "#222222", "card": "#000000"},
        "grade": "contrast(1.12) saturate(.9) hue-rotate(-6deg) brightness(.98)", "vignette": .15,
        "punch": [1.0], "punch_every": 0, "push": 0, "gap": .4,
        "captions": {"9:16": {"mode": "words", "n": 4, "kind": "serif", "y": 1500, "size": 50, "color": "#F3E07A"},
                     "16:9": {"mode": "words", "n": 6, "kind": "serif", "y": 900, "size": 46, "color": "#F3E07A"}},
        "title": "none", "full": "dark", "full_max": 0, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "cut", "music": {"bpm": 70, "db": -34, "off": True}, "sfx": {},
        "polish": {"smooth": 0, "settle": 0, "ease": "expo", "grain": 4, "vig": 0, "ca": 0, "bg": None, "behind": 0},
        "auto_extra": {"hook_band": 1},
    },
    "editorial": {
        "tagline": "Editorial Teacher: premium serif captions, the key word drops to its own big line, a white title box hook, your signature.",
        "name": "Editorial Teacher", "family": "editorial", "ref": "Codie Sanchez (shorts)", "aspect": "9:16",
        "faces": [F_IN], "head": "HSPlayfair", "body": "HSPlayfair", "ui": "HSInter", "script": "HSAllura",
        "c": {"ac": "#FFFFFF", "ac2": "#E5484D", "tx": "#FFFFFF", "mu": "#DDDDDD", "stage": "#111111", "line": "#222222", "card": "#FFFFFF"},
        "grade": "contrast(1.05) saturate(1.12) sepia(.06) brightness(.97)", "vignette": .2,
        "punch": [1.0, 1.3, 1.0, 1.15], "punch_every": 3.0, "push": 0, "gap": .35,
        "captions": {"9:16": {"mode": "words", "n": 4, "kind": "editorial", "y": 1150, "size": 62}, "16:9": {"mode": "words", "n": 5, "kind": "editorial", "y": 820, "size": 50}},
        "title": "none", "full": "dark", "full_max": 0, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "cut", "music": {"bpm": 96, "db": -22}, "sfx": {"title": "click"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 5, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .1},
        "auto_extra": {"title_box": 1},
    },
    "diary": {
        "tagline": "Cinematic Interview: low-key dark grade, angle-change punches, small white captions (or kinetic stacks), a white promise banner.",
        "name": "Cinematic Interview", "family": "diary", "ref": "Diary of a CEO (shorts)", "aspect": "9:16",
        "faces": [F_IN], "head": "HSArchivo", "body": "HSInter", "ui": "HSInter", "script": "HSCormorant",
        "c": {"ac": "#FFFFFF", "ac2": "#E5484D", "tx": "#FFFFFF", "mu": "#CCCCCC", "stage": "#0A0A0A", "line": "#222222", "card": "#0A0A0A"},
        "grade": "contrast(1.18) brightness(.82) saturate(1.05) sepia(.1)", "vignette": .45,
        "punch": [1.0, 1.45, 1.0, 1.8, 1.2], "punch_every": 2.2, "push": .04, "gap": .35,
        "captions": {"9:16": {"mode": "words", "n": 2, "kind": "clean_dark", "y": 1270, "size": 54}, "16:9": {"mode": "words", "n": 3, "kind": "clean_dark", "y": 860, "size": 46}},
        "title": "none", "full": "dark", "full_max": .08, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "cut", "music": {"bpm": 70, "db": -36}, "sfx": {"title": None, "broll": "whoosh"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 6, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .1},
        "auto_extra": {"banner": 1},
    },
    "framed": {
        "tagline": "Cinematic Essay: everything in a rounded square window on black, literal b-roll on almost every phrase, teal cards.",
        "name": "Cinematic Essay", "family": "framed", "ref": "Chris Williamson (shorts)", "aspect": "9:16",
        "layout": "window", "window": {"x": 40, "y": 460, "w": 1000, "h": 1000, "r": 24}, "face_dy": 250,
        "faces": [F_IN], "head": "HSInter", "body": "HSInter", "ui": "HSInter", "script": "HSInstr",
        "c": {"ac": "#35D6C0", "ac2": "#E5484D", "tx": "#FFFFFF", "mu": "#CCCCCC", "stage": "#000000", "line": "#222222", "card": "#35D6C0"},
        "grade": "contrast(1.1) saturate(.95) brightness(.95)", "vignette": .2,
        "punch": [1.0, 1.3], "punch_every": 2.0, "push": 0, "gap": .3,
        "captions": {"9:16": {"mode": "words", "n": 3, "kind": "mixed", "y": 1330, "size": 36}, "16:9": {"mode": "words", "n": 3, "kind": "mixed", "y": 900, "size": 36}},
        "title": "none", "full": "light", "full_max": .15, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "cut", "music": {"bpm": 68, "db": -16}, "sfx": {"card": "impact", "broll": "click"},
        "polish": {"smooth": 1, "settle": 1, "ease": "expo", "grain": 6, "vig": 0, "ca": 0, "bg": None, "behind": 0, "amt": .1},
        "auto_extra": {"flat_card": 1},
    },
    "tierlist": {
        "tagline": "Desk Ranker: a live tier-list board under you, each item pops big and flies into its row.",
        "name": "Desk Ranker", "family": "tierlist", "ref": "Graham Stephan (shorts)", "aspect": "9:16",
        "faces": [F_IN], "head": "HSInter", "body": "HSInter", "ui": "HSInter", "script": "HSInter",
        "c": {"ac": "#2BFF4F", "ac2": "#E5484D", "tx": "#FFFFFF", "mu": "#CCCCCC", "stage": "#1C1C1C", "line": "#2A2A2A", "card": "#1C1C1C"},
        "grade": "contrast(1.1) saturate(1.1) sepia(.12) brightness(.95)", "vignette": .25,
        "punch": [1.0, 1.25], "punch_every": 3.5, "push": 0, "gap": .35,
        "captions": {"9:16": {"mode": "words", "n": 3, "kind": "clean_dark", "y": 960, "size": 52}, "16:9": {"mode": "words", "n": 3, "kind": "clean_dark", "y": 860, "size": 46}},
        "title": "none", "full": "dark", "full_max": 0, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "cut", "music": {"bpm": 96, "db": -20}, "sfx": {"tier": "pop", "broll": "whoosh"},
        "polish": {"smooth": 0, "settle": 1, "ease": "expo", "grain": 4, "vig": 0, "ca": 0, "bg": None, "behind": 0},
        "auto_extra": {"tier_board": 1},
    },
    "techtest": {
        "tagline": "Product Test: punchy keyword caps in a mint gradient, price-ladder tags, contender badges, zoom-blur section changes.",
        "name": "Product Test", "family": "techtest", "ref": "Mrwhosetheboss (shorts)", "aspect": "9:16",
        "faces": [F_IN], "head": "HSArchivoI", "body": "HSInter", "ui": "HSInter", "script": "HSArchivoI",
        "c": {"ac": "#12B886", "ac2": "#E0202A", "tx": "#FFFFFF", "mu": "#DDDDDD", "stage": "#0B0B0B", "line": "#222222", "card": "#FFFFFF"},
        "grade": "contrast(1.15) saturate(1.2) brightness(1.02)", "vignette": 0,
        "punch": [1.0, 1.22, 1.0, 1.12], "punch_every": 1.9, "push": 0, "gap": .3,
        "captions": {"9:16": {"mode": "words", "n": 3, "kind": "gradient_caps", "y": 1300, "size": 120}, "16:9": {"mode": "words", "n": 3, "kind": "gradient_caps", "y": 860, "size": 110}},
        "title": "none", "full": "dark", "full_max": 0, "every": {"title": 0, "slam": 0, "chapter": 0, "stat": 0, "sticker": 0, "note": 0, "notif": 0},
        "trans": "zoomblur", "music": {"bpm": 120, "db": -14}, "sfx": {"tier": "impact", "badge": "pop", "full": "whoosh"},
        "polish": {"smooth": 1, "settle": 1, "ease": "back", "grain": 3, "vig": 0, "ca": 1, "bg": None, "behind": 0, "amt": .1},
        "auto_extra": {},
    },
}
ALIASES = {"iman": "gadzhi", "gadzhi": "gadzhi", "alex": "hormozi", "hormozi": "hormozi", "yomi": "denzel", "denzel": "denzel",
           "louis": "louiskey", "louiskey": "louiskey", "leo": "leoduff", "leoduff": "leoduff", "sander": "sander", "stage": "sander",
           "ali": "notebook", "abdaal": "notebook", "notebook": "notebook", "koe": "essay", "dan": "essay", "essay": "essay",
           "codie": "editorial", "sanchez": "editorial", "editorial": "editorial", "doac": "diary", "bartlett": "diary", "diary": "diary",
           "williamson": "framed", "chris": "framed", "framed": "framed", "graham": "tierlist", "stephan": "tierlist", "tierlist": "tierlist",
           "mrwhosetheboss": "techtest", "arun": "techtest", "techtest": "techtest"}


def _user_headcast(sid):
    """user_styles/<id>/theme.py HEADCAST = {...} of a member's trained Head Cast style (Video Reaper request "format": "headcast"),
    or None (no such style / no HEADCAST dict / a broken theme.py - a broken style never breaks the built-in presets)"""
    if not re.fullmatch(r"[a-z0-9_]{1,48}", sid or "") or sid in PRESETS:
        return None
    try:
        from studio import user_styles as U
        if not os.path.exists(U.path(sid, "theme.py")):
            return None
        mod = U._load(sid)
    except Exception as e:
        print(f"[headcast_styles] {sid}: {e}", file=sys.stderr)
        return None
    hc = getattr(mod, "HEADCAST", None) if mod else None
    return hc if isinstance(hc, dict) else None


def _user_theme(sid):
    """True when user_styles/<sid>/theme.py exists (a member's style folder), whatever is in it"""
    if not re.fullmatch(r"[a-z0-9_]{1,48}", sid or "") or sid in PRESETS:
        return False
    try:
        from studio import user_styles as U
        return os.path.exists(U.path(sid, "theme.py"))
    except Exception:
        return False


def user_style_error(sid):
    """why a member's style folder cannot be used as a Head Cast style (its theme.py fails to load / has no HEADCAST dict), else None"""
    if not _user_theme(sid):
        return None
    try:
        from studio import user_styles as U
        mod = U._load(sid)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    hc = getattr(mod, "HEADCAST", None) if mod else None
    if not isinstance(hc, dict):
        return "theme.py has no HEADCAST dict (a Head Cast style needs one: python -m app.reaper scaffold <id>)"
    return None


def _merge(b, over):
    """over -> b (the preset schema): dicts merge one level deep, "captions" per aspect ({"9:16": {...}} changes only the 9:16 captions)"""
    for k, v in over.items():
        if k == "captions" and isinstance(v, dict) and isinstance(b.get(k), dict):
            b[k] = dict(b[k], **{a: dict(b[k].get(a) or {}, **c) if isinstance(c, dict) else c for a, c in v.items()})
        elif isinstance(v, dict) and isinstance(b.get(k), dict):
            b[k] = dict(b[k], **v)
        else:
            b[k] = v
    return b


def user_preset(sid):
    """a member's trained Head Cast style as a full preset: the built-in "base" (nearest preset, default gadzhi) + the HEADCAST overrides.
    p["id"] stays the BASE id (studio/headcast.py keys its per-family behaviour on it), p["style_id"] = the member's style id (what
    facecam.json "style" stores), p["user"] = True, p["name"] = the member's name for it - never a creator's name."""
    hc = _user_headcast(sid)
    if hc is None:
        return None
    base = ALIASES.get(str(hc.get("base") or "").lower(), str(hc.get("base") or "").lower())
    base = base if base in PRESETS else "gadzhi"
    p = _merge(preset(base), {k: v for k, v in hc.items() if k not in ("base", "id", "style_id", "user", "ref", "family")})
    name = str(hc.get("name") or sid)
    p.update(id=preset(base)["id"], style_id=sid, user=True, base=base, name=name, ref=f"{name} (your style)")
    p.setdefault("tagline", f"Your own style, built on the {preset(base)['name']} look.")
    return p


def user_presets(ready_only=True):
    """the member's trained Head Cast styles (Video Reaper requests "format": "headcast"), newest first; ready_only: only the finished ones"""
    try:
        from studio import user_styles as U
        reqs = U.requests()
    except Exception as e:
        print(f"[headcast_styles] user styles: {e}", file=sys.stderr)
        return []
    out = []
    for r in reqs:
        if not (r.get("format") == "headcast" or r.get("headcast")) or r.get("hidden") or (ready_only and r.get("status") != "ready"):
            continue
        p = user_preset(r.get("id"))
        if p:
            p.setdefault("aspect", (r.get("headcast") or {}).get("aspect") or r.get("aspect") or "16:9")
            out.append(p)
    return out


def preset(name):
    """the full preset dict (a "base" preset is merged under the variant); a member's trained style id -> user_preset()"""
    name = ALIASES.get((name or "").lower(), (name or "").lower())
    if name not in PRESETS and _user_headcast(name) is not None:     # a member's trained style (exact id) beats the name matching below
        return user_preset(name)
    if name not in PRESETS and _user_theme(name):  # a member's style folder that does not load (or is not a Head Cast style): never let
        return None                                # "hormozi_style" fall through to the built-in Hormozi by its name (user_style_error says why)
    if name not in PRESETS:                      # the page's display names: "Alex Hormozi-style", "Louis Key style", "léo duff"
        import re as _re
        toks = _re.sub(r"[-_ ]?style$", "", name.strip()).replace("é", "e").split()
        name = next((ALIASES.get(t) or (t if t in PRESETS else None) for t in toks + ["".join(toks)]
                     if ALIASES.get(t) or t in PRESETS), None)
        if not name:
            return None
    p = dict(PRESETS[name])
    if p.get("base"):
        b = preset(p["base"])
        for k, v in p.items():
            if isinstance(v, dict) and isinstance(b.get(k), dict) and k not in ("captions",):
                b[k] = dict(b[k], **v)
            else:
                b[k] = v
        p = b
    p["id"] = name
    return p


def is_headcast(style):
    return bool(style) and preset(style) is not None


# ================================================================ reference -> nearest preset
FEATS = [  # features() measured on each studied reference (body stretch, 2.5 min; 2026-10-20) -> (preset, centroid)
    ("gadzhi", {"cuts": 2.4, "bright": 54, "sat": 168, "face": .83}),      # 1-izXBhkiHw
    ("gadzhi", {"cuts": 9.6, "bright": 102, "sat": 158, "face": .77}),     # -qReeg7imGc
    ("sander", {"cuts": 11.6, "bright": 71, "sat": 94, "face": .83}),      # 9PSN8-Ih-WU
    ("hormozi", {"cuts": 20.4, "bright": 149, "sat": 77, "face": .2}),     # ln24y0FPJHo (graphics-heavy stretch)
    ("hormozi", {"cuts": 12.8, "bright": 78, "sat": 66, "face": .85}),     # 0lMn_-EXyhQ (live set)
    ("denzel", {"cuts": 14.8, "bright": 134, "sat": 63, "face": .37}),     # kYNwdRnb4ks
    ("louiskey", {"cuts": 3.2, "bright": 138, "sat": 51, "face": .63}),    # P3dUE9RsnTE (warm set)
    ("louiskey", {"cuts": 14.0, "bright": 40, "sat": 161, "face": .61}),   # NCPA5mFAGgs (dark red set)
    ("leoduff", {"cuts": 2.8, "bright": 71, "sat": 98, "face": .72}),      # eUB6zkW-e5Y
    # short-form presets (NEW_STYLES.md overview: shots/min incl. jump cuts, luma, sat, face - medians of 3 refs each)
    ("notebook", {"cuts": 10.0, "bright": 149, "sat": 46, "face": .91}),
    ("essay", {"cuts": 12.0, "bright": 95, "sat": 72, "face": .97}),
    ("editorial", {"cuts": 20.0, "bright": 79, "sat": 80, "face": .76}),
    ("diary", {"cuts": 35.0, "bright": 49, "sat": 98, "face": .66}),
    ("framed", {"cuts": 55.0, "bright": 60, "sat": 83, "face": .64}),
    ("tierlist", {"cuts": 36.0, "bright": 72, "sat": 95, "face": .75}),
    ("techtest", {"cuts": 33.0, "bright": 114, "sat": 85, "face": .4}),
]


def features(path, start=None, span=150):
    """cuts / min, mean brightness + saturation (0-255), share of sampled frames with a face, over a body stretch of a reference video"""
    import numpy as np
    import cv2
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout or 0)
    a = start if start is not None else max(0.0, d * 0.3 if d > span * 1.5 else 0.0)
    n = min(span, d - a)
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(a), "-i", path, "-t", str(n), "-an", "-vf", "scale=320:-2,select='gt(scene,0.30)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    cuts = o.count("pts_time:")
    # punch-ins / angle changes on the same set score far below a scene change (scdet ~7-10 vs > 30): count them apart, they set
    # punch_every (the preset centroids above were measured on hard cuts only, so "cuts" keeps its old meaning)
    o2 = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(a), "-i", path, "-t", str(n), "-an", "-vf", "scale=320:-2,scdet=threshold=5",
                         "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    shots = len(re.findall(r"lavfi\.scd\.time", o2))
    fw, fh = 320, 180
    pr = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-i", path, "-t", str(n), "-vf", f"fps=0.5,scale={fw}:{fh}", "-f", "rawvideo",
                         "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    # (bug, 2026-11-12: a tool folder under OneDrive\<Arabic name>: OpenCV loaded this face model EMPTY from a path with
    # non-English letters and detectMultiScale crashed with '!empty()'.) cvsafe.cascade: a plain-letter copy, else None (one
    # [opencv] warning) and face = None (NOT measured - never a fake 0 % that would pull nearest() to the low-face presets and
    # write "less face on screen" notes) - the light / colour / cuts numbers are still measured
    from studio import cvsafe
    casc = cvsafe.cascade(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml"))
    br, sa, fc, k = [], [], 0, 0
    for i in range(len(pr) // (fw * fh * 3)):
        img = np.frombuffer(pr[i * fw * fh * 3:(i + 1) * fw * fh * 3], np.uint8).reshape(fh, fw, 3)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        br.append(float(hsv[..., 2].mean())); sa.append(float(hsv[..., 1].mean()))
        g = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        fc += casc is not None and bool(len(casc.detectMultiScale(g, 1.1, 4, minSize=(18, 18)))); k += 1
    return {"cuts": round(cuts / max(n, 1) * 60, 1), "shots": round(max(shots, cuts) / max(n, 1) * 60, 1), "bright": round(sum(br) / max(len(br), 1)), "sat": round(sum(sa) / max(len(sa), 1)),
            "face": round(fc / max(k, 1), 2) if casc is not None else None, "span": [round(a, 1), round(a + n, 1)]}


def nearest(f):
    """-> [(distance, preset)] sorted: normalised distance on cuts / brightness / saturation / face share"""
    sc = {"cuts": 6.0, "bright": 40.0, "sat": 40.0, "face": .25}
    best = {}
    for name, c in FEATS:
        # (a face share of None = not measured - the face model did not load, bug 2026-11-12: left out of the distance)
        d = round(sum(((f[k] - c[k]) / sc[k]) ** 2 for k in sc if f.get(k) is not None) ** .5, 2)
        best[name] = min(d, best.get(name, 1e9))
    return sorted((d, n) for n, d in best.items())


def notes_for(f, best):
    """plain-language differences between the reference and the chosen preset (for facecam.json "ref_notes")"""
    from statistics import mean
    cs = [c for n_, c in FEATS if n_ == best]; c = {k: mean(x[k] for x in cs) for k in cs[0]}; n = []
    sh = f.get("shots", f["cuts"])                     # hard cuts + punch-ins / angle changes per minute
    if sh > c["cuts"] * 1.4:
        n.append(f"the reference changes shot faster ({sh}/min incl. punch-ins): punch_every ~{max(1.5, round(60 / sh, 1))}")
    elif sh < c["cuts"] * .6:
        n.append(f"the reference changes shot slower ({sh}/min incl. punch-ins): punch_every ~{min(12.0, round(60 / max(sh, .1), 1))}")
    if f["bright"] > c["bright"] + 30:
        n.append("brighter picture: lift the grade (brightness 1.06-1.1)")
    elif f["bright"] < c["bright"] - 30:
        n.append("darker picture: deepen the grade (contrast 1.15, brightness .92)")
    if f.get("face") is None:                          # features(): the face model did not load (bug 2026-11-12) - no fake 0 %
        n.append("face share not measured (OpenCV's face finder did not load - see the [opencv] line)")
    elif f["face"] < c["face"] - .15:
        n.append(f"less face on screen ({int(f['face'] * 100)} %): more b-roll / full-screen graphics")
    elif f["face"] > c["face"] + .1:
        n.append(f"more face on screen ({int(f['face'] * 100)} %): fewer full-screen graphics")
    return n


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if a[:1] == ["match"] and len(a) > 1:
        f = features(a[1]); r = nearest(f)
        print(json.dumps({"features": f, "nearest": r[:3], "notes": notes_for(f, r[0][1])}, indent=1))
        return
    for k in PRESETS:
        p = preset(k)
        print(f"{k:9s} {p['name']:20s} ref {p['ref']:34s} captions 16:9 {p['captions']['16:9']['mode']:8s} 9:16 {p['captions']['9:16']['mode']}")
    print("clipper1 ... clipper16  the Clipper styles (9:16 shorts only, studio/clipperN.py; facecam.json \"style\": \"clipperN\")")
    for p in user_presets(ready_only=False):
        print(f"{p['style_id']:9s} {p['name']:20s} YOUR STYLE on the {p['base']} base (user_styles/{p['style_id']}/theme.py HEADCAST)")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
