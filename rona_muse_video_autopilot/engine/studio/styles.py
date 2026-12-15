# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Style catalog: every editing style the tool can make, grouped by niche, with its preview reel.

A style = a motion theme (studio/motion*.py) + plan defaults + extra instructions for the shot planner.
The web app lists them (GET /api/styles) so users pick a niche -> format -> style before uploading a voice-over.
Styles whose theme module is not installed on this computer (private house styles) are hidden automatically.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_PLAN = {"motion": True, "cuts_only": True, "wipes": 0, "glitch": False, "burn_style": "leak", "burns": 3,
             "icons": False, "money_rain": False}

STYLES = [
    {
        "id": "hookdoc",
        "name": "Viet Documentary",
        "niche": "Mysteries / History / Science Deep Dives",
        "tagline": "The hardest niche on YouTube: cold cases, lost history and 'scientists finally solved it' stories, built around REAL news, podcast and interview clips.",
        "description": "A woven hook (real broadcast clip, narrator, clip, narrator...) where every clip is the evidence for the line just said, "
                       "interview bites mid-video only when they are the primary source, cold teal docudrama footage with a play-icon channel credit "
                       "on every shot, beige fact pills for dates and places, tan-paper chapter cards with a polaroid clip, torn-paper reveals and 2-4 panel frames.",
        "templates": ["Real clip + caps captions", "Play-icon source credit", "Woven hook", "Interview bite", "Fact pill", "Paper chapter card",
                      "Torn-paper reveal", "Panel frame", "Teal docudrama grade"],
        "formats": ["long"],
        "theme": "hookdoc",
        "preview": "styles/hookdoc.mp4",
        "poster": "styles/hookdoc.jpg",
        "example": "https://www.youtube.com/@TheUnbelievableTales/videos",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "3-5",
        "builder": "studio.hookdoc",
        "planner": """STYLE: VIET DOCUMENTARY (id hookdoc; built by Claude with python -m studio.hookdoc, NOT the automatic planner; read research/hookdoc/BREAKDOWN.md if present)
- Reference channels (study their hooks): youtube.com/@TheUnbelievableTales, youtube.com/@newDiscoveryofficial, youtube.com/@mindgaptv, youtu.be/swYRlK6HgtA
- Find the NEWS: 3-6 real clips about the subject (news segments, podcast, documentary interview, press conference) -> hookdoc clips.
- Weave the hook: clip - narrator - clip - narrator, each clip ONE sentence that the next narrator line continues (45-75 s).
- Mid-video: a clip only right after the narrator states a fact it is the primary source of (witness, expert, archive, official).
- Narration footage: whole films of the exact subject (rushes download + catalog), 3-5 s shots, credit on every shot,
  pills for every date / number / place, a paper chapter card every 3-5 min.
""",
    },
    {
        "id": "consumer",
        "name": "Consumer News",
        "niche": "Consumer & Retail News",
        "tagline": "Store news people actually watch: Costco, Walmart, Target, airlines, product changes.",
        "description": "First-hand phone footage from the store, vertical clips on a blurred fill, a numbered countdown, "
                       "product names and prices popping on the objects, Reddit post cards and zoom-blur topic changes.",
        "templates": ["Numbered point labels", "Word tags", "Price pops", "Reddit post card", "Product cutout card",
                      "News title", "Subscribe intro", "Zoom-smash transition", "Channel watermark"],
        "formats": ["long"],
        "theme": "consumer",
        "preview": "styles/consumer.mp4",
        "poster": "styles/consumer.jpg",
        "example": "https://youtu.be/bBPDIQIxfkc",
        "plan": {"burns": 0, "smash_every": 35},
        "shot_len": "2-4",
        "planner": """STYLE: CONSUMER NEWS (fast, first-hand store footage)
- Shots are SHORT: 2.5-4 seconds. Show exactly the object, sign, product, receipt, app screen or place the narrator names.
- Queries should find phone clips and Shorts filmed in the store: add words like "shorts", "in store", "pov", "tiktok"
  ("costco self checkout shorts", "costco hot dog pov"). Images: official signs, notices, store fronts, product photos.
- OVERLAYS for this style (use these instead of lower_third/stat/tag/list):
  {{"type":"point","at":..,"num":"<n>","text":"<=9 words","dur":3.5}}  when the narrator starts numbered point n of a countdown
  {{"type":"word","at":..,"text":"<=3 words","dur":2.4}}  a product, brand, place or person name the narrator says
  {{"type":"price","at":..,"text":"$1.50","dur":2.4}}  ONLY a price the narrator says, written exactly
- Templates (shot "template"; at most one every 60 s, never two in a row):
  {{"type":"news_title","line1":"<the story in <=5 words>","line2":"<<=5 words>","kicker":"<store or brand>"}} at the opening and at
  each new story
  {{"type":"product_card","name":"<product as named>","price":"<price as spoken, or empty>"}} on a product photo shot (kind image)
""",
    },
    {
        "id": "insolite",
        "name": "Top List",
        "niche": "Top 10 / Unusual Things",
        "tagline": "Top 10-20 countdowns of unusual things: vehicles, gadgets, inventions, places.",
        "description": "Footage-first countdown: a polaroid card for every entry, whip-blur cuts, yellow fact boxes, a source "
                       "tag on every clip, waving flags, money rain, crumpled-paper galleries, a sepia teaser and a split-grid cold open.",
        "templates": ["Polaroid item card", "Rank stamp", "Yellow fact box", "Source tags", "Waving flag", "Money rain",
                      "Paper gallery", "Sepia teaser strip", "Split grid", "Whip-blur cuts", "White flash"],
        "formats": ["long"],
        "theme": "insolite",
        "preview": "styles/insolite.mp4",
        "poster": "styles/insolite.jpg",
        "example": "https://youtu.be/g9ch8yHthP4",
        "plan": {"burns": 0, "credit_tags": True, "whip_every": 3},
        "shot_len": "2-4",
        "planner": """STYLE: TOP LIST (countdown of unusual things, footage-first)
- IMPORTANT: in this style a shot object MAY carry an extra key "template" (see below). Every list entry MUST get one item_card.
- Shots are SHORT: 2.5-4 seconds, real footage of the exact item named (its official video, reviews, test drives).
- When the narrator introduces a NEW LIST ENTRY (its name / "number N"), that shot is kind "image" with queries for a photo of
  that exact item, and gets "template": {{"type":"item_card","caption":"<item name, <=5 words>","rank":<N or omit>}}. Keep it 3-4 s.
- Right after the cold open (when the narrator says what the video is about), one shot may use
  "template": {{"type":"teaser_strip","imgs":"items"}} for 4-6 s.
- OVERLAYS for this style (use these instead of lower_third/stat/tag/list):
  {{"type":"fact","at":..,"text":"<=4 words: a spec, price, weight, speed or name the narrator says>","dur":2.8}}
  (a fact box quotes a hard fact the narrator says at that moment - a number, a date, a place or a proper name - never a summary
  or a mood line like "NO ONE STOOD THERE"; and only on a shot whose picture shows what it names: a person's name only over that
  person, a place only over that place. A shot whose picture is a stand-in gets no fact box.)
  {{"type":"flag","at":..,"country":"<ISO alpha-2 code, e.g. cn, si, jp>","dur":2.6}}  when a country is named
  {{"type":"money","at":..,"dur":3.0}}  only for a striking price, together with a fact box of that price
""",
    },
    {
        "id": "discovery",
        "name": "Discovery",
        "niche": "Industry / Energy / Resource Deep Dives",
        "tagline": "Investigative explainers on industry, energy, mining, shipping and infrastructure.",
        "description": "Footage-first deep dive: ~4 s clean cuts, numbers that roll like an odometer with a unit pill, one-word chapter cards "
                       "with a yellow rule, dark grid evidence panels with caption pills, subject tags, karaoke statements, bar charts and region maps.",
        "templates": ["Odometer numbers", "Chapter word", "Evidence panel", "Twin panel", "Split panel", "Subject tag", "Karaoke statement",
                      "Bar chart", "Region map"],
        "formats": ["long"],
        "theme": "discovery",
        "preview": "styles/discovery.mp4",
        "poster": "styles/discovery.jpg",
        "example": "https://youtu.be/M4nn0Uj2TMc",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "3-5",
        "planner": """STYLE: DISCOVERY (investigative industry / resource deep dive, footage-first)
- Shots 3-5 s, clean cuts, real footage of the exact thing named (aerials of facilities, close-ups of objects, archival, screens).
- OVERLAYS for this style (use these instead of lower_third/stat/tag/list):
  {{"type":"count","at":..,"value":"<number exactly as spoken, digits and commas only>","unit":"<1-2 words: DAYS, BARRELS, %, KILOMETRES>","dur":3.2}}
  {{"type":"subject","at":..,"text":"<place, company, field or machine named, <=4 words>","dur":3.5}}  when a new place/thing is introduced
  {{"type":"say","at":..,"text":"<a short punchy sentence the narrator says, copied exactly, <=8 words>","dur":3.5}}  max once per 90 s
- Every 60-90 s one shot may use "template": {{"type":"chapter_word","word":"<ONE word>","sub":"<the narrator's sentence>"}}
- One more template (at most once per 2 minutes, never two in a row):
  {{"type":"bar_chart","title":"<what is compared, <=5 words>","bars":[["<label>",<number>],["<label>",<number>]],"unit":"<unit>"}}
  when the narrator gives 2-5 numbers to compare (the numbers exactly as spoken)
""",
    },
    {
        "id": "documentary",
        "name": "Documentary",
        "niche": "Cinematic Documentary (resources, history, places)",
        "tagline": "Slow cinematic documentaries: warm aerials, elegant serif titles, gold counters, maps that circle the place.",
        "description": "Full-frame warm footage with slow pushes; serif titles, white callout labels with leader lines, violet glow orbs, "
                       "gold map circles with the place typing in, golden money counters, polaroid archive photos, card carousels, typed quotes.",
        "templates": ["Serif title", "Callout label", "Glow orbs", "Map circle", "Gold counter", "Stat + typed unit", "Polaroid", "Card carousel",
                      "Name lower third", "Top tag", "Typed quote", "Year scrub", "Cash bar", "Article card"],
        "formats": ["long"],
        "theme": "documentary",
        "preview": "styles/documentary.mp4",
        "poster": "styles/documentary.jpg",
        "example": "https://youtu.be/Q_rCQ6Okadg",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "6-10",
        "planner": """STYLE: DOCUMENTARY (cinematic, slow, warm)
- Shots 6-10 s, full-frame cinematic footage (aerials, golden hour, archival photos, lab / industry close-ups). A graphic every 20-40 s,
  VARIED: never the same template twice in a row, and a 10-minute video uses at least 6 different ones from the list below.
- Templates (shot "template", bg defaults to the shot's own footage):
  {{"type":"gold_counter","value":<number>,"prefix":"$"}} for a striking money figure
  {{"type":"stat_type","value":"<number>","unit":"<short unit words>"}} for a big quantity
  {{"type":"serif_title","title":"<chapter title, <=4 words>","sub":"<year or place>"}} at each new chapter (on footage)
  {{"type":"orb_labels","left":"<1-2 words>","right":"<1-2 words>"}} for a cause -> effect link
  {{"type":"quote_type","text":"<quote the narrator reads, with quotation marks>"}}
  {{"type":"polaroid"}} on archive photo shots (kind image)
  {{"type":"name_lower","name":"<a real person's name as spoken>","role":"<their role, 2-4 words>"}} the first time a person is named - only
  on a shot whose picture IS that person (their photo or footage of them); never over a landscape, an object or a stand-in
  {{"type":"top_tag","text":"<place or topic, 1-3 words>"}} when the story moves to a new place or subject (on footage)
  {{"type":"year_scrub","start_year":<year>,"end_year":<year>}} when the narrator jumps across years ("by 1998...", "twenty years later")
  {{"type":"cash_bar","value":<number>,"label":"<what grew, 1-3 words>","prefix":"$","suffix":"M|B|"}} money that grows or shrinks
  {{"type":"article_card","headline":"<the narrator's key sentence, <=10 words>","body":"<the next sentence, <=22 words>"}} for a
  turning-point statement - the narrator's own words only, never a made-up newspaper, quote or source
""",
    },
    {
        "id": "deepdive",
        "name": "Deep Dive",
        "niche": "In-Depth Discovery (resources, geopolitics, supply chains)",
        "tagline": "Long-form discovery deep dives: countries lighting up on a dark globe, glass number panels, timeline chapters, gold counters.",
        "description": "Full-frame aerials and macro shots (5-10 s) with dips to black between beats; countries lit on a dark satellite globe with "
                       "their names typing in, frosted glass number panels, timeline chapter titles, black data tags, light serif kickers, "
                       "gold money counters, value-multiplier bars, photo pairs, specimen plaques, callouts and article cards.",
        "templates": ["Country map", "Glass number panel", "Timeline chapter", "Data tags", "Serif kicker", "Big percent", "Gold counter",
                      "Stat + typed unit", "Multiplier bars", "Photo pair", "Centre pill", "Specimen plaque", "Callout label", "Article card"],
        "formats": ["long"],
        "theme": "deepdive",
        "preview": "styles/deepdive.mp4",
        "poster": "styles/deepdive.jpg",
        "example": "https://youtu.be/WLE1CZUr_Xs",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "dip_every": 9},
        "shot_len": "5-9",
        "planner": """STYLE: DEEP DIVE (long-form discovery: resources, geopolitics, supply chains)
- Shots 5-9 s, full-frame footage of the exact thing named: drone aerials of mines / plants / ports, macro shots of ores and materials,
  factories, ships, government buildings. A graphic every 15-30 s, always on the spoken words. Use "transition":"dip" on a new chapter.
- Templates (shot "template"; bg defaults to the shot's own footage):
  {{"type":"country_map","country":"<country name in English>","tint":"native|red"}} when a country is named for the first time
     (optional "pins":[[lon,lat,"City"]], "zoom_from":130 to fly in from a wider view)
  {{"type":"chapter_line","title":"<chapter title, 2-4 words>","left":"<start year>","right":"<end year>"}} at each new chapter (full screen)
  {{"type":"glass_stat","value":<number>,"label":"<what it counts, 2-5 words>"}} for a key figure
  {{"type":"gold_counter","value":<number>,"prefix":"$"}} for a striking money figure
  {{"type":"stat_type","value":"<number>","unit":"<short unit words>"}} for a quantity with its unit
  {{"type":"big_percent","value":<number>,"caption":"<what the share is of, <=7 words>"}} for a percentage
  {{"type":"corner_tag","text":"<2-5 word fact>","pos":"tr"}} or {{"type":"corner_tag","text":"<DATE • EVENT>","pos":"bl"}} on footage
  {{"type":"serif_kicker","text":"<short line, e.g. Operating since 2017>"}} on an establishing shot
  {{"type":"pill_label","text":"<2-4 word caption>"}} , {{"type":"callout_label","text":"<name of the thing shown>"}}
  {{"type":"multiplier_bars","title":"<Value multiplier: ...>","left":["<raw thing>",1],"right":["<processed thing>",<n>]}}
  {{"type":"article_card","headline":"<news headline>","body":"<1-2 sentence summary>"}} when a deal / event is reported
  {{"type":"photo_pair"}} on archive photo shots (kind image)
""",
    },
    {
        "id": "carinvest",
        "name": "Car Investigation",
        "niche": "China Cars / EV Industry Investigations",
        "tagline": "Car-industry investigations: typewriter titles, red editorial labels, teardown callouts, price gaps and market-share gauges.",
        "description": "Real review, factory, teardown and showroom footage with a typewriter + red editorial layer: prices typing in, red question "
                       "pills, red label strips, spec tags, black / dark-red split comparisons, warped-grid evidence boards, car cut-outs with titles, "
                       "compare bars, battery-style share gauges, part callouts and a world map with a red route arc.",
        "templates": ["Price type-in", "Typewriter title", "Red label", "Question pill", "Spec tag", "Split compare", "Grid board",
                      "Car title card", "Share gauge", "Compare bars", "Part callouts", "Route arc map", "Typed statement"],
        "formats": ["long"],
        "theme": "carinvest",
        "preview": "styles/carinvest.mp4",
        "poster": "styles/carinvest.jpg",
        "example": "https://youtu.be/A-FL3lLHX3U",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "3-5",
        "planner": """STYLE: CAR INVESTIGATION (car industry / Chinese EVs / prices, teardowns, tariffs)
- Shots 3-5 s, hard cuts, real footage of the exact car, factory, teardown, showroom, crash test or news page named.
- A graphic every 10-20 s, always on the spoken words:
  {{"type":"price_type","text":"<price exactly as spoken, e.g. £7,500>"}} on the car's footage
  {{"type":"type_title","text":"<2-5 word section title>","red":["<1 word to stress>"]}} at each new section (on the shot's footage)
  {{"type":"cutout_title","title":"<the car / model as named, <=4 words>","sub":"<maker or year>"}} on a photo shot (kind image) when a
  car is introduced (at most once per 2 minutes)
  {{"type":"question_pill","text":"<the question the narrator asks>"}}
  {{"type":"red_label","lines":["<line 1>","<line 2>"]}} for a strong claim or quote (<=6 words per line)
  {{"type":"spec_tag","text":"<model name or unit>","value":"<number, optional>"}} for a model name or a key spec
  {{"type":"split_compare","left":["media:<shot id>","<label>"],"right":["media:<shot id>","<label>"]}} for A vs B
  {{"type":"compare_bars","left":["<A — value>",<n>],"right":["<B — value>",<n>],"note":"<difference>"}} for weights / prices
  {{"type":"gauge_share","title":"<what the share is>","value":<percent>,"caption":"<where · when>"}}
  {{"type":"arc_map","start":[lon,lat,"<place>"],"end":[lon,lat,"<place>"]}} when a car / factory / shipment travels
  {{"type":"type_statement","text":"<a key sentence, <=10 words>"}} as a full-screen beat, max once per 2 min
""",
    },
    {
        "id": "flighttest",
        "name": "Flight Test",
        "niche": "Aviation / Aerospace / Defense Deep Dives",
        "tagline": "Aviation deep dives: teal-graded archive footage, framed clip cards, handwritten notes, navy blueprint charts and flight-test chapter cards.",
        "description": "Long-form aviation and defense explainers (X-planes, fighters, hypersonics, programs and contracts). Real archive and modern "
                       "footage under a cold teal grade with a heavy vignette, small mono date / place stamps, yellow condensed punch words, "
                       "handwritten notes (last line yellow), framed clip cards over a blurred copy of themselves, and navy blueprint stages for "
                       "chapter cards, speed-range charts, engine cut-aways, timelines, range-ring maps, quotes, big numbers and typed index cards.",
        "templates": ["Date stamp", "Punch word", "Handwritten note", "Framed clip card", "Flight-test chapter card", "Quote", "Big number",
                      "Definition", "Speed-range chart", "Engine cut-away", "Timeline", "Range-ring map", "Polaroids", "Index card", "Question", "Stat"],
        "formats": ["long"],
        "theme": "flighttest",
        "preview": "styles/flighttest.mp4",
        "poster": "styles/flighttest.jpg",
        "example": "https://www.youtube.com/channel/UCsrqK9yaOTbZ41ZZAMag-Bw",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "4-7",
        "planner": """STYLE: FLIGHT TEST (aviation / aerospace / defense deep dives: X-planes, fighters, bombers, hypersonics, engines, programs, contracts)
- Shots 4-7 s, hard cuts, real footage of the exact aircraft, engine, base, test, cockpit or person named (NASA / DoD archive is public domain).
- Every ~3rd shot is a framed clip card: {{"type":"ft_inset","kicker":"<AIRCRAFT · DETAIL, optional>","note":["<short note>","<optional 2nd line>"]}}
- On the shot's own footage, timed to the words:
  {{"type":"ft_kicker","text":"<DATE · PLACE>"}} on the opening shot and whenever the story jumps in time or place
  {{"type":"ft_punch","text":"<1-4 WORDS>"}} for a punch line ("EMPTY.", "A GAP", "NOT THE PAST · THE FUTURE?")
  {{"type":"ft_note","lines":["<white line>","<last line, shown yellow>"]}} handwritten key facts (<=6 words per line), every 15-25 s
- Full-screen beats (the template draws its own stage):
  {{"type":"ft_chapter","num":<n>,"title":"<chapter title>","stamp":"<year or 1 word>","channel":"<CHANNEL NAME>"}} at every chapter (4-6 per video)
  {{"type":"ft_quote","lines":["<quote line 1>","<line 2, yellow>"],"source":"<who · where>"}} for a real quote
  {{"type":"ft_bignum","value":<number>,"text":"<what it is>"}} for a striking number
  {{"type":"ft_define","term":"<technical term>","lines":["<plain explanation>","<2nd line>"]}} when a term is introduced
  {{"type":"ft_range","bars":[["<TECH · RANGE>",a,b],...],"gap":[a,b,"THE GAP"],"title":"<WHAT · SIMPLIFIED>","unit":"MACH","max_v":6}} for speed / range comparisons
  {{"type":"ft_schematic","core":"<CORE NAME>","bypass":"<what flows around it>","title":"<ENGINE · CUT-AWAY · SIMPLIFIED>"}} to explain an engine
  {{"type":"ft_timeline","points":[["<year>","<note>"],...]}} for 2-4 dated milestones
  {{"type":"ft_map","center":[lon,lat],"span":<deg>,"highlight":["<country>"],"places":[[lon,lat,"<NAME>","yellow|white"]],"ring":{{"lon":..,"lat":..,"km":..,"label":"<WEAPON · ~KM>","sub":"<note>"}},"target":{{"lon":..,"lat":..,"label":"<TARGET>","km":..}}}} for geography / ranges
  {{"type":"ft_polaroids","imgs":["media:<shot id>",...],"captions":["<caption>",...]}} for 2-3 related photos
  {{"type":"ft_paper","lines":["<NAME · ROLE>","<detail>","<quote>"],"stamp":"<2-4 WORDS>","head":"<FILE n · TOPIC>"}} for a person / document
  {{"type":"ft_question","text":"<the question the narrator asks>"}} before a big reveal
  {{"type":"ft_stat","a":0,"b":250,"unit":"<UNIT · CONTEXT>"}} for a from-to number
""",
    },
    {
        "id": "navalpower",
        "name": "Naval Power",
        "niche": "Navy / Military Power Deep Dives",
        "tagline": "Carriers, submarines, warships and the arms race: cold archive footage, red punch words, numbered index-card chapters and navy data stages.",
        "description": "Long-form military power explainers (supercarriers, fleets, shipyards, US vs China). The Flight Test device set with a red accent: "
                       "teal-graded footage with a heavy vignette, mono date / place stamps, red condensed punch words, handwritten notes, framed clip cards, "
                       "numbered index-card chapters, big red numbers, bar and range charts, timelines, range-ring maps, quotes and questions on a navy stage.",
        "templates": ["Date stamp", "Red punch word", "Handwritten note", "Framed clip card", "Index-card chapter", "Quote", "Big number",
                      "Definition", "Range chart", "Cut-away", "Timeline", "Range-ring map", "Polaroids", "Index card", "Question", "Stat"],
        "formats": ["long"],
        "theme": "flightred",
        "preview": "styles/navalpower.mp4",
        "poster": "styles/navalpower.jpg",
        "example": "https://youtu.be/lv1FX06eERA",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
        "shot_len": "4-7",
        "planner": "",
    },
    {
        "id": "gamehype",
        "name": "Game Hype",
        "niche": "Gaming News / Big Releases (GTA 6)",
        "tagline": "GTA 6 and big-release gaming videos: trailer footage plus real-world news, one-word captions and the proof on screen where it counts.",
        "description": "Built from the faceless channels winning the GTA 6 wave (a 2.5K-sub channel with 611K views). Fast 2.5-3.5 s cuts of official trailers "
                       "and screenshots, real-world news clips and articles as proof, yellow one-word captions, glowing statement titles, "
                       "highlighted article pages, comparison bars, social post cards on a blue stage, sunset-city legend cards and red pointer arrows.",
        "templates": ["One-word captions", "Detail zoom + red ring", "Trailer timecode bar", "Spotted checklist", "Glow statement title",
                      "Highlighted article", "Comparison bars", "Social post card", "Legend card", "Pointer arrow", "Source tag",
                      "Chapter card", "Leonida map + pins", "Proof stamp", "Launch countdown"],
        "formats": ["long"],
        "theme": "gamehype",
        "preview": "styles/gamehype.mp4",
        "poster": "styles/gamehype.jpg",
        "example": "https://youtu.be/UpNCw7eWOng",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "word_captions": True, "any_license": True},
        "shot_len": "2.5-3.5",
        "planner": """STYLE: GAME HYPE (gaming news / big releases like GTA 6; read research/gta6/BREAKDOWN.md if present)
- Hook: ONE huge checkable claim in the first sentence, 3-4 rapid real-world proofs, then the promise. List structure after that.
- Footage: official trailers, official screenshots and gameplay reveals of the game (download them WHOLE with studio.rushes, cut clean takes,
  crop letterbox bars), real-world news clips / articles / posts as proof, older games for comparisons only (tagged by themselves, at most
  ~20 % of the video, 3-7 s a block: OLDER GAMES below). Shots 2.5-3.5 s. Never use leaked builds.
- One-word captions run automatically (plan word_captions). Templates, timed to the words:
  {{"type":"gh_title","text":"<date or title>","sub":"<small line, optional>"}} only for a real title by design - a date (the
  release date), the video's own title, a chapter's name - over the shot's own footage (2026-11-15: never a narration line made
  into a card - a member's video showed "Most GTA 6 videos exaggerate from here on" as one)
  {{"type":"gh_article","outlet":"<site>","headline":"...","quote":"<the sentence>","highlight":"<part of it>","byline":"..."}} when a report is quoted
  {{"type":"gh_bars","rows":[["<label>",<value>],...],"unit":"H","title":"<what is compared>"}} for comparisons (hours, map size, sales)
  {{"type":"gh_post","handle":"<account>","name":"<display name>","text":"<the post>"}} for tweets / comments
  {{"type":"gh_legend","title":"<topic>","items":[["★","<title>","<one line>"],...]}} for mechanics / features lists (3-6 items)
  {{"type":"gh_arrow","x":<px>,"y":<px>,"label":"<2-3 words>"}} on footage to point at a detail
  {{"type":"gh_source","text":"<outlet>"}} on every real-world news clip
- "EVERYTHING YOU MISSED" videos (trailer breakdowns): build them like projects/gta_x/build.py (direct HyperFrames build): every detail the
  narrator names gets {{"type":"gh_zoom","img":"<still of the exact trailer frame>","x":<px>,"y":<px>,"zoom":2-3.5,"label":"<the detail>","tc":<trailer second>,"total":<trailer length>}}
  (freeze, push in, red ring, label, trailer timecode bar). FIND the detail in a full-size frame before placing the ring; never ring empty space.
  {{"type":"gh_spot","title":"<where · timecode>","items":[["<detail>","<note>"],...]}} for 3-5 details spotted in one shot.
  End on a cliffhanger line for Shorts / X clips.
- GTA 6 FARM videos (the request's notes start "GTA 6 FARM format ..."; studio/gta6.py, the gta6-farm skill .claude/skills/gta6-farm/SKILL.md):
  {{"type":"gh_chapter","n":<chapter number>,"title":"<2-5 words>","sub":"<optional small line>"}} at every chapter start of a chaptered
  format (Before You Play, Everything Confirmed, the Map, Systems) - drawn over the shot's own footage
  {{"type":"gh_map","pins":[["<place>",<x 0-1>,<y 0-1>],...],"title":"<LEONIDA or the region>","sub":"...","focus":<a pin's index, optional>}}
  for places and map talk; "vice_city", "grassrivers", "leonida_keys" are ready pins; a guessed position is said as a guess
  {{"type":"gh_stamp","kind":"confirmed|reported|rumour|leak|fake|spoilers","sub":"<the source, e.g. ROCKSTAR NEWSWIRE>"}} a hype
  accent, only where the line itself says it: CONFIRMED on a big official reveal it announces, RUMOUR / LEAK on the one rumour it
  names with who claims it, FAKE / SPOILERS where it says so - at most one every ~45 s, never one per claim, never on every list
  entry, never two shots in a row
  {{"type":"gh_countdown","days":<days to launch on the publish day>,"date":"November 19, 2026"}} once, before launch only
- HYPE FIRST (Rona 2026-11-10): viewers come to be hyped, not audited. The narration tells official facts plainly and with energy
  ("Rockstar just confirmed ...") and labels almost nothing - about one fact-check moment per 10 minutes, like the winning channels.
  The edit follows it: no proof label the line does not say (never a stamp or a grade claim by claim), and a rumour the line names is
  never shown as fact (its RUMOUR stamp's sub = who claims it).
- First 7 seconds: no violent shot or template (no killing, blood, a gun fired at a person, a body) - YouTube's 2026 ad rule; the
  thumbnail idea too. Footage from the GTA 6 pack first: python -m studio.gta6 place <slug> after the plan (the exact official moment
  or the member's own gameplay on every GTA line, the game's sound never used), then the normal fetch for the rest.
- Never a full-screen text card where footage should be (2026-11-15): every GTA line shows the official moment, a still of it or the
  member's own gameplay - a line the fetch finds nothing for gets the closest official moment by itself; a card (gh_chapter,
  gh_title) only where the line IS a title / chapter by design.
""",
    },
    {
        "id": "comiclore",
        "name": "Comic Lore",
        "niche": "Comic Book Lore / Origins & Rankings",
        "tagline": "Comic origins, power rankings and villain countdowns: real comic panels as cards on a pale comic-page collage, bold comic lettering.",
        "description": "Rebuilt from comic-explainer channels pulling 100-150K views per video. Comic panels, pages and covers shown as white-bordered cards "
                       "that drift on a pale collage of faded comic pages, full-screen splash panels that pan, panel pairs, 3D tilt and torn-paper reveals, "
                       "white comic lettering with a heavy black outline, statement cards, a chapter badge and #10-#1 ranking cards with cut-out characters.",
        "templates": ["Panel card", "Full-screen pan", "Panel pair", "3D tilt", "Torn reveal", "Statement card", "Ranking card", "Comic caption",
                      "Chapter badge", "Sound effect"],
        "formats": ["long"],
        "theme": "comiclore",
        "preview": "styles/comiclore.mp4",
        "poster": "styles/comiclore.jpg",
        "example": "https://youtu.be/ZuU--GnK4mc",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "motion": True, "any_license": True},
        "shot_len": "6-9",
        "planner": """STYLE: COMIC LORE (comic origins, character explainers, "the 10 deadliest ..." rankings; read research/fmt3/BREAKDOWN.md if present)
- Every shot is a template; the images are the comic panels, pages and covers of the exact issue / character / event the line names
  (scan sites, wikis, official previews; crop single panels with studio.cutout --crop or PIL). Shots 6-9 s, slow drift, no fast cuts.
- Templates, timed to the words:
  {{"type":"cl_panel","img":"<panel>","caption":"<NAME or 2-4 words, optional>","drift":"up|down|left|right"}} the default shot
  {{"type":"cl_full","img":"<wide panel / splash page>","pan":"right|left|up|down"}} for big moments
  {{"type":"cl_pair","img_a":"<panel>","img_b":"<panel>","caption":"..."}} when two characters / versions are compared
  {{"type":"cl_tilt","img":"..."}} on a scene change; {{"type":"cl_tear","img":"..."}} for a reveal
  {{"type":"cl_title","text":"<the narrator's sentence, <=10 words>"}} for a key statement or chapter title (no image)
  {{"type":"cl_rank","num":10,"cutout":"<transparent PNG of the character>","name":"<NAME>"}} at every ranking entry (make cut-outs with studio.cutout)
  overlays: {{"type":"cl_badge","img":"<cover of this chapter>","label":"<chapter>"}} on the first shot of each chapter (dur = the chapter),
  {{"type":"cl_caption","text":"<name / place / term>"}} when a name is first said, {{"type":"cl_sfx","word":"BOOM!"}} on impacts (max 1 per minute).
- Captions are names and terms only (2-5 words), never full sentences. Keep the narration calm and factual; credit artists/issues in the description.
""",
    },
    {
        "id": "movie",
        "name": "Movie Explainer",
        "niche": "Film Analysis / Movie Comparisons",
        "tagline": "Editorial film breakdowns: every clip a card on a white or black stage, stamps, numbers and checklists.",
        "description": "Clips sit as shadowed cards on white, black or split white|black stages, opening from a thin line; bold caps captions, "
                       "tiny tracked credits, chapter kickers, red rubber stamps, blue counted numbers, checklists, red bar labels, split pairs and a versus card.",
        "templates": ["Film card", "Chapter kicker", "Rubber stamp", "Side number", "Side card", "Checklist", "Red bar label", "Split pair", "Versus"],
        "formats": ["long"],
        "theme": "movie",
        "preview": "styles/movie.mp4",
        "poster": "styles/movie.jpg",
        "example": "https://youtu.be/0lyoWDUo2u0",
        "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False, "any_license": True},
        "shot_len": "3-6",
        "planner": """STYLE: MOVIE EXPLAINER (film analysis on card stages)
- EVERY shot uses "template": {{"type":"film_card","caption":"<2-5 word caps caption of what is on screen>","credit":"<CHARACTER · FILM, YEAR>",
  "stage":"white|black|split"}} (the clip itself is the shot's footage). Alternate stages; use split when the line contrasts two films.
- Optional keys on film_card: "chapter":"CHAPTER 2 · THE MACHINES" (first shot of a chapter), "stamp_text":"A LIE|PLANNED|REAL" (a twist),
  "number":"<value as spoken>","number_label":"<unit>", "checklist":["..",".."],"check_title":"..", "red_bar":"<short fact>".
- When two films are compared side by side: {{"type":"split_pair","left":["media:<id>","<caption>"],"right":["media:<id2>","<caption>"]}}.
""",
    },
]

