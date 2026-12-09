# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LINE KINDS (Reaper Intelligence 2a, 2026-11-23) - what one line of a voice-over says. ONE classifier for both sides: the niche's
captions (studio/nichestudy.py - on which kinds of lines the niche's best videos put a graphic) AND the member's script (the composer,
2b - which animations this script needs), so a measured habit and the script it is applied to are read the same way. No network,
nothing heavy at import: the gazetteer and the planner's number words load on the first call.

  kinds(text, lang=None) -> a set of the line kinds below. lang = the line's language (vlang.video_lang's code for our script, the
      caption track's for theirs): None / "en..." = English; any other (also "" - vlang's "not English, unknown") gives numbers,
      dates and places only.
      numbers      digits (a year 1500-2039 alone is a date, "the 1940s" too), $ / € / £ / %, percent, dollars, euros,
                   hundred / thousand / million / billion / trillion, number words of 2 and more (plan_gemini.spoken_numbers' own
                   reading: "forty-five thousand" - "one" alone is no number line)
      places       a country, state / province or town of subjectpool.gazetteer() - never its everyday town names (Reading, Nice,
                   Mobile, March) nor the namesakes it skips (Georgia, Jordan, Turkey) - or a country word of plan_gemini._COUNTRY
                   (France, British, UK), as whole words
      dates        a year (subjectpool.years' rule), "the 1940s" / "the '40s" / "the forties", a century, a month with a day or a year
      quotes       3+ words inside quotation marks, said / says / wrote / told / quote / declared, "according to", "in his words"
      comparisons  than / versus / vs, compared to / with, twice, "3 times bigger", unlike, "as big as"
      documents    letter, report, memo, document, file, record, newspaper, headline, article, court, lawsuit, contract, email,
                   tweet, post, telegram, diary, receipt (+ their plurals; "post-war" is no post)
      lists        "number one", first / second / third as list words ("First, ..."; firstly / lastly), "top 10", "#3", "reason 2"
  spans(cues, target_s=5.0) -> [{"s", "e", "text"}]   caption cues merged into spans of about target_s seconds (the member's
      median sentence length): YouTube's auto-captions are 1-3 s fragments without punctuation - classified as spans, never cue by
      cue (a cue is far shorter than the member's sentences: P(graphic | line kind) per cue would be applied to whole sentences)
  ANIM         line kind -> the animation kinds that show it (studio/animkinds.py KINDS)
  LABEL_KIND   every graphic label of the Channel Analyzer (studio/reapchannel.py GRAPHIC_P) -> ONE animation kind
  NEVER_PICK   labels counted as "other": never a reason to pick an animation (a logo, an end screen, a character card, a 3D render)

Check: python tools/linekinds_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import math, re, statistics, sys, threading

KINDS = ("numbers", "places", "dates", "quotes", "comparisons", "documents", "lists")
ANIM = {"numbers": ("numbers", "charts"), "places": ("maps",), "dates": ("timelines",), "quotes": ("quotes",),
        "comparisons": ("compare", "charts"), "documents": ("documents",), "lists": ("titles",)}
NEVER_PICK = ("logo card", "end screen", "character card", "3d render")
LABEL_KIND = {"map": "maps", "route map": "maps", "globe": "maps",
              "big number": "numbers",
              "chart": "charts", "infographic": "charts",
              "timeline": "timelines", "date card": "timelines",
              "quote card": "quotes",
              "split screen": "compare",
              "document": "documents", "newspaper": "documents", "screenshot": "documents",
              "framed photos": "photos", "portrait card": "photos", "photo collage": "photos", "framed inset": "photos",
              "title card": "titles", "text on black": "titles", "headline over picture": "titles", "checklist": "titles",
              "lower third": "labels",
              "diagram": "callouts", "crossed-out icons": "callouts",
              **{lab: "other" for lab in NEVER_PICK}}
SPAN_S = 5.0                    # s: a span's length when the member's median sentence length is not known
SPAN_GAP_S = 2.0                # s of silence between two cues that always ends a span
SPAN_CHARS = 400                # a span's text at most this long (a caption track of one endless cue never grows one line)
TOWN_BEFORE = ("in", "from", "to", "near", "off", "at", "via", "into", "toward", "towards")   # a town counts only right after one
TOWN_BEFORE_OTHER = ("en", "à", "au", "aux", "dans", "nach", "bei", "em", "na", "no", "desde", "hasta")   # (+ a non-English line)
_OF_PLACE = {"strait", "straits", "port", "city", "gulf", "coast", "bay", "isle", "island", "islands", "harbour", "harbor", "sea"}
_PIECES = re.compile(r"[\d.,;:!?()\"“”]+")   # (a town right after its word - never across a number or punctuation: round 3)
#                                           of these (L1 review: 36,000 bare
#                                                           town names - marina, Mary, Aurora - read as places)
_SKIP0 = ("georgia", "jordan", "chad", "victoria", "washington", "turkey", "guinea", "orange", "jersey", "indiana", "nevada",
          "delaware", "polish", "english")   # (subjectpool.GAZ_SKIP's namesakes even when it cannot load; country words that are
#                                              everyday words: "polish the hull", "she spoke English")
_ORD_SET = set("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth "
               "sixteenth seventeenth eighteenth nineteenth twentieth thirtieth fortieth fiftieth sixtieth seventieth eightieth "
               "ninetieth hundredth thousandth millionth billionth".split())
_UNITS = set("hours hour hrs miles mile nm km kilometers kilometres feet foot ft meters metres tons tonnes pounds lbs kg "
             "horsepower hp rpm gallons liters litres knots degrees".split())   # (MEASUREMENT units only: "1944 people" stays a date)
_UNIT_ADJ = set("nautical square cubic metric".split())
_YEAR_BEFORE = set("in by since until till from after before during of".split())   # (a year said after these stays a year)
_WEATHER = re.compile(r"\b(?:gusts?|winds?|temperatures?|degrees|knots|mph|waves?|seas?|swells?|celsius|fahrenheit)\b", re.I)

_YEAR = r"(?:1[5-9]\d\d|20[0-3]\d)"
_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
_ORDW = ("first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|"
         "sixteenth|seventeenth|eighteenth|nineteenth|twentieth|twenty[- ](?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)|"
         "thirtieth|thirty[- ]first")
_NUM_RUN = re.compile(r"(?<![\w.,])([$€£]\s?)?(\d[\d,]*(?:\.\d+)?)(?!\d|,\d|\.\d|st\b|nd\b|rd\b|th\b)(\s?%)?(['’]?s\b)?",
                      re.I)   # (a digit ordinal - "the 3rd time" - is a rank, never a number: round 3)
_MONEY = re.compile(r"\b(percent|per cent|dollars?|euros?|bucks|usd)\b", re.I)
_SCALE = re.compile(r"\b(hundreds?|thousands?|millions?|billions?|trillions?)\b", re.I)
_SCALE_OTHER = re.compile(r"\b(millions?|milliards?|millones|mill[oó]n|milh[õo]es|milh[ãa]o|milioni|milione|miliardi|millionen|"
                          r"milliarden|tausend|mille|mil)\b", re.I)
_NUMW = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                    "sixteen seventeen eighteen nineteen".split())}
_NUMW.update({w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)})
_M_SAFE = "january|february|april|june|july|august|september|october|november|december"
_ORDW_NF = _ORDW.replace("first|", "", 1)   # (the ordinals but "first": "you may first check")
_M_AMB = "march|may"             # (everyday words too: "40 may have died", "they march 5 miles" - only with a day ordinal, "of" or a year)
_DATE = re.compile(rf"\b(?:{_M_SAFE})\s+(?:\d{{1,2}}(?:st|nd|rd|th)?\b|(?:the\s+)?(?:{_ORDW})\b|(?:of\s+)?{_YEAR}\b)|"
                   rf"\b(?:{_M_AMB})\s+(?:\d{{1,2}}(?:st|nd|rd|th)\b|\d{{1,2}},?\s+{_YEAR}\b|the\s+(?:{_ORDW})\b|(?:{_ORDW_NF})\b|"
                   rf"of\s+{_YEAR}\b|{_YEAR}\b(?!\s+(?:nautical\s+)?(?:miles?|km|kilometers|kilometres|feet|foot|meters|metres|hours?|"
                   rf"yards?|men|soldiers|troops|steps|people)\b))|\bmay\s+\d{{1,2}}\b|"   # ("May 5": the verb takes no digit)
                   rf"\b(?:\d{{1,2}}(?:st|nd|rd|th)?|(?:the\s+)?(?:{_ORDW}))\s+(?:of\s+)?(?:{_M_SAFE})\b|"
                   rf"\b(?:\d{{1,2}}(?:st|nd|rd|th)\s+(?:of\s+)?|(?:the\s+)?(?:{_ORDW})\s+of\s+)(?:{_M_AMB})\b", re.I)
