# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The subject's own photos, found ONCE per video before any shot is searched (2026-11-01 test 4, the 1919 Molasses Flood: 0 of
16 first-pass clips were right - modern stock for a 1919 event - while Wikimedia held 13 real photos, newspapers and maps of it;
the per-shot Commons search ("Great Molasses tank rivets explosion") found 2 of them).

  build(slug, subject)        the subject's Wikipedia article images + its Commons category + a Commons search on the article's
                              title -> projects/<slug>/pool_photos/ (pool.json = what each file is; a 2nd run reads it, 0 calls).
                              The article = the first of the search's top hits whose title or lead names the subject's
                              distinctive words (names_subject) - none: a Commons search on the subject's name only
  Pool.pick(shot, texts)      the photo of the pool that best shows a shot's words (SigLIP, the same picture check as fetch),
                              each photo at most MAX_USES times and never in shots close together
  era(words)                  "archive" when the voice-over's years are all before ARCHIVE_YEAR (no film / CC video of it exists:
                              its real photos go first), else "modern"

Old photos are small: a photo from 700 px wide is kept (fetch's per-shot Commons search wants 1600 px and skipped most archive
scans). Never a PDF / DjVu / SVG / logo; a search hit must name the subject in its title or description.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, threading, time, unicodedata
import requests

UA = {"User-Agent": "Rona/1.0 (https://github.com/xazansth/Rona; video editing tool) python-requests"}
COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKI = "https://en.wikipedia.org/w/api.php"
MIN_W = 700                    # archive scans: 800-1200 px wide is normal
MAX_PHOTOS = 40
MAX_USES = 2                   # one photo on two shots (different moments, a different zoom) - never more
MIN_GAP = 4                    # ...at least this many shots apart
ARCHIVE_YEAR = 1960            # most years said before it: an archive video (photos first) - 1950s newsreels are archive too
                               # (test 10, B-29 -> Tu-4 -> Sputnik 1937-1957: 74 % before 1950 left a black-and-white story "modern")
ARCHIVE_SHARE = 0.75           # ... "most" = this share of the year mentions (an epilogue's 1953 / 1975 keeps a 1940 story archive)
ARTICLE_HITS = 5               # Wikipedia search hits read for the subject's article: the first that names the subject wins
LEAD_CHARS = 600               # ... and the opening of each one's lead (where an article says what it is about)
_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
_JUNK = re.compile(r"(commons-logo|wiki.*logo|icon|symbol|flag of|coat of arms|signature|pending-protection|edit-clear|"
                   r"question_book|ambox|padlock|\.svg$)", re.I)

# words that never identify a subject on their own ("Great Molasses": fetch kept only hits with "great" in the title)
COMMON = set("""great big little small old new first second third last grand royal imperial national royal general famous
the a an of and new old black white red blue green golden silver dark lost real true early late modern ancient
uss hms rms ss mv usns battle siege war disaster flood fire crash sinking story history mystery case""".split())


def subject_word(subject):
    """the subject's most distinctive search word: its first word that is not a common adjective / title word ("Great Molasses"
    -> "molasses", "USS Iowa" -> "iowa", "Titanic" -> "titanic"); the first word when all are common"""
    ws = [w for w in re.split(r"[^\w]+", (subject or "").lower()) if w]
    return next((w for w in ws if w not in COMMON and len(w) > 2), ws[0] if ws else "")


# ---------------------------------------------------------------- the voice-over's NAMES, whole (member report 2026-11-10)
# A split piece searched the half of a name said over it - 'Earth' of "Snowball Earth" found Lil Dicky's "Earth" and Nat Geo's
# "Earth 101", 'Pacific' of "Texas and Pacific" finds Pacific Ocean films - and the title filter let one shared word of a name
# through. These runs keep a name whole: the planner's split pieces (studio.plan_gemini), fetch's whole-name title test and its
# place check (studio.fetch) read them.
NAME_JOIN = {"and", "of", "&"}         # inside a name: "Texas and Pacific", "Strait of Gibraltar", "Bank of America"
MONTHS_DAYS = set("january february march april may june july august september october november december monday tuesday "
                  "wednesday thursday friday saturday sunday".split())
NAME_STOP = set("""the a an and or but of to in on at by for with from that this these those it its is are was were be been has
have had will would can could should not no so as than then there their they them he she his her we our you your i what which who
when where why how about into over under after before more most very just also only even still every each one two three
because really something someone anything nothing thing things almost always never often sometimes right while until
through without within between around across toward towards since though although whoever whatever however other others
another same such much many few little long short quick quickly first second third last next stay think watch remember
imagine look see seen says said make makes made take takes took gets got going come comes came world story whole day
days year years time times people here now today yes""".split()) | MONTHS_DAYS


def _nw(w):
    return str(w or "").strip(".,;:!?\"'()[]{}")


def name_runs(words, stop=None):
    """the names the voice-over says, whole -> [{"name", "words", "s", "e", "i", "j"}] in order: runs of words that are capitalised
    MID-sentence somewhere in it (a word that only ever starts a sentence is no name: "Stay with me."), 'and' / 'of' / '&' kept
    between two of them ("Texas and Pacific"), a run ending at a comma / full stop ("Snowball Earth, a deep freeze" -> "Snowball
    Earth"). stop = words that are never a name (NAME_STOP: articles, pronouns, months, days ...). words: words.json's words."""
    stop = NAME_STOP if stop is None else stop
    toks = [str(w.get("w", "")) for w in words]
    ends = lambda t: t.rstrip("\"')]").endswith((".", "!", "?"))
    named = {_nw(t) for i, t in enumerate(toks) if i and _nw(t)[:1].isupper() and not ends(toks[i - 1])}
    isname = lambda i: bool(_nw(toks[i])) and _nw(toks[i]) in named and _nw(toks[i]).lower() not in stop
    out, cur = [], []

    def flush():
        while cur and _nw(toks[cur[-1]]).lower() in NAME_JOIN:
            cur.pop()
        if cur:
            ws = [_nw(toks[k]) for k in cur]
            w0, w1 = words[cur[0]], words[cur[-1]]
            out.append({"name": " ".join(ws), "words": ws, "s": float(w0.get("s") or 0),
                        "e": float(w1.get("e") or w1.get("s") or 0), "i": cur[0], "j": cur[-1]})
        cur.clear()
    for i, t in enumerate(toks):
        if isname(i):
            cur.append(i)
        elif (cur and _nw(t).lower() in NAME_JOIN and i + 1 < len(toks) and isname(i + 1)
              and not toks[i - 1].rstrip("\"')]").endswith((",", ".", ";", ":", "!", "?"))):
            cur.append(i)                              # "Texas [and] Pacific": the name goes on
            continue
        else:
            flush()
            continue
        if t.rstrip("\"')]").endswith((",", ".", ";", ":", "!", "?")):
            flush()                                    # "Earth," - the name ends with this word
    flush()
    return out


def name_query(name):
    """a whole name as search words: 'of' left out ("Strait of Gibraltar" -> "Strait Gibraltar", as the old pieces searched it),
    'and' kept ("Texas and Pacific")"""
    return " ".join(w for w in str(name or "").split() if w.lower() != "of")


def has_name(text, name):
    """a title / description names the WHOLE name: every word of it (any order, a plural too; 'and' / 'of' not needed), or the
    initials of an "X and Y" name ("T&P", "T and P" for "Texas and Pacific")"""
    t = " " + re.sub(r"[^a-z0-9&]+", " ", str(text or "").lower().replace("’", "'").replace("'s ", " ")) + " "
    ws = [w for w in re.split(r"[^a-z0-9]+", str(name or "").lower()) if w and w not in ("and", "of")]
    if not ws:
        return False
    tw = set(t.split())
    if all(w in tw or w + "s" in tw or (w.endswith("s") and w[:-1] in tw) for w in ws):
        return True
    if len(ws) == 2 and re.search(r"\s(?:and|&)\s", str(name)):
        a, b = ws[0][0], ws[1][0]
        return any(f" {x} " in t for x in (f"{a}&{b}", f"{a} & {b}", f"{a} and {b}"))
    return False


# ---------------------------------------------------------------- the subject said back by its head noun (footage round 3, gap 33)
# A live run 2026-11-13 (the Panama Canal): "Panama" in 6 of 46 sentences, "the canal" in 10 more ("The canal is not a straight
# line", "the canal's biggest problem"). 13 % made it a topic explainer and unlock_queries cut "Panama" out of 22 searches. A
# sentence that says the subject's HEAD - its last word, when that is not its distinctive word - as a noun of its own after the /
# this / that says the subject. A head that only describes the next noun is something else: "the solar cells" ("Perovskite
# solar"), "the marine life" ("Mercury Marine"), "the canal zone". The test is the word after it: a word that describes a noun is
# followed by that noun (or another describing word) - never by a sign, a possessive, a small word (is / had / in / of / the / its),
# an -ly word ("finally"), or an -ed verb whose own next word is one of those ("the canal moved more earth"; never "the solar
# powered homes"). A capital after it is another name ("the Canal Zone"), and so is of / and + a capital ("the Bank of England").
# The review of gap 33 (2026-11-13): of + the + a capital is one too ("the Canal of the Pharaohs"), in / at / off + a capital is
# another one's place ("the dam at Glen Canyon", "the reef off Florida"); "that" is no "the" after a verb or a noun ("people said
# that solar would never compete"); a head that stands for anything never counts (HEAD_NOT); and "the bridge" says the subject
# only when the last one of its kind NAMED before it is the subject (says_back: a bridge-failure explainer about the Golden Gate
# Bridge said "The bridge had been open for only four months" of the Tacoma Narrows Bridge).
REF_DET = {"the", "this", "that"}
REF_NEXT = set("""is was are were be been being has had have will would can could should must may might shall did does do isn't
wasn't aren't weren't hasn't hadn't haven't won't wouldn't can't couldn't shouldn't didn't doesn't don't not never still also now
then once again alone itself too today already soon even just only always often ever first yet here there instead back away together
in on at by for with from to into onto through across under over between since during after before near along around beside behind
beyond against toward towards within without via off past about like than as upon until of that which who whose whom where when
while but so because though although if unless whether nor the a an its their his her our your my these those some all every each
no any more most many much few several both either neither another such it they he she we you""".split())
REF_NEW_NP = {"the", "a", "an", "its", "their", "his", "her", "our", "your", "my", "this", "these", "those"}   # "and its locks"
# "that" says "the" only at a sentence's start or after one of these ("That canal was the work of a century", "ships queue for
# that canal")
REF_PREP = set("""in on at by for with from to into onto through across under over between since during after before near along
around beside behind beyond against toward towards within without via off past about like upon until of""".split())
REF_PLACE = {"in", "at", "off", "near", "outside"}    # head + one of these + a capital: another one's place
# heads that never stand for ONE subject: a number or a person ("Formula One": "She was the one who"; "Iron Man": "the man who
# lost both legs"), an event every story has ("Roswell incident": "The incident was filmed by a jet's camera" was the Nimitz
# sighting) - COMMON's words too ("Cold War", "Great Molasses Flood") - and a stuff, not a thing ("Offshore wind": "The wind is
# stronger at sea"; "Perovskite solar": "the solar cells", "said that solar would")
HEAD_NOT = set("""one two three four five six seven eight nine ten eleven twelve twenty hundred thousand million billion zero ones
man men woman women person people guy guys boy girl kid child thing things way time day year world life end part place side
incident accident event affair scandal crisis attack collapse explosion outbreak pandemic epidemic tragedy
wind solar water sun light power energy air ice rain snow oil gas coal gold heat weather""".split()) | COMMON
# -ly / -ed words that describe a noun or are one ("the solar supply chain", "the canal daily traffic", "the solar speed record")
_LY_NOT = set("""supply family assembly rally ally belly jelly bully monopoly anomaly italy july holly tally gully reply butterfly
firefly dragonfly folly homily lily early daily weekly monthly yearly nightly hourly quarterly ugly lovely friendly likely unlikely
costly deadly elderly holy lonely lively silly chilly curly oily hilly woolly bodily orderly timely scholarly worldly""".split())
_ED_NOT = set("""hundred bed shed seed speed need feed reed weed breed deed greed creed steed sled bleed tweed embed sacred naked
wicked rugged ragged crooked beloved""".split())
_REF_TOK = re.compile(r"[\"'(\[“‘]*([^\W\d_]+(?:['’][^\W\d_]+)*)(.*)")


def subject_head(subject):
    """the subject's HEAD word, when it can stand for the subject: its last word, letters only, 3+ of them, not its distinctive
    word ("Panama Canal" -> "canal", "Hoover Dam" -> "dam"); "" for one word, "Great Molasses", "USS Iowa", "Boeing 737", a HEAD_NOT
    word ("Perovskite solar", "Formula One", "Roswell incident") and X of Y ("Isle of Man": its head is X, its own word - "the man
    who won the first race" is no Isle of Man)"""
    ws = str(subject or "").split()
    h = ws[-1].lower() if len(ws) >= 2 else ""
    if h in HEAD_NOT or any(w.lower() in NAME_JOIN for w in ws):
        return ""
    return h if re.fullmatch(r"[^\W\d_]{3,}", h) and h != subject_word(subject) else ""


def _ref_tok(t):
    """a word as said -> (its letters with ' inside, lower case; what follows them in the token; as written)"""
    m = _REF_TOK.fullmatch(str(t or ""))
    return (m.group(1).replace("’", "'").lower(), m.group(2), m.group(1)) if m else ("", str(t or ""), "")


def _starts(toks, k):
    """word k starts a sentence"""
    return k == 0 or str(toks[k - 1]).rstrip("\"')]”’").endswith((".", "!", "?"))


def _subj_words(subject):
    return {x for x in re.split(r"[^\w]+", str(subject or "").lower()) if x}


def head_names(subject, toks):
    """where the words NAME one of the subject's kind -> [(index, True when it is the subject)]: the subject's distinctive word
    ("Panama", "the Panama Canal"), or ANOTHER one - a capitalised word right before the head that is no word of the subject
    ("the Suez Canal", "the Tacoma Narrows Bridge", "Signature Bank", "the Hong Kong flu"; a word only ever capitalised at a
    sentence's start is no name: "Every canal"), or of (the) + a capital right after it ("the Bank of United States", "the Canal of
    the Pharaohs"). toks: the voice-over's words in order."""
    sw, head, subj = subject_word(subject), subject_head(subject), _subj_words(subject)
    if not sw:
        return []
    w = [_ref_tok(t) for t in toks]
    named = {w[k][0] for k in range(len(w)) if w[k][2][:1].isupper() and not _starts(toks, k)}
    out = []
    for k, (lw, rest, _) in enumerate(w):
        if lw.startswith(sw):
            out.append((k, True))
        elif head and lw in (head, head + "'s") and k:
            p = w[k - 1]
            if p[2][:1].isupper() and not p[1] and p[0] in named and p[0] not in subj and p[0] not in NAME_STOP:
                out.append((k, False))                                 # "the Suez Canal", "Signature Bank"
            elif not rest and k + 1 < len(w) and w[k + 1][0] == "of" and not w[k + 1][1]:
                j = k + 2 + (k + 2 < len(w) and w[k + 2][0] in ("the", "a", "an") and not w[k + 2][1])
                if j < len(w) and w[j][2][:1].isupper() and w[j][0] not in subj:
                    out.append((k, False))                             # "the Bank of United States"
    return out