_ft = next(x for x in STYLES if x["id"] == "flighttest")      # NAVAL POWER: the Flight Test planner, naval subjects
next(x for x in STYLES if x["id"] == "navalpower")["planner"] = _ft["planner"].replace(
    "STYLE: FLIGHT TEST (aviation / aerospace / defense deep dives: X-planes, fighters, bombers, hypersonics, engines, programs, contracts)",
    "STYLE: NAVAL POWER (navy / military power deep dives: carriers, submarines, destroyers, shipyards, fleets, US vs China; Flight Test devices, red accent)")

# Trending styles tab: rank = what members should build first right now (demand x RPM x how hard it is to copy). Edit freely.
TREND = {"hookdoc": (1, "Hardest niche", "Mystery / history / science deep dives: huge watch time and the highest bar. Real clips as proof, not stock."),
         "gamehype": (2, "Hot", "GTA 6 launches Nov 19: small faceless channels are getting 600K+ views right now. Trailer + real-world news."),
         "comiclore": (3, "Rising", "Comic lore explainers and villain rankings: 100-150K views per video, endless evergreen topics, easy to source."),
         "navalpower": (4, "Hot", "Navy and military power: carriers, subs, US vs China. Same blueprint look as Flight Test, red accent, huge RPM."),
         "flighttest": (5, "Hot", "Aviation and defense explainers: high RPM, fresh news every week."),
         "deepdive": (6, "Hot", "Resources and geopolitics: long watch time, advertisers love it."),
         "discovery": (7, "Rising", "Industry and energy investigations: evergreen and easy to source."),
         "carinvest": (8, "Rising", "China cars and EV industry: constant news, strong CTR."),
         "consumer": (9, "Steady", "Store and consumer news: fast to make, big daily views."),
         "documentary": (10, "Steady", "Cinematic resource and history docs."),
         "movie": (11, "Steady", "Film analysis and comparisons."),
         "insolite": (12, "Steady", "Top 10-20 countdowns of unusual things.")}

