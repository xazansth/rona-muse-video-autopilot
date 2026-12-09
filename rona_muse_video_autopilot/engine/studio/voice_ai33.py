# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""AI33 - an ONLINE voice engine next to Voicebox, Fish Audio and the local Chatterbox engine (studio/voices.py), through
the ai33.pro / OpenSpeaker API (https://api.ai33.pro): one key gives ready-made voices of several providers (ElevenLabs,
MiniMax, Microsoft Edge, Kokoro, Vbee).

  .env   AI33_API_KEY=...        the member's OWN key, typed by the member into .env (never asked for, printed, logged, stored
                                 elsewhere or sent anywhere but https://api.ai33.pro - API below is a constant; redirects are not
                                 followed; error texts are scrubbed). Read from .env at every use: removing the line turns ai33 off.

  python -m studio.voice_ai33 status                        key found? / credits left (never the key)
  python -m studio.voice_ai33 voices [--provider P] [--search WORDS] [--language L]   the voices you can pick (ai33:<voice id>)
  python -m studio.voices say ai33:<voice id> "text" -o out.mp3   /  shortvoice ai33:<voice id> --file script.txt -o voice.mp3

VOICES: "ai33:<voice id>" where <voice id> is the provider-prefixed id the ai33 voice library returns (elevenlabs_..., minimax_...,
edge_..., kokoro_..., vbee_...). Only these READY-MADE library voices are offered. Never offered: ai33's cloned voices (clone_...)
and its Fish Audio public library (fishaudio_...) - those can be clones of real people, and the CLAUDE.md "My voices" consent rule
(only the member's own voice or one with written permission) is handled by My voices / Fish Audio, not here.

SYNTH(text, voice, out): clean_text + speakable (as the other engines) -> ONE task POST /v3/text-to-speech (FormData: text,
voice_id, speed 0.5-1.5) -> poll GET /v1/task/<id> until done / error (429: wait Retry-After; 503 server_busy and network errors
retried with backoff + jitter, TRIES at most) -> download the audio -> -16 LUFS + the "AI voice: <name> (ai33)" tag -> the
script's own words with times (forced onto the transcript of the new audio, as Fish's fallback does)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, random, re, shutil, sys, tempfile, threading, time
from studio import voices as V

ROOT = V.ROOT
ENV_FILE = os.path.join(ROOT, ".env")
API = "https://api.ai33.pro"                 # the ONLY place the key is sent
GROUP = "ai33 (online)"
PROVIDERS = ("elevenlabs", "minimax", "edge", "kokoro", "vbee")   # ready-made library voices only (never clone / fishaudio)
NEVER = ("clone_", "fishaudio_")             # never in the library lists / search / "Add" (clone_: only through clones() + consent)
TRIES = 6
BACKOFF = 1.5
POLL = 3.0
TASK_MAX_S = 3 * 3600                        # a very long script may queue: give up after 3 h with a plain message
CACHE_S = 6 * 3600
PAGE = 100
NO_KEY = ("ai33 is not set up on this PC: get your API key at https://ai33.pro and add the line AI33_API_KEY=<your key> to the "
          ".env file in the Rona Studio folder yourself (never paste it into the chat)")
BAD_KEY = "ai33 refused the key in .env (AI33_API_KEY): it is wrong, expired or was deleted - make a new key on ai33.pro"
NO_CREDIT = "Your ai33 account has no credit left for this voice-over - add credit on ai33.pro, then try again"
RATE = "ai33 is rate limiting this account - wait a minute and try again"
BUSY = "ai33's servers are busy right now ({code}) - try again in a few minutes"
NET = "ai33 cannot be reached ({what}) - check the internet connection"
NOT_VOICE = ("'{v}' is not an ai33 library voice this tool can use: pick one from the voice list (ai33:<voice id> - "
             "ElevenLabs, MiniMax, Edge, Kokoro or Vbee voices)")


