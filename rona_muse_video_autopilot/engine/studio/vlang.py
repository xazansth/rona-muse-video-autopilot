# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The video's own language (2026-11-15, bug mwdmfoyt: a member's French video showed its counters the American way - "2,243" - because
the templates write numbers en-US and a member's generated style copied that; and the French words "plus" / "tout" anchored its
templates: the timing's common words were English only).

  video_lang(src) -> "en" | "fr" | "es" | "de" | "pt" | "it" | another code | "": words.json's own "language" when it has one (the
      transcript's language), else from the share of English function words the narrator says: EN_SHARE of the words or more =
      "en"; less = not English - the language whose common words (WORDS) it says most, or "" when none of them stands out (not
      English, a language it has no words for: its page stays English). "en" when it cannot tell (fewer than MIN_WORDS words: the
      old behaviour). src = a project or render part folder (a part reads its main project's words.json: every part of a video is
      one language), a words.json path, its dict or its words list.
  use(lang) / current() -> the language of the page being built ("en" otherwise; per thread); num / seps / locale follow it.
      for_page = the decorator that sets it for hf_build.build(slug), from that video's words, and puts the one before back after.
  locale(lang=None) -> the tag a page's numbers use ("fr-FR"; "en-US" for English, none or a language with no table here).
  seps(lang=None) -> (thousands separator, decimal mark) as the browser writes them: ("\\u202f", ",") in French.
  num(v, dec=0, lang=None) -> v with dec decimals written that way ("2,243.5" / "2\\u202f243,5" / "2.243,5"; Spanish groups from
      10 000 on) - English = Python's own f"{v:,.{dec}f}", byte for byte. A template writes a number itself with it.
  group_js(lang=None) -> the JS regex literal a counter puts its thousands separators with, the way the language groups: every 3
      digits, but Spanish only in a number of 5 digits or more ("2243", "22.430" - num's rule, the browser's es-ES). 2026-11-15
      review: Deep Wild's counter and a member's copy of its regex wrote "2.243" on a Spanish page that showed 2243 everywhere else.
  page_numbers(js, lang) -> a page's timeline code with every number format that names English - toLocaleString("en-US" / "en"),
      Intl.NumberFormat("en-US"), a bare toLocaleString(), the thousands regex Deep Wild's counter had (group_js's) - in the
      video's language: the shipped templates and a member's own style alike (hf_build runs it on the page). Only the languages
      of LOCALES (their Python-side numbers match: num); an English page or another language: the code as it was.
  WORDS[lang] -> the language's commonest words: they tell the language, and studio/tplsync.py never anchors a template on one.
python tools/vlang_selftest.py tests it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import functools, json, os, re, threading