# ------------------------------------------------------------------ V3.5: STICKMAN long-form styles (old catalog requests only - new ones: Stickman Studio)
# One catalog card per drawn look (the director themes in studio/stickman/themes.py): each look has its own niche line, so the
# "check the style fits the niche" rule works per card, and each card can show its own preview - no new page UI needed. Built by
# Claude with python -m studio.stickman (16:9 long-form, rendered in parts), never the automatic shot planner.
STICKMAN_TAGS = {"classic": "Monumental black-and-white metaphors with one red accent: psychology and money-mind explainers.",
                 "classic_dark": "White line figures in a dark void, violet thoughts and red rejection: anxiety and dark psychology.",
                 "cozy": "Soft painted cafes, platforms and desks with a freckled hero: everyday habits and money stories.",
                 "history": "White-headed figures in era costume inside painted, sunlit places: history and daily life in the past.",
                 "prehistoric": "Egg-headed cave people on paper texture, dry comic pauses: how-X-was-invented satire.",
                 "journey": "A beanie-and-backpack hero on mountain paths with glowing steps: motivation and growth stories.",
                 "tech": "A clean white studio, a light pen and glass bridges: AI tools, productivity and career methods."}


def stickman_styles():
    """the Stickman catalog cards (V3.5): one per stickman theme, builder studio.stickman, 16:9 long-form"""
    from studio.stickman import themes as T
    out = []
    for t, th in T.THEMES.items():
        sid = "stickman_" + t
        out.append({
            "id": sid, "name": f"Stickman · {th['name']}", "niche": th["niche"][:1].upper() + th["niche"][1:],
            "tagline": STICKMAN_TAGS.get(t, th["niche"]),
            "description": "A drawn stick-figure explainer in 16:9: one beat per idea, the hero acts every line out, literal props for every "
                           "named thing, chapter cards in the look's own type, subtitles, a sound pass. Your voice-over (upload, script + "
                           "free voice, or your cloned voice) drives every beat.",
            "templates": ["Stick-figure hero", "Painted / line-art sets", "Literal props", "Chapter cards", "Number counters", "Thought discs",
                          "Camera push-ins", "Subtitles"],
            "formats": ["long"], "theme": "stickman", "engine": "stickman", "stickman_theme": t, "builder": "studio.stickman",
            "preview": f"styles/{sid}.mp4", "poster": f"styles/{sid}.jpg", "example": "", "plan": {}, "shot_len": "2-6",
            "planner": f"""STYLE: STICKMAN · {th['name']} (V3.5; id {sid}; built by Claude with python -m studio.stickman, NOT the automatic planner;
read the stickman skill (.claude/skills/stickman/SKILL.md) + the studio/stickman/__init__.py docstring; worked 16:9 examples:
projects/stick_long_demo_classic, stick_long_demo_cozy)
- projects/<slug>/scene.json: {{"theme": "{t}", "aspect": "16:9", "voice": {{"file": "<the request's audio, e.g. voice.mp3>"}} (words.json from
  studio.transcribe / studio.voices voiceover) or {{"audio": "<path>"}} (transcribed) or {{"text": <script>, "voice": options.voice}}, "beats": [...]}}.
- One beat per sentence / idea (a visible change every 2-3 s), a chapter card {{"chapter": {{"n": 1, "title": "..."}}}} every 1-3 min,
  overlays (text / numbers / counters) <= 1 per ~8 s, a literal prop for every named thing (check warns).
- 16:9 layout: zoom 1 shows world x -740..1820 (centre 540); figures h 700-820 with feet on the theme ground; text beside the figure
  (right third, x 1100-1500) or above the heads, never over a figure; captions are subtitles at the bottom.
- check -> snapshots -> RONA_NO_AUTO_SFX=1 python -m studio.stickman render projects/<slug> (parts of ~60 s, joined -> out/video.mp4)
  -> LOOK at a 1 fps sheet -> sound pass (or, when the request's SOUND block says Without sound effects: python -m studio.sounddesign
  auto <slug> projects/<slug>/out/video.mp4 --no-sfx) -> python -m app.status done <slug> <slug>/out/video_sd.mp4.
- Look rules: {th.get('accept', '')}""",
        })
    return out


