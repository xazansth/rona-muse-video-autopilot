# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""SHORTS LINT - the mechanical checks of the shorts pre-voice checklist (library/shorts_playbook/PLAYBOOK.md 3c), run before `voice`.

  python -m studio.shortslint <script.txt | project slug | Script Reaper script id> [--seconds N]
                              [--format fact|story|commentary|list|explainer|3d|stickman|silent] [--title "..."] [--topic "..."]
                              [--wps 3.1] [--json]

What it reads: a text file (lines starting with # are not spoken; a Script Reaper answer = its ## SCRIPT section), a project
(projects/<slug>/script.txt, or scene.json "voice.text" for 3D / stickman), or a Script Reaper script (script_lab/scripts/<sid>/script.md).
The target length comes from --seconds, else the Script Reaper's measured target (its meta.json; in a project: target.json or the
"# target: N s | format: ... | from: ..." line `scripter to-video` writes), else a Shorts Studio request's seconds ONLY when the member
set them (job.json options.seconds_set / a Script Reaper note, or a number other than the page default of 30), else the voice-over
already made (words.json); with none of them the length check only says what the words would make at the format's pace. The format
comes from --format, the Script Reaper meta / target.json, shorts.json or scene.json.

Prints PASS / WARN / FAIL per check, with the line it is about, and exits 1 when anything FAILs (fix those before `voice`).
FAIL = a must-pass item of the checklist broken (PLAYBOOK 3c: items 2, 3, 10, 11, 20): pace outside the format's range (PACE), an
opening greeting / no subject word in the first 6 words, the reveal before 70 % of the words (or an earlier "because / that's why"
sentence that answers a why / how hook), a recap / generic or polarising CTA in the last line, more than one ask (a closing question
AND a CTA count as two) or a CTA before the last line. Everything that needs judgement (hook size, support line, turns, grade, jargon,
rhythm) is a WARN.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse, json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMATS = ("fact", "story", "commentary", "list", "explainer", "3d", "stickman", "silent")
ALIASES = {"textcomm": "silent", "montage": "silent", "threed": "3d", "pov": "silent", "ranking": "list", "mystery": "story"}
# the voice's words per second (shorts engine: edge-tts ~3.1 w/s at +6 %; commentary voiced 2.5-3.5 but counted over the whole short;
# 3D FAST voice ~3.8 at +15 % (research/shorts_scripts 8.4: 230 wpm; the 3d-shorts skill: "~4 words/s"), 3D CALM = wps 2.9; stickman 180 wpm;
# silent = words ON SCREEN per second, about 1.2 typical (14 words in 12 s), 3 at most)
WPS = {"fact": 3.1, "story": 3.1, "commentary": 2.7, "list": 3.1, "explainer": 3.1, "3d": 3.8, "stickman": 3.0, "silent": 1.2}
# fallback target length per format - used ONLY when nothing was measured in the member's niche (the Script Reaper measures it).
# 3d / stickman: research/shorts_scripts 8.4 (20 s; 3D CALM ~32 s); silent = the built-in Silent Text Loop / POV loops (8-14 s)
DEFAULT_SECONDS = {"fact": 30, "story": 45, "commentary": 30, "list": 35, "explainer": 30, "3d": 20, "stickman": 20, "silent": 12}
# clip formats linted as "silent" but with their own fallback (no research length: the niche's length, 15-30 s when nothing measured, est.)
ALIAS_SECONDS = {"textcomm": 20, "montage": 20}
PAGE_DEFAULT_SECONDS = 30                                 # app/server.py Shorts Studio: options.seconds when the member leaves the field alone
# average words per sentence (default 8-14; est. per format from its voice: list name lines, stickman 6-12-word lines, 3D short clauses)
RHYTHM = {"stickman": (4, 12), "list": (5, 14), "3d": (6, 14)}
# words/s: (FAIL below, WARN below, WARN above, FAIL above). Commentary counts narration only (the clip may play alone): low = a WARN.
PACE = {"fact": (2.5, 2.8, 3.5, 3.9), "story": (2.5, 2.8, 3.5, 3.9), "list": (2.5, 2.8, 3.5, 3.9), "explainer": (2.5, 2.8, 3.5, 3.9),
        "commentary": (0.0, 2.0, 3.5, 3.9), "3d": (2.5, 2.8, 4.2, 4.4), "stickman": (2.5, 2.7, 3.5, 3.9), "silent": (0.0, 0.4, 2.5, 3.0)}


def default_seconds(name):
    """the fallback length of a format name (aliases included: textcomm / montage keep their own) - only when nothing was measured"""
    n = (name or "fact").lower().strip()
    return ALIAS_SECONDS.get(n) or DEFAULT_SECONDS.get(ALIASES.get(n, n), 30)

STOP = set("""a an the and or but so of to in on at by for with from into onto over under about after before than then as if
this that these those there here it its it's i me my we our you your yours he him his she her they them their who whom whose which
what why how when where is are was were be been being am do does did done doing have has had having will would can could should
shall may might must not no nor yes just very really also too only even still ever never all any each every some most more much many
few such own same other another one ones up down out off again once now new old big small little tiny huge lot lots get gets got
make makes made go goes went gone going see sees saw seen look looks looked watch watches know knows knew think thinks thought say
says said tell tells told take takes took come comes came want wants need needs try tries tried find finds found give gives gave use
uses used put puts keep keeps kept let lets seem seems feel feels felt become became leave left call calls called ask asks work works
show shows showed stop stops stopped start starts started turn turns turned happen happens happened way thing things something
nothing everything anything people person man woman guy because while until though although yet like just well back away right
first second third last next time times day days year years today don't doesn't didn't isn't aren't wasn't weren't can't won't
it'd that's there's here's what's he's she's they're you're we're i'm you've we've they've let's""".split())
TURN_OPEN = re.compile(r"^(but|except|instead|however|yet|until|still|then one day|that's when|that is when|which means|turns out|it turns out|"
                       r"the (catch|problem|twist|trick|truth|real reason|answer) (is|was)|there's (one|just one|a) (problem|catch)|only|unless|"
                       r"so why|so how|so what|fortunately|unfortunately|suddenly|you see)\b", re.I)    # "You see," = the 3D formula's pivot