MIN_WORDS = 20          # fewer words than this: too little to tell - English
EN_SHARE = 0.2          # this share of English function words or more: an English narration (0.32-0.42 measured on 6 real English
#                         narrations, 0.02-0.06 on French, Spanish, German, Portuguese and Italian ones)
WORDS = {k: frozenset(v.split()) for k, v in {
    "en": "the of and to a in is it that was for on are as with be at by this from have or not but an they which you he she we his "
          "her their there been has had were will would can could what all when if so no about into than then them its our these "
          "those who more some only also just over",
    "fr": "le la les l' de des du d' un une et est en que qui qu' dans pour pas plus ne n' sur au aux ce cette ces il elle ils elles "
          "on nous vous je j' se s' sa son ses leur leurs mais ou où avec par c' tout tous toute toutes très aussi comme bien être "
          "été était sont ont fait faire peut même encore déjà après avant depuis entre sans sous chez vers donc alors ainsi quand "
          "y lui eux cela ça ici là moi toi notre votre nos vos mon ma mes ton ta tes dont quoi quel quelle quels quelles chaque "
          "rien beaucoup peu moins trop environ presque seulement vraiment toujours jamais autre autres an ans année années fois "
          "temps jour jours monde mille million millions milliard milliards cent cents premier première dernier dernière grand "
          "grande petit petite nouveau nouvelle voici voilà aujourd'hui avoir avait avaient étaient sera seront serait celui "
          "celle ceux celles lorsque pendant contre selon aucun aucune plusieurs certains certaines surtout parce pourquoi comment",
    "es": "el la los las lo de del un una unos unas y e o u en que qué es son fue era por para con sin sobre entre se su sus al "
          "como más pero muy ya también no ni le les me te nos este esta estos estas ese esa eso hay ha han todo toda todos todas "
          "cuando donde porque hasta desde otro otra cada mismo año años vez veces tiempo mundo millones mil aunque durante según "
          "contra algunos algunas muchos muchas nunca siempre ahora entonces había tiene tienen puede pueden sido están estaba",
    "de": "der die das den dem des ein eine einen einem einer und ist sind war waren nicht zu von mit sich auf für im in an am als "
          "auch es er sie wir ich ihr uns wie oder aber noch nur so dass bei nach aus über wird werden hat haben kann mehr sehr "
          "schon alle diese dieser dieses jetzt dann wenn weil man jahr jahre zeit welt millionen tausend gibt wurde wurden "
          "können keine kein immer hier dort durch gegen ohne unter zwischen seit viele einige etwas selbst",
    "pt": "o a os as de do da dos das um uma uns umas e em no na nos nas que é são foi era por para com sem sobre entre se seu sua "
          "seus suas ao aos à às como mais mas muito já também não nem lhe ele ela eles elas este esta isso isto há tem todo toda "
          "todos todas quando onde porque até desde outro outra cada mesmo ano anos vez vezes tempo mundo milhões mil foram seria "
          "pode podem sempre nunca aqui ainda depois antes contra durante alguns algumas muitos muitas",
    "it": "il lo la i gli le l' di del della dei degli delle un uno una un' e è ed o in nel nella che chi per con su sul sulla tra "
          "fra da dal dalla al alla non si sono era sua suo suoi sue come più ma molto anche già questo questa quello quella ci ne "
          "tutto tutti tutte quando dove perché anno anni volta volte tempo mondo milioni mila dell' all' dall' nell' sull' essere "
          "stato stata hanno aveva sempre ancora dopo prima contro durante alcuni alcune molti molte questi queste quelli ogni senza",
}.items()}   # (2026-11-15: these 4+ letter words never anchor a template either - studio/tplsync.py)
NAMES = {"english": "en", "french": "fr", "francais": "fr", "français": "fr", "spanish": "es", "espanol": "es", "español": "es",
         "castellano": "es", "german": "de", "deutsch": "de", "portuguese": "pt", "portugues": "pt", "português": "pt",
         "italian": "it", "italiano": "it"}
LOCALES = {"en": "en-US", "fr": "fr-FR", "es": "es-ES", "de": "de-DE", "pt": "pt-BR", "it": "it-IT"}
SEPS = {"en": (",", ".", 1), "fr": ("\u202f", ",", 1), "es": (".", ",", 2), "de": (".", ",", 1), "pt": (".", ",", 1),
        "it": (".", ",", 1)}
#        (thousands, decimal, the fewest digits in the top group - Spanish writes 2243 but 22.430), as Chrome writes these locales
_PAGE = threading.local()   # the page being built: per thread (a build in the app's own process never sets another thread's)
_SEEN = {}              # the last few words lists read (tplsync asks once per template: one answer per list)


def code(v):
    """a language as its 2-3 letter code: "fr" / "French" / "fr-FR" / "pt_BR" -> "fr" / "fr" / "fr" / "pt"; "" when it is none"""
    s = str(v or "").strip().lower()
    if s in NAMES:
        return NAMES[s]
    m = re.fullmatch(r"([a-z]{2,3})(?:[-_][a-z0-9]+)*", s)
    return m.group(1) if m else ""


def _toks(words):
    out = []
    for x in words:
        w = str(x.get("w", "") if isinstance(x, dict) else x).lower().replace("’", "'")
        out += re.findall(r"[^\W\d_]+'?", w)            # "l'abdomen" -> "l'", "abdomen" (an elision is a word of its own)
    return out


def _guess(words):
    toks = _toks(words)
    if len(toks) < MIN_WORDS:
        return "en"
    share = {k: sum(t in v for t in toks) / len(toks) for k, v in WORDS.items()}
    if share["en"] >= EN_SHARE:                         # English function words: an English narration (the old behaviour)
        return "en"
    best = max((k for k in share if k != "en"), key=share.get)   # not English: which one (none stands out: "" - one it has no
    return best if share[best] >= 0.12 and share[best] >= 1.5 * share["en"] else ""   # words for)


def _load(src):
    """src -> (its "language" or "", its words)"""
    if isinstance(src, dict):
        return code(src.get("language")), src.get("words") or []
    if isinstance(src, (list, tuple)):
        return "", list(src)
    p = str(src or "")
    if not p:
        return "", []
    if os.path.isdir(p):
        main = re.sub(r"_p\d+$", "", os.path.normpath(p))  # a render part: its main project (the whole video, its language)
        cand = [os.path.join(main, "words.json")] if main != os.path.normpath(p) else []
        p = next((c for c in cand if os.path.isfile(c)), os.path.join(p, "words.json"))
    try:
        with open(p, encoding="utf-8") as f:
            wd = json.load(f)
    except (OSError, ValueError):
        return "", []
    return _load(wd if isinstance(wd, dict) else {"words": wd})


