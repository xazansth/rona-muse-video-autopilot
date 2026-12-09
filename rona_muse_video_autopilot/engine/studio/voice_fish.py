# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""FISH AUDIO - an ONLINE voice engine next to Voicebox and the local Chatterbox engine (studio/voices.py). Fast because
it makes the parts of a script AT THE SAME TIME (a member measured ~2 min for a 9-minute voice-over vs ~40 min locally).

  .env   FISH_API_KEY=...        the member's OWN key (https://fish.audio/app/api-keys/, free, no card), typed by the member.
                                 Read from .env at every use (no restart needed): when the .env file exists, FISH_* settings
                                 come ONLY from it (a copy python-dotenv put in this process's environment never keeps Fish
                                 on after the line is removed). It is never printed, logged, stored in a file, put in a page
                                 response or sent anywhere but https://api.fish.audio (API below is a constant - there is no
                                 setting that points it at another host; redirects are not followed; error texts are scrubbed).
         FISH_MODEL=s2.1-pro     optional: the Fish model (s2.1-pro, s2.1-pro-free, s2-pro, s1, drama-3). Default: the free
                                 s2.1-pro-free until FREE_UNTIL (2026-11-30). FROM that day on (Fish has not published the
                                 hour or time zone of the cut-off) there is NO default: Fish bills an unknown / retired model
                                 name as the paid s2.1-pro without an error, so the engine stops with a plain message and the
                                 member chooses the paid model themselves. FISH_FREE_UNTIL=<date> only if Fish extends it again.
         FISH_CONCURRENCY=8      optional: parts made at once (default 8, 1-50), never more than the account allows
                                 (Fish: 5 under $100 prepaid in total, 15 from $100, 50 from $1,000 - wallet cumulative_top_up).

  python -m studio.voice_fish status                   key found? / model / parallel limit / measured speed (never the key)
  python -m studio.voice_fish models                   the account's OWN voice models (GET /model?self=true) + consent state
  python -m studio.voice_fish upload <voice id>        prints the exact opt-in sentence for that voice (own / permission)
  python -m studio.voice_fish upload <voice id> --agree   ONLY after the member confirmed THAT sentence in chat, word for word
  python -m studio.voice_fish confirm <model id> --own | --permission-from "Name"   a voice made on fish.audio: ONLY after
                                                       the member confirmed "This is my own voice" / the permission sentence
  python -m studio.voice_fish forget <model id>        drops that confirmation (the model stays on Fish, unusable here)
  python -m studio.voice_fish remove <voice id>        deletes the Fish copy of one of My voices
  python -m studio.voices say fish:<model id> "text" -o out.mp3   /  shortvoice fish:<model id> --file script.txt -o voice.mp3

VOICES (the CLAUDE.md "My voices" consent rule applies to Fish too): "fish:<model id>" is accepted ONLY for a PRIVATE model of
the member's OWN Fish account - listed by GET /model?self=true (always self=true; the title / tag / author / licensed
searches of Fish's PUBLIC library - user-made clones of real celebrities and creators - are never called), whose author._id
is the key's user_id (GET /wallet/self/api-credit), whose visibility is "private", AND that has a consent record on this PC.
A pasted id that is not in that list is refused ("not in your Fish account"). Two kinds:
 (a) one of My voices uploaded by the explicit opt-in upload_voice(): the member confirms the opt-in sentence for THAT voice
     (optin_for: OPTIN for "This is my own voice", OPTIN_PERMISSION naming the speaker for a written-permission voice - the
     other person's permission must cover Fish's permanent licence too; a voice saved before the consent choice existed is
     refused), the stored sample pieces (prompt.wav: the checked 10-30 s, one speaker, no music) + their transcripts become
     ONE private Fish model (visibility=private sent explicitly - the docs disagree on the default - and read back with GET
     /model/<id> before anything is saved: not private = PATCH once, still not private = deleted again;
     enhance_audio_quality=false: the sample is already cleaned), created ONCE (a per-voice lock + a marker other processes
     see; the voice cannot be deleted meanwhile): its id + the consent record (the exact sentence, when, who confirmed,
     which model, which Fish account) go into user_voices/<id>/meta.json, but only after the new model shows up as a voice
     of the key's own account (else it is deleted again: "Fish account check failed"). Anything that fails after the model
     was created deletes it again (or queues the delete). That voice then speaks through Fish when the member picks
     "<name> · Fish" (id fish:<model id>) - never as a silent fallback for clone:<id>. Deleting the voice (or remove)
     deletes its Fish model too (or later: user_voices/.fish_pending_deletes.json, retried every time the model list is
     read, an entry dropped only after Fish answered its DELETE with 2xx / 404; hidden from the pickers until then).
 (b) a voice model the member made on fish.audio itself: this PC has no record of whose voice it is, so it is listed as
     "<title> · Fish (your account)" only after the member confirmed, once per model, "This is my own voice" or "I have
     written permission from <Name> to clone their voice" (My voices page, or `confirm` after the member said it in chat)
     -> user_voices/.fish_account_consent.json (sentence, kind, speaker, when, who, which model, which account). Until then
     the pickers show one disabled line; a public / link-shared model is never used.