def says_back(subject, toks):
    """gap 33: the places (indexes of toks: a voice-over's words in order) where it says the subject back by its head: "the canal
    was run", "The canal finally opened", "the canal's biggest problem", "across the canal.", "Building the canal moved more earth"
    - never "the canal zone", "the Suez Canal" (no the / this / that right before), "a canal pilot", "the Canal Zone", "the Canal of
    the Pharaohs", "the dam at Glen Canyon", "experts said that papers like these" - and only when the last one of the subject's
    kind NAMED before it is the subject (head_names: "Lesseps built the Suez Canal. The canal made him famous" is Suez's; "Signature
    Bank was closed. The bank had bet on crypto" is no Silicon Valley Bank). Before any is named: when the words name no other one,
    or the subject more often than all the others together. Give it the whole voice-over, never one shot's window: a split piece
    ending "...the marine" (the next one starts "life of the lake") says no Mercury Marine."""
    head = subject_head(subject)
    toks = [str(t) for t in toks]
    if not head or not any(head in t.lower() for t in toks):
        return []
    subj = _subj_words(subject)
    w = [_ref_tok(t) for t in toks]

    def ends(k, verb=True):
        """the head's noun phrase ends before word k"""
        if k >= len(w):
            return True
        lw, rest, raw = w[k]
        if not lw:
            return not re.search(r"\w", toks[k])                       # (a lone sign "—" ends it; a number does not)
        if raw[:1].isupper() or (lw in NAME_JOIN and k + 1 < len(w) and w[k + 1][2][:1].isupper()):
            return False                                               # (another name: "the Canal Zone", "the bank of England")
        if (lw == "of" or lw in REF_PLACE) and not rest:               # "the Canal of the Pharaohs", "the dam at Glen Canyon"
            j = k + 1 + (k + 1 < len(w) and w[k + 1][0] in ("the", "a", "an") and not w[k + 1][1])
            if j < len(w) and w[j][2][:1].isupper() and w[j][0] not in subj and w[j][0] not in MONTHS_DAYS:
                return False
        if lw in ("and", "or", "&"):
            return k + 1 < len(w) and w[k + 1][0] in REF_NEW_NP         # "the canal and its locks" - never "solar and wind farms"
        if lw in REF_NEXT or (lw.endswith("ly") and len(lw) > 4 and lw not in _LY_NOT):
            return True
        if verb and lw.endswith("ed") and len(lw) > 4 and lw not in _ED_NOT:   # "moved more earth" - never "powered homes"
            return (not rest.startswith("-")) if rest else (ends(k + 1, False) or (k + 1 < len(toks) and toks[k + 1][:1].isdigit()))
        return False

    def det(i):
        """the word before the head says "the" ("that" only at a sentence's start or after a preposition)"""
        lw, rest, _ = w[i - 1]
        return lw in REF_DET and not rest and (lw != "that" or _starts(toks, i - 1) or (w[i - 2][0] in REF_PREP and not w[i - 2][1]))

    refs = []
    for i in range(1, len(w)):
        lw, rest, _ = w[i]
        if lw not in (head, head + "'s") or not det(i):
            continue
        if lw != head or (rest and not re.match(r"[-\w]", rest)) or (not rest and ends(i + 1)):
            refs.append(i)                                             # "the canal's ...", "the canal." / "the canal was"
    if not refs:
        return []
    names = head_names(subject, toks)
    n_s = sum(1 for _, s in names if s)
    first = not (len(names) - n_s) or n_s > len(names) - n_s           # (before any is named: the video's main one)
    return [i for i in refs if ([s for k, s in names if k < i] or [first])[-1]]


def says_head(subject, text):
    """gap 33: the text says the subject back by its head (says_back on its own words)"""
    return bool(says_back(subject, str(text or "").split()))


# ---------------------------------------------------------------- places: a local gazetteer (library/maps/geo, no network)
# Member report 2026-11-10: nothing refused a hit naming ANOTHER place of the same kind - Sam Rayburn Lake, Amarillo, Austin and
# Houston for "This is Abilene", Baird's depot for Abilene's railroad, a Kansas wind farm for the Texas grid, Crimea for the White
# Sea, the Frontier site in Shackelford County for Stargate. The picture check cannot tell places apart; their titles can.
GAZ_SKIP = {"georgia", "jordan", "chad", "victoria", "washington", "amazonas", "para", "acre", "turkey", "guinea", "north west",
            "free state", "indiana", "orange", "delaware", "jersey", "nevada",   # people, words and namesakes as often as places
            "federal", "jewish"}         # (admin-1 English names of Distrito Federal / Yevrey: "FAA: Federal Aviation ..." is no place)
PLACE_WORD = re.compile(r"\b(sea|point|lake|river|bay|island|islands|mountains?|county|fort|city|valley|coast|canyon|desert|"
                        r"gulf|strait|harbou?r|port|cape|peninsula|plains?|forest)\b", re.I)
# Member report 2026-11-10, after the first fix: "White Cliffs of Dover | England" was kept for the White Sea and "A Charming Texas
# Small Town | Exploring Downtown Pflugerville in 4K" for Abilene - the gazetteer knew no town and no England. TOWN_FILE: the
# towns of 15,000+ people (GeoNames cities15000, CC BY 4.0 - library/fonts/LICENSES.md) under their country + admin-1 code, the
# admin-1 names (England, Scotland, Wales, Northern Ireland for the UK) and the town names that are also everyday words
TOWN_FILE = "towns15000.json"
_GZ, _GZL = {}, threading.Lock()
_TOK = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_PARTICLES = {"de", "del", "della", "di", "da", "das", "do", "dos", "du", "la", "le", "les", "los", "las", "el", "al", "of", "on",
              "upon", "the", "and", "en", "in", "im", "am", "an", "der", "den", "sur", "y", "o", "van", "von", "op", "aan"}


def _tok_spans(text):
    """a title's words as the town file keys them -> [(lower case, as written, start, end)]: letters only, a possessive 's left out
    ("Abilene's" -> abilene), split at spaces, hyphens and dots ("St. Petersburg" -> st petersburg)"""
    out = []
    for m in _TOK.finditer(str(text or "")):
        w = m.group(0).replace("’", "'")
        if w.lower().endswith("'s"):
            w = w[:-2]
        if w:
            out.append((w.lower(), w, m.start(), m.start() + len(w)))
    return out


def gazetteer():
    """{"names": countries + the 50m admin-1 states / provinces (lower case; + "west texas" style parts of a US / CA / AU state;
    + "nations": England, Scotland, Wales, Northern Ireland), "postal": {"TX": "texas", ...}, "town" / "county" / "lake": the
    local-place patterns, "towns": {"pflugerville": {"US.TX"}, "dover": {"GB.ENG", "US.DE", ...}}, "admin1": {"US.TX": {"texas"}},
    "country": {"GB": {"united kingdom"}, ...}, "everyday": the town names that are also everyday words, "ncc": {"west texas":
    {"US"}, ...} (each name's country), "a1name": {"bavaria": {"DE.02"}, ...} (TOWN_FILE's admin-1 names)} - loaded once per
    process (no TOWN_FILE: no towns, the place test as before)"""
    with _GZL:
        if _GZ:
            return _GZ
        names, postal, country, ncc = set(), {}, {}, {}
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "maps", "geo")
        try:
            for f in json.load(open(os.path.join(base, "countries50m.geojson"), encoding="utf-8"))["features"]:
                p = f.get("properties") or {}
                cc = next((str(p.get(k)) for k in ("ISO_A2_EH", "ISO_A2") if str(p.get(k) or "-99") != "-99"), "")
                for k in ("NAME", "NAME_LONG", "ADMIN", "GEOUNIT", "SUBUNIT"):
                    v = str(p.get(k) or "").strip()
                    if v and "." not in v and len(v) > 3:
                        names.add(v.lower())
                        ncc.setdefault(v.lower(), set()).add(cc or str(p.get("ADMIN") or v).lower())   # (no code: its name)
                        if cc:
                            country.setdefault(cc, set()).add(v.lower())
            for f in json.load(open(os.path.join(base, "admin1_50m.geojson"), encoding="utf-8"))["features"]:
                p = f.get("properties") or {}
                for k in ("name", "name_en"):
                    v = str(p.get(k) or "").strip()
                    if v and len(v) > 3:
                        names.add(v.lower())
                        if str(p.get("iso_a2") or "-99") != "-99":
                            ncc.setdefault(v.lower(), set()).add(str(p["iso_a2"]))
                if p.get("postal") and p.get("admin") in ("United States of America", "Canada", "Australia"):
                    postal[str(p["postal"]).upper()] = str(p.get("name") or "").lower()
        except (OSError, ValueError, KeyError, TypeError):
            pass
        towns, admin1, everyday = {}, {}, set()
        try:
            d = json.load(open(os.path.join(base, TOWN_FILE), encoding="utf-8"))
            admin1 = {k: {x.lower() for x in str(v).split("|") if x} for k, v in (d.get("admin1") or {}).items()}
            for k, v in (d.get("towns") or {}).items():
                for key in str(v).split("|"):
                    if len(key) > 2:
                        towns.setdefault(key, set()).add(k)
            everyday = {x for x in str(d.get("everyday") or "").split("|") if x}
        except (OSError, ValueError, AttributeError, TypeError) as e:
            # (said once a process, never silent - the code review 2026-11-11: a copy of the tool without the file had the old
            # place rule and no word about it)
            print(f"[places] the town file library/maps/geo/{TOWN_FILE} is missing or unreadable ({type(e).__name__}) - the "
                  f"place test knows no towns (a namesake town such as Pflugerville or Dover is not refused): update the tool",
                  flush=True)
        nations = {n for k, v in admin1.items() if k.startswith("GB.") for n in v}
        names |= nations
        for n in set(postal.values()):                  # "West Texas", "East Texas": a state's own parts
            if n and " " not in n:
                names |= {f"{d} {n}" for d in ("west", "east", "north", "south", "central", "northern", "southern", "eastern",
                                                "western", "west-central")}
        names -= GAZ_SKIP
        # (2026-11-16, bug mwf3kh6m - fetch's country rule, text_countries) each name's country: "ncc" = {name: {ISO code}} (a
        # state's direction part: its state's, England / Scotland / Wales / Northern Ireland: GB), "a1name" = {a GeoNames admin-1
        # name of TOWN_FILE: {its codes}} ("bavaria": {"DE.02"} - no name of `names`)
        for n in names - set(ncc):
            m = _DIRPART.fullmatch(n)
            cs = set(ncc.get(m.group(2), ())) if m else ({"GB"} if n in nations else set())
            if cs:
                ncc[n] = cs
        a1name = {}
        for k, v in admin1.items():
            for x in v:
                a1name.setdefault(x, set()).add(k)
        st = "|".join(sorted({re.escape(v.title()) for v in postal.values() if v} | set(postal), key=len, reverse=True)) or "(?!x)x"
        _GZ.update(names=names, postal=postal, towns=towns, admin1=admin1, country=country, everyday=everyday, nations=nations,
                   ncc={n: frozenset(c) for n, c in ncc.items() if n in names}, a1name=a1name,
                   town=re.compile(r"\b((?:[A-Z][a-z'’]+[ -]){0,2}[A-Z][a-z'’]+),\s*(" + st + r")\b(?!\s+(?:and|&)\s+[A-Z])"),
                   county=re.compile(r"\b((?:[A-Z][a-z]+ ){0,2}[A-Z][a-z]+) County\b"),
                   lake=re.compile(r"\b(Lake (?:[A-Z][a-z]+ ?){1,2}|(?:[A-Z][a-z]+ ){1,2}Lake)\b"))
        return _GZ


_LEAD = re.compile(r"^(exploring|visiting|stunning|inside|drone tour of|tour of|historic|downtown|beautiful|amazing|aerial|epic|"
                   r"the|welcome to)\s+", re.I)
# a capitalised word that says WHAT of a town a title shows - a town written before it is still the town, never a name glued to
# another one (footage round 3, gap 7(b): "Austin Downtown & Texas Capitol" and "Houston Skyline at night, Texas" escaped the place
# rule as glued names like "Paris Hilton"; "Houston Rockets", "Dallas Cowboys", "Austin Powers", "Tyler Perry" stay guarded)
TOWN_AFTER = set("downtown skyline aerial aerials drone tour city cityscape streets street walk walking driving drive night "
                 "nightlife sunset sunrise timelapse traffic neighborhood neighbourhood suburbs area metro".split())


def _title_towns(t, g, home=()):
    """the towns of TOWN_FILE a title names -> [(town, the state / province it is named with, or "")] (lower case). A town counts
    written right before one of its own regions ("Pflugerville, Texas", "Dover England", "Athens Greece", "Pflugerville TX"), or
    in a title that also names its own state / province ("A Charming Texas Small Town | Exploring Downtown Pflugerville in 4K",
    "White Cliffs of Dover | England"). Every word of it written with a capital, never glued to the next capitalised word ("Paris
    Hilton", "Victoria's Secret": a name of something else - TOWN_AFTER words excepted: "Austin Downtown"), never a part of a
    longer name ("York" of New York). A town whose name is also an everyday word (g["everyday"]: Spring, Sunset, Mobile, Reading,
    Nice, Bath, Split, Orange - "Spring Texas 4K - Bluebonnet Trails", "a Beautiful Florida Sunset") counts only written "Town,
    Region". home = admin-1 codes of the LINE's own states ("US.TX"): a town of one of them counts written alone too, state ""
    (footage round 3, gap 7(c): "Amarillo Drone Footage 4K", "Lubbock 4K", "Downtown Waco walking tour" passed an Abilene line -
    a bare town of another state is no evidence either way: "Denver skyline 4K" stays unread)."""
    tz = g.get("towns")
    sp = _tok_spans(t) if tz else []
    n = len(sp)
    if not n:
        return []
    names, everyday, a1s, cns = g["names"], g.get("everyday") or set(), g.get("admin1") or {}, g.get("country") or {}
    gaps = [t[sp[k][3]:sp[k + 1][2]] for k in range(n - 1)]
    grams = {}                                          # (a, b) -> words a .. b-1 written as one name (spaces / . / - between)
    for a in range(n):
        grams[(a, a + 1)] = sp[a][0]
        for b in range(a + 2, min(n, a + 5) + 1):
            if not re.fullmatch(r"[\s.\-]*", gaps[b - 2]):
                break
            grams[(a, b)] = grams[(a, b - 1)] + " " + sp[b - 1][0]
    cap = lambda a, b: sp[a][1][:1].isupper() and all(w[1][:1].isupper() or w[0] in _PARTICLES for w in sp[a:b])
    taken, found = [False] * n, []
    for size in (5, 4, 3, 2, 1):                        # the longest names first, never overlapping ("new york" before "york")
        for a in range(n - size + 1):
            key = grams.get((a, a + size))
            if key and not any(taken[a:a + size]) and (key in names or (key in tz and cap(a, a + size))):
                taken[a:a + size] = [True] * size
                found.append((a, a + size, key))
    out = []
    for i, j, key in sorted(found):
        if key in names:                                # (a country / state: title_places' regions)
            continue
        a1 = set().union(*(a1s.get(r, set()) for r in tz[key]))
        cn = set().union(*(cns.get(r.split(".")[0], set()) for r in tz[key]))
        gap = gaps[j - 1] if j < n else ""
        if j < n and re.fullmatch(r"\s*,\s*" if key in everyday else r"\s*,?\s*", gap):   # right before one of its regions
            nxt = next((grams[(j, b)] for b in range(min(n, j + 4), j, -1)
                        if (j, b) in grams and (grams[(j, b)] in a1 or grams[(j, b)] in cn)), None)
            if nxt is None and len(sp[j][1]) == 2 and g["postal"].get(sp[j][1]) in a1:     # (a postal code as written: "TX")
                nxt = g["postal"][sp[j][1]]
            if nxt:
                out.append((key, nxt if nxt in a1 else ""))
                continue
        if key in everyday or (j < n and re.fullmatch(r"(?:['’]s)?\s+", gap) and sp[j][1][:1].isupper()
                               and sp[j][0] not in TOWN_AFTER):
            continue
        hit = sorted(a1 & {k for (a, b), k in grams.items() if b <= i or a >= j})
        if hit:                                         # (two of its states named: no state - never a namesake)
            out.append((key, hit[0] if len(hit) == 1 else ""))
        elif home and tz[key] & set(home) and not (j < n and re.fullmatch(r"\s+", gap) and sp[j][1][:1].islower()
                                                   and sp[j][0] not in TOWN_AFTER):
            # (gap 7(c): a bare town of the line's own state - after every guard above: never an everyday word, a glued name or a
            # part of a name; nor a town name describing the lower-case noun right after it - the round 3 review: "Hereford cattle
            # grazing 4K", "Mesquite tree silhouette", "Sherman tank" were refused on the West Texas ranch line as Texas towns)
            out.append((key, ""))
    return out