_DECADE2 = re.compile(r"\bthe\s+(?:(?:early|mid|late)[\s-]+)?['’]?\d0s\b", re.I)   # ("the 90s" - never in a line of gusts /
#                                                                                    temperatures / seas: "gusts reached the 50s")
_DECADE = re.compile(r"\b(?:1[5-9]\d0|20[0-3]0)['’]?s\b|(?<!\w)['’]\d0s\b|"
                     r"\bthe\s+(?:twenties|thirties|forties|fifties|sixties|"
                     r"seventies|eighties|nineties)\b", re.I)
_CENTURY = re.compile(rf"\b(?:\d{{1,2}}(?:st|nd|rd|th)|{_ORDW})[- ]centur(?:y|ies)\b|\bcenturies\b", re.I)
_QUOTED = re.compile(r"[\"“”«»]([^\"“”«»]{3,400})[\"“”«»]")
_QUOTE_W = re.compile(r"\b(?:said|says|wrote|writes|told|tells|quote|quoted|quoting|declared|declares|according to|"
                      r"in (?:his|her|their|its) (?:own )?words)\b", re.I)
_CMP = re.compile(r"\b(?:versus|vs|compared (?:to|with)|in comparison|twice|unlike)\b|"   # ("than": _than)
                  r"\b(?:\d+(?:\.\d+)?|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|a hundred|hundred|a thousand|thousand)"
                  r"\s+times\s+(?:more|less|fewer|bigger|larger|smaller|faster|slower|higher|lower|longer|shorter|heavier|lighter|"
                  r"stronger|weaker|cheaper|richer|deadlier|deeper|wider|older|as|the)\b", re.I)