TURN_MID = re.compile(r"\b(but|except|instead|however|until|unless|that's when|which means|turns out)\b", re.I)
TURN_ANY = re.compile(r"\b(but|so|except|until|however|instead|yet|unless|that's when|which means|turns out|suddenly)\b", re.I)
SUPPORT = re.compile(r"\b(most people|everyone (thinks|assumes|says|believes|bet|expected)|you'?d (guess|think|expect)|you might think|"
                     r"not because|isn'?t|it'?s not|wasn'?t|aren'?t|doesn'?t|didn'?t|don'?t|(is|was|are|were|does|did|do) not|"
                     r"not (a|an|the|for|from|just)|never|nobody|no one|only|because|but|"
                     r"had (one|two|three|\w+ (hours?|days?|minutes?|seconds?|weeks?))|deadline|or else|before|if you|the problem|the catch)\b", re.I)
OPENER = re.compile(r"^(hey|hi|hello|welcome|what'?s up|yo|so,|okay|ok,|alright|today (we|i)|in (this|today'?s) (video|short)|guys|"
                    r"you won'?t believe|wait for it|let'?s (talk|dive|see|go)|before we start)\b", re.I)
HOOK_BAN = re.compile(r"\b(in this video|in today'?s (video|short)|guys|wait for it|you won'?t believe|subscribe|let'?s dive)\b", re.I)
# CTAs (owner's decision 2026-10-21: at most ONE call to action, tied to the story, as the last line; never a generic one).
# CTA_WORD = any ask (counted); STORY_CTA = an ask that proves it is about THIS short: subscribe / follow "if you <guessed / spotted /
# knew ...>", or comment / tell "which / what / who ... <pick / guess / would ...>"; GENERIC_CTA = never allowed (FAIL);
# STOCK_CTA = stock wording ("comment below") - FAIL alone, a WARN when the line also carries a story question.
CTA_WORD = re.compile(r"\b(subscribe|subscribed|subscribing|follow (me|us|for|if)|like this video|like the video|hit the (like|bell)|smash|"
                      r"turn on notifications|comment (below|down below)|let me know in the comments|share this|link in (the )?(bio|description)|"
                      r"check out my|leave a (like|comment))\b|(?:^|[,:;]\s*)(comment|tell (me|us)|let (me|us) know|drop (a|your))\b", re.I)
CTA_INTL = re.compile(r"\b(abonne|abonnez|abonnes|suscr[ií]bete|suscr[ií]banse|suscr[ií]bance|abonniere|abonnier|inscreva|inscrevam|"
                      r"iscriviti|iscrivetevi|commente|commentez|comenta|comentad|kommentier|kommentiere)\w*", re.I)
GENERIC_INTL = re.compile(r"\b(pour plus de|plus de vid[ée]os|para m[aá]s|m[aá]s v[ií]deos|f[üu]r mehr|mehr videos|per altri|altri video|"
                          r"para mais|mais v[ií]deos|ma cha[iî]ne|mi canal|meinen kanal|meu canal|il mio canale)\b", re.I)
STORY_CTA = re.compile(r"\b(subscribe|follow)\b[^.?!]*\bif you(?:'d)?\s+(?:\w+\s+){0,2}?(guessed|spotted|knew|saw|caught|noticed|called|figured|"
                       r"got it|predicted|would have|would've|could tell)\b"
                       r"|\b(comment|tell (me|us)|let (me|us) know|drop|write)\b[^.?!]*\b(which|what|who|whether|how|where|when)\b[^.?!]*"
                       r"(\b(pick|picked|guess|guessed|choose|chose|would|take|took|cross|trust|buy|spot|spotted|knew|saw|caught|noticed|try|survive|"
                       r"win|bet|keep|sign|order|open)\b|'d\b)"
                       r"|\b(comment|drop|tell (me|us))\b[^.?!]*\byour (guess|pick|answer|verdict|choice|bet|prediction)\b", re.I)
GENERIC_CTA = re.compile(r"\b(like and subscribe|like & subscribe|like,? comment,? (and|&) subscribe|subscribe (for|to) (more|the channel|my channel|our channel)|"
                         r"don'?t forget to (like|subscribe|follow|comment)|follow (me |us )?for (more|part)|hit the (like|bell|subscribe)|smash (the|that)|"
                         r"turn on (the )?notifications|link in (the )?(bio|description)|check out my|leave a (like|comment)|"
                         r"(subscribe|follow)\b[^.?!]*\bif you(?:'d)? (?:really |also |ever )?(want|wanna|like|liked|enjoy|enjoyed|love|loved|agree|"
                         r"agreed|learned|learnt|found|are new|care)|"
                         r"comment (what|how) you (think|feel)|comment (your|a|an) (?!guess|pick|answer|verdict|choice|bet|prediction)\w+)\b", re.I)
# generic only inside a CTA line ("Subscribe if you guessed it, more videos tomorrow"); in a story line they are just words
GENERIC_IN_CTA = re.compile(r"\b(more (videos|content|shorts|clips|facts|stories|like this)|(this|my|our) channel|part (two|2|ii))\b", re.I)
STOCK_CTA = re.compile(r"\b(comments? (below|down below)|down below|let (me|us) know in the comments?|in the comments? (below|section)|"
                       r"in the comment section)\b", re.I)
WRAP = re.compile(r"(^(so,? )?(next time|and that'?s (it|all)|that'?s (it|all)( for)?|in (short|summary|conclusion)|to sum (it )?up|"
                  r"now you know|there you have it|so remember|remember,|hope you)|thanks for watching|thank you for watching|see you (next|in the|soon)|"
                  r"stay tuned|and that'?s why it'?s so (crazy|interesting|amazing|cool|wild))", re.I)
POLAR = re.compile(r"\b(god|jesus|allah|religion|religious|christians?|muslims?|atheists?|democrats?|republicans?|liberals?|conservatives?|"
                   r"left or right|trump|biden|harris|election|vote|maga|woke)\b", re.I)
