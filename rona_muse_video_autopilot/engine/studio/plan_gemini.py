# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Editor-brain step for the web app: transcript -> projects/<slug>/plan.json using Gemini.

(In a Claude Code session the plan is made by Claude planner agents - studio/plan_agents.py - with the same prompt and the
same checks: prepare() = everything before the planning, finish() = the validate / repair + plan.json; this is the fallback.)
Shots are b-roll only (no full-screen text cards); on-screen text is a small animated overlay timed to speech.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import contextlib, json, os, re, sys, threading, time
from studio import tlsenv; tlsenv.ensure(every=0)   # (bug mxcc6o42: google.genai -> aiohttp makes TLS contexts as it is
#                                                     imported - a key-log path this process can no longer open is set aside first)
import truststore; truststore.inject_into_ssl()
from google.genai import types
from studio import gemkeys as GK                 # every Gemini key of .env (GEMINI_API_KEY, _2 ... _9): one pool (bug mwdh701b)

MODELS = GK.MODELS                               # the one model list (studio/gemkeys.py: only 3.x - e98d3ed)
CHUNK = 55  # sentences per Gemini call

# the subject parts of the prompt: only when a subject was found (_base_prompt) - "the topic" used to be planned for real
_LOCK = """SUBJECT LOCK: the video's main subject is "{subject}". Everything on screen must visibly relate to it.
- At least 60% of ALL queries must contain the subject name itself (e.g. "{subject} <what it is>", "{subject} <model or number>").
- Keep one safe generic query per shot as the last fallback (query 3).
- Prefer photos of the exact subject (models, places, people, products) over generic stock.

"""
# a TOPIC explainer (the voice-over rarely says its subject: test 7, "perovskite" in 13 of 223 sentences) tells its story through
# other real things - the old machine, its inventors, the companies, the places. The lock above made 130 of 136 searches start with
# "Perovskite solar" ("Perovskite solar Tokyo street", "Perovskite solar Sharp Corporation"): part 1 and 2 were 19 misses of 20.
_TOPIC_LOCK = """TOPIC: the video is about "{subject}", but most lines tell its story through OTHER real things (an older machine,
inventors, companies, places, events, numbers). Each line's queries name what THAT line names: "Sharp solar factory", "Bell Labs
solar cell 1954", "Chinese solar panel factory line" - never "{subject}" glued onto a line that does not talk about it. Put
"{subject}" in the queries of every line that is about it - also the lines that only say "it", "the port", "the company", "the
film" for it (test 8: "Building it was not simple... long breakwaters" searched "port construction site" and found other
ports; "{subject} breakwater construction" was the search). Keep one safe generic query per shot as the last fallback (query 3).

"""
TOPIC_SHARE = 0.15            # the subject's word in fewer sentences than this = a topic explainer (Mercury Marine: 26 %)
_EX = '"{subject} 62", '
_SUBJ = "The video's main subject: {subject}\n"
_LEN = "Aim for 4-8 seconds per shot"
_MIX = "about 55% video, 35% image, 10% screenshot; never two non-video shots in a row"
# 2026-11-16 (bug mwf3kh6m): a non-English transcript's must_show comes out in its language (it is the shot's title card) while
# the footage checks read English (SigLIP, the title rules) - a French video ended with 157 cards of 306 shots. On a non-English
# transcript only, the planners write "must_show_en" next to it: one wording for Gemini's PROMPT and the planner agents' prompt
# (plan_agents). No braces: PROMPT goes through .format()
MS_EN_RULE = ('- "must_show_en": the same caption in English (this transcript is not in English: "must_show" stays in its language - '
              'it is the title card - and the footage is checked against "must_show_en").')
_MS_EX, _MS_EN_EX = '"must_show":"<what the viewer should see>",', '"must_show_en":"<the same in English>",'
_MS_END = "  when no footage is found).\n"
# the style-agnostic image-first plan flag (handoff item 8, the still-motion spec section 5: ref7's measured mix) - off unless a style's
# "plan" (or plan.json, set by Claude / the member) says "image_first": true; the style keeps its own templates and look
IMAGE_RUN = 5                                          # image-first: at most this many non-video shots in a row (90 % of ref7's runs)
_MIX_IMG = (f"IMAGE-FIRST: about half the shots are an image / screenshot, up to {IMAGE_RUN} in a row; the first and the last shot "
            "are video")
IMAGE_FIRST = (f"IMAGE-FIRST (this video): about half the shots are a still, 3-5 s each, up to {IMAGE_RUN} in a row. A still is a "
               "photo of the exact thing / person / place named, or a document / web page as a screenshot. A real clip appears only "
               "where motion is the point (a test, a crash, a factory line, a press conference, an interview, cockpit / aerial / "
               "weather footage, archive film), for 1.5-3 s. Text on a still = it holds still. The renderer picks each still's move "
               "(a slow push with a drift, a hold under text): never write one. A still may carry \"beat\": name | quote | reveal | "
               "detail | compare | place | document | calm (what its line does).\n")
BEAT_KEYS = ("name", "quote", "reveal", "detail", "compare", "place", "document", "calm")   # = studio/stillmotion.BEATS
# THE BALANCE (studio/brain.py, 2026-12-02 - behind RONA_BALANCE, OFF by default): the brain's clip count for this video replaces the
# mix line and "never two non-video shots in a row"; every shot says what its line needs ("clip_need") and finish's balance_pass
# decides the kinds from it in code (the planner ignores ratios: a plan came out 90 % video against the 55 % asked). No braces:
# PROMPT goes through .format()
_KIND_FMT = '"kind":"video|image|screenshot",'
_MIX_BAL = ("THE BALANCE below: about {share}% video ({clips} of about {shots} shots), the rest image / screenshot; stills may run "
            "up to {run} in a row")
BALANCE_BLOCK = (
    "THE BALANCE (this video on this PC: footage costs time, a photo or a motion graphic almost none): plan about {clips} of about "
    "{shots} shots as \"video\" ({share}%) - the rest \"image\" (a real photo of the EXACT thing the line names: a person, a company, "
    "a model, a place, a document; a line that names nothing: a photo of the concrete scene it says, never a generic picture) or "
    "\"screenshot\". Give EVERY shot \"clip_need\": what its line is - one of hook (a line of the "
    "first minute), action (something moving or being done: a test, a crash, a launch, a factory line, a process), "
    "event_footage_exists (a real event whose own footage exists: news, dashcam, official or archive film), named_no_footage (a "
    "named person / company / model / place with no film of its own: its photo), stat (a number, a chart, data), document (a law, "
    "a report, a headline, a letter, a web page), place (where something is: a map, an aerial view), list (three or more things "
    "in one sentence), explanation (how or why something works, a concrete scene), transition (a bridge line), section_start (a "
    "chapter's first line), cta (subscribe / comment / the video's end). The code keeps the clips for the action, real event "
    "footage and hook lines first and decides each shot's kind from clip_need - the exact thing the line names stays the house "
    "rule on every shot (a photo of THAT thing, never a generic picture).{led}\n")
_BAL_IMG = (" Most of this video is photos: clips only where motion is the point, up to {run} stills in a row; a "
            "stat, document, place, list or cta line is never a clip - its photo, a screenshot or the style's own graphic (a "
            "number stays an overlay on it). A still may carry \"beat\": name | quote | reveal | detail | compare | place | "
            "document | calm.")
_BAL_CLIP = " A clip-led video: a number stays a stat overlay on its clip."
NEED_ALIAS = {"hook window": "hook", "process": "action", "event": "event_footage_exists", "event footage": "event_footage_exists",
              "named": "named_no_footage", "name": "named_no_footage", "section": "section_start", "chapter": "section_start",
              "number": "stat", "data": "stat", "chart": "stat", "map": "place", "call to action": "cta", "outro": "cta",
              "bridge": "transition", "scene": "explanation"}
BURN_KEYS = ("film", "leak", "glitch")                 # a shot's own "burn" (hf_build.burn_for): true or one of these
# footage round 3, gap 32 (the C2 shark case: "megalodon" searches found only namesakes, games and today's sharks - the line went
# miss -> empty redo shot -> card): a line about an extinct animal is planned as what exists of it. One wording for Gemini's PROMPT
# and the planner agents' house rules (plan_agents.HOUSE); finish's plan_nofilm marks such lines whatever the planner wrote. A
# deep-time line about a place still there searches that place as it is today: the code keeps its searches and kind, and a rule
# sending it to drawings made the planners drop "Grand Canyon Colorado River aerial" for "Grand Canyon formation illustration".
# (No braces: PROMPT goes through .format())
NOFILM_RULE = ("""A line about an extinct animal (megalodon, dinosaurs, trilobites): its fossils, a museum reconstruction or a drawing
  ("megalodon tooth fossil", "megalodon jaw reconstruction museum"; an "image" shot when the shots around it are videos) -
  never a search for the living animal (it finds namesakes, games and other species). A deep-time line ("20 million years ago")
  about a place or thing still there (a canyon, a plateau, cliffs, a coast, a rock) searches it as it is today (filmed now); one
  about what nothing shows today (Snowball Earth) asks for its animation or reconstruction.""")

PROMPT = """You are the editor of a faceless YouTube documentary. You get a timed voice-over transcript
(sentences with start times in seconds). Cut it into B-ROLL SHOTS and add small animated text overlays.

Return ONLY JSON: {{"shots":[{{"start":<number>,"kind":"video|image|screenshot","must_show":"<what the viewer should see>",
"queries":["q1","q2","q3"],"url":"<only for screenshot>","overlays":[<overlay>,...]}}]}}

""" + _LOCK + """SHOT KINDS (mix them; about 55% video, 35% image, 10% screenshot; never two non-video shots in a row)
- "video": B-roll footage (default).
- "image": a real PHOTO (Wikimedia Commons / Flickr via Openverse) of a specific named thing the narrator talks about: a model,
  company HQ/factory, landmark, place, historic object, product. queries = the exact proper names, 2-4 words
  (""" + _EX + """"Yanmar headquarters", "Gothenburg harbour"), most specific first, a broader name last.
  Shown full-screen with zoom or as an animated card. Use it whenever a real photo of that exact subject plausibly exists.
- "screenshot": a website shown as an animated card, for data or sources the narrator cites. "url" MUST be a stable English
  Wikipedia article about a company, person, place or technology that was just named: https://en.wikipedia.org/wiki/<Exact_Title>.
  Never invent other URLs. Also give 2 fallback "queries" for a photo.

SHOT RULES
- Every shot "start" MUST be one of the sentence start times given. Shots cover the whole part, in order.
- """ + _LEN + """ (the renderer adds jump-cut zooms inside each shot). Never start two shots on the same sentence.
- "queries": 3 YouTube search queries, English, 3-5 words each, for royalty-free / Creative Commons B-ROLL
  (add words like footage, drone, b-roll, stock). Concrete things you can film: places, machines, boats, people
  working, cities, charts on screens. Avoid: logos, talking heads, interviews, tutorials, reviews, news anchors,
  abstract ideas. Go from most specific to most generic; query 3 must be a SAFE generic visual that surely exists.
- A line that names nothing you can film ("not much changed", "eight colossal structures now rise from the red dirt", "the
  oceans changed chemically") searches the place, site or thing it is about (the town, the construction site, that era's sea
  floor) - never its abstract words: "colossal structures rise red dirt" finds megastructure essays and cartoon recaps.
- """ + NOFILM_RULE + """
- "must_show": one short phrase describing the ideal image (at most 55 characters: it is also the shot's on-screen title card
  when no footage is found).

OVERLAY RULES (text drawn over the footage; use sparingly: about 1 of every 2 shots, none if nothing worth saying)
- {{"type":"lower_third","at":<sec from shot start>,"kicker":"<2-3 words>","text":"<=6 words","dur":3.5}}  names/places/short claims - a person's name or role only
  on a shot whose picture IS that person, a place only over that place (never over a stand-in picture)
- {{"type":"stat","at":..,"value":<the number as said>,"unit":"%|yrs|+|K|M|","label":"<=4 words","dur":3.2}}  ONLY when the narrator says that number, exactly ("eight point eight million" = 8.8 with "M" or 8800000, never 8)
- {{"type":"tag","at":..,"text":"<=4 words","x":150,"y":140,"dur":2.8}}  keyword pills
- {{"type":"list","at":..,"kicker":"<2-3 words>","items":[{{"text":"<=4 words"}},..3-4 items],"dur":4.5}}  when the narrator enumerates
- Text must restate what the narrator says. NEVER invent facts, names or numbers. Keep it short. Match language of the transcript.
- "at" is seconds after the shot start (0.5-6). Overlays inside one shot must not overlap in time.

""" + _SUBJ + """This is part {k} of {n} of the video. Transcript sentences (start | text):
{lines}
"""


# movie / comic / anime / game explainers (studio.commentary): the rules above ask for Creative Commons b-roll and a "safe generic"
# query - for these videos that gave storms for Thor and dark armour for Doctor Doom. This block overrides them.
COMMENTARY = """
COMMENTARY VIDEO (this overrides the B-ROLL / generic-query rules above): this is commentary on a film / comic / anime / game.
Its footage IS that work - its trailers, clips, scenes and featurettes (official channels first, a clean upload of its scenes
from any channel too), the comic's panels, covers and pages, the game's trailers and gameplay. Never generic stock, never "free
footage that fits the mood", never a look-alike.
- EVERY query names the exact work AND the character / event of the line, 3-7 words, most specific first, e.g.
  "Doctor Doom Fantastic Four First Steps trailer", "Fantastic Four 1961 comic Doctor Doom panel", "Avengers Doomsday official teaser".
  video: add official trailer / teaser / clip / scene / featurette / gameplay. image: add comic panel / cover / still / screenshot /
  poster. Query 3 = the work's own official trailer (e.g. "<film> official trailer") - never a generic visual.
- Never "b-roll", "stock", "drone", "footage no copyright", "free", "royalty-free"; never fan-made, concept, AI or reaction videos.
- "image" shots (about 40%): comic panels, covers, stills and screenshots of the exact issue / character the line names.
- A style that asks for real-world news clips / articles as proof (Game Hype): those shots keep a news word in every query
  ("Take-Two GTA 6 delay news report") - they are searched as news footage, not as the work.
- Keep every template the STYLE block above asks for (its panel / film cards, rankings, captions ...): this block changes only the
  queries and the footage; a template's "<panel>" / clip is filled from the shot's own fetched panel or clip.
"""


# an archive video (every year the voice-over says is before 1950, studio.subjectpool.era): there is no Creative Commons film of a
# 1919 flood - "Great Molasses winter weather footage" / "vintage courtroom judge stock" found modern stock on 16 of 16 shots (test
# 4, 2026-11-01). fetch puts the subject's own Wikimedia photos first; this block makes the rest search period material.
ARCHIVE = """
ARCHIVE VIDEO (this overrides the B-ROLL stock words above): every year in this script is before 1950 - no modern footage of it
exists. A modern clip (cars, phones, colour HD stock) on a line about {era} is a miss.
- About half the shots "image": the real photos, newspapers, maps and documents of the event (queries = its exact name + the thing:
  "<event> wreckage photo", "<event> newspaper 1919", "<place> 1910s photograph").
- Video queries ask for PERIOD film: "archival footage", "newsreel", "1910s film", "vintage film", "historical footage" - e.g.
  "1910s Boston street archival footage", "1920s courtroom newsreel". Never "4k", "drone", "stock footage", "b-roll".
- Query 3 = a safe PERIOD visual of the same decade ("1910s city street archival film"), never a modern one.
"""


def _client():
    """the Gemini key pool as a genai.Client (studio.gemkeys): each model asked on the first key that does not rest on it - a key
    whose day is used up / that Google refuses rests and the SAME request goes to the next key at once (bug mwdh701b, 2026-11-12:
    a member's long videos ran past one free key's daily quota and Claude had to plan them). A timeout on every call: test 7
    (2026-11-02) hung 12 min on ONE call that never answered - no error, so no retry; it fails after 3 min and _ask moves on to
    the next model (a 55-sentence part answers in ~20-60 s)"""
    from dotenv import load_dotenv
    load_dotenv(".env")                          # (the other settings; the pool reads the keys from the tool's .env itself)
    return GK.client(tag="[plan]", timeout_ms=180_000)


def _parse(txt):
    """Tolerant JSON: strip fences, take the first JSON value even if extra text follows."""
    txt = re.sub(r"^```(?:json)?|```$", "", (txt or "").strip(), flags=re.M).strip()
    start = min([i for i in (txt.find("{"), txt.find("[")) if i >= 0] or [0])
    obj, _ = json.JSONDecoder().raw_decode(txt[start:])
    return obj["shots"] if isinstance(obj, dict) else obj


_GONE = set()                                  # models Google offers to none of the saved keys (404): left out for the run
_LAST = threading.local()                      # .model / .key = the model and the key slot that answered this thread's last _ask


def _live(pool):
    """the models a key may ask now (the pool: no key resting on them); a client that is not the pool - every model"""
    left = [m for m in MODELS if m not in _GONE]
    return [m for m in left if GK.usable(m)] if pool else (left or list(MODELS))


def _none_left(log, attempt, attempts, what="[plan]", big=False):
    """no key may ask any model now -> (seconds to wait, None) when only a minute rest stands in the way and ends within 90 s
    (counted as a try; not at the last try), else (None, the exception to raise at once) - never 14 tries of sleeps for a refused
    key or a used-up day. (0.0, None) = a key may ask after all: its rest ended between the caller's look at the live models and
    this one, so the caller looks again at once (read as 'nothing can be asked' it failed a part whose key was free again, and a
    kept part's second ask gave up without one request - review of the fix, 2026-12-07).
    big = the same for the big models alone (_ask's big: a kept part asked again never goes to a small model)"""
    ms = [m for m in MODELS if not (big and _weak(m))]
    left = [m for m in ms if m not in _GONE]
    err = GK.none_left(left or ms)
    if left and err.kind == "none" and err.until is not None:
        return 0.0, None
    if err.soon and attempt < attempts - 1:
        # (+0.05 s: where the clock moves in steps - Windows: 15.6 ms - a wait that ends on the rest's own second woke before the
        # rest was over by that clock, and the part spent a second wait and one more of its tries)
        wait = max(1.0, min(GK.SOON_S, err.until - time.time() + 0.05))
        who = "the big Gemini models are" if big else "every Gemini key is"
        log(f"{what} {who} busy for a moment (Google asked to wait) - asking again in {wait:.0f} s")
        return wait, None
    return None, err


def _weak(model):
    """a small model (WEAK_MODELS, by its name): the plan check files a part it wrote as weak"""
    return bool(model) and any(w in str(model) for w in WEAK_MODELS)


def _order(live, first=0):
    """one round of the live models in the order a part asks them: the BIG models first, starting on the part's own one (parts
    asked at the same time are spread over the big models: one busy model then holds up a part or two, not all of them), a small
    model (WEAK_MODELS) only after them. Bug mx8uenrk (2026-12-04): the start rotated over ALL the models, so part 3 of every plan
    started on gemini-3.1-flash-lite, its answer was kept, and the plan check called every video of 3 parts or more weak - with
    every key healthy"""
    big = [m for m in live if not _weak(m)]
    f = first % len(big) if big else 0
    return big[f:] + big[:f] + [m for m in live if _weak(m)]


def _big_live(client=None, soon=False):
    """a big model can be asked right now (the pool: a key that does not rest on it; no key saved = no). soon = or once a minute
    rest is over, within 90 s (Google's 'retry in N s' - several videos planned at once, the key on a second PC): a second ask
    waits for it (_ask's big), so a few seconds of rest never switch the repair off. It never raises: it only decides a second
    ask and one line of advice"""
    try:
        c = client if client is not None else _client()
        pool = isinstance(c, GK.PoolClient)
        if any(not _weak(m) for m in _live(pool)):
            return True
        big = [m for m in MODELS if not _weak(m) and m not in _GONE]
        if not (pool and big):
            return False
        e = GK.none_left(big)                          # (kind "none" = a key may ask one now: its rest ended between the two looks)
        return bool((e.kind == "none" and e.until is not None) or (soon and e.soon))
    except Exception:                                  # noqa: BLE001
        return False


def _footage_begun(root):
    """work that hangs on the plan's shot numbers has started - the footage step (its progress, a fetch's heartbeat or a saved
    source) or the AI images (ai_broll/state.json: the picked shots and the member's pictures are filed by shot number, and a
    pick comes before the footage): the plan's kept parts then stay as they are - a part written again numbers the shots anew,
    so the clips already found and the pictures already made would land on other lines"""
    with contextlib.suppress(OSError, ValueError, TypeError, AttributeError):
        d = json.load(open(os.path.join(root, "progress.json"), encoding="utf-8"))
        if float(((d.get("steps") or {}).get("footage") or {}).get("pct") or 0) > 0:
            return True
    return any(os.path.exists(os.path.join(root, f)) for f in ("fetch_run.json", "sources.json", os.path.join("ai_broll", "state.json")))


def _ask(client, prompt, log, attempts=14, first=0, big=False):
    """Gemini is often 503 'busy' for minutes: rotate models and back off up to ~1 min between tries. first = the BIG model to
    start on (_order: parts asked at the same time are spread over the big models; a small model is asked only once every live big
    model was asked in the round). big = the big models only (a kept part asked again: a small model's answer would not replace
    it): a minute rest of theirs that ends within 90 s is waited for (not at the last try), any other reason why none can be asked
    is an error at once.
    The key pool (studio.gemkeys) moves a request to the next key by itself; a model on which every key rests is skipped at once
    and costs no try (a try = a request Google worked on, a wait, or len(MODELS) + 1 refusals that came back at once: with the big
    models on a per-minute limit every round spent three of the 14 tries on such refusals), and when every key rests on every model
    it fails at once with the line that says until when (the caller's fallback: the Claude planner agents) - the 14 tries are for
    Gemini's own hiccups (503, timeouts)"""
    pool = isinstance(client, GK.PoolClient)
    if pool:
        # the pool's own lines - a key resting, the next one taking over - go to the log, each of them once in this ask (a refusal
        # costs no try, so a model on a per-minute limit is refused again each time its rest ends: the same line every time)
        said = set()
        client.log = lambda line: None if line in said else (said.add(line), log(line))[1]
    last = None
    asked = []                                     # the models asked in this round (a round = every live model once)
    for attempt in range(attempts):
        for _ in range(len(MODELS) + 1):           # (at most len(MODELS) + 1 requests that are refused at once in one try)
            live = _live(pool)                     # (looked up before every request: a big model whose rest just ended is
            if big:                                #  asked before a small one)
                live = [m for m in live if not _weak(m)]
            if not live:
                wait, err = _none_left(log, attempt, attempts, big=big)
                if err is not None:
                    raise RuntimeError("Gemini planning failed: " + ("no big model can be asked now" if big else err.line)) from err
                if not wait:                       # (a rest ended between the two looks: look again - no wait, no try spent)
                    continue
                time.sleep(wait)
                break
            order = _order(live, first)
            left = [m for m in order if m not in asked]
            if not left:                           # every live model was asked once: a new round, the big models first again
                asked, left = [], order
            model = left[0]
            asked.append(model)
            try:
                r = client.models.generate_content(
                    model=model, contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.6,
                                                       max_output_tokens=32000))
                out = _parse(r.text)
                _LAST.model, _LAST.key = model, (GK.last_key_n() if pool else None)
                return out
            except GK.ModelMissing as e:              # 404 on every key: not offered to their projects - out for the run; the
                _GONE.add(model)                      # round's next model at once
                last = e
                log(f"[plan] {model}: not offered to the Google project of any saved key - the other models only")
            except GK.Resting as e:                   # every key rests on this model now (used-up day, refused, busy): the
                last = e                              # round's next model at once
            except Exception as e:
                last = e
                if attempt + 1 >= attempts:           # the last try: no wait before the error (it waited up to 60 s for nothing)
                    log(f"[plan] {model} failed ({str(e)[:70]})")
                else:
                    wait = min(60, 5 + attempt * 5)
                    log(f"[plan] {model} failed ({str(e)[:70]}) - retry {attempt+1}/{attempts} in {wait}s")
                    time.sleep(wait)
                break
        else:
            # every request of this try was refused at once (several keys on a short per-minute limit: a model's rest ends while
            # the others refuse) - a wait before the next try, as after a request that failed: without it a part with 5 keys
            # sent 350 requests back to back (review of the fix, 2026-12-07). Not after the last try
            if attempt + 1 < attempts:
                wait = min(60, 5 + attempt * 5)
                log(f"[plan] Gemini refused every request of this try at once - retry {attempt+1}/{attempts} in {wait}s")
                time.sleep(wait)
    raise RuntimeError(f"Gemini planning failed: {last if last is not None else 'no model could be asked'}")


def sentences(words):
    out, cur, st = [], [], None
    for w in words:
        if st is None:
            st = w["s"]
        cur.append(w["w"])
        if w["w"].endswith((".", "?", "!")) or len(cur) >= 40:
            out.append({"s": st, "text": " ".join(cur)}); cur, st = [], None
    if cur:
        out.append({"s": st, "text": " ".join(cur)})
    return out


GENERIC = {"boats", "boat", "yachts", "yacht", "trawlers", "trawler", "ships", "ship", "cars", "car", "company",
           "brand", "review", "reviews", "video", "story", "history", "the", "topic"}


CARD_MAX = 58         # the renderer shows must_show[:60] as the shot's title card when no footage was found
_CARD_TAIL = {"a", "an", "the", "of", "and", "or", "to", "in", "on", "with", "for", "at", "by", "from", "its", "their", "his", "her"}