FORMATS = [{"id": "long", "name": "Long-form video", "detail": "16:9 · 8-30 min · YouTube", "ready": True},
           {"id": "shorts", "name": "Shorts / Reels", "detail": "9:16 · under 60 s", "ready": False}]


def available():
    from studio import motion as M
    extra = []
    try:                                   # private house styles register their catalog entry next to their theme
        from studio.motion_signal import STYLE as _sig
        extra.append(_sig)
    except ImportError:
        pass
    try:
        from studio.motion_dossier import STYLE as _dsr
        extra.append(_dsr)
    except ImportError:
        pass
    import glob, importlib                 # other private house styles: studio/motion_private_<id>.py (git-ignored)
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_private_*.py"))):
        try:
            extra.append(importlib.import_module("studio." + os.path.basename(f)[:-3]).STYLE)
        except Exception as e:
            print("[private style]", os.path.basename(f), e)
    try:                                   # Video Reaper: members' own styles (user_styles/<id>/)
        from studio import user_styles
        user_styles.register(M)            # styles finished while the app runs appear without a restart
        extra += user_styles.entries()
    except Exception as e:
        print("[user_styles]", e)
    out = [s for s in STYLES + extra if s["theme"] in M.THEMES]
    # V3.5 stickman looks are no longer catalog cards: Stickman Studio (its own tab, app.stickman_req) replaced them. Old catalog
    # requests with style "stickman_<theme>" still load: app.status show reads stickman_styles() directly (stickman_style()).
    return [_with_borrow(s) for s in out]


