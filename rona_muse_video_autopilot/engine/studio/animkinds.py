# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - what an animation IS: which template functions a member can pick, their kind / layout / name / parameters,
and which style's CSS they are drawn with (research/animation_builder/DESIGN.md 1.6, 2.1, 2.2).

  pickable(fn, style=None) -> bool     a (ctx, t0, dur) template on studio.motion a member may tick (EXCLUDE / transitions /
                                       captions / private modules / builder, engine, short-form and Animation Builder styles out)
  kind(fn) -> "maps" | "charts" | ...  ONE kind per animation (the page's chips / groups), KINDS order
  layout(fn) -> "over" | "full"        on the shot's footage or a full-screen beat (KIND hand table, else the code's stage guess)
  raw_kind(fn) -> "full-screen" | "overlay" | "transition" | "caption"
  name(fn, style=None) -> str          the card title (2-4 words): devices.json "name" > NAMES > the humanised function name
  desc(fn) -> str                      one line: DESC > the docstring's first sentence (<= 140 chars)
  tags(fn) -> [str]                    number, money, map, quote, title, list, photo, chart, timeline, label, compare, ...
  params(fn) -> [{"n", "req", "d"?}]   what the member gives it (after ctx, t0, dur)
  pics(fn) -> bool                     a REQUIRED picture parameter (plan_gemini._PICS, a map's "center" is a coordinate): "Console only"
  wraps(fn) -> "ft_stat" | None        a Reaper NICHE MATCH wrapper (its docstring starts "catalog <name> ...")
  mod_of(fn) -> "studio.motion" | "studio.motion_x" | "user:<sid>"   where the source function is found again
  module_theme(fn) -> theme id | None  the M.THEMES key whose value IS the defining module's THEME (identity); None for base templates
  owner(fn) -> theme id | "classic"    the style a function belongs to (module_theme, else the module name)
  bundle(style_theme, fn) -> [ids]     the CSS hf_build really renders it with: [the module's theme if it differs, the style's theme]
  inline(style_theme, fn) -> id        the theme whose palette maps the HTML / JS a call emits (the module's theme, else the style's)
  native(fn, style) -> bool            the function belongs to that style (its own module theme, a base template, or a function the
                                       style's own planner / TEMPLATES name AND whose classes its CSS restyles - Naval Power's red ft_*,
                                       gta_countdown's own gh_stamp); else a use of it is a BORROW of its owner (gh_stamp in Sunset
                                       Syllabus = gamehype:gh_stamp)

KIND, TAGS, DESC, _STAGE and the _kind / _tags / _desc / _params logic are lifted from the owner tool studio/tplcatalog.py (716-906,
untracked - never imported) so member PCs have them. Nothing heavy at import time: studio.motion / studio.styles are imported inside
the functions that need them.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import inspect, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# transitions, helpers and video-wide devices that share the (ctx, t0, dur) signature - never an animation to tick
EXCLUDE = {"smash", "whip", "dip", "flash_in", "data_stage", "watermark", "intro", "money_rain", "source_tag", "gh_word", "fc_grade",
           "centre_js", "exit_fade", "chars", "esc", "page", "demo", "font_css",
           "reaper_scene"}            # (RI phase 3: the scenes' interpreter - never a pick in a member's style nor public.json)
# picked under their OWN names (hf_build / plan_gemini key Top List logic on them) - never wrapped (DESIGN 5.3, G1)
KEEP_NAME = {"item_card", "teaser_strip"}
# private house styles (kept off GitHub): their functions never reach public.json (tplcatalog PRIVATE / _guard)
PRIVATE = re.compile(r"motion_signal|motion_dossier|motion_private_", re.I)
PRIVATE_THEMES = re.compile(r"^(signal\d*|dossier|private.*)$")
# the page's kind chips, in their priority order (an animation gets the FIRST that matches its tags)
KINDS = ("maps", "charts", "timelines", "numbers", "quotes", "compare", "documents", "photos", "callouts", "titles", "labels", "other")
_KIND_TAGS = (("maps", ("map",)), ("charts", ("chart",)), ("timelines", ("timeline",)), ("numbers", ("number", "money")),
              ("quotes", ("quote",)), ("compare", ("compare",)), ("documents", ("document", "social")), ("photos", ("photo", "footage")),
              ("callouts", ("callout",)), ("titles", ("title", "list", "text")), ("labels", ("label", "stamp")))
# pictures / clips hf_build never fills from the shot (plan_gemini._PICS, plan_gemini.py:250, minus "center": a map's coordinate)
_PICS = {"img_a", "img_b", "nodes", "imgs", "srcs", "photos", "images", "pics", "media"}
# short style prefixes dropped from a card name, and the word map that makes names readable
PREFIXES = ("ft_", "gh_", "cl_", "hd_", "fn_", "fc_", "fp_", "rm_", "wt_", "dp_", "pc_", "ad_")
WORDS = {"bignum": "big number", "numtag": "number tag", "routemap": "route map", "altchart": "altitude chart", "lowline": "low line",
         "doc": "document", "pip": "picture in picture", "num": "number", "pct": "percent", "vs": "versus", "img": "picture",
         "imgs": "pictures", "fx": "effect", "tl": "timeline", "lbl": "label", "kicker": "kicker line", "bg": "background"}
# card titles where the humanised function name says little (2-4 words; English data, the page shows it as written)
NAMES = {"ft_inset": "Framed clip", "ft_define": "Definition card", "ft_range": "Speed range chart", "ft_schematic": "Cut-away drawing",
         "ft_paper": "Case file page", "ft_question": "Big question", "ft_stat": "Before and after number", "ft_punch": "Punch line",
         "ft_note": "Note label", "ft_credit": "Footage credit", "ft_kicker": "Date kicker", "gh_stamp": "Proof stamp",
         "gh_zoom": "Zoom on a detail", "gh_spot": "Spot list", "gh_pip": "Picture card", "cl_tilt": "Tilted panel",
         "cl_tear": "Torn panel", "cl_full": "Full page panel", "cl_pair": "Panel pair", "cl_rank": "Rank card", "cl_sfx": "Comic sound word",
         "item_card": "List entry card", "teaser_strip": "Teaser strip", "typewriter_highlight": "Typed highlight",
         "big_stat_roll": "Big rolling number", "price_plate": "Price plate", "highlight_box": "Highlight box", "fill_bar": "Fill bar",
         "split_tag": "Split screen tag", "callouts": "Callout lines", "bubbles": "Two bubbles", "photo_caption": "Photo with caption",
         "spaced_title": "Spaced title", "chapter": "Chapter card", "lower_third": "Lower third", "list_panel": "List panel",
         "pill": "Pill label", "gauge_share": "Share gauge", "quote_blur": "Quote on blur", "title_card": "Cold open title"}

KIND = {  # hand-checked against the preview clips; templates not listed (add-ons, new ones) are guessed from their code (_kind)
    "highlight_box": "full-screen", "price_plate": "full-screen", "big_stat_roll": "full-screen", "typewriter_highlight": "full-screen",
    "spaced_title": "full-screen", "chapter": "full-screen", "photo_caption": "full-screen", "bubbles": "full-screen",
    "split_tag": "full-screen", "callouts": "full-screen", "fill_bar": "full-screen", "card_label": "full-screen",
    "foot_number": "full-screen", "step_title": "full-screen", "quote_blur": "full-screen", "article_page": "full-screen",
    "title_card": "full-screen", "spec_card": "full-screen", "stat_slam": "full-screen", "section_title": "full-screen",
    "press_clip": "full-screen", "quote_wall": "full-screen", "spec_bars": "full-screen", "post_card": "full-screen",
    "product_card": "full-screen", "news_title": "full-screen", "intro": "full-screen", "data_stage": "full-screen",
    "item_card": "full-screen", "teaser_strip": "full-screen", "split_grid": "full-screen", "paper_slides": "full-screen",
    "chapter_word": "full-screen", "evidence_panel": "full-screen", "twin_panel": "full-screen", "split_panel": "full-screen",
    "bar_chart": "full-screen", "region_map": "full-screen", "map_circle": "full-screen", "gold_counter": "full-screen",
    "stat_type": "full-screen", "polaroid": "full-screen", "card_carousel": "full-screen", "year_scrub": "full-screen",
    "cash_bar": "full-screen", "article_card": "full-screen", "country_map": "full-screen", "glass_stat": "full-screen",
    "multiplier_bars": "full-screen", "chapter_line": "full-screen", "photo_pair": "full-screen", "split_compare": "full-screen",
    "grid_board": "full-screen", "cutout_title": "full-screen", "gauge_share": "full-screen", "part_callouts": "full-screen",
    "arc_map": "full-screen", "type_statement": "full-screen", "ft_inset": "full-screen", "ft_chapter": "full-screen",
    "ft_quote": "full-screen", "ft_bignum": "full-screen", "ft_define": "full-screen", "ft_range": "full-screen",
    "ft_schematic": "full-screen", "ft_timeline": "full-screen", "ft_map": "full-screen", "ft_polaroids": "full-screen",
    "ft_paper": "full-screen", "ft_question": "full-screen", "ft_stat": "full-screen", "hd_clip": "full-screen", "hd_paper": "full-screen",
    "hd_frame": "full-screen", "hd_chapter": "full-screen", "hd_title": "full-screen", "cl_panel": "full-screen", "cl_full": "full-screen",
    "cl_pair": "full-screen", "cl_tilt": "full-screen", "cl_tear": "full-screen", "cl_title": "full-screen", "cl_rank": "full-screen",
    "gh_title": "full-screen", "gh_article": "full-screen", "gh_bars": "full-screen", "gh_post": "full-screen", "gh_legend": "full-screen",
    "gh_zoom": "full-screen", "gh_spot": "full-screen", "film_card": "full-screen", "split_pair": "full-screen", "versus": "full-screen",
    "ad_doc": "full-screen", "ad_date": "full-screen", "pc_calendar": "full-screen", "pc_headline": "full-screen",
    "pc_spotlight": "full-screen", "pc_draft": "full-screen", "pc_receipt": "full-screen", "pc_stamp_doc": "full-screen",
    "pc_close": "full-screen", "dp_wire": "full-screen", "dp_parallax": "full-screen", "dp_kinetic": "full-screen",
    "dp_row": "full-screen", "dp_vote": "full-screen", "dp_reel": "full-screen", "fc_room": "full-screen", "fc_full": "full-screen",
    "fn_footage": "full-screen", "fn_cutout": "full-screen", "fn_letter": "full-screen", "fn_headline": "full-screen",
    "fn_quote": "full-screen", "fp_shot": "full-screen", "fp_crestwall": "full-screen", "fp_score": "full-screen", "fp_fee": "full-screen",
    "fp_cards": "full-screen", "rm_chapter": "full-screen", "rm_attack": "full-screen", "rm_archive": "full-screen",
    "rm_document": "full-screen", "rm_targets": "full-screen", "wt_timeline": "full-screen", "wt_hero": "full-screen",
    "wt_map": "full-screen", "wt_person": "full-screen", "wt_document": "full-screen", "wt_fleet": "full-screen", "wt_stat": "full-screen",
    "wt_badge": "full-screen",
    "lower_third": "overlay", "list_panel": "overlay", "pill": "overlay", "id_tag": "overlay", "point_label": "overlay",
    "word_tag": "overlay", "price_pop": "overlay", "watermark": "overlay", "fact_box": "overlay", "source_tag": "overlay",
    "flag_badge": "overlay", "money_rain": "overlay", "count_roll": "overlay", "subject_tag": "overlay", "callout_label": "overlay",
    "orb_labels": "overlay", "name_lower": "overlay", "top_tag": "overlay", "quote_type": "overlay", "serif_title": "overlay",
    "big_percent": "overlay", "corner_tag": "overlay", "serif_kicker": "overlay", "pill_label": "overlay", "specimen_plaque": "overlay",
    "price_type": "overlay", "type_title": "overlay", "red_label": "overlay", "question_pill": "overlay", "spec_tag": "overlay",
    "compare_bars": "overlay", "ft_kicker": "overlay", "ft_punch": "overlay", "ft_note": "overlay", "ft_credit": "overlay",
    "hd_credit": "overlay", "hd_pill": "overlay", "hd_label": "overlay", "hd_circle": "overlay", "hd_quote": "overlay",
    "cl_caption": "overlay", "cl_badge": "overlay", "cl_sfx": "overlay", "gh_source": "overlay", "gh_arrow": "overlay", "stamp": "overlay",
    "fc_title": "overlay", "fc_lower": "overlay", "fc_grade": "overlay", "fn_gold": "overlay", "fn_stamp": "overlay", "fp_mark": "overlay",
    "fp_title": "overlay", "fp_stat": "overlay", "fp_stamp": "overlay", "fp_circle": "overlay", "fp_crest": "overlay",
    "fp_flags": "overlay", "gh_stamp": "overlay", "gh_pip": "full-screen",
    "smash": "transition", "whip": "transition", "flash_in": "transition", "dip": "transition", "hd_flash": "transition",
    "hd_tunnel": "transition", "hd_torn": "transition", "fn_flash": "transition", "fp_flash": "transition",
    "karaoke": "caption", "gh_word": "caption", "fc_subs": "caption",
}
TAGS = [("number", r"\b(counts?|counter|counting|stat|stats|numbers?|price|percent|value|values|fee|score|digits?|odometer|tally|tallies|multiplier)\b|bignum|numtag|_stat|stat_|price"),
        ("money", r"\b(money|cash|bills|price|fee|dollars?)\b|\$"),
        ("map", r"\b(map|maps|country|countries|globe|region|route|routes|arc|atlas)\b|_map|map_|routemap"), ("quote", r"quote"),
        ("title", r"\b(title|titles|chapter|kicker|headline|heading|statement|punch|slam|serif)\b|_title|title_|chapter"),
        ("list", r"\b(list|checklist|contents|legend|steps|bullets|countdown|ranking)\b|_list|_spot"),
        ("photo", r"\b(photo|photos|polaroids?|portrait|cut-out|cutout|image|picture|still|panel|panels|cover)\b"),
        ("chart", r"\b(chart|bars|bar|gauge|graph|axis|capsule)\b|_bars|bar_|altchart"),
        ("timeline", r"\b(timeline|year|years|calendar|date|dates|scrub|ruler)\b"),
        ("label", r"\b(label|labels|tag|pill|lower third|name|credit|badge|plaque|watermark|source)\b|_tag|_label|lower"),
        ("compare", r"\b(versus|compare|comparison|split|pair|twin|vs|side by side)\b"),
        ("document", r"\b(article|paper|document|page|letter|receipt|clipping|newspaper|news|teletype|draft|card|scan)\b"),
        ("footage", r"\b(clip|clips|footage|film|inset|shot|reel|tv|trailer)\b"),
        ("callout", r"\b(callouts?|arrow|circle|ring|rings|pointer|zoom|target|targets|leader)\b"),
        ("text", r"\b(types|typed|typewriter|type|word|words|letters|kinetic|caption|captions|subtitles|lettering|sentence)\b"),
        ("stamp", r"stamp"), ("social", r"\b(post|tweet|reddit|comment|subscribe)\b"),
        ("look", r"\b(grade|grain|vignette|stage|backdrop)\b")]
# "on the footage" says WHERE an overlay sits, not that it shows a clip: dropped before tagging (gh_stamp is a label, not a photo)
_WHERE = re.compile(r"\b(on|onto|over|across|under|above|beside|in a corner of|in the corner of|keeps playing|keeps the)\s+(the\s+)?"
                    r"(shot'?s?\s+)?(own\s+)?(footage|clip|shot)\b", re.I)
_STAGE = re.compile(r"ctx\.bg\(|_stage\(|_bgf?\(|_paper\(|_space\(|data_stage\(|_foot\(|_bgdim\(|_bgclip\(|blackbg|chbg|gridbg|halfA|"
                    r"class=\"[a-z0-9]*(stage|bg|paper|room|desk|space|full|topo|grid)[a-z0-9]*\"|inset:0;background")
DESC = {  # one-liners where the docstring is missing or starts with the parameter format (tplcatalog DESC)
    "quote_blur": "footage blurs and darkens; a short quote fades in large in the centre",
    "title_card": "cold-open title card: a footage card behind a big bracketed title and a small subtitle",
    "point_label": "numbered countdown point: a number badge + the point's short line along the bottom",
    "word_tag": "a product / brand / place word pops onto the footage on a tilted coloured tag",
    "post_card": "Reddit-style post card (sub, user, age, title, body, votes, comments) over the dimmed footage",
    "product_card": "product cut-out on a white card with its name and price",
    "news_title": "news headline over the footage: kicker + two title lines",
    "watermark": "small channel watermark in the corner for the whole video",
    "flash_in": "white flash on a cut",
    "hd_label": "small caps label lower-left on the footage",
    "fn_flash": "warm light flash on a cut",
    "card_label": "rounded rimmed footage cards pop in from big + blurred on the navy grid stage; labels blur in beside them and can change mid-shot",
    "article_page": "white article page; each paragraph's yellow / lilac highlight sweeps in, in order",
    "evidence_panel": "dark grid evidence panel: footage cards slide in from the right one after another, each with a caption pill",
    "bar_chart": "grid stage; bars grow one after another and their numbers count up",
    "spec_bars": "horizontal spec bars grow in order (scaled to the max), the highlighted one in orange, values counting",
    "gh_bars": "comparison bars grow one after another and count up to their values",
    "gh_legend": "sunset-city legend: symbol rows (title + one line) appear one by one",
    "rm_attack": "a red attack route draws across the wide map, plane / ship icons fly it, then the camera dives to a close map of the target",
    "ad_doc": "document camera gliding over one archive page with depth-of-field blur; scribbles, boxes, highlights, strikes and word pops land on the voice",
    "price_pop": "a price pops on the footage; a single number counts up (decimals kept), ranges just pop",
    "fc_room": "the footage plays on a retro CRT TV in a dim lamp-lit room: push-ins, channel flips, power off, screen fill",
    "gh_word": "one-word yellow captions from the voice-over words (small filler words skipped)",
    "karaoke": "wide-tracked caps statement bottom-centre; each word turns yellow when it is spoken",
    "fp_title": "huge bold italic words slammed on the voice (white / lime / yellow / red)",
    "fp_stat": "bold italic lime / yellow stat caption on a red brush stroke",
    "fp_score": "score card: stacked rows of a white crest box + a huge condensed number or word",
    "fp_cards": "split player cards: rounded cards side by side on a dark stage, footage / photo / our drawn badge on a club-coloured card",
    "fn_stamp": "red rubber stamps thump onto the frame on the voice",
    "fn_gold": "gold condensed caps assemble letter by letter on the voice with a light streak behind (optionally counting up)",
    "dp_kinetic": "the real document drifts blurred behind while the sentence types in on the voice; red-pen strike, handwritten word, slam",
    "fc_subs": "small white sentence-case subtitles at the bottom, timed to the voice",
    "callouts": "leader-line callouts pinned to points of a photo or cut-out",
    "hd_clip": "a real clip (news / podcast / interview) full frame with its own audio and caps captions from its transcript",
    "film_card": "one composed beat: the clip as a shadowed card on a white / black / split stage, caption + credit, optional stamp, number, checklist, red bar",
    "ft_range": "blueprint speed-range chart: outlined bars on an axis with the gap marked",
    "ft_map": "navy sea and grey land, highlighted countries in violet, place labels, a red range ring and a target circle",
    "ft_polaroids": "polaroids drop in tilted with handwritten captions over a blurred dark backdrop",
    "pc_receipt": "a paper receipt with a torn edge rises on dark paper and prints its rows on the voice; the total gets circled",
    "dp_vote": "the real document stands in 3D with a light sweep; vote tallies count up beside it and a stamp lands",
    "dp_row": "8 battleship silhouettes in a row with their names; the sunk ones turn red and a dot grid counts every life",
    "fn_cutout": "the player cut-out in a spotlight on black: coloured rim glow, a huge ghost word behind, name + kicker + tag",
    "fn_headline": "an online news article from an invented outlet: section tag, bold headline, byline, big photo, highlighted line",
    "rm_chapter": "chapter card on a dark sepia map with countries lit; a radar lens magnifies the middle and a deep-red wedge sweeps",
    "wt_map": "dark relief map tilted on the navy stage: lit countries glow, red dashed routes draw on, pins and a plane icon",
    "wt_stat": "a dashed stat bar rises on the glowing floor, a big number counts up with a red label and a grid of person icons",
    "country_map": "a country lit on a dark Blue Marble globe with a white rim; its name types in at the centre (pins optional)",
    "ft_inset": "the clip in a framed card over a blurred, darkened copy of itself; kicker top-left, handwritten note bottom-left",
    "fc_grade": "film grade over everything: grain, a soft breathing light, faint chromatic edges, fades from / to black",
    "fn_footage": "full-frame footage under the warm red-black grade, vignette and grain, slow push-in",
    "fp_shot": "one full-frame footage cut: contrasty black & white (or a colour -> B&W switch), punch-ins and shakes on the voice",
    "fp_fee": "transfer card: crest box -> crest box, then the fee counts up huge in yellow italic on a red brush stroke",
    "fp_flags": "round flag badges pop in a row, one per beat; all but one can drop out",
    "wt_timeline": "the glowing timeline ruler on the floor slides from one year to another; a big glowing year lands with a label",
    "wt_fleet": "a fleet of drawn battleship profiles on the glowing floor in two rows; the sunk ones turn red and sink",
    "wt_document": "tilted dark-blue document card in 3D; the key sentence lights word by word on the voice, a slam word lands",
    "wt_badge": "a big octagon flag badge with a glowing ring over the floor, a date plate, a headline with one red word, vote bars",
    "pc_headline": "a torn halftone photo on a big salmon sheet; a typeset newsprint clipping slides in and its headline slams on the voice",
    "pc_stamp_doc": "the torn document scan on cream between paper scraps; a typed kicker with a highlight, a table prints in, a stamp lands",
    "pc_close": "closing cream page: a torn duotone photo taped on the right over paper scraps; two serif lines and an underline",
    "pc_draft": "lined notebook paper between torn scraps; a handwritten header, typed lines, a red strike and an ink word, a circle",
    "pc_calendar": "a torn calendar sheet drops onto dark paper between paper scraps; the days print in and the date gets circled",
    "pc_spotlight": "a white-edged halftone cut-out rises into a warm spotlight on dotted black paper; kicker, name, note and tag",
}
# kinds the tag heuristic gets wrong (checked by eye; ONE kind per animation)
KIND_OF = {"gh_stamp": "labels", "stamp": "labels", "fn_stamp": "labels", "fp_stamp": "labels", "item_card": "photos",
           "teaser_strip": "photos", "polaroid": "photos", "ft_polaroids": "photos", "cl_panel": "photos", "cl_full": "photos",
           "cl_tilt": "photos", "cl_tear": "photos", "cl_pair": "compare", "versus": "compare", "split_pair": "compare",
           "ft_question": "titles", "chapter": "titles", "lower_third": "labels", "callouts": "callouts", "gh_zoom": "callouts",
           "gh_pip": "photos", "film_card": "photos", "ft_inset": "photos", "highlight_box": "titles", "typewriter_highlight": "titles"}

_SRC, _CLS, _THCLS = {}, {}, {}


# ------------------------------------------------------------------ helpers
def _M():
    m = sys.modules.get("studio.motion")
    if m is None:
        from studio import motion as m                   # noqa: F811 - only the index job / Save / tests get here
    return m


def _src(fn):
    k = id(fn)
    if k not in _SRC:
        try:
            _SRC[k] = inspect.getsource(fn)
        except (OSError, TypeError):
            _SRC[k] = ""
    return _SRC[k]


def _sig(fn):
    try:
        return inspect.signature(fn)
    except (TypeError, ValueError):
        return None


def _name(fn):
    return getattr(fn, "__name__", "") or ""


def _doc1(fn):
    """the docstring's first sentence, whitespace collapsed (a NICHE MATCH wrapper's "catalog <name> -> " lead dropped)"""
    d = " ".join((inspect.getdoc(fn) or "").strip().split("\n\n")[0].split())
    d = re.sub(r"^catalog\s+[a-z][a-z0-9_]*\s*(\([^)]*\))?\s*(->|:|-)?\s*", "", d)
    return d


def wraps(fn):
    """'ft_stat' for a Reaper NICHE MATCH wrapper (docstring "catalog ft_stat ..."), else None"""
    m = re.match(r"\s*catalog\s+([a-z][a-z0-9_]{1,60})\b", inspect.getdoc(fn) or "")
    return m.group(1) if m else None


def _style_prefix(fn):
    """'flight_probe_' for user_style_flight_probe's functions, '' for the built-in modules"""
    mod = getattr(fn, "__module__", "") or ""
    if mod.startswith("user_style_"):
        sid = mod[len("user_style_"):].removesuffix("__next")
        if _name(fn).startswith(sid + "_"):
            return sid + "_"
    return ""


def short(fn):
    """the function name minus its style prefix ('gta_countdown_versus' -> 'versus', 'flight_probe_ft_quote' -> 'ft_quote')"""
    n = _name(fn)
    p = _style_prefix(fn)
    return n[len(p):] if p and len(n) > len(p) else n


def _lookup(table, fn):
    """a hand table's entry for the function, its short name or the catalog function it wraps"""
    for k in (_name(fn), short(fn), wraps(fn)):
        if k and k in table:
            return table[k]
    return None


def _jsonable(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return repr(v)


# ------------------------------------------------------------------ what it is
def raw_kind(fn):
    """'full-screen' | 'overlay' | 'transition' | 'caption' (KIND hand table, else guessed from the code: tplcatalog _kind)"""
    k = _lookup(KIND, fn)
    if k:
        return k
    sig = _sig(fn)
    ps = list(sig.parameters) if sig else []
    if len(ps) > 1 and ps[1] == "t":
        return "transition"
    return "full-screen" if _STAGE.search(_src(fn)) else "overlay"


def layout(fn):
    """'full' (a full-screen beat: the template draws its own stage) | 'over' (it sits on the shot's own footage)"""
    return "full" if raw_kind(fn) == "full-screen" else "over"


def desc(fn):
    """one line: DESC > the docstring's first sentence (<= 140 chars) > the name"""
    d = _lookup(DESC, fn) or _doc1(fn)
    if len(d) > 140:
        cut = d[:140]
        d = cut[:cut.rindex(". ") + 1] if ". " in cut else cut.rsplit(" ", 1)[0].rstrip(",;:") + "..."
    d = d or short(fn).replace("_", " ")
    return d[:1].upper() + d[1:]


def tags(fn):
    """up to 5 of number / money / map / quote / title / list / photo / chart / timeline / label / compare / document / footage /
    callout / text / stamp / social / look (tplcatalog TAGS over the name + its one-line description)"""
    s = (short(fn).replace("_", " ") + " " + (wraps(fn) or "").replace("_", " ") + " " + _WHERE.sub(" ", desc(fn))).lower()
    out = [t for t, rx in TAGS if re.search(rx, s)]
    rk = raw_kind(fn)
    if rk in ("transition", "caption"):
        out = [rk] + [t for t in out if t != rk]
    return out[:5] or ["text"]


def _name_tags(fn):
    s = (short(fn).replace("_", " ") + " " + (wraps(fn) or "").replace("_", " ")).lower()
    return {t for t, rx in TAGS if re.search(rx, s)}


def kind(fn):
    """ONE kind per animation (KINDS): KIND_OF > the first of maps > charts > timelines > numbers > quotes > compare > documents >
    photos > callouts > titles > labels that the NAME's tags match (ft_chapter is a title, whatever its docstring counts) > the same
    over the name + description tags > other"""
    k = _lookup(KIND_OF, fn)
    if k:
        return k
    for tg in (_name_tags(fn), set(tags(fn))):
        k = next((k for k, want in _KIND_TAGS if tg & set(want)), None)
        if k:
            return k
    return "other"


def _humanise(s):
    s = s.lower()
    for p in PREFIXES:
        if s.startswith(p) and len(s) > len(p):
            s = s[len(p):]
            break
    words = [WORDS.get(w, w) for w in s.split("_") if w]
    t = " ".join(words).strip() or s
    return t[:1].upper() + t[1:]


def _devices_name(fn, style):
    """research/devices.json "name" of the member style's device drawn by this template (the precision protocol's own words)"""
    if not style:
        return None
    try:
        from studio import user_styles as U
        f = U.path(style, "research", "devices.json")
        if not os.path.isfile(f):
            return None
        for d in json.load(open(f, encoding="utf-8")).get("devices") or []:
            if isinstance(d, dict) and d.get("template") == _name(fn) and str(d.get("name") or "").strip():
                n = " ".join(str(d["name"]).split())[:40]
                return n[:1].upper() + n[1:]
    except Exception:
        return None
    return None


def name(fn, style=None):
    """the card title (2-4 words, English data): research/devices.json "name" (member styles) > NAMES > the humanised short name"""
    return _devices_name(fn, style) or _lookup(NAMES, fn) or _humanise(short(fn))


def params(fn):
    """[{"n": name, "req": bool, "d": default (JSON-able)?}] after (ctx, t0, dur); *args / **kw left out"""
    sig = _sig(fn)
    if not sig:
        return []
    out = []
    for i, (k, p) in enumerate(sig.parameters.items()):
        if i < 3 or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        e = {"n": k, "req": p.default is p.empty}
        if p.default is not p.empty:
            e["d"] = _jsonable(p.default)
        out.append(e)
    return out


def pics(fn):
    """a REQUIRED picture parameter nobody can give the automatic planner (plan_gemini._PICS; a map's "center" is a coordinate):
    the card says "Console only" - Claude in the console can place it"""
    text = set(getattr(fn, "text_params", ()) or ())      # (gta_guide_flow's "nodes" are labels: plannable - 2026-11-08 merge review)
    return bool(getattr(fn, "hand_only", False)) or any(p["req"] and p["n"] in _PICS and p["n"] not in text for p in params(fn))


# ------------------------------------------------------------------ whose it is
def mod_of(fn):
    """'studio.motion' / 'studio.motion_<x>' (built-in modules) / 'user:<sid>' (a pack, member or add-on style)"""
    mod = getattr(fn, "__module__", "") or ""
    if mod.startswith("user_style_"):
        return "user:" + mod[len("user_style_"):].removesuffix("__next")
    return mod


def module_theme(fn):
    """the M.THEMES key whose value IS the defining module's THEME (identity: motion_flighttest -> 'flighttest', never 'flightred';
    a pack / member style -> its id); None for a base studio.motion template or a module without a registered THEME"""
    mod = getattr(fn, "__module__", "") or ""
    if mod == "studio.motion":
        return None
    th = getattr(sys.modules.get(mod), "THEME", None)
    if th is None:
        return None
    M = sys.modules.get("studio.motion")
    themes = getattr(M, "THEMES", {}) if M else {}
    if mod.startswith("user_style_"):
        sid = mod[len("user_style_"):]
        if themes.get(sid) is th:
            return sid
    return next((tid for tid, t in themes.items() if t is th), None)


def owner(fn):
    """the theme id a function belongs to ('classic' = a base studio.motion template)"""
    mt = module_theme(fn)
    if mt:
        return mt
    mod = getattr(fn, "__module__", "") or ""
    if mod.startswith("user_style_"):
        return mod[len("user_style_"):].removesuffix("__next")
    if mod.startswith("studio.motion_"):
        return mod[len("studio.motion_"):]
    return "classic"


def _same_theme(a, b):
    M = sys.modules.get("studio.motion")
    themes = getattr(M, "THEMES", {}) if M else {}
    return a == b or (a in themes and b in themes and themes[a] is themes[b])


def bundle(style_theme, fn):
    """[theme ids] in the order hf_build._motion_css puts their CSS on the page: the defining module's theme when it is not the
    style's (a borrow - hf_build.borrow_theme), then the style's theme. Base templates: [style theme] ([] for 'classic')."""
    out = []
    mt = module_theme(fn)
    if mt and not (style_theme and _same_theme(mt, style_theme)):
        out.append(mt)
    if style_theme and style_theme != "classic":
        out.append(style_theme)
    return out


def inline(style_theme, fn):
    """the theme whose palette maps the HTML / JS a call emits: the defining module's theme, else the style's"""
    return module_theme(fn) or style_theme or "classic"


def classes_of(fn):
    """the CSS class names a template's own source writes (class="a b" / class='a'), f-string pieces left out"""
    k = id(fn)
    if k not in _CLS:
        out = set()
        for m in re.finditer(r"""class=\\?["']([^"'{}\\]+)""", _src(fn)):
            out |= {c for c in m.group(1).split() if re.fullmatch(r"[A-Za-z_][\w-]{1,40}", c)}
        _CLS[k] = out - {"clip", "tpl", "full", "media", "ch"}
    return _CLS[k]


def theme_classes(theme_id):
    """the class names a theme's CSS defines a rule for (cached per theme object)"""
    M = _M()
    th = M.THEMES.get(theme_id)
    if th is None:
        return set()
    k = (theme_id, id(th))
    if k not in _THCLS:
        try:
            css = th["css"]                               # a _LazyTheme computes it here (never .get(): no __missing__ there)
        except Exception:
            css = ""
        css = re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)
        _THCLS[k] = set(re.findall(r"\.([A-Za-z_][\w-]{1,40})(?=[^{}]*\{)", css))
    return _THCLS[k]


def _style_names(st):
    """every whole word of a style's OWN planner text (the GTA BORROWED DEVICES lines left out) + its TEMPLATES names"""
    pl = (st or {}).get("planner") or ""
    pl = pl.split("\n- BORROWED DEVICES")[0]
    names = set(re.findall(r"\b[a-z][a-z0-9_]{2,60}\b", pl))
    names |= set((st or {}).get("_templates") or ())
    return names


def native(fn, style):
    """does this function belong to that style (dict: a styles entry, optionally with "_templates"; or a theme id)? Its module theme
    is the style's theme, or it is a base template, or the style's own planner / TEMPLATES name it AND the style's CSS restyles its
    classes (Naval Power's red ft_*, Deep Dive's gold_counter, gta_countdown's own gh_stamp). Anything else is a borrow."""
    st = style if isinstance(style, dict) else {"theme": style, "id": style}
    theme = st.get("theme") or st.get("id")
    mod = getattr(fn, "__module__", "") or ""
    if mod == "studio.motion":
        return True
    mt = module_theme(fn)
    if mt and theme and _same_theme(mt, theme):
        return True
    if _name(fn) not in _style_names(st):
        return False
    own = classes_of(fn)
    return bool(own and own & theme_classes(theme))


_BT = []


def _builder_themes():
    """theme ids of builder / engine catalog styles (Viet Documentary: built by studio.hookdoc, never planned) - once per process"""
    if not _BT:
        try:
            from studio import styles as S
            _BT.append({s.get("theme") for s in S.STYLES if s.get("builder") or s.get("engine")})
        except Exception:
            return set()
    return _BT[0]


_REQ = {}


def _request(sid):
    """a style's request.json (mtime cached), {} when there is none"""
    try:
        from studio import user_styles as U
        f = U.path(sid, "request.json")
        mt = os.path.getmtime(f)
    except (OSError, Exception):
        return {}
    if _REQ.get(f, (None,))[0] != mt:
        try:
            _REQ[f] = (mt, json.load(open(f, encoding="utf-8")))
        except Exception:
            _REQ[f] = (mt, {})
    return _REQ[f][1]


def builder_style(sid):
    """True for an Animation Builder style (request.json "anim_builder") - never a source of animations"""
    return bool(_request(sid).get("anim_builder"))


def style_ok(st):
    """a style whose animations may be picked: long-form (no request "format" / CLIP / HEADCAST / STICKMAN), no builder / engine
    key, not private, not an Animation Builder style (st = a styles.available() entry or a style id)"""
    if isinstance(st, str):
        st = {"id": st, "theme": st}
    sid = st.get("id") or ""
    if st.get("builder") or st.get("engine") or PRIVATE_THEMES.match(sid) or PRIVATE_THEMES.match(st.get("theme") or ""):
        return False
    if st.get("private"):
        return False
    req = _request(sid) if sid and sid != "classic" else {}
    if req.get("anim_builder") or req.get("format") not in (None, "", "long") or req.get("status") not in (None, "ready"):
        return False
    return True


def pickable(fn, style=None, private_ok=False):
    """a template a member may tick: callable on studio.motion with (ctx, t0, dur, ...), not a helper / transition / caption /
    video-wide device (EXCLUDE), not from a private module, not a builder / engine / short-form / Animation Builder style's;
    style (an entry or id) = also check the style it is shown in; private_ok = the owner PC's own videos may list a private house
    style's animations (local only - never public.json)"""
    if not callable(fn):
        return False
    if getattr(fn, "_reap_borrowed", None):              # a Video Reaper style's borrowed catalog template (studio/reapborrow.py):
        return False                                     # the catalog's own key is that animation
    n = _name(fn)
    if not n or n.startswith("_") or n in EXCLUDE:
        return False
    sig = _sig(fn)
    if not sig or list(sig.parameters)[:3] != ["ctx", "t0", "dur"]:
        return False
    M = sys.modules.get("studio.motion")
    if M is not None and getattr(M, n, None) is not fn:  # a shadowed / unregistered function is not what a plan would call
        return False
    mod = getattr(fn, "__module__", "") or ""
    if PRIVATE.search(mod) and not private_ok:
        return False
    if raw_kind(fn) in ("transition", "caption"):
        return False
    own = owner(fn)
    if own in _builder_themes() or (PRIVATE_THEMES.match(own or "") and not private_ok):
        return False
    if mod.startswith("user_style_") and (builder_style(own) or mod.endswith("__next")):
        return False
    if mod.startswith("user_style_") and not style_ok(own):
        return False
    if style is not None and not style_ok(style):
        return False
    return True