class Ai33Error(V.VoiceError):
    def __init__(self, msg, code=None, retry=False, wait=None):
        super().__init__(msg)
        self.code, self.retry, self.wait = code, retry, wait


# ------------------------------------------------------------------ the key (.env only, never shown)
def _env(name):
    """a .env setting (the last line wins). When the .env file exists it is the ONLY source; without one, the environment."""
    pat = re.compile(r"\s*(?:export\s+)?" + re.escape(name) + r"\s*=(.*)$")
    val, have = None, False
    try:
        with open(ENV_FILE, encoding="utf-8-sig", errors="replace") as f:
            have = True
            for line in f.read().splitlines():
                m = pat.match(line)
                if m:
                    val = m.group(1)
    except OSError:
        pass
    v = (val if val is not None else "" if have else os.environ.get(name, "")).strip()
    if len(v) >= 2 and v[0] in "'\"" and v[-1] == v[0]:
        return v[1:-1].strip()
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def key():
    k = _env("AI33_API_KEY")
    return "" if not k or k.lower().startswith("your_") or k in ("...", "<your key>") else k


def enabled():
    return bool(key())


KEY_FORMAT = re.compile(r"^[A-Za-z0-9_.:+/=-]{16,200}$")


def mask(v=None):
    """sk_a...x7Qk - the first 4 and the last 4 characters: the only form the key is ever shown in (the page's key box)"""
    v = str(key() if v is None else v)
    return f"{v[:4]}...{v[-4:]}" if len(v) >= 12 else ("..." if v else "")


def save_key(value):
    """the member pasted their key in My voices' ai33 box -> AI33_API_KEY in .env (never anywhere else), its mask back.
    Raises Ai33Error("bad") for something that is not a key's shape."""
    v = str(value or "").strip().strip('"').strip("'").strip()
    if v.lower().startswith("bearer "):
        v = v[7:].strip()
    if not KEY_FORMAT.match(v):
        raise Ai33Error("bad")
    _write(v)
    return mask(v)


def clear_key():
    _write("")


def _write(v):
    """AI33_API_KEY=v in .env through the studio's one .env writer (studio.cloudkeys: its lock, an owner-only file, every other
    line kept byte for byte), then the old account's voice list is dropped"""
    from studio import cloudkeys as CK
    if os.path.normcase(os.path.abspath(CK.ENV_FILE)) != os.path.normcase(os.path.abspath(ENV_FILE)):
        raise Ai33Error("the .env file of this studio could not be found")
    CK._env_set("AI33_API_KEY", v)
    _drop_cache()


def _drop_cache():
    """a new / removed key: the voice list of the old account is never shown again"""
    try:
        os.remove(_cache_file())
    except OSError:
        pass


def _scrub(s):
    s, k = str(s or ""), key()
    return s.replace(k, "***") if k else s


# ------------------------------------------------------------------ HTTP (api.ai33.pro only)
def _err(r):
    code = r.status_code
    try:
        body = r.json()
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    msg = _scrub(str(body.get("message") or body.get("error") or body.get("code") or (r.text or "")[:200])).strip()[:200]
    if code in (401, 403):
        return Ai33Error(BAD_KEY, code)
    if code == 402 or re.search(r"credit|balance|insufficient", msg, re.I):
        return Ai33Error(NO_CREDIT, code)
    if code == 429:
        try:
            wait = float(r.headers.get("Retry-After") or 0)
        except ValueError:
            wait = 0
        return Ai33Error(RATE, code, retry=True, wait=wait or None)
    if code >= 500:
        return Ai33Error(BUSY.format(code=code), code, retry=True)
    return Ai33Error(f"ai33 refused the request ({code}: {msg or 'no reason given'})", code)