# GTA 6 videos dig deeper with devices from the OTHER GTA styles (Rona, 2026-11-07: "we made a lot of cool animations - get a few
# here and there"; research/gta6_deeper/REPORT.md). A template named in a style's planner text is one the planner may use, and since
# 2026-11-07 hf_build puts a borrowed template's own CSS + fonts on the page (hf_build.borrow_theme) - before, it rendered unstyled.
# 2026-11-08 (research/gta_anim_study_1108/REPORT.md, 6 winning GTA 6 uploads): the new devices, each with its own limit (the ones
# "borrowed by all" in every GTA planner, the others only where GTA_BORROW_FOR says), the older-games / fan-project rules and the
# held-overlay line - every GTA planner gets them through _with_borrow (a line naming a template the style's own text already names
# is left out: its own line says more).
# 2026-11-10 HYPE FIRST (Rona: "the fact checker are making the videos boring" - the winners make ~1 fact-check moment per 10 min):
# a stamp / grade is a hype accent only where the line itself says it, at most one every ~45 s - never one per claim or per list item.
# 2026-11-22 the GTA UI devices (gta_ui_*, ported from the MIT library echris6/gta-components - THIRD_PARTY_NOTICES.md; no look of
# their own): each one's planner line lives in its own file (studio/gtaui/<what>.py PLANNER, in this block's format; BORROW_FOR = only
# some styles) and _with_borrow adds it at the end of the BORROWED DEVICES list below (_gta_ui) - nothing to edit here for a new one.
GTA_STYLES = ("gamehype", "gta_countdown", "gta_atlas", "gta_guide", "gta_reveal", "gta_doc", "gta_recap", "gta_briefing")
GTA_BORROW = """
- BORROWED DEVICES (other GTA styles' best devices - at most one every ~45 s unless its line gives its own limit, only where the line asks for exactly that; never two in a row):
  {{"type":"gh_zoom","x":<0-1920>,"y":<0-1080>,"label":"<the detail, 2-4 words>"}} on a trailer still or clip: it holds, then pushes in on the detail the line names
  {{"type":"gh_stamp","kind":"confirmed|reported|rumour"}} a hype accent, only where the line itself says it: CONFIRMED on a big official reveal it announces, RUMOUR on the one rumour it names with who claims it - never one per claim
  {{"type":"gta_countdown_ring","rings":[[<x>,<y>,<r>,"<LABEL = MEANING>","sun"]]}} to point at 1-3 details of the footage the line names
  {{"type":"gta_countdown_versus","line":"<2-5 words>"}} GTA 5 | GTA 6 split screen: on the GTA 6 shot right after the GTA 5 one
  {{"type":"gta_guide_card","label":"<what the picture shows, 2-5 words>"}} an official screenshot as a picture card over its own blurred copy
  {{"type":"gta_reveal_figure","value":<number>,"label":"<what it counts>","suffix":"<unit>"}} a record or number the narration says
  {{"type":"gta_doc_bars","rows":[["<label>",<value>],...],"title":"<what is compared>","unit":"<unit>"}} 2-4 values compared (years between games, sizes)
  {{"type":"polaroid"}} an older game's official picture or an archive photo
  {{"type":"gh_pip","label":"<what the picture shows, 2-5 words>"}} on an IMAGE shot (an official screenshot): the picture as a framed card over the previous shot's moving footage
  {{"type":"gta_guide_wanted","stars":<0-6 lit at the end>,"from_stars":<the start, optional>,"clues":[["camera","<the word it pops on>"],["witness","<word>"],...],"state":"search|lost|max"}} every wanted / police line (what the police know, a star gained or lost, the 6th star): our drawn wanted HUD, each clue on its word (camera, witness, clothes, face, car, plate, weapon, phone); its RECREATION chip comes by itself - at most one every ~2 min, never in the first 7 s
  {{"type":"gta_guide_meter","title":"<the system's name as said, 1-3 words>","kind":"scale|level|bars|gauge","steps":[[<0-1 or "max">,"<the word that moves it>"],...]}} a game system you can't see as a value (heat / reputation, a relationship, stamina, fuel), every step ON its word - at most one every ~3 min
  {{"type":"gta_guide_phone","app":"chat|feed|bank|map|tracker|radio|scanner","title":"<the app / contact as said>","events":[["<word>","in:<text>"],["<word>","out:<text>"],["<word>","seen"]]}} a phone, app, text or banking feature: the phone slides in over the blurred shot, each event on its word (texts: only words the narrator says) - at most one every ~3 min
  {{"type":"gta_reveal_cards","cards":[["media:<shot id>","<TAG · DETAIL>","<the word it lands on>"],...],"layout":"row|pair"}} 2-4 pictures the line names ("X, Y and Z") or a then | now pair, each ON its noun, every card tagged ("GTA 5 · 2013", "ROCKSTAR GAMES · SCREENSHOT") - hand plans only (it needs shot ids), at most one every ~30 s
  {{"type":"gta_countdown_cta","kind":"micro|full","at_word":"<like / subscribe, when the narrator says it>"}} a wordless like (micro, a 1.5 s+ shot) or like + subscribe + bell (full, 3.5 s+) clicked by a cursor, only on a neutral driving / skyline shot, never over a key visual or a proof - at most 3 a video: right before the first entry / part, once mid-video, once at the end
  {{"type":"gta_countdown_deck","items":["<entry / part title>",...],"title":"<the list title, 3-7 words>","mode":"deck|grid"}} the whole list in one 3-6 s shot: "deck" once in the hook on the line that promises it, "grid" + "stamp":"<verdict, 1-3 words>" once at the very end (the recap) - max 2 a video
  {{"type":"gta_atlas_radar","cops":[[<x>,<y>],...],"zone":[<x>,<y>,<r>],"escape":[[<x>,<y>],...],"steps":[["cones|escape|recolour|zone|dock","<its word>"],...]}} the police search area on our drawn radar (x / y 0-1 of the radar, the player at .5 .5), on a 5-10 s GTA 6 driving shot, each step on its word; its RECREATION chip comes by itself - at most 2 a video
  {{"type":"gta_reveal_recreate","what":"AS DESCRIBED BY <SOURCE>","grade":"confirmed|reported"}} a moment Rockstar described that no footage shows, over a Stickman Studio What If Vector render made first (Reveal Radar's planner text says how) - never real footage, never a leak or a rumour; hand plans only, max 2 a video
  {{"type":"gta_guide_flow","nodes":[["<label, 1-3 words>","<icon>","<its word>"],...],"kind":"flow|or|steps","states":[[<node number, 1 = the first>,"lock|lost|safe|gold|check|cross","<its word>"]]}} a process with a risk or an unlock (keep a stolen car, fence the loot), a rule with branches ("only if A or B": or), 2-4 nodes - at most one every ~4 min
  {{"type":"gta_recap_character","name":"<FULL NAME>","role":"<job, studio / outlet>"}} the person who said it, on a shot that shows them, at the first mention
- HELD OVERLAYS: the wanted HUD, meters, phones, flows, picture cards ("hold":1) and the like click stay on through the next 2-4 plain footage shots by themselves - leave those shots without a template (each showing what the line names).
- STAMPS (gh_stamp, gta_doc_stamp): add "slam":true,"ring":true (the quick slam + a thin ripple); gh_stamp "kind":"gone" = GONE IN GTA 6 on an "only in GTA 5" item the line says is gone, "size":"big" = a big stamp in an empty corner. HYPE FIRST (Rona 2026-11-10): a stamp is a hype accent, only where the line itself says it - CONFIRMED on a big official reveal it announces, RUMOUR on the one rumour it names with who claims it, GONE / SPOILERS where it says so - at most one every ~45 s, never one per claim, never on every item of a list or a part - except GONE IN GTA 6, one per entry of an only-in-GTA-5 list, as the winners do (it is a change, not a proof label).
- OLDER GAMES + FAN PROJECTS (GTA 5 / Online / San Andreas / RDR2 footage, fan-made maps):
  older-game footage only on the clause that names that game - how it was before, a then-vs-now, series history, an "only in GTA 5" list, a precedent; never under a GTA 6 line, never as filler
  in a GTA 6 video (not a whole-series recap or a history documentary - there the older games are the story): in the hook only as the "before" beat (7-12 s at most); all older games together at most ~20 % of the video, 3-7 s a block, one block per entry; the "before" plays on "in GTA 5 ...", the hard cut to GTA 6 lands on "in GTA 6 ..."
  a split screen only when both halves show the same action (each half tagged)
  footage in this order: the member's own capture of that game, then Rockstar's own uploads of it ("Grand Theft Auto V official trailer <the thing>", "Grand Theft Auto V Official Gameplay Video"), else a recreation in that game's colours carrying its tag (a drawn radar / HUD) or a labelled still card - never another creator's capture, a press-preview capture, a mod, a "GTA 6 in GTA 5" remake, AI or a leaked build
  every shot that is not GTA 6 gets its game tag by itself ("GTA 5 · ROCKSTAR GAMES", "GTA 5 · YOUR GAMEPLAY", "RECREATION · NOT REAL GAMEPLAY") - the voice naming the game is not enough, so never take it off
  a fan project (a fan-made Leonida map) only for what official material can't show (the whole map, distances), as a card or an inset with the shot key "fan":{{"name":"<the project>","what":"FAN MAP"}} (its FAN PROJECT · <project> · NOT ROCKSTAR tag comes by itself), said to be fan-made, its numbers said as the fans' own measurement in the narration's words (no RUMOUR label needed) - never as GTA 6 footage; our own Leonida map (Neon Atlas) first
  leaks: never shown, never recreated - a previewer's description becomes a recreation "AS DESCRIBED BY <outlet>" (its grade chip REPORTED)
"""
GTA_BORROW_FOR = {"gta_countdown_deck": ("gta_guide", "gta_reveal"), "gta_atlas_radar": ("gta_countdown", "gta_guide"),
                  "gta_reveal_recreate": ("gta_guide", "gta_countdown"), "gta_guide_flow": ("gta_countdown",)}   # (the rest: all of them)