def title_places(text, home=()):
    """the places a title / description names -> (local: towns before ', <State>', towns of TOWN_FILE named with their own region
    (_title_towns), counties, lakes; region: countries / states / England, Scotland, Wales, Northern Ireland; towns: [(town, its
    state)]) - all lower case. home: _title_towns' (the line's own states: their towns count written alone too)"""
    g = gazetteer()
    t = str(text or "")
    local, region, towns = set(), set(), []
    low = " " + re.sub(r"[^a-z0-9' -]", " ", t.lower()) + " "
    for n in g["names"]:
        if f" {n} " in low and not (n in g["nations"] and f" {n} " not in low.replace(f" new {n} ", "  ")):
            region.add(n)                               # (New England is no England)
    for m in g["town"].finditer(t):
        town, stx = _LEAD.sub("", m.group(1)).lower(), m.group(2)
        state = g["postal"].get(stx.upper(), stx.lower()) if len(stx) == 2 else stx.lower()
        local.add(town); towns.append((town, state)); region.add(state)
    for town, state in _title_towns(t, g, home):
        local.add(town)
        if state:
            towns.append((town, state))
    for rx in (g["county"], g["lake"]):
        for m in rx.finditer(t):
            local.add(_LEAD.sub("", m.group(0)).lower())
    for m in re.finditer(r",\s*([A-Z]{2})\b", t):
        if m.group(1) in g["postal"]:
            region.add(g["postal"][m.group(1)])
    norm = lambda s: {re.sub(r"\s+", " ", p).strip() for p in s if p.strip()}
    return norm(local), norm(region), towns


def place_names(runs, plan_text="", ms_text=""):
    """the voice-over's names (name_runs) that are PLACES, lower case: in the gazetteer, holding a place word ("White Sea",
    "Mistaken Point", "Fort Worth"), or written right before a state / country - "<name>, <state>" in the plan's must_show /
    searches (plan_text: "Abilene, Texas"), "<name> <state>" only inside a must_show (ms_text, each one apart: "Austin Texas
    morning skyline aerial"). Never from a search's bag of words: "NTSB Florida investigation" made 'ntsb' a place and every
    NTSB line refused titles naming Missouri, Boise ... (the fix-up review 2026-11-11)"""
    g = gazetteer()
    out = set()
    for r in runs:
        p = str(r.get("name") if isinstance(r, dict) else r)
        pl = p.lower()
        if pl in g["names"] or PLACE_WORD.search(p) or any(n.startswith(pl + " and ") for n in g["names"]):
            out.add(pl)                                # (the last: "Newfoundland" of "Newfoundland and Labrador")
            continue
        for txt, comma in ((plan_text, ","), (ms_text, ",?")):
            if any(any(nxt == n or nxt.startswith(n + " ") for n in g["names"]) for nxt in (m.group(1) for m in re.finditer(
                    rf"(?<![\w]){re.escape(pl)}{comma}\s+([a-z][a-z -]{{2,40}})", str(txt or "").lower()))):
                out.add(pl)
                break
    return out


_DIRS = ("west", "east", "north", "south", "central", "northern", "southern", "eastern", "western", "west-central")
# a state's direction part and the compass sides it covers (footage round 3, gap 7(a): "North Texas ranch land drone 4K" passed a
# line that names West Texas - _said_place counts 'north texas' as said whenever 'texas' is). West-central shares a side with both
# West and Central Texas; plain Central Texas is another part than West Texas (a judgment call: the hill country is not the plains)
_DIRPART = re.compile(r"(%s) (.+)" % "|".join(_DIRS))
_DIRGROUP = {"west": {"w"}, "western": {"w"}, "west-central": {"w", "c"}, "east": {"e"}, "eastern": {"e"}, "north": {"n"},
             "northern": {"n"}, "south": {"s"}, "southern": {"s"}, "central": {"c"}}


def place_core(name):
    """the place a place name is a part of / named after (lower case), "" for any other name: "South Florida" / "West Texas" -> the
    state ("florida" / "texas"), "Palm Beach County" -> its town ("palm beach"). "Gulf of Mexico" / "Texas and Pacific" -> ""."""
    n = " ".join(str(name or "").lower().split())
    m = re.fullmatch(r"(?:%s) (.+)" % "|".join(_DIRS), n)
    if m and m.group(1) in set(gazetteer()["postal"].values()):
        return m.group(1)
    m = re.fullmatch(r"(.+) county", n)
    return m.group(1) if m else ""


def has_core(text, name):
    """a title names the core of a place name (place_core) as written - "Fort Myers Florida" for "South Florida", "crash in Palm
    Beach" for "Palm Beach County"; never its words in another order ("Beach Palm trees")"""
    c = place_core(name)
    return bool(c) and bool(re.search(rf"(?<![a-z0-9]){re.escape(c)}(?![a-z0-9])", " ".join(str(text or "").lower().split())))


def _said_place(p, said):
    """a title's place is one the voice-over says (or a part / a whole of one: "texas" - "west texas", "newfoundland and
    labrador" - "newfoundland")"""
    pw = set(p.split()) - {"and", "of"}
    return any(p == s or pw <= set(s.split()) or (set(s.split()) - {"and", "of"}) <= pw for s in said)


def town_states(places, texts):
    """{place: {state, ...}} (lower case) - the US / Canadian / Australian states the voice-over or the plan writes right after one of
    these place names, each text on its own: "Abilene, Texas", "Abilene Texas drone footage", "Austin TX". place_reason's namesake
    test reads it: the line's town is in THAT state"""
    g = gazetteer()
    post = g["postal"]
    states = sorted({v for v in post.values() if v}, key=len, reverse=True)
    out = {}
    for p in places or ():
        pl = str(p or "").lower().strip()
        if not pl:
            continue
        # (the words after it in a look-ahead: a match never swallows the next mention - "old abilene town #abilene #kansas",
        # footage round 3 gap 7(d))
        name = re.compile(rf"(?<![a-z0-9]){re.escape(pl)}(?=,?\s+([a-z][a-z ]{{1,40}}))")
        code = re.compile(rf"(?i:(?<![a-z0-9]){re.escape(pl)}),?\s+([A-Z]{{2}})\b")      # (a postal code as written: "Austin TX")
        for t in texts or ():
            t = str(t or "")
            for m in name.finditer(t.lower()):
                st = next((s for s in states if m.group(1) == s or m.group(1).startswith(s + " ")), None)
                if st:
                    out.setdefault(pl, set()).add(st)
            for m in code.finditer(t):
                if post.get(m.group(1)):
                    out.setdefault(pl, set()).add(post[m.group(1)])
    return out


def _namesake(text, lp, said, paired, towns):
    """place_reason's namesake test, built ONCE (footage round 3, gap 7(d) = gap 2(b); gap 2(c) runs it alone on a hit's
    description: namesake_reason) -> the reason or None. A town of the line in another state than the one the voice-over / the
    plan puts it in (paired), that state never said: "Abilene, Kansas" (title_places' towns), a name holding the town ("Old Abilene
    Town, Kansas" - only Abilene, TX is in TOWN_FILE, so its namesakes were read as 'old abilene town'), the town written right
    before another state with no comma ("Abilene Kansas drone 4K", "#abilene #kansas"). Never a text that pairs the town with its
    own state too, written right next to it ("Abilene Texas vs Abilene Kansas", "Driving from Wichita Kansas to Abilene Texas": a
    comparison, a trip - never a Texas named anywhere else: "Abilene, Kansas: End of the Texas Cattle Trail"), nor the town written
    right before another state's city ("Abilene Kansas City road trip"), nor a town no text pairs with a state (the fix-up review
    2026-11-11)"""
    paired = paired or {}
    mine = {n.lower(): paired[n.lower()] for n in lp if paired.get(n.lower())}
    if not mine:
        return None
    # (lower case: whole state names only - a postal code read in an all-caps title is a word as often: "ABILENE IN 4K")
    low = re.sub(r"#", " ", str(text or "")).lower()
    named = town_states(list(mine), [low]) if any(t in low for t in mine) else {}
    # (the text names the town in its own state too: adjacent pairings only - "Abilene Texas", "Abilene, TX" (town_states reads a
    # postal code as written) - never title_places' towns: _title_towns pairs a bare "Abilene" with a Texas named ANYWHERE, so
    # "Abilene, Kansas: End of the Texas Cattle Trail" and the Chisholm Trail descriptions of Abilene, KS passed - the round 3 review)
    adj = town_states(list(mine), [re.sub(r"#", " ", str(text or ""))])
    both = {t for t, sts in adj.items() if sts & mine[t]}
    for town, state in towns:
        for n, own in mine.items():
            if n not in both and state not in own and not _said_place(state, said) and (
                    town == n or n in town.split()):
                return (f"another place: '{town.title()}, {state.title()}' (a namesake of the line's {n.title()}, "
                        f"{' / '.join(sorted(s.title() for s in own))})")
    for town, sts in named.items():
        sts = {s for s in sts if not re.search(rf"(?<![a-z0-9]){re.escape(town)},?\s+{re.escape(s)}\s+city\b", low)}
        if sts and town not in both and not any(_said_place(s, said) for s in sts):
            own = mine[town]
            return (f"another place: '{town.title()} {' / '.join(sorted(s.title() for s in sts))}' (a namesake of the line's "
                    f"{town.title()}, {' / '.join(sorted(s.title() for s in own))})")
    return None


_HOME = {}


def _home_codes(states):
    """{admin-1 code} of these state names (frozenset, lower case) - once per set: place_reason asks it for every hit"""
    if states not in _HOME:
        _HOME[states] = frozenset(code for code, ns in (gazetteer().get("admin1") or {}).items() if ns & states)
    return _HOME[states]


def namesake_reason(text, line_places, said_names, paired=None):
    """the namesake test alone (_namesake) on any text - a hit's description (footage round 3, gap 2(c): fetch reads the search's
    free snippet and the downloaded video's description with it, never place_reason's other rules: a description lists many
    places) -> the reason or None"""
    if not line_places or not text:
        return None
    return _namesake(text, list(dict.fromkeys(line_places)), {str(s).lower() for s in said_names}, paired,
                     title_places(text)[2])


def place_reason(text, line_places, said_names, paired=None):
    """a title / description that names ANOTHER place than the line's -> the reason, else None. Only on a line that names a place
    (line_places: its own places + the video's setting). Refused: a town of the line's name in another state than the one the
    voice-over / the plan puts it in ("Abilene, Kansas" for Abilene, Texas - paired = town_states: a town no text pairs with a
    state is never called a namesake: the Learjet video's "Austin, TX" was refused for "a Sunday morning in Austin" while its own
    search said "Austin Texas", the fix-up review 2026-11-11); a town / county / lake the voice-over never says while the title
    names none of the line's local places (Amarillo, Sam Rayburn Lake, Shackelford County for Abilene; a town of TOWN_FILE named
    with its own region: a Pflugerville street, Dover for the White Sea - member report 2026-11-10); a country / state the
    voice-over never says while the title names none of the line's places nor a town the voice-over says (a Kansas wind farm for
    the Texas grid, Crimea or England for the White Sea - never "Take-Off Austin, TX" on a line that says Austin). said_names =
    every name the voice-over says (lower case). Footage round 3, gap 7: the namesake also without a comma / inside a longer name
    (_namesake: "Abilene Kansas drone 4K", "Old Abilene Town, Kansas"), another direction part of a state the line names a part of
    ("North Texas" for "West Texas"), a town before a TOWN_AFTER word ("Austin Downtown & Texas Capitol"), a bare town of the
    line's own state ("Amarillo Drone Footage 4K")."""
    if not line_places:
        return None
    g = gazetteer()
    said = {str(s).lower() for s in said_names}
    lp = list(dict.fromkeys(line_places))
    # gap 7(c): the line's own states (a state it names, the state of its "West Texas", the state the voice-over / the plan puts its
    # town in) -> their admin-1 codes: a bare town of them in the title is read as a place
    states = set(g["postal"].values())
    home_st = set()
    for n in lp:
        nl = n.lower()
        home_st |= ({nl, place_core(nl)} & states) | set((paired or {}).get(nl) or ())
    home = _home_codes(frozenset(home_st)) if home_st else ()
    local, region, towns = title_places(text, home)
    why = _namesake(text, lp, said, paired, towns)
    if why:
        return why
    other = sorted(p for p in local if not _said_place(p, said))
    line_local = [n for n in lp if n.lower() not in g["names"]]
    if other and line_local and not any(has_name(text, n) for n in line_local):
        return f"another place: {', '.join(x.title() for x in other)} (the line names {', '.join(line_local)})"
    # gap 7(a): another direction part of a state the line names a part of ("North Texas" for "West Texas") - unless the title
    # names a local place of the line or the line's own part too ("Fort Worth, North Texas skyline", "West Texas and North Texas
    # storms"). Exact names, never _said_place (it calls 'north texas' said when 'texas' is); a line naming the whole state only
    # (Texas: the Stargate sample's shot 10) is unchanged
    dparts = {}
    for n in lp:
        if _DIRPART.fullmatch(n.lower()) and place_core(n):
            dparts.setdefault(place_core(n), []).append(n.lower())
    wrong = [p for p in sorted(region) if _DIRPART.fullmatch(p) and p not in said and place_core(p) in dparts
             and not any(_DIRGROUP[_DIRPART.fullmatch(p).group(1)] & _DIRGROUP[_DIRPART.fullmatch(d).group(1)]
                         for d in dparts[place_core(p)])]
    if wrong and not any(has_name(text, n) for n in line_local) and not any(has_name(text, d) for ds in dparts.values()
                                                                             for d in ds):
        return (f"another place: {', '.join(x.title() for x in wrong)} (the line names "
                f"{', '.join(d.title() for ds in dparts.values() for d in ds)})")
    other = sorted(p for p in region if not _said_place(p, said))
    if other and not any(has_name(text, n) for n in lp) and not any(_said_place(p, said) for p in local):
        return f"another place: {', '.join(x.title() for x in other)} (the line names {', '.join(lp)})"
    return None                                    # (a title naming a town the voice-over says: its state is that town's)


# ---------------------------------------------------------------- countries (2026-11-16, bug mwf3kh6m: a non-English plan made
# before its English caption). Its line names its place in its own language ('En Floride', 'Hoy en Alemania': no place the gazetteer
# knows) and a Philippines clip stood in for the Florida line. Its planner's English searches name the place - but read as the
# line's own places they refused right clips ("North Texas" for "West Texas" searches, "Wall Street ..." for "New York financial
# district", glued names like 'Asian City Skyline' as places): only their COUNTRIES count (fetch._search_countries)
def _add_cc(out, cs, n):
    for c in sorted(cs):
        ns = out.setdefault(c, [])
        if n not in ns:
            ns.append(n)


def text_countries(text, search=False):
    """the countries a title or a planner's English search names -> {ISO code: [the names read, lower case]}: the countries /
    states / "West Texas" / England title_places reads (a title's town counts only with its region, which is read). search=True
    (a line's own searches): also the first part of an "X and Y" name ('Mistaken Point Newfoundland'). A phrase naming no place
    the gazetteer knows ('Asian City Skyline', 'Great White Shark Seal Island'): none"""
    g = gazetteer()
    t, ncc, out = str(text or ""), g.get("ncc") or {}, {}
    region = title_places(t)[1]
    for n in sorted(region):
        _add_cc(out, ncc.get(n, ()), n)
    if search:
        low = " " + re.sub(r"[^a-z0-9' -]", " ", t.lower()) + " "
        for n in sorted(g["names"]):
            a = n.split(" and ")[0]
            if a != n and len(a) > 3 and f" {a} " in low and n not in region:
                _add_cc(out, ncc.get(n, ()), a)
    return out


def town_countries(text):
    """the countries of the towns / states / provinces of TOWN_FILE a planner's English search writes with a capital ('Tokyo
    skyline night aerial', 'Marseille old port') - never an everyday word ('Nice', 'Reading') nor a name text_countries reads ("New
    York" is no York) -> {ISO code: [names]}. Often a glued name on this PC's real searches ('Darwin Island', 'Barro Colorado',
    'Rio Indio', 'West Indian': a region of Cameroon): fetch._search_countries lets one more country through by it, it never turns
    the country rule on"""
    g = gazetteer()
    t, out = str(text or ""), {}
    sp = _tok_spans(t)
    gaps = [t[sp[k][3]:sp[k + 1][2]] for k in range(len(sp) - 1)]
    taken = [False] * len(sp)
    for size in (4, 3, 2, 1):                           # (the longest names first, never overlapping: "New York" is no York)
        for a in range(len(sp) - size + 1):
            if any(taken[a:a + size]) or not all(re.fullmatch(r"[\s.\-]*", gaps[k]) for k in range(a, a + size - 1)):
                continue
            key = " ".join(w[0] for w in sp[a:a + size])
            if key in g["names"]:                       # (text_countries' own)
                taken[a:a + size] = [True] * size
                continue
            if key in g["everyday"] or not (sp[a][1][:1].isupper()
                                            and all(w[1][:1].isupper() or w[0] in _PARTICLES for w in sp[a:a + size])):
                continue
            codes = set((g.get("towns") or {}).get(key, ())) | set((g.get("a1name") or {}).get(key, ()))
            if codes:
                taken[a:a + size] = [True] * size
                _add_cc(out, {x.split(".")[0] for x in codes}, key)
    return out