def card_text(text, n=CARD_MAX):
    """must_show as a whole-word title a card can show: hf_build cuts at 60 characters, so a long caption ended mid-word on screen
    ("An American aircraft carrier sailing around the tip of Afric" in the 2026-10-31 test video)"""
    t = " ".join(str(text or "").split())
    if len(t) <= n:
        return t
    words = t[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:-(").split()
    while len(words) > 1 and words[-1].lower().strip(",;:") in _CARD_TAIL:
        words.pop()
    return " ".join(words).rstrip(" ,;:-(") or t[:n]


def clean_subject(s, n=2):
    """a subject answer -> at most n (2) search words, generic words out ("" = none: never a made-up "the topic")"""
    s = re.sub(r"[^\w \-]", "", (s or "").strip().split("\n")[0]).strip()
    words = [w for w in s.split() if w.lower() not in GENERIC] or [w for w in s.split() if w.lower() not in ("the", "topic")]
    return " ".join(words[:n])


# the subject answer before its cut to 2 words - "Great White Shark" (detect_subject returns "Great White"): footage round 3, gap
# 14(e). Kept beside the plan as plan.json "subject_full" (finish) for fetch's subject films only (fetch._film_subject: with the
# voice-over naming it and the whole phrase in a film's title). plan "subject" stays the 2 words: its head noun alone would send
# every "shark" query all-licence - Rona's call. A module value, never a 4th parameter: selftests swap detect_subject for
# 3-argument lambdas
SUBJECT_FULL = {"s": ""}


def full_subject(subject, full):
    """the whole subject answer when it EXTENDS the plan's subject ("Great White" -> "Great White Shark"), else "" """
    full = " ".join(str(full or "").split())
    return full if subject and full.lower().startswith(subject.strip().lower() + " ") else ""


SUBJECT_Q = ("Read this voice-over transcript excerpt. Answer with ONLY the main subject of the video as 1-3 words "
             "(a brand, product, person or place, exactly as it should be searched for). No punctuation.\n\n")


def detect_subject(client, sents, log=print):
    """One short call: the single main subject (brand / product / person / place) of the video, 1-3 words. The key pool: only the
    models a key may ask now; no key may ask any -> GK.Resting raised (Gemini cannot plan this video now: never a silent ''
    subject that plans it without its subject)"""
    text = " ".join(s["text"] for s in sents)[:3500]
    q = SUBJECT_Q + text
    pool = isinstance(client, GK.PoolClient)
    if pool:
        client.log = log
    for attempt in range(6):
        live = _live(pool)
        if not live:
            wait, err = _none_left(log, attempt, 6)
            if err is not None:
                raise err
            if wait:
                time.sleep(wait)
                continue
            live = _live(pool)                         # (0 = a rest ended between the two looks: look again in this same try -
            if not live:                               #  the last try has no next one, and the video's subject came back ''
                continue                               #  with a key free to ask: review of the fix, round 3)
        model = live[attempt % len(live)]
        try:
            r = client.models.generate_content(model=model, contents=q)
            s = clean_subject(r.text)
            if s:
                SUBJECT_FULL["s"] = clean_subject(r.text, 3)   # (gap 14(e): the answer before the cut - prepare reads it)
                log(f"[plan] subject: {s}")
                return s
        except GK.ModelMissing:
            _GONE.add(model)
        except GK.Resting:
            continue
        except Exception as e:
            log(f"[plan] subject call failed ({str(e)[:60]})")
            time.sleep(4 + attempt * 4)
    return ""


def _style_tpl(st, name):
    """a template the style's own planner notes name (whole word) that studio.motion really has (ctx, t0, dur, ...): a shared
    style like Signal registers its functions on studio.motion and lists them in its README (its TEMPLATES list stays empty -
    user_styles.template_names() never knew them and every Signal template was dropped); a built-in style's own devices
    (Flight Test / Naval Power ft_*, Game Hype gh_*, Comic Lore cl_pair / cl_rank, Movie split_pair) were dropped the same way"""
    notes = (st or {}).get("planner") or ""
    if name == END_SCREEN and own_no_end(st):          # never the end screen in a style whose own rule ends the video without an
        return False                                   # end card (own_no_end: Glass Briefing, Teal Dossier), named or not
    if (name in BUILTIN_TPL or not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", name)
            or not (re.search(r"\b" + re.escape(name) + r"\b", notes) or (notes.strip() and name in _house_names()))):
        return False                                    # (a house device - the GTA UI end screen - is offered to every style with
    #                                                    notes by style_notes: 2026-11-22, the owner's yes; none while its switch is
    #                                                    off: house_devices() is [] then, read at every call)
    try:
        import inspect
        from studio import motion as M
        fn = getattr(M, name, None)                     # a real template (ctx, t0, dur, ...), never a helper the notes
        return callable(fn) and list(inspect.signature(fn).parameters)[:3] == ["ctx", "t0", "dur"]   # mention (page, intro)
    except Exception:
        return False


BUILTIN_TPL = ("item_card", "teaser_strip", "chapter_word", "gold_counter", "stat_type", "serif_title", "orb_labels", "quote_type", "polaroid", "film_card",
                                                                                 "country_map", "glass_stat", "chapter_line", "corner_tag", "serif_kicker", "pill_label",
                                                                                 "multiplier_bars", "photo_pair", "specimen_plaque", "big_percent", "callout_label", "map_circle",
                                                                                 "year_scrub", "article_card", "dossier_chapter", "red_number", "paper_strip",
                                                                                 "exhibit_tags", "file_label", "board_card", "board_pair",
                                                                                 "price_type", "type_title", "red_label", "question_pill", "spec_tag", "split_compare",
                                                                                 "grid_board", "cutout_title", "gauge_share", "compare_bars", "part_callouts", "arc_map",
                                                                                 "type_statement", "cl_panel", "cl_full", "cl_tilt", "cl_tear",
                                                                                 "cl_title")   # built-in templates: their params are whitelisted / fixed in finish()

_AUTO_P = {"ctx", "K", "t", "t0", "dur", "bg", "img", "src"}   # filled by the renderer (hf_build): never asked of the planner
_POINT = {"ft_polaroids": ("items", "imgs")}   # a device that is nothing without one of these as a non-empty list (its pictures)
_FOOT = ("bg", "img", "src")                   # what hf_build fills from the shot's own footage (never on a shot that found nothing)
_PICS = {"img_a", "img_b", "center", "nodes", "imgs", "srcs", "photos", "images", "pics", "media"}   # pictures / clips hf_build
#                                                never fills from the shot (Signal's compare_panels, node_graph, split_grid ...)


def _own_params(tpl):
    """a built-in style's own device (ft_bignum ...): only the parameters its function takes, never one the renderer fills
    (t0 / dur / bg / img / src) or an unfilled "<placeholder>" (hf_build drops unknown keys too - this keeps plan.json clean)"""
    import inspect
    from studio import motion as M
    ps = inspect.signature(getattr(M, tpl["type"])).parameters
    return {"type": tpl["type"], **{k: v for k, v in tpl.items() if k in ps and k not in _AUTO_P
                                    and not (isinstance(v, str) and re.fullmatch(r"<[^<>]*>", v.strip()))}}


_FILEK = ("img", "img_a", "img_b", "left", "right", "bg", "map_img", "center", "src", "a", "b", "into")   # hf_build resolves these
_FILE = re.compile(r"\.(jpe?g|png|webp|mp4|mov|webm)$", re.I)                                           # ...when they look like a file
_PLACE = re.compile(r"<[^<>]*>")


def _vals(v):
    """every value inside a parameter (lists / tuples / dicts walked)"""
    if isinstance(v, dict):
        for x in v.values():
            yield from _vals(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _vals(x)
    else:
        yield v


def _num(v):
    """'6,000' / ' 45000 ' / '1.5' -> the number, anything else None"""
    try:
        f = float(str(v).replace(",", "").strip())
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


def _aw(v):
    """an overlay's / list item's at_word the way hf_build's word finder needs it (it lowercases it): a non-empty word, a number
    written as one - else None (one at_word written as a number failed the whole render)"""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return str(int(v)) if float(v).is_integer() else str(v)
    return v.strip() if isinstance(v, str) and v.strip() else None


_TIMING = ("at_word", "on_cut")   # when a template comes on screen (studio/tplsync.py reads them off the plan; hf_build never passes them
#                                   to a template that does not take them) - kept on every template by check_template (_timing)


def _timing(tpl):
    """a template's at_word / on_cut the way studio/tplsync.py reads them -> ({key: value}, the at_word left out or None): at_word a
    word (_aw: a number as one; a copied "<placeholder>" or a list is no word), on_cut true / false (also written as text).
    2026-11-15, bug mwdmfoyt: check_template kept them only on a member's own template - every built-in, device and shared template
    lost its at_word, so a template the planner pinned to its word came on screen on its shot's first frame, seconds early"""
    out, bad = {}, None
    if "at_word" in tpl:
        aw = _aw(tpl["at_word"])
        if aw is not None and not _PLACE.search(aw):
            out["at_word"] = aw
        else:
            bad = tpl["at_word"]
    oc = tpl.get("on_cut")
    if isinstance(oc, str) and oc.strip().lower() in ("true", "false"):
        oc = oc.strip().lower() == "true"
    if isinstance(oc, bool):
        out["on_cut"] = oc
    return out, bad


def _timing_off(typ, st, tm, note=None):
    """the planner's timing keys (tm = _timing's) a template does not keep -> [(key, why)]. 2026-11-15 review: the planners give
    every template an at_word now, and an at_word beats both of these at the render (tplsync: a shot's own at_word wins) - a
    template the style's own "lands" times (stylekeys: "cut" / a delay = the reference channel's measured timing: its at_word, and a
    delay's on_cut, would undo it; "word": a planner's on_cut would), and, when the style says nothing for it, one the tool ships
    whose name says it IS the shot (tplsync.ON_CUT: Top List's item card, the teaser strip, Game Hype's picture-in-picture, a GTA
    countdown entry - its at_word moved it mid-shot, the bare picture first). A template that takes an at_word itself (GTA's click:
    its own moment lands on it) keeps it. A member's own template whose name only looks like one keeps its at_word (2026-11-10:
    "<id>_deck_plan", "frank_rankings_..." - their plan's word was ignored); a hand edit's timing is never asked about (hand_ok).
    The style's BASE FOOTAGE template (studio/plan_agents.py _is_base: its own footage shot, a reaped <id>_shot, Footy Prime's
    fn_footage) loses a planner's at_word too when its "lands" says nothing for it: an at_word started the shot's frame / dissolve
    mid-shot, the bare clip first (2026-11-15 review)"""
    from studio import stylekeys as SK, tplsync as TS
    typ, out = str(typ or ""), []
    lands = ((st or {}).get("plan") or {}).get("lands")
    how = SK.lands_for(lands, typ, log=(lambda m: note("tparams", m)) if note else print) if lands is not None else SK.MISSING
    ships = own_word = False
    if "at_word" in tm:
        try:
            import inspect
            from studio import motion as M, gtakit as GK
            fn = getattr(M, typ, None)
            ships = callable(fn) and GK.shipped(fn)
            own_word = callable(fn) and any("at_word" in inspect.signature(f).parameters for f in GK._chain(fn) if callable(f))
        except Exception:                              # noqa: BLE001 - (no motion module: only the style's lands decide)
            ships = own_word = False
    if how == "word":
        if tm.get("on_cut") is True:
            out.append(("on_cut", "the style lands it on its word"))
    elif how == "cut" or isinstance(how, float):
        said = "on the cut" if how == "cut" else f"{how:g} s after the cut"
        if "at_word" in tm and not own_word:
            out.append(("at_word", f"the style lands it {said} - its measured timing"))
        if isinstance(how, float) and tm.get("on_cut") is True:
            out.append(("on_cut", f"the style lands it {said}"))
    elif "at_word" in tm and TS.ON_CUT.search(typ) and ships and not own_word:
        out.append(("at_word", f"{typ} IS the shot: it comes on with its cut"))
    elif "at_word" in tm and not own_word and _base_tpl(typ, st):
        out.append(("at_word", f"{typ} is the style's own footage shot: it comes on with its cut"))
    return out


def _base_tpl(typ, st):
    """the style's base footage template (studio/plan_agents.py _is_base - only a template that draws the shot's own footage)"""
    try:
        from studio import plan_agents as PA           # (plan_agents imports this module: here at call time)
        return bool(st) and PA._takes_footage(typ) and PA._is_base(typ, st)
    except Exception:                                  # noqa: BLE001 - (a broken style's notes: the rules above only)
        return False


def _stand_in(v, pic, depth=0):
    """(2026-11-25, bug mwux6b5c) v with each "media:<shot id>" inside its lists / dicts (5 levels) -> pic: the renderer gives a
    member template's deeper ones that shot's file (hf_build._template_pictures); a top-level value is never changed here"""
    if isinstance(v, str):
        return pic if depth > 0 and v.strip().startswith("media:") else v
    if depth >= 5:
        return v
    if isinstance(v, dict):
        return {k: _stand_in(x, pic, depth + 1) for k, x in v.items()}
    if isinstance(v, list):
        return [_stand_in(x, pic, depth + 1) for x in v]
    return v


def _dry(fn, theme, tp, footage=True, member=False):
    """None when the device builds the way hf_build calls it (a throwaway Ctx in a temp folder; a tiny picture where hf_build fills
    the shot's own footage), else why not. hf_build has no try around a template: one device that raises failed the whole render.
    footage=False: the way hf_build calls it on a shot that found nothing (a card: no img / src / bg filled, "items" -> []).
    member=True (2026-11-25, bug mwux6b5c - a member's own template at plan time): its deeper "media:<shot id>" the stand-in picture
    and ctx.media a stub (no copy, no ffmpeg); a SystemExit it raises is an answer like any error"""
    import inspect, io, shutil, tempfile
    from studio import motion as M
    ps = inspect.signature(fn).parameters
    d = tempfile.mkdtemp(prefix="rona_tpl_")
    try:
        pic = os.path.join(d, "shot.jpg")
        from PIL import Image
        Image.new("RGB", (192, 108), (40, 60, 80)).save(pic)
        x = dict(tp)
        if footage and "img" in ps and "img" not in x:     # the same fills as hf_build (the shot's own photo / clip)
            x["img"] = pic
        if footage and "src" in ps and not x.get("src"):
            x["src"] = pic
        if footage and "bg" in ps and (not x.get("bg") or not str(x["bg"]).startswith(("media:", "projects", "C:", "/"))):
            x["bg"] = pic
        if x.get("imgs") == "items":
            x["imgs"] = [pic] if footage else []
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for k in _FILEK:                                   # the same path resolution as hf_build (repo-relative paths)
            if isinstance(x.get(k), str) and _FILE.search(x[k]):
                x[k] = x[k] if os.path.isabs(x[k]) else os.path.join(here, x[k])
        if isinstance(x.get("imgs"), list):
            x["imgs"] = [v if not isinstance(v, str) or os.path.isabs(v) else os.path.join(here, v) for v in x["imgs"]]
        if isinstance(x.get("labels"), list):
            x["labels"] = [tuple(v) if isinstance(v, (list, tuple)) else v for v in x["labels"]]
        if member:
            x = {k: _stand_in(v, pic) for k, v in x.items()}
        need = [n for n, p in list(ps.items())[3:] if p.default is p.empty and n not in x and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
        if need:
            return f"no {', '.join(need)}"
        c_ = M.Ctx(os.path.join(d, "hf"), theme=theme)
        if member:
            c_.media = lambda src: "media/" + os.path.basename(str(src))   # (never a copy or an ffmpeg run at plan time)
        # (2026-11-26) the GTA UI end screen draws nothing at 4 s and said "make the last shot 5-20 s" in every correct plan's
        # log, twice (finish gives its shot 6-20 s: end_screen) - its own lines stay out here (this answer says why a build
        # fails); every other template's are as before (a flag badge skipped offline: tools/motion_flags_selftest.py reads it)
        with contextlib.redirect_stdout(io.StringIO()) if getattr(fn, "__name__", "") == END_SCREEN else contextlib.nullcontext():
            fn(c_, 1.0, 4.0, **x)
        return None
    except (Exception, SystemExit) as e:                   # noqa: BLE001 - whatever it raises here, it raises in the render
        return f"{type(e).__name__}: {str(e)[:80]}"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _device(tpl, st, channel=None):
    """a built-in style's own device (Naval Power ft_* ...) the way hf_build will call it -> (params, None) or (None, why it goes).
    Its own params only (_own_params); no "media:<shot id>" or "<placeholder>" anywhere (no planner knows the ids - a Movie
    split_pair of media: lists failed the whole render); "6,000" made a number where the function wants one; the request's channel
    on a card with a `channel` (not "FIELD NOTES"); and it must really build (_dry: a cl_pair of descriptions, an ft_map country
    the map does not know)"""
    import inspect
    from studio import motion as M
    fn = getattr(M, tpl["type"]); ps = inspect.signature(fn).parameters
    if getattr(fn, "hand_only", False):                          # (gta_reveal_cards / gta_reveal_recreate: shot ids, a render made first)
        return None, "a hand-plan template (what it shows is made by hand first) - never in an automatic plan"
    tp = _own_params(tpl)
    lost = [k for k in tpl if k != "type" and k not in tp]       # keys _own_params left out (not its parameter / the renderer's /
    pt = _POINT.get(tpl["type"])                                 # a placeholder): said, and a device left without its point goes
    if pt and not any(isinstance(tp.get(p), list) and tp[p] for p in pt):
        return None, (f"no pictures ({' / '.join(pt)} not a list of pictures" + (f"; {', '.join(lost)} left out" if lost else "")
                      + ") - it would draw only a blurred copy of the shot, or fail on a shot without footage")
    for k, v in tp.items():
        for x in (_vals(v) if k != "type" else ()):
            if isinstance(x, str) and (x.strip().startswith("media:") or _PLACE.search(x)):
                return None, f"its {k} holds {x.strip()[:40]!r} (a shot id or a placeholder no planner can fill)"
    for k, v in list(tp.items()):
        p = ps.get(k)
        d = p.default if p is not None and p.default is not p.empty else None
        if isinstance(d, (int, float)) and not isinstance(d, bool) and isinstance(v, str):
            if _num(v) is None:
                return None, f"its {k} {v!r} is not a number"
            tp[k] = _num(v)
    if "channel" in ps and not tp.get("channel") and channel:
        tp["channel"] = channel
    if "a" in ps and "b" in ps:                            # hf_build fills a falsy "a" with the shot's footage path (a dissolve's
        if tp.get("a") in (None, ""):                      # first clip): a from-number (ft_stat) would show that path on screen
            return None, "no a (the renderer would put the footage's file name there)"
        if isinstance(tp["a"], (int, float)) and not isinstance(tp["a"], bool) and not tp["a"]:
            tp["a"] = "0"                                  # 0 stays "0" on screen, never replaced
    t = {k: v for k, v in tp.items() if k != "type"}
    theme = (st or {}).get("theme")
    why = _dry(fn, theme, t)
    if why and why.startswith(("ValueError", "TypeError")):   # "6,000" where the function needs a number: those as numbers
        nums = [k for k, v in t.items() if isinstance(v, str) and _num(v) is not None
                and ps.get(k) is not None and ps[k].default is ps[k].empty]
        for ks in ([nums] if len(nums) > 1 else []) + [[k] for k in nums]:
            t2 = {k: (_num(v) if k in ks else v) for k, v in t.items()}
            if not _dry(fn, theme, t2):
                t, why = t2, None
                break
    if why:
        return None, f"it would not build ({why})"
    if any(k in ps and ps[k].default is not ps[k].empty and not t.get(k) for k in _FOOT) or t.get("imgs") == "items":
        why = _dry(fn, theme, t, footage=False)        # a shot that found nothing: hf_build calls it with no footage filled
        if why:                                        # (an ft_polaroids of captions only raised IndexError there: no render)
            return None, f"it fails on a shot without footage ({why})"
    lost = [k for k in lost if k not in t]             # (a "<CHANNEL NAME>" the request's channel filled is not lost)
    return {"type": tpl["type"], **t}, (f"{', '.join(lost)} left out (not one of its parameters, the renderer's own, or a placeholder)"
                                        if lost else None)   # kept: what was left out is still said


OVERLAY_TYPES = ("lower_third", "stat", "tag", "list", "point", "word", "price", "fact", "flag", "money", "count", "subject", "say")
_TPL_KEYS = ("type", "caption", "rank", "imgs", "word", "sub", "bg", "value", "prefix", "unit", "title", "left", "right", "text", "credit", "stage", "chapter", "stamp_text", "number", "number_label", "checklist", "check_title", "red_bar",
             "country", "label", "tint", "pins", "also", "zoom_from", "caption", "pos", "name", "detail", "suffix",
             "headline", "body", "start_year", "end_year", "highlight", "tags", "kicker", "style", "red", "lines", "items", "img", "labels", "start", "end", "note", "tint", "x", "y", "lx", "ly", "place", "map_img", "r",
             "drift", "pan")   # a built-in template's (BUILTIN_TPL) keys: anything else is left out
_TEXTED = ("lower_third", "tag", "subject", "say")   # hf_build reads ov["text"] on these too (strict: never one without it)
NUMW = {"zero":0,"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,"eleven":11,"twelve":12,
        "fifteen":15,"twenty":20,"thirty":30,"forty":40,"fifty":50,"sixty":60,"seventy":70,"eighty":80,"ninety":90,"hundred":100}


_ONES = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
         "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_SCALE = {"hundred": 100, "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}


_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
        "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15, "sixteenth": 16,
        "seventeenth": 17, "eighteenth": 18, "nineteenth": 19, "twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50,
        "sixtieth": 60, "seventieth": 70, "eightieth": 80, "ninetieth": 90, "hundredth": 100}


_DECADE = {"twenties": 20, "thirties": 30, "forties": 40, "fifties": 50, "sixties": 60, "seventies": 70, "eighties": 80, "nineties": 90}
_FRAC = {"half": 0.5, "quarter": 0.25}


def _more(toks):
    """the extra readings _spelled's runs miss - only added, never instead of one: "seven point two million" 7200000,
    "eighteen point one" 18.1, "two and a half million" 2500000, "three and a half" 3.5, "one and a quarter" 1.25, "half a
    million" 500000, "a million and a half" 1500000 (and 1.5: a decimal said - a 1 "M" there only cuts it down), "May
    twenty-fourth" 24, "a dozen" 12 / "two dozen" 24 / "half a dozen" 6, "nineteen eighties" 1980, "fifteen to sixteen hundred"
    1500, "a quarter" 25 / 0.25, "three-quarters" 0.75, "one and three-quarter" 1.75, "1 and 6 tenths" 1.6, "half a knot" 0.5.
    Never "at one point, two million" (1.2), "a few dozen" (12) or "a quarter-mile" (25). toks = _spelled's tokens"""
    w, bound, comma = [x[0] for x in toks], [x[2] for x in toks], [x[3] for x in toks]
    out = set()

    def val(j):                                        # the number ONE word / digits at index j says ("sixteen" 16, "6" 6)
        if not 0 <= j < len(w):
            return None
        a = _ONES.get(w[j], _TENS.get(w[j]))
        return int(w[j]) if a is None and re.fullmatch(r"\d+", w[j]) else a

    def left(i):                                       # the whole number the words right before index i say ("twenty one" 21)
        a = _ONES.get(w[i - 1], _TENS.get(w[i - 1])) if i >= 1 else None
        if a is None and i >= 1 and re.fullmatch(r"\d+", w[i - 1]):
            return int(w[i - 1])
        if a is not None and a < 10 and i >= 2 and w[i - 2] in _TENS:
            return _TENS[w[i - 2]] + a
        return a

    def add(x):
        x = round(x, 6)
        out.add(int(x) if float(x).is_integer() else x)
    for i, t in enumerate(w):
        nx = w[i + 1] if i + 1 < len(w) else ""
        if (t == "point" and left(i) is not None and nx in _ONES and _ONES[nx] < 10 and not comma[i]   # (never "at one point,
                and not (i >= 2 and w[i - 2] == "at" and w[i - 1] in ("one", "some"))):          # two million": an idiom)
            j, ds = i + 1, ""
            while j < len(w) and w[j] in _ONES and _ONES[w[j]] < 10:
                ds += str(_ONES[w[j]]); j += 1
            x = float(f"{left(i)}.{ds}")
            add(x)
            if j < len(w) and w[j] in _SCALE:
                add(x * _SCALE[w[j]])
        if t == "and" and i + 2 < len(w) and w[i + 1] == "a" and w[i + 2] in _FRAC:
            fr = _FRAC[w[i + 2]]
            sc = _SCALE.get(w[i + 3]) if i + 3 < len(w) else None
            if left(i) is not None:                    # "three and a half", "two and a half million", "one and a quarter"
                add(left(i) + fr)
                if sc:
                    add((left(i) + fr) * sc)
            if i >= 1 and w[i - 1] in _SCALE and _SCALE[w[i - 1]] > 100:   # "a million and a half", "two million and a half"
                n = 1 if i >= 2 and w[i - 2] in ("a", "one") else left(i - 1)
                if n is not None:
                    add((n + fr) * _SCALE[w[i - 1]])
                    add(n + fr)                        # the decimal said: a 1 "M" / 1000000 there only cuts it down (_cut)
        if t == "and" and w[i + 1:i + 2] == ["three"] and i + 2 < len(w) and w[i + 2] in ("quarter", "quarters") and left(i) is not None:
            add(left(i) + 0.75)                        # "one and three-quarter knots"
        if t in ("quarter", "quarters") and i >= 1 and w[i - 1] == "three":
            add(0.75)                                  # "three-quarters"
        if t == "and" and i + 2 < len(w) and w[i + 2] == "tenths" and left(i) is not None and val(i + 1) is not None and 1 <= val(i + 1) <= 9:
            add(left(i) + val(i + 1) / 10)             # "1 and 6 tenths" 1.6
        if t == "half" and nx in ("a", "an") and i + 2 < len(w):
            add(0.5 * _SCALE[w[i + 2]] if w[i + 2] in _SCALE else 6 if w[i + 2] == "dozen" else 0.5)   # "half a million / dozen /
        if (t == "quarter" and i >= 1 and w[i - 1] in ("a", "one") and not bound[i]                   # knot"; never "a quarter-mile",
                and nx not in ("past", "to", "after", "till", "before") and not (i >= 2 and w[i - 2] == "and")):   # "a quarter past
            #                                                                         two" or "one and a quarter" (1.25 above)
            if w[i + 1:i + 3] in (["of", "a"], ["of", "an"]):
                if i + 3 < len(w) and w[i + 3] in _SCALE:
                    add(0.25 * _SCALE[w[i + 3]])       # "a quarter of a million" 250000 (never "of an hour" 25)
            else:
                add(0.25); add(25)                     # "about a quarter of what the trawler covers"
        if t == "dozen":                               # "a dozen" 12, "two dozen" 24 - never "a few / several dozen" (no number
            if i >= 1 and w[i - 1] in ("a", "one") and not (i >= 2 and w[i - 2] == "half"):   # said) or "half a dozen" (6 only)
                add(12)
            elif left(i) is not None:
                add(12 * left(i))
        if t in _DECADE and left(i) is not None and 10 <= left(i) <= 99:
            add(left(i) * 100 + _DECADE[t])            # "the early nineteen eighties" 1980
        if t in ("to", "and") and left(i) is not None and i + 2 < len(w) and w[i + 2] in _SCALE and val(i + 1) is not None:
            if left(i) < val(i + 1) <= 99:             # "fifteen to sixteen hundred" 1500 (and 1600 from the run), "between two
                add(left(i) * _SCALE[w[i + 2]])        # and three million" 2000000
        if t in _ORD:
            o = _ORD[t]
            if o < 10 and i >= 1 and w[i - 1] in _TENS:
                add(_TENS[w[i - 1]] + o)               # "twenty-fourth"
            elif o >= 3 and not (i >= 1 and w[i - 1] in ("a", "an", "one")):   # (never "first" / "second" alone - "a second" -,
                add(o)                                 # never a fraction: "a third" is no 3)
    return out


def _spelled(raw):
    """the whole numbers that runs of number words say (a voice-over made from a script spells them: "Fourteen hundred and
    eighteen men" -> 1418, "two hundred and fifty-one" 251, "fifty thousand" 50000, "nineteen forty-one" 1941, "a hundred and
    forty" 140, "1.5 million" 1500000); a run ends at . ! ? ; : or any other word. A number bound to a unit ("sixteen-inch")
    never joins the number before it as a year or tens + ones ("ten sixteen-inch guns" = 10 and 16, never 1016 - a scale's
    continuation still does: "a hundred and twenty-foot wave" 120). "half a million" / "a quarter of a million" are no
    1000000 run, "a million and a half" no 1000000 either (_more reads them: 500000, 250000, 1500000). Plus _more's readings
    (decimals, halves, quarters, ordinals, dozens, decades, ranges)"""
    out, st = set(), {"total": 0, "cur": 0, "run": False, "last": None}

    def end():
        if st["run"]:
            out.add(int(st["total"] + st["cur"]))
        st.update(total=0, cur=0, run=False, last=None)
    toks = []                                          # (word, a sentence ends after it, bound to a unit, a comma after it)
    for w in raw:
        parts = [p for p in re.split(r"[-–]", str(w).lower()) if p]
        clean = [p.strip(".,!?;:$%'\"()") for p in parts]
        unit = len(clean) > 1 and clean[-1] not in _ONES and clean[-1] not in _TENS and clean[-1] not in _SCALE
        tail = str(w).rstrip("'\")")
        for j, p in enumerate(clean):
            toks.append((p, j == len(parts) - 1 and tail.endswith((".", "!", "?", ";", ":")), unit and j == 0,
                         j == len(parts) - 1 and tail.endswith(",")))
    frac = lambda i: i >= 1 and (toks[i - 1][0] in ("half", "quarter", "quarters") or (   # "half a million", "a quarter of a
        toks[i - 1][0] == "of" and i >= 2 and toks[i - 2][0] in ("half", "quarter", "quarters", "third", "thirds")))   # million"
    skip = -1                                          # the digit words after a decimal "point" (and its scale word)
    for i, (tok, stop, bound, _c) in enumerate(toks):
        if i <= skip:
            continue
        nxt = toks[i + 1][0] if i + 1 < len(toks) else ""
        v = _ONES.get(tok, _TENS.get(tok))
        if (tok == "point" and st["run"] and nxt in _ONES and _ONES[nxt] < 10 and not _c
                and not (i >= 2 and toks[i - 2][0] == "at" and toks[i - 1][0] in ("one", "some"))):   # (_more's guards)
            end()                                      # "one point seven billion": its whole part ends here, and the digits after
            skip = i + 1                               # "point" never start a run of their own (7, 7000000000) - _more reads the
            while skip + 1 < len(toks) and toks[skip + 1][0] in _ONES and _ONES[toks[skip + 1][0]] < 10:   # decimal (1.7, 1.7e9)
                skip += 1
            if skip + 1 < len(toks) and toks[skip + 1][0] in _SCALE:
                skip += 1
            continue
        if tok == "a" and nxt in _SCALE and not st["run"] and not frac(i):
            st.update(cur=1, run=True, last="ones")
        elif re.fullmatch(r"\d+(?:\.\d+)?", tok) and nxt in _SCALE:
            end(); st.update(cur=float(tok), run=True, last="ones")
        elif v is not None:
            c, last = st["cur"], st["last"]
            if st["run"] and last == "scale" or (not bound and st["run"] and last == "tens" and c % 100 and v < 10):
                st["cur"] = c + v                          # "two hundred and fifty", "fifty-one"
            elif not bound and st["run"] and last in ("ones", "tens") and 10 <= c < 100 and not st["total"]:
                st["cur"] = c * 100 + v                    # "nineteen forty", "twenty twenty"
            else:
                end(); st.update(cur=v, run=True)
            st["last"] = "tens" if tok in _TENS else "ones"
        elif tok in _SCALE and st["run"]:
            if _SCALE[tok] == 100:
                st["cur"] = (st["cur"] or 1) * 100
            else:
                st["total"] += (st["cur"] or 1) * _SCALE[tok]; st["cur"] = 0
            st["last"] = "scale"
        elif tok == "and" and st["run"] and st["last"] == "scale":
            if [x[0] for x in toks[i + 1:i + 3]] in (["a", "half"], ["a", "quarter"]):
                st.update(total=0, cur=0, run=False, last=None)   # "a million and a half": 1500000 (_more), never a 1000000 too
        else:
            end()
        if stop:
            end()
    end()
    return out | _more(toks)


def spoken_numbers(words, t0, t1, spelled=False):
    """the numbers the narrator says from t0 to t1 s: digits as the transcript writes them ("45,000" -> 45000), number words;
    spelled=True (every plan's checks: finish() and the graphics merge) also whole spelled-out numbers ("fourteen hundred and
    eighteen" -> 1418, _spelled) - without it test 2's Gemini plan lost 4 stats the narrator really says (1418, 82, 2200, 50000)"""
    nums, raw = set(), []
    for w in words:
        if t0 - 0.01 <= w["s"] < t1:
            raw.append(w["w"])
            tok = w["w"].lower().strip(".,!?$%'\"")
            for m in re.findall(r"\d+(?:\.\d+)?", tok.replace(",", "")):
                nums.add(int(float(m)))
                if not float(m).is_integer():
                    nums.add(float(m))                 # "12.5" also as 12.5 - an extra candidate (the price check needs the 12)
            if tok in NUMW and not spelled:            # (spelled: the runs read every number word - "a hundred and twelve" is
                nums.add(NUMW[tok])                    # 112, never 100 and 12 as well; "twenty five" 25, never 20)
    return nums | _spelled(raw) if spelled else nums


_KMB = {"k": 10 ** 3, "thousand": 10 ** 3, "m": 10 ** 6, "mn": 10 ** 6, "million": 10 ** 6, "b": 10 ** 9, "bn": 10 ** 9,
        "billion": 10 ** 9}
_SCALES = (1, 10 ** 3, 10 ** 6, 10 ** 9)


def _scale(unit):
    """the thousands / millions / billions a unit's first word says ("K", "M", "MILLION BARRELS", "BN $"), else None"""
    return _KMB.get(re.sub(r"[^a-z]", "", (str(unit or "").strip().split() or [""])[0].lower()))


def _isclose(a, b):
    import math
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6)


def _said(v, sp, unit=""):
    """a stat / count value is said in that shot (sp = spoken_numbers): as written, or read with the K / M / B / MILLION its
    unit starts with (45 "K" over "45,000 tons", 500 "MILLION BARRELS") - an extra match only ("M" is metres too: 251 "M" over
    "two hundred and fifty-one meters" still passes); a negative one by its size (-35 over "–35 degrees": no sign is read)"""
    f = _scale(unit)
    return any(_isclose(r, abs(x)) for r in ([abs(v), abs(v) * f] if f else [abs(v)]) for x in sp)


def _cut(reads, sp):
    """the decimal said in that shot that one of these readings only cuts down to its whole part, else None: 8, 8 "M" or
    8000000 over "eight point eight million" (8.8 said: int(8.8) x 1 / 1000 / a million / a billion shown - '8M' on screen),
    1 "M" over "one and a half million". A reading that IS the decimal (8.8 "M", 8800000, 8800 "K") is no cut"""
    for d in sorted(x for x in sp if isinstance(x, float) and not x.is_integer()):
        for s in _SCALES:
            for r in reads:
                if _isclose(abs(r), int(d) * s) and not _isclose(abs(r), d * s):
                    return d
    return None


def _plain(v):
    """a number as text the way it was written: 320 -> "320", 1500000.0 -> "1500000", 123456.78 -> "123456.78" (f"{v:g}" put
    "1.5e+06" / "123457" on screen); a non-number as str()"""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    s = str(v)
    return f"{v:.12f}".rstrip("0").rstrip(".") if isinstance(v, float) and "e" in s.lower() else s


def _txt(v):
    """an overlay's text-like value the way hf_build needs it: a str ('' for None - "$" in None, None.upper() and esc(None)
    = 'None' failed or drew junk), a whole number without '.0'"""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return v if isinstance(v, str) else str(v)


def check_overlays(overlays, t, spoken, note, log=print, strict=False):
    """one shot's overlays the way hf_build draws them -> the ones that stay, each repaired in place: an overlay type it knows,
    at_word a word (_aw), at / dur numbers, text / kicker / label / unit / num strings, a text where one is drawn, a stat's value
    the number the narrator says in that shot, exactly (as written or with the K / M / B / MILLION its unit starts with; "45,000"
    read as 45000; 8.8 "M" over "eight point eight million" kept as 8.8 - never cut down: 8 / 8 "M" / 8000000 there are dropped,
    _cut), a price one too (each number as written, or with the K / M / B / million after it: "$425 million"; never one a spoken
    decimal only cuts down: "$8M"), a list of 2-4 items (their at_word kept), a flag's 2-letter country.
    t = the shot's start (for the notes), spoken() = the numbers said in that shot (spoken_numbers), note(kind, msg) counts each
    change. strict (every plan's checks: finish() and the graphics merge): also a count's value a whole number said in that shot
    (kept as written: count_roll draws the string - Discovery's "45,000"), and a text on every overlay hf_build reads one from
    (lower_third, tag, subject, say: a KeyError there failed the whole render)"""
    ovs = []
    for o in overlays or []:
        if isinstance(o, dict) and o.get("type") in OVERLAY_TYPES:
            for k in ("text", "kicker", "label", "unit", "num"):
                if k in o and not isinstance(o[k], str):
                    o[k] = _txt(o[k])
            if o["type"] == "stat" and "label" not in o:
                o["label"] = ""                          # (a plan without a style: hf_build reads ov["label"])
            aw = _aw(o.get("at_word"))
            if aw:
                o["at_word"] = aw
            elif "at_word" in o:
                bad = o.pop("at_word")
                if bad not in (None, ""):
                    note("overlay", f"shot at {t:.1f} s: {o['type']} overlay's at_word {str(bad)[:20]!r} left out (not a word)")
            if o["type"] == "flag" and not re.fullmatch(r"[a-zA-Z]{2}", str(o.get("country", ""))):
                note("overlay", f"shot at {t:.1f} s: flag overlay dropped (no 2-letter country)"); continue
            if (o["type"] in ("point", "word", "price", "fact") + (_TEXTED if strict else ())
                    and not str(o.get("text", "")).strip()):
                note("overlay", f"shot at {t:.1f} s: empty {o['type']} overlay dropped"); continue
            if o["type"] == "price":                     # a price must be one the narrator says: a number in it as written, its
                sp = spoken()                            # whole part ("$4.99" over "four ninety-nine") or with the K / M / B /
                got = [(_num(m.group(1)), _KMB.get((m.group(2) or "").lower(), 1)) for m in re.finditer(   # million after it
                    r"(\d+(?:\.\d+)?)\s*(thousand|million|billion|bn|mn|k|m|b)?(?![a-z])", str(o["text"]).replace(",", ""), re.I)]
                d = _cut([r for n, sc in got for r in (n, n * sc)], sp)   # (the exact number: "$1.50" is no cut of a 1.5 said)
                if d is not None:
                    log(f"[plan] dropped price {o['text']} (the narrator says {_plain(d)} there: the number as said, never cut "
                        f"down)"); continue
                if not got or not all(any(_isclose(r, x) for r in (int(n), n, n * sc) for x in sp) for n, sc in got):
                    log(f"[plan] dropped price {o['text']} (not spoken in that shot)"); continue   # (EVERY number of it: a
                    #                                                     "$4.99 -> $7.99" over "four ninety-nine" passed on its 4)
            try:
                o["at"] = float(o.get("at", 1.0)); o["dur"] = float(o.get("dur", 3.2))
            except (TypeError, ValueError):
                note("overlay", f"shot at {t:.1f} s: {o['type']} overlay dropped (its at / dur is not a number)"); continue
            if o["type"] == "stat" or (strict and o["type"] == "count"):
                raw = o.get("value")
                if isinstance(raw, bool) or raw is None:
                    v = None
                elif o["type"] == "count":               # "45,000" / "92%": the number for the check, the text for the screen
                    v = _num(str(raw).strip().rstrip("%"))
                else:
                    v = _num(raw)
                if v is None:
                    note("overlay", f"shot at {t:.1f} s: {o['type']} overlay dropped (value {o.get('value')!r} is not a number)"); continue
                sp = spoken()                            # exactly as said (int(12.5) = 12 once put a number nobody said on
                f = _scale(o.get("unit", ""))            # screen): a decimal stays a decimal (price_plate / count_roll draw it)
                d = _cut([v] + ([v * f] if f else []), sp)   # 8 "M" over "eight point eight million": the integer part of a
                if d is not None:                            # decimal said - said so first, whether "eight" alone counts or not
                    log(f"[plan] dropped {o['type']} {_plain(v)} (the narrator says {_plain(d)} there: the number as said, "
                        f"never cut down)"); continue
                if not _said(v, sp, o.get("unit", "")):
                    log(f"[plan] dropped {o['type']} {_plain(v)} (not spoken in that shot)")
                    continue
                o["value"] = v if o["type"] == "stat" or not isinstance(raw, str) else raw.strip()
            if o["type"] == "list":
                o["items"] = [{"text": (str(i.get("text", "")) if isinstance(i, dict) else str(i)), "at": None,
                               **({"at_word": _aw(i.get("at_word"))} if isinstance(i, dict) and _aw(i.get("at_word")) else {})}
                              for i in (o.get("items") if isinstance(o.get("items"), list) else [])][:4]
                if len(o["items"]) < 2:
                    note("overlay", f"shot at {t:.1f} s: list overlay dropped (fewer than 2 items)"); continue
            ovs.append(o)
        elif o:
            note("overlay", f"shot at {t:.1f} s: overlay {(o.get('type') if isinstance(o, dict) else o)!r} dropped (not an overlay type)")
    return ovs


_ISO2 = set("ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz ca cc cd "
             "cf cg ch ci ck cl cm cn co cr cu cv cw cx cy cz de dj dk dm do dz ec ee eg eh er es et fi fj fk fm fo fr ga gb gd ge gf gg "
             "gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu id ie il im in io iq ir is it je jm jo jp ke kg kh ki km kn kp kr "
             "kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na nc ne nf "
             "ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs ru rw sa sb sc sd se sg sh si sj sk sl sm "
             "sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm tn to tr tt tv tw tz ua ug um us uy uz va vc ve vg vi vn vu wf ws ye "
             "yt za zm zw".split()) | {"eu", "xk", "gb-eng", "gb-sct", "gb-wls", "gb-nir"}   # ISO 3166 alpha-2 (+ the flag service's own)
_COUNTRY = {"germany": "de", "german": "de", "deu": "de", "ger": "de",   # (never "nazi germany" / "third reich": today's flag for
#                                                                           the 1933-45 regime - no flag at all, like the Soviet Union)
            "united kingdom": "gb", "uk": "gb", "britain": "gb", "great britain": "gb", "british": "gb", "gbr": "gb", "royal navy": "gb",
            "england": "gb-eng", "english": "gb-eng", "scotland": "gb-sct", "wales": "gb-wls", "northern ireland": "gb-nir",
            "united states": "us", "united states of america": "us", "usa": "us", "america": "us", "american": "us", "us navy": "us",
            "japan": "jp", "japanese": "jp", "jpn": "jp", "france": "fr", "french": "fr", "fra": "fr", "italy": "it", "italian": "it",
            "ita": "it", "russia": "ru", "russian": "ru", "rus": "ru", "china": "cn", "chinese": "cn", "chn": "cn", "canada": "ca",
            "canadian": "ca", "can": "ca", "australia": "au", "australian": "au", "aus": "au", "spain": "es", "spanish": "es", "esp": "es",
            "netherlands": "nl", "holland": "nl", "dutch": "nl", "nld": "nl", "ned": "nl", "norway": "no", "norwegian": "no", "nor": "no",
            "sweden": "se", "swedish": "se", "swe": "se", "denmark": "dk", "danish": "dk", "dnk": "dk", "den": "dk", "finland": "fi",
            "poland": "pl", "polish": "pl", "greece": "gr", "greek": "gr", "turkey": "tr", "türkiye": "tr", "turkiye": "tr", "india": "in",
            "brazil": "br", "argentina": "ar", "mexico": "mx", "chile": "cl", "south korea": "kr", "korea": "kr", "north korea": "kp",
            "israel": "il", "iran": "ir", "iraq": "iq", "egypt": "eg", "south africa": "za", "new zealand": "nz", "ireland": "ie",
            "portugal": "pt", "belgium": "be", "switzerland": "ch", "austria": "at", "ukraine": "ua", "philippines": "ph",
            "vietnam": "vn", "indonesia": "id", "thailand": "th", "saudi arabia": "sa", "uae": "ae", "united arab emirates": "ae",
            "singapore": "sg", "malaysia": "my", "taiwan": "tw", "cuba": "cu", "peru": "pe", "colombia": "co", "venezuela": "ve",
            "iceland": "is", "estonia": "ee", "latvia": "lv", "lithuania": "lt", "czechia": "cz", "czech republic": "cz",
            "hungary": "hu", "romania": "ro", "bulgaria": "bg", "serbia": "rs", "croatia": "hr", "monaco": "mc", "bahamas": "bs",
            "panama": "pa", "pakistan": "pk", "bangladesh": "bd", "nigeria": "ng", "kenya": "ke", "morocco": "ma", "algeria": "dz",
            "libya": "ly", "qatar": "qa", "kuwait": "kw", "oman": "om", "yemen": "ye", "syria": "sy", "lebanon": "lb", "jordan": "jo",
            "european union": "eu"}   # a few names a planner writes for a flag (no Soviet Union: the service has no such flag;
#                                       today's flags only - a historical state's name stays unmapped and the badge goes)


def _flag_code(v):
    """a flag_badge's country -> the flag service's code ("Germany" / "GER" / "DE" -> "de"), None when it is none: the template
    fetched flagcdn.com/w640/<the text>.png at render time with no try, so "Germany" (a 404) failed the whole render"""
    s = re.sub(r"^the\s+", "", " ".join(str(v or "").replace(".", "").split()).lower())
    return s if s in _ISO2 else _COUNTRY.get(s)


_JS_NUM = {"gauge_ring": ("value", "pct")}   # written into the page's script as they are ("1,418" -> v:1,418: a SyntaxError
#                                              that stopped that whole part's timeline - Python never raised): numbers only
_JS_STR = {"big_count": ("prefix", "suffix")}   # written inside a script string as they are (_count_js): never a " or a \
_SHARE = ("donut_gauge", "fill_gauge", "gauge_ring")   # their pct is the share of a ring / capsule they fill: 0-100 (donut_gauge
#                                                        clamps its ring and counts its text to "112%", fill_gauge overflows)


def _isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _variants(t):
    """a template that raised a TypeError / ValueError: its numbers as text (value_plate 320 -> "320": its scramble takes len();
    as written - 1500000.0 -> "1500000", never "1.5e+06", _plain), one key at a time, then all; then its numeric text as numbers
    (timeline_scrub "1939" -> 1939) the same way -> (params, the keys changed, how)"""
    def as_str(v):
        if _isnum(v):
            return _plain(v)
        return [as_str(x) for x in v] if isinstance(v, list) else v

    def as_num(v):
        if isinstance(v, str) and _num(v) is not None:
            return _num(v)
        if isinstance(v, float) and v.is_integer():
            return int(v)
        return [as_num(x) for x in v] if isinstance(v, list) else v
    for conv, how in ((as_str, "as text"), (as_num, "as numbers")):
        ks = [k for k, v in t.items() if json.dumps(conv(v)) != json.dumps(v)]
        for group in [[k] for k in ks] + ([ks] if len(ks) > 1 else []):
            yield {k: (conv(v) if k in group else v) for k, v in t.items()}, group, how


def _shared(tpl, st):
    """a shared style's own template (Signal: it registers its functions on studio.motion, its README names them) the way
    hf_build calls it -> (params, what was changed or None) or (None, why it goes). Its params as written - an explicit
    "bg": null stays (it draws as a pure graphic on a shot that found nothing), no channel filled (Signal's source_tag is a clip
    credit) - except: the positional ctx / t0 / dur out (hf_build passes them itself: "got multiple values"), a key the function
    does not take out (hf_build drops it too - a kinetic_tag with an overlay's at_word was dropped), no "media:<id>" /
    "<placeholder>" value anywhere (no planner knows which shot finds footage: _resolve raised KeyError and the render failed -
    Gemini's compare_panels "media:hood"), a bg / img / src that is no file left out (the shot's own footage fills it: "Bismarck
    at sea" crashed the render on a shot that found nothing) and a required img: null too (only a missing one is filled), a
    flag_badge's country a flag code (offline), gauge_ring's value / pct numbers, a pct "45%" a number and a gauge's pct a share
    of 0-100 (a donut at "112%" for 112 shells), big_count's prefix / suffix without " or \\, route_map's points [x, y,
    "label"] inside the 1920x1080 frame; and it must build (_dry: also without footage when it can be called so) - a TypeError /
    ValueError retried with its numbers as text (value_plate 320 -> "320"), then with numeric text as numbers; when only all of
    them together build, each one goes back as written while it still builds (a label "1,418" / "007" stays as written)"""
    import inspect
    from studio import motion as M
    typ = tpl["type"]
    fn = getattr(M, typ); ps = inspect.signature(fn).parameters
    if getattr(fn, "hand_only", False):
        return None, "a hand-plan template (what it shows is made by hand first) - never in an automatic plan"
    pos = [k for k, p in list(ps.items())[:3] if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    t = {k: v for k, v in tpl.items() if k != "type"}
    done = [f"{k} left out (the renderer passes it)" for k in pos if k in t]
    for k in pos:
        t.pop(k, None)
    if not any(p.kind == p.VAR_KEYWORD for p in ps.values()):   # hf_build drops a key the function does not take: so does this
        extra = [k for k in t if k not in ps]                   # (before the checks: a junk key never drops the template)
        for k in extra:
            t.pop(k)
        if extra:
            done.append(f"{', '.join(extra)} left out (not one of its parameters)")
    for k, v in t.items():
        if k in _FOOT:                                 # (a bg / img / src "media:<its own id>" / "<photo>" is left out below - the
            continue                                   # shot's own footage fills it: 189 of 387 Signal templates on the admin PC)
        for x in _vals(v):
            if isinstance(x, str) and (x.strip().startswith("media:") or _PLACE.search(x)):
                return None, f"its {k} holds {x.strip()[:40]!r} (a shot id or a placeholder no planner can fill)"
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    real = lambda x: isinstance(x, str) and os.path.isfile(x if os.path.isabs(x) else os.path.join(here, x))
    for k in _FOOT:                                    # the built-in templates' rule: a description / colour / number where a
        if t.get(k) not in (None, "") and not real(t[k]):   # picture goes - hf_build fills the key from the shot's footage, or
            done.append(f"its {k} {str(t.pop(k))[:30]!r} left out (not a file: the shot's own footage fills it)")   # skips it
    if "img" in t and t["img"] in (None, "") and "img" in ps and ps["img"].default is ps["img"].empty:
        t.pop("img")                                   # hf_build fills only a MISSING img: an explicit null of a required one
        done.append("img null left out (the shot's own photo fills it)")   # dropped a photo_card the shot's photo could fill
    if typ == "flag_badge":
        code = _flag_code(t.get("country"))
        if not code:
            return None, (f"its country {str(t.get('country'))[:30]!r} is no country code (ISO 3166 like \"de\") - the flag is "
                          f"fetched by that code at render time")
        if code != t.get("country"):
            done.append(f"country {t.get('country')!r} -> {code!r}")
        t["country"] = code
    if isinstance(t.get("pct"), str) and _num(t["pct"].strip().rstrip("%")) is not None:
        done.append(f"pct {t['pct']!r} as a number")
        t["pct"] = _num(t["pct"].strip().rstrip("%"))
    for k in _JS_NUM.get(typ, ()):
        if k in t:
            n = t[k] if _isnum(t[k]) else (_num(t[k].strip().rstrip("%")) if isinstance(t[k], str) else None)
            if n is None:
                return None, f"its {k} {str(t[k])[:30]!r} is not a number (it goes into the page's script as written)"
            if json.dumps(n) != json.dumps(t[k]):
                done.append(f"{k} {t[k]!r} -> {n!r}")
            t[k] = n
    if typ in _SHARE and _isnum(t.get("pct")) and not 0 <= t["pct"] <= 100:
        return None, (f"its pct {t['pct']!r} is no share of 0-100 (its ring / capsule shows a share: a count goes on a "
                      f"big_count / value_plate)")
    for k in _JS_STR.get(typ, ()):
        if isinstance(t.get(k), str) and re.search(r'["\\\r\n]', t[k]):
            t[k] = re.sub(r"[\\\r\n]", " ", t[k]).replace('"', "″")
            done.append(f"{k} without \" or \\ (it goes inside the page's script)")
    if typ == "route_map":
        pts = t.get("points")
        good = isinstance(pts, list) and bool(pts) and all(
            isinstance(p, (list, tuple)) and len(p) == 3 and _num(p[0]) is not None and _num(p[1]) is not None
            and 0 <= _num(p[0]) <= 1920 and 0 <= _num(p[1]) <= 1080 and not isinstance(p[0], bool) and not isinstance(p[1], bool)
            for p in pts)
        if not good:
            return None, ("its points are not [x, y, \"label\"] inside the 1920x1080 frame (a pin off the frame is not seen, "
                          "anything else fails the render)")
        t["points"] = [[_num(p[0]), _num(p[1]), "" if p[2] is None else str(p[2])] for p in pts]
    theme = (st or {}).get("theme")
    if typ == "flag_badge":                            # its flag is downloaded when it builds: no download at plan time
        bad = [k for k in ("x", "y") if k in t and _num(t[k]) is None]
        if bad:
            return None, f"its {', '.join(bad)} is not a number"
        return {"type": typ, **t}, ("; ".join(done) or None)
    why = _dry(fn, theme, t)
    if why and why.startswith(("TypeError", "ValueError", "AttributeError")):
        for t2, keys, how in _variants(t):
            if not _dry(fn, theme, t2):
                if len(keys) > 1:                      # only all of them together build: each key back as written while it
                    for k in list(keys):               # still builds - only what the build needs changes (a pointer's x / y
                        t3 = {**t2, k: t[k]}           # as numbers, its label "1,418" / "007" as written)
                        if not _dry(fn, theme, t3):
                            t2 = t3; keys = [x for x in keys if x != k]
                t, why = t2, None
                done.append(f"{', '.join(keys)} {how}")
                break
    if why:
        return None, f"it would not build ({why})"
    if any(k in ps and not t.get(k) and (k in t or ps[k].default is not ps[k].empty) for k in _FOOT) or t.get("imgs") == "items":
        why = _dry(fn, theme, t, footage=False)        # a shot that found nothing: hf_build calls it with no footage filled
        if why and not why.startswith("no "):          # ("no img": hf_build skips it there - no crash)
            return None, f"it fails on a shot without footage ({why})"
    return {"type": typ, **t}, ("; ".join(done) or None)


_UPIC = ("img", "img_a", "img_b", "bg", "map_img", "src")   # a picture or nothing (hf_build._PIC_ONLY)
_UPIC_SHIPPED = ("a", "b", "fg", "under", "into")   # ... these too on a template the tool ships (Parallax Archive; hf_build._PIC_SHIPPED)


def _real_file(x, root=None):
    """a picture value that is a real file: absolute, from where the studio runs (projects/<slug>/... like every template path), the
    repo, or the project folder (a reaped style's pool/...)"""
    if not isinstance(x, str) or not x.strip():
        return False
    x, here = x.strip(), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return any(os.path.isfile(p) for p in [x, os.path.join(here, x)] + ([os.path.join(root, x)] if root else []))


def _utpl_pics(tp, fn, project, utpl):
    """a member's / a pack's template, its pictures the way hf_build finds them -> notes (tp changed in place). 2026-11-15, bugs
    mwgbt1te + mwfjey50: Parallax Archive's planner wrote 'park_still.jpg' / 'medical exam room photo' where a picture goes, a
    member's src2 / src3 "media:<shot id>" pointed at shots that later became cards (14 of 47) - each stopped a render part. A
    "media:<shot id>" stays only for a shot whose footage is on disk, as THIS shot's own copy (mapping._media_ok - project = {"root",
    "src": sources.json, "sid"}: the graphics merge); while the plan is made nobody knows yet which shot finds footage - left out.
    A picture key holding no real file (a description, a "<placeholder>", a name found nowhere) is left out: the renderer fills it
    from the shot's own footage or the shot before's. A colour stays a colour, Parallax Archive's fg "smoke" / "debris" stay.
    2026-11-15 review: the "media:<shot id>" rule is for a MEMBER's template only - a pack's (a template the tool ships) keeps its
    refs as written, as before: _media_ok left out every key that is no picture key, so a pack's own bed / other / pops / drop (its
    template resolves them itself) went on every graphics merge, and Teal Dossier's stage cards lost the photos its planner asks for
    while the plan was made. The renderer resolves them (a shot with no file then is left out there)."""
    from studio import gtakit as GK
    notes, project = [], project or {}
    ref = lambda x: isinstance(x, str) and x.strip().startswith("media:")
    mine = fn is None or not GK.shipped(fn)            # (a member's own / an add-on's - never a pack's or a copy of one)
    refs = {k: v for k, v in tp.items() if mine and k != "type" and (
        ref(v) or (isinstance(v, list) and v and all(isinstance(x, str) for x in v) and any(ref(x) for x in v)))}
    known = bool(project.get("root") and isinstance(project.get("src"), dict) and project.get("sid") is not None)
    deep_ = {k: v for k, v in tp.items() if mine and k != "type" and k not in refs and known
             and (isinstance(v, dict) or (isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v)))
             and any(ref(x) for x in _vals(v))}         # (2026-11-25, bug mwux6b5c: a card row's items[].i.src - this shot's copies
    if deep_:                                          #  when the project is known; while the plan is made they stay as written)
        from studio import mapping as MP
        new, said = MP._media_ok({"type": tp.get("type"), **deep_}, project["src"], project["root"], project["sid"], utpl)
        for k in deep_:
            tp.pop(k)
        tp.update({k: v for k, v in new.items() if k != "type"}); notes += said
    if refs:                                           # (a top-level one / a flat list - what hf_build resolves; one deeper, e.g.
        for k in refs:                                 #  gta_reveal_cards' hand-made cards, is the template's own business)
            tp.pop(k)
        if project.get("root") and isinstance(project.get("src"), dict) and project.get("sid") is not None:
            from studio import mapping as MP
            new, said = MP._media_ok({"type": tp.get("type"), **refs}, project["src"], project["root"], project["sid"], utpl)
            tp.update({k: v for k, v in new.items() if k != "type"}); notes += said
        else:
            notes += [f"its {k} {str(v)[:40]!r} left out (nobody knows yet which shot finds footage - the renderer fills the shot's "
                      f"own picture or the shot before's)" for k, v in refs.items()]
    keys = set(_UPIC) | (set(_UPIC_SHIPPED) if fn is not None and GK.shipped(fn) else set())
    keys -= set(getattr(fn, "text_params", ()) or ())
    from studio.hf_build import _colour
    for k in [k for k in tp if k in keys and isinstance(tp[k], str) and tp[k].strip()]:
        v = tp[k].strip()
        if (ref(v) or (k in ("bg", "fg") and _colour(v)) or (k == "fg" and v.lower() in ("smoke", "debris"))
                or _real_file(v, project.get("root"))):    # (a pack's "media:<id>": as written, above)
            continue
        notes.append(f"its {k} {str(tp.pop(k))[:30]!r} left out (not a file: the renderer fills it from the shot's own footage or the "
                     f"shot before's)")
    return notes


def switched_off(typ):
    """why a template is switched off for now - its own `off` mark (a function returning the reason, None once it is on: the GTA UI
    end screen while studio/gtaui/endscreen.py ENDSCREEN_ON is False - forced off, on since 2026-11-26) - else None. check_template
    drops a switched-off one on every plan shot (kind "off": finish always logs it), the graphics merge's final pass re-checks it"""
    if not isinstance(typ, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,80}", typ):
        return None
    try:
        import inspect
        from studio import motion as M
        fn = getattr(M, typ, None)
        mark = getattr(fn, "off", None) if inspect.isfunction(fn) else None   # (a template function's own mark - nothing else's)
        why = mark() if callable(mark) else None
    except Exception:                                  # noqa: BLE001 - (no motion module: nothing is switched off)
        return None
    return str(why) if why else None


END_SCREEN = "gta_ui_endscreen"                        # the GTA UI end screen (studio/gtaui/endscreen.py)
# a style's own rule against an end card, in its own notes: "no end card" (Glass Briefing), "no end screen", "never an end card"
NO_END = re.compile(r"\b(?:no|never\s+an?)\s+end[\s-]?(?:card|screen)s?\b", re.I)


def own_no_end(st):
    """True when the style's OWN rule ends the video without an end card - it never gets the end screen (END_SCREEN) then:
    _style_tpl says no, style_notes leaves its line out, check_template drops it (a hand edit's too), finish says so. Its entry's
    "end_screen": False (Teal Dossier: its outro, a montage of 0.8-1 s shots, then a hard cut - its planner text as written) or
    its own notes saying so (NO_END: Glass Briefing's "The end: plain footage + a last caption, no end card") - the planner text
    before the blocks the tool adds (a GTA style's BORROWED DEVICES, the house devices), never their lines; no style -> False"""
    st = st if isinstance(st, dict) else {}
    if st.get("end_screen") is False:
        return True
    own = str(st.get("planner") or "")
    for cut in ("\n- BORROWED DEVICES", "\n- EVERY STYLE ALSO HAS"):
        own = own.split(cut, 1)[0]
    return bool(NO_END.search(own))


def check_template(tpl, st, t, note, channel=None, utpl=(), hand_ok=False, project=None):
    """one shot's template the way this style's renderer draws it -> (template, kind it needs) or (None, None) when it goes.
    A member's own (utpl = user_styles.template_names()) as written but for the ctx / t0 / dur hf_build passes itself and its
    pictures (_utpl_pics: a picture that is no file left out, a "media:<id>" only as this shot's own copy of footage on disk -
    project = {"root", "src", "sid"} when the shot's project is known, 2026-11-15); a shared
    style's own (the style's notes name it: Signal) only when it builds (_shared: its params as written otherwise); a built-in
    template (BUILTIN_TPL) with its whitelisted keys only (a comic card's "<panel>" placeholder out - the shot's own panel fills
    it; only cl_panel drifts, only cl_full pans); a built-in style's own device (Naval Power ft_* ...) only when it builds
    (_device: its channel filled). kind = "image" for an item_card (its photo), else None. t = the shot's start (the notes).
    A hand-plan template (fn.hand_only: gta_reveal_cards' shot ids, gta_reveal_recreate's render) goes in an automatic plan - also as
    a member style's / pack template (utpl lists every pack template: it was kept as written); hand_ok = a plan's CURRENT template
    (the graphics merge re-checks a hand edit: it stays). Its "at_word" / "on_cut" (when it comes on screen) stay in every branch
    (_timing - checked without them: a device that does not take them still builds; 2026-11-15, bug mwdmfoyt) - but not where the
    style's own timing or a name that IS the shot says otherwise (_timing_off, 2026-11-15 review; never on a hand edit: hand_ok).
    A device switched off (switched_off: the end screen while ENDSCREEN_ON is False - forced off) goes on every shot, in every
    style, a hand edit's too - its own plain note (kind "off"); the end screen (END_SCREEN) goes the same way in a style
    whose own rule is no end card (own_no_end: Glass Briefing, Teal Dossier) - kind "endscreen", which finish always logs too"""
    if isinstance(tpl, dict) and any(k in tpl for k in _TIMING):
        tm, bad = _timing(tpl)
        tp, need = check_template({k: v for k, v in tpl.items() if k not in _TIMING}, st, t, note, channel, utpl, hand_ok, project)
        if tp is not None:
            for k, why in ([] if hand_ok else _timing_off(tp.get("type"), st, tm, note)):
                note("tparams", f"shot at {t:.1f} s: {tp.get('type')} kept - its {k} {tm.pop(k)!r} left out ({why})")
            tp.update(tm)
            if bad is not None:
                note("tparams", f"shot at {t:.1f} s: {tp.get('type')} kept - its at_word {str(bad)[:30]!r} left out ("
                                f"{'a placeholder' if isinstance(bad, str) and _PLACE.search(bad) else 'not a word'})")
        return tp, need
    typ = tpl.get("type") if isinstance(tpl, dict) else None
    why_off = switched_off(typ)
    if why_off:                                        # (2026-11-23) a device switched off - the GTA UI end screen while ENDSCREEN_ON is
        note("off", f"shot at {t:.1f} s: {typ} dropped - {why_off}")   # False: never placed on any shot, a hand edit's / an old
        return None, None                                              # plan's too (hand_ok), in every style
    if typ == END_SCREEN and own_no_end(st):           # (2026-11-26) the style's own rule: no end card - Glass Briefing,
        note("endscreen", f"shot at {t:.1f} s: {typ} dropped - this style ends without an end card (its own rule)")
        return None, None                              # Teal Dossier (own_no_end): never on its shots, a hand edit's too
    if st and isinstance(typ, str) and not hand_ok:
        try:
            from studio import motion as M
            hand = getattr(getattr(M, typ, None), "hand_only", False)
        except Exception:                              # noqa: BLE001 - (no motion module: the checks below decide)
            hand = False
        if hand:
            note("template", f"shot at {t:.1f} s: {typ} dropped - a hand-plan template (what it shows is made by hand first) - never "
                             f"in an automatic plan")
            return None, None
    if st and isinstance(typ, str) and typ in utpl:   # Video Reaper's own: params as written (hf_build passes ctx, t0, dur to
        tp = dict(tpl)                                 # every template itself - a "dur" key raised "got multiple values")
        fn = None
        try:
            import inspect
            from studio import motion as M
            fn = getattr(M, typ)
            ps = inspect.signature(fn).parameters
            gone = [k for k, p in list(ps.items())[:3] if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) and k in tp
                    and k != "type"]
        except (AttributeError, TypeError, ValueError):
            gone = []
        for k in gone:
            tp.pop(k)
        if gone:
            note("tparams", f"shot at {t:.1f} s: {typ} kept - {', '.join(gone)} left out (the renderer passes them)")
        for why in _utpl_pics(tp, fn, project, utpl):  # its pictures: a real file, or the renderer's own fill (2026-11-15)
            note("tparams", f"shot at {t:.1f} s: {typ} kept - {why}")
        from studio import gtakit as GK
        if fn is not None and not hand_ok and not GK.shipped(fn):   # (2026-11-25, bug mwux6b5c: a member card row whose items had
            why = _dry(fn, (st or {}).get("theme"), {k: v for k, v in tp.items() if k != "type"}, member=True)   # no picture -
            if why and why.startswith(("KeyError", "IndexError")):                              # KeyError 'src' - stopped the
                note("template", f"shot at {t:.1f} s: {typ} dropped - it does not build the way the renderer calls it ({why}): an "
                                 f"item without what the template reads - the whole row goes")   # render: built once here, never a
                return None, None                      # hand edit, never one the tool ships; any other error stays the renderer's)
        return tp, None
    if st and isinstance(typ, str) and st.get("user") and _style_tpl(st, typ):
        tp, why = _shared(tpl, st)                     # a shared style (Signal registers its own): only when it builds
        if tp is None:
            note("template", f"shot at {t:.1f} s: {typ} dropped - {why}")
            return None, None
        if why:
            note("tparams", f"shot at {t:.1f} s: {typ} kept - {why}")
        return tp, None
    if st and typ in BUILTIN_TPL:
        tp = {k: v for k, v in tpl.items() if k in _TPL_KEYS}
        if typ == "gauge_share":
            gv = _num(str(tp.get("value", "")).strip().rstrip("%").strip())
            if gv is None or not 0 <= gv <= 100:
                note("template", f"shot at {t:.1f} s: gauge_share dropped - its value {tp.get('value')!r} is no share of 0-100 (the "
                                 "gauge fills value %: 112 drew past its top)")
                return None, None
            tp["value"] = gv                           # ("45%" as a number: the gauge's float(value) raised on it - no render)
        if typ.startswith("cl_") and not os.path.exists(str(tp.get("img", ""))):
            tp.pop("img", None)                        # "<panel>" placeholders: the shot's own fetched panel / clip fills it
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        real = lambda x: isinstance(x, str) and os.path.isfile(x if os.path.isabs(x) else os.path.join(here, x))
        for k in ("img", "bg", "src"):                 # a "<photo of the ship>" / "media:<id>" / a file that is not there - or no
            if k in tp and not real(tp[k]):            # path at all (null, 5, a list): the renderer fills it from the shot's own
                note("tparams", f"shot at {t:.1f} s: {typ} kept - its {k} {str(tp.pop(k))[:30]!r} left out (the shot's own "   # footage
                                f"footage fills it)")  # (an item_card's "<photo>" raised OSError, "media:<id>" KeyError, img null
                #                                        a TypeError - hf_build fills only a MISSING key)
        if "imgs" in tp and tp["imgs"] != "items" and not (isinstance(tp["imgs"], list) and all(real(x) for x in tp["imgs"])):
            if typ == "teaser_strip":                  # (hf_build fills "items" with the item cards' photos)
                note("tparams", f"shot at {t:.1f} s: {typ} kept - its imgs {str(tp['imgs'])[:30]!r} -> \"items\" (the item cards' photos)")
                tp["imgs"] = "items"
            else:
                note("tparams", f"shot at {t:.1f} s: {typ} kept - its imgs {str(tp.pop('imgs'))[:30]!r} left out (not files)")
        if typ != "cl_panel":
            tp.pop("drift", None)                      # only cl_panel drifts, only cl_full pans (any other card: TypeError)
        if typ != "cl_full":
            tp.pop("pan", None)
        return tp, ("image" if typ == "item_card" else None)
    if st and isinstance(typ, str) and _style_tpl(st, typ):
        dv, why = _device(tpl, st, channel)            # a built-in style's own device (Naval Power ft_* ...): only when it builds
        if dv:
            if why:
                note("tparams", f"shot at {t:.1f} s: {typ} kept - {why}")
            return dv, None
        note("template", f"shot at {t:.1f} s: {typ} dropped - {why}")
    elif tpl:
        note("template", f"shot at {t:.1f} s: template {typ!r} dropped (not one of this style's templates)")
    return None, None