def _gta_ui():
    """the GTA UI devices' planner lines and who borrows them (studio/gtaui/<what>.py PLANNER / BORROW_FOR, gathered by
    studio/motion_gtaui.py when it imports the package) -> ([(template, line)], {template: (style ids)}); ([], {}) when that module
    cannot load (a GTA planner text never breaks for it). Only the lines of the templates that are on now: a template's own `off`
    mark (a function returning why it is switched off, None once it is on - the end screen while studio/gtaui/endscreen.py
    ENDSCREEN_ON is False) is read at every call - _with_borrow runs on every available() / get(), so the GTA planners follow the
    switch at call time (BORROW_FOR as gathered)"""
    try:
        from studio import motion_gtaui as GU

        def on(n):
            mark = getattr(getattr(GU, n, None), "off", None)
            return not (callable(mark) and mark())
        return [(n, ln) for n, ln in GU.PLANNER if on(n)], dict(GU.BORROW_FOR)
    except Exception as e:                             # noqa: BLE001
        print("[gtaui]", e)
        return [], {}


def _with_borrow(s):
    """a GTA style's entry with the borrowed devices added to its planner text (a copy; once): the lines of templates its own text
    does not name yet (a device GTA_BORROW_FOR keeps for some styles only: just theirs), in the brace style of its own text (Reveal
    Radar writes single braces: _braces doubles the whole text then - a doubled block showed the planner {{"type": ...}}). The GTA UI
    devices' lines (_gta_ui: each device file's own PLANNER, its BORROW_FOR) go at the end of the BORROWED DEVICES list."""
    if s.get("id") not in GTA_STYLES or "BORROWED DEVICES" in (s.get("planner") or ""):
        return s
    own = s.get("planner") or ""
    ui, ui_for = _gta_ui()
    who = {**ui_for, **GTA_BORROW_FOR}

    def wanted(line):
        m = re.search(r'"type":"([a-z0-9_]+)"', line)
        if not m:
            return True
        name = m.group(1)
        return not re.search(r"\b" + re.escape(name) + r"\b", own) and s.get("id") in who.get(name, GTA_STYLES)
    rows = GTA_BORROW.strip("\n").splitlines()
    if ui:
        at = next((i for i, l in enumerate(rows) if l.startswith("- HELD OVERLAYS")), len(rows))
        rows[at:at] = [ln for _n, ln in ui]
    keep = "".join(l + "\n" for l in rows if wanted(l))
    if re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", own)):
        keep = keep.replace("{{", "{").replace("}}", "}")
    return {**s, "planner": own.rstrip("\n") + "\n" + keep}


