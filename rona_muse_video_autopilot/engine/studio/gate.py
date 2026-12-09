# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Footage gate: does this picture actually SHOW what the line says? (ideas from Orby AI by Cyber Junkie, rebuilt in Python)

  python -m studio.gate score <image|video> "<what it should show>" ["<other wording>" ...]
  python -m studio.gate lines <slug>          every shot of a project scored against its own queries -> likely misses first

1. Picture check (SigLIP, google/siglip-base-patch16-224, ~800 MB downloaded once, CPU ~0.5 s per frame, no key):
   probability that a frame is "a photo of <query>". Calibrated on 70 real shots (2026-10-18): below 0.01 the clip was almost
   always a line miss ("fuel gauge empty" -> a car, "pilot at the controls" -> a runway, "calendar pages" -> a city street); correct matches
   score 0.1-0.99. Night / dark / odd-angle shots can score low too, so a low score means "look at it", and fetch keeps the best
   rejected clip as a fallback instead of leaving the shot empty.
2. Title rules (no model): trailers, gameplay, interviews, podcasts, vlogs, video essays ("explained", "the truth about"), other
   channels' crash / news-event analysis videos (ANALYSIS: "Pilot Analysis", "Could Any Pilot Have Saved ...?", "Did It Break Apart
   ...?", "The Last 76 Seconds of ...", "7 New Details in ...", "What We Know", "They Blamed the Pilots" - never the news form "...
   leaves 9 dead", "New details emerge"; not in a commentary video, which has studio.commentary.NOT_WORK; every one of its phrases
   counts, one the line says excuses only itself), a namesake anime / manga upload ("Mecha Anime", "Season 2", "[EN SUB]"; ANIME,
   not in a commentary video), a TV show's / a YouTuber's own production ("(Full Episode)", "hosted by", "I Survived 24 Hours",
   "10 BEST ..."; SHOW), a subtitled upload ("[CC]", "subtitles", "legendado"; SUBS) and a game (GAMES) - none in a commentary
   video -, watermarked archive / stock-footage sellers' previews (channel_reason: Footage Farm, Motion Array ...; on any channel a
   title naming a stock site as its source - stock_reason: "... | Videohive", "Pond5 preview", an item number; news about the
   company passes - or a description linking its item page - STOCK_LINK, 2026-11-15), a broadcaster's
   or its show's title on someone else's channel (reupload_reason: a re-upload) or a description saying the uploader does not own it
   (reupload_desc_reason, read before any byte),
   AI / CGI / 3D renders, toys and scale models, merch, school material (lecture, student presentation, assignment, slides,
   powerpoint, semester ... in either number; "student", "presentation", "tutorial" alone only next to a second school cue - a
   school phrase, a course's chapter / module / week / exam / quiz, school / class / group N next to presentation / tutorial,
   or another of the three - they are in real news / event titles too) -> a reason; course codes ("DET30053", "ECE3204") are
   tried last (title_flag: the slide check decides - a 5-digit one is also a yard / locomotive / camera-file number), refused
   only next to chapter / topic / module / exam words. A word / code the line itself uses is allowed, singular or plural
   ("student protests" allows "Students protest"). A commentary video (studio.commentary: movie / comic / anime / game
   explainer, title_reason(work=True)): the work's trailers / teasers / gameplay / CGI / animation pass here, fan-made / concept
   / AI / Unreal Engine trailers, reactions, edits, reviews, essays and full movies / episodes are refused (fetch then keeps an
   official channel's upload first, then - 2026-11-17, the owner's decision - a clean upload of the work's scenes from any channel:
   studio.commentary.work_title / upload_why; a GTA 6 video official uploads only; MIN_MATCH_WORK for its clips: the picture
   check is off).