def _http(method, path, params=None, data=None, timeout=(10, 60), raw=False):
    """one request with retries (429 after Retry-After, 5xx / network errors with backoff + jitter, TRIES at most)"""
    k = key()
    if not k:
        raise Ai33Error(NO_KEY)
    R = V._rq()
    last = None
    for i in range(TRIES):
        try:
            r = R.request(method, API + path, params=params, data=data, headers={"xi-api-key": k}, timeout=timeout,
                          allow_redirects=False)
            if r.status_code >= 300:
                raise _err(r)
            if raw:
                return r
            try:
                d = r.json()
            except ValueError:
                raise Ai33Error("ai33 sent an answer that is not JSON (a proxy or a login page in between?)", r.status_code,
                                retry=True) from None
            if not isinstance(d, dict):
                raise Ai33Error("ai33 sent an answer this tool does not understand", r.status_code, retry=True)
            return d
        except Ai33Error as e:
            if not e.retry:
                raise
            last = e
            wait = e.wait or BACKOFF * (2 ** i)
        except R.exceptions.Timeout:
            last, wait = Ai33Error(NET.format(what="no answer in time"), retry=True), BACKOFF * (2 ** i)
        except R.exceptions.RequestException as e:
            last, wait = Ai33Error(NET.format(what=type(e).__name__), retry=True), BACKOFF * (2 ** i)
        if i < TRIES - 1:
            time.sleep(min(60.0, wait) * random.uniform(0.75, 1.25))
    raise last


# ------------------------------------------------------------------ the voice library
_LOCK = threading.Lock()


def _cache_file():
    return os.path.join(V.LIB, ".ai33_voices2.json")      # (2: with each voice's sample link)


def _norm(d, provider):
    vid = str(d.get("voice_id") or d.get("id") or "").strip()
    if not vid or vid.startswith(NEVER):               # a clone / Fish library voice is never listed, prefixed or not
        return None
    if not vid.startswith(provider + "_"):
        vid = f"{provider}_{vid}"
    if vid.startswith(NEVER):
        return None
    lang = d.get("language") or d.get("locale") or ""
    if isinstance(lang, list):
        lang = ", ".join(str(x) for x in lang[:2])
    pv = str(d.get("preview_url") or "")
    return {"id": vid, "name": str(d.get("name") or d.get("voice_name") or d.get("display_name") or vid)[:80],
            "provider": provider, "language": str(lang)[:40], "gender": str(d.get("gender") or "")[:12],
            "preview": pv if pv.startswith("https://") and len(pv) < 600 else ""}


