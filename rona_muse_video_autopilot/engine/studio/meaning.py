# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE GREY DRAIN's tag pass (the image engine, device D1 - 2026-12-07, the grey drain): which sentences of a video's script turn
the story bad, and the word where the bad part of each one starts.

THE DEVICE: on a few plain full-frame colour photos the whole picture loses its colour over 1.4 s while the narrator says the
line where the story turns bad, stays grey to the shot's end, and the next shot cuts in hard. This module only FINDS the lines.
studio/drain.py picks the photos (the shot key "drain"), the page builder draws them. A build never calls a model: it reads the
file written here.

THE FILE projects/<slug>/meaning.json (sentence level; written here only, a tmp file + os.replace; read by studio/drain.py):
  {"v": 1, "sig": <sha1>, "by": <model id> | "claude" | "", "off": false,
   "turns": [{"n", "i", "kind", "stay"}],                    the model's rows
   "own":   [{"n", "i", "kind", "stay", "by", "h", "o"}]}     the member's rows (set): each replaces the model's row of its n
  n = the sentence's number, 1-based, in sentences(). i = the index in words.json's words of the FIRST word of the bad part (not
  the key word). kind = one of KINDS; an own row may also say "none" (that sentence is never a turn). stay = 0 to STAY_MAX: how
  many sentences right after this one carry on the same bad thought. off = no drain in this video, whatever the rows say.
  sig = sha1 of "meaning-<PROMPT_V>\n" + the sentences' texts joined by "\n" (texts only: a re-timed voice keeps its tags, a changed
  script is asked again). by "" = no model has read this script yet (a file set / off / on made): run asks. An own row also keeps
  "h" (a short sha1 of its sentence's text) and "o" (i's place in that sentence): a changed script keeps it on the same sentence,
  numbered again - the file never holds a word of the script. Missing, unreadable, another "v" or another sig: no file - no drain
  (load says which). "cands" (2026-12-07, the grey drain - A12.1): the sentences the model was asked about (drain.candidates on
  the plan; null: no plan.json, every sentence). run asks again when a NEW one comes; a list that only lost some is covered
  (A14.1: the fetch itself turns photo lines into clip lines) - the build reads the sig only, so a plan changed by a render
  never voids the tags.