3. File checks: mostly black, a still image posing as video, black bars around a portrait clip; slide_reason: a presentation
   slide / document page (flat background + rows of letters + little motion - a member got a student's slide with names and
   student IDs for "power lines", 2026-10-24; a row of solid blobs of different brightness with wall between them - a
   building's lit windows, lamps - or a regular grid row lined up with the next one is not a line of letters) or a text-only
   screen in any of its frames (a "click the link below" end screen, a chapter list typed on black - 2026-11-15; kept only on a
   line - never the subject / its searches - about on-screen content, 3+ lines; in 1 of 3 frames: that moment's); slide_prob:
   SigLIP's second opinion on the same frames - logged as slide_p, and it refuses a clip by itself only when it is clearly a
   slide (p > SLIDE_P and far above the line's own score: no real clip and no made-up slide on this PC reached that, so today
   the pixel test decides), or a 3D render / architectural visualisation (RENDER_PROMPTS) unless the line is about a plan, a
   design, a model or a work's trailer (RENDER_LINE). slide_ban: a video refused as slides is left for the whole run when its
   title or SigLIP agrees (fetch: or when the pixel test refuses it at a 2nd moment); on the pixel test once it is tried last.
   overlay_reason: another creator's logo / watermark / ticker / captions burnt in (_mark, _captions, and _median_text on the 5
   frames' median - text in the middle of the frame, faint names, a credit in a clip with a cut, a credit bar in small print along
   a moving picture), or a line of letters along the top / bottom edge of a STILL picture (_still_text: a credit line, a label, a
   channel's mark); graphic_reason: a downloaded picture that is a logo / flat graphic, or a drawing / figure with text on a plain
   page. A line about text / screens / documents (DOC_WORDS) keeps them; a topic word that puts no text in the picture ("data
   center", "servers", "AI") does not (member report 2026-11-10).
Every rejection is written to projects/<slug>/rejected.jsonl (shot, source, reason) so a bad pick can be explained.
Turn the picture check off with RONA_NO_GATE=1 (e.g. a very slow PC); everything else keeps working without it.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, subprocess, sys, tempfile, threading, time

MIN_MATCH = 0.01            # below this the frame almost never shows the line (calibration above)
MIN_MATCH_WORK = 0.0        # footage of the work its title names (commentary videos): SigLIP does not know Doctor Doom (a
                            # post-credits scene of the right film scored 0.000) - so the picture check is OFF there: the title
                            # (the work's name words) + its channel decide (official first), the line check looks
NEAR_ZERO = 0.005           # two scores both under this are a tie, not an order (= fetch.LOW_MATCH: "shows nothing of the line") -
                            # footage round 3, gap 3: the soft-miss guard refused a photo on 0.000 < 0.001 and let 0.003 > 0.001
                            # through, noise both ways (soft_worse)
MODEL = "google/siglip-base-patch16-224"
_M, _LOCK = {}, threading.Lock()

ENTERTAINMENT = r"\b(trailer|teaser|gameplay|let'?s play|music video|official video|lyrics?|full movie|episode \d+|parody|meme|asmr)\b"
# a namesake TV work (member report 2026-11-10: "Snowball Earth" is also a 2026 mecha anime - "Snowball Earth is the UNDERRATED
# Mecha Anime Gem of 2026!" and TOHO's "[SNOWBALL EARTH] Season 2 Confirmed!" passed every title rule for a line about the ice age
# and were tried first; the member got "an anime clip with a Snowball Earth logo"). Not in a commentary video (work=True: an anime
# explainer's official uploads say "anime" / "Season 2"); a season NUMBER only (1-2 digits: "Hurricane season 2024" is footage)
ANIME = r"\b(?:anime|manga|mecha|season \d{1,2})\b|\[(?:en|eng) ?sub\]"
TALK = r"\b(interview|podcast|press conference|q ?& ?a|reacts?|reaction|vlog|livestream|live stream|webinar|lecture|keynote|panel|top \d+|ranking)\b"
ESSAY = (r"(\bexplained\b|\bthe truth about\b|\bwhat happened to\b|\bwhy .* (is|are|was|were)\b.*\?|\bdocumentary\b|\bvideo essay\b"
         # "Why Did Hitler Let Spain Stay Neutral?", "How Did ...?": a question title = a channel's essay (test 9, 2026-11-02)
         r"|^\s*(why|how) (did|do|does|didn'?t|doesn'?t)\b"
         # "Spain in WWII: The Neutral Country That Wasn't", "The Moment Britain Discovered...", "How Big is the Atlantic Actually?"
         r"|\bthat (wasn'?t|isn'?t|never was)\b|\bthe moment\b.{0,40}\b(discovered|realized|realised|knew|found out)\b"
         r"|\bhow big is\b|\bactually\?"
         # other faceless channels' hype explainers are their edit + voice-over, never our footage (test 7, 2026-11-02: "Japan's
         # New Flexible Solar Sheet Could Replace Solar Panels Forever", "...What's the Catch?" were taken as b-roll)
         r"|\bchanges? everything\b|\bforever\b|\bgame[- ]?changer\b|\bwhat'?s the catch\b|\bjust (replaced|changed|killed|ended)\b"
         r"|\bnew invention\b|\bshocked the world\b|\bnobody (is talking|expected)\b"
         # "How Modern Container Ports Work", "How Do Port Cranes Work So Accurately": an explainer channel's edit (burnt-in
         # subtitles, watermark, tilt-shift) - test 8, 2026-11-02, 4 of part 2's misses
         r"|\bhow\b.{0,40}\bwork(s|ing)?\b|\bthe fascinating process\b)")
# other channels' crash / news-event ANALYSIS videos (2026-11-07, a Learjet 60 crash: with all licences on for its named subject the
# first search hits a week after the crash were crash essays - "Learjet 60 Crash: What Was She Trying to Tell the Captain?", "Could Any
# Pilot Have Saved This Learjet 60?", "IMPOSSIBLE JOB? Is The ... Crash Site TOO Destroyed For The NTSB to Solve?", "7 New Details in
# Disturbing ...", "They Blamed the Pilots. The Real Story Is Worse."). A news / footage upload says what happened or what it shows
# ("... leaves 9 dead", "Witness video shows ...", "NTSB Media Briefing 1", "New details emerge in ...", "4K Learjet 60XR take off");
# an analysis channel analyses, teases, asks or judges. Not in a commentary video (title_reason work=True): studio.commentary.NOT_WORK
# has its own list there, and an official featurette may well ask "Who Is Doctor Doom?"
_PART = r"(?:(?<=[?!:|;–—] )|(?<=[?!:|;–—])|(?<= - )|(?<=\. ))"     # a new part of the title (after "?", ":", " - "...)
_SEP = r"(?:^|" + _PART + r")"                                                         # ...or the title's start
_YESNO = (r"(?:is|was|are|were|does|do|can|could|will|would|should|has|have|had) (?:it|this|that|the|a|an|they|he|she|we|you|there|any|"
          r"anyone|anybody|anything|someone|something|his|her|their|its)\b")
_EXPERT = r"(?:pilots?|experts?|investigators?|engineers?|analysts?|captains?|controllers?|instructors?|professors?|mechanics?|veterans?)"
# a yes / no question marks an essay only when it asks for a VERDICT ("Was the Learjet 60 Crash Preventable?", "Did It Break Apart
# Before Impact?"): a spotter's teaser is real footage ("Is This The Biggest Container Ship In The World? MSC Irina arriving",
# "Learjet 60 startup - can you hear that sound?", "Crosswind landing: did they make it?")
_VERDICT = (r"\b(?:crash\w*|accidents?|disasters?|caus\w+|fault\w*|errors?|blame\w*|preventable|avoid\w*|survivabl\w*|safe|mistakes?|"
            r"flaw\w*|defect\w*|sabotage\w*|cover[- ]?ups?|conspirac\w+|shot down|terror\w*|negligen\w*|guilty|murder\w*|fail\w*|doomed|"
            r"stall\w*|destroy\w*|solv\w*|ntsb|faa|investigat\w*|explod\w*|break\w* apart|broke apart|broke up|broken up)\b")
ANALYSIS = (
    # "Pilot Analysis", "Early Analysis:", "Analysis of the crash", "Analyzing the Learjet 60 crash", "Pilot Analyzes ...", "Experts Explain"
    r"(\b(?:pilots?'?|pilot's|crash|accident|incident|early|expert|full|deep|detailed|technical|in[- ]depth|frame[- ]by[- ]frame|"
    r"preliminary|initial|quick|instant|my|our|aviation|flight|atc) analysis\b|" + _SEP + r"analy(?:sis|[sz]ing)\b|\banalysis$"
    r"|\banalysis of (?:the|what|how|why|this|that|flight)\b|\b" + _EXPERT + r" (?:analy[sz]es|explains?|breaks? (?:it |this |that )?down)\b"
    # "Pilots Break It Down", "Breaking Down the ...", "Full Breakdown" (a car / truck / bus breakdown, a breakdown lane / truck is footage)
    r"|\bbreak(?:s|ing)? (?:it|this|that|them|everything) down\b|" + _SEP + r"breaking down\b"
    r"|(?<!car )(?<!truck )(?<!lorry )(?<!bus )(?<!van )(?<!vehicle )(?<!train )(?<!engine )(?<!tractor )(?<!motorway )(?<!highway )"
    r"(?<!roadside )\bbreakdown\b(?! (?:truck|lorry|lane|recovery|service|cover|assistance|van)\b)"
    # "What Brought Down the Palm Beach Learjet?", "What Happened", "What Went Wrong", "What Was She Trying to Tell the Captain?"
    r"|\bwhat (?:really |actually )?(?:happened|went wrong)\b|\bwhat (?:really |actually )?brought\b[^.?!]{0,40}?\bdown\b"
    r"|\bwhat (?:really |actually )?caused\b[^?]{0,60}\?|\bwhat (?:was|were|is|are) (?:[\w']+ ){1,4}?trying\b"
    r"|\bwhat we (?:know|knew|(?:still )?don'?t know)\b"
    # "Could Any Pilot Have Saved This Learjet 60?", "Did It Break Apart Before Impact?", "IMPOSSIBLE JOB? Is The ... Crash Site TOO
    # Destroyed For The NTSB to Solve?", "Was the Learjet 60 Crash Preventable?" (a verdict asked, at the start or after the hook)
    r"|\bcould (?!not )(?:[\w']+ ){1,3}have\b"
    r"|\bdid (?:it|they|he|she|this|that|the|anyone|someone|anything|something|its|their)\b(?=[^?]{0,80}" + _VERDICT + r")[^?]{0,80}\?"
    r"|" + _SEP + _YESNO + r"(?=[^?]{0,90}" + _VERDICT + r")[^?]{0,90}\?"
    # "The Last 76 Seconds of the Florida Learjet", "Final 90 Seconds", "Lear 60 Florida Crash: It Happened Before..."
    r"|\b(?:last|final) \d+ (?:seconds?|secs?|minutes?|mins?)\b|\b(?:it|this|that)(?: has|'s)? happened before\b"
    # "7 New Details in Disturbing Florida Learjet Crash", "5 Things You Missed" (a list opening the title or a new part of it - a model
    # number never: "Learjet 60 details and walkaround") - never the news form "New details emerge / released", "NTSB releases new details"
    r"|(?<!release )(?<!releases )(?<!released )(?<!reveal )(?<!reveals )(?<!revealed )(?<!share )(?<!shares )(?<!shared )(?<!gives )"
    r"(?<!provides )\bnew details\b(?! (?:emerge|released|revealed|surface)\w*)"
    r"|" + _SEP + r"(?:the |these |all )?\d+ (?:(?:new|more|shocking|disturbing|chilling|crazy|strange|hidden|key|big|major|little[- ]known|"
    r"unknown|surprising|important|crucial|terrifying|horrifying|alarming|worrying|insane|weird|bizarre) )?(?:details|things|facts|"
    r"reasons|mistakes|secrets|clues|questions|theories|revelations|takeaways|lessons|red flags|warning signs|cases)\b"
    # "They Blamed the Pilots. The Real Story Is Worse.", "... Deadly Mistake Was Worse Than We Thought!"
    r"|\bblamed (?:the|a|an|his|her|their|it)\b|\bworse than (?:we|you|anyone|everyone|they|i) (?:thought|think|imagined|expected|knew|"
    r"realized|realised|feared)\b|\bthe real (?:story|reason)\b"
    # the same night's searches again (2026-11-08 review: 15 analysis titles still passed): "Inside the Final Minutes Before the
    # Learjet 60 Crash", "We're Out of Time! Inside the Florida Learjet Crash", "Understanding the Learjet Crash in Palm Beach",
    # "... Plane Crash- Everything we know so far", "Learjet crash: what the tail pieces tell us", "...: The Evidence Investigators
    # Are Examining", "...: Why Wing Icing Matters", "...: The Deadliest Mistake You Didn't Know About!", "Why Learjet 60 Elevator
    # Broke Mid-Flight, Why It Nosedived", "10 Learjet Accidents Compared", "Learjet Accidents: 10 Cases, ...", and the same titles
    # in German / Spanish / French / Dutch ("Die Letzten 77 Sekunden vom Florida Learjet 60") - never the news / footage forms
    # ("Inside the cockpit", "Learjet 60 crash site", "NTSB Reveals Key Evidence", "These were the final seconds of the Learjet")
    r"|\binside\s+the\s+(?:final|last)\s+(?:\d+\s+)?(?:minutes?|moments?|seconds?|hours?)\b"
    r"|" + _SEP + r"inside\s+the\s+(?:[\w'.-]+\s+){0,5}?(?:crash|accident|disaster|tragedy)(?=\s*(?:$|[|?!:.(]))"
    r"|" + _SEP + r"understanding\s+(?:the|why|how|what)\b|\beverything\s+(?:we|you)\s+(?:know|knew|need to know)\b"
    r"|\bwhat\s+(?:the|these|this|those|its|their)\s+(?:[\w'-]+\s+){0,4}?tells?\s+us\b"
    r"|" + _SEP + r"the (?:new |key |hidden |real |crucial )?evidence\b|\bwhy\b[^?|:]{0,60}?\bmatters?\b"
    r"|\b(?:deadliest|fatal) mistakes?\b|\b(?:you|we) (?:didn'?t|did not|don'?t|never) know (?:about )?(?:this|that|it|about)\b"
    r"|\bwhy (?:[\w'-]+ ){0,5}?(?:broke|crashed|failed|nose-?dived|dived|dove|fell|exploded|stalled|disintegrated|went down|"
    r"lost control|survived)\b"
    r"|\b(?:accidents|crashes|disasters|incidents|cases) compared\b"
    r"|\b(?:die )?letzten \d+ (?:sekunden|minuten)\b|\b(?:los )?[uú]ltimos \d+ (?:segundos|minutos)\b"
    r"|\b(?:les )?derni[eè]res \d+ (?:secondes|minutes)\b|\blaatste \d+ (?:seconden|minuten)\b)")
SYNTHETIC = r"\b(ai[- ]generated|ai art|midjourney|stable diffusion|sora|runway gen|cgi|3d render|3d animation|blender|unreal engine|animation|animated|cartoon|vector|illustration|simulator|flight sim|dcs|digital combat simulator|mission editor|war thunder|il-?2 sturmovik|msfs|arma ?[234]|world of warplanes)\b"
# (dcs / war thunder ...: test 10's "DCS: Mission Editor - Bomber formation" and game renders passed as bomber footage)
MODELS = r"\b(scale model|rc (boat|car|plane|ship)|lego|toy|diorama|miniature|unboxing|review of|haul)\b"
# a TV show's / a YouTuber's own production, never b-roll (footage round 3, gap 11 - the shark sample: "Shark Week: Air Jaws (Full
# Episode)", "... | Hosted by <host>", "I Survived 24 Hours With Great White Sharks", "10 BEST Great White Shark Moments"): a list
# opening the title or a new part of it only ("Learjet 60 best landing", "Best of Great White Sharks 4K" stay). Never "with <Name>"
# ("Swimming With Great White Sharks 4K" is footage) nor "full documentary" (ESSAY has "documentary")
SHOW = (r"\bfull episodes?\b|\bhosted by\b|\bi (?:survived|spent)\b[^|:?!]{0,40}?\b\d+ (?:hours?|days?|nights?)\b"
        r"|" + _SEP + r"(?:the |my |our )?\d{1,3} best\b")
SUBS = r"\[\s*cc\s*\]|\bsubtitles?\b|\bsubtitled\b|\blegendad[oa]s?\b"      # an upload with subtitles (gap 11: burnt in as often as not)
# games (gap 11: "Hungry Shark World - Megalodon", "Feed and Grow Fish" for a great-white line) - a name that is also plain English
# only in its FULL game form: "hungry shark" / "feed and grow" / "animal crossing" / "ark survival" are a shark at the boat, a
# caterpillar's timelapse, a wildlife overpass ("Hungry shark eats tuna off the line 4K", "How baby sharks feed and grow", "Animal
# crossing at the Banff overpass" - footage); "Stranded Deep" not at all ("Hikers stranded deep in the Grand Canyon"). A bare game
# name like these, a "... Simulator" (SYNTHETIC's) and an ambiguous one (Maneater, Depth, The Isle, Raft) are left to ENTERTAINMENT's
# gameplay / let's play
GAMES = (r"\b(hungry shark (?:world|evolution|evo|heroes)|feed and grow:? fish|ark:? survival (?:evolved|ascended)|ark ascended|"
         r"subnautica|roblox|minecraft|fortnite|jurassic world evolution|planet zoo|zoo tycoon|prehistoric kingdom|path of titans|"
         r"beasts of bermuda|sea of thieves|animal crossing:? (?:new horizons|new leaf|pocket camp|wild world|city folk))\b")
# a 360 / VR upload is a warped panorama (test video 2026-10-31: three "360º Video" lock clips passed every check). Only its VR forms
# count: 360° / 360º / 360-degree with a VR word within two words ("360° VR", "360 Degree Virtual Tour"), a bare 360 right before one
# ("360 video"), "360 / 180 VR", "VR 180 / 360". A turn or a model never does ("a 360 degree spin", "azipod 360° rotation", "Boeing 360
# test flight", "180 degrees") - and title_reason skips the rule when the line itself says the number (a model named 360)
_VRW = r"(?:vr|video|view|camera|cam|panoram\w*|tour|experience|walk-?through)\b"
VR360 = (rf"\b360\s*(?:°|º|-?\s*degrees?\b)\s*(?:[\w'-]+\s+){{0,2}}?{_VRW}|\b360\s*-?\s*{_VRW}"
         r"|\b(?:180|360)\s*-?\s*vr\b|\bvr\s*-?\s*(?:180|360)\b")
# a school class - not a travel / social one ("Emirates First Class presentation", "world-class", "middle class"), not a car /
# ship / train class ("Mercedes S-Class" / "S Class presentation", "Virginia-class submarine", "Class 800 Azuma presentation"):
# never after a hyphen or a lone model letter (b-z: "a class presentation" stays school), never before a class number past a
# school year (13+, 08, 800 - "Class 10 science presentation" stays school)
_CLASS = (r"(?<!first )(?<!business )(?<!economy )(?<!premium )(?<!world )(?<!-)(?<!middle )(?<!working )(?<!upper )"
          r"(?<![^a-z0-9'][b-z] )(?<!^[b-z] )class(?!\s?-?\s?(?:0\d|1[3-9]|[2-9]\d|\d{3,})\b)")
# every phrase singular OR plural ("class presentations", "student projects", "a presentation slide" - 2026-10-26 verify)
ACADEMIC = (r"\b(lectures?|assignments?|(group|student|" + _CLASS + r"|school|college|university|semester|course|final year|fyp) "
            r"projects?|fyp|(group|student|" + _CLASS + r") presentations?|(lecture|presentation|powerpoint|ppt) slides?|"
            r"slide ?shows?|powerpoint|ppt|"
            r"seminars?|course ?works?|semesters?|syllabus|syllabi|lab reports?|viva voce|polytechnic|politeknik|"
            r"online class(es)?)\b")
# words that are just as often in real news / event footage titles ("Students protest in Paris, 1968", "iPhone presentation 2007",
# "College students on campus"): school material only next to a second school cue the line does not use - a word above (lecture,
# semester, assignment ...), another of these ("student presentation", even when the line says one of the two), a course code,
# a course's chapter / module / week / quiz / exam (2026-10-26 review)
SCHOOL_WEAK = r"\b(students?|presentations?|tutorials?)\b"
SCHOOL_CUE = (ACADEMIC + r"|\b(quiz(zes)?|exams?|examinations?|kursus|courses?|homework|lessons?|lab sessions?|"
              r"(week|wk|sem|bab|chapter|module|unit|lesson|topic)\s?-?\s?\d+|chapters?|modules?)\b")
# a school / class / group number: school material next to "presentation" / "tutorial" ("presentation for class", "school
# presentation", "presentation - group 4") - not next to "students" ("College students on campus", "University students protest")
SCHOOL_PLACE = r"\b(school|college|university|uni|classroom|" + _CLASS + r"(es)?|group \d+)\b"
COURSE = re.compile(r"\b([A-Z]{2,5})\s?-?(\d{3,5})[A-Z]?\b")       # DET30053, CS 101, ECE3204 (case as written in the title)
# a 5-digit code is refused only next to one of these (alone it is just as often a yard / film / locomotive / camera-file number:
# "YN 20067", "XD42064", "LNER 60103", "DSC01234" - 2 of 909 real footage titles on this PC were refused by the code alone)
COURSE_CTX = r"\b(chapters?|topics?|modules?|week \d+|exams?|quiz(zes)?|courses?|kursus|bab \d+|sem \d+)\b"


def _flat(t):
    return re.sub(r"[\s\-_]+", "", (t or "").lower())


def course_code(title, line_text=""):
    """(token, digits) of the first course-code-like token in the title as written ("DET30053" -> 5 digits), or None. Skipped: a
    year after a space ("NASA 2023", "FIFA 2026") and a token the line itself says ("RTX 4090" in a line about that card)."""
    said = _flat(line_text)
    for m in COURSE.finditer(title or ""):
        tok, digits = m.group(0), m.group(2)
        if re.fullmatch(r"(19|20)\d\d", digits) and re.search(r"[\s-]", tok):
            continue
        if _flat(tok) in said:
            continue
        return tok, len(digits)
    return None


def _stem(w):
    """a word without its plural / possessive ending: students -> student, classes -> class, studies -> study"""
    w = w.lower()
    if w.endswith("'s"):
        w = w[:-2]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("ches", "shes", "sses", "xes", "zes")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def _stems(text):
    return " " + " ".join(_stem(w) for w in re.findall(r"[a-z0-9]+(?:'s)?", (text or "").lower())) + " "


def _said(word, said):
    """the narration uses this word / phrase - as written, or singular vs plural ("student protests" allows "Students protest")"""
    return word in said or (_stems(word).strip() and _stems(word) in _stems(said))


# commentary videos (studio.commentary: movie / comic / anime / game explainers): the work's own trailers, teasers, gameplay, CGI /
# animated footage and comic panels ARE the footage - these title words pass there; fakes and other creators' takes never do
WORK_OK = r"^(trailers?|teasers?|gameplay|cgi|3d animation|animation|animated|cartoon|illustration|panel|sora)$"   # never "unreal
# engine" / "3d render": the fan "Official Trailer 2026 Unreal Engine 5" fakes; "sora" = Kingdom Hearts' hero there (an AI video
# is refused by NOT_WORK: "Sora AI", "made with Sora")


def title_reason(title, line_text="", work=False, official=False, any_upload=False):
    """Why a search hit should not be used, judged from its title alone (None = fine). A word the narration itself uses is
    allowed, singular or plural (a line about a trailer may show a trailer; "student protests" may show "Students protest").
    Another channel's crash / news analysis (ANALYSIS, work=False only) is refused on ANY of its phrases the line does not say.
    work=True (a commentary video): official trailers / teasers / gameplay / animation pass, fan-made / concept / AI trailers,
    reactions, edits, reviews, essays and full movies / episodes never do (studio.commentary.NOT_WORK - every such word, a word
    the line / its queries name as a whole word excepted: "Breaking Bad", "Toy Story"; official=True: an official channel's
    upload, its own "Recap" passes too; any_upload=True - a commentary video that takes any upload, 2026-11-17 -: a scene / clip
    compilation passes too)."""
    t, said = (title or "").lower(), (line_text or "").lower()
    why = stock_reason(title, line_text)               # (2026-11-15, bug mwi43ab8: a stock site's preview on any channel)
    if why:
        return why
    if work:
        from studio.commentary import not_work
        m = not_work(t, said, official=official, any_upload=any_upload)
        if m:
            return f"not the work itself: '{m.lower()}' in title"
    m = re.search(VR360, t)
    if m and not re.search(rf"\b{re.search(r'360|180', m.group(0)).group(0)}\b", said):   # (the line names a 360 / 180: a model)
        return f"360 / VR video (a warped panorama): '{m.group(0).strip()}' in title"
    for name, rx in (("entertainment", ENTERTAINMENT), ("entertainment", None if work else ANIME),
                     # (gap 11: off in a commentary video, as ANIME - an official "Trailer (Subtitled)", a game explainer's own
                     # footage; NOT_WORK refuses full episodes there)
                     ("TV show / challenge / list video", None if work else SHOW), ("subtitled upload", None if work else SUBS),
                     ("a game", None if work else GAMES), ("talking format", TALK),
                     ("video essay", ESSAY),
                     ("video essay", None if work else ANALYSIS),     # (a commentary video: NOT_WORK above has its own list)
                     ("AI / CGI / animation", SYNTHETIC), ("model / toy / merch", MODELS)):
        if rx is None:
            continue
        ms = [x for x in re.finditer(rx, t) if not (work and re.match(WORK_OK, x.group(0)))]
        # the analysis rules: EVERY phrase counts - one the line says ("what happened") never excuses another ("could any pilot have")
        m = next((x for x in ms if not _said(x.group(0), said)), None) if rx is ANALYSIS else next(iter(ms), None)
        if m and not _said(m.group(0), said):
            return f"{name}: '{m.group(0)}' in title"
    for m in re.finditer(ACADEMIC, t):
        if not _said(m.group(0), said):
            return f"school material: '{m.group(0)}' in title"
    weak = [m.group(0) for m in re.finditer(SCHOOL_WEAK, t)]
    for w in weak:                                     # student / presentation / tutorial: only next to a second school cue
        if _said(w, said):
            continue
        rx = SCHOOL_CUE + ("" if _stem(w) == "student" else "|" + SCHOOL_PLACE)
        cue = next((c.group(0) for c in re.finditer(rx, t) if not _said(c.group(0), said)), None)
        # another of the weak words counts even when the line says it: "Tutorial for students" is school material for a line
        # about a student too (only its OWN word is allowed)
        cue = cue or next((o for o in weak if _stem(o) != _stem(w)), None)
        cc = course_code(title, line_text)
        if cue or cc:
            return f"school material: '{w}' next to '{cue or cc[0]}' in title"
    cc = course_code(title, line_text)
    m = re.search(COURSE_CTX, t)
    if cc and cc[1] >= 5 and m and not _said(m.group(0), said):   # "DET30053 chapter 3": a course's material
        return f"school material: course code '{cc[0]}' in title"
    return None


MODERN = (r"\b(4k|8k|uhd|60 ?fps|drone|aerial view|dji|gopro|walking tour|walk tour|city walk|city tour|virtual tour|"
          r"stock footage|stock video|royalty[- ]free|free footage|no copyright|timelapse|time lapse|hyperlapse|vlog|"
          r"tutorial|how to)\b")
# an old machine filmed TODAY (test 10's redo: a restored B-29 at "Joint Base Andrews Air & Space Expo 2022", a bomb casing in a
# museum hall) - on an archive video a line about 1944 shows 1944, not the survivor
MODERN_OLD = r"\b(air ?show|air ?shows|airshow|expo|museum|restored|restoration|walk ?around|fly-?in|warbird event|oshkosh)\b"


def modern_reason(title, line_text=""):
    """an ARCHIVE video's search hit (most years said before 1950): a title made for modern capture - 4K, drone, walking tour,
    stock / royalty-free, timelapse, vlog, a tutorial - is refused (test 9, Franco 1940: a 4K Madrid walking tour, a drone over
    Bordighera, a dollar-counting and a bicycle-brake tutorial won first-pass searches). A word the line itself says is
    allowed. None = fine."""
    t, said = (title or "").lower(), (line_text or "").lower()
    m = re.search(MODERN, t) or re.search(MODERN_OLD, t)
    if m and not _said(m.group(0), said):
        return f"modern footage on an archive video: '{m.group(0)}' in title"
    y = re.search(r"\b(199\d|20[0-3]\d)\b", t)                 # a recent year: filmed then (an air show 2022), never 1944's film
    if y and y.group(0) not in said:
        return f"modern footage on an archive video: '{y.group(0)}' in title"
    return None


# archive SELLERS whose YouTube uploads are watermarked previews: a big logo / timecode / reel number and title cards burnt in on
# every frame (test 10: footagefarm gave 5 first-pass clips, the reviewers refused all 5 - "FOOTAGE FARM watermark and caption
# burnt in"; test 9's Normandy clip "300381X" too). Matched on the channel name with spaces / punctuation removed.
ARCHIVE_SELLERS = ("footagefarm", "criticalpast", "huntleyfilmarchives")
# stock-footage SELLERS upload watermarked previews too: a see-through logo / "PREVIEW" across the middle + corner brackets, letters
# 100+ px tall and see-through - no pixel test finds them (member report 2026-11-10: "Media Whale Stock" across a Crimea cliff,
# Motion Array's "Crimea White Cliffs Stock Video" - both kept, both hard misses). Sellers only, never the word "stock": the free
# channels in the same searches ("HD Video Library - No Copyright Footage", "Free Stock Footage 4K", "Isle of Wight Stock") upload
# clean clips. 0 of the 2,979 channels in this PC's searches matched one by accident.
STOCK_SELLERS = ("motionarray", "mediawhalestock", "storyblocks", "videoblocks", "pond5", "shutterstock", "gettyimages", "istock",
                 "adobestock", "artgrid", "envato", "videohive", "depositphotos", "dreamstime", "alamy", "123rf")
WATERMARK_SELLERS = ARCHIVE_SELLERS + STOCK_SELLERS


def channel_reason(channel):
    """a search hit from a watermarked archive / stock-footage seller -> the reason; None = fine"""
    c = re.sub(r"[^a-z0-9]", "", (channel or "").lower())
    hit = next((s for s in WATERMARK_SELLERS if s in c), None)
    if hit in STOCK_SELLERS:
        return f"watermarked stock-footage preview (channel '{channel}': the seller's logo / PREVIEW mark burnt in)"
    return f"watermarked archive preview (channel '{channel}': logo / timecode burnt in)" if hit else None


# ---- stock-site previews re-uploaded by OTHER channels (2026-11-15, bug mwi43ab8: a member's video showed a "videohive" preview
# watermark across a blue network graphic - its channel was no seller, so channel_reason passed it, and no pixel test reads a
# see-through word). Their title names the site ("... | Videohive", "Envato Elements - ..."), their description links its sale page:
# both refuse the upload like a seller's own (the mark is on every frame). A line that names the site itself keeps it (a video about
# Shutterstock). Names only as whole words - never "stock", "getty" alone (the Getty Center) or "pond".
STOCK_SITES = (r"videohive|envato(?:\s*elements|\s*market)?|pond5|shutterstock|story\s?blocks|video\s?blocks|motion\s?array|"
               r"adobe\s?stock|deposit\s?photos|istock(?:photo)?|alamy|dreamstime|123\s?rf|getty\s?images|artgrid|motion\s?elements")
STOCK_RX = re.compile(r"(?<![a-z0-9])(?:" + STOCK_SITES + r")(?![a-z0-9])", re.I)
# The site names the title as its SOURCE only with preview context (2026-11-15 review: "Adobe Stock Falls 14% After Earnings
# Report" (CNBC) and "Getty Images loses High Court case against Stability AI | BBC News" were refused as previews, and the redo
# banned the news channel): a part of the title of its own ("... | Videohive", "Envato Elements - ...", "(Videohive Template)"),
# a preview word or an item number right after it ("Pond5 preview", "Shutterstock footage", "Videohive 12345678",
# "iStock-1167236458", a file name "shutterstock_1084567890"), or "royalty free" / "stock footage" in the title. A part of its own
# that opens a title with company / finance words is news ("Adobe Stock: Buy or Sell?"), and so is "Adobe Stock" at its end
# ("Huge Buying Opportunity? | Adobe Stock": the company's shares, never the site)
_STOCK_PREV = r"(?:stock\s+)?(?:footage|previews?|templates?)|stock\s+(?:videos?|clips?)"
_STOCK_ITEM = re.compile(r"(?<![a-z0-9])(?:" + STOCK_SITES + r")(?:\s+(?:" + _STOCK_PREV + r")(?![a-z0-9])|"
                         r"[\s_#-]*(?:(?:id|no\.?|item)\s*)?\d{5,}(?![a-z0-9]))", re.I)
_STOCK_PART = re.compile(r"(?:" + STOCK_SITES + r")(?:\s+(?:" + _STOCK_PREV + r"|videos?|clips?|items?|free|download))*", re.I)
_STOCK_SPLIT = re.compile(r"\s*(?:[|•:()\[\]–—]|\s-\s|\s/\s)\s*")
_STOCK_ANY = re.compile(r"\broyalty[- ]?free\b|\bstock\s+(?:footage|videos?|clips?)\b", re.I)
_STOCK_NEWS = re.compile(r"\?|\b(?:shares?|share price|stock price|earnings|revenue|profits?|quarter(?:ly)?|q[1-4]|ceo|lawsuits?|"
                         r"sues?|sued|suing|court|ruling|mergers?|merg(?:e|es|ed|ing)|acqui(?:res?|red|ring|sition)|ipo|layoffs?|"
                         r"dividends?|buy or sell|investors?|nasdaq|nyse)\b", re.I)
# (2026-11-15 review 3) a re-upload's own title with no separator / preview word / item number names the site among a stock clip's
# words - "Videohive Abstract Technology Background 4K", "Plexus Network Background Videohive Free Download", "Storyblocks Blue
# Network Loop 4K" (the bug's own blue network graphic) passed the preview-context rule. The site + one of these words is its
# source, never in a title with news / finance words or a news outlet ("Shutterstock adds a 4K AI video generator | Reuters")
_STOCK_LOOK = re.compile(r"\b(?:backgrounds?|loops?|loopable|seamless|4k|uhd|1080p|hd|b-?roll|animations?|animated|motion graphics|"
                         r"templates?|intros?|openers?|transitions?|overlays?|particles?|plexus|abstract|free download|logo reveal|"
                         r"slideshow|lower thirds?|green screen|after effects)\b", re.I)
_STOCK_PRESS = re.compile(r"\b(?:news|reuters|bloomberg|cnbc|bbc|cnn|techcrunch|the verge|forbes|wsj|financial times|associated press|"
                          r"axios|interview|podcast|tutorial|how to|review)\b", re.I)
# a sale page: an ITEM / clip page (2026-11-15 review: any link to the domain counted - a filmmaker's own clip linking its
# "pond5.com/artist/<name>" or "shutterstock.com/g/<name>" portfolio, a "storyblocks.com/video" credit, an affiliate "?ref=" link,
# a bare home page). Getty only by its video pages - a news upload's licensing link to gettyimages.com is no preview. Read on the
# description as written (Envato's item id is upper case)
STOCK_LINK = re.compile(
    r"\b(?:videohive\.net/item/[\w-]+/\d+"
    r"|elements\.envato\.com/(?:[a-z]{2}/)?[\w-]+-(?-i:[A-Z0-9]{6,8})(?![\w-])"
    r"|pond5\.com/(?:[a-z]{2}/)?stock-[\w-]+/(?:item/)?\d{5,}"
    r"|shutterstock\.com/(?:[a-z]{2}/)?(?:video/clip-\d{4,}|image-(?:photo|vector|illustration)/[\w-]*?\d{5,})"
    r"|storyblocks\.com/(?:video|images|audio)/stock/[\w-]+"
    r"|videoblocks\.com/video/[\w-]+-[a-z0-9]{10,}"
    r"|motionarray\.com/[\w-]+/[\w-]+-\d{4,}"
    r"|stock\.adobe\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?(?:video|images|templates|3d-assets)/[^\s/\"'<>]+/\d{5,}"
    r"|depositphotos\.com/(?:[a-z]{2}/)?(?:\d{5,}/stock-[\w-]+|(?:videos?|photos?|vectors?)/[\w-]*?\d{5,})"
    r"|istockphoto\.com/(?:[a-z]{2}/)?(?:video|photo|vector|illustration)/[\w-]+-gm\d+"
    r"|alamy\.com/[\w/-]*?\d{6,}\.html"
    r"|dreamstime\.com/[\w-]*?\d{5,}"
    r"|123rf\.com/(?:stock-(?:footage|video)/|photo_)\d{5,}"
    r"|artgrid\.io/clip/\d+"
    r"|motionelements\.com/(?:[a-z]{2}/)?stock-[\w-]*?\d{5,}"
    r"|gettyimages\.[a-z.]{2,6}/detail/video/[\w-]+/\d{5,})", re.I)


def stock_reason(title, line_text=""):
    """a title naming a stock site as its source (preview context, above) -> "watermarked stock-site preview: ..." (the redo bans
    its channel from that shot, as for any burnt-in mark); None = fine - news / finance about the company, or a line that names
    that site itself (2026-11-15, bug mwi43ab8; the review of 2026-11-15: preview context only; review 3: or a stock clip's words
    around the name, _STOCK_LOOK)"""
    t = " ".join(str(title or "").split())
    if not STOCK_RX.search(t):
        return None
    key = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    said = {key(x.group(0)) for x in STOCK_RX.finditer(line_text or "")}
    news = _STOCK_NEWS.search(t)
    look = _STOCK_LOOK.search(t) and not news and not _STOCK_PRESS.search(t)
    for i, p in enumerate(x for x in _STOCK_SPLIT.split(t) if x):
        m = STOCK_RX.search(p)
        if not m or key(m.group(0)) in said:
            continue
        own = _STOCK_PART.fullmatch(p) and not (news and (i == 0 or key(m.group(0)) == "adobestock"))
        if own or look or _STOCK_ITEM.search(p) or _STOCK_ANY.search(t):
            return f"watermarked stock-site preview: '{m.group(0)}' in title (the site's preview mark is burnt into every frame)"
    return None


# ---- re-uploads (footage round 3, gaps 10 and 13 - a member's shark documentary: Discovery / BBC logos on clips other channels
# uploaded; 8 of the top 10 Creative Commons hits for "great white shark breaching" were broadcaster or news re-uploads). Gap 10's
# SAFE part only: a nature / entertainment broadcaster's or its show's footage on SOMEONE ELSE's channel is a re-upload - its logo
# burnt in, its licence the uploader's word. The 6 broadcasters the handoff names + their shows; never a news station (news-event /
# town videos need them: "BBC News" / "BBC World News" / a BBC region or news programme ("BBC Look North", "BBC Scotland", "BBC
# Panorama"), "PBS NewsHour" / "PBS News Hour" / "PBS News Weekend" stay out - and a news channel's own upload, see _broadcaster);
# never a generic word ("discovery of", "Nova Scotia", "the blue planet", "Planet Earth from space"). Their OWN uploads (try last /
# refused by scope), a line naming the broadcaster keeping its re-uploads, and more names are Rona's call: not here.
BROADCASTERS = (   # (title / description pattern, lower case; the channel keys - letters and digits - that are its own)
    (r"\bbbc\b(?!\s+(?:news|breakfast|world(?: service| news)?\b|radio|look (?:north|east)|points west|south today|midlands today"
     r"|spotlight|scotland|wales|cymru|northern ireland|london|panorama|verify))"            # ("news": newsnight / newsround too)
     r"|\bblue planet (?:ii|2|iii|3)\b|\bplanet earth (?:ii|2|iii|3)\b|\bfrozen planet\b|\bseven worlds,? one planet\b", ("bbc",)),
    (r"\bdiscovery (?:channel|uk|plus|science|canada)\b|\bdiscovery\+|\bshark week\b|\bair jaws\b", ("discovery", "sharkweek")),
    (r"\banimal planet\b|\briver monsters\b", ("animalplanet", "discovery")),
    (r"\bnat ?geo\b|\bnational geographic\b|\bshark ?fest\b", ("natgeo", "nationalgeographic")),
    (r"\bpbs\b(?!\s+news)", ("pbs",)),   # (NewsHour / News Hour / News Weekend / the 2024 "PBS News"; NOVA / Nature only with "PBS":
    (r"\bsmithsonian channel\b", ("smithsonian",)))   # a bare "nova" is Nova Scotia, a supernova)


def _broadcaster(text, channel, at_start=False):
    """the broadcaster / show `text` names while `channel` is not its own -> that name as written (lower case); None: none named,
    its own channel, no channel known, or a news channel's upload (the handoff: never refuse news stations - Guardian News / Sky
    News / KTXS News titles about the BBC or PBS). at_start: only a name that opens `text` (a description's credited name)"""
    t, c = (text or "").lower(), re.sub(r"[^a-z0-9]", "", (channel or "").lower())
    if not t or not c or "news" in c:
        return None
    for rx, own in BROADCASTERS:
        m = re.match(f"(?:{rx})", t) if at_start else re.search(rx, t)
        if m and not any(k in c for k in own):
            return m.group(0)
    return None


def reupload_reason(title, channel):
    """a search hit whose title names a broadcaster / its show while ANOTHER channel uploaded it (gap 10) -> the reason; None = fine
    (its own channel, a news channel). Refused on any line - a line naming the broadcaster keeping it is Rona's call"""
    b = _broadcaster(title, channel)
    return f"a re-upload: '{b}' in title on another channel ('{channel}')" if b else None


# ---- the owner's own corner mark (footage round 3, batch 12 - the blind test day 2026-11-13, shark 12 / sharkgw 3): gap 30 made
# 'breach' stop switching the overlay checks off (right: main passed those clips by accident), and the logo check then refused BBC
# Earth's OWN Planet Earth upload ("Great White Shark Attack and Breach | Planet Earth | BBC Earth", corner at 0,3 51x19 - the BBC
# bug) on the line "The BBC's Planet Earth filmed these seal hunts ...", kicker "BBC"; the judges: "the BBC logo on the line that
# names the BBC" = right, the same logo on a line without it = wrong. The corner mark of the broadcaster's own VERIFIED channel
# (BROADCASTERS' own keys - the re-upload rule's table) is its own bug, not "another channel's logo", when the line / its
# must_show / its kicker names that broadcaster and the title names the work the line names with it ("the BBC's Planet Earth":
# 'Planet Earth'; no work named: the broadcaster). Only the corner mark (_mark's "corner") - captions, a ticker band and burnt-in
# text stay refused. Its other uploads on another line: refused as before
_OWN_WORK = re.compile(r"(?:['’]s)?[ \t]+((?:[A-Z0-9][\w-]*)(?:[ \t]+(?:[A-Z0-9][\w-]*|of|the|and|&))*)")


def _own_key(channel, verified):
    """the channel's key (letters / digits, lower case) when it can be a broadcaster's own channel - verified, never a news one"""
    c = re.sub(r"[^a-z0-9]", "", (channel or "").lower())
    return c if verified is True and c and "news" not in c else ""


def broadcaster_own(title, channel, verified):
    """a VERIFIED broadcaster's own upload whose title names it / its show (BROADCASTERS) -> that broadcaster's pattern; None =
    not one (another channel, unverified, a news channel, a title naming no broadcaster)"""
    c, t = _own_key(channel, verified), (title or "").lower()
    return next((rx for rx, own in BROADCASTERS if c and any(k in c for k in own) and re.search(rx, t)), None)


def line_broadcaster(line_text):
    """the broadcaster of BROADCASTERS the line names ("The BBC's Planet Earth filmed these seal hunts ...") -> (its name as the line
    writes it, its own channel keys); None = it names none. Footage round 3, batch 13: a subject film of ANOTHER channel is no take
    for that line - its own upload comes from the search (fetch._film_pick: the test day's shark 12 took smackme1's 'Great white
    shark swims into cage' before its search reached BBC Earth's Planet Earth clip). line_text: as owner_mark's"""
    lt = str(line_text or "")
    for rx, own in BROADCASTERS:
        m = re.search(rx, lt.lower())
        if m:
            return lt[m.start():m.end()], own
    return None


def own_channel(channel, own):
    """the channel is one of a broadcaster's own (line_broadcaster's keys: letters / digits in its name - "BBC Earth" -> 'bbc')"""
    c = re.sub(r"[^a-z0-9]", "", (channel or "").lower())
    return bool(c) and "news" not in c and any(k in c for k in own or ())


def owner_mark(line_text, title, channel, verified):
    """the clip is the line's own broadcaster's upload (above) -> "<broadcaster>['s <work>]" as the line writes it: its corner mark
    is the owner's bug (overlay_reason / overlay_more owner=); None = not the owner - another channel (a re-upload), an unverified
    / a news channel, a line that names no broadcaster of BROADCASTERS, a title that does not name the work the line names with
    it. line_text = what is said over the shot + its must_show + its overlay kickers / texts (never the searches: the planner put
    names into them), as written (the work is the capitalised run after the broadcaster: "The BBC's Planet Earth filmed")"""
    c = _own_key(channel, verified)
    lt = str(line_text or "")
    ti = " " + " ".join(re.findall(r"[a-z0-9]+", str(title or "").lower())) + " "
    if not c or not lt or not title:
        return None
    for rx, own in BROADCASTERS:
        if not any(k in c for k in own):
            continue
        ms = list(re.finditer(rx, lt.lower()))
        if not ms:
            continue
        works = []
        for m in ms:
            w = _OWN_WORK.match(lt, m.end())
            if w:
                ws = w.group(1).split()
                while ws and ws[-1].lower() in ("of", "the", "and", "&"):
                    ws.pop()
                if ws:
                    works.append(" ".join(ws))
        if works:
            hit = next((w for w in works if " " + " ".join(re.findall(r"[a-z0-9]+", w.lower())) + " " in ti), None)
            if hit:
                return f"{lt[ms[0].start():ms[0].end()]}'s {hit}"
        elif re.search(rx, (title or "").lower()):
            return lt[ms[0].start():ms[0].end()]
    return None


# what a re-uploader writes under the video (gap 13: the description the lookup already fetched - no new request). Digit-free
# reasons apart from "107": fetch._doomed refuses any reason that holds "403"
_REUP_OWN = re.compile(r"\bi (?:do not|don'?t|dont|did not|didn'?t) own\b([^.\n!]{0,80})")
_REUP_MUSIC = re.compile(r"\b(?:music|songs?|audio|soundtracks?|tracks?|beats?|sounds?)\b")
_REUP_FOOT = re.compile(r"\b(?:videos?|footage|clips?|content|films?|scenes?|visuals?|images?|anything|nothing)\b")
# (no footage / music word after "I do not own": only the rights or a bare this / it count - "I don't own this," "... it - all credit
# to ..."; never another thing the owner says they lack: "I don't own a drone so this was filmed from the boat", "this car - Ford
# loaned it to me")
_REUP_OWN_OBJ = re.compile(r"\s*$|\s*(?:(?:any|all) of |the )?(?:rights|copyrights?)\b"
                           r"|\s*(?:(?:any|all) of )?(?:this|it|these|that|them)"
                           r"(?:\s*$|\s*[,;:)\-–]|\s+(?:and|or|nor|but|so|i|we|please|all|no|credits?)\b)")
_REUP_RIGHTS = re.compile(r"\ball (?:rights|credits?) (?:belongs?|goes|go|reserved) to\b([^.\n!]{0,60})")
# (a credit's name ends with its sentence, the separator is a whole word: "video to see the breach! Shark Week vibes" credits nobody)
_REUP_CREDIT = re.compile(r"\b(?:credits?|footage|video|clips?)\s*(?::|-|–|(?:to|goes to|by|courtesy(?: of)?)\b)\s*([^.\n!|]{0,60})")


def reupload_desc_reason(desc, channel=""):
    """a YouTube description saying the uploader does not own the video -> "a re-upload (...)"; None = fine. "I do not own" + the
    footage / the rights / a bare "this" (never when music comes first - "the music in this video": a drone pilot's own clip, the edit
    never uses clip sound - nor another thing: "a drone"), "Copyright Disclaimer Under Section 107" (the copyright disclaimer only,
    never a law's "Section 107"), "all rights belong / go to ..." (never the owner's own "All rights reserved." - no "to" -, nor
    "... to me / <this channel>", nor a music credit's "All rights go to the artist"), "credit: <a broadcaster / show of
    BROADCASTERS>" on another channel (the credited name itself - never one named later on: "as seen on BBC"; never another name: a
    news outlet's "credit: <agency>"). 2026-11-15 (bug mwi43ab8): a link to a stock site's sale page (STOCK_LINK: an item / clip
    page) -> "watermarked stock-site preview: ..." - a plain credit ("Footage: Getty Images"), a portfolio, an affiliate or home link
    never (its review, 2026-11-15)"""
    d = (desc or "").lower().replace("’", "'")
    c = re.sub(r"[^a-z0-9]", "", (channel or "").lower())
    if not d:
        return None
    m = STOCK_LINK.search(desc)                        # (2026-11-15, bug mwi43ab8: a stock site's preview re-uploaded - its sale
    if m:                                              # page; as written: Envato's item id is upper case)
        return (f"watermarked stock-site preview: its description links {m.group(0).split('/')[0].lower()} (a re-upload of "
                f"the site's preview, its mark burnt in)")
    m = _REUP_OWN.search(d)
    if m:
        t = m.group(1)
        mu, ft = _REUP_MUSIC.search(t), _REUP_FOOT.search(t)
        if (ft and (not mu or ft.start() < mu.start())) or (not mu and _REUP_OWN_OBJ.match(t)):   # ("the music in this video"
            return "a re-upload (its description: 'I do not own')"                               # names the music first: music only)
    if re.search(r"\bcopyright\b[^.\n]{0,40}\bsection 107\b|\bsection 107\b[^.\n]{0,40}\bcopyright\b", d):
        return "a re-upload (its description: 'Copyright Disclaimer Under Section 107')"
    w1 = next(iter(re.findall(r"[a-z0-9]+", (channel or "").lower())), "")   # (a name opening with the channel's first word:
    for m in _REUP_RIGHTS.finditer(d):                                      # "Skyline Aerials" owns "Skyline Aerial Media LLC",
        name = re.sub(r"^\s*(?:the\s+)?", "", m.group(1))                  # "KTXS News" "KTXS-TV" - never a broadcaster / show:
        to = re.sub(r"[^a-z0-9]", "", name)                                 # "Shark Clips HD" is no "Shark Week Productions")
        w1own = len(w1) > 3 and to.startswith(w1) and not any(re.match(f"(?:{rx})", name) for rx, _ in BROADCASTERS)
        near = d[max(0, m.start() - 120):m.end()]
        mus, fts = [x.start() for x in _REUP_MUSIC.finditer(near)], [x.start() for x in _REUP_FOOT.finditer(near)]
        if ((len(c) > 3 and c in to) or w1own or re.match(r"\s*(?:me|myself|us|god)\b", m.group(1))
                or (mus and (not fts or mus[-1] > fts[-1]))):   # (the owner's own words / a music credit: "Song: ... All rights go
            continue                                            # to the artist" - its last word before is music, as _REUP_OWN)
        return "a re-upload (its description: 'all rights belong to ...')"
    for m in _REUP_CREDIT.finditer(d):
        b = _broadcaster(re.sub(r"^(?:the\s+|@)", "", m.group(1)), channel, at_start=True)
        if b:
            return f"a re-upload (its description credits {b})"
    return None


def title_flag(title, line_text=""):
    """a softer hint (the clip is tried LAST, the slide check decides): a course-code look - "DET30053 POWER SYSTEM" (the
    reported student slide), "ECE3204", "CS 101" - that is a yard / locomotive / model / camera-file number just as often
    ("YN 20067", "LNER 60103", "RTX 4090", "DSC01234") - None = nothing"""
    cc = course_code(title, line_text)
    return f"course code? '{cc[0]}'" if cc else None


def _cuda_err(e):
    """an error that comes from the GPU (out of memory, driver reset / TDR, GPU switched off, no kernels for this card)"""
    s = f"{type(e).__name__} {e}".lower()
    return any(w in s for w in ("cuda", "cublas", "cudnn", "out of memory", "kernel image", "device-side", "acceleratorerror"))


def _cpu_copy(m):
    """the model back on the CPU; a broken CUDA context cannot even copy the weights back, then they are loaded again"""
    try:
        return m.to("cpu")
    except Exception:
        from transformers import AutoModel
        try:
            return AutoModel.from_pretrained(MODEL, local_files_only=True).eval()
        except Exception:
            return AutoModel.from_pretrained(MODEL).eval()


def _free_vram():
    """free memory of the GPU as the whole card sees it: torch.cuda.mem_get_info() only reports this process's budget on Windows
    (WDDM), so a render holding 2 GB in another process went unseen. nvidia-smi gives the card's real use; None without it."""
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, errors="replace", timeout=10).stdout
        vals = [[float(x) for x in ln.split(",")[:2]] for ln in o.strip().splitlines() if "," in ln]
        if vals:
            return min(t - u for u, t in vals) * 2 ** 20          # MiB -> bytes (the fullest card when there are several)
    except Exception:
        pass
    return None


def _gpu_to_cpu(err=None):
    """the GPU failed during a picture check: move the model to the CPU for the rest of this process (once) and say so. The old
    code returned None for that clip and every later one ("check unavailable", fetch then kept clips unchecked)."""
    with _LOCK:
        w = _M.get("m")
        if not isinstance(w, _OnDevice) or w._dev == "cpu":
            return
        try:
            m = _cpu_copy(w._m)
        except Exception as e2:                                   # never raise from here (score() must return, not crash)
            print("[gate] GPU failed and the model could not be loaded on the CPU - picture check OFF for this run:",
                  str(e2)[:80], flush=True)
            _M["m"] = None
            return
        w._m, w._dev = m, "cpu"
        _M["dev"] = "cpu"
        _TXT.clear()
        try:
            import torch
            torch.cuda.empty_cache()                              # give the VRAM back to renders / WhisperX
        except Exception:
            pass
        print("[gate] GPU failed, picture check moved to the CPU:", str(err or "")[:90], flush=True)


class _OnDevice:
    """the SigLIP model on the GPU, used exactly like the CPU model: inputs are moved to the GPU, outputs come back on the
    CPU (callers such as shorts_reverse pass CPU tensors and do CPU maths on the result). A GPU error moves the model to the
    CPU and the call runs again there, so callers never see it."""

    def __init__(self, m, dev):
        self._m, self._dev = m, dev

    def _in(self, kw):
        return {k: (v.to(self._dev) if hasattr(v, "to") else v) for k, v in kw.items()}

    def _go(self, name, a, kw):
        for attempt in (0, 1):
            dev = self._dev
            try:
                f = self._m if name is None else getattr(self._m, name)
                return self._cpu(f(*a, **self._in(kw)))
            except Exception as e:
                if attempt or dev == "cpu" or not _cuda_err(e):
                    raise
                _gpu_to_cpu(e)

    @staticmethod
    def _cpu(o):
        if hasattr(o, "cpu"):
            return o.cpu()
        if isinstance(o, dict):                       # transformers ModelOutput (nested vision / text outputs too)
            for k in list(o.keys()):
                o[k] = _OnDevice._cpu(o[k])
            return o
        if isinstance(o, tuple):
            return type(o)(_OnDevice._cpu(x) for x in o)
        return o

    def __call__(self, *a, **kw):
        return self._go(None, a, kw)

    def get_image_features(self, *a, **kw):
        return self._go("get_image_features", a, kw)

    def get_text_features(self, *a, **kw):
        return self._go("get_text_features", a, kw)

    def eval(self):
        self._m.eval(); return self

    def __getattr__(self, n):
        return getattr(self._m, n)


def _device():
    """cuda when the CUDA PyTorch build sees a GPU with room for the model (~0.8 GB) next to what OTHER processes use (renders,
    WhisperX), else cpu. RONA_GATE_DEVICE=cpu|cuda forces it - in .env or the environment, read at every call (overheat Ship A,
    2026-11-12: environment-only before, so a member's .env line never took the CUDA checks off the card)."""
    try:
        from studio import netproxy                  # (stdlib only, no side effect at import, never imports gate: no cycle)
        want = netproxy._get("RONA_GATE_DEVICE").lower()
    except Exception:                                # noqa: BLE001
        want = (os.environ.get("RONA_GATE_DEVICE") or "").lower()
    if want == "cpu":
        return "cpu"
    try:
        from studio.torchguard import before_torch; before_torch("the picture check")
        import torch
        if torch.cuda.is_available():
            if want == "cuda":
                return "cuda"
            free, _ = torch.cuda.mem_get_info()
            card = _free_vram()
            if free > 1.2e9 and (card is None or card > 1.5e9):
                return "cuda"
    except Exception:
        pass
    return "cpu"


def _load():
    if os.environ.get("RONA_NO_GATE"):
        return None
    with _LOCK:
        if "m" not in _M:
            try:
                try:
                    import truststore; truststore.inject_into_ssl()
                except ImportError:
                    pass
                from studio.torchguard import before_torch; before_torch("the picture check")
                import torch  # noqa: F401
                from transformers import AutoModel, AutoProcessor
                from transformers.utils import logging as _tl
                _tl.set_verbosity_error()                     # no "slow image processor" noise in members' logs
                t = time.time()
                try:                                          # cached copy first: no HEAD requests to huggingface.co on every
                    m = AutoModel.from_pretrained(MODEL, local_files_only=True).eval()     # load (measured 80 s of
                    _M["p"] = AutoProcessor.from_pretrained(MODEL, local_files_only=True)  # retries on a slow line)
                except Exception:                             # not downloaded yet: fetch it once
                    m = AutoModel.from_pretrained(MODEL).eval(); _M["p"] = AutoProcessor.from_pretrained(MODEL)
                dev = _device()
                if dev == "cuda":
                    try:
                        m = _OnDevice(m.to("cuda"), "cuda")
                    except Exception as e:                    # GPU memory taken by a render: stay on the CPU
                        print("[gate] GPU busy, picture check on the CPU:", str(e)[:80], flush=True)
                        m = _cpu_copy(m); dev = "cpu"
                        try:
                            torch.cuda.empty_cache()          # the half-moved weights' VRAM back to the other GPU jobs
                        except Exception:
                            pass
                _M["m"], _M["dev"] = m, dev
                if time.time() - t > 20:
                    print(f"[gate] picture-check model ready ({time.time() - t:.0f} s, first time only)", flush=True)
            except Exception as e:                     # no model / no internet / missing sentencepiece: gate off, pipeline on
                print("[gate] picture check unavailable:", str(e)[:120], flush=True)
                if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".venv", "gpu_swap.json")):
                    print("[gate] WARNING: PyTorch's GPU install runs or was cut off - this step has NO picture checks: run "
                          "tools/gpu_setup.py ensure (it repairs it), then this step again", flush=True)
                _M["m"] = None
        return _M["m"] and _M