def library(provider=None, search=None, language=None, fresh=False):
    """ai33 library voices -> [{"id", "name", "provider", "language", "gender"}]. With no filter: the cached first page of
    every provider (refreshed after CACHE_S); a search / language / provider filter asks ai33 directly."""
    if provider or search or language:
        provs = [provider] if provider else list(PROVIDERS)
        out = []
        for p in provs:
            if p not in PROVIDERS:
                raise Ai33Error(f"provider '{p}' is not offered here - one of: {', '.join(PROVIDERS)}")
            q = {"provider": p, "page": 1, "page_size": PAGE}
            if search:
                q["search"] = search
            if language:
                q["language"] = language
            d = _http("GET", "/v3/voices", params=q)
            out += [x for x in (_norm(v, p) for v in (d.get("data") or []) if isinstance(v, dict)) if x]
        return out
    with _LOCK:
        try:
            c = json.load(open(_cache_file(), encoding="utf-8"))
            if not fresh and time.time() - float(c.get("at") or 0) < CACHE_S and c.get("voices"):
                return c["voices"]
        except (OSError, ValueError, TypeError):
            c = {}
        out = []
        for p in PROVIDERS:
            try:
                d = _http("GET", "/v3/voices", params={"provider": p, "page": 1, "page_size": PAGE})
            except Ai33Error as e:
                if e.code in (401, 403) or str(e) == NO_KEY:
                    raise
                continue                                   # one provider down never empties the list
            out += [x for x in (_norm(v, p) for v in (d.get("data") or []) if isinstance(v, dict)) if x]
        if out:
            os.makedirs(V.LIB, exist_ok=True)
            tmp = _cache_file() + ".tmp"
            json.dump({"at": time.time(), "voices": out}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
            os.replace(tmp, _cache_file())
            return out
        return c.get("voices") or []


NAMES = {"elevenlabs": "ElevenLabs", "minimax": "MiniMax", "edge": "Edge", "kokoro": "Kokoro", "vbee": "Vbee"}


def label(v):
    """"Roger - Laid-Back · ElevenLabs (en, male)": the language and gender in it, so a picker's search finds "deep male" too"""
    tail = ", ".join(x for x in (v.get("language"), str(v.get("gender") or "").lower()) if x)
    head = v["name"] if v.get("provider") == "clone" else f"{v['name']} · {NAMES.get(v['provider'], v['provider'])}"
    return head + (f" ({tail})" if tail else "")


def picker():
    """the voice pickers' group (GET /api/voices): the voices the member added first, then the library's first page of each
    provider; [] when no key is set or ai33 cannot be read"""
    if not enabled():
        return []
    try:
        vs = library()
    except Ai33Error:
        vs = []
    try:
        mine = [dict(c, name=c["name"] + " · " + "your ai33 clone") for c in clones() if c["consent"]]
    except Ai33Error:
        mine = []
    out, seen = [], set()
    for v in mine + added() + vs:
        if v["id"] not in seen:
            seen.add(v["id"])
            out.append({"id": "ai33:" + v["id"], "group": GROUP, "name": label(v), **({"mine": True} if v.get("added") else {})})
    return out


# ------------------------------------------------------------------ the member's own picks: search, add, add by id
_SEEN = {}                                     # voices ai33 sent in a search of this run: id -> voice (add() only takes these + lookups)


def _added_file():
    return os.path.join(V.LIB, ".ai33_added.json")


def added():
    try:
        d = json.load(open(_added_file(), encoding="utf-8"))
        return [dict(v, added=True) for v in d if isinstance(v, dict) and v.get("id") and not str(v["id"]).startswith(NEVER)]
    except (OSError, ValueError, TypeError):
        return []


def _save_added(vs):
    os.makedirs(V.LIB, exist_ok=True)
    tmp = _added_file() + ".tmp"
    json.dump([{k: v.get(k, "") for k in ("id", "name", "provider", "language", "gender", "preview")} for v in vs],
              open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, _added_file())


def search(q="", provider=None, language=None, page=1):
    """ai33's library, searched (never its clone / Fish voices) -> {"voices": [...], "has_more": bool}"""
    provs = [provider] if provider else list(PROVIDERS)
    if any(p not in PROVIDERS for p in provs):
        raise Ai33Error(f"provider '{provider}' is not offered here - one of: {', '.join(PROVIDERS)}")
    out, more = [], False
    per = 100 if len(provs) == 1 else 30
    for p in provs:
        prm = {"provider": p, "page": max(1, int(page or 1)), "page_size": per}
        if q:
            prm["search"] = str(q)[:80]
        if language:
            prm["language"] = str(language)[:20]
        try:
            d = _http("GET", "/v3/voices", params=prm)
        except Ai33Error as e:
            if e.code in (401, 403) or str(e) == NO_KEY or len(provs) == 1:
                raise
            continue                                   # one provider down never empties a search
        more = more or bool((d.get("pagination") or {}).get("has_more"))
        for v in (d.get("data") or []):
            n = _norm(v, p) if isinstance(v, dict) else None
            if n:
                _SEEN[n["id"]] = n
                out.append(n)
    mine = {v["id"] for v in added()}
    return {"voices": [dict(v, added=v["id"] in mine) for v in out], "has_more": more}


def _lookup(vid):
    """one voice's details by its id: seen in a search, in the cached list, or asked from ai33 (its id as the search)"""
    if vid in _SEEN:
        return _SEEN[vid]
    for v in library():
        if v["id"] == vid:
            return v
    p, raw = vid.split("_", 1)
    for q in (raw, vid):
        try:
            for v in search(q, p)["voices"]:
                if v["id"] == vid:
                    return v
        except Ai33Error:
            break
    return None


def add(voice):
    """the member's pick (from a search, or a voice id typed by hand) -> added to every voice picker. Returns the voice."""
    vid = voice_id(voice)
    v = _lookup(vid)
    if v is None:
        raise Ai33Error(f"ai33 has no voice '{vid[:60]}' - copy its voice id again from ai33 (for example elevenlabs_..., minimax_...)")
    with _LOCK:
        vs = [x for x in added() if x["id"] != vid]
        vs.insert(0, v)
        _save_added(vs[:200])
    return dict(v, added=True)


def remove(voice):
    vid = str(voice or "").strip()
    vid = vid[5:] if vid.startswith("ai33:") else vid
    with _LOCK:
        _save_added([x for x in added() if x["id"] != vid])


def sample(voice):
    """a voice's own sample (ai33's preview link: free, no credits) -> a local mp3 path, fetched once and kept; None = none"""
    raw = str(voice or "").strip()
    raw = raw[5:] if raw.startswith("ai33:") else raw
    vid = raw if raw.startswith("clone_") and re.fullmatch(r"clone_[A-Za-z0-9_.:-]{1,120}", raw) else voice_id(voice)
    d = os.path.join(V.LIB, "_samples")
    path = os.path.join(d, "ai33_" + re.sub(r"[^A-Za-z0-9_.-]", "_", vid)[:120] + ".mp3")
    if os.path.isfile(path):
        return path
    if vid.startswith("clone_") and vid not in _CLONES:
        clones()
    v = (_CLONES.get(vid) if vid.startswith("clone_") else None) or next((x for x in added() if x["id"] == vid), None) \
        or _SEEN.get(vid) or (None if vid.startswith("clone_") else next((x for x in library() if x["id"] == vid), None))
    url = (v or {}).get("preview") or ""
    if not url.startswith("https://"):
        return None
    R = V._rq()
    os.makedirs(d, exist_ok=True)
    tmp = f"{path}.{os.getpid()}.part"
    try:
        with R.get(url, timeout=(10, 60), stream=True) as r:
            if r.status_code >= 300 or not str(r.url).startswith("https://"):
                return None
            n = 0
            with open(tmp, "wb") as f:
                for b in r.iter_content(1 << 16):
                    n += len(b)
                    if n > 8 << 20:                        # a sample is a few seconds: never a big file
                        raise Ai33Error("the sample is too big")
                    f.write(b)
        os.replace(tmp, path)
        return path
    except Exception:                                      # noqa: BLE001 - no sample is said on the page, never a crash
        return None
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def voice_id(voice):
    """"ai33:<id>" -> the provider-prefixed id ai33 expects (refusing what this tool never uses). A cloned voice of the
    member's ai33 account (clone_...) only once the member confirmed whose voice it is (clone_consent)."""
    v = str(voice or "").strip()
    vid = v[5:] if v.startswith("ai33:") else v
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{3,200}", vid):
        raise Ai33Error(NOT_VOICE.format(v=v[:60]))
    if vid.startswith("clone_"):
        if not clone_consent(vid):
            raise Ai33Error(NOT_CONFIRMED.format(v=v[:60]))
        return vid
    if vid.startswith(NEVER) or not vid.startswith(tuple(p + "_" for p in PROVIDERS)):
        raise Ai33Error(NOT_VOICE.format(v=v[:60]))
    return vid


# ------------------------------------------------------------------ the cloned voices of the member's own ai33 account
# The CLAUDE.md "My voices" consent rule: a clone is used only after the member confirmed, once per voice, "This is my own
# voice" or "I have written permission from <Name> to clone their voice" (the same sentences as My voices, V._consent) - on
# the page (My voices, the ai33 box) or `confirm` after the member said it in chat. The record (sentence, kind, speaker, when,
# who, which voice, which ai33 key) goes into user_voices/.ai33_clone_consent.json; a new key = confirmed again.
NOT_CONFIRMED = ("'{v}' is a cloned voice of your ai33 account that is not confirmed on this PC yet: in My voices (the ai33 box, "
                 "Your cloned voices on ai33) confirm whose voice it is - your own, or a person who gave you written permission")


def _consent_file():
    return os.path.join(V.LIB, ".ai33_clone_consent.json")


def _acct():
    """which ai33 key a confirmation belongs to: a short one-way fingerprint (never the key)"""
    import hashlib
    k = key()
    return hashlib.sha256(("rona-ai33|" + k).encode()).hexdigest()[:16] if k else ""


def clone_consent(vid):
    vid = str(vid or "")
    vid = vid[5:] if vid.startswith("ai33:") else vid
    r = ((V._j(_consent_file(), {}) or {}).get("voices") or {}).get(vid)
    if not isinstance(r, dict) or not r.get("text") or not r.get("at") or r.get("account") != _acct():
        return None
    return r


def clones():
    """the cloned voices of the member's ai33 account (GET /v3/voices?provider=clone, every page) with each one's
    confirmation -> [{"id", "name", "language", "gender", "preview", "consent": record | None}]"""
    out, page = [], 1
    while page <= 20:
        d = _http("GET", "/v3/voices", params={"provider": "clone", "page": page, "page_size": PAGE})
        for x in (d.get("data") or []):
            vid = str((x or {}).get("voice_id") or "").strip() if isinstance(x, dict) else ""
            if not vid:
                continue
            vid = vid if vid.startswith("clone_") else "clone_" + vid
            pv = str(x.get("preview_url") or "")
            lang = x.get("language") or x.get("locale") or ""
            out.append({"id": vid, "name": str(x.get("name") or vid)[:80], "provider": "clone",
                        "language": (", ".join(map(str, lang[:2])) if isinstance(lang, list) else str(lang))[:40],
                        "gender": str(x.get("gender") or "")[:12], "preview": pv if pv.startswith("https://") and len(pv) < 600 else "",
                        "consent": clone_consent(vid)})
        if not (d.get("pagination") or {}).get("has_more"):
            break
        page += 1
    with _LOCK:
        _CLONES.clear()
        _CLONES.update({c["id"]: c for c in out})
    return out


_CLONES = {}


def confirm_clone(voice, consent, speaker=None):
    """the member confirmed whose voice one of their ai33 clones is -> its record. Only a voice of the key's own clone list."""
    vid = str(voice or "").strip()
    vid = vid[5:] if vid.startswith("ai33:") else vid
    kind, text, spk = V._consent(consent, speaker)
    c = next((x for x in clones() if x["id"] == vid), None)
    if c is None:
        raise Ai33Error(f"'{vid[:60]}' is not a cloned voice of your ai33 account")
    rec = {"text": text, "kind": kind, "speaker": spk if kind == "permission" else None, "at": V._now(), "by": V._member(),
           "voice": vid, "name": c["name"], "account": _acct(), "source": "cloned on ai33"}
    with V._LOCK:
        d = V._j(_consent_file(), {}) or {}
        d.setdefault("voices", {})[vid] = rec
        d.setdefault("history", []).append(rec)
        V._w(_consent_file(), d)
    return rec


def forget_clone(voice):
    """drop a clone's confirmation: it stays on ai33, this PC no longer uses it"""
    vid = str(voice or "").strip()
    vid = vid[5:] if vid.startswith("ai33:") else vid
    with V._LOCK:
        d = V._j(_consent_file(), {}) or {}
        r = (d.get("voices") or {}).pop(vid, None)
        if r:
            d.setdefault("history", []).append(dict(r, forgotten_at=V._now()))
            V._w(_consent_file(), d)
    return bool(r)


def name_of(vid):
    try:
        for v in library():
            if v["id"] == vid:
                return v["name"]
    except Ai33Error:
        pass
    return vid.split("_", 1)[-1][:40]


def problem(voice, language=None):
    """a plain reason this voice cannot speak now (checked before any work), or None"""
    if not enabled():
        return NO_KEY
    try:
        voice_id(voice)
    except Ai33Error as e:
        return str(e)
    return None


def credits():
    d = _http("GET", "/v1/credits")
    for k in ("credits", "remain_credits", "ec_remain_credits", "balance"):
        if d.get(k) is not None:
            return d[k]
    return (d.get("data") or {}).get("credits") if isinstance(d.get("data"), dict) else None


# ------------------------------------------------------------------ speaking
def _task(tid):
    d = _http("GET", f"/v1/task/{tid}")
    return d.get("data") if isinstance(d.get("data"), dict) and "status" not in d else d


def _audio_url(t):
    md = t.get("metadata") if isinstance(t.get("metadata"), dict) else {}
    return md.get("audio_url") or t.get("output_uri") or md.get("output_uri")


def _lang(x):
    if not x:
        return "en"
    try:
        return V.lang_code(x)
    except V.VoiceError:
        s = str(x).strip().lower().replace("_", "-")
        return s.split("-")[0][:3] if re.fullmatch(r"[a-z]{2,3}(-[a-z0-9]{2,8})?", s) else "en"


def synth(text, voice, out_path, speed=1.0, language=None, progress=None, log=print, timing=True, **_):
    """speak a script with an ai33 library voice ("ai33:<voice id>") -> out_path (.wav / .mp3) + the script's own words with
    times. Returns the dict studio.voices.synth returns ("audio", "duration", "words", "engine", "label", "notes", ...)."""
    t0 = time.time()
    if not enabled():
        raise Ai33Error(NO_KEY)
    vid = voice_id(voice)
    lang = _lang(language)
    say_text = V.clean_text(text, lang)
    if not re.search(r"\w", say_text):
        raise V.VoiceError("there is nothing to say (the script is empty)")
    spoken, _toks = V.speakable(say_text, lang)
    speed = max(0.5, min(1.5, float(speed or 1.0)))
    name = name_of(vid)
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    os.makedirs(os.path.join(V.LIB, ".ai33_tmp"), exist_ok=True)
    tmpd = tempfile.mkdtemp(prefix="synth_", dir=os.path.join(V.LIB, ".ai33_tmp"))
    notes = []
    try:
        V._say(progress, 2, f"ai33 ({name}) is speaking {len(say_text.split())} words")
        d = _http("POST", "/v3/text-to-speech", data={"text": spoken, "voice_id": vid, "speed": f"{speed:.2f}",
                                                      "with_transcript": "false"}, timeout=(10, 120))
        tid = d.get("task_id") or ((d.get("data") or {}).get("task_id") if isinstance(d.get("data"), dict) else None)
        if not tid:
            raise Ai33Error("ai33 did not start the voice-over (no task id in its answer) - try again")
        while True:
            t = _task(tid)
            st = str(t.get("status") or "").lower()
            if st in ("done", "success", "completed"):
                break
            if st in ("error", "failed", "fail"):
                raise Ai33Error("ai33 could not make the voice-over: " + _scrub(t.get("error_message") or "no reason given")[:200])
            if time.time() - t0 > TASK_MAX_S:
                raise Ai33Error(f"ai33 has not finished the voice-over after {TASK_MAX_S // 3600} h - try again later")
            try:
                pct = int(t.get("progress") or 0)
            except (TypeError, ValueError):
                pct = 0
            V._say(progress, 5 + min(75, pct * 3 // 4), f"ai33 is speaking ({pct} %)")
            time.sleep(POLL)
        url = _audio_url(t)
        if not url or not str(url).startswith("https://"):
            raise Ai33Error("ai33 finished but sent no audio file - try again")
        V._say(progress, 82, "Downloading the voice-over")
        R = V._rq()
        raw = os.path.join(tmpd, "ai33" + (os.path.splitext(str(url).split("?")[0])[1] or ".mp3")[:5])
        with R.get(url, timeout=(10, 300), stream=True) as r:
            if r.status_code >= 300:
                raise Ai33Error(f"the ai33 audio file could not be downloaded ({r.status_code}) - try again")
            with open(raw, "wb") as f:
                for b in r.iter_content(1 << 16):
                    f.write(b)
        label = f"AI voice: {name} (ai33)"
        V._say(progress, 90, "Loudness and the AI-voice tag")
        ext = os.path.splitext(out_path)[1].lower()
        enc = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".m4a": ["-c:a", "aac", "-b:a", "192k"]}.get(ext, ["-c:a", "pcm_s16le"])
        V._loudnorm(raw, out_path, i_lufs=-16.0, tp=-2.0 if ext in (".mp3", ".m4a") else -1.5,
                    extra=["-ar", "48000", "-ac", "1"] + enc, meta={"comment": label, "title": label})
        dur = V._dur(out_path)
        words = []
        if timing:
            V._say(progress, 94, "Word times")
            words = V.align(say_text, V._asr(out_path, lang))
        took = time.time() - t0
        for nt in notes:
            log(f"[voices] note: {nt}")
        V._say(progress, 100, f"Done: {dur:.0f} s of voice")
        return {"audio": out_path, "duration": round(dur, 3), "words": words, "asr_words": [], "wer": None,
                "engine": f"ai33 - '{name}'", "voice": name, "voice_id": "ai33:" + vid, "language": lang, "chunks": 1,
                "retried_chunks": 0, "seconds": round(took, 1), "load_s": 0.0, "waited_s": 0.0,
                "s_per_min": round(took / max(1e-6, dur / 60), 1), "label": label, "notes": notes}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


# ------------------------------------------------------------------ console
if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    import argparse
    ap = argparse.ArgumentParser(prog="python -m studio.voice_ai33", description="ai33 online voices (api.ai33.pro)")
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("status")
    a = sp.add_parser("voices")
    a.add_argument("--provider", choices=PROVIDERS); a.add_argument("--search"); a.add_argument("--language")
    a.add_argument("--fresh", action="store_true")
    sp.add_parser("clones")
    a = sp.add_parser("confirm", help="ONLY after the member confirmed the sentence in chat")
    a.add_argument("voice"); g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--own", action="store_true"); g.add_argument("--permission-from")
    a = sp.add_parser("forget"); a.add_argument("voice")
    o = ap.parse_args()
    try:
        if o.cmd == "status":
            if not enabled():
                print(f"[ai33] {NO_KEY}")
            else:
                print("[ai33] key: found in .env (never shown)")
                try:
                    print(f"[ai33] credits: {credits()}")
                except Ai33Error as e:
                    print(f"[ai33] credits: could not be read ({e})")
        elif o.cmd == "voices":
            vs = library(o.provider, o.search, o.language, fresh=o.fresh)
            for v in vs:
                print(f"ai33:{v['id']:45s} {v['name'][:30]:30s} {v['language'][:20]:20s} {v['gender']}")
            print(f"[ai33] {len(vs)} voice(s)")
        elif o.cmd == "clones":
            cs = clones()
            for c in cs:
                print(f"ai33:{c['id']:22s} {c['name'][:34]:34s} " + (f"confirmed: '{c['consent']['text']}' on {c['consent']['at'][:10]}"
                                                                     if c["consent"] else "NOT confirmed (unusable until the member confirms whose voice it is)"))
            print(f"[ai33] {len(cs)} cloned voice(s) on your ai33 account")
        elif o.cmd == "confirm":
            r = confirm_clone(o.voice, "own" if o.own else "permission", o.permission_from)
            print(f"[ai33] confirmed: '{r['text']}' for {r['name']}")
        elif o.cmd == "forget":
            print("[ai33] " + ("confirmation dropped" if forget_clone(o.voice) else "it was not confirmed"))
        else:
            ap.print_help()
    except V.VoiceError as e:
        sys.exit(f"[ai33] {_scrub(e)}")
