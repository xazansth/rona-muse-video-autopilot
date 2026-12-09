# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Shot plan by parallel Claude planner agents - the console's TEAM pattern (like the footage review): the voice-over is cut in parts
at its chapter beats / longest pauses, one agent per part plans its shots, the merge runs the planner's own checks on the whole
video (studio.plan_gemini.finish - the same validate / repair a Gemini plan gets) -> plan.json.

   python -m studio.plan_agents split <slug> --subject "<1-4 words>" [--parts N]
        -> projects/<slug>/plan_parts/c<k>.prompt.md (each agent's full instructions) + meta.json; then ONE message with N Agent
           calls (subagent_type plan-part: Sonnet without CLAUDE.md - NOT in the background), each "read
           projects/<slug>/plan_parts/c<k>.prompt.md and follow it" - each
           agent writes only plan_parts/c<k>.json. The subject: its most distinctive word first (fetch keeps search hits whose title
           has the subject's first word), kept as written; --subject none = no single subject (every line searches its own names)
   python -m studio.plan_agents merge <slug>   the parts -> plan.json, every change printed (a part missing: NOT DONE, nothing written)
   python -m studio.plan_agents run <slug> [--parts N] [--keep-subject]   the studio's own pipeline (page / Autopilot renders):
        headless claude makes the subject, the parts and the merge (studio.headless) - app/jobs.py s_plan keeps Gemini when it is
        not there. --keep-subject (video-time item 9, studio/replan.py: a WEAK Gemini plan planned again, behind RONA_REPLAN_WEAK):
        the subject and subject_full of the plan.json on disk instead of a 2nd headless subject call - the values the plan check
        judged, item 5's subject films are keyed by them ("Iowa class" for "USS Iowa" would drift)
   python -m studio.plan_agents graphics <slug> [--parts N]   THE GRAPHICS PASS on a finished plan (Gemini's): its shots in parts by
        time (about 22 shots each, a 10-min video ~5, at most 12) -> plan_parts/g<k>.prompt.md + gmeta.json; then ONE message with N
        Agent calls (subagent_type graphics-part: Sonnet without CLAUDE.md - NOT in the background: they all come back in one
        turn) while the footage downloads, each "read projects/<slug>/plan_parts/g<k>.prompt.md and follow it" - each writes only
        plan_parts/g<k>.json = {"shots": [{"id", "template": {...} | null, "overlays": [...]}]}.
        THE GRAPHICS QUOTA: each prompt asks for a MINIMUM of the style's signature devices (not plain captions: maps, charts, time
        jumps, documents, splits, callouts ...) - a reaped style's measured count per minute (research/devices.json, BREAKDOWN.md)
        scaled to the part's length, else 2 a part - and at most 40 % plain captions
   python -m studio.plan_agents graphics-merge <slug> [--partial]   their templates / overlays -> the LATEST plan.json, each through
        the plan's own checks (plan_gemini.check_template / check_overlays), chapters renumbered, the style's cuts redone; a part
        missing / bad = NOT DONE, nothing written (--partial: the others); kinds, queries and footage never change, nor do starts -
        but a card shot whose template's word comes late starts just before that word, the shot before running on over its own
        footage (_card_words, 2026-11-15; studio.slice does it again from the final footage before a render, and the sound brief
        before it: card_times - the merge names the template shots still being fetched, 2026-11-15 review). Then
        each part's device mix (signature / captions / other) against its quota - a WARN when a part has none of the signature
        devices (studio.mapping merges a counter video's mapped animations through the same merge)

Parts: about one per 35 sentences (a 10-min video ~5, a 21-min one ~10; at least 3 from 90 sentences, at most 12), all at once - a
Sonnet planner took 29-32 min on 51-65 sentences in the 2026-10-31 test. A seam sits on a script beat (script.md ## BEATS, a
Script Reaper video) when enough of them fit, else near k/N of the video, always on the sentence with the longest pause around that
time. Each prompt is complete on its own: the planner opens no other file (the test's planners spent ~7 min reading code).
A running `rushes download` of the video's films never blocks the planners (it writes pool/ only); a fetch does.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, hashlib, json, math, os, re, sys, time
from itertools import combinations

from studio import plan_gemini as PG

ALLOW = ("rushes download",)        # joblock: the video's films may download while it is planned (they write pool/ only)
PER_PART = 35                       # sentences per planner, about (fewer shots each = a shorter answer, sooner done)
MAX_PARTS = 12                      # planners at once at most (one message of Agent calls)
# the console's agents (.claude/agents/<name>.md, 2026-11-28 - the token audit's S11): Sonnet without CLAUDE.md, about 10k tokens
# less each - their prompt files are complete on their own (a session that does not list them yet: model "sonnet", as before)
PLAN_AGENT, GFX_AGENT = "plan-part", "graphics-part"   # (the planners', the graphics pass's)
BEAT_WIN, THIRD_WIN = 15.0, 30.0    # s around a beat / around k/N of the video where a seam looks for the longest pause
MIN_SENT = 8                        # sentences per part at least

# (footage round 3, gap 32: the extinct-animal / deep-time bullet is plan_gemini.NOFILM_RULE - one wording for both planners)
HOUSE = """## House rules (CLAUDE.md + the make-video skill)
- LINE CHECK - every shot shows EXACTLY what is being said over it: when the words name a product, person, place, part, number or
  event, the shot shows that exact thing (the named model, not a similar one; the named city, not any city; the named engine, not
  any engine room). A shot that only "fits the mood" is a miss.
- Named subjects first: a line that names a specific ship / person / place / product searches that exact name (real films of it are
  downloaded and cut for it) - never generic stock for it.
- A vague line ("For more than a century, not much changed.", "eight colossal structures now rise from the red dirt", "the oceans
  changed chemically") searches the place, site or thing it is about - "Abilene Texas historic downtown", "Stargate Abilene
  construction drone" - never its abstract words (member report 2026-11-10: "colossal structures rise red dirt" found megastructure
  essays and a manhwa recap). Its must_show names that thing too, never only the line's words.
- """ + PG.NOFILM_RULE + """
- Stay on topic when footage runs out: a still / real photo of the SAME subject, or a map / name / number card on that line - never
  a random shot of something else just to fill the time."""

HEADLESS = """

## HERE: no file tools (this replaces "Your output" above)
You run without tools: do not try to read or write any file. Reply with ONLY the JSON object {{"shots": [...]}} - no other text before
or after it, no one-line summary; it is saved as plan_parts/c{k}.json for you."""


def _dir(slug):
    return os.path.join("projects", slug, "plan_parts")


def _read(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, obj):
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
    for i in range(20):                                # Windows: a reader holding the file open (the fetch, the page) blocks
        try:                                           # the rename for a moment
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 19:
                os.remove(tmp)
                raise
            time.sleep(0.25)


def _write_if(p, obj, raw, first=None):
    """_write, but only while p still holds the bytes `raw` - compared again right before EVERY rename (a reader or a step
    still writing it holds it open on Windows: the rename fails, and a retry must never put an older version back over the one
    that step wrote meanwhile) -> True written, False p changed (nothing written: read it again). first(): run once, right
    after the first compare that holds (graphics-merge's backup of the plan it replaces) - then compared again before the rename"""
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
    try:
        tries = 0
        while True:
            try:
                now = open(p, "rb").read()
            except OSError:
                now = None
            if now != raw:
                return False
            if first:
                first(); first = None
                continue                               # (it took a moment: another write may have landed - compare again)
            try:
                os.replace(tmp, p)
                return True
            except PermissionError:                    # Windows: a reader holding the file open blocks the rename for a moment
                tries += 1
                if tries >= 20:
                    raise
                time.sleep(0.25)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def script_info(slug):
    """script.md of a Script Reaper video: its BEATS [(m:ss seconds, name, the rest of the line)], LENGTH minutes, the SCRIPT
    paragraphs - ([], None, []) without one"""
    try:
        md = open(os.path.join("projects", slug, "script.md"), encoding="utf-8").read()
    except OSError:
        return [], None, []
    def sec(name):
        m = re.search(rf"^##\s*{name}\s*$(.*?)(?=^##\s|\Z)", md, re.M | re.S | re.I)
        return m.group(1) if m else ""
    m = re.search(r"^LENGTH:\s*(\d+(?:\.\d+)?)\s*min", md, re.M | re.I)
    beats = []
    for ln in sec("BEATS").splitlines():
        b = re.match(r"\s*[-*]?\s*(\d{1,3}):(\d{2})\s*\|\s*([^|]+?)\s*(?:\|\s*(.*))?$", ln)
        if b:
            beats.append((int(b.group(1)) * 60 + int(b.group(2)), b.group(3).strip(), (b.group(4) or "").strip()))
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", sec("SCRIPT")) if p.strip()]
    return beats, (float(m.group(1)) if m else None), paras


def pauses(words, sents):
    """the silence before each sentence (s): its first word's start minus the end of the word before (0 for the first)"""
    first = {}
    for i, w in enumerate(words):
        first.setdefault(w["s"], i)
    out = []
    for s in sents:
        i = first.get(s["s"], 0)
        out.append(max(0.0, words[i]["s"] - words[i - 1]["e"]) if i else 0.0)
    return out


def n_parts(n_sents, parts=None):
    """how many planners: about one per PER_PART sentences, at least 3 from 90 sentences, at most MAX_PARTS; --parts N wins
    (>= 5 sentences each)"""
    if parts:
        return max(1, min(int(parts), max(1, n_sents // 5)))
    n = min(MAX_PARTS, max(1, round(n_sents / PER_PART)))
    return max(3, n) if n_sents >= 90 else n


def cli_subject(s):
    """the console's --subject as it wrote it: 1-4 words, apostrophes kept, quotes / line breaks out ("" = none). PG.clean_subject
    is for a MODEL's answer - it cut "USS New Jersey" to "USS New" and "McDonald's" to "McDonalds" without a word"""
    s = " ".join(re.sub(r"[\"“”`]", " ", str(s or "").replace("’", "'").replace("‘", "'")).split()).strip("'")
    if s.lower() in ("", "none", "-"):
        return ""
    if len(s.split()) > 4:
        raise SystemExit(f'--subject takes 1-4 words (the ship / brand / person the video is about, its most distinctive word '
                         f'first) - "{s}" has {len(s.split())}: shorten it, or --subject none')
    return s


def _sig(starts):
    """a fingerprint of the sentence starts (merge refuses parts planned on other timings)"""
    return hashlib.sha1(json.dumps([round(float(x), 2) for x in starts]).encode()).hexdigest()[:16]


def _toks(text):
    return re.findall(r"[a-z0-9']+", str(text).lower().replace("’", "'"))


def _is_script(sent_texts, paras):
    """this part's transcript IS the script's own words, every one of them (a voice-over made from the script: names already
    spelled right) - THE SCRIPT block would only repeat it. One word the script does not have = no: a 97 % cut-off called parts
    with misheard names ("Lamae Strait" for Le Maire, "carpfanger", "Nordhavan") the script's own words"""
    return not _off_script(sent_texts, paras) and bool(_toks(" ".join(sent_texts)))


def _off_script(sent_texts, paras):
    """the words of this part's transcript the script does not have, in order, once each (most often misheard names)"""
    s = set(_toks(" ".join(paras)))
    return list(dict.fromkeys(w for w in _toks(" ".join(sent_texts)) if w not in s))


def _start(x):
    """a planned shot's start as a number, -1.0 when it has none (a sort key that never raises)"""
    try:
        return float(x.get("start")) if isinstance(x, dict) else -1.0
    except (TypeError, ValueError):
        return -1.0


def _was(x):
    """a planned shot's start as the graphics split saw it: a card shot the graphics merge started on its word keeps its own cut in
    "start_was" (_card_words, 2026-11-15) - so its row, and the row of the shot before it, still match the split's windows"""
    v = x.get("start_was") if isinstance(x, dict) else None
    try:
        return float(v) if v is not None and not isinstance(v, bool) else _start(x)
    except (TypeError, ValueError):
        return _start(x)


def _snap(t, starts, gaps, win):
    """the sentence (index >= 1) near t (within win s) with the longest pause before it; none in the window: the nearest one"""
    cand = [i for i in range(1, len(starts)) if abs(starts[i] - t) <= win]
    if not cand:
        return min(range(1, len(starts)), key=lambda i: abs(starts[i] - t)) if len(starts) > 1 else None
    return max(cand, key=lambda i: (round(gaps[i], 2), -abs(starts[i] - t)))


def seams(words, sents, n, beats=(), length_min=None, duration=None, script_words=0):
    """(the sentence indexes where parts 2..n start, "beats" | "beats + even" | "thirds"): on script beats when enough of them fit
    (the set whose longest part is shortest) and that longest part stays within 30 % of an even split's (the planners run at once:
    the longest part is the wait), else beats mixed with seams near k/n, else near k/n of the video alone - always the sentence
    with the longest pause around that time"""
    if n <= 1 or len(sents) < 2:
        return [], "one part"
    starts, gaps = [s["s"] for s in sents], pauses(words, sents)
    T = float(duration or words[-1]["e"])
    least = min(MIN_SENT, max(1, len(sents) // n))

    def fits(cut):
        b = [0] + list(cut) + [len(sents)]
        return all(b[i + 1] - b[i] >= least for i in range(len(b) - 1))

    def score(cut):
        b = [0.0] + [starts[i] for i in cut] + [T]
        return (round(max(b[i + 1] - b[i] for i in range(len(b) - 1)), 1),
                sum((starts[i] - T * (j + 1) / n) ** 2 for j, i in enumerate(cut)))
    def longest(cut):
        b = [0.0] + [starts[i] for i in cut] + [T]
        return max(b[i + 1] - b[i] for i in range(len(b) - 1))
    total = length_min * 60 if length_min else (script_words / 2.5 if script_words else T)
    cand = sorted({_snap(bs * T / total, starts, gaps, BEAT_WIN) for bs, _, _ in beats if 1.0 < bs * T / total < T - 1.0} - {None})
    even = []                                          # near k/n of the video, each on the longest pause around it
    for j in range(1, n):
        i = _snap(T * j / n, starts, gaps, THIRD_WIN)
        if i and (not even or i > even[-1]):
            even.append(i)
    base = longest(even) if len(even) == n - 1 else T / n
    many = lambda pool: math.comb(len(pool), n - 1) > 200000          # a 12-part split over 20+ candidates: not every set is tried
    if len(cand) >= n - 1 and not many(cand):
        good = [c for c in combinations(cand, n - 1) if fits(c)]
        if good:
            best = min(good, key=score)
            if longest(best) <= 1.3 * base:            # the planners run at once: the longest part is the wait - beats only
                return list(best), "beats"             # while they keep it within 30 % of an even split
    pool = sorted(set(cand) | set(even))
    if cand and len(pool) >= n - 1 and not many(pool):  # beats where they fit, the rest near k/n
        good = [c for c in combinations(pool, n - 1) if fits(c)]
        if good:
            nb = set(cand)
            best = min(good, key=lambda c: (round(longest(c) / base, 1) if base else 0, -sum(i in nb for i in c), score(c)))
            if any(i in nb for i in best):
                return list(best), "beats + even"
    return even, "thirds"


def _beat_times(wd, sents, beats, length, paras):
    """the script's beats timed on this voice-over [{n, of, t, name, rest}]: the writer's m:ss scaled to the voice's length, on the
    sentence with the longest pause near it (the same snap as a seam)"""
    words = wd["words"]
    T = float(wd.get("duration") or words[-1]["e"])
    total = length * 60 if length else (sum(len(p.split()) for p in paras) / 2.5 if paras else T)
    starts, gaps = [s["s"] for s in sents], pauses(words, sents)

    def at(bs):
        t = bs * T / total
        i = _snap(t, starts, gaps, BEAT_WIN) if t > 1.0 else None
        return starts[i] if i is not None else 0.0
    return [{"n": i + 1, "of": len(beats), "t": at(bs), "name": nm, "rest": rest} for i, (bs, nm, rest) in enumerate(beats)]


def _paras_for(paras, a, b):
    """the SCRIPT paragraphs a part says (its share a..b of the voice-over's words), plus one paragraph either side"""
    if not paras:
        return []
    counts = [len(p.split()) for p in paras]
    tot, pos, hit = sum(counts) or 1, 0, []
    for i, c in enumerate(counts):
        if (pos + c) / tot > a and pos / tot < b:
            hit.append(i)
        pos += c
    return paras[max(0, hit[0] - 1):min(len(paras), hit[-1] + 2)] if hit else []


def _job(slug):
    return _read(os.path.join("projects", slug, "job.json"), {}) or {}


def _rules(j):
    """the member's own rules, verbatim (the page's pre-filled default = none: the style decides, as `app.status rules` says)"""
    from app.reqtool import is_default_rules, rules_of
    r = rules_of(j)
    return "" if is_default_rules(r) else r


def _taste(slug, kind):
    """(2026-11-23, Reaper Intelligence 1d) the member's remembered taste for one prompt of this video (studio.taste: its snapshot -
    plan, graphics and sound follow one taste): kind "plan" (the planners) or "graphics" (the graphics agents); "" when there is
    none, taste is off or anything fails (a broken taste file never stops a step)"""
    try:
        from studio import taste as TS
        return TS.block(slug, kind, root=os.path.join("projects", slug))
    except Exception:                                  # noqa: BLE001
        return ""


def _never(slug, base=(), utpl=()):
    """(2026-11-23, Reaper Intelligence 1d) the templates the member's taste never wants in this video (its snapshot) - set(); never
    the style's base footage templates (base: the plain footage every other shot stands on stays); utpl = the member templates (a
    never-name no template has is noted for done)"""
    try:
        from studio import taste as TS
        return (TS.never(slug, root=os.path.join("projects", slug), base=base, known=lambda n: PG.known_template(n, utpl))
                if slug else set())
    except Exception:                                  # noqa: BLE001
        return set()


NO_RULES = "(no rules given - follow the style, its graphics included)"
SCN_RULE = ("- Scenes: besides the style's templates, a shot's template may be a SCENE - \"type\": \"reaper_scene\" (the SCENES "
            "block at the end: the studio draws it in the style's look). Only on a shot whose words say what it shows: every number "
            "in it said IN THAT SHOT (its words in the table - [number] / [quote] before them is the studio's own reading of the "
            "line), every \"at_word\" copied from THAT shot's words, a quote word for word as said there. A scene's shot keeps no "
            "overlay (the merge removes them). One that breaks a rule is dropped and the shot keeps what it has.")
def _scn_rule():
    """(RI3 R2e) SCN_RULE - byte-identical while every R2 beat is off; with one on, its tag named beside [number] / [quote]"""
    try:
        from studio import scenes as SCN
        tags = [t for t, on in (("list", SCN.list_on()), ("timeline", SCN.timeline_on()), ("versus", SCN.versus_on()),
                                ("explain", SCN.explain_on())) if on]
    except Exception:                                    # noqa: BLE001
        tags = []
    if not tags:
        return SCN_RULE
    return SCN_RULE.replace("[number] / [quote] before them", " / ".join(["[number]", "[quote]"] + [f"[{t}]" for t in tags])
                            + " before them")


NO_RULES_TASTE = ("(no rules given - follow the style, its graphics included, except where the member's taste below asks "
                  "otherwise)")                       # (2026-11-23: the taste beats the style's defaults - never "follow the style"
#                                                       right above a "fewer animations" line without it)


def _prompt(slug, P, part, n, rules, beats, paras):
    """one planner's full instructions (plan_parts/c<k>.prompt.md)"""
    k, t0, t1, last = part["k"], part["t0"], part["t1"], part["k"] == n
    sents = P["sents"][part["first"]:part["last"] + 1]
    lo, hi = PG.shot_len(P["st"])
    mg, so, subject, st = P["min_gap"], P["split_over"], P["subject"], P["st"]
    lines = "\n".join(f"{s['s']:.1f} | " + (PG._scn_tag(s["text"], P) if P.get("scenes") else "") + s["text"] for s in sents)
    own = bool(paras) and _is_script([s["text"] for s in sents], paras)   # the transcript IS the script (a voice-over made from it)
    before = P["sents"][max(0, part["first"] - 2):part["first"]]
    after = P["sents"][part["last"] + 1:part["last"] + 3]
    when = (f"Your last shot starts at {t1 - (mg + 0.6):.1f} s at the latest (part {k + 1} starts at {t1:.1f} s)." if not last
            else "Your part ends the video: its last shot runs to the end.")
    subj = (f'- The video\'s subject is "{subject}" (SUBJECT LOCK in the brief below): most queries carry it; a line that names something '
            f"else (another ship, a person, a place) searches THAT exact name." if subject else
            "- No single subject: every shot searches the exact names its own line says (ship / person / place / product / event).")
    tpl = ("- Templates: only the types the STYLE block of the brief names, with the parameters it gives; never \"t0\", \"dur\", \"bg\", "
           "\"img\" or \"src\" (the renderer fills them) and never \"media:<shot id>\" (shot ids exist only after the merge - a template "
           "that needs footage gets the shot's own from the renderer). A template whose parameters this file does not let you fill (a "
           "file path, a shot id, a number you cannot work out): another template, or none. " + TPL_WORD if st else
           "- No style chosen: no templates, overlays only.")
    ex = {"start": round(sents[0]["s"], 1) if sents else t0, "kind": "video", "must_show": "<what the viewer sees: the exact thing the line names>",
          "queries": ["<the exact name + what it is>", "<a broader name>", "<a safe generic visual>"],
          "overlays": [{"type": "lower_third", "at": 1.2, "at_word": "<the word that moment starts on>", "kicker": "<2-3 words>",
                        "text": "<6 words or fewer>", "dur": 3.5}]}
    if st:
        ex["template"] = {"type": "<one of the style's template names>", "<its parameter>": "<a value the narrator says>",
                          "at_word": "<the word it comes on with>"}
    bal = P.get("balance") if isinstance(P.get("balance"), dict) else None   # (THE BALANCE, its switch on - studio/brain.py)
    if bal:
        ex = dict(list(ex.items())[:2] + [("clip_need", "<what its line is - THE BALANCE in the brief below>")] + list(ex.items())[2:])
    from studio import gate as G
    en = G.foreign(P.get("lang"))                      # (2026-11-16, bug mwf3kh6m) a non-English transcript: the caption in English
    if en:                                             # too, right after must_show (PG.MS_EN_RULE) - an English prompt as before
        ex = dict(list(ex.items())[:3] + [("must_show_en", "<the same caption in English>")] + list(ex.items())[3:])
    tb = _taste(slug, "plan")                          # (2026-11-23) their remembered taste, right after their rules (the rules win)
    out = [f"# Shot planner, part {k} of {n} - projects/{slug}",
           "STOP - everything you need is in THIS file. Do NOT open, read or search any other file (no code, no style folder, no "
           "CLAUDE.md, no memory or notes) and run no command - even where the style notes below say to read code: every template "
           "with its parameters is listed below. Plan in one pass from this file, write the JSON ONCE with the Write tool, then reply "
           "with the one line (planners that went reading code took 30 min instead of a few).",
           f"You plan the B-roll shots of part {k} of {n} of a faceless YouTube video: {t0:.1f} s to {t1:.1f} s, {len(sents)} sentences"
           + (f", beats: {'; '.join(b['name'] for b in beats)}" if beats else "") + ".",
           (f"{n - 1} other planner{'s' if n > 2 else ''} plan the other parts at the same time; " if n > 1 else "")
           + "a merge joins the parts and runs the checks below on the whole video.",
           "", "## Your output - the only thing you do",
           f"- Write ONLY this file, plain JSON: projects/{slug}/plan_parts/c{k}.json = {{\"shots\": [<shot>, ...]}}, one shot like this "
           f"(no comments in the file):", json.dumps(ex, ensure_ascii=False),
           "- Edit no other file (never plan.json, words.json, sources.json or any code); run no fetch, rushes or download command.",
           f'- Then reply with one line: "c{k}: N shots, M overlays, T templates".',
           "", "## Hard rules - the merge enforces them (a shot that breaks one is changed or deleted)",
           f"- \"start\" = one of YOUR sentence start times (the list at the end), exactly as written. Your first shot starts at {t0:.1f}. "
           + when + " In time order, at most one shot per sentence.",
           f"- Shot length {lo:g}-{hi:g} s (this style). A shot that starts less than {mg:g} s after the one before is DELETED (the shot "
           f"before runs on); one longer than {so:g} s is cut into pieces that search its queries in turn - cut long stretches yourself "
           "where the words move to a new thing.",
           (f"- THE BALANCE (this video on this PC): about {int(round(100.0 * bal['clips'] / max(1, bal['shots'])))}% of your shots "
            f"are \"video\", the rest image / screenshot - stills may run up to {PG.bal_run(bal)} in a row; every shot has "
            "\"clip_need\" (THE BALANCE in the brief below): the merge decides each shot's kind from it, the action / real event "
            "footage / hook lines keep the clips first." if bal else
            "- Your first and your last shot are \"video\" (the parts join there). IMAGE-FIRST video: stills (image / screenshot) may "
            f"run up to {PG.IMAGE_RUN} in a row (a {PG.IMAGE_RUN + 1}th becomes a video) - see IMAGE-FIRST in the brief below."
            if P.get("image_first") else
            "- Your first and your last shot are \"video\" (the parts join there). Never two non-video shots (image / screenshot) in a row."),
           "- \"screenshot\": only https://en.wikipedia.org/wiki/<Exact_Title> of an article that really exists, + 2 photo queries; anything "
           "else becomes an image.",
           "- Exactly 3 \"queries\" per shot, names spelled as " + ("your sentences spell them." if own or not paras else
                                                                "THE SCRIPT below spells them (the transcript mishears names)."), subj,
           "- stat / price / count numbers ONLY when the narrator says that number inside that shot's time; a stat \"value\" is the "
           "number exactly as spoken (the transcript writes \"45,000\" -> 45000; \"eight point eight million\" -> 8.8 with unit \"M\", "
           "or 8800000 - never 8: a decimal's whole part alone is deleted). Never a number, name or fact the narration does not say.", tpl,
           "- Every overlay has \"at\" (seconds after the shot's start) AND \"at_word\" (the word that moment starts on, copied from your "
           "sentence list; punctuation does not matter): the renderer lands the overlay on the first word INSIDE that shot that starts "
           "with it - so pick a word this shot's sentences say. Overlay types and keys: the brief's OVERLAY RULES below.",
           "- \"must_show\": a short caption of what the viewer must see, at most 55 characters, a complete phrase (it is shown as a "
           "title card when no footage is found; a longer one is cut to whole words).",
           *([PG.MS_EN_RULE] if en else []),
           "", HOUSE, "", "## The member's rules (they beat the style)",
           rules.strip() if rules else (NO_RULES_TASTE if tb else NO_RULES)]
    if tb:
        out += ["", "## The member's taste (after their rules)", tb]
    if beats:
        out += ["", "## Chapters / beats in your part (script.md; times estimated on this voice-over)"]
        out += [f"- beat {b['n']} of {b['of']}, ~{b['t']:.1f} s: {b['name']}" + (f" | {b['rest']}" if b["rest"] else "") for b in beats]
        out += ["A style with a chapter card puts it on the first shot of a beat, numbered by the beat (the merge renumbers every "
                "chapter card in time order)."]
    if paras and not own:                                  # a transcript that IS the script's words needs no second copy
        out += ["", "## THE SCRIPT (what this part says - for the exact names, spellings and numbers)"] + paras
    elif paras:
        out += ["", "(Your sentences below are the script's own words: names and numbers are spelled right as written.)"]
    if before or after:
        out += ["", "## Context only (other planners own these sentences - plan nothing for them)"]
        out += [f"before: {s['s']:.1f} | {s['text']}" for s in before] + [f"after: {s['s']:.1f} | {s['text']}" for s in after]
    out += ["", "## The planner's brief (the style, shot kinds, overlays; your sentences at its end)",   # (the at_word rule Gemini's
            P["prompt"].replace("\n" + TPL_WORD, "", 1).format(k=k, n=n, lines=lines, subject=subject)]   # brief has: once, above)
    return "\n".join(out)


def split(slug, subject, parts=None, log=print, quiet=False, full=""):
    """write the planners' prompts -> [(k, n_sentences)]. subject "" = no single subject (never a made-up one). full = the subject
    call's answer before its 2-word cut (run: "Great White Shark" for "Great White") - meta.json "subject_full" when it extends the
    subject, merge -> plan.json "subject_full" (footage round 3, gap 14(e): fetch's subject films only)"""
    from studio import joblock, progress
    joblock.guard_plan(slug, "plan the video again", allow=ALLOW)
    j = _job(slug); o = j.get("options") or {}
    subject = cli_subject(subject)                     # the console's words as written (a model's answer was cleaned already)
    P = PG.prepare(slug, o.get("style"), subject, log=log, allow=ALLOW)
    pd = _dir(slug); os.makedirs(pd, exist_ok=True)
    for f in glob.glob(os.path.join(pd, "c*")) + glob.glob(os.path.join(pd, "raw.json")):
        os.remove(f)                                   # a stale part of an earlier split is never merged
    words, sents = P["wd"]["words"], P["sents"]
    beats, length, paras = script_info(slug)
    n = n_parts(len(sents), parts)
    cut, how = seams(words, sents, n, beats, length, P["wd"].get("duration"), sum(len(p.split()) for p in paras))
    bounds = [0] + cut + [len(sents)]
    T = float(P["wd"].get("duration") or words[-1]["e"])
    bt = _beat_times(P["wd"], sents, beats, length, paras)
    first_word = {}
    for i, w in enumerate(words):
        first_word.setdefault(w["s"], i)
    rules, meta_parts = _rules(j), []
    for k in range(1, len(bounds)):
        a, b = bounds[k - 1], bounds[k]
        t0 = 0.0 if k == 1 else sents[a]["s"]
        t1 = sents[b]["s"] if b < len(sents) else T
        wa, wb = first_word.get(sents[a]["s"], 0), (first_word.get(sents[b]["s"], len(words)) if b < len(sents) else len(words))
        part = {"k": k, "t0": round(t0, 3), "t1": round(t1, 3), "first": a, "last": b - 1, "sentences": b - a,
                "beats": [x["name"] for x in bt if t0 - 0.01 <= x["t"] < t1 - 0.01]}
        mine = [x for x in bt if t0 - 0.01 <= x["t"] < t1 - 0.01]
        txt = _prompt(slug, P, part, len(bounds) - 1, rules, mine, _paras_for(paras, wa / max(len(words), 1), wb / max(len(words), 1)))
        open(os.path.join(pd, f"c{k}.prompt.md"), "w", encoding="utf-8").write(txt)
        meta_parts.append(part)
    lo, hi = PG.shot_len(P["st"])
    _write(os.path.join(pd, "meta.json"), {
        "slug": slug, "subject": P["subject"],
        **({"subject_full": PG.full_subject(P["subject"], full)} if PG.full_subject(P["subject"], full) else {}),
        "style": o.get("style"), "accent": o.get("accent") or "#F5A524", "background": "#0B1220",
        "captions": bool(o.get("captions")), "channel": o.get("channel") or None, "ai_broll": bool(o.get("ai_broll")),
        "com": P["com"], "com_why": P["com_why"], "com_by": P["com_by"], "shot_len": [lo, hi], "min_gap": P["min_gap"],
        "split_over": P["split_over"], "sentences": len(sents), "duration": T, "starts_sig": _sig(P["starts"]), "seams": how,
        "image_first": bool(P.get("image_first")),
        **({"balance": P["balance"]} if isinstance(P.get("balance"), dict) else {}),   # (THE BALANCE the planners planned with)
        "made": time.time(), "parts": meta_parts})
    progress.set(slug, "plan", 10, f"{len(meta_parts)} planner agents", quiet=quiet)
    log(f"[plan] {len(sents)} sentences -> {len(meta_parts)} parts ({how}): "
        + ", ".join(f"c{p['k']} {p['t0']:.0f}-{p['t1']:.0f} s ({p['sentences']} sentences)" for p in meta_parts))
    if not quiet:
        print(f"  Claude Code: ONE message with {len(meta_parts)} Agent calls, subagent_type \"{PLAN_AGENT}\" (Sonnet without CLAUDE.md; "
              f"a session that does not list it yet: model \"sonnet\"), NOT in the background (all parts come back in one turn), each "
              f"prompt = \"read projects/{slug}/plan_parts/c<k>.prompt.md and follow it\". OpenCode / Codex: the same "
              f"with their sub-agent / task tool. No agent tool: write the parts yourself one after another (same files). "
              f"Then: python -m studio.plan_agents merge {slug}")
    return [(p["k"], p["sentences"]) for p in meta_parts]


def _asks_end(s):
    """(2026-11-26) a planned shot that asks for the GTA UI end screen (PG.END_SCREEN: finish places it - PG.end_screen)"""
    return isinstance(s, dict) and isinstance(s.get("template"), dict) and s["template"].get("type") == PG.END_SCREEN


def merge(slug, log=print):
    """the planners' parts -> plan.json (finish(): the planner's checks on the whole video). None = not written (a part missing)"""
    from studio import joblock, progress
    pd = _dir(slug)
    meta = _read(os.path.join(pd, "meta.json"))
    if not meta:
        log(f"[plan] no planner parts for {slug}: python -m studio.plan_agents split {slug} --subject \"...\" first"); return None
    joblock.guard_plan(slug, "write plan.json", allow=ALLOW)
    got, missing = {}, []
    for p in meta["parts"]:
        f = os.path.join(pd, f"c{p['k']}.json")
        if not os.path.exists(f):
            missing.append(f"c{p['k']}"); continue
        try:
            shots = PG._parse(open(f, encoding="utf-8").read())
            if not isinstance(shots, list) or not shots or not all(isinstance(s, dict) for s in shots):
                raise ValueError("not a list of shots")            # one shot without a usable start drops itself, never its part
            got[p["k"]] = shots
        except (ValueError, KeyError, TypeError, IndexError) as e:
            missing.append(f"c{p['k']} (bad json: {str(e)[:60]})")
    if missing:
        log(f"[plan] NOT DONE: {', '.join(missing)} - plan.json was NOT written: run that planner again, then merge")
        return None
    P = PG.prepare(slug, meta.get("style"), meta.get("subject") or "", log=lambda *a: None, allow=ALLOW)
    T = float(P["wd"].get("duration") or P["wd"]["words"][-1]["e"])
    if (len(P["sents"]) != meta.get("sentences") or (meta.get("starts_sig") and _sig(P["starts"]) != meta["starts_sig"])
            or (meta.get("duration") and abs(T - float(meta["duration"])) > 0.05)):   # the same sentences re-voiced: new times
        log(f"[plan] NOT DONE: words.json changed since the split ({meta.get('sentences')} -> {len(P['sents'])} sentences, other "
            f"timings or length) - split again")
        return None
    P.update(com=meta.get("com"), com_why=meta.get("com_why"), com_by=meta.get("com_by"))   # the decision the planners planned with
    if isinstance(meta.get("image_first"), bool):
        from studio import mix as _MS                   # (the image-first flag the planners planned with - none once the mix is
        P["image_first"] = (meta["image_first"]         #  footage since the split: never more photos by itself, as the balance below)
                            and not _MS.state(_job(slug), _MS.proj_of(os.path.join("projects", slug)))["footage"])
    from studio import brain as _BR                     # (THE BALANCE the planners planned with - finish's balance_pass applies
    if isinstance(meta.get("balance"), dict) and _BR.mix_on(_job(slug), os.path.join("projects", slug)):   # it when it runs for this
        P["balance"] = meta["balance"]                  #  video now - THE MIX's state, 2026-12-04: as today with no mix; the
    else:                                               #  member's footage since the split, or the switch off since: none)
        P.pop("balance", None)
    P["subject_full"] = meta.get("subject_full") or ""    # (gap 14(e): the subject call's whole answer, written by split)
    raw, n = [], len(meta["parts"])
    # (2026-11-26) the GTA UI end screen: finish takes it off the shot that asks for it and places it on the video's last 6-20 s
    # (PG.end_screen), so the merge hands that shot on: past the last part's end (an outro after the last word - t1 is the words'
    # duration) it goes on that part's last sentence; as a 2nd shot on a sentence it goes on beside the shot there, after every
    # part's shots (finish's stable sort keeps that one first, its hand-over takes the end screen, its min_gap merge drops the
    # copy - said there); one outside its part still goes (said). Switched off, or a style whose own rule is no end card: as before
    es_on = (any(_asks_end(s) for sh in got.values() for s in sh) and not PG.switched_off(PG.END_SCREEN)
             and not PG.own_no_end(P["st"]))
    side = []
    for p in meta["parts"]:
        own = P["starts"][p["first"]:p["last"] + 1]
        kept, moved, out, dup = [], 0, 0, []
        for s in sorted(got[p["k"]], key=_start):
            t = _start(s)
            if t < 0:
                out += 1; log(f"[plan] c{p['k']}: a shot without a usable start time dropped ({str(s.get('start'))[:20]!r})"); continue
            es = es_on and _asks_end(s)
            past = es and p["k"] == n and t >= p["t1"] - 0.05   # (after the last part's end: on its last sentence)
            if not (p["t0"] - 1.0 <= t < p["t1"] - 0.05 or past):
                out += 1; log(f"[plan] c{p['k']}: shot at {t:.1f} s dropped - outside its part ({p['t0']:.1f}-{p['t1']:.1f} s)"
                              + (" - its end screen too" if es else "")); continue
            snapped = min(own, key=lambda x: abs(x - t))
            if past:
                log(f"[plan] c{p['k']}: shot at {t:.1f} s holds the end screen - after the part's end ({p['t1']:.1f} s): on its "
                    f"last sentence ({snapped:.1f} s), the plan check places the end screen")
            elif abs(snapped - t) > 1.0:
                moved += 1; log(f"[plan] c{p['k']}: shot at {t:.1f} s moved to the sentence start {snapped:.1f} s")
            if kept and kept[-1]["start"] == snapped:
                if es:                                 # (beside the shot there: finish takes its end screen, drops the copy)
                    dup.append(dict(s, start=snapped))
                    log(f"[plan] c{p['k']}: a 2nd shot on the sentence at {snapped:.1f} s holds the end screen - handed on with "
                        f"it (the plan check places the end screen, the shot merges into the one there)")
                    continue
                out += 1; log(f"[plan] c{p['k']}: a 2nd shot on the sentence at {snapped:.1f} s dropped (one shot per sentence)"); continue
            kept.append(dict(s, start=snapped))
        while p["k"] < n and len(kept) > 1 and p["t1"] - kept[-1]["start"] < P["min_gap"]:
            log(f"[plan] c{p['k']}: last shot at {kept[-1]['start']:.1f} s dropped - {p['t1'] - kept[-1]['start']:.1f} s before part "
                f"{p['k'] + 1}'s first shot (it would have deleted that one)")
            kept.pop()
        if kept and kept[0]["start"] > p["t0"] + 0.05:
            log(f"[plan] c{p['k']}: its first shot starts at {kept[0]['start']:.1f} s, not {p['t0']:.1f} s - the shot before runs on")
        log(f"[plan] c{p['k']}: {p['t0']:.0f}-{p['t1']:.0f} s, {len(kept)} shots"
            + (f" ({moved} moved, {out} dropped)" if moved or out else ""))
        raw += kept
        side += [dict(x, start=min(x["start"], kept[-1]["start"])) for x in dup]   # (beside a shot of this part that stays)
    raw += side
    _write(os.path.join(pd, "raw.json"), {"shots": raw})   # chapter cards: finish() numbers them on the final shots
    old = _read(os.path.join("projects", slug, "plan.json"), {}) or {}
    plan = PG.finish(slug, P, raw, accent=meta.get("accent") or "#F5A524", background=meta.get("background") or "#0B1220",
                     captions=bool(meta.get("captions")), channel=meta.get("channel"), log=log, detail=True, allow=ALLOW)
    src = os.path.join("projects", slug, "sources.json")
    if os.path.exists(src):                            # clips keyed by an earlier plan's shot ids: a fetch would keep them under
        if PG.replan_sig(old) == PG.replan_sig(plan):  # the new ids (the same rule starts the review's count over: finish())
            log("[plan] the same shots as the plan before: its footage (sources.json) stays")
        else:
            aside = os.path.join("projects", slug, f"sources.before-replan-{time.strftime('%Y%m%d-%H%M%S')}.json")
            os.replace(src, aside)
            log(f"[plan] sources.json was the earlier plan's (its clips keyed by the old shot ids) -> {os.path.basename(aside)}: "
                f"the next studio.fetch fetches every shot of this plan")
    progress.set(slug, "plan", 100, PG.card_detail(slug, len(plan["shots"])))   # (+ what the brain turned on: studio.brain card_words)
    if meta.get("ai_broll"):
        log(f"[plan] AI images in B-roll are on for this request: python -m studio.aibroll pick {slug}")
    return plan


def _subject(sents, log=print):
    """the video's subject from ONE small headless claude call ("" when it fails or there is none - never a made-up one)"""
    from studio import headless
    PG.SUBJECT_FULL["s"] = ""                            # (gap 14(e): its answer before the 2-word cut, for run -> split)
    try:
        ans = (headless.run(PG.SUBJECT_Q + " ".join(x["text"] for x in sents)[:3500], tools="", timeout=180) or "").strip()
    except Exception as e:                               # a timeout too
        log(f"[plan] the subject call failed ({str(e)[:80]}) - planned without a single subject"); return ""
    first = ans.split("\n")[0].strip()
    if len(first.split()) > 5:                           # an explanation / a refusal is not a subject
        log(f"[plan] the subject call answered with a sentence ({first[:60]!r}) - planned without a single subject"); return ""
    s = PG.clean_subject(first)
    PG.SUBJECT_FULL["s"] = PG.clean_subject(first, 3) if s else ""
    log(f"[plan] subject: {s}" if s else "[plan] no single subject")
    return s


def kept_subject(slug, log=print):
    """(video-time item 9: `run --keep-subject`, app/jobs.py s_plan re-plans a WEAK Gemini plan) the subject the plan on disk was judged
    with -> (plan "subject", plan "subject_full"): "" = no single subject (kept so, never a made-up one); (None, "") when no plan reads
    there (the caller asks headless claude as before). At most 4 words (split's cli_subject takes 1-4), never a 2nd headless call"""
    plan = _read(os.path.join("projects", slug, "plan.json"))
    if not isinstance(plan, dict) or not isinstance(plan.get("subject"), str):
        log("[plan] no plan on disk to keep the subject from - headless claude names it"); return None, ""
    s = " ".join(plan["subject"].split()[:4])
    full = plan.get("subject_full") if isinstance(plan.get("subject_full"), str) else ""
    log(f"[plan] subject kept from the plan on disk: {s}" if s else "[plan] the plan on disk has no single subject - kept so")
    return s, full


def run(slug, parts=None, log=print, keep_subject=False):
    """the whole plan with headless claude (the studio's page / Autopilot pipeline): subject -> parts -> planners at once -> merge.
    A part that did not come back = SystemExit(1) with the reason (the caller falls back to Gemini). Every run's tokens: step "plan"
    of projects/<slug>/effort.json (studio/headless.py counting). keep_subject: the plan on disk's subject + subject_full instead of
    the subject call (kept_subject - a re-plan of a WEAK Gemini plan, studio/replan.py)"""
    from studio import headless
    with headless.counting(slug, "plan", os.path.join("projects", slug)):
        return _run(slug, parts, log, keep_subject)


def _run(slug, parts, log, keep_subject=False):
    from studio import headless
    wd = _read(os.path.join("projects", slug, "words.json"))
    if not wd:
        raise SystemExit(f"[plan] {slug}: no words.json")
    subject, full = kept_subject(slug, log) if keep_subject else (None, "")
    if subject is None:
        subject, full = _subject(PG.sentences(wd["words"]), log), PG.SUBJECT_FULL["s"]
    made = split(slug, subject, parts, log=log, quiet=True, full=full)
    pd = _dir(slug)
    jobs = [{"name": f"c{k}", "prompt": open(os.path.join(pd, f"c{k}.prompt.md"), encoding="utf-8").read() + HEADLESS.format(k=k),
             "tools": ""} for k, _ in made]          # no cwd: headless.run starts outside the repo (claude -p loads CLAUDE.md upwards)
    log(f"[plan] {len(jobs)} Claude planners, {min(len(jobs), headless.PARALLEL)} at once")
    for name, out in headless.run_many(jobs, log=log).items():
        if isinstance(out, Exception):
            continue                                   # merge names it: NOT DONE
        try:
            shots = PG._parse(out)
            if not isinstance(shots, list) or not shots:
                raise ValueError("no shots")
        except (ValueError, KeyError, TypeError, IndexError) as e:
            log(f"[plan] {name}: the answer was not a shot list ({str(e)[:80]})"); continue
        _write(os.path.join(pd, name + ".json"), {"shots": shots})
    plan = merge(slug, log=log)
    if plan is None:
        raise SystemExit(1)
    return plan


# ------------------------------------------------------------------ the graphics pass: Gemini plans, Claude adds the style's graphics
# Test 2 (2026-11-01, Bismarck, 10.7 min): Gemini planned the whole video in 3.8 min with 19 templates / 38 overlays; the planner
# agents took 43 min for 32 / 62. Now Gemini plans, the fetch starts, and while the footage downloads one graphics agent per ~22
# shots adds the style's templates and overlays on the exact words; graphics-merge puts every one through the plan's own checks
# (plan_gemini.check_template / check_overlays) and writes them into the LATEST plan.json - a shot's start, kind, queries and
# footage never change (the fetch never reads a shot's graphics: it works on its own copy of the shots).
GFX_PER_PART = 22                   # shots per graphics agent, about (a 10-min video ~5 agents)
GFX_MIN_D = 0.8                     # hf_build draws an overlay only with this much of its shot left (less: skipped, silently)
GFX_AT_END = 0.85                   # so an overlay's at_word / at at least this long before its shot ends (GFX_MIN_D + 0.05)
GFX_ALLOW = ("footage fetch (studio.fetch)", "rushes download")   # the merge may write plan.json while these download


def n_gparts(n_shots, parts=None):
    """how many graphics agents: about one per GFX_PER_PART shots (a 10-min video ~5), at most MAX_PARTS; --parts N wins
    (>= 5 shots each)"""
    if parts:
        return max(1, min(int(parts), max(1, n_shots // 5)))
    return min(MAX_PARTS, max(1, round(n_shots / GFX_PER_PART)))


def _gseams(shots, n, T):
    """the shot indexes where graphics parts 2..n start: the shot that starts nearest k/n of the video"""
    cut = []
    for j in range(1, n if len(shots) > 1 else 1):
        i = min(range(1, len(shots)), key=lambda i: abs(float(shots[i]["start"]) - T * j / n))
        if i > (cut[-1] if cut else 0):
            cut.append(i)
    return cut


def _said(words, t0, t1):
    """the words spoken from t0 to t1 s (the window plan_gemini.spoken_numbers checks a shot's numbers in)"""
    return " ".join(str(w["w"]) for w in words if t0 - 0.01 <= w["s"] < t1)


def _gnow(s):
    """a shot's graphics as the agent sees them: 'template {...} | overlays [...]', or 'none'"""
    js = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    return " | ".join(([f"template {js(s['template'])}"] if s.get("template") else [])
                      + ([f"overlays {js(s['overlays'])}"] if s.get("overlays") else [])) or "none"


def _kept_overlays(notes):
    """a style's notes without a passage that asks for overlay types the merge does not keep (Comic Lore's "overlays:" lines -
    cl_badge / cl_caption / cl_sfx: check_overlays drops every one, the agent's name captions were all lost) -> (notes, the
    types left out)"""
    lines, out, gone, i = (notes or "").split("\n"), [], [], 0
    while i < len(lines):
        if re.match(r"\s*overlays?\s*:", lines[i], re.I):
            j = i + 1                                  # the passage: that line + its indented continuation lines
            while j < len(lines) and lines[j].strip() and re.match(r"\s", lines[j]) and not re.match(r"\s*-\s", lines[j]):
                j += 1
            types = re.findall(r'"type"\s*:\s*"([A-Za-z0-9_]+)"', "\n".join(lines[i:j]))
            bad = [x for x in types if x not in PG.OVERLAY_TYPES]
            if bad:
                gone += bad; i = j; continue
        out.append(lines[i]); i += 1
    return "\n".join(out), list(dict.fromkeys(gone))


_NOUSE = "[needs pictures you cannot give - do not use]"


def _coord_fix(cat, st):
    """a catalog row still called "do not use" whose only "picture" parameters are a map's coordinates gets the label its other
    parameters give (pure graphic / needs the shot's footage / its own clip) - the same rule plan_gemini._style_catalog applies
    itself since 2026-11-08 (PG._coord_keys: a map's "center" [lon, lat] - the Flight Probe route map was "do not use" in every
    graphics prompt, no route map on 262 shots), so this only matters for a catalog made elsewhere"""
    if _NOUSE not in cat:
        return cat
    import inspect
    from studio import motion as M
    out = []
    for ln in cat.split("\n"):
        m = re.match(r"- ([a-z][a-z0-9_]+)\(", ln)
        fn = getattr(M, m.group(1), None) if m and _NOUSE in ln else None
        try:
            ps = inspect.signature(fn).parameters if callable(fn) else None
        except (TypeError, ValueError):
            ps = None
        if ps:
            req = {k for k, v in ps.items() if v.default is v.empty and k not in ("ctx", "t0", "dur")}
            pics = req & PG._PICS
            coord = PG._coord_keys(st, m.group(1), fn, pics)
            if pics and pics == coord:
                rest = req - coord
                ln = ln.replace(_NOUSE, "[needs the shot's own clip]" if "src" in rest else "[needs the shot's footage]"
                                if rest & {"bg", "img"} else "[pure graphic]", 1)
        out.append(ln)
    return "\n".join(out)


def _style_block(st, subject, k, n, media=False):
    """the style's planner notes + its templates' parameters (_style_catalog), braces single - '' without a style. Notes that ask
    for overlay types the merge does not keep lose that passage, and the block says which types it keeps. media=True (the counter
    mapping: its merge checks every "media:<shot id>" against the footage) keeps a member style's "media:<shot id>" lines"""
    if not st:
        return ""
    cat = _coord_fix(PG._style_catalog(st, media=media), st)   # (its docstrings' media asks follow the notes', 2026-11-15)
    notes = PG.style_notes(st, media=media)            # (the graphics pass is written while the footage downloads: nobody knows yet
    #                                                    which shot finds it - a member template's "media:<id>" is never asked for;
    #                                                    a pack's own / a NICHE MATCH copy's is: its refs resolve - 2026-11-15)
    notes, gone = _kept_overlays(notes)
    if gone:                                           # (the four generic ones: the OVERLAY RULES give their keys)
        notes += (f"\n(This style's overlays {', '.join(gone)} are no overlay types the merge keeps - left out above: it drops "
                  f"them. Overlays here: the OVERLAY RULES' lower_third / stat / tag / list at the end.)")
    tn = timing_note(st)                               # (its own timing: the at_word rule defers to it - 2026-11-15 review)
    return (PG._braces(notes) + (PG._braces(cat) if cat else "") + ("\n" + tn if tn else "")).format(k=k, n=n, lines="", subject=subject)


_OWN_OV = "instead of lower_third"   # a style's notes that bring their own overlays (Consumer, Top List, Discovery)
GFX_NUM_RULE = ("- Numbers: a stat / count / price overlay's number and a template's value / number / count / end_year / specs values "
                "and its pct (not a gauge_ring's: that only sweeps its ring) must be said IN THAT SHOT - every number of a text (\"9 x "
                "16-INCH GUNS\": 9 and 16; a clock \"10:37\": ten and thirty-seven, or \"ten thirty-seven\"); a timeline's start_year is "
                "only where its ruler starts (any year). Its words in the table count, spelled out too: \"45,000\" or \"forty-five "
                "thousand\" -> 45000, \"fourteen hundred and eighteen\" -> 1418; a K / M / B / million after the number (or as the first "
                "word of its unit) reads as thousands / millions / billions. EXACTLY as said: \"eight point eight million\" is 8.8 with "
                "unit \"M\", 8800000 or \"$8.8M\" - never 8 / \"8M\" / 8000000 (a decimal's whole part alone is dropped). A stat \"value\" "
                "is that number; a count \"value\" the number as said, digits and commas (\"45,000\"); a price is written as said. A "
                "gauge's pct is a share of 0-100 (112 shells is a count, not a pct).")   # (the graphics + mapping prompts: what the
#                                                      merge's checks enforce - plan_gemini.unsaid_numbers / check_overlays)
TPL_WORD = ("Every template has \"at_word\": the word of its shot that says what it shows - its number, its name, its first item -, "
            "copied from your sentence list (punctuation does not matter): the renderer puts the template on screen on that word, not "
            "on the shot's first frame. One that IS the shot from its first frame (a chapter / title card, or a template the style "
            "marks so) takes \"on_cut\": true instead. The style's STYLE TIMING line, when it has one, beats both: the templates it "
            "puts on the cut or a set time after it take no \"at_word\", the ones it puts on their word never \"on_cut\", and its own "
            "footage shot stays on the cut.")   # (every planner prompt - 2026-11-15, bug mwdmfoyt: none asked, and templates came on
#                                                screen seconds before their word; the graphics pass and the mapping: "THAT shot's words";
#                                                Gemini's prompt too since the 2026-11-15 review - PG.prepare)


def timing_note(st):
    """the style's own timing for the planners - its STYLE TIMING line, '' when it has none: the templates its "lands" (studio/
    stylekeys.py, measured on the reference) puts on the cut (no "at_word"), a set time after it (no "at_word", no "on_cut") or on
    their word (an "at_word", never "on_cut"), and its base footage templates (base_templates: the style's own footage shot, on the
    cut). 2026-11-15 review: no planner prompt showed it, so the at_word rule had the agents undo a reaped style's measured timing
    (its title on the cut, its stamp on a word) and an at_word started its own footage shot mid-shot - only the plan's checks put
    them back (plan_gemini._timing_off)"""
    if not st:
        return ""
    from studio import stylekeys as SK
    lands, base, groups = ((st.get("plan") or {}).get("lands")), set(base_templates(st)), {}
    for n in style_templates(st):
        how = SK.lands_for(lands, n, log=None) if lands is not None else SK.MISSING
        if how is not SK.MISSING:
            groups.setdefault(how, []).append(n)
        elif n in base:
            groups.setdefault("base", []).append(n)
    one = lambda ns, a, b: a if len(ns) == 1 else b    # noqa: E731
    out = [f"{', '.join(ns)} on the cut - no \"at_word\"" for ns in [groups.get("cut")] if ns]
    out += [f"{', '.join(groups[d])} {d:g} s after the cut - no \"at_word\", no \"on_cut\""
            for d in sorted(k for k in groups if isinstance(k, float))]
    out += [f"{', '.join(ns)} {one(ns, 'on its word', 'each on its word')} - an \"at_word\", never \"on_cut\"" for ns in [groups.get("word")] if ns]
    out += [f"{', '.join(ns)} ({one(ns, 'its own footage shot', 'its own footage shots')}) on the cut - no \"at_word\""
            for ns in [groups.get("base")] if ns]
    return ("STYLE TIMING (this style's own - it beats the \"at_word\" rule): " + "; ".join(out) + "." if out else "")


def _no_word(tp, st, base=()):
    """a current template that comes on with its word and has none (the graphics prompt names it): no "at_word" nor "on_cut", and
    neither the style's "lands" (the cut / a set time after it), its own footage shot (base = base_templates) nor a name that IS the
    shot (tplsync.ON_CUT) keeps it on the cut (2026-11-15 review)"""
    if not st or not isinstance(tp, dict) or not isinstance(tp.get("type"), str) or tp.get("at_word") or "on_cut" in tp:
        return False
    from studio import stylekeys as SK, tplsync as TS
    lands = (st.get("plan") or {}).get("lands")
    how = SK.lands_for(lands, tp["type"], log=None) if lands is not None else SK.MISSING
    return not (how == "cut" or isinstance(how, float) or tp["type"] in base or (how is SK.MISSING and TS.ON_CUT.search(tp["type"])))


def _overlay_rules(own=False):
    """the planner brief's OVERLAY RULES block (its types and keys), braces single, its "at" range the one the merge enforces;
    own (the style's notes bring their own overlays): without the four generic types they replace - only the timing rules"""
    try:
        txt = PG.PROMPT[PG.PROMPT.index("OVERLAY RULES"):PG.PROMPT.index(PG._SUBJ)].format().strip()
    except (ValueError, KeyError, IndexError):
        return ""
    txt = txt.replace("(0.5-6)", f"(0.5 on; its at_word / at at least {GFX_AT_END:g} s before the shot ends - a later one is never "
                                 f"drawn: dropped)")
    txt = txt.replace("Overlays inside one shot must not overlap in time.",
                      "Overlays inside one shot are never on screen together (the merge shortens the earlier one, or drops the later).")
    if own:
        txt = "\n".join(x for x in txt.split("\n") if not re.match(r'- \{"type":"(lower_third|stat|tag|list)"', x))
        txt = txt.replace("OVERLAY RULES", "OVERLAY RULES (timing only - the overlay types and keys are the style's OVERLAYS above)", 1)
    return txt


# ------------------------------------------------------------------ THE GRAPHICS QUOTA (2026-11-08). Tonight's Learjet video in a
# reaped style (Flight Probe: route maps, altitude charts, time jumps, report pages, splits, callouts): the graphics agents put a plain
# caption (flight_probe_label / _lowline) on ~100 shots and a route map / chart / time jump almost never - the owner: "the animations
# of the competitor were missing". Every part's prompt now asks for a MINIMUM of the style's SIGNATURE devices (every template that is
# not a plain caption: maps, charts, time jumps, documents, splits, callouts, numbers, name plates ...) - the reference's measured
# count per minute scaled to the part's length (research/devices.json sightings or "count", BREAKDOWN.md's device lines, over the
# reference minutes), else GFX_CAT_RATE a minute of the part within the style's own pace (chapter cards and once-a-video devices
# never count, nor a template its catalog calls "do not use") - and at most GFX_CAP_SHARE plain captions (a text-only stage: a
# title / statement / quote card is one). graphics-merge prints each part's mix and
# WARNs (it never drops a graphic for the quota: its checks stay what they were).
GFX_CAP_SHARE = 0.40                # plain caption devices: at most this share of a part's graphics (templates + overlays)
GFX_CAT_RATE = 0.8                  # a style without measured counts (a catalog style): this many signature devices a minute of a
#                                     part (2 in a 2-3 min part as before, 1 in a 1-minute sample), never past the style's own pace
GFX_SIGHT_GAP = 4.0                 # two sightings of one template this close (s, in one reference) are one appearance
CAPTION_OVERLAYS = ("lower_third", "tag", "word", "subject", "say", "fact", "point")   # overlays that only print words
_AUTO_K = {"ctx", "t0", "dur", "K", "t", "bg", "img", "src"}              # filled by the renderer, never by the planner
_LAYOUT_K = {"x", "y", "pos", "size", "side", "align", "color", "colour", "kind", "light", "layout", "tag", "style", "dark", "red",
             "link", "plane", "stage", "drift", "pan", "scale", "accent", "theme", "mode", "variant", "dec", "prefix", "suffix",
             "seed", "w", "h", "width", "height", "font", "arrow", "at_word", "on_cut", "speed", "delay", "glow", "tilt", "rot"}
_DATA_K = {"value", "values", "number", "numbers", "count", "pct", "percent", "points", "bars", "rows", "route", "places", "pins",
           "center", "span", "imgs", "img_a", "img_b", "items", "series", "specs", "time", "days", "rings", "ring", "target",
           "highlight", "country", "nodes", "start_year", "end_year", "year", "amount", "price", "total", "data", "labels", "photos",
           "images", "pics", "media", "srcs"}   # a template that takes one of these shows data / pictures: a signature device
_SIG_W = re.compile(r"map|route|globe|country|chart|graph|bars?(?![a-z])|gauge|timeline|jump|scrub|clock|countdown|counter|number|"
                    r"num|figure|stat(?!e)|percent|price|money|doc|paper|article|report|page|post|split|pair|compare|versus|callout|"
                    r"arrow|ring|zoom|pip|inset|polaroid|photo|panel|card|board|plate|name|quote|chapter|define|schematic|diagram|"
                    r"range|legend|spot|rank|item|teaser|tear|tilt|full|cutout|specimen|plaque|orb|multiplier|exhibit|tracker|gallery")
_CAP_W = re.compile(r"label|lowline|lower|kicker|punch|note|caption|subtitle|transcript|say|word|pill|title|headline|statement|"
                    r"question|text|line|sub(?![a-z])")
_SIG_DOC = re.compile(r"\b(?:maps?|charts?|graphs?|timelines?|documents?|articles?|reports?|pages?|cards?|framed|split|callouts?|"
                      r"diagrams?|chapters?|jumps?|counts? up|counters?|globe|routes?|bars|panels?|stages?|boards?|polaroids?)\b",
                      re.I)                            # what a template's doc says it draws, first: a signature device ... ("over
#                                                        the picture" says where, not what: no picture / photo here)
_CAP_DOC = re.compile(r"\b(?:labels?|captions?|titles?|tags?|lines? of text|kickers?|stamps?|subtitles?|words?|pills?|headlines?|"
                      r"phrases?)\b", re.I)            # ... or words over the footage


def _tparams(name, required=False):
    """the parameters a template takes that the planner fills (None: no such motion function); required = only those without a
    default"""
    import inspect
    from studio import motion as M
    fn = getattr(M, name, None)
    try:
        ps = inspect.signature(fn).parameters if callable(fn) else None
    except (TypeError, ValueError):
        ps = None
    return None if ps is None else [k for k, p in ps.items() if k not in _AUTO_K and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
                                    and not (required and p.default is not p.empty)]


def _prefixes():
    """the style ids a template name can start with (a member's <id>_<what>, a borrowed GTA style's gta_doc_<what>), longest first"""
    ids = set()
    try:
        from studio import styles as _styles
        ids |= {s["id"] for s in _styles.STYLES}
    except Exception:                                  # noqa: BLE001
        pass
    try:
        from studio import user_styles as _us
        ids |= set(_us._ids())
    except Exception:                                  # noqa: BLE001
        pass
    return tuple(sorted((i for i in ids if i), key=len, reverse=True))


def _full_names(st):
    """the templates the style's notes call full-screen: under a "Full-screen ..." bullet, or "full screen" on their own line"""
    out, inside = set(), False
    for ln in ((st or {}).get("planner") or "").splitlines():
        if re.match(r"\s?-\s", ln):                    # a top-level bullet opens / closes a section
            inside = bool(re.search(r"full[- ]screen|full frame|own (?:page|stage)", ln, re.I))
        if inside or re.search(r"full[- ]screen|full frame", ln, re.I):
            out |= set(re.findall(r'"type"\s*:\s*"([a-z][a-z0-9_]{2,40})"', ln))
    return out


# a TEXT-ONLY STAGE is a text card in the style's dress (a title / question / statement / quote / definition / headline on its own
# page): it only prints words, so it is a caption - never one of the signature devices the quota asks for (2026-11-08: "<id>_title_card",
# "_statement_card", quote_type, ft_quote, ft_define came back "sig", and the minimum could be met with the text cards this branch
# removes). A CHAPTER card is the video's structure, placed where a chapter starts: "other" (neither the minimum nor a caption)
_TXT_W = r"(?:titles?|questions?|statements?|texts?|headlines?|quotes?|words?|define|definitions?|terms?|slogans?|claims?|mottos?)"
_STAGE_W = r"(?:cards?|pages?|stages?|screens?|slates?)"
_TXT_STAGE = re.compile(rf"(?:^|_){_TXT_W}(?:_[a-z0-9]+)?_{_STAGE_W}(?:_|$)|(?:^|_){_STAGE_W}_{_TXT_W}(?:_|$)"
                        rf"|^(?:[a-z0-9]+_)?(?:quotes?|define|definitions?|statements?|questions?|headlines?|slogans?|claims?)$"
                        rf"|^{_TXT_W}_typed?$|^typed?_{_TXT_W}$")
_TXT_DOC = re.compile(rf"\b{_TXT_W}\b[^.;]{{0,30}}\b{_STAGE_W}\b|\b{_STAGE_W}\b[^.;]{{0,20}}\bof (?:words|text)\b", re.I)
_NOT_TXT_DOC = re.compile(r"\b(?:documents?|articles?|reports?|newspapers?|clippings?|posts?|tweets?|letters?|papers?|maps?|charts?|"
                          r"graphs?|timelines?|photos?|pictures?|clips?|footage|numbers?|counts?|values?)\b", re.I)
_CHAPTER = re.compile(r"(?:^|_)chapters?(?:_|$)")


def _short(name, st=None, pre=()):
    """a template's name without its style-id prefix (flight_probe_routemap -> routemap)"""
    for p in ((st or {}).get("id"),) + tuple(pre):
        if p and name.startswith(p + "_") and len(name) > len(p) + 1:
            return name[len(p) + 1:]
    return name


def text_stage(name, st=None, pre=()):
    """the template only prints words on its own page (_TXT_STAGE by its name; or its doc says a title / statement / quote ... card
    / page / stage, it draws no document / map / chart / picture / number and takes no data or picture parameter)"""
    if _TXT_STAGE.search(_short(name, st, pre)):
        return True
    from studio import motion as M
    doc = " ".join((getattr(getattr(M, name, None), "__doc__", None) or "").split())[:240]
    return bool(_TXT_DOC.search(doc)) and not _NOT_TXT_DOC.search(doc) and not set(_tparams(name, required=True) or []) & _DATA_K


# THE BASE FOOTAGE TEMPLATE (2026-11-15, bug mwignjkx): a member / pack style's own footage shot - the template its notes put on
# every footage shot (a reaped <id>_shot(bg, trans, tv, credit) "a footage / photo shot full frame": its old-TV frame, dissolves,
# blur-ins; Footy Prime's fn_footage "the base shot"; Parallax Archive's _layers "THE BASE SHOT") - is neither a signature device
# nor a caption: device_class "base", never counted in a part's caption share or its minimum, and graphics-merge never lets an agent
# strip it. It fell through to "takes words -> cap": the caption quota WARNed on 10 of 12 parts and the agents removed it from 142
# shots. The 12 catalog styles keep their own (their notes + finish(): Movie's film_card, Comic Lore's cl_panel stay devices)
_FOOT_W = r"(?:plain|footage|photo|still|picture|image|b-?roll|clip|video|archive|real)"
_BASE_NOTE = re.compile(r"(?P<b>\b(?:base|default) (?:(?:footage|photo|video|plain) )?(?:shots?|footage|clips?|cuts?|templates?|layers?)\b)"
                        rf"|\b(?:every|each|all)(?: {_FOOT_W}(?: ?/ ?{_FOOT_W})?)+ (?:shots?|lines?|cuts?|clips?|beats?)\b"
                        r"|\b(?:every|each|all) shots?(?=\s*:)|\b(?:every|each|all) shots? of (?:plain )?footage\b", re.I)   # the notes:
#                      "fn_footage is the base shot", "on every footage line", "every footage cut", "On EVERY footage / photo shot",
#                      "EVERY shot: {...}" - never "any footage shot", "every other footage shot", "two shots of footage" (2026-11-15,
#                      the fix's review: a zoom "on any footage shot whose line names it" went "base", out of the quota)
_BASE_NARROW = re.compile(r"\s*,?\s*(?:whose|that|which|where|when|whenever|while|if|unless|except|but|only|until|(?P<p>with|"
                          r"without|showing|of|from|in|during|after|before|containing|having|naming))\b", re.I)   # ... "whose line
#                      names it", "... of a crash" (p: never after "the base shot": "the base shot of this style" says what it is)
_BASE_DENY = re.compile(r"\b(?:never|not|no|nor|only|except|unless|without|instead)\W+(?:\w+\W+){0,5}$", re.I)   # "never (put
#                                                                                         a punch-in) on every footage shot"
_CAP_TOK = re.compile(r"(?:^|_)(?:label|lowline|lower|kicker|punch|note|caption|subtitle|transcript|say|word|pill|title|headline|"
                      r"statement|question|text|line|sub)s?\d*(?=_|$)")   # a caption word as a whole part of a template's name
#                      (2026-11-15 review: "scanlines", "punchin", "pillarbox", "texture", "notebook" are no captions - _CAP_W's
#                      substring made a reaped <id>_scanlines base shot a caption again: the same WARN and strip)
_BASE_DOC = re.compile(r"\bbase shot\b"
                       r"|\bfull[- ]?(?:frame|screen)\b[^.;:()]{0,24}\b(?:footage|clips?|videos?|photos?|stills?|shots?|cuts?)\b"
                       r"|\b(?:footage|clips?|videos?|photos?|stills?|shots?|cuts?)\b[^.;:()]{0,24}\bfull[- ]?(?:frame|screen)\b"
                       r"|\b(?:plain|hero)\b[^.;:()]{0,14}\b(?:footage|clips?|videos?|photos?|stills?)\b[^.;:()]{0,14}\bshots?\b"
                       r"|\bevery (?:plain|footage) (?:shots?|clips?|cuts?)\b", re.I)   # its doc: "a footage / photo shot full
#                                     frame", "full-frame match footage", "a hero footage shot", "the grade every plain shot gets"


def _is_tpl(n):
    """a template function of studio.motion (ctx, t0, dur, ...)"""
    import inspect
    from studio import motion as M
    fn = getattr(M, n, None)
    try:
        return callable(fn) and list(inspect.signature(fn).parameters)[:3] == ["ctx", "t0", "dur"]
    except (TypeError, ValueError):
        return False


def _base_say(st):
    """the reaper's say on a member style's base templates (research/devices.json) -> {template: True | False}: a device's "base":
    true / false, or a helper whose reason calls it the base shot / every footage shot's look"""
    if not (st or {}).get("user") or not st.get("id"):
        return {}
    from studio import user_styles as _us
    D = _read(_us.path(st["id"], "research", "devices.json"))
    D = D if isinstance(D, dict) else {}
    out = {d["template"]: d["base"] for d in D.get("devices") or [] if isinstance(d, dict) and isinstance(d.get("template"), str)
           and isinstance(d.get("base"), bool)}
    for h, why in (D.get("helpers") if isinstance(D.get("helpers"), dict) else {}).items():
        if isinstance(h, str) and h not in out and (_base_wording(str(why or "")) or _BASE_DOC.search(str(why or ""))):
            out[h] = True
    return out


def _base_wording(cl):
    """the words call a template the base / default shot or put it on EVERY footage shot (_BASE_NOTE) - never narrowed after them
    ("... whose line names it", "... that shows", "... of a crash") nor denied before them ("never on ...", "not on ...")"""
    for m in _BASE_NOTE.finditer(cl):
        n = _BASE_NARROW.match(cl, m.end())
        if not (n and not (m.group("b") and n.group("p"))) and not _BASE_DENY.search(cl, 0, m.start()):
            return True
    return False


_TPL_LINE = re.compile(r'\s*(?:\{\{?\s*"type"\s*:|[a-z][a-z0-9_]{2,40}\()')   # a notes line that starts a template's own entry
_TPL_REF = re.compile(r'"type"\s*:\s*"([a-z][a-z0-9_]{2,40})"|\b([a-z][a-z0-9_]{2,40})\(|\b([a-z][a-z0-9]*_[a-z0-9_]{1,40})\b')


def _note_units(text):
    """the notes as logical lines (2026-11-15 review): a line with the lines indented under it that start no template of their own
    (a reaped style wraps a long line onto 2- / 4-space lines: '... - on' / '    EVERY footage / photo shot'), and a line that
    ends in ':' with the ONE template line under it ('- On EVERY footage / photo shot (the old-TV look):' / '  {"type": ...}')"""
    units = []                                         # [indent, text]; a blank line ends one
    for ln in (text or "").splitlines():
        ind = len(ln) - len(ln.lstrip())
        if ln.strip() and units and units[-1][1] and ind > units[-1][0] and not _TPL_LINE.match(ln):
            units[-1][1] += " " + ln.strip()
        else:
            units.append([ind, ln.strip()])
    out, i = [], 0
    while i < len(units):
        kids = 0
        while i + 1 + kids < len(units) and units[i + 1 + kids][1] and units[i + 1 + kids][0] > units[i][0]:
            kids += 1
        if units[i][1].endswith(":") and kids == 1:
            out.append(units[i][1] + " " + units[i + 1][1]); i += 2
        else:
            out.append(units[i][1]); i += 1
    return [x for x in out if x]


def _base_notes(st):
    """the templates the style's notes DEFINE as its base / default shot or put on EVERY footage shot: a clause of a logical line
    (_note_units, cut at a sentence end or a ';') whose wording says so (_base_wording) and that names that one template and no
    other (its {"type": ...}, name(...) or a style-prefixed name: 2026-11-15 review - the nearest of two was a device's trigger)"""
    out = set()
    for ln in _note_units((st or {}).get("planner") or ""):
        for cl in re.split(r"(?<=[.;!?])\s+", ln):
            if _base_wording(cl):
                tps = {n for m in _TPL_REF.finditer(cl) for n in m.groups() if n and _is_tpl(n)}
                if len(tps) == 1:
                    out |= tps
    return out


def _is_base(name, st, say=None, pre=()):
    """the template is the style's BASE FOOTAGE template (a member / pack style; never one of the 12 catalog styles): the reaper's
    say first (_base_say); else it draws the shot's own footage and needs nothing more (bg / src / img in its signature, every
    parameter the planner fills has a default: trans / tv / credit / push / grade ...), its name says no caption, and the notes call
    it the base / default shot or put it on every footage shot (_base_notes) - or its doc says FIRST (before any device or caption
    word) that it is a full-frame footage / photo shot, a plain / hero footage shot, the base shot"""
    from studio import styles as _styles
    if not (st or {}).get("id") or st["id"] in {s_["id"] for s_ in _styles.STYLES}:
        return False
    say = _base_say(st) if say is None else say
    if name in say:
        return bool(say[name]) and _takes_footage(name)
    if not _takes_footage(name) or _tparams(name, required=True) or _CAP_TOK.search(_short(name, st, pre)):
        return False
    if name in _base_notes(st):
        return True
    from studio import motion as M
    doc = " ".join((getattr(getattr(M, name, None), "__doc__", None) or "").split())[:240]
    b = _BASE_DOC.search(doc)
    return bool(b) and not _SIG_DOC.search(doc[:b.start()]) and not _CAP_DOC.search(doc[:b.start()])


def base_templates(st):
    """the style's BASE FOOTAGE templates (_is_base) among the templates its notes offer, in their order"""
    if not st:
        return []
    say, pre = _base_say(st), _prefixes()
    return [n for n in style_templates(st) if _is_base(n, st, say, pre)]


def _base_back(order, gm, got, base, prior, pdir, lines, ends):
    """graphics-merge: a footage shot of a merged part that had the style's base footage template before the graphics pass and has
    no template now gets it back, as it was (the member restored 142 shots from plan_parts/plan.before_graphics.json by hand).
    Before = that backup when it is THIS split's (its first merge wrote it), else prior (the plan as read); the same shot = the same
    id and start; never on a card (it has no footage). Only where an agent stripped it (2026-11-15 review: a base template the
    member took off later - by hand, a review - came back at every later merge): one of the split's rows says "template": null
    there (its g<k>.json, or g<k>.first.json: the first pass studio.mapping keeps), in the part's first merge since this rule
    (gmerged.json "base": the merges before it applied those nulls), and the shot has the window it had at the split (ends = its
    end now: the test the rows get - a re-plan, a review fill)"""
    mark = (_read(os.path.join(pdir, "plan_parts", "gmerged.json"), {}) if pdir else None) or {}
    done = set(mark.get("base") or []) if mark.get("made") == gm.get("made") else set()
    mine, was = set(), gm.get("shots") or {}
    for p in gm.get("parts") or []:
        if p.get("k") not in got or p.get("k") in done:
            continue
        rows, fj = list(got[p["k"]]), os.path.join(pdir, "plan_parts", f"g{p['k']}.first.json") if pdir else ""
        try:
            rows += _grows(open(fj, encoding="utf-8").read()) if fj and os.path.exists(fj) else []
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            pass
        ids = set(p.get("ids") or [])
        for r in rows:
            i = r.get("id")
            i = int(i) if isinstance(i, str) and re.fullmatch(r"\d+", i.strip(), re.ASCII) else i
            if "template" in r and r["template"] is None and i in ids:
                mine.add(i)
    if not mine:
        return
    olds = []
    bk = os.path.join(pdir, "plan_parts", "plan.before_graphics.json") if pdir else None
    if bk and os.path.exists(bk) and os.path.getmtime(bk) >= float(gm.get("made") or 0):
        old = _read(bk)
        olds.append({s.get("id"): s for s in reversed((old.get("shots") if isinstance(old, dict) else None) or [])
                     if isinstance(s, dict)})
    olds.append(prior)
    for s in order:
        if s.get("id") not in mine or s.get("template") or s.get("kind") not in ("video", "image", "screenshot"):
            continue
        w = was.get(str(s.get("id")))
        w0, w1 = (w[0], w[1]) if isinstance(w, list) and len(w) == 2 else (w, None)
        try:
            if w0 is None or abs(_start(s) - float(w0)) > 0.01 or (w1 is not None and abs(ends[id(s)] - float(w1)) > 0.01):
                continue
        except (TypeError, ValueError, KeyError):
            continue
        for old in olds:
            o = old.get(s.get("id"))
            tp = o.get("template") if isinstance(o, dict) else None
            if isinstance(tp, dict) and tp.get("type") in base and abs(_start(o) - _start(s)) <= 0.01:
                s["template"] = json.loads(json.dumps(tp))
                lines.append(f"[graphics] shot {s.get('id')}: its base footage template {tp['type']} put back - the plan had it before "
                             f"the graphics pass (the style's own footage shot is never removed by it)")
                break


def device_class(name, st=None, full=(), over=None, pre=(), measured=(), base=None):
    """"sig" - a SIGNATURE device (a map, chart, time jump, document, split, callout, number, name plate ...: what makes the style
    look like its reference) -, "cap" - a PLAIN CAPTION (it only prints words: a label, a low line, a kicker, a title, a subtitle,
    two text boxes, and a text-only stage: a title / question / statement / quote / definition card on its own page) - or "other"
    (a chapter card: the video's structure). over = {name: True (caption) | False} the style's own say (devices.json "caption",
    STYLE "caption_templates") decides first; then a chapter card = other, and a text-only stage (text_stage) = cap - unless the
    reaper measured it on the reference (measured: devices.json's devices: then it IS the reference's device); else a REQUIRED data
    / picture parameter (value, points, route, center ...) = sig; else the name (its style-id prefix off: flight_probe_routemap ->
    routemap) - map / chart / jump / doc / split / plate ... = sig, label / lowline / kicker / title / transcript ... = cap; else one
    the notes call full-screen = sig; else what its doc says it draws first (a document, a card, a picture ... = sig; a label, a
    stamp, a phrase ... = cap); else a template that takes words = cap. Before all of them (2026-11-15): "base" - the style's BASE
    FOOTAGE template (_is_base; base = the style's list when the caller has it, () = none: the rules before), neither sig nor cap;
    right after it (2026-11-26) the GTA UI end screen (PG.END_SCREEN) = "other": the video's structure, like a chapter card (its
    last shot, YouTube's own slots) - it fell through to "takes words" (a caption: the caption-share WARN came back)"""
    if (name in base) if base is not None else _is_base(name, st, None, pre):
        return "base"
    if name == PG.END_SCREEN:                          # (2026-11-26) the GTA UI end screen: the video's structure, like a
        return "other"                                 # chapter card - never a caption or a signature device in the quota
    if over and name in over:
        return "cap" if over[name] else "sig"
    if name in ((st or {}).get("caption_templates") or ()):
        return "cap"
    ps = _tparams(name) or []
    short = _short(name, st, pre)
    if _CHAPTER.search(short):
        return "other"
    if name not in measured and text_stage(name, st, pre):
        return "cap"
    if set(_tparams(name, required=True) or []) & _DATA_K or _SIG_W.search(short):
        return "sig"
    if _CAP_W.search(short):
        return "cap"
    if name in full:
        return "sig"
    from studio import motion as M
    doc = " ".join((getattr(getattr(M, name, None), "__doc__", None) or "").split())[:240]
    s_, c_ = _SIG_DOC.search(doc), _CAP_DOC.search(doc)
    if s_ or c_:
        return "sig" if s_ and (not c_ or s_.start() < c_.start()) else "cap"
    return "cap" if [k for k in ps if k not in _LAYOUT_K] else "sig"


def style_templates(st):
    """the templates the style offers its agents, in the notes' order: the JSON examples of its notes ({"type": "<name>"}, an
    "overlays:" passage the merge drops left out) and the rows of its template catalog (plan_gemini._style_catalog) - each one that
    really builds; a word of its prose ("at every chapter") is never one"""
    if not st:
        return []
    notes, _ = _kept_overlays(st.get("planner") or "")
    typed = re.findall(r'"type"\s*:\s*"([a-z][a-z0-9_]{2,40})"', notes)
    try:
        cat = re.findall(r"^- ([a-z][a-z0-9_]{2,40})\(", PG._style_catalog(st), re.M)
    except Exception:                                  # noqa: BLE001 - a broken style's catalog: its notes' examples only
        cat = []
    keys, out = st.get("plan") or {}, []
    for n in dict.fromkeys(typed + cat):
        if n not in PG.OVERLAY_TYPES and n not in keys and (n in PG.BUILTIN_TPL or PG._style_tpl(st, n)):
            out.append(n)
    return out


def own_templates(st):
    """the motion templates the style registers itself (handoff 2026-11-22-channel-workflow-test item 4): a member's / reaped / pack
    style's theme.py TEMPLATES (user_styles), or a private house style's module (studio/motion_<x>.py with its STYLE dict): its
    TEMPLATES, or - Signal's list stays empty - every template function (ctx, t0, dur, ...) it holds from its own files (motion_signal
    imports them from motion_signal2 / 3: a module named like it); each one studio.motion has, never an Animation Builder / borrowed
    wrapper (_ab_wrapper). [] for a built-in style (its notes give the JSON), an Animation Builder style or when it cannot tell"""
    if not st or not st.get("id"):
        return []
    import inspect
    try:
        from studio import motion as M, user_styles as US
        mod = US._load(st["id"]) if st["id"] in US._ids() else None
        if mod is None:
            mod = next((m for n, m in list(sys.modules.items()) if n.startswith("studio.motion_") and m is not None
                        and isinstance(getattr(m, "STYLE", None), dict) and m.STYLE.get("id") == st["id"]), None)
    except Exception:                                  # noqa: BLE001 - a broken style: its own load says why, no warning from here
        return []
    if mod is None:
        return []
    fns = list(getattr(mod, "TEMPLATES", None) or []) or [
        v for v in vars(mod).values() if inspect.isfunction(v) and str(v.__module__).startswith(mod.__name__)]
    # an Animation Builder / borrowed wrapper: its planner line is written for it, never for a hand pick (studio/animbuilder.py check
    # forbids naming one) - so never the advice to name it
    fns = [f for f in fns if not getattr(f, "_ab_wrapper", False)]
    out = []
    for fn in fns:
        name = getattr(fn, "__name__", "")
        try:
            if callable(getattr(M, name, None)) and list(inspect.signature(fn).parameters)[:3] == ["ctx", "t0", "dur"]:
                out.append(name)
        except (TypeError, ValueError):
            continue
    return list(dict.fromkeys(out))


def tpl_warning(st):
    """the one [plan] WARNING line when the style registers templates of its own but its planner text names none of them (2026-11-22:
    the owner's Signal had "planner": "" - every video came out footage + generic overlays only, silently) - '' otherwise. Said by
    plan_gemini's prepare (so plan_agents split too) and plan_agents graphics; app.reaper done refuses such a style"""
    own = own_templates(st)
    if not own or style_templates(st):
        return ""
    return (f"[plan] WARNING: style {st['id']} names no template in its planner text - its own graphics will not be used "
            f"({len(own)} registered: {', '.join(own[:6])}{' ...' if len(own) > 6 else ''} - name them in its planner notes)")


def _distinct(pairs, gap=GFX_SIGHT_GAP):
    """sightings [(reference, s)] -> how many appearances: one per reference, two less than `gap` s apart are the same one"""
    n, by = 0, {}
    for ref, s in pairs:
        by.setdefault(ref, []).append(s)
    for ts in by.values():
        last = None
        for s in sorted(ts):
            if last is None or s - last >= gap:
                n += 1
            last = s
    return n


def _breakdown_counts(p, tpls):
    """BREAKDOWN.md's device lines ("- route map (flight_probe_routemap; ...) - 10.7, 128, 145 s: ...") -> {template: times seen}"""
    try:
        txt = open(p, encoding="utf-8").read()
    except OSError:
        return {}
    m = re.search(r"^##\s*Devices\b.*?$(.*?)(?=^##\s|\Z)", txt, re.M | re.S)
    out = {}
    for ln in (m.group(1) if m else "").splitlines():
        for t in tpls:
            g = re.search(r"\(\s*" + re.escape(t) + r"\b[^)]*\)\s*[-–]\s*((?:\d+(?:\.\d+)?\s*,\s*)*\d+(?:\.\d+)?)\s*s\b", ln)
            if g:
                out[t] = out.get(t, 0) + len(set(re.findall(r"\d+(?:\.\d+)?", g.group(1))))
                break
    return out


def _vdur(f):
    """a video's length in s (ffprobe; 0 when it cannot tell)"""
    import subprocess
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True,
                           text=True, timeout=30)
        return float((r.stdout or "0").strip() or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0.0


def _ref_minutes(sid, D, res):
    """the reference minutes the devices were counted in: devices.json "minutes", else research/channel_style.json's analysed span
    (the fetched windows / whole videos), else the length of the request's reference files"""
    v = (D or {}).get("minutes")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
        return float(v)
    cs = _read(os.path.join(res, "channel_style.json"), {}) or {}
    try:
        span = float((((cs.get("rhythm") or {}).get("combined")) or {}).get("span_s") or 0)
    except (TypeError, ValueError, AttributeError):
        span = 0.0
    if span > 0:
        return span / 60
    from studio import user_styles as _us
    try:
        files = _us.read(sid).get("files") or []
    except (OSError, ValueError):
        files = []
    tot = sum(_vdur(_us.path(sid, f)) for f in files if isinstance(f, str) and os.path.isfile(_us.path(sid, f)))
    return tot / 60 if tot > 0 else None


def measured(st):
    """a reaped style's measured devices: research/devices.json (each device's sightings "ref" + "seen", or its "count" when the
    reaper counted every appearance) and BREAKDOWN.md's device lines, the most of them per template, over the reference minutes
    (_ref_minutes) -> {"count": {template: n}, "name": {template: device name}, "caption": {template: bool}, "minutes": m} or None"""
    sid = (st or {}).get("id")
    if not sid:
        return None
    from studio import user_styles as _us
    res = _us.path(sid, "research")
    D = _read(os.path.join(res, "devices.json"))
    devs = [d for d in ((D or {}).get("devices") or []) if isinstance(d, dict) and isinstance(d.get("template"), str)]
    if not devs:
        return None
    seen, per, name, cap, once = {}, {}, {}, {}, set()
    for d in devs:
        t = d["template"]
        name.setdefault(t, str(d.get("name") or t))
        if isinstance(d.get("caption"), bool):
            cap[t] = d["caption"]
        if d.get("once"):                              # one per video (an opening title, an end card): never a part's minimum
            once.add(t)
        mine = []
        for x in [d.get("ref")] + list(d.get("seen") or []):
            m = re.match(r"\s*(.+?)\s*@\s*(\d+(?:\.\d+)?)\s*$", str(x or ""))
            if m:
                mine.append((re.sub(r"_(open|mid|end)$", "", m.group(1)), float(m.group(2))))
        seen.setdefault(t, []).extend(mine)
        n = d.get("count")
        n = int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0 else 0
        per[t] = per.get(t, 0) + max(n, _distinct(mine))
    bd = _breakdown_counts(os.path.join(res, "BREAKDOWN.md"), list(name))
    count = {t: max(per.get(t, 0), _distinct(seen.get(t, [])), bd.get(t, 0)) for t in name if t not in once}
    helper = {}                                        # a helper template: "the same device as <template>" = that device, else
    for h, why in ((D or {}).get("helpers") or {}).items():   # none of the reference's (old plan rows: "other" in the mix)
        g = re.search(r"same (?:device|renderer|drawing) as ([a-z][a-z0-9_]+)", str(why or ""))
        if isinstance(h, str) and h not in name:
            helper[h] = g.group(1) if g and g.group(1) in name else None
    minutes = _ref_minutes(sid, D, res)
    return {"count": count, "name": name, "caption": cap, "helper": helper, "minutes": round(minutes, 2) if minutes else None,
            "once": sorted(once)}


def _nouse(st):
    """the style's templates its own catalog row calls "do not use" (pictures no planner can give: plan_gemini._style_catalog, the
    coordinate fix applied) - the graphics prompt says pick another template there, so the quota never asks for them"""
    try:
        cat = _coord_fix(PG._style_catalog(st), st)
    except Exception:                                  # noqa: BLE001 - a broken style's catalog: none marked
        return set()
    return {m.group(1) for m in re.finditer(r"^- ([a-z][a-z0-9_]+)\(.*" + re.escape(_NOUSE), cat, re.M)}


_PACE = re.compile(r"\bevery\s+(\d+(?:\.\d+)?)(?:\s*(?:-|–|to)\s*\d+(?:\.\d+)?)?\s*(seconds?|secs?|s|minutes?|mins?|min)\b", re.I)
_ONCE = re.compile(r"\b(?:once (?:a|per|in the|in a) video|one (?:a|per) video|only once|once only|at the (?:very )?(?:start|end) of "
                   r"the video|opening title|end card)\b", re.I)
_EVERY_CH = re.compile(r"\b(?:at|on|for) (?:every|each|the) (?:new )?chapter(?: start)?s?\b|\bevery chapter\b|\beach chapter\b", re.I)


def _paces(st, names):
    """the style's own pace of each template, from the line of its notes that names it -> {template: the most a minute (60 / the
    shortest gap of "every 60-90 s", "every 1-3 min") | "once" (once a video) | "chapter" (at every chapter)}; a template the notes
    give no pace is left out (no limit) - and the style's pace for ALL its graphics ("A graphic every 15-30 s", "Few graphics: one
    every 30-60 s") as "*" """
    out = {}
    for ln in ((st or {}).get("planner") or "").splitlines():
        here = [n for n in names if re.search(r'"type"\s*:\s*"%s"|\b%s\b' % (re.escape(n), re.escape(n)), ln)]
        m = _PACE.search(ln)
        pace = ("chapter" if _EVERY_CH.search(ln) else "once" if _ONCE.search(ln) else
                60.0 / max(1.0, float(m.group(1)) * (60 if m.group(2).lower().startswith("m") else 1)) if m else None)
        if pace is None:
            continue
        if not here:
            if m and re.search(r"\b(?:graphics?|templates?|animations?|devices?|one)\b[^.]{0,30}\bevery\b", ln, re.I):
                out.setdefault("*", pace)
            continue
        for n in here:
            out.setdefault(n, pace)
    return out


def gquota(st):
    """the style's device quota -> None (no style, or no signature template) or {"sig": [...], "cap": [...], "alias": {helper:
    "sig" | "cap" | "other"}, "full": [...], "source": "measured" | "catalog", "rate": {template: per minute}, "count": {template:
    n}, "name": {template: device name}, "minutes": the reference minutes, "pace": the style's own pace (_paces)}. sig / cap = the
    templates the notes name (what the agents may use; never one its catalog calls "do not use"); "measured" = a reaped style's
    counts of them (measured(): a once-a-video device never counts); alias = its devices.json helpers: the device they draw ("the
    same device as <template>"), else "other" (old plan rows the reference never shows); "base" = its BASE FOOTAGE templates
    (_is_base, 2026-11-15: neither sig nor cap - never counted, never stripped; never a full-screen template for a card shot)"""
    bad = _nouse(st) if st else set()
    names = [n for n in style_templates(st) if n not in bad]
    if not names:
        return None
    m = measured(st) or {}
    full, pre, helper = _full_names(st), _prefixes(), m.get("helper") or {}
    say = _base_say(st)
    base = [n for n in names if _is_base(n, st, say, pre)]
    one = lambda n: device_class(n, st, full, m.get("caption"), pre, set(m.get("name") or ()), set(base))
    alias = {h: ("base" if h in base else one(t) if t else "other") for h, t in helper.items()}
    cls = {n: "base" if n in base else alias.get(n) or one(n) for n in names}
    sig, cap = [n for n in names if cls[n] == "sig"], [n for n in names if cls[n] == "cap"]
    if not sig:
        return None
    cnt = {t: m["count"][t] for t in sig if m.get("minutes") and (m.get("count") or {}).get(t)}
    return {"sig": sig, "cap": cap, "base": base, "alias": alias, "full": sorted((full & set(names)) - set(base)),
            "source": "measured" if cnt else "catalog",
            "rate": {t: round(n / m["minutes"], 4) for t, n in cnt.items()}, "count": cnt,
            "name": {t: m["name"].get(t) or t for t in cnt}, "minutes": m["minutes"] if cnt else None,
            "pace": _paces(st, sig)}


def _reach(q, minutes):
    """the most signature devices the style's own pace allows in `minutes` (q["pace"]: a template paced "once" a video or "at every
    chapter" never counts toward a part's minimum) - None when one of them has no pace (no limit); the style's pace for all its
    graphics ("*") caps it too"""
    pace, tot = q.get("pace") or {}, 0.0
    for t in q.get("sig") or []:
        p = pace.get(t)
        if p in ("once", "chapter"):
            continue
        if not isinstance(p, (int, float)):
            tot = None
            break
        tot += p * minutes
    g = pace.get("*")
    if isinstance(g, (int, float)):
        tot = g * minutes if tot is None else min(tot, g * minutes)
    return tot


def part_quota(q, minutes, n_shots):
    """one part's quota -> {"min": signature devices at least, "cap": the caption share at most, "exp": {template: expected}}: the
    reference's pace scaled to the part's minutes (at least 1); a style without counts (a catalog style): GFX_CAT_RATE a minute of
    the part (at least 1), never more than the style's own notes allow there (_reach: "every 60-90 s" on its only device = 1 in a
    1-minute part; 0 = no minimum in this part); at most half the part's shots (one graphic per shot)"""
    if not q:
        return None
    exp = {t: r * minutes for t, r in (q.get("rate") or {}).items()}
    if exp:
        want = max(1, round(sum(exp.values())))
    else:
        want = max(1, round(minutes * GFX_CAT_RATE))
        reach = _reach(q, minutes)
        if reach is not None:
            want = min(want, int(math.floor(reach + 1e-9)))
    return {"min": min(want, max(1, n_shots // 2)) if want > 0 else 0, "cap": GFX_CAP_SHARE,
            "exp": {t: round(e, 2) for t, e in exp.items()}}


def _classifier(st, q=None):
    """a template name -> "sig" / "cap" / "other" / "base" for counting a plan's graphics (the style's base footage templates first
    - a split made before 2026-11-15 listed one as a caption -, then the GTA UI end screen: "other", never a caption (a split
    made while it was on, 2026-11-22, listed it as one), then the split's own lists, its helpers' devices, device_class)"""
    sig, cap, alias = set((q or {}).get("sig") or ()), set((q or {}).get("cap") or ()), dict((q or {}).get("alias") or {})
    full, pre, memo = (_full_names(st) if st else set()), _prefixes(), {}
    base = set((q or {}).get("base") or ()) | set(base_templates(st))

    def cls(t):
        if t not in memo:
            memo[t] = ("base" if t in base else "other" if t == PG.END_SCREEN else "sig" if t in sig else "cap" if t in cap
                       else alias[t] if alias.get(t) in ("sig", "cap", "other", "base") else device_class(t, st, full, None, pre))
        return memo[t]
    return cls


def gmix(shots, cls):
    """the graphics on these shots by class -> {"sig": Counter, "cap": Counter, "other": Counter, "base": Counter} (templates:
    cls(type) - sig, cap, other for a helper the reference never shows, base = the style's base footage template: never counted;
    overlays: CAPTION_OVERLAYS = cap, the rest - stat, list, count ... - other)"""
    from collections import Counter
    mix = {"sig": Counter(), "cap": Counter(), "other": Counter(), "base": Counter()}
    for s in shots:
        tp = s.get("template")
        typ = tp.get("type") if isinstance(tp, dict) else None
        if isinstance(typ, str) and typ:
            mix[cls(typ)][typ] += 1
        for o in s.get("overlays") or []:
            t = o.get("type") if isinstance(o, dict) else None
            if isinstance(t, str) and t:
                mix["cap" if t in CAPTION_OVERLAYS else "other"][t] += 1
    return mix


def mix_text(mix):
    """'3 signature (flight_probe_routemap 2, flight_probe_doc 1), 4 captions (flight_probe_label 4) = 50 %, 1 other (stat 1)' - and
    '; base footage template on 9 shots (...) - never counted' when the style's base template is there (never in the total)"""
    n = {k: sum(v.values()) for k, v in mix.items()}
    tot = n["sig"] + n["cap"] + n["other"]
    f = lambda c: " (" + ", ".join(f"{t} {x}" for t, x in c.most_common()) + ")" if c else ""
    return (f"{n['sig']} signature{f(mix['sig'])}, {n['cap']} caption{'s' if n['cap'] != 1 else ''}{f(mix['cap'])}"
            + (f" = {n['cap'] / tot:.0%} of {tot}" if tot else "") + f", {n['other']} other{f(mix['other'])}"
            + (f"; base footage template on {n['base']} shot{'s' if n['base'] != 1 else ''}{f(mix['base'])} - never counted"
               if n.get("base") else ""))


def _quota_lines(q, pq, minutes, n_shots, now, capov=("lower_third", "tag")):
    """the graphics prompt's DEVICE QUOTA block (q = gquota, pq = part_quota, now = gmix of the part's shots as they are, capov =
    the caption overlays this prompt offers)"""
    if not q or not pq:
        return []
    caps = list(q["cap"]) + [o for o in capov if o not in q["cap"]]
    ex_sig = max(3, pq["min"])                         # an example of the share: N signature devices allow this many captions
    most = max(1, math.floor(pq["cap"] / (1 - pq["cap"]) * ex_sig + 1e-9))
    top = sorted(q.get("count") or {}, key=lambda t: -q["count"][t])
    rest = [t for t in q["sig"] if t not in top]
    L = ["", "## Device quota - this style's own animations (the merge counts it in your part and warns when it is missed)",
         "- SIGNATURE devices (the style's templates that are not plain captions): " + ", ".join(top or rest)
         + (f" (also: {', '.join(rest)})" if top and rest else "") + "."]
    if q.get("rate"):
        tot = sum(q["count"].values())
        L.append(f"- Measured on the style's reference: {tot} of them in {q['minutes']:.1f} min ({tot / q['minutes']:.1f} a minute) - "
                 + ", ".join(f"{q['name'].get(t) or t} ({t}) {q['count'][t]}" for t in top) + ".")
        exp = [(t, e) for t, e in sorted(pq["exp"].items(), key=lambda x: -x[1]) if e >= 1]
        L.append(f"- Your part is {minutes:.1f} min ({n_shots} shots): put AT LEAST {pq['min']} signature devices in it (the reference's "
                 f"pace)" + (" - about " + ", ".join(f"{round(e)} x {t}" for t, e in exp) if exp else "") + "; the kinds the reference "
                 f"uses most first, where your words carry them.")
    else:
        L.append(f"- Put AT LEAST {pq['min']} signature devices in your part ({n_shots} shots, {minutes:.1f} min) - different ones where "
                 f"the words allow." if pq["min"] > 0 else
                 f"- No minimum in your part ({n_shots} shots, {minutes:.1f} min): the style's notes pace its signature devices slower "
                 f"than that - one only where its words carry it.")
    L += ["- Each one on a shot whose words carry its trigger (the style notes below say when each one fits: a place or a route, a "
          "value over time, a jump in time, a report or an article, two things compared, a part named, a number said, a person "
          "named ...) - with the facts and numbers that shot says; never one the words do not support.",
          f"- PLAIN CAPTIONS ({', '.join(caps)}): at most {pq['cap']:.0%} of your part's graphics (templates + overlays) - "
          f"{ex_sig} signature devices allow at most {most} caption{'s' if most != 1 else ''}. A caption on a shot whose words carry "
          f"a signature device's trigger is wrong there: replace it with that device (\"template\" + \"overlays\": [] when the "
          f"device replaces a caption overlay)."]
    if q.get("base"):                                  # (2026-11-15: counted as a caption, the agents stripped it from 142 shots)
        L.append(f"- BASE FOOTAGE TEMPLATE{'S' if len(q['base']) > 1 else ''} ({', '.join(q['base'])}): the style's own footage shot "
                 f"(its frame, grade, transitions) - neither a signature device nor a caption, never counted in this quota. Keep it: "
                 f"never remove it (a \"template\": null on it is ignored - the merge keeps it); another of the style's templates "
                 f"replaces it only on a shot whose words carry that template.")
    L.append(f"- Now in your part: {mix_text(now)}.")
    return L


def _gquota_report(plan, gm, st):
    """graphics-merge's device mix of every part (its FINAL shots) against the split's quota -> lines; a WARN when a part has none
    of the style's signature devices (or fewer than its minimum, or more captions than its share). A split made before 2026-11-15
    (its quota has no "base") whose lists hold a template that is the style's base footage template now: the WARN names only
    today's signature devices, the part's minimum is counted as a new split counts it, and the WARN asks for a new split - its
    prompts count that template, so its agent run again reads the same thing (the fix's review: Red Protocol's footage)"""
    q = gm.get("quota") if "quota" in gm else gquota(st)   # (a split from before the quota: the style's lists now)
    cls, by, lines, tot = _classifier(st, q), {s.get("id"): s for s in plan.get("shots") or []}, [], None
    slug = gm.get("slug") or "<slug>"
    sig = [t for t in (q or {}).get("sig") or [] if cls(t) == "sig"]
    old = [t for t in list(q.get("sig") or []) + list(q.get("cap") or []) if cls(t) == "base"] if q and "base" not in q else []
    qn = dict(q, sig=sig, rate={t: r for t, r in (q.get("rate") or {}).items() if t in sig}) if old else q
    for p in gm.get("parts") or []:
        mix = gmix([by[i] for i in p.get("ids") or [] if i in by], cls)
        tot = mix if tot is None else {k: tot[k] + mix[k] for k in mix}
        ns, nc = sum(mix["sig"].values()), sum(mix["cap"].values())
        n = ns + nc + sum(mix["other"].values())
        pq = p.get("quota") or {}
        if old and pq.get("min") and all(isinstance(p.get(x), (int, float)) for x in ("t0", "t1")):
            pq = dict(pq, min=min(pq["min"], part_quota(qn, (p["t1"] - p["t0"]) / 60, len(p.get("ids") or []))["min"]))
        lines.append(f"[graphics] g{p['k']} mix: {mix_text(mix)}"
                     + (f" | quota: >= {pq['min']} signature, captions <= {pq['cap']:.0%}" if pq.get("min") else ""))
        if not sig:
            continue
        bad = []
        if ns == 0 and pq.get("min") != 0:                 # (a minimum of 0: the style's own pace reaches none in this part)
            bad.append(f"none of the style's signature devices ({', '.join(sig[:10])}{' ...' if len(sig) > 10 else ''})")
        elif pq.get("min") and ns < pq["min"]:
            bad.append(f"{ns} signature device{'s' if ns != 1 else ''}, its minimum is {pq['min']}")
        if pq.get("cap") and n and nc / n > pq["cap"] + 1e-9:
            bad.append(f"captions are {nc / n:.0%} of its {n} graphics (at most {pq['cap']:.0%})")
        if bad:
            lines.append(f"[graphics] WARN g{p['k']}: " + "; ".join(bad) + (
                f" - this split was made before 2026-11-15: its prompts count {', '.join(old)} (the style's own footage shot, never "
                f"counted now) as a device or a caption, and its agent run again reads the same - make a new split: python -m "
                f"studio.plan_agents graphics {slug}, its agents, then graphics-merge" if old else
                f" - run g{p['k']}'s agent again (projects/{slug}/plan_parts/g{p['k']}.prompt.md), then graphics-merge")
                + f"; a counter video: python -m studio.mapping map {slug}")
    if tot is not None and len(gm.get("parts") or []) > 1:
        lines.append(f"[graphics] the whole video: {mix_text(tot)}")
    return lines


def _gmark(pd, gm, got):
    """plan_parts/gmerged.json: which parts of THIS split are merged into plan.json (studio.mapping merges its rows on top of them);
    "base" = the parts merged since graphics-merge keeps the style's base footage template (2026-11-15: _base_back puts an agent's
    strip back only in a part's first such merge)"""
    p = os.path.join(pd, "gmerged.json")
    old = _read(p, {}) or {}
    same = old.get("made") == gm.get("made")
    parts, base = (set(old.get("parts") or []), set(old.get("base") or [])) if same else (set(), set())
    try:
        _write(p, {"made": gm.get("made"), "parts": sorted(parts | set(got)), "base": sorted(base | set(got)), "at": time.time()})
    except OSError:
        pass


def _gprompt(slug, part, n, rows, st, subject, rules, beats, before, after, paras=(), own=False, quota=None, scenes=False, lang=None):
    """one graphics agent's full instructions (plan_parts/g<k>.prompt.md). paras = the script.md paragraphs this part says
    (_paras_for, as split() gives its planners), own = the transcript IS the script's words (_is_script: no second copy), quota =
    (gquota, part_quota): the DEVICE QUOTA block; scenes = Reaper scenes on (plan_gemini.scenes_on: the Scenes rule, each shot's
    words tagged [number] / [quote] in the video's language lang, the SCENES block at the end - off: the brief as before)"""
    k, t0, t1 = part["k"], part["t0"], part["t1"]
    style = _style_block(st, subject, k, n)
    sov = _OWN_OV in style                             # the style brings its own overlays (they replace the four generic ones)
    ov = {"type": "lower_third", "at": 1.2, "at_word": "<the word that moment starts on>", "kicker": "<2-3 words>",
          "text": "<6 words or fewer>", "dur": 3.5}
    ex = {"shots": [{"id": "<a shot id from your table>", "overlays": [ov]}]}   # never a real id: a copied example changed nothing
    if st:                                             # (the real g1 example removed shot 2's circle_spec when copied)
        ex["shots"][0]["template"] = {"type": "<one of the style's template names>", "<its parameter>": "<what the narrator says there>",
                                      "at_word": "<the word it comes on with>"}
        ex["shots"].append({"id": "<another shot id from your table>", "template": None})
    nt, no = sum(1 for r in rows if r["shot"].get("template")), sum(len(r["shot"].get("overlays") or []) for r in rows)
    tpl = ("- Templates: only the types the STYLE block below names, with the parameters it gives (a key it does not take is left "
           "out); one that does not build the way the renderer calls it, or holds a \"media:<shot id>\" or a \"<placeholder>\", is "
           "dropped (a picture path that does not exist: dropped too - a bg / img / src that is no file is only left out: the "
           "shot's own footage fills it). "
           "Never \"t0\" / \"dur\" (the merge removes them) and no \"bg\" / \"img\" / \"src\" (the renderer fills them from the shot's own "
           "footage). A template marked \"do not use\", or whose parameters this file does not let you fill: another template, or "
           "none." + (" An item_card only on an \"image\" shot (kinds never change now) - on another kind it is dropped; a "
                      "teaser_strip only in a video with item cards." if re.search(r"\bitem_card\b", style) else "")
           + " " + TPL_WORD.replace("your sentence list", "THAT shot's words in the table") if st else
           "- No style chosen: no templates (the merge drops them), overlays only.")
    names = ("THE SCRIPT at the end spells them (the transcript mishears names) - but \"at_word\" is still copied from the shot's "
             "words in the table (the renderer looks it up in the transcript)" if paras and not own else
             "the words spell them" + (" (they are the script's own words)" if paras else ""))
    out = [f"# Graphics pass, part {k} of {n} - projects/{slug}",
           "STOP - everything you need is in THIS file. Do NOT open, read or search any other file (no code, no style folder, no "
           "CLAUDE.md, no memory or notes) and run no command - even where the style notes below say to read code: every template "
           "with its parameters is listed below. Work in one pass from this file, write the JSON ONCE with the Write tool, then reply "
           "with the one line.",
           f"The shots of this faceless YouTube video are planned and their footage is downloading now. You add the STYLE's graphics "
           f"to part {k} of {n} ({t0:.1f}-{t1:.1f} s, {len(rows)} shots): its templates and text overlays, on the exact words the "
           f"narrator says. " + (f"{n - 1} other agent{'s' if n > 2 else ''} do the other parts at the same time; " if n > 1 else "")
           + "a merge checks every graphic and writes them into plan.json.",
           "", "## Your output - the only thing you do",
           f"- Write ONLY this file, plain JSON: projects/{slug}/plan_parts/g{k}.json = {{\"shots\": [<change>, ...]}} - one entry per "
           f"shot you CHANGE (leave the others out; {{\"shots\": []}} when none needs a change), like this (no comments in the file):",
           json.dumps(ex, ensure_ascii=False),
           "- \"template\": the shot's whole new template; null removes its template; leave the key out to keep the one it has.",
           "- \"overlays\": the shot's COMPLETE new overlay list (the current ones you keep included); [] removes them; leave the key "
           "out to keep them as they are.",
           "- Nothing else: a shot's start, kind, queries and must_show are fixed (its footage is being fetched for them) - the merge "
           "ignores any other key.",
           "- Edit no other file (never plan.json, words.json, sources.json or any code); run no fetch, rushes or download command.",
           f'- Then reply with one line: "g{k}: N shots changed, T templates, M overlays".',
           "", "## Hard rules - the merge checks them (a graphic that breaks one is dropped; the shot keeps what it has now)",
           "- \"id\" = one of YOUR shot ids (the table below) - never another part's.", tpl, GFX_NUM_RULE] + ([_scn_rule()] if scenes else []) + [
           "- Every overlay has \"at\" (seconds after the shot's start) AND \"at_word\" (the word that moment starts on, copied from "
           "THAT shot's words; punctuation does not matter): the renderer lands it on the first word inside the shot that starts "
           f"with it (none there: on at) - the merge places it the same way. That word / at at least {GFX_AT_END:g} s before the "
           "shot ends (a later one is never drawn: dropped). Two overlays of one shot are never on screen together: the later one "
           "appears (0.6 s before its word for a stat, else 0.15 s) only after the earlier one is gone (its word + its dur) - the "
           f"earlier one is shortened to make room when {GFX_MIN_D:g} s of it stay, else the later one is dropped. A text holding a "
           "\"<placeholder>\" is dropped. Types and "
           "keys: " + ("the style's OVERLAYS in the STYLE block (they replace lower_third / stat / tag / list); the OVERLAY RULES at "
                       "the end give only the timing." if sov else "the OVERLAY RULES at the end."),
           "", "## Your job (the merge cannot check it)",
           "- Every name or fact on screen (texts, labels, captions, a template's words) is one the narrator says IN THAT SHOT - "
           "never a name, fact or number those words do not say.",
           "", "## What to do",
           "- Go through your shots in order. Where the words say a number, a comparison, a place or a route, a date, a list or a key "
           "claim, or a chapter starts: the style's template or overlay for it, at the density the style block gives (overlays about "
           "1 of every 2 shots; none where nothing is worth showing) - vary them.",
           "- The current graphics (an automatic first plan) stay unless one is wrong for its words or a better one fits there: keep "
           f"what is right, add what is missing. Now: {nt} templates and {no} overlays on these {len(rows)} shots ({t1 - t0:.0f} s).",
           f"- Text restates what the narrator says, short (2-6 words); names spelled as {names}."]
    base_ = set(base_templates(st)) if st and any(r["shot"].get("template") for r in rows) else set()
    late = [r["id"] for r in rows if _no_word(r["shot"].get("template"), st, base_)]   # (2026-11-15 review: Gemini's templates had
    if late:                                           # none, and "the current graphics stay" kept them so - on the cut, seconds early)
        out.insert(len(out) - 1, "- Current templates with no \"at_word\" yet - write each again whole with its word (or \"on_cut\": "
                                 "true for one that IS the shot), unless a better one replaces it: shot"
                                 + ("s " if len(late) > 1 else " ") + ", ".join(map(str, late)))
    es_ = [r["id"] for r in rows if _asks_end(r["shot"])]
    if es_ and not PG.switched_off(PG.END_SCREEN) and not PG.own_no_end(st):   # (2026-11-26) the merge leaves its row out
        out.insert(len(out) - 1, f"- Shot {', '.join(map(str, es_))} holds the end screen ({PG.END_SCREEN}: the video's last shot, "
                                 "YouTube's end-screen slots) - write no row for it: nothing else goes on that shot (the merge "
                                 "leaves any row for it out)")
    if quota and quota[0] and quota[1]:                # the style's signature devices at the reference's pace, captions capped
        capov = ([o for o in CAPTION_OVERLAYS if re.search(r'"type"\s*:\s*"%s"' % o, style)] if sov else ["lower_third", "tag"])
        out += _quota_lines(quota[0], quota[1], (t1 - t0) / 60, len(rows), gmix([r["shot"] for r in rows], _classifier(st, quota[0])),
                            capov)
    tb = _taste(slug, "graphics")                      # (2026-11-23) their remembered taste, right after their rules (the rules win)
    out += ["", "## The member's rules (they beat the style)",
           rules.strip() if rules else (NO_RULES_TASTE if tb else NO_RULES)]
    if tb:
        out += ["", "## The member's taste (after their rules)", tb]
    if beats:
        out += ["", "## Chapters / beats in your part (script.md; times estimated on this voice-over)"]
        out += [f"- beat {b['n']} of {b['of']}, ~{b['t']:.1f} s: {b['name']}" + (f" | {b['rest']}" if b["rest"] else "") for b in beats]
        out += ["A style with a chapter card puts it on the shot where a beat starts (the merge numbers every chapter card in time "
                "order)."]
    tag = (lambda t: _SCN().tags(t, lang)) if scenes else (lambda t: "")   # ([number] / [quote]: linekinds' own reading, SC2b)
    out += ["", "## Your shots (id | start-end s (length) | kind | must_show | the words spoken over it | its graphics now)"]
    out += [f"{r['id']} | {r['t0']:.1f}-{r['t1']:.1f} ({r['t1'] - r['t0']:.1f} s) | {r['shot'].get('kind')} | "
            f"{r['shot'].get('must_show') or ''} | {tag(r['said'])}\"{r['said']}\" | {_gnow(r['shot'])}" for r in rows]
    if before or after:
        out += ["", "## Context only (other agents' shots - change nothing there)"]
        out += [f"{w}: {r['id']} | {r['t0']:.1f} s | \"{r['said']}\" | {_gnow(r['shot'])}"
                for w, rs in (("before", before), ("after", after)) for r in rs]
    if style:
        out += ["", "## The style (its planner notes: follow what they say about templates and overlays - the shots, their kinds and "
                    "queries are fixed now)", style]
    out += ["", _overlay_rules(own=sov)]
    if paras and not own:                              # the transcript mishears names (Halsey: "Hall" for USS Hull, "Farragot")
        out += ["", "## THE SCRIPT (what this part says - for the exact names, spellings and numbers; at_word still comes from "
                    "the shot's words above)"] + list(paras)
        off = [w for w in _off_script([r["said"] for r in rows], paras) if not w.isdigit()][:25]
        if off:                                        # (cape-horn: "Lamae Strait" for the Le Maire Strait on a lower third)
            out += ["", "Words in your shots that THE SCRIPT does not have (most are misheard names - on screen, spell them as "
                        "THE SCRIPT does): " + ", ".join(off)]
    if scenes:                                         # (RI phase 3 SC2b: the scene language - the very block Gemini gets)
        out += ["", _SCN().spec_text()]
        try:                                           # (2026-11-27 review: then the scene memory's frozen lines, as in Gemini's
            from studio import scenemem as _SM         #  prompt: the scenes these agents add or swap lean the same way - read
            ml = _SM.planner_block(slug, os.path.join("projects", slug))   # from the video's own folder, as its taste)
        except Exception:                              # noqa: BLE001 - the memory never stops the pass
            ml = ""
        if ml:                                         # (off or nothing counted: the brief as before)
            out += ["", ml]
    return "\n".join(out)


def graphics(slug, parts=None, log=print, quiet=False):
    """the graphics agents' prompts on the plan's shots: plan_parts/g<k>.prompt.md (each complete on its own) + gmeta.json ->
    [(k, n_shots)]. Parts by time (the shot nearest k/N of the video), about GFX_PER_PART shots each"""
    plan = _read(os.path.join("projects", slug, "plan.json"))
    if not plan or not plan.get("shots"):
        raise SystemExit(f"[graphics] {slug}: no plan.json yet - plan first (python -m studio.plan_gemini {slug})")
    wd = _read(os.path.join("projects", slug, "words.json"))
    if not wd or not wd.get("words"):
        raise SystemExit(f"[graphics] {slug}: no words.json")
    shots = sorted(plan["shots"], key=_start)
    if any(not isinstance(s.get("id"), int) or isinstance(s.get("id"), bool) for s in shots):
        raise SystemExit(f"[graphics] {slug}: plan.json has shots without an id - not a planned video")
    j = _job(slug); o = j.get("options") or {}
    from studio import styles as _styles
    st = _styles.get(plan["style"]) if plan.get("style") else None   # the style the plan was made with (its plan keys are in it)
    tw = tpl_warning(st)
    if tw:                                             # (2026-11-22: its planner names none of its own templates - said, never silent)
        log(tw)
    channel, subject = o.get("channel") or plan.get("watermark") or None, plan.get("subject") or ""
    words, sents = wd["words"], PG.sentences(wd["words"])
    T = float(wd.get("duration") or words[-1]["e"])
    n = n_gparts(len(shots), parts)
    bounds = [0] + _gseams(shots, n, T) + [len(shots)]
    pd = _dir(slug); os.makedirs(pd, exist_ok=True)
    for f in os.listdir(pd):
        if re.fullmatch(r"g\d+\.json|g\d+\.prompt\.md|gmeta\.json|g\d+\.first\.json|gmerged\.json", f):
            os.remove(os.path.join(pd, f))             # a stale part of an earlier graphics split is never merged (nor its first
    #                                                    pass kept by studio.mapping merge, nor the mark of what was merged)
    q = gquota(st)                                     # the style's signature devices + the reference's pace (THE GRAPHICS QUOTA)
    beats, length, paras = script_info(slug)
    bt = _beat_times(wd, sents, beats, length, paras) if beats else []
    rows = []
    for i, s in enumerate(shots):                      # the words in the window the merge checks a shot's numbers in
        end = float(shots[i + 1]["start"]) if i + 1 < len(shots) else T + 1
        rows.append({"id": s["id"], "t0": float(s["start"]), "t1": min(end, T), "end": end,
                     "said": _said(words, float(s["start"]), end), "shot": s})
    rules, meta_parts = _rules(j), []
    scn, lang = PG.scenes_on(st), None                 # (RI phase 3 SC2b: the agents write scenes too, checked as Gemini's - off: every
    if scn:                                            #  brief and gmeta.json byte for byte as before)
        from studio import vlang as _vl
        lang = _vl.video_lang(wd)
    nw = max(len(words), 1)
    for k in range(1, len(bounds)):
        a, b = bounds[k - 1], bounds[k]
        t0, t1 = (0.0 if k == 1 else rows[a]["t0"]), (rows[b]["t0"] if b < len(rows) else T)
        part = {"k": k, "t0": round(t0, 3), "t1": round(t1, 3), "ids": [r["id"] for r in rows[a:b]], "shots": b - a}
        mine = [x for x in bt if t0 - 0.01 <= x["t"] < t1 - 0.01]
        wa = next((i for i, w in enumerate(words) if w["s"] >= t0 - 0.01), nw)   # its share of the voice-over's words, as
        wb = next((i for i, w in enumerate(words) if w["s"] >= t1 - 0.01), nw) if b < len(rows) else nw   # split() cuts the script
        pp = _paras_for(paras, wa / nw, wb / nw)
        own = bool(pp) and _is_script([r["said"] for r in rows[a:b]], pp)
        pq = part_quota(q, (t1 - t0) / 60, b - a)
        if pq:
            part["quota"] = {"min": pq["min"], "cap": pq["cap"]}
        txt = _gprompt(slug, part, len(bounds) - 1, rows[a:b], st, subject, rules, mine, rows[max(0, a - 2):a], rows[b:b + 2], pp, own,
                       quota=(q, pq), scenes=scn, lang=lang)
        open(os.path.join(pd, f"g{k}.prompt.md"), "w", encoding="utf-8").write(txt)
        meta_parts.append(part)
    _write(os.path.join(pd, "gmeta.json"), {
        "slug": slug, "style": plan.get("style"), "channel": channel, "subject": subject, "sentences": len(sents),
        "starts_sig": _sig([s["s"] for s in sents]), "duration": T, "made": time.time(),
        "shots": {str(r["id"]): [r["t0"], r["end"]] for r in rows}, "parts": meta_parts,   # each shot's window: a review fill
        "kinds": {str(r["id"]): r["shot"].get("kind") for r in rows},   # that split a shot keeps its id + start - only its end
        "quota": q, **({"scenes": True} if scn else {})})                                   # shows it; its kind: a shot review cards made a card since keeps it
    log(f"[graphics] {len(rows)} shots -> {len(meta_parts)} parts: "
        + ", ".join(f"g{p['k']} {p['t0']:.0f}-{p['t1']:.0f} s ({p['shots']} shots)" for p in meta_parts))
    if q:
        log(f"[graphics] quota: the style's signature devices ({len(q['sig'])}: {', '.join(q['sig'][:6])}{' ...' if len(q['sig']) > 6 else ''})"
            + (f" at the reference's pace - {sum(q['count'].values())} in {q['minutes']:.1f} min, "
               f"{sum(q['count'].values()) / q['minutes']:.1f} a minute" if q.get("rate") else
               f" - about {GFX_CAT_RATE:g} a minute of a part, within the style's own pace")
            + ": " + ", ".join(f"g{p['k']} >= {p['quota']['min']}" for p in meta_parts if p.get("quota"))
            + f"; plain captions at most {GFX_CAP_SHARE:.0%} of a part's graphics"
            + (f"; its base footage template ({', '.join(q['base'])}) never counted, never stripped" if q.get("base") else ""))
    if not quiet:
        print(f"  Claude Code: ONE message with {len(meta_parts)} Agent calls, subagent_type \"{GFX_AGENT}\" (Sonnet without CLAUDE.md; "
              f"a session that does not list it yet: model \"sonnet\"), NOT in the background (run_in_background: false - they all "
              f"come back in ONE turn while the fetch downloads in its own process), each "
              f"prompt = \"read projects/{slug}/plan_parts/g<k>.prompt.md and follow it\" (each writes only plan_parts/g<k>.json). "
              f"OpenCode / Codex: the same with their sub-agent / task tool. No agent tool: skip the pass (the plan keeps its "
              f"graphics). When ALL are done: python -m studio.plan_agents graphics-merge {slug} - "
              f"before render_parts (it slices plan.json once) and so before the sound brief (its designers hear the graphics)")
    return [(p["k"], p["shots"]) for p in meta_parts]


def _grows(txt):
    """a graphics part's file -> its rows (ValueError / KeyError when it is not {"shots": [{...}, ...]})"""
    rows = PG._parse(txt)
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("not a list of shots")       # one row without a usable id drops itself, never its part
    return rows


_PH = re.compile(r"<[A-Za-z0-9][^<>]{0,60}>")   # an example's "<6 words or fewer>" copied into a text (never "< 5 knots")


def _ph(v):
    """the first "<placeholder>" text inside an agent's graphic (lists / dicts walked), else None"""
    return next((x for x in PG._vals(v) if isinstance(x, str) and _PH.search(x)), None)


def _word_at(words, term, after, before):
    """hf_build's word finder (Words.find): the start of the first word from `after` on (before `before`) that starts with term"""
    term = str(term).lower().strip(".,!?'\"")
    for x in words or ():
        if x["s"] >= before:
            break
        if x["s"] >= after - 0.01 and str(x["w"]).lower().strip(".,!?'\"").startswith(term):
            return x["s"]
    return None


_LEAD = {"stat": 0.6, "bigstat": 1.0, "highlight": 1.0, "typewriter": 0.5, "spaced": 0.3, "subject": 0.25, "say": 0.3}
#                                     how long before its moment an overlay starts to appear (hf_build's leads: a stat's plate 0.6 s,
#                                     Discovery's subject tag 0.25 / karaoke say 0.3 ..., else 0.15)


def _gfx_ovs(got, t, length, say, words=()):
    """an agent's overlays the merge keeps on top of check_overlays, each placed the way hf_build places it - its at_word's time
    inside the shot (none there: t + at + 0.12), t0 = 0.12 s before that but never before 0.2 s in, d = its dur up to 0.05 s
    before the shot ends: no "<placeholder>" text; never one hf_build skips (d < GFX_MIN_D: it was kept and counted but never
    drawn); and two never on screen together - the later one appears (_LEAD before its t0) only after the earlier one starts
    fading (its t0 + d + 0.05): the earlier one is shortened to make room when GFX_MIN_D s of it stay, else the later one goes
    (the agent's `at` is a guess - it never sees word times: by `at` a correct one was dropped and a real overlap passed)"""
    end, keep = t + length, []
    for o in got:
        if isinstance(o.get("at_word"), str) and _PH.search(o["at_word"]):
            say(f"shot at {t:.1f} s: {o['type']} overlay's at_word {o.pop('at_word')[:30]!r} left out (a placeholder: its at stays)")
        x = _ph({k: v for k, v in o.items() if k not in ("type", "at_word")})
        if x:
            say(f"shot at {t:.1f} s: {o['type']} overlay dropped (its text holds the placeholder {x[:30]!r})"); continue
        tw = _word_at(words, o["at_word"], t, end) if o.get("at_word") else None
        t0 = max((tw if tw is not None else t + o["at"] + 0.12) - 0.12, t + 0.2)
        d = o["dur"] if o.get("span") else min(o["dur"], end - t0 - 0.05)
        if d < GFX_MIN_D:
            say(f"shot at {t:.1f} s: {o['type']} overlay dropped (it would start {t0 - t:.1f} s into the {length:.1f} s shot"
                + (f", on its word {o['at_word']!r}" if tw is not None else "") + f" - the renderer draws none with less than "
                f"{GFX_MIN_D:g} s left)"); continue
        keep.append([o, t0, d])
    out = []
    for p in sorted(keep, key=lambda p: p[1]):         # (sorted() is stable: of two at the same moment the first one written stays)
        o, t0, d = p
        if out:
            lo, lt0, ld = out[-1]
            show = t0 - _LEAD.get(o["type"], 0.15)
            if show < lt0 + ld + 0.05 - 1e-6:
                nd = math.floor((show - lt0 - 0.05) * 100 + 1e-6) / 100
                if nd < GFX_MIN_D:
                    say(f"shot at {t:.1f} s: {o['type']} overlay at {o['at']:g} s dropped (it overlaps the {lo['type']} at "
                        f"{lo['at']:g} s on screen)"); continue
                say(f"shot at {t:.1f} s: {lo['type']} overlay at {lo['at']:g} s shortened to {nd:g} s (the {o['type']} after it "
                    f"appears {show - t:.1f} s in)")
                lo["dur"] = nd; out[-1][2] = nd
        out.append(p)
    return [o for o in got if any(o is p[0] for p in out)]   # the agent's order


def _SCN():
    """studio.scenes, loaded only on the scenes-on paths (RI phase 3 SC2b)"""
    from studio import scenes as SCN
    return SCN


def _gfx_row(s, row, st, utpl, channel, words, end, say, stop=None, project=None, never=(), scenes=False):
    """one agent row onto its plan shot, in place -> [templates set, removed, dropped, overlays dropped]. Every graphic through
    the plan's own checks (strict: a count's number said too, a text where hf_build draws one) and the agent's own: a template's
    shown numbers said in that shot (PG.unsaid_numbers), no "<placeholder>" text, overlays placed the way hf_build places them -
    drawn, never two on screen together (_gfx_ovs); one that fails goes and the shot keeps what it had. Its start, kind, queries
    and must_show never change (its footage is fetched for them). end = the window its numbers are said in, stop = where the
    shot ends on screen (hf_build: the video's last shot at its length + 0.4 s; default end); project = {"root", "src", "sid"}
    for check_template (a member template's "media:<shot id>": this shot's own copy of footage on disk, 2026-11-15); never = the
    templates the member's taste never wants (2026-11-23, studio.taste): a new row with one is dropped, said; scenes = Reaper
    scenes on (gmeta: an agent's reaper_scene through scenes.check + scenes.said on THIS shot - never the style's catalog)"""
    t, c = float(s["start"]), [0, 0, 0, 0]
    note = lambda kind, msg: say(msg)
    spoken = lambda: PG.spoken_numbers(words, t, end, spelled=True)
    if "template" in row:
        new = row["template"]
        if new is None:
            if s.get("template"):
                s.pop("template"); c[1] = 1
        elif isinstance(new, dict) and new and scenes and new.get("type") == _SCN().TYPE:   # (RI phase 3 SC2b: a scene through its
            r_ = _SCN().check(json.loads(json.dumps(new)))                                   #  own check + what THIS shot says;
            why_ = "; ".join(r_["why"][:2]) if not r_["ok"] else _SCN().said(r_["scene"], words, t, end)   # its form: _gapply)
            if not why_ and _SCN().TYPE in never:
                why_ = f"the member's taste: never {_SCN().TYPE}"
            cur = {k: v for k, v in (s.get("template") or {}).items() if k != "form"} if isinstance(s.get("template"), dict) else None
            if why_:
                say(f"shot at {t:.1f} s: its scene left out - {why_}"); c[2] = 1
            elif r_["scene"] != cur:                     # (the same scene written back: nothing set - its form is the merge's)
                s["template"] = r_["scene"]; c[0] = 1
        elif isinstance(new, dict) and new:
            tp, need = PG.check_template(json.loads(json.dumps(new)), st, t, note, channel, utpl,
                                         project=project)   # (a member's "media:<id>": this shot's copy of footage on disk, 2026-11-15)
            if tp is not None and need and need != s.get("kind"):
                say(f"shot at {t:.1f} s: {tp['type']} needs an {need} shot, this one is {s.get('kind')} (kinds never change now) - "
                    f"left out"); tp = None
            x = _ph({k: v for k, v in tp.items() if k != "type"}) if tp is not None else None
            if x:
                say(f"shot at {t:.1f} s: {tp['type']} left out (it holds the placeholder {x[:30]!r})"); tp = None
            bad = PG.unsaid_numbers(tp, spoken) if tp is not None else []
            if bad:
                say(f"shot at {t:.1f} s: {tp['type']} left out ({'; '.join(bad)})"); tp = None
            if tp is not None and tp.get("type") in never:
                say(f"shot at {t:.1f} s: {tp['type']} dropped - the member's taste: never {tp['type']}"); tp = None
            if tp is None:
                c[2] = 1
            elif tp != s.get("template"):
                s["template"] = tp; c[0] = 1
        else:
            say(f"shot at {t:.1f} s: its template {str(new)[:30]!r} is not a template object - left as it was"); c[2] = 1
    if "overlays" in row:
        new = row["overlays"]
        if not isinstance(new, list):
            say(f"shot at {t:.1f} s: its overlays are not a list - left as they were"); c[3] = 1
        else:
            got = PG.check_overlays(json.loads(json.dumps(new)), t, spoken, note,
                                    log=lambda m: say(f"shot at {t:.1f} s: " + m.replace("[plan] ", "", 1)), strict=True)
            got = _gfx_ovs(got, t, (end if stop is None else stop) - t, say, words)
            c[3] = sum(1 for x in new if x) - len(got)
            if new and not got and s.get("overlays"):
                say(f"shot at {t:.1f} s: none of its {len(new)} new overlays passed - its {len(s['overlays'])} current ones stay")
            else:
                s["overlays"] = got
    return c


def _tsig(order):
    """what the style's cuts (PG.transitions) are made from: each shot's start, template or not, a countdown point or not"""
    return [(_start(s), bool(s.get("template")), any(isinstance(o, dict) and o.get("type") == "point" for o in s.get("overlays") or []))
            for s in order]


def _gcuts(order, st, before, lines):
    """the style's whip / smash cuts redone on the final shots - only when the merge changed what they are made from (a template
    set / removed / dropped, a point overlay; before = (_tsig, the cuts the style's rule gives on the plan as read)); a cut the
    rule did not give on the plan as read is a hand edit (Consumer's topic smashes) and stays"""
    sp = (st or {}).get("plan", {})
    if not (sp.get("whip_every") or sp.get("smash_every")) or _tsig(order) == before[0]:
        return
    was = [s.get("transition") for s in order]
    hand = {}
    for i, s in enumerate(order):
        if s.get("transition") in ("whip", "smash"):
            if before[1].get(id(s)) == s["transition"]:
                s.pop("transition")                    # the rule's own: given again below where it still applies
            else:
                hand[i] = s["transition"]
    PG.transitions(order, st)
    for i, v in hand.items():
        order[i]["transition"] = v
    n = sum(1 for s, w in zip(order, was) if s.get("transition") != w)
    lines.append(f"[graphics] the style's cuts redone on the final shots (a template / point changed): {n} changed"
                 + (f", {len(hand)} hand-set kept" if hand else ""))


def _rule_cuts(order, st):
    """the cuts the style's rule gives on these shots as they are (a copy: whip / smash stripped first) -> {id(shot): cut}"""
    cp = json.loads(json.dumps(order))
    for s in cp:
        if s.get("transition") in ("whip", "smash"):
            s.pop("transition")
    PG.transitions(cp, st)
    return {id(s): c.get("transition") for s, c in zip(order, cp) if c.get("transition") in ("whip", "smash")}


CARD_LATE = 1.5    # a card shot whose template's word comes more than this long after its cut...
CARD_LEAD = 0.4    # ...starts this long before that word, the shot before running on (_card_words, 2026-11-15)
CARD_MOVE = 0.5    # (a smaller move is not worth changing the plan)
CLIP_PAD = 0.4     # what hf_build plays of a clip besides its shot (+ its incoming dissolve): from 0.3 s in, 0.1 s spare
OV_PAD = 0.12      # hf_build starts an overlay this long before its word, never sooner than 0.2 s into its shot (_gfx_ovs)


def _card_ovs(s, words, base, end):
    """[(the latest start of card shot s that keeps this overlay where hf_build puts it from the card's own cut, why)]: one on its
    word (said in the shot) - it starts OV_PAD s before that word, its lead before that, never sooner than 0.2 s into the shot: the
    card starts no later; one on "at" alone - it stays that long into the card, still drawn (GFX_MIN_D s of the card left).
    2026-11-15 review: a lower third on 'Elon', said 0.5 s after the old cut, fell back to the new start + its "at" (late by the whole
    move), or was never drawn"""
    out = []
    for o in s.get("overlays") or []:
        if not isinstance(o, dict):
            continue
        aw = o.get("at_word")
        tw = _word_at(words, aw, base, end) if isinstance(aw, str) and aw.strip() else None
        if tw is not None:
            out.append((tw - OV_PAD - max(0.2, _LEAD.get(o.get("type"), 0.15)),
                        f"its {o.get('type')} overlay comes on {aw!r} at {tw:.2f} s"))
            continue
        try:
            at = float(o.get("at", 0.8))
        except (TypeError, ValueError):
            continue
        out.append((end - 0.05 - GFX_MIN_D - max(at, 0.2), f"its {o.get('type')} overlay {at:g} s into it must stay on screen"))
    return out


def _card_nums(s, words, base, end):
    """keeps(t): every number card shot s shows that the narrator says in its shot from its own cut (its template's - unsaid_numbers
    - and its overlays' - check_overlays, strict: the graphics merge's own checks) is still said from t on. 2026-11-15 review: on a
    later merge of the same rows, a stat overlay (or the template) whose number was said before the new start was dropped"""
    tp = s.get("template") if isinstance(s.get("template"), dict) else None
    ovs = [o for o in s.get("overlays") or [] if isinstance(o, dict)]
    quiet = lambda *a, **k: None                       # noqa: E731

    def state(t):
        sp = lambda: PG.spoken_numbers(words, t, end, spelled=True)   # noqa: E731
        return (bool(tp) and bool(PG.unsaid_numbers(tp, sp)),
                len(PG.check_overlays(json.loads(json.dumps(ovs)), t, sp, quiet, log=quiet, strict=True)) if ovs else 0)
    b0, n0 = state(base)

    def keeps(t):
        b, n = state(t)
        return (b0 or not b) and n >= n0
    return keeps


def _card_words(order, words, reg, pdir, st, T, plan, say, pending=False):
    """card shots (no footage of their own: tplsync keeps their template on the cut - never a bare card stage) whose template's word
    (its at_word, else what it shows: tplsync.word_at) comes more than CARD_LATE s after the cut start CARD_LEAD s before that word,
    in place: the shot before runs on over its own footage, only as far as that footage really reaches (a still: any length; a
    clip: its file on disk as hf_build plays it, never slowed), and the card stays at least the style's shortest shot (tplsync's
    MIN_HOLD at least); never a gap (a shot ends where the next one starts). The cut it had stays in "start_was": a later merge
    reads the split's windows by it and puts the card back when its template changes or goes. A shot still being fetched (no
    sources.json row) is left as it is - studio/slice.py times them again from the final footage (card_times). 2026-11-15, bug
    mwdmfoyt: a member's statement cards on shots that found nothing came on screen 3.0 / 2.4 s before their word - their Claude
    gave that time to the shot before by hand. 2026-11-15 review: never when the card and the shot before show two entries of a
    list ("entry") or the card opens a chapter (the Ferrari of entry 7 ran over "Number six."); never past the next sentence or list
    entry after its cut; the shot before never longer than the style's longest shot (shot_len: a 3-4 s Top List shot became 10 s);
    never past one of its overlays' moments (_card_ovs) or a number it shows (_card_nums); a "start_was" not between the shot
    before's start and its own (a split since, a re-timed voice-over) is no cut of its own: dropped. pending=True (graphics-merge,
    2026-11-15 review: it said nothing about them): one line on the template shots still being fetched - how many, and which of them
    come on their word more than CARD_LATE s after their cut (the render's slice times those again if they end as cards)"""
    from studio import stylekeys as SK, tplsync as TS
    reg = reg if isinstance(reg, dict) else {}
    fetching, late = [], []                            # (pending: the template shots with no sources.json row yet)
    lo, hi = max(PG.shot_len(st)[0], TS.MIN_HOLD), PG.shot_len(st)[1]
    bounds = sorted({float(x["s"]) for x in PG.sentences(words or [])}
                    | {float(e["t"]) for e in plan.get("list") or [] if isinstance(e, dict) and isinstance(e.get("t"), (int, float))})
    try:
        cutg = SK.cut_grammar(plan, order, log=lambda *a, **k: None)   # (the style's dissolves: a longer lead takes more of a clip)
    except Exception:                                  # noqa: BLE001 - (its own cuts: the renderer's 0.42 s)
        cutg = None
    lead = lambda j, x: (0.0 if not j else SK.lead(plan, cutg, x, j) if cutg and cutg.get(x.get("id")) and not x.get("transition")
                         else SK.T)                    # (hf_build's clip start = its cut - this)
    for i in range(1, len(order)):
        s, p = order[i], order[i - 1]
        base, now = _was(s), _start(s)
        if not _start(p) < base <= now + 0.005:        # (a stale "start_was": the card's start as it is now is its cut)
            base = now
        end = _start(order[i + 1]) if i + 1 < len(order) else T + 0.4
        row = reg.get(str(s.get("id")))
        card = s.get("kind") == "card" or (isinstance(row, dict) and not TS.has_footage(s, row))
        w = (TS.word_at({**s, "start": base, "end": end}, words, lands=plan.get("lands"))
             if (card or (pending and row is None)) and isinstance(s.get("template"), dict) else None)
        if pending and row is None and not card and isinstance(s.get("template"), dict):
            fetching.append(s.get("id"))               # (not a card yet: nothing found later makes it one - the slice's turn)
            if w and w[0] - base > CARD_LATE:
                late.append(s.get("id"))
            w = None
        new, why, lim = base, None, ""
        if w and w[0] - base > CARD_LATE:
            prow = reg.get(str(p.get("id")))
            if "chapter" in str(s["template"].get("type") or "").lower():
                why = "it opens a chapter: the chapter before never runs into it"
            elif (s.get("entry") or p.get("entry")) and s.get("entry") != p.get("entry"):
                why = f"shot {p.get('id')} before it shows another entry of the list"
            elif not (isinstance(prow, dict) and TS.has_footage(p, prow)):
                why = f"shot {p.get('id')} before it has no footage of its own{'' if isinstance(prow, dict) else ' (yet)'} to run on"
            else:
                caps = [(w[0] - CARD_LEAD, "", None),  # (value, how the move is limited, why it stays when this one holds it)
                        (end - lo, " - as close as the card's shortest length allows",
                         f"the card would be shorter than the style's shortest shot ({lo:g} s)"),
                        (_start(p) + hi, f" - as long as the style's longest shot ({hi:g} s) allows",
                         f"shot {p.get('id')} before it would run longer than the style's longest shot ({hi:g} s)")]
                if prow.get("kind") == "video":        # (a still: any length)
                    ln = _vdur(os.path.join(pdir, prow["file"])) if pdir else 0.0
                    reach = _start(p) + ln - lead(i - 1, p) - CLIP_PAD if ln > 0 else base
                    caps.append((reach, " - as far as that footage reaches",
                                 f"the clip of shot {p.get('id')} before it ends at {reach:.2f} s" if ln > 0 else
                                 f"the clip of shot {p.get('id')} before it cannot be measured"))
                w0 = next((float(x["s"]) for x in words if float(x["s"]) >= base - 0.05), base)   # (its cut's own sentence
                nb = next((b for b in bounds if w0 + 0.05 < b < w[0]), None)   # starts on its first word: the next one after it)
                if nb is not None:
                    caps.append((nb, f" - never past the next sentence ({nb:.2f} s)", f"the next sentence starts {nb - base:.2f} s "
                                                                                      f"after its cut"))
                caps += [(c, f" - {r}", r) for c, r in _card_ovs(s, words, base, end)]
                target, lim, stay = min(caps, key=lambda c: c[0])
                if target - base >= CARD_MOVE:
                    keeps = _card_nums(s, words, base, end)
                    if not keeps(target):              # a number it shows said before that: it starts on that word at the latest
                        target = next((x for x in sorted({float(x_["s"]) for x_ in words if base + 0.005 < float(x_["s"]) < target},
                                                         reverse=True) if keeps(x)), base)
                        lim = " - every number it shows still said while it is on screen"
                        stay = "a number it shows is said right after its cut"
                if target - base >= CARD_MOVE:
                    new = round(target, 3)
                else:
                    why = stay
        if why:
            say(f"shot {s.get('id')} (a card): its word {w[1]!r} comes {w[0] - base:.2f} s after its cut - it stays on its cut ({why}): "
                f"its text shows from the card's first frame")
        if abs(new - now) > 0.005:
            s["start"] = new
            if abs(new - base) > 0.005:
                say(f"shot {s.get('id')} (a card): starts at {new:.2f} s, not {base:.2f} s - its word {w[1]!r} comes {w[0] - base:.2f} s "
                    f"after its cut; shot {p.get('id')} before it runs on over its own footage{lim}")
            else:
                say(f"shot {s.get('id')} (a card): back on its own cut at {base:.2f} s (no late word to wait for now)")
        if abs(new - base) > 0.005:
            s["start_was"] = base
        else:
            s.pop("start_was", None)
    if fetching:
        ids = lambda xs: ", ".join(map(str, xs[:12])) + (" ..." if len(xs) > 12 else "")   # noqa: E731
        say(f"{len(fetching)} shot{'s' if len(fetching) != 1 else ''} with a template still being fetched (no sources.json row yet: "
            f"{ids(fetching)})" + (f" - {len(late)} of them come on their word more than {CARD_LATE:g} s after their cut ({ids(late)})"
                                   if late else "")
            + ": the render's slice times them again from the final footage (one whose search finds nothing is a card then, and a "
              "card whose word comes late starts just before it)")


def card_times(slug, log=print, tag="[slice]"):
    """the card shots timed again from the FINAL footage (_card_words) -> how many start off their own cut. studio/slice.py runs it
    right before a fresh split (render_parts, Fast export, the page's build), and studio/sounddesign.py before a brief made before
    the render (tag "[sound]", 2026-11-15 review: its moments are the render's): graphics-merge runs while the footage downloads, so a
    shot the fetch had not reached yet was no card then, and one whose search later ended in "nothing found" kept its text on the
    cut, seconds before its word (2026-11-15 review). One atomic write of plan.json, compared right before the rename (another
    step's write is never undone); another step holding the video (joblock - a footage fetch may go on: it never writes plan.json),
    or no words.json: nothing changes"""
    from studio import joblock, styles as _styles
    pp, pd = os.path.join("projects", slug, "plan.json"), os.path.join("projects", slug)
    wd = _read(os.path.join(pd, "words.json"))
    if not (isinstance(wd, dict) and wd.get("words") and os.path.exists(pp)):
        return 0
    try:
        joblock.guard_plan(slug, "time the card shots again", allow=GFX_ALLOW)
    except SystemExit:
        log(f"{tag} another step holds this video (python -m studio.joblock status {slug}): its card shots keep their starts")
        return 0
    T = float(wd.get("duration") or wd["words"][-1]["e"])
    for _ in range(3):                                 # the LATEST plan: re-read right before the write
        raw = open(pp, "rb").read()
        try:
            plan = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):       # another step caught in the middle of its write
            time.sleep(0.2); continue
        st = _styles.get(plan.get("style")) if plan.get("style") else None
        reg = _read(os.path.join(pd, "sources.json"), {}) or {}
        lines = []
        _card_words(sorted(plan["shots"], key=_start), wd["words"], reg, pd, st, T, plan, lines.append)
        if json.loads(raw.decode("utf-8")) == plan or _write_if(pp, plan, raw):
            for x in lines:
                log(f"{tag} {x}")
            return sum(1 for s in plan["shots"] if s.get("start_was") is not None)
    log(f"{tag} plan.json kept changing (another step writes it): its card shots keep their starts")
    return 0


def _takes_footage(name):
    """the template takes a picture of the shot's own footage (bg / src / img in its raw signature: hf_build fills it from the shot's
    file)"""
    import inspect
    from studio import motion as M
    try:
        return bool(set(inspect.signature(getattr(M, name)).parameters) & {"bg", "src", "img"})
    except (AttributeError, TypeError, ValueError):
        return False


def _two_kids(order, s, w1, ends, ends0, off):
    """the shots the footage's two-take made of s since the graphics split (studio/twotake.py: each starts where the one before it
    ends, "two_of" = s's id or one of theirs) when together they end where s ended then (w1) -> [those shots]; [] = none, or the
    window changed in another way too (its row is left out, as for a review fill's split)"""
    if s is None or w1 is None:
        return []
    k = next((i for i, x in enumerate(order) if x is s), None)
    ids, out = {s.get("id")}, []
    while k is not None and k + 1 < len(order) and order[k + 1].get("two_of") in ids:
        k += 1
        out.append(order[k])
        ids.add(order[k].get("id"))
    return out if out and not off(ends[id(out[-1])], ends0[id(out[-1])], w1) else []


def _two_rows(s, kids, row, w1, words, lands, lang, base):
    """an agent's row for a shot the footage's two-take split since the graphics split (s + kids: the window s .. w1 the agent saw)
    -> [(shot, its part of the row)]: the row's template on the part that says its word (twotake.tpl_part on the whole window -
    every part for the style's own footage shot), the other parts lose the template the row replaced (never the style's base footage
    template); its overlays on the part where the build lands them (twotake.ov_parts - their "at" from that part's start; one still
    on screen at its part's end runs on across the cut, "span"). Every part then gets the merge's own checks (_gfx_row)"""
    from studio import twotake as TT
    parts, cuts = [s] + list(kids), [_start(k) for k in kids]
    out = [{} for _ in parts]
    own = lambda x: isinstance(x.get("template"), dict) and x["template"].get("type") in base   # (the style's own footage shot)
    if "template" in row:
        tp = row["template"]
        if isinstance(tp, dict) and tp:
            k = TT.tpl_part(tp, dict(s, start=_start(s)), w1, cuts, words, lands, lang, base)
            for i, x in enumerate(parts):
                if k in (-1, i):
                    out[i]["template"] = json.loads(json.dumps(tp))
                elif not own(x):
                    out[i]["template"] = None          # (the template the row replaced, wherever the split put it)
        elif tp is None:                               # (null: no template on any part - never the style's own footage shot)
            for i, x in enumerate(parts):
                if not own(x):
                    out[i]["template"] = None
        else:
            out[0]["template"] = tp                    # (not a template object: _gfx_row says so, once)
    if "overlays" in row:
        if isinstance(row["overlays"], list):
            for i, ov in enumerate(TT.ov_parts(row["overlays"], _start(s), w1, cuts, words)):
                out[i]["overlays"] = ov
        else:
            out[0]["overlays"] = row["overlays"]       # (not a list: _gfx_row says so)
    return [(x, dict(out[i], id=x.get("id"))) for i, x in enumerate(parts) if out[i]]


def _gapply(plan, gm, got, st, utpl, words, T, reg=None, pdir=None):
    """every finished part's rows onto plan (in place), then a teaser of the item cards' photos without item cards out, the
    chapter numbers, a card shot whose template's word comes late started just before it (_card_words) and the style's cuts on
    the final shots -> the lines to print. A row whose shot is gone, moved or has another
    end since the split (a review fill split it, a re-plan), or became a card since (studio.review cards made it a style device /
    a text card: gmeta "kinds"), is left out and said; so is a row that raises (its shot keeps what it has: one bad row never
    stops the merge). A shot the footage's two-take split since (studio/twotake.py: "two_of" shots that end where it ended) is
    not "changed": its row goes onto every part (_two_rows - a template on the part that says its word, the overlays where the
    build lands them). reg = sources.json: a template drawn on the shot's own footage is never put on a card shot whose only clip
    is the one the review rejected (hf_build filled its bg with it). pdir = the project folder: a member template's "media:<shot
    id>" is checked against the footage on disk there (plan_gemini._utpl_pics - this shot's own copy, 2026-11-15); without it, left out.
    The GTA UI end screen (2026-11-26; PG.end_screen puts it on the video's last 6-20 s when the plan is made): a row for the shot
    holding it is left out while it stays there (nothing else on that shot), an agent's end screen on any shot but the last loses
    that template (said), and the final pass keeps it only on the video's last shot of 6 s or more - on its cut, no at_word, no
    overlays (PG.end_screen_kept, said); this merge never cuts a shot (it runs while the footage is fetched)"""
    lines, shots = [], plan["shots"]
    proj = lambda sid: {"root": pdir, "src": reg if isinstance(reg, dict) else {}, "sid": sid} if pdir else None
    order = sorted(shots, key=_start)
    sp_ = (st or {}).get("plan", {})
    before = (_tsig(order), _rule_cuts(order, st) if (sp_.get("whip_every") or sp_.get("smash_every")) else {})
    ends = {id(s): (float(order[i + 1]["start"]) if i + 1 < len(order) else T + 1) for i, s in enumerate(order)}
    ends0 = {id(s): (_was(order[i + 1]) if i + 1 < len(order) else T + 1) for i, s in enumerate(order)}
    off = lambda now, was_, w_: min(abs(now - float(w_)), abs(was_ - float(w_))) > 0.01   # (a split made before or after a card
    #                                                   was started on its word matches either way - _card_words)
    by, was, kinds = {}, gm.get("shots") or {}, gm.get("kinds") or {}
    for s in shots:
        by.setdefault(s.get("id"), s)
    base = set(((gm.get("quota") or {}).get("base")) or ()) | set(base_templates(st))   # the style's base footage templates:
    nev = _never(gm.get("slug"), base, utpl)           # (2026-11-23) the member's never-templates: an agent's NEW row with one is
    #                                                    dropped (_gfx_row); a hand edit's current template stays (the re-check
    #                                                    below); never the style's base footage template (base: it stays)
    prior = {}                                         # never stripped by a row, put back where one was stripped (2026-11-15)
    for s in shots if base else ():
        prior.setdefault(s.get("id"), json.loads(json.dumps(s)))   # (the plan as read, before this merge's rows)
    lang_ = []                                         # (the video's language: read once, for a two-take split's rows only)
    for p in gm["parts"]:
        if p["k"] not in got:
            continue
        say = lambda m, k=p["k"]: lines.append(f"[graphics] g{k}: {m}")
        mine, tot, gone, rows, raised = set(p["ids"]), [0, 0, 0, 0], 0, 0, 0
        two_ids = set()                                # (the parts a two-take split one of its shots into: counted with it)
        for row in got[p["k"]]:
            sid = row.get("id")
            sid = int(sid) if isinstance(sid, str) and re.fullmatch(r"\d+", sid.strip(), re.ASCII) else sid   # ("²".isdigit() is
            #                                                                   True: int() raised and stopped the whole merge)
            if not isinstance(sid, int) or isinstance(sid, bool):
                say(f"a row without a usable id left out ({str(row.get('id'))[:20]!r})"); continue
            if sid not in mine:
                say(f"shot {sid} is not one of this part's shots - left out"); continue
            s, w = by.get(sid), was.get(str(sid))
            w0, w1 = (w[0], w[1]) if isinstance(w, list) and len(w) == 2 else (w, None)   # (an older gmeta: the start only)
            why = ("it is gone" if s is None or w0 is None else "its start moved" if off(_start(s), _was(s), w0) else
                   f"it ends at {ends[id(s)]:.1f} s now, not {float(w1):.1f} s (a review fill split it, or a shot after it came / went)"
                   if w1 is not None and off(ends[id(s)], ends0[id(s)], w1) else None)
            kids = _two_kids(order, s, w1, ends, ends0, off) if why and why.startswith("it ends at") else []
            if kids:                                   # (2026-12-01: the fetch's two-take split it - its row goes onto every part)
                why = None
            if why is None and s.get("kind") == "card" and kinds.get(str(sid)) not in (None, "card"):
                why = (f"it is a card now (a {kinds[str(sid)]} shot at the split - studio.review cards made it a style device / a "
                       f"text card)")
            if why:
                gone += 1
                say(f"shot {sid}: its row left out - {why}; it keeps the graphics it has"); continue
            # (2026-11-26) the GTA UI end screen's shot keeps nothing else (no caption or overlay under YouTube's slots) while
            # it stays there (PG.end_screen_kept below: a too-short last shot loses it - its row counts then); an agent's end
            # screen on any shot but the video's last loses that template (switched off: check_template's line, as before)
            es_cur, es_row = s.get("template"), row.get("template")
            if (isinstance(es_cur, dict) and es_cur.get("type") == PG.END_SCREEN
                    and PG.end_screen_why(order, s, T + 0.4, st, nev) is None):
                say(f"shot {sid}: its row left out - the end screen's shot keeps it: nothing else on that shot"); continue
            if (isinstance(es_row, dict) and es_row.get("type") == PG.END_SCREEN and s is not order[-1]
                    and not PG.switched_off(PG.END_SCREEN)):
                say(f"shot {sid}: its template {PG.END_SCREEN} left out - the end screen goes on the video's last shot only "
                    f"(shot {order[-1].get('id')}); the graphics merge never cuts a shot")
                row = {k: v for k, v in row.items() if k != "template"}
                if "overlays" not in row:
                    continue
            tpn = row.get("template")
            if (s.get("kind") == "card" and isinstance(tpn, dict) and isinstance(tpn.get("type"), str) and reg is not None
                    and (reg.get(str(sid)) or {}).get("file") and _takes_footage(tpn["type"])):
                say(f"shot {sid}: its template {tpn['type']} left out - it draws on the shot's own footage, and this card shot's "
                    f"only clip is the one the review rejected (it keeps what it has)")
                row = {k: v for k, v in row.items() if k != "template"}
                if "overlays" not in row:
                    continue
            if row.get("template", 0) is None and isinstance(s.get("template"), dict) and s["template"].get("type") in base:
                say(f"shot {sid}: its base footage template {s['template']['type']} kept - the style's own footage shot is never "
                    f"removed by the graphics pass (its \"template\": null left out)")
                row = {k: v for k, v in row.items() if k != "template"}
                if "overlays" not in row:
                    continue
            rows += 1
            if kids:
                if not lang_:                          # (the video's language, read once: a template's word - tplsync)
                    from studio import vlang as _VL
                    lang_.append(_VL.video_lang(pdir) if pdir else None)
                todo = _two_rows(s, kids, row, float(w1), words, plan.get("lands"), lang_[0], base)
                two_ids.update(k.get("id") for k in kids)
                say(f"shot {sid}: its row goes onto shot {sid} and " + " + ".join(f"shot {k.get('id')}" for k in kids)
                    + " - the footage's two-take split it at " + ", ".join(f"{_start(k):.1f} s" for k in kids)
                    + " (a template on the shot that says its word, the overlays where they land)")
            else:
                todo = [(s, row)]
            for s_, row_ in todo:
                s2 = json.loads(json.dumps(s_))        # on a copy: a row that raises (a member template's "specs": 5 stopped the
                try:                                   # whole merge) is printed and left out - its shot keeps what it has
                    c = _gfx_row(s2, row_, st, utpl, gm.get("channel"), words, ends[id(s_)], say,
                                 stop=min(ends[id(s_)], T + 0.4), project=proj(s_.get("id")), never=nev,
                                 scenes=bool(gm.get("scenes")) and PG.scenes_on(st))
                except Exception as e:                 # noqa: BLE001
                    raised += 1
                    say(f"shot {s_.get('id')}: its row raised {type(e).__name__} ({str(e)[:80]}) - left out; it keeps the graphics "
                        f"it has")
                    continue
                s_.clear(); s_.update(s2)              # (the same dict: order / by / ends keep pointing at it)
                tot = [a + b for a, b in zip(tot, c)]
        now = [s for s in order if s.get("id") in mine or s.get("id") in two_ids]
        lines.append(f"[graphics] g{p['k']}: {rows} shots - templates {tot[0]} set, {tot[1]} removed, {tot[2]} dropped; overlays "
                     f"{tot[3]} dropped; now {sum(1 for s in now if s.get('template'))} templates, "
                     f"{sum(len(s.get('overlays') or []) for s in now)} overlays"
                     + (f" ({gone} rows left out: their shot changed since the split)" if gone else "")
                     + (f" ({raised} rows left out: they raised)" if raised else ""))
    if base and plan.get("style") == gm.get("style"):   # (before the check below: a template put back is checked like the others;
        _base_back(order, gm, got, base, prior, pdir, lines, ends)   # never into a plan re-planned in another style, 2026-11-15)
    if st:                                             # every shot's CURRENT template too (Gemini's own, a hand edit): a shared /
        for s in order:                                # member style's one that would fail the render goes (Gemini's compare_panels
            tp = s.get("template")                     # "media:hood" failed every render - only the agents' rows were checked);
            typ = tp.get("type") if isinstance(tp, dict) else None   # its crash repairs (dur out, 320 -> "320") are kept; a
            if not isinstance(typ, str) or not (typ in utpl or (st.get("user") and PG._style_tpl(st, typ))   # built-in template /
                                                or PG.switched_off(typ)):   # device: finish() checked it - its keys stay as they are;
                continue                               # a device switched off since (the GTA UI end screen, 2026-11-23) goes: an old plan's too
            msgs = []
            new, _ = PG.check_template(json.loads(json.dumps(tp)), st, _start(s), lambda kind, m: msgs.append(m), None, utpl,
                                       hand_ok=True,          # (a hand edit's hand-plan template stays: finish() dropped Gemini's own)
                                       project=proj(s.get("id")))
            if new is None:
                s.pop("template")
            elif new != tp:
                s["template"] = new
            for m in msgs:
                lines.append(f"[graphics] shot {s.get('id')} (current template): {m}")
        # (2026-11-26) the GTA UI end screen only on the video's last shot of 6 s or more, on its cut, nothing else on it (after
        # the re-check above: switched off, it went there with one line each); never a new cut here (the footage is being fetched)
        PG.end_screen_kept(order, T + 0.4, st, lambda kind, msg: lines.append(f"[graphics] {msg}"), never=nev)
        PG.no_items_teaser(order, lambda kind, msg: lines.append(f"[graphics] {msg}"))   # (an agent removed the item cards, or
    PG.number_chapters(order, lambda kind, msg: lines.append(f"[graphics] {msg}"))       # added a teaser to a video without)
    _card_words(order, words, reg, pdir, st, T, plan, lambda m: lines.append(f"[graphics] {m}"), pending=True)   # (2026-11-15)
    if PG.scenes_on(st) and (gm.get("scenes") or any(isinstance(s.get("template"), dict) and s["template"].get("type") == "reaper_scene"
                                                     for s in shots)):   # (round 3: only while scenes are on - a stale flag never
        #                                                                   strips a shot's overlays for a locked scene)
        sd = _SCN().finish_pass(gm.get("slug") or "", sorted(shots, key=_start), words, T,   # (RI phase 3 SC2b: on the final
                                lambda kind, msg: lines.append(f"[graphics] {msg}"))         #  starts, BEFORE the style's cuts -
        if sd:                                                                               #  Gemini's order: every scene judged
            plan["scene_seed"] = sd                                                          #  again, its overlays off, its form
            plan.setdefault("plan_nonce", _SCN().nonce())   # (M1a: a plan the agents gave its first scene gets its own id)
        else:
            plan.pop("scene_seed", None)
    _gcuts(order, st, before, lines)                   # into / out of a template, on a countdown point: as finish() cuts them
    return lines


def graphics_merge(slug, partial=False, log=print):
    """the graphics agents' parts -> the LATEST plan.json: templates / overlays only, each through the plan's own checks; the
    chapter numbers and the style's cuts redone on the final shots; one atomic write (also while the footage downloads). None =
    nothing written: a part missing / bad (--partial merges the others), words.json changed, plan.json kept changing"""
    from studio import joblock, progress, styles as _styles
    pd, pp = _dir(slug), os.path.join("projects", slug, "plan.json")
    gm = _read(os.path.join(pd, "gmeta.json"))
    if not gm:
        log(f"[graphics] no graphics parts for {slug}: python -m studio.plan_agents graphics {slug} first"); return None
    got, missing = {}, []
    for p in gm["parts"]:
        f = os.path.join(pd, f"g{p['k']}.json")
        if not os.path.exists(f):
            missing.append(f"g{p['k']}"); continue
        try:
            got[p["k"]] = _grows(open(f, encoding="utf-8").read())
        except (ValueError, KeyError, TypeError, IndexError) as e:
            missing.append(f"g{p['k']} (bad json: {str(e)[:60]})")
    if missing and not (partial and got):
        log(f"[graphics] NOT DONE: {', '.join(missing)} - nothing merged: run that agent again, then graphics-merge"
            + (" (--partial merges the parts that are done)" if got and not partial else ""))
        return None
    if missing:
        log(f"[graphics] --partial: {', '.join(missing)} left out - those shots keep the graphics they have")
    wd = _read(os.path.join("projects", slug, "words.json"))
    if not wd or not os.path.exists(pp):
        log(f"[graphics] NOT DONE: {slug} has no {'words' if not wd else 'plan'}.json"); return None
    sents = PG.sentences(wd["words"])
    T = float(wd.get("duration") or wd["words"][-1]["e"])
    if (len(sents) != gm.get("sentences") or _sig([s["s"] for s in sents]) != gm.get("starts_sig")
            or abs(T - float(gm.get("duration") or 0)) > 0.05):
        log(f"[graphics] NOT DONE: words.json changed since the graphics split (the agents placed graphics on other words) - "
            f"python -m studio.plan_agents graphics {slug} again"); return None
    st = _styles.get(gm["style"]) if gm.get("style") else None
    try:
        from studio import user_styles as _us
        utpl = set(_us.template_names())
    except Exception:
        utpl = set()
    joblock.guard_plan(slug, "graphics merge", allow=GFX_ALLOW)
    bk = os.path.join(pd, "plan.before_graphics.json")
    made_bk = [False]                                  # this run wrote the backup (a write that then lost its compare: again)
    for _ in range(3):                                 # the LATEST plan: re-read right before the write
        raw = open(pp, "rb").read()
        try:
            plan = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):       # another step caught in the middle of its (non-atomic) write
            log("[graphics] plan.json is being written by another step - reading it again"); time.sleep(0.2); continue
        n0 = (sum(1 for s in plan["shots"] if s.get("template")), sum(len(s.get("overlays") or []) for s in plan["shots"]))
        reg = _read(os.path.join("projects", slug, "sources.json"), {}) or {}
        lines = _gapply(plan, gm, got, st, utpl, wd["words"], T, reg=reg if isinstance(reg, dict) else {},
                        pdir=os.path.join("projects", slug))
        if open(pp, "rb").read() != raw:
            log("[graphics] plan.json changed while the graphics were checked - checking again on the new one"); continue
        nt, no = sum(1 for s in plan["shots"] if s.get("template")), sum(len(s.get("overlays") or []) for s in plan["shots"])
        if json.loads(raw.decode("utf-8")) == plan:
            for x in lines:
                log(x)
            _drop_bk(bk, made_bk)
            log(f"[graphics] nothing to change: plan.json stays ({nt} templates, {no} overlays)")
            for x in _gquota_report(plan, gm, st):    # each part's device mix against its quota (WARN: none of the style's own)
                log(x)
            _gmark(pd, gm, got)
            break
        joblock.guard_plan(slug, "graphics merge", allow=GFX_ALLOW)   # one atomic write, never under another step's lock
        new_bk = made_bk[0] or not os.path.exists(bk) or os.path.getmtime(bk) < float(gm.get("made") or 0)

        def backup(raw=raw, new_bk=new_bk):            # once per split: the plan before its FIRST merge (a --partial merge, then
            if new_bk:                                 # the full one, kept Gemini's plan - not the half-merged one); written only
                tmp = f"{bk}.{os.getpid()}.tmp"        # by the write that happens, right after its compare (never one another
                with open(tmp, "wb") as fh:            # step's write overtook)
                    fh.write(raw)
                os.replace(tmp, bk)
                made_bk[0] = True
        if not _write_if(pp, plan, raw, backup):       # compared right before every rename: another step's write is never undone
            log("[graphics] plan.json changed just now - checking again on the new one"); continue
        for x in lines:
            log(x)
        nmov = sum(1 for s in plan["shots"] if s.get("start_was") is not None)   # (cards started on their word: _card_words)
        log(f"[graphics] plan.json: {nt} templates, {no} overlays on {len(plan['shots'])} shots (before: {n0[0]} / {n0[1]}; the plan "
            f"before this split's first merge: plan_parts/plan.before_graphics.json) - kinds, queries and footage unchanged; starts too"
            + (f", but {nmov} card shot{'s start' if nmov != 1 else ' starts'} on {'their' if nmov != 1 else 'its'} template's word "
               f"(the shot before runs on)" if nmov else ""))
        for x in _gquota_report(plan, gm, st):        # each part's device mix against its quota (WARN: none of the style's own)
            log(x)
        _gmark(pd, gm, got)
        break
    else:
        _drop_bk(bk, made_bk)
        log("[graphics] NOT DONE: plan.json keeps changing (another step writes it) - run graphics-merge again when it is done")
        return None
    progress.note(slug, "plan", f"{len(plan['shots'])} shots, graphics: {nt + no} devices")
    return plan


def _drop_bk(bk, made_bk):
    """this run wrote plan.before_graphics.json, then wrote no plan (its compare lost each time, or nothing changed): the backup goes -
    kept, it was older than the steps that wrote since, the next merge kept it as "the plan before this split's first merge" and
    restoring it undid their edits (round 3 verify #20). The next merge that writes makes a fresh one"""
    if made_bk[0]:
        try:
            os.remove(bk)
        except OSError:
            pass
        made_bk[0] = False


def _tt(slug, ev, **kw):
    """(video-time item 13) the planner agents' plan in the video's time table (studio/timetable.py): split = its start (the agents
    go on in their own sessions - handoff), merge = its end - never what stops a step"""
    try:
        from studio import timetable as TT
        TT.mark(slug, "plan", ev, pdir=os.path.join("projects", slug), **kw)
    except Exception:                                # noqa: BLE001
        pass


def main(a):
    if not a or a[0] not in ("split", "merge", "run", "graphics", "graphics-merge") or len(a) < 2:   # never guess a command (a
        sys.exit('usage: python -m studio.plan_agents split <slug> --subject "<1-4 words>" [--parts N] | merge <slug> | '   # typo must
                 'run <slug> [--parts N] [--keep-subject] | graphics <slug> [--parts N] | graphics-merge <slug> [--partial]')   # not rewrite plan.json)
    cmd, slug = a[0], a[1]
    parts = int(a[a.index("--parts") + 1]) if "--parts" in a and a.index("--parts") + 1 < len(a) else None
    if cmd == "split":
        if "--subject" not in a:
            sys.exit('say the video\'s subject: --subject "<1-4 words>" (the ship / brand / person it is about, its most distinctive '
                     'word first) or --subject none')
        i = a.index("--subject") + 1
        t_split = time.time()
        split(slug, a[i] if i < len(a) and not a[i].startswith("--") else "", parts)   # PowerShell 5 drops an empty "" argument
        _tt(slug, "start", what="planner agents", handoff=True, since=round(t_split, 3))   # (from the split's own start)
    elif cmd == "merge":
        ok = merge(slug)
        if ok:
            _tt(slug, "end", how="done")
        sys.exit(0 if ok else 1)
    elif cmd == "graphics":
        graphics(slug, parts)
    elif cmd == "graphics-merge":
        sys.exit(0 if graphics_merge(slug, partial="--partial" in a) else 1)
    else:
        keep = "--keep-subject" in a                 # (video-time item 9: a WEAK Gemini plan planned again - its subject kept)
        _tt(slug, "start", what="planner agents (headless" + (", re-plan)" if keep else ")"))
        how = "failed"
        try:
            run(slug, parts, keep_subject=keep)
            how = "done"
        except SystemExit as e:
            how = "done" if e.code in (None, 0) else f"stopped: {str(e.code)[:140]}"
            raise
        finally:
            _tt(slug, "end", how=how)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
