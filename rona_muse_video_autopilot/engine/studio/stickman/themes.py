# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Stickman themes = one look per scene ("theme": "<id>"): scene defaults + the default figure (cast card) + optional era packs.

Studied from kaomei/stickman-video-director (MIT, see studio/stickman/LICENSES-third-party.md) and rebuilt as code-drawn presets:
every pixel is drawn by studio/stickman/engine.js (+ vd_figure.js / vd_sets.js / vd_props.js); their sample films are never used.
Specs + measurements: research/stickman_vd/style_<id>.md. A scene key always beats the theme; a cast card / figure key beats the
theme's figure. "day" (no theme) and "night" stay exactly as before.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

# fig look keys (what a cast card freezes); acts / x / h / t are per beat
LOOK = ("build", "head", "lw", "ol", "fill", "color", "hollow", "shadow", "hands", "feet", "torso", "limbs", "fstyle", "ears", "hair",
        "hat", "cap", "outfit", "carry", "shade", "noface", "glow", "head_shape", "torso_fill", "beard", "cape")

THEMES = {
    # ---------------------------------------------------------------- Style 5: Historical Cartoon (era packs: edo, egypt, rome)
    "history": {
        "name": "Historical Cartoon", "spec": "style_5", "example": "projects/stick_vd_history",
        "accept": "white head fill + solid oval eyes on every figure, the same costume per role in every beat, two non-colour differences between roles, one copy of each prop, no letters / glyphs anywhere (scrolls = abstract strokes), garments following the limbs at walk / seiza, set outlines thinner than the figure's",
        "niche": "world history, daily life in the past, historical figures, history comedy",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-2%"},
        "music": "japanese calm | middle eastern mystery | epic drums (era bed, never the default piano)",
        "scene": {"bg": "#a1c4d7", "ink": "#0b0b0f", "ground": 1480, "caption_y": 1660, "caption_style": "pop", "caption_font": "lilita",
                  "caption_color": "#ffffff", "caption_stroke": "#0b0b0f", "caption_size": 92, "texture": "grain", "light": 1,
                  "item_in": "fade", "floor": False, "kicker_font": "cinzel", "accent": "#c9a24a"},
        "chapter": {"font": "lilita", "kicker_font": "cinzel", "color": "#ffffff", "stroke": "#0b0b0f", "kicker_color": "#0b0b0f", "rule": "accent"},
        "beat": {"smooth": True},
        "fig": {"build": "history", "lw": .02, "ol": .007, "fill": "#f8ede8", "color": "#0b0b0f", "hands": "glove", "feet": "sandal",
                "shade": "cel", "fstyle": {"eyes": "solid", "brows": "always"}},
        "eras": {
            "edo": {"music": "japanese calm (koto / shakuhachi feel)", "kicker_font": "shippori", "palette": {"kimono": "#26445c", "hakama": "#7e7c79", "obi": "#1b2f40", "merchant": "#3d5a3a",
                    "stripe": "#d8c3a5", "lantern": "#e8b25a", "wood": "#5a3d2e", "rice": "#d8c49a"}},
            "egypt": {"music": "middle eastern mystery", "kicker_font": "cinzel", "palette": {"turquoise": "#518d95", "linen": "#f4e2cd", "tunic": "#8c5d43", "gold": "#c9a24a",
                      "sandstone": "#dbb281", "palm": "#7d9a5a", "clay": "#a8664a"}},
            "rome": {"music": "epic drums for battles, pizzicato / medieval lute for daily life", "kicker_font": "cinzel", "palette": {"roman": "#a3262a", "bronze": "#c9a24a", "steel": "#8a9096", "grass": "#7f9a52",
                     "tan": "#c8a77a", "toga": "#efe6d2"}},
        },
    },
    # ---------------------------------------------------------------- Style 1B: Classic Minimalist, Dark
    "classic_dark": {
        "name": "Classic Dark", "spec": "style_1B", "example": "projects/stick_vd_classic_dark",
        "accept": "figures white and identical in every beat, no colour on the figure, violet / red / gold only with their meaning, a visible change every 2-3 s, documents = grey lines only, overlays 2-5 words <= 1 per ~8 s",
        "niche": "overthinking, anxiety, dark psychology, self-improvement",
        "voice": {"voice": "en-US-AriaNeural", "rate": "-4%"},
        "music": "dark ambient piano (72 bpm) -> drums + strings at the turn",
        "scene": {"dark": True, "bg": "#05030a", "ink": "#f2f2f2", "glow_amount": 0, "floor": False, "accent": "#7b6fd0",
                  "palette": {"violet": "#7b6fd0", "violet_line": "#5e5298", "red": "#c02d2d", "gold": "#f5b82e", "crowd": "#b6b5b6"},
                  "caption_style": "sub", "caption_font": "grotesk", "caption_color": "#ffffff", "caption_stroke": False, "caption_size": 60,
                  "caption_y": 1700, "ground": 1560},
        "chapter": {"font": "grotesk", "kicker_font": "grotesk", "color": "#f2f2f2", "kicker_color": "violet", "rule": "violet"},
        "beat": {"smooth": True},
        "fig": {"build": "classic", "hollow": True, "color": "#f2f2f2", "noface": True, "shadow": False, "lw": .034},
    },
    # ---------------------------------------------------------------- Style 1A: Classic Minimalist, Light
    "classic": {
        "name": "Classic Light", "spec": "style_1A", "example": "projects/stick_vd_classic",
        "accept": "black figures with filled heads, ONE red accent per shot, no text inside the picture, the metaphor fills the frame, captions small caps at the bottom",
        "niche": "psychology, philosophy, self-improvement explainers (one monumental metaphor per idea)",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-4%"},
        "music": "calm piano / ambient",
        "scene": {"bg": "#efefef", "ink": "#181818", "accent": "#d83233", "paper": {"vignette": .09, "mottle": .025}, "floor": False,
                  "caption_style": "sub", "caption_font": "condensed", "caption_color": "#181818", "caption_stroke": False,
                  "caption_size": 66, "caption_case": "upper", "caption_y": 1720, "ground": 1500},
        "chapter": {"font": "condensed", "kicker_font": "condensed", "color": "#181818", "kicker_color": "accent", "rule": "accent"},
        "beat": {"smooth": True},
        "fig": {"build": "classic", "fill": "ink", "noface": True, "lw": .034},
    },
    # ---------------------------------------------------------------- Style 4: Cozy Storytelling
    "cozy": {
        "name": "Cozy Story", "spec": "style_4", "example": "projects/stick_vd_cozy",
        "accept": "the figure stays white + navy (never coloured), coral only for alert fx, props keep their state (a phone put face down stays down), a new place / time jump announced by the light",
        "niche": "relatable everyday stories, habits, anxiety, growth, kids' English",
        "voice": {"voice": "en-US-JennyNeural", "rate": "-2%"},
        "music": "calm acoustic / gentle lo-fi (one motif)",
        "scene": {"bg": "#749593", "ink": "#20223d", "accent": "#dc5047", "floor": False, "light": 1, "item_in": "fade",
                  "caption_style": "pop", "caption_font": "nunito", "caption_weight": 800, "caption_color": "#20223d", "caption_stroke": "#ffffff",
                  "caption_size": 88, "caption_y": 1680, "ground": 1500},
        "chapter": {"font": "nunito", "weight": 900, "kicker_font": "nunito", "color": "#20223d", "kicker_color": "accent", "rule": "accent", "bg": "#efe8d8", "case": "none"},
        "beat": {"smooth": True},
        "fig": {"build": "cozy", "torso": "slim", "torso_fill": "#ffffff", "lw": .016, "ol": .0065, "color": "#20223d", "fill": "#fdfdfd",
                "hands": "dot", "feet": "round", "shade": "hatch", "fstyle": {"eyes": "oval", "catch": True, "freckles": True, "blush": True}},
    },
    # ---------------------------------------------------------------- Style 3: Prehistoric Sketch / Dark Comedy
    "prehistoric": {
        "name": "Prehistoric Comedy", "spec": "style_3", "example": "projects/stick_vd_prehistoric",
        "accept": "egg heads with heavy lids and pupils, spotted hides, the hand-drawn wobble on every line, dry comic pauses, hand-font subtitles, no modern objects unless they are the joke",
        "niche": "how-X-was-invented satire, prehistoric what-ifs, workplace fables, kids' stories",
        "voice": {"voice": "en-US-GuyNeural", "rate": "-2%"},
        "music": "tribal percussion / comedy (sparse, dry pauses before the punchline)",
        "scene": {"bg": "#cfa05c", "ink": "#120d09", "accent": "#f07a2a", "texture": "paper", "wobble": 1.4, "floor": False,
                  "caption_style": "sub", "caption_font": "hand", "caption_color": "#ffffff", "caption_stroke": "#120d09",
                  "caption_size": 58, "caption_y": 1690, "ground": 1480, "kicker_font": "marker"},
        "chapter": {"font": "marker", "kicker_font": "hand", "color": "#120d09", "kicker_color": "#7a3b0c", "rule": "accent"},
        "fig": {"build": "cave", "head_shape": "egg", "lw": .014, "ol": .009, "color": "#120d09", "fill": "#fdfdfd", "hands": "bare",
                "feet": "bare", "fstyle": {"eyes": "pupil", "lids": .45, "bags": True, "stubble": True, "brows": "thick"},
                "hair": {"kind": "messy", "color": "#1a1410"},
                "outfit": {"top": "hide", "bottom": "hide", "pattern": "spots", "c": {"top": "#be873b", "bottom": "#be873b", "spots": "#622d01"}}},
    },
    # ---------------------------------------------------------------- Style 2B: Cinematic journey (our own mascot colours)
    "journey": {
        "name": "Cinematic Journey", "spec": "style_2B", "example": "projects/stick_vd_journey",
        "accept": "the hero keeps beanie + tee + backpack in every beat, landscapes carry the mood (light at the payoff), glowing steps only on the turn, our mascot colours (never their red-beanie / yellow-tee mascot)",
        "niche": "motivation, personal growth, 'the path' stories",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-2%"},
        "music": "inspirational cinematic with a build",
        "scene": {"bg": "#88c3c6", "ink": "#050505", "accent": "#fbe3b0", "floor": False, "palette": {"light": "#fbe3b0"},
                  "caption_style": "pop", "caption_font": "anton", "caption_color": "#ffffff", "caption_stroke": "#000000",
                  "caption_size": 100, "caption_y": 1700, "ground": 1480},
        "chapter": {"font": "anton", "kicker_font": "anton", "color": "#ffffff", "stroke": "#050505", "kicker_color": "#050505", "rule": "light"},
        "beat": {"smooth": True},
        "fig": {"build": "journey", "lw": .02, "ol": .007, "color": "#050505", "fill": "#ffffff", "fstyle": {"eyes": "dot", "brows": "none"},
                "hands": "mitt", "feet": "boot", "hat": {"kind": "beanie", "color": "#2f6b4f"},
                "outfit": {"top": "tee", "bottom": "shorts", "c": {"top": "#efe3c2", "bottom": "#1a1a1a"}},
                "carry": [{"kind": "backpack", "color": "#a9763d"}]},
    },
    # ---------------------------------------------------------------- Library look 1 (2026-10-23, owner's reference #1, cloned with studio.stickclone; research
    # user_styles/old_world_sketch/research - the look only, never the reference's characters / text)
    "old_world_sketch": {'name': 'Old World Sketch', 'accept': 'thin black line figures with big white round heads, white pupil eyes (pupils looking), solid black mitten hands, no feet; flat sky-blue sky over flat brown soil with a hand horizon line above the feet; a flat yellow sun; every other beat a plain white card with ONE object, a red hand-written number or a black key word; a thick red brush X over what is wrong; hard cuts every 2-4 s, no captions', 'niche': "anthropology / history explainers, daily life in the past, 'what did people do before X' stories", 'voice': {'voice': 'en-US-AndrewNeural', 'rate': '-2%'}, 'music': 'light curious acoustic bed (soft plucks / marimba), low under the voice, no drums', 'scene': {'bg': '#ffffff', 'ink': '#141414', 'accent': '#d6213a', 'floor': False, 'caption_style': 'none', 'text_stroke': False, 'ground': 1450, 'cam_dy': 530, 'kicker_font': 'hand', 'palette': {'sky': '#8fc9dd', 'soil': '#99744a', 'sun': '#ecd726', 'red': '#d6213a', 'night_sky': '#271f5c', 'night_soil': '#7a4a1e', 'fire': '#f28c28', 'wood': '#7a5230', 'stone': '#9a9a96'}}, 'chapter': {'font': 'hand', 'kicker_font': 'hand', 'color': '#141414', 'kicker_color': 'accent', 'rule': 'accent', 'bg': '#ffffff', 'case': 'none'}, 'beat': {'smooth': True}, 'fig': {'build': 'std', 'head': 0.28, 'lw': 0.0105, 'ol': 0.0075, 'color': '#141414', 'fill': '#fdfdfd', 'hands': 'mitt', 'hand_k': 1.5, 'shadow': False, 'fstyle': {'eyes': 'pupil', 'size': 0.31, 'gap': 0.38}}, 'sets': 'flat_land (sky / soil / sun from the palette; {"night": true, "moon": {...}} for night) for every outdoor beat; "void" + "bg": "#ffffff" + "ground": false for the white cards', 'spec': 'library_1', 'example': 'projects/stick_clone_axen'},
    # ---------------------------------------------------------------- Library look 4 (2026-10-23, owner's reference #4, rebuilt - never their characters)
    "campaign": {
        "name": "Campaign History", "spec": "library_4", "example": "projects/stick_lib_campaign",
        "accept": "big round cream heads with a dark outline, side-view dot eyes + a short brow, hair or a period hat (bicorne / shako) on every figure, filled coat torsos with gold trim per role, white round hands, black boot feet, thin black stick legs, soft shadows under the feet, muted painted landscapes (hazy hill bands, gradient sky), slow 5-8 s shots, no captions",
        "niche": "military history, battles and campaigns, empires, 'how X won / lost' history stories",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-4%"},
        "music": "low orchestral strings / snare, cinematic under the voice",
        "scene": {"bg": "#e9e4d8", "ink": "#1b1a17", "accent": "#b8342c", "floor": False, "caption_style": "none", "text_stroke": "#1b1a17",
                  "ground": 1480, "cam_dy": 470, "kicker_font": "hand", "texture": None,
                  "palette": {"sky": "#5d93c9", "soil": "#8a6a43", "sun": "#f6efd2", "night_sky": "#1f2b3c", "night_soil": "#3a3b37",
                              "coat_blue": "#24365e", "coat_green": "#2f4a33", "coat_white": "#ebe6da", "gold": "#c9a24a", "red": "#b8342c"}},
        "chapter": {"font": "condensed", "kicker_font": "hand", "color": "#1b1a17", "kicker_color": "accent", "rule": "accent", "bg": "#e9e4d8"},
        "beat": {"smooth": True},
        "fig": {"build": "std", "head": .4, "lw": .016, "ol": .012, "color": "#1b1a17", "fill": "#f6ead8", "hands": "fist", "feet": "tallboot", "shade": "cel",
                "shadow": {"color": "rgba(20,20,20,.22)"}, "fstyle": {"eyes": "dot", "brows": "thick", "shift": .3, "gap": .2, "scale": 1.15},
                "hair": {"kind": "crop", "color": "#5a3d27"}, "outfit": {"top": "coat", "epaulettes": "small", "buttons": 5, "c": {"top": "#24365e", "collar": "#b8342c", "trim": "#d4ad4c"}}},
        "sets": "flat_land with a gradient sky (\"sky2\" #e3ecef over #5d93c9), 3 \"hills\" bands (blue-grey far #7f97ad, greens #4f6f45 / #3f5c3b), cream flat clouds (cloud_color #f3e6c4, cloud_flat .5, cloud_line 5); night: {\"night\": true}, no clouds. Props: tent, windmill, cannon (fire_t), clock, fog (morning banks in front of the hills). Figures BIG: h 950-1050; mix wide shots (zoom 1, \"road\" / \"river\" bands to the horizon, soldiers at three distances: crowd y ground-320 h 140, ground-150 h 330, ground h 700) with waist-up shots (cam zoom 1.4-1.7, y 780-810). Costumes per role: outfit top \"coat\" (+ epaulettes / belts cross / sash / star), bottom \"greatcoat\" for the commander; hats bicorne / shako",
    },
    # ---------------------------------------------------------------- Library look 5 (2026-10-23, owner's reference #5, a "what if" vector channel,
    # cloned with studio.stickclone from 4 of its videos - the look only, never its characters / text)
    "whatif": {
        "name": "What If Vector", "spec": "library_5", "example": "projects/stick_lib_whatif",
        "accept": "solid black round heads with two white oval eyes + small dark pupils, no outlines on the sets, thin black limbs, real clothes "
                  "(the hero ALWAYS in the yellow hoodie, doctors in white coats, suits, dresses), flat vector places with soft gradients, warm "
                  "window light and a vignette; one hero per video, side characters in muted colours; captions rare (bold caps, one accent word)",
        "niche": "'what if' hypotheticals (what if your IQ was 10x, what if you could never die), self-improvement stories, science what-ifs",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "+2%"},
        "music": "warm cinematic piano / soft synth pads, a lift on every turn",
        "scene": {"bg": "#2c2a4c", "ink": "#17161c", "accent": "#f2b62a", "floor": False, "light": 1, "item_in": "fade", "vignette": .5, "glow": True, "glow_amount": .22, "glow_blur": 22,
                  "caption_style": "pop", "caption_font": "anton", "caption_color": "#ffffff", "caption_stroke": "#17161c",
                  "caption_size": 76, "caption_y": 1680, "ground": 1500},
        "chapter": {"font": "anton", "kicker_font": "inter", "color": "#ffffff", "kicker_color": "accent", "rule": "accent", "bg": "#1d1c33"},
        "beat": {"smooth": True},
        "fig": {"build": "std", "head": .21, "lw": .012, "ol": .006, "color": "#17161c", "fill": "#17161c", "hands": "dot", "feet": "round", "shoe": "#f2b62a",
                "shadow": {"color": "rgba(10,8,20,.28)"}, "fstyle": {"eyes": "oval", "pupil_dot": True, "brows": "none", "scale": 1.2, "eye_k": 1.55},
                "outfit": {"top": "hoodie", "slim_sleeves": True, "c": {"top": "#f2b62a", "trim": "#fff4d6"}}},
        "sets": "vec_classroom, vec_city (time dusk | day | night, vp), vec_room_night (day: the calendar date), vec_hospital, vec_lab (science: screens + hologram), vec_stage (keynote: banner text, screen portal | chart, spotlights; add an audience prop LAST for the foreground crowd), props portal / audience / beam, vec_campus (time), vec_park - flat vector "
                "places; costumes per role on the cast cards: the hero = hoodie #f2b62a (default), doctor = outfit coat #f4f6f8 + bottom greatcoat, "
                "friends = hoodie / tee in muted teal #3f8f8f, coral #d9705f, navy #3c4f7a",
    },
    # ---------------------------------------------------------------- Library look 8 (2026-10-23, owner's reference #2, rebuilt - never their characters)
    "storytime": {
        "name": "Big-Eye Storytime", "spec": "library_2", "example": "projects/stick_lib_storytime",
        "accept": "huge white heads with tall black arch eyes on a lid line, thick solid black bodies (no hands, no feet), open D smiles, mostly white frames, a presenter + whiteboard beat for the topic, red only on the pointer / strike, lowercase hand-written words",
        "niche": "first-person storytime, school / work / life stories, funny 'that time I...' narrations",
        "voice": {"voice": "en-US-GuyNeural", "rate": "+4%"},
        "music": "playful light comedy (pizzicato / bouncy synth), quiet under the voice",
        "scene": {"bg": "#ffffff", "ink": "#0d0d0d", "accent": "#e0262b", "floor": False, "caption_style": "none", "text_stroke": False,
                  "ground": 1500, "cam_dy": 430, "kicker_font": "hand"},
        "chapter": {"font": "hand", "kicker_font": "hand", "color": "#0d0d0d", "kicker_color": "accent", "rule": "accent", "bg": "#ffffff", "case": "none"},
        "beat": {"smooth": True},
        "fig": {"build": "std", "head": .38, "lw": .05, "ol": .011, "color": "#0d0d0d", "fill": "#ffffff", "shadow": False,
                "fstyle": {"eyes": "tall", "size": .22, "tall": .9, "gap": .5, "shift": .05, "mouth": "open", "brows": "none"}},
    },
    # ---------------------------------------------------------------- Library look 9 (2026-10-23, owner's reference #3 = the compilation FORMAT, rebuilt)
    "chronicle": {
        "name": "Village Chronicle", "spec": "library_3", "example": "projects/stick_lib_chronicle",
        "accept": "a cream title strip on top naming the current entry, muted painted places (village, square, interiors) with dark brown outlines, thin-line figures with white heads and small dot eyes, period costume per role, white date / place titles with a dark outline at the top of a new place, giant-face reaction inserts",
        "niche": "history compilations, 'worst ways to ...', 'N strange laws / punishments / jobs' lists, dark-history storytelling",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-2%"},
        "music": "sparse medieval lute / low strings, a sting on each entry title",
        "scene": {"bg": "#fbf7dc", "ink": "#141414", "accent": "#e04b5a", "floor": False, "caption_style": "none", "text_stroke": "#2e2620",
                  "ground": 1480, "kicker_font": "hand", "texture": "grain",
                  "palette": {"page": "#fbf7dc", "title": "#ffffff", "outline": "#3a2d22", "blush": "#f08aa0", "linen": "#efe6d2", "wool": "#7a6a55"}},
        "chapter": {"font": "hand", "kicker_font": "hand", "color": "#141414", "kicker_color": "accent", "rule": "#141414", "bg": "#fbf7dc", "case": "none"},
        "beat": {"smooth": True},
        "fig": {"build": "std", "head": .27, "lw": .0085, "ol": .007, "color": "#141414", "fill": "#ffffff", "shadow": False,
                "fstyle": {"eyes": "dot", "brows": "none"}},
    },
    # ---------------------------------------------------------------- Style 2A: Minimal tech studio (our own mascot colours)
    "tech": {
        "name": "Tech Studio", "spec": "style_2A", "example": "projects/stick_vd_tech",
        "accept": "clean white studio, one green success accent, the light pen / glass / checks show the method step by step, our mascot colours (never their mascot)",
        "niche": "AI tools, tech products, tutorials, career / productivity methods",
        "voice": {"voice": "en-US-AndrewNeural", "rate": "-2%"},
        "music": "soft piano + ambient synth, strings at the resolution",
        "scene": {"bg": "#f4f5f8", "ink": "#111111", "accent": "#5fbb59", "floor": False,
                  "palette": {"cyan": "#63c1dc", "electric": "#2f8fd8", "success": "#5fbb59", "slate": "#1d2733"},
                  "caption_style": "sub", "caption_font": "jakarta", "caption_color": "#1d2733", "caption_stroke": False,
                  "caption_size": 62, "caption_y": 1720, "ground": 1450},
        "chapter": {"font": "jakarta", "kicker_font": "jakarta", "color": "#1d2733", "kicker_color": "success", "rule": "success", "case": "none"},
        "beat": {"smooth": True},
        "fig": {"build": "mascot", "lw": .015, "ol": .009, "color": "#111111", "fill": "#ffffff", "hands": "fist", "feet": "tick",
                "fstyle": {"eyes": "oval", "gap": .22, "brows": "none"}, "hat": {"kind": "beanie", "color": "#2b3f73"},
                "outfit": {"top": "tee", "c": {"top": "#ff7a59"}}, "shadow": {"color": "rgba(60,70,80,.14)"}},
    },
}