WHO IS ASKED (run), once a script, after the plan: the Gemini key pool (studio/gemkeys.py), its BIG models only - never a model
whose name holds a WEAK word, in no try, whatever rests (2026-12-07, the grey drain - A13: on the test video the small model
marked every candidate, twice): the big models of GK.MODELS a key may ask now, at most KEY_TRIES tries of KEY_TRY_S s each, none
started after KEY_ALL_S s, the model rotating over them as plan_gemini.detect_subject does; when none may be asked now but a
minute rest of theirs ends inside KEY_ALL_S, one wait for it (a try, never the last one); temperature 0, JSON, MAX_OUT tokens.
Then the member's own Claude (studio/headless.py, the last answer of its 6-hour check only, at most CLAUDE_S s and never past
ALL_S for the whole pass - not asked with under CLAUDE_MIN left; its tokens in effort.json step "plan"), then nobody: no file,
one line. A selftest (RONA_GEMKEYS_OFFLINE=1) asks nobody. Nobody is asked either
for a video whose plan can never take a drain (drain.gate on the plan alone), where no line is said over a photo that could take
one, or whose script is not in English (studio/vlang.py: the veto's list is English - there only the member's own rows drain).
WHAT IS ASKED (2026-12-07, the grey drain - A12.1): the whole numbered script, for the story, and the CANDIDATES - the sentences
one of whose words is said on a shot that passes every rule of the drain the plan and the words decide (drain.candidates: a
plain still photo with no planned graphic, template or overlay, room and hold for a start on that word, a list word after it);
the model judges those only, at most MARK_CAND in MARK_MAX of them (two in three: set by the test video's figures, A12), and a
row for any other sentence is dropped and counted. Still one call a video; a video with no candidate asks nobody. The answer is
read by parse(): a row is kept only when its quote is FOUND in its sentence, exactly once, with the words the prompt asks for
(three, or the whole of a shorter sentence) - a row whose quote is not found so is dropped, never moved to the sentence's start
or to the first of two places (a wrong start greys a plain clause); more rows than cap_of allows (one in MARK_MAX sentences,
MARK_CAND in MARK_MAX candidates) is a bad answer (the next model). The file is read AGAIN right before it is written: an off or
a set the member said while the model was asked is kept.

THE MEMBER'S WORDS (python -m studio.meaning <command>; the member's Claude runs them):
  run <slug> [--again] [--quiet] makes or refreshes the tags (the page does it before the fetch, with --quiet: a pass that asks
                                 nobody says nothing there). The same script: nobody asked. Its exit code (A14.4): 0
                                 nothing went wrong (an answer kept, the same script, or nobody had to be asked), 1 the tags
                                 could not be made (its line says why), 2 usage, 3 stopped on an error (one line: _stopped)
  show <slug>                    every row: its number, time, kind, model or own, its shot, and DRAIN at +x.xx s or no: <code>
                                 (studio/drain.py judge, on plan.json as it stands), one line for each code in that list - what
                                 it means and what set can do (CODE_WORDS, A14.3) - and once where a row is judged (WHERE, A15);
                                 then the cap and the count. No tag file: the pass's own reason (A14.2)
  sentences <slug> [--shot <id>] the numbered sentences (all, or those that start inside one shot) - the one command that prints
                                 the script's words, on the member's own console, because that is what it is asked for
  set <slug> <n> <kind> [--from "<first words>"] [--stay <0-3>]   an own row (without --from: the sentence's first word)
  set <slug> <n> none            that sentence is never a turn
  off <slug> / on <slug>         no grey drain in this video / again
  --root <folder> in place of <slug>: a folder that holds words.json (and plan.json, sources.json for show and --shot).
The switch: flags.drain() (RONA_DRAIN=0: run says the drain is off on this PC and writes nothing).
Prints no word of a narration in a log line: sentence numbers, word indices, kinds, models and counts only."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = 1                             # the file's version (another "v" is no file)
PROMPT_V = 3                      # the prompt's version: part of the sig, so a reworded prompt asks every script again (2: every
#                                   bad turn is asked for - 2026-12-07, the grey drain, the addendum's A11; 3: only the sentences
#                                   that can drain are judged - A12.1)
KINDS = ("loss", "failure", "death", "closure", "ban", "verdict", "threat", "limit", "unknown", "negation")
SENT_MAX = 40                     # words: a sentence with no end mark ends here (plan_gemini.sentences' own rule)
STAY_MAX = 3                      # sentences after a row that may carry on its bad thought
MARK_MAX = 3                      # an answer that keeps more than one row in MARK_MAX sentences ignored the prompt's "one in three"
MARK_CAND = 2                     # ... MARK_CAND rows in MARK_MAX when the model is asked about the candidates only (2026-12-07, the
#                                   grey drain - A12.1: every candidate holds a list word, so the list is rich in bad turns - on the
#                                   test video 7 or 8 of its 11 are true ones, and one in three cut them)
COUNT = ("no", "one", "two", "three", "four", "five", "six")   # (the prompt says the cap in words: prompt_of)
MAX_OUT = 16000                   # output tokens (2026-12-07, the grey drain: a thinking model counts its thoughts there too)
KEY_TRIES = 4                     # model tries on the Gemini key pool
KEY_TRY_S = 45                    # s one key try may take - the fetch waits for this pass (the check's S15)
KEY_ALL_S = 60                    # s after which no new key try starts
CLAUDE_S = 120                    # s the member's own Claude may take
ALL_S = 150                       # s the whole pass may take, keys and Claude (2026-12-07, the grey drain, repair 1: the fetch waits
#                                   for it - 2.5 minutes, about 3 at the very worst with a hung Claude's kill)
CLAUDE_MIN = 30                   # s: with less of ALL_S left the member's Claude is not asked (too little time to answer)
WEAK = ("lite",)                  # a model whose name holds one of these is never asked for the tags (2026-12-07, the grey drain -
#                                   A13: on the test video the small model marked all 11 candidates, twice; a wrong grey moment is
#                                   worse than none). plan_gemini.WEAK_MODELS' twin, not imported (as sentences() is not): the
#                                   suite fails when the two differ
_sleep = time.sleep               # (A13) the pass's waits go through this name: the suite stands in for it, no real sleep in a test
WRITE_TRIES = 3                   # tries of the file's replace when Windows says the file is in use - a reader, an antivirus
WRITE_GAP_S = 0.2                 # s between them (2026-12-07, the grey drain - A14.5a; after the last one the error goes up)
FINE = ("same", "pc_off", "off", "no_sentence", "no_drain", "no_cand", "lang", "offline")   # (A14.4) _nobody's codes that are no
#                                   failure - nobody had to be asked: the command exits 0, and show says nothing is broken
_CURLY = {0x2019: "'", 0x2018: "'", 0x02BC: "'"}   # a curly apostrophe reads as a straight one (in the quote and in the script)

PROMPT = """You read the voice-over of a documentary, one numbered sentence per line. Read it whole for the story.
You are asked about SOME of its sentences only: the numbers under "Sentences to judge". Judge each of them on its
own, one by one: does the story TURN BAD in this sentence? Mark it when the sentence itself tells of a bad
event, a bad discovery or a finding against someone - one of these - and ONLY then:
 loss: something or someone is lost, taken away or gone, or has to be sold off or given up;
 failure: something breaks, fails, does not work or goes wrong;
 death: someone dies or is killed;
 closure: something ends, closes or shuts down for good;
 ban: something is forbidden, refused or stopped by a rule or an order;
 verdict: a court, a board or an inquiry finds someone guilty, at fault or to blame, or names a fault that caused
   the harm;
 threat: a danger that is real and here now (the storm hits, the water comes in);
 limit: no time, no money, no way out, or the choice is taken out of someone's hands;
 unknown: nobody knows, it was never found, never explained;
 negation: a flat no to what was hoped or needed (the engine never ran again, a thing they relied on had never
   been checked, none of the three returned).
A bad turn said calmly, as a plain statement, still counts, and so does one that sets up a worse one in the next
sentence. Mark EVERY sentence to judge that says one of these - a later step chooses among them - and leave out every
one that does not: a sentence is listed for where it falls in the video, not because it is bad. Never mark a
sentence that is not listed to judge. Never mark more than {share} of the sentences to judge.
Never mark: a hopeful line, a neutral fact (a date, a size, a price, a description of what was there), a question,
a plan, a wish or a belief, a danger that is only possible, a call to subscribe, a summary that only repeats an
earlier bad line.
For each marked sentence give:
 "n": its number;
 "from": the first three words of the part of the sentence where the bad turn starts, copied exactly as written.
   Skip a leading but / and / so, a phrase like "according to ...", and a date or time phrase. If the whole
   sentence is the bad turn, give its first three words. Fewer than three words from there to the sentence's end:
   all of them;
 "kind": ONE word from: loss, failure, death, closure, ban, verdict, threat, limit, unknown, negation;
 "stay": how many sentences right after this one only carry on the same bad thought (0, 1, 2 or 3).
Return ONLY JSON: {"turns": [{"n": 12, "from": "three words here", "kind": "loss", "stay": 0}]}
Return {"turns": []} when no sentence to judge turns bad.

Sentences to judge: {asked}

Sentences (number | text):
{lines}
"""


def on():
    """the grey drain is on (flags.drain(): RONA_DRAIN, default ON)"""
    from studio import flags
    return flags.drain()


# ------------------------------------------------------------------ the sentences and the sig
def sentences(words):
    """words.json's words -> [(a, b)]: each sentence's word indices, a its first word, b one past its last - by the rule of
    plan_gemini.sentences (a sentence ends on a word that ends with . ? or !, or after SENT_MAX words). Its own function, so the
    planner is never imported for it (the suite pins that the texts are the planner's)"""
    out, a = [], 0
    words = words or []
    for k, w in enumerate(words):
        t = str(w.get("w") or "") if isinstance(w, dict) else ""
        if t.endswith((".", "?", "!")) or k + 1 - a >= SENT_MAX:
            out.append((a, k + 1))
            a = k + 1
    if a < len(words):
        out.append((a, len(words)))
    return out


def texts(words, sents):
    """each sentence's text, its words joined by a space (plan_gemini.sentences' "text")"""
    return [" ".join(str(w.get("w") or "") if isinstance(w, dict) else "" for w in words[a:b]) for a, b in sents]


def sig(words, sents=None):
    """the script's signature: texts only, so a re-timed voice keeps its tags and a changed script is asked again"""
    sents = sentences(words) if sents is None else sents
    body = f"meaning-{PROMPT_V}\n" + "\n".join(texts(words, sents))
    return hashlib.sha1(body.encode("utf-8")).hexdigest()


def _h(text):
    """a sentence's short hash: an own row keeps it in place of the sentence's words"""
    return hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:12]


def clean(w, digits=True):
    """a word as the quote match compares it (digits=True) and the drain's veto (digits=False): lower case, a curly apostrophe
    straight, every character that is not a letter (a digit) or an apostrophe dropped"""
    t = str(w or "").lower().translate(_CURLY)
    return "".join(c for c in t if c.isalpha() or c == "'" or (digits and c.isdigit()))


def find(words, a, b, quote, whole=False):
    """where a quote starts in the words a .. b-1 -> the index of the first word of the ONE run of consecutive words equal to the
    quote's words (its first 3 at most; both sides cleaned, empty words left out), or None: not found, or found more than once.
    whole=True (a model's quote): the quote must also hold the words the prompt asks for - three, or fewer only when they run to
    the sentence's last word (the bad part's last words, or a short sentence whole). (2026-12-07, the grey drain, repair 1: the
    first of two places, or a quote of one or two words found early in a long sentence, put the start on a plain clause before
    the bad one)"""
    q = [x for x in (clean(t) for t in str(quote or "").split()) if x][:3]
    if not q:
        return None
    seq = [(k, clean(words[k].get("w") if isinstance(words[k], dict) else "")) for k in range(a, min(b, len(words)))]
    seq = [(k, x) for k, x in seq if x]
    hits = []
    for j in range(len(seq) - len(q) + 1):
        if not all(seq[j + m][1] == q[m] for m in range(len(q))):
            continue
        if whole and len(q) < 3 and j + len(q) != len(seq):
            continue                                   # (a short quote that stops before the sentence's end: not what was asked)
        hits.append(seq[j][0])
    if len(hits) != 1:
        return None
    return hits[0]


