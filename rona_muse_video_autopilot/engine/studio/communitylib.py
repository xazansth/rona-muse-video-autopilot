# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""COMMUNITY LIBRARY (handoff 2026-11-19-community-library, phases 1-3 - ON for every member since 2026-11-26: UNLOCKED below): Smart finder for the
whole community. A shared INDEX of the clips members' reviews KEPT - which exact seconds of which PUBLIC upload worked, for what, with
the picture check's frame embedding - so another member's shot is scored without a download and only the chosen window is fetched.
The owner's decision (2026-11-19): share the index; never store a copyrighted clip on our servers (each PC downloads the known-good
seconds from the source itself); free-licence files live on our server (phase 3). Members-only: every request carries the licence's own proof (the
check-in's signature) and the owner's Cloudflare Worker refuses a revoked / stopped / expired licence (its source is the owner's - rona-admin owner/communitylib/, never in this repo).

WHAT A PC CONTRIBUTES (after each finished video's background ingest - studio.smartlib._join -> after_ingest): one row per item that
video's review KEPT (Smart finder's own rows: the kept-shot rules, the picture-check embedding and the licence class are already
there), only when ALL hold: the feature is on (active), the member did not turn sharing off (`python -m studio.smartlib set share
off`), the video is not reuse_forbidden (commentary / GTA 6 / no-reuse), the item came from a PUBLIC source (a YouTube upload or a
frame of one, Wikimedia, Openverse, Vimeo, archive.org, a stock site) with a public link, it has a current embedding and is not
retired. A row holds: the source (platform + id + url + window), its licence + class + credit, the source's own title / channel, the
niche the MEMBER NAMED (never a channel-derived one), the thing's class (head), and a name / place / species / the video's subject only
as WHOLE words the source's own public title / channel / author already holds (D28's strict default - never the search words,
must_show or about: the Worker blanks them too; a clip reused from an older video carries none of that video's words), the embedding
(+ model) and the frame-mean vector, length, size, orientation, the picture-check score. NEVER: the words said over the shot
(the member's script), their channel, project, file paths, uses or review notes, their name or email - the server derives the
contributor (a hash of the licence's member hash) from the request's proof; a row never names it. Rows wait in a local queue
(<library>/community/queue.jsonl) and go out in batches (flush, BATCH a request, DAY_MAX a day); a refused licence keeps them queued.
Only videos finished since this PC first had the feature on are contributed (state "since": nothing from before the member was told),
and nothing is SENT before the member chose "Keep sharing" on the Smart finder card's one-time notice (told_at - re-review 4).

WHERE A SHOT TAKES FROM (fetch's first fetch: studio.fetch runs smartlib.fetch_round, then plan_round here, then the lanes, whose
_do_shot runs lane_take for each shot before its search - phase 2: the downloads ride the download lanes): every
shot still without a source asks the index - the shot's SigLIP TEXT embedding + the named niche + the licence mode (a Creative-
Commons-only shot: cc rows only) + the orientation -> the server's top TOP_K rows with their embeddings and windows. Each row then
meets EVERY filter of the member's own library round (smartlib._Round.why: kind, licence, avoid / avoid_channels / avoid_photos, not
twice in this video, the channel's reuse_days rule - across the two libraries since the smart-open review: a row of the member's own
library and the community row of the same window are one clip, _Round.twin_recent -, too short, archive, the entity rule) + not
reported dead / wrong here, then the picture check on its stored frames (smartlib.FLOOR; with THE OPEN LIBRARY's switch on, a row
that is the same clip as one of the member's OWN rows is held to that row's strong, fresh bar - smartlib's module text, (5): his own
old clip never comes back first through here) - ranked by that score, a little up for more keepers (trust) and the member's own
niche, a little down for many recent community uses (anti-repetition: many channels in one niche never all show the same seconds).
Each shot's best rows first, TRIES_SHOT a shot at most, on the lane that runs the shot (several proxies at once; a lane whose YouTube
is down hands the shot on; a row is never tried on two lanes at once): ONLY the row's window is downloaded (fetch.yt_download -
Team mode's YouTube turn holds) - a PICTURE row (phase 2): a Commons file through the Commons API, a film's frame from a FRAME_S
window of its upload; an Openverse picture from another site's page waits for phase 3's hosted files -, the picture check runs
again on the REAL frames (under FLOOR = reported "wrong"), then the first fetch's own
checks with THIS line's words (smartlib._copy_checks: cuts, marks, titles, slides); a gone video = reported "dead". A pass lands as
media/shot_<id>.mp4 + its sources.json entry (the original upload's - its link, title, channel and licence read from the source
itself, never the index row's words (re-review 2) -, query "community", "community": the row's id - never "lib",
which names this PC's own library rows); the use is recorded in the member's own library (an item id below zero) for the 30-day rule
and reported "used" for the anti-repetition count. The review is unchanged; a community shot it refuses is never offered here
again, and reported "wrong" only for a hard verdict about the clip itself - another channel's logo, a watermark, burnt-in captions
(review._lib_refused -> refused; re-review 5). A shot the round does not fill searches as today. The footage step's last progress line says
"N from the community library"; the console's round line names the shots, the downloads and their seconds.
A REDO too (2026-12-01; the owner: "whatever is useful for the sourcing ... should be automatic"): review redo / `studio.fetch <slug>
<ids>` / --retry-skipped search a hard shot again with new words - plan_round(redo=True) asks the index for exactly those shots with
their searches as they are now (whatever clip they hold: the redo replaces it), and each shot tries its rows in _do_shot after the
member's own library tier, before its search - the same filters, TRIES_SHOT, the video's download cap; a soft miss only for a row
that shows the line better than its old clip (lane_take bar: the tier's own rule). Never a row a shot refused before: this PC's
marks (dead, wrong, licence, refused - the review's refusal included), the shot's own verdicts at a take (its real frames under the
floor, too short, a cut / mark / slide in the part it shows, its source's own words) that _refused_here keeps in the project's
rejected.jsonl - the fetch's reject memory - for every later run of that shot (a resume, a redo; kept with the shot's line: a re-plan
that gives its id to another line starts afresh), and the clip a redo replaces. A verdict on the shot's WORDS - its real frames
under the floor, the picture check's slide / render score against them (gate.wanted: its must_show + first two searches, the ones
a redo rewrites) - is kept with those words and holds only while they are the same, as the fetch's own memory re-scores a picture
miss for the words of now (fetch._seen_skip): a redo's new searches score the row afresh (the hardlib review, 2026-12-01).
No 10-video wait: the niche lock is Smart finder's own rule for reusing the member's OWN clips (and holds only on a PC that turned
THE OPEN LIBRARY off since its release, 2026-12-07); the community index serves a member's first video too. A reuse_forbidden
video neither contributes nor takes.

FREE-LICENCE FILES (phase 3, the handoff's D): a row whose licence lets anyone pass its file on - CC0, public domain, CC BY, CC BY-SA
(redistributable; never NC: members monetise, never ND: we cut clips, never a standard licence) - also has its file on our server
(the owner's R2 bucket, through the Worker): once the index took the row (flush), the PC that kept it sends its hosted copy -
host_clip: the kept clip's first HOST_MAX_S seconds, 720p, H.264, no sound; host_pic: the picture, 1,920 px wide at most, JPEG -
(upload_files: UPLOAD_RUN a run, the rest next time; only a member whose review KEPT the row may send its file; the file is
checked again by the Worker). A shot that takes such a row gets that copy (a link signed for 10 minutes) instead of the source:
no YouTube request at all for it, and an Openverse picture of another site's page becomes usable. No copy = the source as before.
Copyrighted clips are never on our server (the owner's decision): their windows come from the source on each PC.

SWITCHES: UNLOCKED (True for every member since 2026-11-26 - the owner's release after the Worker deploy; False would mean no
queue, no request, no line); a tester's RONA_COMMUNITYLIB_UNLOCK=1 counts only while UNLOCKED is False; RONA_NO_COMMUNITYLIB=1 (the
kill switch) wins over both. Each member's own Keep sharing / Turn off still decides what leaves their PC.
RONA_COMMUNITY_DIR = a LOCAL store (LocalServer: the Worker's own rules in a folder - the selftests and the 2-project test, never a
shared server). RONA_COMMUNITY_URL = another server for a tester (default: the check-in service's own Worker + /lib).

  python -m studio.communitylib status                  on / off, sharing, the queue, the last send
  python -m studio.communitylib queue <slug>            that finished video's rows into the queue (after_ingest does it by itself)
  python -m studio.communitylib flush                   send the queue now
  python -m studio.communitylib upload                  send the free-licence files waiting (phase 3; flush's own run does it too)
  python -m studio.communitylib search <slug> <shot>    the index's rows for that shot: score, or why one is left out (no download)
  python -m studio.communitylib round <slug>            the community round by hand (fetch asks the same, then takes on its lanes)
Sharing on / off: python -m studio.smartlib set share on|off (querying stays on).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import array, base64, contextlib, hashlib, hmac, json, math, os, re, sqlite3, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UNLOCKED = True              # the release switch: ON since 2026-11-26 (the owner's OK: the Worker deployed, the live test passed, What's new written)
API_V = 1
EMB_DIM = 768                # SigLIP base: 768 numbers a frame (smartlib.EMB_DIM)
UNIT_TOL = 1e-3              # a stored frame / mean vector is a unit vector within this (the picture check's own are L2-normalised -
#                              round 3, finding B: frames of 1e6, 1e30 or NaN out-scored every honest row on any wording)
PUBLIC = ("youtube", "youtube-frame", "wikimedia", "openverse", "vimeo", "archive", "pexels", "pixabay")   # public sources only
BATCH = 200                  # rows a contribute request (the Worker's own cap)
VIDEO_MAX = 200              # rows one finished video contributes at most
DAY_MAX = 1000               # rows this PC sends a day at most (the Worker caps each licence too)
TOP_K = 20                   # rows the index answers a shot
ASK_LANES = 4                # index queries at once (review D8: one shot after another cost ~6 min before a 270-shot video's lanes)
ASK_MAX_S = 90               # the round's asking stops here: a shot not answered by then searches as before (D8)
TRIES_SHOT = 2               # community windows / pictures downloaded for one shot at most - then today's search
ROUND_MAX = 60               # community windows / pictures one first fetch downloads at most (the rest: today's search)
# (2026-11-30, the owner: "for users that don't have proxy ... it uses the community library via indexation if their niche is
# available, that will gain them a lot of time") A PC with NO download proxy: the library goes first for EVERY shot it has rows
# for - a kept window is one download of a clip a review already passed, where a search costs up to 8 tries from the same home
# connection, and a hosted free-licence file needs no YouTube request at all. Every row is still checked on its real frames.
ROUND_MAX_HOME = 400         # ...its downloads a first fetch at most (a 25-minute video has about 400 shots)
ASK_MAX_S_HOME = 240         # ...and the index may take this long to answer every shot (ASK_LANES at once)
FRAME_S = 1.2                # a film's frame (platform youtube-frame): this much of the upload from the frame's second, its first frame
PIC_MAX = 30 * 1024 * 1024   # a picture's file at most (Commons answers 2,560 px wide - a few MB)
HOST_MAX_S, HOST_H, HOST_W_PIC = 15.0, 720, 1920   # phase 3, a hosted file (the owner's rule): a clip <= 15 s, 720p, H.264, no
#                                                    sound; a picture <= 1,920 px wide, JPEG
FILE_MAX = 25 * 1024 * 1024  # a hosted file at most (the Worker's own cap)
UPLOAD_RUN = 40              # hosted files one PC uploads in one go (after a send; the rest the next time)

_LIC_NO = re.compile(r"\bnc\b|non-?commercial|\bnd\b|no-?deriv|by-nc|by-nd|-nc\b|-nd\b", re.I)
_LIC_PD = re.compile(r"\bcc0\b|cc-zero|public domain|\bpdm\b|\bpd\b|\bpd-[a-z]|no known copyright", re.I)
_LIC_BY = re.compile(r"\bcc[- ]?by\b|creative commons attribution|\battribution\b", re.I)


def redistributable(license_text):
    """may our server hold a copy of this licence's file for the other members (the owner's rule, phase 3): CC0, public domain,
    CC BY, CC BY-SA - never NC (members monetise their videos) or ND (we cut clips), never a standard or unknown licence. The
    Worker runs the same test (worker_lib.js redistributable)"""
    t = str(license_text or "")
    if not t.strip() or _LIC_NO.search(t):
        return False
    return bool(_LIC_PD.search(t) or _LIC_BY.search(t))


def home_first():
    """this PC downloads through its own internet only (no download proxy saved) -> the community library first for every shot.
    RONA_COMMUNITY_HOME=1 / 0 forces it on / off; a self-test's local store (RONA_COMMUNITY_DIR) keeps the classic limits"""
    v = (os.environ.get("RONA_COMMUNITY_HOME") or "").strip()
    if v in ("0", "1"):
        return v == "1"
    if os.environ.get("RONA_COMMUNITY_DIR"):
        return False
    try:
        from studio import netproxy
        return not any(ln.get("proxy") for ln in netproxy.lanes())
    except Exception:                               # noqa: BLE001 - cannot tell = the classic limits
        return False


def round_max():
    return ROUND_MAX_HOME if home_first() else ROUND_MAX


def ask_max_s():
    return ASK_MAX_S_HOME if home_first() else ASK_MAX_S


class NotTaken(RuntimeError):
    """the index will not hold that file (HTTP 422: not a keeper of the row, not a free licence, the wrong type, too big) / has no
    file for that row (404) - that upload is dropped, never retried"""
TRUST_W, NICHE_W, REP_W = 0.03, 0.02, 0.05   # ranking: + more keepers (up to 5), + the member's own niche, - recent uses (up to 10)
KEPT_W = 0.02                # the index's own ranking: + up to this for more keepers (5+) - a row one member kept never ranks as a
#                              confirmed one (S7; the Worker's KEPT_W the same)
ROW_BYTES = 48 * 1024        # a contributed row's JSON at most (re-review 3: the largest real row - 8 frames, 12 places / species of 4
#                              words of 80 characters - is ~46 KB; the abuse was 1.5 MB a field)
ROW_BYTES_DAY = 24 * 1024 * 1024   # row bytes one licence may add a day (re-review 3)
LIST_MAX, LIST_WORDS, WORD_MAX = 12, 4, 80   # names / places / species: lists, strings a list, characters a string (re-review 3)
SENT_KEEP = 20000            # keys of rows sent, remembered (no row sent twice)
_LOCK = threading.RLock()


class Refused(RuntimeError):
    """the server did not accept the request (HTTP 403: a revoked / stopped / expired / unknown licence, a bad signature, a clock that
    is off)"""


class Limited(RuntimeError):
    """the server's daily limit for this licence (HTTP 429): try again tomorrow"""


class FilesOff(RuntimeError):
    """the server holds no hosted files (HTTP 501: phase 3's file store is not set up) - every upload waits, nothing more is cut (D18)"""


QUEUE_MAX = 5 * DAY_MAX      # rows the queue holds at most (a long offline spell: the rest of a video waits for room - D19)
CUT_TRIES = 3                # runs a free-licence file that cannot be cut here is tried before it is dropped (D18)
WRONG_MARGIN = 0.05          # a "wrong" report needs the real frames this far under the stored score; a near-floor miss is left out
#                              for that shot only (D21: a "wrong" is a vote to hide the row for every member)
EMB_TRIES = 5                # catch_up scans of a video one item of which still waits for its picture check - then it counts as done
#                              (S1: never rescanned after every finished video, its keys never sent twice once SENT_KEEP drops them)
REPORT_S = 8                 # a report / a hosted file's link waits this long at most (S4: never the 25 s a lane or the redo stalls on)
ANSWER_MAX = 8 * 1024 * 1024  # an index answer is read up to this many bytes (re-review 3: the Worker's rows are ~48 KB at most)


# ---------------------------------------------------------------- switches
def _env(name):
    return str(os.environ.get(name) or "").strip()


def unlocked():
    """UNLOCKED, or a tester's RONA_COMMUNITYLIB_UNLOCK=1 while it is False"""
    return bool(UNLOCKED) or _env("RONA_COMMUNITYLIB_UNLOCK") == "1"


def killed():
    return _env("RONA_NO_COMMUNITYLIB") == "1"


def active():
    return unlocked() and not killed()


def sharing():
    """the member's own switch (smartlib's settings.json "share"; on unless they turned it off)"""
    from studio import smartlib as SL
    return SL.settings().get("share") is not False


NEWS_ID = "community-library"   # the What's new entry the owner adds at the release ("<date>-community-library"): it TELLS - the
#                                  member's consent is their own choice on the Smart finder card (told / consent, re-review 4)
_TOLD = None                     # tests: a stand-in for told
SHARED_TEXT = ()             # D28 (the owner's answer pending; the main PC's STRICT default, 2026-11-22): of the member's own words a
#                              row carries the thing's class (head) always, and a name / place / species / the video's subject only as
#                              WHOLE words the source's own public title / channel / author already holds; must_show, the query and
#                              about never. The owner's answer can only loosen: a field named here then goes as it is (the Worker's
#                              SHARED the same - both or neither)


def told():
    """the member CHOSE on the community library's one-time notice - "Keep sharing" / "Turn off" on the Smart finder card, or
    `python -m studio.smartlib set share on|off` (consent) -> told_at in <library>/community/state.json. Their kept clips are SENT
    only after that - until then they wait in the queue on this PC. Never What's new's seen ids: closing that popup on ANY entry
    marks every entry seen (re-review 4 - D13's gate proved nothing)"""
    if _TOLD is not None:
        return bool(_TOLD())
    try:
        return bool(_state().get("told_at"))
    except Exception:                                  # noqa: BLE001
        return False


def consent(keep):
    """the member's choice on the community library's notice ("Keep sharing" / "Turn off" - the page's POST /api/smartlib/settings
    {consent}; `smartlib set share on|off` is one too): told_at + the choice in state.json. "Turn off" also turns sharing off
    (smartlib's switch -> share_off: what waited is dropped), "Keep sharing" turns it on -> the choice"""
    from studio import smartlib as SL
    keep = bool(keep)
    if keep != sharing():
        SL.set_setting("share", keep)                  # (off: share_off - the queue and the uploads dropped, "since" forgotten)
    with _LOCK:
        st = _state()
        st["told_at"] = round(time.time())
        st["told"] = "keep" if keep else "off"
        _save_state(st)
    return keep


def done_line(slug):
    """app.status done's line about this video and the community library (D13) - '' while the library is off"""
    if not active():
        return ""
    if not sharing():
        return ("COMMUNITY LIBRARY: sharing is off - none of this video's clips leave this PC (python -m studio.smartlib set share "
                "on)")
    n = 0
    with contextlib.suppress(Exception):
        n = len(_rows_files(slug)[0])
    return (f"COMMUNITY LIBRARY: {f'{n} of ' if n else ''}the clips this video's review kept go to the members-only community "
            f"library (which seconds of which public video worked; free-licence clips are uploaded too)"
            + ("" if told() else " once you choose Keep sharing on the Smart finder card (or python -m studio.smartlib set share on) - "
                                 "until then they wait on this PC")
            + " - python -m studio.smartlib set share off stops it")


def share_off():
    """the member turned sharing off (smartlib.set_setting "share" False): what waited never leaves this PC - the queue and the free-
    licence uploads dropped, "since" forgotten (sharing on again starts from that day: catch_up never sends what was finished while it
    was off) -> rows + files dropped (D5). Nothing is written on a PC that never had the feature on"""
    if not os.path.isdir(_dir()):
        return 0
    with _LOCK:
        n = pending() + uploads_pending()
        for f in ("queue.jsonl", "uploads.jsonl"):
            with contextlib.suppress(OSError):
                os.remove(_p(f))
        st = _state()
        st.pop("since", None)
        st["share_off"] = round(time.time())
        _save_state(st)
    return n


def _say(m):
    try:
        from studio import netproxy
        netproxy.say(m)
    except Exception:                                  # noqa: BLE001
        print(m, flush=True)


# ---------------------------------------------------------------- files (<the member's library>/community/, this PC only)
def _dir():
    from studio import smartlib as SL
    return os.path.join(SL.LIB, "community")


def _p(*a):
    return os.path.join(_dir(), *a)


def _jr(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            v = json.load(fh)
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


def _jw(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(tmp, path)


def _state():
    return _jr(_p("state.json"), {})


def _save_state(st):
    _jw(_p("state.json"), st)


# ---------------------------------------------------------------- rows (from the member's own library: Smart finder's items)
def _b64(b):
    return base64.b64encode(bytes(b)).decode("ascii")


def _unb64(s):
    try:
        return base64.b64decode(str(s or ""), validate=True)
    except (ValueError, TypeError):
        return b""


def frame_vec(blob):
    """the stored frames (frames x 768 float32) -> their mean, unit length (768 float32 bytes) - the index's search vector; None = no
    whole frame"""
    b = bytes(blob or b"")
    if not b or len(b) % (EMB_DIM * 4):
        return None
    a = array.array("f")
    a.frombytes(b)
    n = len(a) // EMB_DIM
    m = [sum(a[f * EMB_DIM + i] for f in range(n)) / n for i in range(EMB_DIM)]
    norm = math.sqrt(sum(x * x for x in m)) or 1.0
    return array.array("f", [x / norm for x in m]).tobytes()


def key_of(row):
    """the server's dedup key: the same source moment (platform + id or link + the window to the second) is one row. A YouTube upload
    (its window, a film's frame) by its video id; every other platform by the CANONICAL link row_url builds, never by its src_id
    (round 3, finding C: a src_id holding another Commons page's link took that file's key, and its honest keepers joined the
    squatter's row). The Worker's keyOf the same - the queue's key is also the upload's"""
    p = row.get("platform")
    if p in ("youtube", "youtube-frame"):
        src = row.get("src_id") or row.get("url") or ""
    else:
        ru = row_url(p, row.get("src_id"), row.get("url"))
        src = ru[0] if ru else str(row.get("url") or "")
    return f"{p}|{src}|{_half_up(row.get('from'))}|{_half_up(row.get('to'))}"


def _half_up(x):
    """a second as the Worker's keyOf rounds it (JS Math.round: half up - Python's round(2.5) is 2, so a free-licence upload by key
    was 'no such row', D15)"""
    return int(math.floor(float(x or 0) + 0.5))


def _shared_niche(key):
    """a niche the member NAMED ("niche:<words>") is shared; a channel-derived one (yt:<channel id>, channel:<name>) or a style is not
    (never the member's channel)"""
    k = str(key or "")
    return k[6:].strip()[:80] if k.startswith("niche:") else ""


def _txt(v, n):
    return str(v or "").strip()[:n]


_CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f|\u2028\u2029]+")


def _clean(v, n):
    """a text another PC or a source sent: control characters, line breaks and '|' (the credits' separator) out, spaces folded, at most
    n characters (re-review 2: a row's words land in the member's CREDITS)"""
    return " ".join(_CTRL.sub(" ", str(v or "")).split())[:n]


def _lst(v, n=12):
    try:
        x = json.loads(v) if isinstance(v, str) else v
    except ValueError:
        x = []
    return x[:n] if isinstance(x, list) else []


def why_not(r):
    """why a library item may not be shared, or None"""
    from studio import gate as G
    if r.get("platform") not in PUBLIC:
        return f"not a public source ({r.get('platform')})"
    if not re.match(r"https?://", str(r.get("url") or "")):
        return "no public link"
    if r.get("kind") not in ("video", "image"):
        return f"a {r.get('kind')}"
    if r.get("retired"):
        return "retired (the review refused it twice)"
    if not r.get("emb") or r.get("emb_model") != G.MODEL or r.get("emb_v") != G._GATE_V or frame_vec(r["emb"]) is None:
        return "no current picture-check embedding yet"
    if r.get("kind") == "video" and r.get("platform") == "youtube" and not r.get("src_id"):
        return "a YouTube clip with no video id"
    return None


def _whole(phrase, pub):
    """phrase is in pub as WHOLE words (D28 / re-review 8: 'rose' never inside 'Roses', 'al' never inside 'metal')"""
    p = " ".join(str(phrase or "").lower().split())
    return bool(p) and re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", pub) is not None


def _pubs(r):
    """the source's own public words, one text a field (its title, its channel, its author): lower case, spaces folded"""
    return [p for p in (" ".join(str(r.get(k) or "").lower().split()) for k in ("title", "channel", "author")) if p]


def _held(text, pubs):
    """text is WHOLE words of ONE of the source's own fields (round 3, low c: 'Little Hampton' is never read across the title
    'Walking tour of Little' and the channel 'Hampton TV') - the Worker's wordsOut the same"""
    return any(_whole(text, p) for p in pubs)


def _words_out(r, reused=False):
    """what of the member's own words may leave with this item's row (D28, SHARED_TEXT) -> keep(field, text). reused = an item an
    OLDER video kept: none of that video's words - the current video holds none of its own for it (re-review 8)"""
    pubs = _pubs(r)

    def keep(field, text):
        if reused or not str(text or "").strip():
            return False
        return field in SHARED_TEXT or (field in ("names", "places", "species", "subject") and _held(text, pubs))
    return keep


def _places_out(v, keep):
    """the line's places as a row carries them: [name, state, ...] (at most 4 strings - re-review 3) - a place only when keep() lets
    its name go, each of its states only when keep() lets that word go too (the stored [name, [states]] flattened)"""
    out = []
    for p in _lst(v):
        if not (isinstance(p, list) and p and isinstance(p[0], str) and keep("places", p[0])):
            continue
        states = p[1] if len(p) > 1 and isinstance(p[1], list) else p[1:]
        out.append([_clean(p[0], 80)] + [_clean(x, 80) for x in states if isinstance(x, str) and keep("places", x)][:3])
    return out


def _species_out(v, keep):
    """the line's species as a row carries them: each a list of at most 4 names, a name only when keep() lets it go"""
    out = []
    for sp in _lst(v):
        if isinstance(sp, list):
            got = [_clean(x, 80) for x in sp if isinstance(x, str) and keep("species", x)][:4]
            if got:
                out.append(got)
    return out


def row_of(r, reused=False):
    """a Smart finder item -> the row the index gets (only what may leave the PC - the module text). D28's STRICT default (the main PC,
    2026-11-22; the owner's answer can only loosen SHARED_TEXT): the thing's class (head) always; a name, a place, a species or the
    video's subject only as WHOLE words the source's own public title / channel / author already holds; must_show, the query and
    about never. reused: the item came from an older video - none of that video's words (re-review 8)"""
    e = {}
    with contextlib.suppress(ValueError, TypeError):
        e = json.loads(r.get("entry") or "{}") or {}
    w, h = int(r.get("w") or 0), int(r.get("h") or 0)
    keep = _words_out(r, reused)

    def own(key, n, v):
        return _clean(v, n) if keep(key, v) else ""
    ru = row_url(r.get("platform"), _txt(r.get("src_id"), 64), r.get("url"))   # (the link as the index stores it: the queue's key
    return {"platform": r.get("platform"), "src_id": _txt(r.get("src_id"), 64),     #  is the index's k - an upload finds its row)
            "url": ru[0] if ru else _txt(r.get("url"), 300),
            "from": round(float(r.get("src_from") or 0), 2), "to": round(float(r.get("src_to") or 0), 2),
            "total": round(float(r.get("total") or 0), 1), "kind": r.get("kind"),
            "title": _clean(r.get("title"), 200), "channel": _clean(r.get("channel"), 120), "author": _clean(r.get("author"), 120),
            "license": _clean(r.get("license"), 120), "lic": r.get("lic") or "unknown", "credit": _clean(r.get("credit"), 400),
            "niche": _shared_niche(r.get("niche")), "subject": own("subject", 120, r.get("subject")),
            "about": own("about", 120, r.get("about")), "head": _clean(r.get("head"), 120),
            "must_show": own("must_show", 300, r.get("must_show")), "query": own("query", 160, e.get("query")),
            "names": [_clean(x, 80) for x in _lst(r.get("names")) if isinstance(x, str) and keep("names", x)],
            "places": _places_out(r.get("places"), keep), "species": _species_out(r.get("species"), keep),
            "archive": 1 if r.get("archive") else 0, "dur": round(float(r.get("dur") or 0), 2), "w": w, "h": h,
            "orient": "port" if h > w else "land", "score": round(float(r.get("match") or 0), 4),
            "emb": _b64(r["emb"]), "emb_model": r.get("emb_model"), "emb_v": r.get("emb_v"), "vec": _b64(frame_vec(r["emb"])),
            "dhash": _txt(r.get("dhash"), 64), "pics": _lst(r.get("pics"), 8)}


def rows_for(slug):
    """the rows that finished video contributes -> (rows, {why: count of items left out})"""
    pairs, skipped = _rows_files(slug)
    return [row for row, _ in pairs], skipped


def _rows_files(slug):
    """the rows that finished video contributes, each with its library file (relative to the library, THIS PC only - never sent: the
    phase 3 upload of a free-licence row's file reads it) -> ([(row, file)], {why: count of items left out})"""
    from studio import smartlib as SL
    out, skipped = [], {}
    if not os.path.isfile(os.path.join(SL.LIB, "index.db")):
        return out, skipped
    root = os.path.join(SL.PROJ, slug)
    plan = _jr(os.path.join(root, "plan.json"), {})
    job = SL._job(slug, root)
    bad = SL.reuse_forbidden(plan, job, slug)
    if bad:
        return out, {f"the whole video: {bad}": 1}
    c = sqlite3.connect(os.path.join(SL.LIB, "index.db"), timeout=60)
    c.row_factory = sqlite3.Row
    try:
        items = [dict(x) for x in c.execute(      # (kept_lib: a reuse of the row this video's review kept - smartlib._put_item)
            "SELECT * FROM items WHERE project=? OR id IN (SELECT item FROM uses WHERE slug=? AND how IN ('kept', 'kept_lib') AND "
            "item > 0) ORDER BY id", (slug, slug))]
        pr = c.execute("SELECT niche FROM projects WHERE slug=?", (slug,)).fetchone()
    finally:
        c.close()
    niche = str((pr["niche"] if pr else "") or "")
    for r in items:
        why = why_not(r)
        if why:
            skipped[why] = skipped.get(why, 0) + 1
            continue
        reused = str(r.get("project") or "") != slug   # (re-review 8: a clip an older video kept carries none of that video's words;
        out.append((row_of(dict(r, niche=niche, head="") if reused else r, reused=reused), str(r.get("file") or "")))
#                                                        round 3, finding E: nor its niche or its thing's class - THIS video's niche)
        if len(out) >= VIDEO_MAX:
            break
    return out, skipped


# ---------------------------------------------------------------- the queue
def queue_video(slug, say=None):
    """a finished video's rows into the queue (new keys only) -> how many were queued. A free-licence row (redistributable) keeps
    its library file's name beside it in the queue ("local", this PC only - never in the row sent): phase 3 uploads that file"""
    say = say or (lambda m: None)
    if not active() or not sharing():
        return 0
    with _LOCK:
        off0 = _state().get("share_off")

        def gone():                                    # (S2's test, asked again before each write - the unlock fix list's SMALL-3)
            return not active() or not sharing() or _state().get("share_off") != off0
        pairs, skipped = _rows_files(slug)             # (the slow part: the library's rows and their checks)
        st = _state()                                  # (round 3, S2: read again right before the append and the save - the page's
        if not active() or not sharing() or st.get("share_off") != off0:   #  share-off runs in another process: once sharing went
            return 0                                   #  off nothing is written - no queue line, no 'since', its stamp kept)
        st.setdefault("since", time.time())
        rows = [row for row, _ in pairs]
        sent = st.get("sent") or {}
        have = {q.get("key") for q in _queue()}
        n, full, out = 0, False, []
        for row, f in pairs:
            k = key_of(row)
            if k in sent or k in have:
                continue
            if len(have) >= QUEUE_MAX:                 # (D19: a long offline spell - the rest waits for room, the video stays open)
                full = True
                break
            q = {"key": k, "at": round(time.time()), "row": row}
            if f and redistributable(row.get("license")):
                q["local"] = f
            out.append(json.dumps(q, ensure_ascii=False) + "\n")
            have.add(k)
            n += 1
        if gone():                                     # (SMALL-3: the page's share-off landed while the keys were read - nothing
            return 0                                   #  written: no queue line, no 'since', its stamp kept)
        if out:                                        # (D20: one write - a crash never leaves half a line behind)
            os.makedirs(_dir(), exist_ok=True)
            with open(_p("queue.jsonl"), "a", encoding="utf-8") as fh:
                fh.write("".join(out))
                fh.flush()
        vids = st.setdefault("videos", {})
        prev = vids.get(slug) if isinstance(vids.get(slug), dict) else {}
        waits = any(w.startswith("no current picture-check embedding") for w in skipped)
        tries = int(prev.get("tries") or 0) + (1 if waits else 0)
        vids[slug] = {"at": round(time.time()), "rows": len(rows), "queued": int(prev.get("queued") or 0) + n, "tries": tries,
                      "complete": not full and (not waits or tries >= EMB_TRIES)}
        if gone():                                     # (SMALL-3: ...or during the append - st is never saved)
            if not sharing():                          # (sharing off: share_off emptied the queue - anything in it came after it;
                with contextlib.suppress(OSError):     #  two calls that both straddle it never write each other's lines back)
                    os.remove(_p("queue.jsonl"))
                return 0
            mine = {json.loads(x)["key"] for x in out}   # (sharing on again, only the stamp moved: this call's own lines go)
            left = [q for q in _queue() if q.get("key") not in mine]
            if left:
                _rewrite("queue.jsonl", left)
            else:
                with contextlib.suppress(OSError):
                    os.remove(_p("queue.jsonl"))
            return 0
        _save_state(st)                                # ("complete": all its rows went - catch_up never scans it again, D19; an item
#                                                        still without its picture check after EMB_TRIES scans counts as done, S1)
    if n or skipped or full:
        say(f"[community] {n} clip(s) of this video queued for the community library"
            + (f" ({sum(skipped.values())} left out: " + "; ".join(f"{v}x {k}" for k, v in sorted(skipped.items())) + ")" if skipped else "")
            + (f" - the queue is full ({QUEUE_MAX} rows wait): the rest of this video goes after the next send" if full else ""))
    return n


def _queue_lines():
    try:
        with open(_p("queue.jsonl"), encoding="utf-8") as fh:
            return [ln for ln in fh.read().splitlines() if ln.strip()]
    except OSError:
        return []


def _queue(lines=None):
    """the queue's rows (dicts); a line that does not read (a truncated write) is dropped - never what stops the queue (D20)"""
    out = []
    for ln in _queue_lines() if lines is None else lines:
        with contextlib.suppress(ValueError, TypeError, AttributeError):
            q = json.loads(ln)
            if isinstance(q, dict) and q.get("key") and isinstance(q.get("row"), dict):
                out.append(q)
    return out


def _rewrite(name, items):
    """a queue file written whole (tmp + os.replace: never half a file)"""
    os.makedirs(_dir(), exist_ok=True)
    tmp = _p(f"{name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items))
    os.replace(tmp, _p(name))


def pending():
    return len(_queue())


def catch_up(say=None):
    """videos finished since this PC first had the feature on whose rows were not all queued (their picture check came later: a
    background step's embed pass) -> rows queued"""
    from studio import smartlib as SL
    if not active() or not sharing() or not os.path.isfile(os.path.join(SL.LIB, "index.db")):
        return 0
    st = _state()
    since = float(st.get("since") or time.time())
    done = {k for k, v in (st.get("videos") or {}).items() if isinstance(v, dict) and v.get("complete")}
    c = sqlite3.connect(os.path.join(SL.LIB, "index.db"), timeout=60)
    try:
        slugs = [r[0] for r in c.execute("SELECT slug FROM projects WHERE finished IS NOT NULL AND finished >= ?", (since,))]
    finally:
        c.close()
    return sum(queue_video(s, say) for s in slugs if s not in done)   # (D19: a video whose rows all went is never scanned again)


def flush(srv=None, say=None):
    """the queue to the index, in batches -> rows the server took. A refused licence / the day's limit / no server keeps them queued.
    S2: the background join's send runs in another process than the page's share-off - sharing is read again before anything is
    written back: turned off meanwhile = nothing more queued, the queue and the uploads stay dropped ("since" too)"""
    say = say or (lambda m: None)
    if not active() or not sharing() or not told():   # (D5: the member's share-off holds for what waited too; re-review 4: nothing
        return 0                                       #  goes before the member chose Keep sharing - it waits here)
    srv = srv or server()
    if srv is None:
        return 0
    with _LOCK:
        lines = _queue_lines()
        qs = _queue(lines)
        if not qs:
            if lines:                                  # (only lines that did not read: dropped - D20)
                _rewrite("queue.jsonl", [])
            return 0
        st = _state()
        off0 = st.get("share_off")
        day = time.strftime("%Y-%m-%d")
        if (st.get("day") or {}).get("d") != day:
            st["day"] = {"d": day, "n": 0}
        room = max(0, DAY_MAX - int(st["day"]["n"]))
        todo = qs[:room]
        sent_now, err, ups, now_sent, last_n, went_off = 0, None, [], {}, 0, False
        for k in range(0, len(todo), BATCH):
            if not sharing() or _state().get("share_off") != off0:
                went_off = True                        # (round 3, finding D: read before EVERY batch - the page's share-off, another
                break                                  #  process, stops the rest of this send)
            part = todo[k:k + BATCH]
            try:
                srv.contribute([q["row"] for q in part])
            except (Refused, Limited) as e:
                err = str(e)
                break
            except Exception as e:                     # noqa: BLE001 - the internet / the server: the queue waits for the next try
                err = f"{type(e).__name__}: {str(e)[:120]}"
                break
            for q in part:
                now_sent[q["key"]] = round(time.time())
                if q.get("local"):                     # (phase 3: a free-licence row's file goes up once its row is in the index)
                    ups.append({"key": q["key"], "kind": q["row"].get("kind"), "local": q["local"], "at": round(time.time())})
            sent_now += len(part)
            last_n = len(part)
            st["day"]["n"] += len(part)
        fresh = _state()                               # (S2: what another process wrote meanwhile - a share-off, a choice, a bad row)
        off = went_off or not sharing() or fresh.get("share_off") != off0
        sent = fresh.setdefault("sent", {})
        sent.update(now_sent)
        if len(sent) > SENT_KEEP:
            fresh["sent"] = dict(sorted(sent.items(), key=lambda kv: kv[1])[-SENT_KEEP:])
        fresh["day"] = st["day"]
        left = [] if off else [q for q in qs if q.get("key") not in fresh["sent"]]
        if off:
            err = ("sharing was turned off during this send" + (f" - at most {last_n} clip(s) of the batch under way went after it"
                                                                 if last_n else "") + " - nothing more goes, what waited was dropped")
        else:
            if ups:
                with open(_p("uploads.jsonl"), "a", encoding="utf-8") as fh:
                    fh.write("".join(json.dumps(u) + "\n" for u in ups))
            _rewrite("queue.jsonl", left)
        fresh["last_flush"] = {"at": round(time.time()), "sent": sent_now, "left": len(left), "error": err}
        _save_state(fresh)
    if sent_now or err:
        say(f"[community] {sent_now} clip(s) sent to the community library" + (f"; {len(left)} wait ({err})" if err else ""))
    return sent_now


def after_ingest(slug, say=None):
    """smartlib._join's last step (the join's background process): this video's rows + the ones that waited for their picture check
    into the queue, then one send, then the free-licence files of the rows sent (phase 3). Never raises (never what fails a
    background step)"""
    try:
        if not active():
            return 0
        queue_video(slug, say)
        catch_up(say)
        n = flush(say=say)
        upload_files(say=say)
        return n
    except Exception as e:                             # noqa: BLE001
        (say or _say)(f"[community] skipped ({type(e).__name__}: {str(e)[:100]})")
        return 0


# ---------------------------------------------------------------- phase 3: free-licence files on our server (R2)
def _ulines():
    """the free-licence files waiting to go up; a line that does not read is dropped - never what hides the others (D20)"""
    try:
        with open(_p("uploads.jsonl"), encoding="utf-8") as fh:
            lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    except OSError:
        return []
    out = []
    for ln in lines:
        with contextlib.suppress(ValueError, TypeError):
            u = json.loads(ln)
            if isinstance(u, dict) and u.get("key"):
                out.append(u)
    return out


def uploads_pending():
    return len(_ulines())


def host_clip(src, dest, max_s=HOST_MAX_S, height=HOST_H):
    """the hosted copy of a kept clip: its first max_s seconds, height px high (never up-scaled; even sizes), H.264 (libx264, CRF 23,
    yuv420p, +faststart), no sound - made with PyAV in this process -> dest"""
    import av
    with av.open(src) as ic:
        vs = ic.streams.video[0]
        rate = vs.average_rate or vs.guessed_rate or 30
        w0, h0 = vs.codec_context.width, vs.codec_context.height
        h = min(height, h0) // 2 * 2
        w = max(2, int(round(w0 * h / max(1, h0))) // 2 * 2)
        with av.open(dest, "w", format="mp4", options={"movflags": "+faststart"}) as oc:
            os_ = oc.add_stream("libx264", rate=rate)
            os_.width, os_.height, os_.pix_fmt = w, h, "yuv420p"
            os_.options = {"crf": "23", "preset": "veryfast"}
            from fractions import Fraction
            tb = 1 / Fraction(rate)                    # (one tick a frame: the output's own clock - never the source's time base)
            os_.codec_context.time_base = tb
            t0, n = None, 0
            for fr in ic.decode(vs):
                t = fr.time if fr.time is not None else n / float(rate)
                t0 = t if t0 is None else t0
                if t - t0 >= max_s:
                    break
                nf = fr.reformat(width=w, height=h, format="yuv420p")
                nf.pts, nf.time_base = n, tb           # (frame n at tick n: a gap or a jump in the source never reaches the copy)
                for pk in os_.encode(nf):
                    oc.mux(pk)
                n += 1
            for pk in os_.encode():
                oc.mux(pk)
    if not n:
        raise RuntimeError("the clip holds no picture")


def host_pic(src, dest, width=HOST_W_PIC):
    """the hosted copy of a kept picture: width px wide at most, JPEG (quality 88) -> dest"""
    from PIL import Image
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > width:
            im = im.resize((width, max(1, int(round(im.height * width / im.width)))), Image.LANCZOS)
        im.save(dest, "JPEG", quality=88)


def upload_files(srv=None, say=None, n=UPLOAD_RUN):
    """the free-licence files of rows the index took (uploads.jsonl, from flush): each one's hosted copy (host_clip / host_pic) up to
    the index, n at most this time -> files the index took. Refused / the day's limit / no network: the rest wait; a file the index
    will not hold (NotTaken) or one gone from the library is dropped"""
    say = say or (lambda m: None)
    if not active() or not sharing() or not told():
        return 0
    srv = srv or server()
    if srv is None:
        return 0
    from studio import smartlib as SL
    with _LOCK:
        todo = _ulines()
        if not todo:
            return 0
        off0 = _state().get("share_off")
        done, dropped, left, err = 0, 0, [], None
        for i, u in enumerate(todo):
            if err or done >= n:
                left.append(u)
                continue
            src = os.path.join(SL.LIB, *str(u.get("local") or "").split("/"))
            if not u.get("local") or not os.path.isfile(src):
                dropped += 1                           # (gone from the library since: nothing to send)
                continue
            video = u.get("kind") == "video"
            tmp = _p(f".up_{os.getpid()}_{i}.{'mp4' if video else 'jpg'}")
            try:
                try:
                    (host_clip if video else host_pic)(src, tmp)
                except Exception as e:                 # noqa: BLE001 - D18: THIS file could not be cut here - the others go on
                    u["cut_fails"] = int(u.get("cut_fails") or 0) + 1
                    if u["cut_fails"] >= CUT_TRIES:
                        dropped += 1                   # (tried in CUT_TRIES runs: dropped - never what blocks the others)
                    else:
                        left.append(u)
                    say(f"[community] a free-licence file could not be cut here ({type(e).__name__}: {str(e)[:80]})"
                        + (" - dropped" if u["cut_fails"] >= CUT_TRIES else " - tried again next time"))
                    continue
                if os.path.getsize(tmp) > FILE_MAX:
                    raise NotTaken(f"its hosted copy is larger than {FILE_MAX // (1024 * 1024)} MB")
                if not sharing() or _state().get("share_off") != off0:
                    err = "off"                        # (round 3, finding D: read before EVERY upload - the page's share-off stops
                    left.append(u)                     #  the rest: the line below drops what waited)
                    continue
                srv.upload(u["key"], tmp, "video/mp4" if video else "image/jpeg")
                done += 1
            except NotTaken:
                dropped += 1
            except (FilesOff, Refused, Limited) as e:  # (no file store yet / a refusal / the day's limit: every one waits, no more cuts)
                err = str(e)
                left.append(u)
            except Exception as e:                     # noqa: BLE001 - the internet / the server: next time
                err = f"{type(e).__name__}: {str(e)[:120]}"
                left.append(u)
            finally:
                with contextlib.suppress(OSError):
                    os.remove(tmp)
        st = _state()                                  # (S2: a share-off from the page meanwhile - another process: nothing written back)
        if not sharing() or st.get("share_off") != off0:
            left, err = [], ("sharing was turned off during this upload" + (" - at most 1 file (the one under way) went after it"
                                                                            if done else "") + " - nothing more goes, what waited was dropped")
        else:
            _rewrite("uploads.jsonl", left)
        st["last_upload"] = {"at": round(time.time()), "sent": done, "dropped": dropped, "left": len(left), "error": err}
        _save_state(st)
    if done or err:
        say(f"[community] {done} free-licence file(s) sent to the community library" + (f"; {len(left)} wait ({err})" if err else ""))
    return done


# ---------------------------------------------------------------- who asks (the licence's own proof - the check-in's signature)
_IDENT = None                # tests: lambda: (member hash, device code, licence id, signing key bytes)


def _ident():
    if _IDENT is not None:
        return _IDENT()
    import rona_license as L
    payload = L.check()
    with open(L.KEY_FILE, encoding="utf-8") as fh:
        code = fh.read().strip()
    return (L.member_hash(payload), L.device_code(), str(payload.get("id") or ""),
            hashlib.sha256(("rona-checkin|" + code).encode()).digest())


def auth_headers(body, method="POST", path=""):
    """the proof a request carries: the check-in's own identity + an HMAC over the method, the path and query (an upload's row key
    too - S6), this body and the time, with the check-in's key (the Worker checks it as it checks a check-in; nothing secret is sent)"""
    mh, dev, lid, key = _ident()
    ts = str(int(time.time()))
    msg = f"lib|{method}|{path}|{mh}|{dev}|{lid}|{ts}|{hashlib.sha256(body).hexdigest()}".encode()
    return {"x-rona-member": mh, "x-rona-device": dev, "x-rona-licence": lid, "x-rona-ts": ts,
            "x-rona-sig": hmac.new(key, msg, "sha256").hexdigest()[:40]}


def contributor_of(member):
    """the contributor hash the SERVER keeps for a member hash (never sent by the client, never returned)"""
    return hashlib.sha256(("rona-lib|" + str(member)).encode()).hexdigest()[:20]


# ---------------------------------------------------------------- the servers
def _no_redirect_opener(ctx):
    """an opener that never follows a redirect (RI3 M2b: a 3xx surfaces as an HTTPError - the licence's signed headers never go
    where the Worker itself did not answer)"""
    import urllib.request

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    return urllib.request.build_opener(_NoRedirect, *([urllib.request.HTTPSHandler(context=ctx)] if ctx is not None else []))


class HttpServer:
    """the owner's Worker (POST /lib/contribute, /lib/query, /lib/report): JSON in, JSON out, the licence's proof in the headers"""

    def __init__(self, base, app=""):
        self.base, self.app = str(base).rstrip("/"), app

    def _ctx(self):
        import ssl
        try:
            import truststore
            return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception:                              # noqa: BLE001
            return ssl.create_default_context() if self.base.startswith("https") else None

    def _post(self, path, obj, timeout=25, raw=None, ctype="application/json", max_bytes=None, deadline=None, redirects=True):
        import urllib.error, urllib.request
        from urllib.parse import urlsplit
        body = raw if raw is not None else json.dumps(obj, separators=(",", ":")).encode()
        u = urlsplit(self.base + path)
        sp = u.path + (f"?{u.query}" if u.query else "")   # (S6: what the Worker signs - its url.pathname + url.search)
        hd = {"content-type": ctype, "user-agent": "rona-communitylib/1"} | auth_headers(body, "POST", sp)
        if self.app:
            hd["x-rona-app"] = self.app
        req = urllib.request.Request(self.base + path, data=body, method="POST", headers=hd)
        try:
            cm = (urllib.request.urlopen(req, timeout=timeout, context=self._ctx()) if redirects
                  else _no_redirect_opener(self._ctx()).open(req, timeout=timeout))   # (RI3 M2b: a 3xx is an error, never followed)
            with cm as r:
                if max_bytes is None:
                    data = r.read(ANSWER_MAX + 1)      # (re-review 3: never an answer of any size held in memory)
                    if len(data) > ANSWER_MAX:
                        raise RuntimeError(f"the community library's answer is larger than {ANSWER_MAX // (1024 * 1024)} MB")
                else:                                  # (RI3 M2b: the call's own cap, and a deadline for the whole answer)
                    data, t_end = b"", (time.monotonic() + deadline) if deadline else None
                    while True:
                        ch = r.read(65536)
                        if not ch:
                            break
                        data += ch
                        if len(data) > max_bytes:
                            raise RuntimeError(f"the community library's answer is larger than {max_bytes} bytes")
                        if t_end is not None and time.monotonic() > t_end:
                            raise TimeoutError("the community library's answer took too long")
                return json.loads(data or b"{}")
        except urllib.error.HTTPError as e:
            msg = ""
            with contextlib.suppress(Exception):
                msg = (json.loads(e.read(4096) or b"{}") or {}).get("error") or ""   # (an error body: 4 KB read at most)
            if e.code == 403:                          # (D26: by its cause, never "refused this licence" for a clock that is off)
                raise Refused(f"the community library did not accept this request ({msg or 'HTTP 403'})") from None
            if e.code == 429:
                raise Limited(f"the community library's daily limit is reached ({msg or 'HTTP 429'}) - it resets tomorrow") from None
            if e.code in (404, 422):
                raise NotTaken(f"the community library: {msg or 'HTTP %d' % e.code}") from None
            if e.code == 501:
                raise FilesOff(f"the community library holds no files yet ({msg or 'HTTP 501'})") from None
            raise RuntimeError(f"the community library answered HTTP {e.code} {msg}".strip()) from None

    def upload(self, key, path, ctype):
        """phase 3: a free-licence row's hosted copy (the row by its key) -> {stored, have}"""
        from urllib.parse import quote
        with open(path, "rb") as fh:
            data = fh.read()
        return self._post("/upload?k=" + quote(key, safe=""), None, timeout=120, raw=data, ctype=ctype)

    def download_file(self, rid, dest):
        """phase 3: a row's hosted file -> dest (the index answers a signed link that lives 10 minutes; the file itself comes
        without the licence's headers). NotTaken = the row has no file"""
        import urllib.request
        got = self._post("/file", {"v": API_V, "id": int(rid)}, timeout=REPORT_S)   # (S4: the link - never a 25 s stall on the lane)
        url = str((got or {}).get("url") or "")
        if not url.startswith(("https://", "http://")):
            raise NotTaken("the community library answered no file link")
        req = urllib.request.Request(url, headers={"user-agent": "rona-communitylib/1"})
        n = 0
        with urllib.request.urlopen(req, timeout=120, context=self._ctx()) as r, open(dest, "wb") as fh:
            while True:
                ch = r.read(1 << 16)
                if not ch:
                    break
                n += len(ch)
                if n > FILE_MAX:
                    raise RuntimeError("the hosted file is larger than the index's own cap")
                fh.write(ch)
        return got

    def contribute(self, rows):
        return self._post("/contribute", {"v": API_V, "rows": rows})

    def shapes(self, rows, month):
        """RI3 M2b: POST /lib/shapes - this licence's month of scene-shape counts (studio/shapeshare.py's rows) -> {ok, stored}"""
        return self._post("/shapes", {"v": API_V, "m": month, "rows": rows}, timeout=REPORT_S, max_bytes=4096,
                          deadline=2 * REPORT_S, redirects=False)

    def shapes_get(self):
        """RI3 M2b: POST /lib/shapes/get - the published table (the Worker's daily snapshot) -> {v, cells}"""
        return self._post("/shapes/get", {"v": API_V}, timeout=REPORT_S, max_bytes=1024 * 1024, deadline=4 * REPORT_S,
                          redirects=False)

    def query(self, vec, niche="", lic="any", orient="land", kind="video", k=TOP_K):
        return (self._post("/query", {"v": API_V, "vec": _b64(vec), "niche": niche, "lic": lic, "orient": orient, "kind": kind,
                                       "k": int(k)}) or {}).get("rows") or []

    def report(self, rid, kind, timeout=REPORT_S):
        return self._post("/report", {"v": API_V, "id": int(rid), "kind": kind}, timeout=timeout)


# ---------------------------------------------------------------- reports without waiting (S4)
_BGQ = None                  # the owner's Worker's reports, sent by one background thread a process


def _report(srv, cid, kind):
    """a report (dead / wrong / licence / file / used) that never waits on the index: the owner's Worker hears it from one background
    thread (REPORT_S each, in order - a Worker that stops answering never stalls a download lane or the review redo, S4); a LOCAL
    store or a test's stand-in at once. Never raises"""
    global _BGQ
    try:
        if not isinstance(srv, HttpServer):
            srv.report(int(cid), str(kind))
            return
        import queue
        with _LOCK:
            if _BGQ is None:
                _BGQ = queue.Queue(maxsize=2000)
                threading.Thread(target=_bg_reports, name="community-reports", daemon=True).start()
                import atexit
                atexit.register(reports_drain, 10)
        _BGQ.put_nowait((srv, int(cid), str(kind)))
    except Exception:                                  # noqa: BLE001 - a full queue / a refusal: a report is never what fails a shot
        pass


def _bg_reports():
    quiet_until = 0.0
    while True:
        srv, cid, kind = _BGQ.get()
        try:
            if time.time() >= quiet_until:
                srv.report(cid, kind, timeout=REPORT_S)
        except (Refused, Limited, NotTaken):
            pass
        except Exception:                              # noqa: BLE001 - no answer: the next minute's reports are dropped, never queued up
            quiet_until = time.time() + 60
        finally:
            _BGQ.task_done()


def reports_drain(timeout=10):
    """the reports still queued sent (at most timeout s) - a round's end, the process's end -> True when none is left"""
    q, t0 = _BGQ, time.time()
    while q is not None and q.unfinished_tasks and time.time() - t0 < timeout:
        time.sleep(0.05)
    return q is None or not q.unfinished_tasks


class LocalServer:
    """the Worker's own rules in a folder (lib.db) - the FAKE / local server: the selftests and the 2-project test (RONA_COMMUNITY_DIR),
    never a shared server. The owner's Worker (rona-admin owner/communitylib/worker_lib.js) is the same contract on Cloudflare (D1 +
    Vectorize): every rule here is there too - keep both in step"""
    HIDE_AT = 2               # distinct members' dead (or wrong) reports that hide a row
    CONTRIB_DAY = 1000        # rows a licence may add a day
    QUERY_DAY = 5000          # queries a licence may make a day
    ROW_MAX = 200             # rows a request
    SERVED_DAYS = 7           # a report needs a row the index served to that member this lately (D11); the log is pruned after (S5)
    USED_DAYS = 30            # "used" votes kept this long - the uses window: a purge still takes them back - then pruned (S5)
    REPORTS_MIN = 20          # "used" votes a member may send a day: that day's queries, this many at least (D11)
    REPORTS_DAY = 50          # dead / wrong / licence / file reports a member may send a day (re-review 6: two memberships hid 5,000)
    FILES_DAY = 300           # hosted files a licence may add a day (phase 3)
    FILE_BYTES_DAY = 2 * 1024 ** 3

    def __init__(self, root, member=None, revoked=()):
        self.root = root
        self.member = member
        self.revoked = set(revoked)
        os.makedirs(root, exist_ok=True)
        with self._c() as c:
            c.executescript(LOCAL_SCHEMA)
            for sql in ("ALTER TABLE lib_items ADD COLUMN file_by TEXT", "ALTER TABLE lib_items ADD COLUMN file_sha TEXT",
                        "ALTER TABLE lib_keepers ADD COLUMN emb TEXT", "ALTER TABLE lib_items ADD COLUMN made_by TEXT",
                        "ALTER TABLE lib_keepers ADD COLUMN lic TEXT", "ALTER TABLE lib_keepers ADD COLUMN license TEXT",
                        "ALTER TABLE lib_keepers ADD COLUMN credit TEXT"):        # (a store made before D3 / re-review 7a)
                with contextlib.suppress(sqlite3.OperationalError):
                    c.execute(sql)

    @contextlib.contextmanager
    def _c(self):
        c = sqlite3.connect(os.path.join(self.root, "lib.db"), timeout=60)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()

    def _who(self):
        m = self.member if self.member is not None else _ident()[0]
        if not m or m in self.revoked:
            raise Refused("the community library refused this licence (revoked)")
        return contributor_of(m)

    def _rate(self, c, who, what, n, cap):
        """the day's count goes up only while it stays within cap - ONE statement (re-review 3: a check, then a write, let parallel
        requests past every cap; the Worker's rate() the same) -> raises Limited"""
        day = time.strftime("%Y-%m-%d")
        got = []
        if 0 <= n <= cap:
            got = c.execute("INSERT INTO lib_rate (who, day, what, n) VALUES (?,?,?,?) ON CONFLICT(who, day, what) DO UPDATE SET "
                            "n=n+excluded.n WHERE lib_rate.n+excluded.n<=? RETURNING n", (who, day, what, n, cap)).fetchall()
        if not got:
            raise Limited(f"the community library's daily limit for this licence ({what}: {cap} a day)")

    SHAPE_SENDS_DAY, SHAPE_GETS_DAY, SHAPE_BAD_DAY = 4, 20, 200   # (RI3 M2b: the Worker's shapeSendsPerDay / GetsPerDay / BadPerDay)

    def _shapes_who(self):
        """a licence's shapes id (the Worker's shapesOf): sha256("rona-shapes|" + member)[:20] - never the clips' contributor id"""
        m = self.member if self.member is not None else _ident()[0]
        if not m or m in self.revoked:
            raise Refused("the community library refused this licence (revoked)")
        return hashlib.sha256(("rona-shapes|" + m).encode("utf-8")).hexdigest()[:20]

    def shapes(self, rows, month):
        """the Worker's POST /lib/shapes (keep both in step): this PC's current or previous month, at most 200 rows, each clean
        (shapeshare.clean_cell), one a cell - any bad part refuses the whole send (RuntimeError: the Worker's 400) and counts under
        its own daily cap; then the licence's whole month is REPLACED -> {ok, stored}"""
        from studio import shapeshare as SS
        who = self._shapes_who()
        with self._c() as c:
            def bad(why):
                self._rate(c, who, "shapes_bad", 1, self.SHAPE_BAD_DAY)
                c.commit()
                raise RuntimeError(f"the community library answered HTTP 400 {why}")
            if not (isinstance(month, str) and SS._MONTH.fullmatch(month) and month in SS.months()):
                bad("month")
            if not isinstance(rows, list) or len(rows) > SS.ROWS_MAX:
                bad("rows")
            clean, seen = [], set()
            for r in rows:
                x = SS.clean_cell(r)
                if not x or (x["t"], x["k"], x["s"]) in seen:
                    bad("row")
                seen.add((x["t"], x["k"], x["s"]))
                clean.append(x)
            self._rate(c, who, "shapes", 1, self.SHAPE_SENDS_DAY)
            c.execute("DELETE FROM lib_shapes WHERE who=? AND month=?", (who, month))
            c.executemany("INSERT INTO lib_shapes (who, month, t, k, s, kp, rp, rm) VALUES (?,?,?,?,?,?,?,?)",
                          [(who, month, x["t"], x["k"], x["s"], x["kp"], x["rp"], x["rm"]) for x in clean])
        return {"ok": True, "stored": len(clean)}

    def shapes_get(self):
        """the Worker's POST /lib/shapes/get: the published table (shapeshare.publish - the same rules) -> {v, cells}. The Worker
        answers a daily snapshot; this local store answers live (its tests)"""
        from studio import shapeshare as SS
        who = self._shapes_who()
        with self._c() as c:
            self._rate(c, who, "shapes_get", 1, self.SHAPE_GETS_DAY)
            m0, m1 = SS.months()[:2]
            rows = [dict(r) for r in c.execute("SELECT who, t, k, s, kp, rp, rm FROM lib_shapes WHERE month IN (?, ?)", (m0, m1))]
        return {"v": API_V, "cells": SS.publish(rows)}

    def contribute(self, rows):
        """rows a member's review kept -> {added, known, skipped}. Each row cleaned by the index itself first (clean_row: its link built
        here, its words and lists cut, its frames strict base64 - re-review 2 / 3 / 8). A known row gains a keeper with that keeper's
        own licence claim (re-review 7a) - one whose claim contradicts a free row's is a 'licence' report and its file goes"""
        who = self._who()
        rows = list(rows or [])
        if len(rows) > self.ROW_MAX:
            raise ValueError(f"at most {self.ROW_MAX} rows a request")
        added = known = skipped = 0
        now, clean = int(time.time()), []
        for row in rows:
            got, bad = clean_row(row)
            if bad:
                skipped += 1
            else:
                clean.append(got)
        with self._c() as c:
            self._rate(c, who, "rows", len(rows), self.CONTRIB_DAY)
            self._rate(c, who, "row_bytes", sum(_row_bytes(x) for x in clean), ROW_BYTES_DAY)
            since = time.strftime("%Y-%m-%d", time.localtime(time.time() - self.SERVED_DAYS * 86400))
            capped = False
            for row in clean:
                k = key_of(row)
                kemb = row["emb"] if redistributable(row["license"]) else None   # (S9: a keeper's frames only where a file needs them)
                got = c.execute("SELECT id, license, file_size FROM lib_items WHERE k=?", (k,)).fetchone()
                if not got:
                    new = self._insert(c, k, row, now, who)
                    if new is not None:
                        c.execute("INSERT INTO lib_keepers (item, who, at, emb, lic, license, credit) VALUES (?,?,?,?,?,?,?)",
                                  (new, who, now, None, row["lic"], row["license"], row["credit"]))   # (S9: the creator's frames
                        added += 1                                                                    #  are the row's own)
                        continue
                    got = c.execute("SELECT id, license, file_size FROM lib_items WHERE k=?", (k,)).fetchone()   # (round 3, low e:
                    if not got:                                       #  another member's request made that key meanwhile - this one
                        skipped += 1                                  #  keeps it, never an error after both were charged)
                        continue
                rid = got["id"]
                if c.execute("INSERT OR IGNORE INTO lib_keepers (item, who, at, emb, lic, license, credit) VALUES (?,?,?,?,?,?,?)",
                             (rid, who, now, kemb, row["lic"], row["license"], row["credit"])).rowcount:
                    c.execute("UPDATE lib_items SET kept_by=(SELECT COUNT(*) FROM lib_keepers WHERE item=?) WHERE id=?", (rid, rid))
                    if (redistributable(got["license"]) and not redistributable(row["license"]) and not capped
                            and c.execute("SELECT 1 FROM lib_served WHERE who=? AND item=? AND day >= ?", (who, rid, since)).fetchone()):
                        if self._counted(c, who, "reports", 1, self.REPORTS_DAY):   # (re-review 7a: a keeper whose licence contradicts
                            self._mark(c, rid, who, "wrong", now)                   #  the row's = a 'licence' report and its file goes -
                            if int(got["file_size"] or 0) > 0:                      #  round 3, must-fix 6: only from a contributor that
                                self._drop_file(c, rid)                             #  row was SERVED to lately, within the day's 50
                        else:                                                       #  reports; else its keeper row with its own claim,
                            capped = True                                           #  no vote, the file kept)
                known += 1
        return {"added": added, "known": known, "skipped": skipped}

    def _counted(self, c, who, what, n, cap):
        """_rate that answers -> True (counted), False (over the day's cap: nothing counted)"""
        try:
            self._rate(c, who, what, n, cap)
            return True
        except Limited:
            return False

    def _insert(self, c, k, row, now, who):
        """a new row (round 3, low e: ON CONFLICT(k) DO NOTHING - the Worker's the same) -> its id, or None (that key exists now)"""
        got = c.execute(
            "INSERT INTO lib_items (k, platform, src_id, url, t_from, t_to, total, kind, title, channel, author, license, lic, "
            "credit, niche, subject, about, head, must_show, query, names, places, species, archive, dur, w, h, orient, score, "
            "emb, emb_model, emb_v, vec, dhash, pics, kept_by, added, made_by) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?) ON CONFLICT(k) DO NOTHING RETURNING id",
            (k, row["platform"], row["src_id"], row["url"], row["from"], row["to"], row["total"], row["kind"], row["title"],
             row["channel"], row["author"], row["license"], row["lic"], row["credit"], row["niche"], row["subject"],
             row["about"], row["head"], row["must_show"], row["query"], json.dumps(row["names"]), json.dumps(row["places"]),
             json.dumps(row["species"]), row["archive"], row["dur"], row["w"], row["h"], row["orient"], row["score"],
             row["emb"], row["emb_model"], row["emb_v"], _unb64(row["vec"]), row["dhash"], json.dumps(row["pics"]), now, who)
        ).fetchone()
        return got["id"] if got else None

    def query(self, vec, niche="", lic="any", orient="land", kind="video", k=TOP_K):
        who = self._who()
        q = array.array("f")
        q.frombytes(bytes(vec))
        cut = time.strftime("%Y-%m-%d", time.localtime(time.time() - 30 * 86400))
        with self._c() as c:
            self._rate(c, who, "query", 1, self.QUERY_DAY)
            c.execute("INSERT INTO lib_queries (day, niche, n) VALUES (?,?,1) ON CONFLICT(day, niche) DO UPDATE SET n=n+1",
                      (time.strftime("%Y-%m-%d"), niche or ""))
            sql, args = "SELECT * FROM lib_items WHERE hidden=0 AND kind=?", [kind]
            if lic == "cc":
                sql += " AND lic='cc'"
            if orient in ("land", "port"):
                sql += " AND orient=?"
                args.append(orient)
            rows = [dict(r) for r in c.execute(sql, args)]
            recent = {r["item"]: r["n"] for r in c.execute("SELECT item, SUM(n) AS n FROM lib_uses WHERE day >= ? GROUP BY item", (cut,))}
        scored = []
        for r in rows:
            v = array.array("f")
            v.frombytes(r["vec"] or b"")
            if len(v) != len(q):
                continue
            sim = sum(a * b for a, b in zip(q, v))
            rank = (sim + (NICHE_W if niche and r["niche"] == niche else 0.0)
                    + KEPT_W * min(max(int(r["kept_by"] or 1) - 1, 0), 4) / 4)          # (S7: more keepers, a little up)
            scored.append((rank, sim, r))
        scored.sort(key=lambda x: (-x[0], x[2]["id"]))
        top = scored[:max(1, min(int(k), 50))]
        checks = {}
        with self._c() as c:
            day = time.strftime("%Y-%m-%d")
            c.executemany("INSERT OR IGNORE INTO lib_served (who, item, day) VALUES (?,?,?)", [(who, r["id"], day) for _, _, r in top])
            for _, _, r in top:
                if int(r.get("file_size") or 0) > 0:
                    chk = self._hostable(c, r["id"])
                    if chk:
                        checks[r["id"]] = chk
        return [public_row(r, recent.get(r["id"], 0), sim, checks.get(r["id"])) for _, sim, r in top]

    def _mark(self, c, rid, who, kind, now):
        """a dead / wrong vote: the row is hidden for every member at HIDE_AT distinct members -> hidden"""
        c.execute("INSERT OR IGNORE INTO lib_reports (item, who, kind, at) VALUES (?,?,?,?)", (rid, who, kind, now))
        n = c.execute("SELECT COUNT(DISTINCT who) FROM lib_reports WHERE item=? AND kind=?", (rid, kind)).fetchone()[0]
        c.execute(f"UPDATE lib_items SET {'dead_reports' if kind == 'dead' else 'wrong_reports'}=? WHERE id=?", (n, rid))
        if n < self.HIDE_AT:
            return False
        c.execute("UPDATE lib_items SET hidden=1, flags=CASE WHEN flags='owner' THEN flags ELSE ? END WHERE id=?", (kind, rid))
        return True

    def _recount(self, c, rid):
        """a row's dead / wrong counts from the reports that are left; one reports hid and now under HIDE_AT is shown again - never one
        the owner hid (re-review 6) -> True when it was un-hidden"""
        c.execute("UPDATE lib_items SET dead_reports=(SELECT COUNT(DISTINCT who) FROM lib_reports WHERE item=lib_items.id AND "
                  "kind='dead'), wrong_reports=(SELECT COUNT(DISTINCT who) FROM lib_reports WHERE item=lib_items.id AND kind='wrong') "
                  "WHERE id=?", (rid,))
        return bool(c.execute("UPDATE lib_items SET hidden=0, flags=NULL WHERE id=? AND hidden=1 AND (flags IS NULL OR flags<>'owner') "
                              "AND dead_reports<? AND wrong_reports<?", (rid, self.HIDE_AT, self.HIDE_AT)).rowcount)

    def report(self, rid, kind):
        """dead / wrong / licence (= wrong) / file (its hosted copy is not its picture: 2 members drop the FILE, never the row) /
        used (once per member a day) - only for a row served to that member lately (D11); REPORTS_DAY dead / wrong / licence / file
        reports a member a day (re-review 6), "used" votes up to that day's queries"""
        who = self._who()
        if kind not in ("dead", "wrong", "used", "licence", "file"):
            raise ValueError("kind is dead, wrong, licence, file or used")
        now, day = int(time.time()), time.strftime("%Y-%m-%d")
        with self._c() as c:
            if not c.execute("SELECT 1 FROM lib_items WHERE id=?", (int(rid),)).fetchone():
                return {"ok": False}
            since = time.strftime("%Y-%m-%d", time.localtime(time.time() - self.SERVED_DAYS * 86400))
            if not c.execute("SELECT 1 FROM lib_served WHERE who=? AND item=? AND day >= ?", (who, int(rid), since)).fetchone():
                raise NotTaken("the community library: that row was not served to this licence lately")
            if kind == "used":
                q = c.execute("SELECT n FROM lib_rate WHERE who=? AND day=? AND what='query'", (who, day)).fetchone()
                self._rate(c, who, "used", 1, max(self.REPORTS_MIN, int(q["n"]) if q else 0))
                if c.execute("INSERT OR IGNORE INTO lib_used (item, who, day) VALUES (?,?,?)", (int(rid), who, day)).rowcount:
                    c.execute("INSERT INTO lib_uses (item, day, n) VALUES (?,?,1) ON CONFLICT(item, day) DO UPDATE SET n=n+1",
                              (int(rid), day))
                    c.execute("UPDATE lib_items SET uses=uses+1, last_used=? WHERE id=?", (now, int(rid)))
                return {"ok": True, "hidden": False}
            self._rate(c, who, "reports", 1, self.REPORTS_DAY)
            if kind == "file":
                c.execute("INSERT OR IGNORE INTO lib_reports (item, who, kind, at) VALUES (?,?,?,?)", (int(rid), who, "file", now))
                n = c.execute("SELECT COUNT(DISTINCT who) FROM lib_reports WHERE item=? AND kind='file'", (int(rid),)).fetchone()[0]
                if n >= self.HIDE_AT:
                    self._drop_file(c, int(rid))
                return {"ok": True, "hidden": False, "file_dropped": n >= self.HIDE_AT}
            hidden = self._mark(c, int(rid), who, "wrong" if kind == "licence" else kind, now)   # (D10: a row whose real licence
        return {"ok": True, "hidden": hidden}                                                   #  is not the one it says is wrong)

    def _hostable(self, c, rid):
        """re-review 7a: a hosted copy is served only while the row's creator AND an INDEPENDENT keeper - neither the creator nor the
        file's uploader - both claimed a licence that lets it be passed on -> that keeper's frames (the taking PC compares the copy
        with them - D3), or None (no copy served)"""
        r = c.execute("SELECT license, made_by, file_by FROM lib_items WHERE id=?", (int(rid),)).fetchone()
        if not r or not redistributable(r["license"]):
            return None
        kps = [dict(x) for x in c.execute("SELECT who, emb, license FROM lib_keepers WHERE item=? ORDER BY at, who", (int(rid),))]
        maker = r["made_by"] or (kps[0]["who"] if kps else None)
        for kp in kps:
            if kp["who"] not in (maker, r["file_by"]) and kp["emb"] and redistributable(kp["license"]):
                return kp["emb"]
        return None

    def _fpath(self, rid):
        return os.path.join(self.root, "files", f"{int(rid)}.bin")

    def upload(self, key, path, ctype):
        """phase 3 (the Worker's /lib/upload): a free-licence row's hosted copy, from a member who KEPT that row and whose own licence
        claim lets it be passed on (re-review 7a) -> {stored, have}. NotTaken: no such row, not such a keeper, not a free licence, the
        wrong type, too big"""
        who = self._who()
        with open(path, "rb") as fh:
            data = fh.read()
        with self._c() as c:
            r = c.execute("SELECT id, kind, license, file_size, hidden FROM lib_items WHERE k=?", (str(key),)).fetchone()
            why = file_refusal(r, data, ctype)
            kp = c.execute("SELECT license FROM lib_keepers WHERE item=? AND who=?", (r["id"], who)).fetchone() if r else None
            if not why and not kp:
                why = "only a member whose review kept that row may send its file"
            elif not why and not redistributable(kp["license"]):
                why = "only a keeper whose own licence claim lets the file be passed on may send it"
            if why:
                raise NotTaken(f"the community library: {why}")
            if int(r["file_size"] or 0) > 0:
                return {"stored": False, "have": True}
            self._rate(c, who, "files", 1, self.FILES_DAY)
            self._rate(c, who, "file_bytes", len(data), self.FILE_BYTES_DAY)
            os.makedirs(os.path.join(self.root, "files"), exist_ok=True)
            with open(self._fpath(r["id"]), "wb") as fh:
                fh.write(data)
            c.execute("UPDATE lib_items SET file_type=?, file_size=?, file_at=?, file_by=?, file_sha=? WHERE id=?",
                      (ctype, len(data), int(time.time()), who, hashlib.sha256(data).hexdigest(), r["id"]))
        return {"stored": True, "have": True}

    def download_file(self, rid, dest):
        """phase 3 (the Worker's /lib/file + its signed link): the row's hosted file -> dest, only while it is hostable (_hostable).
        NotTaken = no file"""
        self._who()
        with self._c() as c:
            r = c.execute("SELECT file_type, file_size, hidden FROM lib_items WHERE id=?", (int(rid),)).fetchone()
            host = bool(r) and self._hostable(c, int(rid)) is not None
        if not r or r["hidden"] or not int(r["file_size"] or 0) or not host or not os.path.isfile(self._fpath(rid)):
            raise NotTaken("the community library: no file for that row")
        import shutil
        shutil.copyfile(self._fpath(rid), dest)
        return {"type": r["file_type"], "size": int(r["file_size"])}

    # (the owner's tools - never a member's request)
    def _drop_file(self, c, rid):
        with contextlib.suppress(OSError):
            os.remove(self._fpath(rid))
        c.execute("UPDATE lib_items SET file_type=NULL, file_size=0, file_at=NULL, file_by=NULL, file_sha=NULL WHERE id=?", (rid,))
        c.execute("DELETE FROM lib_reports WHERE item=? AND kind='file'", (rid,))

    def purge(self, who):
        """everything one contributor hash added (a revoked member): rows only they kept go (their hosted files too); rows others
        kept lose that keeper; every file they sent goes, also on a row others keep (D3); their reports go and every row they
        reported is counted again - one their reports hid is shown again unless the owner hid it; their "used" votes come off the rows'
        uses (re-review 6). Row by row, its keeper row last: a purge cut off half-way is run again (D17)"""
        with self._c() as c:
            reported = [r["item"] for r in c.execute("SELECT DISTINCT item FROM lib_reports WHERE who=?", (who,))]
            used = [(r["item"], r["day"]) for r in c.execute("SELECT item, day FROM lib_used WHERE who=?", (who,))]
            items = [r["item"] for r in c.execute("SELECT item FROM lib_keepers WHERE who=?", (who,))]
            gone = kept = 0
            for rid in items:
                n = c.execute("SELECT COUNT(*) FROM lib_keepers WHERE item=? AND who<>?", (rid, who)).fetchone()[0]
                if n:
                    c.execute("UPDATE lib_items SET kept_by=? WHERE id=?", (n, rid))
                    kept += 1
                else:
                    c.execute("DELETE FROM lib_items WHERE id=?", (rid,))
                    with contextlib.suppress(OSError):
                        os.remove(self._fpath(rid))
                    gone += 1
                c.execute("DELETE FROM lib_keepers WHERE item=? AND who=?", (rid, who))
            theirs = [r["id"] for r in c.execute("SELECT id FROM lib_items WHERE file_by=?", (who,))]
            for rid in theirs:
                self._drop_file(c, rid)
            for item, day in used:
                c.execute("UPDATE lib_uses SET n=MAX(0, n-1) WHERE item=? AND day=?", (item, day))
                c.execute("UPDATE lib_items SET uses=MAX(0, uses-1) WHERE id=?", (item,))
            for tb in ("lib_reports", "lib_served", "lib_used"):
                c.execute(f"DELETE FROM {tb} WHERE who=?", (who,))
            back = sum(1 for rid in reported if self._recount(c, rid))
        return {"rows_removed": gone, "rows_kept_by_others": kept, "files_removed": len(theirs), "reports_removed": len(reported),
                "unhidden": back, "uses_removed": len(used)}

    def hidden(self, before=None, limit=100):
        """the rows reports (or the owner) hid, newest first, a page at a time: before = the last id of the page before (re-review 6:
        the Worker listed 500 at most)"""
        limit = max(1, min(int(limit or 100), 500))
        sql = ("SELECT id, platform, src_id, url, title, flags, dead_reports, wrong_reports, kept_by FROM lib_items WHERE hidden=1"
               + (" AND id<?" if before else "") + " ORDER BY id DESC LIMIT ?")
        with self._c() as c:
            return [dict(r) for r in c.execute(sql, ([int(before)] if before else []) + [limit])]

    def unhide(self, rid):
        with self._c() as c:
            c.execute("UPDATE lib_items SET hidden=0, flags=NULL, dead_reports=0, wrong_reports=0 WHERE id=?", (int(rid),))
            c.execute("DELETE FROM lib_reports WHERE item=? AND kind IN ('dead', 'wrong')", (int(rid),))
        return {"ok": True}

    def unhide_by(self, who):
        """the owner's bulk un-hide (re-review 6): every dead / wrong report of one reporter dropped, each row it touched counted again
        - one those reports hid is shown again (never a row the owner hid) -> {reports_removed, unhidden}"""
        with self._c() as c:
            items = [r["item"] for r in c.execute("SELECT DISTINCT item FROM lib_reports WHERE who=? AND kind IN ('dead', 'wrong')",
                                                  (who,))]
            c.execute("DELETE FROM lib_reports WHERE who=? AND kind IN ('dead', 'wrong')", (who,))
            back = sum(1 for rid in items if self._recount(c, rid))
        return {"reports_removed": len(items), "unhidden": back}

    def hide(self, rid):
        """the owner hides a row himself: flags 'owner' - no purge or recount shows it again (re-review 6)"""
        with self._c() as c:
            c.execute("UPDATE lib_items SET hidden=1, flags='owner' WHERE id=?", (int(rid),))
        return {"ok": True}

    def drop_file(self, rid):
        """the owner drops a row's hosted file (a keeper may send it again - D3)"""
        with self._c() as c:
            self._drop_file(c, int(rid))
        return {"ok": True}

    def prune(self):
        """S5 (the Worker's weekly cron the same): the served log after SERVED_DAYS (no report needs an older one), the "used" votes
        after USED_DAYS (the uses window) - never a per-member log kept for good -> rows removed"""
        d = lambda n: time.strftime("%Y-%m-%d", time.localtime(time.time() - n * 86400))   # noqa: E731
        with self._c() as c:
            a = c.execute("DELETE FROM lib_served WHERE day < ?", (d(self.SERVED_DAYS),)).rowcount
            b = c.execute("DELETE FROM lib_used WHERE day < ?", (d(self.USED_DAYS),)).rowcount
        return a + b

    def heat(self):
        """rows and queries per niche (the owner's heat map)"""
        with self._c() as c:
            rows = {r["niche"]: r["n"] for r in c.execute("SELECT niche, COUNT(*) AS n FROM lib_items WHERE hidden=0 GROUP BY niche")}
            qs = {r["niche"]: r["n"] for r in c.execute("SELECT niche, SUM(n) AS n FROM lib_queries GROUP BY niche")}
        return {k: {"rows": rows.get(k, 0), "queries": qs.get(k, 0)} for k in sorted(set(rows) | set(qs))}


LOCAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS lib_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT, k TEXT NOT NULL UNIQUE, platform TEXT NOT NULL, src_id TEXT, url TEXT NOT NULL,
  t_from REAL, t_to REAL, total REAL, kind TEXT NOT NULL, title TEXT, channel TEXT, author TEXT, license TEXT, lic TEXT NOT NULL,
  credit TEXT, niche TEXT DEFAULT '', subject TEXT, about TEXT, head TEXT, must_show TEXT, query TEXT, names TEXT, places TEXT,
  species TEXT, archive INTEGER DEFAULT 0, dur REAL, w INTEGER, h INTEGER, orient TEXT, score REAL,
  emb TEXT NOT NULL, emb_model TEXT NOT NULL, emb_v INTEGER NOT NULL, vec BLOB, dhash TEXT, pics TEXT,
  kept_by INTEGER NOT NULL DEFAULT 1, uses INTEGER NOT NULL DEFAULT 0, dead_reports INTEGER NOT NULL DEFAULT 0,
  wrong_reports INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0, flags TEXT, added INTEGER NOT NULL, last_used INTEGER,
  file_type TEXT, file_size INTEGER NOT NULL DEFAULT 0, file_at INTEGER, file_by TEXT, file_sha TEXT, made_by TEXT);
CREATE TABLE IF NOT EXISTS lib_keepers (item INTEGER NOT NULL, who TEXT NOT NULL, at INTEGER NOT NULL, emb TEXT, lic TEXT, license TEXT,
  credit TEXT, PRIMARY KEY (item, who));
CREATE TABLE IF NOT EXISTS lib_reports (item INTEGER NOT NULL, who TEXT NOT NULL, kind TEXT NOT NULL, at INTEGER NOT NULL,
  PRIMARY KEY (item, who, kind));
CREATE TABLE IF NOT EXISTS lib_uses (item INTEGER NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (item, day));
CREATE TABLE IF NOT EXISTS lib_rate (who TEXT NOT NULL, day TEXT NOT NULL, what TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (who, day, what));
CREATE TABLE IF NOT EXISTS lib_queries (day TEXT NOT NULL, niche TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, niche));
CREATE TABLE IF NOT EXISTS lib_served (who TEXT NOT NULL, item INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY (who, item, day));
CREATE TABLE IF NOT EXISTS lib_used (item INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (item, who, day));
CREATE TABLE IF NOT EXISTS lib_shapes (who TEXT NOT NULL, month TEXT NOT NULL, t TEXT NOT NULL, k TEXT NOT NULL, s TEXT NOT NULL,
  kp INTEGER NOT NULL, rp INTEGER NOT NULL, rm INTEGER NOT NULL, PRIMARY KEY (who, month, t, k, s));
"""


def check_row(row):
    """the server's own test of a contributed row (the Worker's checkRow the same) -> why it is refused, or None"""
    if not isinstance(row, dict):
        return "not a row"
    try:
        if len(json.dumps(row, separators=(",", ":"))) > ROW_BYTES:   # (re-review 3: no field of any size)
            return "too big"
    except (TypeError, ValueError):
        return "not a row"
    if row.get("platform") not in PUBLIC:
        return "not a public source"
    if not re.match(r"https?://", str(row.get("url") or "")) or len(str(row.get("url"))) > 300:
        return "no public link"
    if row.get("kind") not in ("video", "image") or row.get("lic") not in ("cc", "standard", "unknown"):
        return "kind / licence"
    try:
        a, b = float(row.get("from") or 0), float(row.get("to") or 0)
    except (TypeError, ValueError):
        return "window"
    if row.get("kind") == "video" and not (0 <= a < b <= a + 600):
        return "window"
    emb = _unb64(row.get("emb"))
    if not emb or len(emb) % (EMB_DIM * 4) or len(emb) > EMB_DIM * 4 * 8 or len(_unb64(row.get("vec"))) != EMB_DIM * 4:
        return "embedding"
    if not row.get("emb_model") or not isinstance(row.get("emb_v"), int):
        return "embedding model"
    if any(k in row for k in FORBIDDEN_KEYS):
        return "a private field"

    def words(x):
        return isinstance(x, list) and 0 < len(x) <= LIST_WORDS and all(isinstance(w, str) and len(w) <= WORD_MAX for w in x)
    for key, good, most in (("names", lambda x: isinstance(x, str) and len(x) <= WORD_MAX, LIST_MAX),   # (D23 / re-review 3: a list
                            ("places", words, LIST_MAX), ("species", words, LIST_MAX),                    #  that does not read or is
                            ("pics", lambda x: isinstance(x, str) and len(x) <= 64, 8)):                   #  too big never reaches
        v = row.get(key)                                                                                    #  the index)
        if v is not None and not (isinstance(v, list) and len(v) <= most and all(good(x) for x in v)):
            return key
    return None


_SRC_ANY = re.compile(r"^[A-Za-z0-9._:~/-]{1,64}\Z")   # (the text's very end: '$' let an id ending in a newline through - SMALL-4)
_HOSTS = {"vimeo": ("vimeo.com",), "archive": ("archive.org",), "pexels": ("pexels.com",), "pixabay": ("pixabay.com",),
          "openverse": ("openverse.org",)}


def row_url(platform, src_id, url):
    """the link a row is stored with - built by the index itself (re-review 2: any link reached the members' CREDITS): a YouTube
    upload's from its 11-character id, a Commons file page as Commons writes it (an Openverse picture of one too - its src_id empty
    or that page's own File: title, as a Commons file's: SMALL-5), another platform's only on that platform's own host - never a
    link with a backslash (urlsplit and the Worker's new URL() read it apart: SMALL-4) -> (url, src_id), or None (refused). The
    Worker's rowUrl the same"""
    sid, u = str(src_id or ""), str(url or "")
    if platform in ("youtube", "youtube-frame"):
        return (f"https://www.youtube.com/watch?v={sid}", sid) if _YT_ID.match(sid) else None
    if (sid and (not _SRC_ANY.match(sid) or "://" in sid)) or _CTRL.search(u) or re.search(r"\s", u) or "\\" in u or len(u) > 300:
        return None                                    # (round 3, finding C: a src_id is an id - never a link)
    m = _COMMONS_PAGE.match(u)
    if (platform == "wikimedia" or (platform == "openverse" and m)) and sid and not (m and sid == m.group(1)):
        return None                                    # (finding C: a Commons file's id is empty or that page's own File: title)
    if m and platform in ("wikimedia", "openverse"):
        return "https://commons.wikimedia.org/wiki/" + m.group(1), sid or None
    if platform == "wikimedia":
        return None
    from urllib.parse import urlsplit
    try:
        sp = urlsplit(u)
    except ValueError:
        return None
    host = (sp.hostname or "").lower()
    if sp.scheme == "https" and any(host == h or host.endswith("." + h) for h in _HOSTS.get(platform, ())):
        return u, sid or None
    return None


def _b64_exact(s, ok_len):
    """strict base64 - only its own letters, no whitespace or padding (a frame is 3,072 bytes: 4,096 letters) - whose bytes' length
    passes ok_len -> the bytes, or None (re-review 3: atob skipped whitespace, so a 1.5 MB string passed)"""
    t = str(s or "")
    if not t or len(t) % 4096 or not re.fullmatch(r"[A-Za-z0-9+/]+", t):
        return None
    b = _unb64(t)
    return b if b and ok_len(len(b)) else None


def _unit_frames(b):
    """every 768-number frame of b is finite and of unit length (|norm - 1| <= UNIT_TOL): the picture check's own frames are
    L2-normalised (gate._image_emb), and so is a row's mean vector (frame_vec). Round 3, finding B: frames of 1e6, 1e30 or NaN
    scored 1.0 - or nan - on any wording (the Worker's unitFrames the same)"""
    a = array.array("f")
    try:
        a.frombytes(bytes(b or b""))
    except (TypeError, ValueError):
        return False
    if not a or len(a) % EMB_DIM or not all(map(math.isfinite, a)):
        return False
    return all(abs(math.sqrt(sum(x * x for x in a[i:i + EMB_DIM])) - 1.0) <= UNIT_TOL for i in range(0, len(a), EMB_DIM))


def _row_bytes(row):
    return len(json.dumps(row, separators=(",", ":")))


def clean_row(row):
    """the index's own row from a contributed one (the Worker's cleanRow the same) -> (row, None) or (None, why): every check_row rule;
    the link built here (row_url); every text without control characters, line breaks or '|' (re-review 2); the lists cut to
    their sizes and the frames re-encoded from strict base64 of exact lengths (re-review 3); and of the member's words only what D28
    lets go - the thing's class, a name / place / species / the subject only as whole words of the source's own title / channel /
    author, must_show / the query / about blanked (SHARED_TEXT loosens it - re-review 8)"""
    why = check_row(row)
    if why:
        return None, why
    u = row_url(row.get("platform"), row.get("src_id"), row.get("url"))
    if not u:
        return None, "no public link of its platform"
    emb = _b64_exact(row.get("emb"), lambda n: n % (EMB_DIM * 4) == 0 and n <= EMB_DIM * 4 * 8)
    vec = _b64_exact(row.get("vec"), lambda n: n == EMB_DIM * 4)
    if emb is None or vec is None:
        return None, "embedding"
    if not (_unit_frames(emb) and _unit_frames(vec)):
        return None, "embedding: not finite unit-length frames"   # (round 3, finding B)
    t = {k: _clean(row.get(k), n) for k, n in (("title", 200), ("channel", 120), ("author", 120), ("license", 120), ("credit", 400))}
    keep = _words_out(t)

    def own(key, n):
        return _clean(row.get(key), n) if keep(key, row.get(key)) else ""

    def num(k):
        try:
            return float(row.get(k) or 0)
        except (TypeError, ValueError):
            return 0.0
    out = dict(t, platform=row["platform"], url=u[0], src_id=u[1], kind=row["kind"], lic=row["lic"],
               niche=_clean(row.get("niche"), 80), subject=own("subject", 120), about=own("about", 120),
               head=_clean(row.get("head"), 120), must_show=own("must_show", 300), query=own("query", 160),
               names=[_clean(x, WORD_MAX) for x in (row.get("names") or []) if keep("names", x)],
               places=_places_out(row.get("places"), keep), species=_species_out(row.get("species"), keep),
               archive=1 if row.get("archive") else 0, dur=num("dur"), w=int(num("w")), h=int(num("h")),
               orient="port" if row.get("orient") == "port" else "land", score=num("score"), emb=_b64(emb),
               emb_model=_clean(row.get("emb_model"), 80), emb_v=int(row["emb_v"]), vec=_b64(vec), dhash=_clean(row.get("dhash"), 64),
               pics=[_clean(x, 64) for x in (row.get("pics") or [])][:8])
    out["from"], out["to"], out["total"] = num("from"), num("to"), num("total")
    return out, None


FORBIDDEN_KEYS = ("line", "said", "text", "chan", "project", "slug", "file", "shot", "uses", "refused_for", "member", "email", "who")


def file_refusal(r, data, ctype):
    """the index's own test of a hosted file for row r (phase 3; the Worker runs the same) -> why it will not hold it, or None"""
    if not r or r["hidden"]:
        return "no such row"
    if not redistributable(r["license"]):
        return "not a free licence the index may hold (CC0, public domain, CC BY, CC BY-SA)"
    if len(data) > FILE_MAX:
        return "too big"
    if r["kind"] == "video":
        if ctype != "video/mp4" or bytes(data[4:8]) != b"ftyp":
            return "a clip is an MP4"
    elif ctype not in ("image/jpeg", "image/png") or not (bytes(data[:3]) == b"\xff\xd8\xff" or bytes(data[:8]) == b"\x89PNG\r\n\x1a\n"):
        return "a picture is a JPEG or a PNG"
    return None


def public_row(r, uses_30d=0, sim=None, check=None):
    """a stored row as the index answers it (never its keepers). check = the frames of a keeper who did NOT send the row's hosted file
    (D3): the copy is served only then - kept by 2+ members, one independent of the uploader"""
    out = {"id": r["id"], "platform": r["platform"], "src_id": r["src_id"], "url": r["url"], "from": r["t_from"], "to": r["t_to"],
           "total": r["total"], "kind": r["kind"], "title": r["title"], "channel": r["channel"], "author": r["author"],
           "license": r["license"], "lic": r["lic"], "credit": r["credit"], "niche": r["niche"], "subject": r["subject"],
           "about": r["about"], "head": r["head"], "must_show": r["must_show"], "query": r["query"],
           "names": json.loads(r["names"] or "[]"), "places": json.loads(r["places"] or "[]"),
           "species": json.loads(r["species"] or "[]"), "archive": r["archive"], "dur": r["dur"], "w": r["w"], "h": r["h"],
           "orient": r["orient"], "score": r["score"], "emb": r["emb"], "emb_model": r["emb_model"], "emb_v": r["emb_v"],
           "dhash": r["dhash"], "pics": json.loads(r["pics"] or "[]"), "kept_by": r["kept_by"], "uses_30d": int(uses_30d or 0)}
    fs = int(r["file_size"] or 0) if "file_size" in r.keys() else 0
    sha = r["file_sha"] if "file_sha" in r.keys() else None
    out["file"] = {"type": r["file_type"], "size": fs, "sha": sha, "check": check} if fs > 0 and check else None
    if sim is not None:
        out["sim"] = round(float(sim), 4)
    return out


def base_url():
    """the index's address: a tester's RONA_COMMUNITY_URL, else the check-in service's own Worker + /lib -> (url, app key) or None"""
    if _env("RONA_COMMUNITY_URL"):
        return _env("RONA_COMMUNITY_URL").rstrip("/"), ""
    try:
        import rona_license as L
        url, app = L._service(L._devices())
        return url.rstrip("/") + "/lib", app
    except Exception:                                  # noqa: BLE001
        return None


def server():
    """the index this PC talks to: a LOCAL store (RONA_COMMUNITY_DIR: tests, the 2-project test) or the owner's Worker; None = none
    (off, or no address)"""
    if not active():
        return None
    if _env("RONA_COMMUNITY_DIR"):
        return LocalServer(_env("RONA_COMMUNITY_DIR"))
    b = base_url()
    return HttpServer(*b) if b else None


# ---------------------------------------------------------------- asking for a shot
def text_vec(texts):
    """the shot's words as ONE SigLIP text vector (the picture check's own prompts "a photo of ...": their mean, unit length) -> 768
    float32 bytes, or None (no picture check on this PC)"""
    texts = [t for t in (texts or []) if t and str(t).strip()]
    if not texts or os.environ.get("RONA_NO_GATE"):
        return None
    from studio import gate as G
    M = G._load()
    if not M:
        return None
    import torch
    with torch.no_grad():
        t = G._text_emb(M, ["a photo of " + str(x).strip().lower() for x in texts]).float()
        m = t.mean(dim=0)
        m = m / (m.norm() or 1.0)
    return array.array("f", [float(x) for x in m.tolist()]).tobytes()


_TEXT_VEC = None             # tests: a stand-in for text_vec


# (both end at the text's very end, as the Worker's own: Python's '$' let an id / a link ending in a newline through - SMALL-4)
_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}\Z")
_COMMONS_PAGE = re.compile(r"^https?://commons\.(?:m\.)?wikimedia\.org/wiki/(File:[^?#|\s]+)\Z")


def _row_url(x):
    """an index row's link as this PC trusts it (re-review 2): a YouTube upload's built from its 11-character id, a Commons file page
    as Commons writes it, another plain https link cleaned - nothing else (a take reads its source's own link anyway)"""
    p, sid, u = x.get("platform"), str(x.get("src_id") or ""), str(x.get("url") or "")
    if p in ("youtube", "youtube-frame"):
        return f"https://www.youtube.com/watch?v={sid}" if _YT_ID.match(sid) else ""
    m = _COMMONS_PAGE.match(u)
    if m:
        return "https://commons.wikimedia.org/wiki/" + m.group(1)
    return u[:300] if u.startswith("https://") and not _CTRL.search(u) and not re.search(r"\s", u) else ""


def _places_in(v):
    """a row's places as the round reads them ([name, [states]]) - the wire's [name, state, ...] or the stored nesting"""
    out = []
    for p in _as_list(v)[:12]:
        if isinstance(p, list) and p and isinstance(p[0], str):
            st = p[1] if len(p) > 1 and isinstance(p[1], list) else p[1:]
            out.append([_clean(p[0], 80), [_clean(s, 80) for s in st[:3] if isinstance(s, str)]])
    return out


def as_row(x):
    """an index row -> a row Smart finder's round can judge (its own filters and the picture check); id = minus the index's id (never
    one of this PC's own rows), no file, no line (the member's script never left its PC). Every text cleaned and cut - another PC
    wrote it; the link rebuilt (_row_url); a take's sources.json entry comes from the source itself anyway (_source_info, re-review 2)"""
    rid = -abs(int(x["id"]))
    t = {k: _clean(x.get(k), n) for k, n in (("title", 200), ("channel", 120), ("author", 120), ("license", 120), ("credit", 400),
                                              ("subject", 120), ("about", 120), ("head", 120), ("must_show", 300), ("niche", 80))}
    url, src_id = _row_url(x), _clean(x.get("src_id"), 64) or None
    ent = {"platform": x.get("platform"), "id": src_id, "title": t["title"], "channel": t["channel"], "author": t["author"],
           "url": url, "license": t["license"], "from": x.get("from"), "to": x.get("to"), "kind": x.get("kind")}
    return {"id": rid, "community": abs(int(x["id"])), "kind": x.get("kind"), "file": None, "platform": x.get("platform"),
            "src_id": src_id, "url": url, "src_from": float(x.get("from") or 0), "src_to": float(x.get("to") or 0),
            "total": float(x.get("total") or 0), "title": t["title"], "channel": t["channel"], "author": t["author"],
            "license": t["license"], "lic": x.get("lic"), "credit": t["credit"], "entry": json.dumps(ent),
            "subject": t["subject"], "about": t["about"], "head": t["head"], "line": "", "must_show": t["must_show"],
            "names": [_clean(n, 80) for n in _as_list(x.get("names"))[:12] if isinstance(n, str)],
            "places": _places_in(x.get("places")),
            "species": [[_clean(s, 80) for s in p[:4] if isinstance(s, str)] for p in _as_list(x.get("species"))[:12]
                        if isinstance(p, list)],
            "archive": int(x.get("archive") or 0), "match": float(x.get("score") or 0), "emb": _unb64(x.get("emb")),
            "emb_model": x.get("emb_model"), "emb_v": x.get("emb_v"), "dhash": _clean(x.get("dhash"), 64) or None,
            "pics": [p for p in _as_list(x.get("pics"))[:8] if isinstance(p, str) and len(p) <= 64],
            "niche": t["niche"], "dur": float(x.get("dur") or 0), "w": x.get("w"), "h": x.get("h"), "project": None,
            "retired": 0, "refused_for": [], "kept_by": int(x.get("kept_by") or 1), "uses_30d": int(x.get("uses_30d") or 0),
            "sim": x.get("sim"), "hosted": x.get("file") if isinstance(x.get("file"), dict) else None}


def _as_list(v):
    """a list field of another member's row as sent - anything that is not a list is no list (D23)"""
    return v if isinstance(v, list) else []


def _local_bad():
    """the index rows this PC learned to leave out (a dead link, a wrong picture, a refusal): {id: why}"""
    return _state().get("bad") or {}


def _mark_bad(cid, why):
    with _LOCK:
        st = _state()
        st.setdefault("bad", {})[str(int(cid))] = why
        _save_state(st)


def _line_key(s):
    """a shot's LINE for its reject memory: its start + its words - a redo (new searches, the same line) keeps the memory, a re-plan
    that gives the shot's id to another line starts a new one"""
    s = s or {}
    try:
        t = round(float(s.get("start") or 0), 1)
    except (TypeError, ValueError):
        t = 0.0
    return hashlib.sha1(f"{t}|{' '.join(str(s.get('text') or '').split())}".encode("utf-8")).hexdigest()[:10]


def _words_key(s):
    """the WORDS a take's picture check scores a row for on shot s - gate.wanted's own inputs: its must_show / must_show_en + its
    first two searches (the hardlib review, 2026-12-01) -> a short key. A verdict made on them (_on_words) holds for that shot only
    while they are the same: the review's redo rewrites the searches, and its new words score the row afresh"""
    s = s or {}
    k = [s.get("must_show"), s.get("must_show_en"), list(s.get("queries") or [])[:2]]
    return hashlib.sha1(json.dumps(k, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:10]


def _on_words(why):
    """a take's verdict that depends on the shot's WORDS through the picture-check score (beside its real frames under the floor,
    which _take / _take_pic flag themselves): the picture check's slide / render score against that score (gate.slide_prob - its
    two reasons end "vs wanted <score>)"). Every other verdict - too short, a cut / face / mark / slide / still in the part shown,
    the title rules on the line's own words, the source's own words - is the same for any searches"""
    return "vs wanted " in str(why or "")


def _refused_here(slug, sid, cid, why, shot=None, words=False):
    """ONE shot's own no to a community row (2026-12-01) - a verdict about the row for THIS line (its real frames under the floor
    near its stored ones: "left out for this shot only", too short for the shot, a cut / mark / slide in the part it shows, its
    source's own words) or the clip a redo replaces: a row of projects/<slug>/rejected.jsonl (gate.log - the fetch's reject memory,
    read back by refused_rows) so no later run of that shot downloads the row again (a resume, a redo); shot = its plan entry (the
    row keeps its line: _line_key). words=True: a verdict on the shot's WORDS (its real frames under the floor, the slide / render
    score: _on_words) - kept with those words (_words_key) and only while they hold: a redo's new searches offer the row again (the
    hardlib review; D21's "left out for this shot only"). Never raises"""
    if words and shot is None:
        return                                         # (no words to keep it with: nothing to remember)
    with contextlib.suppress(Exception):
        from studio import gate as G
        extra = {"line": _line_key(shot)} if shot is not None else {}
        if words:
            extra["words"] = _words_key(shot)
        G.log(slug, str(sid), f"community #{int(cid)}", f"community library: {str(why or '')[:200]}", community=int(cid), **extra)


def refused_rows(slug, root=None, plan=None):
    """the community rows each shot of this video refused before (_refused_here's rows in its rejected.jsonl) -> {shot id (str):
    {row ids}}; {} when there is none. plan = the video's plan now: a row kept for ANOTHER line under the same shot id (a re-plan
    since) counts for nothing, and a verdict on the shot's WORDS ("words": its real frames under the floor, the slide / render
    score) only while its words are the plan's of now (a redo's new searches: the row is offered again) - without a plan, never"""
    keys = ({str(s.get("id")): _line_key(s) for s in plan.get("shots") or [] if isinstance(s, dict)}
            if isinstance(plan, dict) else None)
    words = ({str(s.get("id")): _words_key(s) for s in plan.get("shots") or [] if isinstance(s, dict)}
             if isinstance(plan, dict) else {})
    out = {}
    try:
        fh = open(os.path.join(root or os.path.join("projects", slug), "rejected.jsonl"), encoding="utf-8", errors="replace")
    except OSError:
        return out
    with fh:
        for ln in fh:
            try:
                d = json.loads(ln)
                cid = int(d.get("community") or 0) if isinstance(d, dict) else 0
            except (ValueError, TypeError, AttributeError):
                continue
            if cid > 0 and d.get("shot") is not None:
                k = str(d["shot"])
                if keys is not None and d.get("line") and keys.get(k) != d["line"]:
                    continue                           # (another line's: a re-plan gave the id to a new line)
                if d.get("words") and words.get(k) != d["words"]:
                    continue                           # (a verdict on other words: the shot's searches changed since - a redo)
                out.setdefault(k, set()).add(cid)
    return out


def _orient(plan):
    return "port" if plan.get("vertical") or str(plan.get("aspect") or "") in ("9:16", "4:5") else "land"


def _niche_word(rd):
    return _shared_niche(rd.niche)


def _takeable(r):
    """a row this PC can ever take: a YouTube window (its id), a film's frame (its id), a Commons picture page, or a hosted free-
    licence copy - never another site's clip with no copy (D27: such a row spent a try)"""
    if r.get("hosted"):
        return True
    if r.get("kind") == "image":
        return bool(r.get("platform") == "youtube-frame" and r.get("src_id")
                    or re.match(r"https?://commons\.(?:m\.)?wikimedia\.org/wiki/File:", str(r.get("url") or "")))
    return r.get("platform") == "youtube" and bool(r.get("src_id"))


def ask(rd, s, srv, notes=None):
    """the index's rows for shot s that pass every filter of the member's own round + this PC's own bad list, each with its picture-
    check score on the stored frames, best (ranked) first -> [(rank, score, row)], or None (no picture check here). notes: a list
    that gets (row id, why) for each row left out (`communitylib search`, D25). A shot with no words for the check gets [] - None is
    only "no picture check on this PC" (D7); a row that does not read is dropped and left out here for good, never what stops the
    round (D23). A row this shot refused before (refused_rows: its own verdicts) is left out too, as in the round"""
    p = _ask_prep(rd, s)
    if not p:
        return p                                       # ([]: no words for this shot; None: no picture check on this PC)
    vec, args = p
    return _ask_judge(rd, s, srv.query(vec, *args) or [], notes,
                      skip=refused_rows(getattr(rd, "slug", ""), getattr(rd, "root", None),
                                        getattr(rd, "plan", None)).get(str(s.get("id"))))


def _ask_prep(rd, s):
    """the shot's own part of asking the index: its words as one text vector -> (vec, the query's other arguments), [] (no words for
    this shot - D7) or None (no picture check on this PC)"""
    from studio import gate as G
    texts = [t for t in (G.wanted(s, getattr(rd.cx, "lang", None)) or []) if t and str(t).strip()]
    if not texts:
        return []
    vec = (_TEXT_VEC or text_vec)(texts)
    if vec is None:
        return None
    q0 = (s.get("queries") or [""])[0]
    lic = "cc" if rd.cx.ccq(q0) else "any"
    kind = "image" if s.get("kind") == "image" else "video"
    return vec, (_niche_word(rd), lic, _orient(rd.plan), kind, TOP_K)


def _ask_judge(rd, s, got, notes=None, skip=None):
    """the index's answer for shot s judged by the member's own round (ask's filters and score) -> [(rank, score, row)] or None.
    skip = row ids THIS shot refused before (refused_rows; a redo: also the clip it replaces) - never offered to it again"""
    from studio import gate as G, smartlib as SL
    note = notes.append if isinstance(notes, list) else (lambda x: None)
    bad = _local_bad()
    rows = []
    for x in got:
        try:
            cid = str(int(x["id"]))
        except (KeyError, TypeError, ValueError):
            note(("?", "a row with no id"))
            continue
        if cid in bad:
            note((cid, f"{bad[cid]} here (this PC leaves it out)"))
            continue
        if skip and int(cid) in skip:
            note((cid, "this shot refused it before (its own verdict at a take, or a redo replaced it)"))
            continue
        try:
            r = as_row(x)
        except Exception as e:                         # noqa: BLE001 - another member's client wrote it wrong
            _mark_bad(cid, "unreadable")
            note((cid, f"the row does not read ({type(e).__name__})"))
            continue
        if r.get("emb_model") != G.MODEL or r.get("emb_v") != G._GATE_V or not r["emb"]:
            note((cid, "another picture-check model"))
            continue
        if len(r["emb"]) % (EMB_DIM * 4) or len(r["emb"]) > EMB_DIM * 4 * 8:
            _mark_bad(cid, "unreadable")               # (re-review 3: frames of any other size never reach the picture check)
            note((cid, "its stored frames are not 1 to 8 whole frames"))
            continue
        if not _unit_frames(r["emb"]):
            _mark_bad(cid, "unreadable")               # (round 3, finding B: 1e6 / 1e30 / NaN frames scored 1.0 or nan on any wording)
            note((cid, "its stored frames are not finite unit vectors (the picture check's own are)"))
            continue
        if not _takeable(r):
            note((cid, f"a {r.get('platform')} {r.get('kind')} this PC cannot take (no YouTube id, no Commons page, no hosted copy)"))
            continue
        rows.append(r)
    ok = []
    for r in rows:
        try:
            why = rd.why(s, r)
        except Exception as e:                         # noqa: BLE001
            _mark_bad(r["community"], "unreadable")
            why = f"the row does not read ({type(e).__name__})"
        if why:
            note((str(r["community"]), str(why)))
        else:
            ok.append(r)
    if not ok:
        return []
    try:
        sc = rd.score(s, ok)
    except Exception:                                  # noqa: BLE001 - one row's stored frames do not read: each row on its own
        sc = []
        for r in ok:
            try:
                one = rd.score(s, [r])
            except Exception as e:                     # noqa: BLE001
                _mark_bad(r["community"], "unreadable")
                note((str(r["community"]), f"its stored frames do not read ({type(e).__name__})"))
                one = [None]
            if one is None:
                return None
            sc.append(one[0])
    if sc is None:
        return None
    mine = _niche_word(rd)
    if getattr(rd, "_open", None) is None:             # THE OPEN LIBRARY (studio/smartlib.py's module text, (5)), read once a round
        with contextlib.suppress(Exception):
            rd._open = bool(SL.open_lib()) and hasattr(rd, "own_twin")
    out = []
    for r, v in zip(ok, sc):
        if v is None or not v >= SL.FLOOR:             # (round 3, finding B: nan < FLOOR is False - NaN never passes)
            if v is not None:
                note((str(r["community"]), f"picture check {_below(v)}"))
            continue
        tw = rd.own_twin(r) if getattr(rd, "_open", False) else None
        if tw is not None:                             # (the open library: a row that is the same clip as one of the member's OWN
            d = rd.age_id(tw)                          #  rows is held to that row's own bar - his own old clip never comes back
            bar = SL.strong_bar(d)                     #  first through the community library; that row is its fallback after the
            if bar is None or v < bar:                 #  search, from this PC, no download)
                note((str(r["community"]), f"the same clip as your library #{tw}, " + (f"last kept {d:.0f} day(s) ago" if d is not None
                      else "its age unknown") + (f" - a strong, fresh match needs {bar:.2f}" if bar is not None else
                                                 f" - kept {SL.STALE_DAYS}+ days ago") + ": it waits for the search, your library's "
                      "own copy its fallback after it (the open library)"))
                continue
        rank = (v + TRUST_W * min(max(r["kept_by"] - 1, 0), 4) / 4 + (NICHE_W if mine and r["niche"] == mine else 0.0)
                - REP_W * min(r["uses_30d"], 10) / 10)
        out.append((round(rank, 4), v, r))
    out.sort(key=lambda x: (-x[0], -x[1], x[2]["community"]))
    return out


# ---------------------------------------------------------------- the round (fetch's first fetch: after the own library's)
def _yt_window(vid, dest, start, dur, total):
    """ONLY that window of the upload (fetch's own window path), on a lane: the proxies / Team mode's turn hold as for any download"""
    from studio import fetch as F, netproxy
    with netproxy.run_lane("community library"):
        return F.yt_download(vid, dest, start, dur, total)


_DOWNLOAD = None             # tests: a stand-in for _yt_window
_GONE = re.compile(r"private video|video is private|has been removed|been terminated|no longer available|copyright claim", re.I)
_LICENCE = None              # tests: a stand-in for _yt_licence (vid, info) -> the upload's own YouTube licence text


def _is_gone(e):
    """a REMOVED upload - the codebase's own removed-video words (private / removed / terminated / no longer available / copyright
    claim) - reported "dead" (2 members hide the row for everyone). Never a live video this PC cannot take right now: a geo-block
    ("not made this video available in your country"), a format / extraction failure (fetch._doomed), a block (netproxy.is_block),
    a rate limit (fetch._RATE) - those leave the row out for this run only: no report, no mark (D1)"""
    s = str(e)
    if not _GONE.search(s) or re.search(r"in your country|available in your", s, re.I):
        return False
    try:
        from studio import fetch as F, netproxy as NP
        if F._doomed(e) or NP.is_block(e) or F._RATE.search(s):
            return False
    except Exception:                                  # noqa: BLE001
        pass
    return True


def _cc_only(rd, s):
    """the shot takes Creative Commons only (the first fetch's own rule: cx.ccq on its first query)"""
    try:
        return bool(rd.cx.ccq((s.get("queries") or [""])[0]))
    except Exception:                                  # noqa: BLE001
        return False


_INFO = None                 # tests: a stand-in for an upload's own details from YouTube (vid) -> yt-dlp's info (title, uploader,
#                              license)


def _yt_info(vid, on_lane=False):
    """an upload's own details from YouTube - one metadata lookup, no download (fetch._lookup, kept per video) -> yt-dlp's info"""
    if _INFO is not None:
        return _INFO(vid) or {}
    from studio import fetch as F, netproxy
    if on_lane:
        return F._lookup(vid) or {}
    with netproxy.run_lane("community library"):
        return F._lookup(vid) or {}


def _yt_licence(vid, info=None, on_lane=False):
    """the upload's own YouTube licence ("Creative Commons Attribution license (reuse allowed)" for a CC one, '' for a standard one):
    the download's own info, else one metadata lookup (no download - fetch._lookup, kept per video)"""
    if isinstance(info, dict):
        return str(info.get("license") or "")
    return str(_yt_info(vid, on_lane).get("license") or "")


def _lic_refusal(r, info, on_lane, srv):
    """D10: a Creative-Commons-only shot takes a community window only when YouTube itself says the upload is Creative Commons (the
    row's "lic" is what its member's PC declared) -> None, or why (left out here for good and reported "licence")"""
    try:
        lic = _LICENCE(r["src_id"], info) if _LICENCE else _yt_licence(r["src_id"], info, on_lane)
    except Exception as e:                             # noqa: BLE001 - no answer: not taken on a CC-only shot this run
        return f"its YouTube licence could not be read ({type(e).__name__}: {str(e)[:60]}) - this shot takes Creative Commons only"
    if "creative commons" in lic.lower():
        return None
    _mark_bad(r["community"], "licence")
    _report(srv, r["community"], "licence")
    return "its YouTube licence is not Creative Commons (reported) - this shot takes Creative Commons only"


def _wrong(r, srv, real, stored):
    """the real frames under the floor: a "wrong" report (a vote to hide the row for every member) only when they are CLEARLY not what
    the index's stored frames showed - WRONG_MARGIN under the stored score; a near-floor miss stays a leave-out for this shot (D21)
    -> reported"""
    if stored is not None and real >= float(stored) - WRONG_MARGIN:
        return False
    _mark_bad(r["community"], "wrong")
    _report(srv, r["community"], "wrong")
    return True


def _real_score(rd, s, path):
    """the picture check on the downloaded frames (gate.clip_emb + the round's own maths) -> score, or None (no picture check)"""
    from studio import gate as G, smartlib as SL
    t = G.clip_emb(path)
    if t is None:
        return None
    blob = array.array("f", [float(x) for row in t.tolist() for x in row]).tobytes()
    sc = SL._score_rows([blob], G.wanted(s, getattr(rd.cx, "lang", None)))
    return None if sc is None else sc[0]


def _below(v):
    """'0.2996 < 0.3': a score under the floor never shown rounded up to it (the real 2-project test printed '0.30 < 0.3')"""
    from studio import smartlib as SL
    for nd in (2, 3, 4):
        t = f"{v:.{nd}f}"
        if float(t) < SL.FLOOR:
            return f"{t} < {SL.FLOOR}"
    return f"{v!r} < {SL.FLOOR}"


_COMMONS = None              # tests: a stand-in for _commons_file (a Commons file title -> its picture's url)
_PIC_GET = None              # tests: a stand-in for _pic_get (url, dest)


class Gone(RuntimeError):
    """the row's source is gone (a deleted Commons file, a removed upload)"""


def _commons_file(title):
    """a Commons file page's picture + its own details in ONE Commons API call: the file 2,560 px wide at most (as fetch.wiki_image)
    and its extmetadata (licence, author) -> {file, title, license, author}. Gone ONLY when Commons marks the page missing (a deleted
    file); any other answer - an API error, a rate limit, no page at all - is an ordinary error: a live picture is never reported
    dead (re-review 5)"""
    import requests
    from studio import fetch as F
    r = requests.get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2560,
        "iiextmetadatafilter": "LicenseShortName|Artist", "format": "json"}, headers={"User-Agent": F.WIKI_UA}, timeout=30)
    r.raise_for_status()
    j = r.json()
    pages = (j.get("query") or {}).get("pages") if isinstance(j, dict) else None
    if not isinstance(pages, dict) or not pages:
        code = str(((j.get("error") or {}) if isinstance(j, dict) else {}).get("code") or "no page")[:40]
        raise RuntimeError(f"Commons answered no page for {title} ({code})")
    for p in pages.values():
        if "missing" in p:
            raise Gone(f"the Commons file {title} was deleted")
        ii = (p.get("imageinfo") or [{}])[0]
        u = ii.get("thumburl") or ii.get("url")
        if u:
            meta = ii.get("extmetadata") or {}
            return {"file": u, "title": p.get("title") or title,
                    "license": str((meta.get("LicenseShortName") or {}).get("value") or ""),
                    "author": re.sub(r"<[^>]+>", " ", str((meta.get("Artist") or {}).get("value") or ""))}
    raise RuntimeError(f"Commons answered no picture for {title}")


def _pic_get(url, dest):
    """the picture file -> dest (at most PIC_MAX bytes; a 404 = Gone)"""
    import requests
    from studio import fetch as F
    with requests.get(url, headers={"User-Agent": F.WIKI_UA}, timeout=60, stream=True) as r:
        if r.status_code in (404, 410):
            raise Gone(f"the picture answered HTTP {r.status_code}")
        r.raise_for_status()
        n = 0
        with open(dest, "wb") as fh:
            for ch in r.iter_content(1 << 16):
                n += len(ch)
                if n > PIC_MAX:
                    raise RuntimeError(f"the picture is larger than {PIC_MAX // (1024 * 1024)} MB")
                fh.write(ch)


def pic_url(r):
    """where a picture row's own file comes from (each PC from the source itself, never our servers): a Commons file page -> its file
    through the Commons API (an Openverse picture whose page is a Commons file page too) -> url; None = not known here (another
    site's page: phase 3's hosted free-licence pictures)"""
    if not _COMMONS_PAGE.match(str(r.get("url") or "")):
        return None
    return _source_info(r).get("file")


def _first_frame(src, dest):
    """the first picture of a downloaded window -> dest as a JPEG (PyAV in this process, as gate reads durations: no ffmpeg run)"""
    import av
    with av.open(src) as c:
        for fr in c.decode(video=0):
            fr.to_image().convert("RGB").save(dest, "JPEG", quality=92)
            return
    raise RuntimeError("the window holds no picture")


FILE_MATCH = 0.80            # a hosted copy's frames against an independent keeper's (the best pair's cosine): under it the copy is
#                              not that row's picture (D3)


def _sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 16), b""):
            h.update(ch)
    return h.hexdigest()


def _file_matches(path, check):
    """D3: the hosted copy's own frames against the frames of a keeper who did NOT send it (the index's file.check) -> True / False,
    None (no picture check here, or no frames to compare: the copy is used as before)"""
    from studio import gate as G
    ref = array.array("f")
    with contextlib.suppress(Exception):
        ref.frombytes(_unb64(check))
    if not ref or len(ref) % EMB_DIM:
        return None
    t = G.clip_emb(path)
    if t is None:
        return None
    frames = [list(x) for x in t.tolist()]
    refs = [list(ref[i:i + EMB_DIM]) for i in range(0, len(ref), EMB_DIM)]

    def cos(a, b):
        na, nb = math.sqrt(sum(x * x for x in a)) or 1.0, math.sqrt(sum(x * x for x in b)) or 1.0
        return sum(x * y for x, y in zip(a, b)) / (na * nb)
    return max((cos(a, b) for a in frames for b in refs), default=0.0) >= FILE_MATCH


def _lic_class(platform, license_text):
    """the licence class of a source's OWN licence text: a YouTube upload - cc when YouTube says Creative Commons, else standard;
    another source - cc when it is free to pass on (redistributable), else unknown"""
    t = str(license_text or "")
    if platform in ("youtube", "youtube-frame"):
        return "cc" if "creative commons" in t.lower() else "standard"
    return "cc" if redistributable(t) else "unknown"


def _source_info(r, info=None, on_lane=False):
    """the row's SOURCE details read from the source itself (re-review 2: never the index row's url / title / channel / licence -
    another member's PC wrote those, and they land in the member's CREDITS) -> {url, title, channel, author, license, lic[, file]}:
    a YouTube upload (a window's, a film's frame's) from yt-dlp's info - the download's own, else one metadata lookup (no download);
    a Commons file from the Commons API (its file + its extmetadata: licence, author). Raises when the source says nothing"""
    p = r.get("platform")
    if p in ("youtube", "youtube-frame"):
        vid = str(r.get("src_id") or "")
        if not _YT_ID.match(vid):
            raise RuntimeError("no YouTube video id")
        if not (isinstance(info, dict) and info.get("title")):
            info = _yt_info(vid, on_lane)
        if not (isinstance(info, dict) and info.get("title")):
            raise RuntimeError("YouTube said nothing about the upload")
        return {"url": f"https://www.youtube.com/watch?v={vid}", "title": _clean(info.get("title"), 200),
                "channel": _clean(info.get("uploader") or info.get("channel"), 120), "author": "",
                "license": info.get("license"), "lic": _lic_class(p, info.get("license"))}
    m = _COMMONS_PAGE.match(str(r.get("url") or ""))
    if not m:
        raise RuntimeError(f"a {p} source whose own details this PC cannot read")
    from urllib.parse import unquote
    name = unquote(m.group(1)).replace("_", " ")
    got = (_COMMONS or _commons_file)(name)
    got = got if isinstance(got, dict) else {"file": got}
    lic = _clean(got.get("license"), 120)
    return {"url": "https://commons.wikimedia.org/wiki/" + m.group(1), "title": _clean(got.get("title") or name, 200), "channel": "",
            "author": _clean(got.get("author"), 120), "license": lic, "lic": _lic_class(p, lic), "file": got.get("file")}


def _src_entry(r, src):
    """a community take's sources.json entry from the SOURCE's own details (re-review 2) - what CREDITS.md, the export's CREDITS.txt
    and the member's channel bans read"""
    return {"platform": r.get("platform"), "id": r.get("src_id"), "title": src.get("title") or "", "channel": src.get("channel") or "",
            "author": src.get("author") or "", "url": src["url"], "license": src.get("license"), "from": r.get("src_from"),
            "to": r.get("src_to"), "kind": r.get("kind")}


def _verified(r, src):
    """row r as its SOURCE describes it: the round's filters and the first fetch's checks run again on that, never on another PC's
    words (re-review 2: the member's channel bans matched the claimed channel). Round 3, finding A: none of the round's caches (the
    '_' keys: _ev and its memo, read from the CLAIMED title), and the row's own words rebuilt from the source's own title / channel
    / author - its subject, about, must_show, names, places and species only as whole words one of them holds (D28's rule), the rest
    blank: a row whose claimed title names the video's subject never fills a subject-locked line its real upload does not name"""
    vr = {k: v for k, v in r.items() if not str(k).startswith("_")}
    vr.update(title=src.get("title") or "", channel=src.get("channel") or "", author=src.get("author") or "",
              license=src.get("license"), lic=src.get("lic"), url=src["url"], entry=json.dumps(_src_entry(r, src)))
    pubs = _pubs(vr)

    def held(text):
        return isinstance(text, str) and bool(text.strip()) and _held(text, pubs)
    for k in ("subject", "about", "must_show"):
        vr[k] = r.get(k) if held(r.get(k)) else ""
    vr["names"] = [n for n in r.get("names") or [] if held(n)]
    vr["places"] = [[p[0], [s for s in (p[1] if len(p) > 1 and isinstance(p[1], list) else []) if held(s)]]
                    for p in r.get("places") or [] if isinstance(p, list) and p and held(p[0])]
    vr["species"] = [got for got in ([x for x in sp if held(x)] for sp in r.get("species") or [] if isinstance(sp, list)) if got]
    return vr


def _again(rd, s, vr, r=None, src=None, srv=None):
    """the round's own filters once more on the row as its source describes it (the member's channel bans, the entity rule, the
    licence) -> why, or None. r = the row a take downloaded (the unlock fix list's MUST-1): its CLAIMED words passed these filters
    before the download and its source's own words do not - the claim is not its source's: marked 'refused' on this PC (lane_take
    and fetch_round never download it again for another shot), and reported "wrong" when the source's own title is not the one the
    row claims (case and spaces folded - two members' reports hide it). Before: no mark, no report - a download on every shot"""
    w = rd.why(s, vr)
    if not w:
        return None
    if r is not None:
        _mark_bad(r["community"], "refused")
        if (" ".join(str(r.get("title") or "").lower().split())
                != " ".join(str((src or {}).get("title") or "").lower().split())):
            _report(srv, r["community"], "wrong")
    return f"its source itself: {w}"


def _lane_stop(e):
    """LaneRetired / NetDown (studio.fetch): this lane stops or the internet is down - never the row's fault: the shot goes back to
    the lanes (re-review 7b: the D22 fallback swallowed them - the shot stayed on a retired lane and ended a photo or a card)"""
    try:
        from studio import fetch as F
        return isinstance(e, (F.LaneRetired, F.NetDown))
    except Exception:                                  # noqa: BLE001
        return False


def _short(s, path):
    """S3: a community clip whose REAL length is under the normal fetch's rule for this shot (fetch.TAKE_MIN, fetch.SHORT_TAKE of the
    shot: hf_build slows a take that much at most) - a window that came back short, a 15-s hosted copy -> why; None = long enough,
    or its length cannot be read"""
    from studio import fetch as F, gate as G
    try:
        have = G._clip_dur(path)
    except Exception:                                  # noqa: BLE001
        have = None
    if not have:
        return None
    need = float(s.get("end", float(s.get("start", 0)) + 4.0)) - float(s.get("start", 0))
    if have + 0.05 < max(F.TAKE_MIN, need * F.SHORT_TAKE):
        return f"too short - the file holds {have:.1f} s for a {need:.1f} s shot"
    return None


def _hosted(srv, r, dest, on_lane=False):
    """phase 3: the row's hosted free-licence copy from the index -> dest. True = got it (r["got_hosted"] says so for the line, r["src"]
    = the source's own details); False = none, or it could not come (the source is tried as before). Re-review 7a: the SOURCE's own
    licence first, on every shot - a copy is used only while the source itself says it is free to pass on (a YouTube upload:
    Creative Commons; a Commons file: its own licence); a source that says otherwise = the row's licence claim is wrong: left out
    here, reported "licence" (r["lic_refused"] says why). D3: a copy whose bytes are not the ones the index recorded, or whose frames
    are not those of a keeper who did not send it, is refused here and reported ("file": 2 members drop it)"""
    if not r.get("hosted") or not hasattr(srv, "download_file"):
        return False
    try:
        src = _source_info(r, None, on_lane)
    except Exception as e:                             # noqa: BLE001 - the source says nothing: never its copy (the source as before)
        if _lane_stop(e):
            raise
        r["got_hosted"] = False
        return False
    r["src"] = src
    if not redistributable(src.get("license")):
        _mark_bad(r["community"], "licence")
        _report(srv, r["community"], "licence")
        r["got_hosted"] = False
        r["lic_refused"] = "its source's own licence is not one our server may pass on (reported) - its hosted copy is never used"
        return False
    r["started"] = True
    try:
        srv.download_file(r["community"], dest)
        ok_ = os.path.isfile(dest) and os.path.getsize(dest) > 0
    except Exception:                                  # noqa: BLE001 - no file / the network: the source as before
        ok_ = False
    h = r["hosted"] if isinstance(r.get("hosted"), dict) else {}
    if ok_ and ((h.get("sha") and _sha_file(dest) != h["sha"]) or (h.get("check") and _file_matches(dest, h["check"]) is False)):
        ok_ = False
        r["file_refused"] = True
        _report(srv, r["community"], "file")
    if not ok_:
        with contextlib.suppress(OSError):
            os.remove(dest)
    r["got_hosted"] = ok_
    return ok_


def _gone(r, srv):
    _mark_bad(r["community"], "dead")
    _report(srv, r["community"], "dead")


def _take_pic(rd, claims, s, r, v, media, say, srv, dl, rt=None, bar=None):
    """a picture row for an image shot: the picture itself (a Commons file through its API; a film's frame = the first frame of a
    FRAME_S window of the upload from that second, on the lane), the picture check on it (under FLOOR = reported "wrong"), the first
    fetch's own checks and the round's filters on the row as its source describes it, the same picture never twice on screen (url +
    dHash: Claims.photo) -> media/shot_<id>.jpg / .png -> (its sources.json entry - the source's own details, re-review 2 -, None) or
    (None, why). LaneRetired / NetDown go up to the lane, the files removed (re-review 7b). bar / r["verdict"]: _take's"""
    from studio import fetch as F, smartlib as SL
    sid, cid = s.get("id"), r["community"]
    n0 = F._keylog_n()                                 # (bug mxcc6o42, round 4: the key-log path's set-asides before its fetch)
    pics = F._hex_pics(r.get("pics"))
    if pics and claims.pic_seen(pics):
        return None, "that film's picture is on screen in this video already"
    tmp = os.path.join(media, f".community_{sid}_{cid}.pic")
    tmpv = os.path.join(media, f".community_{sid}_{cid}.frame.mp4")

    def rm(*ps):
        for p in ps:
            with contextlib.suppress(OSError):
                os.remove(p)
    fmt, info, frame, src, on_lane, yt_dl = None, None, False, None, dl is not None, False
    try:
        if _hosted(srv, r, tmp, on_lane):              # (phase 3: a free-licence picture's copy from our server - its source's own
            src = r.get("src")                         #  licence read first, re-review 7a)
        elif r.get("lic_refused"):
            return None, r["lic_refused"]
        elif r.get("platform") == "youtube-frame":
            if not r.get("src_id"):
                return None, "a film's frame with no video id"
            down = rt.yt_down() if rt is not None and r.get("hosted") else None
            if down:                                   # (D22: the hosted copy did not come - never YouTube on a lane where it is out)
                raise RuntimeError(f"its hosted copy did not come and YouTube is out for this lane ({str(down)[:60]})")
            r["started"] = yt_dl = True                # (round 3, low b: only THIS download's error says a YouTube upload is gone)
            info = (_DOWNLOAD or dl or _yt_window)(r["src_id"], tmpv, float(r["src_from"]), FRAME_S, float(r.get("total") or 0))
            frame, yt_dl = True, False
            if not os.path.isfile(tmpv):
                raise RuntimeError("the download left no file")
            _first_frame(tmpv, tmp)
        else:
            if not _COMMONS_PAGE.match(str(r.get("url") or "")):
                return None, (f"its picture's own file is not known here (a {r.get('platform')} picture from another site's page - "
                              f"phase 3's hosted free-licence pictures)")
            src = _source_info(r)                      # (its file + its own licence / author: one Commons API call)
            r["started"] = True
            (_PIC_GET or _pic_get)(src["file"], tmp)
        from PIL import Image
        with Image.open(tmp) as im:
            fmt = im.format
            im.verify()
        if src is None:                                # (a film's frame: its upload's own details - the window's yt-dlp info)
            src = _source_info(r, info, on_lane)
    except Gone as e:
        rm(tmp, tmpv)
        _gone(r, srv)
        return None, f"its picture is gone ({str(e)[:80]} - reported)"
    except Exception as e:                             # noqa: BLE001
        rm(tmp, tmpv)
        if _lane_stop(e):                              # (re-review 7b: never swallowed - the shot goes to another lane, the try unspent)
            r["started"] = False
            raise
        if yt_dl and _is_gone(e):                      # (a Commons error naming 'File:Copyright claim letter.jpg' is no removal)
            _gone(r, srv)
            return None, "its upload is gone (reported)"
        if r.get("started") and F._keylog_moved(n0):   # (bug mxcc6o42, round 4: fetched while the key-log path could not be
            r["started"] = False                       #  opened - the try is given back, the shot searched again retries it)
        return None, f"the picture could not be fetched ({type(e).__name__}: {str(e)[:80]})"
    rm(tmpv)
    if frame and _cc_only(rd, s):                      # (D10: a film's frame on a Creative-Commons-only shot: YouTube's own licence)
        bad_lic = _lic_refusal(r, info, on_lane, srv)
        if bad_lic:
            rm(tmp)
            return None, bad_lic
    vr = _verified(r, src)
    try:
        real = _real_score(rd, s, tmp)
        on_words = False
        if real is None:
            bad = "no picture check on this PC"
        elif not real >= SL.FLOOR:
            bad = (f"the picture does not show the line (picture check {_below(real)}"
                   + ("" if _wrong(r, srv, real, v) else "; close to its stored frames: left out for this shot only") + ")")
            on_words = True                            # (scored for THIS shot's words: kept with them - _words_key)
        else:
            bad = SL._copy_checks(rd, s, vr, tmp, real) or _again(rd, s, vr, r, src, srv)
            on_words = _on_words(bad)
        # (THIS shot's own no to the row: lane_take keeps it - _refused_here; "words" = only while the shot's words hold)
        r["verdict"] = ("words" if on_words else True) if (bad and real is not None) else False
        if not bad and bar is not None and not bar(real):
            bad = f"the picture shows the line no better than the shot's old clip (picture check {real:.3f})"
    except Exception as ex:                            # noqa: BLE001 - a check that cannot run never lets a row through
        real, bad = None, f"its checks could not run ({type(ex).__name__}: {str(ex)[:60]})"
        r["verdict"] = False
    if not bad and not claims.photo(src["url"] or f"community:{cid}", tmp):
        bad = "the same picture is on screen in this video already"
    if bad:
        rm(tmp)
        return None, str(bad)
    ext = ".png" if fmt == "PNG" else ".jpg"
    dest = F._shot_file(media, sid, ext)               # (2026-12-01: the shot's name, or the next free one while a refused file
    try:                                               #  another program holds keeps it - fetch._shot_file)
        F._swap(tmp, dest)                             # (2026-12-01: a shot file another program holds: retried, fetch.LOCK_WAIT_S)
    except OSError as e:
        rm(tmp)
        return None, f"the file could not be placed ({e})"
    claims.pic_add(pics)                               # (D6: later shots and runs know this picture)
    ent = _src_entry(r, src)
    ent.update(file=F._media_rel(dest), kind="image", query="community", match=real, community=cid)
    ent["from"] = ent["to"] = 0
    if r.get("platform") == "youtube-frame":           # (a film's frame: its second, as every other frame entry - rushes, handplan,
        ent["from"] = ent["to"] = round(float(r.get("src_from") or 0), 3)   # gta6: the 30-day rule's twin of the member's own row
        #                                                of that frame, smartlib._community_clip - the smart-open fix review)
    if r.get("pics"):
        ent["pics"] = list(r.get("pics"))
    if r.get("platform") == "youtube-frame":
        ent["pool"] = True                             # (a film's frame is no search's picture: fetch logo-tests those only - as Smart
    return ent, None                                   #  finder's own frames)


def _take(rd, claims, s, r, v, media, say, srv, dl=None, rt=None, bar=None):
    """row r for shot s: the window downloaded (dl: the round's own lane, or the download lane the shot runs on), its source's own
    details (_source_info - re-review 2), its real length (S3), the picture check on its real frames, the first fetch's own checks
    and the round's filters on the row as its source describes it, then media/shot_<id>.mp4 -> (its sources.json entry, None) or
    (None, why). A picture row: _take_pic. r["started"]: a download / hosted fetch began - the round's tries count only those (D27).
    rt: the lane - a hosted copy that does not come falls back to YouTube only while that lane's YouTube is up (D22); LaneRetired /
    NetDown go up to the lane once the claim and the temp file are given back (re-review 7b). r["verdict"] (2026-12-01): True when
    the row was left out by a verdict about it for THIS line (too short, the copy's checks, its source's own words) - lane_take
    keeps it for that shot (_refused_here); "words" when that verdict was made on the shot's WORDS (its real frames under the
    floor, the slide / render score: _on_words) - kept with them, offered again once a redo rewrote them (the hardlib review).
    bar(real score) -> False (a redo's SOFT miss: the tier's own rule against its old clip): left out, no file placed - never a
    verdict about the row"""
    from studio import fetch as F, smartlib as SL
    sid = s.get("id")
    n0 = F._keylog_n()                                 # (bug mxcc6o42, round 4: the key-log path's set-asides before the download)
    r["started"] = r["verdict"] = False
    if r["kind"] == "image":
        return _take_pic(rd, claims, s, r, v, media, say, srv, dl, rt=rt, bar=bar)
    yt = r.get("platform") == "youtube" and bool(r.get("src_id"))
    if not yt and not r.get("hosted"):
        return None, f"a {r.get('platform')} clip (the index serves YouTube windows, other sources only as hosted free-licence files)"
    pics = F._hex_pics(r.get("pics"))
    if pics and claims.pic_seen(pics):                 # (D6: the same picture inside the black bars - smartlib._take's rule)
        return None, "the same picture is on screen in this video already (inside another clip)"
    cc, on_lane = _cc_only(rd, s) and yt, dl is not None
    if cc and r.get("hosted"):                         # (D10: a hosted copy on a Creative-Commons-only shot: YouTube's own licence
        bad_lic = _lic_refusal(r, None, on_lane, srv)  #  first - one lookup, no download)
        if bad_lic:
            return None, bad_lic
    a, b = float(r["src_from"]), float(r["src_to"])
    tok = claims.reserve(str(sid), r.get("src_id") or r.get("url"), float(r.get("total") or 600), a, max(0.1, b - a),
                         float(s.get("start", 0)))
    if tok is None:
        return None, "this video holds that upload / moment already"
    tmp = os.path.join(media, f".community_{sid}_{r['community']}.mp4")
    info, hosted = None, False

    def drop(why=None):
        claims.release(tok)
        with contextlib.suppress(OSError):
            os.remove(tmp)
        return None, why
    try:
        hosted = _hosted(srv, r, tmp, on_lane)         # (phase 3: a free-licence row's own cut from our server - no source download)
        if not hosted and r.get("lic_refused"):
            return drop(r["lic_refused"])
        if not hosted:
            if not yt:
                raise RuntimeError("its hosted file could not be fetched")
            down = rt.yt_down() if rt is not None and r.get("hosted") else None
            if down:                                   # (D22: a hosted copy that did not come never falls back to YouTube on a lane
                raise RuntimeError(f"its hosted copy did not come and YouTube is out for this lane ({str(down)[:60]})")   # where it is out)
            r["started"] = True
            info = (_DOWNLOAD or dl or _yt_window)(r["src_id"], tmp, a, b - a, float(r.get("total") or 0))
        if not os.path.isfile(tmp):
            raise RuntimeError("the download left no file")
    except Exception as e:                             # noqa: BLE001
        drop()
        if _lane_stop(e):                              # (re-review 7b: never swallowed - the lane hands the shot on, the try unspent)
            r["started"] = False
            raise
        if _is_gone(e):
            _gone(r, srv)
            return None, "its upload is gone (reported)"
        if r.get("started") and F._keylog_moved(n0):   # (bug mxcc6o42, round 4: downloaded while the key-log path could not be
            r["started"] = False                       #  opened - the try is given back, the shot searched again retries it)
        return None, f"the download failed ({type(e).__name__}: {str(e)[:80]})"
    if cc and not hosted and not r.get("hosted"):      # (D10: the window's own download says which licence the upload has)
        bad_lic = _lic_refusal(r, info, on_lane, srv)
        if bad_lic:
            return drop(bad_lic)
    try:
        src = r["src"] if hosted else _source_info(r, info, on_lane)
    except Exception as e:                             # noqa: BLE001 - re-review 2: never the index row's words in the credits
        drop()
        if _lane_stop(e):
            raise
        return None, f"its source's own details could not be read ({type(e).__name__}: {str(e)[:60]})"
    vr = _verified(r, src)
    try:
        real = _real_score(rd, s, tmp)
        on_words = False
        if real is None:
            bad = "no picture check on this PC"
        elif not real >= SL.FLOOR:
            bad = (f"its real frames do not show the line (picture check {_below(real)}"
                   + ("" if _wrong(r, srv, real, v) else "; close to its stored frames: left out for this shot only") + ")")
            on_words = True                            # (scored for THIS shot's words: kept with them - _words_key)
        else:
            bad = _short(s, tmp) or SL._copy_checks(rd, s, vr, tmp, real) or _again(rd, s, vr, r, src, srv)
            on_words = _on_words(bad)
        # (THIS shot's own no to the row: lane_take keeps it - _refused_here; "words" = only while the shot's words hold)
        r["verdict"] = ("words" if on_words else True) if (bad and real is not None) else False
        if not bad and bar is not None and not bar(real):
            bad = f"its real frames show the line no better than the shot's old clip (picture check {real:.3f})"
    except Exception as ex:                            # noqa: BLE001 - a check that cannot run never lets a row through
        real, bad = None, f"its checks could not run ({type(ex).__name__}: {str(ex)[:60]})"
        r["verdict"] = False
    if bad:
        return drop(str(bad))
    dest = F._shot_file(media, sid)                    # (2026-12-01: the shot's name, or the next free one while a refused clip
    try:                                               #  another program holds keeps it - fetch._shot_file)
        F._swap(tmp, dest)                             # (2026-12-01: a redo shot's old clip playing in the Editor window, another
    except OSError as e:                               #  program's hold: retried for fetch.LOCK_WAIT_S, then this row is given up)
        return drop(f"the file could not be placed ({e})")
    claims.commit(tok, a, b)
    claims.pic_add(pics)                               # (D6: later shots and runs know this picture - smartlib._take's rule)
    ent = _src_entry(r, src)
    ent.update(file=F._media_rel(dest), kind="video", query="community", match=real, community=r["community"])
    if r.get("pics"):
        ent["pics"] = list(r.get("pics"))              # (the next run's Claims are seeded from sources.json)
    return ent, None


def _candidates(slug, say, ids=None, redo=False):
    """the index's rows for every shot still without a source (plan order) that pass every filter of the member's own round, each
    with its picture-check score on the stored frames -> (rd, srv, todo, [(rank, v, shot, row)]) or None (off, another folder's
    project, a reuse_forbidden video, no server, no picture check, a refused licence, not reachable, nothing fits - said).
    Never a row a shot refused before (refused_rows - its own verdicts at a take). redo=True (2026-12-01): exactly the shots of ids,
    whatever clip they hold - each never takes the row it holds now (marked for that shot: _refused_here) nor its upload (avoided as
    fetch._redo_keep avoids it, so the take's own filters never see a row they would refuse - and mark - for that alone)"""
    if not active():
        return None
    from studio import smartlib as SL
    root = os.path.join("projects", slug)
    if os.path.normcase(os.path.abspath(root)) != os.path.normcase(os.path.abspath(os.path.join(SL.PROJ, slug))):
        return None                                    # (a project outside this studio's projects/ - a test's: never mixed)
    plan, job = _jr(os.path.join(root, "plan.json"), {}), SL._job(slug, root)
    if SL.reuse_forbidden(plan, job, slug):
        return None                                    # (a commentary / GTA 6 / no-reuse video: nothing from the community)
    if redo and not ids:
        return None
    srv = server()
    if srv is None:
        return None
    rd = SL._Round(slug, root)
    todo = rd.shots(ids, redo=redo)
    if not todo:
        return None
    gone = refused_rows(slug, root, rd.plan)           # (the reject memory: each shot's own no's of earlier runs, for its line)
    skip = {}
    for k, s in enumerate(todo):
        sk = set(gone.get(str(s.get("id"))) or ())
        e = rd.reg.get(str(s.get("id"))) if redo else None
        if isinstance(e, dict) and e.get("file"):      # (a redo: the clip it replaces)
            with contextlib.suppress(TypeError, ValueError):
                if int(e.get("community") or 0) > 0 and int(e["community"]) not in sk:
                    sk.add(int(e["community"]))
                    _refused_here(slug, s.get("id"), e["community"], "the clip this redo replaces", s)
            vid = e.get("id") if e.get("platform") == "youtube" else None
            if vid:                                    # (its upload, avoided exactly as fetch._redo_keep avoids it: a subject film's
                try:                                   #  take the review banned as THAT take keeps the film's other takes - take_ban)
                    from studio import fetch as F
                    tb = F.take_ban(s, e, root)
                    mw = s.get("miss_why") if isinstance(s.get("miss_why"), dict) else {}
                    vid = None if tb and mw.get("take") == tb["take"] else vid
                except Exception:                      # noqa: BLE001 - (no film record: the whole upload, as _redo_keep)
                    pass
            if vid and vid not in (s.get("avoid") or []):
                todo[k] = dict(s, avoid=list(s.get("avoid") or []) + [vid])
        skip[str(s.get("id"))] = sk
    pairs = []
    try:
        for s, got in _ask_many(rd, todo, srv, say, skip=skip):
            if got is None:
                say("[fetch] community library: no picture check on this PC - every shot searches as before")
                return None
            pairs += [(rank, v, s, r) for rank, v, r in got]
    except Exception as e:                             # noqa: BLE001 - the internet / the server / a refusal: today's search
        say(_not_now(e))
        return None
    if not pairs:
        say(f"[fetch] community library: nothing in it fits these {len(todo)} shots yet - every shot searches as before")
        return None
    return rd, srv, todo, pairs


def _ask_many(rd, todo, srv, say=None, skip=None):
    """D8: the index asked for every shot - each shot's text vector here (one model, one after another: fast), the queries
    ASK_LANES at once (each its own connection), each answer judged here; the asking stops after ASK_MAX_S (a shot not answered by
    then searches as before) -> [(shot, got)] in plan order (got None = no picture check on this PC: the round stops). A refusal,
    the day's limit or the network raises as one query did. skip = {shot id (str): row ids that shot refused before}"""
    from concurrent.futures import ThreadPoolExecutor, TimeoutError as _Late, as_completed
    prep = []
    for s in todo:
        p = _ask_prep(rd, s)
        if p is None:
            return [(s, None)]
        if p:
            prep.append((s, p))
    answers, failed, last = {}, 0, None
    ask_s = ask_max_s()                                # (a PC with no proxy: longer - the library goes first there)
    if prep:
        ex = ThreadPoolExecutor(max_workers=max(1, min(ASK_LANES, len(prep))), thread_name_prefix="community-ask")
        futs = {ex.submit(srv.query, vec, *args): i for i, (s, (vec, args)) in enumerate(prep)}
        try:
            for f in as_completed(futs, timeout=ask_s):
                try:
                    got = f.result()
                except (Refused, Limited):
                    raise                              # (the licence / the day's limit: every other query meets it too)
                except Exception as e:                 # noqa: BLE001 - re-review 3: one answer that does not come or read (an
                    failed, last = failed + 1, e        #  oversized row, a dropped connection) - THAT shot searches as before
                    continue
                answers[futs[f]] = got if isinstance(got, list) else []
        except _Late:
            (say or (lambda m: None))(f"[fetch] community library: {len(prep) - len(answers) - failed} of {len(prep)} shots not "
                                      f"answered within {ask_s} s - they search as before")
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
        if failed and not answers:
            raise last                                 # (no answer at all: the round's own "not reachable" line)
        if failed:
            (say or (lambda m: None))(f"[fetch] community library: {failed} of {len(prep)} shots got no answer "
                                      f"({type(last).__name__}: {str(last)[:60]}) - they search as before")
    return [(s, _ask_judge(rd, s, answers[i], skip=(skip or {}).get(str(s.get("id"))))) for i, (s, _) in enumerate(prep)
            if i in answers]


def _not_now(e):
    """the first fetch's line when the index does not answer, by its cause - the member's licence and video are fine (D26: a 403 said
    "refused this licence", a daily limit "not reachable")"""
    m = str(e)
    if isinstance(e, Limited):
        why = "its daily limit for this PC is reached - it resets tomorrow"
    elif isinstance(e, Refused) and re.search(r"\btime\b|clock|skew|too old|in the future", m, re.I):
        why = "the request's time is off - check this PC's clock (Windows: Settings > Time & language > Sync now)"
    elif isinstance(e, Refused):
        why = m[:140]
    else:
        why = f"not reachable: {type(e).__name__}: {m[:80]}"
    return (f"[fetch] community library: not available on this PC right now ({why}) - your licence and this video are fine, every "
            f"shot searches as before")


# ---------------------------------------------------------------- phase 2: the round's downloads on the download lanes
class _Plan:
    """one first fetch's community candidates (plan_round, before the lanes), taken shot by shot on the lane that runs the shot
    (lane_take) - several lanes at once: one lock for the counts, a row tried on one lane at a time, never twice in the video"""

    def __init__(self, slug, rd, srv, cands, n_shots, t0, redo=0):
        self.slug, self.rd, self.srv, self.cands, self.n_shots, self.t0 = slug, rd, srv, cands, n_shots, t0
        self.redo = redo                                                         # (a redo's round: how many shots it asked for)
        self.lock = threading.Lock()
        self.busy, self.used, self.filled = set(), set(), {}
        self.home = home_first()                                                 # (a PC with no download proxy, decided once)
        self.tries, self.downloads, self.shot_tries, self.secs = 0, 0, {}, 0.0   # (tries: every row tried; downloads: the ones
#                                                                                      that started one - the caps count those, D27)

    @property
    def cap(self):
        """this video's community downloads at most: ROUND_MAX, or ROUND_MAX_HOME on a PC with no proxy (read when it is asked)"""
        return ROUND_MAX_HOME if self.home else ROUND_MAX


_PLANS = {}                  # slug -> _Plan of the first fetch running here (plan_round .. round_done)


def plan_round(slug, say=None, ids=None, redo=False):
    """the community round of a video's FIRST fetch (studio.fetch: right after the member's own library's round, before any lane):
    the index asked for every shot still without a source - no download here. Each shot then tries its best TRIES_SHOT rows on the
    download lane that runs it (lane_take, from fetch._do_shot) before any search: the downloads ride the lanes like every other
    one (several proxies at once, Team mode's turn, a lane's bot checks / its login), never one after another before them.
    redo=True (2026-12-01): a REDO's round - the shots of ids with their searches as they are now, whatever clip they hold
    (_candidates' redo: never the row a shot holds, never a row it refused before); taken by lane_take the same way, after the
    member's own library tier. -> how many shots have rows (0: off, nothing fits, no server - said)"""
    say = say or _say
    _PLANS.pop(slug, None)
    t0 = time.time()
    got = _candidates(slug, say, ids, redo=redo)
    if got is None:
        return 0
    rd, srv, todo, pairs = got
    cands = {}
    for rank, v, s, r in sorted(pairs, key=lambda x: (-x[0], -x[1], x[3]["community"])):
        cands.setdefault(str(s.get("id")), []).append((rank, v, r))
    _PLANS[slug] = _Plan(slug, rd, srv, cands, len(rd.plan.get("shots") or []), t0, redo=len(todo) if redo else 0)
    say(f"[fetch] community library: {len(cands)} of {len(todo)} {'redo shots' if redo else 'shots'} have clips / pictures other "
        f"members' reviews kept - each tries its best {TRIES_SHOT} on its download lane before any search"
        + (", after your own library" if redo else "") + f" ({time.time() - t0:.0f} s to ask)"
        + (f" - no download proxy on this PC: the library goes first for every shot it has (up to {_PLANS[slug].cap} downloads)"
           if _PLANS[slug].home and cands else ""))
    return len(cands)


def planned(slug, sid):
    """the rows planned for that shot (best first) - [] when none"""
    p = _PLANS.get(slug)
    return list(p.cands.get(str(sid)) or []) if p else []


def lane_take(cx, si, shot, rt=None, say=None, bar=None):
    """fetch._do_shot, on the lane that runs the shot, before its search: the shot's planned rows, best first, through _take (its
    window / picture downloaded on THIS lane, the picture check on the real frames, the first fetch's own checks, the run's Claims)
    -> its sources.json entry, or None (no plan, no row passed: the shot searches as before). A YouTube row on a lane whose YouTube
    is down (bot checks, its proxy): rt.yt_down() says so - several lanes hand the shot to another lane (LaneRetired), as a search
    does; a Commons picture needs no YouTube. A row is never tried on two lanes at once, never taken twice in the video. A row the
    shot left out by a verdict about it (r["verdict"]) is kept for that shot (_refused_here: never downloaded for it again).
    bar(score) -> False (2026-12-01, a redo's SOFT miss: the tier's own rule against its old clip): a row whose stored frames show
    the line no better is not tried at all (no download), one whose real frames do not is left out"""
    plan = _PLANS.get(getattr(cx, "slug", None))
    if plan is None:
        return None
    sid = str(shot.get("id"))
    say = say or (lambda m: None)
    from studio import fetch as F
    for rank, v, r in plan.cands.get(sid) or []:
        cid = r["community"]
        mark = _local_bad().get(str(cid))
        if mark:                                       # (round 3, finding B: ANY mark this PC gave it - dead, wrong, licence,
            say(f"community #{cid} not tried - this PC marked it '{mark}'")   #  unreadable, refused: never downloaded again)
            continue
        if bar is not None and not bar(v):
            say(f"community #{cid} not tried - it shows the line no better than the shot's old clip (match {v:.3f})")
            continue
        if r.get("platform") in ("youtube", "youtube-frame") and rt is not None and not r.get("hosted"):
            down = rt.yt_down()                        # (before anything is reserved: several lanes raise LaneRetired - the shot
            if down:                                   #  moves on with all its tries)
                say(f"community #{cid} not tried - YouTube is out for this lane ({str(down)[:60]})")
                continue
        skip = None
        with plan.lock:
            if sid in plan.filled or plan.shot_tries.get(sid, 0) >= TRIES_SHOT:
                return None
            if plan.downloads >= plan.cap:
                skip = f"this video's {plan.cap} community downloads are used"
            elif cid in plan.used or cid in plan.busy:   # (the real test's 4th shot with rows said nothing: another shot had its row)
                who = next((k for k, c in plan.filled.items() if c == cid), None)
                skip = f"shot {who} of this video took it" if who else "another lane is trying it for another shot right now"
            else:
                plan.busy.add(cid)
                plan.shot_tries[sid] = plan.shot_tries.get(sid, 0) + 1      # (held while it runs - given back when nothing was
                plan.downloads += 1                                          #  downloaded, D27)
                plan.tries += 1
        if skip:
            say(f"community #{cid} not tried - {skip}")
            if plan.downloads >= plan.cap:
                return None
            continue
        try:
            t1 = time.time()
            kw = {"bar": bar} if bar is not None else {}
            ent, why = _take(plan.rd, cx.claims, shot, r, v, cx.media, say, plan.srv, dl=F.yt_download, rt=rt, **kw)
            with plan.lock:
                plan.secs += time.time() - t1
        finally:
            with plan.lock:
                plan.busy.discard(cid)
                if not r.get("started"):               # (a try that downloaded nothing never counts against the caps)
                    plan.shot_tries[sid] = max(0, plan.shot_tries.get(sid, 0) - 1)
                    plan.downloads = max(0, plan.downloads - 1)
        if ent is None:
            say(f"community #{cid} left out - {str(why)[:110]}")
            if r.get("verdict"):                       # (THIS shot's no: never downloaded for it again - a resume, a redo; one on
                _refused_here(plan.slug, sid, cid, why, shot, words=r["verdict"] == "words")   # its words: while they hold)
            continue
        with plan.lock:
            plan.used.add(cid)
            plan.filled[sid] = cid
        _used(plan, int(sid), cid)
        what = ("its free-licence copy from the index, no source download" if r.get("got_hosted") else
                f"only its {r['src_to'] - r['src_from']:.1f} s downloaded" if r["kind"] == "video" else
                "a film's frame" if r.get("platform") == "youtube-frame" else "its picture")
        say(f"community #{cid} '{str(ent.get('title') or '')[:60]}' (match {ent['match']:.3f}, kept by {r['kept_by']} member(s), "
            f"{what}, no search" + (", a redo shot" if plan.redo else "") + ")")   # (round 3, finding A: the source's own title -
        return ent                                     #  never the row's claim)
    return None


def _used(plan, sid, cid):
    """a community row the video took: its use in the member's own library (the channel's 30-day rule) + "used" for the index's
    anti-repetition count. Never raises"""
    from studio import smartlib as SL
    with contextlib.suppress(Exception):
        SL.add_use(-int(cid), plan.slug, plan.rd.chan, plan.rd.niche, int(sid), time.time(), "picked")
    _report(plan.srv, cid, "used")


def round_done(slug, say=None):
    """the first fetch is over (or stopped): the community round's line, its plan freed -> the shot ids it filled"""
    p = _PLANS.pop(slug, None)
    if p is None:
        return []
    reports_drain(5)                                   # (the round's reports out before the fetch goes on - S4: 5 s at most)
    ids_ = sorted(int(k) for k in p.filled)
    if ids_:
        (say or _say)(f"[fetch] community library: {len(ids_)} of {p.redo or p.n_shots} {'redo shots' if p.redo else 'shots'} came "
                      f"from the community library (no search, "
                      f"{p.tries} tries ({p.downloads} downloads) on the lanes, {p.secs:.0f} s in all): {','.join(map(str, ids_))} - the review looks at "
                      f"them like any other shot")
    elif p.tries:
        (say or _say)(f"[fetch] community library: none of its {p.tries} tries passed - those shots searched as before")
    return ids_


def fetch_round(slug, say=None, ids=None):
    """the community round by hand (`python -m studio.communitylib round <slug>`): the same rows as plan_round, taken here one after
    another, best pairs first (outside the lanes, on one lane of its own), into sources.json. -> the shot ids it filled ([] when
    off, nothing fits or no server). studio.fetch runs plan_round + lane_take instead"""
    say = say or _say
    t0 = time.time()
    got = _candidates(slug, say, ids)
    if got is None:
        return []
    rd, srv, todo, pairs = got
    root, plan = rd.root, rd.plan
    from studio import fetch as F, smartlib as SL, srcjson as SJ
    order = {s.get("id"): i for i, s in enumerate(plan.get("shots") or [])}
    pairs.sort(key=lambda x: (-x[0], order.get(x[2].get("id"), 0), x[3]["community"]))
    claims = F.Claims(rd.reg, {str(s.get("id")): s.get("start", 0) for s in rd.plan.get("shots") or []}, root=root)
    media = os.path.join(root, "media")
    os.makedirs(media, exist_ok=True)
    done, used, tries, changed, downloads = set(), set(), {}, {}, 0
    cap = round_max()
    for rank, v, s, r in pairs:
        sid = s.get("id")
        if sid in done or r["community"] in used or tries.get(sid, 0) >= TRIES_SHOT or downloads >= cap:
            continue
        if _local_bad().get(str(r["community"])):      # (round 3, finding B: a row this PC marked on an earlier shot - wrong, dead,
            continue                                   #  licence, unreadable, refused - is never downloaded again)
        ent, why = _take(rd, claims, s, r, v, media, say, srv)
        if r.get("started"):                           # (D27: only a try that downloaded counts against the caps)
            tries[sid] = tries.get(sid, 0) + 1
            downloads += 1
        if ent is None:
            say(f"[fetch] shot {sid}: community #{r['community']} left out - {str(why)[:110]}")
            if r.get("verdict"):                       # (THIS shot's no: never downloaded for it again - 2026-12-01; one on its
                _refused_here(slug, sid, r["community"], why, s, words=r["verdict"] == "words")   # words: while they hold)
            continue
        changed[str(sid)] = ent
        done.add(sid)
        used.add(r["community"])
        what = ("its free-licence copy from the index, no source download" if r.get("got_hosted") else
                f"only its {r['src_to'] - r['src_from']:.1f} s downloaded" if r["kind"] == "video" else
                "a film's frame" if r.get("platform") == "youtube-frame" else "its picture")
        say(f"[fetch] shot {sid}: community #{r['community']} '{str(ent.get('title') or '')[:60]}' (match {ent['match']:.3f}, "
            f"kept by {r['kept_by']} member(s), {what})")
    if not changed:
        say(f"[fetch] community library: none of its rows passed for these {len(todo)} shots - every shot searches as before")
        return []
    out = SJ.merge(os.path.join(root, "sources.json"), changed, [str(s.get("id")) for s in plan.get("shots") or []], keep=True)
    if out is None:
        say("[fetch] community library: sources.json was busy - the fetch takes the community shots in from its saved copy")
    now = time.time()
    for k, ent in changed.items():
        with contextlib.suppress(Exception):
            SL.add_use(-int(ent["community"]), slug, rd.chan, rd.niche, int(k), now, "picked")
        _report(srv, ent["community"], "used")
    ids_ = sorted(int(k) for k in changed)
    say(f"[fetch] community library: {len(ids_)} of {len(rd.plan.get('shots') or [])} shots came from the community library (no "
        f"search, only their seconds downloaded, {time.time() - t0:.0f} s): {','.join(map(str, ids_))} - the review looks at them "
        f"like any other shot")
    return ids_


_HARD_WRONG = ("another channel's logo", "burnt-in caption", "burnt-in text", "watermark")


def _hard_wrong(why):
    """a review verdict about the clip ITSELF, true for every line (the review's own channel-ban kinds: another channel's logo /
    watermark, burnt-in captions / text, a channel whose clip it is) -> True. A soft miss, a shot named by hand, "not this line" never
    is - another member's line may fit that clip (re-review 5); "does not show the thing" is the picture check's own verdict at take
    time (_wrong: the real frames clearly not what the stored frames showed - D21)"""
    w = " ".join(str(why or "").lower().split())
    return w.startswith(_HARD_WRONG) or "a channel whose clip" in w


def refused(e, slug, shot, why=""):
    """the review refused a community shot (review._lib_refused): this PC never offers that row again; the index hears "wrong" (2
    members' reports hide it for everyone) ONLY for a hard verdict about the clip itself (_hard_wrong) - re-review 5: every redo of a
    soft miss reported it, so two members whose line did not fit hid a good row for everyone. Never raises; never waits (S4)"""
    try:
        cid = int((e or {}).get("community") or 0)
        if not cid:
            return None
        hard = _hard_wrong(why)
        _mark_bad(cid, "wrong" if hard else "refused")
        if hard:
            srv = server()
            if srv is not None:
                _report(srv, cid, "wrong")
        return cid
    except Exception:                                  # noqa: BLE001
        return None


# ---------------------------------------------------------------- console
def status_lines():
    st = _state()
    lf = st.get("last_flush") or {}
    on = ("ON" if UNLOCKED else "ON for this tester (RONA_COMMUNITYLIB_UNLOCK=1)") if active() else (
        "OFF (RONA_NO_COMMUNITYLIB=1)" if killed() else "OFF (coming soon: the owner's OK first)")
    out = [f"community library: {on}"]
    with contextlib.suppress(Exception):
        if not active():                               # (round 3, small fix 6: nothing about sending or asking while it is off)
            out.append(f"sharing your kept clips: {'on' if sharing() else 'off'} (the community library is not on yet - nothing is "
                       f"shared)")
        else:
            out.append(f"sharing your kept clips: {'on' if sharing() else 'off'} (python -m studio.smartlib set share on|off - asking "
                       f"stays on)" + ("" if not sharing() or told() else " - they wait on this PC until you choose Keep sharing on "
                                                                          "the Smart finder card (or python -m studio.smartlib set "
                                                                          "share on)"))
    out.append(f"queue: {pending()} row(s) waiting" + (f"; last send {time.strftime('%Y-%m-%d %H:%M', time.localtime(lf['at']))}: "
                                                      f"{lf.get('sent', 0)} sent" + (f" ({lf['error']})" if lf.get("error") else "")
                                                      if lf.get("at") else ""))
    lu = st.get("last_upload") or {}
    out.append(f"free-licence files waiting to go up: {uploads_pending()}" + (
        f"; last upload {time.strftime('%Y-%m-%d %H:%M', time.localtime(lu['at']))}: {lu.get('sent', 0)} sent"
        + (f" ({lu['error']})" if lu.get("error") else "") if lu.get("at") else ""))
    if st.get("bad"):
        out.append(f"rows this PC leaves out (dead / wrong / refused): {len(st['bad'])}")
    if _env("RONA_COMMUNITY_DIR"):
        out.append(f"index: a LOCAL store ({_env('RONA_COMMUNITY_DIR')}) - no shared server")
    return out


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = a[0]
    if cmd == "status":
        print("\n".join(status_lines()))
    elif cmd == "queue" and len(a) > 1:
        n = queue_video(a[1], say=print)
        print(f"{n} row(s) queued" if active() else "the community library is off - nothing queued")
    elif cmd == "flush":
        print("the community library is off - nothing sent" if not active() else
              "sharing your kept clips is off (python -m studio.smartlib set share on) - nothing sent" if not sharing() else
              f"{flush(say=print)} row(s) sent")
    elif cmd == "upload":
        print(f"{upload_files(say=print)} file(s) sent" if active() else "the community library is off - nothing sent")
    elif cmd == "search" and len(a) > 2:
        if not active() or server() is None:
            print("the community library is off (or no server) - nothing to ask"); return 0
        from studio import smartlib as SL
        rd = SL._Round(a[1], os.path.join("projects", a[1]))
        s = next((x for x in rd.plan.get("shots") or [] if str(x.get("id")) == str(a[2])), None)
        if s is None:
            print(f"no shot {a[2]} in projects/{a[1]}/plan.json"); return 1
        notes = []
        got = ask(rd, s, server(), notes=notes)
        for rank, v, r in got or []:
            print(f"  OK  #{r['community']}  match {v:.3f}  rank {rank:.3f}  kept by {r['kept_by']}  uses 30 d {r['uses_30d']}  "
                  f"{str(r.get('title') or '')[:70]}  [{r['src_from']:.1f}-{r['src_to']:.1f} s]")
        for cid, why in notes:                         # (D25: every row the index answered - the ones left out with their reason)
            print(f"  --  #{cid}  {str(why)[:150]}")
        if got is None:
            print("no picture check on this PC")
        elif not got and not notes:
            print("nothing in the index fits this shot")
    elif cmd == "round" and len(a) > 1:
        print(fetch_round(a[1], say=print))
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # the console guard (tools/console_output_selftest.py)
    sys.exit(main(sys.argv[1:]) or 0)