def warm():
    """load the picture-check model in a background thread (torch + transformers import + weights take 0.5-4 min on a busy
    CPU-only PC): callers start it before their slow network / ffmpeg work, score() then finds the model ready."""
    if os.environ.get("RONA_NO_GATE") or "m" in _M or _M.get("warming"):
        return
    _M["warming"] = True
    threading.Thread(target=_load, daemon=True).start()


# ---- one decode for every check frame (2026-10-31, footage fetch speed): a checked clip was decoded 5-6 times (the face check's
# 3 grabs + a probe, slide_reason, file_reason's blackdetect + its frames, score()) - ~8 process starts and ~5 s per gated clip.
# prefetch() makes ONE ffmpeg run of every frame the checks ask for + file_reason's blackdetect pass; the checks then read the memo.
# The frames are the same bytes (the same trim=start / scale / JPEG encoder per output, proven in fetchfix_gate_selftest F7), so
# every accept / reject is the same. A memo miss (another clip, a seek that failed, > PREFETCH_MAX_S) = the old per-check grab.
_FMEMO = {}                  # clip version (path, size, mtime_ns) -> {"d": duration, "j": {(t, filter): JPEG bytes},
                             # "f": {(fracs, width): (JPEG bytes, ...)}, "bd": blackdetect's log} - bytes only (~0.6 MB a clip)
