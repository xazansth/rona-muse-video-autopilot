# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVESTREAM HUNTER = "Live now" (V5.1, 2026-11-17; Rona: "check for the best or trending live about gta6 gameplay", then: "isnt
there any alternative beside registering the free twitch app") - which streamers of the member's list are live right now, ranked.

NO Twitch app, no key, no token, no login of any kind: everything it fetches, a logged-out viewer's browser also fetches. It ranks a
WATCH LIST, never Twitch's directory:
  the shared list  library/gta6/live_streamers.json (in the repo, edited BY HAND on the main PC: well-known GTA / GTA RP streamers
                   it picks from public knowledge - the owner, 2026-11-17: "you should know the top streamers"; never gathered by
                   code, never read off a page; a clip stance stays "unknown" unless its src links the streamer's own public
                   words), at most 150; it reaches members with the 12-hour update (re-read when the file changes)
  your own         projects/.livehunt/mine.json "add" (a name or a twitch.tv link, from the page or the console), at most 60
  farmed           the streamers this PC watched (projects/*/live/watch.json, both contexts), the newest 30
LIVE NOW? = the public preview picture <CDN>/previews-ttv/live_user_<login>-320x180.jpg fetched WITHOUT following redirects: 200 =
live (the picture is the row's preview), 302 to .../404_preview-320x180.jpg (X-404-Redirect: true) = offline. One small GET per
listed streamer per 5 minutes (ROUND_S) on one keep-alive connection, spread over the round (one every 5 s for 60 rows; 1.5 s apart
in the first round / Check now), at most 60 a round (the rest rotate: every row at least every 4 rounds), the User-Agent streamlink
sends, If-None-Match. A timeout / 5xx: every picture check pauses 60 s .. 30 min (+-20 %), 429: at least 10 min; one row's odd answer
-> unknown (3 in a row: every 3rd round). A round that raised, or whose every check failed, sets the view's "fail" {at, why}: the page
says the last check failed and when it tries again - NEVER "nobody is live" - and every row keeps its last known state (2026-11-17:
yt-dlp loaded after streamlink broke every request of the page server - studio.urlorder; picture() repairs that once and asks
again). ONLY the picture decides live / offline: offline twice in a row = the stream ended; the
SAME picture for two different logins = a placeholder (a real preview is a frame of that stream): offline, its hash remembered.
TITLE + GAME = the recorder's own streamlink call (studio.livesrc.meta_refresh - streamlink's one metadata request, the call every
watch makes every 10 min), only for rows the picture says are live, <= 1 per row per 10 min, <= 6 a minute, newest live first; a
stream id back confirms live, an empty answer is a MISS (streamlink answers a failed request exactly like an offline channel) - never
an offline vote; a row's misses back off 10 / 20 / 40 / 60 min, 3 misses in a row pause the titles for 15 min.
TRENDING without viewer counts = chat speed (messages a minute), distinct chatters (last 5 min) and growth (last 5 min vs 10-20
min ago) from ONE anonymous read-only chat connection (HuntChat: counts only - no message text, no names kept), <= 25 rooms, JOINs
>= 1.5 s apart and <= 5 per 10 s, only for listed streamers live now and not farmed. score(): GTA card 30 chat speed + 15 chatters
+ 15 growth + 15 the title fits a video idea + 10 GTA VI category + 10 a fresh start + 5 language (+5 allows clipping, +5 / -10
farmed before); the Clipping Farm 40 / 20 / 20 chat + 10 fresh + 10 language; up to 3 "why" chips; folded: another game, does not
allow clipping, the filters.
It runs only while a Live now block is DISPLAYED (the page posts POST /api/livehunt/on every 60 s): one thread of the studio page
server + its chat thread; 150 s without a heartbeat = idle - the chat closes, no request at all. Never a process of its own, never a Claude background task.
YOUTUBE ROWS (2026-11-18, the owner: "the stream watch like we did on twitch but for youtube"; unlocked the same day after its real
live test - studio.livesrc.YT_LIVE_UNLOCKED; the kill switch RONA_LIVE_YT_OFF=1 locks it again: no YouTube row is listed, checked or
added, the page says "YouTube - coming soon"): a row's key = the channel's "@handle" (lower case) or its channel id "UC..." (the member pastes
youtube.com/@name, or picks YouTube and types the @handle; the shared list: {"platform": "youtube", "channel": ...}). Their own
thread (livehunt-yt), never inside the Twitch round: ONE read of the channel's /live page at a time - streamlink's own YouTube plugin
page read (its consent-wall answer), no player API, no key, no login - under this PC's YouTube lock (studio.ytlock: one YouTube session
at a time, 8 s apart; a download holding it 20 s -> YouTube rows wait 5 min), >= 15 s apart, each row every round_s(), at once after
Check now. LIVE NOW? = the page itself (livesrc.yt_live_info, read on the real pages 2026-11-18): a live channel answers its live
video's watch page (videoDetails.isLive, liveBroadcastDetails.isLiveNow + its real startTimestamp), an offline one its channel page;
anything else is "odd" (never offline). Title, author and the GAME chip (the box art YouTube shows - never its "Gaming" category) come
with the same read, + the live picture YouTube's own pages show (i.ytimg.com/vi/<id>/mqdefault_live.jpg). CHAT SPEED = one batch of
the live chat page (studio.livechat_yt.sample: messages a minute of the batch on it, counts only) every meta_s(), the ratio to the
batch before = the growth; no chatter count on YouTube - score() gives its weight to the chat speed. A timeout / 5xx: YouTube rows
pause 1 .. 30 min, a 429: 30 min. Farm it sends the row's channel (its /live link): the watcher records the YouTube source.

  python -m studio.livehunt check [--json] [--ctx gta6|clip] [--fresh] [--chat N]   the live rows ranked (the page's last round,
                                                   a state < 10 min old, or ONE check now; --fresh: a check now; --chat N: N s of
                                                   chat speed for the top 10, 1-120)
  python -m studio.livehunt list [--json]          the list: source, language, clip stance, hidden, live now
  python -m studio.livehunt add <name | twitch.tv link | youtube.com/@name link> [...] [--lang xx] [--site youtube]
                                                   (<= 20 at once; nothing is checked online; --site youtube: a bare @handle is YouTube's)
  python -m studio.livehunt remove <login | @handle>   your own -> removed; shared / farmed -> hidden
  python -m studio.livehunt show <login | @handle>     hidden -> shown again
  python -m studio.livehunt mark <login | @handle> --stance allows|no|unknown [--rights own|client|program] [--lang xx]
                                                   ONLY with the member's own words - never on your own
  python -m studio.livehunt settings [--lang xx] [--gta-only yes|no] [--my-lang-only yes|no] [--allows-only yes|no]
  python -m studio.livehunt seeds check            the shared list's rules (the owner, before committing it; read-only)

NEVER: a page of Twitch's website (its directory / category page, a channel page) or a stat site (TwitchTracker, SullyGnome,
StreamsCharts) read by code, an undocumented Twitch API (GQL) called by this module - its only own Twitch request is the picture above -,
a login / OAuth / cookie, Kick lives, a YouTube search / directory / API key (a YouTube row: its own channel's /live page and chat page
only, under the YouTube lock). Logs hold no URL query, no token, no IP address, no chat text, no chatter name.
FILES (projects/.livehunt/, git-ignored; RONA_HUNT_DIR in tests): mine.json (the member's list, marks, settings - one writer at a
time: studio.jsonio.locked), state.json (the last round), beat.json (every 15 s while it runs), prev/<login>.jpg (the last live
picture, <= 80 files), hunt.log (one line per round + errors; 1 MB, then hunt.log.1).
TEST SEAMS (read only when set; none exists on a member's PC): RONA_HUNT_DIR, RONA_HUNT_SEEDS, RONA_HUNT_CDN, RONA_HUNT_ROUND_S,
RONA_HUNT_GAP_S (the steady gap; the first round's is half), RONA_HUNT_META_S, RONA_HUNT_MIN_S (the chat's "minute"),
RONA_HUNT_IDLE_S (+ the watcher's RONA_LIVE_IRC / RONA_LIVE_IRC_CA for the chat), RONA_HUNT_YT_GAP_S + the watcher's RONA_LIVE_YT_BASE (a
fake YouTube: pages, chat pages and live pictures from it) and RONA_LIVE_YT_TEST (the tester switch)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, contextlib, datetime as _dt, hashlib, json, math, os, random, re, sys, threading, time

from studio import jsonio, livechat as LC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
CDN_DEF = "https://static-cdn.jtvnw.net"
ROUND_S, FIRST_GAP_S, MIN_GAP_S, CHECK_MAX = 300.0, 1.5, 3.0, 60
CAP_SEED, CAP_MINE, CAP_FARMED, ADD_MAX, PREV_MAX = 150, 60, 30, 20, 80
DUE_ROUNDS = 3                                            # a row not checked for this many rounds goes first (every row within 4)
META_S, META_PER_MIN, META_BACKOFF_MIN, META_PAUSE_S, META_MISSES = 600.0, 6, (10, 20, 40, 60), 900.0, 3
IDLE_S, BEAT_S, CHECK_NOW_S, REUSE_S, FRESH_S, BEAT_FRESH_S = 150.0, 15.0, 120.0, 600.0, 1200.0, 30.0
REUSE_FAIL_S = 60.0                                       # a saved round that FAILED: the console reuses it 1 min, not REUSE_S (its line
#                                                           says "check again in a minute" - review 2026-11-17: it answered the same
#                                                           failed round for 10 minutes; a host's pause still holds every request)
CDN_BACKOFF, CDN_429_S, ODD_SKIP = (60, 120, 300, 600, 1200, 1800), 600.0, 3
TIMEOUT = (5, 10)                                         # s: connect, read (one picture GET)
PREV_KEEP_S = 3600.0                                      # an ended row's picture goes an hour later
SUSPECT_N, SUSPECT_SHARE = 20, 0.9                        # > 90 % of >= 20 rows a round checked, not live before, look live: wait for ids
PH_KEEP, PH_DAYS = 8, 7.0                                 # placeholder pictures remembered (the same bytes for two logins)
LOGIN_RX = re.compile(r"[a-z0-9_]{3,25}")
YT_KEY_RX = re.compile(r"@[a-z0-9._-]{3,30}|UC[A-Za-z0-9_-]{22}")   # a YouTube row's key: its @handle (lower case) | its channel id
YT_GAP_S, YT_LOCK_WAIT_S, YT_BUSY_S, YT_IDLE_S, YT_429_S = 15.0, 20.0, 300.0, 30.0, 1800.0
YT_BACKOFF = (60, 120, 300, 600, 1200, 1800)              # s: YouTube did not answer (timeout / 5xx / net) - every YouTube read pauses
YT_ONESHOT_MAX, YT_CHAT_MAX = 8, 4                        # the console's check: YouTube page reads / chat batches at most
YT_THUMB = "https://i.ytimg.com"                          # the live picture YouTube's own pages show (mqdefault_live.jpg, 320x180)
STANCES = ("allows", "no")
RIGHTS = ("own", "client", "program")
HUNT_LANGS = ("en", "es", "pt", "fr", "de", "it", "ru", "ja", "ko", "ar", "tr", "pl", "nl", "other")
SET_DEF = {"lang": None, "gta_only": True, "my_lang_only": False, "allows_only": False}
LIMITS = "No viewer counts, and only streamers on your list - add any Twitch streamer you like."
LIMITS_YT = "No viewer counts, and only streamers on your list - add any Twitch or YouTube streamer you like."
CPM_FULL, CHATTERS_FULL, TREND_UP, TREND_DOWN = 600, 1500, 1.3, 0.75
W_GTA = {"C": 30, "U": 15, "R": 15, "I": 15, "M": 10, "F": 10, "L": 5}     # the GTA card
W_CLIP = {"C": 40, "U": 20, "R": 20, "F": 10, "L": 10}                    # the Clipping Farm's Stream tab
A_BONUS, P_PLUS, P_MINUS, FARM_RECENT_S, OWN_BONUS, ANGLE_I = 5, 5, -10, 3 * 3600.0, 0.25, 0.5
MAX_JOINED, JOIN_GAP_S, JOINS_PER_WINDOW, JOIN_WINDOW_S, RING = 25, 1.5, 5, 10.0, 30   # a quarter of Twitch's documented limits
CHAT_TOP = 10                                             # the console's --chat N joins the top 10 live rows
ISO639_1 = set("aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en "
               "eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka "
               "kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl "
               "nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw "
               "ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu".split())
_SEEDS = {}
_LOG_LOCK, _H_LOCK = threading.Lock(), threading.Lock()


# ------------------------------------------------------------------------------------------------ paths + seams
def D(*a):
    return os.path.join(os.environ.get("RONA_HUNT_DIR") or os.path.join(PROJ, ".livehunt"), *a)


def seeds_path():
    return os.environ.get("RONA_HUNT_SEEDS") or os.path.join(ROOT, "library", "gta6", "live_streamers.json")


def cdn():
    return (os.environ.get("RONA_HUNT_CDN") or CDN_DEF).rstrip("/")


def _env_f(name, default):
    v = os.environ.get(name)
    try:
        return float(v) if v else default
    except ValueError:
        return default


def round_s():
    return max(0.2, _env_f("RONA_HUNT_ROUND_S", ROUND_S))


def gaps():
    """(the first round's / Check now's gap, the steady minimum gap) between two picture checks"""
    g = _env_f("RONA_HUNT_GAP_S", None)
    return (FIRST_GAP_S, MIN_GAP_S) if g is None else (g / 2.0, g)


def meta_s():
    return _env_f("RONA_HUNT_META_S", META_S)


def idle_s():
    return _env_f("RONA_HUNT_IDLE_S", IDLE_S)


def yt_gap():
    """the gap between two YouTube reads of the hunter (RONA_HUNT_YT_GAP_S: tests only; the YouTube lock adds its own 8 s)"""
    return max(0.0, _env_f("RONA_HUNT_YT_GAP_S", YT_GAP_S))


def yt_base():
    """the tests' fake YouTube (livechat_yt's seam RONA_LIVE_YT_BASE: pages + live pictures from it, plain requests) | None"""
    return (os.environ.get("RONA_LIVE_YT_BASE") or "").rstrip("/") or None


def _today():
    return _dt.date.today().isoformat()


# ------------------------------------------------------------------------------------------------ a row's key: Twitch or YouTube
def is_yt(key):
    return bool(YT_KEY_RX.fullmatch(str(key or "")))


def key_ok(key):
    """a row key: a Twitch login, or a YouTube channel ("@handle" in lower case | "UC" + 22) - never a video ("v:<id>")"""
    k = str(key or "")
    return bool(LOGIN_RX.fullmatch(k) or YT_KEY_RX.fullmatch(k))


def site_of(key):
    return "youtube" if is_yt(key) else "twitch"


def norm_key(text):
    """a row's key as the page / console names it -> a Twitch login (lower case) | a YouTube key ("@handle" lower case, "UC..." as
    it is - a channel id is case-sensitive) | None"""
    s = str(text or "").strip()
    if s.startswith("@"):
        s = s.lower()
        return s if YT_KEY_RX.fullmatch(s) else None
    if YT_KEY_RX.fullmatch(s):
        return s
    s = s.lower()
    return s if LOGIN_RX.fullmatch(s) else None


def prev_name(key):
    """the saved live picture's file name (no .jpg): a Twitch login as it is; a YouTube key -> "y-" + 20 hex ("@" and capitals never
    in a file name; "-" is never in a Twitch login)"""
    return "y-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] if is_yt(key) else key


def yt_on():
    """YouTube rows on Live now: YouTube Live unlocked (studio.livesrc.yt_unlocked - the owner's switch after the real live test, or
    the tester switch RONA_LIVE_YT_TEST=1). Locked: no YouTube row is listed, checked or added (the page: "YouTube - coming soon")"""
    try:
        from studio import livesrc as S
        return bool(S.yt_unlocked())
    except Exception:                                     # noqa: BLE001
        return False


def _yt_seed_key(v):
    """a shared-list YouTube row's "channel" -> its key, written exactly (an @handle in lower case, or a channel id) | None"""
    v = v if isinstance(v, str) else ""
    return v if YT_KEY_RX.fullmatch(v) and (not v.startswith("@") or v == v.lower()) else None


def _hm(ts):
    try:
        return time.strftime("%H:%M", time.localtime(float(ts)))
    except (TypeError, ValueError, OverflowError, OSError):
        return "?"


def scrub(text):
    """a line safe for a log (studio.livescrub.scrub): its first line, a Twitch video host's URL path + every URL query / fragment cut
    (a playback token carries the viewer's IP, a playlist / segment path its signature), IPv4 + IPv6 addresses and long tokens masked"""
    from studio import livescrub
    return livescrub.scrub(text)


def _scrub_logs():
    """every logging record of THIS process masked (studio.livescrub.install_logs: streamlink's / urllib3's own lines - stdout left
    as it is): the hunter runs as a thread of the page server, which never calls livescrub.install(), and that server's
    studio_server.log tail goes into every bug report (2026-11-17 review of the fixes, finding 4) - its thread start, a title call
    and the console's main call it; idempotent, never a blocker"""
    try:
        from studio import livescrub
        livescrub.install_logs()
    except Exception:                                     # noqa: BLE001
        pass


def log(line):
    """one line in hunt.log (rotated at 1 MB) - never a URL path or query, a token, an IP, chat text or a chatter name: EVERY line
    goes through livescrub.mask() here (2026-11-17 audit: only the exceptions its callers passed were scrubbed)"""
    from studio import livescrub
    line = livescrub.mask(str(line)).replace("\n", " ")
    p = D("hunt.log")
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with _LOG_LOCK:
        try:
            os.makedirs(D(), exist_ok=True)
            if os.path.exists(p) and os.path.getsize(p) > 1_000_000:
                os.replace(p, p + ".1")
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(f"{stamp} [hunt] {line}\n")
        except OSError:
            pass


# ------------------------------------------------------------------------------------------------ the shared list (by hand, never gathered)
def _rj(p, default=None):
    return jsonio.read_json(p, default)


def seeds():
    """the shared list's rows that pass the rules (re-read when the file changes); at most CAP_SEED"""
    p = seeds_path()
    try:
        mt = os.path.getmtime(p)
    except OSError:
        return []
    c = _SEEDS.get(p)
    if c and c[0] == mt:
        return c[1]
    from studio import livesrc as S
    d = _rj(p, {}) or {}
    out, seen = [], set()
    for r in (d.get("streamers") if isinstance(d, dict) else None) or []:
        if not isinstance(r, dict):
            continue
        plat = r.get("platform", "twitch")
        if plat == "youtube":                             # (a YouTube channel: "channel" = its @handle or channel id)
            login = _yt_seed_key(r.get("channel"))
            if not login or "login" in r or login in seen:
                continue
        elif plat == "twitch":
            login, bad = S.parse_channel(str(r.get("login") or ""))
            if bad or login != r.get("login") or login in seen:
                continue
        else:
            continue
        seen.add(login)
        clip = r.get("clip") if isinstance(r.get("clip"), dict) else {}
        st = clip.get("stance") if clip.get("stance") in ("allows", "forbids") else "unknown"
        src = clip.get("src") if isinstance(clip.get("src"), str) and clip["src"].startswith("https://") else None
        if st != "unknown" and not (src and clip.get("checked")):
            st, src = "unknown", None                     # (a stance without the streamer's own cited words never counts)
        lang = r.get("lang") if (r.get("lang") in ISO639_1 or r.get("lang") in ("other", "unknown")) else "unknown"
        out.append({"login": login, "site": site_of(login), "display": str(r.get("display") or login)[:40], "lang": lang,
                    "games": [g for g in r.get("games") or [] if g in ("gta6", "gta5")] or ["gta6"], "why": str(r.get("why") or "")[:160],
                    "cited": st if st != "unknown" else None, "src": src})
        if len(out) >= CAP_SEED:
            break
    _SEEDS[p] = (mt, out)
    return out


def seeds_check(path=None):
    """the shared list's rules -> [problems] (empty = it may be committed). Read-only"""
    from studio import livesrc as S
    p = path or seeds_path()
    try:
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError) as e:
        return [f"{os.path.basename(p)} cannot be read: {e}"]
    probs = []
    if not isinstance(d, dict):
        return ["the file must hold one JSON object"]
    if d.get("v") != 1:
        probs.append('"v" must be 1')
    rows = d.get("streamers")
    if not isinstance(rows, list):
        return probs + ['"streamers" must be a list']
    if len(rows) > CAP_SEED:
        probs.append(f"{len(rows)} streamers - at most {CAP_SEED}")
    seen = set()
    for k, r in enumerate(rows, 1):
        if not isinstance(r, dict):
            probs.append(f"row {k}: not an object")
            continue
        plat = r.get("platform", "twitch")
        if plat not in ("twitch", "youtube"):
            probs.append(f"row {k}: platform {plat!r} - twitch (or no platform) or youtube")
            continue
        if plat == "youtube":
            raw = r.get("channel")
            key = _yt_seed_key(raw)
            if not key:
                probs.append(f"row {k}: channel {raw!r} is not a YouTube channel - its @handle in lower case (\"@name\") or its "
                             f"channel id (UC + 22 characters)")
            elif "login" in r:
                probs.append(f"row {k}: a YouTube row names its channel in \"channel\" - never \"login\"")
            elif key in seen:
                probs.append(f"row {k}: {key} is on the list twice")
            else:
                seen.add(key)
        else:
            raw = r.get("login")
            login, bad = S.parse_channel(str(raw or ""))
            if bad or login != raw:
                probs.append(f"row {k}: login {raw!r} is not a Twitch login written in lower case ({bad or 'lower case'})")
            elif login in seen:
                probs.append(f"row {k}: {login} is on the list twice")
            else:
                seen.add(login)
        if r.get("lang") not in ISO639_1 and r.get("lang") not in ("other", "unknown"):
            probs.append(f"row {k}: lang {r.get('lang')!r} - an ISO 639-1 code (en, es, pt ...), other or unknown")
        games = r.get("games")
        if not isinstance(games, list) or not games or not set(games) <= {"gta6", "gta5"}:
            probs.append(f"row {k}: games {games!r} - a list within gta6, gta5")
        clip = r.get("clip", {})
        if not isinstance(clip, dict):
            probs.append(f"row {k}: clip must be an object")
            continue
        st = clip.get("stance", "unknown")
        if st not in ("unknown", "allows", "forbids"):
            probs.append(f"row {k}: clip.stance {st!r} - unknown, allows or forbids")
        elif st != "unknown":
            if not (isinstance(clip.get("src"), str) and clip["src"].startswith("https://")):
                probs.append(f"row {k}: clip.stance {st} needs clip.src - an https link to the streamer's own public words")
            if not (isinstance(clip.get("checked"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", clip["checked"])):
                probs.append(f"row {k}: clip.stance {st} needs clip.checked - the day it was read (YYYY-MM-DD)")
    return probs


# ------------------------------------------------------------------------------------------------ the member's own file (mine.json)
def _norm_mine(d):
    d = d if isinstance(d, dict) else {}
    out = {"v": 1, "add": [], "hide": [], "marks": {}, "settings": {}}
    seen = set()
    for a in d.get("add") or []:                          # (a row's "login" = its key: a Twitch login or a YouTube channel)
        if isinstance(a, dict) and key_ok(a.get("login")) and a["login"] not in seen:
            seen.add(a["login"])
            out["add"].append({"login": a["login"], "display": str(a.get("display") or a["login"])[:40],
                               "lang": a.get("lang") if a.get("lang") in HUNT_LANGS or a.get("lang") in ISO639_1 else None,
                               "added": str(a.get("added") or "")[:10], "from": "console" if a.get("from") == "console" else "page"})
    out["add"] = out["add"][:CAP_MINE]
    out["hide"] = list(dict.fromkeys(h for h in d.get("hide") or [] if key_ok(h)))[:400]
    for lg, m in (d.get("marks") or {}).items() if isinstance(d.get("marks"), dict) else ():
        if key_ok(lg) and isinstance(m, dict):
            x = {k: m.get(k) for k in ("stance", "rights", "lang", "at")}
            x["stance"] = x["stance"] if x["stance"] in STANCES else None
            x["rights"] = x["rights"] if x["rights"] in RIGHTS else None
            x["lang"] = x["lang"] if x["lang"] in HUNT_LANGS or x["lang"] in ISO639_1 else None
            if x["stance"] or x["rights"] or x["lang"]:
                out["marks"][lg] = x
    s = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    out["settings"] = {"lang": s.get("lang") if s.get("lang") in HUNT_LANGS else None,
                       **{k: bool(s[k]) for k in ("gta_only", "my_lang_only", "allows_only") if k in s}}
    return out


def mine():
    return _norm_mine(_rj(D("mine.json"), {}))


@contextlib.contextmanager
def _edit():
    """one read-modify-write of mine.json at a time (this process's threads and the console: studio.jsonio.locked); a read that
    stays refused raises - never an empty list saved over the member's"""
    p = D("mine.json")
    os.makedirs(D(), exist_ok=True)
    with jsonio.locked(p):
        d = _norm_mine(jsonio.read_json(p, {}, strict=True) or {})
        yield d
        jsonio.write_json(p, d)


def _ui_lang():
    try:
        from app import i18n as I
        code = I.lang()
    except Exception:                                     # noqa: BLE001
        code = "en"
    code = "pt" if str(code).lower().startswith("pt") else str(code or "en").split("-")[0].lower()
    return code if code in HUNT_LANGS else "en"


def settings(**ch):
    """the hunter's settings (+ changes: lang, gta_only, my_lang_only, allows_only) -> the full settings"""
    if ch:
        with _edit() as d:
            s = d["settings"]
            for k, v in ch.items():
                if v is None:
                    continue
                if k == "lang":
                    if v not in HUNT_LANGS:
                        raise ValueError("lang")
                    s["lang"] = v
                elif k in ("gta_only", "my_lang_only", "allows_only"):
                    s[k] = bool(v)
        s = d["settings"]
    else:
        s = mine()["settings"]
    out = dict(SET_DEF)
    out.update({k: v for k, v in s.items() if v is not None})
    out["lang"] = out["lang"] or _ui_lang()
    return out


def add_key(text, site=None):
    """what the member typed -> (key, None) | (None, code): a Twitch name or link (the watcher's parse_channel), a YouTube channel link
    (youtube.com/@name, /@name/live, /channel/UC...) or, with site "youtube", a bare @handle / name. Codes: the watcher's (empty,
    vod_link, kick, not_twitch, bad_name, clip), youtube_locked (YouTube Live is locked: "coming soon"), yt_video (a video link - the
    list holds channels: paste the channel)"""
    from studio import livesrc as S
    s = str(text or "").strip()
    if not s:
        return None, "empty"
    link = s.lower().startswith(("http://", "https://")) or "/" in s   # (a link says its own site; "john.doe" is a handle)
    if site == "youtube" and not link:
        if not yt_on():
            return None, "youtube_locked"
        h = s.strip("<>\"' ").lower()
        h = h if h.startswith("@") else "@" + h
        return (h, None) if YT_KEY_RX.fullmatch(h) else (None, "bad_name")
    site_, key, bad = S.parse_source(s)
    if bad:
        return None, bad
    if site_ == "youtube":
        if key.startswith("v:"):
            return None, "yt_video"
        if not yt_on():
            return None, "youtube_locked"
    return key, None


def add(text, lang=None, src="page", site=None):
    """a name or a link (Twitch; YouTube while YouTube Live is unlocked - add_key) -> (key, None) | (None, code): add_key's codes,
    full, already. A hidden shared / farmed row is shown again instead. Nothing is checked online"""
    login, bad = add_key(text, site)
    if bad:
        return None, bad
    if lang is not None and lang not in HUNT_LANGS and lang not in ISO639_1:
        return None, "bad_lang"
    seed_l = {r["login"] for r in seeds()}
    farm_l = {r["login"] for r in farmed()}
    with _edit() as d:
        if any(a["login"] == login for a in d["add"]):
            return None, "already"
        if login in seed_l or login in farm_l:
            if login in d["hide"]:
                d["hide"] = [h for h in d["hide"] if h != login]
                return login, None
            return None, "already"
        if len(d["add"]) >= CAP_MINE:
            return None, "full"
        d["add"].append({"login": login, "display": login, "lang": lang or d["settings"].get("lang") or _ui_lang(),
                         "added": _today(), "from": "console" if src == "console" else "page"})
        d["hide"] = [h for h in d["hide"] if h != login]
    return login, None


def remove(login):
    """your own row -> removed; a shared / farmed row -> hidden (both when it is both) -> "removed" | "hidden" | None"""
    if not key_ok(login):
        return None
    other = login in {r["login"] for r in seeds()} or login in {r["login"] for r in farmed()}
    with _edit() as d:
        own = any(a["login"] == login for a in d["add"])
        d["add"] = [a for a in d["add"] if a["login"] != login]
        if other and login not in d["hide"]:
            d["hide"].append(login)
    return "hidden" if other else ("removed" if own else None)


def unhide(login):
    with _edit() as d:
        was = login in d["hide"]
        d["hide"] = [h for h in d["hide"] if h != login]
    return was


def mark(login, stance=None, rights=None, lang=None):
    """the member's own mark for a streamer: stance allows | no | unknown (= no mark), rights own | client | program, lang. ONLY
    with the member's own words (the page's Clipping select, the console's --stance after they said so)"""
    if not key_ok(login):
        raise ValueError("login")
    if stance not in (None, "allows", "no", "unknown") or rights not in (None,) + RIGHTS or \
            (lang is not None and lang not in HUNT_LANGS and lang not in ISO639_1):
        raise ValueError("mark")
    with _edit() as d:
        m = dict(d["marks"].get(login) or {})
        if stance is not None:
            m["stance"] = None if stance == "unknown" else stance
        if rights is not None:
            m["rights"] = rights
        if lang is not None:
            m["lang"] = lang
            for a in d["add"]:
                if a["login"] == login:
                    a["lang"] = lang
        m["at"] = round(time.time())
        if m.get("stance") or m.get("rights") or m.get("lang"):
            d["marks"][login] = m
        else:
            d["marks"].pop(login, None)
    return m


# ------------------------------------------------------------------------------------------------ farmed + the roster
def farmed():
    """the streamers this PC watched (both contexts), newest first, the newest CAP_FARMED logins -> [{login, display, farmed_last,
    farming: the slug of a watch that is on | None}]"""
    try:
        from studio import livewatch as LW
        ws = LW.watches()
    except Exception:                                     # noqa: BLE001
        return []
    out = {}
    for w in ws:
        lg = str(w.get("login") or "")
        if not key_ok(lg) or site_of(lg) != (w.get("site") or "twitch"):
            continue                                      # (a YouTube watch of one video - "v:<id>" - is no channel of the list)
        on = w.get("want") == "on" and w.get("state") not in ("ended", "error")
        last = float(w.get("ended") or w.get("created") or 0)
        e = out.get(lg)
        if e is None:
            if len(out) >= CAP_FARMED:
                continue
            out[lg] = e = {"login": lg, "display": w.get("display") or lg, "farmed_last": last, "farming": None}
        if on and not e["farming"]:
            e["farming"] = w.get("slug")
    return list(out.values())


def roster(include_hidden=False):
    """the one list (2.1 of the design): own rows, then the shared list in file order, then farmed - one row per key (a Twitch login
    or a YouTube channel: site) -> [{login, site, display, lang, source, sources, stance, stance_src, rights, hidden, order, games,
    why, farmed_last, farming}]. YouTube rows only while YouTube Live is unlocked (yt_on) - locked, they stay in the files, unlisted"""
    m = mine()
    hide, marks = set(m["hide"]), m["marks"]
    rows, order = {}, []

    def row(lg):
        if lg not in rows:
            rows[lg] = {"login": lg, "site": site_of(lg), "display": lg, "lang": None, "source": None, "sources": [], "stance": "unknown",
                        "stance_src": None, "rights": None, "hidden": False, "order": len(order), "games": ["gta6"], "why": "",
                        "farmed_last": None, "farming": None, "cited": None}
            order.append(lg)
        return rows[lg]

    for a in m["add"][:CAP_MINE]:
        r = row(a["login"])
        r.update(display=a["display"], lang=a["lang"], source="mine")
        r["sources"].append("mine")
    for s in seeds():
        r = row(s["login"])
        if r["source"] is None:
            r.update(display=s["display"], source="seed")
        r["lang"] = r["lang"] or (s["lang"] if s["lang"] != "unknown" else None)
        r.update(games=s["games"], why=s["why"], cited=s["cited"])
        r["sources"].append("seed")
        if s["cited"]:
            r["stance"] = "allows" if s["cited"] == "allows" else "no"
            r["stance_src"] = s["src"]
    for f in farmed():
        r = row(f["login"])
        if r["source"] is None:
            r.update(display=f["display"], source="farmed")
        r["sources"].append("farmed")
        r.update(farmed_last=f["farmed_last"], farming=f["farming"])
    for lg, r in rows.items():
        mk = marks.get(lg) or {}
        if mk.get("stance"):
            r["stance"], r["stance_src"] = mk["stance"], "member"
        r["rights"] = mk.get("rights")
        if mk.get("lang"):
            r["lang"] = mk["lang"]
        r["hidden"] = lg in hide and r["source"] != "mine"
    yo = yt_on()
    out = [rows[lg] for lg in order if yo or rows[lg]["site"] == "twitch"]
    return out if include_hidden else [r for r in out if not r["hidden"]]


def stance_of(login):
    """the clip stance the hunter knows for a login: the member's mark, else the shared list's cited one, else "unknown" ->
    "allows" | "no" | "unknown" (Farm it / POST /api/live/start refuse "no": hunt_no)"""
    for r in roster(include_hidden=True):
        if r["login"] == login:
            return r["stance"]
    mk = (mine()["marks"].get(login) or {}).get("stance")
    return mk or "unknown"


# ------------------------------------------------------------------------------------------------ the live check: the public picture
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:157.0) Gecko/20100101 Firefox/157.0"   # = streamlink 8.6.3's http_useragents.DEFAULT


def _ua():
    """the User-Agent the recorder sends (this PC looks like one viewer): streamlink 8.6.3's DEFAULT, copied - importing streamlink
    just for this string loaded its urllib3 patch before yt-dlp's (the 2026-11-17 clash, studio.urlorder); tools/urlorder_selftest.py
    keeps the two equal"""
    return UA


def http_session():
    """ONE keep-alive session for every picture check (one TLS connection; the OS trust store is injected by the hunter first)"""
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": _ua(), "Accept": "image/avif,image/webp,image/png,image/svg+xml,image/*;q=0.8,*/*;q=0.5"})
    return s                                              # (redirects: never followed - allow_redirects=False per GET)


def _retry_after(v):
    try:
        return max(0.0, float(v))
    except (TypeError, ValueError):
        pass
    try:
        from email.utils import parsedate_to_datetime
        return max(0.0, parsedate_to_datetime(v).timestamp() - time.time())
    except Exception:                                     # noqa: BLE001
        return None


def picture(sess, login, etag=None):
    """ONE GET of the public preview picture, redirects never followed -> ("live", bytes | None (304: unchanged), etag) |
    ("offline", None, None) | ("error", code, retry_after): timeout / net / 5xx / 429 (the host: every check pauses) or odd (this
    row only: a 403, a 404 without the redirect, a 200 that is no picture). AttributeError from requests = the two download
    libraries' clash over urllib3's percent pattern (studio.urlorder, 2026-11-17: yt-dlp loaded after streamlink - every request
    of the process failed): repaired once and asked again; a second failure goes up - the round says it failed"""
    import requests
    url = f"{cdn()}/previews-ttv/live_user_{login}-320x180.jpg"
    for attempt in (1, 2):
        try:
            r = sess.get(url, headers={"If-None-Match": etag} if etag else None, timeout=TIMEOUT, allow_redirects=False)
            break
        except requests.Timeout:
            return "error", "timeout", None
        except requests.RequestException:
            return "error", "net", None
        except AttributeError as e:
            from studio import urlorder
            if attempt > 1 or not urlorder.repair():
                raise
            log(f"picture check: the download libraries clashed ({scrub(e)[:90]}) - repaired, asked again")
    try:
        sc, hd = r.status_code, r.headers
        flag = (hd.get("X-404-Redirect") or "").strip().lower() == "true"
        if sc == 200:
            body = r.content
            if flag:
                return "offline", None, None              # (a placeholder answered 200 - the 404 flag still says offline)
            if (hd.get("Content-Type") or "").lower().startswith("image/") and body:
                return "live", body, hd.get("ETag")
            return "error", "odd", None
        if sc == 304:
            return "live", None, etag
        if sc in (301, 302, 303, 307, 308):
            if flag or "404_preview" in (hd.get("Location") or ""):
                return "offline", None, None
            return "error", "odd", None
        if sc == 429:
            return "error", "429", _retry_after(hd.get("Retry-After"))
        if sc >= 500:
            return "error", "5xx", None
        return "error", "odd", None
    finally:
        r.close()


def _save_prev(login, body):
    p = D("prev", f"{prev_name(login)}.jpg")
    os.makedirs(D("prev"), exist_ok=True)
    tmp = jsonio.tmp_name(p)
    try:
        with open(tmp, "wb") as fh:
            fh.write(body)
        jsonio.replace(tmp, p)
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise


def _prune_prev(keep_logins, now):
    """prev/ keeps <= PREV_MAX pictures: the rows live now first; an ended row's picture goes PREV_KEEP_S after it ended (keep_logins:
    the row keys live now - a YouTube row's file is its prev_name)"""
    keep_logins = {prev_name(k) for k in keep_logins}
    d = D("prev")
    try:
        names = [n for n in os.listdir(d) if n.endswith(".jpg")]
    except OSError:
        return
    files = []
    for n in names:
        p = os.path.join(d, n)
        try:
            files.append((n[:-4] in keep_logins, os.path.getmtime(p), p))
        except OSError:
            pass
    files.sort(key=lambda x: (not x[0], -x[1]))
    for k, (live, mt, p) in enumerate(files):
        if k >= PREV_MAX or (not live and now - mt > PREV_KEEP_S):
            with contextlib.suppress(OSError):
                os.remove(p)


# ------------------------------------------------------------------------------------------------ title + game: the recorder's own call
def meta(login, sl=None):
    """streamlink's ONE metadata request for a row the picture says is live (studio.livesrc.meta_refresh) -> {"live": True | None,
    "id", "author", "category", "title"}; {} = an error outside the plugin's call. live None = a MISS, never "offline": streamlink
    answers a failed request (timeout, TLS, 429, 5xx) with the same all-None an offline channel gets"""
    from studio import livesrc as S
    _scrub_logs()                                         # (streamlink's own log lines in the page server: masked)
    try:
        m = S.meta_refresh(sl if sl is not None else S.session(), login)
    except Exception:                                     # noqa: BLE001
        return {}
    if not isinstance(m, dict) or not m:
        return {}
    out = {k: (str(m.get(k))[:200] if m.get(k) is not None else None) for k in ("id", "author", "category", "title")}
    out["live"] = True if out["id"] else None
    return out


# ------------------------------------------------------------------------------------------------ a YouTube row: its /live page
_HTTP_CODE = re.compile(r"\b([1-5]\d\d) (?:Client|Server) Error\b")


def _yt_err(e):
    """an error of the page read -> its code: "429" | "5xx" | "timeout" | "net" | "odd" (this row only: a 404 - no such channel -, any
    other 4xx)"""
    import requests
    if isinstance(e, requests.Timeout) or "timed out" in str(e).lower() or "timeout" in type(e).__name__.lower():
        return "timeout"
    m = _HTTP_CODE.search(str(e))
    if m:
        c = int(m.group(1))
        return "429" if c == 429 else "5xx" if c >= 500 else "odd"
    return "net"


def _yt_thumb(sess, vid):
    """the live picture YouTube's own pages show for a live video (one small GET, i.ytimg.com) -> jpeg bytes | None (never an error)"""
    try:
        r = sess.get(f"{yt_base() or YT_THUMB}/vi/{vid}/mqdefault_live.jpg", timeout=TIMEOUT, allow_redirects=False)
        try:
            if r.status_code == 200 and str(r.headers.get("Content-Type") or "").startswith("image/") and 0 < len(r.content) < 2_000_000:
                return r.content
        finally:
            r.close()
    except Exception:                                     # noqa: BLE001 - a row without its picture still counts
        pass
    return None


def yt_check(key, sess, sl=None, wait=YT_LOCK_WAIT_S):
    """ONE read of a YouTube channel's /live page as a logged-out viewer (+ its live picture when it is live) under the PC's YouTube
    lock -> ("live" | "offline" | "odd", info = livesrc.yt_live_info(page) {live, id, title, author, category, start}, picture |
    None) | ("error", "timeout" | "net" | "5xx" | "429" | "setup", retry_after | None). The page read is streamlink's own YouTube
    plugin's (_get_res: its answer to the consent wall, its User-Agent) - no player API, no chat, no login, no key. Raises
    studio.ytlock.Busy when another YouTube job keeps this PC's YouTube queue `wait` s (a footage download: Live now waits)"""
    from studio import livesrc as S
    from studio.ytlock import YtLock
    url = S.channel_url(key, "youtube")
    base = yt_base()
    if not base and not S.ready("youtube")[0]:
        return "error", "setup", None
    with YtLock(wait=wait):
        try:
            if base:                                      # (the tests' fake YouTube on 127.0.0.1)
                res = sess.get(base + url.split("youtube.com", 1)[1], timeout=TIMEOUT)
            else:
                _scrub_logs()
                plugin = S._yt_plugin()(sl if sl is not None else S.session(), url)
                res = plugin._get_res(url)
            code = res.status_code
            if code == 429:
                return "error", "429", _retry_after(res.headers.get("Retry-After"))
            if code >= 500:
                return "error", "5xx", None
            if code != 200:
                return "odd", {}, None
            info = S.yt_live_info(res.text)
        except Exception as e:                            # noqa: BLE001 - streamlink wraps every HTTP error in a PluginError
            c = _yt_err(e)
            return ("odd", {}, None) if c == "odd" else ("error", c, None)
        pic = _yt_thumb(sess, info["id"]) if info["live"] and info["id"] else None
    return ("live" if info["live"] else "offline" if info["live"] is False else "odd"), info, pic


# ------------------------------------------------------------------------------------------------ the chat: one anonymous connection, counts only
def chat_min_s():
    """the chat's "minute" in seconds (RONA_HUNT_MIN_S: tests only)"""
    return max(0.2, _env_f("RONA_HUNT_MIN_S", 60.0))


def _span_cov(spans, a, b):
    return any(s0 <= a and (s1 is None or s1 >= b) for s0, s1 in spans)


class HuntChat(LC.IrcClient):
    """ONE anonymous, read-only chat connection for the whole PC (the page server's hunter): `CAP REQ :twitch.tv/commands` only (no
    tags: no tag block on every line), `PASS SCHMOOPIIE` + `NICK justinfan<5 digits>` like the watcher, the same send() whitelist
    (it cannot post). want(logins) feeds the JOIN / PART pacer of _tick(): one JOIN or PART >= JOIN_GAP_S after the one before,
    <= JOINS_PER_WINDOW in any JOIN_WINDOW_S, <= MAX_JOINED rooms, one channel per JOIN; _welcome() (001, a RECONNECT's too) joins the
    wanted rooms again through the same pacer. COUNTS ONLY: a fast path on raw lines (" PRIVMSG #<chan> :") -> that room's count of
    this PC's arrival minute + a 64-bit keyed hash of the sender in a per-minute set (memory only) - no message text and no name is
    kept; bots (livechat.BOTS) and "!command" lines are not counted. A closed room - a NOTICE whose text says the channel "does not
    exist or has been suspended" / "has closed channel" (no tags = no msg-id) - is "gone": left, never joined again this session; the
    connection goes on. rates(login) -> {cpm, chatters, g, minutes, trend}"""
    CAPS = "twitch.tv/commands"

    def __init__(self, stop_ev=None):
        super().__init__("justinfan", lambda m, a: None, self._event, stop_ev)   # (a placeholder login: its room is never joined)
        self.min_s = chat_min_s()
        self.mlock = threading.Lock()
        self.wanted, self.joined, self.pending, self.retry, self.gone = [], {}, {}, {}, set()
        self.ops = collections.deque()
        self.last_op = 0.0
        self.ch = {}
        self.key = os.urandom(16)
        self.joins = self.parts = 0

    # ---- the rooms
    def want(self, logins):
        with self.mlock:
            self.wanted = [lg for lg in dict.fromkeys(logins) if LOGIN_RX.fullmatch(str(lg))]

    def rooms(self):
        with self.mlock:
            return sorted(self.joined)

    def _c(self, lg):
        c = self.ch.get(lg)
        if c is None:
            c = self.ch[lg] = {"open": {}, "hist": {}, "sets": {}, "spans": [], "closed": None, "t_join": None}
        return c

    def _span_close(self, lg, t):
        c = self.ch.get(lg)
        if c and c["spans"] and c["spans"][-1][1] is None:
            c["spans"][-1][1] = t

    def _welcome(self):
        with self.mlock:
            now = time.time()
            for lg in list(self.joined):
                self._span_close(lg, now)
            self.joined.clear()
            self.pending.clear()
        self._set("ok")                                   # (IrcClient sets "ok" only on its own room's JOIN echo: none here)

    def _event(self, kind, **k):
        if kind == "state" and k.get("state") != "ok":
            with self.mlock:
                t = k.get("since") or time.time()
                for lg in list(self.joined):
                    self._span_close(lg, t)

    def _tick(self, now):
        with self.mlock:
            self._close(now)
            if self.state != "ok" or self.sock is None:
                return
            for lg, t in list(self.pending.items()):
                if now - t > 20:                          # (a JOIN that got no echo: tried again in 5 min)
                    self.pending.pop(lg, None)
                    self.retry[lg] = now + 300
            if now - self.last_op < JOIN_GAP_S:
                return
            while self.ops and now - self.ops[0] >= JOIN_WINDOW_S:
                self.ops.popleft()
            if len(self.ops) >= JOINS_PER_WINDOW:
                return
            op = self._next_op(now)
            if not op:
                return
            kind, lg = op
            if kind == "PART":
                self.joined.pop(lg, None)
                self._span_close(lg, now)
                self.parts += 1
            else:
                self.pending[lg] = now
                self.joins += 1
            self.ops.append(now)
            self.last_op = now
        self.send(f"{kind} #{lg}")

    def _next_op(self, now):
        want = [lg for lg in self.wanted if lg not in self.gone and self.retry.get(lg, 0) <= now][:MAX_JOINED]
        ws = set(want)
        for lg in self.joined:
            if lg not in ws:
                return "PART", lg
        if len(self.joined) + len(self.pending) >= MAX_JOINED:
            return None
        for lg in want:
            if lg not in self.joined and lg not in self.pending:
                return "JOIN", lg
        return None

    # ---- the lines (counts only)
    def _handle(self, line, now):
        if not line:
            return None
        s = line
        if s[:1] == "@":                                  # (tags were never asked for - a server that sends them anyway)
            sp = s.find(" ")
            s = s[sp + 1:] if sp > 0 else ""
        if s[:1] == ":":
            i = s.find(" PRIVMSG #")
            if i > 0:
                j = s.find(" :", i + 10)
                chan = (s[i + 10:j] if j > 0 else s[i + 10:]).strip().lower()
                bang = s.find("!", 1, i)
                who = s[1:bang if bang > 0 else i].lower()
                self.rx_t.append(now)
                if j > 0 and who not in LC.BOTS and not s[j + 2:].lstrip().startswith("!"):
                    self._count(chan, who, now)
                return None
        p = LC.parse_line(s)
        c, prm = p["cmd"], p["params"]
        if c == "001":
            self._welcome()
            return None
        if c in ("JOIN", "PART"):
            if (p["prefix"] or "").split("!", 1)[0].lower() == self.nick and prm:
                lg = prm[0].lstrip("#").lower()
                with self.mlock:
                    if c == "JOIN" and lg in self.pending:
                        self.pending.pop(lg, None)
                        self.joined[lg] = now
                        cc = self._c(lg)
                        cc["spans"].append([now, None])
                        cc["spans"] = cc["spans"][-20:]
                        if cc["closed"] is None:
                            cc["closed"] = int(now // self.min_s) - 1
                        cc["t_join"] = now
            return None
        if c == "NOTICE":
            chan = prm[0].lstrip("#").lower() if prm and prm[0].startswith("#") else None
            txt = (prm[-1] if prm else "").lower()
            if chan and ("does not exist" in txt or "has been suspended" in txt or "has closed channel" in txt):
                with self.mlock:
                    self.gone.add(chan)
                    self.joined.pop(chan, None)
                    self.pending.pop(chan, None)
                    self._span_close(chan, now)
                log("chat: a room was closed or suspended - it is not joined again this session")
            return None                                   # (a NOTICE never ends this connection - the watcher's client ends)
        if c in ("ROOMSTATE", "USERNOTICE", "CLEARMSG", "CLEARCHAT", "USERSTATE", "HOSTTARGET", "353", "366"):
            return None
        return super()._handle(line, now)                 # PING / PONG / CAP NAK / RECONNECT

    def _count(self, chan, who, now):
        h = int.from_bytes(hashlib.blake2b(who.encode("utf-8", "replace"), digest_size=8, key=self.key).digest(), "big")
        m = int(now // self.min_s)
        with self.mlock:
            if chan not in self.joined:
                return
            c = self._c(chan)
            c["open"][m] = c["open"].get(m, 0) + 1
            c["sets"].setdefault(m, set()).add(h)

    def _close(self, now):
        """(under mlock) every minute that is over -> its count (None = the room was not joined for the whole minute)"""
        cur = int(now // self.min_s)
        for lg, c in self.ch.items():
            if c["closed"] is None or c["closed"] >= cur - 1:
                continue
            for m in range(max(c["closed"] + 1, cur - RING), cur):
                cov = _span_cov(c["spans"], m * self.min_s, (m + 1) * self.min_s)
                c["hist"][m] = c["open"].pop(m, 0) if cov else None
                if not cov:
                    c["sets"].pop(m, None)
            c["closed"] = cur - 1
            for d in (c["hist"], c["open"]):
                for m in [m for m in d if m < cur - RING]:
                    del d[m]
            for m in [m for m in c["sets"] if m < cur - 6]:
                del c["sets"][m]

    def rates(self, login, now=None):
        """-> {cpm: messages a minute (the mean of the last 5 whole minutes), chatters (distinct, those minutes), g (growth: (cpm + 2)
        / (the mean of minutes [-20, -10) once joined 20 min, [-15, -10) once 15 min) + 2), minutes (joined), trend up | down | flat |
        new (< 15 min)}"""
        now = now or time.time()
        with self.mlock:
            self._close(now)
            c = self.ch.get(login)
            out = {"cpm": None, "chatters": None, "g": None, "minutes": 0, "trend": "new"}
            if not c:
                return out
            cur = int(now // self.min_s)
            hist = c["hist"]
            vals = [hist[m] for m in range(cur - 5, cur) if hist.get(m) is not None]
            first, gap, m = None, 0, cur - 1
            while m >= cur - RING and m in hist:
                if hist[m] is None:
                    gap += 1
                    if gap > 3:
                        break
                else:
                    gap, first = 0, m
                m -= 1
            minutes = cur - first if first is not None else 0
            out["minutes"] = minutes
            if not vals:
                return out
            cpm = sum(vals) / len(vals)
            who = set()
            for mm in range(cur - 5, cur):
                if hist.get(mm) is not None:
                    who |= c["sets"].get(mm, set())
            out.update(cpm=round(cpm, 1), chatters=len(who))
            rng = range(cur - 20, cur - 10) if minutes >= 20 else range(cur - 15, cur - 10) if minutes >= 15 else None
            if rng is not None:
                tv = [hist[mm] for mm in rng if hist.get(mm) is not None]
                if tv:
                    g = (cpm + 2.0) / (sum(tv) / len(tv) + 2.0)
                    out["g"] = round(g, 2)
                    out["trend"] = "up" if g >= TREND_UP else "down" if g <= TREND_DOWN else "flat"
            return out

    def raw(self, login, now=None):
        """the console's short read (--chat N): the messages counted since this JOIN / the minutes since -> {cpm, chatters} - only
        the minutes from the JOIN's on (a ring loaded from state.json holds the page's earlier minutes: never divided by these)"""
        now = now or time.time()
        with self.mlock:
            c = self.ch.get(login)
            if not c or not c["t_join"]:
                return {"cpm": None, "chatters": None}
            m0 = int(c["t_join"] // self.min_s)
            n = sum(v for m, v in c["hist"].items() if m >= m0 and v) + sum(v for m, v in c["open"].items() if m >= m0)
            who = set().union(*(s for m, s in c["sets"].items() if m >= m0))
            mins = max(1e-6, (now - c["t_join"]) / self.min_s)
            return {"cpm": round(n / mins, 1), "chatters": len(who)}

    def export(self, login, now=None):
        """the count ring for state.json (counts only - never a hash, a name or a text)"""
        now = now or time.time()
        with self.mlock:
            self._close(now)
            c = self.ch.get(login)
            if not c or not c["hist"]:
                return None
            cur = int(now // self.min_s)
            t0 = cur - RING
            return {"ring": [c["hist"].get(m) for m in range(t0, cur)], "ring_t0": t0, "min_s": self.min_s}

    def load(self, login, ring):
        """a ring from state.json back (a studio restart: the growth goes on)"""
        if not isinstance(ring, dict) or ring.get("min_s") != self.min_s or not isinstance(ring.get("ring"), list):
            return False
        try:
            t0 = int(ring["ring_t0"])
        except (TypeError, ValueError, KeyError):
            return False
        vals = ring["ring"][-RING:]
        base = t0 + max(0, len(ring["ring"]) - RING)
        with self.mlock:
            c = self._c(login)
            for k, v in enumerate(vals):
                c["hist"][base + k] = int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            last = base + len(vals) - 1
            c["closed"] = last if c["closed"] is None else max(c["closed"], last)
        return True


# ------------------------------------------------------------------------------------------------ the trending score (no viewer counts)
_ANGLES = [re.compile(p, re.I) for p in (
    r"100 ?%|\b100 percent\b|\bcompletion(?:ist)?\b|\ball collectibles\b", r"\bfirst (?:time|hours?|day)\b", r"\bday (?:1|one)\b",
    r"\blaunch(?: day)?\b", r"\bblind\b", r"\bstory(?: mode)?\b", r"\bplaythrough\b", r"\bwalkthrough\b", r"\bfree roam\b",
    r"\bexplor(?:e|ing)\b", r"\bsecrets?\b", r"\bhidden\b", r"\bmap\b", r"\bcars?\b", r"\bpolice\b|\bcops\b", r"\bchases?\b",
    r"\bheists?\b", r"\bglitch(?:es)?\b", r"\bfunny\b", r"\bgta (?:5|v) vs\b|\bvs\.? gta (?:5|v)\b", r"\bcomparison\b")]
GTA5_RX = re.compile(r"grand theft auto v\b|^gta ?(?:5|v)\b", re.I)


def angle_words(title):
    """the HUNT_ANGLES words a title says (<= 3, in title order)"""
    hits = []
    for rx in _ANGLES:
        m = rx.search(title or "")
        if m:
            hits.append((m.start(), m.group(0)))
    return [w for _, w in sorted(hits)][:3]


def _ideas():
    try:
        from studio import livememory as LM
        return LM.ideas("gta6")
    except Exception:                                     # noqa: BLE001
        return []


def _pins():
    try:
        from studio import livememory as LM
        return LM.settings().get("pins") or []
    except Exception:                                     # noqa: BLE001
        return []


def fit(title, ideas=None, pins=None):
    """how well a title fits the member's video ideas -> (I 0-1, "idea" | "angle" | None, the idea's title | the angle words):
    I = the HIGHER of two matches - the idea match = the best livememory.said_score over the ideas (0-4: score / 4, + 0.25 for the
    member's own idea - a lab card, a script or a pinned idea; ties: their own idea first, then the ideas' order) and the angle
    match = 0.5 when a HUNT_ANGLE word hits. The angle wins only when it is higher, a tie goes to the idea (2026-11-17, the hunter
    verifier: a weak idea match - one word of an idea, 0.25 - scored below an angle-only title and hid its chip: "GTA 6 story mode
    playthrough" = Lucia + Jason's "story" 0.25, no chip; now 0.5 + "title: story mode, playthrough")"""
    t = str(title or "")
    if not t.strip():
        return 0.0, None, None
    from studio import livememory as LM
    ideas = _ideas() if ideas is None else ideas
    pins = set(_pins() if pins is None else pins)
    best, bi, bown = 0, None, False
    for i in ideas:
        try:
            sc = LM.said_score(i, t)[0]
        except Exception:                                 # noqa: BLE001
            continue
        own = i.get("source") in ("lab", "script") or i.get("key") in pins
        if sc > best or (sc and sc == best and own and not bown):
            best, bi, bown = sc, i, own
    idea_i = min(1.0, best / 4.0 + OWN_BONUS * bown) if best > 0 else 0.0
    words = angle_words(t)
    if words and ANGLE_I > idea_i:
        return ANGLE_I, "angle", words
    if best > 0:
        return idea_i, "idea", bi.get("title")
    return 0.0, None, None


def game_fit(title, category, launched=None):
    """-> (M 0-1, why | None). launched = the GTA 6 mode = gtacue.gates_open(), the tools' gates (2026-11-17 14:45 UTC, the owner:
    "unlock it now that way we can catch bugs instead of waiting the next day" - open before the game is out, with the watcher's
    Start and the clip memory; never launched(), the member's LOCAL date); the callers read it once a round (_launch). Open: 1 = the
    category is GTA VI, 0.5 = no category read but the title names GTA 6, 0 otherwise - and 0 when gtacue.gta6_check refuses the
    title (a leak, RP, a mod, another game). Before it: 1 = Grand Theft Auto V (the rehearsal), 0.5 = GTA VI (talk streams); no
    category read: the title instead, at half; a leak in the title: 0"""
    from studio import gtacue as GC
    t, c = str(title or ""), str(category or "")
    if launched is None:
        launched = GC.gates_open()
    if launched:
        if c:
            if not GC.SIX_TITLE_RX.search(c):
                return 0.0, f"category: {c}"
            m = 1.0
        else:
            m = 0.5 if GC.SIX_TITLE_RX.search(t) else 0.0
        if m and t:
            r = GC.gta6_check(t)
            if r:
                return 0.0, r[1]
        return m, None
    if t and GC.LEAK_RX.search(t):
        return 0.0, "a leak is never used"
    if c:
        return (1.0, None) if GTA5_RX.search(c) else (0.5, None) if GC.SIX_TITLE_RX.search(c) else (0.0, f"category: {c}")
    if re.search(r"(?<![a-z])(?:gta|grand theft auto)\s*(?:5|v|five)(?![a-z0-9])", t, re.I):
        return 0.5, None
    return (0.25, None) if GC.SIX_TITLE_RX.search(t) else (0.0, None)


def score(row, ctx, st, now, ideas=None, pins=None, launched=None):
    """the trending score of ONE live row (pure: the 4.3 formula of the design) -> (score 0-100 | None while farming, chips <= 3,
    gate | None, parts). GTA card: 30 C + 15 U + 15 R + 15 I + 10 M + 10 F + 5 L + A + P; the Clipping Farm: 40 C + 20 U + 20 R +
    10 F + 10 L + A + P. C = chat speed (600 a minute = full), U = distinct chatters (1,500 = full), R = growth (doubling = full), I =
    the title (fit(): the higher of its video-idea match and its angle words), M = the game (game_fit(): the tools' gates), F = a
    fresh start, L = the language, A = +5 allows clipping, P = +5 farmed >= 3 h ago / -10 < 3 h.
    gate: "stance" (does not allow clipping), "game" (GTA card + GTA 6 only + M 0 from a title / category read - not read yet = not
    folded), "lang" (Only this language), "allows" (Only
    streamers who allow clipping)"""
    cpm, chat_n, g = float(row.get("cpm") or 0), float(row.get("chatters") or 0), row.get("growth")
    C = min(1.0, math.log10(1 + cpm) / math.log10(1 + CPM_FULL)) if cpm > 0 else 0.0
    U = min(1.0, math.log10(1 + chat_n) / math.log10(1 + CHATTERS_FULL)) if chat_n > 0 else 0.0
    R = min(1.0, max(0.0, float(g) - 1.0)) if g is not None else 0.0
    if ctx == "gta6":
        I, ik, iv = fit(row.get("title"), ideas, pins)
    else:
        I, ik, iv = 0.0, None, None
    M, why = game_fit(row.get("title"), row.get("category"), launched)
    since = row.get("since")
    mins = (now - float(since)) / 60.0 if since else None
    seen = bool(row.get("start_seen")) and mins is not None
    F = 1.0 if seen and mins <= 90 else 0.6 if seen and mins <= 240 else 0.3
    lang, my = row.get("lang"), (st or {}).get("lang") or "en"
    L = 0.5 if lang in (None, "", "unknown") else (1.0 if lang == my else 0.0)
    A = A_BONUS if row.get("stance") == "allows" else 0
    fl = row.get("farmed_last")
    P = 0 if not fl else (P_PLUS if now - float(fl) >= FARM_RECENT_S else P_MINUS)
    parts = {"C": C, "U": U, "R": R, "I": I, "M": M, "F": F, "L": L, "A": A, "P": P, "why": why}
    gate = None
    if row.get("stance") == "no":
        gate = "stance"
    elif ctx == "gta6" and (st or {}).get("gta_only", True) and M == 0 and (row.get("category") or row.get("title")):
        gate = "game"                                     # (a game not read yet is unknown, never "another game")
    elif (st or {}).get("my_lang_only") and L < 1:
        gate = "lang"
    elif (st or {}).get("allows_only") and row.get("stance") != "allows":
        gate = "allows"
    if row.get("farming"):
        return None, [], gate, parts
    w = W_GTA if ctx == "gta6" else W_CLIP
    wc, wu = w["C"], w["U"]
    if row.get("site") == "youtube":                      # (YouTube's chat batch has no chatter count: its weight goes to the chat
        wc, wu = wc + wu, 0                               #  speed - a YouTube row ranks on the same 100 as a Twitch row)
    s = wc * C + wu * U + w["R"] * R + w.get("I", 0) * I + w.get("M", 0) * M + w["F"] * F + w["L"] * L + A + P
    sc = int(math.floor(max(0.0, min(100.0, s)) + 0.5))
    chips = []
    if ik == "idea" and I >= 0.5:
        chips.append({"k": "idea", "idea": iv})
    if ik == "angle":
        chips.append({"k": "angle", "words": iv})
    if R >= 0.3:
        chips.append({"k": "rising", "x": round(float(g), 1)})
    if F == 1.0:
        chips.append({"k": "fresh", "since": since})
    if C >= 0.8:
        chips.append({"k": "chat"})
    if U >= 0.8:
        chips.append({"k": "crowd"})
    if L == 1.0 and my != "en":
        chips.append({"k": "lang", "lang": lang})
    if P > 0:
        chips.append({"k": "farmed"})
    if A > 0:
        chips.append({"k": "allows"})
    return sc, chips[:3], gate, parts


def pre_score(row, ctx, st, now, ideas=None, pins=None, launched=None):
    """who gets one of the MAX_JOINED chat rooms: the same score without the chat parts (C = U = R = 0)"""
    r = dict(row, cpm=0, chatters=0, growth=None, farming=None)
    return score(r, ctx, st, now, ideas, pins, launched)[0] or 0


# ------------------------------------------------------------------------------------------------ the hunter
def _new_row():
    """a row's state (state.json). A YouTube row uses its own: stream_id = the live video's id, yt_skip = the time its odd answers
    pause it until, yt_cpm / yt_cpm0 / yt_g = its last two chat batches' messages a minute + their ratio, yt_chat_at / _k / _until =
    when its chat was read, its misses in a row and their back-off"""
    return {"live": None, "since": None, "start_seen": False, "checked": 0, "checked_round": -99, "off_votes": 0, "etag": None,
            "prev_at": 0, "odd": 0, "skip_until": -1, "meta_at": 0, "meta_k": 0, "meta_until": 0, "meta_new": False, "stream_id": None,
            "title": None, "category": None, "author": None, "ended_at": None, "seen": None, "confirm": False, "err": None,
            "pic_h": None, "turned": None, "yt_skip": 0, "yt_cpm": None, "yt_cpm0": None, "yt_g": None, "yt_chat_at": 0,
            "yt_chat_k": 0, "yt_chat_until": 0}


ROW_KEYS = tuple(_new_row())
CHAT_STATES, TRENDS = ("ok", "measuring", "off", "gone"), ("up", "down", "flat", "new")


def _pic_hash(body):
    return hashlib.sha1(body).hexdigest()[:24] if body else None


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0 else None


def _rates_in(v):
    """a row's chat numbers from state.json (counts only - never a name or a text) -> {chat, cpm, chatters, g, trend} | None"""
    if not isinstance(v, dict) or v.get("chat") not in CHAT_STATES:
        return None
    n = _num(v.get("chatters"))
    return {"chat": v["chat"], "cpm": _num(v.get("cpm")), "chatters": int(n) if n is not None else None, "g": _num(v.get("g")),
            "trend": v.get("trend") if v.get("trend") in TRENDS else "new"}


def _alive(pid):
    try:
        from studio.joblock import _alive as a
        return bool(pid) and a(int(pid))
    except Exception:                                     # noqa: BLE001
        return False


def page_runs(now=None):
    """the page server's hunter runs right now (beat.json fresh, its process alive, not this one) -> its beat | None"""
    b = _rj(D("beat.json"), {}) or {}
    now = now or time.time()
    if b.get("on") and now - float(b.get("t") or 0) < BEAT_FRESH_S and b.get("pid") != os.getpid() and _alive(b.get("pid")):
        return b
    return None


class Hunter:
    """one per process (the page server's: hunter()); mode "page" (a round every ROUND_S while heartbeats come) or "oneshot" (the
    console's single round)"""

    def __init__(self, mode="page"):
        self.mode = mode
        self.lock = threading.RLock()
        self.rows = {}
        self.seen_at, self.ctxs = 0.0, {}
        self.th = None
        self.stop_ev, self.now_ev = threading.Event(), threading.Event()
        self.fast = False                                 # Check now during a round: its rest goes at the first round's gap
        self.check_at = 0.0
        self.rounds, self.round_at, self.next_at, self.round_end = 0, 0.0, 0.0, 0.0
        self.first_round = False
        self.in_round = False
        self.cdn = {"state": "ok", "until": 0.0, "k": 0}
        self.meta_st = {"state": "ok", "until": 0.0, "fails": 0}
        self.meta_t = collections.deque()
        self.sess, self.sl = None, None
        self.restored = False
        self.list_n, self.checked_n = 0, 0
        self.beat_at = 0.0
        self.writes = mode == "page" or not page_runs()
        self.chat, self.chat_th = None, None
        self.rings = {}                                   # login -> its count ring from state.json, until the chat takes it
        self.short = {}                                   # the console's --chat N: login -> {cpm, chatters}
        self.stored, self.stored_at = {}, 0.0             # login -> the chat numbers of the last snapshot (state.json "rates")
        self.chat_saved = None                            # the page's chat {state, joined} from state.json (the console's view)
        self.ranked_out = set()                           # live rows left out of the chat: the MAX_JOINED rooms were full
        self.ph = {}                                      # placeholder picture hash -> when it was found (risk 2 of the design)
        self.run_at = 0.0                                 # this run's start: a row checked before it is "stale" (greyed)
        self.fail = None                                  # the last round could not check: {"at", "why"} (the view: never "nobody is live")
        self.yt_th, self.sl_yt, self.yt_http = None, None, None   # YouTube rows: their own thread, streamlink + requests sessions
        self.ytb = {"state": "ok", "until": 0.0, "k": 0}  # YouTube reads: ok | busy (another YouTube job) | backoff | setup
        self.yt_last, self.yt_due_at = 0.0, 0.0           # the last YouTube read's start; Check now: every row checked before it is due
        self.yt_pass = {"at": 0.0, "n": 0}                # one log line per YouTube pass over the list

    # ---- state.json
    def restore(self):
        """since / start_seen / etags / back-offs / the chat's count rings + its last numbers / the placeholder pictures from
        state.json. The round counter ALWAYS comes back (every row's checked_round / skip_until counts in it - reset alone, the
        rotation would skip the rest of a long list for as many rounds as the last session ran). A state older than FRESH_S keeps
        no live state (a stream may have ended and started again meanwhile) and gives the odd rows a fresh start"""
        st = _rj(D("state.json"), {}) or {}
        st = st if isinstance(st, dict) else {}
        now = time.time()
        fresh = now - (_num(st.get("round_at")) or 0) < FRESH_S
        with self.lock:
            for lg, r in (st.get("rows") or {}).items() if isinstance(st.get("rows"), dict) else ():
                if not key_ok(lg) or not isinstance(r, dict):
                    continue
                x = _new_row()
                x.update({k: r.get(k) for k in ROW_KEYS if k in r})
                if not fresh:
                    x.update(live=None, since=None, start_seen=False, off_votes=0, stream_id=None, title=None, category=None,
                             meta_at=0, meta_until=0, meta_k=0, confirm=False, odd=0, skip_until=-1, turned=None, yt_skip=0,
                             yt_cpm=None, yt_cpm0=None, yt_g=None, yt_chat_at=0, yt_chat_k=0, yt_chat_until=0)
                else:
                    if isinstance(r.get("ring"), dict):
                        self.rings[lg] = r["ring"]
                    rt = _rates_in(r.get("rates"))
                    if rt:
                        self.stored[lg] = rt
                self.rows[lg] = x
            cdn_ = st.get("cdn") if isinstance(st.get("cdn"), dict) else {}
            if float(cdn_.get("until") or 0) > now:
                self.cdn = {"state": "backoff", "until": float(cdn_["until"]), "k": int(cdn_.get("k") or 1)}
            yb = st.get("yt") if isinstance(st.get("yt"), dict) else {}
            if float(_num(yb.get("until")) or 0) > now:   # (YouTube's own pause survives a restart: never a burst after a 429)
                self.ytb = {"state": yb.get("state") if yb.get("state") in ("busy", "backoff") else "backoff",
                            "until": float(yb["until"]), "k": int(_num(yb.get("k")) or 1)}
            m = st.get("meta") if isinstance(st.get("meta"), dict) else {}
            if float(m.get("until") or 0) > now:
                self.meta_st = {"state": "paused", "until": float(m["until"]), "fails": 0}
            elif m.get("state") == "setup":
                self.meta_st["state"] = "setup"          # (the next title call checks streamlink again)
            ph = st.get("ph") if isinstance(st.get("ph"), dict) else {}
            ph = {h: float(t) for h, t in ph.items() if re.fullmatch(r"[0-9a-f]{16,64}", str(h)) and _num(t) and now - t < PH_DAYS * 86400}
            self.ph = dict(sorted(ph.items(), key=lambda kv: kv[1])[-PH_KEEP:])
            self.rounds = int(_num(st.get("rounds")) or 0)
            self.round_at = _num(st.get("round_at")) or 0.0
            self.round_end = _num(st.get("round_end")) or 0.0
            self.next_at = (_num(st.get("next_at")) or 0.0) if fresh else 0.0
            self.run_at = (_num(st.get("run_at")) or 0.0) if fresh else 0.0
            self.stored_at = (_num(st.get("stored_at")) or 0.0) if fresh else 0.0
            self.chat_saved = st.get("chat") if fresh and isinstance(st.get("chat"), dict) else None
            self.list_n, self.checked_n = int(_num(st.get("list_n")) or 0), int(_num(st.get("checked_n")) or 0)
            f = st.get("fail") if fresh and isinstance(st.get("fail"), dict) else None
            self.fail = {"at": _num(f.get("at")) or now, "why": scrub(str(f.get("why") or "?"))[:160]} if f else None
            self.restored = True
        return st

    def _state(self):
        self._snap()
        with self.lock:
            rows = {lg: {k: r.get(k) for k in ROW_KEYS} for lg, r in self.rows.items()}
            rings, stored = dict(self.rings), dict(self.stored)
        c = self.chat
        if c is not None:
            for lg in list(c.ch):
                x = c.export(lg)
                if x:
                    rings[lg] = x
        for lg, x in rings.items():
            if lg in rows:
                rows[lg]["ring"] = x
        for lg, x in stored.items():
            if lg in rows:
                rows[lg]["rates"] = x                     # (counts only: what the page shows - the console shows the same)
        with self.lock:
            return {"v": 1, "mode": self.mode, "round_at": round(self.round_at, 1), "next_at": round(self.next_at, 1),
                    "round_end": round(self.round_end, 1), "run_at": round(self.run_at, 1), "rounds": self.rounds,
                    "cdn": dict(self.cdn), "meta": dict(self.meta_st), "yt": dict(self.ytb), "list_n": self.list_n,
                    "checked_n": self.checked_n,
                    "chat": {"state": c.state if c is not None else "off", "joined": len(c.rooms()) if c is not None else 0},
                    "stored_at": round(self.stored_at, 1), "ph": dict(self.ph), "fail": dict(self.fail) if self.fail else None,
                    "rows": rows}

    def write_state(self):
        if not self.writes:
            return
        try:
            jsonio.write_json(D("state.json"), self._state())
        except OSError as e:
            log(f"state.json not written: {scrub(e)}")

    def write_beat(self, on=True, force=False):
        now = time.time()
        if not self.writes or (not force and now - self.beat_at < BEAT_S):
            return
        self.beat_at = now
        ctx = max(self.ctxs, key=self.ctxs.get) if self.ctxs else None
        try:
            jsonio.write_json(D("beat.json"), {"pid": os.getpid(), "t": round(now, 1), "mode": self.mode, "ctx": ctx, "on": bool(on)})
        except OSError:
            pass

    # ---- the page's heartbeat + the round thread
    def running(self):
        th = self.th
        return bool(th and th.is_alive())

    def beat(self, ctx="gta6"):
        """a displayed Live now block's heartbeat (POST /api/livehunt/on): starts the round thread when it is not running"""
        with self.lock:
            now = time.time()
            self.seen_at = now
            self.ctxs[ctx if ctx in ("gta6", "clip") else "gta6"] = now
            if not self.running():
                _scrub_logs()                             # (the page server: every log record of its process masked from here on)
                if not self.restored:
                    self.restore()
                self.stop_ev.clear()
                self.first_round = True
                self.next_at = 0.0
                self.run_at = now                         # (a row checked before this run shows greyed until it is checked again)
                self.th = threading.Thread(target=self._loop, daemon=True, name="livehunt-round")
                self.th.start()
                log(f"start ({self.mode}, {ctx})")
            self._yt_start()                              # (YouTube rows: their own thread, while YouTube Live is unlocked)
        return True

    def check_now(self):
        """Check now (at most once per CHECK_NOW_S) -> (True, None) | (False, "too_soon")"""
        with self.lock:
            now = time.time()
            if now - self.check_at < CHECK_NOW_S:
                return False, "too_soon"
            self.check_at = now
            self.yt_due_at = now                          # (YouTube rows: every row checked before now is due again)
            if self.in_round:
                self.fast = True
            else:
                self.now_ev.set()
        return True, None

    def _idle(self, now=None):
        return (now or time.time()) - self.seen_at >= idle_s()

    def _loop(self):
        """rounds while heartbeats come; idle -> the chat closes, state + beat written, the thread ends - unless a heartbeat came
        meanwhile (decided under the lock beat() takes: a heartbeat is never lost between the two)"""
        me = threading.current_thread()
        try:
            _trust()
            while True:
                while not self.stop_ev.is_set() and not self._idle():
                    now = time.time()
                    if self.now_ev.is_set() or now >= self.next_at:
                        first = self.first_round or self.now_ev.is_set()
                        self.now_ev.clear()
                        try:
                            self._round(first)
                        except Exception as e:            # noqa: BLE001 - one bad round never ends the hunter
                            log(f"round failed: {type(e).__name__}: {scrub(e)}")
                            self.next_at = time.time() + round_s()
                            self._failed(e)               # (the page: "the last check failed - next try at", never "nobody is live")
                        self.first_round = False
                    self.write_beat()
                    self.stop_ev.wait(min(1.0, max(0.05, idle_s() / 10)))
                self._idle_stop()
                with self.lock:
                    if self.stop_ev.is_set() or self._idle():
                        if self.th is me:
                            self.th = None
                        return
                    self.first_round, self.next_at, self.run_at = True, 0.0, time.time()
                log("a heartbeat came while the hunter stopped - it goes on")
        except BaseException:
            with self.lock:
                if self.th is me:
                    self.th = None
            raise

    def _failed(self, e):
        """a round that raised: the view says the last check failed and when it tries again (next_at / the host's pause) - never
        "Nobody on your list is live right now"; every row keeps its last known state. _round sets the same flag when every picture
        check of a round failed, and clears it with one real answer"""
        with self.lock:
            self.fail = {"at": round(time.time(), 1), "why": scrub(f"{type(e).__name__}: {e}")[:160]}
        try:
            self.write_state()
        except Exception:                                 # noqa: BLE001 - the flag stays for the page's view; never ends the hunter
            pass

    def _idle_stop(self):
        self._stop_extra()
        self.write_state()
        self.write_beat(on=False, force=True)
        log("idle: no Live now block on screen - no request until the page shows it again")

    def _stop_extra(self):
        self._stop_chat()

    # ---- the chat
    def _pre_ctx(self):
        """the context whose pre-score picks the chat rooms: the GTA card while it is on screen, else the Stream tab"""
        g = self.ctxs.get("gta6")
        return "gta6" if g is not None and time.time() - g < idle_s() or "clip" not in self.ctxs else "clip"

    def _chat_on(self):
        return self.chat is not None and self.chat_th is not None and self.chat_th.is_alive()

    def _start_chat(self):
        if self._chat_on():
            return self.chat
        c = HuntChat()
        for lg, ring in list(self.rings.items()):
            c.load(lg, ring)
        self.chat = c
        self.chat_th = threading.Thread(target=self._chat_run, args=(c,), daemon=True, name="livehunt-chat")
        self.chat_th.start()
        log("chat: one anonymous read-only connection (counts only)")
        return c

    def _chat_run(self, c):
        try:
            _trust()
            c.run()
        except Exception as e:                            # noqa: BLE001
            log(f"chat stopped: {type(e).__name__} {scrub(e)}")

    def _stop_chat(self):
        c, th = self.chat, self.chat_th
        if c is not None:
            self._snap()                                  # (its last numbers stay for state.json: the console's view, a reopen)
            for lg in list(c.ch):
                x = c.export(lg)
                if x:
                    self.rings[lg] = x
            c.stop()
        if th is not None and th.is_alive() and th is not threading.current_thread():
            th.join(5)
        self.chat, self.chat_th = None, None

    def _score_in(self, ro, r, rates=None):
        x = {"title": r.get("title"), "category": r.get("category"), "since": r.get("since"), "start_seen": r.get("start_seen"),
             "lang": ro.get("lang") or "unknown", "stance": ro.get("stance"), "farmed_last": ro.get("farmed_last"),
             "farming": ro.get("farming"), "site": ro.get("site") or "twitch"}
        if rates:
            x.update(cpm=rates.get("cpm"), chatters=rates.get("chatters"), growth=rates.get("g"))
        return x

    def stop(self):
        self.stop_ev.set()
        for th in (self.th, self.yt_th):
            if th and th.is_alive() and th is not threading.current_thread():
                th.join(10)

    # ---- one round
    def _pick(self, ros):
        """<= CHECK_MAX rows: the rows not checked for DUE_ROUNDS rounds first (every row within 4 rounds), then the rows live last
        round, your own, farmed, the shared list in file order; hidden rows never, farmed-now rows never (their watch knows); Twitch
        rows only (a YouTube row: the YouTube thread - _yt_step)"""
        rnd = self.rounds
        cands = [r for r in ros if not r["hidden"] and not r.get("farming") and r.get("site", "twitch") == "twitch"]
        with self.lock:
            st = {r["login"]: self.rows.get(r["login"]) or _new_row() for r in cands}
        cands = [r for r in cands if st[r["login"]]["skip_until"] <= rnd]
        rank = {"mine": 1, "farmed": 2, "seed": 3}

        def prio(r):
            s = st[r["login"]]
            return (0 if s["live"] else rank.get(r["source"], 3), r["order"])
        due = sorted((r for r in cands if rnd - st[r["login"]]["checked_round"] >= DUE_ROUNDS),
                     key=lambda r: (st[r["login"]]["checked_round"], prio(r)))
        rest = sorted((r for r in cands if rnd - st[r["login"]]["checked_round"] < DUE_ROUNDS), key=prio)
        return [r["login"] for r in (due + rest)[:CHECK_MAX]]

    def _sess(self):
        if self.sess is None:
            self.sess = http_session()
        return self.sess

    def _wait(self, s):
        """the gap between two checks (up to ROUND_S / n: 150 s for 2 rows); beat.json stays fresh meanwhile (BEAT_S) - else the
        console takes a running page hunter for a stopped one and checks (and opens a chat) a second time; False when the hunter
        stops / idles meanwhile (no request then)"""
        end = time.time() + s
        while True:
            left = end - time.time()
            if self.stop_ev.is_set() or (self.th is threading.current_thread() and self._idle()):   # (a round run by hand: no idle)
                return False
            if left <= 0:
                return True
            self.write_beat()
            self.stop_ev.wait(min(left, 0.5))

    def _round(self, first=False):
        t0 = time.time()
        with self.lock:
            self.in_round, self.fast = True, False
            self.round_at, self.next_at = t0, t0 + round_s()
        try:
            ros = roster()
            by = {r["login"]: r for r in ros}
            pick = self._pick(ros)
            self.list_n, self.checked_n = len(ros), 0
            n = len(pick)
            g_first, g_min = gaps()
            gap = g_first if first else max(g_min, round_s() / max(1, n))
            stat = collections.Counter()
            was_live = {lg for lg, r in self.rows.items() if r.get("live")}
            host_err = None
            for k, login in enumerate(pick):
                if k and not self._wait(g_first if self.fast else gap):
                    break
                now = time.time()
                if self.cdn["until"] > now:
                    break                                 # (the host backs off: no request during the pause - rows keep their state)
                with self.lock:
                    etag = (self.rows.get(login) or {}).get("etag")
                res = picture(self._sess(), login, etag)
                self.checked_n += 1
                if res[0] == "error" and res[1] in ("timeout", "net", "5xx", "429"):
                    stat[f"error:{res[1]}"] += 1
                    host_err = res
                    self._cdn_fail(res[1], res[2])
                    with self.lock:
                        r = self.rows.setdefault(login, _new_row())
                        r["err"] = res[1]
                    break
                pic_h = None
                if res[0] == "live":
                    res, pic_h = self._placeholder(login, res, now)
                stat[res[0] if res[0] != "error" else f"error:{res[1]}"] += 1
                self._apply(login, res, now, pic_h)
                self.write_beat()                         # (before the title call too: a slow one never looks like a stopped hunter)
                self._meta_step()
                self.write_beat()
            now = time.time()
            if host_err is None and self.checked_n and self.cdn["until"] <= now:
                self.cdn = {"state": "ok", "until": 0.0, "k": 0}    # (a clean round resets the back-off)
            good = stat.get("live", 0) + stat.get("offline", 0)
            errs = sorted({k.split(":", 1)[1] for k in stat if k.startswith("error:")})
            with self.lock:                               # (state.json gets it with the round's own write below)
                if errs and not good:                     # every check of this round failed: the view says so (rows kept as they were)
                    self.fail = {"at": round(now, 1), "why": f"every picture check failed ({', '.join(errs)})"}
                elif good or not pick:                    # (no check at all - the host's pause, a stop: the flag stays as it was)
                    self.fail = None
            self._after_round(by, stat, was_live, now)
            self.rounds += 1
        finally:
            with self.lock:
                self.in_round = False
                self.round_end = time.time()
        self.write_state()

    def _cdn_fail(self, code, retry_after=None):
        k = int(self.cdn.get("k") or 0)
        if code == "429":
            wait = max(CDN_429_S, float(retry_after or 0))
        else:
            wait = CDN_BACKOFF[min(k, len(CDN_BACKOFF) - 1)] * random.uniform(0.8, 1.2)
        until = time.time() + wait
        self.cdn = {"state": "backoff", "until": until, "k": k + 1}
        log(f"cdn: {code} -> picture checks paused {wait / 60:.0f} min (until {_hm(until)})")

    def _apply(self, login, res, now, pic_h=None):
        kind = res[0]
        with self.lock:
            r = self.rows.setdefault(login, _new_row())
            r["checked"], r["checked_round"], r["err"] = now, self.rounds, None
            if kind == "live":
                r["odd"] = 0
                if r["live"] is not True:
                    r["start_seen"] = r["live"] is False   # (the check before said offline: the start is known within a round)
                    r["since"] = now
                    r.update(meta_new=True, stream_id=None, title=None, category=None, meta_until=0, meta_k=0,
                             turned=[pic_h, r.get("seen")] if pic_h else None)   # (the picture that made it live: _unlive)
                    self.stored.pop(login, None)          # (an earlier broadcast's chat numbers never show)
                r["live"], r["off_votes"], r["ended_at"], r["seen"] = True, 0, None, now
                if pic_h:
                    r["pic_h"] = pic_h
                if res[1]:
                    try:
                        _save_prev(login, res[1])
                        r["prev_at"] = int(now)
                    except OSError as e:
                        log(f"picture of a row not saved: {scrub(e)}")
                if res[2]:
                    r["etag"] = res[2]
            elif kind == "offline":
                r["odd"], r["etag"] = 0, None
                if r["live"] is True:
                    r["off_votes"] += 1
                    if r["off_votes"] >= 2:               # (the PICTURE offline twice in a row: ended - never the title call)
                        r.update(live=False, ended_at=now, confirm=False, turned=None)
                        self.stored.pop(login, None)
                else:
                    r["live"] = False
            else:
                r["odd"] += 1
                r["err"] = "odd"
                if r["live"] is not True:
                    r["live"] = None
                if r["odd"] >= ODD_SKIP:
                    r["skip_until"] = self.rounds + ODD_SKIP

    def _placeholder(self, login, res, now):
        """risk 2 of the design - Twitch could answer an offline channel with a placeholder picture and a plain 200: a real preview
        is a frame of THAT stream, so the same bytes for two different logins = a placeholder -> offline for both (a row it made live
        goes back), and its hash is remembered (state.json: later one login is enough) -> (the answer to apply, the picture's hash)"""
        with self.lock:
            r = self.rows.get(login) or {}
            h = _pic_hash(res[1]) if res[1] else r.get("pic_h")         # (a 304: the picture this row has already)
            if not h:
                return res, None
            if h in self.ph:
                return ("offline", None, None), None
            twins = [lg for lg, x in self.rows.items() if lg != login and x.get("pic_h") == h]
            if not twins:
                return res, h
            self.ph[h] = now
            for k in sorted(self.ph, key=self.ph.get)[:-PH_KEEP]:
                del self.ph[k]
            for lg in twins:
                self._unlive(lg, h, now)
        log(f"pictures: {len(twins) + 1} streamers answered the same picture - a placeholder, not a live frame: counted as offline")
        return ("offline", None, None), None

    def _unlive(self, lg, h, now):
        """(under the lock) a row whose last picture turned out to be the placeholder: a row that picture made live goes back
        (offline, not seen live because of it); a row live before it (real frames) gets one offline vote - twice ends it, as always"""
        r = self.rows[lg]
        tr = r.get("turned") if isinstance(r.get("turned"), list) else None
        r.update(etag=None, pic_h=None)
        if r.get("live") is not True:
            return
        if tr and tr[0] == h:
            r.update(live=False, seen=tr[1] if len(tr) > 1 else None, since=None, start_seen=False, off_votes=0, ended_at=None,
                     meta_new=False, stream_id=None, title=None, category=None, meta_until=0, meta_k=0, confirm=False, prev_at=0,
                     turned=None)
            self.stored.pop(lg, None)
        else:
            r["off_votes"] = int(r.get("off_votes") or 0) + 1
            if r["off_votes"] >= 2:
                r.update(live=False, ended_at=now, confirm=False, turned=None)
                self.stored.pop(lg, None)

    def _waiting(self, r):
        """a row a suspect round made live (risk 2 of the design) whose stream id has not come back yet: shown greyed, no chat room.
        Without streamlink (titles need the setup) nothing could ever confirm it - it counts like the others then"""
        return bool(r.get("confirm")) and self.meta_st.get("state") != "setup"

    def _after_round(self, by, stat, was_live, now):
        with self.lock:
            live = [lg for lg, r in self.rows.items() if r.get("live") and lg in by]
            new = [lg for lg in live if lg not in was_live and not is_yt(lg)]
            # risk 2 of the design (a CDN that answers 200 for everyone): the share of the rows THIS round checked that were not live
            # before - never all the list's live rows against one round's checks (a list over CHECK_MAX checks its live rows first:
            # 70 of 120 live was "suspect" every round, its new rows greyed and kept out of the chat). Twitch's pictures only: a
            # YouTube row is live by its own page (its video id comes with it)
            cand = [lg for lg in by if lg not in was_live and not by[lg].get("farming") and not is_yt(lg)
                    and (self.rows.get(lg) or {}).get("checked_round") == self.rounds]
            if len(cand) >= SUSPECT_N and len(new) > SUSPECT_SHARE * len(cand):
                for lg in new:
                    if not self.rows[lg].get("stream_id"):  # (its stream id came back in this round: confirmed already)
                        self.rows[lg]["confirm"] = True
                log(f"round {self.rounds}: {len(new)} of the {len(cand)} rows that were not live look live now - suspect, each needs "
                    f"a stream id first")
            for lg, r in list(self.rows.items()):
                if lg not in by and r.get("live") and not (by.get(lg) or {}).get("farming"):
                    r["live"] = None                      # (no longer on the list: never shown)
        _prune_prev(set(live), now)
        self._extra_round(by, now)
        ended = len([lg for lg in was_live if not is_yt(lg) and not (self.rows.get(lg) or {}).get("live")])
        log(f"round {self.rounds} ({self.mode}): {self.list_n} listed, {self.checked_n} checked in {now - self.round_at:.0f} s, live "
            f"{len([lg for lg in live if not is_yt(lg)])} (+{len(new)} / -{ended}), pictures {stat.get('live', 0)} live / "
            f"{stat.get('offline', 0)} offline / "
            f"{sum(v for k, v in stat.items() if k.startswith('error'))} odd or errors, meta {len(self.meta_t)} "
            f"({self.meta_st['state']}), cdn {self.cdn['state']}")

    def _extra_round(self, by, now):
        """the chat's rooms: the live rows (not farmed now, not waiting for a stream id, not gone, not "does not allow clipping"),
        the top MAX_JOINED by the pre-score; a round cut short by idle / Stop opens no chat (no request after that point). Twitch
        rows only (a YouTube row's chat: one batch of its own page now and then - _yt_chat)"""
        st, ctx = settings(), self._pre_ctx()
        ideas, pins, launched = _ideas(), _pins(), _launch().get("launched")
        gone = self.chat.gone if self.chat is not None else set()
        with self.lock:
            live = [(lg, dict(r)) for lg, r in self.rows.items() if r.get("live") is True and not self._waiting(r) and lg in by
                    and not is_yt(lg) and not by[lg].get("farming") and by[lg].get("stance") != "no" and lg not in gone]
        ranked = sorted(live, key=lambda x: (-pre_score(self._score_in(by[x[0]], x[1]), ctx, st, now, ideas, pins, launched),
                                             -(x[1].get("since") or 0)))
        want = [lg for lg, _ in ranked[:MAX_JOINED]]
        self.ranked_out = {lg for lg, _ in ranked[MAX_JOINED:]}   # (only these say "chat not read: too many live at once")
        if self.stop_ev.is_set() or (self.th is threading.current_thread() and self._idle()):
            return
        if want and self.mode == "page":
            self._start_chat().want(want)
        elif self.chat is not None:
            self.chat.want(want)

    # ---- titles
    def _meta_ok(self):
        from studio import livesrc as S
        ok, _ = S.ready()
        if not ok:
            self.meta_st["state"] = "setup"
            return False
        if self.meta_st["state"] == "setup":
            self.meta_st["state"] = "ok"
        return True

    def _sl(self):
        if self.sl is None:
            from studio import livesrc as S
            self.sl = S.session()
        return self.sl

    def _meta_due(self, now):
        """the live rows whose title call is due, newest first: a new broadcast, never asked, or META_S since the last answer - never
        "no title" (a stream id with an EMPTY title would be asked again after every picture: all META_PER_MIN calls on one row)"""
        with self.lock:
            out = []
            for lg, r in self.rows.items():
                if r.get("live") is not True or now < float(r.get("meta_until") or 0) or is_yt(lg):
                    continue                              # (a YouTube row's title + game come with its own page read)
                if r.get("meta_new") or not r.get("meta_at") or now - float(r.get("meta_at") or 0) >= meta_s():
                    out.append((-(r.get("since") or 0), lg))
            return [lg for _, lg in sorted(out)]

    def _meta_step(self, now=None):
        """at most one metadata call now (the per-minute cap, the pause, the rows' back-offs) -> the login called | None"""
        now = now or time.time()
        if not self._meta_ok():
            return None
        if self.meta_st["state"] == "paused":
            if now < self.meta_st["until"]:
                return None
            self.meta_st.update(state="ok", until=0.0, fails=0)
        while self.meta_t and now - self.meta_t[0] >= 60:
            self.meta_t.popleft()
        if len(self.meta_t) >= META_PER_MIN:
            return None
        due = self._meta_due(now)
        if not due:
            return None
        login = due[0]
        self.meta_t.append(now)
        try:
            m = meta(login, self._sl())
        except Exception as e:                            # noqa: BLE001
            log(f"meta: {type(e).__name__} {scrub(e)}")
            m = {}
        self._meta_apply(login, m, time.time())
        return login

    def _meta_apply(self, login, m, now):
        with self.lock:
            r = self.rows.setdefault(login, _new_row())
            r["meta_at"], r["meta_new"] = now, False
            if m and m.get("id"):
                r.update(stream_id=m["id"], title=m.get("title"), category=m.get("category"), author=m.get("author"), meta_k=0,
                         meta_until=0, confirm=False)
                self.meta_st["fails"] = 0
                return True
            r["meta_k"] = int(r.get("meta_k") or 0) + 1      # a MISS (never an offline vote)
            r["meta_until"] = now + META_BACKOFF_MIN[min(r["meta_k"], len(META_BACKOFF_MIN)) - 1] * 60
            self.meta_st["fails"] = int(self.meta_st.get("fails") or 0) + 1
            if self.meta_st["fails"] >= META_MISSES:
                self.meta_st.update(state="paused", until=now + META_PAUSE_S, fails=0)
                log(f"meta: {META_MISSES} misses in a row -> titles paused {META_PAUSE_S / 60:.0f} min (until {_hm(now + META_PAUSE_S)})")
            return False

    # ---- YouTube rows: their own thread - one read at a time under this PC's YouTube lock, never inside the Twitch round
    def _yt_running(self):
        th = self.yt_th
        return bool(th and th.is_alive())

    def _yt_start(self):
        """(under the lock - beat) the page hunter's YouTube thread, while YouTube Live is unlocked; it idles with the hunter"""
        if self.mode != "page" or self._yt_running() or not yt_on():
            return
        self.yt_th = threading.Thread(target=self._yt_loop, daemon=True, name="livehunt-yt")
        self.yt_th.start()

    def _yt_loop(self):
        """one YouTube step when it is due (or right after Check now) while heartbeats come; idle / stop -> the thread ends, decided
        under the lock beat() takes (a heartbeat is never lost between the two)"""
        me = threading.current_thread()
        try:
            _trust()
            while True:
                nxt, seen_due = 0.0, self.yt_due_at
                while not self.stop_ev.is_set() and not self._idle():
                    if time.time() >= nxt or self.yt_due_at != seen_due:
                        seen_due = self.yt_due_at
                        try:
                            wait = self._yt_step()[1]
                        except Exception as e:            # noqa: BLE001 - one bad read never ends the hunter
                            log(f"youtube: {type(e).__name__}: {scrub(e)}")
                            wait = max(yt_gap(), 1.0)
                        nxt = time.time() + max(0.05, wait)
                    self.stop_ev.wait(min(1.0, max(0.05, nxt - time.time())))
                with self.lock:
                    if self.stop_ev.is_set() or self._idle():
                        if self.yt_th is me:
                            self.yt_th = None
                        return
        except BaseException:
            with self.lock:
                if self.yt_th is me:
                    self.yt_th = None
            raise

    def _yt_http(self):
        if self.yt_http is None:
            from studio import livechat_yt as YC
            self.yt_http = YC._http()                     # (a browser's User-Agent: the chat batches, the live pictures)
        return self.yt_http

    def _yt_rows(self):
        return [r for r in roster() if r.get("site") == "youtube" and not r["hidden"] and not r.get("farming")]

    def _yt_step(self, now=None, chat=True, pages=True, gap=None):
        """at most ONE YouTube read now -> (the row read | None, seconds until the next step): a due row's /live page first (not read
        in this run yet, then a row live now, then the oldest - each row every round_s(), or at once after Check now), else a live
        row's chat batch (every meta_s()). gap: the pause between two reads (the console: 0 - the YouTube lock keeps its own 8 s)"""
        now = now or time.time()
        gap = yt_gap() if gap is None else gap
        if not yt_on():
            return None, YT_IDLE_S
        if self.ytb["until"] > now:
            return None, self.ytb["until"] - now
        left = self.yt_last + gap - now
        if left > 0:
            return None, left
        ros = self._yt_rows()
        if not ros:
            return None, YT_IDLE_S
        due, nxt = self._yt_due(ros, now) if pages else (None, now + YT_IDLE_S)
        if due:
            self._yt_read(due, now)
            return due, gap
        c = self._yt_chat_due(ros, now) if chat else None
        if c:
            self._yt_chat(c, now)
            return c, gap
        if self.yt_pass["n"]:
            with self.lock:
                live = sum(1 for r in ros if (self.rows.get(r["login"]) or {}).get("live") is True)
            log(f"youtube pass ({self.mode}): {len(ros)} listed, {self.yt_pass['n']} page reads in {now - self.yt_pass['at']:.0f} s, "
                f"live {live}, chat batches {self.yt_pass.get('c', 0)}, youtube {self.ytb['state']}")
            self.yt_pass = {"at": 0.0, "n": 0}
        return None, max(0.5, min(YT_IDLE_S, nxt - now))

    def _yt_due(self, ros, now):
        """-> (the YouTube row to read now | None, when the next one is due)"""
        rs = round_s()
        with self.lock:
            st = {r["login"]: dict(self.rows.get(r["login"]) or {}) for r in ros}
        cands, nxt = [], now + YT_IDLE_S
        for r in ros:
            x = st[r["login"]]
            last = float(x.get("checked") or 0)
            if float(x.get("yt_skip") or 0) > now:       # (3 odd answers in a row: this row waits 3 rounds)
                nxt = min(nxt, float(x["yt_skip"]))
                continue
            fresh = last < self.run_at or last < self.yt_due_at   # (not read in this run yet / Check now)
            if fresh or now - last >= rs:
                cands.append((0 if fresh else 1, 0 if x.get("live") is True else 1, last, r["order"], r["login"]))
            else:
                nxt = min(nxt, last + rs)
        return (min(cands)[-1], now) if cands else (None, nxt)

    def _yt_read(self, key, now):
        from studio.ytlock import Busy
        self.yt_last = now
        if not self.yt_pass["n"]:
            self.yt_pass = {"at": now, "n": 0, "c": 0}
        self.yt_pass["n"] += 1
        if self.sl_yt is None and not yt_base():
            try:
                from studio import livesrc as S
                self.sl_yt = S.session()
            except Exception as e:                        # noqa: BLE001 - streamlink missing: the setup line, no request
                self.ytb = {"state": "setup", "until": time.time() + YT_BUSY_S, "k": self.ytb.get("k", 0)}
                log(f"youtube: no streamlink session ({type(e).__name__}) - YouTube rows need the live watcher's setup")
                return
        try:
            res = yt_check(key, self._yt_http(), self.sl_yt, wait=YT_LOCK_WAIT_S)
        except Busy:
            self._yt_busy()
            return
        if res[0] == "error":
            if res[1] == "setup":
                self.ytb = {"state": "setup", "until": time.time() + YT_BUSY_S, "k": self.ytb.get("k", 0)}
                log("youtube: YouTube rows need the live watcher's setup (streamlink) - no request")
            else:
                self._yt_fail(res[1], res[2])
            return
        self.ytb = {"state": "ok", "until": 0.0, "k": 0}   # (a clean answer resets the back-off)
        self._yt_apply(key, res, time.time())

    def _yt_busy(self):
        until = time.time() + YT_BUSY_S
        self.ytb = {"state": "busy", "until": until, "k": self.ytb.get("k", 0)}
        log(f"youtube: this PC's YouTube queue stayed busy {YT_LOCK_WAIT_S:.0f} s (another YouTube job: a download) - YouTube rows "
            f"wait until {_hm(until)}")

    def _yt_fail(self, code, retry_after=None):
        k = int(self.ytb.get("k") or 0)
        if code == "429":
            wait = max(YT_429_S, float(retry_after or 0))
        else:
            wait = YT_BACKOFF[min(k, len(YT_BACKOFF) - 1)] * random.uniform(0.8, 1.2)
        until = time.time() + wait
        self.ytb = {"state": "backoff", "until": until, "k": k + 1}
        log(f"youtube: {code} -> YouTube rows paused {wait / 60:.0f} min (until {_hm(until)})")

    def _yt_apply(self, key, res, now):
        """a YouTube row's page read: live (+ its video id, title, game chip, real start, picture) | offline (its own page says so:
        ended at once - no second vote) | odd (3 in a row: the row waits 3 rounds)"""
        kind, info, pic = res
        info = info or {}
        with self.lock:
            r = self.rows.setdefault(key, _new_row())
            r["checked"], r["err"] = now, None
            if kind == "live":
                r["odd"], r["yt_skip"] = 0, 0
                if r.get("live") is not True or r.get("stream_id") != info.get("id"):   # (a new broadcast: a new video id)
                    r.update(since=now, start_seen=r.get("live") is False, yt_cpm=None, yt_cpm0=None, yt_g=None, yt_chat_at=0,
                             yt_chat_k=0, yt_chat_until=0, prev_at=0)
                    self.stored.pop(key, None)
                if info.get("start"):
                    r.update(since=min(float(info["start"]), now), start_seen=True)   # (YouTube says when it started)
                r.update(live=True, off_votes=0, ended_at=None, seen=now, stream_id=info.get("id"), title=info.get("title"),
                         category=info.get("category"), author=info.get("author"), meta_at=now, meta_new=False, confirm=False)
                if pic:
                    try:
                        _save_prev(key, pic)
                        r["prev_at"] = int(now)
                    except OSError as e:
                        log(f"picture of a row not saved: {scrub(e)}")
            elif kind == "offline":
                r["odd"], r["yt_skip"] = 0, 0
                if r.get("live") is True:
                    r.update(live=False, ended_at=now, confirm=False)
                    self.stored.pop(key, None)
                else:
                    r["live"] = False
            else:
                r["odd"] = int(r.get("odd") or 0) + 1
                r["err"] = "odd"
                if r.get("live") is not True:
                    r["live"] = None
                if r["odd"] >= ODD_SKIP:
                    r["yt_skip"] = now + ODD_SKIP * round_s()

    def _yt_chat_due(self, ros, now):
        """the live YouTube row whose chat batch is due (never read first, then the oldest; every meta_s(); not "does not allow
        clipping"; its misses back off 10 / 20 / 40 / 60 min) | None"""
        ms = meta_s()
        cands = []
        with self.lock:
            for r in ros:
                x = self.rows.get(r["login"]) or {}
                if x.get("live") is not True or not x.get("stream_id") or r.get("stance") == "no":
                    continue
                at = float(x.get("yt_chat_at") or 0)
                if float(x.get("yt_chat_until") or 0) > now or (at and now - at < ms):
                    continue
                cands.append((1 if at else 0, at, -(x.get("since") or 0), r["login"]))
        return min(cands)[-1] if cands else None

    def _yt_chat(self, key, now):
        """one batch of a live YouTube row's chat (livechat_yt.sample: its own page, counts only) -> its messages a minute + the
        ratio to its last batch (the growth); a miss backs off"""
        from studio import livechat_yt as YC
        from studio.ytlock import Busy
        self.yt_last = now
        self.yt_pass["c"] = self.yt_pass.get("c", 0) + 1
        with self.lock:
            vid = (self.rows.get(key) or {}).get("stream_id")
        try:
            cpm = YC.sample(vid, http=self._yt_http(), wait=YT_LOCK_WAIT_S)
        except Busy:
            self._yt_busy()
            return
        except Exception as e:                            # noqa: BLE001
            log(f"youtube chat: {type(e).__name__} {scrub(e)}")
            cpm = None
        with self.lock:
            r = self.rows.get(key)
            if not r or r.get("stream_id") != vid:        # (the broadcast changed meanwhile: this batch is not its)
                return
            r["yt_chat_at"] = time.time()
            if cpm is None:
                r["yt_chat_k"] = int(r.get("yt_chat_k") or 0) + 1
                r["yt_chat_until"] = r["yt_chat_at"] + META_BACKOFF_MIN[min(r["yt_chat_k"], len(META_BACKOFF_MIN)) - 1] * 60
                return
            r["yt_chat_k"], r["yt_chat_until"] = 0, 0
            if r.get("yt_cpm") is not None:
                r["yt_cpm0"] = r["yt_cpm"]
            r["yt_cpm"] = float(cpm)
            c0 = r.get("yt_cpm0")
            r["yt_g"] = round(r["yt_cpm"] / c0, 2) if c0 is not None and c0 >= 1 else None

    # ---- the view (GET /api/livehunt, check --json)
    def _farm_info(self, slug):
        from studio import livewatch as LW
        try:
            b = LW.beat(slug)
        except (Exception, SystemExit):                   # noqa: BLE001
            b = {}
        return {"title": b.get("title"), "category": b.get("category"), "cpm": (b.get("chat") or {}).get("per_min")}

    def view(self, ctx="gta6", with_list=False, now=None):
        from studio import livesrc as S, livewatch as LW
        now = now or time.time()
        ctx = ctx if ctx in ("gta6", "clip") else "gta6"
        ros = roster(include_hidden=True)
        st = settings()
        with self.lock:
            rows = {lg: dict(r) for lg, r in self.rows.items()}
        out_rows, other = [], []
        for ro in ros:
            if ro["hidden"]:
                continue
            r = rows.get(ro["login"]) or _new_row()
            farming = ro.get("farming")
            if farming:
                fi = self._farm_info(farming)
                r = dict(r, title=fi["title"] or r.get("title"), category=fi["category"] or r.get("category"))
            elif not r.get("live"):
                continue                                  # (a suspect round's row waiting for its stream id shows, greyed: "wait")
            out_rows.append(self._row_view(ro, r, ctx, st, now, farm=fi if farming else None))
        self._rank(out_rows, other, ctx, st, now)
        yo = yt_on()
        yt_pending = 0                                    # (YouTube rows not read in this run yet: the page says "Checking your list")
        if yo and self.run_at and (self.running() or self.mode == "oneshot"):
            yt_pending = sum(1 for ro in ros if ro.get("site") == "youtube" and not ro["hidden"] and not ro.get("farming")
                             and float((rows.get(ro["login"]) or {}).get("checked") or 0) < self.run_at)
        d = {"ok": True, "running": self.running() or bool(page_runs(now)), "mode": self.mode, "first_round": bool(self.first_round),
             "round_at": round(self.round_at, 1) or None, "round_end": round(self.round_end, 1) or None,
             "next_at": round(self.next_at, 1) or None, "list_n": len([r for r in ros if not r["hidden"]]),
             "checked_n": self.checked_n, "live_n": len(out_rows) + len(other), "wait_n": sum(1 for v in out_rows if v.get("wait")),
             "settings": st, "launch": _launch(),
             "max": LW.MAX_WATCHES, "live_watches": len(LW.live_watches()), "free_gb": round(LW.free_gb(), 1),
             "floor_gb": LW.FLOOR_GB, "start_gb": LW.FLOOR_GB + 4, "ready": _ready(),
             "fail": dict(self.fail) if self.fail else None,   # (the last round could not check: {at, why} - the page says so)
             "status": self._status(now), "rows": out_rows, "other": other, "limits": LIMITS_YT if yo else LIMITS,
             "yt": {"on": yo, "pending": yt_pending}}     # (on false: YouTube Live is locked - the page's "YouTube - coming soon")
        if with_list:
            d["list"] = [{"login": ro["login"], "site": ro.get("site") or "twitch", "url": S.channel_url(ro["login"], ro.get("site") or "twitch"),
                          "display": (rows.get(ro["login"]) or {}).get("author") or ro["display"],
                          "source": ro["source"], "sources": ro["sources"], "lang": ro["lang"] or "unknown", "stance": ro["stance"],
                          "stance_src": ro["stance_src"], "rights": ro["rights"], "hidden": ro["hidden"],
                          "live": bool((rows.get(ro["login"]) or {}).get("live")) or bool(ro.get("farming")),
                          "seen_live": bool((rows.get(ro["login"]) or {}).get("seen"))} for ro in ros]
        return d

    def _status(self, now):
        cdn_ = self.cdn
        if self._chat_on():
            chat, joined = {"ok": "ok", "connecting": "connecting"}.get(self.chat.state, "down"), len(self.chat.rooms())
        elif self.mode == "oneshot" and not self.writes and self.chat_saved:   # (the console reading the page's last round)
            chat = {"ok": "ok", "connecting": "connecting", "off": "off"}.get(self.chat_saved.get("state"), "down")
            joined = int(_num(self.chat_saved.get("joined")) or 0) if chat != "off" else 0
        else:
            chat, joined = "off", 0
        yb = self.ytb
        return {"cdn": "backoff" if cdn_["until"] > now else "ok", "cdn_until": round(cdn_["until"], 1) if cdn_["until"] > now else None,
                "meta": self.meta_st["state"] if self.meta_st["state"] != "paused" or self.meta_st["until"] > now else "ok",
                "chat": chat, "joined": joined,
                "yt": yb["state"] if yb["until"] > now else "ok",       # (YouTube rows: busy = another YouTube job holds this PC's queue,
                "yt_until": round(yb["until"], 1) if yb["until"] > now else None}   # backoff = YouTube did not answer, setup)

    def _chat_of(self, lg, c, now):
        """a live row's chat -> (ok | measuring | off | gone, {cpm, chatters, g, trend}) from this process's chat c; without one (the
        console): its own --chat N reading, else the numbers the page stored with its last round (state.json). A YouTube row: its
        last chat batch (row yt_cpm - no chatter count on YouTube) and the ratio to the batch before it"""
        if is_yt(lg):
            with self.lock:
                r = dict(self.rows.get(lg) or {})
            if r.get("yt_cpm") is None:
                return "measuring", {}
            g = r.get("yt_g")
            return "ok", {"cpm": r["yt_cpm"], "chatters": None, "g": g,
                          "trend": "new" if g is None else "up" if g >= TREND_UP else "down" if g <= TREND_DOWN else "flat"}
        if c is not None and lg in c.gone:
            return "gone", {}
        if lg in self.short:
            rt = dict(self.short[lg], g=None)
            return ("ok" if rt.get("cpm") is not None else "measuring"), rt
        if c is not None:
            if lg in c.wanted:
                rt = c.rates(lg, now)
                return ("ok" if rt.get("cpm") is not None else "measuring"), rt
            return ("off" if lg in self.ranked_out else "measuring"), {}   # (live since the last round's ranking: not "too many")
        s = self.stored.get(lg)
        if s:
            return s.get("chat") or "measuring", {k: s.get(k) for k in ("cpm", "chatters", "g", "trend")}
        return "measuring", {}

    def _snap(self, now=None):
        """this process's chat numbers of every live row (counts only) -> self.stored, which state.json keeps: the console's view of
        the page's last round shows the same chat speed, chatters, growth, chips and score as the page"""
        c = self.chat if self._chat_on() else None
        if c is None and not self.short:
            return
        now = now or time.time()
        with self.lock:
            live = [lg for lg, r in self.rows.items() if r.get("live") is True]
        out = {}
        for lg in live:
            chat, rt = self._chat_of(lg, c, now)
            out[lg] = {"chat": chat, "cpm": rt.get("cpm"), "chatters": rt.get("chatters"), "g": rt.get("g"),
                       "trend": rt.get("trend") or "new"}
        with self.lock:
            self.stored, self.stored_at = out, now

    def _row_view(self, ro, r, ctx, st, now, farm=None):
        from studio import livesrc as S
        lg = ro["login"]
        site = ro.get("site") or "twitch"
        c = self.chat if self._chat_on() else None
        chat, rates = ("farming", {}) if farm else self._chat_of(lg, c, now)
        url = f"https://www.youtube.com/watch?v={r['stream_id']}" if site == "youtube" and r.get("stream_id") else S.channel_url(lg, site)
        v = {"login": lg, "site": site, "display": r.get("author") or ro["display"], "url": url,
                "channel": S.channel_url(lg, site),       # (what Farm it sends: POST /api/live/start {channel} starts the right source)
                "preview": f"/api/livehunt/prev/{prev_name(lg)}.jpg?v={int(r.get('prev_at') or 0)}" if r.get("prev_at") else None,
                "title": r.get("title"), "category": r.get("category"), "game": None, "game_why": None,
                "lang": ro["lang"] or "unknown", "since": r.get("since"), "start_seen": bool(r.get("start_seen")),
                "cpm": (farm or {}).get("cpm") if farm else rates.get("cpm"), "chatters": rates.get("chatters"),
                "growth": rates.get("g"), "trend": "new" if farm else (rates.get("trend") or "new"),
                "chat": chat, "score": None, "chips": [], "stance": ro["stance"],
                "stance_src": ro["stance_src"], "rights": ro["rights"], "farming": ro.get("farming"),
                "farmed_before": bool(ro.get("farmed_last")) and not ro.get("farming"), "source": ro["source"],
                "wait": bool(not farm and self._waiting(r)),
                "stale": bool(not farm and self.run_at and float(r.get("checked") or 0) < self.run_at)}   # (checked before this run)
        v["_in"] = self._score_in(ro, r, rates)
        return v

    def _rank(self, rows, other, ctx, st, now):
        """the score of every live row; a gated row is folded into other (another game, not allowing clipping, the filters);
        farming rows first, then the score (ties: the busier chat, then the newest start)"""
        ideas, pins, launched = _ideas(), _pins(), _launch().get("launched")
        keep = []
        for v in rows:
            sc, chips, gate, parts = score(v.pop("_in"), ctx, st, now, ideas, pins, launched)
            known = bool(v.get("category") or v.get("title"))
            v.update(score=sc, chips=chips, game="ok" if parts["M"] >= 1 else "half" if parts["M"] > 0 else "other" if known else "unknown",
                     game_why=parts["why"])
            if gate and not v["farming"]:
                other.append({"login": v["login"], "display": v["display"], "gate": gate, "category": v["category"],
                              "title": v["title"], "lang": v["lang"], "stance": v["stance"], "game_why": parts["why"],
                              "game_by": "category" if str(parts["why"] or "").startswith("category: ") else "title"})
                continue                                  # (game_by "title": a GTA VI stream whose TITLE says RP / a mod / a leak)
            keep.append(v)
        keep.sort(key=lambda v: (0 if v["farming"] else 2 if v.get("wait") else 1, -(v["score"] or 0), -(v["cpm"] or 0),
                                 -(v.get("since") or 0)))   # (rows waiting for their stream id after the confirmed ones)
        rows[:] = keep


def _launch():
    """the GTA 6 mode: launched = gtacue.gates_open(), the tools' gates (2026-11-17 14:45 UTC, the owner: "unlock it now that way we
    can catch bugs instead of waiting the next day" - Live now, the watcher's Start and the clip memory open together, before the
    game is out; never launched(), the member's LOCAL date) + out = gtacue.unlocked(), the release clock (the official unlock,
    2026-11-18 10:00 UTC) + the release day - the page's "comes out" line"""
    try:
        from studio import gtacue as GC
        return {"launched": bool(GC.gates_open()), "out": bool(GC.unlocked()), "date": GC.launch_day().isoformat()}
    except Exception:                                     # noqa: BLE001
        return {"launched": False, "out": False, "date": None}


def _ready():
    try:
        from studio import livesrc as S
        ok, why = S.ready()
    except Exception as e:                                # noqa: BLE001
        ok, why = False, str(e)
    return {"ok": ok, "why": why}


def _trust():
    """the OS trust store before any Twitch TLS call (certifi alone fails on some PCs - the design's check 3); idempotent"""
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:                                     # noqa: BLE001
        pass


_H = {}


def hunter():
    """the page server's one Hunter (created on first use)"""
    h = _H.get("h")
    if h is None:
        with _H_LOCK:
            h = _H.get("h")
            if h is None:
                h = _H["h"] = Hunter("page")
                h.restore()
    return h


def oneshot(fresh=False, ctx="gta6", chat_s=0, say=None):
    """the console's ONE round (pictures FIRST_GAP_S apart, then the titles 2 s apart for the live rows, <= META_PER_MIN; chat_s
    1-120: the top CHAT_TOP live rows joined through the pacer for that long -> their chat speed + chatters, no growth) - no
    thread left behind; it never writes while the page's hunter runs -> the view"""
    h = Hunter("oneshot")
    h.restore()
    if not h.writes:
        return h.view(ctx)
    _trust()
    h.seen_at = h.run_at = time.time()
    try:
        h._round(first=True)
    except Exception as e:                                # noqa: BLE001 - the view says the check failed (never "nobody is live")
        log(f"round failed: {type(e).__name__}: {scrub(e)}")
        h._failed(e)
        return h.view(ctx)
    for _ in range(META_PER_MIN):
        if not h._meta_due(time.time()) or not h._meta_ok():
            break
        if h._meta_step() is None:
            break
        time.sleep(2.0 if os.environ.get("RONA_HUNT_GAP_S") is None else gaps()[1])   # (the titles 2 s apart)
    if yt_on():                                           # YouTube rows: <= YT_ONESHOT_MAX page reads (+ <= YT_CHAT_MAX chat batches
        for _ in range(YT_ONESHOT_MAX):                   # with --chat), one at a time under the YouTube lock (its own 8 s apart)
            if h._yt_step(chat=False, gap=0)[0] is None:
                break
        if chat_s:
            for _ in range(YT_CHAT_MAX):
                if h._yt_step(pages=False, gap=0)[0] is None:
                    break
    if chat_s:
        v = h.view(ctx)
        top = [r["login"] for r in v["rows"] if not r.get("farming")][:CHAT_TOP]
        if top:
            c = h._start_chat()
            c.want(top)
            time.sleep(max(1, min(120, int(chat_s))))
            h.short = {lg: c.raw(lg) for lg in top if lg in c.ch}
            h._stop_chat()
    h.write_state()
    return h.view(ctx)


# ------------------------------------------------------------------------------------------------ the console
def _ago(ts, now):
    m = int(max(0, now - float(ts)) // 60)
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def _status_line(d):
    s = d.get("status") or {}
    bits = []
    if d.get("fail"):
        bits.append(f"THE LAST CHECK FAILED ({(d['fail'] or {}).get('why') or '?'}) - every row shown is its last known state")
    if s.get("cdn") == "backoff":
        bits.append(f"Twitch's picture server did not answer - the next try is at {_hm(s.get('cdn_until'))}")
    if s.get("meta") == "paused":
        bits.append("titles and games cannot be read right now (live status still works)")
    elif s.get("meta") == "setup":
        bits.append("titles and games need the live watcher's setup (streamlink) - tell Claude: update")
    if s.get("yt") == "busy":
        bits.append(f"YouTube rows wait for this PC's YouTube queue (another YouTube job, a download) - next try at {_hm(s.get('yt_until'))}")
    elif s.get("yt") == "backoff":
        bits.append(f"YouTube did not answer - the YouTube rows' next try is at {_hm(s.get('yt_until'))}")
    elif s.get("yt") == "setup":
        bits.append("YouTube rows need the live watcher's setup (streamlink) - tell Claude: update")
    when = d.get("round_at")
    bits.append(f"checked {_hm(when)}" if when else "not checked yet")
    bits.append(f"live now: {d.get('live_n', 0)} of {d.get('list_n', 0)}")
    bits.append("the page's hunter runs" if d.get("running") else "the page's hunter is idle (it runs while Live now is on screen)")
    return " - ".join(bits)


def check_lines(d, now=None):
    now = now or time.time()
    out = []
    for r in d.get("rows") or []:
        start = (f"started {_ago(r['since'], now)} ago" if r.get("start_seen") else f"live at least since {_hm(r['since'])}") \
            if r.get("since") else "live"
        bits = [f"{r['score']:>3}" if r.get("score") is not None else ("  -" if not r.get("farming") else "FARM"),
                r["login"] + (" (YouTube)" if r.get("site") == "youtube" else ""), r.get("category") or "?", start]
        if r.get("cpm") is not None:
            bits.append(f"{r['cpm']:.0f}/min {r.get('trend') or ''}".strip())
        idea = next((c for c in r.get("chips") or [] if c.get("k") == "idea"), None)
        if idea:
            bits.append(f"fits: {idea.get('idea')}")
        bits.append("stance: " + {"allows": "allowed", "no": "not allowed"}.get(r.get("stance"), "unknown"))
        if r.get("wait"):
            bits.append("not confirmed live yet (its stream id is read first)")
        if r.get("farming"):
            bits.append(f"farming ({r['farming']})")
        out.append("  ".join(str(b) for b in bits))
    if not out:
        nxt = d.get("next_at") if d.get("running") and (d.get("next_at") or 0) > now else None
        if d.get("fail") and d.get("list_n"):             # (a check that failed is never "nobody is live")
            out.append("The last check failed, so who is live is not known (it is NOT 'nobody is live') - "
                       + (f"the page's hunter tries again at {_hm(nxt)}." if nxt else "check again in a minute."))
        else:
            out.append("Nobody on the list is live right now." if d.get("list_n") else
                       "The list is empty - add a streamer: python -m studio.livehunt add <name>")
    for g in d.get("other") or []:
        out.append(f"  (folded: {g['login']} - {g.get('gate')}{': ' + g['game_why'] if g.get('gate') == 'game' and g.get('game_why') else ''})")
    out.append(d.get("limits") or LIMITS)
    out.append(_status_line(d))
    return out


def check(ctx="gta6", fresh=False, chat_s=0):
    """the console's check: the page's hunter runs -> its last round; else a state < REUSE_S old (one whose last round failed:
    < REUSE_FAIL_S); else ONE check now (--chat N: always a check now, with N s of chat)"""
    now = time.time()
    st = _rj(D("state.json"), {}) or {}
    st = st if isinstance(st, dict) else {}
    keep = REUSE_FAIL_S if st.get("fail") else REUSE_S
    if page_runs(now) or (not fresh and not chat_s and now - (_num(st.get("round_end")) or 0.0) < keep):
        h = Hunter("oneshot")
        h.restore()
        h.writes = False
        d = h.view(ctx)
        d["reused"] = True
        return d
    return oneshot(fresh=fresh, ctx=ctx, chat_s=chat_s)


def _yn(v):
    if v is None:
        return None
    if str(v).lower() in ("yes", "y", "on", "true", "1"):
        return True
    if str(v).lower() in ("no", "n", "off", "false", "0"):
        return False
    raise SystemExit(f"yes or no, not {v!r}")


def _opt(a, name, default=None):
    if name in a:
        i = a.index(name)
        if i + 1 >= len(a):
            raise SystemExit(f"{name} needs a value")
        v = a[i + 1]
        del a[i:i + 2]
        return v
    return default


WORDS = {"empty": "Type a Twitch streamer's name or link.", "vod_link": "That is a past broadcast or a clip - use Paste a link for it.",
         "kick": "Kick streamers cannot be listed.", "youtube": "YouTube lives cannot be listed.",
         "youtube_locked": "YouTube lives are coming soon - Live now lists Twitch streamers for now.",
         "yt_video": "That is one YouTube video - paste the channel's link (youtube.com/@name) to list the channel.",
         "clip": "A YouTube clip is no live - paste the channel's link (youtube.com/@name).",
         "not_twitch": "Only Twitch streamers can be listed.", "bad_name": "That is not a Twitch channel name.",
         "full": f"Your own list holds {CAP_MINE} streamers at most - remove one first.", "already": "already on the list",
         "bad_lang": "not a language code (en, es, pt, fr, de ...)", "too_soon": "Checked a moment ago - try again in a minute.",
         "hunt_no": "This streamer does not allow clipping."}


def main(argv=None):
    _scrub_logs()                                         # (streamlink's / urllib3's log lines of a check: masked; the output as it is)
    if os.environ.get("RONA_LIVE_NET_GUARD") == "1":     # (tests: every connection but this PC's own refused + noted)
        from studio import livesrc as S
        os.makedirs(D(), exist_ok=True)
        S.net_guard(D("net_refused.txt"))
    a = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    cmd = a.pop(0) if a else "check"
    if cmd == "seeds":
        if not a or a[0] != "check":
            raise SystemExit("python -m studio.livehunt seeds check")
        probs = seeds_check()
        n = len(((_rj(seeds_path(), {}) or {}).get("streamers")) or [])
        if probs:
            print(f"SEEDS: {len(probs)} problem(s) in {seeds_path()}")
            for p in probs:
                print("  - " + p)
            return 1
        print(f"SEEDS OK: {n} streamers, every rule holds ({seeds_path()})")
        return 0
    if cmd == "add":
        lang, site = _opt(a, "--lang"), _opt(a, "--site")
        if site not in (None, "twitch", "youtube"):
            raise SystemExit("--site twitch | youtube")
        names = [x for x in a if not x.startswith("--")]
        if not names:
            raise SystemExit("python -m studio.livehunt add <name | twitch.tv link | youtube.com/@name link> [...] [--lang xx] "
                             "[--site youtube]")
        if len(names) > ADD_MAX:
            raise SystemExit(f"at most {ADD_MAX} names at once")
        rc = 0
        for t in names:
            lg, bad = add(t, lang=lang, src="console", site=site)
            if bad:
                rc = 1
                print(f"{t}: {WORDS.get(bad, bad)}")
            else:
                print(f"{lg} is on your list now.")
        return rc
    if cmd in ("remove", "show"):
        lg = norm_key(a[0]) if a else None
        if not lg:
            raise SystemExit(f"python -m studio.livehunt {cmd} <login | @youtube_handle | UC... channel id>")
        if cmd == "remove":
            r = remove(lg)
            print({"removed": f"{lg} removed from your list.", "hidden": f"{lg} hidden (show it again: python -m studio.livehunt show {lg})"}
                  .get(r, f"{lg} is not on your list."))
            return 0 if r else 1
        print(f"{lg} is shown again." if unhide(lg) else f"{lg} was not hidden.")
        return 0
    if cmd == "mark":
        lg = norm_key(a.pop(0)) if a else None
        if not lg:
            raise SystemExit("python -m studio.livehunt mark <login | @youtube_handle> --stance allows|no|unknown "
                             "[--rights own|client|program] [--lang xx]")
        stance, rights, lang = _opt(a, "--stance"), _opt(a, "--rights"), _opt(a, "--lang")
        if stance is None and rights is None and lang is None:
            raise SystemExit("mark what? --stance allows|no|unknown, --rights own|client|program, --lang xx")
        try:
            m = mark(lg, stance=stance, rights=rights, lang=lang)
        except ValueError:
            raise SystemExit("--stance allows|no|unknown, --rights own|client|program, --lang a language code") from None
        print(f"{lg}: stance {m.get('stance') or 'unknown'}, rights {m.get('rights') or '-'}, language {m.get('lang') or '-'}")
        return 0
    if cmd == "settings":
        ch = {"lang": _opt(a, "--lang"), "gta_only": _yn(_opt(a, "--gta-only")), "my_lang_only": _yn(_opt(a, "--my-lang-only")),
              "allows_only": _yn(_opt(a, "--allows-only"))}
        try:
            s = settings(**{k: v for k, v in ch.items() if v is not None})
        except ValueError:
            raise SystemExit(f"--lang one of {', '.join(HUNT_LANGS)}") from None
        print(json.dumps(s, ensure_ascii=False) if as_json else
              f"language {s['lang']}, GTA 6 only {'yes' if s['gta_only'] else 'no'}, only this language "
              f"{'yes' if s['my_lang_only'] else 'no'}, only streamers who allow clipping {'yes' if s['allows_only'] else 'no'}")
        return 0
    if cmd == "list":
        h = Hunter("oneshot")
        h.restore()
        h.writes = False
        d = h.view("gta6", with_list=True)
        if as_json:
            print(json.dumps({"list": d["list"], "list_n": d["list_n"]}, ensure_ascii=False, indent=1))
            return 0
        if not d["list"]:
            print("The list is empty - add a streamer: python -m studio.livehunt add <name>")
        for r in d["list"]:
            print(f"{r['login']:<26} {'YouTube ' if r.get('site') == 'youtube' else ''}{'+'.join(r['sources']):<16} {r['lang']:<8} "
                  f"stance {r['stance']:<8}"
                  f"{' HIDDEN' if r['hidden'] else ''}{' LIVE' if r['live'] else ''}{'' if r['seen_live'] else ' (not seen live yet)'}")
        return 0
    if cmd == "check":
        ctx = _opt(a, "--ctx", "gta6")
        if ctx not in ("gta6", "clip"):
            raise SystemExit("--ctx gta6 | clip")
        chat_s = _opt(a, "--chat")
        try:
            chat_s = max(0, min(120, int(chat_s))) if chat_s is not None else 0
        except ValueError:
            raise SystemExit("--chat N: 1-120 seconds") from None
        d = check(ctx=ctx, fresh="--fresh" in a, chat_s=chat_s)
        if as_json:
            print(json.dumps(d, ensure_ascii=False, indent=1))
        else:
            print("\n".join(check_lines(d)))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-17 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    from studio import urlorder
    urlorder.ensure()                                # yt-dlp's urllib3 patch before streamlink's (the 2026-11-17 clash: studio.urlorder)
    sys.exit(main() or 0)
