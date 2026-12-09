# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Interface languages of the studio page (English + 6): the list, the dictionaries, the member's choice and T() for server text.

Dictionaries: app/static/i18n/<code>.json - flat {"key": "text"} maps. en.json is the SOURCE (every UI string of app/static lives
there); de / es / pt-BR / fr / nl / ar hold the translations (a missing key falls back to English, then to the key itself). They sit
under app/static so a page reads them as plain static files: after an update the new pages work before the studio restarts (a new
Flask route would answer Not Found until then). The page side is app/static/i18n.js (t() / data-i18n, the picker, Intl helpers).

Keys: "<area>.<name>" (lower case, digits, _ and -; dots between parts). Params: {name} in the text, filled by t(key, {name: ...}).
Plurals: "<key>.one" / "<key>.other" (+ "zero" / "two" / "few" / "many" where the language has them: Arabic uses all six), picked by
the count {n} with the CLDR plural rules (Intl.PluralRules on the page, plural_cat() here).

The member's choice: studio_settings.json in the repo root (git-ignored, this PC only) - {"lang": "de", "lang_suggested": true}.
GET / POST /api/settings (app/server.py) read and change it; the page also keeps it in localStorage ("rona_lang").

Feature / product names stay English in every language (KEEP_EN; tools/i18n_selftest.py checks every translation keeps them).
Self-test: .venv\\Scripts\\python.exe tools\\i18n_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "app", "static", "i18n")
SETTINGS = os.path.join(ROOT, "studio_settings.json")

# (code, name in its own language, writing direction) - the same list as LANGS in app/static/i18n.js (the self-test compares them)
LANGS = [("en", "English", "ltr"), ("de", "Deutsch", "ltr"), ("es", "Español", "ltr"), ("pt-BR", "Português (Brasil)", "ltr"),
         ("fr", "Français", "ltr"), ("nl", "Nederlands", "ltr"), ("ar", "العربية", "rtl")]
CODES = [c for c, _, _ in LANGS]
DEFAULT = "en"
RTL = {c for c, _, d in LANGS if d == "rtl"}

# names that stay English in every language (the translation tables keep them as they are)
KEEP_EN = ["Thumbnail Studio", "Rona Studio", "Reaper V5", "Reaper V6", "Reaper V7", "YT Reaper", "Rona Studio", "Claude", "Channel Autopilot", "Autopilot", "Clipping Farm", "Head Cast",
           "Shorts Studio", "Stickman Studio", "3D Doc Studio", "Reaper Intelligence", "Video Reaper", "Script Reaper", "My feeds", "Niche Finder", "My voices",
           "Add-ons", "Premiere Pro", "CapCut", "YouTube", "YouTube Studio", "Fish Audio", "Voicebox", "ai33", "AdsPower", "Skool",
           "Arena", "GTA 6 Farm", "Animation Builder", "RunPod", "Vast.ai", "Channel Analyzer", "Channel Reaper",   # (2026-12-08) the Channel Reaper + Thumbnail Studio app windows
           "HOME",     # the first tab (data-f="cat", /#cat - was "Styles"), Rona 2026-11-13: "HOME stays as Rona wrote it"
           "Smart finder",  # HOME -> Smart finder: the member's own clip library (studio/smartlib.py, 2026-11-16)
           "Live Clip Watcher", "GTA 6 Stream Farm", "Twitch"]   # (V5.1, 2026-11-17) Watch live + the GTA 6 Farm's live card

KEY_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_-]+)+$")
PLURAL_FORMS = ("zero", "one", "two", "few", "many", "other")
_PARAM = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
_LOCK = threading.Lock()
_CACHE = {}                                 # code -> (mtime_ns, size, table)


def norm(code):
    """a supported code for a browser / user language ("de-AT" -> "de", "pt" / "pt-PT" / "pt_br" -> "pt-BR"), None when unsupported"""
    if not code or not isinstance(code, str):
        return None
    c = code.strip().replace("_", "-").lower()
    for k in CODES:
        if k.lower() == c:
            return k
    base = c.split("-")[0]
    if base == "pt":
        return "pt-BR"
    return base if base in CODES else None


def path(code):
    return os.path.join(DIR, f"{code}.json")