_AS_AS = re.compile(r"\bas\s+([a-z]+)\s+as\b", re.I)
_AS_NOT = set("well soon long far much many follows usual such if though of to for it we i you he she they a an the early late "
              "quickly possible good".split())
_DOC = re.compile(r"\b(?:letters?|reports?|memos?|memorandums?|documents?|files?|records|newspapers?|headlines?|articles?|courts?|"
                  r"lawsuits?|contracts?|e-?mails?|tweets?|posts?|telegrams?|diar(?:y|ies)|receipts?)\b(?!-)", re.I)
_LISTW = re.compile(r"\bnumber\s+(?:one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})\b|"
                    r"\btop\s+(?:\d{1,3}|three|five|seven|ten|twenty|fifty|hundred)\b|#\s?\d{1,3}\b|"
                    r"\breason\s+(?:number\s+)?(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\b|"
                    r"\b(?:firstly|secondly|thirdly|fourthly|lastly)\b", re.I)
_LIST_START = re.compile(r"(?:^|[.!?;]\s+)(?:and\s+)?(?:first|second|third|fourth|fifth)\s*[,:]", re.I)   # ("Finally, the boat
#                                                                     arrived" / "Next, they sailed": no list - L1 review)
_BARE = re.compile(r"[\"“”«»?!()\[\]]|(?<!\d)[,.:;]|[,.:;](?!\d)")   # (bare: a script line's punctuation, never a number's own)
_WORD = re.compile(r"[^\W\d_]+")
_LK = threading.RLock()          # (re-entrant: a call made while the lazy imports run never waits on itself)
_PL = {}                        # the place names (loaded once a process)
_PG = []                        # [studio.plan_gemini or None] (loaded once, on the first number word)


def _english(lang):
    return lang is None or str(lang).strip().lower().startswith("en")


def _norm(s):
    """a name or a line as the place test reads it: lower case, letters only, one space between the words (hyphens, dots and
    apostrophes split: "Guinea-Bissau" = "guinea bissau", "France's" = "france s")"""
    return " ".join(_WORD.findall(str(s or "").lower().replace("’", "'")))