def video_lang(src):
    """the video's language (see the module docstring)"""
    if isinstance(src, list) and src:                   # (the same list again: its answer - tplsync asks once a template)
        key = (id(src), len(src), str(src[0]), str(src[-1]))
        if key not in _SEEN:
            if len(_SEEN) > 8:
                _SEEN.clear()
            _SEEN[key] = _guess(src)
        return _SEEN[key]
    lang, words = _load(src)
    return lang or _guess(words)


def use(lang):
    """the page being built (in this thread) is in this language (None / "": English again) - num / seps / locale follow it"""
    _PAGE.lang = code(lang) or "en"


def current():
    return getattr(_PAGE, "lang", "en")


def for_page(build):
    """a page builder's decorator (hf_build.build(slug)): while it builds projects/<slug>, that video's language is the page's, and
    English again after it - also when the build stops on an error (a preview in the same process stays English)"""
    @functools.wraps(build)
    def run(slug, *a, **k):
        was = current()
        use(video_lang(os.path.join("projects", slug)))
        try:
            return build(slug, *a, **k)
        finally:
            use(was)
    return run


def locale(lang=None):
    c = code(lang) if lang is not None else current()
    return LOCALES.get(c, "en-US")


def seps(lang=None):
    c = code(lang) if lang is not None else current()
    return SEPS.get(c, SEPS["en"])[:2]


def num(v, dec=0, lang=None):
    """v with dec decimals, written the way the language writes numbers (lang None: the page's)"""
    s = f"{v:,.{int(dec)}f}"
    c = code(lang) if lang is not None else current()
    g, d, least = SEPS.get(c, SEPS["en"])
    if (g, d, least) == (",", ".", 1):
        return s
    whole, _, frac = s.partition(".")
    sign, digits = ("-", whole[1:]) if whole.startswith("-") else ("", whole)
    digits = digits.replace(",", "")
    if len(digits) > 3 + (least - 1):
        digits = f"{int(digits):,}".replace(",", g)
    return sign + digits + (d + frac if frac else "")


_GROUP_JS = r"/\B(?=(\d{3})+(?!\d))/g"   # every 3 digits (the regex Deep Wild's counter had - a member's copy is found by it)


def group_js(lang=None):
    """the JS regex literal for a counter's thousands separators in the language (lang None: the page's): num's grouping - Spanish
    (least 2) never splits a 4-digit number ("2243", but "22.430", "-2243", "2.243.000"): a position one digit after a run's start
    with exactly 3 digits after it is left out (2026-11-15 review)"""
    c = code(lang) if lang is not None else current()
    if SEPS.get(c, SEPS["en"])[2] < 2:
        return _GROUP_JS
    return _GROUP_JS[:-2] + r"(?!(?<=(?<!\d)\d)\d{3}(?!\d))/g"


_LOC = re.compile(r"""\b(toLocaleString|NumberFormat)\(\s*(?:(["'])en(?:-[A-Za-z]{2})?\2|undefined\b|(?=\)))""")
_GROUP = re.compile(r"""(/\\B\(\?=\(\\d\{3\}\)\+\(\?!\\d\)\)/g)(\s*,\s*)(["']),\3(\s*\)\s*;\s*[\w$]+\s*=\s*[\w$]+\.join\(\s*(["'])\.\5\s*\))?""")


def page_numbers(js, lang):
    """the page's timeline code with its English number formats in the video's language (an English page, or a language with no
    table here: unchanged)"""
    c = code(lang)
    if not js or c not in LOCALES or c == "en":
        return js
    loc = locale(c)
    js = _LOC.sub(lambda m: f'{m.group(1)}({m.group(2) or chr(34)}{loc}{m.group(2) or chr(34)}', js)
    g, d = seps(c)
    if (g, d) == (",", "."):
        return js

    def grp(m):                                         # the copied thousands regex: its separator, and the decimal mark it joins with
        tail = m.group(4) or ""                         # - and the language's grouping (group_js: Spanish never splits 4 digits)
        if tail:
            i = tail.rindex(m.group(5) + "." + m.group(5))
            tail = tail[:i] + json.dumps(d) + tail[i + 3:]
        return group_js(c) + m.group(2) + json.dumps(g) + tail
    return _GROUP.sub(grp, js)
