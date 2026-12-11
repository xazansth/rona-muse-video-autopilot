# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""AI images in some B-roll shots (BETA): the member makes a few pictures for FREE on Arena (https://arena.ai, the old LMArena - the
member logs in there, never Claude), the studio picks the shots that suit one, writes one Arena prompt per shot and puts each picture
the member drops back into that shot (an image shot with the style's usual still treatment: Ken Burns, like every photo).

  python -m studio.aibroll pick <slug> [--level few|some]
      -> chooses the plan shots that suit an AI image (the request's options.ai_broll, or --level, which is saved on the request):
         lines about things no real footage shows - the past before photos, the inside of a body / an object, a concept, a
         hypothetical, the future, deep space, a scene described in words. Never a named real person (or a role that is one: a
         president, a CEO, a pharaoh), never a real brand / logo, never what must be real evidence (news, a filmed event, a recent
         year, a document / map / chart / website), never a card / screenshot shot or a template other than the style's own
         footage shot (a reaped / pack style's base shot is footage, its words read like the line's; a page, a post, a name card,
         a document, framed evidence, a map, a chart, a title never). "few" ~10 %, "some" ~25 % of the shots, spread over the
         video, never two in a row. A shot the planner marked "ai": true is taken first (still never a real person / brand);
         "ai": false is never taken. Shots that already have a picture stay picked. Then writes the prompts.
  python -m studio.aibroll prompts <slug>
      -> projects/<slug>/ai_broll/prompts.json + prompts.txt (numbered 01, 02 ... - the member pastes them one by one on Arena and
         names the downloads 01_..., 02_... or drops them in that order). 16:9, the style's look (photoreal or illustrated, its
         grade / palette), "No text, no logos, no real people's faces, no watermark." A shot's "ai_prompt" (plan.json) replaces
         the scene words when Claude wants sharper ones.
  python -m studio.aibroll add <slug> <shot id> <file> [--model "<model name>"] [--via arena|chatgpt]
      -> the picture made 1920x1080 (studio.thumbnail's fit: cropped / trimmed / on a blurred copy when far from 16:9) ->
         projects/<slug>/media/ai_shot_<id>.jpg; it becomes that shot's media when footage was fetched (sources.json, the real
         clip kept in ai_broll/state.json to put back), credit "AI image (Arena, <model>), made by the channel" - --via chatgpt:
         a picture made in ChatGPT, "AI image (ChatGPT, GPT image), made by the channel" (the page's drops: Arena).
  python -m studio.aibroll status <slug>         the picked shots: picture / skipped / waiting / held (its picture kept but NOT in
                                                 the video: the plan changed its shot since the pick - why) / off (the same with no
                                                 picture: it takes none now - why), and the CREDITS lines
  python -m studio.aibroll clear <slug> <shot id> [--skip]
      -> the picture removed, the shot's real footage put back; --skip = "Skip - keep real footage" (it stops waiting for one;
         never on a held picture - its shot keeps its real footage now: clear without --skip deletes it)
  python -m studio.aibroll skip <slug> <shot id> | unskip <slug> <shot id>

Never waits: a shot without a picture keeps its normal footage at render. studio.slice (every render: render_parts, the page
pipeline, Fast export) calls apply() first, so a picture dropped after the fetch / review is in the video, and a footage
replace / fill that rewrote such a shot gets the picture back - and a shot that got a device since the pick (a post, a name card,
a document) keeps its real footage (status says why). The frame's own source line on an AI picture says the AI credit
(frame_credit, called by studio/hf_build.py). Old requests (no options.ai_broll) = off, nothing changes.

Rules: Claude never logs in to Arena, never accepts its terms and never types the member's account details - the member makes and
downloads the pictures. Arena can share prompts and pictures with the AI providers and make them public: the prompts hold only a
scene description, never the script. No real person's likeness is ever asked for. YouTube may ask for the "altered or synthetic
content" label: the creator's call. Page: app/aibroll_api.py + app/static/aibroll.js. Member guide: library/guides/ai_broll.md."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
ARENA = "https://arena.ai"
LEVELS = {"few": 0.10, "some": 0.25}                 # share of the video's shots
NO_EXTRA = "No text, no logos, no real people's faces, no watermark."
MIN_SECONDS = 2.0                                     # a still shorter than this does not read
MAX_UPLOAD = 25 * 1024 * 1024
CREDIT_START, CREDIT_END = "<!-- ai_broll -->", "<!-- /ai_broll -->"
_LOCK = threading.Lock()


class AiError(Exception):
    """a plain-words reason (shown to the member as it is)"""


# ------------------------------------------------------------------ files
def _j(p, d=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _write_json(p, data, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    for i in range(10):                               # Windows: a reader holding the file open blocks the rename briefly
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 9:
                raise
            time.sleep(0.05 * (i + 1))


def _write_text(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, p)


def safe_slug(s):
    return bool(re.fullmatch(r"\w[\w.-]{0,120}", s or "", re.A)) and ".." not in s


def pdir(slug):
    if not safe_slug(slug) or not os.path.isdir(os.path.join(PROJ, slug)):
        raise AiError(f"No project called {slug}.")
    return os.path.join(PROJ, slug)


def folder(slug):
    return os.path.join(PROJ, slug, "ai_broll")


def _state_path(slug):
    return os.path.join(folder(slug), "state.json")


def load_state(slug):
    s = _j(_state_path(slug), {}) or {}
    s.setdefault("level", 0)
    s.setdefault("picked", [])                        # [{n, id, start, line, prompt, score, why}]
    s.setdefault("files", {})                         # shot id -> {file, model, orig, added, fit}
    s.setdefault("skipped", [])                       # shot ids (str)
    s.setdefault("real", {})                          # shot id -> its sources.json entry before the picture (None = had none)
    s.setdefault("kind_was", {})                      # shot id -> its plan kind before the picture
    s.setdefault("held", {})                          # shot id -> why its picture is not in the video now (_apply: frame_no)
    return s


def save_state(slug, s):
    _write_json(_state_path(slug), s)


def level_of(v):
    """options.ai_broll -> 0 | "few" | "some" (an old request, off, anything else = 0)"""
    v = str(v or "").strip().lower()
    return v if v in LEVELS else 0


def job_level(slug):
    j = _j(os.path.join(PROJ, slug, "job.json"), {}) or {}
    return level_of((j.get("options") or {}).get("ai_broll"))


def set_job_level(slug, level):
    p = os.path.join(PROJ, slug, "job.json")
    j = _j(p)
    if not isinstance(j, dict):
        return False
    j.setdefault("options", {})["ai_broll"] = level_of(level)
    _write_json(p, j)
    return True


# ------------------------------------------------------------------ the shots and their lines
def shots_of(plan, words=None):
    """the plan's shots with an end (the next shot's start; the last one: the voice's end)"""
    shots = [dict(s) for s in (plan or {}).get("shots") or []]
    total = float((words or {}).get("duration") or 0)
    for a, b in zip(shots, shots[1:]):
        a["end"] = float(b.get("start") or 0)
    if shots:
        shots[-1]["end"] = max(float(shots[-1].get("end") or 0), total, float(shots[-1].get("start") or 0) + 4.0)
    return shots


def line_of(shot, words):
    """the words spoken over a shot (words.json)"""
    a, b = float(shot.get("start") or 0), float(shot.get("end") or 0)
    return " ".join(w.get("w", "") for w in (words or {}).get("words") or [] if a - 0.05 <= float(w.get("s") or 0) < b - 0.05).strip()


# ------------------------------------------------------------------ which shots suit an AI image
_W = lambda *xs: re.compile(r"\b(?:" + "|".join(xs) + r")\b", re.I)
CUES = {   # group -> what a line says when there is no real footage of it (words that also mean other things are left out)
    "past": _W(r"ancient\w*", r"medieval", r"prehistor\w*", r"dinosaurs?", r"ice age", r"stone age", r"bronze age", r"iron age",
               r"middle ages", r"centuries ago", r"millennia ago", r"thousands of years ago", r"millions? of years ago",
               r"\d+ million years", r"\d+ ?(?:b\.c\.|bc|bce)", r"roman (?:empire|legions?|soldiers?|city|times)", r"romans",
               r"pharaohs'? tombs?", r"vikings?", r"knights?", r"legions?", r"mammoths?", r"cave ?(?:men|man|people)",
               r"neanderthals?", r"ancient egypt\w*", r"mesopotamia\w*", r"aztecs?", r"mayans?", r"samurai", r"galleons?",
               r"(?:1[0-7]|[2-9])(?:st|nd|rd|th) century", r"long ago", r"in the year \d{1,3}", r"the first humans", r"early humans",
               r"the plague", r"black death", r"before (?:photography|cameras)", r"no one (?:photographed|filmed) it",
               # (footage round 3, gap 32: the C2 shark sample's megalodon line - and the other lines no camera saw: an extinct
               # animal, deep time said in words ("Twenty million years ago"); the plan's own mark, plan_gemini.plan_nofilm, sets
               # "ai": true on them - this cue says why, and judge() reads that mark too. Never a bare "extinct" / "died out" / a
               # bare period name: "past" overrides the named-thing / evidence / real-subject refusals - an extinct volcano, a
               # nearly extinct vaquita, a custom that died out, the Permian's oil fields, Cretaceous chalk cliffs are all filmed)
               r"megalodons?", r"fossil record", r"trilobites?", r"ammonites?", r"pterosaurs?",
               r"plesiosaurs?", r"mosasaurs?", r"[a-z]+ (?:million|billion) years ago",
               r"(?:ediacaran|cambrian|ordovician|silurian|devonian|carboniferous|permian|triassic|jurassic|cretaceous) "
               r"(?:period|era|seas?|oceans?|biota|fauna|explosion|extinction)"),
    "inside": _W(r"inside (?:the|your|a|an|our|its) (?:body|cell|brain|engine|atom|earth|planet|volcano|star|machine|reactor|"
                 r"stomach|ear|eye|heart|blood|bone|seed|egg|nucleus|black hole)", r"cross[- ]?sections?", r"cells", r"molecules?",
                 r"atoms?", r"dna", r"neurons?", r"synapses?", r"bloodstream", r"blood vessels?", r"arter(?:y|ies)",
                 r"bacteri(?:a|um)", r"virus(?:es)?", r"microscopic", r"proteins?", r"cutaway", r"beneath the surface",
                 r"deep underground", r"earth'?s core", r"magma chamber", r"the mantle", r"under the skin", r"immune system",
                 r"inner ear", r"the brain", r"your brain", r"gut bacteria", r"lungs?"),
    "concept": _W(r"imagine", r"metaphor", r"symboli[sz]\w*", r"as if", r"the idea of", r"invisible", r"abstract",
                  r"think of it (?:as|like)", r"picture (?:a|an|it)"),
    "hypothetical": _W(r"what if", r"what would happen", r"would happen", r"could happen", r"suppose", r"hypothetical\w*",
                       r"picture this", r"in theory", r"would look like", r"imagine if", r"alternate (?:history|world)"),
    "future": _W(r"in the future", r"the future of", r"someday", r"years from now", r"by (?:20[4-9]\d|2[1-9]\d\d)",
                 r"in (?:20[4-9]\d|2[1-9]\d\d)", r"futuristic", r"colon(?:y|ies) on mars", r"next century", r"centuries from now"),
    "space": _W(r"black holes?", r"galax(?:y|ies)", r"exoplanets?", r"big bang", r"the universe", r"deep space", r"nebula\w*",
                r"supernova\w*", r"neutron stars?", r"event horizon", r"asteroids?", r"comets?", r"dark matter",
                r"surface of (?:mars|venus|mercury|jupiter|titan|europa|the moon)", r"the early earth"),
    "described": _W(r"legend (?:says|has it|tells)", r"according to (?:legend|myth|the story)", r"the story goes", r"myths?",
                    r"mythical", r"mythology", r"folklore", r"was said to", r"they believed", r"lost city", r"atlantis",
                    r"sea monsters?", r"the underworld", r"(?:greek|norse|egyptian) gods"),
}
NEVER = _W(r"subscribe", r"comment below", r"like this video", r"sponsor\w*", r"link in the description", r"this video",
           r"patreon", r"my channel")
PERSON = _W(r"mr", r"mrs", r"ms", r"dr", r"president", r"prime minister", r"ceo", r"founder", r"co-founder", r"actor", r"actress",
            r"singer", r"rapper", r"celebrit(?:y|ies)", r"influencer", r"youtuber", r"billionaire", r"millionaire", r"portrait",
            r"selfie", r"interview\w*", r"senator", r"chancellor", r"minister", r"governor", r"mayor", r"pope", r"dictator",
            r"athlete", r"footballer", r"himself", r"herself", r"he said", r"she said", r"told reporters", r"tweeted", r"his wife",
            r"her husband", r"biography", r"lookalike", r"likeness")
TITLE_NAME = re.compile(r"\b(?i:king|queen|emperor|empress|pharaoh|pope|saint|st\.?|tsar|czar|sultan|president|general|admiral|"
                        r"captain|lord|lady|sir|dr\.?|mr\.?|mrs\.?|ms\.?|prince|princess|duke|duchess|chief)\s+[A-Z][a-z]")
EVIDENCE = _W(r"news", r"breaking", r"footage", r"filmed", r"recorded", r"caught on (?:camera|video)", r"cctv", r"dashcam",
              r"bodycam", r"video shows", r"press conference", r"announced", r"announcement", r"reported", r"headlines?",
              r"protests?", r"elections?", r"riots?", r"court", r"trial", r"lawsuits?", r"sued", r"arrested", r"police", r"leaked",
              r"statement", r"evidence", r"proof", r"documents?", r"screenshots?", r"websites?", r"charts?", r"graphs?", r"maps?",
              r"satellite (?:image|photo)s?", r"data", r"statistics", r"receipts?", r"stock price", r"shares", r"earnings",
              r"crash(?:ed)?", r"shooting", r"terror\w*", r"invasion", r"missiles?", r"airstrikes?", r"official(?:ly)?",
              r"photograph(?:ed)?", r"real photo", r"on camera", r"prices?")
NUMBERS = re.compile(r"\$\s?\d|\d\s?%|\bpercent\b|\bper cent\b", re.I)     # a money / share line: a stat card's real footage
BRANDS = _W(r"iphone", r"ipad", r"macbook", r"tesla", r"spacex", r"google", r"youtube", r"microsoft", r"facebook", r"instagram",
            r"tiktok", r"twitter", r"netflix", r"disney", r"pixar", r"marvel", r"nike", r"adidas", r"coca[- ]cola", r"pepsi",
            r"mcdonald'?s", r"burger king", r"kfc", r"starbucks", r"costco", r"walmart", r"ikea", r"samsung", r"sony", r"nintendo",
            r"playstation", r"xbox", r"boeing", r"airbus", r"toyota", r"honda", r"bmw", r"mercedes(?:-benz)?", r"audi", r"porsche",
            r"ferrari", r"lamborghini", r"volkswagen", r"nissan", r"hyundai", r"chevrolet", r"rolex", r"gucci", r"louis vuitton",
            r"chanel", r"prada", r"lego", r"barbie", r"nvidia", r"openai", r"chatgpt", r"uber", r"airbnb", r"mastercard", r"paypal",
            r"bitcoin", r"exxon", r"red bull", r"fortnite", r"minecraft", r"pok[eé]mon", r"logos?", r"brand(?:s|ed)?",
            r"trademark\w*", r"brand names?")
BRANDS_CASE = re.compile(r"\b(Apple|Amazon|Meta|Target|Shell|Windows|Visa|Puma|Intel|AMD|Ford|Kia|Jeep|Coke|GTA|DC|BP|Inc|Corp|Ltd|"
                         r"Jaguar|Dove|Gap|Subway|Oracle|Tide|Uber)\b")
_RECENT = re.compile(r"\b(18[4-9]\d|19\d\d|20[0-2]\d|203[0-5])s?\b")        # a year with photos / footage of it (1840-2035)
_FUTURE_YEAR = re.compile(r"\b(20[4-9]\d|2[1-9]\d\d)\b")
_OLD_YEAR = re.compile(r"\b(?:in|by|around|circa|c\.)\s+(\d{1,3}|1[0-7]\d\d|18[0-3]\d)\b(?!\s*(?:%|percent|people|years|km|miles|meters|metres|feet|tons|dollars))", re.I)
# capitalised words that are not a name: a run of capitalised words made only of these is not a person / brand / place
_GENERIC = set("""the a an and of in on at to for from with by this that these those it its his her their our your my we you they he she
 i ancient medieval roman romans empire black death middle ages age stone bronze iron ice great old new world war first second third
 north south east west northern southern eastern western central upper lower big bang milky way solar system earth moon sun mars venus
 mercury jupiter saturn titan europa god gods king queen sea ocean river mountain mountains desert forest island islands valley lake
 kingdom empire republic dynasty atlantis viking vikings egyptian egyptians greek greeks persian persians mayan mayans aztec aztecs
 christmas easter january february march april may june july august september october november december monday tuesday wednesday
 thursday friday saturday sunday but so then when while if what why how where who imagine picture now today one two three four five
 six seven eight nine ten hundreds thousands millions inside deep under over after before during""".split())
_TOKEN = re.compile(r"[A-Za-zÀ-ɏ][\w'À-ɏ-]*|[.!?:;]")


def _gen(w):
    w = w.lower()
    w = w[:-2] if w.endswith("'s") else w
    return w in _GENERIC


def _acronym(w):
    """CVS, NASA, IBM: a brand / an organisation even at the start of a sentence (not BC, DNA, UFO or a Roman numeral)"""
    return len(w) >= 2 and w.isupper() and w not in {"BC", "BCE", "AD", "CE", "DNA", "RNA", "UFO", "UFOS", "OK", "TV"} \
        and not re.fullmatch(r"[IVXLC]+", w)


def names(text):
    """-> (full, single): full = runs of capitalised words with 2+ that are not generic ("Elon Musk", "Julius Caesar" - a person's
    name, or a brand / place of two words); single = one non-generic capitalised word mid-sentence ("Egypt", "Musk", "Tesla")"""
    full, single, run, start = [], [], [], True
    toks = _TOKEN.findall(text or "") + ["."]
    for tok in toks:
        cap = tok[:1].isupper()
        if cap and not (start and _gen(tok)):
            run.append((tok, start))
        else:
            if run:
                real = [w for w, st in run if not _gen(w)]
                if len(real) >= 2:
                    full.append(" ".join(w for w, _ in run))
                elif len(real) == 1 and not (len(run) == 1 and run[0][1] and not _acronym(run[0][0])):   # one word that only
                    single.append(real[0])                                                          # starts the sentence: not a name
                run = []
        start = tok in ".!?:;"
    return full, single


def style_of(plan, job=None):
    """the video's style id: the request's options.style, else the plan's style / theme"""
    return ((job or {}).get("options") or {}).get("style") or (plan or {}).get("style") or (plan or {}).get("theme") or ""


def base_footage(style):
    """the style's OWN FOOTAGE SHOT templates - the only templates an AI picture may sit in: a reaped style and the style packs put
    one on EVERY footage shot (a reaped <id>_shot, Deep Wild's deep_wild_footage, Red Protocol's red_protocol_footage ...), and each
    was refused as a card, so pick found nothing (bug mwmdsbce, 2026-11-21). studio/plan_agents.py base_templates - the classifier
    of the graphics quota and hf_build's _own_footage_shot: the reaper's devices.json "base": true, the notes' "On EVERY footage /
    photo shot", a doc that opens "a footage / photo shot full frame". Never a media slot: a page, a post, a person card, a document
    or framed evidence draws the shot's own picture too (the review: by their slot 85 pack templates that are no footage shot passed,
    42 of them GTA frames) - every template outside this set stays a device. Empty for the 12 catalog styles (their templates stay
    refused as before), no style and one that does not load"""
    if not style:
        return set()
    try:
        from studio import styles as S
        if style in {x["id"] for x in S.STYLES}:
            return set()
        from studio import plan_agents as PA          # (about 1 s to load: only for a pack / member / add-on style)
        return set(PA.base_templates(S.get(style)))
    except Exception:                                   # noqa: BLE001 - a broken style never makes a shot an AI one
        return set()


def frame_no(shot, base=()):
    """-> why the shot's frame never takes an AI picture (None: it may) - judge() when the shots are picked, _apply() again before a
    picture goes in (the graphics pass, the counter mapping or a review card may have put a device on the shot since): "ai": false,
    a card / screenshot / layout "inset" (a framed document / web page), a template that is not the style's own footage shot (base:
    base_footage), a name card on it, a base shot dressed as dated archive footage (an archive mode or framing, a date stamp)"""
    if shot.get("ai") is False:
        return "the planner said no"
    if shot.get("kind") in ("card", "screenshot") or shot.get("layout") == "inset":
        return "a card / screenshot / inset shot"
    tp = shot.get("template")
    if tp and not (isinstance(tp, dict) and tp.get("type") in base):
        typ = tp.get("type") if isinstance(tp, dict) else None
        return (f"{NOT_BASE} ({typ if isinstance(typ, str) and typ else '?'}): a page, a post, a name card, a document or a graphic")
    if any((o or {}).get("type") == "lower_third" for o in shot.get("overlays") or []):
        return "a name card on it (a real person or place)"
    if isinstance(tp, dict) and (str(tp.get("mode") or "").strip().lower() in ARCHIVE_MODES
                                 or str(tp.get("fit") or "").strip().lower() in ARCHIVE_FITS
                                 or any(_stamped(tp.get(k)) for k in DATE_KEYS)):
        return "its frame dresses it as dated archive footage (an archive look or framing, or a year / date stamp): a real record"
    return None


NOT_BASE = "its template is not the style's own footage shot"   # (+ its template id: Claude's status line - add() says it plainly)
# (2026-11-22, the review of bug mwmdsbce) a base footage shot can be dressed as a dated record - Teal Dossier's footage shot has
# "mode": "archive" + "year": "1969" (greyscale, pillarboxed, a year stamp): an AI picture there reads as real archive footage.
# (2026-11-22 review F1) Red Protocol's planner puts its red_protocol_footage on a shot ONLY to mark 4:3 archive footage -
# {"type":"red_protocol_footage","fit":"contain"}, pillarboxed inside the band (its plain shots carry no template): that framing
# is an archive record too (no other pack's base shot takes a "fit")
ARCHIVE_MODES = ("archive", "newsreel")
ARCHIVE_FITS = ("contain",)
DATE_KEYS = ("year", "date", "dateline", "stamp", "timestamp")
# (2026-11-23 review) frame_no's reasons in the member's plain words - add's refusal and a held picture's refused skip, which the page
# shows as they are: never a template id, and true for each reason (a 4:3 archive shot or "ai": false is no graphic). Claude's
# status line keeps frame_no's own words
PLAIN_NO = (("the planner said no", "the video's plan marks it for real footage only"),
            ("a card / screenshot / inset", "it is a card, a screenshot or a framed inset in the video now"),
            (NOT_BASE, "it is a graphic in the video now (a page, a post, a name card, a document or a chart)"),
            ("a name card on it", "a name card is on it now (a real person or place)"),
            ("its frame dresses it as dated archive footage", "it is dressed as dated archive footage now (a real record)"))


def plain_no(no):
    """frame_no's reason -> the member's words (PLAIN_NO; any other: said without a reason)"""
    no = str(no or "")
    return next((w for k, w in PLAIN_NO if no.startswith(k)), "the video's plan changed it since it was picked")


def _stamped(v):
    """a date-stamp value the frame really prints: a number, or a non-empty text that is not a "<placeholder>" """
    if isinstance(v, bool) or v is None:
        return False
    if isinstance(v, (int, float)):
        return True
    return isinstance(v, str) and bool(v.strip()) and not re.fullmatch(r"\s*<[^<>]*>\s*", v)


def template_words(tp):
    """the words a shot's template prints on it (its name / label / text / title ... and list items: the keys studio.tplsync reads
    as its words), each one a sentence of its own; a "<placeholder>" left out - judge() reads them like the shot's own words"""
    if not isinstance(tp, dict):
        return ""
    from studio import tplsync as TS
    out = []

    def walk(v):
        if isinstance(v, str):
            if v.strip() and not re.fullmatch(r"\s*<[^<>]*>\s*", v):
                out.append(v.strip())
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
    for k in TS.NAME_KEYS + TS.LIST_KEYS:
        walk(tp.get(k))
    return ". ".join(out)


def judge(shot, line="", subject="", base=()):
    """-> (score, why, never): score > 0 = suits an AI image (the more cue groups, the better); never = a hard no (a real person,
    a brand, evidence, a card / screenshot / name card / a template other than the style's own footage shot - frame_no, base =
    base_footage -, too short) with the reason"""
    no = frame_no(shot, base)
    if no:
        return 0, [], no
    if float(shot.get("end") or 0) - float(shot.get("start") or 0) < MIN_SECONDS:
        return 0, [], "too short for a still"
    look = ". ".join(x for x in [shot.get("must_show") or "", ". ".join(shot.get("queries") or []), shot.get("ai_prompt") or "",
                                 template_words(shot.get("template"))] if x)
    text = f"{look}. {line}"
    if NEVER.search(text):
        return 0, [], "the channel talking (subscribe, sponsor)"
    if PERSON.search(text) or TITLE_NAME.search(text):
        return 0, [], "a real person"
    if BRANDS.search(text) or BRANDS_CASE.search(text):
        return 0, [], "a real brand / logo"
    full, single = names(text)
    if full:
        return 0, [], f"a name ({full[0]}): a real person, brand or place"
    why = [g for g, rx in CUES.items() if rx.search(text)]
    if _FUTURE_YEAR.search(text) and "future" not in why:
        why.append("future")
    if _OLD_YEAR.search(text) and "past" not in why:
        why.append("past")
    # (footage round 3, gap 32: the plan's own narrow mark - plan_gemini.plan_nofilm - never a bare "extinct" / a period name: an
    # Ediacaran / Cretaceous deep-time line, a megalodon line)
    if shot.get("nofilm") and "past" not in why:
        why.append("past")
    if single and not {"past", "space", "described", "hypothetical", "future"} & set(why):
        return 0, [], f"a named real thing ({single[0]}): real footage of it exists"
    hard = {"past", "space", "inside"} & set(why)
    if (EVIDENCE.search(text) or NUMBERS.search(text)) and not hard:
        return 0, [], "must be real evidence (news, a document, a number, a filmed event)"
    if _RECENT.search(text) and "future" not in why:
        return 0, [], "a recent year - real footage exists"
    if subject and re.search(rf"\b{re.escape(subject)}\b", look, re.I) and not hard | ({"hypothetical"} & set(why)):
        return 0, [], f"the video's real subject ({subject}): real footage of it exists"
    score = 2 * len(why) + (1 if shot.get("ai") is True else 0)
    if shot.get("ai") is True and not why:
        return 1, ["planner"], None
    return max(0, score), why, None


def choose(shots, level, line_for=None, subject="", keep=(), base=()):
    """the picks: [(index, score, why)] - level few ~10 % / some ~25 % of the shots, spread over the video (one per stretch first),
    never two in a row. keep = shot ids that must stay (a picture is already there, if not a hard no); base = the style's own
    footage shot templates (base_footage)."""
    frac = LEVELS.get(level_of(level))
    if not frac or not shots:
        return []
    line_for = line_for or (lambda s: "")
    keep = {str(k) for k in keep}
    judged = []
    for i, s in enumerate(shots):
        score, why, never = judge(s, line_for(s), subject, base)
        if never:
            continue
        # (footage round 3, gap 32: plan_nofilm's automatic "ai": true is a preference inside the member's few / some level, never
        # a pick past it - a dinosaur script marks most of its lines: 6 of 24 on "few" instead of ~10 %. A planner's or Claude's
        # own "ai": true on any other shot still overrides the level, as before)
        mark = s.get("ai") is True and not s.get("nofilm")
        forced = str(s.get("id")) in keep or mark
        if score > 0 or forced:
            judged.append((i, score + (100 if str(s.get("id")) in keep else 50 if mark else 10 if s.get("ai") is True else 0), why))
    n = max(1, round(len([s for s in shots if s.get("kind") != "card"]) * frac))
    by = {i: (sc, why) for i, sc, why in judged}
    chosen = set()
    free = lambda i: i not in chosen and i - 1 not in chosen and i + 1 not in chosen
    for i, sc, _w in sorted(judged, key=lambda x: (-x[1], x[0])):    # the planner's / the member's first
        if sc >= 50 and free(i):
            chosen.add(i)
    if len(chosen) < n:                                              # one per stretch of the video, the best of each
        size = len(shots) / n
        for b in range(n):
            if len(chosen) >= n:
                break
            lo, hi = int(round(b * size)), int(round((b + 1) * size))
            if any(lo <= c < hi for c in chosen):
                continue
            opts = sorted((i for i in by if lo <= i < hi and free(i)), key=lambda i: (-by[i][0], i))
            if opts:
                chosen.add(opts[0])
    for i in sorted(by, key=lambda i: (-by[i][0], i)):               # still short: the best of what is left
        if len(chosen) >= n:
            break
        if free(i):
            chosen.add(i)
    return [(i, by[i][0], by[i][1]) for i in sorted(chosen)]


# ------------------------------------------------------------------ the prompt
STYLE_LOOK = {   # theme -> (what kind of picture, its grade / palette); everything else: photoreal + words from the style's description
    "comiclore": ("comic-book panel illustration with bold ink lines and halftone shading", "bright flat comic colours"),
    "sant_senior": ("white chalk line drawing on a dark slate blackboard", "chalk white with a few soft pastel chalk accents"),
    "collage_paper": ("halftone cut-out photo collage on torn paper", "cream, salmon, navy and mustard paper tones with grain"),
    "dispatch": ("1940s black-and-white archive photograph", "high-grain monochrome, soft vignette"),
    "parallax_archive": ("photorealistic archive-era photograph", "cold desaturated grade, heavy vignette, grain and dust"),
    "flighttest": ("photorealistic archive-style photograph", "cold teal grade, heavy vignette"),
    "flightred": ("photorealistic archive-style photograph", "cold teal-grey grade, heavy vignette"),
    "deep_wild": ("photorealistic nature photograph", "cool dark blue-green grade, heavy vignette"),
    "documentary": ("photorealistic cinematic photograph", "warm golden light, soft film grain"),
    "deepdive": ("photorealistic cinematic photograph", "dark cool tones with gold highlights"),
    "far_places": ("photorealistic cinematic landscape photograph", "natural warm light, soft haze"),
    "gamehype": ("photorealistic cinematic game-trailer still", "saturated contrast with neon accents"),
    "redmap": ("photorealistic cinematic photograph", "dark cold grade with one red accent"),
    "wartech": ("photorealistic cinematic photograph", "deep navy grade with red accents"),
    "apex_tier": ("photorealistic wildlife / paleo-art photograph", "natural colours, dark moody background"),
}
_ILLUSTRATED = re.compile(r"\b(illustrat\w*|cartoon\w*|comic\w*|anime|hand[- ]drawn|drawings?|chalk\w*|watercolou?r|paper[- ]collage|"
                          r"collage|stick[- ]?(?:man|figure)s?|2d animation|flat vector)\b", re.I)
_GRADE = re.compile(r"\b(cold|cool|warm|teal|dark|desaturated|golden|sepia|black[- ]and[- ]white|monochrome|navy|pastel|neon|"
                    r"vintage|grain|vignette|moody|muted|high[- ]contrast|amber|emerald|cyan)\b", re.I)


def style_look(style_id):
    """(render, grade) for the request's style"""
    st = None
    if style_id:
        try:
            from studio import styles as S
            st = S.get(style_id)
        except Exception:                               # noqa: BLE001 - a broken style pack never blocks a prompt
            st = None
    theme = (st or {}).get("theme") or style_id or ""
    if theme in STYLE_LOOK:
        return STYLE_LOOK[theme]
    words = " ".join(str((st or {}).get(k) or "") for k in ("tagline", "description"))
    render = ("illustration in the style of " + _ILLUSTRATED.search(words).group(1).lower()
              if _ILLUSTRATED.search(words) else "photorealistic cinematic photograph")
    grade = list(dict.fromkeys(m.group(1).lower() for m in _GRADE.finditer(words)))[:4]
    return render, (", ".join(grade) + " colour grade") if grade else "natural cinematic colour grade"


_SEARCHY = re.compile(r"\b(footage|stock|b-?roll|broll|clip|video|4k|hd|uhd|1080p|photo of|image of|picture of|photograph of|"
                      r"timelapse of|time-?lapse|aerial footage|drone footage)\b", re.I)
_PEOPLE = re.compile(r"\b(people|person|man|men|woman|women|child|children|kids?|soldiers?|workers?|crowds?|villagers?|"
                     r"farmers?|sailors?|warriors?|knights?|monks?|priests?|humans?|families|family|tribe\w*|explorers?|kings?|queens?|"
                     r"pharaohs?|emperors?|rulers?|legions?|armies|army|slaves?|hunters?|miners?|astronauts?|patients?|doctors?)\b", re.I)


def scene_words(shot, line=""):
    s = shot.get("ai_prompt") or shot.get("must_show") or next(iter(shot.get("queries") or []), "") or line
    s = _SEARCHY.sub("", str(s))
    s = re.sub(r"\s+", " ", re.sub(r"\s+([,.;:])", r"\1", s)).strip(" ,.;:-")
    return (s[0].upper() + s[1:]) if s else "A cinematic scene that shows the idea of this moment"


def build_prompt(shot, line="", style=None, look=None):
    """one Arena prompt for one shot: 16:9 first, the style's kind of picture + grade, the scene, people only as anonymous far
    figures, a full frame the camera can move across, then the no text / logos / faces / watermark line"""
    render, grade = look or style_look(style)
    scene = scene_words(shot, line)
    parts = [f"16:9 widescreen {render} for a documentary video, {grade}.", scene + "."]
    if _PEOPLE.search(scene):
        parts.append("Any people only as small anonymous figures, seen from behind or far away.")
    parts += ["Detail across the whole frame and no borders (the video slowly zooms and pans across it).", NO_EXTRA]
    return " ".join(parts)


# ------------------------------------------------------------------ pick / prompts
def _project(slug):
    d = pdir(slug)
    plan = _j(os.path.join(d, "plan.json"))
    if not isinstance(plan, dict) or not plan.get("shots"):
        raise AiError("This video has no shot plan yet: the shots are picked when Claude plans the video.")
    words = _j(os.path.join(d, "words.json"), {}) or {}
    job = _j(os.path.join(d, "job.json"), {}) or {}
    return d, plan, words, job


def pick(slug, level=None):
    """choose the shots (saved in ai_broll/state.json) and write the prompts -> the state"""
    with _LOCK:
        d, plan, words, job = _project(slug)
        st = load_state(slug)
        if level is not None:
            if not level_of(level):
                raise AiError("The level is few or some.")
            set_job_level(slug, level)
        lv = level_of(level) or level_of((job.get("options") or {}).get("ai_broll")) or level_of(st.get("level"))
        if not lv:
            raise AiError("AI images are off for this video (the request's choice). Use --level few or --level some to turn them on.")
        shots = shots_of(plan, words)
        lines = {str(s.get("id")): line_of(s, words) for s in shots}
        keep = [k for k, v in st["files"].items() if os.path.isfile(os.path.join(d, v.get("file", "")))]
        skipped = set(st["skipped"])
        cands = [s for s in shots if str(s.get("id")) not in skipped]
        style = style_of(plan, job)
        base = base_footage(style) if any(s.get("template") for s in cands) else set()   # (read only when a shot has a template)
        got = choose(cands, lv, lambda s: lines.get(str(s.get("id")), ""), plan.get("subject") or "", keep, base)
        look = style_look(style)
        st["level"] = lv
        st["picked"] = []
        for n, (i, score, why) in enumerate(got, 1):
            s = cands[i]
            sid = str(s.get("id"))
            st["picked"].append({"n": n, "id": sid, "start": round(float(s.get("start") or 0), 2), "line": lines.get(sid, ""),
                                 "prompt": build_prompt(s, lines.get(sid, ""), look=look), "score": min(score, 99), "why": why})
        st["shots"] = len(shots)
        save_state(slug, st)
        _write_prompts(slug, st)
        return st


def prompts(slug):
    """the prompts again (after Claude changed a shot's "ai_prompt" / must_show, or the style) -> the state"""
    with _LOCK:
        d, plan, words, job = _project(slug)
        st = load_state(slug)
        if not st["picked"]:
            raise AiError(f"No shots picked yet: python -m studio.aibroll pick {slug}")
        look = style_look((job.get("options") or {}).get("style") or plan.get("style") or plan.get("theme"))
        by = {str(s.get("id")): s for s in shots_of(plan, words)}
        for p in st["picked"]:
            s = by.get(p["id"])
            if s:
                p["line"] = line_of(s, words)
                p["prompt"] = build_prompt(s, p["line"], look=look)
        save_state(slug, st)
        _write_prompts(slug, st)
        return st


def _clock(sec):
    sec = int(round(sec or 0))
    return f"{sec // 60}:{sec % 60:02d}"


def _write_prompts(slug, st):
    rows = [{"n": p["n"], "shot": p["id"], "at": _clock(p.get("start")), "line": p.get("line", ""), "prompt": p["prompt"]}
            for p in st["picked"]]
    _write_json(os.path.join(folder(slug), "prompts.json"), rows)
    out = [f"AI images for this video (beta) - {len(rows)} prompts. Paste them one by one on Arena ({ARENA}, Image + Battle).",
           "Name each download with its number first (01_..., 02_...) or drop them in this order on the page.", ""]
    for r in rows:
        out += [f"{r['n']:02d}  (shot {r['shot']}, {r['at']})  {r['line']}", r["prompt"], ""]
    _write_text(os.path.join(folder(slug), "prompts.txt"), "\n".join(out))


# ------------------------------------------------------------------ pictures in / out
_MODEL = re.compile(r"(gpt-image-[a-z0-9.]+|gpt-image|dall-?e-?\d|imagen-?[a-z0-9.]*|gemini-[a-z0-9.-]*image[a-z0-9.-]*|nano-?banana[a-z0-9-]*|flux[-a-z0-9.]*|"
                    r"seedream[-a-z0-9.]*|ideogram[-a-z0-9.]*|recraft[-a-z0-9.]*|hunyuan[-a-z0-9.]*|qwen-image[-a-z0-9.]*|midjourney[-a-z0-9.]*|"
                    r"hidream[-a-z0-9.]*|stable-diffusion[-a-z0-9.]*|sdxl|kling[-a-z0-9.]*)", re.I)


def model_from(name):
    m = _MODEL.search(os.path.basename(name or ""))
    return m.group(1).strip("-_.") if m else ""


# (2026-11-22 review F8) where the member made the picture - add --via (the page's drops: Arena) - named by its credit, in the
# frame too: a ChatGPT picture said "AI image (Arena)". VIA_MODEL: its model when the picture names none (ChatGPT has one)
VIA = {"arena": "Arena", "chatgpt": "ChatGPT", "muse": "Muse"}   # (Rona Muse patch: muse = made by Muse's own image tool)
VIA_MODEL = {"chatgpt": "GPT image", "muse": "Muse image"}


def credit(model="", via="arena"):
    """a picture's credit line: where it was made (VIA) + its model - "AI image (ChatGPT, GPT image), made by the channel" """
    where, model = VIA.get(via) or VIA["arena"], model or VIA_MODEL.get(via) or ""
    return f"AI image ({where}, {model}), made by the channel" if model else f"AI image ({where}), made by the channel"


def _entry(sid, info):
    return {"platform": "ai-image", "kind": "image", "file": info["file"], "from": 0, "to": 0,
            "title": credit(info.get("model"), info.get("via")), "channel": "made by the channel", "url": "",
            "license": f"own picture (made with AI on {VIA.get(info.get('via')) or VIA['arena']})", "query": "ai_broll",
            "ai": True, "model": info.get("model") or ""}


SOURCE_KEYS = ("credit", "source")                     # a template's own source line (apex_tier_clip, a reaped <id>_shot: credit)


def frame_credit(tp, params, entry):
    """the source line a shot's template draws on an AI picture (bug mwmdsbce review): studio/hf_build.py calls it right before the
    template - when the shot's sources.json entry is an AI picture (its "ai", _entry), every credit / source parameter the template
    takes (SOURCE_KEYS: Apex Tier's apex_tier_clip, a reaped base shot) says that entry's credit, "AI image (Arena, <model>), made by
    the channel" ('' without one; 2026-11-22 review F8: where it was made - "AI image (ChatGPT, GPT image) ..." for add --via
    chatgpt) - never the plan's "NASA / JPL-Caltech" or "Wikimedia Commons, CC BY-SA" over an AI picture. The
    picture and its credit come from the same entry: clear puts the real one back and the plan's credit shows again, and no later
    rewrite of the template brings the old credit back. tp = the call's parameters (changed in place), params = the template's
    signature parameters -> the keys it set"""
    if not isinstance(tp, dict) or not isinstance(entry, dict) or not entry.get("ai"):
        return []
    keys = [k for k in SOURCE_KEYS if k in params or k in tp]
    for k in keys:
        tp[k] = str(entry.get("title") or "")
    return keys


_BASE_AT = {}                                          # style -> (when, base_footage(style)): status() on every refresh of the page


def _base_now(style, keep=60.0):
    """base_footage(style) kept a minute - status() runs on every refresh of the page's panel and base_footage reads the styles +
    the style's notes (1-2 s on a busy PC); pick / add / apply read it fresh"""
    hit = _BASE_AT.get(style)
    if hit and time.monotonic() - hit[0] < keep:
        return hit[1]
    b = base_footage(style)
    _BASE_AT[style] = (time.monotonic(), b)
    return b


def frames_now(slug, ids, plan=None, job=None, fresh=True):
    """{shot id: why it takes no AI picture now (frame_no)} for the shots ids of the plan as it is now - a shot that may take one,
    or is not in the plan, is left out. plan / job: already read (status); fresh=False: the style's base templates kept a minute"""
    d = os.path.join(PROJ, slug)
    plan = (_j(os.path.join(d, "plan.json"), {}) or {}) if plan is None else plan
    by = {}
    for s in (plan.get("shots") or [] if isinstance(plan, dict) else []):
        if isinstance(s, dict):
            by.setdefault(str(s.get("id")), s)
    ids = [i for i in ids if i in by]
    base = set()
    if any(by[i].get("template") for i in ids):
        style = style_of(plan, (_j(os.path.join(d, "job.json"), {}) or {}) if job is None else job)
        base = base_footage(style) if fresh else _base_now(style)
    return {i: no for i in ids for no in (frame_no(by[i], base),) if no}


def _frame_now(slug, sid):
    """why shot sid of the plan as it is now takes no AI picture (frame_no; None: it may, or it is not in the plan)"""
    return frames_now(slug, [sid]).get(sid)


def _pic(d, info):
    """a picture entry's file (its path in the project) when it is on disk, else None"""
    f = (info or {}).get("file")
    return f if f and os.path.isfile(os.path.join(d, *f.split("/"))) else None


def add(slug, shot_id, src, model=None, filename="", via=None):
    """a picture (path or bytes) for a picked shot -> media/ai_shot_<id>_<n>.jpg, used in the video -> {id, n, file, kb, fit, axis, cut}.
    via = where the member made it (VIA: "arena" - the page's drops - or "chatgpt"), named by its credit"""
    from studio import thumbnail as TH
    d = pdir(slug)
    sid = str(shot_id).strip()
    via = str(via or "arena").strip().lower()
    if via not in VIA:
        raise AiError(f"--via is where the picture was made: {' or '.join(VIA)} (not {via!r}).")
    with _LOCK:
        st = load_state(slug)
        p = next((x for x in st["picked"] if x["id"] == sid), None)
        if not p:
            raise AiError(f"Shot {sid} is not one of the AI image shots of this video (python -m studio.aibroll status {slug}).")
        if isinstance(src, (bytes, bytearray)) and len(src) > MAX_UPLOAD:
            raise AiError("That file is too big (over 25 MB). Use the picture you downloaded from Arena.")
        no = _frame_now(slug, sid)                     # (the plan may have put a device on it since the pick: never "added" there)
        if no:                                         # (2026-11-22 review F4: in plain words - never the template's own id -, true
            raise AiError(f"Shot {sid} takes no AI picture now - {plain_no(no)}. It keeps its real footage.")   # for each reason)
        old = (st["files"].get(sid) or {}).get("file")
        k = 1                                          # a new name per picture: a file the page / a player still has open never blocks it
        while os.path.exists(os.path.join(d, "media", f"ai_shot_{sid}_{k}.jpg")) or old == f"media/ai_shot_{sid}_{k}.jpg":
            k += 1
        rel = f"media/ai_shot_{sid}_{k}.jpg"
        fit = {}
        try:
            im = TH.fit_16x9(TH.open_image(bytes(src) if isinstance(src, (bytes, bytearray)) else src), fit)
            _p, size, _q = TH.save_jpg(im, os.path.join(d, *rel.split("/")), limit=4_000_000)
        except TH.ThumbError as e:
            raise AiError(str(e).replace("for a thumbnail", "for a video picture")) from None
        name = filename or (src if isinstance(src, str) else "")
        if old and old != rel:
            try:
                os.remove(os.path.join(d, *old.split("/")))
            except OSError:
                pass
        st["files"][sid] = {"file": rel, "model": (model or model_from(name) or "").strip()[:60], "orig": os.path.basename(name)[:120],
                            "added": time.time(), "fit": fit.get("mode"), "via": via}
        st["skipped"] = [x for x in st["skipped"] if x != sid]
        save_state(slug, st)
        _apply(slug, st)
        return {"id": sid, "n": p["n"], "file": rel, "kb": size // 1024, "fit": fit.get("mode"), "axis": fit.get("axis"),
                "cut": fit.get("cut")}


def clear(slug, shot_id, skip=False):
    """the picture out, the shot's real footage back; skip=True: "Skip - keep real footage" (it stops waiting for a picture). (2026-11-22
    review F4) A skip never deletes a HELD picture (its shot takes no AI picture now and keeps its real footage anyway - _apply's
    frame_no; the picture goes back in when that changes): refused - only clear without skip, the page's Remove the picture, deletes
    it. (2026-11-23 review) Held = its file is still on disk, as status() says: a held row whose picture vanished skips as any row"""
    d = pdir(slug)
    sid = str(shot_id).strip()
    with _LOCK:
        st = load_state(slug)
        if skip and sid in st["held"] and _pic(d, st["files"].get(sid)):
            raise AiError(f"Shot {sid} keeps its real footage already - {plain_no(st['held'][sid])} - and its picture is kept for when "
                          f"that changes. To delete the picture: python -m studio.aibroll clear {slug} {sid} (the page: Remove the "
                          "picture).")
        info = st["files"].pop(sid, None)
        if info:
            try:
                os.remove(os.path.join(d, *info["file"].split("/")))
            except OSError:
                pass
        if skip and sid not in st["skipped"]:
            st["skipped"].append(sid)
        save_state(slug, st)
        _apply(slug, st)
        return bool(info)


def unskip(slug, shot_id):
    sid = str(shot_id).strip()
    with _LOCK:
        st = load_state(slug)
        st["skipped"] = [x for x in st["skipped"] if x != sid]
        save_state(slug, st)
        return True


def _named(name, picked):
    """the picked shots a file name names, in match order: "shot12" (a picked shot's id), then the prompt number at its start
    (01_..., 2-..., "03 ...") - [] for a name with neither"""
    base = os.path.basename(name)
    s = re.search(r"shot[\s_-]?(\d+)", base, re.I)
    m = re.match(r"^\s*(\d{1,3})(?=[\s_.\-)]|$)", base)
    by_n = {int(p["n"]): p["id"] for p in picked}
    return [x for x in (s.group(1) if s and s.group(1) in {p["id"] for p in picked} else None,
                        by_n.get(int(m.group(1))) if m else None) if x]


def match_files(names, picked, have=(), in_order=True):
    """drop-all: file names -> {name: shot id}. A name that starts with a prompt number (01_..., 2-..., "03 ...") goes to that
    prompt's shot, "shot12" to shot 12 - or to none when another picture of the drop took it (2026-11-23 review: a picture named
    for a shot never goes on to another one); the rest go, in name order, to the picked shots that have no picture yet (have: the
    ids that take none in order) - in_order=False: the rest go to no shot (match_drop)"""
    out, rest = {}, []
    for nm in names:
        own = _named(nm, picked)
        sid = own[0] if own and own[0] not in out.values() else None   # (its FIRST named shot or none - 2026-11-24 review: a
        #                                                               shotNN taken never moved it on to its prompt number's shot)
        if sid:
            out[nm] = sid
        elif not own:
            rest.append(nm)
    free = [p["id"] for p in picked if p["id"] not in out.values() and p["id"] not in set(have)] if in_order else []
    for nm, sid in zip(sorted(rest, key=lambda x: os.path.basename(x).lower()), free):
        out[nm] = sid
    return out


def match_drop(names, rows):
    """the page's drop all (app/aibroll_api.py): file names -> ({name: shot id}, {name: why it goes to no shot, in plain words}).
    rows = status()["picked"]. (2026-11-23 review) prompts.txt is written at the pick and lists every picked shot - a shot the plan
    changed since (state "off") or the member skipped is still in it, so the member may hold a picture made for it: a picture
    without a number put in order past such a shot lands on the next shot's line with no error. So: a name with a prompt number
    (01_...) or "shot12" goes to its own shot, whatever its row (add() refuses one that takes no AI picture now, in plain words) -
    a skipped shot's number is answered here, never passed on to another shot (nor a second picture for one shot); the rest go in
    name order to the shots still waiting (no picture, not held, not off / skipped) only when no off or skipped shot without a
    picture comes before one of them - else each is answered: name it with its prompt number, or drop it on its own shot"""
    rows = sorted(rows, key=lambda r: int(r.get("n") or 0))
    open_ = {r["id"] for r in rows if r.get("state") == "waiting" and not r.get("file")}
    last = max((int(r.get("n") or 0) for r in rows if r["id"] in open_), default=0)
    gap = next((r for r in rows if not r.get("file") and r.get("state") in ("off", "skipped") and int(r.get("n") or 0) < last), None)
    plan = match_files(names, rows, have=[r["id"] for r in rows if r["id"] not in open_], in_order=gap is None)
    skipped = {r["id"] for r in rows if r.get("state") == "skipped" and not r.get("file")}
    why = {}
    for nm in names:
        sid, own = plan.get(nm), _named(nm, rows)
        sk = sid if sid in skipped else None if sid else next((x for x in own if x in skipped), None)
        if sk:
            plan.pop(nm, None)
            why[nm] = f"Shot {sk} keeps its real footage (skipped) - press Use an AI image after all on its row first."
        elif not sid and own:
            why[nm] = f"Another picture you dropped goes to shot {own[0]} - drop this one on shot {own[0]} itself to use it instead."
        elif not sid and gap:
            what = "takes no AI picture now" if gap.get("state") == "off" else "keeps its real footage (skipped)"
            why[nm] = (f"Name it with its prompt number (01_, 02_ ...) or drop it on its own shot - shot {gap['id']} {what}, so the "
                       "order is not clear.")
    return plan, why


def apply(slug):
    """the pictures into sources.json / plan.json (studio.slice runs it before every render): idempotent -> shots that use one"""
    with _LOCK:
        if not os.path.isfile(_state_path(slug)):
            return 0
        return _apply(slug, load_state(slug))


def _apply(slug, st):
    from studio import teamflag as _tf                                  # Team mode: never on a video sent to the other PC
    _tf.guard(slug, "add AI images", os.path.join(PROJ, slug))
    d = os.path.join(PROJ, slug)
    sp, pp = os.path.join(d, "sources.json"), os.path.join(d, "plan.json")
    reg, plan = _j(sp), _j(pp)
    if not isinstance(reg, dict) or not isinstance(plan, dict):
        _credits(slug, st)
        return 0                                       # no footage yet: the fetch fills every shot, the picture goes in later
    by = {str(s.get("id")): s for s in plan.get("shots") or []}
    have = {k: v for k, v in st["files"].items() if k in by and os.path.isfile(os.path.join(d, *v["file"].split("/")))}
    # (bug mwmdsbce review) the never-rules again before a picture goes in: the graphics pass, the counter mapping or a review card
    # may have put a device on a picked shot since the pick (a post, a person card, a document) - that shot keeps / gets back its
    # real footage as a cleared one, its picture stays for when the shot is footage again, status says why (frame_no, as judge)
    base = base_footage(style_of(plan, _j(os.path.join(d, "job.json"), {}) or {})) \
        if any(by[k].get("template") for k in have) else set()
    st["held"] = {k: no for k in have for no in (frame_no(by[k], base),) if no}
    have = {k: v for k, v in have.items() if k not in st["held"]}
    ch_reg = ch_plan = False
    for sid, info in have.items():
        e = _entry(sid, info)
        if reg.get(sid) != e:
            if not (reg.get(sid) or {}).get("ai"):
                st["real"][sid] = reg.get(sid)     # the real footage, to put back
            reg[sid] = e
            ch_reg = True
    for sid in [k for k, v in reg.items() if (v or {}).get("ai") and k not in have]:   # cleared / skipped: the real footage back
        real = st["real"].pop(sid, None)
        if real:
            reg[sid] = real
        else:
            reg.pop(sid, None)                       # no footage was there: the shot is fetched (or a name card) as usual
        ch_reg = True
    for s in plan.get("shots") or []:
        sid = str(s.get("id"))
        if sid in have and s.get("kind") != "image":
            st["kind_was"][sid] = s.get("kind")
            s["kind"] = "image"
            ch_plan = True
        elif sid not in have and sid in st["kind_was"]:
            was = st["kind_was"].pop(sid)
            if was and s.get("kind") == "image":       # (the kind the picture gave it - never over one the plan got since: a
                s["kind"] = was                        #  re-plan's card stays a card)
                ch_plan = True
    if ch_reg:
        _write_json(sp, reg, indent=None)
    if ch_plan:
        _write_json(pp, plan)
    save_state(slug, st)
    _credits(slug, st)
    return len(have)


def credit_lines(slug, st=None):
    st = st or load_state(slug)
    d = os.path.join(PROJ, slug)
    return [f"- Shot {sid}: {credit(v.get('model'), v.get('via'))}" for sid, v in sorted(st["files"].items(), key=lambda x: int(x[0]) if x[0].isdigit() else 0)
            if os.path.isfile(os.path.join(d, *v["file"].split("/"))) and sid not in (st.get("held") or {})]   # (held: not in the video)


def _credits(slug, st):
    """the AI pictures' lines in CREDITS.md (a marked block of its own: the rest of the file is never touched)"""
    p = os.path.join(PROJ, slug, "CREDITS.md")
    lines = credit_lines(slug, st)
    try:
        old = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    except OSError:
        return
    block = (f"{CREDIT_START}\n## AI images (beta)\n" + "\n".join(lines) + f"\n{CREDIT_END}\n") if lines else ""
    if CREDIT_START in old and CREDIT_END in old:
        a, b = old.index(CREDIT_START), old.index(CREDIT_END) + len(CREDIT_END)
        new = old[:a] + block.rstrip("\n") + old[b:] if block else (old[:a].rstrip("\n") + "\n" + old[b:].lstrip("\n")).strip("\n") + "\n"
    elif block:
        new = (old.rstrip("\n") + "\n\n" if old.strip() else "") + block
    else:
        return
    if new != old:
        _write_text(p, new)


# ------------------------------------------------------------------ what the page / the console show
def status(slug):
    d = pdir(slug)
    st = load_state(slug)
    job = _j(os.path.join(d, "job.json"), {}) or {}
    lv = level_of((job.get("options") or {}).get("ai_broll")) or level_of(st.get("level"))
    plan = _j(os.path.join(d, "plan.json"))
    has_plan = isinstance(plan, dict)
    have = {p["id"]: f for p in st["picked"] for f in (_pic(d, st["files"].get(p["id"])),) if f}
    # (2026-11-23 review) a shot with no picture that takes no AI picture now - the plan changed it since the pick, or Remove the
    # picture on a held one - is no open "waiting" row: state "off" with its reason (no prompt, drop zone or Skip on the page); it is
    # a waiting / skipped row again once the shot may take one. Its picture's own hold stays _apply's (st["held"]). A skipped shot
    # stays "skipped" (the member's choice, its Use an AI image after all) - never off's "its prompt comes back"
    off = frames_now(slug, [p["id"] for p in st["picked"] if p["id"] not in have], plan if has_plan else {}, job, fresh=False)
    rows = []
    for p in st["picked"]:
        f = have.get(p["id"])
        why = st["held"].get(p["id"]) if f else off.get(p["id"])    # held: why it takes no AI picture now (with its file: kept)
        rows.append({**p, "state": ("waiting" if why else "picture") if f else "skipped" if p["id"] in st["skipped"] else "off" if why
                     else "waiting", "file": f, "model": (st["files"].get(p["id"]) or {}).get("model") or "", "held": why or "",
                     "mtime": int(os.path.getmtime(os.path.join(d, *f.split("/")))) if f else 0})
    # (2026-11-23 review) a held row keeps its state "waiting" (the page branches on r.held + r.file) but is counted apart: "waiting" =
    # no picture yet, "kept" = a picture kept but NOT in the video
    return {"slug": slug, "level": lv, "plan": has_plan, "shots": st.get("shots") or 0, "picked": rows, "arena": ARENA,
            "done": sum(r["state"] == "picture" for r in rows), "waiting": sum(r["state"] == "waiting" and not r["file"] for r in rows),
            "kept": sum(r["state"] == "waiting" and bool(r["file"]) for r in rows),
            "skipped": sum(r["state"] == "skipped" for r in rows), "off": sum(r["state"] == "off" for r in rows),
            "held": {k: v for k, v in st["held"].items() if _pic(d, st["files"].get(k))}, "credits": credit_lines(slug, st)}


def status_block(job):
    """app.status show: what Claude does for a request with AI images on (nothing for one without)"""
    lv = level_of((job.get("options") or {}).get("ai_broll"))
    if not lv:
        return ""
    slug = job.get("slug") or ""
    try:
        s = status(slug)
    except AiError:
        s = {"picked": [], "done": 0, "waiting": 0}
    off, kept = s.get("off") or 0, s.get("kept") or 0
    other = len(s.get("held") or {}) - kept                # a held picture of a shot a later pick dropped (not a row)
    now = (f"{len(s['picked'])} shots picked: {s['done']} with a picture, {s['waiting']} waiting"
           + (f", {kept} with a picture kept but NOT in the video" if kept else "")
           + (f", {off} taking no AI picture now (none added)" if off else "") if s["picked"] else "no shots picked yet") \
        + (f" - {other} other pictures kept but NOT in the video (their shots are not picked now)" if other > 0 else "") \
        + (f" (the plan changed those shots since the pick: python -m studio.aibroll status {slug} says why)"
           if off or kept or other > 0 else "")
    return "\n".join([
        f"AI IMAGES IN B-ROLL (beta): ON ({lv}: ~{int(LEVELS[lv] * 100)} % of the shots) - {now}",
        f"- after the plan: python -m studio.aibroll pick {slug}   (you may mark shots \"ai\": true / false in plan.json first; never a",
        "  real person, brand or real-evidence line) -> give the member the prompts (projects/<slug>/ai_broll/prompts.txt), the link",
        "  https://arena.ai and the steps: THEY log in, agree to its terms, switch to Image, paste each prompt and download the picture",
        "  (Claude never logs in to Arena, never accepts its terms, never types their account details). Privacy line once: Arena can",
        "  share prompts and pictures with the AI providers and make them public.",
        f"- their pictures: the page (My videos -> this request -> AI images) or python -m studio.aibroll add {slug} <shot id> <file>",
        "- never wait for them: fetch / review / render as usual - a shot without a picture keeps its real footage (studio.slice",
        "  puts the pictures in before every render). Mention the AI images + YouTube's altered / synthetic content label at delivery."])


# ------------------------------------------------------------------ console
def _arg(a, flag, default=None):
    if flag in a:
        i = a.index(flag)
        if i + 1 < len(a):
            v = a[i + 1]
            del a[i:i + 2]
            return v
        del a[i]
    return default


def _print_status(slug):
    s = status(slug)
    print(f"AI images (beta) for {slug}: level {s['level'] or 'off'} - {len(s['picked'])} shots picked, {s['done']} with a picture, "
          f"{s['waiting']} waiting, {s['skipped']} skipped"
          + (f", {s['kept']} with a picture kept but NOT in the video (held)" if s.get("kept") else "")
          + (f", {s['off']} taking no AI picture now (off)" if s.get("off") else ""))
    for r in s["picked"]:
        held = bool(r.get("file") and r.get("held"))   # (2026-11-23 review: its state stays "waiting" for the page - "held" here)
        label = "held" if held else r["state"]
        print(f"  {r['n']:02d}  shot {r['id']:>4}  {_clock(r.get('start'))}  {label:8s}  {', '.join(r.get('why') or []) or '-'}  "
              f"| {r['line'][:90]}")
        if r.get("held"):
            print(f"      {label} - shot {r['id']}: {r['held']} - no AI picture there, it keeps its real footage"
                  + (" (its picture is kept for when that changes)" if held else ""))
    for sid, why in s["held"].items():
        if sid not in {r["id"] for r in s["picked"]}:
            print(f"  shot {sid}: its picture is not in the video - {why} - it keeps its real footage")
    if s["credits"]:
        print("CREDITS:\n" + "\n".join(s["credits"]))


def main(argv):
    a = list(argv)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = a.pop(0)
    try:
        if cmd == "pick":
            level = _arg(a, "--level")
            if not a:
                raise AiError("pick needs a project slug.")
            st = pick(a[0], level)
            if not st["picked"]:
                print(f"No shot of {a[0]} suits an AI image (every line names a real person, brand, place or event, or is a card). "
                      "Nothing to make: the video keeps its real footage.")
                return 0
            _print_status(a[0])
            print(f"\nPROMPTS: {os.path.relpath(os.path.join(folder(a[0]), 'prompts.txt'), ROOT)}")
            print(f"ARENA: {ARENA}  (the member logs in and agrees to its terms there - never Claude)")
            print("PRIVACY: Arena can share prompts and pictures with the AI providers and make them public: only scene words go in.")
            print(f"THEN: python -m studio.aibroll add {a[0]} <shot id> \"<the downloaded picture>\"  (or the page's AI images panel)")
        elif cmd == "prompts":
            if not a:
                raise AiError("prompts needs a project slug.")
            st = prompts(a[0])
            print(open(os.path.join(folder(a[0]), "prompts.txt"), encoding="utf-8").read())
        elif cmd == "add":
            model, via = _arg(a, "--model"), _arg(a, "--via")
            if len(a) < 3:
                raise AiError("add needs <slug> <shot id> <picture file>.")
            if not os.path.isfile(a[2]):
                raise AiError(f"No file {a[2]}.")
            r = add(a[0], a[1], a[2], model, via=via)
            print(f"shot {r['id']} (prompt {r['n']:02d}): {r['file']}  ({r['kb']} KB, 1920x1080"
                  + (f", {r['fit']} - {round((r['cut'] or 0) * 100)} % of the {r['axis']} did not fit" if r["fit"] in ("trim", "blur") else "")
                  + ")")
            _print_status(a[0])
        elif cmd == "status":
            if not a:
                raise AiError("status needs a project slug.")
            _print_status(a[0])
        elif cmd in ("clear", "skip"):
            skip = cmd == "skip" or "--skip" in a
            a = [x for x in a if x != "--skip"]
            if len(a) < 2:
                raise AiError(f"{cmd} needs <slug> <shot id>.")
            had = clear(a[0], a[1], skip)
            print(f"shot {a[1]}: " + ("picture removed, " if had else "") + ("skipped - it keeps its real footage" if skip
                                                                              else "it keeps its real footage"))
        elif cmd == "unskip":
            if len(a) < 2:
                raise AiError("unskip needs <slug> <shot id>.")
            unskip(a[0], a[1])
            print(f"shot {a[1]}: waiting for a picture again")
        else:
            print(__doc__)
            return 2
    except AiError as e:
        print(f"ERROR: {e}")
        return 1
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
