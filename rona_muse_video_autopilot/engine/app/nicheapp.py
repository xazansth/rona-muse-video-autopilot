# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Niche window (2026-12-01, the owner: "all the features related to niche, search and the algorithm feeds in a different app,
like the Editor app"): ONE more page of the studio - http://localhost:8765/nicheapp (app/static/nicheapp.html + nicheapp.js +
nicheboard.js, served by app/nicheapp_api.py) - in a window of its own beside the Editor, for everything that comes BEFORE the
video: find a niche, watch it, study its channels and videos, pick a topic, then the script and the video. The Ideation tab stays.

  python -m app.nicheapp                          this how-to
  python -m app.nicheapp open [<step>] [--pane]   the window as its OWN app window (Microsoft Edge / Google Chrome --app=<url>, the
                                                  member can pin it to the taskbar); the studio is started first when it is not running
                                                  (app.open's own start). <step> = find | watch | study | topic | make (Ideation's
                                                  names start, niche, feeds, autopilot, scripts, voices land on their step).
                                                  --pane: nothing is opened, the PANE line is the url for Claude's Browser pane.
                                                  Exit 0 = open (or the PANE line), 1 = the studio did not start, 2 = no such step,
                                                  4 = still starting, or a studio from before the window: python -m app.open --restart

WHEN A MEMBER ASKS
- "open the niche window" / "the niche app" / "a window for my niche research": python -m app.nicheapp open (in the Claude app:
  --pane, then open the PANE line in the Browser pane). Tell them in one line that it can be pinned to the taskbar like the Editor.
  It also opens by itself, with the Editor, when a new Claude session starts (app/autostart.py) - "stop opening the windows when
  Claude starts": python -m app.autostart off (on brings it back). Pinned from the Start menu: python -m app.shortcut menu.
- The window's 5 steps (each one shows the studio's own page, nothing is copied): 1 Find a niche (Don't know where to start? + the
  Niche Finder), 2 Watch it (My feeds, the All videos board, New outliers, Saved), 3 Study (the channel card, the transcript
  panel), 4 Pick a topic (the idea board), 5 Script and video (the Script Reaper, then Open the Editor).
- Every button that reads YouTube is the studio's existing route (a search, a feed refresh, Is it saturated?, a Script Reaper
  request): the same jobs, the same YouTube lock and caches as the other tabs. Requests that need Claude (Analyze, Get ideas, the
  comment miner, every Script Reaper request) wait for the member's Claude exactly as on the Niche Finder / Script Reaper pages.