FMEMO_CLIPS = 16             # clips remembered, oldest dropped first (was: wiped at 4 - two lanes wiped each other's frames)
_FLK = threading.Lock()      # the memo's leaf lock: dict reads / writes only, never ffmpeg inside
PREFETCH_MAX_S = 30          # a longer file is a whole film (one seek per frame in _frame_jpgs): not prefetched
OVERLAY_FR = (0.1, 0.3, 0.5, 0.7, 0.9)   # overlay_reason's 5 moments (also fetch's face check: HEAD_AT)
CHECK_FRAMES = (((0.2, 0.5, 0.8), "slide"), ((0.2, 0.5, 0.8), 448), ((0.3, 0.7), 448),   # slide_reason, file_reason, score()
                (OVERLAY_FR, 640), (OVERLAY_FR, "slide"))                                  # overlay_reason: marks, captions
BLACK_VF = "blackdetect=d=0.1:pix_th=0.08"


def _ckey(path):
    try:
        st = os.stat(path)
        return os.path.abspath(path), st.st_size, st.st_mtime_ns
    except OSError:
        return None


def _mget(k, part, sub=None):
    if k is None:
        return None
    with _FLK:
        e = _FMEMO.get(k)
        if e is None:
            return None
        return e.get(part) if sub is None else (e.get(part) or {}).get(sub)


def _mput(k, part, v, sub=None):
    if k is None:
        return
    with _FLK:
        e = _FMEMO.get(k)
        if e is None:
            while len(_FMEMO) >= FMEMO_CLIPS:
                _FMEMO.pop(next(iter(_FMEMO)))           # the oldest clip version goes first
            e = _FMEMO[k] = {"j": {}, "f": {}}
        if sub is None:
            e[part] = v
        else:
            e[part][sub] = v


def memo_dur(path):
    """the clip's length prefetch() read (None = not prefetched): has_talking_head's frame times without another ffprobe"""
    return _mget(_ckey(path), "d")


def memo_jpg(path, t, vf):
    """the JPEG prefetch() grabbed at `t` (the exact text the old -ss grab used) through filter `vf`, or None (grab it the old way)"""
    return _mget(_ckey(path), "j", (t, vf))


def memo_black(path):
    """the stderr of prefetch()'s blackdetect pass (the same filter on the same decode as file_reason's own run), or None"""
    return _mget(_ckey(path), "bd")


def _jpgs_pil(bs):
    import io
    from PIL import Image
    return [Image.open(io.BytesIO(b)).convert("RGB") for b in bs]


def _frames(path, fracs=(0.3, 0.7), width=448):
    """_frames_, remembered per clip version and size (score() / file_reason / slide_reason ask for the same frames; prefetch()
    grabs them all at once). A fresh decode of the same JPEGs every call (the old memo handed out copies)."""
    if not path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        return _frames_(path, fracs, width)
    k = _ckey(path)
    if k is None:
        return _frames_(path, fracs, width)
    v = _mget(k, "f", (tuple(fracs), width))
    if v is None:
        v = tuple(_frame_jpgs(path, fracs, width))
        _mput(k, "f", v, (tuple(fracs), width))
    return _jpgs_pil(v)


def _clip_dur(path):
    """the container's length in s (PyAV in-process; ffprobe when PyAV cannot) - the same number ffprobe's format=duration gives"""
    d = None
    try:
        import av
        with av.open(path) as c:
            d = round(c.duration / 1e6, 6) if c.duration else None
    except Exception:
        d = None
    if d is None:
        try:
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                     capture_output=True, text=True, errors="replace").stdout.strip() or 0)
        except ValueError:                               # "N/A" (a stream without a duration)
            d = 0.0
    return d


def _frames_(path, fracs=(0.3, 0.7), width=448):
    """frames at fractions of the clip (448 px wide JPEG, exactly as before) as pictures - see _frame_jpgs"""
    from PIL import Image
    if not path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        return [Image.open(path).convert("RGB")]
    return _jpgs_pil(_frame_jpgs(path, fracs, width))


def _frame_jpgs(path, fracs=(0.3, 0.7), width=448):
    """frames at fractions of the clip (JPEG bytes) - ONE ffmpeg process for all of them (one seek and one encoder per frame, so
    the pictures are byte-identical to the old one-process-per-frame grabs) and the duration read in-process with PyAV: on a
    loaded PC every process start costs ~1 s, the old way started 3 per clip."""
    d = _clip_dur(path)
    base = os.path.join(tempfile.gettempdir(), f"gate_{os.getpid()}_{threading.get_ident()}_{time.time_ns()}")
    tmps = [f"{base}_{i}.jpg" for i in range(len(fracs))]
    # one decode for every frame: cut clips often have ONE keyframe, so each separate seek decoded the clip from its start
    # again (3-8 CPU-s per clip on a busy PC). trim=start keeps the first frame at/after t, like an accurate -ss. Both count t
    # from the CONTAINER start (ffmpeg removes the file's start offset before filtering), so no setpts=PTS-STARTPTS here: that
    # counted from the first VIDEO frame and took the next frame in files whose audio starts first.
    ts = [max(0.3, d * f) for f in fracs]
    fc = f"[0:v]split={len(ts)}" + "".join(f"[s{i}]" for i in range(len(ts))) + ";" + ";".join(
        f"[s{i}]trim=start={t:.2f},scale={width}:-2[o{i}]" for i, t in enumerate(ts))
    if d <= PREFETCH_MAX_S:                          # a cut clip: decode it once
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", path, "-an", "-filter_complex", fc]
        for i, t in enumerate(tmps):
            cmd += ["-map", f"[o{i}]", "-frames:v", "1", t]
    else:                                            # a whole film has keyframes: one seek per frame, still one process
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for t in ts:
            cmd += ["-ss", f"{t:.2f}", "-i", path]
        for i, t in enumerate(tmps):
            cmd += ["-map", f"{i}:v:0", "-frames:v", "1", "-vf", f"scale={width}:-2", t]
    subprocess.run(cmd, capture_output=True)
    out = []
    for i, (f, t) in enumerate(zip(fracs, tmps)):
        if not os.path.exists(t):                     # that seek failed in the shared run: the old single grab
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.3, d * f):.2f}", "-i", path, "-frames:v", "1",
                            "-vf", f"scale={width}:-2", t], capture_output=True)
        if os.path.exists(t):
            try:
                out.append(open(t, "rb").read())
            finally:
                os.remove(t)
    return out


def prefetch(path, extra=None):
    """ONE ffmpeg run for a clip about to be checked: every frame of CHECK_FRAMES (slide_reason, file_reason, score() /
    slide_prob), the frames `extra(duration)` names as (t text, filter) - fetch's face check: its 5 grabs at 640 px - and the
    blackdetect pass file_reason reads, all from one decode (split -> trim=start -> scale per frame, like _frame_jpgs).
    Remembered per clip version in _FMEMO; the checks read it and grab anything missing the old way. Safe from several lanes at
    once (each its own clip; the memo under its leaf lock, ffmpeg outside it). False = not all of it prefetched (the checks then
    grab what is missing as before)."""
    if not path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        return False
    k = _ckey(path)
    if k is None:
        return False
    if _mget(k, "bd") is not None:
        return True                                  # (this clip version already)
    try:
        d = _clip_dur(path)
        if not d or d > PREFETCH_MAX_S:
            return False
        want, specs = [], []                         # want: (t text, filter) per output, once each
        for fr, w in CHECK_FRAMES:
            w = SLIDE_W if w == "slide" else w
            ks = [(f"{max(0.3, d * f):.2f}", f"scale={w}:-2") for f in fr]
            specs.append(((tuple(fr), w), ks))
            want += [x for x in ks if x not in want]
        for x in (extra(d) if extra else []):
            if x not in want:
                want.append(x)
        n = len(want)
        # trim=end_frame=1 after the start: each frame's branch ends at its frame (it scaled EVERY later frame of the clip
        # until the output closed - 11 branches of a 1080p clip took 4 s instead of 1.4); the frame itself is the same
        fc = f"[0:v]split={n + 1}" + "".join(f"[s{i}]" for i in range(n + 1)) + ";" + ";".join(
            f"[s{i}]trim=start={t},trim=end_frame=1,{vf}[o{i}]" for i, (t, vf) in enumerate(want)) + f";[s{n}]{BLACK_VF}[ob]"
        base = os.path.join(tempfile.gettempdir(), f"gatepf_{os.getpid()}_{threading.get_ident()}_{time.time_ns()}")
        tmps = [f"{base}_{i}.jpg" for i in range(n)]
        cmd = ["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", path, "-an", "-filter_complex", fc]
        for i, t in enumerate(tmps):
            cmd += ["-map", f"[o{i}]", "-frames:v", "1", t]
        cmd += ["-map", "[ob]", "-f", "null", "-"]       # (info level: blackdetect's lines + the input's Duration, as file_reason's)
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        got = {}
        for x, t in zip(want, tmps):
            if os.path.exists(t):
                try:
                    got[x] = open(t, "rb").read()
                finally:
                    os.remove(t)
        _mput(k, "d", d)
        for x, b in got.items():
            _mput(k, "j", b, x)
        for sk, ks in specs:
            if all(x in got for x in ks):             # (a frame missing: _frames grabs that set the old way, with its fallback)
                _mput(k, "f", tuple(got[x] for x in ks), sk)
        if r.returncode == 0:                         # the whole clip decoded: its blackdetect log is complete
            _mput(k, "bd", r.stderr)
        return r.returncode == 0 and len(got) == n
    except Exception as e:
        print("[gate] frame prefetch failed:", str(e)[:100])
        return False


# ---- caches (shared by every engine / process, in %TEMP%/rona_gate): the score per clip version + wording, and the image
# embedding per clip version (a new wording for the same clip skips the vision model); text embeddings in memory.
# A clip whose score is cached never loads the model at all. RONA_NO_GATE_CACHE=1 turns the disk cache off. Entries not used
# for 21 days are pruned (once per process); throw-away copies in the temp folder (facecam's brwin_<pid>.mp4) are not cached.
_GATE_V = 2                  # bump when _frames / the scoring maths change (invalidates the disk cache). 2: frame-time fix
_GDIR = os.path.join(tempfile.gettempdir(), "rona_gate")
_TMPD = os.path.normcase(os.path.abspath(tempfile.gettempdir())) + os.sep
_TXT = {}
_PRUNED = []


def _fkey(path, *extra):
    import hashlib
    st = os.stat(path)
    return hashlib.sha1("|".join([MODEL, str(_GATE_V), os.path.abspath(path).lower(), str(st.st_size), str(st.st_mtime_ns),
                                  *map(str, extra)]).encode()).hexdigest()


def _throwaway(path):
    """a temp copy that is deleted right after scoring: caching it only leaves entries nothing can ever hit"""
    try:
        return os.path.normcase(os.path.abspath(path)).startswith(_TMPD)
    except Exception:
        return False


def _cache_get(name):
    if os.environ.get("RONA_NO_GATE_CACHE"):
        return None
    f = os.path.join(_GDIR, name)
    try:
        with open(f) as fh:
            d = json.load(fh)
    except Exception:
        return None
    try:
        os.utime(f)                                   # "used": the prune drops entries nobody read for 21 days
    except OSError:
        pass
    return d


def _cache_put(name, obj):
    if os.environ.get("RONA_NO_GATE_CACHE"):
        return
    f = os.path.join(_GDIR, name); tmp = f"{f}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        os.makedirs(_GDIR, exist_ok=True)
        with open(tmp, "w") as fh:
            json.dump(obj, fh)
        for i in range(5):                            # Windows: the replace fails while another process is reading f
            try:
                os.replace(tmp, f)
                break
            except OSError:
                time.sleep(0.05 * (i + 1))
    except Exception:
        pass
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)                        # never leave the tmp file behind
        except OSError:
            pass
    _prune()


def _prune(days=21):
    """once per process: drop cache entries not used for `days` days, and tmp files older than 1 h (each file on its own: one
    file held open by another process no longer stops the whole prune)"""
    if _PRUNED:
        return
    _PRUNED.append(1)
    now = time.time()
    try:
        names = os.listdir(_GDIR)
    except OSError:
        return
    for n in names:
        fp = os.path.join(_GDIR, n)
        try:
            age = now - os.path.getmtime(fp)
            if age > days * 86400 or (n.endswith(".tmp") and age > 3600):
                os.remove(fp)
        except OSError:
            pass


def _text_emb(M, prompts):
    import torch
    got = {}
    for p in prompts:
        v = _TXT.get(p)
        if v is not None:
            got[p] = v
    miss = [p for p in prompts if p not in got]
    if miss:
        inp = M["p"](text=miss, padding="max_length", return_tensors="pt")
        with torch.no_grad():
            e = torch.nn.functional.normalize(M["m"].get_text_features(**inp).float(), dim=-1)
        with _LOCK:                                    # (several fetch lanes: never cleared while another thread adds)
            if len(_TXT) + len(miss) > 4000:           # make room BEFORE adding (clearing after it lost this call's prompts)
                _TXT.clear()
            for p, v in zip(miss, e):
                _TXT[p] = v
                got[p] = v
    return torch.stack([got[p] for p in prompts])


def _image_emb(M, path, fracs, cache=True):
    """L2-normalised image embeddings of the clip's frames (one batched pass), cached per clip version"""
    import torch
    k = "e_" + _fkey(path, fracs) + ".json" if cache else None
    c = _cache_get(k) if k else None
    if c:
        return torch.tensor(c, dtype=torch.float32)
    ims = _frames(path, fracs)
    if not ims:
        return None
    with torch.no_grad():
        e = torch.nn.functional.normalize(M["m"].get_image_features(**M["p"](images=ims, return_tensors="pt")).float(), dim=-1)
    if k:
        _cache_put(k, e.tolist())
    return e


def score(path, texts):
    """Best probability over frames x wordings that the picture shows one of `texts`. None when the check is unavailable."""
    texts = [t for t in (texts or []) if t and t.strip()]
    if os.environ.get("RONA_NO_GATE") or not texts:
        return None
    prompts = ["a photo of " + t.strip().lower() for t in texts]
    keep = not _throwaway(path)
    try:
        sk = "s_" + _fkey(path, (0.3, 0.7), "\x1f".join(prompts)) + ".json" if keep else None
    except OSError:
        sk = None
    c = _cache_get(sk) if sk else None
    if c and "s" in c:
        return c["s"]
    M = _load()
    if not M:
        return None
    for attempt in (0, 1):
        try:
            img = _image_emb(M, path, (0.3, 0.7), cache=keep)
            if img is None:
                return 0.0
            best = _emb_score(M, img, prompts)
            if sk:
                _cache_put(sk, {"s": best})
            return best
        except Exception as e:
            if attempt == 0 and M.get("dev") == "cuda" and _cuda_err(e):   # the GPU failed: same clip again on the CPU
                _gpu_to_cpu(e)
                continue
            print("[gate] score failed:", str(e)[:100]); return None


def _emb_score(M, img, prompts):
    """THE picture-check maths, shared by score() and score_emb() so both always give the same number for the same frames:
    the best sigmoid over frames x wordings, 4 decimals (img / txt come back on the CPU - _OnDevice - so this is CPU maths)"""
    import torch
    txt = _text_emb(M, prompts)
    m = M["m"]
    logits = img @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())   # detach: no torch warning
    return round(float(torch.sigmoid(logits).max()), 4)


def clip_emb(path):
    """the frame embeddings score() judged `path` by (the same 2 frames at 0.3 / 0.7, from its disk cache when score() just made
    them) - kept by fetch's reject memory so another shot can re-judge this moment for ITS words without downloading it again.
    None = no picture check here (RONA_NO_GATE, no model, no frames, an error)."""
    if os.environ.get("RONA_NO_GATE"):
        return None
    M = _load()
    if not M:
        return None
    for attempt in (0, 1):
        try:
            return _image_emb(M, path, (0.3, 0.7), cache=not _throwaway(path))
        except Exception as e:
            if attempt == 0 and M.get("dev") == "cuda" and _cuda_err(e):
                _gpu_to_cpu(e)
                continue
            return None


# footage round 3, gap 20: a picture miss's frame embeddings named for a LATER run. fetch's rejected.jsonl row keeps the name of
# the disk cache entry clip_emb / score() wrote (e_<fkey>.json), never the numbers (~6 KB a moment): a redo / a later fetch reads
# the row back and re-scores that moment for ITS shot's words (score_emb - the same fp32 maths, so the same number). An entry
# pruned meanwhile (21 days unused, _prune) or another model / frame maths (EMB_VER in the row) = no skip: downloaded as before.
EMB_VER = f"{MODEL}/{_GATE_V}"


def emb_key(path):
    """the disk cache entry holding `path`'s frame embeddings (clip_emb's: frames 0.3 / 0.7) - None when it is never cached (a
    temp copy, RONA_NO_GATE_CACHE) or the file is gone. Asked while the clip is still at `path` (the key holds its path / size /
    mtime): before fetch moves it to the weak-clip slot or deletes it"""
    if os.environ.get("RONA_NO_GATE_CACHE") or _throwaway(path):
        return None
    try:
        return "e_" + _fkey(path, (0.3, 0.7)) + ".json"
    except OSError:
        return None


def emb_load(key):
    """the frame embeddings emb_key named (a CPU tensor, as clip_emb gives them), or None (the entry is gone, the check is off, or
    the name is not one of ours - a row's text never reads another file: only "e_<40 hex>.json" inside the cache folder)"""
    if os.environ.get("RONA_NO_GATE") or not isinstance(key, str) or not re.fullmatch(r"e_[0-9a-f]{40}\.json", key):
        return None
    c = _cache_get(key)
    if not c:
        return None
    try:
        import torch
        return torch.tensor(c, dtype=torch.float32)
    except Exception:
        return None


def score_emb(img, texts):
    """score() for frames already embedded (clip_emb): the same prompts and the same maths (_emb_score), so it gives exactly
    what score() gives for those frames - for another shot's `texts`. None when the check is unavailable (as score())."""
    texts = [t for t in (texts or []) if t and t.strip()]
    if os.environ.get("RONA_NO_GATE") or not texts:
        return None
    if img is None:
        return 0.0                                    # (score(): a clip with no frames scores 0.0)
    M = _load()
    if not M:
        return None
    prompts = ["a photo of " + t.strip().lower() for t in texts]
    for attempt in (0, 1):
        try:
            return _emb_score(M, img, prompts)
        except Exception as e:
            if attempt == 0 and M.get("dev") == "cuda" and _cuda_err(e):
                _gpu_to_cpu(e)
                continue
            print("[gate] score failed:", str(e)[:100]); return None


_PICS, _PICS_LOCK = {}, threading.Lock()   # (video id, n tiles) -> its storyboard tiles' picture embeddings (score_pics_cached)
_PICS_MAX = 120


def score_pics_cached(key, ims, texts):
    """score_pics with the pictures' embeddings kept per key (a film's storyboard tiles: studio.moments): the same film scanned
    again for another shot costs one text pass and a product instead of embedding its ~100-300 tiles again - 32-44 s a scan on a
    CPU-only PC, and 26-34 % of the scans of two real runs were such repeats (2026-11-09). The same embeddings and maths as
    score_pics: the same scores. key None -> score_pics."""
    texts = [t for t in (texts or []) if t and t.strip()]
    if key is None or os.environ.get("RONA_NO_GATE") or not texts or not ims:
        return score_pics(ims, texts)
    M = _load()
    if not M:
        return None
    import torch
    prompts = ["a photo of " + t.strip().lower() for t in texts]
    k = (key, len(ims))
    for attempt in (0, 1):
        try:
            with _PICS_LOCK:
                e = _PICS.get(k)
            if e is None:
                parts = []
                for i in range(0, len(ims), 32):
                    with torch.no_grad():
                        parts.append(torch.nn.functional.normalize(
                            M["m"].get_image_features(**M["p"](images=ims[i:i + 32], return_tensors="pt")).float(), dim=-1))
                e = torch.cat(parts).cpu()
                with _PICS_LOCK:
                    if len(_PICS) >= _PICS_MAX:
                        _PICS.pop(next(iter(_PICS)))
                    _PICS[k] = e
            txt = _text_emb(M, prompts)
            m = M["m"]
            out = []
            for i in range(0, len(e), 32):                # the same 32-row products as score_pics: bit-identical scores
                with torch.no_grad():
                    lg = e[i:i + 32].to(txt.device) @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())
                out += [round(float(v), 4) for v in torch.sigmoid(lg).max(dim=1).values]
            return out
        except Exception as ex:
            if attempt == 0 and M.get("dev") == "cuda" and _cuda_err(ex):
                _gpu_to_cpu(ex)
                continue
            print("[gate] score failed:", str(ex)[:100]); return None