_TNUM = ("value", "number", "count", "pct", "end_year")   # the numbers a template SHOWS as a fact (never x / y / second_at / seed /
#   rank; never timeline_scrub's / year_scrub's start_year: every year around it is drawn, it is only where the ruler starts -
#   end_year is the one it highlights)
_TNOT = {"gauge_ring": ("pct",)}   # a shown key a template does not show: gauge_ring's pct only sweeps its arc (its number is value)
_CLOCK = re.compile(r"(?<![\d.:])(\d{1,2}):(\d{2})(?![\d:])")
_NUMS = re.compile(r"(?<![A-Za-z\d.])(\d[\d,]*(?:\.\d+)?)\s*([A-Za-z]+)?")


def _shown(v):
    """every number a template value shows -> [(number, its K / M / B scale or 1) | ("clock", hh, mm), ...] ([] = none): 320,
    "320", "320mm", "$7,100,000", "2,000+", "12.5 in", "7.2M" (7.2, 10**6), "9 x 16-INCH GUNS" (9 and 16), "10:37" / "06:00 AM"
    (a clock); never digits glued to a letter before them ("LiFePO4", "MK2": part of a name)"""
    if _isnum(v):
        return [(v, 1)]
    if not isinstance(v, str):
        return []
    v = re.sub(r"(?<=\d)[xX](?=\d)", " x ", v)        # "9x18-INCH GUNS": 9 and 18 (the 18 was hidden as part of a name)
    v = re.sub(r"(?i)\b(usd|eur|gbp|no\.|ca?\.|top|x)(?=\d)", r"\1 ", v)   # "USD300M", "No.3", "c.1500", "Top10", "x12": a prefix,
    #                                                   not a name - their number is read (the name rule hid it: nothing checked)
    out = [("clock", int(m.group(1)), int(m.group(2))) for m in _CLOCK.finditer(v)]
    for m in _NUMS.finditer(_CLOCK.sub(" ", v)):
        n = _num(m.group(1).rstrip(","))
        if n is not None:
            out.append((n, _KMB.get((m.group(2) or "").lower(), 1)))
    return out