def table(code):
    """the dictionary of one language ({} when the file is missing or broken), re-read when the file changes"""
    code = norm(code) or DEFAULT
    p = path(code)
    try:
        st = os.stat(p)
    except OSError:
        return {}
    hit = _CACHE.get(code)
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return hit[2]
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        d = {k: v for k, v in d.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        d = {}
    _CACHE[code] = (st.st_mtime_ns, st.st_size, d)
    return d


def plural_cat(code, n):
    """CLDR plural category of the count n (integers; the same answers as Intl.PluralRules - the self-test compares them)"""
    code = norm(code) or DEFAULT
    try:
        n = abs(float(n))
    except (TypeError, ValueError):
        return "other"
    i = int(n)
    whole = n == i
    if code == "ar":
        if not whole:
            return "other"
        m = i % 100
        return "zero" if i == 0 else "one" if i == 1 else "two" if i == 2 else "few" if 3 <= m <= 10 else "many" if 11 <= m <= 99 else "other"
    if code in ("fr", "pt-BR"):
        if i in (0, 1):
            return "one"
        return "many" if whole and i != 0 and i % 1_000_000 == 0 else "other"
    if code == "es":
        if n == 1:
            return "one"
        return "many" if whole and i != 0 and i % 1_000_000 == 0 else "other"
    return "one" if n == 1 else "other"         # en, de, nl


def _fill(s, params):
    def rep(m):
        k = m.group(1)
        if k not in params:
            return m.group(0)
        v = params[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return str(v)
        return f"{v:,}" if isinstance(v, int) else f"{v:,.2f}".rstrip("0").rstrip(".")
    return _PARAM.sub(rep, s)


def lookup(key, code=None, n=None):
    """the raw text of a key in that language (English as the fallback; plural forms picked by n), None when no table has it"""
    code = norm(code) or lang()
    tabs = [(table(code), code)] + ([(table(DEFAULT), DEFAULT)] if code != DEFAULT else [])
    for d, c in tabs:
        if key in d:
            return d[key]
        if n is not None:
            for form in (plural_cat(c, n), "other"):
                if f"{key}.{form}" in d:
                    return d[f"{key}.{form}"]
    return None


def T(key, lang=None, **params):
    """server text in the member's language: T("srv.form.no_audio"), T("srv.jobs.count", n=3) - the key itself when no table has it"""
    s = lookup(key, lang, params.get("n"))
    return key if s is None else _fill(s, params)


# ---- the member's choice (studio_settings.json) ----

def settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(**changes):
    """merge changes into studio_settings.json (write + rename: never half a file); returns the new settings"""
    with _LOCK:
        d = settings()
        d.update(changes)
        tmp = f"{SETTINGS}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, SETTINGS)
        return d


def lang():
    """the interface language the member chose on the page (English until they pick one)"""
    return norm(settings().get("lang")) or DEFAULT


# the studio's LOOK (2026-11-09, Rona: "love the theme" of the GTA 6 Farm): "night" = its violet night, pink / sunset glow and pink-white
# text on every page (app/static/theme.css, set by i18n.js; nothing of GTA 6 itself), "classic" = the look before. No choice = night.
LOOKS = ("night", "classic")
DEFAULT_LOOK = "night"


def look():
    v = settings().get("look")
    return v if v in LOOKS else DEFAULT_LOOK


def public():
    """what GET /api/settings answers"""
    s = settings()
    return {"lang": norm(s.get("lang")), "lang_suggested": bool(s.get("lang_suggested")),
            "langs": [{"code": c, "name": n, "dir": d} for c, n, d in LANGS], "default": DEFAULT,
            "look": s.get("look") if s.get("look") in LOOKS else None, "looks": list(LOOKS), "look_default": DEFAULT_LOOK}


def change(body):
    """POST /api/settings: {"lang": "<code>" | null, "lang_suggested": true} -> (public settings, None) or (None, error)"""
    if not isinstance(body, dict):
        return None, "Send the settings as JSON"
    ch = {}
    if "lang" in body:
        v = body["lang"]
        if v in (None, ""):
            ch["lang"] = None
        else:
            c = norm(v) if isinstance(v, str) else None
            if c is None or c.lower() != str(v).strip().replace("_", "-").lower():
                return None, f"Unknown language: {str(v)[:20]}"
            ch["lang"] = c
    if "lang_suggested" in body:
        ch["lang_suggested"] = bool(body["lang_suggested"])
    if "look" in body:                                   # {"look": "night" | "classic" | null}
        v = body["look"]
        if v in (None, ""):
            ch["look"] = None
        elif v in LOOKS:
            ch["look"] = v
        else:
            return None, f"Unknown look: {str(v)[:20]} - one of: {', '.join(LOOKS)}"
    if not ch:
        return None, "Nothing to change"
    save_settings(**ch)
    return public(), None


if __name__ == "__main__":                 # python -m app.i18n lang [<code> | en]  - "show my studio in German"
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import sys
    a = sys.argv[1:]
    if not a or a[0] not in ("lang", "status", "look"):
        print("python -m app.i18n lang            the studio page's language now\n"
              "python -m app.i18n lang <code>     switch it: " + ", ".join(f"{c} ({n})" for c, n, _ in LANGS) +
              "\n(open studio pages pick it up when they reload)\n"
              "python -m app.i18n look [night | classic]   the studio's look (night = the GTA 6 Farm's colours on every page, "
              "the default; classic = the look before)")
        sys.exit(0)
    if a[0] == "look":
        if len(a) > 1:
            out, err = change({"look": a[1]})
            if err:
                sys.exit(err)
        print(f"studio look: {look()}{'' if settings().get('look') else ' (the default - not chosen)'} - open pages switch when "
              f"they reload")
        sys.exit(0)
    if len(a) > 1 and a[0] == "lang":
        out, err = change({"lang": a[1], "lang_suggested": True})
        if err:
            sys.exit(err + " - one of: " + ", ".join(CODES))
    c = lang()
    print(f"studio language: {c} ({dict((k, n) for k, n, _ in LANGS)[c]}){'' if settings().get('lang') else ' - not chosen yet (English)'}")