def _places():
    """{"names": countries, states / regions and the planner's country words (whole-word matches), "towns": the gazetteer's towns
    (a town counts only right after TOWN_BEFORE - "in Berlin"; never a single-word everyday town name; L1 review: 36,000 bare town
    names read marina / Mary / Aurora as places), "n": the most words in one} - the namesakes it skips read FIRST (subjectpool.GAZ_SKIP,
    else _SKIP0): a gazetteer that fails to load never brings "turkey" / "jordan" back; a failed load is said once"""
    if "n" in _PL:
        return _PL
    with _LK:
        if "n" in _PL:
            return _PL
        names, towns, skip = set(), set(), {_norm(x) for x in _SKIP0}
        try:
            from studio import subjectpool as SP
            skip |= {_norm(x) for x in getattr(SP, "GAZ_SKIP", ()) or ()}
            g = SP.gazetteer()
            every = {_norm(x) for x in g.get("everyday") or ()}
            names |= {_norm(n) for n in g.get("names") or ()}
            towns |= {n for n in (_norm(t) for t in (g.get("towns") or {})) if len(n) >= 4
                      and not (n in every and (" " not in n or n.startswith("the ") or n == "new territory"))}
            names.add("english channel")                   # ("english" is no place - the Channel is: round 3)
        except Exception as e:                               # noqa: BLE001 - (no gazetteer: the country words alone, said)
            print(f"[linekinds] the gazetteer could not be read ({type(e).__name__}: {str(e)[:80]}) - places: the planner's country "
                  f"words alone", flush=True)
        try:
            from studio import plan_gemini as PG
            names |= {_norm(k) for k in getattr(PG, "_COUNTRY", {}) if (len(k) >= 4 or k in ("uk", "usa", "uae")) and "navy" not in k}
        except Exception as e:                               # noqa: BLE001
            print(f"[linekinds] the planner's country words could not be read ({type(e).__name__}) - places: the gazetteer alone",
                  flush=True)
        names = {n for n in names if n and n not in skip}
        towns = {n for n in towns if n and n not in skip and n not in names}
        _PL.update(names=names, towns=towns, n=min(5, max((len(n.split()) for n in names | towns), default=1)))
        return _PL


def _plan_gemini():
    if _PG:
        return _PG[0]
    with _LK:
        if not _PG:
            try:
                from studio import plan_gemini as PG
                _PG.append(PG)
            except Exception as e:                           # noqa: BLE001 - (the local number words instead - said once)
                print(f"[linekinds] the planner's number words could not be loaded ({type(e).__name__}) - the local ones",
                      flush=True)
                _PG.append(None)
        return _PG[0]


def _number_words(text):
    """the numbers the line's number WORDS say (plan_gemini.spoken_numbers' reading of whole spelled-out numbers: "two hundred and
    fifty" = 250, "nineteen forty" = 1940), else the local words"""
    toks = ["x" if w.split("-")[-1] in _ORD_SET else w                     # (an ordinal is a rank, never a number: "the third
            for w in re.findall(r"[a-z]+(?:-[a-z]+)?", str(text or "").lower())]   #  time", "twenty-first" - L1 review)
    if not toks:
        return set()
    PG = _plan_gemini()
    if PG is not None:
        try:
            return {v for v in PG.spoken_numbers([{"w": t, "s": 0.0} for t in toks], 0.0, 1.0, spelled=True) if isinstance(v, (int, float))}
        except Exception:                                    # noqa: BLE001
            pass
    out = set()
    for t in toks:
        for part in t.split("-"):
            if part in _NUMW:
                out.add(_NUMW[part])
    return out


def _has_place(text, en=True):
    """a place in the line: a country / state / region (or the planner's country word) anywhere as whole words; a town only right
    after TOWN_BEFORE (+ TOWN_BEFORE_OTHER on a non-English line), or after "the Strait / Port / Gulf ... of" - never after
    "according to", never across a number or punctuation (the line is read in pieces: "In 2012, Mary bought her" - round 3)"""
    pl = _places()
    names, towns, nmax = pl["names"], pl["towns"], pl["n"]
    before = TOWN_BEFORE if en else TOWN_BEFORE + TOWN_BEFORE_OTHER
    for piece in _PIECES.split(str(text or "")):
        toks = _norm(piece).split()
        for i in range(len(toks)):
            p1, p2 = (toks[i - 1] if i else ""), (toks[i - 2] if i > 1 else "")
            after = (p1 in before and not (p1 == "to" and p2 == "according")) or (p1 == "of" and p2 in _OF_PLACE)
            for k in range(min(nmax, len(toks) - i), 0, -1):
                w = " ".join(toks[i:i + k])
                if w in names or (after and w in towns):
                    return True
    return False