# ---------------------------------------------------------------- members' cloned looks (Stickman Studio "Clone a stickman channel's style")
# user_styles/<id>/theme.json = {"STICKMAN": {<a theme dict like the ones above>}} (or the dict itself), or theme.py with a STICKMAN dict;
# a scene names it with "theme": "<id>". Looked up in user_styles/<id>/ first, then library/style_pack/<id>/ (shared packs).
import json as _json, os as _os
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
_USER = {}


def _user_file(tid):
    for d in (_os.path.join(_ROOT, "user_styles"), _os.path.join(_ROOT, "library", "style_pack")):
        for fn in ("theme.json", "theme.py"):
            f = _os.path.join(d, str(tid), fn)
            if _os.path.exists(f):
                return f
    return None


def load_user(tid):
    """a member's cloned stickman look (theme dict) or None; theme.json first, theme.py (STICKMAN = {...}) second"""
    if not tid or not isinstance(tid, str) or not _os.path.basename(tid) == tid or tid in THEMES:
        return None
    f = _user_file(tid)
    if not f:
        return None
    mt = _os.path.getmtime(f)
    if tid in _USER and _USER[tid][0] == mt:
        return _USER[tid][1]
    try:
        if f.endswith(".json"):
            d = _json.load(open(f, encoding="utf-8-sig"))
        else:
            import importlib.util
            spec = importlib.util.spec_from_file_location(f"stick_user_{tid}", f)
            mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
            d = getattr(mod, "STICKMAN", None)
    except Exception as e:
        print(f"[stickman] WARNING the cloned look {tid} does not load: {e}")
        return None
    d = d.get("STICKMAN", d) if isinstance(d, dict) else None
    if not isinstance(d, dict) or not isinstance(d.get("scene"), dict):
        return None
    d = dict(d); d.setdefault("name", tid); d.setdefault("spec", "clone"); d.setdefault("niche", ""); d.setdefault("voice", {"voice": "en-US-AndrewNeural"})
    d.setdefault("music", "calm bed under the voice"); d["user"] = True
    _USER[tid] = (mt, d)
    return d


