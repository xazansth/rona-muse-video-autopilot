# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Several Gemini keys - ONE pool behind every Gemini request (bug mwdh701b, 2026-11-12).

A member's long videos needed far more Gemini requests than one free key gives in a day; the tool read only GEMINI_API_KEY, so
when its quota ran out the planning and the footage checks fell back to Claude (slow, and on the member's Claude plan).

KEYS   GEMINI_API_KEY (Key 1), GEMINI_API_KEY_2 ... GEMINI_API_KEY_9 (Key 2 ... Key 9): the LAST line of the tool's .env for that
       name, else the environment variable (.env wins: the page edits .env, and a long-running process may hold an older copy that
       python-dotenv put in os.environ; setup's placeholder line "your_..." does NOT win - it reads as no line, so a key set in
       the system environment is used as on main). Empty, a placeholder ("your_..."), shorter than 20 characters or with a space inside = no
       key. The same key in two slots counts once. A slot number never moves. .env is read again when it changes: a key added on
       the page is used by the next request of a running plan.
PICK   each model is asked on the FIRST key (slot order) that does not rest on it - Key 1 until it rests, then Key 2: with billing
       on Key 2, the member pays only for what the free Key 1 could not do. When Google answers with something that is the KEY's
       (classify()), the key rests and the SAME request goes to the next key at once:
         429 per day / "limit: 0"   that model on that key until the next midnight Pacific (Google's reset of the daily quota)
         429 per minute             that model on that key for Google's retry delay (5-300 s, 60 s when it gives none)
         400 API key not valid / expired, 401, 403    EVERY model on that key for 24 h (+ one line: check it or remove it)
         403 naming a model         that model on that key for 24 h
         404 (model not offered)    no rest: that key skips that model in this process (an older key may still have it)
         anything else (the PC's location, 5xx / "overloaded", timeouts, the network): re-raised untouched (the caller's rules)
       Every key resting on a model = Resting (the caller asks the next model; every model resting = its fallback - the Claude
       planner agents - with ONE line that says until when). Google: "Rate limits are applied per project, not per API key" -
       keys from ONE Google Cloud project share ONE limit and the pool cannot tell them apart. Google's API terms ask not to work
       around its limits: the clean way to more planning is billing on one key (added as Key 2), never extra Google accounts.
RESTS  ~/.rona_gemini/state.json (RONA_GEMKEYS_DIR moves the folder - selftests only, like RONA_GEMKEYS_ENV for the .env read):
       per key FINGERPRINT (HMAC-SHA256 of the key with this PC's salt, ~/.rona_gemini/salt) + model, shared by every process and
       checkout on this PC (the quota is the project's); written under state.lock (an atomic replace), read without a lock. No key
       value is ever written, printed or answered: a key is only ever shown as AQ.A...last4 / AIza...last4 (mask()), the
       fingerprint never.

  python -m studio.gemkeys status             the keys (masked) and their rests - no network
  python -m studio.gemkeys check [<n>]        ONE tiny Gemini call per key (resting ones too: an answer lifts the rest): works /
                                              resting until ... / Google's plain answer - never the key
  python -m studio.gemkeys add                one more key: a hidden paste in the member's OWN terminal (Claude never types, sees or
                                              asks for a key in the chat) - or the Gemini keys box under Download proxies
  python -m studio.gemkeys remove <n>         Key n out of .env
  python -m studio.gemkeys rests clear [<n>]  forget the rests of every key (or Key n)

In code: client(log=, tag=) -> a drop-in genai.Client (its .models.generate_content); usable(model), none_left(models) -> the
Resting to raise, why_none(models) -> its line, last_key_n() (the key that answered this thread's last request), status(),
line() (preflight), scrub(text) (every saved key value -> [key hidden]), first_value() (config.py), add / remove / check /
clear_rests, next_reset(now) (the next midnight Pacific), saved() (any key at all), plan_nudge(secs, job) (2026-11-28, the token
audit's S6: a long video's ONE "GEMINI KEY: none saved" line - app.status start, else plan_gemini's no-key exit; nudge_mark(path) =
job.json's once-per-video mark under the job file's lock, nudge_declined(proj) = the member's own no / later / pass-over of the
same offer: studio.suggest declined)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, datetime, hashlib, hmac, json, os, re, secrets, sys, threading, time
from urllib.parse import quote
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.environ.get("RONA_GEMKEYS_ENV") or os.path.join(ROOT, ".env")    # absolute: never the working folder's
NAMES = ("GEMINI_API_KEY",) + tuple(f"GEMINI_API_KEY_{i}" for i in range(2, 10))   # Key 1 ... Key 9
MAX_KEYS = len(NAMES)
# the one model list (studio.plan_gemini / studio.qc_gemini use it): only 3.x - Google answers 404 "no longer available to new
# users" for gemini-2.5-* on keys made since Nov 2026 (e98d3ed)
MODELS = ["gemini-3.5-flash", "gemini-3.7-flash", "gemini-3.1-flash-lite", "gemini-3.6-flash"]
KEY_URL = "https://aistudio.google.com/apikey"
TIMEOUT_MS = 180_000         # every request: a call that never answers fails after 3 min (test 7 hung 12 min on one)
CHECK_TIMEOUT_MS = 30_000    # `check`: one tiny call
SOON_S = 90                  # a caller waits for a minute rest that ends within this, at most
AUTH_S = 24 * 3600           # a refused key rests this long (on every model)
WAIT_MIN, WAIT_MAX, WAIT_DEFAULT = 5, 300, 60     # a per-minute rest: Google's retry delay, clamped; none given = 60 s
OK_EVERY = 600               # "last answered" is written at most this often per key and process
LOCK_WAIT, LOCK_STALE, LOCK_POLL = 3.0, 10.0, 0.02
SHARED_S = 600               # two keys used up within 10 min of each other: maybe one Google Cloud project (said once)
FORMAT = re.compile(r"^[A-Za-z0-9._-]{30,256}$")  # a key the page / `add` accept - 2026-11-15 (bug mwh39uy2): AI Studio's new
                                                  # keys start with "AQ." and hold dots (the old rule refused every one); the older
                                                  # ones start with AIza
PROJECT_LINE = ("Keys from ONE Google Cloud project share one limit - Google counts per project, not per key, so a second key from "
                "the same project adds nothing.")
TERMS_LINE = ("Google's API terms ask not to work around its limits: for more planning than the free key gives, turn on billing "
              "for one key and add it as another key - it is only used while the free key rests.")
NO_KEY_LINE = ("no Gemini key saved - the member adds one (about a minute at " + KEY_URL + "; the pc-setup skill, step 5 - or the "
               "Gemini keys box under Download proxies on the studio page)")
_KIND_WORDS = {"day": "today's free limit is used up - Google resets it at midnight Pacific",
               "minute": "busy for a moment - Google asked to wait",
               "auth": "refused by Google",
               "model403": "no access to that model",
               "missing": "that model is not offered to its Google project"}


def _dir():
    return os.environ.get("RONA_GEMKEYS_DIR") or os.path.join(os.path.expanduser("~"), ".rona_gemini")


def _say(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ the keys (.env first, then the environment)
_ENV = {"sig": None, "vals": {}}
_ELK = threading.Lock()
_LINE = re.compile(rb"(\s*(?:export\s+)?)(GEMINI_API_KEY(?:_[2-9])?)\s*=")
BOM = b"\xef\xbb\xbf"


def _value(line):
    """the value after '=' - quotes, `export` and a ` # comment` read like studio.netproxy._value"""
    v = line.split(b"=", 1)[1].strip().decode("utf-8", "replace")
    if v[:1] in ("'", '"'):
        return v[1:].split(v[0], 1)[0].strip()
    return re.split(r"\s+#", v, 1)[0].strip()


def _env_vals():
    """{name: value} - the LAST .env line of each name (a line = that value, also ''), read again when its (size, mtime) changed"""
    p = ENV_FILE
    try:
        st = os.stat(p)
        sig = (p, st.st_size, st.st_mtime_ns)
    except OSError:
        sig = (p, None, None)
    with _ELK:
        if _ENV["sig"] == sig:
            return dict(_ENV["vals"])
    vals = {}
    try:
        with open(p, "rb") as fh:
            data = fh.read()
    except OSError:
        data = b""
    if data.startswith(BOM):
        data = data[len(BOM):]
    for line in data.splitlines():
        m = _LINE.match(line)
        if m:
            with contextlib.suppress(Exception):
                vals[m.group(2).decode()] = _value(line)
    with _ELK:
        _ENV.update(sig=sig, vals=vals)
    return dict(vals)


def _real(v):
    """a value that can be a key: not empty, not the example's placeholder, 20+ characters, no space inside (preflight's rule)"""
    v = str(v or "")
    return len(v) >= 20 and "your_" not in v.lower() and not re.search(r"\s", v)


def _raw():
    """[(n, name, value, from the environment?)] for every slot that holds something ('' = nothing)"""
    vals, out = _env_vals(), []
    for i, name in enumerate(NAMES, 1):
        v = vals.get(name)
        # setup.ps1 / setup.sh copy .env.example, whose placeholder line (GEMINI_API_KEY=your_gemini_api_key_here) would otherwise
        # hide a key the member set in the system environment (Google's quickstart / Gemini CLI tell people to) - main's
        # load_dotenv never overrode os.environ, so preflight, plan_gemini and qc_gemini all used it; a single key must behave
        # exactly as before. An EMPTY line (remove() writes it) still wins over os.environ: an old copy that python-dotenv put in
        # a long-running process's environment must not bring a removed key back.
        if v is not None and "your_" not in v.lower():
            out.append((i, name, v, False))
        else:
            out.append((i, name, os.environ.get(name, "").strip(), True))
    return out


def _keys():
    """([{"n", "name", "value", "fp", "env"}] in slot order, {slot: the slot it repeats}) - the usable keys, each value once"""
    out, seen, dups = [], {}, {}
    for i, name, v, env in _raw():
        if not _real(v):
            continue
        f = fp(v)
        if f in seen:
            dups[i] = seen[f]
            continue
        seen[f] = i
        out.append({"n": i, "name": name, "value": v, "fp": f, "env": env})
    return out, dups


def keys():
    """the saved keys as they may be shown: [{"n", "name", "mask", "env"}] in slot order - never a value, never a fingerprint"""
    return [{"n": k["n"], "name": k["name"], "mask": mask(k["value"]), "env": k["env"]} for k in _keys()[0]]


def saved():
    """any Gemini key saved (.env, else the environment - the same rule as keys()) - no salt read, nothing written, never a value"""
    return any(_real(v) for _i, _n, v, _e in _raw())


# ------------------------------------------------------------------ the one nudge of a video (2026-11-28, the token audit's S6)
# Without a key a video is planned by Claude's planner agents - about 30-45 min for a 10-minute video and much more of the member's
# Claude plan - against about 4 min with Gemini (the make-video skill's plan step; app/jobs.py s_plan). Before this item, main asked
# at the first contact (CLAUDE.md's setup check), in BEFORE YOU PLAN when the footage takes an hour or more here, and in a finished
# video's NEXT STEP (2026-11-30). Now ONE plain line per video, said once: at `app.status start` (the request's start check), else
# at the plan step (python -m studio.plan_gemini's no-key line) - job.json "gemini_nudge" keeps it to once.
# The same offer is an answer of the NEXT STEP / BEFORE YOU PLAN questions (2026-11-30, studio/suggest.py - the map's "gemini_key"):
# a video whose BEFORE YOU PLAN question offered the key has had its one line (app/status.py long_lines sets the mark), a video this
# line told is never offered the key by its done's NEXT STEP either (the map's "told": the same mark), and the member's
# no / "later" / pass-over of that answer is their answer to this line too (nudge_declined: studio.suggest declined, the question's
# own rule) - the tool never says again what they answered.
NUDGE_MIN_S = 180            # a video this long or longer (its voice-over, else its script at 150 words a minute); never a sample
NUDGE_KEY = "gemini_nudge"   # job.json: when this video's one Gemini line was said (time.time()) - the nudge, or the question
NUDGE_ANSWER = "gemini_key"  # the same offer's answer in the suggestion map (library/suggest.json) and its ledger


def nudge_declined(proj):
    """the member's own answer to the free-key offer, read from the suggestion ledger (studio/suggest.py declined(), the answer
    "gemini_key" - the question's own rule, so the two never drift): True = say nothing - a no that still stands (one no: quiet for
    NO_EVENTS finishes and NO_DAYS days; a second no: for good, until a yes), a "later" inside its days, the offer passed over (the
    BEFORE YOU PLAN question's "No, make it as it is" = a skip: its turn comes back after 2 x skips finishes, never after
    SKIP_EVER), or suggestions turned off. Their last word a yes = the line (they wanted the key, none is saved yet). proj: the
    caller's projects folder - a ledger that is not this folder's (a self-test's own projects/) is never read. Cannot tell =
    False: the line is said"""
    try:
        from studio import suggest as SG
        if not proj or os.path.normcase(os.path.abspath(SG.PROJ)) != os.path.normcase(os.path.abspath(proj)):
            return False
        return bool(SG.declined(NUDGE_ANSWER))
    except Exception:                                # noqa: BLE001 - cannot tell: the line is said
        return False


def nudge_mark(path):
    """a video's job.json "gemini_nudge" = now, as ONE locked read-modify-write (studio.jsonio: the lock the progress bar and the
    page take for job.json - a write beside theirs lost one of the two). True = this call set it (its line is said now); False =
    it was set already (another step said it), there is no such request, or it could not be written - nothing is said then, never
    a second time. Never raises"""
    try:
        if not os.path.isfile(path):                 # (no request here: never take its lock - the lock makes its folder)
            return False
        from studio import jsonio as JIO
        with JIO.locked(path):
            j = JIO.read_json(path, strict=True)
            if not isinstance(j, dict) or j.get(NUDGE_KEY):
                return False
            j[NUDGE_KEY] = round(time.time(), 1)
            JIO.write_json(path, j, indent=1, ensure_ascii=True)
        return True
    except Exception:                                # noqa: BLE001
        return False


def plan_nudge(secs, j=None, slug=None, proj=None):
    """the ONE nudge of a video: the line for the chat, '' when a key is saved, the video is shorter than NUDGE_MIN_S or its length
    is not known, it is a 60-second sample, this video had its Gemini line already (job.json "gemini_nudge": this nudge, or its
    BEFORE YOU PLAN question when that offered the key), or the member declined the offer (a no, "later", passed over:
    nudge_declined - proj: the caller's projects folder; none given = the ledger is not read). slug: the plan step's words (a key
    saved now = plan_gemini again) - else the start check's (the plan uses a key saved by then)"""
    j = j if isinstance(j, dict) else {}
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if j.get(NUDGE_KEY) or o.get("sample"):
        return ""
    if isinstance(secs, bool) or not isinstance(secs, (int, float)) or secs < NUDGE_MIN_S or saved() or nudge_declined(proj):
        return ""
    then = (f"a key saved now = python -m studio.plan_gemini {slug} again (about 4 min), else the planner agents above" if slug
            else "the plan uses it if it is saved by then - go on with the video meanwhile, never wait for it")
    return (f"GEMINI KEY: none saved - this {int(secs / 60 + 0.5)}-minute video would be planned by Claude's planner agents (about "
            f"30-45 min for a 10-minute video, and much more of the member's Claude plan) instead of Gemini (about 4 min). Say it "
            f"ONCE, in one plain line: their free key takes about a minute (the pc-setup skill, step 5 - they paste it in the Gemini "
            f"keys box: python -m app.open --pane --at gemini-keys; never in the chat); {then}. They want none: python -m "
            f"studio.suggest said {NUDGE_ANSWER} no - a no is remembered. A batch queue: once, at its start")


def mask(v):
    """AQ.A...x7Qk / AIza...x7Qk - the first 4 and the last 4 characters: the only form a key is ever shown in"""
    v = str(v or "")
    return f"{v[:4]}...{v[-4:]}" if len(v) >= 12 else "..."


def scrub(text):
    """text with every saved Gemini key value (also URL-quoted) replaced by [key hidden] - by VALUE, so a key of another format
    or a bare value in a traceback is hidden too. Never raises."""
    t = str(text if text is not None else "")
    try:
        # setup's placeholder (.env.example's "your_gemini_api_key_here", also when python-dotenv put it in os.environ) is no
        # secret - the same "your_" rule as _real(): hiding it made the add-ons scan block a guide that quotes it ("contains your
        # own Gemini key") and hid it in job.log / bug reports. NOT the full _real() rule: a short or spaced value is still a real
        # key the member pasted wrong, and it stays hidden.
        vals = sorted({v for _, _, v, _ in _raw() if v and len(v) >= 8 and "your_" not in v.lower()}, key=len, reverse=True)
        for v in vals:
            for s in dict.fromkeys((v, quote(v, safe=""))):
                if s in t:
                    t = t.replace(s, "[key hidden]")
    except Exception:                                                   # noqa: BLE001 - a scrubber never breaks a log line
        pass
    return t


# ------------------------------------------------------------------ fingerprints (this PC's salt)
_SALT = {}


def _salt():
    """this PC's random salt (~/.rona_gemini/salt: 32 random bytes as hex, made once with O_EXCL, owner-only) - shared by every
    process and checkout, so one key's fingerprint is the same everywhere on this PC"""
    d = _dir()
    if d in _SALT:
        return _SALT[d]
    p, s = os.path.join(d, "salt"), None
    for _ in range(50):
        with contextlib.suppress(OSError, UnicodeDecodeError):
            with open(p, encoding="ascii") as fh:
                v = fh.read().strip()
            if re.fullmatch(r"[0-9a-f]{64}", v):
                s = v
                break
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            fd = excl_open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # a PermissionError with no file: OSError below
        except FileExistsError:                                         # (Windows: also a salt file being deleted right now)
            time.sleep(0.02)                                            # another process is writing it this instant
            continue
        except OSError:
            break
        s = secrets.token_hex(32)
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(s)
        break
    if s is None and os.path.exists(p):                                 # unreadable for 1 s: a broken file - a new one
        s = secrets.token_hex(32)
        with contextlib.suppress(OSError):
            tmp = f"{p}.{os.getpid()}.tmp"
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="ascii") as f:
                f.write(s)
            os.replace(tmp, p)
    _SALT[d] = s or secrets.token_hex(32)                               # no writable folder: this process's own salt
    return _SALT[d]


def _salt_keep(d):
    """the salt file is back if someone deleted the folder while this process ran (its rests keep matching every process)"""
    p = os.path.join(d, "salt")
    if d in _SALT and not os.path.exists(p):
        with contextlib.suppress(OSError):
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as f:
                f.write(_SALT[d])


def fp(value):
    """a key's fingerprint (16 hex): the state file's name for it - never printed, never in an answer"""
    return hmac.new(_salt().encode(), str(value).encode("utf-8"), hashlib.sha256).hexdigest()[:16]


# ------------------------------------------------------------------ the next midnight Pacific (Google's daily reset)
def _nth_sunday(y, m, k):
    d = datetime.date(y, m, 1)
    first = d + datetime.timedelta(days=(6 - d.weekday()) % 7)        # the month's first Sunday (weekday 6)
    return first + datetime.timedelta(days=7 * (k - 1))


def _pacific_dst(local):
    """US Pacific daylight time at this LOCAL (naive) time: 2nd Sunday of March 02:00 to 1st Sunday of November 02:00"""
    y = local.year
    start = datetime.datetime.combine(_nth_sunday(y, 3, 2), datetime.time(2))
    end = datetime.datetime.combine(_nth_sunday(y, 11, 1), datetime.time(2))
    return start <= local < end


def _reset_by_hand(now):
    """next_reset without tzdata: the US rule by hand (PST = UTC-8, PDT = UTC-7; daylight time from the 2nd Sunday of March 02:00
    PST = 10:00 UTC to the 1st Sunday of November 02:00 PDT = 09:00 UTC)"""
    utc = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).replace(tzinfo=None)
    start = datetime.datetime.combine(_nth_sunday(utc.year, 3, 2), datetime.time(10))
    end = datetime.datetime.combine(_nth_sunday(utc.year, 11, 1), datetime.time(9))
    loc = utc + datetime.timedelta(hours=-7 if start <= utc < end else -8)
    mid = datetime.datetime.combine(loc.date() + datetime.timedelta(days=1), datetime.time(0))
    off = -7 if _pacific_dst(mid) else -8                               # (midnight is never inside a switch hour)
    return (mid - datetime.timedelta(hours=off)).replace(tzinfo=datetime.timezone.utc).timestamp()


def next_reset(now=None):
    """the next 00:00 America/Los_Angeles after now (epoch s): "Requests per day (RPD) quotas reset at midnight Pacific time" """
    now = time.time() if now is None else float(now)
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/Los_Angeles")
        d = datetime.datetime.fromtimestamp(now, tz)
        nxt = d.date() + datetime.timedelta(days=1)
        return datetime.datetime(nxt.year, nxt.month, nxt.day, tzinfo=tz).timestamp()
    except Exception:                                                   # noqa: BLE001 - no tzdata on this PC
        return _reset_by_hand(now)


# ------------------------------------------------------------------ the rests (state.json, shared by every process on this PC)
_ST = {"sig": None, "data": None}
_STL, _WLK = threading.Lock(), threading.Lock()
_LOCAL = []                  # rests this process could not write (no writable folder / the lock held): honoured here anyway
_MISSING = set()             # (fp, model) Google answered 404 for in this process: skipped here, never a rest
_OK_SAID = {}                # fp -> when this process last wrote its "last answered"
_SAID = set()                # lines said once per process
_TLS = threading.local()     # .n = the key slot that answered this thread's last request


def _state_path():
    return os.path.join(_dir(), "state.json")


def _empty():
    return {"v": 1, "rests": [], "ok": {}}


def _rest_ok(r):
    return (isinstance(r, dict) and isinstance(r.get("fp"), str) and isinstance(r.get("model"), str)
            and isinstance(r.get("until"), (int, float)))


def _parse(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("rests"), list):
        return _empty()
    ok = raw.get("ok") if isinstance(raw.get("ok"), dict) else {}
    return {"v": 1, "rests": [r for r in raw["rests"] if _rest_ok(r)],
            "ok": {k: v for k, v in ok.items() if isinstance(k, str) and isinstance(v, (int, float))}}


def _read_disk():
    """(the state, True) - (an empty state, True) for no file / a file that does not parse (bookkeeping never stops a plan);
    (None, False) when Windows holds it this instant (a writer's swap): the caller keeps what it had"""
    for i in range(5):
        try:
            with open(_state_path(), encoding="utf-8") as fh:
                return _parse(json.load(fh)), True
        except FileNotFoundError:
            return _empty(), True
        except ValueError:
            return _empty(), True
        except OSError:                                                 # (PermissionError: another process swaps it in)
            if i == 4:
                return None, False
            time.sleep(0.02)


def _load():
    """the state file, re-read only when its (size, mtime) changed; the threads of one process share this copy. A read that
    Windows refused this instant keeps the copy this process had (never "no rests" cached for good)"""
    p = _state_path()
    try:
        st = os.stat(p)
        sig = (p, st.st_size, st.st_mtime_ns)
    except OSError:
        sig = (p, None, None)
    with _STL:
        if _ST["sig"] == sig and _ST["data"] is not None:
            return _ST["data"]
    d, good = _read_disk()
    if not good:
        with _STL:
            return _ST["data"] if _ST["data"] is not None else _empty()
    with _STL:
        _ST.update(sig=sig, data=d)
    return d


def _merge(rests, r):
    """r into rests: the same (fp, model) keeps the LATER until"""
    for i, x in enumerate(rests):
        if x["fp"] == r["fp"] and x["model"] == r["model"]:
            if r["until"] > x["until"]:
                rests[i] = r
            return
    rests.append(r)


def _take_lock(path):
    end = time.time() + LOCK_WAIT
    while True:
        try:
            fd = excl_open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # (Windows delete pending -> FileExistsError: wait)
            with contextlib.suppress(OSError):
                os.write(fd, f"{os.getpid()} {time.time():.3f}".encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) > LOCK_STALE:   # its writer died mid-write: the write is an atomic
                    os.remove(path)                                     # replace, so breaking it never leaves half a file
                    continue
            except OSError:
                pass
        except OSError:
            return False
        if time.time() >= end:
            return False
        time.sleep(LOCK_POLL)


def _update(fn):
    """read -> fn(state) -> expired rests dropped -> written (a temp file + os.replace) under state.lock. The rests this process
    could not write before go in too. -> True when written (False: kept in this process only - the next write tries again)"""
    with _WLK:
        d = _dir()
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
        except OSError:
            return False
        lk, tmp = os.path.join(d, "state.lock"), None
        if not _take_lock(lk):
            return False
        try:
            data, good = _read_disk()
            if not good:                                                # held by a reader for 100 ms: written next time
                return False
            _salt_keep(d)
            for r in list(_LOCAL):
                _merge(data["rests"], r)
            fn(data)
            now = time.time()
            data["rests"] = [r for r in data["rests"] if r["until"] > now]
            p = _state_path()
            tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            for i in range(50):                                         # Windows: a reader holding it open blocks the swap
                try:
                    os.replace(tmp, p)
                    break
                except PermissionError:
                    if i == 49:
                        raise
                    time.sleep(0.02)
            _LOCAL.clear()
            with _STL:
                _ST.update(sig=None, data=None)
            return True
        except OSError:
            if tmp:
                with contextlib.suppress(OSError):
                    os.remove(tmp)
            return False
        finally:
            with contextlib.suppress(OSError):
                os.remove(lk)


def _rests(now=None):
    """the active rests: the state file's + the ones this process could not write"""
    now = time.time() if now is None else now
    out = [r for r in _load()["rests"] if r["until"] > now]
    for r in _LOCAL:
        if r["until"] > now:
            _merge(out, r)
    return out


def _rest(k, model, until, kind, why):
    r = {"fp": k["fp"], "model": model, "until": round(float(until), 1), "kind": kind, "why": _short(why), "at": round(time.time())}
    if not _update(lambda d: _merge(d["rests"], r)):
        _merge(_LOCAL, r)
    return r


def _ok_note(f, force=False):
    now = time.time()
    if not force and now - _OK_SAID.get(f, 0) < OK_EVERY:
        return
    _OK_SAID[f] = now
    _update(lambda d: d["ok"].__setitem__(f, round(now)))


def _resting(f, model, now, rests):
    """the rest that keeps key f off this model now (the one that ends last), or None"""
    best = None
    for r in rests:
        if r["fp"] == f and r["model"] in (model, "*") and r["until"] > now and (best is None or r["until"] > best["until"]):
            best = r
    return best


def _pick(model, skip=()):
    """the first key in slot order that may ask this model now (no rest on it, not 404 here, not tried for this request)"""
    now = time.time()
    rs = _rests(now)
    for k in _keys()[0]:
        if k["fp"] in skip or (k["fp"], model) in _MISSING or _resting(k["fp"], model, now, rs):
            continue
        return k
    return None


def usable(model):
    """a key may ask this model now"""
    return _pick(model) is not None


def last_key_n():
    """the key slot (Key n) that answered this thread's last request (None = none yet)"""
    return getattr(_TLS, "n", None)


# ------------------------------------------------------------------ what Google said
def _short(why, n=120):
    t = " ".join(str(why or "").split())
    t = scrub(t)
    return t[:n]


def _walk(x):
    """every dict inside an error's JSON"""
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _walk(v)


def _secs(s):
    m = re.match(r"\s*([\d.]+)\s*s?\s*$", str(s or ""))
    try:
        return float(m.group(1)) if m else None
    except ValueError:
        return None


def classify(e, model=None):
    """a failed request -> what it says about the KEY: {"kind": day | minute | auth | model403 | missing, "secs" (minute: how long),
    "why" (Google's short message, scrubbed)} - None = not the key's (the PC's location, any other 400, 5xx / overloaded,
    timeouts, the network): the caller's own rules, as before. Works on google.genai.errors.APIError (.code, .status, .details =
    the answer's JSON) and, for anything else, on its text (today's test: 'PerDay' in it)."""
    text = str(e)
    code = getattr(e, "code", None)
    if not isinstance(code, int):
        m = re.match(r"\s*(\d{3})\b", text) or re.search(r"['\"]code['\"]\s*:\s*(\d{3})", text)
        code = int(m.group(1)) if m else None
    status = str(getattr(e, "status", "") or "")
    if not status:
        m = re.search(r"\b(RESOURCE_EXHAUSTED|UNAUTHENTICATED|PERMISSION_DENIED|NOT_FOUND|INVALID_ARGUMENT|FAILED_PRECONDITION)\b", text)
        status = m.group(1) if m else ""
    msg = str(getattr(e, "message", "") or "") or text
    ds = list(_walk(getattr(e, "details", None)))
    qids = [str(d.get("quotaId") or "") for d in ds if "quotaId" in d]
    qvals = [str(d.get("quotaValue")) for d in ds if "quotaValue" in d]
    reasons = {str(d.get("reason") or "") for d in ds if d.get("reason")}
    delay = next((d.get("retryDelay") for d in ds if d.get("retryDelay")), None)
    why = msg.splitlines()[0] if msg.strip() else text
    if code == 429 or status == "RESOURCE_EXHAUSTED":
        day = (any("perday" in q.lower() for q in qids) or (not qids and "PerDay" in text) or "0" in qvals
               or re.search(r"limit:\s*0\b", text))
        if day:                                                         # (a RetryInfo beside a per-day answer: the day wins)
            return {"kind": "day", "secs": None, "why": why}
        s = _secs(delay)
        if s is None:
            m = re.search(r"retry in\s*([\d.]+)\s*s", text, re.I)
            s = float(m.group(1)) if m else WAIT_DEFAULT
        return {"kind": "minute", "secs": max(WAIT_MIN, min(WAIT_MAX, s)), "why": why}
    if code == 401 or status == "UNAUTHENTICATED":
        return {"kind": "auth", "secs": None, "why": why}
    if code == 400 and (reasons & {"API_KEY_INVALID", "API_KEY_EXPIRED"} or re.search(r"API key (?:not valid|expired|invalid)", text, re.I)):
        return {"kind": "auth", "secs": None, "why": why}
    if code == 403 or status == "PERMISSION_DENIED":
        if re.search(r"access to (?:the )?model", msg, re.I) or (model and model in msg):
            return {"kind": "model403", "secs": None, "why": why}
        return {"kind": "auth", "secs": None, "why": why}
    if code == 404 or status == "NOT_FOUND":
        return {"kind": "missing", "secs": None, "why": why}
    return None


# ------------------------------------------------------------------ the exceptions a caller sees
class Resting(RuntimeError):
    """no saved key may ask that model (those models) now: .until (epoch s, None = not by itself), .kind (day | minute | auth |
    model403 | missing | none), .line (the plain words: which keys, until when). .soon = only a minute rest, ending within 90 s"""

    def __init__(self, model, until, kind, line):
        super().__init__(line)
        self.model, self.until, self.kind, self.line = model, until, kind, line

    @property
    def soon(self):
        return self.kind == "minute" and self.until is not None and self.until - time.time() <= SOON_S


class NoKey(Resting):
    """no Gemini key saved at all"""

    def __init__(self, model=None):
        super().__init__(model, None, "none", NO_KEY_LINE)


class ModelMissing(RuntimeError):
    """Google offers this model to none of the saved keys' projects (404): the caller leaves it out for the run"""

    def __init__(self, model):
        super().__init__(f"{model} is not offered to the Google project of any saved Gemini key")
        self.model = model


# ------------------------------------------------------------------ the drop-in client
_CL, _CLK = {}, threading.Lock()


class _Offline:
    """RONA_GEMKEYS_OFFLINE=1 (selftests only - their subprocesses): a client that never reaches the network"""

    class models:
        @staticmethod
        def generate_content(*a, **k):
            raise ConnectionError("RONA_GEMKEYS_OFFLINE=1: no Gemini request in a selftest")


def _make_client(value, timeout_ms):
    """one google-genai client for one key (the selftests replace this with a fake per key)"""
    if os.environ.get("RONA_GEMKEYS_OFFLINE") == "1":
        return _Offline()
    from google import genai
    from google.genai import types
    return genai.Client(api_key=value, http_options=types.HttpOptions(timeout=timeout_ms))


def _client_for(k, timeout_ms):
    key = (k["fp"], timeout_ms, threading.get_ident())                  # one per thread, as each call had its own before
    with _CLK:
        c = _CL.get(key)
    if c is None:
        c = _make_client(k["value"], timeout_ms)
        with _CLK:
            if len(_CL) > 64:
                _CL.clear()
            c = _CL.setdefault(key, c)
    return c


class _Models:
    def __init__(self, pc):
        self._pc = pc

    def generate_content(self, model, contents, config=None, **kw):
        return _call(self._pc, model, contents, config, kw)


class PoolClient:
    """a drop-in for genai.Client: .models.generate_content(model=, contents=, config=) through the key pool. .log (print-like)
    gets the pool's own lines (a key resting, the next one taking over), each starting with .tag"""

    def __init__(self, log=None, tag="[gemini]", timeout_ms=TIMEOUT_MS):
        self.log, self.tag, self.timeout_ms = log, tag, timeout_ms
        self.models = _Models(self)

    def say(self, line):
        try:
            (self.log or _say)(f"{self.tag} {line}" if self.tag else line)
        except Exception:                                               # noqa: BLE001 - a log line never breaks a request
            pass


def client(log=None, tag="[gemini]", timeout_ms=TIMEOUT_MS):
    """the pool as a genai.Client (studio.plan_gemini._client, studio.qc_gemini)"""
    return PoolClient(log, tag, timeout_ms)


def _next_words(model, tried):
    nk = _pick(model, skip=tried)
    return f"Key {nk['n']} takes over" if nk else "no other key can ask it now"


def _hm(t, now=None):
    """a local clock time: 09:00, tomorrow 09:00, or 2026-11-14 09:00"""
    now = time.time() if now is None else now
    lt, ln = time.localtime(t), time.localtime(now)
    hm = time.strftime("%H:%M", lt)
    if lt.tm_yday == ln.tm_yday and lt.tm_year == ln.tm_year:
        return hm
    if time.strftime("%Y-%m-%d", time.localtime(now + 86400)) == time.strftime("%Y-%m-%d", lt):
        return "tomorrow " + hm
    return time.strftime("%Y-%m-%d ", lt) + hm


def _shared_info(pc, k, model):
    """a key used up on its FIRST request of the day, within 10 min of another key's per-day answer for that model: maybe one
    Google Cloud project (said once - never a rule)"""
    try:
        if ("shared", k["fp"]) in _SAID:
            return
        d, now = _load(), time.time()
        if d["ok"].get(k["fp"], 0) >= next_reset(now) - 86400:          # it answered since the last reset: not its first today
            return
        other = next((r for r in _rests(now) if r["fp"] != k["fp"] and r["model"] == model and r.get("kind") == "day"
                      and now - r.get("at", 0) <= SHARED_S), None)
        if not other:
            return
        on = next((x["n"] for x in _keys()[0] if x["fp"] == other["fp"]), None)
        if on is None:
            return
        _SAID.add(("shared", k["fp"]))
        pc.say(f"Key {k['n']} was used up the moment Key {on} was - they may come from one Google Cloud project (one shared limit)")
    except Exception:                                                   # noqa: BLE001 - an INFO never breaks a request
        pass


def _apply(pc, k, model, c, tried):
    """a key's failure: its rest (or the 404 skip) + one plain line"""
    now, kind = time.time(), c["kind"]
    if kind == "day":
        _shared_info(pc, k, model)
        _rest(k, model, next_reset(now), "day", c["why"])
        pc.say(f"{model}: today's free limit is used up on Key {k['n']} - {_next_words(model, tried)}")
    elif kind == "minute":
        _rest(k, model, now + c["secs"], "minute", c["why"])
        pc.say(f"{model}: Key {k['n']} is busy (Google asks to wait {c['secs']:.0f} s) - {_next_words(model, tried)}")
    elif kind == "auth":
        _rest(k, "*", now + AUTH_S, "auth", c["why"])
        if ("auth", k["fp"]) not in _SAID:
            _SAID.add(("auth", k["fp"]))
            pc.say(f"Gemini Key {k['n']} ({mask(k['value'])}) was refused by Google: {_short(c['why'], 90)} - it rests 24 h; check "
                   f"it at {KEY_URL} or remove it ({_next_words(model, tried)})")
    elif kind == "model403":
        _rest(k, model, now + AUTH_S, "model403", c["why"])
        pc.say(f"{model}: Key {k['n']} has no access to it ({_short(c['why'], 80)}) - it rests on that model 24 h; "
               f"{_next_words(model, tried)}")
    elif kind == "missing":
        _MISSING.add((k["fp"], model))
        if ("missing", k["fp"], model) not in _SAID:
            _SAID.add(("missing", k["fp"], model))
            pc.say(f"{model} is not offered to Key {k['n']}'s Google project - {_next_words(model, tried)}")


def _call(pc, model, contents, config, kw):
    tried = set()
    while True:
        k = _pick(model, skip=tried)
        if k is None:
            raise _none_left_one(model)
        tried.add(k["fp"])
        try:
            # 2026-11-15: the client is held here for the whole call - google-genai closes a client the moment nothing holds it, and
            # another thread may empty _CL meanwhile (its 65th client): the request would then fail with "the client has been closed"
            cl = _client_for(k, pc.timeout_ms)
            r = cl.models.generate_content(model=model, contents=contents, config=config, **kw)
        except Exception as e:
            c = classify(e, model)
            if c is None:
                raise                                                   # not the key's: the caller's own rules, untouched
            _apply(pc, k, model, c, tried)
            continue
        _TLS.n = k["n"]
        with contextlib.suppress(Exception):
            _ok_note(k["fp"])
        return r


# ------------------------------------------------------------------ when no key may ask
def _comeback(f, models, now, rs):
    """(when key f may ask one of these models again, the kind of rest that decides it) - (now, None) = it may now; (None, kind)
    = none of these models is offered to it here"""
    best = (None, "missing")
    for m in models:
        if (f, m) in _MISSING:
            continue
        r = _resting(f, m, now, rs)
        when, kind = (now, None) if r is None else (r["until"], r.get("kind") or "day")
        if best[0] is None or when < best[0]:
            best = (when, kind)
    return best


def _plan_words(groups):
    parts = []
    for kind, until, ns in groups:
        who = "Key " + ns[0] if len(ns) == 1 else "Keys " + ", ".join(ns[:-1]) + " and " + ns[-1]
        verb = "rests" if len(ns) == 1 else "rest"
        if kind == "auth":
            parts.append(f"{who} {'was' if len(ns) == 1 else 'were'} refused by Google - {verb} until {until}")
        elif kind == "missing":
            parts.append(f"{who}: these models are not offered to {'its' if len(ns) == 1 else 'their'} Google project")
        else:
            parts.append(f"{who} {verb} until {until} ({_KIND_WORDS.get(kind, kind)})")
    return "; ".join(parts)


def why_none(models=None):
    """the one plain line when no key may ask any of these models now: which keys rest until when, and why"""
    models = list(models or MODELS)
    ks = _keys()[0]
    if not ks:
        return NO_KEY_LINE
    now, rs = time.time(), _rests()
    groups = {}
    for k in ks:
        when, kind = _comeback(k["fp"], models, now, rs)
        if kind is None:
            continue
        hm = _hm(when, now) if when is not None else ""
        groups.setdefault((kind, hm), []).append(str(k["n"]))
    if not groups:
        return "a key may ask Gemini now"
    order = sorted(groups.items(), key=lambda x: (x[0][0] == "missing", x[0][1]))
    line = _plan_words([(kind, hm, ns) for (kind, hm), ns in order])
    if all(kind == "day" for kind, _ in groups):
        line = line.replace(_KIND_WORDS["day"], "today's free limit is used up on every model - Google resets it at midnight Pacific")
    return line


def none_left(models=None):
    """the exception that says no key may ask any of these models now (NoKey when no key is saved): .until = the earliest a key
    comes back, .kind = why, .soon = only a minute rest that ends within 90 s"""
    models = list(models or MODELS)
    ks = _keys()[0]
    if not ks:
        return NoKey(models[0] if models else None)
    now, rs = time.time(), _rests()
    best = (None, "missing")
    for k in ks:
        when, kind = _comeback(k["fp"], models, now, rs)
        if when is not None and (best[0] is None or when < best[0]):
            best = (when, kind)
    return Resting(models[0] if len(models) == 1 else None, best[0], best[1] or "none", why_none(models))


def _none_left_one(model):
    ks = _keys()[0]
    if not ks:
        return NoKey(model)
    if all((k["fp"], model) in _MISSING for k in ks):
        return ModelMissing(model)
    return none_left([model])


def soonest(models=None):
    """when a key may ask one of these models again (epoch s; now when one may now; None = never by itself)"""
    models = list(models or MODELS)
    now, rs = time.time(), _rests()
    out = None
    for k in _keys()[0]:
        when, _ = _comeback(k["fp"], models, now, rs)
        if when is not None and (out is None or when < out):
            out = when
    return out


# ------------------------------------------------------------------ status / preflight / config.py
def status(now=None):
    """the page / CLI: {"keys": [{"n", "name", "mask", "state" (ok | busy | partly | resting | refused | same), "kind", "until",
    "models" (the models it rests on), "why", "env", "same_as", "last_ok"}], "count", "usable", "all_until"} - never a value,
    never a fingerprint"""
    now = time.time() if now is None else now
    ks, dups = _keys()
    rs, d = _rests(now), _load()
    rows = []
    for k in ks:
        mine = [r for r in rs if r["fp"] == k["fp"]]
        auth = max((r for r in mine if r["model"] == "*"), key=lambda r: r["until"], default=None)
        per = {m: _resting(k["fp"], m, now, mine) for m in MODELS}
        on = [m for m in MODELS if per[m]]
        row = {"n": k["n"], "name": k["name"], "mask": mask(k["value"]), "env": k["env"], "same_as": None,
               "last_ok": d["ok"].get(k["fp"]), "models": on, "kind": None, "until": None, "why": ""}
        if auth:
            row.update(state="refused", kind="auth", until=auth["until"], why=auth.get("why") or "")
        elif on:
            hard = [m for m in on if per[m].get("kind") != "minute"]
            if not hard:
                row.update(state="busy", kind="minute", until=min(per[m]["until"] for m in on))
            else:
                first = min((per[m] for m in hard), key=lambda r: r["until"])
                row.update(state="resting" if len(hard) == len(MODELS) else "partly", kind=first.get("kind") or "day",
                           until=first["until"], why=first.get("why") or "")
                row["models"] = hard
        else:
            row["state"] = "ok"
        rows.append(row)
    for i, j in sorted(dups.items()):
        rows.append({"n": i, "name": NAMES[i - 1], "mask": "", "env": False, "same_as": j, "last_ok": None, "models": [],
                     "kind": None, "until": None, "why": "", "state": "same"})
    rows.sort(key=lambda r: r["n"])
    good = [r for r in rows if r["state"] in ("ok", "busy", "partly")]
    hard = [r for r in rows if r["state"] in ("resting", "refused")]
    return {"keys": rows, "count": len(ks), "usable": len(good),
            "all_until": (min(r["until"] for r in hard) if ks and not good and hard else None)}


def _row_words(r, now=None):
    if r["state"] == "same":
        return f"Key {r['n']} is the same key as Key {r['same_as']} (counted once)"
    head = f"Key {r['n']} {r['mask']}" + (" (set in your system settings, not in .env)" if r["env"] else "")
    if r["state"] == "ok":
        lo = r.get("last_ok")
        return head + ": works" + (f" (last answered {_hm(lo, now)})" if lo else "")
    if r["state"] == "busy":
        return head + f": busy for a moment (Google asked to wait) - free again at {_hm(r['until'], now)}"
    if r["state"] == "refused":
        return (head + f": refused by Google ({r['why'] or 'its answer: the key is not accepted'}) - it rests until "
                f"{_hm(r['until'], now)}; check it at {KEY_URL} or remove it")
    what = _KIND_WORDS.get(r["kind"], r["kind"])
    if r["state"] == "resting":
        return head + f": resting until {_hm(r['until'], now)} on every model ({what})"
    return head + f": partly resting - {', '.join(r['models'])} until {_hm(r['until'], now)} ({what}); the other models work"


def line(now=None):
    """the preflight line (no network) - '' when there is nothing to say (no key: preflight's own GEMINI KEY: NOT SET line; every
    key works or is only busy for a moment)"""
    s = status(now)
    rows = [r for r in s["keys"] if r["state"] != "same"]
    if not rows:
        return ""
    refused = [r for r in rows if r["state"] == "refused"]
    resting = [r for r in rows if r["state"] in ("resting", "partly")]
    parts = []
    for r in refused:
        parts.append(f"Key {r['n']} ({r['mask']}) was refused by Google ({r['why'] or 'the key is not accepted'}) - the member checks "
                     f"it at {KEY_URL} (deleted? its project's API switched off?) or removes it in the Gemini keys box")
    if resting and not s["usable"]:
        until = min(r["until"] for r in resting)
        parts.append(f"all {len(rows)} resting until {_hm(until, now)} - until then Claude plans the videos (the planner agents, "
                     f"30-45 min each)" if len(rows) > 1 else
                     f"Key {resting[0]['n']} rests until {_hm(until, now)} ({_KIND_WORDS.get(resting[0]['kind'], '')}) - until then "
                     f"Claude plans the videos (the planner agents, 30-45 min each)")
    elif resting:
        until = min(r["until"] for r in resting)
        who = "; ".join(f"Key {r['n']}: {_KIND_WORDS.get(r['kind'], r['kind'])}" for r in resting)
        parts.append(f"{len(resting)} resting until {_hm(until, now)} ({who}); the others plan as usual. Keys from one Google Cloud "
                     f"project share one limit.")
    if not parts:
        return ""
    return f"GEMINI KEYS: {len(rows)} - " + "; ".join(parts)


def summary(now=None):
    """one short line for a bug report: "3 keys, 1 resting until 09:00" - counts and times only, never a key or a fingerprint"""
    s = status(now)
    rows = [r for r in s["keys"] if r["state"] != "same"]
    if not rows:
        return "no key"
    head = f"{len(rows)} key{'s' if len(rows) != 1 else ''}"
    rest = [r for r in rows if r["state"] in ("resting", "partly")]
    ref = [r for r in rows if r["state"] == "refused"]
    bits = ([f"{len(rest)} resting until {_hm(min(r['until'] for r in rest), now)}"] if rest else []) + (
        [f"{len(ref)} refused by Google"] if ref else [])
    return head + (", " + ", ".join(bits) if bits else ", all working")


def first_value():
    """config.py (the old main.py pipeline): the first key that does not rest on every model, else the first key; None = none"""
    ks = _keys()[0]
    if not ks:
        return None
    now, rs = time.time(), _rests()
    for k in ks:
        if not all(_resting(k["fp"], m, now, rs) for m in MODELS):
            return k["value"]
    return ks[0]["value"]


# ------------------------------------------------------------------ adding / removing a key (.env)
class KeyRefused(ValueError):
    """add / remove refused: .code = bad | dup | full | none | env (the page words it), .n = the slot it is about"""

    def __init__(self, code, n=None):
        super().__init__(code)
        self.code, self.n = code, n


def _env_read():
    try:
        with open(ENV_FILE, "rb") as fh:
            data = fh.read()
    except FileNotFoundError:
        data = b""
    return data, data.splitlines(keepends=True), (b"\r\n" if b"\r\n" in data else b"\n")


def _env_write(data):
    """.env written the way studio.netproxy writes it: an owner-only temp file + os.replace (in place when Windows holds .env
    open), never the old .env's mode copied back onto it (a 0644 .env stayed readable by every account of a Mac - security report
    1, M-03): on macOS / Linux .env ends owner-only (0600), on Windows the folder's ACL decides; the temp file never stays (it
    holds a key)"""
    tmp = f"{ENV_FILE}.gk{os.getpid()}.tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            f.write(data)
        try:
            os.replace(tmp, ENV_FILE)
        except OSError:
            with open(ENV_FILE, "wb") as f:
                f.write(data)
        if os.name != "nt":
            with contextlib.suppress(OSError):
                os.chmod(ENV_FILE, 0o600)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        with _ELK:
            _ENV.update(sig=None, vals={})


def _env_set(name, value):
    """that name's line = value (None: '' - the key is gone, and the empty line also beats an old copy in os.environ): its last
    line rewritten IN PLACE (earlier lines of the same name go), else appended in the file's own line ending; every other line
    byte for byte (a BOM, comments, the proxy lines). Under studio.netproxy's .env lock (every .env edit of the studio takes it)."""
    try:
        from studio import netproxy as NP
        lock = NP._LOCK
    except Exception:                                                   # noqa: BLE001
        lock = contextlib.nullcontext()
    with lock:
        data, lines, nl = _env_read()
        hits = []
        for i, l in enumerate(lines):
            body = l[len(BOM):] if i == 0 and l.startswith(BOM) else l
            m = _LINE.match(body)
            if m and m.group(2).decode() == name:
                hits.append((i, m.group(1)))
        new = f"{name}={value or ''}".encode("utf-8")
        if hits:
            i, pre = hits[-1]
            body = lines[i]
            bom = BOM if i == 0 and body.startswith(BOM) else b""
            ending = body[len(body.rstrip(b"\r\n")):] or (nl if i < len(lines) - 1 else b"")
            lines[i] = bom + pre.lstrip(b"\r\n") + new + ending
            for j, _ in reversed(hits[:-1]):
                del lines[j]
        else:
            if lines and not lines[-1].endswith((b"\n", b"\r")):
                lines[-1] += nl
            lines.append(new + nl)
        _env_write(b"".join(lines))


def add(value):
    """one more key -> its slot n: the lowest free slot (Key 1 first - its empty / placeholder line rewritten in place), else
    KeyRefused code bad (not a key's shape) | dup (.n = the slot that has it) | full (9 saved)"""
    v = str(value or "").strip().strip('"').strip("'").strip()
    if not FORMAT.match(v):
        raise KeyRefused("bad")
    ks, dups = _keys()
    f = fp(v)
    hit = next((k for k in ks if k["fp"] == f), None)
    if hit:
        raise KeyRefused("dup", hit["n"])
    taken = {k["n"] for k in ks} | set(dups)
    free = next((i for i in range(1, MAX_KEYS + 1) if i not in taken), None)
    if free is None:
        raise KeyRefused("full")
    _env_set(NAMES[free - 1], v)
    return free


def remove(n):
    """Key n out of .env (its line stays, empty: an old copy in a running process's os.environ never comes back) - KeyRefused code
    none (no key there) | env (set in the system settings, not in .env: the member removes it there)"""
    n = int(n)
    if not 1 <= n <= MAX_KEYS:
        raise KeyRefused("none", n)
    name, vals = NAMES[n - 1], _env_vals()
    if not _real(vals.get(name)):
        # a placeholder line falls through to os.environ like _raw(): Key 1 set in the system settings answers `env`, never a
        # .env edit that would only empty the placeholder and leave the member puzzled
        if (name not in vals or "your_" in vals[name].lower()) and _real(os.environ.get(name, "")):
            raise KeyRefused("env", n)
        raise KeyRefused("none", n)
    _env_set(name, None)
    return n


def clear_rests(n=None):
    """forget the rests of Key n (None: every key) - after billing was turned on, a new day, a fixed key"""
    fps = {k["fp"] for k in _keys()[0] if n is None or k["n"] == int(n)}
    if n is None:
        _update(lambda d: d.__setitem__("rests", []))
        _LOCAL.clear()
    elif fps:
        _update(lambda d: d.__setitem__("rests", [r for r in d["rests"] if r["fp"] not in fps]))
        _LOCAL[:] = [r for r in _LOCAL if r["fp"] not in fps]
    for x in list(_MISSING):
        if n is None or x[0] in fps:
            _MISSING.discard(x)
    return len(fps)


_CHECK_CODE = {"day": "day", "minute": "minute", "auth": "auth", "model403": "model", "missing": "model"}


def check(n=None, timeout_ms=CHECK_TIMEOUT_MS):
    """ONE tiny call per key (Key n only) - resting keys too: an answer lifts its rests (billing turned on, a new day) ->
    [{"n", "mask", "check": ok | day | minute | auth | model | error, "why"}] - never the key"""
    out = []
    for k in _keys()[0]:
        if n is not None and k["n"] != int(n):
            continue
        row = {"n": k["n"], "mask": mask(k["value"]), "check": "ok", "why": ""}
        try:
            try:
                from google.genai import types
                cfg = types.GenerateContentConfig(max_output_tokens=5)
            except Exception:                                           # noqa: BLE001 - (a fake client ignores it)
                cfg = None
            # 2026-11-15 (bug mwgh2dep): the client stays in a variable for its call. google-genai's Client closes its connection
            # the moment nothing holds it any more, so _make_client(...).models.generate_content(...) was closed before its request
            # went out: "no answer this time (Cannot send a request, as the client has been closed.)" for every working key. A
            # fresh client, never _client_for's: the check keeps its own 30 s timeout.
            cl = _make_client(k["value"], timeout_ms)
            try:
                cl.models.generate_content(model=MODELS[0], contents="Reply OK", config=cfg)
            finally:
                with contextlib.suppress(Exception):                    # (the selftests' offline client has no close())
                    cl.close()
            clear_rests(k["n"])
            with contextlib.suppress(Exception):
                _ok_note(k["fp"], force=True)
        except Exception as e:                                          # noqa: BLE001
            c = classify(e, MODELS[0])
            if c is None:
                row.update(check="error", why=_short(e, 160))
            else:
                _apply(PoolClient(log=lambda s: None, tag=""), k, MODELS[0], c, {k["fp"]})
                row.update(check=_CHECK_CODE[c["kind"]], why=_short(c["why"], 160))
        out.append(row)
    return out


def check_words(r, now=None):
    """one `check` row in plain words"""
    head = f"Key {r['n']} {r['mask']}: "
    c = r["check"]
    if c == "ok":
        return head + "works"
    if c == "day":
        return head + f"today's free limit is used up - it rests until {_hm(next_reset(), now)} (Google resets it at midnight Pacific)"
    if c == "minute":
        return head + "works, but busy for a moment (Google asked to wait) - nothing to fix"
    if c == "auth":
        return head + f"refused by Google ({r['why']}) - check it at {KEY_URL} (deleted? its project's API switched off?) or remove it"
    if c == "model":
        return head + f"the key works, but {MODELS[0]} is not offered to its project ({r['why']})"
    return head + f"no answer this time ({r['why']}) - try again in a minute"


# ------------------------------------------------------------------ the command line
def _can_prompt():
    try:
        from studio import netproxy as NP
        return NP._can_prompt()
    except Exception:                                                   # noqa: BLE001
        return False


def _print_status():
    s = status()
    if not s["keys"]:
        print(f"No Gemini key saved yet - a free one takes a minute at {KEY_URL}: paste it after GEMINI_API_KEY= in .env (or in the "
              "Gemini keys box under Download proxies on the studio page) - never in a chat")
        return
    for r in s["keys"]:
        print(_row_words(r))
    if s["count"] > 1:
        print(PROJECT_LINE)


def main(argv):
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        _print_status()
        return 0
    if cmd == "check":
        n = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else None
        rows = check(n)
        if not rows:
            print("No Gemini key saved" + (f" as Key {n}" if n else "") + " - nothing to check")
            return 1
        for r in rows:
            print(check_words(r))
        return 0 if all(r["check"] in ("ok", "minute") for r in rows) else 1
    if cmd == "add":
        if not _can_prompt():
            print("Paste the key in the Gemini keys box under Download proxies on the studio page, or run this in your own terminal "
                  "window (it asks for the key hidden) - never in a chat")
            return 2
        import getpass
        v = getpass.getpass("Paste your Gemini API key (it stays hidden): ").strip()
        try:
            n = add(v)
        except KeyRefused as e:
            print({"bad": "That is not a Gemini API key (it starts with AQ. or AIza and has no spaces) - nothing saved",
                   "dup": f"That key is saved already (Key {e.n}) - nothing saved",
                   "full": f"{MAX_KEYS} keys are saved already - remove one first"}[e.code])
            return 1
        print(f"Key {n} saved ({mask(v)}) - checking it with one tiny Gemini call...")
        for r in check(n):
            print(check_words(r))
        return 0
    if cmd == "remove" and len(argv) > 1 and argv[1].isdigit():
        try:
            remove(int(argv[1]))
        except KeyRefused as e:
            print({"none": f"No key saved as Key {argv[1]}", "env": f"Key {argv[1]} is set in your system settings, not in .env - "
                   f"remove it there"}.get(e.code, e.code))
            return 1
        print(f"Key {argv[1]} removed from .env")
        return 0
    if cmd == "rests" and len(argv) > 1 and argv[1] == "clear":
        n = int(argv[2]) if len(argv) > 2 and argv[2].isdigit() else None
        clear_rests(n)
        print("Rests forgotten" + (f" for Key {n}" if n else " for every key"))
        return 0
    print(__doc__.split("\n\n  python")[0][:0] + "usage: python -m studio.gemkeys status | check [<n>] | add | remove <n> | rests clear [<n>]")
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