def stickman_style(style_id):
    """an old Style catalog stickman request's entry (style "stickman_<theme>"), flag or not - its BUILDER block"""
    return next((s for s in stickman_styles() if s["id"] == style_id), None)


def get(style_id):
    for s in available():
        if s["id"] == style_id:
            return s
    return None


def _no_compose():
    """(RI 2b) the catalog styles the composer refuses (the commentary styles: built on the real work) - () while it is off"""
    try:
        from studio import flags as FL
        if not FL.reaper_style():
            return ()
        from studio import commentary as CM
        return set(CM.STYLES)
    except Exception:                                  # noqa: BLE001
        return ()


def public_view():
    out = []
    for s in available():
        d = {k: s[k] for k in ("id", "name", "niche", "tagline", "description", "templates", "formats", "example")}
        if s.get("preview_url") or s.get("user"):      # member styles + the built-in style pack serve their own preview
            d["preview"], d["poster"] = s.get("preview_url"), s.get("poster_url")
            if s.get("user"):
                d["user"] = True
        else:
            d["preview"] = "/static/" + s["preview"] if s.get("preview") and os.path.isfile(os.path.join(ROOT, "app", "static", s["preview"])) else None
            d["poster"] = "/static/" + s["poster"] if s.get("poster") and os.path.isfile(os.path.join(ROOT, "app", "static", s["poster"])) else None
        if s["id"] in TREND:
            d["rank"], d["heat"], d["why"] = TREND[s["id"]]
        if s.get("user") or s.get("private") or s.get("shared"):     # "My styles": reaped, shared with them, private house styles
            d["mine"] = True
        if s.get("composed"):                          # (RI 2b) Rona Studio built it from the niche: the REAPER · BETA badge
            d["composed"] = True
        if s["id"] in _no_compose():                   # (RI 2b, BETA: a style the composer refuses - HOME hides its tick; only
            d["no_compose"] = True                     #  while the feature is on: today's list byte for byte)
        if image_first_ok(s["id"], s):                 # (HOME shows the image-first tick for these only)
            d["image_first"] = True
        out.append(d)
    return {"styles": out, "formats": FORMATS}