# ------------------------------------------------------------------ the answer
def prompt_of(words, sents, cands=None):
    """the one prompt: PROMPT with a line "<n> | <text>" a sentence - the whole script, for the story - and the numbers of the
    sentences to judge (cands; None: no plan to tell them, every sentence - 2026-12-07, the grey drain, A12.1). The share it may
    mark is cap_of's, in words: one in three of a whole script, two in three of the candidates"""
    lines = "\n".join(f"{k + 1} | {t}" for k, t in enumerate(texts(words, sents)))
    asked = "every sentence" if cands is None else ", ".join(str(n) for n in cands)
    share = f"{COUNT[1 if cands is None else MARK_CAND]} in {COUNT[MARK_MAX]}"
    return PROMPT.replace("{share}", share).replace("{asked}", asked).replace("{lines}", lines)


def _json(text):
    """the first JSON object of a model's answer (a ``` fence around it is fine) -> the object, or None"""
    t = re.sub(r"^```(?:json)?|```$", "", str(text or "").strip(), flags=re.M).strip()
    k = t.find("{")
    if k < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(t[k:])
    except ValueError:
        return None
    return obj


def cap_of(N, cands=None):
    """the most rows an answer may keep: one in MARK_MAX of every sentence (cands None: no plan.json), rounded down, or MARK_CAND
    in MARK_MAX of the candidates (2026-12-07, the grey drain - A12.1), rounded up so a short list may still give its rows"""
    if cands is None:
        return N // MARK_MAX
    return -(-MARK_CAND * len(cands) // MARK_MAX)


def parse(text, words, sents, cands=None):
    """a model's answer -> (rows, dropped, strays) or None (a bad answer: the next model is asked). A row is kept only when n is a
    sentence (an int, never a bool), kind one of KINDS, and its "from" quote is FOUND in that sentence (find, whole: the words the
    prompt asks for, found exactly once): i = the quote's first word. stay: an int 0-STAY_MAX, anything else 0. Two rows of one n:
    the first good one. dropped = the rows whose quote was not found so (never moved to the sentence's start). strays = the rows
    of a sentence the model was not asked about (cands: the candidates, None = every sentence), dropped too (2026-12-07, the grey
    drain - A12.1). More than cap_of(...) rows kept: a bad answer"""
    obj = _json(text)
    if not isinstance(obj, dict) or not isinstance(obj.get("turns"), list):
        return None
    N = len(sents)
    asked = None if cands is None else set(cands)
    rows, seen, dropped, strays = [], set(), 0, 0
    for r in obj["turns"]:
        if not isinstance(r, dict):
            continue
        n = r.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= N or n in seen:
            continue
        if asked is not None and n not in asked:
            strays += 1
            continue
        kind = str(r.get("kind") or "").strip().lower()
        if kind not in KINDS:
            continue
        stay = r.get("stay")
        if not isinstance(stay, int) or isinstance(stay, bool) or not 0 <= stay <= STAY_MAX:
            stay = 0
        a, b = sents[n - 1]
        i = find(words, a, b, r.get("from"), whole=True)
        if i is None:
            dropped += 1
            continue
        seen.add(n)
        rows.append({"n": n, "i": i, "kind": kind, "stay": stay})
    if len(rows) > cap_of(N, cands):
        return None
    return sorted(rows, key=lambda x: x["n"]), dropped, strays


# ------------------------------------------------------------------ the file
def _root(slug_or_root):
    """a project's folder: a path as it is, a slug under the tool's projects/"""
    t = str(slug_or_root or "")
    if os.path.isabs(t) or "/" in t or "\\" in t:
        return t
    return os.path.join(ROOT, "projects", t)


def _jfile(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def load_words(root):
    """the folder's words.json words, or None"""
    d = _jfile(os.path.join(str(root or ""), "words.json"))
    w = d.get("words") if isinstance(d, dict) else None
    return w if isinstance(w, list) else None


def _raw(root):
    """the folder's meaning.json as it is (any sig), or None"""
    d = _jfile(os.path.join(str(root or ""), "meaning.json"))
    return d if isinstance(d, dict) else None


def load(root, words=None):
    """the tag file as drain reads it -> (the file, "") or (None, why): why = no words | missing | unreadable | another version |
    script changed. words None: the folder's words.json"""
    if words is None:
        words = load_words(root)
        if words is None:
            return None, "no words"
    p = os.path.join(str(root or ""), "meaning.json")
    if not os.path.isfile(p):
        return None, "missing"
    doc = _jfile(p)
    if not isinstance(doc, dict):
        return None, "unreadable"
    if doc.get("v") != V or isinstance(doc.get("v"), bool):
        return None, "another version"
    if doc.get("sig") != sig(words):
        return None, "script changed"
    return doc, ""


def _row(r, sents, own):
    """one row of the file, checked -> {"n", "i", "kind", "stay", "own"} or None"""
    if not isinstance(r, dict):
        return None
    n, i = r.get("n"), r.get("i")
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= len(sents):
        return None
    a, b = sents[n - 1]
    if not isinstance(i, int) or isinstance(i, bool) or not a <= i < b:
        return None
    kind = str(r.get("kind") or "")
    if kind not in KINDS and not (own and kind == "none"):
        return None
    stay = r.get("stay")
    if not isinstance(stay, int) or isinstance(stay, bool) or not 0 <= stay <= STAY_MAX:
        stay = 0
    return {"n": n, "i": i, "kind": kind, "stay": stay, "own": own}


def rows(doc, words, sents=None):
    """the rows that count, by n: the own rows first, then the model's rows of every other n (an own row replaces the model's
    row of its n; an own "none" row stays in the list, so the caller sees what it blocks) -> [{"n", "i", "kind", "stay", "own"}]"""
    sents = sentences(words) if sents is None else sents
    out = {}
    for own, key in ((True, "own"), (False, "turns")):
        for r in (doc or {}).get(key) or []:
            row = _row(r, sents, own)
            if row is not None and row["n"] not in out:
                out[row["n"]] = row
    return [out[n] for n in sorted(out)]


def _write(root, doc):
    """the file, whole: a tmp file + os.replace (never half a file). (2026-12-07, the grey drain - A14.5a) a replace Windows refuses
    because the file is in use (PermissionError: a reader, an antivirus) is tried again, WRITE_TRIES in all, WRITE_GAP_S apart; a
    write or a replace that fails for good deletes its tmp file (a stopped pass left meaning.json.<pid>.tmp behind) and the error
    goes up"""
    p = os.path.join(str(root or ""), "meaning.json")
    tmp = f"{p}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
        for k in range(WRITE_TRIES):
            try:
                os.replace(tmp, p)
                return
            except PermissionError:
                if k + 1 >= WRITE_TRIES:
                    raise
                _sleep(WRITE_GAP_S)
    except Exception:                                  # noqa: BLE001 - the tmp file goes, the error goes up as it is
        try:
            os.remove(tmp)                             # (A14.5a: never a tmp file left behind)
        except OSError:                                # (no tmp written, or one that cannot go: the first error is the one said)
            pass
        raise


def _carry(old, words, sents):
    """the own rows of a file made for ANOTHER script, kept on the sentence whose text has the same hash (the first one not taken
    yet), i at the same place in it - re-numbered; a row whose sentence is gone is dropped"""
    hs = [_h(t) for t in texts(words, sents)]
    taken, out = set(), []
    for r in (old or {}).get("own") or []:
        if not isinstance(r, dict):
            continue
        o = r.get("o")
        if not isinstance(o, int) or isinstance(o, bool) or o < 0:
            continue
        k = next((k for k, hk in enumerate(hs) if hk == r.get("h") and k not in taken), None)
        if k is None or sents[k][0] + o >= sents[k][1]:
            continue
        taken.add(k)
        out.append({**r, "n": k + 1, "i": sents[k][0] + o})
    return sorted(out, key=lambda r: r["n"])


def _doc_for(root, words, sents):
    """the file a member's word changes: today's when its sig is today's, else a new one (by "", no model rows - run asks) that
    keeps the old file's own rows (_carry) and its off"""
    s = sig(words, sents)
    old = _raw(root)
    if old is not None and old.get("v") == V and old.get("sig") == s:
        return old
    return {"v": V, "sig": s, "by": "", "off": bool((old or {}).get("off")), "turns": [], "own": _carry(old, words, sents)}


# ------------------------------------------------------------------ who answers
def _weak(model):
    """(2026-12-07, the grey drain - A13) a small model: a WEAK word in its name (plan_gemini._weak's rule) - never asked here"""
    return any(w in str(model or "") for w in WEAK)


def _rest_ends(GK, gone, attempt, t0):
    """(2026-12-07, the grey drain - A13.3) no big model may be asked now -> the s to wait when the key pool says a minute rest of
    theirs ends soon (GK.none_left on the big models not gone: .soon and .until) and that moment lies inside KEY_ALL_S from the
    pass's start - 0.05 s added, as plan_gemini._none_left does (a wait that ended on the rest's own second woke before it was
    over by a coarse clock). Else None: no key saved, a day limit, a refused key, a rest that ends later, the last try (a wait is
    a try, never the last one), no big model left (none_left of no model looks at every model). An error in this look is no wait"""
    big = [m for m in GK.MODELS if m not in gone and not _weak(m)]
    if attempt >= KEY_TRIES - 1 or not big:
        return None
    try:
        e = GK.none_left(big)
        if not e.soon:
            return None
        wait = max(0.0, float(e.until) - time.time()) + 0.05   # (a rest with no time: float() raises - no wait)
    except Exception:                                  # noqa: BLE001 - a look that fails never fails the pass: no wait
        return None
    if time.monotonic() - t0 + wait > KEY_ALL_S:
        return None
    return wait


def _gemini(prompt, words, sents, log, cands=None):
    """the Gemini key pool -> ((rows, dropped, strays), model, "") or (None, "", why). The BIG models only (2026-12-07, the grey
    drain - A13): a model whose name holds a WEAK word is never asked, in no try, whatever rests. At most KEY_TRIES tries, the
    model rotating over the big models a key may ask now, in GK.MODELS' order (plan_gemini.detect_subject's way: a model Google
    does not offer is left out, a resting one is passed, any other error waits a little); when none may be asked now but a minute
    rest of theirs ends inside KEY_ALL_S, one wait for it (_rest_ends: a try, never the last one), said once; no new try after
    KEY_ALL_S s; each try KEY_TRY_S s at most. why "no big Gemini model may be asked now": a small one could have been"""
    try:                                               # (2026-12-07, the grey drain - A14.5b: the client is made inside the try -
        from studio import gemkeys as GK               #  one that cannot be made is a reason like the others, never a stopped pass)
        from google.genai import types
        client = GK.client(log, tag="[meaning]", timeout_ms=KEY_TRY_S * 1000)
        cfg = types.GenerateContentConfig(response_mime_type="application/json", temperature=0, max_output_tokens=MAX_OUT)
    except Exception as e:                             # noqa: BLE001 - no Gemini client on this PC: the member's Claude
        return None, "", f"no Gemini client ({e.__class__.__name__})"
    gone, why, t0 = set(), "no Gemini key may ask now", time.monotonic()
    said = False                                       # (A13.3: the wait's line, once a pass)
    for attempt in range(KEY_TRIES):
        if time.monotonic() - t0 > KEY_ALL_S:
            why = f"Gemini gave no answer within {KEY_ALL_S} s"
            break
        live = [m for m in GK.MODELS if m not in gone and not _weak(m) and GK.usable(m)]
        if not live:
            wait = _rest_ends(GK, gone, attempt, t0)
            if wait is not None:                       # (A13.3: the big models' minute rest ends soon - waited for, a try)
                if not said:
                    log(f"[meaning] the big Gemini models rest for a moment - asking again in {max(1, round(wait))} s")
                said = True
                _sleep(wait)
                continue
            if any(_weak(m) and GK.usable(m) for m in GK.MODELS):
                why = "no big Gemini model may be asked now"   # (A13.4: a small one could - it is never asked)
            break
        model = live[attempt % len(live)]
        try:
            r = client.models.generate_content(model=model, contents=prompt, config=cfg)
        except GK.ModelMissing:
            gone.add(model)
            continue
        except GK.Resting:
            why = "every Gemini key rests"
            continue
        except Exception as e:                         # noqa: BLE001 - Google busy, a timeout, the network: a short wait, the next try
            why = f"Gemini failed ({e.__class__.__name__})"
            _sleep(min(5.0, max(0.0, KEY_ALL_S - (time.monotonic() - t0))))
            continue
        try:                                           # (A14.5b: a reply whose reading raises is a reply that could not be read)
            got = parse(getattr(r, "text", ""), words, sents, cands)
        except Exception:                              # noqa: BLE001
            got = None
        if got is not None:
            return got, model, ""
        why = "Gemini's answer could not be read"
    return None, "", why


def _claude(prompt, words, sents, root, left=None, cands=None):
    """the member's own Claude (headless), when it can run -> ((rows, dropped, strays), "") or (None, why); its tokens go to
    effort.json step "plan" (headless.counting). left = the s the pass has left (None: CLAUDE_S): Claude gets at most that and
    CLAUDE_S, and is not asked with under CLAUDE_MIN. headless.available(ask=False): the last answer of the 6-hour check only -
    this is a making step, it never runs that check's own claude call (up to 90 s) (2026-12-07, the grey drain, repair 1: the
    fetch waits for it)"""
    left = CLAUDE_S if left is None else left
    if left < CLAUDE_MIN:
        return None, f"no time left for Claude ({ALL_S} s for the whole pass)"
    try:
        from studio import headless as HL
        if not HL.available(ask=False):
            return None, "no Claude on this PC"
        with HL.counting(os.path.basename(os.path.normpath(str(root))), "plan", root):
            text = HL.run(prompt, tools="", timeout=min(CLAUDE_S, int(left)))
    except Exception as e:                             # noqa: BLE001 - a timeout, a crash: no tags
        return None, f"Claude failed ({e.__class__.__name__})"
    got = parse(text, words, sents, cands)
    return (got, "") if got is not None else (None, "Claude's answer could not be read")


def _cands(root, words):
    """(2026-12-07, the grey drain - A12.1) the sentences the model is asked about: drain.candidates on the folder's plan.json (the
    plan and the words; no picture is read) -> sorted numbers, or None when the folder has no plan.json (nothing tells them:
    every sentence is asked, as before)"""
    plan = _jfile(os.path.join(str(root or ""), "plan.json"))
    if not isinstance(plan, dict):
        return None
    from studio import drain as DR
    return DR.candidates(plan, root, words)


def _covers(was, now):
    """(2026-12-07, the grey drain - A14.1) the stored answer covers the plan now: every candidate now was a candidate then. A
    stored None (every sentence was asked about - also a file from before A12, with no "cands") covers any list; a stored list a
    list that is part of it; a list now of None (no plan.json: every sentence would be asked about) only a stored None. The fetch
    itself takes candidates away (a top-up turns a photo shot into a clip, a two-take split moves a line off a plain photo): run
    again, it asks nobody. A NEW candidate is asked about as before - one call, the whole list now"""
    if was is None:
        return True
    if now is None or not isinstance(was, list):
        return False
    return all(n in was for n in now)


def _nobody(root, again=False, ask=None):
    """(2026-12-07, the grey drain, repair 2) run()'s reasons to ask nobody, in run()'s order -> None: a model is asked now; else
    (code, the line run() says, what run() returns). It only reads files: the one write of these branches (a changed script that
    is not in English, or that has no candidate, keeps the member's own rows, _carry_own) is run()'s. run() and asks() both decide
    here, so the fetch's stage line and the pass never tell two stories. ask = the suite's stand-in for the models (asked even
    offline)"""
    if not on():
        return "pc_off", "[meaning] the grey drain is off on this PC", None
    words = load_words(root)
    if words is None:
        return "no_words", "[meaning] no tags - no words.json: no grey drain in this video", None
    sents = sentences(words)
    s = sig(words, sents)
    old = _raw(root)
    same = old is not None and old.get("v") == V and old.get("sig") == s
    if old is not None and old.get("off"):
        return "off", "[meaning] the grey drain is off for this video (python -m studio.meaning on <slug> turns it on)", None
    try:                                               # (2026-12-07, the grey drain - A12.1: the lines that can drain on this plan;
        cands = _cands(root, words)                    #  a plan with a NEW one is asked again, one that only lost some is not - A14.1)
    except Exception as e:                             # noqa: BLE001 - a bug there never fails the fetch: nobody asked, one line
        return ("cand_error", f"[meaning] no tags - the lines that could drain were not worked out ({e.__class__.__name__}): "
                "nobody asked", None)
    if same and old.get("by") and not again and _covers(old.get("cands"), cands):
        k = sum(1 for r in rows(old, words, sents) if r["kind"] != "none")
        return "same", f"[meaning] {k} lines turn bad ({old.get('by')}) - the same script, nobody asked", k
    if not sents:
        return "no_sentence", "[meaning] no tags - the script has no sentence: no grey drain in this video", None
    plan = _jfile(os.path.join(root, "plan.json"))    # (2026-12-07, the grey drain, repair 1) a video whose plan can never take a
    if isinstance(plan, dict):                         # drain (no photo record, soft cuts, wipes ...: drain.gate on the plan alone)
        from studio import drain as DR                 # asks nobody - neither the key pool nor the member's own Claude
        code = DR.gate(plan, {})
        if code:
            return "no_drain", f"[meaning] no grey drain possible in this video ({code}): nobody asked", None
    if cands is not None and not cands:                # (A12.1: no line is said over a photo that could take one - nobody asked)
        return "no_cand", "[meaning] no line is said over a photo that could take a grey drain: nobody asked", None
    from studio import vlang as VL                    # (2026-12-07, repair 1) the veto's list is English: in another language
    lang = VL.code(VL.video_lang(root))                # a model's row is never trusted, so it is not asked for one
    if lang != "en":
        return ("lang", f"[meaning] no tags - the script is not in English ({lang or 'unknown'}): only the lines set by hand drain",
                None)
    if ask is None and os.environ.get("RONA_GEMKEYS_OFFLINE") == "1":
        return "offline", "[meaning] no tags - offline (RONA_GEMKEYS_OFFLINE=1): no grey drain in this video", None
    return None


def _carry_own(root):
    """(2026-12-07, the grey drain, repair 1) a script that is not in English and has changed: the file is written again with the
    member's own rows carried to their sentences (_doc_for) - nobody is asked, and they are what drains in that language. The
    same for a changed script with no candidate (A12.1: the own rows are never filtered by the candidates - an own row passes the
    veto, so it may drain on a line that is no candidate). No file, or the same script: nothing written"""
    words = load_words(root)
    if words is None:
        return
    sents = sentences(words)
    old = _raw(root)
    same = old is not None and old.get("v") == V and old.get("sig") == sig(words, sents)
    if old is not None and not same:
        _write(root, _doc_for(root, words, sents))


def asks(slug_or_root):
    """(2026-12-07, the grey drain, repair 2) would run() ask a model for this project now? The fetch shows its stage line only
    then - the form of the GTA block under it, a stage line when it acts: a video that cannot take a drain, a script read before,
    one not in English, a PC offline or a video set off leave the fetch's status as it was"""
    return _nobody(_root(slug_or_root)) is None


def run(slug_or_root, ask=None, log=print, again=False, quiet=False, out=None):
    """make or refresh a project's tags -> how many lines turn bad, or None (nothing written). The same script (sig) and a model's
    answer in the file: nobody is asked (again=True: asked again). ask(prompt) -> text stands in for the models (the suite). The
    own rows are kept (a changed script: on their sentences, _carry). A video set "off" is not asked. Never raises for a model's
    sake: every failure is one line. quiet (the fetch's --quiet): a pass that asks nobody says nothing, so the fetch's job.log
    stays as it was for a video that cannot drain or was read before; a pass that asked a model says its line (repair 2), and so
    does one that could not make its tags (A14.5c: no words.json, the candidates not worked out - the fetch's hook then has its
    line and says none of its own). out (A14.4: the command's exit code, decided here once): a dict - out["code"] = _nobody's code
    when nobody is asked"""
    root = _root(slug_or_root)
    nobody = _nobody(root, again, ask)
    if nobody is not None:
        code, msg, k = nobody
        if out is not None:
            out["code"] = code
        if code in ("lang", "no_cand"):                # (a changed script keeps the member's own rows: in another language, and
            _carry_own(root)                           #  with no candidate - A12.1: they are never filtered by the candidates)
        if not quiet or code not in FINE:
            log(msg)
        return k
    words = load_words(root)
    sents = sentences(words)
    s = sig(words, sents)
    cands = _cands(root, words)                        # (A12.1: the same answer _nobody had - nothing has changed since)
    prompt = prompt_of(words, sents, cands)
    t_all = time.monotonic()
    if ask is not None:                                # (the suite's stand-in for the models)
        try:
            got = parse(ask(prompt), words, sents, cands)
        except Exception:                              # noqa: BLE001 - a failed stand-in is a failed model
            got = None
        by, why = "ask", "the answer could not be read"
    else:
        got, by, why = _gemini(prompt, words, sents, log, cands)
        if got is None:
            got, why2 = _claude(prompt, words, sents, root, ALL_S - (time.monotonic() - t_all), cands)
            by, why = "claude", f"{why}; {why2}"
    if got is None:
        log(f"[meaning] no tags - {why}: no grey drain in this video")
        return None
    turns, dropped, strays = got
    fresh = _raw(root)                                 # (2026-12-07, repair 1) the file AS IT STANDS NOW: an off, a set or a none
    if fresh is not None and fresh.get("v") == V and fresh.get("sig") == s:   # the member said while the model was asked is kept,
        own = fresh.get("own") or []                   # never written over by the read taken before the call
    else:
        own = _carry(fresh, words, sents)
    off = bool((fresh or {}).get("off"))
    _write(root, {"v": V, "sig": s, "by": by, "off": off, "turns": turns, "own": own, "cands": cands})
    log(f"[meaning] {len(turns)} lines turn bad ({by}); {dropped} rows dropped (quote not found once)"
        + (f"; {strays} on a line not asked about" if strays else ""))
    if off:
        log("[meaning] the grey drain was turned off for this video meanwhile: it stays off")
    return len(turns)


# ------------------------------------------------------------------ the member's words
def set_row(root, n, kind, frm=None, stay=0, by="claude", log=print):
    """an own row for sentence n (kind one of KINDS, or "none": never a turn) -> True, or False with one line. frm = the first words
    of the bad part (found once in the sentence, as a model's quote is - any number of words); without it the sentence's first
    word"""
    words = load_words(root)
    if words is None:
        log("[meaning] no words.json in that folder - nothing set")
        return False
    sents = sentences(words)
    kind = str(kind or "").strip().lower()
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= len(sents):
        log(f"[meaning] there is no sentence {n} (1 to {len(sents)}) - nothing set")
        return False
    if kind not in KINDS and kind != "none":
        log(f"[meaning] that is not a kind: {', '.join(KINDS)} or none - nothing set")
        return False
    a, b = sents[n - 1]
    i = a if frm is None else find(words, a, b, frm)
    if i is None:
        log(f"[meaning] those words are not found once in sentence {n} (not there, or there twice: give a few more) - nothing set")
        return False
    stay = stay if isinstance(stay, int) and not isinstance(stay, bool) else 0
    doc = _doc_for(root, words, sents)
    own = [r for r in doc.get("own") or [] if not (isinstance(r, dict) and r.get("n") == n)]
    own.append({"n": n, "i": i, "kind": kind, "stay": max(0, min(STAY_MAX, stay)), "by": by,
                "h": _h(texts(words, sents)[n - 1]), "o": i - a})
    doc["own"] = sorted(own, key=lambda r: r.get("n") if isinstance(r, dict) and isinstance(r.get("n"), int) else 0)
    _write(root, doc)
    log(f"[meaning] sentence {n}: {kind} (own row, word {i})")
    return True


def set_off(root, off, log=print):
    """the whole video's switch: off=True, no grey drain in this video -> True, or False (no words.json)"""
    words = load_words(root)
    if words is None:
        log("[meaning] no words.json in that folder - nothing changed")
        return False
    doc = _doc_for(root, words, sentences(words))
    doc["off"] = bool(off)
    _write(root, doc)
    log("[meaning] no grey drain in this video" if off else "[meaning] the grey drain may come back in this video")
    return True


# (2026-12-07, the grey drain - A14.3) what show's codes mean and what the member's `set` can do about each: ONE table keyed by
# drain.ROW_CODES - each meaning written from the rule in studio/drain.py that gives the code ({NAME}: drain.py's constant, filled
# in when show prints). show prints one line for each code that stands in its list; the suite fails on a code with no row (a new
# code cannot ship unexplained) and checks the "an own row" words against judge.
# (2026-12-07, the grey drain - A15) no row says that set cannot change a row's result: a set also WRITES the row's first word
# (set_row: the line's first word, or the words after --from), and judge reads a row on the shot and at the moment that word is
# said - so an own row can start sooner or later than the model's row, or stand on another shot. What set never touches - the
# plan's shots, the pictures, the cut, the camera, the photo engine's pick - is said with NOT_SET; WHERE, printed once under the
# code lines, says where a row is judged
# (2026-12-07, the grey drain - A16) three readings in a row each found a row that PREDICTED what happens after a set (who gives
# way, what ranks higher, what fits) untrue for some plan - a one-line prediction of a ranking with a tie-break cannot hold for
# every plan. So a what-part is the rule's own condition (R1); a can-part says what a set does directly to the test that gave
# the code - the test skipped, the row tried earlier, its first word moved, a line's row out of the list - never whether it then
# drains (R2); the result is seen, not promised: WHERE ends by sending the reader to show again, which asks no model (R3)
NOT_SET = "set does not change"
WHERE = ("[meaning]   where a row is judged: on the shot and at the moment its first words are said - a model's row on the words the "
         "model quoted, an own row on the line's first word (set <slug> <n> <kind>) or on the words after --from; on another shot or "
         "at another moment the rules are asked again there. After a set, run show again: it asks no model and judges the list as it "
         "then stands")
CODE_WORDS = {
    # (2026-12-07, the grey drain - A16: the last shot ends at the last word's end, so a word said at that very end is on no shot)
    "no_shot": ("its first words are said on no shot of the plan (before the first shot starts, or at the very end of the "
                "last one)", f"{NOT_SET} the plan's shots"),
    "fixed": ("the shot keeps the grey drain it has already - a part that is built already, or a key written by hand",
              f"{NOT_SET} the shot's own key"),
    "veto": ("a model's line whose bad part holds no word of the drain's English list (lost, sank, died, never, not ...), or a "
             "model's line in a script that is not English", "an own row (set) skips this test"),
    "edge": ("the first or the last shot of the video", f"{NOT_SET} the plan's shots"),
    "not_photo": ("not a plain photo drawn full frame from its own picture with a still camera move (a clip, a screenshot, a web "
                  "page, a portrait, an AI picture, a HUD shot)", f"{NOT_SET} the picture"),
    "treated": ("the photo engine gave this photo a treatment (a frame, a print, a two-up ...) - it wins every shot",
                f"{NOT_SET} the photo engine's pick"),
    "graphic": ("the shot has a graphic or a way in of its own (a template, an overlay, a card, a layout, a soft transition, a move "
                "set by hand), an earlier shot's text stays on it, or its picture is a document or cannot be read",
                f"{NOT_SET} the shot's graphic or its picture"),
    "template_reach": ("a template on a shot that starts up to {REACH:g} s before this one (the photo engine's own reach)",
                       f"{NOT_SET} the photo engine's pick"),
    "no_footage_next": ("a shot next to it has no picture of its own", f"{NOT_SET} the pictures"),
    "soft_cut": ("the cut into this shot or out of it is not a hard cut (the style's cuts, or a transition or a burn into the next "
                 "shot)", f"{NOT_SET} the cut"),
    "not_sentence_start": ("the shot does not start on a sentence: its first word is not a sentence's first word, or is said more "
                           "than {SENT_LAG:g} s after the cut", f"{NOT_SET} the cut"),
    # (2026-12-07, the grey drain - A14 repair: the earlier line passed the rules, but the rate guard can still make it give way to
    #  a neighbour or the cap - then the shot has no drain. A16: the can-part says what the set does - an own none row replaces
    #  that line's row and judge leaves a none row out; which line then starts the shot, show says)
    "follows": ("an earlier line on this shot passed the rules first, and a shot has one start; that line's row says whether "
                "the shot drains (it can still give way to a neighbour or the cap)",
                "an own row none on that earlier line (set <slug> <n> none) takes that line's row out of the list"),
    "short": ("the shot is under {LEN_MIN:g} s", f"{NOT_SET} the cut"),
    # (2026-12-07, the grey drain - A15, A16: an own row starts where its first word is said; a start is never before AT_MIN, so
    #  on a 2.5 s photo whose bad part is said at +0.8 s both rows start at +1.00 s - earlier words CAN start the grey sooner.
    #  Whether the row then fits, show says)
    "room": ("under {ROOM_MIN:g} s from the drain's start to the cut - the fade and a moment of grey do not fit",
             "an own row starts on the line's first word (set <slug> <n> <kind>), or on the words after --from: earlier words can "
             "start the grey sooner (never before {AT_MIN:g} s after the cut); set does not change the cut"),
    # (2026-12-07, the grey drain - A15 repair: late() also refuses a start more than LAG_FAR after the row's first word. On a
    #  12 s photo whose line is said from +0.2 s to +9.2 s the start that fits, +5.9 s, comes while the line is still said and is
    #  refused for LAG_FAR - the words name both limits. A16: a start is kept in hundredths, so a word said less than 0.01 s after
    #  the row's first word gives the same start - later words CAN start the grey later. A16 repair: late() refuses a start after
    #  the START of the line's last word on this shot, even one while that word is still said, and start()'s own start may come
    #  after the whole line (up to LAG_MAX after the row's first words) - so the words name the later start late() tries and its
    #  two limits, never a start "while the line is still said")
    "long_hold": ("more than {HOLD_MAX:g} s of grey would stay after the fade, even with the latest start the rule allows: the "
                  "later start it tries for {HOLD_MAX:g} s or less comes after the start of the line's last word on this shot, or "
                  "more than {LAG_FAR:g} s after the row's first words",
                  "an own row starts on the words after --from: later words of the line said on this shot can start the grey "
                  "later; set does not change the cut"),
    # (A15: with two plain lines after the bad one, an own row on one of them leaves the other; an own row none is never a bad
    #  line, so it lifts nothing - a kind on each of them, or a --stay that reaches them all. A16 repair: rule 11 counts every
    #  plain line that starts on this shot before its last TAIL, one said wholly before the grey begins too (A5) - so the words
    #  give that condition and no reason: "the grey would sit under it" was untrue for such a line)
    "plain_after": ("a plain line starts on this shot after the bad one (before the shot's last {TAIL:g} s) - even one said "
                    "before the grey would begin",
                    "an own row with a kind (not none) on each plain line said after it on this shot, or --stay on this line's "
                    "own row reaching them, lifts it"),
    "colour": ("the picture's colour cannot be read, or (a model's line) it has less colour than the video's middle still",
               "an own row skips the comparison with the middle still (a colour that cannot be read stays)"),
    "grey": ("the picture is grey already (colour {GREY:g} or under)", f"{NOT_SET} the picture"),
    "cam_tilt": ("the camera tilts on this photo: the grey copy is not drawn over a tilt yet", f"{NOT_SET} the camera"),
    "cam_pan": ("the camera pans more than {PAN_MAX} px on this photo - it would carry the subject away", f"{NOT_SET} the camera"),
    # (2026-12-07, the grey drain - A16: the what-part is the test - a shot next to it is in the list of drains taken before it;
    #  the can-part is what a set does to that order - an own row sorts before every model's row, after the kept keys. Who then
    #  drains, show says. Two keys written by hand may sit side by side (judge keeps both), so the words say the rules never ADD
    #  a drain next to another - not that two never touch)
    "neighbour": ("the shot next to it takes a grey drain and was taken before this one: the rules never add a drain next to "
                  "another", "an own row is tried before every model's line (after the drains the plan keeps as they are)"),
    # (2026-12-07, the grey drain - A16: the share is rounded UP (math.ceil): on 6 stills of 7.5 s the limit is 1, a sixth of them,
    #  so "at most 10% of its stills" alone was untrue there; under 40 s of words the minute part is 0)
    "cap": ("the video's limit of grey drains was reached before its turn (at most {RATE:g} a minute and {SHARE:.0%} of its stills "
            "of {LEN_MIN:g} s or more, rounded up - on a short video that can be none)",
            "an own row is tried before every model's line (after the drains the plan keeps as they are)"),
}


def show(root, log=print):
    """every row of the file with what the drain's rules say about it (drain.judge on plan.json as it stands), then one line for each
    code in that list - what it means, what a set does to its test (CODE_WORDS, A14.3, A16; drain.py's numbers filled in both
    parts) - and under them, once, where a row is judged and to run show again after a set (WHERE, A15, A16) -> judge's result, or
    None. No tag file: the pass's own reason (A13.6, A14.2)"""
    from studio import drain as DR
    words = load_words(root)
    plan = _jfile(os.path.join(str(root), "plan.json"))
    reg = _jfile(os.path.join(str(root), "sources.json"))
    if words is None or not isinstance(plan, dict):
        log("[meaning] show needs words.json and plan.json in that folder")
        return None
    if not on():
        log("[meaning] the grey drain is off on this PC (RONA_DRAIN): no shot drains whatever the rows say")
    shots = [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    if not any(isinstance(s.get("movement"), dict) for s in shots):
        log("[meaning] plan.json holds no still moves yet (the first render picks them): the photo rules wait for it")
    res = DR.judge(shots, reg if isinstance(reg, dict) else {}, plan, root, words=words)
    if res["gate"] == "no_tags" and res["note"] == "missing":
        # (2026-12-07, the grey drain - A13.6, A14.2) no tag file: said as the pass decides it (_nobody, never a second copy of its
        # rule) - "no_tags (missing)" read to the member's Claude as a broken pass. The pass's own line, and for a reason that is
        # no failure (FINE) that nothing is broken; off on this PC is said above, never twice. Only a pass that WOULD ask a model
        # now keeps the gate line - with the way out
        looked, why = True, None
        try:
            why = _nobody(root)
        except Exception:                              # noqa: BLE001 - a look that fails: the gate line below, as before
            looked = False
        if looked and why is None:
            log("[meaning] no grey drain in this video: no_tags (missing) - the script's lines were not read yet, or the read gave "
                "no answer; python -m studio.meaning run <slug> reads them (one model call)")
            return res
        if looked:
            if why[0] != "pc_off":
                log(why[1] + (" (no tag file - nothing is broken)" if why[0] in FINE else ""))
            return res
    if res["gate"]:
        log(f"[meaning] no grey drain in this video: {res['gate']}" + (f" ({res['note']})" if res["note"] else ""))
        return res
    for r in res["rows"]:
        where = f"shot {r['shot']}" if r["shot"] is not None else "no shot"
        what = f"DRAIN at +{r['at']:.2f} s" if r["code"] is None else f"no: {r['code']}"
        log(f"[meaning] {r['n']:>4}  {r['t']:8.2f} s  {r['kind']:<9} {'own' if r['own'] else 'model'}  {where}  {what}")
    for code in DR.ROW_CODES:                          # (A14.3: each code in the list once, in ROW_CODES' order - what it means,
        if code in CODE_WORDS and any(r["code"] == code for r in res["rows"]):   #  what set can do; the rows' format as before)
            what, can = CODE_WORDS[code]
            log(f"[meaning]   {code}: {what.format_map(vars(DR))} - {can.format_map(vars(DR))}")   # ({NAME}: both, A16)
    if any(r["code"] in CODE_WORDS for r in res["rows"]):   # (A15.2: once, right under the code lines and only after one - where
        log(WHERE)                                     #  a row is judged: what makes the table's words true)
    med = "-" if res["median"] is None else f"{res['median']:.1f}"
    log(f"[meaning] {len(res['picks'])} grey drain(s), cap {res['cap']}; the stills' colour median {med} over {res['stills']}")
    return res


def print_sentences(root, shot=None, log=print):
    """the numbered sentences (all, or those that start inside one shot) -> how many were printed"""
    words = load_words(root)
    if words is None:
        log("[meaning] no words.json in that folder")
        return 0
    sents = sentences(words)
    lo, hi = float("-inf"), float("inf")
    if shot is not None:
        plan = _jfile(os.path.join(str(root), "plan.json"))
        shots = [s for s in (plan or {}).get("shots") or [] if isinstance(s, dict)]
        k = next((k for k, s in enumerate(shots) if str(s.get("id")) == str(shot)), None)
        if k is None:
            log(f"[meaning] there is no shot {shot} in plan.json")
            return 0
        lo = float(shots[k].get("start") or 0)
        hi = float(shots[k + 1].get("start") or 0) if k + 1 < len(shots) else float("inf")
    k = 0
    for n, ((a, b), t) in enumerate(zip(sents, texts(words, sents)), 1):
        s = float(words[a].get("s") or 0) if isinstance(words[a], dict) else 0.0
        if lo - 1e-6 <= s < hi - 1e-6:
            log(f"{n:>4} | {s:8.2f} | {t}")
            k += 1
    return k


USAGE = """python -m studio.meaning run <slug> [--again] [--quiet] | show <slug> | sentences <slug> [--shot <id>]
                         | set <slug> <n> <kind|none> [--from "<first words>"] [--stay <0-3>] | off <slug> | on <slug>
  (--root <folder> in place of <slug>)"""


def _stopped(cmd, e):
    """(2026-12-07, the grey drain - A14.5b) the ONE line of a command an error stopped: the error's class, its message (one line,
    120 characters at most) and its place - the innermost frame inside studio/ - enough to find it from a member's report. No
    traceback: the fetch's filter keeps only [meaning] lines, and a traceback on stderr reached nobody"""
    import traceback
    place = "?"
    for fr in traceback.extract_tb(e.__traceback__):
        if os.path.basename(os.path.dirname(fr.filename)) == "studio":
            place = f"{os.path.basename(fr.filename)}:{fr.lineno}"
    msg = " ".join(str(e).split())[:120]
    what = f"{e.__class__.__name__}: {msg}" if msg else e.__class__.__name__
    if cmd == "run":
        return f"[meaning] no tags - the pass stopped ({what}, {place}): no grey drain in this video"
    return f"[meaning] {cmd} stopped ({what}, {place})"


def main(argv=None):
    """the command line -> its exit code"""
    try:                                               # (2026-12-07, the grey drain: a console on a code page never stops mid-list)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:                                  # noqa: BLE001 - a stream that cannot be changed: as it is
        pass
    a = list(sys.argv[1:] if argv is None else argv)
    opt = {}
    for key in ("--root", "--shot", "--from", "--stay"):
        if key in a:
            k = a.index(key)
            if k + 1 >= len(a):
                print(USAGE)
                return 2
            opt[key] = a[k + 1]
            del a[k:k + 2]
    again = "--again" in a
    quiet = "--quiet" in a                             # (2026-12-07, the grey drain, repair 2: the fetch's own pass - see run)
    a = [x for x in a if x not in ("--again", "--quiet")]
    if not a or a[0] not in ("run", "show", "sentences", "set", "off", "on"):
        print(USAGE)
        return 2
    cmd, rest = a[0], a[1:]
    if "--root" in opt:
        root = opt["--root"]
    elif rest:
        root, rest = _root(rest[0]), rest[1:]
    else:
        print(USAGE)
        return 2
    if cmd == "set" and (len(rest) != 2 or not rest[0].isdigit()):
        print(USAGE)
        return 2
    try:                                               # (2026-12-07, the grey drain - A14.5b: an error is ONE line and exit code 3;
        if cmd == "run":                               #  a traceback on stderr reached nobody - the fetch's filter drops it)
            out = {}                                   # (A14.4: 0 also when nobody had to be asked - run says which case it was)
            k = run(root, again=again, quiet=quiet, out=out)
            return 0 if k is not None or out.get("code") in FINE else 1
        if cmd == "show":
            return 0 if show(root) is not None else 1
        if cmd == "sentences":
            return 0 if print_sentences(root, opt.get("--shot")) else 1
        if cmd in ("off", "on"):
            return 0 if set_off(root, cmd == "off") else 1
        stay = int(opt["--stay"]) if opt.get("--stay", "").isdigit() else 0
        return 0 if set_row(root, int(rest[0]), rest[1], frm=opt.get("--from"), stay=stay) else 1
    except Exception as e:                             # noqa: BLE001 - one line, no traceback (_stopped)
        print(_stopped(cmd, e))
        return 3


if __name__ == "__main__":
    from studio.progress import live_output            # (2026-12-07, the grey drain: each line shows at once, also into a pipe
    live_output()                                      #  or a log - main() then sets the encoding)
    sys.exit(main())