def score_pics(ims, texts):
    """score() for loose PIL pictures (a film's storyboard tiles - studio.moments): the best sigmoid over the wordings for EACH
    picture, the same prompts and maths as score(). None when the check is unavailable."""
    texts = [t for t in (texts or []) if t and t.strip()]
    if os.environ.get("RONA_NO_GATE") or not texts or not ims:
        return None
    M = _load()
    if not M:
        return None
    import torch
    prompts = ["a photo of " + t.strip().lower() for t in texts]
    for attempt in (0, 1):
        try:
            out = []
            for i in range(0, len(ims), 32):
                with torch.no_grad():
                    e = torch.nn.functional.normalize(
                        M["m"].get_image_features(**M["p"](images=ims[i:i + 32], return_tensors="pt")).float(), dim=-1)
                txt = _text_emb(M, prompts)
                m = M["m"]
                lg = e @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())
                out += [round(float(v), 4) for v in torch.sigmoid(lg).max(dim=1).values]
            return out
        except Exception as e:
            if attempt == 0 and M.get("dev") == "cuda" and _cuda_err(e):
                _gpu_to_cpu(e)
                continue
            print("[gate] score failed:", str(e)[:100]); return None


def foreign(lang):
    """the video's language (studio.vlang.video_lang's answer - a fetch's cx.lang) names a language that is not English: "fr",
    "es", "ja" ... (2026-11-16, bug mwf3kh6m: on a French voice-over every closest clip and every hit of a generic search was
    refused for sharing no word with the line - the searches and these checks are English). "" = vlang's "not English, a language
    it has no words for" (an old Russian, Polish, Turkish words.json: its review, 2026-11-16 - it was read as English and kept the
    bug) = not English too. None (not read: a context built by hand) / "en" = English, as before"""
    return lang is not None and lang != "en"


def wanted(shot, lang=None):
    """What a shot must show: its must_show + first two search queries, minus stock-search words. 2026-11-16 (bug mwf3kh6m): the
    planner's English caption must_show_en first when the shot has one (a non-English voice-over's must_show is in its language -
    it is the shot's title card - and the picture check reads English); a shot of a non-English video (lang, foreign()) without
    one: its first 2 searches, never its must_show - never the third either (its review, 2026-11-16: the planner's "safe generic"
    last search passed any skyline as a Burj Khalifa line; an English shot is never scored by it). An English shot as before."""
    junk = re.compile(r"\b(4k|hd|footage|b-?roll|stock|drone|cinematic|no copyright|free|video|clip|close up)\b", re.I)
    en = shot.get("must_show_en")
    if isinstance(en, str) and en.strip():
        out = [en] + list(shot.get("queries", [])[:2])
    elif foreign(lang):
        out = list(shot.get("queries", [])[:2])
    else:
        out = [shot["must_show"]] if isinstance(shot.get("must_show"), str) else list(shot.get("must_show") or [])
        out += shot.get("queries", [])[:2]
    return list(dict.fromkeys(re.sub(r"\s+", " ", junk.sub("", q)).strip() for q in out if q and junk.sub("", q).strip()))


def soft_worse(new, old):
    """the soft-miss score test - ONE for review._redo_check's guard and fetch's old-clip bars (the closest clip, a soft redo shot's
    photo picks): True = the new pick does not show the line better than the old clip (both scored for the same words, wanted()):
    it scores lower, or both are under NEAR_ZERO (a tie - the old clip stays). None on either side = no test (False).
    (footage round 3, gap 3. The tie's direction is NOT decided: it sits next to gap 19, Rona's soft-miss policy - built as the
    mapper proposed, matching _old_beats' `<=` and the redo's "none can end up worse"; letting a near-zero tie through is the
    one-line flip `return new < old and not (new < NEAR_ZERO and old < NEAR_ZERO)`)"""
    if new is None or old is None:
        return False
    return new < old or (new < NEAR_ZERO and old < NEAR_ZERO)


STILL_BITS = 6        # file_reason: 3 frames this close (bits of 71) go on to freezedetect (it decides "still image")


def file_reason(path):
    """Mostly black, or a still image posing as a video (None = fine)."""
    e = memo_black(path)                              # (prefetch's pass: the same filter on the same decode)
    if e is None:
        e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", BLACK_VF, "-an", "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace").stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0
    black = sum(float(x) for x in re.findall(r"black_duration:([\d.]+)", e))
    if dur and black / dur >= 0.3:
        return f"mostly black ({black:.1f} of {dur:.1f} s)"
    try:
        ims = [im.convert("L").resize((9, 8)) for im in _frames(path, (0.2, 0.5, 0.8))]
        hashes = [tuple(a > b for a, b in zip(list(im.getdata())[0::1], list(im.getdata())[1::1])) for im in ims]
        # nearly the same 3 frames (a few of the 71 bits apart): a plain slide's flat background flips bits on the encoder's own
        # noise alone (x264 'veryfast' vs 'fast', NVENC vs x264 - 2026-11-09) - freezedetect below still has to see 2 s of freeze
        near = len(hashes) == 3 and all(sum(x != y for x, y in zip(hashes[0], h)) <= STILL_BITS for h in hashes[1:])
        if near and dur > 2:
            fr = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "freezedetect=n=0.002:d=2", "-an", "-f", "null", "-"],
                                capture_output=True, text=True, errors="replace").stderr
            if "freeze_start" in fr:
                return "still image, not moving footage"
    except Exception:
        pass
    return None


# ---- footage round 3, C gap 4: a picture shown INSIDE another video's black bars (a 4:3 / portrait photo pillarboxed in a 16:9
# upload, a Ken Burns pan over it) was never compared with the pictures on screen - fetch hashed photos only (pic_hash cannot open
# a video). file_reason already refuses such a picture HELD still (freezedetect; also with a small moving box over it), so what is
# left is the MOVING kind. A bar = an edge column (pillarbox) / row (letterbox) that is dark AND flat, counted inward from the
# edge; both sides of similar width (shorts._bars' rule: a dark night / space scene's one dark side is no bar). Scratch-measured
# (synthetic 4:3 pictures pillarboxed at 1920x1080): a held picture's inside 1 bit from it, other pictures 20-37, a letterboxed
# moving test pattern 16+; a full frame has no bars - nothing compared. A blurred-background pillarbox (no black) is not seen.
BAR_Y = 16                   # a bar column / row: mean grey under this...
BAR_SD = 4.0                 # ...and this flat (JPEG noise on black ~1; a dark scene's edge has texture)
BAR_MIN = 0.04               # each bar at least this share of the width (pillarbox) / height (letterbox)
BAR_INNER = 0.25             # the picture between the bars at least this share of each side (a black frame is no box)
INNER_FR = ((0.2, 0.5, 0.8), 448)   # file_reason's 3 frames (CHECK_FRAMES: prefetched, in the memo when the fetch asks)


def _bar_box(g):
    """a grey frame (numpy H x W) -> (x0, x1, y0, y1) of the picture inside its pillar- / letterbox bars, or None (no bars)"""
    import numpy as np
    H, W = g.shape

    def run(m, s):                                    # bar lines counted inward from one edge
        bar = (m < BAR_Y) & (s < BAR_SD)
        return len(bar) if bar.all() else int(np.argmin(bar))
    cm, cs, rm, rs = g.mean(axis=0), g.std(axis=0), g.mean(axis=1), g.std(axis=1)
    l, r, t, b = run(cm, cs), run(cm[::-1], cs[::-1]), run(rm, rs), run(rm[::-1], rs[::-1])
    x0, x1, y0, y1 = 0, W, 0, H
    if l >= BAR_MIN * W and r >= BAR_MIN * W and abs(l - r) <= 0.02 * W + 2:
        x0, x1 = l, W - r
    if t >= BAR_MIN * H and b >= BAR_MIN * H and abs(t - b) <= 0.02 * H + 2:
        y0, y1 = t, H - b
    if (x0, x1, y0, y1) == (0, W, 0, H) or x1 - x0 < BAR_INNER * W or y1 - y0 < BAR_INNER * H:
        return None
    # (the code review of C gap 4: a round body on black sky - a planet, the Moon, the Sun, a glow - is boxed by its own sky, so
    # every corner of its box is bar-black too, and any evenly lit disk in its box hashed alike (0f0f0f0f0f0f0f0f): Jupiter refused
    # the Moon. A pillar- / letterboxed picture fills its box to the corners)
    cw, ch = max(1, (x1 - x0) // 10), max(1, (y1 - y0) // 10)
    cs = (g[y0:y0 + ch, x0:x0 + cw], g[y0:y0 + ch, x1 - cw:x1], g[y1 - ch:y1, x0:x0 + cw], g[y1 - ch:y1, x1 - cw:x1])
    if all(c.mean() < BAR_Y and c.std() < BAR_SD for c in cs):
        return None
    return x0, x1, y0, y1


def inner_pictures(path, decode=True):
    """the pictures inside a clip's pillar- / letterbox bars: a crop (PIL) of each of file_reason's 3 frames that has bars, [] when
    none has (or no frames, an error). decode=False reads the frame memo only (fetch: file_reason has just put these frames there
    from prefetch's decode - no new decode; a clip not in the memo is not compared)"""
    try:
        import numpy as np
        if decode:
            ims = _frames(path, *INNER_FR)
        else:
            v = _mget(_ckey(path), "f", (tuple(INNER_FR[0]), INNER_FR[1]))
            ims = _jpgs_pil(v) if v else []
        out = []
        for im in ims:
            box = _bar_box(np.asarray(im.convert("L"), dtype=np.float32))
            if box:
                out.append(im.crop((box[0], box[2], box[1], box[3])))
        return out
    except Exception:
        return []


# ---- a stock site's MARK in a reviewer's words (2026-11-15, bug mwi43ab8: "VIDEOHIVE across the middle"). Its review (2026-11-15):
# any stock-site name counted - "a 'Getty Images' photo credit", "a Getty Images still of another bank", "generic Shutterstock-style
# b-roll" banned a news channel from every shot and retired a subject film. The name counts next to mark wording only: "Shutterstock
# watermark", "a faint Envato Elements preview mark", "a watermark reading 'Pond5'", "VIDEOHIVE across the middle" - a credit, a
# photo or a look that names the site is no mark (a credit: the overlay rules', one shot / one take as any credit). Review 3
# (2026-11-15): the name WRITTEN on the picture is its mark too - "VIDEOHIVE written across the frame", "... stamped over the
# footage", "... repeated across the screen", "has videohive written on it", "'videohive' in large grey letters", "Storyblocks name
# repeated over the clip", "a faint videohive overlay", "VIDEOHIVE burnt in across the middle" (each was no mark at all, or no
# ban at once) - never a credit / photo / still / "-style" between the name and those words. (2026-11-16 review 4) A Getty credit
# described without "credit" next to the name - "'Getty Images' burnt into the lower right corner of the still", "... written in
# small type under it", "'GETTY IMAGES' in small letters in the bottom corner", "photo credit 'AFP / Getty Images' written below
# the picture" - banned a news channel from every shot after one shot and retired its subject film: those forms (and the overlay)
# need the mark's place on the picture (across / over it, in the middle, on it ...) or a mark's size (large, faint ...), never a
# credit's place or size after the name (_MARK_NOT: a corner, the bottom, an edge, under / below it, small, a credit, a caption)
_MARK_NOT = (r"(?!(?:(?!\s(?:and|plus|but|while|with)\s)[^.;\n])*?\b(?:corners?|bottom|lower|edges?|sides?|under(?:neath)?|"
             r"below|beneath|small|tiny|credits?|courtesy|captions?)\b)")   # (to the end of its clause)
_MARK_ON = (r"\s+(?:[\w'’-]+\s+){0,4}?(?:across|over|all over|through|on top of|diagonally|in the (?:middle|centre|center)|"
            r"on (?:it|them|the (?:clip|footage|frame|picture|image|video|graphic|screen)|every|each)|"
            r"in (?:large|big|huge|giant|massive|bold)\s+(?:[\w-]+\s+)?(?:letters|lettering|capitals|caps|type))\b")
STOCK_MARK_WORDS = (r"(?:" + STOCK_SITES + r")['’\"]?\s+(?:(?:faint|see[- ]through|semi[- ]?transparent|translucent|transparent|"
                    r"large|big|grey|gray|white|diagonal|repeated|tiled)\s+)?(?:preview\s+)?(?:watermark\w*|marks?|logos?|previews?|"
                    r"branding|overlays?" + _MARK_NOT + r")|"
                    r"(?:watermark\w*|preview\s+marks?|logos?)\W+(?:\w+\W+){0,2}?['‘’\"“]?(?:" + STOCK_SITES + r")|"
                    r"(?:" + STOCK_SITES + r")['’\"]?\s+(?:(?:text|letters|lettering|word|name)\s+)?(?:across|over|through|in)\s+"
                    r"(?:the|its|a|each|every)\s+(?:middle|centre|center|picture|frame|image|screen|whole|clip|footage|graphic)|"
                    r"(?:" + STOCK_SITES + r")['’\"]?\s+(?:(?:text|letters|lettering|word|name|logo)\s+)?(?:(?:is|are)\s+)?"
                    r"(?:(?:repeated|tiled|plastered|splashed|emblazoned)|(?:written|stamped|scrawled|overlaid|overlayed|superimposed|"
                    r"burn(?:t|ed)[- ]?in(?:to)?|baked[- ]in(?:to)?)" + _MARK_ON + r")" + _MARK_NOT + r"|"
                    r"(?:" + STOCK_SITES + r")['’\"]?\s+in\s+(?=(?:[\w-]+\s+){0,2}?(?:large|big|huge|giant|massive|faint|see[- ]through|"
                    r"semi[- ]?transparent|translucent|transparent|diagonal)\b)(?:[\w-]+\s+){0,3}?(?:letters|lettering|capitals|caps|"
                    r"type)" + _MARK_NOT)
STOCK_MARK = re.compile(r"\b(?:" + STOCK_MARK_WORDS + r")\b", re.I)
# (2026-11-16 review 4) a stock site's mark bans its uploader from every shot at once (review._mark_chans) only when the verdict
# puts it across the picture - never placed in a corner / at an edge / the bottom / a side, small, or a credit, in the clause that
# names it: a news channel's still with an agency's corner mark waits for MARK_SHOTS like any mark. And a news channel is more than
# "news" in its name: a news outlet's / agency's own channel (CNN, Reuters, Associated Press, Bloomberg Television, The Guardian ...)
_STOCK_CORNER = re.compile(r"\b(?:corners?|bottom|lower|edges?|sides?|small|tiny|credits?|courtesy|captions?|under(?:neath)?|below|"
                           r"beneath)\b|©", re.I)
_CLAUSE = re.compile(r"[.;\n]|\s(?:and|plus|but|while|with)\s", re.I)   # (never a comma: "... watermark, bottom right")
_NEWS_CHAN = re.compile(r"news|cnn|reuters|bloomberg|cnbc|bbc|associatedpress|aparchive|^ap$|guardian|aljazeera|wsj|wallstreetjournal|"
                        r"financialtimes|nytimes|newyorktimes|washingtonpost|nbc|cbs|^abc|foxbusiness|^fox\d|pbs|npr|cspan|"
                        r"60minutes|economist|axios|politico|forbes|techcrunch|theverge|businessinsider|yahoofinance|^itv|channel4|"
                        r"^cbc|^ctv|nhk|wion|ndtv|trtworld|cgtn|france24|^dw|euronews")


def stock_mark_wide(problem):
    """a reviewer's verdict naming a stock site's mark ACROSS the picture (STOCK_MARK, its clause placing it in no corner, at no
    edge, never small or a credit) -> True: the re-uploader is banned at once (review._mark_chans, 2026-11-16 review 4)"""
    p = str(problem or "")
    for m in STOCK_MARK.finditer(p):
        cuts = [c.end() for c in _CLAUSE.finditer(p, 0, m.start())]
        nxt = _CLAUSE.search(p, m.end())
        if not _STOCK_CORNER.search(p[cuts[-1] if cuts else 0:nxt.start() if nxt else len(p)]):
            return True
    return False


def news_channel(channel):
    """a news channel (its name says news, or it is a news outlet's / agency's own: CNN, Reuters, AP, Bloomberg, BBC, The Guardian
    ...) -> True (2026-11-16 review 4: its one licensed still with an agency's mark is never a re-upload banned at once)"""
    return bool(_NEWS_CHAN.search(re.sub(r"[^a-z0-9]", "", str(channel or "").lower())))

# ---- a burnt-in MARK in a reviewer's / a fetch's words (footage round 3, gap 23: "a see-through mark in the corner", "the drone
# company's coloured emblem" were classed as slides - no channel ban, no forced overlay check). Never a bare "mark": bite / tide /
# skid marks, "Mark ...", a question mark, a landmark are scene words. Shared by review._OVL_WHY (and the subject films' retire rule).
MARK_WORDS = (r"emblems?|"
              r"(?:see[- ]through|semi[- ]?transparent|translucent|transparent|faint|ghost(?:ed|ly)?|corner|channel|station|tv|"
              r"broadcaster|network|company|brand|uploader|creator|owner|studio|drone[- ]company|drone[- ]operator)(?:'s|s')?[- ]"
              r"(?:\w+[- ])?marks?|"
              r"marks? (?:in|on|at|across) (?:the |a |its |each |every )?(?:top|bottom|upper|lower|left|right|corner|edge|frame|picture)\w*|"
              + STOCK_MARK_WORDS)   # (a stock site's mark, above - never its name alone: 2026-11-15 review)

# ---- slides / document pages (2026-10-25): a student's slide passed every check - static (no cut), faces under 9 % of the width,
# animated (no freeze), and SigLIP read its title text ("POWER SYSTEM") as a match for power lines.
DOC_WORDS = re.compile(r"\b(slides?|presentations?|powerpoint|documents?|paperwork|letters?|contracts?|newspapers?|headlines?|"
                       r"articles?|screens?|websites?|web ?pages?|text|signage|street signs?|menus?|receipts?|charts?|spreadsheets?|"
                       r"lectures?|class(room)?|whiteboard|blackboard|books?|subtitles?|dashboards?|displays?|gauges?|"
                       # screen content (2026-10-26: a hacker / code-screen stock clip was refused as a slide for lines about
                       # hackers, code and phishing - lines of text on a dark screen IS the footage there). Not the TOPIC words
                       # that put no text in the picture (member report 2026-11-10: data / data center, servers, AI / artificial
                       # intelligence, networks, algorithms, virus turned the logo, ticker and slide checks off for every shot
                       # of an AI data-center video - a drone company's logo, a Fox Business ticker and a Bloomberg chart went
                       # through unchecked, in the first fetch and in the redo); a hacker / leak / scam line keeps its words
                       r"cod(e|es|ing)|coders?|programm(er|ers|ing)|hack\w*|cyber\w*|terminals?|computers?|laptops?|software|apps?|"
                       r"e-?mails?|inbox|passwords?|phishing|malware|ransomware|crypto\w*|bitcoin|blockchain|trading|"
                       r"traders?|stock market|tickers?|internet|online|leak(s|ed)?|scam\w*|fraud\w*|"
                       # filmed documents (2026-10-26 review: a treaty / charter / manuscript line had no word above) - a royal
                       # charter, never a charter jet / flight / boat (member report 2026-11-10: a Learjet video's "charter jet"
                       # searches had no overlay check)
                       r"treat(y|ies)|constitutions?|declarations?|manuscripts?|"
                       r"charters?(?!\s+(?:jets?|flights?|planes?|aircraft|airlines?|operators?|boats?|yachts?|bus(?:es)?|cruises?|"
                       r"trips?|fishing|services?|compan(?:y|ies)|schools?)\b)|magna carta|scrolls?|maps?|"
                       r"certificates?|passports?|diplomas?|title deeds?|telegrams?|ledgers?|petitions?|proclamations?|edicts?|decrees?|"
                       r"handwriting|handwritten|inscriptions?|parchments?|papyrus|codex|bible|scriptures?|memos?|notebooks?|"
                       r"diar(y|ies)|journals?|blueprints?|tickets?|invoices?|bills? of \w+|bank ?notes?|banknotes?|"
                       r"magazines?|pamphlets?|posters?|leaflets?|flyers?|newsprint|front pages?|telex)\b"
                       # 'breach' only with a data / security word anywhere in the line (footage round 3, gap 30: "a great white
                       # breaches" turned the logo, caption and slide checks off for a shark line); hack / cyber / leak / password /
                       # phishing / ransomware keep theirs above. Never bare "accounts" / "records" (eyewitness accounts, on record)
                       r"|^(?=[\s\S]*\bbreach(?:es)?\b)(?=[\s\S]*\b(?:data|security|privacy|databases?|credentials|"
                       r"personal (?:information|details)|(?:customer|medical|user|patient) records)\b)", re.I)
# the words of a line about on-screen text itself (2026-11-15, bug mwi43ab8): a text-only screen IS its footage - code, a hacker's
# terminal, a website, subtitles, a slide. A line about a book / letter / document keeps a light page (a scan), never a dark
# text screen: a chapter list typed on black reached a member's video on a line about a book (slide_reason). Its review
# (2026-11-15): on-screen content only - a topic word ("online", "internet", "app", "computer", "crypto", "scam", "text", "screen"
# ...: a video ABOUT them shows people and places) kept the bug's download screen and chapter list on every shot of an online /
# internet video - and read from the LINE only (LineWords), never from the video's subject or the searches
SCREEN_WORDS = re.compile(r"\b(slides?|slideshows?|presentations?|powerpoint|websites?|web ?(?:pages?|sites?)|homepages?|"
                          r"screen ?(?:recordings?|captures?|grabs?|shots?)|on[- ]screen|"
                          r"(?:computer|phone|laptop|monitor|terminal|tablet|tv|trading|security|lock|login|log-in|loading|error|home) "
                          r"screens?|subtitles?|closed captions?|cod(?:e|es|ing)|coders?|programm(?:er|ers|ing)|terminals?|"
                          r"command[- ]lines?|hack\w*|cyber\w*|malware|ransomware|phishing|passwords?|e-?mails?|inbox|text messages?|"
                          r"spreadsheets?|whiteboards?|blackboards?|chalkboards?)\b", re.I)
# the light page a line about a document keeps (slide_reason): the PAPER it names - a letter, a book, a newspaper, a contract, a
# map, a diary ... (DOC_WORDS' filmed documents). (2026-11-15 review 3) Never DOC_WORDS' topic or screen words - "app", "online",
# "internet", "computer", "crypto", "scam", "text", "screen", "display": a white 3-line end screen ("THANKS FOR WATCHING / NEW
# VIDEOS EVERY FRIDAY / SUBSCRIBE FOR MORE") and a chapter list typed dark on a light page passed on "He downloaded the app ..." and
# "... gambling online ...", in the fetch and in the redo after the reviewer refused a card
PAGE_WORDS = re.compile(r"\b(documents?|paperwork|letters?|contracts?|newspapers?|headlines?|articles?|menus?|receipts?|books?|"
                        r"treat(?:y|ies)|constitutions?|declarations?|manuscripts?|magna carta|scrolls?|maps?|"
                        r"charters?(?!\s+(?:jets?|flights?|planes?|aircraft|airlines?|operators?|boats?|yachts?|bus(?:es)?|cruises?|"
                        r"trips?|fishing|services?|compan(?:y|ies)|schools?)\b)|"
                        r"certificates?|passports?|diplomas?|title deeds?|telegrams?|ledgers?|petitions?|proclamations?|edicts?|"
                        r"decrees?|handwriting|handwritten|inscriptions?|parchments?|papyrus|codex|bible|scriptures?|memos?|"
                        r"notebooks?|diar(?:y|ies)|journals?|blueprints?|tickets?|invoices?|bills? of \w+|bank ?notes?|banknotes?|"
                        r"magazines?|pamphlets?|posters?|leaflets?|flyers?|newsprint|front pages?|telex|"
                        # (2026-11-16 review 4: the document nouns that are no topic word - "The leaked report showed ...", "The
                        # full text of the agreement ...", a transcript, an indictment, a dossier, a court filing, its pages)
                        r"reports?|transcripts?|indictments?|dossiers?|filings?|pages|papers|the\s+(?:full\s+)?text\s+of)\b", re.I)


class LineWords(str):
    """the words a clip is judged by - the video's subject + what is said over the shot + its searches, as the fetch builds them -
    that also carry the LINE alone (.said). The text-only screen test reads only .said (2026-11-15 review: the subject "online
    gambling" or a search's "app" kept the bug's own text screens on every shot); every other check reads the whole string, as
    before. A plain string is the line itself (a selftest, a caller with the line only)"""
    said = None

    def __new__(cls, words, said=""):
        o = str.__new__(cls, words or "")
        o.said = str(said or "")
        return o


SCREEN_MOMENT = "text screen at this moment"   # (slide_reason: ONE of the 3 frames - that moment's, never the video's)

# SigLIP wordings that told slides from footage best (2026-10-25: 6 made-up student / bullet / document slides vs 192 real clips on
# the owner's PC - "text on a plain background": slides up to 0.28, real footage at most 0.021, 99 % under 0.005). Weak alone (a
# slide with photos scored 0.0001), so it is the second opinion; the pixel test (slide_reason) is the detector. It refuses on its
# own above SLIDE_P (2026-10-26: 0 of 318 real clips - highest 0.021 - and 0 of 9 made-up slides went over 0.15: a backstop).
SLIDE_PROMPTS = ("text on a plain background", "a screenshot of a slide", "a photo of a presentation slide", "a document with text")
SLIDE_P = 0.15              # SigLIP: above this (and far above the wanted score) = a slide / document page


SLIDE_W = 960               # the slide test reads letters: 40 px names on a 1080p slide are 9 px at 448 (merged), 20 px at 960


def _text_lines(g, k=None):
    """lines of text in a grey frame: thin high-contrast strokes - dark on light (black-hat) and light on dark (top-hat), each on
    its own (together they merge the letters) - closed sideways into lines; a line = several glyphs of similar height side by
    side, >= 3.5x as wide as tall, made of LETTERS: not a row of solid blobs, not a row of a regular grid (_lattice: lit windows,
    tiles, seats, lights) -> [(x0, x1, y0, y1)]. Sizes scale with the frame width (tuned at 448 px); k = the letter scale itself
    (width / 896: letters half that size - _median_text's small-print pass)."""
    import numpy as np
    import cv2
    k = k or g.shape[1] / 448.0
    ker = cv2.getStructuringElement(cv2.MORPH_RECT, (int(15 * k) | 1, int(15 * k) | 1))
    out = []
    for op in (cv2.MORPH_BLACKHAT, cv2.MORPH_TOPHAT):
        strokes = (cv2.morphologyEx(g, op, ker) > 60).astype(np.uint8)
        n, lab, st, cen = cv2.connectedComponentsWithStats(strokes, connectivity=8)
        glyph = np.zeros(n, bool)
        for i in range(1, n):
            x, y, w, h, a = st[i]
            glyph[i] = 4 * k <= h <= 40 * k and 1 <= w <= 40 * k and a >= 5 * k * k and w <= 2.5 * h + 2 * k
        keep = glyph[lab].astype(np.uint8)
        closed = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (int(9 * k) | 1, 1)))
        m, _, ls, _ = cv2.connectedComponentsWithStats(closed, connectivity=8)
        rows = []
        for j in range(1, m):
            x, y, w, h, a = ls[j]
            if not (5 * k <= h <= 40 * k and w >= max(30 * k, 3.5 * h)):
                continue
            ids = [i for i in np.unique(lab[y:y + h, x:x + w]) if i and glyph[i]]
            hs = np.array([st[i][3] for i in ids], dtype=float)
            fill = float(keep[y:y + h, x:x + w].mean())          # ink share inside the line (text 0.2-0.7)
            if len(ids) >= 4 and hs.std() <= 0.35 * np.median(hs) + k and 0.12 <= fill <= 0.85:
                rows.append(((int(x), int(x + w), int(y), int(y + h)), ids))
        grid = _lattice(rows, lab, st, cen, g if op == cv2.MORPH_TOPHAT else 255 - g)
        out += [box for r, (box, ids) in enumerate(rows) if r not in grid]
    return out