def country_reason(text, countries, video=()):
    """a title that names a country - or a state / province of one (text_countries) - outside `countries` ({ISO code: [names]}:
    fetch._search_countries, a line's first 2 searches) and none of them -> the reason, else None. A title naming none passes
    ('Wall Street stock exchange trading floor 4K' for 'New York financial district'), so does a place of the same country
    ('North Texas' / 'South Texas' for 'West Texas' searches), a country of either search ('Tokyo, Japan skyline' when one
    names Tokyo, the other Shanghai) and one the video names elsewhere (video: ISO codes - fetch._video_countries, as a place
    the voice-over says anywhere passes place_reason)"""
    if not countries or not text:
        return None
    tc = text_countries(text)
    if not tc or any(c in countries for c in tc) or all(c in video for c in tc):
        return None
    other = sorted({n for c, ns in tc.items() if c not in video for n in ns})
    mine = sorted({n for ns in countries.values() for n in ns})
    return (f"another place: {', '.join(x.title() for x in other)} (another country than the line's searches name"
            + (f": {', '.join(x.title() for x in mine)})" if mine else ")"))


# ---------------------------------------------------------------- a place's ENGLISH name (2026-11-17, the Smart finder x F2 notes)
# A non-English voice-over names its places in its own language ('En Floride', 'Hoy en Alemania', 'in Brasilien') and every match
# against English words missed them: the literal stock rule refused a 'florida' stock clip for 'Floride' (fetch stage 5.4), the
# library's rows - their names / places are English - could not be judged. EXONYMS = the countries and states / provinces of the
# map files in the studio's languages (Natural Earth's own NAME_DE / _ES / _FR / _NL / _PT / _AR / _IT fields) + the big places
# and common names below - local files only, read once a process, never a network call. Only the names of a non-English video
# are read through it (fetch._en_names, smartlib's line reading): an English video never reaches it.
# Its review (2026-11-17): everyday words were read as places - "Para entender" Pará, "Seul un requin" Seoul, "Manche Arbeiter"
# the English Channel, "دعم مالي" (financial support) Mali - and right names replaced ("Granada" Grenada, "Salvador" El Salvador,
# "Myanmar" Burma). Now: ONE table a language (a map file's NAME_FR only for French: 'Island' is Iceland in German alone, 'Seul'
# Seoul in Portuguese / Italian alone); a word written at the head of a sentence is no name (english_places - name_runs' rule);
# never an everyday word (GAZ_SKIP, the town file's everyday words, _AR_STOP for Arabic, which has no capitals); a map-file name
# never replaces a name the English gazetteer writes the same way (a country's / state's own English name, _EXO_KEEP's towns)
EXO_LANGS = ("de", "es", "fr", "nl", "pt", "ar", "it")       # the studio's languages (pt-BR reads pt) + Italian: vlang names it too
# English name: its names in those languages (| between; the same spelling in English needs none; "xx yy=Name" = in those
# languages only - an everyday word in another, accents off: 'Manche' is the Channel in French, "some" in German; Spanish
# 'Seúl' would key French "seul"). Cities, regions, seas,
# mountains, continents, landmarks and the sky's names a voice-over says - the countries and the map files' states come by themselves.
# Left out on purpose: German 'Erde' (also "soil", and German writes every noun with a capital), Arabic الأرض ("the ground"),
# سيول ("floods"), البندقية ("the rifle"), جدة ("grandmother")
_EXO_HAND = """
London: Londres | Londen | Londra | لندن
Paris: París | Parigi | باريس
Rome: de=Rom | Roma | روما
Moscow: Moskau | Moscú | Moscou | Moskou | Moscovo | it=Mosca | موسكو
Beijing: Peking | Pekín | Pékin | Pequim | Pechino | بكين
Cairo: Kairo | El Cairo | Le Caire | Caire | Caïro | Il Cairo | القاهرة
Vienna: Wien | Viena | Vienne | Wenen | فيينا
Munich: München | Múnich | Munique | Monaco di Baviera | ميونخ
Cologne: Köln | es it=Colonia | Keulen | pt=Colônia | pt=Colónia | كولونيا
Warsaw: Warschau | Varsovia | Varsovie | Varsóvia | Varsavia | وارسو
Prague: Prag | Praga | Praag | براغ
Lisbon: Lissabon | Lisboa | Lisbonne | Lisbona | لشبونة
Brussels: Brüssel | Bruselas | Bruxelles | Brussel | Bruxelas | بروكسل
Geneva: Genf | Ginebra | Genève | Genebra | Ginevra | جنيف
Venice: Venedig | Venecia | Venise | Venetië | Veneza | Venezia
Florence: Florenz | Florencia | Florença | Firenze | فلورنسا
Naples: Neapel | Nápoles | Napels | Napoli | نابولي
Milan: Mailand | Milán | Milaan | Milão | Milano | ميلانو
Turin: Turín | Turijn | Turim | Torino | تورينو
Athens: Athen | Atenas | Athènes | nl=Athene | Atene | أثينا
Copenhagen: Kopenhagen | Copenhague | Copenhaga | Copenaghen | كوبنهاغن
Stockholm: Estocolmo | Stoccolma | ستوكهولم
Edinburgh: Edimburgo | Édimbourg | إدنبرة
Barcelona: Barcelone | Barcellona | برشلونة
Seville: Sevilla | Séville | Sevilha | Siviglia | إشبيلية
Antwerp: Antwerpen | Amberes | Anvers | Antuérpia | Anversa
The Hague: Den Haag | La Haya | La Haye | Haia | it=Aia | لاهاي
Hamburg: Hamburgo | Hambourg | Amburgo | هامبورغ
Berlin: Berlín | Berlim | Berlino | برلين
Madrid: مدريد
Istanbul: Estambul | Istanboel | Istambul | إسطنبول
Jerusalem: Jerusalén | Jérusalem | Jeruzalem | Jerusalém | Gerusalemme | القدس
Mecca: Mekka | La Meca | La Mecque | Mecque | Meca | La Mecca | مكة | مكة المكرمة
Damascus: Damaskus | Damasco | fr=Damas | دمشق
Baghdad: Bagdad | Bagdá | Bagdade | بغداد
Tehran: Teheran | Teherán | Téhéran | Teerã | Teerão | طهران
Riyadh: Riad | Riyad | Riade | الرياض
Dubai: Dubaï | Dubái | دبي
Abu Dhabi: أبوظبي | أبو ظبي
Doha: الدوحة
Beirut: Beyrouth | Beirute | بيروت
Jeddah: Djeddah | Yeda
Marrakesh: Marrakech | Marrakesch | Marraquexe | مراكش
Casablanca: الدار البيضاء
Saint Petersburg: Sankt Petersburg | San Petersburgo | Saint-Pétersbourg | Sint-Petersburg | São Petersburgo | San Pietroburgo | سانت بطرسبرغ
New York: Nueva York | Nova Iorque | Nova York | نيويورك
New Orleans: Nueva Orleans | Nouvelle-Orléans | La Nouvelle-Orléans | Nova Orleães | نيو أورليانز
Los Angeles: لوس أنجلوس
Washington: واشنطن
Mexico City: Mexiko-Stadt | Ciudad de México | Cidade do México | Città del Messico | مكسيكو سيتي
Havana: Havanna | La Habana | Habana | La Havane | Havane | Avana | هافانا
Montreal: Montréal | مونتريال
Tokyo: Tokio | Tóquio | طوكيو
Seoul: es=Seúl | Séoul | pt it=Seul
Shanghai: Shanghái | Xangai | شانغهاي
Hong Kong: هونغ كونغ
Rio de Janeiro: ريو دي جانيرو
Cape Town: Kapstadt | Ciudad del Cabo | Kaapstad | Cidade do Cabo | Città del Capo | كيب تاون
England: Inglaterra | Angleterre | Engeland | Inghilterra | إنجلترا
Scotland: Schottland | Escocia | Écosse | Schotland | Escócia | Scozia | اسكتلندا
Wales: es=Gales | Pays de Galles | Galles | País de Gales | ويلز
Northern Ireland: Nordirland | Irlanda del Norte | Irlande du Nord | Noord-Ierland | Irlanda do Norte | Irlanda del Nord | أيرلندا الشمالية
Great Britain: Großbritannien | Gran Bretaña | Grande-Bretagne | Groot-Brittannië | Grã-Bretanha | Gran Bretagna | بريطانيا العظمى | بريطانيا
Netherlands: Holland | Holanda | Hollande | Olanda | هولندا
United States: EE. UU. | EEUU | EUA | الولايات المتحدة الأمريكية
America: Amerika | América | Amérique | أمريكا
Bavaria: Bayern | Baviera | Bavière | Beieren | بافاريا
Normandy: Normandie | Normandía | Normandië | Normandia | نورماندي
Brittany: Bretagne | Bretaña | Bretanha | Bretagna
Siberia: Sibirien | Sibérie | Siberië | Sibéria | سيبيريا
Scandinavia: Skandinavien | Escandinavia | Scandinavie | Scandinavië | Escandinávia | إسكندنافيا
Patagonia: Patagonie | Patagônia | باتاغونيا
Sahara: الصحراء الكبرى
Amazon: Amazonie | Amazonía | Amazônia | Amazone | Amazzonia | الأمازون
Alps: Alpen | Alpes | Alpi | جبال الألب
Andes: Anden | it=Ande | جبال الأنديز
Himalayas: Himalaya | Himalaia | جبال الهيمالايا
Rocky Mountains: Montañas Rocosas | Rocheuses | Montagnes Rocheuses | Montanhas Rochosas | Montagne Rocciose | جبال روكي
Mount Everest: Monte Everest | Mont Everest | إيفرست | جبل إيفرست
Mediterranean: Mittelmeer | Mediterráneo | Méditerranée | Middellandse Zee | Mediterrâneo | Mediterraneo | البحر الأبيض المتوسط | البحر المتوسط
Atlantic: Atlantik | Atlántico | Atlantique | Atlantische Oceaan | Atlântico | Atlantico | المحيط الأطلسي
Pacific: Pazifik | Pacífico | Pacifique | Stille Oceaan | Grote Oceaan | Pacifico | المحيط الهادئ
Indian Ocean: Indischer Ozean | Océano Índico | Océan Indien | Indische Oceaan | Oceano Índico | Oceano Indiano | المحيط الهندي
Arctic: Arktis | Ártico | Arctique | Artico | القطب الشمالي
Red Sea: Rotes Meer | Mar Rojo | Mer Rouge | Rode Zee | Mar Vermelho | Mar Rosso | البحر الأحمر
Black Sea: Schwarzes Meer | Mar Negro | Mer Noire | Zwarte Zee | Mar Nero | البحر الأسود
Dead Sea: Totes Meer | Mar Muerto | Mer Morte | Dode Zee | Mar Morto | البحر الميت
North Sea: Nordsee | Mar del Norte | Mer du Nord | Noordzee | Mar do Norte | Mare del Nord | بحر الشمال
Baltic: Ostsee | Mar Báltico | Mer Baltique | Baltique | Oostzee | Mar Baltico | بحر البلطيق
Caribbean: Karibik | Caribe | Caraïbes | Caraïben | Caraíbas | Caraibi | البحر الكاريبي
English Channel: Ärmelkanal | Canal de la Mancha | fr=Manche | Het Kanaal | Canal da Mancha | Canale della Manica | القناة الإنجليزية
Persian Gulf: Persischer Golf | Golfo Pérsico | Golfe Persique | Perzische Golf | Golfo Persico | الخليج العربي | الخليج الفارسي
Gulf of Mexico: Golf von Mexiko | Golfo de México | Golfe du Mexique | Golf van Mexico | Golfo do México | Golfo del Messico | خليج المكسيك
Europe: Europa | أوروبا
Africa: Afrika | África | Afrique | أفريقيا | إفريقيا
Asia: Asien | Asie | Azië | Ásia | آسيا
North America: Nordamerika | América del Norte | Norteamérica | Amérique du Nord | Noord-Amerika | América do Norte | America del Nord | أمريكا الشمالية
South America: Südamerika | América del Sur | Sudamérica | Amérique du Sud | Zuid-Amerika | América do Sul | America del Sud | أمريكا الجنوبية
Latin America: Lateinamerika | América Latina | Latinoamérica | Amérique latine | Latijns-Amerika | أمريكا اللاتينية
Middle East: Naher Osten | Nahost | Oriente Medio | Medio Oriente | Moyen-Orient | Midden-Oosten | Oriente Médio | الشرق الأوسط
Oceania: Ozeanien | Oceanía | Océanie | Oceanië | أوقيانوسيا
Eiffel Tower: Eiffelturm | Torre Eiffel | Tour Eiffel | Eiffeltoren | برج إيفل
Statue of Liberty: Freiheitsstatue | Estatua de la Libertad | Statue de la Liberté | Vrijheidsbeeld | Estátua da Liberdade | Statua della Libertà | تمثال الحرية
Great Wall: Chinesische Mauer | Gran Muralla | Grande Muraille | Chinese Muur | Grande Muralha | Grande Muraglia | سور الصين العظيم
Niagara Falls: Niagarafälle | Cataratas del Niágara | Chutes du Niagara | Niagarawatervallen | Cataratas do Niágara | Cascate del Niagara | شلالات نياغرا
Colosseum: Kolosseum | Coliseo | Colisée | Coliseu | Colosseo | الكولوسيوم
Pyramids: Pyramiden | Pirámides | Pyramides | Piramides | Pirâmides | Piramidi | الأهرامات
Acropolis: Akropolis | Acrópolis | Acropole | Acrópole | Acropoli | الأكروبوليس
Kremlin: Kreml | Cremlino | الكرملين
White House: Weißes Haus | Casa Blanca | Maison Blanche | Witte Huis | Casa Branca | Casa Bianca | البيت الأبيض
Pentagon: Pentágono | Pentagone | Pentagono | البنتاغون
Suez Canal: Sueskanal | Suezkanal | Canal de Suez | Suezkanaal | Canale di Suez | قناة السويس
Panama Canal: Panamakanal | Canal de Panamá | Canal de Panama | Panamakanaal | Canal do Panamá | Canale di Panama | قناة بنما
Earth: es=Tierra | fr=Terre | nl=Aarde | pt it=Terra
Moon: de=Mond | es it=Luna | fr=Lune | nl=Maan | pt=Lua | القمر
Sun: de=Sonne | fr=Soleil | nl=Zon | it=Sole | الشمس
Milky Way: Milchstraße | Vía Láctea | Voie lactée | Melkweg | Via Láctea | Via Lattea | درب التبانة
"""
_EXO, _EXOL = {}, threading.Lock()
_AR = re.compile(r"[؀-ۿ]")                    # an Arabic letter: no capitals there - a name is known by its words alone
_AR_MARK = re.compile(r"[ً-ٰٟـ]")    # its vowel marks and the tatweel (never part of the name)
_ELISION = re.compile(r"^(?:l|d|qu|jusqu|lorsqu|puisqu|dell|all|nell|sull|dall|degl|un)['’]", re.I)   # l'Allemagne, dell'Italia
# a map file's foreign name that is a big place of its own as written - or a first name - stays as said (2026-11-17 review):
# Spanish / Portuguese 'Granada' is the Spanish city before Grenada, 'Salvador' the Brazilian city (French for El Salvador),
# 'Vitória' a Brazilian city before Australia's Victoria, 'Maurice' (French for Mauritius) a first name, Dutch 'Norfolk' the
# English county before Norfolk Island, 'Santa Lucía' a town of many countries before Saint Lucia. Not the whole town file:
# 'França' would stay Franca, 'Líbano' Líbano, 'Tailandia', 'Singapur', 'Pekín', 'Nederland' too - each a town of its own
_EXO_KEEP = {"granada", "salvador", "vitoria", "maurice", "norfolk", "santa lucia"}