def _sizey(n1, n2):
    """the words after "than" / "as X as" read as a size (a number, a number word, a scale, "a dozen"), never as a comparison"""
    return bool(re.match(r"[$€£]?\d", n1) or n1.split("-")[0] in _NUMW or _SCALE.fullmatch(n1) or n1 in ("dozen", "dozens", "double",
                "triple") or (n1 in ("a", "an", "half") and (_SCALE.fullmatch(n2 or "") or (n2 or "").split("-")[0] in _NUMW
                                                             or n2 in ("dozen", "third", "quarter"))))


def _than(low):
    """a "than" that compares: never after rather / other, never before a size ("more than $2 million", "more than forty-five", "more
    than a dozen"), never a caption span's last word (its number sits in the next span) - L1 review, rounds 2 + 3"""
    toks = re.findall(r"[$€£]?[a-z0-9][a-z0-9'.,%-]*", low)
    for i, w in enumerate(toks):
        if w != "than" or (i and toks[i - 1] in ("rather", "other")) or i + 1 >= len(toks):
            continue
        if _sizey(toks[i + 1], toks[i + 2] if i + 2 < len(toks) else ""):
            continue
        return True
    return False


def _as_as(low):
    """an "as X as" that compares ("as heavy as a house") - never one before a size ("as high as 40 feet", "as many as a dozen")"""
    for m in _AS_AS.finditer(low):
        if m.group(1).lower() in _AS_NOT:
            continue
        nx = re.match(r"\s*([$€£]?[a-z0-9][a-z0-9'.,%-]*)(?:\s+([a-z0-9'-]+))?", low[m.end():])
        if nx and _sizey(nx.group(1), nx.group(2) or ""):
            continue
        return True
    return False


def kinds(text, lang=None, bare=False):
    """the line kinds of one line (a sentence of our script, a span of their captions) -> a set of KINDS. bare=True: the line read
    without its punctuation (quote marks, a list's "First,") - as a caption span is read: a rate measured on their captions is applied
    to our lines read the same way (L1 review)"""
    t = " ".join(str(text or "").split())
    out = set()
    if not t:
        return out
    if bare:
        t = " ".join(_BARE.sub(" ", t).split())
    en = _english(lang)
    low = t.lower()
    dated = [rx for rx in (_DECADE, _CENTURY) + ((_DATE,) if en else ()) if rx.search(t)]
    if _DECADE2.search(t) and not _WEATHER.search(t):
        dated.append(_DECADE2)
    if dated:                                                # a date's own digits ("June 6th", "the 12th century") are no number
        out.add("dates")
        for rx in dated:
            t = rx.sub(lambda m: " " * len(m.group(0)), t)
        low = t.lower()
    for m in _NUM_RUN.finditer(t):
        money, digits, pct, dec = m.group(1), m.group(2).rstrip(",."), m.group(3), m.group(4)
        plain = digits.replace(",", "")
        if dec and re.fullmatch(r"(?:1[5-9]\d0|20[0-3]0)", plain):
            out.add("dates")                                 # "the 1940s"
        elif not money and not pct and "," not in digits and re.fullmatch(_YEAR, plain):
            nx = re.match(r"\s*([a-z]+)(?:\s+([a-z]+))?", t[m.end():], re.I)   # (a year alone - "1800 hours" counts hours,
            u = (nx.group(2) if nx and nx.group(1).lower() in _UNIT_ADJ and nx.group(2) else nx.group(1) if nx else "") or ""   #
            pv = re.search(r"([a-z]+)\s*$", t[:m.start()], re.I)            # "2000 nautical miles" too; never "In 1944, people")
            yearish = (pv and pv.group(1).lower() in _YEAR_BEFORE) or m.group(2).endswith(",")
            out.add("numbers" if u.lower() in _UNITS and not yearish else "dates")
        elif plain:
            out.add("numbers")
    if re.search(r"[$€£]|%", t) or _MONEY.search(low) or _SCALE.search(low) or (not en and _SCALE_OTHER.search(low)):
        out.add("numbers")
    if en:
        for v in _number_words(low):
            if 1500 <= v <= 2039 and v % 100:               # a year said in words ("nineteen forty-five")
                out.add("dates")
            elif v >= 2:
                out.add("numbers")
    if _has_place(t, en):
        out.add("places")
    if not en:
        return out
    if any(len(q.split()) >= 3 for q in _QUOTED.findall(t)) or _QUOTE_W.search(low):
        out.add("quotes")
    if _CMP.search(low) or _than(low) or _as_as(low):
        out.add("comparisons")
    if _DOC.search(low):
        out.add("documents")
    if _LISTW.search(low) or _LIST_START.search(t):
        out.add("lists")
    return out