def unsaid_numbers(tp, spoken):
    """the numbers an agent's template shows that the narrator does not say in that shot (spoken = spoken_numbers(...,
    spelled=True)) -> ["value '9 x 18-INCH GUNS' not said in that shot", ...]: its value / number / count / pct / end_year (pct
    not on a gauge_ring: only its arc) and the first item of each "specs" pair - every number in a text, each also read with a K /
    M / B after it or as the template's unit / suffix / label ("45" + "K TONS" = 45000 is said), by its size (-35 over "–35
    degrees"); a clock hh:mm when its hours and minutes are each said, or hhmm ("ten thirty-seven"), or hh for an hh:00 - and
    never one a spoken decimal only cuts down ("$8M" over "eight point eight million", _cut). The graphics merge drops an
    agent's template with one; finish() does not check templates (Gemini's own stay)"""
    tp = tp or {}
    scale = {_scale(tp.get(k)) for k in ("unit", "suffix", "label")} - {None}
    vals = [(k, tp[k]) for k in _TNUM if k in tp and k not in _TNOT.get(tp.get("type"), ())
            and tp[k] is not None and not isinstance(tp[k], bool)]                                # (1 == True: never "in")
    specs = tp.get("specs")                            # (a member style keeps its params as written: "specs": 5 raised here)
    vals += [(f"specs {i + 1}", x[0]) for i, x in enumerate(specs if isinstance(specs, (list, tuple)) else [])
             if isinstance(x, (list, tuple)) and x]
    sp, out = spoken(), []
    said = lambda r: any(_isclose(abs(r), abs(x)) for x in sp)
    for k, v in vals:
        for got in _shown(v):
            if got[0] == "clock":
                _, hh, mm = got
                if not ((said(hh) and said(mm)) or said(hh * 100 + mm) or (mm == 0 and said(hh))):
                    out.append(f"{k} {v!r} not said in that shot"); break
                continue
            n, sc = got
            reads = {abs(n), abs(n) * sc} | {abs(n) * f for f in scale}
            if not any(said(r) for r in reads):
                out.append(f"{k} {v!r} not said in that shot"); break
            d = _cut(reads, sp)
            if d is not None:
                out.append(f"{k} {v!r} only cuts down the {_plain(d)} said there"); break
    try:                                               # a Video Reaper designed device (the Diagram Designer, the 3D grid stage):
        des = _designed(tp)                            # its numbers live in its items (2026-11-16 review: a scene's stat 45, gauge
    except Exception as e:                             # noqa: BLE001 - 80 % and chart 60 / 70 that nobody said were kept)
        return out + [f"its items could not be read ({type(e).__name__}) - never kept on trust"]
    for where, sub in des:                             # (each read as a flat template's value: its own suffix / label words)
        out += [f"{where}: " + re.sub(r"^value ", "", x) for x in unsaid_numbers(sub, lambda: sp)]
    return out


def _designed(tp):
    """what a template the studio draws for a reaped style SHOWS that may hold a number - its own _reap_shown (studio/reapdesign.py:
    [(where, {"value", "suffix", "label"}), ...]); [] for every other template, and for a designed one while it is locked (it draws
    nothing). Read off studio.motion only as far as it is loaded (a designed template is only ever on it)"""
    M = sys.modules.get("studio.motion")
    typ = tp.get("type") if isinstance(tp, dict) else None
    f = getattr(getattr(M, typ, None), "_reap_shown", None) if M is not None and isinstance(typ, str) and typ else None
    return [(str(w), s) for w, s in (f(tp) or []) if isinstance(s, dict)] if callable(f) else []


def no_items_teaser(shots, note):
    """a template whose pictures are the item cards' photos ("imgs": "items": teaser_strip, Signal's photo_stack) goes when no shot
    has an item card: hf_build fills it with [] there - an empty dark stage over the shot's footage for its whole length (a list
    video whose item cards all found nothing: teaser_strip itself now draws nothing then)"""
    if any(isinstance(s.get("template"), dict) and s["template"].get("type") == "item_card" for s in shots):
        return
    for s in shots:
        tp_ = s.get("template")
        if isinstance(tp_, dict) and tp_.get("imgs") == "items":
            s.pop("template")
            note("template", f"shot at {float(s.get('start') or 0):.1f} s: {tp_.get('type')} dropped (its pictures are the item "
                             f"cards' photos - this video has no item card)")


_NM_REF = r'media:<[^<>\[\]{}\n]*>'                   # a "media:<...>" placeholder (its quotes are read as the words around it)
_NM_STR = r'"(?:[^"\\\n]|\\.)*"'
_NM_PAIR = re.compile(r'(?!"type")"[^"\n]*"\s*:\s*(%s|\[(?:[^\[\]{}"\n]|%s|\[(?:[^\[\]{}"\n]|%s)*\])*\])' % (_NM_STR, _NM_STR, _NM_STR))
_NM_WORD = r'(?:(?!"type")[^.;,:()\[\]{}<>\n]|\.(?=[\d.])|:(?![ \t<])|<[^<>\[\]{}\n]*>|\((?:(?!"type")[^()\[\]{}\n])*\))'
_NM_CLAUSE = re.compile(r'(?P<l>^[ \t]*(?:[-*•][ \t]+)?|[;,(]|[.:](?=[ \t]))(?P<c>[ \t]*%s*?%s(?:%s|%s)*?)'
                        r'(?P<r>[ \t]*(?:[;,)]|\.(?![\d.])|$))(?P<ws>[ \t]*)' % (_NM_WORD, _NM_REF, _NM_REF, _NM_WORD), re.M)
_NM_RANK = {",": 1, ";": 2, ":": 3, ".": 4}


def _nm_cut(m):
    """one sentence fragment with a "media:<...>" out (_NM_CLAUSE), with the weaker of the marks around it: 'a, X; b' -> 'a; b',
    'a. X, b' -> 'a. b', 'a (X) b' -> 'a b', '(a, X)' -> '(a)'; a line's own indent / bullet stay"""
    l, r, ws, c = m.group("l"), m.group("r").strip(), m.group("ws"), m.group("c")
    lk = l.strip() if l.strip() in ("(", ",", ";", ".", ":") else ""     # "" = the start of the line
    if lk == "(":
        return "\0" + ws if r == ")" else "("
    if r == ")":
        return (l if not lk else "." if lk == "." else "") + ")" + ws
    if not lk:
        return l if r else ""
    if not r:
        return "." if lk == "." else ""
    if _NM_RANK[lk] >= _NM_RANK[r]:
        end = m.string[m.end():m.end() + 1] in ("", "\n")
        return l + ("" if end else ws or c[:len(c) - len(c.lstrip(" \t"))])
    return r + ws


_NM_TYPE = re.compile(r'"type"\s*:\s*"([A-Za-z0-9_]+)"')
_NM_NAME = re.compile(r"\b[a-z][a-z0-9_]{2,60}\b")


def no_media_note(text, keep=None):
    """a shared style's planner notes without their "media:<shot id>" asks (Signal's README: "(paths may be repo-relative or
    "media:<shot id>")"): no planner knows which shot finds footage, a template with one is dropped - the notes must not ask. Any
    "media:<...>" placeholder (2026-11-15: a member's docstring asked for src2 = "media:<id>" - _style_catalog runs it through here).
    2026-11-15, 2nd review: only those words go, never a whole line or sentence - that rule cut from the sentence's start to its end,
    so a NICHE MATCH copy of Teal Dossier (a member style) lost 5 of its 13 template lines while JSON tails stayed in the prompts
    ('..],"names":[...'), and a docstring lost another parameter's words and a "2.5 s" its '.'. Now: a JSON example's "key": value
    pair that holds one goes with its comma (the example stays whole JSON, its template line stays); then the sentence fragment
    around each one left - from the mark before it to the mark after it, never past a bracket or a "type" (_nm_cut).
    keep(name) -> True = a template whose refs DO resolve (media_kept - 2026-11-15, R1 follow-up: a NICHE MATCH copy of Teal Dossier
    no longer asked for its stage cards' photos, though the plan keeps a copy's refs and the build resolves them): its asks stay - a
    pair inside its {"type": ...} (the last "type" before the pair on its line), a fragment on a line that names it - and a line
    that names no template keeps its ask while such a template asks for one. None = every ask goes"""
    t = text or ""
    keep = keep or (lambda n: False)
    named = lambda ln: _NM_TYPE.findall(ln) + [w for w in _NM_NAME.findall(ln) if keep(w)]   # (the templates a line names)
    kept_any = any(keep(x) for ln in t.split("\n") if "media:<" in ln for x in named(ln))
    line = lambda s_, a: s_[s_.rfind("\n", 0, a) + 1:(s_.find("\n", a) + 1 or len(s_) + 1) - 1]

    def stays(s_, a):                                  # a fragment's ask at a: its line names a template whose refs resolve, or
        ln = line(s_, a)                               # names none while one such template asks for one
        return any(keep(x) for x in named(ln)) or (kept_any and not _NM_TYPE.search(ln))

    def frag(m):
        return m.group(0) if stays(m.string, m.string.find("media:<", m.start("c"))) else _nm_cut(m)
    for _ in range(t.count("media:<")):                # the "key": value pairs (one at a time: each cut moves the rest)
        for m in _NM_PAIR.finditer(t):
            a, b = m.span()
            i, j = len(t[:a].rstrip()) - 1, len(t) - len(t[b:].lstrip())
            if "media:<" in m.group(1) and i >= 0 and t[i] in "{," and t[j:j + 1] in (",", "}"):   # (inside a {...}: JSON)
                own = (_NM_TYPE.findall(t, t.rfind("\n", 0, a) + 1, a) or [None])[-1]   # (the template it is a parameter of)
                if keep(own) if own else kept_any:
                    continue
                t = t[:i] + t[b:] if t[i] == "," else t[:a] + t[j + 1:] if t[j] == "," else t[:a] + t[b:]
                break
        else:
            break
    for _ in range(t.count("media:<")):                # the sentence fragments (two side by side share a mark: again)
        t2 = _NM_CLAUSE.sub(frag, t)
        if t2 == t:
            break
        t = t2
    return re.sub(r"[ \t]*\0", "", t)


def media_kept(utpl=None):
    """-> keep(name) for no_media_note: True for a template whose "media:<shot id>" values the plan keeps as written and the renderer
    resolves - a member / pack template (utpl = user_styles.template_names(): check_template's branch that keeps params as written)
    that the tool ships: a style pack's own, a member's NICHE MATCH copy of a catalog template, a wrapper of one (gtakit.shipped -
    _utpl_pics' own rule, the graphics merge's pack refs). False for a member's own template (its refs are left out while the plan
    is made: nobody knows yet which shot finds footage), a built-in or shared style's template (check_template leaves a "media:"
    picture out or drops the template) and a name studio.motion does not know. 2026-11-15, R1 follow-up"""
    if utpl is None:
        try:
            from studio import user_styles as _us
            utpl = set(_us.template_names())
        except Exception:                              # noqa: BLE001 - (no member styles here: nothing is kept)
            utpl = set()
    memo = {}

    def keep(name):
        if name not in memo:
            ok_ = False
            if name in utpl:
                try:
                    from studio import motion as M, gtakit as GK
                    fn = getattr(M, name, None)
                    ok_ = callable(fn) and GK.shipped(fn)
                except Exception:                      # noqa: BLE001
                    ok_ = False
            memo[name] = ok_
        return memo[name]
    return keep


def house_devices():
    """the devices EVERY style's planner offers whatever its own notes name (2026-11-22, the owner's yes: the GTA UI end screen in
    every style, not only GTA) - studio/gtaui/<what>.py EVERY, gathered by studio/motion_gtaui.py -> [(template, its line, doubled
    braces)]; [] when that module cannot load (a planner never breaks for it). Only the devices that are on now: one switched off
    (switched_off - its own `off` mark: the end screen while studio/gtaui/endscreen.py ENDSCREEN_ON is False) is left out, read at
    every call - [] while its switch is off, and no style's notes get it then"""
    try:
        from studio import motion_gtaui as GU
        return [(n, ln) for n, ln in GU.EVERY if not switched_off(n)]
    except Exception:                                   # noqa: BLE001
        return []


def _house_names():
    return {n for n, _ln in house_devices()}


def _house_note(notes, st=None):
    """the house devices' block for a style's notes (style_notes): the lines of the ones its notes do not name yet (a GTA style has
    the end screen in its BORROWED DEVICES list already), in the notes' own brace style - a README's single braces: _braces doubles
    the whole text then (a doubled block would reach the planner as {{"type": ...}}) - '' when none is left. Never the end screen
    (END_SCREEN) for a style whose own rule ends the video without an end card (st: own_no_end - Glass Briefing, Teal Dossier)"""
    no_end = own_no_end(st)
    rows = [ln for n, ln in house_devices() if not re.search(r"\b" + re.escape(n) + r"\b", notes)
            and not (no_end and n == END_SCREEN)]
    if not rows:
        return ""
    blk = "\n- EVERY STYLE ALSO HAS (house devices - each with its own limit):\n" + "".join(ln + "\n" for ln in rows)
    return blk.replace("{{", "{").replace("}}", "}") if re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", notes)) else blk


def style_notes(st, media=False):
    """a style's planner notes as the planners get them (braces as written): a member style's - a NICHE MATCH copy's too - without
    the "media:<shot id>" asks of its templates whose refs never resolve (no_media_note + media_kept: a copy of a pack keeps the
    pack's own asks, 2026-11-15); media=True (the counter mapping: its merge checks every ref) and a catalog style: as written.
    Notes that are there end with the house devices they do not name yet (_house_note: the GTA UI end screen, in every style since
    2026-11-22 - _style_tpl takes it for every style with notes; a style without notes offers nothing, that one neither; none while
    its switch is off - house_devices() is [] then, read at every call: the notes as written; never in a
    style whose own rule ends the video without an end card - own_no_end: Glass Briefing, Teal Dossier)"""
    notes = (st or {}).get("planner") or ""
    notes = no_media_note(notes, media_kept()) if (st or {}).get("user") and not media else notes
    blk = _house_note(notes, st) if notes.strip() else ""
    return notes.rstrip("\n") + blk if blk else notes


def number_chapters(shots, note):
    """chapter cards ("...chapter..." with a num) numbered 1, 2, 3 ... in time order on the FINAL shots: after every drop (a part's
    own count, or a card dropped by the checks, left 01, 03, 04); "07" stays two digits, a number stays a number"""
    n_ch = 0
    for s in shots:
        tp_ = s.get("template")
        if isinstance(tp_, dict) and "chapter" in str(tp_.get("type", "")) and "num" in tp_:
            n_ch += 1
            old = tp_["num"]
            new = (f"{n_ch:0{len(old)}d}" if isinstance(old, str) and old.isdigit()
                   else n_ch if isinstance(old, int) and not isinstance(old, bool) else old)
            if new != old:
                tp_["num"] = new
                note("chapter", f"chapter card at {s['start']:.1f} s: number {old!r} -> {new!r}")


def transitions(shots, st):
    """the style's cuts on the final shots: a whip-blur every whip_every cuts and into / out of every template (item cards), a
    zoom-smash on countdown points, else about every smash_every seconds (its plan keys)"""
    we = st.get("plan", {}).get("whip_every")
    if we:
        for n_, s_ in enumerate(shots[1:], 1):
            if n_ % we == 0 or s_.get("template") or shots[n_ - 1].get("template"):
                s_["transition"] = "whip"
    every = st.get("plan", {}).get("smash_every")
    if every:
        last = 0.0
        for s_ in shots[1:]:                           # (a shot edited by hand may have no overlays list)
            if any(isinstance(o, dict) and o.get("type") == "point" for o in s_.get("overlays") or []) or s_["start"] - last >= every:
                s_["transition"] = "smash"; last = s_["start"]


_LONLAT = re.compile(r"[\[(]\s*lon(?:gitude)?\s*,\s*lat(?:itude)?\b|\blon(?:gitude)?\s*,\s*lat(?:itude)?\s*[\])]", re.I)
_MAPNAME = re.compile(r"(?:^|_)(?:maps?|globe|atlas|routemap|route_?map|geo)(?:_|$)|map$")


def _examples(notes, name):
    """the JSON examples of template `name` in a style's notes: from each {"type":"<name>" to the next template's "type" or the end
    of its line (the example of THIS template only - never another one's on the same line)"""
    out = []
    for m in re.finditer(r'"type"\s*:\s*"%s"' % re.escape(name), notes or ""):
        rest = notes[m.end():]
        cut = min([len(rest)] + [i for i in (rest.find("\n"), rest.find('"type"')) if i >= 0])
        out.append(rest[:cut])
    return out


def _coord_keys(st, name, fn, pics):
    """the required "picture" parameters of template `name` that are coordinates, never pictures -> a set (only ever "center": a
    map's [lon, lat]): THIS template's own JSON example writes its center as a list of numbers or lon ("center":[lon,lat],
    "center":[-80.1,26.7]); or its doc says "center [lon" / "center (lon"; or it is a map (its name, or "map" in its doc) whose own
    line of the notes, doc or code reads lon / lat pairs - WarTech: "wt_map(lit, center, span, routes=[[(lon,lat),(lon,lat)]] ..."
    (its code reads center[0] as a longitude). A picture list ("imgs":[[path,"Name"]]) or another template's map example never
    turns one into a coordinate (2026-11-08: ea_portraits' portraits were offered as a "pure graphic"; Signal's compare_panels
    "center" picture stays "do not use")"""
    if "center" not in pics:
        return set()
    notes = (st or {}).get("planner") or ""
    doc = " ".join((getattr(fn, "__doc__", None) or "").split())
    if (any(re.search(r'"center"\s*:\s*\[\s*(?:-?\d|lon)', x) for x in _examples(notes, name))
            or re.search(r"\bcenter\s*[\[(=]\s*\[?\s*lon", doc)):
        return {"center"}
    if not (_MAPNAME.search(name) or re.search(r"\bmaps?\b", doc, re.I)):
        return set()
    lines = [ln for ln in notes.splitlines() if re.search(r"\b%s\b" % re.escape(name), ln)]
    if any(_LONLAT.search(ln) for ln in lines) or _LONLAT.search(doc):
        return {"center"}
    import inspect
    try:
        code = inspect.getsource(fn)
    except (OSError, TypeError):
        code = ""
    if re.search(r"center\s*\[\s*0\s*\][^\n]*\blon\b|\blon\b[^\n]*center\s*\[\s*0\s*\]", code):
        return {"center"}
    return set()


def _style_catalog(st, media=False):
    """the templates a shared style's notes name (_style_tpl) as 'name(param, param=default) - what it is', with how to write
    them in a shot - '' when its notes name none (built-in styles: their own notes already give the JSON). A member's style: each
    docstring without its "media:<shot id>" ask, as its notes (no_media_note - 2026-11-15: a reaped card's docstring invited src2 /
    src3 = "media:<id>" of shots that later became cards) - but a template whose refs resolve keeps it (media_kept: a NICHE MATCH
    copy of a pack's, 2026-11-15); media=True = the counter mapping, whose merge checks every ref, keeps it"""
    import inspect
    from studio import styles as _styles
    if not st.get("user") and st.get("id") in {s_["id"] for s_ in _styles.STYLES}:   # the 12 built-in styles: their own notes
        return ""                                      # already give the JSON (a style-pack / private style gets the list too)
    names = [n for n in dict.fromkeys(re.findall(r"\b[a-z][a-z0-9_]{2,40}\b", st.get("planner") or ""))
             if (_style_tpl(st, n) or n in BUILTIN_TPL) and n not in (st.get("plan") or {})]   # (money_rain: false = a plan key)
    from studio import motion as M
    rows = []
    keep = media_kept() if st.get("user") and not media and names else None   # (a template whose refs resolve keeps its ask)
    for n in names:
        try:
            fn = getattr(M, n); ps = inspect.signature(fn).parameters
        except (TypeError, ValueError, AttributeError):
            continue
        args = [k + ("" if v.default is v.empty else "=" + repr(v.default)) for k, v in ps.items()
                if k not in _AUTO_P and v.kind not in (v.VAR_POSITIONAL, v.VAR_KEYWORD)]
        doc = " ".join((fn.__doc__ or "").split())[:400]   # whole: cut at 170 the planner agents went reading the style's code
        if keep is not None and not keep(n):
            doc = no_media_note(doc).strip()
        req = {k for k, v in ps.items() if v.default is v.empty and k not in ("ctx", "t0", "dur")}
        req -= set(getattr(fn, "text_params", ()))     # (gta_guide_flow's "nodes" are labels, not Signal's node pictures)
        pics = req & _PICS
        if pics:                                       # a map's "center" [lon, lat] is a coordinate, not a picture (2026-11-08: the
            coord = _coord_keys(st, n, fn, pics)       # Flight Probe route map was "do not use" in every prompt - no map on 262 shots)
            if coord == pics:
                req, pics = req - coord, set()
        if getattr(fn, "hand_only", False):            # its pictures / its recreation clip are made by hand first (2026-11-08)
            needs = "hand plans only - do not use"
        elif n == "teaser_strip":                      # hf_build fills "items" with the photos of the video's item cards
            needs ="only in a video with item cards: write \"imgs\": \"items\" (their photos)"
        elif pics:                                     # pictures nobody can give (a "media:<id>" / a path is dropped: no planner
            needs = "needs pictures you cannot give - do not use"   # knows which shot finds footage)
        elif "src" in req:
            needs = "needs the shot's own clip"
        elif req & {"bg", "img"}:
            needs = "needs the shot's footage"
        else:
            needs = "pure graphic"
        doc += {"route_map": " (every point [x, y, \"label\"] inside 0-1920 x 0-1080 - one off the frame drops it)",
                "flag_badge": " (country = a 2-letter ISO code: \"de\", \"gb\", \"us\", \"jp\" - today's national flags only: never "
                              "for a historical state such as Nazi Germany, the USSR or Imperial Japan)",
                "donut_gauge": " (pct = a share of 0-100: a count is no pct)", "fill_gauge": " (pct = a share of 0-100)",
                "gauge_ring": " (pct = how far its ring fills, 0-100 - the number it shows is value)",
                "timeline_scrub": " (end_year = the year it lands on; start_year = where its ruler starts)"}.get(n, "")
        rows.append(f"- {n}({', '.join(args)}) [{needs}] {doc}")
    if not rows:
        return ""
    helpers = []                                       # small helpers the notes name for the parameters (Signal: atl(lon, lat) =
    for n in dict.fromkeys(re.findall(r"\b([a-z][a-z0-9_]{2,40})\s*\(", st.get("planner") or "")):   # a map pin's pixels)
        fn = getattr(M, n, None)
        try:
            if callable(fn) and list(inspect.signature(fn).parameters)[:3] != ["ctx", "t0", "dur"]:
                src = inspect.getsource(fn).strip()
                if len(src) <= 400:
                    helpers.append(src)
        except (TypeError, ValueError, OSError):
            continue
    gap = st.get("gap_s")                              # (2026-11-23, Reaper Intelligence 1b) an Animation Builder style's own rate
    rate = (f"About one every {gap} s (this style's own rate)"   # (animbuilder_rt.style: its INFO's gap_s, the same rate its header
            if isinstance(gap, int) and not isinstance(gap, bool) and 4 <= gap <= 60 else "About one every 15-25 s")   # says)
    return ("\n\nSTYLE TEMPLATES (this style's own motion graphics; add one to a shot as \"template\": {\"type\": \"<name>\", <params>}):\n"
            + "\n".join(rows) + f"\n- {rate}, where the narrator says a number, a comparison, a place, a date or a key claim;"
            " vary them. Texts 2-6 words, ONLY facts the narrator says. Never pass t0 / dur / bg / img (the renderer fills them).\n"
            "- A shot whose footage will be hard to find gets a 'pure graphic' one (it fills the screen without footage)."
            + ("\nHELPERS the notes name (work the numbers out yourself, write the results):\n" + "\n".join(helpers) if helpers else ""))


def _user_theme(theme):
    """the colours of a member's own / shared style's theme ({accent, background?}), None for the built-in themes"""
    try:
        from studio import user_styles as _us, motion as M
        if theme not in {r.get("id") for r in _us.requests()}:
            return None
        th = M.THEMES.get(theme) or {}
        return th if re.fullmatch(r"#[0-9A-Fa-f]{6}", str(th.get("accent") or "")) else None
    except Exception:
        return None


def _braces(text):
    """a planner text ready for str.format(): the built-in planners are written with doubled braces ({{"type": ...}}) - kept as
    they are; a shared style's README has single ones - doubled here. (Doubling everything again showed the model {{"type": ...}})"""
    return text if not re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", text)) else text.replace("{", "{{").replace("}", "}}")


def max_shot():
    """(Muse autopilot, 2026-12-20) RONA_MAX_SHOT: the longest shot any style may plan, s (the owner: "2-4 s max, 6 s bores the
    viewer"); RONA_HOOK_SHOT: the same inside the hook window (brain.HOOK_S). (0, 0) = the style's own lengths, as before"""
    def num(k):
        try:
            return max(0.0, float(os.environ.get(k) or 0))
        except ValueError:
            return 0.0
    return num("RONA_MAX_SHOT"), num("RONA_HOOK_SHOT")


def shot_len(st):
    """(lo, hi) seconds of a style's shot_len "lo-hi" (no style / unreadable: 4-8), capped by RONA_MAX_SHOT"""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", str((st or {}).get("shot_len") or ""))
    lo, hi = (float(m.group(1)), float(m.group(2))) if m and 0 < float(m.group(1)) <= float(m.group(2)) else (4.0, 8.0)
    cap = max_shot()[0]
    if cap:
        hi = min(hi, cap)
        lo = min(lo, max(1.5, round(cap / 2, 2)))
    return lo, hi


def limits(st):
    """(min_gap, split_over, fast) from the style's shot length: a shot starting less than min_gap after the one before is merged
    into it, a shot longer than split_over is cut in pieces. "2-4" (1.8 / 5.0) and "4-8" (2.4 / 8.2) keep the old numbers; a 1-2.5 s
    style no longer loses every shot under 2.4 s, a 6-10 s style is no longer cut at 8.2 s"""
    lo, hi = shot_len(st)
    fast = hi <= 4
    cap = max_shot()[0]
    if cap:                                           # (RONA_MAX_SHOT) cut a shot just over the cap, not at 5 / 8.2 s
        return min(2.4, round(0.9 * lo, 2)), round(cap + 0.5, 2), fast
    return min(2.4, round(0.9 * lo, 2)), (5.0 if fast else max(8.2, round(hi + 0.2, 2))), fast


def bal_run(bal):
    """THE BALANCE's longest run of non-clip shots: RUN_IMG at the image-led end, RUN_CLIP otherwise (studio/brain.py)"""
    from studio import brain as _B
    return _B.RUN_IMG if (bal or {}).get("led") == "image" else _B.RUN_CLIP


def balance_prompt(bal):
    """THE BALANCE's block for the planners' brief (bal: studio.brain.balance's decision) - no braces left (PROMPT is .format()ed)"""
    share = int(round(100.0 * float(bal["clips"]) / max(1, int(bal["shots"]))))
    led = _BAL_IMG.format(run=bal_run(bal)) if bal.get("led") == "image" else _BAL_CLIP
    return BALANCE_BLOCK.format(clips=int(bal["clips"]), shots=int(bal["shots"]), share=share, led=led)


def _base_prompt(subject, st=None, topic=False, image_first=False, lang="en", bal=None):
    """PROMPT for this video: the SUBJECT LOCK and the subject lines only when there is a subject (a failed subject call used to
    plan "the topic": 315 of a battleship video's 633 queries searched for it), the style's own shot length; topic=True (a topic
    explainer, topic_share) = the TOPIC lock instead: each line searches what it names; image_first=True (the plan flag) = the
    image-first mix (stills up to IMAGE_RUN in a row) instead of "never two non-video shots in a row"; lang = the transcript's
    language (studio.vlang): not English = "must_show_en" asked too (MS_EN_RULE, 2026-11-16) - an English prompt as before. bal =
    THE BALANCE's decision (studio/brain.py, its switch on): its clip count instead of the mix line, "clip_need" on every shot and
    its BALANCE block (balance_prompt) - None: the prompt as before, byte for byte"""
    lo, hi = shot_len(st)
    p = PROMPT.replace(_LEN, f"Aim for {lo:g}-{hi:g} seconds per shot")
    from studio import gate as _g
    if _g.foreign(lang):
        p = p.replace(_MS_EX, _MS_EX + _MS_EN_EX, 1).replace(_MS_END, _MS_END + MS_EN_RULE + "\n", 1)
    if bal:
        share = int(round(100.0 * float(bal["clips"]) / max(1, int(bal["shots"]))))
        p = (p.replace(_MIX, _MIX_BAL.format(share=share, clips=int(bal["clips"]), shots=int(bal["shots"]), run=bal_run(bal)))
             .replace(_KIND_FMT, _KIND_FMT + '"clip_need":"<what its line is: THE BALANCE below>",', 1)
             .replace("\nOVERLAY RULES", "\n" + balance_prompt(bal) + "\nOVERLAY RULES", 1))
    elif image_first:
        p = p.replace(_MIX, _MIX_IMG).replace("\nOVERLAY RULES", "\n" + IMAGE_FIRST + "\nOVERLAY RULES", 1)
    if not subject:
        p = p.replace(_LOCK, "").replace(_EX, "").replace(_SUBJ, "")
    elif topic:
        p = p.replace(_LOCK, _TOPIC_LOCK).replace(_EX, "")
    return p


def topic_share(subject, sents):
    """the share of the voice-over's sentences that say the subject's distinctive word (1.0 = no subject / nothing to say) - or
    say it back by its head (gap 33, subjectpool.says_back: the Panama Canal said "Panama" in 13 % of its sentences and "the
    canal was / the canal's" in 22 % more - a topic explainer that cut "Panama" out of 22 searches). The sentences are read as one
    voice-over: "the bridge" right after "the Tacoma Narrows Bridge" is Tacoma's (subjectpool.says_back - a bridge-failure
    explainer about the Golden Gate Bridge went from 4 % to 17 %)"""
    from studio import subjectpool as _sp
    sw = _sp.subject_word(subject) if subject else ""
    if not sw or not sents:
        return 1.0
    toks, own = [], []
    for k, s in enumerate(sents):
        for x in str(s["text"]).split():
            toks.append(x); own.append(k)
    back = {own[i] for i in _sp.says_back(subject, toks)}
    return sum(sw in s["text"].lower() or k in back for k, s in enumerate(sents)) / len(sents)


_PERIOD = re.compile(r"\b(1[5-9]\d\ds?|20[0-3]\d|\d0s|archiv\w*|newsreel|historic\w*|vintage|period|wwi+|ww ?[12]|world war|"
                     r"war ?time|cold war|soviet|nazi|imperial)\b", re.I)


GENERIC_MAX = 0.35       # video queries with no name and no number above this share: the plan is weak (test 10: 54 %; tests 5-9: 1-17 %)
GENERIC_PART_MAX = 0.5   # ... or a single Gemini part this generic
WEAK_MODELS = ("lite",)  # a part written by a model whose name holds one of these (test 10: gemini-3.1-flash-lite, the only model left)


def generic_query(q):
    """a search with no capital and no digit names nothing: "soldiers captured", "plane crash in woods" (vs "B-29 gun turret")"""
    return bool(q) and not re.search(r"[A-Z0-9]", q)