def get(tid):
    """a built-in theme or a member's cloned look (None for day / night / unknown)"""
    return THEMES.get(tid) or load_user(tid)


def user_themes():
    """{id: theme} of every cloned stickman look on this PC (user_styles/<id>/ with a STICKMAN theme)"""
    out = {}
    for d in (_os.path.join(_ROOT, "user_styles"), _os.path.join(_ROOT, "library", "style_pack")):
        if _os.path.isdir(d):
            for sid in sorted(_os.listdir(d)):
                if sid not in out and load_user(sid):
                    out[sid] = load_user(sid)
    return out


# Stickman Studio order (owner 2026-10-23): the owner's 4 reference looks first ("Inspired by" + the reference video, never affiliated),
# then the base director styles; members' cloned looks come after both (studio-side "My stickman styles").
LIBRARY = ["old_world_sketch", "storytime", "chronicle", "campaign", "whatif"]
BASE = ["classic", "classic_dark", "cozy", "history", "prehistoric", "journey", "tech"]
REFS = {"old_world_sketch": ("https://youtu.be/TQd2k1pEXp4", "What Did Ancient Humans Do all Day Before Jobs Existed?"),
        "storytime": ("https://youtu.be/3MX9hCraFzc", "Getting Suspended From School"),
        "chronicle": ("https://youtu.be/j7bgV2AgDEA", "1+ Hour Of The Worst Deaths In Medieval History"),
        "campaign": ("https://youtu.be/GUsWdw9zlzw", "How Napoleon broke two empires in one morning"),
        "whatif": ("https://youtu.be/ncziskWQbQA", "What if your IQ was 10x higher ?")}