FILLER_END = {"guys", "everyone", "today", "though", "anyway", "anyways", "lol", "right", "okay", "ok", "yeah", "folks", "friends", "bro"}
JARGON = {"business": "shop / company / work", "finance": "money", "financial": "money", "profit": "the money it makes", "profits": "the money it makes",
          "revenue": "money coming in", "approximately": "about", "significant": "big", "significantly": "a lot", "utilize": "use",
          "utilise": "use", "leverage": "use", "optimize": "improve", "optimise": "improve", "facilitate": "help", "individuals": "people",
          "purchase": "buy", "commence": "start", "terminate": "end", "subsequently": "then", "consequently": "so", "numerous": "many",
          "demonstrate": "show", "obtain": "get", "sufficient": "enough", "assistance": "help", "additional": "more", "regarding": "about",
          "therefore": "so", "nevertheless": "still", "fundamental": "basic", "methodology": "method", "acquisition": "buying",
          "implement": "do / set up", "innovative": "new", "comprehensive": "full", "robust": "strong", "crucial": "key", "pivotal": "key",
          "essentially": "(cut it)", "basically": "(cut it)", "literally": "(cut it)", "equity": "a share", "liquidity": "cash",
          "infrastructure": "roads / pipes / power lines", "consumer": "buyer", "consumers": "buyers", "phenomenon": "thing / event"}
BANNED = ["it is important to note", "it's important to note", "it is worth noting", "it's worth noting", "some may argue", "remains to be seen",
          "in conclusion", "in today's world", "let's dive in", "buckle up", "picture this", "imagine a world", "here's the harsh truth",
          "without further ado", "you won't believe", "game-changer", "game changer", "unlock", "tapestry", "testament to", "delve",
          "at the end of the day", "moreover", "furthermore", "welcome back to the channel", "like and subscribe"]
NUMW = set("zero two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen "
           "twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion trillion dozen percent".split())
EN_COMMON = set("the a and of to is in it you that this was for on with he she they but so his her their are be at".split())
WORD = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’][A-Za-zÀ-ɏ]+)*(?:[.,]\d+)*")
ABBR = ["Mr.", "Mrs.", "Ms.", "Dr.", "St.", "Jr.", "Sr.", "vs.", "etc.", "e.g.", "i.e.", "U.S.", "U.K.", "No.", "approx."]


# ------------------------------------------------------------------ text helpers
def norm(w):
    return w.lower().replace("’", "'")


def stem(w):
    w = norm(w)
    w = re.sub(r"'s$", "", w)
    for suf in ("ings", "ing", "edly", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def same_word(a, b):
    """'hole' ~ 'holes', 'keeper' ~ 'goalkeeper', 'warship' ~ 'ship' (substring match only for 4+ letters)"""
    sa, sb = stem(a), stem(b)
    if sa == sb:
        return True
    short, long_ = sorted((sa, sb), key=len)
    return len(short) >= 4 and short in long_


def sentences(text):
    """one sentence per item; lines are separate sentences (the Script Reaper writes one per line), paragraphs are split on . ! ?"""
    out = []
    lines = [l.strip() for l in text.replace("\r", "").split("\n") if l.strip()]
    numbered = sum(1 for l in lines if re.match(r"^\d{1,2}[.)]\s+\D", l))
    for line in lines:
        if numbered >= max(3, len(lines) * 0.6):
            line = re.sub(r"^\d{1,2}[.)]\s+", "", line)
        for i, a in enumerate(ABBR):
            line = line.replace(a, a.replace(".", "․"))      # one-dot leader: not a sentence end
        for s in re.split(r"(?<=[.!?…])[\"'”’)]*\s+", line):
            s = s.replace("․", ".").strip()
            if WORD.search(s):
                out.append(s)
    return out


def words_of(s):
    out = []
    for w in WORD.findall(s):
        out += [p for p in re.split(r"-", w) if p] if "-" in w else [w]
    return out


def syllables(w):
    w = norm(w)
    if re.fullmatch(r"[\d.,]+", w):
        return min(len(re.sub(r"\D", "", w)), 4)
    w = re.sub(r"[^a-z]", "", w)
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|[^laeiouy]ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def fk_grade(sents):
    ws = [w for s in sents for w in words_of(s)]
    if not ws or not sents:
        return 0.0
    syl = sum(syllables(w) for w in ws)
    return round(0.39 * len(ws) / len(sents) + 11.8 * syl / len(ws) - 15.59, 1)


def short(s, n=110):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 3] + "..."