BLOB_HULL = 0.83           # letters are strokes: a glyph fills 0.57-0.74 of its convex hull (median per line on made-up slides;
                           # 0.8 at most); a lit window - with curtains, transom bars, blur - is a solid blob: 0.90-1.0 (2026-10-26:
                           # 750 synthetic facade frames - 23,000 rows, 5 % under 0.90 - and a real night tower). Heavy fonts
                           # (Impact, Arial Black, Segoe Black, Franklin Heavy, Rockwell Bold, Anton) fill 0.83-0.95 too - they keep
                           # what lit windows never have: ONE ink, and letters set close together:
INK_SPREAD = 0.02          # glyph peak brightness spread (MAD / median) - one ink: <= 0.017 on 1,800 heavy-font slide rows
                           # (95 %); lit windows are separate lamps: median 0.06-0.09, 5 % under 0.02
BLOB_GAP = 0.3             # gap between neighbouring glyphs / their height - letters: median 0.10, 95 % 0.24; windows have wall
                           # between them: median 0.45, 5 % under 0.39 (the real tower's blurred windows sit closer - 0.16 -,
                           # their ink spread gives them away)
GRID_LIFT = 2.0            # a grid row's gaps fall on the next row's gaps >= 2x more often than chance (text lines: ~1)


def _hull_fill(lab, st, i):
    """the share of a glyph's convex hull that its pixels fill (letters 0.4-0.75, a solid block / trapezoid / blob ~0.9-1.0)"""
    import numpy as np
    import cv2
    x, y, w, h, a = st[i]
    msk = (lab[y:y + h, x:x + w] == i).astype(np.uint8)
    cs, _ = cv2.findContours(msk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return 1.0
    hull = np.zeros_like(msk)
    cv2.fillPoly(hull, [cv2.convexHull(np.vstack(cs))], 1)
    return float(a) / max(int(hull.sum()), 1)


def _lattice(rows, lab, st, cen, ink):
    """indexes of the candidate rows that are not text (2026-10-26 verify: lit windows with curtains / transom bars / soft focus
    and rows that do not line up still read as letters by width or box fill):
    - blobs: the row's glyphs are solid shapes, not strokes (median hull fill >= BLOB_HULL) and not one ink set close together
      like a heavy font (peak brightness spread >= INK_SPREAD or gaps >= BLOB_GAP x their height) - lit windows, lamps,
      headlights;
    - a grid: the row and the row above / below it are regular rows of one size (equal heights, near-equal widths, a steady pitch
      - every gap a multiple of it) with the same pitch, and their gaps line up (GRID_LIFT) - window frames, tiles, seats, panels.
    A line of text has letters of different shapes and widths, word gaps anywhere, and a different text on the next line."""
    import numpy as np
    bad = set()
    info = []
    for r, (box, ids) in enumerate(rows):
        some = ids[::max(1, len(ids) // 12)]                                  # 12+ glyphs are enough for the medians
        if np.median([_hull_fill(lab, st, i) for i in some]) >= BLOB_HULL:
            sp = sorted((st[i][0], st[i][0] + st[i][2]) for i in ids)
            gap = np.median([max(b0 - a1, 0) for (_, a1), (b0, _) in zip(sp, sp[1:])]) / max(np.median([st[i][3] for i in ids]), 1)
            lamps = gap >= BLOB_GAP
            if not lamps:                                                    # the brightest tenth of each glyph: its ink
                pk = np.array([np.percentile(ink[y:y + h, x:x + w][lab[y:y + h, x:x + w] == i], 90)
                               for i in ids for x, y, w, h, _ in (st[i],)], dtype=float)
                lamps = np.median(np.abs(pk - np.median(pk))) >= INK_SPREAD * max(np.median(pk), 1)
            if lamps:
                bad.add(r)
                info.append((False, 0.0, 0.0, []))
                continue
        hs = np.array([st[i][3] for i in ids], dtype=float)
        ws = np.array([st[i][2] for i in ids], dtype=float)
        xs = np.sort(np.array([cen[i][0] for i in ids], dtype=float))
        d = np.diff(xs)
        p = float(np.median(d)) if len(d) else 0.0
        steady = p > 0 and np.mean(np.abs(d / p - np.round(d / p)) <= 0.15) >= 0.8
        regular = steady and hs.std() <= 0.06 * hs.mean() and ws.std() <= 0.12 * ws.mean()
        info.append((regular, float(np.median(hs)), p, [(st[i][0], st[i][0] + st[i][2]) for i in ids]))
    for r, (box, _) in enumerate(rows):
        reg, hm, p, spans = info[r]
        if not reg or r in bad:
            continue
        for q, (box2, _) in enumerate(rows):
            reg2, hm2, p2, spans2 = info[q]
            if q == r or not reg2 or abs(hm - hm2) > 0.1 * hm or abs(p - p2) > 0.1 * p:
                continue
            dy = abs((box[2] + box[3]) - (box2[2] + box2[3])) / 2.0
            lo, hi = max(box[0], box2[0]), min(box[1], box2[1])
            if not (hm <= dy <= 4 * hm) or hi - lo < 2 * p:
                continue
            a_ink = np.zeros(hi - lo, bool)
            b_ink = np.zeros(hi - lo, bool)
            for x0, x1 in spans:
                a_ink[max(x0 - lo, 0):max(min(x1, hi) - lo, 0)] = True
            for x0, x1 in spans2:
                b_ink[max(x0 - lo, 0):max(min(x1, hi) - lo, 0)] = True
            ga, gb = ~a_ink, ~b_ink
            if ga.sum() and (ga & gb).sum() / ga.sum() >= GRID_LIFT * max(gb.mean(), 0.05):
                bad.update((r, q))
                break
    return bad


SMOOTH = 0.97              # background smoothness of a gradient slide theme (2026-10-26: made-up gradient / flat slides 0.987-0.994;
                           # frames of real footage WITH >= 3 aligned text lines at most 0.945, in 352 clips on the owner's PC)
TEXT_SCREEN_ONE = 0.985    # ONE line of text on a screen this smooth outside it (and >= 0.8 of it one or two colours) = a title / end
                           # card (2026-11-15: made-up download / title screens 0.988-0.996; a sign in a street 0.28)
DARK_SCREEN = 70           # a text screen whose main colour's grey level is under this is dark: white / coloured letters on black / navy
# No extra rule for near-black frames (a night-only smoothness bar, 2026-10-26, let dark student decks through: a photo box, a dark
# texture or a starfield behind the bullets is not smooth). The night frames it was for - lit windows - no longer give text lines
# (_lattice); text on a dark screen IS a text card: a hacker code-screen loop reads as one, and DOC_WORDS keeps it for lines about
# code, hackers, computers, crypto, the internet ...


def _smooth(im, lines, w):
    """the share of the picture outside the text lines that is smooth: within 1.5 grey levels of its blurred surroundings (448 px
    wide). A designed background (flat, or a PowerPoint gradient) is ~0.99; footage has grain, texture and edges."""
    import numpy as np
    import cv2
    g = np.asarray(im.convert("L").resize((448, max(2, round(448 * im.height / max(im.width, 1))))), dtype=np.float32)
    mask = np.zeros(g.shape, np.uint8)
    k = 448.0 / w
    for x0, x1, y0, y1 in lines:
        cv2.rectangle(mask, (int(x0 * k) - 3, int(y0 * k) - 3), (int(x1 * k) + 3, int(y1 * k) + 3), 1, -1)
    hp = np.abs(g - cv2.GaussianBlur(g, (0, 0), 2.0))[mask == 0]
    return float((hp < 1.5).mean()) if hp.size else 0.0


def _slide_frame(im):
    """(slide-like?, numbers) of one frame: a designed background - most of it on one or two plain colours (not sky / sea: their
    gradients spread over many colours), or smooth all over (a gradient theme: a blue-gradient bullet slide had only 0.47 on two
    colours) -, >= 3 lines of text, and >= 2 of them lined up (same left edge or same centre - a slide's layout; boats in a bay,
    railings, signs in a street are not)"""
    import numpy as np
    w = SLIDE_W
    g = np.asarray(im.convert("L").resize((w, max(2, round(w * im.height / max(im.width, 1))))), dtype=np.uint8)
    h = g.shape[0]
    rgb = np.asarray(im.convert("RGB").resize((448, max(2, round(448 * h / w)))), dtype=np.uint8) // 32
    codes = rgb[..., 0].astype(np.int32) * 64 + rgb[..., 1] * 8 + rgb[..., 2]
    top2 = float(np.sort(np.bincount(codes.ravel(), minlength=512))[-2:].sum() / codes.size)
    lines = _text_lines(g)
    k = w / 448.0
    aligned = 0
    for i, (x0, x1, y0, y1) in enumerate(lines):
        if any(j != i and (abs(x0 - a0) <= 6 * k or abs((x0 + x1) - (a0 + a1)) <= 12 * k) and abs(y0 - b0) >= 8 * k
               for j, (a0, a1, b0, b1) in enumerate(lines)):
            aligned += 1
    cover = sum(x1 - x0 for x0, x1, _, _ in lines) / float(w)
    text = len(lines) >= 3 and aligned >= 2 and cover >= 0.8
    smooth = _smooth(im, lines, w) if text and top2 < 0.5 else None
    like = text and (top2 >= 0.5 or (smooth or 0) >= SMOOTH)
    # a TEXT-ONLY SCREEN (2026-11-15, bug mwi43ab8: a "to download this video click the link below" end screen and a book's chapter
    # list typed on black reached a member's video - 2 lines are no slide): lines of letters on a plain designed background with
    # nothing else on it - 2+ lines on one or two colours (top2) smooth everywhere outside the letters (SMOOTH, the slide test's own
    # bar: real footage with 3+ lines of text reached 0.945), or 1 line on a screen nearly all one colour and smoother still
    # (TEXT_SCREEN_ONE). dark = white / coloured letters on a dark background (its main colour under DARK_SCREEN)
    screen, dark = False, False
    if lines and top2 >= 0.5:
        sm = smooth if smooth is not None else _smooth(im, lines, w)
        screen = (len(lines) >= 2 and sm >= SMOOTH) or (top2 >= 0.8 and sm >= TEXT_SCREEN_ONE)
        main = int(np.bincount(codes.ravel(), minlength=512).argmax())
        dark = (0.299 * (main // 64) + 0.587 * (main // 8 % 8) + 0.114 * (main % 8)) * 32 + 16 < DARK_SCREEN
    return like, {"top2": round(top2, 2), "lines": len(lines), "aligned": aligned, "cover": round(cover, 2),
                  **({"smooth": round(smooth, 3)} if smooth is not None else {}),
                  **({"screen": True, "dark": dark, "rows": _rows(lines)} if screen else {})}


def _rows(lines):
    """the distinct rows of text among _text_lines' boxes (2026-11-16 review 4): its two passes (dark on light, light on dark) find
    bold letters' strokes AND their counters / gaps as lines at the same height - the bug's 2-line download screen counted 4-9 lines
    in Arial Bold, Montserrat Bold, Impact (only Anton, the selftest's font, counted 2). Boxes whose heights overlap by half the
    smaller one are one row - for the text-screen test's exemption only (the slide rule counts its lines as before)"""
    rows = []
    for y0, y1 in sorted((b[2], b[3]) for b in lines):
        if rows and min(y1, rows[-1][1]) - max(y0, rows[-1][0]) >= 0.5 * min(y1 - y0, rows[-1][1] - rows[-1][0]):
            rows[-1] = (min(y0, rows[-1][0]), max(y1, rows[-1][1]))
        else:
            rows.append((y0, y1))
    return len(rows)


def slide_reason(path, line_text=""):
    """a presentation slide / document page posing as footage -> the reason, else None. 3 frames (0.2 / 0.5 / 0.8, the frames
    file_reason decoded): rejected when 2 of 3 look like a slide, or 1 does and the clip barely moves. A line about slides,
    documents, screens, signs, lectures ... (DOC_WORDS) keeps it: those clips SHOULD show text. Needs OpenCV (else None).
    2026-11-15 (bug mwi43ab8): a TEXT-ONLY SCREEN in any of the 3 frames (_slide_frame "screen": a download / end screen, a list
    typed on a plain screen) is refused like a slide ("slide / text screen ..."). A line about code, a website, a slide ...
    (SCREEN_WORDS) keeps it; a line about documents / books / letters keeps a light page (a scan) but never a dark text screen - a
    list typed on black is no filmed book.
    Its review (2026-11-15): that exemption reads the LINE only - LineWords.said, never the video's subject or the searches - and
    only a screen of 3+ lines: a 1-2 line screen (a download / end / title / chapter card) is refused on any line. A text screen
    in ONE of the 3 frames is that moment's (SCREEN_MOMENT: the fetch tries another moment of the video - a trailer's title card,
    a chapter card between two scenes), in 2+ of them the video's ("slide / text screen ...": left as a deck). Review 3
    (2026-11-15): the light page is kept only on a line that names the paper itself (PAGE_WORDS: a letter, a book ...) - never on
    a topic word ("app", "online"): a white end screen of 3 lines is no page of a document."""
    doc = DOC_WORDS.search(line_text or "")                       # (the slide rule: the line, the subject, the searches - as before)
    said = getattr(line_text, "said", None)
    said = str(line_text or "") if said is None else said         # (the text-screen test: the line alone)
    keep_scr, keep_doc = SCREEN_WORDS.search(said), PAGE_WORDS.search(said)
    try:
        import numpy as np
        ims = _frames(path, (0.2, 0.5, 0.8), SLIDE_W)
        if len(ims) < 2:
            return None
        res = [_slide_frame(im) for im in ims]
        small = [np.asarray(im.convert("L").resize((64, 36)), dtype=np.float32) for im in ims]
        motion = float(np.mean([np.abs(a - b).mean() for a, b in zip(small, small[1:])]))
    except Exception:
        return None
    k = sum(1 for like, _ in res if like)
    if not doc and (k >= 2 or (k == 1 and motion < 4.0)):
        best = max((r for like, r in res if like), key=lambda r: r["lines"])
        return (f"slide / text card, not footage ({k} of {len(res)} frames: {best['lines']} lines of text on a plain background, "
                f"motion {motion:.1f})")
    scr = [r for _like, r in res if r.get("screen")                # (rows: distinct rows of text - 2026-11-16 review 4)
           and not (r.get("rows", r["lines"]) >= 3 and (keep_scr or (keep_doc and not r.get("dark"))))]
    if scr:
        best = max(scr, key=lambda r: r["lines"])
        what = (f"a text-only screen in {len(scr)} of {len(res)} frames: {best['lines']} line(s) of text on a plain "
                f"{'dark ' if best.get('dark') else ''}background, nothing else")
        if len(scr) == 1:
            return f"{SCREEN_MOMENT}, not footage ({what} - another moment of the video may be footage)"
        return f"slide / text screen, not footage ({what})"
    return None


# ---- another creator's overlay burnt into the clip (2026-11-04). A third of test 12's first-look misses (54 of 157) were channel
# watermarks / logos, burnt-in captions, title text, news tickers and ad banners, and the redo fixed only 39 % of them (nothing
# looked for them, so the new clip often carried one too). Tuned on 48 such clips the reviewers refused (tests 11 + 12, the same
# windows downloaded again) and 89 clips they passed: the mark test finds 15 of 25 watermarks with no false alarm (its one "clean"
# hit carried a real channel logo the reviewers had missed), the caption test half the captions and both news tickers with 1 false
# alarm in 89 (a diamond-plate floor read as a line of letters). OpenCV only - no model, no download.
MARK = dict(canny=(70, 180), merge=(13, 7), max_w=0.25, max_h=0.40, min_px=40, dens=0.12, dens_sure=0.16, steady=0.9,
            corner_x=0.30, corner_y=0.20, band=0.10,
            glyph=(8, 3, 40, 80, 8.0),   # _glyphs at 640 px: >= 8 px, 3-40 px tall, <= 80 px wide, at most 8:1 long
            margin=0.08)                 # (footage round 3, gap 28 'm08', LOG ONLY - overlay_more's hint: the letter pass also in a
#                                          BOTTOM corner, inside the bottom 8 % and the left / right 8 %; +3 synthetic marks over
#                                          mark4, 0 real ones, and g7's probe saw a phone UI there on a library clip: never a refusal)
CAPTION = dict(y=0.62, w=0.14, cx=(0.2, 0.8), frames=2, crop=0.55,
               wide=0.35,                # (footage round 3, gap 27 'cap1', measured 2026-11-12: ONE frame with a centred line this
               #                           wide counts - a single 1.5 s subtitle is in 1 of the 5 frames: 8 of 11 synthetic caught,
               #                           today 1; ediacaran-B0#7's "Mistaken Point cliffs" title. overlay_more only, the redo path)
               left=(0.10, 0.70))        # (gap 27 'capleft any', LOG ONLY: a line starting in the left 10 %, from 70 % down, in >= 2
#                                          of 5 frames - 6 of 11 static credit lines, but a sign / a boat's name / a scoreboard reads
#                                          the same and nothing here measured them; "capleft as specified" - the line must change -
#                                          never fired: _same_line reads left-aligned subtitles as one line. Dropped)


def _mark(gs, p=MARK, glyph=False, need=None, bottom=False, corner=True):
    """a static mark - a channel logo / watermark / static title / ticker band - in grey frames of one clip (640 px wide) -> its
    (x, y, w, h, place, density) or None. Its edges sit on the same pixels in every frame (1 px leeway) while the picture moves;
    merged into one patch, it is in a corner or a top / bottom band, small (<= 25 % x 40 % of the frame), dense with strokes
    (>= 12 % of its box: letters, a logo - a still piece of the scene, a dashboard, a mirror is sparse) and steadier than the
    picture around it (or very dense: >= 16 %). The 89 clean clips of the tuning: a tripod shot's sign / a POV ride's handlebars
    and mirrors failed density or steadiness; a petrol pump next to a helmet cam failed steadiness.
    glyph=True: the same rules on the letter-sized persistent pieces only (_glyphs) - member report 2026-11-10: in a static or slow
    shot the scene's own steady edges (a room's lines, a road, a roof) persist too, the merge glued a re-uploader's "TDG" box to
    them into one frame-wide patch and it was skipped as "too big" (camera motion 0.2-0.8 px between the frames). That pass counts
    a patch only in a TOP corner / band (a shot's foreground holds the scene's own steady letters: a NO TRESPASSING sign on an
    airport fence in a tripod shot, a cockpit's instrument panel and dashboard in a POV - the steadiness test cannot tell them from
    a logo) and only one the frame's edge does not cut (a piece of the scene running out of the picture: window blinds, a gas
    station canopy). Measured on 160 real frames held still + this PC's 263 project clips: without these two rules it refused 9
    such scene parts (and 4 real overlays); with them none of the 9 (and 1 of the 4: another channel's spec box over a boat test,
    top right - a LiveLeak mark and an FPS counter at the frame's edge, a game menu at the bottom are left to the line check); the
    TDG box (top right) is refused. overlay_reason runs it after _captions.
    need = n frames out of len(gs) (footage round 3, gap 28 / C gap 1 'mark4', gate.overlay_more only - the redo path): a mark that
    appears after the first frame (a see-through corner logo from 1.0 s) is in 4 of the 5 - the edges must be in >= need frames,
    the middle one included, and the patch must not touch the frame's edge: the 3 scene parts 4 of 5 frames found on dirty film
    takes (an Earth render, a frond cut by the edge, bubbles at the edge) all touched it (measured 2026-11-12: 12 new of 22 late
    synthetic marks, 0 new refusals on this PC's 58 clean clips). bottom = the letter pass in a bottom corner too (m08, a log-only
    hint). corner=False: a patch in a corner is passed over (footage round 3, batch 12: the line's own broadcaster's bug - owner_mark;
    a top / bottom band - a ticker - still counts). The defaults are the rules above, unchanged."""
    import numpy as np
    import cv2
    edges = [cv2.Canny(g, *p["canny"]) > 0 for g in gs]
    k3 = np.ones((3, 3), np.uint8)
    if need is None or need >= len(gs):
        persist = np.logical_and.reduce([cv2.dilate(e.astype(np.uint8), k3) > 0 for e in edges]) & edges[len(gs) // 2]
    else:
        persist = (np.sum([cv2.dilate(e.astype(np.uint8), k3) > 0 for e in edges], axis=0) >= need) & edges[len(gs) // 2]
    if glyph:
        persist = persist & _glyphs(persist, p)
    m = _mark_patch(gs, persist, p, [], glyph=glyph, bottom=bottom, corners=corner)
    if m and need is not None and need < len(gs):
        H, W = gs[0].shape
        if min(m[0], m[1], W - m[0] - m[2], H - m[1] - m[3]) <= 0:      # (the patch found, as measured: the frame's edge cuts it)
            return None
    return m


def _glyphs(persist, p=MARK):
    """the persistent edge pieces that can be a letter or a logo's stroke (p["glyph"] at 640 px: not a speck, not taller than a
    big letter, not a long line - a roof edge, a road, a window row is long or wide) -> a mask of them (member report
    2026-11-10: _mark's glyph pass)."""
    import numpy as np
    import cv2
    n, lab, st, _ = cv2.connectedComponentsWithStats(persist.astype(np.uint8), connectivity=8)
    a_min, h_min, h_max, w_max, elong = p["glyph"]
    w, h, a = st[:, 2], st[:, 3], st[:, 4]
    keep = ((a >= a_min) & (h >= h_min) & (h <= h_max) & (w <= w_max)
            & (np.maximum(w / np.maximum(h, 1), h / np.maximum(w, 1)) <= elong))
    keep[0] = False                                   # (the background)
    return keep[lab]


def _mark_patch(gs, persist, p, fs, glyph=False, bottom=False, corners=True):
    """_mark's patch rules on one persistence map (fs: the frames as float, filled once when the steadiness test needs them;
    glyph: _glyphs' pass - only a patch in a top corner / band that the frame's edge does not cut; bottom: also one inside a bottom
    corner's p["margin"] - gap 28's m08, log only; corners=False: a corner patch is passed over, the next one looked at)"""
    import numpy as np
    import cv2
    H, W = gs[0].shape
    n, _, st, _ = cv2.connectedComponentsWithStats(
        cv2.dilate(persist.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_RECT, p["merge"])), connectivity=8)
    for i in range(1, n):
        x, y, w, h = (int(v) for v in st[i][:4])
        if w > p["max_w"] * W or h > p["max_h"] * H:
            continue
        pe = int(persist[y:y + h, x:x + w].sum())
        dens = pe / float(w * h)
        if pe < p["min_px"] or dens < p["dens"]:
            continue
        if glyph and ((y >= p["corner_y"] * H and not (bottom and y + h > (1 - p["margin"]) * H
                                                      and (x < p["margin"] * W or x + w > (1 - p["margin"]) * W)))
                      or min(x, y, W - x - w, H - y - h) <= 0):
            continue
        corner = (x < p["corner_x"] * W or x + w > (1 - p["corner_x"]) * W) and (y < p["corner_y"] * H or y + h > (1 - p["corner_y"]) * H)
        band = y + h > (1 - p["band"]) * H or y < p["band"] * H
        if not (corner or band) or (corner and not corners):
            continue
        if dens < p["dens_sure"]:                      # steadier than the picture around it?
            if not fs:
                fs.extend(g.astype(np.float32) for g in gs)
            rx0, rx1 = max(0, int(x - 0.6 * w)), min(W, int(x + w + 0.6 * w))
            ry0, ry1 = max(0, int(y - 1.5 * h)), min(H, int(y + h + 1.5 * h))
            msk = np.ones((ry1 - ry0, rx1 - rx0), bool)
            msk[y - ry0:y + h - ry0, x - rx0:x + w - rx0] = False
            if not msk.any():
                continue
            ring = float(np.mean([np.abs(a[ry0:ry1, rx0:rx1] - b[ry0:ry1, rx0:rx1])[msk].mean() for a, b in zip(fs, fs[1:])]))
            pm = persist[y:y + h, x:x + w]
            inner = float(np.mean([np.abs(a[y:y + h, x:x + w] - b[y:y + h, x:x + w])[pm].mean() for a, b in zip(fs, fs[1:])]))
            if inner > p["steady"] * ring:
                continue
        return x, y, w, h, ("corner" if corner else "band"), round(dens, 2)
    return None


def _captions(gs, p=CAPTION, wide=False, left=None):
    """burnt-in captions / a ticker / a caption bar in grey frames (960 px wide) -> how many frames show one (0 = none): a line of
    letters (_text_lines) low in the frame (from 62 % down), >= 14 % of its width, centred (its middle within 20-80 %). Read on the
    lower part of the frame only (from 55 %): the same lines, half the work.
    wide=True (footage round 3, gap 27 'cap1' - gate.overlay_more, the redo path): fewer than p["frames"] frames still count as 1
    when one of them holds such a line >= p["wide"] of the width (a single subtitle). left = a list: the bottom-left lines of the
    same pass go into it as (frame, (x0, x1, y0, y1)) (p["left"] - overlay_more's log-only 'capleft' hint). The same _text_lines
    pass either way; the defaults are the rule above, unchanged."""
    n = n_wide = 0
    for i, g in enumerate(gs):
        H, W = g.shape
        top = int(p["crop"] * H)
        ls = _text_lines(g[top:])
        if any((x1 - x0) >= p["w"] * W and p["cx"][0] <= (x0 + x1) / 2.0 / W <= p["cx"][1] and y0 + top >= p["y"] * H
               for x0, x1, y0, y1 in ls):
            n += 1
        if wide and any((x1 - x0) >= p["wide"] * W and p["cx"][0] <= (x0 + x1) / 2.0 / W <= p["cx"][1] and y0 + top >= p["y"] * H
                        for x0, x1, y0, y1 in ls):
            n_wide += 1
        if left is not None:
            left.extend((i, (x0, x1, y0 + top, y1 + top)) for x0, x1, y0, y1 in ls
                        if (x1 - x0) >= p["w"] * W and x0 <= p["left"][0] * W and y0 + top >= p["left"][1] * H)
    return n if n >= p["frames"] else (1 if n_wide else 0)


# ---- burnt-in text the one-frame tests cannot see (member report 2026-11-10): a caption across the MIDDLE of a drone shot ("The
# name Texas originates from the Caddo word Tejas..." at 43-61 % of the height, above the caption band), a location title over grass
# that forms no line of letters in any single frame, a drone company's logo over a moving aerial seen in 1 frame of 5, a "Credit:
# Paleobiome" line in a clip that cuts to a painting, a faint centred "JARED BURLESON" name on a static drone shot. The 5 frames'
# per-pixel MEDIAN keeps what is burnt in and blurs what moves; _text_lines reads its letters, and a line counts when its edges are
# the SAME in every frame (|median gradient| / mean |gradient| >= 0.75 inside it) while the picture around it moves (that ratio
# 1.25x lower in a ring around it, the ring's grey levels moving >= 2 between frames); a static shot's caption / name (no moving
# ring to compare) counts only where captions sit (the caption rule: from 62 % down, >= 14 % wide, centred). Measured on the
# member's 9 text / logo / news / slide misses + 4 extra windows vs 13 ok clips, 7 text-free controls and 28 plain stock clips: the
# overlay lines' consistency 0.84-1.50, the best line of ANY good clip 0.50 - 0 good clips refused. Designed text cards (a "PAYROLL"
# / "PROFIT" stock animation) are refused, as captions are. ~0.4 s a clip, on the frames prefetch decoded already.
# Small print (member report 2026-11-10): a photo credit bar "Cryoconite hole, Taylor Glacier, Antarctica - Peter Rejcek/NSF (public
# domain)" along the bottom of a slowly zooming photo has letters 8 px tall at 960 px - under _text_lines' smallest glyph - so no
# line was found. A second pass reads letters half that size, only for a line >= small_w of the frame wide (a caption / credit
# line; the scene's own small letters that stay put - a cockpit label, a clock's numerals - are 5-9 % wide) and only as "text"
# (the picture around it moves), never by the static caption placement.
MEDTEXT = dict(edge=20.0, min_px=20, cons=0.75, ratio=1.25, motion=2.0, small_w=0.14,
               flat_cons=0.9, flat_mot=0.8, flat_std=12.0)   # (footage round 3, gap 27 'flat', LOG ONLY - see _median_text)


def _median_text(gs, p=MEDTEXT, c=CAPTION, flat=False):
    """burnt-in text on the temporal median of grey frames (960 px wide) -> (kind "text" | "caption", (x0, x1, y0, y1),
    consistency inside, consistency around) of the first such line, else None. The gate's letter size first, then the small
    print (letters half that size, lines >= small_w wide, "text" only).
    flat=True (footage round 3, gap 27 'flat', LOG ONLY - gate.overlay_more's hint, never a refusal): a line whose ring has NO
    edges (calm water, sky - skipped above) is ("flat", box, consistency inside, ring motion) when its letters are the same in
    every frame (>= flat_cons), the plain ring still moves a little (>= flat_mot) and is plain (grey-level std <= flat_std). It
    caught only the small title over a generated calm sea (the titles over real drone water are caught by the rule above), and a
    boat's name / a buoy number on calm water, a sign on a plain wall read the same - nothing here measured them"""
    import numpy as np
    import cv2
    st = np.stack(gs).astype(np.float32)
    med = np.median(st, axis=0).astype(np.uint8)
    H, W = med.shape
    lines = [(b, False) for b in _text_lines(med)]
    lines += [(b, True) for b in _text_lines(med, W / 896.0) if b[1] - b[0] >= p["small_w"] * W]
    if not lines:
        return None
    gx = np.stack([cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) for g in st])
    gy = np.stack([cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) for g in st])
    mm = np.hypot(np.median(gx, axis=0), np.median(gy, axis=0))       # the edges every frame shares
    ma = np.mean(np.hypot(gx, gy), axis=0)                              # all edges, on average
    for (x0, x1, y0, y1), small in lines:
        lw, lh = x1 - x0, y1 - y0
        rx0, rx1 = max(0, int(x0 - 0.3 * lw)), min(W, int(x1 + 0.3 * lw))      # the ring: around the line, 2 lines up / down
        ry0, ry1 = max(0, int(y0 - 2.0 * lh)), min(H, int(y1 + 2.0 * lh))
        inside = np.zeros((ry1 - ry0, rx1 - rx0), bool)
        inside[max(y0 - 2, ry0) - ry0:min(y1 + 2, ry1) - ry0, max(x0 - 2, rx0) - rx0:min(x1 + 2, rx1) - rx0] = True
        ring = ~inside
        edge = ma[ry0:ry1, rx0:rx1] > p["edge"]
        ein, ering = inside & edge, ring & edge
        if ein.sum() < p["min_px"] or ering.sum() < p["min_px"]:
            if flat and ein.sum() >= p["min_px"]:                          # (gap 27 'flat', log only: no edges around it)
                sm, sa = mm[ry0:ry1, rx0:rx1], ma[ry0:ry1, rx0:rx1]
                cin = float(sm[ein].sum() / max(float(sa[ein].sum()), 1e-6))
                sub = st[:, ry0:ry1, rx0:rx1]
                mot = float(np.mean([np.abs(sub[i][ring] - sub[i + 1][ring]).mean() for i in range(len(sub) - 1)]))
                if (cin >= p["flat_cons"] and mot >= p["flat_mot"]
                        and float(np.std(med[ry0:ry1, rx0:rx1][ring])) <= p["flat_std"]):
                    return "flat", (x0, x1, y0, y1), round(cin, 2), round(mot, 2)
            continue
        sm, sa = mm[ry0:ry1, rx0:rx1], ma[ry0:ry1, rx0:rx1]
        cin = float(sm[ein].sum() / max(float(sa[ein].sum()), 1e-6))
        cring = float(sm[ering].sum() / max(float(sa[ering].sum()), 1e-6))
        if cin < p["cons"]:
            continue
        sub = st[:, ry0:ry1, rx0:rx1]
        mot = float(np.mean([np.abs(sub[i][ring] - sub[i + 1][ring]).mean() for i in range(len(sub) - 1)]))
        if cin >= p["ratio"] * cring and mot >= p["motion"]:
            return "text", (x0, x1, y0, y1), round(cin, 2), round(cring, 2)
        if not small and y0 >= c["y"] * H and lw >= c["w"] * W and c["cx"][0] <= (x0 + x1) / 2.0 / W <= c["cx"][1]:
            return "caption", (x0, x1, y0, y1), round(cin, 2), round(cring, 2)
    return None


# ---- text on a STILL picture (member report 2026-11-10): an upload's illustration with "credit: Franz Anthony" along its top, a
# slideshow channel's "Ginkgo Traces" mark in the corner of a drawing. A still picture gives _median_text no moving picture around
# the letters and _mark no steadier patch, and file_reason's still test needs ALL 3 of its frames to match - these clips end on
# another picture or on the presenter. So: 2 of file_reason's 3 frames the same picture (STILL_BITS), frozen at both (freezedetect,
# file_reason's filter), and a line of letters along the picture's top or bottom edge (STILLTEXT band) in both. A still picture
# without such a line passes (a fossil photo with its ruler). Pictures fetched AS photos are not checked this way: the scene's
# own letters sit along the edges of 30 of 365 good photos here (rulers, registrations, signs, a spanner's markings).
STILLTEXT = dict(band=0.15, same=0.6)


def _same_line(a, b, p=STILLTEXT):
    """two (x0, x1, y0, y1) boxes of one line: they overlap by >= p["same"] of the smaller one"""
    ix = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[2], b[2]))
    return ix * iy >= p["same"] * min((a[1] - a[0]) * (a[3] - a[2]), (b[1] - b[0]) * (b[3] - b[2]))


def _freezes(path):
    """freezedetect's frozen stretches of a clip (file_reason's filter: 2 s under -54 dB of change) -> [(start, end)] in s,
    remembered per clip version"""
    k = _ckey(path)
    fz = _mget(k, "fz")
    if fz is None:
        e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "freezedetect=n=0.002:d=2", "-an", "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace").stderr
        st = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e)]
        en = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", e)]
        fz = [(a, en[i] if i < len(en) else float("inf")) for i, a in enumerate(st)]
        _mput(k, "fz", fz)
    return fz