for _k, (_u, _t) in REFS.items():
    THEMES[_k].update(ref_url=_u, ref_title=_t, group="library")
for _k in BASE:
    THEMES[_k]["group"] = "base"


def ordered():
    """[(id, theme)] in the Stickman Studio order: library looks 1-4, then the base styles, then anything else built in"""
    ks = LIBRARY + BASE + [k for k in THEMES if k not in LIBRARY + BASE]
    return [(k, THEMES[k]) for k in ks if k in THEMES]


def describe():
    """the theme list for `python -m studio.stickman themes`"""
    out = []
    for k, th in {**THEMES, **user_themes()}.items():
        sc, fig = th.get("scene", {}), th.get("fig", {})
        out.append(f"{k:13s} {th['name']} ({th['spec']}{', CLONED LOOK in user_styles/' + k if th.get('user') else ''}) - {th['niche']}")
        out.append(f"{'':13s} bg {sc.get('bg')}, ink {sc.get('ink')}, accent {sc.get('accent')}, captions {sc.get('caption_style')} / {sc.get('caption_font')}, "
                   f"figure build {fig.get('build')}, example {th.get('example')}")
        if th.get("eras"):
            out.append(f"{'':13s} eras: {', '.join(th['eras'])}")
        out.append(f"{'':13s} voice {th['voice']['voice']} {th['voice'].get('rate', '')}, music: {th['music']}")
        out.append(f"{'':13s} LOOK for: {th.get('accept', '')}")
    return chr(10).join(out)