SYNTH(text, voice, out) -> the SAME pipeline as the local engine (studio/voices.py): clean_text (brackets go: S2 models read
[words] as emotion directions) + speakable (English numbers spelled out) -> make_chunks (whole sentences, ~90-520 chars:
CHUNK 400) -> up to N parts in parallel (POST /v1/tts, the model header ALWAYS sent, wav 44.1 kHz mono for every
part, retries with exponential backoff + jitter on 429 / 5xx / network errors - TRIES at most, never an endless loop; a 429
also lowers the parallel limit by one; 401 / 402 / 404 / 422 stop at once; when one part fails for good the others stop
and the error names the part) -> a length check per part (babble / missing words -> made again once) -> per part: trim,
FORCED ALIGNMENT of the script's own words (studio.voices._force, wav2vec2; re-aligned sentence by sentence when the times
look wrong; the transcript only when there is no aligner for the language), the planned pauses (0.22 clause / 0.5 sentence
/ 0.9 paragraph), a part read > 20 % faster than its neighbours slowed -> loudness match (+-6 dB) + stitch -> -16 LUFS,
speed (atempo, pitch kept), the "AI voice: <name> (Fish Audio)" tag -> words (the script's tokens as written, with times).
A second take of a part (too long / too short) that Fish refuses keeps the first take (a note says so). The cost note
counts the bytes of EVERY request Fish answered with audio (second takes included). Speed is measured per account + PC
(user_voices/.fish_speed.json: wall-clock seconds per second of voice, network and word alignment included) - shown as
"about N min for 1,000 words" only once measured. Every JSON answer is checked (a proxy / login page = a plain FishError).
The pickers never wait for a slow Fish: after the first call the account + model lists are served from the cache and
refreshed in the background (one refresh at a time; speaking always re-checks the voice).
Fish's terms (checked 2026-10-22, https://fish.audio/terms/): a free account is for personal, non-commercial use; uploads
give Fish a worldwide, perpetual, irrevocable licence (it may train on them; deleting does not guarantee removal);
free-model requests may be kept to improve the model. The opt-in and the status say so. "paid" = an API top-up
(cumulative_top_up > 0) or an active paid plan (GET /wallet/self/package: a subscription that has not ended); when the
plan cannot be read the notice is worded for a free account without claiming it is one."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import concurrent.futures as _cf, contextlib, datetime as _dt, json, os, random, re, shutil, sys, tempfile, threading, time
from studio import voices as V

ROOT = V.ROOT
ENV_FILE = os.path.join(ROOT, ".env")
API = "https://api.fish.audio"               # the ONLY place the key is sent (tests swap this constant in-process, never by a setting)
MODELS = ("s2.1-pro", "s2.1-pro-free", "s2-pro", "s1", "drama-3")    # the exact values the `model` header accepts
FREE_MODEL, PAID_MODEL = "s2.1-pro-free", "s2.1-pro"
FREE_UNTIL = "2026-11-30"                    # Fish's free-model end date on 2026-10-22 (already pushed back 3 times)
PRICE = {"s2.1-pro": 15.0, "s2-pro": 15.0, "s1": 15.0, "s2.1-pro-free": 0.0, "drama-3": 50.0}    # $ per 1M UTF-8 bytes
TIERS = ((1000.0, 50), (100.0, 15), (0.0, 5))   # total prepaid $ -> parallel requests (an unknown account: 5)
DEFAULT_PARALLEL = 8
SR_F = 44100                                 # every part: wav, 44.1 kHz, mono
CHUNK = 400                                  # make_chunks max_chars for Fish (chunks of ~90-520 characters)
TRIES = 6                                    # attempts per part (429 / 5xx / network); waits BACKOFF * 2^k s (+-25 %), max 30 s
BACKOFF = 1.5
POLL = 3.0                                   # s between model-state checks after an upload
TTL, ERR_TTL = 300, 60                       # account + model list cache (s); a failed call is retried after ERR_TTL
STALE_MAX = 6 * 3600                         # the pickers may show a cached list this old while it is refreshed in the background
UPLOAD_WAIT = 180                            # s to wait for a new model to be trained (then saved as it is: resolve waits for it)
GROUP = "Fish Audio (online, fast)"
KEY_PAGE = "https://fish.audio/app/api-keys/"
PLAN_PAGE = "https://fish.audio/plan/"
OPTIN = ("I agree that my voice sample is uploaded to Fish Audio's servers and that Fish Audio keeps a permanent licence to it")
OPTIN_PERMISSION = ("I agree that the voice sample of {speaker} is uploaded to Fish Audio's servers and that Fish Audio keeps a "
                    "permanent licence to it, and {speaker}'s written permission covers this")
TERMS = ["The voice sample saved with this voice (the checked 10-30 s) is uploaded to Fish Audio's servers, in your own Fish account, as a private voice.",
         "Fish Audio's terms give Fish a worldwide, royalty-free, perpetual and irrevocable licence to what you upload; Fish may use it to train its models. Deleting the voice or your account does not guarantee it is removed from Fish.",
         "Every script you voice with Fish is sent to Fish Audio. Requests to the free model may be kept by Fish to improve its models.",
         "A free Fish account is for personal, non-commercial use under Fish's terms. For monetised videos use a paid Fish account (an API top-up or a paid plan).",
         "Only your own voice, or a voice you have written permission to use - the same rule as My voices. For another person's voice, their written permission must also cover this upload and Fish's permanent licence: ask them first."]
NOT_PRIVATE = ("This Fish voice is not private on fish.audio (it is '{vis}'): only PRIVATE voices of your own Fish account are "
               "used here - set it to private on fish.audio, or pick another voice")
NO_RECORD = ("'{title}' was made on fish.audio, so this PC has no record of whose voice it is: in My voices -> \"Voices in your "
             "Fish account\", confirm \"This is my own voice\" (or the written permission) once, then pick it again")
ACCT_CHECK = ("Fish account check failed: the new voice did not show up as a private voice of the account this key belongs "
              "to, so it was deleted again and nothing was saved here - try again later, or tell Rona")
NO_KEY = ("Fish Audio is not set up on this PC: get a free key at https://fish.audio/app/api-keys/ and add the line "
          "FISH_API_KEY=<your key> to the .env file in the studio folder (no restart needed)")
BAD_KEY = ("Fish Audio refused the key in .env (FISH_API_KEY): it is wrong, expired or was deleted. Make a new key at "
           "https://fish.audio/app/api-keys/ and replace the line in .env")
NO_CREDIT = ("Your Fish Audio account has no credit left for the model {model} (or its plan limit is reached). Add credit "
             "on https://fish.audio/plan/, or pick another voice")
RATE = ("Fish Audio is rate limiting this account (too many parts at once, or the free model's fair-use limit): wait a few "
        "minutes and try again, or put FISH_CONCURRENCY=3 in .env")
BUSY = "Fish Audio's servers are overloaded right now ({code}): try again in a few minutes"
NET = "Fish Audio cannot be reached ({what}): check the internet connection"
NOT_FOUND = ("This Fish voice is not in your Fish Audio account (deleted on fish.audio, or not yours): pick another voice - "
             "My voices can upload yours again")
_ID = re.compile(r"[A-Za-z0-9_-]{6,64}")


class FishError(V.VoiceError):
    """a Fish problem in plain words; retry = worth trying again (429 / 5xx / network)"""
    def __init__(self, msg, status=None, retry=False):
        super().__init__(msg)
        self.status, self.retry = status, retry


# ------------------------------------------------------------------ the key (.env) - never printed, never stored
def _env(name):
    """a .env setting (the last line wins, like python-dotenv). When the .env file exists it is the ONLY source: a copy that
    python-dotenv put in this process's environment (config.py / plan_gemini.py load it) must not keep Fish on after the
    member removed the line. Only without a .env file: the environment."""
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
    k = _env("FISH_API_KEY")
    return "" if not k or k.lower().startswith("your_") or k in ("...", "<your key>") else k


def enabled():
    return bool(key())


def _scrub(s):
    """an error text from Fish / requests with the key (and any bearer token) taken out"""
    s, k = str(s or ""), key()
    if k:
        s = s.replace(k, "***")
    return re.sub(r"(?i)bearer\s+[^\s\"']+", "Bearer ***", s)


# ------------------------------------------------------------------ HTTP (api.fish.audio only)
def _err(r, ctx=""):
    code = r.status_code
    try:
        body = r.json() if "json" in (r.headers.get("content-type") or "").lower() else {}
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    msg = _scrub(str(body.get("message") or body.get("reason") or (r.text or "")[:200])).strip()[:200]
    if code == 401:
        return FishError(BAD_KEY, code)
    if ctx == "create" and code in (400, 402, 403, 409, 422):
        return FishError(f"Fish Audio did not accept a new voice on this account ({code}: {msg or 'no reason given'}). A free "
                         "Fish account may have no room for private voices - check your plan on https://fish.audio/plan/", code)
    if code == 402:
        return FishError(NO_CREDIT.format(model=_env("FISH_MODEL") or FREE_MODEL), code)
    if code in (403, 404) and ctx in ("tts", "model"):
        return FishError(NOT_FOUND, code)
    if code == 403:
        return FishError(BAD_KEY, code)
    if code == 429:
        return FishError(RATE, code, retry=True)
    if code >= 500:
        return FishError(BUSY.format(code=code), code, retry=True)
    if code in (400, 422) and ctx == "tts" and re.search(r"reference|model.{0,20}(not|exist|found)", msg, re.I):
        return FishError(NOT_FOUND + f" ({msg})", code)
    return FishError(f"Fish Audio refused the request ({code}: {msg or 'no reason given'})", code)


def _http(method, path, params=None, json_body=None, data=None, files=None, headers=None, timeout=(10, 60), sess=None, ctx=""):
    k = key()
    if not k:
        raise FishError(NO_KEY)
    R = V._rq()
    h = {"Authorization": "Bearer " + k}
    h.update(headers or {})
    try:
        r = (sess or R).request(method, API + path, params=params, json=json_body, data=data, files=files, headers=h,
                                timeout=timeout, allow_redirects=False)
    except R.exceptions.Timeout:
        raise FishError(NET.format(what="no answer in time"), retry=True) from None
    except R.exceptions.RequestException as e:
        raise FishError(NET.format(what=type(e).__name__), retry=True) from None
    if r.status_code >= 300:
        raise _err(r, ctx)
    return r


def _json(r):
    """a Fish answer's JSON object, or a plain FishError (a proxy / captive-portal / login page answering 200 with HTML)"""
    try:
        d = r.json()
    except ValueError:
        raise FishError("Fish Audio sent an answer that is not JSON (a proxy or a login page in between?) - try again later",
                        r.status_code, retry=True) from None
    if not isinstance(d, dict):
        raise FishError("Fish Audio sent an answer this tool does not understand - try again later", r.status_code, retry=True)
    return d


_C, _CL, _NL, _BG = {}, threading.Lock(), {}, set()   # cache, its guard, one lock per cached call, background refreshes


def _lock_for(name):
    with _CL:
        return _NL.setdefault(name, threading.RLock())


def _fresh_hit(e, kh):
    return e and e["k"] == kh and time.time() - e["t"] < (TTL if e["err"] is None else ERR_TTL)


def _store(name, kh, fn):
    try:
        v = fn()
    except FishError as ex:
        _C[name] = {"k": kh, "t": time.time(), "v": None, "err": ex}
        raise
    _C[name] = {"k": kh, "t": time.time(), "v": v, "err": None}
    return v


def _refresh_bg(name, fn, kh):
    """refresh one cached call in the background (one at a time per call); a network blip keeps the old value"""
    with _CL:
        if name in _BG:
            return
        _BG.add(name)

    def run():
        try:
            with _lock_for(name):
                old = _C.get(name)
                if _fresh_hit(old, kh):                  # someone else refreshed it meanwhile
                    return
                try:
                    _store(name, kh, fn)
                except Exception as ex:
                    if old and old["err"] is None and old["k"] == kh and (not isinstance(ex, FishError) or ex.retry):
                        _C[name] = dict(old, t=time.time() - TTL + ERR_TTL)     # keep the old list, try again after ERR_TTL
        finally:
            with _CL:
                _BG.discard(name)
    threading.Thread(target=run, daemon=True, name=f"fish-refresh-{name}").start()


def _cached(name, fn, fresh=False, stale_ok=False):
    """fn() cached TTL s per key (a changed key in .env = a new account), a failure ERR_TTL s; one call at a time PER NAME
    (a slow wallet call never blocks the model list of another caller). stale_ok (the pickers): an expired value (up to
    STALE_MAX old) is returned at once and refreshed in the background"""
    kh = hash(key())
    if not fresh:
        e = _C.get(name)
        if _fresh_hit(e, kh):
            if e["err"] is not None:
                raise e["err"]
            return e["v"]
        if stale_ok and e and e["k"] == kh and e["err"] is None and time.time() - e["t"] < STALE_MAX:
            _refresh_bg(name, fn, kh)
            return e["v"]
    with _lock_for(name):
        e = _C.get(name)
        if not fresh and _fresh_hit(e, kh):              # another thread finished the same call while this one waited
            if e["err"] is not None:
                raise e["err"]
            return e["v"]
        return _store(name, kh, fn)


def _drop_cache(*names):
    with _CL:
        for n in names or list(_C):
            _C.pop(n, None)


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _when(s):
    try:
        t = _dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=_dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _plan(pkg):
    """True = an active paid plan (a subscription that has not ended), False = the package shows none, None = unknown"""
    if not isinstance(pkg, dict):
        return None
    if not pkg.get("stripe_subscription_id"):
        return False
    end = _when(pkg.get("current_period_end") or pkg.get("cancel_at") or pkg.get("finished_at"))
    return end is None or end > _dt.datetime.now(_dt.timezone.utc)


def account(fresh=False, stale_ok=False):
    """{"user_id", "credit", "top_up", "free_credit", "plan", "paid", "parallel"} of the key's account (GET
    /wallet/self/api-credit + /wallet/self/package). paid: True = an API top-up or an active paid plan, False = neither,
    None = the plan could not be read (and no top-up)"""
    def go():
        d = _json(_http("GET", "/wallet/self/api-credit", params={"check_free_credit": "true"}, timeout=(6, 20), ctx="wallet"))
        top = _num(d.get("cumulative_top_up"))
        try:
            plan = _plan(_json(_http("GET", "/wallet/self/package", timeout=(6, 20), ctx="wallet")))
        except FishError as e:
            if e.status == 401:
                raise
            plan = False if e.status == 404 else None        # no package at all = no paid plan
        paid = True if (top or 0.0) > 0 or plan else (False if plan is False else None)
        return {"user_id": str(d.get("user_id") or ""), "credit": _num(d.get("credit")), "top_up": top,
                "free_credit": d.get("has_free_credit"), "plan": plan, "paid": paid,
                "parallel": next(n for lim, n in TIERS if (top or 0.0) >= lim)}
    return _cached("acct", go, fresh, stale_ok)


def own_models(fresh=False, stale_ok=False):
    """the account's OWN voice models: GET /model?self=true (always; never the public library), author = the key's user.
    Queued deletes are sent first, before any filter (a model hidden by the author / type / id checks is still deleted).
    Every entry keeps its visibility: only "private" ones are usable (resolve / picker)."""
    def go():
        _flush_pending()
        uid = account(fresh)["user_id"]
        if not uid:
            raise FishError("Fish Audio did not say which account this key belongs to - try again later")
        items, page = [], 1
        while page <= 10:
            d = _json(_http("GET", "/model", params={"self": "true", "page_size": 100, "page_number": page, "sort_by": "created_at"},
                            timeout=(6, 30), ctx="list"))
            got = [m for m in (d.get("items") or []) if isinstance(m, dict)]
            items += got
            if len(got) < 100 or d.get("has_more") is False or len(items) >= int(_num(d.get("total")) or 0):
                break
            page += 1
        hidden, out = _pending_ids(), []
        for m in items:
            if str(((m.get("author") or {}).get("_id")) or "") != uid:     # the guard: never another author's voice
                continue
            if m.get("type") not in (None, "tts") or m.get("dmca_taken_down") or m.get("takedown_category"):
                continue
            if not _ID.fullmatch(str(m.get("_id") or "")) or m["_id"] in hidden:
                continue
            out.append({"id": m["_id"], "title": str(m.get("title") or "")[:80], "state": m.get("state"),
                        "visibility": m.get("visibility"), "languages": list(m.get("languages") or []),
                        "created_at": m.get("created_at")})
        return out
    return _cached("models", go, fresh, stale_ok)


# ------------------------------------------------------------------ model / parallel / speed
def _day(s):
    try:
        return _dt.date.fromisoformat(str(s).strip()[:10])
    except ValueError:
        return None


def model_name(today=None):
    """the Fish model to send in the `model` header (ALWAYS sent): FISH_MODEL, else the free model while it lasts.
    An unknown name or the free model ON or after its end date -> an error (Fish would silently bill s2.1-pro). The end
    day itself already counts as ended: Fish has not published the hour or time zone of the cut-off (at most one free day
    is lost, never a request billed by surprise)"""
    today = today or _dt.datetime.now(_dt.timezone.utc).date()
    until = _day(_env("FISH_FREE_UNTIL")) or _day(FREE_UNTIL)
    ended = (f"Fish Audio's free model ({FREE_MODEL}) ends on {until} (this tool stops using it on that day, because Fish has "
             "not said at what hour, and after the end Fish bills the paid model without an error): nothing was sent. To keep "
             f"using Fish, choose the paid model yourself - add FISH_MODEL={PAID_MODEL} to .env (about $15 per million "
             "characters: ~$0.11 for a 9-minute voice-over) - or pick another voice. If Fish extended the free model again, "
             "add FISH_FREE_UNTIL=<the new end date>")
    want = _env("FISH_MODEL")
    if want:
        if want not in MODELS:
            raise FishError(f"FISH_MODEL={want[:40]} in .env is not a Fish Audio model ({', '.join(MODELS)}): nothing was sent "
                            "(Fish would silently use the paid model for an unknown name)")
        if want == FREE_MODEL and today >= until:
            raise FishError(ended)
        return want
    if today >= until:
        raise FishError(ended)
    return FREE_MODEL


def parallel(stale_ok=False):
    """(parts at once, what the account allows, what FISH_CONCURRENCY asks for)"""
    try:
        want = int(_env("FISH_CONCURRENCY") or DEFAULT_PARALLEL)
    except ValueError:
        want = DEFAULT_PARALLEL
    want = max(1, min(50, want))
    try:
        cap = account(stale_ok=stale_ok)["parallel"]
    except FishError as e:
        if not e.retry:
            raise
        cap = TIERS[-1][1]
    return min(want, cap), cap, want


def _speed_file():
    return os.path.join(V.LIB, ".fish_speed.json")


def _record_speed(rtf, parts, par, model, voice_s):
    d = V._j(_speed_file(), {}) or {}
    rec = (d.get("recent") or [])[-9:] + [{"at": V._now(), "rtf": round(rtf, 3), "parts": parts, "parallel": par,
                                          "model": model, "voice_s": round(voice_s, 1)}]
    try:
        V._w(_speed_file(), {"recent": rec})
    except Exception:
        pass


def minutes_for(words):
    """measured minutes for a script of N words on this account + PC (None until a voice-over of 20 s+ was made)"""
    rec = [r["rtf"] for r in (V._j(_speed_file(), {}) or {}).get("recent") or [] if r.get("rtf")]
    if not rec:
        return None
    return round(words / 2.7 * V._median(rec) / 60, 1)


# ------------------------------------------------------------------ which voice
def fish_id(meta):
    return str((((meta or {}).get("engines") or {}).get("fish") or {}).get("model_id") or "") or None


def voice_for(mid):
    """the My voices entry whose Fish copy this model is, or None"""
    for v in V.list_voices():
        if fish_id(v) == str(mid):
            return v
    return None


def _lang(x, default="en"):
    if not x:
        return default
    try:
        return V.lang_code(x)
    except V.VoiceError:
        s = str(x).strip().lower().replace("_", "-")
        if re.fullmatch(r"[a-z]{2,3}(-[a-z0-9]{2,8})?", s):
            return s.split("-")[0]
        raise V.VoiceError(f"language '{str(x)[:30]}' is not known - use its code (for example en, fr, es, hi, ar)")


def optin_for(v):
    """(the exact opt-in sentence the member confirms before THIS saved voice is uploaded to Fish, None) or (None, why not):
    "This is my own voice" -> OPTIN; written permission -> OPTIN_PERMISSION naming the speaker (their permission must cover
    Fish's permanent licence too); a voice saved before the consent choice existed -> refused (whose voice is unclear)"""
    c = (v or {}).get("consent") or {}
    if not c.get("at"):
        return None, f"'{(v or {}).get('name', '?')}' has no consent record on this PC: add it again in My voices first"
    kind = c.get("kind")
    if kind == "own":
        return OPTIN, None
    if kind == "permission":
        spk = re.sub(r"\s+", " ", str(c.get("speaker") or "")).strip()
        if len(re.sub(r"[^\w]", "", spk)) >= 2:
            return OPTIN_PERMISSION.format(speaker=spk), None
    return None, (f"'{v.get('name', '?')}' was saved before My voices asked whose voice it is, so it cannot go to Fish Audio: "
                  "add it again in My voices (\"This is my own voice\" or the written-permission choice), then upload that one")


def _mine_ok(v, mid):
    """one of My voices really is the opted-in owner of this Fish model (its consent record names the model)"""
    f = ((v or {}).get("consent") or {}).get("fish") or {}
    return bool(v and fish_id(v) == mid and f.get("model_id") == mid and f.get("at") and f.get("text") and not f.get("removed_at"))


def _acct_file():
    return os.path.join(V.LIB, ".fish_account_consent.json")


def _acct_consent():
    return ((V._j(_acct_file(), {}) or {}).get("models") or {})


def account_consent(mid, uid=None):
    """the consent record of a voice made on fish.audio (this account), or None"""
    r = _acct_consent().get(str(mid))
    if not isinstance(r, dict) or not r.get("at") or not r.get("text"):
        return None
    if uid is not None and r.get("account") != uid:
        return None                                  # confirmed for another Fish account (the key changed)
    return r


def confirm_account_model(mid, consent, speaker=None):
    """the member confirmed whose voice a model made on fish.audio is ("own", or "permission" + speaker: the SAME sentences
    as My voices, V._consent) -> its record in user_voices/.fish_account_consent.json. Only a PRIVATE model of the key's own
    account that is not a copy of one of My voices (those have their own record)."""
    kind, text, spk = V._consent(consent, speaker)
    acct = account(fresh=True)
    m = next((x for x in own_models(fresh=True) if x["id"] == str(mid)), None)
    if m is None:
        raise FishError(NOT_FOUND)
    if m["visibility"] != "private":
        raise FishError(NOT_PRIVATE.format(vis=m["visibility"] or "unknown"))
    if voice_for(m["id"]):
        raise V.VoiceError("This Fish voice is the copy of one of My voices: its consent is the voice's own record")
    rec = {"text": text, "kind": kind, "speaker": spk if kind == "permission" else None, "at": V._now(), "by": V._member(),
           "model_id": m["id"], "title": m["title"], "account": acct["user_id"], "source": "made on fish.audio"}
    with V._LOCK:
        d = V._j(_acct_file(), {}) or {}
        d.setdefault("models", {})[m["id"]] = rec
        d.setdefault("history", []).append(rec)
        V._w(_acct_file(), d)
    return rec


def forget_account_model(mid):
    """drop the confirmation of a voice made on fish.audio (it stays on Fish; this PC no longer uses it)"""
    with V._LOCK:
        d = V._j(_acct_file(), {}) or {}
        r = (d.get("models") or {}).pop(str(mid), None)
        if r:
            d.setdefault("history", []).append(dict(r, forgotten_at=V._now()))
            V._w(_acct_file(), d)
    return bool(r)


def _usable(m, uid, mine=None):
    """(ok, why) for one of own_models(): private + a consent record on this PC (My voices opt-in or a confirmed
    fish.audio voice)"""
    if m.get("visibility") != "private":
        return False, NOT_PRIVATE.format(vis=m.get("visibility") or "unknown")
    if mine is None:                                 # None = look it up; False = known not to be one of My voices
        mine = voice_for(m["id"])
    if mine:
        return (True, None) if _mine_ok(mine, m["id"]) else (False, NOT_FOUND)
    if account_consent(m["id"], uid):
        return True, None
    return False, NO_RECORD.format(title=m.get("title") or "This Fish voice")


def resolve(voice, fresh=False):
    """"fish:<model id>" | one of My voices with a Fish copy (clone:<id> / id / its meta) -> {"model_id", "name", "mine",
    "language", "title"}. Only a TRAINED, PRIVATE model of the member's OWN account (own_models) with a consent record on
    this PC (_usable) passes."""
    mine = voice if isinstance(voice, dict) else None
    s = "" if mine else str(voice or "").strip()
    if s.startswith("fish:"):
        mid = s[5:].strip()
    else:
        mine = mine or V.get(s)
        mid = fish_id(mine)
        if not mid:
            raise V.VoiceError(f"'{mine['name']}' has no Fish Audio copy yet: in My voices press \"Also use Fish Audio\" first")
    if not _ID.fullmatch(mid or "") or mid in _pending_ids():
        raise FishError(NOT_FOUND)
    m = next((x for x in own_models(fresh) if x["id"] == mid), None)
    if m is None and not fresh:                      # made a moment ago (or the list is older): ask Fish once more
        m = next((x for x in own_models(True) if x["id"] == mid), None)
    if m is None:
        raise FishError(NOT_FOUND)
    mine = mine if (mine and fish_id(mine) == mid) else voice_for(mid)
    ok, why = _usable(m, account()["user_id"], mine)
    if not ok:
        raise FishError(why)
    if m["state"] == "failed":
        raise FishError("Fish Audio could not build this voice (its state is 'failed'): upload it again from My voices")
    if m["state"] != "trained":
        raise FishError(f"This Fish voice is still being prepared on Fish Audio ({m['state']}): try again in a minute")
    lang = (mine or {}).get("language") or (m["languages"][0] if m["languages"] else "en")
    return {"model_id": mid, "name": (mine or {}).get("name") or m["title"] or "Fish voice", "mine": mine, "title": m["title"],
            "language": lang}


def problem(voice, language=None):
    """why this Fish voice cannot be used now (plain words), or None. A network blip is not a problem here (the job says it)"""
    if not enabled():
        return NO_KEY
    try:
        model_name()
        r = resolve(voice)
        _lang(language or r["language"])
    except FishError as e:
        return None if e.retry else str(e)
    except V.VoiceError as e:
        return str(e)
    return None


# ------------------------------------------------------------------ deleted voices whose Fish copy is still on Fish
def _pending_file():
    return os.path.join(V.LIB, ".fish_pending_deletes.json")


def _pending_ids():
    return {str(x.get("id")) for x in (V._j(_pending_file(), {}) or {}).get("models") or []}


def _pending_add(mid, name):
    with V._LOCK:
        p = [x for x in (V._j(_pending_file(), {}) or {}).get("models") or [] if x.get("id") != mid]
        V._w(_pending_file(), {"models": p + [{"id": mid, "name": name, "since": V._now()}]})


def _flush_pending():
    """send the queued DELETEs (copies of voices deleted while Fish could not be reached, uploads that failed half-way) -
    for EVERY queued id, before the model list is filtered (so a model hidden by the author / type / id checks is still
    deleted). An entry leaves the queue only when Fish answered its DELETE with 2xx or 404 (already gone)."""
    p = (V._j(_pending_file(), {}) or {}).get("models") or []
    if not p:
        return
    done = set()
    for x in p:
        mid = str(x.get("id") or "")
        if not _ID.fullmatch(mid):
            done.add(mid); continue
        try:
            _http("DELETE", f"/model/{mid}", timeout=(6, 20), ctx="model")
        except FishError as e:
            if e.status != 404:
                continue                             # 401 / 403 / 5xx / network: stays queued (and hidden), tried next time
        done.add(mid)
    if not done:
        return
    with V._LOCK:                                    # re-read: a delete may have been queued meanwhile
        keep = [x for x in (V._j(_pending_file(), {}) or {}).get("models") or [] if str(x.get("id") or "") not in done]
        if keep:
            V._w(_pending_file(), {"models": keep})
        else:
            with contextlib.suppress(OSError):
                os.remove(_pending_file())


def delete_model(mid, name=""):
    """delete a Fish model of the member's account -> True (gone: 2xx or 404) / False (anything else: queued, deleted the
    next time the model list is read, hidden from the pickers until then)"""
    try:
        _http("DELETE", f"/model/{mid}", timeout=(6, 30), ctx="model")
    except FishError as e:
        if e.status != 404:
            _pending_add(mid, name)
            _drop_cache("models")
            return False
    _drop_cache("models")
    return True


def _discard(mid, name):
    """an upload that failed after Fish created the model: delete it again, or queue the delete - never leave it there"""
    try:
        delete_model(mid, name)
    except Exception:                                # even a broken queue file: one more try to say where it is
        with contextlib.suppress(Exception):
            _pending_add(mid, name)


# ------------------------------------------------------------------ opt-in: one of My voices -> a private Fish model
_UPL = {}


def _vlock(vid):
    with _CL:
        return _UPL.setdefault(vid, threading.Lock())


@contextlib.contextmanager
def _upload_marker(vid, name):
    """one upload per voice on this PC: a marker file other processes (the console, a second studio) see"""
    f = os.path.join(V._vdir(vid), ".fish-upload.json")
    try:
        d = V._j(f, {}) or {}
    except Exception:
        d = {}
    if d.get("pid") and d["pid"] != os.getpid() and V._pid_alive(d["pid"]):
        raise V.VoiceError(f"An upload of '{name}' to Fish Audio is already running (another window or the console): wait for "
                           "it to finish, then look again")
    V._w(f, {"pid": os.getpid(), "since": V._now()})
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(f)


def _wait_private(mid, state):
    """read the new model back (GET /model/<id>, always - the create answer may say nothing about visibility): not private
    -> PATCH once -> still not private = an error (the caller deletes it). Then wait until it is trained (UPLOAD_WAIT s at
    most; after that it is saved as it is and resolve() waits for it). -> its state"""
    t0, patched = time.time(), False
    while True:
        m = _json(_http("GET", f"/model/{mid}", timeout=(6, 30), ctx="model"))
        state = m.get("state") or state
        if m.get("visibility") != "private":         # never a public / link-shared copy of a member's voice
            if patched:
                raise FishError("Fish Audio made the voice visible to others instead of private, so it was deleted again")
            with contextlib.suppress(FishError):
                _http("PATCH", f"/model/{mid}", json_body={"visibility": "private"}, ctx="model")
            patched = True
            continue
        if state == "failed":
            raise FishError("Fish Audio could not build a voice from your sample (state 'failed'), so it was deleted again")
        if state == "trained" or time.time() - t0 >= UPLOAD_WAIT:
            return state
        time.sleep(POLL)


def upload_voice(vid, agree, log=print):
    """the member's explicit opt-in (agree = optin_for(voice) word for word): the saved voice's sample pieces -> ONE
    private Fish model, created once; meta.json gets engines.fish + consent.fish (text, when, who, which model, which
    account) only after the model was read back private and shows up in the key's own account"""
    if not enabled():
        raise FishError(NO_KEY)
    v = V.get(vid)
    want, why = optin_for(v)
    if not want:
        raise V.VoiceError(why)
    if str(agree or "").strip() != want:
        raise V.VoiceError(f"To upload '{v['name']}' to Fish Audio, confirm this sentence first: \"{want}\"")
    with _vlock(v["id"]), _upload_marker(v["id"], v["name"]), V._busy(v["id"]):   # the voice cannot be deleted meanwhile
        v = V.get(v["id"])                           # another upload may have finished while this one waited
        acct = account(fresh=True)
        mid = fish_id(v)
        if mid and _mine_ok(v, mid) and any(m["id"] == mid and m["visibility"] == "private" for m in own_models(fresh=True)):
            log(f"[fish] '{v['name']}' is already on Fish Audio (model {mid})")
            return v
        vdir = V._vdir(v["id"])
        pieces = [pc for pc in (v.get("pieces") or [{"file": "prompt.wav", "text": v.get("reference_text") or ""}])
                  if os.path.isfile(os.path.join(vdir, pc.get("file") or ""))][:20]
        if not pieces:
            raise V.VoiceError(f"the sample of '{v['name']}' is missing on this PC - add the voice again")
        texts = [str(pc.get("text") or "").strip()[:1000] for pc in pieces]
        data = [("type", "tts"), ("title", v["name"][:60]), ("train_mode", "fast"), ("visibility", "private"),
                ("enhance_audio_quality", "false"), ("generate_sample", "false"),
                ("description", "My voices (Rona Studio): the member's own voice or a voice used with written permission. AI voice.")]
        if all(texts):                               # one transcript per file, or none (Fish then transcribes them itself)
            data += [("texts", t) for t in texts]
        fhs = []
        try:
            files = []
            for pc in pieces:
                fh = open(os.path.join(vdir, pc["file"]), "rb"); fhs.append(fh)
                files.append(("voices", (os.path.basename(pc["file"]), fh, "audio/wav")))
            log(f"[fish] uploading {len(files)} sample piece(s) of '{v['name']}' to Fish Audio (private)")
            r = _http("POST", "/model", data=data, files=files, timeout=(15, 300), ctx="create")
        finally:
            for fh in fhs:
                fh.close()
        try:
            d = r.json()
        except ValueError:
            d = None
        mid = str((d or {}).get("_id") or "") if isinstance(d, dict) else ""
        if not _ID.fullmatch(mid):
            raise FishError("Fish Audio did not send back the new voice's id - nothing was saved here. If a voice called "
                            f"'{v['name'][:60]}' shows up in your account on fish.audio, delete it there")
        try:                                         # from here on, ANY failure deletes the new model again (or queues it)
            state = _wait_private(mid, d.get("state"))
            mine_list = own_models(fresh=True)
            if not any(m["id"] == mid and m["visibility"] == "private" for m in mine_list):
                raise FishError(ACCT_CHECK)          # the wallet's user_id and the model's author do not match
            now = V._now()
            rec = {"text": want, "kind": (v.get("consent") or {}).get("kind"),
                   "speaker": (v.get("consent") or {}).get("speaker") if (v.get("consent") or {}).get("kind") == "permission" else None,
                   "at": now, "by": V._member(), "model_id": mid, "account": acct["user_id"], "visibility": "private",
                   "pieces": [os.path.basename(pc["file"]) for pc in pieces], "terms_checked": "2026-10-22"}
            with V._LOCK:
                v = V.get(v["id"])
                v.setdefault("engines", {})["fish"] = {"model_id": mid, "state": state, "visibility": "private", "created": now}
                c = v.setdefault("consent", {})
                c["fish"] = rec
                c["fish_history"] = (c.get("fish_history") or []) + [rec]
                V._w(os.path.join(vdir, "meta.json"), v)
        except BaseException:
            _discard(mid, v["name"])
            raise
    _drop_cache("models")
    log(f"[fish] '{v['name']}' is on Fish Audio as a private voice (model {mid}, {state})")
    return v


def remove_voice(vid):
    """delete the Fish copy of one of My voices (the voice stays on this PC) -> {"removed", "pending"}"""
    v = V.get(vid)
    with _vlock(v["id"]):                            # waits for an upload of this voice that is still running
        return _remove(vid)


def _remove(vid):
    v = V.get(vid)
    mid = fish_id(v)
    if not mid:
        return {"removed": False, "pending": False}
    gone = delete_model(mid, v["name"]) if enabled() else (_pending_add(mid, v["name"]) or False)
    with V._LOCK:
        v = V.get(vid)
        (v.get("engines") or {}).pop("fish", None)
        f = (v.get("consent") or {}).get("fish")
        if f:
            f["removed_at"] = V._now()
        V._w(os.path.join(V._vdir(v["id"]), "meta.json"), v)
    return {"removed": True, "pending": not gone}


# ------------------------------------------------------------------ the pickers + the page's status
def _short(e):
    s = str(e)
    return ("the key in .env (FISH_API_KEY) was refused" if s == BAD_KEY else "it cannot be reached right now" if
            getattr(e, "retry", False) else s[:120])


def free_note(paid):
    """the terms notice: None for a paid account (an API top-up or an active paid plan); never claims an account is free
    when its plan could not be read"""
    if paid is True:
        return None
    if paid is False:
        return ("Fish's terms: this Fish account shows no API top-up and no paid plan - a free Fish account is for personal, "
                "non-commercial use; for monetised videos use a paid Fish account (an API top-up or a paid plan)")
    return ("Fish's terms: a FREE Fish account is for personal, non-commercial use - for monetised videos use a paid Fish "
            "account (an API top-up or a paid plan)")


def picker():
    """GET /api/voices' "Fish Audio (online, fast)" group (only with a key): My voices' Fish copies ("<name> · Fish") +
    the account's own CONFIRMED private models ("<title> · Fish (your account)"); voices made on fish.audio that nobody
    confirmed yet = one disabled line; a problem = one disabled line in plain words. Never waits for a slow Fish after
    the first call (stale_ok: the cached lists, refreshed in the background)."""
    if not enabled():
        return []
    hidden = _pending_ids()
    mine = {fish_id(v): v for v in V.list_voices() if fish_id(v)}
    mine = {m: v for m, v in mine.items() if _mine_ok(v, m)}
    try:
        model_name()
    except FishError as e:
        return [{"id": "", "name": f"Fish Audio: {str(e)[:110]}...", "group": GROUP, "disabled": True}]
    try:
        ms = own_models(stale_ok=True)
        uid = account(stale_ok=True)["user_id"]
    except FishError as e:
        out = [{"id": "fish:" + m, "name": f"{v['name']} · Fish", "group": GROUP} for m, v in mine.items()
               if m not in hidden] if e.retry else []
        return out + [{"id": "", "name": f"Fish Audio: {_short(e)}", "group": GROUP, "disabled": True}]
    trained = [m for m in ms if m["state"] == "trained" and m["id"] not in hidden]
    out = [{"id": "fish:" + m["id"], "name": f"{mine[m['id']]['name']} · Fish", "group": GROUP}
           for m in trained if m["id"] in mine and m["visibility"] == "private"]
    todo = 0
    for m in trained:
        if m["id"] in mine:
            continue
        ok, _ = _usable(m, uid, mine=False)
        if ok:
            out.append({"id": "fish:" + m["id"], "name": f"{m['title'] or 'Fish voice'} · Fish (your account)", "group": GROUP})
        elif m["visibility"] == "private" and not voice_for(m["id"]):
            todo += 1
    if todo:
        out.append({"id": "", "group": GROUP, "disabled": True,
                    "name": f"{todo} voice{'s' if todo > 1 else ''} made on fish.audio: confirm whose voice in My voices first"})
    return out or [{"id": "", "name": "No Fish voices yet: My voices -> Also use Fish Audio", "group": GROUP, "disabled": True}]


def account_models(stale_ok=True):
    """the voices of the member's Fish account that are NOT a copy of one of My voices, for the My voices page (title,
    state, visibility, confirmed + its sentence); never the account id"""
    ms, uid = own_models(stale_ok=stale_ok), account(stale_ok=stale_ok)["user_id"]
    out = []
    for m in ms:
        if voice_for(m["id"]):
            continue
        c = account_consent(m["id"], uid)
        ok, why = _usable(m, uid, mine=False)
        out.append({"id": m["id"], "value": "fish:" + m["id"], "title": m["title"] or "Fish voice", "state": m["state"],
                    "visibility": m["visibility"], "private": m["visibility"] == "private", "usable": ok,
                    "confirmed": bool(c), "consent_text": (c or {}).get("text"), "consent_at": (c or {}).get("at"),
                    "consent_by": ((c or {}).get("by") or {}).get("name"),
                    "why": None if ok else (why if not why.startswith("'") else None)})
    return out


def status(fresh=False):
    """what the page / doctor show (never the key, never the account id)"""
    st = {"enabled": enabled(), "group": GROUP, "key_page": KEY_PAGE, "optin": OPTIN, "terms": TERMS, "free_model": FREE_MODEL,
          "free_until": str(_day(_env("FISH_FREE_UNTIL")) or FREE_UNTIL), "model": None, "model_error": None, "parallel": None,
          "cap": None, "paid": None, "plan": None, "account_error": None, "per_1000_words_min": minutes_for(1000),
          "measured": len((V._j(_speed_file(), {}) or {}).get("recent") or []), "account_models": [],
          "pending_deletes": len(_pending_ids()), "consent_own": V.CONSENT_OWN, "consent_permission": V.CONSENT_PERMISSION}
    if not st["enabled"]:
        return st
    try:
        st["model"] = model_name()
    except FishError as e:
        st["model_error"] = str(e)
    try:
        a = account(fresh, stale_ok=not fresh)
        n, cap, _ = parallel(stale_ok=not fresh)
        st.update(parallel=n, cap=cap, paid=a.get("paid"), plan=a.get("plan"))
        st["account_models"] = account_models(stale_ok=not fresh)
    except FishError as e:
        st["account_error"] = str(e)
    return st


# ------------------------------------------------------------------ speaking
class _Gate:
    """at most n requests in flight; a 429 lowers n by one (never under 1); peak = the most that really ran at once"""
    def __init__(self, n):
        self.n, self.busy, self.peak, self.cv = n, 0, 0, threading.Condition()

    def __enter__(self):
        with self.cv:
            while self.busy >= self.n:
                self.cv.wait()
            self.busy += 1
            self.peak = max(self.peak, self.busy)

    def __exit__(self, *a):
        with self.cv:
            self.busy -= 1
            self.cv.notify_all()

    def shrink(self):
        with self.cv:
            self.n = max(1, self.n - 1)
            return self.n


def _len_bad(secs, text, lang):
    """a part whose length cannot be right: babble / repeats (too long) or missing words (too short)"""
    if lang in ("ja", "zh", "ko"):
        return "short" if secs < 0.3 else None
    n = len(text)
    return "long" if secs > 3.0 + n / 8.0 else "short" if secs < 0.3 + n / 40.0 else None


def _tts(sess, c, mid, model, lang, tmpd, gate, stop):
    """one part -> (wav path, 44.1 kHz mono; tries used - 1). Retries 429 / 5xx / network / unreadable audio, TRIES at most"""
    body = {"text": c["text"], "reference_id": mid, "format": "wav", "sample_rate": SR_F, "latency": "normal",
            "normalize": True, "chunk_length": 300, "condition_on_previous_chunks": True, "temperature": 0.7, "top_p": 0.7,
            "prosody": {"speed": 1.0, "volume": 0, "normalize_loudness": True}, "language": lang}
    raw, out = os.path.join(tmpd, f"raw_{c['i']:03d}.wav"), os.path.join(tmpd, f"part_{c['i']:03d}.wav")
    for k in range(TRIES):
        if stop.is_set():
            raise FishError("stopped (another part failed)")
        try:
            with gate:
                r = _http("POST", "/v1/tts", json_body=body, headers={"model": model, "Content-Type": "application/json"},
                          timeout=(15, 240), sess=sess, ctx="tts")
            if "json" in (r.headers.get("content-type") or "").lower() or len(r.content) < 1000:
                raise FishError("Fish Audio sent no audio for this part", retry=True)
            with open(raw, "wb") as f:
                f.write(r.content)
            try:                                     # the same format for every part (a streamed wav header can be open-ended)
                V._ff(["-i", raw, "-ac", "1", "-ar", str(SR_F), "-c:a", "pcm_s16le", out], "reading Fish's audio")
            except V.VoiceError:
                raise FishError("Fish Audio sent audio that cannot be read", retry=True) from None
            return out, k
        except FishError as e:
            if not e.retry or k == TRIES - 1:
                raise
            if e.status == 429:
                gate.shrink()
            stop.wait(min(30.0, BACKOFF * 2 ** k) * (0.75 + random.random() / 2))
    raise FishError(RATE)


def _gen_all(chunks, mid, model, lang, tmpd, limit, progress, notes, qc):
    """every part in parallel (at most `limit` at once) -> ({i: wav}, retries, peak, billed bytes = the UTF-8 bytes of
    every request Fish answered with audio, second takes included). The first part that fails for good stops the others;
    its error names the part. A second take that Fish refuses keeps the first take (a note says so)."""
    R = V._rq()
    sess = R.Session()
    ad = R.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=max(4, limit * 2))
    sess.mount("https://", ad); sess.mount("http://", ad)
    gate, stop, lk = _Gate(limit), threading.Event(), threading.Lock()
    n, files, tally = len(chunks), {}, {"retries": 0, "done": 0, "redo": 0, "bytes": 0}

    def one(c):
        nb = len(c["text"].encode("utf-8"))
        f, used = _tts(sess, c, mid, model, lang, tmpd, gate, stop)
        with lk:
            tally["bytes"] += nb
        if qc:
            secs = V._dur(f)
            why = _len_bad(secs, c["text"], lang)
            if why and not stop.is_set():            # babble / missing words: made again once, the better one kept
                what = "too long" if why == "long" else "too short"
                try:
                    f2, u2 = _tts(sess, dict(c, i=c["i"] + 10000), mid, model, lang, tmpd, gate, stop)
                except FishError as e:               # the first take is usable: never lose the whole voice-over for it
                    with lk:
                        notes.append(f"part {c['i'] + 1}: {what} ({secs:.1f} s) - a second take could not be made "
                                     f"({_short(e)}), the first take is kept")
                else:
                    used += u2 + 1
                    s2 = V._dur(f2)
                    ok2 = _len_bad(s2, c["text"], lang)
                    with lk:
                        tally["redo"] += 1
                        tally["bytes"] += nb
                        notes.append(f"part {c['i'] + 1}: {what} ({secs:.1f} s) - made again"
                                     + ("" if not ok2 else f", still {'too long' if ok2 == 'long' else 'too short'} ({s2:.1f} s)"))
                    if not ok2 or abs(s2 - len(c["text"]) / 15.0) < abs(secs - len(c["text"]) / 15.0):
                        f = f2
        with lk:
            tally["retries"] += used
            tally["done"] += 1
            V._say(progress, 5 + 70 * tally["done"] / n, f"Fish Audio: {tally['done']}/{n} parts ({gate.n} at once)")
        return f

    first = None
    ex = _cf.ThreadPoolExecutor(max_workers=limit, thread_name_prefix="fish")
    try:
        futs = {ex.submit(one, c): c for c in chunks}
        for fu in _cf.as_completed(futs):
            c = futs[fu]
            try:
                files[c["i"]] = fu.result()
            except Exception as e:
                if first is None:
                    first = (c, e)
                    stop.set()
                    for x in futs:
                        x.cancel()
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
        sess.close()
    if first:
        c, e = first
        why = str(e) if isinstance(e, V.VoiceError) else f"{type(e).__name__}: {_scrub(e)[:200]}"
        raise FishError(f"part {c['i'] + 1} of {n} could not be made ({why})" if n > 1 else why,
                        getattr(e, "status", None))
    if gate.n < limit:
        notes.append(f"Fish asked to slow down: {gate.n} parts at once at the end (started with {limit})")
    return files, tally["retries"], gate.peak, tally["bytes"]