def plan_quality(shots, models=None, part_starts=None):
    """the plan check, BEFORE the fetch spends hours on it (test 10: 176 of 190 first-pass misses, 126 cards in the end): the share
    of video shots whose first search is generic, overall and per Gemini part, and the parts a weak model wrote -> {"generic",
    "parts": [{"part", "model", "generic", "shots"}], "weak": [reasons], "verdict": "ok" | "weak"}"""
    vids = [s for s in shots if s.get("kind") == "video" and s.get("queries")]
    share = lambda ss: round(sum(generic_query(s["queries"][0]) for s in ss) / len(ss), 2) if ss else 0.0
    q = {"generic": share(vids), "parts": [], "weak": []}
    bounds = list(part_starts or [0.0]) + [1e9]
    for k in range(len(bounds) - 1):
        ss = [s for s in vids if bounds[k] - 1e-6 <= float(s.get("start", 0)) < bounds[k + 1] - 1e-6]
        m = (models or [None] * (len(bounds) - 1))[k] if models and k < len(models) else None
        q["parts"].append({"part": k + 1, "model": m, "generic": share(ss), "shots": len(ss)})
    if q["generic"] > GENERIC_MAX:
        q["weak"].append(f"{q['generic']:.0%} of the video searches name nothing (no name, no number) - over {GENERIC_MAX:.0%}")
    for p in q["parts"]:
        if p["shots"] >= 5 and p["generic"] > GENERIC_PART_MAX and len(q["parts"]) > 1:
            q["weak"].append(f"part {p['part']}: {p['generic']:.0%} generic searches")
        if p["model"] and any(w in p["model"] for w in WEAK_MODELS):
            q["weak"].append(f"part {p['part']} was written by {p['model']} (a small model: the big ones did not answer)")
    q["verdict"] = "weak" if q["weak"] else "ok"
    return q


def anchor_archive(shots, words):
    """an ARCHIVE plan: every video query with no year, decade or period word gets "<decade>s archival footage" (the decade of the
    years the voice-over says most) -> how many changed. Test 10 (B-29 -> Sputnik, 1937-1957): a plan made before the archive
    check ("damaged bomber flying", "soldiers captured", "plane crash in woods") found Ukraine-war prisoners, firefighting planes
    and a hiker - 176 of 190 shots missed. A query that names a year / war / the era already stays as it is."""
    from studio import subjectpool as _sp
    ys = [y for y in _sp._all_years(words or []) if y < 2000]   # (spelled-out years too: "nineteen thirty-two")
    if not ys:
        return 0
    from collections import Counter
    dec = Counter(y // 10 * 10 for y in ys).most_common(1)[0][0]
    n = 0
    for s in shots:
        if s.get("kind") != "video":
            continue
        qs = []
        for q in s.get("queries") or []:
            if q and not _PERIOD.search(q):
                q, n = f"{q} {dec}s archival footage", n + 1
            qs.append(q)
        s["queries"] = qs
    return n


from studio.queryclean import clean_query, search_from, fix_typos as _fix_typos   # (narration-like searches -> searches)


def _names_thing(text):
    """a search / must_show clause names a thing: a capital after its first word, or a digit ("Toin University campus and
    research lab", "B-29 1944") - not "Gas turbines wind farms feeding campus" / "eight colossal structures rise red dirt" """
    ws = str(text or "").split()
    return bool(re.search(r"\d", str(text or ""))) or any(w[:1].isupper() for w in ws[1:])


def _other_name(q, subj):
    """gap 33: the places of a search's subject words that sit inside ANOTHER name -> a set of word indexes: a capitalised subject
    word right next to a capitalised word that is not one (or across of / and / &: subjectpool.NAME_JOIN) - "Panama City",
    "Isthmus of Panama", "Chagres River Panama", "Ferdinand de Lesseps Suez Canal". The subject's whole phrase is the subject
    itself, glued on ("Perovskite solar Sharp Corporation", "SS Ancon 1914 Panama Canal" - a one-word subject is always its whole
    phrase): never another name. (Every topic plan read - Panama, Stargate Abilene, Ediacaran biota - glued the whole phrase; a
    lone subject word next to a capital was a place)"""
    from studio.subjectpool import NAME_JOIN, _nw
    toks = [_nw(x) for x in str(q or "").split()]
    low, n = [t.lower() for t in toks], len(subj)
    cap = lambda k: 0 <= k < len(toks) and toks[k][:1].isalpha() and toks[k][:1].isupper() and low[k] not in subj
    whole = {k for j in range(len(toks) - n + 1) if low[j:j + n] == subj for k in range(j, j + n)}
    out = set()
    for k, t in enumerate(toks):
        if low[k] not in subj or k in whole or not t[:1].isupper():
            continue
        for d in (-1, 1):
            j = k + d + (d if 0 <= k + d < len(toks) and low[k + d] in NAME_JOIN else 0)
            if cap(j):
                out.add(k)
    return out


def unlock_queries(shots, words, subject, log=print):
    """a topic explainer: the subject's own word out of the searches of every shot whose spoken words do not say it (Gemini still
    glues it on now and then) - "Perovskite solar Sharp Corporation" -> "Sharp Corporation". -> the number of shots changed.
    Member report 2026-11-10 ("Stargate Abilene"): it took EVERY word of the subject phrase out, so the lines that SAY Abilene
    lost it - "Abilene Texas drone footage" -> "Texas drone footage" (Sam Rayburn Lake, Austin, Houston), "Abilene Texas historic
    downtown" -> "Texas historic downtown" (Amarillo), "Texas and Pacific Railway Abilene" -> Baird's depot - and a short rest
    became the must_show clause ("Stargate Abilene gas turbines" -> "Gas turbines wind farms feeding campus": nothing found). Now
    a subject word spoken over the shot, or the video's SETTING (a word of the subject the voice-over says as a place on its own:
    subjectpool.setting_words), stays; a must_show clause takes a short rest's place only when it names a thing (_names_thing);
    every rewrite is printed before -> after. Gap 33 (the Panama Canal, 2026-11-13): a line that says the subject back by its
    head ("The canal finally opened": subjectpool.says_back, read in the whole voice-over) says the subject, and a subject word
    inside ANOTHER name of a search stays (_other_name) - "Panama City bridge ship drone" had become "City bridge ship drone"."""
    from studio import subjectpool as _sp
    sw = _sp.subject_word(subject)
    subj = [w.lower() for w in subject.split()]
    if not sw:
        return 0
    W = words or []
    text = " ".join([str(s.get("must_show") or "") for s in shots] + [q for s in shots for q in (s.get("queries") or [])])
    keep = _sp.setting_words(subject, W, text, " | ".join(str(s.get("must_show") or "") for s in shots))
    toks, own = [], []
    for k, w in enumerate(W):
        for x in str(w.get("w") or "").split():
            toks.append(x); own.append(k)
    # (gap 33: "The canal finally opened" says the Panama Canal - read in the whole voice-over: a split piece ending "...the
    # marine" said no Mercury Marine when the next one starts "life of the lake", and "the bridge" after another bridge is that one)
    back_s = [float(W[own[i]].get("s") or 0) for i in _sp.says_back(subject, toks)]
    n = 0
    for i, s in enumerate(shots):
        end = shots[i + 1]["start"] if i + 1 < len(shots) else 1e9
        said = " ".join(w["w"] for w in W if s["start"] - 0.3 <= w["s"] < end).lower()
        back = any(s["start"] - 0.3 <= t < end for t in back_s)
        # (2026-11-16, the review of bug mwf3kh6m: a non-English plan's English caption - its must_show is the title card in the
        # video's language: "Campus de l université de Toin" replaced its English searches)
        ms = str(s.get("must_show_en") or s.get("must_show") or "")
        if sw in said or back or sw in ms.lower() or not s.get("queries"):
            continue
        said_w = set(re.findall(r"\w+", said))           # ("Abilene's" says abilene)
        drop = {w for w in subj if w not in keep and w not in said_w}   # (the setting / a subject word said here: kept)
        if not drop:
            continue
        # what the line needs on screen, as a search: its must_show ("Molten silicon processing furnace", "Oil tanker ship
        # travelling across ocean") - "Perovskite solar silicon melting furnace" found perovskite cells; a page / article
        # must_show ("Wikipedia article on ...") is no search. Its best clause, not its first 5 words (test 12: "Petrol engine,
        # then an electric bike charging" searched "Petrol engine then an electric" and found nothing in 8 tries)
        alt = search_from(ms) if ms and not re.search(r"(?i)wikipedia|article|page|website", ms) else ""
        alt = alt if _names_thing(alt) else ""          # (a clause that names nothing never replaces the planner's search)
        qs = []
        for q in s["queries"]:
            keep_k = _other_name(q, subj)                # (gap 33: "Panama City" stays whole - never "City bridge ship drone")
            rest = " ".join(x for k, x in enumerate(q.split()) if x.lower() not in drop or k in keep_k)
            if rest == q:
                qs.append(q)                            # (a search without the subject: as it is)
                continue
            # a 3+ word rest that names something stays ("Sharp solar factory 2007"); a short one hits namesakes - test 7's "Toin
            # University" found a football match, "Yokohama lab" the Gundam Factory, "2009 paper" the Paper Dome - so the
            # must_show takes its place ("Toin University campus and research lab")
            named = any(x[:1].isupper() or any(c.isdigit() for c in x) for x in rest.split())
            qs.append(rest if len(rest.split()) >= 3 and named else (alt or rest if len(rest.split()) >= 2 else q))
        if qs != s["queries"]:
            log(f"[plan] topic explainer: shot at {float(s.get('start', 0)):.1f} s: {' | '.join(s['queries'])} -> "
                f"{' | '.join(dict.fromkeys(qs))}")
            s["queries"] = list(dict.fromkeys(qs)); n += 1
    if n:
        log(f"[plan] topic explainer: '{subject}' taken out of the searches of {n} shots that do not talk about it"
            + (f" ('{', '.join(sorted(keep))}' kept: the video's setting)" if keep else ""))
    return n


# lines no camera ever filmed: studio.subjectpool's vocabulary, re-exported here (footage round 3, gap 32 - fetch / review read it
# there: this module imports google.genai at load)
from studio.subjectpool import NOFILM_ANIMAL, NOFILM_DEEP, NOFILM_OK, nofilm_reason  # noqa: E402,F401


def plan_nofilm(shots, words, com=False, log=print):
    """footage round 3, gap 32 (the C2 shark case: "megalodon" searches found only namesakes, games and today's sharks, so the line
    went miss -> empty redo shot -> card): every video / image shot whose line no camera ever filmed - an extinct animal said over
    it or named by its must_show, deep time said over it (subjectpool.nofilm_reason) - is planned as such:
    - plan "nofilm" = the reason: an AI-image candidate ("ai": true unless the planner said no - used only when the member turned AI
      images on, aibroll, inside its few / some level) and fetch's title rules keep its fossil / reconstruction words
    - an extinct animal: "nofilm_name" - fetch never takes a closest refused clip, a subject film's take or a pool photo that does
      not name it (a living animal's), the review routes its HARD miss to `review hardmiss` (no redo of the same searches - critic
      C: a soft one keeps the redo) and tells its reviewers a fossil / reconstruction / drawing is right (RULES_NOFILM); its fossil /
      reconstruction searches first when the planner wrote none (fetch searches only those on it), and an image shot when both
      shots around it are videos (never two non-video shots in a row). An animal found in the spoken line only counts when the
      planner's must_show or a search names an extinct animal too ("Sharks survived the asteroid that wiped out the dinosaurs" under
      great-white searches: a living shark's line). Deep time keeps its searches, its kind, its subject films, its closest clip and
      its redo: a canyon cut 6 million years ago is filmed today, the Ediacaran biota's fossils too, Snowball Earth has animations
    Never in a commentary video (a film's dinosaurs ARE filmed), never a screenshot or a template shot; a split piece is judged by
    its own words (its must_show is its parent's). finish runs it before apply_list / anchor_archive (a list's entry name only
    prefixes the fossil searches) -> the ids marked"""
    if com:
        return []
    W = words or []
    out = []
    for i, s in enumerate(shots):
        if s.get("kind") not in ("video", "image") or s.get("template") or s.get("url"):
            continue
        end = shots[i + 1]["start"] if i + 1 < len(shots) else 1e9
        said = " ".join(str(w.get("w", "")) for w in W if s["start"] - 0.3 <= w["s"] < end)
        cap = str(s.get("must_show_en") or s.get("must_show") or "")   # (2026-11-16 review: a non-English plan's English caption -
        why, name = nofilm_reason(said, "" if s.get("ms_parent") else cap)   # 'Un mégalodon chasse une baleine' named none)
        # (gap 32: an animal only named in passing - "Sharks survived the asteroid that wiped out the dinosaurs", "banks are
        # dinosaurs" - is no extinct-animal line when the planner's own reading of the shot, its must_show and searches, names
        # none: a living shark's searches gave way to "Dinosaur fossil" ones, its subject films and its redo went. Deep time alone)
        if name and not any(NOFILM_ANIMAL.search(t) for t in [cap] + [str(q) for q in s.get("queries") or []]):
            m = NOFILM_DEEP.search(said)
            why, name = (f"deep time ({' '.join(m.group(0).lower().split())})", "") if m else ("", "")
        if not why:
            continue
        s["nofilm"] = why
        s.setdefault("ai", True)
        if name:
            s["nofilm_name"] = name
            qs = list(s.get("queries") or [])
            if not any(NOFILM_OK.search(q) for q in qs):
                cap = name[:1].upper() + name[1:]          # (a capital: a named search to plan_quality, never a "generic" one)
                s["queries"] = list(dict.fromkeys([f"{cap} fossil", f"{cap} fossil museum reconstruction"] + qs[:1]))
            near = [shots[k].get("kind") for k in (i - 1, i + 1) if 0 <= k < len(shots)]
            if s["kind"] == "video" and near == ["video", "video"]:
                s["kind"] = "image"                         # (its fossil / reconstruction photos: Commons first)
        out.append(s["id"])
    if out:
        log(f"[plan] {len(out)} line(s) no camera filmed (an extinct animal / deep time) - shot(s) {','.join(map(str, out))}: "
            f"an AI-image candidate (only with AI images on); an extinct animal's: fossil photos and reconstructions first, a hard "
            f"miss goes to the hard-miss step (a real moment, a style device, a card) - never a search for the living animal")
    return out


def scenes_on(st):
    """Reaper scenes (RI phase 3) in this plan: the scenes unlocked (scenes.UNLOCKED; a tester: RONA_REAPER_SCENES_UNLOCK=1) AND a
    COMPOSED style (Rona Studio's own: an Animation Builder style whose request says "composed" - never a shipped catalog style nor
    a member's own hand-made builder style) - or a style a tester names (RONA_REAPER_SCENES_STYLES, a comma list of style ids). Off:
    every prompt and plan byte for byte as before"""
    sid = str((st or {}).get("id") or "")
    if not sid:
        return False
    try:
        from studio import scenes as SCN
        if not SCN.unlocked():
            return False
    except Exception:                                    # noqa: BLE001
        return False
    if sid in {x.strip() for x in os.environ.get("RONA_REAPER_SCENES_STYLES", "").split(",") if x.strip()}:
        return True
    try:
        from studio import animbuilder as _AB
        r = _AB._req(sid) if _AB.ID_RX.match(sid) else None
        return bool(_AB._is_builder(r) and (r.get("anim_builder") or {}).get("composed"))
    except Exception:                                    # noqa: BLE001 - (no builder style: a shipped one)
        return False


def _memory_note(ml):
    """(2026-11-27 review) prepare()'s [plan] line for the scene memory's block (scenemem.planner_block): it names only the sources
    whose line went in - with the member's sharing off only this PC's YOUR EDITS line is fed (never "the community" then), with
    nothing counted here yet only the community's MEMBERS KEEP line. Every fed line starts with its own fixed header (_line_ok)"""
    two = "\n" in ml
    who = (["this member's edits"] if "YOUR EDITS (" in ml else []) + (["the community"] if "MEMBERS KEEP (" in ml else [])
    return ("[plan] Reaper scenes: the scene memory's " + ("lines" if two else "line") + " (what " + " and ".join(who) + " kept) "
            + ("are" if two else "is") + " in the plan prompt - a hint")


def prepare(slug, style=None, subject=None, log=print, allow=()):
    """everything the planner needs before it plans - words, sentences, the subject, the style, the commentary decision, the
    prompt (a str.format() template: k, n, lines, subject) and the shot-length limits. subject=None asks Gemini for it (make_plan);
    the planner agents' split (studio.plan_agents) passes it - no Gemini call. allow: joblock.guard_plan's allowed lock holders."""
    from studio import joblock; joblock.guard_plan(slug, "re-plan", allow=allow)   # never re-plan while footage downloads (lost downloads)
    root = os.path.join("projects", slug)
    wd = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    sents = sentences(wd["words"])
    client, full = None, ""
    if subject is None:
        client = _client()
        SUBJECT_FULL["s"] = ""                         # (gap 14(e): never an earlier project's answer)
        subject = detect_subject(client, sents, log)
        full = SUBJECT_FULL["s"]
    subject = (subject or "").strip()
    if not subject:
        log("[plan] no single subject: the queries name what each line names (no subject lock)")
    from studio import styles as _styles
    st = _styles.get(style) if style else None                  # chosen editing style (studio/styles.py)
    from studio import commentary as _cm               # movie / comic / anime / game explainer: queries name the real work
    try:                                               # a decision already made (Claude / the member: plan.json "commentary"
        old = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))   # without "commentary_by", `studio.commentary
    except Exception:                                  # <slug> on|off`), the request or this catalog style wins; an earlier
        old = {}                                       # answer of this planner does not (it is made again for this script / style)
    prev = {"commentary": old["commentary"]} if isinstance(old.get("commentary"), bool) and not old.get("commentary_by") else {}
    com, com_why, com_by = _cm.who(slug, {**prev, "style": st and st.get("id")})
    if com is None:                                    # else the guess (conservative: studio.commentary docstring)
        com, com_why = _cm.detect(subject, " ".join(s["text"] for s in sents), st and st.get("id"))
        com_by = "guess"
    log(f"[plan] commentary video ({com_why}): queries name the exact work + character, all licences, no stock" if com
        else f"[plan] not a commentary video ({com_why})")
    planner = _braces(style_notes(st))                 # a reaped style's notes can hold {"type": ...}; its media asks: style_notes
    cat = _style_catalog(st) if st else ""             # its templates' real parameters: the model can't read the docstrings the notes point to
    planner += _braces(cat) if cat else ""
    planner += _template_rule(st)                      # every template's at_word + the style's own timing (2026-11-15 review)
    from studio import subjectpool as _sp
    arch = not com and _sp.era(wd["words"], old if isinstance(old.get("archive"), bool) else None) == "archive"
    if arch:
        ys = _sp.years(wd["words"])
        log(f"[plan] archive video (years said: {min(ys)}-{max(ys)}): real photos + period film, no modern stock")
    share = topic_share(subject, sents)
    topic = bool(subject) and not com and not arch and share < TOPIC_SHARE
    if topic:
        log(f"[plan] topic explainer: '{subject}' is said in {share:.0%} of the sentences - each line searches what it names")
    try:                                               # (the request's own choice: the HOME form's image-first tick)
        with open(os.path.join(root, "job.json"), encoding="utf-8") as fh:
            jall = json.load(fh) or {}
        jopts = jall.get("options") or {}
    except (OSError, ValueError, AttributeError):
        jall, jopts = {}, {}
    bal = balance_of(slug, jall, com, log)             # (2026-12-02) THE BALANCE, its switch on (studio/brain.py): the clip count
    if bal:                                            #  replaces more photos - the member's own word on them is in it already
        img1 = False
    else:
        img1 = image_first(st, old, jopts if isinstance(jopts, dict) else {}, slug=slug,     # (2026-12-01: never chosen = the brain
                           job=jall if isinstance(jall, dict) else {}, com=com, log=log)      #  asks, studio/brain.py - a long video: on)
    from studio import vlang as _vl
    lang = _vl.video_lang(wd)                          # the transcript's language (2026-11-16, bug mwf3kh6m): not English = the
    #                                                    planners write must_show_en too (MS_EN_RULE), finish keeps it
    if img1:
        log(f"[plan] image-first: about half the shots are stills (photos / pages), up to {IMAGE_RUN} in a row; clips where motion is the point")
    prompt = (_base_prompt(subject, st, topic, img1, lang, bal=bal) + (chr(10) + planner if planner else "") + (COMMENTARY if com else "")
              + (_braces(ARCHIVE.replace("{era}", f"the {min(_sp.years(wd['words'])) // 10 * 10}s")) if arch else ""))
    scn = scenes_on(st)
    if scn:                                            # (RI phase 3 SC2: a composed style draws its own scenes - the block
        from studio import scenes as _scn              #  after the style's own lines; off: the prompt as before)
        prompt += _braces(_scn.spec_text())
        log("[plan] Reaper scenes: this style draws its own scenes on the number / quote lines (BETA, unlocked here)")
        try:                                           # (2026-11-27) the scene memory READ back: what this PC's edits kept and
            from studio import scenemem as _SM         #  what members keep - one line each, frozen per video (a hint; off or
            _ml = _SM.planner_block(slug, root)              #  nothing counted yet: the prompt as before)
        except Exception:                              # noqa: BLE001 - the memory never stops a plan
            _ml = ""
        if _ml:
            prompt += _braces("\n" + _ml + "\n")
            log(_memory_note(_ml))                     # (only the sources whose line went in: sharing off - never the community)
    min_gap, split_over, fast = limits(st)
    if st:
        log(f"[plan] style: {st['name']} ({st['niche']})")
        from studio import plan_agents as PA           # (plan_agents imports this module: here at call time)
        tw = PA.tpl_warning(st)
        if tw:                                         # (2026-11-22: its planner names none of its own templates - said, never silent)
            log(tw)
    dn = drawn_note(st, slug, com and com_by != "guess", style)   # (2026-11-15) a member's style from a drawn channel: said before planning
    if dn:
        log(dn)
    return {"slug": slug, "root": root, "wd": wd, "sents": sents, "starts": [s["s"] for s in sents], "subject": subject, "st": st,
            "com": com, "com_why": com_why, "com_by": com_by, "prompt": prompt, "min_gap": min_gap, "split_over": split_over,
            "fast": fast, "client": client, "archive": arch, "topic": topic, "image_first": img1, "lang": lang,
            "subject_full": full_subject(subject, full), "scenes": scn,   # (subject_full: the agents' merge sets it from meta.json)
            **({"balance": bal} if bal else {})}       # (THE BALANCE: finish's balance_pass - only with its switch on)


def _template_rule(st):
    """the at_word rule (plan_agents.TPL_WORD) and the style's STYLE TIMING line (plan_agents.timing_note) for Gemini's prompt, when
    the style has templates - '' otherwise. 2026-11-15 review: Gemini's plan, the only plan of an Autopilot video, never asked a
    template for its word - each came on with its shot, seconds early (the planner agents' brief has it too; their own prompt says
    the rule once, above it)"""
    if not st:
        return ""
    from studio import plan_agents as PA               # (plan_agents imports this module: here at call time)
    if not PA.style_templates(st):
        return ""
    tn = PA.timing_note(st)
    return "\n" + PA.TPL_WORD + ("\n" + tn if tn else "")


def drawn_note(st, slug, com=False, sid=None):
    """(2026-11-15: a member's video in a style reaped from a vector explainer channel came out with stock footage in every scene) a
    member's style whose research says its channel is drawn, the member's choice not saved yet -> the one [plan] line that sends
    Claude to app.status show's DRAWN STYLE block (ask the member once); a style that IS a drawn look -> the line that says the video
    is built in it; "" otherwise - it never stops a plan. The 2026-11-15 review: the SAME answer as app.status show (studio.reapchannel
    drawn_style - never the '3d render' number, never a decided commentary video (com), never a channel kept with --commentary /
    --filmed); sid = the requested style id (a drawn look is no catalog style: styles.get gives None for it). 2026-11-15, Rona's
    default 4: "ask" / "chosen" end with app.status's look line (the look made / being made, else `python -m app.reaper drawn <style>`,
    which copies the style's windows - never the pick of a new request while they are on disk)"""
    sid = sid or ((st or {}).get("id") if (st or {}).get("user") else None)
    if not sid:
        return ""
    try:
        from studio import reapchannel as _rc
        case, _d, r = _rc.drawn_style(sid, com)
    except Exception:                                  # noqa: BLE001
        return ""
    nm = (st or {}).get("name") or r.get("name") or sid
    if case == "look":
        return (f"[plan] DRAWN LOOK: {nm} is a drawn channel's look, not a catalog style - this video is BUILT in it, not by this "
                f"planner: python -m app.status show {slug} says how")
    look = ""
    if case in ("ask", "chosen"):                      # (2026-11-15, Rona's default 4) the same look line as app.status's block: the
        with contextlib.suppress(Exception):           # look made / being made, else the one command that makes it - `drawn <style>`
            from app import status as _st              # copies the style's windows, the pick of a new request only without them
            look = "; " + _st._drawn_look_of(sid, r)
    if case == "chosen":                               # (2026-11-15 check) the member chose its drawn look (app.reaper drawn --look)
        return (f"[plan] DRAWN STYLE: the member chose {nm}'s drawn look - this video is BUILT in it, not by this planner: python -m "
                f"app.status show {slug} says how{look}")
    if case != "ask":
        return ""
    return (f"[plan] DRAWN STYLE: {nm} comes from a drawn channel - stock footage in every scene would never look like it: python -m "
            f"app.status show {slug} says what to ask the member once (its drawn look, or python -m app.reaper drawn {sid} --keep){look}")


def image_first(st, old=None, opts=None, slug=None, job=None, com=None, log=None):
    """the image-first plan flag (style-agnostic, OFF by default): the REQUEST's choice first - options.image_first, the HOME form's
    tick, offered for every style but GTA 6, Viet Documentary and the commentary styles (studio.styles.image_first_ok - Rona
    2026-11-14 "opt-in per request", 11-16 "they can tick it on or off"; Smart finder stage 5.2); the member's "off" (false: app.status
    image-first <slug> off) wins over everything -, then the style's "plan" ("image_first": true), then plan.json (Claude / the member
    set it) - a re-plan keeps it. Never chosen (no key) + slug: THE BRAIN asks (studio/brain.py, 2026-12-01 - the owner's yes: a long
    video gets more photos by itself; com = this plan's commentary decision) and records its ON in job.json (image_first_by "brain")"""
    v = (opts or {}).get("image_first")
    if v is False:
        return False
    if slug:                                           # (2026-12-04) THE MIX on footage for this video (its own, the member's saved
        try:                                           #  one, the studio's default): never more photos - studio/mix.py
            from studio import mix as _MX
            jj = job if isinstance(job, dict) and job else {"options": opts or {}}
            if _MX.state(jj, _MX.proj_of(os.path.join("projects", slug)))["footage"]:
                return False
        except Exception:                              # noqa: BLE001 - the mix never stops a plan: as before
            pass
    if v is True:
        from studio import styles as _S
        if st is None or _S.image_first_ok(st.get("id"), st):
            return True
    if isinstance(((st or {}).get("plan") or {}).get("image_first"), bool):
        return st["plan"]["image_first"]
    if isinstance(old, dict) and old.get("image_first") is True:
        return True
    if slug and v is None:
        try:
            from studio import brain as _B
            return bool(_B.image_first(slug, job, com=com, record=True, say=log,
                                       root=os.path.join("projects", slug))["on"])
        except Exception:                              # noqa: BLE001 - the brain never stops a plan: off, as before
            return False
    return False


def balance_of(slug, job, com=None, log=print):
    """THE BALANCE's decision for this plan (studio/brain.py): its switch on - or THE MIX for this request, studio/mix.py - and the
    balance applies to this video -> the decision
    (recorded in job.json and said in ONE [brain] line - once per video: a re-plan reads the record back), else None (the plan as
    before). Never what stops a plan"""
    if not slug:
        return None
    try:
        from studio import brain as _B
        if not _B.mix_on(job if isinstance(job, dict) else {}, os.path.join("projects", slug)):
            return None
        b = _B.balance(slug, job if isinstance(job, dict) else {}, com=com, record=True, say=log,
                       root=os.path.join("projects", slug))
        return b if b.get("on") else None
    except Exception:                                  # noqa: BLE001 - the balance never stops a plan: the plan as before
        return None


RULES_HEAD = ("THE MEMBER'S RULES (their own words - they beat the style above; the shot rules, the JSON format and never inventing "
              "a fact still hold):")


def known_template(name, utpl=()):
    """(2026-11-23, Reaper Intelligence) a template name some plan can hold: a built-in template (BUILTIN_TPL), a member's / pack
    style's own (utpl = user_styles.template_names()) or a studio.motion template function (ctx, t0, dur, ...) - a typo is none
    (the member's never-line on it is noted "unknown": done never calls it applied)"""
    if not isinstance(name, str) or not name:
        return False
    if name in BUILTIN_TPL or name in (utpl or ()):
        return True
    try:
        import inspect
        from studio import motion as M
        fn = getattr(M, name, None)
        return callable(fn) and list(inspect.signature(fn).parameters)[:3] == ["ctx", "t0", "dur"]
    except Exception:                                  # noqa: BLE001 - (cannot tell: never called unknown)
        return True


def member_extra(slug, root=None, log=print):
    """(2026-11-23, Reaper Intelligence 1a) what Gemini's prompt gets AFTER its .format(): the member's rules (plan_agents._rules -
    the page's old pre-filled default counts as none) under RULES_HEAD, then their remembered taste (studio.taste, kind "plan").
    "" with neither: the prompt stays byte for byte and the part cache valid. Added after the format, so a brace in the member's
    words never breaks it; never in prepare() (the planner agents embed P["prompt"] and have their own rules section). Each part
    in its own try: a broken job.json / taste.json never stops the plan. The log names counts only, never the member's words"""
    root = root or os.path.join("projects", slug)
    try:
        from studio import plan_agents as PA           # (plan_agents imports this module: here at call time)
        with open(os.path.join(root, "job.json"), encoding="utf-8") as fh:
            j = json.load(fh)
        rules = PA._rules(j if isinstance(j, dict) else {})
    except Exception:                                  # noqa: BLE001 - (no job.json / a broken one: no rules)
        rules = ""
    try:
        from studio import taste as _taste
        tb = _taste.block(slug, "plan", root=root)
    except Exception:                                  # noqa: BLE001 - a broken taste file never stops the plan
        tb = ""
    parts = ([RULES_HEAD + "\n" + rules] if rules else []) + ([tb] if tb else [])
    if parts:
        log("[plan] Gemini's prompt ends with " + " + ".join(
            ([f"the member's rules ({len(rules.splitlines())} line{'s' if len(rules.splitlines()) != 1 else ''})"] if rules else [])
            + ([f"their remembered taste ({tb.count(chr(10))} line{'s' if tb.count(chr(10)) != 1 else ''})"] if tb else [])))
    return "".join("\n\n" + x for x in parts)


def _scn_tag(text, P):
    from studio import scenes as SCN                  # (RI phase 3 SC2: [number] / [quote] - the scenes' own reading of the line)
    return SCN.tags(text, P.get("lang"))