def _exo_key(s):
    """a name as the exonym table keys it: lower case, accents and Arabic vowel marks off, hamza forms as one, - and ' as spaces"""
    t = unicodedata.normalize("NFKD", _AR_MARK.sub("", str(s or "")).replace("’", "'"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[-'.]+", " ", t).split())


# Arabic has no capitals: these words name a place by their letters and say something else far more often (2026-11-17 review) -
# مالي "financial" (Mali), بنين "boys" (Benin), قطر "diameter" (Qatar), مين "who" (Maine), جدة "grandmother" (Jeddah), الأرض
# "the ground" (Earth), سيول "floods" (Seoul), البندقية "the rifle" (Venice), بهار "spice" (Bihar), الشمالية الغربية "the
# north-western" (North West), إقليم شمالي "a northern province" (Northern Territory): never a place, glued or not
_AR_STOP = {_exo_key(w) for w in ("مالي", "بنين", "قطر", "مين", "جدة", "الأرض", "سيول", "البندقية", "بهار", "الشمالية الغربية",
                                  "إقليم شمالي")}
_AR_SHORT = {_exo_key(w) for w in ("مصر", "دبي", "مكة")}   # the 3-letter names that may carry a glued "in / and" (بمصر, ودبي)
# Morocco - but never right after the words of the sunset prayer's time ("صلاة المغرب", "بعد المغرب"): the prayer, not the country
_AR_AFTER = {_exo_key("المغرب"): {_exo_key(w) for w in ("صلاة", "أذان", "بعد", "قبل", "وقت", "موعد")}}
_SENT_END = re.compile(r"[!?…]")
_EXO_TOK = re.compile(r"[^\s,.;:!?()\[\]\"«»“”]+")


def _tables():
    """{language: {key (_exo_key): English name}} + "*" (every language: a voice-over language with no table of its own) - the
    map files' countries (NAME_xx -> the plainest English name: the fewest words, then NAME_EN, NAME, NAME_LONG, NAME_CIAWF -
    "United States", "Myanmar", never CIAWF's "Burma" for it) and states / provinces (name_xx -> name_en), each in its own
    language's table, then _EXO_HAND (an "xx=" name in its languages only). Never a key: an everyday word (GAZ_SKIP, the town
    file's everyday words, _AR_STOP), _EXO_KEEP, a map-file name the English gazetteer writes the same way for another place (a
    country's NAME / NAME_EN / NAME_LONG, a state's name_en: "Cabo Verde" stays as said); a key two places share in one table
    (Saint-Martin / Sint Maarten) is left out of it. Read once a process; no map file: the hand table alone"""
    with _EXOL:
        if _EXO:
            return _EXO
        tabs = EXO_LANGS + ("*",)
        out, amb = {lg: {} for lg in tabs}, {lg: set() for lg in tabs}

        def put(lg, k, en, hand=False):
            t, a = out[lg], amb[lg]
            if hand:                                   # (the hand table wins: "Vienne" is Vienna)
                t[k] = en
                a.discard(k)
            elif k in a:
                return
            elif k not in t or t[k] == en:
                t[k] = en
            else:
                a.add(k)
                t.pop(k, None)
        g = gazetteer()
        never = set(GAZ_SKIP) | set(g.get("everyday") or ()) | _EXO_KEEP | _AR_STOP
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "maps", "geo")
        props = {}
        for fn in ("countries50m.geojson", "admin1_50m.geojson"):
            try:
                feats = json.load(open(os.path.join(base, fn), encoding="utf-8"))["features"]
                props[fn] = [f.get("properties") or {} for f in feats if isinstance(f, dict)]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                props[fn] = []
        written = ({_exo_key(p.get(k)) for p in props["countries50m.geojson"] for k in ("NAME", "NAME_EN", "NAME_LONG")}
                   | {_exo_key(p.get("name_en")) for p in props["admin1_50m.geojson"]}) - {""}
        for fn, key, ens in (("countries50m.geojson", "NAME_%s", ("NAME_EN", "NAME", "NAME_LONG", "NAME_CIAWF")),
                             ("admin1_50m.geojson", "name_%s", ("name_en", "name"))):
            for p in props[fn]:
                en = [str(p.get(k) or "").strip() for k in ens if str(p.get(k) or "").strip()]
                if fn.startswith("countries"):         # (the plainest: "United States", never "Dem. Rep. Congo")
                    en = [v for v in en if not re.search(r"[.,]", v)] or en
                    en = [en[i] for i in sorted(range(len(en)), key=lambda i: (len(en[i].split()), i))]
                if not en:
                    continue
                en = en[0]
                for lg in EXO_LANGS:
                    k = _exo_key(p.get(key % (lg.upper() if fn.startswith("countries") else lg)))
                    if k and k not in never and not (k in written and k != _exo_key(en)):
                        put(lg, k, en)
                        put("*", k, en)
        for line in _EXO_HAND.strip().splitlines():
            en, _, alts = line.partition(":")
            for a in alts.split("|"):
                lgs, _, nm = a.strip().rpartition("=")
                k = _exo_key(nm)
                if not k or k in _AR_STOP:
                    continue
                for lg in [x for x in lgs.split() if x in EXO_LANGS] or list(EXO_LANGS):
                    put(lg, k, en.strip(), hand=True)
                put("*", k, en.strip(), hand=True)
        _EXO.update(out)
        return _EXO


def exonyms(lang=None):
    """{key (_exo_key): English name} of a voice-over language (vlang's code: "fr", "pt" ...): its own table; another language,
    "" (one vlang has no words for) or None: every language's names ("*")"""
    t = _tables()
    return t[lang] if lang in EXO_LANGS else t["*"]


def english_name(name, lang=None):
    """a place / common name of a non-English voice-over -> its English name ('Floride' -> 'Florida', 'Allemagne' -> 'Germany',
    'Brasilien' -> 'Brazil', 'la Tour Eiffel' -> 'Eiffel Tower'); "" = the table does not know it (a name that reads the same in
    English: 'Tesla', 'Texas' - one it has no entry for, an everyday word, a name the English gazetteer writes the same way:
    'Granada', 'Myanmar'). lang = the voice-over's language (its own table: exonyms). An Arabic word with "and / in / to / so /
    like" glued on reads without it when the rest has 4 letters or more (or is one of _AR_SHORT: Egypt, Dubai, Mecca) and is no
    _AR_STOP word - "بقطر" says "with a diameter of", "وجدة" is the town of Oujda"""
    n = str(name or "").strip()
    k = _exo_key(_ELISION.sub("", n))
    if len(k) < 3:                                       # ("Un", "La", "EU": never a place of the table)
        return ""
    ex = exonyms(lang)
    if not _AR.search(n):
        return ex.get(k, "")
    if k in _AR_STOP:
        return ""
    if k in ex:
        return ex[k]
    r = k[1:]
    if k[0] in "وبلفك" and r not in _AR_STOP and (len(r) > 3 or r in _AR_SHORT) and r in ex:
        return ex[r]
    return ""


def english_places(text, lang=None, named=None):
    """the exonyms a non-English text SAYS -> [(as written, English name)], the longest first, never overlapping: a name of up to
    5 words, its first and last word written with a capital in a script that has them ('Statue de la Liberté', 'Mer du Nord',
    'l'Allemagne'); a one-word name only when its capital is no sentence's first letter (name_runs' rule: "Para entender ..." is
    no Pará, "Seul un requin ..." no Seoul) - or `named` holds it (the words the voice-over writes with a capital mid-sentence
    somewhere: a shot's words may begin mid-sentence) -, never an English place word right after another capitalised word ('Long
    Island' is no Iceland in German). Arabic by its words alone ('في فلوريدا', 'وفلوريدا'), "المغرب" never after the words of the
    sunset prayer's time. lang = the voice-over's language (its own table: exonyms)"""
    s = str(text or "")
    named = set(named or ())
    toks, last, prev = [], 0, ""                       # toks: (word, its capital may be its sentence's, the gap before it)
    for m in _EXO_TOK.finditer(s):
        raw = m.group(0).strip("'’")
        gap, last = s[last:m.start()], m.end()
        w = _ELISION.sub("", raw)
        if not w:
            continue
        head = (not toks or bool(_SENT_END.search(gap))
                or ("." in gap and not (len(prev) <= 2 or (prev.isupper() and len(prev) <= 4))))   # (not "EE. UU.", "St.")
        toks.append((w, head and w == raw, gap))       # (an elided word's capital is its own: "L'Allemagne est ...")
        prev = raw
    ar = lambda i: bool(_AR.search(toks[i][0]))
    cap = lambda i: ar(i) or toks[i][0][:1].isupper()
    up = lambda i: ar(i) or (toks[i][0][:1].isupper() and (not toks[i][1] or _exo_key(toks[i][0]) in named))
    out, taken = [], [False] * len(toks)
    for size in (5, 4, 3, 2, 1):
        for a in range(len(toks) - size + 1):
            b = a + size - 1
            if any(taken[a:b + 1]) or not ((up(a) if size == 1 else cap(a)) and cap(b)):
                continue
            if size == 1 and a and not ar(a) and PLACE_WORD.fullmatch(toks[a][0]) and cap(a - 1) and not toks[a][2].strip():
                continue                               # ('Long Island': an English name as written)
            if size == 1 and a and ar(a) and _exo_key(toks[a - 1][0]) in _AR_AFTER.get(_exo_key(toks[a][0]), ()):
                continue                               # ("صلاة المغرب": the sunset prayer)
            raw = " ".join(t[0] for t in toks[a:b + 1])
            en = english_name(raw, lang)
            if en:
                taken[a:b + 1] = [True] * size
                out.append((a, raw, en))
    return [(raw, en) for _, raw, en in sorted(out)]


# ---------------------------------------------------------------- species in titles (footage round 3, gap 12 - the C2 shark case)
# fetch's title test took ONE shared word ('shark') and whole names came only from capitalised voice-over words: "Tiger Shark Attack"
# and "Megalodon vs Great White Shark" passed a great-white line, while "Hammerhead school Galapagos 4K" died in the subject filter
# (no 'shark' in its title). An animal video's species are said in lower case ("a great white breaches"): read here as
# "<modifier(s)> <head>" phrases, each one a whole name. No head word = the rule is off (every other video exactly as before).
SPECIES_HEADS = frozenset("""shark whale dolphin porpoise ray stingray eel seal turtle tortoise crocodile alligator snake python
cobra viper lizard frog toad bear wolf fox cat eagle hawk falcon owl vulture parrot penguin spider scorpion ant bee wasp hornet
beetle butterfly moth octopus squid jellyfish crab lobster monkey ape deer antelope elk moose bison rhino hippo elephant giraffe
zebra horse fish salmon trout tuna orca""".split())
# a head's sibling species, as the modifier words before it (critic H: ONE table - gap 29's contrastive picture check takes its prompt
# names "<modifier> <head>" from here later, the first twelve being g4's set; gate never imports this module, so fetch / review hand
# them over). Gap 12 reads it twice: a title's "<word> Shark" is a species only when the word is a known one - this table or the
# video's own species (a held-out sweep of 43 great-white titles: the open parse refused 6 that name none, "Drone Captures Shark
# Hunting Seal", "Paddleboarder Shark Encounter", "Flying Sharks of South Africa"); and the ones that name their species WITHOUT the
# head ('hammerhead', 'mako', 'great white': _core_alone) - "Hammerheads at Cocos Island" names a hammerhead on a great-white line
# though nothing said "hammerhead shark". Megalodon is left out (gap 32: unfilmable). One name per species: the round 3 review took
# 'ragged tooth' out - it is the sand tiger's other name, and the table must never make one refuse the other
SPECIES_SIBLINGS = {"shark": ("great white", "tiger", "hammerhead", "whale", "bull", "mako", "blue", "oceanic whitetip", "nurse",
                              "lemon", "basking", "blacktip reef", "galapagos", "sand tiger", "thresher", "goblin", "greenland",
                              "sandbar", "silky", "dusky", "spinner", "bronze whaler", "sevengill", "sixgill",
                              "porbeagle", "angel", "zebra", "leopard", "wobbegong", "bonnethead", "cookiecutter", "megamouth",
                              "blacktip", "whitetip", "reef")}
# a sibling no camera ever filmed (gap 32): never a picture prompt (gap 29 reads SPECIES_SIBLINGS only), but still a species a title
# names - "Megalodon Shark Caught on Camera" is another species on a great-white line (the round 3 review: the voice-over says
# "the extinct megalodon" without 'shark', so no phrase read it, and the bare 'shark' counted as evidence for a CGI clip)
SPECIES_UNFILMED = {"shark": ("megalodon",)}
# a 2-word sibling that is its own species, never the species of its last word (the round 3 review: "Sand Tiger Shark Feeding" passed
# a tiger-shark line) - unlike "scalloped hammerhead" = a hammerhead, "great white" = "white shark"
_SP_OWN = {frozenset({"sand", "tiger"})}
SPECIES_ADJ = set("""great big bigger biggest giant giants huge massive large larger largest small smallest tiny baby babies young
juvenile adult female male mother pregnant hungry angry aggressive deadly dangerous scary terrifying monster rare real wild
prehistoric ancient extinct apex lone curious friendly famous legendary rogue man eating maneating crazy insane epic amazing
incredible beautiful cute first last only killer""".split())
# words that never name a species ALONE (a colour, an everyday word, an animal that is only a modifier: 'tiger', 'bull', 'whale')
_ALONE_NOT = (set(COMMON) | set(NAME_STOP) | SPECIES_HEADS | SPECIES_ADJ | set("""white black blue grey gray brown red green
yellow golden silver tiger bull lemon nurse reef sand angel carpet zebra leopard bamboo cat dog cow horse goat bat lion killer
sperm polar sun sea ghost spinner silky dusky basking sleeper swell saw horn galapagos greenland sandbar whaler tooth""".split()))
_SP_BREAK = set("vs versus v x and or with & of from in at on near off".split())
# words before a head that never start a species name - a count, a size compared, a state, a group of species (the round 3 review:
# "Some sharks never stop swimming", a must_show "Multiple sharks circling", "Baleen whales filter krill" made 'some' / 'multiple' /
# 'baleen' a species of the video, and every "Some ..." / great-white / humpback title was refused on its lines) - a parse stop
_SP_NOTSP = set("""some several multiple numerous countless hundred hundreds thousand thousands million millions billion billions
smaller bigger larger tagged hooked caught circling baleen toothed""".split())
# scene / broadcaster words before a head end the phrase ("Discovery Shark Week", "underwater shark footage") - a parse stop list
# ONLY, never a refusal (gap 10's broadcaster list and its scope are Rona's call)
_SP_SCENE = set("""underwater ocean sea deep water waters diving dive divers swimming swim feeding hunting attack attacks cage scuba
footage video videos documentary encounter encounters close slow motion drone aerial epic 4k hd uhd nature wildlife earth planet
week day night man men people baby discovery bbc nat geo geographic national animal smithsonian pbs nova""".split())
_SP_FILLER = set("footage video videos 4k hd uhd fight fights battle attack who would win".split())
_VS = re.compile(r"\b(?:vs\.?|versus)(?=\s)")


def _sp_toks(text):
    """a text's words for the species parse: lower case, accents off, a possessive 's left out, every other sign its own token"""
    t = "".join(c for c in unicodedata.normalize("NFKD", str(text or "")) if not unicodedata.combining(c)).lower()
    return re.findall(r"[a-z]+|[^\sa-z]", re.sub(r"['’]s\b", "", t))


def species_head(subject, texts=()):
    """the animal a wildlife video is about, as its head noun -> "shark" ("Great White Shark", "Sharks of the Galapagos"); a cut
    subject without it (the Gemini planner's "Great White", plan_gemini.clean_subject) -> the head of the voice-over's "<subject
    words> <head>" phrase; "" = no animal subject: the species rule is off. texts = the voice-over: the head must be said there in
    lower case more often than capitalised inside a sentence - a team, a brand, an aircraft named after an animal ("San Jose Sharks",
    "Chicago Bears", "Dodge Viper", "Black Hawk": capitalised) never turns the rule on, nor does one "like a real viper" in its
    voice-over; the cut subject's words must be said in lower case too ("a great white breaches" - never "A Tiger Woods eagle")"""
    part = re.split(r"\b(?:of|in|at|from|on|off|and|vs|versus|with)\b", str(subject or ""), maxsplit=1, flags=re.I)[0]
    ws = [w for w in _words(part) if not w.isdigit()]
    head = _one(ws[-1]) if ws and _one(ws[-1]) in SPECIES_HEADS else ""
    if not head and ws and texts:
        rx = re.compile(r"(?<![a-z])" + r"\W+".join(map(re.escape, ws)) + r"\W+([a-z]+)")
        head = next((_one(m.group(1)) for t in texts for m in rx.finditer(" ".join(_words(t))) if _one(m.group(1)) in SPECIES_HEADS),
                    "")
        # (footage round 3, gap 12 review: a person / a brand named with an animal's words - the fallback took 'eagle' of "A Tiger
        # Woods eagle on the 13th"; an animal's cut subject is said in lower case: "when a great white breaches")
        if head and not any(re.search(r"(?<![A-Za-z])" + r"\W+".join(map(re.escape, ws)) + r"(?![A-Za-z])", str(t or ""))
                            for t in texts):
            return ""
    if head and texts:
        # (footage round 3, gap 12 review: a brand / team / aircraft named after an animal - one lower-case 'viper' turned the rule
        # on and refused its 'vs' titles. The head said in lower case must outnumber its capitalised uses inside a sentence; a
        # capital at the start of a sentence or a text counts as neither)
        lo = cap = 0
        for t in texts:
            t = str(t or "")
            for m in re.finditer(rf"(?<![A-Za-z]){re.escape(head)}s?(?![A-Za-z])", t, re.I):
                if m.group(0)[0].islower():
                    lo += 1
                elif re.search(r"[A-Za-z0-9,;'’]\s*$", t[:m.start()]):
                    cap += 1
        if lo <= cap:
            return ""
    return head


def species_in(text, head, title=False):
    """-> [(raw modifier words, key)] the "<m1> [m2] <head>(s)" phrases of a text: up to 2 words right before the head in one
    clause (a title: 1 - "Tiger Beach Bahamas Sharks" is no species; but "great X"), scene words, adjectives and places off the
    front ("a massive great white shark" -> ("great", "white")); key = the modifier words that are not adjectives ("great white" /
    "white" -> {"white"}): empty = no species ("huge shark", "Bahamas sharks")"""
    return [(raw, key) for _, _, raw, key in _species_at(_sp_toks(text), head, title)]


def _species_at(toks, head, title=False):
    """species_in on a text's tokens (_sp_toks) -> [(the token index its modifier words start at, the head's index, raw, key)]"""
    if not head:
        return []
    # (countries / states only, never towns: 'mako' is a Hungarian town - and never a sibling's own modifier, footage round 3, gap
    # 12 review: 'greenland' is a country AND a shark, so "Greenland Shark: the Oldest Vertebrate" named no species)
    names, sib = gazetteer()["names"], {w for s in SPECIES_SIBLINGS.get(head, ()) for w in s.split()}
    place = lambda w: w in names and w not in sib
    out = []
    for i, w in enumerate(toks):
        if _one(w) != head and w != head:
            continue
        pre = []
        for k in (i - 1, i - 2):
            if (k < 0 or not toks[k].isalpha() or toks[k] in NAME_STOP or toks[k] in _SP_BREAK
                    or toks[k] in _SP_NOTSP):
                break
            pre.insert(0, toks[k])
        while pre and (pre[0] in _SP_SCENE or place(pre[0])
                       or (pre[0] in SPECIES_ADJ and not (pre[0] == "great" and len(pre) == 2))):
            pre.pop(0)
        if pre and (pre[-1] in _SP_SCENE or place(pre[-1])):
            pre = []
        if title and len(pre) == 2 and pre[0] != "great":
            pre = pre[1:]
        out.append((i - len(pre), i, tuple(pre), frozenset(_one(m) for m in pre if m not in SPECIES_ADJ)))
    return out


def _core_alone(raw):
    """a species' modifier words name it without its head: two words ("great white"), or one word that is no everyday / colour /
    animal word ("hammerhead", "mako" - never "tiger", "whale", "bull")"""
    return len(raw) == 2 or (len(raw) == 1 and raw[0] not in _ALONE_NOT and len(raw[0]) > 3)


def _says_core(text, raw):
    toks, r = [_one(w) for w in _sp_toks(text)], [_one(w) for w in raw]
    return bool(r) and any(toks[i:i + len(r)] == r for i in range(len(toks) - len(r) + 1))


def _sp_match(a, b):
    """two species keys are one species ("white" = "great white"; "hammerhead" = "scalloped hammerhead") - never a _SP_OWN name
    and its last word ("sand tiger" is no "tiger")"""
    if a != b and (a in _SP_OWN or b in _SP_OWN):
        return False
    return a <= b or b <= a


def _alone(head, vsp):
    """{key: raw} the names that say a species without its head: the video's own species (vsp) and the head's siblings
    (SPECIES_SIBLINGS, SPECIES_UNFILMED) whose modifiers pass _core_alone - each whole, and a 2-word one's last word alone
    ("scalloped hammerhead" -> "hammerhead"); the longest first"""
    raws = list((vsp or {}).values()) + [tuple(m.split()) for m in SPECIES_SIBLINGS.get(head, ()) + SPECIES_UNFILMED.get(head, ())]
    out = {}
    for raw in sorted(raws, key=len, reverse=True):
        for r in ([raw] + ([raw[-1:]] if len(raw) == 2 else [])):
            key = frozenset(_one(m) for m in r if m not in SPECIES_ADJ)
            if key and _core_alone(r) and key not in out:
                out[key] = tuple(r)
    return out


def video_species(head, texts, subject="", vsp=None):
    """{key: raw} every species phrase the voice-over / the plan's must_shows (texts) / the subject say (the video's own species).
    A head with a sibling table keeps only the known ones (_known, as a title's): the subject's own phrase, or one that is a
    sibling - or one of vsp, the video's own (line_species) (footage round 3, gap 12 review: the open parse made 'some' of "Some
    sharks never stop swimming" and 'multiple' of a must_show "Multiple sharks circling" species of the video - every "Some ..." /
    "Great White ..." title of its species lines was then refused as another species)"""
    known = _known(head, vsp or {}) if SPECIES_SIBLINGS.get(head) else None
    out = {}
    for t, own in [(t, False) for t in texts or ()] + [(subject, True)]:
        for raw, key in species_in(t, head):
            if not key or not (own or known is None or any(_sp_match(key, k) for k in known)):
                continue
            if key not in out or len(raw) > len(out[key]):
                out[key] = raw
    return out


# two species phrases of one sentence that name one animal: "The Asian giant hornet, nicknamed the murder hornet", "The grizzly bear
# is a North American brown bear" - the gap between the first one's head and the second one's modifiers (_species_at tokens joined
# by spaces; up to 2 more words: "north"). A comma before 'or' only: "a great white shark or a tiger shark?" names two; "The tiger
# shark is a bigger fish than the great white shark" too (4 words)
_SP_ALIAS = re.compile(r"(?:(?:[,(] )?(?:nicknamed|(?:also )?known as|also called|aka|is an?)|, or) (?:(?:the|an?) )?(?:[a-z]+ ){0,2}")


def species_aliases(head, texts):
    """{key: {key, ...}} the video's species the voice-over / the must_shows give as one animal under two names (_SP_ALIAS) - each
    one the other's name too (footage round 3, gap 12 review: on "the first murder hornets were found in Washington State",
    "Asian Giant Hornet Found in Washington State" was refused as another species)"""
    out = {}
    for t in texts or ():
        toks = _sp_toks(t)
        ph = [p for p in _species_at(toks, head) if p[3]]
        for (_, a, _, ka), (b0, _, _, kb) in zip(ph, ph[1:]):
            if ka != kb and _SP_ALIAS.fullmatch(" ".join(toks[a + 1:b0]) + " "):
                out.setdefault(ka, set()).add(kb)
                out.setdefault(kb, set()).add(ka)
    return out


def line_species(head, said, ms, vsp, aliases=None):
    """{key: raw} the species THIS line names - the line's lower-case species phrase is a whole name: a phrase said over it or in
    its must_show ("the tiger shark"), or a species named by its modifier words alone ("a great white breaches", "scalloped
    hammerheads gather", "a hammerhead school") - {} = no species (or no head: the rule is off). Known phrases only (video_species);
    aliases = species_aliases: the other name of a species the line names is the line's too ("murder hornets" - "Asian giant
    hornet")"""
    if not head:
        return {}
    out = video_species(head, [said, ms], vsp=vsp)
    for key, raw in _alone(head, vsp).items():
        if not any(_sp_match(key, k) for k in out) and (_says_core(said, raw) or _says_core(ms, raw)):
            out[key] = raw
    for k, al in (aliases or {}).items():
        if any(_sp_match(k, o) for o in list(out)):
            for a in al:
                if a in (vsp or {}):
                    out.setdefault(a, vsp[a])
    return out


def _known(head, vsp):
    """{key} the species keys a title's "<modifier> <head>" may name: the head's siblings (SPECIES_SIBLINGS, SPECIES_UNFILMED) and
    the video's own species, each whole and a 2-word one's last word ("blacktip reef" -> "reef": a title keeps one modifier word)"""
    out = set()
    for raw in [tuple(s.split()) for s in SPECIES_SIBLINGS.get(head, ()) + SPECIES_UNFILMED.get(head, ())] + [
            tuple(r) for r in (vsp or {}).values()]:
        key = frozenset(_one(m) for m in raw if m not in SPECIES_ADJ)
        if key:
            out.add(key)
        if len(raw) == 2 and raw[-1] not in SPECIES_ADJ:
            out.add(frozenset({_one(raw[-1])}))
    return out


def title_species(text, head, vsp):
    """{key: raw} the species a title names: its "<modifier> <head>" phrases whose modifier is a KNOWN species (_known: never a verb
    or a person before the head - "Drone Captures Shark", "Paddleboarder Shark Encounter") and the names that say one alone
    (_alone)"""
    known = _known(head, vsp)
    found = {key: raw for raw, key in species_in(text, head, title=True) if key and key in known}
    for key, raw in _alone(head, vsp).items():
        if _says_core(text, raw) and not any(key <= k for k in found):
            for k in [k for k in found if k < key]:     # (a said 2-word name replaces the 1-word key it holds - the title cut
                found.pop(k)                            # kept only 'tiger' of "Sand Tiger Shark", the round 3 review)
            found[key] = raw
    return found


def species_named(text, head, lsp):
    """the title names one of the line's species, with or without its head word ("Massive Great White Breach", "Hammerhead school
    Galapagos 4K")"""
    return bool(head and lsp) and any(_sp_match(k, l) for k in title_species(text, head, lsp) for l in lsp)


def _sp_side(toks):
    """one side of a "X vs Y" title: up to 3 words next to the 'vs', never past a sign ("Shark Cage Diving: Expectations vs ...")"""
    out = []
    for w in toks[:3]:
        if not w.isalpha():
            break
        out.append(w)
    return out


def species_reason(text, head, lsp, vsp, line_text="", places=()):
    """a title (or a photo's title + description) naming ANOTHER species than the line's -> the reason ("Tiger Shark Attack" on a
    great-white line; a title naming both is refused too: "Great White and Tiger Shark Together"); an animal match-up "X vs Y"
    with a side the line does not say ("Megalodon vs Great White Shark", "Great White vs Orca" for a breach line that names no
    orca - one side must name an animal: "Expectations vs Reality" is no match-up) -> the reason; else None. lsp = line_species,
    vsp = video_species, line_text = the words said over the line + its must_show. No head or no species on the line: None.
    places = the places the LINE itself names (fetch._line_places setting=False): in a title that names the line's species too,
    an "other species" whose modifier words are all words of one of them is that place's animals, never another species - but
    never in an animal match-up ("Hammerhead vs Galapagos Shark": a side of a fight is an animal) nor for a species the video
    itself names (vsp: "Galapagos sharks patrol the reefs of Wolf Island" - there 'Galapagos sharks' is that species)"""
    if not head or not lsp:
        return None
    ts = title_species(text, head, {**(vsp or {}), **lsp})
    other = [(k, raw) for k, raw in ts.items() if not any(_sp_match(k, l) for l in lsp)]
    # (one animal, two names: "killer whale" = orca on both sides - the round 3 review: "Killer Whale vs Great White Shark" was
    # refused on the orca line, which says "orcas"; "Blue Whale vs ..." stays another animal)
    orca = lambda s: re.sub(r"\bkiller\s+whales?\b", "orca", str(s or "").lower())
    t = orca(text)
    m = _VS.search(t)
    sides = [_sp_side(_sp_toks(t[:m.start()])[::-1])[::-1], _sp_side(_sp_toks(t[m.end():]))] if m else []
    alone = _alone(head, {**(vsp or {}), **lsp}) if m else {}
    animal = lambda side: any(_one(w) in SPECIES_HEADS for w in side) or any(_says_core(" ".join(side), r) for r in alone.values())
    matchup = any(animal(s) for s in sides)              # (one side names an animal: "Expectations vs Reality" is no match-up)
    # (footage round 3, batch 14 - the re-test's sharkgw 9: "Hammerheads and Galapagos sharks", the video that won the shot in the
    # other arm, was refused on "Around the Galapagos Islands, scalloped hammerheads gather ..." as the Galapagos shark - the
    # line's own place read as a species. Only beside the line's own species: "Galapagos shark (Carcharhinus galapagensis) at Lord
    # Howe Island" names no hammerhead and stays refused, "Great White and Tiger Shark Together" too - 'tiger' is no place.
    # Batch 14's review: never in a match-up - "Hammerhead vs Galapagos Shark - Who Would Win?" cannot be read as the sharks of the
    # Galapagos, and the vs check below never stops it (its `said` holds the line's 'galapagos'); never for a key of vsp - a
    # species the voice-over names as its own on another line)
    if other and places and len(other) < len(ts) and not matchup:
        pws = [{_one(w) for w in _sp_toks(p) if w.isalpha()} for p in places]
        other = [(k, raw) for k, raw in other if k in (vsp or {}) or not any(all(_one(w) in pw for w in raw) for pw in pws)]
    if other:
        return (f"another species: '{' '.join(other[0][1])} {head}' (the line names "
                f"{' / '.join(' '.join(r) + ' ' + head for r in lsp.values())})")
    if not matchup:
        return None
    said = {_one(w) for w in _sp_toks(orca(line_text))} | {_one(w) for r in lsp.values() for w in r} | {head}
    for side in sides:
        ws = [_one(w) for w in side if w not in NAME_STOP and w not in SPECIES_ADJ and w not in _SP_FILLER]
        if ws and not set(ws) & said:
            return f"another animal: a 'vs' title the line does not say ('{' '.join(side)}')"
    return None


def setting_words(subject, words, plan_text="", ms_text=""):
    """the video's SETTING: a word of the subject phrase (never its distinctive word) that the voice-over says as a PLACE name on
    its own - "Stargate Abilene": "This is Abilene, a city of ..." -> {"abilene"} (lower case). A topic explainer's searches keep
    it on every line (studio.plan_gemini.unlock_queries), fetch counts it as every line's place (member report 2026-11-10).
    plan_text / ms_text: as place_names reads them"""
    sw = subject_word(subject)
    subj = {w.lower() for w in re.split(r"[^\w]+", subject or "") if len(w) > 2 and w.lower() != sw}
    if not subj:
        return set()
    runs = [r for r in name_runs(words or []) if sw not in [x.lower() for x in r["words"]]]   # (never inside the subject's own name)
    places = place_names(runs, plan_text, ms_text)
    return {w for r in runs for w in (x.lower() for x in r["words"]) if w in subj and r["name"].lower() in places}


# a NEWS EVENT (2026-11-07, a Learjet 60 crash told the week after): with all licences on for its named subject, the open search's
# hits were other channels' analysis videos of the crash ("Could Any Pilot Have Saved This Learjet 60?") - its real films are the news
# / witness / official uploads, found by hand with studio.rushes. Event words (2+) + a time a news story gives: a year of now or last
# year, a date without an older year after it ("November 1st", "the 1st of November, 2026"), or "this week / last month / days after".
# (Here, not in plan_gemini - which re-exports them: footage round 3, gap 14(c) - fetch's subject films ask it too, and plan_gemini
# imports google.genai at load; fetch never imports it)
NEWS_EVENT = re.compile(r"\b(crash(?:ed|es|ing)?|accidents?|disasters?|shootings?|shooters?|gunman|gunmen|explosions?|exploded|blasts?|"
                        r"bombings?|collisions?|collided|derail(?:ed|ment|ments)?|wreck(?:ed|age)?|collapsed?|sank|sinking|"
                        r"earthquakes?|tornado(?:es)?|hurricanes?|wildfires?|floods?|flooding)\b")
_MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|march|april|may|june|july|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_WEEKDAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
NEWS_WHEN = re.compile(
    rf"\b(?:this|last|past) (?:week|weekend|month|{_WEEKDAY})\b|\b(?:last|this) night\b|\b(?:hours|days|weeks) (?:after|later|before|ago)\b"
    rf"|\bjust days\b|\byesterday\b|\bearlier today\b|\bthis morning\b|\btonight\b|\bon {_WEEKDAY}\b|\b{_WEEKDAY} (?:morning|afternoon|"
    rf"evening|night)\b")
NEWS_DATE = re.compile(rf"\b{_MONTH}\.? \d{{1,2}}(?:st|nd|rd|th)?\b|\b\d{{1,2}}(?:st|nd|rd|th)? (?:of )?{_MONTH}\b")


def news_event(words, year=None):
    """the video is a NEWS EVENT: a crash / accident / disaster / shooting / explosion (2+ of those words) told with a news time - a
    year of now or last year, a date with no older year after it, or "this week / last month / days after / on Sunday" style words ->
    a short reason ("crash x14, 'this week'"), "" = not one. words: words.json's words (or plain text)."""
    text = (" ".join(str(w.get("w", "")) for w in words) if isinstance(words, list) else str(words or "")).lower()
    ev = [m.group(0) for m in NEWS_EVENT.finditer(text)]
    if len(ev) < 2:
        return ""
    now = int(year or time.localtime().tm_year)
    when = next((y for y in re.findall(r"\b(?:19|20)\d\d\b", text) if int(y) >= now - 1), None)
    for m in ([] if when else NEWS_DATE.finditer(text)):
        y = re.match(r"[,.]?\s*((?:19|20)\d\d)\b", text[m.end():m.end() + 8])   # "March 27, 1977": a date of a past event
        if not y or int(y.group(1)) >= now - 1:
            when = m.group(0); break
    when = when or next((m.group(0) for m in NEWS_WHEN.finditer(text)), None)
    if not when:
        return ""
    top = sorted(set(ev), key=lambda w: (-ev.count(w), w))[:2]
    return ", ".join(f"{w} x{ev.count(w)}" for w in top) + f", '{when}'"


# ---------------------------------------------------------------- lines no camera ever filmed (footage round 3, gap 32 - C2 shark case)
# "megalodon" found only namesakes, games and today's sharks: the line went miss -> empty redo shot -> card. A line about an animal
# that died out before any camera, or about deep time ("650 million years ago"), is marked when the plan is made (plan_gemini.
# plan_nofilm: plan "nofilm"); the animal's is planned as its fossils / a museum reconstruction / a drawing (plan "nofilm_name"),
# a deep-time line keeps its searches, films and redo (a canyon, the Ediacaran fossils: filmed today). Here, not in plan_gemini (which
# re-exports them, as NEWS_EVENT): fetch and review read them too, and plan_gemini imports google.genai at load. NARROW on purpose -
# a wrong mark costs a line its living-footage searches and its redo: never "extinct" / "died out" / "prehistoric" alone (an extinct
# volcano, a custom that died out, prehistoric cave art: all filmed - and recently extinct animals were filmed: the thylacine, the
# baiji), never "mammoth" alone ("a mammoth task", Mammoth Cave), never "ammonites" (a Bible people), never "ice age" or "millions of
# years" (a valley the ice carved, a canyon cut over millions of years: real film of today), a period name never before a place or a
# rock word (the Permian Basin's oil fields - a West Texas video -, the Jurassic Coast, Jurassic Park / World, the Cambrian
# Mountains, "the Cretaceous chalk cliffs of Dover", "the Jurassic limestone of the gorge" - all filmed today), never a bare "the
# Permian" (the oil industry's name for the basin: "Drilling in the Permian slowed this year") - only its period / extinction / seas
NOFILM_ANIMAL = re.compile(
    r"\b(megalodons?|dinosaurs?|tyrannosaur(?:us|s)?|t(?:\.\s?|[ -])rex|triceratops|stegosaur(?:us|s)?|brachiosaur(?:us|s)?|"
    r"velociraptors?|spinosaur(?:us|s)?|diplodocus|pterosaurs?|pterodactyls?|plesiosaurs?|mosasaurs?|ichthyosaurs?|trilobites?|"
    r"woolly mammoths?|mammoths|mastodons?|sab(?:re|er)-?toothed (?:cats?|tigers?)|smilodons?|dodos?|dunkleosteus|titanoboa|"
    r"livyatan)\b", re.I)
_NF_W = (r"(?:\d[\d,.]*|a few|several|hundreds of|tens of|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|"
         r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)")
_NF_NUM = rf"{_NF_W}(?:[\s-]+(?:and\s+)?{_NF_W})*"      # ("six hundred and fifty", "hundreds of" + "millions of years ago")
NOFILM_DEEP = re.compile(
    rf"\b{_NF_NUM}\s+(?:million|billion)s?\s+(?:of\s+)?years\s+ago\b|\b(?:ediacaran|cambrian|ordovician|silurian|devonian|carboniferous|"
    r"triassic|jurassic|cretaceous|precambrian|pal(?:a)?eozoic|mesozoic)\b(?!\s+(?:basin|coast|park|world|mountains?|hills?|range|"
    r"shale|formation|oil|gas|fields?|play|county|national|reef|trail|way|college|school|university|"
    r"chalk|limestone|sandstone|rocks?|cliffs?|clay|strata|beds?|layers?))|"
    r"\bpermian\s+(?:period|era|extinction|times|seas?|oceans?|reptiles?|life|fauna)\b", re.I)
# a search for what IS there of such a line: its fossils, a museum skeleton / reconstruction, a drawing - fetch searches only these on
# an extinct animal's shot (a planner's "megalodon shark ocean" finds today's sharks and games). Never 'animation' / 'model': a CGI
# monster and a toy stay what the title rules refuse
NOFILM_OK = re.compile(r"\b(fossil\w*|tooth|teeth|jaws?|skeletons?|bones?|museums?|reconstruct\w*|illustrat\w*|pal(?:a)?eo-?art|"
                       r"replicas?|casts?)\b", re.I)


def _nf_one(w):
    """the animal as one search word, singular ("Megalodons" -> "megalodon", "T. rex" -> "t rex"; triceratops / dunkleosteus stay)"""
    w = " ".join(str(w).lower().split())
    if re.fullmatch(r"t(?:\.\s?|[ -])rex", w):
        return "t rex"
    return w[:-1] if w.endswith("s") and not w.endswith(("us", "ops", "ss")) else w


# an animal the line names only as a time reference or a comparison - a LIVING animal's line, filmed today: "Long before dinosaurs"
# (the Ediacaran sample's first line), "Sharks outlived the dinosaurs", "the asteroid that wiped out the dinosaurs", "since the age
# of the dinosaurs", "Birds are the last living dinosaurs", "the closest living relatives of the T. rex" (footage round 3, gap 32:
# each lost its shark / crocodile / bird searches to "Dinosaur fossil" ones, its subject films and its redo)
_NF_CMP = re.compile(r"\b(?:before|after|than|unlike|since|outlived|outlasted|predated?|survived|alongside|killed|wiped\s+out|"
                     r"(?:age|time|days|era|reign|extinction|death|end)\s+of|(?:relatives?|descendants?|cousins?)\s+of|living)\s+"
                     r"(?:(?:the|any|all|even|a|an)\s+){0,2}(?:\w+\s+(?:and|or)\s+)?$", re.I)
# ...the start of a filmed place's name ("Dinosaur Provincial Park in Alberta is a UNESCO site", Dinosaur National Monument)
_NF_PLACE = re.compile(r"\s+(?:provincial|national|state|valley|ridge|park|trail|coast|island|ranch|monument)\b", re.I)
# ...a namesake: Mastodon the social network / the band, T. Rex the band / Chrome's offline dinosaur game, The Dodo's animal videos,
# Barney the purple dinosaur, Jurassic Park's T. rex - by the words right after it or in its own sentence (a wrong mark costs the
# line its searches: a mastodon skeleton over a line about a social network)
_NF_BRAND_AFTER = re.compile(r"\W*(?:'s\s+)?(?:apps?|social|network|server|instance|users?|accounts?|platform|band|album|songs?|"
                             r"tour|game|videos?|channel|brand|logo|toys?|costume)\b|"
                             r"\S*\s+(?:played|released|launched|topped|tours?)\b", re.I)
_NF_BRAND_CTX = re.compile(r"\b(?:apps?|users|social (?:network|media)|twitter|servers?|instances?|band|album|concerts?|chrome|"
                           r"browsers?|(?:video|offline|online|mobile|board) games?|gam(?:ers?|ing)|download\w*|followers|"
                           r"subscribers|barney|toys?|plush|cartoons?|movies?|marc bolan|jurassic (?:park|world))\b", re.I)


def _nf_namesake(t, m):
    """NOFILM_ANIMAL's hit m in text t is a namesake (a brand, a band, an app, a game, a toy, a film's monster), not the animal"""
    if _NF_BRAND_AFTER.match(t, m.end()):
        return True
    a = max((x.end() for x in re.finditer(r"(?<!\bT)[.!?](?=\s)", t[:m.start()])), default=0)   # (its sentence: "T. rex" is
    b = next((m.end() + x.start() for x in re.finditer(r"(?<!\bT)[.!?](?=\s|$)", t[m.end():])), len(t))   # no sentence end)
    if _NF_BRAND_CTX.search(t[a:b]):
        return True
    # (a capital mid-sentence: "users moved to Mastodon", "videos from The Dodo" - the animal is lower case there)
    return m.group(0)[:1].isupper() and m.group(0).lower().startswith(("mastodon", "dodo")) and bool(t[a:m.start()].strip())


def nofilm_reason(said, ms=""):
    """the line no camera ever filmed -> (reason, animal): an extinct animal said over it or named by its must_show (ms: "Its teeth
    were as long as a human hand" under "Megalodon tooth next to a hand") -> ("an extinct animal (megalodon)", "megalodon"); deep
    time said over it -> ("deep time (650 million years ago)", ""); else ("", ""). An animal the line only compares with or dates
    by ("Long before dinosaurs, the sea floor ..." - the Ediacaran sample's first line; "Sharks outlived the dinosaurs": _NF_CMP),
    a place named after it (_NF_PLACE) or a namesake (Mastodon the network, Chrome's T-Rex game: _nf_namesake) is not its animal"""
    for t in (str(said or ""), str(ms or "")):
        for m in NOFILM_ANIMAL.finditer(t):
            if _NF_CMP.search(t[:m.start()]) or _NF_PLACE.match(t, m.end()) or _nf_namesake(t, m):
                continue
            name = _nf_one(m.group(0))
            return f"an extinct animal ({name})", name
    m = NOFILM_DEEP.search(str(said or ""))
    return (f"deep time ({' '.join(m.group(0).lower().split())})", "") if m else ("", "")


# what KIND of thing, or which VERSION of it - never WHICH one ("Savic C-Series": 'c' + 'series'; a list entry's "<name> yacht")
_VERSION = set("series class model type version edition generation variant".split())
_KINDS = ("yacht superyacht megayacht boat sailboat motorboat ship warship steamship steamer vessel catamaran trawler icebreaker "
          "submarine", "car automobile vehicle supercar hypercar truck lorry",
          "plane airplane aeroplane aircraft airliner jet bomber fighter seaplane", "train locomotive railway", "tank",
          "building tower skyscraper", "bridge viaduct", "phone smartphone telephone")
_KIND_OF = {w: frozenset(g.split()) for g in _KINDS for w in g.split()}    # a kind word -> every word that says that kind


def _words(text, alone=False):
    """text -> its words: lower case, accents off ("Škoda" -> "skoda"), a model code in one piece ("B-29" / "B29" -> "b29",
    "Tu-4" -> "tu4"; "C-Series" stays "c" + "series": no number in it). alone = (word, not a piece of a hyphenated word) pairs"""
    t = "".join(c for c in unicodedata.normalize("NFKD", str(text or "")) if not unicodedata.combining(c)).lower()
    t = re.sub(r"['\u2019]s\b", "", t)                                  # "Savic's" -> "savic" (never a letter "s" of its own)
    out = []
    for chunk in re.findall(r"[^\W_]+(?:[-\u2010\u2011][^\W_]+)*", t):
        parts = re.split(r"[-\u2010\u2011]", chunk)
        out += [("".join(parts), True)] if len(parts) > 1 and _code("".join(parts)) else [(p, len(parts) == 1) for p in parts]
    return out if alone else [w for w, _ in out]


def _code(w):
    """a model code: letters + a number ("b29", "tu4", "a380") - a number alone or letters alone are not one"""
    return bool(re.search(r"\d", w)) and bool(re.search(r"[^\W\d_]", w))


def _one(w):
    """a plural as its singular, only to compare two words ("motorcycles" = "motorcycle", "batteries" = "battery")"""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) else w


def name_words(subject):
    """the subject's distinctive words - the ones that say WHICH thing it is: 3+ letters and not a common, kind or version word,
    a model code, or a letter of its own ("Savic C-Series" -> savic; "Boeing B-29 Superfortress" -> boeing, b29, superfortress;
    "Great Molasses Flood" -> molasses; "Sputnik 1" -> sputnik; "Octopus yacht" -> octopus; "Arctic P yacht" -> arctic, p: test
    6 took 'Victoria Island', "a small Arctic island", for it). None of them: its 3+ letter words ("Great War")"""
    ws = [(w, a) for w, a in _words(subject, alone=True) if not w.isdigit()]
    full = [w for w, _ in ws if len(w) > 2 and w not in _STOP]
    names = [w for w, a in ws if _code(w) or (a and len(w) == 1 and w not in _STOP)
             or (w in full and w not in COMMON and w not in _VERSION and _one(w) not in _KIND_OF)]
    return list(dict.fromkeys(names or full or [w for w, _ in ws]))


def _kinds(subject):
    """the kinds of thing the subject says it is ("Octopus yacht" -> the boat words): its article must say it is one too"""
    return list(dict.fromkeys(_KIND_OF[_one(w)] for w in _words(subject) if _one(w) in _KIND_OF))


def _nums(words):
    return {n for w in words for n in re.findall(r"\d+", w)}


def names_subject(subject, title, lead=""):
    """a Wikipedia article (its title + the opening of its lead) is the subject's: it names every one of its name_words as a
    whole word (a sound-alike never: "Saved" is not "Savic"; "C-Series" alone is not "Savic C-Series"), it is the same kind of
    thing ("Octopus yacht": a yacht / boat / ship, never the animal) and its title has no other number ("Sputnik 2" is not
    "Sputnik 1"). The lead is enough ("Concorde crash": Air France Flight 4590's lead says Concorde); a list never is"""
    tl = (title or "").strip().lower()
    if not tl or tl.startswith(("list of ", "lists of ")) or tl.endswith("(disambiguation)"):
        return False
    tw = _words(title)
    have = {_one(w) for w in tw + _words(str(lead or "")[:LEAD_CHARS])}
    if any(_one(w) not in have for w in name_words(subject)) or any(not have & k for k in _kinds(subject)):
        return False
    sn, tn = _nums(_words(subject)), _nums(tw)
    return not (sn and tn and not sn & tn)


_ONE = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_TEEN = ("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
_SPELT = re.compile(r"\b(fifteen|sixteen|seventeen|eighteen|nineteen|twenty)[\s-]+(hundred|oh[\s-]+(?:" + "|".join(_ONE) + r")|"
                    + "|".join(_TEEN) + r"|(?:" + "|".join(_TENS) + r")(?:[\s-]+(?:" + "|".join(_ONE) + r"))?)\b"
                    r"|\btwo thousand(?:[\s-]+and)?(?:[\s-]+(" + "|".join(_TEEN + _ONE) + r"|(?:" + "|".join(_TENS)
                    + r")(?:[\s-]+(?:" + "|".join(_ONE) + r"))?))?\b", re.I)


def _small(t):
    """"thirty-two" / "oh five" / "twelve" / "hundred" -> its number (0-99)"""
    t = t.lower().replace("-", " ").split()
    if t[0] == "hundred":
        return 0
    if t[0] == "oh":
        t = t[1:]
    if t[0] in _TEEN:
        return 10 + _TEEN.index(t[0])
    n = 0
    for w in t:
        n += (_TENS.index(w) + 2) * 10 if w in _TENS else _ONE.index(w) + 1 if w in _ONE else 0
    return n


def _spelt_years(text):
    """years said in words, as the scripts are written for the voice: "nineteen thirty-two" -> 1932, "two thousand and five" ->
    2005 (Muse autopilot live install: every year of both test videos was spelled out, so era() found none and planned an
    archive video as modern - garden block walls and a house gutter on 1932 lines)"""
    out = []
    for m in _SPELT.finditer(text):
        if m.group(1):
            out.append((_TEEN.index(m.group(1).lower()) + 10 if m.group(1).lower() != "twenty" else 20) * 100 + _small(m.group(2)))
        else:
            out.append(2000 + (_small(m.group(3)) if m.group(3) else 0))
    return [y for y in out if 1500 <= y <= 2039]


def _all_years(words):
    """every year the voice-over says (1500-2039), digits or words, in order"""
    text = " ".join(str(w.get("w", "") if isinstance(w, dict) else w) for w in words)
    return [int(m) for m in re.findall(r"\b(1[5-9]\d\d|20[0-3]\d)\b", text)] + _spelt_years(text)


def years(words):
    """the years (1500-2039) the voice-over says, each once (digits first, then the spelled-out ones)"""
    return list(dict.fromkeys(_all_years(words)))


def era(words, plan=None):
    """'archive' when at least ARCHIVE_SHARE of the years the voice-over says (1500-2039, every mention counted) are before
    ARCHIVE_YEAR, else 'modern'. Not "every year": test 9 (Franco and WW2, 1940-1945) ended on 1953 / 1975 in its epilogue and
    lost archive mode - modern drone and tour footage on 1940 lines. Earlier tests: 0-12 % old years. plan["archive"] true /
    false decides when set (Claude or the member)."""
    if plan and isinstance(plan.get("archive"), bool):
        return "archive" if plan["archive"] else "modern"
    ys = _all_years(words)
    return "archive" if ys and sum(y < ARCHIVE_YEAR for y in ys) >= ARCHIVE_SHARE * len(ys) else "modern"


def _get(url, params, timeout=25):
    try:
        r = requests.get(url, params={**params, "format": "json"}, headers=UA, timeout=timeout)
        return r.json() if r.status_code == 200 else {}
    except (requests.RequestException, ValueError):
        return {}


def _article(subject, log=None):
    """the subject's Wikipedia article: the first of the search's top ARTICLE_HITS that names_subject() (never a disambiguation
    page) - None when none does. The top hit alone was a fuzzy match: 2026-11-04 test 12, "Savic C-Series" (an Australian
    electric motorcycle, no article) -> "List of Saved by the Bell episodes"; an article's own images get only the light name check
    (_names_art: one word of the ARTICLE's title), so a wrong article fills the pool with photos of another thing"""
    sr = _get(WIKI, {"action": "query", "list": "search", "srsearch": subject, "srlimit": ARTICLE_HITS})
    hits = [h["title"] for h in sr.get("query", {}).get("search", []) if h.get("title")]
    if not hits:
        return None
    q = _get(WIKI, {"action": "query", "prop": "extracts|pageprops", "titles": "|".join(hits), "exintro": 1, "explaintext": 1,
                    "exchars": LEAD_CHARS, "exlimit": len(hits), "ppprop": "disambiguation"})
    pages = {p.get("title"): p for p in q.get("query", {}).get("pages", {}).values()}   # (no answer: the titles alone decide)
    for t in hits:
        p = pages.get(t) or {}
        if "disambiguation" not in (p.get("pageprops") or {}) and names_subject(subject, t, p.get("extract") or ""):
            return t
    (log or print)(f"[pool] no Wikipedia article names '{subject}' ({', '.join(name_words(subject)) or '-'}): the top hit "
                   f"'{hits[0]}' is another thing - a Commons search on the name only")
    return None


def _titles(subject, log=None):
    """(the Wikipedia article's title or None, the File: titles of its images + its Commons category + a Commons search)"""
    art = _article(subject, log)
    out, from_art = [], set()
    if art:
        q = _get(WIKI, {"action": "query", "titles": art, "prop": "images", "imlimit": 100}).get("query", {}).get("pages", {})
        for p in q.values():
            for im in p.get("images", []):
                out.append(im["title"]); from_art.add(im["title"])
        cm = _get(COMMONS, {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + art, "cmtype": "file",
                            "cmlimit": 100}).get("query", {}).get("categorymembers", [])
        for m in cm:
            out.append(m["title"]); from_art.add(m["title"])
    for s in dict.fromkeys([x for x in (art, subject) if x]):
        sr = _get(COMMONS, {"action": "query", "list": "search", "srsearch": s, "srnamespace": 6, "srlimit": 50})
        out += [m["title"] for m in sr.get("query", {}).get("search", [])]
    return art, list(dict.fromkeys(out)), from_art


def _info(titles):
    """File: titles -> their imageinfo (url, size, licence, description), 40 a request"""
    got = {}
    for i in range(0, len(titles), 40):
        q = _get(COMMONS, {"action": "query", "titles": "|".join(titles[i:i + 40]), "prop": "imageinfo",
                           "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1920}).get("query", {}).get("pages", {})
        for p in q.values():
            if p.get("imageinfo"):
                got[p["title"]] = p["imageinfo"][0]
    return got


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(html or ""))).strip()


_STOP = set("the a an of and in on at to for by with from".split())


def shot_texts(shot, subject, lang=None):
    """what a pool photo must show for this shot: its must_show (+ its first query), WITHOUT the subject's own name - a photo with
    the name written on it (a historical marker, a newspaper headline) otherwise matched every line that names the subject.
    lang = the video's language (2026-11-16, bug mwf3kh6m - gate.wanted): the English caption must_show_en first; a non-English
    video's shot without one: its first 2 searches, never its must_show (the title card, in the video's language)"""
    from studio import gate as G
    drop = [w for w in re.split(r"[^\w]+", (subject or "").lower()) if len(w) > 2]
    out = []
    for t in G.wanted(shot, lang)[:2]:
        t = " ".join(w for w in t.split() if re.sub(r"[^\w]", "", w.lower()) not in drop)
        if len(t.split()) >= 2:
            out.append(t)
    return out


def _names_it(text, art_words, sw, years):
    """a search hit's title + description name the subject: 2 words of the article's title ("molasses" + "flood"), or the subject
    word + a year the voice-over says - "molasses" alone was a 1906 glass molasses pitcher"""
    hits = {w for w in art_words if w in text}
    return len(hits) >= min(2, len(art_words)) or (sw in text and any(y in text for y in years))


def _names_art(text, art_words, sw, years):
    """a photo of the subject's own article / its Commons category (title + description) names the subject: ONE distinctive word
    of the article's title (not a common, kind or version word), the subject word, or a year the voice-over says. Footage round 3,
    gap 31: those photos skipped every name check, but an article page also carries portal / navbox pictures - a cumulus cloud on
    'SS Edmund Fitzgerald', the Blue Marble in Category:Ediacaran. Lighter than a search hit's _names_it on purpose (a proposal,
    not the handoff's literal "the normal check"): measured read-only on 6 subjects (86 photos), the 2-word rule dropped 26 wrong
    and 13 right photos - 4 of the Molasses Flood's 5 ('BostonMolassesDisaster.jpg' names one title word), the 'Edmond Fitzgerald'
    wreck sketch -, this rule 24 wrong and 8 right (6 Ediacaran fossils, a Russian-titled Sputnik, a Latin-titled skeleton); it
    keeps 2 makos on 'Great white shark' (gap 12's species rule). The pick's picture check (fetch._pool_pick) stays the 2nd guard.
    An existing pool.json is never rebuilt (its p01.jpg ... are named in sources.json): old projects keep their pools"""
    ws = [w for w in art_words if w not in COMMON and _one(w) not in _KIND_OF and w not in _VERSION] or art_words
    return any(w in text for w in ws) or bool(sw and sw in text) or any(y in text for y in years)


def sub_dir(name):
    """a list entry's own pool folder name ("La Datcha SeaXplorer 77" -> "la_datcha_seaxplorer_77")"""
    return re.sub(r"[^a-z0-9]+", "_", (name or "").lower()).strip("_")[:40]


def build(slug, subject, log=print, years=(), sub="", max_photos=None):
    """the subject's photos in projects/<slug>/pool_photos/ -> the list of photos (pool.json; a 2nd call reads it, no request).
    years = the years the voice-over says (strings): a search hit naming the subject word + one of them counts as the subject.
    sub = a list entry's own folder (pool_photos/<sub>/), max_photos = fewer photos (a list builds one pool per entry)"""
    d = os.path.join("projects", slug, "pool_photos", sub) if sub else os.path.join("projects", slug, "pool_photos")
    pj = os.path.join(d, "pool.json")
    try:
        old = json.load(open(pj, encoding="utf-8"))
        if old.get("subject") == subject:
            return old.get("photos", [])
    except (OSError, ValueError):
        pass
    if not subject:
        return []
    os.makedirs(d, exist_ok=True)
    art, titles, from_art = _titles(subject, log)
    sw = subject_word(subject)
    art_words = list(dict.fromkeys(w for w in re.split(r"[^\w]+", (art or subject).lower()) if len(w) > 2 and w not in _STOP))
    titles = [t for t in titles if t.lower().endswith(_EXT) and not _JUNK.search(t)]
    info = _info(titles)
    photos, ys = [], [str(y) for y in years]
    for t in titles:
        ii = info.get(t)
        if not ii or ii.get("width", 0) < MIN_W or ii.get("height", 0) < 400:
            continue
        meta = ii.get("extmetadata") or {}
        desc = _plain((meta.get("ImageDescription") or {}).get("value"))[:300]
        text = (t + " " + desc).lower()
        # a search hit that does not name the subject (a book, a glass pitcher); an article / category photo that names nothing of
        # it (a portal's cloud, the Blue Marble - footage round 3, gap 31: those skipped the check)
        if not (_names_art if t in from_art else _names_it)(text, art_words, sw, ys):
            continue
        url = ii.get("thumburl") or ii.get("url")
        fn = f"p{len(photos) + 1:02d}" + (".png" if url.lower().split("?")[0].endswith(".png") else ".jpg")
        try:
            r = requests.get(url, headers=UA, timeout=60)
        except requests.RequestException:
            continue
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
            continue
        open(os.path.join(d, fn), "wb").write(r.content)
        photos.append({"file": fn, "title": t, "desc": desc, "url": ii.get("descriptionurl"), "w": ii.get("width"),
                       "h": ii.get("height"), "license": _plain((meta.get("LicenseShortName") or {}).get("value")),
                       "author": _plain((meta.get("Artist") or {}).get("value"))[:120]})
        if len(photos) >= (max_photos or MAX_PHOTOS):
            break
    json.dump({"subject": subject, "article": art, "photos": photos}, open(pj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    log(f"[pool] {len(photos)} photo(s) of '{art or subject}' from Wikipedia / Wikimedia Commons -> {d}")
    return photos


class Pool:
    """the video's subject photos, shared by every fetch lane: pick() hands a shot the photo that best shows its words"""

    def __init__(self, slug, photos, sub=""):
        self.dir = os.path.join("projects", slug, "pool_photos", sub) if sub else os.path.join("projects", slug, "pool_photos")
        self.photos = [p for p in photos if os.path.exists(os.path.join(self.dir, p["file"]))]
        self.used = {}                                  # file -> [shot index, ...]
        self.lock = threading.Lock()
        self._emb = {}

    def __len__(self):
        return len(self.photos)

    def _embs(self):
        """every photo's SigLIP embedding (one pass, then cached) - None without the picture check"""
        from studio import gate as G
        if self._emb or os.environ.get("RONA_NO_GATE"):
            return self._emb or None
        M = G._load()
        if not M:
            return None
        import torch
        from PIL import Image
        for p in self.photos:
            try:
                im = Image.open(os.path.join(self.dir, p["file"])).convert("RGB")
                with torch.no_grad():
                    e = M["m"].get_image_features(**M["p"](images=[im], return_tensors="pt")).float()
                self._emb[p["file"]] = torch.nn.functional.normalize(e, dim=-1).cpu()
            except Exception:
                continue
        return self._emb or None

    def score(self, texts):
        """{file: match} for the shot's words (the picture check's own maths); {} without it"""
        from studio import gate as G
        texts = [t for t in (texts or []) if t and t.strip()]
        embs = self._embs()
        if not texts or not embs:
            return {}
        out = {}
        for f, e in embs.items():
            try:
                out[f] = G.score_emb(e, texts) or 0.0
            except Exception:
                out[f] = 0.0
        return out

    def pick(self, si, texts, floor=0.0, peek=False, only=None, exclude=()):
        """(photo dict, match) of the best photo for shot index si still free (MAX_USES, MIN_GAP shots apart) whose match is at
        least `floor` - None when none is. peek = do not claim it. only = these photo files alone (fetch: on a topic explainer's
        line that names one of the subject's members, the photos whose title names it - member report 2026-11-10). exclude =
        photo files left out (fetch: the ones a search put on another shot already - the next best is picked)."""
        sc = self.score(texts)
        if not sc:
            return None
        with self.lock:
            for f, m in sorted(sc.items(), key=lambda x: -x[1]):
                if m < floor:
                    break
                if (only is not None and f not in only) or f in exclude:
                    continue
                u = self.used.get(f, [])
                if len(u) >= MAX_USES or any(abs(si - k) < MIN_GAP for k in u):
                    continue
                if not peek:
                    self.used.setdefault(f, []).append(si)
                p = next(x for x in self.photos if x["file"] == f)
                return p, m
        return None

    def give_back(self, si, f):
        with self.lock:
            if si in self.used.get(f, []):
                self.used[f].remove(si)

    def claim(self, si, f):
        """an earlier run's pick of this photo for shot si (a redo / a second run keeps counting it)"""
        with self.lock:
            if si not in self.used.setdefault(f, []):
                self.used[f].append(si)


LIST_PHOTOS = 8          # a top list: photos per entry (13 entries x 40 photos made the fetch's start far too long)
_NOUNS = ("yacht", "boat", "ship", "car", "truck", "plane", "aircraft", "train", "tank", "submarine", "building", "bridge", "phone")


def list_noun(plan):
    """the kind of thing a top list counts ("yacht"), from its searches - searched with each entry's name (a bare "Octopus" is the
    animal); "" when none stands out"""
    import collections
    c = collections.Counter(w for s in plan.get("shots", []) for q in s.get("queries", []) for w in re.split(r"[^a-z]+", q.lower())
                            if w in _NOUNS)
    return c.most_common(1)[0][0] if c else ""


class Pools:
    """a top list's photos: one Pool per entry (plan.json "list"; each shot's "entry" picks its pool) - the same use as one Pool"""

    def __init__(self, pools):
        self.pools = {k: v for k, v in pools.items() if v}

    def __len__(self):
        return sum(len(p) for p in self.pools.values())

    def get(self, entry):
        return self.pools.get(entry)


def build_list(slug, plan, log=print, years=(), workers=4):
    """one small pool per list entry, built at the same time -> Pools (empty when none was found)"""
    from concurrent.futures import ThreadPoolExecutor
    noun = list_noun(plan)
    names = [e["name"] for e in plan.get("list", [])]

    def one(name):
        try:
            ph = build(slug, f"{name} {noun}".strip(), log, years, sub=sub_dir(name), max_photos=LIST_PHOTOS)
            # only photos whose file name / caption NAMES this entry: an obscure name lands on another article (test 6: "Wight
            # Shipyard" for the Arksen 85, the WWI submarine "SM U-44" for Northabout, "Victoria Island" for Arctic P)
            keys = [w for w in re.split(r"[^\w]+", name.lower()) if len(w) > 2 and not w.isdigit()][:1] or [name.lower()]
            ph = [p for p in ph if any(k in (p.get("title", "") + " " + p.get("desc", "")).lower() for k in keys)]
            return name, (Pool(slug, ph, sub_dir(name)) if ph else None)
        except Exception as e:                           # (one entry's failure never stops the others)
            log(f"[pool] {name}: not found ({str(e)[:60]})")
            return name, None
    with ThreadPoolExecutor(workers) as ex:
        return Pools(dict(ex.map(one, names)))