THE BOARD'S NUMBERS (GET /api/nicheapp/videos: files only, 0 YouTube calls - every number says when it was read, none is guessed)
- Rows: every video the tools already hold, one row per video id with the freshest views (views_at; views_late = how many days
  older those numbers may be: a feed keeps an earlier refresh's item up to 7 days, a run's channels can be 3 days older than it).
  Sources (src): My feeds (library/nichefeed/feed_<sid>.json), past Niche Finder searches (library/nichefinder/runs/*/report.json:
  outliers + Shorts outliers), Where to start's breakouts (library/nichefinder/start/state.json), Autopilot's Shorts winners
  (library/autopilot/shorts_winners.json), cached YouTube searches (library/nichefinder/cache/search/*.json, labelled with their
  search words), watch pages read before (cache/videos/<id>.json: exact date, subscribers, the Short flag) and the Script Reaper's
  sources (script_lab/sources/<id>/meta.json: exact date). The channel lists the Niche Finder cached (cache/channels/<cid>.json =
  a full read, cache/light/<cid>-videos.json = a light one) add fresher views, dates and the type - never a row of their own.
- x its usual (xc): ONE formula - NF.metrics on a copy of the channel's FULL cache, as read: the video's views / the median of the
  channel's newest 30 settled (4+ days old) long uploads, a Short against the channel's newest 30 Shorts. Only with 8+ of them and
  only for an upload inside those 30 or newer (xc_how long / shorts; growing = under 4 days old at that read: x so far, it can only
  rise); otherwise null with the reason in xc_how: not_read (no cache), light (a light read gives
  subscribers and a median only), thin (under 8), old (older than the uploads the median is taken from), not_listed (not in the
  cached list), type (a Short against the long list or the other way), fallback (a Shorts winners' top Short of a channel where
  that list found no outlier, no run lists it: never badged), no_views, no_channel. No source's own x is ever copied.
- x the niche (xn, My feeds rows only): views per hour / the median views per hour of the same feed's videos of the same type,
  far ones left out (5+ needed); an item kept from an earlier refresh (read at an unknown time) gets none and is not in the
  median. Views per hour (vph) = views / hours since the upload at that read - a lifetime average; null when the age is not
  known (a feed's 30-day guess is never used) or known only loosely ("this week": the window's top over 3x its bottom). Ages
  from YouTube's "3 weeks ago" are a range (age_lo / age_hi, age_exact false: "about"); a cached list's date is that label taken
  back by yt-dlp and ROUNDED to the nearest UTC midnight (to the hour for "N hours ago"): read back into the label's range;
  exact dates come from watch pages and the Script Reaper.
- Long and Shorts are two tabs, never one sorted list (?type=long / shorts / unknown: each its own newest 1,500): short = true /
  false / null (61-180 s with no other Shorts evidence = type unknown). counts: each number's "N have it" over every row of the
  answer's type (in_type = M, not only the 1,500 shown); all / long / shorts / type_unknown = the totals of every type.
  vps = views / subscribers, only for uploads up to 90 days old of a known type. ch_age_m only from a full read with its
  join date. faceless = the transcript verdict (faceless.json), else the title, else the channel's titles (a hint).
- New outliers (strip): feed long-form videos at 3x+ the niche (so read at a known time, never a kept item), at most 3 days
  old, not far, no host, not the member's own channel - the bell's rule, without its hide (the window never calls GET
  /api/alerts or GET /api/autopilot: both hide items).
- Money (the channel card only): monthly views and revenue as a RANGE with its basis per part (long: uploads_90d | lifetime |
  run, shorts: lifetime | run | null) and the word estimate, the YPP bar as "meets the public-number bar (estimate)" - never on
  a video, never one number.
GET /api/nicheapp/channel/<cid>, /transcript/<vid>, /similar/<vid>: the channel card (a full read: its numbers, checks, 12 newest
uploads, top outliers, hit_rate null when thin, the opportunity score from the one formula's outliers - it can differ from the
Niche Finder page's; a light read: its own numbers and "age not read"; none: "not read"; last_upload_days = days BEFORE the read
at last_upload_at, never counted on to today: the channel may have uploaded since), a transcript the tools read before
(timed lines, chapters, replay peaks - other people's words: shown as text, never pasted into a prompt) and YouTube's up-next list
kept by a feed refresh (library/nichefeed/watch/<id>.json). Ids are checked before any path is built (UC + 22 / 11 characters).
Check: python tools/nicheapp_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import bisect, calendar, copy, math, os, re, stat, statistics, sys, threading, time
from collections import OrderedDict
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
DAY = 86400.0
CID_RE = re.compile(r"UC[A-Za-z0-9_-]{22}")
VID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
SID_RE = re.compile(r"[A-Za-z0-9_-]{1,40}")
STEPS = ("find", "watch", "study", "topic", "make", "start", "niche", "feeds", "autopilot", "scripts", "voices", "yours", "gta6", "assistant")
CAP = 1500                                   # rows in one answer: the newest uploads first (the counts say how many there are)
MIN_N = 8                                    # x its usual needs at least this many settled uploads of the video's type
WINDOW, SETTLE = 30, 4 * DAY                 # NF.metrics: the median of the newest 30 settled uploads (under 4 days = growing)
X_BAR = 2.0                                  # an outlier: 2x+ its channel's usual (NF.metrics' own bar)
VPS_DAYS = 90                                # views / subscribers only for uploads up to this old
XN_MIN = 5                                   # x the niche needs this many videos of the type in that feed
STRIP_N = 12
CARRY_DAYS, RUN_LATE, START_LATE, SHORTS_LATE = 7, 3, 1, 3   # how much older than its file's time a source's numbers can be
LAG = 1 / 24                                 # a cached list's dates are taken at most this long (days) before its file's "fetched"
SECS_SHORT, SECS_LONG = 60, 180              # a Short is 60 s or less (always), up to 180 s (only with other Shorts evidence)
MEMO_MAX = 4096                              # parsed files kept (this PC: ~500 cache files; a busy member: 2,000+)
TX_MAX, LINES_MAX, SIM_MAX, PEAKS = 600_000, 5000, 60, 5
LIVE = ("is_live", "is_upcoming")
FACE = {"likely faceless": "faceless", "has a host": "host", "unclear": "unclear"}
YPP = (("likely", "meets_bar"), ("maybe", "close"), ("not yet", "under_1k"))
SECS_FROM = ("video", "script", "channel", "light", "search", "feed", "run", "shorts", "start")   # whose length counts first
_BROKEN = object()


class Bad(Exception):
    """a request the window refuses: code = "id" (not a channel / video id) | "type" (not long / shorts / unknown)"""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def cid_ok(s):
    return isinstance(s, str) and bool(CID_RE.fullmatch(s))


def vid_ok(s):
    return isinstance(s, str) and bool(VID_RE.fullmatch(s))


def _n(v):
    """a real number (never a bool, nan or inf), else None"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if math.isfinite(v) else None


def _cid(v):
    return v if cid_ok(v) else None


def _pos(v):
    """a length in seconds: a real number above 0, else None (a 0-second length is no length)"""
    v = _n(v)
    return v if v is not None and v > 0 else None


def _t(v):
    """a time as whole epoch seconds (the answer stays small), None stays None"""
    v = _n(v)
    return int(round(v)) if v is not None else None


# ------------------------------------------------------------------------------------------------ the disk (the only reads of the window)
_MEMO = OrderedDict()                        # path -> ((mtime_ns, size), parsed data | _BROKEN): parsed once per version of the file
_CH = OrderedDict()                          # channel id -> (its cache files' versions, what they hold)
_MLOCK = threading.Lock()


def _sig(path):
    """a file's version (mtime_ns, size) | None (no such file)"""
    try:
        st = os.stat(path)
    except (OSError, ValueError):
        return None
    return (st.st_mtime_ns, st.st_size) if stat.S_ISREG(st.st_mode) else None


def _ls(d, suffix=""):
    """the files of a folder -> {name: (mtime_ns, size)} - one scandir (on Windows it carries each file's size and time)"""
    out = {}
    try:
        with os.scandir(d) as it:
            for e in it:
                if suffix and not e.name.endswith(suffix):
                    continue
                try:
                    if e.is_file(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        out[e.name] = (st.st_mtime_ns, st.st_size)
                except OSError:
                    pass
    except (OSError, ValueError):
        pass
    return out


def _dirs(d):
    """the sub-folders of a folder (never followed through a link)"""
    try:
        with os.scandir(d) as it:
            return sorted(e.name for e in it if e.is_dir(follow_symlinks=False))
    except (OSError, ValueError):
        return []


def _read(path, sig=None):
    """a JSON file -> its data, parsed once per version (studio.jsonio: a file being rewritten is read again; one that stays broken
    gives its last good version, or None). What it returns is SHARED between the studio's threads: never changed by its reader."""
    sig = sig or _sig(path)
    if sig is None:
        return None
    with _MLOCK:
        hit = _MEMO.get(path)
        if hit and hit[0] == sig:
            _MEMO.move_to_end(path)
            return None if hit[1] is _BROKEN else hit[1]
    from studio import jsonio as JIO
    data = JIO.read_json(path, _BROKEN)
    if data is _BROKEN and hit and hit[1] is not _BROKEN:
        return hit[1]
    with _MLOCK:
        _MEMO[path] = (sig, data)
        _MEMO.move_to_end(path)
        while len(_MEMO) > MEMO_MAX:
            _MEMO.popitem(last=False)
    return None if data is _BROKEN else data


def _text(path, limit):
    """a text file -> (its text up to limit characters, cut) | (None, False)"""
    try:
        with open(path, "rb") as fh:
            data = fh.read(limit * 4 + 4)
    except (OSError, ValueError):
        return None, False
    t = data.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
    return t[:limit], len(t) > limit


# ------------------------------------------------------------------------------------------------ ages
def _bucket(n, u):
    """YouTube's "N <unit> ago" -> (lo, hi): how many days old the upload can be at that read (its bucket)"""
    if u in ("second", "minute"):
        return (0.0, 1 / 24)
    if u == "hour":
        return (n / 24, (n + 1) / 24)
    if u == "day":
        return (float(n), n + 1.0)
    if u == "week":
        return (7.0 * n, 7.0 * n + 7)
    if u == "month":
        return (max(0.0, 30.44 * n - 2), 30.44 * (n + 1) + 1)
    return (max(0.0, 365.25 * n - 1), 365.25 * (n + 1) + 1)


def _span_text(t):
    """YouTube's "3 weeks ago" -> (lo, hi): how many days old the upload can be at that read (its bucket) | None (no age said)"""
    m = re.search(r"(\d+)\s*(second|minute|hour|day|week|month|year)", t or "")
    return _bucket(int(m.group(1)), m.group(2)) if m else None


# The labels YouTube gives a listed upload (1-13 days, 2-4 weeks, 1-11 months, then years; checked on this PC's caches) -> (from, to):
# where yt-dlp's date for it sits, in days before the read, + the label's own bucket. yt-dlp takes the label back from the read and
# ROUNDS it to the nearest UTC midnight (yt_dlp.utils.datetime_round): a day or week label +- half a day, a month or year label
# counted in calendar months (28-31 days each). An "N hours ago" date is rounded to the nearest whole hour instead.
_LABELS = sorted([(n - .5, n + .5) + _bucket(n, "day") for n in range(1, 14)]
                 + [(7 * w - .5, 7 * w + .5) + _bucket(w, "week") for w in range(2, 5)]
                 + [(30.44 * m - 3, 30.44 * m + 2.7) + _bucket(m, "month") for m in range(1, 12)]
                 + [(365.25 * y - 1.25, 365.25 * y + 1.25) + _bucket(y, "year") for y in range(1, 61)])
_LABEL_AT = [x[0] for x in _LABELS]


def _span_mid(d):
    """a list's date on a UTC midnight, d days before its file's time -> (lo, hi) days the upload can really be old then: every
    label yt-dlp can have rounded onto that date (the list was read up to LAG before its file's time), all of them kept"""
    a = d - LAG
    out = [(d - 1 / 48, d + 1 / 16)] if a < 23.5 / 24 else []         # an "N hours ago" that rounded onto a midnight
    i = bisect.bisect_right(_LABEL_AT, d)
    near = _LABELS[max(0, i - 4):i]
    out += [(lo, hi + LAG) for _f, to, lo, hi in near if to > a]
    if not out:                                                         # between two labels (never seen here): the one below + the one above
        return (max((x[2] for x in near), default=0.0), (_LABELS[i][3] if i < len(_LABELS) else d + 367) + LAG)
    return (max(0.0, min(x for x, _ in out)), max(y for _, y in out))


def _span_flat(d, hour=False):
    """the age a cached list gave (yt-dlp: YouTube's "N <unit> ago" taken back from the read and ROUNDED to the nearest unit), in
    days at its read -> (lo, hi) days the upload can really be old then | None (a date after the read). hour: the date is not on a
    UTC midnight = "N hours (minutes) ago", exact to the hour: the upload is up to half an hour younger and an hour and a half
    older; on a midnight: every day / week / month / year label that rounds there (_span_mid)"""
    if d is None or d < -LAG:
        return None
    d = max(0.0, d)
    return (max(0.0, d - 1 / 48), d + 1 / 16) if hour else _span_mid(d)


_BANDS = ((0.0, 7.0, 0.0), (10.0, 31.0, 3.0), (43.0, 375.0, 15.0), (542.0, math.inf, 182.0))   # NF._fix_ts: a moved age -> its move


def _run_span(days, extra=0.0):
    """a run's "days" (NF.metrics: round((the run's time - the moved date) / DAY), its channel read up to RUN_LATE days before the
    run) -> (lo, hi) days the upload can be old at that channel read (hi + extra: the run's own length) | None. The day of that
    read and the hour of the date are not known: every age it can come from is kept"""
    if days is None:
        return None
    a, b = max(0.0, days - .5 - RUN_LATE), max(0.0, days + .5)
    ds = [(max(a, f) - sh, min(b, t) - sh) for f, t, sh in _BANDS if max(a, f) <= min(b, t)]
    if not ds:
        return None
    return (_span_mid(min(x for x, _ in ds))[0], _span_mid(max(y for _, y in ds))[1] + extra)


def _unfix(x):
    """NF._fix_ts moved a cached list's dates to the middle of their bucket (3 / 15 / 182 days older): the age at the read back"""
    if x is None:
        return None
    if x >= 542:
        return x - 182
    if 43 <= x < 375:
        return x - 15
    if 10 <= x < 31:
        return x - 3
    return x


def _inter(ivs):
    lo, hi = max(a for a, _ in ivs), min(b for _, b in ivs)
    return (lo, hi) if lo <= hi else None


def _iv(o):
    """an observation -> the window of time its upload happened in (epoch lo, hi) | None"""
    if o.get("ts"):
        return o["ts"]
    r = o.get("rel")
    if r and o.get("at"):
        return (o["at"] - (o.get("late") or 0) * DAY - r[1] * DAY, o["at"] - r[0] * DAY)
    return None


def _ob(kind, at, src=True, **kw):
    """one thing a file says about a video: kind, at (when it was read, epoch), late (days its numbers may be older), src (a row
    source, or only an enrichment: a cached channel list), id, title, channel, cid, views, secs, rel (lo, hi days old at the read),
    ts (exact upload window), ev (+1 Shorts evidence / -1 long-form evidence), prox, subs, fallback, label, ref"""
    o = {"kind": kind, "at": _n(at), "late": 0, "src": src}
    o.update(kw)
    if "secs" in o:
        o["secs"] = _pos(o["secs"])
    return o


def _flat_age(F, ts, fixed):
    """a cached list's date -> (lo, hi) days old at its read (fixed: NF._fix_ts moved it - moved back first; a move is whole days,
    so a date on a whole hour stays on one)"""
    if not (F and _n(ts)):
        return None
    d = (F - ts) / DAY
    return _span_flat(_unfix(d) if fixed else d, hour=round(ts) % 86400 != 0)


# ------------------------------------------------------------------------------------------------ one channel, from the Niche Finder cache
def _settled(c, F):
    """NF.metrics' own lists, from the same dict: (long uploads, the newest 30 settled ones, Shorts) - the window x is taken in"""
    vids = [v for v in c.get("videos") or [] if v.get("views") is not None and v.get("live") not in LIVE]
    long_ = [v for v in vids if (v.get("dur") or 0) >= 61 or v.get("dur") is None]
    settled = [v for v in long_ if not v.get("ts") or F - v["ts"] >= SETTLE]
    shorts = [s for s in c.get("shorts") or [] if s.get("views") is not None]
    return long_, settled[:WINDOW], shorts


def _xtable(c, F):
    """a channel dict NF.metrics ran on -> {video id: (x | None, how, list, n)}: x only with MIN_N+ settled uploads of its type and
    only inside the median's window; else the reason"""
    long_, recent, shorts = _settled(c, F)
    end = next((i for i, v in enumerate(long_) if v is recent[-1]), -1) if recent else -1
    nl, ns = len(recent), min(len(shorts), WINDOW)
    xt = {}
    for i, v in enumerate(long_):
        if vid_ok(v.get("id")) and v["id"] not in xt:
            x = _n(v.get("x"))
            how = ("thin" if nl < MIN_N or x is None else "old" if i > end
                   else "growing" if v.get("ts") and F - v["ts"] < SETTLE else "long")   # (growing: under 4 days old at the read - x so far)
            xt[v["id"]] = (x if how in ("long", "growing") else None, how, "long", nl)
    for i, s in enumerate(shorts):
        if vid_ok(s.get("id")) and s["id"] not in xt:
            x = _n(s.get("x"))
            how = "thin" if ns < MIN_N else "old" if i >= WINDOW else "shorts" if x is not None else "thin"
            xt[s["id"]] = (x if how == "shorts" else None, how, "shorts", ns)
    for v in c.get("videos") or []:                   # listed with no x: no view count / a live, or a Short's length in the long tab
        if isinstance(v, dict) and vid_ok(v.get("id")) and v["id"] not in xt:
            xt[v["id"]] = (None, "no_views" if v.get("views") is None or v.get("live") in LIVE else "type", "long", nl)
    return xt, nl, ns


def _lists(c, F, fixed):
    """{video id: (list, views, secs, (lo, hi) days old at the read)} of one cached channel list"""
    out = {}
    for tab in ("videos", "shorts"):
        for v in c.get(tab) or []:
            if isinstance(v, dict) and vid_ok(v.get("id")) and v["id"] not in out:
                out[v["id"]] = (tab, _n(v.get("views")), _n(v.get("dur")), _flat_age(F, v.get("ts"), fixed) if tab == "videos" else None)
    return out


def _chan(cid, sigs):
    """what the cache holds about one channel, recomputed only when one of its files changed (sigs = full, light videos, light
    shorts)"""
    with _MLOCK:
        hit = _CH.get(cid)
        if hit and hit[0] == sigs:
            _CH.move_to_end(cid)
            return hit[1]
    info = _chan_read(cid, sigs)
    with _MLOCK:
        _CH[cid] = (sigs, info)
        _CH.move_to_end(cid)
        while len(_CH) > MEMO_MAX:
            _CH.popitem(last=False)
    return info


def _chan_read(cid, sigs):
    from studio import nichefinder as NF
    info = {"cid": cid, "read": None, "at": None, "name": None, "subs": None, "subs_at": None, "x": {}, "n_long": None,
            "n_shorts": None, "age_m": None, "face": None, "lang": None, "m": None, "copy": None, "full": None, "light": {},
            "lists": {}, "light_lists": {}}
    full = _read(os.path.join(NF.CACHE, "channels", cid + ".json"), sigs[0]) if sigs[0] else None
    F = _n(full.get("fetched")) if isinstance(full, dict) else None
    if isinstance(full, dict) and F and not full.get("missing_tab") and isinstance(full.get("videos", []), list):
        c = copy.deepcopy(full)                       # (NF.metrics writes x into the dict and moves the dates once: never the shared one)
        try:
            m = NF.metrics(c, now=F)
            xt, nl, ns = _xtable(c, F)
        except Exception:                             # noqa: BLE001 - a cache metrics cannot read = not read
            m = None
        if m is not None:
            subs = _n(full.get("subs"))
            info.update(read="full", at=F, name=full.get("name"), subs=subs, subs_at=F if subs is not None else None, x=xt, n_long=nl, n_shorts=ns,
                        age_m=_n(m.get("age_months")) if full.get("joined") else None, face=FACE.get((m.get("faceless") or {}).get("verdict")),
                        lang=m.get("lang") if m.get("lang") not in (None, "?") else None, m=m, copy=c, full=full,
                        lists=_lists(full, F, bool(full.get("ts_fixed"))))
    for tab, sg in (("videos", sigs[1]), ("shorts", sigs[2])):
        lc = _read(os.path.join(NF.CACHE, "light", f"{cid}-{tab}.json"), sg) if sg else None
        LF = _n(lc.get("fetched")) if isinstance(lc, dict) else None
        if not (isinstance(lc, dict) and LF) or lc.get("missing_tab"):
            continue
        info["light"][tab] = lc
        subs = _n(lc.get("subs"))
        if subs is not None and (info["subs_at"] is None or LF > info["subs_at"]):
            info["subs"], info["subs_at"] = subs, LF
        info["name"] = info["name"] or lc.get("name")
        for k, v in _lists(lc, LF, bool(lc.get("ts_fixed"))).items():
            info["light_lists"].setdefault(k, v + (LF,))
        if info["read"] != "full":
            info["read"], info["at"] = "light", max(info["at"] or 0, LF)
    if info["read"] == "light":                       # a light read: the hint and the language from its titles (pure functions)
        lv = {"videos": (info["light"].get("videos") or {}).get("videos") or [], "shorts": (info["light"].get("shorts") or {}).get("shorts") or []}
        try:
            info["face"] = FACE.get(NF.faceless_hint(lv).get("verdict"))
            lg = NF.lang_of([v.get("title") or "" for v in lv["videos"][:30] + lv["shorts"][:20]])
            info["lang"] = lg if lg != "?" else None
        except Exception:                             # noqa: BLE001
            pass
    return info


def _chan_of(cid, ls):
    """the channel's info with the versions of its 3 cache files taken from this call's folder listings"""
    return _chan(cid, (ls["full"].get(cid + ".json"), ls["light"].get(cid + "-videos.json"), ls["light"].get(cid + "-shorts.json")))


def _listings():
    from studio import nichefinder as NF
    return {"full": _ls(os.path.join(NF.CACHE, "channels"), ".json"), "light": _ls(os.path.join(NF.CACHE, "light"), ".json")}


# ------------------------------------------------------------------------------------------------ the sources of the board
def _words(url):
    """a cached search's address -> its search words ("#tag" for a hashtag feed), "" when it has none"""
    u = str(url or "")
    m = re.match(r"ytsearch\w*:(.*)$", u, re.S)
    if m:
        return m.group(1).strip()[:120]
    try:
        p = urlsplit(u)
    except ValueError:
        return ""
    if p.path.startswith("/results"):
        return ((parse_qs(p.query).get("search_query") or [""])[0]).strip()[:120]
    m = re.match(r"/hashtag/([^/]+)", p.path)
    return ("#" + unquote(m.group(1)))[:80] if m else ""


def _feed_obs(NFD, put, secs):
    for sec in secs:
        sid = sec.get("id") if isinstance(sec, dict) else None
        if not (isinstance(sid, str) and SID_RE.fullmatch(sid)):
            continue
        f = _read(os.path.join(NFD.D, f"feed_{sid}.json"))
        if not isinstance(f, dict):
            continue
        R = _n(f.get("refreshed"))
        seen = {}                                     # the watch pages this refresh read: id -> [(views text, age text, read at)]
        for w in f.get("watched") or []:
            wc = _read(os.path.join(NFD.D, "watch", w + ".json")) if vid_ok(w) else None
            if isinstance(wc, dict):
                for r in wc.get("recs") or []:
                    if isinstance(r, dict) and r.get("id"):
                        seen.setdefault(r["id"], []).append((r.get("views_t"), r.get("age_t"), _n(wc.get("fetched"))))
        for it in f.get("items") or []:
            if not isinstance(it, dict) or not vid_ok(it.get("id")):
                continue
            at, late = R, CARRY_DAYS                  # an item kept from an earlier refresh keeps that read's numbers (up to 7 days)
            for vt, agt, fa in seen.get(it["id"], ()):
                if fa and vt == it.get("views_t") and agt == it.get("age_t"):
                    at, late = fa, 0                  # read on that watch page, word for word
                    break
            else:
                if it.get("new"):
                    late = 0                          # first seen in this refresh
            views = _n(it.get("views"))
            if not views and not re.search(r"\d|no views", str(it.get("views_t") or ""), re.I):
                views = None                          # (a missing view count is not 0 views)
            title = it.get("title")
            put(it["id"], _ob("feed", at, late=late, ref=sid, label=sec.get("name"), title=title, channel=it.get("channel"),
                              cid=_cid(it.get("cid")), views=views, secs=_n(it.get("secs")) or NFD._secs(it.get("len_t")),
                              rel=_span_text(it.get("age_t")),
                              ev=1 if "#shorts" in str(title or "").lower() else 0, prox=it.get("prox")))


def _run_obs(NF, put):
    runs = os.path.join(NF.LIB, "runs")
    for rid in _dirs(runs):
        rep = _read(os.path.join(runs, rid, "report.json"))
        if not isinstance(rep, dict):
            continue
        C = _n(rep.get("created"))
        extra = max(0.0, _n(rep.get("seconds")) or 0.0) / DAY     # (its channels were measured during the run, which ended at "created")
        label = rep.get("title") or rep.get("seed") or rep.get("query")
        for ch in rep.get("channels") or []:
            m = ch.get("m") if isinstance(ch, dict) else None
            if not isinstance(m, dict):
                continue
            base = dict(ref=rid, label=label, channel=ch.get("name"), cid=_cid(ch.get("id")), subs=_n(m.get("subs")), late=RUN_LATE)
            for o in m.get("outliers") or []:          # (the run's x is never copied: x its usual comes from the channel's cache)
                if isinstance(o, dict):
                    put(o.get("id"), _ob("run", C, title=o.get("title"), views=_n(o.get("views")), secs=_n(o.get("dur")), ev=-1,
                                         rel=_run_span(_n(o.get("days")), extra), **base))
            for o in m.get("short_outliers") or []:
                if isinstance(o, dict):
                    put(o.get("id"), _ob("run", C, title=o.get("title"), views=_n(o.get("views")), ev=1, **base))


def _start_obs(NS, put):
    st = _read(NS.STATE)
    last = st.get("last") if isinstance(st, dict) else None
    if not isinstance(last, dict):
        return
    C = _n(last.get("created"))
    for nc in last.get("niches") or []:
        for ch in (nc.get("channels") or []) if isinstance(nc, dict) else []:
            v = ch.get("video") if isinstance(ch, dict) else None
            if isinstance(v, dict):                   # uploaded THIS week (YouTube's own filter), read by a search cached up to a day
                put(v.get("id"), _ob("start", C, late=START_LATE, ref=str(last.get("id") or ""), key=nc.get("key"), label=nc.get("label"),
                                     title=v.get("title"), channel=ch.get("name"), cid=_cid(ch.get("cid")), views=_n(v.get("views")),
                                     rel=(0.0, 7.0), ev=0, subs=_n(ch.get("subs"))))


def _shorts_obs(AP, put):
    sw = _read(AP.SHORTS_WIN) if AP is not None else None
    if not isinstance(sw, dict):
        return
    A = _n(sw.get("at"))
    for w in sw.get("items") or []:                   # (its "xn" is the channel's own x of a 48-Short list: never copied)
        if isinstance(w, dict):
            put(w.get("id"), _ob("shorts", A, late=SHORTS_LATE, label=w.get("channel"), title=w.get("title"), channel=w.get("channel"),
                                 cid=_cid(w.get("cid")), views=_n(w.get("views")), secs=_n(w.get("secs")), ev=1, fallback=bool(w.get("fallback"))))


def _search_obs(NF, put):
    d = os.path.join(NF.CACHE, "search")
    for name, sig in _ls(d, ".json").items():
        c = _read(os.path.join(d, name), sig)
        if not isinstance(c, dict):
            continue
        F, label = _n(c.get("fetched")), _words(c.get("url"))
        for e in c.get("entries") or []:
            if isinstance(e, dict):
                put(e.get("id"), _ob("search", F, ref=name[:-5], label=label, title=e.get("title"), channel=e.get("channel"),
                                     cid=_cid(e.get("cid")), views=_n(e.get("views")), secs=_n(e.get("dur")),
                                     rel=_flat_age(F, e.get("ts"), False), ev=1 if e.get("short") else 0))


def _video_obs(NF, put):
    d = os.path.join(NF.CACHE, "videos")
    for name, sig in _ls(d, ".json").items():
        vid = name[:-5]
        c = _read(os.path.join(d, name), sig) if vid_ok(vid) else None
        if not isinstance(c, dict):
            continue
        F, ts, se = _n(c.get("fetched")), _n(c.get("ts")), c.get("shorts_eligible")
        put(vid, _ob("video", F, title=c.get("title"), channel=c.get("channel"), cid=_cid(c.get("cid")), views=_n(c.get("views")),
                     secs=_n(c.get("dur")), ts=(ts, ts) if ts else None, rel=((F - ts) / DAY,) * 2 if (ts and F) else None,
                     ev=1 if se is True else -1 if se is False else 0, subs=_n(c.get("subs"))))


def _script_obs(SC, put, tx):
    d = SC.D("sources")
    for vid in _dirs(d):
        if not vid_ok(vid):
            continue
        files = _ls(os.path.join(d, vid))
        if (files.get("transcript.txt") or (0, 0))[1] > 0:
            tx.add(vid)
        ms = files.get("meta.json")
        meta = _read(os.path.join(d, vid, "meta.json"), ms) if ms else None
        if not isinstance(meta, dict):
            continue
        at, ud, ts = ms[0] / 1e9, str(meta.get("upload_date") or ""), None
        if re.fullmatch(r"\d{8}", ud):
            try:
                t0 = float(calendar.timegm(time.strptime(ud, "%Y%m%d")))
                ts = (t0, t0 + DAY)                   # (a date: the upload is somewhere in that day)
            except ValueError:
                ts = None
        m = re.search(r"/channel/(UC[A-Za-z0-9_-]{22})", str(meta.get("channel_url") or ""))
        put(vid, _ob("script", at, title=meta.get("title"), channel=meta.get("channel"), cid=m.group(1) if m else None,
                     views=_n(meta.get("view_count")), secs=_n(meta.get("duration")), ts=ts,
                     rel=((at - ts[1]) / DAY, (at - ts[0]) / DAY) if ts else None, ev=0))


# ------------------------------------------------------------------------------------------------ one row per video
def _fresh(o):
    return (o.get("at") or 0) - (o.get("late") or 0) * DAY


def _short(obs, secs):
    """True / False / None (type unknown): a Shorts tab, a /shorts/ link, a Short flag or "#shorts" against a long-form tab or a
    long flag; both or neither -> the length (60 s or less = a Short, over 180 s = long-form, 61-180 s = unknown)"""
    pos = any((o.get("ev") or 0) > 0 for o in obs)
    neg = any((o.get("ev") or 0) < 0 for o in obs)
    if pos != neg:
        return pos
    if secs is None:
        return None
    return True if secs <= SECS_SHORT else False if secs > SECS_LONG else None


def _vph(views, rel):
    """views per hour at that read: views / hours since the upload (the middle of its age window) - None without an age, or with
    an age known only loosely (its window's top over 3x its bottom: "this week", a day-cut list under 2 days old): the middle is
    then within 2x of the truth, never further"""
    if views is None or not rel or rel[1] > max(3 * rel[0], 1 / 24):
        return None
    return round(views / max(1.0, (rel[0] + rel[1]) / 2 * 24), 1)


def _row(vid, obs, now, info, ctx):
    srcs = [o for o in obs if o["src"]]
    by = sorted(obs, key=_fresh, reverse=True)
    first = lambda k: next((o[k] for o in by if o.get(k)), None)                     # noqa: E731 - the freshest non-empty value
    vo = next((o for o in by if o.get("views") is not None), None)
    secs = next((o["secs"] for k in SECS_FROM for o in by if o["kind"] == k and o.get("secs") is not None), None)
    short = _short(obs, secs)
    exact = [o["ts"] for o in obs if o.get("ts")]
    if exact:
        iv = _inter(exact) or min(exact, key=lambda t: t[1] - t[0])
    else:
        ivs = [x for x in (_iv(o) for o in obs) if x]
        iv = (_inter(ivs) or min(ivs, key=lambda t: t[1] - t[0])) if ivs else None
    age = None
    if iv:
        lo, hi = max(0.0, (now - iv[1]) / DAY), max(0.0, (now - iv[0]) / DAY)
        age = (round((lo + hi) / 2, 2), round(lo, 2), round(hi, 2))
    vph = None
    if vo is not None:
        rel = vo.get("rel")
        if not rel and iv and not vo.get("late") and vo.get("at"):     # its own read has no age: the row's window at that read
            rel = (max(0.0, (vo["at"] - iv[1]) / DAY), max(0.0, (vo["at"] - iv[0]) / DAY))
        vph = _vph(vo["views"], rel)
    cid = first("cid")
    x = {"xc": None, "xc_n": None, "xc_how": "no_channel", "xc_at": None}
    if cid:
        if info is None or info["read"] is None:
            x["xc_how"] = "not_read"
        elif info["read"] == "light":
            x["xc_how"] = "light"
        else:
            e = info["x"].get(vid)
            if e is None:
                x["xc_how"] = "not_listed"
            else:
                xv, how, tab = e[0], e[1], e[2]
                if (tab == "long" and short is True) or (tab == "shorts" and short is False):
                    xv, how = None, "type"
                x.update(xc=round(xv, 2) if xv is not None else None, xc_n=e[3], xc_how=how, xc_at=_t(info["at"]))
    fb = any(o["kind"] == "shorts" and o.get("fallback") for o in obs) and not any(o["kind"] == "run" for o in obs)
    if fb and x["xc"] is not None:                    # a fallback Shorts winner (its own list found no outlier on that channel): never badged
        x.update(xc=None, xc_how="fallback")
    so = max((o for o in obs if o.get("subs") is not None), key=_fresh, default=None)
    subs, subs_at, subs_late = (so["subs"], so.get("at"), so.get("late") or 0) if so else (None, None, 0)
    if info and info["subs"] is not None and (so is None or (info["subs_at"] or 0) > _fresh(so)):
        subs, subs_at, subs_late = info["subs"], info["subs_at"], 0
    views = int(vo["views"]) if vo is not None else None
    vps = (round(views / subs, 3) if (views is not None and subs and subs > 0 and age is not None and age[0] <= VPS_DAYS
                                      and short is not None) else None)
    ch_age = None
    if info and info["read"] == "full" and info["age_m"] is not None:
        ch_age = round(info["age_m"] + (now - info["at"]) / (30.4 * DAY), 1)
    feeds = sorted((o for o in obs if o["kind"] == "feed"), key=_fresh, reverse=True)
    face = None
    if ctx["AP"] is not None:                         # (the transcript verdict, else a first-person title, else a channel of hosts)
        try:
            face = ctx["AP"].video_kind({"id": vid, "title": first("title") or "", "cid": cid}, ctx["fd"])
        except Exception:                             # noqa: BLE001
            face = None
    ch_face = info["face"] if info else None
    faceless = (True if face == "faceless" else False if face in ("host", "facecam") else
                True if ch_face == "faceless" else False if ch_face == "host" else None)
    src, keys = [], set()
    for o in sorted(srcs, key=_fresh, reverse=True):
        k = (o["kind"], o.get("ref"))
        if k in keys:
            continue
        keys.add(k)
        s = {"kind": o["kind"], "at": _t(o.get("at"))}
        if o.get("label"):
            s["label"] = str(o["label"])[:120]
        if o["kind"] == "feed":
            s["sid"] = o.get("ref")
        elif o["kind"] in ("run", "start"):
            s["rid"] = o.get("ref")
        elif o["kind"] == "search":
            s["key"] = o.get("ref")
        if o["kind"] == "start" and o.get("key"):
            s["niche"] = str(o["key"])[:60]
        if o.get("late"):
            s["late"] = o["late"]
        if o["kind"] == "shorts":
            s["fallback"] = bool(o.get("fallback"))
        src.append(s)
    return {
        "id": vid, "title": first("title"), "channel": first("channel") or (info["name"] if info else None), "cid": cid,
        "short": short, "secs": int(secs) if secs is not None else None,
        "views": views, "views_at": _t(vo.get("at")) if vo is not None else None, "views_late": (vo.get("late") or 0) if vo is not None else 0,
        "views_src": vo["kind"] if vo is not None else None,
        "age_days": age[0] if age else None, "age_lo": age[1] if age else None, "age_hi": age[2] if age else None,
        "age_exact": bool(exact) if age else None, "vph": vph, "xn": None, **x,
        "subs": int(subs) if subs is not None else None, "subs_at": _t(subs_at), "subs_late": subs_late, "vps": vps, "ch_age_m": ch_age,
        "faceless": faceless, "face": face, "ch_face": ch_face, "lang": info["lang"] if info else None,
        "prox": feeds[0].get("prox") if feeds else None,
        "niches": sorted(ctx["niche_of"].get(cid, ())) if cid else [],
        "src": src, "fallback": fb,
        "saved": vid in ctx["saved"], "hidden": vid in ctx["hidden"] or (cid in ctx["hidden_ch"] if cid else False),
        "tx": vid in ctx["tx"], "sim": vid in ctx["sim"],
    }


def _xn(rows, pairs):
    """x the niche, per feed and per type: a row's views per hour (at the feed's read) / the median of the same feed's videos of
    the same type, far ones left out - at least XN_MIN of them. Only items whose read time is known: one kept from an earlier
    refresh (late) holds numbers of another read - it is not in the median and gets no x"""
    by_feed = {}
    for r, o in pairs:
        if not o.get("late"):
            by_feed.setdefault(o.get("ref"), []).append((r, o, _vph(o.get("views"), o.get("rel"))))
    best = {}
    for sid, lst in by_feed.items():
        for typ in (True, False):
            base = [v for r, o, v in lst if r["short"] is typ and o.get("prox") != "far" and v is not None]
            if len(base) < XN_MIN:
                continue
            med = statistics.median(base)
            if med <= 0:
                continue
            for r, o, v in lst:
                if r["short"] is typ and v is not None:
                    k = r["id"]
                    if k not in best or _fresh(o) > best[k][0]:
                        best[k] = (_fresh(o), round(v / med, 1))
    for r in rows:
        if r["id"] in best:
            r["xn"] = best[r["id"]][1]


TYPES = {"long": False, "shorts": True, "unknown": None}


def videos(now=None, kind=None, keep_hidden=False):
    """the All videos board -> {"rows": the newest CAP videos the tools hold (one per id), "strip": New outliers, "counts" (each
    number's count over every row of the answer's type, not only the CAP shown; the totals of every type), "read_at"}. kind =
    "long" | "shorts" | "unknown": only that type's rows (its own newest CAP - the Long and Shorts tabs never crowd each other
    out). A video hidden in a feed (Not for me: the video or its channel) is neither sent nor counted - the board never shows it,
    and its tab counts said more than it showed (2026-12-01); keep_hidden=True keeps them (the self-test reads their numbers). Files only:
    0 YouTube calls, nothing written."""
    if kind not in (None, "", "all") and kind not in TYPES:
        raise Bad("type")
    now = float(now or time.time())
    from studio import nichefinder as NF, nichefeed as NFD, nichestart as NS, scripter as SC
    try:
        from studio import autopilot as AP
    except Exception:                                 # noqa: BLE001 - no Autopilot: no Shorts winners, no faceless verdicts
        AP = None
    pool = {}

    def put(vid, o):
        if vid_ok(vid):
            pool.setdefault(vid, []).append(o)

    fs = _read(NFD.FEEDS)
    secs = [s for s in fs if isinstance(s, dict)] if isinstance(fs, list) else []
    _feed_obs(NFD, put, secs)
    _run_obs(NF, put)
    _start_obs(NS, put)
    _shorts_obs(AP, put)
    _search_obs(NF, put)
    _video_obs(NF, put)
    tx = set()
    _script_obs(SC, put, tx)
    niche_of, hidden, hidden_ch = {}, set(), set()
    for s in secs:
        sid = s.get("id")
        for c in ([s.get("cid")] + list(s.get("channels") or [])) if isinstance(sid, str) and SID_RE.fullmatch(sid) else []:
            if cid_ok(c):
                niche_of.setdefault(c, set()).add(sid)
        hidden.update(x for x in s.get("hidden") or [] if isinstance(x, str))
        hidden_ch.update(x for x in s.get("hidden_ch") or [] if isinstance(x, str))
    sv = _read(NFD.SAVED)
    fd = _read(AP.FACELESS_J) if AP is not None else None             # (straight from the file: Autopilot's own reader may rewrite it)
    ctx = {"AP": AP, "fd": fd if isinstance(fd, dict) else {}, "niche_of": niche_of, "hidden": hidden, "hidden_ch": hidden_ch,
           "saved": {x.get("id") for x in sv if isinstance(x, dict)} if isinstance(sv, list) else set(), "tx": tx,
           "sim": {n[:-5] for n in _ls(os.path.join(NFD.D, "watch"), ".json")}}
    ls = _listings()
    rows, pairs = [], []
    for vid, obs in pool.items():
        cid = next((o["cid"] for o in sorted(obs, key=_fresh, reverse=True) if o.get("cid")), None)
        info = _chan_of(cid, ls) if cid else None
        if info:                                      # the channel's cached lists: fresher views, the date, the type (no row of their own)
            e = info["lists"].get(vid)
            if e:
                obs.append(_ob("channel", info["full"].get("fetched"), src=False, views=e[1], secs=e[2], rel=e[3], ev=-1 if e[0] == "videos" else 1))
            e = info["light_lists"].get(vid)
            if e:
                obs.append(_ob("light", e[4], src=False, views=e[1], secs=e[2], rel=e[3], ev=-1 if e[0] == "videos" else 1))
        r = _row(vid, obs, now, info, ctx)
        rows.append(r)
        pairs += [(r, o) for o in obs if o["kind"] == "feed"]
    _xn(rows, pairs)
    try:
        own = AP.own_cids() if AP is not None else set()
    except Exception:                                 # noqa: BLE001
        own = set()
    strip = [r for r in rows if r["xn"] is not None and r["xn"] >= (getattr(AP, "ALERT_X", 3.0) or 3.0) and r["short"] is False
             and r["age_lo"] is not None and r["age_lo"] <= (getattr(AP, "ALERT_DAYS", 3) or 3) and r["prox"] != "far"
             and r["face"] != "host" and r["cid"] not in own and not r["fallback"] and not r["hidden"]]
    strip.sort(key=lambda r: (-r["xn"], -(r["vph"] or 0)))
    if not keep_hidden:                               # (after _xn: a hidden video still tells the niche's usual views)
        rows = [r for r in rows if not r["hidden"]]
    every = rows
    if kind in TYPES:
        rows = [r for r in rows if r["short"] is TYPES[kind]]
    counts = _counts(rows, every)
    rows.sort(key=lambda r: (r["age_days"] is None, r["age_days"] or 0, -(r["views_at"] or 0)))
    counts.update(type=kind if kind in TYPES else "all")
    return {"rows": rows[:CAP], "strip": strip[:STRIP_N], "counts": counts, "read_at": _t(now)}


def _counts(rows, every):
    """"N of M have this number": each number's count over the answer's rows (its type - all of them, not only the CAP shown;
    in_type = M) + the totals of every type (all, long, shorts, type_unknown)"""
    c = {"all": len(every), "in_type": len(rows), "shown": min(len(rows), CAP), "cap": CAP, "type": "all", "long": 0, "shorts": 0,
         "type_unknown": 0, "views": 0, "age": 0, "age_exact": 0, "vph": 0, "xc": 0, "xn": 0, "subs": 0, "vps": 0, "ch_age": 0, "secs": 0,
         "faceless": 0, "lang": 0, "tx": 0, "sim": 0, "src": {}}
    for r in every:
        c["long" if r["short"] is False else "shorts" if r["short"] else "type_unknown"] += 1
    for r in rows:
        for k, f in (("views", "views"), ("age", "age_days"), ("vph", "vph"), ("xc", "xc"), ("xn", "xn"), ("subs", "subs"),
                     ("vps", "vps"), ("ch_age", "ch_age_m"), ("secs", "secs"), ("faceless", "faceless"), ("lang", "lang")):
            c[k] += r[f] is not None
        c["age_exact"] += bool(r["age_exact"])
        c["tx"] += r["tx"]
        c["sim"] += r["sim"]
        for k in {s["kind"] for s in r["src"]}:
            c["src"][k] = c["src"].get(k, 0) + 1
    return c


# ------------------------------------------------------------------------------------------------ the channel card
def _up(v, tab, xt, F, now, fixed=True):
    """one upload on the channel card (its x by the one formula; fixed: its list's dates were moved by NF._fix_ts)"""
    e = xt.get(v.get("id")) if xt is not None else None
    rel = _flat_age(F, v.get("ts"), fixed) if tab == "videos" else None
    out = {"id": v.get("id"), "title": v.get("title"), "views": _n(v.get("views")), "secs": _n(v.get("dur")), "short": tab == "shorts",
           "xc": round(e[0], 2) if (e and e[0] is not None) else None, "xc_how": e[1] if e else ("light" if xt is None else "not_listed")}
    if rel:
        el = (now - F) / DAY
        out.update(age_days=round((rel[0] + rel[1]) / 2 + el, 2), age_lo=round(rel[0] + el, 2), age_hi=round(rel[1] + el, 2))
    else:
        out.update(age_days=None, age_lo=None, age_hi=None)
    return out


def channel(cid, now=None):
    """the channel card from the Niche Finder's cache only -> {"read": "full" | "light" | false, ...}"""
    if not cid_ok(cid):
        raise Bad("id")
    now = float(now or time.time())
    from studio import nichefinder as NF
    info = _chan(cid, (_sig(os.path.join(NF.CACHE, "channels", cid + ".json")), _sig(os.path.join(NF.CACHE, "light", cid + "-videos.json")),
                       _sig(os.path.join(NF.CACHE, "light", cid + "-shorts.json"))))
    if info["read"] == "full":
        return _card_full(cid, info, now)
    if info["read"] == "light":
        return _card_light(cid, info, now)
    return {"id": cid, "read": False}


def _basis(m):
    """what the money estimate's two parts stand on (NF.metrics): long = the views of the long uploads 2-90 days old at the read
    ("uploads_90d") or, with none of those, the channel's average views a month ("lifetime"; "run" = the current run of an old
    account put to new use); shorts = that same average times the Shorts' share of the listed views, null when no Short is listed"""
    life = "run" if ((m.get("checks") or {}).get("active_since") or {}).get("since") else "lifetime"
    return {"long": "uploads_90d" if m.get("recent_monthly_long_views") else life, "shorts": life if (m.get("n_shorts") or 0) > 0 else None}


def _capped(c, tab="videos"):
    """the read listed as many uploads as it asked for (NF's own rule): older ones may exist that it never saw"""
    nreq = c.get("n_req")
    nreq = nreq.get(tab) if isinstance(nreq, dict) else nreq
    nreq = _n(nreq) or (30 if c.get("light") else {"videos": 150 if c.get("deep") else 60, "shorts": 96 if c.get("deep") else 48}[tab])
    return len(c.get(tab) or []) >= nreq


def _card_full(cid, info, now):
    from studio import nichefinder as NF
    m, c, F, xt = info["m"], info["copy"], info["at"], info["x"]
    joined = bool(info["full"].get("joined"))
    long_, recent, shorts = _settled(c, F)
    inside = [v for v in long_ if (xt.get(v.get("id")) or (None,))[0] is not None]
    s_in = [s for s in shorts if (xt.get(s.get("id")) or (None,))[0] is not None]
    thin = (info["n_long"] or 0) < MIN_N
    xr = [xt[v["id"]][0] for v in recent if (xt.get(v.get("id")) or (None,))[0] is not None]
    hit = round(sum(1 for x in xr if x >= X_BAR) / len(recent), 2) if recent and xr else 0   # (NF.metrics' own formula, on the window's x)
    best = max((xt[v["id"]][0] for v in inside), default=None)
    m2 = dict(m, n_outliers_5x=sum(1 for v in inside if xt[v["id"]][0] >= 5), hit_rate=0 if thin else hit, best_x=best)
    #   (the score and its why-lines count what the card shows: the one formula's x inside the median's window. The one-hit /
    #    left-hit readings stay: they are about the channel's whole list - an old hit is exactly what they warn about)
    if not joined:
        m2["age_months"] = None                       # (no join date read: no "young channel" points)
    try:
        score, why = NF.opportunity(m2)               # (the outliers of the one formula: it can differ from the Niche Finder page's score)
    except Exception:                                 # noqa: BLE001
        score, why = None, []
    ypp = next((code for pre, code in YPP if str(m.get("ypp") or "").startswith(pre)), None)
    el = (now - F) / DAY
    tsl = [v["ts"] for v in long_ if _n(v.get("ts"))]
    return {
        "id": cid, "read": "full", "at": _t(F), "name": c.get("name"), "handle": c.get("handle"), "url": f"https://www.youtube.com/channel/{cid}",
        "country": c.get("country"), "subs": info["subs"], "subs_at": _t(info["subs_at"]),
        "age_months": round(info["age_m"] + el / 30.4, 1) if info["age_m"] is not None else None, "age_read": joined,
        "kind": m.get("kind"), "per_week": m.get("per_week"), "uploads_90d": m.get("uploads_90d"),
        "per_week_floor": bool(tsl) and _capped(c) and F - min(tsl) <= 90 * DAY,
        "last_upload_days": round(_unfix((F - max(tsl)) / DAY)) if tsl else None, "last_upload_at": _t(F) if tsl else None,
        "avg_minutes": m.get("avg_minutes"), "median_views": m.get("median_views"), "median_short_views": m.get("median_short_views"),
        "n": info["n_long"], "n_shorts": info["n_shorts"], "thin": thin,
        "views_per_sub": m.get("views_per_sub"), "short_views_per_sub": m.get("short_views_per_sub"), "hit_rate": None if thin else hit,
        "best_x": best, "best_short_x": max((xt[s["id"]][0] for s in s_in), default=None),
        "face": info["face"], "lang": info["lang"], "flags": list(m.get("flags") or []), "checks": m.get("checks") or {},
        "estimate": {"monthly_views": m.get("monthly_views"), "revenue": m.get("revenue"), "rpm": m.get("rpm"),
                     "rpm_mult": m.get("rpm_mult"), "ypp": ypp, "basis": _basis(m)},
        "opportunity": {"score": score, "why": list(why or [])},
        "uploads": [_up(v, "videos", xt, F, now) for v in long_[:12]],
        "shorts": [_up(s, "shorts", xt, F, now) for s in shorts[:12]],
        "outliers": [_up(v, "videos", xt, F, now) for v in sorted((v for v in inside if xt[v["id"]][0] >= X_BAR), key=lambda v: -xt[v["id"]][0])[:12]],
        "short_outliers": [_up(s, "shorts", xt, F, now) for s in sorted((s for s in s_in if xt[s["id"]][0] >= X_BAR), key=lambda s: -xt[s["id"]][0])[:8]],
    }


def _card_light(cid, info, now):
    from studio import nichefinder as NF
    lv, ls_ = info["light"].get("videos") or {}, info["light"].get("shorts") or {}
    out = {"id": cid, "read": "light", "at": _t(info["at"]), "name": info["name"], "url": f"https://www.youtube.com/channel/{cid}",
           "subs": info["subs"], "subs_at": _t(info["subs_at"]), "age_months": None, "age_read": False, "face": info["face"],
           "lang": info["lang"], "median_views": None, "n": 0, "median_short_views": None, "n_shorts": 0, "per_week": None,
           "per_week_floor": False, "uploads_90d": None, "last_upload_days": None, "last_upload_at": None, "uploads": [], "shorts": []}
    F = _n(lv.get("fetched"))
    if F:
        fx = bool(lv.get("ts_fixed"))
        long_, recent, _s = _settled(lv, F)
        ts = [v["ts"] for v in long_ if _n(v.get("ts"))]
        up90 = sum(1 for t in ts if F - t <= 90 * DAY)
        listed = len(lv.get("videos") or [])
        last = (F - max(ts)) / DAY if ts else None
        out.update(median_views=int(NF._median([v["views"] for v in recent])) if recent else None, n=len(recent), uploads_90d=up90,
                   per_week=round(up90 / (90 / 7), 2),
                   per_week_floor=bool(ts) and listed >= (_n(lv.get("n_req")) or listed + 1) and F - min(ts) <= 90 * DAY,
                   last_upload_days=round(_unfix(last) if fx else last) if ts else None, last_upload_at=_t(F) if ts else None,
                   uploads=[_up(v, "videos", None, F, now, fx) for v in long_[:12]])
    SF = _n(ls_.get("fetched"))
    if SF:
        sh = [s for s in ls_.get("shorts") or [] if isinstance(s, dict) and s.get("views") is not None]
        out.update(median_short_views=int(NF._median([s["views"] for s in sh[:WINDOW]])) if sh else None, n_shorts=min(len(sh), WINDOW),
                   shorts=[_up(s, "shorts", None, SF, now) for s in sh[:12]])
    return out


# ------------------------------------------------------------------------------------------------ the transcript panel + similar videos
_TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def _vt(s):
    m = _TS.search(s or "")
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4).ljust(3, "0")) / 1000.0


def _lines(path):
    """a caption file -> [{"t": seconds, "text"}]: the rolling repeats of YouTube's captions taken out (scripter._vtt_text's rule),
    cues joined into lines of a few seconds"""
    raw, _cut = _text(path, 8_000_000)
    cues, cur, last = [], None, ""
    for ln in (raw or "").split("\n"):
        ln = ln.strip()
        if "-->" in ln:
            cur = _vt(ln.split("-->", 1)[0])
            continue
        if not ln or cur is None or ln.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or ln.isdigit():
            continue
        ln = re.sub(r"<[^>]+>", "", ln).strip()
        if ln and ln != last and not last.endswith(ln):
            cues.append((cur, ln))
            last = ln
    out = []
    for t, txt in cues:
        if out and t - out[-1]["t"] < 6 and len(out[-1]["text"]) + len(txt) < 160:
            out[-1]["text"] += " " + txt
        else:
            out.append({"t": round(t, 1), "text": txt})
    return out[:LINES_MAX]


def _peaks(hm):
    """YouTube's most-replayed curve (meta.json heatmap {step, v}) -> (the curve | None, its highest peaks [{t, v}])"""
    if not isinstance(hm, dict):
        return None, []
    step, v = _n(hm.get("step")), [x for x in (hm.get("v") or [])[:200] if _n(x) is not None]
    if not step or step <= 0 or len(v) < 3:
        return None, []
    cand = sorted((i for i in range(len(v)) if v[i] >= 0.35 and (i == 0 or v[i] >= v[i - 1]) and (i == len(v) - 1 or v[i] >= v[i + 1])),
                  key=lambda i: -v[i])
    pick, gap = [], max(3, len(v) // 20)
    for i in cand:
        if all(abs(i - j) >= gap for j in pick):
            pick.append(i)
        if len(pick) >= PEAKS:
            break
    return {"step": step, "v": [round(x, 3) for x in v]}, [{"t": round(i * step + step / 2, 1), "v": round(v[i], 3)} for i in sorted(pick)]


def transcript(vid):
    """a transcript the tools read before (script_lab/sources/<vid>/) -> {"read": true, timed lines, chapters, replay peaks} |
    {"read": false}. Other people's words: the page shows them as text."""
    if not vid_ok(vid):
        raise Bad("id")
    from studio import scripter as SC
    d = SC.D("sources", vid)
    files = _ls(d)
    if not (files.get("transcript.txt") or (0, 0))[1]:
        return {"id": vid, "read": False}
    meta = _read(os.path.join(d, "meta.json"), files.get("meta.json")) if files.get("meta.json") else None
    meta = meta if isinstance(meta, dict) else {}
    vtts = sorted(f for f in files if f.endswith(".vtt"))
    vtt = next((f for f in vtts if "orig" in f), vtts[0] if vtts else None)
    lines = _lines(os.path.join(d, vtt)) if vtt else []
    text, cut = (None, False) if lines else _text(os.path.join(d, "transcript.txt"), TX_MAX)
    chapters = [{"t": round(float(c["t"]), 1), "title": str(c.get("title") or "")[:120]} for c in (meta.get("chapters") or [])[:120]
                if isinstance(c, dict) and _n(c.get("t")) is not None]
    heat, peaks = _peaks(meta.get("heatmap"))
    return {"id": vid, "read": True, "at": _t(files["transcript.txt"][0] / 1e9), "title": meta.get("title"), "channel": meta.get("channel"),
            "secs": _n(meta.get("duration")), "lang": meta.get("language") if isinstance(meta.get("language"), str) else None,
            "lines": lines, "text": text, "cut": bool(cut), "chapters": chapters, "heat": heat, "peaks": peaks}


def similar(vid, now=None):
    """YouTube's up-next list a feed refresh kept for this video (library/nichefeed/watch/<vid>.json) -> {"kept": true, "at",
    "items"} | {"kept": false}"""
    if not vid_ok(vid):
        raise Bad("id")
    now = float(now or time.time())
    from studio import nichefeed as NFD
    c = _read(os.path.join(NFD.D, "watch", vid + ".json"))
    F = _n(c.get("fetched")) if isinstance(c, dict) else None
    if not F:
        return {"id": vid, "kept": False}
    items, el = [], (now - F) / DAY
    for r in c.get("recs") or []:
        if not (isinstance(r, dict) and vid_ok(r.get("id"))) or r["id"] == vid or len(items) >= SIM_MAX:
            continue
        vt = str(r.get("views_t") or "")
        views = NFD._vnum(vt) if re.search(r"\d|no views", vt, re.I) else None
        rel, secs = _span_text(r.get("age_t")), NFD._secs(r.get("len_t"))
        title = r.get("title")
        ev = 1 if "#shorts" in str(title or "").lower() else 0
        items.append({"id": r["id"], "title": title, "channel": r.get("channel"), "cid": _cid(r.get("cid")), "views": views,
                      "secs": secs, "short": _short([{"ev": ev}], secs), "live": bool(r.get("live")),
                      "age_days": round((rel[0] + rel[1]) / 2 + el, 2) if rel else None, "age_lo": round(rel[0] + el, 2) if rel else None,
                      "age_hi": round(rel[1] + el, 2) if rel else None, "vph": _vph(views, rel)})
    return {"id": vid, "kept": True, "at": _t(F), "items": items}


# ------------------------------------------------------------------------------------------------ the window
def seen(mark=True):
    """has this member opened the Niche window? mark: remember it now (projects/.nicheapp_seen, written once - the suggestions'
    "they know the Niche window")"""
    p = os.path.join(PROJ, ".nicheapp_seen")
    if mark and not os.path.exists(p):
        try:
            os.makedirs(PROJ, exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(str(int(time.time())))
        except OSError:
            pass
    return os.path.exists(p)


def window_url(step=None, port=8765):
    return f"http://localhost:{port}/nicheapp" + (f"#{step}" if step else "")


def window_here(step=None, port=8765, browser=None, launch=None):
    """the Niche window opened BY the running studio (POST /api/nicheapp/open) -> True = a window of its own was started; False =
    no Edge / Chrome on this PC, or it did not start (the page then opens /nicheapp in a browser tab itself)"""
    from app import editor as E
    b = (browser or E.app_browser)()
    if not b:
        return False
    try:
        (launch or E._launch)(list(b[1]) + [f"--app={window_url(step, port)}"])
        return True
    except OSError:
        return False


def open_window(step=None, pane=False, say=print, AO=None, browser=None, launch=None, fallback=None):
    """`open [<step>] [--pane]` -> the exit code: 0 = open (or the PANE line printed), 1 = the studio did not start, 2 = no such
    step (nothing started), 4 = the studio is still starting, or runs code from before the Niche window (restart it). The studio
    is started the way app.open starts it; the window is app.editor's (app_browser / _launch / _own_window). AO, browser, launch,
    fallback: the self-test's."""
    from app import editor as E
    if step is not None and step not in STEPS:
        say(f"no step {step} - the steps: {', '.join(STEPS)} (nothing was opened)")
        return 2
    if AO is None:
        from app import open as AO                    # noqa: N811 - (its PORT reads --port from this command line too)
    port = AO.PORT
    if not AO.running():
        st = AO.start()
        if st == AO.WAITING:
            say(AO._still(port))
            return 4
        if not st:
            say("studio did not start - the reason is in studio_server.log.")
            return 1
    code, _ans = AO._http("/nicheapp")
    if code == 404:
        say("The studio runs code from before the Niche window - restart it, then run this again: python -m app.open --restart --pane")
        return 4
    url = window_url(step, port)
    if pane:
        say(f"PANE: {url}")
        return 0
    return E._own_window(url, "Niche", "; its menu offers Install", say, browser or E.app_browser, launch or E._launch, fallback)


def main(a):
    cmd = a[0] if a else ""
    if cmd in ("", "help", "-h", "--help"):
        print(__doc__)
        return 0
    if cmd == "open":
        port_val = a[a.index("--port") + 1] if "--port" in a and a.index("--port") + 1 < len(a) else None
        args = [x for x in a[1:] if not x.startswith("--") and x != port_val]
        return open_window(args[0] if args else None, pane="--pane" in a)
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # a channel name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