def make_plan(slug, accent="#F5A524", background="#0B1220", captions=False, log=print, style=None, channel=None):
    P = prepare(slug, style, log=log)
    sents = P["sents"]
    n = (len(sents) + CHUNK - 1) // CHUNK
    from concurrent.futures import ThreadPoolExecutor

    import hashlib
    cache = os.path.join(P["root"], "plan_parts", "gemini")
    os.makedirs(cache, exist_ok=True)
    had = {x for x in os.listdir(cache) if x.endswith(".json")}   # the parts kept from earlier runs of this video ...
    read = set()                                       # ... and the ones this run finds again (a part is filed under its prompt)
    extra = member_extra(slug, P["root"], log)         # (1a: the member's rules + taste, after each part's .format())
    again = not _footage_begun(P["root"])              # a kept part a small model wrote is asked again only while nothing hangs on
    #                                                    the plan's shot numbers (no footage found yet, no AI-image shot picked)

    def one(k):                                          # the parts are asked AT THE SAME TIME (test 7: 5 parts one after another
        part = sents[k * CHUNK:(k + 1) * CHUNK]          # took 15+ min on a busy Gemini day; the plan now waits for the slowest)
        lines = "\n".join(f"{s['s']:.1f} | " + (_scn_tag(s["text"], P) if P.get("scenes") else "") + s["text"] for s in part)
        prompt = P["prompt"].format(k=k + 1, n=n, lines=lines, subject=P["subject"]) + extra
        # an answered part is kept: a run that fails on another part (test 8: 2 of 4 answered, then the daily quota) reuses it
        f = os.path.join(cache, hashlib.sha1(prompt.encode()).hexdigest()[:16] + ".json")
        old = None                                       # a kept answer that a small model wrote, asked again below
        if os.path.exists(f):
            read.add(os.path.basename(f))                # (found again - also a file that cannot be read, cut short by a run that
            with contextlib.suppress(OSError, ValueError):   #  was killed: its part is asked afresh below and written again)
                r = json.load(open(f, encoding="utf-8"))
                was = None
                with contextlib.suppress(OSError):
                    was = open(f[:-5] + ".model", encoding="utf-8").read().strip() or None
                if not (again and _weak(was) and _big_live(soon=True)):
                    answered[k] = was
                    log(f"[plan] part {k+1}/{n}: answered before ({len(r)} shots)")
                    return r
                old = (r, was)                           # (bug mx8uenrk: the kept part of a plan called weak for its model alone)
                tried.add(k)
                log(f"[plan] part {k+1}/{n}: answered before by {was} (a small model) - asked again on a big model")
        if old is None:
            log(f"[plan] Gemini part {k+1}/{n} ({len(part)} sentences)")
        # a kept part (old): the big models only - a small one's answer would not replace it -, as many tries as there are big
        # models (a wait is one of them). Whatever fails in that second ask, the old answer stays: a second ask never makes a plan
        # fail, and the log says why it failed
        try:
            r = (_ask(_client(), prompt, log, first=k) if old is None else
                 _ask(_client(), prompt, log, attempts=sum(not _weak(x) for x in MODELS) or 1, first=k, big=True))
        except Exception as e:                           # noqa: BLE001
            if old is None:
                raise
            try:
                # the reason: the error's own words without the planner's prefix, a key in them hidden BEFORE the cut to 90
                # characters (cut first, half a key could stay in the plan log); an error without words is named by its type
                why = (str(e).removeprefix("Gemini planning failed: ") if isinstance(e, RuntimeError)
                       else f"{type(e).__name__}: {e}".rstrip(": "))
                why = GK.scrub(why)[:90].strip() or "no reason given"
            except Exception:                            # noqa: BLE001 - an error whose text cannot be built: its type says it
                why = type(e).__name__
            log(f"[plan] part {k+1}/{n}: asking it again failed ({why})")
            r = None
        m, kn = getattr(_LAST, "model", None), getattr(_LAST, "key", None)
        if old is not None and (r is None or _weak(m) or len(r) < SPARSE * len(part)):
            answered[k] = old[1]                         # no big model answered this time either (or lazily): the kept answer stays
            log(f"[plan] part {k+1}/{n}: no better answer from a big model - the answer kept from before stays ({len(old[0])} shots)")
            return old[0]
        if len(r) < SPARSE * len(part):                  # a lazy answer (test 8: 17 shots for 55 sentences, twice - long gaps
            log(f"[plan] part {k+1}/{n}: only {len(r)} shots for {len(part)} sentences - asked again")   # held one picture 52 s)
            r2 = _ask(_client(), prompt + f"\n\nIMPORTANT: plan a new shot for EVERY sentence or two - this part has "
                      f"{len(part)} sentences, so about {len(part)} shots, never fewer than {int(len(part) * 0.7)}.", log, first=k + 1)
            r, m, kn = (r2, getattr(_LAST, "model", None), getattr(_LAST, "key", None)) if len(r2) > len(r) else (r, m, kn)
        json.dump(r, open(f, "w", encoding="utf-8"))
        answered[k] = m
        with contextlib.suppress(OSError):
            open(f[:-5] + ".model", "w", encoding="utf-8").write(m or "")
        log(f"[plan] part {k+1}/{n} answered ({len(r)} shots{', by ' + m if m else ''}{f', Key {kn}' if m and kn else ''})")
        return r
    answered = {}                                        # part -> the model that wrote it (the plan check: a "lite" model's part)
    tried = set()                                        # the kept parts this run asked again
    with ThreadPoolExecutor(max_workers=min(n, PLAN_WORKERS) or 1) as ex:
        shots = [s for got in ex.map(one, range(n)) for s in got]    # in part order
    P["models"] = [answered.get(k) for k in range(n)]
    P["part_starts"] = [sents[k * CHUNK]["s"] for k in range(n)]
    small = {k for k in range(n) if _weak(answered.get(k))}
    # the plan check's advice: running the plan again can repair a small model's part (it is asked again on a big model) - said
    # only when that was not just tried, a big model can answer now (or after a minute rest: the second ask waits for it), nothing
    # hangs on the shot numbers yet, and no kept part of an earlier run went unread (had - read: that run planned the video under
    # other words - Gemini named its subject differently, another style - and gave the advice then: never a second time)
    P["ask_again"] = bool(small) and again and not (small & tried) and not (had - read) and _big_live(soon=True)
    return finish(slug, P, shots, accent, background, captions, channel, log)


SPARSE = 0.5                                                           # shots per sentence under this = the part is asked again
PLAN_WORKERS = int(os.environ.get("RONA_PLAN_WORKERS", "4"))           # parts asked at once (the free tier allows ~10 requests / min)


_SPAN_STOP = set("""the a an and or but of to in on at by for with from that this these those it its is are was were be been has
have had will would can could should not no so as than then there their they them he she his her we our you your i what which who
when where why how about into over under after before more most very just also only even still every each one two three
because really something someone anything nothing thing things almost always never often sometimes right while until
through without within between around across toward towards since though although whoever whatever however other others
another same such much many few little long short quick quickly first second third last next stay think watch remember
imagine look see seen says said make makes made take takes took gets got going come comes came world story whole day
days year years time times people""".split())


def _span_names(words, a, b):
    """the names SPOKEN between a and b, each WHOLE (studio.subjectpool.name_runs: words capitalised MID-sentence somewhere in the
    voice-over - "Stay with me." / "Think of it" are sentence starts, not names - with 'and' / 'of' inside a name), a name the
    piece's edge cuts taken whole. Member report 2026-11-10: the piece after "Snowball" searched (and was judged against) the bare
    'Earth' - Lil Dicky's "Earth", Nat Geo's "Earth 101" - and the Texas and Pacific line's pieces 'Texas' and 'Pacific' (Pacific
    Ocean films, Union Pacific)"""
    from studio import subjectpool as _sp
    out = []
    for r in _sp.name_runs(words, _SPAN_STOP | _sp.MONTHS_DAYS):
        if r["s"] < b and r["e"] > a and r["name"] not in out:
            out.append(r["name"])
    return out


def _span_query(words, a, b, subject=""):
    """a search from the words SPOKEN between a and b: its names, whole (_span_names; 'of' left out: "Strait Gibraltar Atlantic
    Ocean"), about 4-5 words - a split piece searches what is said over it, not its parent's terms"""
    from studio import subjectpool as _sp
    # NAMES ONLY (test 9: plain long words made "followed answer didn't simple usual" and "Britain Spain believed finished
    # entered" - an English-lesson video won the first search): no name spoken over the piece -> "" = the parent's queries
    q, n = [], 0                                        # (no subject glued on: the words say it where it belongs - topic rule)
    for name in _span_names(words, a, b):
        t = _sp.name_query(name)
        k = len([x for x in t.split() if x.lower() != "and"])
        if q and n + k > 4:                             # whole names only, about 4 words (a long first name stays whole)
            break
        q.append(t); n += k
    return " ".join(q) if q else ""


# a split piece's search = its names + the parent's visual noun ("Texas and Pacific" + "tracks"), never a bare name
_NOUN_SKIP = set("""whole entire old new big small large huge giant tiny great little long short first last early late ancient modern
historic historical famous strange flat high low deep dark bright full empty real true wide narrow oval round main other same
frozen broken fallen hidden golden wooden sunken stolen taken given chosen woven seen shown""".split())
_NOUN_PREP = set("in on at of from with near over under into onto across along around through by for to inside beside behind "
                 "after before during while".split())


def _visual_noun(ms):
    """the thing a must_show shows, as 1-2 plain words: its last lower-case words before the first preposition of its main clause
    ("Texas and Pacific Railway tracks in old Abilene" -> "tracks", "Mistaken Point fossil beds on the coast" -> "fossil beds") -
    '' when it has none (a name alone, a verb: "Ice melting into the ocean")"""
    parts = re.split(r"[,;:]|\s[-–—]\s", str(ms or ""))
    t = max(parts, key=lambda p: sum(1 for w in p.split() if w.lower() not in _SPAN_STOP), default="")
    out = []
    for i, w in enumerate(t.split()):
        lw = re.sub(r"[^\w-]", "", w.lower())
        if lw in _NOUN_PREP:
            break
        if not lw or lw in _NOUN_SKIP or lw in _SPAN_STOP or len(lw) < 3 or lw.endswith(("ing", "ed", "ly")):
            continue                                    # (an adjective / a participle: "the whole globe frozen" -> "globe")
        if w[:1].isupper():
            out = []                                    # a name is no visual noun ("Ediacaran fossil" -> "fossil"); a capitalised
            continue                                    # first word may be one too ("Racks of ...": '' then, the parent's words)
        out.append(lw)
    return " ".join(out[-2:])


def named_subject(subject):
    """a subject that names one real thing - a brand, product, person, place ("Mercury Marine", "Nordhavn 41") - not a topic
    ("sleep habits", "the topic"): a capitalised word or a model number"""
    s = " ".join((subject or "").split())
    if not s or s.lower() in ("the topic", "topic"):
        return False
    return any(w[:1].isupper() or any(c.isdigit() for c in w) for w in s.split())


# a NEWS EVENT (a crash / disaster told with a news time): studio.subjectpool.news_event, re-exported here - footage round 3, gap
# 14(c): fetch's subject films ask it too, and this module imports google.genai at load (fetch never imports it)
from studio.subjectpool import NEWS_EVENT, NEWS_WHEN, NEWS_DATE, news_event  # noqa: E402,F401


_NUMW = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                   "sixteen seventeen eighteen nineteen twenty".split())}
# words never part of a name, wherever they are: "I" (a first-person countdown, "Number 5. Whenever I book a cruise, I check the
# deck plan.", was named "Whenever I I"), and auto-captions' "Uh" ("Uh the CL Yachts CLB 65 SUV.")
_STOPCAP = {"The", "A", "An", "This", "It", "She", "He", "Number", "And", "Our", "We", "I", "I'm", "I've", "I'll", "I'd",
            "Uh", "Um"}
# a sentence's opening word that never starts a name (2026-11-07, bug mw6n8rin: a countdown of 11 cruise RULES, "Number 10. For
# most first timers ...", named its entries For / Your / If Disney / Those Christmas / After, and list mode searched 'For Royal
# Caribbean cruise ship' in 205 of 215 searches). A closed list on purpose: a content word stays a name ("Japan has ...")
_OPENER = {"in", "at", "on", "for", "from", "with", "by", "when", "if", "as", "and", "but", "so", "then", "after", "before", "once",
           "while", "because", "since", "although", "though", "unless", "your", "you", "you're", "you've", "you'll", "my", "his",
           "her", "their", "its", "it's", "our", "those", "these", "that", "that's", "there", "there's", "here", "here's", "what",
           "what's", "why", "how", "i", "i'm", "i've", "i'll", "she's", "he's", "we're", "we've", "they", "they're", "let's", "also",
           "now", "just", "even", "only", "always", "never", "don't", "most", "many", "some", "every", "each", "all", "any", "not",
           "yes", "well", "right", "coming", "maybe", "perhaps", "sometimes", "usually", "often", "actually", "basically",
           "honestly", "really", "finally", "nobody", "everyone", "everybody", "someone", "somebody", "anyone", "anybody",
           "nothing", "everything", "something", "anything", "no", "none", "whatever", "whenever", "wherever", "however",
           "another", "next", "instead", "still", "or", "unlike", "without", "during", "until", "plus", "sure", "okay", "oh"}
# a tip's opening verb - a closed list too, so a name before "the" / "a" / "to" with no comma stays a name (a transcript's
# "Everest the tallest mountain on Earth", "Ronaldo to the Saudi league"). It opens a tip when a word in lower case comes next
# that is no "of" / is / has ... ("Book your excursions ...", "Pack light.", "Check in online ...", "Try to ...", "Make sure
# you ...", "Do not ..."), unless that word is one of _TIPNEXT and a capital follows it ("Visit the Louvre in Paris"); a name
# goes on with its verb, a comma or more of its name ("Japan has ...", "Dirona, a ...", "Alexander the Great", "Messi to Inter
# Miami"). Never a verb that is also a name before a word in lower case ("Grab dominates ride-hailing", "Cook took over Apple")
_TIPVERB = {"add", "arrive", "ask", "avoid", "be", "book", "bring", "budget", "buy", "cancel", "carry", "check", "choose", "clean",
            "compare", "confirm", "consider", "do", "don't", "double-check", "download", "dress", "drink", "drop", "earn", "eat",
            "embrace", "enjoy", "expect", "explore", "fill", "find", "follow", "get", "give", "go", "hire", "hydrate", "ignore",
            "install", "invest", "join", "keep", "label", "learn", "leave", "let", "listen", "lock", "look", "make", "negotiate",
            "opt", "order", "pace", "pack", "pay", "pick", "plan", "pre-book", "prebook", "prepare", "print", "protect", "put",
            "read", "register", "relax", "remember", "rent", "request", "research", "reserve", "save", "schedule", "set", "share",
            "sign", "sit", "skip", "sleep", "spend", "splurge", "start", "stay", "stick", "stop", "subscribe", "swap", "take",
            "talk", "tell", "think", "tip", "travel", "try", "turn", "unpack", "unplug", "update", "upgrade", "use", "visit",
            "wait", "walk", "wash", "watch", "wear", "write"}
_TIPNEXT = {"a", "an", "the", "your", "my", "our", "their", "his", "her", "its", "it", "them", "to", "not", "sure"}


def _name_of(tokens, after=False):
    """the capitalised words and model numbers of an entry's FIRST sentence, up to 4 ("The Arksen 85." -> "Arksen 85"). Its
    opening word is no name when it is a little word ("For most first timers ..." -> "", "If Disney is ..." -> "Disney") or a
    tip's verb ("Book your excursions early." -> ""), unless the sentence is only a name ("Your Name."); "I" / "Uh" are never
    part of it; a number alone is no name, nor the entry's number said again ("Coming in at number 3 is the Ferrari SF90" ->
    "Ferrari SF90"); the next entry's "Number" ends it. A first sentence that names nothing is a teaser: the NEXT sentence then
    names the entry when it opens on the name - a name alone, or "The" + a capital or a model number ("Number six is for sailors
    who don't want to choose between speed and comfort. The HH66." -> "HH66", Captain Harlow's real yacht list) - that one
    sentence only, and never one that opens on "Number" (the next entry: "Number 2, the McLaren F1."). after = that sentence"""
    first, end = [], len(tokens)
    for j, t in enumerate(tokens):
        if any(c.isalnum() for c in t):                  # a dash of its own opens nothing ("Number 5 - For ...")
            first.append(t)
            if t.rstrip("\"')]”’").endswith((".", "!", "?")):
                end = j + 1
                break
    core = [t.strip(",;:\"()[]“”").rstrip(".!?").strip(",;:\"()[]“”") for t in first]
    low = [c.strip("'’").lower().replace("’", "'") for c in core]
    title = len(core) > 1 and all(c[:1].isupper() or c[:1].isdigit() or c.lower() in ("of", "the", "and", "&", "de", "la")
                                  for c in core)
    if after and (low[:1] == ["number"] or not (title or low[:1] == ["the"] and len(core) > 1
                                                and (core[1][:1].isupper() or any(ch.isdigit() for ch in core[1])))):
        return ""                                        # the next sentence names it only when it opens on the name
    tip = (len(core) > 1 and first[0][-1:] not in ",;:" and low[0] in _TIPVERB and core[1][:1].islower()
           and low[1] not in ("of", "is", "was", "are", "were", "has", "had", "have", "will", "can")
           and (low[1] not in _TIPNEXT or len(core) < 3 or not core[2][:1].isupper()))
    name, skip = [], False
    for k, c in enumerate(core):
        if skip or low[k] == "number":
            if not skip and k and c[:1] == "N":          # the next entry
                end = len(tokens)
                break
            skip = not skip                              # the number said again
            continue
        if not k and not title and (low[0] in _OPENER or tip):
            continue
        if (c[:1].isupper() or any(ch.isdigit() for ch in c)) and c.replace("’", "'") not in _STOPCAP:
            name.append(c)
            if len(name) >= 4:
                break
    out = " ".join(name) if any(ch.isupper() for ch in "".join(name)) else ""
    if out or after or end >= len(tokens):
        return out
    return _name_of(tokens[end:], True)                  # "Number six is for sailors who ... . The HH66."


_LEAD = re.compile(r"^(?:(?:in|at|on|for|from|with|by|when|if|as|and|but|so|then|the|a|an)\s+)+", re.I)


def _plain_name(n):
    """an entry name compared with the others: no leading little word, no 's, no number word ("Five GTA 5's" -> "gta 5")"""
    n = re.sub(r"'s\b", "", _LEAD.sub("", str(n or "").strip()))
    return " ".join(x for x in n.split() if x.lower() not in _NUMW).lower()


def _listnum(x):
    x = x.strip(".,:").lower()
    return _NUMW.get(x, int(x) if x.isdigit() else None)


def _head_name(toks, i, at):
    """the name of the entry whose heading is at i (its first word at): a bare heading's leading name words ("7. Polar Bound A
    14.6-meter ..." -> "Polar Bound" - listheads.bare_name), else the first sentence's (_name_of)"""
    from studio import listheads as LH
    first = _name_of(toks[at:at + 20])                  # the tips-aware reader: "" for "Always back up your files ..." (a tip)
    if at == i + 1:                                      # a bare heading: its leading name words only where they ARE the name the
        bare = LH.bare_name(toks[at:at + 6])             # tips-aware reader found ("Polar Bound" of "Polar Bound 14.6-meter ...") -
        return bare if bare and first.startswith(bare) else first  # never "Never" / "Only" / "In 2012" / "At" (2026-11-16 verify, D1)
    return first


def script_entries(script):
    """a top-list script's entries in order: "Number thirteen. The Arksen 85." -> [(13, "Arksen 85"), ...] (studio.footcheck) - and
    a bare heading that continues the countdown, "7. Polar Bound" (studio.listheads, the boat test's run B 2026-11-16)"""
    from studio import listheads as LH
    written, toks = [], (script or "").split()
    for i, n, at in LH.heads(toks, cap_number=True):
        if n not in [x[0] for x in written]:
            written.append((n, _head_name(toks, i, at)))
    return written


def named_entries(written):
    """the numbered entries that name an item - [] when under 3 do, or under 3 in 4 of the numbered lines: a countdown of tips /
    rules / ideas names nothing ("Number 10. For most first timers ...", bug mw6n8rin) (list_entries, studio.footcheck)"""
    named = [(n, nm) for n, nm in written if nm]
    return named if len(named) >= 3 and len(named) >= 0.75 * len(written) else []


def list_entries(words, script=None, info=None):
    """a top list's entries: "Number thirteen. The Arksen 85." -> [(start s, "Arksen 85"), ...] - WHEN from the voice-over's
    "Number <n>", the NAME from the script when there is one (the transcript misspells names: "Arxin 85", "Darona Nordhoven"),
    else from the voice-over. [] = not a list (fewer than 3 entries, or most numbered lines name no item: named_entries).
    info (a dict) gets numbered / named / names / listed for the log, and starts: every entry's start, those that name nothing
    too ("": its shots stay as planned - never the name of the entry before it)."""
    import difflib
    from studio import listheads as LH
    W = words or []
    toks = [str(x.get("w", "")) for x in W]
    heads = LH.heads(toks)                               # every "number <n>" said + a bare "7." heading of the countdown (the boat
    hits = [(i, n) for i, n, _ in heads]                 # test's run B, 2026-11-16: "7. Polar Bound" was no entry): (index, n)
    written = script_entries(script)                     # the script's entries in order: (n, name)
    if not written:                                     # no script: the voice-over's own names, first time each number is said
        seen = set()
        for i, n, a in heads:
            if n not in seen:
                seen.add(n); written.append((n, _head_name(toks, i, a)))
    listed = named_entries(written)
    if info is not None:
        info.update(numbered=len(written), named=sum(1 for _, nm in written if nm), names=[nm for _, nm in written if nm],
                    listed=bool(listed))
    if not listed:                                       # most numbered lines name nothing: tips / rules / ideas, no list
        return []
    out, k0 = [], 0                                      # in the script's order: each entry after the one before it
    for n, name in written:
        at = next((i for i, m in hits if m == n and i >= k0), None)
        if at is None and name:                          # "Number seven" heard otherwise: its name's first word, fuzzily
            key = name.split()[0].lower()
            at = next((i for i in range(k0, len(W)) if difflib.SequenceMatcher(
                None, W[i]["w"].strip(".,:?").lower(), key).ratio() >= 0.75), None)
            at = None if at is None else max(k0, at - 2)
        if at is None:
            continue
        out.append((W[at]["s"], name))                   # an entry that names nothing too: where its shots start
        k0 = at + 1
    if info is not None:
        info["starts"] = out
    out = [(t, nm) for t, nm in out if nm]
    return out if len(out) >= 3 else []


def apply_list(plan, words, log=print, script=None):
    """LIST MODE (test 6, 2026-11-02: "13 expedition yachts" got ONE subject, "Expedition", in all 204 searches - no yacht's name):
    each entry's shots search ITS name (the name first, the video's subject word dropped), and the plan has no single subject (no
    title filter on one word, no photo pool of a word). A shot it rewrites keeps the planner's own searches as queries_planned (a
    wrong list is undone without planning again); the shots of an entry that names nothing stay as planned, with no "entry"
    (never the name of the entry before it: "Number 3. This one shocked everyone. Koenigsegg built the Jesko ..."). -> the
    entries found ([] = not a list, nothing changed)"""
    info = {}
    ents = list_entries(words, script, info)
    if not ents:
        if info.get("numbered", 0) >= 3 and not info.get("listed"):
            log(f"[plan] numbered entries ({info['numbered']}), but only {info['named']} name an item"
                + (f" ({', '.join(info['names'])})" if info["names"] else "")
                + " - a countdown of tips / rules / ideas: no list mode, the searches stay as planned")
        return []
    names = [_plain_name(n) for _, n in ents]
    if len(set(names)) < max(3, 0.6 * len(ents)):     # "Number seven. In GTA 5, swapping your mask..." x7 = a countdown of IDEAS: its
        log(f"[plan] numbered entries ({len(ents)}), but they name no items "   # "names" repeat - rewriting every search around one
            f"({', '.join(dict.fromkeys(n for _, n in ents))}) - no list mode, the searches stay as planned")   # broke them ("At GTA 5 two star")
        return []
    subj = (plan.get("subject") or "").strip()
    sw = subj.split()[0].lower() if subj else ""
    starts = info.get("starts") or ents                  # (every entry's start, those that name nothing too)
    for s in plan["shots"]:
        e = [n for t, n in starts if t <= s["start"] + 0.5]
        if not e or not e[-1] or not s.get("queries"):   # an entry that names nothing: its shots stay as planned
            continue
        name, key = e[-1], e[-1].split()[0].lower()
        short = " ".join(name.split()[:2])               # "La Datcha SeaXplorer 77" -> "La Datcha": test 6's full 4-word names
        qs = []                                          # made 7-word searches - 0 hits, and real La Datcha films dropped as
        for q in s["queries"]:                           # "off-topic" (their titles lack 'SeaXplorer 77')
            q2 = " ".join(x for x in q.split() if x.lower() != sw) if sw else q
            if key not in q2.lower():
                q2 = f"{short} {q2}"
            qs.append(" ".join(q2.split()[:5]))
        new = list(dict.fromkeys(qs))
        if new != s["queries"]:                          # the planner's own searches, kept (mw6n8rin: they were gone for good)
            s.setdefault("queries_planned", list(s["queries"]))
        s["queries"] = new
        s["entry"] = name
    plan["list"] = [{"t": t, "name": n} for t, n in ents]
    plan["subject_was"] = subj
    plan["subject"] = ""
    blank = sum(1 for _, n in starts if not n)
    log(f"[plan] list mode: {len(ents)} entries ({', '.join(n for _, n in ents)}) - each entry's shots search its own name "
        "(the planner's own searches kept as queries_planned)"
        + (f"; {blank} more numbered " + ("lines name no item - their" if blank > 1 else "line names no item - its")
           + " shots stay as planned" if blank else ""))
    return ents


def named_lines(shots):
    """the share of video / image shots whose first search names a real thing (a capitalised word after the first, or a model
    number): a top list of named boats / cars / places has a topic for a subject ("expedition yachts") but named footage on
    every line"""
    n = k = 0
    for s in shots:
        if s.get("kind") not in ("video", "image") or not s.get("queries"):
            continue
        n += 1
        w = str(s["queries"][0]).split()
        k += any(x[:1].isupper() or any(c.isdigit() for c in x) for x in w[1:])
    return k / n if n else 0.0


def _licence_choice(slug):
    """the footage licence this video runs with: "cc" (Creative Commons only), "any" (every licence for every shot) or "" (the
    automatic rule) - the request's own choice (options.license), else the member's saved one (studio/footage.py, 2026-11-30)"""
    try:
        j = json.load(open(os.path.join("projects", slug, "job.json"), encoding="utf-8"))
    except (OSError, ValueError, AttributeError):
        j = {}
    try:
        from studio import footage as FP
        v = FP.licence(slug, job=j if isinstance(j, dict) else {})
    except Exception:                                  # noqa: BLE001 - unreadable = the request's own word only, as before
        v = str(((j if isinstance(j, dict) else {}).get("options") or {}).get("license") or "").lower()
    return v if v in ("cc", "any") else ""


END_PAD = 1.0                                          # the end screen's shortest shot: YouTube's 5 s + this


def end_limits():
    """the GTA UI end screen's (shortest shot, longest window) in s: studio/gtaui/endscreen.py MIN_S + END_PAD (6 s - under 5 s
    the template draws nothing) and MAX_S (20 s - YouTube's end screen is the video's last 20 s at most); YouTube's own numbers
    when that module cannot load"""
    try:
        from studio.gtaui import endscreen as ES
        return float(ES.MIN_S) + END_PAD, float(ES.MAX_S)
    except Exception:                                  # noqa: BLE001 - (no GTA UI package: YouTube's own numbers)
        return 5.0 + END_PAD, 20.0


def end_screen(shots, words, starts, total, st, note, req=(), never=(), check=None):
    """(2026-11-26) the GTA UI end screen (END_SCREEN) on the FINAL shots: after the snap, the short-shot merge and the split
    (before them it landed under the last sentence and went black with plain footage after it, or its shot was cut to a 3.2 s
    piece it never draws on - the fast styles). req = [(the start of a shot that asked for it, its template)]: finish takes it
    off that shot first (the shot goes on without it); total = the video's length (hf_build's: the words' duration + 0.4 s).
    The last one asked wins, every earlier one is said (once a video); switched off, every one goes with check_template's line
    (kind "off"); a style whose own rule is no end card (own_no_end), the member's taste (never) and check (finish's
    check_template - None: it goes, its own note says why) drop it. Its window (end_limits: 6 s at least): the silent outro (the
    last word's end + 0.3 s) when it leaves 6 s; else the asked shot's own sentence when that leaves 6-20 s; else the latest
    sentence start that leaves 6 s - never the video's first sentence or first second (an end screen for the whole video);
    none: it goes, said. The shot starting there holds it; else a new shot is cut there like the split's pieces (video, the
    covering shot's searches rotated, its caption with ms_parent / ms_search / must_show_en; the covering shot's overlays from
    there on left out) - a covering shot that would keep less than the style's min_gap (the split's last piece on the last word)
    moves there itself, the shot before runs on. Every later shot is merged into it. Its template: the checked params +
    "on_cut": true, no at_word; no overlays on its shot - nothing else on it. Each placement and drop is said (kind "endscreen":
    finish always logs it) -> shots (the same list, changed in place)"""
    req = sorted(((float(t), tp) for t, tp in req or ()), key=lambda x: x[0])
    if not req or not shots:
        return shots
    at = lambda t: min(starts, key=lambda x: abs(x - t)) if starts else t   # (a shot's start as finish names it: its sentence)
    why = switched_off(END_SCREEN)
    if why:                                            # switched off: every one goes, each with check_template's own line
        for t, _tp in req:
            note("off", f"shot at {at(t):.1f} s: {END_SCREEN} dropped - {why}")
        return shots
    for t, _tp in req[:-1]:
        note("endscreen", f"shot at {at(t):.1f} s: {END_SCREEN} dropped - once a video")
    t, tpl = req[-1]
    ts = at(t)
    if own_no_end(st):
        note("endscreen", f"shot at {ts:.1f} s: {END_SCREEN} dropped - this style ends without an end card (its own rule)")
        return shots
    if END_SCREEN in (never or ()):
        note("taste", f"shot at {ts:.1f} s: its template {END_SCREEN} dropped - the member's taste: never {END_SCREEN}")
        return shots
    ask = {k: v for k, v in tpl.items() if k not in _TIMING}   # (always on its shot's cut: an at_word is never used)
    tp = check(ask, ts)[0] if check else ask
    if tp is None:
        return shots                                   # (check said why)
    if tpl.get("at_word") not in (None, ""):
        note("tparams", f"shot at {ts:.1f} s: {END_SCREEN} kept - its at_word {str(tpl['at_word'])[:30]!r} left out (on its "
                        f"shot's cut)")
    lo, hi = end_limits()
    first = max(1.0, starts[0] if starts else 0.0) + 0.01   # (never the first sentence or second: never all of it)
    last = max((float(w.get("e") or w.get("s") or 0) for w in words or ()), default=None)
    o = round(last + 0.3, 2) if last is not None else None   # the silent outro: 0.3 s after the last word
    room = [x for x in starts or () if x >= first and total - x >= lo]
    if o is not None and o >= first and total - o >= lo:
        w0, how = o, "the silent outro after the last word"
    elif ts >= first and lo <= total - ts <= hi:
        w0, how = ts, "the asked shot's own sentence"
    elif room:
        w0, how = max(room), f"the last sentence start that leaves {lo:g} s or more"
    else:
        note("endscreen", f"shot at {ts:.1f} s: {END_SCREEN} dropped - no room for it: the video ({total:.1f} s) has no "
                          f"silent outro and no sentence after its first that starts {lo:g} s or more before its end")
        return shots
    gap = limits(st)[0]                                # the style's shortest shot (min_gap)
    i = next((k for k, x in enumerate(shots) if abs(float(x["start"]) - w0) <= 0.01), None)
    c = None if i is not None else max((k for k, x in enumerate(shots) if float(x["start"]) < w0), default=None)
    moved = ""
    if i is None and c is not None and c > 0 and w0 - float(shots[c]["start"]) < gap:
        moved = f"; the shot at {float(shots[c]['start']):.1f} s moved there - the shot before runs on"   # (it would keep less
        shots[c]["start"], i = w0, c                   # than min_gap before it: the split's last piece on the last word)
    elif i is None:                                    # a new shot cut there, like the split's pieces
        b = shots[c if c is not None else 0]
        qs = list(b.get("queries") or [])
        new = {"start": w0, "kind": "video", "queries": qs[1:] + qs[:1], "must_show": b.get("must_show"), "overlays": [],
               "ms_parent": True}                      # (its parent's words: fetch judges its picture by them and its searches)
        if b.get("must_show_en"):
            new["must_show_en"] = b["must_show_en"]
        if b.get("ms_search"):
            new["ms_search"] = True
        if c is not None:                              # the covering shot's overlays from there on: left out, said
            b0, keep_, cut_ = float(b["start"]), [], []
            for ov in b.get("overlays") or []:
                (cut_ if b0 + float(ov.get("at") or 0) >= w0 - 0.01 else keep_).append(ov)
            if cut_:
                b["overlays"] = keep_
                note("endscreen", f"shot at {b0:.1f} s: {len(cut_)} overlay{'s' if len(cut_) > 1 else ''} from {w0:.1f} s on "
                                  f"left out - the end screen's shot starts there")
        i = 0 if c is None else c + 1
        shots.insert(i, new)
    es, after = shots[i], shots[i + 1:]
    del shots[i + 1:]
    lost_t = [str(x["template"].get("type")) for x in [es] + after if isinstance(x.get("template"), dict)]
    lost_o = sum(len(x.get("overlays") or []) for x in [es] + after)
    if after or lost_t or lost_o:                      # every later shot merged into it, nothing else on its shot: one line
        bits = (([f"{len(after)} later shot{'s' if len(after) > 1 else ''} merged into it"] if after else [])
                + ([f"template{'s' if len(lost_t) > 1 else ''} {', '.join(lost_t)} left out"] if lost_t else [])
                + ([f"{lost_o} overlay{'s' if lost_o > 1 else ''} left out"] if lost_o else []))
        note("endscreen", f"shot at {w0:.1f} s: the end screen's shot runs to the video's end - {', '.join(bits)} (nothing "
                          f"else on it)")
    es["template"] = {**{k: v for k, v in tp.items() if k not in _TIMING}, "type": END_SCREEN, "on_cut": True}
    es["overlays"] = []
    asked = ""                                         # (asked elsewhere: where, and why it moved)
    if abs(ts - w0) > 0.01 and total - ts > hi:
        asked = f" - asked at {ts:.1f} s, {total - ts:.0f} s before the end (over {hi:g} s): moved to the end"
    elif abs(ts - w0) > 0.01 and total - ts < lo:
        asked = f" - asked at {ts:.1f} s, only {total - ts:.1f} s before the end: moved back to leave {lo:g} s"
    elif abs(ts - w0) > 0.01:
        asked = f" - asked at {ts:.1f} s"
    note("endscreen", f"the end screen on the video's last {total - w0:.1f} s (from {w0:.1f} s; {how}{moved}){asked}")
    return shots