def _still_text(path, p=STILLTEXT):
    """a still picture with a line of letters along its top / bottom edge -> that line (x0, x1, y0, y1) as shares of the frame,
    else None. The frames are file_reason's (0.2 / 0.5 / 0.8, prefetched at 448 px and at the slide test's width)."""
    import numpy as np
    fr = (0.2, 0.5, 0.8)
    ims = _frames(path, fr)
    if len(ims) < 3:
        return None
    hs = [tuple(a > b for a, b in zip(list(g.getdata())[0::1], list(g.getdata())[1::1]))
          for g in (im.convert("L").resize((9, 8)) for im in ims)]
    pairs = [(i, j) for i, j in ((0, 1), (1, 2), (0, 2)) if sum(x != y for x, y in zip(hs[i], hs[j])) <= STILL_BITS]
    if not pairs:
        return None
    big = [np.asarray(im.convert("L")) for im in _frames(path, fr, SLIDE_W)]
    if len(big) < 3:
        return None
    H, W = big[0].shape
    need = {n for pr in pairs for n in pr}                # (the letters are read only on the frames of a still pair)
    edge = [[b for b in _text_lines(g) if b[3] <= p["band"] * H or b[2] >= (1 - p["band"]) * H] if n in need else []
            for n, g in enumerate(big)]
    hit = next(((i, j, b) for i, j in pairs for b in edge[i] if any(_same_line(b, c) for c in edge[j])), None)
    if hit is None:
        return None
    d = _clip_dur(path)
    ts = [max(0.3, d * f) for f in fr]
    fz = _freezes(path)
    i, j, (x0, x1, y0, y1) = hit
    if not all(any(a <= ts[n] <= e for a, e in fz) for n in (i, j)):
        return None
    return x0 / W, x1 / W, y0 / H, y1 / H