# Image-first per request (Rona 2026-11-14, answer 3: "caprae first, opt-in per request"; 2026-11-16: "they can tick it on or
# off" -> every style; Smart finder stage 5.2): the HOME form's tick "Image-first: more photos, fewer clips" (options.image_first,
# OFF until the member ticks it) is offered for every style - a built-in one, a style pack, a member's own reaped style - except
# IMAGE_FIRST_NEVER (by id or theme) and GTA 6 (gta*: gameplay is the footage). caprae (the default theme, ref7's look) stays the
# reference. studio.plan_gemini.image_first reads the request's tick first. Not under the Smart finder's locks. The planner side
# (the IMAGE-FIRST prompt, IMAGE_RUN stills in a row) is on main since a8f72a2
IMAGE_FIRST_STYLES = ("caprae",)
IMAGE_FIRST_NEVER = ("hookdoc", "movie", "comiclore", "gamehype")   # Viet Documentary is built by hand (studio.hookdoc); a commentary
                                                                     # style's footage IS the work (trailers / panels / gameplay)


def image_first_ok(style_id, st=None):
    """may a request in this style ask for image-first (the HOME tick)? Every style except IMAGE_FIRST_NEVER (by id or theme) and
    GTA 6 (an id starting with "gta"); caprae (IMAGE_FIRST_STYLES) - the default theme - by name too"""
    if not style_id:
        return False
    sid = str(style_id)
    if sid.lower().startswith("gta") or sid in IMAGE_FIRST_NEVER:
        return False
    if sid in IMAGE_FIRST_STYLES:
        return True
    st = st if st is not None else get(sid)
    if not st:
        return False
    th = {st.get("theme"), (st.get("plan") or {}).get("theme")}
    return not (th & set(IMAGE_FIRST_NEVER)) and not any(str(x or "").lower().startswith("gta") for x in th)