def _shot_t(s):
    """a plan shot's start as a number (-1.0 when it has none: a sort key that never raises, like plan_agents._start)"""
    try:
        return float(s.get("start")) if isinstance(s, dict) else -1.0
    except (TypeError, ValueError):
        return -1.0


def end_screen_why(shots, s, total, st, never=()):
    """(2026-11-26) why the GTA UI end screen (END_SCREEN) on shot s - one of shots, the plan's shots as they are: none is cut
    again here (the graphics merge runs while the footage is fetched) - does not stay there -> (the note's kind, a plain reason),
    None when it stays. In this order: switched off ("off": switched_off's own reason, check_template's line), a style whose own
    rule is no end card (own_no_end), the member's taste ("taste": never), a shot after it (the end screen is the video's last
    shot only), a last shot under end_limits' 6 s (YouTube needs 5 s, the template draws nothing under it; total = the video's
    length as hf_build plays it: the words' duration + 0.4 s). end_screen_kept drops it then; while it stays, the graphics merge
    leaves an agent's row for its shot out (nothing else on that shot)"""
    why = switched_off(END_SCREEN)
    if why:
        return "off", why
    if st and own_no_end(st):
        return "endscreen", "this style ends without an end card (its own rule)"
    if END_SCREEN in (never or ()):
        return "taste", f"the member's taste: never {END_SCREEN}"
    order, t = sorted((x for x in shots if isinstance(x, dict)), key=_shot_t), _shot_t(s)
    if order and s is not order[-1]:
        nxt = next((x for x in order if _shot_t(x) > t + 0.005), order[-1])
        return "endscreen", (f"the end screen goes on the video's last shot only (the shot at {_shot_t(nxt):.1f} s comes after "
                             f"it); the graphics merge never cuts a shot (its footage is being fetched)")
    lo = end_limits()[0]
    if total - t < lo:
        return "endscreen", (f"the video's last shot is {max(0.0, total - t):.1f} s long, the end screen needs {lo:g} s or more "
                             f"(YouTube's {lo - END_PAD:g} s + {END_PAD:g}); the graphics merge never cuts a shot (its footage "
                             f"is being fetched)")
    return None


def end_screen_kept(shots, total, st, note, never=()):
    """(2026-11-26) the GTA UI end screen on shots that are not cut again - the graphics merge's final pass (it runs while the
    footage is fetched: no new, merged or moved shot here; end_screen places it when the plan is made). It stays only on the
    video's last shot of end_limits' 6 s or more (total = the video's length as hf_build plays it: the words' duration + 0.4 s):
    on its cut ("on_cut": true), no at_word, nothing else on its shot (its overlays left out) - what changed is said in one line;
    anywhere else, on a shorter last shot, switched off, in a style whose own rule is no end card or against the member's taste
    (never) it goes, one plain line each (end_screen_why; note(kind, msg): "endscreen", "off", "taste") -> the shots it changed"""
    order, n = sorted((x for x in shots if isinstance(x, dict)), key=_shot_t), 0
    for s in order:
        tp = s.get("template")
        if not (isinstance(tp, dict) and tp.get("type") == END_SCREEN):
            continue
        t, why = _shot_t(s), end_screen_why(order, s, total, st, never)
        if why:
            s.pop("template")
            note(why[0], f"shot at {t:.1f} s: {END_SCREEN} dropped - {why[1]}")
            n += 1
            continue
        ovs = s.get("overlays") or []
        bits = ((['on its cut ("on_cut": true)'] if tp.get("on_cut") is not True else [])
                + ([f"its at_word {str(tp['at_word'])[:30]!r} left out"] if "at_word" in tp else [])
                + ([f"{len(ovs)} overlay{'s' if len(ovs) != 1 else ''} left out"] if ovs else []))
        if bits:                                       # (an old plan's, a hand edit's, an agent's row)
            s["template"] = {**{k: v for k, v in tp.items() if k != "at_word"}, "on_cut": True}
            if ovs:
                s["overlays"] = []
            note("endscreen", f"shot at {t:.1f} s: {END_SCREEN} kept on the video's last {total - t:.1f} s - "
                              f"{', '.join(bits)} (the end screen comes on its shot's cut, nothing else on that shot)")
            n += 1
    return n


# ---------------------------------------------------------------- THE BALANCE's post-pass (studio/brain.py - its switch on only)
_N_CTA = re.compile(r"\b(subscrib\w*|hit the (?:bell|like)|like and subscribe|comments? (?:below|section)|let me know in the comments|"
                    r"link in the description|patreon|notification bell|thanks for watching|see you in the next)\b", re.I)
_N_DOC = re.compile(r"\b(laws?|bills?|reports?|documents?|headlines?|articles?|study|studies|filings?|lawsuits?|court rulings?|"
                    r"contracts?|letters?|memos?|e-?mails?|tweets?|websites?|web ?pages?|patents?|regulations?|press releases?|"
                    r"newspapers?|certificates?)\b", re.I)
_N_STAT = re.compile(r"\d[\d,.]*\s?(?:%|percent\b|per ?cent\b|million\b|billion\b|trillion\b|thousand\b|bn\b|tons?\b|tonnes?\b|km\b|"
                     r"miles?\b|feet\b|ft\b|meters?\b|metres?\b|mph\b|knots?\b|kg\b|pounds?\b|dollars?\b|euros?\b|times\b)|"
                     r"[$€£]\s?\d|\b(?:million|billion|trillion|percent|per cent)\b", re.I)
_N_PLACE = re.compile(r"\b(maps?|located|coast of|north of|south of|east of|west of|off the coast|borders?|province of|island of|"
                      r"city of|capital of|aerial view)\b", re.I)
_N_EVENT = re.compile(r"\b(crash(?:ed|es)?|explosions?|exploded|fires?|storms?|hurricanes?|earthquakes?|flood(?:s|ed|ing)?|tornado"
                      r"(?:es)?|attacks?|accidents?|collisions?|collapsed?|protests?|riots?|shootings?|disasters?|wreck(?:age)?|"
                      r"sinking|sank|derail\w*|eruptions?|tsunamis?)\b", re.I)
_N_ACT = re.compile(r"\b((?:is|are|was|were|be|been)\s+building|launch\w*|crash\w*|explod\w*|fir(?:e(?!\s+sales?\b)|ed|ing)|flew|"
                    r"flying|drove|driving|rac(?:ed|ing)|"
                    r"test(?:ed|ing)|assembl\w*|drill\w*|land(?:ed|ing)|took off|taking off|sail\w*|dock(?:ed|ing)|tow(?:ed|ing)|"
                    r"lift(?:ed|ing)|pour(?:ed|ing)|weld\w*|dig(?:ging)?|dug|mining|harvest\w*|cook\w*|spray\w*|demolish\w*|"
                    r"collaps\w*|sinking|sank|capsiz\w*|rescu\w*|fight(?:ing)?|fought|march(?:ed|ing)|swim\w*|climb\w*|load(?:ed|ing)|"
                    r"unload\w*|install\w*|repair\w*|spin(?:ning)?|roll(?:ed|ing)|smash\w*|burn(?:ed|ing)|"
                    r"dive[sd]?|diving|hunt(?:ed|ing)?|chas(?:e|ed|ing)|erupt\w*)\b", re.I)
# (2026-12-02 review: the yacht plan's 8 "action" guesses were all wrong - "badly built", "foreign-built yachts", a "fire sale", the
#  "Manufacturers Association", "the busiest month was March", "the burn" - so those words are out; and a guessed action only
#  scores: balance_pass protects the planner's own tags alone)
_NEED_SCORE = {"event_footage_exists": 100, "action": 90, "hook": 66, "explanation": 60, "transition": 46, "list": 40, "stat": 38,
               "place": 34, "section_start": 30, "named_no_footage": 24, "document": 16, "cta": 6}
_NEED_BEAT = {"named_no_footage": "name", "place": "place", "document": "document", "list": "compare", "stat": "detail",
              "cta": "calm", "transition": "calm", "section_start": "reveal", "hook": "reveal", "event_footage_exists": "reveal",
              "action": "detail", "explanation": "detail"}
_CLIP_WORDS = re.compile(r"\b(?:footage|b-?roll|b roll|stock|videos?|clips?|4k|hd|cinematic|time-?lapse|slow motion|drone shot|"
                         r"drone)\b", re.I)


def need_norm(v):
    """a planner's "clip_need" in its spelling (studio.brain NEEDS; NEED_ALIAS: "event", "named", "section" ...) - "" for none"""
    from studio import brain as _B
    t = " ".join(str(v or "").strip().lower().replace("-", " ").split())
    t = NEED_ALIAS.get(t, t).replace(" ", "_")
    return t if t in _B.NEEDS else ""


_N_NOT = re.compile(r"(?:\b(?:not|never|no|nor|without)|n't)\s+(?:\w+\s+)?$", re.I)


def _acts(text):
    """an action said - never one the line denies ("they are not collapsing", "never launched": the yacht plan's own lines)"""
    t = str(text or "")
    return any(not _N_NOT.search(t[max(0, m.start() - 24):m.start()]) for m in _N_ACT.finditer(t))


def _is_list(text):
    """three or more things in one sentence: "A, B and C" / "A, B, or C\""""
    for sent in re.split(r"(?<=[.!?])\s+", str(text or "")):
        parts = [x for x in sent.split(",") if x.strip()]
        if len(parts) >= 3 and re.search(r"\b(and|or)\b", parts[-1]):
            return True
    return False


def need_guess(s, said, t0, new_entry=False, news=False):
    """THE BALANCE: a shot's clip_need when its planner wrote none, read in code from its spoken words, its caption and searches,
    where it is (the hook window, a new list entry / a chapter card) - the planner's own tag always wins (need_norm)"""
    from studio import brain as _B
    said = " ".join(str(said or "").split())
    cap = " ".join([str(s.get("must_show_en") or s.get("must_show") or "")] + [str(q) for q in (s.get("queries") or [])[:2]])
    tp = s.get("template") if isinstance(s.get("template"), dict) else {}
    if _N_CTA.search(said):
        return "cta"
    if new_entry or "chapter" in str(tp.get("type") or "").lower():
        return "section_start"
    if _N_DOC.search(said) or _N_DOC.search(cap):
        return "document"
    if _N_STAT.search(said):
        return "stat"
    if _is_list(said):
        return "list"
    if news and _N_EVENT.search(said):
        return "event_footage_exists"
    if _acts(said):
        return "action"
    if _N_PLACE.search(said) or _N_PLACE.search(cap):
        return "place"
    if _names_thing(cap) and not _acts(cap):
        return "named_no_footage"
    if len(said.split()) <= 6:
        return "transition"
    return "hook" if t0 < _B.HOOK_S else "explanation"


def _photo_queries(qs):
    """a clip's searches made a photo's: the footage words out ("Yanmar factory drone footage" -> "Yanmar factory aerial") - a search
    that would end empty stays as it was"""
    out = []
    for q in qs or []:
        q2 = " ".join(_CLIP_WORDS.sub(lambda m: "aerial" if m.group(0).lower().startswith("drone") else " ", str(q)).split())
        out.append(q2 if q2 else str(q))
    return list(dict.fromkeys(out))


def _gap_pick(rows, cand, chosen, k, total):
    """k more clip rows of cand (indexes of rows), spread: each one goes into the longest stretch between the clips chosen so far
    (the video's start and end count as edges) - its best-scored candidate there, the middle of the stretch first; a stretch with no
    candidate is skipped. -> the picked indexes (in pick order)"""
    t = [_shot_t(r["s"]) for r in rows]
    free, picked, dead = set(cand) - set(chosen), [], set()
    have = sorted(set(chosen))
    while len(picked) < k and free:
        edges = [-1e-3] + [t[i] for i in have] + [max(total, max(t) + 1e-3)]   # (the first shot at 0.0 s lies inside the first one)
        gaps = sorted(((edges[j + 1] - edges[j], edges[j], edges[j + 1]) for j in range(len(edges) - 1)
                       if (edges[j], edges[j + 1]) not in dead), reverse=True)
        took = None
        for _len, a, b in gaps:
            inside = [i for i in free if a < t[i] < b]
            if not inside:
                dead.add((a, b))
                continue
            mid, half = (a + b) / 2.0, (b - a) / 2.0
            took = max(inside, key=lambda i: (rows[i]["score"] - 20.0 * abs(t[i] - mid) / max(half, 1e-6), -t[i]))
            break
        if took is None:
            break
        picked.append(took)
        free.discard(took)
        have = sorted(set(have) | {took})
    return picked


def _stills(rows, clip):
    """THE LOOK GUARD's measure: the stretches without a clip, in seconds of the voice-over -> [(its first row's start, its last
    row's end, its row indexes)]; a graphic or a screenshot row breaks none (only a clip is a moving picture)"""
    out, cur = [], []
    for i in range(len(rows) + 1):
        if i < len(rows) and i not in clip:
            cur.append(i)
        elif cur:
            out.append((rows[cur[0]]["t"], rows[cur[-1]]["t"] + rows[cur[-1]]["dur"], cur))
            cur = []
    return out