def spans(cues, target_s=SPAN_S):
    """caption cues [{"s", "e", "text"}] (start / end s, rolling repeats already removed) -> spans of about target_s seconds: a span
    closes after SPAN_GAP_S of silence, once the next cue would take it further from target_s (from half of it on), on a sentence end
    once it holds 60 % of target_s, or at SPAN_CHARS of text -> [{"s", "e", "text"}]. A cue whose start is missing, not a number or
    not finite is left out (L1 review: one crashed the sort, a NaN kept one span open to the end)"""
    try:
        target = float(target_s or SPAN_S)
        target = max(1.0, target) if math.isfinite(target) else SPAN_S   # (a NaN target: the default - round 3)
    except (TypeError, ValueError, OverflowError):
        target = SPAN_S
    rows = []
    for c in cues or []:
        if not isinstance(c, dict) or c.get("s") is None or isinstance(c.get("s"), bool):
            continue
        try:
            s = float(c["s"])
        except (TypeError, ValueError, OverflowError):
            continue
        try:                                             # (a bad end reads its start: only a bad start leaves a cue out)
            e = float(c["e"]) if c.get("e") is not None and not isinstance(c.get("e"), bool) else s
        except (TypeError, ValueError, OverflowError):
            e = s
        if not math.isfinite(s):
            continue
        e = e if math.isfinite(e) else s
        txt = " ".join(str(c.get("text") or "").split())
        if txt:
            rows.append((s, max(s, e), txt))
    rows.sort(key=lambda r: r[0])
    out, cur = [], None
    for s, e, txt in rows:
        if cur is not None:
            dur = cur["e"] - cur["s"]
            if (s - cur["e"] > SPAN_GAP_S or (dur >= 0.5 * target and max(cur["e"], e) > cur["e"]          # (a cue inside the span
                                              and abs(max(cur["e"], e) - cur["s"] - target) >= abs(dur - target))   # never closes it)
                    or (dur >= 0.6 * target and re.search(r"[.!?][\"”')\]]*$", cur["text"]))
                    or len(cur["text"]) + len(txt) >= SPAN_CHARS):
                out.append(cur)
                cur = None
        if cur is None:
            cur = {"s": round(s, 2), "e": round(e, 2), "text": txt}
        else:
            cur["e"] = round(max(cur["e"], e), 2)
            cur["text"] += " " + txt
    if cur is not None:
        out.append(cur)
    return out


def median_sentence_s(words):
    """the member's median sentence length in seconds from words.json's words ([{"w", "s", "e"}]: a sentence ends on . ? ! or after
    40 words - plan_gemini.sentences' rule) - SPAN_S when it cannot tell"""
    lens, st, last, n = [], None, None, 0
    for w in words or []:
        if not isinstance(w, dict):
            continue
        try:
            s = float(w.get("s")); e = float(w.get("e") if w.get("e") is not None else w.get("s"))
        except (TypeError, ValueError, OverflowError):
            continue
        if not (math.isfinite(s) and math.isfinite(e)):
            continue
        st = s if st is None else st
        last, n = e, n + 1
        if str(w.get("w") or "").endswith((".", "?", "!")) or n >= 40:
            if last > st:
                lens.append(last - st)
            st, n = None, 0
    return round(statistics.median(lens), 1) if len(lens) >= 3 else SPAN_S


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # (a console that is no UTF-8 one never stops it - console_output_selftest)
    import json
    for line in sys.argv[1:] or ["In 1945, 2,000 soldiers landed in France, said the report."]:
        print(json.dumps({"line": line, "kinds": sorted(kinds(line))}, ensure_ascii=False))