# ------------------------------------------------------------------ sources
def _j(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def _strip_hash(text):
    """script.txt: lines starting with # are notes / the topic, never spoken"""
    keep, notes = [], []
    for l in text.replace("\r", "").split("\n"):
        (notes if l.lstrip().startswith("#") else keep).append(l)
    return "\n".join(keep).strip(), [n.lstrip("# ").strip() for n in notes]


def _reaper_parts(md):
    """a Script Reaper shorts answer -> narration + title / idea / format / seconds / beats"""
    from studio.scripter import narration
    info = {"text": narration(md)}
    m = re.search(r"^#\s+(.+)$", md, re.M)
    info["title"] = m.group(1).strip() if m else None
    m = re.search(r"^IDEA:\s*(.+)$", md, re.M)
    info["idea"] = m.group(1).strip() if m else ""
    m = re.search(r"FORMAT:\s*([a-z0-9]+)", md, re.I)
    info["fmt"] = m.group(1).lower() if m else None
    m = re.search(r"LENGTH:\s*(\d+(?:\.\d+)?)\s*s\b", md, re.I)
    info["seconds"] = float(m.group(1)) if m else None
    b = re.search(r"##\s*BEATS\s*\n(.*?)(?:\n##\s|\Z)", md, re.S)
    beats = {}
    if b:
        for line in b.group(1).splitlines():
            mm = re.search(r"([A-Za-z][A-Za-z0-9 ()/-]*?)\s*[|:=-]+\s*(?:starts? (?:at )?)?(\d{1,3})\s*%", line)
            if mm:
                beats[mm.group(1).strip().lower()] = int(mm.group(2))
    info["beats"] = beats
    return info


def _fmt_from_project(pd):
    sj = _j(os.path.join(pd, "shorts.json"), {}) or {}
    if sj.get("format"):
        return ALIASES.get(sj["format"], sj["format"])
    sc = _j(os.path.join(pd, "scene.json"), {}) or {}
    if "actors" in sc or "cams" in sc:
        return "3d"
    if "beats" in sc:
        return "stickman"
    return None


def _proj_files(pd, name):
    """projects/<slug>/<name>, then the parent request's (projects/<slug>_2 -> projects/<slug>/<name>)"""
    return (os.path.join(pd, name), os.path.join(os.path.dirname(pd), re.sub(r"_\d+$", "", os.path.basename(pd)), name))


def _target_file(pd):
    """projects/<slug>/target.json (written by `scripter to-video`): {"seconds", "seconds_from", "format", ...} or {}"""
    for p in _proj_files(pd, "target.json"):
        t = _j(p, {}) or {}
        if t.get("seconds"):
            return t
    return {}


def _target_line(notes):
    """the "# target: 40 s | format: list | from: ..." line of a script.txt -> (seconds, format, source)"""
    for n in notes or []:
        m = re.match(r"target:\s*(\d+(?:\.\d+)?)\s*s\b(.*)$", n, re.I)
        if m:
            f = re.search(r"format:\s*([a-z0-9]+)", m.group(2), re.I)
            src = re.search(r"from:\s*(.+)$", m.group(2), re.I)
            return float(m.group(1)), (f.group(1).lower() if f else None), (src.group(1).strip() if src else "the script's target line")
    return None, None, None


def _job_seconds(pd):
    """a Shorts Studio request's seconds - ONLY when the member (or the Script Reaper) set them. The page saves 30 when the field is
    left alone (app/server.py), which is not a niche measurement: that case returns (None, "page default")."""
    for p in _proj_files(pd, "job.json"):
        o = (_j(p, {}) or {}).get("options") or {}
        s = o.get("seconds")
        if s in (None, "", "auto"):
            continue
        try:
            s = float(s)
        except (TypeError, ValueError):
            continue
        if o.get("seconds_set") or o.get("seconds_from") or "Script Reaper script" in str(o.get("notes") or ""):
            return s, o.get("seconds_from") or "the Shorts Studio request (seconds set by the member)"
        if s != PAGE_DEFAULT_SECONDS:
            return s, "the Shorts Studio request (job.json seconds, typed by the member)"
        return None, "page default"
    return None, None


def _voice_timing(pd, n_words):
    """(voiced seconds, end of sentence 1 in s) from words.json when it belongs to this script (word count within 15 %)"""
    wj = _j(os.path.join(pd, "words.json"), {}) or {}
    ws = wj if isinstance(wj, list) else (wj.get("words") or [])           # shorts: {"words": [...]}, 3D / stickman: [...]
    ws = [w for w in ws if isinstance(w, dict) and {"w", "s", "e"} <= set(w)]
    if not ws or abs(len(ws) - n_words) > max(3, 0.15 * n_words):
        return None, None
    span = ws[-1]["e"] - ws[0]["s"]
    hook = next((w["e"] for w in ws if w["w"][-1:] in ".?!"), None)
    return (round(span, 2) if span > 0 else None), (round(hook - ws[0]["s"], 2) if hook else None)


def load(src):
    """-> dict(text, title, topic, idea, fmt, seconds, seconds_from, beats, voice_s, hook_s, where, notes)"""
    info = {"title": None, "topic": None, "idea": None, "fmt": None, "seconds": None, "seconds_from": None, "beats": {}, "pd": None,
            "notes": []}
    hash_notes = []
    lab = os.path.join(ROOT, "script_lab", "scripts", src, "script.md")
    pd = os.path.join(ROOT, "projects", src)
    if os.path.isfile(src):
        raw = open(src, encoding="utf-8", errors="replace").read()
        info["where"] = src
        if src.lower().endswith(".json"):
            info["text"] = ((_j(src, {}) or {}).get("voice") or {}).get("text") or ""
            info["pd"] = os.path.dirname(os.path.abspath(src)); info["fmt"] = _fmt_from_project(info["pd"])
        elif re.search(r"^##\s*SCRIPT\s*$", raw, re.M):
            info.update(_reaper_parts(raw)); info["seconds_from"] = "the script's LENGTH line" if info.get("seconds") else None
        else:
            info["text"], notes = _strip_hash(raw)
            hash_notes = notes
            info["topic"] = notes[0] if notes else None
            d = os.path.dirname(os.path.abspath(src))
            if os.path.exists(os.path.join(d, "shorts.json")) or os.path.exists(os.path.join(d, "words.json")):
                info["pd"] = d; info["fmt"] = _fmt_from_project(d)
    elif os.path.isfile(lab):
        info.update(_reaper_parts(open(lab, encoding="utf-8").read())); info["where"] = os.path.relpath(lab, ROOT)
        m = _j(os.path.join(os.path.dirname(lab), "meta.json"), {}) or {}
        info["title"] = m.get("title") or info["title"]; info["topic"] = m.get("topic")
        info["fmt"] = m.get("format") or info.get("fmt")
        if m.get("seconds"):
            info["seconds"] = float(m["seconds"]); info["seconds_from"] = (m.get("length") or {}).get("source") or "the Script Reaper target"
        elif info.get("seconds"):
            info["seconds_from"] = "the script's LENGTH line"
    elif os.path.isdir(pd):
        info["pd"] = pd; info["fmt"] = _fmt_from_project(pd)
        if os.path.exists(os.path.join(pd, "script.txt")):
            info["text"], notes = _strip_hash(open(os.path.join(pd, "script.txt"), encoding="utf-8", errors="replace").read())
            hash_notes = notes
            info["topic"] = notes[0] if notes else None; info["where"] = f"projects/{src}/script.txt"
        else:
            info["text"] = ((_j(os.path.join(pd, "scene.json"), {}) or {}).get("voice") or {}).get("text") or ""
            info["where"] = f"projects/{src}/scene.json"
        info["topic"] = info["topic"] or (_j(os.path.join(pd, "shorts.json"), {}) or {}).get("topic") or None
    else:
        raise SystemExit(f"[shortslint] not a file, project (projects/{src}) or Script Reaper script (script_lab/scripts/{src}): {src}")
    if info["topic"] and re.match(r"target:\s*\d", info["topic"], re.I):
        info["topic"] = None
    # the measured target handed over by the Script Reaper (target.json / "# target:" line) beats the page's job.json and the voice
    t_s, t_fmt, t_from = _target_line(hash_notes)
    tj = _target_file(info["pd"]) if info["pd"] else {}
    if not t_s and tj:
        t_s, t_fmt, t_from = float(tj["seconds"]), tj.get("format"), tj.get("seconds_from") or "target.json (the Script Reaper target)"
    sj = (_j(os.path.join(info["pd"], "shorts.json"), {}) or {}) if info["pd"] else {}
    if not t_s and isinstance(sj, dict) and sj.get("target_s"):   # the shorts engine's measured target (`studio.shorts length`)
        try:
            t_s, t_from = float(sj["target_s"]), sj.get("target_from") or "shorts.json target_s"
        except (TypeError, ValueError):
            pass
    if t_fmt and t_fmt in FORMATS + tuple(ALIASES) and (not info["fmt"] or info["fmt"] == "fact"):
        info["fmt"] = t_fmt                               # shorts.json says "fact" (the engine) for story / list / explainer scripts
    if t_s and not info["seconds"]:
        info["seconds"], info["seconds_from"] = t_s, t_from
    if info["pd"] and not info["seconds"]:
        info["seconds"], info["seconds_from"] = _job_seconds(info["pd"])
        if info["seconds_from"] == "page default":
            info["seconds_from"] = None
            info["notes"].append(f"job.json seconds = {PAGE_DEFAULT_SECONDS} = the Shorts Studio page default, not the niche's measured "
                                 "length: ignored (the voice-over / --seconds decide)")
    n = sum(len(words_of(s)) for s in sentences(info.get("text") or ""))
    info["voice_s"], info["hook_s"] = _voice_timing(info["pd"], n) if info["pd"] else (None, None)
    return info


# ------------------------------------------------------------------ the checks
def lint(text, fmt="fact", seconds=None, seconds_from=None, title=None, topic=None, idea=None, beats=None, wps=None,
         voice_s=None, hook_s=None, notes=None):
    """-> {"checks": [{"status", "check", "msg", "line"}], "pass", "warn", "fail", ...}"""
    raw_fmt = (fmt or "fact").lower()
    fmt = ALIASES.get(raw_fmt, raw_fmt)
    if fmt not in FORMATS:
        fmt = "fact"
    W = float(wps or WPS[fmt])
    R = []
    add = lambda st, name, msg, line=None: R.append({"status": st, "check": name, "msg": msg, "line": line})
    S = sentences(text or "")
    if not S:
        add("FAIL", "script", "no spoken text found (lines starting with # are notes)")
        return _summary(R, fmt, seconds, 0, S)
    SW = [words_of(s) for s in S]
    allw = [w for ws in SW for w in ws]
    n = len(allw)
    starts, k = [], 0
    for ws in SW:
        starts.append(k); k += len(ws)
    pct = lambda i: round(100.0 * i / max(n, 1))
    english = sum(1 for w in allw if norm(w) in EN_COMMON) / max(n, 1) >= 0.10
    silent = fmt == "silent"
    T = float(seconds) if seconds else None
    est_s = n / W

    # 2. length / pace
    lo_f, lo_w, hi_w, hi_f = PACE[fmt]
    basis = T or voice_s
    if basis:
        r = n / basis
        src = f"target {T:.0f} s ({seconds_from or 'given'})" if T else f"the voice-over ({voice_s:.1f} s)"
        tgt = f"; aim {round(basis * W)} words at {W} w/s" if T else ""
        st = "FAIL" if (r < lo_f or r > hi_f) else ("WARN" if (r < lo_w or r > hi_w) else "PASS")
        unit = "on-screen words/s" if silent else "w/s"
        add(st, "length", f"{n} words / {basis:.1f} s = {r:.2f} {unit} ({src}{tgt}; range {lo_f:g}-{hi_f:g}, best {lo_w:g}-{hi_w:g})")
        if T and voice_s and abs(voice_s - T) > max(3, 0.15 * T):
            add("WARN", "length", f"the voice-over runs {voice_s:.1f} s but the target is {T:.0f} s: cut or add words, never change the voice speed")
    else:
        add("WARN", "length", f"no target length: {n} words = about {est_s:.0f} s at {W} w/s; pass --seconds <the niche's measured length> "
                              f"(format default only when nothing was measured: {default_seconds(raw_fmt)} s)")
    for nt in notes or []:
        add("WARN", "length", nt)
    dur = basis or est_s
    sec_of = lambda nwords: nwords * dur / max(n, 1)

    # 3 + 4. topic fast, hook size
    hook = S[0]; hw = SW[0]
    first6 = allw[:6]
    if OPENER.search(hook):
        add("FAIL", "topic fast", "the script opens on a greeting / filler: start on the subject", hook)
    elif english:
        cand = [w for w in first6 if norm(w) not in STOP and not re.fullmatch(r"[\d.,]+", w) and len(w) > 2]
        tw = [w for w in words_of(f"{title or ''} {topic or ''}") if norm(w) not in STOP and len(w) > 2]
        later = allw[6:]
        hit = next((w for w in cand if any(same_word(w, t) for t in tw)), None)
        proper = next((w for i, w in enumerate(first6) if i > 0 and w[:1].isupper() and norm(w) not in STOP and w not in ("I",)), None)
        rec = next((w for w in cand if sum(1 for x in later if same_word(w, x)) >= 1), None)
        if not cand and not proper:
            add("FAIL", "topic fast", "no subject word in the first 6 words", " ".join(first6))
        elif hit or proper or rec:
            why = f"'{hit}' matches the title / topic" if hit else (f"'{proper}' (a name)" if proper else f"'{rec}' comes back later")
            add("PASS", "topic fast", f"subject in the first 6 words: {why}", " ".join(first6))
        else:
            add("WARN", "topic fast", "cannot confirm the subject in the first 6 words (no word of the title, no name, nothing repeated later)",
                " ".join(first6))
    else:
        add("PASS" if not OPENER.search(hook) else "FAIL", "topic fast", "non-English script: only the opener was checked", " ".join(first6))
    if silent:
        hn = len(hw)
        add("PASS" if 6 <= hn <= 14 else ("WARN" if hn <= 20 else "FAIL"), "header", f"header line {hn} words (6-14)", hook)
    else:
        # checklist item 4 is not a must-pass item: a WARN (research: experts 4a.3 warn above ~10 words / 3 s; the scripts study allows
        # 6-14 words when the hook carries its own contrast). Greetings at the start already FAIL "topic fast" (item 3).
        hn = len(hw); hs = hook_s if hook_s is not None else hn / W
        how = "voice" if hook_s is not None else f"est. at {W} w/s"
        st = "WARN" if (hn > 10 or hn < 4 or HOOK_BAN.search(hook) or (hook_s is not None and hook_s > 3.0)) else "PASS"
        ban = " - banned phrase: " + HOOK_BAN.search(hook).group(0) if HOOK_BAN.search(hook) else ""
        big = " - over 14 words: split it into two sentences" if hn > 14 else ""
        add(st, "hook size", f"sentence 1 = {hn} words, {hs:.1f} s ({how}); aim 6-10 words (14 only with its own contrast), about 3 s"
                             f"{ban}{big}", hook)

    turns_open = [starts[i] for i, s in enumerate(S) if i > 0 and TURN_OPEN.search(s.strip("\"'“ "))]
    turns_mid = []
    for i, s in enumerate(S):
        m = TURN_MID.search(s)
        if m and not (i > 0 and TURN_OPEN.search(s.strip("\"'“ "))):
            turns_mid.append(starts[i] + len(words_of(s[:m.start()])))
    turns = sorted(set(turns_open + turns_mid))
    tp = [pct(t) for t in turns]

    # 7. support by 25 %
    if english and not silent:
        upto = max(1, int(0.30 * n))
        seg = []
        for i, s in enumerate(S[1:], 1):
            if starts[i] >= upto:
                break
            seg.append(s)
        if fmt == "list":
            ok = bool(re.search(r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten)\b", hook, re.I))
            add("PASS" if ok else "WARN", "support", "the hook promises the count" if ok else "a list hook should promise the count ('Three signs...')", hook)
        elif seg and any(SUPPORT.search(s) for s in seg):
            s = next(s for s in seg if SUPPORT.search(s))
            add("PASS", "support", f"supporting line by {pct(starts[S.index(s)])} %", s)
        elif SUPPORT.search(hook):
            add("PASS", "support", "the hook carries its own contrast / stakes", hook)
        else:
            add("WARN", "support", "no supporting line by 25 % (reject the viewer's guess / the common belief, or set the stakes)",
                S[1] if len(S) > 1 else hook)

    # 8. turn 1, 9. turn 2 + longest stretch
    if english and not silent:
        inr = [t for t in turns if 25 <= pct(t) <= 55]
        if inr:
            i = max(j for j in range(len(S)) if starts[j] <= inr[0])
            add("PASS", "turn 1", f"turn at {pct(inr[0])} % (25-55)", S[i])
        elif turns:
            i = max(j for j in range(len(S)) if starts[j] <= turns[0])
            add("WARN", "turn 1", f"turns at {', '.join(f'{p} %' for p in tp)} - none at 25-55 %: move the main 'But...' there", S[i])
        else:
            add("WARN", "turn 1", "no turn at all ('But / Except / The catch / Until / Instead'): add one at 25-55 %")
        if dur > 30:
            t2 = [t for t in turns if 57 <= pct(t) <= 78]
            add("PASS" if t2 else "WARN", "turn 2", f"over 30 s: second turn at {pct(t2[0])} %" if t2 else
                f"over 30 s ({dur:.0f} s) and no second turn at 60-75 %")
        marks = sorted(set([0, n] + [starts[i] for i, s in enumerate(S) if i > 0 and s.rstrip().endswith("?")] +
                           [starts[i] + len(words_of(s[:m.start()])) for i, s in enumerate(S) for m in TURN_ANY.finditer(s)]))
        gap, at = max(((b - a, a) for a, b in zip(marks, marks[1:])), default=(0, 0))
        gs = sec_of(gap)
        i = max(j for j in range(len(S)) if starts[j] <= at)
        add("PASS" if gs <= 10 else "WARN", "stretch", f"longest stretch without a turn or question: {gs:.1f} s ({pct(at)}-{pct(at + gap)} %, max 10 s)",
            S[i] if gs > 10 else None)

    # 10. late answer
    cta_line = lambda s: bool(CTA_WORD.search(s.replace("’", "'"))) or bool(STORY_CTA.search(s.replace("’", "'"))) or bool(CTA_INTL.search(s))
    rev = None
    for key in ("reveal", "payoff", "answer", "climax", "result"):
        if key in (beats or {}):
            rev = beats[key]; break
    early = _early_answer(S, SW, starts, n, hook, title, topic) if english and not silent else None
    if early:
        j, why_q, shared = early
        msg = (f"sentence {j + 1} at {pct(starts[j])} % already answers the hook ({', '.join(shared[:4])} + "
               f"'{ANSWER.search(S[j]).group(0)}'): hold the answer until after 70 %")
        if rev is not None:
            add("WARN", "early answer", f"BEATS says the reveal starts at {rev} %, but " + msg, S[j])
        else:
            add("FAIL" if why_q else "WARN", "early answer", msg + ("" if why_q else " (the hook is not a why / how question: check by hand)"), S[j])
    if rev is not None:
        add("FAIL" if rev < 70 else "PASS", "late answer", f"BEATS: reveal starts at {rev} % (after 70 %)")
    elif not silent:
        pay_i = next((i for i in range(len(S) - 1, -1, -1) if not S[i].rstrip().endswith("?") and not cta_line(S[i])), len(S) - 1)
        p = pct(starts[pay_i])
        st = "PASS" if p >= 70 else ("FAIL" if len(S) >= 5 else "WARN")
        add(st, "late answer", f"payoff sentence starts at {p} % (after 70 %)", S[pay_i])
        if english and pay_i > 0:
            hook_ws = {stem(w) for w in hw} | {stem(w) for w in words_of(f"{title or ''} {topic or ''}")}
            key = [w for w in SW[pay_i] if len(w) >= 5 and norm(w) not in STOP and stem(w) not in hook_ws and not w[:1].isdigit()]
            early = []
            for w in key:
                for j in range(1, pay_i):
                    if starts[j] + len(SW[j]) <= 0.7 * n and any(same_word(w, x) for x in SW[j]):
                        early.append((w, pct(starts[j]), S[j])); break
            if len(early) >= 2:
                add("WARN", "answer leak", "payoff words already said before 70 %: " + ", ".join(f"'{w}' at {p} %" for w, p, _ in early[:4]),
                    early[0][2])

    # 11 + 20. clean end, CTA (owner's decision: ONE call to action at most, tied to the story, as the last line)
    last = S[-1]
    lw = words_of(last)
    ln = last.replace("’", "'")
    ctas = [i for i, s in enumerate(S) if cta_line(s)]
    example = "('Subscribe if you guessed it before the end', 'Comment which one you'd pick')"
    if not english:
        if (CTA_INTL.search(ln) or CTA_WORD.search(ln)) and (GENERIC_INTL.search(ln) or GENERIC_CTA.search(ln)):
            add("FAIL", "clean end", "generic CTA in the last line (more videos / the channel) - only ONE call to action tied to the story "
                                     "is allowed " + example, last)
        elif POLAR.search(ln):
            add("FAIL", "clean end", "religion / politics bait in the closing line", last)
        else:
            add("WARN", "clean end", "non-English script: read the last line by hand - the payoff, a loop bridge, one question or ONE "
                                     "story-tied CTA; no recap, no thanks, no generic subscribe", last)
    elif GENERIC_CTA.search(ln) or (cta_line(last) and GENERIC_IN_CTA.search(ln)):
        add("FAIL", "clean end", "generic CTA in the last line - only ONE call to action tied to the story is allowed " + example, last)
    elif (CTA_WORD.search(ln) or STOCK_CTA.search(ln)) and not STORY_CTA.search(ln):
        add("FAIL", "clean end", "a CTA that is not tied to the story - name what the viewer guessed / spotted / would pick " + example, last)
    elif WRAP.search(last):
        add("FAIL", "clean end", "the last line is a wrap-up / recap / thanks: end on the payoff, a loop bridge or one question", last)
    elif (last.rstrip().endswith("?") or cta_line(last)) and POLAR.search(last):
        add("FAIL", "clean end", "religion / politics bait in the closing line", last)
    elif STORY_CTA.search(ln) and STOCK_CTA.search(ln):
        add("WARN", "clean end", f"ONE story-tied CTA, but drop the stock words '{STOCK_CTA.search(ln).group(0)}' "
                                 "('Comment which one you'd pick')", last)
    elif STORY_CTA.search(ln):
        add("PASS", "clean end", "ends on ONE story-tied CTA", last)
    elif last.rstrip().endswith("?"):
        q = len(lw)
        add("PASS" if 3 <= q <= 8 else "WARN", "clean end", f"ends on a question of {q} words (3-8)", last)
    else:
        add("PASS", "clean end", "ends on a statement (payoff / loop bridge)", last)
    if len(ctas) > 1:
        add("FAIL", "cta", f"{len(ctas)} CTA lines - one at most, as the last line", S[ctas[0]])
    elif ctas and ctas[0] != len(S) - 1:
        add("FAIL", "cta", "the CTA is not the last line: move it to the end (or cut it)", S[ctas[0]])
    elif ctas and len(S) >= 2 and S[-2].rstrip().endswith("?"):
        add("FAIL", "cta", "two asks after the payoff (a closing question, then a CTA) - keep ONE: the question or the CTA", S[-2])
    elif ctas and not english:
        add("WARN", "cta", "one CTA, last line (non-English: check by hand that it is tied to the story)", S[ctas[0]])
    else:
        add("PASS", "cta", "no CTA" if not ctas else "one CTA, last line")

    # 12. loop read + clean last word
    lastword = norm(lw[-1]) if lw else ""
    trailing = last.rstrip().endswith(("...", "…"))
    st = "WARN" if (lastword in FILLER_END or trailing) else "PASS"
    add(st, "loop", f"loop read: \"...{' '.join(lw[-6:])}\" | \"{' '.join(allw[:6])}...\"" +
        (" - filler last word" if lastword in FILLER_END else "") + (" - trailing '...'" if trailing else ""))

    # 13. progress
    if english:
        andthen = len(re.findall(r"\band then\b", text, re.I))
        thens = sum(1 for s in S if re.match(r"^(and )?then\b", s, re.I))
        conn = len(re.findall(r"\b(but|so|because|until|except|which means|instead|therefore)\b", text, re.I))
        dup = [s for i, s in enumerate(S) if any(re.sub(r"\W+", " ", s.lower()) == re.sub(r"\W+", " ", t.lower()) for t in S[:i])]
        bad = andthen >= 2 or (andthen and andthen >= conn) or thens >= 3 or dup
        add("WARN" if bad else "PASS", "progress", f"'and then' x{andthen}, sentences opening on 'then' x{thens}, but/so/because x{conn}" +
            (f", repeated line: {short(dup[0], 60)}" if dup else ""))

    # 14. numbers
    toks = [norm(w) for w in allw]
    mentions, run = [], False
    for i, w in enumerate(toks):
        isnum = bool(re.fullmatch(r"[\d.,]+", w)) or w in NUMW or (run and w in ("and", "a", "point"))
        if isnum and not run:
            mentions.append(i)
        run = isnum
    digits = [w for w in allw if re.search(r"\d", w) and not re.fullmatch(r"1[0-9]{3}|20[0-9]{2}", w)]
    st = "WARN" if len(mentions) > 3 or digits else "PASS"
    add(st, "numbers", f"{len(mentions)} number mention(s) (1-2 best)" + (f"; write as spoken: {', '.join(digits[:4])}" if digits else ""))

    # 15. rhythm
    if not silent:
        L = [len(w) for w in SW]
        avg = statistics.mean(L)
        long_ = [S[i] for i, l in enumerate(L) if l > 22]
        punch = any(2 <= l <= 5 for l in L)
        same3 = next((i for i in range(len(L) - 2) if max(L[i:i + 3]) - min(L[i:i + 3]) <= 2), None)
        ra, rb = RHYTHM.get(fmt, (8, 14))
        issues = ([] if ra <= avg <= rb else [f"average {avg:.1f} words ({ra}-{rb})"]) + ([f"{len(long_)} sentence(s) over 22 words"] if long_ else []) + \
                 ([] if punch else ["no 2-5-word punch"]) + ([f"3 sentences of the same length from sentence {same3 + 1}"] if same3 is not None and len(L) >= 5 else [])
        add("WARN" if issues else "PASS", "rhythm", "; ".join(issues) or f"average {avg:.1f} words, longest {max(L)}, punch line present",
            long_[0] if long_ else (S[same3] if same3 is not None and len(L) >= 5 else None))

    # 16. plain words: grade + jargon + banned phrases
    if english and not silent:
        g = fk_grade(S)
        hard = sorted({w for w in allw if syllables(w) >= 4 and norm(w) not in STOP and not w[:1].isdigit()}, key=lambda w: -syllables(w))[:4]
        add("PASS" if g <= 5 else "WARN", "grade", f"reading grade {g} (5 or lower)" + (f"; long words: {', '.join(hard)}" if g > 5 and hard else ""))
    jar = [(w, JARGON[norm(w)]) for w in dict.fromkeys(allw) if norm(w) in JARGON]
    low = (text or "").lower().replace("’", "'")
    ban = [b for b in BANNED if b in low]
    if english:
        add("WARN" if jar or ban else "PASS", "jargon", (", ".join(f"{w} -> {r}" for w, r in jar[:6]) + ("; " if jar and ban else "") +
                                                         (("banned: " + ", ".join(ban[:4])) if ban else "")) or "no jargon / banned phrase")

    # 21. TTS-ready
    sym = sorted(set(re.findall(r"[\[\]{}<>*#@&%$/\\|~^_=+]", text or "")))
    emo = re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", text or "")
    abbr = re.findall(r"\b(?:e\.g\.|i\.e\.|etc\.|approx\.|vs\.?)(?=\s|$)", text or "", re.I)
    names = [w for i, w in enumerate(allw) if (re.search(r"[À-ɏ]", w) or (len(w) >= 2 and w.isupper() and w not in ("I", "OK", "TV")))]
    issues = ([f"symbols {' '.join(sym)}"] if sym else []) + (["emojis"] if emo else []) + ([f"abbreviations {', '.join(abbr[:3])}"] if abbr else [])
    add("WARN" if issues else "PASS", "tts-ready", ("; ".join(issues) + " - write them as spoken") if issues else
        "voice-ready" + (f"; check pronunciation: {', '.join(list(dict.fromkeys(names))[:5])}" if names else ""))

    # 22. title, 1. idea
    if title:
        tw = [w for w in words_of(title) if norm(w) not in STOP]
        ok40 = any(same_word(w, x) for w in words_of(title[:40]) if norm(w) not in STOP for x in hw)
        st = "WARN" if len(title) > 60 or not ok40 else "PASS"
        add(st, "title", f"{len(title)} characters (60 max)" + ("" if ok40 else "; no hook word in its first 40 characters"), title)
    if idea is not None:
        iw = len(words_of(idea))
        add("PASS" if 0 < iw <= 15 else "WARN", "idea", f"IDEA line {iw} words (15 max)" if iw else "no IDEA line", idea or None)
    if not english:
        add("WARN", "language", "non-English script: support / turns / early answer / grade / jargon checks skipped and the CTA words are "
                                "a short list - read them by hand")
    return _summary(R, fmt, T, n, S, W)


ANSWER = re.compile(r"\b(because|that'?s why|that is why|which is why|this is why|the (real )?reason (is|was|why)|it'?s called|"
                    r"it is called|the answer (is|was))\b", re.I)
NOT_ANSWER = re.compile(r"\b(not|n't|never|isn't|wasn't|aren't)\s+(just |only |really )?because\b", re.I)
WHY_Q = re.compile(r"^(why|how|what makes|what happens|what's the reason|how come)\b", re.I)


def _early_answer(S, SW, starts, n, hook, title, topic):
    """(sentence index, hook is a why / how question, shared words) of the first sentence before 70 % of the words that ANSWERS the hook:
    an answer marker (because / that's why / it's called / the reason is ...; "not because" rejects a guess, it doesn't count) and at
    least half (min 2) of the hook question's content words. None when no sentence does."""
    qs = []
    for q in (hook, title, topic):
        q = (q or "").strip()
        if q and (q.endswith("?") or WHY_Q.search(q)):
            qs.append(q)
    if not qs:
        qs = [hook]
    for i in range(1, len(S)):
        if starts[i] + len(SW[i]) > 0.7 * n:
            break
        s = S[i].replace("’", "'")
        if not ANSWER.search(s) or NOT_ANSWER.search(s):
            continue
        for q in qs:
            qw = list(dict.fromkeys(stem(w) for w in words_of(q) if norm(w) not in STOP and len(w) > 2 and not w[:1].isdigit()))
            if len(qw) < 2:
                continue
            shared = [w for w in qw if any(same_word(w, x) for x in SW[i])]
            if len(shared) >= max(2, (len(qw) + 1) // 2):
                return i, bool(WHY_Q.search(q)), shared
    return None


def _summary(R, fmt, T, n, S, W=None):
    c = {k: sum(1 for r in R if r["status"] == k) for k in ("PASS", "WARN", "FAIL")}
    return {"checks": R, "pass": c["PASS"], "warn": c["WARN"], "fail": c["FAIL"], "format": fmt, "seconds": T, "words": n,
            "sentences": len(S), "wps": W}


def report(res, where=""):
    L = [f"shortslint {where}  format {res['format']}, {res['words']} words, {res['sentences']} sentences"
         + (f", target {res['seconds']:.0f} s" if res.get("seconds") else "")]
    for r in res["checks"]:
        L.append(f"{r['status']:<5} {r['check']:<12} {r['msg']}")
        if r.get("line"):
            L.append(f"{'':18}> {short(r['line'])}")
    verdict = "fix the FAIL lines before `voice`" if res["fail"] else ("ready for `voice` (read the WARN lines)" if res["warn"] else "ready for `voice`")
    L.append(f"RESULT: {res['pass']} PASS, {res['warn']} WARN, {res['fail']} FAIL -> {verdict}")
    return "\n".join(L)


def run(src, fmt=None, seconds=None, title=None, topic=None, wps=None):
    info = load(src)
    fmt = fmt or info.get("fmt") or "fact"
    secs = seconds or info.get("seconds")
    sfrom = "--seconds" if seconds else info.get("seconds_from")
    res = lint(info.get("text") or "", fmt, secs, sfrom, title or info.get("title"), topic or info.get("topic"), info.get("idea"),
               info.get("beats"), wps, info.get("voice_s"), info.get("hook_s"), notes=None if seconds else info.get("notes"))
    res["where"] = info.get("where") or src
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m studio.shortslint", description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("src", help="script.txt / any text file, a project slug, or a Script Reaper script id")
    ap.add_argument("--seconds", type=float, default=None, help="target length (the niche's measured length)")
    ap.add_argument("--format", default=None, choices=list(FORMATS) + list(ALIASES))
    ap.add_argument("--title", default=None); ap.add_argument("--topic", default=None)
    ap.add_argument("--wps", type=float, default=None, help="the voice's words per second (default per format)")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    res = run(o.src, o.format, o.seconds, o.title, o.topic, o.wps)
    print(json.dumps(res, ensure_ascii=False, indent=1) if o.json else report(res, res["where"]))
    return 1 if res["fail"] else 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