def balance_pass(shots, bal, words, st=None, total=None, note=None, log=print, utpl=(), news=False):
    """THE BALANCE's DETERMINISTIC post-pass (studio/brain.py's module text; the plan's repair step - finish - with its switch on): the
    planner ignores ratios, so the kinds are decided here from each shot's clip_need (its planner's tag, else need_guess).
      - a shot whose template is one of the style's own-page devices (studio.review _devices: a map, chart, timeline, document,
        quote that draws its own page and needs no picture of the shot) is a GRAPHIC row: a card shot, no footage (0 s)
      - K = brain.clips_for on the real rows (N, G) with the decision's c, p and budget, between F and M (F = the decision's floor
        and never under the protected slots); the member's more-photos yes / no: F / M (THE LOOK GUARD below adds its
        clips over a yes's F too); a sample: the clip share of its full video
      - the image-led end (K under IMAGE_LED x M, never a clip-led style - brain.clip_led: a measured share of 50 % or more): Rule
        0 - a stat / document / place / list / cta line never gets a clip; the hook window first, at about twice the body's clip
        share; then the action / real event footage lines THE PLANNER tagged (protected: never demoted, and K never under them - a
        line need_guess read as one only scores: its guesses were mostly wrong, 2026-12-02 review); the rest spread over the video
        (_gap_pick: the longest stretch without a clip first); runs of RUN_IMG non-clip rows at most (a stretch of Rule 0 lines and
        graphics alone may run on). A clip-led balance: no Rule 0, runs of RUN_CLIP
      - THE LOOK GUARD (2026-12-03, the timed A/B: the budget alone left 38 % of the first minute on clips and 10 stretches over
        30 s without one), last, at both ends, adding clips up to M: clips on HOOK_CLIP of the first HOOK_S' seconds (the
        best-scored lines first), then no stretch without a clip longer than GAP_S seconds of the voice-over (_stills; the
        longest first: one clip on its best-scored line that leaves both pieces under GAP_S, else on the line nearest its
        middle). The look wins over the budget: K may rise above it - the record says both ("budget_clips", "guard") and
        est_min / why are made from the final count. At M the first minute still comes first: a line there takes the slot of
        the weakest clip after it - never a protected one, nor one whose slot would leave a run over the run rule or a stretch
        over GAP_S (K kept; the record's "moved"). Only a row that may be a clip is taken (a Rule 0 line, a graphic, a
        screenshot keep their kind): a stretch of those alone, or one M stops, stays and is said ("gap_left", the [plan] line)
      - a clip row becomes "video", the rest "image" with a beat (a photo of what its line names - a line that names nothing: its
        scene; a screenshot stays one; a clip's searches lose their footage words - queries_planned keeps them) or the graphic's
        card. Every shot keeps its "clip_need".
    -> the plan's "balance" record ({clips, shots, graphics, photos, profile, led, why, ...}); shots changed in place"""
    from studio import brain as _B
    note = note or (lambda kind, msg: None)
    rows = [{"s": s} for s in sorted((x for x in shots if isinstance(x, dict)), key=_shot_t)]
    n = len(rows)
    if not n:
        return {}
    total = float(total if total is not None else (_shot_t(rows[-1]["s"]) + 5.0))
    devs = set()
    if st:
        try:
            from studio import review as _RV
            devs = set(_RV._devices(st, utpl))
        except Exception:                              # noqa: BLE001 - (no device read: every row searches footage or a photo)
            devs = set()
    W = [w for w in (words or []) if isinstance(w, dict)]
    prev = None
    for i, r in enumerate(rows):
        s = r["s"]
        a = _shot_t(s)
        b = _shot_t(rows[i + 1]["s"]) if i + 1 < n else total
        said = " ".join(str(w.get("w", "")) for w in W if a - 0.05 <= float(w.get("s") or 0) < b - 0.05)
        nw = bool(s.get("entry")) and s.get("entry") != prev
        prev = s.get("entry")
        nd = need_norm(s.get("clip_need"))
        r.update(t=a, dur=b - a, need=nd or need_guess(s, said, a, nw, news), by="planner" if nd else "code",
                 graphic=isinstance(s.get("template"), dict) and s["template"].get("type") in devs,
                 fixed=bool(s.pop("_tplkind", False)))
    g = sum(1 for r in rows if r["graphic"])
    share_m = float(bal.get("ceil_share") or _B.CEIL)
    fl = float(bal.get("floor_share") or (float(bal.get("floor") or 0) / max(1, int(bal.get("shots") or 1))) or _B.FLOOR)
    ceil_n = max(0, min(n - g, int(share_m * n + 0.5)))
    floor_n = min(ceil_n, max(1, int(fl * n + 0.5)))
    member = bal.get("member")
    mixd = bal.get("mix") if isinstance(bal.get("mix"), dict) else None   # (2026-12-04) THE MIX: a fixed level is its share of the
    mv = mixd.get("value") if mixd else None           #  real rows, between F and M (brain.mix_k); auto: the budget below
    if mixd and mv not in (None, "auto"):
        k = _B.mix_k(mv, n, g, None, None, None, floor_n, ceil_n)[0]
    elif member is True:
        k = floor_n
    elif member is False:
        k = ceil_n
    elif bal.get("from_full") and _num_ok(bal.get("share")):
        k = max(floor_n, min(ceil_n, int(float(bal["share"]) * n + 0.5)))
    else:
        k = _B.clips_for(n, g, float(bal.get("c") or _B.C_SLOW), float(bal.get("p") or _B.P_PHOTO),
                         float(bal.get("budget") or _B.BUDGET_MIN), floor_n, ceil_n)
    img = k < _B.IMAGE_LED * ceil_n and not _B.clip_led(share_m, bal.get("measured"))   # (a clip-led style keeps its look)
    for r in rows:
        r["ok"] = (not r["graphic"] and not r["fixed"] and r["s"].get("kind") != "screenshot"
                   and not (img and r["need"] in _B.RULE0))
        r["score"] = 12 if (img and r["need"] == "section_start") else _NEED_SCORE.get(r["need"], 50)
    ok_i = [i for i, r in enumerate(rows) if r["ok"]]
    prot = [i for i in ok_i if rows[i]["need"] in _B.PROTECT and rows[i]["by"] == "planner"]   # (the planner's own tags only)
    hook_sel = []
    if img and k:                                      # the hook window: about twice the body's clip share (image-led references)
        hk = [i for i in range(n) if rows[i]["t"] < _B.HOOK_S]
        b_share = k / float(2 * len(hk) + (n - len(hk))) if hk else 0.0
        want_h = min(len([i for i in hk if rows[i]["ok"]]), int(2 * b_share * len(hk) + 0.5), k)
        hook_sel = sorted((i for i in hk if rows[i]["ok"]), key=lambda i: (-rows[i]["score"], rows[i]["t"]))[:want_h]
    must = list(dict.fromkeys(hook_sel + prot))
    k = min(ceil_n, len(ok_i), max(k, min(len(must), ceil_n)))   # (F = the protected slots: never fewer clips than them, up to M)
    chosen = sorted(must, key=lambda i: (-rows[i]["score"], rows[i]["t"]))[:k]
    keep = set(chosen)                                 # (protected: never demoted by the runs below)
    chosen += _gap_pick(rows, ok_i, chosen, k - len(chosen), total)
    clip = set(chosen)
    run_max = _B.RUN_IMG if img else _B.RUN_CLIP
    for _guard in range(n):                            # runs of non-clip rows: the best row inside a long run becomes a clip,
        runs_, cur = [], []                            #  the weakest unprotected clip elsewhere gives its slot back (K kept)
        for i in range(n):
            if i in clip:
                if cur:
                    runs_.append(cur)
                cur = []
            else:
                cur.append(i)
        if cur:
            runs_.append(cur)
        long_ = [x for x in runs_ if len(x) > run_max and any(rows[i]["ok"] for i in x)]
        if not long_:
            break
        x = long_[0]
        mid = (rows[x[0]]["t"] + rows[x[-1]]["t"]) / 2.0
        up = max((i for i in x if rows[i]["ok"]), key=lambda i: (rows[i]["score"], -abs(rows[i]["t"] - mid)))

        def free_ok(j):                                # (its slot back: no run longer than run_max around it then)
            lo_ = hi_ = 0
            q = j - 1
            while q >= 0 and q not in clip:
                lo_, q = lo_ + 1, q - 1
            q = j + 1
            while q < n and q not in clip:
                hi_, q = hi_ + 1, q + 1
            return lo_ + 1 + hi_ <= run_max
        down = [j for j in clip if j not in keep and not (x[0] - 1 <= j <= x[-1] + 1) and free_ok(j)]
        clip.add(up)
        keep.add(up)
        if down:
            clip.discard(min(down, key=lambda j: (rows[j]["score"], -rows[j]["t"])))
        elif len(clip) > ceil_n:
            clip.discard(up)
            break
    k_bud = len(clip)                                  # THE LOOK GUARD (the docstring): clips added from here, up to M - the look
    hw = max(1e-6, min(_B.HOOK_S, total))              #  wins over the budget; only an ok row is taken, no protected one demoted
    in_h = lambda i: max(0.0, min(rows[i]["t"] + rows[i]["dur"], hw) - rows[i]["t"])   # (a row's seconds inside the hook window)
    got, moved = sum(in_h(i) for i in clip), 0

    def spare():                                       # (at M the first minute still comes first: the weakest clip after it
        def fine(j):                                   #  gives its slot back - never a kept / protected one, and neither a run
            lo = hi = j                                #  over run_max nor a stretch over GAP_S where it was; K kept)
            while lo > 0 and lo - 1 not in clip:
                lo -= 1
            while hi + 1 < n and hi + 1 not in clip:
                hi += 1
            return hi - lo + 1 <= run_max and round(rows[hi]["t"] + rows[hi]["dur"] - rows[lo]["t"], 2) <= _B.GAP_S
        c_ = [j for j in clip if rows[j]["t"] >= _B.HOOK_S and j not in keep and fine(j)]
        return min(c_, key=lambda j: (rows[j]["score"], -rows[j]["t"])) if c_ else None
    for i in sorted((i for i in ok_i if rows[i]["t"] < _B.HOOK_S and i not in clip and in_h(i) > 0),   # (a 0-s row adds none)
                    key=lambda i: (-rows[i]["score"], rows[i]["t"])):
        if got >= _B.HOOK_CLIP * hw * (1 - 1e-9):      # 1. the first minute: clips on HOOK_CLIP of its seconds
            break
        if len(clip) >= ceil_n:                        #    (at M: a later clip's slot, else it stays short and is said)
            j = spare()
            if j is None:
                break
            clip.discard(j)
            moved += 1
        clip.add(i)
        got += in_h(i)
    while len(clip) < ceil_n:                          # 2. no stretch without a clip over GAP_S: the longest first, one clip in
        long_ = [z for z in _stills(rows, clip)        #    it - its best-scored row that leaves both pieces under GAP_S, else
                 if round(z[1] - z[0], 2) > _B.GAP_S and any(rows[i]["ok"] for i in z[2])]   # the row nearest its middle
        if not long_:
            break
        a, b, x = max(long_, key=lambda z: (z[1] - z[0], -z[0]))
        side = lambda i: max(rows[i]["t"] - a, b - rows[i]["t"] - rows[i]["dur"])   # (the longer piece a clip on row i leaves)
        clip.add(min((i for i in x if rows[i]["ok"]),
                     key=lambda i: ((0, -rows[i]["score"], side(i)) if side(i) <= _B.GAP_S else (1, side(i), -rows[i]["score"]))
                     + (rows[i]["t"],)))
    stl = _stills(rows, clip)
    left = [z for z in stl if round(z[1] - z[0], 2) > _B.GAP_S]   # (what the guard could not break: said, never hidden)
    out = {"video": 0, "image": 0, "screenshot": 0, "card": 0}
    for i, r in enumerate(rows):
        s, was = r["s"], r["s"].get("kind")
        s["clip_need"] = r["need"]
        if r["graphic"]:
            kind = "card"
        elif r["fixed"] or was == "screenshot":
            kind = was
        elif i in clip:
            kind = "video"
        else:
            kind = "image"
        if kind != was:
            note("balance", f"shot at {r['t']:.1f} s: {was} -> {kind} (the balance: {r['need']}"
                            + (", a graphic of the style's own" if kind == "card" else "") + ")")
        if kind == "card":
            s["kind"], s["overlays"] = "card", []
            s.pop("beat", None)
        elif kind == "video":
            s["kind"] = "video"
            s.pop("beat", None)
        elif kind == "image":
            if was == "video":
                qs = _photo_queries(s.get("queries"))
                if qs != list(s.get("queries") or []):
                    s.setdefault("queries_planned", list(s.get("queries") or []))
                    s["queries"] = qs
            s["kind"] = "image"
            if str(s.get("beat") or "") not in BEAT_KEYS:
                s["beat"] = _NEED_BEAT.get(r["need"], "detail")
        out[kind] = out.get(kind, 0) + 1
    blocks = [r["t"] for i, r in enumerate(rows) if r["s"]["kind"] == "video" and (i == 0 or rows[i - 1]["s"]["kind"] != "video")]
    gaps = sorted(b - a for a, b in zip(blocks, blocks[1:]))  # (where each clip block starts: the references' rhythm is one about
    block_s = round(gaps[len(gaps) // 2], 1) if gaps else None   #  every BLOCK_S at the image-led end - said for the timed A/B)
    rec = {"clips": out["video"], "shots": n, "graphics": out["card"], "photos": out["image"] + out["screenshot"],
           "c": bal.get("c"), "p": bal.get("p"), "profile": bal.get("profile"), "led": "image" if img else "clip",
           "protected": len([i for i in prot if i in clip]), "hook": sum(1 for i in clip if rows[i]["t"] < _B.HOOK_S),
           "rule0": sum(1 for r in rows if img and r["need"] in _B.RULE0), "tagged": sum(1 for r in rows if r["by"] == "planner"),
           "block_s": block_s, "today_min": bal.get("today_min"), "by": bal.get("by") or "brain", "member": bal.get("member"),
           "measured": bool(bal.get("measured")), "budget_clips": k_bud, "guard": len(clip) - k_bud, "moved": moved,
           "hook_share": round(sum(in_h(i) for i in clip) / hw, 3), "gap_s": round(max([z[1] - z[0] for z in stl] or [0.0]), 1),
           "gap_left": len(left), **({"mix": dict(bal["mix"])} if mixd else {})}
    rec["est_min"] = round(_B.balance_est(rec), 1)
    rec["why"] = _B.balance_line(rec)
    short = rec["hook_share"] < _B.HOOK_CLIP           # (the first minute under its share: M stopped the guard, or no line is left)
    open_h = any(rows[i]["t"] < _B.HOOK_S and i not in clip and in_h(i) > 0 for i in ok_i)   # (M stopped a line there)
    n_cap = sum(1 for z in left if any(rows[i]["ok"] for i in z[2]))   # (stretches left a clip could break: only M stopped those)
    n_r0 = len(left) - n_cap                           # (... and stretches of lines that never show a clip: no ceiling stopped them)
    top0 = n_r0 and not any(rows[i]["ok"] for i in max(left, key=lambda z: z[1] - z[0])[2])   # (the longest left is one of these)
    r0_ = (f" for {n_cap} of them, {n_r0} hold{'s' if n_r0 == 1 else ''} only lines that never show a clip"
           + (" - the longest" + (" is one of these" if n_r0 > 1 else "") if top0 else "")) if n_cap and n_r0 else ""
    at_m = f"the style's ceiling of {ceil_n} clip{'s' if ceil_n != 1 else ''}"
    look = ((f"; the look guard: +{rec['guard']} clip{'s' if rec['guard'] != 1 else ''} over the budget's {k_bud}" if rec["guard"]
             else "; the look guard: no clip added" if moved else "; the look guard: no clip to add")
            + (f", {moved} moved into the first minute from later lines ({at_m} kept)" if moved else "")
            + f" - the first minute {100 * rec['hook_share']:.0f} % clips"
            + ((f" ({at_m} is reached)" if open_h else " (every line there that may show a clip has one)") if short else "")
            + (f", no stretch over {_B.GAP_S:.0f} s without a clip (the longest {rec['gap_s']:.0f} s)" if not left else
               f", {len(left)} stretch{'es' if len(left) > 1 else ''} over {_B.GAP_S:.0f} s without a clip left (the longest "
               f"{rec['gap_s']:.0f} s): " + (f"{at_m} is reached" + r0_ if n_cap else
                                             "only lines that never show a clip there - number / document / place / list lines, "
                                             "graphics, screenshots")))
    head = "[plan] the balance: "
    if mixd:                                           # (THE MIX's level heads the line - studio/mix.py)
        from studio import mix as _MX
        head = f"[plan] the mix ({_MX.label(mv)}): "
    log(f"{head}{rec['why']} ({rec['protected']} action / real event footage lines the planner tagged"
        + (f", {rec['hook']} in the hook window" if img else "")
        + (f"; a clip block about every {block_s:.0f} s (the references: about every {_B.BLOCK_S:.0f} s)" if img and block_s else "")
        + look + f"; {out['image']} photos"
        + (f", {out['screenshot']} screenshots" if out["screenshot"] else "") + f", {out['card']} motion graphics"
        + (f"; Rule 0: {rec['rule0']} number / document / place / list / call-to-action lines never search a clip" if img else "")
        + f"; clip_need from the planner on {rec['tagged']} of {n} shots, read in code on the rest)")
    return rec


def _num_ok(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def replan_sig(plan):
    """a plan's shots as a re-plan compares them: [id, start, kind, searches] each (None: no plan that can be read). Not the same
    as the plan before = ANOTHER plan: the planner agents' merge sets the earlier plan's footage aside (sources.json - its clips are
    keyed by the old shot ids) and finish() starts the footage review's count of full rounds over (review.rounds_reset - the stop
    rule); the same shots planned again keep both"""
    try:
        return [(s.get("id"), round(float(s.get("start", 0)), 2), s.get("kind"), list(s.get("queries") or []))
                for s in (plan or {}).get("shots") or []]
    except (AttributeError, TypeError, ValueError):
        return None


CAPTION_OWN = ("caption_look", "caption_words", "caption_upper", "caption_pop", "caption_rest")


def caption_default(plan, root=None):
    """(2026-12-08, the owner's new subtitles) a plan made from now on gets the minimal subtitles: "caption_look": "minimal" (one
    line of the words as written, white in a dark box at the bottom, no pop - studio/hf_build.CAP_MINI) and "caption_words":
    "sentence" (the line follows the sentence and leaves in a pause) - unless its style brings a subtitle key of its own (any of
    CAPTION_OWN set, or word_captions on: the style's look is kept, no key written). The switch (studio/switches.py "subtitles", on
    the editor tab): this PC's (flags.minisubs - the gear's Settings, RONA_MINISUBS) and this video's own (its request's
    options.engine_off - More choices); off = the usual bold subtitles. The mark "caption_default" ("minimal" / "off") lets
    switches.set_video change a planned video later. Written into plan.json, so the render parts, captions.srt and the Premiere
    export cut the same lines; a video planned before keeps the subtitles it had. -> True when written"""
    if not isinstance(plan, dict) or any(plan.get(k) is not None for k in CAPTION_OWN) or plan.get("word_captions"):
        return False
    try:                                               # (Muse autopilot, 2026-12-16) the sheet's Captions "kinetic": the bold
        with open(os.path.join(root or "", "job.json"), encoding="utf-8") as _fh:   # word-by-word subtitles (the spoken word lit in
            _mode = ((json.load(_fh) or {}).get("options") or {}).get("caption_mode")  # the accent), never the minimal line
    except (OSError, ValueError, AttributeError):
        _mode = None
    if _mode == "kinetic":
        plan["caption_look"], plan["caption_default"] = "pop", "off"
        return False
    try:
        from studio import switches as _sw
        on = _sw.acts("subtitles") and "subtitles" not in _sw.video_off(root)
    except Exception:                                  # noqa: BLE001 - a switch that cannot be read: the usual subtitles (the safe side)
        on = False
    if not on:
        plan["caption_default"] = "off"
        return False
    plan["caption_look"], plan["caption_words"], plan["caption_default"] = "minimal", "sentence", "minimal"
    return True


def finish(slug, P, shots, accent="#F5A524", background="#0B1220", captions=False, channel=None, log=print, detail=False, allow=()):
    """validate / repair the planned shots of the WHOLE video (Gemini's parts or the planner agents' parts) and write plan.json.
    Every change is counted in one summary line; detail=True (the agents' merge) logs each one. The GTA UI end screen is
    taken off its shot first and placed last, on the final shots (end_screen: the video's last 6-20 s, each placement said)."""
    wd, starts, subject, st, com, com_by = P["wd"], P["starts"], P["subject"], P["st"], P["com"], P["com_by"]
    min_gap, split_over, fast = P["min_gap"], P["split_over"], P["fast"]
    img1 = bool(P.get("image_first"))                  # the image-first plan flag: stills may run up to IMAGE_RUN in a row
    bal = P["balance"] if isinstance(P.get("balance"), dict) and P["balance"].get("clips") is not None else None
    #                                                    (THE BALANCE, its switch on - studio/brain.py: the kinds are decided by
    #                                                     balance_pass below, so no run rule here; each shot keeps its clip_need)
    from studio import gate as _g                      # a non-English transcript (2026-11-16, bug mwf3kh6m): each shot keeps its
    keep_en = _g.foreign(P.get("lang"))                # English caption "must_show_en" (the footage checks read it; must_show stays
    #                                                    the title card) - an English plan never gets one
    root = os.path.join("projects", slug)
    said = {}

    def note(kind, msg):                               # one counter per kind of change; each change itself only with detail - a
        said[kind] = said.get(kind, 0) + 1             # switched-off device's drop always (its own plain line: check_template),
        if detail or kind in ("off", "taste", "endscreen"):   # a template the member's taste never wants, and where the end
            log(f"[plan] {msg}")                       # screen goes or why it goes (kind "endscreen")

    def snap(t):
        return min(starts, key=lambda x: abs(x - float(t)))
    allw = wd["words"]

    shots = sorted(shots, key=lambda x: float(x.get("start", 0)))
    es_req = []                                        # (2026-11-26) the GTA UI end screen: a shot that asks for it hands it
    for i, s in enumerate(shots):                      # over here and goes on without it (the snap + short-shot merge below
        tp_es = s.get("template")                      # dropped it with its shot, the split cut it to a 3 s piece) - end_screen
        if isinstance(tp_es, dict) and tp_es.get("type") == END_SCREEN:   # places it on the FINAL shots, after the split
            es_req.append((float(s.get("start", 0)), tp_es))
            shots[i] = {k: v for k, v in s.items() if k != "template"}   # (a copy: the caller's shot stays as it was)
    ends = {}
    for i, s in enumerate(shots):
        ends[id(s)] = float(shots[i + 1]["start"]) if i + 1 < len(shots) else wd["duration"] + 1
    try:
        from studio import user_styles as _us
        _utpl = set(_us.template_names())              # once (it loads every member style's module)
    except Exception:
        _utpl = set()
    try:                                               # (2026-11-23, Reaper Intelligence 1d) the templates the member's taste never
        from studio import taste as _taste, plan_agents as _pa   # wants in this video (its snapshot): dropped below, said one by
        _never = _taste.never(slug, root=root, base=_pa.base_templates(st),   # one - never this style's base footage template (the
                              known=lambda n: known_template(n, _utpl))       # plain footage every other shot stands on: it stays)
    except Exception:                                  # noqa: BLE001 - a broken taste file never stops the plan
        _never = set()
    fixed = []
    for s in sorted(shots, key=lambda x: float(x.get("start", 0))):
        t = snap(s.get("start", 0))
        if fixed and abs(fixed[-1]["start"] - t) < min_gap:      # too short -> merge into previous
            note("short", f"shot at {t:.1f} s dropped: {abs(t - fixed[-1]['start']):.1f} s after the one before (min {min_gap:g} s) "
                          f"- the shot before runs on")
            continue
        qs = s.get("queries") or []
        qs = [q for q in ([qs] if isinstance(qs, str) else qs if isinstance(qs, list) else []) if isinstance(q, str) and q.strip()][:3]
        cq = list(dict.fromkeys(clean_query(q) for q in qs))
        if cq != qs:
            note("clean", f"shot at {t:.1f} s: searches cleaned {qs} -> {cq}")
            qs = cq
        en = " ".join(str(s.get("must_show_en") or "").split()) if keep_en else ""
        if not qs:                                          # (a non-English plan: its English caption - 2026-11-16 review)
            qs = [f"{subject} footage" if subject else ((en or str(s.get("must_show") or "")).strip()[:60] or "documentary b-roll")]
            note("queries", f"shot at {t:.1f} s had no queries -> {qs[0]!r}")
        ovs = check_overlays(s.get("overlays", []), t,          # spelled-out numbers count, a text where hf_build draws one (strict)
                             lambda: spoken_numbers(allw, float(s.get("start", 0)), ends[id(s)], spelled=True), note, log, strict=True)
        kind = s.get("kind") if s.get("kind") in ("video", "image", "screenshot") else "video"
        if kind != s.get("kind"):
            note("kind", f"shot at {t:.1f} s: kind {s.get('kind')!r} -> video")
        url = str(s.get("url") or "").strip()
        if kind == "screenshot" and not url.startswith("https://en.wikipedia.org/wiki/"):
            kind = "image"
            note("kind", f"shot at {t:.1f} s: screenshot without an en.wikipedia URL -> image")
        run = 0                                             # the non-video shots right before this one
        for x in reversed(fixed):
            if x["kind"] == "video":
                break
            run += 1
        if kind != "video" and not bal and run >= (IMAGE_RUN if img1 else 1):
            note("kind", f"shot at {t:.1f} s: {kind} after " + (f"{run} stills in a row -> video (image-first: at most {IMAGE_RUN})"
                                                               if img1 else f"a {fixed[-1]['kind']} -> video (never two non-video shots in a row)"))
            kind = "video"                                  # never two non-video shots in a row (image-first: at most IMAGE_RUN)
        shot = {"start": t, "kind": kind, "queries": qs, "must_show": card_text(s.get("must_show") or qs[0]),
                **({"must_show_en": en} if en else {}), "overlays": ovs}
        if bal and need_norm(s.get("clip_need")):
            shot["clip_need"] = need_norm(s.get("clip_need"))   # (THE BALANCE: what the line needs - balance_pass reads it)
        if not s.get("must_show"):                          # (2026-11-16, bug mwjmxkk5 part 3b) no caption from the planner: its
            shot["ms_search"] = True                        # must_show is its first search - the footage reads it as before (since
            #                                                 2026-11-23 no shot shows its must_show as a card: hf_build holds it)
        b = str(s.get("beat") or "").strip().lower()
        if (kind != "video" or bal) and b in BEAT_KEYS:
            shot["beat"] = b                                # the line's beat: the still-move picker reads it (studio/stillmotion.py;
            #                                                 THE BALANCE: kept on a clip too - balance_pass drops it there)
        bn = s.get("burn")
        if bn is True or (isinstance(bn, str) and bn.strip().lower() in BURN_KEYS):
            shot["burn"] = bn if bn is True else bn.strip().lower()   # a flash into this shot's cut (hf_build.burn_for)
        tpl_ = s.get("template")
        if P.get("scenes") and isinstance(tpl_, dict) and tpl_.get("type") == "reaper_scene":   # (RI phase 3 SC2: its own check,
            from studio import scenes as _scn                                                  #  never the style's catalog)
            r_ = _scn.check(tpl_)
            tp, need = (r_["scene"] if r_["ok"] else None), None
            if not r_["ok"]:
                note("template", f"shot at {t:.1f} s: its scene dropped - {'; '.join(r_['why'][:2])}")
        else:
            tp, need = check_template(s.get("template"), st, t, note, channel, _utpl, project={"root": root})
        if tp is not None and tp.get("type") in _never:
            note("taste", f"shot at {t:.1f} s: its template {tp['type']} dropped - the member's taste: never {tp['type']}")
            tp = None
        if tp is not None:
            shot["template"] = tp
            if need:
                shot["kind"] = need                         # an item card is a photo shot
                if bal:
                    shot["_tplkind"] = True                 # (THE BALANCE: its template decides its kind - balance_pass keeps it)
        if kind == "screenshot":
            shot["url"] = url; shot["layout"] = "inset"
        fixed.append(shot)
    # ---- enforce the style's cutting rhythm: a shot longer than split_over is split into 2-4 shots, each with its own search term
    def snap_word(t):
        return min(allw, key=lambda w: abs(w["s"] - t))["s"]
    split = []
    cap_, hook_cap = max_shot()
    from studio import brain as _Bh
    for i, s in enumerate(fixed):
        end = fixed[i + 1]["start"] if i + 1 < len(fixed) else wd["duration"] + 0.4
        dur = end - s["start"]
        in_hook = bool(hook_cap) and s["start"] < _Bh.HOOK_S       # (RONA_HOOK_SHOT) the first minute cuts faster
        so_ = min(split_over, hook_cap + 0.5) if in_hook else split_over
        if P.get("scenes") and (s.get("template") or {}).get("type") == "reaper_scene":   # (a scene judged BEFORE the split: one
            from studio import scenes as _scn                                            #  that drops leaves its shot to the split)
            r_ = _scn.check(s["template"])
            why_ = "; ".join(r_["why"][:2]) if not r_["ok"] else _scn.said(r_["scene"], allw, s["start"], end)
            if why_:
                s.pop("template", None)
                note("template", f"shot at {s['start']:.1f} s: its scene dropped - {why_}")
            elif dur <= 2 * split_over:                  # (kept whole up to 2 x the split length: its items' words in one
                split.append(s); continue                #  shot; a longer one splits, piece 0 keeps it - judged again)
        if dur <= so_:
            split.append(s); continue
        # as many pieces as the length needs (test 8: a 157 s gap in a sparse Gemini answer was cut into 3 x 52 s - a page and two
        # number cards held for 2.5 min; the old cap was 3 pieces, 4 in fast styles)
        n = max(2, round(dur / (3.2 if fast else 5.5)))
        if cap_ or in_hook:                              # (RONA_MAX_SHOT / RONA_HOOK_SHOT) pieces of about 80 % of the cap
            n = max(2, -(-dur // (0.8 * (hook_cap if in_hook else cap_))))
            n = int(n)
        if s.get("template", {}).get("type") == "item_card":       # card holds ~3.5 s, then footage of that item
            n = max(2, round(dur / 3.5))
        cuts = [s["start"]] + [snap_word(s["start"] + dur * j / n) for j in range(1, n)]
        cuts = sorted(set(round(c, 2) for c in cuts))
        note("split", f"shot at {s['start']:.1f} s ({dur:.1f} s, over {so_:g} s) cut into {len(cuts)} shots")
        qs = s["queries"]
        from studio import subjectpool as _sp
        for j, c in enumerate(cuts):
            c_end = cuts[j + 1] if j + 1 < len(cuts) else end
            # a piece searches the names SAID over it first - whole names (_span_names), and only when its parent's searches do
            # not hold them already ("Snowball Earth" is in them: the parent's searches, rotated); a new name gets the parent's
            # visual noun ("Texas and Pacific tracks"), and a bare name is never a piece's must_show (member report 2026-11-10:
            # the piece 'Earth' searched and was judged against 'Earth' - Lil Dicky's "Earth", Nat Geo's "Earth 101")
            new = [x for x in _span_names(allw, c, c_end) if not any(_sp.has_name(q, x) for q in qs)] if j else []
            heard = _fix_typos(_span_query(allw, c, c_end, subject)) if new else ""   # a piece searches what is SAID over it first
            noun = _visual_noun(s.get("must_show")) if heard else ""
            if noun and noun not in heard.lower():
                heard = f"{heard} {noun}"
            rot = (qs[j % len(qs):] + qs[:j % len(qs)]) if (j and qs) else qs
            sub = {"start": c, "kind": s["kind"] if j == 0 else "video",
                   "queries": list(dict.fromkeys(([heard] if heard else []) + list(rot))),
                   "must_show": s.get("must_show") if j == 0 or not (heard and noun) else heard, "overlays": []}
            if s.get("must_show_en") and sub["must_show"] == s.get("must_show"):
                sub["must_show_en"] = s["must_show_en"]     # (2026-11-16: its parent's caption - its English too)
            if j and sub["must_show"] == s.get("must_show"):
                sub["ms_parent"] = True                     # its parent's words: fetch judges its picture by them AND its own
                #                                             searches (the must_show alone was written for the first piece)
            if sub["must_show"] != s.get("must_show") or s.get("ms_search"):
                sub["ms_search"] = True                     # (2026-11-16, bug mwjmxkk5 part 3b) its own search (the names said
                #                                             over it + its parent's noun) or its parent's copied one: no caption
            if j == 0 and s.get("url"):
                sub["url"] = s["url"]; sub["layout"] = s.get("layout", "inset")
            if j == 0 and s.get("template"):
                sub["template"] = s["template"]
            if s.get("clip_need"):                          # (THE BALANCE, its switch on: a piece says what its parent's line needs)
                sub["clip_need"] = s["clip_need"]
            if j == 0 and s.get("_tplkind"):
                sub["_tplkind"] = True
            if j == 0 and bal and s.get("beat"):
                sub["beat"] = s["beat"]
            for o in s["overlays"]:
                ta = s["start"] + o["at"]
                if c - 0.01 <= ta < c_end:
                    o2 = dict(o); o2["at"] = max(0.3, ta - c); sub["overlays"].append(o2)
            split.append(sub)
    fixed = split
    # (2026-11-26) the end screen the shots asked for (es_req above): on the video's last 6-20 s of the FINAL shots, said
    fixed = end_screen(fixed, allw, starts, wd["duration"] + 0.4, st, note, req=es_req, never=_never,
                       check=lambda tpl, t: check_template(tpl, st, t, note, channel, _utpl, project={"root": root}))
    if not fixed or fixed[0]["start"] > 1.0:
        qs0 = [f"{subject} footage", f"{subject} b-roll"] if subject else (list(fixed[0]["queries"]) if fixed else ["documentary b-roll"])
        fixed.insert(0, {"start": starts[0], "kind": "video", "queries": qs0, "must_show": "establishing", "overlays": []})
        note("opening", "no shot at the start: an establishing shot added at 0.0 s")
    fixed[0]["start"] = 0.0
    from studio import subjectpool as _sp
    sw = _sp.subject_word(subject)                     # its distinctive word ("Great Molasses" -> "molasses", never "great")
    for s in fixed:                                   # subject-specific searches first, generic fallbacks last
        s["queries"] = sorted(s["queries"], key=lambda q: sw not in q.lower()) if sw else s["queries"]
    seen_url = set()                                   # one website page once: test 5's plan showed the same Wikipedia page 3 times
    for s in fixed:
        if s.get("kind") == "screenshot" and s.get("url"):
            if s["url"] in seen_url:
                s["kind"] = "image"; s.pop("url", None); s.pop("layout", None)
                note("kind", "a website page shown again: a photo of its subject instead")
            seen_url.add(s.get("url"))
    for i, s in enumerate(fixed, 1):
        s["id"] = i
    scene_seed = ""
    if P.get("scenes"):                                # (RI phase 3 SC2: each scene checked on what its shot says, its form
        from studio import scenes as _scn              #  frozen from the video's seed - on the FINAL shots)
        scene_seed = _scn.finish_pass(slug, fixed, allw, wd["duration"], note)
    if P.get("topic"):                                 # a topic explainer: no subject glued onto lines that do not say it
        unlock_queries(fixed, wd["words"], subject, log)
    plan_nofilm(fixed, allw, com, log)                 # gap 32: the lines no camera filmed (an extinct animal, deep time)
    no_items_teaser(fixed, note)                       # a teaser of the item cards' photos in a video without item cards
    number_chapters(fixed, note)                       # on the FINAL shots: after every drop above
    plan = {"subject": subject, "da": {"accent": accent, "background": background, "text": "#FFFFFF"}, "captions": captions, "shots": fixed}
    plan["ms_marked"] = True                           # (2026-11-16 review, bug mwjmxkk5 part 3b) every copied search above is marked
    #                                                    "ms_search": an unmarked must_show is the planner's own caption (the review reads it)
    if scene_seed:
        plan["scene_seed"] = scene_seed                # (RI phase 3: the video's scene seed - only it is stored)
        from studio import scenes as _scn_
        plan["plan_nonce"] = _scn_.nonce()             # (M1a: this plan's own id - the ledger never mixes two plans of a video)
    if full_subject(subject, P.get("subject_full")):   # gap 14(e): the subject answer before its 2-word cut - fetch's subject films
        plan["subject_full"] = full_subject(subject, P["subject_full"])   # only (plan "subject" and any_license never change by it)
    try:                                               # a top list: each entry's shots search its own name (apply_list)
        _wj = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
        _sc = open(os.path.join(root, "script.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(root, "script.txt")) else None
        apply_list(plan, _wj["words"] if isinstance(_wj, dict) else _wj, log, _sc)
    except (OSError, ValueError, KeyError, TypeError) as e:
        log(f"[plan] list check skipped ({e.__class__.__name__})")
    # the plan check (before the archive anchor adds decades): a weak plan is said loudly and stops the assembly line at its start
    q = plan_quality(plan["shots"], P.get("models"), P.get("part_starts"))
    plan["quality"] = q
    if q["verdict"] == "weak":
        log("[plan] PLAN WEAK - " + "; ".join(q["weak"]))
        if P.get("ask_again") and len(q["weak"]) == sum(_weak(p["model"]) for p in q["parts"]):   # (the model is its only reason)
            log(f"[plan]   FIRST run it once more: python -m studio.plan_gemini {slug} - only the parts a small model wrote are asked "
                f"again, on a big model (about a minute). Still PLAN WEAK after that run: go on with the line below.")
        log(f"[plan]   the footage would miss most lines (test 10: 54 % generic searches -> 126 of 191 shots ended as cards). Re-plan "
            f"with the Claude planner agents: python -m studio.plan_agents split {slug} --subject \"<1-4 words>\" (then the agents "
            f"+ merge), or python -m studio.plan_agents run {slug} (headless). To go on anyway: python -m studio.assembly {slug} --force")
    else:
        log(f"[plan] plan check OK: {q['generic']:.0%} generic video searches")
    if bal:                                            # (2026-12-02) THE BALANCE (studio/brain.py, its switch on): the kinds decided
        try:                                           #  in code from each shot's clip_need - after the list's entries and the plan
            #                                            check (it judges the planner's own searches), before the archive anchor
            #                                            (its decade words go on the clips' searches only)
            plan["balance"] = balance_pass(fixed, bal, allw, st, wd["duration"] + 0.4, note, log, _utpl, news_event(allw))
        except Exception as e:                         # noqa: BLE001 - the balance never stops a plan: its kinds as planned
            log(f"[plan] the balance: skipped ({type(e).__name__}: {str(e)[:120]}) - the shots keep the kinds their planner gave")
            for s_ in fixed:
                s_.pop("_tplkind", None)
    if P.get("archive"):                               # fetch: the subject's photos first; review redo: period-film search words
        plan["archive"] = True
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
            _wj = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
            n = anchor_archive(plan["shots"], _wj["words"] if isinstance(_wj, dict) else _wj)
            if n:
                log(f"[plan] archive: {n} video quer{'y' if n == 1 else 'ies'} without a year / period word got the decade + "
                    f"'archival footage'")
    if P.get("topic"):
        plan["topic"] = True
    if img1:
        plan["image_first"] = True                     # (a re-plan keeps it: image_first() reads it back)
    plan["commentary"] = bool(com)                     # always written (false too): fetch / AI QC / rotate_queries read THIS
    if com_by:                                         # decision and never guess again from a bigger text (the plan's queries);
        plan["commentary_by"] = com_by                 # who: "guess" (app.status show: POSSIBLE), "request", "style" - none =
                                                       # Claude / the member decided it in plan.json (kept as it was)
    if st:                                             # style plan keys: theme, clean cuts + leaks, watermark, topic transitions
        from studio import styles as _styles
        plan.update(_styles.BASE_PLAN); plan.update({k: v for k, v in st.get("plan", {}).items() if k not in ("smash_every", "whip_every")})
        plan["theme"] = st["theme"]; plan["style"] = st["id"]
        th = _user_theme(st["theme"])                  # a member's own / shared style: its cards + overlays in ITS colours
        if th and accent == "#F5A524":                 # (Signal came out orange on navy: the planner's default, not the style)
            plan["da"] = {**plan["da"], "accent": th["accent"], "background": th.get("background") or "#0A0A0A"}
        if channel:
            plan["watermark"] = channel
        transitions(fixed, st)                         # whip-blur / zoom-smash cuts (the style's plan keys)
        try:                                           # (2026-12-03) the photo treatments' record (studio/photofx.py): a style
            from studio import photofx as _pfx         # plan that may get them says so here - no shot is touched, the picks come
            _pfx_rec = _pfx.record(slug, plan)         # after the fetch (the pictures must exist); None = no key at all
            if isinstance(_pfx_rec, dict):
                plan["photofx"] = _pfx_rec
        except Exception as e:                         # noqa: BLE001 - never stops a plan: its photos stay plain
            log(f"[plan] photo treatments: record not written ({type(e).__name__}: {str(e)[:120]})")
        try:                                           # (image engine 2a) design on the footage's record (studio/footdesign.py): a
            from studio import flags as _FL            # style plan made while its switch is on says so here - no shot is touched,
            if _FL.footdesign():                       # the picks come at slice (the clips must exist); off: no key at all
                from studio import footdesign as _fdz
                _fd_rec = _fdz.record(slug, plan)
                if isinstance(_fd_rec, dict):
                    plan["footdesign"] = _fd_rec
        except Exception as e:                         # noqa: BLE001 - never stops a plan: its overlays as planned
            log(f"[plan] design on the footage: record not written ({type(e).__name__}: {str(e)[:120]})")
    caption_default(plan, root)                        # (2026-12-08) the minimal subtitles, unless the style brings its own or the switch is off
    if com:                                            # fetch: all-licence search, official uploads first, no stock (after the
        plan["any_license"] = True                     # style's own plan keys: a reaped style never turns it off)
    elif _licence_choice(slug) == "any":               # (2026-11-30) the member's own choice: every licence for every shot
        plan["any_license"] = True                     # (studio/footage.py - the fetch reads the choice itself too)
        plan["any_license_by"] = "the member's choice"
        log("[plan] footage from every YouTube licence for every shot: the member's own choice (python -m studio.footage)")
    elif (named_subject(subject) or named_lines(fixed) >= 0.4) and not plan.get("any_license") and _licence_choice(slug) != "cc":
        # a NAMED subject (a brand, product, person, place): its real footage is the maker's / press / show films, almost never
        # Creative Commons. Test 5 (Mercury Marine, 2026-11-02): the CC-only first pass missed 31 of 37 shots (dealer reviews
        # with presenters) - all licences from the start, as the niche-brand rule always said. The request's options.license
        # "cc" keeps Creative Commons only; plan.json "any_license_by" says why it is on
        # (2026-11-16, the Smart finder's stage 6: `plan_agents split --subject none` printed "'' is a named subject" - an empty
        # subject is NO subject: there it is the lines that name real things, a top list of named boats - named_lines)
        named = named_subject(subject)
        plan["any_license"] = True
        plan["any_license_by"] = "named subject" if named else "named lines"
        if named:
            log(f"[plan] '{subject}' is a named subject: footage from every YouTube licence (its real films are rarely Creative "
                f"Commons) - options.license \"cc\" in the request keeps Creative Commons only")
        else:
            log(f"[plan] {named_lines(fixed):.0%} of the lines name a real thing (no single named subject - a top list, named "
                f"lines): footage from every YouTube licence (their real films are rarely Creative Commons) - options.license "
                f"\"cc\" in the request keeps Creative Commons only")
        if not P.get("archive") and news_event(allw):    # a hint only (nothing else changes): a news event's open search
            log("[plan] news event: get the real event films with studio.rushes (news / witness / official uploads) - the open "
                "search mostly finds other channels' analysis videos")
        if named and not P.get("archive") and not plan.get("list"):   # member report 2026-11-10: the subject's own films by hand only
            log("[plan] named subject: the footage fetch downloads its own films first (studio.fetch 'subject films': the uploads "
                "of its owners / official or local channels that name it, cut for the shots about it), then every shot searches "
                "as before - plan.json \"subject_films\": false turns that off")
    from studio import joblock; joblock.guard_plan(slug, "write plan.json", allow=allow)   # a fetch started meanwhile: never under it
    try:                                               # (the plan this one replaces - is it the same plan? replan_sig)
        with open(os.path.join(root, "plan.json"), encoding="utf-8") as fh:
            was = json.load(fh)
    except (OSError, ValueError):
        was = None
    json.dump(plan, open(os.path.join(root, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if replan_sig(was) != replan_sig(plan):            # ANOTHER plan: the footage review counts its full rounds from 0 again (the
        from studio import review as _rv               # 2026-11-30 review of the token audit's S8: made again on the same take, a
        if _rv.rounds_reset(root):                     # plan keeps its shots' ids and starts - it inherited the old plan's rounds)
            log("[plan] another plan: its footage review starts at round 1 (the earlier plan's full review rounds no longer "
                "count - review/rounds.json removed)")
    if said:
        names = {"short": "short shots merged", "queries": "shots without queries", "overlay": "overlays dropped", "kind": "kinds changed",
                 "template": "templates dropped", "split": "long shots split", "opening": "opening shot added",
                 "tparams": "templates kept without some of their keys", "chapter": "chapter cards renumbered",
                 "clean": "shots' searches cleaned (narration words / typos)",
                 "off": "switched-off devices dropped (said above)",
                 "taste": "templates the member's taste never wants dropped (said above)",
                 "endscreen": "end screen placements and drops (said above)",
                 "balance": "kinds set by the balance (said above)"}
        log("[plan] repaired: " + ", ".join(f"{v} {names.get(k, k)}" for k, v in said.items()))
    log(f"[plan] {len(fixed)} shots, {sum(len(s['overlays']) for s in fixed)} overlays")
    return plan


def card_detail(slug, n):
    """the plan card's detail after a console plan (this module's command, the planner agents' merge): "N shots" + what the brain
    turned on for this video in plain words ("more photos, by itself (<why>)" - studio.brain card_words, the page runner's own card
    words: an Autopilot video the console makes says it too). Never what stops a plan"""
    try:
        from studio import brain as _B
        with open(os.path.join("projects", slug, "job.json"), encoding="utf-8") as fh:
            jj = json.load(fh)
        pl = None                                    # (THE BALANCE's record in plan.json - what its post-pass made - first)
        with contextlib.suppress(OSError, ValueError), open(os.path.join("projects", slug, "plan.json"), encoding="utf-8") as fh:
            pl = json.load(fh)
        w = _B.card_words(jj, pl)
    except Exception:                                # noqa: BLE001 - (no job.json / unreadable: the shots only)
        w = ""
    return f"{n} shots" + (f" - {w}" if w else "")


def cant_plan_line(slug, e):
    """the ONE line the console prints when Gemini cannot plan now (every key resting or refused, no key, or Gemini's own failure
    after all its tries) - with the planner agents' command, never a traceback"""
    why = e.line if isinstance(e, GK.Resting) else str(e)
    why = re.sub(r"^Gemini planning failed:\s*", "", why).strip() or "no answer"
    return (f"[plan] Gemini can't plan now: {GK.scrub(why)[:400]}. Plan it with the Claude planner agents: python -m "
            f"studio.plan_agents split {slug} --subject \"<1-4 words>\"")


def nudge_once(slug):
    """(2026-11-28, the token audit's S6) the plan step's GEMINI KEY line - the video's ONE nudge when no Gemini key is saved and
    `app.status start` did not say it (studio.gemkeys plan_nudge: 3 minutes or more, never a sample, once per video, never after
    the member's no); its length from words.json, else job.json's audio_seconds; job.json "gemini_nudge" is checked and set under
    the job file's own lock (GK.nudge_mark - the progress bar and the page write job.json too). '' otherwise - never raises"""
    try:
        if GK.saved():
            return ""
        root = os.path.join("projects", slug)
        jp = os.path.join(root, "job.json")
        j = json.load(open(jp, encoding="utf-8"))
        try:
            secs = float((json.load(open(os.path.join(root, "words.json"), encoding="utf-8")) or {}).get("duration") or 0)
        except (OSError, ValueError, TypeError, AttributeError):
            secs = 0.0
        line = GK.plan_nudge(secs or j.get("audio_seconds"), j, slug=slug, proj="projects")
        return line if line and GK.nudge_mark(jp) else ""
    except Exception:                                # noqa: BLE001 - a nudge never stops the plan step
        return ""


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    if len(sys.argv) < 2:
        sys.exit("usage: python -m studio.plan_gemini <slug>   (the request's style, channel, accent and captions come from its job.json)")
    _slug = sys.argv[1]
    _jp, _pp = os.path.join("projects", _slug, "job.json"), os.path.join("projects", _slug, "plan.json")   # like make_plan: from the tool folder
    _o = ((json.load(open(_jp, encoding="utf-8")) if os.path.exists(_jp) else {}).get("options") or {})
    try:                                             # (video-time item 13) the console's plan: its start / end in the time table
        from studio import timetable as _TT
        _tt = _TT.span(_slug, "plan", pdir=os.path.join("projects", _slug), what="Gemini")
    except Exception:                                # noqa: BLE001 - the time table never stops a step
        _tt = contextlib.nullcontext()
    with _tt:
        try:
            make_plan(_slug, accent=_o.get("accent") or "#F5A524", captions=bool(_o.get("captions")), style=_o.get("style"),
                      channel=_o.get("channel") or None)
        except RuntimeError as _e:                   # GK.Resting / NoKey too: one line + the planner agents' command, exit 3
            if not (isinstance(_e, GK.Resting) or str(_e).startswith("Gemini planning failed")):
                raise
            print(cant_plan_line(_slug, _e), flush=True)
            _gn = nudge_once(_slug)                  # (the token audit's S6) no key + a long video: its ONE nudge, if start gave none
            if _gn:
                print(_gn, flush=True)
            sys.exit(3)
    if os.path.exists(_pp):                          # the console's step: the page's bar moves too
        from studio import progress
        progress.set(_slug, "plan", 100, card_detail(_slug, len(json.load(open(_pp, encoding='utf-8'))['shots'])))