# 16:9 long-form (V3.5, "aspect": "16:9"): the screen-space keys of a theme are 9:16 numbers; at 1920x1080 sentence subtitles sit on
# y 1000 at ~3/4 of the theme's size (a scene key still wins). Long-form uses subtitles by default (1-2 word pops are a Shorts look).
LAND = {"caption_style": "sub", "caption_y_sub": 1000, "caption_y_pop": 975, "sub_size": 46, "pop_size": 80, "scale": .75}


def _land(sc, user, th):
    if sc.get("aspect") != "16:9":
        return
    if "caption_style" not in user and sc.get("caption_style") != "none":      # a look without captions keeps none
        sc["caption_style"] = LAND["caption_style"]
    sub = sc.get("caption_style", "pop") == "sub"
    if "caption_y" not in user:
        sc["caption_y"] = LAND["caption_y_sub"] if sub else LAND["caption_y_pop"]
    if "caption_size" not in user:
        ts = (th or {}).get("scene", {}).get("caption_size")
        sc["caption_size"] = round(ts * LAND["scale"]) if ts and (th["scene"].get("caption_style") == "sub") == sub else (LAND["sub_size"] if sub else LAND["pop_size"])


def apply(sc):
    """merge the theme (+ era pack) defaults into the scene in place; returns the figure defaults (cast base)"""
    th = get(sc.get("theme"))
    user = set(sc)
    if not th:
        _land(sc, user, None)
        return {}
    for k, v in th.get("scene", {}).items():
        if k == "palette":
            sc["palette"] = {**v, **(sc.get("palette") or {})}
        else:
            sc.setdefault(k, v)
    era = (th.get("eras") or {}).get(sc.get("era"))
    if era:
        sc["palette"] = {**era.get("palette", {}), **(sc.get("palette") or {})}
        if era.get("kicker_font") and "kicker_font" not in user:
            sc["kicker_font"] = era["kicker_font"]
    v = sc.get("voice")
    if isinstance(v, dict) and v.get("text"):
        for k, val in th.get("voice", {}).items():
            v.setdefault(k, val)
    for b in sc.get("beats", []):
        for k, val in th.get("beat", {}).items():
            b.setdefault(k, val)
    if th.get("chapter"):                                          # the theme's chapter-card look (long-form; engine.js chapterCard)
        sc["chapter"] = {**th["chapter"], **(sc.get("chapter") or {})}
    _land(sc, user, th)
    return dict(th.get("fig", {}))