def _stitch(chunks, files, lang, timing, tmpd, notes, progress):
    """the local engine's join, at 44.1 kHz: trim -> forced alignment of the script's words -> planned pauses -> the speed
    guard -> loudness match -> one wav + the aligned word times (or None)"""
    import numpy as np
    ys, tms = [], []
    n = len(chunks)
    for k, c in enumerate(chunks):
        y, sr = V._read(files[c["i"]])
        seg, _ = V._trim(y, sr)
        tf = os.path.join(tmpd, f"trim_{c['i']:03d}.wav")
        V._write(tf, seg, sr)
        words_c = V._aw_text(c["text"])
        tm = None
        if timing:
            V._say(progress, 76 + 14 * k / max(1, n), f"Word times (aligning the script's words, part {k + 1}/{n})")
            tm = V._force(tf, words_c, lang)
            dur = len(seg) / sr
            why = V._timing_bad(tm, dur) if tm else None
            if why:                                  # re-align sentence by sentence (windows from the sentence gaps)
                alt = V._realign(tf, words_c, c["groups"], lang, dur)
                if alt and V._tscore(alt, dur) < V._tscore(tm, dur):
                    tm = alt
                why = V._timing_bad(tm, dur)
            if why == "end":                         # sound after the last word: cut it only when the words heard end there too
                asr = V._asr(tf, lang, quick=True)
                if asr and asr[-1]["e"] <= tm[-1][1] + 0.3:
                    cut = int(min(len(seg), (tm[-1][1] + 0.15) * sr))
                    seg = seg[:cut].copy()
                    fo = min(len(seg), int(0.02 * sr))
                    seg[len(seg) - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
                    why = V._timing_bad(tm, len(seg) / sr)
            if why:
                notes.append(f"part {c['i'] + 1}: word times uncertain ({why})")
            if tm is None:                           # no aligner for this language: the transcript's times
                asr = V._asr(tf, lang)
                alt = [(w["s"], w["e"]) for w in V.align(" ".join(words_c), asr)] if asr else None
                tm = alt if alt and len(alt) == len(words_c) else None
            if tm:
                seg, tm = V._retime(seg, sr, tm, c["breaks"])
        ys.append(seg); tms.append(tm)
    if timing and n >= 3:                            # a part read > 20 % faster than its neighbours: slowed (pitch kept)
        rates = [V._speech_rate(V._aw_text(c["text"]), tm, c["breaks"]) if tm else None for c, tm in zip(chunks, tms)]
        for k, c in enumerate(chunks):
            nb = [r for j, r in enumerate(rates) if r and j != k and abs(j - k) <= 2] or [r for j, r in enumerate(rates) if r and j != k]
            ref = V._median(nb)
            if rates[k] and ref and rates[k] > 1.2 * ref:
                f = max(0.8, min(1.0, 1.08 * ref / rates[k]))
                if f < 0.97:
                    ys[k] = V._atempo(ys[k], SR_F, f, tmpd, c["i"])
                    tms[k] = [(round(s / f, 3), round(e / f, 3)) for s, e in tms[k]]
                    notes.append(f"part {c['i'] + 1}: read {rates[k] / ref:.0%} of its neighbours' speed - slowed x{f:.2f}")
    rms = [V._active_rms(y, SR_F) for y in ys]
    target = float(np.median(rms))
    parts, flat, at = [], [], 0.0
    for k, (c, y, tm) in enumerate(zip(chunks, ys, tms)):
        if k:
            P = chunks[k - 1]["pause"]
            ins = max(0.03, P - (len(ys[k - 1]) / SR_F - tms[k - 1][-1][1]) - tm[0][0]) if tms[k - 1] and tm else P
            z = int(round(ins * SR_F))
            parts.append(np.zeros(z, dtype=np.float32)); at += z / SR_F
        parts.append(y * min(2.0, max(0.5, target / max(rms[k], 1e-5))))          # +-6 dB loudness match
        if tm:
            flat += [(s + at, e + at) for s, e in tm]
        at += len(y) / SR_F
    if not timing or any(tm is None for tm in tms):
        flat = None
    stitched = os.path.join(tmpd, "stitched.wav")
    V._write(stitched, np.concatenate(parts).astype(np.float32), SR_F)
    return stitched, flat


def synth(text, voice, out_path, speed=1.0, language=None, progress=None, log=print, timing=True, qc=True, **_):
    """speak a script with a Fish voice ("fish:<model id>", or one of My voices with a Fish copy) -> out_path (.wav / .mp3)
    + the script's own words with times. Returns the dict studio.voices.synth returns ("audio", "duration", "words",
    "engine", "label", "notes", ...) + "parallel" (the most parts that really ran at once), "model", "cost_usd"."""
    t0 = time.time()
    if not enabled():
        raise FishError(NO_KEY)
    model = model_name()                              # before anything is sent (never a silent paid fallback)
    V._say(progress, 1, "Fish Audio: checking the voice")
    r = resolve(voice)
    mine, mid = r["mine"], r["model_id"]
    lang = _lang(language or r["language"])
    say_text = V.clean_text(text, lang)
    say_text = re.sub(r"[\[\]]", "", say_text)        # S2 reads [words] as emotion directions: never in a script
    if not re.search(r"\w", say_text):
        raise V.VoiceError("there is nothing to say (the script is empty)")
    spoken, toks = V.speakable(say_text, lang)
    speed = max(0.7, min(1.4, float(speed or 1.0)))
    limit, cap, want = parallel()
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    os.makedirs(os.path.join(V.LIB, ".fish_tmp"), exist_ok=True)
    tmpd = tempfile.mkdtemp(prefix="synth_", dir=os.path.join(V.LIB, ".fish_tmp"))
    notes = []
    if want > cap and _env("FISH_CONCURRENCY"):
        notes.append(f"Fish allows {cap} parts at once on this account (FISH_CONCURRENCY={want}; 15 from $100 prepaid)")
    try:
        acct = account()
    except FishError:
        acct = {}
    fn = free_note(acct.get("paid") if acct else None)
    if fn:
        notes.append(fn)
    busy = V._busy(mine["id"]) if mine else contextlib.nullcontext()
    try:
        with busy:
            chunks = V.make_chunks(spoken, max_chars=CHUNK)
            n = len(chunks)
            limit = max(1, min(limit, n))
            V._say(progress, 3, f"Fish Audio ({model}) is speaking {n} part{'s' if n > 1 else ''}, {limit} at once")
            files, retries, peak, nbytes = _gen_all(chunks, mid, model, lang, tmpd, limit, progress, notes, qc)
            stitched, flat = _stitch(chunks, files, lang, timing, tmpd, notes, progress)
            label = f"AI voice: {r['name']} (Fish Audio)"
            V._say(progress, 92, "Loudness, speed and the AI-voice tag")
            ext = os.path.splitext(out_path)[1].lower()
            enc = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".m4a": ["-c:a", "aac", "-b:a", "192k"]}.get(ext, ["-c:a", "pcm_s16le"])
            V._loudnorm(stitched, out_path, i_lufs=-16.0, tp=-2.0 if ext in (".mp3", ".m4a") else -1.5,
                        pre=f"atempo={speed:.3f}" if abs(speed - 1.0) > 0.005 else None,
                        extra=["-ar", "48000", "-ac", "1"] + enc, meta={"comment": label, "title": label})
            dur = V._dur(out_path)
            words = []
            if timing and flat is not None:
                if len(flat) == sum(t["n"] for t in toks):   # spoken words -> the script's own tokens ("120", "$5")
                    idx = 0
                    for t in toks:
                        if t["n"]:
                            s, e = flat[idx][0], flat[idx + t["n"] - 1][1]
                            idx += t["n"]
                        else:
                            s = e = flat[idx - 1][1] if idx else 0.0
                        words.append({"w": t["w"], "s": round(s / speed, 3), "e": round(max(e, s + 0.02) / speed, 3)})
                else:
                    flat = None
            if timing and not words:                 # the aligner could not place the script: the transcript's times
                notes.append("word times from the transcript (the aligner could not place every script word)")
                words = V.align(say_text, V._asr(out_path, lang))
            took = time.time() - t0
            if dur >= 20:
                _record_speed(took / dur, n, peak, model, dur)
            if mine:
                with V._LOCK:
                    m2 = V.get(mine["id"]); m2["uses"] = m2.get("uses", 0) + 1; m2["last_used"] = V._now()
                    V._w(os.path.join(V.LIB, m2["id"], "meta.json"), m2)
            cost = round(nbytes / 1e6 * PRICE.get(model, 15.0), 4)     # every request Fish answered with audio (2nd takes too)
            if cost:
                notes.append(f"Fish model {model}: {nbytes} bytes of text sent in the requests Fish answered (second takes "
                             f"included), about ${cost:.2f} on your Fish account")
            for nt in notes:
                log(f"[voices] note: {nt}")
            V._say(progress, 100, f"Done: {dur:.0f} s of voice ({n} parts, {peak} at once)")
            return {"audio": out_path, "duration": round(dur, 3), "words": words, "asr_words": [], "wer": None,
                    "engine": f"Fish Audio {model} ({peak} at once) - " + (f"my voice '{r['name']}'" if mine else f"'{r['name']}' (my Fish account)"),
                    "voice": r["name"], "voice_id": "fish:" + mid, "language": lang, "chunks": n, "retried_chunks": retries,
                    "seconds": round(took, 1), "load_s": 0.0, "waited_s": 0.0, "s_per_min": round(took / max(1e-6, dur / 60), 1),
                    "label": label, "notes": notes, "parallel": peak, "model": model, "cost_usd": cost}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