# How every overlay_reason starts (the fetch leaves such a video for the rest of its run: Claims.set_bad "overlay"), and slide_prob's
# render refusal (set_bad "slide"). review._rejected_videos reads a refused video's kind back from rejected.jsonl by these - one
# list beside the reasons (the code review 2026-11-11: "burnt-in text / logo" and "a 3D render" were missing there, so the Stargate
# redo spent 2 of shot 4's 8 tries on the render video its first fetch had refused). A new reason starts with one of them.
OVERLAY_WHY = ("another channel's logo / watermark", "burnt-in caption", "burnt-in text / logo")
RENDER_WHY = ("a 3D render / architectural visualisation",)


def overlay_reason(path, line_text="", owner=None):
    """another creator's overlay burnt into the clip -> the reason, else None: a static mark (_mark: a channel logo / watermark /
    static title / ticker band; then, after the captions, its letter-sized pass for a static shot's top corners), captions in >= 2
    of its 5 frames (_captions) or a line of letters burnt into all of them (_median_text: on the frames' median, small print
    too - member report 2026-11-10), last a line of letters along the top / bottom edge of a still picture (_still_text). A line
    about text, screens, signs, subtitles ... (DOC_WORDS) keeps it: those clips SHOULD show text. Needs OpenCV (else None). The
    frames come from prefetch's one decode. RONA_NO_OVERLAY=1 = no check (the fetch selftests' ffmpeg test patterns carry their
    own counter text; tools/overlay_selftest.py, tools/gate_member_report_selftest.py and tools/gate_stills_selftest.py test it).
    owner = owner_mark's answer (footage round 3, batch 12): the line's own broadcaster's upload - a mark in a CORNER is its own bug,
    passed over; a band (a ticker), captions and burnt-in text still refuse it. Keyword only where it is set: the selftests' fakes
    take (path, line_text)."""
    if os.environ.get("RONA_NO_OVERLAY") or DOC_WORDS.search(line_text or ""):
        return None
    try:
        import numpy as np
        small = [np.asarray(im.convert("L")) for im in _frames(path, OVERLAY_FR, 640)]
        if len(small) < 4:
            return None
        m = _mark(small, corner=not owner)
        if m:
            x, y, w, h, where, dens = m
            return f"another channel's logo / watermark burnt in ({where} at {x},{y} {w}x{h} of 640 px, strokes {dens:.2f})"
        big = [np.asarray(im.convert("L")) for im in _frames(path, OVERLAY_FR, SLIDE_W)]
        n = _captions(big)
        if n:
            return f"burnt-in captions / text bar ({n} of {len(OVERLAY_FR)} frames)"
        m = _mark(small, glyph=True, corner=not owner)
        if m:
            x, y, w, h, where, dens = m
            return f"another channel's logo / watermark burnt in ({where} at {x},{y} {w}x{h} of 640 px, strokes {dens:.2f})"
        t = _median_text(big) if len(big) >= 4 else None
        if t:
            kind, (x0, x1, y0, y1), cin, cring = t
            H, W = big[0].shape
            where = f"x {x0 / W:.0%}-{x1 / W:.0%}, y {y0 / H:.0%}-{y1 / H:.0%} of the frame"
            if kind == "text":
                return f"burnt-in text / logo ({where}: the same letters in every frame, {cin:.2f} vs {cring:.2f} around them)"
            return f"burnt-in caption / name ({where}: the same letters in every frame, {cin:.2f})"
        s = _still_text(path)
        if s:
            x0, x1, y0, y1 = s
            return (f"burnt-in caption / credit on a still picture (a line of letters along its {'top' if y1 <= 0.5 else 'bottom'} "
                    f"edge, x {x0:.0%}-{x1:.0%}, y {y0:.0%}-{y1:.0%} of the frame)")
    except Exception:
        return None
    return None


# ---- footage round 3, batch 9 (gaps 27, 28 and C gap 1 of bug mwb42qmv; measured 2026-11-12 on the builder PC -
# research/qa/footage_r3/picture_exp/REPORT.md): three passes overlay_reason does not run, each its own rule with the ONE change
# measured. cap1 (_captions wide: one frame's wide centred line - a single 1.5 s subtitle; 8 of 11 synthetic, today 1, and
# ediacaran-B0#7's "Mistaken Point cliffs" title cut after 2 frames), mark4 (_mark need=4: a mark that appears after the first
# frame, not touching the frame's edge; 12 new of 22 late opaque / see-through synthetic marks, today 5) and med3 (_median_text
# on 3 frames in a row when the 5 find nothing: shark-B0#3's BBC blocks on the first 3 frames, before the drone pans over bright
# rock; +0.28 s CPU a clip). 0 new refusals on this PC's 58 clean clips (16 right + 26 PLAIN + 11 synthetic clean + 5 film clean) -
# but their known false-alarm kinds (scene signs, dashboards, floor textures, slow pans) live in the main PC's 160 + 263 + 89 clips,
# not here. So they run ONLY on the redo path (review._redo_check: a soft miss's new clip, an overlay verdict's new clip - a false
# alarm keeps the old clip there) and on the first fetch only with RONA_GATE_EXP=1 (fetch._gate_exp), until the main PC's clean
# sets show <= 1 new refusal per set (C2 how-to-test 6). Dropped (no code): capleft as specified, c20, chroma, lower Canny, the
# SigLIP subtitle / TV-logo / watermark opinions - REPORT.md. C1's coloured emblem stays uncovered (only chroma saw it, and it
# refused a PLAIN clip and a clean re-encode).
def overlay_more(path, line_text="", hints=None, owner=None):
    """the redo path's stricter overlay passes (above) -> the reason (it starts with one of OVERLAY_WHY), else None. Call it after
    overlay_reason passed the clip: it runs only the passes overlay_reason does not. RONA_NO_OVERLAY / a line about text, screens,
    signs, subtitles (DOC_WORDS) = no check, as overlay_reason; it never raises (review._redo_check keeps a clip whose check
    raised). Positional (path, line_text) like overlay_reason: the selftests' fakes take those two.
    hints = a list: the LOG-ONLY passes of a clip it passes are added to it, never a refusal (fetch writes them as "ovl_hint"):
    'capleft' (a line at the bottom left in >= 2 of 5 frames, static too - 6 of 11 synthetic credit lines, and a sign, a boat's
    name, a scoreboard read the same), 'flat' (a line over a flat background - _median_text flat) and 'm08' (the letter pass in a
    bottom corner, 4 of 5 frames - a phone UI read so once). They cost a median pass and a mark pass (~0.3 s): only asked where
    overlay_more runs on the first fetch (RONA_GATE_EXP=1). owner = owner_mark's answer: its corner marks passed over, as
    overlay_reason (footage round 3, batch 12)."""
    if os.environ.get("RONA_NO_OVERLAY") or DOC_WORDS.search(line_text or ""):
        return None
    try:
        import numpy as np
        small = [np.asarray(im.convert("L")) for im in _frames(path, OVERLAY_FR, 640)]
        if len(small) < 4:
            return None
        k, n_fr = len(small) - 1, len(small)
        big = None
        for glyph in (False, True):                       # (overlay_reason's order: its mark, its captions, its letter pass)
            m = _mark(small, glyph=glyph, need=k, corner=not owner)
            if m:
                x, y, w, h, where, dens = m
                return (f"another channel's logo / watermark burnt in ({where} at {x},{y} {w}x{h} of 640 px, strokes {dens:.2f}; "
                        f"{k} of {n_fr} frames)")
            if big is None:
                big = [np.asarray(im.convert("L")) for im in _frames(path, OVERLAY_FR, SLIDE_W)]
                left = [] if hints is not None else None
                n = _captions(big, wide=True, left=left)
                if n == 1:
                    return f"burnt-in captions / text bar (1 of {len(big)} frames: a wide line)"
                if n:
                    return f"burnt-in captions / text bar ({n} of {len(big)} frames)"
        t = next((r for i in range(len(big) - 2) for r in [_median_text(big[i:i + 3])] if r), None) if len(big) >= 4 else None
        if t:
            kind, (x0, x1, y0, y1), cin, cring = t
            H, W = big[0].shape
            where = f"x {x0 / W:.0%}-{x1 / W:.0%}, y {y0 / H:.0%}-{y1 / H:.0%} of the frame"
            if kind == "text":
                return f"burnt-in text / logo ({where}: the same letters in 3 frames in a row, {cin:.2f} vs {cring:.2f} around them)"
            return f"burnt-in caption / name ({where}: the same letters in 3 frames in a row, {cin:.2f})"
        if hints is not None:
            fr = sorted({i for i, _ in left})
            if len(fr) >= 2:
                hints.append(f"capleft: a line of letters at the bottom left in {len(fr)} of {len(big)} frames")
            f = _median_text(big, flat=True) if len(big) >= 4 else None
            if f and f[0] == "flat":
                H, W = big[0].shape
                hints.append(f"flat: a line of letters over a flat background (x {f[1][0] / W:.0%}-{f[1][1] / W:.0%}, "
                             f"y {f[1][2] / H:.0%}-{f[1][3] / H:.0%} of the frame)")
            m = _mark(small, glyph=True, need=k, bottom=True)
            if m and m[1] + m[3] > (1 - MARK["margin"]) * small[0].shape[0]:
                hints.append(f"m08: a letter-sized mark in a bottom corner in {k} of {n_fr} frames (at {m[0]},{m[1]} {m[2]}x{m[3]} "
                             f"of 640 px)")
    except Exception:
        return None
    return None


# ---- logos / flat graphics posing as photos (2026-11-07): a member's Deep Dive video "picks images that have logos" - a Commons
# search for a company returns its logo (an SVG drawn as a PNG passes the .png / >= 1600 px test), a web image search too
LOGO_LINE = re.compile(r"\b(logos?|logotypes?|wordmarks?|brand(ing|s)?|emblems?|insignia|crests?|coats? of arms|seals?|badges?|"
                       r"flags?|icons?|symbols?|trademarks?|mascots?|clip ?art|cartoons?|illustrations?|drawings?|diagrams?|"
                       r"infographics?|graphics?)\b", re.I)   # a line ABOUT one of these keeps it
LOGO_NAME = re.compile(r"(\blogo|logotype|wordmark|\bemblem|coat[ _-]of[ _-]arms|\bseal[ _-]of\b|\binsignia|\bicons?\b|clip[ _-]?art|"
                       r"\bvector\b|\.svg\b|\bbadge\b|\bflag[ _-]of\b|\bmascot\b|\bcrest\b)", re.I)
GRAPHIC_FLAT = 0.55         # share of a picture in perfectly flat 3x3 patches: photos 0.00-0.3 (grain, light falloff), logos 0.6-0.99
GRAPHIC_ALONE = 0.82        # this flat a picture is a drawing whatever its border


def logo_name_reason(name, line_text=""):
    """a picture result whose title / file name / url says it is a logo, an emblem, an icon, clip art or an SVG drawing -> the
    reason (a line about a logo, a flag, a crest, a drawing ... keeps it: LOGO_LINE), else None"""
    if not name or LOGO_LINE.search(line_text or ""):
        return None
    m = LOGO_NAME.search(str(name))
    return f"a logo / graphic by its name ('{m.group(0).strip(' ._-')}' in '{str(name)[:70]}')" if m else None


def graphic_reason(path, line_text="", text_only=False):
    """a downloaded PICTURE that is a logo / flat graphic (a wordmark on a plain background, clip art, an icon, a vector drawing),
    not a photo -> the reason, else None. A photo's pixels are never perfectly flat (sensor grain, JPEG noise, light falloff): at
    most ~0.3 of it sits in flat 3x3 patches (every channel within 2 levels); a logo / drawing is mostly flat colour. A drawing =
    flat share >= GRAPHIC_ALONE, or >= GRAPHIC_FLAT with a plain border (>= 60 % of the edge pixels one colour) and <= 8 colours
    covering 85 % of it. A line about a logo / flag / drawing ... keeps it (LOGO_LINE). tools/graphic_check_selftest.py tests it.
    Also a drawing / figure WITH TEXT on a plain page (PAGE_BORDER of its border one colour, >= PAGE_LINES lines of letters at
    least 5 % wide - member report 2026-11-10: a paleo-art drawing on white with its caption "Cephalonega stepanovi 555 Ma", the
    artist's signature and email passed the colour test (8 colours cover 77 %) in the first fetch AND in the redo); a line about a
    document, a map, a page ... (DOC_WORDS) keeps that one too. text_only = only that text-on-a-page test, whatever the line says
    (footage round 3, gap 32: an extinct animal's line is ABOUT its drawings - fetch.NOFILM_PIC - its flat paleo-art keeps, but a
    labelled plate / size chart, the member-reported captioned drawing, is still refused)"""
    if LOGO_LINE.search(line_text or "") and not text_only:
        return None
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))    # a transparent PNG logo: on white, as a page would show it
            im = full = Image.alpha_composite(bg, im).convert("RGB")
            w, h = im.size
            if w > 640:
                im = im.resize((640, max(1, round(h * 640 / w))), Image.NEAREST)   # NEAREST: keeps the grain a photo has
        a = np.asarray(im).astype(np.int16)
        if a.shape[0] < 8 or a.shape[1] < 8:
            return None
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]) // 16
        ek = edge[:, 0] * 256 + edge[:, 1] * 16 + edge[:, 2]
        border = float(np.bincount(ek).max() / ek.size)
        hi = lo = a[1:-1, 1:-1]
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                s = a[1 + dy:a.shape[0] - 1 + dy, 1 + dx:a.shape[1] - 1 + dx]
                hi = np.maximum(hi, s); lo = np.minimum(lo, s)
        flat = float(((hi - lo).max(axis=2) <= 2).mean())
        if flat >= GRAPHIC_FLAT and not text_only:
            q = (a // 16).reshape(-1, 3)
            keys = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
            cnt = np.bincount(keys, minlength=4096)
            top8 = float(np.sort(cnt)[-8:].sum() / keys.size)
            if flat >= GRAPHIC_ALONE or (border >= 0.6 and top8 >= 0.85):
                return (f"a logo / flat graphic, not a photo ({flat:.0%} of it flat colour, {top8:.0%} in 8 colours, "
                        f"{border:.0%} of its border one colour)")
        if border >= PAGE_BORDER and not DOC_WORDS.search(line_text or ""):
            n = page_lines(full)
            if n >= PAGE_LINES:
                return f"a drawing / figure with text on a plain page, not a photo ({n} lines of text, {border:.0%} of its border one colour)"
    except Exception:
        return None
    return None


PAGE_BORDER = 0.6           # graphic_reason's text test: this share of the border one colour = a page (the drawing and the labelled
                            # figures 0.92-1.0; the member's 40 subject-pool Commons photos 0.04-0.83, the ones with 2+ text lines
                            # - a ruler, a museum label - 0.04-0.24)
PAGE_LINES = 2              # ... and this many lines of letters on it (the drawing: 4, labelled figures 10-32; photos on a plain
                            # border: 0-1). 3,282 pictures of this PC's projects: only the drawing (twice), 2 labelled figures and a
                            # contact sheet newly refused


def page_lines(im):
    """lines of letters (_text_lines, at SLIDE_W like the slide test) at least 5 % of a picture's width"""
    import numpy as np
    g = np.asarray(im.convert("L").resize((SLIDE_W, max(2, round(SLIDE_W * im.height / max(im.width, 1))))), dtype=np.uint8)
    return sum(1 for x0, x1, _, _ in _text_lines(g) if (x1 - x0) >= 0.05 * SLIDE_W)


SLIDE_AGREE = 0.03          # SigLIP's slide score that backs the pixel test (real footage at most 0.021 on this PC, slides up to 0.28)


def slide_ban(path, title="", line_text=""):
    """after slide_reason refused a clip: leave the whole VIDEO for the rest of the run? Only when its title already looked like
    school material (a course-code look - title_flag) or SigLIP agrees it is a slide (slide score >= SLIDE_AGREE) -> the reason;
    None = the pixel test alone (one odd frame of real footage can still look like a page): the video is only tried last for the
    next shots - fetch leaves it for the run when the pixel test refuses it again at another moment. Call it before the clip is
    deleted."""
    t = title_reason(title, line_text) or title_flag(title, line_text)
    if t:
        return f"title: {t}"
    sp = slide_prob(path, None, line_text)
    if sp is not None and sp[0] >= SLIDE_AGREE:
        return f"picture check: slide {sp[0]:.2f}"
    return None


# A 3D render / architectural visualisation posing as footage (member report 2026-11-10: a realtor's 3D render of a PLANNED downtown
# plaza - computer-made cars, people and plants - was taken for "historic downtown Abilene"; no check knew renders). SigLIP's
# wordings (the higher of the two), measured on the frames score() judges: the render 0.080; 11 of 16 Commons CGI architectural
# renders >= RENDER_P; the 642 clips / photos the line checks passed or the Learjet, report-sample and yacht projects used (with
# their subject photos) at most 0.0029, the 53 library stock clips 0.0003, 45 real Commons photos of streets, plazas and buildings
# 0.0034. A line about a plan, a design, a model, a rendering, an animation (RENDER_LINE) keeps it - and so does a commentary
# video's: a game / film trailer IS computer-made, and its searches name the trailer / gameplay / screenshot (62 of the GTA 6
# video's 63 footage lines; its clips scored at most 0.0048).
RENDER_PROMPTS = ("a rendering of a proposed project", "an architectural visualization")
RENDER_P = 0.02
RENDER_LINE = re.compile(r"\b(plans?|planned|planning|designs?|designed|models?|render\w*|visuali[sz]\w*|concepts?|proposed|proposals?|"
                         r"blueprints?|mock-?ups?|cgi|3d|animat\w*|simulat\w*|reconstruct\w*|impressions?|architects?|future|"
                         r"trailers?|teasers?|gameplay|games?|cutscenes?|screenshots?|official|movies?|films?|episodes?|anime|"
                         r"cartoons?|comics?)\b", re.I)


def slide_prob(path, wanted_score=None, line_text=""):
    """SigLIP's second opinion (the model and the frame embeddings score() already made): (P(slide / document page), the reason to
    reject it or None). Rejected when P > SLIDE_P and it is far above the wanted score (5x and +0.1), or as a 3D render /
    architectural visualisation (RENDER_PROMPTS >= RENDER_P and above the wanted score) unless the line is about a plan, a design,
    a model or a work's trailer (RENDER_LINE). None = no check (gate off / model missing / a line about slides or documents). The
    number goes into sources.json ("slide_p"; `lines` shows SLIDE? >= 0.05)."""
    if os.environ.get("RONA_NO_GATE") or DOC_WORDS.search(line_text or ""):
        return None
    M = _load()
    if not M:
        return None
    try:
        import torch
        img = _image_emb(M, path, (0.3, 0.7), cache=not _throwaway(path))
        if img is None:
            return None
        txt = _text_emb(M, list(SLIDE_PROMPTS) + list(RENDER_PROMPTS))
        m = M["m"]
        pr = torch.sigmoid(img @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())).max(dim=0).values
        p = round(float(pr[:len(SLIDE_PROMPTS)].max()), 4)
        r = round(float(pr[len(SLIDE_PROMPTS):].max()), 4)
    except Exception:
        return None
    ws = wanted_score or 0.0
    if p > SLIDE_P and p > 5 * ws and p - ws > 0.1:
        return p, f"slide / document page, not footage (picture check: slide {p:.2f} vs wanted {ws:.3f})"
    if r >= RENDER_P and r > ws and not RENDER_LINE.search(line_text or ""):
        return p, f"a 3D render / architectural visualisation, not real footage (picture check: render {r:.3f} vs wanted {ws:.3f})"
    return p, None


_LOGLK = threading.Lock()    # rejected.jsonl: one line at a time (several fetch lanes write it)


def log(slug, shot, source, reason, **extra):
    """one refusal -> projects/<slug>/rejected.jsonl. extra = more keys for the row (footage round 3, gap 20: fetch's "window" -
    the refused moment, its verdict and its scan, read back by a later run's reject memory: fetch._seen_load). Every reader takes
    the four keys with .get, so a row with more keys reads as before"""
    try:
        row = {"t": time.strftime("%H:%M:%S"), "shot": shot, "source": source, "reason": reason}
        row.update({k: v for k, v in extra.items() if k not in row})
        with _LOGLK, open(os.path.join("projects", slug, "rejected.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


def lines(slug):
    """Score every shot of a project against its own queries; print likely misses first (for the line check)."""
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    rows = []
    from studio import vlang
    lang = vlang.video_lang(root)                       # (2026-11-16: a non-English video's shots are scored in English - wanted)
    for s in plan["shots"]:
        e = reg.get(str(s["id"]), {}); f = os.path.join(root, e.get("file") or "")
        if e.get("file") and os.path.exists(f) and wanted(s, lang):
            rows.append((score(f, wanted(s, lang)), s["id"], wanted(s, lang)[0]))
            if (e.get("slide_p") or 0) >= 0.05:
                print(f"  shot {s['id']:>4}  SLIDE? (picture check {e['slide_p']:.2f}: may be a presentation slide / document page)")
    rows = [r for r in rows if r[0] is not None]
    json.dump({str(i): sc for sc, i, _ in rows}, open(os.path.join(root, "gate_scores.json"), "w"))
    rows.sort()
    miss = [r for r in rows if r[0] < MIN_MATCH]
    print(f"[gate] {len(rows)} shots scored, {len(miss)} likely misses (score < {MIN_MATCH}) - look at these first:")
    for sc, i, q in miss:
        print(f"  shot {i:>4}  {sc:.4f}  should show: {q}")
    return miss


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "score":
        print(score(a[1], a[2:]))
    elif a[0] == "lines":
        lines(a[1])