# ------------------------------------------------------------------ console
if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import argparse
    ap = argparse.ArgumentParser(prog="python -m studio.voice_fish", description="Fish Audio voices (online, parts made at once)")
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("status"); sp.add_parser("models")
    a = sp.add_parser("upload", help="ONLY after the member confirmed the opt-in sentence for that voice in chat")
    a.add_argument("id"); a.add_argument("--agree", action="store_true", help="the member confirmed the sentence `upload <id>` prints")
    a = sp.add_parser("confirm", help="a voice made on fish.audio: ONLY after the member confirmed whose voice it is in chat")
    a.add_argument("model_id"); g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--own", action="store_true"); g.add_argument("--permission-from", dest="speaker")
    a = sp.add_parser("forget"); a.add_argument("model_id")
    a = sp.add_parser("remove"); a.add_argument("id")
    o = ap.parse_args()
    try:
        if o.cmd == "status":
            s = status(fresh=True)
            if not s["enabled"]:
                print(f"[fish] {NO_KEY}")
            else:
                acc = s["account_error"] or ("paid (an API top-up or a paid plan)" if s["paid"] else
                                             "free: no API top-up and no paid plan (personal, non-commercial use under Fish's terms)"
                                             if s["paid"] is False else "no API top-up; the plan could not be read (a FREE "
                                             "Fish account is for personal, non-commercial use under Fish's terms)")
                print(f"[fish] key: found in .env (never shown)\n[fish] model: {s['model'] or s['model_error']}"
                      f"{' (Fish ends it on ' + s['free_until'] + '; this tool stops using it that day)' if s['model'] == FREE_MODEL else ''}\n"
                      f"[fish] account: {acc}"
                      f"\n[fish] parts at once: {s['parallel']} (the account allows {s['cap']})\n[fish] speed: "
                      + (f"about {s['per_1000_words_min']} min for 1,000 words (measured, last {s['measured']})" if s["per_1000_words_min"]
                         else "not measured yet (the first voice-over of 20 s+ measures it)")
                      + (f"\n[fish] {s['pending_deletes']} Fish cop{'ies' if s['pending_deletes'] > 1 else 'y'} still to be "
                         "deleted on Fish (tried every time the model list is read)" if s["pending_deletes"] else ""))
        elif o.cmd == "models":
            uid = account(fresh=True)["user_id"]
            for m in own_models(fresh=True):
                mv = voice_for(m["id"])
                ok, why = _usable(m, uid, mv or False)
                print(f"fish:{m['id']}  {m['title']!r:30s} {m['state']:9s} {m['visibility'] or '':8s}"
                      + (f"  = My voices '{mv['name']}'" if mv else "  (made on fish.audio)")
                      + ("  usable" if ok else "  NOT usable: " + ("no consent record yet (confirm <model id> --own | "
                         "--permission-from \"Name\", only after the member said it in chat)" if why.startswith("'") else why[:90])))
        elif o.cmd == "upload":
            v = V.get(o.id)
            want, why = optin_for(v)
            if not want:
                sys.exit(f"[fish] {why}")
            if not o.agree:
                sys.exit(f"[fish] ask the member to confirm this sentence in chat first, then pass --agree: \"{want}\"")
            v = upload_voice(o.id, want)
            print(f"[fish] '{v['name']}' -> fish:{fish_id(v)} (private) - consent: {v['consent']['fish']['at']}")
        elif o.cmd == "confirm":
            rec = confirm_account_model(o.model_id, "own" if o.own else "permission", o.speaker)
            print(f"[fish] fish:{rec['model_id']} ({rec['title']!r}) confirmed: \"{rec['text']}\" ({rec['at']})")
        elif o.cmd == "forget":
            print("[fish] " + ("confirmation removed (the voice stays on Fish, unusable here)" if forget_account_model(o.model_id)
                               else "nothing confirmed for that model"))
        elif o.cmd == "remove":
            r = remove_voice(o.id)
            print("[fish] " + ("no Fish copy" if not r["removed"] else "Fish copy deleted" + (" (on Fish the next time it answers)" if r["pending"] else "")))
        else:
            ap.print_help()
    except V.VoiceError as e:
        sys.exit(f"[fish] {_scrub(e)}")
